# Zpracování lékařské zprávy

Uživatel řekne „byl jsem u urologa, tady je zpráva“ a přinese PDF, fotku nebo text.

**Výpis ze zdravotnické dokumentace** (souhrn od praktika za mnoho let) se zpracuje stejně, jen se z něj vytěží víc:
diagnózy s daty, léky (i vysazené), alergie, očkování, laboratoře a seznam zpráv od specialistů – každou starší událost
zapiš i jako záznam s datem (časová osa), `puvod: "zprava"`, `zdroj_id` = id výpisu. Typ zprávy `vypis`.

**Z chatu ve webu:** zprávu nahrál uživatel sponkou; server ji uložil do `dokumenty/prijato/`, začernil a uživatel
kopii zkontroloval. Dostaneš jen cesty ke schválené kopii v `pracovni/zacernene/<id>/` a název originálu – originál
neotevírej (v chatu to ani nejde), do `zpravy.json` ho zapiš jako `soubor`; přejmenování podle bodu 1 nech na později
v Claude Code. Dál postupuj od bodu 2.

## 1. Uložit originál
- Do `dokumenty/RRRR/<id>.<přípona>`, kde `id` = `RRRR-MM-DD_oddeleni_typ` (např. `2026-11-03_urologie_kontrola`).
  Oddělení malými písmeny bez diakritiky (seznam v `data.md`).
- `dokumenty/` je v `.gitignore` – originály nejdou do gitu (záloha zvlášť, šifrovaně – `tools/zaloha.py`).

## 2. Text
- PDF s textem: `python -I -X utf8 SKILL_DIR/tools/pdf_text.py dokumenty/RRRR/<id>.pdf` → začerněný koncept do `pracovni/`.
  **PDF s textem čti jen přes `pdf_text.py`** (Claude vidí jen začerněný text se značkami [jméno], [adresa], [rodné číslo] …);
  samotné PDF neotevírej (Read). Značky do přepisu nepřepisuj zpět ani je nedohledávej.
- Jméno a adresu uživatele začerní jen po jednorázovém nastavení: když `zacernit.py stav` hlásí „není nastaveno“, doporuč
  uživateli spustit v terminálu `python -I -X utf8 .claude/skills/evido/tools/zacernit.py nastavit` (příkaz mu dej
  k ručnímu spuštění – sám ho nespouštěj a jméno ani adresu po něm nechtěj). Vložený text nebo přepis začerní
  `zacernit.py text <soubor>`.
- **Fotky a skeny** (i stránky, které `pdf_text.py` označí „SKEN“): ať je uživatel jen uloží do `dokumenty/` – do chatu
  je nevkládat, tam bys je viděl celé. **Nejdřív se zeptej (AskUserQuestion), jak začernit – tři volby:**
  **Navrhnout a zkontrolovat** (doporučené) = program navrhne, uživatel v okně návrhy vypíná a přidává vlastní (níže).
  **Úplně ručně** = totéž okno bez návrhů (`--rucne`), uživatel zakryje všechno sám tažením.
  **Automaticky bez kontroly** = `zacernit.py obrazek <soubor|složka> --auto`, bez okna: zakryje vše, co program najde
  (i čísla oddělení), a co přehlédne (razítko, ručně psané, špatně čitelné), uvidíš – řekni to u volby jednou větou. Ručně: běží-li web (`web.py serve`, jinak ho spusť na pozadí), spusť
  `zacernit.py obrazek <soubor|složka>` (lokální OCR Tesseract navrhne, co zakrýt) a **originál neotevírej**. Nástroj
  otevře v prohlížeči výběr: uživatel u každé strany vypne návrhy, které mají zůstat vidět (telefon oddělení, číslo
  ambulance), tažením zakryje, co OCR přehlédlo (razítko, ručně psané), a klikne „Schválit“ – výsledek mu
  nepopisuj a nic z `pracovni/kontrola/` nečti (jsou tam nezačerněné podklady). Až napíše „hotovo“, čti jen
  `pracovni/zacernene/<id>/s*.jpg` (id vypsal nástroj). Chce-li uživatel výběr změnit (znovuověření), spusť
  `zacernit.py znovu <id> …` – kopie se vrátí ke kontrole s jeho dřívějším výběrem; do nového „hotovo“ ji nečti a pak
  přečti znovu (to, co jsi z ní už zapsal, uprav podle nové kopie). Hlásí-li nástroj chybějící
  Tesseract, dej uživateli návod (`instalace.md` → Začernění fotek a skenů); do té doby fotku přečti jen s jeho
  výslovným souhlasem, že ji uvidíš celou (nebo ať ji začerní ručně).
