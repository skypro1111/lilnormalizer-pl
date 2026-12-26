#!/usr/bin/env python3
"""Universal evaluator for `normalizer_pl/benchmark_pl_v1.jsonl` (and `normalizer_en/benchmark_en_v1.jsonl`).

Usage:
  # Score a predictions JSONL (`{"id": "...", "pred": "..."}` or `{"original": "...", "pred": "..."}`):
  python normalizer_pl/scripts/eval_benchmark_pl.py --bench normalizer_pl/benchmark_pl_v1.jsonl --preds preds.jsonl

  # Score a trained PyTorch `normalizer` checkpoint directly (on GPU or CPU):
  python normalizer_pl/scripts/eval_benchmark_pl.py --bench normalizer_pl/benchmark_pl_v1.jsonl --ckpt runs/norm_pl_v1/best.pt --device cuda

  # Validate benchmark integrity only (no predictions):
  python normalizer_pl/scripts/eval_benchmark_pl.py --bench normalizer_pl/benchmark_pl_v1.jsonl --check-only
"""
from __future__ import annotations

import argparse
import collections
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def _norm_ws(s: str) -> str:
    return re.sub(r"\s+", " ", s.strip())


def _levenshtein(a: list, b: list) -> int:
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i] + [0] * len(b)
        for j, cb in enumerate(b, 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb))
        prev = cur
    return prev[-1]


def score_rows(bench: list[dict], preds: dict[str, str], show_errors: int = 20) -> dict:
    by_cat: dict[str, list[dict]] = collections.defaultdict(list)
    errors = []
    tot_em = tot_ci = tot_chars = tot_cdist = tot_words = tot_wdist = 0
    neg_tot = neg_fp = 0

    for r in bench:
        gold = _norm_ws(r["verbalized"])
        pred = _norm_ws(preds.get(r["id"], preds.get(r["original"], "")))
        em = pred == gold
        ci = pred.lower() == gold.lower()
        cdist = _levenshtein(list(gold), list(pred))
        wdist = _levenshtein(gold.lower().split(), pred.lower().split())
        tot_em += int(em)
        tot_ci += int(ci)
        tot_chars += max(1, len(gold))
        tot_cdist += cdist
        tot_words += max(1, len(gold.split()))
        tot_wdist += wdist
        if not r["spans"]:
            neg_tot += 1
            if pred != _norm_ws(r["original"]):
                neg_fp += 1
        cat = r.get("category", r.get("source", "unknown"))
        by_cat[cat].append({"em": em, "ci": ci, "cdist": cdist, "chars": max(1, len(gold))})
        if not em:
            errors.append({"id": r["id"], "category": cat, "original": r["original"], "gold": gold, "pred": pred})

    n = max(1, len(bench))
    summary = {
        "n": len(bench),
        "exact_match": round(100.0 * tot_em / n, 2),
        "ci_exact_match": round(100.0 * tot_ci / n, 2),
        "cer": round(100.0 * tot_cdist / max(1, tot_chars), 3),
        "wer": round(100.0 * tot_wdist / max(1, tot_words), 3),
        "clean_neg_fp_rate": round(100.0 * neg_fp / max(1, neg_tot), 2) if neg_tot else 0.0,
        "by_category": {},
    }
    print(f"\n=== BENCHMARK RESULTS (n={len(bench)}) ===")
    print(f"  Exact Match:    {summary['exact_match']:6.2f}% ({tot_em}/{len(bench)})")
    print(f"  CI Exact Match: {summary['ci_exact_match']:6.2f}% ({tot_ci}/{len(bench)})")
    print(f"  CER / WER:      {summary['cer']:.3f}% / {summary['wer']:.3f}%")
    if neg_tot:
        print(f"  Clean Neg FP:   {summary['clean_neg_fp_rate']:6.2f}% ({neg_fp}/{neg_tot})")
    print("\n  Category                        N      EM%    CI-EM%    CER%")
    print("  " + "-" * 62)
    for cat in sorted(by_cat):
        rs = by_cat[cat]
        cn = len(rs)
        cem = 100.0 * sum(x["em"] for x in rs) / cn
        cci = 100.0 * sum(x["ci"] for x in rs) / cn
        ccer = 100.0 * sum(x["cdist"] for x in rs) / max(1, sum(x["chars"] for x in rs))
        summary["by_category"][cat] = {"n": cn, "em": round(cem, 2), "ci_em": round(cci, 2), "cer": round(ccer, 3)}
        print(f"  {cat:30s} {cn:3d}  {cem:6.2f}%  {cci:7.2f}%  {ccer:6.3f}%")

    if errors and show_errors:
        print(f"\n  Sample errors ({min(show_errors, len(errors))} of {len(errors)}):")
        for e in errors[:show_errors]:
            print(f"    [{e['id']} | {e['category']}]")
            print(f"      ORIG: {e['original']}")
            print(f"      GOLD: {e['gold']}")
            print(f"      PRED: {e['pred']}")
    return summary


def run_ckpt(bench: list[dict], ckpt_path: str, device: str) -> dict[str, str]:
    import torch
    from lilnormalizer.infer import Normalizer

    t0 = time.time()
    norm = Normalizer.from_checkpoint(ckpt_path, device=device)
    outs = norm.normalize_batch([r["original"] for r in bench])
    preds = {r["id"]: p for r, p in zip(bench, outs)}
    dt = time.time() - t0
    print(f"Inference on {len(bench)} rows took {dt:.2f}s ({1000.0 * dt / max(1, len(bench)):.1f} ms/row)")
    return preds


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bench", required=True)
    ap.add_argument("--preds", help="JSONL with {id, pred}")
    ap.add_argument("--ckpt", help="PyTorch normalizer checkpoint (.pt)")
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--check-only", action="store_true")
    ap.add_argument("--out", help="Optional JSON report path")
    args = ap.parse_args()

    bench = [json.loads(l) for l in Path(args.bench).read_text(encoding="utf-8").splitlines() if l.strip()]
    cats = collections.Counter(r.get("category", "none") for r in bench)
    print(f"Loaded {len(bench)} benchmark rows across {len(cats)} categories: {dict(sorted(cats.items()))}")
    if args.check_only:
        return

    if args.preds:
        preds = {}
        for l in Path(args.preds).read_text(encoding="utf-8").splitlines():
            if not l.strip():
                continue
            o = json.loads(l)
            key = o.get("id") or o.get("original")
            preds[key] = o.get("pred", o.get("verbalized", ""))
    elif args.ckpt:
        preds = run_ckpt(bench, args.ckpt, args.device)
    else:
        raise SystemExit("Provide --preds, --ckpt, or --check-only")

    rep = score_rows(bench, preds)
    if args.out:
        Path(args.out).write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
