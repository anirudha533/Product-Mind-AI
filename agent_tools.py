"""Local NovaTech demo tools. Only explicit ticket requests write to disk."""
import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path
from uuid import uuid4

from track_order import ASK_ID, ORDER_ID, order_reply, track_order

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
KB = ROOT / "knowledge"


def accessories():
    return json.loads((KB / "accessory-service-catalogue.json").read_text())


def search_products(query):
    query = query.strip().casefold()
    if not query:
        return "Which product name should I search for?"
    catalogue = json.loads((ROOT / "products.json").read_text())
    matches = [p for p in catalogue if query in p["name"].casefold()]
    return "\n".join(f"{p['name']} — {p['description']}" for p in matches) or "No matching product found."


def compare_products(names):
    if len(set(names)) != 2:
        return "Please specify two different product names."
    specs = (KB / "novabook-specifications.md").read_text()
    items = {p["name"]: p for p in accessories()}
    lines = []
    for name in names:
        if name in ("NovaBook Air", "NovaBook Pro"):
            facts = re.findall(re.escape(name) + r" (?:has |comes with )([^.,]+)", specs)
            lines.append(f"{name}: " + ", ".join(facts))
        elif name in items:
            p = items[name]
            lines.append(f"{name}: USD {p['price_usd']} before tax, {p['mass_g']} g, includes {p['included']}")
        else:
            return f"Comparison details are unavailable for {name}."
    return "\n".join(lines)


def check_inventory(name):
    stock = json.loads((DATA / "inventory.json").read_text())
    if name not in stock:
        return "Stock information is unavailable for that product."
    if stock[name] == 0:
        return f"{name} is out of stock."
    return f"{name} has {stock[name]} units in stock."


def check_warranty(name, question):
    if name == "NovaBook Air":
        policy = (KB / "novabook-air-warranty.md").read_text()
        limit = int(re.search(r"within (\d+) months", policy)[1])
    else:
        item = next((p for p in accessories() if p["name"] == name), None)
        if not item:
            return f"I have no warranty terms for {name}."
        limit = item["warranty_months"]
    rule = f"{name} covers confirmed manufacturing defects reported within {limit} months of delivery."
    if re.search(r"\b(no|not|never|didn['’]t|wasn['’]t|without|unconfirmed)\b", question):
        return rule + " Please clarify the cause and whether a manufacturing defect was confirmed."
    if name != "NovaBook Air":
        if re.search(r"\b(liquid|spill|spills|spilled)\b",question):
            return "Liquid spills are excluded from the accessory warranty."
        if re.search(r"confirmed|verified",question) and re.search(r"manufacturing|factory",question) and re.search(r"report|filed|notifi|logged",question):
            month = re.search(r"month (\d+)|([0-9]+) months? after (?:receipt|delivery)",question)
            if month and re.search(r"delivery|receipt",question):
                elapsed = int(month[1] or month[2])
                if elapsed != limit:
                    return ("Covered. " if elapsed < limit else "Outside the reporting window. ") + rule
    if re.search(r"\b(dropped|drops?|spilled|spills?|accidental damage|liquid damage)\b", question):
        return "Accidental damage from drops or spills is excluded."
    if not re.search(r"\bconfirmed manufacturing defect\b", question):
        return rule + " Has a manufacturing defect been confirmed?"
    question = re.sub(r"\bsix months\b", "6 months", question)
    timing = re.search(r"\breported (?:it )?(\d{1,3}) months? after delivery\b", question)
    if not timing:
        return rule + " How many months after delivery was the defect reported?"
    months = int(timing[1])
    if months == limit:
        return rule + " Please provide the exact delivery and report dates to check the deadline."
    return ("Covered. " if months < limit else "Outside the reporting window. ") + rule


def create_ticket(issue, database):
    if len(issue.strip()) < 5 or len(issue) > 2000:
        return "Please describe the issue in 5 to 2,000 characters."
    with closing(sqlite3.connect(database)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS tickets (id TEXT PRIMARY KEY, issue TEXT, status TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP)")
        existing = db.execute("SELECT id FROM tickets WHERE issue = ? COLLATE NOCASE AND status='open'", (issue,)).fetchone()
        if existing:
            return f"Existing open demo ticket {existing[0]}."
        ticket = "TK-" + uuid4().hex[:12].upper()
        db.execute("INSERT INTO tickets(id, issue, status) VALUES (?, ?, 'open')", (ticket, issue))
    return f"Created local demo ticket {ticket}."


def route_tool(question, database=None):
    text = question.casefold().strip()
    request = re.fullmatch(r"(?:please |can you |could you )?(?:open|create|raise|file|submit) (?:a |an |my )?(?:support )?ticket(?:\s*(?:for |about |regarding |[:\-]\s*)(.*))?[.?!]?", text)
    if request:
        issue = (request[1] or "").strip(" .?!")
        return "create_ticket", create_ticket(issue, database or DATA / "tickets.sqlite3")
    ids = list(dict.fromkeys(ORDER_ID.findall(question.upper())))
    if ids:
        return "track_order", "\n".join(order_reply(track_order(key)) for key in ids)
    from product_retrieval import accessory_context, tracking_request
    context = accessory_context(question, ROOT)
    if context and not tracking_request(text):
        name, query = context
        if query:
            return "search_products", search_products(query)
        if not name and re.search(r"compare|versus|\bvs\b",text) and re.search("price|cost",text) and re.search("weight|mass|weigh",text):
            targets=[p["name"] for p in accessories() if p["name"].lower() in text]
            if len(targets)==2:
                return "compare_products",compare_products(targets)
        if not name or not re.search(r"\b(stock|inventory|units available|available to buy|warranty|covered|coverage)\b", text):
            return None
        if re.search(r"\b(warranty|covered|coverage)\b", text):
            return "check_warranty", check_warranty(name,text)+"\nSource: knowledge/accessory-service-catalogue.json + knowledge/accessory-service-terms.md"
        return "check_inventory", check_inventory(name)
    if re.search(r"\b(order status|shipment|parcel|my order|track my package)\b", text):
        return "track_order", ASK_ID
    search = re.fullmatch(r"(?:please )?(?:search(?: the catalogue)? for|find|look up) (.+)", text)
    if search:
        return "search_products", search_products(search[1].rstrip(".?"))
    catalogue = json.loads((ROOT / "products.json").read_text())
    names = [p["name"] for p in catalogue] + ["NovaDock Duo"]
    found = [name for name in names if re.search(r"\b"+re.escape(name.casefold())+r"\b", text)]
    if re.search(r"\b(compare|versus|vs|difference between)\b", text):
        if "novabook" in text and re.search(r"\bair\b", text) and re.search(r"\bpro\b", text):
            found = list(dict.fromkeys(found + ["NovaBook Air", "NovaBook Pro"]))
        return "compare_products", compare_products(found)
    if re.search(r"\b(stock|inventory|units available|available to buy)\b", text):
        if not found:
            return "check_inventory", "Which exact product should I check for stock?"
        return "check_inventory", "\n".join(check_inventory(n) for n in found)
    if re.search(r"\b(warranty|covered|coverage)\b", text):
        if len(found) != 1:
            return "check_warranty", "Which product model is this for? Please give the delivery timing and cause of the fault."
        answer = check_warranty(found[0], text)
        if not answer.startswith("I have no warranty"):
            source = "novabook-air-warranty.md" if found[0] == "NovaBook Air" else "accessory-service-catalogue.json"
            answer += f"\nSource: knowledge/{source}"
        return "check_warranty", answer
    return None
