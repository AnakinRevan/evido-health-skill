"""Močový testovací proužek (URS-14, URS-10 a podobné) – ruční zápis odečtu do laboratoře.

Uživatel odečte barvy políček podle stupnice na obalu a řekne výsledek; nástroj ho převede na jednotné záznamy
v data/laborator.json („Moč – glukóza (proužek)“ …), doplní příznak mimo normu a zapíše přes zapis.py.
Výklad, čas odečtu a rušivé vlivy: reference/prouzky.md.

Použití (z kořene projektu, na Windows `python -I -X utf8 …`):
  prouzek.py polozky                         políčka proužku, zkratky a povolené hodnoty
  prouzek.py zapsat <RRRR-MM-DD> klic=hodnota … [--znacka "URS-14"] [--cas HH:MM] [--poznamka "…"] [--bez-webu]
      např. prouzek.py zapsat 2026-12-30 leu=neg nit=neg ubg=norm pro=stopy ph=6 bld=neg sg=1.020 ket=neg
            bil=neg glu=neg vc=1+ mal=10 cre="8.8 mmol/l" ca="2.5 mmol/l" --znacka URS-14
      Uvádějte jen políčka, která proužek má. Hodnoty: neg, stopy, 1+ až 4+ (i +, ++…), u nitritů poz/neg,
      u urobilinogenu norm; pH a hustota číslem; mikroalbumin v mg/l; kreatinin a vápník číslem s jednotkou ze stupnice.
      --cas odliší dva proužky z jednoho dne.
  prouzek.py foto <fotka> [--profil urs14|urs11|urs10] [--poradi leu,nit,…] [--kontrola <obrazek.jpg>] [--json]
      Odečet z fotky (proužek na tmavé podložce vedle stupnice na dóze, viz reference/prouzky.md): najde políčka
      i stupnici, porovná barvy a vypíše NÁVRH příkazu `zapsat`. Nic nezapisuje. Nejistá políčka potvrdí uživatel.
      --kontrola uloží fotku s vyznačenými políčky (dej ji do pracovni/, ukaž uživateli).

Výsledek proužku je orientační: pozitivní nález patří k ověření v laboratoři, ne k diagnóze.
"""
import json, os, re, subprocess, sys

if os.path.dirname(os.path.abspath(__file__)) not in sys.path:   # python -I nepřidává složku skriptu
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spolecne

# klíč: (název do parametru, druh, poznámka k výkladu)
#   druh: "kval" negativní/stopy/1+…; "nit" negativní/pozitivní; "ubg" normální/1+…; "vc" jako kval, ale bez příznaku;
#         ("cislo", ref_od, ref_do) bezrozměrné číslo; "mal" mg/l; "jedn" číslo s jednotkou, bez normy
POLOZKY = {
    "leu": ("leukocyty", "kval"),
    "nit": ("nitrity", "nit"),
    "ubg": ("urobilinogen", "ubg"),
    "pro": ("bílkovina", "kval"),
    "ph": ("pH", ("cislo", 4.5, 8.0)),
    "bld": ("krev", "kval"),
    "sg": ("hustota", ("cislo", 1.005, 1.030)),
    "ket": ("ketony", "kval"),
    "bil": ("bilirubin", "kval"),
    "glu": ("glukóza", "kval"),
    "vc": ("vitamin C", "vc"),
    "mal": ("mikroalbumin", "mal"),
    "cre": ("kreatinin", "jedn"),
    "ca": ("vápník", "jedn"),
}
# běžné zkratky z obalů proužků → klíč
ALIAS = {"leuko": "leu", "wbc": "leu", "nitrit": "nit", "nitrity": "nit", "uro": "ubg", "urobilinogen": "ubg",
         "prot": "pro", "protein": "pro", "bilkovina": "pro", "blo": "bld", "ery": "bld", "krev": "bld", "hb": "bld",
         "s.g.": "sg", "hustota": "sg", "ket": "ket", "ketony": "ket", "bili": "bil", "glukoza": "glu", "glc": "glu",
         "asc": "vc", "aa": "vc", "vitc": "vc", "alb": "mal", "ma": "mal", "mikroalbumin": "mal", "crea": "cre",
         "kreatinin": "cre", "cal": "ca", "vapnik": "ca"}
