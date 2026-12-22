# ProductMind AI · Final roadmap review

The [original project brief](https://chatgpt.com/s/t_6b12883a82d081919f7e329238a9852e) lists ten deliverables in section 10. All ten have artifacts. The controlled epoch comparison is complete. The [five-way hallucination review](../training/evaluation/hallucinations/README.md) now covers both released models.

## Deliverables

| Item | Evidence | Verification |
|---|---|---|
| 1. Repository and README | [Setup and usage](../README.md) | Prepared the application from a clean export of the tracked files on an Apple Silicon Mac with cached base models. All 45 unit tests passed. |
| 2. Company dataset | [English JSONL and provenance](../data/splits/README.md) | 1,200 training, 150 validation and 150 test conversations. The seven category counts match section 6. The [overlap check](../training/evaluation/split-audit/README.md) found zero pairs at its 90% threshold, including follow-ups and masked identifiers. Shared themes can remain. |
| 3. Training notebooks and scripts | [Four notebooks](../notebooks/README.md) and [scripts](../training/) | All four default notebooks executed. Data preparation produced 1,526 training and 190 validation targets. A separate dashboard upload split the sample into 16/2/2 and trained two steps on each model. |
| 4. Two adapters | [Qwen Expanded v3](https://huggingface.co/anirudha533/ProductMind-NovaTech-Qwen2.5-1.5B-MLX-LoRA) and [SmolLM2 Clean v2](https://huggingface.co/anirudha533/ProductMind-NovaTech-SmolLM2-1.7B-MLX-LoRA) | Downloaded the pinned weights and configurations and matched all four SHA-256 values against the [manifest](../final_release.json). Both returned the correct recycling location through Docker. The release replay reproduced all 96 saved replies. Both sample adapters were activated, queried and switched back in the isolated checkout. |
| 5. Knowledge base | [Company files](../knowledge/) and [upload test](../check_upload.py) | Tested Markdown, TXT, PDF, CSV and JSON uploads with ChromaDB and checked the cited section, paragraph, page, row or JSON location. |
| 6. Agent tools | [Tool implementation](../agent_tools.py) and [Docker checks](../check_docker.py) | Checked product lookup, comparison, inventory, tracking, warranty and ticket creation. Duplicate tickets were tested in isolated storage. Demo data and local tools are permitted by the brief. |
| 7. Dashboard | [Playground](../dashboard.html) and [router](../routing.py) | Checked original and tuned versions, manual and automatic choices, side-by-side output, retrieval and tool switches, custom prompts, history and training settings. Simulated failures and memory pressure exercised fallback. |
| 8. Benchmark report | [Five-way results](../training/evaluation/step11/README.md) and [graphs](../training/evaluation/step11/ProductMind-evaluation.pdf) | Recomputed ten score rows from 1,700 saved replies. See the measurement limits below. |
| 9. Architecture | [System guide](README.md) and [diagram](architecture.png) | The guide covers training, document preparation, adapter selection and request handling. |
| 10. App and demo | [Docker setup](../DOCKER.md), [video](../demo/ProductMind-AI.mp4), [captions](../demo/ProductMind-AI.srt) and [transcript](../demo/Transcript.md) | Restarted the missing Mac worker and verified the Docker health endpoint and browser flow. The 1080p video decoded successfully. |

## Original customer scenarios

All six example scenarios in section 2 were exercised through the Docker chat interface, with follow-ups where details were missing.

| Customer need | Observed behavior |
|---|---|
| Programming laptop | Recommended NovaBook Pro and explained the catalogue rationale. |
| Overheating phone | Returned the phone troubleshooting guidance. |
| Smartwatch return | Asked for the model, retained 20 days and clarified the delivery date. Rejected a NovaWatch Fit return after the 14-day window. |
| Compare laptops | Displayed RAM, screen size and storage for Air and Pro. |
| Order tracking | Requested an order ID and reported NT-2102 as shipped. |
| Screen damage | Requested the model and checked the cause. A dropped Air was excluded under the cited warranty. |

## Evidence and limits

- **Week 2 training experiments.** The implementation trains low-rank adapters on 4-bit MLX bases. Learning rates and batch sizes have [recorded trials](../training/evaluation/clean-v2/selection.json). The [controlled one- versus two-epoch study](../training/evaluation/epochs/README.md) found lower validation loss after two passes for both models. The brief names LoRA and QLoRA. This implementation uses quantized LoRA throughout. A separate full-precision LoRA comparison is undocumented, and the brief does not explicitly require that comparison.
- **Week 5 and section 9 evaluation.** Correctness includes a judgment of whether each reply addressed the request. Retrieval counts target product codes in retrieved passages. Tool success on the five-way set covers product search only. The report includes latency, peak process memory, MLX allocation and loss curves. On Apple Silicon the two memory measures overlap. [Earlier selection tests](../training/evaluation/step8/README.md) counted unsupported replies. The five-way report screens some numbers and product codes only. The [Step 16 review](../training/evaluation/hallucinations/README.md) assesses unsupported claims separately from other errors across all 1,700 replies. One AI reviewer supplied the labels. Independent review and fresh customer questions would strengthen the evidence.
- **Interpreting results.** Both full chatbots scored 165/170 on a repeated accessory test. The [five shared misses](../training/evaluation/step11/README.md#five-misses-shared-by-both-chatbots) include a lost quantity, two compatibility lookups, one escalation and a shipping quote. This result includes shared rules and tools. It cannot establish accuracy on new customers.
- **Deployment.** Docker serves the web application on the Mac and needs the Mac worker and Ollama running. A public hosted chatbot is outside the required Week 6 checklist. NovaTech-specific rules still need adaptation for other companies. Section 5 suggests a technology stack. This implementation uses HTML and JavaScript, Python and MLX.

## Repeat the checks

After [Mac setup](../README.md#quick-start-on-macos), install the [notebook dependencies](../notebooks/requirements.txt), Python Playwright, ReportLab and RapidFuzz 3.14.7, and have Chrome available. Use a separate checkout for dashboard training checks, which create sample adapters. The overlap script needs Git history. Start the [Docker launcher](../DOCKER.md) in a separate terminal before the Docker test.

```bash
python -m unittest discover
python notebooks/check.py
python training/audit_splits.py
python check_training.py
python check_dataset.py
python check_upload.py
python check_history.py
python check_routing.py
python check_memory.py
python check_dashboard.py
python check_chat.py
python check_docker.py
python training/verify_release.py
```
