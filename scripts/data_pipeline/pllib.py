#!/usr/bin/env python3
"""Rows, spans, validation and the slot engine of the Polish v1 data (train data only, nothing runs at inference).

Slot templates (normalizer_pl/scripts/carriers/*.txt) are documented in carriers/README.md.
"""
from __future__ import annotations

import functools
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _p in (str(ROOT), str(Path(__file__).resolve().parent)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import pl_lexicon as L  # noqa: E402
import pl_nouns as P  # noqa: E402
import pl_numerals as N  # noqa: E402
from normalizer.src import taxonomy as tx  # noqa: E402  (pure python, read only)

DATA = ROOT / "data" / "normalizer_pl"
NA4 = ("NA", "NA", "NA", "NA")
NONINFL = {"URL", "EMAIL", "CODE", "DIGITS", "TELEPHONE", "EMOJI", "SYMBOL", "LATIN", "LETTER"}
MAX_NORM = 300
LET = "A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż"
MONTHS = "stycznia lutego marca kwietnia maja czerwca lipca sierpnia września października listopada grudnia".split()


class Seg:
    """One span to be: raw -> norm with its labels."""
    __slots__ = ("raw", "norm", "cls", "mode", "lab", "n", "g")

    def __init__(self, raw, norm, cls, mode, lab=NA4, n=None, g=None):
        self.raw, self.norm, self.cls, self.mode, self.lab, self.n, self.g = raw, norm, cls, mode, lab, n, g


def build(parts: list) -> dict:
    """Literal strings and Segs -> {original, verbalized, spans}. A dotted raw before a final '.' gives its dot away."""
    parts = [x for x in parts if not (isinstance(x, str) and x == "")]
    o, v, spans = "", "", []
    for i, x in enumerate(parts):
        if isinstance(x, str):
            o += x
            v += x
            continue
        raw = x.raw
        nxt = parts[i + 1] if i + 1 < len(parts) else ""
        if raw.endswith(".") and len(raw) > 1 and isinstance(nxt, str) and nxt.startswith("."):
            raw = raw[:-1]
        c, g, nb, an = x.lab
        spans.append({"start": len(o), "end": len(o) + len(raw), "raw": raw, "norm": x.norm, "semiotic_class": x.cls,
                      "reading_mode": x.mode, "case": c, "gender": g, "number": nb, "animacy": an, "morph_alts": {}})
        o += raw
        v += x.norm
    return {"original": o, "verbalized": v, "spans": spans}


def splice(orig: str, spans: list[dict]) -> str:
    for s in sorted(spans, key=lambda x: -x["start"]):
        orig = orig[:s["start"]] + s["norm"] + orig[s["end"]:]
    return orig


# ------------------------------------------------------------------ validation
BRACKETS = re.compile(r"[()\[\]„”“\"«»]")
WIDE_SLASH = re.compile(rf"[{LET}]{{2,}}\s?/\s?[{LET}]{{2,}}")
LEFT_DIGIT = re.compile(r"\d")
NORM_OK = re.compile(r"[a-ząćęłńóśźżA-ZĄĆĘŁŃÓŚŹŻ '’-]*")
SPAN_KEYS = {"start", "end", "raw", "norm", "semiotic_class", "reading_mode", "case", "gender", "number", "animacy", "morph_alts"}
_RATES = set(L.UNITS) | {k.split("/")[0] for k in L.UNITS}


def span_problem(o: str, s: dict) -> str | None:
    raw, norm, cls, mode = s["raw"], s["norm"], s["semiotic_class"], s["reading_mode"]
    if set(s) != SPAN_KEYS:
        return f"span keys {sorted(set(s) ^ SPAN_KEYS)}"
    if cls not in tx.CLASS_INDEX or any(s[a] not in tx.ATTR_INDEX[a] for a in tx.ATTR_NAMES):
        return "enum"
    if o[s["start"]:s["end"]] != raw or s["end"] <= s["start"]:
        return "offset"
    if cls == "PLAIN" or mode == "TRANSLIT_UK":
        return "forbidden tag"
    if raw != raw.strip():
        return "raw has outer space"
    if cls != "SYMBOL" and norm != norm.strip():
        return "norm has outer space"
    if BRACKETS.search(raw):
        return "bracket or quote in span"
    if len(norm) > MAX_NORM:
        return "norm too long"
    if not NORM_OK.fullmatch(norm):
        return f"norm chars {norm!r}"
    if raw == norm:
        return "identity span"
    if cls == "EMOJI":
        if norm or mode != "DROP_DELETE" or re.search(r"\w", re.sub(r"[0-9#*](?=\ufe0f?\u20e3)", "", raw)):
            return "emoji span"
    elif mode == "DROP_DELETE" and norm:
        return "drop with norm"
    elif not norm and cls != "PUNCT":
        return "empty norm"
    m = WIDE_SLASH.search(raw)
    if m and cls not in ("URL", "EMAIL", "CODE", "MATH") and not any(raw.endswith(u) for u in L.UNITS if "/" in u) \
            and "zł/" not in raw:
        return "wide word/word slash span"
    lab = (s["case"], s["gender"], s["number"], s["animacy"])
    if (cls in NONINFL and cls not in ("LATIN", "CODE") or mode == "LETTER_BY_LETTER") and s["animacy"] != "NA":
        return "animacy on a non-inflected span"
    if s["gender"] != "NA" and s["animacy"] == "NA":
        return "animacy NA with a gendered head"
    if s["case"] == "NA" and cls in ("CARDINAL", "ORDINAL", "MONEY", "MEASURE", "PERCENT", "DATE", "TIME", "ROMAN", "FRACTION", "DECIMAL"):
        return f"case NA on {cls} {lab}"
    return None


def row_problem(r: dict) -> str | None:
    o, sp = r["original"], r["spans"]
    if o != o.strip() or not o or "\n" in o or "\t" in o:
        return "outer space / control char"
    for a, b in zip(sp, sp[1:]):
        if a["end"] > b["start"]:
            return "order / overlap"
    for s in sp:
        if (p := span_problem(o, s)):
            return f"{p}: {s['raw']!r} -> {s['norm']!r}"
    if splice(o, sp) != r["verbalized"]:
        return "splice"
    rest, k = "", 0
    for s in sp:
        rest += o[k:s["start"]] + "\u0001"
        k = s["end"]
    rest += o[k:]
    if (p := leftover_problem(rest)):
        return p
    return None


_ABBR_ALT = sorted((re.escape(a) for a in list(L.ABBR_INV) + [k for k in L.ABBR_NOUN if k.endswith(".") and k not in ("s.", "w.", "m.", "r.")]
                    + ["św.", "tys.", "itd", "itp"]), key=len, reverse=True)
LEFT_ABBR = re.compile(rf"(?<![{LET}.])(?:{'|'.join(_ABBR_ALT)})(?![{LET}])")
LEFT_WORD = re.compile(rf"(?<![{LET}-])(?:mln|mld|nr|dr|mgr|płk|wg|zł|kg|km|cm)(?![{LET}])")
_ACR = re.compile(rf"(?<![{LET}])({'|'.join(sorted(map(re.escape, L.ACRONYMS), key=len, reverse=True))})(?![{LET}])")
EMOJI_CH = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\u2300-\u23FF\u200D\uFE0F\u20E3\u2190-\u21FF]")
WORD = re.compile(rf"[{LET}]+(?:['’-][{LET}]+)*")
MULTI_EN = [re.compile(rf"(?<![{LET}]){re.escape(w)}(?![{LET}])") for w in L.EN_SURFACES if re.search(r"[ -]", w)]


