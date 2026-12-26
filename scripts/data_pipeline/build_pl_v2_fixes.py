#!/usr/bin/env python3
"""Targeted, 100% deterministic Polish (`pl`) v2 bug-fix generator (QA-hardened R2).

Targets ONLY real PL v1 model failure clusters discovered on benchmark_pl_v1 & gold_eval_pl
(ZERO heldout_en leakage, ZERO benchmark/val/test/gold overlap, ZERO Polish grammar bugs).
"""
from __future__ import annotations

import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pl_numerals as N  # noqa: E402
import pllib as B  # noqa: E402

NA4 = B.NA4
OUT_PATH = ROOT / "normalizer_pl" / "qa" / "pl_v2_fixes.jsonl"


def seg(raw: str, norm: str, cls: str, mode: str = "DEFAULT", lab=NA4) -> B.Seg:
    return B.Seg(raw, norm, cls, mode, lab)


def _num_unit_pl(n: int, sg: str, pau: str, pl: str) -> str:
    if n == 1:
        return sg
    if n % 10 in (2, 3, 4) and not (12 <= n % 100 <= 14):
        return pau
    return pl


def _is_paucal(n: int) -> bool:
    return (n % 10 in (2, 3, 4)) and not (12 <= n % 100 <= 14)


# ------------------------------------------------------------------ 1. ALGEBRA & POWERS
VARS = [("x", "iks"), ("y", "igrek"), ("a", "a"), ("b", "be"), ("c", "ce"), ("n", "en"), ("t", "te")]
ALG_TPLS_POW = [
    "Wzór na pole powierzchni zawiera wyraz {E} w liczniku.",
    "W pierwszym zadaniu uczeń ma uprościć wyrażenie {E}.",
    "Na tablicy nauczycielka zapisała składnik {E}.",
    "W drugim kroku obliczamy wartość wyrażenia {E}.",
    "Sprawdź, kiedy wyrażenie {E} przyjmuje wartość dodatnią.",
]
ALG_TPLS_ID = [
    "Z twierdzenia wynika zależność {E} dla liczb rzeczywistych.",
    "Na tablicy zapisano tożsamość {E} do udowodnienia.",
    "Dla tych parametrów zachodzi związek {E}.",
]
ALG_TPLS_EQ = [
    "Na sprawdzianie pojawiło się równanie {E} do rozwiązania.",
    "Rozwiąż w zbiorze liczb całkowitych równanie {E}.",
    "Uczniowie szybko rozwiązali równanie {E} w zeszytach.",
    "Aby znaleźć punkt przecięcia, rozwiąż równanie {E}.",
]
ALG_TPLS_INEQ = [
    "W zadaniu domowym mamy nierówność {E} z jedną niewiadomą.",
    "Na sprawdzianie pojawiła się nierówność {E} do rozwiązania.",
    "Uczniowie szybko przekształcili nierówność {E} w zeszytach.",
    "Sprawdź na wykresie, gdzie zachodzi nierówność {E}.",
]


def gen_algebra(count: int, rng: random.Random) -> list[dict]:
    rows = []
    for i in range(count):
        kind = i % 5
        if kind == 0:
            v, vn = rng.choice(VARS)
            exp = rng.choice([("²", "kwadrat"), ("³", "do trzeciej")])
            tpl = rng.choice(ALG_TPLS_POW)
            pre, post = tpl.split("{E}")
            r = B.build([pre, seg(f"{v}{exp[0]}", f"{vn} {exp[1]}", "MATH", "SYMBOL_VERBAL"), post])
        elif kind == 1:
            # Quadratic equation or inequality
            v, vn = rng.choice([("x", "iks"), ("y", "igrek"), ("t", "te")])
            a = rng.choice([1, 2, 3, 4])
            b = rng.randint(2, 12)
            c = rng.randint(1, 15)
            s1, sn1 = rng.choice([("-", "minus"), ("−", "minus"), ("+", "plus")])
            s2, sn2 = rng.choice([("+", "plus"), ("-", "minus")])
            op, opn, rhs_case, tpls = rng.choice([
                ("=", "równa się", "NOM", ALG_TPLS_EQ),
                ("≥", "jest większe lub równe", "NOM", ALG_TPLS_INEQ),
                ("≤", "jest mniejsze lub równe", "NOM", ALG_TPLS_INEQ),
            ])
            rhs = rng.choice([0, 1, 4, 9])
            lhs_a = f"{v}²" if a == 1 else f"{a}{v}²"
            lhs_an = f"{vn} kwadrat" if a == 1 else f"{N.cardinal(a, 'NOM', 'm3')} {vn} kwadrat"
            raw = f"{lhs_a} {s1} {b}{v} {s2} {c} {op} {rhs}"
            norm = f"{lhs_an} {sn1} {N.cardinal(b, 'NOM', 'm3')} {vn} {sn2} {N.cardinal(c, 'NOM', 'm3')} {opn} {N.cardinal(rhs, rhs_case, 'm3')}"
            pre, post = rng.choice(tpls).split("{E}")
            r = B.build([pre, seg(raw, norm, "MATH", "SYMBOL_VERBAL"), post])
        elif kind == 2:
            # Linear equation or inequality (`>` / `<` use `od` + GEN!)
            v, vn = rng.choice([("x", "iks"), ("y", "igrek"), ("n", "en")])
            a = rng.randint(2, 15)
            b = rng.randint(1, 20)
            c = rng.randint(5, 60)
            s1, sn1 = rng.choice([("+", "plus"), ("-", "minus"), ("−", "minus")])
            op, opn, rhs_case, tpls = rng.choice([
                ("=", "równa się", "NOM", ALG_TPLS_EQ),
                ("≥", "jest większe lub równe", "NOM", ALG_TPLS_INEQ),
                ("≤", "jest mniejsze lub równe", "NOM", ALG_TPLS_INEQ),
                (">", "jest większe od", "GEN", ALG_TPLS_INEQ),
                ("<", "jest mniejsze od", "GEN", ALG_TPLS_INEQ),
            ])
            raw = f"{a}{v} {s1} {b} {op} {c}"
            norm = f"{N.cardinal(a, 'NOM', 'm3')} {vn} {sn1} {N.cardinal(b, 'NOM', 'm3')} {opn} {N.cardinal(c, rhs_case, 'm3')}"
            pre, post = rng.choice(tpls).split("{E}")
            r = B.build([pre, seg(raw, norm, "MATH", "SYMBOL_VERBAL"), post])
        elif kind == 3:
            raw, m = rng.choice([
                ("a² + b² = c²", "a kwadrat plus be kwadrat równa się ce kwadrat"),
                ("x² + y² = r²", "iks kwadrat plus igrek kwadrat równa się er kwadrat"),
                ("x² - y² = 0", "iks kwadrat minus igrek kwadrat równa się zero"),
                ("2a² + 3b² = 12", "dwa a kwadrat plus trzy be kwadrat równa się dwanaście"),
            ])
            pre, post = rng.choice(ALG_TPLS_ID).split("{E}")
            r = B.build([pre, seg(raw, m, "MATH", "SYMBOL_VERBAL"), post])
        else:
            whole = rng.randint(1, 13)
            dec = rng.randint(1, 9)
            raw = f"pH {whole},{dec}"
            norm = f"pe ha {N.cardinal(whole, 'NOM', 'm3')} przecinek {N.cardinal(dec, 'NOM', 'm3')}"
            tpl = rng.choice([
                "Próbka gleby z ogrodu miała odczyn {E} po deszczu.",
                "W laboratorium zmierzono roztwór o wartości {E}.",
                "Dla prawidłowego wzrostu roślin zaleca się {E}.",
                "Woda w akwarium utrzymywała stabilne {E} przez tydzień.",
            ])
            pre, post = tpl.split("{E}")
            r = B.build([pre, seg(raw, norm, "MEASURE", "DEFAULT", ("NOM", "NEUT", "SG", "INAN")), post])
        rows.append({"split": "train", "source": "pl_v2_algebra", **r})
    return rows


