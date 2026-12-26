#!/usr/bin/env python3
"""Single source of truth for units, currencies, abbreviations, acronyms, chemistry and English / brand readings.

Used by the generators, by the clean-negative filter and by the completeness check on LLM-annotated rows.
"""
from __future__ import annotations

import re

import pl_numerals as N
from pl_nouns import Noun, noun

PLL = "A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż"

# ------------------------------------------------------------------ units: raw -> (head lemma, tail, adjective)
_SEC, _H = " na sekundę", " na godzinę"
UNITS: dict[str, tuple[str, str, str]] = {}


def _u(spec: str, tail: str = "", adj: str = ""):
    for x in spec.split():
        raw, lem = x.split("=")
        UNITS[raw.replace("_", " ")] = (lem, tail, adj)


_u("W=wat kW=kilowat MW=megawat GW=gigawat mW=miliwat V=wolt kV=kilowolt mV=miliwolt A=amper mA=miliamper Hz=herc kHz=kiloherc "
   "MHz=megaherc GHz=gigaherc dB=decybel hPa=hektopaskal GPa=gigapaskal MPa=megapaskal kPa=kilopaskal Pa=paskal bar=bar "
   "mbar=milibar Sv=siwert µSv=mikrosiwert mSv=milisiwert nSv=nanosiwert µg=mikrogram mg=miligram g=gram kg=kilogram t=tona "
   "m=metr km=kilometr cm=centymetr mm=milimetr µm=mikrometr nm=nanometr l=litr L=litr ml=mililitr dl=decylitr hl=hektolitr "
   "B=bajt kB=kilobajt MB=megabajt GB=gigabajt TB=terabajt Mb=megabit Gb=gigabit lx=luks lm=lumen K=kelwin N=niuton J=dżul "
   "kJ=kilodżul MJ=megadżul Ω=om kΩ=kiloom ha=hektar mmol=milimol px=piksel Mpx=megapiksel kWh=kilowatogodzina "
   "MWh=megawatogodzina Wh=watogodzina GWh=gigawatogodzina Ah=amperogodzina mAh=miliamperogodzina s=sekunda ms=milisekunda "
   "min=minuta h=godzina cal=kaloria kcal=kilokaloria")
_u("°C=stopień", " Celsjusza")
_u("°F=stopień", " Fahrenheita")
_u("°=stopień")
_u("m/s=metr km/s=kilometr Mb/s=megabit Mbps=megabit Gbps=gigabit Gb/s=gigabit kbps=kilobit MB/s=megabajt GB/s=gigabajt l/s=litr", _SEC)
_u("km/h=kilometr µSv/h=mikrosiwert mSv/h=milisiwert nSv/h=nanosiwert l/h=litr", _H)
_u("l/min=litr obr./min=obrót", " na minutę")
_u("m²=metr m2=metr km²=kilometr km2=kilometr cm²=centymetr", "", "kwadratowy")
_u("m³=metr m3=metr cm³=centymetr cm3=centymetr", "", "sześcienny")
_u("µg/m³=mikrogram mg/m³=miligram µg/m3=mikrogram g/m³=gram kg/m³=kilogram", " na metr sześcienny")
_u("W/m²=wat kWh/m²=kilowatogodzina l/m²=litr", " na metr kwadratowy")
_u("mg/dl=miligram", " na decylitr")
_u("mmol/l=milimol mg/l=miligram g/l=gram µg/l=mikrogram", " na litr")
_u("mg/kg=miligram kcal/kg=kilokaloria", " na kilogram")
_u("l/100_km=litr kWh/100_km=kilowatogodzina", " na sto kilometrów")
_u("mmHg=milimetr", " słupa rtęci")
# dotted / word abbreviations used as units (head noun; the dot belongs to the span unless it ends the sentence)
_u("szt.=sztuka os.=osoba godz.=godzina min.=minuta sek.=sekunda tyg.=tydzień mies.=miesiąc str.=strona pkt=punkt pkt.=punkt "
   "kpl.=komplet opak.=opakowanie")
_u("pkt_proc.=punkt", "", "procentowy")
INDECL_UNITS = {"ppm": "pe pe em", "ppb": "pe pe be"}
TIME_UNITS = {"s", "ms", "min", "h", "min.", "sek.", "godz.", "mies.", "tyg."}
for _k in [k for k in UNITS if "µ" in k]:            # MICRO SIGN and GREEK MU
    UNITS[_k.replace("µ", "μ")] = UNITS[_k]


