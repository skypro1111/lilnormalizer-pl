# Polish TTS normalization: labeling guide (v1, frozen)

Polish text goes in, spoken Polish comes out. A **span** is the smallest piece of the original that changes when read aloud. Everything outside spans is copied unchanged. The numeral engine `scripts/pl_numerals.py` and the lexicon `scripts/pl_lexicon.py` implement these rules; they win over any other habit.

## 1. Span hygiene
- Plain Polish words, brackets, quotes, commas, dashes and sentence-final periods stay **outside** spans. Never include a word that does not change (`2024 roku` → span `2024`; `3 maja` → span `3`; `5 osób` → span `5`).
- A number and its unit / currency / percent sign / `tys.` / `mln` are **one** span: `15 kg`, `3052 zł`, `45%`, `-3,5 °C`, `2,5 mln zł`, `20 tys.`. If the unit is a plain word (`5 kilogramów`, `20 stopni`), the span is only the number.
- Ordinal dot is inside: `3.` → `trzeci`. `2024 r.` is one span. If an abbreviation or ordinal ends the sentence, its final period is the sentence period and stays outside: `… 12.09.1683 r.` → raw `12.09.1683 r`; `… itd.` → raw `itd`.
- A period that ends the previous sentence is never in the span: `wtorek. 24 osoby` → `24`.
- `/` between plain words → raw `/`, norm ` ukośnik ` (with both spaces), SYMBOL SYMBOL_VERBAL. Existing spaces around it (`a / b`) → norm `ukośnik`.
- Emoji → raw is only the emoji (whole ZWJ / flag / keycap sequence), norm empty, EMOJI DROP_DELETE. Adjacent emoji may share one span.
- Norms are lowercase, except that a proper noun inside a span keeps its capital (`stopnia Celsjusza`). Norms contain no digits or symbols.

