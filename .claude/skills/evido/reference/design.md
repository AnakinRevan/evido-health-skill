# Design webu

Web se řídí systémem **Microsoft Fluent 2**: https://fluent2.microsoft.design/ – **když něco není jisté (velikost,
zaoblení, chování prvku, text tlačítka), nejdřív se podívej tam** (stránky Layout, Typography, Color, Shapes, Elevation,
Accessibility, Motion a Components → Web). Teprve když tam odpověď není, rozhodni sám a zapiš to sem.

Evido si nechává **vlastní značku**: logo, zelenou barvu (`--accent`), písma IBM Plex Sans / Space Grotesk / Plex Mono
(Fluent výslovně počítá s vlastní značkou produktu; náhradní písmo je Segoe UI).

## Pravidla (Fluent 2, ověřeno 2026-12-03)
- **Mezery** po 4 px: 2, 4, 6, 8, 10, 12, 16, 20, 24, 28, 32, 36, 40, 48 (2/6/10 jen u ikon).
- **Zaoblení:** 2 px (malé štítky), 4 px (tlačítka, bubliny, rozbalovací seznamy), 8 px (velká tlačítka, řádky), 12 px
  (karty a panely `--r`, vyskakovací nabídky), kulaté (štítky „pill“, avatary). Jiné hodnoty nepoužívat.
- **Písmo:** typová řada 12 / 14 / 16 / 20 / 24 / 28 / 32 px (`.75` / `.875` / `1` / `1.25` / `1.5` / `1.75` / `2rem`);
  žádné mezivelikosti.
- **Velikost písmen:** jen jako ve větě („Mýty a fakta“) – **nikdy verzálky** (`text-transform: uppercase`).
- **Stíny:** `--shadow` (shadow4) karty a panely; `--shadow8` bubliny a nabídky.
- **Kontrast:** text aspoň 4,5 : 1, velký text (od 24 px, nebo 18,5 px tučně) a ikony aspoň 3 : 1 – ověř v obou režimech.
- **Dotykové cíle** aspoň 44 × 44 px (pravidlo `pointer:coarse` na konci CSS ve `web.py`). Výjimka jen odkazy uvnitř
  věty (vč. pojmů `.term`); malý prvek může mít větší klikací plochu přes `::after` (lupa v hlavičce).
- **Barevný text na světlém podkladu** (štítky `.chip`) míchej s `--ink` (`color-mix(... 85%, var(--ink))`), ať projde
  4,5 : 1 v obou režimech; žádné napevno zadané barvy v `style=""` (rozbijí tmavý režim).
- **Bubliny** (`.term`): jen doplňující informace, ne nezbytné; ukázat při najetí i fokusu, 4 px od prvku, celé v okně.
- **Barvy stavu** (zelená / oranžová / červená) jen pro význam, nikdy jako ozdoba; vždy spolu s textem.
- **Tlačítka:** jedno hlavní (plné) na stránku; text = sloveso, bez tečky; „Zavřít“, ne „OK“. Akce, která se opakuje
  u každé položky seznamu (např. „Přidat do kalendáře“), je tichá (Fluent subtle: bez rámečku a pozadí, barva odkazu).
- **Tlačítka v dialogu** (Fluent 2 Dialog/Button): akce dole **vpravo vedle sebe, hlavní první** (vlevo ze skupiny),
  nejvýš 3; stavový text („Prohlédněte všechny strany (1 ze 2)“) a tichá akce („Upravit v jiném programu“) vlevo.
  Název odpovídá titulku dialogu, 1–2 slova, nejlépe jedno sloveso („Schválit“, „Přeskočit“, „Dočernit“), ne věta
  („Vypadá to dobře, zpracuj“). V krocích „Další“ / „Předchozí“ (ne Pokračovat / Zpět); výjimka z „hlavní první“: „Předchozí“ stojí vlevo od
  „Další“ (směr). Průvodce přes víc položek (víc zpráv ke kontrole) končí jedním potvrzením („Schválit vše“, když jsou
  všechny vynechané „Dokončit“); vynechání položky = zaškrtávátko vlevo dole, ne další tlačítko. Křížek vpravo nahoře jen
  tehdy, když dialog nemá „Zrušit“ – nebo dělá něco jiného (u kontroly začernění: zavřít a rozhodnout později).
- **Zašednout, nebo skrýt:** zašedlé tlačítko = akce v tomhle dialogu dává smysl, jen teď nejde (Schválit před
  prohlédnutím všech stran, Předchozí na první straně) – **vždy s popiskem proč** (`title`, u hlavní akce i text
  vedle). Skrýt = akce tu nedává smysl vůbec (Předchozí / Další u jednostránkové zprávy, Dočernit textem u fotky
  s výběrem zakrytí). Zašedlé tlačítko vypadá zašedle (`:disabled` i `aria-disabled` → průhlednost 50 %, bez hoveru).
- **Data v seznamech** běžným písmem, polotučně, se stejně širokými číslicemi (`tabular-nums`); k datu patří i štítek
  („za 4 dny“) a druh položky. Stejné datum u všech položek napsat jednou nad seznam, ne u každé.
- **Vedle sebe jen rovnocenné bloky podobné délky**; jinak pod sebe. Stránka je vždy proměnlivě široká a text v seznamech se roztahuje do celé šířky panelu (autor nechce uměle zúžené řádky).
- **Rozložení od 901 px:** okraj 12 px, menu jako samostatná karta (radius 16 px), mezera 12 px, obsah v kartě
  (radius 16 px) až k pravému okraji monitoru; pozadí za kartami `--bg-out`. Obsah v kartě do 1600 px vyplní šířku,
  na širším monitoru se vycentruje. Posouvá se jen obsah karty (rohy zůstávají), posuvník bez šipek, viditelný jen
  při myši nad oblastí. Nadpis stránky v úrovni loga, neplovoucí. Do 900 px platí horní lišta a obsah bez karty.
- **Telefon (nainstalovaná aplikace):** systémové lišty v barvě lišt webu (`theme-color` světlý/tmavý, řídí se i ruční
  volbou režimu). Úvodní obrazovka systému tmavá (`#131e1d`, manifest neumí dvě barvy).
  **Žádný vlastní splash** – plynule na systémovou obrazovku s ikonou navázat nejde (jiná velikost a poloha), dvě úvodní
  obrazovky za sebou působí kostrbatě (rozhodnutí autora 2026-12-16). Po systémové obrazovce rovnou obsah nebo zámek.
  Nepoužívat: `document.referrer` (web posílá `Referrer-Policy: no-referrer` → každý přechod vypadá jako spuštění)
  ani příznak „už proběhlo“ v `sessionStorage` (Chrome ho v aplikaci drží i po zavření → animace jen poprvé).
- **Přechod mezi stránkami bez načítání** (`JS_NAV` ve `web.py`): Chrome v nainstalované aplikaci ukazuje nahoře při
  každém načtení stránky svou vodorovnou čáru a z webu ji vypnout nejde. Proto se odkaz na stránku ve stejné složce
  stáhne na pozadí (už při dotyku nebo najetí myší) a vymění se jen obsah, menu a spodní lišta; adresa, Zpět a tisk
  fungují dál. Skript, který na stránce něco připravuje po načtení, musí poslouchat i událost `evido-nova` (jinak
  po přechodu nefunguje); skripty uvnitř `<main>` se spouštějí znovu samy. Při jakékoli chybě (soubor z disku,
  vypršelé přihlášení) se stránka načte postaru. Kontrola: po přechodu musí každá stránka vypadat jako po načtení.
- **Simulace** (`simulace.html` v kódu, na webu `/simulations`, dřív „Hřiště“ a „Co kdyby“; ve spodní liště místo Karty pacienta – ta je v menu pod Mými záznamy): interaktivní
  nástroje nad daty uživatele, aby je bylo vidět a chtělo se s nimi hrát. Na Přehledu lákací karta s háčkem z dat
  (např. „pas 1 cm pod hranicí“), ne obecná výzva. Hra = zvědavost a zkoumání: **žádné body za zapisování, série dnů,
  žebříčky ani výčitky** (u zdraví vedou ke stresu a šizení; Evido nepřipomíná bez přání). Každý nástroj počítá
  z ověřeného postupu a říká, že jde o odhad. Plánované: Pravda, nebo mýtus? (z Ověřených tvrzení), Týden pohybu (WHO),
  Kroužky prevence.