- Fotky z mobilu → postup níže „Hromadně: fotky papírových zpráv“.
- Přepis do `prepisy/<id>.md`: hlavička (datum, pracoviště, lékař, oddělení), pak text **věrně** (zkratky ponech,
  vysvětlivky až ve shrnutí). **Vynech rodné číslo, číslo pojištěnce, adresu a telefon pacienta.** Nečitelné „[?]“.
  Pozor: adresa pacienta je v hlavičce skoro každé zprávy (i jen obec) – vynech celou.

## 3. Vytěžit do dat (přes `zapis.py`)
- `zpravy.json`: metadata (formát v `data.md`), `shrnuti` lidsky (2–4 věty), `doporuceni_lekare[]`, diagnózy (MKN-10). Nové diagnóze doplň `laicky` – lidský název bez zkratek a latiny (formát v `data.md`).
- `laborator.json`: každá hodnota zvlášť – parametr, hodnota, jednotka, meze laboratoře, příznak H/L, datum odběru,
  nalačno, `zprava` = id zprávy.
- **Ověření přepisu ze skenu nebo fotky (povinné):** čísla přečtená z obrázku (ne z textu PDF) před zápisem ukaž
  uživateli v krátké tabulce (parametr · hodnota · jednotka · meze · datum) a požádej, ať je porovná s originálem –
  AI se u čísel plete (desetinná čárka, 1/7, µ/m, posunutý řádek). Zapiš až po potvrzení; při „nevím“ zapiš
  s poznámkou `poznamka: "přepis z fotky, neověřeno"`. Sám zkontroluj, že příznak H/L sedí s mezemi, a hodnotu mimo
  běžný rozsah (řádově jinou než minule) ověř zvlášť – na takových číslech stojí grafy, upozornění i simulace.
  Neověřené a fyziologicky nemožné číslo web označí „ověřit“ a do simulací ani výpočtů rizika ho nepočítá; kontrola.py
  navíc upozorní na číslo, které v přepisu zprávy (`prepisy/`) není.
- **Citlivá zpráva** (psychiatrie, psychologie, HIV a pohlavní nemoci, gynekologie a porody, genetika, závislosti):
  zeptej se jednou, jestli ji uživatel chce mít i v mobilu. Nechce-li, dej zprávě, jejím diagnózám a výsledkům
  `citlive: true` (data.md) – do mobilu a na kartu pacienta se nedostanou.
- `diagnozy.json`: nové nebo změněné (stav `aktivni` / `prodelana` / `podezreni`, `stanovil`).
- `leky.json`: nové/změněné/vysazené léky (`predepsal`).
- `plan.json`: kontroly a vyšetření, která lékař doporučil (`od: "lekar"`, `zprava` = id).
- `lekari.json`: nový lékař, pokud tam není (nový registrující praktik: `poznamka` s „registrující“, u dřívějšího ho odeber).
- **Navazující údaje** – co tím zastarává (jinak web dál ukazuje staré):
  - hotová prohlídka / screening / očkování → položka plánu `stav: hotovo` a `termin` = den návštěvy; u preventivky i profil
    `posledni_preventivni_prohlidka`;
  - otázky pro lékaře, které zazněly nebo na které výsledek odpověděl → `stav: hotovo` s poznámkou; nezazněly → nechat
    (termín vázaný na proběhlou návštěvu smazat);
  - měření zmíněná ve zprávě (tlak, váha, pas) → `mereni.json` s datem návštěvy;
  - pak `kontrola.py` – upozornění „… může být zastaralé“ = riziko, hodnocení nebo doporučení cituje starší čísla:
    text oprav, hodnocení přepočítej, `datum` nastav na dnešek (doporučení případně `splneno` / `neplati`).
- Pak `kontrola.py` – 0 chyb a žádné upozornění „může být zastaralé“.

