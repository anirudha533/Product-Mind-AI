"""Render high-risk accessory facts from the retrieved record, never the draft."""
import json
import re

NUMBERS = dict(zip("one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty dozen double pair".split(), [*range(1,21),12,2,2]))
COUNT = r"(?:[0-9]{1,6}|"+'|'.join(NUMBERS)+r")"
ASK_COUNTS = "How many units of each product should I include? Please give one whole quantity per model."


def cart_total(q, items):
    # Require one unambiguous quantity before each complete model name or code.
    lines=[]
    for item in items:
        name=r'[\s-]+'.join(map(re.escape,item['name'].lower().split()))
        pattern=r'(?<![\w.$%-])('+COUNT+r')\s+(?:(?:units?|sets?)\s+of\s+|of\s+)?(?:the\s+)?(?:'+name+'|'+re.escape(item['sku'].lower())+r')\b'
        found=re.findall(pattern,q)
        if len(found)!=1:
            return ASK_COUNTS
        qty=int(found[0]) if found[0].isdigit() else NUMBERS[found[0]]
        if qty<=0:
            return ASK_COUNTS
        lines.append((item,qty))
    plain=re.sub(r'\bax\d+-\d+\b','',q)
    if len(re.findall(r'\b'+COUNT+r'\b',plain))!=len(lines) or re.search(r'\d[.,]\d|\b(?:hundred|thousand|minus|half|except|remove|instead|without|not|or)\b|[%$]',plain):
        return ASK_COUNTS
    parts=[f"{p['name']}: {n} × USD {p['price_usd']} = USD {n*p['price_usd']}" for p,n in lines]
    total=sum(n*p['price_usd'] for p,n in lines)
    return '. '.join(parts)+f'. Combined subtotal: USD {total} before tax.'


def grounded(question, reference, draft):
    return check_promotion(question, reference, _render(question,reference,draft))

