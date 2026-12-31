#!/usr/bin/env python3
"""Kontrola zdravotních dat: schéma, vazby mezi soubory, původ údajů, zdroje a termíny.

Použití (z kořene projektu): kontrola.py [--tiche]
  CHYBY       – data jsou rozbitá nebo porušují bezpečnostní pravidla → oprav před uložením (návratový kód 1)
  UPOZORNĚNÍ  – co stojí za pozornost (prošlý termín, neověřený zdroj, chybějící originál…)
  --tiche     – vypíše jen chyby a souhrn
  --stare     – jen seznam údajů starších než rok (co by stálo za aktualizaci)
"""
import datetime as dt, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -I složku skriptu do cesty nepřidá
from spolecne import ROOT, DATA, nacti, dnes, CISLA_ZEME, ESC_REGION, lab_neverohodna, cislo_v_textu

DNES = dnes()   # EVIDO_DNES pevné datum pro testy
DATUM = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$")
PUVOD = {"zprava", "doklad", "pamet", "odhad"}
ODDELENI = {"prakticky", "zubni", "interna", "kardiologie", "urologie", "gynekologie", "dermatologie", "ortopedie",
            "neurologie", "ocni", "orl", "gastroenterologie", "endokrinologie", "diabetologie", "psychiatrie",
            "psychologie", "radiologie", "laborator", "chirurgie", "onkologie", "alergologie", "plicni", "nefrologie",
            "revmatologie", "rehabilitace", "vyziva", "pohotovost", "angiologie", "algeziologie", "jine"}
ID_BEZPECNE = re.compile(r"^[\w-]+$")   # povinné: id jde do adres a atributů webu
ID_TVAR = re.compile(r"^[a-z0-9_-]+$")    # doporučené: malá písmena bez diakritiky
SLOTY = {"nalacno", "snidane", "obed", "vecere", "pred_spanim", "dle_potreby"}
# instituce citované v textech hodnocení → stopy, podle kterých se pozná její zdroj (id, název, autoři, URL – malými)
CITACE_INSTITUCI = [
    (r"\bSZÚ\b|Státní zdravotní ústav", ("szu", "státní zdravotní ústav")),
    (r"\bNHS\b", ("nhs",)),
    (r"\bNICE\b", ("nice",)),
    (r"\bEFSA\b", ("efsa",)),
    (r"\bWHO\b|Světov\w* zdravotnick\w* organizac", ("who", "world health")),
    (r"\bESC\b|Evropsk\w* kardiologick", ("esc", "european society of cardiology", "eur heart j")),
    (r"\bCochrane\b", ("cochrane",)),
    (r"\bNIH ODS\b|\bODS\b", ("ods", "dietary supplements")),
    (r"\bEndocrine Society\b", ("endocrine",)),
    (r"\bSÚKL\b", ("sukl", "súkl")),
    (r"\bEMA\b", ("ema", "european medicines")),
    (r"\bUSPSTF\b", ("uspstf", "preventive services task force")),
    (r"\bMedlinePlus\b", ("medlineplus",)),
]
ZAKAZANE_DOMENY = ["examine.com", "healthline", "mercola", "hubermanlab", "foundmyfitness", "drjockers", "goop.com",
                   "amazon.", "iherb", "myprotein", "gymbeam", "nutrend", "aktin.cz", "youtube.com", "youtu.be",
                   "instagram.com", "tiktok.com", "facebook.com", "medium.com", "substack.com"]

# soubor: (povinná pole, výčty {pole: množina}, pole s datem, vyžaduje „puvod“)
SCHEMA = {
    "alergie": (["latka", "typ_reakce"], {"typ_reakce": {"anafylaxe", "alergie", "nesnasenlivost", "nezadouci_ucinek"},
                "zavaznost": {"lehka", "stredni", "tezka"}}, ["datum", "zjisteno"], True),
    "diagnozy": (["nazev", "stav"], {"stav": {"aktivni", "prodelana", "podezreni"}, "oblast": {"pohyb", "nervy", "mocove", "srdce", "plice", "traveni", "hormony", "oci", "usi", "kuze", "psychika", "krev", "nadory", "infekce", "urazy", "ostatni"}}, ["od", "do", "zjisteno"], True),
    "zakroky": (["typ", "nazev"], {"typ": {"operace", "uraz", "hospitalizace", "implantat"}}, ["datum", "zjisteno"], True),
    "rodina": (["pribuzny", "nemoc"], {}, ["zjisteno"], True),
    "leky": (["typ", "nazev", "stav"], {"typ": {"lek_rx", "lek_otc", "doplnek"}, "stav": {"uziva", "obcas", "vysazeno"}},
             ["od", "do", "zjisteno"], True),
    "ockovani": (["vakcina", "datum"], {}, ["datum", "dalsi_davka", "zjisteno"], True),
    "lekari": (["jmeno", "obor"], {"obor": ODDELENI}, ["naposledy"], False),
    "zpravy": (["datum", "oddeleni", "stav"], {"oddeleni": ODDELENI, "stav": {"nova", "zpracovano"}}, ["datum"], False),
    "laborator": (["datum", "parametr", "hodnota"], {"priznak": {"H", "L", ""}}, ["datum"], True),
    "mereni": (["datum", "typ", "hodnota"], {}, ["datum"], True),
    "plan": (["typ", "nazev", "od", "stav"], {"typ": {"prevence", "kontrola", "ockovani", "vysetreni", "otazka", "revize", "ukol"},
             "od": {"lekar", "skill", "pravidlo", "uzivatel"}, "stav": {"planovano", "hotovo", "zruseno"},
             "oddeleni": ODDELENI}, ["termin"], False),
    "doporuceni": (["datum", "tema", "text", "druh", "stav"], {"druh": {"postup", "lekar", "uvaha"},
                   "stav": {"aktivni", "splneno", "neplati"}}, ["datum"], False),
    "zdroje": (["typ", "nazev", "rok"], {"typ": {"guideline_cz", "guideline_narodni", "guideline_int", "cochrane", "metaanalyza", "rct",
               "observacni", "spc", "ods", "efsa", "jine"}, "grade": {"vysoka", "stredni", "nizka", "velmi_nizka"}},
               ["overeno_dne"], False),
    "pravidla_prevence": (["nazev", "pohlavi", "zdroj", "overeno_dne"], {"pohlavi": {"muz", "zena", "vse"}}, ["overeno_dne"], False),
    "hodnoceni": (["datum", "nastroj", "vysledek"], {}, ["datum"], False),
    "dotazniky": (["datum", "nastroj"], {}, ["datum"], False),
    "novinky": (["datum", "typ", "nazev"], {"typ": {"studie", "postup", "bezpecnost", "tvrzeni"},
                "verdikt": {"podlozeno", "castecne", "nepodlozeno", "vyvraceno", "nejasne"}}, ["datum"], False),
    "jidelnicek": (["druh", "nazev"], {"druh": {"cil", "zasada", "den"}, "vyrok": {"postup", "lekar", "uvaha"}}, ["datum"], False),
    "pripady": (["nazev", "od", "stav"], {"stav": {"otevreny", "u_lekare", "uzavreny"}, "nalehavost": {"zachranka", "dnes", "brzy", "doma"}},
                ["od", "do", "prehodnotit_do"], True),
    "autori": (["nazev", "typ", "kdo_je"], {"typ": {"osoba", "organizace"}}, ["overeno_dne"], False),
    "rizika": (["oblast", "uroven", "shrnuti"], {"uroven": {"nizke", "bezne", "mirne", "zvysene", "neznamo", "netyka_se"}}, ["datum"], False),
}