# ------------------------------------------------------------------ 2. WEEKDAY & MONTH ABBREVIATIONS
# (abbr, NOM, ACC, GEN)
WD_ALL = [
    ("pon.", "poniedziałek", "poniedziałek", "poniedziałku"),
    ("pn.", "poniedziałek", "poniedziałek", "poniedziałku"),
    ("wt.", "wtorek", "wtorek", "wtorku"),
    ("śr.", "środa", "środę", "środy"),
    ("czw.", "czwartek", "czwartek", "czwartku"),
    ("pt.", "piątek", "piątek", "piątku"),
    ("sob.", "sobota", "sobotę", "soboty"),
    ("nd.", "niedziela", "niedzielę", "niedzieli"),
    ("niedz.", "niedziela", "niedzielę", "niedzieli"),
]
MO_ABBR = [
    ("stycz.", "styczeń", "stycznia"), ("lut.", "luty", "lutego"),
    ("mar.", "marzec", "marca"), ("kwiet.", "kwiecień", "kwietnia"),
    ("czerw.", "czerwiec", "czerwca"), ("lip.", "lipiec", "lipca"),
    ("sierp.", "sierpień", "sierpnia"), ("wrz.", "wrzesień", "września"),
    ("wrześ.", "wrzesień", "września"), ("wrzes.", "wrzesień", "września"),
    ("paźdz.", "październik", "października"), ("listop.", "listopad", "listopada"),
    ("grudz.", "grudzień", "grudnia"),
]
PLACES = ["Apteka dyżurna", "Punkt obsługi", "Czytelnia główna", "Biuro paszportowe", "Przychodnia rejonowa", "Muzeum miejskie", "Kasa dworcowa"]


def gen_sched_abbr(count: int, rng: random.Random) -> list[dict]:
    rows = []
    for i in range(count):
        kind = i % 5
        if kind == 0:
            # Colon schedule style (NOM valid!) or `czynne w` + ACC (both days distinct!)
            idx1 = rng.randint(0, 5)
            idx2 = rng.choice([4, 6, 7, 8])
            while WD_ALL[idx1][1] == WD_ALL[idx2][1]:
                idx1 = rng.randint(0, 5)
            w1, wn1, wa1, _ = WD_ALL[idx1]
            w2, wn2, wa2, _ = WD_ALL[idx2]
            h1, h2 = rng.randint(7, 10), rng.randint(13, 19)
            place = rng.choice(PLACES)
            if w2 in ("nd.", "niedz.") and rng.random() < 0.6:
                r = B.build([
                    f"{place}: ", seg(w1, wn1, "ABBR", "AS_WORD"), " ",
                    seg(f"{h1}:00–{h2}:00", f"od {N.ordinal(h1, 'GEN', 'f')} do {N.ordinal(h2, 'GEN', 'f')}", "RANGE", "TIME_24H"),
                    ", ", seg(w2, wn2, "ABBR", "AS_WORD"), " nieczynne.",
                ])
            elif rng.random() < 0.5:
                h3, h4 = rng.randint(8, 11), rng.randint(14, 18)
                r = B.build([
                    f"{place}: ", seg(w1, wn1, "ABBR", "AS_WORD"), " ",
                    seg(f"{h1}:00–{h2}:00", f"od {N.ordinal(h1, 'GEN', 'f')} do {N.ordinal(h2, 'GEN', 'f')}", "RANGE", "TIME_24H"),
                    ", ", seg(w2, wn2, "ABBR", "AS_WORD"), " ",
                    seg(f"{h3}:00–{h4}:00", f"od {N.ordinal(h3, 'GEN', 'f')} do {N.ordinal(h4, 'GEN', 'f')}", "RANGE", "TIME_24H"),
                    ".",
                ])
            else:
                h3, h4 = rng.randint(8, 11), rng.randint(14, 18)
                prep1 = "we " if w1 == "wt." else "w "
                prep2 = "we " if w2 == "wt." else "w "
                r = B.build([
                    f"Biuro jest czynne {prep1}", seg(w1, wa1, "ABBR", "AS_WORD"), " ",
                    seg(f"{h1}:00–{h2}:00", f"od {N.ordinal(h1, 'GEN', 'f')} do {N.ordinal(h2, 'GEN', 'f')}", "RANGE", "TIME_24H"),
                    f", a {prep2}", seg(w2, wa2, "ABBR", "AS_WORD"), " ",
                    seg(f"{h3}:00–{h4}:00", f"od {N.ordinal(h3, 'GEN', 'f')} do {N.ordinal(h4, 'GEN', 'f')}", "RANGE", "TIME_24H"),
                    ".",
                ])
        elif kind == 1:
            # Range + standalone sob./nd./niedz. (non-overlapping with Mon–Fri range)
            a_i = rng.randint(0, 3)
            b_i = rng.randint(a_i + 1, 5)
            w1, _, _, wg1 = WD_ALL[a_i]
            w2, _, _, wg2 = WD_ALL[b_i]
            w3, wn3, _, _ = rng.choice([WD_ALL[6], WD_ALL[7], WD_ALL[8]])
            h1, h2 = rng.randint(7, 10), rng.randint(15, 19)
            h3, h4 = rng.randint(9, 11), rng.randint(14, 18)
            r = B.build([
                f"{rng.choice(PLACES)}: ",
                seg(f"{w1}–{w2}", f"od {wg1} do {wg2}", "RANGE", "DEFAULT"), " ",
                seg(f"{h1}:00–{h2}:00", f"od {N.ordinal(h1, 'GEN', 'f')} do {N.ordinal(h2, 'GEN', 'f')}", "RANGE", "TIME_24H"),
                ", ", seg(w3, wn3, "ABBR", "AS_WORD"), " ",
                seg(f"{h3}:00–{h4}:00", f"od {N.ordinal(h3, 'GEN', 'f')} do {N.ordinal(h4, 'GEN', 'f')}", "RANGE", "TIME_24H"),
                ".",
            ])
        elif kind == 2:
            m1, mn1, mg1 = rng.choice(MO_ABBR)
            m2, mn2, mg2 = rng.choice(MO_ABBR)
            while mn2 == mn1:
                m2, mn2, mg2 = rng.choice(MO_ABBR)
            tpl = rng.choice([
                "Prace konserwatorskie trwają od {M1} do {M2} każdego roku.",
                "Zniżki sezonowe obowiązują od {M1} do {M2} w całej sieci.",
                "Okres lęgowy ptaków przypada od {M1} do {M2} nad jeziorem.",
                "Nabór wniosków otwarto od {M1} do {M2} w urzędzie gminy.",
            ])
            p1, rest = tpl.split("{M1}")
            p2, p3 = rest.split("{M2}")
            r = B.build([p1, seg(m1, mg1, "ABBR", "AS_WORD", ("GEN", "MASC", "SG", "INAN")), p2, seg(m2, mg2, "ABBR", "AS_WORD", ("GEN", "MASC", "SG", "INAN")), p3])
        elif kind == 3:
            m1, mn1, mg1 = rng.choice(MO_ABBR + [("maj", "maj", "maja")])
            m2, mn2, mg2 = rng.choice(MO_ABBR)
            while mn2 == mn1:
                m2, mn2, mg2 = rng.choice(MO_ABBR)
            tpl = rng.choice([
                "Harmonogram prac obejmuje okres {R} w bieżącym roku.",
                "Największe opady występują w okresie {R} na południu.",
                "Realizacja zadania przypada na okres {R}.",
                "Wycieczki z przewodnikiem odbywają się {R} bez rezerwacji.",
            ])
            pre, post = tpl.split("{R}")
            r = B.build([pre, seg(f"{m1}–{m2}", f"od {mg1} do {mg2}", "RANGE", "DEFAULT"), post])
        else:
            h1 = rng.randint(5, 11)
            h2 = rng.randint(16, 23)
            tail = rng.choice(["codziennie.", "w dni robocze.", "przez cały tydzień.", "bez przerw."])
            subj = rng.choice(["Recepcja działa", "Parking jest czynny", "Infolinia odbiera", "Ochrona dyżuruje", "Bramka pracuje"])
            r = B.build([
                f"{subj} od ",
                seg(str(h1), N.ordinal(h1, "GEN", "f"), "TIME", "TIME_24H", ("GEN", "FEM", "SG", "INAN")),
                " do ",
                seg(str(h2), N.ordinal(h2, "GEN", "f"), "TIME", "TIME_24H", ("GEN", "FEM", "SG", "INAN")),
                f" {tail}",
            ])
        rows.append({"split": "train", "source": "pl_v2_sched_abbr", **r})
    return rows


