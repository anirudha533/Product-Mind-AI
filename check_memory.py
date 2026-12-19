"""Run browser follow-up checks with Playwright and Chrome."""
import json
import tempfile
from pathlib import Path
from threading import Thread

from playwright.sync_api import sync_playwright
from chat import server

results = []


def ask(page, question, expected):
    box = page.locator("textarea")
    box.fill(question)
    box.press("Enter")
    page.wait_for_selector("textarea:enabled", timeout=90000)
    answer = page.locator("article").last.inner_text()
    print(question, answer[:140], flush=True)
    assert expected in answer, answer
    results.append(dict(question=question, answer=answer, expected=expected))


with tempfile.TemporaryDirectory() as folder, sync_playwright() as pw, server(0, Path(folder)/"tickets.db") as httpd:
    Thread(target=httpd.serve_forever, daemon=True).start()
    browser = pw.chromium.launch(channel="chrome")
    context = browser.new_context()
    page = context.new_page()
    page.goto(f"http://127.0.0.1:{httpd.server_port}/")
    ask(page, "I want to buy NovaBook Air.", "Lightweight")
    other = context.new_page()
    other.goto(page.url)
    ask(other, "Is it in stock?", "Which product")
    ask(page, "How much RAM does it have?", "8 GB")
    ask(page, "What about the Pro?", "16 GB")
    ask(page, "Is it in stock?", "out of stock")
    ask(page, "And the Air?", "8 units")
    ask(page, "Is it covered by warranty?", "12 months")
    ask(page, "I dropped it.", "excluded")
    page.locator("#reset").click()
    ask(page, "How much RAM does it have?", "Which product")
    ask(page, "NovaBook Pro", "16 GB")
    ask(page, "Where is my order NT-2102?", "shipped")
    ask(page, "Has it shipped?", "NT-2102")
    page.reload()
    ask(page, "Has it shipped?", "provide your order ID")
    ask(page, "Compare NovaBook Air and NovaBook Pro", "512 GB")
    ask(page, "Is it in stock?", "Which product")
    page.locator("#reset").click()
    ask(page, "Can I return my smartwatch after 20 days?", "Which product")
    ask(page, "NovaWatch Fit", "20 days since delivery")
    ask(page, "From delivery.", "No, outside")
    ask(page, "Correction: it arrived 10 days ago.", "Yes, within")
    ask(page, "Does my warranty cover screen damage?", "no warranty terms")
    page.locator("#reset").click()
    ask(page, "Does my warranty cover screen damage?", "Which product")
    ask(page, "NovaBook Air", "confirmed?")
    ask(page, "I dropped it.", "excluded")
    ask(page, "Which laptop is best for programming?", "development")
    ask(page, "My smartphone is overheating.", "phone-temperature.md")
    browser.close()
    httpd.shutdown()
Path("training/evaluation/memory-checks.json").write_text(json.dumps(results, indent=2, ensure_ascii=False))
