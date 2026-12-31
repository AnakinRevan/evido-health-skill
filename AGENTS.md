# Evido: Moje zdraví (Antigravity / Gemini)

Repozitář skillu **evido** (`.claude/skills/evido/`), osobního zdravotního asistenta postaveného na doložených zdrojích. Osobní data uživatele jsou v `personal-data/`.

Tato větev (`antigravity`) obsahuje automatickou adaptaci pro Antigravity a obecné pojmenování AI asistenta. Přepisový skript je v `antigravity/adapt.py` a spouští se automaticky při synchronizaci s původním repozitářem (`MiroTheNut/evido-health-skill`).

## Při startu každé konverzace
1. Načti skill `evido` (`.claude/skills/evido/SKILL.md`) a řiď se jeho sekcí „Na začátku každé konverzace“.
2. Pokud chybí složka `personal-data/` (první spuštění, zpráva „začneme“ nebo „let's start“), založ ji:
   - Linux/macOS: `.venv/bin/python -I -X utf8 .claude/skills/evido/tools/zalozit.py`
   - Windows: `.venv\Scripts\python.exe -I -X utf8 .claude/skills/evido/tools/zalozit.py`
   a spusť vstupní rozhovor (jazyk a země jako první).
3. Mluv v jazyce uživatele (pole `jazyk` v profilu), stručně a jasně, pro člověka bez lékařského nebo programátorského vzdělání.
4. Nápady na zlepšení skillu zapisuj do `personal-data/data/STAV.md` pod „Nápady pro skill“ (obecně, bez osobních údajů).

## Aktualizace aplikace
Když uživatel napíše „aktualizuj Evido“ nebo „update Evido“:
- Na Windows spusť `powershell -ExecutionPolicy Bypass -File scripts\update-windows.ps1`.
- Na Linuxu nebo macOS spusť `git pull --ff-only origin antigravity`, případně aktualizuj knihovny z `.claude/skills/evido/requirements.txt`, a pokud existuje `personal-data/data/profil.json`, spusť `kontrola.py` a `web.py build`.
- Složka `personal-data/` je v `.gitignore`, aktualizace na ni nikdy nesahá.

## Soukromí (nejdůležitější)
- `personal-data/` je v `.gitignore` a nesmí se nikdy dostat do tohoto repozitáře (žádné `git add -f`, žádné kopírování dat do skillu ani příkladů).
- Bez výslovného souhlasu uživatele nic z `personal-data/` nikam nenahrávej (GitHub, web, cizí služby).
- Má-li `personal-data/` vlastní git repozitář (`personal-data/.git`), ukládej data tam (`git -C personal-data add -A` a commit; originály v `dokumenty/` jsou vyloučeny).
- Do externích dotazů (PubMed, vyhledávání na webu) nikdy nedávej osobní údaje, hledej vždy obecně.
- Rodná čísla, čísla pojištěnce a hesla nikdy neukládej.
- Osobní poznámky uživatele patří do `CLAUDE.local.md` (nebo jiného lokálního souboru v `.gitignore`).

## Technická pravidla pro Gemini / Antigravity
- Python nástroje spouštěj vždy přes virtuální prostředí projektu:
  - Linux/macOS: `.venv/bin/python -I -X utf8 .claude/skills/evido/tools/<nastroj>.py`
  - Windows: `.venv\Scripts\python.exe -I -X utf8 .claude/skills/evido/tools/<nastroj>.py`
- Místo nástroje `AskUserQuestion` z původních instrukcí používej nativní nástroj Antigravity `ask_question`.
- Interaktivní příkazy (například `agy login` nebo přihlášení k Cloudflare) dej uživateli ke spuštění v terminálu.
- Místo `claude remote-control` lze v Antigravity CLI použít `agy remote-control`.
- Vestavěný chat v lokálním webu (`tools/chat.py`) používá Antigravity CLI (`agy`).
- Vzhled webu se řídí Microsoft Fluent 2 (`reference/design.md`).
- Stejná pravidla předávej i subagentům.
