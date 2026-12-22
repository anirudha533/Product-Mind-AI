"""Compare one and two passes in a continuous MLX LoRA run per model."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
TRAIN = ROOT / 'training'
WORK = TRAIN / 'adapters/epoch-study'
REPORT = TRAIN / 'evaluation/epochs'
N = 1526
EPOCHS = (1, 2)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(name):
    folder = WORK / name
    folder.mkdir(parents=True, exist_ok=True)
    config = folder / 'adapter_config.json'
    if not (folder / 'completed').exists():
        base = Path.home() / '.cache/novatech-mlx' / name
        # Match run.sh and save exactly at pass boundaries. No optimizer restart.
        command = [sys.executable, '-m', 'mlx_lm', 'lora', '--model', str(base),
                   '--train', '--data', 'training/prepared', '--mask-prompt',
                   '--fine-tune-type', 'lora', '--num-layers', '4', '--batch-size', '1',
                   '--iters', str(N * max(EPOCHS)), '--learning-rate', '0.0001',
                   '--max-seq-length', '2048', '--grad-checkpoint', '--steps-per-report',
                   '10', '--steps-per-eval', '100', '--val-batches', '16', '--save-every',
                   str(N), '--seed', '42', '--adapter-path', str(folder)]
        print('Training', name, flush=True)
        with (folder / 'train.log').open('w') as log:
            subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
        (folder / 'completed').touch()
    cfg = json.loads(config.read_text())
    assert cfg['iters'] == N * max(EPOCHS) and cfg['batch_size'] == 1
    assert cfg['lora_parameters'] == dict(rank=8, scale=20, dropout=0)
    results = []
    for epoch in EPOCHS:
        dest = folder / f'epoch-{epoch}'
        dest.mkdir(exist_ok=True)
        src = folder / f'{N * epoch:07d}_adapters.safetensors'
        shutil.copyfile(src, dest / 'adapters.safetensors')
        shutil.copyfile(config, dest / config.name)
        subprocess.run([sys.executable, 'training/tune.py', name, str(dest)], check=True)
        metric = json.loads((dest / 'validation.json').read_text())
        assert metric['replies'] == 190 and 0 <= metric['loss'] < 100
        results.append(dict(epoch=epoch, updates=N * epoch, sha256=digest(src), **metric))
    return results


def main():
    os.chdir(ROOT)
    os.environ.update(MLX_MPI_LIBNAME='/dev/null', PYTHONUNBUFFERED='1')
    hashes = json.loads((TRAIN / 'evaluation/clean-v2/selection.json').read_text())['split_hashes']
    for split in ('train', 'validation'):
        assert digest(ROOT / f'data/splits/{split}.jsonl') == hashes[split]
    subprocess.run([sys.executable, 'training/prepare.py'], check=True)
    inputs = {p.name: digest(p) for p in (TRAIN / 'prepared').glob('*.jsonl')}
    assert len((TRAIN / 'prepared/train.jsonl').read_text().splitlines()) == N
    WORK.mkdir(parents=True, exist_ok=True)
    manifest = WORK / 'inputs.json'
    if manifest.exists():
        assert json.loads(manifest.read_text()) == inputs
    manifest.write_text(json.dumps(inputs, indent=2))
    report = dict(prepared_sha256=inputs)
    for name in ('qwen', 'smol'):
        report[name] = run(name)
    REPORT.mkdir(parents=True, exist_ok=True)
    (REPORT / 'results.json').write_text(json.dumps(report, indent=2) + '\n')


if __name__ == '__main__':
    main()