def leftover_problem(rest: str) -> str | None:
    """Anything that must have been a span but was left as plain text."""
    if LEFT_DIGIT.search(rest):
        return "digit left outside spans"
    if (m := EMOJI_CH.search(rest)):
        return f"emoji left {m.group()!r}"
    if (m := re.search(r"[%€$£₴@#&§№°²³₂₃₄=+*^~|<>_\\/×]|https?|www", rest)):
        return f"symbol left {m.group()!r}"
    if (m := LEFT_WORD.search(rest)):
        return f"abbreviation left {m.group()!r}"
    if (m := LEFT_ABBR.search(rest)) and not _sentence_final_word(rest, m):
        return f"abbreviation left {m.group()!r}"
    if (m := _ACR.search(rest)):
        return f"acronym left {m.group()!r}"
    for w in WORD.findall(rest):
        for x in {w, w.split("-")[0]}:
            if x in L.EN_SURFACES:
                return f"English word left {w!r}"
    for rx in MULTI_EN:
        if (m := rx.search(rest)):
            return f"English phrase left {m.group()!r}"
    return None


def _sentence_final_word(rest: str, m) -> bool:
    """`... wielki plac ma os.` never happens; only true words that end a sentence are let through (`gen.` etc. are not)."""
    return m.group() in ("im.", "por.", "pow.", "ur.") and re.match(r"\s*($|[A-ZĄĆĘŁŃÓŚŹŻ])", rest[m.end():]) is not None \
        and m.group() in ("im.", "por.")


# ------------------------------------------------------------------ number surface forms
def fmt_int(n: int, rng: random.Random) -> str:
    s = str(n)
    if n < 1000:
        return s
    sp = " "
    r = rng.random()
    if n < 10000:
        if r < 0.80:
            return s
        sp = " " if r < 0.95 else "\u00a0"
    else:
        if r < 0.45:
            return s
        sp = " " if r < 0.80 else "\u00a0" if r < 0.93 else "\u202f" if r < 0.96 or n < 10**6 else "."
    return f"{n:,}".replace(",", sp)


def pick_n(lo: int, hi: int, rng: random.Random) -> int:
    """Numbers over [lo, hi] with extra weight on small ones, on ...1 / ...2-4 compounds and on round numbers."""
    for _ in range(50):
        r = rng.random()
        if r < 0.35 or hi - lo < 12:
            n = rng.randint(lo, hi)
        elif r < 0.70:     # log-uniform
            import math
            n = int(math.exp(rng.uniform(math.log(lo + 1), math.log(hi + 1)))) - 1
        elif r < 0.85:
            n = rng.randint(lo, hi) // 10 * 10 + rng.choice([1, 1, 2, 3, 4])
        elif r < 0.93:
            n = rng.randint(lo, hi) // 100 * 100 + rng.choice([11, 12, 13, 14, 21, 22, 1, 2, 5])
        else:
            m = 10 ** max(1, len(str(hi)) - 2)
            n = rng.randint(lo, hi) // m * m
        if lo <= n <= hi:
            return n
    return rng.randint(lo, hi)


def num_lab(n: int) -> str:
    return "SG" if n == 1 else "PL"


# ------------------------------------------------------------------ segment makers
def s_card(n: int, case: str, nn: P.Noun | None, rng, virile_nom=False, raw=None) -> tuple[Seg, str]:
    """(numeral span, agreeing noun text). Without a noun: bare number (gender and animacy NA)."""
    raw = raw or fmt_int(n, rng)
    if nn is None:
        return Seg(raw, N.cardinal(n, case), "CARDINAL", "CARDINAL", (case, "NA", num_lab(n), "NA"), n, "m3"), ""
    if virile_nom:
        w, slot, mode = N.cardinal(n, "NOM", "m1", True), ("NOM", "PL"), "CARDINAL"
    else:
        w, slot, mode = N.count(n, case, nn.g)
    g, a = nn.labels
    return Seg(raw, w, "CARDINAL", mode, (case, g, "PL" if nn.g == "pt" else num_lab(n), a), n, nn.g), nn.after(slot)


def dec_str(lo: float, hi: float, rng, places=None) -> str:
    k = places if places is not None else rng.choices([1, 2, 3], [0.72, 0.24, 0.04 if hi < 5 else 0.0])[0]
    x = rng.uniform(lo, hi)
    s = f"{x:.{k}f}"
    if places is None and rng.random() < 0.14:
        s = s.split(".")[0] + ".0"
    return s


def s_meas(raw_num: str, unit: str, case: str, rng, sep=None) -> Seg:
    u = L.Unit(unit)
    if sep is None:
        sep = "" if unit in ("°",) else rng.choices([" ", "", "\u00a0"], [0.86, 0.09, 0.05])[0]
        if unit[0].isalpha() and unit.endswith(".") or unit in ("pkt", "str.", "os."):
            sep = " "
        if unit == "°C" and rng.random() < 0.25:
            sep = ""
    g, a = u.labels
    if re.fullmatch(r"[-−+]?\d+[.,]\d+", raw_num):
        norm = N.decimal(raw_num) + " " + u.say("GEN", "SG")
        return Seg(raw_num + sep + unit, norm, "MEASURE", "CARDINAL", (case, g, "SG", a))
    sign = "minus " if raw_num[0] in "-−" else "plus " if raw_num[0] == "+" else ""
    n = int(re.sub(r"\D", "", raw_num))
    w = N.cardinal(n, case, u.g)
    norm = f"{sign}{w} {u.say(*N.noun_slot(n, case, u.g))}"
    return Seg(raw_num + sep + unit, norm, "MEASURE", "CARDINAL", (case, g, num_lab(n), a), n, u.g)


def money_norm(whole: int, cents: int, cur: str, case: str) -> str:
    lem, sub, adj = L.CURRENCIES[cur]
    nn = L.currency_noun(lem)

    def part(k, x, ad=""):
        c, nb = N.noun_slot(k, case, x.g)
        return f"{N.cardinal(k, case, x.g)} {x.form(c, nb)}" + (" " + N.adj_form(ad, c, x.g, nb) if ad else "")
    out = []
    if whole or not cents:
        out.append(part(whole, nn, adj))
    if cents:
        out.append(part(cents, L.currency_noun(sub)))
    return " ".join(out)