- **Rozcestník simulací** (`rozcestnik_simulaci`, varianta A návrhu týmu 2026-12): žádná řada záložek. Doporučená karta
  má štítek se žárovkou „Začněte tady“ (důvod v `title` a pro čtečku; velký blok nad skupinami odebrán 2026-12-23 – opakoval kartu), vybraná z dat funkcí `zacni_tady()` – **stejné pořadí jako lákací karta na Přehledu** (kuřák → Kouření,
  tlak ≥ 140 → Srdce a tlak, pas nad hranicí FINDRISC nebo do 5 cm pod ní → Cukrovka, kroky < 7 000, alkohol > 100 g
  týdně, sezení ≥ 8 h, jinak Cukrovka → Srdce → Kroky → Sezení; s větou, že pořadí neříká, co pomůže nejvíc),
  pod ní 3 skupiny karet: **Srdce a metabolismus** (Kouření jen kuřákům a první, Srdce a tlak, Cukrovka) · **Pohyb**
  (Kroky, Posilování, Sezení a obrazovka, Kondice jen běžcům – `bezec()`) · **Jídlo a pití** (Jídlo, Slazené nápoje,
  Alkohol – tři karty). Čip na kartě převezme výsledek z panelu (výchozí hodnoty z dat), bez dat „bez dat“ – nikdy výsledek
  z výchozích hodnot, které nejsou uživatelovy. Klik otevře pohled: **hlavička stránky zůstává stejná** (titulek, podtitulek, poloha i výška – nic neposkočí), k titulku se jen připíše „› <skupina>“ (Fluent 2 Breadcrumb): „Simulace“ se změní v šedý odkaz `#` zpět na rozcestník (při najetí podbarvený), skupina = poslední položka, na telefonu zkrácená třemi tečkami (výška se nemění). Odmítnuto: šipka zpět, drobečky jako samostatný řádek pod hlavičkou (mezera) a výměna hlavičky za drobečky (skákalo). **Stejné drobečky jinde** (`drobky(rodič, url, název)` / `hlava(…, rodic=(název, url))`): Zprávy › obor, Zdroje › zdroj, Hry › hra – žádné odkazy „← Všechny…“ navíc; ve hře zůstává jen křížek jako ovládání hry. Všechny `h1` mají výšku řádku 1,2 na všech šířkách (jinak titulek při přechodu z rozcestníku na detail poskočí); odkaz rodiče šedý, nikdy podtržený. Tlačítko Vytisknout má místo vždy, viditelné jen na detailu, a stojí v řádku s titulkem (nezalamuje se – neviditelné by jinak dělalo prázdný řádek); pod 1200 px jen ikona 44×44 s popiskem pro čtečky; tisk jen na počítači – do 900 px (telefon, tablet) skryté; třetí úroveň neukazovat – je vybraná v přepínači; v tisku `.sh-tisk` „Simulace – skupina – simulace“; titulek okna „<simulace> – Simulace · Evido“ + segmentový přepínač simulací
  skupiny (zalomí se, nikdy vodorovný posun). Sloučené pohledy = víc panelů pod sebou (nic ze zdrojů nemizí): Srdce
  a tlak (`sim-srdce` + `sim-tlak`), Sezení a obrazovka, Jídlo a pití (nápoje první). Hash `#id` simulace i staré kotvy
  panelů (`#tlak`, `#obrazovka`, `#napoje`) otevřou správný pohled a posunou na panel; panely mají id `sim-…`, pohledy `v-…`.
- **Srdce a tlak:** Tlak pod Srdcem posílá změnu horního tlaku (událost `ev-tlak`) do SCORE2 / LIFE-CVD2 („148 → 134 mmHg“
  u posuvníku); čipy Ettehad se tam neukazují (přínos tlaku by se počítal dvakrát) – místo nich zrcadlo výsledku Srdce
  (`ev-srdce`). Bez SCORE2 (výluka) zůstává Tlak s čipy Ettehad. Hlavní výsledek = řádek **Teď → Se změnami** nad stupnicí
  (absolutní riziko v %; pod 40 let celoživotní do 80 let z LIFE-CVD2; od 40 let stejný řádek i v části Celoživotní riziko) a jedna věta, co číslo znamená (odhad modelu,
  ne jistota). Proč je pod 40 let jen celoživotní riziko, vysvětluje okno Jak to funguje, ne text pod číslem (výsledek = jen čísla). Stužka „Léta bez infarktu a mrtvice“ jen z mediánu LIFE-CVD2 (bez cukrovky).
- **„100 lidí jako vy“ = jeden řádek Teď → Se změnami** (`sto_box(hl)` + JS `sto(el, n, n0, f, u, jv)`, Srdce a cévy
  i Cukrovka): „Teď 3,9 % → Se změnami 3,5 %“ + štítek vpravo „o 0,4 méně“ (zelený) / „o 0,4 víc“ (červený) / „beze
  změny“ (šedý); jiný věk = šedý „jiný věk“ (nesrovnává se), chybí výchozí hodnota = Teď „—“. Teď menší a šedé, Se změnami
  je u Srdce **hlavní číslo panelu** (`sto_box(True)` → `.kr-big`, hned pod nadpisem, žádné další velké číslo ani čip
  změny vedle něj). Rozvržení je vždy stejné, nic se neobjevuje ani neschovává. Jedno číslo = jeden formát: za 10 let
  % s desetinou, celoživotní celá %, Cukrovka „ze 100“; štítek se počítá ze zobrazených čísel. Pod řádkem jedna věta
  „Tolik lidí ze 100 s vašimi hodnotami …“ bez čísla. Odmítnuto: velké číslo + rámeček Teď / Se změnami pod ním (totéž
  číslo 3× a dvakrát jinak zaokrouhlené – zrušeno 2026-12-23), schovávat řádek Se změnami bez změny (skákající
  rozvržení), mřížka srdíček a pruh ze 100 dílků (špatně se četly), přepínač Teď / Se změnami. Štítek změny „o X méně / víc“ se neukazuje (čísla vedle sebe říkají totéž) – je jen pro čtečku (`.sr`) a pro zrcadlo v panelu Krevní tlak; směr nese barva čísla Se změnami (lepší ok, horší bad), vidět zůstává jen šedý štítek „jiný věk“. Pod 40 let blok Riziko za 10 let zůstává (štítek „od 40 let“, čísla „—“, bez značky na stupnici, věta „počítá se od 40 let“) a celoživotní riziko je vždy **nad ním** (pořadí: Celoživotní riziko → Riziko za 10 let → Léta bez infarktu; rozhodnutí autora 2026-12-23 – celoživotní platí v každém věku) – při posunu věku přes 40 se nic neobjevuje ani nemizí. Body Cukrovky v oblouku
  mají štítek vždy („−4 proti výchozímu“ / šedý „beze změny“).
- **Výsledek simulace má vždy stejnou stavbu** (sjednoceno 2026-12-23): nadpis + štítek pásma, velké číslo, vodorovná
  **stupnice** s pásmy (`stupnice()` / třídy `tl-sk`: kolečko = nastaveno, svislá čárka = výchozí hodnota z dat), věta
  a případně Teď / Se změnami nebo dvě čísla vedle sebe (Kouření: nekuřáci × kuřáci, kolik ze 100 se dožije 79 let – stejný řádek čísel `.tz` bez šipky a štítku, žádný rámeček).
  **Žádné ilustrace** – srdíčka, postavičky, police skleniček (Alkohol), odměrná sklenice (Slazené nápoje), 100 teček
  (Kouření): zdobí, ale číst se z nich nedá a každá simulace by vypadala jinak. Čísla i stupnice kreslí jen hodnoty
  panelu nebo zdrojované konstanty; nic jen barvou (vždy i text nebo číslo). Odmítnuto bez ověřeného zdroje: kostky
  cukru, km u kroků, věk srdce.
  Jídlo nemá bílkoviny – cíl bílkovin je jen ve Stravě → Kolik jíst; Jídlo na ni odkazuje („Kolik energie a bílkovin
  potřebujete vy →“). Otevřené (samostatný krok): porce místo gramů v Jídle,
  volné cukry ze slazených nápojů přičíst do cukrů v Jídle.
- **Kroky** (`simulator_kroky`): křivka rizika úmrtí podle kroků (Paluch 2022 – body jsou mediány čtyř skupin, mezi nimi
  jen spojnice; plató od 8–10 tis. pod 60 let, 6–8 tis. nad 60), „odemčené“ přínosy od 7 000 kroků (Ding 2025),
  minuty chůze ~100 kroků/min (Tudor-Locke 2018). Bez kroků v datech start na 5 000 se štítkem „výchozí“, ne „dnes“.
  Přínosy se odemykají po stupních (`KROKY_PRINOSY`: každý stupeň = počet kroků a % ze studie; Ding 2025, Banach 2023,
  del Pozo Cruz 2022), ne jedním skokem – vždy je vidět „další přínos za N kroků“. Mezistupně si nevymýšlej (žádná
  interpolace): jen čísla, která studie uvádí. Kroky z telefonu (`mereni` typ `kroky`, průměr za měsíc) jsou podhodnocené,
  pokud telefon není stále u sebe – říct to u posuvníku.
