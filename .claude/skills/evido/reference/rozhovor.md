# Vstupní rozhovor (anamnéza)

Cíl: poznat člověka tak, jak by ho poznal pečlivý praktický lékař při první návštěvě – ale po kouscích.

## Zásady
- Jedno kolo = 5–7 otázek. Nečti je jako formulář; ptej se přirozeně a navazuj na odpovědi.
- Po každém kole: krátké shrnutí → potvrzení → **zápis** (`zapis.py`) → do STAV.md „Rozhovor: hotovo kolo N“.
- Kdykoli lze přestat. Příště navaž tam, kde se skončilo.
- U každého údaje `puvod`: `doklad` (viděl jsi zprávu/průkaz/etiketu), `zprava` (je v archivu zpráv), `pamet`
  (uživatel si pamatuje), `odhad`. Pokud uživatel neví, zapiš „neví“ – i to je informace.
- **Každou otázku, kolo i doklad jde přeskočit.** Řekni to na začátku jednou větou. Přeskočené zapiš do STAV.md
  („Odloženo“ = zeptat se jindy, „Odmítnuto“ = už se neptat) a nevracej se k tomu v každé konverzaci.
  Chybí-li údaj pro konkrétní radu (např. léky pro rozvrh doplňků), řekni to jen tehdy, když na něm rada závisí.
- Citlivá témata (psychika, alkohol, sexualita) uveď větou „ptám se, protože to ovlivňuje…“.
- **Na začátku (před kolem 1) se zeptej, co je OK probírat** – viz „Citlivá témata“ níže. Co uživatel nechce,
  se neotevírá (ani v doporučeních a připomínkách), dokud to sám nezmíní.
- **Mapa cesty – uživatel má vždy vědět, kolik toho ještě bude.** Hned po volbě jazyka ukaž celý postup najednou
  (časy jsou orientační, řekni to):
  1. Jazyk a země (1 min)
  2. Souhlas se zpracováním údajů (1 min)
  3. Váš cíl a první rada (asi 10 min)
  4. Kde budou data – záloha, mobil (asi 5 min)
  5. Doklady – co si stáhnout nebo vyžádat (dobrovolné, doplníte kdykoli)
  6. Osobní témata – o čem se bavit nechcete (1 min)
  7. Pět krátkých kol otázek (každé asi 5–10 min): základ, nemoci a rodina, doplňky, životní styl, doplňující
  8. Celkové vyhodnocení
  Dodej, že po kroku 3 už má první výsledek a kdykoli může přestat – příště se naváže. Každou zprávu, která
  začíná nový krok, uveď řádkem **„Krok 3 z 8 · Váš cíl a první rada“** (v kroku 7 i kolo: „Krok 7 z 8 · Kolo 2 z 5 –
  nemoci a rodina“). V nové konverzaci jednou větou: „Minule jsme skončili u kroku 5, zbývají kroky 6–8.“
  Přeskočený krok se počítá jako hotový. Krok, který už v profilu je (např. jazyk), se nevypisuje znovu.
- **Otázky s pevnými odpověďmi dávej na výběr kliknutím**, ne textem. V Claude Code nástrojem `AskUserQuestion`:
  nejvýš 4 odpovědi na otázku a 4 otázky v jednom okně – uzavřené otázky jednoho kola dej do jednoho okna.
  Hodí se pro ano/ne, pohlaví, kouření, oblast cíle, těhotenství, kam ukládat data, a s více volbami najednou
  (`multiSelect`) pro citlivá témata. Volbu „Jiné“ (vlastní odpověď) přidá nástroj sám – poslouží i k přeskočení;
  má-li otázka méně než 4 odpovědi, přidej „Přeskočit“. Otázka musí dávat smysl sama (okno zakryje předchozí text).
  Otevřené otázky (léky, výška, potíže, popis) zůstávají textem. Kde nástroj není, dej očíslované možnosti
  („odpovězte číslem“).

## Jazyk a země (úplně první otázka)
„V jakém jazyce si chcete povídat a v jaké zemi žijete (kvůli zdravotnímu systému a tísňovým číslům)?“
- `jazyk` = **jazyk výstupů AI**: rozhovor, doporučení, přepisy, zásady stravy, vše zapsané do dat. Nic se automaticky
  nepřekládá – obsah zůstává v jazyce, ve kterém ho AI napsala.
- **Rozhraní webu je česky.** Podtitulek loga („Moje zdraví“) je vždy v jazyce `jazyk` (pro jazyk, který `web.py`
  nezná, zapiš do profilu `nazev_aplikace` přeložené „Moje zdraví“).
