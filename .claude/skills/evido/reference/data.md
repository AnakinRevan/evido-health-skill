# Formát dat

Všechno v `data/` je UTF-8, odsazení 1 mezera, konce řádků LF, data `RRRR-MM-DD` (neznámý den/měsíc: `RRRR-MM` / `RRRR`).
Zápis jen přes `tools/zapis.py`, kontrola `tools/kontrola.py` (schéma je v ní – `SCHEMA`; při změně formátu uprav obojí).

## Společná pole
- `id` – jedinečné v souboru, malá písmena, bez diakritiky, `_` místo mezer (u dat s datem začíná datem).
- `puvod` – odkud údaj je: `zprava` (je v archivu zpráv, pak `zdroj_id` = id zprávy) · `doklad` (průkaz, etiketa,
  fotka – `zdroj_id` = cesta v `dokumenty/`) · `pamet` (uživatel řekl) · `odhad` (dopočet/odhad skillu).
- `zjisteno` – kdy byl údaj zapsán/ověřen. `poznamka` – volný text, nejasnosti „(?)“.
- `poznamka: "přepis z fotky, neověřeno"` (laboratoř) – číslo přečtené z obrázku, které uživatel ještě nepotvrdil
  (`zpravy.md` → 3. Vytěžit do dat). Web ho na stránce Laboratoř označí „ověřit“ a nepoužije do simulací a výpočtů rizika; po
  potvrzení poznámku smaž. Totéž web udělá sám s číslem, které je pro parametr a jednotku fyziologicky nemožné
  (`spolecne.py` → `LAB_VEROHODNOST`; kontrola.py upozorní i na číslo, které chybí v přepisu zprávy).
- `citlive: true` (diagnozy, zpravy, rodina, pripady, zakroky, laborator) – záznam, který uživatel nechce mít mimo
  počítač (např. psychiatrie, HIV, gynekologie, genetika – rozhoduje on, zeptej se u takové zprávy). Do kopie v mobilu
  (`nasadit.py nahrat`) se nenahraje – u zprávy ani její výsledky a originál – a karta pacienta ho neukazuje. Claude ho
  čte dál a lokální web ho ukazuje. Volný text jinde (shrnutí, STAV.md, doporučení) nefiltruje – citlivou věc tam
  nepiš konkrétně.

