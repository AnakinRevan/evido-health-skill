# Kosti, klouby a svaly – prevence podle věku

Oblast rizika „Kosti, klouby a svaly“ v `data/rizika.json` patří ke **Celkovému vyhodnocení** u každého dospělého
(kontrola upozorní, když chybí). Text se řídí věkem: **mladší stavějí zásobu, starší ji udržují a nepadají.**
Čísla níže jsou ověřená (2026-12-15) – zdroje jsou v šabloně `zdroje.json` pod uvedenými id; v datech uživatele
je doplň, než je cituješ. Nic z toho není diagnóza; výsledky testů jsou „znát své tělo“, ne nemoc.

## Do 35 let – stavět zásobu
- Kosti nabírají hmotu zhruba do 30 let (kyčel dřív, páteř později); životní styl ovlivní **20–40 %** vrcholové
  kostní hmoty. Nejsilnější důkazy: **pohyb s nárazem a zátěží** (běh, skoky, míčové sporty, posilování) a **vápník**;
  slabší: vitamin D, mléčné výrobky. Injekční antikoncepce (DMPA) kosti oslabuje (`weaver_kostni_hmota_2016` –
  financováno mlékárenským průmyslem, uveď to).
- **Málo energie při sportu nebo hubnutí (REDs):** u žen chybějící menstruace **3 měsíce a déle** nebo cykly trvale
  delší než 45 dní → k lékaři (`gordon_amenorea_2017`); u obou pohlaví únavové zlomeniny, opakovaná zranění, únava
  (`mountjoy_reds_2023`). Při podezření na poruchu příjmu potravy → lékař (SKILL.md → Cíle → K lékaři / nutričnímu terapeutovi).
- **Úrazy při sportu:** rozcvička s během, silou, rovnováhou a doskoky typu FIFA 11+ (~20 min) snižuje zranění
  asi o 39 % (`thorborg_fifa11_2017`, ověřeno ve fotbale); zátěž přidávat postupně.

## Každý věk
- **Posilování 2× týdně** (WHO) a pohyb; při sedavé práci přerušovat sezení.
- **Záda:** proti nové bolesti zad chrání cvičení (s poučením riziko asi o 45 % nižší); samotné poučení, bederní
  pásy a vložky do bot nefungují (`steffens_bolest_zad_2016`).
- **Vápník:** doporučený příjem 1000 mg/den (18–24 let), 950 mg/den (od 25 let), horní hranice 2500 mg (`efsa_vapnik_2015`).
  Odhadni ho jednou otázkou na jídlo (mléko 250 ml ≈ 300 mg, jogurt 150 g ≈ 275 mg, eidam 30 g ≈ 220 mg, mandle
  30 g ≈ 80 mg – USDA FoodData Central); u minerálky podle etikety. Pod doporučením → nejdřív jídlo, doplněk jen
  po probrání (součet s doplňky přes `davky.py`). Zásadu zapiš do stravy (`jidelnicek.json`, `druh: zasada`).
- **Vitamin D zdravým lidem bez nedostatku zlomeninám nebrání** (`leboff_vital_zlomeniny_2022`) – neslibuj to.
- **Léky, které oslabují kosti** (web je ukáže v okně léku): kortikoidy v tabletách 3 měsíce a déle
  (`acr_glukokortikoidy_2022`), léky na žaludeční kyselinu (PPI) déle než rok (`mhra_ppi_zlomeniny_2012`),
  některá antiepileptika (`mhra_antiepileptika_kosti_2009`), DMPA. Vždy „probrat s lékařem“, nikdy nevysazovat.
- **Bolest zad nebo kloubů** = případ (`pripady.md`). Varovné příznaky zad: bolest, slabost nebo necitlivost v obou
  nohou, necitlivost v rozkroku, potíže s močením nebo stolicí, bolest po úrazu → ihned 155; horečka, náhlá nebo
  rychle se zhoršující silná bolest → ještě dnes k lékaři (`nhs_bolest_zad_2026`). Artróza: základem je cvičení
  a při nadváze hubnutí (`nice_ng226_2022` – před citací ověř ručně, web blokuje čtení).