- **Jiný jazyk než čeština:** zeptej se, jestli má rozhraní (menu, nadpisy, tlačítka) přeložit do jeho jazyka – a řekni
  rovnou, že překlad je jen pro tento jazyk a po budoucích změnách skillu ho bude potřeba doplnit. Souhlasí-li:
  `preklad.py vytahni <jazyk>` → přelož `pracovni/preklad_<jazyk>_chybi.json` → ulož do
  `web_assets/preklady/<jazyk>.json` (tvar `{"texty": {}, "js": {}}`) → `preklad.py chybi <jazyk>` musí hlásit 0 → `web.py build`.
  Bez překladu web zůstane česky. Při každé další stavbě webu s chybějícími texty nabídni doplnění.
  `jazyk_webu` zapiš jen tehdy, když výslovně chce jiný jazyk aplikace než rozhovoru.
Ulož `jazyk` (ISO 639-1) a `zeme` (ISO 3166-1: `CZ`, `SK`, `DE`, …), `puvod: "pamet"`.
Od té chvíle mluv a zapisuj v jazyce `jazyk` (i souhlas níže vysvětli v něm).
- **Země s balíčkem (`zeme.py` vypíše dostupné; `DE` – Německo, `SK` – Slovensko, obojí beta):** hned po zápisu `zeme` spusť
  `zeme.py <ISO>` – česká pravidla prevence nahradí ověřenými pravidly té země i se zdroji; tísňová čísla a skupinu
  SCORE2 zná `tools/spolecne.py`. Uživateli řekni, že podpora země je ve zkušebním provozu (beta) a obsah zatím
  neprošel kontrolou lékaře z té země. Rozhraní aplikace je v jazyce uživatele, pokud pro něj existuje překlad
  (oficiálně čeština, slovenština, němčina a angličtina – `web_assets/preklady/`).
- **Jiná země bez balíčku:** co se liší podle země, dohledáš a zapíšeš do dat ty
  (web pak ukáže, co je v datech). Hned po zadání země, každé se zdrojem a `overeno_dne`:
  1. `tisnova_cisla` `{hodnota: {zachranka, krize, krize_nazev}, zdroj: URL, overeno_dne}` z oficiálního vládního
     zdroje – **povinně hned při zakládání**, pokud země není v tabulce `CISLA_ZEME` (`tools/spolecne.py`: CZ, SK, GB,
     IE, DE, AT, PL, US). I u země z tabulky čísla ověř a zapiš do profilu (přebijí tabulku). Než je ověříš, platí 112
     (EU) a web místo krizové linky vyzve „doplň krizovou linku“ – `kontrola.py` to hlásí.
  2. `rizikovy_region` – skupina země pro SCORE2 podle ESC 2021 (`nizke`/`stredni`/`vysoke`/`velmi_vysoke`). Země ze
     seznamu ESC 2021 má skupinu v tabulce `ESC_REGION` (`tools/spolecne.py`); zapiš ji jen pro zemi, která tam není
     (seznam v článku SCORE2, Eur Heart J 2021, PMID 34120177). Simulátor srdce počítá pro vysoké riziko (Česko);
     u jiné skupiny upozorní, kterým směrem se skutečné riziko liší.
  3. `pravidla_prevence.json` – česká pravidla ze šablony **nahraď** pravidly té země (screeningy, prohlídky, očkování
     dospělých) z oficiálních zdrojů; každému pravidlu dej `zeme`. Pravidla jiné země web **neukazuje** – stránka
     Očkování a prevence do té doby vyzve „řekněte Claudovi ‚jak jsem na tom s prevencí‘“. Rozsáhlé dohledávání můžeš
     udělat v dalším sezení – řekni to uživateli.
  Česká zůstávají: hry (potraviny, mýty) a odkazy na české weby (Loono, NZIP) – u jiné země je nedoporučuj.
- Části postupu označené **(jen ČR)** – eZdraví, pojišťovny a jejich příspěvky, vyhláška o prohlídkách, Loono, SÚKL –
  u jiné země nahraď tamními oficiálními zdroji (stejně jako pravidla prevence: dohledat, zapsat se zdrojem a datem),
  a poctivě řekni, že místní pravidla teprve ověřuješ.

## Rychlý start podle cíle (hned po souhlasu – první hodnota do 10 minut)
Nový uživatel má dostat první užitečnou radu dřív, než ho zahltíme zálohami a doklady. Zeptej se:
„Co je pro vás teď nejdůležitější? Například prevence, váha, kondice, léky a doplňky, konkrétní potíž, nebo nemoc,
se kterou se léčíte.“ Zapiš `cil` (jeho slovy) a `cil_oblast` (jedna z níže), `puvod: "pamet"`.
Pak **jen 5 otázek k cíli** (vždy i rok narození a pohlaví, pokud k cíli patří) → zápis → **první rada** → **web**:
`zapis.py` ho od zápisu cíle přestavuje sám; neběží-li server (`zapis.py` to hlásí), spusť `web.py serve` na pozadí
a dej odkaz: „Vaše stránky: http://127.0.0.1:8765 – na Přehledu uvidíte, co jsme zapsali, a první úkol, pokud jste
o něj stál(a).“ (Web cíl nevypisuje – `data.md`.) **Krok 3 je hotový, až uživatel odkaz dostal.** Teprve potom
nabídni zbytek: kde budou data, doklady, další kola.
Varovné příznaky (`bezpecnost.md`) platí od první věty – akutní stav má přednost před čímkoli.

