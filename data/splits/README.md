# NovaTech English support dataset

| Split | Conversations |
|---|---:|
| Training | 1,200 |
| Validation | 150 |
| Test | 150 |

The training file includes the 90 original pilot records with their messages and tools preserved. The other 1,410 are synthetic English support scenarios. Their provenance entries identify a ticket by ID and subject in Suraj's [Customer Support Ticket Dataset](https://www.kaggle.com/datasets/suraj520/customer-support-ticket-dataset), listed by Kaggle as [CC0](https://creativecommons.org/publicdomain/zero/1.0/). Only ticket topics were used. The dialogue wording, product details and assistant answers were created for NovaTech. Source CSV SHA-256 is b06a9cde84da65db388bd964d75f88ee1eed96607cf75d0c35f09c3f11bf8bea.

Each line in provenance.jsonl maps a split and 1-based line number to its primary category, source and group. Pilot rows refer to the original batch and line; Batch 8 has its own source mapping. The accessory service catalogue contains 80 fictional accessories in 20 families. The AX service terms define their demo warranty and troubleshooting rules. New document-based conversations include reference text in the system message. Tool conversations contain the function call and its recorded response.

The seven category totals are 300 product questions, 300 troubleshooting cases, 200 customer conversations, 200 recommendations, 200 tool cases, 100 policy cases and 200 unknown-information cases. Opening questions were deduplicated after normalization. Each new accessory family belongs to just one split (16 training, two validation, two test). All 200 tool outputs were replayed against the local tools. Closely related pilot cases are kept together in training. Generated examples reuse task patterns across families; these splits test applying supplied facts to unseen products. They are not an independent benchmark of performance on naturally written customer conversations.
