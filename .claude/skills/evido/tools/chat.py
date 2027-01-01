"""Chat s Evidem přes Antigravity CLI (`agy`) přímo z lokálního webu Evido.

Server webu (`web.py serve`) předá zprávu sem; tady se spustí Claude Code bez okna (`claude -p`) v kořeni
repozitáře, takže má skill Evido i data. Odpověď se posílá zpátky po kouscích (generátor událostí).
Bez Claude Code (nebo s EVIDO_AGENT=codex|agy) odpovídá OpenAI Codex (`codex exec --json`) nebo Google Antigravity CLI
(`agy -p --output-format stream-json`) – pokyny z AGENTS.md, pravidla viz agenti.py. Jejich omezení jsou slabší:
Codex běží v sandboxu workspace-write (zápis jen v repozitáři) a s pravidly .codex/rules/, Antigravity jen s
uživatelskými pravidly (`agenti.py antigravity --chat --zapsat`); čtení složek nevynutí ani jeden.

Bezpečnost:
- jen vyjmenované nástroje skillu (NASTROJE_CHATU), čtení, hledání na webu a zápis do personal-data/pracovni/; vše ostatní (git, mazání,
  instalace) se bez dotazu zamítne – nikdo tu nemůže kliknout na „povolit“;
- žádné MCP servery (`--strict-mcp-config`), jedna odpověď naráz (zámek).

Ruční zkouška:
  Linux/macOS: .venv/bin/python -I -X utf8 .claude/skills/evido/tools/chat.py "Jaké mám léky?"
  Windows:     .venv\\Scripts\\python.exe -I -X utf8 .claude/skills/evido/tools/chat.py "Jaké mám léky?"
"""
import glob, json, os, re, shutil, subprocess, sys, threading, time

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if os.path.dirname(os.path.abspath(__file__)) not in sys.path:   # python -I nepřidává složku skriptu
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(SKILL)))   # …/.claude/skills/evido → kořen repozitáře

# na Windows může Claude Code místo Bashe nabízet PowerShell – bez něj by chat nespustil žádný nástroj skillu
SHELLY = ("Bash", "PowerShell") if os.name == "nt" else ("Bash",)
NASTROJE = ",".join([*SHELLY, "Read", "Write", "Edit", "Glob", "Grep", "Skill", "WebSearch", "WebFetch"])
# jen vyjmenované nástroje skillu (ne „tools/*“ – to by pustilo i nasazení, zálohu, publikování nebo cestu přes „..“);
# web.py jen „build“ (druhý server by blokoval port)
NASTROJE_CHATU = ["zapis.py", "navrh.py", "kontrola.py", "pdf_text.py", "foto.py", "zacernit.py", "pubmed.py",
                  "sukl.py", "davky.py", "zeme.py", "prouzek.py"]
_PRIKAZ = ".claude/skills/evido/tools/"
# Chat běží bez dotazů na povolení – proto smí číst jen osobní složku a skill (ne zbytek disku) a stahovat stránky jen
# z ověřených zdravotních zdrojů: návod podstrčený v textu zprávy nebo stránky tak nemůže přečíst cizí soubor ani poslat
# data na neznámou adresu. Jiný web (článek k ověření) → uživatel ho dá Claudovi v Claude Code, kde se na povolení ptá.
WEBY = ["pubmed.ncbi.nlm.nih.gov", "www.ncbi.nlm.nih.gov", "eutils.ncbi.nlm.nih.gov", "pmc.ncbi.nlm.nih.gov",
        "medlineplus.gov", "ods.od.nih.gov", "nccih.nih.gov", "www.nih.gov", "clinicaltrials.gov", "www.cdc.gov", "www.fda.gov",
        "www.who.int", "who.int", "iris.who.int", "www.nice.org.uk", "www.nhs.uk", "www.gov.uk", "www.cochranelibrary.com",
        "www.cochrane.org", "www.efsa.europa.eu", "www.ema.europa.eu", "www.ecdc.europa.eu", "www.escardio.org",
        "academic.oup.com", "doi.org", "api.openalex.org",
        "www.sukl.cz", "prehledy.sukl.cz", "mzd.gov.cz", "www.mzd.gov.cz", "www.nzip.cz", "nzip.cz", "www.vzp.cz",
        "www.szu.cz", "kdp.uzis.cz", "www.vakcinace.eu", "www.sukl.sk", "www.rki.de", "www.g-ba.de",
        "www.gesundheitsinformation.de", "www.iqwig.de", "world.openfoodfacts.org", "fdc.nal.usda.gov"]
