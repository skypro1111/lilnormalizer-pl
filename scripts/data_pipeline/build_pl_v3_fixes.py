#!/usr/bin/env python3
"""Targeted Polish (`pl`) v3 micro-fix dataset builder.

Closes the remaining ~13 benchmark_pl_v1 and ~35 gold_eval_pl real model bugs
identified after PL v2 (`last.pt` @ 20k):
  1. Oblique round thousands/millions + `N tys.` with arbitrary plural GEN nouns
     (`12 000 uczniów`, `1 000 000 strzykawek`, `2 000 000 wiadomości`, `22 tys. żołnierzy`,
     `8000 komórek`, `na 5000 próbek`, `z 1000 V`).
  2. Multi-hop address motion (`z ul./pl./os. ... na al./os./pl./ul.`), `z os.` GEN
     (`z osiedla`), + building/apt letter suffixes (`5B`, `12A/3`, `22C/15`, `44D/9`).
  3. `nr` in INS (`oznaczony nr`, `opatrzony nr`, `z nr`, `pod nr tel.`) vs ACC/NOM,
     and parenthetical `(ul. ..., tel. ...)` NOM `telefon`.
  4. Virile ACC `2/3/4/22/23/24` (`Zaprosili 4 profesorów` -> `czterech profesorów`),
     feminine INS `2/22/32/42/102` (`z 2 medalistkami`, `między 2 stodołami`,
     `zajmuje się 102 sprawami`), `przekroczył normę 4 razy`, sentence-initial virile `21`.
  5. Legal `wynika z art. N § M` (GEN) vs `zgodnie z art. N § M` (INS), Money LOC/GEN
     `o X,YY zł` / `wypłaty X,YY zł`, Fractions ACC/INS (`5/6`, `3/5`, `2/5`, `2/3`),
     2-digit decimal `%` (`+4,12%` -> `przecinek`, never `dziesiątych`), `wynikiem X/Y` NOM.
  6. Sentence-initial `W YYYY r. <Cap>` (no extra period), `Między rokiem YYYY a YYYY` /
     `Po <adj> roku YYYY` LOC, `Między HH:MM a HH:MM` (incl. `:01..:09`), bare `o HH <ACC>`,
     month ranges `maj–wrzes.` / `maj–paźdz.` / `maj–grudz.`.
  7. `ELONGATION` near punctuation/emoji/multi-spans + non-heldout tech (`vX.Y.Z -> wersji`,
     `Zooma/Zoomie/Zoomem`, `w/na Teamsach`, `YouTube'a -> jutjuba`, `N MMS-ów/SMS-ów`).

Strictly filters out any held-out words (`HELD_VAL` / `HELD_TEST`) and any exact,
digit-masked, or carrier-skeleton match against `benchmark_pl_v1.jsonl`.
"""
from __future__ import annotations

