"""Tune two fresh full-epoch runs and score their validation winners in isolation.

Run training/prepare.py first. For an existing run, pass the directory containing
the two per-model log files and their success markers from the full runs.
"""

import argparse
import hashlib
import json
import os
import random
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PROJECT = ROOT.parent
REPORT = ROOT / "evaluation/clean-v2"
PYTHON = sys.executable
MODELS = ("qwen", "smol")
FILES = ("adapter_config.json", "adapters.safetensors")
# Same examples and seed across all continuation trials.
GRID = [(2e-5, 1), (1e-4, 1), (2e-5, 2)]


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(path, data):
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=2) + "\n")
    temp.replace(path)


def full_run(name, work):
    log = work / f"{name}.log"
    ok = work / f"{name}.log.done"
    if not ok.exists():
        with log.open("xb") as stream:
            subprocess.run(
                ["bash", "training/run.sh", name, "1526"],
                cwd=PROJECT,
                stdout=stream,
                stderr=subprocess.STDOUT,
                check=True,
            )
        ok.touch()
    paths = [
        p
        for p in (ROOT / "adapters").glob(name + "-*/train.log")
        if digest(p) == digest(log)
    ]
    if len(paths) != 1:
        raise RuntimeError(f"Cannot unambiguously locate full training run for {name}")
    run = paths[0].parent
    cfg = json.loads((run / FILES[0]).read_text())
    assert (
        cfg["iters"] == 1526
        and cfg["batch_size"] == 1
        and not cfg.get("resume_adapter_file")
    )
    assert "1,526" in log.read_text()[-500:] or "1526" in log.read_text()[-500:]
    print("Completed", run.name, flush=True)
    return run


def measure(name, path):
    metric = path / "validation.json"
    if not metric.exists():
        subprocess.run([PYTHON, str(ROOT / "tune.py"), name, str(path)], check=True)
    result = json.loads(metric.read_text())
    assert result["replies"] == 190 and 0 <= result["loss"] < 100
    return result["loss"]


def select(name, work, run):
    import tune

    tune.OUT = work
    parent = work / name
    baseline = parent / "baseline"
    baseline.mkdir(exist_ok=True, parents=True)
    for f in FILES:
        shutil.copyfile(run / f, baseline / f)
    losses = {"baseline": measure(name, baseline)}
    for rate, batch in GRID:
        label = f"lr{rate}-batch{batch}"
        target = parent / "runs" / label
        target.parent.mkdir(exist_ok=True)
        marker = target / "completed"
        if not marker.exists():
            print("Continuation", name, label, flush=True)
            tune.train(Path.home() / ".cache/novatech-mlx" / name, target, rate, batch)
            marker.touch()
        # Compare equal training exposure (64 examples) even at batch size 2.
        losses[label] = measure(name, target)
    best = min(losses, key=losses.get)
    winner = baseline if best == "baseline" else parent / "runs" / best
    dest = parent / "selected"
    dest.mkdir(exist_ok=True)
    for f in FILES:
        shutil.copyfile(winner / f, dest / f)
    return dict(
        full_run=run.name,
        validation_loss=losses,
        best=best,
        sha256=digest(dest / FILES[1]),
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--work", type=Path, default=ROOT / "adapters/clean-v2")
    work = parser.parse_args().work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    REPORT.mkdir(parents=True, exist_ok=True)
    hashes = json.loads((ROOT / "evaluation/split-audit/audit.json").read_text())[
        "after"
    ]["hashes"]
    for part, h in hashes.items():
        assert digest(PROJECT / "data/splits" / f"{part}.jsonl") == h
    os.environ["MLX_MPI_LIBNAME"] = "/dev/null"
    runs = {m: full_run(m, work) for m in MODELS}
    sample = work / "sample"
    sample.mkdir(exist_ok=True)
    lines = (ROOT / "prepared/train.jsonl").read_text().splitlines()
    assert len(lines) == 1526
    (sample / "train.jsonl").write_text(
        "\n".join(random.Random(47).sample(lines, 64)) + "\n"
    )
    shutil.copyfile(ROOT / "prepared/valid.jsonl", sample / "valid.jsonl")
    report = {"split_hashes": hashes}
    for m in MODELS:
        report[m] = select(m, work, runs[m])
        write(REPORT / "selection.json", report)
        print("Selected", m, report[m], flush=True)
    for m in MODELS:
        print("Testing", m, flush=True)
        subprocess.run(
            [
                PYTHON,
                str(ROOT / "benchmark.py"),
                m,
                "--adapter",
                str(work / m / "selected"),
                "--output",
                str(REPORT),
            ],
            check=True,
        )
    print("Both test runs complete", flush=True)


if __name__ == "__main__":
    main()