class Unit:
    def __init__(self, raw: str):
        self.raw = raw
        self.indecl = INDECL_UNITS.get(raw)
        if not self.indecl:
            lem, self.tail, self.adj = UNITS[raw]
            self.noun: Noun = noun(lem)

    def say(self, case: str, number: str) -> str:
        if self.indecl:
            return self.indecl
        a = " " + N.adj_form(self.adj, case, self.noun.g, number) if self.adj else ""
        return self.noun.form(case, number) + a + self.tail

    @property
    def g(self) -> str:
        return "m3" if self.indecl else self.noun.g

    @property
    def labels(self) -> tuple[str, str]:
        return ("NA", "INAN") if self.indecl else self.noun.labels


# ------------------------------------------------------------------ currencies: raw -> (lemma, subunit lemma, adjective)
CURRENCIES = {"zł": ("złoty", "grosz", ""), "PLN": ("złoty", "grosz", ""), "€": ("euro", "cent", ""), "EUR": ("euro", "cent", ""),
              "euro": ("euro", "cent", ""), "$": ("dolar", "cent", ""), "USD": ("dolar", "cent", ""),
              "CHF": ("frank", "", "szwajcarski"), "£": ("funt", "pens", ""), "GBP": ("funt", "pens", ""),
              "CZK": ("korona", "", "czeski"), "UAH": ("hrywna", "", ""), "gr": ("grosz", "", ""), "JPY": ("jen", "", "")}
_EURO = {(c, n): "euro" for c in N.CASES for n in ("SG", "PL")}
_PENS = dict(zip([(c, "SG") for c in N.CASES] + [(c, "PL") for c in N.CASES],
                 "pens pensa pensowi pens pensem pensie pensy pensów pensom pensy pensami pensach".split()))


def currency_noun(lemma: str) -> Noun:
    if lemma == "euro":
        return Noun("euro", "n", _EURO, {})
    if lemma == "pens":
        return Noun("pens", "m3", _PENS, {})
    return noun(lemma, "m3" if lemma not in ("korona", "hrywna") else "f")


# ------------------------------------------------------------------ letters
LETTERS = dict(zip("AĄBCĆDEĘFGHIJKLŁMNŃOÓPQRSŚTUVWXYZŹŻ",
                   "a|ą|be|ce|cie|de|e|ę|ef|gie|ha|i|jot|ka|el|eł|em|en|eń|o|o kreskowane|pe|ku|er|es|eś|te|u|fau|wu|iks|igrek|zet|"
                   "ziet|żet".split("|")))


def spell(s: str) -> str:
    return " ".join(LETTERS[c] for c in s.upper())


# ------------------------------------------------------------------ acronyms
# letter-by-letter Polish readings (ABBR / LETTER_BY_LETTER)
ACR_LETTERS = ("PKP NFZ NBP ONZ UE MSZ TVP KRS KNF PZU PKO TVN GPW PSL PZPN AGH UW UJ MSWiA PRL DNA RNA HIV USA RPO "
               "CBA CBŚ ABW NSA PKB GDDKiA PSE WZW EKG USG RTG KGHM PGE TK NIK IPN UMK PWN AWF BHP OC AC PKS WKD SKM MPK ZTM "
               "PGNiG PZL PIP NCBR NCN KE EBC MFW WHO RMF PAP PAN MZK BIK LCD CD DVD PC WC HD TV").split()
_ACR_SPECIAL = {"IMGW": "i em gie wu", "MSWiA": "em es wu i a", "GDDKiA": "gie de de ka i a", "PGNiG": "pe gie en i gie",
                "USA": "u es a", "TV": "te fau", "TVP": "te fau pe", "TVN": "te fau en", "DVD": "de fau de", "HIV": "hif",
                "PC": "pe ce", "CD": "ce de", "PAP": "pap", "PAN": "pan", "NIK": "nik", "BIK": "bik", "PIP": "pip"}
