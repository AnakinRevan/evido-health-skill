#!/usr/bin/env python3
"""Pojistka před uložením (commitem) skillu: zkontroluje, že soubory, které by šly do repozitáře skillu, neobsahují
osobní údaje. Nic nekopíruje ani necommituje. Hodí se hlavně tomu, kdo skill upravuje (a posílá změny na GitHub).

Použití (z kořene repozitáře, na Windows `python -I -X utf8 …`):
  publikuj.py kontrola      prověří soubory, které git sleduje nebo by přidal (bez personal-data/ a ignorovaných)
  publikuj.py kontrola --push [<remote/větev>]
                            navíc projde všechny commity, které by šly ven (git log -p <remote>..HEAD; výchozí upstream
                            větve, jinak origin/main, bez remote celá historie): přidané řádky i zprávy commitů stejnými
                            vzory; vypíše změněné obrázky v docs/ k vizuální kontrole (obsah obrázku kontrola nevidí)

Kontrola osobních údajů: řetězce z personal-data/data (jména lékařů, hodnoty profilu, názvy diagnóz, Cloudflare projekt),
e-maily (kromě povolených), rodná čísla, telefonní čísla, git jméno/e-mail autora mimo LICENSE; navíc že git
nesleduje nic z personal-data/. Nálezy se vypíšou a skript skončí chybou; vědomé výjimky (přesný text) patří do
personal-data/docs/publikace_povoleno.txt, jedna na řádek; „slovo:<text>“ povolí obecný pojem všude. Jednoslovné
řetězce se hledají jen jako celé slovo („kreatin“ nenajde „kreatinin“).
"""
import json, os, re, subprocess, sys

SKILL = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
KOREN = os.path.abspath(os.path.join(SKILL, "..", "..", ".."))
MOJE = os.path.join(KOREN, "personal-data")
POVOLENO_SOUBOR = os.path.join(MOJE, "docs", "publikace_povoleno.txt")
POVOLENE_EMAILY = {"noreply@anthropic.com"}


def soubory():
    """(zdroj, cesta_relativně) – co git sleduje nebo by přidal (bez ignorovaných)."""
    r = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                       capture_output=True, text=True, encoding="utf-8", cwd=KOREN)
    return [(os.path.join(KOREN, x), x) for x in r.stdout.split(chr(0)) if x]


def citlive_retezce():
    """Řetězce z osobních dat, které se ve veřejném repu nesmí objevit."""
    r = set()

    def pridej(s, minimum=6):
        s = (s or "").strip()
        if isinstance(s, str) and len(s) >= minimum:
            r.add(s)
    d = os.path.join(MOJE, "data")
    def nacti(n, vychozi):
        try:
            return json.load(open(os.path.join(d, n + ".json"), encoding="utf-8"))
        except FileNotFoundError:
            return vychozi
        except ValueError:
            sys.exit(f"CHYBA: {n}.json je poškozený – kontrolu soukromí nejde udělat. Opravte ho (kontrola.py) a spusťte znovu.")
    for l in nacti("lekari", []):
        pridej(l.get("jmeno"))
        pridej(l.get("pracoviste"))
    for x in nacti("diagnozy", []):
        pridej(x.get("nazev"), 12)
    for x in nacti("leky", []):
        pridej(x.get("nazev"), 12)
    for x in nacti("zakroky", []):
        pridej(x.get("nazev"), 12)
    for x in nacti("laborator", []):   # textové výsledky (např. hodnocení vyšetření) a názvy laboratoří
        h = x.get("hodnota")
        if isinstance(h, str) and not re.fullmatch(r"[\d\s,.<>+\-–/]*", h):
            pridej(h, 12)
        pridej(x.get("laborator"), 12)
    for k, v in nacti("profil", {}).items():
        h = v.get("hodnota") if isinstance(v, dict) else v
        if isinstance(h, str):
            pridej(h, 10)
    for soubor in ("mereni", "laborator", "zpravy", "ockovani"):   # data záznamů uživatele v českém formátu (např. „1. 2. 2026“)
        for x in nacti(soubor, []):
            m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", str(x.get("datum") or ""))
            if m:
                r.add(f"{int(m.group(3))}. {int(m.group(2))}. {m.group(1)}")
    for jm in os.listdir(MOJE) if os.path.isdir(MOJE) else []:   # osobní slovníček: pojmy z dat uživatele
        if jm.startswith("slovnik") and jm.endswith(".json"):
            try:
                for x in json.load(open(os.path.join(MOJE, jm), encoding="utf-8")):
                    for t in x.get("termy", []):
                        pridej(t, 5)
            except (OSError, ValueError):
                pass
    try:
        cf = json.load(open(os.path.join(MOJE, "web", "cloudflare.json"), encoding="utf-8"))
        pridej(cf.get("projekt"))
    except (OSError, ValueError):
        pass
    for klic in ("user.name", "user.email"):
        try:
            pridej(subprocess.run(["git", "config", klic], capture_output=True, text=True, cwd=KOREN).stdout.strip(), 4)
        except OSError:
            pass
    return r