## 4. Vysvětlit uživateli
1. **Co zpráva říká** – lidsky, bez latiny (latinu v závorce).
2. **Co je nového** proti minulým zprávám a laboratořím (trend, „PSA 1,8 → stejně jako loni“).
3. **Souvislosti s jeho osobou:** léky, doplňky (interakce, potřeba), rodinná anamnéza, cíle.
4. **Další kroky:** termíny do plánu.
5. **Otázky pro lékaře** na příští návštěvu (3–5, do `plan.json` jako `typ: "otazka"`), laicky a srozumitelně (SKILL.md → Jak mluvit).
Odlišuj, co napsal lékař, a co je tvoje úvaha (druhy výroků v `bezpecnost.md`).

## 5. Uložit
Řádek do deníku, `git add data prepisy` a commit.

---

## Hromadně: fotky papírových zpráv (desítky listů najednou)
Ověřeno na 64 fotkách → 51 zpráv. Doporuč uživateli příště skenovací aplikaci (`instalace.md`) – ušetří kroky 1–3.
1. **Převod:** `foto.py prevod <slozka> pracovni/foto` (HEIC → JPG, otočení podle EXIF). Originály nech.
   Se začerněním místo toho `zacernit.py obrazek <slozka>` (převede, otočí do čtecí polohy a navrhne zakrytí; uživatel
   vybírá v prohlížeči) – dál pracuj jen s `pracovni/zacernene/` a až po jeho „hotovo“ (oddíl 2).
2. **Přehled miniatur** (`foto.py nahled`) ukáže rozložení, ale text na něm **nepřečteš** – fotky bývají na šířku
   a list otočený o ±90° (směr se liší i v rámci jedné dávky). Číst se musí každá fotka zvlášť, otočená.
3. **Přepis pomocníky** (nad ~15 fotek): po ~16 fotkách na pomocníka, paralelně.
   - Rozsahy dej **výčtem názvů souborů** vygenerovaným skriptem, ne „č. 33–48 (tj. X až Y)“ – ručně se spletou
     okraje a fotka se přepíše dvakrát nebo vůbec.
   - Zadání piš **celé hned v prvním volání** (nikdy zástupný text „doplním“) – pomocník nemá jiný kontext.
   - Každý zapíše `pracovni/navrh/<foto>.md` s hlavičkou: otočení, datum, pracoviště, lékař, oddělení, typ,
     **strana a vztah k sousedním fotkám** (pokračování? tatáž stránka podruhé? druhá polovina listu?), pak věrný text.
   - Pravidla soukromí a „piš jen do pracovni/“ do zadání. Prosvítající text z listu pod dokumentem nepřepisovat.
4. **Kontrola po pomocnících:** grep návrhů na rodné číslo (`\d{6}\s*/\s*\d{3,4}`), jméno obce a ulice pacienta.
   Ověř sporné návaznosti stránek sám (pomocník vidí jen svůj rozsah – „pokračování chybí“ bývá na fotce
   u sousedního pomocníka). Duplicitní fotku vynech.
5. **Mapa zpráv** `pracovni/mapa.json`: `{"<id zprávy>": ["foto1", "foto2"]}`; skriptem ověř, že každá fotka je
   zařazena právě jednou (kromě duplicit).
6. **PDF + přepis:** pro každou zprávu `foto.py pdf dokumenty/RRRR/<id>.pdf f1.jpg:90 f2.jpg:270` (úhel po směru
   hodin = opak „rotate(-90)“ z návrhu) a spojení návrhů do `prepisy/<id>.md`. PDF se automaticky ořízne na list
   a zmenší (~250 KB/zprávu). **Ořez zkontroluj** přehledem oříznutých stránek: malé lístky na velkých deskách
   a šedé pozadí (džíny, stůl) ho mohou zmást – takovou stránku dej s „!“ (bez ořezu).
   HEIC pak přesuň do `dokumenty/foto_originaly/` (záloha, nemazat bez souhlasu uživatele).