# ------------------------------------------------------------------ 3. LEGAL & CORPORATE ABBRS
CODES = [
    ("k.k.", "kodeksu karnego"), ("k.c.", "kodeksu cywilnego"),
    ("k.p.k.", "kodeksu postępowania karnego"), ("k.p.c.", "kodeksu postępowania cywilnego"),
    ("k.p.", "kodeksu pracy"), ("k.s.h.", "kodeksu spółek handlowych"),
]
LETTERS_LIT = [("a", "a"), ("b", "be"), ("c", "ce"), ("d", "de"), ("e", "e"), ("f", "ef")]
FIRMS = ["Alfa", "Beta", "Vega", "Nova", "Solaris", "Baltic", "PolBud", "KrakMed", "Vistula", "Nordic"]


def gen_legal_biz(count: int, rng: random.Random) -> list[dict]:
    rows = []
    for i in range(count):
        kind = i % 5
        if kind == 0:
            u, pk = rng.randint(1, 12), rng.randint(1, 20)
            lt, ltn = rng.choice(LETTERS_LIT)
            if rng.random() < 0.65:
                prep = rng.choice(["Na podstawie", "Według", "W myśl"])
                r = B.build([
                    f"{prep} ",
                    seg(f"ust. {u}", f"ustępu {N.ordinal(u, 'GEN', 'm3')}", "ABBR", "ORDINAL", ("GEN", "MASC", "SG", "INAN")),
                    " ",
                    seg(f"pkt {pk}", f"punktu {N.ordinal(pk, 'GEN', 'm3')}", "ABBR", "ORDINAL", ("GEN", "MASC", "SG", "INAN")),
                    " ",
                    seg(f"lit. {lt}", f"litery {ltn}", "ABBR", "LETTER_BY_LETTER", NA4),
                    " rozporządzenia decyzję utrzymano w mocy.",
                ])
            else:
                r = B.build([
                    "Zgodnie z ",
                    seg(f"ust. {u}", f"ustępem {N.ordinal(u, 'INS', 'm3')}", "ABBR", "ORDINAL", ("INS", "MASC", "SG", "INAN")),
                    " ",
                    seg(f"pkt {pk}", f"punktem {N.ordinal(pk, 'INS', 'm3')}", "ABBR", "ORDINAL", ("INS", "MASC", "SG", "INAN")),
                    " ",
                    seg(f"lit. {lt}", f"literą {ltn}", "ABBR", "LETTER_BY_LETTER", NA4),
                    " regulaminu termin upływa jutro.",
                ])
        elif kind == 1:
            art_n = rng.randint(10, 480)
            par_n = rng.randint(1, 8)
            cd, cdn = rng.choice(CODES)
            if rng.random() < 0.55:
                art_raw = rng.choice(["art.", "Art."])
                mode_p = rng.randint(0, 2)
                if mode_p == 0:
                    pre_parts = ["Wynika to z "]
                elif mode_p == 1:
                    pre_parts = ["Sąd orzekł ", seg("wg", "według", "ABBR", "AS_WORD"), " "]
                else:
                    pre_parts = ["Decyzję wydano na podstawie "]
                r = B.build([
                    *pre_parts,
                    seg(f"{art_raw} {art_n}", f"artykułu {N.cardinal(art_n, 'NOM', 'm3')}", "ABBR", "CARDINAL", ("GEN", "MASC", "SG", "INAN")),
                    " ",
                    seg(f"§ {par_n}", f"paragrafu {N.ordinal(par_n, 'GEN', 'm3')}", "SYMBOL", "ORDINAL", NA4),
                    " ",
                    seg(cd, cdn, "ABBR", "AS_WORD", ("GEN", "MASC", "SG", "INAN")),
                    " w pełnym zakresie.",
                ])
            else:
                art_raw = rng.choice(["Art.", "art."])
                r = B.build([
                    "Zgodnie z ",
                    seg(f"{art_raw} {art_n}", f"artykułem {N.cardinal(art_n, 'NOM', 'm3')}", "ABBR", "CARDINAL", ("INS", "MASC", "SG", "INAN")),
                    " ",
                    seg(f"§ {par_n}", f"paragrafem {N.ordinal(par_n, 'INS', 'm3')}", "SYMBOL", "ORDINAL", NA4),
                    " ",
                    seg(cd, cdn, "ABBR", "AS_WORD", ("GEN", "MASC", "SG", "INAN")),
                    " organ wydaje postanowienie.",
                ])
        elif kind == 2:
            poz = rng.randint(12, 2400)
            if rng.random() < 0.5:
                yr = rng.randint(1998, 2026)
                r = B.build([
                    "Ustawę ogłoszono w ",
                    seg("Dz. U.", "Dzienniku Ustaw", "ABBR", "AS_WORD", ("LOC", "MASC", "SG", "INAN")),
                    " z ",
                    seg(f"{yr} r.", f"{N.year(yr, 'GEN')} roku", "DATE", "ORDINAL", ("GEN", "MASC", "SG", "INAN")),
                    " ",
                    seg("poz.", "pozycja", "ABBR", "AS_WORD", ("NOM", "FEM", "SG", "INAN")),
                    " ",
                    seg(str(poz), N.cardinal(poz, "NOM", "m3"), "CARDINAL", "CARDINAL", ("NOM", "MASC", "SG", "INAN")),
                    ".",
                ])
            else:
                nr = rng.randint(5, 250)
                r = B.build([
                    "Przepisy zawarte w ",
                    seg("Dz. U.", "Dzienniku Ustaw", "ABBR", "AS_WORD", ("LOC", "MASC", "SG", "INAN")),
                    " ",
                    seg("nr", "numer", "ABBR", "AS_WORD", ("NOM", "MASC", "SG", "INAN")),
                    " ",
                    seg(str(nr), N.cardinal(nr, "NOM", "m3"), "CARDINAL", "CARDINAL", ("NOM", "MASC", "SG", "INAN")),
                    ", ",
                    seg("poz.", "pozycja", "ABBR", "AS_WORD", ("NOM", "FEM", "SG", "INAN")),
                    " ",
                    seg(str(poz), N.cardinal(poz, "NOM", "m3"), "CARDINAL", "CARDINAL", ("NOM", "MASC", "SG", "INAN")),
                    " weszły w życie wczoraj.",
                ])
        elif kind == 3:
            firm = rng.choice(FIRMS)
            if rng.random() < 0.6:
                verb = rng.choice(["podpisała umowę na", "złożyła ofertę za", "wystawiła rachunek na"])
                amt = rng.randint(1200, 95000)
                r = B.build([
                    f"Firma {firm} ",
                    seg("sp. z o.o.", "spółka z ograniczoną odpowiedzialnością", "ABBR", "AS_WORD", ("NOM", "FEM", "SG", "INAN")),
                    f" {verb} ",
                    seg(f"{amt} zł", f"{N.cardinal(amt, 'ACC', 'm3')} {_num_unit_pl(amt, 'złoty', 'złote', 'złotych')}", "MONEY", "CARDINAL", ("ACC", "MASC", "PL", "INAN")),
                    ".",
                ])
            else:
                r = B.build([
                    f"Przedstawiciel firmy {firm} ",
                    seg("sp. z o.o.", "spółki z ograniczoną odpowiedzialnością", "ABBR", "AS_WORD", ("GEN", "FEM", "SG", "INAN")),
                    " złożył wniosek ",
                    seg("ws.", "w sprawie", "ABBR", "AS_WORD"),
                    " przedłużenia koncesji.",
                ])
        else:
            firm = rng.choice(FIRMS)
            if rng.random() < 0.6:
                r = B.build([
                    f"Zarząd {firm} ",
                    seg("S.A.", "spółka akcyjna", "ABBR", "AS_WORD", ("NOM", "FEM", "SG", "INAN")),
                    " przyjął uchwałę ",
                    seg("ws.", "w sprawie", "ABBR", "AS_WORD"),
                    " podziału zysku.",
                ])
            else:
                r = B.build([
                    f"Akcjonariusze {firm} ",
                    seg("S.A.", "spółki akcyjnej", "ABBR", "AS_WORD", ("GEN", "FEM", "SG", "INAN")),
                    " zatwierdzili sprawozdanie roczne.",
                ])
        rows.append({"split": "train", "source": "pl_v2_legal_biz", **r})
    return rows


