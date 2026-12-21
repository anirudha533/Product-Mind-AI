"""Real short MLX runs with the dashboard's downloadable sample."""
import json
from threading import Thread
from playwright.sync_api import sync_playwright
from chat import server
from training_control import ROOT
from safetensors import safe_open

with sync_playwright() as pw, server(0) as httpd:
    Thread(target=httpd.serve_forever, daemon=True).start()
    browser = pw.chromium.launch(channel="chrome")
    page = browser.new_page()
    page.on('dialog', lambda dialog: dialog.accept())
    page.goto(f"http://127.0.0.1:{httpd.server_port}/dashboard")
    page.click('a[href="#training"]')
    page.set_input_files('#datasetFile',ROOT/'training/sample-en.jsonl')
    with page.expect_response('**/dataset') as result:
        page.click('#prepareDataset')
    d=result.value.json()
    print(d,flush=True)
    assert [d[k] for k in ('train','valid','test')]==[16,2,2]
    assert page.input_value('#steps')=='16'
    assert page.input_value('#dataset')==d['id']
    path=ROOT/'training/custom'/d['id']
    rows=[line for file in path.glob('*.jsonl') for line in file.read_text().splitlines()]
    assert sorted(rows)==sorted((ROOT/'training/sample-en.jsonl').read_text().splitlines())
    for model in ['qwen','smol']:
        page.select_option('#trainModel',model)
        page.select_option('#batch','2')
        page.fill('#steps','2')
        with page.expect_response('**/train') as response:
            page.click('#launch')
        folder=ROOT/response.value.json()['path']
        page.wait_for_function("document.querySelector('#job').textContent.match(/Completed|Failed/)",timeout=180000)
        log=(folder/'train.log').read_text()
        print(model,folder.name,log[-500:],flush=True)
        assert 'Completed' in page.inner_text('#job') and ('train_loss' in log or 'Train loss' in log)
        cfg=json.loads((folder/'adapter_config.json').read_text())
        assert d['id'] in cfg['data'] and cfg['iters']==2
        with safe_open(str(folder/'adapters.safetensors'),framework='numpy') as weights:
            assert weights.keys()
    browser.close()
    httpd.shutdown()
