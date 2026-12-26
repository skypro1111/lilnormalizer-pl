#!/usr/bin/env python3
"""Global verifier of the Polish v1 dataset (V1_BRIEF.md section 5). normalizer/.venv/bin/python normalizer_pl/scripts/v1_verify.py

Writes data/normalizer_pl/v1_verify.json, prints one line per check, exits 1 if any gate fails.
"""
from __future__ import annotations

import collections
import hashlib
import json
import multiprocessing as mp
import re
import sys

import pllib as B
from clean_filter import clean_problem
from build_splits import LATIN, mask, skel

D = B.DATA
SPLITS = ("train", "val", "test", "gold_eval_pl")
CLOSED = {"CARDINAL", "ORDINAL", "ROMAN", "DATE", "TIME", "PERCENT", "DECIMAL", "MEASURE", "MONEY", "SCORE"}
WIDE = re.compile(rf"[{B.LET}]{{2,}} ?/ ?[{B.LET}]{{2,}}")
POL = re.compile(rf"[{B.LET}\u0400-\u04FF]")


def check(r: dict) -> list[str]:
    e = []
    if set(r) != {"id", "split", "source", "original", "verbalized", "spans"}:
        e.append("row keys")
    if B.splice(r["original"], r["spans"]) != r["verbalized"]:
        e.append("splice")
    if (p := B.row_problem(r)):
        e.append("row_problem " + p)
    for s in r["spans"]:
        raw, cls = s["raw"], s["semiotic_class"]
        if re.search(r"[()\[\]«»„”\"]", raw):
            e.append("paren / quote in span")
        if WIDE.search(raw) and cls not in ("URL", "EMAIL", "MEASURE", "CODE"):
            e.append(f"wide word/word span {raw}")
        if cls == "EMOJI" and (POL.search(raw) or s["norm"]):
            e.append("word in emoji span")
        if re.search(r"[0-9\u0400-\u04FF]", s["norm"]):
            e.append(f"digit / Cyrillic in norm {s['norm']}")
        if cls in CLOSED and s["reading_mode"] in ("CARDINAL", "ORDINAL"):
            rd = B.readings(raw, cls)
            if rd is not None:
                if s["norm"] not in rd:
                    e.append(f"reading {raw!r} -> {s['norm']!r}")
                elif s["case"] not in rd[s["norm"]]:
                    e.append(f"case {s['case']} of {raw!r} -> {s['norm']!r}")
    if re.search(r"\d", r["verbalized"]):
        e.append("digit in verbalized")
    if r["source"].startswith("clean_") and (r["spans"] or r["original"] != r["verbalized"] or re.search(r"\d", r["original"])
                                             or B.leftover_problem(r["original"]) or clean_problem(r["original"])):
        e.append("clean negative not clean")
    return e


