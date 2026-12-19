"""Generate the first test reply from each category with and without the adapter."""
import json
import sys
from pathlib import Path
from mlx_lm import load, generate

root = Path(__file__).resolve().parents[1]
model_name, run_path = sys.argv[1:]
data = root / 'data/splits'
cases = {}
rows = (data / 'test.jsonl').read_text().splitlines()
for line in (data / 'provenance.jsonl').read_text().splitlines():
    entry = json.loads(line)
    category = entry['category']
    if entry['split'] != 'test' or category in cases:
        continue
    record = json.loads(rows[entry['line'] - 1])
    prompt = record['messages'][:2]
    target = record['messages'][2]
    if 'tools' in record:
        prompt[0]['content'] += '\nAvailable tools: ' + json.dumps(record['tools'])
        prompt[0]['content'] += '\nTo call a tool, output <tool_call>{"name":"...","arguments":{...}}</tool_call>.'
    cases[category] = dict(line=entry['line'], prompt=prompt, expected=target)
assert len(cases) == 7
for label, adapter in [('original', None), ('fine_tuned', run_path)]:
    model, tokenizer = load(str(Path.home()/'.cache/novatech-mlx'/model_name), adapter_path=adapter)
    for case in cases.values():
        prompt = tokenizer.apply_chat_template(case['prompt'], tokenize=False, add_generation_prompt=True)
        case[label] = generate(model, tokenizer, prompt=prompt, max_tokens=100)
    del model, tokenizer
(Path(run_path)/'holdout.json').write_text(json.dumps(cases, indent=2)+'\n')
