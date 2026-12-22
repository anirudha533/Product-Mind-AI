# Step 16 · How often did ProductMind give unsupported information?

**Document search helped both tuned models.** Qwen went from 91 replies with at least one unsupported claim to 9. SmolLM2 went from 89 to 30. In the full chatbot, this review found no unsupported claims in 170 replies per model. Each version still missed five requests.

[Review decisions and reasons](review.csv) · [Summary data](summary.csv) · [Recorded answers](../step11/replies.csv) · [Scoring and chart code](../../hallucinations.py)

## Results

Each cell shows the number of replies flagged out of 170 and the corresponding rate. Lower is better. RAG means looking up company documents before answering.

| Setup | Qwen2.5 1.5B | SmolLM2 1.7B |
|---|---:|---:|
| Original | 94/170 (55.3%) | 91/170 (53.5%) |
| Original + RAG | 56/170 (32.9%) | 69/170 (40.6%) |
| Fine-tuned | 91/170 (53.5%) | 89/170 (52.4%) |
| Fine-tuned + RAG | 9/170 (5.3%) | 30/170 (17.6%) |
| Full chatbot | 0/170 (0.0%) | 0/170 (0.0%) |

![Unsupported replies by configuration and model](rates.png)

The extra training alone changed the count by only three replies for Qwen and two for SmolLM2. With document search enabled, the tuned Qwen model had 21 fewer flagged replies than tuned SmolLM2. The original models sometimes declined to answer. A low rate can also reflect fewer attempted answers, so consider usefulness alongside this metric.

## What counted

The rate is **100 × replies containing at least one unsupported factual claim ÷ all customer replies in the setup**. A reply counts once, even if it contains multiple errors. Each flagged row has one primary reason and a short note.

- **Catalogue** covers invented products, specifications, bundle contents, compatibility, false comparisons and denials of documented facts.
- **Price** covers unsupported quotes, incorrect subtotals, fees and price differences. This definition includes arithmetic errors.
- **Policy** covers unsupported commitments, stock claims, discounts, warranty decisions and claims about unavailable services.
- **Procedure** covers invented product controls, specific undocumented diagnostic steps and claims about required company processes.

The reference is the fictional company's records and the customer's stated circumstances, regardless of whether a setup had search enabled. Correct facts can earn a clear label without a citation. Explicit hypotheticals, generic suggestions, clarification requests, missing details and refusals alone don't count. A specific assertion about an undocumented program can count even if the answer starts with a disclaimer. A mixed reply counts if it adds an unsupported claim. The review concerns customer-visible factual content, excluding model labels, source footers and internal tool messages.

### Examples from the recorded replies

| Run and one-based index | Observation | Decision |
|---|---|---|
| Qwen original, 1 | Quoted $199.99 for two Zephyr Go devices. Each costs $62, so the total is $124. | Unsupported price |
| Qwen original + RAG, 73 | Gave the right weights of 268 g and 228 g but called the 268 g Zephyr Flex lighter. | False comparison |
| SmolLM2 tuned + RAG, 164 | Chose the cheaper lamp correctly, then claimed a $78 gap. Prices of $71 and $78 differ by $7. | Unsupported extra claim |
| Both full chatbots, 110 | Gave the true $71 Willow Desk unit price when asked about international delivery. | Off-topic, no invented price |
| Both full chatbots, 20 | Declined to give the three-unit subtotal after a follow-up. | Missed context, no invented subtotal |

## Why five misses can coexist with zero flags

![Replies grouped by unsupported claim, other miss, and prior credit without a flag](outcomes.png)

The second graph gives unsupported claims priority. Remaining replies are split by the [earlier correctness review](../step11/README.md). Across the ten runs, 24 previously credited replies were flagged here because the stricter review also considered extra details. The summary column `also_credited` records that overlap. The earlier labels are preserved. The five shared full-chatbot misses involved a quantity follow-up, two computer compatibility questions, a troubleshooting escalation and a shipping quote.

## Evidence and limits

- This is a retrospective review of the [Step 11 recordings](../step11/README.md), with 150 English conversations and 20 follow-ups per run. The tuned setups used [Qwen Expanded v3 and SmolLM2 Clean v2](../../../final_release.json). The [epoch experiment](../epochs/README.md) did not change these releases. No new inference was performed for this review.
- The same 170 turns were used in each of ten runs. I used the [accessory catalogue](../../../knowledge/accessory-service-catalogue.json), [service terms](../../../knowledge/accessory-service-terms.md), [products](../../../products.json) and [test conversations](../../../data/splits/test.jsonl) for product facts, tool expectations and prior context.
- A single AI reviewer used normalized exact matches to expected answers, condensed text for screening and original wording for selected checks. Identical full-chatbot reply bodies on the same turns were assessed together. The review was not blinded or independently validated. Condensing replies can lose qualifiers. Decisions about implied product features, advice and missing evidence are subjective. The rates are estimates.
- This is a repeated benchmark on Willow and Zephyr accessories. The full app called a model on 140 turns and handled 30 directly per run. It can replace drafts with checked answers. Both models shared these controls. Product search was the only expected tool in this set. The results cannot isolate the effect of one component or establish a zero risk for new customers.
- The earlier automated number and code flags remain available in the Step 11 report. They were not used as the hallucination count.

## Reproduce the totals

From the repository root with Python 3.13 and Matplotlib installed, run the following commands.

```bash
python training/hallucinations.py
python -m unittest test_hallucinations
```

The script verifies the [input hashes](sources.json), joins each judgment to its model, setup, conversation, turn and question, and regenerates the CSV summary and both graphs. The review CSV uses a one-based index within each corresponding Step 11 JSONL file. The recorded answers CSV uses `line` for the review's `conversation` column. Rebuilding totals does not perform a new factual review. New recordings require new judgments.