def s_money(whole: int, cents: int | None, cur: str, case: str, rng) -> Seg:
    num = fmt_int(whole, rng)
    if cents is not None:
        num += ("," if rng.random() < 0.85 else ".") + f"{cents:02d}"
    pre = cur in "€$£" and rng.random() < (0.5 if cur != "€" else 0.2)
    raw = cur + num if pre else num + (" " if rng.random() < 0.9 or cur.isalpha() else "") + cur
    lem = L.CURRENCIES[cur][0]
    g = "NEUT" if lem == "euro" else "FEM" if lem in ("korona", "hrywna") else "MASC"
    head = whole if whole or not cents else cents
    if not whole and cents:
        g = "MASC"
    return Seg(raw, money_norm(whole, cents or 0, cur, case), "MONEY", "CARDINAL", (case, g, num_lab(head), "INAN"))


def pct_norm(num: str, case: str) -> str:
    if "," in num or "." in num:
        return N.decimal(num) + " procenta"
    sign = "minus " if num[0] in "-−" else "plus " if num[0] == "+" else ""
    n = int(re.sub(r"\D", "", num))
    c, nb = N.noun_slot(n, case, "m3")
    return f"{sign}{N.cardinal(n, case, 'm3')} {P.noun('procent').form(c, nb)}"


def s_pct(num: str, case: str, rng) -> Seg:
    n = 0 if re.search(r"[.,]", num) else int(re.sub(r"\D", "", num))
    nb = "SG" if re.search(r"[.,]", num) or n == 1 else "PL"
    return Seg(num + rng.choices(["%", " %"], [0.85, 0.15])[0], pct_norm(num, case), "PERCENT", "CARDINAL", (case, "MASC", nb, "INAN"))


GLAB = {"m1": ("MASC", "ANIM"), "m2": ("MASC", "ANIM"), "m3": ("MASC", "INAN"), "f": ("FEM", "INAN"), "fa": ("FEM", "ANIM"),
        "n": ("NEUT", "INAN"), "na": ("NEUT", "ANIM"), "pt": ("PLURAL_ONLY", "INAN")}


def s_ord(n: int, case: str, g: str, number="SG", dot=True) -> Seg:
    gl, a = GLAB[g]
    return Seg(f"{n}." if dot else str(n), N.ordinal(n, case, g[0] if g in ("fa", "na") else g, number), "ORDINAL", "ORDINAL",
               (case, gl, "PL" if g == "pt" else number, a), n, g)


def s_year(y: int, case: str, with_r=False, sp=" ") -> Seg:
    raw = f"{y}{sp}r." if with_r else str(y)
    r = " rok" if case in ("NOM", "ACC") else {"DAT": " rokowi", "INS": " rokiem"}.get(case, " roku")
    return Seg(raw, N.year(y, case) + (r if with_r else ""), "DATE", "ORDINAL", (case, "MASC", "SG", "INAN"))


def s_date(d: int, m: int, y: int | None, fmt: str) -> Seg:
    """fmt: dmy 12.09.1683 | dmy0 1.9.1683 | dmyr '12.09.1683 r.' | dM '3 maja' (day only) | dMy '3 maja 2024' | dMyr | iso | dm"""
    day = N.ordinal(d, "GEN", "m3")
    mon = MONTHS[m - 1]
    yy = " " + N.year(y, "GEN") if y and fmt != "dm" else ""
    lab = ("GEN", "MASC", "SG", "INAN")
    raw = {"dmy": f"{d:02d}.{m:02d}.{y}", "dmy0": f"{d}.{m}.{y}", "dmyr": f"{d:02d}.{m:02d}.{y} r.", "dM": f"{d}",
           "dMy": f"{d} {mon} {y}", "dMyr": f"{d} {mon} {y} r.", "iso": f"{y}-{m:02d}-{d:02d}", "dm": f"{d:02d}.{m:02d}",
           "sl": f"{d:02d}/{m:02d}/{y}"}[fmt]
    if fmt == "dM":
        return Seg(raw, day, "DATE", "ORDINAL", lab)
    return Seg(raw, f"{day} {mon}{yy}{' roku' if fmt in ('dmyr', 'dMyr') else ''}", "DATE", "ORDINAL", lab)


def s_time(h: int, mm: str, case: str, sep=":", pad=None) -> Seg:
    raw = f"{h:02d}{sep}{mm}" if pad or pad is None and h < 10 and mm != "" else f"{h}{sep}{mm}" if mm else str(h)
    return Seg(raw, N.clock(h, mm or "00", case), "TIME", "TIME_24H", (case, "FEM", "SG", "INAN"))


_RV = [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"),
       (5, "V"), (4, "IV"), (1, "I")]


def roman(n: int) -> str:
    out = ""
    for v, s in _RV:
        while n >= v:
            out, n = out + s, n - v
    return out


def unroman(s: str) -> int | None:
    if not re.fullmatch(r"[IVXLCDM]+", s):
        return None
    vals = dict(I=1, V=5, X=10, L=50, C=100, D=500, M=1000)
    t = 0
    for a, b in zip(s, s[1:] + "\0"):
        t += -vals[a] if vals[a] < vals.get(b, 0) else vals[a]
    return t if t > 0 and roman(t) == s else None


def s_roman(n: int, case: str, g: str, number="SG") -> Seg:
    gl, a = GLAB[g]
    return Seg(roman(n), N.ordinal(n, case, g[0] if g in ("fa", "na") else g, number), "ROMAN", "ORDINAL", (case, gl, "PL" if g == "pt" else number, a), n)


def s_phone(rng, sos=False) -> Seg:
    k = 1.0 if sos else rng.random()
    if k < 0.35:
        gs = [str(rng.choice([5, 6, 7, 8])) + f"{rng.randint(0, 99):02d}", f"{rng.randint(0, 999):03d}", f"{rng.randint(0, 999):03d}"]
        raw, pre = " ".join(gs) if rng.random() < 0.8 else "-".join(gs), ""
    elif k < 0.6:
        gs = [str(rng.choice([5, 6, 7])) + f"{rng.randint(0, 99):02d}", f"{rng.randint(0, 999):03d}", f"{rng.randint(0, 999):03d}"]
        raw, pre = "+48 " + " ".join(gs), "plus czterdzieści osiem "
    elif k < 0.8:
        gs = [str(rng.choice([12, 22, 32, 42, 58, 61, 71, 81, 85, 91])), f"{rng.randint(100, 999)}", f"{rng.randint(0, 99):02d}", f"{rng.randint(0, 99):02d}"]
        raw, pre = " ".join(gs) if rng.random() < 0.7 else f"({gs[0]}) " + " ".join(gs[1:]), ""
        if raw[0] == "(":
            raw = " ".join(gs)
    elif not sos:
        gs = [rng.choice(["800", "801"]), f"{rng.randint(0, 999):03d}", f"{rng.randint(0, 999):03d}"]
        raw, pre = " ".join(gs), ""
    else:
        gs = [rng.choice(["112", "997", "998", "999", "987", "19115"])]
        raw, pre = gs[0], ""
        if raw == "19115":
            gs, pre = ["19", "115"], ""
    return Seg(raw, pre + " ".join(N.digit_groups(g) for g in gs), "TELEPHONE", "CARDINAL")


