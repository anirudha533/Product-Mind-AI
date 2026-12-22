# ProductMind AI learning notebooks

Start with the first notebook. Each opens on GitHub with saved output and can run independently. The default cells use the files in this repository without downloading models, contacting external services or changing the released adapters.

| Notebook | What you can verify |
|---|---|
| [01 · Prepare the dataset](01_dataset.ipynb) | Check 1,500 conversations, graph seven categories and rebuild the training examples. |
| [02 · Fine-tune both models](02_fine_tuning.ipynb) | Inspect the LoRA settings and optionally train new Qwen and SmolLM2 adapters. |
| [03 · Choose settings](03_validation.ipynb) | Compare validation loss and optionally run new trials on a completed full experiment. |
| [04 · Evaluate the chatbot](04_evaluation.ipynb) | Recalculate the ten published scores from recorded replies and examine the five shared misses. |

## Run locally

From the repository root with Python 3.13, use a virtual environment. These commands assume a macOS or Linux shell.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r notebooks/requirements.txt
python notebooks/check.py
python -m jupyterlab notebooks
```

If the project environment already exists, activate it and skip the first command. Choose its Python kernel and select **Run All Cells**. The checker runs each default notebook in a separate kernel and leaves the saved outputs unchanged.

## Optional training on Apple Silicon

Complete the [Mac quick start](../README.md#quick-start-on-macos) with the project’s .venv. The notebook helper uses that Python executable for MLX. Keep the repository and cached base models available throughout the run.

1. In notebook 02 replace the mode assignment with `mode = "smoke"` for a two-step check of both models. Use `mode = "full"` for a new 1,526-step pass per model. Each run gets its own directory under `notebooks/runs/`. Keep the experiment name printed at the start.
2. In notebook 03 set `full_run` to that full experiment name. The helper compares a baseline and three continuations per model using the validation split. See `winners.json` and each model's `selected/` directory inside the experiment. Completed trials can be reused.
3. Notebook 04 always scores the published Step 11 replies. New experiments do not automatically replace the release, run Qwen’s later expansion or generate new benchmark replies. [Step 11](../training/evaluation/step11/README.md) explains the separate live evaluation workflow.

Full training and tuning can take hours. A short run verifies the software path only. Training logs, model files and private experiment data stay out of Git.
