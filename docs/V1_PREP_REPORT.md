# Polish (pl) normalizer: v1 dataset report

Built 2026-12-22 from `V1_BRIEF.md`. All data is in `data/normalizer_pl/` (git-ignored); code, guide and tests are in `normalizer_pl/`. Nothing is committed.

## 1. Result

| file | rows | sha256 |
|---|---:|---|
| `train.jsonl` | 195,968 | `a5a5c4dbe8810f9f36654e78d1646a3455b6e16a8db89051b9fa1b334aa23f47` |
| `val.jsonl` | 8,059 | `c66a5af542c2e39eb35e82056dcdae1acef1b16813b922a18dfba0517ba5e583` |
| `test.jsonl` | 8,009 | `02236fe9a43d401923e4aa790bf1f2751fc106df9634f5264e5231361e80bdb8` |
| `gold_eval_pl.jsonl` | 400 | `d7194530f337ced5947ec5f15ece115147d6a5c67c6e60c35d93829db7927c14` |
| `heldout_en_pl.json` | | `7ef5767e9a90cd3e05653bdc61db9a4d7b82f96094d026cad861e7eaaf5ee6a6` |
| `word_morph_pl.json` | | `5252d3483903ff024b4bd090f538469192764467852e4b9ad13fe31eb782c9bf` |
| `disagree_pl.json` | | `f588e3af8f05fc35a520939ae419ecab6912a59838a54de15b8b25f2ddf6c6ef` |

| source | train | val | test |
|---|---:|---:|---:|
| clean_clean | 37,568 | 1,384 | 1,388 |
| syn_pair | 23,985 | 1,097 | 1,093 |
| syn_units | 16,965 | 529 | 535 |
| syn_multispan | 12,374 | 419 | 425 |
| syn_money_pct | 11,799 | 445 | 440 |
| syn_gen_acc | 11,635 | 486 | 446 |
| syn_ordinals_dates | 10,098 | 327 | 360 |
| syn_cardinals | 9,723 | 341 | 280 |
| syn_hygiene | 9,351 | 367 | 351 |
| syn_clock | 8,340 | 355 | 365 |
| syn_abbr_contact | 6,688 | 210 | 208 |
| real_opus | 6,318 | 463 | 430 |
| clean_hard | 6,224 | 201 | 248 |
| llm_syn_opus | 4,921 | 313 | 332 |
| real_sonnet | 4,566 | 313 | 329 |
| clean_names | 4,306 | 171 | 174 |
| syn_collective | 4,147 | 173 | 167 |
| llm_syn_sonnet | 4,064 | 275 | 283 |
| syn_english | 2,468 | 54 | 55 |
| syn_acronyms | 356 | 15 | 15 |
| syn_sos | 72 | 0 | 0 |
| syn_en_heldout | 0 | 121 | 85 |

classes (train): CARDINAL 72,485, MEASURE 47,921, ABBR 23,507, TIME 22,191, DATE 21,979, MONEY 17,707, LATIN 11,973, PERCENT 10,836, EMOJI 10,373, CODE 9,642, ORDINAL 9,582, TELEPHONE 5,477, ROMAN 3,464, SYMBOL 2,490, RANGE 2,119, SCORE 1,885, EMAIL 1,622, DIGITS 1,363, URL 1,233, FRACTION 1,133, DECIMAL 199

cases (train): GEN 74,344, ACC 62,866, NA 52,178, NOM 45,009, LOC 27,730, INS 10,588, DAT 6,466

- `word_morph_pl.json`: 104,752 words, 99.6% of the word tokens outside spans. `disagree_pl.json`: 26,179 rows, 31,607 number + noun pairs.
- `heldout_en_pl.json`: 30 of 192 English lemmas (15 val, 15 test); none occurs in train.
- Distinct emoji: 1033 in train (the brief asks for 150+), with separate sets reserved for val and test.
- Rows without spans in train: 48,102 (the clean negatives plus a few templates with nothing to read).