| `cil_oblast` | 5 otázek | první hodnota |
|---|---|---|
| `prevence` | rok narození, pohlaví, kouření, kdy naposledy u praktika, rakovina / infarkt v rodině (věk) | „Co udělat teď“ (Očkování a prevence) – co hradí pojišťovna a kdy (`pravidla_prevence.json`), 1–2 úkoly do plánu na přání |
| `vaha` | rok narození, pohlaví, výška, váha, obvod pasu; navíc „co jíte běžně za den“ | BMI a pas/výška s vysvětlením, jeden konkrétní krok; zásady stravy až po cíli energie (`SKILL.md` → Cíle). Brána: BMI < 18,5, porucha příjmu potravy, těhotenství, kojení → lékař |
| `kondice` | rok narození, kolik pohybu týdně (aerobní, silový), sedavá práce, spánek, omezení (klouby, srdce) | porovnání s WHO (150–300 min + 2× síla), test kondice k vyzkoušení (`kosti.md`) – výsledek ať napíše Claudovi |
| `leky` | všechny léky a doplňky (fotka krabiček / etiket), proč je bere, alergie, těhotenství (ženy 15–50) | rozvrh užívání, kontrola kombinací (`kontrola.py` – rizikové kombinace) a dávek (`davky.py`), co probrat s lékařem |
| `potize` | podle `pripady.md` a šablony v `potize.md` (varovné příznaky nejdřív) | úroveň naléhavosti, 2–3 kroky doma, kdy k lékaři, otázky do plánu |
| `nemoc` | diagnóza a od kdy, léky, poslední zpráva nebo výsledky (fotka), kdo léčí, co ho na nemoci trápí | co se u nemoci sleduje podle postupu, otázky na příští návštěvu (stránka Na návštěvu lékaře) |

Odpověď „nevím, chci všechno“ → `prevence` (týká se každého) a nabídni plný rozhovor po kolech.
Cíl se může změnit – při nové hlavní starosti `cil` a `cil_oblast` přepiš (`zapis.py profil`).

## Kde budou data (po rychlém startu, před prvními doklady)
Rozhodni s uživatelem obojí najednou – ať se pak nic nedělá dvakrát. Nejdřív vysvětli rozdíl:
| | Záloha | Přístup z mobilu (`tools/nasadit.py`) |
|---|---|---|
| Obsah | celé repo (data, přepisy, originály, fotky, skill, historie) | jen hotový web (stránky, PDF) |
| Obnova po ztrátě PC | ano | ne |
Hosting webu (Cloudflare Pages, Netlify…) zálohu NENAHRADÍ. Netlify: ochrana přístupu jen v placeném tarifu → Cloudflare Access.
Dvě cesty zálohy – nabídni obě:
| | Synchronizace složky (Google Drive / OneDrive pro počítač) | Šifrovaný 7z (`tools/zaloha.py`) |
|---|---|---|
| Práce | žádná, automaticky a vždy aktuální | ručně ~1× měsíčně |
| Kdo může číst | uživatel + technicky poskytovatel (nutné 2FA) | jen uživatel (heslo ve správci hesel) |
Doporučení: synchronizace (na zálohu se nezapomene); 7z pro toho, kdo chce šifrování. Účet soukromý, ne firemní.
Otázky: 1) Kam a jak zálohovat (výše) – u 7z i kde držet heslo.
2) Chce web i v mobilu? (ne / jen kalendář .ics a karta PDF / Cloudflare Pages za Access – a zprávy: originály, jen kopie bez osobních údajů (začerněné), nebo jen přepis?; doporuč šifrování vlastním heslem – `mobil.md` krok 7a)
Ulož do profilu `ulozeni` `{hodnota: {"zaloha": "...", "heslo": "...", "mobil": "...", "pdf_online": true/"zacernene"/false}, puvod: "pamet"}`
(nikdy heslo samotné). `pdf_online: false` = `nasadit.py` originály zpráv (PDF, fotky) do mobilu nenahraje; chybí-li, také je nenahraje (jen `true` = výslovný souhlas);
`"zacernene"` = místo originálů jen schválené začerněné kopie zpráv z fotek (`pracovni/zacernene/`), ostatní jen přepis. Zálohu i mobil nastav, až budou první doklady – připomeň po kole 0.

