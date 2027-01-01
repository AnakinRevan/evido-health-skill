"""Společné pomůcky nástrojů skillu zdraví: kořen projektu, načtení a uložení dat v jednotném formátu."""
import json, os, re, sys

for _s in (sys.stdout, sys.stderr):   # UTF-8 výstup i na Windows bez -X utf8
    if hasattr(_s, "reconfigure"):
        _s.reconfigure(encoding="utf-8", errors="replace")
if hasattr(sys.stdin, "reconfigure"):
    sys.stdin.reconfigure(encoding="utf-8-sig")


OSOBNI = "personal-data"   # osobní složka uživatele (data, přepisy, originály, web) – ve veřejném repu skillu je v .gitignore

# tísňová čísla podle země (ISO 3166-1); jiná země → 112 a krizovou linku dohledá Claude do profilu tisnova_cisla
# (reference/rozhovor.md „Jazyk a země“). rada = neakutní zdravotní rada po telefonu, kde ji země má.
CISLA_ZEME = {
    "CZ": {"zachranka": "155", "krize": "116 123", "krize_nazev": "Linka první psychické pomoci, nonstop"},
    "SK": {"zachranka": "155", "krize": "0800 800 566", "krize_nazev": "Linka dôvery Nezábudka, nonstop"},
    "GB": {"zachranka": "999", "krize": "116 123", "krize_nazev": "Samaritans, nonstop", "rada": "111", "rada_nazev": "NHS 111"},
    "IE": {"zachranka": "112", "krize": "116 123", "krize_nazev": "Samaritans, nonstop"},
    "DE": {"zachranka": "112", "krize": "0800 111 0 111", "krize_nazev": "TelefonSeelsorge, nonstop",
           "rada": "116117", "rada_nazev": "Ärztlicher Bereitschaftsdienst"},   # 116117.de, telefonseelsorge.de (ověřeno 2026-12-29)
    "AT": {"zachranka": "144", "krize": "142", "krize_nazev": "TelefonSeelsorge, nonstop"},
    "PL": {"zachranka": "112", "krize": "116 123", "krize_nazev": "Kryzysowy Telefon Zaufania"},
    "US": {"zachranka": "911", "krize": "988", "krize_nazev": "988 Suicide & Crisis Lifeline, nonstop"},
}
# skupiny zemí podle rizika nemocí srdce a cév pro SCORE2 (ESC 2021, PMID 34458905; SCORE2 working group, PMID 34120177)
ESC_REGION = {**dict.fromkeys("BE DK FR IL LU NO ES CH NL GB".split(), "nizke"),
              **dict.fromkeys("AT CY FI DE GR IS IE IT MT PT SM SI SE".split(), "stredni"),
              **dict.fromkeys("AL BA HR CZ EE HU KZ PL SK TR".split(), "vysoke"),
              **dict.fromkeys("DZ AM AZ BY BG EG GE KG LV LB LY LT ME MA MD RO RU RS SY MK TN UA UZ".split(), "velmi_vysoke")}


def koren():
    """Osobní složka: proměnná prostředí EVIDO_ROOT (testy, persony), jinak `personal-data/` v první nadřazené složce
    (od aktuální, pak od nástroje), která má personal-data/data/STAV.md; starší projekty bez `personal-data/`
    (data/STAV.md přímo v kořeni) fungují dál."""
    env = os.environ.get("EVIDO_ROOT")
    if env:
        if not os.path.isfile(os.path.join(env, "data", "STAV.md")):
            sys.exit(f"EVIDO_ROOT={env} neobsahuje data/STAV.md.")
        return os.path.abspath(env)
    for i, start in enumerate((os.getcwd(), os.path.dirname(os.path.abspath(__file__)))):
        d = start
        while True:
            for nalez in (os.path.join(d, OSOBNI), d):
                if os.path.isfile(os.path.join(nalez, "data", "STAV.md")):
                    if i:   # data nalezena až od složky nástroje, ne od aktuální složky – ať to není tiché
                        print(f"Používám data v {nalez} (v aktuální složce ani nad ní žádná nejsou).", file=sys.stderr)
                    return nalez
            rodic = os.path.dirname(d)
            if rodic == d:
                break
            d = rodic
    sys.exit("Nenašel jsem osobní složku (personal-data/data/STAV.md). Spusť nástroj z kořene repozitáře, nebo ji založ:\n"
             "  python -I -X utf8 .claude/skills/evido/tools/zalozit.py")


