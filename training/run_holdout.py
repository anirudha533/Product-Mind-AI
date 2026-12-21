import run_long as bench
from run_long import *
if __name__=='__main__':
    runner.cases=ROOT/'training/holdout_cases.txt'
    runner.out=out/'holdout'
    runner.out.mkdir(exist_ok=True)
    def verify_holdout():
        original=bench.verify()
        groups=[[s.split('|') for s in block.splitlines()] for block in runner.cases.read_text().strip().split('\n\n')]
        norm=lambda s:' '.join(re.findall('[a-z0-9]+',s.lower()))
        old={norm(m['content']) for p in (ROOT/'data/splits').glob('*.jsonl') if p.stem!='provenance' for l in p.read_text().splitlines() for m in json.loads(l)['messages'] if m['role']=='user'}
        old.update(norm(l.split('|')[1]) for l in (ROOT/'training/fresh_cases.txt').read_text().splitlines() if l)
        old.update(norm(q) for _,q,_ in sum(original,[]))
        assert len(groups)==2 and all(len(g)==8 for g in groups)
        for _,q,_ in sum(groups,[]):
            assert not difflib.get_close_matches(norm(q),old,1,.79),q
            old.add(norm(q))
        return groups
    runner.verify=verify_holdout
    if len(sys.argv)==1:
        verify_holdout()
        with (runner.out/'cases.sha256').open('x') as f:f.write(sha(runner.cases))
        for n in ('qwen','smol'): subprocess.run([sys.executable,__file__,n],check=True)
    else:run(sys.argv[1])
