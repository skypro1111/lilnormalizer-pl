#!/usr/bin/env python3
"""Merge `train.jsonl` + 2x `pl_v2_fixes.jsonl` + 4x `pl_v3_fixes.jsonl` into `train_v3.jsonl`
with strict zero-leakage filtering (incl. emoji-stripped exact/digit/skeleton) against
val/test/gold_eval/benchmark/heldout.
"""
from __future__ import annotations

import argparse
import json
import random
import re
from pathlib import Path

WS_RE = re.compile(r"\s+")
DIGITS_RE = re.compile(r"\d+")
EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u2300-\u23FF\u200D\uFE0F\u20E3\u2190-\u21FF]")


def get_orig(row: dict) -> str:
    return row.get("original") if "original" in row else row["original_text"]


def norm_exact(s: str) -> str:
    return WS_RE.sub(" ", EMOJI_RE.sub("", s).strip()).lower()


def norm_digits(s: str) -> str:
    return DIGITS_RE.sub("#", norm_exact(s))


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
    ap.add_argument("--fixes-v2", default="data/normalizer_pl/pl_v2_fixes.jsonl")
    ap.add_argument("--fixes-v3", default="data/normalizer_pl/pl_v3_fixes.jsonl")
    ap.add_argument("--out", default="data/normalizer_pl/train_v3.jsonl")
    ap.add_argument("--up-v2", type=int, default=2)
    ap.add_argument("--up-v3", type=int, default=4)
    ap.add_argument("--seed", type=int, default=20261226)
    args = ap.parse_args()

    ddir = Path(args.data_dir)
    base_train = load_jsonl(ddir / "train.jsonl")
    fixes_v2 = load_jsonl(Path(args.fixes_v2))
    fixes_v3 = load_jsonl(Path(args.fixes_v3))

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

    word_re = re.compile(r"[A-Za-z]+")

    def filter_fixes(rows: list[dict]):
        clean = []
        dropped = {"exact": 0, "digits": 0, "skel": 0, "heldout": 0}
        for r in rows:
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
            clean.append(r)
        return clean, dropped

    clean_v2, drop_v2 = filter_fixes(fixes_v2)
    clean_v3, drop_v3 = filter_fixes(fixes_v3)

    leak = [0, 0, 0]
    for r in clean_v2 + clean_v3:
        t = get_orig(r)
        if norm_exact(t) in eval_exact:
            leak[0] += 1
        if norm_digits(t) in eval_digits:
            leak[1] += 1
        if r.get("spans") and carrier_skeleton(r) in eval_skel:
            leak[2] += 1
    assert leak == [0, 0, 0], f"Leakage detected: {leak}"

    merged = list(base_train)
    for rep in range(args.up_v2):
        for i, r in enumerate(clean_v2):
            rc = dict(r)
            rc["id"] = f"pl_v2fix_r{rep}_{i:05d}"
            rc["split"] = "train"
            merged.append(rc)
    for rep in range(args.up_v3):
        for i, r in enumerate(clean_v3):
            rc = dict(r)
            rc["id"] = f"pl_v3fix_r{rep}_{i:05d}"
            rc["split"] = "train"
            merged.append(rc)

    rng = random.Random(args.seed)
    rng.shuffle(merged)

    out_path = Path(args.out)
    with out_path.open("w", encoding="utf-8") as f:
        for r in merged:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    v2_tot = len(clean_v2) * args.up_v2
    v3_tot = len(clean_v3) * args.up_v3
    print(f"Base train: {len(base_train):,}")
    print(f"Eval sets checked: {eval_counts}")
    print(f"v2 fixes: {len(fixes_v2):,} -> clean {len(clean_v2):,} (dropped {drop_v2}) x{args.up_v2} = {v2_tot:,}")
    print(f"v3 fixes: {len(fixes_v3):,} -> clean {len(clean_v3):,} (dropped {drop_v3}) x{args.up_v3} = {v3_tot:,}")
    print(f"Merged train_v3.jsonl: {len(merged):,} rows ({100.0*(v2_tot+v3_tot)/len(merged):.2f}% fixes) -> {out_path}")
    print(f"Fix leakage [exact, digit_masked, skeleton]: {leak}")


if __name__ == "__main__":
    main()
