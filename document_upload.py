"""Accept a bounded, local knowledge document on the Mac worker."""
import base64
import json
import os
import re
from pathlib import Path
from tempfile import TemporaryDirectory

import mac_rpc

LIMIT = 2 * 1024 * 1024
REQUEST_LIMIT = 2800000


def upload(payload):
    if mac_rpc.REMOTE:
        return mac_rpc.call("upload", payload)
    import ask_novatech as app
    name = payload.get("name") if isinstance(payload, dict) else None
    if not isinstance(name, str) or not re.fullmatch(r"[\w][\w .()-]{0,110}\.(pdf|txt|md|json|csv)", name, re.I):
        return {"error": "Use a short filename with letters, numbers, spaces, dots, parentheses, _ or - and a supported extension."}
    try:
        data = base64.b64decode(payload["data"], validate=True)
    except (ValueError, TypeError, KeyError):
        return {"error": "Invalid file data."}
    if not 0 < len(data) <= LIMIT:
        return {"error": "Choose a nonempty file up to 2 MiB."}
    directory = app.ROOT / "knowledge/uploads"
    directory.mkdir(exist_ok=True)
    if directory.is_symlink():
        raise OSError("Invalid upload directory")
    target = directory / name
    with TemporaryDirectory(dir=app.ROOT) as tmp:
        staged = Path(tmp) / name
        staged.write_bytes(data)
        try:
            count = 0
            for heading, part in app.chunks(staged):
                count += 1
                if count > 250 or len(heading) > 300:
                    return {"error": "Split this document into smaller files or shorten its headings."}
                if "\0" in part or "\0" in heading:
                    raise ValueError
            if not count:
                raise ValueError
        except Exception:
            return {"error": "No readable text or invalid format. Use UTF-8 text or a PDF with selectable text."}
        with app.index_lock():
            try:
                os.link(staged, target)
            except FileExistsError:
                return {"error": "A document with this name already exists. Choose another name."}
            try:
                products = json.loads((app.ROOT / "products.json").read_text())
                app.local_rank(None, products, app.ROOT / "return-policy.md")
            except Exception:
                target.unlink()
                raise
    return {"source": target.relative_to(app.ROOT).as_posix(), "passages": count}
