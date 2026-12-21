# Step 6 • Continued training and new product test

The original 1,200 training conversations are preserved in data/expanded-v3/train.jsonl alongside 40 new synthetic English six-turn dialogues. The additions use four repeated scenario structures across different catalogue records, so some wording repeats. The total including the original 150 validation and 150 test conversations is 1,540. The separate evaluation below is excluded from that total.

Both runs continued the selected Clean v2 MLX LoRA adapters. Each used all 240 new assistant targets and 48 sampled old targets, one pass at batch size two, 144 steps, learning rate 0.00002, rank eight and four layers. Final candidates are in training/adapters/expanded-v3/{qwen,smol}. Training logs show validation loss rising on an eight-batch sample (Qwen 0.037 to 0.066, SmolLM2 0.101 to 0.232). The new adapters remain inactive. The small net gains do not establish general improvement.

## Results on 40 held-out questions per run

| Adapter | Correct | Unsupported assertions | Mean generation time |
|---|---:|---:|---:|
| Qwen Clean v2 |27|2|0.704 s|
| Qwen expanded |28|2|0.716 s|
| SmolLM2 Clean v2 |19|12|0.919 s|
| SmolLM2 expanded |20|6|0.994 s|

Qwen gained four replies and lost three. SmolLM2 gained five and lost four. Qwen solved three of six calculations after training compared with one before. SmolLM2 solved one compared with two before. Both got the 16-month deadline questions wrong in at least one instance. SmolLM2 still invented an appointment time.

## Method and limitations

The test contains eight five-turn conversations about invented products, created separately from the training pipeline. The product codes were absent from project splits and prepared data. Normalized questions were checked against 1,927 prior unique questions and one another using difflib with a 0.79 cutoff. This checks wording and project-level exposure only. Pretraining data is unknown. The question file and data hashes were frozen before inference. The benchmark used the final checkpoints, without tuning on these test results.

Each run supplied the same short product sheet and customer questions, with its own earlier model replies. Expected answers stayed outside prompts. The app router, search, calculator, tools and answer checks were disabled. These are raw adapter scores and should not be compared directly with previous full chatbot tests. Timings are warmed generation only, one run each.

The assistant reviewed replies against the supplied facts. Equivalent answers and unambiguous product selections count. Missing totals, unsupported denials of documented facts, incomplete answers and unrelated replies fail. Unsupported assertions are a narrower subset including invented numbers, unsupported coverage, false deadlines or instructions. Overcautious refusals are errors but excluded from that count. See answers.csv for the individual calls and review.json for decisions. The sample is small and was not independently graded.

The original adapters and dashboard selection remain unchanged. No release was published.
