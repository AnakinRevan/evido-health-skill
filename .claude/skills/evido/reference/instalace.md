# Instalace a prostředí

## Python a knihovny
- Python 3.10+. Nástroje se spouští **`python -I -X utf8 SKILL_DIR/tools/<nástroj>.py`** z kořene projektu
  (`-I` = izolovaný režim, nenačte cizí moduly ze složky; `-X utf8` = jinak se na Windows rozbije čeština).
  **macOS a většina Linuxů mají jen `python3`** – tam vždy `python3 -I -X utf8 …`. Na Windows otevře `python` místo
  Pythonu Microsoft Store, když jsou zapnuté „Aliasy pro spouštění aplikací“ – vypnout je v Nastavení → Aplikace.
- Knihovny: `SKILL_DIR/requirements.txt` (pypdf, pillow, pillow-heif, numpy).
- **Past:** `python -I` nevidí uživatelskou složku balíčků. Když pip instaluje s `--user` (na Windows často sám,
  když nemá právo zápisu jinam), nástroj pak hlásí „chybí pypdf“, i když `pip show` tvrdí, že je nainstalovaná.
  Instaluj do hlavní instalace Pythonu:
  - Windows (PowerShell): `$env:PIP_USER='0'; python -m pip install -r .claude/skills/evido/requirements.txt`
  - macOS/Linux: `python3 -m pip install -r .claude/skills/evido/requirements.txt`. Na Debianu 12+, Ubuntu 23.04+
    a s Pythonem z Homebrew pip odmítne instalovat do systému (chyba „externally-managed-environment“, PEP 668) –
    pak virtuální prostředí v kořeni projektu: `python3 -m venv .venv`, `.venv/bin/python -m pip install -r
    .claude/skills/evido/requirements.txt` a nástroje spouštět `.venv/bin/python -I -X utf8 …` (zapiš to do
    `CLAUDE.local.md` uživatele, ať se to příště ví).
  Ověření: `python -I -c "import pypdf, PIL, pillow_heif, numpy"`.
- Bez knihoven skill funguje dál: PDF i fotky Claude přečte nástrojem Read (jen pomaleji a bez ořezu).
- **Povolení:** `.claude/settings.json` v repu povoluje bez ptaní jen `python -I -X utf8 .claude/skills/evido/tools/*`
  (Bash i PowerShell), aby laik nemusel schvalovat každý zápis. Jiný tvar příkazu (jiná cesta, `.venv/bin/python`)
  se schvaluje ručně – uživatel ho může přidat do `.claude/settings.local.json`. Nikdy neraď příkaz s `!`
  (ve VS Code nefunguje).
- **Zákazy a potvrzení (tvrdé zámky):** tentýž soubor má `ask` pro `git push` (Claude Code se vždy zeptá člověka)
  a `deny` pro `git add -f`, `--no-verify`, `core.hooksPath`, `curl`/`wget`/`Invoke-WebRequest` a pro úpravy
  `.claude/settings.json` a git hooků – model si zámky nemůže sám povolit. Zákaz (`deny`) má přednost i před
  `settings.local.json`; kdo je chce změnit, upraví soubor sám. Pozor: režim „bypass permissions“
  (`--dangerously-skip-permissions`) `ask` přeskočí – s osobními daty ho nepoužívejte. K tomu git hooky z `zamky.py`.
- Specifika konkrétního počítače (cesta k Pythonu, Node, shell) patří do `CLAUDE.md` projektu, ne sem.

## Začernění fotek a skenů (volitelné, Tesseract)
`zacernit.py obrazek` potřebuje lokální OCR **Tesseract** (samostatný program, běží jen v počítači) s češtinou,
slovenštinou a němčinou. Instaluje uživatel sám:
- **Windows:** `winget install --id tesseract-ocr.tesseract`; v instalátoru u „Additional language data“ zaškrtnout
  Czech, Slovak, German. Chybí-li jazyky, stáhnout `ces.traineddata`, `slk.traineddata`, `deu.traineddata`
  z github.com/tesseract-ocr/tessdata_fast do `C:\Program Files\Tesseract-OCR\tessdata` (správce).
- **macOS:** `brew install tesseract tesseract-lang` · **Linux:** `sudo apt install tesseract-ocr tesseract-ocr-ces tesseract-ocr-slk tesseract-ocr-deu`
Ověření: `tesseract --list-langs` vypíše `ces`, `slk`, `deu`. Nástroj Tesseract najde v PATH i v obvyklé složce
instalace. OCR je spolehlivé u rovných skenů, horší u fotek pořízených šikmo nebo ve stínu – proto vždy kontrola
výsledku uživatelem.
- **PDF jen s kresbou** (strany bez textu i obrázku – některé laboratorní výsledky a exporty z nemocničních systémů):
  vykreslí je knihovna **pypdfium2** (je v `requirements.txt`; samostatně `python -m pip install "pypdfium2<6"`,
  na Windows s `$env:PIP_USER='0'`). Bez ní nástroj u takového PDF ohlásí, že z něj nedostal žádnou stranu –
  pak zprávu vyfotit nebo naskenovat.