## Soubory
| soubor | co | hlavní pole |
|---|---|---|
| `format.json` | `{format: 1}` – verze formátu dat | Zvyšuje se jen s migrací (MAJOR verze skillu). `kontrola.py` hlásí chybu, když data mají jiný formát než skill (`FORMAT_DAT`); chybějící soubor = formát 1. |
| `profil.json` | slovník `pole → {hodnota, puvod, zjisteno}` | **Hodnoty s datem měření sem nepatří**: váha, tlak, pas → `mereni.json`; výsledky → `laborator.json`; hotové prohlídky a očkování → `plan.json` (`stav: hotovo`, `termin` = den) a `ockovani.json` – web bere stav z nich. Pole: posledni_preventivni_prohlidka (datum; web vezme novější z něj a z hotové preventivky v plánu), rok_narozeni, pohlavi (muz/zena), vyska_cm (web vezme novější z něj a z měření `vyska`), krevni_skupina, darcovstvi, prace, sezeni_hodin_denne (číslo, pásmo „4–6“ nebo „≥ 8“), obrazovka_hodin_denne (volný čas vsedě/vleže u TV, mobilu, počítače – číslo; uvede-li uživatel čas i s prací, přidej `vcetne_prace: true` – simulace ho pak za volný čas nebere), nasycene_tuky_g_denne / sul_g_denne / vlaknina_g_denne / volne_cukry_g_denne / ovoce_zelenina_g_denne / uzeniny_g_denne (průměrný denní příjem v g – odhad z popisu jídelníčku, `puvod: odhad`; simulace Jídlo začne na nich, chybějící na doporučení WHO; starší `bilkoviny_g_denne` se už nepoužívá – cíl bílkovin počítá Strava → Kolik jíst), kontakt_nouze (jméno a telefon blízkého, jen pro kartu pacienta), tehotenstvi (tehotna/planuje/koji/ne – ženy 15–50), cil (hlavní cíl jeho slovy) a cil_oblast (prevence/vaha/kondice/leky/potize/nemoc – rychlý start; web cíl nevypisuje, podle `cil` vybírá témata karet Objevujte), pady_12m (počet pádů za 12 měsíců, od 65 let – `kosti.md`), spanek_pravidelnost (kdy usíná a vstává ve všední den a o víkendu), pohyb_svizny_min_denne (číslo), pojistovna (název zdravotní pojišťovny – nikdy číslo pojištěnce), posilovani_min_tydne (minuty posilování týdně, číslo nebo pásmo „30–60“ – web vezme střed; 0 = neposiluje – simulace Posilování začne na něm), beh_aspon_1x_tydne (true/false), pohyb, spanek, strava, koureni, alkohol_davek_tydne, kosmetika, strava_omezeni, strava_cetnost (`{hotova_jidla, slazene_napoje, uzeniny, sladke_slane}` – každé `denne` / `tydne` (několikrát týdně) / `malo` (nejvýš 1× týdně) / `nikdy`; otázky v `rozhovor.md` → Strava), temata `{ok: [], ne: []}`, jazyk (výstupy AI, `cs`/`en`…), jazyk_webu (rozhraní aplikace; chybí-li = jazyk), nazev_aplikace (podtitulek loga „Moje zdraví“ přeložený do jazyka, který `web.py` nezná), letaky (dohledávat příbalové letáky k lékům: `aktualni` – jen užívané, `vse` – i vysazené, `ne`; zeptat se jednou, SKILL.md → Doplňky a léky), zeme (`CZ`…), tisnova_cisla `{zachranka, krize, krize_nazev}` (+ zdroj, overeno_dne; ČR se doplní samo), rizikovy_region (skupina země pro SCORE2 podle ESC 2021: `nizke`/`stredni`/`vysoke`/`velmi_vysoke` + zdroj; ČR = vysoke, doplní se samo), souhlas_ai (datum), ulozeni `{zaloha, heslo (kde – nikdy heslo samo), mobil, pdf_online (true = originály / "zacernene" = jen začerněné kopie / false)}`, web_psychika (true = výsledky dotazníků na webu), hlidat_aktualizace (false = kontrola.py se GitHubu neptá na nové verze) |
| `jidelnicek.json` | strava (web → Strava): položky `druh` `cil` (cíl, energie) / `zasada`; staré `den` (vzorový týden – Evido ho už nesestavuje, `kontrola.py` je hlásí ke smazání) | nazev, text, proc (proč právě pro uživatele), vyrok (`postup`/`lekar`/`uvaha`), plneni (u zásady, volitelné: `ano`/`castecne`/`ne` – jen když to víš z odpovědí uživatele; web ukáže štítek „Splňujete / Zčásti / Zatím ne“, u grafu `denne` ho spočítá sám z `dnes` a `cil`; nevíš-li, pole vynech), zdroje[], poradi, datum; cil: nastaveni `{cil: udrzet/zhubnout/pribrat, aktivita: sedava/aktivni/velmi_aktivni, posilovani: true/false, kcal}` (pro co je jídelníček sestavený – web podle něj nastaví kalkulačku a při jiném výběru nabídne přepočet) + volitelně čísla cíle pro graf váhy: `vaha_cil` (kg; u `udrzet` váha k udržení – pásmo ±2 kg), `od` (RRRR-MM-DD, začátek cíle, ne v budoucnu), `vaha_start` (kg na začátku; u zhubnout/pribrat povinné, při hubnutí větší než `vaha_cil`, při přibírání menší), `kg_tyden` (plánované tempo 0,1–1, chybí-li = 0,5); `vaha_cil` a `od` jen spolu. Web pak na Tělo kreslí cíl a plánovanou cestu a pod grafem i v pruhu jídelníčku jednou větou stav (podle plánu / stojí 3 týdny → ubrat ~150 kcal / rychleji než 1 kg týdně → přidat). Volitelně u zásady i cíle `graf` (web ho kreslí pod textem; **jen čísla, která už text říká, se stejným zdrojem** – nic nedopočítávat ani nesčítat, co text nesčítá): `{typ: podily, dily: [{n, p}]}` (nejvýš 3 díly, např. talíř ½–¼–¼) · `{typ: denne, jednotka, cil, dnes: číslo nebo [od, do], dnes_popis?, porce?: [{n, h}]}` („Teď průměrně za den“ – odhad z odpovědí uživatele, ne měření; `dnes_popis` řekne z čeho, např. „odhad podle odpovědí: jogurt 3× týdně, občas sýr“ – proti cíli, pod tím porce na stejné ose) · `{typ: energie, vydej, prijem}` (u cíle: výdej proti příjmu, schodek šrafovaně) |
| `alergie.json` | alergie a nesnášenlivosti | latka, typ_reakce (`anafylaxe`/`alergie`/`nesnasenlivost`/`nezadouci_ucinek`), projev, zavaznost (`lehka`/`stredni`/`tezka`), datum, potvrzeno_lekarem |
| `diagnozy.json` | nemoci | nazev (jak stojí ve zprávě), laicky (lidský název pro web – česky, bez zkratek a latiny, krátce, např. „Zánět kloubů na rukou“; web ho ukazuje místo názvu, původní pod ním; list pro lékaře a karta pacienta mají dál odborný název), mkn10, stav (`aktivni`/`prodelana`/`podezreni`), od, do, stanovil (id lékaře nebo text), zdroj_id (zpráva, ze které diagnóza pochází), zpravy (všechny zprávy, kde se objevuje – web je na kartě diagnózy ukáže v okně podle data), oblast (skupina na webu: `pohyb`/`nervy`/`mocove`/`srdce`/`plice`/`traveni`/`hormony`/`oci`/`usi`/`kuze`/`psychika`/`krev`/`nadory`/`infekce`/`urazy`/`ostatni`; chybí-li, odvodí se z kapitoly MKN-10), misto (volitelné, místo na Mapě těla: `hlava`/`oci`/`krk`/`hrudnik`/`bricho`/`ledviny`/`panev`/`zada`/`ruka_p`/`ruka_l`/`ruka`/`noha_p`/`noha_l`/`noha`/`cele`, text nebo seznam; `p`/`l` = pravá/levá strana člověka, `ruka`/`noha` bez přípony = strana neuvedena (jedno místo); chybí-li, odhadne se z názvu) |
| `zakroky.json` | operace, úrazy, hospitalizace, implantáty | typ (`operace`/`uraz`/`hospitalizace`/`implantat`), nazev, datum, popis |
| `rodina.json` | rodinná anamnéza | pribuzny (`otec`, `matka`, `bratr`, `babicka_m` …), nemoc, vek_vzniku, zemrel_ve_veku – **jen vztah, nikdy jméno, datum narození ani zprávy příbuzného** (příbuzní k tomu souhlas nedali; pro odhad rizika stačí vztah, nemoc a věk) |
| `leky.json` | léky **i** doplňky (kvůli interakcím) | typ (`lek_rx`/`lek_otc`/`doplnek`), nazev, ucinna_latka, sila, davkovani, kdy[] (sloty), od, do, stav (`uziva`/`obcas`/`vysazeno`), duvod, predepsal, duvod_vysazeni, slozky[], pozor[] (volitelné: 1–3 krátké laické věty „na co si dát pozor“ z SPC/PIL – web je ukáže v detailu přípravku v bloku Na co si dát pozor; u léku na ředění krve přidá web sám obecný blok: známky krvácení, úder do hlavy, nové léky a doplňky, u warfarinu stálý příjem vitaminu K a INR), pozor_zdroje[] (id zdrojů k `pozor`), letak_nenalezen (true = přesný přípravek se v databázi nenašel nebo nemá přesný název – kontrola pak kód nepožaduje), sukl (kód SÚKL, 7 číslic, jen léky registrované v ČR – `tools/sukl.py hledat`; jen přesně ten přípravek, který uživatel bere – nenajde-li se, pole vynech a řekni „nenašel jsem“, žádný náhradní přípravek; web z něj udělá odkaz na stránku přípravku v databázi SÚKL s aktuální příbalovou informací a SPC), letak_url (jinde než v ČR: https odkaz na oficiální příbalovou informaci – EMA, národní lékový úřad, DailyMed), co_to_je (1–2 laické věty „co je to za lék a k čemu“ podle bodu 1 příbalové informace – skupina léku a k čemu se používá, bez dávkování a bez slibů; `sukl.py letak <kód> --text`), co_to_je_zdroje[] (id zdroje příbalové informace v zdroje.json) |
| `ockovani.json` | očkování | vakcina, proti[], datum, davka, sarze, kde, dalsi_davka |
| `lekari.json` | lékaři | jmeno, obor (oddělení), pracoviste, kontakt, naposledy |
| `zpravy.json` | metadata zpráv | datum, oddeleni, typ, lekar, soubor, prepis, diagnozy[], shrnuti, doporuceni_lekare[], laborator[], stav (`nova`/`zpracovano`) |
| `laborator.json` | jednotlivé laboratorní hodnoty | datum, parametr, hodnota, jednotka, ref_od, ref_do, ref_text (norma slovy u kvalitativních výsledků, např. „negativní“ – domácí proužek zapisuje `prouzek.py`), priznak (`H`/`L`/`""` – **povinný, když hodnota leží mimo meze**; web ho jinak doplní sám a kontrola upozorní), nalacno, laborator, zprava |
| `aktivita.json` | data z hodinek a telefonu (jen `aktivita.py`, ručně nepsat) | `{zdroj, nacteno, dny: {RRRR-MM-DD: {kroky, spanek_h, tep_klid, hrv_ms, vo2max, vaha_kg}}}` – denní souhrny, jeden den na řádek; web z nich kreslí grafy a průměr kroků za 30 dní |
| `mereni.json` | domácí/ambulantní měření | datum, typ (`vaha`/`tlak`/`tep`/`pas`/`glykemie`/`spanek_hodin`/`vstavani_zidle` / `stoj_jedna_noha` (s) / `stisk` (kg) – testy kondice v `kosti.md` …), hodnota, jednotka; u `pas` z paměti se počítá jako odhad, pokud `poznamka` nezačíná „změřeno“ (doma páskou) |
| `plan.json` | termíny, úkoly, otázky pro lékaře | typ (`prevence`/`kontrola`/`ockovani`/`vysetreni`/`otazka`/`revize`/`ukol`), nazev, termin, oddeleni, od (`lekar`/`skill`/`pravidlo`/`uzivatel`), zprava, pravidlo, pripad, stav (`planovano`/`hotovo`/`zruseno`) |
| `doporuceni.json` | doporučení a úvahy skillu | datum, tema, text, druh (`postup`/`lekar`/`uvaha`), zdroje[] (id ze zdroje.json), otazky[], stav (`aktivni`/`splneno`/`neplati`) |
| `zdroje.json` | citace | typ, nazev, autori, rok, pmid, doi, url, verze, grade, laicky, overeno_dne, experimentalni |
| `pravidla_prevence.json` | pravidla prevence země uživatele (šablona: česká; nikdy z paměti) | zeme (ISO 3166-1, chybí = `CZ`; web ukazuje jen pravidla pro `zeme` z profilu – bez nich výzva, ať je Claude dohledá), nazev, pohlavi (`muz`/`zena`/`vse`), jen_kuraci (true = nekuřákům se neukazuje; neuvedené kouření = jako kuřák (pravidlo radši ukázat)), vyluka_mkn[] (začátky kódů MKN-10) a vyluka_text (regulární výraz v názvu diagnózy) – kdo diagnózu má (ne podezření), tomu se pravidlo neukazuje, od_veku, do_veku, interval_mesicu, intervaly[] (volitelné: interval podle věku `[{od_veku, mesicu, rizikove_faktory}]` – od `od_veku` platí `mesicu` místo interval_mesicu; s `rizikove_faktory: true` jen při rizikových faktorech nemocí srdce a cév – když je diagnózy (vysoký tlak, cukrovka, cholesterol) neukazují, web stejně použije kratší interval s poznámkou „ověřte u lékaře“), rok_narozeni_od / rok_narozeni_do (ročníky, např. test na hepatitidu C), podminka (komu a jak často) + podminka_zena / podminka_muz (část jen pro jedno pohlaví – jinému se nezobrazí), typ `prispevek` = příspěvek zdravotní pojišťovny (pojistovna, podminka = částka a jak zažádat, plati_do = poslední den žádosti; web ho ukáže v „Co udělat teď“ do `plati_do`, `od_veku` povinné – 0 = každý), hotovo_lab (regulární výraz názvu laboratorního parametru → „naposledy“ z laboratoře), podminka, zdroj, overeno_dne; samovyšetření navíc `typ: "samovysetreni"`, jak, kdy_k_lekari, dukaz (co říkají studie), zdroje[], odkaz (id zdroje s návodem pro laiky, např. Loono) |
| `hodnoceni.json` | výpočty skóre | datum, nastroj (`SCORE2`, `FINDRISC`, `BMI`…), vysledek, vstupy{}, poznamka |
| `dotazniky.json` | PHQ-2, GAD-2, WHO-5 (na web jen při `web_psychika`) | datum, nastroj, odpovedi[], skore |
| `novinky.json` | nové studie a ověřená tvrzení (postup `novinky.md`) | datum, typ (`studie`/`postup`/`bezpecnost`/`tvrzeni`), nazev, tema, shrnuti, dopad (co to znamená pro uživatele), zdroje[]; u tvrzení navíc tvrzeni, autor (id z `autori.json`), kdo_tvrdi (kde zaznělo: díl, čas, sponzor), odkaz_tvrzeni, verdikt (`podlozeno`/`castecne`/`nepodlozeno`/`vyvraceno`/`nejasne`) |
| `autori.json` | kdo tvrzení říká – jeden záznam na osobu / organizaci, sdílený všemi jejími tvrzeními (postup `novinky.md` → Kdo to tvrdí) | nazev, typ (`osoba`/`organizace`), kdo_je, vzdelani, temata[], publikace {pocet (číslo, `null` = nejde spočítat), dotaz, poznamka}, lide[] (u organizace: jmeno, role, vzdelani, publikace), prodava (střet zájmů), kritika, info_zdroje[] (URL), overeno_dne |
| `pripady.json` | nové potíže a jejich vývoj (postup `pripady.md`) | nazev, od, do, stav (`otevreny`/`u_lekare`/`uzavreny`), puvod, popis, varovne[] `{text, vysledek: ano/ne/nevi}`, varovne_zdroje[], co_zkusit[] `{text, druh, zdroje[]}`, kdy_k_lekari (lhůtu piš jako „déle než N dní / týdnů / měsíců“ – po ní web ukáže „čas k lékaři“ na Potížích, Přehledu, v Plánu i na listu Na návštěvu), kdy_k_lekari_zdroje[], nalehavost (`zachranka`/`dnes`/`brzy`/`doma`), prehodnotit_do (datum – dny až týdny dopředu, ne roky; prošlé = „čas k lékaři“), anamneza `{misto, zacatek, charakter, vyzarovani, pridruzene[], prubeh, zhorsuje, pomaha, sila (0–10), omezeni, zkousel[] {co, jak_dlouho, efekt}}` (vše volitelné), denik[] `{datum, text, klicove}` (klicove = volitelné true u zlomů ve vývoji – první příznak, nový příznak, nález lékaře; jen ty jdou na list Na návštěvu lékaře), zpravy[], zaver |
| `rizika.json` | oblasti rizika (srdce a cévy, cukrovka, nádory, …) | oblast, uroven (`nizke`/`bezne`/`mirne`/`zvysene`/`neznamo`/`netyka_se`), shrnuti, faktory[], co_delat, zdroje[], datum |

