"""Compare v2 and published adapters on identical, recorded cleaned histories."""

import hashlib
import json
from pathlib import Path
from score_full import match, normalize

ROOT = Path(__file__).resolve().parent
NEW = ROOT / "evaluation/clean-v2"
OLD = ROOT / "evaluation/split-audit"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_text())


def inspect_model(name):
    prior = OLD / f"{name}-optimized.jsonl"
    updated = NEW / f"{name}-optimized.jsonl"
    review = load(OLD / "review.json")[name]
    assert sha(prior) == review["sha256"]
    old, new = [
        list(map(json.loads, path.read_text().splitlines()))
        for path in (prior, updated)
    ]
    assert len(old) == 190 and len(new) <= 190
    old_ok = {i for i, r in enumerate(old, 1) if match(r)} | set(review["equivalent"])
    assert (
        len(old_ok)
        == load(OLD / "scores.json")[name]["rephrased_questions"]["reviewed_correct"]
    )
    exact, carried, pending = set(), set(), set()
    for i, (a, b) in enumerate(zip(old, new), 1):
        assert all(a[k] == b[k] for k in ("line", "turn", "category", "expected"))
        if match(b):
            exact.add(i)
        elif normalize(a["answer"]) == normalize(b["answer"]):
            if i in old_ok:
                carried.add(i)
        else:
            pending.add(i)
    return old, new, old_ok, exact, carried, pending


def score(name):
    old, new, old_ok, exact, carried, pending = inspect_model(name)
    assert len(new) == 190 and len({r["line"] for r in new}) == 150
    review = load(NEW / "review.json")[name]
    assert review["sha256"] == sha(NEW / f"{name}-optimized.jsonl")
    credits = set(review["equivalent"])
    assert credits <= pending and set(review["reviewed"]) == pending
    selection = load(NEW / "selection.json")
    for part, h in selection["split_hashes"].items():
        assert sha(ROOT.parent / f"data/splits/{part}.jsonl") == h
    assert selection["split_hashes"] == load(OLD / "audit.json")["after"]["hashes"]
    assert selection[name]["sha256"] == sha(
        ROOT / f"adapters/clean-v2/{name}/selected/adapters.safetensors"
    )
    correct = exact | carried | credits

    def stats(ids):
        return dict(
            total=len(ids),
            old_correct=len(ids & old_ok),
            new_correct=len(ids & correct),
            gained=len(ids & (correct - old_ok)),
            lost=len(ids & (old_ok - correct)),
        )

    result = stats(set(range(1, 191)))
    result.update(
        old_exact=sum(map(match, old)),
        new_exact=len(exact),
        by_category={
            c: stats({i for i, r in enumerate(new, 1) if r["category"] == c})
            for c in sorted({r["category"] for r in new})
        },
    )
    return result


if __name__ == "__main__":
    scores = {name: score(name) for name in ["qwen", "smol"]}
    (NEW / "scores.json").write_text(json.dumps(scores, indent=2) + "\n")
    print(scores)