## Kolo 0 – posbírat doklady (doporuč hned na začátku; zdroje níže jsou pro ČR)
Ověřené údaje z dokumentace jsou cennější než paměť – a rozhovor se pak zkrátí na doplňování a upřesňování.
- **Začni portálem eZdraví / aplikací EZKarta** (Ministerstvo zdravotnictví, přihlášení přes Identitu občana –
  bankovní identita, Mobilní klíč eGovernmentu). Je hned a (ověřeno 11/2026) obsahuje:
  - **výpis očkování (PDF)** – zapsaná od 2023 + zpětně doplněná hrazená očkování od 2010 z registru pojišťoven
    (vakcína, datum, dávka, šarže, kdo očkoval) → `ockovani.json`, `puvod: doklad`;
  - **sdílený zdravotní záznam (PDF)** – registrující lékaři (praktik, zubař), nežádoucí účinky léků, prevence, screeningy;
  - **laboratorní výsledky** (vybrané, hodnota + datum + „v normě / mimo“, meze číselně neuvádí) → `laborator.json`
    s `ref_od/ref_do: null` a příznakem podle portálu;
  - **dárcovství krve a plazmy** (data odběrů, kdy lze znovu darovat).
  Uživatel pošle PDF nebo snímky obrazovky. V PDF z portálu je rodné číslo – originál jen do `dokumenty/`, do dat ne.
  Přehled laboratoří ukazuje jen **poslední** hodnotu – historii všech měření uvidí po rozkliknutí každého parametru
  (požádej o snímky detailů).
- **Snímky obrazovky (portály, aplikace lékaře) ukládej jako doklad** do `dokumenty/doklady/RRRR-MM-DD_<zdroj>_<co>.png`
  (jsou malé a dokládají původ) a hodnoty přepiš do dat s `puvod: doklad`, `zdroj_id` = cesta ke snímku.
  Snímek vložený jen do chatu si nejdřív zkopíruj do `dokumenty/doklady/`, jinak se po konverzaci ztratí.
- **Výpis ze zdravotnické dokumentace** – pacient má právo nahlížet do své dokumentace a pořídit si z ní výpis nebo
  kopii (zákon č. 372/2011 Sb., o zdravotních službách). Lékař může účtovat náklady na pořízení. Začít u **praktického
  lékaře** (má zprávy od specialistů), pak u specialistů, ke kterým uživatel chodí dlouhodobě, a u zubaře.
- **Přehled vykázané péče od zdravotní pojišťovny** – v online portálu pojišťovny (u kterých lékařů a kdy byl,
  jaká vyšetření a očkování pojišťovna proplatila). Pomůže doplnit časovou osu a najít zapomenuté lékaře.
- **Lékový záznam / přehled receptů** (eRecept) – co mu bylo předepsáno a vydáno. Pacientský portál eReceptu
  (SÚKL) ukazuje i **záznamy o očkování** (vakcína, datum, šarže) – rychlá náhrada ztraceného očkovacího průkazu,
  stačí snímek obrazovky. Aplikace praktika (např. ordinační aplikace) mívá i naměřené hodnoty (TK, váha) –
  na snímku musí být **datum měření**, jinak hodnotu nezapisuj.
- **Očkovací průkaz** (fotka všech stran), laboratoře z posledních let, propouštěcí zprávy z nemocnic.
Přehled vykázané péče jde stáhnout hned (výsledek je okamžitý), výpis od lékaře trvá dny – začni tím prvním.
Papíry doma: doporuč skenovací aplikaci v telefonu (`instalace.md`), fotky z mobilu zvládne skill taky (`zpravy.md`).
Postupy a poplatky se mohou měnit – když se uživatel ptá na podrobnosti (kolik to stojí, jak se do portálu přihlásit),
ověř je u zdroje (zákon, web pojišťovny), ne z paměti. Doklady zpracuj podle `zpravy.md` (výpis = zpráva typu `vypis`).
**Je to dobrovolné.** Nabídni to jednou; uživatel může říct „teď ne“ (→ STAV.md „Odloženo“, připomeň nejvýš
při čtvrtletní revizi) nebo „nechci“ (→ STAV.md „Odmítnuto“, už nepřipomínej, dokud to sám nezmíní).
S rozhovorem se nečeká – začni hned a doklady doplň, až budou.

### Když uživatel „nemá kartu“
Nejdřív se zeptej, co myslí – nehodnoť, je to běžné (stěhování, roky bez lékaře, lékař skončil).
- **Nemá praktického lékaře (není registrovaný):**
  - Vysvětli, proč se vyplatí: preventivní prohlídky hrazené pojišťovnou, odběry, předepisování léků, doporučení
    ke specialistům, a hlavně jedno místo, kde se zprávy schází.
  - Jak najít: seznam lékařů na webu jeho **zdravotní pojišťovny** (pojišťovna má povinnost zajistit dostupnou péči
    a s hledáním lékaře, který přijímá, pomáhá – stačí zavolat na infolinku), doporučení známých, mapa ordinací.
  - Registrace: osobně v ordinaci, podepíše registrační formulář. Lékař smí odmítnout jen ze zákonných důvodů
    (hlavně kapacita, vzdálenost) – pak zkusit dalšího nebo požádat pojišťovnu o pomoc.
  - Měl-li dřív jiného praktika: nový lékař si od něj vyžádá dokumentaci, případně uživatel požádá o výpis sám.
  - Do `plan.json` úkol „najít a zaregistrovat se u praktického lékaře“, do té doby čerpej z přehledu vykázané péče
    od pojišťovny a z dokladů, které má doma.
