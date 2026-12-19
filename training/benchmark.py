"""Score each reply separately using the recorded preceding conversation."""
import json
import time
import argparse
from pathlib import Path
from mlx_lm import load, generate

root = Path(__file__).resolve().parents[1]
data = root / "data/splits"
parser = argparse.ArgumentParser()
parser.add_argument('model', choices=['qwen', 'smol'])
parser.add_argument('--adapter', type=Path)
parser.add_argument('--output', type=Path)
args = parser.parse_args()
if args.adapter and not args.output:
    parser.error("Specify a separate --output folder when comparing new weights")
out = args.output or root / "training/evaluation/split-audit"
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
import sys
import resource
import mlx.core as mx
sys.path.insert(0,str(root))
from ask_novatech import load_tuned
name = args.model
assert name in ('smol','qwen')
if args.adapter:
    model,tok = load(str(Path.home()/'.cache/novatech-mlx'/name), adapter_path=str(args.adapter))
else:
    model,tok = load_tuned(name)
generate(model,tok,prompt='Hello',max_tokens=2)
with (out/f'{name}-optimized.jsonl').open('w') as f:
    size = 8 if name == "qwen" and out.resolve() == (root / "training/evaluation/clean-v2").resolve() else 1
    offset = 0
    while offset < len(cases):
        group = cases[offset:offset+size]
        offset += len(group)
        prompts = [tok.apply_chat_template(c[2], tokenize=False, add_generation_prompt=True)
                   for c in group]
        start = time.perf_counter()
        if size > 1:
            from mlx_lm.generate import batch_generate
            tokens = [tok.encode(p, add_special_tokens=tok.bos_token is None
                                 or not p.startswith(tok.bos_token)) for p in prompts]
            answers = batch_generate(model, tok, tokens, max_tokens=128).texts
            if offset == 0:
                sample = [generate(model, tok, prompt=p, max_tokens=128) for p in prompts[:3]]
                if sample != list(answers[:3]):
                    print("Batch check differed, reverting to individual generation", flush=True)
                    size = 1
                else:
                    print("Batch check passed", flush=True)
        if size == 1:
            answers = [generate(model, tok, prompt=p, max_tokens=128) for p in prompts]
        elapsed = time.perf_counter()-start
        for (i,category,history,expected), answer in zip(group, answers, strict=True):
            timing = (dict(seconds=elapsed) if len(group)==1 else
                      dict(group_seconds=elapsed, group_size=len(group)))
            print(json.dumps(dict(line=i,category=category,turn=len(history),expected=expected,
                                  answer=answer,peak_mlx=mx.get_peak_memory(),
                                  peak_rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                                  **timing)),file=f,flush=True)
