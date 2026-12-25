#!/usr/bin/env python3
"""Databáze léků SÚKL (ČR): kód SÚKL, skupina ATC, příbalová informace (PIL) a souhrn údajů o přípravku (SPC).
Posílá jen název léku nebo kód SÚKL – nikdy osobní údaje uživatele.

Použití (z kořene projektu, na Windows `python -I -X utf8 …`):
  sukl.py hledat "<název a síla>" [--pocet N]
                      registrované přípravky (kód SÚKL, název a balení, ATC skupina, výdej); vyber ten, který
                      sedí na krabičku (název, síla, léková forma) – velikost balení nevadí, leták je stejný;
                      když přesný přípravek mezi výsledky není: „nenašel jsem“, žádná náhrada
  sukl.py letak <kód SÚKL> [--text]
                      odkaz na stránku přípravku v databázi SÚKL (tam je vždy aktuální leták a SPC) a odkazy na PDF;
                      s --text stáhne příbalovou informaci a vypíše bod 1 „Co je … a k čemu se používá“
                      – podklad pro `co_to_je` v leky.json (reference/data.md)

Do leky.json se zapisuje `sukl` (kód, 7 číslic) – web z něj udělá odkaz „Příbalový leták (SÚKL)“ na stránku přípravku.
Přímé odkazy na PDF se při aktualizaci letáku mění, proto se do dat neukládají.
"""
import io, json, re, sys, urllib.request

API = "https://prehledy.sukl.cz/prehledy/v1"
STRANKA = "https://prehledy.sukl.cz/prehled_leciv.html#/leciva/{}"
UA = {"User-Agent": "evido-skill/1.0", "Content-Type": "application/json", "Accept": "application/json"}
VYDEJ = {"R": "na předpis", "F": "bez předpisu", "V": "bez předpisu s omezením", "C": "na předpis s omezením",
         "L": "jen v lékárně (vyhrazená)"}


def stranka(kod):
    return STRANKA.format(kod)


def _json(url, data=None):
    req = urllib.request.Request(url, data=json.dumps(data).encode() if data is not None else None, headers=UA,
                                 method="POST" if data is not None else "GET")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def hledat(dotaz, pocet=10):
    telo = {"filtr": dotaz, "pocet": pocet, "stranka": 1, "sort": ["nazev", "je_dodavka"], "smer": "asc", "leciveLatky": [],
            "leciveLatkyOperace": "OR", "atc": "", "cestaPodani": "", "drzitelRegistrace": [], "stavRegistrace": "",
            "zpusobVydeje": [], "uhrada": [], "dovoz": "", "jeDodavka": False, "stavZruseni": "N", "ochrannyPrvek": "X",
            "dostupnost": [], "omezenaDostupnost": False}
    d = _json(API + "/dlprc", telo)
    return d.get("data") or [], d.get("celkem") or 0


def dokumenty(kod):
    """{PIL: url, SPC: url, OBAL: url} – národní dokument přes API, centrálně registrovaný přes EMA."""
    d = _json(f"{API}/dlp/{kod}")
    out = {}
    for x in d.get("dokumenty") or []:
        url = x.get("link") or (f"{API}/dokumenty/{x['id']}" if x.get("id") else None)
        if url and x.get("typDokumentu"):
            out.setdefault(x["typDokumentu"], url)
    return d, out


def bod1(url):
    """Text bodu 1 příbalové informace („Co je … a k čemu se používá“)."""
    from pypdf import PdfReader
    req = urllib.request.Request(url, headers={"User-Agent": UA["User-Agent"]})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            pdf = PdfReader(io.BytesIO(r.read()))
    except OSError as x:   # EMA občas odmítne automatické stažení (429) – leták pak otevřít ručně
        return f"(PDF se nepodařilo stáhnout: {x} – otevři odkaz na leták a přečti bod 1 sám)"
    txt = "\n".join((s.extract_text() or "") for s in pdf.pages)
    # EMA: jeden PDF se SPC, obalem i letákem – leták začíná hlavičkou „Příbalová informace: informace pro …“
    m0 = re.search(r"PŘÍBALOVÁ\s+INFORMACE\s*:\s*INFORMACE\s+PRO", txt.upper())
    cast = txt[m0.start():] if m0 else txt
    starty = [m.start() for m in re.finditer(r"(?m)^\s*1\.\s*Co\s+(je|jsou)\b", cast)]
    if not starty:
        if "SOUHRN ÚDAJŮ O PŘÍPRAVKU" in txt[:3000].upper():
            return "(Leták jsem nenašel: pod letákem je v databázi SÚKL souhrn údajů o přípravku (SPC). Kód zapiš, co_to_je nech prázdné a řekni uživateli, že text letáku nebyl k dispozici.)"
        return None
    # první výskyt = obsah letáku, druhý = vlastní bod 1; další patří až k dalšímu letáku v PDF (EMA: jiná léková forma)
    zac = starty[1] if len(starty) > 1 else starty[0]
    m = re.search(r"(?m)^\s*2\.\s*\S", cast[zac + 5:])
    kon = zac + 5 + m.start() if m else zac + 2500
    return re.sub(r"[ \t]+", " ", cast[zac:kon]).strip()[:3000]


def main(argv):
    if len(argv) < 2 or argv[0] not in ("hledat", "letak"):
        print(__doc__)
        return 1
    if argv[0] == "hledat":
        pocet = int(argv[argv.index("--pocet") + 1]) if "--pocet" in argv else 10
        data, celkem = hledat(argv[1], pocet)
        if not data:
            print("Nenašel jsem. Zkontroluj jen překlep v názvu – jiný přípravek se stejnou látkou nedosazuj, uživateli řekni „nenašel jsem“.")
            return 0
        for x in data:
            atc = x.get("atc") or {}
            print(f'{x["kodSUKL"]}  {x.get("nazevLP")} {x.get("doplnekNazvu") or ""}'.rstrip())
            print(f'         ATC {atc.get("kod", "?")} {((atc.get("nazev") or {}).get("cs") or "").lower()} · '
                  f'{VYDEJ.get(x.get("zpusobVydeje"), x.get("zpusobVydeje") or "?")} · {stranka(x["kodSUKL"])}')
        if celkem > len(data):
            print(f"… a dalších {celkem - len(data)} (upřesni dotaz nebo --pocet)")
        return 0
    kod = argv[1].strip()
    if not re.fullmatch(r"\d{7}", kod):
        print("Kód SÚKL má 7 číslic (např. 0012345).")
        return 1
    d, dok = dokumenty(kod)
    atc = d.get("atc") or {}
    print(f'{d.get("nazevLP")} {d.get("doplnekNazvu") or ""}'.rstrip())
    print(f'ATC {atc.get("kod", "?")} {((atc.get("nazev") or {}).get("cs") or "").lower()}')
    print(f"Stránka přípravku (do dat jen kód): {stranka(kod)}")
    for t, n in (("PIL", "Příbalová informace"), ("SPC", "Souhrn údajů o přípravku")):
        if t in dok:
            print(f"{n}: {dok[t]}")
    if "--text" in argv:
        if "PIL" not in dok:
            print("Příbalová informace v databázi chybí.")
            return 0
        b = bod1(dok["PIL"])
        print("\n--- Bod 1 příbalové informace ---\n" + (b or "(bod 1 jsem v textu nenašel – otevři PDF a přečti ho sám; když ani tam není, co_to_je nech prázdné)"))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