## Jeden údaj = jedno místo
Web čte každý údaj z jednoho souboru – zapiš ho tam, ne jinam (ne „pro jistotu“ i do profilu):
- alergie a nežádoucí účinky léků → `alergie.json` (profilová pole `alergie` / `nezadouci_ucinky_leku` jen jako
  dočasná poznámka, než se rozepíšou; karta pacienta bere `alergie.json`);
- operace, úrazy, implantáty → `zakroky.json`; váha, tlak, pas, výška → `mereni.json`; výsledky → `laborator.json`;
- hotová prohlídka / očkování → `plan.json` (`stav: hotovo`) a `ockovani.json`.
Typy měření, které web kreslí: `vaha`, `tlak`, `tep`, `pas`, `vyska`, `kroky`, `beh_rychlost`, `vstavani_zidle`,
`stoj_jedna_noha`, `stisk`, `glykemie`, `spanek_hodin`; jiné (z vyšetření) smějí být, web je jen nekreslí. Výčty
(`plneni` ano/castecne/ne, `stav`, `typ`…) hlídá `kontrola.py`. Laboratorní výsledek a zpráva se propojují z výsledku
(`laborator.zprava` = id zprávy); seznam `zpravy.laborator[]` se nepíše.

Laboratoř: `hodnota` číslo, nebo text u kvalitativních výsledků („negativní“, „pozitivní“) – ty jednotku nemají.
Číselná hodnota jednotku mít musí: bezrozměrná (pH, index) → „bez jednotky“, ve zprávě chybí → „neuvedeno“.
Chybějící meze `null`. Měření z ordinace (TK, váha, spirometrie) patří do `mereni.json`, ne do laboratoře.

