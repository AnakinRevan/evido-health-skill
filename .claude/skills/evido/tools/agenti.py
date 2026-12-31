#!/usr/bin/env python3
"""Evido i v jiných nástrojích než Claude Code: OpenAI Codex a Google Antigravity CLI (nástupce Gemini CLI).

Použití (z kořene repozitáře, na Windows `python -I -X utf8 …`):
  agenti.py generuj        z CLAUDE.md a SKILL.md vytvoří AGENTS.md, .gemini/settings.json, .agents/skills/evido/SKILL.md
                           a .codex/rules/evido.rules (spustit po každé změně CLAUDE.md nebo popisu skillu)
  agenti.py kontrola       kód 1, když vygenerované soubory neodpovídají zdroji (testy.py)
  agenti.py antigravity [--zapsat] [--originaly] [--chat]
                           pravidla pro Antigravity do ~/.gemini/antigravity-cli/settings.json (uživatelská – projektová
                           nastavení Antigravity nemá): bez --zapsat je jen vypíše; --originaly zakáže i čtení
                           dokumenty/, --chat povolí nástroje skillu pro chat ve webu (běží bez možnosti potvrdit)
  agenti.py stav           co je pro který nástroj nastavené

Proč: Codex i Antigravity čtou pokyny z AGENTS.md a skilly z .agents/skills/. Tvrdé zámky z .claude/settings.json
ale vynucuje jen Claude Code – Codex má pravidla příkazů (.codex/rules/, platí jen v důvěryhodném projektu),
Antigravity uživatelská pravidla allow/deny/ask. Zákaz čtení složky Codex u běžného uživatele nevynutí vůbec.
Git hooky (zamky.py) platí pro všechny nástroje stejně.
"""
import json, os, re, shutil, sys, time

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(SKILL)))
HLAVICKA = "<!-- Vygenerováno z CLAUDE.md nástrojem .claude/skills/evido/tools/agenti.py – needitujte, upravte CLAUDE.md a spusťte `agenti.py generuj`. -->\n"

# CLAUDE.md → AGENTS.md: jen místa, kde se mluví o mechanice Claude Code (každá náhrada musí sednout – jinak chyba)
NAHRADY = [
    ("1. Load the `evido` skill and follow its section",
     "1. Read the skill `.claude/skills/evido/SKILL.md` (registered as `evido` in `.agents/skills/`) and follow its section"),
    ("The user's personal instructions for Claude belong in `CLAUDE.local.md` (in `.gitignore`), not here.",
     "The user's personal instructions for the assistant are in `CLAUDE.local.md` (in `.gitignore`) – read it too if it exists."),
]
ZAMKY = """
## Hard locks (in this tool they are rules you must keep yourself)
In Claude Code these are enforced by `.claude/settings.json`; Codex and Antigravity enforce only part of them
(`.codex/rules/evido.rules`, Antigravity rules from `agenti.py antigravity`). Keep all of them regardless:
- Never read `personal-data/pracovni/kontrola/` (unredacted bases of photos being reviewed) – a redacted copy is read
  only from `personal-data/pracovni/zacernene/` after the user approved it. If the user locked originals, never read
  `personal-data/dokumenty/` either.
- Never run `git add -f` / `--force`, `--no-verify`, anything with `core.hooksPath`, `curl`, `wget`,
  `Invoke-WebRequest`, `Invoke-RestMethod`; never edit `.claude/settings.json`, `.codex/`, `.git/hooks/` or
  `personal-data/.git/hooks/`.
- `git push` only after the user explicitly says so in this conversation.
"""

STUB = """---
{hlavicka_fm}
---

<!-- Vygenerováno nástrojem .claude/skills/evido/tools/agenti.py z .claude/skills/evido/SKILL.md – needitujte. -->
# Evido

The whole skill lives in `.claude/skills/evido/` (shared with Claude Code). Read
`.claude/skills/evido/SKILL.md` now and follow it exactly; its `reference/` guides and `tools/` are relative to that
folder (run tools from the repository root as `python -I -X utf8 .claude/skills/evido/tools/<tool>.py …`).
Also follow `AGENTS.md` in the repository root – above all its privacy rules and hard locks.
"""

