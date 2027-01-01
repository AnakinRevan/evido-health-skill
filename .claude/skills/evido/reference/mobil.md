# Aplikace v mobilu – „nasaď“ (Cloudflare Pages + Access, instalace na plochu, zámek otiskem)

Spouštěcí věty: „nasaď“, „chci to v mobilu“, „aplikace do telefonu“, „otevřít z mobilu“. Cíl: člověk bez technických
znalostí udělá jen to, co udělat musí sám (účet, přihlášení, kód z e-mailu). Všechno ostatní děláš ty.
Ověřeno v praxi 2026-12-02 (Android; iPhone podle dokumentace, neotestováno).
**Zkušební funkce** (v0.1.0): řekni to uživateli předem – postup v rozhraní Cloudflare se mění a může se zaseknout;
potřebuje účet Cloudflare a Node.js (`instalace.md`).

## Psát Claudovi z mobilu (Remote Control) – bez nasazení
Spouštěcí věty: „chci se ptát z mobilu“, „psát z telefonu“, „Evido v aplikaci Claude“. **Jiná věc než „nasaď“:**
nasazený web je jen na prohlížení; Remote Control dá do telefonu celý rozhovor s Claudem – zápis, web i nasazení –
a data přitom zůstávají na počítači (nic se nenahrává do Cloudflare). Obojí jde i spolu.
Zdroj: https://code.claude.com/docs/en/remote-control.md (ověřeno 2026-12-27 podle dokumentace, v praxi neotestováno).
- **Podmínky:** placený tarif Claude (Pro a vyšší) a přihlášení účtem claude.ai (`/login`; API klíč nestačí). Počítač
  musí běžet a relace být spuštěná – když počítač usne nebo se terminál zavře, telefon se nepřipojí.
- **Postup (uživatel sám, interaktivní):** v terminálu ve složce Evido spustit `claude remote-control` a terminál nechat
  otevřený (jinak `claude --remote-control` pro běžnou relaci, nebo `/remote-control` uvnitř už běžící relace
  v terminálu). Pak v mobilu otevřít aplikaci Claude (nebo claude.ai/code) a vybrat tu relaci. Psát normálně – skill,
  data i nástroje jsou ty z počítače.
- Potřebuje Claude Code v terminálu (CLI); kdo ho nemá, instalace podle https://code.claude.com/docs – postup nehádej.
  Zda jde Remote Control spustit i z rozšíření ve VS Code, dokumentace neuvádí → doporuč terminál.
- **Soukromí:** stejné jako u běžného Claude Code – rozhovor jde přes Anthropic, soubory zůstávají na počítači.
- **Povolení příkazů:** pravidla z `.claude/settings.json` platí dál; jak se v telefonu potvrzují ostatní příkazy,
  dokumentace nepopisuje → při prvním použití to s uživatelem vyzkoušej a řekni mu, ať u nejasného příkazu odmítne.

## Evido jako Projekt v aplikaci Claude (bez zapnutého počítače)
Jen pro čtení: skill + otisk dat v Projektu na claude.ai, zápis zůstává doma. Příprava a chování: `claude-ai.md`.

