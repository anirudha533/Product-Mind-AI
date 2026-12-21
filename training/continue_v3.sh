#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export MLX_MPI_LIBNAME=/dev/null PYTHONUNBUFFERED=1
for name in qwen smol; do
  folder="training/adapters/expanded-v3/$name"
  mkdir -p "$folder"
  test ! -f "$folder/adapters.safetensors"
  .venv/bin/python -m mlx_lm lora --model "$HOME/.cache/novatech-mlx/$name" --train --data training/prepared-v3 --mask-prompt --num-layers 4 --batch-size 2 --iters 144 --learning-rate 0.00002 --max-seq-length 2048 --grad-checkpoint --save-every 72 --val-batches 8 --steps-per-eval 72 --steps-per-report 12 --seed 42 --resume-adapter-file "training/adapters/clean-v2/$name/selected/adapters.safetensors" --adapter-path "$folder" > "$folder/train.log" 2>&1
  echo "$name finished"
done