def povoleno():
    try:
        return {l.rstrip("\n") for l in open(POVOLENO_SOUBOR, encoding="utf-8") if l.strip() and not l.startswith("#")}
    except OSError:
        return set()


TELEFON = re.compile(r"(?<![\d.])(\+420 ?)?\d{3} ?\d{3} ?\d{3}(?![\d.])")
LINKA_116 = re.compile(r"(?<!\d)116(?: ?\d{3})?(?!\d)(?! \d)")   # evropské linky 116 / 116 xxx (116 123) nejsou osobní


def vzory_radku():
    """Funkce (cesta, řádek) → seznam nálezů; stejné vzory pro soubory i historii commitů."""
    cit = citlive_retezce()
    ok_vse = povoleno()
    # „slovo:<text>“ = obecný pojem, který se jen shoduje s daty (např. název doplňku nebo vyšetření) – smí být kdekoli
    ok_slova = {o[6:].strip().lower() for o in ok_vse if o.startswith("slovo:")}
    ok_texty = {o for o in ok_vse if not o.startswith("slovo:")}
    # jednoslovné citlivé texty hledat jen jako celé slovo („kreatin“ nesmí najít „kreatinin“)
    vzory = [(s, re.compile(r"(?<!\w)" + re.escape(s.lower()) + r"(?!\w)") if re.fullmatch(r"\w+", s) else None)
             for s in cit if s.lower() not in ok_slova]
    jmeno_autora = subprocess.run(["git", "config", "user.name"], capture_output=True, text=True, cwd=KOREN).stdout.strip()
    # rychlé síto: jeden regulární výraz se všemi texty – podrobně se řádek prochází, jen když v něm něco je (historie má statisíce řádků)
    sito = re.compile("|".join(re.escape(s.lower()) for s, _ in sorted(vzory, key=lambda x: -len(x[0])))) if vzory else None

    def radek_nalezy(dst, radek):
        if any(o in radek for o in ok_texty):
            return []
        n = []
        mal = radek.lower()
        for s, vz in (vzory if sito and sito.search(mal) else []):
            if (vz.search(mal) if vz else s.lower() in mal) and not (dst.endswith("LICENSE") and s == jmeno_autora):   # autor v licenci patří
                n.append(f"osobní údaj z dat: „{s[:50]}“")
        for m in re.findall(r"[\w.+-]+@[\w-]+\.[\w.]+", radek):
            if m.lower() not in POVOLENE_EMAILY and not m.lower().endswith(("@example.com", "@users.noreply.github.com")):
                n.append(f"e-mail „{m}“")
        if re.search(r"\b\d{6}/\d{3,4}\b", radek):
            n.append("vypadá jako rodné číslo")
        if TELEFON.search(LINKA_116.sub("", radek)):
            n.append("vypadá jako telefonní číslo")
        return n
    return radek_nalezy