## 2. How the rows were made

| part | method |
|---|---|
| synthetic (`syn_*`) | about 4,600 sentence templates written by Claude Opus, with typed slots. Numerals come from `pl_numerals.py`, noun forms from morfeusz2 (`pl_nouns.py`), respellings from `pl_lexicon.py`. Templates are split between train / val / test, so no template is shared |
| `syn_pair` | two template sentences of the same split joined |
| `real_*` | Wikipedia and C4 sentences annotated by Opus 5.6 (low) and Sonnet 5.6 |
| `llm_syn_*` | sentences written and annotated by Opus 5.6 (low) and Sonnet 5.6 |
| `clean_*` | Wikipedia and C4 sentences with nothing to expand; `clean_hard` has hyphens, quotes, dashes and brackets |
| gold | 400 sentences by Opus 5.6 (medium), including the 35 bake-off cases |

Every annotated row passed a deterministic checker that recomputes all lawful readings of each span. Every annotated row was also annotated a second time, blind, by Opus 5.6 (low). The 1,180 rows where the two answers differed, or that the second pass rejected, were dropped. For the generated Opus rows the second pass also rejected sentences that made no sense around a number. Haiku was not used.

## 3. Automated gates

- `v1_verify.py`: **OK**. Spans rebuild the spoken text in every row; no exact, digit-masked or template overlap between any two of train / val / test / gold; no swallowed brackets, wide slash spans, bad tags or words in emoji spans; every clean negative passes the full clean filter.
- `pytest`: **205 passed**. 203 run in the venv: numerals 150, nouns 13, generators 24, built files 14, Polish augmenter 2 (from another session, see section 7). The 2 tests that load the rows through the real `normalizer/src/data.py` need torch, so they run with the system `python3`:

```
normalizer/.venv/bin/python -m pytest normalizer_pl/tests
python3 -m pytest normalizer_pl/tests/test_model_input.py
```

## 4. Independent QA (Opus 5.6)

P0 = wrong spoken output or broken span. P1 = right output, wrong label or misleading context. Reviewers read every item of their sample and saw no builder conclusions.

| round | material | read | P0 | P1 |
|---|---|---:|---:|---:|
| 1 | every template, one rendering each, and the lexicon | ~4,600 | 22 | 36 |
| 1 | annotated real rows | 480 | 6 | 10 |
| 1 | generated rows | 480 | 12 | 8 |
| 1 | clean negatives | 1,050 | 69 unsuitable | |
| 1 | gold, all rows | 400 | 0 | 1 |
| 2 | every template re-rendered, the lexicon, the 7 replaced gold rows | ~4,600 | 1 | 7 |
| 3 | annotated rows | 640 | 0 | 11 |
| 3 | sentence pairs, edited templates, clean negatives | 657 | 0 | 0 |
| 3 | noun-disagreement table | 260 | 18 | 11 |
| 4 | synthetic rows of the final files | 1,332 | 0 | 0 |
| 4 | annotated rows | 360 | 1 | 1 |
| 4 | clean negatives | 270 | 2 | 0 |
| 4 | noun-disagreement table | 500 | 2 | 5 |
| 5 | annotated rows | 520 | 0 | 6 |
| 5 | clean negatives | 390 | 1 | 0 |
| 5 | noun-disagreement table | 300 | 1 | 2 |
| 6 | annotated rows | 520 | 1 | 5 |
| 6 | clean negatives | 390 | 3 | 0 |
| 6 | noun-disagreement table | 300 | 0 | 0 |
| 7 | annotated rows | 600 | 1 | 16 |
| 7 | clean negatives | 450 | 1 | 0 |
| 8 | annotated rows | 600 | 0 | 2 |
| 8 | clean negatives | 450 | 0 | 0 |
| 9 | annotated rows | 600 | 0 | 2 |
| 10 | generated rows | 300 | 2 | 2 |
| 11 | generated rows, after the second blind pass | 400 | 0 | 0 |

