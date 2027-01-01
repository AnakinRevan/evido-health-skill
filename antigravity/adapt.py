#!/usr/bin/env python3
"""Deterministická a idempotentní adaptace repozitáře Evido v0.4.0+ pro Antigravity a obecné AI pojmenování.

Spouští se ručně nebo automaticky z GitHub Actions po synchronizaci s upstreamem:
  python3 antigravity/adapt.py            # upraví CLAUDE.md, chat.py, chat.js, web.py, preklady/*.json, SKILL.md a spustí agenti.py generuj
  python3 antigravity/adapt.py --verify   # zkompiluje a ověří 0 výskytů „claud“ ve vygenerovaném webu i soulad agenti.py kontrola
"""
import argparse
import json
import os
import py_compile
import re
import shutil
import subprocess
import sys
import tempfile

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(SCRIPT_DIR)
SKILL = os.path.join(REPO, ".claude", "skills", "evido")
TOOLS = os.path.join(SKILL, "tools")
ASSETS = os.path.join(SKILL, "web_assets")
PREKLADY = os.path.join(ASSETS, "preklady")


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def _write_if_changed(path, content):
    old = _read(path) if os.path.isfile(path) else None
    if old == content:
        return False
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)
    return True


# Společná transformace českých uživatelských textů (sdílená mezi web.py, chat.js a preklady/*.json).
_CS_EXACT = [
    ("Zkopírovat pro Claude", "Zkopírovat pro Evido"),
    ("Zkopírováno – vložte Claudovi", "Zkopírováno – vložte do Evida"),
    ("vložte Claudovi.</p>", "vložte do rozhovoru.</p>"),
    (
        "Text vložte do rozhovoru s Claudem.",
        "Text vložte do rozhovoru s AI (nebo do chatu tady na webu).",
    ),
    ("Claude ve VS Code", "AI asistent"),
    (
        "linku pro vaši zemi doplní Claude – napište mu „doplň krizovou linku“",
        "linku pro vaši zemi doplní AI – napište „doplň krizovou linku“",
    ),
    ("Ptát se Clauda odjinud", "Ptát se Evida odjinud"),
    (
        "<b>Tady na počítači:</b> když web běží z Claude Code, je vpravo dole tlačítko <b>Chat</b>.",
        "<b>Tady na počítači:</b> když web běží přes <code>Evido.bat</code> (nebo <code>web.py serve</code>), je vpravo dole tlačítko <b>Chat</b>.",
    ),
    (
        "<b>Tady na počítači:</b> když web běží z Claude Code, je vpravo dole tlačítko <b>Zeptat se Clauda</b>.",
        "<b>Tady na počítači:</b> když web běží přes <code>Evido.bat</code> (nebo <code>web.py serve</code>), je vpravo dole tlačítko <b>Zeptat se Evida</b>.",
    ),
    (
        "<b>Z mobilu, počítač zapnutý:</b> napište Claudovi „chci psát z mobilu“ – nastaví Remote Control a v aplikaci Claude v telefonu pak funguje všechno jako tady, včetně zápisu.",
        "<b>Z mobilu, počítač zapnutý:</b> spusťte v terminálu v této složce <code>agy remote-control</code> a otevřete relaci v prohlížeči nebo telefonu.",
    ),
    (
        "<b>Bez zapnutého počítače:</b> napište „chci Evido v aplikaci Claude“. Claude připraví soubory pro Projekt v aplikaci Claude (skill a otisk vašich dat), které si tam sami nahrajete. Tam se můžete ptát a posílat videa k ověření, ale nic se nezapisuje – co je potřeba zapsat, vám Claude shrne a vy to vložíte sem. Otisk vašich dat se tím uloží do vašeho účtu Claude.",
        "<b>Bez zapnutého počítače:</b> zobrazení jen pro čtení zajistí volitelná kopie na Cloudflare Pages (přes váš účet Cloudflare a Cloudflare Access).",
    ),
    (
        "Claude neběží ve vašem počítači: co si přečte (zprávu, výsledky, vaše odpovědi), se odešle na servery firmy Anthropic, tam se zpracuje a odpověď se vrátí sem. Jinak to s dnešní umělou inteligencí nejde (stejně funguje i ChatGPT). Zpracování probíhá mimo EU (převážně v USA). Jak dlouho se text uchovává a jestli se z něj model smí učit, určuje nastavení soukromí vašeho účtu Claude (Model Improvement).",
        "AI asistent neběží ve vašem počítači: co si přečte (zprávu, výsledky, vaše odpovědi), se odešle na servery poskytovatele vaší AI služby, tam se zpracuje a odpověď se vrátí sem. Jinak to s dnešní umělou inteligencí nejde (stejně fungují i ostatní cloudové AI služby). Zpracování může probíhat mimo EU (převážně v USA). Jak dlouho se text uchovává a jestli se z něj model smí učit, určuje nastavení soukromí vašeho AI účtu.",
    ),
    (
        "Claude neběží ve vašem počítači: co si přečte (zprávu, výsledky, vaše odpovědi), se odešle na servery firmy Anthropic, tam se zpracuje a odpověď se vrátí sem. Jinak to s dnešní umělou inteligencí nejde (stejně funguje i ChatGPT). Jak dlouho se text uchovává, určuje nastavení soukromí vašeho účtu Claude.",
        "AI asistent neběží ve vašem počítači: co si přečte (zprávu, výsledky, vaše odpovědi), se odešle na servery poskytovatele vaší AI služby, tam se zpracuje a odpověď se vrátí sem. Jinak to s dnešní umělou inteligencí nejde (stejně fungují i ostatní cloudové AI služby). Jak dlouho se text uchovává, určuje nastavení soukromí vašeho AI účtu.",
    ),
    (
        "Co čte Claude, zpracují servery firmy Anthropic",
        "Co čte AI asistent, zpracují servery poskytovatele vaší AI služby",
    ),
    (
        "Co mi napíšete, se zpracuje na serverech firmy Anthropic.",
        "Co mi napíšete, se zpracuje na serverech poskytovatele vaší AI služby.",
    ),
    ("vypnout to můžete požádáním Clauda.", "vypnout to můžete požádáním AI asistenta."),
    ("v Claude Code napište „hotovo“", "v rozhovoru s AI napište „hotovo“"),
    ("vraťte se do Claude Code a napište tam „hotovo“", "vraťte se do rozhovoru s AI a napište tam „hotovo“"),
    ("Pošlete Claudovi", "Pošlete AI"),
    ("Řekněte Claudovi", "Řekněte AI"),
    ("Napište Claudovi", "Napište AI"),
    ("Napsat Claudovi", "Napsat AI"),
    ("dejte ho Claudovi", "dejte ho AI"),
    ("řekněte Claudovi", "řekněte AI"),
    ("řekněte to Claudovi", "řekněte to AI"),
    ("pošlete Claudovi – např.", "pošlete AI asistentovi – např."),
    ("pošlete AI – např.", "pošlete AI asistentovi – např."),
    ("pošlete Claudovi", "pošlete AI"),
    ("napište Claudovi", "napište AI"),
    ("napište to Claudovi", "napište to AI"),
    ("Když Claudovi", "Když AI asistentovi"),
]

