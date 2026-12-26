#!/usr/bin/env python3
"""Programmatic generator for the 8 Polish (`pl`) edge-case gaps:
  1. Postal codes (`00-950 Warszawa`, `31-154 Kraków`) — NOT ranges!
  2. Business & legal abbreviations (`sp. z o.o.`, `S.A.`, `Dz. U.`, `k.p.k.`, `k.c.`, `k.k.`)
  3. Roads & trains (`A1`, `A4`, `S7`, `DK7`, `DW801`, `IC 1310`, `EIP 3500`, `TLK 38104`)
  4. Context 1-letter dotted abbreviations (`g. 18:00`, `s. 45`, `l. 90.`, `k. Krakowa`, `ws.`, `bm.`)
  5. Blood pressure (`120/80 mmHg` -> `na`) & idiomatic slashes/products (`24/7`, `50/50`, `4×4`)
  6. Tech, solar & signed designations (`kWp`, `5G`, `4K`, `USB-C`, `18+`, `50+`, `~50`)
  7. Inflected `tzw.` (`tak zwany`, `tak zwana`, `tak zwane`, `tak zwanego`, `tak zwanej`, `tak zwanych`, `tak zwanym`)
  8. Unicode vulgar fractions (`½`, `¼`, `¾`, `⅓`, `⅔`) & `1,5` (`półtora` / `półtorej`)

Strictly disjoint carrier templates across train / val / test, validated with `pllib.row_problem()`.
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

OUT_PATH = B.DATA / "edgecases_pl.jsonl"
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


def _postal_norm(a: str, b: str) -> str:
    # Strict digit-by-digit (matches DIGIT_BY_DIGIT mode and never sounds like a range)
    return " ".join(N.cardinal(int(c), "NOM", "m3") for c in (a + b))


# ------------------------------------------------------------------ 1. POSTAL CODES
CITIES_POST = [
    ("Warszawa", "00"), ("Warszawa", "02"), ("Kraków", "31"), ("Kraków", "30"),
    ("Gdańsk", "80"), ("Wrocław", "50"), ("Poznań", "61"), ("Łódź", "90"),
    ("Szczecin", "70"), ("Lublin", "20"), ("Katowice", "40"), ("Białystok", "15"),
    ("Bydgoszcz", "85"), ("Rzeszów", "35"), ("Toruń", "87"), ("Olsztyn", "10"),
]
POSTAL_TPLS = [
    "Prosimy odesłać podpisany formularz na adres {PC} {CT}.",
    "Przesyłka polecona dotarła wczoraj do sortowni {PC} {CT}.",
    "Nowy punkt odbioru paczek działa pod kodem {PC} {CT}.",
    "Na fakturze widnieje siedziba firmy {PC} {CT}.",
    "Urząd skarbowy właściwy dla kodu {PC} {CT} pracuje do piątej.",
    "Kurier doręczył dokumenty na kod pocztowy {PC} {CT}.",
    "Zgłoszenia pisemne przyjmuje biuro pod adresem {PC} {CT}.",
    "W rejestrze wpisano adres korespondencyjny {PC} {CT}.",
]


def gen_postal(split: str, count: int, rng: random.Random) -> list[dict]:
    tpls = _split(POSTAL_TPLS, split)
    rows = []
    for _ in range(count):
        city, pref = rng.choice(CITIES_POST)
        suf = f"{rng.randint(1, 999):03d}"
        raw = f"{pref}-{suf}"
        norm = _postal_norm(pref, suf)
        pre, post = rng.choice(tpls).replace("{CT}", city).split("{PC}")
        r = B.build([pre, seg(raw, norm, "DIGITS", "DIGIT_BY_DIGIT"), post])
        rows.append({"split": split, "source": "pl_edge_postal", **r})
    return rows


# ------------------------------------------------------------------ 2. BUSINESS & LEGAL ABBR (`sp. z o.o.`, `S.A.`, `Dz. U.`, `k.p.k.`, `k.c.`, `k.k.`)
FIRMS = [
    "Budimex", "Polenergia", "Orlen", "Nowa Era", "SolarTech", "AgroPol", "TransLog", "Medica",
    "HydroBud", "EuroNet", "BalticPort", "TechPol", "BioFarm", "KrakBud", "WawelGroup", "NordWind",
    "Vistula", "KaroMed", "ProLine", "MaxTrans", "EkoDom", "MetalPol", "OptiGrid", "AlbaSoft",
]
BIZ_CITIES = ["Gdańsku", "Warszawie", "Krakowie", "Poznaniu", "Wrocławiu", "Łodzi", "Lublinie", "Katowicach"]
BIZ_LEGAL_TPLS = [
    ("Umowę podpisała firma {F} {SP} z siedzibą w {CT}.", "sp_nom"),
    ("Zarząd spółki {F} {SPG} ogłosił wyniki za ostatni kwartał w {CT}.", "sp_gen"),
    ("Akcje {F} {SAG} zyskały dzisiaj na sesji w {CT}.", "sa_gen"),
    ("Współpracujemy od lat z {F} {SAI} przy projektach w {CT}.", "sa_ins"),
    ("Nowe rozporządzenie opublikowano w {DZU} dla odbiorców w {CT}.", "dzu_loc"),
    ("Zmiana weszła w życie zgodnie z {DZU} na wniosek firmy {F}.", "dzu_ins"),
    ("Obrońca firmy {F} powołał się na przepis {KPK} w złożonym wniosku.", "kpk_gen"),
    ("Sąd cywilny w {CT} zastosował regułę z {KC} w sporze z {F}.", "kc_gen"),
    ("Prokurator w {CT} przywołał kwalifikację z {KK} podczas rozprawy.", "kk_gen"),
    ("Pełnomocnik {F} {SPG} odwołał się do zapisu {KC} w {CT}.", "mix"),
]


def gen_biz_legal(split: str, count: int, rng: random.Random) -> list[dict]:
    tpls = _split(BIZ_LEGAL_TPLS, split)
    rows = []
    for _ in range(count):
        tpl, _ = rng.choice(tpls)
        firm = rng.choice(FIRMS)
        ct = rng.choice(BIZ_CITIES)
        cur = tpl.replace("{F}", firm).replace("{CT}", ct)
        parts = []
        for tok in re.split(r"(\{SP\}|\{SPG\}|\{SA\}|\{SAG\}|\{SAI\}|\{DZU\}|\{KPK\}|\{KC\}|\{KK\})", cur):
            if tok == "{SP}":
                parts.append(seg("sp. z o.o.", "spółka z ograniczoną odpowiedzialnością", "ABBR", "AS_WORD", ("NOM", "FEM", "SG", "INAN")))
            elif tok == "{SPG}":
                parts.append(seg("sp. z o.o.", "spółki z ograniczoną odpowiedzialnością", "ABBR", "AS_WORD", ("GEN", "FEM", "SG", "INAN")))
            elif tok == "{SA}":
                parts.append(seg("S.A.", "spółka akcyjna", "ABBR", "AS_WORD", ("NOM", "FEM", "SG", "INAN")))
            elif tok == "{SAG}":
                parts.append(seg("S.A.", "spółki akcyjnej", "ABBR", "AS_WORD", ("GEN", "FEM", "SG", "INAN")))
            elif tok == "{SAI}":
                parts.append(seg("S.A.", "spółką akcyjną", "ABBR", "AS_WORD", ("INS", "FEM", "SG", "INAN")))
            elif tok == "{DZU}":
                if "w {DZU}" in cur:
                    parts.append(seg("Dz. U.", "Dzienniku Ustaw", "ABBR", "AS_WORD", ("LOC", "MASC", "SG", "INAN")))
                else:
                    parts.append(seg("Dz. U.", "Dziennikiem Ustaw", "ABBR", "AS_WORD", ("INS", "MASC", "SG", "INAN")))
            elif tok == "{KPK}":
                parts.append(seg("k.p.k.", "kodeksu postępowania karnego", "ABBR", "AS_WORD", ("GEN", "MASC", "SG", "INAN")))
            elif tok == "{KC}":
                parts.append(seg("k.c.", "kodeksu cywilnego", "ABBR", "AS_WORD", ("GEN", "MASC", "SG", "INAN")))
            elif tok == "{KK}":
                parts.append(seg("k.k.", "kodeksu karnego", "ABBR", "AS_WORD", ("GEN", "MASC", "SG", "INAN")))
            else:
                parts.append(tok)
        r = B.build(parts)
        rows.append({"split": split, "source": "pl_edge_biz_legal", **r})
    return rows


# ------------------------------------------------------------------ 3. ROADS & TRAINS (`A1`, `S7`, `DK7`, `DW801`, `IC`, `EIP`, `TLK`)
ROADS = [
    ("A1", "a jeden"), ("A2", "a dwa"), ("A4", "a cztery"), ("A6", "a sześć"), ("A8", "a osiem"),
    ("S3", "es trzy"), ("S5", "es pięć"), ("S6", "es sześć"), ("S7", "es siedem"), ("S8", "es osiem"),
    ("S11", "es jedenaście"), ("S17", "es siedemnaście"), ("S19", "es dziewiętnaście"),
    ("DK7", "de ka siedem"), ("DK11", "de ka jedenaście"), ("DK50", "de ka pięćdziesiąt"), ("DK91", "de ka dziewięćdziesiąt jeden"),
    ("DW801", "de wu osiemset jeden"), ("DW719", "de wu siedemset dziewiętnaście"), ("DW216", "de wu dwieście szesnaście"),
]
TRAIN_CATS = [("IC", "i ce"), ("EIP", "e i pe"), ("TLK", "te el ka"), ("EIC", "e i ce")]
ROAD_TRAIN_TPLS = [
    ("Na autostradzie {RD} utworzył się zator przed węzłem zjazdowym.", "rd"),
    ("Kierowcy jadący trasą {RD} powinni skorzystać z objazdu przez {RD2}.", "rd2"),
    ("Drogowcy zwęzili prawy pas na drodze {RD} z powodu prac.", "rd"),
    ("Pociąg {TR} odjedzie z peronu trzeciego bez opóźnienia.", "tr"),
    ("Pasażerowie składu {TR} proszeni są o zajęcie miejsc przed odjazdem.", "tr"),
    ("Z powodu awarii na trasie {RD} podróżni przesiedli się na pociąg {TR}.", "both"),
    ("Korek na odcinku {RD} rozładował się po otwarciu łącznika z {RD2}.", "rd2"),
    ("Komunikat kolejowy dotyczy opóźnienia pociągu {TR} na stacji głównej.", "tr"),
]


def gen_roads_trains(split: str, count: int, rng: random.Random) -> list[dict]:
    tpls = _split(ROAD_TRAIN_TPLS, split)
    rows = []
    for _ in range(count):
        tpl, _ = rng.choice(tpls)
        (r1, n1), (r2, n2) = rng.sample(ROADS, 2)
        tc_r, tc_n = rng.choice(TRAIN_CATS)
        tn = rng.randint(1100, 8999)
        tr_raw = f"{tc_r} {tn}"
        tr_norm = f"{tc_n} {N.cardinal(tn, 'NOM', 'm3')}"
        parts = []
        for tok in re.split(r"(\{RD\}|\{RD2\}|\{TR\})", tpl):
            if tok == "{RD}":
                parts.append(seg(r1, n1, "CODE", "LETTER_BY_LETTER"))
            elif tok == "{RD2}":
                parts.append(seg(r2, n2, "CODE", "LETTER_BY_LETTER"))
            elif tok == "{TR}":
                parts.append(seg(tr_raw, tr_norm, "CODE", "LETTER_BY_LETTER"))
            else:
                parts.append(tok)
        r = B.build(parts)
        rows.append({"split": split, "source": "pl_edge_roads_trains", **r})
    return rows


# ------------------------------------------------------------------ 4. CONTEXT 1-LETTER DOTTED ABBR (`g.`, `s.`, `l.`, `k.`, `ws.`, `bm.`)
TOWNS_NEAR = [
    ("Wieliczka", "Krakowa"), ("Skawina", "Krakowa"), ("Piaseczno", "Warszawy"),
    ("Pruszków", "Warszawy"), ("Sopot", "Gdańska"), ("Swarzędz", "Poznania"),
    ("Oława", "Wrocławia"), ("Pabianice", "Łodzi"), ("Tychy", "Katowic"),
]
CTX_ABBR_TPLS = [
    ("Spotkanie rady osiedla rozpocznie się o {G} {TM} w świetlicy.", "g"),
    ("Wyjazd autokaru zaplanowano punktualnie na {GA} {TM} spod dworca.", "ga"),
    ("Cytat pochodzi z podręcznika na {S} {PG} drugiego wydania.", "s"),
    ("Szczegółowy wykres znajdziesz na {S} {PG} w załączniku.", "s"),
    ("Ten styl muzyczny królował w Polsce w {L} {DEC}.", "l"),
    ("Wspomnienia wracają do trudnych realiów z {LG} {DEC}.", "lg"),
    ("Nowe centrum logistyczne powstało w miejscowości {T1} {K} {T2}.", "k"),
    ("Koncert plenerowy odbędzie się w parku {K} {T2} w sobotę.", "k"),
    ("Komisja wydała uchwałę {WS} modernizacji oświetlenia w {BML}.", "ws"),
    ("Zarząd zwołał naradę {WS} budżetu na posiedzeniu z {BM}.", "ws"),
]


def gen_ctx_abbr(split: str, count: int, rng: random.Random) -> list[dict]:
    tpls = _split(CTX_ABBR_TPLS, split)
    rows = []
    for _ in range(count):
        tpl, _ = rng.choice(tpls)
        h = rng.randint(7, 21)
        m = rng.choice([0, 15, 30, 45, 5, 10])
        tm_raw = f"{h}:{m:02d}"
        c_h = "LOC" if "{G}" in tpl else "ACC"
        h_say = N.ordinal(h, c_h, "f")
        m_say = "zero zero" if m == 0 else (f"zero {N.cardinal(m, 'NOM', 'm3')}" if m < 10 else N.cardinal(m, "NOM", "m3"))
        tm_norm = f"{h_say} {m_say}"
        pg = rng.randint(2, 480)
        dec_n, dec_loc, dec_gen = rng.choice([
            ("60.", "sześćdziesiątych", "sześćdziesiątych"),
            ("70.", "siedemdziesiątych", "siedemdziesiątych"),
            ("80.", "osiemdziesiątych", "osiemdziesiątych"),
            ("90.", "dziewięćdziesiątych", "dziewięćdziesiątych"),
        ])
        t1, t2 = rng.choice(TOWNS_NEAR)
        cur = tpl.replace("{T1}", t1).replace("{T2}", t2)
        parts = []
        for tok in re.split(r"(\{G\}|\{GA\}|\{TM\}|\{S\}|\{PG\}|\{L\}|\{LG\}|\{DEC\}|\{K\}|\{WS\}|\{BM\}|\{BML\})", cur):
            if tok == "{G}":
                parts.append(seg("g.", "godzinie", "ABBR", "AS_WORD", ("LOC", "FEM", "SG", "INAN")))
            elif tok == "{GA}":
                parts.append(seg("g.", "godzinę", "ABBR", "AS_WORD", ("ACC", "FEM", "SG", "INAN")))
            elif tok == "{TM}":
                parts.append(seg(tm_raw, tm_norm, "TIME", "TIME_24H", (c_h, "FEM", "SG", "INAN")))
            elif tok == "{S}":
                parts.append(seg("s.", "stronie", "ABBR", "AS_WORD", ("LOC", "FEM", "SG", "INAN")))
            elif tok == "{PG}":
                parts.append(seg(str(pg), N.ordinal(pg, "LOC", "f"), "ORDINAL", "ORDINAL", ("LOC", "FEM", "SG", "INAN")))
            elif tok == "{L}":
                parts.append(seg("l.", "latach", "ABBR", "AS_WORD", ("LOC", "NEUT", "PL", "INAN")))
            elif tok == "{LG}":
                parts.append(seg("l.", "lat", "ABBR", "AS_WORD", ("GEN", "NEUT", "PL", "INAN")))
            elif tok == "{DEC}":
                parts.append(seg(dec_n, dec_loc if "{L}" in cur else dec_gen, "DATE", "ORDINAL", ("LOC" if "{L}" in cur else "GEN", "NEUT", "PL", "INAN")))
            elif tok == "{K}":
                parts.append(seg("k.", "koło", "ABBR", "AS_WORD"))
            elif tok == "{WS}":
                parts.append(seg("ws.", "w sprawie", "ABBR", "AS_WORD"))
            elif tok == "{BM}":
                parts.append(seg("bm.", "bieżącego miesiąca", "ABBR", "AS_WORD", ("GEN", "MASC", "SG", "INAN")))
            elif tok == "{BML}":
                parts.append(seg("bm.", "bieżącym miesiącu", "ABBR", "AS_WORD", ("LOC", "MASC", "SG", "INAN")))
            else:
                parts.append(tok)
        r = B.build(parts)
        rows.append({"split": split, "source": "pl_edge_ctx_abbr", **r})
    return rows


# ------------------------------------------------------------------ 5. BLOOD PRESSURE (`120/80 mmHg`), `24/7`, `50/50`, `4×4`
BP_PL_TPLS = [
    ("Ciśnieniomierz pokazał dziś rano prawidłowy wynik {BP}.", "bp"),
    ("Podczas badania w przychodni ciśnienie pacjenta wynosiło {BP}.", "bp"),
    ("Pielęgniarka zanotowała w karcie odczyt {BP} po odpoczynku.", "bp"),
    ("Infolinia alarmowa dla mieszkańców działa {ID} przez cały rok.", "247"),
    ("Centrum monitoringu sieci pracuje w trybie {ID} bez przerw.", "247"),
    ("Szanse obu drużyn przed rewanżem eksperci oceniają na {FF}.", "5050"),
    ("Wspólnicy podzielili koszty remontu biura dokładnie {FF}.", "5050"),
    ("Nowy samochód terenowy ma stały napęd {AWD} i wysoki prześwit.", "4x4"),
    ("Zimą na górskich podjazdach najlepiej sprawdza się napęd {AWD}.", "4x4"),
]


def gen_bp_idiom_pl(split: str, count: int, rng: random.Random) -> list[dict]:
    tpls = _split(BP_PL_TPLS, split)
    rows = []
    for _ in range(count):
        tpl, kind = rng.choice(tpls)
        if kind == "bp":
            s_v = rng.randint(95, 165)
            d_v = rng.randint(58, 105)
            with_u = rng.random() < 0.65
            raw = f"{s_v}/{d_v} mmHg" if with_u else f"{s_v}/{d_v}"
            norm = f"{N.cardinal(s_v, 'NOM', 'm3')} na {N.cardinal(d_v, 'NOM', 'm3')}" + (" milimetrów słupa rtęci" if with_u else "")
            pre, post = tpl.split("{BP}")
            r = B.build([pre, seg(raw, norm, "MEASURE", "DEFAULT", ("NOM", "MASC", "PL", "INAN")), post])
        elif kind == "247":
            pre, post = tpl.split("{ID}")
            r = B.build([pre, seg("24/7", "dwadzieścia cztery na siedem", "CODE", "DEFAULT"), post])
        elif kind == "5050":
            pre, post = tpl.split("{FF}")
            r = B.build([pre, seg("50/50", "pięćdziesiąt na pięćdziesiąt", "SCORE", "SCORE_RATIO"), post])
        else:
            raw = rng.choice(["4×4", "4x4"])
            pre, post = tpl.split("{AWD}")
            r = B.build([pre, seg(raw, "cztery na cztery", "CODE", "DEFAULT"), post])
        rows.append({"split": split, "source": "pl_edge_bp_idiom", **r})
    return rows


# ------------------------------------------------------------------ 6. SOLAR `kWp`, `5G`, `4K`, `USB-C`, `18+`, `50+`, `~50`
TECH_PL_TPLS = [
    ("Moc instalacji fotowoltaicznej na dachu wynosi dokładnie {KWP}.", "kwp"),
    ("Domowa fotowoltaika {KWP} pokrywa niemal całe roczne zużycie prądu.", "kwp"),
    ("Nowy smartfon obsługuje sieć {NET} oraz szybkie ładowanie przez port {USB}.", "net"),
    ("Kamera nagrywa w jakości {RES} i przesyła pliki przez złącze {USB}.", "res"),
    ("Wydarzenie wieczorne jest przeznaczone wyłącznie dla widzów {PL}.", "pl"),
    ("W ankiecie wzięło udział {TIL} mieszkańców naszej dzielnicy.", "til"),
    ("Program wsparcia obejmuje seniorów z grupy {PL} i objął {TIL} rodzin.", "both"),
    ("Zasięg sieci {NET} pozwala oglądać transmisję {RES} bez zacięć.", "netres"),
]


def gen_tech_pl(split: str, count: int, rng: random.Random) -> list[dict]:
    tpls = _split(TECH_PL_TPLS, split)
    rows = []
    for _ in range(count):
        tpl, _ = rng.choice(tpls)
        ka, kb = rng.randint(3, 18), rng.randint(1, 9)
        kwp_raw = f"{ka},{kb} kWp"
        kwp_norm = f"{N.decimal(f'{ka},{kb}')} kilowata szczytowego"
        net_r, net_n = rng.choice([("5G", "pięć gie"), ("4G", "cztery gie")])
        res_r, res_n = rng.choice([("4K", "cztery ka"), ("8K", "osiem ka")])
        pl_n = rng.choice([16, 18, 21, 50, 60, 65])
        til_n = rng.randint(12, 350)
        parts = []
        for tok in re.split(r"(\{KWP\}|\{NET\}|\{USB\}|\{RES\}|\{PL\}|\{TIL\})", tpl):
            if tok == "{KWP}":
                parts.append(seg(kwp_raw, kwp_norm, "MEASURE", "DEFAULT", ("NOM", "MASC", "SG", "INAN")))
            elif tok == "{NET}":
                parts.append(seg(net_r, net_n, "CODE", "LETTER_BY_LETTER"))
            elif tok == "{USB}":
                parts.append(seg("USB-C", "u es be ce", "CODE", "LETTER_BY_LETTER"))
            elif tok == "{RES}":
                parts.append(seg(res_r, res_n, "CODE", "LETTER_BY_LETTER"))
            elif tok == "{PL}":
                parts.append(seg(f"{pl_n}+", f"{N.cardinal(pl_n, 'NOM', 'm3')} plus", "CODE", "DEFAULT"))
            elif tok == "{TIL}":
                g_til = "FEM" if "rodzin" in tpl else "MASC"
                parts.append(seg(f"~{til_n}", f"około {N.cardinal(til_n, 'GEN', 'm3')}", "CARDINAL", "CARDINAL", ("GEN", g_til, "PL", "INAN")))
            else:
                parts.append(tok)
        r = B.build(parts)
        rows.append({"split": split, "source": "pl_edge_tech", **r})
    return rows


# ------------------------------------------------------------------ 7. INFLECTED `tzw.`
TZW_CASES = [
    ("NOM", "MASC", "SG", "tak zwany", ["czarny piątek", "efekt domina", "mały ruch graniczny", "biały wywiad", "cichy alarm", "zimny start"]),
    ("NOM", "FEM", "SG", "tak zwana", ["ustawa krajobrazowa", "strefa czystego transportu", "tarcza ochronna", "biała księga", "zielona fala", "szara strefa"]),
    ("NOM", "NEUT", "SG", "tak zwane", ["rozwiązanie pomostowe", "okno transferowe", "prawo serii", "wąskie gardło", "podwójne dno", "wolne łącze"]),
    ("GEN", "MASC", "SG", "tak zwanego", ["efektu cieplarnianego", "cichego alarmu", "zimnego startu", "białego wywiadu", "małego ruchu"]),
    ("GEN", "FEM", "SG", "tak zwanej", ["szarej strefy", "zielonej fali", "tarczy ochronnej", "ustawy krajobrazowej", "białej księgi"]),
    ("GEN", "MASC", "PL", "tak zwanych", ["przepisów przejściowych", "kosztów ukrytych", "stref buforowych", "wskaźników bazowych", "danych wrażliwych"]),
    ("LOC", "MASC", "SG", "tak zwanym", ["okresie przejściowym", "trybie awaryjnym", "planie rezerwowym", "pierwszym obiegu", "punkcie krytycznym"]),
]
TZW_TPLS = {
    ("NOM", "MASC", "SG"): [
        ("W mediach coraz częściej pojawia się {T} {NP}.", "NOM"),
        ("Na rynku finansowym właśnie rozpoczął się {T} {NP}.", "NOM"),
        ("Eksperci dokładnie opisali {T} {NP} w raporcie.", "ACC"),
        ("Użytkownicy narzekają na {T} {NP} po aktualizacji.", "ACC"),
    ],
    ("NOM", "FEM", "SG"): [
        ("Od przyszłego roku zacznie obowiązywać {T} {NP}.", "NOM"),
        ("W centrum miasta powstała {T} {NP} dla pieszych.", "NOM"),
        ("Duże emocje wywołała ostatnio {T} {NP}.", "NOM"),
        ("Na tablicy ogłoszeń wisi {T} {NP}.", "NOM"),
    ],
    ("NOM", "NEUT", "SG"): [
        ("Rząd zaproponował w projekcie {T} {NP}.", "ACC"),
        ("W logistyce największym problemem pozostaje {T} {NP}.", "NOM"),
        ("Zespół inżynierów wdrożył {T} {NP} przed zimą.", "ACC"),
        ("W analizie ujawniono {T} {NP} w tym procesie.", "ACC"),
    ],
    ("GEN", "MASC", "SG"): [
        ("Badacze szukają przyczyn {T} {NP} od lat.", "GEN"),
        ("Instrukcja pozwala uniknąć {T} {NP} podczas mrozów.", "GEN"),
        ("Raport dotyczy skutków {T} {NP} w przemyśle.", "GEN"),
        ("System chroni sieć przed ryzykiem {T} {NP}.", "GEN"),
    ],
    ("GEN", "FEM", "SG"): [
        ("Urzędnicy dążą do ograniczenia {T} {NP}.", "GEN"),
        ("Kierowcy chętnie korzystają z {T} {NP} rano.", "GEN"),
        ("Mieszkańcy domagają się rozszerzenia {T} {NP}.", "GEN"),
        ("W debacie padło pytanie o sens {T} {NP}.", "GEN"),
    ],
    ("GEN", "MASC", "PL"): [
        ("Audytorzy zwrócili uwagę na skalę {T} {NP}.", "GEN"),
        ("Nowelizacja eliminuje problem {T} {NP} w umowach.", "GEN"),
        ("Spółka nie ujawniła jeszcze {T} {NP} w bilansie.", "GEN"),
        ("Komentatorzy ostrzegają przed wpływem {T} {NP}.", "GEN"),
    ],
    ("LOC", "MASC", "SG"): [
        ("System może pracować w {T} {NP} przez tydzień.", "LOC"),
        ("Urządzenie uruchomiło się w {T} {NP} po burzy.", "LOC"),
        ("Zmiany wprowadzono dopiero w {T} {NP} projektu.", "LOC"),
        ("Decyzję podjęto w {T} {NP} negocjacji.", "LOC"),
    ],
}


def gen_tzw(split: str, count: int, rng: random.Random) -> list[dict]:
    rows = []
    for _ in range(count):
        c, g, nb, norm, nps = rng.choice(TZW_CASES)
        tpl, actual_c = rng.choice(_split(TZW_TPLS[(c, g, nb)], split))
        np = rng.choice(nps)
        pre, post = tpl.replace("{NP}", np).split("{T}")
        r = B.build([pre, seg("tzw.", norm, "ABBR", "AS_WORD", (actual_c, g, nb, "INAN")), post])
        rows.append({"split": split, "source": "pl_edge_tzw", **r})
    return rows


# ------------------------------------------------------------------ 8. UNICODE FRACTIONS (`½`, `¼`, `¾`) & `półtora`/`półtorej`
VULGAR_PL = [
    ("½", "pół", ["szklanki mąki", "łyżeczki soli", "kilograma jabłek", "litra mleka", "kostki masła", "szklanki cukru", "kilograma mąki", "szklanki śmietany"]),
    ("¼", "jedną czwartą", ["szklanki oleju", "kostki masła", "litra śmietany", "szklanki miodu", "kilograma twarogu", "szklanki octu"]),
    ("¾", "trzy czwarte", ["szklanki mleka", "litra bulionu", "kilograma ziemniaków", "szklanki wody", "szklanki kaszy", "litra soku"]),
    ("⅓", "jedną trzecią", ["szklanki cukru", "opakowania kakao", "litra jogurtu", "szklanki płatków", "kilograma wiśni", "szklanki ryżu"]),
    ("⅔", "dwie trzecie", ["szklanki wody", "szklanki ryżu", "porcji sosu", "szklanki mleka", "litra wywaru", "szklanki mąki"]),
]
FRAC_DISHES = ["ciasta", "zupy", "sosu", "kremu", "farszu", "sałatki", "deseru", "marynaty"]
FRAC_PLACES = ["na stacji", "na parkingu", "przy schronisku", "na rynku", "w sklepie", "na targu", "w piekarni", "przed dworcem"]
FRAC_PL_TPLS = [
    ("Do miski na {D} wsyp {F} i dokładnie wymieszaj składniki.", "f"),
    ("W przepisie na {D} dodaj jeszcze {F} przed podaniem.", "f"),
    ("Dodaj do {D} dokładnie {F}, a potem gotuj na wolnym ogniu.", "f"),
    ("Kierowca przejechał bez postoju {PM} i zatrzymał się {P}.", "pm"),
    ("Wyprawa w góry trwała dokładnie {PF}, zanim zatrzymaliśmy się {P}.", "pf"),
    ("W butelce kupionej {P} zostało jeszcze {PL} zimnej wody.", "pl"),
    ("Pociąg spóźnił się o {PF} i zatrzymał dopiero {P}.", "pf"),
    ("Na przygotowanie {D} kupiliśmy {P} dokładnie {PK} świeżych warzyw.", "pk"),
]


def gen_frac_pl(split: str, count: int, rng: random.Random) -> list[dict]:
    tpls = _split(FRAC_PL_TPLS, split)
    rows = []
    for _ in range(count):
        tpl, kind = rng.choice(tpls)
        fr, fn, ings = rng.choice(VULGAR_PL)
        ing = rng.choice(ings)
        cur = tpl.replace("{D}", rng.choice(FRAC_DISHES)).replace("{P}", rng.choice(FRAC_PLACES))
        if kind == "f":
            pre, post = cur.split("{F}")
            r = B.build([pre, seg(fr, fn, "FRACTION", "DEFAULT", ("ACC", "FEM", "SG", "INAN")), " " + ing + post])
        elif kind == "pm":
            pre, post = cur.split("{PM}")
            r = B.build([pre, seg("1,5 km", "półtora kilometra", "MEASURE", "DEFAULT", ("ACC", "MASC", "SG", "INAN")), post])
        elif kind == "pf":
            pre, post = cur.split("{PF}")
            r = B.build([pre, seg("1,5 godz.", "półtorej godziny", "MEASURE", "DEFAULT", ("ACC", "FEM", "SG", "INAN")), post])
        elif kind == "pl":
            pre, post = cur.split("{PL}")
            r = B.build([pre, seg("1,5 l", "półtora litra", "MEASURE", "DEFAULT", ("NOM", "MASC", "SG", "INAN")), post])
        else:
            pre, post = cur.split("{PK}")
            r = B.build([pre, seg("1,5 kg", "półtora kilograma", "MEASURE", "DEFAULT", ("ACC", "MASC", "SG", "INAN")), post])
        rows.append({"split": split, "source": "pl_edge_frac", **r})
    return rows


def main():
    B.DATA.mkdir(parents=True, exist_ok=True)
    rng = random.Random(20261224)
    gens = [
        (gen_postal, 1200, 50, 50),
        (gen_biz_legal, 1000, 40, 40),
        (gen_roads_trains, 1200, 50, 50),
        (gen_ctx_abbr, 1200, 50, 50),
        (gen_bp_idiom_pl, 900, 40, 40),
        (gen_tech_pl, 1000, 40, 40),
        (gen_tzw, 600, 30, 30),
        (gen_frac_pl, 400, 20, 20),
    ]
    all_rows = []
    bad = Counter()
    for sp, qidx in (("train", 1), ("val", 2), ("test", 3)):
        seen = set()
        sp_rows = []
        for fn, qt, qv, qte in gens:
            q = [0, qt, qv, qte][qidx]
            for r in fn(sp, q, rng):
                if r["original"] in seen:
                    continue
                p = B.row_problem(r)
                if p:
                    bad[p[:45]] += 1
                    continue
                seen.add(r["original"])
                sp_rows.append(r)
        for i, r in enumerate(sp_rows):
            r["id"] = f"pl_edge_{sp[:2]}{i:05d}"
            all_rows.append(r)

    OUT_PATH.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in all_rows) + "\n", encoding="utf-8")
    print(f"Wrote {len(all_rows):,} verified Polish edge-case rows -> {OUT_PATH}")
    print("By split:", dict(Counter(r["split"] for r in all_rows)))
    print("By source:", dict(Counter(r["source"] for r in all_rows).most_common()))
    if bad:
        print("REJECTED:", dict(bad))


if __name__ == "__main__":
    main()
