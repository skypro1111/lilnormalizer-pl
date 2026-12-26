#!/usr/bin/env python3
"""data/normalizer_pl/word_morph_pl.json and disagree_pl.json from train.jsonl (morfeusz2; formats of build_v3_tables.py).

word_morph_pl: {"attrs": taxonomy.WM_ATTRS, "words": {lowercased word: [upos, case, gender, number] bitmasks}}: the union of
all SGJP readings of every word outside spans (plus the wrong forms of the disagreement table). Unknown words are left out.
disagree_pl: {"rows": {row_id: [{s, e, ns, ne, sep, right, wrong, n, case, lemma}]}}: a CARDINAL digit span followed by an
agreeing noun, and the noun forms that disagree with it. Rules:
  * main cardinals only (no COLLECTIVE, no plurale tantum, no m1 after 2-4: `2 lekarze` / `2 lekarzy` are both lawful);
  * syn_gen_acc and LLM contrast rows stay out (the noun case there is the signal);
  * wrong forms are plural (NOM PL or GEN PL) and never lawful under another reading of the same digits: for every case the left
    context allows (the slot's own; both cases of a two-case preposition: `z 3 koszulek`, `na 5 stołów`; GEN after a noun:
    `podwyżki 30 spawaczy`) the cardinal form and the singular (ordinal without a dot: `po 3 operacji`) are removed.
"""
from __future__ import annotations

import collections
import json
import re

import pllib as B
from llm_parse import _M

tx = B.tx
UPOS = {"subst": "NOUN", "depr": "NOUN", "ger": "NOUN", "adj": "ADJ", "adja": "ADJ", "adjp": "ADJ", "adjc": "ADJ", "ppas": "ADJ", "pact": "ADJ",
        "fin": "VERB", "praet": "VERB", "impt": "VERB", "imps": "VERB", "inf": "VERB", "pcon": "VERB", "pant": "VERB", "bedzie": "VERB",
        "aglt": "VERB", "winien": "VERB", "pred": "VERB", "cond": "VERB", "prep": "PREP"}
CASE = {v: k for k, v in B.P._MC.items()} | {"voc": "VOC"}
GEN = {"m1": "MASC", "m2": "MASC", "m3": "MASC", "f": "FEM", "n": "NEUT"}
WORD = re.compile(rf"[{B.LET}]+")


def wm_key(w: str) -> str:
    return re.sub(r"[’ʼ`]", "'", w.lower())


def readings(word: str):
    a = [x[2] for x in _M.analyse(word) if x[2][2] != "ign"]
    return a or [x[2] for x in _M.analyse(word[:1].upper() + word[1:]) if x[2][2] != "ign"]


def word_masks(word: str) -> list[int] | None:
    rs = readings(word)
    if not rs:
        return None
    acc = {k: set() for k in tx.WM_NAMES}
    for _, _, tag, _, quals in rs:
        if len(rs) > 1 and any(q.startswith("daw") for q in quals):
            continue
        p = tag.split(":")
        acc["upos"].add(UPOS.get(p[0], "OTHER"))
        c = g = n = {"NA"}
        for f in p[1:]:
            v = set(f.split("."))
            if v <= set(CASE):
                c = {CASE[x] for x in v}
            elif v <= set(GEN):
                g = {GEN[x] for x in v}
            elif v <= {"sg", "pl"}:
                n = {x.upper() for x in v}
        if p[-1] == "pt":
            g = {"PLURAL_ONLY"}
        for k, v in (("case", c), ("gender", g), ("number", n)):
            acc[k] |= v
    if not acc["upos"]:
        return None
    return [sum(1 << tx.WM_ATTRS[k].index(v) for v in acc[k]) for k in tx.WM_NAMES]


INT_RAW = re.compile(r"\d{1,3}(?:[ \u00a0\u202f]\d{3})+|\d+")
AFTER = re.compile(r" ([a-ząćęłńóśźż]+)(?![A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż0-9'’-])")
SKIP_SRC = {"syn_gen_acc", "llm_syn_opus"}