- **Tlak** (`simulator_tlak`): start z posledního změřeného horního tlaku (s datem). Změny (hubnutí −1,05 mmHg/kg,
  méně soli, DASH, vytrvalostní pohyb) mají účinek podle výchozí kategorie ESC 2024 (u vysokého tlaku větší) – čísla
  z metaanalýz v `TLAK_UCINKY`, v okně „Jak to funguje“ tabulka „změna → účinek u vás → zdroj“. Přínos nižšího tlaku
  RR^(Δ/10) z Ettehad 2016. Poctivě říct: účinky se nemusí sečíst, přínosy jsou hlavně ze studií s léky. Plovoucí souhrn
  na telefonu sleduje celý panel (výsledky jsou i pod ovládáním).
- **Účinek platí jen pro lidi, na kterých se měřil.** U každého čísla ze studie zkontroluj, koho studie zkoumala
  (např. hubnutí a tlak = lidé s nadváhou), a ovládání podle toho omez nebo skryj (hubnutí jen při BMI ≥ 25 a nejvýš
  do BMI 25). Simulátor nesmí „odměňovat“ změnu, kterou by lékař nedoporučil.
- **Kondice** (`simulator_kondice`): rychlost běžného běhu ≈ kondice v MET (Kodama 2009: 1 MET ≈ 1 km/h; RR úmrtí 0,87, KV 0,85
  na MET; pod 7,9 MET výrazně vyšší riziko), trénink +4,9 / +5,5 ml/kg/min (Milanović 2015; 1 MET = 3,5 ml/kg/min). Start z
  posledního `mereni` typ `beh_rychlost` (km/h). Porovnává se s dneškem (relativně), protože běžné tempo není maximum.
  Přepínač km/h ↔ min/km (tempo) jen mění, co je hlavní číslo; volba v `localStorage` (`evKoJ`), reset ji nemění.
- **Sezení** (`simulator_sezeni`): mřížka 4×4 (sezení × pohyb) z Ekelund 2016 obr. 2A (HR odečtené z vektorového grafu,
  hodnoty z textu mají přednost); dvě segmentová tlačítka a klikací buňky dělají totéž. Nejaktivnější řádek nahoře.
  Popisky os v mřížce („Sezení denně →“, „Pohyb ↓“), buňky s `aria-label` (řádek, sloupec, hodnota). Na mobilu (≤ 640 px)
  krátké popisky (`.sz-d` / `.sz-k`: „< 4 h“, „8 h +“, „60 +“), buňky `nowrap`.
- **„Úmrtí“:** štítek „úmrtí na jakoukoli nemoc“ (laik „ze všech příčin“ nechápal – myslel na úrazy); v „Jak to funguje“
  oddíl „Co znamená úmrtí“ (jde o nemoci; přesně vzato i úrazy, ale ty čísla skoro nemění).
- **Graf kroků:** klesající křivka rizika s puntíkem, který jede s posuvníkem; tečky = skupiny ze studie; svislý popisek osy
  bez popisku osy (popisek „Riziko úmrtí“ je nad číslem), bez procent na ose a bez textů v grafu. Kreslí se v pixelech podle šířky (ResizeObserver), popisky 12 px.
  Odmítnuto: stoupající osa „o kolik nižší riziko“ (nepřehledná), sloupce skupin (prozradí výsledek předem), jeden pruh.
- **Jedna stavba všech simulací:** vlevo `.ck-lev` (na počítači `sticky`) = `.ck-vysl`, **zarovnaná vlevo** (střed nečitelný:
  dvě osy zarovnání, nerovné řádky): hlavička `.ck-hl` (název `.ck-pop` 16 px tučně vlevo, štítek stavu vpravo – neposouvá
  řádky) → velké číslo 32 px (štítek změny `.ck-d` na jeho řádku vpravo, u cukrovky uvnitř oblouku) → věta 16 px šedá bez
  „nižší/vyšší“ (znaménko je u čísla) → graf / škála / mřížka přes celou šířku. Bez inline okrajů. Vpravo `.ck-ovl` = ovládání
  a `.ck-pri` „Co by to znamenalo“ (čipy `kr-odem`, ikona podle stavu ✓ / ↑, `CIP_IKONY`) **v kratším sloupci**: u Tlaku
  a Kondice vlevo pod výsledkem (vpravo je hodně ovládání), u Kroků vpravo pod posuvníkem (vlevo je vysoký graf). Na mobilu
  vždy výsledek → ovládání → přínosy (`display:contents` + `order`).
  Plovoucí souhrn `.ck-mini` mají všechny (`mini_souhrn`).
- **Velikost zobrazení** (prohlížeč zprávy i kontrola začernění, stejně): − | Menu button | +. Tlačítko v klidu ukazuje
  název režimu („Přizpůsobit“, „Šířka“), procento jen po −/+ nebo pevné volbě; pevná šířka (112 px), aby −/+ neskákaly.
  Nabídka `menuitemradio` s fajfkou: Přizpůsobit oknu · Přizpůsobit šířce | 50 % · 100 % (skutečná velikost) · 200 %.
  −/+ po ×1,25 (10–400 %) se zastávkami „přizpůsobit“ a 100 %; klávesy +/−, 0 = přizpůsobit oknu, 1 = 100 %;
  Esc zavře jen nabídku.
- **Segmentová tlačítka:** vybrané = `--accent-soft` + vnitřní okraj 2 px `--accent` (kontrast stavu ≥ 3 : 1 i v tmavém režimu).
  Pořadí vždy „Ne | Ano“. Původ výchozích hodnot vždy na jednom místě: `puvod()` pod nadpisem panelu („Z vašich dat: …“ / „Není v datech: … – nastaven světový průměr“), nic u popisků ovládacích prvků; podrobnosti do dialogu.
- **Údaje k výchozí hodnotě** („podle telefonu průměrně…“, „Váš běh…“) a vysvětlivky nepatří pod ovládání, ale do „Jak to funguje“.
- **Záložky celé stránky** (`zalozky_stranky`, Tělo a Strava): obsah se vymění jako nová stránka – když lišta záložek
  odjela nahoru, posune se pod horní lištu (bez plynulého posunu); šipky, Home/End, hash `#id` záložky i prvku uvnitř.
  Strava (soubor `jidelnicek.html`): Zásady (výchozí; cíl + zásady) · Kolik jíst (kalkulačka + „Zásady a váš cíl“).
  Vzorový týden jídel web zatím nemá (odebrán – příliš komplikací). Varování k lékům a pruh „Zásady jsou sestavené pro …“
  jsou nad záložkami. Web zásady nepočítá: kalkulačka začne na uloženém `nastaveni` a při jiném výběru nabídne řádek
  „Zkopírovat pro Claude“ (bez zásad výzvu je sestavit); nabídka je poslední blok záložky, aby její objevení nic neposunulo.
- **Záložky na mobilu:** lišta se posouvá; přechod do ztracena na okraji (`.fl` / `.fr`), vybraná záložka se doroluje do pohledu.
- **Bez zbytečných řádků pod ovládáním:** žádné „Zapněte změnu…“ nebo „Další přínos za N kroků“ – text, který se mění
  s posuvníkem, posouvá obsah (skáče). Stav je vidět na čipech.
- **Posuvník BMI u tlaku** (s váhou v závorce, oběma směry – cílem je naučit, jak váha působí): hubnutí při nadváze
  −1,05 mmHg/kg (Neter 2003, RCT, nejvýš 15 kg), jinak +1,65 mmHg na 1 SD BMI = 4,83 (Lyall 2017, MR; `TLAK_BMI_MR`).
  Účinek hubnutí jen neotáčej na přibírání – vyšlo by to přehnaně (BMI 35 → +38 mmHg); pro opačný směr hledej vlastní zdroj.
- **Simulátor „Co kdyby…“** (stránka Co kdyby, panel `#sim-cukrovka`, `simulator_findrisc` ve `web.py`): počítá FINDRISC v prohlížeči z posledního
  hodnocení (body za věci, které změnit nejdou) a poslední váhy, pasu, výšky a věku. Velké číslo nejvýš 32 px (typová
  řada) – raději menší oblouk. Pas jde s váhou podle studií (muži 1 cm/kg – FFIT 2014, ženy 0,8 –
  STEP 5 2022; `PAS_NA_KG`), bez změny váhy posun nejvýš ±5 cm (pohyb zmenší pas i bez hubnutí – Ross 2000, IAS/ICCR
  2020), aby nevznikly nesmyslné kombinace. Každé číslo v simulátoru musí mít zdroj a být u něj vidět – žádné „hrubé odhady“. Texty pro JS jsou ve skryté šabloně v HTML (přeloží je `preklad.py`); věty skládej tak, aby
  pořadí úseků sedělo i v angličtině (překládá se po úsecích mezi značkami). Číslo + podstatné jméno skloňuj (1 člověk, 2–4 lidé, 5+ lidí) – varianty jako šablony. Na telefonu plovoucí souhrn nad spodní
  lištou, když velký výsledek odjede z obrazovky. Vysvětlivky, pásma a zdroje patří do okna „Jak to funguje“ (dialog `ck-dlg`),
  ne pod ovládací prvky – nástroj má zůstat sevřený; u ovládání nanejvýš krátké „není v datech“.