TLD = {"pl": "pe el", "com": "kom", "eu": "e u", "org": "org", "net": "net", "info": "info", "gov": "gow", "edu": "edu", "io": "aj oł"}
DOMS = ("firma bank sklep biuro kontakt szkola miasto urzad przychodnia hotel serwis poradnia fundacja muzeum ksiegarnia portal "
        "drukarnia apteka warsztat transport kancelaria redakcja galeria teatr klub radio gazeta dom ogrod zdrowie praca bilety").split()
LOCALS = "kontakt biuro info sekretariat praca rezerwacje pomoc sklep reklamacje zamowienia redakcja recepcja marketing faktury kadry".split()
NAMES = "jan anna piotr maria tomasz ewa marek kasia adam ola pawel magda".split()
SURN = "kowalski nowak lis zielinska mazur krol wrona duda pawlak sikora baran".split()


def say_dom(d: str) -> str:
    ps = d.split(".")
    return " kropka ".join(TLD.get(x, x) if i else x.replace("-", " myślnik ") for i, x in enumerate(ps))


def s_mail(rng) -> Seg:
    loc = rng.choice(LOCALS)
    say = loc
    if rng.random() < 0.4:
        a, b, sep = rng.choice(NAMES), rng.choice(SURN), rng.choice(["."] * 3 + ["_", "-"])
        loc, say = a + sep + b, f"{a} { {'.': 'kropka', '_': 'podkreślenie', '-': 'myślnik'}[sep]} {b}"
    dom = rng.choice(DOMS) + (("-" + rng.choice(DOMS)) if rng.random() < 0.12 else "")
    dom += "." + rng.choices(["pl", "com", "com.pl", "eu", "org", "net", "edu.pl", "gov.pl"], [50, 12, 14, 7, 6, 3, 5, 3])[0]
    return Seg(f"{loc}@{dom}", f"{say} małpa {say_dom(dom)}", "EMAIL", "SYMBOL_VERBAL")


def s_url(rng) -> Seg:
    dom = rng.choice(DOMS) + (("-" + rng.choice(DOMS)) if rng.random() < 0.15 else "")
    dom += "." + rng.choices(["pl", "com", "com.pl", "eu", "org", "gov.pl", "info"], [55, 12, 12, 7, 6, 5, 3])[0]
    raw, say = dom, say_dom(dom)
    if rng.random() < 0.45:
        raw, say = "www." + raw, "wu wu wu kropka " + say
    if rng.random() < 0.2:
        raw, say = "https://" + raw, "ha te te pe es dwukropek ukośnik ukośnik " + say
    if rng.random() < 0.3:
        p = rng.choice("oferta kontakt cennik mapa pomoc regulamin blog kariera bilety".split())
        raw, say = f"{raw}/{p}", f"{say} ukośnik {p}"
    return Seg(raw, say, "URL", "SYMBOL_VERBAL")


def ver_norm(raw: str) -> str:
    return " kropka ".join(N.digit_groups(x) if len(x) > 1 and x[0] == "0" else N.cardinal(int(x)) for x in raw.split("."))


def s_ver(rng, v="") -> Seg:
    k = rng.choices([2, 3, 4], [0.5, 0.42, 0.08])[0]
    raw = ".".join(str(rng.choices([rng.randint(0, 9), rng.randint(10, 40)], [0.8, 0.2])[0]) for _ in range(k))
    if raw.startswith("0.0"):
        raw = "1" + raw[1:]
    v = v or (rng.choice(["v", "V"]) if rng.random() < 0.15 else "")
    return Seg(v + raw, ("wersja " if False else "fau " if v else "") + ver_norm(raw), "CODE", "CARDINAL", ("NOM", "NA", "NA", "NA"))


def s_group(rng) -> Seg:
    raw = f"{rng.randint(1, 9)}.{rng.randint(1, 6)}"
    return Seg(raw, ver_norm(raw), "CODE", "CARDINAL", ("NOM", "NA", "NA", "NA"))


def s_code(rng) -> Seg:
    lets = "".join(rng.choice("ABCDEFGHKLMNPRSTWXZ") for _ in range(rng.choice([1, 1, 2, 3])))
    n = str(rng.choice([rng.randint(1, 99), rng.randint(100, 9999)]))
    sep = rng.choice(["-", "", "/", " "]) if rng.random() < 0.9 else "-"
    if sep == " ":
        sep = "-"
    say_sep = " ukośnik " if sep == "/" else " "
    raw, say = (n + sep + lets, N.cardinal(int(n)) + say_sep + L.spell(lets)) if rng.random() < 0.4 else \
        (lets + sep + n, L.spell(lets) + say_sep + N.cardinal(int(n)))
    if raw in L.ACRONYMS or raw in L.CHEM or raw in L.PM or re.fullmatch(r"\d+[A-Z]{1,2}", raw) and raw.endswith(tuple(L.UNITS)) \
            or re.fullmatch(r"\d+-?h", raw, re.I):
        return s_code(rng)
    return Seg(raw, say, "CODE", "CARDINAL", ("NOM", "NA", "NA", "NA"))


def s_digits(k: int, rng, grouped="") -> Seg:
    raw = str(rng.randint(1, 9)) + "".join(str(rng.randint(0, 9)) for _ in range(k - 1))
    say = N.digits(raw)
    if grouped == "nrb":                              # bank account 2-4-4-4-4-4-4
        raw = raw[:2] + " " + " ".join(raw[i:i + 4] for i in range(2, k, 4))
    elif grouped:
        raw = " ".join(raw[i:i + 4] for i in range(0, k, 4))
    return Seg(raw, say, "DIGITS", "DIGIT_BY_DIGIT")


def s_postal(rng) -> Seg:
    a, b = f"{rng.randint(0, 99):02d}", f"{rng.randint(1, 999):03d}"
    return Seg(f"{a}-{b}", f"{N.digit_groups(a)} {N.digit_groups(b)}", "DIGITS", "DIGIT_BY_DIGIT")