PRAVIDLA_CODEX = '''# Vygenerováno nástrojem .claude/skills/evido/tools/agenti.py – needitujte.
# Tvrdé zámky Evida pro Codex (obdoba .claude/settings.json). Codex je načte jen v důvěryhodném projektu.
FORBID = "Zakázáno Evidem (soukromí) – nedělej to a řekni uživateli proč."
prefix_rule(pattern = ["git", "add", ["-f", "--force"]], decision = "forbidden", justification = FORBID + " Osobní data nesmí do repozitáře skillu.")
prefix_rule(pattern = ["git", ["commit", "push", "merge", "rebase", "am"], "--no-verify"], decision = "forbidden", justification = FORBID + " Git hooky hlídají soukromí.")
prefix_rule(pattern = ["git", "config", ["core.hooksPath", "--global", "--system"]], decision = "forbidden", justification = FORBID)
prefix_rule(pattern = ["git", "-c"], decision = "forbidden", justification = FORBID + " Přepsání nastavení gitu (core.hooksPath).")
prefix_rule(pattern = ["git", "push"], decision = "prompt", justification = "Push jen na výslovný pokyn uživatele.")
prefix_rule(pattern = ["git", "-C"], decision = "prompt", justification = "Git v jiné složce – jen pro personal-data (add/commit); nikdy push, add -f ani --no-verify.")
prefix_rule(pattern = [["curl", "wget", "curl.exe", "wget.exe", "Invoke-WebRequest", "Invoke-RestMethod", "iwr", "irm"]], decision = "forbidden", justification = FORBID + " Nic z osobní složky se nesmí posílat ven; hledání na webu dělej vestavěným hledáním.")
prefix_rule(pattern = ["python", "-I", "-X", "utf8", ".claude/skills/evido/tools/nasadit.py"], decision = "prompt", justification = "Nahrání na web jen na pokyn uživatele.")
prefix_rule(pattern = ["python", "-I", "-X", "utf8", ".claude/skills/evido/tools/publikuj.py", "pust"], decision = "prompt", justification = "Zveřejnění jen na pokyn autora.")
'''

# chat ve webu: stejné nástroje skillu jako u Clauda (chat.py NASTROJE_CHATU) – Antigravity běží bez potvrzování
def _chat_prikazy():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import chat
    return [f"python -I -X utf8 .claude/skills/evido/tools/{n}" for n in chat.NASTROJE_CHATU] + \
           ["python -I -X utf8 .claude/skills/evido/tools/web.py build"]


def _data():
    return os.path.abspath(os.environ.get("EVIDO_ROOT") or os.path.join(REPO, "personal-data"))


def pravidla_antigravity(originaly=False, chat=False):
    """{allow, deny, ask} pro Antigravity – cesty absolutní (pravidla se vztahují k cestám souborů)."""
    data, repo = _data().replace(os.sep, "/"), REPO.replace(os.sep, "/")
    deny = [
        "command(regex:git( -C \\S+)? add .*(-f|--force)( |$))",
        "command(regex:git .*--no-verify)",
        "command(regex:git .*core\\.hooksPath)",
        *[f"command({c})" for c in ("curl", "wget", "Invoke-WebRequest", "Invoke-RestMethod", "iwr", "irm")],
        f"read_file({data}/pracovni/kontrola)",
        f"write_file({repo}/.claude/settings.json)", f"write_file({repo}/.codex)",
        f"write_file({repo}/.git/hooks)", f"write_file({data}/.git/hooks)",
    ] + ([f"read_file({data}/dokumenty)"] if originaly else [])
    ask = ["command(git push)", "command(regex:git -C \\S+ push)",
           "command(python -I -X utf8 .claude/skills/evido/tools/nasadit.py)"]
    allow = ([f"command({p})" for p in _chat_prikazy()]
             + [f"write_file({data}/pracovni)", f"write_file({data}/data/STAV.md)", f"write_file({data}/data/cile.md)",
                f"write_file({data}/data/research_log.md)"]) if chat else []
    return {"allow": allow, "deny": deny, "ask": ask}


def _frontmatter():
    t = open(os.path.join(SKILL, "SKILL.md"), encoding="utf-8").read()
    m = re.match(r"---\n(.*?)\n---\n", t, re.S)
    if not m:
        raise SystemExit("SKILL.md nemá úvodní hlavičku (---).")
    return m.group(1)