_CS_WORD_RULES = [
    (re.compile(r"\bClaude Code\b"), "AI asistent"),
    (re.compile(r"\bClaudovi\b"), "AI"),
    (re.compile(r"\bClauda\b"), "AI"),
    (re.compile(r"\bClaudem\b"), "AI asistentem"),
    (re.compile(r"\bClaude\b"), "AI asistent"),
]


def _transform_cs(text):
    out = text
    for old, new in _CS_EXACT:
        out = out.replace(old, new)
    for pattern, repl in _CS_WORD_RULES:
        out = pattern.sub(repl, out)
    return out


# Specifické úpravy pro texty okna chatu (použije se shodně pro chat.js i sekci "chat" v preklady/*.json).
_CHAT_EXACT = [
    ("Claude · Evido", "Evido · AI"),
    ("Chat s Claudem", "Chat s Evidem"),
    ("Zpráva pro Clauda", "Zpráva pro Evido"),
    ("Claude přemýšlí…", "Evido přemýšlí…"),
    ("Claude píše…", "Evido píše…"),
    ("Spojení s Claudem selhalo.", "Spojení s Evidem selhalo."),
]


def _transform_chat_cs(text):
    out = text
    for old, new in _CHAT_EXACT:
        out = out.replace(old, new)
    return _transform_cs(out)