def kontrola(seznam):
    radek_nalezy = vzory_radku()
    nalezy = []
    for src, dst in seznam:
        if not os.path.isfile(src):
            nalezy.append((dst, 0, "soubor chybí"))
            continue
        if src.endswith((".png", ".jpg", ".woff2", ".pdf")):
            continue
        try:
            text = open(src, encoding="utf-8").read()
        except UnicodeDecodeError:
            continue
        for i, radek in enumerate(text.splitlines(), 1):
            nalezy += [(dst, i, co) for co in radek_nalezy(dst, radek)]
    return nalezy


def git(*args):
    r = subprocess.run(["git"] + list(args), capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=KOREN)
    return r.returncode, r.stdout


def rozsah_pushe(remote=None):
    """Co by šlo ven: „<remote>..HEAD“ (upstream větve, jinak origin/main); bez remote celá historie (HEAD)."""
    for kand in ([remote] if remote else []) + ["@{u}", "origin/main"]:
        if git("rev-parse", "--verify", "--quiet", kand)[0] == 0:
            return f"{kand}..HEAD"
    if remote:
        sys.exit(f"CHYBA: {remote} neznám (git fetch?).")
    return "HEAD"


def kontrola_historie(rozsah):
    """Přidané řádky a zprávy všech commitů v rozsahu → (nálezy, změněné obrázky v docs/)."""
    radek_nalezy = vzory_radku()
    kod, log = git("log", "-p", "--no-color", "--format=@@COMMIT %h%n%B", rozsah)
    if kod:
        sys.exit(f"CHYBA: git log {rozsah} selhal.")
    nalezy, commit, soubor, ve_zprave = [], "", "", False
    for radek in log.splitlines():
        if radek.startswith("@@COMMIT "):
            commit, soubor, ve_zprave = radek[9:], "", True
            continue
        if radek.startswith("diff --git "):
            ve_zprave = False
            soubor = radek.split(" b/", 1)[-1]
            continue
        if ve_zprave:
            nalezy += [(f"commit {commit} (zpráva)", 0, co) for co in radek_nalezy("", radek)]
        elif radek.startswith("+") and not radek.startswith("+++") and not soubor.startswith("personal-data/"):
            nalezy += [(f"commit {commit} {soubor}", 0, co) for co in radek_nalezy(soubor, radek[1:])]
        elif soubor.startswith("personal-data/") and radek.startswith("+++ b/"):
            nalezy.append((f"commit {commit} {soubor}", 0, "osobní data nesmí do repozitáře skillu"))
    _, jmena = git("log", "--format=", "--name-only", "--diff-filter=AM", rozsah, "--", "docs")
    obrazky = sorted({j for j in jmena.splitlines() if j.lower().endswith((".png", ".jpg", ".jpeg", ".gif", ".webp", ".svg"))})
    return nalezy, obrazky


def main(argv):
    if len(argv) < 2 or argv[1] != "kontrola":
        print(__doc__)
        return 2
    seznam = soubory()
    nalezy = [(dst, 0, "osobní data nesmí do repozitáře skillu") for _, dst in seznam if dst.startswith("personal-data/")]
    nalezy += kontrola([(src, dst) for src, dst in seznam if not dst.startswith("personal-data/")])
    print(f"Souborů ke kontrole: {len(seznam)}")
    if "--push" in argv:
        i = argv.index("--push")
        rozsah = rozsah_pushe(argv[i + 1] if i + 1 < len(argv) and not argv[i + 1].startswith("-") else None)
        n_hist, obrazky = kontrola_historie(rozsah)
        print(f"Historie ke kontrole: {rozsah} ({git('rev-list', '--count', rozsah)[1].strip()} commitů)")
        nalezy += n_hist
        if obrazky:
            print("Změněné obrázky v docs/ – prohlédněte je očima (kontrola obsah obrázku nevidí):")
            for o in obrazky:
                print(f"  OBRÁZEK {o}")
    for dst, i, co in nalezy:
        print(f"  NÁLEZ {dst}:{i} – {co}")
    if nalezy:
        print(f"\nSTOP: {len(nalezy)} nálezů. Neukládejte; opravte je, nebo vědomé výjimky (přesný text) zapište do\n"
              f"{POVOLENO_SOUBOR}.")
        return 1
    print("Kontrola osobních údajů: čisto.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
