# Does a second training pass help?

**Both models did better after two epochs on this validation set.** An epoch is one pass over all 1,526 training targets. Each target is an assistant reply or tool call with its conversation history.

| Model | One epoch | Two epochs | Relative loss reduction |
|---|---:|---:|---:|
| Qwen2.5 1.5B | 0.10285 | 0.07184 | 30.2% |
| SmolLM2 1.7B | 0.11628 | 0.10429 | 10.3% |

![Validation loss by model and epoch](validation.png)

Lower validation loss means the model assigned more probability to the expected answer tokens. The relative reduction is the difference divided by the one-epoch loss, using [unrounded results](results.json). These percentages measure changes in loss. They do not measure the percentage of customer questions answered correctly.

## Experimental controls

- Started from each original 4-bit instruction model using the [Clean v2 training recipe](../../run.sh). Both runs used MLX 0.32.5 and mlx-lm 0.32.2 on Apple Silicon. Each ran continuously for 3,052 updates. Saving at steps 1,526 and 3,052 preserved optimizer state between passes.
- Held the learning rate at 0.0001 with Adam, batch size 1, seed 42, prompt masking, maximum length 2,048 and gradient checkpointing. LoRA used four layers, rank 8, scale 20 and zero dropout. Only total updates, checkpoint interval and output location differed from the old single-pass configuration.
- The [training script](../../epoch_study.py) checks source split hashes and records prepared data and checkpoint hashes. Each first checkpoint matched its original one-epoch baseline byte for byte. Both second checkpoints matched their final run weights.
- Used the [existing validation scorer](../../tune.py) for each checkpoint. It computes token-weighted cross-entropy on the assistant portion of all 190 validation targets from 150 conversations. The in-training sample of 16 batches is excluded from this table. No test examples were used for selection.
- Compare each model with itself because their tokenizers differ. This is one seed and two lengths. It cannot establish an optimum beyond these lengths or show how the full application would perform.

## Release decision

Keep both two-epoch candidates for a future comparison with the deployed adapters. The released Qwen Expanded v3 and SmolLM2 Clean v2 had additional training stages. Neither was replaced. The [five-way chatbot benchmark](../step11/README.md) still describes those releases only.

## Reproduce

Complete [Mac setup](../../../README.md#quick-start-on-macos) and run from the repository root with the project environment active.

```bash
python training/epoch_study.py
python -m pip install matplotlib
python training/plot_epochs.py
```

The study stores checkpoints and logs under training/adapters/epoch-study, excluded from Git. Completed runs are reused and rescored. For a fresh training run, use a clean checkout or move that directory aside. Interrupted training restarts the affected model from its base. The plot can be rebuilt independently from results.json.
