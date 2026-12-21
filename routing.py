"""Shared automatic routing policy for chat and the model playground."""
import os
import re
import subprocess
import sys

import mac_rpc

FAILURES = (ImportError, RuntimeError, OSError, ValueError, KeyError, MemoryError, TimeoutError)


def resources():
    """Docker must measure the Mac running inference, not the Linux container."""
    if mac_rpc.REMOTE:
        try:
            return mac_rpc.call("resources")
        except OSError:
            return dict(pressure="unavailable",load=None,training=False)
    import training_control
    pressure = "unknown"
    if sys.platform == "darwin":
        try:
            level = subprocess.check_output(
                ["/usr/sbin/sysctl", "-n", "kern.memorystatus_vm_pressure_level"],
                text=True, timeout=1).strip()
            pressure = {"1":"normal", "2":"warning", "4":"critical"}.get(level, "unknown")
        except (OSError, subprocess.SubprocessError):
            pass
    try:
        load = round(os.getloadavg()[0] / (os.cpu_count() or 1), 2)
    except (AttributeError, OSError):
        load = None
    return dict(pressure=pressure, load=load, training=training_control.training_active())


def classify(question):
    text = question.casefold()
    if re.search(r"\b(warranty|guarantee|eligib\w*|refund\w*|return\w*|policy|covered|excluded|claim)\b", text):
        return "policy"
    if re.search(r"\b(troubleshoot\w*|fix\w*|connect\w*|battery|charg\w*|error|steps|try|why|problem|issue|broken|failed|failure|reset|repair|won.t|can.t|cannot|not working|how (?:do|can|to))\b",text):
        return "technical support"
    if re.search(r"\b(compare|both|versus|vs|difference\w*|recommend\w*|better|best|cheaper|total|calculate|cost|price|weigh\w*)\b",text):
        return "comparison or product details"
    if len(text.split()) > 22 or text.count("?") > 1:
        return "multi-part or long question"
    return "simple lookup"


def plan(question, state):
    category = classify(question)
    if state["pressure"]=="unavailable":
        return [],category,"Mac worker unavailable"
    if state["pressure"] == "critical" or state["training"]:
        return [], category, "training in progress" if state["training"] else "critical memory pressure"
    if state["pressure"] == "warning" or (state["load"] or 0) >= 1.5:
        # Historical Mac measurements favored Qwen on both peak MLX memory and time.
        return ["qwen"], category, "memory warning" if state["pressure"] == "warning" else "high system load"
    return (["smol","qwen"] if category=="simple lookup" else ["qwen","smol"]), category, "question type"


def memory_failure(error):
    return isinstance(error, MemoryError) or bool(re.search(
        r"out of memory|insufficient memory|outofmemory", str(error), re.I))


def automatic(question, generate, fallback=None):
    state = resources()
    choices, category, reason = plan(question,state)
    trace = dict(resources=state, category=category, reason=reason, attempts=[])
    if fallback is not None and len(choices)==2:
        choices.append("ollama")
    for index,name in enumerate(choices):
        if index:
            # Don't start a more expensive retry if conditions changed after failure.
            state = resources()
            allowed,_,why = plan(question,state)
            if not allowed or (len(allowed)==1 and name not in allowed):
                trace.update(resources=state, reason=why)
                break
        try:
            result = fallback() if name=="ollama" else generate(name)
            answer = result.get("answer")
            if isinstance(answer,str) and answer.strip():
                trace["attempts"].append(dict(model=name,status="answered"))
                return result,trace
            status="empty response"
        except FAILURES as error:
            status=type(error).__name__
            if memory_failure(error):
                status="memory exhausted"
        print(f"{name} unavailable ({status}). Trying fallback.")
        trace["attempts"].append(dict(model=name,status=status))
        if status=="memory exhausted":
            trace["reason"]=status
            break
    return None,trace


def reference_answer(question,content):
    if question.lower().strip(" .!?") in {"hi","hello","hey"}:
        return "Hello! How can I help you with NovaTech products?"
    if content:
        return "The model is unavailable. Here is the matching reference:\n"+content
    return "No model or matching reference is available. Please try again later."