_koren = None


def __getattr__(jmeno):
    """ROOT a DATA se určí líně – až když je nástroj opravdu potřebuje (import spolecne sám data nehledá)."""
    global _koren
    if jmeno in ("ROOT", "DATA"):
        if _koren is None:
            _koren = koren()
        return _koren if jmeno == "ROOT" else os.path.join(_koren, "data")
    raise AttributeError(jmeno)


def dnes():
    """Dnešní datum; EVIDO_DNES=RRRR-MM-DD ho pevně nastaví (testy a snímky vychází pokaždé stejně)."""
    import datetime as dt
    d = os.environ.get("EVIDO_DNES")
    return dt.date.fromisoformat(d) if d else dt.date.today()


CHAT_NECIST = ("dokumenty", os.path.join("pracovni", "kontrola"), os.path.join("pracovni", "foto"))


def hlidej_chat(*soubory):
    """Z chatu ve webu (EVIDO_CHAT=1) se originály zpráv a nezkontrolované kopie neotvírají ani nástroji skillu –
    stejně jako zákaz čtení v chat.py. Claude dostane jen kopii, kterou uživatel zkontroloval."""
    if not os.environ.get("EVIDO_CHAT"):
        return
    koren_dat = os.path.realpath(__getattr__("ROOT"))
    for f in soubory:
        r = os.path.realpath(f)      # přípona „:90“ u foto.py pdf nevadí – rozhoduje složka
        for c in CHAT_NECIST:
            z = os.path.join(koren_dat, c)
            if os.path.normcase(r) == os.path.normcase(z) or os.path.normcase(r).startswith(os.path.normcase(z) + os.sep):
                sys.exit("V chatu originály zpráv neotvírám. Zprávu nahrajte sponkou v okně – nejdřív se začerní "
                         "a vy ji zkontrolujete.")


def cesta(soubor):
    return os.path.join(__getattr__("DATA"), soubor if soubor.endswith(".json") else soubor + ".json")


def nacti(soubor):
    with open(cesta(soubor), encoding="utf-8-sig") as f:
        return json.load(f)


def uloz(soubor, data):
    """Jednotný formát: odsazení 1, české znaky, LF, nový řádek na konci → v historii jen skutečné změny."""
    text = json.dumps(data, ensure_ascii=False, indent=1) + "\n"
    tmp = cesta(soubor) + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.replace(tmp, cesta(soubor))