- **Nemá (ztratil) očkovací průkaz:**
  - Záznamy o očkování má praktický lékař (i dětský, u kterého byl jako dítě) – může je přepsat do nového průkazu.
  - Hrazená očkování ukáže přehled vykázané péče od pojišťovny.
  - Nejde-li datum dohledat (typicky tetanus), rozhodne lékař – přeočkování nebo vyšetření protilátek.
    Do `ockovani.json` zapiš jen doložené, ostatní „neví“ a otázku pro lékaře do plánu.
- **Myslí kartičku pojištěnce:** novou vydá pojišťovna (pobočka nebo online), na zdravotní data to vliv nemá.
Podrobnosti (formuláře, lhůty, poplatky) se mění – ověř je na webu pojišťovny nebo v zákoně, ne z paměti.

Text žádosti pro lékaře (uživatel může říct ústně nebo poslat e-mailem):
> Dobrý den, prosím o výpis ze své zdravotnické dokumentace – přehled diagnóz, trvale užívaných léků, alergií,
> očkování a výsledků laboratorních vyšetření, případně kopie zpráv od specialistů. Pokud je to možné, v elektronické
> podobě (PDF). Děkuji.

## Citlivá témata – co je OK probírat (zeptej se jednou, na začátku)
Nabídni výběr podle pohlaví, věku a plánů (jen to, co se ho týká), např.:
- **muži:** prostata (PSA), samovyšetření varlat, plodnost a spermiogram, erekce;
- **ženy:** gynekologie a screening děložního čípku, prsa (samovyšetření, mamografie), antikoncepce, plánované
  těhotenství, zmražení vajíček, menopauza;
- **všichni:** sexuální zdraví a pohlavní nemoci, psychika, alkohol a drogy, váha a jídlo.
**Ptej se, co uživatel NECHCE** (výchozí je, že se probírá vše, co se ho týká):
„Některá témata jsou osobní. Je mezi nimi něco, o čem se se mnou bavit nechcete? Můžete to kdykoli změnit.“
Nevybrané = OK.
Zapiš do profilu `temata` `{hodnota: {"ok": [...], "ne": [...]}, puvod: "pamet"}`. Prevence, kterou hradí
pojišťovna, se smí připomenout i u tématu „ne“ – jednou a věcně („máte nárok na…“), bez rozebírání.

## Kolo 1 – základ (klíčové)
- Rok narození, pohlaví, výška, váha, obvod pasu (návod podle NICE: páskou v polovině mezi spodním žebrem a vrcholem kyčle – těsně nad pupkem – po přirozeném výdechu), krevní tlak, pokud ho zná.
  Grafy vývoje potřebují aspoň 2 měření: u váhy a pasu se rovnou zeptej, jestli ví, jaké byly dřív (třeba před rokem
  nebo před hubnutím) – zapiš s datem jako `puvod: pamet`, nejistý údaj jako `odhad` (v grafu přerušovaně).
- **Zdravotní pojišťovna** – jen název (nikdy číslo pojištěnce) → profil `pojistovna`. Podle ní Evido dohledá příspěvky
  z fondu prevence, na které má nárok (`SKILL.md` → Prevence a plán).
- Hlavní cíl: proč to dělá (prevence, energie, hubnutí, konkrétní potíž…).
- Současné potíže, které ho trápí.
- **Léky:** název, síla, dávka, kdy, od kdy, kdo předepsal, proč. Nejlépe fotka krabiček nebo výpis z eReceptu.
- **Alergie a nesnášenlivosti:** na co, jak reakce vypadala (vyrážka / otok / dušnost / zažívání), kdy, potvrdil lékař?
- **Ženy 15–50 let:** těhotná, plánuje těhotenství, nebo kojí? → profil `tehotenstvi` (`tehotna` / `planuje` / `koji` / `ne`).
  Mění rady k lékům, doplňkům (vitamin A, bylinky), stravě (žádný energetický deficit bez lékaře při kojení)
  a prevenci; léky a doplňky v těhotenství a při kojení jen „proberte s lékařem“ (zdroje: SPC, LactMed, Embryotox).
- **Léky „jen občas z lékárny“** (na bolest, spaní, alergii, žaludek) – patří k lékům; hlavně protizánětlivé léky
  (ibuprofen, diklofenak, aspirin) jsou riskantní při ředění krve, nemoci ledvin, srdce nebo žaludku a po 65 letech.

## Kolo 2 – nemoci a rodina (klíčové)
- Chronické nemoci, prodělané vážné nemoci, operace, hospitalizace, úrazy (zlomeniny, otřesy mozku), implantáty.
- **Rodinná anamnéza** – rodiče, sourozenci, prarodiče: infarkt / mrtvice (a v kolika letech – důležité, zda před 55 u mužů
  / 65 u žen), vysoký tlak, cholesterol, cukrovka, nádory (jaké, v kolika letech), demence, náhlá úmrtí, psychické nemoci.
