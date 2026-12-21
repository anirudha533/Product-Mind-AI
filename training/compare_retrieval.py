"""Paired comparison. Unchanged answers inherit the previous assessment."""
from score_five_way import GOLD, OUT as OLD, MODELS, norm,body,score,read,sha
from pathlib import Path
import json, csv, statistics, sys
NEW=OLD.parent/'retrieval-v2'
ARMS=('tuned-rag','agent')

def inspect(key):
    ref=json.loads((OLD/'review.json').read_text())[key]
    prior=OLD/(key+'.jsonl')
    assert sha(prior)==ref['sha256']
    before=read(prior)
    after=read(NEW/(key+'.jsonl'))
    known=set(ref['accepted_nonexact'])
    pending={}
    rows=[]
    for i,(g,b,a) in enumerate(zip(GOLD,before,after),1):
        assert all(g[k]==a[k]==b[k] for k in ('line','turn','question'))
        assert all(a.get(k)==b.get(k) for k in ['tool','tool_input','search'])
        x,y=score(b,g),score(a,g)
        old=x['exact'] or i in known
        same=norm(body(a['answer']))==norm(body(b['answer']))
        if not same and not y['exact']:
            pending[i]=(g['expected'],body(a['answer']))
        rows.append(dict(id=i,model_run=key,question=g['question'],expected=g['expected'],category=g['category'],
            old_correct=old,new_correct=y['exact'] or (same and old),
            old_exact=x['exact'],new_exact=y['exact'],old_hit=x['hit'],new_hit=y['hit'],
            old_seconds=b['seconds'],new_seconds=a['seconds'],source=a.get('source',''),old_answer=b['answer'],new_answer=a['answer']))
    return rows,pending

def compare():
    summary=[]
    all_rows=[]
    reviews=json.loads((NEW/'reviews.json').read_text())
    for arm in ARMS:
        for model in MODELS:
            key=model+'-'+arm
            rows,pending=inspect(key)
            review=reviews[key]
            assert len(rows)==170 and review['sha256']==sha(NEW/(key+'.jsonl'))
            assert sorted(pending)==review['reviewed'] and set(review['accepted'])<=set(pending)
            for i in review['accepted']:
                rows[i-1]['new_correct']=True
            all_rows.extend(rows)
            def counts(k):return sum(bool(r[k]) for r in rows)
            item=dict(run=key,total=len(rows),labelled_searches=sum(r['old_hit'] is not None for r in rows))
            for side in ['old','new']:
                for metric in ('correct','exact','hit'):
                    field=side+'_'+metric
                    item[field]=counts(field)
                item[side+'_seconds']=round(statistics.mean(r[side+'_seconds'] for r in rows),3)
            item['gains']=sum(r['new_correct'] and not r['old_correct'] for r in rows)
            item['losses']=sum(r['old_correct'] and not r['new_correct'] for r in rows)
            summary.append(item)
    for filename,items in [('comparison',summary),('paired_answers',all_rows)]:
        with (NEW/(filename+'.csv')).open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(items[0]))
            writer.writeheader()
            writer.writerows(items)
    return summary,all_rows
if __name__=='__main__':
    if len(sys.argv)>1:
        rows,pending=inspect(sys.argv[1])
        for i,(e,a) in pending.items():
            print(i,e[:38],'|',a.replace('\n',' ')[:115])
        print(len(rows),len(pending))
    else:
        print(compare()[0])
