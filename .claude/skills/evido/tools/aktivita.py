#!/usr/bin/env python3
"""Data z hodinek a telefonu → denní souhrny v data/aktivita.json (kroky, spánek, klidový tep, HRV, VO2max, váha).

Použití (z kořene projektu, na Windows `python -I -X utf8 …`):
  aktivita.py apple <export.zip | export.xml> [--bez-webu]
      Export z aplikace Zdraví v iPhonu (Zdraví → profil vpravo nahoře → Exportovat všechna data o zdraví).
      Čte se jen soubor export.xml uvnitř ZIPu, postupně (i stovky MB). Nic se nikam neposílá, ZIP se nerozbaluje
      a nekopíruje – trasy tréninků (GPS), EKG ani klinické záznamy se nečtou. Opakované načtení nového exportu
      dny přepíše a doplní, nic nezdvojí.
  aktivita.py prehled
      Krátký souhrn: od kdy do kdy, průměry za posledních 30 dní.

Do dat jde jen denní souhrn, ne jednotlivé záznamy:
  kroky      součet za den; z více zařízení (iPhone + hodinky) se bere to, které jich ten den napočítalo nejvíc
             (sčítání by kroky zdvojilo)
  spanek_h   hodiny spánku za noc (den probuzení); fáze bdění a „v posteli“ se nepočítají; z více zdrojů ten nejdelší
  tep_klid   klidový tep (průměr dne, /min)
  hrv_ms     variabilita srdečního tepu SDNN (průměr dne, ms)
  vo2max     odhad VO2max (ml/kg/min)
  vaha_kg    poslední vážení dne (kg)
"""
import datetime as dt, json, os, sys, zipfile
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -I složku skriptu do cesty nepřidá
from spolecne import cesta, dnes

SOUBOR = "aktivita"
POLE = ("kroky", "spanek_h", "tep_klid", "hrv_ms", "vo2max", "vaha_kg")
HK = "HKQuantityTypeIdentifier"
SPI = {"HKCategoryValueSleepAnalysisAsleep", "HKCategoryValueSleepAnalysisAsleepUnspecified",
       "HKCategoryValueSleepAnalysisAsleepCore", "HKCategoryValueSleepAnalysisAsleepDeep",
       "HKCategoryValueSleepAnalysisAsleepREM"}
PRUMER = {HK + "RestingHeartRate": "tep_klid", HK + "HeartRateVariabilitySDNN": "hrv_ms", HK + "VO2Max": "vo2max"}
# věrohodné meze denního souhrnu – mimo ně jde o chybu zařízení, ne o člověka
MEZE = {"kroky": (0, 100000), "spanek_h": (0.5, 20), "tep_klid": (25, 150), "hrv_ms": (3, 300), "vo2max": (10, 95),
        "vaha_kg": (20, 350)}


def _cas(s):
    """„2026-12-30 23:41:07 +0100“ → naivní místní čas (tak, jak ho telefon zapsal)."""
    return dt.datetime.strptime(s[:19], "%Y-%m-%d %H:%M:%S")


def _otevri(cesta_k):
    """Vrátí proud s export.xml – ze ZIPu bez rozbalení (název souboru je v některých jazycích přeložený)."""
    if zipfile.is_zipfile(cesta_k):
        z = zipfile.ZipFile(cesta_k)
        kandidati = []
        for i in z.infolist():
            jm = i.filename.replace("\\", "/").lower()
            if jm.endswith(".xml") and "cda" not in jm.rsplit("/", 1)[-1] and not i.is_dir():
                with z.open(i) as f:
                    if b"<HealthData" in f.read(4096):
                        kandidati.append(i)
        if not kandidati:
            sys.exit("V ZIPu jsem nenašel export ze Zdraví (export.xml). Je to opravdu „Exportovat všechna data o zdraví“?")
        return z.open(max(kandidati, key=lambda i: i.file_size))
    with open(cesta_k, "rb") as f:
        if b"<HealthData" not in f.read(4096):
            sys.exit("Tohle nevypadá jako export ze Zdraví (export.xml ani ZIP s ním).")
    return open(cesta_k, "rb")


def precti_apple(proud):
    """Projde export postupně (paměť nezávisí na velikosti souboru) a vrátí {den: {pole: hodnota}}."""
    kroky = {}      # den → zdroj → součet
    spanek = {}     # den probuzení → zdroj → hodiny
    prum = {}       # (den, pole) → [součet, počet]
    vaha = {}       # den → (čas, kg)
    n = 0
    kontext = ET.iterparse(proud, events=("start", "end"))
    _, koren_el = next(kontext)
    for udalost, el in kontext:
        if udalost != "end" or el.tag != "Record":
            if udalost == "end" and el.tag in ("Workout", "ActivitySummary", "Correlation", "ClinicalRecord", "Audiogram"):
                koren_el.clear()
            continue
        n += 1
        a = el.attrib
        typ = a.get("type", "")
        try:
            if typ == HK + "StepCount":
                den, zdroj = a["startDate"][:10], a.get("sourceName", "")
                d = kroky.setdefault(den, {})
                d[zdroj] = d.get(zdroj, 0) + float(a["value"])
            elif typ == "HKCategoryTypeIdentifierSleepAnalysis" and a.get("value") in SPI:
                zac, kon = _cas(a["startDate"]), _cas(a["endDate"])
                den = (zac + dt.timedelta(hours=12)).date().isoformat()   # noc patří ke dni probuzení
                d = spanek.setdefault(den, {})
                zdroj = a.get("sourceName", "")
                d[zdroj] = d.get(zdroj, 0) + max(0, (kon - zac).total_seconds()) / 3600
            elif typ in PRUMER:
                k = (a["startDate"][:10], PRUMER[typ])
                s = prum.setdefault(k, [0.0, 0])
                s[0] += float(a["value"])
                s[1] += 1
            elif typ == HK + "BodyMass":
                kg = float(a["value"]) * (0.45359237 if a.get("unit") == "lb" else 1)
                den = a["startDate"][:10]
                if den not in vaha or a["startDate"] >= vaha[den][0]:
                    vaha[den] = (a["startDate"], kg)
        except (KeyError, ValueError):
            pass
        koren_el.clear()   # záznamy jsou přímo pod <HealthData> – uvolnit paměť
    dny = {}
    for den, z in kroky.items():
        dny.setdefault(den, {})["kroky"] = round(max(z.values()))
    for den, z in spanek.items():
        dny.setdefault(den, {})["spanek_h"] = round(max(z.values()), 2)
    for (den, pole), (s, c) in prum.items():
        dny.setdefault(den, {})[pole] = round(s / c, 1)
    for den, (_, kg) in vaha.items():
        dny.setdefault(den, {})["vaha_kg"] = round(kg, 1)
    for den in list(dny):   # mimo věrohodné meze = chyba zařízení
        for pole, v in list(dny[den].items()):
            lo, hi = MEZE[pole]
            if not lo <= v <= hi:
                del dny[den][pole]
        if not dny[den]:
            del dny[den]
    return dny, n


