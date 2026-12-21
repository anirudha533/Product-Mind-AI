from run_fresh import *
import csv,statistics
from collections import Counter
groups=verify()
assert sha(cases)==(out/'cases.sha256').read_text()
labels=json.loads((out/'review.json').read_text())
paired=[];summary=[];tools=[]
for name,d in labels.items():
    p=out/(name+'.jsonl')
    assert sha(p)==d['hash']
    rows=[json.loads(l) for l in p.read_text().splitlines()]
    assert len(rows)==60
    scores=[]
    for i,(r,(t,q,expected)) in enumerate(zip(rows,sum(groups,[])),1):
        assert r['question']==q and r['id']==i
        error=d['errors'].get(str(i),'')
        reason=d['unsupported'].get(str(i),'')
        scores.append(dict(model=name,id=i,conversation=r['conversation'],turn=r['turn'],question=q,target=expected,
            expected_tool=t,actual_tool=r.get('tool','-'),generated=r['generated'],answer=r['answer'],
            correct=not error,error=error,unsupported=reason,seconds=round(r['seconds'],5)))
    paired+=scores
    for t in sorted(set(r['expected_tool'] for r in scores)-{'-'}):
        sub=[r for r in scores if r['expected_tool']==t]
        tools.append(dict(model=name,tool=t,total=len(sub),selected=sum(r['actual_tool']==t for r in sub),correct=sum(r['correct'] and r['actual_tool']==t for r in sub)))
    for label,sub in [('all',scores),('generated',[r for r in scores if r['generated']]),('other',[r for r in scores if not r['generated']]),('later',[r for r in scores if r['turn']>1]),('tool requests',[r for r in scores if r['expected_tool']!='-'])]:
        times=[r['seconds'] for r in sub]
        summary.append(dict(model=name,group=label,total=len(sub),correct=sum(r['correct'] for r in sub),unsupported=sum(bool(r['unsupported']) for r in sub),mean=round(statistics.mean(times),4),median=round(statistics.median(times),4)))
for label,records in [('answers',paired),('summary',summary),('tools',tools)]:
    with (out/(label+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=records[0]);w.writeheader();w.writerows(records)