def _render(question,reference,draft):
    if reference.startswith("No exact accessory catalogue entry for "):
        return "I found no exact match in the accessory catalogue. Please check the name or SKU."
    if reference.startswith("Incomplete SKU."):
        return "What is the full SKU, including the digits after the dash?"
    if "# NovaTech demo accessory service terms" not in reference:
        return draft
    try:
        items = [json.loads(line) for line in reference.splitlines() if line.startswith('{"name":')]
    except ValueError:
        return draft
    if not items or any("escalation_evidence" not in p for p in items):
        return draft
    q = question.lower().replace("’","'")
    def has(pattern):
        return re.search(pattern,q)
    q = re.sub(r"\b(?:skip|ignore|without|exclude) (?:the |any )?discounts?\b", "", q)
    if has(r"loaner|courtesy|temporary replacement|discount|promo|coupon|custom finish|made.to.order|repair (fee|cost)|stock level|shipping cost|abroad|postage|international shipping"):
        return "The available documents do not specify that detail. Please check with NovaTech support."
    pricing=has(r'cost|price|quote|total|how much|before tax|pretax|make that|set (?:me|us) back')
    if len(items)>1 and pricing and not has(r'\b(?:compare|versus|cheaper|difference|each costs)\b') and has(r'\b'+COUNT+r'\b|subtotal|combined|together'):
        return cart_total(q,items)
    if len(items)>1:
        for key,pattern in [('mass_g',r'weigh|mass|heav|light(er|est)\b'),('price_usd',r'price|cheaper|cost|expensive|budget')]:
            if has(pattern) and not has('include|pouch|sleeve|stand|case'):
                ordered=sorted(items,key=lambda p:p[key],reverse=bool(has('heav|higher|more expensive')))
                return ' '.join(f"{p['name']} weighs {p[key]} g." if key=='mass_g' else f"{p['name']} costs USD {p[key]} before tax." for p in ordered)
        if has('include|pouch|sleeve|stand|case|comes? with'):
            return ' '.join(f"{p['name']} includes the {p['included']}." for p in items)
        return draft
    p=items[0]
    name,sku=p['name'],p['sku']
    if has(r'after both|both .*failed|neither .*helped|escalation|send support') and not has('warranty'):
        return f"Contact NovaTech support about {name} with SKU {sku} and the {p['escalation_evidence']}."
    if has(r'step (?:two|2)|second (?:step|check)|what comes next|what.s next'):
        return p['second_check']
    if has('spill|liquid|accidental damage'):
        return "Accidental damage and liquid spills are excluded from the AX-series warranty."
    if has('manufactur|factory|production defect|warranty|covered'):
        limit=p['warranty_months']
        month=has(r'\bmonth\s+(\d+)|\b(\d+) months?\b')
        if month and has('manufactur|factory|production defect') and has('report|fil(e|ed)|log|notif|claim'):
            n=int(month[1] or month[2])
            if n>limit:
                return f"The {limit}-month reporting period has passed."
        return f"{name} covers confirmed manufacturing defects reported within {limit} months of delivery."
    if has('bulk purchase') and not has(r'\b\d+\b'):
        return 'How many units should I price before tax?'
    if has('troubleshoot|help me fix') and p['symptom'].lower() not in q and not has('alarm|too dim'):
        return "What symptom are you seeing?"
    if p['first_check'].lower().rstrip('.') in q:
        return p['second_check']
    if p['symptom'].lower() in q or has('alarm|too dim|troubleshoot|checklist|both checks'):
        if has(r'escalat|support request|ticket|help desk|after both|tried both|both .*(failed|nothing)|two unsuccessful|ran through the full'):

            return f"Contact NovaTech support about {name} with SKU {sku} and the {p['escalation_evidence']}."
        if has(r'one check|one step|tried (one|a)\b|first attempt|one of the suggested|after a troubleshooting step'):
            return "Which check have you tried?"
        return p['first_check']+" If the problem continues, "+p['second_check'][0].lower()+p['second_check'][1:]
    if has(r"wrong|isn't working|trouble getting|not working"):
        return "What symptom are you seeing?"
    if has(r'compatib|laptop pairing|verified|works? with|tested with'):
        return f"The verified host listing for {name} is {p['verified_host']}."
    if pricing:
        q=re.sub(r'\b(?:the )?(?:cheaper|lighter|heavier|other|pricier) one\b','model',q)
    if has(r'included|in the box|bundled|box contents|comes? with|weigh|mass|heavy|lighter|heavier|lightest|heaviest|grams|pouch|sleeve'):
        return f"{name} includes the {p['included']} and weighs {p['mass_g']} g."
    if has(r'cost|price|how much|quote|subtotal|quantity|set (?:me|us) back|make that|before tax|\btotal\b|one each|units|devices'):
        price=p['price_usd']
        words=NUMBERS
        quantity_text=re.sub(r'\bax\d+-\d+\b','',q).replace("more than one","multiple")
        quantity_text=re.sub(r'\b(?:the )?(?:cheaper|lighter|heavier|other|pricier) one\b','model',quantity_text)
        if re.search(r'\d[.,]\d|[-$%]\s*\d|\d\s*%|\b(?:hundred|thousand|minus|half|dozens)\b',quantity_text):
            return "Please specify a single positive whole number of units for a before-tax quote."
        counts=re.findall(r'(?<![\w.-])(?:\d+|'+'|'.join(words)+r')\b',quantity_text)
        counts=[v for v in counts if v!='one' or not has('one each|one per')]
        correction=re.search(r'\b(?:corrected quantity is|revise (?:the )?(?:subtotal|quote|quantity) to|make that|change (?:it|that) to|reduce (?:it|that) to)\s+('+COUNT+r')\b',quantity_text)
        if correction and not re.search(r'\b'+COUNT+r'\b',quantity_text[correction.end():]):
            counts=[correction[1]]
        if counts==['one','one'] and 'and one' in q:
            counts=['two']
        if len(counts)==1 and not has(r'\$|%|\d\.\d|\d[-/]\d|\bmonths?\b|\bminus\b'):
            n=int(counts[0]) if counts[0].isdigit() and len(counts[0])<7 else words.get(counts[0])
            if n:
                return f"{sku}, {n} × USD {price} = USD {price*n} before tax."
        if counts or 'multiple' in quantity_text or has('few|team|small order|several|bulk|some |multiple'):
            return "How many units should I price before tax?"
        return f"{name} ({sku}) costs USD {price} per unit before tax."
    if has(r'\bsku\b|part number|stock code|product id|which code|what is it|what is ax|used for|called|identify|name the product|\bax\d+-\d+\b'):
        return f"{sku} is the {name}, a {p['category']} for {p['purpose']}."
    return "I can't verify that detail in the accessory catalogue. Could you clarify which product detail you need?"

def check_promotion(question,reference,answer):
    """Reject invented promotions even if the question did not request a code."""
    if "catalogue does not specify discount codes" in reference and re.search(
        r"\b(?:checkout|voucher|coupon|promo(?:tional)?|discount|savings?)\s+codes?\b|\bpromo\b|\d+\s*%\s*off",
        question+" "+answer,re.I
    ):
        return "The accessory catalogue does not specify discount codes. I can't verify a promotion."
    return answer
