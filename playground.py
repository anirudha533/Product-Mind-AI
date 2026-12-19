"""Compare raw model outputs on one shared, explicitly configured input."""
import json
from time import perf_counter

from agent_tools import route_tool
from ask_novatech import ROOT, load_tuned, rank_documents, preferred_model


def validate(options):
    if options.get("mode") not in ("auto", "qwen", "smol", "both"):
        raise ValueError
    for key in ("rag", "tools", "tuned"):
        if type(options.get(key)) is not bool:
            raise ValueError
    if type(options.get("tokens")) is not int or not 16 <= options["tokens"] <= 512:
        raise ValueError
    if type(options.get("temp")) not in (float, int) or not 0 <= options["temp"] <= 1:
        raise ValueError


def generate_one(name, messages, options):
    import mac_rpc
    if mac_rpc.REMOTE:
        return mac_rpc.call("generate", name, messages, options)
    from mlx_lm import generate
    from mlx_lm.sample_utils import make_sampler

    start = perf_counter()
    # Release the old weights before loading the next model on low-memory Macs.
    load_tuned.cache_clear()
    model, tokenizer = load_tuned(name, options["tuned"])
    prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    output = generate(model, tokenizer, prompt=prompt, max_tokens=options["tokens"],
                      sampler=make_sampler(temp=float(options["temp"])))
    return dict(model=name, answer=output.strip(), seconds=round(perf_counter()-start, 2))


def run(question, options, database=None):
    tool = route_tool(question, database) if options["tools"] else None
    source = content = ""
    if tool:
        source, content = "Tool · " + tool[0], tool[1]
    elif options["rag"]:
        ranked = rank_documents(question, json.loads((ROOT/"products.json").read_text()), ROOT/"return-policy.md")
        if ranked and ranked[0][0] >= .30:
            source, content = ranked[0][2:]
    system = "Answer in English. If you lack information, say so. Never claim to have performed an action without a tool result."
    if content:
        system = ("You are NovaTech’s support assistant. Answer in English using only the supplied reference. "
                  "Repeat the reference exactly, including all steps, numbers and IDs. Do not add advice.\n\n"
                  "NovaTech reference material:\n" + content)
    elif options["rag"]:
        system += "\nNo matching company reference was found. Ask for clarification."
    messages = [{"role":"system", "content":system}, {"role":"user", "content":question}]
    mode = options["mode"]
    names = ["qwen","smol"] if mode == "both" else [mode]
    if mode == "auto":
        first = preferred_model(question)
        names = [first, "smol" if first == "qwen" else "qwen"]
    results = []
    for name in names:
        try:
            result = generate_one(name, messages, options)
        except (ImportError, RuntimeError, OSError, ValueError, KeyError):
            result = dict(model=name, error="Model unavailable. Check local weights and adapters.")
        results.append(result)
        if mode == "auto" and result.get("answer"):
            break
    return dict(source=source, reference=content, results=results)