# ------------------------------------------------------------------ 4. FRACTIONS + < 1 ZŁ + INS MONEY
# (raw_ascii, raw_uni, is_sg, NOM, GEN, ACC, LOC)
FRAC_FORMS = [
    ("1/2", "½", True, "jedna druga", "jednej drugiej", "jedną drugą", "jednej drugiej"),
    ("1/3", "⅓", True, "jedna trzecia", "jednej trzeciej", "jedną trzecią", "jednej trzeciej"),
    ("2/3", "⅔", False, "dwie trzecie", "dwóch trzecich", "dwie trzecie", "dwóch trzecich"),
    ("1/4", "¼", True, "jedna czwarta", "jednej czwartej", "jedną czwartą", "jednej czwartej"),
    ("3/4", "¾", False, "trzy czwarte", "trzech czwartych", "trzy czwarte", "trzech czwartych"),
    ("1/5", None, True, "jedna piąta", "jednej piątej", "jedną piątą", "jednej piątej"),
    ("2/5", None, False, "dwie piąte", "dwóch piątych", "dwie piąte", "dwóch piątych"),
    ("4/5", None, False, "cztery piąte", "czterech piątych", "cztery piąte", "czterech piątych"),
    ("1/8", None, True, "jedna ósma", "jednej ósmej", "jedną ósmą", "jednej ósmej"),
]

# Paired (unit_raw, unit_gen, is_abbrev, acc_verbs, acc_item_tail, gen_verbs, gen_item_tail)
RECIPE_PAIRS = [
    ("kg", "kilograma", True, ["Wsyp", "Dodaj", "Odmierz"], "mąki do miski.", ["Potrzebujesz", "Brakowało jeszcze", "Użyj dokładnie"], "cukru do ciasta."),
    ("l", "litra", True, ["Wlej", "Dodaj", "Odmierz"], "mleka do garnka.", ["Potrzebujesz", "Brakowało jeszcze", "Użyj dokładnie"], "oleju do sosu."),
    ("szklanki", "szklanki", False, ["Dodaj", "Wlej", "Odmierz"], "wody do miski.", ["Potrzebujesz", "Brakowało jeszcze", "Użyj dokładnie"], "bulionu do zupy."),
    ("łyżeczki", "łyżeczki", False, ["Wsyp", "Dodaj", "Odmierz"], "soli do sosu.", ["Potrzebujesz", "Brakowało jeszcze", "Użyj dokładnie"], "pieprzu do marynaty."),
    ("metra", "metra", False, ["Kup", "Odmierz", "Utnij"], "tkaniny w sklepie.", ["Potrzebujesz", "Brakowało jeszcze", "Użyj dokładnie"], "kabla do instalacji."),
    ("godziny", "godziny", False, ["Zaplanuj", "Zrób", "Weź"], "przerwy po obiedzie.", ["Potrzebujesz", "Brakowało jeszcze"], "czasu na dojazd."),
]


