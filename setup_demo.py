"""Prepare demo orders and install the two pinned public MLX releases."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3

ROOT = Path(__file__).resolve().parent


def orders():
    path = ROOT / 'data/orders.sqlite3'
    if path.exists():
        return
    with sqlite3.connect(path) as db:
        db.execute('CREATE TABLE orders (order_id TEXT PRIMARY KEY, status TEXT NOT NULL)')
        db.executemany('INSERT INTO orders VALUES (?,?)', [
            ('NT-2101', 'processing'), ('NT-2102', 'shipped'),
            ('NT-2103', 'delivered'), ('NT-2104', 'cancelled')])


def install():
    from huggingface_hub import snapshot_download
    from training.publish_adapters import BASES
    from urllib.request import urlopen
    import model_activation

    release = json.loads((ROOT/'final_release.json').read_text())
    adapters = ROOT/'training/adapters'
    for name, (base, rev) in BASES.items():
        weights = Path.home()/'.cache/novatech-mlx'/name
        if not (weights/'model.safetensors').exists():
            snapshot_download(base, revision=rev, local_dir=weights)
        info = release[name]
        # Keep the original Clean v2 Qwen available for rollback.
        versions = [(info['revision'], info['id'], info['sha256'])]
        if name == 'qwen':
            legacy = json.loads((ROOT/'training/evaluation/clean-v2/selection.json').read_text())
            versions.append(('a28a36bcafb3bd9820ad771072530a78d7214848','default',legacy[name]['sha256']))
        for revision, key, checksum in versions:
            path = adapters/'clean-v2'/name/'selected' if key=='default' else adapters/key
            path.mkdir(parents=True,exist_ok=True)
            for filename, expected in [('adapters.safetensors',checksum),('adapter_config.json',info['config_sha256'])]:
                target = path/filename
                if target.exists():
                    content = target.read_bytes()
                    if filename=='adapter_config.json':
                        cfg=json.loads(content)
                        clean={k:cfg[k] for k in ('fine_tune_type','lora_parameters','num_layers')}
                        clean['model']=base
                        content=(json.dumps(clean,indent=2)+'\n').encode()
                else:
                    url=f"https://huggingface.co/{info['repo']}/resolve/{revision}/{filename}"
                    with urlopen(url,timeout=120) as response:
                        content=response.read()
                if hashlib.sha256(content).hexdigest()!=expected:
                    raise ValueError(f"Unexpected checksum for {target}. Existing files preserved.")
                if not target.exists():
                    with target.open('xb') as stream:
                        stream.write(content)
        if not (adapters/(name+'-active.json')).exists():
            model_activation.activate(dict(model=name,id=info['id']))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--orders-only',action='store_true')
    args = parser.parse_args()
    orders()
    if not args.orders_only:
        install()