VOLITELNE = {"autori"}   # přidané později – u starších uživatelů soubor chybí, zapis.py ho založí
chyby, upoz = [], []


FORMAT_DAT = 1   # verze formátu personal-data/data/ – zvýšit jen s migrací (MAJOR verze skillu)


def datum(s):
    """Text RRRR[-MM[-DD]] → date (neúplné doplní na začátek období)."""
    casti = [int(x) for x in s.split("-")] + [1, 1]
    return dt.date(casti[0], casti[1], casti[2])


def platne_datum(s):
    """Text RRRR[-MM[-DD]] → date, nebo None (jiný tvar nebo den, který neexistuje – 2026-02-30, 2027-13-45)."""
    if not (isinstance(s, str) and DATUM.match(s)):
        return None
    try:
        return datum(s)
    except ValueError:
        return None


def cislo_nebo_none(v):
    """Číslo z hodnoty (i text „72.5“), jinak None (text, true/false, prázdné)."""
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return float(v)
    return float(v.strip()) if isinstance(v, str) and re.fullmatch(r"\s*-?\d+(\.\d+)?\s*", v) else None


# datum události v budoucnu = nejspíš překlep v roce (přepis z fotky); plánované termíny sem nepatří
BUDOUCI = {"laborator": ("datum",), "mereni": ("datum",), "zpravy": ("datum",), "ockovani": ("datum",), "zakroky": ("datum",),
           "diagnozy": ("od",)}
TLAK = re.compile(r"\s*\d{2,3}\s*/\s*\d{2,3}")   # stejný tvar čte web (web.tlak_kat)