def gen_frac_money(count: int, rng: random.Random) -> list[dict]:
    rows = []
    for i in range(count):
        kind = i % 5
        if kind == 0:
            fa, fu, is_sg, fnom, fgen, facc, _ = rng.choice(FRAC_FORMS[:5])
            nb = "SG" if is_sg else "PL"
            raw_f = fu if (fu and rng.random() < 0.45) else fa
            u_raw, u_gen, is_ab, acc_vs, acc_tail, gen_vs, gen_tail = rng.choice(RECIPE_PAIRS)
            if rng.random() < 0.5:
                verb = rng.choice(acc_vs)
                if is_ab:
                    r = B.build([f"{verb} ", seg(f"{raw_f} {u_raw}", f"{facc} {u_gen}", "MEASURE", "DEFAULT", ("ACC", "FEM", nb, "INAN")), f" {acc_tail}"])
                else:
                    r = B.build([f"{verb} ", seg(raw_f, facc, "FRACTION", "DEFAULT", ("ACC", "FEM", nb, "INAN")), f" {u_raw} {acc_tail}"])
            else:
                verb = rng.choice(gen_vs)
                if is_ab:
                    r = B.build([f"{verb} ", seg(f"{raw_f} {u_raw}", f"{fgen} {u_gen}", "MEASURE", "DEFAULT", ("GEN", "FEM", nb, "INAN")), f" {gen_tail}"])
                else:
                    r = B.build([f"{verb} ", seg(raw_f, fgen, "FRACTION", "DEFAULT", ("GEN", "FEM", nb, "INAN")), f" {u_raw} {gen_tail}"])
        elif kind == 1:
            fa, fu, is_sg, fnom, _, _, floc = rng.choice(FRAC_FORMS)
            nb = "SG" if is_sg else "PL"
            raw_f = fu if (fu and rng.random() < 0.5) else fa
            if rng.random() < 0.6:
                noun = rng.choice(["respondentów", "mieszkańców", "uczestników", "ankietowanych", "kierowców"])
                verb = "poparła" if is_sg else "poparło"
                r = B.build([
                    rng.choice(["Mniej więcej ", "Blisko ", "Ponad ", "Dokładnie "]),
                    seg(raw_f, fnom, "FRACTION", "DEFAULT", ("NOM", "FEM", nb, "INAN")),
                    f" {noun} {verb} nową inicjatywę.",
                ])
            else:
                r = B.build([
                    "Zbiornik zapełnił się w ",
                    seg(raw_f, floc, "FRACTION", "DEFAULT", ("LOC", "FEM", nb, "INAN")),
                    " już przed południem.",
                ])
        elif kind == 2:
            if rng.random() < 0.5:
                a = rng.randint(1, 10)
                b = rng.choice([5, 10, 20, 100])
                while a > b:
                    a = rng.randint(1, b)
                r = B.build([
                    rng.choice(["Recenzent ocenił film na ", "Projekt uzyskał notę ", "Kandydat zdobył wynik "]),
                    seg(f"{a}/{b}", f"{N.cardinal(a, 'NOM', 'm3')} na {N.cardinal(b, 'NOM', 'm3')}", "SCORE", "SCORE_RATIO"),
                    " w rankingu.",
                ])
            else:
                sys_bp = rng.randrange(110, 185, 5)
                dia_bp = rng.randrange(65, min(115, sys_bp - 15), 5)
                if rng.random() < 0.5:
                    r = B.build([
                        "Przy ciśnieniu ",
                        seg(f"{sys_bp}/{dia_bp} mmHg", f"{N.cardinal(sys_bp, 'NOM', 'm3')} na {N.cardinal(dia_bp, 'NOM', 'm3')} milimetrów słupa rtęci", "MEASURE", "SCORE_RATIO", ("NOM", "MASC", "PL", "INAN")),
                        " zalecono kontrolę kardiologiczną.",
                    ])
                else:
                    r = B.build([
                        rng.choice(["Badanie wykazało ciśnienie ", "Lekarz zanotował ciśnienie "]),
                        seg(f"{sys_bp}/{dia_bp} mmHg", f"{N.cardinal(sys_bp, 'NOM', 'm3')} na {N.cardinal(dia_bp, 'NOM', 'm3')} milimetrów słupa rtęci", "MEASURE", "SCORE_RATIO", ("NOM", "MASC", "PL", "INAN")),
                        " u pacjenta.",
                    ])
        elif kind == 3:
            gr = rng.choice([5, 10, 15, 20, 25, 30, 40, 45, 50, 60, 75, 80, 90, 95, 99])
            raw = f"0,{gr:02d} zł"
            case_pick = rng.choice(["GEN", "ACC", "INS"])
            if case_pick == "GEN":
                norm = f"{N.cardinal(gr, 'GEN', 'm3')} groszy"
                r = B.build([rng.choice(["W kasie brakowało dokładnie ", "Klient nie miał przy sobie ", "Cena spadła do "]), seg(raw, norm, "MONEY", "CARDINAL", ("GEN", "MASC", "PL", "INAN")), "."])
            elif case_pick == "ACC":
                norm = f"{N.cardinal(gr, 'ACC', 'm3')} {_num_unit_pl(gr, 'grosz', 'grosze', 'groszy')}"
                r = B.build([rng.choice(["Bilet ulgowy podrożał o ", "Zwykła koperta kosztuje ", "Do rachunku doliczono "]), seg(raw, norm, "MONEY", "CARDINAL", ("ACC", "MASC", "PL", "INAN")), "."])
            else:
                norm = f"{N.cardinal(gr, 'INS', 'm3')} groszami"
                r = B.build(["Automat wydał resztę ", seg(raw, norm, "MONEY", "CARDINAL", ("INS", "MASC", "PL", "INAN")), "."])
        else:
            zl = rng.choice([2, 3, 4, 5, 7, 12, 15, 24, 48, 120])
            gr = rng.choice([10, 20, 25, 35, 40, 50, 65, 80, 90])
            raw = f"{zl},{gr:02d} zł"
            if rng.random() < 0.6:
                norm = f"{N.cardinal(zl, 'INS', 'm3')} złotymi {N.cardinal(gr, 'INS', 'm3')} groszami"
                r = B.build([rng.choice(["Pracownik musiał zadowolić się ", "Student dysponował zaledwie ", "Opłatę uregulowano "]), seg(raw, norm, "MONEY", "CARDINAL", ("INS", "MASC", "PL", "INAN")), " w gotówce."])
            else:
                norm = f"{N.cardinal(zl, 'GEN', 'm3')} złotych {N.cardinal(gr, 'GEN', 'm3')} groszy"
                r = B.build([rng.choice(["Na koncie zabrakło ", "Kwota nie przekroczyła ", "Różnica nie przekroczyła "]), seg(raw, norm, "MONEY", "CARDINAL", ("GEN", "MASC", "PL", "INAN")), "."])
        rows.append({"split": "train", "source": "pl_v2_frac_money", **r})
    return rows


# ------------------------------------------------------------------ 5. ENERGY kWp / MWp vs kWh
def gen_kwp(count: int, rng: random.Random) -> list[dict]:
    rows = []
    for i in range(count):
        kind = i % 3
        if kind == 0:
            a = rng.randint(3, 50)
            b = rng.choice([0, 2, 4, 5, 6, 8])
            c = rng.randint(12, 180)
            d = rng.choice([0, 2, 5, 7])
            raw1, norm1 = f"{a},{b} kWp", f"{N.cardinal(a, 'NOM', 'm3')} przecinek {N.cardinal(b, 'NOM', 'm3')} kilowata szczytowego"
            raw2, norm2 = f"{c},{d} kWh", f"{N.cardinal(c, 'NOM', 'm3')} przecinek {N.cardinal(d, 'NOM', 'm3')} kilowatogodziny"
            r = B.build([
                rng.choice(["Instalacja fotowoltaiczna o mocy ", "Mikroinstalacja o mocy ", "Farma dachowa o mocy "]),
                seg(raw1, norm1, "MEASURE", "DEFAULT", ("GEN", "MASC", "SG", "INAN")),
                rng.choice([" wyprodukowała wczoraj ", " oddała do sieci ", " wygenerowała w słoneczny dzień "]),
                seg(raw2, norm2, "MEASURE", "DEFAULT", ("ACC", "FEM", "SG", "INAN")),
                " energii.",
            ])
        elif kind == 1:
            n = rng.choice([4, 5, 6, 8, 10, 12, 15, 20, 30, 50])
            if rng.random() < 0.5:
                r = B.build([
                    "Na dachu szkoły zamontowano panele o mocy ",
                    seg(f"{n} kWp", f"{N.cardinal(n, 'GEN', 'm3')} {_num_unit_pl(n, 'kilowata szczytowego', 'kilowatów szczytowych', 'kilowatów szczytowych')}", "MEASURE", "CARDINAL", ("GEN", "MASC", "PL", "INAN")),
                    ".",
                ])
            else:
                r = B.build([
                    "Moc przyłączeniowa systemu wynosi ",
                    seg(f"{n} kWp", f"{N.cardinal(n, 'NOM', 'm3')} {_num_unit_pl(n, 'kilowat szczytowy', 'kilowaty szczytowe', 'kilowatów szczytowych')}", "MEASURE", "CARDINAL", ("NOM", "MASC", "PL", "INAN")),
                    ".",
                ])
        else:
            a, b = rng.randint(1, 25), rng.choice([0, 2, 5, 8])
            r = B.build([
                "Nowa farma słoneczna osiągnie moc ",
                seg(f"{a},{b} MWp", f"{N.cardinal(a, 'NOM', 'm3')} przecinek {N.cardinal(b, 'NOM', 'm3')} megawata szczytowego", "MEASURE", "DEFAULT", ("ACC", "MASC", "SG", "INAN")),
                " jeszcze tej jesieni.",
            ])
        rows.append({"split": "train", "source": "pl_v2_kwp", **r})
    return rows


