"""Score the same optimized checkpoints on the earlier and revised test phrasing."""

import hashlib
import json
from pathlib import Path
from score_full import match

base = Path(__file__).resolve().parent / "evaluation"
new = base / "split-audit"
report = {}
audit = json.loads((new / "audit.json").read_text())
assert (
    hashlib.sha256(
        (base.parents[1] / "data/splits/test.jsonl").read_bytes()
    ).hexdigest()
    == audit["after"]["hashes"]["test"]
)
for model in ("qwen", "smol"):
    scores = {}
    reference = None
    for label, folder in [("original_questions", base), ("rephrased_questions", new)]:
        path = folder / f"{model}-optimized.jsonl"
        review = json.loads((folder / "review.json").read_text())[model]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == review["sha256"]
        rows = list(map(json.loads, path.read_text().splitlines()))
        keys = [(r["line"], r["turn"], r["expected"]) for r in rows]
        assert len(set(keys)) == len(rows) == 190
        if reference is None:
            reference = keys
        assert keys == reference
        exact = {i for i, r in enumerate(rows, 1) if match(r)}
        equivalent = set(review["equivalent"])
        assert equivalent <= set(range(1, 191)) - exact
        scores[label] = {
            "exact": len(exact),
            "reviewed_correct": len(exact | equivalent),
            "total": len(rows),
        }
    report[model] = scores
print(json.dumps(report, indent=2))
(new / "scores.json").write_text(json.dumps(report, indent=2) + "\n")
