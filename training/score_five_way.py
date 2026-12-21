"""Offline, release-specific checks for the English accessory challenge."""
from five_way import *
import csv, re, statistics
from collections import Counter
def read(p):
    return [json.loads(line) for line in p.read_text().splitlines()]
cats={r['line']:r for r in read(ROOT/'data/splits/provenance.jsonl') if r['split']=='test'}
products=json.loads((ROOT/'knowledge/accessory-service-catalogue.json').read_text())
def norm(t):
    return ' '.join(t.lower().replace('’',"'").split())
def gold():
    for line,r in enumerate(read(ROOT/'data/splits/test.jsonl'),1):
        m=r['messages']
        queries=[v['content'] for v in m if v['role']=='user']
        replies=[v['content'] for v in m if v['role']=='assistant' and v.get('content')]
        tools=[v['tool_calls'][0]['function'] for v in m if v.get('tool_calls')]
        assert len(queries)==len(replies)
        for turn,(q,answer) in enumerate(zip(queries,replies),1):
            yield dict(line=line,turn=turn,question=q,expected=answer,category=cats[line]['category'],
                evidence=cats[line]['evidence'],request=' '.join(queries[:turn]),expected_tool=tools[0] if tools else None)
GOLD=list(gold())
def body(t):
    return re.sub(r'^(?:Model|Tool): [^\n]*\n','',t).split('\nSource')[0].strip()
def names(s):
    return set(re.findall(r'\b(?:willow|zephyr) (?:go|desk|flex|studio)\b',norm(s)))
def numbers(s):
    return set(re.findall(r'(?<!\w)\d+(?:\.\d+)?',re.sub(r'ax\d+-\d+','',norm(s))))
def skus(s):
    return set(re.findall(r'ax\d+-\d+',norm(s)))
def facts(e,a):
    has=lambda pattern: bool(re.search(pattern,a))
    if e.startswith(('two units','three cost')):
        return e.split('usd ')[1].split()[0] in numbers(a)
    if e.startswith('which check'):return has('which|what|tell me|describe') and has('tried|step|attempt|fix|check|done|completed|perform|taken')
    if e.startswith('how many'):return has('how many|quantity|number of (?:units|devices|copies|items)')
    if e.startswith('what symptom'):return has('symptom|issue|problem|wrong|happening|experiencing|trouble|details|more information') and has(r"\?|please|provide|describe|tell me")
    if e.startswith('what is the full'):return has('full|complete|rest of|remaining|entire|whole|more (details|information)') and has('sku|code|number|label|prefix|digits|identifier')
    if e.startswith('the available'):
        return has(r"not (?:specif|mention|provid|cover|list|document|avail|include|offer|confirm|found|sure|clear|state|able|have)|no (?:information|details|mention|specific|record|data|indication)|insufficient|unknown|cannot (?:confirm|determine|provide|verify|find)|can't (?:confirm|determine|provide|verify|find)|don't (?:know|have)|doesn't (?:specif|mention|provide|include|state|list)|lack (?:the|information)|not enough")
    if e.startswith('i found no'):
        return has(r"no (?:match|catalog|exact|record|entry|result|product|listing)|not (?:found|list|available|in |a |an |sold)|can't find|cannot find|couldn't find|could not find|doesn't (?:exist|appear)|^no[,. ]|not have|don't have")
    if e.startswith('liquid'):return has("exclud|not (?:covered|eligible|cover|apply|included)|doesn't cover|^no[,. ]")
    if 'period has passed' in e:return has("passed|expired|outside|too late|exceed|beyond|overdue|not eligible|no longer|late to|after the")
    if 'reporting period' in e:return has('yes|within|qualif|eligible|covered') and not has('not |expired|passed|outside')
    if e.startswith(('run ','enable ','select ','test ')):
        checks={'enable':r'(?:enable|turn on|activat|switch on|enabled|turned on|set).{0,38}alarm|alarm.{0,25}(?:on\b|enabled|active)',
                'run':r'(?:one|1)[ -]min|60 seconds','select':r'standard.{0,25}(?:brightness|profile)|brightness.{0,30}standard',
                'test':r'brightness button|button.{0,30}brightness'}
        return all(has(pattern) for k,pattern in checks.items() if e.startswith(k+' ') or ', '+k+' ' in e)
    if e.startswith(('contact','identify')):
        return (skus(e)<=skus(a) if e.startswith('contact') else names(e)<=names(a)) and (
            has('profile') and has('button') if 'button' in e else has('alarm') and has('test'))
    if e.startswith('ax') and ' is the ' in e:
        return names(e)<=names(a) and (has('light|lamp|illuminat') if 'lamp' in e else has('timer|timing|time work'))
    if e.startswith('ax'):
        return skus(e)<=skus(a) and ('usd' not in e or numbers(e)<=numbers(a))
    if 'host listing' in e or 'listing specifies' in e:
        return (has('both|air and (?:novabook )?pro|pro and (?:novabook )?air') if 'both' in e else
            (has('air') and not has('pro\\b') if 'air' in e else has('pro\\b') and not has('air')))
    if e.startswith('that is'):return names(e)<=names(a)
    if e.startswith('choose'):return e.split(' at ')[0][7:] in a
    for item in ('storage case','cable pouch','travel sleeve','desk stand'):
        if item in e:
            return (names(e)<=names(a) if ' includes ' in e and 'weighs' not in e else item in a and numbers(e)<=numbers(a))
    raise ValueError(e)
