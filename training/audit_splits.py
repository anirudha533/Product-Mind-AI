"""Compare English user turns across splits. Install rapidfuzz==3.14.7."""

import collections
import hashlib
import json
import re
import subprocess
from pathlib import Path
from rapidfuzz import fuzz, process

root = Path(__file__).resolve().parents[1]
original = "cafced5179401bbbc537f0f666b6176b2f2d75b7"
parts = ("train", "validation", "test")
catalogue = json.loads(
    (root / "knowledge/accessory-service-catalogue.json").read_text()
)
entities = re.compile(
    r"\b(?:"
    + "|".join(re.escape(p["name"]) for p in catalogue)
    + r"|AX\d+(?:-\d)?|NT-\d+|NovaBook (?:Air|Pro)|NovaWatch Fit|NovaDock Duo|\d+)\b",
    re.I,
)


def norm(q):
    return " ".join(re.findall(r"[a-z0-9]+", q.casefold()))


def read(part, baseline):
    path = "data/splits/" + part + ".jsonl"
    content = (
        subprocess.check_output(["git", "show", original + ":" + path], cwd=root)
        if baseline
        else (root / path).read_bytes()
    )
    return [json.loads(l) for l in content.splitlines()], hashlib.sha256(
        content
    ).hexdigest()


def audit(dataset):
    result = {}
    for scope in ("opening", "all"):
        turns = {
            p: [
                (i, j, m["content"])
                for i, r in enumerate(dataset[p], 1)
                for j, m in enumerate(r["messages"])
                if m["role"] == "user" and (scope == "all" or j == 1)
            ]
            for p in parts
        }
        for label, fn in [
            ("literal", norm),
            ("masked", lambda q: norm(entities.sub("item", q))),
        ]:
            metrics = {}
            for i, p in enumerate(parts):
                for t in parts[i:]:
                    a, b = [[fn(q) for _, _, q in turns[x]] for x in (p, t)]
                    count = exact = 0
                    affected = set()
                    examples = []
                    for j, query in enumerate(b):
                        if label == "masked" and query == "item":
                            continue
                        for _, score, k in process.extract_iter(
                            query, a, scorer=fuzz.ratio, score_cutoff=90
                        ):
                            if t == p and k >= j:
                                continue
                            count += 1
                            exact += int(a[k] == query)
                            affected.add(turns[t][j][0])
                            if len(examples) < 3:
                                examples.append(
                                    [turns[p][k], turns[t][j], round(score, 1)]
                                )
                    metrics[p + "-" + t] = dict(
                        pairs=count,
                        exact=exact,
                        affected_right_conversations=len(affected),
                        examples=examples,
                    )
            result[scope + "_" + label] = metrics
    return result


if __name__ == "__main__":
    report = {"baseline": original}
    groups = {}
    for line in (root / "data/splits/provenance.jsonl").read_text().splitlines():
        entry = json.loads(line)
        assert groups.setdefault(entry["group"], entry["split"]) == entry["split"]
    before = {}
    for version in ("before", "after"):
        hashes = {}
        data = {}
        for part, size in zip(parts, [1200, 150, 150]):
            rows, hashes[part] = read(part, version == "before")
            assert len(rows) == size
            data[part] = rows
            if version == "before":
                before[part] = rows
            else:
                mapping = [
                    json.loads(l)
                    for l in (root / "data/splits/provenance.jsonl")
                    .read_text()
                    .splitlines()
                    if json.loads(l)["split"] == part
                ]
                assert len(mapping) == size
                for x, record in enumerate(mapping):
                    if record["group"] == "pilot":
                        assert rows[x] == before[part][x]
                report.setdefault("rewritten", {})[part] = sum(
                    a != b for a, b in zip(before[part], rows)
                )
                for a, b in zip(before[part], rows):

                    def fixed(r):
                        return {
                            **r,
                            "messages": [
                                dict(m, content="") if m["role"] == "user" else m
                                for m in r["messages"]
                            ],
                        }

                    assert fixed(a) == fixed(b)

                    def refs(r):
                        return collections.Counter(
                            x.lower()
                            for m in r["messages"]
                            if m["role"] == "user"
                            for x in entities.findall(m["content"])
                            if not x.isdigit()
                        )

                    assert refs(a) == refs(b), (refs(a), refs(b))
        report[version] = dict(hashes=hashes, **audit(data))
        for k, metrics in report[version].items():
            if k != "hashes":
                print(version, k, {s: m["pairs"] for s, m in metrics.items()})
    path = root / "training/evaluation/split-audit"
    path.mkdir(exist_ok=True)
    (path / "audit.json").write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    )

    for kind, checks in report["after"].items():
        if kind == "hashes":
            continue
        for pair, metric in checks.items():
            if metric["pairs"]:
                raise SystemExit(f"Review {kind} {pair} in audit.json")