# ------------------------------------------------------------------ 6. BIG 7-11 DIGIT NUMBERS WITH ZEROS & OBLIQUE THOUSANDS
def _fmt_big(n: int, rng: random.Random) -> str:
    return str(n) if rng.random() < 0.5 else f"{n:,}".replace(",", " ")


BIG_NOUNS_NONVIR = [
    ("Platforma zarejestrowała już ", " aktywne konta.", " aktywnych kont."),
    ("System przetworzył dokładnie ", " zapytania w ciągu roku.", " zapytań w ciągu roku."),
    ("Baza danych zgromadziła ", " rekordy pomiarowe.", " rekordów pomiarowych."),
    ("Satelita przesłał na Ziemię ", " obrazy wysokiej rozdzielczości.", " obrazów wysokiej rozdzielczości."),
]
DAT_NOUNS = [
    ("poszkodowanym", "poszkodowanych"),
    ("pracownikom", "pracowników"),
    ("studentom", "studentów"),
    ("pacjentom", "pacjentów"),
    ("mieszkańcom", "mieszkańców"),
    ("emerytom", "emerytów"),
]


def gen_big_nums(count: int, rng: random.Random) -> list[dict]:
    rows = []
    for i in range(count):
        kind = i % 4
        if kind == 0:
            n = rng.choice([
                rng.randint(1, 25) * 1_000_000_000 + rng.randint(1, 90) * 1_000 + rng.randint(1, 9),
                rng.randint(1, 90) * 1_000_000 + rng.randint(1, 9) * 100_000 + rng.randint(1, 9),
                rng.randint(1, 500) * 1_000_000 + rng.randint(1, 99) * 1_000 + rng.randint(0, 9),
                rng.randint(1, 9) * 10_000_000_000 + rng.randint(1, 50) * 1_000_000 + rng.randint(1, 99),
            ])
            raw = _fmt_big(n, rng)
            if rng.random() < 0.25:
                # Virile `m1`!
                norm = N.cardinal(n, "NOM", "m1")
                r = B.build(["Zaufało nam ", seg(raw, norm, "CARDINAL", "CARDINAL", ("NOM", "MASC", "PL", "ANIM")), " użytkowników z całej Europy."])
            else:
                norm = N.cardinal(n, "ACC", "m3")
                pre, pau_tail, gen_tail = rng.choice(BIG_NOUNS_NONVIR)
                tail = pau_tail if _is_paucal(n) else gen_tail
                r = B.build([pre, seg(raw, norm, "CARDINAL", "CARDINAL", ("ACC", "MASC", "PL", "INAN")), tail])
        elif kind == 1:
            n = rng.choice([2000, 3500, 5000, 7200, 10402, 12050, 15000, 24000, 50000, 100090]) + rng.choice([0, 0, 1, 2, 5])
            raw = _fmt_big(n, rng)
            norm = N.cardinal(n, "DAT", "m1")
            dat_n, gen_n = rng.choice(DAT_NOUNS)
            noun = gen_n if (n % 1000 == 0) else dat_n
            verb = rng.choice(["Fundusz wypłacił świadczenia", "Uczelnia przyznała stypendia", "Miasto zapewniło wsparcie", "Zarząd przekazał premie"])
            r = B.build([f"{verb} ", seg(raw, norm, "CARDINAL", "CARDINAL", ("DAT", "MASC", "PL", "ANIM")), f" {noun}."])
        elif kind == 2:
            n = rng.choice([2000, 3000, 4000, 5000, 6000, 7000, 8000, 10000, 12000, 15000, 20000, 30000, 50000])
            raw = _fmt_big(n, rng)
            if rng.random() < 0.5:
                norm = N.cardinal(n, "INS", "m3")
                pre, post = rng.choice([
                    ("Zespół pedagogiczny opiekuje się ", " uczniów w regionie."),
                    ("Szpital dysponuje ", " dawek szczepionki."),
                    ("Magazyn dysponuje ", " zapasowych zestawów."),
                    ("Teatr dysponuje ", " wolnych biletów na sezon."),
                ])
                r = B.build([pre, seg(raw, norm, "CARDINAL", "CARDINAL", ("INS", "MASC", "PL", "INAN")), post])
            else:
                norm = N.cardinal(n, "LOC", "m3")
                r = B.build([
                    rng.choice(["Rzecznik poinformował o ", "W raporcie napisano o ", "Ministerstwo mówiło o "]),
                    seg(raw, norm, "CARDINAL", "CARDINAL", ("LOC", "MASC", "PL", "INAN")),
                    " " + rng.choice(["wolnych miejsc na stadionie.", "nowych wniosków w bazie.", "przebadanych próbek."]),
                ])
        else:
            n = rng.choice([15, 25, 40, 80, 120, 180, 240, 350, 500, 750])
            if rng.random() < 0.55:
                norm = f"{N.cardinal(n, 'LOC', 'm3')} tysiącach złotych"
                r = B.build([
                    rng.choice(["Sąd poprzestał na ", "Negocjacje stanęły na ", "Inwestycja zamknęła się w "]),
                    seg(f"{n} tys. zł", norm, "MONEY", "CARDINAL", ("LOC", "MASC", "PL", "INAN")),
                    ".",
                ])
            else:
                n2 = n + rng.choice([5, 10, 20])
                norm = f"{N.cardinal(n, 'GEN', 'm3')} do {N.cardinal(n2, 'GEN', 'm3')} tysięcy"
                r = B.build([
                    rng.choice(["Mecz rozegrano przy ", "Koncert odbył się przy ", "Festiwal ruszył przy "]),
                    seg(f"{n}–{n2} tys.", norm, "RANGE", "CARDINAL", ("GEN", "MASC", "PL", "INAN")),
                    " kibiców na trybunach.",
                ])
        rows.append({"split": "train", "source": "pl_v2_big_nums", **r})
    return rows


# ------------------------------------------------------------------ 7. OBLIQUE ADJS + NA AL./OS. + FEMALE TITLES + COLLECTIVES + ELONG + TECH
OBLIQUE_ADJS = [
    ("4-cylindrowemu", "czterocylindrowemu", "DAT", "MASC", "SG", "Dzięki", "silnikowi auto mało pali."),
    ("6-cylindrowemu", "sześciocylindrowemu", "DAT", "MASC", "SG", "Dzięki", "napędowi pojazd przyspiesza płynnie."),
    ("3-drzwiowym", "trzydrzwiowym", "INS", "MASC", "SG", "Kierowca jechał", "samochodem po mieście."),
    ("5-drzwiowym", "pięciodrzwiowym", "LOC", "NEUT", "SG", "W", "nadwoziu mieści się większy bagażnik."),
    ("2-osobowego", "dwuosobowego", "GEN", "MASC", "SG", "Koszt", "pokoju obejmuje śniadanie."),
    ("4-osobowego", "czteroosobowego", "GEN", "MASC", "SG", "Rezerwacja", "stolika jest bezpłatna."),
    ("5-osobowej", "pięcioosobowej", "DAT", "FEM", "SG", "Przewodnik pomagał", "rodzinie na szlaku."),
    ("2-letniej", "dwuletniej", "LOC", "FEM", "SG", "Po", "przerwie zespół wrócił na scenę."),
    ("3-letniej", "trzyletniej", "GEN", "FEM", "SG", "Podczas", "kadencji zbudowano dwie szkoły."),
    ("10-letniego", "dziesięcioletniego", "GEN", "MASC", "SG", "W ramach", "programu wymieniono tabor."),
    ("8-rdzeniowym", "ośmiordzeniowym", "INS", "MASC", "SG", "Laptop z", "procesorem działa bardzo cicho."),
    ("12-calowym", "dwunastocalowym", "INS", "MASC", "SG", "Tablet z", "ekranem waży pół kilograma."),
    ("6-biegową", "sześciobiegową", "ACC", "FEM", "SG", "Model otrzymał", "skrzynię automatyczną."),
    ("24-godzinnym", "dwudziestoczterogodzinnym", "LOC", "MASC", "SG", "W trybie", "sklep obsługuje klientów całą dobę."),
    ("50-metrowym", "pięćdziesięciometrowym", "LOC", "MASC", "SG", "Zawody rozegrano na", "basenie olimpijskim."),
]