def _transform_value(lang, text):
    if lang == "en":
        pairs = [
            (
                "Claude does not run on your computer: what it reads (a report, results, your answers) is sent to Anthropic's servers, processed there, and the answer comes back here. That is the only way it works with today's artificial intelligence (ChatGPT works the same way). Processing takes place outside the EU (mainly in the USA). How long the text is kept and whether the model may learn from it is determined by the privacy settings of your Claude account (Model Improvement).",
                "The AI assistant does not run on your computer: what it reads (a report, results, your answers) is sent to your AI provider's servers, processed there, and the answer comes back here. That is the only way it works with today's artificial intelligence (other cloud AI services work the same way). Processing may take place outside the EU (mainly in the USA). How long the text is kept and whether the model may learn from it is determined by the privacy settings of your AI account.",
            ),
            ("What you write to me is processed on Anthropic's servers.", "What you write to me is processed on your AI provider's servers."),
            ("Anthropic's servers", "your AI provider's servers"),
            ("Copy for Claude", "Copy for Evido"),
            ("Copied – paste it to Claude", "Copied – paste it into Evido"),
            ("Chat with Claude", "Chat with Evido"),
            ("Message to Claude", "Message to Evido"),
            ("Claude is writing…", "Evido is writing…"),
            ("Claude is thinking…", "Evido is thinking…"),
            ("Connection to Claude failed.", "Connection to Evido failed."),
            ("Claude in VS Code", "AI assistant"),
            ("Ask Claude from elsewhere", "Ask Evido from elsewhere"),
            ("Claude Code", "AI assistant"),
            ("Claude", "AI assistant"),
        ]
    elif lang == "de":
        pairs = [
            ("Was Sie mir schreiben, wird auf den Servern von Anthropic verarbeitet.", "Was Sie mir schreiben, wird auf den Servern Ihres KI-Anbieters verarbeitet."),
            ("Servern von Anthropic", "Servern Ihres KI-Anbieters"),
            ("Server von Anthropic", "Server Ihres KI-Anbieters"),
            ("Anthropic", "Ihren KI-Anbieter"),
            ("ChatGPT funktioniert genauso", "andere Cloud-KI-Dienste funktionieren genauso"),
            ("ChatGPT", "andere Cloud-KI-Dienste"),
            ("Für Claude kopieren", "Für Evido kopieren"),
            ("Kopiert – in Claude einfügen", "Kopiert – in Evido einfügen"),
            ("Chat mit Claude", "Chat mit Evido"),
            ("Nachricht an Claude", "Nachricht an Evido"),
            ("Claude schreibt…", "Evido schreibt…"),
            ("Claude denkt nach…", "Evido denkt nach…"),
            ("Verbindung zu Claude fehlgeschlagen.", "Verbindung zu Evido fehlgeschlagen."),
            ("Claude in VS Code", "KI-Assistent"),
            ("Claude Code", "KI-Assistent"),
            ("Claude", "KI-Assistent"),
        ]
    elif lang == "sk":
        pairs = [
            ("Čo mi napíšete, sa spracuje na serveroch firmy Anthropic.", "Čo mi napíšete, sa spracuje na serveroch poskytovateľa vašej AI služby."),
            ("serveroch firmy Anthropic", "serveroch poskytovateľa vašej AI služby"),
            ("servery firmy Anthropic", "servery poskytovateľa vašej AI služby"),
            ("Anthropic", "poskytovateľa vašej AI služby"),
            ("Skopírovať pre Claude", "Skopírovať pre Evido"),
            ("Skopírované – vložte Claudovi", "Skopírované – vložte do Evida"),
            ("Chat s Claudom", "Chat s Evidom"),
            ("Správa pre Clauda", "Správa pre Evido"),
            ("Claude píše…", "Evido píše…"),
            ("Claude premýšľa…", "Evido premýšľa…"),
            ("Spojenie s Claudom zlyhalo.", "Spojenie s Evidom zlyhalo."),
            ("Claude vo VS Code", "AI asistent"),
            ("Claude Code", "AI asistent"),
            ("Claudovi", "AI"),
            ("Clauda", "AI"),
            ("Claudom", "AI asistentom"),
            ("Claude", "AI asistent"),
        ]
    else:
        return text

    out = text
    for old, new in pairs:
        out = out.replace(old, new)
    return out


