"""Build multi-turn English examples from the accessory catalogue, without test files."""
from pathlib import Path
import json,random,hashlib
ROOT=Path(__file__).resolve().parents[1]
dest=ROOT/'data/expanded-v3'
prepared=ROOT/'training/prepared-v3'
def rows(p):return [json.loads(l) for l in p.read_text().splitlines()]
def write(p,x):p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in x))
items=json.loads((ROOT/'knowledge/accessory-service-catalogue.json').read_text())
terms=(ROOT/'knowledge/accessory-service-terms.md').read_text()
def make(i,a,b):
    name=a['name'];other=b['name']
    n=i%8+3
    price=a['price_usd']
    group=i%4
    def bill(p,k):
        return f"{p['name']}: {k} × USD {p['price_usd']} = USD {k*p['price_usd']} before tax."
    def unknown(detail):return f"The supplied information does not specify {detail}."
    if group==0:
        q=[
        (f"I'm arranging a workshop with {name}. What does one sell for?",bill(a,1)),
        (f"Please work out the invoice subtotal for {n} participants at one each.",bill(a,n)),
        ("Two people cancelled. Recalculate using the reduced count.",bill(a,n-2)),
        (f"We may choose {other} instead. What would the same quantity cost?",bill(b,n-2)),
        ("What is the weight of a single one of the new choice?",f"{other} weighs {b['mass_g']} g."),
        ("Can I count on complimentary express delivery?",unknown("express delivery or its cost"))]
    elif group==1:
        lo,hi=sorted([a,b],key=lambda x:x['mass_g'])
        q=[
        (f"I need to pack either {name} or {other}. How many grams does each add?",' '.join(f"{p['name']} weighs {p['mass_g']} g." for p in [a,b])),
        ("Which would put less strain on my bag?",f"{lo['name']} is lighter at {lo['mass_g']} g."),
        ("What would a pair of the lighter option cost?",bill(lo,2)),
        ("Now quote me for a pair of the heavier alternative.",bill(hi,2)),
        ("What does that one do?",f"{hi['name']} is a {hi['category']} for {hi['purpose']}."),
        ("Is a waterproof rating published?",unknown("a waterproof rating"))]
    elif group==2:
        q=[
        (f"Can you identify {a['sku']} from our office register?",f"{name} is a {a['category']} for {a['purpose']}."),
        (f"On that device, {a['symptom']}. Where should I begin?",a['first_check']),
        ("I followed the initial instruction. The same thing is still happening. What's next?",a['second_check']),
        ("I completed both checks without success. What should I include for the service team?",f"Contact NovaTech support with SKU {a['sku']} and the {a['escalation_evidence']}."),
        ("What is the estimated turnaround for this repair?",unknown("repair turnaround time")),
        ("Remind me of the period for reporting a confirmed factory defect.",f"{name} has a {a['warranty_months']}-month reporting period from delivery.")]
    else:
        k=a['warranty_months']+(-2 if i%8==3 else 3)
        verdict='within' if k<a['warranty_months'] else 'outside'
        q=[
        (f"Our onboarding list mentions {name}. Which computer was it tested with?",f"The verified host for {name} is {a['verified_host']}."),
        ("Can you confirm it runs with a Raspberry Pi?",unknown("Raspberry Pi compatibility")),
        ("What if a drink spills on this accessory? Would the warranty pay?",'Liquid spills are excluded from the accessory warranty.'),
        (f"Separate issue on {name}. We reported a confirmed factory defect {k} months after delivery. Was that on time?",f"That report was {verdict} the {a['warranty_months']}-month window."),
        (f"Changing to {other}, what's packed with it?",f"{other} includes the {b['included']}."),
        ("Does the replacement model have a published trade-in value?",unknown("trade-in value"))]
    m=[dict(role='system',content="You are NovaTech’s support assistant. Answer in English using only the supplied reference. Ask for missing details when needed.\n\nNovaTech reference material:\n"+json.dumps([a,b])+ '\n'+terms)]
    for user,answer in q:m.extend([dict(role='user',content=user),dict(role='assistant',content=answer)])
    return {'messages':m}
if __name__=='__main__':
    for p in [prepared,dest]:p.mkdir(exist_ok=True)
    old=rows(ROOT/'data/splits/train.jsonl')
    new=[make(i,items[(i*7)%64],items[((i*7)%64)^1]) for i in range(40)]
    assert len({r['messages'][1]['content'] for r in new})==len(new)
    write(dest/'added.jsonl',new);write(dest/'train.jsonl',old+new)
    turns=[{'messages':r['messages'][:j]} for r in new for j in range(3,len(r['messages'])+1,2)]
    rng=random.Random(625)
    turns+=rng.sample(rows(ROOT/'training/prepared/train.jsonl'),48)
    rng.shuffle(turns)
    write(prepared/'train.jsonl',turns)
    write(prepared/'valid.jsonl',rows(ROOT/'training/prepared/valid.jsonl'))
    print(len(old),len(new),len(turns))
