"""Carry only typed policy facts between related customer-chat messages."""

import re
from agent_tools import ROOT, route_tool


def number(value):
    return value if type(value) is int and 0 <= value <= 9999 else None


def returns(text, state, prior):
    policy = (ROOT / "return-policy.md").read_text()
    model, limit = re.search(
        r"return a (.+?) within (\d+) calendar days of delivery", policy
    ).groups()
    days = number(prior.get("days"))
    basis = prior.get("basis")
    if basis not in ("purchase", "delivery", "unknown"):
        basis = "unknown"
    # An explicit delivery interval takes precedence over an earlier purchase.
    interval = r"(?<![.\d-])(\d{1,4}) (?:calendar )?days?\b"
    delivery = r"(?:delivered|arrived|received(?: it)?|delivery)"
    purchase = r"(?:purchase|bought|purchased|ordered)"
    match = re.search(delivery + r"\s+(?:was )?" + interval, text)
    after = re.search(interval + r" (?:after|since|from) (?:the )?" + delivery, text)
    amounts = re.findall(interval, text)
    if "days" in text and not amounts:
        days, basis = None, "unknown"
    elif re.search(
        r"\b(?:not|wasn't|wasn’t|never|hasn't|hasn’t) (?:been )?(?:delivered|received)\b",
        text,
    ):
        days, basis = None, "unknown"
    elif match or after:
        days, basis = int((match or after)[1]), "delivery"
    elif len(amounts) > 1 or re.search(
        r"\b(?:not|wasn't|wasn’t|never|hasn't|hasn’t)\b", text
    ):
        days, basis = None, "unknown"
    elif amounts:
        days = int(amounts[0])
        if re.search(purchase, text):
            basis = "purchase"
        elif re.search(delivery, text) or prior.get("asked_delivery") is True:
            basis = "delivery"
        else:
            basis = "unknown"
    elif re.search(purchase, text):
        basis = "purchase"
    elif (
        re.fullmatch(r"(?:(?:from|since|after) )?(?:the )?delivery(?: date)?", text)
        and basis == "unknown"
    ):
        basis = "delivery"
    elif re.search(delivery, text) or re.search(
        r"\b(weeks?|months?|yesterday|today)\b", text
    ):
        days, basis = None, "unknown"
    state.update(days=days, basis=basis)
    if not state["product"]:
        return "Which product do you mean? Please give the model name.", state
    if state["product"] != model:
        return f"I don't have a documented return window for {state['product']}.", state
    source = "\nSource: return-policy.md"
    rule = f"The {model} return window is {limit} calendar days from delivery."
    if days is not None and basis == "delivery":
        verdict = "No, outside" if days > int(limit) else "Yes, within"
        return (
            f"{verdict} the {limit}-day window. Delivery was {days} days ago. "
            + rule
            + source,
            state,
        )
    if days is not None and basis == "unknown":
        return (
            f"If you mean {days} days since delivery, "
            + ("that's outside" if days > int(limit) else "that's within")
            + f" the {limit}-day window. Are you counting from delivery or purchase?"
            + source
        ), state
    state["asked_delivery"] = True
    return rule + " How many days ago was it delivered?" + source, state


def warranty(text, state, prior):
    cause = prior.get("cause")
    if cause not in ("accident", "confirmed", "unknown"):
        cause = "unknown"
    months = number(prior.get("months"))
    negative = re.search(
        r"\b(no|never|not|didn't|didn’t|wasn't|wasn’t|unconfirmed|without)\b", text
    )
    conditional = re.search(r"manufacturing defect .*?\bif confirmed\b",text)
    if negative:
        cause = "unknown"
    elif re.search(
        r"\b(drops?|dropped|spills?|spilled|liquid damage|accidental damage)\b", text
    ):
        cause = "accident"
    elif conditional or re.search(
        r"confirmed (?:a )?manufacturing defect|manufacturing defect (?:was |is )?confirmed",
        text,
    ):
        cause = "confirmed"
    elif prior.get("asked_confirmation") is True and text in (
        "yes",
        "yes it was",
        "yes, it was",
    ):
        cause = "confirmed"
    timing = re.search(r"\b(\d{1,3}) months?\b", text.replace("six months", "6 months"))
    if (
        timing
        and not negative
        and (
            re.search(r"\breport(?:ed)?\b", text)
            and "after delivery" in text
            or re.fullmatch(r"(?:\d{1,3}|six) months?(?: after delivery)?", text)
            and prior.get("asked_months") is True
        )
    ):
        months = int(timing[1])
    state.update(cause=cause, months=months)
    if not state["product"]:
        return "Which product do you mean? Please give the model name.", state
    facts = {
        "accident": "accidental damage",
        "confirmed": "confirmed manufacturing defect",
        "unknown": "",
    }
    query = f"Warranty for {state['product']} {facts[cause]}"
    if months is not None:
        query += f" reported {months} months after delivery"
    tool, answer = route_tool(query)
    if conditional and not negative:
        answer = "If confirmed, " + answer
        state["cause"] = "unknown"
    state["asked_confirmation"] = "Has a manufacturing defect" in answer
    state["asked_months"] = "How many months" in answer
    return f"Tool: {tool}\n{answer}", state


def policy_turn(text, name, previous, topic, memory):
    last = memory.get("topic")
    if last not in ("return", "warranty"):
        last = None
    if topic and topic not in ("return", "warranty"):
        return None
    if not topic:
        if not last:
            return None
        model_only = name and re.fullmatch(
            r"(?:(?:my model is|the model is|it's|it’s|it is|mine is|i have|how about|what about|and) )?"
            r"(?:a |the )?"
            + re.escape(name.lower()).replace("novabook ", "(?:novabook )?"),
            text,
        )
        detail = (
            r"\b(days?|weeks?|months?|yesterday|today|arrived|delivered|delivery|purchase|bought|received|ordered|purchased)\b"
            if last == "return"
            else r"\b(yes|no|drop|dropped|spilled|months?|reported|manufacturing defect|accidental damage|liquid damage)\b"
        )
        if not model_only and not re.search(detail, text):
            return None
        topic = last
    same = last == topic and (not previous or not name or previous == name)
    if re.search(r"\b(another|different|new)\b", text):
        previous, same = None, False
    if not name and re.search(r"\bnova\w+", text):
        previous, same = None, False
    state = dict(product=name or previous, topic=topic)
    handler = returns if topic == "return" else warranty
    return handler(text, state, memory if same else {})
