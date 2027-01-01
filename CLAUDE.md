# Evido – My Health / Moje zdraví

Repository of the **evido** skill (`.claude/skills/evido/`) – a personal, evidence-based health assistant. The user's
personal data lives in `personal-data/`.

At the start of every conversation:
1. Load the `evido` skill and follow its section „Na začátku každé konverzace“ (start of every conversation).
2. If the `personal-data/` folder is missing (first run, the user wrote "let's start" / „začneme“ / „Začnime“ / „Lass uns anfangen“), create it:
   `python -I -X utf8 .claude/skills/evido/tools/zalozit.py` – then begin the intake interview (language and country first).
3. Talk in the user's language (profile field `jazyk`), briefly and clearly, for a person with no medical or
   programming background.
4. Write ideas for improving the skill to `personal-data/data/STAV.md` → „Nápady pro skill“ (generic, no personal data).

## Privacy (most important)
- `personal-data/` is in `.gitignore` and **must never get into this repository** (no `git add -f`, no copying data
  into the skill, no personal details in examples in the guides).
- Never upload anything from `personal-data/` anywhere (GitHub, web, other services) without the user's explicit consent.
- If `personal-data/` has its own git repository (`personal-data/.git`), save data there: `git -C personal-data add -A` and
  commit (original documents in `dokumenty/` are excluded by its `.gitignore`). Commit only skill changes to the
  skill's repository, and only after `python -I -X utf8 .claude/skills/evido/tools/publikuj.py kontrola` reports „čisto“ (clean).
- The user's personal instructions for Claude belong in `CLAUDE.local.md` (in `.gitignore`), not here.
- National ID numbers, insurance numbers and passwords are never stored. Never put personal details into queries to
  external services (PubMed, web search) – search generically.

## Technical
- Always run Python as `python -I -X utf8 …` (on Windows, Czech characters break without `-X utf8`).
- Tools: `python -I -X utf8 .claude/skills/evido/tools/<tool>.py` from the repository root.
- Libraries: `pip install -r .claude/skills/evido/requirements.txt` (steps and pitfalls: `reference/instalace.md`).
- Give interactive commands (logins etc.) to the user to run manually in a terminal.
- Pass these rules on to helpers (subagents) as well.
- `AGENTS.md`, `.gemini/settings.json`, `.agents/skills/evido/` and `.codex/rules/` (for OpenAI Codex, Google Antigravity and Gemini) are generated
  from this file and SKILL.md: after editing either, run `python -I -X utf8 .claude/skills/evido/tools/agenti.py generuj`.
- Web design follows Microsoft Fluent 2 (https://fluent2.microsoft.design/); when unsure, check it first. Rules: `reference/design.md`.
- Public-facing files (README, LICENSE, CHANGELOG, this file) are in English (README also in Czech: `README.cs.md`);
  the skill's internals (SKILL.md, `reference/`, tools) are in Czech.

## Fork updates (Antigravity)
- On Linux/macOS run Python tools via `.venv/bin/python -I -X utf8 .claude/skills/evido/tools/<tool>.py` when `.venv/` exists.
- On Windows run Python tools via `.venv\Scripts\python.exe -I -X utf8 .claude/skills/evido/tools/<tool>.py` when `.venv\` exists.
- When the user says "aktualizuj Evido" or "update Evido":
  - Windows: run `powershell -ExecutionPolicy Bypass -File scripts\update-windows.ps1`.
  - Linux/macOS: run `git pull --ff-only origin antigravity`, update `.claude/skills/evido/requirements.txt` if needed, and if `personal-data/data/profil.json` exists run `kontrola.py` and `web.py build`.
  - `personal-data/` is in `.gitignore` and is never touched by updates.
