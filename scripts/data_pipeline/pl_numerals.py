#!/usr/bin/env python3
"""Polish numeral engine (train-data generation only; never used at inference).

Sub-genders: m1 (virile), m2 (animal), m3 (inanimate), f, n, col (neuter with collective numerals: dziecko),
pt (plurale tantum: drzwi). Cases: NOM GEN DAT ACC INS LOC. Integers 0 .. 999 999 999 999 999.

Fixed variants (LABELING_GUIDE_PL.md): dwóch (not dwu), dwóm, dwiema (FEM INS), INS of 100-900 = stu / dwustu /
pięciuset, INS of 5-90 = pięcioma / dwudziestoma, `jeden` indeclinable in every compound, thousands decline as nouns.
"""
from __future__ import annotations

CASES = ("NOM", "GEN", "DAT", "ACC", "INS", "LOC")
SUBG = ("m1", "m2", "m3", "f", "n", "col", "pt")
MAX_N = 999_999_999_999_999

_ONE = {  # nom gen dat acc ins loc
    "m1": "jeden jednego jednemu jednego jednym jednym", "m2": "jeden jednego jednemu jednego jednym jednym",
    "m3": "jeden jednego jednemu jeden jednym jednym", "f": "jedna jednej jednej jedną jedną jednej",
    "n": "jedno jednego jednemu jedno jednym jednym", "pt": "jedne jednych jednym jedne jednymi jednych"}
_ONE["col"] = _ONE["n"]
_ONE = {g: dict(zip(CASES, v.split())) for g, v in _ONE.items()}

_LOW = {5: ("pięć", "pięciu", "pięcioma"), 6: ("sześć", "sześciu", "sześcioma"), 7: ("siedem", "siedmiu", "siedmioma"),
        8: ("osiem", "ośmiu", "ośmioma"), 9: ("dziewięć", "dziewięciu", "dziewięcioma"),
        10: ("dziesięć", "dziesięciu", "dziesięcioma"), 11: ("jedenaście", "jedenastu", "jedenastoma"),
        12: ("dwanaście", "dwunastu", "dwunastoma"), 13: ("trzynaście", "trzynastu", "trzynastoma"),
        14: ("czternaście", "czternastu", "czternastoma"), 15: ("piętnaście", "piętnastu", "piętnastoma"),
        16: ("szesnaście", "szesnastu", "szesnastoma"), 17: ("siedemnaście", "siedemnastu", "siedemnastoma"),
        18: ("osiemnaście", "osiemnastu", "osiemnastoma"), 19: ("dziewiętnaście", "dziewiętnastu", "dziewiętnastoma"),
        20: ("dwadzieścia", "dwudziestu", "dwudziestoma"), 30: ("trzydzieści", "trzydziestu", "trzydziestoma"),
        40: ("czterdzieści", "czterdziestu", "czterdziestoma"),
        50: ("pięćdziesiąt", "pięćdziesięciu", "pięćdziesięcioma"),
        60: ("sześćdziesiąt", "sześćdziesięciu", "sześćdziesięcioma"),
        70: ("siedemdziesiąt", "siedemdziesięciu", "siedemdziesięcioma"),
        80: ("osiemdziesiąt", "osiemdziesięciu", "osiemdziesięcioma"),
        90: ("dziewięćdziesiąt", "dziewięćdziesięciu", "dziewięćdziesięcioma")}
_HUND = {1: ("sto", "stu"), 2: ("dwieście", "dwustu"), 3: ("trzysta", "trzystu"), 4: ("czterysta", "czterystu"),
         5: ("pięćset", "pięciuset"), 6: ("sześćset", "sześciuset"), 7: ("siedemset", "siedmiuset"),
         8: ("osiemset", "ośmiuset"), 9: ("dziewięćset", "dziewięciuset")}
_SCALE = {  # sg by case, pl by case
    1000: ("tysiąc tysiąca tysiącowi tysiąc tysiącem tysiącu", "tysiące tysięcy tysiącom tysiące tysiącami tysiącach"),
    10**6: ("milion miliona milionowi milion milionem milionie",
            "miliony milionów milionom miliony milionami milionach"),
    10**9: ("miliard miliarda miliardowi miliard miliardem miliardzie",
            "miliardy miliardów miliardom miliardy miliardami miliardach"),
    10**12: ("bilion biliona bilionowi bilion bilionem bilionie",
             "biliony bilionów bilionom biliony bilionami bilionach")}
_SCALE = {k: tuple(dict(zip(CASES, x.split())) for x in v) for k, v in _SCALE.items()}
_ZERO = dict(zip(CASES, "zero zera zeru zero zerem zerze".split()))


