#!/usr/bin/env python3
"""synthetic + real annotated + LLM rows + clean negatives -> train / val / test with leak control; writes heldout_en_pl.json.

Units of assignment: synthetic = template (already split), real and clean = source document, LLM synthesis = row. Then rows of
train that share an exact text, a digit-masked text or an outside-span skeleton with val / test / gold are dropped, likewise
val / test rows that collide with gold (and test with val), every row that copies a probe (35 bake-off sentences, brief
examples), and every train row with a held-out English lemma.
"""
from __future__ import annotations

import collections
import hashlib
import json
import random
import re

import pllib as B
from clean_filter import cap_filter, clean_problem

D = B.DATA
SCHEMA = ("id", "split", "source", "original", "verbalized", "spans")
LATIN = re.compile(r"[A-Za-z]+")
BRIEF_PROBES = ["Brakuje 21 pracowników na 2 zmianach.", "Dziś jest wtorek. 1531. dzień", "Dziś jest wtorek. 24 osoby", "Poziom CO₂ sięgnął 1284 ppm",
                "Czujnik przekroczył 1284", "Nie przekracza 3052 zł", "Wyłączenie prądu za 30 min na 3 godziny do 20."]


def h(s: str) -> int:
    return int(hashlib.md5(s.encode()).hexdigest(), 16) % 1000


def mask(t: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"\d+", "0", t.lower())).strip(" .!?")


def skel(r: dict) -> str | None:
    """Text outside the spans; None when too short to identify a carrier."""
    o, k, out = r["original"], 0, ""
    for s in r["spans"]:
        out += o[k:s["start"]] + "§"
        k = s["end"]
    out += o[k:]
    out = re.sub(r"\s+", " ", out.lower()).strip(" .!?")
    return out if len(re.findall(rf"[{B.LET}]+", out)) >= 3 else None


def load(name: str) -> list[dict]:
    p = D / name
    return [json.loads(x) for x in open(p, encoding="utf-8")] if p.exists() else []


def main():
    held = B.L.held_words()
    json.dump({**held, "lemmas_val": sorted(B.L.HELD_VAL), "lemmas_test": sorted(B.L.HELD_TEST),
               "train_lemmas": sorted(e.lemma for e in B.L.EN.values() if e.split == "train")},
              open(D / "heldout_en_pl.json", "w"), ensure_ascii=False, indent=1)
    hv, ht = set(held["held_val"]), set(held["held_test"])
    gold = load("gold_eval_pl.jsonl")
    probes = [json.loads(x)["original"] for x in open(B.ROOT / "normalizer_pl" / "bakeoff_cases.jsonl", encoding="utf-8")] + BRIEF_PROBES
    pm = {mask(p) for p in probes}
    pfrag = [m for m in pm if len(m.split()) >= 4]
    rows = {"train": [], "val": [], "test": []}
    st = collections.Counter()
    second = set(json.loads((D / "second_drop.json").read_text())) if (D / "second_drop.json").exists() else set()

    def put(split, src, r, rid=None):
        rows[split].append({"id": rid, "split": split, "source": src, "original": r["original"], "verbalized": r["verbalized"], "spans": r["spans"]})
    for r in load("synthetic.jsonl"):
        put(r["split"], r["source"], r, r["id"])
    for name, src, a, b in (("real_annotated.jsonl", None, 60, 120), ("llm_synthetic.jsonl", None, 60, 120)):
        for r in load(name):
            if r["original"] in second:
                st["second annotation disagrees"] += 1
                continue
            k = h("pl1" + (r.get("doc") or r["original"]))
            put("val" if k < a else "test" if k < b else "train", r["source"], r)
    clean = [r for r in load("clean_negatives.jsonl") if not (clean_problem(r["text"]) and [st.update(["clean negatives filtered"])])]
    for r in cap_filter(clean):
        k = h("pl1" + r["doc"])
        put("val" if k < 34 else "test" if k < 68 else "train", f"clean_{r['kind']}", {"original": r["text"], "verbalized": r["text"], "spans": []})
    # held-out English words
    for s in rows:
        keep = []
        for r in rows[s]:
            w = {x.lower() for x in LATIN.findall(r["original"])}
            v, t = bool(w & hv), bool(w & ht)
            if (v or t) and (s == "train" or (s == "val" and t) or (s == "test" and v)):
                st[f"{s}: held-out word"] += 1
                continue
            if B.row_problem(r):
                st[f"{s}: invalid"] += 1
                continue
            keep.append(r)
        rows[s] = keep
    # leak control: gold > test > val > train
    ex, mk, sk = set(), set(pm), set()
    for r in gold:
        ex.add(r["original"]), mk.add(mask(r["original"]))
        if (q := skel(r)):
            sk.add(q)
    for s in ("test", "val", "train"):
        out, my_ex, my_mk, my_sk = [], set(), set(), set()
        for r in rows[s]:
            t, m, q = r["original"], mask(r["original"]), skel(r)
            why = "exact" if t in ex else "duplicate" if t in my_ex else "masked" if m in mk else "skeleton" if r["spans"] and q in sk else \
                "probe" if any(p in m for p in pfrag) else None
            if why:
                st[f"{s}: {why}"] += 1
                continue
            my_ex.add(t), my_mk.add(m)
            if r["spans"] and q:
                my_sk.add(q)
            out.append(r)
        ex |= my_ex
        mk |= my_mk
        sk |= my_sk
        rows[s] = out
    rng = random.Random(17)
    for s, rs in rows.items():
        n = collections.Counter()
        for r in rs:
            if not r["id"]:
                n[r["source"]] += 1
                r["id"] = f"pl_{r['source']}_{s[:2]}{n[r['source']]:06d}"
        rng.shuffle(rs)
        with open(D / f"{s}.jsonl", "w", encoding="utf-8") as f:
            for r in rs:
                f.write(json.dumps({k: r[k] for k in SCHEMA}, ensure_ascii=False) + "\n")
        print(s, len(rs), dict(collections.Counter(r["source"] for r in rs).most_common()))
    print("dropped", dict(st))


if __name__ == "__main__":
    main()
