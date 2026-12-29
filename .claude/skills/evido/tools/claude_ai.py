#!/usr/bin/env python3
"""Evido v aplikaci Claude (claude.ai, Projekt) – poradce JEN PRO ČTENÍ: připraví soubory, které si uživatel nahraje sám.

Použití (z kořene repozitáře, na Windows `python -I -X utf8 …`):
  claude_ai.py skill            ZIP skillu pro claude.ai (Plugins → Upload plugin, dřív Customize → Skills) –
                                jen návody a nástroje, žádná osobní data
  claude_ai.py data             otisk dat k dnešku jako jeden soubor evido-data-RRRR-MM-DD.json (Projekt → Files);
                                --s-prepisy přidá i přepisy zpráv (víc kontextu, ale větší a citlivější soubor)
  claude_ai.py vse              obojí + text pokynů pro Projekt
  claude_ai.py rozbal <otisk> [složka]   v claude.ai: z otisku poskládá personal-data/data/ (výchozí ./personal-data),
                                ať tam běží kontrola.py a davky.py; jen pracovní kopie, změny se tam neukládají

Výstup jde do personal-data/claude-ai/ (soukromé, mimo repo). Nástroj nic nikam neposílá – nahrává uživatel sám,
až se rozhodne. V claude.ai se do dat nezapisuje: změny Claude shrne do bloku „Pro Claude Code“ a uživatel ho vloží
do Claude Code na počítači (reference/claude-ai.md).
"""
import datetime as dt, json, os, re, sys, zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -I složku skriptu do cesty nepřidá

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def _cil():
    from spolecne import ROOT   # až tady – `rozbal` běží v claude.ai, kde osobní složka ještě není
    return os.path.join(ROOT, "claude-ai")
# do claude.ai jen to, co se tam dá použít: web, nasazení, testy a vývojové nástroje zůstávají doma (velké a k ničemu)
NASTROJE = ["claude_ai.py", "spolecne.py", "kontrola.py", "davky.py", "pubmed.py", "sukl.py", "pdf_text.py", "zacerneni.py", "zacernit.py"]
BEZ_NAVODU = {"design.md", "testy.md", "instalace.md", "mobil.md"}
POKYNY = """Toto je můj projekt Evido – Moje zdraví (jen pro čtení).
- Používej skill evido; moje data jsou v souboru evido-data-….json v tomto projektu (otisk k datu v souboru).
- Do dat tady nic nezapisuj. Co by se mělo zapsat (nový lék, výsledek, termín, poznámka), shrň na konci odpovědi
  do bloku „Pro Claude Code“, který vložím do Evida na počítači.
- Odkazy na videa a články, které pošlu, ověřuj podle zdrojů (reference/novinky.md, zdroje.md).
- Nejsi lékař; varovné příznaky mají přednost před vším.
"""


def verze():
    try:
        for r in open(os.path.join(SKILL, "CHANGELOG.md"), encoding="utf-8"):
            if m := re.match(r"## (\d+\.\d+\.\d+)", r):
                return m.group(1)
    except OSError:
        pass
    return "?"


def zip_skillu():
    CIL = _cil()
    os.makedirs(CIL, exist_ok=True)
    cesta = os.path.join(CIL, "evido-skill.zip")
    soubory = ["SKILL.md", "LICENSE", "CHANGELOG.md", "requirements.txt"]
    soubory += [f"reference/{n}" for n in sorted(os.listdir(os.path.join(SKILL, "reference")))
                if n.endswith(".md") and n not in BEZ_NAVODU]
    soubory += [f"tools/{n}" for n in NASTROJE]
    with zipfile.ZipFile(cesta, "w", zipfile.ZIP_DEFLATED) as z:
        for s in soubory:
            p = os.path.join(SKILL, *s.split("/"))
            if os.path.isfile(p):
                z.write(p, "evido/" + s)   # kořen ZIPu = složka se stejným jménem jako skill (name: evido)
    print(f"Skill: {cesta} ({os.path.getsize(cesta) // 1024} kB, verze {verze()}, {len(soubory)} souborů, bez osobních dat)")
    return cesta