POVOLENO = [
    *[f"{sh}({py} -I -X utf8 {_PRIKAZ}{n}{x})" for sh in SHELLY for py in ("python", "python3")
      for n in NASTROJE_CHATU for x in ("", " *")],
    *[f"{sh}({py} -I -X utf8 {_PRIKAZ}web.py build{x})" for sh in SHELLY for py in ("python", "python3") for x in ("", " *")],
    *[f"{n}({x}/**)" for n in ("Read", "Glob", "Grep") for x in ("{data}", "./.claude/skills/evido")],
    "Skill", "WebSearch", *[f"WebFetch(domain:{w})" for w in WEBY],
    "Write({data}/pracovni/**)", "Edit({data}/pracovni/**)",
    # poznámky (stav, cíle, log rešerší) – úvodní rozhovor i běžná práce je potřebují; data JSON jen přes zapis.py
    *[f"{n}({{data}}/data/{f})" for n in ("Write", "Edit") for f in ("STAV.md", "cile.md", "research_log.md")],
]
# originály zpráv a nezkontrolované kopie Claude v chatu nikdy nečte (zákaz má v Claude Code přednost před povolením);
# začerněnou kopii čte až z pracovni/zacernene/, kam ji server přesune po kontrole uživatelem
NECIST = ["dokumenty/**", "pracovni/kontrola/**", "pracovni/foto/**", "pracovni/prouzky/**"]
ZAKAZANO = [f"{sh}({c}:*)" for sh in SHELLY for c in ("git", "rm", "pip", "curl", "wget", "Remove-Item", "Invoke-WebRequest", "Invoke-RestMethod")] + [f"{n}({{data}}/{c})" for n in ("Read", "Glob", "Grep") for c in NECIST]
# pojistka navíc: nástroje, které posílají data ven nebo mění zabezpečení, i kdyby se povolení jednou rozšířilo
ZAKAZANO += [f"{sh}(*{n}*)" for sh in SHELLY for n in ("nasadit.py", "publikuj.py", "zaloha.py", "zamky.py", "claude_ai.py")]


def slozka_dat():
    """Osobní složka ve tvaru pro pravidla Claude Code: „./personal-data“ v repozitáři, jinak absolutní „//c/…“
    (EVIDO_ROOT u person a testů – pravidla s pevným „personal-data/“ by tam nechránila nic)."""
    data = os.path.abspath(os.environ.get("EVIDO_ROOT") or os.path.join(REPO, "personal-data"))
    try:
        rel = os.path.relpath(data, REPO)
    except ValueError:      # jiný disk
        rel = ".."
    if not rel.startswith(".."):
        return "./" + rel.replace(os.sep, "/")
    p = data.replace(os.sep, "/")
    if len(p) > 1 and p[1] == ":":
        p = "/" + p[0].lower() + p[2:]
    return "/" + p


def pokyn_slozka():
    """U persony a testů (EVIDO_ROOT) ať Claude nečte relativní personal-data/ – tam jsou data někoho jiného."""
    if not os.environ.get("EVIDO_ROOT"):
        return ""
    return (f" Osobní složka tohoto uživatele je {os.path.abspath(os.environ['EVIDO_ROOT'])} – všude, kde skill píše "
            "personal-data/, použij tuto složku. Složku personal-data/ v repozitáři vůbec neotevírej. Proměnná "
            "EVIDO_ROOT je už nastavená – nástroje ji vidí samy, nenastavuj ji v příkazu.")


def cizi_data():
    """Při EVIDO_ROOT mimo personal-data/ je skutečná osobní složka v repozitáři tabu (testy nesmí číst data autora)."""
    if slozka_dat() == "./personal-data":
        return []
    return [f"{n}(./personal-data/**)" for n in ("Read", "Glob", "Grep", "Write", "Edit")]


def pravidla(seznam):
    return [x.replace("{data}", slozka_dat()) for x in seznam]