def s_house(rng) -> Seg:
    n, r = rng.randint(1, 160), rng.random()
    if r < 0.55:
        return s_card(n, "NOM", None, rng)[0]
    if r < 0.85:
        m = rng.randint(1, 99)
        return Seg(f"{n}/{m}", f"{N.cardinal(n)} przez {N.cardinal(m)}", "CODE", "CARDINAL", ("NOM", "NA", "NA", "NA"))
    c = rng.choice("ABCD")
    return Seg(f"{n}{c if rng.random() < .7 else c.lower()}", f"{N.cardinal(n)} {L.LETTERS[c]}", "CODE", "CARDINAL", ("NOM", "NA", "NA", "NA"))


def range_norm(a: int, b: int, case: str, prep: bool, g: str = "m3") -> str:
    """NOM / ACC without a preposition: od A do B (GEN); with a governing word: A(case) do B(GEN)."""
    if case in ("NOM", "ACC") and not prep:
        return f"od {N.cardinal(a, 'GEN', g)} do {N.cardinal(b, 'GEN', g)}"
    return f"{N.cardinal(a, case, g)} do {N.cardinal(b, 'GEN', g)}"


def s_abbr(raw: str, case: str, number="SG") -> Seg:
    if raw in L.ABBR_INV:
        return Seg(raw, L.ABBR_INV[raw], "ABBR", "AS_WORD")
    lem, g = L.ABBR_NOUN[raw]
    nn = P.noun(lem, g)
    gl, a = nn.labels
    return Seg(raw, nn.form(case, number), "ABBR", "AS_WORD", (case, gl, number, a))


def s_saint(case: str, g: str, number="SG") -> Seg:
    return Seg("św.", N.adj_form("święty", case, g, number) if number == "SG" else {"GEN": "świętych"}[case], "ABBR", "AS_WORD",
               (case, "MASC" if g == "m1" else "FEM", number, "ANIM"))


def s_acr(raw: str) -> Seg:
    if raw in L.ACRONYMS:
        r, c, m = L.ACRONYMS[raw]
    else:
        b, suf = re.split(r"[-']", raw, maxsplit=1)
        _, c, m = L.ACRONYMS[b]
        r = L.acronym_inflected(b, suf)
    return Seg(raw, r, c, m)


def s_en(surface: str) -> Seg:
    return Seg(surface, L.EN_SURFACES[surface][0], "LATIN", "TRANSLIT_EN")


def s_chem(raw: str) -> Seg:
    if raw in L.PM:
        return Seg(raw, L.PM[raw], "CODE", "LETTER_BY_LETTER")
    return Seg(raw, L.CHEM[raw], "ABBR", "LETTER_BY_LETTER")


SLASH = Seg("/", " ukośnik ", "SYMBOL", "SYMBOL_VERBAL")


# ------------------------------------------------------------------ slot engine
SLOT = re.compile(r"\{([^{}]*)\}|<([^<>~]*)~([^<>~]*)>")


@functools.lru_cache(maxsize=None)
def nouns_of(spec: str) -> tuple:
    out = []
    for x in spec.split(","):
        x = x.strip()
        if x.startswith("@"):
            out += P.category(x[1:])
        elif ":" in x:
            out.append(P.noun(*x.split(":")))
        else:
            out.append(P.noun(x))
    return tuple(out)


def rng_of(s: str) -> tuple[float, float]:
    m = re.fullmatch(r"(-?[\d.]+)-(-?[\d.]+)", s)
    if not m:
        raise ValueError(f"bad range {s!r}")
    return float(m.group(1)), float(m.group(2))


def years_pick(spec: str, rng) -> int:
    lo, hi = (int(x) for x in rng_of(spec)) if spec else (1000, 2099)
    r = rng.random()
    if r < 0.15 and lo <= 2000 <= hi:
        return rng.choice([2000, 2000, 2001, 2010, 2020])
    if r < 0.18 and lo <= 1900 <= hi:
        return 1900
    return rng.randint(lo, hi)


def render(tmpl: str, rng: random.Random, emojis: list[str] | None = None, en_split: str = "train") -> dict:
    """Expand one template into {original, verbalized, spans}; raises ValueError on a malformed slot."""
    parts, pos, verb = [], 0, None
    for m in SLOT.finditer(tmpl):
        parts.append(tmpl[pos:m.start()])
        pos = m.end()
        if m.group(1) is None:
            if verb is None:
                raise ValueError("<a~b> without a NOM number before it")
            parts.append(m.group(2) if verb else m.group(3))
            continue
        segs, v = slot(m.group(1).split("|"), rng, emojis, en_split)
        if v is not None:
            verb = v
        parts += segs
    parts.append(tmpl[pos:])
    if any(isinstance(x, str) and re.search(r"[{}<>|]", x) for x in parts):
        raise ValueError("unbalanced slot")
    return build(parts)


def arg(a: list[str], i: int, default=""):
    return a[i].strip() if len(a) > i and a[i].strip() else default


