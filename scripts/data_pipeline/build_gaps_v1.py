#!/usr/bin/env python3
"""Programmatic generator for the Polish v1 gap-closure pack:
  - MATH (arithmetic, equations, roots, powers, inequalities, tolerances, signed numbers, resolutions)
    + MEASURE dimensions (2×3 m, 40×60 cm)
  - LETTER (single-letter designations: witamina C, grupa krwi B, kategoria B, plan B, rozmiar XL)
    with heavy contrast against Polish 1-letter prepositions (w, z, i, a, o, u)
  - Bare DECIMAL (standalone decimals without units: średnia 4,75, kurs 4,32, pH 7,2, ocena 5,0)
  - HASHTAG (#Polska, #PogodaWarszawa — inflected head word & bare after `hasztag`)
  - MENTION (@jan_kowalski, @anna.nowak, @marek92 — inflected head word & bare after `użytkownik`)
  - ELONGATION (Dzięęęęki -> Dzięki, Suuuuper -> Super) + clean hard negatives with double letters
  - GPS coordinates (52°13'N 21°00'E) & Polish license plates (WA 12345, KR 8A412)

Strictly disjoint carrier templates across train / val / test (0 carrier-skeleton overlap),
100% validated through `v1_verify.check(r)` and `pllib.row_problem(r)`.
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

import pl_lexicon as L  # noqa: E402
import pl_numerals as N  # noqa: E402
import pllib as B  # noqa: E402
import v1_verify as V  # noqa: E402

OUT_PATH = B.DATA / "gaps_prog.jsonl"

NA4 = B.NA4


def _seg(raw: str, norm: str, cls: str, mode: str, lab=NA4) -> B.Seg:
    return B.Seg(raw, norm, cls, mode, lab)


def _num_nom(n: int) -> str:
    return N.cardinal(n, "NOM", "m3")


def _num_gen(n: int) -> str:
    return N.cardinal(n, "GEN", "m3")


def _dec_str(a: int, frac: str, sep: str) -> tuple[str, str]:
    raw = f"{a}{sep}{frac}"
    norm = N.decimal(raw)
    return raw, norm


# ------------------------------------------------------------------ 1. MATH + dimensions
MATH_EQ_TPL = {
    "train": [
        "Na tablicy nauczyciel zapisał działanie {X}, a potem poprosił o sprawdzenie.",
        "Uczniowie w czwartej klasie szybko rozwiązali równanie {X}.",
        "W zeszycie ćwiczeń widnieje przykład {X}, który trzeba przepisać.",
        "Kalkulator pokazał wynik {X} bez żadnego zaokrąglenia.",
        "W zadaniu domowym z matematyki pojawił się zapis {X}.",
        "Podczas sprawdzianu trzeba było uzasadnić równość {X}.",
        "Sprawdź w głowie, czy {X} naprawdę się zgadza.",
        "W podręczniku na marginesie podano wzór {X}.",
        "Na końcu rozdziału umieszczono prosty przykład: {X}.",
        "Komputer w ułamku sekundy przeliczył {X}.",
        "Prowadzący zajęcia wytłumaczył krok po kroku, skąd bierze się {X}.",
        "Dziecko z dumą napisało kredą na chodniku {X}.",
    ],
    "val": [
        "Korepetytor dopisał na kartce {X} i zapytał o komentarz.",
        "W teście wstępnym pierwsze pytanie dotyczyło zapisu {X}.",
    ],
    "test": [
        "Na slajdzie z wykładu wyświetlono krótkie równanie {X}.",
        "W kluczu odpowiedzi do arkusza podano wprost {X}.",
    ],
}

MATH_INEQ_TPL = {
    "train": [
        "Wartość parametru w tym teście musi spełniać warunek {X}.",
        "System uruchomi ostrzeżenie, gdy wynik osiągnie przedział {X}.",
        "Dopuszczalny błąd pomiaru wynosi tutaj {X}.",
        "Według normy wskaźnik powinien spełniać warunek {X}.",
        "W tabeli wyników dla tej grupy wpisano próg {X}.",
        "Czujnik kalibruje się tak, by odchyłka wynosiła {X}.",
        "Kryterium zaliczenia zadania to warunek {X}.",
        "Dla bezpieczeństwa ustawiono limit alarmowy {X}.",
    ],
    "val": [
        "Instrukcja serwisowa wymaga, aby odchyłka spełniała warunek {X}.",
    ],
    "test": [
        "W raporcie jakościowym zaznaczono limit {X}.",
    ],
}

MATH_SIGNED_TPL = {
    "train": [
        "Bilans bramkowy drużyny po kolejce wynosi {X}.",
        "Korekta wyniku względem zeszłego miesiąca to {X}.",
        "W grze planszowej po tym ruchu gracz otrzymał {X} do punktacji.",
        "Różnica między obiema kolumnami w arkuszu wynosi dokładnie {X}.",
        "Wskaźnik nastrojów konsumenckich spadł dziś do {X}.",
        "Na skali oceny ryzyka ten przypadek otrzymał notę {X}.",
        "Przesunięcie osi pionowej ustawiono na {X}.",
        "Zmiana salda na koniec kwartału zamknęła się wartością {X}.",
    ],
    "val": [
        "Po przeliczeniu punktów na tablicy pojawił się bilans {X}.",
    ],
    "test": [
        "Końcowa korekta w zestawieniu wyniosła dokładnie {X}.",
    ],
}

MATH_RES_TPL = {
    "train": [
        "Nowy monitor biurowy pracuje w rozdzielczości {X}.",
        "Nagranie z kamery zapisano w formacie {X}.",
        "Projektor na sali konferencyjnej wyświetla obraz {X}.",
        "Gra uruchamia się płynnie w trybie {X}.",
        "Grafik przygotował tło pulpitu o wymiarach {X}.",
        "Ekran tego laptopa obsługuje natywnie {X}.",
    ],
    "val": [
        "Plik wideo został wyeksportowany w rozdzielczości {X}.",
    ],
    "test": [
        "Telewizor w salonie bez problemu wyświetla sygnał {X}.",
    ],
}

DIM_TPL = {
    "train": [
        ("Stolarz dociął płytę {X} na zamówienie.", "ACC"),
        ("W przedpokoju położyliśmy dywan {X} w jasnym kolorze.", "ACC"),
        ("Na ścianie wisi nowy plakat {X} w drewnianej oprawie.", "NOM"),
        ("Kupiliśmy nowy stół kuchenny {X}.", "ACC"),
        ("Działka rekreacyjna ma prostokątny kształt {X}.", "ACC"),
        ("Magazyn zamówił palety {X} pod dostawę.", "ACC"),
        ("Krawcowa przygotowała obrus {X} na święta.", "ACC"),
        ("Okno dachowe ma dokładnie {X} i otwiera się uchylnie.", "ACC"),
    ],
    "val": [
        ("W katalogu znaleźliśmy lustro łazienkowe {X}.", "ACC"),
    ],
    "test": [
        ("Ekipa zamontowała w altanie panel {X}.", "ACC"),
    ],
}

RESOLUTIONS = [
    (640, 480), (800, 600), (1024, 768), (1280, 720), (1366, 768),
    (1600, 900), (1920, 1080), (2560, 1440), (3840, 2160), (1080, 1920),
]

SQUARES = [(4, 2), (9, 3), (16, 4), (25, 5), (36, 6), (49, 7), (64, 8), (81, 9), (100, 10), (121, 11), (144, 12)]


def gen_math(split: str, count: int, rng: random.Random) -> list[dict]:
    rows = []
    for idx in range(count):
        kind = rng.choices(["eq", "ineq", "signed", "res", "dim"], [0.34, 0.20, 0.16, 0.12, 0.18])[0]
        if kind == "eq":
            op = rng.choice(["+", "-", "×", "÷", "sqrt", "pow2", "pow3"])
            if op == "+":
                a, b = rng.randint(1, 95), rng.randint(1, 95)
                raw = f"{a} + {b} = {a + b}"
                norm = f"{_num_nom(a)} plus {_num_nom(b)} równa się {_num_nom(a + b)}"
            elif op == "-":
                a = rng.randint(10, 150)
                b = rng.randint(1, a - 1)
                raw = f"{a} - {b} = {a - b}"
                norm = f"{_num_nom(a)} minus {_num_nom(b)} równa się {_num_nom(a - b)}"
            elif op == "×":
                a, b = rng.randint(2, 25), rng.randint(2, 20)
                raw = f"{a} × {b} = {a * b}"
                norm = f"{_num_nom(a)} razy {_num_nom(b)} równa się {_num_nom(a * b)}"
            elif op == "÷":
                b = rng.randint(2, 15)
                q = rng.randint(2, 20)
                a = b * q
                raw = f"{a} ÷ {b} = {q}"
                norm = f"{_num_nom(a)} podzielić przez {_num_nom(b)} równa się {_num_nom(q)}"
            elif op == "sqrt":
                sq, rt = rng.choice(SQUARES)
                raw = f"√{sq} = {rt}"
                norm = f"pierwiastek z {_num_gen(sq)} równa się {_num_nom(rt)}"
            elif op == "pow2":
                a = rng.randint(2, 15)
                raw = f"{a}² = {a * a}"
                norm = f"{_num_nom(a)} do kwadratu równa się {_num_nom(a * a)}"
            else:
                a = rng.randint(2, 9)
                raw = f"{a}³ = {a ** 3}"
                norm = f"{_num_nom(a)} do sześcianu równa się {_num_nom(a ** 3)}"
            seg = _seg(raw, norm, "MATH", "SYMBOL_VERBAL", NA4)
            tpl = rng.choice(MATH_EQ_TPL[split])
        elif kind == "ineq":
            op = rng.choice([">", "<", "≥", "≤", "±", "≈"])
            use_dec = op in ("±", ">", "<") and rng.random() < 0.35
            if use_dec:
                a = rng.randint(0, 25)
                fr = str(rng.randint(1, 9))
                sep = "," if rng.random() < 0.75 else "."
                nraw, nnorm = _dec_str(a, fr, sep)
                nraw_gen, nnorm_gen = nraw, nnorm
            else:
                n = rng.randint(1, 200)
                nraw, nnorm = str(n), _num_nom(n)
                nraw_gen, nnorm_gen = str(n), _num_gen(n)
            sp_opt = " " if rng.random() < 0.7 else ""
            if op == ">":
                raw, norm = f">{sp_opt}{nraw}", f"więcej niż {nnorm}"
            elif op == "<":
                raw, norm = f"<{sp_opt}{nraw}", f"mniej niż {nnorm}"
            elif op == "≥":
                raw, norm = f"≥{sp_opt}{nraw}", f"co najmniej {nnorm}"
            elif op == "≤":
                raw, norm = f"≤{sp_opt}{nraw}", f"co najwyżej {nnorm}"
            elif op == "±":
                raw, norm = f"±{sp_opt}{nraw}", f"plus minus {nnorm}"
            else:
                raw, norm = f"≈{sp_opt}{nraw_gen}", f"około {nnorm_gen}"
            seg = _seg(raw, norm, "MATH", "SYMBOL_VERBAL", NA4)
            tpl = rng.choice(MATH_INEQ_TPL[split])
        elif kind == "signed":
            sign = rng.choice(["-", "+"])
            sw = "minus" if sign == "-" else "plus"
            if rng.random() < 0.45:
                a = rng.randint(0, 40)
                fr = str(rng.randint(1, 9))
                sep = "," if rng.random() < 0.75 else "."
                nraw, nnorm = _dec_str(a, fr, sep)
                raw, norm = f"{sign}{nraw}", f"{sw} {nnorm}"
            else:
                n = rng.randint(1, 250)
                raw, norm = f"{sign}{n}", f"{sw} {_num_nom(n)}"
            seg = _seg(raw, norm, "MATH", "SYMBOL_VERBAL", NA4)
            tpl = rng.choice(MATH_SIGNED_TPL[split])
        elif kind == "res":
            w, h = rng.choice(RESOLUTIONS)
            sym = "×" if rng.random() < 0.8 else " × "
            raw = f"{w}{sym}{h}"
            norm = f"{_num_nom(w)} na {_num_nom(h)}"
            seg = _seg(raw, norm, "MATH", "SYMBOL_VERBAL", NA4)
            tpl = rng.choice(MATH_RES_TPL[split])
        else:
            # MEASURE dimensions: 2×3 m, 40×60 cm, 120×80 mm
            u = rng.choice(["m", "cm", "mm"])
            if u == "m":
                a, b = rng.randint(1, 15), rng.randint(2, 20)
            elif u == "cm":
                a, b = rng.randint(10, 200), rng.randint(10, 240)
            else:
                a, b = rng.randint(20, 400), rng.randint(20, 400)
            u_obj = L.Unit(u)
            # Slot noun form agrees with b in NOM
            nc, nb = N.noun_slot(b, "NOM", u_obj.g)
            sp_sym = "×" if rng.random() < 0.75 else " × "
            raw = f"{a}{sp_sym}{b} {u}"
            norm = f"{_num_nom(a)} na {_num_nom(b)} {u_obj.say(nc, nb)}"
            tpl, dcase = rng.choice(DIM_TPL[split])
            seg = _seg(raw, norm, "MEASURE", "DEFAULT", (dcase, "MASC", "PL", "INAN"))
        pre, post = tpl.split("{X}")
        r = B.build([pre, seg, post])
        r.update({"id": f"pl_gap_math_{split[:2]}{idx:05d}", "split": split, "source": "gap_math"})
        rows.append(r)
    return rows


# ------------------------------------------------------------------ 2. LETTER (with w/z/i/a/o/u contrast!)
LETTER_SPECS = [
    # (category, values, train_tpls, val_tpls, test_tpls)
    ("vitamin", [("A", "a"), ("B", "be"), ("C", "ce"), ("D", "de"), ("E", "e"), ("K", "ka")],
     [
         "W zimie lekarz zalecił codzienną suplementację witaminy {X} oraz spacer na słońcu.",
         "Sok z czarnej porzeczki ma w sobie mnóstwo witaminy {X} i mało cukru.",
         "Zimą w aptece najczęściej klienci pytają o witaminę {X} w kroplach.",
         "Badanie wykazało lekki niedobór witaminy {X}, a pozostałe wyniki są w normie.",
         "U dzieci witamina {X} wspiera odporność i kości.",
         "W diecie sportowca ważna jest witamina {X}, o czym przypomina dietetyk.",
     ],
     ["W wynikach z laboratorium wyszedł niedobór witaminy {X} u pacjenta."],
     ["Farmaceuta polecił krople z witaminą {X} do przyjmowania przy posiłku."]),
    ("blood", [("A", "a"), ("B", "be"), ("AB", "a be"), ("0", "zero"),
               ("A Rh+", "a er ha plus"), ("A Rh-", "a er ha minus"),
               ("B Rh+", "be er ha plus"), ("B Rh-", "be er ha minus"),
               ("AB Rh+", "a be er ha plus"), ("0 Rh+", "zero er ha plus"), ("0 Rh-", "zero er ha minus")],
     [
         "W karcie pacjenta wpisano grupę krwi {X}, a dokument potwierdził lekarz.",
         "Stacja krwiodawstwa pilnie potrzebuje dawców z grupą krwi {X}.",
         "Na opasce ratunkowej widnieje grupa krwi {X} oraz numer kontaktowy.",
         "W Polsce grupa krwi {X} należy do najczęściej poszukiwanych w wakacje.",
         "Z badania laboratoryjnego wynika, że pacjent ma grupę krwi {X}.",
     ],
     ["W książeczce honorowego dawcy zapisano grupę krwi {X}."],
     ["Szpitalny bank krwi zgłosił niski zapas grupy krwi {X}."]),
    ("cat", [("A", "a"), ("B", "be"), ("C", "ce"), ("D", "de"), ("E", "e"), ("T", "te")],
     [
         "Mój brat zdał wczoraj egzamin na prawo jazdy kategorii {X} za pierwszym podejściem.",
         "Do prowadzenia tego pojazdu wystarczy kategoria {X} oraz ważne badania.",
         "W ogłoszeniu o pracę wymagają uprawnień kategorii {X} i doświadczenia w trasie.",
         "Kurs na kategorię {X} trwa w naszym ośrodku zaledwie kilka tygodni.",
         "Nowa pralka ma klasę energetyczną {X}, a w trybie nocnym pracuje cicho.",
         "W rankingu efektywności budynek uzyskał klasę {X} i dotację z gminy.",
     ],
     ["Instruktor zapisał kursantkę na egzamin praktyczny kategorii {X}."],
     ["Lodówka z oznaczeniem klasy energetycznej {X} zużywa znacznie mniej prądu."]),
    ("loc", [("A", "a"), ("B", "be"), ("C", "ce"), ("D", "de"), ("E", "e"), ("F", "ef"), ("G", "gie"), ("H", "ha")],
     [
         "Autobus do Gdańska odjeżdża z peronu {X}, a bilety sprawdzają przy wejściu.",
         "Odprawa pasażerów odbywa się w terminalu {X} przy stanowisku obok windy.",
         "Na stadionie kibice gości zajęli cały sektor {X} od strony północnej.",
         "Targi książki otwarto w hali {X}, gdzie spotkasz autorów z całej Polski.",
         "Pasażerów lotu do Rzymu prosimy o przejście do bramki {X}.",
         "Zawsze warto mieć w zanadrzu plan {X}, gdyby pogoda popsuła wyjazd.",
         "Wariant {X} jest tańszy, a przy tym łatwiejszy w montażu.",
         "W instrukcji zaznaczono punkt {X} jako miejsce podłączenia przewodu.",
         "Paczka czeka w strefie {X} przy głównym wjeździe do magazynu.",
         "Sala wykładowa w budynku {X} znajduje się na samym końcu korytarza.",
     ],
     ["Wszystkie wykłady przeniesiono dziś do budynku {X} na parterze.",
      "Komisja wybrała wariant {X} jako najbezpieczniejszy dla mieszkańców."],
     ["Odbiór zamówień firmowych odbywa się w hali {X} z tyłu obiektu.",
      "Wejście dla gości z zaproszeniami prowadzi przez bramkę {X}."]),
    ("size", [("XS", "iks es"), ("S", "es"), ("M", "em"), ("L", "el"), ("XL", "iks el"), ("XXL", "iks iks el")],
     [
         "Poproszę tę zimową kurtkę w rozmiarze {X}, o ile została jeszcze na magazynie.",
         "Koszulka w rozmiarze {X} okazała się trochę za luźna w ramionach.",
         "W sklepie internetowym został już tylko rozmiar {X} w kolorze granatowym.",
         "Krawcowa zwęziła marynarkę o jeden rozmiar z {X} na bardziej dopasowaną.",
         "Na metce widnieje oznaczenie {X}, a materiał to czysta bawełna.",
     ],
     ["Klientka wymieniła sweter na rozmiar {X} w sklepie przy rynku."],
     ["W paczce zamiast zamówionej bluzy przyszła wersja w rozmiarze {X}."]),
]

PAIR_AB_TPL = {
    "train": [
        "Przejazd z punktu {A} do punktu {B} zajął nam mniej niż kwadrans.",
        "Różnica między planem {A} a planem {B} dotyczy głównie terminu realizacji.",
        "Kurier przewiózł towar z magazynu {A} do hali {B} bez opóźnień.",
        "W ankiecie porównano opcję {A} z opcją {B} pod kątem kosztów.",
        "Pociąg połączył peron {A} z terminalem {B} nowym przejściem podziemnym.",
        "Uczestnicy przeszli z sektora {A} do sektora {B} w kilka minut.",
        "Autobus wahadłowy kursuje między bramką {A} a bramką {B} co kwadrans.",
        "W projekcie połączono strefę {A} ze strefą {B} przeszklonym łącznikiem.",
        "Na mapie zaznaczono trasę z budynku {A} do budynku {B} przez park.",
        "Zespół sprawdził oba warianty od {A} do {B} w warunkach testowych.",
        "W katalogu zestawiono klasę {A} z klasą {B} pod względem zużycia energii.",
        "W szkole podzielono grupy na salę {A} i salę {B} na pierwszym piętrze.",
        "Na zawodach drużyna przeszła z grupy {A} do grupy {B} bez porażki.",
        "W aptece porównano preparat z witaminą {A} i z witaminą {B}.",
    ],
    "val": ["Kierowca dostarczył przesyłkę z sektora {A} do bramki {B}."],
    "test": ["Zespół porównał wariant {A} z wariantem {B} przed głosowaniem."],
}


def gen_letter(split: str, count: int, rng: random.Random) -> list[dict]:
    rows = []
    for idx in range(count):
        if rng.random() < 0.48:
            pool = [("A", "a"), ("B", "be"), ("C", "ce"), ("D", "de"), ("E", "e"), ("F", "ef"), ("G", "gie"), ("H", "ha"), ("K", "ka"), ("M", "em")]
            (ra, na), (rb, nb) = rng.sample(pool, 2)
            tpl = rng.choice(PAIR_AB_TPL[split])
            p1, rest = tpl.split("{A}")
            p2, p3 = rest.split("{B}")
            r = B.build([p1, _seg(ra, na, "LETTER", "LETTER_BY_LETTER", NA4), p2, _seg(rb, nb, "LETTER", "LETTER_BY_LETTER", NA4), p3])
        else:
            cat, vals, tr_t, va_t, te_t = rng.choice(LETTER_SPECS)
            raw, norm = rng.choice(vals)
            tpl = rng.choice({"train": tr_t, "val": va_t, "test": te_t}[split])
            pre, post = tpl.split("{X}")
            cls = "CODE" if ("Rh" in raw or raw == "0") else "LETTER"
            mode = "LETTER_BY_LETTER"
            r = B.build([pre, _seg(raw, norm, cls, mode, NA4), post])
        r.update({"id": f"pl_gap_letter_{split[:2]}{idx:05d}", "split": split, "source": "gap_letter"})
        rows.append(r)
    return rows


# ------------------------------------------------------------------ 3. Bare DECIMAL
DEC_TPL = {
    "train": [
        ("Średnia ocen na świadectwie wyniosła dokładnie {X}.", "ACC"),
        ("Kurs dolara na otwarciu sesji osiągnął {X}.", "ACC"),
        ("Współczynnik dzietności spadł w raporcie do {X}.", "GEN"),
        ("Odczyn wody w akwarium utrzymuje się na poziomie {X}.", "GEN"),
        ("Film zebrał w serwisie wysoką ocenę {X} wśród widzów.", "ACC"),
        ("Wstrząs sejsmiczny miał magnitudę {X} w skali Richtera.", "ACC"),
        ("Indeks giełdowy wzrósł dziś powyżej {X}.", "GEN"),
        ("Mnożnik premii w tym kwartale wynosi {X}.", "ACC"),
        ("Student uzyskał ze sprawdzianu wynik {X} i zaliczył przedmiot.", "ACC"),
        ("Przy współczynniku {X} obliczenia dają stabilny rezultat.", "LOC"),
        ("Wartość wskaźnika nie przekroczyła {X} w całym roku.", "GEN"),
        ("Liczba w tabeli została zaokrąglona do {X}.", "GEN"),
        ("Kredytobiorca zapytał o marżę na poziomie {X}.", "GEN"),
        ("Na termometrze bez jednostki wyświetlacz pokazał {X}.", "ACC"),
        ("Sędziowie przyznali zawodnikowi notę {X} za styl.", "ACC"),
        ("Stosunek obu wielkości oscyluje wokół {X}.", "GEN"),
        ("W badaniu statystycznym odchylenie wyniosło {X}.", "ACC"),
        ("Kurs franka zamknął tydzień poniżej {X}.", "GEN"),
    ],
    "val": [
        ("Końcowa nota za prezentację wyniosła dokładnie {X}.", "ACC"),
        ("Wskaźnik efektywności nie spadł poniżej {X} przez cały sezon.", "GEN"),
        ("Przy wskaźniku {X} model zachowuje pełną stabilność.", "LOC"),
    ],
    "test": [
        ("W podsumowaniu semestru uczennica osiągnęła średnią {X}.", "ACC"),
        ("Kurs euro na zamknięciu rynku sięgnął {X}.", "GEN"),
        ("Wynik analizy laboratoryjnej ustabilizował się w pobliżu {X}.", "GEN"),
    ],
}


def gen_decimal(split: str, count: int, rng: random.Random) -> list[dict]:
    rows = []
    for idx in range(count):
        tpl, case = rng.choice(DEC_TPL[split])
        a = rng.choices([0, rng.randint(1, 9), rng.randint(10, 99), rng.randint(100, 999)], [0.22, 0.48, 0.22, 0.08])[0]
        # Include plenty of ,0 / .0 and 2-digit fractions!
        frac_kind = rng.choices(["zero", "1dig", "2dig", "0d"], [0.22, 0.38, 0.28, 0.12])[0]
        if frac_kind == "zero":
            frac = "0"
        elif frac_kind == "1dig":
            frac = str(rng.randint(1, 9))
        elif frac_kind == "2dig":
            frac = f"{rng.randint(10, 99)}"
        else:
            frac = f"0{rng.randint(1, 9)}"
        sep = "," if rng.random() < 0.72 else "."
        raw, norm = _dec_str(a, frac, sep)
        pre, post = tpl.split("{X}")
        r = B.build([pre, _seg(raw, norm, "DECIMAL", "CARDINAL", (case, "NA", "SG", "NA")), post])
        r.update({"id": f"pl_gap_dec_{split[:2]}{idx:05d}", "split": split, "source": "gap_decimal"})
        rows.append(r)
    return rows


# ------------------------------------------------------------------ 4. HASHTAG
HASHTAGS = [
    ("#Polska", "Polska"), ("#Warszawa", "Warszawa"), ("#Kraków", "Kraków"), ("#Gdańsk", "Gdańsk"),
    ("#Wrocław", "Wrocław"), ("#Poznań", "Poznań"), ("#Łódź", "Łódź"), ("#Szczecin", "Szczecin"),
    ("#Lublin", "Lublin"), ("#Katowice", "Katowice"), ("#Białystok", "Białystok"), ("#Toruń", "Toruń"),
    ("#pogoda", "pogoda"), ("#sport", "sport"), ("#muzyka", "muzyka"), ("#kuchnia", "kuchnia"),
    ("#zdrowie", "zdrowie"), ("#ekologia", "ekologia"), ("#nauka", "nauka"), ("#historia", "historia"),
    ("#podróże", "podróże"), ("#książki", "książki"), ("#film", "film"), ("#technologia", "technologia"),
    ("#rower", "rower"), ("#góry", "góry"), ("#morze", "morze"), ("#las", "las"),
    ("#kultura", "kultura"), ("#sztuka", "sztuka"), ("#edukacja", "edukacja"), ("#bieganie", "bieganie"),
    ("#PogodaWarszawa", "pogoda Warszawa"), ("#CzystePowietrze", "czyste powietrze"),
    ("#DzieńDobry", "dzień dobry"), ("#BezpiecznyDom", "bezpieczny dom"),
    ("#MistrzostwaPolski", "mistrzostwa Polski"), ("#ZielonaEnergia", "zielona energia"),
    ("#ZdrowyStyl", "zdrowy styl"), ("#KrakówNocą", "Kraków nocą"),
    ("#TatryZimą", "Tatry zimą"), ("#BiegNiepodległości", "bieg niepodległości"),
    ("#AlertPogodowy", "alert pogodowy"), ("#RoweremDoPracy", "rowerem do pracy"),
    ("#PolskaKuchnia", "polska kuchnia"), ("#NoweKsiążki", "nowe książki"),
    ("#DomowyOgród", "domowy ogród"), ("#KolejNaPolskę", "kolej na Polskę"),
    ("#SzlakiGórskie", "szlaki górskie"), ("#BałtykLatem", "Bałtyk latem"),
    ("#OszczędzamyPrąd", "oszczędzamy prąd"), ("#KinoPolskie", "kino polskie"),
    ("#FestiwalMuzyki", "festiwal muzyki"), ("#WiosnaWMieście", "wiosna w mieście"),
    ("#ratujemy_lasy", "ratujemy lasy"), ("#noc_muzeów", "noc muzeów"),
    ("#strefa_ciszy", "strefa ciszy"), ("#lokalne_produkty", "lokalne produkty"),
    ("#polskie_góry", "polskie góry"), ("#wspieram_kulturę", "wspieram kulturę"),
]

HT_TPL = {
    "train": [
        ("Najnowsze zdjęcia z wydarzenia znajdziesz pod {X}.", "INS", "hasztagiem "),
        ("Wpis na portalu oznaczono znacznikiem {X} dla większego zasięgu.", "NOM", "hasztag "),
        ("Dyskusja toczy się od rana wokół {X} w mediach społecznościowych.", "GEN", "hasztagu "),
        ("Organizatorzy zachęcają do dodawania {X} przy każdym zdjęciu.", "GEN", "hasztagu "),
        ("W zakładce trendów na pierwszym miejscu pojawił się {X}.", "NOM", "hasztag "),
        ("Uczestnicy akcji publikują relacje z {X} w opisie.", "INS", "hasztagiem "),
        ("Na profilu miejskim opublikowano komunikat {X}.", "ACC", "hasztag "),
        ("W artykule wspomniano o {X} i jego popularności wśród młodych.", "LOC", "hasztagu "),
        ("Dziennikarze zebrali relacje spod {X} w jednym wątku.", "GEN", "hasztagu "),
        ("Redakcja stworzyła specjalny wątek pod {X} dla czytelników.", "INS", "hasztagiem "),
        ("Od poniedziałku trwa kampania społeczna pod {X}.", "INS", "hasztagiem "),
        ("W wyszukiwarce najczęściej wpisywano dziś {X}.", "ACC", "hasztag "),
        ("Zasięg {X} zaskoczył nawet samych organizatorów festiwalu.", "GEN", "hasztagu "),
        ("Na tablicy ogłoszeń pojawiło się zaproszenie z {X}.", "INS", "hasztagiem "),
        ("Mieszkańcy dzielili się zdjęciami z {X} przez cały wieczór.", "INS", "hasztagiem "),
        ("Na końcu relacji z wyjazdu warto dopisać {X}.", "ACC", "hasztag "),
        ("W komentarzach często pojawia się odniesienie do {X}.", "GEN", "hasztagu "),
        ("Podczas transmisji na żywo na ekranie wyświetlano {X}.", "ACC", "hasztag "),
        # Bare (head word `hasztag` already outside!)
        ("Wszystkie zgłoszenia oznaczajcie hasztagiem {X} do końca tygodnia.", "NA", ""),
        ("Dodaj na końcu posta hasztag {X}, żeby łatwiej było go znaleźć.", "NA", ""),
        ("Użyj hasztagu {X}, jeżeli chcesz wziąć udział w konkursie.", "NA", ""),
        ("Pod hasztagiem {X} zebrano już tysiące pięknych fotografii.", "NA", ""),
    ],
    "val": [
        ("Najciekawsze kadry z biegu zbieramy pod {X}.", "INS", "hasztagiem "),
        ("W sieci szybko rośnie popularność {X} przed sobotą.", "GEN", "hasztagu "),
        ("Pamiętaj, żeby wpisać hasztag {X} pod swoim zdjęciem.", "NA", ""),
    ],
    "test": [
        ("Relacje ze zbiórki można śledzić pod {X} przez całą dobę.", "INS", "hasztagiem "),
        ("W tym tygodniu szczególnie głośno było o {X}.", "LOC", "hasztagu "),
        ("Każdy wpis konkursowy musi zawierać hasztag {X}.", "NA", ""),
    ],
}


def gen_hashtag(split: str, count: int, rng: random.Random) -> list[dict]:
    rows = []
    for idx in range(count):
        raw, spoken = rng.choice(HASHTAGS)
        tpl, case, pref = rng.choice(HT_TPL[split])
        pre, post = tpl.split("{X}")
        norm = pref + spoken
        lab = (case, "NA", "NA", "NA")
        r = B.build([pre, _seg(raw, norm, "HASHTAG", "DEFAULT", lab), post])
        r.update({"id": f"pl_gap_ht_{split[:2]}{idx:05d}", "split": split, "source": "gap_hashtag"})
        rows.append(r)
    return rows


# ------------------------------------------------------------------ 5. MENTION
MENTIONS = [
    ("@jan_kowalski", "jan kowalski"), ("@anna.nowak", "anna nowak"), ("@piotr_wisniewski", "piotr wiśniewski"),
    ("@kasia_w", "kasia wu"), ("@marek92", "marek dziewięćdziesiąt dwa"), ("@ola88", "ola osiemdziesiąt osiem"),
    ("@tomek_k", "tomek ka"), ("@magda.zielinska", "magda zielińska"), ("@adam_nowak", "adam nowak"),
    ("@redakcja", "redakcja"), ("@pogoda_pl", "pogoda pe el"), ("@krakow_info", "kraków info"),
    ("@warszawa_miasto", "warszawa miasto"), ("@kolej_polska", "kolej polska"), ("@rower_gdansk", "rower gdańsk"),
    ("@biblioteka_wroc", "biblioteka wroc"), ("@teatr_narodowy", "teatr narodowy"), ("@szkola_muzyczna", "szkoła muzyczna"),
    ("@kamil_b", "kamil be"), ("@ewa_d", "ewa de"), ("@pawel77", "paweł siedemdziesiąt siedem"),
    ("@monika.krol", "monika król"), ("@lukasz_s", "łukasz es"), ("@natalia_p", "natalia pe"),
    ("@michal_j", "michał jot"), ("@karolina_m", "karolina em"), ("@jakub84", "jakub osiemdziesiąt cztery"),
    ("@zofia.k", "zofia ka"), ("@bartek_r", "bartek er"), ("@agnieszka_t", "agnieszka te"),
    ("@szymon95", "szymon dziewięćdziesiąt pięć"), ("@weronika_l", "weronika el"), ("@filip_g", "filip gie"),
    ("@joanna_n", "joanna en"), ("@dawid_c", "dawid ce"), ("@marta.b", "marta be"),
    ("@radio_poznan", "radio poznań"), ("@muzeum_slaskie", "muzeum śląskie"), ("@park_tatrzanski", "park tatrzański"),
    ("@dom_kultury", "dom kultury"), ("@klub_gorski", "klub górski"), ("@ogrod_botaniczny", "ogród botaniczny"),
    ("@kuchnia_domowa", "kuchnia domowa"), ("@polska_nauka", "polska nauka"), ("@zielony_szczecin", "zielony szczecin"),
    ("@sport_lublin", "sport lublin"), ("@kino_studyjne", "kino studyjne"), ("@festiwal_filmowy", "festiwal filmowy"),
]

MN_TPL = {
    "train": [
        ("W komentarzu pod zdjęciem głos zabrał {X}.", "NOM", "użytkownik "),
        ("Wiadomość z pytaniem wysłałem bezpośrednio do {X}.", "GEN", "użytkownika "),
        ("Podziękuj {X} za szybką pomoc w rozwiązaniu usterki.", "DAT", "użytkownikowi "),
        ("Wczoraj na czacie rozmawialiśmy z {X} o nowym projekcie.", "INS", "użytkownikiem "),
        ("W wątku pojawiło się sporo dobrych opinii o {X}.", "LOC", "użytkowniku "),
        ("Redakcja poprosiła {X} o zgodę na przedruk zdjęcia.", "ACC", "użytkownika "),
        ("Sygnał o awarii otrzymaliśmy od {X} kilkanaście minut temu.", "GEN", "użytkownika "),
        ("Dobra analiza sytuacji według {X} zasługuje na udostępnienie.", "GEN", "użytkownika "),
        ("Zapytaj {X}, czy nadal aktualne jest spotkanie w czwartek.", "ACC", "użytkownika "),
        ("Najlepszą odpowiedź w całym wątku napisał właśnie {X}.", "NOM", "użytkownik "),
        ("Przekaż tę notatkę {X}, zanim zacznie się narada.", "DAT", "użytkownikowi "),
        ("Dzisiaj rano wymieniliśmy kilka wiadomości z {X}.", "INS", "użytkownikiem "),
        ("Wszyscy w grupie chwalą świetne zdjęcia od {X}.", "GEN", "użytkownika "),
        ("W dyskusji nikt nie wspomniał jeszcze o {X}.", "LOC", "użytkowniku "),
        ("Link do nagrania został przesłany do {X} przed południem.", "GEN", "użytkownika "),
        ("Na liście moderatorów tego forum widnieje także {X}.", "NOM", "użytkownik "),
        ("Sprawdź ostatni wpis, który opublikował {X}.", "NOM", "użytkownik "),
        ("Wspólne wydarzenie organizujemy razem z {X}.", "INS", "użytkownikiem "),
        # Bare (head word `użytkownik` / `konto` / `profil` already outside!)
        ("Profil {X} opublikował właśnie nowy komunikat dla mieszkańców.", "NA", ""),
        ("Napisz do użytkownika {X}, jeśli potrzebujesz dostępu do folderu.", "NA", ""),
        ("Konto {X} obserwuje już niemal całe nasze osiedle.", "NA", ""),
        ("Sprawdź na profilu {X}, czy ogłoszenie jest wciąż aktualne.", "NA", ""),
    ],
    "val": [
        ("Szczegółowy opis trasy udostępnił wczoraj {X}.", "NOM", "użytkownik "),
        ("Zgłoszenie błędu przekazałem dalej do {X}.", "GEN", "użytkownika "),
        ("Konto {X} regularnie publikuje ostrzeżenia drogowe.", "NA", ""),
    ],
    "test": [
        ("Odpowiedź w sprawie terminu przyszła rano od {X}.", "GEN", "użytkownika "),
        ("W dyskusji na forum zgodziłem się z {X}.", "INS", "użytkownikiem "),
        ("Skontaktuj się z użytkownikiem {X} w wiadomości prywatnej.", "NA", ""),
    ],
}


def gen_mention(split: str, count: int, rng: random.Random) -> list[dict]:
    rows = []
    for idx in range(count):
        raw, spoken = rng.choice(MENTIONS)
        tpl, case, pref = rng.choice(MN_TPL[split])
        pre, post = tpl.split("{X}")
        norm = pref + spoken
        lab = (case, "NA", "NA", "NA")
        r = B.build([pre, _seg(raw, norm, "MENTION", "DEFAULT", lab), post])
        r.update({"id": f"pl_gap_mn_{split[:2]}{idx:05d}", "split": split, "source": "gap_mention"})
        rows.append(r)
    return rows


# ------------------------------------------------------------------ 6. ELONGATION + Polish double-letter clean negatives
# Categorized elongations so every word fits its carrier sentence grammatically!
ELONG_CATS = [
    ("excl", [
        ("Dzięki", "Dzi", "ę", "ki"), ("Super", "S", "u", "per"), ("Hej", "H", "e", "j"),
        ("Nie", "Ni", "e", ""), ("Tak", "T", "a", "k"), ("Brawo", "Br", "a", "wo"),
        ("Nareszcie", "Nareszci", "e", ""), ("Świetnie", "Świ", "e", "tnie"),
        ("Pięknie", "Pi", "ę", "knie"), ("Dobrze", "Dobrz", "e", ""),
    ], {
        "train": [
            "{X}, właśnie o to mi chodziło od samego początku!",
            "{X}! To naprawdę wspaniała wiadomość dla całej ekipy.",
            "{X}, nie spodziewałam się aż tak szybkiej reakcji.",
            "{X}, napisz mi jeszcze tylko, o której się spotkamy.",
            "Komentarz pod filmem brzmiał krótko: {X}!",
        ],
        "val": ["{X}, jak dobrze słyszeć takie wieści przed wyjazdem!"],
        "test": ["{X}, dokładnie takiego zakończenia wszyscy chcieli!"],
    }),
    ("intens", [
        ("bardzo", "b", "a", "rdzo"), ("strasznie", "straszni", "e", ""),
    ], {
        "train": [
            "Szczerze mówiąc, to jest {X} dobry pomysł na niedzielę.",
            "Po całym dniu w górach zupa smakowała {X} dobrze.",
            "W tym roku zima okazała się {X} mroźna na północy.",
            "Dzieci były {X} zadowolone z wycieczki do muzeum.",
        ],
        "val": ["Ten nowy szlak rowerowy okazał się {X} malowniczy."],
        "test": ["Sąsiedzi byli {X} wdzięczni za szybką pomoc."],
    }),
    ("weather", [
        ("zimno", "zimn", "o", ""), ("gorąco", "gor", "ą", "co"),
        ("pięknie", "pi", "ę", "knie"), ("cicho", "cich", "o", ""),
    ], {
        "train": [
            "Wczoraj na spacerze było {X}, więc szybko wróciliśmy do domu.",
            "W górach o świcie jest {X}, dlatego weź ciepłą kurtkę.",
            "Na działce wieczorem zrobiło się {X} i spokojnie.",
            "W tym lesie o poranku bywa naprawdę {X}.",
        ],
        "val": ["Nad jeziorem przed burzą zrobiło się wyjątkowo {X}."],
        "test": ["Na polanie po zachodzie słońca było już zupełnie {X}."],
    }),
    ("dur", [
        ("długo", "dł", "u", "go"), ("szybko", "sz", "y", "bko"),
    ], {
        "train": [
            "Czekałem na tę przesyłkę {X}, ale w końcu dotarła cała.",
            "Czas na urlopie minął nam stanowczo zbyt {X}.",
            "Pociąg jechał dzisiaj zaskakująco {X} mimo deszczu.",
            "Zespół rozwiązał tę usterkę naprawdę {X}.",
        ],
        "val": ["Remont mostu ciągnął się w tym roku wyjątkowo {X}."],
        "test": ["Kierowca dojechał na miejsce nadzwyczaj {X}."],
    }),
    ("verb_call", [
        ("Czekam", "Czek", "a", "m"), ("Proszę", "Pr", "o", "szę"),
        ("Uważaj", "Uważ", "a", "j"), ("Ratunku", "Ratunk", "u", ""),
    ], {
        "train": [
            "{X}, odezwij się jak tylko wysiądziesz na dworcu!",
            "{X}, spójrz na drogę, bo na zakręcie jest ślisko!",
            "Napisała w wiadomości tylko jedno słowo: {X}!",
        ],
        "val": ["W czacie od razu pojawiła się krótka odpowiedź: {X}!"],
        "test": ["Z drugiego pokoju dobiegło głośne wołanie: {X}!"],
    }),
]

# Clean hard negatives with legitimate Polish double letters (must NEVER be touched!)
DOUBLE_LETTER_CLEAN = {
    "train": [
        "Na poddaszu stara wanna została wymieniona na lekką kabinę prysznicową.",
        "Młoda panna czytała codzienny dziennik w miękkim fotelu przy oknie.",
        "Ten oddział banku oferuje całkowicie bezzwrotny dodatek dla nowych rodzin.",
        "Rozzłoszczony ssak uciekł z ogrodu zoologicznego, zanim przyjechała straż.",
        "W naszym mieście fontanna na rynku działa od wczesnej wiosny do jesieni.",
        "Inny kierownik zaproponował szeroką kooperację między wszystkimi szkołami.",
        "Na rozległej sawannie stado antylop zatrzymało się obok wyschniętego potoku.",
        "Babcia ugotowała na śniadanie delikatną kaszę mannę z malinami z ogródka.",
        "Każdy lekki podmuch wiatru poruszał miękkie zasłony w sypialni na poddaszu.",
        "Podwójna kolumna samochodów powoli wjeżdżała na rozległy dziedziniec zamku.",
        "Dziennikarz opisał dziwny przypadek z oddziału ratunkowego w sąsiednim powiecie.",
        "Bezsenność dokuczała mu przez cały tydzień, mimo że wypijał wieczorem melisę.",
        "Podróżnicy podziwiali kamienną ścianę zamku oraz głęboką fosę wokół murów.",
        "W przeddzień wyjazdu sprawdziliśmy dokładnie wszystkie zamki i okiennice.",
        "Willa nad jeziorem miała ogromny taras i słoneczny pokój dzienny na piętrze.",
        "Miękki dywan w pokoju dziecięcym bardzo łatwo utrzymać w czystości.",
        "Nauczycielka podkreśliła w dzienniku najważniejsze uwagi z lekcji polskiego.",
        "Bezzasadne zarzuty szybko upadły, gdy świadkowie złożyli spójne zeznania.",
        "Na rozstaju dróg stała stara kapliczka otoczona gęstym, zielonym żywopłotem.",
        "Kooperacja lokalnych rolników pozwoliła otworzyć wspólny sklep ze zdrową żywnością.",
    ],
    "val": [
        "Na poddaszu w miękkim świetle lampy leżał stary dziennik z przedwojennej willi.",
        "Oddział miejski uruchomił bezzwrotny program wsparcia dla młodych rodzin.",
    ],
    "test": [
        "Rozzłoszczony pies szczekał przy kamiennej fontannie na środku dziedzińca.",
        "Lekki wiatr kołysał zasłonami, a w oddali było słychać szum spokojnego morza.",
    ],
}


def gen_elongation(split: str, count: int, rng: random.Random) -> list[dict]:
    rows = []
    for idx in range(count):
        _, words, tpls_by_sp = rng.choice(ELONG_CATS)
        base, pre_w, ch, suf_w = rng.choice(words)
        rep = rng.randint(3, 6)
        raw = pre_w + ch * rep + suf_w
        tpl = rng.choice(tpls_by_sp[split])
        pre, post = tpl.split("{X}")
        r = B.build([pre, _seg(raw, base, "ELONGATION", "AS_WORD", NA4), post])
        r.update({"id": f"pl_gap_elong_{split[:2]}{idx:05d}", "split": split, "source": "gap_elongation"})
        rows.append(r)
    # Add Polish double-letter clean hard negatives
    for j, sent in enumerate(DOUBLE_LETTER_CLEAN[split]):
        rows.append({
            "id": f"pl_gap_dblclean_{split[:2]}{j:04d}",
            "split": split,
            "source": "clean_hard_double",
            "original": sent,
            "verbalized": sent,
            "spans": [],
        })
    return rows


# ------------------------------------------------------------------ 7. GPS coordinates & Polish license plates
GPS_TPL = {
    "train": [
        ("Odbiornik nawigacji wskazał pozycję {X} niedaleko schroniska.", "ACC"),
        ("Statek nadał swoje współrzędne {X} przed wejściem do portu.", "ACC"),
        ("Na mapie zaznaczono punkt obserwacyjny {X} w paśmie górskim.", "ACC"),
        ("Ratownicy dotarli dokładnie pod współrzędne {X}.", "ACC"),
        ("Stacja meteorologiczna pracuje w lokalizacji {X}.", "LOC"),
        ("W dzienniku pokładowym zapisano położenie {X}.", "ACC"),
    ],
    "val": [("Dron zapisał w logu dokładną pozycję {X}.", "ACC")],
    "test": [("Nadajnik satelitarny wysłał współrzędne {X} tuż przed świtem.", "ACC")],
}

PLATE_TPL = {
    "train": [
        "Przed bramą zaparkował srebrny samochód o numerze rejestracyjnym {X}.",
        "Kamera na wjeździe odczytała tablicę {X} bez żadnego błędu.",
        "Na parkingu pod blokiem stoi auto z rejestracją {X}.",
        "Kierowca pojazdu o numerach {X} proszony jest o przestawienie auta.",
        "W zgłoszeniu podano biały furgon na tablicach {X}.",
        "Bramka autostradowa automatycznie rozpoznała numer {X}.",
    ],
    "val": ["Ochrona zapisała w zeszycie wjazd auta o numerze {X}."],
    "test": ["Świadek zapamiętał ciemne kombi z rejestracją {X}."],
}

PL_PREFIXES = ["WA", "WB", "WI", "KR", "DW", "GD", "GA", "PO", "LU", "SZ", "BI", "KT", "RZ", "EL", "NO", "OP", "TK", "ZG"]
PLATE_LETTERS = "ACEFGHIJKLMNPRSTUWXYZ"


def _deg_word(n: int) -> str:
    c, nb = N.noun_slot(n, "NOM", "m3")
    return f"{N.cardinal(n, 'NOM', 'm3')} {B.P.noun('stopień').form(c, nb)}"


def _min_word(n: int) -> str:
    c, nb = N.noun_slot(n, "NOM", "f")
    return f"{N.cardinal(n, 'NOM', 'f')} {B.P.noun('minuta').form(c, nb)}"


def gen_gps_plates(split: str, count: int, rng: random.Random) -> list[dict]:
    rows = []
    half = count // 2
    # GPS
    for idx in range(half):
        lat_d = rng.randint(1, 75)
        lat_m = rng.randint(0, 59)
        lon_d = rng.randint(1, 175)
        lon_m = rng.randint(0, 59)
        ns = rng.choices(["N", "S"], [0.8, 0.2])[0]
        ew = rng.choices(["E", "W"], [0.8, 0.2])[0]
        ns_w = "szerokości północnej" if ns == "N" else "szerokości południowej"
        ew_w = "długości wschodniej" if ew == "E" else "długości zachodniej"
        raw = f"{lat_d}°{lat_m:02d}'{ns} {lon_d}°{lon_m:02d}'{ew}"
        norm = f"{_deg_word(lat_d)} {_min_word(lat_m)} {ns_w} {_deg_word(lon_d)} {_min_word(lon_m)} {ew_w}"
        tpl, gcase = rng.choice(GPS_TPL[split])
        pre, post = tpl.split("{X}")
        r = B.build([pre, _seg(raw, norm, "MEASURE", "DEFAULT", (gcase, "FEM", "SG", "INAN")), post])
        r.update({"id": f"pl_gap_gps_{split[:2]}{idx:05d}", "split": split, "source": "gap_gps"})
        rows.append(r)
    # Polish license plates
    for idx in range(count - half):
        pref = rng.choice(PL_PREFIXES)
        if rng.random() < 0.65:
            digs = "".join(str(rng.randint(0, 9)) for _ in range(5))
            raw = f"{pref} {digs}"
            norm = f"{L.spell(pref)} {' '.join(N.cardinal(int(d), 'NOM', 'm3') for d in digs)}"
        else:
            d1 = str(rng.randint(1, 9))
            lt = rng.choice(PLATE_LETTERS)
            d3 = "".join(str(rng.randint(0, 9)) for _ in range(3))
            raw = f"{pref} {d1}{lt}{d3}"
            norm = f"{L.spell(pref)} {N.cardinal(int(d1), 'NOM', 'm3')} {L.LETTERS[lt]} {' '.join(N.cardinal(int(d), 'NOM', 'm3') for d in d3)}"
        tpl = rng.choice(PLATE_TPL[split])
        pre, post = tpl.split("{X}")
        r = B.build([pre, _seg(raw, norm, "DIGITS", "DIGIT_BY_DIGIT", NA4), post])
        r.update({"id": f"pl_gap_plate_{split[:2]}{idx:05d}", "split": split, "source": "gap_plates"})
        rows.append(r)
    return rows


def main():
    rng = random.Random(20261222)
    quotas = {
        "train": {"math": 4500, "letter": 2500, "dec": 4500, "ht": 1800, "mn": 1800, "elong": 1000, "gps": 1800},
        "val":   {"math": 130,  "letter": 120,  "dec": 130,  "ht": 70,   "mn": 70,   "elong": 55,   "gps": 60},
        "test":  {"math": 130,  "letter": 120,  "dec": 130,  "ht": 70,   "mn": 70,   "elong": 55,   "gps": 60},
    }
    all_rows = []
    seen = set()
    bad_cnt = Counter()
    for sp, q in quotas.items():
        gen_rows = (
            gen_math(sp, q["math"], rng)
            + gen_letter(sp, q["letter"], rng)
            + gen_decimal(sp, q["dec"], rng)
            + gen_hashtag(sp, q["ht"], rng)
            + gen_mention(sp, q["mn"], rng)
            + gen_elongation(sp, q["elong"], rng)
            + gen_gps_plates(sp, q["gps"], rng)
        )
        for r in gen_rows:
            if r["original"] in seen:
                continue
            errs = V.check(r)
            if errs:
                bad_cnt[errs[0]] += 1
                continue
            seen.add(r["original"])
            all_rows.append(r)

    OUT_PATH.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in all_rows) + "\n", encoding="utf-8")
    by_sp = Counter(r["split"] for r in all_rows)
    by_src = Counter(r["source"] for r in all_rows)
    print(f"Wrote {len(all_rows):,} verified programmatic gap rows -> {OUT_PATH}")
    print("By split:", dict(by_sp))
    print("By source:", dict(by_src))
    if bad_cnt:
        print("REJECTED by v1_verify.check:", dict(bad_cnt))
        sys.exit(1)


if __name__ == "__main__":
    main()
