#!/usr/bin/env python3
"""Přístup z mobilu: nahraje sestavený web (web/dist) na Cloudflare Pages – JEN když je chráněný Cloudflare Access.

Použití (z kořene projektu, na Windows `python -I -X utf8 …`):
  nasadit.py zalozit            jednorázově: vymyslí nehádatelný název projektu, založí prázdný projekt Pages
                                (wrangler) a uloží název do web/cloudflare.json. Pak je NUTNÉ v Cloudflare Zero Trust
                                nastavit Access (návod vypíše) – do té doby se nic nenahraje.
  nasadit.py over               ověří, že adresa bez přihlášení nic neukáže (přesměrování na přihlášení Access)
  nasadit.py nahrat             sestaví web, ověří ochranu, nahraje, a ověří ochranu i u nové adresy nasazení
  nasadit.py stav               vypíše adresu a výsledek ověření
  nasadit.py heslo              (spouští uživatel sám v terminálu) heslo pro šifrovanou kopii: od teď se web před
                                nahráním zašifruje (AES-256-GCM) a v telefonu se odemkne tímto heslem; na serveru jsou
                                jen nečitelná data. Heslo se neukládá, jen klíč z něj (web/sifra.json, mimo git).
                                --vypnout = zpět bez šifrování (klíč smaže)

Instalace jako aplikace (PWA): soubory ve VEREJNE musí být v Access přes samostatnou aplikaci s politikou Bypass
(jen tyto cesty!), jinak Chrome vytvoří jen zástupce. Odhlášení: /cdn-cgi/access/logout (odkaz v menu webu).

--force jen při založení = klasické Cloudflare Pages (wrangler 4.17x jinak deleguje na Workers a selže);
existující projekt už běží přímo na Pages.
Předpoklady: účet Cloudflare (s 2FA), `wrangler` (npm i -g wrangler) a jednorázově `wrangler login` – spouští
uživatel sám v terminálu (otevře prohlížeč). Žádné tokeny ani hesla se neukládají do repa.
Bezpečnostní zásada: když ověření neprojde, nástroj NIC nenahraje. Pokud by někdy web byl vidět bez přihlášení,
okamžitě `wrangler pages project delete <název>` (smaže web z Cloudflare) a teprve pak hledat příčinu.
"""
import json, os, re, secrets, shutil, subprocess, sys, tempfile, urllib.error, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -I složku skriptu do cesty nepřidá
from spolecne import ROOT as KOREN, nacti   # osobní složka (personal-data/)
import adresy
KONFIG = os.path.join(KOREN, "web", "cloudflare.json")
SIFRA = os.path.join(KOREN, "web", "sifra.json")   # klíč z hesla pro šifrovanou kopii (nikdy heslo samotné)
KOL = 600000   # PBKDF2-SHA256 (OWASP 2023); stejné číslo dostane sifra.js v telefonu
ZASIFRUJ = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web_assets", "sifra", "zasifruj.mjs")
DIST = os.path.join(KOREN, "web", "dist")
def _fnm_node():
    """Node nainstalovaný přes fnm (Windows %APPDATA%, macOS/Linux ~/.local/share/fnm) – nejnovější verze, která tam je."""
    import glob
    vzory = [os.path.expandvars(r"%APPDATA%\fnm\node-versions\*\installation"),
             os.path.expanduser("~/.local/share/fnm/node-versions/*/installation/bin"),
             os.path.expanduser("~/Library/Application Support/fnm/node-versions/*/installation/bin")]
    nalez = sorted(p for v in vzory for p in glob.glob(v) if "%" not in p)
    return nalez[-1] if nalez else ""


