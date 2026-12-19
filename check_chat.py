"""Browser smoke test. Requires Playwright and Google Chrome."""
import json
import sqlite3
import tempfile
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright
from chat import server

checks = [
    ("search products", "NovaBook Air", "NovaBook Pro"),
    ("track order", "NT-2102", "shipped"),
    ("compare products", "8 GB", "16 GB"),
    ("check inventory", "8 units"),
    ("check warranty", "excluded", "novabook-air-warranty.md"),
    ("create ticket", "Created local demo ticket TK-"),
    ("Qwen", "airplane mode", "password", "Wi-Fi"),
    ("SmolLM2", "Cedar Hall", "Room 12", "recycling.txt"),
]
results = []
with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw:
    db = Path(folder) / "tickets.sqlite3"
    with server(0, db) as httpd:
        Thread(target=httpd.serve_forever, daemon=True).start()
        browser = pw.chromium.launch(channel="chrome", headless=True)
        page = browser.new_page()
        page.goto(f"http://127.0.0.1:{httpd.server_port}/")
        for index, expected in enumerate(checks):
            if index == 4:
                page.set_viewport_size({"width":375,"height":720})
            page.locator("nav button").nth(index).click()
            box = page.locator("textarea")
            if index == 5:
                box.fill(box.input_value() + "my broken keyboard")
            question = box.input_value()
            if index % 2:
                box.press("Enter")
            else:
                page.locator("form button").click()
            page.wait_for_selector("textarea:enabled", timeout=120000)
            answer = page.locator("article").last.inner_text()
            print(question, answer[:100], flush=True)
            assert all(word in answer for word in expected), answer
            assert page.evaluate("document.body.scrollWidth <= innerWidth")
            results.append(dict(question=question, answer=answer))
            page.locator("#reset").click()
            assert page.locator("article").count() == 0
        browser.close()
        httpd.shutdown()
    with sqlite3.connect(db) as conn:
        assert conn.execute("SELECT issue,status FROM tickets").fetchall() == [("my broken keyboard","open")]
Path("training/evaluation/chat-checks.json").write_text(json.dumps(results, indent=2, ensure_ascii=False))
