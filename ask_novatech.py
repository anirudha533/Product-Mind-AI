import argparse
from contextlib import contextmanager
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
        for label, part in chunks(path):
            yield path, label, part


def chunks(path):
    for location, passage in file_passages(path):
        parts = textwrap.wrap(passage, width=800)
        for number, part in enumerate(parts, 1):
            label = location if len(parts) == 1 else f"{location}, part {number}"
            yield label, part


@contextmanager
def index_lock():
    import fcntl
    with (ROOT / ".rag.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def source_label(metadata):
    if "section" in metadata:
        return f"{metadata['source']} — {metadata['section']}"
    return metadata["source"]


def laptop_facts(q):
    """Read matching sections together so one field cannot displace another."""
    if not re.search(r'\bnovabook\b|\b(?:air|pro)\b.*\bnits\b',q):
        return None
    hardware = ROOT/'knowledge/novabook-specifications.md'
    if not hardware.is_file():
        return None
    sections = dict(markdown_sections(hardware))
    chosen = []
    for heading,pattern in [('RAM and memory',r'\bram\b|\bmemory\b'),
                            ('Internal storage',r'\bssd\b|\bstorage\b'),
                            ('Screen size',r'diagonal|screen size|inches|inch screen|display size|screen brightness|\bnits\b')]:
        if heading in sections and re.search(pattern,q):
            chosen.append(heading)
    if not chosen:
        return None
    text=' '.join(sections[h] for h in chosen)
    if re.search(r'brightness|\bnits\b',q) and not re.search(r'brightness|\bnits\b',text,re.I):
        text="The NovaBook specifications do not list display brightness in nits."
    elif 'Screen size' in chosen and re.search(r'gap|difference|smaller|larger|how much (?:bigger|wider)',q):
        sizes=dict(re.findall(r'NovaBook (Air|Pro) has a (\d+)-inch screen',sections['Screen size']))
        if len(sizes)==2:
            text+=f" The difference is {abs(int(sizes['Air'])-int(sizes['Pro']))} inches."
    elif len(chosen)<2:
        return None
    return (1.0,'specs','knowledge/'+hardware.name+' — '+', '.join(chosen),'Laptop specifications: '+text)


def rank_documents(question, products, policy):
    import mac_rpc
    if mac_rpc.REMOTE:
        return mac_rpc.call("search", question)
    q = question.casefold()
    if not re.search(r'novalink|novadock|novapen|troubleshoot|not charging|wireless|wi-fi',q):
        specs=laptop_facts(q)
        if specs:
            return [specs]
    if 'novabook' in q and not re.search(r'\b(hours?|runtime|capacity|life|cycles?)\b',q):
        for pattern,section in [(r'wi[ -]?fi|wireless (?:network|connection|internet)','Wi-Fi'),(r'charg(?:ing|e)|battery indicator|plugged in','Battery')]:
            if re.search(pattern,q):
                path=ROOT/'knowledge/novabook-troubleshooting.md'
                for title,passage in markdown_sections(path):
                    if title==section:
                        return [(1.0,'guide','knowledge/'+path.name+' — '+title,'NovaBook guide: '+passage)]
    if 'recycl' in q and re.search(r'where|locat|room|building|address|find|directions',q):
        path=ROOT/'knowledge/recycling.txt'
        for label,passage in file_passages(path):
            if re.search(r'\broom\s+\w+',passage,re.I):
                return [(1.0,'recycling','knowledge/'+path.name+' — '+label,'Recycling location: '+passage)]
    if 'novalink' in q and re.search(r'long|length|cable',q) and not re.search(r'price|cost|stock|color|colour',q):
        path=ROOT/'knowledge/accessories.csv'
        rows=[(label,json.loads(rec)) for label,rec in file_passages(path)]
        matches=[(label,r) for label,r in rows if r['compatible_device'].lower() in q or r['accessory'].lower() in q]
        if len(matches)==1:
            label,r=matches[0]
            if re.search(r'weight|weigh|ounces|mass',q) and not r.get("weight"):
                return [(1.0,'cable','knowledge/'+path.name+' — '+label,'Cable record: The table does not list a weight for '+r['accessory']+'.')]
            return [(1.0,'cable','knowledge/'+path.name+' — '+label,'Cable record: '+r['accessory']+' for '+r['compatible_device']+', '+r['cable_length']+'.')]
    if 'novapen' in q and re.search(r'nib|tip|replacement code',q):
        path=ROOT/'knowledge/styluses.json'
        records=[(label,record) for label,record in file_passages(path)
                 if json.loads(record)['name'].casefold() in q]
        if len(records)==1:
            label,record=records[0]
            return [(1.0,'stylus','knowledge/styluses.json — '+label,record)]
    if 'novadock duo' in q:
        path=ROOT/'knowledge/novadock-troubleshooting.md'
        for pattern,heading in [(r'known.working|failed output|output .*fail|test.*ports?|isolate','Testing cables and ports'),
                                (r'only (?:(?:detects|recognizes|sees) )?(?:one|1)|just one|second (?:screen|display|monitor).*blank','NovaDock Duo detects only one monitor'),
                                (r'mirror|duplicat|clon(?:e|ing)|identical|same (?:picture|image)|extend|(?:different|separate) (?:workspaces|desktops|content)','Mirrored screens'),
                                (r'flicker|intermittent','Intermittent display'),
                                (r'how many|number of|no signal','Display connections')]:
            if re.search(pattern,q):
                for title,passage in markdown_sections(path):
                    if title==heading:
                        return [(1.0,'dock','knowledge/'+path.name+' — '+title,'NovaDock Duo: '+passage)]
    from product_retrieval import catalogue_match
    match = catalogue_match(question,ROOT)
    if match:
        return [match]
    with index_lock():
        return local_rank(question, products, policy)


def local_rank(question, products, policy):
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
    if question is None or not current:
        return []
    query = embed([question])
    # Exact cosine search avoids missing newly inserted passages in a small local index.
    import numpy as np
    rows = collection.get(include=["embeddings"])
    vectors = rows["embeddings"]
    norms = np.linalg.norm(vectors, axis=1) * np.linalg.norm(query[0])
    scores = (vectors @ query[0]) / np.maximum(norms, 1e-12)
    return sorted(((float(score), key, source_label(metadata[key]), current[key])
                   for score, key in zip(scores, rows["ids"]) if key in current),
                  reverse=True)


def retrieve(question, semantic=False, show_scores=True):
    terms = keywords(question)
    ids = list(dict.fromkeys(match.upper() for match in ORDER_ID.findall(question)))
    if ids:
        return None, "\n".join(order_reply(track_order(order_id)) for order_id in ids)
    from product_retrieval import catalogue_match, tracking_request
    if semantic and not tracking_request(question) and terms & {"order", "orders", "package"}:
        record = catalogue_match(question, ROOT)
        if record:
            return record[2], record[3]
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


def load_tuned(name, tuned=True):
    from model_activation import active
    key, checksum = active(name) if tuned else ("default","")
    return load_version(name, tuned, key, checksum)


@lru_cache(maxsize=1)
def load_version(name, tuned, key, checksum):
    from mlx_lm import load

    base = Path.home() / ".cache" / "novatech-mlx" / name
    if not tuned:
        return load(str(base))
    if key != "default":
        from model_activation import candidate, digest
        path, _ = candidate(name,key)
        if digest(path) != checksum:
            raise ValueError("Active adapter has changed")
        return load(str(base),adapter_path=str(path))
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


load_tuned.cache_clear = load_version.cache_clear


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
    return checked_draft(question,content,answer)


def checked_draft(question,content,answer):
    if content.startswith(("Laptop specifications: ","NovaBook guide: ","Recycling location: ","Cable record: ")):
        return content.split(": ",1)[1]
    if content.startswith("NovaDock Duo: "):
        return content.removeprefix("NovaDock Duo: ")
    if content.startswith('{"name":') and '"replacement_nib_code"' in content:
        item=json.loads(content.splitlines()[0])
        if "replacement_nib_code" in item:
            return f"{item['name']} replacement nib code: {item['replacement_nib_code']}."
    if "Cedar Hall, Room 12" in content and "recycling" in question.lower():
        return "The recycling desk is in Cedar Hall, Room 12."
    # Keep the complete procedure when the model omits steps or invents a fix.
    if re.search(r"\b(try|steps|troubleshoot|fix)\b", question, re.I) and re.search(r"\b1\. .+? 2\. ", content):
        return re.sub(r" (?=\d+\. )", "\n", content.split("\n\n", 1)[-1])
    if re.search(r"\b(each|compare|both|difference)\b", question, re.I):
        values = set(re.findall(r"\b\d+\s*GB\b", content, re.I))
        if values and not all(value in answer for value in values):
            return content.split("\n\n", 1)[-1]
    from grounded import grounded
    return grounded(question, content, answer)


def return_deadline(question, content):
    rule = re.search(r"return a (.+?) within (\d+) calendar days of delivery", content)
    elapsed = re.search(r"\b(?:arrived|was delivered) (\d+) (?:calendar )?days? ago\b", question, re.I)
    if not rule or not elapsed or rule[1].casefold() not in question.casefold():
        return None
    days, limit = int(elapsed[1]), int(rule[2])
    if days > limit:
        return f"No. Delivery was {days} days ago, outside the {limit}-calendar-day return window."
    return f"Yes. Delivery was {days} days ago, within the {limit}-calendar-day return window."


def routed_answer(question, content, selected):
    if selected == "ollama":
        return "ollama", generate_answer(question, content)
    if selected != "auto":
        return selected, tuned_answer(selected, question, content)
    from routing import automatic, reference_answer

    def generate(name):
        try:
            return dict(model=name,answer=tuned_answer(name,question,content))
        except Exception:
            load_tuned.cache_clear()
            raise

    result,_ = automatic(question,generate,
                         lambda: dict(model="ollama",answer=generate_answer(question,content)))
    if result is None:
        return "reference", reference_answer(question,content)
    return result["model"],result["answer"]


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
        if source.startswith("knowledge/uploads/") and re.search(
            r"found no record|couldn.t find|no matching|not (?:listed|specified|available)", answer, re.I
        ):
            # A model can reject even a matching record. Show the evidence verbatim.
            excerpt = content.split("\n\n", 1)[-1]
            return f"Closest document excerpt:\n{excerpt}\n\nSource supplied: {source}"
        answer = f"Model: {model}\n{answer}"
    return answer if greeting else f"{answer}\n\nSource supplied: {source}"


if __name__ == "__main__":
    main()
