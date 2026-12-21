"""Browser integration test with temporary documents, real Ollama, Chroma and MLX."""
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from unittest.mock import patch

from playwright.sync_api import sync_playwright
from reportlab.pdfgen.canvas import Canvas
import ask_novatech as app
from chat import server

cases = [
    ("events.md", "# Registration\nWorkshop registration closes Friday.\n# Venue\nThe robotics workshop is in Maple Hall.", "Where is the robotics workshop?", "Venue", "Maple Hall"),
    ("bikes.txt", "Bicycle parking is in the green courtyard.", "Where is bicycle parking?", "paragraph 1", "green courtyard"),
    ("museum.csv", "event,location\nFossil exhibition,Granite Gallery", "Where is the fossil exhibition?", "row 2", "Granite Gallery"),
    ("garden.json", '[{"service":"Seed exchange","location":"Orchid Pavilion"}]', "Where is the seed exchange?", "$[0]", "Orchid Pavilion"),
    ("music.pdf", None, "Where is the violin recital?", "page 1", "Birch Theatre"),
]
with TemporaryDirectory() as tmp, sync_playwright() as pw, server(0) as httpd:
    root = Path(tmp)
    (root/"training").symlink_to(app.ROOT/"training",target_is_directory=True)
    shutil.copytree(app.ROOT/'knowledge', root/'knowledge', ignore=shutil.ignore_patterns('uploads'))
    for f in ('products.json','return-policy.md'):
        shutil.copy(app.ROOT/f,root/f)
    browser = pw.chromium.launch(channel='chrome')
    page = browser.new_page()
    page.set_default_timeout(120000)
    Thread(target=httpd.serve_forever, daemon=True).start()
    url = f'http://127.0.0.1:{httpd.server_port}'
    with patch.object(app,'ROOT',root), patch('playground.ROOT',root):
        page.goto(url+'/dashboard')
        def submit(path, code):
            page.set_input_files('#documentFile',path)
            with page.expect_response('**/upload') as resp:
                page.click('#uploadButton')
            assert resp.value.status==code,resp.value.text()
            page.wait_for_selector('#uploadButton:enabled')
        for name,content,*_ in cases:
            path = root/name
            if content:
                path.write_text(content)
            else:
                pdf=Canvas(str(path))
                pdf.drawString(60,700,'The violin recital is in Birch Theatre.')
                pdf.save()
            submit(path,200)
        submit(path,400)
        bad=root/'broken.json'
        bad.write_text('{')
        submit(bad,400)
        assert not (root/'knowledge/uploads/broken.json').exists()
        page.reload()
        page.uncheck('#tools')
        for name,_,question,location,fact in cases:
            source=f'knowledge/uploads/{name} — {location}'
            page.fill('#question',question)
            with page.expect_response('**/run') as res:
                page.click('#run')
            row=res.value.json()
            print(question,row['source'],[r.get('answer') for r in row['results']],flush=True)
            page.wait_for_selector('#run:enabled')
            assert row['source']==source and source in page.inner_text('#status')
            assert fact in row['reference'] and fact in page.inner_text('pre')
            assert all(fact.lower() in r['answer'].lower() for r in row['results'])
        page.goto(url)
        for name,_,question,location,fact in cases:
            page.fill('textarea',question)
            page.press('textarea','Enter')
            page.wait_for_selector('textarea:enabled')
            answer=page.locator('article').last.inner_text()
            print(answer,flush=True)
            assert f'knowledge/uploads/{name} — {location}' in answer and fact.lower() in answer.lower()
            page.click('#reset')
    browser.close()
    httpd.shutdown()