- **Posilování** (`simulator_posilovani`, Momma 2022 Obr. 4): křivka tvaru J jen do 130 min, nad tím šedá zóna
  „nejasné“ (nic se nepočítá – ne „škodí“); čára „bez posilování“ jako srovnání. Kombinace s vytrvalostním pohybem jako
  tabulka čtyř skupin s „← vy“ (ne součet účinků). Štítek „velmi nízká jistota“ u výsledku; žádné absolutní riziko.
- **Linka tepu** všude stejně silná: 3 px (`vector-effect:non-scaling-stroke`), na webu, v telefonu i v animaci.
- **Spodní lišta v telefonu:** pět stejně širokých záložek (mřížka 5 × 1fr), popisky beze změny. Na stránce, která v liště
  není, je zvýrazněné „Menu“ (lišta vždy ukazuje, kde jsem) – autor potvrdil, nechat.
- **Posouvání v nainstalované aplikaci (telefon):** posouvá se jen obsah mezi horní a spodní lištou, aby systémový
  posuvník nešel přes lišty (`@media (display-mode:standalone) and (max-width:900px)`). V prohlížeči se posouvá celá
  stránka (schovává se adresní řádek). Posuvník v telefonu nestylovat ani neskrývat – Android ho ukáže jen při posouvání.
  Playwright `display-mode` neemuluje – ověřit vložením stejných pravidel bez podmínky.
- **Posouvání uvnitř stránky (rozhodnutí autora 2026-12-26):** každá oblast, která se posouvá uvnitř rámečku (okna,
  seznam míst na mapě, panel místa v mobilu, široké tabulky, menu na nízkém okně, vodorovné pásy karet a záložek, okna
  ve hrách), má **nápovědu, že pokračuje: vyblednutí okraje** tím směrem, kam je co posouvat; na konci zmizí. Celou
  stránku ani krátký našeptávač ne. Jedno řešení pro všechny: seznamy selektorů `EV_POSUVNE` / `EV_FADE`, CSS `CSS_EVF`
  a skript `JS_EVF` ve `web.py` – nové posuvné místo se jen přidá do seznamu. Vyblednutí je **překryv v barvě podkladu**
  (lepivé `::before/::after` s nulovým vlivem na rozměry), **ne maska** – maska schová i okraj, zaoblení a stín.
  `overscroll-behavior:contain` jen přes třídu `evf-s` (oblast má co posouvat) – napevno v CSS by kolečko nad krátkým
  seznamem neposunulo ani stránku.
  Bez animace při `prefers-reduced-motion`, při tisku skryté. CSS uvnitř Python řetězců s `"`: `content:''`.
- **Posuvníky:** vnitřní posuvné oblasti mají **stejný posuvník jako obsah stránky** (Fluent: 12 px, bez šipek,
  průhledná dráha; funkce `_posuvnik`). Palec je vidět **vždy jen u jedné oblasti – té pod myší, kterou by kolečko
  posunulo** (nejbližší, která má kam posouvat), ne u všech nadřazených najednou. Pásy se skrytým posuvníkem (záložky, karty
  Objevujte) nechat skryté – nápovědou je vyblednutí. Výchozí posuvník Windows se šipkami nikde. Při focení posuvníky
  vidět: Playwright `ignore_default_args=["--hide-scrollbars"]`.
- **Nic navíc:** žádné počty v nadpisech, kde je seznam vidět celý; žádné štítky, které uživatel pozná z textu
  (druh úkolu); žádné souhrny, které jen opakují karty (denní rozvrh doplňků – stačí karty seřazené podle času užívání); v textech (souhrn revize, doporučení) nezmiňovat přípravky, které uživatel už nebere – patří jen do historie.
- **Co uživatel nemá, se nevypisuje:** žádné „žádný lék na předpis“, „0 …“ – prázdná skupina prostě chybí. Léky na
  předpis vždy před doplňky. Věta „Změny léků jen po dohodě s lékařem.“ jen tomu, kdo léky na předpis bere.
- **Souhrn revize doplňků = jedna až dvě věty, co z ní plyne** (např. jestli je některá dávka příliš vysoká); verdikty
  jednotlivých přípravků neopakovat – jsou u nich; co říct lékaři, patří do otázek v plánu.
- **Bez úředních pojmů v souhrnech:** ne „pod horními hranicemi EFSA“, ale „žádný doplněk neberete ve vyšší dávce,
  než je bezpečné“; vysvětlivky k pruhům a číslům celou větou, co znamenají pro uživatele.
- **Doplňky na stránce Doporučení:** stejné řádky jako na stránce Léky (název, dávka, verdikt, „Podrobnosti ›“ do
  stejného okna) – žádné karty s plusy a minusy vedle sebe.
- **Léky a doplňky:** jeden panel na skupinu (Léky na předpis, Doplňky) se svislou osou dne – jen časy, kdy se něco
  bere (prázdné skryté), bez určeného času na konci („Neurčeno“). Řádek = název, dávka · jak, verdikt, „Podrobnosti ›“.
  Revize doplňků patří do panelu Doplňky (datum v hlavičce, souhrn pod ní, zdroje sbalené dole), ne do vlastní tabulky.
- **Okno s podrobnostmi** (pravidla, aby bylo krátké): hlavička = název, pod ním dávka · kdy · jak, pak (šedě) proč
  to uživatel bere. Tělo v tomto pořadí a jen to, co přidává novou informaci: verdikt (+ druh výroku) a text → Pro /
  Proti (+ zelené, − červené) → složení denní dávky jen při víc látkách nebo s hranicí EFSA (jedna látka bez hranice
  = totéž co dávka) → „Proč v tuto dobu“ → zdroje sbalené. Údaje z obalu (výrobce, balení, „micronized“) do okna
  nepatří. Čísla dávek u názvu látky (sloupec max. ~420 px), ne na druhém okraji okna.
- **Filtry** (štítky nad seznamem) abecedně, „Vše“ první; řadit v prohlížeči (`localeCompare`), ať sedí i po překladu.
- **Dlouhé doplňující seznamy** v kartě (všechny hodnoty parametru) do dialogu (`dialog.dlg`, jako „Zprávy (N)“ u diagnóz),
  ne do rozbalení, které kartu natáhne.
- **Grafy:** první i poslední bod 14 px od okraje plochy (pásmo a mřížka jdou přes celou šířku).
- **Grafy mají vždy hranice** (pásmo normy nebo čáry, i jednostranné „od / do“) – ze zdroje (laboratoř, WHO, NICE…);
  bez ověřené hranice graf řekne, že norma chybí. Postava se hodnotí vždy oběma měřítky (BMI i pas/výška, jak radí NICE) – bez přepínače. Grafy se stejným časem (váha, pas) mají jeden přepínač období a společnou osu. Osa pokrývá celé zvolené období (od 1. 1. do dneška, u minulých let do 31. 12.) s pravidelnými značkami: roky, u krátkého období zkratky měsíců (jako Office / Apple Health) – ne popisky jen u měření.
- **Váha proti cíli** (`cil_vahy` ve `web.py`, čísla z `nastaveni` cíle ve stravě): graf je jen jeden – Tělo → Hodnoty
  (`#vaha`), s cílem začne rokem začátku cíle. Cíl = plná tmavá (barva textu) čára s popiskem „cíl X kg“, plán = přerušovaná šedá
  od začátku k cíli, udržení = pásmo ±2 kg s popiskem. Končí-li období letoškem a cíl má přijít později, osa
  pokračuje k datu cíle (nejvýš rok dopředu): budoucnost světlejším pozadím s popiskem „plán“ a čárou dneška, bod
  „cíl kolem …“; pod grafem legenda (textová obdoba čar) a stav jednou větou
  (MessageBar: ikona + tučná věta + čísla – barva není jediný nositel). Na stránce Strava jen věta stavu v pruhu
  „Zásady jsou sestavené pro …“ s odkazem „Graf váhy“ – druhý graf by jen opakoval Tělo.
- **Filtry seznamu** (Zprávy, Z výzkumu, Na návštěvu lékaře) – jedna komponenta `filtr_skupina` + `FILTR_JS` (`web.py`), nikdy vlastní:
  řada štítků (`.filtry`, `role=group`, `aria-pressed`), první „Vše“ s počtem, u každé možnosti počet; text jako ve větě
  (`velke()` – data mívají malá písmena). **Řazení:** malá pevná sada se známým významem (druh) = pevně z kódu; jinak podle
  počtu záznamů, při shodě abecedně v jazyce stránky (`localeCompare` – Python neumí č/ř/ž); víc než 8 možností → ty
  s jedním záznamem pod „Další (N)“. Přepínání pohledu nebo nastavení (Tělo/Seznam, záložky, Nastavení) nejsou filtry –
  zůstávají jako přepínač (`seg-ctl`) nebo záložky.
