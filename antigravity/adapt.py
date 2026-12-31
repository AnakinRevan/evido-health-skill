#!/usr/bin/env python3
"""Deterministická a idempotentní adaptace repozitáře Evido pro Antigravity a obecné AI pojmenování.

Spouští se ručně nebo automaticky z GitHub Actions po synchronizaci s upstreamem:
  python3 antigravity/adapt.py            # přepíše chat.py, chat.js, web.py a SKILL.md
  python3 antigravity/adapt.py --verify   # zkompiluje a ověří 0 výskytů „claud“ ve vygenerovaném webu
"""
import argparse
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


def adapt_chat_py():
    src = os.path.join(SCRIPT_DIR, "chat_agy.py")
    dst = os.path.join(TOOLS, "chat.py")
    changed = _write_if_changed(dst, _read(src))
    print(f"{'UPDATED' if changed else 'OK     '} .claude/skills/evido/tools/chat.py")


def adapt_chat_js():
    path = os.path.join(ASSETS, "chat.js")
    text = _read(path)
    replacements = [
        (
            "/* Chat s Claudem v lokálním webu Evido (prototyp). Tlačítko se ukáže jen tehdy, když web běží přes\n"
            "   `web.py serve` na tomto počítači a Claude Code je k dispozici (GET /api/chat/stav). Na nasazeném webu",
            "/* Chat s Evidem (Antigravity CLI) v lokálním webu Evido. Tlačítko se ukáže jen tehdy, když web běží přes\n"
            "   `web.py serve` na tomto počítači a Antigravity CLI (`agy`) je k dispozici (GET /api/chat/stav). Na nasazeném webu",
        ),
        ("Zeptat se Clauda", "Zeptat se Evida"),
        ("Chat s Claudem", "Chat s Evidem"),
        ("Claude · Evido", "Evido · AI"),
        ("Zpráva pro Clauda", "Zpráva pro Evido"),
        ("Claude odpovídá z vašich dat", "AI asistent Evido odpovídá z vašich dat"),
        ("Claude přemýšlí…", "Evido přemýšlí…"),
        ("Claude píše…", "Evido píše…"),
        ("Spojení s Claudem selhalo.", "Spojení s Evidem selhalo."),
    ]
    for old, new in replacements:
        text = text.replace(old, new)
    changed = _write_if_changed(path, text)
    print(f"{'UPDATED' if changed else 'OK     '} .claude/skills/evido/web_assets/chat.js")


