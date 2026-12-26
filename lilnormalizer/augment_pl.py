#!/usr/bin/env python3
"""Polish (`pl`) train-time-only WordMorphPL and AugmenterPL.

Drop-in replacements for `normalizer.src.data.WordMorph` and
`normalizer.src.augment.Augmenter` when training Polish (`lilnormalizer-pl`),
leaving `normalizer/` (`uk`) 100% untouched.

Nothing here runs at inference time.
"""
from __future__ import annotations

import collections
import json
import random
import re
import sys
from pathlib import Path

from . import taxonomy as tx
from .augment import _State, check_row, splice

PL_LET = "A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż"
WM_WORD_PL = re.compile(rf"[{PL_LET}]+")
_WM_NEIGHBOUR_PL = re.compile(r"[0-9]")


def wm_key_pl(word: str) -> str:
    return re.sub(r"[’ʼ`]", "'", word.lower())


class WordMorphPL:
    """Per-word morfeusz2 targets (`data/normalizer_pl/word_morph_pl.json`)."""

    def __init__(self, words: dict[str, list[int]]):
        self.words = words

    @classmethod
    def load(cls, path: str) -> "WordMorphPL":
        with open(path, encoding="utf-8") as f:
            d = json.load(f)
        assert d["attrs"] == {k: list(v) for k, v in tx.WM_ATTRS.items()}, "word_morph_pl attrs mismatch"
        return cls(d["words"])

    def targets(self, text: str, offs: list[int]) -> list[tuple[int, list[int]]]:
        """(last token of each known Polish word, its 4 bitmasks). Words touching a digit are skipped."""
        if not self.words:
            return []
        last_tok = {}
        for t, c in enumerate(offs):
            last_tok[c] = t
        out = []
        n = len(text)
        for m in WM_WORD_PL.finditer(text):
            a, b = m.span()
            if (a > 0 and _WM_NEIGHBOUR_PL.match(text[a - 1])) or (b < n and _WM_NEIGHBOUR_PL.match(text[b])):
                continue
            masks = self.words.get(wm_key_pl(m.group()))
            if masks is None or (b - 1) not in last_tok:
                continue
            out.append((last_tok[b - 1], masks))
        return out


# ------------------------------------------------------------------ Polish-safe online augmenter
P_DEFAULT_PL = {
    "noun": 0.25,
    "times": 0.40,
    "super": 0.40,
    "temp": 0.35,
    "decimal": 0.30,
    "range": 0.30,
    "paren": 0.12,
    "currency": 0.20,
}

PAREN_SKIP = {"EMOJI", "PUNCT", "ELONGATION"}
_PAREN_BEFORE = re.compile(r"\s")
_PAREN_AFTER = re.compile(r"[\s.,;:!?]")
_WORD_LEFT = re.compile(rf"([{PL_LET}0-9'’.-]+) $")
_WORD_RIGHT = re.compile(rf"^ ([{PL_LET}0-9'’-]+)")

TIMES_CLASSES = {"MEASURE", "MATH"}
SUPER_CLASSES = {"MEASURE", "MONEY", "ABBR", "SYMBOL"}
DECIMAL_CLASSES = {"DECIMAL", "MEASURE", "PERCENT", "MONEY"}
RANGE_CLASSES = {"RANGE", "DATE", "TIME", "MONEY", "MEASURE", "PERCENT"}

_DECIMAL_NORM_PL = re.compile(r"(?<![a-ząćęłńóśźż])(przecinek|grosz[a-ząćęłńóśźż]*|cent[a-ząćęłńóśźż]*)", re.I)
_RANGE_NORM_PL = re.compile(r"^od | do ", re.I)
_RANGE_SEP = re.compile(r"(?<=[\d%°])(\s?)(…|–|—|-{1,2}|\.{2,3})(\s?)(?=[-−+]?[$€£]?\d)")
_TEMP_PL = re.compile(r"(\s?)°\s?C(?![A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż])")
_SUPER_PL = re.compile(rf"(?<=[{PL_LET}])([²³])")
_TIMES_PL = re.compile(r"(?<=[\d)])(\s*)×(\s*)(?=\d)")

