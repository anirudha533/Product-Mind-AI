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
    release = "https://github.com/anirudha533/Product-Mind-AI/releases/download/clean-v2"
    checks = json.loads((ROOT/'training/evaluation/clean-v2/assets.json').read_text())
    for name, (base, rev) in BASES.items():
        weights = Path.home()/'.cache/novatech-mlx'/name
        if not (weights/'model.safetensors').exists():
            snapshot_download(base, revision=rev, local_dir=weights)
        path = ROOT/'training/adapters/clean-v2'/name/'selected'
        path.mkdir(parents=True,exist_ok=True)
        for filename in ('adapters.safetensors','adapter_config.json'):
            asset = f'{name}-{filename}'
            target = path/filename
            if target.exists() and hashlib.sha256(target.read_bytes()).hexdigest()==checks[asset]:
                continue
            if target.exists() and filename == 'adapter_config.json':
                # Training stores additional run metadata in the original config.
                config = json.loads(target.read_text())
                clean = {k: config[k] for k in ('fine_tune_type','lora_parameters','num_layers')}
                clean['model'] = base
                if hashlib.sha256((json.dumps(clean,indent=2)+'\n').encode()).hexdigest()==checks[asset]:
                    continue
            if target.exists():
                raise ValueError(f'Preserving existing local file at {target}. Move it before reinstalling.')
            with urlopen(f'{release}/{asset}', timeout=90) as response:
                content = response.read()
            if hashlib.sha256(content).hexdigest()!=checks[asset]:
                raise ValueError(f'Unexpected checksum for {asset}')
            target.write_bytes(content)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--orders-only',action='store_true')
    args = parser.parse_args()
    orders()
    if not args.orders_only:
        install()