def adapt_claude_md_and_agents():
    path = os.path.join(REPO, "CLAUDE.md")
    text = _read(path)
    marker = "## Fork updates (Antigravity)"
    addition = (
        "\n\n## Fork updates (Antigravity)\n"
        "- On Linux/macOS run Python tools via `.venv/bin/python -I -X utf8 .claude/skills/evido/tools/<tool>.py` when `.venv/` exists.\n"
        "- On Windows run Python tools via `.venv\\Scripts\\python.exe -I -X utf8 .claude/skills/evido/tools/<tool>.py` when `.venv\\` exists.\n"
        "- When the user says \"aktualizuj Evido\" or \"update Evido\":\n"
        "  - Windows: run `powershell -ExecutionPolicy Bypass -File scripts\\update-windows.ps1`.\n"
        "  - Linux/macOS: run `git pull --ff-only origin antigravity`, update `.claude/skills/evido/requirements.txt` if needed, and if `personal-data/data/profil.json` exists run `kontrola.py` and `web.py build`.\n"
        "  - `personal-data/` is in `.gitignore` and is never touched by updates.\n"
    )
    if marker not in text:
        text = text.rstrip("\n") + addition
        changed = _write_if_changed(path, text)
    else:
        changed = False
    print(f"{'UPDATED' if changed else 'OK     '} CLAUDE.md")

    agenti = os.path.join(TOOLS, "agenti.py")
    if os.path.isfile(agenti):
        res = subprocess.run(
            [sys.executable, "-I", "-X", "utf8", agenti, "generuj"],
            cwd=REPO,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        if res.returncode != 0:
            raise SystemExit(f"agenti.py generuj selhal: {res.stdout}\n{res.stderr}")
        print("OK      agenti.py generuj (AGENTS.md, .gemini/settings.json, .agents/skills/evido/, .codex/rules/)")


def adapt_chat_py():
    """Chirurgická Windows úprava pro najdi_agy() a .cmd spouštění; zachová celý v0.4.0 chat.py (POVOLENO, chat_akce, atd.)."""
    path = os.path.join(TOOLS, "chat.py")
    text = _read(path)

    old_najdi = (
        'def najdi_agy():\n'
        '    """Google Antigravity CLI (nástupce Gemini CLI): EVIDO_AGY, `agy` v PATH, jinak výchozí instalace."""\n'
        '    if (env := os.environ.get("EVIDO_AGY")) and os.path.isfile(env):\n'
        '        return env\n'
        '    if cesta := shutil.which("agy"):\n'
        '        return cesta\n'
        '    for c in (os.path.join(os.environ.get("LOCALAPPDATA", ""), "agy", "bin", "agy.exe"),\n'
        '              os.path.join(os.path.expanduser("~"), ".local", "bin", "agy")):\n'
        '        if os.path.isfile(c):\n'
        '            return c\n'
        '    return None'
    )
    new_najdi = (
        'def najdi_agy():\n'
        '    """Google Antigravity CLI (nástupce Gemini CLI): EVIDO_AGY, PATH, jinak výchozí instalace."""\n'
        '    if (env := os.environ.get("EVIDO_AGY")) and os.path.isfile(env):\n'
        '        return env\n'
        '    for jmeno in (("agy.exe", "agy", "agy.cmd") if os.name == "nt" else ("agy",)):\n'
        '        if cesta := shutil.which(jmeno):\n'
        '            return cesta\n'
        '    home = os.path.expanduser("~")\n'
        '    local_app = os.environ.get("LOCALAPPDATA") or os.path.join(home, "AppData", "Local")\n'
        '    kandidati = (\n'
        '        [os.path.join(s, exe) for s in (\n'
        '            os.path.join(local_app, "Programs", "Antigravity", "bin"),\n'
        '            os.path.join(local_app, "Antigravity", "bin"),\n'
        '            os.path.join(local_app, "agy", "bin"),\n'
        '            os.path.join(home, ".local", "bin"),\n'
        '            os.path.join(home, ".gemini", "antigravity", "bin"),\n'
        '            os.path.join(home, ".antigravity", "bin"),\n'
        '        ) for exe in ("agy.exe", "agy.cmd")]\n'
        '        if os.name == "nt"\n'
        '        else [\n'
        '            os.path.join(home, ".local", "bin", "agy"),\n'
        '            os.path.join(home, ".gemini", "antigravity", "bin", "agy"),\n'
        '            os.path.join(home, ".antigravity", "bin", "agy"),\n'
        '        ]\n'
        '    )\n'
        '    for c in kandidati:\n'
        '        if os.path.isfile(c):\n'
        '            return c\n'
        '    return None'
    )
    if old_najdi in text:
        text = text.replace(old_najdi, new_najdi)

    old_agy_args = (
        '    else:\n'
        '        args = [cesta, "-p", text, "--output-format", "stream-json"] + (["--conversation", relace] if relace else [])\n'
        '        vstup, cteni = "", _udalosti_agy'
    )
    new_agy_args = (
        '    else:\n'
        '        cmd_prefix = ["cmd.exe", "/c", cesta] if (os.name == "nt" and cesta.lower().endswith((".cmd", ".bat"))) else [cesta]\n'
        '        args = cmd_prefix + ["-p", text, "--output-format", "stream-json"] + (["--conversation", relace] if relace else [])\n'
        '        vstup, cteni = "", _udalosti_agy'
    )
    if old_agy_args in text:
        text = text.replace(old_agy_args, new_agy_args)

    old_agenti = (
        'AGENTI = {"claude": ("Claude Code", lambda: najdi_claude()), "codex": ("Codex", lambda: najdi_codex()),\n'
        '          "agy": ("Antigravity", lambda: najdi_agy())}\n'
        '\n'
        '\n'
        'def najdi_agenta():\n'
        '    """(klíč, cesta) nástroje pro chat: EVIDO_AGENT, jinak první nalezený v pořadí Claude Code, Codex, Antigravity."""'
    )
    new_agenti = (
        'AGENTI = {"agy": ("Antigravity", lambda: najdi_agy()), "claude": ("Claude Code", lambda: najdi_claude()),\n'
        '          "codex": ("Codex", lambda: najdi_codex())}\n'
        '\n'
        '\n'
        'def najdi_agenta():\n'
        '    """(klíč, cesta) nástroje pro chat: EVIDO_AGENT, jinak první nalezený v pořadí Antigravity, Claude Code, Codex."""'
    )
    if old_agenti in text:
        text = text.replace(old_agenti, new_agenti)

    for marker in ('AGENTI = {"agy":', "cmd_prefix =", 'Programs", "Antigravity", "bin"'):
        if marker not in text:
            raise SystemExit(f"adapt_chat_py: očekávaný vzor chybí v chat.py: {marker}")

    changed = _write_if_changed(path, text)
    print(f"{'UPDATED' if changed else 'OK     '} .claude/skills/evido/tools/chat.py")


def adapt_spustit_py():
    """Upraví hlášku o nenalezeném agentovi ve spustit.py pro Antigravity."""
    path = os.path.join(TOOLS, "spustit.py")
    text = _read(path)
    replacements = [
        (
            "Nenašel jsem Claude Code. Web poběží, ale chat ne. Instalace: https://claude.com/claude-code – pak se jednou přihlaste příkazem „claude“ v terminálu.",
            "Nenašel jsem Antigravity (agy) ani jiného podporovaného AI asistenta. Web poběží, ale chat ne. Zkontrolujte instalaci Antigravity a přihlaste se v terminálu příkazem „agy login“.",
        ),
        (
            "Nenašiel som Claude Code. Web pobeží, ale chat nie. Inštalácia: https://claude.com/claude-code – potom sa raz prihláste príkazom „claude“ v termináli.",
            "Nenašiel som Antigravity (agy) ani iného podporovaného AI asistenta. Web pobeží, ale chat nie. Skontrolujte inštaláciu Antigravity a prihláste sa v termináli príkazom „agy login“.",
        ),
        (
            "Claude Code nicht gefunden. Das Web läuft, der Chat nicht. Installation: https://claude.com/claude-code – danach einmal mit dem Befehl „claude“ im Terminal anmelden.",
            "Antigravity (agy) oder ein anderer unterstützter KI-Assistent wurde nicht gefunden. Das Web läuft, der Chat nicht. Prüfen Sie die Antigravity-Installation und melden Sie sich im Terminal mit „agy login“ an.",
        ),
        (
            "Claude Code not found. The web app will run, the chat will not. Install: https://claude.com/claude-code – then sign in once by typing „claude“ in a terminal.",
            "Antigravity (agy) or another supported AI assistant not found. The web app will run, the chat will not. Check your Antigravity installation and sign in via terminal with „agy login“.",
        ),
    ]
    for old, new in replacements:
        if old in text:
            text = text.replace(old, new)
        elif new not in text:
            raise SystemExit(f"adapt_spustit_py: očekávaný text chybí ve spustit.py: {old[:60]}")

    changed = _write_if_changed(path, text)
    print(f"{'UPDATED' if changed else 'OK     '} .claude/skills/evido/tools/spustit.py")


def adapt_chat_js():
    path = os.path.join(ASSETS, "chat.js")
    text = _read(path)

    # Horní komentář a fallback titulku
    text = text.replace(
        "/* Chat s Claudem v lokálním webu Evido. Tlačítko se ukáže jen tehdy, když web běží přes `web.py serve` na tomto\n"
        "   počítači a Claude Code je k dispozici (GET /api/chat/stav). Na nasazeném webu adresa neexistuje – nic se neukáže.\n"
        "   Umí: otázky (odpověď po kouscích, POST /api/chat), kontext stránky,\n"
        "   nahrání zprávy (začerní server, uživatel zkontroluje v náhledu, Claude čte až schválenou kopii) a karty návrhů\n"
        "   (Claude navrhne, uživatel rozhodne, server provede). Návrh UX: Fluent 2, reference/design.md. */",
        "/* Chat s AI asistentem v lokálním webu Evido. Tlačítko se ukáže jen tehdy, když web běží přes `web.py serve` na tomto\n"
        "   počítači a podporovaný agent (např. Antigravity CLI) je k dispozici (GET /api/chat/stav). Na nasazeném webu adresa neexistuje – nic se neukáže.\n"
        "   Umí: otázky (odpověď po kouscích, POST /api/chat), kontext stránky,\n"
        "   nahrání zprávy (začerní server, uživatel zkontroluje v náhledu, AI čte až schválenou kopii) a karty návrhů\n"
        "   (AI navrhne, uživatel rozhodne, server provede). Návrh UX: Fluent 2, reference/design.md. */",
    )

    # Transformuj pouze slovník T = { ... }; zbytek kódu nech bezpečně funkční (bez "Claud" stringů ve viditelném UI).
    m = re.search(r"(  var T = \{\n)(.*?)(\n  \};)", text, re.S)
    if m:
        t_body = _transform_chat_cs(m.group(2))
        text = text[:m.start(2)] + t_body + text[m.end(2):]

    text = text.replace('SRV.agent || "Claude Code"', 'SRV.agent || "AI"')

    # Regulární výraz pro klikací věty na stránce (funguje pro AI / AI asistent / KI / Evido)
    old_veta = 'var VETA = /(Claud\\w*[^„“"”\\n]{0,40}?)([„“"])([^„“”"\\n]{2,60})([“”"])/;'
    new_veta = 'var VETA = /((?:AI(?:\\s+asistent\\w*)?|KI(?:-Assistent\\w*)?|Evid\\w*)[^„“"”\\n]{0,40}?)([„“"])([^„“”"\\n]{2,60})([“”"])/;'
    if old_veta in text:
        text = text.replace(old_veta, new_veta)

    # Zachovej jinyNastroj bezpečně funkční i bez zmiňování Claude v kódu UI
    old_jiny = (
        "  function jinyNastroj(jm) {\n"
        "    if (!jm || /^Claude/.test(jm)) return;\n"
        '    ["hlava", "panel", "poleLbl", "pise", "premysli", "cte", "spojeni", "ceka", "vypr", "prouzekSoukromi", "cekaKontrola", "mohl"].forEach(function (k) {\n'
        '      if (typeof T[k] !== "string") return;\n'
        "      T[k] = T[k].replace(/\\bClaude(?! Code)\\b/g, jm)   // 1. pád ve všech jazycích; čeština a slovenština skloňují\n"
        '        .replace(/\\bClaud(em|om|ovi)\\b/g, jm === "Codex" ? "Codex$1" : jm).replace(/\\bClauda\\b/g, jm);\n'
        "    });\n"
        "  }"
    )
    new_jiny = (
        "  function jinyNastroj(jm) {\n"
        "    if (!jm) return;\n"
        '    if (typeof T.hlava === "string") T.hlava = "Evido · " + jm;\n'
        "  }"
    )
    if old_jiny in text:
        text = text.replace(old_jiny, new_jiny)

    changed = _write_if_changed(path, text)
    print(f"{'UPDATED' if changed else 'OK     '} .claude/skills/evido/web_assets/chat.js")


def adapt_web_py():
    path = os.path.join(TOOLS, "web.py")
    text = _read(path)
    protected_tokens = (".claude/", "CLAUDE.md", "claude_ai", "zprava_pro_clauda")

    out_lines = []
    for line in text.splitlines(keepends=True):
        stripped = line.lstrip()
        if stripped.startswith("#") or any(tok in line for tok in protected_tokens):
            out_lines.append(line)
            continue
        out_lines.append(_transform_cs(line))

    changed = _write_if_changed(path, "".join(out_lines))
    print(f"{'UPDATED' if changed else 'OK     '} .claude/skills/evido/tools/web.py")


_STALE_TEXTY_KEYS = (
    "když web běží z AI asistent, je vpravo dole tlačítko",
    "napište AI „chci psát z mobilu“ – nastaví Remote Control a v aplikaci AI asistent v telefonu pak funguje všechno jako tady, včetně zápisu.",
    "napište „chci Evido v aplikaci AI asistent“. AI asistent připraví soubory pro Projekt v aplikaci AI asistent (skill a otisk vašich dat), které si tam sami nahrajete. Tam se můžete ptát a posílat videa k ověření, ale nic se nezapisuje – co je potřeba zapsat, vám AI asistent shrne a vy to vložíte sem. Otisk vašich dat se tím uloží do vašeho účtu AI asistent.",
)

_EXTRA_TEXTY = {
    "en": {
        "Ptát se Evida odjinud": "Asking Evido from elsewhere",
        "(nebo": "(or",
        "), je vpravo dole tlačítko": "), there is a button at the bottom right:",
        "Evido.bat": "Evido.bat",
        "a otevřete relaci v prohlížeči nebo telefonu.": "and open the session in your browser or on your phone.",
        "agy remote-control": "agy remote-control",
        "když web běží přes": "when the website runs via",
        "spusťte v terminálu v této složce": "run in a terminal inside this folder",
        "web.py serve": "web.py serve",
        "zobrazení jen pro čtení zajistí volitelná kopie na Cloudflare Pages (přes váš účet Cloudflare a Cloudflare Access).": "read-only viewing is provided by an optional copy on Cloudflare Pages (via your Cloudflare account and Cloudflare Access).",
    },
    "de": {
        "Ptát se Evida odjinud": "Evido von unterwegs fragen",
        "(nebo": "(oder",
        "), je vpravo dole tlačítko": "), befindet sich unten rechts eine Schaltfläche",
        "Evido.bat": "Evido.bat",
        "a otevřete relaci v prohlížeči nebo telefonu.": "und öffnen Sie die Sitzung im Browser oder auf dem Telefon.",
        "agy remote-control": "agy remote-control",
        "když web běží přes": "wenn die Website über",
        "spusťte v terminálu v této složce": "führen Sie im Terminal in diesem Ordner aus:",
        "web.py serve": "web.py serve",
        "zobrazení jen pro čtení zajistí volitelná kopie na Cloudflare Pages (přes váš účet Cloudflare a Cloudflare Access).": "eine schreibgeschützte Ansicht bietet eine optionale Kopie auf Cloudflare Pages (über Ihr Cloudflare-Konto und Cloudflare Access).",
    },
    "sk": {
        "Ptát se Evida odjinud": "Opýtať sa Evida odinakiaľ",
        "(nebo": "(alebo",
        "), je vpravo dole tlačítko": "), je vpravo dole tlačidlo",
        "Evido.bat": "Evido.bat",
        "a otevřete relaci v prohlížeči nebo telefonu.": "a otvorte reláciu v prehliadači alebo telefóne.",
        "agy remote-control": "agy remote-control",
        "když web běží přes": "keď web beží cez",
        "spusťte v terminálu v této složce": "spustite v termináli v tejto zložke",
        "web.py serve": "web.py serve",
        "zobrazení jen pro čtení zajistí volitelná kopie na Cloudflare Pages (přes váš účet Cloudflare a Cloudflare Access).": "zobrazenie len na čítanie zaistí voliteľná kópia na Cloudflare Pages (cez váš účet Cloudflare a Cloudflare Access).",
    },
}

_EXTRA_CHAT = {
    "en": {"Evido · AI": "Evido · AI"},
    "de": {"Evido · AI": "Evido · KI"},
    "sk": {"Evido · AI": "Evido · AI"},
}


def adapt_preklad_py():
    path = os.path.join(TOOLS, "preklad.py")
    if not os.path.isfile(path):
        return
    text = _read(path)
    out_lines = []
    for line in text.splitlines(keepends=True):
        if "Data jsou starší než měsíc." in line:
            out_lines.append(_transform_cs(line))
        else:
            out_lines.append(line)
    changed = _write_if_changed(path, "".join(out_lines))
    print(f"{'UPDATED' if changed else 'OK     '} .claude/skills/evido/tools/preklad.py")


def adapt_translations():
    if not os.path.isdir(PREKLADY):
        return
    for fname in sorted(os.listdir(PREKLADY)):
        if not fname.endswith(".json"):
            continue
        lang = fname[:-5]
        path = os.path.join(PREKLADY, fname)
        data = json.load(open(path, encoding="utf-8"))
        changed_file = False
        new_data = {}
        for sec, mapping in data.items():
            if not isinstance(mapping, dict):
                new_data[sec] = mapping
                continue
            new_map = {}
            for k, v in mapping.items():
                nk = _transform_chat_cs(k) if sec == "chat" else _transform_cs(k)
                nv = _transform_value(lang, v) if isinstance(v, str) else v
                if nk != k or nv != v:
                    changed_file = True
                if sec == "texty" and nk in _STALE_TEXTY_KEYS:
                    changed_file = True
                    continue
                if nk not in new_map or k == nk:
                    new_map[nk] = nv
            if sec == "texty" and lang in _EXTRA_TEXTY:
                for ek, ev in _EXTRA_TEXTY[lang].items():
                    if new_map.get(ek) != ev:
                        new_map[ek] = ev
                        changed_file = True
            if sec == "chat" and lang in _EXTRA_CHAT:
                for ek, ev in _EXTRA_CHAT[lang].items():
                    if new_map.get(ek) != ev:
                        new_map[ek] = ev
                        changed_file = True
            new_data[sec] = new_map
        if changed_file:
            _write_if_changed(path, json.dumps(new_data, ensure_ascii=False, indent=1) + "\n")
            print(f"UPDATED .claude/skills/evido/web_assets/preklady/{fname}")
        else:
            print(f"OK      .claude/skills/evido/web_assets/preklady/{fname}")


def adapt_skill_md():
    path = os.path.join(SKILL, "SKILL.md")
    text = _read(path)
    replacements = [
        (
            "odpověďmi na výběr kliknutím (`AskUserQuestion`).",
            "odpověďmi na výběr kliknutím (`ask_question` v Antigravity, dříve `AskUserQuestion`).",
        ),
        (
            "- Zápis **jen přes `zapis.py`**, formát `data.md`, nástroje a web `nastroje.md`. Hotovo =",
            "- Zápis **jen přes `zapis.py`**, formát `data.md`, nástroje a web `nastroje.md` (v tomto prostředí spouštěj Python z `.venv` s `-I -X utf8` podle `AGENTS.md`). Hotovo =",
        ),
        (
            "stačí build a obnovit stránku). **„Připrav list na návštěvu“:**",
            "stačí build a obnovit stránku). V Antigravity CLI lze pro přístup z mobilu použít `agy remote-control` místo `claude remote-control`. **„Připrav list na návštěvu“:**",
        ),
    ]
    for old, new in replacements:
        text = text.replace(old, new)
    changed = _write_if_changed(path, text)
    print(f"{'UPDATED' if changed else 'OK     '} .claude/skills/evido/SKILL.md")


def verify():
    # 1. Syntax check upravených Python souborů
    for pyfile in (os.path.join(TOOLS, "web.py"), os.path.join(TOOLS, "chat.py"), os.path.join(TOOLS, "spustit.py")):
        py_compile.compile(pyfile, doraise=True)

    # 1b. Regresní kontrola chat.py a spustit.py
    chat_text = _read(os.path.join(TOOLS, "chat.py"))
    for forbidden in ("najdi_claude = najdi_agy", "UUID_RE.fullmatch(relace)"):
        if forbidden in chat_text:
            print(f"VERIFY FAIL chat.py contains forbidden leftover: {forbidden}", file=sys.stderr)
            return 1

    orig_path = list(sys.path)
    sys.path.insert(0, TOOLS)
    try:
        import chat
    finally:
        sys.path[:] = orig_path

    if list(chat.AGENTI.keys())[0] != "agy":
        print(f"VERIFY FAIL chat.AGENTI order unexpected: {list(chat.AGENTI.keys())}", file=sys.stderr)
        return 1
    if chat.najdi_claude is chat.najdi_agy:
        print("VERIFY FAIL chat.najdi_claude must not alias chat.najdi_agy", file=sys.stderr)
        return 1

    orig_env = os.environ.pop("EVIDO_AGENT", None)
    orig_agy = chat.najdi_agy
    orig_claude = chat.najdi_claude
    try:
        chat.najdi_agy = lambda: "/dummy/agy"
        chat.najdi_claude = lambda: "/dummy/claude"
        found = chat.najdi_agenta()
    finally:
        chat.najdi_agy = orig_agy
        chat.najdi_claude = orig_claude
        if orig_env is not None:
            os.environ["EVIDO_AGENT"] = orig_env
    if found != ("agy", "/dummy/agy"):
        print(f"VERIFY FAIL chat.najdi_agenta() returned {found!r}, expected ('agy', '/dummy/agy')", file=sys.stderr)
        return 1

    spustit_text = _read(os.path.join(TOOLS, "spustit.py"))
    if "https://claude.com/claude-code" in spustit_text:
        print("VERIFY FAIL spustit.py still contains https://claude.com/claude-code", file=sys.stderr)
        return 1

    # 2. Soulad AGENTS.md / .agents/ / .codex/ / .gemini/ se zdrojem
    agenti = os.path.join(TOOLS, "agenti.py")
    if os.path.isfile(agenti):
        res = subprocess.run(
            [sys.executable, "-I", "-X", "utf8", agenti, "kontrola"],
            cwd=REPO,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        if res.returncode != 0:
            print(f"VERIFY FAIL agenti.py kontrola: {res.stdout}\n{res.stderr}", file=sys.stderr)
            return 1

    # 3. Build webu pro testovací persony do temp složek (NIKDY nesahá na personal-data/)
    personas = ["novy", "ukazka", "jana"]
    claud_re = re.compile(r"claud", re.IGNORECASE)
    matches = []

    for persona in personas:
        tmp = tempfile.mkdtemp(prefix=f"evido-verify-{persona}-")
        try:
            env = {**os.environ, "PYTHONIOENCODING": "utf-8", "EVIDO_ROOT": os.path.join(tmp, "personal-data")}
            res = subprocess.run(
                [sys.executable, "-I", "-X", "utf8", os.path.join(TOOLS, "zalozit.py"), "--cil", tmp],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            if res.returncode != 0:
                print(f"FAIL zalozit.py ({persona}): {res.stdout}\n{res.stderr}", file=sys.stderr)
                return 1

            if persona != "novy":
                src_data = os.path.join(SKILL, "tests", persona, "data")
                dst_data = os.path.join(tmp, "personal-data", "data")
                for name in os.listdir(src_data):
                    s = os.path.join(src_data, name)
                    if os.path.isfile(s):
                        shutil.copy2(s, os.path.join(dst_data, name))

            res = subprocess.run(
                [sys.executable, "-I", "-X", "utf8", os.path.join(TOOLS, "web.py"), "build"],
                cwd=tmp,
                env=env,
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            if res.returncode != 0:
                print(f"FAIL web.py build ({persona}): {res.stdout}\n{res.stderr}", file=sys.stderr)
                return 1

            dist_dir = os.path.join(tmp, "personal-data", "web", "dist")
            for root, _dirs, files in os.walk(dist_dir):
                for fname in files:
                    if not fname.endswith((".html", ".js")):
                        continue
                    fpath = os.path.join(root, fname)
                    content = _read(fpath)
                    # Ignoruj skutečnou cestu repozitáře `.claude/skills/evido/...` a vývojové komentáře v JS.
                    scan = content.replace(".claude/", "__DOT_C__/")
                    if fname.endswith(".js"):
                        scan = re.sub(r"/\*.*?\*/", "", scan, flags=re.S)
                        scan = "\n".join(line.split("//", 1)[0] for line in scan.splitlines())
                    for m in claud_re.finditer(scan):
                        start = max(0, m.start() - 35)
                        end = min(len(scan), m.end() + 35)
                        snippet = scan[start:end].replace("\n", " ")
                        matches.append(f"[{persona}] {fname}: ...{snippet}...")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    if matches:
        print(f"VERIFY FAIL: found {len(matches)} Claude reference(s) in built web:", file=sys.stderr)
        for line in matches[:40]:
            print(f"  {line}", file=sys.stderr)
        if len(matches) > 40:
            print(f"  ... and {len(matches) - 40} more", file=sys.stderr)
        return 1

    print("VERIFY OK: 0 Claude references in built web")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Adapt Evido for Antigravity and generic AI naming.")
    parser.add_argument("--verify", action="store_true", help="Compile and verify 0 Claude references in built web.")
    args = parser.parse_args()

    if args.verify:
        sys.exit(verify())

    adapt_claude_md_and_agents()
    adapt_chat_py()
    adapt_spustit_py()
    adapt_chat_js()
    adapt_web_py()
    adapt_preklad_py()
    adapt_translations()
    adapt_skill_md()


if __name__ == "__main__":
    main()
