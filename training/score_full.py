"""Report reproducible strict matches and latency for fixed-history test replies."""
import json
import re
import statistics
from pathlib import Path

folder = Path(__file__).parent / 'evaluation'
def normalize(text):
    return ' '.join(text.casefold().split())

def match(row):
    answer, expected = row['answer'],row['expected']
    if expected.startswith('<tool_call>'):
        def call(text):
            found = re.fullmatch(r'<tool_call>(.*?)</tool_call>',text.strip(),re.S)
            if found:
                return json.loads(found[1])
        try:
            return call(answer)==call(expected)
        except ValueError:
            return False
    return normalize(answer)==normalize(expected)

def score(rows):
    return dict(replies=len(rows),matched=sum(map(match,rows)),
                conversations=len({r['line'] for r in rows}),
                all_turns_matched=len({r['line'] for r in rows}-{r['line'] for r in rows if not match(r)}),
                mean_seconds=round(statistics.mean(r['seconds'] for r in rows),3),
                median_seconds=round(statistics.median(r['seconds'] for r in rows),3))

if __name__=='__main__':
    summary={}
    reference=None
    for name in ['qwen-original','qwen-tuned','smol-original','smol-tuned']:
        rows=list(map(json.loads,(folder/(name+'.jsonl')).read_text().splitlines()))
        keys=[(r['line'],r['turn'],r['expected']) for r in rows]
        assert len(set(keys))==len(keys)==190 and set(r['line'] for r in rows)==set(range(1,151))
        if reference is None:
            reference=keys
        assert keys==reference
        summary[name]=score(rows)
        totals = [r for r in rows if r['expected'].startswith(('Two units cost', 'Three cost'))]
        hits = []
        for row in totals:
            price = int(re.search(r'USD (\d+)', row['expected'])[1])
            numbers = re.findall(r'(?<![\w-])\d+(?:\.\d+)?', row['answer'])
            if price in [float(n) for n in numbers]:
                hits.append(row['line'])
        summary[name]['contains_expected_amount'] = dict(hits=len(hits), total=len(totals), lines=hits)
        summary[name]['tool_calls']=score([r for r in rows if r['expected'].startswith('<tool_call>')])
        summary[name]['by_category']={c:score([r for r in rows if r['category']==c]) for c in sorted({r['category'] for r in rows})}
        print(name,{k:v for k,v in summary[name].items() if k!='by_category'})
    (folder/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
