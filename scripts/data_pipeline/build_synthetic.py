#!/usr/bin/env python3
"""carriers/*.txt -> data/normalizer_pl/synthetic.jsonl. A template belongs to exactly one split (4% val, 4% test)."""
from __future__ import annotations

import collections
import hashlib
import json
import multiprocessing as mp
import random
import re
from pathlib import Path

import pl_emoji
import pllib as B
from lint_carriers import skeleton

CAR = Path(__file__).resolve().parent / "carriers"
# bucket -> (train rows, val rows = test rows)
PLAN = {"cardinals": (28000, 620), "gen_acc": (24000, 620), "collective": (16000, 540), "ordinals_dates": (28000, 620),
        "clock": (21000, 580), "units": (32000, 720), "money_pct": (23000, 580), "abbr_contact": (17500, 480), "acronyms": (10500, 320),
        "english": (15000, 160), "en_heldout": (0, 520), "multispan": (27000, 560), "hygiene": (21000, 580), "sos": (250, 0)}
KEYCAP = 65                     # rows per digit-masked sentence
PAIRS = {"train": 62000, "val": 1700, "test": 1700}
PAIR_FIRST = {"acronyms": 6, "english": 6, "hygiene": 3, "collective": 3, "sos": 1, "abbr_contact": 2}   # short buckets lead
N_PAIR_JOBS = 6


def split_of(bucket: str, i: int, t: str) -> str:
    if bucket == "sos":
        return "train"
    h = int(hashlib.md5(("pl1|" + skeleton(t)).encode()).hexdigest(), 16) % 1000
    return "val" if h < 55 else "test" if h < 110 else "train"


def templates(bucket: str) -> list[tuple[str, str]]:
    out, held = [], None
    for i, t in enumerate((CAR / f"{bucket}.txt").read_text(encoding="utf-8").split("\n")):
        t = t.strip()
        if t.startswith("#"):
            held = "val" if t.lower().startswith("# val") else "test" if t.lower().startswith("# test") else held
            continue
        if t:
            out.append((t, held if bucket == "en_heldout" else split_of(bucket, i, t)))
    return out


def gen(bucket: str) -> tuple[list[dict], dict]:
    rng = random.Random("pl-v1-" + bucket)
    rows, st = [], collections.Counter()
    ts = templates(bucket)
    for split, want in zip(("train", "val", "test"), (PLAN[bucket][0], PLAN[bucket][1], PLAN[bucket][1])):
        tt = [t for t, s in ts if s == split]
        if not tt or not want:
            continue
        # templates with several slots have more room; every template gets at least a base share
        w = [min(3.0, 1 + 0.5 * (len(re.findall(r"\{", t)) - 1)) for t in tt]
        tot, seen, key = sum(w), set(), collections.Counter()
        for t, wi in zip(tt, w):
            quota = max(1, round(want * wi / tot))
            tid = hashlib.md5(t.encode()).hexdigest()[:8]
            tries = made = 0
            while made < quota and tries < quota * 6:
                tries += 1
                r = B.render(t, rng, pl_emoji.pool(split, rng), split)
                p = B.row_problem(r)
                if p:
                    st["invalid " + p[:40]] += 1
                    continue
                k = re.sub(r"\d", "0", r["original"])
                if r["original"] in seen or key[k] >= KEYCAP:
                    continue
                seen.add(r["original"])
                key[k] += 1
                made += 1
                rows.append({"split": split, "source": "syn_" + bucket, "tid": f"{bucket}:{tid}", **r})
            st["short templates"] += made < quota
    st["templates"] = len(ts)
    return rows, dict(st)


def gen_pairs(job: int) -> list[dict]:
    """Two unrelated sentences of one split in one row: sentence boundaries, long inputs, more acronym / English contexts."""
    rng = random.Random(f"pl-v1-pair-{job}")
    by = collections.defaultdict(list)
    for b in PLAN:
        for t, s in templates(b):
            by[(s, b)].append(t)
    rows = []
    for split, want in PAIRS.items():
        bs = [b for b in PLAN if by[(split, b)]]
        w1 = [PAIR_FIRST.get(b, 1) if b != "en_heldout" else 2 for b in bs]
        use, made, seen = collections.Counter(), 0, set()
        while made < want // N_PAIR_JOBS:
            b1, b2 = rng.choices(bs, w1)[0], rng.choice(bs)
            t1, t2 = rng.choice(by[(split, b1)]), rng.choice(by[(split, b2)])
            if t1 == t2 or t1[-1] not in ".!?" or use[t1] > 110:
                continue
            em = pl_emoji.pool(split, rng)
            r = B.render(t1 + " " + t2, rng, em, split)
            if len(r["original"]) > 330 or r["original"] in seen or B.row_problem(r):
                continue
            use[t1] += 1
            seen.add(r["original"])
            made += 1
            h = "+".join(hashlib.md5(t.encode()).hexdigest()[:8] for t in (t1, t2))
            rows.append({"split": split, "source": "syn_pair", "tid": f"{b1}+{b2}:{h}", **r})
    return rows


def main():
    with mp.get_context("fork").Pool(7) as pool:
        a = pool.map_async(gen, PLAN, chunksize=1)
        b = pool.map_async(gen_pairs, range(N_PAIR_JOBS), chunksize=1)
        res = dict(zip(PLAN, a.get()))
        res["pair"] = ([r for x in b.get() for r in x], {})
    n = collections.Counter()
    with open(B.DATA / "synthetic.jsonl", "w", encoding="utf-8") as f:
        for b, (rows, st) in res.items():
            c = collections.Counter(r["split"] for r in rows)
            print(f"{b:16s} {dict(c)} {st}")
            for r in rows:
                n[(b, r["split"])] += 1
                f.write(json.dumps({"id": f"pl_syn_{b}_{r['split'][:2]}{n[(b, r['split'])]:06d}", **r}, ensure_ascii=False) + "\n")
    print({s: sum(v for (_, x), v in n.items() if x == s) for s in ("train", "val", "test")})


if __name__ == "__main__":
    main()
