# NovaTech English support dataset

| Split | Conversations |
|---|---:|
| Training | 1,200 |
| Validation | 150 |
| Test | 150 |

The training file includes the 90 original pilot records with their messages and tools preserved. The other 1,410 are synthetic English support scenarios. Their provenance entries identify a ticket by ID and subject in Suraj's [Customer Support Ticket Dataset](https://www.kaggle.com/datasets/suraj520/customer-support-ticket-dataset), listed by Kaggle as [CC0](https://creativecommons.org/publicdomain/zero/1.0/). Only ticket topics were used. The dialogue wording, product details and assistant answers were created for NovaTech. Source CSV SHA-256 is b06a9cde84da65db388bd964d75f88ee1eed96607cf75d0c35f09c3f11bf8bea.

Each line in provenance.jsonl maps a split and 1-based line number to its primary category, source and group. Pilot rows refer to the original batch and line; Batch 8 has its own source mapping. The accessory service catalogue contains 80 fictional accessories in 20 families. The AX service terms define their demo warranty and troubleshooting rules. New document-based conversations include reference text in the system message. Tool conversations contain the function call and its recorded response.

The seven category totals are 300 product questions, 300 troubleshooting cases, 200 customer conversations, 200 recommendations, 200 tool cases, 100 policy cases and 200 unknown-information cases. Opening questions were deduplicated after normalization. Each new accessory family belongs to just one split (16 training, two validation, two test). All 200 tool outputs were replayed against the local tools. Closely related pilot cases are kept together in training. Generated examples reuse task patterns across families; these splits test applying supplied facts to unseen products. They are not an independent benchmark of performance on naturally written customer conversations.

## Revised English questions

The [initial split](https://github.com/anirudha533/Product-Mind-AI/tree/cafced5179401bbbc537f0f666b6176b2f2d75b7/data/splits) reused product-substitution templates. This revision preserves all 90 pilot records, all split memberships, references, tool interactions and target replies. It varies customer phrasing in 989 training conversations and all 150 validation and 150 test conversations. Counts and source mappings above still apply. The prepared MLX examples can be rebuilt with `python training/prepare.py`.

To check a full Git checkout, install `rapidfuzz==3.14.7` and run `python training/audit_splits.py`. The audit compares every customer message both within and across files. It checks normalized text with a 90% normalized Indel similarity cutoff and repeats with known product names, IDs and numbers replaced. A bare identifier is checked literally and skipped when masking leaves only the placeholder. This avoids treating unrelated order numbers as the same question. The [audit](../../training/evaluation/split-audit/audit.json) counts pairs, so one sentence can contribute many matches.

These are synthetic variants of the same tasks. Low wording overlap does not establish independence of intent or guarantee generalization. The published adapters were trained on the original train split. The revised test is a paired wording challenge, not a new blind test. Do not tune against it.
