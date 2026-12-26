#!/usr/bin/env python3
"""Merge `train.jsonl` + upsampled `pl_v2_fixes.jsonl` into `train_v2.jsonl`
with strict zero-leakage filtering against val/test/gold_eval/benchmark/heldout.
"""
from __future__ import annotations

import argparse
import json
import random
import re
from pathlib import Path

WS_RE = re.compile(r"\s+")
DIGITS_RE = re.compile(r"\d+")


def norm_exact(s: str) -> str:
    return WS_RE.sub(" ", s.strip()).lower()


def norm_digits(s: str) -> str:
    return DIGITS_RE.sub("#", norm_exact(s))


def get_orig(row: dict) -> str:
    return row.get("original") if "original" in row else row["original_text"]


def carrier_skeleton(row: dict) -> str:
    txt = get_orig(row)
    spans = sorted(row.get("spans") or [], key=lambda sp: sp["start"])
    out = []
    cur = 0
    for sp in spans:
        s, e = sp["start"], sp["end"]
        out.append(txt[cur:s])
        out.append("<S>")
        cur = e
    out.append(txt[cur:])
    return norm_exact("".join(out))


def load_jsonl(path: Path) -> list[dict]:
    rows = []
    with path.open("r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--data-dir", default="data/normalizer_pl")
    ap.add_argument("--bench", default="normalizer_pl/benchmark_pl_v1.jsonl")
    ap.add_argument("--fixes", default="data/normalizer_pl/pl_v2_fixes.jsonl")
    ap.add_argument("--out", default="data/normalizer_pl/train_v2.jsonl")
    ap.add_argument("--upsample", type=int, default=4)
    ap.add_argument("--seed", type=int, default=2026)
    args = ap.parse_args()

    ddir = Path(args.data_dir)
    base_train = load_jsonl(ddir / "train.jsonl")
    fixes = load_jsonl(Path(args.fixes))

    eval_files = [
        ("val", ddir / "val.jsonl"),
        ("test", ddir / "test.jsonl"),
        ("gold_eval", ddir / "gold_eval_pl.jsonl"),
        ("benchmark", Path(args.bench)),
    ]
    eval_exact: set[str] = set()
    eval_digits: set[str] = set()
    eval_skel: set[str] = set()
    eval_counts = {}
    for name, p in eval_files:
        if not p.exists():
            print(f"WARN: missing eval file {p}")
            continue
        erows = load_jsonl(p)
        eval_counts[name] = len(erows)
        for r in erows:
            t = get_orig(r)
            eval_exact.add(norm_exact(t))
            eval_digits.add(norm_digits(t))
            if r.get("spans"):
                eval_skel.add(carrier_skeleton(r))

    heldout_words: set[str] = set()
    hp = ddir / "heldout_en_pl.json"
    if hp.exists():
        hdata = json.loads(hp.read_text(encoding="utf-8"))
        for k, v in hdata.items():
            if isinstance(v, list):
                heldout_words.update(w.lower() for w in v if isinstance(w, str))

    clean_fixes = []
    dropped = {"exact": 0, "digits": 0, "skel": 0, "heldout": 0}
    word_re = re.compile(r"[A-Za-z]+")
    for r in fixes:
        t = get_orig(r)
        if norm_exact(t) in eval_exact:
            dropped["exact"] += 1
            continue
        if norm_digits(t) in eval_digits:
            dropped["digits"] += 1
            continue
        if r.get("spans") and carrier_skeleton(r) in eval_skel:
            dropped["skel"] += 1
            continue
        if heldout_words:
            toks = {w.lower() for w in word_re.findall(t)}
            if toks & heldout_words:
                dropped["heldout"] += 1
                continue
        clean_fixes.append(r)

    # Verify zero leakage of clean_fixes
    leak = [0, 0, 0]
    for r in clean_fixes:
        t = get_orig(r)
        if norm_exact(t) in eval_exact:
            leak[0] += 1
        if norm_digits(t) in eval_digits:
            leak[1] += 1
        if r.get("spans") and carrier_skeleton(r) in eval_skel:
            leak[2] += 1
    assert leak == [0, 0, 0], f"Leakage detected: {leak}"

    merged = list(base_train)
    for rep in range(args.upsample):
        for i, r in enumerate(clean_fixes):
            rc = dict(r)
            rc["id"] = f"pl_v2fix_r{rep}_{i:05d}"
            rc["split"] = "train"
            merged.append(rc)

    rng = random.Random(args.seed)
    rng.shuffle(merged)

    out_path = Path(args.out)
    with out_path.open("w", encoding="utf-8") as f:
        for r in merged:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    fix_total = len(clean_fixes) * args.upsample
    print(f"Base train: {len(base_train):,}")
    print(f"Eval sets checked: {eval_counts}")
    print(f"Fixes input: {len(fixes):,} -> clean: {len(clean_fixes):,} (dropped: {dropped})")
    print(f"Upsampled ({args.upsample}x): {fix_total:,} ({100.0 * fix_total / len(merged):.2f}% of merged)")
    print(f"Merged train_v2.jsonl: {len(merged):,} rows -> {out_path}")
    print(f"Fix leakage [exact, digit_masked, skeleton]: {leak}")


if __name__ == "__main__":
    main()