# ===== věrohodnost laboratorních čísel (kontrola.py upozorní, web.py hodnotu označí a nepoužije do výpočtů) =====
# Pevná pravidla, žádná AI: meze jsou široké – co leží mimo ně, u živého člověka skoro jistě není (překlep, posunutá
# čárka, záměna jednotky při přepisu z fotky). Nejde o normu ani o kritické hodnoty (ty hlídá web.py lab_kriticke).
# (vzor názvu bez diakritiky, malými písmeny; {jednotka: (min, max)})
_PREF = r"^(?:[sbpu][-_ ]+)?"
LAB_VEROHODNOST = [
    (_PREF + r"(hemoglobin|hb|hgb)$", {"g/l": (20, 250), "g/dl": (2, 25), "mmol/l": (1.2, 15.5)}),
    (r"hba1c|glyk\w* hemoglobin|glykovan\w* hemoglobin", {"mmol/mol": (10, 200), "%": (3, 20)}),
    (_PREF + r"(glukoza|glucose|glukose|blutzucker|glykemie|glykemia)\b", {"mmol/l": (0.5, 60), "mg/dl": (10, 1100)}),
    (_PREF + r"(cholesterol( celkovy)?|celkovy cholesterol|(gesamt[- ]?)?cholesterin( gesamt| total)?|total cholesterol)$",
     {"mmol/l": (0.5, 30), "mg/dl": (20, 1200)}),
    (r"\bhdl\b", {"mmol/l": (0.1, 5), "mg/dl": (4, 200)}),
    (r"\bldl\b", {"mmol/l": (0.1, 20), "mg/dl": (4, 800)}),
    (r"triacylglycerol|triglycerid|^tag$", {"mmol/l": (0.1, 100), "mg/dl": (9, 9000)}),
    (_PREF + r"(kreatinin|creatinin\w*|krea)$", {"umol/l": (10, 3000), "mg/dl": (0.1, 35)}),
    (_PREF + r"(k|kalium|draslik|potassium)$", {"mmol/l": (1, 10)}),
    (_PREF + r"(na|natrium|sodik|sodium)$", {"mmol/l": (90, 200)}),
    (_PREF + r"tsh\b", {"miu/l": (0, 200), "mu/l": (0, 200), "uiu/ml": (0, 200), "uu/ml": (0, 200)}),
    (r"\binr\b", {"": (0.5, 15), "1": (0.5, 15), "ratio": (0.5, 15), "bezjednotky": (0.5, 15)}),
    (r"25[- ]?\(?oh\)?|vitamin d\b|kalcidiol|calcidiol", {"nmol/l": (1, 500), "ng/ml": (1, 200), "ug/l": (1, 200)}),
]


def _bez_diakritiky(t):
    import unicodedata
    return "".join(c for c in unicodedata.normalize("NFD", t) if unicodedata.category(c) != "Mn")


def _jednotka(j):
    j = str(j or "").strip().lower().replace("µ", "u").replace("μ", "u").replace(" ", "")
    return {"bez jednotky".replace(" ", ""): "bezjednotky", "neuvedeno": "?"}.get(j, j)


def lab_neverohodna(parametr, hodnota, jednotka):
    """Důvod, proč číslo nemůže být pravda (mimo fyziologicky možný rozsah pro parametr a jednotku), jinak None.
    Neznámý parametr nebo jednotka = None (nehádá se)."""
    if not isinstance(hodnota, (int, float)) or isinstance(hodnota, bool):
        return None
    p = _bez_diakritiky(str(parametr or "").strip().lower())
    j = _jednotka(jednotka)
    for vzor, meze in LAB_VEROHODNOST:
        if not re.search(vzor, p):
            continue
        if j not in meze:
            return None
        lo, hi = meze[j]
        if lo <= hodnota <= hi:
            return None
        jina = next((k for k, (a, b) in meze.items() if k != j and k not in ("", "1", "ratio", "bezjednotky") and a <= hodnota <= b), None)
        return (f"{hodnota:g} {jednotka} je mimo možný rozsah {lo:g}–{hi:g} {jednotka}"
                + (f" – nejspíš jiná jednotka ({jina}) nebo posunutá čárka" if jina else " – překlep nebo posunutá čárka?"))
    return None


def cislo_v_textu(hodnota, text):
    """Je číslo v textu přepisu? Zkouší desetinnou tečku i čárku a koncové nuly (5,6 = 5,60)."""
    if not isinstance(hodnota, (int, float)) or isinstance(hodnota, bool) or not text:
        return True
    s = f"{hodnota:g}" if "e" not in f"{hodnota:g}" else str(hodnota)
    var = {s}
    if "." in s:
        var |= {s + "0", s + "00"}
    else:
        var |= {s + ".0", s + ".00"}
    var |= {v.replace(".", ",") for v in var}
    return any(re.search(r"(?<![\d.,])" + re.escape(v) + r"(?![\d]|[.,]\d)", text) for v in var)
