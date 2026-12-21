from run_app_v3 import out,cases,groups,sha,json,re
import csv,statistics
labels=sum(groups(),[])
tools={'create_ticket','track_order','search_products','check_inventory','compare_products','check_warranty'}
def clean(text):
    return re.sub(r'TK-\w+','TK',re.sub(r'^(?:Model|Tool): [^\n]+\n','',text).split('\nSource')[0].strip())
def read(name,phase):
    return list(map(json.loads,(out/phase/(name+'.jsonl')).read_text().splitlines()))
def score():
    assert sha(cases)==(out/'cases.sha256').read_text()
    reviewed=json.loads((out/'review.json').read_text())
    allrows=[];summary=[];toolrows=[]
    for name in ('qwen','smol'):
        for phase in ('old','new'):
            rows=read(name,phase)
            assert len(rows)==len(labels)
            d=reviewed[name+'-'+phase]
            assert d['sha']==sha(out/phase/(name+'.jsonl'))
            drafts=iter(json.loads((out/phase/(name+'-drafts.json')).read_text())['drafts'])
            results=[]
            for i,(r,(tag,q,target)) in enumerate(zip(rows,labels),1):
                assert i==r['id'] and q==r['question']
                if tag=='create_ticket':
                    assert len(r['tickets'])==1 and r['tickets'][0][0] in r['answer'] and r['tickets'][0][1] in q.lower()
                draft=next(drafts) if r['generated'] else ''
                results.append(dict(model=name,phase=phase,id=i,turn=r['turn'],category=tag,question=q,target=target,
                    answer=r['answer'],correct=i not in d['errors'],unsupported=i in d['unsupported'],
                    actual_tool=r.get('tool',''),generated=r['generated'],draft=draft,
                    replaced=r['generated'] and draft!=clean(r['answer']),seconds=r['seconds']))
            allrows.extend(results)
            for tool in sorted(tools):
                selected=[r for r in results if r['category']==tool]
                toolrows.append(dict(model=name,phase=phase,tool=tool,required=len(selected),called=sum(r['actual_tool']==tool for r in selected),successful=sum(r['correct'] and r['actual_tool']==tool for r in selected)))
            for tag,sub in [('all',results),('generated',[r for r in results if r['generated']]),('unchanged drafts',[r for r in results if r['generated'] and not r['replaced']]),('tools',[r for r in results if r['category'] in tools]),('later turns',[r for r in results if r['turn']>1])]+[(t,[r for r in results if r['category']==t]) for t in ['math','memory','unknown','support','lookup']]:
                summary.append(dict(model=name,phase=phase,group=tag,total=len(sub),correct=sum(r['correct'] for r in sub),unsupported=sum(r['unsupported'] for r in sub),mean_seconds=round(statistics.mean(r['seconds'] for r in sub),3) if sub else None))
    for file,items in [('answers',allrows),('summary',summary),('tools',toolrows)]:
        with (out/(file+'.csv')).open('w',newline='') as f:
            w=csv.DictWriter(f,fieldnames=items[0]);w.writeheader();w.writerows(items)
if __name__=='__main__':score()
