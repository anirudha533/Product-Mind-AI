"""Resolve references using canonical catalogue names only."""
import re
from agent_tools import ROOT, ORDER_ID, accessories
from product_retrieval import catalogue_match
import json

def resolve(question, memory, database, dispatch):
    q = question.lower()
    def has(pattern):
        return re.search(pattern,q)
    # Explicit actions and IDs take precedence. Never replay previous requests.
    if has(r'\bnovapen\b') and has('nib|replacement tip') and not has(r'\b(?:ticket|track|shipment)\b') and not ORDER_ID.search(question):
        return dispatch(re.sub(r'\border\b','buy',question,flags=re.I),{},database)
    if ORDER_ID.search(question) or has(r'\bticket\b|\breturns?\b'):
        return dispatch(question,memory,database)
    order = memory.get('order')
    if isinstance(order,str) and ORDER_ID.fullmatch(order) and has(r'\b(it|that order|that parcel)\b') and has('ship|status|track') and not has('another|different|new order'):
        return dispatch(order,{},database)
    catalog = {p['name']:p for p in accessories()}
    prior = memory.get('accessory')
    prior = prior if isinstance(prior,str) and prior in catalog else None
    pair = memory.get('pair')
    if not (isinstance(pair,list) and len(pair)==2 and all(isinstance(n,str) and n in catalog for n in pair) and pair[0]!=pair[1]):
        pair=[]
    hit = catalogue_match(question, ROOT)
    names = [json.loads(s)['name'] for s in hit[3].splitlines() if s.startswith('{')] if hit else []
    if hit and (not names or hit[3].startswith('No exact')):
        return dispatch(question,{},database)
    if len(names)==2:
        pair=names
    elif names or (not has('compatib|works? with') and has(r'\bnova\w+\b|\brecycling\b|\b(?:parcel|shipment|tracking)\b')):
        prior,pair=None,[]
    active = names[0] if len(names)==1 else prior
    if pair and not names:
        if has(r'\b(cheaper|cheapest|pricier|lighter|heavier|lightest|heaviest)\b'):
            key='mass_g' if has('lighter|heavier|lightest|heaviest') else 'price_usd'
            choose=max if has('pricier|heavier|heaviest') else min
            active=choose(pair,key=lambda n:catalog[n][key])
        elif has(r'\bother (?:one|model|option)\b') and active in pair:
            active=next(n for n in pair if n!=active)
        else:
            variants=[n for n in pair if re.search(r'\b'+re.escape(n.split()[-1].lower())+r'\b',q)]
            if len(variants)==1:
                active=variants[0]
        if has(r'how much more|price difference|difference in price'):
            delta=abs(catalog[pair[0]]['price_usd']-catalog[pair[1]]['price_usd'])
            return (f"The unit prices differ by USD {delta} before tax.\nSource: knowledge/accessory-service-catalogue.json",
                    {'pair':pair,'accessory':active})
    if len(names)==2 and has(r'compare|versus|\bvs\b') and has('price|cost') and has('mass|weight|weigh'):
        from ask_novatech import reply
        return reply(question,database=database), {'pair':pair}
    # These promises and specifications require evidence beyond the demo catalogue.
    if has(r'\bhours?\b') and has(r'charge|battery|runtime'):
        return "I can't verify battery runtime from the available specifications.", {}
    if has(r'\b(?:hz|khz|watts?|ip\d{2}|linux|macos|windows|theft|insured against|freight|postage|loaner|assigned|ubuntu|android|voucher|coupon|promotional|restocked|restock|opening hours|overnight|pickup|(?:store|shop) credit|(?:free |complimentary )?on.site (?:engineer|service|visit)|battery (?:life|runtime)|reimburs\w*)\b|\d\s*(?:hz|khz|w)\b|\b(?:free|complimentary)\b.*(?:gift|battery|extra)|\b(?:guarantee|promise|definitely|for free)\b|\b(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b') and not has(r'\b(?:wi-fi|troubleshoot|keyboard settings)\b'):
        state = {'accessory':active} if active else {}
        if pair: state['pair']=pair
        if not state and not hit and not has(r'\bnova\w+|recycling'): state=memory
        return "I can't verify that detail from the available NovaTech records. Please check with support.",state
    if active and not names and has(r'\b(?:novabook|novawatch|novadock)\b') and not has('compatib|works? with'):
        active=None
    if active and not names and not has(r'\b(order status|track|my order|parcel|shipment|refund|smartphone|phone)\b'):
        if has(r'\b(it|its|this|that|them|those|these|one|quote|subtotal|total|price|cost|weight|heavy|bundled|box|verified|warranty|compatible|sku|lighter|heavier|cheaper|instead|model|step|next|failed|attempts|evidence|tried|problem|symptom|issue|alarm|dim|fix|test|checks?|stock|qty|quantity|units|devices|each|take|people|desks)\b') or memory.get('accessory_topic')=='support':
            question=active+'. '+question
            if memory.get('accessory_topic')=='quote' and not has('heavy|weight|mass|warranty|stock|host|compatib|included|box|support|verified') and has(r'\d|quantity|make that|one each|instead|units|devices'):
                question='Subtotal for '+question
    if memory.get('dock_context') is True and has('extend|hdmi|flicker|mirrored|display') and not has(r'\bnova\w+') and not hit:
        question = "NovaDock Duo. "+question
    answer,state=dispatch(question,memory,database)
    if 'novadock duo' in question.lower():
        state['dock_context']=True
    if pair and (len(names)==2 or state.get('accessory') in pair):
        state['pair']=pair
    return answer,state
