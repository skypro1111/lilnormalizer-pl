#!/usr/bin/env bash
# Reproducible Polish (`pl`) training launcher for lilnormalizer-pl (v1 -> v2 -> v3).
# Usage:
#   GPU=0 bash scripts/train_gpu.sh v1
#   GPU=0 INIT_WEIGHTS=runs/normalizer_pl/v1/best.pt STEPS=20000 LR=1.5e-4 bash scripts/train_gpu.sh v2
set -euo pipefail

NAME="${1:-v1}"
GPU="${GPU:-0}"
OUT="runs/normalizer_pl/${NAME}"
TRAIN_FILE="${TRAIN_FILE:-data/normalizer_pl/train.jsonl}"
VAL_FILE="${VAL_FILE:-data/normalizer_pl/val.jsonl}"
HELDOUT="${HELDOUT:-data/normalizer_pl/heldout_en_pl.json}"
DISAGREE="${DISAGREE:-data/normalizer_pl/disagree_pl.json}"
WORD_MORPH="${WORD_MORPH:-data/normalizer_pl/word_morph_pl.json}"

STEPS="${STEPS:-70000}"
BATCH="${BATCH:-96}"
LR="${LR:-5e-4}"
WARMUP="${WARMUP:-1500}"
TF_START="${TF_START:-0.30}"
TF_END_FRAC="${TF_END_FRAC:-0.50}"
BYTE_DROPOUT="${BYTE_DROPOUT:-0.20}"
WM_WEIGHT="${WM_WEIGHT:-0.15}"
EVAL_EVERY="${EVAL_EVERY:-5000}"
SAVE_EVERY="${SAVE_EVERY:-5000}"
EXTRA=()
if [[ -n "${INIT_WEIGHTS:-}" ]]; then
  EXTRA+=(--init-weights "${INIT_WEIGHTS}" --init-vocab "${INIT_VOCAB:-extend}")
fi

mkdir -p "${OUT}"
CUDA_VISIBLE_DEVICES="${GPU}" python3 -u scripts/train.py \
  --train-file "${TRAIN_FILE}" \
  --val-file "${VAL_FILE}" \
  --vocab-file "${TRAIN_FILE}" \
  --heldout "${HELDOUT}" \
  --out "${OUT}" \
  --device cuda --bf16 --prefetch 6 \
  --enc-layers 6 --dec-layers 6 \
  --batch-size "${BATCH}" --steps "${STEPS}" --lr "${LR}" --warmup "${WARMUP}" \
  --tf-start "${TF_START}" --tf-end-frac "${TF_END_FRAC}" --byte-dropout "${BYTE_DROPOUT}" \
  --augment --disagree-file "${DISAGREE}" --aug-p-noun 0.25 \
  --word-morph-weight "${WM_WEIGHT}" --word-morph-file "${WORD_MORPH}" \
  --eval-every "${EVAL_EVERY}" --save-every "${SAVE_EVERY}" \
  "${EXTRA[@]}" 2>&1 | tee "${OUT}/stdout.log"
