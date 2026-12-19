import argparse
from functools import lru_cache
import csv
import textwrap
import json
import re
from pathlib import Path
from urllib.request import Request, urlopen

from ask_return_policy import generate_answer
from agent_tools import route_tool
from track_order import ASK_ID, ORDER_ID, order_reply, track_order

ROOT = Path(__file__).parent
STOP_WORDS = set("a an the for of and in is are to can i my after within what which where how do novatech".split())


def keywords(text):
    return set(re.findall(r"[a-z0-9]+", text.casefold())) - STOP_WORDS


def embed(texts):
    payload = json.dumps({"model": "all-minilm", "input": texts}).encode()
    request = Request("http://127.0.0.1:11434/api/embed", payload,
                      {"Content-Type": "application/json"})
    with urlopen(request, timeout=120) as response:
        return json.load(response)["embeddings"]


def markdown_sections(path):
    heading = path.stem
    lines = []
    for line in path.read_text(encoding="utf-8").splitlines():
        match = re.match(r"^#{1,6}\s+(.+)$", line)
        if match:
            if passage := "\n".join(lines).strip():
                yield heading, passage
            heading = match.group(1).strip()
            lines = []
        else:
            lines.append(line)
    if passage := "\n".join(lines).strip():
        yield heading, passage




def file_passages(path):
    suffix = path.suffix.lower()
    if suffix == ".md":
        yield from markdown_sections(path)
    elif suffix == ".pdf":
        from pypdf import PdfReader
        for number, page in enumerate(PdfReader(path).pages, 1):
            yield f"page {number}", page.extract_text() or ""
    elif suffix == ".csv":
        with path.open(encoding="utf-8-sig", newline="") as stream:
            for number, row in enumerate(csv.DictReader(stream), 2):
                yield f"row {number}", json.dumps(row, ensure_ascii=False)
    elif suffix == ".txt":
        paragraphs = re.split(r"\n\s*\n", path.read_text(encoding="utf-8-sig").strip())
        for number, paragraph in enumerate(paragraphs, 1):
            yield f"paragraph {number}", paragraph
    elif suffix == ".json":
        data = json.loads(path.read_text(encoding="utf-8-sig"))
        records = enumerate(data) if isinstance(data, list) else [("", data)]
        for index, record in records:
            location = f"$[{index}]" if isinstance(data, list) else "$"
            yield location, json.dumps(record, ensure_ascii=False)


def guide_sections():
    for path in sorted((ROOT / "knowledge").rglob("*")):
        if not path.is_file():
            continue
        for location, passage in file_passages(path):
            parts = textwrap.wrap(passage, width=800)
            for number, part in enumerate(parts, 1):
                label = location if len(parts) == 1 else f"{location}, part {number}"
                yield path, label, part


def source_label(metadata):
    if "section" in metadata:
        return f"{metadata['source']} — {metadata['section']}"
    return metadata["source"]