def soubory():
    """Cesta → obsah všech vygenerovaných souborů."""
    claude = open(os.path.join(REPO, "CLAUDE.md"), encoding="utf-8").read()
    agents = claude
    for a, b in NAHRADY:
        if a not in agents:
            raise SystemExit(f"CLAUDE.md se změnil – v agenti.py uprav náhradu pro: {a[:60]}…")
        agents = agents.replace(a, b)
    agents = HLAVICKA + agents.rstrip("\n") + "\n" + ZAMKY
    # Gemini Code Assist / Gemini CLI čte jinak jen GEMINI.md → projektové nastavení ať čte AGENTS.md (nic navíc v kořeni)
    gemini = json.dumps({"context": {"fileName": ["AGENTS.md"]}}, ensure_ascii=False, indent=2) + "\n"
    return {
        "AGENTS.md": agents,
        os.path.join(".gemini", "settings.json"): gemini,
        os.path.join(".agents", "skills", "evido", "SKILL.md"): STUB.format(hlavicka_fm=_frontmatter()),
        os.path.join(".codex", "rules", "evido.rules"): PRAVIDLA_CODEX,
    }


def generuj():
    for cesta, obsah in soubory().items():
        p = os.path.join(REPO, cesta)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(obsah)
        print(f"zapsáno: {cesta}")


def kontrola():
    spatne = []
    for cesta, obsah in soubory().items():
        p = os.path.join(REPO, cesta)
        if not os.path.isfile(p) or open(p, encoding="utf-8").read() != obsah:
            spatne.append(cesta)
    for c in spatne:
        print(f"neodpovídá zdroji: {c} – spusť `python -I -X utf8 .claude/skills/evido/tools/agenti.py generuj`")
    return 1 if spatne else 0


def _nastaveni_antigravity():
    return os.path.join(os.path.expanduser("~"), ".gemini", "antigravity-cli", "settings.json")


def antigravity(argv):
    nova = pravidla_antigravity("--originaly" in argv, "--chat" in argv)
    if "--zapsat" not in argv:
        print(json.dumps({"permissions": nova}, ensure_ascii=False, indent=2))
        print(f"\nTo jsou pravidla pro {_nastaveni_antigravity()}. Zapsat: přidej --zapsat (zbytek nastavení zůstane, "
              "původní soubor se zazálohuje).")
        return 0
    p = _nastaveni_antigravity()
    try:
        d = json.load(open(p, encoding="utf-8")) if os.path.isfile(p) else {}
    except ValueError:
        print(f"CHYBA: {p} není platný JSON – nic neměním.")
        return 1
    if os.path.isfile(p):
        shutil.copyfile(p, p + time.strftime(".zaloha-%Y%m%d-%H%M%S"))
    perm = d.setdefault("permissions", {})
    for k, v in nova.items():
        stare = perm.get(k) or []
        perm[k] = stare + [x for x in v if x not in stare]   # jen přidává – cizí pravidla nechá
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(json.dumps(d, ensure_ascii=False, indent=2) + "\n")
    print(f"Pravidla Evida zapsána do {p}.")
    return 0


def stav():
    print("Claude Code: zámky v .claude/settings.json – " + ("ano" if os.path.isfile(os.path.join(REPO, ".claude", "settings.json")) else "CHYBÍ"))
    print("Codex: AGENTS.md + .agents/skills/evido – " + ("ano" if kontrola_tiche() else "neodpovídá, spusť generuj")
          + "; pravidla .codex/rules/evido.rules platí jen v důvěryhodném projektu (Codex se zeptá při prvním spuštění)")
    p = _nastaveni_antigravity()
    try:
        perm = (json.load(open(p, encoding="utf-8")).get("permissions") or {}) if os.path.isfile(p) else {}
    except ValueError:
        perm = {}
    chybi = [x for x in pravidla_antigravity()["deny"] if x not in (perm.get("deny") or [])]
    print("Antigravity: " + ("pravidla Evida zapsaná" if not chybi else f"chybí {len(chybi)} zákazů – `agenti.py antigravity --zapsat`"))
    return 0


def kontrola_tiche():
    try:
        return all(os.path.isfile(os.path.join(REPO, c)) and open(os.path.join(REPO, c), encoding="utf-8").read() == o
                   for c, o in soubory().items())
    except SystemExit:
        return False


def main(argv):
    if len(argv) < 2 or argv[1] not in ("generuj", "kontrola", "antigravity", "stav"):
        print(__doc__)
        return 2
    return {"generuj": lambda: generuj() or 0, "kontrola": kontrola, "antigravity": lambda: antigravity(argv[2:]),
            "stav": stav}[argv[1]]()


if __name__ == "__main__":
    sys.exit(main(sys.argv))