def slot(a: list[str], rng, emojis, en_split) -> tuple[list, bool | None]:
    k = a[0].strip()
    case = arg(a, 1)
    if k in ("n", "n2", "num", "u", "money", "pct", "ord", "ordpl", "year", "yearr", "time", "hour", "roman", "range", "urange",
             "scale", "frac", "decade", "century", "mrange") and case not in N.CASES:
        raise ValueError(f"case {case!r} in {a}")
    if k == "n":                                      # {n|GEN|@workers|2-30}
        nn = rng.choice(nouns_of(arg(a, 2)))
        lo, hi = rng_of(arg(a, 3, "2-40"))
        n = pick_n(int(lo), int(hi), rng)
        s, w = s_card(n, case, nn, rng)
        return [s, " " + w], (N.verb_plural(n, nn.g) if case == "NOM" else None)
    if k == "n2":                                     # dwaj / trzej / czterej lekarze
        nn = rng.choice([x for x in nouns_of(arg(a, 2)) if x.g == "m1"])
        s, w = s_card(rng.randint(2, 4), "NOM", nn, rng, virile_nom=True)
        return [s, " " + w], True
    if k == "num":
        lo, hi = rng_of(arg(a, 2, "2-9999"))
        return [s_card(pick_n(int(lo), int(hi), rng), case, None, rng)[0]], False if case == "NOM" else None
    if k in ("u", "urange"):
        unit = rng.choice([x.strip() for x in arg(a, 2).split(",")])
        if unit not in L.UNITS and unit not in L.INDECL_UNITS:
            raise ValueError(f"unknown unit {unit!r}")
        lo, hi = rng_of(arg(a, 3, "2-900"))
        if k == "urange":
            x, y = sorted(rng.sample(range(int(lo), int(hi) + 1), 2))
            u = L.Unit(unit)
            prep = "p" in arg(a, 4)
            c, nb = ("GEN", "PL") if case in ("NOM", "ACC") else N.noun_slot(y, case, u.g)
            g, an = u.labels
            return [Seg(f"{x}{rng.choice('–-–')}{y} {unit}", f"{range_norm(x, y, case, prep, u.g)} {u.say(c, nb)}", "MEASURE",
                        "CARDINAL", ("GEN" if not prep and case in ("NOM", "ACC") else case, g, "PL", an))], None
        mode = arg(a, 4, "int")
        if mode == "any":
            mode = rng.choice(["int", "dec"])
        if mode == "int":
            n = pick_n(max(0, int(lo)), int(hi), rng) if lo >= 0 else rng.randint(int(lo), int(hi))
            num = fmt_int(abs(n), rng)
            sg = "-" if n < 0 else ""
        else:
            num = dec_str(lo, hi, rng, 1 if mode == "dec1" else 2 if mode == "dec2" else None)
            if mode == "dec0":
                num = num.split(".")[0] + ".0"
            sg = "-" if num.startswith("-") else ""
            num = num.lstrip("-")
            if float(num) == 0:
                num = "0.5"
            if rng.random() < 0.72:
                num = num.replace(".", ",")
        if sg and rng.random() < 0.3:
            sg = "−"
        if "+" in arg(a, 5) and not sg and rng.random() < 0.5:
            sg = "+"
        s = s_meas(sg + num, unit, case, rng)
        return [s], (N.verb_plural(s.n, s.g) if case == "NOM" and s.n is not None else False if case == "NOM" else None)
    if k == "money":
        cur = rng.choice([x.strip() for x in arg(a, 2, "zł").split(",")])
        lo, hi = rng_of(arg(a, 3, "2-5000"))
        mode = arg(a, 4, "int")
        if mode == "mix":
            mode = rng.choice(["int", "dec"])
        n = pick_n(int(lo), int(hi), rng)
        cents = None
        if mode == "dec" and L.CURRENCIES[cur][1]:
            cents = rng.choice([99, 50, 0, 1, 5, 22, 49, 90, rng.randint(1, 99), rng.randint(1, 99)])
        s = s_money(n, cents, cur, case, rng)
        g = "f" if s.lab[1] == "FEM" else "m3"
        return [s], (N.verb_plural(n, g) if case == "NOM" else None)
    if k == "pct":
        lo, hi = rng_of(arg(a, 2, "2-99"))
        mode = arg(a, 3, "int")
        if mode == "any":
            mode = rng.choice(["int", "dec"])
        num = str(pick_n(int(lo), int(hi), rng)) if mode == "int" else dec_str(lo, hi, rng).replace(".", "," if rng.random() < .8 else ".")
        s = s_pct(num, case, rng)
        return [s], (mode == "int" and N.verb_plural(int(num), "m3") if case == "NOM" else None)
    if k in ("ord", "ordpl"):
        lo, hi = rng_of(arg(a, 3, "1-40"))
        g = arg(a, 2)
        if g not in GLAB:
            raise ValueError(f"gender {g!r}")
        r = rng.random()
        n = rng.randint(int(lo), int(hi)) if r < 0.7 else pick_n(int(lo), int(hi), rng)
        return [s_ord(max(n, 1), case, g, "PL" if k == "ordpl" else "SG")], None
    if k == "decade":                                 # w latach {decade|LOC}
        return [Seg(f"{(d := rng.choice([20, 30, 40, 50, 60, 70, 80, 90]))}.", N.ordinal(d, case, "m3", "PL"), "ORDINAL", "ORDINAL",
                    (case, "MASC", "PL", "INAN"))], None
    if k in ("year", "yearr"):
        return [s_year(years_pick(arg(a, 2), rng), case, k == "yearr", rng.choice([" "] * 9 + ["\u00a0"]))], None
    if k == "date":                                   # {date|dmy|1900-2030}
        fmt = case or "dmy"
        m = rng.randint(1, 12)
        d, y = rng.randint(1, 28 if m == 2 else 30), years_pick(arg(a, 2, "1900-2030"), rng)
        if fmt in ("dMy", "dMyr"):                    # the month word never changes: two spans (guide section 1)
            return [s_date(d, m, None, "dM"), f" {MONTHS[m - 1]} ", s_year(y, "GEN", fmt == "dMyr")], None
        s = s_date(d, m, y, fmt)
        return [s] + ([" " + MONTHS[m - 1]] if fmt == "dM" else []), None
    if k == "time":
        lo, hi = rng_of(arg(a, 2, "0-23"))
        mm = rng.choice(["00", "30", "15", "45", "05", "10", "20", f"{rng.randint(1, 59):02d}", f"{rng.randint(1, 59):02d}"])
        h = rng.randint(int(lo), int(hi))
        return [s_time(h, mm, case, "." if rng.random() < 0.12 and arg(a, 3) != ":" else ":", h < 10 and rng.random() < 0.6)], None
    if k == "hour":
        lo, hi = rng_of(arg(a, 2, "5-23"))
        return [s_time(rng.randint(int(lo), int(hi)), "", case)], None
    if k == "roman":
        g = arg(a, 2, "m3")
        lo, hi = rng_of(arg(a, 3, "1-20"))
        return [s_roman(rng.randint(int(lo), int(hi)), case, g)], None
    if k == "century":                                # w {century|LOC} -> XX w.
        n = rng.choice([rng.randint(9, 21), 19, 20, 18, 21])
        w = P.noun("wiek", "m3").form(case, "SG")
        return [Seg(f"{roman(n)} w.", f"{N.ordinal(n, case, 'm3')} {w}", "ROMAN", "ORDINAL", (case, "MASC", "SG", "INAN"))], None
    if k == "score":
        lo, hi = rng_of(arg(a, 1, "0-6"))
        x, y = rng.randint(int(lo), int(hi)), rng.randint(int(lo), int(hi))
        return [Seg(f"{x}:{y}", N.score(x, y), "SCORE", "SCORE_RATIO", ("NOM", "NA", "NA", "NA"))], None
    if k == "ratio":
        y = rng.choice([2, 3, 4, 5, 10, 20, 50, 100, 200, 500, 1000, 25000, 50000])
        return [Seg(f"1:{fmt_int(y, rng)}", N.score(1, y), "SCORE", "SCORE_RATIO", ("NOM", "NA", "NA", "NA"))], None
    if k == "range":                                  # {range|ACC|@people|2-60|p}
        nn = rng.choice(nouns_of(arg(a, 2)))
        if nn.g in ("col", "pt"):
            raise ValueError("range with collective noun")
        lo, hi = rng_of(arg(a, 3, "2-60"))
        x, y = sorted(rng.sample(range(int(lo), int(hi) + 1), 2))
        c = ("GEN", "PL") if case in ("NOM", "ACC") else N.noun_slot(y, case, nn.g)
        g, an = nn.labels
        return [Seg(f"{x}{rng.choice('–-–')}{y}", range_norm(x, y, case, "p" in arg(a, 4), nn.g), "RANGE", "CARDINAL",
                    ("GEN" if "p" not in arg(a, 4) and case in ("NOM", "ACC") else case, g, "PL", an)), " " + nn.form(*c)], False if case == "NOM" else None
    if k == "scale":                                  # {scale|GEN|@people|tys.,mln|2-90}
        sc = rng.choice(arg(a, 3, "tys.").split(","))
        lo, hi = rng_of(arg(a, 4, "2-90"))
        spec = arg(a, 2)
        cur = spec if spec in L.CURRENCIES else None
        mult = L.SCALES[sc]
        sg, pl = N._SCALE[mult]
        if arg(a, 5) == "dec":
            num = dec_str(lo, hi, rng, 1).replace(".", ",")
            head, nb, n = f"{N.decimal(num)} {sg['GEN']}", "SG", 5
        else:
            n = pick_n(int(lo), int(hi), rng)
            num, nb = str(n), num_lab(n)
            head = N.cardinal(n * mult, case) if n > 1 else "jeden".replace("jeden", N.cardinal(1, case)) + " " + sg[case]
        vb = False if case == "NOM" else None          # dwa tysiące osób przyszło
        if cur:
            lem, _, adj = L.CURRENCIES[cur]
            w = L.currency_noun(lem).form("GEN", "PL") + (" " + N.adj_form(adj, "GEN", "m3", "PL") if adj else "")
            return [Seg(f"{num} {sc} {cur}", f"{head} {w}", "MONEY", "CARDINAL", (case, "MASC", nb, "INAN"))], vb
        nn = rng.choice(nouns_of(spec))
        return [Seg(f"{num} {sc}", head, "CARDINAL", "CARDINAL", (case, "MASC", nb, "INAN")), " " + nn.form("GEN", "PL")], vb
    if k == "frac":
        x, y = rng.choice([(1, 2), (1, 2), (3, 4), (3, 4), (1, 4), (1, 3), (2, 3), (1, 5), (2, 5), (3, 5), (1, 8), (3, 8), (5, 8), (1, 10)])
        sym = {(1, 2): "½", (3, 4): "¾", (1, 4): "¼"}.get((x, y))
        raw = sym if sym and rng.random() < 0.2 else f"{x}/{y}"
        return [Seg(raw, N.fraction(x, y, case), "FRACTION", "DEFAULT", (case, "FEM", num_lab(x), "INAN"))], None
    if k == "mrange":                                 # years: w latach {mrange|LOC|1900-2020}
        lo, hi = rng_of(arg(a, 2, "1900-2024"))
        x = rng.randint(int(lo), int(hi) - 1)
        y = min(int(hi), x + rng.choice([1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20, 30]))
        return [Seg(f"{x}{rng.choice('–-–')}{y}", f"od {N.year(x, 'GEN')} do {N.year(y, 'GEN')}", "DATE", "ORDINAL",
                    ("GEN", "MASC", "SG", "INAN"))], None
    if k == "trange":                                 # w godzinach {trange}
        x, y = sorted(rng.sample(range(6, 23), 2))
        full = rng.random() < 0.6
        mm = [rng.choice(["00", "30", "00", "15"]) for _ in range(2)] if full else ["", ""]
        t = [s_time(h, m, "GEN", ":", False) for h, m in zip((x, y), mm)]
        return [Seg(f"{t[0].raw}{rng.choice('–-–')}{t[1].raw}", f"od {t[0].norm} do {t[1].norm}", "TIME", "TIME_24H", t[0].lab)], None
    if k == "sym":
        raw = arg(a, 1)
        say = {"&": "i", "+": "plus", "=": "równa się", "§": "paragraf", "№": "numer"}[raw]
        return [Seg(raw, say, "SYMBOL", "SYMBOL_VERBAL")], None
    simple = {"phone": s_phone, "mail": s_mail, "url": s_url, "ver": s_ver, "group": s_group, "code": s_code, "postal": s_postal,
              "house": s_house}
    if k == "sos":                                    # emergency / city line: 112, 997, 19115
        return [s_phone(rng, sos=True)], None
    if k in simple:
        return [simple[k](rng)], None
    if k == "digits":
        return [s_digits(int(arg(a, 1, "8")), rng, arg(a, 2))], None
    if k == "chem":
        return [s_chem(rng.choice([x.strip() for x in arg(a, 1, "CO₂,CO2").split(",")]))], None
    if k == "abbr":                                   # {abbr|ul.|LOC}
        raw = arg(a, 1)                               # masculine oblique forms are also written with a dot: do dr. Nowaka
        if raw in ("dr", "mgr", "nr") and arg(a, 2) not in ("", "NOM") and not (raw == "nr" and arg(a, 2) == "ACC") and rng.random() < 0.4:
            raw += "."
        return [s_abbr(raw, arg(a, 2), arg(a, 3, "SG"))], None
    if k == "tzw":                                    # {tzw|GEN|f}; third field m1 m3 f n or pl|gender
        g = arg(a, 2, "m3")
        nb, g = ("PL", arg(a, 3, "m3")) if g == "pl" else ("SG", g)
        lab = {"m1": ("MASC", "ANIM"), "m3": ("MASC", "INAN"), "f": ("FEM", "INAN"), "n": ("NEUT", "INAN")}[g]
        return [Seg("tzw.", "tak " + N.adj_form("zwany", case, g, nb), "ABBR", "AS_WORD", (case, lab[0], nb, lab[1]))], None
    if k == "sw":                                     # {sw|GEN|m1}
        return [s_saint(case, arg(a, 2, "m1"))], None
    if k == "acr":
        return [s_acr(rng.choice([x.strip() for x in arg(a, 1).split(",")]))], None
    if k == "en":                                     # {en|podcast,newsletter|GEN|PL}
        c, nb = arg(a, 2, "NOM"), arg(a, 3, "SG")
        ls = [L.EN[x.strip()] for x in arg(a, 1).split(",")]
        ls = [e for e in ls if (e.split == en_split if en_split != "train" else e.split == "train")] or \
            [e for e in ls if e.split == "train"]
        if not ls:
            raise LookupError("held-out lemma only")
        e = rng.choice(ls)
        f = e.forms()
        if (c, nb) not in f:
            raise ValueError(f"no form {e.lemma} {c} {nb}")
        w, s = f[(c, nb)]
        return [Seg(w, s, "LATIN", "TRANSLIT_EN")], None
    if k == "e":
        return [Seg(rng.choice(emojis or ["🙂"]), "", "EMOJI", "DROP_DELETE")], None
    if k == "/":
        return [SLASH], None
    raise ValueError(f"unknown slot {k!r}")


