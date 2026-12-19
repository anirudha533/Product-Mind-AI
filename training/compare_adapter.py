"""Reload a trained adapter and compare it with the frozen base on one support prompt."""
import argparse
import json
from pathlib import Path

from mlx_lm import generate, load

parser = argparse.ArgumentParser()
parser.add_argument("model", choices=["qwen", "smol"])
parser.add_argument("adapter", type=Path)
args = parser.parse_args()
base = Path.home() / ".cache/novatech-mlx" / args.model
policy = (Path(__file__).resolve().parents[1] / "return-policy.md").read_text()
messages = [
    {"role": "system", "content": "Answer in English using the NovaTech reference below.\n" + policy},
    {"role": "user", "content": "My NovaWatch Fit arrived 17 calendar days ago. Am I still within the return period?"},
]
result = {"messages": messages}
for label, adapter in [("original", None), ("fine_tuned", str(args.adapter))]:
    model, tokenizer = load(str(base), adapter_path=adapter)
    prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
    result[label] = generate(model, tokenizer, prompt=prompt, max_tokens=100)
    del model, tokenizer
(args.adapter / "comparison.json").write_text(json.dumps(result, indent=2) + "\n")
print(json.dumps(result, indent=2))
