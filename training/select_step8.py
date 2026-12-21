"""Apply the local selection after paired review. Preserve both previous IDs."""
from score_step8 import *
import shutil
import model_activation as registry
def choose():
    rows=[r for r in score() if r['group']=='all' and r['stage']=='final']
    assert len(rows)==4
    return {name:min([r for r in rows if r['model']==name],key=lambda r:(-r['correct'],r['unsupported'],r['avg_seconds'])) for name in registry.MODELS}
def select():
    selected=choose()
    backup=out/'previous.json'
    with backup.open('x') as stream:
        json.dump({name:registry.active(name) for name in registry.MODELS},stream,indent=2)
    for name,r in selected.items():
        phase=r['adapter']
        checksum=json.loads((out/'final'/phase/(name+'-drafts.json')).read_text())['adapter']
        key='default'
        if phase=='new':
            source=registry.ADAPTERS/'expanded-v3'/name
            assert sha(source/'adapters.safetensors')==checksum
            key=f'{name}-dashboard-{checksum[:12]}'
            dest=registry.ADAPTERS/key
            dest.mkdir(exist_ok=True)
            for filename in ('adapters.safetensors','adapter_config.json','train.log'):
                target=dest/filename
                if target.exists():assert sha(source/filename)==sha(target)
                else:shutil.copy2(source/filename,target)
            cfg=json.loads((dest/'adapter_config.json').read_text())
            settings=dict(model=name,steps=cfg['iters'],rate=str(cfg['learning_rate']),batch=cfg['batch_size'],layers=cfg['num_layers'])
            (dest/'settings.json').write_text(json.dumps(settings))
            registry.candidate(name,key)
        else:
            assert sha(registry.ADAPTERS/'clean-v2'/name/'selected'/'adapters.safetensors')==checksum
        r.update(id=key,sha256=checksum)
        registry.activate(dict(model=name,id=key))
        assert registry.active(name)[0]==key
        print(name,phase,key,flush=True)
    (out/'selection.json').write_text(json.dumps(selected,indent=2))
if __name__=='__main__':select()
