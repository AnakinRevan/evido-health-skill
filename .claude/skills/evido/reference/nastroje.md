# Nástroje a ukládání

Spouštěj z kořene repozitáře: `python -I -X utf8 .claude/skills/evido/tools/<nástroj>.py` (bez `-X utf8` se na Windows
rozbije čeština). Každý nástroj má nápovědu `--help`. Cesty `data/…`, `pracovni/…`, `web/…` jsou relativní k osobní
složce `personal-data/` (nástroje ji najdou samy od aktuální složky výš).

| Nástroj | K čemu | Kdy |
|---|---|---|
| `zapis.py` | jediný způsob zápisu do `data/*.json` (vstup napiš nástrojem Write do `pracovni/`); od zápisu `cil` po každém zápisu sám přestaví web a ohlásí, neběží-li server (`--bez-webu` = vynechat, u dávky) | každý zápis |
| `kontrola.py` | schéma, číselníky, odkazy na zdroje a lékaře, zakázané zdroje, termíny; `--stare` = údaje starší než rok | po každé větší změně; před uložením 0 chyb; `--stare` na otázku „co aktualizovat“ |
| `pdf_text.py` | text z PDF zprávy, rovnou začerněný (`zacerneni.py`); vypíše jen počty zakrytých údajů | nová zpráva |
| `zacernit.py` | začernění osobních údajů v textu (rodné číslo, číslo pojištěnce, IBAN, telefon, e-mail, adresa, datum narození; jméno a adresa uživatele podle solených hashů v `zacerneni.json`): `nastavit` – **spouští uživatel sám** v terminálu (Claude mu dá příkaz, nikdy ho nespouští a údaje nežádá), `stav`, `text <soubor>` začerní textový soubor na místě, `obrazek <soubor|složka>` fotku nebo sken přes lokální OCR (Tesseract) → návrhy zakrytí, výběr uživatele v prohlížeči (běžící `web.py serve`; návrhy vypnout, vlastní přidat) → kopie v `pracovni/zacernene/<id>/` (originál ani `pracovni/kontrola/` neotevírej, kopii čti až po „hotovo“); `--auto` = bez okna, jen když uživatel zvolil automaticky | `stav` před první zprávou; `text` u vloženého textu nebo přepisu |
| `foto.py` | fotky zpráv z mobilu: HEIC → JPG, miniatury, spojení stránek do PDF | fotky papírů |
| `davky.py` | součet stejných látek přes doplňky a léky proti horním hranicím EFSA | každá změna doplňků |
| `pubmed.py` | `overit <PMID>`, `zdroje` (všechny zdroje s PMID), `hledat` (obecný dotaz, `--mesice` – výchozí 60 u přehledů, 12 u ostatních, 0 = bez omezení – a `--typ`), `abstrakt`; OpenAlex `autor "<jméno>"`, `prace <id>`; ClinicalTrials.gov `registr "<dotaz>"` (`--stav`) | ověření citace, novinky, kdo to tvrdí |
| `sukl.py` | `hledat "<název a síla>"` (kód SÚKL, ATC skupina, výdej), `letak <kód>` (stránka přípravku, odkazy na PIL a SPC; `--text` vypíše bod 1 příbalové informace) – posílá jen název léku, nikdy osobní údaje | lék z lékárny: kód SÚKL a „co to je“ do leky.json |
| `web.py` | `build` → `web/dist/`, `serve` → http://127.0.0.1:8765 (běžící server převezme nový build) | po změně dat |
| `claude_ai.py` | `vse` → `personal-data/claude-ai/`: ZIP skillu pro claude.ai (bez osobních dat), otisk dat `evido-data-RRRR-MM-DD.json` (`--s-prepisy`), pokyny Projektu; `rozbal <otisk>` v claude.ai poskládá pracovní kopii dat. Nic neodesílá – nahrává uživatel (`claude-ai.md`) | uživatel chce Evido jako Projekt v aplikaci Claude; po větší změně dat znovu `data` |
| `chat.py` | prototyp: okno chatu (tlačítko „Chat“) na lokálním webu (`web.py serve`, `POST /api/chat`) spustí Claude Code bez okna (`claude -p`, stream) v kořeni repa; povolené jen nástroje skillu, čtení, web a zápis do `personal-data/pracovni/`, ostatní se zamítne (nikdo nemůže potvrdit); server pouští jen Host + Origin 127.0.0.1/localhost s hlavičkou `X-Evido`. Na nasazeném webu se tlačítko neukáže. Claude Code hledá v PATH, `EVIDO_CLAUDE` nebo v rozšíření VS Code | spouští `web.py serve`; ručně `chat.py "otázka"` |
| `chat_akce.py` | serverová část chatu (volá ji `web.py serve`): nahrání zprávy (`dokumenty/prijato/`), začernění do `pracovni/kontrola/<id>/`, náhled, ruční dočernění, schválení → `pracovni/zacernene/<id>/` (teprve to Claude čte), karty návrhů a jejich provedení/vrácení (`git revert`) | jen přes web |
| `aktivita.py` | data z hodinek a telefonu: `apple <export.zip>` = export ze Zdraví v iPhonu → denní souhrny (kroky, spánek, klidový tep, HRV, VO2max, váha) do `data/aktivita.json` (čte jen export.xml, postupně, nic neposílá; opakované načtení dny přepíše), přestaví web; `prehled` = průměry za 30 dní | uživatel dá ZIP / zmíní Zdraví, hodinky |
| `prouzek.py` | močový testovací proužek (URS-14 …): `polozky` = políčka a hodnoty; `zapsat <datum> leu=neg … --znacka URS-14` = záznamy „Moč – … (proužek)“ v jazyce uživatele s normou a příznakem do `laborator.json` (výklad `prouzky.md`); `foto <fotka> [--profil urs14|urs11|urs10] [--kontrola obr.jpg]` = odečet z fotky vedle stupnice → návrh příkazu `zapsat`, nic nezapisuje | výsledek proužku |
| `navrh.py` | Claude v chatu jen **navrhne** uložení do historie (`ulozit`) nebo smazání záznamu (`smazat <soubor> <id>`); uživatel rozhodne kartou v okně, provede server | jen z chatu |
| `spustit.py` | spouštěč na dvojklik (`Evido.bat` / `Evido.command` v kořeni): knihovny, založení `personal-data/`, build, server, prohlížeč | uživatel bez VS Code |
| `vzhled.py` | kontrola webu podle `design.md` v prohlížeči (přetékání, úzké sloupce, dotykové cíle, kontrast v obou režimech, verzálky, typová řada, menu); `--vse` všechny stránky. Potřebuje Playwright (`instalace.md`) | po změně vzhledu ve `web.py` |
| `preklad.py` | jen když uživatel chce rozhraní ve svém jazyce: `vytahni <jazyk>` (anonymní stavba) → přeložit → `chybi <jazyk>` musí hlásit 0; texty závislé na datu (za {0} dní / měs. / let) přelož ve všech variantách najednou – jinak chybí až v den, kdy se objeví | po změně textů ve `web.py` |
| `nasadit.py` | mobil: Cloudflare Pages jen za Cloudflare Access (`zalozit`, `over`, `nahrat`; ověří ochranu před i po nahrání; `heslo` – spouští uživatel – zapne šifrování kopie vlastním heslem; záznamy `citlive: true` vynechá – kopii pro mobil staví zvlášť). Postup `reference/mobil.md` | „nasaď“, po změně dat, je-li zapnutý mobil |
| `zaloha.py` | volitelná šifrovaná záloha (7-Zip, AES-256): `vytvor`, `over`, `obnov`. **Spouští uživatel sám** – heslo nikdy nežádej ani neukládej | 1× měsíčně, je-li zvolená |
| `zalozit.py` | založí `personal-data/` ze šablony (a spustí `zamky.py`); `--cil <složka>` založí jinde (testovací uživatel) | první spuštění |
| `zeme.py` | balíček země (`zeme/<ISO>/`: pravidla prevence + zdroje, typ `guideline_narodni`): bez argumentu vypíše dostupné (DE, SK – beta), `zeme.py DE` nahradí pravidla jiných zemí v `pravidla_prevence.json` a doplní zdroje | po zápisu `zeme` v profilu (rozhovor) a po aktualizaci skillu |
| `preklad.py` (oficiální jazyky) | `pokryti de\|en\|sk` – chybějící a zastaralé překlady napříč testovacími osobami (musí být 0); `prohlizec de\|en\|sk` – česká slova, která po spuštění skriptů zůstala na stránkách (Playwright; hra Víc, nebo míň? se v de/en/sk nenabízí a přeskočí se). Osoba z jiné země dostane v `pokryti` balíček své země (`zeme.py`). `pokryti` hlídá i `testy.py`. Staví z anonymních dat, takže text, který vznikne jen ze skutečných čísel nebo podle dnešního data (značka „ověřit“, skloňování dní), nevidí – takový text přelož ručně do všech tabulek a přidej do `JEN_S_DATY` v `preklad.py` | po změně textů ve `web.py` |
| `zamky.py` | tvrdé zámky soukromí – git hooky: push repa skillu jen s čistou `publikuj.py kontrola --push`, push osobní složky nikdy; cizí hook nepřepíše. `stav` = jen vypsat (kód 1, když zámek chybí). Druhá vrstva: `ask`/`deny` v `.claude/settings.json` (`instalace.md`) | začátek konverzace `stav`; po založení gitu osobní složky |
| `adresy.py` | převod českých názvů stránek v kódu na anglické adresy webu (`hry.html` → `/games`) a `_redirects` pro staré adresy | používá `web.py`, `nasadit.py`, `testy.py`; novou stránku sem doplnit |
| `testy.py` | automatický test na vymyšlených uživatelích (`tests/`, `reference/testy.md`) | po změně nástrojů nebo webu |
| `publikuj.py` | `kontrola`: nic osobního ve veřejném repu skillu – musí hlásit „čisto“. Spouštěj bez roury (`> soubor; rc=$?`) a ukládej jen při kódu 0 – přes `\| tail` se „STOP“ ztratí. `kontrola --push [<remote/větev>]` navíc projde přidané řádky a zprávy všech commitů, které by šly ven (`git log -p <remote>..HEAD`, bez remote celou historii), a vypíše změněné obrázky v `docs/` – ty projdi očima (osobní údaj v historii se musí odstranit přepsáním historie ještě před pushem) | před uložením změn skillu; `--push` před každým pushem |
| `ikony.py` | ikony a logo (`web_assets/ikony/`) | změna loga |
| `ikony_jidel.py` | vlastní ikony potravin hry „Víc, nebo míň?“ ve stylu Fluent 3D: `kresli [id]` (z `web_assets/hra/kalorie_tvary.json`), `nahled` (přehled ke kontrole očima), `kontrola` (ikony existují, SVG sedí s tvary, zástupné ikony) | nová potravina ve hře, změna tvarů nebo stylu |

