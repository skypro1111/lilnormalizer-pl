#!/usr/bin/env python3
"""Generate 240-row category-tagged Polish benchmark (`normalizer_pl/benchmark_pl_v1.jsonl`,
16 categories × 15 rows) via 16 parallel headless Opus 5.6 low workers."""
from __future__ import annotations

import concurrent.futures
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "normalizer_pl" / "scripts"))
import pl_numerals as N  # noqa: E402
import pllib as B  # noqa: E402
import v1_verify as V  # noqa: E402

OUT_PATH = ROOT / "normalizer_pl" / "benchmark_pl_v1.jsonl"
GUIDE = (ROOT / "normalizer_pl" / "LABELING_GUIDE_PL.md").read_text(encoding="utf-8")

CLAUDE_BIN = "/Users/skravchenko/.local/bin/claude"
STRIP_ENV = {
    "ANTHROPIC_BASE_URL", "ANTHROPIC_AUTH_TOKEN", "API_TIMEOUT_MS",
    "ANTHROPIC_DEFAULT_OPUS_MODEL", "ANTHROPIC_DEFAULT_SONNET_MODEL",
    "ANTHROPIC_DEFAULT_HAIKU_MODEL", "CLAUDECODE", "CLAUDE_CODE_ENTRYPOINT",
}

DIG_PL = [N.cardinal(i, "NOM", "m3") for i in range(10)]

CATEGORIES = [
    ("gen_acc_verbs", "Prepositionless GEN verbs (`sięgnął`, `brakuje`, `wymaga`, `potrzebuje`, `spodziewa się`) + negated transitive verbs vs affirmative ACC (`przekroczył`, `osiągnął`, `wynosi`, `kosztuje`), including bare numbers and units (`1284 ppm`, `84 zł`)."),
    ("virile_collective", "CRITICAL: write DIGITS (`2`, `3`, `4`, `5`, `21`, `23`) in `original`, NEVER spelled-out words! Masculine-personal (`2 policjanci`/`2 policjantów`, `3 lekarzy`, `4 strażaków`, `21 żołnierzy`) AND collective numerals (`2 dzieci`, `4 dzieci`, `5 dzieci`, plurale tantum `2 drzwi`, `3 okulary`, `4 nożyczki`, `3 skrzypce`, `2 spodnie`, `6 rodzeństwa`) across oblique cases."),
    ("compound_ordinals_dates", "Dotted ordinals (`1531. dzień`, `100.`, `200.`, `1000.`, `147. próbkę`), years (`1900`, `1998`, `2000`, `2007`, `2024`), full numeric dates (`01.02.2024 r.`), Roman rulers/wars/centuries (`Jan Paweł II`, `Kazimierz III`, `XXI w.`, `II wojną`)."),
    ("clock_bare_hours", "Clock times `HH:MM` after `o/do/od/przed/po/między` (including `01–09` and `x2` like `9:42`), bare clock hours (`do 20`, `o 18`, `przed 9`), and durations next to clock hours (`za 30 min na 3 godziny do 20`)."),
    ("units_sensors_decimals", "Decimals with `,0`/`.0` (`3,0 kg`, `11,0 m/s`), negative/positive `°C`, `hPa`, `kWh`, `kWp` (`kilowata szczytowego`), `µSv/h`, `µg/m³`, `m³`, `m/s²` (`metra na sekundę kwadrat`), `CO₂`, `NO₂`, `PM2.5`, `PM10`, `ppm`."),
    ("money_rates_pct", "Money (`zł`, `gr`, `EUR`, `USD`, `CHF`, `tys./mln/mld zł`), compound currency-per-unit rates (`14 500 zł/m²`, `35 zł/h`, `6,49 zł/l`, `49 zł/mies.`, `85 zł/os.`), signed/decimal percents (`+3,5%`, `-2,4%`, `12,5%`)."),
    ("addresses_postal", "Polish addresses with `ul.`/`al.`/`os.`/`pl.`/`św.` in motion vs location (`na ul.` LOC vs `na ul.` ACC), slash apartment numbers (`14/8` -> `przez`), lettered buildings (`12A`, `4B/12`), and Polish postal codes (`00-950`, `31-154` strictly digit-by-digit!)."),
    ("biz_legal_abbr", "Polish business & legal abbreviations: `sp. z o.o.`, `S.A.`, `Dz. U.`, `k.p.k.`, `k.c.`, `k.k.`, `Art. 148 § 1`, `ust. 2 pkt 3`, inflected `tzw.` (`tak zwany/zwana/zwane/zwanego/zwanej/zwanych`), `m.in.`, `wg`, `ws.`, `bm.`, `k. Krakowa`, `g. 18:00`, `na s. 45` (LOC ordinal!)."),
    ("roads_trains_plates", "Polish highways/roads (`A1`, `A4`, `S7`, `DK7`, `DW801`), trains (`IC 1310`, `EIP 3500`, `TLK 38104`), Polish license plates (`WA 12345`, `KR 8A412`), and GPS coordinates (`52°13'N 21°00'E`)."),
    ("compound_num_adj", "Polish numeral-hyphen compound adjectives: `3-letni` (`trzyletni`), `5-gwiazdkowy` (`pięciogwiazdkowy`), `2-pokojowe` (`dwupokojowe`), `10-minutowy` (`dziesięciominutowy`), `24-godzinny` (`dwudziestoczterogodzinny`), `30-procentowy` (`trzydziestoprocentowy`), `2-litrowy` (`dwulitrowy`), `100-lecie` (`stulecie`), `18-letnia` (`osiemnastoletnia`) in various cases!"),
    ("weekday_schedule_ranges", "Polish weekday/month ranges (`pon.–pt. 8:00–16:00`, `pn.–sob.`, `sob. 9:00–13:00`), signed temperature ranges (`od -5 do +3 °C`), numeric ranges (`20–25 dni`), and room/office abbreviations (`pok. 205`, `gab. 14`)."),
    ("bp_idiom_frac_score", "Blood pressure (`120/80 mmHg` -> `na`), idiomatic slashes/products (`24/7`, `50/50`, `4×4`), Unicode fractions (`½`, `¼`, `¾`, `⅓`), `1,5 l`/`1,5 godz.` (`półtora`/`półtorej`), sports rounds (`1/4 finału`, `1/8 finału`), scores & scales (`3:1`, `1:72`)."),
    ("acronyms_english_tech", "Polish acronyms with case endings (`NFZ-em`, `ZUS-u`, `PIT-ów`), tech (`5G`, `4K`, `USB-C`, `v2.1.0`), inflected English loanwords (`na YouTubie`, `w podcaście`, `Smart Home`), IPv4 (`192.168.1.1`), full URL (`https://example.pl/oferta`), email."),
    ("math_bare_dec_letter", "Math equations (`12 + 8 = 20`, `√16 = 4`, `5² = 25`, `≥ 10`, `±3`, `~50`, `18+`, `1920×1080`, `2×3 m`), bare decimals (`średnia 4,85`, `pH 7,2`, `ocena 5,0`), single letters/blood/sizes (`witamina D`, `grupa krwi A+`, `rozmiar XL`)."),
    ("social_emoji_slash_hygiene", "Glued emojis (`🛵Seria`, `🌡️21,5 °C`, `🔋15%`), 1-char `/` between plain Polish words (`Warszawa/Kraków`, `dzień/noc`), `#PogodaWarszawa`, `@jan_kowalski`, elongations (`Dzięęęki`), parentheses & quotes outside spans, sentence-boundary period before number (`. 1531`)."),
    ("clean_hard_negatives", "15 clean Polish sentences that need ZERO normalization (`spans: []`) containing tricky traps: valid double letters (`Anna`, `lekki`, `hobby`, `pizza`, `ssak`, `mokka`), hyphens (`biało-czerwony`), quotes `„”`, parentheses `()`, 1-letter Polish prepositions (`w`, `z`, `i`, `a`, `o`, `u`), and NO digits/abbreviations/symbols/English words."),
]


