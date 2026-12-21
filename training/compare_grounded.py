"""Compare paired replies to the saved Step 1 grading, including numeric flags."""
from score_five_way import GOLD,OUT,read,score,body,norm,sha
import csv,json,statistics,sys
base=OUT.parent/'retrieval-v2'
out=OUT.parent/'grounded-v1'
def compare():
    prior=list(csv.DictReader((base/'paired_answers.csv').open()))
    decisions=json.loads((out/'review.json').read_text())
    results=[]
    pairs=[]
    for k in dict.fromkeys(r['model_run'] for r in prior):
        old=read(base/(k+'.jsonl'))
        new=read(out/(k+'.jsonl'))
        grades=[r for r in prior if r['model_run']==k]
        assert len(old)==len(new)==len(grades)==len(GOLD)==170
        group=[]
        for i,(g,b,a,r) in enumerate(zip(GOLD,old,new,grades),1):
            assert r['new_answer']==b['answer']
            assert all(g[f]==b[f]==a[f] for f in ['question','line','turn'])
            x,y=score(b,g),score(a,g)
            same=norm(body(a['answer']))==norm(body(b['answer']))
            before=r['new_correct']=='True'
            after=before if same else y['exact'] or i not in decisions[k]['rejected_changed']
            group.append(dict(run=k,id=i,question=g['question'],expected=g['expected'],before=before,after=after,
                    old_flag=x['flag'],new_flag=y['flag'],old_seconds=b['seconds'],new_seconds=a['seconds'],
                    old_answer=b['answer'],new_answer=a['answer']))
        assert sha(out/(k+'.jsonl'))==decisions[k]['sha256']
        pairs.extend(group)
        results.append(dict(run=k,**{key:sum(r[key] for r in group) for key in ['before','after','old_flag','new_flag']},
             losses=sum(r['before'] and not r['after'] for r in group),
             mean_seconds=round(statistics.mean(r['new_seconds'] for r in group),3)))
    for name,rows in [('comparison',results),('paired_answers',pairs)]:
        with (out/(name+'.csv')).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
    print(*results,sep='\n')
if __name__=='__main__':compare()
