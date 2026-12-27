"""Chat s Claudem přímo z lokálního webu Evido (prototyp).

Server webu (`web.py serve`) předá zprávu sem; tady se spustí Claude Code bez okna (`claude -p`) v kořeni
repozitáře, takže má skill Evido i data. Odpověď se posílá zpátky po kouscích (generátor událostí).

Bezpečnost:
- jen nástroje skillu, čtení, hledání na webu a zápis do personal-data/pracovni/; vše ostatní (git, mazání,
  instalace) se bez dotazu zamítne – nikdo tu nemůže kliknout na „povolit“;
- žádné MCP servery (`--strict-mcp-config`), jedna odpověď naráz (zámek).

Ruční zkouška: python -I -X utf8 .claude/skills/evido/tools/chat.py "Jaké mám léky?"
"""
import glob, json, os, shutil, subprocess, sys, threading

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(SKILL)))   # …/.claude/skills/evido → kořen repozitáře

NASTROJE = "Bash,Read,Write,Edit,Glob,Grep,Skill,WebSearch,WebFetch"
POVOLENO = [
    "Bash(python -I -X utf8 .claude/skills/evido/tools/*)",
    "Bash(python3 -I -X utf8 .claude/skills/evido/tools/*)",
    "Read", "Glob", "Grep", "Skill", "WebSearch", "WebFetch",
    "Write(personal-data/pracovni/**)", "Edit(personal-data/pracovni/**)",
]
ZAKAZANO = ["Bash(git:*)", "Bash(rm:*)", "Bash(pip:*)", "Bash(curl:*)"]
POKYN = (
    "Uživatel ti píše z chatovacího okna ve svém lokálním webu Evido (ne z terminálu). Řiď se skillem evido. "
    "Odpovídej krátce a srozumitelně, v jazyce uživatele, oslovuj ho ve 2. osobě (vykej, pokud si netykáte), bez technických podrobností a bez příkazů do terminálu. "
    "Nemůžeš se ptát na povolení: co vyžaduje povolení (git, mazání, instalace, nahrání souborů), "
    "nedělej a řekni, ať to uživatel udělá v Claude Code. Soubory od uživatele tu nepřijímáš. "
    "Web se po zápisu dat přestaví sám; uživateli stačí obnovit stránku."
)
_zamek = threading.Lock()


def najdi_claude():
    """Cesta ke Claude Code: EVIDO_CLAUDE, `claude` v PATH, jinak nejnovější binárka z rozšíření VS Code."""
    if (env := os.environ.get("EVIDO_CLAUDE")) and os.path.isfile(env):
        return env
    if cesta := shutil.which("claude"):
        return cesta
    exe = "claude.exe" if os.name == "nt" else "claude"
    nalezy = glob.glob(os.path.join(os.path.expanduser("~"), ".vscode", "extensions", "anthropic.claude-code-*",
                                    "resources", "native-binary", exe))
    return max(nalezy, key=os.path.getmtime) if nalezy else None


def stav():
    c = najdi_claude()
    return {"ok": bool(c), "duvod": "" if c else "Nenašel jsem Claude Code (příkaz claude)."}


def _popis_nastroje(jmeno, vstup):
    """Krátký lidský popis toho, co Claude právě dělá (pro řádek stavu v okně)."""
    prikaz = str((vstup or {}).get("command") or "")
    if jmeno == "Bash":
        if "zapis.py" in prikaz:
            return "Zapisuji do vašich dat…"
        if "web.py" in prikaz:
            return "Přestavuji web…"
        if "kontrola.py" in prikaz:
            return "Kontroluji data…"
        return "Pracuji s nástroji Evida…"
    return {"Read": "Čtu vaše data…", "Glob": "Hledám v souborech…", "Grep": "Hledám v datech…",
            "WebSearch": "Hledám ve zdrojích…", "WebFetch": "Čtu zdroj…", "Skill": "Načítám Evido…",
            "Write": "Píšu poznámku…", "Edit": "Upravuji poznámku…"}.get(jmeno, "Pracuji…")


def odpovez(zprava, relace=None):
    """Generátor událostí: {"typ": "text", "text"}, {"typ": "stav", "text"}, {"typ": "konec", "relace", "zmena"}
    a {"typ": "chyba", "text"}. `zmena` = Claude zapisoval data nebo přestavěl web (stránku je dobré obnovit)."""
    claude = najdi_claude()
    if not claude:
        yield {"typ": "chyba", "text": stav()["duvod"]}
        return
    if not _zamek.acquire(blocking=False):
        yield {"typ": "chyba", "text": "Claude ještě odpovídá na předchozí zprávu. Chvilku počkejte."}
        return
    try:
        args = [claude, "-p", "--output-format", "stream-json", "--verbose", "--include-partial-messages",
                "--strict-mcp-config", "--tools", NASTROJE, "--permission-prompts", "none",
                "--allowedTools", *POVOLENO, "--disallowedTools", *ZAKAZANO,
                "--append-system-prompt", POKYN]
        if relace:
            args += ["--resume", relace]
        env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
        p = subprocess.Popen(args, cwd=REPO, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             env=env, text=True, encoding="utf-8", errors="replace",
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        p.stdin.write(zprava)   # zpráva přes stdin, ne jako argument – text začínající „-“ nesmí být přepínač
        p.stdin.close()
        zmena, nova_relace, konec = False, relace, False
        for radek in p.stdout:
            try:
                u = json.loads(radek)
            except ValueError:
                continue
            t = u.get("type")
            nova_relace = u.get("session_id") or nova_relace
            if t == "stream_event":
                ev = u.get("event") or {}
                d = ev.get("delta") or {}
                if ev.get("type") == "content_block_delta" and d.get("type") == "text_delta" and d.get("text"):
                    yield {"typ": "text", "text": d["text"]}
                elif ev.get("type") == "message_start":
                    yield {"typ": "novy_blok"}
            elif t == "assistant":
                for c in (u.get("message") or {}).get("content") or []:
                    if c.get("type") == "tool_use":
                        prikaz = str((c.get("input") or {}).get("command") or "")
                        if c.get("name") == "Bash" and ("zapis.py" in prikaz or "web.py build" in prikaz):
                            zmena = True
                        yield {"typ": "stav", "text": _popis_nastroje(c.get("name"), c.get("input"))}
            elif t == "result":
                konec = True
                if u.get("is_error"):
                    yield {"typ": "chyba", "text": str(u.get("result") or "Claude odpověď nedokončil.")[:500]}
                yield {"typ": "konec", "relace": nova_relace, "zmena": zmena}
        p.wait()
        if not konec:
            chyba = (p.stderr.read() or "").strip()[-500:]
            yield {"typ": "chyba", "text": chyba or f"Claude Code skončil s chybou ({p.returncode})."}
            yield {"typ": "konec", "relace": nova_relace, "zmena": zmena}
    finally:
        _zamek.release()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    for udalost in odpovez(" ".join(sys.argv[1:])):
        if udalost["typ"] == "text":
            print(udalost["text"], end="", flush=True)
        elif udalost["typ"] != "novy_blok":
            print(f"\n[{udalost['typ']}] {udalost.get('text') or udalost.get('relace') or ''}", flush=True)