_ACR_SPECIAL = {k: v for k, v in _ACR_SPECIAL.items()}
# read as a word (ABBR / AS_WORD)
ACR_WORDS = {"ZUS": "zus", "GUS": "gus", "MON": "mon", "NATO": "nato", "NIP": "nip", "PESEL": "pesel", "PIT": "pit", "CIT": "cit", "VAT": "wat",
             "UOKiK": "uokik", "LOT": "lot", "NIK": "nik", "PAP": "pap", "PAN": "pan", "BIK": "bik", "HIV": "hif", "AIDS": "ejds",
             "KRUS": "krus", "PFRON": "pefron", "SOR": "sor", "MOPS": "mops", "GOPR": "gopr", "WOPR": "wopr", "TOPR": "topr",
             "SMS": "esemes", "MMS": "ememes", "PIN": "pin", "SIM": "sim", "REGON": "regon", "BLIK": "blik", "OZE": "oze",
             "UNESCO": "unesko", "UEFA": "uefa", "FIFA": "fifa", "NASA": "nasa", "OPEC": "opek", "PIP": "pip", "WAT": "wat",
             "SGGW": "", "RODO": "rodo", "CKE": "", "PEFRON": ""}
ACR_WORDS = {k: v for k, v in ACR_WORDS.items() if v}
# English-read acronyms (LATIN / TRANSLIT_EN) and technical letter acronyms read with Polish letters
ACR_EN = {"AI": "ej aj", "IT": "aj ti", "B2B": "bi tu bi", "B2C": "bi tu si", "PR": "pi ar", "CEO": "si i oł", "IoT": "aj oł ti",
          "UX": "ju iks", "API": "ej pi aj", "ID": "aj di", "VIP": "wip", "CV": "si wi", "BMW": "be em wu", "VR": "wi ar", "FBI": "ef bi aj", "BBC": "bi bi si"}
ACR_TECH = ("CPU GPU USB PDF URL HTML GPS SQL HTTP LTE NFC CSS XML HDMI SSD HDD DJ GSM CSV RSS BMI DPD DHL PCR "
            "UV RGB PHP TCP IP SMTP FTP SSL SSH").split()
_TECH_SPECIAL = {"VPN": "fau pe en", "DJ": "didżej", "RAM": "ram", "LED": "led", "ROM": "rom", "JSON": "dżejson", "LAN": "lan"}


def acronym_table() -> dict[str, tuple[str, str, str]]:
    """raw -> (norm, semiotic_class, reading_mode)."""
    t = {}
    for a in ACR_LETTERS + ["IMGW"] + ACR_TECH + ["VPN"]:
        t[a] = (_ACR_SPECIAL.get(a) or _TECH_SPECIAL.get(a) or spell(a), "ABBR", "LETTER_BY_LETTER")
    for a in ("RAM", "LED", "ROM", "LAN"):
        t[a] = (_TECH_SPECIAL[a], "ABBR", "AS_WORD")
    for a, r in ACR_WORDS.items():
        t[a] = (r, "ABBR", "AS_WORD")
    for a, r in list(ACR_EN.items()) + [("DJ", "didżej"), ("JSON", "dżejson")]:
        t[a] = (r, "LATIN", "TRANSLIT_EN")
    t["BMW"] = ("be em wu", "ABBR", "LETTER_BY_LETTER")
    return t


ACRONYMS = acronym_table()
# hyphenated Polish case endings of acronyms: ZUS-u, SMS-a, PIT-ów. Letter acronyms: the ending joins the last letter name.
ACR_SUFFIX = {"u": "GEN", "a": "GEN|ACC", "owi": "DAT", "em": "INS", "ie": "LOC", "y": "NOM|ACC", "i": "NOM|ACC", "ów": "GEN",
              "om": "DAT", "ami": "INS", "ach": "LOC"}


def acronym_inflected(base: str, suf: str) -> str:
    r, _, mode = ACRONYMS[base]
    if base == "HIV":                                 # the devoiced f is w again before a vowel
        r = "hiw"
    if mode == "LETTER_BY_LETTER" and r[-1] in "aeiou" and not r.endswith("fau"):
        raise ValueError(f"{base}-{suf}: letter names ending in a vowel take no endings")
    if suf == "ie":            # MOPS-ie -> mopsie, SOR-ze is not written this way
        return soft_loc(r)
    if r[-1] in "kg" and suf == "em":
        suf = "iem"
    if r.endswith("fau") and suf == "u":
        return r + "u"
    return r + suf