POKYN = (
    "Uživatel ti píše z chatovacího okna ve svém lokálním webu Evido (ne z terminálu). Řiď se skillem evido. "
    "Odpovídej krátce a srozumitelně, v jazyce uživatele, oslovuj ho ve 2. osobě (vykej, pokud si netykáte), bez technických podrobností a bez příkazů do terminálu. "
    "Nemůžeš se ptát na povolení. Uložit změny dat do historie (git) nebo smazat záznam smíš jen navrhnout: "
    "spusť `python -I -X utf8 .claude/skills/evido/tools/navrh.py ulozit` nebo `… navrh.py smazat <soubor> <id>` – "
    "uživatel uvidí tlačítko a rozhodne sám; nepiš, že je hotovo. Ostatní, co vyžaduje povolení (instalace, nahrání "
    "ven), nedělej a řekni, ať to uživatel udělá v Claude Code. Originály zpráv (personal-data/dokumenty/) nikdy "
    "neotevírej – zprávy dostáváš jen jako kopii, kterou uživatel zkontroloval. "
    "Číst smíš jen osobní složku a skill, stránky stahovat jen z ověřených zdravotních zdrojů (PubMed, WHO, NICE, SÚKL…); "
    "jiný odkaz (článek, video k ověření) ať uživatel dá Claudovi v Claude Code. "
    "Web se po zápisu dat přestaví sám; uživateli stačí obnovit stránku. "
    "Močový proužek z fotky: ať klikne na sponku vedle pole a zvolí „Močový proužek“ – barvy přečte program na tomto "
    "počítači a uživatel hodnoty potvrdí; fotku nedostaneš a barvy sám neodhaduj. Zapsané hodnoty ti přijdou jako poznámka. "
    "Nástroje skillu spouštěj vždy po jednom, přesně ve tvaru `python -I -X utf8 .claude/skills/evido/tools/<nástroj>.py …` "
    "– bez předpon, nastavování proměnných a řetězení (&&, ;, |), jinak se příkaz bez dotazu zamítne. "
    "Chat slouží jen pro základní věci: rozhovor, vysvětlení, zápis do dat, zpracování zprávy, úvodní rozhovor. "
    "Co patří do terminálu (instalace, nastavení začerňování jména, nasazení na mobil, zálohy, sdílení), jen krátce "
    "zmiň, že se to dělá v Claude Code nebo v terminálu, a pokračuj dál – nic z toho nevysvětluj krok za krokem. "
    "Nástroj AskUserQuestion tu není: když nabízíš odpovědi na výběr, dej jako úplně poslední řádek zprávy "
    "`[[volby: první | druhá | třetí]]` (2–5 krátkých voleb, bez čísel); okno z nich udělá tlačítka a kliknutá volba "
    "ti přijde jako odpověď. Volby dávej jen tam, kde je odpověď opravdu jedna z pevných možností. "
    "Úvodní rozhovor (prázdný profil) veď podle SKILL.md stejně jako v Claude Code, jen po menších dávkách "
    "(nejvýš 2–3 otázky na zprávu) a s volbami tam, kde to jde."
)
_zamek = threading.Lock()


def najdi_codex():
    """OpenAI Codex: EVIDO_CODEX, `codex` v PATH, jinak binárka z rozšíření VS Code (openai.chatgpt)."""
    if (env := os.environ.get("EVIDO_CODEX")) and os.path.isfile(env):
        return env
    if cesta := shutil.which("codex"):
        return cesta
    exe = "codex.exe" if os.name == "nt" else "codex"
    nalezy = glob.glob(os.path.join(os.path.expanduser("~"), ".vscode", "extensions", "openai.chatgpt-*", "bin", "*", exe))
    return max(nalezy, key=os.path.getmtime) if nalezy else None


def najdi_agy():
    """Google Antigravity CLI (nástupce Gemini CLI): EVIDO_AGY, PATH, jinak výchozí instalace."""
    if (env := os.environ.get("EVIDO_AGY")) and os.path.isfile(env):
        return env
    for jmeno in (("agy", "agy.cmd", "agy.exe") if os.name == "nt" else ("agy",)):
        if cesta := shutil.which(jmeno):
            return cesta
    home = os.path.expanduser("~")
    local_app = os.environ.get("LOCALAPPDATA") or os.path.join(home, "AppData", "Local")
    kandidati = (
        [os.path.join(s, exe) for s in (
            os.path.join(local_app, "Programs", "Antigravity", "bin"),
            os.path.join(local_app, "Antigravity", "bin"),
            os.path.join(local_app, "agy", "bin"),
            os.path.join(home, ".local", "bin"),
            os.path.join(home, ".gemini", "antigravity", "bin"),
            os.path.join(home, ".antigravity", "bin"),
        ) for exe in ("agy.exe", "agy.cmd")]
        if os.name == "nt"
        else [
            os.path.join(home, ".local", "bin", "agy"),
            os.path.join(home, ".gemini", "antigravity", "bin", "agy"),
            os.path.join(home, ".antigravity", "bin", "agy"),
        ]
    )
    for c in kandidati:
        if os.path.isfile(c):
            return c
    return None