def otisk_dat(s_prepisy=False):
    from spolecne import ROOT
    CIL = _cil()
    data_dir = os.path.join(ROOT, "data")
    otisk = {"evido_otisk": {"datum": dt.date.today().isoformat(), "verze_evida": verze(),
                             "pozor": "Otisk jen pro čtení. Změny se zapisují v Claude Code na počítači (blok „Pro Claude Code“)."},
             "soubory": {}}
    for n in sorted(os.listdir(data_dir)):
        p = os.path.join(data_dir, n)
        if n.endswith(".json"):
            with open(p, encoding="utf-8") as f:
                otisk["soubory"][n] = json.load(f)
        elif n in ("STAV.md", "cile.md"):
            with open(p, encoding="utf-8") as f:
                otisk["soubory"][n] = f.read()
        elif n == "research_log.md":   # jen konec – co se dělo naposledy
            with open(p, encoding="utf-8") as f:
                otisk["soubory"][n + " (posledních 60 řádků)"] = "".join(f.readlines()[-60:])
    if s_prepisy and os.path.isdir(pd := os.path.join(ROOT, "prepisy")):
        otisk["prepisy"] = {}
        for n in sorted(os.listdir(pd)):
            if n.endswith((".md", ".txt")):
                with open(os.path.join(pd, n), encoding="utf-8", errors="replace") as f:
                    otisk["prepisy"][n] = f.read()
    os.makedirs(CIL, exist_ok=True)
    for stary in os.listdir(CIL):   # starší otisky pryč – ať se omylem nenahraje zastaralý
        if re.fullmatch(r"evido-data-\d{4}-\d{2}-\d{2}\.json", stary):
            os.remove(os.path.join(CIL, stary))
    cesta = os.path.join(CIL, f"evido-data-{otisk['evido_otisk']['datum']}.json")
    with open(cesta, "w", encoding="utf-8") as f:
        json.dump(otisk, f, ensure_ascii=False, separators=(",", ":"))
    print(f"Data: {cesta} ({os.path.getsize(cesta) // 1024} kB, {len(otisk['soubory'])} souborů"
          + (f", {len(otisk.get('prepisy', {}))} přepisů" if s_prepisy else "") + ")")
    print("  Obsahuje vaše zdravotní údaje – nahrajte ho jen tam, kde chcete (claude.ai je u firmy Anthropic).")
    return cesta


def rozbal(otisk, slozka="personal-data"):
    with open(otisk, encoding="utf-8") as f:
        o = json.load(f)
    if "evido_otisk" not in o:
        sys.exit("To není otisk Evida (chybí evido_otisk).")
    d = os.path.join(slozka, "data")
    os.makedirs(d, exist_ok=True)
    for n, obsah in o["soubory"].items():
        n = n.split(" ")[0]   # „research_log.md (posledních 60 řádků)“ → research_log.md
        if os.path.basename(n) != n:
            continue
        with open(os.path.join(d, n), "w", encoding="utf-8") as f:
            if isinstance(obsah, str):
                f.write(obsah)
            else:
                json.dump(obsah, f, ensure_ascii=False, indent=1)
    if o.get("prepisy"):
        os.makedirs(pd := os.path.join(slozka, "prepisy"), exist_ok=True)
        for n, t in o["prepisy"].items():
            if os.path.basename(n) == n:
                with open(os.path.join(pd, n), "w", encoding="utf-8") as f:
                    f.write(t)
    print(f"Rozbaleno do {os.path.abspath(slozka)} (otisk k {o['evido_otisk'].get('datum')}) – jen pracovní kopie.")


def main(argv):
    if len(argv) >= 3 and argv[1] == "rozbal":
        rozbal(argv[2], *argv[3:4])
        return 0
    if len(argv) < 2 or argv[1] not in ("skill", "data", "vse"):
        print(__doc__)
        return 2
    if argv[1] in ("skill", "vse"):
        zip_skillu()
    if argv[1] in ("data", "vse"):
        otisk_dat("--s-prepisy" in argv)
    if argv[1] == "vse":
        p = os.path.join(_cil(), "pokyny-projektu.txt")
        with open(p, "w", encoding="utf-8") as f:
            f.write(POKYNY)
        print(f"Pokyny pro Projekt: {p}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
