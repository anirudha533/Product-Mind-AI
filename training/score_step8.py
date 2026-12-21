from run_step8 import cases,extra,out,sha,json,ROOT
from score_app_v3 import clean,tools
import csv,statistics
questions=[l.split('|') for p in [cases,extra] for l in p.read_text().splitlines() if l]
def runs():
    yield 'before','new','qwen'
    for model in ('qwen','smol'):
        for phase in ('old','new'):
            yield 'final',phase,model

def path(stage,phase,model):
    return out/stage/phase/(model+'.jsonl')

def load(stage,phase,model):
    return list(map(json.loads,path(stage,phase,model).read_text().splitlines()))

def score():
    assert sha(cases)==(out/'cases.sha256').read_text() and sha(extra)==(out/'extra.sha256').read_text()
    reviews=json.loads((out/'review.json').read_text())
    summary=[];answers=[]
    for stage,phase,name in runs():
        rows=load(stage,phase,name)
        assert len(rows)==(36 if stage=='before' else 48)
        d=reviews[f'{stage}-{phase}-{name}']
        assert d['sha']==sha(path(stage,phase,name))
        rec=[]
        for i,(r,(tag,q,goal)) in enumerate(zip(rows,questions),1):
            assert r['id']==i and r['question']==q
            if tag=='create_ticket':
                assert len(r['tickets'])==1 and r['tickets'][0][0] in r['answer'] and r['tickets'][0][1] in q.lower()
            rec.append(dict(stage=stage,adapter=phase,model=name,id=i,tag=tag,question=q,target=goal,answer=r['answer'],correct=i not in d['errors'],unsupported=i in d['unsupported'],tool=r.get('tool',''),generated=r['generated'],seconds=r['seconds']))
        answers.extend(rec)
        for label,subset in [('all',rec),('paired',rec[:36]),('extra',rec[36:]),('tools',[r for r in rec if r['tag'] in tools])]+[(tag,[r for r in rec if r['tag']==tag]) for tag in ('math','lookup','memory','unknown')]:
            if not subset:continue
            summary.append(dict(stage=stage,adapter=phase,model=name,group=label,count=len(subset),correct=sum(r['correct'] for r in subset),unsupported=sum(r['unsupported'] for r in subset),avg_seconds=round(statistics.mean(r['seconds'] for r in subset),3)))
    for key,items in [('summary',summary),('answers',answers)]:
        with (out/(key+'.csv')).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=items[0]);w.writeheader();w.writerows(items)
    return summary
if __name__=='__main__':score()