# data jsou v jazyce uživatele (profil `jazyk`): názvy políček a slovní hodnoty; neznámý jazyk → angličtina
NAZVY = {
    "cs": dict(leu="leukocyty", nit="nitrity", ubg="urobilinogen", pro="bílkovina", ph="pH", bld="krev", sg="hustota",
               ket="ketony", bil="bilirubin", glu="glukóza", vc="vitamin C", mal="mikroalbumin", cre="kreatinin", ca="vápník"),
    "sk": dict(leu="leukocyty", nit="nitrity", ubg="urobilinogén", pro="bielkovina", ph="pH", bld="krv", sg="hustota",
               ket="ketóny", bil="bilirubín", glu="glukóza", vc="vitamín C", mal="mikroalbumín", cre="kreatinín", ca="vápnik"),
    "de": dict(leu="Leukozyten", nit="Nitrit", ubg="Urobilinogen", pro="Eiweiß", ph="pH", bld="Blut", sg="spezifisches Gewicht",
               ket="Ketone", bil="Bilirubin", glu="Glukose", vc="Vitamin C", mal="Mikroalbumin", cre="Kreatinin", ca="Kalzium"),
    "en": dict(leu="leukocytes", nit="nitrite", ubg="urobilinogen", pro="protein", ph="pH", bld="blood", sg="specific gravity",
               ket="ketones", bil="bilirubin", glu="glucose", vc="vitamin C", mal="microalbumin", cre="creatinine", ca="calcium"),
}
SLOVA = {
    "cs": dict(neg="negativní", stopy="stopy", poz="pozitivní", norm="normální", pod="pod {0}", moc="Moč", prouzek="proužek",
               lab="domácí proužek", vc="vitamin C v moči může dát falešně negativní glukózu, krev a leukocyty",
               mal="od 30 mg/l ověřit poměr albumin/kreatinin v laboratoři"),
    "sk": dict(neg="negatívny", stopy="stopy", poz="pozitívny", norm="normálny", pod="pod {0}", moc="Moč", prouzek="prúžok",
               lab="domáci prúžok", vc="vitamín C v moči môže dať falošne negatívnu glukózu, krv a leukocyty",
               mal="od 30 mg/l overiť pomer albumín/kreatinín v laboratóriu"),
    "de": dict(neg="negativ", stopy="Spuren", poz="positiv", norm="normal", pod="unter {0}", moc="Urin", prouzek="Teststreifen",
               lab="Urin-Teststreifen zu Hause", vc="Vitamin C im Urin kann Glukose, Blut und Leukozyten falsch negativ erscheinen lassen",
               mal="ab 30 mg/l das Albumin-Kreatinin-Verhältnis im Labor prüfen"),
    "en": dict(neg="negative", stopy="trace", poz="positive", norm="normal", pod="below {0}", moc="Urine", prouzek="dipstick",
               lab="home urine dipstick", vc="vitamin C in urine can make glucose, blood and leukocytes falsely negative",
               mal="from 30 mg/l check the albumin-to-creatinine ratio in a laboratory"),
}


def jazyk():
    try:
        j = str(((spolecne.nacti("profil").get("jazyk") or {}).get("hodnota")) or "cs").lower()[:2]
    except (OSError, ValueError):
        j = "cs"
    return j if j in SLOVA else "en"
MIKROALBUMIN_HRANICE = 30   # mg/l – od této koncentrace ověřit poměr albumin/kreatinin v laboratoři (reference/prouzky.md)


def bez_diakritiky(t):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")