FNM_NODE = _fnm_node()
# Soubory pro instalaci aplikace (PWA) – bez osobních dat; v Access mají vlastní aplikaci s politikou Bypass,
# jinak je Chrome při instalaci nestáhne a vytvoří jen zástupce s lištou prohlížeče.
VEREJNE = ["manifest.webmanifest", "icon-192.png", "icon-512.png", "icon-512-maskable.png", "icon-180.png", "sw.js"]
# hlavičky pro Cloudflare Pages (_headers): CSP stejná jako <meta> ve stránce + frame-ancestors (v meta nefunguje);
# zdravotní data (stránky a index hledání) se neukládají do mezipaměti prohlížeče ani sdílených proxy
CSP = ("default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; "
       "connect-src 'self'; form-action 'self'; base-uri 'none'; frame-ancestors 'none'")
HEADERS = ("/*\n  X-Robots-Tag: noindex, nofollow\n  Referrer-Policy: no-referrer\n  X-Content-Type-Options: nosniff\n  X-Frame-Options: DENY\n"
           f"  Content-Security-Policy: {CSP}\n  Permissions-Policy: camera=(), microphone=(), geolocation=()\n")


def hlavicky(dist):
    """_headers: společné hlavičky + Cache-Control: no-store pro stránky (HTML, i bez .html) a index hledání.
    Statické soubory (písma, 3D model) mezipaměť dál smějí – no-store se v _headers nedá přebít (hodnoty se spojují)."""
    cesty, pred = {"/"}, set()
    for koren, _, soubory in os.walk(dist):
        rel = os.path.relpath(koren, dist).replace(os.sep, "/")
        sl = "/" if rel == "." else f"/{rel}/"
        for f in soubory:
            if f in ("hledat.js", "sifra.js"):   # sifra.js: oprava (např. odhlášení) musí do telefonu hned
                cesty.add(sl + f)
            elif f.endswith(".html"):
                jm = f[:-5]
                p = next((p for p in ("report-", "source-", "zprava-", "zdroj-") if jm.startswith(p)), None)
                if p:
                    pred.add(sl + p)
                else:
                    cesty.add(sl + jm if jm != "index" else sl)   # /x.html Pages přesměruje na /x
        if rel == "soubory":   # originály zpráv (PDF, fotky)
            pred.add("/soubory/")
    pravidla = sorted(cesty) + [x + "*" for x in sorted(pred)]
    if len(pravidla) >= 100:   # Cloudflare Pages bere nejvýš 100 pravidel – zbytek by tiše ignoroval
        print(f"Pozn.: _headers má {len(pravidla)} pravidel pro no-store, Cloudflare jich vezme jen 100.")
    return HEADERS + "".join(f"{c}\n  Cache-Control: no-store\n" for c in pravidla)


def wrangler():
    cesty = [shutil.which("wrangler"), os.path.join(FNM_NODE, "wrangler.cmd"), os.path.join(FNM_NODE, "wrangler")]
    for p in cesty:
        if p and os.path.isfile(p):
            return p
    sys.exit("CHYBA: wrangler nenalezen. Nainstalujte Node.js (nodejs.org) a pak: npm i -g wrangler (viz reference/instalace.md).")


def spust(args, zachytit=False):
    env = {**os.environ, "WRANGLER_SEND_METRICS": "false", "PATH": FNM_NODE + os.pathsep + os.environ.get("PATH", "")}
    return subprocess.run([wrangler()] + args, cwd=KOREN, env=env, text=True, encoding="utf-8", errors="replace",
                          capture_output=zachytit)


def konfig():
    if not os.path.isfile(KONFIG):
        sys.exit("CHYBA: projekt ještě není založený – spusťte nasadit.py zalozit.")
    return json.load(open(KONFIG, encoding="utf-8"))


