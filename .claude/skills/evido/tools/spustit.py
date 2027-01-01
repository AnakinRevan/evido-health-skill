#!/usr/bin/env python3
"""Spouštěč Evida na dvojklik – pro toho, kdo chce jen web s chatem, bez VS Code a bez psaní příkazů.

Spouští ho `Evido.bat` (Windows) nebo `Evido.command` (macOS/Linux) v kořeni repozitáře:
  1. chybí-li knihovny (requirements.txt), nabídne jejich instalaci (bez nich web i chat fungují, jen hůř čtou PDF a fotky);
  2. chybí-li `personal-data/`, založí ji (zalozit.py) – úvodní rozhovor pak vede chat ve webu;
  3. postaví web, spustí lokální server (web.py serve) a otevře prohlížeč na http://127.0.0.1:8765.
Běží-li už server, jen otevře prohlížeč. Okno konzole musí zůstat otevřené – jeho zavřením se Evido vypne.

Ručně: python -I -X utf8 .claude/skills/evido/tools/spustit.py [--bez-prohlizece] [--port 8765]
"""
import json, locale, os, socket, subprocess, sys, threading, time, webbrowser

TOOLS = os.path.dirname(os.path.abspath(__file__))
SKILL = os.path.dirname(TOOLS)
REPO = os.path.dirname(os.path.dirname(os.path.dirname(SKILL)))
DATA = os.path.abspath(os.environ.get("EVIDO_ROOT") or os.path.join(REPO, "personal-data"))   # EVIDO_ROOT = zkouška na personě
PORT = int(sys.argv[sys.argv.index("--port") + 1]) if "--port" in sys.argv else 8765
URL = f"http://127.0.0.1:{PORT}/"

TEXTY = {
    "cs": {"start": "Spouštím Evido…", "lib": "Chybí knihovny pro čtení PDF a fotek ({}). Evido funguje i bez nich, jen hůř čte zprávy.",
           "lib_q": "Nainstalovat je teď? (a = ano, n = ne) ", "lib_ok": "Knihovny jsou nainstalované.",
           "lib_chyba": "Instalace se nepovedla. Postup: .claude/skills/evido/reference/instalace.md",
           "nova": "Zakládám vaši osobní složku personal-data/ (zůstane jen v tomto počítači)…",
           "web": "Připravuji web…", 
           "claude": "Nenašel jsem Antigravity (agy) ani jiného podporovaného AI asistenta. Web poběží, ale chat ne. Zkontrolujte instalaci Antigravity a přihlaste se v terminálu příkazem „agy login“.",
           "bezi": "Evido už běží – otevírám prohlížeč.", "hotovo": "Evido běží na {}",
           "okno": "Toto okno nechte otevřené. Zavřením Evido vypnete.", "konec": "Stiskněte Enter pro zavření."},
    "sk": {"start": "Spúšťam Evido…", "lib": "Chýbajú knižnice na čítanie PDF a fotiek ({}). Evido funguje aj bez nich, len horšie číta správy.",
           "lib_q": "Nainštalovať ich teraz? (a = áno, n = nie) ", "lib_ok": "Knižnice sú nainštalované.",
           "lib_chyba": "Inštalácia sa nepodarila. Postup: .claude/skills/evido/reference/instalace.md",
           "nova": "Zakladám vašu osobnú zložku personal-data/ (zostane len v tomto počítači)…",
           "web": "Pripravujem web…",
           "claude": "Nenašiel som Antigravity (agy) ani iného podporovaného AI asistenta. Web pobeží, ale chat nie. Skontrolujte inštaláciu Antigravity a prihláste sa v termináli príkazom „agy login“.",
           "bezi": "Evido už beží – otváram prehliadač.", "hotovo": "Evido beží na {}",
           "okno": "Toto okno nechajte otvorené. Zatvorením Evido vypnete.", "konec": "Stlačte Enter na zatvorenie."},
    "de": {"start": "Evido wird gestartet…", "lib": "Bibliotheken zum Lesen von PDFs und Fotos fehlen ({}). Evido funktioniert auch ohne, liest Befunde aber schlechter.",
           "lib_q": "Jetzt installieren? (j = ja, n = nein) ", "lib_ok": "Bibliotheken sind installiert.",
           "lib_chyba": "Installation fehlgeschlagen. Anleitung: .claude/skills/evido/reference/instalace.md",
           "nova": "Ihr persönlicher Ordner personal-data/ wird angelegt (bleibt nur auf diesem Computer)…",
           "web": "Web wird vorbereitet…",
           "claude": "Antigravity (agy) oder ein anderer unterstützter KI-Assistent wurde nicht gefunden. Das Web läuft, der Chat nicht. Prüfen Sie die Antigravity-Installation und melden Sie sich im Terminal mit „agy login“ an.",
           "bezi": "Evido läuft bereits – Browser wird geöffnet.", "hotovo": "Evido läuft auf {}",
           "okno": "Lassen Sie dieses Fenster offen. Wenn Sie es schließen, wird Evido beendet.", "konec": "Enter drücken zum Schließen."},
    "en": {"start": "Starting Evido…", "lib": "Libraries for reading PDFs and photos are missing ({}). Evido works without them but reads reports less well.",
           "lib_q": "Install them now? (y = yes, n = no) ", "lib_ok": "Libraries installed.",
           "lib_chyba": "Installation failed. Steps: .claude/skills/evido/reference/instalace.md",
           "nova": "Creating your personal folder personal-data/ (it stays on this computer only)…",
           "web": "Preparing the web app…",
           "claude": "Antigravity (agy) or another supported AI assistant not found. The web app will run, the chat will not. Check your Antigravity installation and sign in via terminal with „agy login“.",
           "bezi": "Evido is already running – opening the browser.", "hotovo": "Evido is running at {}",
           "okno": "Keep this window open. Closing it stops Evido.", "konec": "Press Enter to close."},
}


