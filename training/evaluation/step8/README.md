# Step 8 • ProductMind AI local selection

I selected Expanded v3 Qwen and Clean v2 SmolLM2. The [release manifest](../../../final_release.json) records the subsequently published revisions.

| Version | Correct / 48 | Unsupported replies | Mean seconds |
|---|---:|---:|---:|
| Clean v2 Qwen |45|2|0.490|
| Expanded v3 Qwen |46|0|0.515|
| Clean v2 SmolLM2 |46|1|0.699|
| Expanded v3 SmolLM2 |45|1|0.707|

The existing Step 7 leader, Expanded Qwen, improved from 23 to 36 correct on 36 paired questions. Its eight calculation checks improved from four to eight and eleven lookup checks from six to eleven. The other three models ran only after changes. This first set informed debugging. The after directory contains an intermediate run. The final directory includes a further 12 questions frozen before the four selection runs, bringing the total to 48 per adapter. Results include shared rules, retrieval, tools, and memory. Each run pinned one adapter and used isolated ticket storage. Mean time is a single warmed local run including tools, excluding browser and startup.

Judgments are based on final answers against targets and source documents. A reply must give all requested values and correctly handle missing quantities. Unsupported claims count separately from omissions. Both selected models answered 46/48 correctly, each one question ahead of the alternative in its family. The small sample and shared rules limit generalization. These are selection results, not an independent production estimate.

After selection I added multi-section laptop lookup, screen difference arithmetic, and explicit handling of missing display brightness and cable weight. I rechecked the final 12 questions with both selected versions. All 12 passed for each. This is a targeted regression check, kept separate from the table. The full suite passed 45 tests. The native dashboard returned USD 218 for two Reed Studio units plus one Quartz Go using each selected adapter.

See answers.csv for baseline and selection replies, summary.csv for breakdowns, verification.json for the follow-up runs, and live-check.json for the two-model dashboard response. The local dashboard adapter ID for Expanded Qwen is qwen-dashboard-85e29dbe145d. Clean v2 SmolLM2 uses default.