_CUR_SUFFIX_PL = [
    (re.compile(r"(\s?)zł\.?$"), "złot", "PLN"),
    (re.compile(r"(\s?)€$"), "euro", "EUR"),
    (re.compile(r"(\s?)\$$"), "dolar", "USD"),
    (re.compile(r"(\s?)£$"), "funt", "GBP"),
]
_CUR_PREFIX_PL = [
    (re.compile(r"^\$\s?(\d[\d\s\u00a0\u202f.,]*\d|\d)$"), "dolar", "USD"),
    (re.compile(r"^€\s?(\d[\d\s\u00a0\u202f.,]*\d|\d)$"), "euro", "EUR"),
    (re.compile(r"^£\s?(\d[\d\s\u00a0\u202f.,]*\d|\d)$"), "funt", "GBP"),
]


class AugmenterPL:
    """Polish-safe online train-row augmenter (no Cyrillic leakage, no Ukrainian apostrophes)."""

    def __init__(self, disagree: dict | None = None, p: dict | None = None, typography: bool = True, **_kw):
        self.disagree = disagree or {}
        self.p = dict(P_DEFAULT_PL)
        if p:
            for k, v in p.items():
                if k in self.p:
                    self.p[k] = v
        self.typography = typography
        self.stats: collections.Counter = collections.Counter()

    @classmethod
    def from_files(cls, disagree_path: str | None, **kw) -> "AugmenterPL":
        dis = None
        if disagree_path:
            with open(disagree_path, encoding="utf-8") as f:
                dis = json.load(f)["rows"]
        return cls(dis, **kw)

    def __call__(self, row: dict, rng: random.Random | None = None) -> dict:
        rng = rng or random
        if row.get("split") != "train":
            self.stats["skip_not_train"] += 1
            return row
        st = _State(row)
        changed = []
        ents = self.disagree.get(row["id"])
        if ents and self._nouns(st, ents, rng):
            changed.append("noun")
        if self.typography:
            changed += self._typography(st, rng)
            if st.spans and rng.random() < self.p["paren"] and self._paren(st, rng):
                changed.append("paren")
        if not changed:
            return row
        out = dict(row, original=st.orig, verbalized=st.verb, spans=st.spans, augmented=changed)
        if not check_row(out):
            self.stats["invariant_fail"] += 1
            return row
        for c in changed:
            self.stats[c] += 1
        self.stats["rows_changed"] += 1
        return out

    def _nouns(self, st: _State, ents: list[dict], rng) -> bool:
        done = False
        for e in sorted(ents, key=lambda x: -x["s"]):
            if rng.random() >= self.p["noun"]:
                continue
            i = next((k for k, s in enumerate(st.spans) if s["start"] == e["s"] and s["end"] == e["e"]), None)
            if i is None or st.orig[e["e"]:e["ns"]] != e["sep"] or st.orig[e["ns"]:e["ne"]] != e["right"]:
                self.stats["noun_stale"] += 1
                continue
            if i + 1 < len(st.spans) and st.spans[i + 1]["start"] < e["ne"]:
                continue
            s = st.spans[i]
            wrong = rng.choice(e["wrong"])
            st.set_raw(i, s["raw"] + e["sep"] + wrong, s["norm"] + e["sep"] + e["right"], new_end_in_orig=e["ne"])
            done = True
        return done

    def _paren(self, st: _State, rng) -> bool:
        spans, o = st.spans, st.orig
        cands = [i for i, s in enumerate(spans) if s["semiotic_class"] not in PAREN_SKIP
                 and s["raw"].strip() == s["raw"] and not re.search(r"[()]", s["raw"])]
        if not cands:
            return False
        i = rng.choice(cands)
        a, b = spans[i]["start"], spans[i]["end"]
        r = rng.random()
        if not re.match(r"^\s*([.,;:!?—–-]|$)", o[b:]) and not (r >= 0.2 and re.match(r"^ [^\s]+\s*([.,;:!?—–-]|$)", o[b:])):
            r = 1.0
        if r < 0.2 and (m := _WORD_LEFT.search(o[:a])) and not any(s["end"] > m.start() and s["start"] < a for s in spans):
            a = m.start(1)
        elif r < 0.4 and (m := _WORD_RIGHT.search(o[b:])) and not any(s["start"] < b + m.end() and s["end"] > b for s in spans):
            b = b + m.end(1)
        if (a > 0 and not _PAREN_BEFORE.match(o[a - 1])) or (b < len(o) and not _PAREN_AFTER.match(o[b])):
            return False
        if any(s["start"] < a < s["end"] or s["start"] < b < s["end"] for s in spans):
            return False
        st.orig = o[:a] + "(" + o[a:b] + ")" + o[b:]
        for s in spans:
            if s["start"] >= b:
                s["start"] += 2
                s["end"] += 2
            elif s["start"] >= a:
                s["start"] += 1
                s["end"] += 1
        st.verb = splice(st.orig, spans)
        return True

    def _typography(self, st: _State, rng) -> list[str]:
        done = []
        p = self.p
        for i in range(len(st.spans)):
            s = st.spans[i]
            cls, raw, norm = s["semiotic_class"], s["raw"], s["norm"]
            nl = norm.lower()
            dotted = False
            if cls in TIMES_CLASSES and _TIMES_PL.search(raw) and rng.random() < p["times"]:
                sym = rng.choice(["x", "X"] + (["*"] if cls == "MATH" else []))
                toggle = rng.random() < 0.3

                def times(m):
                    l, r = m.group(1), m.group(2)
                    if toggle:
                        l = r = "" if (l or r) else " "
                    return l + sym + r
                raw = _TIMES_PL.sub(times, raw)
                done.append("times")
            if cls in SUPER_CLASSES and _SUPER_PL.search(raw) and rng.random() < p["super"]:
                caret = rng.random() < 0.25
                raw = _SUPER_PL.sub(lambda m: ("^" if caret else "") + ("2" if m.group(1) == "²" else "3"), raw)
                done.append("super")
            if cls == "MEASURE" and ("stopni" in nl or "stopie" in nl or "celsjusz" in nl) and _TEMP_PL.search(raw) and rng.random() < p["temp"]:
                def temp(m):
                    sp0 = m.group(1)
                    return rng.choice([" C", " oC", sp0 + "℃", "C"])
                raw = _TEMP_PL.sub(temp, raw, count=1)
                done.append("temp")
            if (cls in DECIMAL_CLASSES and re.search(r"\d,\d", raw) and not re.search(r"\d\.\d", raw)
                    and _DECIMAL_NORM_PL.search(nl) and rng.random() < p["decimal"]):
                raw = re.sub(r"(?<=\d),(?=\d)", ".", raw)
                dotted = True
                done.append("decimal")
            if (cls in RANGE_CLASSES and not dotted and "–" not in norm and "—" not in norm
                    and _RANGE_NORM_PL.search(nl) and not (cls == "DATE" and re.search(r"\d\.\d", raw))):
                ms = list(_RANGE_SEP.finditer(raw))
                if len(ms) == 1 and rng.random() < p["range"]:
                    m = ms[0]
                    neg = raw[m.end():m.end() + 1] in "-−"
                    opts = ["...", "..", "…"] if neg else ["...", "..", "--", "-", "…", "–"]
                    opts = [o for o in opts if o != m.group(2)]
                    raw = raw[:m.start(2)] + rng.choice(opts) + raw[m.end(2):]
                    done.append("range")
            if cls == "MONEY" and rng.random() < p["currency"]:
                new = None
                for rx, stem, code in _CUR_SUFFIX_PL:
                    if (m := rx.search(raw)) and stem in nl and not re.search(r"[$€£]|zł", raw[:m.start()]):
                        new = raw[:m.start()] + " " + code
                        break
                else:
                    for rx, stem, code in _CUR_PREFIX_PL:
                        if (m := rx.match(raw)) and stem in nl:
                            new = m.group(1) + " " + code
                            break
                if new:
                    raw = new
                    done.append("currency")
            if raw != s["raw"]:
                st.set_raw(i, raw)
        return done
