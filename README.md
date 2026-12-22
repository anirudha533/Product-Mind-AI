# ProductMind AI

[![Offline tests](https://github.com/anirudha533/Product-Mind-AI/actions/workflows/checks.yml/badge.svg)](https://github.com/anirudha533/Product-Mind-AI/actions/workflows/checks.yml)
[![Qwen adapter](https://img.shields.io/badge/Hugging%20Face-Qwen2.5-ffcf54)](https://huggingface.co/anirudha533/ProductMind-NovaTech-Qwen2.5-1.5B-MLX-LoRA)
[![SmolLM2 adapter](https://img.shields.io/badge/Hugging%20Face-SmolLM2-ffcf54)](https://huggingface.co/anirudha533/ProductMind-NovaTech-SmolLM2-1.7B-MLX-LoRA)

A local customer support app for Apple Silicon Macs. Chat with **NovaTech**, a fictional electronics company, or open the playground to compare two fine-tuned language models on the same question.

[Watch or download the demo · 2 min 37 sec](https://raw.githubusercontent.com/anirudha533/Product-Mind-AI/main/demo/ProductMind-AI.mp4) · [Video on GitHub](demo/ProductMind-AI.mp4) · [English subtitles](demo/ProductMind-AI.srt) · [Transcript and chapters](demo/Transcript.md)

The narrated demo follows a customer through a stock check, compares both models and shows how an uploaded guide becomes a cited answer. The final section covers the five-way benchmark and a shared mistake.

**Try this conversation** — ask “Search for NovaBook Air”, then “Is it in stock?” The chat remembers the product and checks the demo inventory. Ask “What about the Pro?” to switch products. A new chat or page refresh clears the context.

[Roadmap review and remaining experiments](docs/roadmap-review.md) · [Docker deployment](DOCKER.md) · [Final evaluation](training/evaluation/step11/README.md)

## Screenshots

### NovaTech customer chat

Choose a shortcut to fill in a question, edit it if needed, then send it. The eight shortcuts cover product searches, orders, troubleshooting and more.

[![NovaTech support home with eight quick actions and a message box](docs/screenshots/novatech.png)](docs/screenshots/novatech.png)

### ProductMind AI dashboard

Select **Compare both models**, choose **Stock** and click **Compare answers**. Qwen and SmolLM2 receive the same inventory result so you can compare how each model uses it.

[![ProductMind AI model playground showing configuration controls and side-by-side answers to a NovaBook Air stock question](docs/screenshots/playground.png)](docs/screenshots/playground.png)

## Explore the training notebooks

[Start with the notebook guide](notebooks/README.md) or open the saved examples on GitHub.

[01 · Dataset preparation](notebooks/01_dataset.ipynb) → [02 · Fine-tuning](notebooks/02_fine_tuning.ipynb) → [03 · Validation](notebooks/03_validation.ipynb) → [04 · Evaluation](notebooks/04_evaluation.ipynb)

## System architecture

[![ProductMind AI architecture showing direct tools and document-assisted answers](docs/architecture.png)](docs/architecture.png)

[Read the system guide](docs/README.md) for a customer walkthrough, training and deployment flows, API examples and troubleshooting.

- **Chat** can search products, compare specifications, check inventory, look up warranties, track orders and create local support tickets. Try “Where is my order NT-2102?”.
- **Document search** retrieves a passage from Markdown, TXT, PDF, CSV or JSON sources. Try “Where is the NovaTech recycling desk located?” and inspect the source.
- **Playground** supports automatic routing, manual selection, side-by-side generation, original or tuned weights, temperature and token limits. Turn tools and retrieval on or off to see their effect. A shared tool call runs once per comparison.
- **Training** uses MLX LoRA. The dashboard can launch a separate local training job. It saves a new adapter without replacing the active models.

## Quick start on macOS

Use an Apple Silicon Mac with Python 3.13, Git and [Ollama](https://ollama.com/). Start Ollama, then run these commands. The first run downloads both 4-bit base models and the selected adapters from [pinned Hugging Face revisions](final_release.json). Setup checks SHA-256 digests, keeps Clean v2 Qwen for rollback and preserves existing adapter selections.

```bash
git clone https://github.com/anirudha533/Product-Mind-AI.git
cd Product-Mind-AI
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
ollama pull all-minilm
ollama pull qwen2.5:1.5b
python setup_demo.py
python training/prepare.py
python chat.py
```

Open [customer chat](http://127.0.0.1:8765/) or the [model playground](http://127.0.0.1:8765/dashboard). Keep the terminal running. Press Ctrl+C to stop.

The setup script creates demo orders and checks the downloaded adapter hashes. Base models live in `~/.cache/novatech-mlx`. Ollama supplies embeddings and the fallback chat model. The main tuned models use MLX.

### Docker Desktop alternative

After the setup steps above, replace `python chat.py` with `./docker-mac.sh`. Open [Docker chat](http://127.0.0.1:8780/) or [Docker playground](http://127.0.0.1:8780/dashboard). The web app runs in Linux while a local Mac worker handles MLX, training and retrieval. See [Docker setup](DOCKER.md) for ports, storage and shutdown.

## Final release and evaluation

[Final five-way evaluation](training/evaluation/step11/README.md) · [PDF charts](training/evaluation/step11/ProductMind-evaluation.pdf) · [Scores](training/evaluation/step11/scores.csv)

Both full chatbots scored 165/170 (97.1%) on the repeated English accessory benchmark. Qwen averaged 1.05 seconds per reply and SmolLM2 averaged 1.55 seconds. The report covers all 1,700 replies including baselines and five shared misses. These results measure the combined application on familiar questions.

### Hallucination review

[Five-way review](training/evaluation/hallucinations/README.md) · [Rates](training/evaluation/hallucinations/rates.png) · [Other errors](training/evaluation/hallucinations/outcomes.png)

A single AI review of the saved replies found unsupported claims in 9/170 tuned Qwen answers with document search and 30/170 for SmolLM2. Both full chatbots had zero observed flags and five missed requests each. This repeated accessory test cannot establish zero risk on new questions.

### Training length experiment

[One versus two epochs](training/evaluation/epochs/README.md) · [Graph](training/evaluation/epochs/validation.png) · [Training script](training/epoch_study.py)

A second pass over the same training data reduced validation loss by 30.2% for Qwen and 10.3% for SmolLM2. These experimental adapters are separate from the chatbot releases above.

### Earlier model selection

| Selected model | Correct replies | Unsupported replies | Mean time |
|---|---:|---:|---:|
| [Qwen2.5 1.5B · Expanded v3](https://huggingface.co/anirudha533/ProductMind-NovaTech-Qwen2.5-1.5B-MLX-LoRA/tree/039d4d261d70efa83a644e398aad5c113f7676ba) | 46/48 (95.8%) | 0 | 0.515 s |
| [SmolLM2 1.7B · Clean v2](https://huggingface.co/anirudha533/ProductMind-NovaTech-SmolLM2-1.7B-MLX-LoRA/tree/67dbb0a4b4dc0187e0110f23e7485bb502884338) | 46/48 (95.8%) | 1 | 0.699 s |

The selection benchmark measured the full app across eight English conversations, including shared answer checks, retrieval, memory and six tools. Both selections passed 10 calculation checks and nine required tool calls. We used 36 questions to improve the app and added 12 during selection. This small sample does not establish general customer accuracy. Times exclude startup.

See [selection methodology and results](training/evaluation/step8/README.md), [individual replies](training/evaluation/step8/answers.csv) and [release replay](training/evaluation/step9/README.md). Run `python training/verify_release.py` with both release adapters active to reproduce the replay. The expanded Qwen training used 240 turns from [40 additional conversations](data/expanded-v3/added.jsonl) and 48 replay examples.

### Earlier evaluation

The dashboard compares both generations on the same 190 replies from 150 cleaned test conversations. Reviewed scores include equivalent wording. The test supplies recorded history and does not measure live chat accuracy.

| Model | Earlier adapter | Clean v2 | Exact v2 |
|---|---:|---:|---:|
| Qwen2.5 | 139/190 | 171/190 (90.00%) | 154 |
| SmolLM2 | 114/190 | 145/190 (76.32%) | 127 |

See the [category scores](training/evaluation/clean-v2/scores.json) and [validation results](training/evaluation/clean-v2/selection.json). The Docker image serves the updated dashboard and connects to these models through the Mac worker.

### Historical results

These historical scores use the original test wording. See the [revised question audit and comparison](training/evaluation/split-audit/README.md) for the follow-up evaluation.

Both optimized adapters answered 190 turns across 150 synthetic English test conversations. Each turn used recorded history. The timing excludes model loading, retrieval and browser overhead.

| Model | Correct after review | Exact matches | Unsupported claims including wrong totals | Mean generation | Peak MLX |
|---|---:|---:|---:|---:|---:|
| Qwen2.5 1.5B | 182/190 (95.8%) | 178 | 4 | 0.961 s | 1.564 GiB |
| SmolLM2 1.7B | 162/190 (85.3%) | 151 | 20 | 1.565 s | 1.909 GiB |

Qwen scored higher and ran faster on this test. The examples share patterns across products, so these scores do not predict performance on live customer requests. See the [method](training/evaluation/benchmark-notes.md), [results](training/evaluation/benchmark.json) and [dataset provenance](data/splits/README.md).

## Tests

Run the offline checks with standard Python, even without a Mac or model downloads.

```bash
python setup_demo.py --orders-only
python -m unittest discover -v
```

After setup, run the application and browser checks from the project root with Ollama running and Google Chrome installed.

```bash
python check_week4.py
python -m pip install playwright
python check_chat.py
python check_memory.py
python check_dashboard.py
python check_training.py
```

The training check simulates process launch. To test the Docker instance, run `python check_docker.py` while the launcher is active.

## Project guide

| Location | Purpose |
|---|---|
| [chat.py](chat.py) and [dashboard.html](dashboard.html) | Local HTTP server and model controls |
| [conversation.py](conversation.py) and [agent_tools.py](agent_tools.py) | Context and tool decisions |
| [ask_novatech.py](ask_novatech.py) and [playground.py](playground.py) | Retrieval, generation and comparison |
| [knowledge/](knowledge/) | Fictional company manuals and service terms |
| [data/splits/](data/splits/) | 1,200 training, 150 validation and 150 test conversations |
| [training/](training/) | Preparation, LoRA runs, evaluation and release scripts |

## Limitations

This is a local demo with fictional records and no customer authentication. Keep the server private. Tickets are stored locally and never sent to a help desk. Check model answers against the visible reference before acting. Training and benchmarking can use substantial memory. Experimental scripts such as `training/tune.py` and `training/evaluate_full.py` refer to historical local checkpoints and require path changes for new runs.

### Upload knowledge documents

Open the dashboard, choose **Add a knowledge document**, then **Upload and index**. Select a trusted Markdown (.md), text-based PDF, UTF-8 TXT, CSV with column headers, or JSON file. Uploads are limited to 2 MiB and 250 passages per file. Duplicate filenames are rejected. Scanned images need text extraction first.

Search is enabled after upload. Ask a question and check the shared reference against the filename and section, page, row, paragraph or JSON path. Disable tools to test document search alone. The customer chat uses the same index. A model can still answer incorrectly. If it reports a missing match, chat may show the closest excerpt instead.

Files stay under `knowledge/uploads/` on the Mac, including in Docker mode. They are shared with every local app user and excluded from Git and the Docker build. Remove an uploaded file there to retire it on the next search. No model retraining is needed.

Run `python check_upload.py` for the isolated browser test with Playwright, Chrome, ReportLab, Ollama and the installed models.

### Train with an uploaded dataset

Open **Training settings** and download the [English JSONL sample](training/sample-en.jsonl). Choose a UTF-8 .jsonl file, click **Upload and prepare**, then review the selected dataset, model, steps and batch size. Click **Start local training** and confirm to create a separate adapter. The active chatbot keeps using its existing weights.

Use one JSON object per line with a user question and an assistant answer. An optional system message may go first. For example,

```json
{"messages":[{"role":"user","content":"What comes with Alder Go?"},{"role":"assistant","content":"Alder Go includes a travel sleeve."}]}
```

Provide at least 10 distinct questions. The dashboard accepts up to 2 MiB per file and 1,800 bytes of message text per line. It checks structure and rejects duplicate questions after normalizing case and whitespace. Check facts and near-duplicates yourself. Each upload gets a reproducible split of roughly 80% training, 10% validation and 10% held out for later testing. Batch size 2 requires two validation examples. Review the suggested step count, especially for odd-sized batches or large datasets.

Prepared files live in `training/custom/` on the Mac. Dataset names and counts are visible to local dashboard users. Use approved data with personal information removed. The original NovaTech files and the RAG knowledge folder stay separate. Run `python check_dataset.py` with Playwright, Chrome and local MLX models to launch two real two-step training checks and save the test adapters.

### Activate a trained adapter

Open **Active models** on the dashboard. Use **Refresh adapters** after a training job finishes. Select the completed run under the matching model, click **Activate** and confirm. The Mac loads and verifies the adapter before saving the selection in `training/adapters/`. Chat and the fine-tuned playground use the selection on subsequent requests, including Docker requests. Both versions of the app share these settings. Original instruct mode bypasses the selection.

To restore this release, select **NovaTech · Expanded v3** for Qwen and **NovaTech · Clean v2** for SmolLM2 and activate each. The dashboard keeps release scores separate from older and custom runs. Short sample runs test the workflow and need separate evaluation before customer use.

### System prompts and playground history

In the dashboard, enter optional instructions under **Custom system prompt** and compare answers. For example, try “Answer in one short English sentence. Include the building and room number.” Both models receive the same instructions and available reference. **Use default** clears the custom prompt. Instructions apply only to playground runs. They do not retrain models or change customer chat.

**Playground history** keeps the latest 20 saved runs in browser local storage for that address. This includes the question, prompt, settings, model versions, answers, timings and shared source text. Uncheck **Save this run in this browser** for sensitive material. Anyone using the same browser profile can view saved runs. Local and Docker addresses have separate histories.

**Open** restores a snapshot without rerunning tools. Pressing **Compare answers** again performs a new request using current adapters and may execute a tool. Use **Delete** or **Clear history** to remove saved runs. Use the displayed tool result to check action status and identifiers.

Run `python check_history.py` for the browser test with real models, a temporary ticket database and an isolated browser profile.

### Automatic model routing

Customer chat runs tools and applicable fixed policy rules first. For generated answers, chat and the dashboard's **Automatic routing** mode share a rule-based policy. The dashboard displays the question category, Mac resource readings and attempts. Manual selections and side-by-side comparisons keep the requested models.

- Ordinary lookups start with SmolLM2. Technical support, policy questions, comparisons, prices and long or multi-part requests start with Qwen.
- The Mac checks its memory pressure level, the one-minute system load divided by logical CPU count and the dashboard training lock. Docker asks the Mac worker for these readings. A missing pressure reading is displayed as unknown.
- At a memory warning or a load of 1.5 or higher per core, only Qwen is attempted, based on earlier Mac measurements. This threshold is a heuristic. Critical pressure or active dashboard training skips model generation. Search and tools may still run.
- Empty replies and model errors trigger a retry with the other model when resources permit. Chat can then try Ollama. The playground stays within the two configured models. If no generator succeeds or memory is exhausted, the app shows available source material or asks the user to retry. Retries reuse tool results. Incorrect but nonempty answers do not automatically trigger a retry.

Run `python -m unittest test_routing` for offline checks and `python check_routing.py` with local models and Ollama for real replies under simulated resource and failure signals.