def noun_lexeme(word: str, n: int, case: str, norm: str, gender: str, anim: str):
    """The single noun lexeme that agrees with the numeral in this slot -> (lemma, sub-gender, forms) or None."""
    fits = {}
    for _, lid, tag, _, quals in (x[2] for x in _M.analyse(word) if x[2][2] != "ign"):
        p = tag.split(":")
        if p[0] != "subst" or len(p) < 4 or p[-1] in ("pt", "col") or any(q.startswith(("daw", "rzad")) for q in quals):
            continue
        for g in p[3].split("."):
            if {"m1": "MASC", "m2": "MASC", "m3": "MASC"}.get(g, GEN[g]) != gender or (g in ("m1", "m2")) != (anim == "ANIM") and gender == "MASC":
                continue
            c, nb = B.N.noun_slot(n, case, g)
            if nb.lower() in p[1].split(".") and B.P._MC[c] in p[2].split(".") and B.N.cardinal(n, case, g) == norm:
                fits[(lid.split(":")[0], g)] = lid
    if len(fits) != 1:
        return None
    (lem, g), _ = next(iter(fits.items()))
    try:
        return B.P.noun(lem, g)
    except KeyError:
        return None


TWO_CASE = {**dict.fromkeys(("z", "ze"), ("GEN", "INS", "ACC")), **dict.fromkeys(("na", "w", "we", "o", "po"), ("LOC", "ACC")),
            **dict.fromkeys(("nad", "pod", "przed", "za", "między", "pomiędzy", "poza"), ("INS", "ACC"))}


MEASURE_NEG = re.compile(r"(?i)(?<!\w)nie (?:\w*waż|\w*mierz|\w*trwa|\w*wyn(?:osi|ios)|\w*koszt|przejech|przebieg|przeszed|przeszł|\w*czeka)\w*(?: (?:nawet|jeszcze|aż|już))?\s*$")
SKIP_LEMMA = {"dioptria", "procent", "okular"}


def allowed_cases(left: str, case: str) -> set[str]:
    prev = re.findall(rf"[{B.LET}]+|[^\s{B.LET}]", left)[-2:]
    out = {case, "NOM", "ACC"} if case in ("NOM", "ACC") else {case}
    for w in prev:
        out |= set(TWO_CASE.get(w.lower(), ()))
    if prev and any(t.split(":")[0] in ("subst", "ger", "depr") for _, _, t, _, _ in readings(prev[-1]) ) and prev[-1].lower() not in TWO_CASE:
        out.add("GEN")
    if case == "GEN" and re.search(r"(?i)(?<!\w)(?:około|ok\.)\s*$", left):       # adverbial `około dwa akry` is tolerated
        out |= {"NOM", "ACC"}
    if re.search(r"(?i)(?<!\w)(?:po)?między [\d ]+ (?:a|i)\s*$", left):
        out |= {"INS", "ACC"}
    if case == "GEN" and MEASURE_NEG.search(left):                               # `nie waży nawet dwa kilogramy`
        out |= {"NOM", "ACC"}
    if re.search(r"(?:%|procent)\s+\w+\s+i\s*$", left):                         # `47% (strzałów i 3 karnych)`
        out.add("GEN")
    return out