7. **Vytěžení dat** (víc pomocníků podle období): předem jim dej **seznam id lékařů** (jinak vzniknou duplicity),
   chtěj JSON návrhy do `pracovni/vytez_X/` (zpravy, laborator, diagnozy, leky, plan, mereni) a souhrn nejistot.
   Pak sám: sloučit, opravit id lékařů s „(?)“, propojit tutéž potíž vedenou různými lékaři pod různými názvy
   (poznámkou, ne domýšlením diagnózy), staré položky plánu uzavřít podle pozdějších zpráv / výpisu pojišťovny
   (`hotovo`, nebo `zruseno` s důvodem), zapsat přes `zapis.py`, `kontrola.py`.
8. **Uživateli:** 3 hlavní témata lidsky, co je v pořádku, co chybí (zprávy, které podle pojišťovny existují,
   ale v archivu nejsou), jen pár otázek – ne celý seznam nejistot.

## Výpis vykázané péče od zdravotní pojišťovny
Uživatel si ho stáhne z portálu pojišťovny (PDF po rocích). `oddeleni: "jine"`, `typ: "vypis_pojistovny"`,
originál `dokumenty/doklady/`. Jedna zpráva na soubor, společný přepis jako časová osa.
- **Obsahuje:** data návštěv, kód a název výkonu, IČP poskytovatele, léky **vydané v lékárně a hrazené
  pojišťovnou**, kapitaci (= u kterého praktika a zubaře je registrován), seznam poskytovatelů.
- **Neobsahuje:** diagnózy, výsledky vyšetření, volně prodejné ani plně placené léky. Z výkonů nedomýšlej nemoc.
- Seznam poskytovatelů **nemusí jmenovat všechna IČP** – chybějící jména doplní zprávy nebo uživatel.
- Užitečné pro: časovou osu, zapomenuté lékaře, kontrolu, které zprávy v archivu chybí, uzavření plánů.
- Signální výkony (např. 9543, 9552) jsou jen evidenční – do přepisu stačí výkony s obsahem.

## Letáky k lékům (příbalová informace, „Co to je“)
Kdy: po zápisu nového léku, při revizi a na požádání – podle profilu `letaky` (`aktualni` jen užívané, `vse` i vysazené,
`ne` vůbec; chybí-li, jednou se zeptej). Do SÚKL jde jen název přípravku, nikdy nic o uživateli.
1. `tools/sukl.py hledat "<název a síla>"` – vyber **přesně ten přípravek, který bere**: název, síla a léková forma
   (tablety × granule × gel) musí sedět; velikost balení nevadí. **Nenajde-li se** (jiný název, jen „Meloxicam“ bez výrobce,
   „Secatoxin“ × v databázi jen „Secatoxin forte“, neznámá síla nebo forma, název „(?)“ či „blíže neurčené“), napiš uživateli
   „nenašel jsem“, zapiš `letak_nenalezen: true` a **žádný jiný přípravek se stejnou látkou nedosazuj**. Zdravotnické prostředky,
   kosmetika a doplňky v databázi léků nejsou (gely na hemoroidy, nosní gely) – to je v pořádku.
2. `sukl.py letak <kód> --text` vypíše bod 1 letáku („Co je … a k čemu se používá“). Z něj napiš `co_to_je`: 1–2 laické
   věty – skupina léku a k čemu se používá, odborný pojem v závorce; bez dávkování, bez slibů účinku a bez indikací pro jinou
   skupinu (u leku pro dospělé ne dětskou indikaci). Hlásí-li nástroj, že pod letákem je v databázi SPC, nebo bod 1 nenajde,
   `co_to_je` nech prázdné (kód zapiš) a řekni to.
3. Zdroj do `zdroje.json` (id `pil_<id léku>`, typ `jine`, url = stránka přípravku v SÚKL, `overeno_dne`) a k léku
   `sukl`, `co_to_je`, `co_to_je_zdroje` – vše přes `zapis.py … --sloucit`. Odkaz na PDF letáku do dat neukládej (mění se
   s aktualizací letáku); web odkazuje na stránku přípravku, kde je vždy aktuální leták i SPC.
Web: u užívaného léku v okně Podrobnosti („Co to je“ nahoře, odkaz „Příbalový leták a souhrn údajů (SÚKL)“ dole),
u vysazeného v historii pod názvem. Jinde než v ČR místo kódu `letak_url` (EMA, národní lékový úřad, DailyMed).