class _BezPresmerovani(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def chraneno(url):
    """(True/False, popis). Chráněno = přesměrování na přihlášení Cloudflare Access (nebo 401/403 od Access)."""
    op = urllib.request.build_opener(_BezPresmerovani)
    try:
        r = op.open(urllib.request.Request(url, headers={"User-Agent": "evido-kontrola"}), timeout=20)
        return False, f"HTTP {r.status} – stránka je VEŘEJNĚ dostupná bez přihlášení"
    except urllib.error.HTTPError as e:
        cil = e.headers.get("Location", "") or ""
        if e.code in (301, 302, 303, 307, 308):
            if "cloudflareaccess.com" in cil or "/cdn-cgi/access/" in cil:
                return True, "přesměrováno na přihlášení Cloudflare Access"
            return False, f"HTTP {e.code} přesměrování jinam ({cil[:80]}) – ochrana Access nenalezena"
        if e.code in (401, 403) and ("cf-access" in str(e.headers).lower() or "access" in (e.headers.get("Server", "") + cil).lower()):
            return True, f"HTTP {e.code} od Cloudflare Access"
        return False, f"HTTP {e.code} – ochrana Access nenalezena"
    except Exception as e:   # síť, DNS
        return False, f"nelze ověřit ({e.__class__.__name__}: {e})"


def pdf_online():
    """Volba z profilu `ulozeni.hodnota.pdf_online`: True (originály) / "zacernene" (jen začerněné kopie) / False,
    None = uživatel se ještě nerozhodl."""
    try:
        u = (nacti("profil").get("ulozeni") or {}).get("hodnota")
    except (OSError, ValueError, AttributeError):
        return None
    v = u.get("pdf_online") if isinstance(u, dict) else None
    if isinstance(v, str) and v.strip().lower() in ("zacernene", "začerněné", "anonymizovane"):
        return "zacernene"
    if isinstance(v, str):
        v = {"true": True, "ano": True, "yes": True, "false": False, "ne": False, "no": False}.get(v.strip().lower())
    return v if isinstance(v, bool) else None


def k_nahrani(dist, pdf, cil):
    """Složka, která se nahraje: vždy kopie `dist` v `cil` (lokální web se nemění) – bez originálů zpráv (soubory/),
    když chybí výslovný souhlas (pdf není True; u "zacernene" je v soubory/ jen začerněná kopie z vlastního sestavení); se šifrováním (web/sifra.json) zašifrovaná."""
    shutil.rmtree(cil, ignore_errors=True)
    koren = os.path.normcase(os.path.abspath(dist))
    shutil.copytree(dist, cil, ignore=lambda d, jm: ["soubory"] if pdf not in (True, "zacernene") and os.path.normcase(os.path.abspath(d)) == koren else [])
    if os.path.isfile(SIFRA):
        zasifruj(cil)
    return cil


CITLIVE_SOUBORY = ("diagnozy", "zpravy", "rodina", "pripady", "zakroky", "laborator")


def pocet_citlivych():
    """Kolik záznamů má „citlive: true“ (data.md) – ty se do mobilu nenahrají."""
    n = 0
    for s in CITLIVE_SOUBORY:
        try:
            n += sum(1 for x in nacti(s) if isinstance(x, dict) and x.get("citlive"))
        except (OSError, ValueError):
            pass
    return n


def node():
    for p in (shutil.which("node"), os.path.join(FNM_NODE, "node.exe"), os.path.join(FNM_NODE, "node")):
        if p and os.path.isfile(p):
            return p
    sys.exit("CHYBA: Node.js nenalezen (potřebuje ho i wrangler) – viz reference/instalace.md.")


def heslo(argv):
    """Interaktivně (uživatel v terminálu): heslo 2×, z něj klíč (PBKDF2) → web/sifra.json. Heslo se nikam neukládá."""
    import base64, getpass, hashlib
    if "--vypnout" in argv:
        if os.path.isfile(SIFRA):
            os.remove(SIFRA)
        print("Šifrování vypnuto – příští nahrání bude bez šifrování (jen za přihlášením Cloudflare Access).")
        return 0
    if not sys.stdin.isatty():
        sys.exit("Heslo zadejte sami v terminálu:  python -I -X utf8 .claude/skills/evido/tools/nasadit.py heslo")
    print("Heslo k datům v mobilu. V telefonu se pak přihlásíte dvakrát: nejdřív u Cloudflare (e-mail a kód – pustí\n"
          "dovnitř jen vás), potom tímto heslem (odemkne data – bez něj jsou nečitelná i pro Cloudflare). Heslo stačí\n"
          "zadat jednou na každém zařízení.\n"
          "Aspoň 10 znaků, nejlépe 3–4 slova (např. „modry-kos-pod-mostem“). Zapamatujte si ho –\n"
          "obnovit nejde; při zapomenutí zvolíte nové a web nahrajete znovu.")
    h = getpass.getpass("Heslo: ")
    if len(h) < 10:
        sys.exit("Heslo je kratší než 10 znaků – nic se nezměnilo.")
    if getpass.getpass("Heslo znovu: ") != h:
        sys.exit("Hesla se neshodují – nic se nezměnilo.")
    sul = secrets.token_bytes(16)
    klic = hashlib.pbkdf2_hmac("sha256", h.encode("utf-8"), sul, KOL, 32)
    os.makedirs(os.path.dirname(SIFRA), exist_ok=True)
    with open(SIFRA, "w", encoding="utf-8") as f:
        json.dump({"klic": klic.hex(), "sul": base64.b64encode(sul).decode(), "kol": KOL}, f)
    print(f"Uloženo ({SIFRA}). Teď web nahrajte znovu (řekněte Claudovi „nasaď“) – v telefonu pak zadáte toto heslo.")
    return 0


def zasifruj(slozka):
    """Zašifruje kopii webu ve `slozka` (Node, zasifruj.mjs). Selže-li, nenahraje se nic."""
    r = subprocess.run([node(), ZASIFRUJ, slozka, SIFRA], text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        sys.exit("NIC NENAHRÁNO: šifrování se nepovedlo (výše proč).")


def over(urls):
    ok = True
    for u in urls:
        v, popis = chraneno(u)
        print(f'{"OK   " if v else "CHYBA"} {u} – {popis}')
        ok &= v
    return ok


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 2
    prikaz = argv[1]
    if prikaz == "zalozit":
        if os.path.isfile(KONFIG):
            print(f'Projekt už existuje: {konfig()["projekt"]}')
            return 0
        if spust(["whoami"], True).returncode != 0:
            sys.exit("CHYBA: nejste přihlášen. V terminálu spusťte:  wrangler login")
        nazev = "evido-" + secrets.token_hex(5)
        r = spust(["pages", "project", "create", nazev, "--production-branch", "main", "--force"])
        if r.returncode != 0:
            return 1
        json.dump({"projekt": nazev, "adresa": f"https://{nazev}.pages.dev"}, open(KONFIG, "w", encoding="utf-8"), indent=1)
        print(f"""
Založeno: https://{nazev}.pages.dev (zatím prázdné). TEĎ nastavte Cloudflare Access – bez něj se nic nenahraje:
 1. dash.cloudflare.com → Zero Trust (první spuštění: zvolte název týmu a plán Free).
 2. Settings → Authentication → Login methods: „One-time PIN“ (kód e-mailem) musí být zapnutý.
 3. Access → Applications → Add an application → Self-hosted:
      Application domain:  {nazev}.pages.dev
      Přidat druhou doménu: *.{nazev}.pages.dev   (adresy jednotlivých nasazení)
      Session duration: např. 1 month
 4. Policy: Action Allow, Include → Emails → váš e-mail (jen ten). Uložit.
 5. Spusťte: nasadit.py over   → musí hlásit OK.""")
        return 0
    if prikaz == "heslo":
        return heslo(argv)
    if prikaz in ("over", "stav"):
        k = konfig()
        print(f'Projekt {k["projekt"]}: {k["adresa"]}')
        ok = over([k["adresa"] + "/", k["adresa"] + "/reports", k["adresa"] + "/index.html", k["adresa"] + "/manifest.webmanifest.html"])
        print("Soubory pro instalaci aplikace (mají být veřejné, nic osobního neobsahují):")
        for f in VEREJNE:
            v, popis = chraneno(f'{k["adresa"]}/{f}')
            print(f'{"za přihlášením" if v else "veřejné     "} {f} – {popis if v else "OK"}')
        return 0 if ok else 1
    if prikaz == "nahrat":
        k = konfig()
        if not over([k["adresa"] + "/", k["adresa"] + "/reports"]):
            print("\nNIC NENAHRÁNO: web není chráněný přihlášením. Nastavte Access (nasadit.py zalozit vypíše návod).")
            return 1
        web_py = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web.py")
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", web_py, "build"], cwd=KOREN)
        if r.returncode != 0:
            return 1
        tmp = tempfile.mkdtemp(prefix="evido-nasazeni-")
        zdroj = DIST
        citl = pocet_citlivych()
        pdf = pdf_online()
        if citl or pdf == "zacernene":   # kopie pro mobil se sestaví zvlášť: bez citlivých záznamů / jen se začerněnými kopiemi
            zdroj = os.path.join(tmp, "mobil")
            r = subprocess.run([sys.executable, "-I", "-X", "utf8", web_py, "build"], cwd=KOREN,
                               env={**os.environ, "EVIDO_WEB_VEN": zdroj, **({"EVIDO_BEZ_CITLIVYCH": "1"} if citl else {}),
                                    **({"EVIDO_SOUBORY": "zacernene"} if pdf == "zacernene" else {})})
            if r.returncode != 0:
                shutil.rmtree(tmp, ignore_errors=True)
                print("NIC NENAHRÁNO: kopii bez citlivých záznamů se nepodařilo sestavit.")
                return 1
            if citl:
                print(f"Citlivé záznamy ({citl}) zůstávají jen v tomto počítači – do mobilu se nenahrají.")
        open(os.path.join(zdroj, "_headers"), "w", encoding="utf-8").write(hlavicky(zdroj))
        open(os.path.join(zdroj, "robots.txt"), "w", encoding="utf-8").write("User-agent: *\nDisallow: /\n")
        open(os.path.join(zdroj, "_redirects"), "w", encoding="utf-8").write(adresy.presmerovani())   # staré české adresy → anglické
        if pdf is None:
            print("Pozn.: v profilu chybí volba, co ze zpráv nahrát do mobilu (ulozeni.pdf_online) – originály nenahrávám, "
                  "v mobilu bude jen přepis. Chcete-li tam originály, nebo jen začerněné kopie, řekněte to Claudovi.")
        elif pdf == "zacernene":
            print("Do mobilu jdou místo originálů jen začerněné kopie zpráv (zprávy bez schválené začerněné kopie jen jako přepis).")
        elif not pdf:
            print("Originály zpráv (PDF, fotky) se podle vaší volby nenahrávají – v mobilu bude jen přepis.")
        try:
            r = spust(["pages", "deploy", k_nahrani(zdroj, pdf, os.path.join(tmp, "dist")), "--project-name", k["projekt"],
                       "--branch", "main", "--commit-dirty=true"], True)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        print(r.stdout[-1500:], r.stderr[-1500:])
        if r.returncode != 0:
            print("Nahrání se nepovedlo.")
            return 1
        nove = sorted(set(re.findall(r"https://[a-z0-9-]+\." + re.escape(k["projekt"]) + r"\.pages\.dev", r.stdout + r.stderr)))
        print("\nKontrola po nahrání:")
        if not over([k["adresa"] + "/"] + [u + "/" for u in nove]):
            print(f'\n!!! WEB JE VIDĚT BEZ PŘIHLÁŠENÍ. Okamžitě smažte:  wrangler pages project delete {k["projekt"]}')
            return 1
        print(f'\nHotovo: {k["adresa"]} (v mobilu se přihlásíte kódem z e-mailu'
              + (' a pak heslem k šifrované kopii).' if os.path.isfile(SIFRA) else ').'))
        if not os.path.isfile(SIFRA):
            print("Tip: kopie na Cloudflare není šifrovaná. Šifrování vlastním heslem zapnete v terminálu: nasadit.py heslo")
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
