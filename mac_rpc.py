"""Private, loopback-only bridge between Docker Desktop and Apple Silicon."""
import json
import os
import secrets
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.request import Request, urlopen
from urllib.error import HTTPError

REMOTE = os.getenv("PM_MAC_WORKER") == "1"


def call(action, *args):
    request = Request("http://host.docker.internal:8771/" + action,
                      json.dumps(args).encode(), {"Authorization": "Bearer " + os.environ["PM_TOKEN"]})
    try:
        with urlopen(request, timeout=180) as response:
            return json.load(response)
    except HTTPError as exc:
        if exc.code == 507:
            raise MemoryError from exc
        if exc.code == 400:
            raise ValueError from exc
        if exc.code == 409:
            raise RuntimeError("Training already running") from exc
        raise


def dispatch(action, args):
    import ask_novatech as app
    import playground
    import training_control
    if action in ("/adapters","/activate"):
        import model_activation
        return model_activation.inventory() if action == "/adapters" else model_activation.activate(*args)
    if action == "/resources":
        from routing import resources
        return resources()
    if action == "/ready":
        return "ready"
    if action == "/upload":
        from document_upload import upload
        return upload(*args)
    if action == "/search":
        products = json.loads((app.ROOT/"products.json").read_text())
        return app.rank_documents(args[0], products, app.ROOT/"return-policy.md")[:5]
    if action == "/generate":
        name, messages, opts = args
        playground.validate(opts)
        if name not in ("qwen","smol"):
            raise ValueError
        return playground.generate_one(name, messages, opts)
    if action == "/answer" and args[0] in ("qwen","smol"):
        return app.tuned_answer(*args)
    if action == "/fallback":
        return app.generate_answer(*args)
    if action == "/datasets":
        return training_control.datasets()
    if action == "/dataset":
        return training_control.upload_dataset(*args)
    if action == "/status":
        return training_control.status()
    if action == "/train":
        return training_control.start(*args)
    raise ValueError


class Worker(BaseHTTPRequestHandler):
    def do_POST(self):
        if not secrets.compare_digest(self.headers.get("Authorization",""), "Bearer "+os.environ["PM_TOKEN"]):
            return self.send_error(403)
        try:
            size = int(self.headers.get("Content-Length",0))
            if not 0 < size <= (2800000 if self.path in ("/upload","/dataset") else 1000000):
                raise ValueError
            result = dispatch(self.path,json.loads(self.rfile.read(size)))
            body = json.dumps(result).encode()
        except ValueError:
            return self.send_error(400)
        except (MemoryError, RuntimeError) as exc:
            from routing import memory_failure
            if memory_failure(exc):
                return self.send_error(507)
            return self.send_error(409 if self.path in ("/train","/activate") else 503)
        except Exception:
            import traceback
            traceback.print_exc()
            return self.send_error(503)
        self.send_response(200)
        self.send_header("Content-Type","application/json")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    assert not REMOTE and os.environ["PM_TOKEN"]
    with HTTPServer(("127.0.0.1",8771), Worker) as worker:
        worker.serve_forever()