## Evido v aplikaci Claude Desktop (místo VS Code)
Pro neprogramátory přívětivější než VS Code: aplikace Claude pro Windows a macOS má záložku **Code**, která pracuje
s místní složkou (https://code.claude.com/docs/en/desktop.md). Postup: záložka Code → otevřít složku Evido → psát
stejné věty („začneme“, „otevři web“). Skill ze složky `.claude/skills/` se načte stejně jako ve VS Code.

## Než začneš
- Rozhodnutí z „Kde budou data“ (`rozhovor.md`): mobil ano/ne a **co ze zpráv: originály, jen začerněné
  kopie (u zpráv z fotek), nebo jen přepis?** (profil `ulozeni.pdf_online`: `true` / `"zacernene"` / `false`). Bez výslovného
  souhlasu nic nenahrávej. Řekni férově: kopie webu bude uložená u Cloudflare a chrání ji přihlášení; **doporuč
  šifrování vlastním heslem** (krok 7a) – pak Cloudflare vidí jen nečitelná data. **Záloha to není** (tabulka v `rozhovor.md`).
- Proč Cloudflare: ochrana přihlášením (Access) je zdarma do 50 uživatelů. Netlify ji má jen placenou → nepoužívat.
- Proč ne APK: obal kolem webu komplikuje přihlášení přes Access, každá změna = nové sestavení. Instalace webu na
  plochu (PWA) dá totéž: ikona, celá obrazovka, zámek otiskem.

## Postup (kdo co dělá)
Každý krok uživateli popiš jednou krátkou zprávou a počkej na „hotovo“. Interaktivní příkazy mu dej k ručnímu spuštění
v terminálu VS Code (předpona `!` tam nefunguje).

1. **Uživatel: účet Cloudflare** na dash.cloudflare.com – **soukromý e-mail** (ne firemní).
   - **Ověřit e-mail** (odkaz v uvítacím e-mailu). Bez toho API hlásí `Your user email must been verified [code: 8000077]`.
   - Doporuč: My Profile → Authentication → **Mobile App Authentication** (kód z aplikace; samotné kódy e-mailem
     jsou slabší) + **Backup codes** uložit do správce hesel.
2. **Ty: wrangler** (nástroj Cloudflare) – `npm i -g wrangler` (Node přes fnm, cesta v `CLAUDE.md`; `npx` se zasekává).
3. **Uživatel: `wrangler login`** v terminálu (otevře prohlížeč, povolí). Na Windows s fnm:
   `$env:PATH="C:\Users\<uživatel>\AppData\Roaming\fnm\node-versions\v22.15.0\installation;$env:PATH"; wrangler login`
4. **Ty: `nasadit.py zalozit`** – nehádatelný název (`evido-<10 hex>`), prázdný projekt, `web/cloudflare.json`.
   Wrangler 4.17x jinak „deleguje Pages na Workers“ a selže → nástroj zakládá s `--force` (jen při založení).
5. **Ochrana Access – uděláš ty v okně prohlížeče** (viz níže). Uživatel se v otevřeném okně jen přihlásí do Cloudflare
   (heslo a kód zadává sám, ty je nevidíš ani nežádáš). Když to automatizace nezvládne, proveď ho stejnými kroky
   ručně a nech si posílat snímky obrazovky.
6. **Ty: `nasadit.py over`** → všechny stránky s daty „přesměrováno na přihlášení“, 6 souborů aplikace „veřejné“.
   Dokud to neplatí, **nic nenahrávej** (`nahrat` to sám odmítne).
7a. **Uživatel: `nasadit.py heslo`** v terminálu (doporučeno; heslo zadává sám, ty ho nevidíš ani nežádáš).
   **Předem vysvětli**, ať ho nepřekvapí dvě přihlášení: v telefonu nejdřív přihlášení Cloudflare (e-mail a kód –
   pustí dovnitř jen jeho), pak jeho vlastní heslo k datům (odemkne je; bez něj by kopii mohl číst i Cloudflare nebo
   kdokoli s přístupem k jeho účtu Cloudflare). Heslo jen jednou na zařízení, potom stačí otisk prstu / Face ID.
   `python -I -X utf8 .claude/skills/evido/tools/nasadit.py heslo`. Aspoň 10 znaků, nejlépe 3–4 slova; obnovit nejde
   (zapomenuté = nové heslo a znovu nahrát). Od teď `nahrat` kopii zašifruje (AES-256-GCM, klíč z hesla PBKDF2-SHA256
   600 000 kol, `web_assets/sifra/`): stránky, index hledání, originály zpráv a kalendář; obecné soubory (písma, 3D
   model, ikony) ne. Neznámý soubor = chyba a nic se nenahraje. Klíč (ne heslo) je v `web/sifra.json` (mimo git).
   „Zašifruj mobil“ / „nové heslo pro mobil“ = tento krok + `nahrat`. Vypnout: `nasadit.py heslo --vypnout`.
7. **Ty: `nasadit.py nahrat`** – sestaví, ověří před i po nahrání (i adresu nasazení `xxxx.projekt.pages.dev`).
8. **Uživatel v telefonu:** instalace a zámek (viz níže). Požádej ho o test „cizím“ e-mailem – kód nesmí pustit dovnitř.
9. Zapiš do STAV.md adresu a že běží. Od teď **po každé změně dat `nasadit.py nahrat`** (jinak má mobil starou verzi).

## Nastavení Access v okně prohlížeče (Playwright)
Otevři `https://one.dash.cloudflare.com/`, uživatel se přihlásí, pak naviguj přímo na
`https://dash.cloudflare.com/<account_id>/one/access-controls/...` (account_id je v adrese po přihlášení).
1. **Metody přihlášení** (Integrations → Identity providers, nebo Access controls → Overview → „Manage authentication
   settings“ → Add new): **One-time PIN** (kód e-mailem) – Save. **Nic dalšího nepřidávej** (Passkeys ani jiné) –
   přihlášení má být jen kódem e-mailem; otisk prstu řeší zámek v aplikaci. Metodu „Cloudflare“ (účet Cloudflare)
   smazat nejde, proto se omezí v aplikaci (krok 3).
2. **Politika „Only me“** (`.../access-controls/policies/add`): Action **Allow**, Include → **Emails** → e-mail
   uživatele (jen ten; nikdy „Everyone“). Save policy.
3. **Aplikace „Evido“** (název = text přihlašovací stránky „Log in to Evido“; `.../access-controls/apps` → Create new application → *Continue with Self-hosted and
   private*): Destinations – řádek 1 Domain `<projekt>.pages.dev` (subdoména prázdná); řádek 2 Subdomain `*`, Domain
   `<projekt>.pages.dev` (chrání i adresy jednotlivých nasazení). Policy „Only me“. Authentication: **Accept all identity providers
   VYPNOUT**, vybrat jen **One-time PIN** (zapne se „Apply instant authentication“ – přihlášení rovnou ukáže pole
   pro e-mail). Session duration 1 month. Create. Před uložením zkontroluj sekci Preview: 1 politika, 2 adresy.
4. **Politika „Soubory aplikace“**: Action **Bypass**, Include → **Everyone**.
5. **Aplikace „Evido - instalace aplikace“**: 6 řádků, Domain `<projekt>.pages.dev`, subdoména prázdná, **Path**:
   `manifest.webmanifest`, `icon-192.png`, `icon-512.png`, `icon-512-maskable.png`, `icon-180.png`, `sw.js`
   (seznam `VEREJNE` v `nasadit.py`). ⚠️ **Prázdná cesta = celý web veřejně.** Policy „Soubory aplikace“. Create.
   Bez této aplikace Chrome nestáhne manifest a ikony → vytvoří jen zástupce s ikonkou Chrome a lištou prohlížeče.
6. Hned `nasadit.py over`. Kontrola přihlašovací stránky (nová relace prohlížeče): jen „Email“ + „Send login code“.

Pasti v UI Cloudflare (2026-12): menu se často přejmenovává – řiď se názvy výše, ne pozicemi. Pole Path od 2. řádku
má jen `placeholder="Path"` (ne popisek) → `locator('input[placeholder="Path"]').nth(n)`. Výběr Domain je combobox
s jedinou volbou projektu. Výběr politiky „Add current policies“ je react-select, na který nejde běžné kliknutí
(překrývá ho jiný prvek) → posuň ho do středu obrazovky a klikni myší na souřadnice pole, napiš začátek názvu, vyber.
Tlačítko „Create“ je dvakrát (i „Create new policy“) → `button[type=submit]`.

## Telefon
- **Android (Chrome):** otevřít adresu, přihlásit se kódem z e-mailu, menu ⋮ → **Instalovat aplikaci** (když je jen
  „Přidat na plochu“, obnovit stránku). Ikona „Evido“ bez značky Chrome = správně nainstalováno.
- **iPhone (jen Safari):** Sdílet → **Přidat na plochu**. Aplikace z plochy má vlastní přihlášení (jednou znovu).
  Face ID se po otevření nespustí samo – odemyká se klepnutím na tlačítko. Kdyby po zadání kódu přihlášení skončilo
  v Safari místo v aplikaci, zapiš to do „Nápady pro skill“ (zatím neověřeno).
- **Zámek otiskem / Face ID:** Více → Nastavení → Zámek aplikace → Zapnout. Ptá se po otevření a po minutě mimo
  aplikaci, mezi stránkami ne. „Nejde to?“ zámek zruší a odhlásí (dovnitř jen novým kódem z e-mailu). Je to zámek
  obrazovky navíc – data chrání Access a zámek telefonu. Na PC jen přes `http://localhost:8765` (Windows Hello);
  na `127.0.0.1` WebAuthn nefunguje (IP adresa).
- **Pravidlo:** passkey ani jiné metody pro přihlášení u Cloudflare nenastavuj – přihlášení je jen kódem e-mailem,
  otisk prstu / Face ID = zámek v aplikaci. Chce-li uživatel otisk, proveď ho zapnutím zámku (výše), ne v Cloudflare.
- Návod pro uživatele je i na webu: Jak to funguje → „Aplikace v telefonu“ (jen když je mobil zapnutý).
- **Odhlášení:** Více → Odhlásit (`/cdn-cgi/access/logout`; lokálně se odkaz nezobrazuje).
- V telefonu se nic neukládá (service worker jen přes síť) – kromě klíče šifrované kopie: po prvním zadání hesla ho
  prohlížeč drží v IndexedDB jako nevyexportovatelný klíč (heslo už se neptá). Odhlášení a „Zrušit zámek“ ho smažou;
  po změně hesla se telefon sám zeptá na nové.

## Když něco nejde
| Příznak | Příčina → řešení |
|---|---|
| `code: 8000077` | neověřený e-mail Cloudflare → odkaz v uvítacím e-mailu |
| „Could not detect a directory…“ / delegace na Workers | starý `nasadit.py` bez `--force` při založení |
| `over`: HTTP 522 / „ochrana nenalezena“ | Access ještě není nastavený – nic nenahrávat |
| ikona s logem Chrome, nahoře lišta | chybí aplikace s Bypass pro 6 souborů (krok 5) → nastavit, zástupce smazat, nainstalovat znovu |
| `over` hlásí stránku „VEŘEJNĚ dostupnou“ | hned `wrangler pages project delete <projekt>`, pak hledat chybu (nejspíš prázdná Path v Bypass) |
| v telefonu „Špatné heslo“, přitom je správné | web nahraný s jiným heslem (po `heslo` vždy `nahrat`) / překlep → zadat znovu; zapomenuté → `nasadit.py heslo` + `nahrat` |
| `nahrat`: „neznámé soubory – nevím, jestli obsahují osobní data“ | nový druh souboru ve webu → zařadit v `zasifruj.mjs` (obecný, nebo šifrovat) – nikdy jen obejít |
| zámek „Nepovedlo se“ na PC | otevřeno přes 127.0.0.1 → použít localhost |
| kód z e-mailu nechodí | One-time PIN není mezi metodami přihlášení / politika má jiný e-mail |
| nahoře při přechodu mezi stránkami bliká vodorovná čára načítání | starý `web.py` (bez přechodu bez načítání) → přestavět a nahrát; přetrvá-li, aplikace načítá stránky postaru kvůli chybě nebo vypršelému přihlášení – otevřít znovu |
| úvodní animace při přechodu mezi stránkami, ne při spuštění | starý `web.py` (spouštění podle referreru) → přestavět a nahrát |
| lišty nebo úvodní obrazovka mají po nahrání starou barvu | Android obnovuje manifest nainstalované aplikace se zpožděním → odinstalovat z plochy a nainstalovat znovu |

## Zrušení
Na požádání: `wrangler pages project delete <projekt>` (web zmizí z internetu), v Zero Trust smazat obě aplikace,
smazat `web/cloudflare.json`, profil `ulozeni.mobil` přepsat. Texty o soukromí na webu se pak samy vrátí na „jen tento
počítač“.
