#!/usr/bin/env python3
"""Verified noun paradigms from morfeusz2.generate() (SGJP), with curated sub-gender per lemma.

noun("lekarz").form("GEN", "PL") -> "lekarzy". Categories (CATS) are used by the slot templates (`@workers`).
"""
from __future__ import annotations

import functools

import morfeusz2

import pl_numerals as N

_M = morfeusz2.Morfeusz()
_MC = {"NOM": "nom", "GEN": "gen", "DAT": "dat", "ACC": "acc", "INS": "inst", "LOC": "loc"}
_BADQ = ("daw", "rzad", "przest", "pszcz", "indyw", "po_liczebniku", "niezal", "gwar", "reg", "arch",
         "nienorm", "niepopr", "hist")

# category -> "subgender: lemmas"
CATS: dict[str, dict[str, str]] = {
    "workers": {"m1": "pracownik lekarz inżynier kierowca nauczyciel policjant strażak ratownik urzędnik górnik żołnierz "
                      "kucharz listonosz ochroniarz programista elektryk hydraulik mechanik spawacz magazynier kurier "
                      "sprzedawca księgowy tłumacz dziennikarz aktor muzyk naukowiec badacz specjalista konsultant "
                      "analityk kelner piekarz rolnik murarz technik operator inspektor sędzia notariusz weterynarz"},
    "women": {"f": "pielęgniarka kobieta nauczycielka lekarka studentka uczennica pracownica położna aktorka "
                   "piosenkarka zawodniczka dziewczyna wolontariuszka klientka pacjentka siatkarka sprzedawczyni "
                   "dziennikarka kelnerka urzędniczka"},
    "people": {"m1": "student uczeń pacjent klient użytkownik mieszkaniec turysta kibic uczestnik widz pasażer kandydat "
                     "zawodnik piłkarz biegacz rowerzysta kierowca emeryt wolontariusz senator poseł radny gość członek "
                     "wyborca abonent czytelnik słuchacz subskrybent klient mężczyzna chłopiec sąsiad świadek "
                     "przestępca delegat ekspert absolwent doktorant stypendysta rodzic akcjonariusz inwestor",
               "f": "osoba"},
    "persons": {"f": "osoba"},
    "animals": {"m2": "pies kot koń ptak tygrys słoń wilk niedźwiedź królik chomik kogut baran bocian łabędź żubr "
                      "delfin pingwin motyl wróbel jeleń",
                "f": "krowa owca koza kura kaczka ryba mysz sowa sarna pszczoła papuga świnia gęś żyrafa żaba mrówka"},
    "col": {"col": "dziecko niemowlę zwierzę szczenię kurczę kocię jagnię prosię cielę źrebię pisklę"},
    "kids": {"col": "dziecko"},
    "young": {"col": "szczenię kurczę kocię jagnię prosię cielę źrebię pisklę"},
    "pt": {"pt": "drzwi nożyczki okulary skrzypce sanie spodnie wrota widły grabie szczypce kleszcze obcęgi usta "
                 "rajstopy dżinsy szorty legginsy kalesony majtki"},
    "clothes_pt": {"pt": "spodnie rajstopy dżinsy szorty okulary majtki"},
    "tools_pt": {"pt": "nożyczki szczypce obcęgi grabie widły"},
    "doors": {"pt": "drzwi"},
    "buildings": {"m3": "dom budynek blok hotel szpital dworzec magazyn kościół most sklep zamek pałac urząd garaż",
                  "f": "szkoła fabryka biblioteka restauracja apteka przychodnia hala stacja elektrownia kamienica willa",
                  "n": "przedszkole muzeum lotnisko schronisko kino osiedle mieszkanie biuro laboratorium"},
    "places": {"n": "miasto województwo miasteczko państwo miejsce", "f": "gmina wieś dzielnica miejscowość wyspa ulica",
               "m3": "kraj powiat region park plac rynek"},
    "rooms": {"m3": "pokój balkon korytarz", "f": "łazienka kuchnia sypialnia sala piwnica", "n": "pomieszczenie piętro"},
    "documents": {"m3": "dokument raport formularz wniosek list podpis załącznik artykuł paragraf przepis egzemplarz "
                        "certyfikat kontrakt", "f": "umowa faktura strona kopia książka gazeta ustawa opinia recenzja "
                                                   "notatka ulotka broszura decyzja", "n": "zaświadczenie zdjęcie zadanie "
                                                                                           "pytanie zgłoszenie zamówienie"},
    "goods": {"m3": "telefon laptop komputer monitor stół rower samochód bilet zegar ekran kabel ręcznik garnek talerz "
                    "kubek nóż widelec zestaw produkt prezent plecak zeszyt długopis obraz dywan fotel głośnik aparat",
              "f": "koszulka lampa bateria szafa półka torba butelka paczka książka sukienka kurtka czapka piłka poduszka "
                   "doniczka świeca szklanka puszka zabawka ładowarka walizka",
              "n": "krzesło łóżko lustro pudełko pióro biurko opakowanie urządzenie radio wiadro"},
    "food": {"n": "jajko jabłko ciastko piwo danie", "f": "bułka cytryna kanapka pizza pomarańcza kawa herbata marchewka "
                                                          "cebula łyżka łyżeczka szklanka kromka tabliczka",
             "m3": "banan pomidor ogórek ziemniak pączek pieróg naleśnik plasterek ząbek kotlet jogurt chleb"},
    "tech": {"m3": "serwer plik komputer proces błąd test moduł router czujnik port folder rekord wiersz komunikat problem "
                   "alarm przełącznik sterownik silnik panel falownik", "f": "aplikacja kamera karta sieć baza funkcja "
                                                                          "wiadomość lampa żarówka aktualizacja awaria "
                                                                          "usługa pralka zmywarka", "n": "urządzenie gniazdko "
                                                                                                        "konto okno "
                                                                                                        "powiadomienie hasło"},
    "sensors": {"m3": "czujnik alarm przełącznik licznik sterownik detektor", "f": "kamera lampa żarówka roleta",
                "n": "urządzenie gniazdko powiadomienie"},
    "events": {"m3": "mecz koncert wypadek pożar wykład egzamin turniej wyścig festiwal lot kurs etap strajk przetarg "
                     "projekt sezon odcinek", "f": "konferencja wystawa podróż wycieczka lekcja kontrola runda operacja "
                                                 "interwencja próba kolizja awaria rozprawa zmiana",
               "n": "spotkanie szkolenie zebranie posiedzenie głosowanie badanie"},
    "sport": {"m2": "gol", "m3": "punkt set mecz medal rzut karny", "f": "bramka kartka runda", "n": "zwycięstwo okrążenie"},
    "vehicles": {"m3": "samochód autobus pociąg tramwaj rower motocykl samolot statek śmigłowiec wagon czołg traktor "
                       "radiowóz kontener", "f": "ciężarówka karetka łódź taksówka hulajnoga przyczepa"},
    "timeunits": {"f": "godzina minuta sekunda doba", "m3": "dzień tydzień miesiąc rok"},
    "hours": {"f": "godzina"}, "minutes": {"f": "minuta"}, "seconds": {"f": "sekunda"}, "days": {"m3": "dzień"},
    "weeks": {"m3": "tydzień"}, "months": {"m3": "miesiąc"}, "years": {"m3": "rok"}, "shifts": {"f": "zmiana"},
    "abstract": {"m3": "sposób etap powód warunek element przykład rodzaj typ wariant punkt krok krąg rozdział",
                 "f": "część grupa zasada próba metoda kategoria wersja cecha propozycja zmiana skarga różnica",
                 "n": "miejsce rozwiązanie zadanie pytanie ćwiczenie"},
    "business": {"m3": "bank oddział sklep magazyn kontrakt patent etat udział", "f": "firma spółka fabryka "
                 "akcja inwestycja transakcja placówka marka oferta", "n": "przedsiębiorstwo biuro stanowisko zlecenie"},
    "medical": {"m3": "zabieg przypadek zgon test respirator oddział przeszczep", "f": "tabletka kapsułka dawka operacja "
                "szczepionka karetka kropla ampułka", "n": "łóżko badanie zakażenie zwolnienie"},
    "nature": {"n": "drzewo jezioro trzęsienie", "f": "rzeka roślina góra planeta gwiazda wyspa róża burza", "m3": "krzew kwiat las "
               "wulkan gatunek szczyt staw"},
    "steps": {"m3": "stopień krok", "f": "sztuka para", "n": "piętro"},
    "degrees": {"m3": "stopień"}, "percent": {"m3": "procent"}, "pieces": {"f": "sztuka"}, "points": {"m3": "punkt"},
    "gospodarstwa": {"n": "gospodarstwo"}, "currency": {"m3": "złoty dolar grosz cent frank rubel jen funt juan", "f": "korona hrywna"},
}
# lemmas whose SGJP readings hide the wanted lexeme: lemma -> (morfeusz lemma id)
_ID = {"rok": "rok:Sm3~lata", "oko": "oko:Sn_col", "zwierzę": "zwierzę", "bar": "bar:Sm3~a"}
_FIX = {  # (lemma, case, number) -> form, where SGJP lists several current variants
    ("dzień", "NOM", "PL"): "dni", ("dzień", "ACC", "PL"): "dni", ("lumen", "GEN", "SG"): "lumena",
    ("megabajt", "GEN", "SG"): "megabajta", ("profesor", "NOM", "PL"): "profesorowie", ("procent", "GEN", "SG"): "procenta",
    ("procent", "NOM", "PL"): "procent", ("procent", "ACC", "PL"): "procent", ("procent", "GEN", "PL"): "procent",
    ("sanie", "GEN", "PL"): "sań", ("inspektor", "NOM", "PL"): "inspektorzy", ("ręka", "INS", "PL"): "rękami",
    ("raz", "GEN", "PL"): "razy", ("milimol", "GEN", "SG"): "milimola", ("oko", "INS", "PL"): "oczami", ("rok", "NOM", "PL"): "lata",
    ("kontrakt", "NOM", "PL"): "kontrakty", ("kontrakt", "ACC", "PL"): "kontrakty", ("piętro", "GEN", "PL"): "pięter",
    ("sarna", "GEN", "PL"): "saren", ("torba", "GEN", "PL"): "toreb", ("uczeń", "GEN", "PL"): "uczniów",
    ("uczeń", "ACC", "PL"): "uczniów", ("samolot", "GEN", "SG"): "samolotu", ("lot", "GEN", "SG"): "lotu",
    ("przypadek", "GEN", "SG"): "przypadku", ("dżinsy", "GEN", "PL"): "dżinsów", ("szczypce", "GEN", "PL"): "szczypiec",
    ("mecz", "GEN", "PL"): "meczów", ("gęś", "INS", "PL"): "gęsiami", ("zamek", "GEN", "SG"): "zamku",
    ("kleszcze", "GEN", "PL"): "kleszczy", ("folder", "GEN", "SG"): "folderu", ("sędzia", "DAT", "SG"): "sędziemu"}
