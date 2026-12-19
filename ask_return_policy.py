import argparse
import json
from pathlib import Path
from urllib.request import Request, urlopen


def generate_answer(question, content):
    import mac_rpc
    if mac_rpc.REMOTE:
        return mac_rpc.call("fallback", question, content)
    messages = [
        {"role": "system", "content": "Answer in English using only the supplied document. If it does not cover the question, say so. For returns, distinguish purchase from delivery. If only the purchase date is given, state the policy and ask when the item was delivered before deciding eligibility. Be concise."},
        {"role": "user", "content": f"Document:\n{content}\nQuestion: {question}"},
    ]
    payload = {"model": "qwen2.5:1.5b", "messages": messages, "stream": False, "options": {"temperature": 0}}
    request = Request("http://127.0.0.1:11434/api/chat", json.dumps(payload).encode(), {"Content-Type": "application/json"})
    with urlopen(request, timeout=120) as response:
        answer = json.load(response)["message"]["content"]
    return answer


def main():
    parser = argparse.ArgumentParser(description="Ask about the NovaTech demo return policy.")
    parser.add_argument("question")
    question = parser.parse_args().question
    policy = Path(__file__).with_name("return-policy.md")
    answer = generate_answer(question, policy.read_text(encoding="utf-8"))
    print(f"{answer}\n\nSource supplied: {policy.name}")


if __name__ == "__main__":
    main()