Doplňky: `slozky[]` + `slozky_na` (např. „1 tobolka“) – množství na jednotku z etikety; denní dávku dopočítej
z `davkovani`. Složení z webu (e-shop, výrobce) jen s poznámkou odkud – vlastní etiketa má přednost.
Užívané léky/doplňky dále (zobrazuje web):
- `kdy[]` (sloty) + `rozvrh` `{jak, proc, druh, zdroje[]}` – kdy a jak brát (s jídlem, nalačno, odstup) a proč;
  co nestojí na zdroji, má `druh: "uvaha"` a v `proc` to řekni.
- `hodnoceni` `{verdikt, text, druh, zdroje[], datum, plusy[], minusy[]}` – verdikt z revize: `ponechat` / `k zvážení` /
  `v zimě nízká dávka` / `podle ryb` / `příště nízká dávka` / `neškodí` (měkce – rozhoduje uživatel); text 1–3 věty;
  plusy a minusy po 1–3 krátkých bodech, každý se zdrojem v závorce, bez zdroje „(úvaha AI)“. Vždy obojí.
- `interakce_leky` (text) + `interakce_zdroje[]` – s jakými léky se může tlouct (pro případ, že je uživatel dostane).
- `interakce_aktualni` (text, volitelné) – střet s lékem, který uživatel **opravdu bere** (co hrozí a co dělat, se zdrojem
  v `interakce_zdroje`); web pak u přípravku ukáže „pozor: interakce“. Bez střetu pole nevyplňuj.
