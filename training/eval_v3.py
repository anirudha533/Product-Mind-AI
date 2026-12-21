"""Matched raw-adapter test. Each run has independent generated history."""
import sys,subprocess,json,difflib,hashlib,re,time
from pathlib import Path
root=Path(__file__).resolve().parents[1]
train=root/'training'
out=train/'evaluation/unseen-v3'
cases=train/'unseen_v3.txt'
out.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return list(map(json.loads,p.read_text().splitlines()))
def groups():
    for block in cases.read_text().strip().split('\n\n'):
        ref,*lines=block.splitlines()
        yield ref[1:],[s.split('|') for s in lines]
def freeze():
    norm=lambda q:' '.join(re.findall('[a-z0-9]+',q.lower()))
    paths=list((root/'data/splits').glob('*.jsonl'))+[root/'data/expanded-v3/train.jsonl',train/'prepared-v3/train.jsonl',train/'prepared-v3/valid.jsonl']
    old={norm(m['content']) for p in paths for r in read(p) for m in r.get('messages',[]) if m['role']=='user'}
    for p in train.glob('*cases.txt'):
        old.update(norm(l.split('|')[1]) for l in p.read_text().splitlines() if '|' in l)
    corpus=' '.join(p.read_text() for p in paths)
    count=len(old)
    for ref,qs in groups():
        assert len(qs)==5
        for code in re.findall(r'[A-Z]{2}-[0-9]+',ref):assert code not in corpus,code
        for _,q,_ in qs:
            n=norm(q)
            assert not difflib.get_close_matches(n,old,1,.79),q
            old.add(n)
    assert len(old)-count==40
    with (out/'freeze.json').open('x') as f:
        json.dump(dict(cases=sha(cases),previous_questions=count,files={str(p.relative_to(root)):sha(p) for p in paths}),f,indent=2)
def infer(model,phase):
    from mlx_lm import load,generate
    import mlx.core as mx
    a=train/'adapters'
    adapter=a/'clean-v2'/model/'selected' if phase=='old' else a/'expanded-v3'/model
    digest=sha(adapter/'adapters.safetensors')
    old=json.loads((train/'evaluation/clean-v2/selection.json').read_text())[model]['sha256']
    assert (digest==old)==(phase=='old')
    if phase=='new':
        assert '144' in (adapter/'train.log').read_text()[-500:]
    net,tok=load(str(Path.home()/'.cache/novatech-mlx'/model),adapter_path=str(adapter))
    generate(net,tok,prompt='Hello',max_tokens=2)
    with (out/f'{model}-{phase}.jsonl').open('x') as f:
        for g,(ref,qs) in enumerate(groups()):
            msgs=[dict(role='system',content="You are NovaTech’s support assistant. Answer in English using only the supplied reference. Ask for missing details when needed. If a fact is unavailable, say so.\n\nNovaTech reference material:\n"+ref)]
            for i,(_,q,_) in enumerate(qs):
                msgs.append(dict(role='user',content=q))
                prompt=tok.apply_chat_template(msgs,tokenize=False,add_generation_prompt=True)
                mx.synchronize();start=time.perf_counter()
                answer=generate(net,tok,prompt=prompt,max_tokens=96).strip()
                mx.synchronize();secs=time.perf_counter()-start
                msgs.append(dict(role='assistant',content=answer))
                print(json.dumps(dict(id=g*5+i+1,question=q,answer=answer,seconds=secs,adapter=digest)),file=f,flush=True)
            print(model,phase,g+1,flush=True)
if __name__=='__main__':
    if sys.argv[1:]==['freeze']:freeze()
    else:
        manifest=json.loads((out/'freeze.json').read_text())
        assert sha(cases)==manifest['cases'] and all(sha(root/k)==v for k,v in manifest['files'].items())
        if len(sys.argv)>1:infer(*sys.argv[1:])
        else:
            for model in ('qwen','smol'):
                for phase in ('old','new'):
                    subprocess.run([sys.executable,__file__,model,phase],check=True)
