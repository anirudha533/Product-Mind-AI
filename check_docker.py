"""Check a running docker-mac.sh instance with real browser requests."""
import json
import subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright

url = "http://127.0.0.1:8780"
rows = []
with sync_playwright() as pw:
    browser = pw.chromium.launch(channel="chrome")
    page = browser.new_page()
    page.goto(url+"/dashboard")
    page.wait_for_selector("#releaseCards article")
    assert page.locator("#releaseCards strong").all_text_contents()==["95.8%","95.8%"]
    assert all(v in page.inner_text("#releaseCards") for v in ("Expanded v3","Clean v2","0.515","0.699"))
    page.wait_for_selector("#metrics table")
    page.wait_for_selector("#cleanMetrics table")
    assert all(v in page.inner_text("#cleanMetrics") for v in ("90.00%", "76.32%"))
    page.wait_for_function("document.querySelector('#job').textContent.length > 0")
    page.select_option('#mode','both')
    with page.expect_response("**/run",timeout=120000) as response:
        page.click('#run')
    result = response.value.json()
    page.wait_for_selector('#run:enabled',timeout=120000)
    assert [r["model"] for r in result["results"]]==["qwen","smol"]
    release=json.loads(Path('final_release.json').read_text())
    assert all(r['adapter']==release[r['model']]['id'] for r in result["results"])
    assert "recycling.txt" in result["source"]
    assert all("Room 12" in r["answer"] for r in result["results"])
    assert page.locator('.answer').all_text_contents()==[r["answer"] for r in result["results"]]
    rows.append(dict(question=page.input_value('#question'),result=result))
    print(result,flush=True)
    page.goto(url)
    for question, expected in [
        ("Where is the NovaTech recycling desk located?",["Cedar Hall","Room 12","recycling.txt"]),
        ("My NovaBook won’t connect to wireless internet. What should I try?",["airplane mode","password","Wi-Fi"]),
        ("Search for NovaBook Air",["search products","Lightweight"]),
        ("Is it in stock?",["check inventory","8 units"]),
        ("I dropped my NovaBook Air. Is it covered?",["check warranty","excluded"]),
        ("Compare NovaBook Air and NovaBook Pro",["compare products","8 GB","16 GB"]),
        ("Where is my order NT-2102?",["track order","shipped"]),
    ]:
        page.fill("textarea",question)
        page.press("textarea","Enter")
        page.wait_for_selector("textarea:enabled",timeout=120000)
        answer=page.locator("article").last.inner_text()
        print(answer[:75],flush=True)
        if "Room 12" in expected or "password" in expected:
            assert any(model in answer for model in ("Qwen","SmolLM2")),answer
        assert all(term in answer for term in expected),answer
        rows.append(dict(question=question,answer=answer))
    browser.close()
script = """
from tempfile import TemporaryDirectory
from conversation import chat_turn
with TemporaryDirectory(dir='/state') as tmp:
    q='Open a ticket for my broken keyboard'
    db=tmp+'/tickets.sqlite3'
    assert 'Created local demo ticket' in chat_turn(q,{},db)[0]
    assert 'Existing open demo ticket' in chat_turn(q,{},db)[0]
"""
subprocess.run(['docker','compose','exec','-T','app','python','-c',script],check=True)
rows.append(dict(test="Isolated ticket creation and duplicate detection inside container",passed=True))
Path("training/evaluation/docker-checks.json").write_text(json.dumps(rows,indent=2,ensure_ascii=False))
print("PASS")
