# lilnormalizer-pl

🌐 [English](README.md) · **Polski**

**Czysto neuronowy polski normalizator tekstu przed TTS** (`13,13M` parametrów, `v3`) — **bez wyrażeń regularnych i reguł wstępnego przetwarzania**, **bez tokenów `<unk>`** oraz z **0,00% fałszywych zmian na czystych tekstach w zbiorze `test` (`0/2 893`)**. Przekształca surowy polski tekst (liczby z odmianą przez przypadki, rodzaje, formy męskoosobowe i zbiorowe, daty, grafiki, skróty prawne/biznesowe, jednostki, algebrę, adresy, URL-e, telefony, emoji i zapożyczenia angielskie/IT) w naturalną mowę gotową do syntezy TTS.

- **Wielojęzyczne demo w przeglądarce (100% WASM):** [huggingface.co/spaces/skypro1111/lilnormalizer?lang=pl](https://huggingface.co/spaces/skypro1111/lilnormalizer?lang=pl)
- **Wagi modelu (PyTorch + ONNX z KV-cache):** [huggingface.co/skypro1111/lilnormalizer-pl](https://huggingface.co/skypro1111/lilnormalizer-pl) (`Apache-2.0`)
- **Zbiór danych i benchmarki:** [huggingface.co/datasets/skypro1111/lilnormalizer-pl-dataset](https://huggingface.co/datasets/skypro1111/lilnormalizer-pl-dataset) (`CC-BY-4.0`)
- **Licencja kodu:** `MIT`

---

## Najważniejsze wyniki

| Benchmark | `lilnormalizer-pl v3` (`13,13M`) |
|---|---:|
| Zamrożony `test` (`n=11 714`) Sentence EM / Bez held-out EN | **90,66%** / **93,03%** |
| Zamrożony `test` Clean Negative FPR / Span Boundary F1 | **0,00%** (`0/2 893`) / **98,72%** |
| Zamrożony `val` (`n=11 759`) Sentence EM / Bez held-out EN | **89,82%** / **92,81%** |
| `gold_eval_pl` (`n=400`, zero nakładania) EM / CER / WER | **92,50%** / **0,349%** / **0,838%** |
| `gold_bakeoff` (`35` trudnych sond gramatyki PL) | **100,00%** (`35/35`) |
| `benchmark_pl_v1` (`240` zdań) Surowy EM / Audyt językowy | **77,08%** (`185/240`) / **~98,3%** (`236/240`) |
| Zgodność PyTorch ↔ ONNX FP32 (`54,74 MB`) | **240 / 240** (`100%`) + **30 / 30** sond |

---

## Instalacja i szybki start

### Inferencja ONNX na CPU (bez PyTorcha)

```bash
pip install "git+https://github.com/skypro1111/lilnormalizer-pl.git#egg=lilnormalizer-pl[onnx]"
```

```python
from lilnormalizer import OnnxNormalizer

norm = OnnxNormalizer.from_pretrained("skypro1111/lilnormalizer-pl", threads=1)
print(norm.normalize("W 1900 r. firma Delta sp. z o.o. wystawiła fakturę VAT na 24 850,00 zł."))
print(norm.analyze("Zaprosili 4 profesorów na konferencję."))
```

### Inferencja PyTorch (CPU / CUDA / MPS)

```bash
pip install "git+https://github.com/skypro1111/lilnormalizer-pl.git#egg=lilnormalizer-pl[pytorch]"
```

```python
from lilnormalizer import Normalizer

norm = Normalizer.from_pretrained("skypro1111/lilnormalizer-pl", device="cpu")
print(norm.normalize("Instalacja o mocy 5,0 kWp wygenerowała wczoraj 22,0 kWh energii."))
```

### Interfejs wiersza poleceń (`lilnorm-pl`)

```bash
lilnorm-pl "Biblioteka czynna pon.–śr. 9:00–17:00, czw. 9:00–19:00, pok. 112."
lilnorm-pl --analyze "Trenerka wróciła z mistrzostw z 2 medalistkami."
```

---

## Architektura (`13,13M` parametrów)

Model rozdziela **detekcję**, **planowanie morfologii** oraz **werbalizację spanów**, dzięki czemu zwykłe polskie słowa nigdy nie są przepisywane przez dekoder generatywny:

```
Surowy polski tekst (okna 320 znaków, zakładka 64 znaki)
  │
  ▼
[Part 1: Detektor i enkoder — 5,64M param.]
  Słownik znakowy z UTF-8 byte-fallback (1 407 tokenów, zero <unk>)
  → Depthwise Conv Stem (k=3,5,7) + 6× Dwukierunkowy RoPE Transformer (d=256, 8h, ff=1024)
  → 5-stanowy liniowy CRF BIOES (Viterbi) → Wykryte spany
  → Attention Span Pooler → Klasyfikator 28 klas semiotycznych
  │
  ▼
[Part 2: Planer morfologii i trybu czytania — 0,74M param.]
  Miękkie rozkłady (przypadek, rodzaj, liczba, żywotność, tryb czytania) + latent z_morph
  Trenowany przez marginalny NLL po poprawnych wariantach morfologicznych
  │
  ▼
[Part 3: Kontekstowy werbalizator spanów — 6,75M param.]
  6× Przyczynowy RoPE Transformer Decoder z KV-cache
  Warunkowany 2-tokenowym prefiksem + cross-attention na span i ±48 znaków kontekstu
  │
  ▼
Deterministyczne wstawianie (od prawej do lewej) → Polski tekst gotowy do TTS
```

---

## Pełna ścieżka treningu (`v1` → `v2` → `v3`)

Wszystkie etapy można odtworzyć krok po kroku (zarówno przez ludzi, jak i agentów AI):

1. **Budowa danych (`scripts/data_pipeline/`):**
   - `pl_numerals.py`, `pl_nouns.py`, `pl_lexicon.py`, `pllib.py`: silnik polskiej fleksji oparty o Morfeusz2 (liczebniki główne, porządkowe, męskoosobowe `m1`, niemęskoosobowe, zbiorowe `dwoje/troje/czworo`, ułamki, dziesiętne, daty, godziny, skróty prawne i biznesowe, adresy, jednostki, chemia, URL/IT).
   - `build_splits.py` + `v1_verify.py`: tworzy `train` (`349 285`), zamrożony `val` (`11 759`), `test` (`11 714`), `gold_eval_pl` (`400`) i weryfikuje `25/25` klas oraz zerowy wyciek `[0,0,0]`.
   - `build_tables.py`: generuje używane wyłącznie podczas treningu tablice `disagree_pl.json` (`49 726` wierszy dla `AugmenterPL`) i `word_morph_pl.json` (`123 918` słów Morfeusz2 dla `WordMorphHead`). Podczas inferencji nic z tego nie jest uruchamiane.
2. **Etap 1 — `v1` od zera (`70 000` kroków, ~3,5 godz. na RTX 3090 Ti):**
   ```bash
   pip install -e ".[train,export]"
   python3 scripts/download_data.py
   GPU=0 STEPS=70000 LR=5e-4 bash scripts/train_gpu.sh v1
   ```
   Wynik: `val` EM `89,35%`, `gold_eval_pl` `81,75%` (`CER 1,085%`), `gold_bakeoff` `91,43%`, `benchmark_pl_v1` `65,83%`.
3. **Etap 2 — `v2` celowany fine-tune (`20 000` kroków, ~63 min):**
   - `build_pl_v2_fixes.py` + `merge_pl_v2_train.py` dodaje `6 453` wiersze po audycie QA (`4×` upsample = `6,88%` z `375 097` wierszy, `[0,0,0]` wycieków), naprawiając 7 klastrów błędów (algebra/potęgi, skróty dni i miesięcy, prawo/biznes `sp. z o.o.`/`art. §`, `kWp`/`MWp`, ułamki z jednostkami, wielkie liczby, złożone przymiotniki, `al.`/`os.`, tytuły żeńskie, zbiorowe, IT).
   ```bash
   python3 scripts/data_pipeline/merge_pl_v2_train.py
   GPU=0 INIT_WEIGHTS=runs/normalizer_pl/v1/best.pt TRAIN_FILE=data/normalizer_pl/train_v2.jsonl \
     STEPS=20000 LR=1.5e-4 WARMUP=500 TF_START=0.10 TF_END_FRAC=0.40 WM_WEIGHT=0.10 \
     EVAL_EVERY=2500 SAVE_EVERY=2500 bash scripts/train_gpu.sh v2
   ```
   Wynik: `gold_bakeoff` **100,00% (`35/35`)**, `gold_eval_pl` **85,75%**, `benchmark_pl_v1` **73,33%**.
4. **Etap 3 — `v3` precyzyjny mikro-FT (`15 000` kroków, ~53 min):**
   - `build_pl_v3_fixes.py` + `merge_pl_v3_train.py` łączy bazowy `train` + `2× v2_fixes` + `4× v3_fixes` (`5 608` czystych wierszy po ścisłym filtrowaniu wycieków = `384 623` wiersze, `[0,0,0]` wycieków), zamykając przypadki zależne tysięcy/milionów, ruch adresowy + litery budynków (`5B`, `22C/15`, `44D/9`), `nr` w narzędniku, biernik męskoosobowy `2/3/4`, żeńskie `dwiema`, procenty z 2 cyframi po przecinku, inicjalne `W YYYY r.`, `Między HH:MM a HH:MM`, kontekstowe wydłużenia `ELONGATION`, `vX.Y.Z`, `Zoom`/`Teams`/`MMS-ów`.
   ```bash
   python3 scripts/data_pipeline/merge_pl_v3_train.py
   GPU=0 INIT_WEIGHTS=runs/normalizer_pl/v2/last.pt TRAIN_FILE=data/normalizer_pl/train_v3.jsonl \
     STEPS=15000 LR=1.0e-4 WARMUP=400 TF_START=0.05 TF_END_FRAC=0.35 WM_WEIGHT=0.10 \
     EVAL_EVERY=2500 SAVE_EVERY=2500 bash scripts/train_gpu.sh v3
   ```
   Wynik: `test` EM **90,66%** (`0,00%` FPR), `gold_eval_pl` **92,50%** (`CER 0,349%`), `benchmark_pl_v1` **77,08%** surowy / **~98,3%** po audycie językowym.
5. **Eksport ONNX i ewaluacja:**
   ```bash
   python3 scripts/prepare_pl_release.py
   python3 scripts/eval_benchmark_pl.py --bench benchmarks/benchmark_pl_v1.jsonl --ckpt runs/normalizer_pl/v3/release/pytorch/best.pt
   ```

---

## Struktura repozytorium

```
lilnormalizer/          # Biblioteka główna (model, CRF, vocab, inferencja PyTorch i ONNX, CLI, AugmenterPL)
scripts/                # Trening, ewaluacja, eksport ONNX, pobieranie zbioru danych
  data_pipeline/        # Polski silnik fleksyjny, budowanie splitów, generatory poprawek v2/v3 i walidatory
benchmarks/             # benchmark_pl_v1.jsonl (240 zdań, 16 kategorii)
docs/                   # LABELING_GUIDE_PL.md, V1_PREP_REPORT.md
tests/                  # Testy jednostkowe (pytest)
web/                    # Wielojęzyczna aplikacja WASM (PL i UK — napędza HF Space)
```

## Uruchamianie testów

```bash
pip install -e ".[dev]"
pytest -q
```

## Licencja i pokrewne projekty

- **Kod:** `MIT` · **Wagi modelu:** `Apache-2.0` · **Zbiór danych:** `CC-BY-4.0`
- **Wielojęzyczny Space WASM:** [huggingface.co/spaces/skypro1111/lilnormalizer](https://huggingface.co/spaces/skypro1111/lilnormalizer)
- **Normalizator ukraiński:** [github.com/skypro1111/lilnormalizer-uk](https://github.com/skypro1111/lilnormalizer-uk) · [huggingface.co/skypro1111/lilnormalizer-uk](https://huggingface.co/skypro1111/lilnormalizer-uk)
