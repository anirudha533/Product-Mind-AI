"""Browser test of real model instructions and local history in an isolated profile."""
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from unittest.mock import patch

from playwright.sync_api import sync_playwright
from chat import server
import playground

with TemporaryDirectory() as folder, server(0,Path(folder)/'tickets.db') as httpd, sync_playwright() as pw:
    Thread(target=httpd.serve_forever,daemon=True).start()
    browser=pw.chromium.launch(channel='chrome')
    page=browser.new_page()
    page.set_default_timeout(120000)
    page.on('dialog',lambda d:d.accept())
    page.on('pageerror',lambda e:print('Page error',e))
    page.goto(f'http://127.0.0.1:{httpd.server_port}/dashboard')
    requests=[]
    page.on('request',lambda r:requests.append(r.url) if r.url.endswith('/run') else None)
    def compare(question,prompt):
        page.fill('#question',question)
        page.fill('#systemPrompt',prompt)
        page.select_option('#tokens','64')
        with patch.object(playground,'generate_one',wraps=playground.generate_one) as generate:
            with page.expect_response('**/run') as response:
                page.click('#run')
            data=response.value.json()
            page.wait_for_selector('#run:enabled')
            assert [call.args[0] for call in generate.call_args_list]==['qwen','smol']
            for call in generate.call_args_list:
                system=call.args[1][0]
                assert system['role']=='system' and system['content'].startswith(prompt)
                assert data['reference'] in system['content']
        print(question,data,flush=True)
        assert all(r.get('answer') and r.get('adapter') for r in data['results'])
        return data
    prompt='Answer in one short English sentence. Include the building and room number.'
    desk=compare('Where is the NovaTech recycling desk located?',prompt)
    assert all('Room 12' in r['answer'] for r in desk['results'])
    ticket=compare('Please open a ticket for my broken keyboard.','Give the ticket number in English.')
    assert ticket['source']=='Tool · create_ticket'
    page.reload()
    page.set_viewport_size({'width':375,'height':760})
    opens=page.locator('#historyList').get_by_text('Open',exact=True)
    for i,data in enumerate([ticket,desk]):
        opens.nth(i).click()
        assert page.locator('.answer').all_text_contents()==[r['answer'] for r in data['results']]
        assert data['source'] in page.inner_text('#status')
        assert page.locator('pre').text_content()==data['reference']
        assert page.evaluate('document.body.scrollWidth<=innerWidth')
    assert len(requests)==2 and page.input_value('#systemPrompt')==prompt
    page.click('#clearPrompt')
    assert page.input_value('#systemPrompt')==''
    page.uncheck('#remember')
    page.uncheck('#rag')
    page.uncheck('#tools')
    compare('What is the secret word?', 'The secret word is MAPLE. Answer with just the secret word.')
    assert opens.count()==2
    page.locator('#historyList').get_by_text('Delete',exact=True).first.click()
    assert opens.count()==1
    page.click('#clearHistory')
    page.reload()
    page.wait_for_selector('#historyList p')
    assert opens.count()==0
    print('PASS')
    browser.close()
    httpd.shutdown()
