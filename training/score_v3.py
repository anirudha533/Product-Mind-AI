"""Produce paired and category results from reviewed model transcripts."""
from eval_v3 import *
import csv,statistics,collections
reviews=json.loads((out/'review.json').read_text())
assert sha(cases)==json.loads((out/'freeze.json').read_text())['cases']
gold=sum([qs for ref,qs in groups()],[])
summaries=[];details=[]
for name in ['qwen','smol']:
    results={}
    for phase in ('old','new'):
        key=f'{name}-{phase}'
        file=out/(key+'.jsonl')
        review=reviews[key]
        assert review['sha']==sha(file)
        assert len(read(file))==len(gold)==40
        assert set(review['unsupported'])<=set(review['errors'])
        records=[]
        for i,(row,(category,q,expected)) in enumerate(zip(read(file),gold),1):
            assert row['question']==q and row['id']==i
            records.append(dict(id=i,model=name,phase=phase,category=category,question=q,expected=expected,
                answer=row['answer'],correct=i not in review['errors'],unsupported=i in review['unsupported'],seconds=row['seconds']))
        results[phase]=records
        details+=records
        for cat in ['all']+sorted(set(r['category'] for r in records)):
            selected=[r for r in records if cat=='all' or cat==r['category']]
            summaries.append(dict(model=name,phase=phase,category=cat,n=len(selected),correct=sum(r['correct'] for r in selected),
                unsupported=sum(r['unsupported'] for r in selected),mean_seconds=round(statistics.mean(r['seconds'] for r in selected),3)))
    print(name,collections.Counter((a['correct'],b['correct']) for a,b in zip(results['old'],results['new'])))
for label,rows in [('scores',summaries),('answers',details)]:
    with (out/(label+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
