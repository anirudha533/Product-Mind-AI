"""Test settings, persistence, and command dispatch without starting a training job."""
import tempfile
from pathlib import Path
from threading import Thread
from unittest.mock import patch

from playwright.sync_api import sync_playwright
from chat import server
import training_control as controller

with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw, server(0) as httpd:
    Thread(target=httpd.serve_forever, daemon=True).start()
    browser = pw.chromium.launch(channel="chrome")
    page = browser.new_page()
    page.on('dialog', lambda dialog: dialog.accept())
    page.goto(f"http://127.0.0.1:{httpd.server_port}/dashboard")
    page.click('a[href="#training"]')
    page.select_option('#trainModel','smol')
    page.select_option('#rate','0.00002')
    page.select_option('#batch','2')
    page.select_option('#layers','8')
    page.fill('#steps','32')
    page.click('#save')
    page.reload()
    page.click('a[href="#training"]')
    assert page.input_value('#steps')=='32' and '64 training' in page.inner_text('#estimate')
    destination = Path(tmp)/'training/adapters'
    destination.mkdir(parents=True)
    with patch.object(controller,'ROOT',Path(tmp)), patch.object(controller.subprocess,'Popen') as launch:
        launch.return_value.poll.return_value = None
        page.click('#launch')
        page.wait_for_selector('#job:text("Running")',timeout=5000)
        args=launch.call_args.args[0]
        assert args[args.index('--model')+1].endswith('/smol')
        for k,v in [('--iters','32'),('--learning-rate','0.00002'),('--batch-size','2'),('--num-layers','8')]:
            assert args[args.index(k)+1]==v
        assert page.is_disabled('#launch')
        print('PASS: saved and restored settings; checked training arguments and duplicate-run lock (mock launch)')
    browser.close()
    httpd.shutdown()
