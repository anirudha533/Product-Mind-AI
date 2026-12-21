"""Matched full chat benchmark with isolated adapters and ticket storage."""
from five_way import ROOT,sha
import json,sys,re,subprocess
import run_fresh as runner
out=ROOT/'training/evaluation/app-v3'
cases=ROOT/'training/app_v3_cases.txt'
def groups():
    data=[[line.split('|') for line in block.splitlines()] for block in cases.read_text().strip().split('\n\n')]
    assert len(data)==8 and all(len(g)==6 for g in data)
    return data
def run(name,phase):
    import ask_novatech as app,mlx_lm
    dest=out/phase
    dest.mkdir(exist_ok=True)
    assert sha(cases)==(out/'cases.sha256').read_text()
    (dest/'cases.sha256').write_text(sha(cases))
    adapter=ROOT/'training/adapters'/('expanded-v3' if phase=='new' else 'clean-v2')/name
    if phase=='old':adapter=adapter/'selected'
    checksum=sha(adapter/'adapters.safetensors')
    previous=ROOT/f'training/evaluation/unseen-v3/{name}-{phase}.jsonl'
    assert checksum==json.loads(previous.read_text().splitlines()[0])['adapter']
    original=mlx_lm.generate
    drafts=[]
    def capture(*args,**kwargs):
        value=original(*args,**kwargs)
        if kwargs.get('max_tokens')!=2: drafts.append(value.strip())
        return value
    mlx_lm.generate=capture
    app.load_version=lambda *args:mlx_lm.load(str(__import__('pathlib').Path.home()/'.cache/novatech-mlx'/name),adapter_path=str(adapter))
    runner.out,runner.cases,runner.verify=dest,cases,groups
    runner.run(name)
    rows=list(map(json.loads,(dest/(name+'.jsonl')).read_text().splitlines()))
    assert len(drafts)==sum(r['generated'] for r in rows)
    (dest/(name+'-drafts.json')).write_text(json.dumps(dict(adapter=checksum,drafts=drafts),indent=2))
if __name__=='__main__':
    if len(sys.argv)>1:run(*sys.argv[1:])
    else:
        out.mkdir(exist_ok=True)
        groups()
        with (out/'cases.sha256').open('x') as f:f.write(sha(cases))
        for name,phase in [('qwen','old'),('qwen','new'),('smol','new'),('smol','old')]:
            subprocess.run([sys.executable,__file__,name,phase],check=True)