## 2. Numerals
- `jeden` never inflects in compounds: GEN 1521 `tysiąca pięciuset dwudziestu jeden`, DAT 21 `dwudziestu jeden`, INS 21 `dwudziestoma jeden`. Alone it does (`jednego, jednej, jednym, jedną`). After 21, 31, 101 … the noun is GEN PL in NOM / ACC (`dwadzieścia jeden osób`).
- All parts of a compound decline, thousands included: `trzech tysięcy pięćdziesięciu dwóch`, `tysiącem czterystu dwudziestoma dwoma`.
- Variants: `dwóch` (not dwu), DAT `dwóm`, FEM INS `dwiema`, INS of hundreds `stu, dwustu, trzystu, pięciuset`, INS of tens `dwudziestoma`, INS `pięcioma`. 1000 = `tysiąc`, 1 000 000 = `milion` (no `jeden`).
- **Virile** nouns (men, mixed groups): with GEN PL noun `2 lekarzy` → `dwóch`; with NOM PL noun `2 lekarze` → `dwaj` (`trzej`, `czterej`); `5 lekarzy` → `pięciu`; `25 studentów` → `dwudziestu pięciu`.
- **Collective** (mode COLLECTIVE) with `dzieci, niemowlęta, zwierzęta, szczenięta, kurczęta, kocięta …`, `drzwi, nożyczki, okulary, skrzypce, sanie, spodnie, usta …`, `rodzeństwo, państwo` (a couple): `dwoje, troje, czworo, pięcioro, dwadzieścia troje, dwieście czternaścioro`; GEN `dwojga, pięciorga`; DAT / LOC `dwojgu`; INS `dwojgiem` + GEN PL noun (`z trojgiem dzieci`). Numbers ending in 1 and round hundreds / thousands stay plain: `dwadzieścia jeden dzieci`, `sto dzieci`. `państwo` = country is an ordinary neuter: `dwa państwa`.
- After round thousands / millions the noun is GEN PL in every case.
- **Government.** ACC: `przekroczył, osiągnął, ma, kupił, wynosi, kosztuje, przez, za, na (duration)`. GEN: every negated ACC verb (`nie przekroczył, nie ma, nie kupił, nie wynosi`), and `sięgnął, sięga, brakuje, zabrakło, potrzebuje, wymaga, nie wystarcza, unikać, do, od, z(e) (out of), około (always, also after another preposition: `w około dziewięćdziesięciu procent`), ponad = ACC without another governor, otherwise the governed case (`w ponad stu filmach`, `autor ponad czterdziestu książek`), poniżej / powyżej = GEN, w ciągu, podczas`. Subjects are NOM (`dwóch lekarzy przyszło` is labelled NOM).
- **Ordinals:** only tens and units inflect: `dwieście trzydziestą trzecią`; round hundreds and thousands do: `setny, dwusetny, trzechsetny, tysięczny, dwutysięczny`.
- **Years** are ordinals: 2000 `dwutysięcznym`, 2024 `dwa tysiące dwudziestym czwartym`, 1998 `tysiąc dziewięćset dziewięćdziesiątym ósmym`, 1900 `tysiąc dziewięćsetnym`. Day of month is GEN (`trzeciego maja`). Decades `lata 90.` → `dziewięćdziesiąte` (LOC `dziewięćdziesiątych`).
- **Clock:** hour = feminine ordinal in its case, minutes never inflect and are feminine nominative: `do osiemnastej trzydzieści`, `o ósmej zero pięć`, `trzynasta dwadzieścia dwie`, `o siódmej zero jeden`; `:00` is silent; 0:15 `zerowej piętnaście`. A bare hour (`do 20`, `o 9 rano`, `godz. 18`) is TIME; a count or temperature (`do 20 osób`, `do 20 stopni`) is CARDINAL.
- **Decimals** use `przecinek` for both `,` and `.`, the number itself never inflects, and the unit is GEN SG: `trzy przecinek pięć stopnia Celsjusza`, `jedenaście przecinek zero metra na sekundę`, `dwa przecinek pięć procenta`, `dwa przecinek pięć miliona złotych`, `zero przecinek zero pięć`. The case label is the case of the slot. Money with grosze is not a decimal: `230,50 zł` → `dwieście trzydzieści złotych pięćdziesiąt groszy`; `100,00 zł` → `sto złotych`; `0,99 zł` → `dziewięćdziesiąt dziewięć groszy`.
- **Versions, group / queue / tariff codes** (`2.1.0`, `v1.4` → `fau jeden kropka cztery`, `grupa 4.2`, `PM2.5`) use `kropka`, class CODE.
- **Percent:** `pięć procent` (NOM / ACC / GEN `procent`), DAT `procentom`, INS `procentami`, LOC `procentach`; `jeden procent`, `jednego procenta`; decimals `procenta`.
- **Fractions:** `1/2` → `jedna druga` in its case (`jedną drugą`), `3/4` → `trzy czwarte`; `3/4 kg` → `trzy czwarte kilograma` (one MEASURE span, mode DEFAULT).
- **Scores and ratios:** `3:1` → `trzy do jednego`, `2:0` → `dwa do zera`.
- **After `niż`** the label is ACC after a quantity word (`więcej niż 30 zł`) and NOM after a comparative adjective (`cięższe niż 30 kg`). A value after a parameter noun (`o mocy 2,5 kW`, `ma wysokość 55 m` = `pięćdziesięciu pięciu metrów`) is GEN. A bare `1` (`nr 1`) is SG.
- **Affirmative `wystarczy N`** is avoided in annotated rows: standard Polish accepts both `wystarczy trzydzieści minut` and `wystarczy trzydziestu minut`. Negated `nie wystarczy` is GEN. Affirmative `dostarczyć N` takes ACC.
- **`na` + date** is GEN (`na 16 kwietnia` → `na szesnastego kwietnia`). `art. N`, `nr N` and an event name + year (`Igrzyska 2018`) are read as cardinals.
- **Seasons:** `2016/2017` is one DATE span, two ordinals in the case of the slot: `w sezonie dwa tysiące szesnastym dwa tysiące siedemnastym`.
- **Ranges:** no governing preposition → `od pięciu do dziesięciu minut` (noun must be GEN PL). After a preposition → first number in the governed case, `do` + GEN: `w ciągu trzech do pięciu dni`, `przy piętnastu do dwudziestu osobach`, `za pięć do dziesięciu minut`. If the outside noun is NOM PL (`2–3 lata`), read `dwa trzy`. Years `1990–1995` → `od tysiąc dziewięćset dziewięćdziesiątego do …`. Hours `8–16` → `od ósmej do szesnastej`. A range read `od … do …` is labelled GEN whatever the slot; after a preposition it carries the governed case.
- **Roman numerals** are ordinals in the case of their noun: `XX wieku` → `dwudziestego`, `Jan III` → `trzeci`, `II wojna` → `druga`; `XX w.` is one span (`dwudziestym wieku`).