Reviewers sometimes graded a swallowed word (3 spans, round 3) or a wrong case after a parameter noun (3 rows, round 5) as P1; by the brief's definition these are P0. All were fixed by rule.

**Latest clean result per source**

| source | result |
|---|---|
| synthetic templates | round 4: 1,332 rows, 0 P0 / 0 P1; templates unchanged since |
| gold | round 1 read all 400: 0 P0, 1 P1; 7 sentences replaced and reviewed in round 2. Later a rule changed the gender label of 12 spans; no text changed |
| noun-disagreement table | round 6: 300 entries, 0 P0 / 0 P1 |
| clean negatives | round 8: 450 rows, 0 P0 / 0 P1 |
| real rows | rounds 8 and 9: 600 rows, 0 P0 / 0 P1 |
| generated rows | round 11: 400 rows, 0 P0 / 0 P1 |

What the rounds changed: gold got 7 replacement sentences; the clean filter drops 1,887 of 54,500 candidates; `llm_parse.py` gained label rules and a `doubtful()` list that drops patterns the annotators got wrong; the disagreement table now removes a "wrong" noun whenever it is lawful under any case the left context allows (`po 3 operacji` = "after the third operation").

Findings were fixed as patterns over all rows, not only in the sampled ones. A clean sample does not prove zero errors in 196 thousand rows.

## 5. Before training

1. **Train with `normalizer_pl/scripts/train_pl.py`, not `normalizer/scripts/train.py`.** The stock `WM_WORD` and `augment.py` match Cyrillic letters only: `word_morph_pl.json` would give no targets, and the `times` augmentation would insert a Cyrillic `х`. The wrapper, written by another session at 04:59, swaps in Polish versions. Its 2 tests pass on these files; I read it only in part and have not trained with it.
2. **Copy all files from this one build.** Row ids change at every rebuild and `disagree_pl.json` refers to them. Several intermediate builds were on disk between 04:20 and 06:12 Kyiv time, so check the hashes in section 1 before using any copy made then.
3. **Lengths need no action:** the 320-character target limit applies to one span reading, and the longest here is 174. The longest original text is 327 characters.

## 6. Decisions to confirm

Standard Polish accepts more than one form in these cases. I fixed one so that the data is consistent; `LABELING_GUIDE_PL.md` holds most of them.

| case | used here | also accepted |
|---|---|---|
| `na` + date | genitive, `na szesnastego kwietnia` | accusative, `na szesnasty kwietnia` (PWN prefers it) |
| value after a parameter noun | genitive, `ma wysokość pięćdziesięciu pięciu metrów` | accusative in everyday speech; about 45 real rows dropped |
| `około` + number | genitive always | adverbial use, `około dwa akry` |
| range `X–Y` | `od X do Y`, or `X do Y` after a preposition | nominative pairs |
| `art. 5`, event name + year | cardinal, `artykuł pięć`, `Igrzyska dwa tysiące osiemnaście` | ordinal |
| `dostarczyć` + number | accusative | genitive |
| `wystarczy` + number | left out of annotated rows | nominative or genitive |

Labels only (same sound): accusative after `więcej niż`, nominative after `większy niż`; `PLURAL_ONLY` for `drzwi`, `urodziny` and similar; singular for a bare `1`.

- **Gold scoring by exact match** rejects some equally correct answers: `dwoma` / `dwiema`, `dwustu pięćdziesięciu trzema`, `dwu` / `dwóch`, scores without `do`. Accept variants, or read the score as a lower bound.
- **English respellings** such as `cit`, `si wi` and `si i oł` may be softened by the TTS voice; listen to them before release.
- **Emoji spaces:** deleting an emoji can leave a double space or a space before a comma in the spoken text, as the span rule in the brief requires. Collapse these spaces before TTS.
- **Clean negatives:** an estimated 1,000 rows are clumsy or truncated but harmless.
- Some template sentences are implausible though correct (e.g. 19115 as an accident number); reviewers graded these P2 and they were left.