# ------------------------------------------------------------------ chemistry / air quality
_CH = {"C": "ce", "O": "o", "H": "ha", "N": "en", "S": "es"}
CHEM = {"CO₂": "ce o dwa", "CO2": "ce o dwa", "NO₂": "en o dwa", "NO2": "en o dwa", "SO₂": "es o dwa", "SO2": "es o dwa",
        "O₃": "o trzy", "O3": "o trzy", "H₂O": "ha dwa o", "H2O": "ha dwa o", "CH₄": "ce ha cztery", "CH4": "ce ha cztery",
        "O₂": "o dwa", "NH₃": "en ha trzy", "N₂O": "en dwa o", "H₂S": "ha dwa es", "NOx": "en o iks", "H₂": "ha dwa",
        "H₂SO₄": "ha dwa es o cztery", "HCl": "ha ce el", "NaCl": "en a ce el", "CO": "ce o"}
PM = {"PM2.5": "pe em dwa kropka pięć", "PM2,5": "pe em dwa przecinek pięć", "PM10": "pe em dziesięć", "PM1": "pe em jeden"}

# ------------------------------------------------------------------ abbreviations
# invariable
ABBR_INV = {"np.": "na przykład", "m.in.": "między innymi", "tzn.": "to znaczy", "tj.": "to jest", "itd.": "i tak dalej",
            "itp.": "i tym podobne", "ok.": "około", "tzw.": "tak zwany", "wg": "według", "im.": "imienia", "ds.": "do spraw",
            "pt.": "pod tytułem", "ww.": "wyżej wymieniony", "zob.": "zobacz", "por.": "porównaj", "ur.": "urodzony",
            "zm.": "zmarł", "p.n.e.": "przed naszą erą", "n.e.": "naszej ery", "br.": "bieżącego roku", "ub.r.": "ubiegłego roku",
            "m.st.": "miasta stołecznego", "n.p.m.": "nad poziomem morza", "cd.": "ciąg dalszy", "cdn.": "ciąg dalszy nastąpi",
            "jw.": "jak wyżej", "dot.": "dotyczy", "wyd.": "wydanie", "r.ż.": "roku życia"}
# inflected nouns: raw -> (lemma, gender)
ABBR_NOUN = {"ul.": ("ulica", "f"), "al.": ("aleja", "f"), "pl.": ("plac", "m3"), "os.": ("osiedle", "n"), "m.": ("mieszkanie", "n"),
             "nr": ("numer", "m3"), "dr": ("doktor", "m1"), "prof.": ("profesor", "m1"), "inż.": ("inżynier", "m1"),
             "mgr": ("magister", "m1"), "nr.": ("numer", "m3"), "dr.": ("doktor", "m1"), "mgr.": ("magister", "m1"), "godz.": ("godzina", "f"), "tel.": ("telefon", "m3"), "woj.": ("województwo", "n"),
             "pow.": ("powiat", "m3"), "gm.": ("gmina", "f"), "ks.": ("ksiądz", "m1"), "gen.": ("generał", "m1"),
             "płk": ("pułkownik", "m1"), "kpt.": ("kapitan", "m1"), "str.": ("strona", "f"), "s.": ("strona", "f"),
             "r.": ("rok", "m3"), "w.": ("wiek", "m3"), "art.": ("artykuł", "m3"), "ust.": ("ustęp", "m3"), "pkt": ("punkt", "m3"),
             "poz.": ("pozycja", "f"), "rozdz.": ("rozdział", "m3"), "lek.": ("lekarz", "m1"), "min.": ("minuta", "f"),
             "sek.": ("sekunda", "f"), "szt.": ("sztuka", "f"), "red.": ("redaktor", "m1"), "zł": ("złoty", "m3")}
ABBR_ADJ = {"św.": "święty"}          # świętego Jana, świętej Anny
SCALES = {"tys.": 1000, "mln": 10**6, "mld": 10**9, "bln": 10**12}