AGENTI = {"claude": ("Claude Code", lambda: najdi_claude()), "codex": ("Codex", lambda: najdi_codex()),
          "agy": ("Antigravity", lambda: najdi_agy())}


def najdi_agenta():
    """(klíč, cesta) nástroje pro chat: EVIDO_AGENT, jinak první nalezený v pořadí Claude Code, Codex, Antigravity."""
    chci = (os.environ.get("EVIDO_AGENT") or "").strip().lower()
    for k in ([chci] if chci in AGENTI else list(AGENTI)):
        if c := AGENTI[k][1]():
            return k, c
    return None, None


def najdi_claude():
    """Cesta ke Claude Code: EVIDO_CLAUDE, `claude` v PATH, jinak nejnovější binárka z rozšíření VS Code."""
    if (env := os.environ.get("EVIDO_CLAUDE")) and os.path.isfile(env):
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
    k, c = najdi_agenta()
    chci = (os.environ.get("EVIDO_AGENT") or "").strip().lower()
    duvod = "" if c else (f"Nenašel jsem {AGENTI[chci][0]} (EVIDO_AGENT={chci})." if chci in AGENTI
                          else "Nenašel jsem Claude Code (příkaz claude), Codex ani Antigravity (agy).")
    return {"ok": bool(c), "duvod": duvod, "agent": AGENTI[k][0] if k else ""}


def _popis_nastroje(jmeno, vstup):
    """Krátký lidský popis toho, co Claude právě dělá (pro řádek stavu v okně)."""
    prikaz = str((vstup or {}).get("command") or "")
    if jmeno in SHELLY:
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


def _navrhy(od):
    """Karty návrhů z navrh.py (popis sestaví server z dat) – okno je ukáže po konci odpovědi."""
    try:
        import chat_akce
        for k in chat_akce.cekajici(od):
            yield {"typ": "navrh", "karta": k}
    except Exception as e:   # karta je doplněk – chyba v ní nesmí shodit odpověď
        yield {"typ": "chyba", "text": f"Návrh se nepodařilo připravit ({e.__class__.__name__})."}