- **Boční menu:** každý název na jeden řádek ve všech jazycích (v angličtině zhruba do 21 znaků); po změně překladu zkontrolovat `/en/`. Zvýraznění položek (najetí myší, otevřená stránka) se nesmí dotýkat: průhledný okraj 2 px nahoře a dole s `background-clip:padding-box` – vizuální mezera 4 px (2 px bylo na displeji neviditelné) bez ztráty výšky (`gap` by menu na noteboocích 1366×768 rozjel do posouvání). Hledání v bočním menu má výšku 32 px (Fluent 2 pole „medium“) – každý pixel navíc ubírá položkám. Novinky a Mýty a fakta jsou jedna stránka Z výzkumu (`vyzkum.html` → `/research`) s filtry druh a téma (`?druh=tvrzeni|novinky`). Patička menu jsou jen ikony (Slovníček, Zdroje, Jak to funguje, Nastavení) s `title` a `aria-label`. Okno nižší než 740 px: nadpisy skupin jen jako dělicí čára, hledání jako lupa vedle loga – pod 700 px menší logo, okraje a ikony patičky bez rámečku – menu se vejde zhruba do výšky 620 px; níž se posouvá (položky pod 24 px nejdou kvůli WCAG 2.2).
- **List Na návštěvu lékaře** (`navsteva.html`, třída `.nv-list`; Karta pacienta má svou tabulku a nemění se): sekce pod sebou
  přes celou šířku, žádný levý sloupec popisků – nadpis sekce 20 px (mobil 18 px) nad obsahem, mezi sekcemi čára. Pořadí: Otázky ·
  Potíže · Léky a doplňky (podčásti Léky na předpis, Doplňky, Změny léků za ½ roku, ⚠ Kombinace se štítkem jako obor) · Výsledky
  mimo normu · Alergie · Poznámky; prázdná sekce chybí (Alergie a Poznámky vždy). Úrovně otázek: sekce 20 px → potíž 16 px
  polotučně → obor malý štítek 12 px s rámečkem → otázka s ☐. Potíže ve stejném pořadí jako na stránce Potíže (a stejně i skupiny
  otázek): název + „od X · trvání“ šedě, varovné příznaky s „ano“, nejvýš 5 údajů v pevném pořadí (Kde · Jaké to je · Síla ·
  Zhoršuje / Pomáhá · Co už zkoušel; bez nich krátký popis), Vývoj jen z `denik[].klicove` (bez označení první + poslední 3)
  a na obrazovce odkaz „Celý vývoj (N záznamů) na stránce Potíže →“. Otázky u potíže na stránce Potíže seskupuje stejná funkce
  (`otazky_obory`). Lékař má na návštěvu pár minut – zbytek popisu patří na stránku Potíže.
- **Karta potíže** (`pripad_karta`, stránka Potíže a příznaky): hlavička = název 20 px (mobil 18 px) + štítek stavu a naléhavosti
  + „od X · trvání“ (na mobilu pod názvem). Pod ní sekce se stejnou stavbou (`.pr-s`: nadpis 16 px polotučně, mezi sekcemi
  čára, prázdná sekce chybí) v pevném pořadí (rozhodnutí autora 2026-12-24 – nejdřív o co jde, pak vývoj, pak co dělat):
  [varovný příznak, který uživatel **má** = výrazný panel `.pr-pozor` úplně nahoře – bezpečnost má přednost] ·
  **Shrnutí** (věta popisu, kdy k lékaři a termín přehodnocení, `dl.kv` max. 5 údajů – Kde, Jaké to je, Síla, Zhoršuje,
  Pomáhá, Co už zkoušel, stejně jako list – zbytek pod „Další údaje (N)“, ostatní varovné příznaky sbalené „Varovné příznaky
  (N) – zatím žádný nemáte“) · **Vývoj** sbalený („N záznamů · od – do“; uvnitř osa chronologicky, klíčové body `klicove`
  plnou tečkou a tučně, víc než 8 záznamů → klíčové + poslední 3 a „Zobrazit celý vývoj (N)“) · Otázky pro lékaře
  (`otazky_obory`) · Co zkusit · Jak to dopadlo · Zprávy. Samostatná sekce „Co dělat teď“ zrušena (zdvojovala Shrnutí).
  Název je o úroveň výš než sekce (na listu Na návštěvu je potíž naopak pod sekcí „Potíže“, proto tam 16 px).
- **Tabulky údajů** (Fluent data table): běžné písmo, první sloupec (název údaje) jako polotučné záhlaví řádku, žádné tučné hodnoty ani barevné buňky; původ údaje jen jako štítek, a jen když mění význam (odhad). Na telefonu řádek: údaj vlevo, hodnota vpravo, pod nimi datum a poznámka.
- **Seznamy „popisek – hodnota“** (`dl.kv`, karta autora): řádky oddělené tenkou čarou (`--line`), 8 px nahoře i dole;
  na mobilu popisek nad hodnotou.
- **Sbalovací sekce** (`.sbal` – akordeon): celý řádek klikací, vpravo text („Podrobnosti“, „Zobrazit“) se šipkou;
  v titulku jen to nejdůležitější. Doplňující obsah (kdo tvrdí, seznam zdrojů) výchozí sbalený.
- **Telefon na prvním místě** (web se používá hlavně v mobilu): navrhuj nejdřív pro šířku 360 px, pak teprve pro
  počítač. Zlom pro telefon je **640 px** (Fluent small + medium = 320–639 px); blok „Telefon“ na konci CSS ve `web.py`.
  Na telefonu text **nikdy ve sloupci užším než ~60 % šířky**: datum, štítek a typ jdou nad text, tlačítka pod něj
  přes celou šířku; hlavička panelu (`.ph`) se zalomí; tabulky s víc sloupci mají třídu `stk` (na telefonu karta
  na řádek, popisky sloupců nad hodnotami). Na malé obrazovce méně údajů vedle sebe, víc nahoře (Fluent Layout → Resize, Reflow).
- **Pole hledání na stránce** (Laboratoř, historie léků, Slovníček, Z výzkumu, Hledat) přes `pole_hledani()` – stejný
  SearchBox jako v menu (lupa vlevo, křížek `.hl-x` jen s textem, 44 px). Stránka Hledat od 901 px pole v menu skryje
  (dvě pole nad sebou by mátla).
- **Hledání** (Fluent SearchBox): lupa vlevo v poli, křížek „Vymazat“ jen s textem, návrhy pod polem při psaní
  (nejdřív shody v názvu, max. 6 + „Všechny výsledky (N)“), Enter = stránka výsledků; žádné tlačítko „Hledat“. Na telefonu
  lupa v hlavičce → pole přes celou šířku se „Zrušit“.
- **Hlavička stránky vždy přes `hlava()`** s `h1` – i Na návštěvu lékaře, Karta pacienta a Strava. Tisk = `tisk_tl()`
  v řádku titulku (jako Simulace: pod 1200 px ikona, do 900 px skryté); titulek tištěného listu `.k-h1` je jen v tisku.
- **Akce u úkolu** (Přehled i Plán) = `uk_akce()`: tichá tlačítka „Mám hotovo“ a „Přidat do kalendáře“ v jednom řádku,
  `aria-label` s názvem úkolu.
- **Karta potíže – titulek:** štítek stavu vždy, naléhavost u otevřené (po lhůtě ji nahradí „čas k lékaři“), „od X ·
  trvání“; jediná řešená potíž je rozbalená. Tvar slovesa podle pohlaví z profilu, neuvedené neutrálně („Co už jste
  zkusili“) – nikdy „zkoušel(a)“.
- **Hry:** žádné přechody barev ani emoji – čárové ikony (`ikona()`) v jemném čtverci `--accent-soft` jako Simulace,
  karty `--surface`, šířka celé stránky (žádné `max-width`).
- **Graf váhy:** body stejné jako v Laboratoři (poslední plný a větší), původ údaje jen v `title`; popisek hodnoty nad
  bodem, při kolizi se sousedním bodem pod ním. Popisky jedné řady se stejným počtem desetin. Legenda štítků původu je
  pod tabulkou, kde štítky jsou (Životní styl), ne v hlavičce stránky.
- **MessageBar varování** `.pz` (globální CSS): panel Pozor na Přehledu i Kombinace léků – ikona „!“, nadpis `h2`,
  výchozí okraj panelu. Panel „Léky na předpis“ nemá u položek štítek „na předpis“.
- **Nízké okno** (telefon na šířku, zoom 200 %: do 900 px a výška do 500 px): horní lišta odjede s obsahem, spodní lišta
  jen ikony (popisky pro čtečku), mapa těla do výšky okna mezi lištami.