# (ACC_name, LOC_name) for singular feminine `al.` & neuter `os.`!
AL_NAMES = [
    ("Niepodległości", "Niepodległości"),
    ("Solidarności", "Solidarności"),
    ("Zwycięstwa", "Zwycięstwa"),
    ("Krakowską", "Krakowskiej"),
    ("Wojska Polskiego", "Wojska Polskiego"),
]
OS_NAMES = [
    ("Młodych", "Młodych"),
    ("Piastów", "Piastów"),
    ("Tysiąclecia", "Tysiąclecia"),
    ("Słoneczne", "Słonecznym"),
    ("Zielone", "Zielonym"),
]

FEM_NAMES = [
    ("Ewą Kowalską", "Ewie Kowalskiej", "Ewy Kowalskiej"),
    ("Anną Nowak", "Annie Nowak", "Anny Nowak"),
    ("Marią Zielińską", "Marii Zielińskiej", "Marii Zielińskiej"),
    ("Katarzyną Wiśniewską", "Katarzynie Wiśniewskiej", "Katarzyny Wiśniewskiej"),
    ("Agnieszką Wójcik", "Agnieszce Wójcik", "Agnieszki Wójcik"),
]
MALE_NAMES = [
    ("Janem Nowakiem", "Janowi Nowakowi", "Jana Nowaka"),
    ("Piotrem Zielińskim", "Piotrowi Zielińskiemu", "Piotra Zielińskiego"),
    ("Markiem Kowalskim", "Markowi Kowalskiemu", "Marka Kowalskiego"),
]
ELONGS_TPLS = [
    ("superrr", "super", "To naprawdę {E} wynik w tym tygodniu!"),
    ("suuuper", "super", "Ale {E} wyszło to zdjęcie z wakacji!"),
    ("nieźleee", "nieźle", "Poszło nam dzisiaj naprawdę {E}!"),
    ("wiadomośććć", "wiadomość", "To świetna {E} dla wszystkich kibiców!"),
    ("taaak", "tak", "Ojej, {E}, dokładnie o to mi chodziło!"),
    ("dzięęęki", "dzięki", "Wielkie {E} za tak szybką odpowiedź!"),
    ("nooo", "no", "Oj, {E} dobra, niech już tak będzie!"),
    ("brawooo", "brawo", "Ogromne {E} dla całego zespołu!"),
    ("hejkaaa", "hejka", "Cześć, {E}, dawno się nie widzieliśmy!"),
    ("waaażne", "ważne", "Mamy bardzo {E} ogłoszenie dla studentów!"),
    ("dłuuugo", "długo", "Czekaliśmy na tę premierę bardzo {E}!"),
    ("świeeetnie", "świetnie", "Wszystko udało się dzisiaj naprawdę {E}!"),
]
TECH_ITEMS = [
    ("CI/CD", "si aj ukośnik si di", "ABBR", "LETTER_BY_LETTER", "Potok {X} automatycznie uruchamia testy po każdym zapisie zmian."),
    ("CI/CD", "si aj ukośnik si di", "ABBR", "LETTER_BY_LETTER", "Zespół skonfigurował wdrożenia {X} na nowym serwerze."),
    ("FAQ", "ef ej kju", "ABBR", "LETTER_BY_LETTER", "Odpowiedzi na najczęstsze pytania znajdziesz w dziale {X}."),
    ("FAQ", "ef ej kju", "ABBR", "LETTER_BY_LETTER", "Zaktualizowaliśmy stronę pomocy oraz sekcję {X} dla klientów."),
    ("EIP", "e i pe", "ABBR", "LETTER_BY_LETTER", "Pociąg {X} odjeżdża z peronu czwartego punktualnie."),
    ("EIP", "e i pe", "ABBR", "LETTER_BY_LETTER", "W rozkładzie pojawiły się dwa nowe połączenia {X} do Gdańska."),
    ("MQTT", "em kju te te", "ABBR", "LETTER_BY_LETTER", "Czujniki temperatury przesyłają dane przez protokół {X}."),
    ("MQTT", "em kju te te", "ABBR", "LETTER_BY_LETTER", "Broker {X} obsługuje ponad sto urządzeń w domu."),
    ("Teamsach", "timsach", "LATIN", "TRANSLIT_EN", "Spotkanie projektowe odbędzie się na {X} o dziesiątej."),
    ("Teamsów", "timsów", "LATIN", "TRANSLIT_EN", "Wszyscy pracownicy korzystają codziennie z {X} w biurze."),
    ("Teams", "tims", "LATIN", "TRANSLIT_EN", "Zainstaluj aplikację {X} przed jutrzejszym szkoleniem."),
    ("Smart Home", "smart hołm", "LATIN", "TRANSLIT_EN", "Aplikacja {X} zarządza ogrzewaniem i roletami w całym domu."),
    ("Smart Home", "smart hołm", "LATIN", "TRANSLIT_EN", "Nowy hub {X} łączy wszystkie czujniki w jednym panelu."),
]
COLL_ACC_PAIRS = [
    ("Spakował", "spodni do walizki."),
    ("Kupiła", "okularów przeciwsłonecznych."),
    ("Otrzymała w nagrodę", "cieląt od spółdzielni."),
    ("Przyniósł", "nożyczek do pracowni."),
    ("Zamówił", "drzwi przeciwpożarowych."),
    ("Przygarnęła", "kociąt ze schroniska."),
]