## Hra „Víc, nebo míň?“: ikony nových potravin
- Ikona musí ukazovat **tu potravinu**, ne jinou (maliny ≠ jahoda, květák ≠ brokolice). Přesná ikona z Fluent Emoji 3D
  (`kalorie_ikony/*.webp`) má přednost; u hotového jídla stačí obecná (miska, talíř), když nepředstírá jiné jídlo.
- Nemá-li Fluent přesnou ikonu: tvary do `kalorie_tvary.json` (prvky `tvar`, `kruh`, `hrbol`, `list`, `stonek` – viz
  `ikony_jidel.py --help`), pak `kresli <id>` a `nahled` – výsledek zkontroluj očima na světlém i tmavém pozadí.
  Kresli velké tvary: drobné tmavé detaily (otvory, zrníčka) styl zešedne a v ~100 px zmizí.
  Barevné koule, čtverce a košík jsou jen dočasní zástupci; `kontrola` je hlásí, dokud nemají vlastní ikonu.
- Po přidání potravin vždy `ikony_jidel.py kontrola` (0 chyb).

## Web
Vzhled se řídí Microsoft Fluent 2 – pravidla a postup při nejistotě v `reference/design.md`.
Lokální, bez CDN, jen 127.0.0.1 (`serve` odmítne jinou hlavičku Host než `127.0.0.1:<port>` / `localhost:<port>` –
ochrana před DNS rebinding); poškozený JSON v `data/` build zastaví (tiché vynechání by z webu i karty pacienta smazalo
údaje); odkazy fungují i na prostém statickém serveru (`python -m http.server`) – navigace bez načtení stránky zkusí
adresu bez `.html` a při chybě původní. Zkušební části (hra Pod nůž!) se sestaví jen s `EVIDO_ZKUSEBNI=1` (testy ho
nastavují samy), do vydání nepatří; dotazníky o psychice se zobrazí jen se souhlasem (profil `web_psychika`). Stránky:
přehled, doporučení, plán, karta pacienta A4, zprávy, laboratoř s grafy, léky a doplňky, očkování a prevence, diagnózy,
rodinná anamnéza, lékaři, tělo a kondice, potíže a příznaky, strava (zásady a kolik jíst), rizika, simulace, hry, Z výzkumu (novinky
a mýty a fakta s filtry a hledáním), slovníček, zdroje, nastavení, „Jak to funguje“, hledání (výskyt hledaného slova
se ve všech hledáních zvýrazní – `design.md` → Hledání).
- **Slovníček:** obecné pojmy `web_assets/slovnik.json` (veřejné), pojmy z dat uživatele `personal-data/slovnik.json`.
  Volitelné pole `heslo` = jak je pojem zařazený ve slovníčku: u diagnóz a odborných spojení podstatné jméno, čárka,
  přívlastek („Vřed, žaludeční“ → pod V; „Cholesterol, celkový“). Ustálená spojení, která lidé hledají celá („krevní
  obraz“, „horní hranice“), heslo nepotřebují. Hledání najde všechny tvary z `termy`.
