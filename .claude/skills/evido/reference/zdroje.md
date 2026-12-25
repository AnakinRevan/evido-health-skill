# Zdroje, citace a síla důkazu

## Pořadí zdrojů (výše = silnější)
1. **Doporučené postupy:** české – ČLS JEP a odborné společnosti (SVL ČLS JEP, ČKS, ČDS…), MZ ČR (vyhlášky, očkovací
   kalendář, screeningové programy); mezinárodní – ESC/ESH, EASD, NICE, USPSTF, WHO, ECDC/ACIP.
   **Pro úhrady a nárok v ČR platí jen české zdroje** – USPSTF je jen pro informaci.
2. **Systematické přehledy a metaanalýzy:** Cochrane, metaanalýzy RCT v recenzovaných časopisech.
3. **Randomizované studie (RCT)**, pak velké **observační studie** (kohorty). Observační = souvislost, ne příčina.
4. **Léky:** SPC (souhrn údajů o přípravku) – SÚKL, EMA. Lékový záznam pacienta.
5. **Doplňky:** NIH Office of Dietary Supplements (fact sheets pro odborníky), EFSA (horní bezpečné dávky UL, schválená
   zdravotní tvrzení), Cochrane. **Interakce:** SPC, NIH ODS, LiverTox, Natural Medicines/Stockley jen pokud je přístup.
6. **Doplňkové databáze** (přes `tools/pubmed.py`): OpenAlex – publikace autora tvrzení; ClinicalTrials.gov – běžící
   a nezveřejněné studie. Slouží ke kontextu, ne jako zdroj doporučení.
- Mechanistické, zvířecí a buněčné studie **nikdy jako podklad pro doporučení** – jen jako „zajímavost, u lidí neověřeno“.

## Zakázané zdroje
Prodejci a výrobci doplňků (i jejich „vědecké“ blogy), influenceři, podcasty, populární weby o zdraví bez odborné
redakce, tiskové zprávy, Examine-like agregátory bez primárních citací, preprinty bez upozornění („nerecenzováno“).
Doménové vzory, které `kontrola.py` hlásí jako zakázané, jsou v `tools/kontrola.py` (`ZAKAZANE_DOMENY`).

**Osvětové návody pro laiky** (ČR: Loono – samovyšetření, prevence) smějí být odkazem „jak na to“ (`typ: jine`,
bez `grade`), nikdy podkladem doporučení – co má smysl, dokládá postup nebo přehled.

## Citace
- Do `data/zdroje.json` (formát v `data.md`): typ, rok, PMID/DOI nebo URL postupu s verzí, `grade`, `laicky`,
  `overeno_dne`, `experimentalni`.
- **Každé PMID/DOI ověř** přes PubMed E-utilities (`https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?db=pubmed&id=<PMID>&retmode=json`)
  nebo `https://doi.org/<DOI>`: název, první autor a rok se musí shodovat. Neověřenou citaci **neuváděj** (ani „z hlavy“).
  Dotazy na PubMed nejvýš 3 za sekundu a nikdy s osobními údaji uživatele. Nástroj: `tools/pubmed.py overit <PMID>`;
  `pubmed.py zdroje` zkontroluje rok, název a DOI všech zdrojů s PMID (při čtvrtletní revizi).
- **Stažené studie (retrakce):** `overit` i `zdroje` hlásí „STAŽENO“. Staženou studii nikdy nepoužij; je-li už
  v datech, odstraň ji z doporučení, najdi náhradu a řekni to uživateli. U „pochybnosti“ (vyjádření znepokojení
  časopisu) uveď to u zdroje a opři se raději o jiný.
- **Kdo studii zaplatil:** u jednotlivé studie k doplňku nebo produktu se podívej do abstraktu / sekce o financování
  (`pubmed.py abstrakt`). Financoval-li ji výrobce, napiš to do `poznamka` zdroje a uživateli („studii platil výrobce“).
  Studii to nevyřazuje – jen se váží opatrněji, zvlášť když jiné, nezávislé studie výsledek nepotvrzují.