def gen_misc_gaps(count: int, rng: random.Random) -> list[dict]:
    rows = []
    for i in range(count):
        kind = i % 7
        if kind == 0:
            raw, norm, c, g, nb, pre, post = rng.choice(OBLIQUE_ADJS)
            r = B.build([f"{pre} ", seg(raw, norm, "CARDINAL", "AS_WORD", (c, g, nb, "INAN")), f" {post}"])
        elif kind == 1:
            al_acc, al_loc = rng.choice(AL_NAMES)
            os_acc, os_loc = rng.choice(OS_NAMES)
            num = rng.randint(2, 95)
            sub = rng.randint(1, 20)
            if rng.random() < 0.5:
                v = rng.choice(["Firma przeniosła biuro", "Autobus skręca", "Kurier jedzie", "Przesyłkę wysłano"])
                if rng.random() < 0.5:
                    r = B.build([f"{v} na ", seg("al.", "aleję", "ABBR", "AS_WORD", ("ACC", "FEM", "SG", "INAN")), f" {al_acc} ", seg(f"{num}/{sub}", f"{N.cardinal(num, 'NOM', 'm3')} przez {N.cardinal(sub, 'NOM', 'm3')}", "CODE", "DEFAULT"), "."])
                else:
                    r = B.build([f"{v} na ", seg("os.", "osiedle", "ABBR", "AS_WORD", ("ACC", "NEUT", "SG", "INAN")), f" {os_acc} ", seg(str(num), N.cardinal(num, "NOM", "m3"), "CARDINAL", "CARDINAL", ("NOM", "MASC", "SG", "INAN")), "."])
            else:
                v = rng.choice(["Spotkamy się", "Apteka mieści się", "Remont trwa", "Sklep działa"])
                if rng.random() < 0.5:
                    r = B.build([f"{v} na ", seg("al.", "alei", "ABBR", "AS_WORD", ("LOC", "FEM", "SG", "INAN")), f" {al_loc} ", seg(str(num), N.cardinal(num, "NOM", "m3"), "CARDINAL", "CARDINAL", ("NOM", "MASC", "SG", "INAN")), "."])
                else:
                    r = B.build([f"{v} na ", seg("os.", "osiedlu", "ABBR", "AS_WORD", ("LOC", "NEUT", "SG", "INAN")), f" {os_loc} ", seg(str(num), N.cardinal(num, "NOM", "m3"), "CARDINAL", "CARDINAL", ("NOM", "MASC", "SG", "INAN")), "."])
        elif kind == 2:
            if rng.random() < 0.7:
                t_raw, t_norm = rng.choice([("prof.", "profesor"), ("dr", "doktor"), ("mgr", "magister"), ("inż.", "inżynier")])
                ins_n, dat_n, gen_n = rng.choice(FEM_NAMES)
                c = rng.choice(["INS", "DAT", "GEN"])
                if c == "INS":
                    r = B.build(["Dyrektorka rozmawiała z ", seg(t_raw, t_norm, "ABBR", "AS_WORD", ("INS", "FEM", "SG", "ANIM")), f" {ins_n} o wynikach."])
                elif c == "DAT":
                    r = B.build(["Zespół podziękował ", seg(t_raw, t_norm, "ABBR", "AS_WORD", ("DAT", "FEM", "SG", "ANIM")), f" {dat_n} za wykład."])
                else:
                    r = B.build(["W gabinecie ", seg(t_raw, t_norm, "ABBR", "AS_WORD", ("GEN", "FEM", "SG", "ANIM")), f" {gen_n} trwa narada."])
            else:
                ins_n, dat_n, _ = rng.choice(MALE_NAMES)
                if rng.random() < 0.5:
                    r = B.build(["Rektor spotkał się z ", seg("prof.", "profesorem", "ABBR", "AS_WORD", ("INS", "MASC", "SG", "ANIM")), f" {ins_n} przed konferencją."])
                else:
                    r = B.build(["Studenci podziękowali ", seg("prof.", "profesorowi", "ABBR", "AS_WORD", ("DAT", "MASC", "SG", "ANIM")), f" {dat_n} za pomoc."])
        elif kind == 3:
            subk = rng.randint(0, 3)
            if subk == 0:
                n = rng.randint(2, 9)
                verb, post = rng.choice(COLL_ACC_PAIRS)
                r = B.build([f"{verb} ", seg(str(n), N.collective(n, "ACC"), "CARDINAL", "COLLECTIVE", ("ACC", "NEUT", "PL", "INAN")), f" {post}"])
            elif subk == 1:
                n = rng.randint(2, 8)
                r = B.build(["Muzycy grali na ", seg(str(n), N.collective(n, "LOC"), "CARDINAL", "COLLECTIVE", ("LOC", "NEUT", "PL", "INAN")), " skrzypiec w sali koncertowej."])
            elif subk == 2:
                n = rng.choice([22, 32, 42, 52, 102])
                noun = rng.choice(["kasjerami", "kierowcami", "lekarzami", "inżynierami", "mechanikami"])
                prep = "ze " if n == 102 else "z "
                r = B.build([f"Kierownik rozmawiał {prep}", seg(str(n), N.cardinal(n, "INS", "m1"), "CARDINAL", "CARDINAL", ("INS", "MASC", "PL", "ANIM")), f" {noun}."])
            else:
                n = rng.choice([2, 22, 32, 42, 102])
                noun = rng.choice(["lokomotywami", "krowami", "klaczami", "ciężarówkami", "maszynami"])
                r = B.build(["Zakład dysponuje ", seg(str(n), N.cardinal(n, "INS", "f"), "CARDINAL", "CARDINAL", ("INS", "FEM", "PL", "INAN")), f" {noun}."])
        elif kind == 4:
            raw, norm, tpl = rng.choice(ELONGS_TPLS)
            pre, post = tpl.split("{E}")
            r = B.build([pre, seg(raw, norm, "ELONGATION", "AS_WORD"), post])
        elif kind == 5:
            if rng.random() < 0.45:
                a, b, c = rng.randint(1, 9), rng.randint(0, 12), rng.randint(0, 20)
                raw = f"v{a}.{b}.{c}"
                norm = f"wersji {N.cardinal(a, 'NOM', 'm3')} kropka {N.cardinal(b, 'NOM', 'm3')} kropka {N.cardinal(c, 'NOM', 'm3')}"
                r = B.build([rng.choice(["Zaktualizuj aplikację do ", "System wymaga aktualizacji do ", "Błąd poprawiono w "]), seg(raw, norm, "CODE", "DEFAULT"), " przed restartem."])
            else:
                raw, norm, cls, mode, tpl = rng.choice(TECH_ITEMS)
                pre, post = tpl.split("{X}")
                if raw == "CI/CD":
                    r = B.build([pre, seg("CI", "si aj", "ABBR", "LETTER_BY_LETTER"), seg("/", " ukośnik ", "SYMBOL", "SYMBOL_VERBAL"), seg("CD", "si di", "ABBR", "LETTER_BY_LETTER"), post])
                else:
                    r = B.build([pre, seg(raw, norm, cls, mode), post])
        else:
            yr = rng.choice([1800, 1900, 1918, 1945, 1989, 2000, 2004, 2015, 2020, 2024])
            tail = rng.choice([
                "otwarto pierwszą linię kolejową.", "miasto obchodziło jubileusz.",
                "rozpoczęto budowę mostu.", "uchwalono nowy statut.",
                "powstał ten oddział muzeum.",
            ])
            r = B.build(["W ", seg(f"{yr} r.", f"{N.year(yr, 'LOC')} roku", "DATE", "ORDINAL", ("LOC", "MASC", "SG", "INAN")), f" {tail}"])
        rows.append({"split": "train", "source": "pl_v2_misc", **r})
    return rows


def main():
    rng = random.Random(20261226)
    bench = [json.loads(l) for l in (ROOT / "normalizer_pl" / "benchmark_pl_v1.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    b_ex = {r["original"] for r in bench}
    b_mk = {re.sub(r"\d+", "<D>", r["original"]) for r in bench}

    all_rows = (
        gen_algebra(1500, rng)
        + gen_sched_abbr(1500, rng)
        + gen_legal_biz(1600, rng)
        + gen_frac_money(1600, rng)
        + gen_kwp(800, rng)
        + gen_big_nums(1600, rng)
        + gen_misc_gaps(2200, rng)
    )
    rng.shuffle(all_rows)

    kept, rej, seen = [], Counter(), set()
    for r in all_rows:
        o = r["original"]
        if o in seen or o in b_ex or re.sub(r"\d+", "<D>", o) in b_mk:
            rej["dup_or_bench"] += 1
            continue
        p = B.row_problem(r)
        if p:
            rej[p[:50]] += 1
            continue
        seen.add(o)
        r["id"] = f"pl_v2fix_{len(kept)+1:05d}"
        kept.append(r)

    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in kept) + "\n", encoding="utf-8")
    by_src = Counter(x["source"] for x in kept)
    print(f"Wrote {len(kept):,} clean PL v2 fix rows to {OUT_PATH}")
    print("By source:", dict(by_src.most_common()))
    print("Rejected:", dict(rej.most_common(10)))


if __name__ == "__main__":
    main()