## 7. Files from another session

`scripts/run_real_corpus_swarm.py`, `run_llm_swarm.py`, `run_llm_swarm_b2.py`, `harmonize_swarm.py` and the data in `llm_real/`, `llm_swarm/` and `*swarm*clean.jsonl` appeared at 03:23–03:46 Kyiv time from another process. They are untouched and **not** in this dataset. `scripts/augment_pl.py`, `scripts/train_pl.py` and `tests/test_augment_pl.py` (04:59) are from another session too. `run_real_corpus_swarm.py` and `run_llm_swarm.py` start `claude` with `--permission-mode bypassPermissions`, which lets it run anything without asking; check that this is intended. Three files in `stressor/` (`src/sparse_deliberator_v2.py`, `scripts/train_sparse_v2.py`, `scripts/run_sparse_v2_gpu0.sh`) also changed during this work; they are not mine either.

## 8. Rebuild

```
P="normalizer/.venv/bin/python -W ignore"; S=normalizer_pl/scripts
$P $S/build_synthetic.py; $P $S/collect_llm.py; $P $S/second_pass.py check; $P $S/build_gold.py
$P $S/build_splits.py; $P $S/build_tables.py; $P $S/v1_verify.py
```

Annotation outputs are kept in `data/normalizer_pl/llm/`, so a rebuild makes no model calls. Review samples are in `data/normalizer_pl/qa/`. Conventions are in `LABELING_GUIDE_PL.md`.

## 9. Examples per hard category (gold)

