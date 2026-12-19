"""Combine matched test outputs and a manual review of all non-exact replies."""
from pathlib import Path
from statistics import mean, median
import json
import hashlib
from score_full import match

out = Path(__file__).resolve().parent/'evaluation'
review = json.loads((out/'review.json').read_text())
summary = {}
keys = None
for name in ('qwen','smol'):
    path = out/f'{name}-optimized.jsonl'
    rows = list(map(json.loads,path.read_text().splitlines()))
    current = [(r['line'],r['turn'],r['expected']) for r in rows]
    assert len(set(current))==len(current)==190 and len({r['line'] for r in rows})==150
    assert keys is None or current == keys
    keys = current
    notes=review[name]
    assert hashlib.sha256(path.read_bytes()).hexdigest()==notes['sha256']
    errors={i for i,r in enumerate(rows,1) if not match(r)}
    groups = {key:set(notes[key]) for key in ('equivalent','incomplete','invented','arithmetic','other')}
    assert errors==set.union(*groups.values()) and sum(map(len,groups.values()))==len(errors)
    wrong = errors-groups['equivalent']
    unsupported = groups['invented'] | groups['arithmetic']
    times = [r['seconds'] for r in rows]
    summary[name] = dict(exact=len(rows)-len(errors),correct=len(rows)-len(wrong),
        unsupported=len(unsupported),invented=len(groups['invented']),arithmetic=len(groups['arithmetic']),
        mean=round(mean(times),3),median=round(median(times),3),
        mlx=round(max(r['peak_mlx'] for r in rows)/2**30,3),
        rss=round(max(r['peak_rss'] for r in rows)/2**30,3))
print(summary)
(out/'benchmark.json').write_text(json.dumps(summary,indent=2)+'\n')