def main():
    raw = {s: (D / f"{s}.jsonl").read_bytes() for s in SPLITS}
    rows = {s: [json.loads(x) for x in raw[s].decode().splitlines()] for s in SPLITS}
    res, fail = {}, []

    def gate(name, val, ok):
        res[name] = val
        print(("ok   " if ok else "FAIL ") + f"{name}: {val}")
        if not ok:
            fail.append(name)
    allr = [r for s in SPLITS for r in rows[s]]
    with mp.get_context("fork").Pool(7) as pool:
        errs = pool.map(check, allr, chunksize=2000)
    c, ex = collections.Counter(), {}
    for r, e in zip(allr, errs):
        for x in e:
            k = re.split(r" ['A-Z\d]|:", x)[0]
            c[k] += 1
            ex.setdefault(k, []).append((r["id"], x))
    gate("row and span checks (0 errors expected)", dict(c), not c)
    for k, v in ex.items():
        print("    ", k, v[:4])
    ids = collections.Counter(r["id"] for r in allr)
    gate("duplicate ids", sum(v > 1 for v in ids.values()), len(ids) == len(allr))
    gate("split field", sum(r["split"] != s for s in SPLITS[:3] for r in rows[s]), all(r["split"] == s for s in SPLITS[:3] for r in rows[s]))
    keys = {s: ({r["original"] for r in rows[s]}, {mask(r["original"]) for r in rows[s]}, {skel(r) for r in rows[s] if r["spans"]} - {None}) for s in SPLITS}
    for i, a in enumerate(SPLITS):
        gate(f"duplicate texts in {a}", len(rows[a]) - len(keys[a][0]), len(rows[a]) == len(keys[a][0]))
        for b in SPLITS[i + 1:]:
            o = [len(x & y) for x, y in zip(keys[a], keys[b])]
            gate(f"overlap {a}/{b} [exact, digit-masked, carrier skeleton]", o, not any(o))
    held = json.load(open(D / "heldout_en_pl.json"))
    hv, ht = set(held["held_val"]), set(held["held_test"])
    n = {s: [sum(bool({w.lower() for w in LATIN.findall(r["original"])} & h) for r in rows[s]) for h in (hv, ht)] for s in SPLITS}
    gate("rows with held-out English [val words, test words]", n, n["train"] == [0, 0] and n["val"][1] == 0 and n["test"][0] == 0 and n["val"][0] > 0 and n["test"][1] > 0)
    neg = {s: sum(not r["spans"] for r in rows[s]) for s in SPLITS}
    gate("rows without spans", neg, neg["train"] >= 40000)
    em = {s: {x["raw"] for r in rows[s] for x in r["spans"] if x["semiotic_class"] == "EMOJI"} for s in SPLITS}
    gate("distinct emoji", {s: len(v) for s, v in em.items()}, len(em["train"]) >= 150)
    size = {s: len(rows[s]) for s in SPLITS}
    gate("rows", size, 328000 <= size["train"] <= 380000 and 9500 <= size["val"] <= 13500 and 9500 <= size["test"] <= 13500 and size["gold_eval_pl"] == 400)
    tr = {r["id"]: r for r in rows["train"]}
    dis = json.load(open(D / "disagree_pl.json"))["rows"]
    bad = 0
    for i, es in dis.items():
        r = tr.get(i)
        for e in es:
            if not r or r["original"][e["ns"]:e["ne"]] != e["right"] or e["right"] in e["wrong"] or not any((s["start"], s["end"]) == (e["s"], e["e"]) for s in r["spans"]) \
                    or r["original"][e["e"]:e["ns"]] != e["sep"]:
                bad += 1
    gate("disagree table [rows, bad]", [len(dis), bad], bad == 0 and len(dis) > 3000)
    wm = json.load(open(D / "word_morph_pl.json"))
    gate("word_morph [words, bad masks]", [len(wm["words"]), b := sum(len(m) != 4 or not all(m) for m in wm["words"].values())], b == 0 and wm["attrs"] == json.loads(json.dumps(B.tx.WM_ATTRS)))
    res["sha256"] = {f: hashlib.sha256((D / f).read_bytes()).hexdigest() for f in
                     [s + ".jsonl" for s in SPLITS] + ["heldout_en_pl.json", "word_morph_pl.json", "disagree_pl.json"]}
    res["class counts (train)"] = dict(collections.Counter(s["semiotic_class"] for r in rows["train"] for s in r["spans"]).most_common())
    res["case counts (train)"] = dict(collections.Counter(s["case"] for r in rows["train"] for s in r["spans"]).most_common())
    res["source counts"] = {s: dict(collections.Counter(r["source"] for r in rows[s]).most_common()) for s in SPLITS}
    res["ok"] = not fail
    json.dump(res, open(D / "v1_verify.json", "w"), ensure_ascii=False, indent=1)
    print("V1 VERIFY:", "FAIL " + "; ".join(fail) if fail else "OK")
    sys.exit(bool(fail))


if __name__ == "__main__":
    main()