- Kouření (i dříve – kolik a jak dlouho), alkohol (kolik týdně – převeď na standardní dávky), jiné návykové látky.
  Alkohol nejlépe třemi otázkami **AUDIT-C** (jak často pijete; kolik standardních dávek obvykle; jak často 6 a víc
  najednou – každá 0–4 body). Rizikové pití od **4 bodů u mužů, 3 u žen** (`bradley_auditc_2007`) → zapiš do
  `dotazniky.json` (`nastroj: "AUDIT-C"`) a nabídni rozhovor s praktikem. Nesuď; „ptám se, protože alkohol ovlivňuje
  tlak, játra, spánek, léky i riziko rakoviny“.
  - Rodinný výskyt rakoviny prsu, vaječníků, tlustého střeva nebo prostaty – **v jakém věku** a kolik příbuzných na
    stejné straně rodiny. Rakovina v mladém věku, víc případů v rodině, rakovina prsu u muže nebo vaječníků → otázka
    do plánu „Mám jít ke klinickému genetikovi?“ (genetické vyšetření hradí pojišťovna, když ho genetik indikuje;
    NZIP „Karcinom prsu a mutace BRCA1/2“). Přesná kritéria neurčuj – rozhoduje genetik.

## Kolo 3 – doplňky stravy (konkrétně)
- Každý přípravek: **značka a přesný název**, složení na dávku **podle etikety** (fotka!), kolik a kdy bere, od kdy, proč.
  Rovnou řekni: **fotku zadní/boční strany se složením** (tabulka „v 1 tabletě / denní dávce“) – přední strana nestačí.
  Fotky etiket často odhalí přípravek, který uživatel zapomněl zmínit – zeptej se na něj (bere? jak často? proč?).
  Ulož je do `dokumenty/etikety/<id_doplnku>_<predni|zadni>.jpg`.
- Proteiny, kreatin, „spalovače“, bylinky, čaje, energetické nápoje – patří sem taky.
- Zapiš do `leky.json` s `typ: "doplnek"` a `slozky[]`.

## Kolo 4 – životní styl
- **Pohyb a sezení** – čísla pro Prevenci a simulace (bez nich začínají odhadem nebo u světového průměru). Stačí odhad
  (`puvod: odhad`), ulož do profilu přes `zapis.py`. Sezení a posilování dej **na výběr kliknutím v jednom okně**
  (Zásady); pásmo se zapíše jako text, web z něj vezme střed:
  - **sezení** za den (práce + volno): „méně než 4 h“ / „4–6 h“ / „6–8 h“ / „8 h a víc“ → `sezeni_hodin_denne`
    `3` / `"4–6"` / `"6–8"` / `"≥ 8"` (stejná pásma jako simulace Sezení);
  - **posilování** týdně (činky, stroje, cviky s vlastní vahou, kruhový trénink): „vůbec“ / „do 30 min“ /
    „30–60 min“ / „víc než hodinu“ → `posilovani_min_tydne` `0` / `"15–30"` / `"30–60"` / `90` (0 = neposiluje;
    bez údaje Prevence posilování nehodnotí);
  - jaký pohyb dělá a jak často, jeho slovy (jedna věta) → `pohyb`, a z toho kolik minut denně se **svižně hýbe**
    (zrychlí se dech: rychlá chůze, kolo, zahrada) → `pohyb_svizny_min_denne` (číslo) – nedoptávej se zvlášť, co už řekl;
  - zmíní-li běh: tempo nebo rychlost → měření `beh_rychlost` (km/h) a `beh_aspon_1x_tydne`; jinak `false`;
  - **kroky** jen tehdy, když je měří telefon nebo hodinky → měření `kroky` (měsíční průměr).
- **Od 65 let – pády** (každého, `kosti.md` → Od 65 let): tři otázky (pád za poslední rok, nejistota při chůzi, strach
  z pádu) → `pady_12m`.
- **Čísla pro simulace** (web → Simulace; bez nich začínají u světového průměru). Ptej se jednoduše, stačí odhad
  (`puvod: odhad`), a ulož do profilu přes `zapis.py`:
  - ze sezení (výše) kolik ve volném čase **vsedě nebo vleže u obrazovky** (TV, mobil, počítač mimo práci) → `obrazovka_hodin_denne`
    (simulace Obrazovka na stránce Co kdyby);
  - jen když o jídlo stojí: jak běžně jí (maso, uzeniny, pečivo, zelenina a ovoce, sladké, slané) → Claude odhadne denní
    gramy a uloží `nasycene_tuky_g_denne`, `sul_g_denne`, `vlaknina_g_denne`, `volne_cukry_g_denne`,
    `ovoce_zelenina_g_denne`, `uzeniny_g_denne` (`puvod: odhad`; simulace Jídlo) – odhad mu řekni a nech ho opravit;
  - **zelenina nebo ovoce každý den?** → vstup FINDRISC `zelenina_ovoce_denne` v `hodnoceni.json` („ano → 0“ / „ne → 1“), skóre přepočítat.
