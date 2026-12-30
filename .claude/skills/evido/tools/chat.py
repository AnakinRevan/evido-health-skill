"""Chat s Claudem přímo z lokálního webu Evido (prototyp).

Server webu (`web.py serve`) předá zprávu sem; tady se spustí Claude Code bez okna (`claude -p`) v kořeni
repozitáře, takže má skill Evido i data. Odpověď se posílá zpátky po kouscích (generátor událostí).

Bezpečnost:
- jen vyjmenované nástroje skillu (NASTROJE_CHATU), čtení, hledání na webu a zápis do personal-data/pracovni/; vše ostatní (git, mazání,
  instalace) se bez dotazu zamítne – nikdo tu nemůže kliknout na „povolit“;
- žádné MCP servery (`--strict-mcp-config`), jedna odpověď naráz (zámek).

Ruční zkouška: python -I -X utf8 .claude/skills/evido/tools/chat.py "Jaké mám léky?"
"""
import glob, json, os, shutil, subprocess, sys, threading, time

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
POVOLENO = [
    *[f"{sh}({py} -I -X utf8 {_PRIKAZ}{n}{x})" for sh in SHELLY for py in ("python", "python3")
      for n in NASTROJE_CHATU for x in ("", " *")],
    *[f"{sh}({py} -I -X utf8 {_PRIKAZ}web.py build{x})" for sh in SHELLY for py in ("python", "python3") for x in ("", " *")],
    "Read", "Glob", "Grep", "Skill", "WebSearch", "WebFetch",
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
    if jmeno in SHELLY:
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
    claude = najdi_claude()
    if not claude:
        yield {"typ": "chyba", "text": stav()["duvod"]}
        return
    if not _zamek.acquire(blocking=False):
        yield {"typ": "chyba", "text": "Claude ještě odpovídá na předchozí zprávu. Chvilku počkejte."}
        return
    try:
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