# SGJP lists currencies as m2; the guide counts them like m3 (`za jeden dolar`, INAN)
_AS_M3 = {"złoty", "dolar", "grosz", "cent", "frank", "rubel", "jen", "funt", "juan", "bitcoin"}
_INAN_M2 = {"gol"}
_PREFIXED = ("mili", "mikro", "nano", "mega", "giga", "tera", "peta", "kilo", "hekto", "decy")
_LBL = {"m1": ("MASC", "ANIM"), "m2": ("MASC", "ANIM"), "m3": ("MASC", "INAN"), "f": ("FEM", "INAN"),
        "n": ("NEUT", "INAN"), "col": ("NEUT", "ANIM"), "pt": ("PLURAL_ONLY", "INAN")}
ANIM_F = set((CATS["women"]["f"] + " osoba wnuczka córka siostra matka babcia sąsiadka koleżanka turystka żona ciotka kuzynka mieszkanka " + CATS["animals"]["f"]).split())


class Noun:
    def __init__(self, lemma: str, g: str, forms: dict[tuple[str, str], str], variants: dict):
        self.lemma, self.g, self.forms, self.variants = lemma, g, forms, variants

    def form(self, case: str, number: str = "SG") -> str:
        return self.forms[(case, "PL" if self.g == "pt" else number)]

    @property
    def labels(self) -> tuple[str, str]:
        """(gender, animacy) labels of the span that counts this noun."""
        gen, an = _LBL[self.g]
        return gen, "ANIM" if self.lemma in ANIM_F else "INAN" if self.lemma in _INAN_M2 else an

    def after(self, slot: tuple[str, str]) -> str:
        return self.form(*slot)