def kontrola_cile_vahy(pid, n, data, upoz):
    """Volitelná čísla cíle v jidelnicek → cil → nastaveni (graf váhy proti cíli): vaha_start, vaha_cil, od, kg_tyden.
    Tempo nejvýš 1 kg týdně (SKILL.md → Cíle). Vrací chyby; upozornění přidá do upoz."""
    chyby, kde = [], f"jidelnicek[{pid}].nastaveni"
    cislo = lambda k: isinstance(n.get(k), (int, float)) and not isinstance(n.get(k), bool)
    if not any(k in n for k in ("vaha_start", "vaha_cil", "od", "kg_tyden")):
        return chyby
    for k in ("vaha_start", "vaha_cil"):
        if k in n and not (cislo(k) and 30 <= n[k] <= 300):
            chyby.append(f"{kde}: {k} čeká váhu v kg (30–300)")
    if not (cislo("vaha_cil") and isinstance(n.get("od"), str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", n["od"])):
        chyby.append(f"{kde}: cíl váhy potřebuje aspoň vaha_cil (kg) a od (RRRR-MM-DD, začátek cíle)")
    else:
        try:
            if datum(n["od"]) > DNES:
                chyby.append(f"{kde}: od {n['od']} je v budoucnu")
        except ValueError:
            chyby.append(f"{kde}: od {n['od']} není platné datum")
    if "kg_tyden" in n and not (cislo("kg_tyden") and 0.1 <= n["kg_tyden"] <= 1):
        chyby.append(f"{kde}: kg_tyden čeká tempo 0,1–1 kg týdně (víc než 1 kg týdně se nedoporučuje – SKILL.md → Cíle)")
    if n.get("cil") in ("zhubnout", "pribrat"):
        if not cislo("vaha_start"):
            chyby.append(f"{kde}: při cíli {n['cil']} chybí vaha_start (váha na začátku, kg)")
        elif cislo("vaha_cil"):
            if n["cil"] == "zhubnout" and not n["vaha_cil"] < n["vaha_start"]:
                chyby.append(f"{kde}: při hubnutí musí být vaha_cil menší než vaha_start")
            if n["cil"] == "pribrat" and not n["vaha_cil"] > n["vaha_start"]:
                chyby.append(f"{kde}: při přibírání musí být vaha_cil větší než vaha_start")
    vyska = ((data.get("profil") or {}).get("vyska_cm") or {}).get("hodnota")
    if cislo("vaha_cil") and isinstance(vyska, (int, float)) and vyska > 0 and n["vaha_cil"] / (vyska / 100) ** 2 < 18.5:
        upoz.append(f"{kde}: vaha_cil {n['vaha_cil']} kg je při výšce {vyska} cm BMI pod 18,5 – cíl s lékařem (SKILL.md → Cíle)")
    return chyby


# údaje, které se nemění (stáří u nich nevadí)
STALE_PROFIL = {"rok_narozeni", "pohlavi", "krevni_skupina", "jazyk", "zeme", "nazev_aplikace", "kontakt_nouze", "kontakt_v_nouzi"}


def stare_udaje(data):
    """Co by stálo za aktualizaci: údaje profilu, poslední měření každého typu a poslední výsledek každého
    laboratorního parametru starší než rok. Web stáří údajů neukazuje – Claude ho řekne, když se uživatel zeptá."""
    def mesicu(s):
        try:
            d = datum(str(s)[:10])
        except (TypeError, ValueError):
            return None
        return (DNES.year - d.year) * 12 + DNES.month - d.month - (DNES.day < d.day)
    radky = []
    for k, v in (data.get("profil") or {}).items():
        if isinstance(v, dict) and k not in STALE_PROFIL:
            m = mesicu(v.get("zjisteno"))
            if m is not None and m >= 12:
                radky.append((m, f"profil {k} = {v.get('hodnota')} (zjištěno {v.get('zjisteno')})"))
    posledni = {}   # měření: poslední záznam každého typu
    for p in data.get("mereni") or []:
        if isinstance(p, dict) and p.get("typ") and p.get("datum") and str(p["datum"]) > str(posledni.get(p["typ"], {}).get("datum", "")):
            posledni[p["typ"]] = p
    for k, p in posledni.items():
        m = mesicu(p["datum"])
        if m is not None and m >= 12:
            radky.append((m, f"měření {k}: poslední {p.get('hodnota')} ({p['datum']})"))
    # laboratoř: jednotlivé parametry bývají jednorázové – stačí, kdy byl poslední odběr vůbec
    lab = max((str(p["datum"]) for p in data.get("laborator") or [] if isinstance(p, dict) and p.get("datum")), default=None)
    m = mesicu(lab) if lab else None
    if m is not None and m >= 12:
        radky.append((m, f"laboratoř: poslední výsledky ({lab})"))
    print("Údaje starší než rok (nejstarší první):" if radky else "Žádné údaje starší než rok.")
    for m, t in sorted(radky, reverse=True):
        print(f"  - {t} – před {m // 12} r. {m % 12} m.")
    return 0


def main(argv):
    tiche = "--tiche" in argv
    data = {}
    for soubor in list(SCHEMA) + ["profil"]:
        p = os.path.join(DATA, soubor + ".json")
        if not os.path.isfile(p):
            if soubor in VOLITELNE:
                data[soubor] = []
                continue
            chyby.append(f"chybí soubor data/{soubor}.json")
            continue
        try:
            data[soubor] = nacti(soubor)
        except ValueError as e:
            chyby.append(f"{soubor}.json není platný JSON: {e}")

    # verze formátu dat (data/format.json): starší data bez souboru = formát 1
    fp = os.path.join(DATA, "format.json")
    try:
        fmt = nacti("format").get("format", 1) if os.path.isfile(fp) else 1
    except (ValueError, AttributeError):
        fmt = None
        chyby.append("format.json není platný JSON")
    if fmt is not None and fmt > FORMAT_DAT:
        chyby.append(f"data mají formát {fmt}, tato verze Evida zná nejvýš {FORMAT_DAT} – aktualizujte skill (README → Aktualizace)")
    elif fmt is not None and fmt < FORMAT_DAT:
        chyby.append(f"data mají starší formát {fmt} (skill {FORMAT_DAT}) – nejdřív migrace podle CHANGELOG.md")

    if "--stare" in argv:
        return stare_udaje(data)

    # profil
    prof = data.get("profil", {})
    if not isinstance(prof, dict):
        chyby.append("profil.json musí být objekt")
        prof = {}
    for k, v in prof.items():
        if not isinstance(v, dict) or "hodnota" not in v:
            chyby.append(f"profil.{k}: čekám {{hodnota, puvod, zjisteno}}")
        elif v.get("puvod") not in PUVOD:
            upoz.append(f"profil.{k}: chybí nebo neznámý „puvod“")
    # pohlaví a čísla, ze kterých web počítá (SCORE2, FINDRISC, BMI, věk) – „žena“ nebo „181 cm“ by výpočty tiše vypnuly
    hod = lambda k: prof[k].get("hodnota") if isinstance(prof.get(k), dict) else None
    if hod("pohlavi") not in (None, "") and hod("pohlavi") not in ("muz", "zena"):
        chyby.append(f"profil.pohlavi: „{hod('pohlavi')}“ není povolená hodnota (muz, zena)")
    for k, od, do, jedn in (("rok_narozeni", 1900, DNES.year, ""), ("vyska_cm", 50, 250, " cm")):
        v = hod(k)
        if v in (None, ""):
            continue
        c = cislo_nebo_none(v)
        if c is None or c < 0:
            chyby.append(f"profil.{k}: „{v}“ – čekám číslo (bez jednotky)")
        elif not od <= c <= do:
            upoz.append(f"profil.{k}: {v}{jedn} je mimo rozumný rozsah {od}–{do}{jedn} – překlep?")

    ids, id_tvar = {}, {}
    for soubor, (povinna, vycty, data_pole, chce_puvod) in SCHEMA.items():
        polozky = data.get(soubor)
        if polozky is None:
            continue
        if not isinstance(polozky, list):
            chyby.append(f"{soubor}.json musí být seznam položek")
            continue
        ids[soubor] = set()
        for i, p in enumerate(polozky):
            pid = p.get("id") if isinstance(p, dict) else None
            kde = f"{soubor}[{pid or i}]"
            if not pid:
                chyby.append(f"{kde}: chybí id")
                continue
            if not isinstance(pid, str) or not ID_BEZPECNE.match(pid):   # id jde do adres a atributů webu – uvozovky, < > a mezery ne
                chyby.append(f"{kde}: id smí mít jen písmena, číslice, _ a - (bez mezer a uvozovek)")
                continue
            if not ID_TVAR.match(pid):
                id_tvar.setdefault(soubor, []).append(pid)
            if pid in ids[soubor]:
                chyby.append(f"{kde}: duplicitní id")
            ids[soubor].add(pid)
            for pole in povinna:
                if p.get(pole) in (None, "", []):
                    chyby.append(f"{kde}: chybí „{pole}“")
            for pole, mnozina in vycty.items():
                if pole in p and p[pole] not in (None, "") and p[pole] not in mnozina:
                    chyby.append(f"{kde}: {pole}=„{p[pole]}“ není povolená hodnota ({', '.join(sorted(mnozina))})")
            for pole in data_pole:
                v = p.get(pole)
                if v and not (isinstance(v, str) and DATUM.match(v)):
                    chyby.append(f"{kde}: {pole}=„{v}“ není datum RRRR-MM-DD")
                elif v and platne_datum(v) is None:
                    chyby.append(f"{kde}: {pole}=„{v}“ není platné datum (takový den neexistuje)")
                elif v and pole in BUDOUCI.get(soubor, ()) and platne_datum(v) > DNES:
                    upoz.append(f"{kde}: {pole} {v} je v budoucnu – překlep v roce? Ověř podle zprávy")
            if chce_puvod:
                if p.get("puvod") not in PUVOD:
                    upoz.append(f"{kde}: chybí nebo neznámý „puvod“ (zprava/doklad/pamet/odhad)")
                elif p["puvod"] == "zprava" and not p.get("zdroj_id") and not p.get("zprava"):
                    upoz.append(f"{kde}: puvod=zprava, ale chybí zdroj_id")

    for soubor, sp in id_tvar.items():
        upoz.append(f"{soubor}: {len(sp)} id s velkými písmeny nebo diakritikou (např. „{sp[0]}“) – nové piš jako a-z, 0-9, _ a -")

    def ref(soubor, pole, cil, seznam=False):
        for p in data.get(soubor) or []:
            hodnoty = p.get(pole) or []
            for h in (hodnoty if seznam else [hodnoty] if hodnoty else []):
                if h not in ids.get(cil, set()):
                    chyby.append(f"{soubor}[{p.get('id')}].{pole}: „{h}“ není v {cil}.json")

    ref("laborator", "zprava", "zpravy")
    ref("zpravy", "laborator", "laborator", seznam=True)
    ref("plan", "zprava", "zpravy")
    ref("plan", "pravidlo", "pravidla_prevence")
    ref("doporuceni", "zdroje", "zdroje", seznam=True)
    ref("pravidla_prevence", "zdroj", "zdroje")
    ref("pravidla_prevence", "zdroje", "zdroje", seznam=True)
    ref("pravidla_prevence", "odkaz", "zdroje")
    ref("plan", "pripad", "pripady")
    ref("novinky", "zdroje", "zdroje", seznam=True)
    for p in data.get("novinky") or []:
        if p.get("typ") == "tvrzeni" and not (p.get("tvrzeni") and p.get("verdikt")):
            chyby.append(f"novinky[{p['id']}]: ověření tvrzení potřebuje „tvrzeni“ i „verdikt“")
        if p.get("typ") != "tvrzeni" and not p.get("zdroje"):
            chyby.append(f"novinky[{p['id']}]: novinka bez zdroje (zdroje[])")
        if p.get("typ") == "tvrzeni" and not p.get("autor"):
            upoz.append(f"novinky[{p['id']}]: chybí „autor“ – kdo to tvrdí (autori.json, postup novinky.md → Kdo to tvrdí)")
    ref("novinky", "autor", "autori")
    for a in data.get("autori") or []:
        od = a.get("overeno_dne")
        if not od:
            upoz.append(f"autori[{a.get('id')}]: chybí „overeno_dne“")
        elif platne_datum(str(od)) and (DNES - platne_datum(str(od))).days > 365:
            upoz.append(f"autori[{a.get('id')}]: údaje starší než rok – ověř znovu (publikace, co prodává)")
    ref("pripady", "zpravy", "zpravy", seznam=True)
    ref("leky", "co_to_je_zdroje", "zdroje", seznam=True)
    ref("jidelnicek", "zdroje", "zdroje", seznam=True)
    # vzorový týden jídel Evido zatím nesestavuje (po 0.1.0) a web ho neukazuje – staré dny jedním upozorněním ke smazání
    _dny = [p.get("id") for p in data.get("jidelnicek") or [] if p.get("druh") == "den"]
    if _dny:
        upoz.append(f"jidelnicek: {len(_dny)} dní starého vzorového týdne ({', '.join(map(str, _dny))}) – Evido týden jídel už "
                    "nesestavuje; řekni to uživateli a se souhlasem smaž (zapis.py jidelnicek --smazat <id>)")
    for p in data.get("jidelnicek") or []:
        if p.get("druh") == "zasada" and p.get("vyrok") == "postup" and not p.get("zdroje"):
            chyby.append(f"jidelnicek[{p['id']}]: zásada „podle postupů“ bez zdroje (zdroje[])")
        g = p.get("graf")   # volitelný graf u zásady (web.py graf_jidelnicek; reference/data.md)
        if g is not None:
            cis = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and x >= 0
            ok = isinstance(g, dict) and (
                (g.get("typ") == "podily" and isinstance(g.get("dily"), list) and 0 < len(g["dily"]) <= 3
                 and all(isinstance(d, dict) and d.get("n") and cis(d.get("p")) for d in g["dily"]))
                or (g.get("typ") == "denne" and cis(g.get("cil")) and g.get("jednotka")
                    and (cis(g.get("dnes")) or (isinstance(g.get("dnes"), list) and len(g["dnes"]) == 2 and all(cis(x) for x in g["dnes"])))
                    and all(isinstance(d, dict) and d.get("n") and cis(d.get("h")) for d in g.get("porce") or []))
                or (g.get("typ") == "energie" and cis(g.get("vydej")) and cis(g.get("prijem"))))
            if not ok:
                chyby.append(f"jidelnicek[{p['id']}]: graf čeká {{typ: podily, dily[{{n, p}}] (nejvýš 3)}} / {{typ: denne, jednotka, cil, dnes (číslo nebo [od, do]), "
                             "dnes_popis?, porce[{n, h}]?}} / {{typ: energie, vydej, prijem}}")
        n = p.get("nastaveni")
        if n is not None and not (isinstance(n, dict) and n.get("cil") in ("udrzet", "zhubnout", "pribrat")
                                  and n.get("aktivita") in ("sedava", "aktivni", "velmi_aktivni")):
            chyby.append(f"jidelnicek[{p['id']}]: nastaveni čeká {{cil: udrzet/zhubnout/pribrat, aktivita: sedava/aktivni/velmi_aktivni, posilovani, kcal}}")
        elif isinstance(n, dict):
            chyby.extend(kontrola_cile_vahy(p["id"], n, data, upoz))

    # citace instituce v textu („SZÚ (2025) radí…“) musí mít odpovídající zdroj v zdroje[] téže položky – jinak je to
    # tvrzení bez dohledatelného zdroje (zdroj může být v knihovně, ale u jiné položky)
    zdroje_txt = {z.get("id"): " ".join(str(z.get(k) or "") for k in ("id", "nazev", "autori", "url", "doi")).lower()
                  for z in data.get("zdroje") or [] if isinstance(z, dict)}
    def citace(kde, texty, zdroje):
        txt = " ".join(str(t) for t in texty if t)
        spojene = " ".join(zdroje_txt.get(z, "") for z in zdroje or [])
        for vzor, stopy in CITACE_INSTITUCI:
            m = re.search(vzor, txt)
            if m and not any(s in spojene for s in stopy):
                upoz.append(f"{kde}: text cituje „{m.group(0)}“, ale žádný z jeho zdrojů (zdroje[]) mu neodpovídá – doplň odkaz, nebo větu oprav")

    for p in data.get("leky") or []:
        h = p.get("hodnoceni") or {}
        if h:
            citace(f"leky[{p.get('id')}].hodnoceni", [h.get("text")] + list(h.get("plusy") or []) + list(h.get("minusy") or []), h.get("zdroje"))
        r = p.get("rozvrh") or {}
        if r.get("proc"):
            citace(f"leky[{p.get('id')}].rozvrh", [r.get("proc")], r.get("zdroje"))
    for soubor, pole in (("doporuceni", ("text", "nazev", "proc")), ("rizika", ("shrnuti", "co_delat")), ("jidelnicek", ("text", "proc"))):
        for p in data.get(soubor) or []:
            citace(f"{soubor}[{p.get('id')}]", [p.get(k) for k in pole] + (list(p.get("faktory") or []) if soubor == "rizika" else []), p.get("zdroje"))

    # rizika už hodnocená, ale bez oblasti kostí, kloubů a svalů (reference/kosti.md) – doplnit při příštím vyhodnocení
    riz = [r for r in data.get("rizika") or [] if isinstance(r, dict)]
    if riz and not any(re.search(r"kost|kloub|sval|bone|muscle", str(r.get("oblast") or "").lower()) for r in riz):
        upoz.append("rizika: chybí oblast „Kosti, klouby a svaly“ – doplň podle reference/kosti.md (podle věku: stavět zásobu / udržet a nepadat)")

    # jazyk, země a tísňová čísla (mimo ČR je musí Claude dohledat z oficiálního zdroje)
    prof = data.get("profil") or {}
    if isinstance(prof, dict) and len(prof) > 2:
        for pole in ("jazyk", "zeme"):
            if not (prof.get(pole) or {}).get("hodnota"):
                upoz.append(f"profil: chybí „{pole}“ – zeptej se (rozhovor.md → Jazyk a země)")
        zeme = str((prof.get("zeme") or {}).get("hodnota") or "CZ").upper()
        tc = (prof.get("tisnova_cisla") or {}).get("hodnota") or {}
        # země z tabulek ve spolecne.py (CISLA_ZEME, ESC_REGION) má čísla i skupinu SCORE2 – upozornit jen u ostatních
        if zeme not in CISLA_ZEME and not (tc.get("zachranka") and tc.get("krize")):
            upoz.append(f"profil: země {zeme} – chybí ověřená tísňová čísla (tisnova_cisla: zachranka, krize); do té doby 112")
        if zeme != "CZ":
            reg = str((prof.get("rizikovy_region") or {}).get("hodnota") or ESC_REGION.get(zeme, ""))
            if reg not in ("nizke", "stredni", "vysoke", "velmi_vysoke"):
                upoz.append(f"profil: země {zeme} – chybí rizikovy_region pro SCORE2 (ESC 2021: nizke/stredni/vysoke/velmi_vysoke)")
            pz = [str(p.get("zeme") or "CZ").upper() for p in data.get("pravidla_prevence") or []]
            if pz and pz.count(zeme) < len(pz):
                upoz.append(f"pravidla_prevence: {len(pz) - pz.count(zeme)} pravidel není pro zemi {zeme} – web je neukazuje; "
                            "dohledej místní (rozhovor.md → Jazyk a země)")

    # případy: varovné příznaky a zdroje u „co zkusit“
    for p in data.get("pripady") or []:
        for v in p.get("varovne") or []:
            if v.get("vysledek") not in ("ano", "ne", "nevi"):
                chyby.append(f"pripady[{p['id']}].varovne: vysledek musí být ano/ne/nevi")
            elif v["vysledek"] == "ano" and p.get("stav") == "otevreny":
                upoz.append(f"pripady[{p['id']}]: varovný příznak „{v.get('text')}“ – doporučen lékař? (stav u_lekare)")
        for c in p.get("co_zkusit") or []:
            if c.get("druh") == "postup" and not c.get("zdroje"):
                chyby.append(f"pripady[{p['id']}].co_zkusit: „postup“ bez zdroje – doplň zdroj, nebo druh „uvaha“")
            for z in c.get("zdroje") or []:
                if z not in ids.get("zdroje", set()):
                    chyby.append(f"pripady[{p['id']}].co_zkusit: zdroj „{z}“ není v zdroje.json")
        ph = p.get("prehodnotit_do")
        if p.get("stav") != "uzavreny" and ph and platne_datum(str(ph)) and platne_datum(str(ph)) < DNES:
            upoz.append(f"pripady[{p['id']}]: termín přehodnocení ({ph}) prošel – jednou se zeptej, jak se potíž vyvíjí")
        # přehodnocení víc než rok dopředu: u potíže skoro jistě překlep (2030 místo 2026) – lhůta by nikdy nevypršela
        if p.get("stav") != "uzavreny" and ph and platne_datum(str(ph)) and (platne_datum(str(ph)) - DNES).days > 380:
            upoz.append(f"pripady[{p['id']}]: termín přehodnocení ({ph}) je víc než rok dopředu – překlep? U potíže bývá v řádu dnů až týdnů")
        if p.get("stav") == "uzavreny" and not p.get("zaver"):
            upoz.append(f"pripady[{p['id']}]: uzavřený případ bez „zaver“")
    lekari = ids.get("lekari", set())
    for p in data.get("zpravy") or []:
        if p.get("lekar") and p["lekar"] not in lekari:
            upoz.append(f"zpravy[{p['id']}]: lékař „{p['lekar']}“ není v lekari.json")
        for pole in ("soubor", "prepis"):
            if p.get(pole) and not os.path.isfile(os.path.join(ROOT, p[pole])):
                (upoz if pole == "soubor" else chyby).append(
                    f"zpravy[{p['id']}]: {pole} „{p[pole]}“ na disku není"
                    + (" (originál je mimo git – na tomto počítači chybí?)" if pole == "soubor" else ""))
        if p.get("stav") == "nova":
            upoz.append(f"zpravy[{p['id']}]: ještě nezpracovaná")

    # laboratoř: číselná hodnota potřebuje jednotku (bezrozměrné: „bez jednotky“, ve zprávě chybí: „neuvedeno“)
    for p in data.get("laborator") or []:
        if isinstance(p.get("hodnota"), (int, float)) and not p.get("jednotka"):
            chyby.append(f"laborator[{p.get('id')}]: číselná hodnota bez „jednotka“ (bez jednotky / neuvedeno)")

    # léky a doplňky
    zeme_cz = str(((data.get("profil") or {}).get("zeme") or {}).get("hodnota") or "CZ").upper() in ("CZ", "CZE")
    letaky = str(((data.get("profil") or {}).get("letaky") or {}).get("hodnota") or "")   # aktualni / vse / ne; prázdné = ještě se nezeptal
    for p in data.get("leky") or []:
        if p.get("stav") == "vysazeno" and not p.get("duvod_vysazeni"):
            upoz.append(f"leky[{p['id']}]: vysazeno bez důvodu (nežádoucí účinek? konec léčby?)")
        if p.get("typ") == "doplnek" and p.get("stav") != "vysazeno":
            if not p.get("slozky"):
                upoz.append(f"leky[{p['id']}]: doplněk bez složení podle etikety (slozky[])")
            if not p.get("duvod"):
                upoz.append(f"leky[{p['id']}]: doplněk bez důvodu (indikace)")
        if p.get("typ") == "lek_rx" and p.get("stav") != "vysazeno" and not p.get("predepsal"):
            upoz.append(f"leky[{p['id']}]: lék na předpis bez „predepsal“")
        for s in p.get("kdy") or []:
            if s not in SLOTY:
                chyby.append(f"leky[{p['id']}].kdy: „{s}“ není slot ({', '.join(sorted(SLOTY))})")
        if p.get("sukl") and not re.fullmatch(r"\d{7}", str(p["sukl"]).strip()):
            chyby.append(f"leky[{p['id']}].sukl: kód SÚKL má 7 číslic (tools/sukl.py hledat)")
        if p.get("letak_url") and not str(p["letak_url"]).startswith("https://"):
            chyby.append(f"leky[{p['id']}].letak_url: odkaz musí začínat https://")
        if p.get("co_to_je") and not p.get("co_to_je_zdroje"):
            upoz.append(f"leky[{p['id']}]: „co_to_je“ bez zdroje (co_to_je_zdroje[] – příbalová informace v zdroje.json)")
        if (p.get("typ") in ("lek_rx", "lek_otc") and zeme_cz and letaky in ("aktualni", "vse") and not (p.get("sukl") or p.get("letak_url") or p.get("letak_nenalezen"))
                and (p.get("stav") != "vysazeno" or letaky == "vse")):
            upoz.append(f"leky[{p['id']}]: chybí kód SÚKL – web nemá odkaz na příbalový leták (tools/sukl.py hledat \"<název>\"; "
                        "nenajde-li se přesně tento přípravek, zapiš letak_nenalezen: true)")
        for s in p.get("slozky") or []:
            if not all(k in s for k in ("latka", "mnozstvi", "jednotka")):
                chyby.append(f"leky[{p['id']}].slozky: každá složka potřebuje latka, mnozstvi, jednotka")
    # známé rizikové kombinace mezi užívanými přípravky (stejná tabulka jako na webu – web.RIZIKOVE_KOMBINACE)
    try:
        from web import rizikove_kombinace
        for t, z, a, b in rizikove_kombinace([p for p in data.get("leky") or [] if p.get("stav") in ("uziva", "obcas")]):
            upoz.append(f"leky: riziková kombinace {a} + {b} ({z}) – probrat s uživatelem, zapsat do interakce_aktualni")
    except ImportError:
        pass

    # odkazy z dat se na webu stanou klikatelnými – jen http(s) (javascript:, data: … by spustily kód)
    def _url_ok(u):
        return re.match(r"^https?://", re.sub(r"[\x00-\x20]", "", str(u)), re.I)
    for nazev, pole in (("zdroje", ("url",)), ("novinky", ("url", "odkaz_tvrzeni")), ("lekari", ("web", "url", "odkaz"))):
        for i, x in enumerate(data.get(nazev) or []):
            if not isinstance(x, dict):
                continue
            for k in pole:
                if x.get(k) and not _url_ok(x[k]):
                    chyby.append(f"{nazev}[{x.get('id', i)}].{k}: odkaz musí začínat http:// nebo https:// („{str(x[k])[:40]}“)")
    for i, a in enumerate((data.get("autori") or [])):
        for u in (a.get("info_zdroje") or []) if isinstance(a, dict) else []:
            if not _url_ok(u):
                chyby.append(f"autori[{a.get('id', i)}].info_zdroje: odkaz musí začínat http:// nebo https:// („{str(u)[:40]}“)")

    # zdroje
    for p in data.get("zdroje") or []:
        url = (p.get("url") or "").lower()
        for d in ZAKAZANE_DOMENY:
            if d in url:
                chyby.append(f"zdroje[{p['id']}]: zakázaný zdroj ({d}) – viz reference/zdroje.md")
        if not (p.get("pmid") or p.get("doi") or p.get("url")):
            chyby.append(f"zdroje[{p['id']}]: chybí pmid, doi i url")
        # formát identifikátorů – překlep nebo vymyšlené číslo se pozná dřív než v PubMedu
        if p.get("pmid") and not re.fullmatch(r"\d{1,8}", str(p["pmid"]).strip()):
            chyby.append(f"zdroje[{p['id']}]: PMID „{p['pmid']}“ nemá tvar čísla (1–8 číslic)")
        if p.get("doi") and not re.fullmatch(r"10\.\d{4,9}/\S+", str(p["doi"]).strip()):
            chyby.append(f"zdroje[{p['id']}]: DOI „{p['doi']}“ nemá tvar 10.xxxx/…")
        if not p.get("overeno_dne"):
            upoz.append(f"zdroje[{p['id']}]: citace neověřená (overeno_dne)")
        elif platne_datum(str(p["overeno_dne"])) and (DNES - platne_datum(str(p["overeno_dne"]))).days > 365:
            upoz.append(f"zdroje[{p['id']}]: ověřeno před víc než rokem – ověř znovu")
        # síla důkazu (GRADE) dává smysl jen u studií; postupy, SPC, EFSA/ODS a úřední údaje ji nemají
        if not p.get("grade") and p.get("typ") not in ("spc", "guideline_cz", "guideline_narodni", "guideline_int", "efsa", "ods", "jine"):
            upoz.append(f"zdroje[{p['id']}]: chybí síla důkazu (grade)")

    # doporučení: „podle postupů“ musí mít zdroj
    for p in data.get("doporuceni") or []:
        if p.get("druh") == "postup" and not p.get("zdroje"):
            chyby.append(f"doporuceni[{p['id']}]: druh „postup“ bez zdroje – buď doplň zdroj, nebo druh „uvaha“")

    for p in data.get("pravidla_prevence") or []:
        v = p.get("overeno_dne")
        if v and platne_datum(str(v)) and (DNES - platne_datum(str(v))).days > 365:
            upoz.append(f"pravidla_prevence[{p['id']}]: ověřeno před víc než 12 měsíci – pravidla se mění, ověř znovu")
        for iv in p.get("intervaly") or []:   # interval podle věku: [{od_veku, mesicu, rizikove_faktory?}] (reference/data.md)
            if not (isinstance(iv, dict) and isinstance(iv.get("od_veku"), int) and isinstance(iv.get("mesicu"), int) and iv["mesicu"] > 0):
                chyby.append(f"pravidla_prevence[{p.get('id')}].intervaly: položka {iv!r} – čekám {{od_veku: celé číslo, mesicu: celé číslo > 0}}")

    # jeden údaj = jedno místo a jednotné hodnoty (reference/data.md → „Jeden údaj = jeden soubor“)
    # typy, které web kreslí (vaha, tlak, tep, pas, vyska, kroky, beh_rychlost, vstavani_zidle…); jiné (např. z vyšetření)
    # jsou dovolené, jen je web nekreslí – hlídají se proto jen jiné názvy téhož
    MERENI_ALIAS = {"váha": "vaha", "hmotnost": "vaha", "krevni_tlak": "tlak", "tk": "tlak", "puls": "tep", "obvod_pasu": "pas",
                    "výška": "vyska", "vyska_cm": "vyska", "spanek": "spanek_hodin"}
    for x in data.get("mereni") or []:
        if isinstance(x, dict) and str(x.get("typ") or "").lower() in MERENI_ALIAS:
            chyby.append(f"mereni[{x.get('id')}]: typ „{x['typ']}“ – správně „{MERENI_ALIAS[str(x['typ']).lower()]}“ (jinak ho web nenajde)")
    for x in data.get("laborator") or []:
        h, lo, hi = (x.get("hodnota"), x.get("ref_od"), x.get("ref_do")) if isinstance(x, dict) else (None, None, None)
        if isinstance(h, (int, float)) and not isinstance(h, bool) and not x.get("priznak") and (
                (isinstance(hi, (int, float)) and h > hi) or (isinstance(lo, (int, float)) and h < lo)):
            upoz.append(f"laborator[{x.get('id')}]: hodnota {h} je mimo normu {lo}–{hi}, ale chybí priznak H/L "
                        "(web ho doplní sám; zapiš ho, ať data sedí se zprávou)")

    # věrohodnost čísel – data přepisuje AI z fotek a PDF, překlep web ukáže jako pravdu (formát dat se nemění)
    cis = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    for x in data.get("mereni") or []:
        if not isinstance(x, dict) or x.get("hodnota") in (None, ""):
            continue
        typ, h, kde = x.get("typ"), x.get("hodnota"), f"mereni[{x.get('id')}]"
        if typ == "tlak" and not TLAK.match(str(h)):
            chyby.append(f"{kde}: tlak „{h}“ – čekám tvar horní/dolní, např. „128/82“")
        elif typ in ("vaha", "vyska", "pas", "tep"):
            if not cis(h):
                if cislo_nebo_none(h) is not None and cislo_nebo_none(h) >= 0:
                    upoz.append(f"{kde}: {typ} „{h}“ je text – zapiš ho jako číslo (web text nečte)")
                else:
                    chyby.append(f"{kde}: {typ} „{h}“ – čekám číslo")
            elif h < 0:
                chyby.append(f"{kde}: {typ} {h} – záporná hodnota")
            elif typ == "vyska" and not 50 <= h <= 250:
                upoz.append(f"{kde}: výška {h} cm je mimo rozumný rozsah 50–250 cm – překlep?")
    prepisy_text = {}   # id zprávy → text přepisu (číslo v laboratoř.json by v něm mělo být)
    for z in data.get("zpravy") or []:
        if isinstance(z, dict) and z.get("prepis"):
            try:
                prepisy_text[z.get("id")] = open(os.path.join(ROOT, z["prepis"]), encoding="utf-8-sig").read()
            except OSError:
                pass
    for x in data.get("laborator") or []:
        if not isinstance(x, dict):
            continue
        h, lo, hi, pr, kde = x.get("hodnota"), x.get("ref_od"), x.get("ref_do"), x.get("priznak"), f"laborator[{x.get('id')}]"
        if cis(lo) and cis(hi) and lo > hi:
            upoz.append(f"{kde}: ref_od {lo} je větší než ref_do {hi} – prohozené meze?")
        elif cis(h) and pr in ("H", "L") and (
                (pr == "H" and ((cis(hi) and h < hi) or (not cis(hi) and cis(lo) and h < lo)))
                or (pr == "L" and ((cis(lo) and h > lo) or (not cis(lo) and cis(hi) and h > hi)))):
            upoz.append(f"{kde}: priznak {pr} nesedí s hodnotou {h} a normou {lo}–{hi} – ověř podle zprávy "
                        "(web podle příznaku kreslí šipku)")
        duvod = lab_neverohodna(x.get("parametr"), h, x.get("jednotka"))
        if duvod:
            upoz.append(f"{kde}: {x.get('parametr')} {duvod} – ověř podle originálu "
                        "(web hodnotu označí a nepoužije do simulací)")
        prep = prepisy_text.get(x.get("zprava"))
        if cis(h) and prep is not None and not cislo_v_textu(h, prep):
            upoz.append(f"{kde}: hodnota {h:g} ({x.get('parametr')}) není v přepisu zprávy {x.get('zprava')} – "
                        "ověř přepis i data podle originálu")
    for x in data.get("pripady") or []:
        a = x.get("anamneza") if isinstance(x, dict) else None
        s = a.get("sila") if isinstance(a, dict) else None
        if s is not None and not (cis(s) and 0 <= s <= 10):
            upoz.append(f"pripady[{x.get('id')}].anamneza.sila: „{s}“ – čekám číslo 0–10")
    for x in data.get("jidelnicek") or []:
        if isinstance(x, dict) and x.get("plneni") not in (None, "ano", "castecne", "ne"):
            chyby.append(f"jidelnicek[{x.get('id')}]: plneni „{x['plneni']}“ – povoleno ano / castecne / ne")
    if isinstance(prof, dict) and not data.get("alergie"):
        for pole in ("alergie", "nezadouci_ucinky_leku"):
            v = prof.get(pole)
            t = str((v.get("hodnota") if isinstance(v, dict) else v) or "").strip().lower()
            if t and not re.match(r"^(ne|žádn|zadn|none|no|bez|nezn|0|-)", t):
                upoz.append(f"profil.{pole}: „{t[:60]}“ – zapiš jako záznamy do alergie.json (látka, typ_reakce, závažnost); "
                            "karta pacienta je bere odtud")
    sc = prof.get("strava_cetnost") if isinstance(prof, dict) else None
    sc = sc.get("hodnota") if isinstance(sc, dict) and "hodnota" in sc else sc
    if sc is not None:
        if not isinstance(sc, dict):
            chyby.append("profil.strava_cetnost: má být slovník {hotova_jidla, slazene_napoje, uzeniny, sladke_slane}")
        else:
            for k, v in sc.items():
                if k not in ("hotova_jidla", "slazene_napoje", "uzeniny", "sladke_slane"):
                    chyby.append(f"profil.strava_cetnost: neznámá skupina „{k}“ – povoleno hotova_jidla / slazene_napoje / uzeniny / sladke_slane")
                elif v not in ("denne", "tydne", "malo", "nikdy"):
                    chyby.append(f"profil.strava_cetnost.{k}: „{v}“ – povoleno denne / tydne / malo / nikdy")
    if isinstance(prof, dict) and "kontakt_v_nouzi" in prof and "kontakt_nouze" not in prof:
        upoz.append("profil.kontakt_v_nouzi: web čte pole kontakt_nouze – přejmenuj ho")

    # zastaralé texty: riziko, hodnocení nebo aktivní doporučení zmiňuje ukazatel (HDL, tlak, preventivka…), ale v primárních
    # datech je novější údaj, než je jejich „datum“ → po nové zprávě / měření / prohlídce text projít, opravit čísla a datum.
    # Upozornění zmizí, jakmile má záznam „datum“ stejné nebo novější (nebo doporučení stav splneno / neplati).
    lab = [x for x in data.get("laborator") or [] if isinstance(x, dict)]
    mer = [x for x in data.get("mereni") or [] if isinstance(x, dict)]
    pv_pp = (prof.get("posledni_preventivni_prohlidka") or {}) if isinstance(prof, dict) else {}
    pp_data = [x.get("termin") for x in data.get("plan") or [] if isinstance(x, dict) and x.get("typ") == "prevence"
               and x.get("stav") == "hotovo" and "prohl" in str(x.get("nazev") or "").lower()]
    pp_data.append(pv_pp.get("hodnota") if isinstance(pv_pp, dict) else None)
    lab_d = lambda vz: [x.get("datum") for x in lab if re.search(vz, str(x.get("parametr") or "").lower())]
    mer_d = lambda typ: [x.get("datum") for x in mer if x.get("typ") == typ]
    UKAZATELE = [   # (název, regex v textu, data primárních údajů)
        ("HDL", r"\bHDL\b", lab_d(r"hdl")), ("LDL", r"\bLDL\b", lab_d(r"\bldl")),
        ("cholesterol", r"cholesterol", lab_d(r"cholesterol")), ("triacylglyceroly", r"triacylglycerol|triglycerid", lab_d(r"triacylglycerol|triglycerid")),
        ("glukóza", r"glukóz|glykémi|cukr v krvi", lab_d(r"glukóz")), ("HbA1c", r"hba1c|glykovan", lab_d(r"hba1c|glykovan")),
        ("kreatinin / eGFR", r"kreatinin|egfr", lab_d(r"kreatinin|egfr")), ("ferritin", r"ferritin|feritin", lab_d(r"ferritin|feritin")),
        ("hemoglobin", r"hemoglobin", lab_d(r"hemoglobin")), ("TSH", r"\bTSH\b", lab_d(r"\btsh\b")),
        ("vitamin D", r"vitamin\w* D\b|25-OH", lab_d(r"vitamin d|25-oh|kalcidiol")), ("PSA", r"\bPSA\b", lab_d(r"\bpsa\b")),
        ("krevní tlak", r"\btlak|\bTK\b", mer_d("tlak")), ("váha / BMI", r"\bváh|\bBMI\b", mer_d("vaha")),
        ("obvod pasu", r"obvod pasu|\bpas\b|\bpasu\b", mer_d("pas")),
        ("preventivní prohlídka", r"preventivn\w* prohlíd|preventivk", pp_data),
        ("FINDRISC", r"findrisc", [x.get("datum") for x in data.get("hodnoceni") or [] if isinstance(x, dict) and str(x.get("nastroj") or "").startswith("FINDRISC")]),
        ("SCORE2", r"score2", [x.get("datum") for x in data.get("hodnoceni") or [] if isinstance(x, dict) and str(x.get("nastroj") or "").startswith("SCORE2")])]
    UKAZATELE = [(n, vz, max((str(d) for d in ds if d and DATUM.match(str(d))), default=None)) for n, vz, ds in UKAZATELE]
    # u hodnocení jen poslední výpočet každého nástroje – starší jsou historie (BMI v roce 2017 se nepřepisuje)
    posl_hod = {}
    for p in data.get("hodnoceni") or []:
        if isinstance(p, dict) and str(p.get("datum") or "") >= str(posl_hod.get(p.get("nastroj"), {}).get("datum") or ""):
            posl_hod[p.get("nastroj")] = p
    for soubor in ("rizika", "hodnoceni", "doporuceni"):
        for p in data.get(soubor) or []:
            if not isinstance(p, dict) or (soubor == "doporuceni" and p.get("stav") != "aktivni") \
                    or (soubor == "hodnoceni" and posl_hod.get(p.get("nastroj")) is not p):
                continue
            d0 = str(p.get("datum") or "")
            if not DATUM.match(d0):
                continue
            text = " ".join(str(v) for k, v in p.items() if k not in ("id", "zdroje", "datum", "stav"))
            nove = [f"{n} ({nej})" for n, vz, nej in UKAZATELE if nej and str(nej) > d0 and re.search(vz, text, re.I)]
            if nove:
                upoz.append(f"{soubor}[{p.get('id')}] z {d0} může být zastaralé – od té doby přibylo: {', '.join(nove)}. Projdi text, oprav "
                            f"čísla a nastav „datum“ na dnešek (doporučení případně stav splneno / neplati; hodnocení přepočítej)")

    # hodnota jen v profilu, ale web ji bere z měření → nikde by se neukázala
    for pole, typ in (("vaha", "vaha"), ("vaha_kg", "vaha"), ("krevni_tlak", "tlak"), ("tlak", "tlak"), ("pas", "pas"), ("obvod_pasu", "pas"), ("pas_cm", "pas")):
        if isinstance(prof, dict) and prof.get(pole) and not any(x.get("typ") == typ for x in mer):
            upoz.append(f"profil.{pole}: web tuto hodnotu nečte – zapiš ji do mereni.json (typ „{typ}“, s datem měření)")
    # hotové očkování v plánu, které chybí v ockovani.json (dlaždice Očkování a prevence ho jinak neuvidí)
    ock_d = {str(x.get("datum") or "")[:7] for x in data.get("ockovani") or [] if isinstance(x, dict)}
    for x in data.get("plan") or []:
        if isinstance(x, dict) and x.get("typ") == "ockovani" and x.get("stav") == "hotovo" and str(x.get("termin") or "")[:7] not in ock_d:
            upoz.append(f"plan[{x.get('id')}]: hotové očkování ({x.get('termin')}) chybí v ockovani.json – zapiš ho tam (látka, proti čemu, datum)")

    # termíny
    za30 = []
    for p in data.get("plan") or []:
        t = p.get("termin")
        d = platne_datum(str(t or ""))
        if p.get("stav") != "planovano" or not d:
            continue
        if d < DNES:
            upoz.append(f"plan[{p['id']}]: termín {t} prošel – „{p.get('nazev')}“")
        elif (d - DNES).days <= 30:
            za30.append(f"{t} {p.get('nazev')}")

    if not tiche:
        for u in upoz:
            print("UPOZORNĚNÍ:", u)
    for c in chyby:
        print("CHYBA:", c)
    pocty = ", ".join(f"{s} {len(data.get(s) or [])}" for s in SCHEMA if data.get(s))
    print(f"Souhrn: profil {len(prof)} polí" + (f", {pocty}" if pocty else "") +
          f" · chyb {len(chyby)}, upozornění {len(upoz)}")
    if za30:
        print("Termíny v příštích 30 dnech: " + "; ".join(sorted(za30)))
    n = novinky(len(prof))
    if n:
        print(n)
    a = aktualizace(prof)
    if a:
        print(a)
    return 1 if chyby else 0


GITHUB_REPO = "MiroTheNut/evido-health-skill"   # kde vychází nové verze (GitHub Releases)


def _verze(t):
    m = re.match(r"v?(\d+)\.(\d+)\.(\d+)$", str(t or "").strip())
    return tuple(int(x) for x in m.groups()) if m else None


def aktualizace(prof):
    """Nejvýš jednou za 7 dní se zeptá GitHubu na čísla vydaných verzí (štítky) (jen veřejné číslo verze – žádná data
    uživatele se neposílají; GitHub vidí jen IP adresu). Novější verze → pokyn Claudovi „AKTUALIZACE:“.
    Vypnutí: profil `hlidat_aktualizace` = false. Testy a persony (EVIDO_ROOT) se neptají."""
    import datetime as dt, json as js
    if os.environ.get("EVIDO_ROOT") or os.environ.get("EVIDO_BEZ_SITE"):
        return ""
    if (prof.get("hlidat_aktualizace") or {}).get("hodnota") is False:
        return ""
    skill = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    try:
        mam = re.search(r"^## (\d+\.\d+\.\d+)", open(os.path.join(skill, "CHANGELOG.md"), encoding="utf-8").read(), re.M).group(1)
    except (OSError, AttributeError):
        return ""
    soubor = os.path.join(ROOT, "pracovni", "aktualizace.json")
    try:
        c = js.load(open(soubor, encoding="utf-8"))
    except (OSError, ValueError):
        c = {}
    dnes = dt.date.today().isoformat()
    try:
        stare = (dt.date.today() - dt.date.fromisoformat(c.get("zkontrolovano", ""))).days >= 7
    except ValueError:
        stare = True
    if stare:
        import urllib.request
        try:
            # štítky verzí (vX.Y.Z) – existují u každého vydání, i bez GitHub Release
            r = urllib.request.Request(f"https://api.github.com/repos/{GITHUB_REPO}/tags?per_page=100",
                                       headers={"User-Agent": "evido-skill", "Accept": "application/vnd.github+json"})
            with urllib.request.urlopen(r, timeout=4) as o:
                stitky = js.loads(o.read(500000).decode("utf-8"))
            tag = max((t.get("name") for t in stitky if isinstance(t, dict) and _verze(t.get("name"))), key=_verze, default=None)
            if _verze(tag):
                c = {"zkontrolovano": dnes, "posledni": str(tag).lstrip("v")}
            else:
                c["zkontrolovano"] = dnes
        except Exception:   # bez internetu, sandbox, limit GitHubu – zkusí se příště, nic neříkat
            return ""
        try:
            os.makedirs(os.path.dirname(soubor), exist_ok=True)
            with open(soubor, "w", encoding="utf-8", newline="\n") as f:
                js.dump(c, f, ensure_ascii=False)
        except OSError:
            pass
    nova = c.get("posledni")
    if _verze(nova) and _verze(mam) and _verze(nova) > _verze(mam):
        git = os.path.isdir(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(skill))), ".git"))
        return (f"AKTUALIZACE: vyšla Evido {nova} (máte {mam}). Řekni to uživateli jednou větou v jeho jazyce a nabídni "
                + ("aktualizaci: se souhlasem spusť `git pull` v kořeni repozitáře (data v personal-data/ se nemění)."
                   if git else "postup z README → „Updating and deleting“ (nový ZIP do nové složky, přesunout personal-data/).")
                + f" Co je nového: https://github.com/{GITHUB_REPO}/blob/main/.claude/skills/evido/CHANGELOG.md")
    return ""


