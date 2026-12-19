"""Only carry validated catalogue names, a topic and an order reference between turns."""
import json
import re

from agent_tools import ROOT, ORDER_ID
from ask_novatech import reply

NAMES = {p["name"] for p in json.loads((ROOT / "products.json").read_text())} | {"NovaDock Duo"}
TOPICS = {
    "stock": (r"stock|inventory|available", "Is {} in stock?"),
    "ram": (r"ram|memory", "How much RAM does {} have?"),
    "screen": (r"screen size|how big|how large", "What is the screen size of {}?"),
    "storage": (r"storage|ssd", "How much storage does {} have?"),
    "warranty": (r"warranty|covered|coverage", "What is the warranty for {}?"),
    "return": (r"return|returns", "Can I return {}?"),
}


def chat_turn(question, memory, database=None):
    previous = memory.get("product")
    previous = previous if isinstance(previous, str) and previous in NAMES else None
    last = memory.get("topic")
    last = last if isinstance(last, str) and last in TOPICS else None
    order = memory.get("order")
    text = question.lower().strip(" .!?")
    # Never replay a previous instruction or infer permission for a ticket.
    if re.search(r"\bticket\b", text):
        return reply(question, database=database), {}
    ids = set(ORDER_ID.findall(question.upper()))
    if ids or re.search(r"\b(order|shipment|parcel|package)\b", text) or re.fullmatch(
        r"(?:has it shipped|where is it|what is its status|track it|what's its status)", text
    ):
        if len(ids) == 1:
            order = ids.pop()
        elif ids or not isinstance(order, str) or not ORDER_ID.fullmatch(order) or "another" in text:
            order = None
        return reply(order or "Where is my order?", database=database), {"order": order}

    if (previous and previous.startswith("NovaBook")) or last in ("ram", "screen", "storage"):
        question = re.sub(r"(?<!NovaBook )\b(Air|Pro)\b", r"NovaBook \1", question, flags=re.I)
    names = [n for n in NAMES if re.search(r"\b" + re.escape(n) + r"\b", question, re.I)]
    topic = next((k for k, (pattern, _) in TOPICS.items() if re.search(r"\b("+pattern+r")\b", text)), None)
    if len(names) > 1:
        return reply(question, database=database), {}
    name = names[0] if names else None
    if name and previous and name != previous and re.search(r"\bcompare (it|that|this)\b", text):
        return reply(f"Compare {previous} and {name}", database=database), {}
    if name and not topic and last and re.fullmatch(
        r"(?:(?:what about|how about|and) )?(?:the )?(?:novabook )?" + re.escape(name.lower().removeprefix("novabook ")), text
    ):
        topic = last
        question = TOPICS[last][1].format(name)
    elif not name:
        if re.search(r"\bnova\w+", text):
            return reply(question, database=database), {}
        if last == "return" and re.search(r"\b(arrived|delivered) \d+ days? ago", text):
            topic = "return"
            question = "Can I return it? " + question
        if last == "warranty" and re.search(r"\b(dropped|spilled|manufacturing defect)\b", text):
            topic = "warranty"
            question = "Is it covered? " + question
        reference = re.search(r"\b(it|its|that one|this one|that laptop|this laptop)\b", question, re.I)
        if reference or topic:
            if not previous:
                return "Which product do you mean? Please give the model name.", {"topic": topic}
            name = previous
            question = re.sub(r"\b(it|its|that one|this one|that laptop|this laptop)\b",
                              lambda m: name + ("'s" if m[0].lower() == "its" else ""), question, flags=re.I)
            if not reference:
                question += " Product: " + name
    state = {"product": name, "topic": topic} if name else {}
    if name and topic == "stock" and "available" in text and "stock" not in text:
        question = TOPICS["stock"][1].format(name)
    if name and re.fullmatch(r"i (want to buy|am interested in) (?:the |a )?" + re.escape(name.lower()), text):
        question = "Search for " + name
    return reply(question, database=database), state
