#!/usr/bin/env python3
"""Programmatic generator for Polish 2nd-order TTS edge cases (`data/normalizer_pl/edge2_pl.jsonl`):
  1. Compound numeral-hyphen adjectives (`3-letni`, `5-gwiazdkowy`, `2-pokojowe`, `10-minutowy`, `24-godzinny`, `30-procentowy`, `2-litrowy`, `100-lecie`)
  2. Compound currency-per-unit rates (`14 500 zł/m²`, `35 zł/h`, `6,49 zł/l`, `49 zł/mies.`, `85 zł/os.`, `12,50 zł/kg`)
  3. Weekday schedule ranges (`pon.–pt. 8:00–16:00`, `pn.–sob.`, `sob. 9:00–13:00`) + rooms (`pok. 205`, `gab. 14`)
  4. Lettered building numbers (`ul. Długa 12A`, `4B/12`), IPv4 (`192.168.1.1`), `https://` URLs
  5. Legal `Art. X § Y` / `ust. Z pkt W`, signed percents & temp ranges (`+3,5%`, `-2,4%`, `od -5 do +3 °C`),
     sports rounds (`1/4 finału`, `1/8 finału`), `m/s²`/`kWh/rok`, and emoji glued directly to digits (`🌡️21,5 °C`, `🔋15%`).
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

import pl_emoji  # noqa: E402
import pl_numerals as N  # noqa: E402
import pllib as B  # noqa: E402
import v1_verify as V  # noqa: E402

OUT_PATH = B.DATA / "edge2_pl.jsonl"
NA4 = B.NA4


def seg(raw: str, norm: str, cls: str, mode: str, lab=NA4) -> B.Seg:
    return B.Seg(raw, norm, cls, mode, lab)


def _split(tpls: list, split: str) -> list:
    n = len(tpls)
    if n <= 3:
        return tpls
    nv = max(1, n // 8)
    nt = max(1, n // 8)
    if split == "val":
        return tpls[:nv]
    if split == "test":
        return tpls[nv : nv + nt]
    return tpls[nv + nt :]


# ------------------------------------------------------------------ 1. COMPOUND NUMERAL-HYPHEN ADJECTIVES
# (raw, norm, case, gender, number, noun_phrase)
ADJ_ITEMS = [
    ("2-pokojowe", "dwupokojowe", "ACC", "NEUT", "SG", "mieszkanie na parterze"),
    ("3-pokojowe", "trzypokojowe", "ACC", "NEUT", "SG", "mieszkanie z balkonem"),
    ("4-pokojowe", "czteropokojowe", "ACC", "NEUT", "SG", "mieszkanie w centrum"),
    ("2-letni", "dwuletni", "NOM", "MASC", "SG", "okres gwarancji producenta"),
    ("3-letni", "trzyletni", "NOM", "MASC", "SG", "program stypendialny"),
    ("5-letni", "pięcioletni", "NOM", "MASC", "SG", "plan modernizacji sieci"),
    ("10-letni", "dziesięcioletni", "NOM", "MASC", "SG", "kontrakt serwisowy"),
    ("18-letnia", "osiemnastoletnia", "NOM", "FEM", "SG", "zawodniczka z Krakowa"),
    ("20-letnia", "dwudziestoletnia", "NOM", "FEM", "SG", "tradycja tego festiwalu"),
    ("5-gwiazdkowy", "pięciogwiazdkowy", "NOM", "MASC", "SG", "hotel nad morzem"),
    ("4-gwiazdkowy", "czterogwiazdkowy", "NOM", "MASC", "SG", "ośrodek wypoczynkowy"),
    ("3-gwiazdkowy", "trzygwiazdkowy", "NOM", "MASC", "SG", "pensjonat w górach"),
    ("10-minutowy", "dziesięciominutowy", "NOM", "MASC", "SG", "spacer do przystanku"),
    ("15-minutowy", "piętnastominutowy", "NOM", "MASC", "SG", "film dokumentalny"),
    ("30-minutowy", "trzydziestominutowy", "NOM", "MASC", "SG", "trening poranny"),
    ("24-godzinny", "dwudziestoczterogodzinny", "NOM", "MASC", "SG", "dyżur techniczny"),
    ("12-godzinny", "dwunastogodzinny", "NOM", "MASC", "SG", "czas pracy baterii"),
    ("2-litrowy", "dwulitrowy", "NOM", "MASC", "SG", "silnik benzynowy"),
    ("3-litrowy", "trzylitrowy", "NOM", "MASC", "SG", "dzbanek filtrujący"),
    ("5-litrowy", "pięciolitrowy", "NOM", "MASC", "SG", "kanister na paliwo"),
    ("20-procentowy", "dwudziestoprocentowy", "NOM", "MASC", "SG", "wzrost sprzedaży"),
    ("30-procentowy", "trzydziestoprocentowy", "NOM", "MASC", "SG", "rabat sezonowy"),
    ("50-procentowy", "pięćdziesięcioprocentowy", "NOM", "MASC", "SG", "udział w rynku"),
    ("50-metrowy", "pięćdziesięciometrowy", "NOM", "MASC", "SG", "basen olimpijski"),
    ("100-metrowy", "stumetrowy", "NOM", "MASC", "SG", "odcinek trasy"),
    ("100-lecie", "stulecie", "ACC", "NEUT", "SG", "odzyskania niepodległości"),
    ("50-lecie", "pięćdziesięciolecie", "ACC", "NEUT", "SG", "istnienia teatru"),
]
ADJ_TPLS_NOM = [
    "Od przyszłego miesiąca rusza {A} {NP}.",
    "W katalogu wyróżnia się {A} {NP}.",
    "Goście bardzo chwalą {A} {NP}.",
    "Na liście nowości znalazł się {A} {NP}.",
    "Wszystkich ucieszył {A} {NP}.",
    "W raporcie dokładnie opisano {A} {NP}.",
]
ADJ_TPLS_NEUT = [
    "Rodzina wynajęła {A} {NP} blisko parku.",
    "W ogłoszeniu pojawiło się {A} {NP}.",
    "Deweloper oddał do użytku {A} {NP}.",
    "Na rynku szybko sprzedano {A} {NP}.",
    "Miasto uroczyście obchodziło {A} {NP}.",
    "Instytut przygotował wystawę na {A} {NP}.",
]


def gen_compound_adj(split: str, count: int, rng: random.Random) -> list[dict]:
    tn = _split(ADJ_TPLS_NOM, split)
    tne = _split(ADJ_TPLS_NEUT, split)
    rows = []
    for _ in range(count):
        raw, norm, c, g, nb, np = rng.choice(ADJ_ITEMS)
        if g == "NEUT":
            tpl = rng.choice(tne)
            if "100-lecie" in raw or "50-lecie" in raw:
                tpl = rng.choice([t for t in tne if "obchodziło" in t or "wystawę" in t] or tne)
            else:
                tpl = rng.choice([t for t in tne if "obchodziło" not in t and "wystawę" not in t] or tne)
        else:
            tpl = rng.choice(tn)
            if g == "FEM":
                tpl = rng.choice([t for t in tn if "rusza" in t or "wyróżnia" in t or "chwalą" in t] or tn)
        # Keep case exact for ACC inanimate / NOM
        c_use = "ACC" if ("chwalą" in tpl or "opisano" in tpl or "wynajęła" in tpl or "oddał" in tpl or "sprzedano" in tpl or "obchodziło" in tpl or "na {A}" in tpl) else "NOM"
        if g == "FEM" and c_use == "ACC":
            continue
        pre, post = tpl.replace("{NP}", np).split("{A}")
        r = B.build([pre, seg(raw, norm, "CARDINAL", "AS_WORD", (c_use, g, nb, "INAN")), post])
        rows.append({"split": split, "source": "pl_edge2_adj", **r})
    return rows


# ------------------------------------------------------------------ 2. COMPOUND CURRENCY-PER-UNIT RATES
RATE_TPLS = [
    ("Średnia cena mieszkania w tej dzielnicy wynosi {R}.", "m2"),
    ("Nowe lokale użytkowe kosztują średnio {R}.", "m2"),
    ("Stawka godzinowa dla konsultanta wynosi {R} brutto.", "h"),
    ("Za pracę w sobotę pracodawca płaci {R}.", "h"),
    ("Na stacji przy trasie paliwo kosztuje dziś {R}.", "l"),
    ("W hurtowni cena oleju opałowego wynosi {R}.", "l"),
    ("Miesięczny abonament za pakiet rodzinny to {R}.", "mies"),
    ("Opłata za miejsce parkingowe wynosi {R}.", "mies"),
    ("Bilet grupowy na rejs po zatoce kosztuje {R}.", "os"),
    ("Nocleg ze śniadaniem w schronisku to {R}.", "os"),
    ("Świeże czereśnie na targu kosztują dziś {R}.", "kg"),
    ("Ręcznie robione świece sprzedajemy po {R}.", "szt"),
]


def _zl_nom_pl(n: int) -> str:
    if n == 1:
        return "jeden złoty"
    mod10, mod100 = n % 10, n % 100
    if 2 <= mod10 <= 4 and not (12 <= mod100 <= 14):
        return f"{N.cardinal(n, 'NOM', 'm3')} złote"
    return f"{N.cardinal(n, 'NOM', 'm3')} złotych"


def _gr_nom_pl(n: int) -> str:
    if n == 1:
        return "jeden grosz"
    mod10, mod100 = n % 10, n % 100
    if 2 <= mod10 <= 4 and not (12 <= mod100 <= 14):
        return f"{N.cardinal(n, 'NOM', 'm3')} grosze"
    return f"{N.cardinal(n, 'NOM', 'm3')} groszy"


def gen_rates(split: str, count: int, rng: random.Random) -> list[dict]:
    tpls = _split(RATE_TPLS, split)
    rows = []
    for _ in range(count):
        tpl, kind = rng.choice(tpls)
        if kind == "m2":
            v = rng.randint(65, 240) * 100
            raw = f"{v:,}".replace(",", " ") + " zł/m²"
            norm = f"{_zl_nom_pl(v)} za metr kwadratowy"
        elif kind == "h":
            v = rng.randint(28, 190)
            u = rng.choice(["zł/h", "zł/godz."])
            raw = f"{v} {u}"
            norm = f"{_zl_nom_pl(v)} za godzinę"
        elif kind == "l":
            a, b = rng.randint(4, 12), rng.randint(10, 99)
            raw = f"{a},{b} zł/l"
            norm = f"{_zl_nom_pl(a)} {_gr_nom_pl(b)} za litr"
        elif kind == "mies":
            v = rng.randint(19, 350)
            raw = f"{v} zł/mies."
            norm = f"{_zl_nom_pl(v)} za miesiąc"
        elif kind == "os":
            v = rng.randint(25, 290)
            raw = f"{v} zł/os."
            norm = f"{_zl_nom_pl(v)} za osobę"
        elif kind == "kg":
            v = rng.randint(6, 85)
            raw = f"{v} zł/kg"
            norm = f"{_zl_nom_pl(v)} za kilogram"
        else:
            v = rng.randint(5, 95)
            raw = f"{v} zł/szt."
            norm = f"{_zl_nom_pl(v)} za sztukę"
        pre, post = tpl.split("{R}")
        c_rate = "NOM" if " to " in tpl else "ACC"
        r = B.build([pre, seg(raw, norm, "MEASURE", "DEFAULT", (c_rate, "MASC", "PL", "INAN")), post])
        rows.append({"split": split, "source": "pl_edge2_rates", **r})
    return rows


# ------------------------------------------------------------------ 3. WEEKDAYS & ROOMS (`pon.–pt.`, `pok. 205`, `gab. 14`)
WD_RANGES = [
    ("pon.–pt.", "od poniedziałku do piątku"),
    ("pn.–pt.", "od poniedziałku do piątku"),
    ("pn.–sob.", "od poniedziałku do soboty"),
    ("wt.–pt.", "od wtorku do piątku"),
    ("wt.–ndz.", "od wtorku do niedzieli"),
    ("śr.–ndz.", "od środy do niedzieli"),
]
SCHED_TPLS = [
    "Biuro obsługi klienta czynne jest {WD} w godzinach {TR}.",
    "Rejestracja pacjentów działa {WD} od {T1} do {T2} w {RM}.",
    "Wnioski przyjmujemy {WD} w {RM} na drugim piętrze.",
    "Punkt odbioru paczek otwarty jest {WD} w godzinach {TR}.",
    "Konsultacje odbywają się {WD} od {T1} do {T2} w {RM}.",
    "Kasa urzędu przyjmuje interesantów {WD} w {RM}.",
    "Biblioteka osiedlowa zaprasza czytelników {WD} w godzinach {TR}.",
    "Dyżury prawne prowadzone są {WD} w {RM} bez zapisów.",
]


def gen_sched(split: str, count: int, rng: random.Random) -> list[dict]:
    tpls = _split(SCHED_TPLS, split)
    rows = []
    for _ in range(count):
        tpl = rng.choice(tpls)
        wd_r, wd_n = rng.choice(WD_RANGES)
        h1 = rng.randint(7, 10)
        h2 = rng.randint(15, 20)
        t1_r, t1_n = f"{h1}:00", N.ordinal(h1, "GEN", "f")
        t2_r, t2_n = f"{h2}:00", N.ordinal(h2, "GEN", "f")
        tr_r = f"{t1_r}–{t2_r}"
        tr_n = f"od {t1_n} do {t2_n}"
        rm_k = rng.choice([("pok.", "pokoju"), ("gab.", "gabinecie")])
        rm_n = rng.randint(1, 320)
        rm_raw = f"{rm_k[0]} {rm_n}"
        rm_norm = f"{rm_k[1]} {N.cardinal(rm_n, 'NOM', 'm3')}"
        parts = []
        for tok in re.split(r"(\{WD\}|\{TR\}|\{T1\}|\{T2\}|\{RM\})", tpl):
            if tok == "{WD}":
                parts.append(seg(wd_r, wd_n, "RANGE", "AS_WORD"))
            elif tok == "{TR}":
                parts.append(seg(tr_r, tr_n, "RANGE", "TIME_24H", ("GEN", "FEM", "SG", "INAN")))
            elif tok == "{T1}":
                parts.append(seg(t1_r, t1_n, "TIME", "TIME_24H", ("GEN", "FEM", "SG", "INAN")))
            elif tok == "{T2}":
                parts.append(seg(t2_r, t2_n, "TIME", "TIME_24H", ("GEN", "FEM", "SG", "INAN")))
            elif tok == "{RM}":
                parts.append(seg(rm_raw, rm_norm, "ABBR", "DEFAULT", ("LOC", "MASC", "SG", "INAN")))
            else:
                parts.append(tok)
        r = B.build(parts)
        rows.append({"split": split, "source": "pl_edge2_sched", **r})
    return rows


# ------------------------------------------------------------------ 4. LETTERED BUILDINGS, IPv4, HTTPS, LEGAL, SIGNED PCT/TEMP, SPORTS, GLUED EMOJI
STREETS_PL = ["Długiej", "Polnej", "Lipowej", "Słonecznej", "Kwiatowej", "Ogrodowej", "Szkolnej", "Leśnej"]
LET_MAP = {"A": "a", "B": "be", "C": "ce", "D": "de", "E": "e"}
MISC2_TPLS = [
    ("Kancelaria mieści się przy ul. {ST} {BL} obok parku.", "bld"),
    ("Kurier zostawił paczkę pod adresem ul. {ST} {BL} rano.", "bld"),
    ("Serwer lokalny odpowiada pod adresem {IP} w sieci biurowej.", "ip"),
    ("Zdalna brama skonfigurowana na {IP} działa bez zakłóceń.", "ip"),
    ("Szczegóły promocji opublikowano na stronie {UR} dzisiaj.", "url"),
    ("Formularz zgłoszeniowy znajdziesz pod adresem {UR} wieczorem.", "url"),
    ("Sąd powołał się na {ART} oraz {UST} kodeksu karnego.", "leg"),
    ("W uzasadnieniu wskazano {ART} w związku z {UST} tej ustawy.", "leg"),
    ("Inflacja zmieniła się o {PCT} w ujęciu miesięcznym.", "pct"),
    ("Kwartalny wskaźnik produkcji wyniósł dokładnie {PCT}.", "pct"),
    ("Synoptycy zapowiadają w nocy wahania {TRG} na południu.", "trg"),
    ("Temperatura w górach utrzyma się w przedziale {TRG}.", "trg"),
    ("Reprezentacja awansowała do {RND} mistrzostw Europy.", "rnd"),
    ("Bilety na mecz {RND} wyprzedały się w godzinę.", "rnd"),
    ("Czujnik zmierzył przyspieszenie {ACC} podczas hamowania.", "acc"),
    ("{EM}{VAL} pokazał czujnik ścienny w salonie.", "emo"),
    ("{EM}{PCT2} baterii pozostało w sterowniku bramy.", "emo2"),
]


def gen_misc2(split: str, count: int, rng: random.Random) -> list[dict]:
    tpls = _split(MISC2_TPLS, split)
    doms = [("przyklad.pl", "przykład kropka pe el"), ("urzad.gov.pl", "urząd kropka gow kropka pe el"), ("sklep.pl", "sklep kropka pe el"), ("pogoda.pl", "pogoda kropka pe el"), ("biblioteka.pl", "biblioteka kropka pe el")]
    paths = ["oferta", "kontakt", "pomoc", "cennik", "regulamin", "wyniki"]
    rows = []
    for _ in range(count):
        tpl, kind = rng.choice(tpls)
        st = rng.choice(STREETS_PL)
        bn = rng.randint(1, 99)
        bl = rng.choice(list(LET_MAP))
        if rng.random() < 0.5:
            apt = rng.randint(1, 45)
            bl_r = f"{bn}{bl}/{apt}"
            bl_n = f"{N.cardinal(bn, 'NOM', 'm3')} {LET_MAP[bl]} przez {N.cardinal(apt, 'NOM', 'm3')}"
        else:
            bl_r = f"{bn}{bl}"
            bl_n = f"{N.cardinal(bn, 'NOM', 'm3')} {LET_MAP[bl]}"
        ip_o = [rng.choice([192, 172, 10]), rng.choice([168, 16, 0, 1]), rng.randint(0, 25), rng.randint(1, 254)]
        ip_r = ".".join(map(str, ip_o))
        ip_n = " kropka ".join(N.cardinal(x, "NOM", "m3") for x in ip_o)
        dom_r, dom_n = rng.choice(doms)
        pth = rng.choice(paths)
        ur_r = f"https://{dom_r}/{pth}"
        ur_n = f"ha te te pe es dwukropek ukośnik ukośnik {dom_n} ukośnik {pth}"
        an = rng.randint(10, 290)
        pn = rng.randint(1, 5)
        un = rng.randint(1, 6)
        kn = rng.randint(1, 8)
        art_r = f"art. {an} § {pn}"
        art_n = f"artykuł {N.cardinal(an, 'NOM', 'm3')} paragraf {N.ordinal(pn, 'NOM', 'm3')}"
        ust_r = f"ust. {un} pkt {kn}"
        ust_n = f"ustęp {N.ordinal(un, 'NOM', 'm3')} punkt {N.ordinal(kn, 'NOM', 'm3')}"
        sn = rng.choice(["+", "-"])
        pa, pb = rng.randint(0, 12), rng.randint(1, 9)
        pct_r = f"{sn}{pa},{pb}%"
        pct_n = f"{'plus' if sn == '+' else 'minus'} {N.decimal(f'{pa},{pb}')} procent"
        tlo = rng.randint(1, 15)
        thi = rng.randint(1, 12)
        st_u = "stopnia" if thi == 1 else "stopni"
        rnd_r, rnd_n = rng.choice([("1/4 finału", "jednej czwartej finału"), ("1/8 finału", "jednej ósmej finału"), ("1/16 finału", "jednej szesnastej finału")])
        aa, ab = rng.randint(1, 12), rng.randint(1, 9)
        acc_r = f"{aa},{ab} m/s²"
        acc_n = f"{N.decimal(f'{aa},{ab}')} metra na sekundę kwadrat"
        em_r = rng.choice(pl_emoji.pool(split, rng))
        va, vb = rng.randint(15, 29), rng.randint(0, 9)
        val_r = f"{va},{vb} °C"
        val_n = f"{N.decimal(f'{va},{vb}')} stopnia Celsjusza"
        p2 = rng.randint(5, 99)
        p2_r = f"{p2}%"
        p2_n = f"{N.cardinal(p2, 'NOM', 'm3')} procent"

        cur = tpl.replace("{ST}", st)
        parts = []
        for tok in re.split(r"(\{BL\}|\{IP\}|\{UR\}|\{ART\}|\{UST\}|\{PCT\}|\{TRG\}|\{RND\}|\{ACC\}|\{EM\}|\{VAL\}|\{PCT2\})", cur):
            if tok == "{BL}":
                parts.append(seg(bl_r, bl_n, "CODE", "DEFAULT"))
            elif tok == "{IP}":
                parts.append(seg(ip_r, ip_n, "CODE", "DEFAULT"))
            elif tok == "{UR}":
                parts.append(seg(ur_r, ur_n, "URL", "DEFAULT"))
            elif tok == "{ART}":
                parts.append(seg(art_r, art_n, "ABBR", "DEFAULT", ("ACC", "MASC", "SG", "INAN")))
            elif tok == "{UST}":
                if "w związku z {UST}" in cur:
                    parts.append(seg(ust_r, f"ustępem {N.ordinal(un, 'INS', 'm3')} punktem {N.ordinal(kn, 'INS', 'm3')}", "ABBR", "DEFAULT", ("INS", "MASC", "SG", "INAN")))
                else:
                    parts.append(seg(ust_r, ust_n, "ABBR", "DEFAULT", ("ACC", "MASC", "SG", "INAN")))
            elif tok == "{PCT}":
                parts.append(seg(pct_r, pct_n, "PERCENT", "DEFAULT", ("ACC", "MASC", "SG", "INAN")))
            elif tok == "{TRG}":
                parts.extend([
                    "od ",
                    seg(f"-{tlo}", f"minus {N.cardinal(tlo, 'GEN', 'm3')}", "CARDINAL", "DEFAULT", ("GEN", "MASC", "SG" if tlo == 1 else "PL", "INAN")),
                    " do ",
                    seg(f"+{thi} °C", f"plus {N.cardinal(thi, 'GEN', 'm3')} {st_u} Celsjusza", "MEASURE", "DEFAULT", ("GEN", "MASC", "SG" if thi == 1 else "PL", "INAN")),
                ])
            elif tok == "{RND}":
                # keep "finału" outside span!
                fr_raw, fr_say = rnd_r.split(" ")[0], rnd_n.rsplit(" ", 1)[0]
                parts.extend([seg(fr_raw, fr_say, "FRACTION", "DEFAULT", ("GEN", "FEM", "SG", "INAN")), " finału"])
            elif tok == "{ACC}":
                parts.append(seg(acc_r, acc_n, "MEASURE", "DEFAULT", ("ACC", "MASC", "SG", "INAN")))
            elif tok == "{EM}":
                parts.append(seg(em_r, "", "EMOJI", "DROP_DELETE"))
            elif tok == "{VAL}":
                parts.append(seg(val_r, val_n, "MEASURE", "DEFAULT", ("NOM", "MASC", "SG", "INAN")))
            elif tok == "{PCT2}":
                parts.append(seg(p2_r, p2_n, "PERCENT", "DEFAULT", ("NOM", "MASC", "PL", "INAN")))
            else:
                parts.append(tok)
        # Also annotate "ul." in bld templates!
        if kind == "bld":
            new_p = []
            for x in parts:
                if isinstance(x, str) and "ul." in x:
                    a, b = x.split("ul.", 1)
                    c_ul = "LOC" if "przy " in a else "GEN"
                    new_p.extend([a, seg("ul.", "ulicy", "ABBR", "AS_WORD", (c_ul, "FEM", "SG", "INAN")), b])
                else:
                    new_p.append(x)
            parts = new_p
        r = B.build(parts)
        rows.append({"split": split, "source": "pl_edge2_misc", **r})
    return rows


def main():
    B.DATA.mkdir(parents=True, exist_ok=True)
    rng = random.Random(20261225)
    gens = [
        (gen_compound_adj, 800, 35, 35),
        (gen_rates, 900, 40, 40),
        (gen_sched, 800, 35, 35),
        (gen_misc2, 1400, 60, 60),
    ]
    all_rows, bad = [], Counter()
    for sp, qidx in (("train", 1), ("val", 2), ("test", 3)):
        seen, sp_rows = set(), []
        for fn, qt, qv, qte in gens:
            for r in fn(sp, [0, qt, qv, qte][qidx], rng):
                if r["original"] in seen:
                    continue
                tmp = {"id": "tmp", "split": sp, "source": r["source"], "original": r["original"], "verbalized": r["verbalized"], "spans": r["spans"]}
                if B.row_problem(tmp) or V.check(tmp):
                    bad[str(B.row_problem(tmp) or V.check(tmp)[0])[:45]] += 1
                    continue
                seen.add(r["original"])
                sp_rows.append(r)
        for i, r in enumerate(sp_rows):
            r["id"] = f"pl_edge2_{sp[:2]}{i:05d}"
            all_rows.append(r)
    OUT_PATH.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in all_rows) + "\n", encoding="utf-8")
    print(f"Wrote {len(all_rows):,} verified Polish 2nd-order rows -> {OUT_PATH}")
    print("By split:", dict(Counter(r["split"] for r in all_rows)))
    print("By source:", dict(Counter(r["source"] for r in all_rows).most_common()))
    if bad:
        print("REJECTED:", dict(bad))


if __name__ == "__main__":
    main()