Doporučení (`doporuceni.json`): `souhrn` = 1–2 věty pro přehled, `text` = podrobnosti.

Sloty `kdy`: `nalacno`, `snidane`, `obed`, `vecere`, `pred_spanim`, `dle_potreby`.
Oddělení (`oddeleni`, `obor`): `prakticky`, `zubni`, `interna`, `kardiologie`, `urologie`, `gynekologie`, `dermatologie`,
`ortopedie`, `neurologie`, `ocni`, `orl`, `gastroenterologie`, `endokrinologie`, `diabetologie`, `psychiatrie`,
`psychologie`, `radiologie`, `laborator`, `chirurgie`, `onkologie`, `alergologie`, `plicni`, `nefrologie`,
`revmatologie`, `rehabilitace`, `vyziva`, `pohotovost`, `angiologie`, `algeziologie` (ambulance bolesti), `jine`.
Přehled vykázané péče od pojišťovny: `oddeleni: "jine"`, `typ: "vypis_pojistovny"`, originál v `dokumenty/doklady/`. Nové přidej sem i do `kontrola.py` (`ODDELENI`).

## Příklady
Doplněk:
```json
{"id": "d3_k2_kapky", "typ": "doplnek", "nazev": "Značka D3+K2 kapky", "davkovani": "4 kapky", "kdy": ["snidane"],
 "od": "2025-10", "stav": "uziva", "duvod": "zima, vitamin D 48 nmol/l",
 "slozky": [{"latka": "vitamin D3", "mnozstvi": 2000, "jednotka": "IU"}, {"latka": "vitamin K2 MK-7", "mnozstvi": 100, "jednotka": "ug"}],
 "puvod": "doklad", "zdroj_id": "dokumenty/etikety/d3_k2.jpg", "zjisteno": "2026-11-28"}
```
Laboratorní hodnota:
```json
{"id": "2026-11-03_psa", "datum": "2026-11-03", "parametr": "PSA", "hodnota": 1.8, "jednotka": "ug/l",
 "ref_od": 0, "ref_do": 4.0, "priznak": "", "nalacno": true, "laborator": "Synlab", "zprava": "2026-11-03_urologie_kontrola",
 "puvod": "zprava", "zdroj_id": "2026-11-03_urologie_kontrola"}
```
Zpráva:
```json
{"id": "2026-11-03_urologie_kontrola", "datum": "2026-11-03", "oddeleni": "urologie", "typ": "ambulantni",
 "lekar": "urolog_novak", "soubor": "dokumenty/2026/2026-11-03_urologie_kontrola.pdf",
 "prepis": "prepisy/2026-11-03_urologie_kontrola.md", "diagnozy": ["N40"],
 "shrnuti": "Prostata mírně zvětšená, PSA v normě. Kontrola za rok.",
 "doporuceni_lekare": ["kontrola za 12 měsíců s PSA"], "laborator": ["2026-11-03_psa"], "stav": "zpracovano"}
```
Doporučení skillu:
```json
{"id": "2026-11-28_vitamin_d_zima", "datum": "2026-11-28", "tema": "doplňky", "druh": "lekar",
 "text": "Hladina vitaminu D je pod doporučeným rozmezím; zvážit s lékařem kontrolu po 3 měsících suplementace.",
 "zdroje": ["ods_vitamin_d"], "otazky": ["Mám vitamin D přeměřit na jaře?"], "stav": "aktivni"}
```