def entry(r: dict, k: int) -> dict | None:
    s = r["spans"][k]
    if s["semiotic_class"] != "CARDINAL" or s["reading_mode"] != "CARDINAL" or not INT_RAW.fullmatch(s["raw"]) or s["case"] == "NA":
        return None
    m = AFTER.match(r["original"], s["end"])
    if not m or (k + 1 < len(r["spans"]) and r["spans"][k + 1]["start"] < m.end()):
        return None
    n = B.int_of(s["raw"])
    if not n:
        return None
    word, case = m.group(1), s["case"]
    nn = noun_lexeme(word, n, case, s["norm"], s["gender"], s["animacy"])
    if nn is None or nn.lemma in SKIP_LEMMA or nn.g == "m1" and (2 <= n <= 4 or n % 10 in (2, 3, 4)):
        return None
    slot = B.N.noun_slot(n, case, nn.g)
    if nn.form(*slot) != word:
        return None

    def surf(c, nb):
        return set(nn.variants.get((c, nb), [])) | {nn.form(c, nb)}
    ok = surf(*slot)
    if case in ("NOM", "ACC"):
        wrong = surf("GEN", "PL") | surf("NOM", "PL") if n == 1 else surf("GEN", "PL") if slot[0] == "NOM" else surf("NOM", "PL")
    else:
        wrong = surf("GEN", "PL") | surf("NOM", "PL")
    for c in allowed_cases(r["original"][: s["start"]], case):
        ok |= surf(*B.N.noun_slot(n, c, nn.g)) | surf(c, "SG")
    wrong = sorted(w for w in wrong - ok - surf("NOM", "SG") - surf("ACC", "SG") if re.fullmatch(r"[a-ząćęłńóśźż]+", w))
    if n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14) and case in ("NOM", "ACC"):      # `zatrudnił 2 położnych` = a virile homograph
        wrong = [w for w in wrong if not any(t.startswith("subst:pl:") and "m1" in t.split(":")[3].split(".") and {"gen", "acc"} & set(t.split(":")[2].split("."))
                                             for _, _, t, _, _ in readings(w))]
    if "lata" in wrong and re.search(r"(?i)doży\w+ (?:\w+ )?$", r["original"][: s["start"]]):   # `dożył 12. lata`
        wrong.remove("lata")
    if not wrong:
        return None
    return {"s": s["start"], "e": s["end"], "ns": m.start(1), "ne": m.end(1), "sep": " ", "right": word, "wrong": wrong, "n": n, "case": case,
            "lemma": nn.lemma}


def outside_words(r: dict):
    o, k = r["original"], 0
    for s in r["spans"] + [{"start": len(o), "end": len(o)}]:
        yield from WORD.findall(o[k:s["start"]])
        k = s["end"]


def main():
    rows = [json.loads(x) for x in open(B.DATA / "train.jsonl", encoding="utf-8")]
    evalset = {json.loads(x)["original"] for f in ("val", "test", "gold_eval_pl") for x in open(B.DATA / f"{f}.jsonl", encoding="utf-8")}
    words, table, st = collections.Counter(), {}, collections.Counter()
    for r in rows:
        for w in outside_words(r):
            words[wm_key(w)] += 1
        if r["source"] in SKIP_SRC:
            continue
        es = []
        for k in range(len(r["spans"])):
            if (e := entry(r, k)):
                e["wrong"] = [w for w in e["wrong"] if r["original"][:e["ns"]] + w + r["original"][e["ne"]:] not in evalset]
                if e["wrong"]:
                    es.append(e)
                    st["case " + e["case"]] += 1
        if es:
            table[r["id"]] = es
    for es in table.values():
        for e in es:
            for w in e["wrong"]:
                words.setdefault(w, 0)
    cache = {w: m for w in words if (m := word_masks(w))}
    unk = sum(c for w, c in words.items() if w not in cache)
    json.dump({"attrs": tx.WM_ATTRS, "words": cache}, open(B.DATA / "word_morph_pl.json", "w"), ensure_ascii=False, separators=(",", ":"))
    json.dump({"rows": table}, open(B.DATA / "disagree_pl.json", "w"), ensure_ascii=False, separators=(",", ":"))
    print({"word types": len(words), "cached": len(cache), "token coverage": round(1 - unk / sum(words.values()), 5), "disagree rows": len(table),
           "pairs": sum(map(len, table.values())), "lemmas": len({e["lemma"] for es in table.values() for e in es}), **st})


if __name__ == "__main__":
    main()
