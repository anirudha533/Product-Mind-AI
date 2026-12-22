"""Keep optional MLX experiments separate from dashboard and release files."""
from pathlib import Path
import json
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
PYTHON = ROOT / ".venv/bin/python"


def prepare(folder):
    """Run the repository's converters on a private copy of their inputs."""
    for relative in (
        "training/prepare.py", "training/expand_v3.py", "training/run.sh",
        "training/clean_run.py", "training/tune.py",
        "data/splits/train.jsonl", "data/splits/validation.jsonl",
        "knowledge/accessory-service-catalogue.json",
        "knowledge/accessory-service-terms.md",
    ):
        target = folder / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relative, target)
    for script in ("prepare.py", "expand_v3.py"):
        subprocess.run([sys.executable, "training/" + script], cwd=folder,
                       check=True, stdout=subprocess.PIPE)
    return folder / "training"


def train(mode):
    if mode not in ("smoke", "full"):
        raise ValueError("Choose smoke or full")
    if not PYTHON.exists():
        raise RuntimeError("Complete the Mac setup in the project README first.")
    runs = ROOT / "notebooks/runs"
    runs.mkdir(exist_ok=True)
    folder = Path(tempfile.mkdtemp(prefix=mode + "-", dir=runs))
    training = prepare(folder)
    (folder / ".venv").symlink_to(ROOT / ".venv", target_is_directory=True)
    steps = 2 if mode == "smoke" else 1526
    print("Experiment", folder.name, flush=True)
    for model in ("qwen", "smol"):
        log = folder / (model + ".log")
        with log.open("w") as stream:
            subprocess.run(["bash", "training/run.sh", model, str(steps)],
                           cwd=folder, stdout=stream, stderr=subprocess.STDOUT, check=True)
        adapter, = (training / "adapters").glob(model + "-*/adapters.safetensors")
        cfg = json.loads((adapter.parent / "adapter_config.json").read_text())
        assert cfg["iters"] == steps and adapter.stat().st_size > 0
        log.with_suffix(".log.done").touch()
        print(model, steps, "steps completed,", adapter.stat().st_size, "bytes")
    return folder.name


def tune(run_id):
    folder = ROOT / "notebooks/runs" / run_id
    if Path(run_id).name != run_id or not run_id.startswith("full-") or not folder.is_dir():
        raise ValueError("Use a completed full experiment from notebook 02.")
    for model in ("qwen", "smol"):
        if not (folder / (model + ".log.done")).exists():
            raise ValueError("Both training jobs must finish first.")
    subprocess.run([str(PYTHON), str(ROOT / "notebooks/lab.py"), "select"],
                   cwd=folder, check=True)
    return json.loads((folder / "winners.json").read_text())


if __name__ == "__main__" and sys.argv[1:] == ["select"]:
    import random
    work = Path.cwd()
    training = work / "training"
    sys.path.insert(0, str(training))
    import clean_run
    sample = work / "sample"
    sample.mkdir(exist_ok=True)
    rows = (training / "prepared/train.jsonl").read_text().splitlines()
    (sample / "train.jsonl").write_text("\n".join(random.Random(47).sample(rows, 64)) + "\n")
    shutil.copyfile(training / "prepared/valid.jsonl", sample / "valid.jsonl")
    winners = {}
    for model in clean_run.MODELS:
        run = clean_run.full_run(model, work)
        winners[model] = clean_run.select(model, work, run)
    clean_run.write(work / "winners.json", winners)
