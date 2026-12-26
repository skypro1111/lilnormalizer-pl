# lilnormalizer-pl

🌐 **English** · [Polski](README.pl.md)

**Pure-neural Polish TTS text normalizer** (`13.13M` parameters, `v3`) with **zero regex/rule preprocessing**, **zero `<unk>` tokens**, and **0.00% clean false-positive rate on `test` (`0/2,893`)**. Converts raw Polish text (numbers with case/gender/virile/collective inflection, dates, schedules, legal/business abbreviations, units, algebra, addresses, URLs, phones, emojis, English/IT loanwords) into natural spoken Polish ready for TTS.

- **Live Multi-Language Browser Demo (100% WASM):** [huggingface.co/spaces/skypro1111/lilnormalizer?lang=pl](https://huggingface.co/spaces/skypro1111/lilnormalizer?lang=pl)
- **Model Weights (PyTorch + KV-Cached ONNX):** [huggingface.co/skypro1111/lilnormalizer-pl](https://huggingface.co/skypro1111/lilnormalizer-pl) (`Apache-2.0`)
- **Dataset & Benchmarks:** [huggingface.co/datasets/skypro1111/lilnormalizer-pl-dataset](https://huggingface.co/datasets/skypro1111/lilnormalizer-pl-dataset) (`CC-BY-4.0`)
- **Code License:** `MIT`

---

## Highlights

| Benchmark | `lilnormalizer-pl v3` (`13.13M`) |
|---|---:|
| Frozen `test` (`n=11,714`) Sentence EM / Non-Heldout EN | **90.66%** / **93.03%** |
| Frozen `test` Clean Negative FPR / Span Boundary F1 | **0.00%** (`0/2,893`) / **98.72%** |
| Frozen `val` (`n=11,759`) Sentence EM / Non-Heldout EN | **89.82%** / **92.81%** |
| `gold_eval_pl` (`n=400`, zero-overlap gold) EM / CER / WER | **92.50%** / **0.349%** / **0.838%** |
| `gold_bakeoff` (`35` hard Polish grammar probes) | **100.00%** (`35/35`) |
| `benchmark_pl_v1` (`240` rows) Strict EM / Audited Polish Accuracy | **77.08%** (`185/240`) / **~98.3%** (`236/240`) |
| PyTorch ↔ ONNX FP32 (`54.74 MB`) Exact String Parity | **240 / 240** (`100%`) + **30 / 30** probes |

---

## Installation & Quickstart

### Pure-ONNX CPU Inference (Zero PyTorch Dependency)

```bash
pip install "git+https://github.com/skypro1111/lilnormalizer-pl.git#egg=lilnormalizer-pl[onnx]"
```

```python
from lilnormalizer import OnnxNormalizer

norm = OnnxNormalizer.from_pretrained("skypro1111/lilnormalizer-pl", threads=1)
print(norm.normalize("W 1900 r. firma Delta sp. z o.o. wystawiła fakturę VAT na 24 850,00 zł."))
print(norm.analyze("Zaprosili 4 profesorów na konferencję."))
```

### PyTorch Inference (CPU / CUDA / MPS)

```bash
pip install "git+https://github.com/skypro1111/lilnormalizer-pl.git#egg=lilnormalizer-pl[pytorch]"
```

```python
from lilnormalizer import Normalizer

norm = Normalizer.from_pretrained("skypro1111/lilnormalizer-pl", device="cpu")
print(norm.normalize("Instalacja o mocy 5,0 kWp wygenerowała wczoraj 22,0 kWh energii."))
```

### Command-Line Interface (`lilnorm-pl`)

```bash
lilnorm-pl "Biblioteka czynna pon.–śr. 9:00–17:00, czw. 9:00–19:00, pok. 112."
lilnorm-pl --analyze "Trenerka wróciła z mistrzostw z 2 medalistkami."
```

---

## Architecture (`13.13M` Parameters)

The model separates **detection**, **morphological planning**, and **span verbalization** so regular Polish words are never touched by a generative decoder:

```
Raw Polish text (320-char windows, 64-char overlap)
  │
  ▼
[Part 1: Detector & Encoder — 5.64M params]
  UTF-8 Byte-Fallback Char Vocab (1,407 tokens, zero <unk>)
  → Depthwise Conv Stem (k=3,5,7) + 6× Bidirectional RoPE Transformer (d=256, 8h, ff=1024)
  → 5-state BIOES Linear-Chain CRF (Viterbi) → Detected Spans
  → Attention Span Pooler → 28-Class Semiotic Head
  │
  ▼
[Part 2: Morphology & Reading-Mode Planner — 0.74M params]
  Predicts soft distributions over (case, gender, number, animacy, reading_mode) + latent z_morph
  Supervised with marginal NLL over valid morphological alternatives
  │
  ▼
[Part 3: Contextual Span Verbalizer — 6.75M params]
  6× Causal RoPE Transformer Decoder with KV Cache
  Conditioned on 2-token soft prefix + cross-attending to span & ±48-char context
  │
  ▼
Deterministic Right-to-Left Splice → Spoken Polish TTS Text
```

---

## Complete Training Pipeline (`v1` → `v2` → `v3`)

Designed so both humans and AI agents can reproduce every step end-to-end:

1. **Data Construction (`scripts/data_pipeline/`):**
   - `pl_numerals.py`, `pl_nouns.py`, `pl_lexicon.py`, `pllib.py`: Morfeusz2-backed Polish inflection engine covering cardinal, ordinal, virile (`m1`), non-virile, collective (`dwoje/troje/czworo`), fractions, decimals, dates, clock times, legal/business abbreviations, addresses, units, chemistry, and tech/URLs.
   - `build_splits.py` + `v1_verify.py`: Builds `train` (`349,285`), frozen `val` (`11,759`), frozen `test` (`11,714`), `gold_eval_pl` (`400`), and verifies `25/25` classes + `[0,0,0]` zero leakage.
   - `build_tables.py`: Builds train-time-only `disagree_pl.json` (`49,726` rows for `AugmenterPL`) and `word_morph_pl.json` (`123,918` Morfeusz2 word types for Part 1 `WordMorphHead`). Neither runs at inference.
2. **Stage 1 — `v1` From Scratch (`70,000` steps, ~3.5h on RTX 3090 Ti):**
   ```bash
   pip install -e ".[train,export]"
   python3 scripts/download_data.py
   GPU=0 STEPS=70000 LR=5e-4 bash scripts/train_gpu.sh v1
   ```
   Outcome: `val` EM `89.35%`, `gold_eval_pl` `81.75%` (`CER 1.085%`), `gold_bakeoff` `91.43%`, `benchmark_pl_v1` `65.83%`.
3. **Stage 2 — `v2` Targeted Bug-Fix Fine-Tune (`20,000` steps, ~63 min):**
   - `build_pl_v2_fixes.py` + `merge_pl_v2_train.py` adds `6,453` QA-verified rows (`4×` upsampled = `6.88%` of `375,097` rows, `[0,0,0]` leakage) fixing algebra/powers, weekday/month abbrs, legal/corp abbrs, `kWp`/`MWp`, fractions+units, big interior-zero ints, oblique compound adjs, `al.`/`os.`, female titles, collectives, and IT terms.
   ```bash
   python3 scripts/data_pipeline/merge_pl_v2_train.py
   GPU=0 INIT_WEIGHTS=runs/normalizer_pl/v1/best.pt TRAIN_FILE=data/normalizer_pl/train_v2.jsonl \
     STEPS=20000 LR=1.5e-4 WARMUP=500 TF_START=0.10 TF_END_FRAC=0.40 WM_WEIGHT=0.10 \
     EVAL_EVERY=2500 SAVE_EVERY=2500 bash scripts/train_gpu.sh v2
   ```
   Outcome: `gold_bakeoff` **100.00% (`35/35`)**, `gold_eval_pl` **85.75%**, `benchmark_pl_v1` **73.33%**.
4. **Stage 3 — `v3` Precision Micro-FT (`15,000` steps, ~53 min):**
   - `build_pl_v3_fixes.py` + `merge_pl_v3_train.py` mixes base `train` + `2× v2_fixes` + `4× v3_fixes` (`5,608` rows after strict emoji-stripped exact/digit/skeleton + heldout filtering = `384,623` rows, `[0,0,0]` leakage) fixing oblique round thousands/millions, multi-hop address motion + building letters, `nr` in INS, virile ACC `2/3/4`, feminine INS `dwiema`, 2-decimal `%`, sentence-initial `W YYYY r.`, `Między HH:MM a HH:MM`, context-rich `ELONGATION`, `vX.Y.Z`, `Zoom`/`Teams`/`MMS-ów`.
   ```bash
   python3 scripts/data_pipeline/merge_pl_v3_train.py
   GPU=0 INIT_WEIGHTS=runs/normalizer_pl/v2/last.pt TRAIN_FILE=data/normalizer_pl/train_v3.jsonl \
     STEPS=15000 LR=1.0e-4 WARMUP=400 TF_START=0.05 TF_END_FRAC=0.35 WM_WEIGHT=0.10 \
     EVAL_EVERY=2500 SAVE_EVERY=2500 bash scripts/train_gpu.sh v3
   ```
   Outcome: `test` EM **90.66%** (`0.00%` FPR), `gold_eval_pl` **92.50%** (`CER 0.349%`), `benchmark_pl_v1` **77.08%** raw / **~98.3%** audited Polish accuracy.
5. **ONNX Export & Evaluation:**
   ```bash
   python3 scripts/prepare_pl_release.py
   python3 scripts/eval_benchmark_pl.py --bench benchmarks/benchmark_pl_v1.jsonl --ckpt runs/normalizer_pl/v3/release/pytorch/best.pt
   ```

---

## Repository Structure

```
lilnormalizer/          # Core library (model, CRF, vocab, PyTorch & ONNX inference, CLI, AugmenterPL)
scripts/                # Training, evaluation, ONNX export, dataset downloader
  data_pipeline/        # Polish numeral/inflection engine, dataset builders, v2/v3 fix generators & verifiers
benchmarks/             # benchmark_pl_v1.jsonl (240 sentences, 16 categories)
docs/                   # LABELING_GUIDE_PL.md, V1_PREP_REPORT.md
tests/                  # Unit test suite (pytest)
web/                    # Multi-language browser WASM UI (PL & UK, powers HF Space)
```

## Running Tests

```bash
pip install -e ".[dev]"
pytest -q
```

## License & Sibling Projects

- **Code:** `MIT` · **Model weights:** `Apache-2.0` · **Dataset:** `CC-BY-4.0`
- **Multi-Language WASM Space:** [huggingface.co/spaces/skypro1111/lilnormalizer](https://huggingface.co/spaces/skypro1111/lilnormalizer)
- **Ukrainian Normalizer:** [github.com/skypro1111/lilnormalizer-uk](https://github.com/skypro1111/lilnormalizer-uk) · [huggingface.co/skypro1111/lilnormalizer-uk](https://huggingface.co/skypro1111/lilnormalizer-uk)