## 3. Letters, names, symbols
- Polish letter names: a, be, ce, de, e, ef, gie, ha, i, jot, ka, el, eł, em, en, o, pe, ku, er, es, te, u, fau, wu, iks, igrek, zet.
- Letter acronyms: `PKP` → `pe ka pe` (ABBR LETTER_BY_LETTER); word acronyms `ZUS` → `zus`, `NATO` → `nato`, `PESEL`, `PIT`, `VAT` → `wat`, `SMS` → `esemes` (ABBR AS_WORD). Inflected `ZUS-u` → `zusu`, `SMS-em` → `esemesem`, `PKO`, `NFZ-u` → `en ef zetu`.
- English words and brands are respelled the way Poles say them (LATIN TRANSLIT_EN): `YouTube` → `jutjub`, `na YouTubie` → `jutjubie`, `AI` → `ej aj`, `Wi-Fi` → `łaj faj`, `podcast` → `podkast`, `online` → `onlajn`. **Only words of the lexicon list are respelled.** Polish words and foreign proper names not on the list are never touched.
- Chemistry: `CO₂` / `CO2` → `ce o dwa`, `H₂O` → `ha dwa o`, `ppm` → `pe pe em`.
- Phones by groups: `501 234 567` → `pięćset jeden dwieście trzydzieści cztery pięćset sześćdziesiąt siedem`, leading zeros `zero`, `+48` → `plus czterdzieści osiem`. PESEL, NIP, account and card numbers digit by digit. Postal code `00-950` → `zero zero dziewięćset pięćdziesiąt`.
- E-mail / URL: `@` małpa, `.` kropka, `-` myślnik, `_` podkreślenie, `/` ukośnik, `www` → `wu wu wu`, `pl` → `pe el`, `com` → `kom`.
- Addresses: `ul.` / `al.` / `pl.` / `os.` in the governed case (`na ulicę`, `przy ulicy`), `św.` agrees (`świętego Jana`), `14/8` → `czternaście przez osiem`, `5A` → `pięć a`, `m. 12` → `mieszkanie` + `dwanaście` (two spans).
- `np.` na przykład, `m.in.` między innymi, `tzn.` to znaczy, `tj.` to jest, `itd.` i tak dalej, `itp.` i tym podobne, `ok.` około (+ GEN), `tzw.` tak zwany (agrees), `wg` według, `im.` imienia, `dr` / `prof.` / `mgr` / `inż.` in the case of the name (feminine names: indeclinable `doktor`, `profesor`), `godz.` godzina in its case (span `godz.` separate from the hour).
- `&` i, `+` plus, `=` równa się, `№` numer, `§` paragraf.

## 4. Labels
`CLASS|MODE|CASE.GENDER.NUMBER.ANIMACY`
| what | class | mode | morphology |
|---|---|---|---|
| count | CARDINAL | CARDINAL / COLLECTIVE | case of the phrase; gender and animacy of the counted noun; SG only for 1 |
| count or ordinal of a plural-only noun (`3 drzwi`, `20. urodziny`) | as above | as above | case.PLURAL_ONLY.PL.INAN |
| bare number, no noun | CARDINAL | CARDINAL | case, `NA`, PL (SG for `1`), `NA` |
| `20 tys.`, `3 mln` | CARDINAL | CARDINAL | case.MASC.PL.INAN |
| ordinal, decade | ORDINAL | ORDINAL | of its noun |
| date, day, year | DATE | ORDINAL | case.MASC.SG.INAN |
| clock, bare hour | TIME | TIME_24H | case.FEM.SG.INAN |
| number + unit | MEASURE | CARDINAL | case, gender of the unit, PL (SG for 1 and decimals), INAN; ppm gender NA |
| money | MONEY | CARDINAL | złoty / dolar / funt MASC, euro NEUT, korona / hrywna FEM, INAN; with tys. / mln / mld the head is the scale noun: MASC |
| percent | PERCENT | CARDINAL | case.MASC.PL.INAN (SG for 1 and decimals) |
| bare decimal | DECIMAL | CARDINAL | case.NA.SG.NA |
| fraction | FRACTION | DEFAULT | case.FEM.SG/PL.INAN |
| range | RANGE (MEASURE / DATE / TIME / MONEY with a unit) | CARDINAL / ORDINAL / TIME_24H | as its unit or noun |
| score, ratio | SCORE | SCORE_RATIO | NOM.NA.NA.NA |
| Roman | ROMAN | ORDINAL | of its noun |
| version, `14/8`, `2103-A`, `4.2` | CODE | CARDINAL | NOM.NA.NA.NA |
| `PM2.5`, `PM10` | CODE | LETTER_BY_LETTER | NA |
| `CO₂`, `H₂O`, letter acronym | ABBR | LETTER_BY_LETTER | NA |
| word acronym, invariable abbreviation | ABBR | AS_WORD | NA |
| `ul.`, `dr`, `nr`, `godz.` | ABBR | AS_WORD | case.gender.number.animacy of the expanded noun |
| English / brand | LATIN | TRANSLIT_EN | NA |
| phone | TELEPHONE | CARDINAL | NA |
| PESEL, NIP, account, postal code | DIGITS | DIGIT_BY_DIGIT | NA |
| URL / EMAIL | URL / EMAIL | SYMBOL_VERBAL | NA |
| `/`, `&`, `+` | SYMBOL | SYMBOL_VERBAL | NA |
| emoji | EMOJI | DROP_DELETE | NA |