def _generate(lemma: str, g: str) -> dict[tuple[str, str], list[str]]:
    mg = "n" if g in ("col", "pt") else g
    out: dict = {}
    for form, lid, tag, _, quals in _M.generate(lemma):
        p = tag.split(":")
        if p[0] != "subst" or p[3] != mg or (lemma in _ID and lid != _ID[lemma]):
            continue
        if g in ("col", "pt") and p[-1] != g:
            continue
        bad = any(t.strip(". ").startswith(_BADQ) for q in quals for t in q.split(","))
        for num in p[1].split("."):
            for c in p[2].split("."):
                for C, mc in _MC.items():
                    if mc == c:
                        out.setdefault((C, num.upper()), [])
                        if not bad and form not in out[(C, num.upper())]:
                            out[(C, num.upper())].append(form)
    return out


_ADJ_NOUNS = {"księgowy", "radny"}      # substantivised adjectives, still subst in SGJP


@functools.lru_cache(maxsize=None)
def noun(lemma: str, g: str | None = None) -> Noun:
    g = g or GENDER_OF[lemma]
    v = _generate(lemma, g)
    if lemma in _AS_M3:
        v = _generate(lemma, "m2") or v
        v[("ACC", "SG")] = v[("NOM", "SG")]
    prefix = ""
    if not v:
        for p in _PREFIXED:
            if lemma.startswith(p) and (v := _generate(lemma[len(p):], g)):
                prefix = p
                break
    if not v:
        raise KeyError(f"no SGJP paradigm: {lemma} {g}")
    forms, var = {}, {}
    for c in N.CASES:
        for num in ("PL",) if g == "pt" else ("SG", "PL"):
            opts = [prefix + x for x in v.get((c, num), [])]
            fix = _FIX.get((lemma, c, num))
            if fix:
                assert fix in opts or lemma in ("procent", "raz", "milimol"), (lemma, c, num, fix, opts)
                opts = [fix] + [o for o in opts if o != fix]
            if not opts:
                raise KeyError(f"no form: {lemma} {g} {c} {num}")
            forms[(c, num)] = opts[0]
            if len(opts) > 1:
                var[(c, num)] = opts
    return Noun(lemma, g, forms, var)


