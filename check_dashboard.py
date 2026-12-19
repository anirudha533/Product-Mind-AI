"""English dashboard tests in Chrome. Requires Playwright."""
import json
import sqlite3
import tempfile
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright
from chat import server

rows = []
desk = "Where is the NovaTech recycling desk located?"
stock = "Is NovaBook Air in stock?"


def run(mode, question, rag, tools, expected, source, version="tuned"):
    page.select_option("#mode", mode)
    page.select_option("#version", version)
    page.set_checked("#tools", tools)
    page.set_checked("#rag", rag)
    page.fill("#question", question)
    page.select_option("#tokens", "64")
    with page.expect_response("**/run", timeout=120000) as pending:
        page.click("#run")
    response = pending.value
    result = response.json()
    page.wait_for_selector("#run:enabled", timeout=120000)
    rows.append(dict(settings=response.request.post_data_json, **result))
    print(mode, question, result, flush=True)
    assert [r["model"] for r in result["results"]] == expected
    assert result["source"].startswith(source) if source else not result["source"]
    assert page.locator(".answer").all_text_contents() == [r["answer"] for r in result["results"]]
    assert all(r["answer"] for r in result["results"])
    assert page.evaluate("document.body.scrollWidth <= innerWidth")
    return result


with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw, server(0, Path(folder)/"test.db") as httpd:
    Thread(target=httpd.serve_forever, daemon=True).start()
    browser = pw.chromium.launch(channel="chrome")
    page = browser.new_page()
    page.goto(f"http://127.0.0.1:{httpd.server_port}/dashboard")
    page.wait_for_selector("#cleanMetrics table")
    assert all(v in page.inner_text("#cleanMetrics") for v in ("90.00%", "76.32%", "171/190", "145/190"))
    result = run("both", desk, True, True, ["qwen","smol"], "knowledge/recycling.txt")
    assert all("Room 12" in r["answer"] for r in result["results"])
    run("qwen", desk, False, False, ["qwen"], "")
    run("smol", stock, False, True, ["smol"], "Tool · check_inventory")
    run("smol", stock, False, False, ["smol"], "")
    run("auto", "How do I fix NovaBook Wi-Fi?", True, False, ["qwen"], "knowledge/novabook-troubleshooting")
    page.set_viewport_size({"width":375,"height":760})
    run("both","Please open a ticket for my broken keyboard.",False,True,["qwen","smol"],"Tool · create_ticket")
    run("both","Please open a ticket for my broken screen.",False,False,["qwen","smol"],"","base")
    with sqlite3.connect(httpd.database) as conn:
        assert conn.execute("SELECT issue FROM tickets").fetchall() == [("my broken keyboard",)]
    browser.close()
    httpd.shutdown()
Path("training/evaluation/dashboard-checks.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False))
