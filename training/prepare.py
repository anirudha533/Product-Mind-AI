"""Convert NovaTech conversations to one masked chat example per assistant turn."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
destination = ROOT / "training" / "prepared"
destination.mkdir(exist_ok=True)
for source, output in [("train", "train"), ("validation", "valid")]:
    turns = 0
    with (destination / f"{output}.jsonl").open("w") as out:
        for line in (ROOT / "data" / "splits" / f"{source}.jsonl").read_text().splitlines():
            record = json.loads(line)
            history = []
            for message in record["messages"]:
                role = message["role"]
                content = message.get("content", "")
                if role == "system" and record.get("tools"):
                    content += "\nAvailable tools: " + json.dumps(record["tools"])
                    content += '\nTo call a tool, output <tool_call>{"name":"...","arguments":{...}}</tool_call>.'
                if message.get("tool_calls"):
                    content = "\n".join("<tool_call>" + json.dumps(call["function"]) + "</tool_call>"
                                        for call in message["tool_calls"])
                if role == "tool":
                    content = f'{message["name"]}: {content}'
                history.append({"role": role, "content": content})
                if role == "assistant":
                    print(json.dumps({"messages": history}, ensure_ascii=False), file=out)
                    turns += 1
    print(f"{source}: {turns} assistant turns")
