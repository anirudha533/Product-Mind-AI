from run_fresh import *
import run_fresh as runner
cases=ROOT/'training/long_cases.txt'
out=ROOT/'training/evaluation/long-v1'
def verify():
    groups=[[s.split('|') for s in block.splitlines()] for block in cases.read_text().strip().split('\n\n')]
    norm=lambda s:' '.join(re.findall('[a-z0-9]+',s.lower()))
    old={norm(m['content']) for p in (ROOT/'data/splits').glob('*.jsonl') if p.stem!='provenance' for l in p.read_text().splitlines() for m in json.loads(l)['messages'] if m['role']=='user'}
    old.update(norm(l.split('|')[1]) for l in (ROOT/'training/fresh_cases.txt').read_text().splitlines() if l)
    assert len(groups)==6 and all(len(g)==8 for g in groups)
    for g in groups:
        for _,q,_ in g:
            assert not difflib.get_close_matches(norm(q),old,1,.79),q
            old.add(norm(q))
    return groups
if __name__=='__main__':
    phase=sys.argv[1]
    runner.out=out/phase
    runner.cases=cases
    runner.verify=verify
    runner.out.mkdir(parents=True,exist_ok=True)
    if len(sys.argv)==2:
        verify()
        if phase=='before':
            with (out/'cases.sha256').open('x') as f:f.write(sha(cases))
        assert sha(cases)==(out/'cases.sha256').read_text()
        (runner.out/'cases.sha256').write_text(sha(cases))
        for name in ['qwen','smol']:subprocess.run([sys.executable,__file__,phase,name],check=True)
    else:run(sys.argv[2])
