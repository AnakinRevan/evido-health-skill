"""Chat s Evidem přes Antigravity CLI (`agy`) přímo z lokálního webu Evido.

Server webu (`web.py serve`) předá zprávu sem; tady se spustí Antigravity CLI bez okna (`agy -p=...`)
v kořeni repozitáře, takže má skill Evido (`.agents/skills.json`), pravidla (`AGENTS.md`) i data.
Odpověď se posílá zpátky po kouscích (generátor událostí pro Server-Sent Events).

Bezpečnost:
- běží v sandboxu (`--sandbox`) v režimu `--mode auto` a s časovým limitem (`--print-timeout 180s`);
- pokyn výslovně omezuje model na nástroje skillu, čtení dat, hledání a zápis do `personal-data/pracovni/`
  (žádný git, mazání, pip, curl, nasazení ani úpravy kódu skillu);
- jedna odpověď naráz (zámek `_zamek`), zpráva předána bezpečně jako `-p=...` bez shellu.

Ruční zkouška:
  Linux/macOS: .venv/bin/python -I -X utf8 .claude/skills/evido/tools/chat.py "Jaké mám léky?"
  Windows:     .venv\\Scripts\\python.exe -I -X utf8 .claude/skills/evido/tools/chat.py "Jaké mám léky?"
"""
import json, os, re, shutil, subprocess, sys, threading

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(SKILL)))   # …/.claude/skills/evido -> kořen repozitáře

UUID_RE = re.compile(r"^[0-9a-f-]{36}$")
TIMEOUT_SEKUND = "180s"


def _python_cesta():
    """Preferuje projektové virtuální prostředí `.venv`, aby fungovaly pypdf, pillow-heif a numpy."""
    if os.name == "nt":
        kand = os.path.join(REPO, ".venv", "Scripts", "python.exe")
        return r".venv\Scripts\python.exe" if os.path.isfile(kand) else "python"
    kand = os.path.join(REPO, ".venv", "bin", "python")
    return ".venv/bin/python" if os.path.isfile(kand) else "python3"


def _pokyn():
    py = _python_cesta()
    evido_root = os.environ.get("EVIDO_ROOT", "").strip()
    data_info = f"Aktivní složka osobních dat (`EVIDO_ROOT`) je `{evido_root}`. " if evido_root else ""
    return (
        "SYSTÉMOVÝ POKYN PRO CHAT V LOKÁLNÍM WEBU EVIDO:\n"
        "Uživatel ti píše z chatovacího okna ve svém lokálním webu Evido (ne z terminálu). "
        "Řiď se skillem evido (`.claude/skills/evido/SKILL.md`) a pravidly v `AGENTS.md`. "
        + data_info
        + f"Nástroje skillu spouštěj jako `{py} -I -X utf8 .claude/skills/evido/tools/<nastroj>.py`. "
        "Odpovídej krátce a srozumitelně, v jazyce uživatele, oslovuj ho ve 2. osobě (vykej, pokud si netykáte), "
        "bez technických podrobností a bez příkazů do terminálu. "
        "Používej jen nástroje skillu, čtení souborů, hledání na webu a zápis poznámek do `personal-data/pracovni/`. "
        "Nikdy nespouštěj `git`, mazání (`rm`), instalace (`pip`), `curl`, nahrávání souborů, nasazení na Cloudflare ani úpravy kódu skillu. "
        "Takové akce odmítni a řekni uživateli, ať je provede přímo v Antigravity. Soubory od uživatele tu nepřijímáš. "
        "Web se po zápisu dat přestaví sám; uživateli stačí obnovit stránku.\n\n"
        "ZPRÁVA UŽIVATELE:\n"
    )


_zamek = threading.Lock()


def najdi_agy():
    """Cesta k Antigravity CLI (`agy`): EVIDO_AGY, PATH, pak typické instalační složky."""
    if (env := os.environ.get("EVIDO_AGY")) and os.path.isfile(env):
        return env
    jmena = ("agy", "agy.cmd", "agy.exe") if os.name == "nt" else ("agy",)
    for jmeno in jmena:
        if cesta := shutil.which(jmeno):
            return cesta
    home = os.path.expanduser("~")
    if os.name == "nt":
        local_app = os.environ.get("LOCALAPPDATA") or os.path.join(home, "AppData", "Local")
        slozky = [
            os.path.join(local_app, "Programs", "Antigravity", "bin"),
            os.path.join(local_app, "Antigravity", "bin"),
            os.path.join(home, ".local", "bin"),
            os.path.join(home, ".gemini", "antigravity", "bin"),
            os.path.join(home, ".antigravity", "bin"),
        ]
        kandidati = [os.path.join(s, exe) for s in slozky for exe in ("agy.exe", "agy.cmd")]
        for k in kandidati:
            if os.path.isfile(k):
                return k
    else:
        kandidati = [
            os.path.join(home, ".local", "bin", "agy"),
            os.path.join(home, ".gemini", "antigravity", "bin", "agy"),
            os.path.join(home, ".antigravity", "bin", "agy"),
        ]
        for k in kandidati:
            if os.path.isfile(k) and os.access(k, os.X_OK):
                return k
    return None


# Zpětný alias pro případný import ze starších skriptů.
najdi_claude = najdi_agy


def stav():
    c = najdi_agy()
    return {"ok": bool(c), "duvod": "" if c else "Nenašel jsem Antigravity CLI (příkaz agy)."}