def adapt_web_py():
    path = os.path.join(TOOLS, "web.py")
    text = _read(path)

    # 1. Exact multi-word replacements for upstream phrasing
    exact_replacements = [
        ("Zkopírovat pro Claude", "Zkopírovat pro Evido"),
        ("Zkopírováno – vložte Claudovi", "Zkopírováno – vložte do Evida"),
        ("vložte Claudovi.</p>", "vložte do rozhovoru.</p>"),
        (
            "Text vložte do rozhovoru s Claudem.",
            "Text vložte do rozhovoru s AI (nebo do chatu tady na webu).",
        ),
        ("<b>Claude ve VS Code</b>", "<b>AI asistent</b>"),
        (
            "linku pro vaši zemi doplní Claude – napište mu „doplň krizovou linku“",
            "linku pro vaši zemi doplní AI – napište „doplň krizovou linku“",
        ),
        (
            "<h2>Ptát se Clauda odjinud</h2>",
            "<h2>Ptát se Evida odjinud</h2>",
        ),
        (
            "<li><b>Tady na počítači:</b> když web běží z Claude Code, je vpravo dole tlačítko <b>Zeptat se Clauda</b>.</li>",
            "<li><b>Tady na počítači:</b> když web běží přes <code>web.py serve</code> a máte nainstalované Antigravity CLI (<code>agy</code>), je vpravo dole tlačítko <b>Zeptat se Evida</b>.</li>",
        ),
        (
            "<li><b>Z mobilu, počítač zapnutý:</b> napište Claudovi „chci psát z mobilu“ – nastaví Remote Control a v aplikaci Claude v telefonu pak funguje všechno jako tady, včetně zápisu.</li>",
            "<li><b>Z mobilu, počítač zapnutý:</b> spusťte v terminálu v této složce <code>agy remote-control</code> a otevřete relaci v prohlížeči nebo telefonu.</li>",
        ),
        (
            "<li><b>Bez zapnutého počítače:</b> napište „chci Evido v aplikaci Claude“. Claude připraví soubory pro Projekt v aplikaci Claude (skill a otisk vašich dat), které si tam sami nahrajete. Tam se můžete ptát a posílat videa k ověření, ale nic se nezapisuje – co je potřeba zapsat, vám Claude shrne a vy to vložíte sem. Otisk vašich dat se tím uloží do vašeho účtu Claude.</li>",
            "<li><b>Bez zapnutého počítače:</b> zobrazení jen pro čtení zajistí volitelná kopie na Cloudflare Pages (přes váš účet Cloudflare a Cloudflare Access).</li>",
        ),
        (
            "Claude neběží ve vašem počítači: co si přečte (zprávu, výsledky, vaše odpovědi), se odešle na servery firmy Anthropic, tam se zpracuje a odpověď se vrátí sem. Jinak to s dnešní umělou inteligencí nejde (stejně funguje i ChatGPT). Jak dlouho se text uchovává, určuje nastavení soukromí vašeho účtu Claude.",
            "AI asistent neběží ve vašem počítači: co si přečte (zprávu, výsledky, vaše odpovědi), se odešle na servery poskytovatele vaší AI služby, tam se zpracuje a odpověď se vrátí sem. Jinak to s dnešní umělou inteligencí nejde (stejně fungují i ostatní cloudové AI služby). Jak dlouho se text uchovává, určuje nastavení soukromí vašeho AI účtu.",
        ),
        (
            'Co čte Claude, zpracují servery firmy Anthropic – podrobně v <a href="jak.html">Jak to funguje</a>.',
            'Co čte AI asistent, zpracují servery poskytovatele vaší AI služby – podrobně v <a href="jak.html">Jak to funguje</a>.',
        ),
        (
            "vypnout to můžete požádáním Clauda.",
            "vypnout to můžete požádáním AI asistenta.",
        ),
        (
            "Pošlete Claudovi",
            "Pošlete AI",
        ),
        (
            "Řekněte Claudovi",
            "Řekněte AI",
        ),
        (
            "Napište Claudovi",
            "Napište AI",
        ),
    ]
    for old, new in exact_replacements:
        text = text.replace(old, new)

    # 2. Line-by-line generic regex pass (skips pure comment lines and path/identifier lines)
    protected_tokens = (".claude/", "CLAUDE.md", "claude_ai")
    word_rules = [
        (re.compile(r"\bKdyž Claudovi\b"), "Když AI asistentovi"),
        (re.compile(r"\bpošlete Claudovi – např\."), "pošlete AI asistentovi – např."),
        (re.compile(r"\bClaudovi\b"), "AI"),
        (re.compile(r"\bClauda\b"), "AI"),
        (re.compile(r"\bClaudem\b"), "AI asistentem"),
        (re.compile(r"\bClaude\b"), "AI asistent"),
    ]

    lines = text.splitlines(keepends=True)
    out_lines = []
    for line in lines:
        stripped = line.lstrip()
        if stripped.startswith("#") or any(tok in line for tok in protected_tokens):
            out_lines.append(line)
            continue
        new_line = line
        for pattern, repl in word_rules:
            new_line = pattern.sub(repl, new_line)
        out_lines.append(new_line)

    changed = _write_if_changed(path, "".join(out_lines))
    print(f"{'UPDATED' if changed else 'OK     '} .claude/skills/evido/tools/web.py")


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
        (
            "Když si přečtu zprávu nebo výsledky, jejich text se odešle na servery firmy Anthropic, tam ho\n"
            "jazykový model zpracuje a odpověď se vrátí sem. Jinak to s dnešní umělou inteligencí nejde, stejně to funguje i u ChatGPT.\n"
            "Jak dlouho se text uchovává a k čemu se smí použít, určují podmínky vašeho účtu – zkontrolujte nastavení soukromí.“",
            "Když si přečtu zprávu nebo výsledky, jejich text se odešle na servery poskytovatele vaší AI služby\n"
            "(v Antigravity Google / Gemini), tam ho jazykový model zpracuje a odpověď se vrátí sem. Jinak to s dnešní umělou inteligencí nejde,\n"
            "stejně to funguje i u ostatních cloudových AI služeb. Jak dlouho se text uchovává a k čemu se smí použít, určují podmínky\n"
            "a nastavení soukromí vašeho AI účtu.“",
        ),
        (
            "Dodej, že kdo chce, aby Claude viděl méně,",
            "Dodej, že kdo chce, aby model viděl méně,",
        ),
    ]
    for old, new in replacements:
        text = text.replace(old, new)
    changed = _write_if_changed(path, text)
    print(f"{'UPDATED' if changed else 'OK     '} .claude/skills/evido/SKILL.md")


def verify():
    # 1. Syntax check of modified Python files
    for pyfile in (os.path.join(TOOLS, "web.py"), os.path.join(TOOLS, "chat.py")):
        py_compile.compile(pyfile, doraise=True)

    # 2. Build web for sample personas in temp dirs (NEVER touches personal-data/)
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
                    for m in claud_re.finditer(content):
                        start = max(0, m.start() - 35)
                        end = min(len(content), m.end() + 35)
                        snippet = content[start:end].replace("\n", " ")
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

    adapt_chat_py()
    adapt_chat_js()
    adapt_web_py()
    adapt_skill_md()


if __name__ == "__main__":
    main()
