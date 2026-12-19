# ProductMind AI

[![Offline tests](https://github.com/anirudha533/Product-Mind-AI/actions/workflows/checks.yml/badge.svg)](https://github.com/anirudha533/Product-Mind-AI/actions/workflows/checks.yml)
[![Qwen adapter](https://img.shields.io/badge/Hugging%20Face-Qwen2.5-ffcf54)](https://huggingface.co/anirudha533/ProductMind-NovaTech-Qwen2.5-1.5B-MLX-LoRA)
[![SmolLM2 adapter](https://img.shields.io/badge/Hugging%20Face-SmolLM2-ffcf54)](https://huggingface.co/anirudha533/ProductMind-NovaTech-SmolLM2-1.7B-MLX-LoRA)

A local customer support app for Apple Silicon Macs. Chat with **NovaTech**, a fictional electronics company, or open the playground to compare two fine-tuned language models on the same question.

**Try this conversation** — ask “Search for NovaBook Air”, then “Is it in stock?” The chat remembers the product and checks the demo inventory. Ask “What about the Pro?” to switch products. A new chat or page refresh clears the context.

## What runs where

```mermaid
flowchart LR
  Chat[Customer chat] --> Context[Short-term context]
  Context --> Router[Rule-based routing]
  UI[Model playground] --> Router
  Router --> Tools[Six local tools]
  Router --> Search[ChromaDB + Ollama embeddings]
  Search --> Models[Qwen2.5 or SmolLM2 via MLX]
  Router --> Models
  Tools --> Data[Demo catalogue, policies and SQLite]
```

- **Chat** can search products, compare specifications, check inventory, look up warranties, track orders and create local support tickets. Try “Where is my order NT-2102?”.
- **Document search** retrieves a passage from Markdown, TXT, PDF, CSV or JSON sources. Try “Where is the NovaTech recycling desk located?” and inspect the source.
- **Playground** supports automatic routing, manual selection, side-by-side generation, original or tuned weights, temperature and token limits. Turn tools and retrieval on or off to see their effect. A shared tool call runs once per comparison.
- **Training** uses MLX LoRA. The dashboard can launch a separate local training job. It saves a new adapter without replacing the active models.

## Quick start on macOS

Use an Apple Silicon Mac with Python 3.13, Git and [Ollama](https://ollama.com/). Start Ollama, then run these commands. The first run downloads both 4-bit base models and two checksum-verified adapters from the [clean-v2 GitHub release](https://github.com/anirudha533/Product-Mind-AI/releases/tag/clean-v2).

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

## Evaluation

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
python -m unittest -v test_demo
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