## Sandbox (volitelné, nejsilnější ochrana)
- Claude Code umí běžet v sandboxu (příkaz `/sandbox`): příkazy smějí zapisovat jen do složky projektu a připojit se
  jen na povolené adresy – vynucuje to operační systém, ne model. Funguje na macOS a Linuxu (i ve WSL2); na Windows
  bez WSL zatím ne – ověřte v `/sandbox`, co vaše verze nabízí.
- Pro Evido povolte adresy, které skill potřebuje: PubMed (`eutils.ncbi.nlm.nih.gov`, `pubmed.ncbi.nlm.nih.gov`),
  SÚKL, NIH ODS, EFSA, Cloudflare (jen při mobilu); ostatní nechte zavřené.
- Číst `personal-data/` Claude musí i v sandboxu – to je jeho práce; sandbox brání tomu, aby data odešla jinam.

## Codex a Antigravity (místo Claude Code)
Skill funguje i v **OpenAI Codex** (CLI nebo rozšíření ve VS Code) a v **Google Antigravity** (CLI `agy` a rozšíření
ve VS Code; nahradil Gemini CLI). Oba čtou pokyny z `AGENTS.md` a skill z `.agents/skills/evido/` (odkazuje na
`.claude/skills/evido/`). Tyto soubory se generují: po změně `CLAUDE.md` nebo popisu skillu
`python -I -X utf8 .claude/skills/evido/tools/agenti.py generuj` (kontrolu hlídá `testy.py`).
- **Zámky:** git hooky (`zamky.py`) platí stejně. Codex načte zákazy příkazů z `.codex/rules/evido.rules`, jen když
  projekt označí jako důvěryhodný (zeptá se při prvním spuštění). Antigravity nemá projektová pravidla – uživatel si je
  zapíše sám: `agenti.py antigravity` (ukáže), `… --zapsat` (zapíše do `~/.gemini/antigravity-cli/settings.json`,
  se zálohou), `--originaly` zakáže i čtení `dokumenty/`. **Zákaz čtení složek** (`pracovni/kontrola/`, případně
  `dokumenty/`) Codex u běžného účtu nevynutí vůbec – platí jen jako pokyn. Kdo chce pevnou ochranu, ať používá Claude Code.
- **Chat ve webu** použije Claude Code; bez něj Codex nebo Antigravity (pořadí: Claude, Codex, Antigravity; vynutit
  `EVIDO_AGENT=codex` nebo `agy`). Codex běží v sandboxu `workspace-write` se sítí (PubMed, SÚKL). Antigravity bez
  povolení kroky přeskočí – povolit nástroje skillu: `agenti.py antigravity --chat --zapsat`.
- **Soukromí:** text zpráv jde k firmě, která model provozuje (OpenAI, Google) – podle podmínek účtu.

## Node.js (jen pro mobil)
- Přístup z mobilu (`mobil.md`, `nasadit.py`) potřebuje Node.js (LTS z nodejs.org) a `npm i -g wrangler`.
  `nasadit.py` najde `wrangler` v PATH, jinak v instalaci přes fnm (nejnovější verze). Bez mobilu Node netřeba.

## Kontrola vzhledu (volitelné, pro úpravy webu)
- `vzhled.py` potřebuje Playwright s prohlížečem Chromium (~150 MB), proto není v `requirements.txt`:
  `python -m pip install playwright` a jednou `python -m playwright install chromium` (na Windows s `$env:PIP_USER='0'`
  jako výše). Ověření: `python -I -c "import playwright"`.
- Běžný uživatel ho nepotřebuje – jen ten, kdo mění vzhled webu.

## Windows
- Git commit se zprávou obsahující české uvozovky „…“ nebo `$` přes PowerShell zlobí – zprávu piš přes here-string
  `@' … '@` (uzavírací `'@` na začátku řádku), nebo použij Bash.
- Složky s diakritikou (např. `dokumenty/zprávy/`) fungují, ale do cílových názvů dávej jména bez diakritiky.

## Jak uživateli doporučit pořizovat doklady
- **Nejlepší je skenovací aplikace v telefonu** (vestavěný skener dokumentů ve fotoaparátu / poznámkách, Microsoft
  Lens, Adobe Scan, skener v Google Drive): sama najde rohy, vyrovná perspektivu, ořízne a uloží vícestránkové PDF.
  Odpadne otáčení, párování stránek i ořez.
- Když fotí: telefon na výšku, jeden list = jedna fotka, celý list v záběru, bez stínu, kontrastní podklad.
- Formát archivu: **PDF** (jedna zpráva = jeden soubor; uvnitř JPG, takže stejná velikost jako JPG).
  PNG na fotky ne – je 5–10× větší a nic nepřidá.
