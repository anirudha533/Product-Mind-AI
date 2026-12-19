"""Local dashboard training jobs. Active inference adapters are never replaced."""
import json
import os
from pathlib import Path
import subprocess
import sys
from threading import Lock
from uuid import uuid4

ROOT = Path(__file__).resolve().parent
lock = Lock()
process = None
folder = None


def validate(config):
    if not isinstance(config, dict) or set(config) != {"model","steps","batch","layers","rate"}:
        raise ValueError
    if config["model"] not in ("qwen","smol") or config["rate"] not in ("0.00001","0.00002","0.00005","0.0001"):
        raise ValueError
    for key, allowed in [("steps",range(1,5001)),("batch",(1,2)),("layers",(2,4,8))]:
        if type(config[key]) is not int or config[key] not in allowed:
            raise ValueError


def command(config, destination):
    validate(config)
    model = Path.home()/".cache/novatech-mlx"/config["model"]
    return [sys.executable,"-m","mlx_lm","lora","--model",str(model),"--train",
            "--data","training/prepared","--mask-prompt","--fine-tune-type","lora",
            "--num-layers",str(config["layers"]),"--batch-size",str(config["batch"]),
            "--iters",str(config["steps"]),"--learning-rate",config["rate"],
            "--max-seq-length","2048","--grad-checkpoint","--steps-per-report","1",
            "--steps-per-eval","100","--val-batches","16","--save-every","100",
            "--seed","42","--adapter-path",str(destination)]


def status():
    import mac_rpc
    if mac_rpc.REMOTE:
        return mac_rpc.call("status")
    with lock:
        if process is None:
            return {"state":"Idle"}
        code = process.poll()
        with (folder/"train.log").open("rb") as f:
            f.seek(max(0, f.seek(0,2)-2048))
            lines = f.read().decode(errors="replace").splitlines()
        state = "Running" if code is None else "Completed" if code == 0 else "Failed"
        return dict(state=state, path=str(folder.relative_to(ROOT)), last=lines[-1][-180:] if lines else "Starting…")


def start(config):
    import mac_rpc
    if mac_rpc.REMOTE:
        return mac_rpc.call("train", config)
    global process, folder
    validate(config)
    with lock:
        if process and process.poll() is None:
            raise RuntimeError("Training already running")
        destination = ROOT/"training/adapters"/(config["model"]+"-dashboard-"+uuid4().hex[:12])
        destination.mkdir()
        (destination/"settings.json").write_text(json.dumps(config,indent=2))
        with (destination/"train.log").open("w") as log:
            process = subprocess.Popen(command(config,destination), cwd=ROOT, stdout=log,
                                       stderr=subprocess.STDOUT,
                                       env=dict(os.environ, MLX_MPI_LIBNAME="/dev/null", PYTHONUNBUFFERED="1"))
        folder = destination
    return status()