def stupen(v):
    """Kód stupně: neg, stopy, 1+ … 4+ (do dat se převede na slovo v jazyce uživatele)."""
    t = bez_diakritiky(v).strip().lower().replace(" ", "")
    if t in ("neg", "negativni", "negativny", "-", "0", "nic", "negative", "negativ"):
        return "neg"
    if t in ("stopy", "stopa", "trace", "tr", "±", "+-", "spuren"):
        return "stopy"
    m = re.fullmatch(r"([1-4])\+|(\+{1,4})", t)
    if m:
        return f"{m.group(1) or len(m.group(2))}+"
    return None


def cislo(v):
    try:
        return float(str(v).replace(",", ".").strip())
    except ValueError:
        return None


def zaznam(klic, hodnota, datum, znacka, cas, poznamka, jaz="cs"):
    druh = POLOZKY[klic][1]
    S = SLOVA[jaz]
    slovo = lambda kod: S.get(kod, kod)   # 1+ … 4+ zůstávají
    z = {"id": f"{datum}_prouzek{'_' + cas.replace(':', '') if cas else ''}_{klic}", "datum": datum,
         "parametr": f"{S['moc']} – {NAZVY[jaz][klic]} ({S['prouzek']})", "laborator": S["lab"] + (" " + znacka if znacka else ""),
         "puvod": "pamet", "zjisteno": spolecne.dnes().isoformat(), "priznak": ""}
    if druh in ("kval", "vc"):
        s = stupen(hodnota)
        if not s:
            raise ValueError(f"{klic}={hodnota}: čekám neg, stopy nebo 1+ až 4+")
        z["hodnota"] = slovo(s)
        if druh == "kval":
            z["ref_text"] = S["neg"]
            if s != "neg":
                z["priznak"] = "H"
        elif s != "neg":
            z["poznamka"] = S["vc"]
    elif druh == "nit":
        z["ref_text"] = S["neg"]
        t = bez_diakritiky(hodnota).strip().lower()
        if t in ("neg", "negativni", "negativny", "-", "0", "negative", "negativ"):
            z["hodnota"] = S["neg"]
        elif t in ("poz", "pozitivni", "pozitivny", "+", "1+", "positive", "positiv"):
            z["hodnota"], z["priznak"] = S["poz"], "H"
        else:
            raise ValueError(f"{klic}={hodnota}: čekám neg nebo poz")
    elif druh == "ubg":
        z["ref_text"] = S["norm"]
        t = bez_diakritiky(hodnota).strip().lower()
        if t in ("norm", "normalni", "normalny", "normal", "n", "neg", "negativni", "0"):
            z["hodnota"] = S["norm"]
        else:
            s = stupen(hodnota)
            if not s or s in ("neg", "stopy"):
                raise ValueError(f"{klic}={hodnota}: čekám norm nebo 1+ až 4+")
            z["hodnota"], z["priznak"] = s, "H"
    elif druh == "mal":
        c = cislo(re.sub(r"\s*mg/l\s*$", "", hodnota, flags=re.I))
        if c is None:
            raise ValueError(f"{klic}={hodnota}: čekám číslo v mg/l (10, 30, 80, 150)")
        z.update(hodnota=c, jednotka="mg/l", ref_text=S["pod"].format(MIKROALBUMIN_HRANICE))
        if c >= MIKROALBUMIN_HRANICE:
            z["priznak"] = "H"
            z["poznamka"] = S["mal"]
    elif druh == "jedn":
        m = re.fullmatch(r"\s*([0-9]+(?:[.,][0-9]+)?)\s*([^\W\d_].*?)\s*", hodnota)   # jednotka začíná písmenem („8.8“ bez ní není „8“ + „.8“)
        if not m:
            raise ValueError(f"{klic}={hodnota}: čekám číslo s jednotkou ze stupnice, např. \"8.8 mmol/l\"")
        z.update(hodnota=cislo(m.group(1)), jednotka=m.group(2).strip())
    else:   # ("cislo", od, do)
        c = cislo(hodnota)
        if c is None:
            raise ValueError(f"{klic}={hodnota}: čekám číslo")
        _, od, do = druh
        if klic == "sg" and 1000 <= c <= 1040:   # hustota zapsaná jako na stupnici „1020“ = 1,020
            c = round(c / 1000, 3)
        meze = {"ph": (4, 10), "sg": (1.0, 1.04)}.get(klic)
        if meze and not meze[0] <= c <= meze[1]:
            raise ValueError(f"{klic}={hodnota}: hodnota mimo stupnici proužku ({meze[0]:g}–{meze[1]:g})")
        z.update(hodnota=c, jednotka="bez jednotky", ref_od=od, ref_do=do)
        if c < od:
            z["priznak"] = "L"
        elif c > do:
            z["priznak"] = "H"
    if poznamka:
        z["poznamka"] = (z["poznamka"] + "; " if z.get("poznamka") else "") + poznamka
    return z