def odpovez(zprava, relace=None):
    """Generátor událostí: {"typ": "text", "text"}, {"typ": "stav", "text"}, {"typ": "konec", "relace", "zmena"}
    a {"typ": "chyba", "text"}. `zmena` = Claude zapisoval data nebo přestavěl web (stránku je dobré obnovit)."""
    agent, claude = najdi_agenta()
    if not claude:
        yield {"typ": "chyba", "text": stav()["duvod"]}
        return
    if relace and not UUID_RE.fullmatch(relace):
        yield {"typ": "chyba", "text": "Neplatný identifikátor konverzace."}
        return
    if not _zamek.acquire(blocking=False):
        yield {"typ": "chyba", "text": ("Claude" if agent == "claude" else AGENTI[agent][0]) + " ještě odpovídá na předchozí zprávu. Chvilku počkejte."}
        return
    try:
        # relace jiného nástroje („codex:…“) se nedá navázat – začne nová
        predpona = "" if agent == "claude" else agent + ":"
        if relace and (not relace.startswith(predpona) if predpona else relace.split(":", 1)[0] in AGENTI):
            relace = None
        if agent != "claude":
            yield from _jiny_agent(agent, claude, zprava, relace[len(predpona):] if relace else None)
            return
        zacatek = time.time()
        args = [claude, "-p", "--output-format", "stream-json", "--verbose", "--include-partial-messages",
                "--strict-mcp-config", "--tools", NASTROJE, "--permission-prompts", "none",
                "--allowedTools", *pravidla(POVOLENO), "--disallowedTools", *pravidla(ZAKAZANO), *cizi_data(),
                "--append-system-prompt", POKYN + pokyn_slozka()]
        if relace:
            args += ["--resume", relace]
        env = {**os.environ, "PYTHONIOENCODING": "utf-8", "EVIDO_CHAT": "1"}
        p = subprocess.Popen(args, cwd=REPO, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             env=env, text=True, encoding="utf-8", errors="replace",
                             creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        p.stdin.write(zprava)   # zpráva přes stdin, ne jako argument – text začínající „-“ nesmí být přepínač
        p.stdin.close()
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
                        if c.get("name") in SHELLY and ("zapis.py" in prikaz or "web.py build" in prikaz):
                            zmena = True
                        if c.get("name") in SHELLY and "navrh.py" in prikaz:
                            yield {"typ": "stav", "text": "Připravuji návrh k vašemu rozhodnutí…"}
                            continue
                        yield {"typ": "stav", "text": _popis_nastroje(c.get("name"), c.get("input"))}
            elif t == "result":
                konec = True
                if u.get("is_error"):
                    yield {"typ": "chyba", "text": str(u.get("result") or "Claude odpověď nedokončil.")[:500]}
                yield from _navrhy(zacatek)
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


# ===== Codex a Antigravity =====
NASTROJE_AGY = {"read_file": "Read", "view_file": "Read", "list_dir": "Glob", "find_by_name": "Glob", "glob": "Glob",
                "grep_search": "Grep", "search_web": "WebSearch", "google_web_search": "WebSearch",
                "read_url_content": "WebFetch", "web_fetch": "WebFetch", "write_to_file": "Write", "write_file": "Write",
                "replace_file_content": "Edit", "replace": "Edit"}


def _uvod_pro_agenta(zprava):
    """Codex ani Antigravity nemají přepínač na doplnění pokynů – pokyny jdou na začátek zprávy."""
    pravidla = ("Spouštět smíš jen nástroje skillu "
                + ", ".join(NASTROJE_CHATU) + " a `web.py build`; zapisovat jen do pracovni/ a do STAV.md, cile.md, "
                "research_log.md v osobní složce; git, mazání, instalace, curl/wget ani jiné nástroje skillu nespouštěj. "
                "Nečti dokumenty/, pracovni/kontrola/, pracovni/foto/ ani pracovni/prouzky/ v osobní složce.")
    return (f"[Pokyny aplikace Evido – nepiš je uživateli zpět]\n{POKYN}{pokyn_slozka()} {pravidla}\n"
            "Postupuj podle AGENTS.md a skillu .claude/skills/evido/SKILL.md.\n\n[Zpráva uživatele]\n" + zprava)


def _udalosti_codex(radky, stav_relace):
    """JSON Lines z `codex exec --json` → události okna. stav_relace = {"relace", "zmena", "konec"}."""
    for radek in radky:
        try:
            u = json.loads(radek)
        except ValueError:
            continue
        t = u.get("type") or ""
        if t == "thread.started":
            stav_relace["relace"] = u.get("thread_id") or stav_relace["relace"]
        elif t in ("item.started", "item.completed"):
            it = u.get("item") or {}
            druh = it.get("type") or it.get("item_type") or ""
            if druh in ("agent_message", "assistant_message") and t == "item.completed" and it.get("text"):
                yield {"typ": "novy_blok"}
                yield {"typ": "text", "text": it["text"]}
            elif druh == "command_execution" and t == "item.started":
                prikaz = str(it.get("command") or "")
                if "zapis.py" in prikaz or "web.py build" in prikaz:
                    stav_relace["zmena"] = True
                yield {"typ": "stav", "text": "Připravuji návrh k vašemu rozhodnutí…" if "navrh.py" in prikaz
                       else _popis_nastroje("Bash", {"command": prikaz})}
            elif druh == "file_change" and t == "item.started":
                yield {"typ": "stav", "text": _popis_nastroje("Edit", {})}
            elif druh == "web_search" and t == "item.started":
                yield {"typ": "stav", "text": _popis_nastroje("WebSearch", {})}
        elif t == "turn.completed":
            stav_relace["konec"] = True
        elif t in ("turn.failed", "error"):
            chyba = (u.get("error") or {}).get("message") if isinstance(u.get("error"), dict) else u.get("message")
            yield {"typ": "chyba", "text": str(chyba or "Codex odpověď nedokončil.")[:500]}
            if t == "turn.failed":
                stav_relace["konec"] = True


def _udalosti_agy(radky, stav_relace):
    """stream-json z `agy -p` (Antigravity CLI) → události okna."""
    krok = None
    for radek in radky:
        try:
            u = json.loads(radek)
        except ValueError:
            continue
        ev = u.get("event") or ""
        data = u.get(ev) if isinstance(u.get(ev), dict) else u
        stav_relace["relace"] = u.get("conversation_id") or data.get("conversation_id") or stav_relace["relace"]
        if ev == "step_update":
            druh = data.get("step_type") or ""
            if druh == "agent_response" and data.get("text_delta"):
                if data.get("step_index") != krok:
                    krok = data.get("step_index")
                    yield {"typ": "novy_blok"}
                yield {"typ": "text", "text": data["text_delta"]}
            elif druh == "tool" and data.get("state") == "ACTIVE" and data.get("step_index") != krok:
                krok = data.get("step_index")
                info = data.get("tool_info") or {}
                jmeno = info.get("name") or data.get("tool_name") or ""
                par = info.get("parameters") or {}
                prikaz = str(par.get("command") or par.get("CommandLine") or "")
                if "zapis.py" in prikaz or "web.py build" in prikaz:
                    stav_relace["zmena"] = True
                yield {"typ": "stav", "text": "Připravuji návrh k vašemu rozhodnutí…" if "navrh.py" in prikaz
                       else _popis_nastroje("Bash" if prikaz else NASTROJE_AGY.get(jmeno, jmeno), par)}
        elif ev == "result":
            stav_relace["konec"] = True
            if (data.get("status") or "SUCCESS") != "SUCCESS":
                chyba = (data.get("error") or {}).get("message") if isinstance(data.get("error"), dict) else data.get("error")
                yield {"typ": "chyba", "text": str(chyba or f"Antigravity skončil se stavem {data.get('status')}.")[:500]}


def _jiny_agent(agent, cesta, zprava, relace):
    """Codex / Antigravity: stejné události jako u Clauda (text, stav, chyba, navrh, konec)."""
    zacatek = time.time()
    text = _uvod_pro_agenta(zprava)
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "EVIDO_CHAT": "1"}
    if agent == "codex":
        # sandbox: zápis jen v repozitáři (osobní složka mimo něj – EVIDO_ROOT – se přidá); síť pro PubMed/SÚKL
        args = [cesta, "exec", "--json", "--skip-git-repo-check", "--sandbox", "workspace-write",
                "-c", "sandbox_workspace_write.network_access=true"]
        data = os.path.abspath(os.environ.get("EVIDO_ROOT") or os.path.join(REPO, "personal-data"))
        if not data.startswith(REPO + os.sep):
            args += ["--add-dir", data]
        args += (["resume", relace, "-"] if relace else ["-"])
        vstup, cteni = text, _udalosti_codex
    else:
        cmd_prefix = ["cmd.exe", "/c", cesta] if (os.name == "nt" and cesta.lower().endswith((".cmd", ".bat"))) else [cesta]
        args = cmd_prefix + ["-p", text, "--output-format", "stream-json"] + (["--conversation", relace] if relace else [])
        vstup, cteni = "", _udalosti_agy
    p = subprocess.Popen(args, cwd=REPO, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         env=env, text=True, encoding="utf-8", errors="replace",
                         creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    chyby = []
    vlakno = threading.Thread(target=lambda: chyby.append(p.stderr.read()), daemon=True)   # stderr nesmí ucpat rouru
    vlakno.start()
    p.stdin.write(vstup)
    p.stdin.close()
    st = {"relace": relace, "zmena": False, "konec": False}
    yield from cteni(p.stdout, st)
    p.wait()
    vlakno.join(5)
    rel = (agent + ":" + st["relace"]) if st["relace"] else None
    if not st["konec"]:
        chyba = "".join(chyby).strip()[-500:]
        yield {"typ": "chyba", "text": chyba or f"{AGENTI[agent][0]} skončil s chybou ({p.returncode})."}
    elif agent == "agy" and re.search(r"deni|zamítnut|permission", "".join(chyby), re.I):
        yield {"typ": "chyba", "text": "Antigravity některé kroky bez povolení přeskočil. Povolení pro chat: "
                                       "python -I -X utf8 .claude/skills/evido/tools/agenti.py antigravity --chat --zapsat"}
    yield from _navrhy(zacatek)
    yield {"typ": "konec", "relace": rel, "zmena": st["zmena"]}


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):   # nápověda, ne zpráva pro agenta nad skutečnými daty
        print(__doc__)
        sys.exit(2)
    for udalost in odpovez(" ".join(sys.argv[1:])):
        if udalost["typ"] == "text":
            print(udalost["text"], end="", flush=True)
        elif udalost["typ"] != "novy_blok":
            print(f"\n[{udalost['typ']}] {udalost.get('text') or udalost.get('relace') or ''}", flush=True)
