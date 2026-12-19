# Question overlap and paired retest

The old dataset repeated English question frames across product families. The [split audit](audit.json) checks all 1,706 user turns in 1,500 conversations. One question can match many others. Each pair is counted once per check.

| Opening questions compared | Original pairs at ≥90% similarity | Revised pairs |
|---|---:|---:|
| Within training | 6,035 | 0 |
| Within validation | 204 | 0 |
| Within testing | 164 | 0 |
| Training vs validation | 1,652 | 0 |
| Training vs testing | 1,317 | 0 |
| Validation vs testing | 171 | 0 |

Originally 104 of 150 test openings matched at least one training opening, and 102 of 150 validation openings matched training. There were no exact duplicate openings. This check compares normalized character sequences without a shared-prefix filter. It covers more pairs than the earlier preview in the roadmap audit. A separate pass masks identifiers and numbers. Both passes also checked all follow-ups. See [method and exclusions](../../../data/splits/README.md).

We changed only customer wording, preserving the original split assignments, pilot records, product references, tool records, question order and expected answers. Training, validation and test files contain 1,200, 150 and 150 conversations. The prepared training and validation sets have 1,526 and 190 target replies. The original files remain in [Git history](https://github.com/anirudha533/Product-Mind-AI/tree/cafced5179401bbbc537f0f666b6176b2f2d75b7/data/splits).

## Interpreting the paired test

The models were **not retrained**. Both use the same published adapter weights as before. The test changes how people ask existing questions. It supplies reference material, previous ground-truth messages and recorded tool results as before, without live retrieval. The revisions include different ways of asking for the same information. They do not isolate the effect of removing duplicates from training. This is a robustness check on synthetic product tasks, not an independent blind benchmark or a measure of deployed chat quality.

Exact scoring normalizes case and spaces or compares parsed tool calls. For other replies, a manual review by the assistant credits a response that answers the customer's request with supported facts even if the wording differs. Missing requested fields, contradictory statements and invented instructions receive no credit. The review is a judgment call without a second independent grader. A reply to a follow-up can earn credit even if the model previously asked the wrong clarification because the test supplies the recorded conversation history.

Run `python training/compare_wording.py` with the local prediction logs to check the 190 paired turns, hashes and review indices. The earlier review is in the parent directory. The revised [review](review.json) lists one-based additional credits. [Scores](scores.json) give the totals.

| Adapter | Original exact | Revised exact | Original reviewed | Revised reviewed |
|---|---:|---:|---:|---:|
| Qwen2.5 | 178/190 | 94/190 | 182/190 (95.8%) | 139/190 (73.2%) |
| SmolLM2 | 151/190 | 72/190 | 162/190 (85.3%) | 114/190 (60.0%) |

The lower reviewed scores show sensitivity to phrasing even when equivalent answers receive credit. For example, a Qwen response incorrectly accepted a first-month liquid spill as a warranty claim. SmolLM2 sometimes returned a bundled item when asked for a part code. Future training should include more ways of asking about policy exclusions and selecting the correct product field. Keep future blind evaluation cases separate from these examples.
