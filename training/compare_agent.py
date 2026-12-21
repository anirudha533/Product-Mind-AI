"""Pair Step 2 and Step 3 by conversation and turn. Reuse unchanged grades."""
from score_five_way import GOLD,OUT,body,norm,read,score,sha
import csv,json,statistics,sys
base=OUT.parent/'grounded-v1'
out=OUT.parent/'agent-v3'
prior=list(csv.DictReader((base/'paired_answers.csv').open()))
def inspect(k):
    old=read(base/(k+'.jsonl'))
    new=read(out/(k+'.jsonl'))
    labels=[r for r in prior if r['run']==k]
    rows=[]
    for i,(g,b,a,r) in enumerate(zip(GOLD,old,new,labels),1):
        assert all(g[f]==a[f]==b[f] for f in ['question','line','turn'])
        assert b['answer']==r['new_answer']
        before=r['after']=='True'
        x,y=score(b,g),score(a,g)
        changed=norm(body(a['answer']))!=norm(body(b['answer']))
        rows.append(dict(run=k,id=i,turn=a['turn'],question=a['question'],expected=g['expected'],
            before=before,after=before if not changed else y['exact'],review=changed and not y['exact'],
            old_tool=b.get('tool'),new_tool=a.get('tool'),old_search=x['tool_success'],new_search=y['tool_success'],
            old_flag=x['flag'],new_flag=y['flag'],old_seconds=b['seconds'],new_seconds=a['seconds'],
            old_answer=b['answer'],new_answer=a['answer']))
    return rows

def report():
    decisions=json.loads((out/'review.json').read_text())
    pairs=[]; summary=[]
    for k,d in decisions.items():
        rows=inspect(k)
        assert len(rows)==170 and d['sha256']==sha(out/(k+'.jsonl'))
        assert d['changed']==[r['id'] for r in rows if r['review']]
        for r in rows:
            if r['review']:r['after']=r['id'] not in d['rejected']
        pairs.extend(rows)
        agg={key:sum(bool(r[key]) for r in rows) for key in ('before','after','old_search','new_search','old_flag','new_flag')}
        for key in ('before','after'):
            agg[key+'_followups']=sum(r[key] for r in rows if r['turn']>1)
        agg['losses']=sum(r['before'] and not r['after'] for r in rows)
        agg['seconds']=round(statistics.mean(r['new_seconds'] for r in rows),3)
        summary.append(dict(run=k,**agg))
    for name,values in [('comparison',summary),('paired_answers',pairs)]:
        with (out/(name+'.csv')).open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=values[0]);writer.writeheader();writer.writerows(values)
    print(*summary,sep='\n')
if __name__=='__main__':
    if len(sys.argv)>1:
        for r in inspect(sys.argv[1]):
            if r['review']:print(r['id'],r['expected'][:23],body(r['new_answer'])[:100])
    else: report()