def polozky():
    for k, (nazev, druh) in POLOZKY.items():
        if druh == "kval":
            h = "neg, stopy, 1+ … 4+"
        elif druh == "vc":
            h = "neg, stopy, 1+ … (bez příznaku – jen ruší jiná políčka)"
        elif druh == "nit":
            h = "neg, poz"
        elif druh == "ubg":
            h = "norm, 1+ … 4+"
        elif druh == "mal":
            h = "číslo v mg/l (10, 30, 80, 150)"
        elif druh == "jedn":
            h = "číslo s jednotkou ze stupnice"
        else:
            h = f"číslo (norma {druh[1]:g}–{druh[2]:g})"
        print(f"  {k:4} {nazev:14} {h}")


def foto(args):
    import prouzek_foto as pf
    if not args or args[0].startswith("--"):
        print(__doc__)
        return 2
    cesta, profil, poradi, kontrola, jako_json = args[0], "urs14", None, None, "--json" in args
    for i, a in enumerate(args[1:-1], 1):
        if a == "--profil":
            profil = args[i + 1].lower().replace("-", "")
        elif a == "--poradi":
            poradi = [ALIAS.get(k.strip().lower(), k.strip().lower()) for k in args[i + 1].split(",") if k.strip()]
        elif a == "--kontrola":
            kontrola = args[i + 1]
    if profil not in pf.PROFILY:
        sys.exit(f"Neznámý profil „{profil}“. Možnosti: {', '.join(pf.PROFILY)} (jiné pořadí: --poradi).")
    if poradi and any(k not in pf.STUPNE for k in poradi):
        sys.exit(f"Neznámé políčko v --poradi. Klíče: {', '.join(pf.STUPNE)}")
    if not os.path.isfile(cesta):
        sys.exit(f"Fotka „{cesta}“ neexistuje.")
    v = pf.odecti(cesta, profil, poradi)
    if kontrola and v.get("obraz") is not None:
        pf.kontrolni_obrazek(v, kontrola)
    if "chyba" in v:
        if jako_json:
            print(json.dumps({"chyba": v["chyba"]}, ensure_ascii=False))
        else:
            print("Nepřečteno: " + v["chyba"] + (f"\nKontrolní obrázek: {kontrola}" if kontrola else ""))
        return 1
    vysl = v["vysledky"]
    if jako_json:
        print(json.dumps({"datum": v["datum"], "profil": profil, "varovani": v["varovani"],
                          "vysledky": [{k: x.get(k) for k in ("klic", "hodnota", "jiste", "druha", "de", "de2")} for x in vysl]},
                         ensure_ascii=False, indent=1))
        return 0
    print(f"Odečet z fotky (profil {v['profil']}, {len(vysl)} políček; ΔE = barevná vzdálenost od stupně, do 10 je blízko):")
    for x in vysl:
        h = x["hodnota"] or "?"
        if x["jiste"]:
            stav = "jisté"
        elif x.get("druha"):
            stav = f"NEJISTÉ – nebo {x['druha']}?"
        else:
            stav = "NEJISTÉ" + (f" ({x['duvod']})" if x.get("duvod") else "")
        de = f"ΔE {x['de']:4.1f}" if x.get("de") is not None else "      "
        print(f"  {x['klic']:4} {POLOZKY[x['klic']][0]:13} {h:12} {de}  {stav}")
    for t in v["varovani"]:
        print("Pozor: " + t)
    nejiste = [x for x in vysl if not x["jiste"]]
    hodn = " ".join(f'{x["klic"]}=' + (f'"{x["hodnota"]}"' if " " in (x["hodnota"] or "") else (x["hodnota"] or "?")) for x in vysl)
    print(f"\nNávrh zápisu (až po potvrzení uživatelem{', nejdřív doplnit nejistá políčka' if nejiste else ''}):")
    print(f"  prouzek.py zapsat {v['datum'] or '<RRRR-MM-DD>'} {hodn} --poznamka \"odečteno z fotky\"")
    if v["datum"]:
        print("  (datum je z fotky – ověřte, že je to den odběru)")
    if kontrola:
        print(f"Kontrolní obrázek: {kontrola} (zelená = jisté, oranžová = nejisté nebo dopočítané)")
    return 0


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 0 if len(argv) > 1 else 2
    if argv[1] == "polozky":
        polozky()
        return 0
    if argv[1] == "foto":
        return foto(argv[2:])
    if argv[1] != "zapsat" or len(argv) < 4:
        print(__doc__)
        return 2
    datum = argv[2]
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", datum):
        sys.exit(f"Datum čekám jako RRRR-MM-DD, ne „{datum}“.")
    znacka = cas = poznamka = ""
    bez_webu, hodnoty, i = False, {}, 3
    while i < len(argv):
        a = argv[i]
        if a in ("--znacka", "--cas", "--poznamka") and i + 1 < len(argv):
            if a == "--znacka":
                znacka = argv[i + 1].strip()
            elif a == "--cas":
                cas = argv[i + 1].strip()
                if not re.fullmatch(r"\d{1,2}:\d{2}", cas):
                    sys.exit(f"Čas čekám jako HH:MM, ne „{cas}“.")
            else:
                poznamka = argv[i + 1].strip()
            i += 2
            continue
        if a == "--bez-webu":
            bez_webu = True
        elif "=" in a:
            k, v = a.split("=", 1)
            k = bez_diakritiky(k).strip().lower()
            k = ALIAS.get(k, k)
            if k not in POLOZKY:
                sys.exit(f"Neznámé políčko „{a.split('=')[0]}“. Seznam: prouzek.py polozky")
            hodnoty[k] = v
        else:
            sys.exit(f"Nerozumím „{a}“ – čekám klic=hodnota.")
        i += 1
    if not hodnoty:
        sys.exit("Chybí hodnoty políček (klic=hodnota).")
    try:
        jaz = jazyk()
        zaznamy = [zaznam(k, v, datum, znacka, cas, poznamka, jaz) for k, v in hodnoty.items()]
    except ValueError as ch:
        sys.exit(f"Nezapsáno nic: {ch}")
    nastroj = os.path.join(os.path.dirname(os.path.abspath(__file__)), "zapis.py")
    r = subprocess.run([sys.executable, "-I", "-X", "utf8", nastroj, "laborator", "-", *(["--bez-webu"] if bez_webu else [])],
                       input=json.dumps(zaznamy, ensure_ascii=False), text=True, encoding="utf-8")
    if r.returncode:
        return r.returncode
    mimo = [z for z in zaznamy if z["priznak"]]
    print(f"Proužek z {datum}: zapsáno {len(zaznamy)} políček, mimo normu {len(mimo)}"
          + (": " + ", ".join(f"{POLOZKY[z['id'].rsplit('_', 1)[1]][0]} {z['hodnota']:g}" if isinstance(z['hodnota'], float)
                              else f"{POLOZKY[z['id'].rsplit('_', 1)[1]][0]} {z['hodnota']}" for z in mimo) if mimo else "."))
    if any(z["id"].endswith("_vc") and z["hodnota"] != SLOVA[jaz]["neg"] for z in zaznamy):
        print("Pozor: vitamin C v moči může skrýt glukózu, krev a leukocyty – negativní výsledek těchto políček neplatí jistě.")
    print("Výsledek proužku je orientační – pozitivní nález ověřit v laboratoři (reference/prouzky.md).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