# ------------------------------------------------------------------ English / brand lemmas
# lemma | respelling | inflection class: 0 = indeclinable, a / u = m3 with GEN -a / -u, ' = written with an apostrophe
_EN = """
YouTube|jutjub|a' ; Facebook|fejsbuk|a ; Instagram|instagram|a ; LinkedIn|linkedin|a ; Twitter|tłiter|a ; WhatsApp|łotsap|a ;
Telegram|telegram|a ; TikTok|tiktok|a ; iPhone|ajfon|a' ; Bluetooth|blutuf|0 ; Wi-Fi|łaj faj|0 ; deadline|dedlajn|u' ;
feedback|fidbek|u ; update|apdejt|u' ; online|onlajn|0 ; offline|oflajn|0 ; streaming|striming|u ; podcast|podkast|u ;
software|softłer|u' ; hardware|hardłer|u' ; startup|startap|u ; smartwatch|smartłocz|a ; newsletter|niusleter|a ;
dashboard|daszbord|u ; Home Assistant|hołm asistent|0 ; Google|gugl|a' ; Microsoft|majkrosoft|u ; Windows|łindołs|a ;
Android|android|x ; Apple|epl|a' ; Amazon|amazon|x ; Netflix|netfliks|a ; Spotify|spotifaj|0 ; Uber|uber|x ; Tesla|tesla|x ;
Messenger|mesendżer|a ; Gmail|dżimejl|a ; Chrome|chrom|a' ; Zoom|zum|a ; Skype|skajp|a' ; PayPal|pejpal|a ; Xbox|iksboks|a ;
PlayStation|plejstejszyn|0 ; laptop|laptop|x ; smartfon|smartfon|x ; e-mail|imejl|a ; mail|mejl|a ; smart home|smart hołm|0 ;
browser|brałzer|a ; backup|bekap|u ; cloud|klałd|u ; router|ruter|a ; chatbot|czatbot|a ; hashtag|hasztag|a ; link|link|x ;
marketing|marketing|x ; meeting|miting|u ; call|kol|a ; brief|brif|u ; workshop|łorkszop|u ; lunch|lancz|u ; weekend|łikend|u ;
developer|deweloper|p ; designer|dizajner|p ; design|dizajn|u ; freelancer|frilanser|p ; manager|menedżer|p ; team|tim|u ;
leader|lider|p ; team leader|tim lider|p ; tester|tester|x ; research|risercz|u ; ranking|ranking|x ; trend|trend|x ;
coaching|kołczing|u ; mentoring|mentoring|x ; leasing|lizing|u ; cashback|keszbek|u ; outsourcing|ałtsorsing|u ;
crowdfunding|kraudfanding|u ; know-how|noł hał|0 ; e-commerce|i komers|0 ; e-book|ibuk|a ; audiobook|audiobuk|a ;
gaming|gejming|u ; gamer|gejmer|p ; stream|strim|u ; streamer|strimer|p ; influencer|influenser|p ;
content|kontent|u ; storytelling|storyteling|u ; fake news|fejk nius|a ; live|lajf|a' ; stories|storis|0 ; reels|rils|0 ;
post|post|x ; like|lajk|a' ; login|login|x ; malware|malłer|u' ; ransomware|ransomłer|u' ; phishing|fiszing|u ; spam|spam|x ;
firewall|fajerłol|a ; firmware|firmłer|u' ; widget|łidżet|u ; pixel|piksel|a ; touchpad|taczped|u ; joystick|dżojstik|a ;
powerbank|pałerbank|u ; smart TV|smart ti wi|0 ; airfryer|erfrajer|a ; blender|blender|x ; mixer|mikser|a ; toaster|toster|x ;
airbag|erbag|a ; tuning|tjuning|u ; hatchback|heczbek|a ; pickup|pikap|a ; jeep|dżip|a ; Ford|ford|x ; Volkswagen|folkswagen|a ;
Volvo|wolwo|0 ; Peugeot|peżo|0 ; Renault|reno|0 ; Hyundai|hjundaj|0 ; Nike|najk|0 ; Puma|puma|x ; Adidas|adidas|x ;
McDonald's|makdonalds|0 ; Starbucks|starbaks|a ; Booking|buking|u ; Airbnb|er bi en bi|0 ; eBay|ibej|0 ; Black Friday|blek frajdej|0 ;
Netto|netto|x ; jackpot|dżekpot|a ; keyboard|kibord|u ; crossfit|krosfit|u ; fitness|fitnes|u ; jogging|dżoging|u ;
stretching|streczing|u ; personal trainer|personal trener|p ; shopping|szoping|u ; outlet|autlet|u ; second-hand|sekend hend|u ;
casting|kasting|u ; show|szoł|0 ; thriller|triler|a ; bestseller|bestseler|a ; remake|rimejk|u' ; soundtrack|sałndtrek|u ;
deep learning|dip lerning|u ; machine learning|maszin lerning|u ; open source|ołpen sors|0 ; big data|big data|x ;
Python|pajton|a ; Java|dżawa|x ; JavaScript|dżawaskrypt|u ; Linux|linuks|a ; Ubuntu|ubuntu|x ; GitHub|githab|a ; Docker|doker|a ;
Excel|eksel|a ; PowerPoint|pałerpoint|a ; Word|łord|a ; Outlook|autluk|a ; Photoshop|fotoszop|a ; Slack|slak|a ; Discord|diskord|a ;
ChatGPT|czat dżi pi ti|0 ; Alexa|aleksa|x ; Siri|siri|x ; Raspberry Pi|raspberi paj|0 ; Zigbee|zigbi|0 ; Matter|mater|0 ;
Thread|tred|0 ; Philips Hue|filips hju|0 ; Sonos|sonos|x ; Garmin|garmin|x ; Fitbit|fitbit|x ; Kindle|kindl|a' ; Pixel|piksel|a ;
Galaxy|galaksi|0 ; Huawei|hłałej|0 ; Xiaomi|sjaomi|0 ; Intel|intel|x ; Snapchat|snapczat|a ; Pinterest|pinterest|a ; Reddit|redit|a ;
Tinder|tinder|x ; Twitch|tłicz|a ; Steam|stim|a ; Revolut|rewolut|a ; benchmark|benczmark|u ; screenshot|skrinszot|a ;
tablet|tablet|x ; notebook|notbuk|a ; desktop|desktop|x ; onboarding|onbording|u ; networking|netłorking|u ; briefing|brifing|u ;
sprint|sprint|x ; roadmap|roudmap|x ; release|rilis|u' ; bug|bag|a ; debugging|debaging|u ; layout|lejaut|u ; template|templejt|u' ;
banner|baner|a ; copywriter|kopirajter|p ; copywriting|kopirajting|u ; webinar|łebinar|u ; e-learning|i lerning|u ;
hosting|hosting|x ; upgrade|apgrejd|u' ; download|dałnlołd|u ; upload|aplołd|u ; showroom|szołrum|u ; roaming|roming|u ;
hotspot|hotspot|x ; pendrive|pendrajw|a' ; trailer|trejler|a ; playlista|plejlista|f ; gadget|gadżet|u ; voucher|wałczer|a ;
hot dog|hot dog|x ; cheeseburger|czizburger|a ; smoothie|smufi|0 ; brownie|brałni|0 ; brunch|brancz|u ; catering|katering|x ;
""".replace("\n", " ")
HELD_VAL = {"tuning", "stretching", "Gmail", "crowdfunding", "joystick", "Volkswagen", "Black Friday", "soundtrack", "Outlook", "Discord",
            "screenshot", "layout", "pendrive", "cheeseburger", "Pinterest"}