def rank_documents(question, products, policy):
    import mac_rpc
    if mac_rpc.REMOTE:
        return mac_rpc.call("search", question)
    import chromadb

    client = chromadb.PersistentClient(path=str(ROOT / ".chroma"))
    collection = client.get_or_create_collection(
        "products-all-minilm", metadata={"hnsw:space": "cosine"}, embedding_function=None
    )
    stored = collection.get(include=["documents"])
    previous = dict(zip(stored["ids"], stored["documents"]))
    current = {}
    changed = []
    descriptions = []
    for product in products:
        product_id = product.get("id", product["name"])
        if product_id in current:
            raise ValueError(f"Duplicate catalogue ID: {product_id}")
        document = json.dumps(product, sort_keys=True, ensure_ascii=False)
        current[product_id] = document
        if previous.get(product_id) != document:
            changed.append(product_id)
            descriptions.append(f"{product['name']} {product['category']} {product['description']}")

    policy_id = "policy:" + policy.name
    if policy_id in current:
        raise ValueError(f"Reserved catalogue ID: {policy_id}")
    policy_text = policy.read_text(encoding="utf-8").strip()
    if policy_text:
        current[policy_id] = policy_text
        if previous.get(policy_id) != policy_text:
            changed.append(policy_id)
            descriptions.append(policy_text)

    metadata = {key: {"source": policy.name if key == policy_id else "products.json"}
                for key in current}
    for index, (path, heading, passage) in enumerate(guide_sections()):
        filename = path.relative_to(ROOT).as_posix()
        key = f"guide:{filename}:{index}"
        if key in current:
            raise ValueError(f"Duplicate document ID: {key}")
        document = f"{heading}\n\n{passage}"
        current[key] = document
        metadata[key] = {"source": filename, "section": heading}
        if previous.get(key) != document:
            changed.append(key)
            descriptions.append(document)

    if changed:
        collection.upsert(ids=changed, documents=[current[key] for key in changed],
                          embeddings=embed(descriptions),
                          metadatas=[metadata[key] for key in changed])
    removed = previous.keys() - current.keys()
    if removed:
        collection.delete(ids=list(removed))
    if not current:
        return []
    result = collection.query(query_embeddings=embed([question]), n_results=len(current),
                              include=["documents", "distances", "metadatas"])
    return [(1 - distance, key, source_label(metadata), document)
            for distance, key, metadata, document in zip(
                result["distances"][0], result["ids"][0],
                result["metadatas"][0], result["documents"][0])]



def retrieve(question, semantic=False, show_scores=True):
    terms = keywords(question)
    ids = list(dict.fromkeys(match.upper() for match in ORDER_ID.findall(question)))
    if ids:
        return None, "\n".join(order_reply(track_order(order_id)) for order_id in ids)
    if terms & {"order", "orders", "shipment", "parcel", "package"} or "track my" in question.lower():
        return None, ASK_ID

    policy = ROOT / "return-policy.md"
    if not semantic and terms & {"return", "returns", "returning", "policy", "days"}:
        return policy.name, policy.read_text(encoding="utf-8")

    catalogue = ROOT / "products.json"
    products = json.loads(catalogue.read_text(encoding="utf-8"))
    if semantic:
        ranked = rank_documents(question, products, policy)
        if show_scores:
            for score, key, source, document in ranked[:5]:
                print(f"{key}: {score:.4f}")
        if ranked and ranked[0][0] >= 0.30:
            return ranked[0][2], ranked[0][3]
        return None, "I couldn't find that information in the NovaTech documents."

    scores = []
    for product in products:
        description = " ".join(product.values())
        scores.append(len(terms & keywords(description)))

    best = max(scores, default=0)
    if not best:
        return None, "I couldn't find that information in the NovaTech documents."

    matches = [item for item, score in zip(products, scores) if score == best]
    return catalogue.name, json.dumps(matches, ensure_ascii=False)


@lru_cache(maxsize=1)
def load_tuned(name, tuned=True):
    from mlx_lm import load

    base = Path.home() / ".cache" / "novatech-mlx" / name
    if not tuned:
        return load(str(base))
    selected = ROOT / "training/adapters/clean-v2" / name / "selected"
    if selected.exists():
        import hashlib
        manifest = ROOT / "training/evaluation/clean-v2/selection.json"
        expected = json.loads(manifest.read_text())[name]["sha256"]
        if hashlib.sha256((selected / "adapters.safetensors").read_bytes()).hexdigest() != expected:
            raise ValueError(f"Unexpected clean-v2 weights for {name}")
        return load(str(base), adapter_path=str(selected))
    tuning = ROOT / "training" / "tuning"
    results = json.loads((tuning / "results.json").read_text())
    adapter = tuning / name / results[name]["best"]
    return load(str(base), adapter_path=str(adapter))