- **Bubliny pojmů** nad odkazem (pod ním jen bez místa nahoře), zavře je Esc. **Patička** na dotyku zvětšuje plochu
  odkazů přes `::after` (ne `min-height`, roztáhl by řádky). Kódy MKN drobně šedě písmem Mono, ne štítek. Nastavení:
  každý řádek mřížka popis | přepínač (telefon pod sebou). Meze laboratoře jednostranně „do X“ / „od X“. Na stránku vede
  „Název&nbsp;→“ a mezi odkazy „&nbsp;·“ (nezalomí se na začátek řádku). Počty v nadpisech `h2` nejsou; filtr bez
  záznamů (0) se nevypisuje.
- **Pohyb:** krátké přechody, respektovat „omezit animace“ (`prefers-reduced-motion`).

## Jednotná pravidla (aby web vypadal u každého uživatele stejně)
Platí pro všechny stránky; nový prvek je přebírá, ne vymýšlí vlastní.
- **Barvy štítků (`chip`) podle významu, ne podle stránky:**
  - `ok` zelená = jen „v pořádku“ (v normě, splňujete, zlepšení);
  - `accent` barva značky = původ nebo druh (Podle postupů, podloženo, nový postup), aktivní diagnóza, nadcházející termín (do 30 dní);
  - `warn` oranžová = zdraví chce pozornost (mimo normu, zatím ne / zčásti, prošlé, nepodložené tvrzení);
  - `bad` červená = jen vysoké riziko – **červený štítek nese slovo „vysoké“** („vysoké“, „vysoké riziko“, „velmi vysoké“ = `crit`);
    pásma rizika mají všude stejnou barvu: nízké `ok` → mírně zvýšené `mild` → střední / zvýšené `warn` → vysoké `bad` →
    velmi vysoké `crit` (FINDRISC, SCORE2, `UROVEN` na Zdravotních rizicích i štítky na kartách Simulace, které barvu
    přebírají z pásma simulace – nikdy vlastní barvu);
  - `susp` fialová = podezření;
  - `neutral` = informace (Probrat s lékařem, Úvaha AI, v plánu, zčásti u tvrzení).
- **Štítky jen z konstant** ve `web.py` (`DRUH`, `PLNENI`, `VERD`, `STAV`, `LAB_ZMENY`), ne ručně psaným `<span class="chip">`.
- **Slovník výsledků:** „v normě“, „mimo normu“, „pod normou“, „nad normou“, „norma X–Y“. „Referenční meze“
  jen ve vysvětlivkách. Mimo normu = příznak H/L, nebo hodnota mimo meze (web to sjednotí při načtení dat).
- **Data:** „3. 5. 2026“, měsíc „5/2026“, nikdy ISO (2026-05-03) v textu; desetinná čárka všude, i v „<0,1“.
  Za kolik: „za 3 dny“, „za 1 měsíc“, „před 2 měsíci“ – slovy, ne „1 m.“.
- **Odkazy:** na jinou stránku „Název →“; rozbalení na místě „Podrobnosti ›“; celý seznam „Všechny … (N)“.
- **Sbalovací prvky:** jeden vzhled `.sbal` (šipka vpravo); počet v titulku v závorce: „Zdroje (3)“. I obyčejný
  `details>summary` vypadá stejně (CSS ve `web.py`, blok „dávka C“): celý řádek klikací, šipka vpravo (dolů / otevřené
  nahoru), aspoň 24 px, na dotyku 44 px. Vlastní vzhled mají jen karta potíže, řádek rizika, den laboratoře, kalendář,
  „Zobrazit celý vývoj“ a „Další zprávy“ na mapě – nový rozbalovač žádný vlastní nevymýšlí.
- **Hledání v seznamu** (léky, laboratoř, Slovníček, Z výzkumu): stejná pravidla i zvýraznění jako **Hledání** níže
  (`JS_ZVYRAZNI`), bez ohledu na diakritiku a velikost písmen, pod polem počet „N výsledků“; shoda v nadpisu skupiny
  ukáže celou skupinu; v Z výzkumu se hledání kombinuje s filtry.
- **Tabulky na telefonu:** třída `stk` (karta na řádek, popisky nad hodnotami), první sloupec tučně.
- **Zlomy:** 640 px (telefon, `max-width:639px` / `min-width:640px`), 560 px (úzký telefon, tabulky) a 900 px (menu
  vedle obsahu). Jiné jen výjimečně pro jeden prvek, který se jinak nevejde (např. 374 px u nejmenších telefonů).
- **Přehled – panel Pozor** (`pozor_html`, Fluent 2 MessageBar warning: oranžové podbarvení, levý pruh, ikona „!“ +
  tučný nadpis „Pozor – proberte s lékařem“) nad „Jak na tom jste“, jen když je co hlásit: rizikové kombinace léků,
  kritické hodnoty z laboratoře, hodnoty „proberte s lékařem brzy“ (feritin u léku na ředění krve) a potíže po lhůtě.
  Každá položka = tučně co, věta proč, odkaz na detail („Léky →“). Stejné položky jdou na list Na návštěvu lékaře jako
  „Navrženo z vašich dat“. Dlaždice **Pohyb** z volného popisu v profilu: „z vaší odpovědi“ + citace + „potvrďte
  Claudovi minuty týdně“ (ne „neověřeno“); dlaždice **Kondice a pády** jen když je test kondice pod hranicí.
- **Potíž po lhůtě** (`pripad_po_lhute`: trvání delší než lhůta „déle než N…“ v `kdy_k_lekari`, nebo prošlé
  `prehodnotit_do`): štítek „čas k lékaři“ (`warn`) v hlavičce karty + věta „Je čas jít k lékaři“ nahoře, pozdější
  termín přehodnocení se nevypisuje a „Varovné příznaky – zatím žádný nemáte“ ztratí uklidňující dovětek; v Plánu nahoře
  řádek „teď · čas k lékaři“, na Přehledu v panelu Pozor.
- **Přehled na telefonu (pod 640 px):** pořadí Jak na tom jste → (Pozor) → Co máte udělat → Mapa → Objevujte →
  Nejdůležitější doporučení → Co se změnilo (obaly `display:contents` + `order`); na počítači je Pozor nad souhrnem.
  „Nejdůležitější doporučení“ je vždy (bez doporučení věta prázdného stavu). „Co se změnilo“: víc změn stejného druhu
  a stavu (nové / změněno) = jeden řádek „3 doporučení →“ na stránku druhu.
- **Prázdný stav dlaždice** jedna funkce `bez_dat(výzva)`: hodnota „bez údajů“ a šedý řádek, co říct Claudovi; dlaždice
  bez dat vede na stránku bez kotvy, která neexistuje (Laboratoř bez karty parametru). Očkování bez záznamu = „Očkování
  zatím nezapsaná“ (`OCK_PRAZDNE`, nezapsáno ≠ nemáte) – na Přehledu i v Prevenci, kde se panel bez hotových položek
  jmenuje „Očkování“, ne „Co máte hotové“. Souhrn počítá červené jako „k řešení s lékařem“. Karta „Poprvé tady?“ při
  méně než 3 dlaždicích s daty přidá 4 věty, co říct Claudovi, a že web (i v telefonu) je jen k prohlížení.
- **Přehled – horní řádek:** „Jak na tom jste“ (2/3) a „Objevujte“ (1/3) vedle sebe, když má obsah aspoň 800 px
  (container query `prtop` – měří obsah, ne okno, protože menu vedle bere místo); jinak pod sebou, a bez karet
  Objevujte je souhrn přes celou šířku. Jak na tom jste a Objevujte vedle sebe mají **zarovnané spodní hrany** (stejná výška; karty Objevujte se rozdělí o zbylé místo, odkaz karty je dole).
  Souhrn nahoře: pod nadpisem řádek počtů a tenký pruh z dílků (jeden na oblast) – **v textu i v pruhu pořadí
  v pořádku (zelená) → potřebuje pozornost (oranžová) → s vysokým rizikem (červená, jen když je) → bez aktuálních dat
  (šedá)**, stejně jako dlaždice pod ním; nula se nevypisuje. Počty jsou **jen text, ne odkaz** (odkaz na dlaždici přímo pod nimi
  nic nového neukázal a podtržení lákalo ke zbytečnému klepnutí; zrušeno 2026-12-23). Žádný kroužek ani věta, která počty opakuje. Dlaždice oblastí v mřížce 6 sloupců, šířku počítá `sire_dlazdic()` ze stavu,
  aby **každý řádek byl plný u každého uživatele**: plynule po třech v pořadí v pořádku → pozornost → vysoké riziko →
  bez dat (skupiny nezačínají novým řádkem); roztáhne se jen neúplný poslední řádek (1 dlaždice = celá, 2 = napůl).
  **Velikost dlaždice nenese význam** – stav říká barva a značka; roztažená dlaždice uprostřed by zdůraznila něco, co
  důležité není (ověřeno simulací 2026-12-23: skupiny od nového řádku = o řádek víc a široká zelená dlaždice nad oranžovými). Na telefonu dlaždice po dvou a karty
  Objevujte vedle sebe na posouvání prstem (82 % šířky, kus další karty napoví) s tečkami pod nimi. Nové rozložení
  vyzkoušej i na neobvyklých datech (hodně problémů, nový uživatel bez údajů, neúplný řádek) – stačí v Playwrightu
  přepsat třídy dlaždic na stránce a vyfotit.