def _small(n: int, case: str, g: str, virile_nom: bool) -> list[str]:
    """Words of 1..999 inside a compound (a final 1 is always `jeden`)."""
    out = []
    direct = case in ("NOM", "ACC") and g != "m1"
    h, r = divmod(n, 100)
    if h:
        out.append(_HUND[h][0 if direct else 1])
    if r >= 20:
        w = _LOW[r // 10 * 10]
        out.append(w[0] if direct else w[2] if case == "INS" else w[1])
        r %= 10
    if r == 0:
        return out
    if r == 1:
        out.append("jeden")
    elif r == 2:
        if case == "NOM" and virile_nom:
            out.append("dwaj")
        elif direct:
            out.append("dwie" if g == "f" else "dwa")
        else:
            out.append({"DAT": "dwóm", "INS": "dwiema" if g == "f" else "dwoma"}.get(case, "dwóch"))
    elif r in (3, 4):
        stem = "trz" if r == 3 else "czter"
        if case == "NOM" and virile_nom:
            out.append(stem + "ej")
        elif direct:
            out.append("trzy" if r == 3 else "cztery")
        else:
            out.append(stem + {"DAT": "em", "INS": "ema"}.get(case, "ech"))
    else:
        w = _LOW[r]
        out.append(w[0] if direct else w[2] if case == "INS" else w[1])
    return out


def cardinal(n: int, case: str = "NOM", g: str = "m3", virile_nom: bool = False) -> str:
    """Main cardinal. `virile_nom` = the dwaj/trzej/czterej series (only n = 2, 3, 4, NOM, m1)."""
    assert 0 <= n <= MAX_N and case in CASES and g in SUBG, (n, case, g)
    if virile_nom:
        assert n in (2, 3, 4) and g == "m1" and case == "NOM"
    if n == 0:
        return _ZERO[case]
    if n == 1:
        return _ONE[g][case]
    out, rest = [], n
    for s in (10**12, 10**9, 10**6, 1000):
        k, rest = divmod(rest, s)
        if not k:
            continue
        sg, pl = _SCALE[s]
        if k == 1:
            out.append(sg[case])
            continue
        out += _small(k, case, "m3", False)
        if case in ("NOM", "ACC"):
            out.append(pl["NOM"] if _few(k) else pl["GEN"])
        else:
            out.append(pl[case])
    if rest:
        out += _small(rest, case, g, virile_nom)
    return " ".join(out)


def _few(n: int) -> bool:
    """2-4, 22-24, ... (not 12-14): agreeing NOM PL noun."""
    return n % 10 in (2, 3, 4) and n % 100 not in (12, 13, 14)


def noun_slot(n: int, case: str, g: str = "m3", virile_nom: bool = False) -> tuple[str, str]:
    """(case, number) of the counted noun after cardinal(n, case, g)."""
    if n == 1:
        return case, "PL" if g == "pt" else "SG"
    if n == 0 or (n >= 1000 and n % 1000 == 0):
        return "GEN", "PL"
    if case not in ("NOM", "ACC"):
        return case, "PL"
    if virile_nom:
        return "NOM", "PL"
    if g == "m1":
        return "GEN", "PL"
    return ("NOM" if _few(n) else "GEN"), "PL"


def verb_plural(n: int, g: str, virile_nom: bool = False) -> bool:
    """True when a NOM subject `n + noun` takes a plural verb (2-4 non-virile, dwaj-series)."""
    return virile_nom or (g not in ("m1", "col", "pt") and _few(n))


# ------------------------------------------------------------------ collectives
_COLL = {2: "dwoj", 3: "troj", 4: "czwor", 5: "pięcior", 6: "sześcior", 7: "siedmior", 8: "ośmior", 9: "dziewięcior",
         10: "dziesięcior", 11: "jedenaścior", 12: "dwanaścior", 13: "trzynaścior", 14: "czternaścior",
         15: "piętnaścior", 16: "szesnaścior", 17: "siedemnaścior", 18: "osiemnaścior", 19: "dziewiętnaścior",
         20: "dwadzieścior", 30: "trzydzieścior", 40: "czterdzieścior", 50: "pięćdziesięcior",
         60: "sześćdziesięcior", 70: "siedemdziesięcior", 80: "osiemdziesięcior", 90: "dziewięćdziesięcior"}


def takes_collective(n: int) -> bool:
    r = n % 100
    return r >= 2 and (r % 10 != 1 or r == 11)


def _coll_word(k: int, case: str) -> str:
    return _COLL[k] + {"NOM": "e" if k in (2, 3) else "o", "ACC": "e" if k in (2, 3) else "o", "GEN": "ga",
                       "DAT": "gu", "LOC": "gu", "INS": "giem"}[case]


def collective(n: int, case: str = "NOM") -> str:
    """dwoje, dwieście czternaścioro, dwadzieścioro troje -> `dwadzieścia troje` (only the last word is collective)."""
    assert takes_collective(n), n
    r = n % 100
    last = r if r <= 20 or r % 10 == 0 else r % 10
    head = cardinal(n - last, case, "n") + " " if n > last else ""
    return head + _coll_word(last, case)


def collective_noun_slot(case: str) -> tuple[str, str]:
    return ("GEN" if case in ("NOM", "ACC", "GEN", "INS") else case), "PL"


def count(n: int, case: str, g: str) -> tuple[str, tuple[str, str], str]:
    """(numeral, noun slot, reading mode) with the collective series for col / pt nouns."""
    if g in ("col", "pt") and takes_collective(n):
        return collective(n, case), collective_noun_slot(case), "COLLECTIVE"
    return cardinal(n, case, g), noun_slot(n, case, g), "CARDINAL"


# ------------------------------------------------------------------ ordinals
_ORD = {1: "pierwszy", 2: "drugi", 3: "trzeci", 4: "czwarty", 5: "piąty", 6: "szósty", 7: "siódmy", 8: "ósmy",
        9: "dziewiąty", 10: "dziesiąty", 11: "jedenasty", 12: "dwunasty", 13: "trzynasty", 14: "czternasty",
        15: "piętnasty", 16: "szesnasty", 17: "siedemnasty", 18: "osiemnasty", 19: "dziewiętnasty", 20: "dwudziesty",
        30: "trzydziesty", 40: "czterdziesty", 50: "pięćdziesiąty", 60: "sześćdziesiąty", 70: "siedemdziesiąty",
        80: "osiemdziesiąty", 90: "dziewięćdziesiąty"}
_ORD_H = {1: "setny", 2: "dwusetny", 3: "trzechsetny", 4: "czterechsetny", 5: "pięćsetny", 6: "sześćsetny",
          7: "siedemsetny", 8: "osiemsetny", 9: "dziewięćsetny"}
_PRE = {2: "dwu", 3: "trzy", 4: "cztero", 5: "pięcio", 6: "sześcio", 7: "siedmio", 8: "ośmio", 9: "dziewięcio",
        10: "dziesięcio", 11: "jedenasto", 12: "dwunasto", 13: "trzynasto", 14: "czternasto", 15: "piętnasto",
        16: "szesnasto", 17: "siedemnasto", 18: "osiemnasto", 19: "dziewiętnasto", 20: "dwudziesto", 30: "trzydziesto",
        40: "czterdziesto", 50: "pięćdziesięcio", 60: "sześćdziesięcio", 70: "siedemdziesięcio",
        80: "osiemdziesięcio", 90: "dziewięćdziesięcio"}
_PRE_H = {1: "stu", 2: "dwustu", 3: "trzystu", 4: "czterystu", 5: "pięciuset", 6: "sześciuset", 7: "siedmiuset",
          8: "ośmiuset", 9: "dziewięciuset"}
_M1PL = {"drugi": "drudzy", "trzeci": "trzeci", "pierwszy": "pierwsi", "ósmy": "óśmi"}


def adj_form(lemma: str, case: str, g: str, number: str = "SG") -> str:
    """Declines an ordinal adjective lemma ending in -y / -i."""
    stem, soft = lemma[:-1], lemma[-1] == "i"
    if lemma == "trzeci":
        stem = "trzeci"
    i = "i" if soft and lemma != "trzeci" else ""      # drug-i-ego, but drug-a, drug-ą
    y = "" if lemma == "trzeci" else "i" if soft else "y"
    if number == "PL" or g == "pt":
        if case == "NOM":
            if g != "m1":
                return stem + i + "e"
            if lemma in _M1PL:
                return _M1PL[lemma]
            for a, b in (("sty", "ści"), ("ty", "ci"), ("my", "mi"), ("ny", "ni"), ("wy", "wi")):
                if lemma.endswith(a):
                    return lemma[: -len(a)] + b
            raise ValueError(lemma)
        if case == "ACC":
            return stem + (y + "ch" if g == "m1" else i + "e")
        return stem + y + {"GEN": "ch", "LOC": "ch", "DAT": "m", "INS": "mi"}[case]
    if g == "f":
        return stem + {"NOM": "a", "ACC": "ą", "INS": "ą"}.get(case, i + "ej")
    if case == "GEN" or (case == "ACC" and g in ("m1", "m2")):
        return stem + i + "ego"
    if case == "DAT":
        return stem + i + "emu"
    if case in ("INS", "LOC"):
        return stem + y + "m"
    return stem + i + "e" if g in ("n", "col") else lemma


def _thousand_prefix(k: int) -> str:
    if k == 1:
        return ""
    out = ""
    h, r = divmod(k, 100)
    if h:
        out += _PRE_H[h]
    if r in _PRE:
        return out + _PRE[r]
    if r == 0:
        return out
    if r == 1:
        return out + "jedno"
    t, u = r // 10 * 10, r % 10
    return out + _PRE[t] + ("jedno" if u == 1 else _PRE[u])


def ordinal_parts(n: int) -> tuple[str, list[str]]:
    """(uninflected cardinal prefix, inflected adjective lemmas)."""
    assert 1 <= n < 10**9
    r = n % 100
    if r:
        head = cardinal(n - r) if n > r else ""
        return head, [_ORD[r]] if r in _ORD else [_ORD[r // 10 * 10], _ORD[r % 10]]
    if n % 1000:
        h = n % 1000
        return (cardinal(n - h) if n > h else ""), [_ORD_H[h // 100]]
    if n % 10**6:
        k = n % 10**6 // 1000
        head = cardinal(n - k * 1000) if n > k * 1000 else ""
        return head, [_thousand_prefix(k) + "tysięczny"]
    return "", [_thousand_prefix(n // 10**6) + "milionowy"]


def ordinal(n: int, case: str = "NOM", g: str = "m3", number: str = "SG") -> str:
    if n == 0:
        return adj_form("zerowy", case, g, number)
    head, adjs = ordinal_parts(n)
    return " ".join(([head] if head else []) + [adj_form(a, case, g, number) for a in adjs])


def year(y: int, case: str = "NOM") -> str:
    """2024 LOC -> dwa tysiące dwudziestym czwartym; 2000 LOC -> dwutysięcznym; 1998 -> tysiąc dziewięćset ..."""
    return ordinal(y, case, "m3")


# ------------------------------------------------------------------ decimals, fractions, clock
def frac_digits(d: str) -> str:
    """Digits after the comma: leading zeros are spoken; up to 3 significant digits as a cardinal, else one by one."""
    z = len(d) - len(d.lstrip("0"))
    rest = d[z:]
    out = ["zero"] * z
    if rest:
        out += [cardinal(int(rest))] if len(rest) <= 3 else [cardinal(int(c)) for c in rest]
    return " ".join(out)


def decimal(raw: str) -> str:
    """'1013,2' / '-3.5' -> invariable nominative reading with `przecinek`."""
    s = raw.replace("\u00a0", "").replace("\u202f", "").replace(" ", "")
    sign = ""
    if s[0] in "-−–+":
        sign, s = ("plus " if s[0] == "+" else "minus "), s[1:]
    a, b = s.replace(".", ",").split(",")
    return f"{sign}{cardinal(int(a))} przecinek {frac_digits(b)}"


def fraction(a: int, b: int, case: str = "NOM") -> str:
    """1/2 -> jedna druga, 3/4 ACC -> trzy czwarte, 5/8 -> pięć ósmych."""
    num = cardinal(a, case, "f")
    c, nb = noun_slot(a, case, "f")
    return f"{num} {ordinal(b, c, 'f', nb)}"


def minutes(mm: str) -> str:
    """Invariable; feminine 2 (minuty): 05 -> zero pięć, 22 -> dwadzieścia dwie, 01 -> zero jeden, 00 -> ''."""
    m = int(mm)
    if m == 0:
        return ""
    w = "jeden" if m == 1 else cardinal(m, "NOM", "f")
    return ("zero " if m < 10 else "") + w


def clock(hh: int, mm: str = "00", case: str = "LOC") -> str:
    m = minutes(mm)
    return ordinal(hh, case, "f") + (" " + m if m else "")


def score(a: int, b: int) -> str:
    return f"{cardinal(a)} do {cardinal(b, 'GEN')}"


def digit_groups(g: str) -> str:
    """One phone / code group: 012 -> zero dwanaście, 000 -> zero zero zero, 501 -> pięćset jeden."""
    z = len(g) - len(g.lstrip("0"))
    out = ["zero"] * z
    if g[z:]:
        out.append(cardinal(int(g[z:])))
    return " ".join(out)


def digits(s: str) -> str:
    return " ".join(cardinal(int(c)) for c in s if c.isdigit())
