"""Match complete accessory names and SKUs before semantic search."""
import json
import re

SKU = re.compile(r'\bAX\s*(\d+)(?:\s*[-–—‑ ]\s*(\d+))?(?![\w-])',re.I)
VARIANT = re.compile(r'\s+(?:max|plus|pro|ultra|mini|lite|deluxe|xl|v\d+)\b',re.I)


def catalogue_match(question, root):
    path = root/'knowledge/accessory-service-catalogue.json'
    if not path.is_file():
        return None
    items = json.loads(path.read_text(encoding='utf-8'))
    by_code = {item['sku']:(i,item) for i,item in enumerate(items)}
    matches = {}
    partial = []
    missing = []
    for match in SKU.finditer(question):
        prefix, suffix = match.groups()
        if suffix is None:
            partial.append('AX'+prefix)
            continue
        code = f'AX{prefix}-{suffix}'
        if code in by_code:
            matches.setdefault(code,match.start())
        else:
            missing.append(code)
    for item in items:
        pattern = r'(?<![\w-])'+r'[\s-]+'.join(map(re.escape,item['name'].split()))+r'(?![\w-])'
        for found in re.finditer(pattern,question,re.I):
            variant = VARIANT.match(question,found.end())
            # "plus three ..." joins cart lines, unlike a Plus product suffix.
            if variant and not (variant[0].strip().lower()=='plus' and
                    re.match(r'\s+(?:\d|a\b|one\b|two\b|three\b|four\b|five\b|six\b|seven\b|eight\b|nine\b|ten\b)',question[variant.end():],re.I)):
                missing.append(question[found.start():variant.end()])
            else:
                matches[item['sku']]=min(matches.get(item['sku'],found.start()),found.start())
    if not (matches or partial or missing):
        return None
    source = 'knowledge/'+path.name
    passages, labels = [], []
    if missing:
        passages.append('No exact accessory catalogue entry for '+', '.join(missing)+'.')
    if partial and not matches and not missing:
        passages.append('Incomplete SKU. Ask for the full product code, including the suffix after the dash.')
    for code in sorted(matches,key=matches.get)[:4]:
        index,item = by_code[code]
        labels.append(f'$[{index}] ({code})')
        passages.append(json.dumps(item,ensure_ascii=False))
    if labels:
        source += ' — '+', '.join(labels)
        terms = root/'knowledge/accessory-service-terms.md'
        if terms.is_file():
            passages.append(terms.read_text(encoding='utf-8').strip())
            source += ' + knowledge/'+terms.name
    else:
        source += ' — catalogue lookup'
    return (1.0,'catalogue:exact',source,'\n'.join(passages))


def accessory_context(question, root):
    """Return a safe, canonical product identity and optional search query."""
    match = catalogue_match(question, root)
    if not match:
        return None
    body = match[3]
    records = [json.loads(line) for line in body.splitlines() if line.startswith('{')]
    name = records[0]['name'] if len(records) == 1 else None
    query = name
    if body.startswith('No exact'):
        name = None
        query = body.splitlines()[0].removeprefix('No exact accessory catalogue entry for ').rstrip('.')
    lookup = re.search(
        r'\b(search(?:ing)?|find|look (?:it )?up|look in|listing|catalogue|product list|'
        r'store record|records|listed online|stock code|in your system)\b',question,re.I)
    if not lookup or re.search(r'\b(price|cost|warranty|cheapest|troubleshoot|compare|quantity|how much)\b',question,re.I):
        query = None
    return name, query


def tracking_request(text):
    return bool(re.search(r"\b(track(?:ing)?|shipment|parcel|shipped|order status|where is my order|track my package)\b",text,re.I))
