"""Local dashboard training jobs. Active inference adapters are never replaced."""
import json
import os
import re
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
    if not isinstance(config, dict) or set(config)-{"dataset"} != {"model","steps","batch","layers","rate"}:
        raise ValueError
    if "dataset" in config:
        key = config["dataset"]
        if not isinstance(key,str) or not re.fullmatch("[a-f0-9]{32}",key):
            raise ValueError
        path = ROOT/"training/custom"/key
        if not (path/"dataset.json").is_file():
            raise ValueError
        if config["batch"] == 2 and json.loads((path/"dataset.json").read_text())["valid"]<2:
            raise ValueError
    if config["model"] not in ("qwen","smol") or config["rate"] not in ("0.00001","0.00002","0.00005","0.0001"):
        raise ValueError
    for key, allowed in [("steps",range(1,5001)),("batch",(1,2)),("layers",(2,4,8))]:
        if type(config[key]) is not int or config[key] not in allowed:
            raise ValueError


def command(config, destination):
    validate(config)
    model = Path.home()/".cache/novatech-mlx"/config["model"]
    data = "training/custom/"+config["dataset"] if "dataset" in config else "training/prepared"
    return [sys.executable,"-m","mlx_lm","lora","--model",str(model),"--train",
            "--data",data,"--mask-prompt","--fine-tune-type","lora",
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
        if code == 0 and (folder/"adapters.safetensors").is_file():
            (folder/"completed").touch()
        state = "Running" if code is None else "Completed" if code == 0 else "Failed"
        last = re.sub(r"\x1b\[[0-9;]*m", "", lines[-1]) if lines else "Starting…"
        return dict(state=state, path=str(folder.relative_to(ROOT)), last=last[-180:])


def training_guard():
    """A child-inherited lock shares dashboard training state across Mac workers."""
    import fcntl
    path = ROOT / "training/adapters"
    path.mkdir(parents=True,exist_ok=True)
    guard = (path/".training.lock").open("a")
    try:
        fcntl.flock(guard,fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError as exc:
        guard.close()
        raise RuntimeError("Training already running") from exc
    return guard


def training_active():
    if process is not None and process.poll() is None:
        return True
    try:
        with training_guard():
            return False
    except RuntimeError:
        return True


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
        destination.mkdir(parents=True)
        (destination/"settings.json").write_text(json.dumps(config,indent=2))
        with training_guard() as guard, (destination/"train.log").open("w") as log:
            process = subprocess.Popen(command(config,destination), cwd=ROOT, stdout=log,
                                       stderr=subprocess.STDOUT, pass_fds=(guard.fileno(),),
                                       env=dict(os.environ, MLX_MPI_LIBNAME="/dev/null", PYTHONUNBUFFERED="1"))
        folder = destination
    return status()


def datasets():
    import mac_rpc
    if mac_rpc.REMOTE:
        return mac_rpc.call("datasets")
    return [json.loads(p.read_text()) for p in sorted(
        (ROOT/"training/custom").glob("*/dataset.json"), key=lambda p:p.stat().st_mtime, reverse=True)]


def upload_dataset(payload):
    import base64
    import random
    import tempfile
    import mac_rpc
    if mac_rpc.REMOTE:
        return mac_rpc.call("dataset", payload)
    if not isinstance(payload, dict):
        return {"error":"Expected a JSONL file."}
    name = payload.get("name")
    if not isinstance(name,str) or not re.fullmatch(r"[\w][\w .()-]{0,110}\.jsonl", name, re.I):
        return {"error":"Choose a .jsonl file with a short, simple filename."}
    try:
        raw = base64.b64decode(payload["data"], validate=True)
        if not 0 < len(raw) <= 2097152:
            raise ValueError
        lines = raw.decode("utf-8-sig").splitlines()
    except (KeyError, ValueError, TypeError):
        return {"error":"Choose a nonempty UTF-8 JSONL file up to 2 MiB."}
    records = {}
    for i,line in enumerate(lines,1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
            messages = obj["messages"]
            if not isinstance(messages,list) or set(obj) != {"messages"}:
                raise ValueError
            roles = [m["role"] for m in messages]
            if roles not in (["user","assistant"],["system","user","assistant"]):
                raise ValueError
            for m in messages:
                if set(m) != {"role","content"} or not isinstance(m["content"],str) or not m["content"].strip():
                    raise ValueError
            if sum(len(m["content"].encode()) for m in messages)>1800:
                return {"error":f"Line {i} exceeds 1,800 bytes of message text. Shorten it."}
        except (ValueError, KeyError, TypeError, RecursionError):
            return {"error":f"Line {i} needs a messages array with optional system, user and assistant text in that order."}
        question = " ".join(messages[-2]["content"].casefold().split())
        if question in records:
            return {"error":f"Line {i} repeats a question. Remove duplicate questions."}
        records[question] = json.dumps(obj,ensure_ascii=False)
    rows = list(records.values())
    if len(rows)<10:
        return {"error":"Include at least 10 different questions for training, validation and testing."}
    random.Random(42).shuffle(rows)
    n = max(1,round(len(rows)/10))
    splits = {"train":rows[2*n:], "valid":rows[:n], "test":rows[n:2*n]}
    import hashlib
    key = hashlib.sha256(name.encode()+b"\0"+raw).hexdigest()[:32]
    info = dict(id=key,name=name,**{k:len(v) for k,v in splits.items()})
    base = ROOT/"training/custom"
    base.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=base) as tmp:
        stage = Path(tmp)/"prepared"
        stage.mkdir()
        for split,items in splits.items():
            (stage/(split+".jsonl")).write_text("\n".join(items)+"\n", encoding="utf-8")
        (stage/"dataset.json").write_text(json.dumps(info))
        with lock:
            if not (base/key).exists():
                stage.rename(base/key)
    return info