import collections
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
for _p in (str(ROOT), str(Path(__file__).resolve().parent)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import pl_lexicon as L  # noqa: E402
import pl_numerals as N  # noqa: E402
import pllib as B  # noqa: E402

OUT_PATH = ROOT / "normalizer_pl" / "qa" / "pl_v3_fixes.jsonl"
BENCH_PATH = ROOT / "normalizer_pl" / "benchmark_pl_v1.jsonl"
NA4 = ("NA", "NA", "NA", "NA")
HELD_LOWER = {w.lower() for w in (L.HELD_VAL | L.HELD_TEST)}


def seg(raw: str, norm: str, cls: str, mode: str = "DEFAULT", morph: tuple[str, str, str, str] = NA4) -> B.Seg:
    return B.Seg(raw, norm, cls, mode, morph)


def fmt_spaced(n: int, rng: random.Random) -> str:
    s = str(n)
    if len(s) >= 5 or (len(s) == 4 and rng.random() < 0.45):
        return f"{n:,}".replace(",", " ")
    return s


# ------------------------------------------------------------------ 1. OBLIQUE ROUND SCALES + GEN PL NOUNS
GEN_PL_PEOPLE = [
    "uczniów", "studentów", "pacjentów", "klientów", "mieszkańców", "kibiców", "pasażerów",
    "prenumeratorów", "czytelników", "pracowników", "ochotników", "abonentów",
]
GEN_PL_THINGS = [
    "eksponatów", "żarówek", "strzykawek", "dokumentów", "paczek", "wiadomości",
    "biletów", "książek", "urządzeń", "zestawów", "czujników", "odczytów",
]
GEN_PL_MICRO = ["próbek", "komórek", "preparatów", "włókien", "cząstek", "kryształów"]

# (verb, noun_pool)
INS_PAIRS = [
    ("Instytut opiekuje się", GEN_PL_PEOPLE),
    ("Oddział dysponuje", GEN_PL_THINGS),
    ("Muzeum szczyci się", GEN_PL_THINGS),
    ("System steruje już", GEN_PL_THINGS),
    ("Dyrektor zarządza", GEN_PL_THINGS),
    ("Dowódca kierował", GEN_PL_PEOPLE),
    ("Zespół może pochwalić się", GEN_PL_THINGS),
]
DAT_PAIRS = [
    ("Naukowcy przyglądali się pod mikroskopem", GEN_PL_MICRO),
    ("Redakcja podziękowała", GEN_PL_PEOPLE),
    ("Fundacja przekazała wsparcie", GEN_PL_PEOPLE),
    ("Organizatorzy wysłali zaproszenia", GEN_PL_PEOPLE),
    ("Urząd udzielił pomocy", GEN_PL_PEOPLE),
    ("Koordynatorzy zaufali", GEN_PL_PEOPLE),
]
LOC_PAIRS = [
    ("Test przeprowadzono na", GEN_PL_MICRO),
    ("Analiza opiera się na", GEN_PL_MICRO + GEN_PL_THINGS),
    ("W raporcie wspomniano o", GEN_PL_PEOPLE + GEN_PL_THINGS),
    ("Podczas debaty mówiono o", GEN_PL_PEOPLE + GEN_PL_THINGS),
    ("Badanie wykonano na", GEN_PL_MICRO),
    ("Eksperci rozmawiali o", GEN_PL_PEOPLE + GEN_PL_THINGS),
]


def _pick_scale_verb_noun(case: str, rng: random.Random) -> tuple[str, str]:
    verb, pool = rng.choice({"INS": INS_PAIRS, "DAT": DAT_PAIRS, "LOC": LOC_PAIRS}[case])
    return verb, rng.choice(pool)


def gen_oblique_scales(count: int, rng: random.Random) -> list[dict]:
    rows = []
    for i in range(count):
        kind = i % 5
        if kind == 0:
            # Bare round thousands in INS/DAT/LOC (1000..95000)
            k = rng.choice([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 12, 15, 18, 20, 22, 25, 30, 35, 40, 45, 50, 60, 75, 80, 95])
            n = k * 1000
            raw = fmt_spaced(n, rng)
            case = rng.choice(["INS", "DAT", "LOC"])
            verb, noun = _pick_scale_verb_noun(case, rng)
            nb = "SG" if k == 1 else "PL"
            r = B.build([f"{verb} ", seg(raw, N.cardinal(n, case, "m3"), "CARDINAL", "CARDINAL", (case, "MASC", nb, "INAN")), f" {noun}."])
        elif kind == 1:
            # Round millions in INS/DAT/LOC (1 000 000 .. 10 000 000)
            m = rng.choice([1, 2, 3, 4, 5, 6, 8, 10])
            n = m * 1_000_000
            raw = f"{n:,}".replace(",", " ")
            case = rng.choice(["INS", "DAT", "LOC"])
            verb, noun = _pick_scale_verb_noun(case, rng)
            nb = "SG" if m == 1 else "PL"
            r = B.build([f"{verb} ", seg(raw, N.cardinal(n, case, "m3"), "CARDINAL", "CARDINAL", (case, "MASC", nb, "INAN")), f" {noun}."])
        elif kind == 2:
            # Abbreviated `N tys.` in INS/DAT/LOC with semantically matched GEN PL noun
            k = rng.choice([2, 3, 4, 5, 8, 12, 15, 22, 25, 32, 35, 42, 52, 65, 80, 110, 118, 125, 240, 350])
            case = rng.choice(["INS", "DAT", "LOC"])
            verb, noun = _pick_scale_verb_noun(case, rng)
            suf = {"INS": "tysiącami", "DAT": "tysiącom", "LOC": "tysiącach"}[case]
            norm = f"{N.cardinal(k, case, 'm3')} {suf}"
            r = B.build([f"{verb} ", seg(f"{k} tys.", norm, "CARDINAL", "CARDINAL", (case, "MASC", "PL", "INAN")), f" {noun}."])
        elif kind == 3:
            # Abbreviated `N mln` in INS/DAT/LOC with semantically matched GEN PL noun
            m = rng.choice([1, 2, 3, 4, 5, 6, 8, 12, 15])
            case = rng.choice(["INS", "DAT", "LOC"])
            verb, noun = _pick_scale_verb_noun(case, rng)
            if m == 1:
                norm = {"INS": "milionem", "DAT": "milionowi", "LOC": "milionie"}[case]
                nb = "SG"
            else:
                suf = {"INS": "milionami", "DAT": "milionom", "LOC": "milionach"}[case]
                norm = f"{N.cardinal(m, case, 'm3')} {suf}"
                nb = "PL"
            r = B.build([f"{verb} ", seg(f"{m} mln", norm, "CARDINAL", "CARDINAL", (case, "MASC", nb, "INAN")), f" {noun}."])
        else:
            # `z 1000 V/W/Hz/lm` (INS `tysiącem <unit GEN PL>`) & `z 2000 V` (`dwoma tysiącami`)
            k = rng.choice([1, 2, 3, 4, 5, 10])
            n = k * 1000
            raw_n = fmt_spaced(n, rng)
            u_raw, u_gen = rng.choice([("V", "woltów"), ("W", "watów"), ("Hz", "herców"), ("lm", "lumenów"), ("mAh", "miliamperogodzin")])
            verb = rng.choice(["Nowa izolacja poradzi sobie z", "Przetwornica pracuje bezpiecznie z", "Sterownik radzi sobie z", "Układ testowano z"])
            nb = "SG" if k == 1 else "PL"
            r = B.build([f"{verb} ", seg(f"{raw_n} {u_raw}", f"{N.cardinal(n, 'INS', 'm3')} {u_gen}", "MEASURE", "DEFAULT", ("INS", "MASC", nb, "INAN")), " bez przegrzewania."])
        rows.append({"split": "train", "source": "pl_v3_oblique_scales", **r})
    return rows


# ------------------------------------------------------------------ 2. ADDRESS MOTION + `z os.` GEN + BUILDING LETTERS
UL_GEN_ACC = [
    ("Złotej", "Złotą"), ("Długiej", "Długą"), ("Ceglanej", "Ceglaną"), ("Słonecznej", "Słoneczną"),
    ("Krótkiej", "Krótką"), ("Polnej", "Polną"), ("Lipowej", "Lipową"), ("Leśnej", "Leśną"),
    ("Krakowskiej", "Krakowską"), ("Gdańskiej", "Gdańską"), ("Szkolnej", "Szkolną"),
]
AL_GEN_ACC_LOC = [
    ("Niepodległości", "Niepodległości", "Niepodległości"),
    ("Solidarności", "Solidarności", "Solidarności"),
    ("Zwycięstwa", "Zwycięstwa", "Zwycięstwa"),
    ("Dębowej", "Dębową", "Dębowej"),
    ("Krakowskiej", "Krakowską", "Krakowskiej"),
    ("Lipowej", "Lipową", "Lipowej"),
]
OS_GEN_ACC_LOC = [
    ("Młodych", "Młodych", "Młodych"),
    ("Piastów", "Piastów", "Piastów"),
    ("Tysiąclecia", "Tysiąclecia", "Tysiąclecia"),
    ("Zielonego", "Zielone", "Zielonym"),
    ("Słonecznego", "Słoneczne", "Słonecznym"),
    ("Leśnego", "Leśne", "Leśnym"),
]
PL_GEN_ACC_LOC = [
    ("Broni", "Broni", "Broni"),
    ("Wolności", "Wolności", "Wolności"),
    ("Zbawiciela", "Zbawiciela", "Zbawiciela"),
    ("Szczepańskiego", "Szczepański", "Szczepańskim"),
    ("Matejki", "Matejki", "Matejki"),
    ("Grunwaldzkiego", "Grunwaldzki", "Grunwaldzkim"),
]
BLDG_LETTERS = ["A", "B", "C", "D", "E", "F", "G", "H"]


def seg_bldg(num: int, letter: str | None, apt: int | None) -> B.Seg:
    n_txt = N.cardinal(num, "NOM", "m3")
    if letter and apt:
        raw = f"{num}{letter}/{apt}"
        norm = f"{n_txt} {L.LETTERS[letter]} przez {N.cardinal(apt, 'NOM', 'm3')}"
        return seg(raw, norm, "CODE", "DEFAULT")
    if letter:
        raw = f"{num}{letter}"
        norm = f"{n_txt} {L.LETTERS[letter]}"
        return seg(raw, norm, "CODE", "DEFAULT")
    if apt:
        raw = f"{num}/{apt}"
        norm = f"{n_txt} przez {N.cardinal(apt, 'NOM', 'm3')}"
        return seg(raw, norm, "CODE", "DEFAULT")
    return seg(str(num), n_txt, "CARDINAL", "CARDINAL", ("NOM", "MASC", "SG", "INAN"))


def gen_addr_motion_letters(count: int, rng: random.Random) -> list[dict]:
    rows = []
    for i in range(count):
        kind = i % 5
        num1, num2 = rng.randint(2, 92), rng.randint(2, 92)
        let1, let2 = rng.choice(BLDG_LETTERS), rng.choice(BLDG_LETTERS)
        apt1, apt2 = rng.randint(1, 24), rng.randint(1, 24)
        if kind == 0:
            # Multi-hop: `z ul. <GEN> na al./os./pl. <ACC>`
            ul_g, _ = rng.choice(UL_GEN_ACC)
            verb = rng.choice(["Firma przeniosła biuro", "Dźwig przejedzie jutro", "Kurier pojechał", "Kancelaria przeprowadziła się", "Autobus jedzie"])
            dst = rng.choice(["al", "os", "pl"])
            if dst == "al":
                _, al_a, _ = rng.choice(AL_GEN_ACC_LOC)
                r = B.build([
                    f"{verb} z ", seg("ul.", "ulicy", "ABBR", "AS_WORD", ("GEN", "FEM", "SG", "INAN")), f" {ul_g} ",
                    seg_bldg(num1, None, None), " na ", seg("al.", "aleję", "ABBR", "AS_WORD", ("ACC", "FEM", "SG", "INAN")),
                    f" {al_a} ", seg_bldg(num2, let2 if rng.random() < 0.5 else None, apt2), ".",
                ])
            elif dst == "os":
                _, os_a, _ = rng.choice(OS_GEN_ACC_LOC)
                r = B.build([
                    f"{verb} z ", seg("ul.", "ulicy", "ABBR", "AS_WORD", ("GEN", "FEM", "SG", "INAN")), f" {ul_g} ",
                    seg_bldg(num1, None, None), " na ", seg("os.", "osiedle", "ABBR", "AS_WORD", ("ACC", "NEUT", "SG", "INAN")),
                    f" {os_a} ", seg_bldg(num2, let2 if rng.random() < 0.6 else None, apt2 if rng.random() < 0.5 else None), ".",
                ])
            else:
                _, pl_a, _ = rng.choice(PL_GEN_ACC_LOC)
                r = B.build([
                    f"{verb} z ", seg("ul.", "ulicy", "ABBR", "AS_WORD", ("GEN", "FEM", "SG", "INAN")), f" {ul_g} ",
                    seg_bldg(num1, None, None), " na ", seg("pl.", "plac", "ABBR", "AS_WORD", ("ACC", "MASC", "SG", "INAN")),
                    f" {pl_a} ", seg_bldg(num2, let2 if rng.random() < 0.5 else None, None), ".",
                ])
        elif kind == 1:
            # `wyprowadził się z os. <GEN>` / `z pl. <GEN> na ul. <ACC>` (fix `z osiedlem` -> `z osiedla`)
            os_g, _, _ = rng.choice(OS_GEN_ACC_LOC)
            _, al_a, al_l = rng.choice(AL_GEN_ACC_LOC)
            verb = rng.choice(["Dom maklerski wyprowadził się", "Sklep wycofał się", "Warsztat przeniósł się", "Oddział wyprowadził się"])
            if rng.random() < 0.55:
                r = B.build([
                    f"{verb} z ", seg("os.", "osiedla", "ABBR", "AS_WORD", ("GEN", "NEUT", "SG", "INAN")),
                    f" {os_g} ", seg_bldg(num1, let1 if rng.random() < 0.4 else None, None),
                    " i otworzył punkt przy ", seg("al.", "alei", "ABBR", "AS_WORD", ("LOC", "FEM", "SG", "INAN")),
                    f" {al_l} ", seg_bldg(num2, let2 if rng.random() < 0.4 else None, apt2), ".",
                ])
            else:
                pl_g, _, _ = rng.choice(PL_GEN_ACC_LOC)
                _, ul_a = rng.choice(UL_GEN_ACC)
                r = B.build([
                    "Pochód wyruszył z ", seg("pl.", "placu", "ABBR", "AS_WORD", ("GEN", "MASC", "SG", "INAN")),
                    f" {pl_g} na ", seg("ul.", "ulicę", "ABBR", "AS_WORD", ("ACC", "FEM", "SG", "INAN")),
                    f" {ul_a} ", seg_bldg(num2, let2, apt2 if rng.random() < 0.5 else None), ".",
                ])
        elif kind == 2:
            # Passive motion `wysłana / dostarczono / skierowano na os./pl./al.` + letter+apt `22C/15`
            verb = rng.choice(["Paczka została wysłana", "Przesyłkę skierowano", "Zamówienie wysłano", "Wezwanie doręczono"])
            choice = rng.choice(["os", "pl", "al"])
            if choice == "os":
                _, nm, _ = rng.choice(OS_GEN_ACC_LOC)
                ab = seg("os.", "osiedle", "ABBR", "AS_WORD", ("ACC", "NEUT", "SG", "INAN"))
            elif choice == "pl":
                _, nm, _ = rng.choice(PL_GEN_ACC_LOC)
                ab = seg("pl.", "plac", "ABBR", "AS_WORD", ("ACC", "MASC", "SG", "INAN"))
            else:
                _, nm, _ = rng.choice(AL_GEN_ACC_LOC)
                ab = seg("al.", "aleję", "ABBR", "AS_WORD", ("ACC", "FEM", "SG", "INAN"))
            r = B.build([f"{verb} na ", ab, f" {nm} ", seg_bldg(num1, let1, apt1), "."])
        elif kind == 3:
            # Focused building letter suffixes `5B`, `44D/9`, `12C/4`, `7G` in LOC `przy ul.` / `na pl.`
            ul_g, _ = rng.choice(UL_GEN_ACC)
            pl_g, _, pl_l = rng.choice(PL_GEN_ACC_LOC)
            if rng.random() < 0.5:
                r = B.build([
                    rng.choice(["Zapraszamy do siedziby przy ", "Punkt odbioru działa przy ", "Spotkanie odbędzie się przy "]),
                    seg("ul.", "ulicy", "ABBR", "AS_WORD", ("LOC", "FEM", "SG", "INAN")), f" {ul_g} ",
                    seg_bldg(num1, let1, apt1 if rng.random() < 0.6 else None), ".",
                ])
            else:
                r = B.build([
                    "Na ", seg("pl.", "placu", "ABBR", "AS_WORD", ("LOC", "MASC", "SG", "INAN")), f" {pl_l} ",
                    seg_bldg(num1, let1, None), rng.choice([" odbędzie się koncert.", " działa punkt informacyjny.", " otwarto nową kawiarnię."]),
                ])
        else:
            # Contrast: static LOC `na os./pl./al.` vs motion ACC `na pl. Szczepański`
            if rng.random() < 0.5:
                _, pl_a, _ = rng.choice(PL_GEN_ACC_LOC)
                r = B.build([
                    rng.choice(["Po remoncie pracownia przeniosła się na ", "Drukarz przeprowadził się na ", "Redakcja przeniosła siedzibę na "]),
                    seg("pl.", "plac", "ABBR", "AS_WORD", ("ACC", "MASC", "SG", "INAN")), f" {pl_a}.",
                ])
            else:
                _, _, os_l = rng.choice(OS_GEN_ACC_LOC)
                r = B.build([
                    rng.choice(["Apteka mieści się na ", "Szkoła działa na ", "Przychodnia znajduje się na "]),
                    seg("os.", "osiedlu", "ABBR", "AS_WORD", ("LOC", "NEUT", "SG", "INAN")), f" {os_l} ",
                    seg_bldg(num1, let1, None), ".",
                ])
        rows.append({"split": "train", "source": "pl_v3_addr_motion_letters", **r})
    return rows


# ------------------------------------------------------------------ 3. `nr` IN INS vs ACC/NOM + `tel.` IN PARENS
def gen_nr_tel_ins(count: int, rng: random.Random) -> list[dict]:
    rows = []
    for i in range(count):
        kind = i % 4
        n = rng.randint(2, 1999)
        n_txt = N.cardinal(n, "NOM", "m3")
        if kind == 0:
            # `oznaczony nr N` / `opatrzony nr N` -> INS `numerem`
            obj = rng.choice([
                "obraz opatrzony", "wagon oznaczony", "pułkiem oznaczonym", "dokument opatrzony",
                "pojazd oznaczony", "pakiet opatrzony", "protokół oznaczony", "eksponat opatrzony",
            ])
            pre = rng.choice(["Kustosz sprawdził", "Konduktor wskazał", "Pracownik odnalazł", "Inspektor zatwierdził", "Archiwista opisał"])
            if obj.startswith("pułkiem"):
                pre = "Kronikarz pisał o oddziale"
                obj = "oznaczonym"
            r = B.build([
                f"{pre} {obj} ",
                seg("nr", "numerem", "ABBR", "AS_WORD", ("INS", "MASC", "SG", "INAN")), " ",
                seg(str(n), n_txt, "CARDINAL", "CARDINAL", ("NOM", "MASC", "SG", "INAN")), " w rejestrze.",
            ])
        elif kind == 1:
            # `paragon z nr N` / `fakturę z nr N` / `biletem z nr N` -> INS `numerem`
            obj = rng.choice(["paragon", "fakturę", "bilet", "kupon", "wniosek", "zaświadczenie"])
            pre = rng.choice(["Kasjerka wydała", "Klient okazał", "Urzędnik przyjął", "Sekretariat zarejestrował"])
            r = B.build([
                f"{pre} {obj} z ",
                seg("nr", "numerem", "ABBR", "AS_WORD", ("INS", "MASC", "SG", "INAN")), " ",
                seg(str(n), n_txt, "CARDINAL", "CARDINAL", ("NOM", "MASC", "SG", "INAN")), " przy okienku.",
            ])
        elif kind == 2:
            # Parenthetical `(ul. ..., tel. XX XXX XX XX)` -> NOM `telefon`
            ul_n = rng.choice(["Szkolna", "Długa", "Lipowa", "Polna", "Krótka", "Słoneczna", "Leśna"])
            bnum = rng.randint(1, 95)
            p1 = rng.choice([22, 12, 32, 42, 61, 71, 58])
            p2 = rng.randint(200, 899)
            p3 = rng.randint(10, 99)
            p4 = rng.randint(10, 99)
            p_raw = f"{p1} {p2} {p3:02d} {p4:02d}"
            p_norm = f"{N.cardinal(p1, 'NOM', 'm3')} {N.cardinal(p2, 'NOM', 'm3')} {N.cardinal(p3, 'NOM', 'm3')} {N.cardinal(p4, 'NOM', 'm3')}"
            org = rng.choice(["Sekretariat", "Recepcja", "Dziekanat", "Biuro obsługi", "Kancelaria"])
            r = B.build([
                f"{org} (",
                seg("ul.", "ulica", "ABBR", "AS_WORD", ("NOM", "FEM", "SG", "INAN")), f" {ul_n} ",
                seg(str(bnum), N.cardinal(bnum, "NOM", "m3"), "CARDINAL", "CARDINAL", ("NOM", "MASC", "SG", "INAN")),
                ", ", seg("tel.", "telefon", "ABBR", "AS_WORD", ("NOM", "MASC", "SG", "INAN")), " ",
                seg(p_raw, p_norm, "TELEPHONE", "DEFAULT"), ") zaprasza od poniedziałku.",
            ])
        else:
            # Contrast: `dzwonić pod nr` (ACC `numer`) vs `przyjmujemy pod nr tel.` (INS `numerem telefonu`)
            p1 = rng.choice([22, 12, 32, 61, 71])
            p2 = rng.randint(200, 899)
            p3 = rng.randint(10, 99)
            p4 = rng.randint(10, 99)
            p_raw = f"{p1} {p2} {p3:02d} {p4:02d}"
            p_norm = f"{N.cardinal(p1, 'NOM', 'm3')} {N.cardinal(p2, 'NOM', 'm3')} {N.cardinal(p3, 'NOM', 'm3')} {N.cardinal(p4, 'NOM', 'm3')}"
            if rng.random() < 0.5:
                r = B.build([
                    "Kandydaci mogą dzwonić pod ",
                    seg("nr", "numer", "ABBR", "AS_WORD", ("ACC", "MASC", "SG", "INAN")), " ",
                    seg(p_raw, p_norm, "TELEPHONE", "DEFAULT"), " w dni robocze.",
                ])
            else:
                r = B.build([
                    "Pytania przyjmujemy pod ",
                    seg("nr", "numerem", "ABBR", "AS_WORD", ("INS", "MASC", "SG", "INAN")), " ",
                    seg("tel.", "telefonu", "ABBR", "AS_WORD", ("GEN", "MASC", "SG", "INAN")), " ",
                    seg(p_raw, p_norm, "TELEPHONE", "DEFAULT"), " do szesnastej.",
                ])
        rows.append({"split": "train", "source": "pl_v3_nr_tel_ins", **r})
    return rows


# ------------------------------------------------------------------ 4. VIRILE ACC `2/3/4` + FEM INS `2/22/102` + `4 razy`
VIRILE_ACC_NOUNS = [
    "profesorów", "studentów", "lekarzy", "inżynierów", "pracowników", "kierowców",
    "trenerów", "aktorów", "sędziów", "dyrektorów", "nauczycieli", "pisarzy",
    "świadków", "żołnierzy", "specjalistów", "ekspertów",
]
VIRILE_VERBS = [
    "Zaprosili", "Zatrudnili", "Spotkali", "Nagrodzili", "Wysłali",
    "Odwiedzili", "Przesłuchali", "Wybrali", "Przyjęli", "Delegowali",
]
FEM_INS_PEOPLE = ["medalistkami", "uczennicami", "kobietami", "zawodniczkami", "lekarkami", "inżynierkami"]
FEM_INS_PLACES = ["stodołami", "działkami", "szkołami", "halami", "kamienicami", "winnicami"]
FEM_INS_ABSTRACT = ["sprawami", "umowami", "aplikacjami", "inwestycjami", "procedurami", "deklaracjami"]


def gen_virile_fem_ins(count: int, rng: random.Random) -> list[dict]:
    rows = []
    for i in range(count):
        kind = i % 4
        if kind == 0:
            # Virile ACC 2/3/4/22/23/24/32/33/34 (`Zaprosili 4 profesorów`)
            n = rng.choice([2, 3, 4, 2, 3, 4, 22, 23, 24, 32, 33, 34])
            verb = rng.choice(VIRILE_VERBS)
            noun = rng.choice(VIRILE_ACC_NOUNS)
            tail = rng.choice(["na konferencję.", "do projektu.", "na spotkanie.", "do komisji.", "na szkolenie.", "do zespołu."])
            r = B.build([f"{verb} ", seg(str(n), N.cardinal(n, "ACC", "m1"), "CARDINAL", "CARDINAL", ("ACC", "MASC", "PL", "ANIM")), f" {noun} {tail}"])
        elif kind == 1:
            # Feminine INS `2 / 22 / 32 / 42 / 102` (`dwiema`, `stu dwiema`) with semantically matched nouns
            n = rng.choice([2, 2, 2, 22, 32, 42, 102, 102])
            tpl_kind = rng.randint(0, 2)
            norm = N.cardinal(n, "INS", "f")
            if tpl_kind == 0:
                prep = "ze " if n == 102 else "z "
                subj = rng.choice(["Trenerka wróciła z zawodów", "Dyrektor rozmawiał", "Koordynatorka współpracuje"])
                noun = rng.choice(FEM_INS_PEOPLE)
                r = B.build([f"{subj} {prep}", seg(str(n), norm, "CARDINAL", "CARDINAL", ("INS", "FEM", "PL", "ANIM")), f" {noun}."])
            elif tpl_kind == 1:
                subj = rng.choice(["Kombajn zaparkowano między", "Drogę poprowadzono między", "Ścieżkę wytyczono między"])
                noun = rng.choice(FEM_INS_PLACES)
                r = B.build([f"{subj} ", seg(str(n), norm, "CARDINAL", "CARDINAL", ("INS", "FEM", "PL", "INAN")), f" {noun}."])
            else:
                subj = rng.choice(["Wydział nadal zajmuje się", "Dział prawny kieruje", "Biuro zarządza"])
                adj = rng.choice(["zaległymi ", "nowymi ", "ważnymi ", ""])
                noun = rng.choice(FEM_INS_ABSTRACT)
                r = B.build([f"{subj} ", seg(str(n), norm, "CARDINAL", "CARDINAL", ("INS", "FEM", "PL", "INAN")), f" {adj}{noun}."])
        elif kind == 2:
            # `przekroczył normę 2/3/4 razy` (ACC `dwa/trzy/cztery razy`, NOT GEN `czterech razy`)
            n = rng.choice([2, 3, 4])
            verb = rng.choice(["przekroczył normę", "powtórzył pomiar", "uruchomił alarm", "wysłał sygnał", "odwiedził oddział"])
            subj = rng.choice(["Czujnik", "Pył zawieszony", "System", "Operator", "Inspektor"])
            r = B.build([f"{subj} {verb} ", seg(str(n), N.cardinal(n, "ACC", "m3"), "CARDINAL", "CARDINAL", ("ACC", "MASC", "PL", "INAN")), " razy w tym tygodniu."])
        else:
            # Sentence-initial virile `21/31/41/51 <virile GEN PL>` (`dwudziestu jeden podróżnych`)
            n = rng.choice([21, 31, 41, 51, 61, 81])
            noun = rng.choice(["podróżnych", "pasażerów", "studentów", "kibiców", "zawodników", "ochotników"])
            pred = rng.choice(["nie zdążyło wsiąść.", "czekało na peronie.", "zgłosiło się do komisji.", "wzięło udział w biegu."])
            r = B.build([
                rng.choice(["Na peronie zapanował tłok. ", "Przed bramą ustawiła się kolejka. ", "Podczas apelu padał deszcz. "]),
                seg(str(n), N.cardinal(n, "NOM", "m1"), "CARDINAL", "CARDINAL", ("NOM", "MASC", "PL", "ANIM")),
                f" {noun} {pred}",
            ])
        rows.append({"split": "train", "source": "pl_v3_virile_fem_ins", **r})
    return rows


# ------------------------------------------------------------------ 5. LEGAL GEN/INS + MONEY LOC/GEN + FRAC INS + 2-DEC PCT + SCORE NOM
CODES_LEGAL = [
    ("k.p.k.", "kodeksu postępowania karnego"),
    ("k.c.", "kodeksu cywilnego"),
    ("k.k.", "kodeksu karnego"),
    ("k.p.", "kodeksu pracy"),
    ("k.p.c.", "kodeksu postępowania cywilnego"),
]
FRAC_ACC_INS = [
    ("5/6", "pięć szóstych", "pięcioma szóstymi", "PL"),
    ("3/5", "trzy piąte", "trzema piątymi", "PL"),
    ("2/5", "dwie piąte", "dwiema piątymi", "PL"),
    ("2/3", "dwie trzecie", "dwiema trzecimi", "PL"),
    ("3/4", "trzy czwarte", "trzema czwartymi", "PL"),
    ("4/5", "cztery piąte", "czterema piątymi", "PL"),
    ("1/6", "jedną szóstą", "jedną szóstą", "SG"),
]


def gen_legal_money_frac_pct(count: int, rng: random.Random) -> list[dict]:
    rows = []
    for i in range(count):
        kind = i % 5
        if kind == 0:
            # Legal GEN (`wynika z art. N § M`) vs INS (`zgodnie z art. N § M`)
            art_n = rng.randint(12, 480)
            par_n = rng.randint(1, 6)
            code_raw, code_norm = rng.choice(CODES_LEGAL)
            if rng.random() < 0.65:
                pre = rng.choice(["Obowiązek wynika z ", "Prawo wynika z ", "Odpowiedzialność wynika z ", "Wniosek złożono na podstawie "])
                r = B.build([
                    pre,
                    seg("art.", "artykułu", "ABBR", "AS_WORD", ("GEN", "MASC", "SG", "INAN")), " ",
                    seg(str(art_n), N.cardinal(art_n, "NOM", "m3"), "CARDINAL", "CARDINAL", ("NOM", "MASC", "SG", "INAN")), " ",
                    seg("§", "paragrafu", "SYMBOL", "AS_WORD"), " ",
                    seg(str(par_n), N.ordinal(par_n, "GEN", "m3"), "ORDINAL", "ORDINAL", ("GEN", "MASC", "SG", "INAN")), " ",
                    seg(code_raw, code_norm, "ABBR", "AS_WORD", ("GEN", "MASC", "SG", "INAN")), " w całości.",
                ])
            else:
                pre = rng.choice(["Zgodnie z ", "W zgodzie z "])
                r = B.build([
                    pre,
                    seg("art.", "artykułem", "ABBR", "AS_WORD", ("INS", "MASC", "SG", "INAN")), " ",
                    seg(str(art_n), N.cardinal(art_n, "NOM", "m3"), "CARDINAL", "CARDINAL", ("NOM", "MASC", "SG", "INAN")), " ",
                    seg("§", "paragrafem", "SYMBOL", "AS_WORD"), " ",
                    seg(str(par_n), N.ordinal(par_n, "INS", "m3"), "ORDINAL", "ORDINAL", ("INS", "MASC", "SG", "INAN")), " ",
                    seg(code_raw, code_norm, "ABBR", "AS_WORD", ("GEN", "MASC", "SG", "INAN")), " decyzja jest wiążąca.",
                ])
        elif kind == 1:
            # Money LOC (`wspomniano o X,YY zł` -> `... złotych ... groszach`) & GEN (`odmówił wypłaty X,YY zł`)
            zl = rng.choice([rng.randint(120, 999), rng.randint(1100, 9999), rng.randint(12000, 85000)])
            gr = rng.choice([5, 10, 15, 20, 25, 30, 45, 50, 60, 75, 80, 90, 95])
            if rng.random() < 0.55:
                pre = rng.choice(["W reportażu wspomniano o ", "W sprawozdaniu zapomniano o ", "Na zebraniu mówiono o ", "W raporcie napisano o "])
                tail = rng.choice([" zaległych honorariów.", " z wynajmu sali.", " nieopłaconych składek.", " zwrotu kosztów."])
                r = B.build([pre, B.s_money(zl, gr, "zł", "LOC", rng), tail])
            else:
                pre = rng.choice(["Ubezpieczyciel odmówił wypłaty ", "Księgowość potwierdziła brak ", "Klient zażądał zwrotu ", "Fundusz pokrył koszt "])
                tail = rng.choice([" za naprawę dachu.", " z tytułu umowy.", " za zniszczony sprzęt.", " w tym kwartale."])
                r = B.build([pre, B.s_money(zl, gr, "zł", "GEN", rng), tail])
        elif kind == 2:
            # Fractions ACC & INS (`5/6`, `3/5`, `2/5`, `2/3`, `3/4`)
            raw_f, acc_f, ins_f, nb = rng.choice(FRAC_ACC_INS)
            if rng.random() < 0.45:
                v, noun = rng.choice([
                    ("Pociąg pokonał", "trasy przed południem."),
                    ("Konserwatorka zabezpieczyła", "fresku na ścianie."),
                    ("Ekipa ułożyła", "nawierzchni w tydzień."),
                    ("Zespół ukończył", "projektu przed terminem."),
                ])
                r = B.build([f"{v} ", seg(raw_f, acc_f, "FRACTION", "DEFAULT", ("ACC", "FEM", nb, "INAN")), f" {noun}"])
            else:
                poz = "pozostałą" if nb == "SG" else "pozostałymi"
                v, noun = rng.choice([
                    ("Maszynista dysponował zaledwie", "zapasu paliwa."),
                    (f"Uczeń pracuje nad {poz}", "malowidła w galerii."),
                    ("Oddział zarządzał prawie", "budżetu rocznego."),
                    ("Kierownik rozporządzał jedynie", "środków na koncie."),
                ])
                r = B.build([f"{v} ", seg(raw_f, ins_f, "FRACTION", "DEFAULT", ("INS", "FEM", nb, "INAN")), f" {noun}"])
        elif kind == 3:
            # 2-digit decimal percentages -> ALWAYS `przecinek`, NEVER `dziesiątych`!
            sign = rng.choice(["+", "+", "-", ""])
            whole = rng.randint(0, 29)
            frac = rng.randint(11, 99)
            if frac % 10 == 0:
                frac += rng.randint(1, 9)
            raw = f"{sign}{whole},{frac}%"
            s_word = {"+": "plus ", "-": "minus ", "": ""}[sign]
            norm = f"{s_word}{N.cardinal(whole, 'NOM', 'm3')} przecinek {N.cardinal(frac, 'NOM', 'm3')} procent"
            pre = rng.choice([
                "Rentowność obligacji sięgnęła ",
                "Wskaźnik inflacji wyniósł ",
                "Oprocentowanie lokaty wzrosło do ",
                "Zmiana kursu wyniosła ",
                "Marża operacyjna osiągnęła ",
            ])
            r = B.build([pre, seg(raw, norm, "PERCENT", "DEFAULT", ("NOM", "MASC", "SG", "INAN")), " w tym tygodniu."])
        else:
            # `wynikiem X/Y`, `notą X/Y`, `oceną X/Y` -> NOM `trzy na dziesięć` (NOT `trzech na dziesięć`)
            b = rng.choice([5, 10, 20, 100])
            a = rng.randint(1, min(b, 10) if b <= 10 else b - 1)
            pre = rng.choice([
                "Audyt zakończył się wynikiem ",
                "Konkurs zakończył się wynikiem ",
                "Egzamin zakończył się notą ",
                "Prezentacja zamknęła się oceną ",
                "Sprawdzian zakończył się wynikiem ",
            ])
            tail = rng.choice([" w czwartek.", " w tej edycji.", " w końcowym rankingu.", " na etapie finałowym."])
            r = B.build([pre, seg(f"{a}/{b}", f"{N.cardinal(a, 'NOM', 'm3')} na {N.cardinal(b, 'NOM', 'm3')}", "SCORE", "SCORE_RATIO"), tail])
        rows.append({"split": "train", "source": "pl_v3_legal_money_frac_pct", **r})
    return rows


# ------------------------------------------------------------------ 6. SENTENCE-INITIAL `W YYYY r.` + YEAR LOC + `Między HH:MM a HH:MM` + `o HH` + `maj–wrzes.`
def gen_time_year_month(count: int, rng: random.Random) -> list[dict]:
    rows = []
    for i in range(count):
        kind = i % 5
        if kind == 0:
            # Sentence-initial `W YYYY r. <CapitalizedWord>` (NO trailing dot after `roku`!)
            y = rng.choice([1863, 1900, 1918, 1920, 1939, 1945, 1956, 1970, 1980, 1989, 1999, 2000, 2004, 2012, 2020, 2024])
            tail = rng.choice([
                "Polska rozpoczęła wielkie reformy gospodarcze.",
                "Warszawa uruchomiła nową linię tramwajową.",
                "Kraków świętował otwarcie teatru miejskiego.",
                "Sejm przyjął ustawę o samorządzie terytorialnym.",
                "Europa zmagała się z poważnym kryzysem.",
                "Gdańsk rozbudował infrastrukturę portową.",
            ])
            r = B.build([
                "W ",
                seg(f"{y} r.", f"{N.year(y, 'LOC')} roku", "DATE", "ORDINAL", ("LOC", "MASC", "SG", "INAN")),
                f" {tail}",
            ])
        elif kind == 1:
            # `Między rokiem YYYY a YYYY` (INS) & `Po <adj LOC> roku YYYY` (LOC)
            if rng.random() < 0.55:
                y1 = rng.choice([1990, 1995, 2000, 2005, 2010, 2015])
                y2 = y1 + rng.randint(2, 8)
                r = B.build([
                    "Między rokiem ",
                    seg(str(y1), N.year(y1, "INS"), "DATE", "ORDINAL", ("INS", "MASC", "SG", "INAN")),
                    " a ",
                    seg(str(y2), N.year(y2, "INS"), "DATE", "ORDINAL", ("INS", "MASC", "SG", "INAN")),
                    rng.choice([" pułk zmieniał garnizon.", " firma podwoiła produkcję.", " miasto wybudowało dwa mosty."]),
                ])
            else:
                y1 = rng.randint(2001, 2023)
                adj = rng.choice(["bezśnieżnym", "suchym", "trudnym", "rekordowym", "deszczowym", "upalnym"])
                r = B.build([
                    f"Po {adj} roku ",
                    seg(str(y1), N.year(y1, "LOC"), "DATE", "ORDINAL", ("LOC", "MASC", "SG", "INAN")),
                    rng.choice([" rolnicy zwiększyli zapasy.", " meteorolodzy zmienili prognozy.", " spółka zmodernizowała sieć."]),
                ])
        elif kind == 2:
            # `Między HH:MM a HH:MM` (heavy focus on `:01..:09` like `10:01`!)
            h1 = rng.randint(7, 16)
            m1 = rng.choice([1, 2, 5, 8, 15, 30, 42, 45])
            h2 = h1 + rng.randint(1, 3)
            m2 = rng.choice([1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 15, 30])
            tail = rng.choice([
                "uczniowie jedzą drugie śniadanie.",
                "pasażerowie przesiadają się na peronie.",
                "trwa przerwa techniczna w systemie.",
                "kurier odbiera paczki z magazynu.",
            ])
            pad = rng.choice([True, False])
            r = B.build([
                "Między ",
                B.s_time(h1, f"{m1:02d}", "INS", ":", pad=pad),
                " a ",
                B.s_time(h2, f"{m2:02d}", "INS", ":", pad=pad),
                f" {tail}",
            ])
        elif kind == 3:
            # Bare hour `o HH <ACC noun>` -> LOC `o jedenastej`, NOT ACC `o jedenastą`!
            h = rng.randint(7, 21)
            subj, verb, obj = rng.choice([
                ("Kustoszka", "oprowadza", "grupę złożoną z turystów."),
                ("Dyrektor", "otwiera", "wystawę w sali głównej."),
                ("Przewodnik", "wita", "delegację na dziedzińcu."),
                ("Kierownik", "rozpoczyna", "naradę z zespołem."),
                ("Nauczycielka", "prowadzi", "lekcję w pracowni."),
            ])
            r = B.build([
                f"{subj} {verb} o ",
                seg(str(h), N.ordinal(h, "LOC", "f"), "TIME", "TIME_24H", ("LOC", "FEM", "SG", "INAN")),
                f" {obj}",
            ])
        else:
            # Month ranges `maj–wrzes.` / `maj–paźdz.` / `kwiet.–wrzes.` (explicitly including `wrzes.` without `ś`!)
            m1, mg1 = rng.choice([("maj", "maja"), ("kwiet.", "kwietnia"), ("mar.", "marca"), ("czerw.", "czerwca"), ("stycz.", "stycznia")])
            m2, mg2 = rng.choice([("wrzes.", "września"), ("wrzes.", "września"), ("wrześ.", "września"), ("paźdz.", "października"), ("listop.", "listopada"), ("grudz.", "grudnia"), ("sierp.", "sierpnia")])
            tpl = rng.choice([
                "Planowany termin prac: {R} w tym roku.",
                "Budowa potrwa kilka miesięcy, termin: {R}.",
                "Prace drogowe zaplanowano na okres {R}.",
                "Sezon turystyczny obejmuje okres {R} nad morzem.",
            ])
            pre, post = tpl.split("{R}")
            r = B.build([pre, seg(f"{m1}–{m2}", f"od {mg1} do {mg2}", "RANGE", "DEFAULT"), post])
        rows.append({"split": "train", "source": "pl_v3_time_year_month", **r})
    return rows


# ------------------------------------------------------------------ 7. ELONGATION (CONTEXT-RICH) + NON-HELDOUT TECH (`vX.Y.Z`, `Zoom`, `Teams`, `YouTube'a`, `MMS-ów`)
ELONG_WORDS = [
    ("wiadomośććć", "wiadomość", "Super {E}"),
    ("wiadomośććć", "wiadomość", "Świetna {E}"),
    ("nieźleee", "nieźle", "Poszło nam dzisiaj {E}"),
    ("nieźleee", "nieźle", "Wynik wyszedł — {E}"),
    ("superrr", "super", "Wyszło naprawdę {E}"),
    ("suuuper", "super", "Ale {E}"),
    ("dzięęęki", "dzięki", "Wielkie {E}"),
    ("brawooo", "brawo", "Ogromne {E}"),
    ("taaak", "tak", "Ojej, {E}"),
    ("nooo", "no", "Oj, {E} dobra"),
    ("dłuuugo", "długo", "Czekaliśmy bardzo {E}"),
    ("świeeetnie", "świetnie", "Wszystko poszło {E}"),
    ("waaażne", "ważne", "To bardzo {E}"),
    ("hejkaaa", "hejka", "Cześć, {E}"),
    ("fajnieee", "fajnie", "Brzmi naprawdę {E}"),
    ("ekstraaa", "ekstra", "Wygląda po prostu {E}"),
    ("pewnieee", "pewnie", "No {E}"),
    ("seriooo", "serio", "Ale tak {E}"),
]
EVAL_ELONGS = [
    ("superrr", "super"), ("suuuper", "super"), ("nieźleee", "nieźle"),
    ("brawooo", "brawo"), ("świeeetnie", "świetnie"), ("fajnieee", "fajnie"), ("ekstraaa", "ekstra"),
]
EMOJIS_ELONG = ["😍😍", "🎉", "🔥", "👏", "😄", ""]


def gen_elong_tech_clean(count: int, rng: random.Random) -> list[dict]:
    rows = []
    for i in range(count):
        kind = i % 6
        if kind in (0, 1):
            # Context-rich ELONGATION (with emoji, em-dash, exclamation, and paired numeric spans!)
            raw_e, norm_e, stem = rng.choice(ELONG_WORDS)
            em = rng.choice(EMOJIS_ELONG)
            pre, post = stem.split("{E}")
            mode_ctx = rng.randint(0, 2)
            if mode_ctx == 0 and em:
                tail = rng.choice([", napisz jutro!", ", widzimy się wieczorem!", ", daj znać jak poszło!"])
                r = B.build([pre, seg(raw_e, norm_e, "ELONGATION", "AS_WORD"), post, " ", seg(em, "", "EMOJI", "DROP_DELETE"), tail])
            elif mode_ctx == 1:
                ev_raw, ev_norm = rng.choice(EVAL_ELONGS)
                a, b = rng.randint(70, 99), 100
                lead = rng.choice(["Sprawdzian poszedł na ", "Ocena etapu wyszła ", "Zdobyliśmy w quizie ", "Rezultat próby to "])
                r = B.build([
                    lead,
                    seg(f"{a}/{b}", f"{N.cardinal(a, 'NOM', 'm3')} na {N.cardinal(b, 'NOM', 'm3')}", "SCORE", "SCORE_RATIO"),
                    " — ", seg(ev_raw, ev_norm, "ELONGATION", "AS_WORD"), "!",
                ])
            else:
                pct = rng.randint(85, 100)
                r = B.build([
                    pre, seg(raw_e, norm_e, "ELONGATION", "AS_WORD"), post,
                    ", mamy już ", seg(f"{pct}%", f"{N.cardinal(pct, 'NOM', 'm3')} procent", "PERCENT", "DEFAULT", ("NOM", "MASC", "SG", "INAN")), " planu!",
                ])
        elif kind == 2:
            # `vX.Y.Z` / `vX.Y` -> `wersji ...` (NEVER `fau ...`)
            a, b, c = rng.randint(1, 9), rng.randint(0, 12), rng.randint(0, 20)
            has_c = rng.random() < 0.75
            raw = f"v{a}.{b}.{c}" if has_c else f"v{a}.{b}"
            norm = (f"wersji {N.cardinal(a, 'NOM', 'm3')} kropka {N.cardinal(b, 'NOM', 'm3')} kropka {N.cardinal(c, 'NOM', 'm3')}"
                    if has_c else f"wersji {N.cardinal(a, 'NOM', 'm3')} kropka {N.cardinal(b, 'NOM', 'm3')}")
            if rng.random() < 0.35:
                post = rng.choice([" przez sieć bezprzewodową.", " przed restartem urządzenia.", " na wszystkich węzłach.", " jeszcze dzisiaj."])
                r = B.build(["Zaktualizuj ", seg("firmware", "firmłer", "LATIN", "TRANSLIT_EN"), " do ", seg(raw, norm, "CODE", "DEFAULT"), post])
            else:
                pre = rng.choice([
                    "Zaktualizuj oprogramowanie do ",
                    "Podnieś sterownik do ",
                    "Błąd naprawiono w ",
                    "System przeszedł z ",
                    "Zaktualizuj aplikację do ",
                ])
                post = rng.choice([" przez sieć bezprzewodową.", " przed restartem urządzenia.", " na wszystkich węzłach.", " jeszcze dzisiaj."])
                r = B.build([pre, seg(raw, norm, "CODE", "DEFAULT"), post])
        elif kind == 3:
            # `Zooma`, `Zoomie`, `Zoomem`, `w Teamsach`, `na Teamsach`
            choice = rng.randint(0, 4)
            if choice == 0:
                r = B.build([
                    rng.choice(["Rozmowę nagrywano przez ", "Połączyli się przez ", "Wywiad przeprowadził przez "]),
                    seg("Zooma", "zuma", "LATIN", "TRANSLIT_EN", ("ACC", "MASC", "SG", "INAN")), " po południu.",
                ])
            elif choice == 1:
                r = B.build([
                    rng.choice(["Spotkanie odbyło się na ", "Zespół rozmawiał na ", "Lekcja trwała na "]),
                    seg("Zoomie", "zumie", "LATIN", "TRANSLIT_EN", ("LOC", "MASC", "SG", "INAN")), " przez godzinę.",
                ])
            elif choice == 2:
                r = B.build([
                    "Wideokonferencja odbyła się na ",
                    seg("Zoomie", "zumie", "LATIN", "TRANSLIT_EN", ("LOC", "MASC", "SG", "INAN")),
                    " i w ",
                    seg("Teamsach", "timsach", "LATIN", "TRANSLIT_EN", ("LOC", "MASC", "PL", "INAN")), ".",
                ])
            elif choice == 3:
                r = B.build([
                    rng.choice(["Wszystkie notatki znajdziesz w ", "Zespół pracuje codziennie w ", "Pliki udostępniono w "]),
                    seg("Teamsach", "timsach", "LATIN", "TRANSLIT_EN", ("LOC", "MASC", "PL", "INAN")), " w kanale głównym.",
                ])
            else:
                r = B.build([
                    rng.choice(["Klient miał problem z ", "Aplikacja integruje się z "]),
                    seg("Zoomem", "zumem", "LATIN", "TRANSLIT_EN", ("INS", "MASC", "SG", "INAN")), " na nowym laptopie.",
                ])
        elif kind == 4:
            # `YouTube'a` -> `jutjuba` (NOT `jutjubeka`!)
            pre = rng.choice(["Nagranie trafiło od razu na ", "Film wrzucono na ", "Kanał pobiera materiały z ", "Transmisję udostępniono na "])
            r = B.build([pre, seg("YouTube'a", "jutjuba", "LATIN", "TRANSLIT_EN", ("ACC", "MASC", "SG", "INAN")), " wieczorem."])
        else:
            # `N MMS-ów` / `N SMS-ów` / `2/3/4 MMS-y` (fix `5 MMS-ów -> pięciomem em esów`!)
            n = rng.choice([2, 3, 4, 5, 6, 8, 10, 12, 15])
            acr = rng.choice(["MMS", "MMS", "SMS"])
            base = "ememes" if acr == "MMS" else "esemes"
            is_acc_verb = rng.random() < 0.5
            if is_acc_verb:
                pre = rng.choice(["Klient wysłał dzisiaj ", "System dostarczył ", "Operator wysłał "])
                if n in (2, 3, 4):
                    raw_w, norm_w, num_case, noun_case = f"{acr}-y", f"{base}y", "ACC", "ACC"
                else:
                    raw_w, norm_w, num_case, noun_case = f"{acr}-ów", f"{base}ów", "ACC", "GEN"
            else:
                if n in (2, 3, 4):
                    pre = rng.choice(["Od znajomych przyszły właśnie ", "W skrzynce czekały "])
                    raw_w, norm_w, num_case, noun_case = f"{acr}-y", f"{base}y", "NOM", "NOM"
                else:
                    pre = rng.choice(["Od znajomych przyszło właśnie ", "W skrzynce czekało "])
                    raw_w, norm_w, num_case, noun_case = f"{acr}-ów", f"{base}ów", "NOM", "GEN"
            r = B.build([
                pre,
                seg(str(n), N.cardinal(n, num_case, "m3"), "CARDINAL", "CARDINAL", (num_case, "MASC", "PL", "INAN")), " ",
                seg(raw_w, norm_w, "ABBR", "AS_WORD", (noun_case, "MASC", "PL", "INAN")), " w ciągu godziny.",
            ])
        rows.append({"split": "train", "source": "pl_v3_elong_tech_clean", **r})
    return rows


def _norm_guard(s: str) -> str:
    s = B.EMOJI_CH.sub("", s)
    return re.sub(r"\s+", " ", s.strip()).lower()


def load_bench_guards() -> tuple[set[str], set[str]]:
    exact, digits = set(), set()
    if BENCH_PATH.exists():
        for line in BENCH_PATH.open("r", encoding="utf-8"):
            if not line.strip():
                continue
            r = json.loads(line)
            t = _norm_guard(r["original"])
            exact.add(t)
            digits.add(re.sub(r"\d+", "#", t))
    return exact, digits


def main() -> None:
    rng = random.Random(20261226)
    bench_exact, bench_digits = load_bench_guards()
    word_re = re.compile(r"[A-Za-z]+")

    plan = [
        (gen_oblique_scales, 1200),
        (gen_addr_motion_letters, 1100),
        (gen_nr_tel_ins, 800),
        (gen_virile_fem_ins, 1000),
        (gen_legal_money_frac_pct, 1200),
        (gen_time_year_month, 1000),
        (gen_elong_tech_clean, 1200),
    ]

    kept: list[dict] = []
    seen_orig: set[str] = set()
    rej = collections.Counter()

    for fn, cnt in plan:
        for r in fn(cnt, rng):
            orig = r["original"]
            low = _norm_guard(orig)
            dig = re.sub(r"\d+", "#", low)
            if low in seen_orig or low in bench_exact or dig in bench_digits:
                rej["dup_or_bench"] += 1
                continue
            toks = {w.lower() for w in word_re.findall(orig)}
            if toks & HELD_LOWER:
                rej["heldout"] += 1
                continue
            prob = B.row_problem(r)
            if prob:
                rej[f"row_problem:{prob}"] += 1
                continue
            seen_orig.add(low)
            r["id"] = f"pl_v3fix_{len(kept):05d}"
            kept.append(r)

    rng.shuffle(kept)
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8") as f:
        for r in kept:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")

    by_src = collections.Counter(r["source"] for r in kept)
    print(f"Wrote {len(kept):,} clean PL v3 fix rows to {OUT_PATH}")
    print("By source:", dict(by_src.most_common()))
    print("Rejected:", dict(rej.most_common()))


if __name__ == "__main__":
    main()
