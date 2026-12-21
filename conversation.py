"""Resolve short follow-ups using the active product, policy facts or order."""

import json
import re

from agent_tools import ROOT, ORDER_ID
from ask_novatech import reply
from policy_context import policy_turn

NAMES = {p["name"] for p in json.loads((ROOT / "products.json").read_text())} | {
    "NovaDock Duo"
}
TOPICS = {
    "stock": (r"stock|inventory|available", "Is {} in stock?"),
    "ram": (r"ram|memory", "How much RAM does {} have?"),
    "screen": (r"screen size|how big|how large", "What is the screen size of {}?"),
    "storage": (r"storage|ssd", "How much storage does {} have?"),
    "warranty": (r"warranty|covered|coverage", "What is the warranty for {}?"),
    "return": (r"return|returns", "Can I return {}?"),
}


def chat_turn(question, memory, database=None):
    from long_context import resolve
    return resolve(question,memory,database,_dispatch)


def _dispatch(question, memory, database=None):
    from product_retrieval import accessory_context, tracking_request
    # Store a validated name and topic only. Never replay a user instruction.
    if not ORDER_ID.search(question.upper()) and not tracking_request(question) and not re.search(r"\bticket\b", question, re.I):
        context = accessory_context(question, ROOT)
        prior = memory.get("accessory")
        if not context and isinstance(prior, str) and prior in NAMES and not re.search(r"\bnova\w+|\b(?:returns?|orders?|phone|laptop|refund)\b",question,re.I):
            topic = memory.get("accessory_topic")
            if topic == "quote" and re.search(r"\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten|dozen)\b",question,re.I):
                question = f"Subtotal for {prior}. {question}"
            elif re.search(r"\b(it|its|that one|this one|price|weight|sku|warranty|compatible|stock)\b",question,re.I) or (
                topic == "support" and re.search(r"tried|step|attempt|check|alarm|dim|instruction|symptom|happening|problem|trouble|seeing",question,re.I)
            ):
                question = f"{prior}. {question}"
            context = accessory_context(question, ROOT)
        if context:
            name, query = context
            state = {"accessory": name} if name else {}
            if name and re.search(r"price|subtotal|total|cost|buying|estimate|set me back|how much",question,re.I):
                state["accessory_topic"] = "quote"
            elif name and re.search(r"trouble|wrong|fix|working|check|attempt|alarm|dim|issue",question,re.I):
                state["accessory_topic"] = "support"
            return reply("Search for "+query if query else question, database=database), state
    previous = memory.get("product")
    previous = previous if isinstance(previous, str) and previous in NAMES else None
    last = memory.get("topic")
    last = last if isinstance(last, str) and last in TOPICS else None
    order = memory.get("order")
    text = question.lower().strip(" .!?")
    # Never replay a previous instruction or infer permission for a ticket.
    if re.search(r"\bticket\b", text):
        return reply(question, database=database), {}
    if re.search(r"\b(?:smartphone|phone)\b", text) and re.search(
        r"overheat|too hot", text
    ):
        guide = (
            (ROOT / "knowledge/phone-temperature.md")
            .read_text()
            .split("## Overheating", 1)[1]
            .strip()
        )
        return guide + "\nSource: knowledge/phone-temperature.md — Overheating", {}
    if (
        re.search(r"\blaptop\b", text)
        and re.search(r"\b(programming|coding|development)\b", text)
        and re.search(r"\b(best|recommend|which)\b", text)
    ):
        products = json.loads((ROOT / "products.json").read_text())
        item = next(
            p
            for p in products
            if p["category"] == "Laptop" and "development" in p["description"]
        )
        return (
            f"I recommend the {item['name']} for programming. The catalogue describes it as a "
            f"{item['description'].lower()}.\nSource: products.json",
            {"product": item["name"]},
        )
    ids = set(ORDER_ID.findall(question.upper()))
    if len(ids) > 1:
        return reply(question, database=database), {}
    tracking = re.search(
        r"\b(order|shipment|parcel|package)\b", text
    ) and not re.search(r"\b(returns?|warranty|covered)\b", text)
    if (ids or tracking) and re.search(r"\b(returns?|warranty|covered)\b", text):
        # A shipment status does not establish return or warranty eligibility.
        ids = set()
        tracking = False
    if (
        ids
        or tracking
        or re.fullmatch(
            r"(?:has it shipped|where is it|what is its status|track it|what's its status)",
            text,
        )
    ):
        if len(ids) == 1:
            order = ids.pop()
        elif (
            not isinstance(order, str)
            or not ORDER_ID.fullmatch(order)
            or re.search(
                r"another|different|other order|new order|\bNT-", question, re.I
            )
        ):
            order = None
        return reply(order or "Where is my order?", database=database), {"order": order}

    if (previous and previous.startswith("NovaBook")) or last in (
        "ram",
        "screen",
        "storage",
    ):
        question = re.sub(
            r"(?<!NovaBook )\b(Air|Pro)\b", r"NovaBook \1", question, flags=re.I
        )
    names = [
        n for n in NAMES if re.search(r"\b" + re.escape(n) + r"\b", question, re.I)
    ]
    topic = next(
        (
            k
            for k, (pattern, _) in TOPICS.items()
            if re.search(r"\b(" + pattern + r")\b", text)
        ),
        None,
    )
    if len(names) > 1 or (
        re.search(r"\bcompare\b", text) and "air" in text and "pro" in text
    ):
        return reply(question, database=database), {}
    name = names[0] if names else None
    if re.search(r"\breturns?\b", text):
        topic = "return"
    elif re.search(r"\b(warranty|covered|coverage)\b", text):
        topic = "warranty"
    if not name and previous:
        category = re.search(r"\b(smartwatch|watch|laptop|smartphone|phone)\b", text)
        if category and not previous.startswith(
            {"watch": "NovaWatch", "smartwatch": "NovaWatch", "laptop": "NovaBook"}.get(
                category[1], "NovaPhone"
            )
        ):
            previous, memory = None, {}
    policy = policy_turn(text, name, previous, topic, memory)
    if policy:
        return policy
    if (
        name
        and previous
        and name != previous
        and re.search(r"\bcompare (it|that|this)\b", text)
    ):
        return reply(f"Compare {previous} and {name}", database=database), {}
    if (
        name
        and not topic
        and last
        and re.fullmatch(
            r"(?:(?:what about|how about|and) )?(?:the )?(?:novabook )?"
            + re.escape(name.lower().removeprefix("novabook ")),
            text,
        )
    ):
        topic = last
        question = TOPICS[last][1].format(name)
    elif not name:
        if re.search(r"\bnova\w+", text):
            return reply(question, database=database), {}
        reference = re.search(
            r"\b(it|its|that one|this one|that laptop|this laptop)\b", question, re.I
        )
        if reference or topic:
            if not previous:
                return "Which product do you mean? Please give the model name.", {
                    "topic": topic
                }
            name = previous
            question = re.sub(
                r"\b(it|its|that one|this one|that laptop|this laptop)\b",
                lambda m: name + ("'s" if m[0].lower() == "its" else ""),
                question,
                flags=re.I,
            )
            if not reference:
                question += " Product: " + name
    state = {"product": name, "topic": topic} if name else {}
    if name and topic == "stock" and "available" in text and "stock" not in text:
        question = TOPICS["stock"][1].format(name)
    if name and re.fullmatch(
        r"i (want to buy|am interested in) (?:the |a )?" + re.escape(name.lower()), text
    ):
        question = "Search for " + name
    return reply(question, database=database), state