HELD_TEST = {"Messenger", "Xbox", "outsourcing", "firewall", "Hyundai", "Starbucks", "jogging", "thriller", "Photoshop", "Slack",
             "Kindle", "copywriter", "webinar", "voucher", "smoothie"}


_SOFT = [("st", "ście"), ("t", "cie"), ("d", "dzie"), ("r", "rze"), ("n", "nie"), ("p", "pie"), ("b", "bie"), ("m", "mie"),
         ("s", "sie"), ("f", "fie"), ("w", "wie"), ("v", "vie"), ("x", "ksie")]


def soft_loc(w: str) -> str | None:
    """podkast -> podkaście, tłiter -> tłiterze; None when the stem takes -u."""
    for a, b in _SOFT:
        if w.endswith(a):
            return w[: -len(a)] + b
    return None


KS_STEM = ("Netflix", "Linux", "Xbox")   # written Netfliksa; Netflixa is accepted too


class En:
    """An English / brand lemma with its Polish case forms: written surface and respelled reading."""

    def __init__(self, lemma: str, say: str, cls: str):
        self.lemma, self.say, self.cls = lemma, say, cls
        self.split = "val" if lemma in HELD_VAL else "test" if lemma in HELD_TEST else "train"

    def forms(self) -> dict[tuple[str, str], tuple[str, str]]:
        base = {("NOM", "SG"): (self.lemma, self.say)}
        if self.cls == "0":
            return {(c, "SG"): base[("NOM", "SG")] for c in N.CASES}
        if self.cls == "f":                           # playlista
            w, y = self.lemma[:-1], self.say[:-1]
            e = {("NOM", "SG"): "a", ("GEN", "SG"): "y", ("ACC", "SG"): "ę", ("INS", "SG"): "ą", ("NOM", "PL"): "y", ("ACC", "PL"): "y",
                 ("GEN", "PL"): "", ("DAT", "PL"): "om", ("INS", "PL"): "ami", ("LOC", "PL"): "ach"}
            out = {k: (w + x, y + x) for k, x in e.items()}
            out[("LOC", "SG")] = out[("DAT", "SG")] = (soft_loc(w), soft_loc(y))
            return out
        ap = "'" if "'" in self.cls else ""
        gen = "a" if self.cls == "p" else self.cls[0]
        velar = self.say[-1] in "kg"
        soft = self.say.endswith(("cz", "sz", "dż", "l"))
        # written stem: k/g + i before -em / -y; with an apostrophe the letter after it is the bare ending
        end = {("GEN", "SG"): gen, ("DAT", "SG"): "owi", ("INS", "SG"): "iem" if velar else "em",
               ("NOM", "PL"): "i" if velar else "e" if soft else "y", ("GEN", "PL"): "ów", ("DAT", "PL"): "om",
               ("INS", "PL"): "ami", ("LOC", "PL"): "ach"}
        stem = self.lemma[:-1] + "ks" if self.lemma in KS_STEM else self.lemma
        ls = None if velar or soft else soft_loc(self.say)
        lw = soft_loc(self.lemma.rstrip("e") if ap else self.lemma) if ls else None
        if ls and lw:                      # na YouTubie, w podcaście, na Twitterze
            loc = (lw, ls)
        else:
            end[("LOC", "SG")] = "u"
            loc = None
        out = dict(base)
        for k, e in end.items():
            w = "em" if ap and e == "iem" else e
            out[k] = (stem + ap + w, self.say + e)
        if loc:
            out[("LOC", "SG")] = loc
        out[("ACC", "SG")] = base[("NOM", "SG")]
        out[("ACC", "PL")] = out[("NOM", "PL")]
        if self.cls == "p":                           # men: developerzy, managerowie; ACC = GEN
            x = "owie" if self.lemma == "manager" else "zy"
            out[("NOM", "PL")] = (self.lemma + x, self.say + x)
            for nb in ("SG", "PL"):
                out[("ACC", nb)] = out[("GEN", nb)]
        if self.lemma in ("remake", "like"):         # the apostrophe disappears before an i-ending
            w, y = self.lemma[:-1], self.say
            out[("INS", "SG")] = (w + "iem", y + "iem")
            out[("NOM", "PL")] = out[("ACC", "PL")] = (w + "i", y + "i")
        return out