**Animacy** is strict: ANIM for people and animals of every gender (`lekarzy, pielęgniarki, osoby, dzieci, krowy`), INAN for every other noun, unit, currency, date and time; NA only without a head noun or for non-inflected classes. `TRANSLIT_UK` and `PLAIN` are never used. NOM vs ACC is decided by syntax; `morph_alts` stays `{}`.

## 5. Additional classes (v1 gap-closure pack)
- **MATH (`MATH | SYMBOL_VERBAL | NA`):** arithmetic & equations (`2 + 2 = 4` → `dwa plus dwa równa się cztery`, `15 - 7 = 8` → `piętnaście minus siedem równa się osiem`, `6 × 7 = 42` → `sześć razy siedem równa się czterdzieści dwa`, `20 ÷ 4 = 5` → `dwadzieścia podzielić przez cztery równa się pięć`, `√16 = 4` → `pierwiastek z szesnastu równa się cztery`), inequalities & tolerances (`> 10` → `więcej niż dziesięć`, `< 5` → `mniej niż pięć`, `≥ 18` → `co najmniej osiemnaście`, `≤ 100` → `co najwyżej sto`, `±3` → `plus minus trzy`, `≈ 50` → `około pięćdziesięciu`), bare signed numbers (`-15` → `minus piętnaście`, `+4` → `plus cztery`), screen resolutions (`1920×1080` → `tysiąc dziewięćset dwadzieścia na tysiąc osiemdziesiąt`). Dimensions with units (`2×3 m` → `dwa na trzy metry`) use `MEASURE | DEFAULT | CASE.GEND.PL.INAN`.
- **LETTER (`LETTER | LETTER_BY_LETTER | NA`):** single-letter or size designations read by Polish letter names: `witamina C` → `ce`, `witamina D` → `de`, `kategoria B` → `be`, `punkt A` → `a`, `sektor C` → `ce`, `hala D` → `de`, `plan B` → `be`, `grupa krwi B` → `be`, `grupa krwi AB` → `a be`, `rozmiar XS / S / M / L / XL / XXL` → `iks es / es / em / el / iks el / iks iks el`. Never touch Polish one-letter prepositions/conjunctions (`w, z, i, a, o, u`).
- **Bare DECIMAL (`DECIMAL | CARDINAL | CASE.NA.SG.NA`):** standalone decimals without a unit (`średnia 4,75`, `kurs 4,32`, `współczynnik 0,85`, `pH 7,2`, `ocena 5,0`, `pi = 3,14`) using `przecinek` for both `,` and `.`.
- **HASHTAG (`HASHTAG | DEFAULT | CASE.NA.NA.NA`):** `#Tag` splits CamelCase/underscores into Polish words; uses inflected head word `hasztag` (NOM/ACC), `hasztagu` (GEN/LOC/DAT), `hasztagiem` (INS) unless `hasztag`/`hasztagiem` already precedes it outside the span (then bare words with `NA`).
- **MENTION (`MENTION | DEFAULT | CASE.NA.NA.NA`):** `@handle` splits underscores/dots/digits into Polish words; uses inflected head word `użytkownik` (NOM), `użytkownika` (GEN/ACC), `użytkownikowi` (DAT), `użytkownikiem` (INS), `użytkowniku` (LOC) unless `użytkownik`/`konto`/`profil` already precedes it outside the span (then bare words with `NA`).
- **ELONGATION (`ELONGATION | AS_WORD | NA`):** stretched chat/social words with 3+ repeated letters (`Dzięęęęki` → `Dzięki`, `Suuuuper` → `Super`, `Baaardzo` → `Bardzo`, `Heeeej` → `Hej`). Legitimate Polish double letters (`panna, wanna, lekki, miękki, inny, dziennik, ssak, poddasze, bezzwrotny`) are NEVER touched (clean negatives).
- **GPS coordinates (`MEASURE | DEFAULT | CASE.FEM.SG.INAN`):** `52°13'N 21°00'E` → `pięćdziesiąt dwa stopnie trzynaście minut szerokości północnej dwadzieścia jeden stopni zero minut długości wschodniej` (and `S`/`W` → `południowej`/`zachodniej`).
- **Polish license plates (`DIGITS | DIGIT_BY_DIGIT | NA`):** `WA 12345` → `wu a jeden dwa trzy cztery pięć`, `KR 8A412` → `ka er osiem a cztery jeden dwa`.