- **Práce:** sedavá / stojící / fyzická (na výběr kliknutím), směny → `prace`. Hodiny sezení už jsou výše.
- **Spánek:** kdy chodí spát a vstává, kvalita, probouzení, chrápání nebo zástavy dechu (ví partner?), denní ospalost.
- **Strava:** běžný den (24hodinový záznam – co včera snědl a vypil), pravidelnost, káva.
  **Stravovací omezení** – stejně jako u témat se ptej, **co nejí nebo nechce v jídelníčku** (ne „co jíte“).
  Věta: „Je nějaké jídlo, které nejíte nebo ho nechcete v jídelníčku? Třeba kvůli dietě (vegetarián, bez lepku…),
  nesnášenlivosti (laktóza…) nebo prostě proto, že vám nechutná.“ Pak jen upřesni, co z odpovědi vyplývá (např. ryby
  kvůli omega-3).
  **Jak často (4 otázky na četnost, jen když o jídlo stojí):** „Jak často jíte nebo pijete: hotová a instantní jídla
  (polotovary, fast food) · slazené nápoje (limonády, energetické nápoje, slazený čaj) · uzeniny (salám, párky, šunka,
  slanina) · sladkosti a slané pochutiny (sušenky, tyčinky, chipsy)?“ Odpověď na každou: denně / několikrát týdně /
  nejvýš jednou týdně / skoro nikdy. Slovo „ultrazpracované“ v otázce **nepoužívej** (laik ho chápe každý jinak) –
  ptej se na konkrétní skupiny, které mají i konkrétnější doklady (uzeniny a rakovina tlustého střeva, slazené nápoje
  a cukrovka, váha). → profil `strava_cetnost` (`data.md`). Vyjde-li „denně“ nebo „několikrát týdně“, promítni to do
  jídelníčku jako zásadu se zdrojem (výměna za podobné jídlo, ne zákaz); ultrazpracované jako celek jen jako
  souvislost ze studií (pozorovací, ne důkaz příčiny), ne jako diagnóza. Odhad gramů pro simulaci Jídlo (výše) může
  z odpovědí vycházet.
  → profil `strava_omezeni`: typ (vegan, vegetarián, pescetarián, bez lepku…), nesnášenlivosti
  (laktóza…), co nejí (ryby, mléčné výrobky, maso…) a proč (chuť, zdraví, přesvědčení). Z toho **možné nedostatky
  jen se zdrojem** (NIH ODS fact sheets, EFSA, SZÚ – např. vitamin B12 u veganů, omega-3 bez ryb, jód, vápník, železo)
  a jen jako „stojí za ověření“, ne diagnóza. Ovlivní zásady stravy i hodnocení doplňků.
- **Psychika:** PHQ-2 a GAD-2 (4 krátké otázky na poslední 2 týdny – viz níže), hned potom nabídni **WHO-5** (5 otázek
  o pohodě, viz níže) a zeptej se, jestli chce výsledky vidět na webu (`web_psychika`, ano/ne – citlivé, web je i v mobilu).
  Obojí dobrovolné; odmítnutí zapiš do STAV.md „Odmítnuto“ a nepřipomínej. Stres.

PHQ-2 / GAD-2 (0 = vůbec, 1 = několik dní, 2 = víc než polovinu dní, 3 = skoro každý den):
1. Malý zájem nebo potěšení z činností. 2. Pocit sklíčenosti, deprese nebo beznaděje.
3. Nervozita, úzkost nebo napětí. 4. Neschopnost přestat se strachovat nebo to ovládat.
Součet 1+2 ≥ 3 nebo 3+4 ≥ 3 → doporuč probrat s praktickým lékařem / psychologem (není to diagnóza).
**Bezpečnostní krok:** při součtu 1+2 ≥ 3 se citlivě zeptej i na myšlenky na sebepoškození nebo na to, že by bylo
lepší nežít (otázka 9 dotazníku PHQ-9). Ano → hned a jednou větou krizová linka (ČR **116 123**, akutně **155**,
jinde `tisnova_cisla`), nabídni pomoc s dalším krokem a dál nic jiného neřeš.
Výsledky do `data/dotazniky.json` – na web nejdou.
**Navazující PHQ-9 (dobrovolně):** při součtu 1+2 ≥ 2 nabídni celý PHQ-9 (9 otázek o posledních 2 týdnech, 0–27 bodů).
Dvoukrokový postup PHQ-2 ≥ 2 → PHQ-9 ≥ 10 zachytí stejně lidí jako samotný PHQ-9 a méně často plaší zbytečně
(Levis 2020, PMID 32515813). Pásma 5 / 10 / 15 / 20 = mírné / střední / středně těžké / těžké příznaky (Kroenke 2001,
PMID 11556941) – **není to diagnóza**. Od 10 bodů doporuč praktika nebo psychologa; kladná otázka 9 → bezpečnostní krok
výše bez ohledu na součet. Znění otázek ber z oficiální české verze (phqscreeners.com) – nepřekládej z paměti. Ulož
`{nastroj: "PHQ-9", odpovedi: [9 čísel], skore}`; opakovat nejdřív za 2–4 týdny. GAD-7 zatím ne – hranici pro lékaře
se nepodařilo ověřit v plném textu.