EN: dict[str, En] = {}
for _e in _EN.split(";"):
    if _e.strip():
        _l, _s, _c = (x.strip() for x in _e.split("|"))
        if _c != "x":                      # x = already a Polish-spelled word: never respelled
            EN[_l] = En(_l, _s, _c)
assert HELD_VAL <= set(EN) and HELD_TEST <= set(EN) and not HELD_VAL & HELD_TEST


def en_surfaces() -> dict[str, tuple[str, str]]:
    """written surface -> (reading, lemma). Lowercase lemmas also match capitalized; brands match only as written."""
    out = {}
    for e in EN.values():
        for w, s in e.forms().values():
            out.setdefault(w, (s, e.lemma))
            if e.lemma[0].islower():
                out.setdefault(w[0].upper() + w[1:], (s, e.lemma))
    return out


EN_SURFACES = en_surfaces()
for _l in KS_STEM:
    for _w in ("a", "em", "ie", "owi"):
        EN_SURFACES.setdefault(_l + _w, (EN[_l].say + _w, _l))


def held_words() -> dict[str, list[str]]:
    """Every written form of the held-out lemmas (single Latin tokens, lowercased), as evaluation.is_heldout_row matches."""
    out = {"held_val": set(), "held_test": set()}
    for e in EN.values():
        if e.split == "train":
            continue
        for w in [w for w, _ in e.forms().values()] + [e.lemma + x for x in ("a", "em", "ie", "owi") if e.lemma in KS_STEM]:
            for t in re.findall(r"[A-Za-z]+", w):
                if len(t) > 3 or t.lower() == "xbox":
                    out["held_" + e.split].add(t.lower())
    return {k: sorted(v - {"black"}) for k, v in out.items()}


if __name__ == "__main__":
    for k in UNITS:
        u = Unit(k)
        print(k, u.say("NOM", "SG"), u.say("GEN", "SG"), u.say("GEN", "PL"), sep=" | ")
    print(len(EN), "EN lemmas", len(HELD_VAL | HELD_TEST), "held")
