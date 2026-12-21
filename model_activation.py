"""Local selection shared by the dashboard, CLI, chat and Docker's Mac worker."""
import hashlib
import json
import re
from pathlib import Path
from uuid import uuid4

import mac_rpc

ROOT = Path(__file__).resolve().parent
ADAPTERS = ROOT / "training/adapters"
MODELS = ("qwen", "smol")


def candidate(name, key):
    if name not in MODELS or not isinstance(key,str) or not re.fullmatch(name+r"-dashboard-[a-f0-9]{12}", key):
        raise ValueError("Unknown adapter")
    path = ADAPTERS/key
    if path.is_symlink() or any((path/f).is_symlink() for f in
            ("settings.json","train.log","adapter_config.json","adapters.safetensors")):
        raise ValueError("Invalid adapter path")
    manifest=ROOT/"final_release.json"
    if manifest.exists():
        selected=json.loads(manifest.read_text())[name]
        if key==selected["id"]:
            if hashlib.sha256((path/"adapters.safetensors").read_bytes()).hexdigest()!=selected["sha256"]:
                raise ValueError("Unexpected release weights")
            if hashlib.sha256((path/"adapter_config.json").read_bytes()).hexdigest()==selected["config_sha256"]:
                return path,dict(model=name,steps=144)
    settings = json.loads((path/"settings.json").read_text())
    cfg = json.loads((path/"adapter_config.json").read_text())
    steps = settings["steps"]
    if (settings["model"] != name or Path(cfg["model"]).name != name
            or cfg["fine_tune_type"] != "lora" or cfg["iters"] != steps
            or not (path/"adapters.safetensors").stat().st_size):
        raise ValueError("Mismatched adapter")
    # Older dashboard runs predate explicit completion markers.
    if not (path/"completed").exists():
        with (path/"train.log").open("rb") as log:
            log.seek(max(0,log.seek(0,2)-2048))
            tail = re.sub(r"\x1b\[[0-9;]*m","",log.read().decode(errors="replace"))
        if not re.search(rf"train[^\n]*100%[^\n]*\b{steps}/{steps}\s*$",tail):
            raise ValueError("Incomplete training")
    return path, settings


def digest(path):
    h = hashlib.sha256()
    for file in ("adapter_config.json","adapters.safetensors"):
        h.update((path/file).read_bytes())
    return h.hexdigest()


def active(name):
    if name not in MODELS:
        raise ValueError
    pointer = ADAPTERS/(name+"-active.json")
    if not pointer.exists():
        return "default",""
    record = json.loads(pointer.read_text())
    return record["id"],record["digest"]


def inventory():
    if mac_rpc.REMOTE:
        return mac_rpc.call("adapters")
    result = {}
    for name in MODELS:
        options = [{"id":"default","label":"NovaTech · Clean v2"}]
        for path in sorted(ADAPTERS.glob(name+"-dashboard-*"),key=lambda p:p.stat().st_mtime,reverse=True):
            try:
                _, settings = candidate(name,path.name)
                if (ROOT/"final_release.json").exists() and path.name==json.loads((ROOT/"final_release.json").read_text())[name]["id"]:
                    options.append({"id":path.name,"label":"NovaTech · Expanded v3"})
                    continue
                label = "NovaTech"
                if "dataset" in settings:
                    key = settings["dataset"]
                    if not re.fullmatch("[a-f0-9]{32}",key):
                        continue
                    meta = ROOT/"training/custom"/key/"dataset.json"
                    label = json.loads(meta.read_text())["name"] if meta.exists() else "Custom dataset"
                options.append({"id":path.name,"label":f"{label} · {settings['steps']} steps · {path.name[-12:]}"})
            except (OSError,ValueError,KeyError,TypeError):
                continue
        result[name]={"active":active(name)[0],"options":options}
    return result


def activate(payload):
    if not isinstance(payload,dict) or payload.get("model") not in MODELS or not isinstance(payload.get("id"),str):
        raise ValueError
    if mac_rpc.REMOTE:
        return mac_rpc.call("activate",payload)
    import ask_novatech as app
    import training_control
    name,key = payload["model"],payload["id"]
    with training_control.lock:
        if training_control.process and training_control.process.poll() is None:
            raise RuntimeError("Training in progress")
        try:
            checksum = "" if key=="default" else digest(candidate(name,key)[0])
            app.load_tuned.cache_clear()
            model,_ = app.load_version(name,True,key,checksum)
            if key!="default":
                import mlx.core as mx
                from mlx.utils import tree_flatten
                from safetensors import safe_open
                params = dict(tree_flatten(model.parameters()))
                with safe_open(str(ADAPTERS/key/"adapters.safetensors"),framework="mlx") as weights:
                    keys = set(weights.keys())
                    expected = {k for k in params if k.endswith((".lora_a",".lora_b"))}
                    if not keys or keys != expected or not all(
                            mx.array_equal(params[k],weights.get_tensor(k)).item() for k in keys):
                        raise ValueError("Adapter verification failed")
        except Exception as exc:
            app.load_tuned.cache_clear()
            raise ValueError("Could not verify weights") from exc
        tmp = ADAPTERS/(uuid4().hex+".tmp")
        tmp.write_text(json.dumps(dict(id=key,digest=checksum)))
        tmp.replace(ADAPTERS/(name+"-active.json"))
    return inventory()