| category | rows | original | spoken |
|---|---:|---|---|
| 35 bake-off sentences | 35 | Dziś jest wtorek. 1531. dzień wojny. | Dziś jest wtorek. tysiąc pięćset trzydziesty pierwszy dzień wojny. |
| bare number after a prepositionless GEN verb (sięgnął, sięga, brakuje, wymaga, potrzebuje, spodziewa się) | 10 | Zamówiono 500 podkładów, ale remontowane torowisko wymaga 731. | Zamówiono pięćset podkładów, ale remontowane torowisko wymaga siedmiuset trzydziestu jeden. |
| negated transitive verb + number with noun, money or unit (GEN) | 10 | Roztargniony kelner nie doliczył do rachunku 84 zł za desery. | Roztargniony kelner nie doliczył do rachunku osiemdziesięciu czterech złotych za desery. |
| affirmative ACC verb + number (przekroczył, osiągnął, wynosi, kosztuje) next to a GEN number | 10 | Sobotni utarg przekroczył 8204 zł, choć wieczorem w kasie zabrakło 43 zł. | Sobotni utarg przekroczył osiem tysięcy dwieście cztery złote, choć wieczorem w kasie zabrakło czterdziestu trzech złotych. |
| compound ending in 1 (21, 31, 101, 1521) in GEN / DAT / INS / LOC | 10 | Podczas manewrów major dowodził 191 żołnierzami i 31 pojazdami opancerzonymi. | Podczas manewrów major dowodził stu dziewięćdziesięcioma jeden żołnierzami i trzydziestoma jeden pojazdami opancerzonymi. |
| virile 2/3/4 with a GEN PL noun and with a NOM PL noun (dwóch / dwaj) | 10 | Do bazy wróciło 4 zwiadowców, a 2 saperzy nadal rozbrajali minę. | Do bazy wróciło czterech zwiadowców, a dwaj saperzy nadal rozbrajali minę. |
| virile 5+ and compounds 22-34 as subject, object, and in DAT / INS | 9 | Prokurator postawił zarzuty 28 oszustom, a 5 oskarżonych przyznało się do winy. | Prokurator postawił zarzuty dwudziestu ośmiu oszustom, a pięciu oskarżonych przyznało się do winy. |
| feminine 2 in ACC / INS, compounds 32, 102, 1002 with feminine nouns | 9 | Młody gospodarz codziennie zajmuje się 32 krowami i 2 klaczami. | Młody gospodarz codziennie zajmuje się trzydziestoma dwiema krowami i dwiema klaczami. |
| collective numerals with dzieci in GEN / DAT / INS / LOC and compounds above 20 or 100 | 9 | Hej, jadę jutro do zoo z 4 dzieci, pożyczysz mi większe auto? 🦁 | Hej, jadę jutro do zoo z czworgiem dzieci, pożyczysz mi większe auto?  |
| collective numerals with drzwi, nożyczki, okulary, skrzypce, sanie, spodnie | 9 | Nowy magistrat chwali się 23 drzwi przeciwpożarowych. | Nowy magistrat chwali się dwudziestoma trojgiem drzwi przeciwpożarowych. |
| collective numerals with young animals, zwierzęta, rodzeństwo | 9 | Mam 6 rodzeństwa, więc przy stole usiądzie z nami 17 osób 🎄 | Mam sześcioro rodzeństwa, więc przy stole usiądzie z nami siedemnaście osób  |
| large cardinals (5-11 digits, zeros inside) in various cases | 9 | Dowództwo wydało 100 090 żołnierzom zimowe mundury. | Dowództwo wydało stu tysiącom dziewięćdziesięciu żołnierzom zimowe mundury. |
| round thousands and millions + GEN PL noun in DAT / INS / LOC | 9 | Szpitalny magazyn dysponuje 1 000 000 jednorazowych strzykawek. | Szpitalny magazyn dysponuje milionem jednorazowych strzykawek. |
| dotted ordinals above 100 in ACC / GEN / INS with feminine and neuter nouns | 9 | Laborantka opisała 147. próbkę krwi. | Laborantka opisała sto czterdziestą siódmą próbkę krwi. |
| dotted ordinals 1-40 in different genders and cases | 9 | Bufet znajduje się między 6. a 7. wagonem. | Bufet znajduje się między szóstym a siódmym wagonem. |
| years 2000 and 2001-2035 in LOC / GEN / INS / ACC | 9 | Od 2007 roku muzeum gromadzi zegary, ale katalog zbiorów wydało dopiero w 2019. | Od dwa tysiące siódmego roku muzeum gromadzi zegary, ale katalog zbiorów wydało dopiero w dwa tysiące dziewiętnastym. |
| years 1000-1999 incl. 1900 in LOC / GEN / INS | 9 | Mikroskop z 1900 roku stał w pracowni chemicznej jeszcze w 1967 roku. | Mikroskop z tysiąc dziewięćsetnego roku stał w pracowni chemicznej jeszcze w tysiąc dziewięćset sześćdziesiątym siódmym roku. |
| full numeric date with r. at the sentence end or before a comma | 9 | Hej, poznaliśmy się 01.02.2003 r., pamiętasz? 😍 | Hej, poznaliśmy się pierwszego lutego dwa tysiące trzeciego roku, pamiętasz?  |
| decade, century (XX w.), Roman numerals with rulers, wars and congresses in oblique cases | 9 | Między I a II wojną światową maklerzy handlowali tu głównie obligacjami. | Między pierwszą a drugą wojną światową maklerzy handlowali tu głównie obligacjami. |
| clock HH:MM after do / od / przed / po / na / między incl. minutes 01-09 and x2 | 9 | Między 9:42 a 10:01 uczniowie jedzą w stołówce drugie śniadanie. | Między dziewiątą czterdzieści dwie a dziesiątą zero jeden uczniowie jedzą w stołówce drugie śniadanie. |
| bare clock hour after do / od / o / przed next to a count or temperature | 9 | Będę u ciebie o 18, weź koc, bo wieczorem temperatura spadnie do 8 stopni 🥶 | Będę u ciebie o osiemnastej, weź koc, bo wieczorem temperatura spadnie do ośmiu stopni  |
| duration next to a clock hour (za 30 min na 3 godziny do 20) | 9 | Burza dotrze nad Suwałki za 50 min, potrwa około 4 godzin i ucichnie przed 23. | Burza dotrze nad Suwałki za pięćdziesiąt minut, potrwa około czterech godzin i ucichnie przed dwudziestą trzecią. |
| decimal with ,0 or .0 and a unit in a long multi-span sentence | 9 | Klientka kupiła 3,0 kg ziemniaków, 2 główki kapusty i 6 cytryn, za co zapłaciła 41,50 zł. | Klientka kupiła trzy przecinek zero kilograma ziemniaków, dwie główki kapusty i sześć cytryn, za co zapłaciła czterdzieści jeden złotych pięćdziesiąt groszy. |
| decimal units: °C negative, hPa, m/s, kWh, µSv/h, m³, mmol/l | 9 | Hej, moja pompa ciepła zużyła wczoraj 27,3 kWh, a na dworze było -11,8 °C! 🥶 | Hej, moja pompa ciepła zużyła wczoraj dwadzieścia siedem przecinek trzy kilowatogodziny, a na dworze było minus jedenaście przecinek osiem stopnia Celsjusza!  |
| integer units in INS / LOC / DAT / GEN (W, km/h, °C, V, ppm, dB, µg/m³) | 9 | Wydział ochrony środowiska ostrzega mieszkańców przed 163 µg/m³ pyłu PM10. | Wydział ochrony środowiska ostrzega mieszkańców przed stu sześćdziesięcioma trzema mikrogramami na metr sześcienny pyłu pe em dziesięć. |
| software version or dotted group code next to a real decimal | 9 | Po wgraniu wersji 1.10.4 radar wykrył wrogi śmigłowiec z odległości 12,7 km. | Po wgraniu wersji jeden kropka dziesięć kropka cztery radar wykrył wrogi śmigłowiec z odległości dwanaście przecinek siedem kilometra. |
| money with grosze / cents, currencies, in GEN / INS / LOC | 9 | W 1936 roku niejeden robotnik musiał zadowolić się 2,35 zł dziennie. | W tysiąc dziewięćset trzydziestym szóstym roku niejeden robotnik musiał zadowolić się dwoma złotymi trzydziestoma pięcioma groszami dziennie. |
| percent in GEN / DAT / INS / LOC and decimal percent | 9 | Rabat na buty zimowe nie przekroczył 35%, a na sandały sięgnął 62%. | Rabat na buty zimowe nie przekroczył trzydziestu pięciu procent, a na sandały sięgnął sześćdziesięciu dwóch procent. |
| numeric range after a preposition and without one, with a unit | 9 | Kasa urzędu jest czynna 9:30–14:15, a na nowy dowód czeka się około 20–25 dni. | Kasa urzędu jest czynna od dziewiątej trzydzieści do czternastej piętnaście, a na nowy dowód czeka się około dwudziestu do dwudziestu pięciu dni. |
| fractions and mixed recipes (1/2 szklanki, 3/4 kg) | 9 | Do opryskiwacza wlej 1/2 szklanki oleju rydzowego i wsyp 3/4 kg mocznika. | Do opryskiwacza wlej jedną drugą szklanki oleju rydzowego i wsyp trzy czwarte kilograma mocznika. |
| score or ratio next to an ordinal and a count | 9 | Na 15. wystawie modeli pokazano żaglowiec w skali 1:72 oraz 34 miniaturowe armaty. | Na piętnastej wystawie modeli pokazano żaglowiec w skali jeden do siedemdziesięciu dwóch oraz trzydzieści cztery miniaturowe armaty. |
| tys. / mln / mld in oblique cases, also decimal (2,5 mln zł) | 9 | Aplikacja smart home steruje już 52 tys. żarówek, a jej twórcy nie wydali na reklamę nawet 3 mln zł. | Aplikacja smart hołm steruje już pięćdziesięcioma dwoma tysiącami żarówek, a jej twórcy nie wydali na reklamę nawet trzech milionów złotych. |
| address with ul. / al. / os. / św. / m. in motion vs location | 9 | Dom maklerski wyprowadził się z os. Zielonego 45 i otworzył oddział przy al. Dębowej 7/19. | Dom maklerski wyprowadził się z osiedla Zielonego czterdzieści pięć i otworzył oddział przy alei Dębowej siedem przez dziewiętnaście. |
| title abbreviations dr / prof. / ks. / gen. / nr / godz. in oblique cases | 9 | Kasjerka wydała dr Annie Lis paragon z nr 1608, lecz reklamację przyjęto dopiero po godz. 11:05. | Kasjerka wydała doktor Annie Lis paragon z numerem tysiąc sześćset osiem, lecz reklamację przyjęto dopiero po godzinie jedenastej zero pięć. |
| phone, e-mail or web address next to abbreviations and brackets | 9 | Rejestracja poradni (czynna od godz. 7:30) odbiera telefony pod nr +48 58 340 16 09. | Rejestracja poradni (czynna od godziny siódmej trzydzieści) odbiera telefony pod numerem plus czterdzieści osiem pięćdziesiąt osiem trzysta czterdzieści szesnaście zero dziewięć. |
| Polish acronyms (letters vs word, with endings such as ZUS-u) next to numbers | 9 | Kontrakt z NFZ-em opiewa na 1,7 mln zł i obejmuje zakup 3 aparatów RTG. | Kontrakt z en ef zetem opiewa na jeden przecinek siedem miliona złotych i obejmuje zakup trzech aparatów er te gie. |
| English tech words and brands from the lexicon, inflected (na YouTubie, podcastów) | 9 | Kustoszka nagrała 12 podcastów o gobelinach, a zapowiedzi umieściła na Facebooku. | Kustoszka nagrała dwanaście podkastów o gobelinach, a zapowiedzi umieściła na fejsbuku. |
| chemistry and air: CO₂, NO₂, PM2.5, PM10, ppm with GEN / ACC verbs | 9 | W tunelu kolejowym pod miastem stężenie NO₂ nie osiągnęło 3 ppm, choć pył PM10 przekroczył normę 4 razy. | W tunelu kolejowym pod miastem stężenie en o dwa nie osiągnęło trzech pe pe em, choć pył pe em dziesięć przekroczył normę cztery razy. |
| emoji glued to words, slash between plain words, brackets and quotes around spans | 9 | Na wystawie „Miecz/Tarcza”🏛️ pokazano 53 zbroje (głównie z XIV w.). | Na wystawie „Miecz ukośnik Tarcza” pokazano pięćdziesiąt trzy zbroje (głównie z czternastego wieku). |
| sentence boundary: a period after a word, then a number that starts the next sentence | 9 | Dyżur objął nowy ordynator. 34 pielęgniarkom przyznano zaległe dodatki. | Dyżur objął nowy ordynator. trzydziestu czterem pielęgniarkom przyznano zaległe dodatki. |
| long sentence (170-260 characters) with 4-5 different spans in different cases | 9 | Po podgrzaniu roztworu do 37,5 °C laborantka podzieliła go między 24 probówki, dodała do każdej 3 krople odczynnika, a o 14:05 zapisała w dzienniku, że stężenie soli nie przekroczyło 12%. | Po podgrzaniu roztworu do trzydzieści siedem przecinek pięć stopnia Celsjusza laborantka podzieliła go między dwadzieścia cztery probówki, dodała do każdej trzy krople odczynnika, a o czternastej zero pięć zapisała w dzienniku, że stężenie soli nie przekroczyło dwunastu procent. |