def score(row,g):
    e=norm(g['expected']);a=norm(body(row['answer']))
    q=norm(g['request'])
    relevant=[p for p in products if norm(p['name']) in names(q+' '+e) or norm(p['sku']) in skus(q+' '+e)]
    known=' '.join(json.dumps(p) for p in relevant)
    # Only flag numeric claims with explicit units and SKU-like codes, not all hallucinations.
    amounts=re.findall(r'(?:usd\s*|\$\s*)(\d+(?:\.\d+)?)|(\d+(?:\.\d+)?)\s*(?:grams?|g|months?|dollars?|usd)\b',a)
    bad=any(float(x or y) not in {float(z) for z in numbers(known+' '+e+' '+q)} for x,y in amounts) or bool(skus(a)-skus(known+' '+e+' '+q))
    ref=norm(row.get('reference',''))
    hit=None
    if '#' in g['evidence'] and 'search' in row:
        sku=g['evidence'].split('#')[1].lower()
        hit=sku in ref
    tool=g['expected_tool']
    good_tool=None
    if tool:
        query=norm(tool['arguments']['query'])
        arg=re.sub('^(?:please )?(?:search(?: the catalogue)? for|find|look up) ','',norm(row.get('tool_input',''))).rstrip('.?')
        good_tool=(row.get('tool')==tool['name'] and arg==query and bool(row.get('tool_output')))
    return dict(exact=a==e,match=facts(e,a) and not bad,flag=bad,hit=hit,tool_success=good_tool)
def aggregate():
    summary=[]; records=[]
    reviews=json.loads((OUT/'review.json').read_text())
    for arm in ARMS:
        for model in MODELS:
            path=OUT/f'{model}-{arm}.jsonl'
            review=reviews[path.stem]
            assert review['sha256']==sha(path)
            rows=read(path)
            assert len(rows)==len(GOLD)==170
            group=[]
            for r,g in zip(rows,GOLD):
                assert all(r[k]==g[k] for k in ('line','turn','question'))
                item=dict(model=model,arm=arm) | r | g | score(r,g)
                item['correct']=item['exact'] or len(group)+1 in review['accepted_nonexact']
                group.append(item)
            records.extend(group)
            count=lambda field:sum(bool(x.get(field)) for x in group)
            summary.append(dict(model=model,arm=arm,n=len(group),correct=count('correct'),exact=count('exact'),matches=count('match'),
                flagged=count('flag'),hits=count('hit'),retrieval_n=sum(x['hit'] is not None for x in group),
                successful_searches=count('tool_success'),tool_calls=count('tool'),generated=count('generated'),
                mean_s=round(statistics.mean(x['seconds'] for x in group),4),median_s=round(statistics.median(x['seconds'] for x in group),4),
                peak_gib=round(max(x['peak_mlx'] for x in group)/2**30,3),rss_gib=round(max(x['peak_rss'] for x in group)/2**30,3)))
    for key,items in [('scores',summary),('replies',records)]:
        with (OUT/(key+'.csv')).open('w',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(dict.fromkeys(k for r in items for k in r)))
            writer.writeheader();writer.writerows(items)
    (OUT/'scores.json').write_text(json.dumps(summary,indent=2))
    return summary,records
if __name__=='__main__':
    print(aggregate()[0])
