# ProductMind AI • Step 7 full chat comparison

Eight English conversations of six turns each ran through the same chat_turn function used by the customer chat API. We pinned each adapter in its own local process and verified its weights against the Step 6 run. The existing baseline is Clean v2, irrespective of the dashboard selection. Automatic model switching, browser rendering and Docker latency were outside this comparison. Each conversation started with empty state and isolated temporary ticket storage. The prompts and grading targets are in training/app_v3_cases.txt. Only customer text went to the app.

| Adapter | Correct / 48 | Unsupported replies | Mean seconds | Calculations / 7 | Explicit memory checks / 7 |
|---|---:|---:|---:|---:|---:|
| Qwen Clean v2 |38|2|0.485|5|7|
| Qwen expanded |40|1|0.496|5|7|
| SmolLM2 Clean v2 |38|4|0.731|5|7|
| SmolLM2 expanded |39|3|0.739|6|7|

All runs passed 14 required tool calls spanning all six tools. Each run used model generation for 31 turns and shared app logic for 17. Mean time for turns that used generation was 0.749, 0.766, 1.131 and 1.143 seconds respectively. Timings cover one warmed local run per version.

I reviewed final replies against expected answers, retrieved documents and tool results. A correct calculation needs a total, not only component prices. The cable question requires both the travel variant and length. Reporting a dock fault requires identifying which output failed. Wrong or invented facts are counted once per reply. Incomplete answers without false claims fail accuracy only.

New Qwen corrected turns 18, 33 and 36 but lost 38. New SmolLM2 corrected 48. All runs missed repeated quantities, battery and Wi-Fi instructions, the recycling location, the one-monitor checklist and a question about an on-site service promise. The gains are small, and these scenarios overlap familiar app tasks. No dashboard selections or releases changed.

See answers.csv for all final answers and available drafts, summary.csv for breakdowns and tools.csv for individual calls by type. Raw JSONL includes the actual tool outputs and memory states. Review IDs and file hashes are in review.json.
