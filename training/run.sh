#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
model=${1:?Use qwen or smol}
case "$model" in qwen|smol) ;; *) exit 2 ;; esac
steps=${2:-1526}
base="$HOME/.cache/novatech-mlx/$model"
run="training/adapters/$model-$(date +%Y%m%d-%H%M%S)"
mkdir -p "$run"
# Force single-device execution on Macs with Conda MPICH installed.
MLX_MPI_LIBNAME=/dev/null PYTHONUNBUFFERED=1 .venv/bin/python -m mlx_lm lora --model "$base" --train \
  --data training/prepared --mask-prompt --fine-tune-type lora --num-layers 4 \
  --batch-size 1 --iters "$steps" --learning-rate 0.0001 --max-seq-length 2048 \
  --grad-checkpoint --steps-per-report 10 --steps-per-eval 100 --val-batches 16 \
  --save-every 100 --seed 42 --adapter-path "$run" 2>&1 | tee "$run/train.log"