def tuned_answer(name, question, content):
    import mac_rpc
    if mac_rpc.REMOTE:
        return mac_rpc.call("answer", name, question, content)
    from mlx_lm import generate

    model, tokenizer = load_tuned(name)
    messages = [
        {"role": "system", "content": "You are NovaTech’s support assistant. Answer in English using only the supplied reference. Ask for missing details when needed.\n\nNovaTech reference material:\n" + content},
        {"role": "user", "content": question},
    ]
    prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    answer = generate(model, tokenizer, prompt=prompt, max_tokens=192).strip()
    # Keep the complete procedure when the model omits steps or invents a fix.
    if re.search(r"\b(try|steps|troubleshoot|fix)\b", question, re.I) and re.search(r"\b1\. .+? 2\. ", content):
        return re.sub(r" (?=\d+\. )", "\n", content.split("\n\n", 1)[-1])
    if re.search(r"\b(each|compare|both|difference)\b", question, re.I):
        values = set(re.findall(r"\b\d+\s*GB\b", content, re.I))
        if values and not all(value in answer for value in values):
            return content.split("\n\n", 1)[-1]
    return answer


def return_deadline(question, content):
    rule = re.search(r"return a (.+?) within (\d+) calendar days of delivery", content)
    elapsed = re.search(r"\b(?:arrived|was delivered) (\d+) (?:calendar )?days? ago\b", question, re.I)
    if not rule or not elapsed or rule[1].casefold() not in question.casefold():
        return None
    days, limit = int(elapsed[1]), int(rule[2])
    if days > limit:
        return f"No. Delivery was {days} days ago, outside the {limit}-calendar-day return window."
    return f"Yes. Delivery was {days} days ago, within the {limit}-calendar-day return window."


def preferred_model(question):
    technical = re.search(r"\b(troubleshoot|fix|connect|battery|charging|error|steps|try|why|how)\b", question, re.I)
    return "qwen" if technical else "smol"


def routed_answer(question, content, selected):
    if selected == "ollama":
        return "ollama", generate_answer(question, content)
    if selected != "auto":
        return selected, tuned_answer(selected, question, content)
    technical = preferred_model(question) == "qwen"
    choices = ["qwen", "smol"] if technical else ["smol", "qwen"]
    for name in choices:
        try:
            answer = tuned_answer(name, question, content)
            if answer:
                return name, answer
        except (OSError, ImportError, ValueError, RuntimeError, KeyError) as error:
            print(f"{name} unavailable ({type(error).__name__}). Trying fallback.")
            load_tuned.cache_clear()
    return "ollama", generate_answer(question, content)


def main():
    parser = argparse.ArgumentParser(description="Ask NovaTech about products or returns.")
    parser.add_argument("question")
    parser.add_argument("--semantic", action="store_true", help="Rank company documents by embedding similarity and show scores")
    parser.add_argument("--model", choices=["auto", "ollama", "qwen", "smol"], default="auto",
                        help="Automatically route questions or select a model manually.")
    args = parser.parse_args()
    print(reply(args.question, args.model, args.semantic))


def reply(question, selected="auto", semantic=False, database=None):
    tool = route_tool(question, database)
    if tool:
        return f"Tool: {tool[0]}\n{tool[1]}"
    greeting = question.lower().strip(" .!?") in {"hi", "hello", "hey"}
    if greeting:
        source, content = "NovaTech", "Greet the customer and ask how you can help with NovaTech products."
    else:
        source, content = retrieve(question, semantic or selected != "ollama", show_scores=semantic)
    if source is None:
        return content
    words = keywords(question)
    purchase_only = words & {"bought", "purchased", "ordered", "purchase"} and not words & {
        "delivered", "delivery", "received", "arrived"
    }
    decision = return_deadline(question, content) if source == "return-policy.md" else None
    if decision and re.search(r"\b(return|eligible|eligibility)\b", question, re.I):
        answer = decision
    elif source == "return-policy.md" and purchase_only and "of delivery" in content.lower():
        answer = content.split("\n\n", 1)[-1].strip() + "\nWhen was your item delivered?"
    else:
        model, answer = routed_answer(question, content, selected)
        answer = f"Model: {model}\n{answer}"
    return answer if greeting else f"{answer}\n\nSource supplied: {source}"


if __name__ == "__main__":
    main()
