"""Summarize reviewed outcomes, not keyword matches."""
from run_long import *
import statistics,csv
grades=json.loads((out/'review.json').read_text())
answers=[]; summary=[]
for phase,models in grades.items():
    key=cases if phase!='holdout' else ROOT/'training/holdout_cases.txt'
    assert sha(key)==(out/phase/'cases.sha256').read_text()
    labels=[l.split('|') for l in key.read_text().splitlines() if l]
    for name,grade in models.items():
        p=out/phase/(name+'.jsonl')
        assert sha(p)==grade['sha']
        rows=[json.loads(l) for l in p.read_text().splitlines()]
        assert len(rows)==len(labels)
        results=[]
        for i,((category,q,target),r) in enumerate(zip(labels,rows),1):
            assert r['id']==i and r['question']==q
            if category=='create_ticket':
                assert len(r['tickets'])==1 and r['tickets'][0][0] in r['answer'] and r['tickets'][0][1] in q.lower()
            results.append(dict(phase=phase,model=name,id=i,turn=r['turn'],category=category,question=q,target=target,
              answer=r['answer'],correct=i not in grade['errors'],unsupported=i in grade['unsupported'],
              generated=r['generated'],tool=r.get('tool',''),seconds=r['seconds']))
        answers.extend(results)
        for group,sub in [('all',results),('late turns',[r for r in results if r['turn']>4]),('generated',[r for r in results if r['generated']])]+[(k,[r for r in results if r['category']==k]) for k in ('memory','math','unknown')]:
            summary.append(dict(phase=phase,model=name,group=group,total=len(sub),correct=sum(r['correct'] for r in sub),unsupported=sum(r['unsupported'] for r in sub),avg_seconds=round(statistics.mean(r['seconds'] for r in sub),3)))
for filename,rows in [('summary',summary),('answers',answers)]:
    with (out/(filename+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
