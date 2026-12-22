"""Local NovaTech chat. Run with .venv/bin/python chat.py"""
import json
import traceback
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from conversation import chat_turn
import playground
import document_upload
import mac_rpc
import training_control
import model_activation

# Keep MLX inference and document indexing on one worker.
worker = ThreadPoolExecutor(max_workers=1)


class Chat(BaseHTTPRequestHandler):
    def send_body(self, body, mime, status=200):
        self.send_response(status)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path in ("/nova.css", "/landscape.svg"):
            mime = "text/css" if self.path.endswith(".css") else "image/svg+xml"
            return self.send_body(Path(__file__).with_name(self.path[1:]).read_bytes(), mime)
        if self.path == "/release":
            return self.send_body((Path(__file__).parent/"final_release.json").read_bytes(), "application/json")
        if self.path == "/adapters":
            return self.send_body(json.dumps(model_activation.inventory()).encode(), "application/json")
        if self.path == "/sample-en.jsonl":
            sample = Path(__file__).parent/"training/sample-en.jsonl"
            return self.send_body(sample.read_bytes(), "application/x-ndjson")
        if self.path == "/health":
            try:
                state = mac_rpc.call("ready") if mac_rpc.REMOTE else "ready"
            except OSError:
                return self.send_error(503)
            return self.send_body(state.encode(), "text/plain")
        if self.path in ("/training-status", "/benchmark", "/clean-scores", "/datasets"):
            if self.path == "/datasets":
                result = training_control.datasets()
            elif self.path == "/training-status":
                result = training_control.status()
            else:
                filename = "clean-v2/scores.json" if self.path == "/clean-scores" else "benchmark.json"
                report = Path(__file__).parent/"training/evaluation"/filename
                result = json.loads(report.read_text()) if report.exists() else {}
            return self.send_body(json.dumps(result).encode(), "application/json")
        if self.path not in ("/", "/dashboard"):
            return self.send_error(404)
        self.send_body(Path(__file__).with_name("chat.html" if self.path == "/" else "dashboard.html").read_bytes(), "text/html")

    def do_POST(self):
        port = self.server.server_port
        if self.path not in ("/chat", "/run", "/train", "/upload", "/dataset", "/activate") or self.headers.get("Origin") not in (
            f"http://127.0.0.1:{port}", f"http://localhost:{port}"
        ) or self.headers.get_content_type() != "application/json":
            return self.send_error(403)
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 < size <= (document_upload.REQUEST_LIMIT if self.path in ("/upload","/dataset") else (49152 if self.path == "/run" else 16384)):
                raise ValueError
            payload = json.loads(self.rfile.read(size))
            if self.path == "/activate":
                try:
                    result = worker.submit(model_activation.activate,payload).result()
                except RuntimeError:
                    return self.send_error(409)
                except OSError:
                    return self.send_error(503)
                return self.send_body(json.dumps(result).encode(),"application/json")
            if self.path == "/dataset":
                try:
                    result = training_control.upload_dataset(payload)
                except OSError:
                    return self.send_error(503)
                return self.send_body(json.dumps(result).encode(), "application/json", 400 if "error" in result else 200)
            if self.path == "/upload":
                try:
                    result = worker.submit(document_upload.upload, payload).result()
                except Exception:
                    return self.send_body(b'{"error":"Indexing failed. Check Ollama and try again."}', "application/json", 503)
                return self.send_body(json.dumps(result).encode(), "application/json", 400 if "error" in result else 200)
            if self.path == "/train":
                try:
                    job = training_control.start(payload)
                except RuntimeError:
                    return self.send_error(409)
                except OSError:
                    return self.send_error(503)
                return self.send_body(json.dumps(job).encode(), "application/json")
            if self.path == "/run":
                playground.validate(payload)
            memory = payload.get("memory", {})
            if not isinstance(memory, dict):
                raise ValueError
            question = payload["question"].strip()
            if not 0 < len(question) <= 2000:
                raise ValueError
        except (ValueError, TypeError, KeyError, AttributeError):
            return self.send_error(400)
        try:
            if self.path == "/run":
                response = worker.submit(playground.run, question, payload, self.server.database).result()
            else:
                answer, state = worker.submit(chat_turn, question, memory, database=self.server.database).result()
                response = {"answer": answer, "memory": state}
        except Exception:
            traceback.print_exc()
            return self.send_error(503)
        self.send_body(json.dumps(response).encode(), "application/json")


def server(port=8765, database=None, host="127.0.0.1"):
    httpd = ThreadingHTTPServer((host, port), Chat)
    httpd.database = database
    return httpd


if __name__ == "__main__":
    settings = dict(host="0.0.0.0", port=8780, database="/state/tickets.sqlite3") if mac_rpc.REMOTE else {}
    with server(**settings) as httpd:
        httpd.serve_forever()
