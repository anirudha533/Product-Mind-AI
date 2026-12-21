"""Replay the final promotion check on recorded customer-facing replies."""
from compare_grounded import *
from grounded import check_promotion
results=[]
for f in sorted(out.glob('*.jsonl')):
    rows=read(f)
    for i,(a,g) in enumerate(zip(rows,GOLD),1):
        answer=body(a['answer'])
        checked=check_promotion(a.get('search',a['question']),a.get('reference',''),answer)
        if checked!=answer:
            assert i==len(rows) or rows[i]['line']!=a['line']
            results.append(dict(run=f.stem,id=i,question=g['question'],expected=g['expected'],original=answer,checked=checked))
with (out/'promotions.csv').open('w',newline='') as fp:
    w=csv.DictWriter(fp,fieldnames=results[0])
    w.writeheader();w.writerows(results)
print(*results,sep='\n')
