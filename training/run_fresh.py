import sys,json,re,difflib,time,tempfile,sqlite3,subprocess
from five_way import ROOT,sha
from pathlib import Path
out=ROOT/'training/evaluation/fresh-v1'
cases=ROOT/'training/fresh_cases.txt'
def verify():
    groups=[[s.split('|') for s in block.splitlines()] for block in cases.read_text().strip().split('\n\n')]
    norm=lambda s:' '.join(re.findall('[a-z0-9]+',s.lower()))
    old={norm(m['content']) for p in (ROOT/'data/splits').glob('*.jsonl') if p.stem!='provenance' for l in p.read_text().splitlines() for m in json.loads(l)['messages'] if m['role']=='user'}
    qs=[norm(q) for group in groups for _,q,_ in group]
    assert len(groups)==12 and len(set(qs))==len(qs)==60
    for i,q in enumerate(qs):
        assert not difflib.get_close_matches(q,old.union(qs[:i]),1,.79),q
    return groups
def run(name):
    import mlx.core as mx,ask_novatech as app,conversation,policy_context
    from mlx_lm import generate
    model,tok=app.load_version(name,True,'default','')
    app.load_tuned=lambda *args:(model,tok)
    generate(model,tok,prompt='Hello',max_tokens=2)
    app.rank_documents('Hello',json.loads((ROOT/'products.json').read_text()),ROOT/'return-policy.md')
    route=app.route_tool
    def logtool(q,database=None):
        res=route(q,db)
        if res: row.update(tool=res[0],tool_input=q,tool_result=res[1])
        return res
    def fixed(q,c,s):
        row.update(generated=True,reference=c,resolved=q)
        return name,app.tuned_answer(name,q,c)
    app.route_tool=policy_context.route_tool=logtool
    app.routed_answer=fixed
    assert sha(cases)==(out/'cases.sha256').read_text()
    with tempfile.TemporaryDirectory() as tmp,(out/(name+'.jsonl')).open('x') as f:
        for i,group in enumerate(verify(),1):
            memory={}
            db=Path(tmp)/f'{i}.db'
            for j,(_,q,_) in enumerate(group,1):
                row=dict(id=(i-1)*len(group)+j,conversation=i,turn=j,question=q,generated=False)
                mx.synchronize()
                start=time.perf_counter()
                a,memory=conversation.chat_turn(q,memory,db)
                mx.synchronize()
                row.update(seconds=time.perf_counter()-start,answer=a,state=memory)
                if db.exists():
                    with sqlite3.connect(db) as cx:row['tickets']=cx.execute('select id,issue from tickets').fetchall()
                    cx.close()
                print(json.dumps(row),file=f,flush=True)
            print(name,i,flush=True)
if __name__=='__main__':
    if len(sys.argv)==1:
        verify()
        with (out/'cases.sha256').open('x') as f:f.write(sha(cases))
        for name in ('qwen','smol'):subprocess.run([sys.executable,__file__,name],check=True)
    else:run(sys.argv[1])