# ------------------------------------------------------------------ all licensed readings of a numeric raw (LLM row checker)
_G = ("m1", "m3", "f", "n")


def int_of(s: str) -> int | None:
    t = re.sub(r"[ \u00a0\u202f]", "", s)
    if re.fullmatch(r"\d{1,3}(\.\d{3}){2,}", t):
        t = t.replace(".", "")
    return int(t) if t.isdigit() and int(t) <= N.MAX_N else None


def readings(raw: str, cls: str) -> dict[str, set[str]] | None:
    """{norm: cases} licensed for this raw and class, or None when the shape has no closed list (then only word checks apply)."""
    out: dict[str, set[str]] = {}

    def add(norm, case):
        out.setdefault(norm, set()).add(case)
    r = raw.strip()
    if cls == "CARDINAL":
        n = int_of(r)
        m = re.fullmatch(r"(\d[\d ,\u00a0]*) ?(tys\.?|mln|mld|bln)", r)
        for c in N.CASES:
            if n is not None:
                for g in N.SUBG[:5] + ("pt",):
                    add(N.cardinal(n, c, g), c)
                if n in (2, 3, 4):
                    add(N.cardinal(n, "NOM", "m1", True), "NOM")
                if N.takes_collective(n):
                    add(N.collective(n, c), c)
            elif m:
                sc = L.SCALES.get(m.group(2)) or 1000
                x = m.group(1).replace(" ", "").replace("\u00a0", "")
                if "," in x:
                    add(f"{N.decimal(x)} {N._SCALE[sc][0]['GEN']}", c)
                else:
                    add(N.cardinal(int(x) * sc, c), c)
                    if int(x) == 1:
                        add(f"{N.cardinal(1, c)} {N._SCALE[sc][0][c]}", c)
        return out or None
    if cls in ("ORDINAL", "ROMAN"):
        m = re.fullmatch(r"(\d+)\.?", r)
        n = int(m.group(1)) if m else unroman(r) if re.fullmatch(r"[IVXLCDM]+", r) else None
        w = re.fullmatch(r"([IVXLCDM]+) (?:w\.?|wieku?)", r)
        if w and (k := unroman(w.group(1))):
            for c in N.CASES:
                add(f"{N.ordinal(k, c)} {P.noun('wiek', 'm3').form(c)}", c)
            return out
        if not n or n >= 10**9:
            return None
        for c in N.CASES:
            for nb in ("SG", "PL"):
                for g in ("m1", "m3", "f", "n"):
                    add(N.ordinal(n, c, g, nb), c)
            if cls == "ROMAN":
                add(N.cardinal(n, c), c)
        return out
    if cls == "DATE":
        m = re.fullmatch(r"(\d{3,4})( ?r\.?| ?roku?)?", r)
        if m:
            for c in N.CASES:
                s = s_year(int(m.group(1)), c, bool(m.group(2)))
                add(s.norm, c)
            return out
        m = re.fullmatch(r"(\d{1,2})", r)
        if m and 1 <= int(r) <= 31:
            for c in N.CASES:
                add(N.ordinal(int(r), c), c)
            return out
        m = re.fullmatch(r"(\d{1,2})[./-](\d{1,2})[./-](\d{4})( ?r\.?)?", r)
        if m and 1 <= int(m.group(2)) <= 12 and 1 <= int(m.group(1)) <= 31:
            d, mo, y = (int(m.group(i)) for i in (1, 2, 3))
            for c in N.CASES:
                add(f"{N.ordinal(d, c)} {MONTHS[mo - 1]} {N.year(y, 'GEN')}{' roku' if m.group(4) else ''}", c)
            return out
        m = re.fullmatch(rf"(\d{{1,2}}) ({'|'.join(MONTHS)})(?: (\d{{4}}))?( ?r\.?)?", r)
        if m:
            for c in N.CASES:
                add(f"{N.ordinal(int(m.group(1)), c)} {m.group(2)}" + (f" {N.year(int(m.group(3)), 'GEN')}" if m.group(3) else "")
                    + (" roku" if m.group(4) else ""), c)
            return out
        m = re.fullmatch(r"(\d{3,4}) ?[-–—] ?(\d{3,4})", r)
        if m:
            add(f"od {N.year(int(m.group(1)), 'GEN')} do {N.year(int(m.group(2)), 'GEN')}", "GEN")
            return out
        m = re.fullmatch(r"(\d0)\.?", r)
        return None
    if cls == "TIME":
        m = re.fullmatch(r"(\d{1,2})(?:[:.](\d{2}))?", r)
        if m and int(m.group(1)) <= 24:
            for c in N.CASES:
                add(N.clock(int(m.group(1)), m.group(2) or "00", c), c)
            return out
        return None
    if cls == "PERCENT":
        m = re.fullmatch(r"([-−+]?\d[\d ]*(?:[.,]\d+)?) ?%", r)
        if m:
            for c in N.CASES:
                add(pct_norm(m.group(1).replace(" ", ""), c), c)
            return out
        return None
    if cls == "DECIMAL":
        if re.fullmatch(r"[-−+]?\d[\d \u00a0]*[.,]\d+", r):
            for c in N.CASES:
                add(N.decimal(r), c)
            return out
        return None
    if cls == "MEASURE":
        m = re.fullmatch(r"([-−+]?\d[\d \u00a0\u202f]*(?:[.,]\d+)?)[ \u00a0]?(\D.*)", r)
        if not m:
            return None
        unit = m.group(2)
        unit = unit if unit in L.UNITS or unit in L.INDECL_UNITS else unit + "." if unit + "." in L.UNITS else None
        if not unit:
            return None
        for c in N.CASES:
            add(s_meas(re.sub(r"[ \u00a0\u202f]", "", m.group(1)), unit, c, random.Random(0), " ").norm, c)
        return out
    if cls == "MONEY":
        cur = "|".join(sorted(map(re.escape, L.CURRENCIES), key=len, reverse=True))
        m = re.fullmatch(rf"(?:({cur}) ?)?(\d[\d \u00a0\u202f.]*?)(?:[.,](\d{{2}}))?[ \u00a0]?(?:({cur}))?", r)
        if not m or not (m.group(1) or m.group(4)) or (n := int_of(m.group(2))) is None:
            m2 = re.fullmatch(rf"(\d[\d ,]*) (tys\.?|mln|mld|bln) ({cur})", r)
            if not m2:
                return None
            lem, _, adj = L.CURRENCIES[m2.group(3)]
            w = L.currency_noun(lem).form("GEN", "PL") + (" " + N.adj_form(adj, "GEN", "m3", "PL") if adj else "")
            for nrm, cs in (readings(f"{m2.group(1)} {m2.group(2)}", "CARDINAL") or {}).items():
                for c in cs:
                    add(f"{nrm} {w}", c)
            return out
        if int(m.group(3) or 0) and not L.CURRENCIES[m.group(1) or m.group(4)][1]:
            return None                               # no subunit in the lexicon (CHF, CZK, JPY)
        for c in N.CASES:
            add(money_norm(n, int(m.group(3) or 0), m.group(1) or m.group(4), c), c)
        return out
    if cls == "SCORE":
        m = re.fullmatch(r"(\d+) ?: ?(\d+)", r)
        if m:
            add(N.score(int(m.group(1)), int(m.group(2))), "NOM")
            return out
    return None