def jazyk():
    """Jazyk z profilu; u nového uživatele podle jazyka systému (cs/sk/de, jinak angličtina)."""
    try:
        j = (json.load(open(os.path.join(DATA, "data", "profil.json"), encoding="utf-8-sig")).get("jazyk") or {}).get("hodnota")
        if j in TEXTY:
            return j
    except (OSError, ValueError, AttributeError):
        pass
    try:
        loc = (locale.getlocale()[0] or "").lower()
    except ValueError:
        loc = ""
    for k, vzory in (("cs", ("cs", "czech")), ("sk", ("sk", "slovak")), ("de", ("de", "german"))):
        if loc.startswith(vzory):
            return k
    return "en"


def nastav_jazyk_webu():
    """Nový uživatel si jazyk nevybírá: web se postaví v jazyce systému (profil `jazyk_webu`, původ odhad) a chat
    ho převezme ze stránky. Uživatel ho může kdykoli změnit – stačí to napsat Claudovi."""
    try:
        p = json.load(open(os.path.join(DATA, "data", "profil.json"), encoding="utf-8-sig"))
    except (OSError, ValueError):
        return
    if (p.get("jazyk") or {}).get("hodnota") or (p.get("jazyk_webu") or {}).get("hodnota"):
        return
    vstup = json.dumps({"jazyk_webu": {"hodnota": jazyk(), "puvod": "odhad", "zjisteno": time.strftime("%Y-%m-%d")}})
    nastroj("zapis.py", "profil", "-", input=vstup, text=True, encoding="utf-8", capture_output=True)


def nastroj(jmeno, *args, **kw):
    return subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(TOOLS, jmeno), *args], cwd=REPO, **kw)


def port_bezi():
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", PORT)) == 0


def chybejici_knihovny():
    chybi = []
    for modul, balik in (("pypdf", "pypdf"), ("PIL", "pillow"), ("pillow_heif", "pillow-heif"), ("numpy", "numpy")):
        try:
            __import__(modul)
        except ImportError:
            chybi.append(balik)
    return chybi


def knihovny(t):
    chybi = chybejici_knihovny()
    if not chybi:
        return
    print(t["lib"].format(", ".join(chybi)))
    try:
        odp = input(t["lib_q"]).strip().lower()
    except EOFError:
        odp = ""
    if odp[:1] not in ("a", "y", "j"):
        return
    # PIP_USER=0: python -I nevidí uživatelskou složku balíčků (reference/instalace.md → Past)
    r = subprocess.run([sys.executable, "-m", "pip", "install", "-r", os.path.join(SKILL, "requirements.txt")],
                       env={**os.environ, "PIP_USER": "0"})
    print(t["lib_ok"] if r.returncode == 0 else t["lib_chyba"])


def otevri_az_pobezi():
    for _ in range(120):
        if port_bezi():
            webbrowser.open(URL)
            return
        time.sleep(0.5)


def main(argv):
    if len(argv) > 1 and argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0
    prohlizec = "--bez-prohlizece" not in argv
    sys.stdout.reconfigure(line_buffering=True)   # hlášky v pořadí i před výstupem nástrojů
    t = TEXTY[jazyk()]
    print(t["start"])
    if port_bezi():
        print(t["bezi"])
        if prohlizec:
            webbrowser.open(URL)
        return 0
    knihovny(t)
    if not os.path.exists(os.path.join(DATA, "data", "STAV.md")):
        print(t["nova"])
        cil = [] if not os.environ.get("EVIDO_ROOT") else ["--cil", os.path.dirname(DATA)]
        if nastroj("zalozit.py", *cil, capture_output=True).returncode != 0:
            return 1
    nastav_jazyk_webu()
    print(t["web"])   # web staví `web.py serve` sám
    sys.path.insert(0, TOOLS)
    import chat
    if not chat.najdi_agenta()[1]:   # Claude Code, Codex nebo Antigravity
        print(t["claude"])
    print(t["hotovo"].format(URL))
    print(t["okno"])
    if prohlizec:
        threading.Thread(target=otevri_az_pobezi, daemon=True).start()
    try:
        return nastroj("web.py", "serve", "--port", str(PORT)).returncode
    except KeyboardInterrupt:
        return 0


if __name__ == "__main__":
    kod = main(sys.argv)
    if kod:   # chyba: okno spuštěné dvojklikem by se hned zavřelo a hlášku by nikdo neviděl
        try:
            input(TEXTY[jazyk()]["konec"])
        except (EOFError, KeyboardInterrupt):
            pass
    sys.exit(kod)
