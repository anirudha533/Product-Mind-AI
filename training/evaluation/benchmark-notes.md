# NovaTech optimized model benchmark (original questions)

Both optimized adapters answer the same 190 assistant turns in 150 synthetic English test conversations. Each turn gets the recorded prior messages, including reference material or tool outputs where present. Errors do not carry into the next turn. This measures the models directly, without browser, retrieval, live tools or routing. The 1,526 training and 190 validation replies are separate. This is a narrow test of repeated support tasks, not an estimate of performance on all customers.

Each model ran separately on the same Mac, after a two-token warm-up. Time covers generation of up to 128 tokens with default greedy decoding, excluding model loading and chat-template formatting. Peak MLX allocation and peak process resident memory (macOS resource usage) are independent readings in GiB. They may overlap. Neither is total system memory.

## Review method

Rows in review.json refer to one-based reply numbers in each optimized JSONL file. Exact matching ignores whitespace and case and compares tool calls as parsed JSON. Review of all other replies uses the expected response and question. Equivalent wording earns credit when it answers the request. Missing requested information is incomplete. Invented or contradictory factual details are marked invented. Incorrect calculated amounts are marked arithmetic. Other errors are recorded separately. The broader unsupported-claim measure includes invented facts and incorrect calculations. One reply counts once. The test assumes matching reference answers are correct.

## Reproduction

For the original run use the [initial dataset and benchmark code](https://github.com/anirudha533/Product-Mind-AI/tree/cafced5179401bbbc537f0f666b6176b2f2d75b7). For the revised questions, run `.venv/bin/python training/benchmark.py qwen` and `.venv/bin/python training/benchmark.py smol` in the current checkout. The revised run writes raw predictions under `split-audit/` to keep the earlier results intact. Review the new responses and update the review indices and file hashes before scoring. The hashes prevent applying old judgments to a new run.

See the [paired wording comparison](split-audit/README.md). The comparison script requires both sets of local prediction logs. They are excluded from Git.