def nacti():
    try:
        with open(cesta(SOUBOR), encoding="utf-8-sig") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def uloz(data):
    """Jeden den = jeden řádek (tisíce dní; v historii pak jen dny, které se opravdu změnily)."""
    dny = data.get("dny") or {}
    hlava = {k: v for k, v in data.items() if k != "dny"}
    text = "{\n" + "".join(f' {json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False)},\n' for k, v in hlava.items())
    text += ' "dny": {' + (("\n" + ",\n".join(f'  {json.dumps(d)}: {json.dumps(dny[d], ensure_ascii=False)}' for d in sorted(dny)) + "\n ") if dny else "") + "}\n}\n"
    tmp = cesta(SOUBOR) + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.replace(tmp, cesta(SOUBOR))


def prumery(dny, do=None, dni=30):
    """Průměr každého pole za posledních `dni` dní (končí posledním dnem s daty nebo `do`)."""
    if not dny:
        return {}, None
    konec = dt.date.fromisoformat(do or max(dny))
    od = (konec - dt.timedelta(days=dni - 1)).isoformat()
    vysl = {}
    for pole in POLE:
        h = [v[pole] for d, v in dny.items() if od <= d <= konec.isoformat() and pole in v]
        if h:
            vysl[pole] = (sum(h) / len(h), len(h))
    return vysl, konec.isoformat()


NAZVY = {"kroky": ("Kroky", "za den", 0), "spanek_h": ("Spánek", "h", 1), "tep_klid": ("Klidový tep", "/min", 0),
         "hrv_ms": ("Variabilita tepu (HRV)", "ms", 0), "vo2max": ("VO2max", "ml/kg/min", 1), "vaha_kg": ("Váha", "kg", 1)}


def prehled(data):
    dny = data.get("dny") or {}
    if not dny:
        print("Data z hodinek a telefonu zatím nejsou (aktivita.py apple <export.zip>).")
        return
    pr, konec = prumery(dny)
    print(f"Data z hodinek a telefonu ({data.get('zdroj', '?')}, načteno {data.get('nacteno', '?')}): "
          f"{len(dny)} dní, {min(dny)} – {max(dny)}.")
    print(f"Průměr za 30 dní do {konec}:")
    for pole, (v, c) in pr.items():
        n, j, des = NAZVY[pole]
        print(f"  {n}: {v:.{des}f} {j}  ({c} {'den' if c == 1 else 'dny' if c < 5 else 'dní'} s daty)".replace(".", ","))
    if (dnes() - dt.date.fromisoformat(max(dny))).days > 30:
        print("POZOR: poslední den je starší než měsíc – nový export ze Zdraví dá aktuální čísla.")


def main():
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        print(__doc__)
        return
    if a[0] == "prehled":
        prehled(nacti())
        return
    if a[0] != "apple" or len(a) < 2:
        sys.exit(__doc__)
    soubor = a[1]
    if not os.path.isfile(soubor):
        sys.exit(f"Soubor {soubor} nenajdu.")
    print("Čtu export ze Zdraví (velký soubor může trvat i minutu)…", flush=True)
    with _otevri(soubor) as proud:
        nove, n = precti_apple(proud)
    if not nove:
        sys.exit(f"V exportu ({n} záznamů) nejsou kroky, spánek, tep, VO2max ani váha.")
    data = nacti()
    dny = data.get("dny") or {}
    zmeneno = sum(1 for d, v in nove.items() if dny.get(d) != {**dny.get(d, {}), **v})
    for d, v in nove.items():
        dny[d] = {**dny.get(d, {}), **v}
    data = {"zdroj": "Apple Zdraví", "nacteno": dnes().isoformat(), "dny": dny}
    uloz(data)
    print(f"Hotovo: {n} záznamů → {len(nove)} dní ({min(nove)} – {max(nove)}), nových nebo změněných {zmeneno}.")
    prehled(data)
    print("Export (ZIP) už Evido nepotřebuje – smažte ho, nebo ho uložte mimo složku personal-data (obsahuje i trasy GPS).")
    if "--bez-webu" not in a:
        import subprocess
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(os.path.dirname(os.path.abspath(__file__)), "web.py"), "build"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        print("Web přestavěn." if r.returncode == 0 else "Web se nepodařilo přestavět: " + (r.stderr or r.stdout)[-300:])


if __name__ == "__main__":
    main()