def _popis_nastroje(jmeno, vstup):
    """Krátký lidský popis toho, co Evido právě dělá (pro řádek stavu v chatovacím okně)."""
    prikaz = str((vstup or {}).get("CommandLine") or (vstup or {}).get("command") or "")
    if jmeno in ("run_command", "Bash"):
        if "zapis.py" in prikaz:
            return "Zapisuji do vašich dat…"
        if "web.py" in prikaz:
            return "Přestavuji web…"
        if "kontrola.py" in prikaz:
            return "Kontroluji data…"
        return "Pracuji s nástroji Evida…"
    return {
        "read_file": "Čtu vaše data…",
        "Read": "Čtu vaše data…",
        "list_dir": "Prohlížím složku…",
        "find_by_name": "Hledám v souborech…",
        "Glob": "Hledám v souborech…",
        "grep_search": "Hledám v datech…",
        "Grep": "Hledám v datech…",
        "search_web": "Hledám ve zdrojích…",
        "WebSearch": "Hledám ve zdrojích…",
        "read_url_content": "Čtu zdroj…",
        "WebFetch": "Čtu zdroj…",
        "write_file": "Píšu poznámku…",
        "Write": "Píšu poznámku…",
        "edit_file": "Upravuji poznámku…",
        "multi_replace_file_content": "Upravuji poznámku…",
        "Edit": "Upravuji poznámku…",
    }.get(jmeno, "Pracuji…")


def _je_zmena_dat(jmeno, vstup):
    if jmeno not in ("run_command", "Bash"):
        return False
    prikaz = str((vstup or {}).get("CommandLine") or (vstup or {}).get("command") or "")
    return "zapis.py" in prikaz or "web.py build" in prikaz


def odpovez(zprava, relace=None):
    """Generátor událostí: {"typ": "text", "text"}, {"typ": "novy_blok"}, {"typ": "stav", "text"},
    {"typ": "konec", "relace", "zmena"} a {"typ": "chyba", "text"}.
    `zmena` = Evido zapisovalo data nebo přestavělo web (stránku je dobré obnovit)."""
    agy = najdi_agy()
    if not agy:
        yield {"typ": "chyba", "text": stav()["duvod"]}
        return
    if relace and not UUID_RE.fullmatch(relace):
        yield {"typ": "chyba", "text": "Neplatný identifikátor konverzace."}
        return
    if not _zamek.acquire(blocking=False):
        yield {"typ": "chyba", "text": "Evido ještě odpovídá na předchozí zprávu. Chvilku počkejte."}
        return
    try:
        prompt = zprava if relace else _pokyn() + zprava
        cmd_prefix = ["cmd.exe", "/c", agy] if (os.name == "nt" and agy.lower().endswith((".cmd", ".bat"))) else [agy]
        args = cmd_prefix + [
            "--output-format", "stream-json",
            "--no-server",
            "--sandbox",
            "--mode", "auto",
            "--print-timeout", TIMEOUT_SEKUND,
        ]
        if model := os.environ.get("EVIDO_AGY_MODEL", "").strip():
            args += ["--model", model]
        if relace:
            args += ["--conversation", relace]
        # Prompt připojený přes `-p=...` zabrání tomu, aby text začínající `-` byl chápán jako přepínač.
        args.append(f"-p={prompt}")

        env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
        p = subprocess.Popen(
            args,
            cwd=REPO,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        zmena, nova_relace, konec = False, relace, False
        posledni_krok_textu = None
        for radek in p.stdout:
            radek = radek.strip()
            if not radek:
                continue
            try:
                u = json.loads(radek)
            except ValueError:
                continue
            ev = u.get("event")
            if ev == "init":
                nova_relace = u.get("conversation_id") or nova_relace
            elif ev == "step_update":
                su = u.get("step_update") or {}
                nova_relace = su.get("conversation_id") or nova_relace
                stype = su.get("step_type")
                if stype == "agent_response":
                    delta = su.get("text_delta")
                    if delta:
                        krok = su.get("step_index")
                        if posledni_krok_textu is not None and krok != posledni_krok_textu:
                            yield {"typ": "novy_blok"}
                        posledni_krok_textu = krok
                        yield {"typ": "text", "text": delta}
                elif stype == "tool" and su.get("state") == "ACTIVE":
                    info = su.get("tool_info") or {}
                    jmeno = su.get("tool_name") or info.get("name") or ""
                    vstup = info.get("parameters") or {}
                    if _je_zmena_dat(jmeno, vstup):
                        zmena = True
                    yield {"typ": "stav", "text": _popis_nastroje(jmeno, vstup)}
            elif ev == "result":
                res = u.get("result") or {}
                konec = True
                nova_relace = res.get("conversation_id") or nova_relace
                if res.get("status") != "SUCCESS":
                    hlaska = str(res.get("error") or res.get("response") or "Evido odpověď nedokončilo.")[:500]
                    if re.search(r"login|auth|sign.?in|unauth", hlaska, re.I):
                        hlaska += " (Zkuste v terminálu spustit: agy login)"
                    yield {"typ": "chyba", "text": hlaska}
                yield {"typ": "konec", "relace": nova_relace, "zmena": zmena}
        p.wait()
        if not konec:
            chyba = (p.stderr.read() or "").strip()[-500:]
            if re.search(r"login|auth|sign.?in|unauth", chyba, re.I):
                chyba += " (Zkuste v terminálu spustit: agy login)"
            yield {"typ": "chyba", "text": chyba or f"Antigravity CLI skončilo s chybou ({p.returncode})."}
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
