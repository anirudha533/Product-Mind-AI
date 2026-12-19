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
    tuning = ROOT / 'training/tuning'
    index = tuning / 'results.json'
    config = json.loads(index.read_text()) if index.exists() else {}
    for name, (base, rev) in BASES.items():
        weights = Path.home()/'.cache/novatech-mlx'/name
        if not (weights/'model.safetensors').exists():
            snapshot_download(base, revision=rev, local_dir=weights)
        if name not in config:
            config[name] = {'best':'published'}
        path = tuning/name/config[name]['best']
        if config[name]['best'] != 'published':
            if not (path/'adapters.safetensors').exists():
                raise FileNotFoundError(path)
            continue
        release = json.loads((ROOT/'training/evaluation'/f'{name}-published.json').read_text())
        snapshot_download(release['repo'],revision=release['revision'],local_dir=path,
                          allow_patterns=['adapter_config.json','adapters.safetensors'])
        if hashlib.sha256((path/'adapters.safetensors').read_bytes()).hexdigest()!=release['sha256']:
            raise ValueError(f'Unexpected adapter checksum for {name}')
    index.write_text(json.dumps(config,indent=2)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--orders-only',action='store_true')
    args = parser.parse_args()
    orders()
    if not args.orders_only:
        install()
