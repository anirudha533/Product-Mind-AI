"""Run each fixed-model arm in a fresh process. No gold messages go to inference."""
import hashlib, json, os, resource, subprocess, sys, tempfile, time
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUT=Path(os.environ.get('PRODUCTMIND_EVAL_DIR', ROOT/'training/evaluation/step11'))
OUT.mkdir(parents=True,exist_ok=True)
ARMS=['original','original-rag','tuned','tuned-rag','agent']
MODELS=['qwen','smol']
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
def questions():
    p=ROOT/'data/splits/test.jsonl'
    assert sha(p)==json.loads((ROOT/'training/evaluation/clean-v2/selection.json').read_text())['split_hashes']['test']
    return [[m['content'] for m in json.loads(line)['messages'] if m['role']=='user'] for line in p.read_text().splitlines()]
def run(name,arm):
    import mlx.core as mx
    from mlx_lm import generate
    import ask_novatech as app,conversation,policy_context,agent_tools
    tuned=arm in ('tuned','tuned-rag','agent')
    from model_activation import digest
    release=json.loads((ROOT/'final_release.json').read_text())[name]
    key=release['id']
    path=ROOT/'training/adapters'/key if key!='default' else ROOT/'training/adapters/clean-v2'/name/'selected'
    assert sha(path/'adapters.safetensors')==release['sha256']
    from training.publish_adapters import BASES
    cfg=json.loads((path/'adapter_config.json').read_text())
    clean={k:cfg[k] for k in ('fine_tune_type','lora_parameters','num_layers')}
    clean['model']=BASES[name][0]
    assert hashlib.sha256((json.dumps(clean,indent=2)+'\n').encode()).hexdigest()==release['config_sha256']
    model,tok=app.load_version(name,tuned,key,digest(path) if key!='default' else '')
    generate(model,tok,prompt='Hello',max_tokens=2)
    products=json.loads((ROOT/'products.json').read_text())
    policy=ROOT/'return-policy.md'
    if arm.endswith('rag') or arm=='agent':
        app.rank_documents('Hello',products,policy)
    original_route=app.route_tool
    original_retrieve=app.retrieve
    def tool(q,database=None):
        result=original_route(q,db)
        if result:
            row.update(tool=result[0],tool_input=q,tool_output=result[1])
        return result
    def retrieve(q,*args,**kwargs):
        source,body=original_retrieve(q,*args,**kwargs)
        row.update(search=q,source=source,reference=body if source else '')
        return source,body
    def fixed(q,content,selected):
        row['generated']=True
        return name,app.tuned_answer(name,q,content)
    app.route_tool=policy_context.route_tool=tool
    app.retrieve=retrieve
    app.routed_answer=fixed
    app.load_tuned=lambda *args: (model,tok)
    filename=OUT/f'{name}-{arm}.jsonl'
    qs=questions()
    assert len(qs)==150 and sum(map(len,qs))==170
    done=0
    if filename.exists():
        done=len(filename.read_text().splitlines())
    with tempfile.TemporaryDirectory() as temp, filename.open('a') as f:
        db=Path(temp)/'tickets.db'
        index=0
        for line,turns in enumerate(qs,1):
            if index+len(turns)<=done:
                index+=len(turns)
                continue
            memory={}
            history=[]
            for turn,q in enumerate(turns,1):
                index+=1
                row=dict(line=line,turn=turn,question=q,generated=False)
                mx.reset_peak_memory()
                start=time.perf_counter()
                if arm=='agent':
                    a,memory=conversation.chat_turn(q,memory,db)
                else:
                    system='You are NovaTech’s support assistant. Answer in English. Be concise. If you lack information, say so. Ask for missing details when needed.'
                    if arm.endswith('rag'):
                        query=' '.join(turns[:turn])
                        ranked=app.rank_documents(query,products,policy)
                        row['search']=query
                        if ranked and ranked[0][0]>=.30:
                            source,body=ranked[0][2:]
                            row.update(source=source,reference=body)
                            system+=' Use only the following reference for company facts.\n\nNovaTech reference material:\n'+body
                        else:
                            system+=' No matching reference was found.'
                    history.append(dict(role='user',content=q))
                    messages=[dict(role='system',content=system)]+history
                    prompt=tok.apply_chat_template(messages,tokenize=False,add_generation_prompt=True)
                    a=generate(model,tok,prompt=prompt,max_tokens=96).strip()
                    history.append(dict(role='assistant',content=a))
                    row['generated']=True
                mx.synchronize()
                row.update(answer=a,seconds=time.perf_counter()-start,peak_mlx=mx.get_peak_memory(),peak_rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
                if index>done:
                    print(json.dumps(row,ensure_ascii=False),file=f,flush=True)
            if line%25==0:print(name,arm,line,index,flush=True)
if __name__=='__main__':
    if len(sys.argv)==3:
        run(*sys.argv[1:])
    else:
        for arm in ARMS:
            for name in MODELS:
                subprocess.run([sys.executable,__file__,name,arm],check=True)
