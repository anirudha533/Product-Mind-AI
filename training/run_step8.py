import run_app_v3 as runner
from run_app_v3 import ROOT,sha,sys,subprocess,json,re
import difflib
out=ROOT/'training/evaluation/step8'
cases=ROOT/'training/step8_cases.txt'
extra=ROOT/'training/step8_extra.txt'
def groups():
    groups=[[line.split('|') for line in block.splitlines()] for block in cases.read_text().strip().split('\n\n')]
    assert len(groups)==6 and all(len(g)==6 for g in groups)
    if sys.argv[1]=='final':
        groups.extend([[line.split('|') for line in block.splitlines()] for block in extra.read_text().strip().split('\n\n')])
        assert len(groups)==8 and all(len(g)==6 for g in groups)
    return groups
def freeze():
    norm=lambda q:' '.join(re.findall('[a-z0-9]+',q.lower()))
    old={norm(m['content']) for p in [ROOT/'data/expanded-v3/train.jsonl',ROOT/'data/splits/test.jsonl',ROOT/'data/splits/validation.jsonl'] for l in p.read_text().splitlines() for m in json.loads(l)['messages'] if m['role']=='user'}
    for p in [*cases.parent.glob('*cases.txt'),cases.parent/'unseen_v3.txt']:
        if p!=cases:old.update(norm(l.split('|')[1]) for l in p.read_text().splitlines() if '|' in l)
    for _,q,_ in sum(groups(),[]):
        assert not difflib.get_close_matches(norm(q),old,1,.82),q
        old.add(norm(q))
    out.mkdir(exist_ok=True)
    with (out/'cases.sha256').open('x') as f:f.write(sha(cases))
if __name__=='__main__':
    stage=sys.argv[1]
    runner.groups=groups
    runner.cases=cases
    runner.out=out/stage
    if stage=='final':
        if len(sys.argv)==2:
            norm=lambda s:' '.join(re.findall('[a-z0-9]+',s.lower()))
            old={norm(m['content']) for p in [ROOT/'data/expanded-v3/train.jsonl',ROOT/'data/splits/test.jsonl',ROOT/'data/splits/validation.jsonl'] for l in p.read_text().splitlines() for m in json.loads(l)['messages'] if m['role']=='user'}
            for p in [*cases.parent.glob('*cases.txt'),cases.parent/'unseen_v3.txt']:
                old.update(norm(l.split('|')[1]) for l in p.read_text().splitlines() if '|' in l)
            for _,q,_ in sum(groups()[6:],[]):
                assert not difflib.get_close_matches(norm(q),old,1,.82),q
                old.add(norm(q))
            with (out/'extra.sha256').open('x') as f:f.write(sha(extra))
        assert sha(extra)==(out/'extra.sha256').read_text()
    if len(sys.argv)>2:runner.run(*sys.argv[2:])
    else:
        if stage=='before':freeze()
        runner.out.mkdir()
        (runner.out/'cases.sha256').write_text((out/'cases.sha256').read_text())
        configs=[('qwen','new')] if stage=='before' else [('qwen','old'),('qwen','new'),('smol','new'),('smol','old')]
        for n,p in configs:subprocess.run([sys.executable,__file__,stage,n,p],check=True)
