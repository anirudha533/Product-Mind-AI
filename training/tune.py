"""Tune continuation settings using training examples and fixed validation histories."""
import json
import os
import random
import shutil
import subprocess
import sys
from pathlib import Path

os.environ['MLX_MPI_LIBNAME'] = '/dev/null'
from mlx_lm import load
from mlx_lm.tuner.datasets import ChatDataset
from mlx_lm.tuner.trainer import evaluate

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'tuning'
RUNS = {'qwen':'qwen-20261218-183922','smol':'smol-20261218-191554'}
def rows(name):
    return list(map(json.loads,(ROOT/'prepared'/f'{name}.jsonl').read_text().splitlines()))

def train(base, destination, rate, batch):
    destination.mkdir(exist_ok=True)
    steps = 64 // batch
    command = [sys.executable,'-m','mlx_lm','lora','--model',str(base),
               '--train','--data',str(OUT/'sample'),'--mask-prompt','--num-layers','4',
               '--batch-size',str(batch),'--iters',str(steps),'--learning-rate',str(rate),
               '--max-seq-length','2048','--grad-checkpoint','--save-every',str(steps//2),
               '--val-batches','1','--steps-per-eval','100','--seed','42',
               '--resume-adapter-file',str(destination.parent.parent/'baseline'/'adapters.safetensors'),
               '--adapter-path',str(destination)]
    with (destination/'train.log').open('w') as log:
        subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,check=True)

def score(name,folder):
    import mlx.core as mx
    import mlx.nn as nn
    model, tok = load(str(Path.home()/'.cache/novatech-mlx'/name),adapter_path=str(folder))
    valid = ChatDataset(rows('valid'),tok,mask_prompt=True)
    batches = [valid.process(row) for row in valid._data]
    assert len(batches)==190 and all(0 < off < len(t) <= 2048 for t,off in batches)
    # Batch size one allows scoring only the reference answer positions.
    def answer_loss(model, batch, lengths):
        start, end = lengths.tolist()[0]
        logits = model(batch[:, :end-1])[:, start-1:end-1, :]
        targets = batch[:, start:end]
        ce = nn.losses.cross_entropy(logits.astype(mx.float32),targets)
        return ce.mean(), mx.array(end-start)
    loss = evaluate(model,batches,1,-1,loss=answer_loss)
    print(name,folder.name,loss,flush=True)
    (folder/'validation.json').write_text(json.dumps(dict(loss=loss,replies=len(batches)))+'\n')

if __name__=='__main__':
    if len(sys.argv)>1:
        score(sys.argv[1],Path(sys.argv[2]))
        sys.exit()
    sample=OUT/'sample'
    sample.mkdir(parents=True,exist_ok=True)
    selected=random.Random(47).sample(rows('train'),64)
    (sample/'train.jsonl').write_text(''.join(json.dumps(x)+'\n' for x in selected))
    shutil.copy(ROOT/'prepared/valid.jsonl',sample/'valid.jsonl')
    for name, run in RUNS.items():
        parent=OUT/name
        baseline=parent/'baseline'
        baseline.mkdir(parents=True,exist_ok=True)
        for filename in ['adapters.safetensors','adapter_config.json']:
            shutil.copy(ROOT/'adapters'/run/filename,baseline/filename)
        def measure(path):
            if not (path/'validation.json').exists():
                subprocess.run([sys.executable,__file__,name,str(path)],check=True)
        measure(baseline)
        for rate,batch in [(0.00002,1),(0.0001,1),(0.00002,2),(0.0001,2)]:
            label=f'lr{rate}-batch{batch}'
            dest=parent/'runs'/label
            dest.parent.mkdir(exist_ok=True)
            if not (dest/'adapters.safetensors').exists():
                train(Path.home()/'.cache/novatech-mlx'/name,dest,rate,batch)
            for count in (32,64):
                candidate=parent/f'{label}-examples{count}'
                candidate.mkdir(exist_ok=True)
                shutil.copy(dest/'adapter_config.json',candidate/'adapter_config.json')
                shutil.copy(dest/f'{count//batch:07d}_adapters.safetensors',candidate/'adapters.safetensors')
                measure(candidate)