def novinky(poli_profilu):
    """Po aktualizaci skillu: verze z CHANGELOG.md vs. „Verze skillu: X.Y.Z“ v data/STAV.md → pokyn Claudovi, ať
    novinky (novinky/<verze>.md) jednou řekne uživateli. Nový uživatel (prázdný profil) novinky neslyší, jen se zapíše verze."""
    skill = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    try:
        v = re.search(r"^## (\d+\.\d+\.\d+)", open(os.path.join(skill, "CHANGELOG.md"), encoding="utf-8").read(), re.M).group(1)
        stav = open(os.path.join(DATA, "STAV.md"), encoding="utf-8").read()
    except (OSError, AttributeError):
        return ""
    m = re.search(r"Verze skillu:\s*(\d+\.\d+\.\d+)", stav)
    if m and m.group(1) == v:
        return ""
    zapis = f"do data/STAV.md zapiš (nebo přepiš) řádek „Verze skillu: {v}“"
    if not m and not poli_profilu:
        return f"VERZE: {zapis} – nový uživatel, novinky neříkej."
    if not os.path.isfile(os.path.join(skill, "novinky", v + ".md")):
        return f"VERZE: {zapis}."
    return (f"NOVINKY: Evido {v} (minule {m.group(1) if m else 'starší verze'}) – řekni uživateli 2–4 větami v jeho jazyce, "
            f"co je pro něj nového (novinky/{v}.md, bez technických názvů), pak {zapis}.")


if __name__ == "__main__":
    sys.exit(main(sys.argv))