- **Jazyk webu:** rozhraní je česky. V jazyce uživatele (profil `jazyk_webu`, jinak `jazyk`) je jen tehdy, když existuje
  `web_assets/preklady/<jazyk>.json` (vytvoří ho Claude na přání uživatele – `rozhovor.md` → „Jazyk a země“); podtitulek
  loga je v jazyce uživatele vždy (`PODTITUL` ve `web.py`, jinak profil `nazev_aplikace`). Česky mluvící uživatel s tabulkou
  `en.json` dostane i anglickou verzi do `dist/en/` a přepínač v Nastavení. Data uživatele se nepřekládají – zapisuj je
  rovnou v jeho jazyce.

### Společné funkce webu (použij je, nepiš nové)
- `lab_klic(parametr)` – jeden název pro stejný parametr z různých laboratoří (graf, mapa, dlaždice, změny).
- Příznak mimo normu se doplní při načtení dat (H/L z mezí) – stačí číst `priznak`.
- `dg_nazev(x)` – laický název diagnózy (`laicky`, jinak `nazev`); karta pacienta a list na návštěvu nechávají odborný.
- `plneni_zasady(x)`, `kdy(datum)`, `stari(datum)`, `cislo(x)`, `chip(text, třída)` – plnění zásady, termín, stáří
  údaje, číslo s čárkou, štítek. Odvozené údaje (poslední preventivka, výška, naposledy u lékaře, nárok) web počítá
  z primárních dat – v profilu je ručně neaktualizuj (`zpravy.md` → Navazující údaje).

## Ukládání
- Má-li `personal-data/` vlastní soukromé git repo: po každém kroku `git -C personal-data add -A` a commit
  (originály v `dokumenty/` jsou v jeho `.gitignore`). Jinak data chrání synchronizovaná složka (`rozhovor.md` → „Kde budou data“).
- Je-li zapnutý mobil (`web/cloudflare.json`), po změně dat i `nasadit.py nahrat` – jinak má mobil starou verzi.
- **Příklady ve veřejných souborech** (CHANGELOG, návody, komentáře v kódu) vymýšlej obecné – nikdy z dat uživatele,
  ani jeho diagnózu jako ukázku („Vřed, žaludeční“, ne to, co má on).
- **Deník** `data/research_log.md`: každé sezení řádek (co, z jakých zdrojů, závěr – i „nenalezeno“).
- **STAV.md** do ~40 řádků: stav rozhovoru, rozpracované, dohody s uživatelem; staré věci do deníku.