**WHO-5 (duševní pohoda, volitelně – při vstupním rozhovoru v kole s psychikou, pak při čtvrtletní revizi):** 5 tvrzení
o posledních 2 týdnech (0–5 bodů: 5 celou dobu, 4 většinu doby, 3 více než polovinu doby, 2 méně než polovinu doby,
1 občas, 0 nikdy; přesné znění v `tools/web.py` `WHO5`, zdroj `who5_2024`). Hrubé skóre 0–25, procenta = × 4. Pod 13 (pod 50 %)
= nízká pohoda → doporuč probrat s praktickým lékařem / psychologem; odpověď 0–1 u kterékoli položky taky stojí za
rozhovor; změna o 10 % a víc je významná. Ulož `{nastroj: "WHO-5", odpovedi: [5 čísel], skore: <hrubé>}`.
Vyplněno na webu: uživatel vloží řádek „WHO-5 RRRR-MM-DD: a, b, c, d, e (h/25)“ (tlačítko „Zkopírovat pro Claude“) →
ověř součet, ulož s tímto datem a `puvod: "pamet"`, krátce okomentuj (hranice 50 %, změna proti minule).
Výsledky na webu jen se souhlasem: profil `web_psychika` `{hodnota: true}` (pak i položka v menu); bez něj web
ukazuje jen dotazník k vyplnění pro sebe a krizové linky. Licence WHO-5 je nekomerční (CC BY-NC-SA 3.0 IGO).

## Kolo 5 – doplňující
- **Očkování** s daty (očkovací průkaz – fotka): tetanus, žloutenky, klíšťová encefalitida, chřipka, covid, pneumokok,
  HPV, pásový opar, cestovní.
- Krevní skupina a Rh.
- **Dárcovství** (nabídni jako téma, ne povinnost): daruje krev nebo plazmu (jak často, kdy naposledy – ovlivňuje železo
  a ferritin)? Je v registru dárců kostní dřeně? Když ne a zajímá ho to: podmínky (věk, váha, nemoci a léky, které brání;
  věková hranice pro zápis do registru dřeně) dohledej z oficiálních zdrojů (ČR: transfuzní služby, Český národní registr
  dárců dřeně), ne z paměti, a dej odkaz, kde se přihlásit. Dárce: ferritin hlídat, data odběrů do plánu jen na přání,
  příspěvky pojišťovny pro dárce a odpočet z daní (ověř). Odpověď → profil `darcovstvi` (např. „krev 4× ročně, registr dřeně ano“).
- Kosmetika a přípravky na kůži/vlasy s účinnými látkami (retinoidy, minoxidil, hormonální krémy, opalovací krémy).
- **Lékaři:** praktik, zubař, specialisté – jméno, pracoviště, kdy naposledy. Do `lekari.json`.
- Kdy byl naposledy na preventivní prohlídce, odběrech, u zubaře; jaké screeningy absolvoval.
- Kontakt v nouzi (jméno a vztah – telefon jen pokud chce mít Kartu pacienta) → profil `kontakt_nouze`
  („Jana Nováková (dcera), 777 …“); web ho ukáže jen na Kartě pacienta.

## Data z aplikací (volitelné, jednorázově)
Má-li uživatel data v aplikaci (Strava, Garmin Connect, Samsung Health, Apple Zdraví, Kalorické tabulky), může je
**jednou vyexportovat jako soubor** (žádné propojení účtů ani API). Postup exportu a formát **ověř při zpracování**
v nápovědě dané aplikace – mění se. Soubor do `dokumenty/exporty/RRRR-MM-DD_<aplikace>.<přípona>` (mimo git).
Do dat jen **souhrny**: váha a obvod pasu → `mereni.json` (s datem, `puvod: doklad`), pohyb → týdenní průměr minut
a počet tréninků do profilu `pohyb`, kroky → měsíční průměr. Ne každý záznam zvlášť – data mají zůstat přehledná.

## Sezónní připomínky (při čtvrtletní revizi)
Navrhni úkoly do `plan.json` (`typ: "ukol"`, `od: "skill"`) jen pro témata, která uživatel povolil, a s ověřeným
aktuálním zdrojem (každý rok znovu – doporučení se mění):
- **podzim:** očkování proti chřipce (a covid podle aktuálního doporučení MZ/SZÚ pro sezónu); vitamin D v zimě,
  pokud je to v jeho doporučeních;
- **listopad – Movember** (osvěta mužského zdraví): samovyšetření varlat, prevence prostaty podle věku – jen muži
  s povoleným tématem;
- **jaro:** klíšťata – očkování proti klíšťové encefalitidě (přeočkování podle schématu vakcíny);
- **konec roku:** příspěvky zdravotní pojišťovny z fondu prevence (termíny žádostí ověř na webu pojišťovny).

## Po rozhovoru
Celkové vyhodnocení (SKILL.md). Seznam chybějících dokladů a vyšetření ulož do STAV.md jako „Chybí“.
