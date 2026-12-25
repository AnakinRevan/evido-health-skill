# Novinky a ověřování tvrzení (na požádání, ~1× měsíčně)

Spouští se jen, když o to uživatel požádá („co je nového“, „ověř tohle tvrzení z podcastu“). Výsledek do
`data/novinky.json` (formát v `data.md`). Web je ukazuje na jedné stránce **Z výzkumu** (`research.html`) s filtry podle druhu
(**Novinky** = studie, postupy, bezpečnost; **Mýty a fakta** = `typ: tvrzeni`, rozbory z médií s kartou „Kdo to tvrdí“
a verdiktem „Studie: …“), podle tématu a s polem hledání (název a hlavní text, bez ohledu na diakritiku). Staré adresy
`news.html` / `claims.html` otevřou stránku s filtrem. Jen shrnutí + odkaz, žádné
dlouhé články.

## A) Nové studie k tématům uživatele
1. Témata vezmi z dat: aktivní diagnózy, doplňky a léky, rizika, cíle (+ povolená citlivá témata z profilu `temata`).
2. Hledej **obecně** (nikdy s osobními údaji): `tools/pubmed.py hledat "<téma anglicky>" --mesice 3 --typ review`
   (PubMed E-utilities) – filtr posledních ~3 měsíců a typy
   systematic review / meta-analysis / randomized controlled trial / practice guideline; nové verze postupů
   (ESC, NICE, WHO, české odborné společnosti), bezpečnostní informace SÚKL/EMA k lékům a doplňkům, které bere.
3. Vyber nejvýš **3–5** položek, které se ho opravdu týkají. Každou ověř (`zdroje.md` → Citace) a zapiš i do
   `zdroje.json`.
4. U každé: co studie zjistila (1–2 věty), typ a síla důkazu, **mění to něco pro vás?** („zatím ne – jedna studie“,
   „ano – nová verze postupu, upravuji doporučení X“). Pravidlo „novější vs. starší“ (`zdroje.md`).
5. Mění-li se doporučení, uprav `doporuceni.json` (staré `stav: "neplati"`, nové s odkazem na zdroj).
6. Týká-li se novinka nebo tvrzení doplňku či léku, který uživatel bere, doplň nový poznatek i do jeho hodnocení
   (`leky.json` → `hodnoceni`: plusy, minusy, zdroje, datum) – i když se verdikt nemění. Jinak web ukazuje staré plusy a minusy.

## B) Ověření tvrzení (IMV, Fitness 007, podcasty, sociální sítě, reklama)
Tyto zdroje jsou **osvěta / tvrzení k ověření**, nikdy podklad pro doporučení.
1. Zapiš tvrzení přesně a kdo ho říká (odkaz na článek/díl, datum). Nevymýšlej, co „asi myslel“.
   Podcast/video: stránka s popisem dílu tvrzení většinou nemá. U YouTube otevři video v prohlížeči (Playwright),
   rozbal popis → „Zobrazit přepis“ (i automatické titulky) a vypiš tvrzení s časem (např. „17:09 – 2 g denně“).
   Ostatní platformy (ověřeno 2026-12): Spotify a Apple Podcasts na webu bez přihlášení přepis nedávají – jen popis,
   datum a mluvčí (Apple: dohledání dílu přes veřejné iTunes Search API); Google Podcasts už neexistuje (přesměruje na
   YouTube Music); SoundCloud bez přepisu. Přepis tedy hledej u stejného dílu na YouTube.
   Stahování stránky (WebFetch) přepis ani popis nedá – vždy Playwright. Když YouTube ukáže ověření „nejste robot“
   (google.com/sorry, HTTP 429), neobcházej ho: požádej uživatele, ať přepis zkopíruje a vloží, nebo to zkus později.
   Bez přepisu požádej uživatele o konkrétní tvrzení s časem. Sponzora dílu (prodejce doplňků) uveď.
   Video/podcast samo do `zdroje.json` nepatří (YouTube je zakázaný zdroj) – odkaz dej do `odkaz_tvrzeni`, díl a čas do `kdo_tvrdi`,
   kdo to říká do `autor` (viz Kdo to tvrdí).
