# ProductMind AI · Final five-way evaluation

**Both chatbot versions answered 165 of 170 English questions correctly by our review (97.1%).** Qwen averaged 1.05 seconds per answer versus 1.55 for SmolLM2. Qwen is the better default on this Mac given the same reviewed score, faster replies and lower peak MLX allocation.

[Five-page PDF](ProductMind-evaluation.pdf) · [Scores](scores.csv) · [All 1,700 replies and references](replies.csv) · [Category breakdown](categories.png) · [Training curves](loss.png) · [Automated checks](checks.png)

![Reviewed accuracy across five setups](accuracy.png)

| Setup | Qwen correct | SmolLM2 correct | Qwen mean seconds | SmolLM2 mean seconds |
|---|---:|---:|---:|---:|
| Original | 20 (11.8%) | 8 (4.7%) | 1.50 | 1.76 |
| Original + RAG | 97 (57.1%) | 53 (31.2%) | 1.79 | 2.50 |
| Tuned | 30 (17.6%) | 28 (16.5%) | 0.49 | 0.58 |
| Tuned + RAG | 139 (81.8%) | 119 (70.0%) | 0.88 | 1.77 |
| Full chatbot | 165 (97.1%) | 165 (97.1%) | 1.05 | 1.55 |

[Step 16](../hallucinations/README.md) separately reviews unsupported claims across the same ten runs, including errors the number and code checks could miss.

## What made the difference

Document search gave the tuned models 109 more correct replies for Qwen and 91 more for SmolLM2. For example, Qwen priced two Zephyr Go devices at USD 199.99 in the original run. With search it found the correct USD 124 total. All four RAG-only runs retrieved the target product code on 148 of 150 applicable turns.

The app added another 26 correct replies for Qwen and 46 for SmolLM2 on balance. Both chatbots returned identical reply bodies after removing labels and source footers. Each called the model 140 times and handled 30 turns directly. Shared checks can replace generated text, so this tie measures the combined system. Both retrieved the target code on 138 of 140 applicable searches and executed all 20 expected catalogue lookups with the expected query and a result. Each logged 25 routed tool turns in total.

![Mean response time and peak MLX memory](resources.png)

Peak MLX allocation in the full app was 1.45 GiB for Qwen and 1.73 GiB for SmolLM2. Both had zero automated numeric or code flags in the full app, even though five answers missed the request. The [training curves](loss.png) also show why answer testing matters. Qwen's sampled validation loss rose from 0.037 to 0.066 while its training loss fell.

## Five misses shared by both chatbots

| Turn | What went wrong | Expected behavior |
|---|---|---|
| 20 | Lost the Willow Studio quote after “One per desk, three desks.” | Price three units at USD 258 before tax. |
| 34 and 70 | Could not verify the tested computers for Willow Flex and Zephyr Flex. | Identify both NovaBook Air and Pro for each. |
| 65 | Repeated alarm troubleshooting after both steps failed. | Identify AX30-1 as Zephyr Go and give support the alarm setting and test result. |
| 110 | Returned the Willow Desk unit price for an international delivery quote. | Explain that international delivery cost is unavailable. |

## How we tested

The [English test split](../../../data/splits/test.jsonl) has 150 conversations with 170 customer messages, including 20 follow-ups. Each of ten runs used the same messages in order, with fresh memory per conversation. The runner verified the test file and [release adapter checksums](../../../final_release.json). It passed customer questions to inference without supplying expected replies or recorded tool results.

- **Original** uses the base model. **Tuned** adds Qwen Expanded v3 or SmolLM2 Clean v2. Both keep their own generated history.
- **+ RAG** searches company documents with the customer messages so far and supplies the top passage at a score of at least 0.30. All four basic setups use the same 96-token reply cap.
- **Full chatbot** uses the application’s memory, question rewriting, tools, retrieval, calculations and answer checks. Each model was pinned, so automatic switching and fallback were excluded. The app allows 192 tokens. Tools can skip generation and shared rules can replace a model draft. The difference from tuned + RAG includes all these changes together.
- Each setup ran in a separate process on the Mac with temporary ticket storage. Warm times include search and tool work and exclude startup and browser time. MLX allocations and process RSS overlap. Neither represents total machine usage including Ollama.

## Reading the numbers

We counted each reply once. We credited normalized exact answers and reviewed equivalents, including appropriate clarification or acknowledgment of missing information. For example, USD 213 and $213.00 can both answer the same subtotal question. Wrong conclusions, missing requested details and invented claims can lose credit. Previous grading was reused for identical normalized replies to the same question. I screened changed replies using fact patterns and reviewed candidates. This involves judgment and can miss errors or valid paraphrases. There was no independent grader.

The [review record](review.json) lists accepted non-exact replies by one-based turn number and pins each output file by hash. In [scores.csv](scores.csv), correct includes accepted equivalents, exact counts normalized string matches and matches is a separate pattern check. Flags screen selected prices, weights, durations and product codes. They miss invented prose, may flag valid formatting and cannot establish a hallucination rate.

This is a repeat benchmark focused on Willow and Zephyr accessories. Earlier development used these questions. The 20 expected tool calls cover only product search. The [48-turn selection test](../step8/README.md) exercised all six tools on a different set. Neither score predicts performance on unseen customers.

## Reproduce

After [Mac setup](../../../README.md), use Python with Matplotlib to run `python training/plot_five_way.py` from the repository root. This verifies saved reply hashes and rebuilds the charts and CSVs. The saved [loss samples](losses.json) let the charts render without local training logs. The two final training runs used different data and lengths.

For fresh inference with the release models and Ollama ready, run `PRODUCTMIND_EVAL_DIR=training/evaluation/new-run python training/five_way.py` in the MLX environment. Choose an empty directory because interrupted runs resume from existing files. Review new outputs and create a matching review.json before scoring with the same directory setting. Changed timings also change file hashes.