- **Přehled – Co máte udělat a mapa:** vedle sebe v poměru zhruba 60 : 40 (flex `3 1 440px` / `2 1 340px`, zalomí se
  samo bez breakpointu) – úkoly jsou hlavní práce Přehledu, mapa je cesta dál. **Úkoly:** řádky oddělené čarou, ne
  karta v kartě; datum vlevo menší (den a „za X dní“), název tučně a **bez data** (`do 31. 12.` se z názvu odstraní,
  když se shoduje s termínem); bez štítku druhu (úkol, revize); jen prošlé a do 3 měsíců – vzdálené termíny patří do
  Plánu. **Mapa:** hlavička `.ph` „Mapa vašeho těla“ + odkaz „Celá mapa →“ (žádné plné tlačítko – jedna hlavní akce na
  obrazovce a ta patří úkolům), nejvýš 4 místa se stavem, **bez počtů diagnóz** (jedna diagnóza bývá na víc místech,
  součty by nesouhlasily), **bez věty o počtu míst** nad seznamem; když je míst víc než 4, pod seznamem malým šedým písmem
  odkaz „a další N míst na mapě“. Postava vpravo je stejný 3D model jako na mapě (jen orgány míst se záznamem, natočení 20°, vykreslený jednou;
  bez WebGL plakát), na středu mezi šipkami seznamu a okrajem karty, **bez značek** (místa jsou v seznamu),
  vždy pod hlavičkou karty – výšku jí určí karta (rozhodnutí autora 2026-12-23).
- **Panely vedle sebe mají stejnou hlavičku:** `.ph` (nadpis vlevo, tlačítko vpravo) jako první prvek a výchozí okraj
  panelu – žádný panel s vlastním `padding`. Pak nadpisy i tlačítka sousedních panelů leží na jedné linii. Ověř
  měřením (`getBoundingClientRect().top` nadpisů a tlačítek se musí rovnat), ne od oka.
- **Mezery mezi bloky stránky dává `.wrap` (flex, `gap: 20px`)** – nový blok na úrovni stránky nemá vlastní
  `margin-top` (jinak mezera zdvojnásobí). Uvnitř panelu stejné mezery nad i pod oddělujícím prvkem (pruh, čára).
- **Ikona vedle drobného textu:** ikona jen o málo větší než písmo (12px text → 14px ikona, `line-height` 16px),
  jinak text působí posunutý. Zarovnání ověř zvětšeným snímkem (`zoom` 5–6), ne v normální velikosti.
- **Vysvětlení metody** (jak se počítá, odkud jsou cíle, co znamenají značky) patří do dialogu: tlačítko s ikonou
  `help` vpravo nahoře v panelu („Jak hodnotíme“, „Jak to funguje“; na telefonu jen ikona 44 px) → `<dialog class="dlg">`
  s `DLG_X`. Ne drobný odstavec pod obsahem – ten nikdo nečte a zabírá místo.
- **Karty (Objevujte a podobné):** ikona v záhlaví karty říká **druh** karty, ne obsah – hra = `game` (jako v menu),
  strava = `food`, výzkum = `news`, simulace = `spark`, ověřené tvrzení = `verify`; dva druhy nikdy se stejnou ikonou.
  Jedna hlavní výzva na kartu; zdroj je drobný šedý odkaz, ne druhá výzva barvou značky. Výzva vedoucí jinam než
  obsah karty to řekne („Další ve hře …“). Zvýrazněná karta plnou jemnou plochou (`--accent-soft`), ne přechodem
  (Fluent 2). Text nejdřív zkrátit v datech (`prvni_veta`: první věta, ~130 znaků, delší utnout u čárky / pomlčky),
  ořez na 3 řádky je jen pojistka – věta nesmí končit trojtečkou uprostřed myšlenky. Na telefonu (posouvání) mají
  karty stejnou výšku.
- **Kdo mluví:** „Claude“ = asistent v konverzaci („řekněte Claudovi…“), „Evido“ = web a skill.
- **Grafy (SVG):** žádné dva texty se nepřekrývají – popisky osy X podle skutečné šířky textu (na úzkém grafu měsíc/rok),
  popisek normy nebo hranice (např. „obezita od …“) se vyhne bodům a jejich hodnotám, pásmo normy začíná a končí u prvního a posledního bodu (nepřečnívá); s pásmem normy se plocha pod čarou nekreslí (tři odstíny by mezi čarou a hranou pásma tvořily „díry“), osa Y v krocích 1-2-5
  (ne 1,13 / 1,25). Ověř měřením `getBBox()` všech textů v grafech na 390, 820 a 1280 px (0 překryvů).
- **Mimo normu je oranžová všude** – štítek „nad normou / pod normou“ bod v grafu i hodnota v tabulce (`warn`), ne červená.
- **Laboratoř – věty o změně:** štítek a první věta na jednom řádku, každá další věta a odkazy „Jak se to počítá · zdroj
  kolísání“ na novém řádku. Meze, které doklad neuvedl (jen označil mimo normu), se píšou „neuvedeny“ – nikdy domyšlené.
  Datum pod bodem grafu je vystředěné, ke kraji zarovnané jen když by přeteklo.
- **Varovné příznaky** u potíže: „máte“ (červený vykřičník), „nemáte“ (šedá pomlčka), „zatím nevíte“ (otazník) – nikdy
  zelená fajfka (laik ji čte jako „ano, mám“). Naléhavost „Zatím doma“ je šedá, ne zelená.
- **Tísňová čísla** v červeném rámečku barvou textu (`--ink`), tučně a podtržená – barva značky na růžové nemá kontrast 4,5 : 1.
- **Odkazy z dat** (zdroje, novinky, lékaři) jen `http(s)`; `zapis_soubor()` každé `href`/`src` se schématem `javascript:`,
  `data:`, `vbscript:` nebo `file:` nahradí `#` a `kontrola.py` takový odkaz hlásí jako chybu.

## Hotovo, když
Po změně vzhledu `web.py build` a `vzhled.py` hlásí „Vzhled v pořádku“ (měří to, co jde změřit). Pak nejdřív projdi stránky v šířce 360 px (žádný text v úzkém sloupci), žádná stránka nepřetéká do šířky (320, 390, 1280 px), menu se vejde i do okna 1280 × 620 (v nižším se posouvá), na dotykovém
mobilu nic ovládacího pod 44 px, světlý i tmavý režim projdou kontrastem.

Zkušenosti z ladění:
- Hlásí-li `vzhled.py` „v pořádku“ a uživatel vidí chybu, oprav nejdřív kontrolu (měří správný prvek?), pak web.
- Playwright bez okna skrývá posuvníky – pro snímek posuvníku `launch(ignore_default_args=["--hide-scrollbars"])`.
- Chrome po `:hover` nepřekreslí `::-webkit-scrollbar` – posuvník při najetí myší přepínat třídou z JS (`.sb`).
- Před velkou změnou rozložení stránky ukaž autorovi 2–3 návrhy (snímky), ne hned hotovou věc.
- Co platí jen v nainstalované aplikaci (spuštění z plochy, zámek, `display-mode`), Playwright neověří: projdi souhru
  se zámkem a hlavičkami z `nasadit.py` (`_headers`) a autorovi řekni, co je potřeba vyzkoušet na telefonu.
- Hlásí-li autor něco, co web nekreslí (např. čára načítání nahoře), nejdřív v kódu ověř, jestli je to náš prvek, nebo
  prohlížeč. Prvek prohlížeče z webu nevypneš – jde jen obejít (rychlejší / žádné načítání stránky).
- Variantu nezamítej jako „velkou přestavbu“, dokud nezkusíš najít lehčí cestu ke stejnému výsledku (např. místo
  přepisu na jednostránkovou aplikaci jen vyměnit obsah stránky – `JS_NAV`).
- Přechod bez načítání (`fetch`) z disku (`file://`) nefunguje – testuj přes místní server
  `python -I -X utf8 -m http.server <port> --bind 127.0.0.1 --directory personal-data/web/dist`. Server **nespouštěj
  ze složky `dist`** (Windows ji pak zamkne a `web.py build` spadne na PermissionError) a po testu ho zastav.
- Test přechodu: každou stránku otevři přímo a pak přechodem z jiné stránky a porovnej text obsahu, grafy, aktivní
  položku menu a chyby JS – musí se shodovat.