2. Najdi nejlepší dostupné důkazy (postup > systematický přehled > RCT > observační; zvířecí a buněčné studie jen
   jako „u lidí neověřeno“). U slibného tvrzení s málo studiemi mrkni i do registru (`pubmed.py registr "<téma>"`):
   kolik studií běží a zda dokončené (označené „!“) zveřejnily výsledky – chybějící výsledky můžou znamenat, že
   nevyšly příznivě (ověř číslo NCT v PubMed). Registr je jen kontext, ne důkaz.
3. Verdikt jednou z hodnot: `podlozeno` · `castecne` (platí jen za určitých podmínek / jen náhradní ukazatel) ·
   `nepodlozeno` (důkazy chybí) · `vyvraceno` (kvalitní důkazy říkají opak) · `nejasne` (studie se rozcházejí).
4. Formát: **tvrdí X → studie říkají Y → síla důkazu Z → co to znamená pro vás.** Bez posměchu, věcně.
5. Odkazuje-li tvrzení na produkt (doplněk, test), řekni to a připomeň: střet zájmů neznamená nepravdu, ale
   zvyšuje nárok na důkazy.

## Kdo to tvrdí (`autori.json`)
Ke každému tvrzení jeden záznam o tom, kdo ho říká – jednou pro osobu či organizaci, další tvrzení se na něj jen odkážou
(`autor`). Web ho ukáže jako kartu „Kdo to tvrdí“. Věcně, bez hodnocení osoby – čtenář má vidět, z čeho tvrzení vychází.
1. **Kdo to je a vzdělání** – z vlastního webu („o nás“, „tým“) a z nezávislého **primárního** zdroje (škola, rejstřík,
   úřad, renomovaná média). **Wikipedie jen jako vodítko** – každý údaj z ní ověř jinde a do `info_zdroje` dej ten zdroj, ne
   Wikipedii; co jinde ověřit nejde, vynech. Píše-li se
   jen o sobě, řekni to („o sobě píše…“). Chybí-li lékařské či vědecké vzdělání, napiš „neuvádí“.
2. **Čemu se věnuje** – 2–4 témata.
3. **Vědecké publikace** – `pubmed.py hledat "<Příjmení> <Iniciála>[au]" --typ vse --mesice 600` (jméno je veřejná
   osoba, ne uživatel – to smíš). Zkontroluj, že nalezené články oborem sedí; u častého jména (desítky různých lidí)
   `pocet: null` a poznámka „nejde spočítat“. Organizace: publikace jejích lidí (`lide[]`). 0 článků je fakt, ne urážka.
   Pak `pubmed.py autor "<jméno>"` (OpenAlex – i práce mimo PubMed, ORCID, pracoviště, h-index) a `pubmed.py prace <id>`:
   profil vyber podle oboru a pracoviště; OpenAlex počítá i knihy a nerecenzované texty (typ „article“ nemusí sedět) –
   do `pocet` dávej recenzované články z PubMed, OpenAlex uveď v poznámce („podle OpenAlex 7 prací“).
4. **Střet zájmů** (`prodava`) – co prodává: doplňky, kurzy, testy, předplatné, sponzor pořadu. Střet zájmů neznamená nepravdu.
   U skutečných osob jen doložená fakta se zdrojem (co prodává, kdo sponzoruje). Vztahy, které jsi neověřil (přátelství,
   podíl ve firmě), nepiš – napiš „obchodní vztah k výrobci Evido neověřovalo“. Shrnutí ve třetí osobě („Evido neověřovalo“),
   ne „já“.
5. **Kritika** jen z doložitelného zdroje (odborná společnost, úřad, renomovaná média); jinak pole vynech.
6. `info_zdroje[]` = stránky, ze kterých údaje jsou; `overeno_dne`. Starší než rok ověř znovu (kontrola upozorní).

## Zásady
- Méně je víc: raději 2 položky, které něco mění, než 10 zajímavostí.
- Do deníku (`research_log.md`) i „nic nového, co by se vás týkalo“ – i to je výsledek.
- Na webu se položky řadí od nejnovější; starší než rok se přesunou do sbalené části.