## 10. Examples per source (train)

| source | original | spoken |
|---|---|---|
| llm_syn_opus | Biegły ustalił, że rejestrator z grupy 2.2 zużył 6,1 mAh, zanim nagranie urwało się po 37,02 s. | Biegły ustalił, że rejestrator z grupy dwa kropka dwa zużył sześć przecinek jeden miliamperogodziny, zanim nagranie urwało się po trzydzieści siedem przecinek zero dwa sekundy. |
| llm_syn_sonnet | Rozkład w aplikacji przewoźnika działa poprawnie dopiero od wersji 3.1.8, dlatego prosimy o jej zainstalowanie 👍 | Rozkład w aplikacji przewoźnika działa poprawnie dopiero od wersji trzy kropka jeden kropka osiem, dlatego prosimy o jej zainstalowanie  |
| real_opus | W połowie lat 90. został ministrem ds. kultury i dziedzictwa narodowego. | W połowie lat dziewięćdziesiątych został ministrem do spraw kultury i dziedzictwa narodowego. |
| real_sonnet | Na cmentarzu pochowani są m.in. | Na cmentarzu pochowani są między innymi. |
| syn_abbr_contact | Domena serwis.pl jest już zajęta, wymyślmy inną. | Domena serwis kropka pe el jest już zajęta, wymyślmy inną. |
| syn_acronyms | Strona bez HTTP z szyfrowaniem odstrasza klientów. | Strona bez ha te te pe z szyfrowaniem odstrasza klientów. |
| syn_cardinals | Licznik odwiedzin zbliża się do 400170. | Licznik odwiedzin zbliża się do czterystu tysięcy stu siedemdziesięciu. |
| syn_clock | Sprzedaż biletów potrwa do 18, a kasa przyjmuje tylko gotówkę. | Sprzedaż biletów potrwa do osiemnastej, a kasa przyjmuje tylko gotówkę. |
| syn_collective | Optyk wydał rano 13 okularów, a po południu 7 zaświadczeń. | Optyk wydał rano trzynaścioro okularów, a po południu siedem zaświadczeń. |
| syn_english | Kurs Pythona obejmuje 33 godziny zajęć. | Kurs pajtona obejmuje trzydzieści trzy godziny zajęć. |
| syn_gen_acc | Wysłano 73 listy, nie doręczono 12 paczek. | Wysłano siedemdziesiąt trzy listy, nie doręczono dwunastu paczek. |
| syn_hygiene | W magazynie 8 walizek czeka na chętnych 🐢 kto pierwszy, ten lepszy. | W magazynie osiem walizek czeka na chętnych  kto pierwszy, ten lepszy. |
| syn_money_pct | Z naszych obserwacji wynika, że samica składa 4–6 jajek i wysiaduje je sama. | Z naszych obserwacji wynika, że samica składa od czterech do sześciu jajek i wysiaduje je sama. |
| syn_multispan | Zysk netto sieci handlowej spadł o 55%, do 459 mln zł, mimo że firma otworzyła 72 sklepy w 7 krajach, licząc na to, że nowe rynki odrobią straty już w przyszłym roku. | Zysk netto sieci handlowej spadł o pięćdziesiąt pięć procent, do czterystu pięćdziesięciu dziewięciu milionów złotych, mimo że firma otworzyła siedemdziesiąt dwa sklepy w siedmiu krajach, licząc na to, że nowe rynki odrobią straty już w przyszłym roku. |
| syn_ordinals_dates | Ostatni list wysłała 2 października 1902, tydzień przed wyjazdem. | Ostatni list wysłała drugiego października tysiąc dziewięćset drugiego, tydzień przed wyjazdem. |
| syn_pair | Po burzy upload spadł u nas do 21 Mb/s. Czym różnił się XX wiek od poprzedniego? | Po burzy aplołd spadł u nas do dwudziestu jeden megabitów na sekundę. Czym różnił się dwudziesty wiek od poprzedniego? |
| syn_sos | Operator numeru 997 odebrał po kilku sekundach. | Operator numeru dziewięćset dziewięćdziesiąt siedem odebrał po kilku sekundach. |
| syn_units | Betoniarka przywiezie 5,0 m³ betonu punktualnie o świcie. | Betoniarka przywiezie pięć przecinek zero metra sześciennego betonu punktualnie o świcie. |