## Od 50–60 let – udržet
- **Program časného záchytu osteoporózy (ČR, hrazený):** ženy od 60 a muži od 70 let rovnou na měření hustoty kostí
  (DXA); ženy rok po menopauze do 59 let a muži 65–69 let nejdřív dotazník FRAX u praktika nebo gynekologa
  (`vzp_program_osteoporoza`; pravidla v `pravidla_prevence.json`). Neplatí pro už zjištěnou osteoporózu / osteopenii.
  FRAX česky: `frax_plus`. Jinde podle místních pravidel (USA: ženy od 65 let, `uspstf_osteoporoza_2025`).
- **Síla a rovnováha:** testy kondice (oddíl výše).


## Testy kondice (web: Tělo → Testy kondice)
Ukazatele, ne cíle léčby – podávej jako „znát své tělo“ a „kde trénovat“, nestrašit: na webu žádné „riziko úmrtí ×“, ale „souvislost, ne příčina“ a co s tím; čísla ze studií jen na dotaz. Zápis do `mereni.json`:

| Test | Typ měření | Od věku | Hranice | Zdroj |
|---|---|---|---|---|
| 5× vstát ze židle | `vstavani_zidle` (s) | 60 | nad 15 s = nízká síla | `ewgsop2_2019` |
| Stoj na jedné noze (3 pokusy, u zdi) | `stoj_jedna_noha` (s, nejlepší pokus, max. 10) | 50 | pod 10 s ≈ 1,8× vyšší riziko úmrtí (51–75 let, observační) | `araujo_stoj_2022` |
| Stisk ruky (jen siloměrem u lékaře / fyzioterapeuta) | `stisk` (kg, lepší ruka) | 35 | pod 27 kg muži / 16 kg ženy; každých 5 kg méně ≈ +16 % riziko úmrtí | `ewgsop2_2019`, `leong_stisk_2015` |

Panel se ukazuje všem dospělým; pod uvedeným věkem test nehodnotí (studie hranice pro mladší neuvádějí), výsledek je výchozí bod pro vývoj. Slabý výsledek → co trénovat (síla 2× týdně, rovnováha – od 65 let 3× týdně) a otázka pro lékaře / fyzioterapeuta.
Nedoporučuj testy, které nejsou ověřené (celotělová MRI, testy „biologického věku“).

## Spánek – pravidelnost
Profil `spanek_pravidelnost` (text: kdy obvykle usíná a vstává ve všední den a o víkendu). Pravidelnost souvisí s nižší
úmrtností víc než délka spánku (`windred_spanek_2024`, observační, hranici neuvádí) → rada: stejná doba usínání
a vstávání každý den. Velký rozdíl o víkendu nebo práce na směny = téma k probrání, ne nemoc.

## Od 65 let – nepadat
- **Tři otázky** (`pady_wgfp_2022`): Upadl(a) jste za poslední rok? Cítíte se při stání nebo chůzi nejistě?
  Bojíte se pádu? Počet pádů → profil `pady_12m` `{hodnota: číslo, puvod, zjisteno}` (web: Tělo → „Pády“).
  Kterékoli ano → otázka pro lékaře (vyšetření rizika pádu). Otázky se ptej každého od 65 let (`rozhovor.md` → Kolo 4).
- Web: panel „Jak se chránit před pádem“ jen **od 65 let a zároveň** při známce rizika (pád za rok, stoj na jedné noze
  pod 10 s, 5× vstát ze židle nad 15 s); bez známky rizika jen řádek „Pády“ v Životním stylu.
- Nejlépe pomáhá **cvičení rovnováhy a síly 3× týdně aspoň 12 týdnů** (případně tai-chi).
- **Léky zvyšující riziko pádu** (STOPPFall: léky na spaní a uklidnění, antidepresiva, antipsychotika, opioidy,
  některé léky na tlak a močový měchýř – `stoppfall_2021`): web upozorní v okně léku; k lékaři s otázkou na přezkoumání,
  nikdy nevysazovat. Na ředění krve je pád nebezpečnější (krvácení) – zmiň to.

## Karta v rizika.json
`oblast: "Kosti, klouby a svaly"`, `uroven`: `bezne` bez rizikových faktorů; `mirne` / `zvysene` při faktorech
(zlomenina z malého úrazu, kortikoidy, osteoporóza u rodičů, nízká váha, kouření, pády, test síly nad 15 s);
`co_delat` = 1–3 kroky pro jeho věk; `faktory[]`; `zdroje[]` jen ty, které text cituje.
