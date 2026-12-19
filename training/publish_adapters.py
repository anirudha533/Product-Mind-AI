"""Prepare and test locally. Pass --publish to update the two existing public repositories."""
import hashlib
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from huggingface_hub import HfApi, snapshot_download
from mlx_lm import load, generate

HERE = Path(__file__).resolve().parent
BASES = {
    "qwen": ("mlx-community/Qwen2.5-1.5B-Instruct-4bit","8b403126fc14f14cfc99bb4cfa72ecbc129ea677"),
    "smol": ("Irfanuruchi/SmolLM2-1.7B-Instruct-MLX-4bit","8804903a4d9dc29fd7edf893168988760f4e73a6")
}
FILES = ["adapter_config.json","adapters.safetensors","README.md"]
api = HfApi(endpoint="https://huggingface.co")


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def prepare(key, repo):
    base, revision = BASES[key]
    local = Path.home()/".cache/novatech-mlx"/key
    info = api.model_info(base,revision=revision,files_metadata=True,token=False)
    weights = next(f for f in info.siblings if f.rfilename=='model.safetensors')
    assert sha(local/'model.safetensors')==weights.lfs.sha256
    selection = json.loads((HERE/'evaluation/clean-v2/selection.json').read_text())[key]
    src = HERE/'adapters/clean-v2'/key/'selected'
    assert sha(src/FILES[1]) == selection['sha256']
    dest = HERE/'releases'/repo.split('/')[-1]
    dest.mkdir(parents=True,exist_ok=True)
    config = json.loads((src/'adapter_config.json').read_text())
    clean = {k:config[k] for k in ['fine_tune_type','lora_parameters','num_layers']}
    clean['model']=base
    (dest/FILES[0]).write_text(json.dumps(clean,indent=2)+'\n')
    (dest/FILES[1]).write_bytes((src/FILES[1]).read_bytes())
    for filename in FILES[:2]:
        assert b"/Users/" not in (dest/filename).read_bytes()
    score = json.loads((HERE/'evaluation/clean-v2/scores.json').read_text())[key]
    (dest/'README.md').write_text(f"""---
base_model: {base}
library_name: mlx
language:
- en
tags:
- mlx
- lora
- customer-support
---
# ProductMind AI · NovaTech · {base.split('/')[1]}

An MLX-LM LoRA adapter for a fictional English customer support demo. Requires the matching 4-bit base weights and Apple Silicon. This is not a standalone model or a PEFT adapter.

Training used 1,526 assistant responses prepared from 1,200 conversations, including manually prepared examples and synthetic scenarios informed by [Customer Support Ticket Dataset](https://www.kaggle.com/datasets/suraj520/customer-support-ticket-dataset). Rank 8, four layers. Validation selected the 32-step continuation at learning rate 0.00002, batch size 2.

## Run locally

Install mlx-lm==0.32.2 and huggingface_hub, then run:

```python
from huggingface_hub import snapshot_download
from mlx_lm import load, generate
base = snapshot_download("{base}", revision="{revision}")
adapter = snapshot_download("{repo}")
model, tok = load(base, adapter_path=adapter)
messages = [
    {{"role":"system","content":"Answer in English using only the reference. Reference: The NovaTech recycling desk is in Cedar Hall, Room 12."}},
    {{"role":"user","content":"Where is the NovaTech recycling desk located?"}},
]
prompt = tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
print(generate(model, tok, prompt=prompt, max_tokens=64))
```

## Evaluation and limitations

On 190 reference-assisted turns from 150 synthetic test conversations, {score['new_exact']} matched exactly after normalization or tool JSON parsing and {score['new_correct']} were judged correct including equivalent wording. These results use recorded history, not a live application. Verify facts and tool arguments before use. No live tools, search index, customer database or training examples are included.

Adapter SHA-256: `{sha(dest/FILES[1])}`
""")
    return dest


def check(key,path):
    from safetensors import safe_open
    model,tok = load(str(Path.home()/'.cache/novatech-mlx'/key),adapter_path=str(path))
    import mlx.core as mx
    from mlx.utils import tree_flatten
    params=dict(tree_flatten(model.parameters()))
    with safe_open(str(path/FILES[1]),framework="mlx") as f:
        count=len(f.keys())
        assert count and all(mx.array_equal(params[k], f.get_tensor(k)).item() for k in f.keys())
    rows=[]
    for line in (HERE.parent/'data/splits/test.jsonl').read_text().splitlines()[:2]:
        messages=json.loads(line)['messages']
        prompt=tok.apply_chat_template(messages[:-1],tokenize=False,add_generation_prompt=True)
        answer=generate(model,tok,prompt=prompt,max_tokens=128).strip()
        rows.append(dict(question=messages[-2]['content'],answer=answer,expected=messages[-1]['content']))
        saved = (HERE/'evaluation/clean-v2'/f'{key}-optimized.jsonl').read_text().splitlines()
        assert answer == json.loads(saved[len(rows)-1])['answer'].strip(), rows
    print(key,count,"tensors loaded, two replies reproduced",flush=True)
    return dict(tensors=count,checks=rows,sha256=sha(path/FILES[1]))


if __name__=="__main__":
    publish=sys.argv[1:]==["--publish"]
    owner="anirudha533"
    if publish and api.whoami()['name'] != owner:
        raise RuntimeError("Sign into the project Hugging Face account")
    packages={}
    for key,(base,_) in BASES.items():
        repo=owner+"/ProductMind-NovaTech-"+base.split('/')[1].split('-Instruct')[0]+"-MLX-LoRA"
        path=prepare(key,repo)
        packages[key]=(repo,path)
        (HERE/'evaluation'/f'{key}-release.json').write_text(json.dumps(check(key,path),indent=2))
    if publish:
        for key,(repo,path) in packages.items():
            prior=json.loads((HERE/'evaluation'/f'{key}-published.json').read_text())
            assert repo == prior['repo']
            commit=api.upload_folder(repo_id=repo,folder_path=path,allow_patterns=FILES,parent_commit=prior["revision"],
                                     commit_message="Release validated NovaTech MLX LoRA adapter")
            with TemporaryDirectory() as tmp:
                downloaded=Path(snapshot_download(repo,revision=commit.oid,local_dir=tmp,token=False,allow_patterns=FILES))
                for file in FILES:
                    assert sha(downloaded/file)==sha(path/file)
                result=check(key,downloaded)
                result.update(repo=repo,revision=commit.oid)
                (HERE/'evaluation'/f'{key}-published.json').write_text(json.dumps(result,indent=2))
                print(f"https://huggingface.co/{repo}",flush=True)