def _find_wb(orig: str, raw: str, pos: int) -> int:
    s = pos
    while True:
        idx = orig.find(raw, s)
        if idx < 0:
            return -1
        end = idx + len(raw)
        ok_l = not (raw[0].isalpha() and idx > 0 and orig[idx - 1].isalpha())
        ok_r = not (raw[-1].isalpha() and end < len(orig) and orig[end].isalpha())
        if ok_l and ok_r:
            return idx
        s = idx + 1


def gen_cat(cat: str, brief: str) -> tuple[str, list[dict], dict]:
    env = {k: v for k, v in os.environ.items() if k not in STRIP_ENV}
    prompt = f"""Generate 18 fresh, realistic, high-difficulty Polish benchmark sentences for TTS normalization in category `{cat}`:
{brief}

FOLLOW THE POLISH LABELING GUIDE STRICTLY:
{GUIDE[:4500]}

CRITICAL RULES:
- For `clean_hard_negatives`, `spans` MUST be `[]` and original MUST have ZERO digits, abbreviations, symbols, emojis, or English words.
- Postal codes `XX-XXX` MUST be strictly digit-by-digit (`00-950` -> `zero zero dziewięć pięć zero`, `DIGITS | DIGIT_BY_DIGIT`, all morph NA).
- Never swallow brackets `()`, quotes `„”""`, or sentence-final periods into spans.
- Capitalize sentence-initial span norm when raw started uppercase at char 0.
- `kWp` -> `kilowata szczytowego` (not `kilowatopika`).
- Valid `semiotic_class`: CARDINAL, ORDINAL, ROMAN, DATE, TIME, MEASURE, MONEY, PERCENT, DECIMAL, FRACTION, RANGE, SCORE, TELEPHONE, CODE, DIGITS, ABBR, LETTER, URL, EMAIL, HASHTAG, MENTION, EMOJI, SYMBOL, MATH, ELONGATION, LATIN.
- Valid `reading_mode`: DEFAULT, CARDINAL, ORDINAL, DIGIT_BY_DIGIT, LETTER_BY_LETTER, AS_WORD, TIME_24H, TIME_12H_COLLOQ, SCORE_RATIO, SYMBOL_VERBAL, DROP_DELETE, TRANSLIT_EN.
- Valid `case`: NOM, GEN, DAT, ACC, INS, LOC, VOC, NA. `gender`: MASC, FEM, NEUT, NA. `number`: SG, PL, NA. `animacy`: ANIM, INAN, NA.
- Output ONLY a JSONL stream (18 lines), each line:
{{"original": "...", "spans": [{{"raw": "...", "norm": "...", "semiotic_class": "...", "reading_mode": "...", "case": "...", "gender": "...", "number": "...", "animacy": "..."}}]}}
"""
    cmd = [
        CLAUDE_BIN, "-p", "--model", "claude-opus-4-6", "--effort", "low",
        "--tools", "", "--strict-mcp-config", "--setting-sources", "",
        "--no-session-persistence", "--disable-slash-commands",
    ]
    proc = subprocess.run(cmd, input=prompt, text=True, capture_output=True, cwd="/tmp", env=env, timeout=300)
    kept, rej = [], {}
    for line in proc.stdout.splitlines():
        line = line.strip()
        if not line.startswith("{"):
            continue
        try:
            obj = json.loads(line)
        except Exception:
            continue
        orig = obj.get("original", "").strip()
        if not orig:
            continue
        spans, pos, ok = [], 0, True
        for s in obj.get("spans", []):
            raw = s.get("raw", "")
            if not raw:
                ok = False
                break
            idx = _find_wb(orig, raw, pos)
            if idx < 0:
                ok = False
                rej["not_found"] = rej.get("not_found", 0) + 1
                break
            cls = s.get("semiotic_class", "CARDINAL")
            mode = s.get("reading_mode", "DEFAULT")
            cc, gg, nn, aa = s.get("case", "NA"), s.get("gender", "NA"), s.get("number", "NA"), s.get("animacy", "NA")
            norm = s.get("norm", "")
            if re.fullmatch(r"\d{2}-\d{3}", raw):
                norm = " ".join(DIG_PL[int(c)] for c in raw if c.isdigit())
                cls, mode = "DIGITS", "DIGIT_BY_DIGIT"
                cc = gg = nn = aa = "NA"
            if idx + len(raw) == len(orig) and raw.endswith(".") and len(raw) > 1:
                raw = raw[:-1]
            if cls in ("CODE", "DIGITS", "TELEPHONE", "EMAIL", "URL", "SYMBOL", "EMOJI", "HASHTAG", "MENTION") or cc == "NA":
                cc = gg = nn = aa = "NA"
            elif gg == "NA":
                aa = "NA"
            elif gg != "NA" and aa == "NA":
                aa = "INAN"
            if cls == "MONEY" and re.search(r"zł/[a-ząćęłńóśźż]{2,}", raw, re.I):
                cls = "MEASURE"
            if idx == 0 and raw[:1].isupper() and norm[:1].islower():
                norm = norm[0].upper() + norm[1:]
            spans.append({
                "start": idx, "end": idx + len(raw), "raw": raw, "norm": norm,
                "semiotic_class": cls, "reading_mode": mode,
                "case": cc, "gender": gg, "number": nn, "animacy": aa, "morph_alts": {},
            })
            pos = idx + len(raw)
        if not ok:
            continue
        rec = {
            "id": "tmp", "split": "benchmark_pl_v1", "source": f"bench_pl_{cat}",
            "original": orig, "verbalized": B.splice(orig, spans), "spans": spans,
        }
        if cat == "clean_hard_negatives" and spans:
            rej["clean_has_spans"] = rej.get("clean_has_spans", 0) + 1
            continue
        p = B.row_problem(rec)
        if p:
            rej[p[:40]] = rej.get(p[:40], 0) + 1
            continue
        errs = V.check(rec)
        if errs:
            rej[errs[0][:40]] = rej.get(errs[0][:40], 0) + 1
            continue
        rec["category"] = cat
        kept.append(rec)
        if len(kept) >= 15:
            break
    return cat, kept, rej


def main():
    t0 = time.time()
    all_rows = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=16) as ex:
        futs = [ex.submit(gen_cat, c, b) for c, b in CATEGORIES]
        for f in concurrent.futures.as_completed(futs):
            cat, rows, rej = f.result()
            print(f"  [PL {cat:28s}] kept={len(rows):2d}/15 rej={rej}", flush=True)
            all_rows.extend(rows)
    all_rows.sort(key=lambda r: (r["category"], r["original"]))
    for i, r in enumerate(all_rows, 1):
        r["id"] = f"pl_bench_{i:04d}"
    OUT_PATH.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in all_rows) + "\n", encoding="utf-8")
    print(f"Wrote {len(all_rows)} Polish benchmark rows -> {OUT_PATH} in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