- **Mapa těla** (Diagnózy → Tělo): **bez přepínače Zepředu / Zezadu** (zrušeno 2026-12-23) – ve 3D se tělo otáčí
  tažením (nápověda „Tažením tělo otočíte“), vybrané místo vzadu otočí tělo samo; i náhradní 2D obrázek (bez WebGL) se přepne
  na stranu vybraného místa. Ve 3D jsou vidět **jen orgány míst se záznamem** (diagnóza, zpráva nebo výsledek), ostatní
  zůstanou skryté; celé tělo je natočené o 20°; při načítání 3D se místo plakátu ukáže linka tepu jako v logu. Modely
  orgánů: HuBMAP CCF (CC BY 4.0) – nový orgán = položka v `MISTA_3D` (`web.py`) a zdroj ve `web_assets/telo/LICENSE`.
  Otevření detailu místa = záznam v historii (Zpět ho zavře), přepnutí na jiné místo jen přepíše adresu; stejně mobilní
  Menu (Zpět zavře menu, ne stránku). Diagnóza ruky / nohy bez strany = **jedno** místo „Ruka (strana neuvedena)“
  (`ruka` / `noha`, bez značky – dvě značky by vypadaly jako dvě nemoci). Legenda v hlavičce Diagnóz: jen stavy, které
  v datech jsou, **všechny s počtem**; bez diagnóz a výsledků mimo normu se legenda nezobrazí. Na Přehledu: plakát hned,
  3D (three.js + model ~1 MB) až když je karta vidět a prohlížeč nemá práci (IntersectionObserver + requestIdleCallback);
  seznam může ukázat i Celé tělo a když se místa nevejdou, vždy odkaz „+N další místa“; „Celá mapa ve 3D →“ jen s WebGL.
  Po posunu, otočení telefonu a změně viditelnosti se plátno překreslí celé. Pozn.: varování „GPU stall due to
  ReadPixels“ v konzoli Playwrightu dělá softwarové WebGL prohlížeče bez okna (stačí prázdné plátno), ne náš kód;
  oříznuté tělo po posunu na snímcích je chyba `chromium-headless-shell` – ověřuj s `launch(channel="chromium")`.
- **Bezpečnost webu:** `stranka()` vkládá `<meta http-equiv="Content-Security-Policy">` (jen vlastní soubory, inline
  skripty a styly, obrázky `data:` a `blob:` pro 3D) a `<meta name="referrer" content="no-referrer">`; `nasadit.py`
  přidá v `_headers` stejnou CSP s `frame-ancestors 'none'`, `Permissions-Policy` (kamera, mikrofon, poloha vypnuto)
  a `Cache-Control: no-store` pro stránky, index hledání a originály zpráv. Nový skript nebo zdroj z cizí domény by CSP
  zablokovala – vše patří do `dist/`. Text z dat do atributu vždy přes `e()`; stav do třídy CSS přes `st_dg()` (seznam
  povolených hodnot). Fokus na `main` jen po měkké navigaci, ne při prvním načtení.

## Stejný web pro všechny
Každý uživatel dostane **stejné stránky, stejné oddíly ve stejném pořadí a stejné otázky** – data mění jen hodnoty,
stavy (barvy, štítky) a pořadí uvnitř seznamů. Jedno pravidlo = jedna funkce pro celý web (`stav_pasu()`, `stav_bmi()`,
`zacni_tady()`), nikdy dvě různé hranice na dvou stránkách. Nový rozdíl podle dat se smí přidat jen s řádkem sem.
Kontrola: `testy.py` (osoby `novy`, `alex`, `jana`, `ukazka`) – nový uživatel, muž, žena, ukázková osoba.

**Záměrné rozdíly** (vše ostatní má být stejné):
- **Nový uživatel** (bez roku narození, zpráv, laboratoře i léků): Přehled místo souhrnu ukáže „Začněte ve 3 krocích“;
  „Co máte udělat“ bez úkolů zmizí, mapa těla bez míst taky (blok Co máte udělat pak stojí sám).
- **Pohlaví:** pas – muži ESC 94 / 102 cm, ženy a neuvedené poměr pas/výška (NICE; hranice pasu pro ženy neověřené);
  FINDRISC (Cukrovka a háček „pas X cm“) má vlastní hranice 80 / 94 cm – je to jiný dotazník, proto jiné číslo. Dále
  samovyšetření, pravidla prevence, test stisku ruky (27 / 16 kg, bez pohlaví obě), výchozí HDL 1,3 / 1,6, Kouření
  (79 let se dožije 61 / 26 mužů, 70 / 38 žen), tvar slov (WHO-5, „pro muže / pro ženy“), AUDIT-C (4 / 3 body).
- **Věk:** simulace, které bez věku neumí počítat (Srdce, Kroky, Kouření, Cukrovka), se bez něj neukazují; ostatní
  začnou u výchozích hodnot s čipem „bez dat“ (Obrazovka s věkem 40 na posuvníku). Srdce: pod 40 let celoživotní
  riziko, od 70 SCORE2-OP a stupnice do 40 %. Kroky: plató 7 000 od 60 let. Testy kondice pod svým věkem v „Později“.
  Od 65 let řádek Pády; panel „Jak se chránit před pádem“ od 65 let jen se známkou rizika (`kosti.md`).
- **Nemoci a léky:** výluka SCORE2 (nemoc srdce a cév, cukrovka 1. typu, 90+ let) → text místo výpočtu; cukrovka 2. typu
  → HbA1c a eGFR, bez celoživotního rizika; fibrilace síní → upozornění; warfarin → upozornění na stránce Strava; léky na
  ředění → položka u pádů a varování u železa; léky na předpis → věta „Změny léků jen po dohodě s lékařem“; léky
  STOPPFall od 65 let → poznámka v okně léku.
- **Životní styl:** Kouření jen kuřákům (s věkem), Kondice jen běžcům; neuvedené kouření se u pravidel prevence bere
  jako kuřák (pravidlo radši ukázat); „Co vám nejvíc pomůže“ jen z údajů mimo doporučení (nejvýš 3).
- **Země a jazyk:** tísňová čísla, pravidla prevence („česká / vaší země“ + upozornění), skupina rizika SCORE2
  (upozornění mimo „vysoké“), přepínač jazyka jen s překladem; **Psychická pohoda** v menu jen s `web_psychika`.
- **Hledání:** výskyt hledaného slova se zvýrazní (`zvyrazni()` – CSS Custom Highlight `ev-hledat`, žlutooranžové podbarvení,
  bez ohledu na diakritiku; text stránky se nemění) – ve všech hledáních stejně, **i v našeptávači v menu** (vlastní
  highlight `ev-hledat-m`, aby nesmazal zvýraznění na stránce). Všude stejná pravidla (`JS_ZVYRAZNI`: `evMa`, `evSlova`,
  normalizace `JS_NORM`): víc slov = **všechna** slova; kmen (zkrácení slova na aspoň 4 znaky) **jen když přesný tvar
  nikde není** („kašel“ nesmí najít „kaše“); jednopísmenné slovo se hledá i zvýrazní jen jako celé slovo; jednoznakový
  dotaz ve Slovníčku nefiltruje (na písmena je rejstřík). Stránka Hledat: u výsledku, který se našel jen ve skrytém textu
  (přepis zprávy, poznámka), řádek s úryvkem kolem nálezu; adresa `?q=…` se mění při psaní (Zpět / sdílení odkazu);
  v indexu jsou i fakta „Víte, že…“. Pole hledání v menu i na stránce: `aria-label` „Hledat ve vašich datech“, návrhy
  `role=option` s `aria-selected`.
- **Očkování a prevence:** „Co udělat teď“ má tři stavy: úkoly · pravidla pro zemi uživatele chybí → výzva „řekněte
  Claudovi ‚jak jsem na tom s prevencí‘“ (nikdy uklidnění) · pravidla jsou a vše je hotové / v plánu → „Teď vám nic
  nechybí“. Brzy na řadě, Později podle věku i Samovyšetření se ukazují vždy – prázdné s jednou větou. Hotové s dalším
  termínem v plánu patří do Co máte hotové („naposledy …, příště v plánu …“), ne do Brzy na řadě.
  Co máte hotové (prohlídky a vyšetření · očkování) → Co udělat teď (je čas znovu, „kdy naposledy?“, příspěvek
  pojišťovny) → Brzy na řadě (do 5 let) → Později podle věku (sbalené, skupiny „Od N let“) → Samovyšetření. Každé pravidlo jen jednou;
  milník nebo naplánované přeočkování téže nemoci se připíše k položce výš. Rady k životnímu stylu jsou na Zdravotních rizicích.
- **Patička každé stránky** je u všech stejná: upozornění, Zdroje, Slovníček, **Nahlásit chybu** (návod na Jak to
  funguje → `#nahlasit`: report od Clauda, kontrola, formulář na GitHubu), datum a verze.
- **Prázdné stavy** se nevynechávají, mají větu („V příštích 3 měsících nic naplánovaného.“, „Nic nechybí…“), aby
  stránka vypadala u všech stejně; výjimkou jsou jen bloky výše.