UNIT_LEMMAS = {
    "m3": "wat kilowat megawat gigawat miliwat wolt kilowolt miliwolt amper miliamper herc kiloherc megaherc gigaherc decybel "
          "stopień hektopaskal gigapaskal megapaskal kilopaskal paskal bar milibar siwert mikrosiwert milisiwert nanosiwert "
          "mikrogram miligram gram kilogram metr kilometr centymetr milimetr mikrometr nanometr litr mililitr decylitr hektolitr "
          "bajt kilobajt megabajt gigabajt terabajt bit kilobit megabit gigabit luks lumen kelwin niuton dżul kilodżul "
          "megadżul om kiloom hektar milimol cal piksel megapiksel obrót punkt procent dzień miesiąc tydzień rok komplet węzeł",
    "f": "kilowatogodzina megawatogodzina watogodzina gigawatogodzina amperogodzina miliamperogodzina tona sekunda "
         "milisekunda minuta godzina sztuka osoba strona kaloria kilokaloria mila klatka para",
    "n": "opakowanie"}
GENDER_OF: dict[str, str] = {}
for _c in CATS.values():
    for _g, _ls in _c.items():
        for _l in _ls.split():
            GENDER_OF.setdefault(_l, _g)
for _g, _ls in UNIT_LEMMAS.items():
    for _l in _ls.split():
        GENDER_OF.setdefault(_l, _g)


def category(name: str) -> list[Noun]:
    return [noun(x, g) for g, ls in CATS[name].items() for x in ls.split()]


def all_lemmas() -> list[tuple[str, str]]:
    return sorted(GENDER_OF.items())


if __name__ == "__main__":
    bad = []
    for l, g in all_lemmas() + [(x, g) for c in CATS.values() for g, ls in c.items() for x in ls.split()]:
        try:
            noun(l, g)
        except KeyError as e:
            bad.append(str(e))
    print(len(GENDER_OF), "lemmas; problems:", sorted(set(bad)))
    for l, g in all_lemmas():
        try:
            for k, o in noun(l, g).variants.items():
                if k != ("LOC", "SG"):
                    print(l, *k, o, end="; ")
        except KeyError:
            pass
