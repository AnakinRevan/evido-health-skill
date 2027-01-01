# Evido pro Antigravity (fork s automatickou synchronizací)

Tento fork udržuje aplikaci **Evido** sladěnou s původním repozitářem `MiroTheNut/evido-health-skill` (od verze `0.4.0` má nativní podporu Antigravity přes `agenti.py` a spouštěč `Evido.bat`) a zároveň automaticky přepisuje uživatelské texty na obecné pojmenování **AI / AI asistent**.

## Větve
- **`main`**: čisté zrcadlo původního repozitáře `MiroTheNut/evido-health-skill`. Do této větve se nedělají žádné vlastní commity.
- **`antigravity`** (výchozí větev): obsahuje vrstvu forku (`antigravity/`, `scripts/`, `.github/workflows/sync-upstream.yml`), upravené `CLAUDE.md` (z nějž `agenti.py generuj` vytváří `AGENTS.md`, `.gemini/settings.json`, `.agents/skills/evido/` a `.codex/rules/`) a výsledek běhu `antigravity/adapt.py`.

## Automatická aktualizace přes GitHub Actions
Workflow `.github/workflows/sync-upstream.yml` běží každý den ve 04:00 UTC (lze ho spustit i ručně přes záložku Actions s volbou `force_readapt`):
1. Zkontroluje nové commity v `MiroTheNut/evido-health-skill` (`main`).
2. Aktualizuje větev `main` ve forku a sloučí novinky do větve `antigravity` se zachováním overlay souborů forku.
3. Nainstaluje aktuální knihovny z `.claude/skills/evido/requirements.txt` (včetně `pypdfium2`).
4. Spustí `python3 antigravity/adapt.py`, otestuje repozitář přes `testy.py` (včetně `over_agenti`, `over_prouzek_foto` a `over_preklady`) a ověří `python3 antigravity/adapt.py --verify` (0 výskytů `claud` ve vygenerovaném webu).
5. Pokud vše projde, uloží změny do větve `antigravity`. Při chybě testů se push neprovede, aby se instalace nerozbila.

## Soukromí
Osobní zdravotní data leží výhradně v lokální složce `personal-data/`, která je v `.gitignore` a do gitu ani na GitHub se nikdy nenahrává. Aktualizace (`update-windows.ps1` i `git pull`) se osobních dat nedotknou.

## Instalace na Windows jedním promptem v Antigravity
Stačí zkopírovat a vložit do Antigravity na Windows:

```text
Nainstaluj mi aplikaci Evido z mého připraveného repozitáře na Windows do složky %USERPROFILE%\Documents\Evido:

1. Zkontroluj, jestli mám nainstalovaný Git a Python 3.10 nebo novější (nejen Microsoft Store alias). Pokud něco chybí, nainstaluj to přes winget:
   - Git: winget install -e --id Git.Git --accept-source-agreements --accept-package-agreements
   - Python: winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements
   Po případné instalaci obnov PATH v aktuálním terminálu.

2. Pokud složka %USERPROFILE%\Documents\Evido ještě neexistuje, naklonuj do ní větev antigravity:
   git clone -b antigravity https://github.com/AnakinRevan/evido-health-skill.git "$env:USERPROFILE\Documents\Evido"
   Pokud už existuje, spusť v ní:
   git pull --ff-only origin antigravity

3. V této složce spusť instalační skript:
   powershell -ExecutionPolicy Bypass -File scripts\install-windows.ps1

4. Ověř, že skript skončil bez chyby a vypsal "Knihovny OK" a "Instalace Evida je hotová.".

5. Na závěr mi stručně napiš, že je vše připravené, ať složku %USERPROFILE%\Documents\Evido otevřu v Antigravity a napíšu „začneme“. Připomeň mi také, že aplikaci můžu kdykoli spustit poklepáním na Evido.bat a že kdykoli později můžu napsat „aktualizuj Evido“ a aplikace se aktualizuje bez ztráty mých osobních dat.
```

## Ruční skripty pro Windows
- Instalace knihoven: `powershell -ExecutionPolicy Bypass -File scripts\install-windows.ps1`
- Aktualizace aplikace: `powershell -ExecutionPolicy Bypass -File scripts\update-windows.ps1`
- Spuštění webu s chatem: poklepání na `Evido.bat`