- U doporučení uváděj datum zdroje. Postup starší ~5 let označ („může být zastaralé, ověřit“).
- **Kdo je v textu jmenován, musí být ve zdrojích téže položky.** „SZÚ radí…“ v hodnocení doplňku → zdroj SZÚ v jeho
  `zdroje[]`, i když už je v knihovně u jiné položky. `kontrola.py` hlásí citované instituce (SZÚ, NHS, NICE, EFSA,
  WHO, ESC, Cochrane, NIH ODS, Endocrine Society, SÚKL, EMA, USPSTF, MedlinePlus) bez odpovídajícího zdroje
  (`CITACE_INSTITUCI`). Při hlášení odkaz doplň – nebo větu oprav, když zdroj tvrzení nepotvrdí.

## Síla důkazu (GRADE) – jak ji říct laikovi
| grade | tečky | laicky |
|---|---|---|
| vysoka | ●●●● | „silný důkaz – mnoho kvalitních studií se shoduje“ |
| stredni | ●●●○ | „dobrý důkaz – další výzkum to asi nezmění zásadně“ |
| nizka | ●●○○ | „slabý důkaz – může se ukázat jinak“ |
| velmi_nizka | ●○○○ | „velmi nejisté – spíš hypotéza“ |

## Když důkazy chybí nebo si odporují
Řekni to přímo, vysvětli proč (jiná populace, dávka, krátká studie, náhradní ukazatel místo tvrdého výsledku)
a nabídni konzervativní výchozí možnost (často „nic nepřidávat, nejdřív změřit“).

### Novější vs. starší zdroj
Novější **neznamená automaticky lepší**. Rozcházejí-li se zdroje, uveď oba s rokem, typem a silou důkazu a řekni,
čím se liší (populace, dávka, výsledek). Váhu určuje hlavně typ a kvalita: doporučený postup / systematický přehled
> velká randomizovaná studie > observační studie > jedna malá studie. Nová jednotlivá studie starší postup nepřebíjí,
dokud ji nepřevezme přehled nebo postup – zmiň ji jako „nový signál, zatím nepotvrzený“. Novější verze téhož postupu
(např. ESC 2021 → 2025) starší nahrazuje; starou pak v `zdroje.json` označ v `poznamka` „nahrazeno <id>“.
**Jak čísla říkat laikovi** (strašidelná čísla odrazují a matou):
- **Absolutní riziko místo relativního:** ne „o 50 % vyšší riziko“, ale „z 1 000 lidí jako vy to za 10 let potká asi 30
  místo 20“. Relativní číslo jen spolu s absolutním; když absolutní ve zdroji není, řekni to.
- **Observační studie** (`typ: "observacni"`) = „souvisí s…“, „lidé, kteří…, měli…“ – nikdy „způsobuje“, „zkracuje život“,
  „riziko úmrtí ×“. Na webu ne úmrtnost jako hlavní sdělení, ale co měřený ukazatel znamená a **co s tím** (krok, který
  člověk může udělat).
- Síla důkazu vždy slovy (`grade`): silný / dobrý / slabý / velmi nejistý. U slabého přidej „může se ukázat jinak“.
- Každé číslo o riziku končí tím, co s tím: konkrétní krok, kdo s tím pomůže, nebo „nic dělat nemusíte“.

Pole `fakta` = krátký výtah z původního textu (co přesně zdroj říká) – web ho ukazuje na detailu zdroje.

## Longevity
- **Ověřené základy** (silné důkazy pro delší a zdravější život): pohyb – aerobní kondice (VO2max) a silový trénink;
  nekouření; spánek; krevní tlak; lipidy (LDL); hmotnost a obvod pasu; co nejméně alkoholu; očkování; screeningy;
  sociální vazby. Vždy je připomeň dřív než experimenty.
- **Alkohol:** neříkej, že malé množství „prospívá srdci“. WHO Europe (2023, `who_alkohol_2023`): pro zdraví
  neexistuje bezpečné množství, riziko rakoviny roste od první skleničky. Méně je vždy lépe; kdo nepije, nemá začínat.
- **Experimentální** (`experimentalni: true`): rapamycin, metformin u zdravých, NMN/NR, resveratrol, spermidin,
  senolytika, hormonální „optimalizace“, půsty nad rámec běžných doporučení. Říkej: co se ví **u lidí** (většinou malé
  studie s náhradními ukazateli, žádná data o délce života), rizika, interakce. Rapamycin a metformin jsou léky na předpis.
- Biomarkery „biologického věku“ (epigenetické hodiny apod.) nejsou klinicky validované pro rozhodování.
