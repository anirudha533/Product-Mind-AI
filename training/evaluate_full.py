"""Score each reply separately using the recorded preceding conversation."""
import json
import time
from pathlib import Path
from mlx_lm import load, generate

root = Path(__file__).resolve().parents[1]
data = root / "data/splits"
out = root / "training/evaluation"
out.mkdir(exist_ok=True)
categories = {r['line']:r['category'] for r in map(json.loads, (data/'provenance.jsonl').read_text().splitlines()) if r['split']=='test'}
cases = []
for i,line in enumerate((data/'test.jsonl').read_text().splitlines(),1):
    record = json.loads(line)
    history = []
    for msg in record['messages']:
        role = msg['role']
        content = msg.get('content','')
        if role == 'system' and record.get('tools'):
            content += '\nAvailable tools: ' + json.dumps(record['tools'])
            content += '\nTo call a tool, output <tool_call>{"name":"...","arguments":{...}}</tool_call>.'
        if 'tool_calls' in msg:
            content = '<tool_call>'+json.dumps(msg['tool_calls'][0]['function'])+'</tool_call>'
        if role == 'tool':
            content = msg['name']+': '+content
        if role == 'assistant':
            cases.append((i,categories[i],history.copy(),content))
        history.append(dict(role=role,content=content))
assert len(categories)==150 and len(cases)==190
for run in ['qwen-20261218-183922','smol-20261218-191554']:
    name = run.split('-')[0]
    for variant in ['original','tuned']:
        path = out/f'{name}-{variant}.jsonl'
        adapter = str(root/'training/adapters'/run) if variant=='tuned' else None
        model,tok = load(str(Path.home()/'.cache/novatech-mlx'/name),adapter_path=adapter)
        generate(model,tok,prompt='Hello',max_tokens=2)
        with path.open('w') as f:
            for i,category,history,expected in cases:
                prompt = tok.apply_chat_template(history, tokenize=False,add_generation_prompt=True)
                start = time.perf_counter()
                answer = generate(model,tok,prompt=prompt,max_tokens=128)
                seconds = time.perf_counter()-start
                print(json.dumps(dict(line=i,category=category,turn=len(history),expected=expected,answer=answer,seconds=seconds)),file=f,flush=True)
        del model,tok
