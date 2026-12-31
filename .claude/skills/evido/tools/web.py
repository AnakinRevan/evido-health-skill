#!/usr/bin/env python3
"""Lokální web nad zdravotními daty: přehled, tělo a kondice, zprávy (časová osa podle oddělení), laboratoř s grafy, léky a doplňky
(dávky vůči horním hranicím EFSA), plán, diagnózy/očkování/lékaři, zdroje, hledání a Karta pacienta (A4 k tisku).
Statické HTML, písma ve skillu (web_assets/) – nic se nenačítá z internetu.

Použití (z kořene projektu, na Windows `python -I -X utf8 …`):
  web.py build            vygeneruje web/dist/ (v .gitignore – obsahuje osobní data a kopie originálů)
  web.py serve [--port N] build + spustí server JEN na 127.0.0.1 (výchozí port 8765); ukončení Ctrl+C
Dotazníky (PHQ-2/GAD-2) se na web záměrně nedávají.
"""
import datetime as dt, functools, hashlib, html, http.server, json, math, os, re, shutil, sys, unicodedata, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -I složku skriptu do cesty nepřidá
from spolecne import ROOT, nacti, dnes, CISLA_ZEME, ESC_REGION, lab_neverohodna
import adresy   # české názvy stránek v kódu → anglické adresy na webu (hry.html → /games)

OUT = os.environ.get("EVIDO_WEB_VEN") or os.path.join(ROOT, "web", "dist")   # EVIDO_WEB_VEN: kopie pro mobil (nasadit.py)
# testy a překlady: zapsané stránky drží i v paměti (cesta → text). Na Windows antivirus při prvním čtení čerstvého souboru
# prověří celý obsah (~0,4 s na stránku) – testy tak stránky po sobě z disku znovu nečtou. EVIDO_PAMET=1 → na konci
# buildu je vypíše na stdout za značku PAMET_ZNACKA (JSON {cesta relativně k dist: text}).
PAMET = {} if os.environ.get("EVIDO_PAMET") else None
PAMET_ZNACKA = "\x00EVIDO-PAMET\x00"
# EVIDO_SOUBORY=zacernene: kopie pro mobil – místo originálů zpráv jen začerněné kopie (profil ulozeni.pdf_online)
# EVIDO_BEZ_CITLIVYCH=1: kopie pro mobil bez záznamů „citlive: true“ (data.md) – nasadit.py ji staví do dočasné složky
ASSETS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "web_assets")
DNES = dnes()   # EVIDO_DNES pevné datum pro testy


def _v(rel):
    """?v=<otisk obsahu> pro skript z web_assets – po změně souboru si prohlížeč stáhne novou verzi (ne starou z cache)."""
    try:
        return "?v=" + hashlib.sha1(open(os.path.join(ASSETS, rel), "rb").read()).hexdigest()[:10]
    except OSError:
        return ""

ODDELENI_NAZEV = {
    "prakticky": "Praktický lékař", "zubni": "Zubní", "interna": "Interna", "kardiologie": "Kardiologie",
    "urologie": "Urologie", "gynekologie": "Gynekologie", "dermatologie": "Dermatologie", "ortopedie": "Ortopedie",
    "neurologie": "Neurologie", "ocni": "Oční", "orl": "ORL", "gastroenterologie": "Gastroenterologie",
    "endokrinologie": "Endokrinologie", "diabetologie": "Diabetologie", "psychiatrie": "Psychiatrie",
    "psychologie": "Psychologie", "radiologie": "Radiologie", "laborator": "Laboratoř", "chirurgie": "Chirurgie",
    "onkologie": "Onkologie", "alergologie": "Alergologie", "plicni": "Plicní", "nefrologie": "Nefrologie",
    "revmatologie": "Revmatologie", "rehabilitace": "Rehabilitace", "vyziva": "Výživa", "pohotovost": "Pohotovost",
    "angiologie": "Angiologie", "algeziologie": "Ambulance bolesti", "jine": "Jiné"}
LEKAR_SLOVA = {"zubni": "zubař zubařka stomatolog dentální hygiena", "prakticky": "praktik obvodní doktor", "ocni": "oční lékař oftalmolog",
               "orl": "ušní nosní krční", "plicni": "plicní lékař pneumolog"}   # hledání lékařů slovy, jak je lidé říkají
LAB_ALIAS = {   # sjednocení názvů parametrů z různých laboratoří (klíč = malá písmena)
    "glukóza v plazmě/séru (nalačno)": "Glukóza nalačno", "glukóza": "Glukóza nalačno",
    "cholesterol celkový": "Cholesterol celkový", "cholesterol hdl": "HDL cholesterol", "hdl-cholesterol": "HDL cholesterol",
    "ldl-cholesterol": "LDL cholesterol", "cholesterol ldl (vyšetření)": "LDL cholesterol",
    "cholesterol ldl (výpočet)": "LDL cholesterol", "triacylglyceroly": "Triacylglyceroly"}
# kterým směrem je změna k lepšímu (+1 = vzestup, −1 = pokles); skutečné zlepšení v normě není „k řešení“
LAB_PRIZNIVY = {"HDL cholesterol": 1, "LDL cholesterol": -1, "Cholesterol celkový": -1, "Triacylglyceroly": -1, "Glukóza nalačno": -1}
# když název v LAB_ALIAS není: vzory pro běžné varianty z jiných laboratoří (S-HDL, Cholesterol, Triglyceridy, P-Glukóza…),
# aby dlaždice Přehledu a simulace nezůstaly u starého výsledku jen kvůli jinému názvu
LAB_ALIAS_VZOR = [(r"^([sp][-_ ]+)?(hdl[- ]?cholesterol|cholesterol[- ]hdl|hdl[- ]?c?)$", "HDL cholesterol"),
                  (r"^([sp][-_ ]+)?(ldl[- ]?cholesterol|cholesterol[- ]ldl|ldl[- ]?c?)( \(.*\))?$", "LDL cholesterol"),
                  (r"^([sp][-_ ]+)?(hdl[- ]?cholesterin|cholesterin[- ]hdl)$", "HDL cholesterol"),
                  (r"^([sp][-_ ]+)?(ldl[- ]?cholesterin|cholesterin[- ]ldl)( \(.*\))?$", "LDL cholesterol"),
                  (r"^([sp][-_ ]+)?(cholesterol( celkový)?|celkový cholesterol|(gesamt[- ]?)?cholesterin( gesamt| total)?|total cholesterol)$", "Cholesterol celkový"),
                  (r"^([sp][-_ ]+)?(triacylglyceroly|triglyceridy|triglyceride?s?|tag)$", "Triacylglyceroly"),
                  (r"^([sp][-_ ]+)?glukóza( nalačno| v (plazmě|séru)[^,]*)?$", "Glukóza nalačno"),
                  (r"^([sp][-_ ]+)?(glukose|glucose|blutzucker)( \(?nüchtern\)?| im (plasma|serum)| (plasma|serum))*( \(?nüchtern\)?)?$", "Glukóza nalačno"),
                  # laický název místo laboratorní zkratky („25(OH) vitamin D“, „S-25-OH vitamin D“)
                  (r"^([sp][-_ ]+)?(25[- ]?\(?oh\)?[- ]?)(vitamin[- ]d3?|d3?)( celkový| gesamt)?$|^kalcidiol$|^calcidiol$", "Vitamin D")]


def lab_klic(parametr):
    """Sjednocený název parametru: přesná shoda v LAB_ALIAS, jinak vzor z LAB_ALIAS_VZOR, jinak název beze změny."""
    t = str(parametr or "").strip().lower()
    return LAB_ALIAS.get(t) or next((k for vz, k in LAB_ALIAS_VZOR if re.match(vz, t)), str(parametr or ""))


LAB_PORADI = ["HDL cholesterol", "LDL cholesterol", "Cholesterol celkový", "Triacylglyceroly", "Glukóza nalačno"]
# druh výroku = odkud doporučení je, ne stav: „Podle postupů“ barvou značky, ne zelenou „v pořádku“ (nesplněná zásada
# se zeleným štítkem působila jako splněná)
DRUH = {"postup": ("Podle postupů", "accent"), "lekar": ("Probrat s lékařem", "neutral"), "uvaha": ("Úvaha AI", "neutral")}
GRADE = {"vysoka": "●●●●", "stredni": "●●●○", "nizka": "●●○○", "velmi_nizka": "●○○○"}
GRADE_TIP = {"vysoka": "silný důkaz – mnoho kvalitních studií se shoduje", "stredni": "dobrý důkaz – další výzkum to asi nezmění zásadně",
             "nizka": "slabý důkaz – může se ukázat jinak", "velmi_nizka": "velmi nejisté – spíš hypotéza"}


OBLASTI = {"pohyb": "Klouby, svaly a páteř", "nervy": "Nervy a mozek", "mocove": "Močové cesty, pohlavní orgány a plodnost",
           "srdce": "Srdce a cévy", "plice": "Dýchání", "traveni": "Trávení", "hormony": "Hormony a metabolismus", "oci": "Oči",
           "usi": "Uši", "kuze": "Kůže", "psychika": "Psychika", "krev": "Krev a imunita", "nadory": "Nádory", "infekce": "Infekce",
           "urazy": "Úrazy", "ostatni": "Ostatní"}   # diagnozy.json „oblast“ – skupiny na stránce Diagnózy
MKN_KAPITOLY = [("A00", "B99", "infekční nemoci", "infekce"), ("C00", "D48", "nádory", "nadory"), ("D50", "D89", "nemoci krve a imunity", "krev"),
                ("E00", "E90", "nemoci hormonů a metabolismu", "hormony"), ("F00", "F99", "duševní poruchy", "psychika"),
                ("G00", "G99", "nemoci nervové soustavy", "nervy"), ("H00", "H59", "nemoci oka", "oci"), ("H60", "H95", "nemoci ucha", "usi"),
                ("I00", "I99", "nemoci srdce a cév", "srdce"), ("J00", "J99", "nemoci dýchací soustavy", "plice"), ("K00", "K93", "nemoci trávicí soustavy", "traveni"),
                ("L00", "L99", "nemoci kůže", "kuze"), ("M00", "M99", "nemoci svalů, kostí a kloubů", "pohyb"),
                ("N00", "N99", "nemoci močové a pohlavní soustavy", "mocove"), ("O00", "O99", "těhotenství a porod", "ostatni"),
                ("P00", "P96", "stavy z doby kolem porodu", "ostatni"), ("Q00", "Q99", "vrozené vady", "ostatni"),
                ("R00", "R99", "příznaky a nálezy jinde nezařazené", "ostatni"), ("S00", "T98", "úrazy a otravy", "urazy"),
                ("V01", "Y98", "vnější příčiny", "urazy"), ("Z00", "Z99", "faktory ovlivňující zdraví", "ostatni")]   # struktura MKN-10 (WHO ICD-10)


def mkn_kapitola(kod):
    k = re.sub(r"[^A-Z0-9]", "", str(kod or "").upper())[:3]
    return next(((n, o) for a, b, n, o in MKN_KAPITOLY if len(k) == 3 and a <= k <= b), None)


def mkn_chip(kod):
    """Kód MKN-10 s vysvětlivkou (kapitola) a odkazem do slovníčku."""
    kap = mkn_kapitola(kod)
    tip = f'Kód diagnózy podle MKN-10 (mezinárodní klasifikace nemocí){" – " + kod[0].upper() + ": " + kap[0] if kap else ""}. Používají ho lékaři a pojišťovny.'
    return f'<a class="term mkn" href="slovnik.html#mkn" data-tip="{e(tip)}">{e(kod)}</a>'   # drobný šedý kód, ne štítek (pro laika vedlejší)


def tecky(g):
    """Tečky síly důkazu s vysvětlivkou po najetí / klepnutí."""
    return f'<span class="term" tabindex="0" data-tip="Síla důkazu: {GRADE_TIP[g]}" aria-label="Síla důkazu: {GRADE_TIP[g]}">{GRADE[g]}</span>' if g in GRADE else ""
TYP_ZPRAVY = {"ambulantni": "ambulantní zpráva", "emg": "EMG vyšetření", "laborator": "laboratorní výsledky", "zobrazovaci": "zobrazovací vyšetření (RTG, MRI…)",
              "propousteci": "propouštěcí zpráva", "vypis_pojistovny": "výpis z pojišťovny", "vypis": "výpis z dokumentace", "jine": "jiné"}
# zkrácené verdikty z dat → srozumitelný text štítku (laik nepozná, co je „podle ryb“)
VERDIKT_T = {"podle ryb": "podle toho, kolik jíte ryb", "v zimě nízká dávka": "jen v zimě, nízká dávka"}
VERDIKT = {"ponechat": "ok", "v zimě nízká dávka": "neutral", "podle ryb": "neutral", "zvážit": "warn", "zvážit vysazení": "warn", "k zvážení": "warn", "příště nízká dávka": "neutral", "neškodí": "neutral"}
# horní bezpečné hranice EFSA pro dospělé (zdroj: zdroje.json efsa_*); (klíčové slovo v názvu látky, hranice, jednotka, popis)
# Horní hranice pro dospělé: EFSA, Overview on Tolerable Upper Intake Levels, verze 11 (srpen 2025) – UL; železo a mangan
# nemají UL, jen „bezpečný příjem“ (safe level, tabulka 2). EPA/DHA UL nemají – 1,8 g a 1 g jsou dávky z doplňků, které
# podle EFSA 2012 (doi 10.2903/j.efsa.2012.2815) nevzbuzují obavy. Hledá se podřetězec v názvu látky (první shoda vyhrává).
UL = [("epa", 1800, "mg", "EPA samotná 1,8 g – bez obav podle EFSA, UL nestanoven"),
      ("dha", 1000, "mg", "DHA samotná 1 g – bez obav podle EFSA, UL nestanoven"), ("hořčík", 250, "mg", "z doplňků 250 mg"),
      ("magnesium", 250, "mg", "z doplňků 250 mg"),
      ("b6", 12, "mg", "12 mg"), ("pyridoxin", 12, "mg", "12 mg"), ("folát", 1000, "µg", "syntetický folát 1000 µg"),
      ("vitamin e", 300, "mg", "300 mg"), ("vitamin d", 100, "µg", "100 µg = 4000 IU"),
      ("vitamin a", 3000, "µg", "3000 µg – jen retinol, ne beta-karoten"), ("retinol", 3000, "µg", "3000 µg"),
      ("zinek", 25, "mg", "25 mg"), ("zinc", 25, "mg", "25 mg"), ("selen", 255, "µg", "255 µg"),
      ("jód", 600, "µg", "600 µg"), ("iodine", 600, "µg", "600 µg"), ("měď", 5, "mg", "5 mg"), ("copper", 5, "mg", "5 mg"),
      ("vápník", 2500, "mg", "2500 mg celkem i se stravou"), ("calcium", 2500, "mg", "2500 mg celkem i se stravou"),
      ("molybden", 0.6, "mg", "0,6 mg"), ("nikotinamid", 900, "mg", "900 mg"), ("nicotinamide", 900, "mg", "900 mg"),
      ("kyselina nikotinová", 10, "mg", "10 mg"), ("nicotinic acid", 10, "mg", "10 mg"),
      ("železo", 40, "mg", "bezpečný příjem 40 mg"), ("iron", 40, "mg", "bezpečný příjem 40 mg"),
      ("mangan", 8, "mg", "bezpečný příjem 8 mg")]
UL.append(("folate", 1000, "µg", "syntetický folát 1000 µg"))
UL_BEZ = {"vitamin a": ("karoten", "carotene")}   # beta-karoten nemá UL – „vitamin A (beta-karoten)“ nepočítat
UL_ASCII = {"hořčík": "magnesium", "folát": "folate", "zinek": "zinc", "jód": "iodine", "měď": "copper", "vápník": "calcium",
            "kyselina nikotinová": "nicotinic acid", "železo": "iron"}   # obecný název bez diakritiky (preklad.py: anonymní stavba)


def tlak_kat(hodnota):
    """Kategorie krevního tlaku podle ESC 2024 (PMID 39210715): pod 120/70 nezvýšený, 120–139/70–89 zvýšený, od 140/90
    hypertenze; od 180/110 „velmi vysoký“ – web místo simulace ukáže, ať změří znovu a trvá-li, ozve se lékaři ještě dnes
    (reference/bezpecnost.md). Vrací (stav, popis) nebo None, když hodnotu nejde přečíst. Jedno měření diagnózu neurčuje."""
    m = re.match(r"\s*(\d{2,3})\s*/\s*(\d{2,3})", str(hodnota or ""))
    if not m:
        return None
    s, d = int(m.group(1)), int(m.group(2))
    return ("bad", "velmi vysoký") if s >= 180 or d >= 110 else ("bad", "vysoký tlak") if s >= 140 or d >= 90 else ("warn", "zvýšený") if s >= 120 or d >= 70 else ("ok", "v pořádku")


# léky na ředění krve (antikoagulancia a protidestičkové léky; účinná látka nebo název) – karta pacienta, hlídání feritinu
VKA = ("warfarin", "acenokumarol", "acenocoumarol", "fenprokumon", "phenprocoumon", "marcumar", "falithrom", "coumadin")
RED_KRVE = VKA + ("apixaban", "rivaroxaban", "dabigatran", "edoxaban", "enoxaparin",
            "nadroparin", "dalteparin", "fondaparinux", "heparin", "klopidogrel", "clopidogrel", "tikagrelor", "ticagrelor", "prasugrel")


def je_na_redeni(x):
    """Lék (ne doplněk) na ředění krve?"""
    return x.get("typ") != "doplnek" and any(s in ((x.get("ucinna_latka") or "") + " " + (x.get("nazev") or "")).lower() for s in RED_KRVE)


# léky, které při dlouhodobém užívání oslabují kosti (kmeny účinné látky / názvu) → poznámka v okně léku, reference/kosti.md
KOSTI_LEKY = (
    (("prednison", "prednisolon", "methylprednisolon", "dexamethason", "dexamethazon", "hydrokortison", "betamethason",
      "prednisone", "prednisolone", "methylprednisolone", "dexamethasone", "hydrocortisone", "betamethasone"),
     "Kortikoidy v tabletách užívané 3 měsíce a déle oslabují kosti. Zeptejte se lékaře, jestli nepotřebujete ochranu kostí "
     "(vápník, vitamin D, případně lék) a změření hustoty kostí.", "acr_glukokortikoidy_2022"),
    (("prazol",),
     "Dlouhodobé užívání (rok a déle, hlavně ve vyšších dávkách) je spojené s vyšším rizikem zlomenin. "
     "Při kontrole se zeptejte, jestli lék stále potřebujete.", "mhra_ppi_zlomeniny_2012"),
    (("medroxyprogesteron", "medroxyprogesterone"),
     "Injekční antikoncepce snižuje hustotu kostí. Proberte s lékařem, jak dlouho ji používat.", "weaver_kostni_hmota_2016"),
    (("fenytoin", "phenytoin", "karbamazepin", "carbamazepin", "primidon", "valpro", "fenobarbital", "phenobarbital"),
     "Dlouhodobé užívání tohoto léku na epilepsii může oslabovat kosti. Zeptejte se lékaře, jestli nepotřebujete vitamin D.",
     "mhra_antiepileptika_kosti_2009"),
)
# léky zvyšující riziko pádu (STOPPFall: benzodiazepiny, „Z“ léky na spaní, antipsychotika, antidepresiva, opioidy – výběr) – upozornění od 65 let
PADY_LEKY = ("diazepam", "alprazolam", "bromazepam", "klonazepam", "clonazepam", "lorazepam", "oxazepam", "midazolam",
             "zolpidem", "zopiklon", "zopiclone", "quetiapin", "haloperidol", "risperidon", "olanzapin", "tiaprid",
             "amitriptylin", "mirtazapin", "trazodon", "sertralin", "citalopram", "escitalopram", "paroxetin",
             "tramadol", "oxykodon", "oxycodone", "morfin", "morphine", "fentanyl", "kodein", "codeine")


def lek_kosti(x, vek=None):
    """Poznámky k lékům na předpis: oslabení kostí (každý věk), riziko pádu (od 65 let). → [(text, id zdroje)]"""
    if x.get("typ") == "doplnek":
        return []
    t = ((x.get("ucinna_latka") or "") + " " + (x.get("nazev") or "")).lower()
    out = [(txt, z) for kmeny, txt, z in KOSTI_LEKY if any(k in t for k in kmeny)]
    if vek and vek >= 65 and any(k in t for k in PADY_LEKY):
        out.append(("Tento lék může způsobit ospalost nebo závratě a zvyšuje riziko pádu. Upadli jste letos nebo se cítíte "
                     "nejistě při chůzi? Řekněte to lékaři – sám lék ale nevysazujte.", "pady_wgfp_2022"))
    return out


# rizikové kombinace léků a doplňků – pojistka nezávislá na ruční revizi (ověřeno 2026-12-15, reference/bezpecnost.md)
# (kmeny skupiny A, kmeny skupiny B, text pro laika, id zdroje); shoda = podřetězec v „účinná látka + název“ (malými)
_ANTIKOAG = VKA + ("apixaban", "eliquis", "rivaroxaban", "xarelto", "dabigatran", "pradaxa", "edoxaban", "lixiana")
_NSAID = ("ibuprofen", "nurofen", "ibalgin", "brufen", "naproxen", "diklofenak", "diclofenac", "voltaren", "dolmina", "dolormin", "ketoprofen",
          "nimesulid", "aulin", "meloxikam", "meloxicam", "aceklofenak", "aceclofenac", "etorikoxib", "etoricoxib", "celekoxib",
          "celecoxib", "indometacin", "dexketoprofen", "acetylsalicyl", "aspirin", "anopyrin", "godasal")
_NSAID_BOLEST = tuple(k for k in _NSAID if k not in ("acetylsalicyl", "aspirin", "anopyrin", "godasal"))   # bez malé dávky aspirinu
_RAS = ("pril", "sartan")   # ACE inhibitory (ramipril, perindopril …) a sartany (telmisartan …)
_DIURET = ("furosemid", "hydrochlorothiazid", "indapamid", "chlortalidon", "torasemid", "spironolakton", "eplerenon")
_TREZALKA = ("třezalk", "trezalk", "hypericum", "st. john", "st john")
RIZIKOVE_KOMBINACE = (
    (("warfarin",), ("ginkgo", "jinan"), "Warfarin + ginkgo: vyšší riziko krvácení. Ginkgo nebrat bez souhlasu lékaře.", "nccih_ginkgo"),
    (_ANTIKOAG, _TREZALKA, "Lék na ředění krve + třezalka: třezalka oslabuje jeho účinek (vyšší riziko sraženiny). Nebrat bez lékaře.", "nccih_trezalka"),
    (_ANTIKOAG, _NSAID, "Lék na ředění krve + lék proti bolesti typu ibuprofen nebo aspirin: vyšší riziko krvácení. "
     "Pokud vám obojí předepsal lékař záměrně, je to v pořádku; jinak se na bolest zeptejte lékaře nebo v lékárně (bývá vhodnější paracetamol).", "medlineplus_warfarin"),
    (("warfarin",), ("paracetamol", "paralen", "panadol"), "Warfarin + paracetamol: pokud paracetamol berete 2 g denně a víc několik dní po sobě, "
     "řekněte to lékaři – za 3–5 dní je dobré zkontrolovat INR.", "lopes_paracetamol_warfarin_2011"),
    (_RAS, ("draslík", "draslik", "kalium", "potassium", "spironolakton", "spironolacton", "eplerenon"),
     "Lék na tlak (ACE inhibitor nebo sartan) + draslík nebo spironolakton: riziko vysokého draslíku. Lékař má draslík a ledviny pravidelně kontrolovat; "
     "náhražky soli s draslíkem jen po dohodě.", "mhra_spironolakton_2016"),
    (("levothyrox", "euthyrox", "letrox"), ("vápník", "vapnik", "calcium", "kalcium", "železo", "zelezo", "ferr", "fumar"),
     "Hormon štítné žlázy + vápník nebo železo: brát s odstupem aspoň 4 hodiny, jinak se hormon hůř vstřebá.", "medlineplus_levothyroxin"),
    (_TREZALKA, ("sertralin", "citalopram", "escitalopram", "paroxetin", "fluoxetin", "venlafaxin", "duloxetin", "mirtazapin",
                 "trazodon", "vortioxetin", "bupropion"),
     "Třezalka + antidepresivum: může vyvolat vážné nežádoucí účinky. Třezalku nebrat bez lékaře.", "nccih_trezalka"),
    (_TREZALKA, ("antikoncep", "ethinylestradiol", "levonorgestrel", "desogestrel", "drospirenon", "dienogest", "gestoden", "norgestimat"),
     "Třezalka + hormonální antikoncepce: třezalka snižuje její spolehlivost.", "nccih_trezalka"),
    (("metotrexat", "methotrexat"), _NSAID, "Metotrexát + lék proti bolesti typu ibuprofen: riziko pro ledviny a toxicity metotrexátu. "
     "Jen po dohodě se specialistou (nízká dávka aspirinu na srdce se obvykle může ponechat).", "sps_metotrexat_2025"),
)


def rizikove_kombinace(uziva):
    """Nalezené rizikové kombinace mezi užívanými přípravky → [(text, id zdroje, název A, název B)]; plus „trojkombinace“
    lék na tlak (ACEi/sartan) + diuretikum + NSAID (riziko pro ledviny)."""
    def txt(x):
        return ((x.get("ucinna_latka") or "") + " " + (x.get("nazev") or "")).lower()

    def nazev(x):
        return (x.get("nazev") or "").split("(")[0].strip()

    def najdi(kmeny, krome=None):
        return next((x for x in uziva if x is not krome and any(k in txt(x) for k in kmeny)), None)

    out = []
    for a, b, text, zdroj in RIZIKOVE_KOMBINACE:
        xa = najdi(a)
        xb = najdi(b, xa) if xa else None
        if xa and xb:
            out.append((text, zdroj, nazev(xa), nazev(xb)))
    ras, diu = najdi(_RAS), najdi(_DIURET)
    nsaid = najdi(_NSAID_BOLEST)
    if ras and diu and nsaid and diu is not ras:
        out.append(("Lék na tlak + lék na odvodnění + lék proti bolesti typu ibuprofen: tato trojice zvyšuje riziko poškození ledvin, "
                    "hlavně v prvním měsíci. Proberte s lékařem; při horečce, zvracení nebo průjmu pijte a ozvěte se.",
                    "medsafe_triple_whammy_2013", nazev(ras), nazev(nsaid)))
    return out


# kritické laboratorní hodnoty (RCPath G158 v2, 2026 – laboratoř je hlásí lékaři hned telefonem); dospělí
# (regex názvu, regex vylučující název, povolené jednotky – podřetězce, None = jakákoli; dolní mez ≤; horní mez ≥; laický název)
KRITICKE_LAB = (
    (r"draslík|draslik|kalium|potassium|^s?-?k\+?$", None, ("mmol",), 2.5, 6.5, "draslík"),
    (r"sodík|sodik|natrium|sodium|^s?-?na\+?$", None, ("mmol",), 120, 160, "sodík"),
    (r"glukóz|glukoz|glukos|glykém|glykem|glucose|blutzucker", r"moč|moc|urin|harn", ("mmol",), 2.5, 25, "cukr v krvi (glukóza)"),
    (r"glukóz|glukoz|glukos|glykém|glykem|glucose|blutzucker", r"moč|moc|urin|harn", ("mg/d",), 45, 450, "cukr v krvi (glukóza)"),
    (r"kreatinin|creatinin", r"moč|moc|urin|harn|clearance|clear", ("µmol", "μmol", "umol"), None, 354, "kreatinin (ledviny)"),
    (r"kreatinin|creatinin", r"moč|moc|urin|harn|clearance|clear", ("mg/d",), None, 4.0, "kreatinin (ledviny)"),
    (r"hemoglobin|hämoglobin|haemoglobin|^hb$|^hgb$", r"glyk|a1c|moč|moc|urin|harn", ("g/l",), 70, 190, "hemoglobin"),
    (r"hemoglobin|hämoglobin|haemoglobin|^hb$|^hgb$", r"glyk|a1c|moč|moc|urin|harn", ("g/d",), 7.0, 19.0, "hemoglobin"),
    (r"trombocyt|thrombozyt|platelet|^plt$", None, None, 30, None, "krevní destičky"),
    (r"neutrofil|neutrophil", r"%|rel", ("10", "g/l", "/nl", "tsd", "gpt"), 0.5, None, "neutrofily"),
    (r"vápník|vapnik|kalcium|kalzium|calcium|^s?-?ca$", r"ioniz|moč|moc|urin|harn", ("mmol",), 1.5, 3.5, "vápník"),
    (r"vápník|vapnik|kalcium|kalzium|calcium|^s?-?ca$", r"ioniz|moč|moc|urin|harn", ("mg/d",), 6.0, 14.0, "vápník"),
)


def lab_kriticke(zaznamy, na_redeni=False, dni=30):
    """Poslední výsledky v kritickém pásmu za posledních `dni` dní → [(laický název, záznam)]. ALT/AST ≥ 15× horní mez,
    INR > 5 jen u ředění krve. Starší výsledky se nehlásí (lékař o nich v té době věděl)."""
    posl = {}
    for r in zaznamy:
        if not isinstance(r.get("hodnota"), (int, float)):
            continue
        try:
            if (DNES - dt.date.fromisoformat(str(r.get("datum"))[:10])).days > dni:
                continue
        except ValueError:
            continue
        k = (r.get("parametr") or "").strip().lower()
        if k not in posl or (r.get("datum") or "") > (posl[k].get("datum") or ""):
            posl[k] = r
    out = []
    for k, r in posl.items():
        h, j = r["hodnota"], (r.get("jednotka") or "").lower()
        kb = bez_diakritiky(k)   # i bez diakritiky: slovenské „hemoglobín, kreatinín, kálium, vápnik“ (každý tvar zvlášť – vzory s ^…$)
        for rx, ne, jedn, lo, hi, nazev in KRITICKE_LAB:
            if (re.search(rx, k) or re.search(rx, kb)) and not (ne and (re.search(ne, k + " " + j) or re.search(ne, kb + " " + j))) and (jedn is None or any(x in j for x in jedn)):
                if (lo is not None and h <= lo) or (hi is not None and h >= hi):
                    out.append((nazev, r))
                break
        else:
            if re.search(r"^(s?-?)?(alt|ast|alat|asat)\b", k) and isinstance(r.get("ref_do"), (int, float)) and r["ref_do"] > 0 \
                    and h >= 15 * r["ref_do"]:
                out.append(("jaterní test " + r["parametr"], r))
            elif k == "inr" and na_redeni and h > 5:
                out.append(("INR (srážlivost krve)", r))
    return out


def koureni_stav(hodnota):
    """Text o kouření z profilu → "nekouri" / "byvaly" / "kouri" / None (nejde poznat)."""
    s = str(hodnota or "").lower()
    if not s:
        return None
    if any(x in s for x in ("bývalý", "bývalá", "dříve", "přestal", "prestal", "predtým", "former", "ex-smok", "quit", "ex-rauch", "ehemal", "früher", "aufgehört")):
        return "byvaly"
    if any(x in s for x in ("nekou", "nefajč", "nikdy", "never", "non-smok", "nonsmok", "nichtrauch", "nie geraucht")) or s in ("ne", "no", "nein"):
        return "nekouri"
    if any(x in s for x in ("kou", "kuř", "fajč", "smok", "cigaret", "vape", "rauch", "zigarett")) or s in ("ano", "yes", "ja"):
        return "kouri"
    return None


def ul_pro(latka, jednotka=None):
    """Horní hranice EFSA pro látku (podřetězec názvu, první shoda), nebo None; jednotka None = jakákoli."""
    lt = str(latka or "").lower()
    return next((u for u in UL if u[0] in lt and (jednotka is None or u[2] == jednotka)
                 and not any(b in lt for b in UL_BEZ.get(u[0], ()))), None)


def uvnitr(cesta, slozka):
    """Leží soubor uvnitř složky (i po vyřešení „..“ a odkazů)? Jinak se originál zprávy do webu nekopíruje."""
    c, s = (os.path.normcase(os.path.realpath(x)) for x in (cesta, slozka))
    try:
        return os.path.commonpath([c, s]) == s
    except ValueError:   # jiný disk (Windows)
        return False


def na_jednotku_ul(latka, mnozstvi, jednotka):
    """Vitamin D v IU → µg (1 µg = 40 IU, NIH ODS), aby šel porovnat s hranicí EFSA; jiné látky beze změny → (množství, jednotka)."""
    if str(jednotka or "").upper() == "IU" and "vitamin d" in str(latka or "").lower():
        return mnozstvi / 40, "µg"
    return mnozstvi, jednotka
BARVY_ODD = 8   # počet barev oddělení v CSS (--c0 … --c7)

IKONY = {
    # čárové ikony módů her (místo emoji – Fluent: jeden styl ikon)
    "target": "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18z M12 7.5a4.5 4.5 0 1 0 0 9a4.5 4.5 0 1 0 0-9z M12 11.5a.5.5 0 1 0 0 1a.5.5 0 1 0 0-1z",
    "sort": "M4 6h6 M4 12h10 M4 18h16",
    "slider": "M4 7h16 M4 17h16 M9 4v6 M15 14v6",
    "list": "M9 6h11 M9 12h11 M9 18h11 M4.5 6h.01 M4.5 12h.01 M4.5 18h.01",
    "game": "M7 7h10a5 5 0 0 1 5 5v1a4 4 0 0 1-7.2 2.4L14 15h-4l-.8.4A4 4 0 0 1 2 13v-1a5 5 0 0 1 5-5z M6 11h4 M8 9v4 M15.5 10.5h.01 M17.5 12.5h.01",
    "swap": "M4 8h15 M15 4l4 4-4 4 M20 16H5 M9 12l-4 4 4 4",
    "home": "M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z",
    "file": "M7 3h7l5 5v13H7z M14 3v5h5 M10 13h6 M10 17h6",
    "lab": "M9 3h6 M10 3v6l-5 9a2 2 0 0 0 2 3h10a2 2 0 0 0 2-3l-5-9V3 M7.5 15h9",
    "pill": "M10.5 3.5a5 5 0 0 1 7 7l-7 7a5 5 0 0 1-7-7z M7 10l7 7",
    "cal": "M4 6h16v14H4z M4 10h16 M8 3v4 M16 3v4",
    "family": "M8 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6z M16 11a3 3 0 1 0 0-6 3 3 0 0 0 0 6z M2.5 20c0-3 2.5-5.5 5.5-5.5s5.5 2.5 5.5 5.5 M14 15.2c.6-.5 1.3-.7 2-.7 3 0 5.5 2.5 5.5 5.5",
    "steth": "M5 4v6a5 5 0 0 0 10 0V4 M10 15v2a4 4 0 0 0 8 0v-3 M18 14a2 2 0 1 0 0-4 2 2 0 0 0 0 4",
    "book": "M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z M4 21V5 M8 7h7",
    "slovnik": "M3 6h5.5A3.5 3.5 0 0 1 12 9.5V20a2.5 2.5 0 0 0-2.5-2.5H3z M21 6h-5.5A3.5 3.5 0 0 0 12 9.5V20a2.5 2.5 0 0 1 2.5-2.5H21z",
    "card": "M3 6h18v12H3z M7 10h4 M7 14h6 M15 10h2",
    "clip": "M9 3h6v3H9z M7 4.5H5V21h14V4.5h-2 M8.5 12l2 2 4-4 M8.5 17h7",
    "search": "M11 4a7 7 0 1 1 0 14 7 7 0 0 1 0-14z M20 20l-4-4",
    "doc": "M6 3h9l4 4v14H6z M9 12h7 M9 16h5",
    "gear": "M12 9a3 3 0 1 1 0 6 3 3 0 0 1 0-6z M19 12a7 7 0 0 0-.1-1.2l2-1.6-2-3.4-2.4 1a7 7 0 0 0-2-1.2L14 3h-4l-.5 2.6a7 7 0 0 0-2 1.2l-2.4-1-2 3.4 2 1.6A7 7 0 0 0 5 12a7 7 0 0 0 .1 1.2l-2 1.6 2 3.4 2.4-1a7 7 0 0 0 2 1.2L10 21h4l.5-2.6a7 7 0 0 0 2-1.2l2.4 1 2-3.4-2-1.6A7 7 0 0 0 19 12z",
    "sun": "M12 8a4 4 0 1 1 0 8 4 4 0 0 1 0-8z M12 2v2 M12 20v2 M4.9 4.9l1.4 1.4 M17.7 17.7l1.4 1.4 M2 12h2 M20 12h2 M4.9 19.1l1.4-1.4 M17.7 6.3l1.4-1.4",
    "moon": "M20 14.5A8 8 0 1 1 9.5 4a6.5 6.5 0 0 0 10.5 10.5z",
    "monitor": "M3 5h18v11H3z M8 20h8 M12 16v4",
    "phone": "M8 3h8a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2z M11 18h2",
    "shield": "M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z M9 12l2 2 4-4",
    "info": "M12 3a9 9 0 1 1 0 18 9 9 0 0 1 0-18z M12 11v5 M12 8h.01",
    "home2": "M8 4a4 4 0 1 1 0 8 4 4 0 0 1 0-8z M2 21v-1a6 6 0 0 1 12 0v1 M17 11v6 M14 14h6",
    "grid": "M4 4h7v7H4z M13 4h7v7h-7z M4 13h7v7H4z M13 13h7v7h-7z",
    "menu": "M4 7h16 M4 12h16 M4 17h16",
    "body": "M12 2.5a2.5 2.5 0 1 1 0 5 2.5 2.5 0 0 1 0-5z M5 10l7 1 7-1 M12 11v4 M8.5 21l3.5-6 3.5 6",
    "chat": "M4 5h16v11H9l-5 4z M8 9h8 M8 12h5",
    "logout": "M14 4h5v16h-5 M10 8l-4 4 4 4 M6 12h10",
    "food": "M7 3v8 M5 3v4a2 2 0 0 0 4 0V3 M7 11v10 M16 3c-2 0-3 2-3 6s1 5 3 5 M16 3v18",
    "verify": "M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6z M8.5 12l2.5 2.5 4.5-5",
    "news": "M4 5h13v14H6a2 2 0 0 1-2-2z M17 9h3v8a2 2 0 0 1-2 2 M7 9h7 M7 13h7 M7 16h4",
    "history": "M3.5 12a8.5 8.5 0 1 0 2.5-6 M3.5 4v4h4 M12 7.5V12l3 2",
    "help": "M12 3a9 9 0 1 1 0 18 9 9 0 0 1 0-18z M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .8-1 1.5v.7 M12 17h.01",
    "heart": "M12 20s-7-4.5-7-10a4 4 0 0 1 7-2.6A4 4 0 0 1 19 10c0 5.5-7 10-7 10z",
    "pulse": "M3 12h4l2.5-6 5 12 2.5-6h4",
    "rec": "M9 18h6 M10 21h4 M12 3a6 6 0 0 0-4 10.5c.7.7 1 1.5 1 2.5h6c0-1 .3-1.8 1-2.5A6 6 0 0 0 12 3z",
    "vax": "M17 3l4 4 M19 5l-3 3 M16 8l-9 9H4v-3l9-9z M11 7l6 6 M9 12l2 2 M4 20l-1 1",
    "drop": "M12 3c3.2 4 6 7.4 6 11a6 6 0 0 1-12 0c0-3.6 2.8-7 6-11z",
    "glass": "M7 3h10l-.8 6.5a4.2 4.2 0 0 1-8.4 0z M12 13.5V21 M8 21h8",
    "cup": "M6 8h12l-1.3 11.2a2 2 0 0 1-2 1.8H9.3a2 2 0 0 1-2-1.8z M12 8l1.5-5H17 M6.6 13h10.8",
    "steps": "M8 3c1.6 0 2.5 2 2.5 4.6S9.4 12 8 12 5.5 10.1 5.5 7.6 6.4 3 8 3z M5.7 14.5h4.6v1.8a2.3 2.3 0 0 1-4.6 0z M16 7c1.6 0 2.5 2 2.5 4.6S17.4 16 16 16s-2.5-1.9-2.5-4.4S14.4 7 16 7z M13.7 18.5h4.6v.2a2.3 2.3 0 0 1-4.6 0z",
    "spark": "M10 3l1.9 5.1L17 10l-5.1 1.9L10 17l-1.9-5.1L3 10l5.1-1.9z M18 14l.9 2.1L21 17l-2.1.9L18 20l-.9-2.1L15 17l2.1-.9z",
    "dumbbell": "M6.5 7v10 M3.5 9.5v5 M17.5 7v10 M20.5 9.5v5 M6.5 12h11",
    "swap": "M4 8h13 M14 5l3 3-3 3 M20 16H7 M10 13l-3 3 3 3",
    "plate": "M12 4a8 8 0 1 1 0 16 8 8 0 0 1 0-16z M12 8a4 4 0 1 1 0 8 4 4 0 0 1 0-8z",
}
NAV_SKUPINY = [   # hlavní menu (nadpis skupiny, položky (url, název, ikona)) – skupiny podle toho, co člověk chce udělat
    ("Jak na tom jsem", [("index.html", "Přehled", "home"), ("telo.html", "Tělo a kondice", "body"), ("laborator.html", "Laboratoř", "lab"),
                         ("mapa.html", "Diagnózy", "steth"), ("rizika.html", "Zdravotní rizika", "shield")]),
    ("Co mám dělat", [("plan.html", "Plán", "cal"), ("doporuceni.html", "Doporučení", "rec"), ("prevence.html", "Očkování a prevence", "vax"),
                      ("pripady.html", "Potíže a příznaky", "chat"), ("jidelnicek.html", "Strava", "food")]),
    ("Léky a lékaři", [("leky.html", "Léky a doplňky", "pill"), ("zpravy.html", "Zprávy", "file"), ("lekari.html", "Lékaři", "home2"),
                       ("navsteva.html", "Na návštěvu lékaře", "clip"), ("karta.html", "Karta pacienta", "card")]),
    ("Učím se", [("simulace.html", "Simulace", "spark"), ("hry.html", "Hry", "game"), ("vyzkum.html", "Z výzkumu", "news")]),
]
NAV_PSYCHIKA = "Jak na tom jsem"   # skupina, kam se při web_psychika přidá Psychická pohoda
NAV_PATA = [("slovnik.html", "Slovníček", "slovnik"), ("zdroje.html", "Zdroje", "book")]   # ikony v patičce menu (před nápovědou a nastavením)
NAV_IKONY = [("jak.html", "Jak to funguje", "help"), ("nastaveni.html", "Nastavení", "gear"), ("/cdn-cgi/access/logout", "Odhlásit", "logout")]   # ikony v patičce menu
NAV_VSE = NAV_SKUPINY + [("Další", NAV_PATA + NAV_IKONY)]   # stránka „Menu“ v telefonu
NAV = [p for _, ps in NAV_VSE for p in ps]
NAV_KRATCE = {"karta.html": "Karta"}   # kratší popisek do spodní lišty (dlouhý by se na úzkém telefonu zalomil)
NAV_MOBIL = [next((u, NAV_KRATCE.get(u, t), i) for u, t, i in NAV if u == m) for m in ("index.html", "plan.html", "zpravy.html", "hry.html")] + [("vice.html", "Menu", "menu")]   # spodní lišta (Fluent: nejvýš 5 položek): nejčastější cíle + Hry (vracejí uživatele do appky); „Menu“ = celé menu
SLOVNIK, _SLOV_RE, _SLOV_MAP = [], None, {}
ZDROJ_URL = "https://github.com/MiroTheNut/evido-health-skill"   # odkud skill je – patička každé stránky (licence MIT: zachovat autorství)
VERZE = ""             # verze skillu z CHANGELOG.md – nastaví build()
PODTITUL = {"cs": "Moje zdraví", "sk": "Moje zdravie", "en": "My health", "de": "Meine Gesundheit", "pl": "Moje zdrowie",
            "fr": "Ma santé", "es": "Mi salud", "it": "La mia salute", "hu": "Az egészségem", "uk": "Моє здоров’я"}
PODTITUL_PROFIL = None   # profil `nazev_aplikace` – pro jazyk, který PODTITUL nezná (vyplní Claude); nastaví build()
JAZYK_UZIVATELE = "cs"   # jazyk z profilu; rozhraní (JAZYK) je v něm jen s hotovým překladem – nastaví build()


def podtitul_aplikace():
    """Podtitulek loga („Moje zdraví“) vždy v jazyce uživatele – i když rozhraní přeložené není."""
    return PODTITUL_PROFIL or PODTITUL.get(JAZYK_UZIVATELE) or PODTITUL["cs"]


JAZYK = "cs"           # jazyk rozhraní (profil jazyk); jiný než cs → překlad podle web_assets/preklady/<jazyk>.json
BEZ_OSOBNIHO = False   # preklad.py (anonymní stavba): nenačítat osobní slovníček
VYNUCENY_JAZYK = None  # pro testy (preklad.py): přebije profil
PRIMARNI_JAZYK = ALT_JAZYK = None   # web.py build staví i druhý jazyk do dist/<alt>/ (přepínač v Nastavení)
ZKUSEBNI = os.environ.get("EVIDO_ZKUSEBNI") == "1"   # zkušební části webu (hra Pod nůž!) jen pro vývoj
CISLA = {}             # tísňová čísla podle země uživatele (profil tisnova_cisla) – nastaví build()
def tel(c):
    """Tísňové číslo jako odkaz k vytočení (na mobilu jedním klepnutím)."""
    c = str(c or "")
    return f'<a class="tel" href="tel:{e(re.sub(r"[^0-9+]", "", c))}">{e(c)}</a>' if c else ""
ZEME = "CZ"            # země uživatele (profil zeme, ISO 3166-1) – nastaví build()
# tísňová čísla (CISLA_ZEME) a skupiny zemí pro SCORE2 (ESC_REGION) jsou ve spolecne.py – používá je i kontrola.py


def krize_veta():
    """Krizová linka do věty; neznámá země bez zapsané linky → výzva, ať ji Claude doplní."""
    if CISLA.get("krize"):
        return f'{tel(CISLA["krize"])}' + (f' ({e(CISLA["krize_nazev"])})' if CISLA.get("krize_nazev") else "")
    return "linku pro vaši zemi doplní Claude – napište mu „doplň krizovou linku“"


# lhůta „kdy k lékaři“ v textu potíže: „Trvá-li déle než 3 týdny“ → 21 dní
_CISLOVKY = {"jeden": 1, "jedna": 1, "jeden a půl": 1.5, "dva": 2, "dvě": 2, "tři": 3, "čtyři": 4, "pět": 5, "šest": 6, "sedm": 7,
             "deset": 10, "čtrnáct": 14, "eine": 1, "einen": 1, "einer": 1, "zwei": 2, "drei": 3, "vier": 4, "fünf": 5, "sechs": 6,
             "sieben": 7, "zehn": 10, "vierzehn": 14,
             "jedna a pol": 1.5, "tri": 3, "štyri": 4, "päť": 5, "šesť": 6, "sedem": 7, "desať": 10, "štrnásť": 14, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "ten": 10}


def lhuta_dni(text):
    """Počet dní z věty „déle než N dní / týdnů / měsíců“ (i anglicky „longer than N weeks“); None, když tam lhůta není."""
    m = re.search(r"(?:déle než|víc než|více než|přes|dlhšie ako|dlhšie než|viac ako|viac než|longer than|more than|over|länger als|mehr als|über)\s+(\d+(?:[,.]\d+)?|" + "|".join(sorted(_CISLOVKY, key=len, reverse=True))
                  + r")\s*(dn|den|deň|dní|day|týd|týž|week|měs|mesia|month|tag|woche|monat)", str(text or ""), re.I)
    if not m:
        return None
    n = _CISLOVKY.get(m.group(1).lower()) or float(m.group(1).replace(",", "."))
    return round(n * {"dn": 1, "den": 1, "deň": 1, "dní": 1, "day": 1, "tag": 1, "týd": 7, "týž": 7, "week": 7, "woche": 7, "měs": 30, "mesia": 30, "month": 30, "monat": 30}[m.group(2).lower()])


def pripad_po_lhute(p, dnes=None):
    """Otevřená potíž, se kterou je čas k lékaři: trvá déle než lhůta z kdy_k_lekari, nebo prošel termín prehodnotit_do
    → krátká věta důvodu; jinak None. Stejné na stránce Potíže, Přehledu, v Plánu a na listu Na návštěvu."""
    dnes = dnes or DNES
    if p.get("stav") in ("uzavreny", "u_lekare"):   # u lékaře už je – lhůta „kdy k lékaři“ je splněná
        return None
    try:
        trvani = (dnes - dt.date.fromisoformat(str(p.get("od"))[:10])).days if p.get("od") and len(str(p["od"])) >= 10 else None
    except ValueError:
        trvani = None
    lh = lhuta_dni(p.get("kdy_k_lekari"))
    if lh and trvani is not None and trvani > lh:
        return f"trvá {trvani} dní – déle, než je lhůta pro návštěvu lékaře ({lh} dní)"
    ph = str(p.get("prehodnotit_do") or "")
    if len(ph) >= 10 and ph[:10] < dnes.isoformat():
        return f"termín, do kdy se to mělo zlepšit ({datum(ph)}), prošel"
    return None
PSYCHIKA_WEB = False   # profil web_psychika = true → výsledky dotazníků a položka v menu
ONLINE = None          # web/cloudflare.json existuje → kopie webu na Cloudflare Pages za Access (tools/nasadit.py)


def nacti_slovnik():
    """Načte web_assets/slovnik.json a připraví regulární výraz pro vysvětlivky (nejdelší termíny první)."""
    global SLOVNIK, _SLOV_RE, _SLOV_MAP
    jmeno = "slovnik.json" if JAZYK == "cs" else f"slovnik.{JAZYK}.json"
    SLOVNIK = []
    # obecný slovníček skillu (veřejný) + osobní pojmy uživatele (personal-data/slovnik*.json – jeho diagnózy, léky…)
    for p in (os.path.join(ASSETS, jmeno),) + (() if BEZ_OSOBNIHO else (os.path.join(ROOT, jmeno),)):
        if os.path.isfile(p):
            SLOVNIK += json.load(open(p, encoding="utf-8"))
    _SLOV_MAP = {html.escape(t): s for s in SLOVNIK for t in s["termy"]}
    terms = sorted(_SLOV_MAP, key=len, reverse=True)
    _SLOV_RE = re.compile(r"(?<!\w)(" + "|".join(re.escape(t) for t in terms) + r")(?!\w)") if terms else None


def vysvetli(h):
    """V už escapovaném textu označí první výskyt každého pojmu ze slovníčku vysvětlivkou."""
    if not _SLOV_RE or not h:
        return h
    pouzite = set()

    def nahrad(m):
        s = _SLOV_MAP[m.group(1)]
        if s["id"] in pouzite:
            return m.group(1)
        pouzite.add(s["id"])
        return f'<a class="term sl" href="slovnik.html#{s["id"]}" data-tip="{html.escape(s["kratce"])}">{m.group(1)}</a>'
    return _SLOV_RE.sub(nahrad, h)


_ISO_RE = re.compile(r"(?<![\w/=.-])(\d{4})-(\d{2})(?:-(\d{2}))?(?![\w/-])")


OCK_PRAZDNE = "Očkování zatím nezapsaná"   # nezapsáno ≠ nemáte – stejná věta na Přehledu i v Prevenci
TODO_PRAZDNE = '<li class="todo-0">V příštích 3 měsících nic naplánovaného.</li>'


def _bez_komentaru(t):
    """Text přepisu bez HTML komentářů."""
    return re.sub(r"<!--.*?-->\s*", "", t, flags=re.S).strip()


def ev(s):
    """Text z dat do stránky: escapovat, vysvětlit pojmy; ISO data v textu („2026-05-03“) česky (3. 5. 2026)."""
    t = _ISO_RE.sub(lambda m: (f"{int(m.group(3))}. {int(m.group(2))}. {m.group(1)}" if m.group(3) else f"{int(m.group(2))}/{m.group(1)}")
                    if 1 <= int(m.group(2)) <= 12 else m.group(0), e(s))
    return vysvetli(t)


# ---------- pomocné ----------
def nacti_bezpecne(soubor, vychozi):
    """Chybějící soubor = výchozí hodnota. Poškozený soubor build zastaví: tiché vynechání by z webu i z karty
    pacienta vymazalo údaje (např. lék), aniž by si toho kdo všiml."""
    try:
        return nacti(soubor)
    except FileNotFoundError:
        return vychozi
    except ValueError as chyba:
        sys.exit(f"CHYBA: data/{soubor}.json je poškozený ({chyba}). Web jsem nepostavil, aby z něj tiše nezmizely údaje. "
                 "Spusťte kontrola.py, soubor opravte (nebo obnovte z historie) a build zopakujte.")


def e(s):
    return html.escape("" if s is None else str(s))


def nahled_heic(src, cil):
    """Fotka z iPhonu (HEIC) → JPG pro zobrazení v okně (otočený podle EXIF, bez metadat). → název, nebo None."""
    try:
        import pillow_heif
        from PIL import Image, ImageOps
        pillow_heif.register_heif_opener()
        jm = os.path.splitext(os.path.basename(src))[0] + ".nahled.jpg"
        im = ImageOps.exif_transpose(Image.open(src)).convert("RGB")
        im.thumbnail((2400, 2400))
        im.save(os.path.join(cil, jm), "JPEG", quality=85)
        return jm
    except Exception:   # knihovna chybí nebo vadný soubor – zůstane jen Stáhnout
        return None


OBRAZKY_PRIPONY = (".jpg", ".jpeg", ".png", ".webp", ".gif")


# verze dokumentu zprávy: klíč → (přepínač v okně, položka menu Stáhnout, samostatné tlačítko, titulek okna, titulek jediné verze)
VERZE_NAZVY = {"zac": ("Bez osobních údajů", "Kopii bez osobních údajů", "Stáhnout kopii bez osobních údajů", "Zpráva – bez osobních údajů", "Kopie zprávy bez osobních údajů"),
               "orig": ("Originál", "Originál", "Stáhnout originál", "Zpráva – originál", "Originál zprávy")}
IKONA_STAHNOUT = '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4v11 M7 10l5 5 5-5 M5 20h14"/></svg>'


def _typ_souboru(src):
    s = (src or "").lower()
    return "obraz" if s.endswith(OBRAZKY_PRIPONY) else "pdf" if s.endswith(".pdf") else ""


def originaly_tlacitka(verze):
    """Detail zprávy: „Zobrazit zprávu“ (okno aplikace; přepínač Začerněná | Originál, když jsou obě) a „Stáhnout“ –
    se dvěma verzemi menu (Fluent 2 Menu button), s jednou obyčejné tlačítko s plným popiskem.
    verze = [(klíč, zobrazit, stáhnout)], „zac“ před „orig“; zobrazit může být "" (např. HEIC bez náhledu)."""
    vid = [{"k": k, "src": z, "typ": _typ_souboru(z), "dl": d} for k, z, d in verze if z and _typ_souboru(z)]
    tl = (f'<button type="button" class="btn ov-otevrit" data-verze="{e(json.dumps(vid, ensure_ascii=False))}"'
          f'{" hidden" if all(v["typ"] == "pdf" for v in vid) else ""}>{ikona("doc")}Zobrazit zprávu</button>' if vid else "")
    if len(verze) == 1:
        st = f'<a class="btn ghost" href="{e(verze[0][2])}" download>{VERZE_NAZVY[verze[0][0]][2]}</a>'
    else:
        st = ('<div class="ov-mw"><button type="button" class="btn ghost ov-stah" aria-haspopup="menu" aria-expanded="false" aria-controls="ov-menu">'
              'Stáhnout<svg class="ico ov-sip" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></button>'
              '<div class="ov-menu" id="ov-menu" role="menu" aria-label="Stáhnout" hidden>'
              + "".join(f'<a role="menuitem" tabindex="-1" href="{e(d)}" download>{VERZE_NAZVY[k][1]}</a>' for k, _, d in verze)
              + '</div></div>' + STAHNOUT_MENU)
    return tl + st + (prohlizec_originalu() if vid else "")


# menu „Stáhnout“ (Fluent 2 Menu): Enter/mezerník/šipka dolů otevře, šipky/Home/End, Esc a Tab zavřou
STAHNOUT_MENU = (
    '<style>.ov-mw{position:relative;display:inline-flex}.ov-sip{margin:0 -4px 0 4px}.ov-stah[aria-expanded=true] .ov-sip{transform:rotate(180deg)}'
    '.ov-menu{position:absolute;top:calc(100% + 4px);right:0;z-index:30;min-width:200px;padding:4px;background:var(--surface);border:1px solid var(--line);border-radius:8px;box-shadow:0 8px 16px rgba(0,0,0,.14)}'
    '.ov-menu a{display:flex;align-items:center;min-height:32px;padding:0 12px;border-radius:4px;color:var(--ink);text-decoration:none;white-space:nowrap}'
    '.ov-menu a:hover,.ov-menu a:focus{background:var(--surface-2);outline:none}.ov-menu a:focus-visible{outline:2px solid var(--ink);outline-offset:-2px}'
    '@media (pointer:coarse){.ov-menu a{min-height:44px}}</style>'
    '<script>(()=>{const T=document.querySelector(".ov-stah"),M=document.getElementById("ov-menu");if(!T||!M||M.dataset.ok)return;M.dataset.ok=1;'
    'const P=()=>[...M.querySelectorAll("a")];'
    'function otevri(i){M.hidden=false;T.setAttribute("aria-expanded","true");M.style.left="";M.style.right="";'
    'if(M.getBoundingClientRect().left<8){M.style.left="0";M.style.right="auto"}P()[i<0?P().length-1:i].focus()}'
    'function zavri(f){M.hidden=true;T.setAttribute("aria-expanded","false");if(f)T.focus()}'
    'T.addEventListener("click",()=>M.hidden?otevri(0):zavri());'
    'T.addEventListener("keydown",ev=>{if(ev.key==="ArrowDown"||ev.key==="ArrowUp"){ev.preventDefault();otevri(ev.key==="ArrowUp"?-1:0)}});'
    'M.addEventListener("keydown",ev=>{const p=P(),i=p.indexOf(document.activeElement);'
    'if(ev.key==="ArrowDown")p[(i+1)%p.length].focus();else if(ev.key==="ArrowUp")p[(i-1+p.length)%p.length].focus();'
    'else if(ev.key==="Home")p[0].focus();else if(ev.key==="End")p[p.length-1].focus();else if(ev.key==="Escape")zavri(true);'
    'else if(ev.key==="Tab"){zavri();return}else if(ev.key===" "){document.activeElement.click()}else return;ev.preventDefault()});'
    'M.addEventListener("click",ev=>{if(ev.target.closest("a"))setTimeout(()=>zavri(true))});'
    'document.addEventListener("click",ev=>{if(!M.hidden&&!ev.target.closest(".ov-mw"))zavri()})})()</script>')


# okno s originálem: Fluent 2 Dialog – titulek + Zavřít, nad obsahem panel nástrojů (otočit, zvětšení); PDF v iframe
def prohlizec_originalu():   # funkce: DLG_X je definovaný níž
    return (
    '<dialog class="dlg ov-dlg" id="ov-dlg" aria-labelledby="ov-h" onclick="if(event.target===this)this.close()">'
    '<div class="dlg-hl ov-hl"><h2 id="ov-h"></h2>' + DLG_X + '</div>'
    '<div class="seg-ctl ov-ver" role="radiogroup" aria-label="Verze dokumentu" hidden>'
    + "".join(f'<label><input type="radio" name="ov-ver" value="{k}">{n[0]}</label>' for k, n in VERZE_NAZVY.items()) + '</div>'
    # texty pro skript v HTML, aby je přeložil preklad.py (titulek okna, oznámení po přepnutí)
    '<div class="ov-texty" hidden>' + "".join(f'<span data-t="{k}-n">{n[3]}</span><span data-t="{k}-n1">{n[4]}</span>' for k, n in VERZE_NAZVY.items())
    + '<span data-t="z-fit">Přizpůsobit</span><span data-t="z-sir">Šířka</span><span data-t="z-vel">Velikost zobrazení</span>'
    '<span data-t="zac-sr">Zobrazena kopie bez osobních údajů</span><span data-t="orig-sr">Zobrazen originál</span></div>'
    '<div class="ov-nav" role="toolbar" aria-label="Nástroje"><span class="ov-obr">'
    '<button type="button" class="ov-ib ov-l" aria-label="Otočit doleva" title="Otočit doleva"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 4v5h5"/><path d="M4.6 9A8 8 0 1 1 4 13"/></svg></button>'
    '<button type="button" class="ov-ib ov-p" aria-label="Otočit doprava" title="Otočit doprava"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 4v5h-5"/><path d="M19.4 9A8 8 0 1 0 20 13"/></svg></button>'
    '<span class="ov-sep" aria-hidden="true"></span>'
    '<button type="button" class="ov-ib ov-m" aria-label="Zmenšit" title="Zmenšit (−)"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14"/></svg></button>'
    '<span class="ov-zw"><button type="button" class="ov-zoom" aria-haspopup="menu" aria-expanded="false" aria-controls="ov-zmenu"><span class="ov-zt">Přizpůsobit</span><svg class="ov-sip" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></button>'
    '<div class="ov-zmenu" id="ov-zmenu" role="menu" aria-label="Velikost zobrazení" hidden>'
    + "".join(f'<button type="button" role="menuitemradio" aria-checked="false" tabindex="-1" data-z="{z}"><svg class="ov-ck" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>{n}</button>' + ('<span class="ov-zsep" role="separator"></span>' if z == "-1" else "")
              for z, n in (("0", "Přizpůsobit oknu"), ("-1", "Přizpůsobit šířce"), ("0.5", "50 %"), ("1", "100 % (skutečná velikost)"), ("2", "200 %")))
    + '</div></span><span class="ov-sr" aria-live="polite"></span>'
    '<button type="button" class="ov-ib ov-v" aria-label="Zvětšit" title="Zvětšit (+)"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg></button></span><span class="ov-msp"></span>'
    '<a class="ov-ib ov-dl" download aria-label="Stáhnout zobrazenou verzi" title="Stáhnout zobrazenou verzi"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 4v11M7 10l5 5 5-5M5 20h14"/></svg></a></div>'
    '<div class="ov-b" tabindex="0"></div></dialog>'
    '<style>.ov-dlg{width:min(1200px,calc(100vw - 32px));height:min(90vh,1000px);max-height:none}.ov-dlg[open]{display:flex;flex-direction:column}'
    '.ov-hl{position:static;margin:0;padding:16px 24px 12px}.ov-hl h2{margin:0;font-size:1.25rem}'
    '.ov-nav{display:flex;align-items:center;gap:4px;padding:4px 16px;border-bottom:1px solid var(--line)}.ov-dl,.ov-ib{flex:none}@media (max-width:640px){.ov-nav{padding:4px 8px;gap:0}.ov-nav .ov-zoom{min-width:0;padding:0 4px}}@media (max-width:400px){.ov-nav .ov-m,.ov-nav .ov-v{display:none}}.ov-sep{width:1px;height:20px;background:var(--line);margin:0 4px}.ov-obr{display:flex;align-items:center;gap:4px}.ov-obr[hidden]{display:none}.ov-msp{flex:1}'
    '.ov-ver{margin:0 24px 12px;align-self:flex-start}.ov-ver[hidden]{display:none}.ov-nav{min-height:44px}'
    # lišta jako v kontrole začernění (chat.js .ch-ib / .ch-btn.tichy): tlačítka 36 px (dotyk 44), mezera 4 px
    '.ov-ib{display:grid;place-items:center;width:36px;height:36px;border:0;border-radius:4px;background:none;color:var(--ink-2);cursor:pointer}.ov-ib:hover{background:var(--surface-2)}'
    '.ov-ib svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round}'
    '.ov-zw{position:relative}.ov-zoom{display:inline-flex;align-items:center;justify-content:center;gap:4px;min-width:112px;min-height:32px;padding:0 8px;border:0;border-radius:4px;background:none;color:var(--accent);font:inherit;font-size:.875rem;font-weight:600;font-variant-numeric:tabular-nums;cursor:pointer}.ov-zoom:hover{background:var(--surface-2)}.ov-sip{width:12px;height:12px;fill:none;stroke:currentColor;stroke-width:2.5;stroke-linecap:round}.ov-zoom[aria-expanded=true] .ov-sip{transform:rotate(180deg)}'
    '.ov-zmenu{position:absolute;top:calc(100% + 4px);left:50%;transform:translateX(-50%);z-index:5;display:flex;flex-direction:column;min-width:240px;padding:4px;background:var(--surface);border:1px solid var(--line);border-radius:8px;box-shadow:0 8px 16px rgba(0,0,0,.14)}.ov-zmenu[hidden]{display:none}'
    '.ov-zmenu button{display:flex;align-items:center;gap:8px;min-height:32px;padding:0 12px 0 8px;border:0;border-radius:4px;background:none;color:var(--ink);font:inherit;font-size:.875rem;text-align:left;white-space:nowrap;cursor:pointer}.ov-zmenu button:hover,.ov-zmenu button:focus{background:var(--surface-2);outline:none}.ov-zmenu button:focus-visible{outline:2px solid var(--ink);outline-offset:-2px}'
    '.ov-ck{width:16px;height:16px;flex:none;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;visibility:hidden}.ov-zmenu [aria-checked=true] .ov-ck{visibility:visible}.ov-zsep{height:1px;margin:4px 0;background:var(--line)}'
    '.ov-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}@media (pointer:coarse){.ov-ib{width:44px;height:44px}.ov-zoom,.ov-zmenu button{min-height:44px}}'
    '.ov-b{flex:1;min-height:0;overflow:auto;background:var(--surface-2);display:grid;place-items:center;padding:16px}'
    '.ov-b.plna{place-items:start;cursor:grab}.ov-ib:disabled{opacity:.4;cursor:default;background:none}.ov-w{position:relative}.ov-w img{position:absolute;left:50%;top:50%;max-width:none;transform-origin:center}'
    '.ov-b iframe{width:100%;height:100%;border:0;background:#fff;align-self:stretch;justify-self:stretch}'
    '@media (max-width:640px){.ov-ver{align-self:stretch;margin:0 16px 12px}.ov-ver label{flex:1 1 0;justify-content:center;padding:8px;font-size:.875rem;text-align:center}.ov-dlg{width:100vw;max-width:100%;height:100dvh;max-height:100%;border-radius:0}}</style>'
    '<script>(()=>{const D=document.getElementById("ov-dlg");if(!D||D.dataset.ok)return;D.dataset.ok=1;'
    'const B=D.querySelector(".ov-b"),O=D.querySelector(".ov-obr"),Z=D.querySelector(".ov-zoom"),S=D.querySelector(".ov-ver"),DL=D.querySelector(".ov-dl");let img=null,uh=0,z=0,cur=1,fitS=1,V=[];'
    # PDF jen tam, kde ho prohlížeč umí ukázat (Android Chrome ne) – jinak zůstane jen Stáhnout
    # nasazený web posílá X-Frame-Options: DENY (nasadit.py) → PDF tam v okně nejde, otevře se v nové záložce
    'const LOK=/^(127\\.0\\.0\\.1|localhost)$/.test(location.hostname);'
    'const PDF=v=>v.typ!=="pdf"||navigator.pdfViewerEnabled||!LOK;'
    'document.querySelectorAll(".ov-otevrit[hidden]").forEach(b=>{if(navigator.pdfViewerEnabled)b.hidden=false});'
    'function rozmer(){if(!img||!img.naturalWidth)return;const w=img.naturalWidth,h=img.naturalHeight,bok=uh%180!==0,rw=bok?h:w,rh=bok?w:h;'
    'fitS=Math.min((B.clientWidth-32)/rw,(B.clientHeight-32)/rh,1);let sirS=(B.clientWidth-32)/rw;if(rh*sirS>B.clientHeight-32&&B.scrollHeight<=B.clientHeight)sirS=(B.clientWidth-49)/rw;sirS=Math.min(4,sirS);'
    'const s=cur=z>0?z:z<0?sirS:fitS,W=img.parentNode;'
    'B.classList.toggle("plna",rw*s>B.clientWidth-32||rh*s>B.clientHeight-32);D.querySelector(".ov-v").disabled=s>=3.99;D.querySelector(".ov-m").disabled=s<=Math.min(.1,fitS)+.001;zoomPopis(s);'
    'W.style.width=rw*s+"px";W.style.height=rh*s+"px";img.style.width=w*s+"px";img.style.height=h*s+"px";'
    'img.style.transform="translate(-50%,-50%) rotate("+uh+"deg)"}'
    # verze: začerněná kopie je výchozí, volba se pamatuje (ov-verze); u PDF mimo počítač nová záložka (X-Frame-Options)
    'function ukazV(k,ozn){const v=V.find(x=>x.k===k)||V[0];if(v.typ==="pdf"&&!LOK){open(v.src,"_blank","noopener");return false}'
    'const TX=x=>D.querySelector(".ov-texty [data-t=\\""+x+"\\"]").textContent;D.querySelector("#ov-h").textContent=TX(v.k+(V.length>1?"-n":"-n1"));S.querySelectorAll("input").forEach(i=>{i.checked=i.value===v.k});DL.href=v.dl;'
    'B.innerHTML="";uh=0;z=0;B.classList.remove("plna");delete Z.dataset.ozn;'
    'if(v.typ==="pdf"){O.hidden=true;const f=document.createElement("iframe");f.src=v.src;f.title=TX(v.k+"-n");B.appendChild(f);img=null}'
    'else{O.hidden=false;const w=document.createElement("div");w.className="ov-w";img=document.createElement("img");img.alt=TX(v.k+"-n");img.onload=rozmer;img.src=v.src;try{uh=+localStorage.getItem(UH())||0}catch(e){}w.appendChild(img);B.appendChild(w)}'
    'if(ozn)D.querySelector(".ov-sr").textContent=TX(v.k+"-sr");return true}'
    'document.addEventListener("click",ev=>{const b=ev.target.closest(".ov-otevrit");if(!b)return;'
    'V=JSON.parse(b.dataset.verze).filter(PDF);if(!V.length)return;S.hidden=V.length<2;'
    'let k="";try{k=localStorage.getItem("ov-verze")}catch(e){}'
    'if(ukazV(k))D.showModal()});'
    'S.addEventListener("change",ev=>{try{localStorage.setItem("ov-verze",ev.target.value)}catch(e){}ukazV(ev.target.value,true)});'
    'const UH=()=>"ov-uh:"+(img&&img.getAttribute("src"));function otoc(o){uh=(uh+o)%360;try{localStorage.setItem(UH(),uh)}catch(e){}rozmer()}'
    'D.querySelector(".ov-l").onclick=()=>otoc(270);D.querySelector(".ov-p").onclick=()=>otoc(90);'
    'let tah=null;B.addEventListener("pointerdown",ev=>{if(ev.pointerType!=="mouse"||!img||B.scrollWidth<=B.clientWidth&&B.scrollHeight<=B.clientHeight)return;'
    'tah=[ev.clientX,ev.clientY,B.scrollLeft,B.scrollTop];B.setPointerCapture(ev.pointerId);B.style.cursor="grabbing";ev.preventDefault()});'
    'B.addEventListener("pointermove",ev=>{if(tah){B.scrollLeft=tah[2]-(ev.clientX-tah[0]);B.scrollTop=tah[3]-(ev.clientY-tah[1])}});'
    'B.addEventListener("pointerup",()=>{tah=null;B.style.cursor=""});'
    'B.addEventListener("wheel",ev=>{if(!ev.ctrlKey||!img)return;ev.preventDefault();krok(ev.deltaY<0?1.25:.8)},{passive:false});'
    'function krok(f){if(!img||!img.naturalWidth)return;const n=Math.min(4,Math.max(Math.min(.1,fitS),cur*f));const t=fitS*.03;z=(cur>fitS+t&&n<fitS-t)||(cur<fitS-t&&n>fitS+t)?0:(cur>1.03&&n<.97)||(cur<.97&&n>1.03)||Math.abs(n-1)<.03?1:n;'
    # zvětšení drží střed toho, co je vidět; zastávky přizpůsobit a 100 %
    'const cx=(B.scrollLeft+B.clientWidth/2)/Math.max(B.scrollWidth,1),cy=(B.scrollTop+B.clientHeight/2)/Math.max(B.scrollHeight,1);rozmer();'
    'B.scrollLeft=cx*B.scrollWidth-B.clientWidth/2;B.scrollTop=cy*B.scrollHeight-B.clientHeight/2}'
    # tlačítko velikosti (Fluent 2 Menu button): v klidu název režimu, po −/+ nebo pevné volbě procento
    'const ZT=Z.querySelector(".ov-zt"),ZM=D.querySelector(".ov-zmenu"),ZP=()=>[...ZM.querySelectorAll("button")];'
    'function zoomPopis(s){const T=x=>D.querySelector(".ov-texty [data-t="+x+"]").textContent,p=z===0?T("z-fit"):z<0?T("z-sir"):Math.round(s*100)+" %";'
    'ZP().forEach(b=>b.setAttribute("aria-checked",String(+b.dataset.z===z)));Z.setAttribute("aria-label",T("z-vel")+": "+(z>0?p:z<0?ZP()[1].textContent:ZP()[0].textContent));'
    'if(ZT.textContent!==p){ZT.textContent=p;if(Z.dataset.ozn)D.querySelector(".ov-sr").textContent=p}Z.dataset.ozn=1}'
    'function zmZavri(f){ZM.hidden=true;Z.setAttribute("aria-expanded","false");if(f)Z.focus()}'
    'function zmOtevri(){ZM.hidden=false;Z.setAttribute("aria-expanded","true");(ZP().find(b=>b.getAttribute("aria-checked")==="true")||ZP()[0]).focus()}'
    'Z.onclick=()=>ZM.hidden?zmOtevri():zmZavri();Z.addEventListener("keydown",ev=>{if(ev.key==="ArrowDown"){ev.preventDefault();zmOtevri()}});'
    'ZM.addEventListener("keydown",ev=>{const p=ZP(),i=p.indexOf(document.activeElement);if(ev.key==="ArrowDown")p[(i+1)%p.length].focus();else if(ev.key==="ArrowUp")p[(i-1+p.length)%p.length].focus();'
    'else if(ev.key==="Home")p[0].focus();else if(ev.key==="End")p[p.length-1].focus();else if(ev.key==="Escape")zmZavri(true);else if(ev.key==="Tab"){zmZavri();return}else return;ev.preventDefault();ev.stopPropagation()});'
    'ZM.addEventListener("click",ev=>{const b=ev.target.closest("button");if(!b)return;z=+b.dataset.z;zmZavri(true);rozmer()});'
    'D.addEventListener("click",ev=>{if(!ZM.hidden&&!ev.target.closest(".ov-zw"))zmZavri()});'
    'D.querySelector(".ov-m").onclick=()=>krok(.8);D.querySelector(".ov-v").onclick=()=>krok(1.25);'
    'D.addEventListener("keydown",ev=>{if(O.hidden||ev.target.matches("input")||ev.ctrlKey||ev.metaKey||ev.altKey)return;if(ev.key==="+"||ev.key==="="){krok(1.25);ev.preventDefault()}else if(ev.key==="-"){krok(.8);ev.preventDefault()}else if(ev.key==="0"||ev.key==="1"){z=+ev.key;rozmer();ev.preventDefault()}});'
    'addEventListener("resize",()=>{if(D.open)rozmer()});D.addEventListener("close",()=>{if(!D.open){B.innerHTML="";img=null}})})()</script>')


def ikona(nazev, cls="ico"):
    return f'<svg class="{cls}" viewBox="0 0 24 24" aria-hidden="true"><path d="{IKONY[nazev]}"/></svg>'


def datum(s, kratce=False):
    if not s:
        return ""
    p = str(s).split("-")
    if len(p) == 3:
        return f"{int(p[2])}. {int(p[1])}." + ("" if kratce else f" {p[0]}")
    if len(p) == 2:
        return f"{int(p[1])}/{p[0]}"
    return str(s)


def tvar(n, jeden, dva, pet):
    """Český tvar podle počtu: 1 přípravek, 2–4 přípravky, 0 a 5+ přípravků."""
    return jeden if n == 1 else dva if 2 <= n <= 4 else pet


def jako_datum(s):
    p = [int(x) for x in str(s).split("-")] + [1, 1]
    return dt.date(p[0], p[1], p[2])


def bez_diakritiky(s):
    return "".join(c for c in unicodedata.normalize("NFD", str(s).lower()) if unicodedata.category(c) != "Mn")


def cislo(x):
    if isinstance(x, (int, float)):
        return f"{x:g}".replace(".", ",")
    return e(re.sub(r"(?<=\d)\.(?=\d)", ",", str(x))) if x is not None else e(x)   # „<0.1“ z dat → „<0,1“


def kdy(termin):
    """Odpočet k termínu → (text, třída)."""
    if not termin:
        return ("bez termínu", "neutral")
    n = (jako_datum(termin) - DNES).days
    if n < 0:
        return (f"před {-n} dny" if n < -1 else "včera", "warn")
    if n == 0:
        return ("dnes", "accent")
    if n <= 30:
        return (f"za {n} {'den' if n == 1 else 'dny' if n < 5 else 'dní'}", "accent")
    if n < 365:
        m = max(1, round(n / 30))
        return (f"za {m} {'měsíc' if m == 1 else 'měsíce' if m < 5 else 'měsíců'}", "neutral")
    return (f"za {round(n / 365)} {'rok' if round(n / 365) == 1 else 'roky' if round(n / 365) < 5 else 'let'}", "neutral")


def stari(datum_z):
    """Stáří hodnoty pro řádek „Z vašich dat“ → („před 2 roky“, True když je starší než rok); bez data ("", False)."""
    try:
        d = jako_datum(str(datum_z)[:10])
    except (TypeError, ValueError):
        return "", False
    m = max(0, (DNES.year - d.year) * 12 + DNES.month - d.month - (DNES.day < d.day))
    if m < 1:
        return "před méně než měsícem", False
    if m < 12:
        return ("před měsícem" if m == 1 else f"před {m} měsíci"), False
    r = m // 12
    return ("před rokem" if r == 1 else f"před {r} roky" if r < 5 else f"před {r} lety"), True


def sim_odkaz(kotva, text):
    """Odkaz do simulátoru z místa, kde uživatel hodnotu vidí (otevře danou záložku stránky Simulace)."""
    return f'<p class="small sim-odk" style="margin:8px 0 0"><a href="simulace.html#{kotva}">{text}&nbsp;→</a></p>'


STARI_VETA =" <span>Hodnoty starší než rok už mohou být jiné – nové měření výpočet zpřesní.</span>"


def stari_span(datum_z):
    """Stáří jako „ <span>(před 2 roky)</span>“ za údajem v řádku „Z vašich dat“ → (html, starší než rok);
    starší než rok zvýrazněné (třída zd-stare). Rozhodnutí autora 2026-12-16: web stáří údajů neukazuje vůbec –
    co je staré, řekne Claude na otázku „co aktualizovat“ (`kontrola.py --stare`). Funkce proto vrací prázdno."""
    return "", False


ODD_BARVA = {}   # naplní build(): nejčastější oddělení dostanou navzájem odlišné barvy


def velke(t):
    """Text pro štítek nebo filtr: první písmeno velké, jako ve větě (data mívají témata malými písmeny)."""
    t = str(t or "")
    return t[:1].upper() + t[1:]


# Filtry seznamu (Zprávy, Z výzkumu, Na návštěvu lékaře) – jedna komponenta, jedna pravidla (reference/design.md → Filtry):
# řada štítků, první „Vše“ s počtem; u každé možnosti počet; text jako ve větě; řazení „pocet“ = podle počtu záznamů,
# při shodě abecedně v jazyce stránky, nad 8 možností ty s jedním záznamem pod „Další (N)“; „pevne“ = pořadí z kódu.
def filtr_skupina(k, aria, vse, celkem, moznosti, razeni="pocet", trida=""):
    """moznosti = [(hodnota, text, počet, css třída)] → HTML řady filtrů; obsluha v JS evFiltry (FILTR_JS)."""
    tl = lambda v, t, n, c, on=False: (f'<button type="button" data-k="{e(k)}" data-v="{e(v)}" aria-pressed="{"true" if on else "false"}"'
                                       f' class="{(c + " on").strip() if on else c}">{"<i></i>" if c else ""}<span class="t">{e(velke(t))}</span>'
                                       f' <span class="n">{n}</span></button>')
    return (f'<div class="{("filtry " + trida).strip()}" role="group" aria-label="{e(aria)}" data-razeni="{razeni}">'
            + tl("", vse, celkem, "", True) + "".join(tl(v, t, n, c) for v, t, n, c in moznosti if n) + "</div>")   # možnost bez záznamů chybí


FILTR_JS = ("function evFiltry(cb){const L=document.documentElement.lang,n=b=>+b.querySelector('.n').textContent,t=b=>b.querySelector('.t').textContent;"
            "const N=(k,v)=>document.querySelectorAll('.filtry button[data-k=\"'+k+'\"]').forEach(x=>{const on=x.dataset.v===v;x.classList.toggle('on',on);x.setAttribute('aria-pressed',on);if(on)x.hidden=false});"
            "document.querySelectorAll('.filtry[data-razeni]').forEach(G=>{const T=[...G.querySelectorAll('button[data-v]:not([data-v=\"\"])')];"
            "if(G.dataset.razeni==='pocet'){T.sort((a,b)=>n(b)-n(a)||t(a).localeCompare(t(b),L)).forEach(b=>G.appendChild(b));"
            "const M=T.filter(b=>n(b)===1);if(T.length>8&&M.length){M.forEach(b=>b.hidden=true);const d=document.createElement('button');d.type='button';"
            "d.className='f-dalsi';d.textContent='Další ('+M.length+')';d.onclick=()=>{M.forEach(b=>b.hidden=false);d.remove()};G.appendChild(d)}}"
            "G.addEventListener('click',ev=>{const b=ev.target.closest('button[data-k]');if(!b)return;N(b.dataset.k,b.dataset.v);cb(b.dataset.k,b.dataset.v)})});"
            "return N}")


def barva_odd(nazev):
    return ODD_BARVA.get(nazev) or f"c{sum(ord(c) for c in nazev) % BARVY_ODD}"


# společní pomocníci pro skripty stránek (každý skript má vlastní rozsah, vkládají se do něj): hledání bez diakritiky
# a velikosti písmen (reference/design.md → Hledání v seznamu) a bezpečné vložení textu do HTML
JS_NORM = "const norm=s=>String(s==null?'':s).toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,'');"
JS_ESC = "const esc=s=>String(s==null?'':s).replace(/[&<>\"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;'})[c]);"
# zvýraznění hledaných slov (CSS Custom Highlight API – DOM se nemění; bez podpory prohlížeče nic): slova bez diakritiky,
# mapování znaků na původní text; jen hlavní text karet (ne sbalené podrobnosti)
JS_ZVYRAZNI = r"""window.zvyrazni=window.zvyrazni||function(el,slova,jm){if(!window.CSS||!CSS.highlights)return;const R=[],pis=/[a-z0-9]/;
slova=slova.filter(Boolean);if(slova.length)el.forEach(k=>{const W=document.createTreeWalker(k,NodeFilter.SHOW_TEXT,{acceptNode:n=>{const d=n.parentElement.closest('details');return d&&d!==k&&k.contains(d)?2:1}});let n;
while(n=W.nextNode()){const t=n.nodeValue;let z='',m=[];for(let i=0;i<t.length;i++){const c=t[i].normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();for(let j=0;j<c.length;j++){z+=c[j];m.push(i)}}
for(const w of slova){let p=z.indexOf(w);while(p>=0){/* jednopísmenné slovo jen jako celé slovo */
 if(w.length>1||(!pis.test(z[p-1]||'')&&!pis.test(z[p+1]||''))){const r=new Range();r.setStart(n,m[p]);r.setEnd(n,m[p+w.length-1]+1);R.push(r)}p=z.indexOf(w,p+w.length)}}}});
CSS.highlights.set(jm||'ev-hledat',new Highlight(...R))};
/* shoda slova v textu bez diakritiky: jednopísmenné slovo jen jako celé slovo */
window.evMa=window.evMa||function(n,w){if(w.length>1)return n.includes(w);const c=w.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');return new RegExp('(^|[^a-z0-9])'+c+'(?![a-z0-9])').test(n)};
/* slova dotazu → co hledat: přesný tvar; kmen (např. „tlaku“ → „tla“… aspoň 4 znaky) jen když přesný tvar nikde není */
window.evSlova=window.evSlova||function(texty,t,ma){ma=ma||evMa;return t.map(w=>{if(w.length<5)return w;const k=evKmen(w);return k!==w?k:texty.some(n=>ma(n,w))?w:w.slice(0,Math.max(4,w.length-3))})};
/* kmen bez pádové koncovky („pásový“ → „pásov“, „štítná“ → „štítn“), aby „pásový opar“ našlo i „pásovému oparu“; kmen aspoň 4 znaky */
window.evKmen=window.evKmen||function(w){const k=w.replace(/(emu|eho|ych|ymi|imi|ami|ach|ou|am|em|y|a|e|i|u|o)$/,'');return k.length>=4?k:w};
/* pořadí výsledků hledání (našeptávač i stránka Hledat): shoda v názvu, pak vlastní data před stránkami, zdroji a hrami */
window.evRad=window.evRad||function(r,s){const P={'Potíž':0,'Diagnóza':1,'Lék / doplněk':1,'Laboratoř':1,'Zpráva':2,'Lékař':2,'Očkování':2,'Prevence':2,'Plán':2,'Rodina':2,
 'Strava':3,'Z vašich zásad stravy':3,'Simulace z vašich dat':3,'Stránka':4},sk=o=>{const n=String(o.t||'').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'');return n.startsWith(s[0])?0:s.every(w=>evMa(n,w))?1:2};
 return r.map((o,k)=>[sk(o),o.k in P?P[o.k]:5,k,o]).sort((a,b)=>a[0]-b[0]||a[1]-b[1]||a[2]-b[2]).map(z=>z[3])};
"""


# zavírací křížek v hlavičce dialogu (Fluent Dialog) – jeden pro všechny dialogy
DLG_X = ('<button type="button" class="dlg-x" aria-label="Zavřít" onclick="this.closest(\'dialog\').close()">'
         '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button>')


def chip(text, cls="neutral", tecka=False):
    return f'<span class="chip {cls}">{"<i></i>" if tecka else ""}{e(text)}</span>'


def inline(s):
    s = e(s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', s)
    return s


def rozdel_prepis(text):
    """Oddělí technické řádky přepisu (název souboru, otočení fotek, metadata) od textu zprávy."""
    tech = re.compile(r"^\s*(# \S+_\S+|Originál:|<!--|- (foto|datum zprávy|typ|strana|oddělení|pracoviště|lékař)\b)", re.I)
    cisty, meta = [], []
    for radek in text.splitlines():
        (meta if tech.match(radek) else cisty).append(radek)
    return "\n".join(cisty), "\n".join(meta)


def md(text):
    """Jednoduchý převod Markdownu přepisů: nadpisy, odstavce, seznamy, tabulky, oddělovače."""
    out, para, lst, tbl = [], [], [], []

    def flush():
        if para:
            out.append("<p>" + "<br>".join(inline(x) for x in para) + "</p>")
            para.clear()
        if lst:
            out.append("<ul>" + "".join(f"<li>{inline(x)}</li>" for x in lst) + "</ul>")
            lst.clear()
        if tbl:
            radky = [r for r in tbl if not re.fullmatch(r"[\s|:\-]+", r)]   # bez oddělovací řádky |---|
            bunky = [[c.strip() for c in r.strip().strip("|").split("|")] for r in radky]
            if bunky:
                h = "".join(f"<th>{inline(c)}</th>" for c in bunky[0])
                # buňka s delším textem nesmí v široké tabulce na telefonu zúžit na pár písmen – tabulka se raději posouvá do strany
                b = "".join("<tr>" + "".join(f'<td{" class=dl" if len(c) > 30 else ""}>{inline(c)}</td>' for c in r) + "</tr>" for r in bunky[1:])
                out.append(f'<div class="tw"><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>')
            tbl.clear()

    for radek in text.splitlines():
        s = radek.rstrip()
        if s.strip().startswith("<!--"):
            continue
        if s.lstrip().startswith("|"):
            if para or lst:
                flush()
            tbl.append(s)
            continue
        if tbl:
            flush()
        if not s.strip():
            flush()
            continue
        m = re.match(r"(#{1,6})\s+(.*)", s)
        if m:
            flush()
            lvl = min(len(m.group(1)) + 1, 6)
            out.append(f"<h{lvl}>{inline(m.group(2))}</h{lvl}>")
        elif s.strip() in ("---", "***"):
            flush()
            out.append("<hr>")
        elif re.match(r"\s*([-*]|\d+\.)\s+", s):
            if para:
                flush()
            lst.append(re.sub(r"^\s*([-*]|\d+\.)\s+", "", s))
        else:
            if lst:
                flush()
            para.append(s.strip())
    flush()
    return "\n".join(out)


# ---------- grafy ----------
def svg_graf(body, jednotka="", ref=(None, None), popis="norma", obdobi=False, text=None):
    """body = [(date, hodnota, priznak)] → graf s pásmem norem; kreslí JS_GRAF podle skutečné šířky (písmo se neroztahuje)."""
    body = sorted(body)
    if len(body) < 2:
        return ""
    lo, hi = ref
    lo = lo if isinstance(lo, (int, float)) else None
    hi = hi if isinstance(hi, (int, float)) else None
    pasmo = ""
    if lo is not None or hi is not None:   # i jednostranná norma („od 1,0“ / „do 3,0“) – pásmo k okraji grafu
        # meze se stejným počtem desetin jako hodnoty v grafu (norma od 1,00 u hodnot 1,20 / 1,25)
        nd = min(3, max((len(f"{v:g}".partition(".")[2]) for _, v, _ in body if isinstance(v, (int, float)) and "e" not in f"{v:g}"), default=0))
        c = lambda x: f"{x:.{nd}f}".replace(".", ",")
        txt = (f"{c(lo)}–{c(hi)}" if lo is not None and hi is not None else f"od {c(lo)}" if lo is not None else f"do {c(hi)}")
        pasmo = f'<span class="graf-p" hidden>{e(text) if text else e(popis) + " " + txt}</span>'
    data = json.dumps({"b": [[d.isoformat()[:7] if "M" in (p or "") else d.isoformat(), v, (p or "").replace("M", "")] for d, v, p in body], "j": jednotka, "lo": lo, "hi": hi},
                      ensure_ascii=False).replace("</", "<\\/")
    return f'<div class="graf-box{" obd" if obdobi else ""}" role="img" aria-label="Vývoj hodnoty v čase">{pasmo}<script type="application/json">{data}</script></div>'


def spark(hodnoty, w=120, h=36):
    if len(hodnoty) < 2:
        return ""
    lo, hi = min(hodnoty), max(hodnoty)
    rng = (hi - lo) or 1
    X = lambda i: 3 + (w - 6) * i / (len(hodnoty) - 1)
    Y = lambda v: h - 4 - (h - 8) * (v - lo) / rng
    pts = " ".join(f"{X(i):.1f},{Y(v):.1f}" for i, v in enumerate(hodnoty))
    return (f'<svg viewBox="0 0 {w} {h}" class="spark" aria-hidden="true"><polygon class="plocha" points="3,{h} {pts} {w - 3},{h}"/>'
            f'<polyline class="cara" points="{pts}"/><circle class="bod posl" cx="{X(len(hodnoty) - 1):.1f}" cy="{Y(hodnoty[-1]):.1f}" r="3.5"/></svg>')


# ---------- data z hodinek a telefonu (aktivita.py → data/aktivita.json) ----------
AKT_POLE = (("kroky", "Kroky", "za den", 0), ("spanek_h", "Spánek", "h", 1), ("tep_klid", "Klidový tep", "/min", 0),
            ("hrv_ms", "Variabilita tepu (HRV)", "ms", 0), ("vo2max", "VO2max", "ml/kg/min", 1))


def aktivita_prumer(akt, pole, dni=30):
    """Průměr pole za posledních `dni` dní před posledním dnem s daty → (hodnota, počet dní, poslední den) nebo None."""
    dny = (akt or {}).get("dny") or {}
    s = sorted(d for d, v in dny.items() if isinstance(v, dict) and isinstance(v.get(pole), (int, float)))
    if not s:
        return None
    od = (jako_datum(s[-1]) - dt.timedelta(days=dni - 1)).isoformat()
    h = [dny[d][pole] for d in s if d >= od]
    return sum(h) / len(h), len(h), s[-1]


def aktivita_mesice(akt, pole, mesicu=12, min_dni=5):
    """Měsíční průměry (15. den měsíce, průměr) za posledních `mesicu` měsíců do posledního dne s daty."""
    dny = (akt or {}).get("dny") or {}
    s = sorted(d for d, v in dny.items() if isinstance(v, dict) and isinstance(v.get(pole), (int, float)))
    if not s:
        return []
    k = jako_datum(s[-1])
    prvni = (k.year * 12 + k.month - 1) - (mesicu - 1)
    mes = {}
    for d in s:
        dd = jako_datum(d)
        if dd.year * 12 + dd.month - 1 >= prvni:
            mes.setdefault(dt.date(dd.year, dd.month, 15), []).append(dny[d][pole])
    return [(t, sum(v) / len(v)) for t, v in sorted(mes.items()) if len(v) >= min_dni]   # měsíc s aspoň 5 dny s daty (VO2max se měří zřídka)


def panel_aktivita(akt):
    """Panel „Z hodinek a telefonu“ na stránce Tělo → Životní styl: průměry za 30 dní a grafy měsíčních průměrů za rok."""
    dny = (akt or {}).get("dny") or {}
    if not dny:
        return ""
    karty, grafy = [], []
    for pole, nazev, jedn, des in AKT_POLE:
        pr = aktivita_prumer(akt, pole)
        if not pr:
            continue
        hod = f"{round(pr[0]):,}".replace(",", " ") if pole == "kroky" else (f"{pr[0]:.{des}f}".replace(".", ",") if des else cislo(round(pr[0])))
        karty.append(f'<li><span class="small muted">{e(nazev)}</span><b class="num">{hod}</b> <span class="small">{e(jedn)}</span></li>')
        body = [(t, round(v, des) if des else round(v), "M") for t, v in aktivita_mesice(akt, pole, min_dni=1 if pole == "vo2max" else 5)]
        g = svg_graf(body, jedn)
        if g:
            grafy.append(f'<h3 class="graf-h">{e(nazev)}</h3>' + g)
    if not karty:
        return ""
    posl = max(dny)
    stare = (DNES - jako_datum(posl)).days > 30
    return ('<style>.akt-k{display:grid;grid-template-columns:repeat(auto-fill,minmax(130px,1fr));gap:8px;margin:0 0 8px;padding:0;list-style:none}'
            '.akt-k li{display:block;padding:10px 12px;border:1px solid var(--line);border-radius:8px}.akt-k li>span:first-child{display:block}'
            '.akt-k b{font-size:1.25rem}</style>'
            '<div class="panel" id="aktivita"><div class="ph"><h2>Z hodinek a telefonu</h2></div>'
            f'<p class="small muted" style="margin:0 0 8px"><span>Průměr za posledních 30 dní z aplikace Zdraví</span> · <span>poslední den</span> {datum(posl)}</p>'
            f'<ul class="akt-k">{"".join(karty)}</ul>'
            + ('<p class="small ch-varov" style="margin:8px 0 0">Data jsou starší než měsíc. Pro aktuální čísla udělejte v iPhonu nový export ze Zdraví a dejte ho Claudovi.</p>' if stare else "")
            + "".join(grafy)
            + '<p class="small muted" style="margin:8px 0 0">Grafy ukazují měsíční průměry za poslední rok. Hodinky a telefon měří přibližně – '
              'sledujte hlavně vývoj, ne jedno číslo. Klidový tep a variabilita tepu se liší člověk od člověka; náhlou velkou změnu, '
              'která se nevysvětlí nemocí nebo tréninkem, proberte s lékařem.</p></div>')


# grafy (laboratoř, obvod pasu) se kreslí v prohlížeči v opravdové šířce – na telefonu i na širokém panelu stejně velké písmo
JS_GRAF = """<script>
(function(){
const fmt=s=>{const p=s.split('-').map(Number);if(p.length===2)return p[1]+'/'+p[0];return evDat(p[0],p[1],p[2]||1)};
const t=s=>{const p=s.split('-').map(Number);return Date.UTC(p[0],(p[1]||1)-1,p[2]||1)};
""" + JS_ESC + """
const MALO='Méně než 2 měření v letech';
const cz=(v,d)=>{const r=(Math.round(v*Math.pow(10,d))/Math.pow(10,d)).toFixed(d);return (d?r:r.replace(/\B(?=(\d{3})+(?!\d))/g,'\u202f')).replace('.',EVD)};   /* 7 861 – tisíce úzkou mezerou */
function kresli(box){const W=box.clientWidth;if(!W)return;const G=JSON.parse(box.querySelector('script').textContent),pe=box.querySelector('.graf-p'),O=window.evidoObdobi;const b=box.classList.contains('obd')&&O?G.b.filter(x=>{const y=+x[0].slice(0,4);return y>=O.a&&y<=O.b}):G.b;box.querySelectorAll('svg,.graf-msg').forEach(el=>el.remove());if(b.length<2){if(O&&box.classList.contains('obd'))box.insertAdjacentHTML('beforeend','<p class="graf-msg muted small">'+MALO+' '+O.a+'–'+O.b+'.</p>');return}
 const H=W<480?190:210,x1=W-16,y0=20,y1=H-28,spol=box.classList.contains('obd')&&O&&O.t0!=null;let x0=40;
 const ys=b.map(x=>x[1]).concat([G.lo,G.hi].filter(v=>v!==null));let ymin=Math.min(...ys),ymax=Math.max(...ys);if(ymin===ymax){ymin-=1;ymax+=1}
 const pad=(ymax-ymin)*0.18;ymin-=pad;ymax+=pad;
 /* osa Y: zaokrouhlené kroky 1-2-5 (ne 1,00 / 1,13 / 1,25) */
 const kr=(()=>{const x=(ymax-ymin)/3,p=Math.pow(10,Math.floor(Math.log10(x))),f=x/p;return (f<1.5?1:f<3?2:f<7?5:10)*p})(),dec=Math.max(0,-Math.floor(Math.log10(kr)+1e-9));
 const tik=[];for(let v=Math.ceil(ymin/kr)*kr;v<=ymax+1e-9;v+=kr)tik.push(+v.toFixed(6));
 x0=Math.max(40,12+7*Math.max(...tik.map(v=>cz(v,dec).length)));   /* osa Y: místo i pro „10 000“ */
 const t0=spol?O.t0:t(b[0][0]),t1=spol?Math.max(O.t1,t(b[b.length-1][0])):t(b[b.length-1][0]),X=s=>x0+14+(x1-x0-28)*((t(s)-t0)/((t1-t0)||1)),Y=v=>y1-(y1-y0)*((v-ymin)/(ymax-ymin));
 let s='<svg width="'+W+'" height="'+H+'" viewBox="0 0 '+W+' '+H+'" class="graf" aria-hidden="true">';const prek=[];   /* popisek normy – popisky hodnot se mu vyhnou */
 if(pe){const h_=G.hi!==null?Y(G.hi):y0,d_=G.lo!==null?Y(G.lo):y1,wn=pe.textContent.length*6.2;
  /* popisek pásma nesmí sedět na bodu: vlevo nad/pod hranou pásma, jinak totéž vpravo (úzký graf v telefonu) */
  const volno=(y,r)=>y>y0+8&&y<y1-2&&!b.some(x=>{const px=X(x[0]);return(r?px>x1-wn-18:px<x0+wn+32)&&Math.abs(Y(x[1])-y+4)<16});
  const v=[[d_-7,0],[h_+13,0],[d_+14,0],[h_-6,0],[d_-7,1],[h_+13,1],[d_+14,1],[h_-6,1]].find(([y,r_])=>volno(y,r_))||[d_-h_>22?d_-7:h_+13,0],ty=v[0],tx=v[1]?x1-6:x0+20;
  s+='<rect x="'+(x0+14)+'" y="'+h_+'" width="'+(x1-x0-28)+'" height="'+Math.max(0,d_-h_)+'" class="pasmo"/><text x="'+tx+'" y="'+ty+'" class="pasmo-t"'+(v[1]?' text-anchor="end"':'')+'>'+esc(pe.textContent)+'</text>';
  prek.push([v[1]?tx-wn/2:tx+wn/2,ty,wn])}
 tik.forEach(v=>{const txt=cz(v,dec);if(Y(v)<y0-4||Y(v)>y1+4)return;s+='<line x1="'+x0+'" x2="'+x1+'" y1="'+Y(v)+'" y2="'+Y(v)+'" class="mrizka"/><text x="'+(x0-6)+'" y="'+(Y(v)+4)+'" class="osa" text-anchor="end">'+txt+'</text>'});
 const pts=b.map(x=>X(x[0])+','+Y(x[1])).join(' ');
 if(!spol&&!pe)s+='<polygon class="plocha" points="'+X(b[0][0])+','+y1+' '+pts+' '+X(b[b.length-1][0])+','+y1+'"/>';
 for(let i=0;i<b.length-1;i++)s+='<polyline class="cara'+(b[i][2]==='O'||b[i+1][2]==='O'?' odhad':'')+'" points="'+X(b[i][0])+','+Y(b[i][1])+' '+X(b[i+1][0])+','+Y(b[i+1][1])+'"/>';
 /* všechny popisky jedné řady se stejným počtem desetin (1,2 a 1,25 → 1,20 a 1,25) */
 const nd=Math.min(3,Math.max(0,...G.b.map(x=>{const q=String(x[1]).split('.');return q[1]?q[1].length:0})));
 b.forEach((x,i)=>{const posl=i===b.length-1,mimo=x[2]==='H'||x[2]==='L',hod=(x[2]==='O'?'≈':'')+cz(x[1],nd);
  s+='<circle cx="'+X(x[0])+'" cy="'+Y(x[1])+'" r="'+(posl?5.5:3.5)+'" class="bod'+(mimo?' mimo':'')+(x[2]==='O'?' odhad':'')+(posl?' posl':'')+'"><title>'+fmt(x[0])+': '+hod+' '+esc(G.j)+'</title></circle>';
  });
 /* popisky hodnot: od posledního bodu, nad bod, jinak pod něj; vynechat jen když se nevejde nikam */
 const pl=prek.slice();for(let i=b.length-1;i>=0;i--){const x=b[i],posl=i===b.length-1;if(!posl&&b.length>6)continue;
  const hod=(x[2]==='O'?'≈':'')+cz(x[1],nd),cx=X(x[0]),cy=Y(x[1]),w=hod.length*7+6;
  const ok=y=>y-12>0&&y<H-20&&!pl.some(q=>Math.abs(q[0]-cx)<(q[2]+w)/2&&Math.abs(q[1]-y)<14)&&!b.some((p,j)=>j!==i&&Math.abs(X(p[0])-cx)<w/2+5&&Math.abs(Y(p[1])-(y-4))<10);
  const ty=[cy-10,cy+19].find(ok);if(ty===undefined)continue;pl.push([cx,ty,w]);
  s+='<text x="'+cx+'" y="'+ty+'" class="hodn'+(posl?' posl':'')+'" text-anchor="middle">'+hod+'</text>'}
 if(spol&&O.z){const XT=tt=>x0+14+(x1-x0-28)*((tt-t0)/((t1-t0)||1));O.z.forEach(([tt,l])=>{const xx=XT(tt);s+='<line x1="'+xx+'" x2="'+xx+'" y1="'+y1+'" y2="'+(y1+4)+'" class="mrizka"/><text x="'+xx+'" y="'+(H-8)+'" class="osa" text-anchor="'+(xx>W-20?'end':'middle')+'">'+l+'</text>'});box.insertAdjacentHTML('beforeend',s+'</svg>');return}
 /* popisky osy X: od posledního měření doleva, jen když se nepřekrývají (šířka podle textu); úzký graf = měsíc/rok */
 const fx=d=>W<480?(p=>p[1]+'/'+p[0])(d.split('-').map(Number)):fmt(d);let lev=Infinity;
 b.map(x=>x[0]).reverse().forEach(d=>{const x=X(d),w=fx(d).length*6.6,an=x+w/2>W-2?'end':x-w/2<2?'start':'middle',l=an==='end'?x-w:an==='start'?x:x-w/2,r=l+w;
  if(r+10>lev||l<0)return;lev=l;s+='<text x="'+x+'" y="'+(H-8)+'" class="osa" text-anchor="'+an+'">'+fx(d)+'</text>'});
 box.insertAdjacentHTML('beforeend',s+'</svg>')}
function vse(){document.querySelectorAll('.graf-box').forEach(box=>{kresli(box);let w=box.clientWidth;
 if(window.ResizeObserver)new ResizeObserver(()=>{if(box.clientWidth!==w){w=box.clientWidth;kresli(box)}}).observe(box)})}
document.addEventListener('evido-obdobi',()=>document.querySelectorAll('.graf-box.obd').forEach(kresli));
document.addEventListener('evido-nova',vse);
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',vse);else vse();
})();
</script>"""

# graf váhy se kreslí v prohlížeči, aby šlo měnit období; data jsou v <script type="application/json" id="vaha-data">
JS_VAHA = """<script>
(function(){
const D=JSON.parse(document.getElementById('vaha-data').textContent);
const box=document.getElementById('vaha-graf'),od=document.getElementById('vaha-od'),doo=document.getElementById('vaha-do');
const PUV={doklad:'od lékaře',zprava:'od lékaře',pamet:'vaše odpověď',odhad:'odhad'};
const ND=D.body.some(x=>Math.round(x[1]*10)%10)?1:0,cz=v=>(Math.round(v*10)/10).toFixed(ND).replace('.',EVD);   /* stejný počet desetin u všech popisků */
const fmt=s=>{const p=s.split('-');return p.length===3?evDat(p[0],p[1],p[2]):p.length===2?(+p[1])+'/'+p[0]:s};
const t=s=>{const p=s.split('-').map(Number);return Date.UTC(p[0],(p[1]||1)-1,p[2]||1)};
function draw(){
 let a=+od.value,b=+doo.value;if(a>b){[a,b]=[b,a];od.value=a;doo.value=b}
 window.evidoObdobi={a:a,b:b};const ozn=()=>document.dispatchEvent(new CustomEvent('evido-obdobi'));
 const body=D.body.filter(x=>{const y=+x[0].slice(0,4);return y>=a&&y<=b});
 if(body.length<2){box.innerHTML='<p class="muted small">V letech '+a+'–'+b+' jsou méně než 2 vážení. Zkuste delší období.</p>';ozn();return}
 if(!box.clientWidth)return;const W=box.clientWidth,H=W<480?230:270,x0=40,x1=W-16,y0=24,y1=H-30,vals=body.map(x=>x[1]);
 let lo=Math.min(...vals),hi=Math.max(...vals);
 /* cíl (jídelníček → nastaveni): cílová čára + plánovaná cesta (hubnutí/přibírání), nebo pásmo udržení; jen když cíl začal v období */
 const C=D.cil,cv=!!C&&t(C.od)<Math.min(Date.UTC(b,11,31),Date.now());
 if(cv)(C.typ==='u'?[C.cil-C.p,C.cil+C.p]:[C.cil,C.start]).forEach(v=>{lo=Math.min(lo,v);hi=Math.max(hi,v)});
 const hr=D.hr.filter(h=>h[0]>=lo-6&&h[0]<=hi+6);  /* hranici ukázat, jen když je blízko dat – jinak by graf zploštila; hodnoty jsou pod grafem */
 hr.forEach(h=>{lo=Math.min(lo,h[0]);hi=Math.max(hi,h[0])});
 const pad=(hi-lo)*0.18||2,ymin=lo-pad,ymax=hi+pad,t0=Date.UTC(a,0,1),tn=Math.min(Date.UTC(b,11,31),Date.now());
 /* plán do budoucna: období končí letoškem a cíl má být dosažen později → osa pokračuje k datu cíle (nejvýš rok dopředu) */
 const bud=cv&&C.typ!=='u'&&b===D.dnes&&t(C.konec)>tn,t1=bud?Math.min(t(C.konec),Date.now()+365*864e5):tn,b2=new Date(t1).getUTCFullYear();
 const X=s=>x0+14+(x1-x0-28)*((t(s)-t0)/((t1-t0)||1)),Y=v=>y1-(y1-y0)*((v-ymin)/(ymax-ymin));
 let s='<svg width="'+W+'" height="'+H+'" viewBox="0 0 '+W+' '+H+'" class="graf vg" role="img" aria-label="Vývoj váhy '+a+'–'+b+(cv?'; '+C.a:'')+'">';
 if(bud){const xn=x0+14+(x1-x0-28)*((tn-t0)/((t1-t0)||1));s+='<rect x="'+xn+'" y="'+(y0-6)+'" width="'+Math.max(0,x1-xn)+'" height="'+(y1-y0+6)+'" class="vc-bud"/><line x1="'+xn+'" x2="'+xn+'" y1="'+(y0-6)+'" y2="'+y1+'" class="vc-dnes"/>'
  +'<text x="'+(xn+6)+'" y="'+(y0+6)+'" class="vc-t2">'+C.t.plan+'</text>'}
 [ymin+pad,(ymin+ymax)/2,ymax-pad].forEach(v=>{s+='<line x1="'+x0+'" x2="'+x1+'" y1="'+Y(v)+'" y2="'+Y(v)+'" class="mrizka"/><text x="'+(x0-6)+'" y="'+(Y(v)+4)+'" class="osa" text-anchor="end">'+Math.round(v)+'</text>'});
 hr.forEach(h=>{s+='<line x1="'+x0+'" x2="'+x1+'" y1="'+Y(h[0])+'" y2="'+Y(h[0])+'" class="hranice '+h[2]+'"/>'}); /* popisek hranice (např. „obezita od 98,3 kg“) nesmí zakrýt bod ani jeho hodnotu: zkusí vlevo/vpravo, nad/pod čarou */
 const zakryje=(l,r,y)=>body.some(x=>{const px=X(x[0]),py=Y(x[1]);return px>l-8&&px<r+8&&(Math.abs(py-(y-4))<12||Math.abs(py-10-y)<13)});
 let pop='';hr.forEach(h=>{const w=h[1].length*6.4,yn=Y(h[0])-6,yp=Y(h[0])+15,pr=h[2]==='nadv';
  const kand=(h[2]==='podv'?[yp,yn]:[yn,yp]).flatMap(y=>pr?[[1,y],[0,y]]:[[0,y],[1,y]]);
  const v=kand.find(([r,y])=>!zakryje(r?x1-4-w:x0+5,r?x1-4:x0+5+w,y))||kand[0];
  pop+='<text x="'+(v[0]?x1-4:x0+5)+'" y="'+v[1]+'" class="hranice-t '+h[2]+'"'+(v[0]?' text-anchor="end"':'')+'>'+h[1]+'</text>'});
 if(cv){const XT=tt=>x0+14+(x1-x0-28)*((tt-t0)/((t1-t0)||1)),tod=t(C.od),tk=t(C.konec),a_=Math.max(t0,tod);
  if(C.typ==='u'){const yh=Y(C.cil+C.p),yd=Y(C.cil-C.p),xa=XT(a_);s+='<rect x="'+xa+'" y="'+yh+'" width="'+Math.max(0,x1-xa)+'" height="'+Math.max(0,yd-yh)+'" class="vc-pas"/>';const kon=xa>x1-160;pop+='<text x="'+(kon?x1-4:Math.max(x0+5,xa+4))+'" y="'+(yh-6)+'" class="vc-t"'+(kon?' text-anchor="end"':'')+'>'+C.t.pas+'</text>'}
  else{const val=tt=>tt>=tk?C.cil:C.start+(C.cil-C.start)*(tt-tod)/((tk-tod)||1),pp=[a_];if(tk>a_&&tk<t1)pp.push(tk);pp.push(t1);
   s+='<line x1="'+x0+'" x2="'+x1+'" y1="'+Y(C.cil)+'" y2="'+Y(C.cil)+'" class="vc-cil"/><polyline class="vc-plan" points="'+pp.map(tt=>XT(tt)+','+Y(val(tt))).join(' ')+'"/>';
   pop+='<text x="'+(x0+5)+'" y="'+(C.typ==='z'?Y(C.cil)+15:Y(C.cil)-6)+'" class="vc-t">'+C.t.cil+'</text>';
   /* kdy plán dojde k cíli – jen když je to v zobrazeném období (budoucnost: osa prodloužená výše) */
   if(tk>Date.now()&&tk>a_&&tk<=t1){const xk=XT(tk),kon=xk>x1-150;s+='<circle cx="'+xk+'" cy="'+Y(C.cil)+'" r="4.5" class="vc-kon"/>';
    pop+='<text x="'+(kon?xk:xk+8)+'" y="'+(C.typ==='z'?Y(C.cil)+15:Y(C.cil)-8)+'" class="vc-t"'+(kon?' text-anchor="end"':'')+'>'+C.t.kon+'</text>'}}}
 for(let i=0;i<body.length-1;i++){const o=body[i][2]==='odhad'||body[i+1][2]==='odhad';s+='<polyline class="cara'+(o?' odhad':'')+'" points="'+X(body[i][0])+','+Y(body[i][1])+' '+X(body[i+1][0])+','+Y(body[i+1][1])+'"/>'}
 body.forEach((x,i)=>{const posl=i===body.length-1,p=x[2];
  const cls='bod'+(posl?' posl':'');  /* původ (vaše odpověď, odhad) jen v title – bod vypadá jako v Laboratoři, poslední plný a větší */
  s+='<circle cx="'+X(x[0])+'" cy="'+Y(x[1])+'" r="'+(posl?5.5:4)+'" class="'+cls+'"><title>'+fmt(x[0])+': '+cz(x[1])+' kg ('+(PUV[p]||p)+')</title></circle>';
  if(posl||X(body[i+1][0])-X(x[0])>=26){const px=X(x[0]),py=Y(x[1]),tx=(p==='odhad'?'≈':'')+cz(x[1]),w=tx.length*7.2+4;
   /* popisek nad bodem; když by zakryl sousední bod (nebo trčel nad plochu), dá se pod něj */
   const kryje=yy=>yy-12<y0-20||body.some((z,k)=>k!==i&&Math.abs(X(z[0])-px)<w/2+5&&Y(z[1])>yy-16&&Y(z[1])<yy+6)
    ||hr.some(h=>{const yl=Y(h[0]);return yl>yy-13&&yl<yy+4});   /* ani čára hranice (obezita…) nesmí popisek přeškrtnout */
   const ty=kryje(py-10)&&!kryje(py+20)?py+20:py-10;
   s+='<text x="'+px+'" y="'+ty+'" class="hodn'+(posl?' posl':'')+'" text-anchor="'+(px>x1-w/2?'end':'middle')+'">'+tx+'</text>'}});
 s+=pop;
 /* značky osy: roky (období ≥ 2 roky), jinak měsíce po 1/2/3/6 – aby se popisky nepřekrývaly */
 const sir=x1-x0-28,zn=[],let_=(t1-t0)/31557600000;
 if(let_>=2){const k=Math.max(1,Math.ceil((b2-a+1)*44/sir));for(let r=a;r<=b2;r+=k)zn.push([Date.UTC(r,0,1),String(r)])}
 else{const mes=Math.max(1,Math.round(let_*12)),k=[1,2,3,6,12].find(q=>sir/(mes/q)>=44)||12;for(let r=a;r<=b2;r++)for(let m=0;m<12;m+=k){const tt=Date.UTC(r,m,1);if(tt<=t1)zn.push([tt,m===0||!zn.length?String(r):new Date(tt).toLocaleDateString(EVLOC,{month:'short',timeZone:'UTC'}).replace('.','')])}}
 const XT=tt=>x0+14+sir*((tt-t0)/((t1-t0)||1));
 zn.forEach(([tt,l])=>{const xx=XT(tt);s+='<line x1="'+xx+'" x2="'+xx+'" y1="'+y1+'" y2="'+(y1+4)+'" class="mrizka"/><text x="'+xx+'" y="'+(H-10)+'" class="osa" text-anchor="'+(xx>W-20?'end':'middle')+'">'+l+'</text>'});
 box.innerHTML=s+'</svg>';window.evidoObdobi.t0=t0;window.evidoObdobi.t1=t1;window.evidoObdobi.z=zn;ozn();
}
od.addEventListener('change',draw);doo.addEventListener('change',draw);draw();
let sirka=box.clientWidth;if(window.ResizeObserver)new ResizeObserver(()=>{if(box.clientWidth!==sirka){sirka=box.clientWidth;draw()}}).observe(box);
})();
</script>"""


def obdobi_ovladani(rmin, dnes_rok, vychozi_let=5):
    """Výběr období od–do (roky) pro grafy s třídou obd (svg_graf(..., obdobi=True)); výchozí posledních 5 let – stejně jako u váhy."""
    rmin = min(rmin, dnes_rok)
    od_vych = max(rmin, dnes_rok - vychozi_let)
    moz = lambda sel: "".join(f'<option value="{r}"{" selected" if r == sel else ""}>{r}</option>' for r in range(rmin, dnes_rok + 1))
    return (f'<div class="vrozsah noprint"><label>od <select id="obd-od">{moz(od_vych)}</select></label><label>do <select id="obd-do">{moz(dnes_rok)}</select></label></div>'
            "<script>{const o=document.getElementById('obd-od'),d=document.getElementById('obd-do');"
            "const u=()=>{let a=+o.value,b=+d.value;if(a>b){[a,b]=[b,a];o.value=a;d.value=b}window.evidoObdobi={a:a,b:b};"
            "document.dispatchEvent(new CustomEvent('evido-obdobi'))};o.onchange=u;d.onchange=u;window.evidoObdobi={a:+o.value,b:+d.value};"
            "if(document.readyState!=='loading')u()}</script>")


def graf_vaha(body, hranice, dnes_rok, vychozi_let=5, cil=None):
    """body = [(datum 'RRRR-MM-DD', kg, puvod)], hranice = [(kg, popisek, třída)] → ovládání období + graf (kreslí JS_VAHA).
    cil = výsledek cil_vahy() nebo None: graf pak ukáže cílovou váhu a plánovanou cestu, pod ním legendu a stav jednou větou."""
    body = sorted(body)
    stav = cil_stav_html(cil) if cil else ""
    if not body:
        return ('<p class="muted small">Zatím žádné vážení. Zvažte se a řekněte Claudovi, kolik vážíte – graf ukáže vývoj od dvou vážení.</p>') + stav
    if len(body) < 2:
        return ('<p class="muted small">Graf potřebuje aspoň 2 vážení – zatím je jedno. Zvažte se znovu za pár týdnů; víte-li, kolik jste vážil(a) '
                'dřív (třeba před rokem), řekněte to Claudovi – zapíše to jako odhad a graf ukáže vývoj.</p>') + stav
    rmin = int(body[0][0][:4])
    od_vych = max(rmin, dnes_rok - vychozi_let)
    if cil:   # s cílem začne graf rokem začátku cíle – cesta k cíli je pak čitelná (starší roky jdou vybrat)
        od_vych = max(rmin, min(dnes_rok, int(cil["g"]["od"][:4])))
    moznosti = lambda sel: "".join(f'<option value="{r}"{" selected" if r == sel else ""}>{r}</option>' for r in range(rmin, dnes_rok + 1))
    data = json.dumps({"body": body, "hr": hranice, "min": rmin, "dnes": dnes_rok, "cil": cil["g"] if cil else None},
                      ensure_ascii=False).replace("</", "<\\/")
    # výchozí období = posledních 5 let (nebo vše, je-li dat méně); bez tlačítek „5 let / 10 let / Vše“ – stačí výběr od–do
    return (f'<div class="vrozsah"><label>od <select id="vaha-od">{moznosti(od_vych)}</select></label><label>do <select id="vaha-do">{moznosti(dnes_rok)}</select></label></div>'
            f'<div id="vaha-graf" aria-live="polite"></div>' + (cil_legenda_html(cil) if cil else "") + stav
            + f'<script type="application/json" id="vaha-data">{data}</script>{JS_VAHA}')


# Váha proti cíli (jidelnicek.json → položka „cil“ → nastaveni: vaha_start, vaha_cil, od, kg_tyden – reference/data.md).
# Tempo: výchozí 0,5 kg týdně, nejvýš 1 kg (SKILL.md → Cíle; NHS: zpočátku asi 0,5–1 kg týdně). Úprava podle vývoje
# (text cíle jídelníčku): neubývá-li váha 3 týdny, ubrat asi 150 kcal denně; ubývá-li víc než 1 kg týdně, přidat. Při
# přibírání obráceně. Udržení = pásmo ±2 kg kolem cílové váhy – rozhodnutí webu, aby běžné výkyvy z jednoho dne na druhý
# (voda, jídlo) nevypadaly jako změna; pod/nad pásmem web nic nepočítá, jen pošle za Claudem.
CIL_TEMPO = 0.5
CIL_TEMPO_MAX = 1.0
CIL_PASMO = 2.0


def cil_vahy(n, vahy, dnes):
    """n = nastaveni z jídelníčku, vahy = měření váhy (seřazená) → None (cíl bez čísel) nebo
    {g: data pro JS_VAHA, veta: stav jednou větou, uroven: ok/warn/info, fakta: věta s čísly, typ: z/p/u, posl, cil}."""
    if not isinstance(n, dict):
        return None
    typ = NAST_CIL.get(n.get("cil"))
    cil, od = n.get("vaha_cil"), n.get("od")
    if typ is None or not isinstance(cil, (int, float)) or isinstance(cil, bool) or not (isinstance(od, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", od)):
        return None
    try:
        d_od = jako_datum(od)
    except ValueError:
        return None
    # vážení od začátku cíle (měsíční údaje a odhady se do hodnocení nepočítají)
    body = [(jako_datum(m["datum"]), m["hodnota"]) for m in vahy
            if len(str(m.get("datum"))) == 10 and m["datum"] >= od and m.get("puvod") != "odhad"]
    start = n.get("vaha_start")
    if not isinstance(start, (int, float)) or isinstance(start, bool):
        pred = [m["hodnota"] for m in vahy if str(m.get("datum")) <= od]
        start = pred[-1] if pred else (body[0][1] if body else cil)
    tempo = n.get("kg_tyden")
    tempo = tempo if isinstance(tempo, (int, float)) and not isinstance(tempo, bool) and 0 < tempo <= CIL_TEMPO_MAX else CIL_TEMPO
    smer = -1 if typ == "z" else 1   # směr, kterým se má váha hýbat
    if typ != "u" and (cil - start) * smer <= 0:   # cíl na špatné straně startu – kontrola.py to hlásí; graf jen bez plánu
        typ_g = "u"
    else:
        typ_g = typ
    tydny_cesta = abs(cil - start) / tempo if typ_g != "u" else 0
    konec = d_od + dt.timedelta(days=round(tydny_cesta * 7))
    kg = lambda x: cislo(round(x, 1))
    pasmo = (round(cil - CIL_PASMO, 1), round(cil + CIL_PASMO, 1))
    g = {"typ": typ_g, "od": od, "konec": konec.isoformat(), "start": start, "cil": cil, "p": CIL_PASMO,
         "t": {"cil": f"cíl {kg(cil)} kg", "pas": f"udržet {kg(pasmo[0])}–{kg(pasmo[1])} kg", "plan": "plán",
               "kon": f"cíl kolem {datum(konec.isoformat())}"},
         "a": (f"cíl {kg(cil)} kg, plán {kg(tempo)} kg týdně od {datum(od)}" if typ_g != "u" else f"pásmo udržení {kg(pasmo[0])}–{kg(pasmo[1])} kg")}
    v = {"g": g, "typ": typ_g, "cil": cil, "tempo": tempo, "start": start, "od": od, "konec": konec, "pasmo": pasmo,
         "posl": body[-1][1] if body else None}
    zh = typ == "z"
    if len(body) < 2:
        v.update(uroven="info", veta="Zatím málo vážení – važte se ráno 1–2× týdně.",
                 fakta=f"Graf a stav se ukážou od dvou vážení po začátku cíle ({datum(od)}).")
        return v
    d_posl, posl = body[-1]
    if typ_g == "u":
        if pasmo[0] <= posl <= pasmo[1]:
            v.update(uroven="ok", veta=f"Váha se drží v pásmu {kg(pasmo[0])}–{kg(pasmo[1])} kg – tak dál.")
        else:
            v.update(uroven="warn", veta=f"Váha je {'nad' if posl > pasmo[1] else 'pod'} pásmem {kg(pasmo[0])}–{kg(pasmo[1])} kg – "
                                         "řekněte Claudovi, ať zásady stravy upraví.")
        v["fakta"] = f"Naposledy {kg(posl)} kg ({datum(d_posl.isoformat())}), udržet {kg(cil)} kg ± {kg(CIL_PASMO)} kg."
        return v
    zbyva = (cil - posl) * smer   # kladné = ještě kus cesty
    ubylo = (posl - start) * smer   # kladné = správným směrem
    zmena = round(posl - start, 1)
    v["fakta"] = (f"Naposledy {kg(posl)} kg ({datum(d_posl.isoformat())}), "
                  + (f"od začátku {'−' if zmena < 0 else '+'}{kg(abs(zmena))} kg" if zmena else "od začátku beze změny")
                  + (f", do cíle {kg(cil)} kg zbývá {kg(zbyva)} kg. Plán {kg(tempo)} kg týdně – "
                     + ("cíl zhruba " if konec >= dnes else "plán počítal s cílem kolem ") + f"{datum(konec.isoformat())}." if zbyva > 0 else "."))
    if zbyva <= 0:
        v.update(uroven="ok", veta=f"Cíl {kg(cil)} kg je splněný – řekněte Claudovi, ať zásady stravy přepočítá na udržení váhy.")
        return v

    def tempo_od(dny):   # posun správným směrem za týden od posledního vážení, které je aspoň `dny` dní před posledním
        ref = [b for b in body if (d_posl - b[0]).days >= dny]
        if not ref:
            return None
        d0, w0 = ref[-1]
        return (posl - w0) * smer / ((d_posl - d0).days / 7)
    t1, t3 = tempo_od(7), tempo_od(21)
    sloveso = "Hubnete" if zh else "Přibíráte"
    if t1 is not None and t1 > CIL_TEMPO_MAX:
        v.update(uroven="warn", veta=f"{sloveso} rychleji než {kg(CIL_TEMPO_MAX)} kg týdně – {'přidejte' if zh else 'uberte'} trochu jídla.")
    elif t3 is not None and t3 * 3 < 0.3:   # za 3 týdny se váha skoro nepohnula (méně než 0,3 kg)
        v.update(uroven="warn", veta=f"Poslední 3 týdny váha {'neubývá' if zh else 'nepřibývá'} – zkuste {'ubrat' if zh else 'přidat'} asi 150 kcal denně.")
    else:
        tydny = max(0, (d_posl - d_od).days) / 7
        plan_ubylo = min(tempo * tydny, abs(cil - start))
        if ubylo <= 0:
            v.update(uroven="info", veta=f"Váha se zatím nehýbe – když to vydrží 3 týdny, {'uberte' if zh else 'přidejte'} asi 150 kcal denně.")
        elif ubylo > plan_ubylo + 1:
            v.update(uroven="ok", veta=f"Jdete rychleji, než plán počítá – v pořádku, dokud to není víc než {kg(CIL_TEMPO_MAX)} kg týdně.")
        elif ubylo >= plan_ubylo - 1:
            v.update(uroven="ok", veta="Jdete podle plánu.")
        else:
            v.update(uroven="info", veta="Jdete pomaleji než plán, ale správným směrem.")
    return v


def tempo_vahy(vahy, dni=182):
    """Skutečná změna váhy v kg za týden: poslední měření proti nejstaršímu za posledních ~`dni` dní (aspoň 4 týdny) – jinak None."""
    vahy = [m for m in vahy if len(str(m.get("datum"))) >= 7 and m.get("puvod") != "odhad"]
    if len(vahy) < 2:
        return None
    dd = lambda m: jako_datum(str(m["datum"]) + ("-15" if len(str(m["datum"])) == 7 else ""))
    d1 = dd(vahy[-1])
    ref = [m for m in vahy if 28 <= (d1 - dd(m)).days <= dni]
    if not ref:
        return None
    return (vahy[-1]["hodnota"] - ref[0]["hodnota"]) / ((d1 - dd(ref[0])).days / 7)


def cil_stav_html(c):
    """Stav cíle pod grafem váhy: věta (Fluent MessageBar – ikona + text, barva není jediný nositel) a čísla."""
    ik = {"ok": "shield", "warn": "info", "info": "info"}[c["uroven"]]
    return (f'<div class="vc-stav {c["uroven"]}" role="status">{ikona(ik)}<p><b>{e(c["veta"])}</b> '
            f'<span class="vc-fakta">{e(c["fakta"])}</span></p></div>')


def cil_legenda_html(c):
    """Legenda pod grafem (textová obdoba čar v grafu – i pro čtečky, které graf přeskočí)."""
    sw = lambda cls: f'<svg viewBox="0 0 24 8" aria-hidden="true"><line x1="1" x2="23" y1="4" y2="4" class="{cls}"/></svg>'
    if c["typ"] == "u":
        polozky = [f'<span class="vc-sw-pas" aria-hidden="true"></span>udržet {cislo(c["pasmo"][0])}–{cislo(c["pasmo"][1])} kg']
    else:
        polozky = [sw("vc-plan") + f'plán {cislo(round(c["tempo"], 1))} kg týdně od {datum(c["od"])}', sw("vc-cil") + f'cíl {cislo(c["cil"])} kg']
        if c["konec"] > DNES:   # osa grafu pokračuje do budoucna k datu cíle (nejvýš rok)
            polozky.append(f'<span class="vc-sw-bud" aria-hidden="true"></span>plán do budoucna – cíl zhruba {datum(c["konec"].isoformat())}')
    return '<ul class="vc-leg"><li>' + sw("cara") + 'vaše váha</li>' + "".join(f"<li>{p}</li>" for p in polozky) + '</ul>'


# „Co kdyby…“ – simulátor rizika cukrovky (FINDRISC, Lindström 2003, verze 0–26). Počítá se v prohlížeči; texty jsou
# v HTML (skryté šablony), aby je přeložil preklad.py. Data: poslední FINDRISC v hodnoceni.json (body za věci, které
# nejdou změnit – rodina, léky na tlak, dřívější vysoký cukr), poslední váha a pas, výška a věk z profilu.
# Výsledek simulace = velké číslo, štítek pásma, stupnice (stupnice()) a srovnání Teď / Se změnami (sto_box()) –
# žádné ilustrace (srdíčka, postavičky, police, sklenice, 100 teček): reference/design.md → Simulace.
CSS_VIZ = (
    # „Teď / Se změnami“: kolik ze 100 lidí jako vy (reference/design.md → Simulace) – jen čísla, žádný obrázek 100 lidí
    ".sto-v{margin:6px 0 0!important;color:var(--ink-2)}"
    # srovnání v jednom řádku: Teď (menší, šedé) → Se změnami (hlavní číslo) + štítek změny; vždy stejné rozvržení
    ".tz{display:flex;flex-wrap:wrap;align-items:flex-end;gap:6px 12px;margin:16px 0 0}.tz.tz-hl{margin:0}"
    ".tz-c{display:flex;flex-direction:column;gap:4px;min-width:0}.tz-l{font-size:.875rem;color:var(--ink-2);white-space:nowrap}"
    ".tz-n{font-size:1.5rem;font-weight:600;line-height:1;font-variant-numeric:tabular-nums;white-space:nowrap}.tz-u{font-size:.875rem;font-weight:600;margin-left:.15em}"
    ".tz-t .tz-n{color:var(--ink-2);font-weight:600}.tz-hl .tz-t .tz-n{font-size:1.5rem}"
    ".tz-a{font-size:1.25rem;line-height:1;color:var(--ink-2);padding-bottom:2px}.tz-hl .tz-a{padding-bottom:4px}"
    ".tz .tz-d{margin-left:auto;align-self:flex-end;white-space:nowrap}.tz-tx{display:none}"
    ".tz-lepsi .tz-z .tz-n{color:var(--ok)}.tz-horsi .tz-z .tz-n{color:var(--bad)}"
)
# „Teď / Se změnami“ (reference/design.md → Simulace): sto() vyplní v jednom řádku Teď (výchozí hodnoty) → Se změnami
# (posuvníky) a štítek „o X méně / víc“ (bez změny „beze změny“, jiný věk = text jv). Rozvržení se nemění, nic se neschovává.
# f = formát čísla, u = jednotka; rozdíl se počítá ze zobrazených (zaokrouhlených) čísel, aby štítek seděl s tím, co je vidět.
# Dřív mřížka srdíček, pak pruh 100 dílků, pak rámeček se dvěma řádky pod velkým číslem – číslo se četlo třikrát.
JS_STO = (r"""function sto(el,n,n0,f,u,jv){const N=el.querySelectorAll('.tz-n'),c=el.querySelector('.tz-d'),T=k=>el.querySelector('.tz-tx [data-k="'+k+'"]').cloneNode(true);
 const w=x=>{if(x===null||x===undefined)return['—'];const s=document.createElement('span');s.className='tz-u';s.textContent=u;return[f(x),s]};
 N[0].replaceChildren(...w(n0));N[1].replaceChildren(...w(n));
 const d=jv||n===null||n0===null||n===undefined||n0===undefined?0:Math.round((n-n0)*10)/10;
 c.className='chip ck-d tz-d '+(d<0?'down':d>0?'up':'neutral')+(jv?'':' sr');el.classList.toggle('tz-lepsi',d<0);el.classList.toggle('tz-horsi',d>0);
 if(jv){c.textContent=jv;return}if(!d){c.replaceChildren(T('b'));return}
 const t=T(d<0?'m':'v');t.querySelector('b').textContent=f(Math.abs(d));c.replaceChildren(t)}
""")


def stupnice(pasma, popisky, cls=""):
    """Vodorovná stupnice jako u Srdce a Tlaku (tl-sk): pasma = [(šířka, barva)], popisky = [(poloha 0–100 %, text)].
    Značku .tl-m (nastavená hodnota) a čárku .tl-dn (výchozí hodnota) posouvá JS panelu."""
    pr = "".join(f'<i style="flex-grow:{w};background:var(--{b});opacity:.35"></i>' for w, b in pasma)
    os_ = "".join(f'<span style="left:{x:g}%">{t}</span>' for x, t in popisky)
    return (f'<div class="tl-sk{(" " + cls) if cls else ""}" aria-hidden="true"><div class="tl-pr">{pr}</div>'
            f'<span class="tl-dn" hidden></span><span class="tl-m"></span><div class="tl-os">{os_}</div></div>')

def stav_pasu(pas_v, pohl, vyska):
    """Jedno hodnocení obvodu pasu pro celý web (Přehled i Tělo; reference/design.md → Stejný web pro všechny):
    muži ESC 2021 pod 94 cm, od 102 cm vysoko; ženy a neuvedené pohlaví podle poměru pas/výška (NICE NG246) – hranice
    pasu pro ženy zatím neověřené. → (stav, krátký popisek, poznámka)."""
    if pas_v is None:
        return "neutral", "změřit", "změřit páskou"
    if pohl == "muz":
        return (("ok", "v cíli") if pas_v < 94 else ("warn", "nad hranicí") if pas_v < 102 else ("bad", "vysoko")) + ("hranice ESC je 94 cm",)
    if isinstance(vyska, (int, float)) and vyska:
        w = pas_v / vyska
        return (("ok", "v cíli") if w < 0.5 else ("warn", "zvýšené riziko") if w < 0.6 else ("bad", "vysoké riziko")) + ("poměr pas/výška pod 0,5 (NICE)",)
    return "neutral", "viz Pas / výška", "doplňte výšku"


def zacni_tady(kouri, sbp, pas_v, p1, kroky, alk_davek, sezeni_h, ok):
    """Jedno pořadí „kde začít“ pro lákací kartu na Přehledu i kartu „Začněte tady“ na Simulaci (reference/design.md →
    Stejný web pro všechny): co je v datech nejdál od doporučení, hranice ze simulací, žádná nová čísla.
    ok = dostupné simulace {koureni, tlak, srdce, cukrovka, kroky}. → (id, štítek, věta, ikona) nebo None."""
    if kouri and ok.get("koureni"):
        return "koureni", "kouření", "Kouříte. Podívejte se, co přinese přestat – a jak záleží na tom, v kolika letech.", "pulse"
    if sbp and sbp >= 140 and (ok.get("tlak") or ok.get("srdce")):
        return ("srdce", f"tlak {sbp}", f"Horní tlak {sbp} mmHg je v pásmu vysokého tlaku (od 140). Vyzkoušejte, co by ho snížilo"
                + (" a co to udělá s rizikem infarktu a mrtvice." if ok.get("srdce") else "."), "heart")
    if ok.get("cukrovka") and pas_v:
        if pas_v >= p1:
            return "cukrovka", f"pas {cislo(round(pas_v))} cm", f"Pas nad {p1} cm přidává body k riziku cukrovky. Zkuste, kolik by vrátilo pár centimetrů dolů.", "drop"
        if p1 - pas_v <= 5:
            return ("cukrovka", f"pas {cislo(round(pas_v))} cm", f"Pas máte jen {cislo(p1 - pas_v)} cm pod hranicí {p1} cm. "
                    "Co by s rizikem cukrovky udělalo pár kil navíc – nebo 20 let?", "drop")
    if kroky and kroky < 7000 and ok.get("kroky"):
        return "kroky", f"{cislo(round(kroky))} kroků", "Méně než 7 000 kroků denně. Podívejte se, co by přineslo chodit víc.", "steps"
    if alk_davek is not None and alk_davek > 10:
        return "alkohol", f"{cislo(alk_davek)} dávek týdně", "Víc než 100 g alkoholu týdně. Podívejte se, co by přineslo pít méně.", "glass"
    if sezeni_h is not None and sezeni_h >= 8:
        return "sezeni", "sezení", "Sedíte 8 a víc hodin denně. Podívejte se, kolik pohybu to vyrovná.", "monitor"
    if ok.get("cukrovka"):
        return "cukrovka", "riziko cukrovky", "Posuňte váhou, pasem a pohybem a uvidíte, jak se mění vaše riziko cukrovky.", "drop"
    if ok.get("srdce"):
        return "srdce", "riziko infarktu a mrtvice", "Podívejte se na své riziko za 10 let i celoživotně – a co ho mění.", "heart"
    if ok.get("kroky"):
        return "kroky", "kroky", "Kolik kroků denně se vyplatí? Posuňte a uvidíte, jak se mění riziko.", "steps"
    return "sezeni", "sezení", "Kolik pohybu vyrovná sezení – a čas u obrazovky? Posuňte a uvidíte.", "monitor"


def stav_bmi(b):
    """Jedno hodnocení BMI pro celý web (WHO): podváha / v cíli / nadváha / obezita. → (stav, popisek)."""
    if b is None:
        return "neutral", "neuvedeno"
    return ("warn", "podváha") if b < 18.5 else ("ok", "v cíli") if b < 25 else ("warn", "nadváha") if b < 30 else ("bad", "obezita")


def sto_box(hl=False):
    """Jeden řádek Teď → Se změnami se štítkem změny – vyplní JS sto(el, n, n0, f, u, jv).
    hl = hlavní výsledek panelu: číslo Se změnami je velké číslo .kr-big (kopíruje ho karta i plovoucí souhrn)."""
    return (f'<div class="tz{" tz-hl" if hl else ""}"><div class="tz-c tz-t"><span class="tz-l">Teď</span><span class="tz-n"></span></div>'
            '<span class="tz-a" aria-hidden="true">→</span>'
            f'<div class="tz-c tz-z"><span class="tz-l">Se změnami</span><span class="tz-n{" kr-big" if hl else ""}"></span></div>'
            '<span class="chip ck-d tz-d neutral"></span>'
            '<span class="tz-tx" aria-hidden="true"><span data-k="m">o <b></b> méně</span><span data-k="v">o <b></b> víc</span>'
            '<span data-k="b">beze změny</span></span></div>')

CSS_SIM = (
    ".ck-grid{display:grid;grid-template-columns:minmax(0,5fr) minmax(0,6fr);gap:24px;align-items:stretch;margin-top:12px}"
    ".ck-lev{display:flex;flex-direction:column;gap:20px;min-width:0}@media (min-width:901px){.ck-lev>.ck-vysl{flex:1 0 auto}.ck-ovl{padding-top:12px}.ck-grid .ck-ovl>.ck-tip{margin-top:auto}#sim-sezeni .ck-ovl{display:contents}#sim-sezeni .ck-r{grid-row:1;padding-top:0}#sim-sezeni .ck-lev{grid-column:1/-1;grid-row:2}#sim-sezeni .ck-vysl .ck-tip{align-self:end;margin:16px 0 0}#sim-sezeni .ck-vysl{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.5fr);column-gap:32px;align-content:start}#sim-sezeni .ck-vysl>*{grid-column:1}#sim-sezeni .ck-vysl>div:not(.ck-hl){grid-column:2;grid-row:1/span 4;margin-top:0!important}#sim-kroky .ck-ovl{display:contents}#sim-kroky .ck-ovl>.ck-r{grid-column:1/-1;grid-row:1}#sim-kroky .ck-lev{grid-column:1;grid-row:2}#sim-kroky .ck-pri{grid-column:2;grid-row:2;align-self:start}#sim-kroky .kr-odem{grid-template-columns:1fr}.ck-grid{grid-template-columns:minmax(0,1fr) minmax(0,1fr)}.ck-ovl{order:1}.ck-lev{order:2}}"
    "@media (max-width:900px){.ck-grid{grid-template-columns:minmax(0,1fr);gap:16px}#sim-obrazovka .ck-hl{flex-wrap:wrap}.ck-lev{display:contents}.ck-vysl{order:1}.ck-ovl{order:2}.ck-pri{order:3}}"
    ".ck-pop{font-size:1rem;font-weight:600;color:var(--ink);margin:0;white-space:nowrap}"
    ".ck-vysl{display:flex;flex-direction:column;align-items:stretch;text-align:left;padding:16px 20px 20px;border-radius:16px;background:var(--surface-2);border:1px solid var(--line)}"
    ".ck-hl{display:flex;justify-content:space-between;align-items:center;gap:8px;min-height:28px;margin-bottom:12px}"
    ".ck-hl .ck-st{margin:0;justify-content:flex-end;flex-wrap:nowrap;min-height:0}.ck-vysl .kr-big{align-self:flex-start}.tl-num .kr-big{align-self:baseline}"
    ".ck-vysl .ck-g{align-self:center;max-width:220px;margin-top:auto}.ck-g .ck-n{font-size:2.5rem}@media (min-width:901px){#sim-kondice .ck-ovl,#sim-tlak .ck-ovl{justify-content:space-between}}.ck-vysl .ck-pri{margin-top:auto;padding-top:20px}.ck-vysl .kr-odem{grid-template-columns:1fr}.ck-veta.ck-stred{min-height:3.4em;text-align:center;align-self:center;margin-top:4px}.ck-veta .nw{white-space:nowrap}@media (max-width:400px){.ck-veta .nw{white-space:normal}}.ck-c .ck-d{margin-top:6px}.ck-vysl .kr-graf,.ck-vysl .tl-sk{margin-top:16px}"
    ".ck-g{position:relative;width:100%;max-width:210px}.ck-g svg{display:block;width:100%;height:auto;overflow:visible}"
    ".ck-tr{fill:none;stroke-width:14;opacity:.22}.ck-pr{fill:none;stroke-width:14;stroke-linecap:round;transition:stroke-dasharray .45s cubic-bezier(.2,.8,.2,1),stroke .3s}"
    ".ck-k{transition:transform .45s cubic-bezier(.2,.8,.2,1)}.ck-k circle{fill:var(--surface);stroke-width:4;transition:stroke .3s}"
    ".ck-dn{fill:none;stroke:var(--ink-2);stroke-width:2;stroke-dasharray:2 2}"
    ".ck-c{position:absolute;left:0;right:0;top:34%;display:flex;flex-direction:column;align-items:center}"
    ".ck-n{font-size:2rem;font-weight:700;line-height:1;font-variant-numeric:tabular-nums;letter-spacing:-.02em}"
    ".ck-z{font-size:.875rem;color:var(--ink-2)}"
    ".ck-st{display:flex;gap:6px;flex-wrap:wrap;justify-content:center;margin-top:-4px;min-height:24px}"
    ".ck-d.up,.ck-md.up{background:var(--bad-soft);color:var(--bad);border-color:transparent}.ck-d.down,.ck-md.down{background:var(--ok-soft);color:var(--ok);border-color:transparent}"
    ".ck-veta{margin:8px 0 0;font-size:1rem;color:var(--ink-2)}.ck-veta b{font-size:1.25rem}"
    ".ck-ovl{display:flex;flex-direction:column;gap:20px}.ck-ovl>.ck-tip{margin:0}.ck-vysl .ck-tip{margin:16px 0 0}@media (max-width:900px){#sim-sezeni .ck-vysl .ck-tip{order:2}}"
    ".ck-l{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:baseline;gap:2px 8px}.ck-l label,.ck-lt{font-weight:600}"
    ".ck-h{font-variant-numeric:tabular-nums}.ck-h b{font-size:1.25rem}.ck-h .ck-dl{margin-left:6px;font-size:.75rem;font-weight:600;color:var(--ink-2)}"
    ".ck-sw{position:relative}.kr-lb{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}.kr-sw{padding-top:28px}.kr-sw .ck-s{margin-top:-8px}.kr-bub{position:absolute;top:0;left:clamp(80px,calc(12px + (100% - 24px) * var(--f,0)),calc(100% - 80px));transform:translateX(-50%);padding:1px 10px;border-radius:8px;background:var(--accent-soft);color:var(--ink);font-size:1rem;white-space:nowrap;pointer-events:none;font-variant-numeric:tabular-nums}.kr-bub b{font-weight:700}"
    "input.ck-s{-webkit-appearance:none;appearance:none;width:100%;height:44px;margin:0;background:transparent;cursor:pointer;--p:50%}"
    "input.ck-s::-webkit-slider-runnable-track{height:6px;border-radius:99px;background:linear-gradient(to right,var(--accent) var(--p),var(--line) var(--p))}"
    "input.ck-s::-webkit-slider-thumb{-webkit-appearance:none;width:24px;height:24px;margin-top:-9px;border-radius:50%;background:var(--accent);border:5px solid var(--surface);box-shadow:0 0 0 1px var(--line),0 2px 6px rgba(0,0,0,.25);transition:transform .15s}"
    "input.ck-s:active::-webkit-slider-thumb{transform:scale(1.12)}"
    "input.ck-s::-moz-range-track{height:6px;border-radius:99px;background:var(--line)}input.ck-s::-moz-range-progress{height:6px;border-radius:99px;background:var(--accent)}"
    "input.ck-s::-moz-range-thumb{width:14px;height:14px;border-radius:50%;background:var(--accent);border:5px solid var(--surface);box-shadow:0 0 0 1px var(--line),0 2px 6px rgba(0,0,0,.25)}"
    "input.ck-s:focus-visible{outline:2px solid var(--ink);outline-offset:2px;border-radius:8px}"
    ".ck-lim{position:relative;display:none;margin-top:26px;align-items:flex-start;gap:8px;padding:8px 12px;border-radius:8px;background:var(--accent-soft);border:1px solid var(--accent);box-shadow:0 4px 12px rgba(0,0,0,.12);font-size:.875rem;line-height:1.35}.ck-lim.on{display:flex}.ck-lim::before{content:'';position:absolute;top:-6px;left:clamp(14px,calc(12px + (100% - 24px) * var(--f,.5)),calc(100% - 14px));width:10px;height:10px;transform:translateX(-50%) rotate(45deg);background:var(--accent-soft);border-left:1px solid var(--accent);border-top:1px solid var(--accent)}.ck-lim .ico{flex:none;width:18px;height:18px;margin-top:1px;color:var(--accent)}.ck-lim-n{display:none}.ck-lim[data-sm=nah] [data-k=t-lim-nah],.ck-lim[data-sm=dol] [data-k=t-lim-dol]{display:inline}.ck-dnes{position:absolute;left:calc(12px + (100% - 24px) * var(--d));bottom:-6px;transform:translateX(-50%);font-size:.75rem;color:var(--ink-2);pointer-events:none;white-space:nowrap}"
    ".ck-dnes::before{content:'';display:block;width:2px;height:6px;margin:0 auto 1px;background:var(--ink-2);border-radius:1px}"
    # popisek pod posuvníkem drží u posuvníku, i když se pod ním ukáže nápověda .ck-lim (jinak by sjel na spodek nápovědy a schoval se pod ní)
    ".ck-sw:has(>.ck-lim.on)>.ck-dnes{bottom:auto;top:28px}"
    ".ck-seg{display:flex;gap:4px;padding:4px;margin-top:6px;background:var(--surface-2);border:1px solid var(--line);border-radius:12px}"
    ".ck-seg button{flex:1;min-width:0;border:0;background:none;padding:4px 6px;min-height:32px;border-radius:8px;font:inherit;font-size:.875rem;color:var(--ink-2);cursor:pointer;transition:background .2s,color .2s,box-shadow .2s}"
    "@media (pointer:coarse){.ck-seg button{min-height:44px}}.ck-r.ck-inl{display:flex;align-items:center;justify-content:space-between;gap:12px;padding:8px 8px 8px 16px;background:var(--surface-2);border:1px solid var(--line);border-radius:12px}.ck-r.ck-inl .ck-seg{background:var(--surface)}.ck-r.ck-inl .ck-seg{margin-top:0;flex:0 0 auto}.ck-inl-t{flex:1;min-width:0}.ck-r.ck-inl .ck-seg button{min-width:56px;padding:4px 12px}"
    ".ko-j{display:inline-flex;align-items:center;gap:6px;min-height:32px;margin:-4px 0;padding:2px 8px;border:1px solid transparent;border-radius:8px;background:none;font:inherit;color:inherit;cursor:pointer;transition:background .2s,border-color .2s}.ko-j:hover{background:var(--surface-2);border-color:var(--line)}.ko-j:focus-visible{outline:2px solid var(--ink);outline-offset:1px}.ko-j .ico{width:16px;height:16px;color:var(--accent)}@media (pointer:coarse){.ko-j{min-height:44px}}"
    ".ck-seg button[aria-pressed=true]{background:var(--accent-soft);color:var(--ink);font-weight:600;box-shadow:inset 0 0 0 2px var(--accent)}"
    ".ck-seg button:focus-visible{outline:2px solid var(--ink);outline-offset:-2px}"
    ".chip.mild{background:var(--mild-soft);color:color-mix(in srgb,var(--mild) 70%,var(--ink));border-color:transparent}.chip.crit{background:var(--bad-soft);color:color-mix(in srgb,var(--crit) 90%,var(--ink));border-color:transparent}"
    ".ck-akce{display:flex;gap:8px;flex-wrap:wrap;justify-content:flex-end}.ck-akce .ico{width:16px;height:16px}"
    # „Vrátit na výchozí“ drží místo i skryté – jinak se při prvním posunu zúží řádek „Z vašich dat“ a obsah poskočí
    "@media (min-width:640px){.ck-akce .ck-reset[hidden]{display:inline-flex!important;visibility:hidden}}"
    ".ck-nav h3{font-size:1rem;margin:16px 0 4px}.ck-nav p{margin:0;font-size:.875rem}"
    ".ck-pt{width:100%;border-collapse:collapse;margin:10px 0 0;font-size:.875rem}.ck-pt th{text-align:left;font-weight:600;color:var(--ink-2);padding:4px 8px 4px 0;border-bottom:1px solid var(--line)}"
    ".ck-pt td{padding:6px 8px 6px 0;border-bottom:1px solid var(--line)}"
    ".ck-skl{margin-top:auto;padding-top:16px}.ck-vysl .ck-bar{background:var(--line)}.ck-skl-h{display:flex;justify-content:space-between;align-items:baseline;gap:8px;flex-wrap:wrap}"
    ".ck-bar{display:flex;gap:3px;height:14px;margin:10px 0 10px;border-radius:99px;background:var(--surface-2);overflow:hidden}"
    ".ck-bar i{display:block;height:100%;border-radius:99px;transition:flex-grow .45s cubic-bezier(.2,.8,.2,1)}"
    ".ck-leg{display:flex;flex-wrap:wrap;gap:6px 8px;margin:0;padding:0;list-style:none}"
    ".ck-leg li{display:inline-flex;align-items:center;gap:6px;padding:4px 10px;border-radius:99px;border:1px solid var(--line);font-size:.875rem}"
    ".ck-leg li i{width:10px;height:10px;border-radius:50%;flex:none}.ck-leg li b{font-variant-numeric:tabular-nums}.ck-leg li.nula{opacity:.55}"
    ".ck-leg svg{width:12px;height:12px;fill:none;stroke:currentColor;stroke-width:2;opacity:.7}"
    ".ck-tip{margin:16px 0 0;padding:12px 16px;border-radius:12px;background:var(--accent-soft);font-size:1rem}"
    ".ck-tx{display:none}.ck-zd{margin:0 0 16px;font-size:.875rem;color:var(--ink-2)}.ck-zd p{margin:0}.ck-ph{align-items:flex-start}.ck-ph .ck-zd{flex:1;min-width:0;margin:0;padding-top:6px}@media (max-width:639px){.ck-ph{flex-wrap:wrap}.ck-ph .ck-zd{order:2;flex-basis:100%;padding-top:0}}.ck-zd b{color:var(--ink);font-weight:600}.ck-zd .zd-stare{color:var(--warn);font-weight:600}"
    ".hr-karta{display:flex;align-items:center;gap:16px;text-decoration:none;color:inherit;background:var(--surface);transition:box-shadow .2s,transform .2s}"
    ".hr-karta:hover{box-shadow:var(--shadow8);transform:translateY(-1px)}.hr-karta:focus-visible{outline:2px solid var(--ink);outline-offset:2px}"
    ".hr-ik{flex:none;display:grid;place-items:center;width:48px;height:48px;border-radius:12px;background:var(--accent-soft);color:var(--accent)}.hr-ik .ico{width:24px;height:24px}"
    ".hr-tx{display:flex;flex-direction:column;gap:2px;min-width:0;flex:1}.hr-tx b{font-size:1.25rem}.hr-btn{flex:none}.hr-sip{flex:none;display:grid;place-items:center;width:24px;color:var(--ink-2)}.hr-sip svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}.hr-karta:hover .hr-sip{color:var(--accent)}"
    "@media (max-width:639px){.hr-karta{flex-wrap:wrap}.hr-karta:has(.hr-sip){flex-wrap:nowrap;gap:12px}.hr-btn{width:100%;justify-content:center}}"
    "@media (prefers-reduced-motion:reduce){.hr-karta{transition:none}.hr-karta:hover{transform:none}}"
    ""
    "[id^='v-']:has(#sim-srdce) #sim-tlak .ck-mini{display:none!important}.ck-mini{display:none}@media (max-width:900px){.ck-mini{display:flex;position:fixed;left:50%;bottom:var(--ck-b,88px);z-index:40;align-items:center;gap:8px;padding:8px 14px;border-radius:99px;background:var(--surface);border:1px solid var(--line);box-shadow:var(--shadow8);transform:translate(-50%,12px);opacity:0;pointer-events:none;transition:opacity .2s,transform .2s;white-space:nowrap}.ck-mini.on{opacity:1;transform:translate(-50%,0)}.ck-mini b{font-size:1.25rem;font-variant-numeric:tabular-nums}.ck-mini .ck-mz{font-size:.875rem;color:var(--ink-2)}}"
    "@media (prefers-reduced-motion:reduce){.ck-pr,.ck-k,.ck-bar i{transition:none}}"
)

JS_SIM = r"""<script>
(function(){
const R=document.getElementById('sim-cukrovka');if(!R)return;
const D=JSON.parse(document.getElementById('ck-data').textContent),q=s=>R.querySelector(s),T=k=>{const e=R.querySelector('.ck-tx [data-k="'+k+'"]');return e?e.cloneNode(true):document.createElement('span')};
const ZEN=D.pohl==='zena',P1=ZEN?80:94,P2=ZEN?88:102,MOD={bmi:'var(--c1)',pas:'var(--c3)',pohyb:'var(--c0)',zel:'var(--c4)'};
const PAS=[[0,7,'ok',1],[7,12,'mild',4],[12,15,'warn',17],[15,21,'bad',33],[21,27,'crit',50]];
const s={vaha:D.vaha,pas:D.pas,pohyb:D.pohyb,zel:D.zel,roky:0,off:0},S0=Object.assign({},s);
/* pas jde s váhou: průměr z klinických studií (muži ~1,0 cm/kg – FFIT, PMID 24457205; ženy ~0,8 – STEP 5, PMID 36216945);
   bez změny váhy jde pas posunout nejvýš o ±5 cm (pohyb zmenší pas i bez hubnutí – Ross 2000, PMID 10896648; konsenzus IAS/ICCR 2020) */
const KG=D.kg,ODCH=D.odch,predp=()=>D.pas+(s.vaha-D.vaha)*KG;
function body(x){const vek=D.vek+x.roky,bmi=x.vaha/Math.pow(D.vyska/100,2),f={
  vek:vek<45?0:vek<55?2:vek<65?3:4,bmi:bmi<25?0:bmi<=30?1:3,pas:x.pas<P1?0:x.pas<=P2?3:4,
  pohyb:x.pohyb?0:2,zel:x.zel?0:1,rodina:D.rodina,tlak:D.tlak,glyk:D.glyk};let n=0;for(const k in f)n+=f[k];return{f:f,n:n,bmi:bmi,vek:vek}}
const pasmo=n=>PAS.find(p=>n<p[1]);
/* oblouk 240°: 0 bodů vlevo dole, 26 vpravo dole */
const CX=100,CY=100,RR=80,bod=a=>[CX+RR*Math.sin(a),CY-RR*Math.cos(a)],A0=-2*Math.PI/3,A1=2*Math.PI/3;
const ob='M'+bod(A0).join(' ')+'A'+RR+' '+RR+' 0 1 1 '+bod(A1).join(' '),ang=n=>A0+(A1-A0)*Math.min(n,26)/26;
const svg=q('.ck-g svg');
svg.innerHTML=PAS.map(p=>'<path class="ck-tr" d="'+ob+'" pathLength="26" stroke="var(--'+p[2]+')" stroke-dasharray="'+(p[1]-p[0]-.35)+' 40" stroke-dashoffset="'+(-p[0])+'"/>').join('')
 +'<path class="ck-pr" d="'+ob+'" pathLength="26" stroke-dasharray="0 40"/><circle class="ck-dn" r="7"/>'
 +'<g class="ck-k" style="transform-origin:'+CX+'px '+CY+'px"><circle cx="'+CX+'" cy="'+(CY-RR)+'" r="9"/></g>';
const b0=body(S0),dn=svg.querySelector('.ck-dn'),pd=bod(ang(b0.n));dn.setAttribute('cx',pd[0]);dn.setAttribute('cy',pd[1]);
/*MRIZKA*/
/* 100 lidí podle pásma FINDRISC (1 / 4 / 17 / 33 / 50 ze 100) – mění se skokem jen na hranici pásma, mezi pásmy nic nedopočítává */
const l0=pasmo(b0.n)[3];
let nTed=b0.n,anim;
function cislo(cil){const el=q('.ck-n'),od=nTed;nTed=cil;cancelAnimationFrame(anim);
 if(matchMedia('(prefers-reduced-motion: reduce)').matches||od===cil){el.textContent=cil;return}
 const t0=performance.now(),krok=t=>{const k=Math.min(1,(t-t0)/350);el.textContent=Math.round(od+(cil-od)*(1-Math.pow(1-k,3)));if(k<1)anim=requestAnimationFrame(krok)};anim=requestAnimationFrame(krok)}
function vypln(el,v){el.querySelectorAll('[data-v]').forEach(b=>{b.textContent=v[b.dataset.v]});return el}
function kresli(){
 const x=body(s),p=pasmo(x.n),c='var(--'+p[2]+')';
 const pr=svg.querySelector('.ck-pr');pr.setAttribute('stroke-dasharray',Math.max(.01,Math.min(x.n,26))+' 40');pr.setAttribute('stroke',c);
 svg.querySelector('.ck-k').style.transform='rotate('+(ang(x.n)*180/Math.PI)+'deg)';svg.querySelector('.ck-k circle').setAttribute('stroke',c);
 dn.style.display=x.n===b0.n?'none':'';
 cislo(x.n);
 const ch=q('.ck-p');ch.className='chip ck-p '+p[2];ch.replaceChildren(document.createElement('i'),T('p'+p[3]));
 const d=x.n-b0.n,de=q('.ck-d');de.hidden=false;de.className='chip ck-d '+(d>0?'up':d<0?'down':'neutral');de.replaceChildren(d?vypln(T(d>0?'d-up':'d-down'),{a:Math.abs(d)}):T('d-0'))
 sto(q('.tz'),p[3],l0,String,' ze 100');q('.ck-mn').textContent=x.n;const mp=q('.ck-mp');mp.className='chip ck-mp '+p[2];mp.replaceChildren(document.createElement('i'),T('p'+p[3]));const md=q('.ck-md');md.hidden=!d;md.className='chip ck-md '+(d>0?'up':'down');md.textContent=(d>0?'+':'−')+Math.abs(d);
 /* skladba bodů */
 const ks=['pas','bmi','pohyb','zel','vek','rodina','tlak','glyk'].filter(k=>k in MOD||x.f[k]||k==='vek'||k==='rodina');
 q('.ck-bar').innerHTML=ks.filter(k=>x.f[k]).map(k=>'<i style="flex-grow:'+x.f[k]+';background:'+(MOD[k]||'color-mix(in srgb,var(--ink-2) 45%,transparent)')+'" title="'+x.f[k]+'"></i>').join('')+(26-x.n>0?'<i style="flex-grow:'+(26-x.n)+';background:transparent"></i>':'');
 const leg=q('.ck-leg');leg.replaceChildren();ks.forEach(k=>{const li=document.createElement('li');if(!x.f[k])li.className='nula';
  li.innerHTML='<i style="background:'+(MOD[k]||'color-mix(in srgb,var(--ink-2) 45%,transparent)')+'"></i>';li.append(T('f-'+k));const b=document.createElement('b');b.textContent=x.f[k];li.append(b);
  if(!MOD[k])li.insertAdjacentHTML('beforeend','<svg viewBox="0 0 24 24" aria-hidden="true"><rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg>');leg.append(li)});
 /* rada */
 let t;const hr25=Math.floor(25*Math.pow(D.vyska/100,2));
 if(x.f.pas){t=document.createElement('span');t.append(x.f.pas>3?vypln(T('t-pas-nad4'),{a:P2,c:P1}):vypln(T('t-pas-nad'),{a:P1}));
  /* posuvník pasu jde bez změny váhy jen o ODCH cm: leží-li bodová hranice dál, rada řekne, že je potřeba i váha */
  if(Math.round(predp()-ODCH)>(x.f.pas>3?P2:P1-1))t.append(vypln(T('t-pas-vaha'),{a:x.f.pas>3?P2+1:P1}))}
 else if(s.pas<P1&&P1-s.pas<=5)t=vypln(T('t-pas-blizko'),{a:P1,b:P1-s.pas});
 else if(!s.pohyb)t=T('t-pohyb');
 else if(x.f.bmi)t=vypln(T('t-bmi'),{a:x.f.bmi,b:hr25});
 else if(!s.zel)t=T('t-zel');
 else t=T('t-ok');
 q('.ck-tip').replaceChildren(t);
 q('.ck-reset').hidden=['vaha','pas','pohyb','zel','roky'].every(k=>s[k]===S0[k]);
 const vv=q('#ck-v'),pp=q('#ck-pas');
 [[vv,'vaha','.ck-vv','.ck-vd',' kg'],[pp,'pas','.ck-pv','.ck-pd',' cm']].forEach(([el,k,a,b,j])=>{el.style.setProperty('--p',((el.value-el.min)/(el.max-el.min)*100)+'%');q(a).textContent=String(s[k]).replace('.',EVD);
  el.setAttribute('aria-valuetext',String(s[k]).replace('.',EVD)+j);
  const dd=Math.round((s[k]-S0[k])*10)/10;q(b).textContent=dd?(dd>0?'+':'−')+String(Math.abs(dd)).replace('.',EVD)+j:''});
 
 R.querySelectorAll('.ck-seg').forEach(g=>g.querySelectorAll('button').forEach(bt=>bt.setAttribute('aria-pressed',String(+bt.dataset.v===s[g.dataset.k]))))}
const vEl=q('#ck-v'),pEl=q('#ck-pas'),nastavPas=()=>{s.pas=Math.max(+pEl.min,Math.min(+pEl.max,Math.round(predp()+s.off)));pEl.value=s.pas};
vEl.addEventListener('input',()=>{s.vaha=+vEl.value;nastavPas();kresli()});
const lim=q('.ck-lim');let limBylo=0,limT;pEl.addEventListener('input',()=>{const o=+pEl.value-predp();s.off=Math.max(-ODCH,Math.min(ODCH,o));if(Math.abs(o)>ODCH+.5&&!limBylo){limBylo=1;clearTimeout(limT);lim.dataset.sm=o>0?'nah':'dol';lim.classList.add('on');navigator.vibrate&&navigator.vibrate(20)}nastavPas();lim.style.setProperty('--f',(pEl.value-pEl.min)/(pEl.max-pEl.min));kresli()});const limKonec=()=>{if(!limBylo)return;limBylo=0;clearTimeout(limT);limPust()};const limPust=()=>{clearTimeout(limT);if(!lim.matches(':hover'))limT=setTimeout(()=>lim.classList.remove('on'),3000)};lim.addEventListener('pointerenter',()=>clearTimeout(limT));lim.addEventListener('pointerleave',()=>{if(!limBylo)limPust()});;pEl.addEventListener('change',limKonec);pEl.addEventListener('pointerup',limKonec);pEl.addEventListener('keyup',limKonec);
R.querySelectorAll('.ck-seg').forEach(g=>g.addEventListener('click',ev=>{const b=ev.target.closest('button');if(!b)return;s[g.dataset.k]=+b.dataset.v;kresli()}));
q('.ck-reset').addEventListener('click',()=>{Object.assign(s,S0);q('#ck-v').value=s.vaha;q('#ck-pas').value=s.pas;kresli()});
['#ck-v','#ck-pas'].forEach((id,i)=>{const el=q(id),v=i?S0.pas:S0.vaha;el.parentNode.style.setProperty('--d',(v-el.min)/(el.max-el.min))});
/* v telefonu: když výsledek odjede z obrazovky, ukázat malý plovoucí souhrn nad spodní lištou */
const mini=q('.ck-mini');if(window.IntersectionObserver){let vPanel=false,vVysl=true;const up=()=>{const mn=document.querySelector('.mobnav'),r=mn&&mn.getBoundingClientRect();if(r&&r.height)mini.style.setProperty('--ck-b',(innerHeight-r.top+12)+'px');mini.classList.toggle('on',vPanel&&!vVysl)};new IntersectionObserver(e=>{vPanel=e[0].isIntersecting;up()}).observe(q('.ck-ovl'));new IntersectionObserver(e=>{vVysl=e[0].isIntersecting;up()},{threshold:.35}).observe(q('.ck-g'))}
kresli()})();
</script>""".replace("/*MRIZKA*/", JS_STO)


# změna pasu s váhou u téhož člověka (cm/kg, průměry skupin v RCT; síla důkazu ●●○○): muži FFIT 2014 (~1,0),
# ženy STEP 5 2022 (~0,7–0,9) a SURMOUNT-4 (přibírání ~0,7–0,8); nezávislý posun pasu ±5 cm (Ross 2000, IAS/ICCR 2020)
PAS_NA_KG = {"muz": 1.0, "zena": 0.8}
PAS_ODCHYLKA = 5
PAS_ZDROJE = (("36216945", "24457205"), ("10896648", "32020062"))   # PMID: pas s váhou; pas bez změny váhy


# „Co kdyby“ – Kroky: riziko úmrtí podle počtu kroků (Paluch 2022, PMID 35247352: mediány kvartilů 3553 / 5801 / 7842 /
# 10 901 kroků, HR 1 / 0,60 / 0,55 / 0,47; plató u ≥60 let od 6–8 tis., u <60 od 8–10 tis.) a přínosy 7 000 kroků proti
# 2 000 (Ding 2025, PMID 40713949). Minuty chůze: ~100 kroků/min (Tudor-Locke 2018, PMID 29858465).
KROKY_BODY = [(3553, 1.0), (5801, 0.60), (7842, 0.55), (10901, 0.47)]
KROKY_ZDROJE = (("35247352",), ("40713949",), ("29858465",), ("36066874",), ("37555441",), ("28693034",))   # + Althoff 2017 (světový průměr kroků)
# přínosy po krocích: (id, text, [(od kroků, −% rizika, index zdroje v KROKY_ZDROJE)]) – každý stupeň z ověřeného zdroje:
# Ding 2025 (7 000 vs 2 000), Banach 2023 (KV úmrtí proti ~2 300: 3 982 −16 %, 6 661 −49 %, 10 413 −77 %),
# del Pozo Cruz 2022 (demence: 3 826 HR 0,75; 9 826 HR 0,49)
KROKY_PRINOSY = [("demence", "demence", [(3800, 25, 3), (7000, 38, 1), (9800, 51, 3)]),
                 ("kvu", "úmrtí na nemoci srdce a cév", [(4000, 16, 4), (6700, 49, 4), (10400, 77, 4)]),
                 ("srdce", "nemoci srdce a cév", [(7000, 25, 1)]), ("deprese", "deprese", [(7000, 22, 1)]),
                 ("pady", "pády", [(7000, 28, 1)]), ("cukr", "cukrovka 2. typu", [(7000, 14, 1)]),
                 ("rakovina", "úmrtí na rakovinu", [(7000, 37, 1)])]

def puvod(z_dat="", chybi=""):
    """Odkud jsou výchozí hodnoty simulace – vždy na stejném místě, hned pod nadpisem."""
    return ('<div class="ck-zd">' + (f'<p><b>Z vašich dat:</b> {z_dat}</p>' if z_dat else "")
            + (f'<p><b>Není v datech:</b> {chybi}</p>' if chybi else "") + '</div>')


# Relativní vs. absolutní riziko (definice: slovník NCI, webapis.cancer.gov/glossary – relative-risk, absolute-risk).
# Kroky, Tlak, Kondice a Sezení ukazují relativní změnu („o 25 % nižší“); příklad je jen ilustrační aritmetika.
RR_POZN = ('<p class="small muted rr-pozn"><span>Procenta jsou relativní riziko: o kolik je riziko nižší nebo vyšší, ne kolik lidí ze 100 onemocní.</span> '
           '<a href="slovnik.html#rel_riziko">Co to znamená</a></p>')
RR_DLG = ('<h3>Co znamenají procenta</h3><p>Procenta jsou relativní riziko: o kolik je riziko nižší nebo vyšší než ve srovnávací skupině. '
          'Neříkají, kolik lidí ze 100 onemocní – to je absolutní riziko. Příklad: když onemocní 4 lidé ze 100, pokles o 25 % znamená 3 ze 100, '
          'tedy o jednoho méně. Když 40 ze 100, stejný pokles znamená 30 ze 100. Své absolutní riziko infarktu a mrtvice za 10 let ukazuje simulace '
          'Srdce a cévy. Víc ve <a href="slovnik.html#rel_riziko">slovníčku</a>.</p>')


CIP_IKONY = ('<svg class="i-ok" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>'
             '<svg class="i-up" viewBox="0 0 24 24" aria-hidden="true"><path d="M12 19V5M6 11l6-6 6 6"/></svg>')


def mini_souhrn(rid, popisek):
    """Plovoucí souhrn na mobilu (jako u cukrovky a tlaku): kopíruje velké číslo .kr-big, ukáže se, když výsledek odjede z obrazovky.
    Simulátor může hodnotu a popisek přepsat atributy data-mini a data-mini-l na panelu (Srdce a cévy pod 40 let)."""
    return (f'<div class="ck-mini" aria-hidden="true"><span class="ck-mz">{popisek}</span><b></b></div><script>(function(){{'
            f"const R=document.getElementById('{rid}');if(!R)return;const m=R.querySelector('.ck-mini'),big=R.querySelector('.kr-big'),b=m.querySelector('b'),mz=m.querySelector('.ck-mz'),mz0=mz.textContent;"
            "const cp=()=>{b.textContent=R.dataset.mini||big.textContent;mz.textContent=R.dataset.miniL||mz0};new MutationObserver(cp).observe(big,{childList:true,characterData:true,subtree:true});"
            "new MutationObserver(cp).observe(R,{attributes:true,attributeFilter:['data-mini','data-mini-l']});cp();"
            "if(!window.IntersectionObserver)return;let vP=false,vV=true;const up=()=>{const mn=document.querySelector('.mobnav'),r=mn&&mn.getBoundingClientRect();"
            "if(r&&r.height)m.style.setProperty('--ck-b',(innerHeight-r.top+12)+'px');m.classList.toggle('on',vP&&!vV)};"
            "new IntersectionObserver(e=>{vP=e[0].isIntersecting;up()}).observe(R);new IntersectionObserver(e=>{vV=e[0].isIntersecting;up()},{threshold:.35}).observe(big)"
            "})();</script>")


CSS_KROKY = (
    ".kr-graf{width:100%;margin-top:8px}.kr-graf svg{display:block;width:100%;height:170px;overflow:visible}"
    ".kr-cara{fill:none;stroke:var(--accent);stroke-width:3;stroke-linejoin:round}.kr-plocha{fill:var(--accent-soft)}"
    ".kr-osa{font-size:12px;fill:var(--ink-2)}.kr-mriz{stroke:var(--line);stroke-width:1}"
    ".kr-sb{fill:var(--accent)}.kr-bod{fill:var(--surface);stroke:var(--accent);stroke-width:4;transition:cx .3s,cy .3s}"
    ".kr-big{font-size:2rem;font-weight:700;line-height:1;font-variant-numeric:tabular-nums;letter-spacing:-.02em}"
    ".kr-odem{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:8px;margin:10px 0 0;padding:0;list-style:none}"
    ".kr-odem li{display:flex;align-items:center;gap:8px;padding:8px 12px;border-radius:12px;border:1px dashed var(--line);font-size:.875rem;color:var(--ink-2);transition:all .3s}"
    ".kr-odem li b{margin-left:auto;min-width:3.5em;text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}"
    ".kr-odem li svg{display:none;width:16px;height:16px;flex:none;fill:none;stroke:currentColor;stroke-width:2.5;stroke-linecap:round;stroke-linejoin:round;opacity:.5}"
    ".kr-odem li.on .i-ok,.kr-odem li.up .i-up{display:block}.kr-odem li:not(.on):not(.up) .i-ok{display:block;visibility:hidden}.kr-veta{min-height:3em}#sim-cukrovka .ck-tip{min-height:calc(3em + 24px)}@media (max-width:1280px){#sim-cukrovka .ck-tip{min-height:calc(4.5em + 24px)}}"
    ".kr-odem li.on{border-style:solid;border-color:transparent;background:var(--ok-soft);color:var(--ink)}.kr-odem li.on svg{stroke:var(--ok);opacity:1}"
    "@media (prefers-reduced-motion:reduce){.kr-bod,.kr-odem li{transition:none}}"
    ".rr-pozn{margin:8px 0 0}.rr-pozn a{color:var(--accent)}.ck-pozor{margin:0 0 12px}.ck-lekar{margin:8px 0 0}"
    # záložky simulací (Fluent 2 TabList)
    ".ck-tabs{display:flex;gap:4px;margin:0;border-bottom:1px solid var(--line);overflow-x:auto;scrollbar-width:none}.ck-tabs::-webkit-scrollbar{display:none}"
    ".ck-tabs button{position:relative;display:inline-flex;align-items:center;gap:8px;min-height:44px;padding:8px 14px;border:0;background:none;font:inherit;color:var(--ink-2);cursor:pointer;white-space:nowrap;border-radius:8px 8px 0 0}"
    ".ck-tabs button:hover{color:var(--ink);background:var(--surface-2)}.ck-tabs button .ico{width:20px;height:20px}"
    ".ck-tabs button[aria-selected=true]{color:var(--ink);font-weight:600}"
    ".ck-tabs button[aria-selected=true]::after{content:'';position:absolute;left:12px;right:12px;bottom:-1px;height:3px;border-radius:3px;background:var(--accent)}"
    ".ck-tabs button:focus-visible{outline:2px solid var(--ink);outline-offset:-2px}[role=tabpanel]>.panel:first-child{margin-top:0}.str-tabs{margin:0 0 16px;scroll-margin-top:12px}.str-tabs button{position:relative}.tab-dot{display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--warn);margin-left:6px;vertical-align:middle}.tab-n{display:inline-block;min-width:18px;padding:0 5px;margin-left:6px;border-radius:9px;background:var(--line);font-size:.75rem;line-height:18px;text-align:center}"
)

JS_KROKY = r"""<script>
(function(){
const R=document.getElementById('sim-kroky');if(!R)return;
const D=JSON.parse(R.querySelector('.kr-data').textContent),q=s=>R.querySelector(s),T=k=>{const e=R.querySelector('.ck-tx [data-k="'+k+'"]');return e?e.cloneNode(true):document.createElement('span')};
const B=D.body,L=EVLOC;
/* body = průměry čtyř skupin (Paluch 2022), mezi nimi čára jen spojená; nad 60 let riziko za 7 800 kroky už neklesá */
const rr=k=>{if(k<=B[0][0])return 1;for(let i=1;i<B.length;i++)if(k<=B[i][0]){const a=B[i-1],b=B[i];return a[1]+(b[1]-a[1])*(k-a[0])/(b[0]-a[0])}return B[B.length-1][1]};
const rrv=k=>D.vek>=60?Math.max(rr(k),rr(7842)):rr(k);
/* graf v pixelech podle šířky (popisky vždy 12 px); překreslí se při změně šířky i při přepnutí záložky */
const MIN=1000,MAX=16000,H=170,x0=10,y0=8,y1=H-26,svg=q('.kr-graf svg');let W=320,x1=W-8;
const X=k=>x0+(x1-x0)*(k-MIN)/(MAX-MIN),Y=v=>y0+(y1-y0)*(1-v)/.6;
function graf(){W=Math.round(svg.parentNode.clientWidth)||320;x1=W-8;svg.setAttribute('viewBox','0 0 '+W+' '+H);svg.setAttribute('height',H);
let g='<line class="kr-mriz" x1="'+x0+'" x2="'+x1+'" y1="'+y1+'" y2="'+y1+'"/>';
[2000,5000,10000,15000].forEach(k=>{g+='<text class="kr-osa" x="'+X(k)+'" y="'+(H-8)+'" text-anchor="middle">'+(k/1000)+' '+T('tis').textContent+'</text>'});
/* pod nejméně aktivní skupinou studie (asi 3 600 kroků) data nejsou – čára tam nevede */
let pts=[];for(let k=B[0][0];k<=MAX;k+=250)pts.push(X(k)+','+Y(rrv(k)));
g+='<polygon class="kr-plocha" points="'+X(B[0][0])+','+y1+' '+pts.join(' ')+' '+X(MAX)+','+y1+'"/><polyline class="kr-cara" points="'+pts.join(' ')+'"/>';
B.forEach(b=>{g+='<circle class="kr-sb" r="3" cx="'+X(b[0])+'" cy="'+Y(rrv(b[0]))+'"/>'});
g+='<circle class="kr-bod" r="7"/>';
svg.innerHTML=g}
graf();
/* posuvník má krok 500; ve výchozí poloze ale ukazuje a počítá skutečný průměr z dat (stejné číslo jako „Z vašich dat“) */
const el=q('#kr-s'),sv=+el.value,s0=D.real||sv;el.parentNode.style.setProperty('--d',(s0-el.min)/(el.max-el.min));
function kresli(){const k=+el.value===sv?s0:+el.value,v=rrv(k);el.style.setProperty('--p',((k-el.min)/(el.max-el.min)*100)+'%');el.parentNode.style.setProperty('--f',(k-el.min)/(el.max-el.min));
 q('.kr-kv').textContent=k.toLocaleString(L);
 const bod=svg.querySelector('.kr-bod');bod.setAttribute('cx',X(k));bod.setAttribute('cy',Y(v));
 el.setAttribute('aria-valuetext',k.toLocaleString(L)+' '+T('kroku').textContent);
 const pod=k<B[0][0],pct=Math.round((1-v)*100);q('.kr-big').textContent=pod?'?':pct?'−'+pct+' %':'0 %';
 bod.style.visibility=pod?'hidden':'';
 q('.kr-veta').replaceChildren(T(pod?'v-pod':pct?'v-nizsi':'v-ref'));
 const dm=Math.round((k-s0)/100);const mi=q('.kr-min');mi.replaceChildren(T(dm>0?'m-plus':dm<0?'m-minus':'m-dnes'));mi.classList.toggle('muted',!dm);mi.querySelectorAll('[data-v]').forEach(b=>b.textContent=dm?Math.abs(dm):Math.round(s0/100));
 R.querySelectorAll('.kr-odem li').forEach(li=>{const st=JSON.parse(li.dataset.l),hot=st.filter(x=>k>=x[0]),b=li.querySelector('b');
  li.classList.toggle('on',hot.length>0);
  b.textContent=hot.length?'−'+hot[hot.length-1][1]+' %':'–'});
 svg.setAttribute('aria-label',T('g-aria').textContent+' '+q('.kr-big').textContent);
 q('.ck-reset').hidden=k===s0}
el.addEventListener('input',kresli);q('.ck-reset').addEventListener('click',()=>{el.value=sv;kresli()});
if(window.ResizeObserver){let w0=0;new ResizeObserver(()=>{const w=Math.round(svg.parentNode.clientWidth);if(w&&w!==w0){w0=w;graf();kresli()}}).observe(svg.parentNode)}
kresli()})();
</script>"""


def simulator_kroky(vek, zaznam, odkazy):
    """Panel Kroky na stránce Co kdyby. zaznam = poslední měření typu „kroky“ (průměr denně) nebo None;
    odkazy = HTML odkazy v pořadí KROKY_ZDROJE (Paluch, Ding, Tudor-Locke, del Pozo Cruz, Banach)."""
    if not vek:
        return ""
    kroky = zaznam["hodnota"] if zaznam and isinstance(zaznam.get("hodnota"), (int, float)) else None
    vychozi = int(round((kroky or 5000) / 500) * 500)
    st_kr = stari_span(zaznam.get("datum")) if kroky else ("", False)
    data = json.dumps({"vek": vek, "body": KROKY_BODY, "plato": 7000 if vek >= 60 else 10000, "real": round(kroky) if kroky else None})
    odem = "".join(f'<li data-l="{json.dumps([[o, pr] for o, pr, _ in st])}">{CIP_IKONY}<span>{t}</span><b></b></li>' for _, t, st in KROKY_PRINOSY)
    vych = (f'<h3>Odkud je výchozí hodnota</h3><p>Průměr za posledních 30 dní z hodinek nebo telefonu: {f"{kroky:,.0f}".replace(",", " ")} kroků denně.</p>'
            if kroky and zaznam.get("puvod") == "zarizeni" else
            f'<h3>Odkud je výchozí hodnota</h3><p>Průměrně {f"{kroky:,.0f}".replace(",", " ")} kroků denně. '
            'Kroky bez telefonu v kapse se nepočítají – skutečně jich bývá víc.</p>' if kroky else
            f'<h3>Výchozí hodnota</h3><p>Kroky v datech nemáte – začíná se na světovém průměru asi 5 000 kroků denně (data z mobilů 717 tisíc lidí '
            f'ze 111 zemí, {odkazy[5]}). Mobil nebo hodinky je počítají samy; průměr řekněte Claudovi.</p>')
    dlg = ('<dialog class="dlg" id="kr-dlg" aria-labelledby="kr-dlg-h" onclick="if(event.target===this)this.close()"><div class="dlg-in">'
           '<div class="dlg-hl"><div><h2 id="kr-dlg-h">Jak simulátor funguje</h2><p class="small muted">Kroky – kolik kroků denně a co to dělá s délkou života</p></div>'
           '' + DLG_X + '</div>'
           '<div class="ck-nav">' + vych +
           f'<h3>Co počítá</h3><p>Studie rozdělila 47 tisíc lidí s krokoměrem z 15 studií ({odkazy[0]}) na čtyři skupiny podle kroků '
           '(průměrně asi 3 600, 5 800, 7 800 a 10 900 denně) – to jsou tečky na křivce. Křivka ukazuje, jak riziko úmrtí v příštích letech '
           'klesá s počtem kroků, proti skupině s nejméně kroky. Mezi tečkami je čára jen spojená, čísla tam jsou přibližná. Pod asi 3 600 kroky studie '
           'riziko nespočítala, proti nejméně aktivní skupině bude spíš vyšší – proto tam čára nevede.</p>'
           f'<h3>Kde přínos končí</h3><p>U lidí pod 60 let riziko klesá zhruba do 8 000–10 000 kroků, u starších do 6 000–8 000. Dál už křivka '
           'skoro neklesá.</p>'
           f'<h3>Přínosy po krocích</h3><p>Každý přínos se „odemkne“ od počtu kroků, pro který ho studie spočítaly. Přehled 57 studií porovnal 7 000 '
           f'a 2 000 kroků denně: nižší riziko nemocí srdce, demence, deprese, pádů, cukrovky i úmrtí na rakovinu ({odkazy[1]}). Úmrtí na nemoci '
           f'srdce a cév ubývá už od zhruba 4 000 kroků: asi o 16 %, při 6 700 o 49 % a při 10 400 o 77 % proti lidem s asi 2 300 kroky ({odkazy[4]}). '
           f'Riziko demence je při 3 800 krocích asi o čtvrtinu nižší, při 9 800 o polovinu ({odkazy[3]}). Čísla jsou z různých studií s různými '
           'srovnávacími skupinami, proto se nesčítají.</p>'
           f'<h3>Minuty chůze</h3><p>Svižná chůze má asi 100 kroků za minutu ({odkazy[2]}), takže 1 000 kroků je asi 10 minut chůze.</p>'
           '<h3>Je to odhad</h3><p>Jde o souvislost ve skupinách lidí, ne o důkaz, že právě kroky prodlouží život – kdo chodí víc, bývá i jinak zdravější. '
           'Studie počítaly kroky z krokoměru, ne z odhadu. Přesto platí: víc pohybu skoro vždy pomůže.</p>'
           + RR_DLG + '<h3>Co znamená „úmrtí“</h3><p>Jde o úmrtí na nemoci – hlavně srdce a cév, rakovinu, cukrovku nebo plíce. Přesně vzato studie počítají všechna úmrtí, tedy i úrazy, jako je přejetí autem. Těch je ale jen malá část a na číslech skoro nic nemění.</p></div></div></dialog>')
    tx = ('<div class="ck-tx" aria-hidden="true">'
          '<span data-k="tis">tis.</span>'
          '<span data-k="v-nizsi">proti lidem s asi 3 600 kroky denně</span><span data-k="kroku">kroků</span><span data-k="m-dnes">Asi <b data-v="a"></b> min chůze denně</span>'
          '<span data-k="v-pod">méně kroků, než měla nejméně aktivní skupina ve studii – riziko je spíš vyšší, číslo studie nespočítala</span>'
          '<span data-k="v-ref">stejné jako u lidí s asi 3 600 kroky denně</span>'
          '<span data-k="m-plus">Asi o <b data-v="a"></b> min svižné chůze denně víc</span>'
          '<span data-k="m-minus">Asi o <b data-v="a"></b> min chůze denně méně</span>'
          '<span data-k="g-aria">Křivka rizika úmrtí podle kroků denně. Riziko úmrtí:</span>'
          '</div>')
    return (f'<div class="panel" id="sim-kroky"><div class="ph"><div><h2>Kroky</h2></div>'
            '<div class="ck-akce"><button type="button" class="btn ghost sm ck-reset" hidden>Vrátit na výchozí</button>'
            f'<button type="button" class="btn ghost sm" aria-haspopup="dialog" onclick="document.getElementById(\'kr-dlg\').showModal()">{ikona("help")}<span>Jak to funguje</span></button></div></div>'
            + (puvod(f'<span>průměrně {f"{kroky:,.0f}".replace(",", " ")} kroků denně</span>' + st_kr[0] + "." + (STARI_VETA if st_kr[1] else "")) if kroky
               else puvod(chybi="kroky – nastaven světový průměr, asi 5 000 kroků denně."))
            + '<div class="ck-grid"><div class="ck-lev"><div class="ck-vysl" aria-live="polite"><div class="ck-hl"><span class="ck-pop">Riziko úmrtí</span></div><span class="kr-big"></span><p class="ck-veta kr-veta"></p>'
            '<div class="kr-graf"><svg viewBox="0 0 320 200" height="200" role="img" aria-label=""></svg></div>'
            '</div>'
            '</div><div class="ck-ovl"><div class="ck-r"><label for="kr-s" class="kr-lb">Kroků denně</label>'
            f'<div class="ck-sw kr-sw"><span class="kr-bub" aria-hidden="true"><b class="kr-kv"></b> kroků denně</span><input class="ck-s" type="range" id="kr-s" min="1000" max="16000" step="500" value="{vychozi}"><span class="ck-dnes">{"váš průměr" if kroky else "světový průměr"}</span></div>'
            + '<p class="small kr-min" style="margin:8px 0 0;min-height:1.5em"></p></div>'
            '<div class="ck-pri"><span class="ck-lt">Co by to znamenalo</span><ul class="kr-odem">' + odem + '</ul>' + RR_POZN + '</div>'
            '</div></div>' + dlg + tx + mini_souhrn("sim-kroky", "Riziko úmrtí")
            + f'<script type="application/json" class="kr-data">{data}</script>{JS_KROKY}</div>')


# Rozcestník simulací (rozcestnik_simulaci): hash = id simulace (#srdce, #kroky) otevře její pohled; hash panelu, který je
# součástí jiného pohledu (#tlak → Srdce a tlak, #obrazovka → Sezení), otevře ten pohled a posune
# na panel. Prázdný nebo neznámý hash = rozcestník. Žádný prvek nemá id rovné hashi, takže prohlížeč ani JS_NAV neposouvají
# stránku samy. Čipy na kartách převezmou výsledek z panelu (výchozí hodnoty z dat) – žádné vlastní číslo.
JS_SH = r"""<script>
(function(){
const H=document.getElementById('sh-hub');if(!H)return;const VS=[...document.querySelectorAll('.sh-v')];
const najdi=h=>{if(!h)return null;let v=VS.find(x=>x.dataset.sim===h);if(v)return[v,null];
 v=VS.find(x=>(' '+x.dataset.p+' ').includes(' sim-'+h+' '));return v?[v,document.getElementById('sim-'+h)]:null};
const M=document.getElementById('obsah'),nahoru=()=>{if(M)M.scrollTop=0;scrollTo(0,0)};
let posl=null;const T0=H.dataset.t0||(H.dataset.t0=document.title);   /* titulek v historii: „Cukrovka – Simulace…“ */
function ukaz(ev){if(!document.contains(H))return;const n=najdi(decodeURIComponent(location.hash.slice(1)));
 H.hidden=!!n;VS.forEach(v=>{v.hidden=!n||v!==n[0]});document.title=n?n[0].getAttribute('aria-label')+' – '+T0:T0;
 /* titulek: na detailu „Simulace › skupina“ (Simulace = odkaz zpět), hlavička jinak beze změny; tisk jen na detailu */
 const H1=document.querySelector('main .head h1'),TB=document.querySelector('main .head .tisk-btn');
 if(H1){if(!H1.dataset.t)H1.dataset.t=H1.textContent;H1.classList.add('bc','bc-1');
  if(n){const a=document.createElement('a');a.className='bc-r';a.href='#';a.title='Všechny simulace';a.textContent=H1.dataset.t;
   const o=document.createElement('span');o.className='bc-o';o.setAttribute('aria-hidden','true');o.innerHTML='<svg class="ico" viewBox="0 0 24 24"><path d="M9 6l6 6-6 6"/></svg>';
   const t=document.createElement('span');t.className='bc-t';t.textContent=n[0].dataset.g;H1.replaceChildren(a,o,t)}else H1.textContent=H1.dataset.t}
 if(TB)TB.style.visibility=n?'':'hidden';
 if(n){const[v,p]=n,prvni=v.querySelector('[id^="sim-"]');posl=v.dataset.sim;
  const pos=()=>{if(p&&p!==prvni)p.scrollIntoView({block:'start'});else if(ev)nahoru()};requestAnimationFrame(pos);
  /* po přechodu bez načtení (JS_NAV) stránka po skriptech sjede nahoru – panel z hashe (#tlak) pak posunout znovu */
  if(!ev&&p&&p!==prvni)document.addEventListener('evido-nova',()=>setTimeout(pos,0),{once:true});
  if(ev){const z=document.querySelector('main .head .bc-r');if(z)z.focus({preventScroll:true})}}
 else if(ev&&posl){const k=H.querySelector('.sh-k[data-sim="'+posl+'"]');if(k)requestAnimationFrame(()=>{k.scrollIntoView({block:'center'});k.focus({preventScroll:true})})}}
/* čipy karet: hodnota z panelu (data-z), barva podle štítku pásma (data-t); pod 40 let Srdce bere celoživotní riziko (data-mini) */
H.querySelectorAll('.sh-cip[data-z]').forEach(c=>{const el=document.querySelector(c.dataset.z);if(!el)return;
 let t=el.textContent.trim(),suf=c.querySelector('.sh-s');const pn=el.closest('[id^="sim-"]');
 if((!t||/^[—–?-]$/.test(t))&&pn&&pn.dataset.mini){t=pn.dataset.mini;suf=c.querySelector('.sh-s2')}
 if(!t||/^[—–?-]$/.test(t))return;c.querySelector('.sh-cv').textContent=t;c.querySelectorAll('.sh-p').forEach(x=>x.hidden=false);if(suf)suf.hidden=false;
 const tn=c.dataset.t&&document.querySelector(c.dataset.t);if(tn){const k=['ok','warn','bad','mild','crit'].find(x=>tn.classList.contains(x));if(k)c.classList.add(k)}
 c.hidden=false});
if(window.evShHash)removeEventListener('hashchange',window.evShHash);window.evShHash=ukaz;addEventListener('hashchange',ukaz);ukaz();
})();
</script>"""


# záložky celé stránky (Tělo, Jídelníček): jako JS_TABS, ale hash smí být i id prvku uvnitř záložky (#testy-kondice,
# #jak-nepadat) – otevře jeho záložku a posune na něj; bez JS (a při tisku) zůstanou vidět všechny panely.
# Přepnutí působí jako nová stránka: když lišta záložek odjela nahoru, obsah začne od ní (bez plynulého posunu).
JS_STR_TABS = r"""<script>
(function(){
const L=document.querySelector('.str-tabs');if(!L)return;const B=[...L.querySelectorAll('[role=tab]')];
const P=B.map(b=>document.getElementById(b.getAttribute('aria-controls')));
function ukaz(b,fokus){B.forEach((x,k)=>{const on=x===b;x.setAttribute('aria-selected',on);x.tabIndex=on?0:-1;P[k].hidden=!on});
 const x=b.offsetLeft-L.offsetLeft;if(x<L.scrollLeft||x+b.offsetWidth>L.scrollLeft+L.clientWidth)L.scrollLeft=x-24;if(fokus)b.focus({preventScroll:true})}
/* horní lišta telefonu (.side je tam sticky přes celou šířku) zakrývá začátek obsahu – lišta záložek se zastaví pod ní */
function nahoru(){const m=document.getElementById('obsah'),s=document.querySelector('.side'),r=s&&s.getBoundingClientRect();
 const h=r&&r.width>innerWidth/2&&r.top<=0?Math.max(0,r.bottom):0,t=Math.max(h,m?m.getBoundingClientRect().top:0);
 if(L.getBoundingClientRect().top<t){L.style.scrollMarginTop=(h+12)+'px';L.scrollIntoView({block:'start'})}}
const jdi=(b,f)=>{const zmena=b.getAttribute('aria-selected')!=='true';ukaz(b,f);if(zmena)nahoru();history.replaceState(history.state,'','#'+b.dataset.s)};
B.forEach((b,i)=>{b.addEventListener('click',()=>jdi(b));
 b.addEventListener('keydown',ev=>{const d=ev.key==='ArrowRight'?1:ev.key==='ArrowLeft'?-1:0,k=ev.key==='Home'?0:ev.key==='End'?B.length-1:-1;
  if(d){ev.preventDefault();jdi(B[(i+d+B.length)%B.length],true)}else if(k>=0){ev.preventDefault();jdi(B[k],true)}})});
/* odkaz na záložku (#kolik) na téže stránce: fokus na záložku, ať čtečka ohlásí, kde uživatel je */
function zHash(ev){if(!document.contains(L))return;const h=decodeURIComponent(location.hash.slice(1));
 let b=B.find(x=>x.dataset.s===h);if(b){const z=b.getAttribute('aria-selected')!=='true';ukaz(b,!!ev);if(z)nahoru();return}
 const el=h&&document.getElementById(h);const k=el?P.findIndex(p=>p.contains(el)):-1;
 ukaz(B[k<0?0:k]);if(k>=0)requestAnimationFrame(()=>{const tr=el.tagName==='TR';el.scrollIntoView({block:tr?'center':'start'});if(tr){setTimeout(()=>el.scrollIntoView({block:'center'}),150);el.classList.add('ev-cil');setTimeout(()=>el.classList.remove('ev-cil'),2400)}})}
if(window.evStrHash)removeEventListener('hashchange',window.evStrHash);window.evStrHash=zHash;addEventListener('hashchange',zHash);zHash();
})();
</script>"""


def zalozky_stranky(zal, popis="Části stránky"):
    """Záložky celé stránky (Fluent 2 TabList). zal = [(id, název_html, html, tečka)] – prázdné záložky vypadnou;
    tečka = je tam něco k řešení. Hash #id otevře záložku, hash prvku uvnitř otevře jeho záložku a posune na něj."""
    zal = [z for z in zal if z[2]]
    return ('<div class="ck-tabs str-tabs noprint" role="tablist" aria-label="' + popis + '">'
            + "".join(f'<button type="button" role="tab" id="tab-{i}" data-s="{i}" aria-controls="p-{i}" aria-selected="{"true" if k == 0 else "false"}"'
                      + ('' if k == 0 else ' tabindex="-1"') + f'><span>{n}</span>' + ('<span class=tab-dot aria-label="je tu něco k řešení"></span>' if t else '') + '</button>'
                      for k, (i, n, _, t) in enumerate(zal)) + '</div>'
            + "".join(f'<div role="tabpanel" class="str-p" id="p-{i}" aria-labelledby="tab-{i}">{h}</div>' for i, _, h, _ in zal)
            + JS_STR_TABS)


SH_SIPKA = ('<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg>',
            '<svg class="ico" viewBox="0 0 24 24" aria-hidden="true"><path d="M15 6l-6 6 6 6"/></svg>')

CSS_SH = (
    # rozcestník: karta „Začněte tady“ (jako lákací karta na Přehledu) + skupiny karet; pohled simulace se zpětným odkazem
    ".sh-tl{display:flex;flex-wrap:wrap;align-items:center;gap:4px 8px}.sh-tip{gap:4px;background:var(--accent-soft);color:var(--ink);border-color:transparent}.sh-tip .ico{width:14px;height:14px;stroke:var(--accent)}.sh-sk{margin:0 0 24px}.sh-sk-h{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:2px 12px;margin:0 0 8px}"
    ".sh-sk-h h2{font-size:1.25rem;margin:0}.sh-sk-h p{margin:0;font-size:.875rem;color:var(--ink-2)}"
    ".sh-karty{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:8px;margin:0;padding:0;list-style:none}@media (max-width:639px){.sh-karty{grid-template-columns:1fr}}"
    ".sh-k{display:flex;align-items:center;gap:12px;min-height:72px;height:100%;padding:12px 12px 12px 16px;border-radius:12px;background:var(--surface);border:1px solid var(--line);"
    "box-shadow:var(--shadow);color:inherit;text-decoration:none;transition:box-shadow .2s,transform .2s}"
    ".sh-k:hover{box-shadow:var(--shadow8);transform:translateY(-1px)}.sh-k:focus-visible{outline:2px solid var(--ink);outline-offset:2px}"
    ".sh-ik{flex:none;display:grid;place-items:center;width:40px;height:40px;border-radius:12px;background:var(--accent-soft);color:var(--accent)}.sh-ik .ico{width:22px;height:22px}"
    ".sh-tx{flex:1;min-width:0;display:flex;flex-direction:column;gap:2px}.sh-tx b{font-weight:600}.sh-tx>span:not(.chip){font-size:.875rem;color:var(--ink-2)}"
    ".sh-tx .sh-cip{align-self:flex-start;gap:0;margin-top:4px;white-space:pre-wrap}.sh-k>.ico{flex:none;width:20px;height:20px;color:var(--ink-2)}"
    ".sh-tisk{display:none}@media print{.sh-tisk{display:block;font-weight:600;margin:0 0 8px}}"
    ".sh-seg{display:flex;flex-wrap:wrap;gap:4px;padding:4px;margin:0 0 16px;background:var(--surface-2);border:1px solid var(--line);border-radius:12px}"
    ".sh-seg a{flex:1 1 auto;display:flex;align-items:center;justify-content:center;min-height:44px;padding:4px 12px;border-radius:8px;font-size:.875rem;color:var(--ink-2);text-decoration:none;white-space:nowrap;text-align:center}"
    ".sh-seg a:hover{background:var(--surface);color:var(--ink)}.sh-seg a[aria-current]{background:var(--accent-soft);color:var(--ink);font-weight:600;box-shadow:inset 0 0 0 2px var(--accent)}"
    ".sh-seg a:focus-visible{outline:2px solid var(--ink);outline-offset:-2px}@media (max-width:420px){.sh-seg a{padding:4px 8px}}"
    ".sh-vn{font-size:1.25rem;margin:0 0 12px}.sh-v>.panel+.panel{margin-top:16px}"
    "@media (prefers-reduced-motion:reduce){.sh-k{transition:none}.sh-k:hover{transform:none}}"
)


def rozcestnik_simulaci(skupiny, zacni=None):
    """Stránka Simulace (varianta A návrhu): nahoře karta „Začněte tady“ (z dat), pod ní skupiny karet; klik otevře pohled
    simulace se zpětným odkazem a přepínačem simulací ve skupině (žádná dlouhá řada záložek).
    skupiny = [(id, název, co je výsledkem, [simulace])], simulace = dict: id, nazev (karta), kratky (přepínač), ikona, otazka,
    panely = [html] (první = hlavní; prázdné vypadnou), cip = text čipu z dat (nebo ""), z = (selektor hodnoty, selektor štítku
    pásma, před, za, za u celoživotního) – čip převezme výsledek z panelu.
    zacni = (id simulace, nadpis, věta, ikona) nebo None. Hash #id otevře simulaci, hash panelu (#tlak) pohled, kde panel je."""
    sk = []
    for gid, gn, gp, sims in skupiny:
        sims = [dict(s, panely=[h for h in s["panely"] if h]) for s in sims]
        sims = [s for s in sims if s["panely"]]
        if sims:
            sk.append((gid, gn, gp, sims))
    if not sk:
        return ""
    # nadpis panelu by opakoval přepínač: pryč, „Z vašich dat“ jde na jeho místo vedle tlačítek (jen jednopanelové pohledy)
    bez_h = lambda h: re.sub(r'<div class="ph"><div><h2>[^<]*</h2></div>(<div class="ck-akce">.*?</div>)</div>(<div class="ck-zd">.*?</div>)',
                             r'<div class="ph ck-ph">\2\1</div>', h, count=1, flags=re.S)

    def cip(s):
        z = s.get("z")
        if not z and not s.get("cip"):
            return ""
        if not z:
            return f'<span class="chip sh-cip"><span class="sh-cv">{s["cip"]}</span></span>'
        sel, ton, pred, za, za2 = (list(z) + [""] * 5)[:5]
        return (f'<span class="chip sh-cip" data-z="{sel}"' + (f' data-t="{ton}"' if ton else "") + (" hidden" if not s.get("cip") else "") + '>'
                + (f'<span class="sh-p" hidden>{pred}</span>' if pred else "") + f'<span class="sh-cv">{s.get("cip") or ""}</span>'
                + (f'<span class="sh-s" hidden>{za}</span>' if za else "") + (f'<span class="sh-s2" hidden>{za2}</span>' if za2 else "") + '</span>')

    hub = ""
    # „Začněte tady“ = jen štítek se žárovkou na doporučené kartě (velký blok nad skupinami odebrán 2026-12-23 – opakoval kartu)
    zid, zn, zt = (zacni[0], zacni[1], zacni[2]) if zacni else (None, "", "")
    def tip(s):
        if s["id"] != zid:
            return ""
        return (f'<span class="chip sh-tip" title="{e(zn)}: {e(zt)} Vybráno podle toho, co je ve vašich datech nejdál od doporučení.">'
                f'{ikona("rec")}Začněte tady<span class="sr"> ({e(zn)})</span></span>')
    for gid, gn, gp, sims in sk:
        hub += (f'<section class="sh-sk" aria-labelledby="shs-{gid}"><div class="sh-sk-h"><h2 id="shs-{gid}">{gn}</h2><p>{gp}</p></div><ul class="sh-karty">'
                + "".join(f'<li><a class="sh-k" href="#{s["id"]}" data-sim="{s["id"]}"><span class="sh-ik">{ikona(s["ikona"])}</span>'
                          f'<span class="sh-tx"><span class="sh-tl"><b>{s["nazev"]}</b>{tip(s)}</span><span>{s["otazka"]}</span>{cip(s)}</span>{SH_SIPKA[0]}</a></li>' for s in sims)
                + '</ul></section>')
    pohledy = ""
    for gid, gn, gp, sims in sk:
        for s in sims:
            ids = [m.group(1) for h in s["panely"] for m in [re.search(r'class="panel" id="(sim-[a-z]+)"', h)] if m]
            seg = (f'<nav class="sh-seg noprint" aria-label="{gn}">'
                   + "".join(f'<a href="#{x["id"]}"' + (' aria-current="page"' if x is s else "") + f'>{x["kratky"]}</a>' for x in sims)
                   + '</nav>') if len(sims) > 1 else f'<h2 class="sh-vn">{s["nazev"]}</h2>'
            obsah = bez_h(s["panely"][0]) if len(sims) > 1 and len(s["panely"]) == 1 else "".join(s["panely"])
            pohledy += (f'<section class="sh-v" id="v-{s["id"]}" data-sim="{s["id"]}" data-p="{" ".join(ids)}" aria-label="{s["nazev"]}" data-g="{gn}" hidden>'
                        f'<p class="sh-tisk">Simulace – {gn}' + ("" if len(sims) == 1 and gn == s["nazev"] else f' – {s["nazev"]}') + '</p>'
                        + seg + obsah + '</section>')
    return f'<div class="sh-hub" id="sh-hub">{hub}</div>' + pohledy + JS_SH


# „Co kdyby“ – Krevní tlak: o kolik klesne horní (systolický) tlak při změnách životního stylu a co to znamená.
# Účinky v mmHg podle výchozího tlaku (kategorie ESC 2024, PMID 39210715: <120 nezvýšený, 120–139 zvýšený, ≥140 hypertenze):
# hubnutí −1,05/kg (Neter 2003, 12975389); sůl −4,4 g/den: hypertenze −5,39, jinak −2,42 (He 2013, 23558162);
# DASH: hypertenze −11,4, jinak −3,5 (Appel 1997, 9099655); vytrvalostní pohyb: hypertenze −8,3, zvýšený −2,1, nezvýšený −0,75
# (Cornelissen 2013, 23525435). Přínos nižšího tlaku na každých 10 mmHg (Ettehad 2016, 26724178): RR mrtvice 0,73,
# srdeční selhání 0,72, ICHS 0,83, velké KV příhody 0,80, úmrtí 0,87 – přepočteno RR^(Δ/10).
TLAK_KG = 1.05
TLAK_BMI_MR = round(1.65 / 4.83, 4)   # mmHg na 1 bod BMI: Lyall 2017 (PMID 28678979), +1,65 mmHg na 1 SD BMI, SD = 4,83
TLAK_UCINKY = {"sul": {"h": 5.39, "p": 2.42, "n": 2.42}, "dash": {"h": 11.4, "p": 3.5, "n": 3.5},
               "pohyb": {"h": 8.3, "p": 2.1, "n": 0.75}}
TLAK_RR = [("mrtvice", "mrtvice", 0.73), ("selhani", "srdeční selhání", 0.72), ("ichs", "infarkt a ischemická choroba srdce", 0.83),
           ("kv", "všechny velké nemoci srdce a cév", 0.80), ("umrti", "úmrtí na jakoukoli nemoc", 0.87)]
TLAK_ZDROJE = ("39210715", "12975389", "23558162", "9099655", "23525435", "26724178", "28678979")   # + Lyall 2017 (BMI → tlak, MR)

CSS_TLAK = (
    ".tl-num{display:flex;align-items:baseline;gap:6px;justify-content:flex-start}.tl-num .ck-d{margin-left:auto;align-self:center}.tl-num .ck-z{font-size:.875rem}"
    ".tl-sk{position:relative;width:100%;margin:22px 0 4px}"
    ".tl-pr{display:flex;gap:3px;height:10px;border-radius:99px;overflow:hidden}.tl-pr i{display:block;height:100%}"
    ".tl-m{position:absolute;top:-5px;width:20px;height:20px;margin-left:-10px;border-radius:50%;background:var(--surface);border:4px solid var(--ink);transition:left .45s cubic-bezier(.2,.8,.2,1)}"
    ".tl-dn{position:absolute;top:-4px;width:2px;height:18px;margin-left:-1px;background:var(--ink-2);border-radius:1px}"
    ".tl-os{position:relative;height:18px;margin-top:6px;font-size:.75rem;color:var(--ink-2)}.tl-os span{position:absolute;transform:translateX(-50%)}"
    ".ko-off{opacity:.45}.ko-off *{cursor:not-allowed}"
    ".ck-inl .tl-ef{display:inline-block;min-width:6.5em}.tl-ef{font-size:.75rem;font-weight:600;color:color-mix(in srgb,var(--ok) 80%,var(--ink));margin-left:6px}.tl-ef.up{color:color-mix(in srgb,var(--bad) 80%,var(--ink))}"
    ".kr-odem li.up{border-style:solid;border-color:transparent;background:var(--bad-soft);color:var(--ink)}.kr-odem li.up svg{stroke:var(--bad);opacity:1}"
    "@media (prefers-reduced-motion:reduce){.tl-m{transition:none}}"
)

JS_TLAK = r"""<script>
(function(){
const R=document.getElementById('sim-tlak');if(!R)return;
const D=JSON.parse(R.querySelector('.tl-data').textContent),q=s=>R.querySelector(s),T=k=>{const e=R.querySelector('.ck-tx [data-k="'+k+'"]');return e?e.cloneNode(true):document.createElement('span')};
const L=EVLOC,f1=x=>x.toLocaleString(L,{maximumFractionDigits:1});
const MIN=100,MAX=180,X=v=>(Math.max(MIN,Math.min(MAX,v))-MIN)/(MAX-MIN)*100;
const s={bmi:D.bmi,sul:0,dash:0,pohyb:0},S0=Object.assign({},s);
/* BMI: hubnutí při nadváze (nad BMI 25, nejvýš 15 kg) −1,05 mmHg/kg (Neter 2003, RCT); jinak (přibírání, pod BMI 25)
   +1,65 mmHg na 1 SD BMI = 4,83 (Lyall 2017, mendelovská randomizace) */
const V2=D.v*D.v,kgB=b=>b*V2;
function vahaUcinek(){const b0=D.bmi,b=s.bmi;if(!b0||b===b0)return 0;if(b>b0)return-(b-b0)*D.mr;
 let kg=0,zb=b0-b;if(b0>25){const dol=Math.max(b,25);kg=Math.min(15,kgB(b0)-kgB(dol));zb-=kg/V2}return kg*D.kg+zb*D.mr}
q('.tl-dn').style.left=X(D.sbp)+'%';
const ucinek=k=>k==='kg'?vahaUcinek():(s[k]?D.ef[k]:0);
let nTed=D.sbp,anim;
function cislo(cil){const el=q('.ck-n'),od=nTed;nTed=cil;cancelAnimationFrame(anim);
 if(matchMedia('(prefers-reduced-motion: reduce)').matches||od===cil){el.textContent=cil;return}
 const t0=performance.now(),krok=t=>{const k=Math.min(1,(t-t0)/350);el.textContent=Math.round(od+(cil-od)*(1-Math.pow(1-k,3)));if(k<1)anim=requestAnimationFrame(krok)};anim=requestAnimationFrame(krok)}
function kresli(){
 /* účinky se ve skutečnosti úplně nesčítají (DASH už obsahuje méně soli, hubnutí a pohyb se překrývají) – opatrný odhad:
    největší pokles celý, další vždy poloviční (1, ½, ¼, ⅛); nárůst tlaku (přibírání) se přičte celý */
 const uc=['kg','sul','dash','pohyb'].map(ucinek),kl=uc.filter(u=>u>0).sort((a,b)=>b-a);
 let pokles=uc.filter(u=>u<0).reduce((a,u)=>a+u,0)+kl.reduce((a,u,i)=>a+u/Math.pow(2,i),0);
 const sl=q('.tl-scit');if(sl)sl.style.visibility=kl.length<2?'hidden':'';
 ['kg','sul','dash','pohyb'].forEach((k,i)=>{const u=uc[i];const el=q('.tl-ef[data-k="'+k+'"]');if(el){el.textContent=Math.abs(u)>=.05?(u>0?'−':'+')+f1(Math.abs(u))+' mmHg':'';el.classList.toggle('up',u<0)}});
 const nove=Math.max(MIN,Math.min(200,Math.round(D.sbp-pokles))),d=D.sbp-nove;
 cislo(nove);q('.tl-m').style.left=X(nove)+'%';q('.tl-mn').textContent=nove;const md=q('.ck-md');md.hidden=!d;md.className='chip ck-md '+(d>0?'down':'up');md.textContent=(d>0?'−':'+')+Math.abs(d);
 const p=nove<120?['ok','c-n']:nove<140?['warn','c-p']:['bad','c-h'];
 const ch=q('.tl-kat');ch.className='chip tl-kat '+p[0];ch.replaceChildren(document.createElement('i'),T(p[1]));q('.tl-m').style.borderColor='var(--'+p[0]+')';
 const de=q('.ck-d');de.hidden=!d;if(d){de.className='chip ck-d '+(d>0?'down':'up');de.textContent=(d>0?'−':'+')+Math.abs(d)+' mmHg'}
 R.querySelectorAll('.tl-rr li').forEach(li=>{const rr=+li.dataset.rr,pct=Math.round((1-Math.pow(rr,d/10))*100);li.classList.toggle('on',pct>0);li.classList.toggle('up',pct<0);li.querySelector('b').textContent=pct>0?'−'+pct+' %':pct<0?'+'+(-pct)+' %':'–'});
 const vk=q('#tl-bmi');if(vk){vk.style.setProperty('--p',((s.bmi-vk.min)/(vk.max-vk.min)*100)+'%');q('.tl-kv').textContent=f1(s.bmi);q('.tl-kg').textContent=Math.round(kgB(s.bmi));vk.setAttribute('aria-valuetext','BMI '+f1(s.bmi)+', '+Math.round(kgB(s.bmi))+' kg')}
 q('.ck-reset').hidden=Object.keys(s).every(k=>s[k]===S0[k]);
 R.querySelectorAll('.ck-seg').forEach(g=>g.querySelectorAll('button').forEach(bt=>bt.setAttribute('aria-pressed',String(+bt.dataset.v===s[g.dataset.k]))));
 /* Srdce a tlak: o kolik se tlak změnil, posune horní tlak ve výpočtu SCORE2 (JS_SRDCE poslouchá na společném obalu) */
 if(V)V.dispatchEvent(new CustomEvent('ev-tlak',{detail:{d}}))}
/* zrcadlo výsledku Srdce a cévy (jen ve spojení se Srdcem): text a štítek změny bere z události ev-srdce */
const V=q('.tl-s2')&&R.closest('.sh-v');
if(V)V.addEventListener('ev-srdce',ev=>{const x=ev.detail;q('.tl-s2l').textContent=x.l;q('.tl-s2v').textContent=x.v;const c=q('.tl-s2d');c.hidden=!x.d;if(x.d){c.className='chip ck-d tl-s2d '+x.dc;c.textContent=x.d}});
const mini=q('.ck-mini');if(window.IntersectionObserver){let vP=false,vV=true;const up=()=>{const mn=document.querySelector('.mobnav'),r=mn&&mn.getBoundingClientRect();if(r&&r.height)mini.style.setProperty('--ck-b',(innerHeight-r.top+12)+'px');mini.classList.toggle('on',vP&&!vV)};new IntersectionObserver(e=>{vP=e[0].isIntersecting;up()}).observe(R);new IntersectionObserver(e=>{vV=e[0].isIntersecting;up()},{threshold:.35}).observe(q('.tl-num'))}
const vk=q('#tl-bmi');if(vk){vk.parentNode.style.setProperty('--d',(D.bmi-vk.min)/(vk.max-vk.min));vk.addEventListener('input',()=>{s.bmi=+vk.value;kresli()})}
R.querySelectorAll('.ck-seg').forEach(g=>g.addEventListener('click',ev=>{const b=ev.target.closest('button');if(!b)return;s[g.dataset.k]=+b.dataset.v;kresli()}));
q('.ck-reset').addEventListener('click',()=>{Object.assign(s,S0);if(vk)vk.value=s.bmi;kresli()});
kresli()})();
</script>"""


def simulator_tlak(tlak, vaha, vyska, odkazy, vaha_datum=None, se_srdcem=False):
    """Panel Krevní tlak. tlak = poslední záznam měření (hodnota „129/84“, datum), vaha/vyska = poslední váha a výška (nebo None),
    vaha_datum = datum vážení –
    posuvník BMI působí jen nad BMI 25 (Neter 2003 zkoumal lidi s nadváhou; přibírání = stejný účinek obráceně, úvaha);
    odkazy = HTML odkazy na zdroje v pořadí TLAK_ZDROJE.
    se_srdcem = panel je pod simulací Srdce a cévy (stránka Simulace, „Srdce a tlak“): nižší tlak se propíše do SCORE2 nahoře,
    proto se čipy přínosu z Ettehad 2016 neukazují (jinak by se přínos tlaku počítal dvakrát) – místo nich zrcadlo výsledku SCORE2."""
    try:
        sbp = int(str(tlak["hodnota"]).split("/")[0])
    except (TypeError, KeyError, ValueError):
        return ""
    stav = "h" if sbp >= 140 else "p" if sbp >= 120 else "n"
    ef = {k: v[stav] for k, v in TLAK_UCINKY.items()}
    bmi = round(vaha / (vyska / 100) ** 2 * 2) / 2 if vaha and vyska else None   # na půl bodu jako posuvník
    data = json.dumps({"sbp": sbp, "kg": TLAK_KG, "mr": TLAK_BMI_MR, "ef": ef, "bmi": bmi, "v": vyska / 100 if vyska else 0})
    kat = {"h": "vysoký tlak (hypertenze)", "p": "zvýšený", "n": "v pořádku"}[stav]
    # každý údaj ve vlastním <span> (překlad po uzlech); za hodnotou stáří měření, u starších než rok výzva k novému měření
    (st_h, st_s), (sv_h, sv_s) = stari_span(tlak.get("datum")), stari_span(vaha_datum) if bmi else ("", False)
    z_dat = (f'<span>tlak {e(tlak["hodnota"])} mmHg</span> <span>({kat})</span>' + st_h
             + (f', <span>BMI {cislo(bmi)} ({cislo(round(vaha))} kg)</span>' + sv_h if bmi else "") + "."
             + (STARI_VETA if st_s or sv_s else ""))

    def seg(k):
        return (f'<div class="ck-seg" data-k="{k}" role="group"><button type="button" data-v="0" aria-pressed="true">Ne</button>'
                '<button type="button" data-v="1" aria-pressed="false">Ano</button></div>')

    def radek(k, nazev, pozn):
        return (f'<div class="ck-r ck-inl"><div class="ck-inl-t"><div class="ck-l"><span class="ck-lt">{nazev}</span><span class="tl-ef" data-k="{k}"></span></div>'
                f'<p class="small muted" style="margin:2px 0 0">{pozn}</p></div>{seg(k)}</div>')
    rr = "".join(f'<li data-rr="{r}">{CIP_IKONY}<span>{t}</span><b>–</b></li>' for _, t, r in TLAK_RR)
    ucinky = [("Zhubnout 1 kg (nad BMI 25)", "−1", 1), ("BMI o 1 bod vyšší (přibírání)", "+" + cislo(round(TLAK_BMI_MR, 1)), 6),
              ("Méně soli – o 4 g denně (necelá lžička)", "−" + cislo(round(ef["sul"], 1)), 2),
              ("Strava DASH", "−" + cislo(round(ef["dash"], 1)), 3), ("Vytrvalostní pohyb pravidelně", "−" + cislo(round(ef["pohyb"], 1)), 4)]
    dlg = ('<dialog class="dlg" id="tl-dlg" aria-labelledby="tl-dlg-h" onclick="if(event.target===this)this.close()"><div class="dlg-in">'
           '<div class="dlg-hl"><div><h2 id="tl-dlg-h">Jak simulátor funguje</h2><p class="small muted">Krevní tlak – co sníží horní tlak a co to udělá se srdcem a mozkem</p></div>'
           '' + DLG_X + '</div>'
           '<div class="ck-nav">'
           f'<h3>Co počítá</h3><p>Začíná u vašeho posledního změřeného horního (systolického) tlaku a odečte, o kolik ho v klinických studiích '
           'snížily jednotlivé změny. Účinek záleží na tom, jak vysoký tlak je – u vysokého tlaku pomáhají změny víc, proto simulátor bere čísla '
           'pro vaši skupinu.</p>'
           f'<h3>Váha</h3><p>Při nadváze (BMI nad 25) klesl v klinických studiích horní tlak asi o 1 mmHg s každým shozeným kilem ({odkazy[1]}) – '
           'simulátor to počítá nejvýš z 15 kg, větší úbytky studie skoro nezkoumaly. Jinak – při přibírání nebo pod BMI 25 – bere čísla '
           f'z genetické studie se 120 tisíci lidmi ({odkazy[6]}): o 4,8 bodu vyšší BMI znamená asi o 1,7 mmHg vyšší horní tlak a o 64 % '
           'vyšší riziko vysokého tlaku. Je to dlouhodobý rozdíl mezi lidmi, ne rychlá změna – proto je menší než účinek hubnutí.</p>'
           '<p style="margin-top:8px">Když tlak stoupne, ukáže se o kolik vyšší je riziko – ve stejném poměru jako přínos nižšího tlaku.</p>'
           f'<h3>Kategorie tlaku</h3><p>Podle evropských doporučení ({odkazy[0]}): pod 120 je tlak v pořádku, 120–139 je zvýšený, '
           'od 140 jde o vysoký tlak (hypertenzi).</p>'
           '<table class="ck-pt stk"><thead><tr><th scope="col">Změna</th><th scope="col">Horní tlak u vás</th><th scope="col">Zdroj</th></tr></thead><tbody>'
           + "".join(f'<tr><td>{n}</td><td class="num">{v} mmHg</td><td>{odkazy[i]}</td></tr>' for n, v, i in ucinky)
           + '</tbody></table>'
           '<p style="margin-top:8px">Strava DASH = hodně zeleniny, ovoce, luštěnin, ořechů a mléčných výrobků s málo tukem, málo tučného masa, '
           'sladkostí a slazených nápojů. Vytrvalostní pohyb = chůze, běh, kolo nebo plavání, ve studiích nejčastěji 3–5× týdně 30–60 minut.</p>'
           f'<h3>Co to znamená</h3><p>Souhrn 123 studií ({odkazy[5]}): každých 10 mmHg nižšího horního tlaku sníží riziko mrtvice asi o čtvrtinu, '
           'srdečního selhání také, infarktu o šestinu a úmrtí o 13 % – podobně při vyšším i nižším výchozím tlaku. Pro jiný pokles se to '
           'přepočítá ve stejném poměru.</p>'
           + ('<p style="margin-top:8px">Tady se tato procenta neukazují: nižší tlak se rovnou propíše do rizika infarktu a mrtvice '
              'v simulaci Srdce a cévy nahoře (rovnice SCORE2) – kdyby se ukazovalo obojí, počítal by se stejný přínos dvakrát. '
              'Rovnice SCORE2 ale nevznikla pro tlak snížený změnami životního stylu – ukazuje riziko lidí, kteří takový tlak mají. '
              'Je to proto jen odhad.</p>' if se_srdcem else "")
           + '<h3>Je to odhad</h3><p>Účinky jsou průměry ze studií a u jednotlivých lidí se liší. Když jich zapnete víc, úplně se nesečtou (strava DASH už obsahuje méně soli, hubnutí a pohyb se překrývají). '
           'Simulace proto počítá největší účinek celý a každý další jen napůl – je to opatrný odhad, ne výsledek studie. '
           'Přínosy nižšího tlaku pocházejí hlavně ze studií s léky – u změn životního stylu se předpokládá podobný účinek. Jedno měření '
           'v ordinaci nestačí: tlak si změřte doma několik dní po sobě, ráno i večer. Léky na tlak neměňte bez lékaře.</p>'
           + RR_DLG + '<h3>Co znamená „úmrtí“</h3><p>Jde o úmrtí na nemoci – hlavně srdce a cév, rakovinu, cukrovku nebo plíce. Přesně vzato studie počítají všechna úmrtí, tedy i úrazy, jako je přejetí autem. Těch je ale jen malá část a na číslech skoro nic nemění.</p></div></div></dialog>')
    tx = ('<div class="ck-tx" aria-hidden="true"><span data-k="c-n">v pořádku</span><span data-k="c-p">zvýšený</span>'
          '<span data-k="c-h">vysoký tlak</span></div>')
    osa = "".join(f'<span style="left:{(v - 100) / 80 * 100:.2f}%">{v}</span>' for v in (100, 120, 140, 160, 180))
    pasy = "".join(f'<i style="flex-grow:{b};background:var(--{c});opacity:.35"></i>' for b, c in ((20, "ok"), (20, "warn"), (40, "bad")))
    vaha_r = ('<div class="ck-r"><div class="ck-l"><label for="tl-bmi">Váha (BMI)</label><span class="ck-h">BMI <b class="tl-kv"></b> '
              '<span class="muted">(<span class="tl-kg"></span> kg)</span><span class="tl-ef" data-k="kg"></span></span></div>'
              f'<div class="ck-sw"><input class="ck-s" type="range" id="tl-bmi" min="18" max="40" step="0.5" value="{bmi}"><span class="ck-dnes">vaše váha</span></div></div>') if bmi else ""
    pri = (f'<div class="ck-pri"><span class="ck-lt">Co by to znamenalo</span><ul class="kr-odem tl-rr">{rr}</ul>{RR_POZN}' if not se_srdcem else
           # zrcadlo výsledku Srdce a cévy (plní JS_TLAK z události ev-srdce) – přínos nižšího tlaku jen jednou, přes SCORE2
           '<div class="ck-pri tl-s2"><span class="ck-lt">Co by to znamenalo</span>'
           '<p class="small" style="margin:6px 0 0"><span class="tl-s2l">Riziko infarktu a mrtvice za 10 let</span>: <b class="tl-s2v">–</b> '
           '<span class="chip ck-d tl-s2d" hidden></span></p>'
           '<p class="small muted" style="margin:4px 0 0">Nižší tlak se propíše do výsledku Srdce a cévy nahoře – počítá se jen tam, ne dvakrát.</p>')
    return (f'<div class="panel" id="sim-tlak"><div class="ph"><div><h2>{"Krevní tlak – co ho sníží" if se_srdcem else "Krevní tlak"}</h2></div>'
            '<div class="ck-akce"><button type="button" class="btn ghost sm ck-reset" hidden>Vrátit na výchozí</button>'
            f'<button type="button" class="btn ghost sm" aria-haspopup="dialog" onclick="document.getElementById(\'tl-dlg\').showModal()">{ikona("help")}<span>Jak to funguje</span></button></div></div>'
            + puvod(z_dat,
                    "" if bmi else "váha – posuvník váhy se proto neukazuje.")
            + '<div class="ck-grid"><div class="ck-lev"><div class="ck-vysl" aria-live="polite"><div class="ck-hl"><span class="ck-pop">Horní tlak</span><div class="ck-st"><span class="chip tl-kat"></span></div></div>'
            '<div class="tl-num"><span class="ck-n"></span><span class="ck-z">mmHg</span><span class="chip ck-d" hidden></span></div>'
            f'<div class="tl-sk" aria-hidden="true"><div class="tl-pr">{pasy}</div><span class="tl-dn"></span><span class="tl-m"></span><div class="tl-os">{osa}</div></div>'
            + pri +
            '<p class="small ck-lekar"><b>Léky na tlak neměňte ani nevysazujte bez lékaře</b> – ani když změny životního stylu tlak sníží.</p></div>'
            '</div>'
            '</div><div class="ck-ovl">' + vaha_r
            + radek("sul", "Méně soli", "o 4 g denně – necelá lžička")
            + radek("dash", "Strava DASH", "hodně zeleniny, ovoce a luštěnin, málo tučného a sladkého")
            + radek("pohyb", "Vytrvalostní pohyb", "chůze, běh nebo kolo 3–5× týdně 30–60 minut")
            + '<p class="small muted tl-scit" style="visibility:hidden;margin:8px 0 0">Účinky se úplně nesčítají, proto každá další změna počítá jen napůl.</p>'
            + '</div></div>'
            + '<div class="ck-mini" aria-hidden="true"><b class="tl-mn"></b><span class="ck-mz">mmHg</span><span class="chip ck-md down" hidden></span></div>'
            + dlg + tx + f'<script type="application/json" class="tl-data">{data}</script>{JS_TLAK}</div>')


# „Simulace“ – Srdce a cévy: 10leté riziko infarktu nebo mrtvice (smrtelných i nesmrtelných) podle SCORE2
# (SCORE2 working group, Eur Heart J 2021, PMID 34120177), 40–69 let bez cukrovky; s cukrovkou 2. typu SCORE2-Diabetes,
# od 70 let SCORE2-OP (konstanty níže). Ne po nemoci srdce a cév ani s cukrovkou 1. typu.
# Koeficienty a základní přežití z článku (Table 2 / Suppl. Methods), přepočet na region z Suppl. Methods Table 3;
# Česko je „high risk“ region (Suppl. Table 6). Ověřeno na příkladu z abstraktu (50 let, kuřák, 140 mmHg, TC 5,5, HDL 1,3:
# low muž 5,9 / žena 4,2 %, very high 14,0 / 13,7 %). Kategorie podle věku z doporučení ESC 2021 (PMID 34458905).
SCORE2_K = {"muz": {"age": .3742, "smk": .6012, "sbp": .2777, "tc": .1458, "hdl": -.2698,
                    "a_smk": -.0755, "a_sbp": -.0255, "a_tc": -.0281, "a_hdl": .0426, "s0": .9605},
            "zena": {"age": .4648, "smk": .7744, "sbp": .3131, "tc": .1002, "hdl": -.2606,
                     "a_smk": -.1088, "a_sbp": -.0277, "a_tc": -.0226, "a_hdl": .0613, "s0": .9776}}
SCORE2_REGION = {"muz": (.3207, .9360), "zena": (.5710, .9369)}   # high-risk region (Česko) – SCORE2 i SCORE2-Diabetes
# SCORE2-Diabetes (Eur Heart J 2023, PMID 37247330), cukrovka 2. typu: Supplementary Methods Table 1 (kombinované log SHR,
# základní přežití 0,9605 / 0,9776 a přepočet na region stejný jako SCORE2). Ověřeno na příkladu z článku (moderate region,
# 60 let, nekuřák, 140 mmHg, TC 5,5, HDL 1,3: HbA1c 50, eGFR 90, zjištění v 60 → muž 11,0 %; HbA1c 70, eGFR 60, v 50 →
# muž 17,2 %, žena 12,7 %). HbA1c v mmol/mol (IFCC), eGFR podle CKD-EPI 2009.
SCORE2_DM_K = {"muz": {"age": .5368, "smk": .4774, "sbp": .1322, "dm": .6457, "tc": .1102, "hdl": -.1087, "a_smk": -.0672,
                       "a_sbp": -.0268, "a_dm": -.0983, "a_tc": -.0181, "a_hdl": .0095, "vdg": -.0998, "hba1c": .0955,
                       "egfr": -.0591, "egfr2": .0058, "a_hba1c": -.0134, "a_egfr": .0115, "s0": .9605},
               "zena": {"age": .6624, "smk": .6139, "sbp": .1421, "dm": .8096, "tc": .1127, "hdl": -.1568, "a_smk": -.1122,
                        "a_sbp": -.0167, "a_dm": -.1272, "a_tc": -.0200, "a_hdl": .0186, "vdg": -.118, "hba1c": .1173,
                        "egfr": -.0640, "egfr2": .0062, "a_hba1c": -.0196, "a_egfr": .0169, "s0": .9776}}
# SCORE2-OP (Eur Heart J 2021, PMID 34120185), od 70 let: Supplementary Methods Table 2–3 (koeficienty na 4 místa, centrování
# věk 73, TK 150, TC 6, HDL 1,4; S0 0,7576 / 0,8082, průměr LP 0,0929 / 0,229) – ověřeno na příkladu z přílohy (75 let, kuřák,
# 140, TC 5,5, HDL 1,3: nepřepočtené riziko žena 24,4 %, muž 29,7 %). Přepočet high region ze Suppl. Methods Table 1.
# Škály z Table 1 ověřeny proti oficiálním tabulkám rizika (SCORE2-OP Fig. 3 = ESC 2021, panel high i low region, 70–79 let):
# při HDL ~1,1 (muži) / ~1,25 (ženy) a středech kategorií sedí 96/96 a 64/64 políček v ±1 p. b. (průměr |rozdíl| < 0,3).
# Škály ze vzorového výpočtu v příloze (−0,85/0,82; −0,61/0,89) tabulkám neodpovídají – jsou zastaralé, nepoužívat.
SCORE2_OP_K = {"muz": {"age": .0634, "dm": .4245, "smk": .3524, "sbp": .0094, "tc": .0850, "hdl": -.3564, "a_dm": -.0174,
                       "a_smk": -.0247, "a_sbp": -.0005, "a_tc": .0073, "a_hdl": .0091, "s0": .7576, "mean": .0929},
               "zena": {"age": .0789, "dm": .6010, "smk": .4921, "sbp": .0102, "tc": .0605, "hdl": -.3040, "a_dm": -.0107,
                        "a_smk": -.0255, "a_sbp": -.0004, "a_tc": -.0009, "a_hdl": .0154, "s0": .8082, "mean": .229}}
SCORE2_OP_REGION = {"muz": (.08, 1.15), "zena": (.38, 1.09)}
SCORE2_ZDROJE = ("34120177", "34458905", "34120185", "37247330", "37622663")   # SCORE2, ESC 2021, SCORE2-OP, SCORE2-Diabetes, ESC 2023 cukrovka
# LIFE-CVD2 (Hageman, Eur J Prev Cardiol 2024, PMID 38752762) – celoživotní riziko, platí od 35 do 90 let, bez cukrovky a bez
# nemoci srdce a cév. Dvě Coxovy rovnice (KV příhody, úmrtí z jiných příčin) s věkem jako časovou osou: tabulka života po 1 roce
# do 100 let, věk v rovnici = dosažený věk v daném roce, přežití S·(1 − p_kv − p_jiné). Riziko do 80 let = součet ročních rizik
# příhody od dnešního věku do 80; medián let bez KVO = věk, kdy přežití bez příhody klesne pod 0,5. Koeficienty Suppl. Table S3
# (člen cukrovky se v praxi nepoužívá), základní přežití Table S4, přepočet na high region (Česko) Table S5.
# Léčba (Suppl. Methods): riziko s léčbou = 1 − (1 − riziko)^HR v každém roce; přestat kouřit HR 0,60 KV / 0,73 jiné úmrtí.
# Ověřeno proti tabulkám v Appendix S1: riziko do 80 let (low i high region, 40–79 let) 489/512 a 498/512 políček v ±1 p. b.
# (HDL tabulek není uvedeno, odhad 1,5 ž / 1,2 m); zisk let z odvykání kouření (všechny 4 regiony, 40–89 let) 312/320 v ±0,2 roku,
# zbylých 8 je jeden řádek tabulky (65–69 let, tlak 100–119), který je v příloze nemonotónní; příklad z článku (40letý muž
# přestane kouřit: low 5,0, very high 6,3 roku) sedí přesně.
# Tlak −10 mmHg (HR 0,80) a LDL −1 mmol/l (HR 0,78) jen na KV příhody: tabulky Appendix S1 (tlak z kategorie na 135 mmHg,
# LDL −40 % z non-HDL − 0,8) sedí ve 4 regionech 1278/1280 a 2545/2560 políček v ±0,2 roku; příklady z článku (40 let −10 mmHg:
# muž 0,9 / 1,7, žena 0,9 / 1,6; 52letá žena LDL −1: 1,1 / 1,9) sedí. Příklady s kouřící ženou (abstrakt; odvykání žen
# 4,2 / 4,8) nesedí ani s tabulkami autorů (very high 40–44 let tabulka 6,8) – chyba v textu, výpočet se drží tabulek.
LIFECVD2_K = {"muz": {"cvd": {"age": .0977, "smk": .6425, "sbp": .2894, "tc": .1521, "hdl": -.2744, "a_smk": -.063, "a_sbp": -.0373, "a_tc": -.0291, "a_hdl": .0424},
                      "nc": {"age": -.0081, "smk": .7987, "sbp": .0745, "tc": -.0878, "hdl": .0979, "a_smk": -.0682, "a_sbp": -.0371, "a_tc": -.0007, "a_hdl": -.0245}},
              "zena": {"cvd": {"age": .119, "smk": .8202, "sbp": .3358, "tc": .1019, "hdl": -.2457, "a_smk": -.1001, "a_sbp": -.0509, "a_tc": -.0299, "a_hdl": .041},
                       "nc": {"age": -.1035, "smk": .7806, "sbp": .058, "tc": -.0461, "hdl": -.0524, "a_smk": -.0154, "a_sbp": -.0187, "a_tc": -.0174, "a_hdl": .0143}}}
# roční základní přežití pro věk 35, 36, … 100
LIFECVD2_S0 = {"muz": {"cvd": (.99905, .99912, .99915, .99912, .99906, .99897, .99886, .99873, .99859, .99837, .99810, .99782, .99757, .99739, .99724, .99710, .99697, .99683, .99666, .99647, .99626, .99604, .99585, .99568, .99554, .99541, .99527, .99511, .99488, .99455, .99415, .99370, .99323, .99278, .99232, .99184, .99131, .99072, .99005, .98926, .98836, .98734, .98621, .98497, .98359, .98201, .98017, .97801, .97534, .97152, .96682, .96166, .95646, .95143, .94587, .94009, .93461, .92996, .92647, .92337, .92060, .91827, .91651, .91543, .91515, .91579),
                       "nc": (.99921, .99923, .99922, .99920, .99916, .99911, .99906, .99899, .99892, .99884, .99874, .99862, .99850, .99835, .99818, .99799, .99777, .99754, .99731, .99705, .99678, .99649, .99617, .99581, .99539, .99492, .99442, .99390, .99337, .99284, .99227, .99166, .99097, .99019, .98929, .98826, .98712, .98586, .98450, .98299, .98130, .97939, .97722, .97473, .97170, .96816, .96414, .95971, .95484, .94918, .94274, .93559, .92781, .91932, .90943, .89842, .88671, .87473, .86279, .85053, .83786, .82481, .81139, .79762, .78351, .76909)},
               "zena": {"cvd": (.99975, .99970, .99964, .99957, .99951, .99944, .99936, .99929, .99921, .99912, .99902, .99893, .99885, .99879, .99875, .99871, .99867, .99862, .99856, .99847, .99836, .99824, .99812, .99801, .99790, .99778, .99766, .99752, .99737, .99720, .99701, .99680, .99656, .99631, .99602, .99570, .99533, .99490, .99438, .99373, .99294, .99202, .99100, .98988, .98857, .98705, .98531, .98335, .98112, .97839, .97520, .97161, .96768, .96338, .95830, .95259, .94648, .94021, .93397, .92755, .92089, .91401, .90691, .89962, .89215, .88449),
                        "nc": (.99964, .99960, .99955, .99950, .99945, .99939, .99934, .99928, .99921, .99915, .99909, .99902, .99894, .99885, .99873, .99859, .99843, .99827, .99810, .99792, .99772, .99752, .99730, .99708, .99686, .99662, .99637, .99609, .99576, .99537, .99492, .99443, .99391, .99335, .99277, .99213, .99142, .99062, .98970, .98865, .98742, .98603, .98445, .98264, .98044, .97785, .97492, .97170, .96822, .96432, .95992, .95494, .94933, .94292, .93512, .92606, .91596, .90507, .89349, .88056, .86630, .85085, .83435, .81694, .79878, .77999)}}
LIFECVD2_REGION = {"muz": ((-.2823, .9427), (.218, 1.0521)), "zena": ((-.2276, .9132), (.5902, 1.0991))}   # high region: (KV, jiné úmrtí)
LIFECVD2_ZDROJ = "38752762"


def life_cvd2(pohl, vek, sbp, tc, hdl, kouri, hr_kv=1.0, hr_jine=1.0):
    """LIFE-CVD2, high region (Česko): vrátí (riziko infarktu nebo mrtvice do 80 let v %, tabulka [(věk, přežití bez příhody)]
    od dnešního věku do 101). Stejný výpočet je v JS_SRDCE."""
    import math
    K, S0, (sk_c, sk_n), c = LIFECVD2_K[pohl], LIFECVD2_S0[pohl], LIFECVD2_REGION[pohl], 1 if kouri else 0
    s, t, h = (sbp - 120) / 20, tc - 6, (hdl - 1.3) / .5
    cal = lambda r, sk: 1 - math.exp(-math.exp(sk[0] + sk[1] * math.log(-math.log(1 - r))))
    S, lr, rows = 1.0, 0.0, []
    for vt in range(vek, 101):
        a = (vt - 60) / 5
        lp = {m: (k["age"] * a + k["smk"] * c + k["sbp"] * s + k["tc"] * t + k["hdl"] * h + k["a_smk"] * a * c + k["a_sbp"] * a * s
                  + k["a_tc"] * a * t + k["a_hdl"] * a * h) for m, k in K.items()}
        pc = 1 - (1 - cal(1 - S0["cvd"][vt - 35] ** math.exp(lp["cvd"]), sk_c)) ** hr_kv
        pn = 1 - (1 - cal(1 - S0["nc"][vt - 35] ** math.exp(lp["nc"]), sk_n)) ** hr_jine
        if vt < 80:
            lr += S * pc
        rows.append((vt, S))
        S = max(0.0, S * (1 - pc - pn))
    rows.append((101, S))
    return 100 * lr, rows


def vek_pri_preziti(rows, hladina=.5):
    """Věk, kdy přežití bez příhody klesne pod hladinu (lineárně mezi roky); None, když ani v 101 neklesne."""
    for (t0, s0), (t1, s1) in zip(rows, rows[1:]):
        if s1 < hladina:
            return t0 + (s0 - hladina) / (s0 - s1)
    return None


def score2(pohl, vek, sbp, tc, hdl, kouri, dm=None):
    """10leté riziko (%) infarktu nebo mrtvice, high-risk region (Česko). 40–69 let SCORE2, s cukrovkou 2. typu SCORE2-Diabetes
    (dm = {"hba1c": mmol/mol, "egfr": ml/min/1,73 m², "vdg": věk při zjištění}), od 70 let SCORE2-OP. Stejný výpočet je v JS_SRDCE."""
    import math
    c = 1 if kouri else 0
    if vek >= 70:
        k, a, s, t, h, m = SCORE2_OP_K[pohl], vek - 73, sbp - 150, tc - 6, hdl - 1.4, 1 if dm else 0
        lp = (k["age"] * a + k["dm"] * m + k["smk"] * c + k["sbp"] * s + k["tc"] * t + k["hdl"] * h
              + k["a_dm"] * a * m + k["a_smk"] * a * c + k["a_sbp"] * a * s + k["a_tc"] * a * t + k["a_hdl"] * a * h)
        r, (s1, s2) = 1 - k["s0"] ** math.exp(lp - k["mean"]), SCORE2_OP_REGION[pohl]
    else:
        a, s, t, h = (vek - 60) / 5, (sbp - 120) / 20, tc - 6, (hdl - 1.3) / .5
        k = SCORE2_DM_K[pohl] if dm else SCORE2_K[pohl]
        lp = (k["age"] * a + k["smk"] * c + k["sbp"] * s + k["tc"] * t + k["hdl"] * h
              + k["a_smk"] * a * c + k["a_sbp"] * a * s + k["a_tc"] * a * t + k["a_hdl"] * a * h)
        if dm:
            d, g, e_ = (min(dm["vdg"], vek) - 50) / 5, (dm["hba1c"] - 31) / 9.34, (math.log(dm["egfr"]) - 4.5) / .15
            lp += (k["dm"] + k["a_dm"] * a + k["vdg"] * d + k["hba1c"] * g + k["egfr"] * e_ + k["egfr2"] * e_ * e_
                   + k["a_hba1c"] * a * g + k["a_egfr"] * a * e_)
        r, (s1, s2) = 1 - k["s0"] ** math.exp(lp), SCORE2_REGION[pohl]
    return 100 * (1 - math.exp(-math.exp(s1 + s2 * math.log(-math.log(1 - r)))))


def egfr_ckdepi2009(kreat_umol, vek, pohl):
    """eGFR (ml/min/1,73 m²) podle CKD-EPI 2009 bez rasového členu – rovnice, se kterou počítá SCORE2-Diabetes."""
    k, al = (0.7, -0.329) if pohl == "zena" else (0.9, -0.411)
    x = kreat_umol / 88.4 / k
    return 141 * min(x, 1) ** al * max(x, 1) ** -1.209 * 0.993 ** vek * (1.018 if pohl == "zena" else 1)


CSS_SRDCE = (
    "#sim-srdce .tl-os span{white-space:nowrap}#sim-srdce .tl-os span:first-child{transform:none}#sim-srdce .tl-os span:last-child{transform:translateX(-100%)}"
    ".s2-zl{margin:0;padding-left:20px}.s2-zl li{margin:2px 0}"
    ".s2-cz{margin-top:20px;padding-top:16px;border-top:1px solid var(--line)}p.s2-cz{margin-bottom:0}"
    # hlavní výsledek = řádek Teď → Se změnami (sto_box(True)), pod ním stupnice a věta
    ".s2-top{display:flex;align-items:center;gap:16px}.s2-top-l{flex:1;min-width:0}.s2-top-l .ck-hl{flex-wrap:wrap;justify-content:flex-start;column-gap:12px}"
    ".s2-viz p{margin:0}.s2-lrw[hidden]+.s2-zivot{margin-top:0}"
    # stužka „Léta bez infarktu a mrtvice“
    ".s2-zivot{margin-top:0}.s2-zv{position:relative;height:16px;margin:8px 0 4px;border-radius:99px;background:var(--surface);border:1px solid var(--line);overflow:hidden}"
    ".s2-zv i{position:absolute;top:0;bottom:0;display:block}.s2-zb{left:0;background:color-mix(in srgb,var(--ok) 45%,var(--surface));transition:width .45s cubic-bezier(.2,.8,.2,1)}"
    ".s2-zg{background:repeating-linear-gradient(135deg,var(--ok) 0 3px,transparent 3px 6px);transition:left .45s cubic-bezier(.2,.8,.2,1),width .45s cubic-bezier(.2,.8,.2,1)}"
    ".s2-zg.up{background:repeating-linear-gradient(135deg,var(--bad) 0 3px,transparent 3px 6px)}.s2-zn{width:2px;margin-left:-1px;background:var(--ink)}"
    ".s2-zo{position:relative;height:18px;font-size:.75rem;color:var(--ink-2)}.s2-zo span{position:absolute;transform:translateX(-50%);white-space:nowrap}.s2-zo span:last-child{transform:translateX(-100%)}"
    "@media (prefers-reduced-motion:reduce){.s2-zb,.s2-zg{transition:none}}"
)

JS_SRDCE = r"""<script>
(function(){
const R=document.getElementById('sim-srdce');if(!R)return;
const D=JSON.parse(R.querySelector('.s2-data').textContent),q=s=>R.querySelector(s),T=k=>{const e=R.querySelector('.ck-tx [data-k="'+k+'"]');return e?e.cloneNode(true):document.createElement('span')};
const L=EVLOC,f1=x=>x.toLocaleString(L,{minimumFractionDigits:1,maximumFractionDigits:1});
/* 40–69 let SCORE2 (Eur Heart J 2021), s cukrovkou 2. typu SCORE2-Diabetes (2023), od 70 let SCORE2-OP (2021);
   vždy přepočet na high-risk region (Česko). Stejný výpočet je v Pythonu (score2). */
function riz(v){let lp,r,sk;const c=v.kou;
 if(v.vek>=70){const k=D.op,a=v.vek-73,s=v.sbp-150,t=v.tc-6,h=v.hdl-1.4,m=D.dm?1:0;
  lp=k.age*a+k.dm*m+k.smk*c+k.sbp*s+k.tc*t+k.hdl*h+k.a_dm*a*m+k.a_smk*a*c+k.a_sbp*a*s+k.a_tc*a*t+k.a_hdl*a*h;
  r=1-Math.pow(k.s0,Math.exp(lp-k.mean));sk=D.skop}
 else{const k=D.dm?D.dk:D.k,a=(v.vek-60)/5,s=(v.sbp-120)/20,t=v.tc-6,h=(v.hdl-1.3)/.5;
  lp=k.age*a+k.smk*c+k.sbp*s+k.tc*t+k.hdl*h+k.a_smk*a*c+k.a_sbp*a*s+k.a_tc*a*t+k.a_hdl*a*h;
  if(D.dm){const d=(Math.min(D.vdg,v.vek)-50)/5,g=(v.hba1c-31)/9.34,e=(Math.log(v.egfr)-4.5)/.15;
   lp+=k.dm+k.a_dm*a+k.vdg*d+k.hba1c*g+k.egfr*e+k.egfr2*e*e+k.a_hba1c*a*g+k.a_egfr*a*e}
  r=1-Math.pow(k.s0,Math.exp(lp));sk=D.sk}
 return 100*(1-Math.exp(-Math.exp(sk[0]+sk[1]*Math.log(-Math.log(1-r)))))}
/* LIFE-CVD2 (2024): tabulka života po 1 roce do 100 let, věk v rovnici = dosažený věk; vrací riziko do 80 let (%) a přežití
   bez příhody. hc/hn = HR léčby pro KV příhody / jiná úmrtí. Stejný výpočet je v Pythonu (life_cvd2). */
function life(v,hc,hn){if(!D.lk)return null;const s=(v.sbp-120)/20,t=v.tc-6,h=(v.hdl-1.3)/.5,c=v.kou,rows=[];let S=1,lr=0;
 const cal=(r,sk)=>1-Math.exp(-Math.exp(sk[0]+sk[1]*Math.log(-Math.log(1-r))));
 for(let vt=v.vek;vt<=100;vt++){const a=(vt-60)/5,lp=k=>k.age*a+k.smk*c+k.sbp*s+k.tc*t+k.hdl*h+k.a_smk*a*c+k.a_sbp*a*s+k.a_tc*a*t+k.a_hdl*a*h;
  const pc=1-Math.pow(1-cal(1-Math.pow(D.ls0.cvd[vt-35],Math.exp(lp(D.lk.cvd))),D.lsk[0]),hc),pn=1-Math.pow(1-cal(1-Math.pow(D.ls0.nc[vt-35],Math.exp(lp(D.lk.nc))),D.lsk[1]),hn);
  if(vt<80)lr+=S*pc;rows.push([vt,S]);S=Math.max(0,S*(1-pc-pn))}
 rows.push([101,S]);return{lr:100*lr,rows}}
const vekPri=(rows,l)=>{for(let i=1;i<rows.length;i++)if(rows[i][1]<l){const[t0,s0]=rows[i-1],s1=rows[i][1];return t0+(s0-l)/(s0-s1)}return null};
const zisk=(b,l)=>{const m1=vekPri(l.rows,.5);if(m1!==null)return m1-vekPri(b.rows,.5);const z=l.rows[l.rows.length-1],m0=vekPri(b.rows,z[1]);return m0===null?0:z[0]-m0};
const s={vek:D.vek,sbp:D.sbp,tc:D.tc,hdl:D.hdl,kou:D.kou};if(D.dm){s.hba1c=D.hba1c;s.egfr=D.egfr}
/* Srdce a tlak: změna horního tlaku z panelu Krevní tlak (sůl, DASH, pohyb, váha) posune tlak ve výpočtu – dTl = o kolik níž */
let dTl=0;const E=()=>dTl?Object.assign({},s,{sbp:Math.max(100,Math.min(200,s.sbp-dTl))}):s,V=R.closest('.sh-v');
if(V)V.addEventListener('ev-tlak',ev=>{dTl=+ev.detail.d||0;kresli()});   /* i beze změny: Tlak se tak dozví výsledek (zrcadlo) */
const S0=Object.assign({},s),r0=riz(S0),ok0=S0.vek>=40,L0=life(S0,1,1),m0=L0&&vekPri(L0.rows,.5);
/* kategorie (ESC 2021; s cukrovkou ESC 2023): pod 50 let 2,5/7,5 %, 50–69 let 5/10 %, od 70 let 7,5/15 %;
   cukrovka 40–69 let: nízké <5, střední 5–10, vysoké 10–20, velmi vysoké ≥20 % */
const KAT=v=>v>=70?{h:[7.5,15],k:['c-n','c-v','c-vv'],b:['ok','bad','crit']}:D.dm?{h:[5,10,20],k:['c-l','c-m','c-v','c-vv'],b:['ok','warn','bad','crit']}:{h:v<50?[2.5,7.5]:[5,10],k:['c-n','c-v','c-vv'],b:['ok','bad','crit']};   /* červená jen se slovem „vysoké“ (design.md) */
const MAXv=v=>v>=70||D.dm?40:20;let MAX=0;const X=v=>Math.max(0,Math.min(MAX,v))/MAX*100;
const MOD=v=>v>=70?'SCORE2-OP':D.dm?'SCORE2-Diabetes':'SCORE2';
const SL={vek:[q('#s2-vek'),v=>v+' '+T('let').textContent],sbp:[q('#s2-sbp'),v=>Math.round(v)+' mmHg'],tc:[q('#s2-tc'),v=>f1(v)+' mmol/l'],hdl:[q('#s2-hdl'),v=>f1(v)+' mmol/l']};
if(D.dm){SL.hba1c=[q('#s2-hba1c'),v=>Math.round(v)+' mmol/mol'];SL.egfr=[q('#s2-egfr'),v=>Math.round(v)+' ml/min']}
Object.entries(SL).forEach(([k,[el]])=>{el.parentNode.style.setProperty('--d',(S0[k]-el.min)/(el.max-el.min));el.addEventListener('input',()=>{s[k]=+el.value;kresli()})});
/*MRIZKA*/
function kresli(){
 const sx=E(),r=riz(sx),rz=Math.round(r*10)/10,ml=s.vek<40;
 /* pod 40 let se 10leté riziko nepočítá (SCORE2 platí od 40): blok zůstává (nic neskáče), čísla „—“, bez značky na stupnici */
 if(MAX!==MAXv(s.vek)){MAX=MAXv(s.vek);const n=MAX/4,os=q('.tl-os');os.replaceChildren();for(let i=0;i<=4;i++){const sp=document.createElement('span');sp.style.left=(i*25)+'%';sp.textContent=(i*n)+' %';os.appendChild(sp)}}
 q('.tl-dn').style.left=X(r0)+'%';q('.tl-dn').hidden=!ok0;
 q('.tl-m').style.left=X(r)+'%';q('.tl-m').style.visibility=ml?'hidden':'';
 const kt=KAT(s.vek),hr=kt.h,pas=R.querySelectorAll('.tl-pr i'),hrany=[0,...hr,MAX];
 pas.forEach((x,i)=>{const g=i<hrany.length-1?Math.max(0,Math.min(MAX,hrany[i+1])-Math.min(MAX,hrany[i])):0;x.style.flexGrow=g;x.style.display=g?'':'none';x.style.background='var(--'+(kt.b[i]||'bad')+')';x.style.opacity=i===3?.6:.35});
 let ki=hr.findIndex(h=>r<h);if(ki<0)ki=hr.length;const p=[kt.b[ki],kt.k[ki]];
 q('.s2-mn').textContent=MOD(s.vek);
 R.querySelectorAll('.s2-dm').forEach(x=>{const off=s.vek>=70;x.classList.toggle('ko-off',off);x.querySelectorAll('input').forEach(i=>i.disabled=off)});
 const op=q('.s2-op');if(op)op.hidden=s.vek<70;
 const ch=q('.s2-kat');ch.className='chip s2-kat '+(ml?'neutral':p[0]);ch.replaceChildren(...(ml?[T('od40')]:[document.createElement('i'),T(p[1])]));q('.tl-m').style.borderColor='var(--'+p[0]+')';
 /* roky jako 1 rok a 5 měsíců (ne 1,4 roku) */
 const tvS=(n,a,b,c)=>n+' '+(n===1?a:n>=2&&n<=4?b:c),rokyS=x=>{const m=Math.round(x*12),y=Math.floor(m/12),o=m%12;return m===0?'0 měsíců':[y?tvS(y,'rok','roky','let'):'',o?tvS(o,'měsíc','měsíce','měsíců'):''].filter(Boolean).join(' a ')};
 /* celoživotní riziko (LIFE-CVD2): do 80 let, polovina lidí bez příhody aspoň do věku m, zisk let po odvykání kouření */
 /* změny jen při stejném věku – s jiným věkem se mění i to, co už člověk prožil, a rozdíl by mátl */
 const Lb=life(sx,1,1),jv=T('jv').textContent;if(Lb){const sv=s.vek===S0.vek,m=vekPri(Lb.rows,.5);
  q('.s2-lrw').hidden=s.vek>=80;q('.s2-lr80').hidden=s.vek<80;sto(q('.s2-lrw .tz'),Math.round(Lb.lr),Math.round(L0.lr),String,' %',sv?'':jv);
  q('.s2-mv').textContent=m===null?100:Math.min(100,Math.round(m));
  const dm_=sv&&m!==null&&m0!==null?Math.round((m-m0)*10)/10:0,c2=q('.s2-md');c2.hidden=!dm_;
  if(dm_){c2.className='chip ck-d s2-md '+(dm_>0?'down':'up');c2.textContent=(dm_<0?'−':'+')+rokyS(Math.abs(dm_))}
  /* zisk let z léčby (HR ze studií): přestat kouřit 0,60 KV / 0,73 jiná úmrtí, tlak −10 mmHg 0,80, LDL −1 mmol/l 0,78 */
  const Z={kou:s.kou?[.6,.73]:null,sbp:sx.sbp>=120?[.8,1]:null,ldl:s.tc-s.hdl>=2.6?[.78,1]:null};let vid=0;
  R.querySelectorAll('.s2-zl li').forEach(li=>{const h=Z[li.dataset.z],g=h?Math.round(zisk(Lb,life(sx,h[0],h[1]))*10)/10:0;li.hidden=g<.1;if(g>=.1){vid++;li.querySelector('b').textContent='+'+rokyS(g)}});
  q('.s2-zk').hidden=!vid;
  /* stužka „Léta bez infarktu a mrtvice“: pruh do věku m (medián z LIFE-CVD2), přínos změn proti výchozím hodnotám šrafovaně,
     čárka = věk na posuvníku; jen kreslí čísla, která jsou ve větě nad ní */
  const zv=q('.s2-zv');if(zv){const A=30,B=100,P=x=>(Math.max(A,Math.min(B,x))-A)/(B-A)*100,mm=m===null?B:Math.min(B,m),mb=sv&&m0!==null&&m0!==undefined?Math.min(B,m0):mm;
   q('.s2-zb').style.width=P(Math.min(mm,mb))+'%';const g=q('.s2-zg');g.style.left=P(Math.min(mm,mb))+'%';g.style.width=(P(Math.max(mm,mb))-P(Math.min(mm,mb)))+'%';g.classList.toggle('up',mm<mb);
   q('.s2-zn').style.left=P(s.vek)+'%'}}
 /* hlavní výsledek = jeden řádek Teď → Se změnami (sto): za 10 let (SCORE2) s desetinou, pod 40 let celoživotní riziko do 80 let
    (LIFE-CVD2) v celých % – štítek změny se počítá ze zobrazených čísel. Teď = výchozí hodnoty z dat; jiný věk se nesrovnává
    (s věkem se mění i to, co už člověk prožil) – štítek „jiný věk“; výchozí věk pod 40 a nastaveno 10 let: Teď „—“. */
 {const lb=!!(ml&&Lb);let n,n0,f=f1,j='';
  n=ml?null:rz;n0=ok0?Math.round(r0*10)/10:null;if(!ml&&!ok0||ml&&ok0)j=jv;
  sto(q('.s2-top .tz'),n,n0,f,' %',j);q('.s2-veta').replaceChildren(T('g-z'+(ml?'40':'')))}
 /* zrcadlo v panelu Krevní tlak: hlavní výsledek a jeho změna */
 {const lbo=ml&&Lb,c=q(lbo?'.s2-lrw .tz-d':'.s2-top .tz-d');const x={l:T(lbo?'cz':'m10').textContent,v:(lbo?q('.s2-lrw .tz-z .tz-n'):q('.s2-top .kr-big')).textContent,d:'',dc:''};
  if(c.classList.contains('down')||c.classList.contains('up')){x.d=c.textContent;x.dc=c.classList.contains('down')?'down':'up'}
  R.dispatchEvent(new CustomEvent('ev-srdce',{detail:x}));if(V)V.dispatchEvent(new CustomEvent('ev-srdce',{detail:x}))}
 /* plovoucí souhrn na mobilu: pod 40 let místo „—“ celoživotní riziko */
 if(ml&&Lb){R.dataset.mini=Math.round(Lb.lr)+' %';R.dataset.miniL=T('cz').textContent}else{delete R.dataset.mini;delete R.dataset.miniL}
 Object.entries(SL).forEach(([k,[el,fm]])=>{el.style.setProperty('--p',((s[k]-el.min)/(el.max-el.min)*100)+'%');q('.s2-v[data-k="'+k+'"]').textContent=fm(s[k]);el.setAttribute('aria-valuetext',fm(s[k]))});
 /* se změnami z panelu Krevní tlak: „148 → 135 mmHg“ (počítá se s tlakem za šipkou) */
 if(sx.sbp!==s.sbp)q('.s2-v[data-k="sbp"]').textContent=Math.round(s.sbp)+' → '+SL.sbp[1](sx.sbp);
 q('.ck-reset').hidden=Object.keys(s).every(k=>s[k]===S0[k]);
 R.querySelectorAll('.ck-seg[data-k]').forEach(g=>g.querySelectorAll('button').forEach(bt=>bt.setAttribute('aria-pressed',String(+bt.dataset.v===s[g.dataset.k]))))}
R.querySelectorAll('.ck-seg[data-k]').forEach(g=>g.addEventListener('click',ev=>{const b=ev.target.closest('button');if(!b)return;s[g.dataset.k]=+b.dataset.v;kresli()}));
q('.ck-reset').addEventListener('click',()=>{Object.assign(s,S0);Object.entries(SL).forEach(([k,[el]])=>el.value=s[k]);kresli()});
kresli()})();
</script>""".replace("/*MRIZKA*/", JS_STO)


def simulator_srdce(vek, pohl, tlak, tc_z, hdl_z, koureni, vyluka, dm, odkazy, upozorneni="", se_tlakem=False):
    """Panel Srdce a cévy (SCORE2 / SCORE2-Diabetes / SCORE2-OP). tlak = poslední měření tlaku, tc_z/hdl_z = poslední laboratorní
    záznam celkového a HDL cholesterolu (nebo None), koureni = text z profilu, vyluka = „srdce“ (prodělaná nemoc srdce a cév),
    „cukrovka1“ (cukrovka 1. typu) nebo None; dm = při cukrovce 2. typu {"hba1c": lab. záznam, "egfr": číslo, "egfr_z": popis
    původu, "egfr_d": datum výsledku, "vdg": věk při zjištění} (hodnoty mohou být None), jinak None; odkazy = HTML odkazy v pořadí SCORE2_ZDROJE + LIFECVD2_ZDROJ.
    Bez cukrovky navíc celoživotní riziko LIFE-CVD2 (posuvník věku od 35, pod 40 let jen celoživotní)."""
    if not vek or pohl not in SCORE2_K:
        return ""
    hlavicka = ('<div class="panel" id="sim-srdce"><div class="ph"><div><h2>Srdce a cévy</h2></div><div class="ck-akce"></div></div>')
    duvod = ("Po infarktu, mrtvici nebo s jinou nemocí srdce a cév se riziko nepočítá – je vysoké samo o sobě a léčbu řídí lékař." if vyluka == "srdce" else
             "S cukrovkou 1. typu se riziko touto rovnicí nepočítá – SCORE2-Diabetes je jen pro cukrovku 2. typu. Riziko posoudí diabetolog." if vyluka == "cukrovka1" else
             "Rovnice počítají riziko do 89 let." if vek >= 90 else "")
    if duvod:
        return hlavicka + puvod(chybi="") + f'<p style="margin:0">{duvod} ({odkazy[4] if vyluka == "cukrovka1" else odkazy[1]})</p></div>'

    def lab(z):
        if not z:
            return None
        v = float(z["hodnota"])
        return round(v / 38.67 if "mg" in str(z.get("jednotka", "")).lower() else v, 1)
    try:
        sbp = int(str(tlak["hodnota"]).split("/")[0])
    except (TypeError, KeyError, ValueError):
        sbp = None
    tc, hdl = lab(tc_z), lab(hdl_z)
    kouri = {"nekouri": 0, "byvaly": 0, "kouri": 1}.get(koureni_stav(koureni))
    hba1c = egfr = vdg = None
    if dm:
        z = dm.get("hba1c")
        if z:   # HbA1c v % (NGSP/DCCT) → mmol/mol (IFCC)
            hba1c = float(z["hodnota"])
            hba1c = round((hba1c - 2.15) * 10.929 if "%" in str(z.get("jednotka", "")) else hba1c)
        egfr = round(dm["egfr"]) if dm.get("egfr") else None
        vdg = dm.get("vdg") if dm.get("vdg") and 0 < dm["vdg"] <= vek else None
    chybi = [n for n, v in (("horní tlak", sbp), ("celkový cholesterol", tc), ("HDL cholesterol", hdl), ("kouření", kouri)) if v is None]
    if dm:
        chybi += [n for n, v in (("HbA1c", hba1c), ("eGFR", egfr), ("rok zjištění cukrovky", vdg)) if v is None]
    vmin = 40 if dm else 35   # SCORE2-Diabetes od 40; bez cukrovky od 35 (pod 40 jen celoživotní riziko LIFE-CVD2)
    v0 = {"vek": min(89, max(vmin, vek)),"sbp": min(200, max(100, sbp or 130)), "tc": min(9, max(3, tc or 5.5)), "hdl": min(2.6, max(.6, hdl or (1.3 if pohl == "muz" else 1.6))), "kou": kouri or 0}
    if dm:
        v0.update(hba1c=min(110, max(30, hba1c or 53)), egfr=min(120, max(15, egfr or 90)))
    data = json.dumps({"k": SCORE2_K[pohl], "sk": SCORE2_REGION[pohl], "dk": SCORE2_DM_K[pohl], "op": SCORE2_OP_K[pohl],
                       "skop": SCORE2_OP_REGION[pohl], "dm": bool(dm), "vdg": vdg or vek, **v0,
                       **({} if dm else {"lk": LIFECVD2_K[pohl], "ls0": LIFECVD2_S0[pohl], "lsk": LIFECVD2_REGION[pohl]})})
    stare = []

    def st(datum_z):   # stáří měření / výsledku za hodnotou; starší než rok si poznamená
        h, s_ = stari_span(datum_z)
        stare.append(s_)
        return "</span>" + h + "<span>" if h else ""
    # každý údaj ve vlastním <span>, aby se překlad (po uzlech) trefil při jakékoli kombinaci údajů
    z_dat = ", ".join(f"<span>{x}</span>" for x in (f"věk {vek}" + (f"</span> <span>(výpočet platí od {vmin} let, začíná proto na {vmin})" if vek < vmin else ""),
                                                    "cukrovka 2. typu" + (f"</span> <span>(zjištěna ve {vdg} letech)" if vdg else "") if dm else "",
                                                    f"tlak {e(tlak['hodnota'])} mmHg" + st(tlak.get("datum")) if sbp else "",
                                                    f"celkový cholesterol {cislo(tc)} mmol/l" + st(tc_z.get("datum")) if tc else "",
                                                    f"HDL {cislo(hdl)} mmol/l" + st(hdl_z.get("datum")) if hdl else "",
                                                    f"HbA1c {hba1c} mmol/mol" + st(dm["hba1c"].get("datum")) if hba1c else "",
                                                    f"eGFR {egfr} ml/min" + ("</span> <span>(spočítáno z kreatininu)" if dm.get("egfr_z") == "kreatinin" else "")
                                                    + st(dm.get("egfr_d")) if egfr else "",
                                                    ("kouříte" if kouri else "nekouříte") if kouri is not None else "") if x) + "."
    z_dat = z_dat.replace("<span></span>", "")
    if any(stare):
        z_dat += STARI_VETA
    vych = {"horní tlak": "130 mmHg", "celkový cholesterol": "5,5 mmol/l", "HDL cholesterol": "1,3 mmol/l" if pohl == "muz" else "1,6 mmol/l", "kouření": "jako nekuřák",
            "HbA1c": "53 mmol/mol", "eGFR": "90 ml/min", "rok zjištění cukrovky": "jako dnes"}
    chybi_t = ", ".join(f"<span>{n} (nastaveno {vych[n]})</span>" for n in chybi) + ". <span>Řekněte Claudovi, ať údaje doplní.</span>" if chybi else ""
    if tc is None or hdl is None:   # bez vlastního cholesterolu je číslo jen ilustrace (hodnotitelé: doplněné HDL může riziko podhodnotit)
        chybi_t = "<span><b>Výsledek je jen orientační</b> – bez vašeho cholesterolu.</span> " + chybi_t

    def slider(k, nazev, mn, mx, krok, pozn):
        return (f'<div class="ck-r"><div class="ck-l"><label for="s2-{k}">{nazev}</label><span class="ck-h"><b class="s2-v" data-k="{k}"></b></span></div>'
                f'<div class="ck-sw"><input class="ck-s" type="range" id="s2-{k}" min="{mn}" max="{mx}" step="{krok}" value="{v0[k]}"><span class="ck-dnes">{pozn}</span></div></div>')
    osa, pasy = "", "<i></i>" * 4   # stupnici (0–20 %, od 70 let a s cukrovkou 0–40 %) a pásma kategorií kreslí JS_SRDCE
    dlg = ('<dialog class="dlg" id="s2-dlg" aria-labelledby="s2-dlg-h" onclick="if(event.target===this)this.close()"><div class="dlg-in">'
           '<div class="dlg-hl"><div><h2 id="s2-dlg-h">Jak simulátor funguje</h2><p class="small muted">Srdce a cévy – riziko infarktu nebo mrtvice v příštích 10 letech</p></div>'
           '' + DLG_X + '</div>'
           '<div class="ck-nav">'
           f'<h3>Co počítá</h3><p>Používá rovnici SCORE2 ({odkazy[0]}), kterou doporučuje Evropská kardiologická společnost ({odkazy[1]}) a kterou '
           'používají i lékaři. Vznikla z dat téměř 700 tisíc lidí ze 45 studií a ověřila se na dalším více než milionu lidí. Z věku, pohlaví, '
           'kouření, horního tlaku a cholesterolu spočítá, jaká je šance, že během 10 let dostanete infarkt nebo mrtvici – včetně těch, '
           'které člověk přežije.</p>'
           f'<h3>Od 70 let a s cukrovkou</h3><p>Od 70 let počítá rovnice SCORE2-OP ({odkazy[2]}) – vznikla z dat 28 tisíc starších lidí '
           'a ověřila se na dalších 338 tisících. Bere v úvahu i to, že ve vyšším věku lidé častěji umírají z jiných příčin. '
           f'S cukrovkou 2. typu počítá rovnice SCORE2-Diabetes ({odkazy[3]}) z dat 229 tisíc lidí s cukrovkou: přidává dlouhodobý cukr '
           '(HbA1c), funkci ledvin (eGFR) a věk, kdy se cukrovka zjistila – čím dřív, tím vyšší riziko. Doporučují ji evropská '
           f'doporučení pro cukrovku ({odkazy[4]}). Od 70 let počítá i s cukrovkou SCORE2-OP, která HbA1c ani eGFR nepoužívá.</p>'
           '<h3>Proč skupina zemí</h3><p>Stejné hodnoty znamenají v různých zemích různé riziko. Rovnice je proto přepočtená na skupinu '
           'zemí s vysokým rizikem nemocí srdce a cév (patří do ní například Česko). Pro jinou skupinu zemí je výsledek jen orientační.</p>'
           f'<h3>Co je vysoké riziko</h3><p>Podle evropských doporučení ({odkazy[1]}) se hranice liší podle věku. Pod 50 let je riziko '
           'pod 2,5 % nízké až střední, od 2,5 % vysoké a od 7,5 % velmi vysoké. Od 50 do 69 let jsou hranice 5 % a 10 %, od 70 let 7,5 % a 15 %. '
           f'S cukrovkou ({odkazy[4]}) je riziko pod 5 % nízké, 5–10 % střední, 10–20 % vysoké a od 20 % velmi vysoké. Při vysokém riziku lékař zvažuje '
           'léky na tlak nebo cholesterol, při velmi vysokém je obvykle doporučí.</p>'
           '<h3>Proč pod 40 let jen celoživotní riziko</h3><p>Riziko za 10 let se počítá až od 40 let – mladší lidé ho mají nízké. '
           'Proto pod 40 let vidíte celoživotní riziko: kolik ze 100 lidí s vašimi hodnotami dostane do 80 let infarkt nebo mrtvici.</p>'
           f'<h3>Celoživotní riziko</h3><p>Počítá ho rovnice LIFE-CVD2 ({odkazy[5]}) z dat téměř 700 tisíc lidí ze 44 studií, ověřená na '
           'dalších 1,6 milionu lidí. Rok po roku až do 100 let odhaduje šanci na infarkt nebo mrtvici a počítá i s tím, že člověk může '
           'dřív zemřít z jiné příčiny. Ukazuje riziko do 80 let a věk, do kterého se polovina lidí s vašimi hodnotami dožije bez '
           'infarktu a mrtvice. Ukáže také, kolik let bez infarktu a mrtvice by v průměru přidalo přestat kouřit, snížit horní tlak '
           'o 10 mmHg nebo LDL cholesterol o 1 mmol/l – podle toho, o kolik tyto změny snížily riziko ve studiích s léky a s odvykáním, '
           'a za předpokladu, že vydrží po zbytek života. '
           'Hodí se hlavně pro mladší: riziko za 10 let je u nich nízké, i když jim vysoký tlak nebo cholesterol škodí už teď. '
           'S cukrovkou se nepočítá – rovnice pro ni neplatí.</p>'
           '<h3>Co znamenají procenta</h3><p>Tady jde o absolutní riziko: kolik lidí ze 100 s vašimi hodnotami prodělá infarkt nebo mrtvici. '
           'Ostatní simulace ukazují relativní riziko – o kolik procent se riziko změní. Víc ve <a href="slovnik.html#abs_riziko">slovníčku</a>.</p>'
           '<h3>Pro koho to neplatí</h3><p>Riziko za 10 let platí od 40 do 89 let, celoživotní riziko od 35 do 90 let – vždy pro lidi bez prodělaného infarktu nebo mrtvice, bez '
           'jiné nemoci srdce a cév a bez cukrovky 1. typu. Neplatí ani při velmi vysokém cholesterolu z dědičných důvodů (familiární hypercholesterolémie) nebo '
           'při vážné nemoci ledvin.</p>'
           '<h3>Je to odhad</h3><p>Čísla platí pro skupinu lidí s vašimi hodnotami, ne přesně pro vás. Rovnice nezná rodinu, váhu, pohyb ani '
           'stravu. Simulátor ukazuje, jak by se riziko změnilo s jinými hodnotami – změna tlaku nebo cholesterolu se ale projeví až po '
           'letech. Léky neměňte bez lékaře.</p>'
           '<h3>Posuvník věku</h3><p>Ukazuje, jaké riziko byste měli v jiném věku, kdyby hodnoty zůstaly stejné. Věk je nejsilnější část '
           'rovnice – proto se vyplatí udržet tlak a cholesterol nízko včas. Začíná na 35 letech (s cukrovkou na 40); pod 40 let ukazuje '
           'jen celoživotní riziko.</p>'
           + ('<h3>Spolu s krevním tlakem</h3><p>Změny v části Krevní tlak pod tímto panelem (sůl, strava DASH, pohyb, váha) posunou horní tlak, '
              'se kterým rovnice počítá – u posuvníku tlaku se pak za šipkou ukáže tlak, se kterým se počítá. Rovnice SCORE2 ale nevznikla pro tlak snížený '
              'změnami životního stylu: ukazuje riziko lidí, kteří takový tlak mají. Je to proto jen odhad.</p>' if se_tlakem else "")
           + '<h3>Teď a se změnami</h3><p>Teď je riziko s vašimi hodnotami, Se změnami riziko s hodnotami na posuvnících a štítek říká, '
           'o kolik je menší nebo větší. Procento znamená, kolik lidí ze 100 s takovými hodnotami dostane infarkt nebo mrtvici. '
           'Když změníte věk, ukáže se „jiný věk“ – s věkem se mění i to, co už člověk prožil, a srovnání by mátlo. '
           'Je to odhad modelu, ne předpověď pro konkrétního člověka.</p></div></div></dialog>')
    tx = ('<div class="ck-tx" aria-hidden="true"><span data-k="c-n">nízké až střední</span><span data-k="c-v">vysoké</span>'
          '<span data-k="c-vv">velmi vysoké</span><span data-k="c-l">nízké</span><span data-k="c-m">střední</span>'
          '<span data-k="pb">ze 100</span><span data-k="let">let</span><span data-k="r">roku</span><span data-k="cz">Celoživotní riziko</span><span data-k="jv">jiný věk</span>'
          '<span data-k="m10">Riziko infarktu a mrtvice za 10 let</span>'
          '<span data-k="g-z">Tolik lidí ze 100 s vašimi hodnotami dostane během 10 let infarkt nebo mrtvici. Je to odhad modelu pro skupinu lidí s vašimi hodnotami, ne přesně pro vás.</span>'
          '<span data-k="g-z40">Riziko za 10 let se počítá od 40 let. Pro vás teď platí celoživotní riziko nahoře – nebo posuňte věk.</span><span data-k="od40">od 40 let</span>'
          '<span data-k="g-zl">Tolik lidí ze 100 s vašimi hodnotami dostane do 80 let infarkt nebo mrtvici. Je to odhad modelu pro skupinu lidí s vašimi hodnotami, ne přesně pro vás.</span></div>')
    # pořadí (rozhodnutí autora 2026-12-23): celoživotní riziko první – platí v každém věku; pod ním riziko za 10 let (SCORE2 od 40)
    cz_hl = ('' if dm else
             '<div class="s2-lt"><div class="ck-hl"><span class="ck-pop">Celoživotní riziko</span></div>'
             '<div class="s2-lrw">' + sto_box() + '<p class="small sto-v">Tolik lidí ze 100 s vašimi hodnotami dostane do 80 let infarkt nebo mrtvici.</p></div>'
             '<p class="small muted s2-lr80" hidden style="margin:4px 0 0">Od 80 let se nepočítá: rovnice LIFE-CVD2 udává riziko do 80 let. '
             'Platí riziko za 10 let a „Léta bez infarktu a mrtvice“ níže.</p></div>')
    cz = ('<p class="small muted s2-cz">Celoživotní riziko se s cukrovkou nepočítá – rovnice LIFE-CVD2 pro ni neplatí.</p>' if dm else
          '<div class="s2-cz">'
          # stužka „Léta bez infarktu a mrtvice“ (varianta B návrhu): kreslí jen medián z LIFE-CVD2, který je ve větě pod ní
          '<div class="s2-zivot"><span class="ck-lt">Léta bez infarktu a mrtvice</span>'
          '<div class="s2-zv" aria-hidden="true"><i class="s2-zb"></i><i class="s2-zg"></i><i class="s2-zn"></i></div>'
          '<div class="s2-zo" aria-hidden="true">' + "".join(f'<span style="left:{(a - 30) / 70 * 100:.2f}%">{a}</span>' for a in (40, 60, 80))
          + '<span style="left:100%">100 let</span></div>'
          '<p class="small" style="margin:6px 0 0">Polovina lidí jako vy se dožije bez infarktu a mrtvice aspoň <b class="s2-mv"></b> let. '
          '<span class="chip ck-d s2-md" hidden></span></p>'
          '<p class="small muted" style="margin:2px 0 0">Svislá čárka = nastavený věk, šrafovaně = změna proti vašim hodnotám.</p></div>'
          '<div class="s2-zk" hidden><p class="small" style="margin:10px 0 4px">Kolik let bez infarktu a mrtvice by v průměru přidalo:</p>'
          '<ul class="s2-zl small"><li data-z="kou" hidden>Přestat kouřit: <b></b></li>'
          '<li data-z="sbp" hidden>Horní tlak o 10 mmHg níž: <b></b></li>'
          '<li data-z="ldl" hidden>LDL cholesterol o 1 mmol/l níž: <b></b></li></ul></div>'
          '<p class="small muted" style="margin:8px 0 0">Rovnice: <b>LIFE-CVD2</b></p></div>')
    dm_r = ('' if not dm else
            '<div class="s2-dm">' + slider("hba1c", "HbA1c (dlouhodobý cukr)", 30, 110, 1, "vaše hodnota" if hba1c else "výchozí") + '</div>'
            '<div class="s2-dm">' + slider("egfr", "eGFR (funkce ledvin)", 15, 120, 1, "vaše hodnota" if egfr else "výchozí") + '</div>'
            '<p class="small muted s2-op" style="margin:-4px 0 0" hidden>Od 70 let rovnice HbA1c ani eGFR nepoužívá.</p>')
    return (hlavicka.replace('<div class="ck-akce"></div>',
                             '<div class="ck-akce"><button type="button" class="btn ghost sm ck-reset" hidden>Vrátit na výchozí</button>'
                             f'<button type="button" class="btn ghost sm" aria-haspopup="dialog" onclick="document.getElementById(\'s2-dlg\').showModal()">{ikona("help")}<span>Jak to funguje</span></button></div>')
            + puvod(z_dat, chybi_t)
            + (f'<div class="lek-pozor ck-pozor"><div class="eyebrow">Pozor</div><p class="small">{upozorneni}</p></div>' if upozorneni else "")
            + '<div class="ck-grid"><div class="ck-lev"><div class="ck-vysl" aria-live="polite">'
            # hlavní výsledek = řádek Teď → Se změnami (velké číslo = Se změnami), pod ním stupnice a věta
            + cz_hl + ('<div class="s2-cz s2-10b">' if not dm else '<div>') +
            '<div class="s2-top"><div class="s2-top-l"><div class="ck-hl"><span class="ck-pop"><span class="s2-h10">Riziko za 10 let</span><span class="s2-hl" hidden>Celoživotní riziko</span></span><div class="ck-st"><span class="chip s2-kat"></span></div></div>'
            + sto_box(True) +
            '</div>'
            '</div>'
            f'<div class="s2-10"><div class="tl-sk" aria-hidden="true"><div class="tl-pr">{pasy}</div><span class="tl-dn"></span><span class="tl-m"></span><div class="tl-os">{osa}</div></div></div>'
            '<div class="s2-viz"><p class="small sto-v s2-veta"></p></div>'
            '<p class="small muted s2-10r" style="margin:8px 0 0">Rovnice: <b class="s2-mn"></b></p></div>'
            + cz + '</div></div><div class="ck-ovl">'
            + slider("vek", "Věk", vmin, 89, 1, "váš věk" if vek >= vmin else f"{vmin} let")
            + slider("sbp", "Horní tlak", 100, 200, 1, "váš tlak" if sbp else "výchozí")
            + slider("tc", "Celkový cholesterol", 3, 9, 0.1, "vaše hodnota" if tc else "výchozí")
            + slider("hdl", "HDL cholesterol („hodný“)", 0.6, 2.6, 0.1, "vaše hodnota" if hdl else "výchozí") + dm_r
            + '<div class="ck-r ck-inl"><div class="ck-inl-t"><div class="ck-l"><span class="ck-lt">Kouření</span></div>'
            '<p class="small muted" style="margin:2px 0 0">cigarety, i občas</p></div>'
            '<div class="ck-seg" data-k="kou" role="group"><button type="button" data-v="0" aria-pressed="true">Ne</button>'
            '<button type="button" data-v="1" aria-pressed="false">Ano</button></div></div>'
            '</div></div>' + dlg + tx + mini_souhrn("sim-srdce", "Riziko za 10 let")
            + f'<script type="application/json" class="s2-data">{data}</script>{JS_SRDCE}</div>')


# „Simulace“ – Kondice: rychlost běhu ≈ aerobní kondice. Kodama 2009 (PMID 19454641): 1 MET vyšší maximální aerobní kapacity
# odpovídá o 1 km/h vyšší rychlosti běhu; na 1 MET RR úmrtí 0,87, KV příhod 0,85; pod 7,9 MET výrazně vyšší riziko.
# Trénink (Milanović 2015, PMID 26243014): vytrvalostní VO2max +4,9 ml/kg/min, HIIT +5,5 (1 MET = 3,5 ml/kg/min).
# Běh vůbec proti žádnému (Pedisic 2020, PMID 31685526): úmrtí HR 0,73, KV úmrtí 0,70; bez trendu podle frekvence (i Lee 2014, 25082581).
KONDICE_RR = [("umrti", "úmrtí na jakoukoli nemoc", 0.87, 0.73), ("kv", "nemoci srdce a cév", 0.85, 0.70)]
KONDICE_TRENINK = [0, round(4.9 / 3.5, 2)]   # HIIT (5,5) jen v textu – rozdíl proti vytrvalostnímu je malý
KONDICE_HRANICE = 7.9   # Kodama 2009 (PMID 19454641): pod 7,9 MET výrazně vyšší riziko (nízká kondice)
KONDICE_ZDROJE = ("19454641", "26243014", "31685526", "25082581")

JS_KONDICE = r"""<script>
(function(){
const R=document.getElementById('sim-kondice');if(!R)return;
const D=JSON.parse(R.querySelector('.ko-data').textContent),q=s=>R.querySelector(s),T=k=>{const e=R.querySelector('.ck-tx [data-k="'+k+'"]');return e?e.cloneNode(true):document.createElement('span')};
const L=EVLOC,f1=x=>x.toLocaleString(L,{minimumFractionDigits:1,maximumFractionDigits:1});
let J=0;try{J=+localStorage.getItem('evKoJ')||0}catch(e){}
const s={v:D.v,tr:0,j:J,f:D.f},S0=Object.assign({},s),el=q('#ko-v');
el.parentNode.style.setProperty('--d',(D.v-el.min)/(el.max-el.min));
const tempo=v=>{const m=60/v,mm=Math.floor(m),ss=Math.round((m-mm)*60);return ss===60?(mm+1)+':00':mm+':'+String(ss).padStart(2,'0')};
function kresli(){
 /* běh vůbec (Pedisic 2020) × kondice v MET (Kodama 2009, jen když člověk běhá); frekvence nad 1–2× týdně přínos nemění */
 const run=s.f>0,run0=D.f>0,d=run?(s.v-D.v)+D.tr[s.tr]:0,met=s.v+D.tr[s.tr],pomer=(rr,rb)=>(run?rb:1)/(run0?rb:1)*Math.pow(rr,d);
 R.querySelectorAll('.ko-zav').forEach(r=>{r.classList.toggle('ko-off',!run);r.querySelectorAll('input,button').forEach(x=>x.disabled=!run)});
 el.style.setProperty('--p',((s.v-el.min)/(el.max-el.min)*100)+'%');
 const kmh=f1(s.v)+' km/h',mk=tempo(s.v)+' min/km';q('.ko-kv').textContent=s.j?mk:kmh;q('.ko-lb').replaceChildren(T(s.j?'lb-tempo':'lb-rychl'));const zv=q('.ko-zdv');if(zv){zv.replaceChildren(T(s.j?'zd-tempo':'zd-rychl'));const zb=zv.querySelector('b');if(zb)zb.textContent=s.j?tempo(D.v)+' min/km':f1(D.v)+' km/h'}el.setAttribute('aria-valuetext',kmh+', '+mk);try{localStorage.setItem('evKoJ',s.j)}catch(e){}const jb=q('.ko-j'),jt=T(s.j?'j-kmh':'j-tempo').textContent;jb.setAttribute('aria-label',(s.j?mk:kmh)+'. '+jt);jb.title=jt;
 /* velké číslo = kondice v MET (to se mění); změna rizika úmrtí proti dnešku jen jako štítek vedle čísla */
 const pct=Math.round((1-pomer(.87,.73))*100);
 q('.kr-big').textContent=run?f1(met):'–';const KX=m=>Math.max(0,Math.min(100,(m-6)/12*100));q('.ko-sk').style.visibility=run?'':'hidden';q('.ko-sk .tl-m').style.left=KX(met)+'%';q('.ko-sk .tl-dn').style.left=KX(D.v)+'%';q('.ko-kat').hidden=!run;q('.tl-num .ck-z').style.visibility=run?'':'hidden';
 const de=q('.ck-d');de.hidden=!pct;if(pct){de.className='chip ck-d '+(pct>0?'down':'up');de.replaceChildren((pct>0?'−':'+')+Math.abs(pct)+' % ',T('d-riz'))}
 const ch=q('.ko-kat');const ok=met>=D.h;ch.className='chip ko-kat '+(ok?'ok':'bad');ch.replaceChildren(document.createElement('i'),T(ok?'k-ok':'k-nizka'));
 R.querySelectorAll('.ko-rr li').forEach(li=>{const p=Math.round((1-pomer(+li.dataset.rr,+li.dataset.rb))*100),b=li.querySelector('b');
  li.classList.toggle('on',p>0);li.classList.toggle('up',p<0);b.textContent=p>0?'−'+p+' %':p<0?'+'+(-p)+' %':'–'});
 q('.ck-reset').hidden=s.v===S0.v&&s.tr===S0.tr&&s.f===S0.f;
 R.querySelectorAll('.ck-seg').forEach(g=>g.querySelectorAll('button').forEach(bt=>bt.setAttribute('aria-pressed',String(+bt.dataset.v===s[g.dataset.k]))))}
el.addEventListener('input',()=>{s.v=+el.value;kresli()});
R.querySelectorAll('.ck-seg').forEach(g=>g.addEventListener('click',ev=>{const b=ev.target.closest('button');if(!b)return;s[g.dataset.k]=+b.dataset.v;kresli()}));
q('.ck-reset').addEventListener('click',()=>{const j=s.j;Object.assign(s,S0);s.j=j;el.value=s.v;kresli()});
q('.ko-j').addEventListener('click',()=>{s.j=s.j?0:1;kresli()});
kresli()})();
</script>"""


def bezec(D, P):
    """Běhá uživatel podle dat? Měření `beh_rychlost`, profil `beh_aspon_1x_tydne` = ano, nebo běh v popisu pohybu.
    Jen pak má simulace Kondice smysl (bez běhu by ukazovala pomlčku) – stejná pravidla jako na stránce Simulace."""
    if any(m.get("typ") == "beh_rychlost" for m in D.get("mereni") or []):
        return True
    bf = (P.get("beh_aspon_1x_tydne") or {}).get("hodnota")
    if bf is not None:
        return bf is True or str(bf).strip().lower() in ("ano", "yes", "true", "1")
    return bool(re.search(r"\bběh|\bběhá|\bbeh|\bbehá|\brunning\b|\bjogg|\blauf|\bläuft", str((P.get("pohyb") or {}).get("hodnota") or "").lower()))


def simulator_kondice(beh, odkazy, beh_f=None):
    """Panel Kondice. beh = poslední měření typu „beh_rychlost“ (km/h, běžné tempo) nebo None → start 9 km/h „výchozí“;
    odkazy = HTML odkazy v pořadí KONDICE_ZDROJE (Kodama, Milanović)."""
    v = beh["hodnota"] if beh and isinstance(beh.get("hodnota"), (int, float)) else None
    v0 = round(min(16, max(6, v or 9)), 1)
    bf = (beh_f or {}).get("hodnota")   # profil `beh_aspon_1x_tydne` (true/false, „ano“/„ne“)
    bf = None if bf is None else (bf is True or str(bf).strip().lower() in ("ano", "yes", "true", "1"))
    f0 = int(bf) if bf is not None else (1 if v else 0)   # bez odpovědi: kdo má běh v datech, „Ano“, jinak „Ne“
    st_f = stari_span((beh_f or {}).get("zjisteno")) if bf is not None else ("", False)
    st_v = stari_span(beh.get("datum")) if v else ("", False)
    data = json.dumps({"v": v0, "tr": KONDICE_TRENINK, "f": f0, "h": KONDICE_HRANICE})
    rr = "".join(f'<li data-rr="{r}" data-rb="{rb}">{CIP_IKONY}<span>{t}</span><b>–</b></li>' for _, t, r, rb in KONDICE_RR)
    pozn = (f'Vaše obvyklá rychlost běhu: {cislo(round(v, 1))} km/h.' if v else
            f'Běh v datech nemáte, proto je nastaveno „neběhám“ – běhá jen menšina lidí (ve velké americké studii asi čtvrtina, {odkazy[3]}). '
            'Rychlost ukáže aplikace v mobilu nebo hodinkách.') + (' Nastavte rychlost, kterou obvykle uběhnete delší běh '
            '(aspoň 20–30 minut), ne sprint. Z ní se počítá kondice v MET. Klepnutím na číslo přepnete mezi rychlostí (km/h) a tempem (minuty na kilometr).')
    dlg = ('<dialog class="dlg" id="ko-dlg" aria-labelledby="ko-dlg-h" onclick="if(event.target===this)this.close()"><div class="dlg-in">'
           '<div class="dlg-hl"><div><h2 id="ko-dlg-h">Jak simulátor funguje</h2><p class="small muted">Kondice – jak výdrž při běhu souvisí s délkou života</p></div>'
           '' + DLG_X + '</div>'
           f'<div class="ck-nav"><h3>Odkud je výchozí hodnota</h3><p>{pozn}</p>'
           f'<h3>Co počítá</h3><p>Kondice (výdrž srdce a plic) se měří v jednotkách MET. Souhrn 33 studií se 100 tisíci lidí ({odkazy[0]}): '
           'každý MET navíc – zhruba o 1 km/h rychlejší běh – znamená asi o 13 % nižší riziko úmrtí a o 15 % nižší riziko nemocí srdce a cév. '
           'Pod 7,9 MET je riziko výrazně vyšší. Simulátor porovnává s vaší dnešní rychlostí.</p>'
           f'<h3>Jak často</h3><p>Souhrn 14 studií se 232 tisíci lidmi ({odkazy[2]}): kdo běhá, má asi o 27 % nižší riziko úmrtí a o 30 % '
           f'nižší riziko úmrtí na nemoci srdce a cév než ten, kdo neběhá. Stačilo i 1–2× týdně – častější, delší ani rychlejší běh '
           f'přínos dál výrazně nezvyšoval ({odkazy[3]}). Proto simulátor rozlišuje jen „běhám“ a „neběhám“. Bez běhu simulátor kondici z rychlosti neodhadne.</p>'
           f'<h3>Trénink</h3><p>Kontrolované studie ({odkazy[1]}): pravidelný vytrvalostní trénink (běh, kolo, plavání) zlepšil kondici asi o 1,4 MET, '
           'intervalový (HIIT – střídání rychlých úseků a odpočinku) asi o 1,6 MET, obvykle za 2–3 měsíce tréninku 3× týdně.</p>'
           '<h3>Je to odhad</h3><p>Studie měřily maximální výkon na zátěžovém testu; rychlost běžného běhu je jen vodítko – maximum bývá vyšší. '
           'Kdo neběhá, může kondici změřit zátěžovým testem u lékaře. Telefon měří rychlost podle GPS včetně zastávek. Jde o souvislost ve skupinách lidí, ne o přesnou předpověď pro vás.</p>'
           + RR_DLG + '<h3>Co znamená „úmrtí“</h3><p>Jde o úmrtí na nemoci – hlavně srdce a cév, rakovinu, cukrovku nebo plíce. Přesně vzato studie počítají všechna úmrtí, tedy i úrazy, jako je přejetí autem. Těch je ale jen malá část a na číslech skoro nic nemění.</p></div></div></dialog>')
    tx = ('<div class="ck-tx" aria-hidden="true"><span data-k="v-nizsi">proti výchozímu</span><span data-k="lb-rychl">Obvyklá rychlost běhu</span><span data-k="lb-tempo">Obvyklé tempo běhu</span><span data-k="zd-rychl">obvyklá rychlost běhu <b></b></span><span data-k="zd-tempo">obvyklé tempo běhu <b></b></span><span data-k="j-tempo">Přepnout na tempo (min/km)</span><span data-k="j-kmh">Přepnout na rychlost (km/h)</span>'
          '<span data-k="v-vyssi">proti výchozímu</span><span data-k="v-stejne">stejné jako dnes</span>'
          '<span data-k="d-riz">riziko úmrtí</span><span data-k="k-ok">dobrá kondice</span><span data-k="k-nizka">nízká kondice</span>'
          '</div>')
    # vytrvalostní a intervalový trénink se liší jen o ~0,2 MET (1,4 vs. 1,6) – jedna volba, rozdíl jen v textu
    seg = ('<div class="ck-seg" data-k="tr" role="group"><button type="button" data-v="0" aria-pressed="true">Ne</button>'
           '<button type="button" data-v="1" aria-pressed="false">Ano</button></div>')
    seg_f = ('<div class="ck-seg" data-k="f" role="group">' + "".join(
        f'<button type="button" data-v="{i}" aria-pressed="{"true" if i == f0 else "false"}">{t}</button>'
        for i, t in enumerate(("Ne", "Ano"))) + '</div>')
    return (f'<div class="panel" id="sim-kondice"><div class="ph"><div><h2>Kondice</h2></div>'
            '<div class="ck-akce"><button type="button" class="btn ghost sm ck-reset" hidden>Vrátit na výchozí</button>'
            f'<button type="button" class="btn ghost sm" aria-haspopup="dialog" onclick="document.getElementById(\'ko-dlg\').showModal()">{ikona("help")}<span>Jak to funguje</span></button></div></div>'
            + puvod(", ".join(([f'<span>běháte aspoň 1× týdně: {"ano" if bf else "ne"}</span>' + st_f[0]] if bf is not None else [])
                              + ([f'<span class="ko-zdv">obvyklá rychlost běhu {cislo(round(v, 1))} km/h</span>' + st_v[0]] if v else []))
                    + ("." if bf is not None or v else "") + (STARI_VETA if st_f[1] or st_v[1] else ""),
                    "" if bf is not None else "jak často běháte – nastaveno „Ano“, protože máte běh v datech." if v
                    else "běh – nastaveno „Ne“ podle světového průměru (většina lidí neběhá).")
            + '<div class="ck-grid"><div class="ck-lev"><div class="ck-vysl ko-vysl" aria-live="polite"><div class="ck-hl"><span class="ck-pop">Kondice</span><div class="ck-st"><span class="chip ko-kat"></span></div></div>'
            '<div class="tl-num"><span class="kr-big"></span><span class="ck-z">MET</span><span class="chip ck-d" hidden></span></div>'
            '<p class="ck-veta">Výdrž srdce a plic. Pod 7,9 MET souvisí s výrazně vyšším rizikem – kondice se dá zlepšit pohybem.</p>'
            '<div class="tl-sk ko-sk" aria-hidden="true"><div class="tl-pr"><i style="flex-grow:19;background:var(--bad);opacity:.35"></i>'
            '<i style="flex-grow:101;background:var(--ok);opacity:.35"></i></div><span class="tl-dn"></span><span class="tl-m"></span>'
            '<div class="tl-os">' + "".join(f'<span style="left:{(m - 6) / 12 * 100:.2f}%">{m}</span>' for m in (6, 8, 10, 12, 14, 16, 18)) + '</div></div>'
            f'<div class="ck-pri"><span class="ck-lt">Co by to znamenalo</span><ul class="kr-odem ko-rr">{rr}</ul>{RR_POZN}</div>'
            '</div>'
            '</div><div class="ck-ovl">'
            f'<div class="ck-r ck-inl"><div class="ck-l"><span class="ck-lt">Běháte aspoň 1× týdně?</span></div>{seg_f}</div>'
            '<div class="ck-r ko-zav"><div class="ck-l"><label for="ko-v" class="ko-lb">Obvyklá rychlost běhu</label><span class="ck-h"><button type="button" class="ko-j"><b class="ko-kv"></b>' + ikona("swap") + '</button></span></div>'
            f'<div class="ck-sw"><input class="ck-s" type="range" id="ko-v" min="6" max="16" step="0.1" value="{v0}"><span class="ck-dnes">{"váš běh" if v else "výchozí"}</span></div>'
            '</div>'
            f'<div class="ck-r ko-zav"><div class="ck-l"><span class="ck-lt">Co kdybyste 2–3 měsíce trénovali 3× týdně?</span></div>{seg}'
            '<p class="small muted">Běh, kolo nebo plavání. Intervalový trénink (střídání rychlých úseků a odpočinku) přidal ve studiích jen o málo víc.</p>'
            '<p class="small muted ck-lekar">Intenzivní trénink – hlavně intervalový – proberte nejdřív s lékařem, zvlášť při nemoci srdce, '
            'vysokém tlaku nebo lécích na ředění krve.</p></div>'
            '</div></div>' + dlg + tx + mini_souhrn("sim-kondice", "Kondice (MET)") + f'<script type="application/json" class="ko-data">{data}</script>{JS_KONDICE}</div>')


# „Simulace“ – Sezení: riziko úmrtí podle hodin sezení a pohybu (Ekelund 2016, PMID 27475271, obr. 2A – společná reference
# <4 h sezení + nejaktivnější čtvrtina). Body odečteny z vektorového grafu v PDF (log. osa, ±0,01); hodnoty z textu mají přednost.
# Řádky = pohyb (≈5 min, 25–35 min, 50–65 min, 60–75+ min středně intenzivního pohybu denně), sloupce = sezení <4, 4–6, 6–8, >8 h.
SEZENI_HR = [[1.27, 1.35, 1.40, 1.59], [1.12, 1.15, 1.22, 1.27], [1.03, 1.08, 1.06, 1.13], [1.00, 0.99, 1.01, 1.04]]
SEZENI_POHYB = ["asi 5 min", "25–35 min", "50–65 min", "60–75 min a víc"]
SEZENI_HODINY = ["méně než 4 h", "4–6 h", "6–8 h", "víc než 8 h"]
SEZENI_HODINY_K = ["< 4 h", "4–6 h", "6–8 h", "8 h +"]   # krátké popisky na mobilu
SEZENI_POHYB_K = ["5 min", "25–35", "50–65", "60 +"]

CSS_SEZENI = (
    ".sz-m{display:grid;grid-template-columns:auto repeat(4,minmax(0,1fr));gap:4px;margin-top:10px;font-size:.875rem}"
    ".sz-m .sz-h{display:flex;align-items:end;justify-content:center;text-align:center;color:var(--ink-2);font-size:.75rem;padding:0 2px 4px}"
    ".sz-m .sz-r{display:flex;align-items:center;color:var(--ink-2);font-size:.75rem;padding-right:6px;white-space:nowrap}"
    ".sz-m .sz-b{display:flex;align-items:center;justify-content:center;min-height:44px;border:2px solid transparent;border-radius:8px;font:inherit;font-weight:600;font-variant-numeric:tabular-nums;color:var(--ink)}"
    ".sz-m .sz-b.on{border-color:var(--ink);box-shadow:var(--shadow)}"
    ".sz-m .t0{background:var(--ok-soft)}.sz-m .t1{background:var(--mild-soft)}.sz-m .t2{background:var(--warn-soft)}.sz-m .t3{background:var(--bad-soft)}"
    ".sz-m .sz-b{white-space:nowrap;padding:0 2px}.sz-ax{grid-column:2/-1;text-align:center;font-size:.75rem;font-weight:600;color:var(--ink-2)}.sz-m .sz-c{align-items:end;font-weight:600}"
    ".sz-m{font-size:1rem}.sz-m .sz-h,.sz-m .sz-r{font-size:.875rem;color:var(--ink-2)}.sz-m .sz-h.on,.sz-m .sz-r.on{color:var(--ink);font-weight:700}"
    ".sz-roh{display:flex;flex-direction:column;justify-content:end;gap:2px;padding:0 8px 4px 0;font-size:.75rem;font-weight:600;color:var(--ink);line-height:1.2}.sz-roh span:first-child{text-align:right}"
    ".sz-m .sz-b{transition:opacity .2s}.sz-m .sz-b.sz-mimo{opacity:.7}"
    ".sz-k{display:none}@media (max-width:639px){.sz-d{display:none}.sz-k{display:inline}.sz-m{gap:3px}.sz-m .sz-b{font-size:.875rem}.sz-m .sz-r{white-space:normal;max-width:64px}}"
)

JS_SEZENI = r"""<script>
(function(){
const R=document.getElementById('sim-sezeni');if(!R)return;
const D=JSON.parse(R.querySelector('.sz-data').textContent),q=s=>R.querySelector(s),T=k=>{const e=R.querySelector('.ck-tx [data-k="'+k+'"]');return e?e.cloneNode(true):document.createElement('span')};
const s={p:D.p,h:D.h},S0=Object.assign({},s);
function kresli(){
 const hr=D.hr[s.p][s.h],pct=Math.round((hr-1)*100);
 q('.kr-big').textContent=pct>0?'+'+pct+' %':pct<0?'−'+(-pct)+' %':'0 %';
 q('.sz-veta').replaceChildren(T(pct>5?'v-vyssi':'v-stejne'));
 R.querySelectorAll('.sz-m .sz-b').forEach(b=>{b.classList.toggle('on',+b.dataset.p===s.p&&+b.dataset.h===s.h);b.classList.toggle('sz-mimo',+b.dataset.p!==s.p&&+b.dataset.h!==s.h)});
 R.querySelectorAll('.sz-h').forEach(e=>e.classList.toggle('on',+e.dataset.h===s.h));R.querySelectorAll('.sz-r[data-p]').forEach(e=>e.classList.toggle('on',+e.dataset.p===s.p));
 R.querySelectorAll('.ck-seg').forEach(g=>g.querySelectorAll('button').forEach(bt=>bt.setAttribute('aria-pressed',String(+bt.dataset.v===s[g.dataset.k]))));
 q('.ck-reset').hidden=s.p===S0.p&&s.h===S0.h}
R.querySelectorAll('.ck-seg').forEach(g=>g.addEventListener('click',ev=>{const b=ev.target.closest('button');if(!b)return;s[g.dataset.k]=+b.dataset.v;kresli()}));
q('.ck-reset').addEventListener('click',()=>{Object.assign(s,S0);kresli()});
kresli()})();
</script>"""


def cislo_z(hodnota):
    """První číslo z hodnoty profilu („≥ 8“, „6–8 h“, 30) → float, jinak None. U rozsahu „6–8“ průměr."""
    if isinstance(hodnota, (int, float)) and not isinstance(hodnota, bool):
        return float(hodnota)
    c = [float(x.replace(",", ".")) for x in re.findall(r"\d+(?:[.,]\d+)?", str(hodnota or ""))]
    return None if not c else (sum(c[:2]) / 2 if len(c) > 1 and re.search(r"\d\s*[–-]\s*\d", str(hodnota)) else c[0])


def simulator_sezeni(odkaz, odkaz_sez="", odkaz_pohyb="", sez=None, pohyb=None):
    """Panel Sezení (Ekelund 2016). sez / pohyb = položky profilu `sezeni_hodin_denne` a `pohyb_svizny_min_denne`
    ({hodnota, zjisteno}) nebo None. Co chybí, začíná u světového průměru: sezení 4–6 h (medián 5 h, Bauman 2011),
    pohyb 25–35 min (nejbližší řádek k doporučení WHO ~21 min denně, které splňuje ~7 z 10 dospělých, Strain 2024)."""
    hs = cislo_z((sez or {}).get("hodnota"))
    ps = cislo_z((pohyb or {}).get("hodnota"))
    if hs is not None and re.search(r"≥|>|víc|více|\+", str(sez.get("hodnota"))) and hs >= 8:
        hs = 8.5   # „≥ 8 h“ = poslední sloupec
    h0 = 1 if hs is None else (0 if hs < 4 else 1 if hs < 6 else 2 if hs <= 8 else 3)
    p0 = 1 if ps is None else (0 if ps < 15 else 1 if ps < 43 else 2 if ps < 63 else 3)
    st_h = stari_span(sez.get("zjisteno")) if hs is not None else ("", False)
    st_p = stari_span(pohyb.get("zjisteno")) if ps is not None else ("", False)
    z_dat = ", ".join(([f"<span>sezení</span> <span>{e(str(sez['hodnota']))} h denně</span>" + st_h[0]] if hs is not None else [])
                      + ([f"<span>svižný pohyb {cislo(ps)} min denně</span>" + st_p[0]] if ps is not None else []))
    chybi = ", ".join(([] if hs is not None else ["sezení – nastaven světový průměr, asi 5 h denně"])
                      + ([] if ps is not None else ["svižný pohyb – nastaven světový průměr, 25–35 min denně"]))
    puvod_html = puvod(z_dat + "." + (STARI_VETA if st_h[1] or st_p[1] else "") if z_dat else "", chybi + "." if chybi else "")
    data = json.dumps({"hr": SEZENI_HR, "p": p0, "h": h0})

    def seg(k, moznosti, vych):
        return (f'<div class="ck-seg" data-k="{k}" role="group">'
                + "".join(f'<button type="button" data-v="{i}" aria-pressed="{"true" if i == vych else "false"}">{t}</button>' for i, t in enumerate(moznosti))
                + '</div>')

    def ton(hr):
        return "t0" if hr <= 1.05 else "t1" if hr <= 1.15 else "t2" if hr <= 1.3 else "t3"
    dk = lambda d, k: f'<span class="sz-d">{d}</span><span class="sz-k">{k}</span>'
    # mřížka je jen přehled (ovládá se přepínači vpravo – jedno ovládání); čtečka dostane výsledek z velkého čísla
    mrizka = ('<div class="sz-m" aria-hidden="true">'
              '<span class="sz-roh"><span>sezení →</span><span>pohyb ↓</span></span>'
              + "".join(f'<span class="sz-h" data-h="{i}">{dk(t, SEZENI_HODINY_K[i])}</span>' for i, t in enumerate(SEZENI_HODINY))
              + "".join(f'<span class="sz-r" data-p="{p}">{dk(SEZENI_POHYB[p], SEZENI_POHYB_K[p])}</span>'
                        + "".join(f'<span class="sz-b {ton(hr)}" data-p="{p}" data-h="{h}">'
                                  f'{"+" if hr > 1 else "−" if hr < 1 else ""}{abs(round((hr - 1) * 100))} %</span>' for h, hr in enumerate(radek))
                        for p, radek in reversed(list(enumerate(SEZENI_HR))))
              + '</div>')
    dlg = ('<dialog class="dlg" id="sz-dlg" aria-labelledby="sz-dlg-h" onclick="if(event.target===this)this.close()"><div class="dlg-in">'
           '<div class="dlg-hl"><div><h2 id="sz-dlg-h">Jak simulátor funguje</h2><p class="small muted">Sezení – kolik hodin sedíte a kolik se hýbete</p></div>'
           '' + DLG_X + '</div>'
           '<div class="ck-nav">'
           f'<h3>Co počítá</h3><p>Data od milionu lidí ze 13 studií ({odkaz}): o kolik vyšší bylo riziko úmrtí v příštích letech pro každou '
           'kombinaci hodin sezení a pohybu – proti lidem, kteří sedí méně než 4 hodiny denně a hýbou se nejvíc.</p>'
           '<h3>Výchozí hodnoty</h3><p>Simulace začíná u vašich odpovědí. Co v datech chybí, začíná u světového průměru. '
           f'Dospělí ve 20 zemích sedí obvykle asi 5 hodin denně ({odkaz_sez}). Doporučení WHO – asi 20 minut svižného pohybu denně – splňuje '
           f'asi 7 z 10 dospělých ({odkaz_pohyb}); nejblíž tomu je řádek 25–35 minut. Svižný pohyb = chůze, kolo nebo práce na zahradě tak, '
           'že se zrychlí dech.</p>'
           '<h3>Co z toho plyne</h3><p>Dlouhé sezení škodí hlavně tomu, kdo se málo hýbe. Asi hodina středně intenzivního pohybu denně '
           '(svižná chůze, kolo, práce na zahradě) riziko z dlouhého sezení vyrovná – i při víc než 8 hodinách vsedě. Bez pohybu je riziko '
           'vyšší, i když člověk sedí málo.</p>'
           '<h3>Odkud jsou čísla</h3><p>Článek je ukazuje v grafu; čísla jsme z něj přesně odečetli (na setiny) a ověřili na hodnotách, '
           'které článek uvádí v textu. Jde o souvislost ve skupinách lidí, ne o přesnou předpověď pro vás.</p>'
           + RR_DLG + '<h3>Co znamená „úmrtí“</h3><p>Jde o úmrtí na nemoci – hlavně srdce a cév, rakovinu, cukrovku nebo plíce. Přesně vzato studie počítají všechna úmrtí, tedy i úrazy, jako je přejetí autem. Těch je ale jen malá část a na číslech skoro nic nemění.</p></div></div></dialog>')
    tx = ('<div class="ck-tx" aria-hidden="true"><span data-k="v-vyssi">proti lidem, kteří sedí málo a hýbou se nejvíc</span>'
          '<span data-k="v-stejne">prakticky stejné jako u lidí, kteří sedí málo a hýbou se nejvíc</span></div>')
    return (f'<div class="panel" id="sim-sezeni"><div class="ph"><div><h2>Sezení</h2></div>'
            '<div class="ck-akce"><button type="button" class="btn ghost sm ck-reset" hidden>Vrátit na výchozí</button>'
            f'<button type="button" class="btn ghost sm" aria-haspopup="dialog" onclick="document.getElementById(\'sz-dlg\').showModal()">{ikona("help")}<span>Jak to funguje</span></button></div></div>'
            + puvod_html
            + '<div class="ck-grid"><div class="ck-lev"><div class="ck-vysl" aria-live="polite"><div class="ck-hl"><span class="ck-pop">Riziko úmrtí</span></div><span class="kr-big"></span><p class="ck-veta sz-veta"></p><p class="ck-tip">Asi hodina svižného pohybu denně vyrovná riziko z dlouhého sezení.</p>'
            f'<div style="width:100%;margin-top:12px">{mrizka}</div>{RR_POZN}'
            '</div></div>'
            '<div class="ck-ovl">'
            f'<div class="ck-r"><div class="ck-l"><span class="ck-lt">Sezení denně</span></div>'
            f'{seg("h", [dk(t, SEZENI_HODINY_K[i]) for i, t in enumerate(SEZENI_HODINY)], h0)}</div>'
            f'<div class="ck-r"><div class="ck-l"><span class="ck-lt">Svižný pohyb denně</span></div>'
            f'{seg("p", [dk(t, SEZENI_POHYB_K[i]) for i, t in enumerate(SEZENI_POHYB)], p0)}</div>'
            '</div></div>' + dlg + tx + mini_souhrn("sim-sezeni", "Riziko úmrtí") + f'<script type="application/json" class="sz-data">{data}</script>{JS_SEZENI}</div>')


# „Co kdyby“ – Obrazovka: kolik let do zvoleného věku stráví člověk vsedě u obrazovky ve volném čase (čistá aritmetika)
# a co říkají studie. Hranice: TV / obrazovka vsedě – riziko úmrtí roste hlavně nad 3–4 h denně (Grøntved & Hu 2011,
# PMID 21673296: nad 3 h; Patterson 2018, PMID 29589226: zlom 3,5 h, 1,03 / h pod ním, 1,06 / h nad ním). Pohyb (60–75 min
# denně) riziko z TV jen zmírní, ze sezení smaže (Ekelund 2016, PMID 27475271). Výměna sezení i za lehký pohyb pomáhá
# (del Pozo-Cruz 2018, PMID 30122216). WHO 2020: 150–300 min týdně (Bull 2020, PMID 33239350). Mobil a spánek: souvislost
# střední, r ≈ 0,28 (Han 2024, PMID 38533835). Data jsou hlavně o TV, ne o mobilu – proto „vsedě“.
OBRAZOVKA_ZDROJE = ["21673296", "29589226", "27475271", "30122216", "33239350", "38533835"]

JS_OBRAZOVKA = r"""<script>
(function(){
const R=document.getElementById('sim-obrazovka');if(!R)return;
const D=JSON.parse(R.querySelector('.ob-data').textContent),q=s=>R.querySelector(s),T=k=>{const e=R.querySelector('.ck-tx [data-k="'+k+'"]');return e?e.cloneNode(true):document.createElement('span')};
const L=EVLOC,f1=x=>x.toLocaleString(L,{minimumFractionDigits:1,maximumFractionDigits:1});
// roky jako „5 let a 11 měsíců“ (přirozenější než „5,9 roku“)
const tv=(n,a,b,c)=>n+' '+(n===1?a:n>=2&&n<=4?b:c),roky=x=>{const m=Math.round(x*12),y=Math.floor(m/12),o=m%12;return m===0?'0 let':[y?tv(y,'rok','roky','let'):'',o?tv(o,'měsíc','měsíce','měsíců'):''].filter(Boolean).join(' a ')};
const h=q('#ob-h'),v=q('#ob-v'),c=q('#ob-c'),s={m:0},S0={h:+h.value,v:v?+v.value:D.vek,c:+c.value,m:0};
[h,c,v].forEach(el=>{if(el)el.parentNode.style.setProperty('--d',(el.value-el.min)/(el.max-el.min))});
function pos(el){el.style.setProperty('--p',((el.value-el.min)/(el.max-el.min)*100)+'%');el.parentNode.style.setProperty('--f',(el.value-el.min)/(el.max-el.min))}
function kresli(){
 const vek=v?+v.value:D.vek,cil=Math.max(+c.value,vek),zb=cil-vek,hod=+h.value,sm=Math.min(s.m,hod*60),po=Math.max(0,hod-sm/60);   /* vyměnit jde jen čas, který u obrazovky je */
 [h,c,v].forEach(el=>{if(el)pos(el)});
 q('.ob-hv').textContent=f1(hod);q('.ob-cv').textContent=cil;if(v)q('.ob-vv').textContent=vek;
 h.setAttribute('aria-valuetext',f1(hod)+' h');
 q('.ob-cil').textContent=cil;
 q('.kr-big').textContent=roky(po/24*zb);
 const dni=Math.round(po*365/24),ve=q('.ob-veta');ve.replaceChildren(T('dni'));ve.querySelector('b').textContent=dni;
 const p=po<=3?0:po<=4?1:2,ch=q('.ob-pasmo');ch.className='chip ob-pasmo '+['ok','mild','warn'][p];ch.replaceChildren(T('p'+p));
 const zisk=q('.ob-zisk');if(s.m){zisk.replaceChildren('Výměnou získáte ',Object.assign(document.createElement('b'),{textContent:roky(sm/60/24*zb)}),' pohybu.')}else zisk.textContent='Zkuste část času vyměnit za chůzi.';
 const tyd=(D.pohyb||0)*7+sm*7,bar=q('.ob-bar i');bar.style.width=Math.min(100,tyd/150*100)+'%';
 const pw=q('.ob-who');pw.replaceChildren(T(D.pohyb===null?(sm?'who-navic':'who-nevim'):tyd>=150?'who-ok':'who-malo'));pw.querySelectorAll('b').forEach(b=>b.textContent=Math.round(tyd));
 R.querySelectorAll('.ck-seg').forEach(g=>g.querySelectorAll('button').forEach(bt=>bt.setAttribute('aria-pressed',String(+bt.dataset.v===+s[g.dataset.k]))));
 q('.ck-reset').hidden=hod===S0.h&&+c.value===S0.c&&(!v||+v.value===S0.v)&&s.m===0}
[h,c,v].forEach(el=>{if(el)el.addEventListener('input',kresli)});
R.querySelectorAll('.ck-seg').forEach(g=>g.addEventListener('click',ev=>{const b=ev.target.closest('button');if(!b)return;s[g.dataset.k]=+b.dataset.v;kresli()}));
q('.ck-reset').addEventListener('click',()=>{h.value=S0.h;c.value=S0.c;if(v)v.value=S0.v;s.m=0;kresli()});
kresli()})();
</script>"""

CSS_OBRAZOVKA = (
    ".ob-bar{height:10px;margin:8px 0 4px;border-radius:99px;background:var(--line);overflow:hidden}.ob-bar i{display:block;height:100%;border-radius:99px;background:var(--ok);transition:width .45s cubic-bezier(.2,.8,.2,1)}"
    ".ob-proc{margin:8px 0 0;color:var(--ink-2)}.ob-radky{display:flex;flex-direction:column;margin-top:16px;padding-top:16px;border-top:1px solid var(--line)}.ob-radky p{margin:0}.ob-zisk{margin-top:4px!important;color:var(--ink-2)}.ob-zisk b{color:var(--ink);font-variant-numeric:tabular-nums}"
    "@media (prefers-reduced-motion:reduce){.ob-bar i{transition:none}}"
)


def simulator_obrazovka(vek, odkazy, obr=None, pohyb=None):
    """Panel Obrazovka na stránce Co kdyby. obr / pohyb = položky profilu `obrazovka_hodin_denne` (volný čas vsedě:
    TV, mobil, počítač mimo práci) a `pohyb_svizny_min_denne` nebo None. odkazy = HTML odkazy v pořadí OBRAZOVKA_ZDROJE.
    Bez údaje o obrazovce začíná na 3 h (příklad, není to průměr); bez věku je posuvník věku (výchozí 40)."""
    hs = cislo_z((obr or {}).get("hodnota"))
    celkem = hs if hs is not None and (obr or {}).get("vcetne_prace") else None   # údaj i s prací – do volného času nepatří
    if celkem is not None:
        hs = None
    ps = cislo_z((pohyb or {}).get("hodnota"))
    h0 = min(10.0, round((hs if hs is not None else 3) * 2) / 2)
    st_h = stari_span(obr.get("zjisteno")) if hs is not None else ("", False)
    z_dat = ", ".join(([f"<span>obrazovka ve volném čase {e(str(obr['hodnota']))} h denně</span>" + st_h[0]] if hs is not None else [])
                      + ([f"<span>obrazovka {cislo(celkem)} h denně včetně práce</span>"] if celkem is not None else [])
                      + ([f"<span>svižný pohyb {cislo(ps)} min denně</span>"] if ps is not None else [])
                      + ([f"<span>věk {vek} let</span>"] if vek else []))
    chybi = ", ".join(([] if hs is not None else ["čas u obrazovky ve volném čase – jako příklad je nastaveno 3 h denně (řekněte Claudovi, kolik to je u vás"
                                                  + (" mimo práci" if celkem is not None else "") + ")"])
                      + ([] if vek else ["věk – nastavte ho posuvníkem"]))
    puvod_html = puvod(z_dat + "." + (STARI_VETA if st_h[1] else "") if z_dat else "", chybi + "." if chybi else "")
    data = json.dumps({"vek": vek or 40, "pohyb": ps})

    def seg(k, moznosti, vych):
        return (f'<div class="ck-seg" data-k="{k}" role="group">'
                + "".join(f'<button type="button" data-v="{v}" aria-pressed="{"true" if v == vych else "false"}">{t}</button>' for v, t in moznosti)
                + '</div>')

    def posuvnik(id_, popis, trida, mn, mx, krok, hodnota, jednotka, dnes):
        return (f'<div class="ck-r"><div class="ck-l"><label for="{id_}">{popis}</label><span class="ck-h"><b class="{trida}"></b> {jednotka}</span></div>'
                f'<div class="ck-sw"><input class="ck-s" type="range" id="{id_}" min="{mn}" max="{mx}" step="{krok}" value="{hodnota}">' + (f'<span class="ck-dnes">{dnes}</span>' if dnes else "") + '</div></div>')
    vek_r = "" if vek else posuvnik("ob-v", "Váš věk", "ob-vv", 15, 90, 1, 40, "let", "výchozí")
    dlg = ('<dialog class="dlg" id="ob-dlg" aria-labelledby="ob-dlg-h" onclick="if(event.target===this)this.close()"><div class="dlg-in">'
           '<div class="dlg-hl"><div><h2 id="ob-dlg-h">Jak simulátor funguje</h2><p class="small muted">Obrazovka – kolik času u ní strávíte a co to znamená</p></div>'
           '' + DLG_X + '</div>'
           '<div class="ck-nav">'
           '<h3>Co počítá</h3><p>Velké číslo je jen počítání, ne předpověď: hodiny denně ÷ 24 × roky od dneška do zvoleného věku. '
           'Věk 80 let je jen výchozí volba, ne odhad délky vašeho života.</p>'
           '<h3>Pásma podle studií</h3><p>Studie sledovaly hlavně sezení u televize ve volném čase. S každými 2 hodinami denně navíc bylo '
           f'riziko cukrovky 2. typu vyšší asi o 20 %, nemocí srdce o 15 % a úmrtí o 13 %; úmrtí přibývalo hlavně nad 3 hodiny denně ({odkazy[0]}). '
           f'Novější přehled 1,3 milionu lidí našel zlom kolem 3,5 hodiny: pod ním je to asi +3 % na každou hodinu, nad ním asi +6 % ({odkazy[1]}). '
           'Proto pásma: do 3 hodin menší riziko, 3–4 hodiny hranice, nad 4 hodiny vyšší riziko.</p>'
           '<h3>Proč „vsedě“</h3><p>Data jsou o sezení u obrazovky, ne o mobilu jako takovém. S mobilem na procházce nesedíte – '
           'do posuvníku dejte jen čas vsedě nebo vleže ve volném čase (televize, mobil, počítač mimo práci).</p>'
           f'<h3>Výměna za pohyb</h3><p>Nahradit sezení pohybem pomáhá – i lehká chůze, svižný pohyb víc ({odkazy[3]}). Asi hodina středně '
           f'intenzivního pohybu denně riziko z dlouhého sezení vyrovná, riziko z dlouhého koukání na televizi ale jen zmírní ({odkazy[2]}). '
           f'WHO doporučuje 150–300 minut středně intenzivního pohybu týdně ({odkazy[4]}).</p>'
           f'<h3>Mobil v posteli</h3><p>Používání mobilu souvisí s horším spánkem; přehled 55 studií našel střední souvislost ({odkazy[5]}). '
           'Je to souvislost, ne důkaz příčiny.</p>'
           '<h3>Je to odhad</h3><p>Jde o souvislosti ve skupinách lidí, ne o přesnou předpověď pro vás – kdo sedí méně, bývá i jinak zdravější.</p>'
           '</div></div></dialog>')
    tx = ('<div class="ck-tx" aria-hidden="true">'
          '<span data-k="dni">vsedě u obrazovky – asi <b></b> dní ročně</span>'
          '<span data-k="p0">do 3 h – riziko roste pomalu</span><span data-k="p1">3–4 h – hranice</span><span data-k="p2">nad 4 h – vyšší riziko</span>'
          '<span data-k="who-ok">Pohyb týdně: <b></b> min – doporučení WHO (150 min) splněno</span>'
          '<span data-k="who-malo">Pohyb týdně: <b></b> min z doporučených 150</span>'
          '<span data-k="who-navic">Pohyb týdně: <b></b> min navíc k tomu, co už děláte (váš pohyb v datech chybí)</span>'
          '<span data-k="who-nevim">Pohyb týdně: v datech chybí. Zkuste vyměnit pár minut za chůzi.</span>'
          '</div>')
    return (f'<div class="panel" id="sim-obrazovka"><div class="ph"><div><h2>Obrazovka</h2></div>'
            '<div class="ck-akce"><button type="button" class="btn ghost sm ck-reset" hidden>Vrátit na výchozí</button>'
            f'<button type="button" class="btn ghost sm" aria-haspopup="dialog" onclick="document.getElementById(\'ob-dlg\').showModal()">{ikona("help")}<span>Jak to funguje</span></button></div></div>'
            + puvod_html
            + '<div class="ck-grid"><div class="ck-lev"><div class="ck-vysl" aria-live="polite">'
            '<div class="ck-hl"><span class="ck-pop">Do <span class="ob-cil"></span> let u obrazovky</span><span class="chip ob-pasmo"></span></div>'
            '<span class="kr-big"></span><p class="ck-veta ob-veta"></p>'
            # které riziko: věta je pevná (nemění se s pásmem), aby obsah při tažení posuvníku neposkakoval
            '<p class="small ob-proc">Riziko cukrovky 2. typu, nemocí srdce a předčasného úmrtí – ve studiích rostlo hlavně nad 3–4 hodiny denně vsedě u obrazovky.</p>'
            # pohyb: pruh WHO a pod ním vždy jeden řádek (výměna za chůzi) – stejná výška, nic neposkakuje
            '<div class="ob-radky"><p class="small ob-who"></p><div class="ob-bar" aria-hidden="true"><i></i></div><p class="small ob-zisk"></p></div>'
            '<p class="ck-tip">Pohyb riziko z dlouhého sezení u obrazovky zmírní, ale úplně nesmaže – nejvíc pomůže obojí: méně sezení a víc chůze. '
            'Mobil v posteli souvisí s horším spánkem, večer ho zkuste odložit mimo ložnici.</p>'
            '</div></div>'
            '<div class="ck-ovl">'
            + posuvnik("ob-h", "Obrazovka ve volném čase vsedě", "ob-hv", 0, 10, 0.5, h0, "h denně", "vaše hodnota" if hs is not None else "")
            + f'<div class="ck-r"><div class="ck-l"><span class="ck-lt">Vyměnit za svižnou chůzi</span></div>{seg("m", [(0, "Ne"),(15, "15 min"), (30, "30 min"), (60, "60 min")], 0)}</div>'
            + vek_r
            + posuvnik("ob-c", "Počítat do věku", "ob-cv", 50, 100, 1, 80, "let", "výchozí")
            + '</div></div>' + dlg + tx + mini_souhrn("sim-obrazovka", "U obrazovky")
            + f'<script type="application/json" class="ob-data">{data}</script>{JS_OBRAZOVKA}</div>')


# „Co kdyby“ – Alkohol (ověřeno 2026-12-16 z abstraktů): Wood 2018 (Lancet, PMID 29676281; 599 912 pijáků, 83 studií) –
# proti >0–100 g týdně měli lidé s >100–200 / >200–350 / >350 g týdně ve 40 letech kratší očekávanou délku života asi o
# 6 měsíců / 1–2 roky / 4–5 let; nejnižší riziko úmrtí asi do 100 g týdně; mrtvice HR 1,14 na 100 g týdně (zhruba lineárně).
# Zhao 2023 (JAMA Netw Open, PMID 37000449): malé pití (1,3–24 g denně) proti celoživotním abstinentům RR 0,93, P = 0,07 –
# ochranný účinek neprokázán. WHO Europe 2023: bezpečné množství alkoholu neexistuje. Gramy: objem × % × 0,789 (hustota etanolu).
ALKOHOL_ZDROJE = ["29676281", "37000449"]

# „Co kdyby“ – Kouření (ověřeno 2026-12-16, abstrakty): Jha 2013 (NEJM, PMID 23343063; 202 tis. lidí, USA) – kdo přestal
# ve 25–34 / 35–44 / 45–54 letech, získal asi 10 / 9 / 6 let života proti těm, kdo kouřili dál; dožití 25 → 79 let:
# nekuřačky 70 %, kuřačky 38 %, nekuřáci 61 %, kuřáci 26 %; přestat před 40 sníží riziko úmrtí z dalšího kouření asi o 90 %.
# Pirie 2013 (Lancet, PMID 23107252; 1,2 mil. žen): přestat před 40 → víc než 90 %, před 30 → víc než 97 % nadúmrtnosti se vyhne.
# Pro 55+ studie číslo nedává – ukazuje se jen „i teď se to vyplatí“.
KOURENI_ZDROJE = ["23343063", "23107252"]

JS_KOURENI = r"""<script>
(function(){
const R=document.getElementById('sim-koureni');if(!R)return;
const D=JSON.parse(R.querySelector('.ku-data').textContent),q=s=>R.querySelector(s),T=k=>{const e=R.querySelector('.ck-tx [data-k="'+k+'"]');return e?e.cloneNode(true):document.createElement('span')};
const el=q('#ku-v'),v0=+el.value;el.parentNode.style.setProperty('--d',0);
/* roky navíc podle věku, kdy člověk přestane (Jha 2013, jen pásma); pod 25 let studie nezačíná – platí nejméně jako 25–34 */
const zisk=v=>v<35?10:v<45?9:v<55?6:null;
function kresli(){const v=+el.value,z=zisk(v);
 el.style.setProperty('--p',((v-el.min)/(el.max-el.min)*100)+'%');el.parentNode.style.setProperty('--f',(v-el.min)/(el.max-el.min));
 R.querySelectorAll('.ku-vv').forEach(x=>x.textContent=v);el.setAttribute('aria-valuetext',v+' let');
 q('.kr-big').replaceChildren(T(z?'z':'z0'));if(z)q('.kr-big b').textContent=z;
 q('.ku-pas').replaceChildren(T(v<30?'p30':v<40?'p40':v<55?'p55':'p99'));
 const z0=zisk(v0),od=q('.ku-od'),uk=v>v0&&z0&&(z===null||z<z0);od.style.visibility=uk?'':'hidden';   /* místo drží, nic neposkakuje */
 const rl=n=>n+' '+(n===1?'rok':n>=2&&n<=4?'roky':'let');
 if(uk){od.replaceChildren(T(z?'od':'od0'));od.querySelector('b').textContent=rl(v-v0);const c=od.querySelector('i');if(c)c.textContent=rl(z0-z)}
 schody(v,z);q('.ck-reset').hidden=v===v0}
/* schody odkladu: sloupce pásem Jha 2013 (do 35 / 35–44 / 45–54 let → asi 10 / 9 / 6 let), vybrané plné; úsek „teď → přestat“
   podbarvený; od 55 let šrafovaně bez výšky – studie číslo neuvádí (nic se nedopočítává) */
const svg=q('.ku-svg'),A=18,B=80,X=a=>12+(Math.max(A,Math.min(B,a))-A)/(B-A)*316,Y=y=>140-y*10;
function schody(v,z){let g='<defs><pattern id="ku-sraf" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><line x1="0" y1="0" x2="0" y2="6" stroke="var(--ink-2)" stroke-width="1.5" opacity=".6"/></pattern></defs>';
 if(v>v0)g+='<rect class="ku-odk" x="'+X(v0)+'" y="10" width="'+(X(v)-X(v0))+'" height="130"/>';
 [[A,35,10],[35,45,9],[45,55,6]].forEach(([a,b,y])=>{const sel=v>=a&&v<b;g+='<rect class="ku-bar'+(sel?' sel':'')+'" x="'+(X(a)+1)+'" y="'+Y(y)+'" width="'+(X(b)-X(a)-2)+'" height="'+(140-Y(y))+'" rx="3"/><text class="ku-lbl" x="'+((X(a)+X(b))/2)+'" y="'+(Y(y)-11)+'" text-anchor="middle">+'+y+' '+T('let').textContent+'</text>'});
 g+='<rect class="ku-na'+(v>=55?' sel':'')+'" x="'+(X(55)+1)+'" y="'+Y(4)+'" width="'+(X(B)-X(55)-2)+'" height="'+(140-Y(4))+'" rx="3"/><text class="ku-osa" x="'+((X(55)+X(B))/2)+'" y="'+(Y(4)-12)+'" text-anchor="middle">'+T('neuvadi').textContent+'</text>';
 g+='<line x1="12" x2="328" y1="140" y2="140" stroke="var(--ink-2)"/>';
 [[A,T('do35').textContent,'start'],[35,'35','middle'],[45,'45','middle'],[55,'55','middle'],[B,'80','end']].forEach(([a,t,an])=>{g+='<text class="ku-osa" x="'+(a===A?12:X(a))+'" y="158" text-anchor="'+an+'">'+t+'</text>'});
 g+='<line x1="'+X(v0)+'" x2="'+X(v0)+'" y1="4" y2="140" stroke="var(--ink-2)" stroke-dasharray="3 2"/><text class="ku-osa" x="'+X(v0)+'" y="12" dx="'+(v0>66?-4:4)+'" text-anchor="'+(v0>66?'end':'start')+'">'+T('ted').textContent+'</text>';
 if(v>v0)g+='<line x1="'+X(v)+'" x2="'+X(v)+'" y1="18" y2="140" stroke="var(--ink)" stroke-width="2.5"/>';
 g+='<circle cx="'+X(v)+'" cy="'+(z?Y(z):Y(4))+'" r="6" fill="var(--surface)" stroke="var(--ink)" stroke-width="3"/>';
 svg.innerHTML=g;svg.setAttribute('aria-label',T('aria').textContent+' '+(q('.ku-od').style.visibility?'':q('.ku-od').textContent))}
el.addEventListener('input',kresli);q('.ck-reset').addEventListener('click',()=>{el.value=v0;kresli()});
kresli()})();
</script>"""


def simulator_koureni(vek, pohl, odkazy):
    """Panel Kouření – jen pro toho, kdo podle profilu kouří. Posuvník: ve kterém věku přestat (výchozí = teď)."""
    if not vek:
        return ""
    v0 = max(18, min(80, vek))
    zena = pohl == "zena"
    nk, k = (70, 38) if zena else (61, 26)
    dlg = ('<dialog class="dlg" id="ku-dlg" aria-labelledby="ku-dlg-h" onclick="if(event.target===this)this.close()"><div class="dlg-in">'
           '<div class="dlg-hl"><div><h2 id="ku-dlg-h">Jak simulátor funguje</h2><p class="small muted">Kouření – co přinese přestat</p></div>'
           '' + DLG_X + '</div>'
           '<div class="ck-nav">'
           f'<h3>Co počítá</h3><p>Velká americká studie 200 tisíc lidí ({odkazy[0]}): kdo přestal kouřit ve 25–34 letech, žil průměrně asi o 10 let déle '
           'než ti, kdo kouřili dál; ve 35–44 letech asi o 9 let, ve 45–54 asi o 6 let. Pro starší studie číslo neuvádí – přínos tam ale je. '
           'Simulace ukazuje jen tato pásma.</p>'
           f'<h3>Kolik lidí se dožije 79 let</h3><p>Ve stejné studii se 79 let dožilo {nk} ze 100 {"žen, které nikdy nekouřily" if zena else "mužů, kteří nikdy nekouřili"}, '
           f'ale jen {k} ze 100 {"kuřaček" if zena else "kuřáků"}.</p>'
           f'<h3>Čím dřív, tím líp</h3><p>Kdo přestane před 40. rokem, vyhne se víc než 90 % rizika úmrtí, které kouření přidává; kdo před 30., víc než 97 % '
           f'({odkazy[1]}; britská studie 1,2 milionu žen). I pár cigaret denně riziko zvyšuje.</p>'
           '<h3>Je to odhad</h3><p>Čísla jsou průměry velkých skupin lidí, ne přesná předpověď pro vás. Že kouření škodí, je ale prokázané '
           'jednoznačně. S odvykáním pomůže praktický lékař nebo centrum pro závislé na tabáku – s podporou a léky se daří víc lidem než bez nich.</p>'
           '</div></div></dialog>')
    tx = ('<div class="ck-tx" aria-hidden="true">'
          '<span data-k="z">asi +<b></b> let života</span><span data-k="z0">i teď se to vyplatí</span>'
          '<span data-k="p30">Přestat před 30: vyhnete se víc než 97 % rizika, které kouření přidává.</span>'
          '<span data-k="p40">Přestat před 40: vyhnete se víc než 90 % rizika, které kouření přidává.</span>'
          '<span data-k="p55">Proti tomu, kdybyste kouřili dál. Čím dřív, tím víc.</span>'
          '<span data-k="p99">Studie pro tento věk číslo neuvádí, ale plíce, srdce i cévy se zlepšují v každém věku.</span>'
          '<span data-k="od">Odklad o <b></b> = asi o <i></i> života méně.</span>'
          '<span data-k="od0">Odklad o <b></b> – přínos se zmenšuje.</span>'
          '<span data-k="let">let</span><span data-k="do35">do 35</span><span data-k="ted">teď</span><span data-k="neuvadi">studie číslo neuvádí</span>'
          '<span data-k="aria">Roky života navíc podle věku, kdy člověk přestane kouřit: do 35 let asi 10, 35–44 let asi 9, 45–54 let asi 6, od 55 let studie číslo neuvádí.</span>'
          '</div>')
    return (f'<div class="panel" id="sim-koureni"><div class="ph"><div><h2>Kouření</h2></div>'
            '<div class="ck-akce"><button type="button" class="btn ghost sm ck-reset" hidden>Vrátit na výchozí</button>'
            f'<button type="button" class="btn ghost sm" aria-haspopup="dialog" onclick="document.getElementById(\'ku-dlg\').showModal()">{ikona("help")}<span>Jak to funguje</span></button></div></div>'
            + puvod(f"<span>kouříte, věk {vek} let</span>.")
            + '<div class="ck-grid"><div class="ck-lev"><div class="ck-vysl" aria-live="polite">'
            '<div class="ck-hl"><span class="ck-pop">Když přestanete v <span class="ku-vv"></span> letech</span></div>'
            '<span class="kr-big"></span><p class="ck-veta ku-pas"></p><p class="small ku-od" style="visibility:hidden;min-height:1.5em;margin:4px 0 0">&nbsp;</p>'
            '<svg class="ku-svg" viewBox="0 0 340 166" role="img" aria-label=""></svg>'
            # dvě čísla vedle sebe místo 2 × 100 teček (reference/design.md → Simulace)
            f'<div class="ku-srov"><p class="small">Kolik ze 100 lidí se dožije 79 let:</p><div class="tz">'   # stejný řádek čísel jako Teď → Se změnami
            f'<div class="tz-c"><span class="tz-l">{"Nekuřačky" if zena else "Nekuřáci"}</span><span class="tz-n">{nk}<span class="tz-u">ze 100</span></span></div>'
            f'<div class="tz-c"><span class="tz-l">{"Kuřačky" if zena else "Kuřáci"}</span><span class="tz-n">{k}<span class="tz-u">ze 100</span></span></div></div></div>'
            '</div></div>'
            '<div class="ck-ovl"><div class="ck-r"><div class="ck-l"><label for="ku-v">Přestat ve věku</label><span class="ck-h"><b class="ku-vv"></b> let</span></div>'
            f'<div class="ck-sw"><input class="ck-s" type="range" id="ku-v" min="{v0}" max="{max(v0 + 1, 80)}" step="1" value="{v0}"><span class="ck-dnes">teď</span></div></div>'
            '<p class="ck-tip">Nejvíc pomůže přestat hned. S odvykáním poradí praktický lékař nebo centrum pro závislé na tabáku.</p></div></div>'
            + dlg + tx + mini_souhrn("sim-koureni", "Přestat teď")
            + f'<script type="application/json" class="ku-data">{{}}</script>{JS_KOURENI}</div>')


CSS_KOURENI = (
    ".ku-srov{margin-top:16px;padding-top:12px;border-top:1px solid var(--line)}.ku-srov p{margin:8px 0 4px}.ku-srov .tz{gap:6px 32px;margin-top:4px}"
    ".ku-svg{display:block;width:100%;max-width:440px;height:auto;margin-top:12px}.ku-osa{font-size:13px;fill:var(--ink-2)}.ku-lbl{font-size:13px;font-weight:600;fill:var(--ink)}"
    ".ku-bar{fill:color-mix(in srgb,var(--ok) 25%,var(--surface));stroke:var(--ok);stroke-width:1.5}.ku-bar.sel{fill:var(--ok)}"
    ".ku-na{fill:url(#ku-sraf);stroke:var(--line);stroke-width:1.5}.ku-na.sel{stroke:var(--ink-2)}.ku-odk{fill:color-mix(in srgb,var(--bad) 13%,transparent)}"
)
WHO_POHYB_2020 = "https://pubmed.ncbi.nlm.nih.gov/33239350/"   # Bull 2020 – doporučení WHO k pohybu (i v simulaci Posilování)
ALKOHOL_WHO = "https://www.who.int/europe/news/item/04-01-2023-no-level-of-alcohol-consumption-is-safe-for-our-health"
ALKOHOL_NAPOJE = (("pivo", "Piva", "půllitr 5 %", 20), ("vino", "Vína", "sklenka 2 dl 12 %", 19), ("panak", "Panáků", "4 cl 40 %", 13))

JS_ALKOHOL = r"""<script>
(function(){
const R=document.getElementById('sim-alkohol');if(!R)return;
const D=JSON.parse(R.querySelector('.al-data').textContent),q=s=>R.querySelector(s),T=k=>{const e=R.querySelector('.ck-tx [data-k="'+k+'"]');return e?e.cloneNode(true):document.createElement('span')};
const N=D.napoje,s={},S0={};N.forEach(n=>{s[n[0]]=n[1];S0[n[0]]=n[1]});
/* pásma podle Wood 2018: roky života ve 40 letech proti >0–100 g týdně (jen pásma, bez dopočítávání mezi nimi) */
const HR=[100,200,350],pasmo=g=>g<=100?0:g<=200?1:g<=350?2:3,PT=['ok','mild','warn','bad'];
/* stupnice 0–500 g týdně s pásmy Wood 2018: značka = nastaveno, čárka = výchozí hodnota z dat */
const AMX=500,AX=g=>Math.min(g,AMX)/AMX*100,g0=Math.round(N.reduce((a,n)=>a+S0[n[0]]*n[2],0));
const tv=(n,a,b,c)=>n+' '+(n===1?a:n>=2&&n<=4?b:c);
function kresli(){
 const g=Math.round(N.reduce((a,n)=>a+s[n[0]]*n[2],0)),p=pasmo(g);
 N.forEach(n=>{q('.al-v[data-k="'+n[0]+'"]').textContent=s[n[0]];R.querySelector('.al-st[data-k="'+n[0]+'"] .al-minus').disabled=s[n[0]]<=0});
 q('.al-g').textContent=g;
 {const m=q('.tl-m'),dn=q('.tl-dn');m.style.left=AX(g)+'%';m.style.borderColor='var(--'+PT[p]+')';dn.style.left=AX(g0)+'%';dn.hidden=g===g0}
 const zb=q('.al-zb'),h=HR.find(x=>x>=g&&g>0);zb.replaceChildren(T(g===0?'zb0':!h?'zb3':h-g>=20?'zb':'zb-m'));
 if(h){const n=Math.floor((h-g)/20);zb.querySelector('b').textContent=h;zb.querySelector('i').textContent=h-g;const u=zb.querySelector('u');if(u)u.textContent=tv(n,'půllitr','půllitry','půllitrů')}
 q('.kr-big').replaceChildren(T('b'+p));
 const ch=q('.al-pasmo');ch.className='chip al-pasmo '+['ok','mild','warn','bad'][p];ch.replaceChildren(T('p'+p));
 const mr=q('.al-mrt');if(g>0){mr.replaceChildren(T('mrt'));mr.querySelector('b').textContent=Math.round((Math.pow(1.14,g/100)-1)*100)+' %'}else mr.replaceChildren(T('mrt0'));
 q('.ck-reset').hidden=N.every(n=>s[n[0]]===S0[n[0]])}
R.querySelectorAll('.al-st').forEach(st=>st.addEventListener('click',ev=>{const b=ev.target.closest('button');if(!b)return;const k=st.dataset.k,pl=b.classList.contains('al-plus');s[k]=Math.max(0,Math.min(40,s[k]+(pl?1:-1)));kresli()}));
q('.ck-reset').addEventListener('click',()=>{Object.assign(s,S0);kresli()});
kresli()})();
</script>"""

CSS_ALKOHOL = (
    ".al-st{display:flex;align-items:center;gap:8px}.al-st button{width:44px;height:44px;border-radius:50%;border:1px solid var(--line);background:var(--surface);color:var(--ink);font:inherit;font-size:1.25rem;cursor:pointer}"
    ".al-st button:hover:not(:disabled){background:var(--surface-2)}.al-st button:disabled{opacity:.4;cursor:default}.al-st button:focus-visible{outline:2px solid var(--ink);outline-offset:2px}"
    ".al-v{min-width:2ch;text-align:center;font-weight:600;font-size:1.25rem;font-variant-numeric:tabular-nums}.al-row .ck-l{display:flex;flex-direction:column;align-items:flex-start;gap:2px}.al-row{display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap}"
    ".al-zb{min-height:3em;margin:6px 0 0}.al-zb b,.al-zb i,.al-zb u{font-style:normal;text-decoration:none;font-weight:600}"
    ".al-sum{margin:8px 0 0;color:var(--ink-2)}.al-sum b{color:var(--ink);font-variant-numeric:tabular-nums}.al-mrt{margin:8px 0 0}.al-mrt b{font-variant-numeric:tabular-nums}"
)


def simulator_alkohol(odkazy, davky=None):
    """Panel Alkohol na stránce Co kdyby. davky = položka profilu `alkohol_davek_tydne` (standardní dávky po 10 g) nebo None.
    odkazy = HTML odkazy v pořadí ALKOHOL_ZDROJE. Výchozí: dávky z profilu (jako „jiné“ po 10 g), jinak nula."""
    dv = cislo_z((davky or {}).get("hodnota"))
    dv = int(round(dv)) if dv is not None and dv >= 0 else None
    napoje = [list(n) for n in ALKOHOL_NAPOJE]
    data_n = [[k, 0, g] for k, _, _, g in napoje] + ([["davka", min(40, dv), 10]] if dv is not None else [])
    data = json.dumps({"napoje": data_n})

    def stepper(k, n, popis, g, v0):
        return (f'<div class="ck-r"><div class="al-row"><div class="ck-l" style="margin:0"><span class="ck-lt">{n} týdně</span>'
                f'<span class="ck-h muted">{popis} ≈ {g} g alkoholu</span></div>'
                f'<div class="al-st" data-k="{k}" role="group" aria-label="{n} týdně"><button type="button" class="al-minus" aria-label="Méně – {n.lower()} týdně">−</button>'
                f'<span class="al-v" data-k="{k}" aria-live="polite">{v0}</span><button type="button" class="al-plus" aria-label="Víc – {n.lower()} týdně">+</button></div></div></div>')
    radky = "".join(stepper(k, n, p, g, 0) for k, n, p, g in napoje)
    if dv is not None:
        radky = stepper("davka", "Standardních dávek", "z vašich dat, 1 dávka", 10, min(40, dv)) + radky
    z_dat = f"<span>asi {dv} {'standardní dávka' if dv == 1 else 'standardní dávky' if 2 <= dv <= 4 else 'standardních dávek'} alkoholu týdně (1 dávka = 10 g)</span>." if dv is not None else ""
    chybi = "" if dv is not None else "kolik pijete – začíná se na nule. Řekněte Claudovi, kolik a čeho obvykle týdně vypijete."
    dlg = ('<dialog class="dlg" id="al-dlg" aria-labelledby="al-dlg-h" onclick="if(event.target===this)this.close()"><div class="dlg-in">'
           '<div class="dlg-hl"><div><h2 id="al-dlg-h">Jak simulátor funguje</h2><p class="small muted">Alkohol – kolik týdně a co to dělá s délkou života</p></div>'
           '' + DLG_X + '</div>'
           '<div class="ck-nav">'
           '<h3>Kolik je to gramů</h3><p>Gramy alkoholu = objem × procento alkoholu × 0,789 (hustota alkoholu). Půllitr piva s 5 % je asi 20 g, '
           'sklenka vína 2 dl s 12 % asi 19 g, panák 4 cl s 40 % asi 13 g. Standardní dávka v datech je 10 g.</p>'
           f'<h3>Co počítá</h3><p>Velká studie 600 tisíc lidí, kteří pijí, z 83 studií ({odkazy[0]}) porovnala délku života podle množství alkoholu. '
           'Proti lidem, kteří pili do 100 g týdně, měli ti s 100–200 g týdně ve 40 letech před sebou průměrně asi o půl roku kratší život, '
           's 200–350 g o 1–2 roky a nad 350 g o 4–5 let. Simulace ukazuje jen tato pásma, mezi nimi nic nedopočítává.</p>'
           '<h3>Mrtvice</h3><p>Ve stejné studii bylo s každými 100 g týdně navíc riziko mrtvice asi o 14 % vyšší, zhruba rovnoměrně. '
           'Procento se počítá proti lidem, kteří skoro nepijí.</p>'
           f'<h3>A malé množství?</h3><p>Bezpečné množství alkoholu podle WHO neexistuje (<a href="{ALKOHOL_WHO}" target="_blank" rel="noopener">WHO 2023</a>) – '
           'i malé množství zvyšuje riziko některých nádorů. Přehled 107 studií nenašel, že by malé pití (do zhruba jednoho piva denně) život prodlužovalo, '
           f'když se lidé, kteří pijí málo, porovnali s těmi, kdo nepili nikdy ({odkazy[1]}).</p>'
           '<h3>Je to odhad</h3><p>Jde o souvislosti ve skupinách lidí, ne o přesnou předpověď pro vás. Studie počítaly s tím, kolik lidé sami řekli, '
           'že pijí. Pokud chcete pít méně a nedaří se to, poradí praktický lékař nebo adiktologická ambulance; náhlé vysazení při velkém pití '
           'patří pod dohled lékaře.</p>'
           '</div></div></dialog>')
    tx = ('<div class="ck-tx" aria-hidden="true">'
          '<span data-k="b0">nejnižší pásmo</span><span data-k="b1">asi −6 měsíců</span><span data-k="b2">asi −1 až −2 roky</span><span data-k="b3">asi −4 až −5 let</span>'
          '<span data-k="p0">do 100 g týdně</span><span data-k="p1">100–200 g týdně</span><span data-k="p2">200–350 g týdně</span><span data-k="p3">nad 350 g týdně</span>'
          '<span data-k="mrt">Riziko mrtvice asi o <b></b> vyšší než u lidí, kteří skoro nepijí.</span>'
          '<span data-k="mrt0">Bez alkoholu – žádné riziko z pití.</span>'
          '<span data-k="zb0">Hranice pásem jsou 100, 200 a 350 g alkoholu týdně.</span>'
          '<span data-k="zb">Do další hranice (<b></b> g týdně) zbývá <i></i> g – asi <u></u> piva.</span>'
          '<span data-k="zb3">Nad nejvyšší hranicí 350 g týdně.</span><span data-k="zb-m">Do další hranice (<b></b> g týdně) zbývá <i></i> g – méně než půllitr piva.</span>'
          '</div>')
    return (f'<div class="panel" id="sim-alkohol"><div class="ph"><div><h2>Alkohol</h2></div>'
            '<div class="ck-akce"><button type="button" class="btn ghost sm ck-reset" hidden>Vrátit na výchozí</button>'
            f'<button type="button" class="btn ghost sm" aria-haspopup="dialog" onclick="document.getElementById(\'al-dlg\').showModal()">{ikona("help")}<span>Jak to funguje</span></button></div></div>'
            + puvod(z_dat, chybi)
            + '<div class="ck-grid"><div class="ck-lev"><div class="ck-vysl" aria-live="polite">'
            '<div class="ck-hl"><span class="ck-pop">Délka života (od 40 let)</span><span class="chip al-pasmo"></span></div>'
            '<span class="kr-big"></span><p class="small al-sum">Celkem <b class="al-g"></b> g alkoholu týdně – proti lidem, kteří pijí do 100 g týdně.</p>'
            # stupnice gramů týdně s pásmy 100 / 200 / 350 g (Wood 2018) – stejná jako u ostatních simulací
            + stupnice([(100, "ok"), (100, "mild"), (150, "warn"), (150, "bad")],
                       [(0, "0"), (20, "100"), (40, "200"), (70, "350"), (100, "500 g")], "al-sk")
            + ''
            '<p class="small al-zb"></p>'
            '<p class="small al-mrt"></p>'
            '<p class="ck-tip">Bezpečné množství alkoholu neexistuje – čím méně, tím lépe. Malé množství život neprodlužuje, '
            'ochranný účinek se v lepších studiích neprokázal.</p>'
            '</div></div>'
            '<div class="ck-ovl">' + radky + '</div></div>'
            + dlg + tx + mini_souhrn("sim-alkohol", "Délka života")
            + f'<script type="application/json" class="al-data">{data}</script>{JS_ALKOHOL}</div>')


# „Co kdyby“ – Slazené nápoje (ověřeno 2026-12-17, PubMed): cukr – cola 9,9 g / 100 ml (USDA FDC 174852) → plechovka 330 ml
# ≈ 33 g; pomerančový džus 8,8 g / 100 ml (FDC 169099) → sklenice 250 ml ≈ 22 g; energie z cukru 4 kcal/g. WHO 2015: volné
# cukry < 10 % energie (silné), ideálně < 5 % (≈ 25 g při 2 000 kcal; podmíněné); cukr z džusu je volný cukr.
# Jen limonáda (observační, na porci denně, RR^n): cukrovka 2. typu 1,13 po očištění o váhu (Imamura 2015, 26199070; bez
# očištění 1,18), KV nemoci 1,09 (Meng 2021, 34444794), váha +0,42 kg v kohortách, v RCT přidání +0,83 / odebrání −0,49 kg
# (Nguyen 2023, 36789935). Data hlavně 0–2 porce denně – nad 2 porce „mimo rozsah většiny studií“. Výměna 1 porce za vodu,
# čaj nebo kávu: cukrovka o 2–10 % nižší, náhrada sladidlem pokles nepřinesla (Drouin-Chartier 2019, 31582428); −0,49 kg
# za 4 roky (Pan 2013, 23318721). Džus a „light“ bez RR (data nejednoznačná; WHO NSS 2023 – podmíněně nedoporučuje sladidla
# ke kontrole váhy). Žádné osobní absolutní riziko, RR různých nemocí se nesčítají.
# Light místo limonády: −1,06 kg (síťová MA 17 RCT, McGlynn 2022, 35285920; střední jistota; light vs voda bez rozdílu;
# autoři s vazbami na sladidlový průmysl).
NAPOJE_ZDROJE = ["26199070", "34444794", "36789935", "31582428", "23318721", "35285920"]
NAPOJE_WHO_NSS = "https://www.who.int/publications/i/item/9789240073616"
NAPOJE_DRUHY = [{"k": "l", "n": "Limonáda, cola", "g": 33}, {"k": "d", "n": "Džus 100 %", "g": 22}, {"k": "s", "n": "„Light“", "g": 0}]

JS_NAPOJE = r"""<script>
(function(){
const R=document.getElementById('sim-napoje');if(!R)return;
const D=JSON.parse(R.querySelector('.sn-data').textContent),q=s=>R.querySelector(s),T=k=>{const e=R.querySelector('.ck-tx [data-k="'+k+'"]');return e?e.cloneNode(true):document.createElement('span')};
const el=q('#sn-p'),f=(x,d)=>x.toLocaleString(EVLOC,{minimumFractionDigits:d||0,maximumFractionDigits:d||0});
const S0={p:+el.value,d:0},s=Object.assign({},S0),MAX=D.lc*2,X=g=>Math.min(100,g/MAX*100);
const pr=r=>'+'+Math.round((r-1)*100)+' %',porce=n=>n===0?'porcí':'porce';   /* 0 porcí, 0,5 / 1 / 1,5 / 2 / 3 porce */
/* stupnice 0 až 2× limit WHO: pásma ideál / limit podle energie uživatele (D.ic / D.lc), značka = nastaveno, čárka = výchozí */
const g0=Math.round(S0.p*D.druhy[S0.d].g);
function sklenice(g){const m=q('.tl-m'),dn=q('.tl-dn');m.style.left=X(g)+'%';m.style.borderColor='var(--'+(g<=D.ic?'ok':g<=D.lc?'mild':'bad')+')';dn.style.left=X(g0)+'%';dn.hidden=g===g0}
function kresli(){
 s.p=+el.value;const n=s.p,dr=D.druhy[s.d],g=Math.round(n*dr.g),nt=f(n,n%1?1:0);
 el.style.setProperty('--p',(n/el.max*100)+'%');el.parentNode.style.setProperty('--f',n/el.max);
 R.querySelectorAll('.sn-pv').forEach(x=>x.textContent=nt);q('.sn-pj').textContent=porce(n);el.setAttribute('aria-valuetext',nt+' '+porce(n)+' denně');
 q('.kr-big').textContent=g+' g';q('.sn-kc').textContent=f(g*4);q('.sn-pl').textContent=Math.round(g/D.lc*100)+' %';sklenice(g);
 const ch=q('.sn-ch'),p=g===0?['ok','bez cukru']:g<=D.ic?['ok','do ideálu WHO']:g<=D.lc?['mild','v limitu WHO']:['bad','nad limitem WHO'];ch.className='chip sn-ch '+p[0];ch.textContent=p[1];
 const rr=dr.k==='l'&&n>0,tk=n===0?'0':dr.k;
 /* varianty textu leží přes sebe v mřížce – přepíná se jen viditelnost (výška stejná, nic neposkakuje); skryté nečte ani čtečka */
 q('.sn-rr').classList.toggle('off',!rr);R.querySelectorAll('.sn-t').forEach(p=>p.classList.toggle('off',rr||p.dataset.k!==tk));
 if(rr){q('.sn-dm').textContent=pr(Math.pow(1.13,n));q('.sn-kv').textContent=pr(Math.pow(1.09,n));q('.sn-kg').textContent='+'+f(.42*n,1)+' kg'}
 q('.sn-mimo').style.visibility=rr&&n>2?'':'hidden';
 R.querySelectorAll('.sn-tip p').forEach(p=>p.classList.toggle('off',p.dataset.k!==(dr.k==='s'?'s':'l')));
 R.querySelectorAll('.ck-seg').forEach(g=>g.querySelectorAll('button').forEach(bt=>bt.setAttribute('aria-pressed',String(+bt.dataset.v===s[g.dataset.k]))));
 q('.ck-reset').hidden=s.p===S0.p&&s.d===S0.d}
el.addEventListener('input',kresli);
R.querySelectorAll('.ck-seg').forEach(g=>g.addEventListener('click',ev=>{const b=ev.target.closest('button');if(!b)return;s[g.dataset.k]=+b.dataset.v;kresli()}));
q('.ck-reset').addEventListener('click',()=>{s.d=S0.d;el.value=S0.p;kresli()});
kresli()})();
</script>"""

CSS_NAPOJE = (
    ".sn-sum{margin:8px 0 0;color:var(--ink-2)}.sn-sum b{color:var(--ink);font-variant-numeric:tabular-nums}"
    ".sn-out{margin-top:16px;padding-top:12px;border-top:1px solid var(--line)}.sn-out p{margin:0}"
    ".sn-stack{display:grid}.sn-stack>*{grid-area:1/1}.sn-stack>.off{visibility:hidden}.sn-tip p{margin:0}"
    ".sn-rr ul{display:flex;flex-direction:column;gap:6px;margin:8px 0;padding:0;list-style:none}"
    ".sn-rr li{display:flex;align-items:baseline;justify-content:space-between;gap:12px;padding:6px 12px;border-radius:8px;background:var(--surface-2)}"
    ".sn-rr li b{font-variant-numeric:tabular-nums;white-space:nowrap}.sn-rr li small{display:block;color:var(--ink-2);font-size:.75rem}"
    ".sn-mimo{margin:4px 0 0;color:var(--warn);font-weight:600}"
    "#sim-napoje .tl-os span,#sim-alkohol .tl-os span{white-space:nowrap}#sim-napoje .tl-os span:last-child,#sim-alkohol .tl-os span:last-child{transform:translateX(-100%)}"
    "#sim-napoje .tl-os span:first-child,#sim-alkohol .tl-os span:first-child{transform:none}"
)


def simulator_napoje(odkazy, energie=(None, None)):
    """Panel Slazené nápoje na stránce Simulace. odkazy = HTML odkazy v pořadí NAPOJE_ZDROJE. energie = (kcal, odkud)
    z jidlo_energie – z ní limit volných cukrů WHO (10 % / 5 % energie; bez ní 2 000 kcal). Profil položku nemá → začíná na 0."""
    kcal, kcal_odkud = energie if isinstance(energie, tuple) else (None, None)
    E = kcal or 2000
    E_txt = f"{E:,}".replace(",", " ")
    lim_c, ide_c = round(E * 0.10 / 4), round(E * 0.05 / 4)
    data = json.dumps({"lc": lim_c, "ic": ide_c, "druhy": NAPOJE_DRUHY})
    z_dat = (f"<span>energie {E_txt} kcal denně ({'podle vašeho cíle' if kcal_odkud == 'plan' else 'odhad z postavy'})</span>."
             if kcal_odkud else "")
    chybi = "kolik slazených nápojů pijete – začíná se na nule. Posuňte posuvník podle sebe."
    w = lambda u, t: f'<a href="{u}" target="_blank" rel="noopener">{t}</a>'

    def seg(k, moznosti, vych):
        return (f'<div class="ck-seg" data-k="{k}" role="group" aria-label="Druh nápoje">'
                + "".join(f'<button type="button" data-v="{i}" aria-pressed="{"true" if i == vych else "false"}">{t}</button>' for i, t in enumerate(moznosti))
                + '</div>')
    dlg = ('<dialog class="dlg" id="sn-dlg" aria-labelledby="sn-dlg-h" onclick="if(event.target===this)this.close()"><div class="dlg-in">'
           '<div class="dlg-hl"><div><h2 id="sn-dlg-h">Jak simulátor funguje</h2><p class="small muted">Slazené nápoje – cukr a co o nich říkají studie</p></div>'
           '' + DLG_X + '</div>'
           '<div class="ck-nav">'
           '<h3>Co zadáváte</h3><p>Kolik slazených nápojů (limonáda, cola, energetický nápoj, slazený čaj) vypijete za den. Jedna porce je sklenice '
           'nebo plechovka (250–330 ml) a obsahuje asi 25–35 g cukru. Simulace počítá plechovku limonády 330 ml s asi 33 g cukru a sklenici '
           'džusu 250 ml s asi 22 g (podle databáze USDA; recepty se mezi zeměmi a značkami liší). Kalorie jsou jen z cukru – 4 kcal na gram.</p>'
           f'<h3>Kolik je to cukru</h3><p>WHO radí, aby volné cukry tvořily méně než 10 % energie, ideálně méně než 5 % ({w(JIDLO_WHO["cukry"], "WHO 2015")}). '
           f'Při {E_txt} kcal denně je to méně než {lim_c} g, ideálně do {ide_c} g. '
           + ('Počítá se s energií pro váš cíl ve stravě. ' if kcal_odkud == "plan" else
              'Energie je odhad podle vaší postavy (stejně jako v simulaci Jídlo). ' if kcal_odkud == "odhad" else
              'Počítá se s 2 000 kcal jako v příkladech WHO. ')
           + 'Jedna plechovka limonády tak sama přesáhne ideál.</p>'
           f'<h3>Co říkají studie</h3><p>Velké dlouhodobé studie ukazují souvislost: každá porce slazeného nápoje denně souvisela asi s o 13 % vyšším rizikem '
           f'cukrovky 2. typu ({odkazy[0]}) a asi o 9 % vyšším rizikem nemocí srdce a cév ({odkazy[1]}). Lidé, kteří pili o porci denně víc, '
           f'přibrali v průměru asi o 0,42 kg víc; u váhy to potvrzují i pokusy, kde přidání slazených nápojů váhu zvýšilo a jejich vynechání snížilo ({odkazy[2]}). '
           'Simulace pro víc porcí násobí riziko porci po porci. Studie většinou sledovaly nejvýš 2 porce denně – nad tím jde o hrubý odhad.</p>'
           '<h3>Proč „může být i vyšší“</h3><p>Čísla u cukrovky a srdce jsou očištěná o vliv váhy. Ukazují tedy riziko nad rámec přibírání – '
           'skutečný dopad může být i o něco vyšší (u cukrovky bez očištění asi 18 % na porci). Rizika různých nemocí se nesčítají.</p>'
           f'<h3>Výměna</h3><p>Když lidé nahradili jednu porci denně vodou, čajem nebo kávou, mělo to souvislost s o 2–10 % nižším rizikem cukrovky; '
           f'náhrada nápojem se sladidlem tento pokles nepřinesla ({odkazy[3]}). Výměna za sklenici vody souvisela s asi o 0,49 kg menším přibráním za 4 roky ({odkazy[4]}).</p>'
           f'<h3>Džus a „light“ nápoje</h3><p>Ovocný džus má podobně cukru a podle WHO se počítá do volných cukrů; celé ovoce je lepší. Rizika nemocí u džusu '
           f'studie neukazují jednoznačně, proto je simulace nepočítá. Když lidé nahradili slazené nápoje „light“ nápoji, vážili v pokusech v průměru asi o 1 kg méně; '
           f'proti vodě rozdíl nebyl ({odkazy[5]}; část autorů má vazby na výrobce sladidel). WHO sladidla jako cestu k hubnutí nedoporučuje, protože dlouhodobě '
           f'tělesný tuk nesnižují ({w(NAPOJE_WHO_NSS, "WHO 2023")}); jestli škodí, je zatím nejisté. „Light“ je tedy rozumný přechod, '
           'nejlepší výměna je voda, neslazený čaj nebo káva.</p>'
           '<h3>Je to odhad</h3><p>Jde o souvislosti ve skupinách lidí, ne o vaše osobní riziko a ne o důkaz příčiny. Kdo pije méně slazených nápojů, '
           'žije často i jinak zdravěji.</p>'
           + RR_DLG + '</div></div></dialog>')
    return (f'<div class="panel" id="sim-napoje"><div class="ph"><div><h2>Slazené nápoje</h2></div>'
            '<div class="ck-akce"><button type="button" class="btn ghost sm ck-reset" hidden>Vrátit na výchozí</button>'
            f'<button type="button" class="btn ghost sm" aria-haspopup="dialog" onclick="document.getElementById(\'sn-dlg\').showModal()">{ikona("help")}<span>Jak to funguje</span></button></div></div>'
            + puvod(z_dat, chybi)
            + '<div class="ck-grid"><div class="ck-lev"><div class="ck-vysl" aria-live="polite">'
            '<div class="ck-hl"><span class="ck-pop">Cukr z nápojů denně</span><span class="chip sn-ch"></span></div>'
            '<span class="kr-big"></span>'
            f'<p class="small sn-sum">Asi <b class="sn-kc"></b> kcal – <b class="sn-pl"></b> z limitu WHO (méně než {lim_c} g denně, ideálně do {ide_c} g).</p>'
            # stupnice WHO (ideál / limit podle energie) – stejná jako u ostatních simulací
            + stupnice([(ide_c, "ok"), (lim_c - ide_c, "mild"), (lim_c, "bad")],
                       [(0, "0"), (ide_c / lim_c * 50, f"ideál {ide_c} g"), (50, f"limit {lim_c} g"), (100, f"{2 * lim_c} g")], "sn-sk")
            + ''
            '<div class="sn-out"><div class="sn-stack"><div class="sn-rr off"><p class="small">Ve velkých studiích to souvisí s vyšším rizikem než u lidí, kteří slazené nápoje nepijí:</p><ul>'
            '<li><span>Cukrovka 2. typu</span><b class="sn-dm"></b></li>'
            '<li><span>Nemoci srdce a cév</span><b class="sn-kv"></b></li>'
            '<li><span>Váha<small>v dlouhodobých studiích; potvrzují to i pokusy</small></span><b class="sn-kg"></b></li></ul>'
            '<p class="small muted">Čísla jsou očištěná o vliv váhy – skutečný dopad může být i o něco vyšší. Rizika se nesčítají.</p></div>'
            # všechny varianty textu leží v jedné buňce mřížky přes sebe (jen viditelnost) – výška se nemění, posuvník na mobilu neuteče
            '<p class="small sn-t off" data-k="0">Bez slazených nápojů – z pití žádný cukr. Posuňte posuvník podle toho, kolik obvykle vypijete.</p>'
            '<p class="small sn-t off" data-k="d">Cukr z džusu se podle WHO počítá do volných cukrů, i když je džus 100 %. Celé ovoce je lepší – má vlákninu a víc zasytí. '
            'Rizika nemocí u džusu studie neukazují jednoznačně, simulace je proto nepočítá.</p>'
            '<p class="small sn-t off" data-k="s">„Light“ místo limonády ušetří cukr i kalorie – v pokusech lidé, kteří tak limonády vyměnili, vážili v průměru asi o 1 kg méně. '
            'WHO ale sladidla jako cestu k hubnutí nedoporučuje. Berte light jako přechod; cílem je voda, neslazený čaj nebo káva. Rizika nemocí simulace nepočítá.</p></div>'
            '<p class="small sn-mimo" style="visibility:hidden">Víc než 2 porce denně: mimo rozsah většiny studií, berte to jen jako hrubý odhad.</p></div>'
            + RR_POZN
            + '<div class="ck-tip sn-stack sn-tip"><p class="off" data-k="l">Výměna jedné porce denně za vodu, neslazený čaj nebo kávu souvisela s o 2–10 % nižším rizikem cukrovky '
            'a s asi o 0,49 kg menším přibráním za 4 roky.</p>'
            '<p class="off" data-k="s">Nejlepší náhradou je voda, neslazený čaj nebo káva. Náhrada slazeného nápoje „light“ nápojem pokles rizika cukrovky ve studii nepřinesla.</p></div>'
            '</div></div>'
            '<div class="ck-ovl">'
            '<div class="ck-r"><div class="ck-l"><label for="sn-p">Slazené nápoje denně</label><span class="ck-h"><b class="sn-pv"></b> <span class="sn-pj"></span></span></div>'
            '<div class="ck-sw"><input class="ck-s" type="range" id="sn-p" min="0" max="3" step="0.5" value="0"></div>'
            '<p class="small muted" style="margin:4px 0 0">1 porce = plechovka nebo sklenice (250–330 ml)</p></div>'
            f'<div class="ck-r"><div class="ck-l"><span class="ck-lt">Druh nápoje</span></div>{seg("d", [d["n"] for d in NAPOJE_DRUHY], 0)}</div>'
            '<p class="ck-tip">Žádný nápoj není zakázaný. Záleží na tom, co pijete většinou – k žízni je nejlepší voda.</p>'
            '</div></div>'
            + dlg
            + mini_souhrn("sim-napoje", "Cukr z nápojů")
            + f'<script type="application/json" class="sn-data">{data}</script>{JS_NAPOJE}</div>')


# „Co kdyby“ – Posilování (ověřeno 2026-12-17, PubMed + plné texty na PMC):
# Momma 2022 (PMID 35228201, Br J Sports Med, 16 kohort): nelineární dávka–odpověď, Obrázek 4 – minimum úmrtnosti 0,83
# při 40 min týdně, KVO 0,82 při 60, rakovina 0,91 při 30, zpět na 1,00 kolem 130–140 min; cukrovka tvar L (0,83 při 60).
# Mezilehlé body odečtené z obrázku (±0,02). Nad 130 min jsou data nejasná – nic se nekreslí ani nepočítá (ne „škodí“).
# Kombinace s vytrvalostním pohybem (Obrázek 5, 3 studie, proti „ani jedno“): jen vytrvalostní 0,75, jen posilování 0,82,
# obojí 0,60. Jistota GRADE velmi nízká (cukrovka nízká); jen souvislost. Kontrola: Shailendra 2022 (35599175) 0,85,
# maximum 0,74 kolem 60 min; Shailendra 2024 (38831478) – u starších bez vytrvalostního pohybu souvislost nebyla.
# WHO 2020 (33239350): všechny hlavní svalové skupiny aspoň 2 dny týdně; důkaz, že víc pomáhá víc, nenašla.
# Absolutní riziko studie pro jednotlivce neuvádí – simulace ho neukazuje.
POSIL_BODY = [[0, 1, 1, 1, 1], [10, .93, .95, .97, .96], [20, .88, .90, .94, .92], [30, .85, .86, .91, .89], [40, .83, .84, .91, .87],
              [60, .84, .82, .92, .83], [90, .86, .87, .93, .82], [120, .94, .96, .97, .81], [130, .97, 1.0, 1.0, .80],
              [140, 1.0, 1.03, 1.01, .80], [150, 1.03, 1.06, 1.03, .79]]   # minuty týdně → RR úmrtí, KVO, rakovina, cukrovka
POSIL_NEJASNE = 130
POSIL_KOMB = {"": 1.0, "a": 0.75, "p": 0.82, "ap": 0.60}
POSIL_ZDROJE = ["35228201", "33239350", "35599175", "38831478"]

JS_POSIL = r"""<script>
(function(){
const R=document.getElementById('sim-posilovani');if(!R)return;
const D=JSON.parse(R.querySelector('.po-data').textContent),q=s=>R.querySelector(s),T=k=>{const e=R.querySelector('.ck-tx [data-k="'+k+'"]');return e?e.cloneNode(true):document.createElement('span')},tx=k=>T(k).textContent;
const B=D.body,NEJ=D.nej,MAX=150,K=D.komb;
/* lineárně mezi body odečtenými z Momma 2022, Obr. 4; j = 1 úmrtí, 2 srdce a cévy, 3 rakovina, 4 cukrovka */
const rr=(m,j)=>{for(let i=1;i<B.length;i++)if(m<=B[i][0]){const a=B[i-1],b=B[i];return a[j]+(b[j]-a[j])*(m-a[0])/(b[0]-a[0])}return B[B.length-1][j]};
const pc=v=>Math.round((1-v)*100),fm=p=>p>0?'−'+p+' %':p<0?'+'+(-p)+' %':'0 %';
const H=170,x0=10,y0=8,y1=H-26,LO=.78,HI=1.04,svg=q('.kr-graf svg');let W=320,x1=W-8;
const X=m=>x0+(x1-x0)*m/MAX,Y=v=>y0+(y1-y0)*(HI-v)/(HI-LO);
function graf(){W=Math.round(svg.parentNode.clientWidth)||320;x1=W-8;svg.setAttribute('viewBox','0 0 '+W+' '+H);svg.setAttribute('height',H);
 let g='<rect class="po-nej" x="'+X(NEJ)+'" y="'+y0+'" width="'+(X(MAX)-X(NEJ))+'" height="'+(y1-y0)+'"/>'
  +'<text class="kr-osa" x="'+((X(NEJ)+X(MAX))/2)+'" y="'+(y0+16)+'" text-anchor="middle">'+tx('nej')+'</text>'
  +'<line class="kr-mriz" x1="'+x0+'" x2="'+x1+'" y1="'+y1+'" y2="'+y1+'"/>'
  +'<line class="po-ref" x1="'+x0+'" x2="'+X(NEJ)+'" y1="'+Y(1)+'" y2="'+Y(1)+'"/><text class="kr-osa" x="'+(x0+2)+'" y="'+(Y(1)-6)+'">'+tx('ref')+'</text>';
 (W<480?[0,30,60,90,150]:[0,30,60,90,120,150]).forEach(m=>{g+='<text class="kr-osa" x="'+X(m)+'" y="'+(H-8)+'" text-anchor="'+(m===0?'start':m===MAX?'end':'middle')+'">'+m+(m===MAX?' min':'')+'</text>'});
 const pts=[];for(let m=0;m<=NEJ;m+=2)pts.push(X(m)+','+Y(rr(m,1)));
 g+='<polygon class="kr-plocha" points="'+pts.join(' ')+' '+X(NEJ)+','+Y(1)+'"/><polyline class="kr-cara" points="'+pts.join(' ')+'"/><circle class="kr-bod" r="7"/>';
 svg.innerHTML=g}
graf();
const el=q('#po-m'),m0=+el.value,a0=D.aer;let aer=a0;el.parentNode.style.setProperty('--d',m0/MAX);
const seg=R.querySelectorAll('.po-aer button');
function kresli(){const m=+el.value,nej=m>NEJ,v=rr(m,1),p=pc(v);
 el.style.setProperty('--p',(m/MAX*100)+'%');el.parentNode.style.setProperty('--f',m/MAX);
 q('.po-kv').textContent=m;el.setAttribute('aria-valuetext',m+' '+tx('mt'));
 const bod=svg.querySelector('.kr-bod');bod.setAttribute('cx',X(Math.min(m,NEJ)));bod.setAttribute('cy',Y(rr(Math.min(m,NEJ),1)));bod.style.visibility=nej?'hidden':'';
 q('.kr-big').textContent=nej?tx('nejasne'):fm(p);
 const vt=T(m===0?'v0':nej?'vnej':'v');vt.querySelectorAll('[data-v=m]').forEach(b=>b.textContent=m);vt.querySelectorAll('[data-v=p]').forEach(b=>b.textContent=p+' %');q('.po-veta').replaceChildren(vt);
 R.querySelectorAll('.po-r li').forEach(li=>{const j=+li.dataset.j,b=li.querySelector('b'),ne=nej&&j<4,pp=pc(rr(m,j));
  b.textContent=m===0?'–':ne?tx('nejasne'):fm(pp);li.classList.toggle('on',m>0&&!ne&&pp>0)});
 seg.forEach(b=>b.setAttribute('aria-pressed',String((b.dataset.v==='1')===aer)));
 const k=(aer?'a':'')+(m>0?'p':'');
 /* čtyři pole (vytrvalostní pohyb × posilování, POSIL_KOMB): pruh = pokles rizika úmrtí, „vy“ = skupina podle pák */
 R.querySelectorAll('.po4 button').forEach(b=>{const on=b.dataset.k===k;b.classList.toggle('vy',on);b.setAttribute('aria-pressed',String(on));b.querySelector('.po4-vy').textContent=on?tx('vy4'):''});
 q('.po-bez').hidden=!(m>0&&!aer);
 q('.ck-reset').hidden=m===m0&&aer===a0}
el.addEventListener('input',kresli);
seg.forEach(b=>b.addEventListener('click',()=>{aer=b.dataset.v==='1';kresli()}));
q('.ck-reset').addEventListener('click',()=>{el.value=m0;aer=a0;kresli()});
/* klepnutí na pole nastaví páky: vytrvalostní pohyb Ano/Ne, posilování 0 nebo (když je 0) výchozí minuty, jinak 40 min (nejnižší bod křivky) */
q('.po4').addEventListener('click',ev=>{const b=ev.target.closest('button');if(!b)return;const x=b.dataset.k;aer=x.includes('a');
 if(!x.includes('p'))el.value=0;else if(+el.value===0)el.value=m0||40;kresli()});
if(window.ResizeObserver){let w0=0;new ResizeObserver(()=>{const w=Math.round(svg.parentNode.clientWidth);if(w&&w!==w0){w0=w;graf();kresli()}}).observe(svg.parentNode)}
kresli()})();
</script>"""

CSS_POSIL = (
    ".po-nej{fill:var(--line);opacity:.55}.po-ref{stroke:var(--ink-2);stroke-width:1;stroke-dasharray:4 4}"
    ".po-r{margin-top:16px}.po-komb{margin-top:4px}.po-komb tr.vy td{background:var(--accent-soft);font-weight:600}.po-komb td:nth-child(2){text-align:right;white-space:nowrap;font-variant-numeric:tabular-nums}"
    ".po-vy{font-weight:600;color:var(--ink)}.po-bez{margin:8px 0 0}.po-jist{margin:4px 0 0}"
    ".po4{display:grid;grid-template-columns:auto minmax(0,1fr) minmax(0,1fr);gap:6px}.po4-h{align-self:end;text-align:center;font-size:.75rem;color:var(--ink-2)}"
    ".po4-r{display:flex;align-items:center;max-width:88px;font-size:.75rem;color:var(--ink-2)}"
    ".po4 button{position:relative;display:flex;flex-direction:column;justify-content:space-between;gap:6px;min-height:84px;padding:8px 10px;border:1px solid var(--line);border-radius:12px;background:var(--surface);color:var(--ink);font:inherit;text-align:left;cursor:pointer}"
    ".po4 button:hover{background:var(--surface-2)}.po4 button:focus-visible{outline:2px solid var(--ink);outline-offset:2px}"
    ".po4 button.vy{background:var(--accent-soft);box-shadow:inset 0 0 0 2px var(--accent)}.po4-v{font-size:1.25rem;font-variant-numeric:tabular-nums}"
    ".po4-b{height:8px;border-radius:99px;background:var(--line);overflow:hidden}.po4-b i{display:block;height:100%;border-radius:99px;background:var(--ok)}"
    ".po4-vy{position:absolute;top:6px;right:8px;font-size:.75rem;font-weight:700}"
)


def simulator_posilovani(odkazy, minuty=None, posiluje=None, aerobni=None):
    """Panel Posilování na stránce Simulace. odkazy = HTML odkazy v pořadí POSIL_ZDROJE.
    minuty = profil posilovani_min_tydne (číslo) nebo None; posiluje = True/False z jiných dat (jídelníček, popis pohybu)
    nebo None; aerobni = True/False (svižný pohyb aspoň 150 min týdně) nebo None. Výchozí: minuty z dat, jinak 0."""
    m0 = int(round(max(0, min(150, minuty)) / 10) * 10) if isinstance(minuty, (int, float)) and not isinstance(minuty, bool) else None
    if m0 is not None:
        z_dat, chybi = f"<span>asi {m0} minut posilování týdně</span>.", ""
    elif posiluje is False:
        z_dat, chybi = "<span>bez posilování</span> – začíná se na nule.", ""
    elif posiluje:
        z_dat, chybi = "", "kolik minut týdně posilujete – začíná se na nule. Řekněte to Claudovi."
    else:
        z_dat, chybi = "", "jestli posilujete – začíná se na nule. Řekněte Claudovi, kolik minut týdně posilujete."
    if aerobni is not None:
        z_dat = (z_dat + " " if z_dat else "") + (f"<span>{'S' if z_dat else 's'}vižný pohyb {'aspoň' if aerobni else 'méně než'} 150 minut týdně</span>.")   # nová věta = velké písmeno
    data = json.dumps({"body": POSIL_BODY, "nej": POSIL_NEJASNE, "komb": POSIL_KOMB, "aer": bool(aerobni)})
    pr = lambda v: f"−{round((1 - v) * 100)} %" if v < 1 else "0 %"
    # čtyři pole místo tabulky: řádky = vytrvalostní pohyb, sloupce = posilování; pruh = pokles rizika (max. 40 % = obojí)
    def pole(k, n):
        p = round((1 - POSIL_KOMB[k]) * 100)
        return (f'<button type="button" data-k="{k}" aria-pressed="false" aria-label="{n}: riziko úmrtí {pr(POSIL_KOMB[k]) if p else "srovnávací skupina"}">'
                f'<span class="small">{n}</span><b class="po4-v">{pr(POSIL_KOMB[k])}</b>'
                f'<span class="po4-b" aria-hidden="true"><i style="width:{p / 40 * 100:.0f}%"></i></span><span class="po4-vy" aria-hidden="true"></span></button>')
    komb = ('<div class="po4"><span></span><span class="po4-h">bez posilování</span><span class="po4-h">s posilováním</span>'
            '<span class="po4-r">bez vytrvalostního pohybu</span>' + pole("", "ani jedno") + pole("p", "jen posilování")
            + '<span class="po4-r">vytrvalostní pohyb 150+ min týdně</span>' + pole("a", "jen vytrvalostní pohyb") + pole("ap", "obojí") + '</div>')
    seg = ('<div class="ck-seg po-aer" role="group" aria-labelledby="po-aer-l">'
           + "".join(f'<button type="button" data-v="{v}" aria-pressed="{"true" if (v == "1") == bool(aerobni) else "false"}">{t}</button>' for v, t in (("0", "Ne"), ("1", "Ano")))
           + '</div>')
    dlg = ('<dialog class="dlg" id="po-dlg" aria-labelledby="po-dlg-h" onclick="if(event.target===this)this.close()"><div class="dlg-in">'
           '<div class="dlg-hl"><div><h2 id="po-dlg-h">Jak simulátor funguje</h2><p class="small muted">Posilování – kolik minut týdně a co ukazují studie</p></div>'
           '' + DLG_X + '</div>'
           '<div class="ck-nav">'
           f'<h3>Co počítá</h3><p>Křivka ukazuje, jak se lišilo riziko úmrtí, nemocí srdce a cév, rakoviny a cukrovky u lidí s různým množstvím '
           f'posilování v 16 velkých studiích (souhrn {odkazy[0]}). Nejnižší riziko měli lidé s asi 30–60 minutami týdně – asi o 10–20 % nižší '
           'než lidé, kteří neposilovali. Přesná čísla souhrn uvádí jen pro nejnižší bod křivky (úmrtí 0,83 při 40 minutách, srdce a cévy 0,82 '
           'při 60, rakovina 0,91 při 30, cukrovka 0,83 při 60); ostatní body jsou odečtené z obrázku ve studii, s přesností asi ±2 %.</p>'
           '<h3>Nad 130 minut</h3><p>Nad zhruba 130–140 minut týdně jsou data nejasná – studie tu měly málo lidí a autoři sami píšou, že výsledek '
           'je nejistý. Neznamená to, že víc posilování škodí; simulace tam proto nic nepočítá. U cukrovky riziko s dalšími minutami dál mírně klesalo.</p>'
           f'<h3>S vytrvalostním pohybem</h3><p>Tři ze studií porovnaly lidi podle obojího zároveň. Proti lidem, kteří nedělali ani jedno, měli lidé '
           'jen s vytrvalostním pohybem asi o 25 % nižší riziko úmrtí, jen s posilováním asi o 18 % a s obojím asi o 40 %. Skupiny se ve studiích '
           'lišily (třeba vytrvalostní pohyb aspoň 150 minut týdně, posilování aspoň 2× týdně); čísla nejsou součet dvou účinků. Ve velké studii '
           f'starších lidí ({odkazy[3]}) se u těch, kdo neměli žádný vytrvalostní pohyb, souvislost s posilováním neukázala – posilování vytrvalostní '
           'pohyb nenahradí.</p>'
           f'<h3>Jak jisté to je</h3><p>Jistota je velmi nízká (u cukrovky nízká). Jde o pozorování, ne pokus: ukazuje souvislost, ne jistý účinek. '
           'Kdo posiluje, bývá i jinak zdravější, a nemocní lidé posilují méně. Posilování lidé sami popsali v dotazníku, většinou jednou na začátku. '
           f'Jiný souhrn ({odkazy[2]}) našel u úmrtí stejné snížení o 15 % pro jakékoli posilování proti žádnému; nejnižší bod křivky měl kolem '
           '60 minut týdně, ale hlubší (asi −26 %).</p>'
           f'<h3>Co doporučuje WHO</h3><p>Posilovat všechny hlavní svalové skupiny aspoň 2 dny v týdnu, k tomu 150–300 minut středně intenzivního '
           f'vytrvalostního pohybu ({odkazy[1]}). Že by víc posilování pomáhalo víc, WHO nenašla. Hlavní přínosy posilování – síla, kosti, '
           'soběstačnost a méně pádů – simulace v číslech neukazuje. Studie měřily minuty, ne dny: 2× týdně 20–30 minut je asi 40–60 minut – '
           'to je jen pro představu.</p>'
           '<h3>Jaké cviky</h3><p>Do studií patřilo posilování ve fitku, se zátěží i cviky s vlastní vahou (třeba kliky, dřepy). Těžká práce '
           'nebo nošení břemen ne. Jestli stačí posilovat jen část těla (třeba jen nohy), studie neřeší. Bolí-li vás klouby nebo zápěstí, '
           'vhodné cviky proberte s fyzioterapeutem nebo lékařem.</p>'
           + RR_DLG + '</div></div></dialog>')
    tx = ('<div class="ck-tx" aria-hidden="true">'
          '<span data-k="nej">nejasné</span><span data-k="ref">bez posilování</span><span data-k="nejasne">nejasné</span>'
          '<span data-k="mt">minut týdně</span><span data-k="vy">← vy</span><span data-k="vy4">vy</span>'
          '<span data-k="v0">Bez posilování – s touto skupinou se ostatní porovnávají.</span>'
          '<span data-k="v">Lidé, kteří posilovali asi <b data-v="m"></b> minut týdně, měli ve studiích riziko úmrtí asi o <b data-v="p"></b> nižší '
          'než lidé, kteří neposilovali. Je to souvislost, ne důkaz.</span>'
          '<span data-k="vnej">Nad 130 minut týdně jsou data nejasná – studie tu měly málo lidí. Neznamená to, že víc posilování škodí.</span>'
          '</div>')
    radky = "".join(f'<li data-j="{j}">{CIP_IKONY}<span>{n}</span><b></b></li>'
                    for j, n in ((2, "Nemoci srdce a cév"), (3, "Rakovina"), (4, "Cukrovka (nový výskyt)")))
    return (f'<div class="panel" id="sim-posilovani"><div class="ph"><div><h2>Posilování</h2></div>'
            '<div class="ck-akce"><button type="button" class="btn ghost sm ck-reset" hidden>Vrátit na výchozí</button>'
            f'<button type="button" class="btn ghost sm" aria-haspopup="dialog" onclick="document.getElementById(\'po-dlg\').showModal()">{ikona("help")}<span>Jak to funguje</span></button></div></div>'
            + puvod(z_dat, chybi)
            + '<div class="ck-grid"><div class="ck-lev"><div class="ck-vysl" aria-live="polite">'
            f'<div class="ck-hl"><span class="ck-pop">Riziko úmrtí</span>{chip("velmi nízká jistota", "neutral")}</div>'
            '<span class="kr-big"></span><p class="ck-veta po-veta"></p>'
            '<div class="kr-graf"><svg viewBox="0 0 320 170" height="170" aria-hidden="true"></svg></div>'
            '<div class="po-r"><span class="ck-lt">Další nemoci</span><ul class="kr-odem">' + radky + '</ul>'
            '<p class="small muted po-jist">Proti lidem, kteří neposilovali. Jistota velmi nízká, u cukrovky nízká.</p></div>'
            + RR_POZN + '</div></div>'
            '<div class="ck-ovl"><div class="ck-r"><label for="po-m" class="kr-lb">Posilování – minut týdně</label>'
            f'<div class="ck-sw kr-sw"><span class="kr-bub" aria-hidden="true"><b class="po-kv"></b> min týdně</span>'
            f'<input class="ck-s" type="range" id="po-m" min="0" max="150" step="10" value="{m0 or 0}"><span class="ck-dnes">{"vaše data" if m0 is not None else "výchozí"}</span></div></div>'
            '<div class="ck-r"><span class="ck-lt" id="po-aer-l">K tomu vytrvalostní pohyb aspoň 150 minut týdně</span>' + seg + '</div>'
            '<div class="ck-pri"><span class="ck-lt">Spolu s vytrvalostním pohybem</span>'
            '<p class="small muted" style="margin:4px 0 8px">Riziko úmrtí proti lidem, kteří nedělali ani jedno. Čísla nejsou součet dvou účinků; jistota velmi nízká. Klepnutím na pole nastavíte páky.</p>'
            + komb +
            '<p class="small po-bez" hidden>Ve velké studii starších lidí se u těch bez vytrvalostního pohybu souvislost s posilováním neukázala – posilování ho nenahradí.</p></div>'
            '<p class="ck-tip">WHO doporučuje posilovat všechny hlavní svalové skupiny aspoň 2 dny v týdnu, nejlépe spolu s vytrvalostním pohybem. '
            'Počítají se i cviky s vlastní vahou.</p>'
            f'<p class="small ck-lekar">{chip(DRUH["lekar"][0], DRUH["lekar"][1])} Bolí-li vás klouby nebo zápěstí, vhodné cviky proberte s fyzioterapeutem nebo lékařem.</p>'
            '</div></div>'
            + dlg + tx + mini_souhrn("sim-posilovani", "Riziko úmrtí")
            + f'<script type="application/json" class="po-data">{data}</script>{JS_POSIL}</div>')


# Jídelníček – kolik jíst a rozpad na bílkoviny, tuky a sacharidy (ověřeno 2026-12-17):
# klidová spotřeba Mifflin–St Jeor (PMID 2305711: muži 10×kg + 6,25×cm − 5×věk + 5, ženy … − 161); aktivita PAL
# FAO/WHO/UNU 2001 (sedavá/lehká 1,40–1,69, aktivní 1,70–1,99, velmi aktivní 2,00–2,40 → středy 1,55 / 1,85 / 2,2);
# hubnutí −600 kcal denně, asi 0,5–1 kg týdně (NHS); tělo se přizpůsobí, hubnutí se zpomaluje (Hall 2011, PMID 21872751);
# nabírání +10 % (Iraki 2019, PMID 31247944: přebytek 10–20 %, slabé důkazy, posilující). Bílkoviny 0,83 g/kg (EFSA 2012),
# od 65 let 1,0 (PROT-AGE, PMID 23867520), při hubnutí 1,2 (Krieger 2006, PMID 16469983: nad 1,05 g/kg víc zachovaných svalů),
# při posilování 1,6 (Morton 2018, PMID 28698222: zlom 1,62, CI 1,03–2,20); při BMI nad 30 z váhy při BMI 30 (Weijs 2024 –
# názor odborníka, ne pravidlo). Tuky 27 % energie (EFSA 20–35 % ∩ WHO 2023 ≤ 30 %), sacharidy zbytek (EFSA 45–60 %),
# vláknina aspoň 25 g (EFSA 2010).
MAKRA_ZDROJE = ["2305711", "21872751", "16469983", "28698222", "31247944", "23867520"]
MAKRA_NAZVY = ["Mifflin 1990", "Hall 2011", "Krieger 2006", "Morton 2018", "Iraki 2019", "Bauer 2013"]
MAKRA_WEB = {"fao": "https://www.fao.org/4/y5686e/y5686e07.htm", "efsa": "https://www.efsa.europa.eu/en/press/news/nda100326",
             "efsa_b": "https://www.efsa.europa.eu/en/press/news/120209",
             "who": "https://www.who.int/news/item/17-07-2023-who-updates-guidelines-on-fats-and-carbohydrates",
             "nhs": "https://www.nhs.uk/better-health/lose-weight/calorie-counting/"}

JS_MAKRA = r"""<script>
(function(){
const R=document.getElementById('mk-kalk');if(!R)return;
const D=JSON.parse(R.querySelector('.mk-data').textContent),q=s=>R.querySelector(s),s=Object.assign({cil:'u',akt:0,pos:0},D.s0||{});
const PAL=[1.55,1.85,2.2],L=EVLOC,c=x=>Math.round(x).toLocaleString(L),r50=x=>Math.round(x/50)*50;
const bmr=10*D.kg+6.25*D.cm-5*D.vek+(D.muz?5:-161),bmi=D.kg/Math.pow(D.cm/100,2),kgB=bmi>30?30*Math.pow(D.cm/100,2):D.kg;
function kresli(){
 const tdee=bmr*PAL[s.akt],kcal=r50(s.cil==='z'?tdee-600:s.cil==='p'?tdee*1.1:tdee);
 let gkg=D.vek>=65?1.0:.83,proc='doporučení pro dospělé';if(D.vek>=65)proc='doporučení od 65 let';
 if(!D.ledviny){if(s.cil==='z'&&gkg<1.2){gkg=1.2;proc='při hubnutí pomáhá udržet svaly'}if(s.pos){gkg=1.6;proc='při posilování'}}
 /* sacharidy jako zbytek; vyšlo by jich nad 60 % (udržet / přibrat, vysoká aktivita): přebytek nejdřív do tuků (do 30 %,
    s nemocí ledvin do 35 % – bílkoviny se nezvyšují), pak do bílkovin (nejvýš 1,6 g/kg jako při posilování) */
 let B=gkg*kgB,pB=4*B/kcal*100,pT=27,pS=100-pB-pT,vic=false;
 if(pS>60){const dT=Math.min(pS-60,(D.ledviny?35:30)-pT);pT+=dT;pS-=dT;
  if(pS>60&&!D.ledviny){const dB=Math.min(pS-60,Math.max(0,4*1.6*kgB/kcal*100-pB));if(dB>.05){pB+=dB;pS-=dB;B=pB*kcal/400;vic=true}}}
 pS=Math.max(0,pS);const T=kcal*pT/900,S=kcal*pS/400;
 if(vic){gkg=Math.round(B/kgB*10)/10;proc='víc, aby sacharidy nebyly nad 60 % energie'}
 q('.mk-kcal').textContent=c(kcal);
 q('.mk-b').style.flexGrow=pB;q('.mk-t').style.flexGrow=pT;q('.mk-s').style.flexGrow=pS;
 q('.mk-bg').textContent=c(B);q('.mk-bp').textContent=Math.round(pB)+' %';q('.mk-bk').textContent=String(gkg).replace('.',EVD)+' g na kg'+(bmi>30?' (z váhy při BMI 30)':'')+' – '+proc;
 q('.mk-tg').textContent=c(T);q('.mk-tp').textContent=Math.round(pT)+' %';const tH=pT>30.5?35:30;q('.mk-tk').textContent='rozmezí '+c(kcal*.2/9)+'–'+c(kcal*tH/900)+' g (20–'+tH+' % energie)';
 q('.mk-sg').textContent=c(S);q('.mk-sp').textContent=Math.round(pS)+' %';q('.mk-sk').textContent=pS<44.5?'méně než obvyklých 45–60 % – při hubnutí s více bílkovinami to tak vychází':pS>60.5?'víc než obvyklých 45–60 % – část klidně nahraďte bílkovinami nebo tuky (do 30 %)':'doporučení 45–60 % energie';
 /* tempo je odhad z rovnic; skutečné tempo z vážení (D.tt) má přednost – ať si texty Zásad a kalkulačky neodporují */
 const tt=D.tt!==null&&D.tt!==undefined&&Math.abs(D.tt)>=.1?' Podle vašeho vážení teď '+(D.tt<0?'ubývá':'přibývá')+' asi '+String(Math.abs(D.tt)).replace('.',EVD)+' kg týdně – to je pro vás skutečné tempo.':'';
 q('.mk-tempo').textContent=s.cil==='z'?'Odhad: zpočátku asi 0,5–1 kg za týden, časem se hubnutí zpomalí – tělo se přizpůsobí.'+tt
  :s.cil==='p'?'Asi o desetinu víc, než spálíte – hlavně pro nabírání svalů při posilování (důkazy jsou slabší).'+(D.tt>0?tt:'')
  :'Tolik, kolik asi spálíte. Když se váha po několika týdnech mění, upravte.';
 q('.mk-pod').hidden=!(s.cil==='z'&&kcal<bmr);
 R.querySelectorAll('.ck-seg').forEach(g=>g.querySelectorAll('button').forEach(bt=>bt.setAttribute('aria-pressed',String(bt.dataset.v===String(s[g.dataset.k])))));
 /* stav pro nabídku přepočtu jídelníčku (JS_JPREP) */
 R.evMk={cil:s.cil,akt:s.akt,pos:s.pos,kcal:kcal,b:Math.round(B)};R.dispatchEvent(new CustomEvent('mk-zmena',{detail:R.evMk}))}
R.querySelectorAll('.ck-seg').forEach(g=>g.addEventListener('click',ev=>{const b=ev.target.closest('button');if(!b||b.disabled)return;const v=b.dataset.v;s[g.dataset.k]=isNaN(v)?v:+v;kresli()}));
kresli()})();
</script>"""

# Grafy u zásad jídelníčku (pole `graf` položky jidelnicek – reference/data.md). Kreslí jen čísla, která už jsou v textu
# zásady (se zdrojem); nic nedopočítává. Typy: podily (talíř), denne (dnes → cíl a čím doplnit), energie (výdej vs. příjem).
# Barvy dílů (ověřeno validátorem dataviz 2026-12-22, světlý #fff i tmavý #131e1d): --jg1 zelená, --jg2 modrá, --jg3 oranžová.
CSS_JGRAF = (
    ":root{--jg1:#2f8f3e;--jg2:#3b63c4;--jg3:#c4672b}"
    "@media screen and (prefers-color-scheme:dark){:root:not([data-theme='light']){--jg1:#4fae5e;--jg2:#6688e0;--jg3:#d98448}}@media screen{:root[data-theme='dark']{--jg1:#4fae5e;--jg2:#6688e0;--jg3:#d98448}}"
    ".jg{margin:12px 0 8px;padding:16px;border:1px solid var(--line);border-radius:12px;background:var(--surface-2)}"
    ".jg-pod{display:flex;align-items:center;gap:24px;flex-wrap:wrap}.jg-talir{width:132px;height:132px;flex:none}"
    ".jg-talir .jg-r{fill:var(--surface);stroke:var(--line);stroke-width:1.5}.jg-talir path{stroke:var(--surface);stroke-width:2}"
    ".jg-leg{list-style:none;margin:0;padding:0;display:flex;flex-direction:column;gap:8px;font-size:.875rem}"
    ".jg-leg li{display:grid;grid-template-columns:12px 20px minmax(0,1fr);gap:8px;align-items:center}.jg-leg b{font-variant-numeric:tabular-nums}"
    ".jg-sw{width:12px;height:12px;border-radius:2px}.jg-f1{background:var(--jg1);fill:var(--jg1)}.jg-f2{background:var(--jg2);fill:var(--jg2)}.jg-f3{background:var(--jg3);fill:var(--jg3)}"
    ".jg-f0{background:repeating-linear-gradient(135deg,color-mix(in srgb,var(--ink-2) 55%,var(--surface)) 0 3px,color-mix(in srgb,var(--ink-2) 30%,var(--surface)) 3px 6px)}"
    ".jg-h{display:flex;justify-content:space-between;gap:12px;font-size:.875rem;margin:0 0 12px}.jg-h b{font-variant-numeric:tabular-nums}"
    ".jg-osa{position:relative;padding-top:20px}.jg-bar{display:flex;gap:2px;height:20px}.jg-bar>i{display:block;height:100%;min-width:2px}"
    ".jg-bar>i:first-child{border-radius:4px 0 0 4px}.jg-bar>i:last-child{border-radius:0 4px 4px 0}.jg-bar>i:only-child{border-radius:4px}"
    ".jg-cil{position:absolute;top:0;bottom:-4px;width:0;border-left:2px dashed var(--ink)}.jg-cil span{position:absolute;bottom:100%;transform:translateX(-50%);"
    "white-space:nowrap;font-size:.75rem;font-weight:600;margin-bottom:-18px;padding:0 4px;background:var(--surface-2)}"
    ".jg-cil.k{transform:none}.jg-cil.k span{transform:translateX(-100%)}"
    ".jg-dene .jg-p{background:var(--accent)}.jg-por .jg-dn .jg-bar{height:16px}.jg-por .jg-pt span{grid-column:1/-1;margin-top:8px;font-size:.75rem;font-weight:600;color:var(--ink-2)}"
    ".jg-por{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:max-content minmax(0,1fr) max-content;gap:8px 12px;align-items:center;font-size:.875rem}"
    ".jg-por li{display:contents}.jg-por .jg-bar{height:10px}.jg-por b{font-variant-numeric:tabular-nums;text-align:right}"
    "@media (max-width:560px){.jg-por{display:flex;flex-direction:column;align-items:stretch;gap:12px}.jg-por li{display:grid;grid-template-columns:minmax(0,1fr) max-content;gap:4px 12px}.jg-por .jg-bar{grid-column:1/-1;grid-row:2}}"
    ".jg-sum{margin:8px 0 0;padding-top:8px;border-top:1px solid var(--line);font-size:.875rem}"
    ".jg-en{display:grid;grid-template-columns:max-content minmax(0,1fr) max-content;gap:8px 12px;align-items:center;font-size:.875rem}.jg-en .jg-bar{height:16px}"
    ".jg-en .jg-p{background:var(--accent)}.jg-en .jg-v{background:color-mix(in srgb,var(--ink-2) 45%,var(--surface))}.jg-en b{font-variant-numeric:tabular-nums;text-align:right}"
    "@media (max-width:560px){.jg-pod{gap:16px}.jg-talir{width:104px;height:104px}}"
)


PLNENI = {"ano": ("Splňujete", "ok"), "castecne": ("Zčásti", "warn"), "ne": ("Zatím ne", "warn")}


def plneni_zasady(x):
    """Plníte zásadu? Z grafu „denne“ (odhad proti cíli: celý odhad pod cílem = ne, cíl uvnitř odhadu = zčásti, jinak ano),
    jinak z pole `plneni` (ano/castecne/ne – Claude podle odpovědí uživatele). Nevíme-li, žádný štítek (nic nedomýšlet)."""
    g = x.get("graf") if isinstance(x.get("graf"), dict) else {}
    cis = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    if g.get("typ") == "denne" and cis(g.get("cil")) and g["cil"] > 0:
        d = g.get("dnes")
        d = d if isinstance(d, list) and len(d) == 2 and all(cis(v) for v in d) else [d, d] if cis(d) else None
        if d:
            return PLNENI["ne" if d[1] < g["cil"] else "castecne" if d[0] < g["cil"] else "ano"]
    return PLNENI.get(x.get("plneni"))


def graf_jidelnicek(g):
    """Pole `graf` zásady → HTML (figure s viditelnou legendou = textová podoba grafu). Neznámý typ nebo chybná čísla → ""."""
    if not isinstance(g, dict):
        return ""
    cis = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool)
    tis = lambda x: f"{round(x):,}".replace(",", "\u00a0")   # 2 850 – mezera mezi tisíci jako v textu
    typ = g.get("typ")
    if typ == "podily":
        dily = [d for d in g.get("dily") or [] if isinstance(d, dict) and d.get("n") and cis(d.get("p")) and d["p"] > 0][:3]
        if not dily:
            return ""
        celk, uhel, cesty = sum(d["p"] for d in dily), -math.pi / 2, ""
        for i, d in enumerate(dily, 1):
            a2 = uhel + 2 * math.pi * d["p"] / celk
            x1, y1, x2, y2 = 60 + 44 * math.cos(uhel), 60 + 44 * math.sin(uhel), 60 + 44 * math.cos(a2), 60 + 44 * math.sin(a2)
            cesty += (f'<path class="jg-f{i}" d="M60 60L{x1:.2f} {y1:.2f}A44 44 0 {1 if a2 - uhel > math.pi else 0} 1 {x2:.2f} {y2:.2f}Z">'
                      f'<title>{e(d["n"])}: {cislo(round(100 * d["p"] / celk))} %</title></path>')
            uhel = a2
        zlomek = lambda p: {50: "½", 25: "¼", 75: "¾"}.get(round(100 * p / celk), f'{cislo(round(100 * p / celk))} %')
        return (f'<figure class="jg jg-pod" style="margin:12px 0 8px"><svg class="jg-talir" viewBox="0 0 120 120" aria-hidden="true">'
                f'<circle class="jg-r" cx="60" cy="60" r="57"/><circle class="jg-r" cx="60" cy="60" r="49" style="stroke-dasharray:2 3"/>{cesty}</svg>'
                f'<figcaption><ul class="jg-leg">' + "".join(f'<li><i class="jg-sw jg-f{i}" aria-hidden="true"></i><b>{zlomek(d["p"])}</b><span>{e(d["n"])}</span></li>'
                                                            for i, d in enumerate(dily, 1)) + '</ul></figcaption></figure>')
    if typ == "denne":   # dnešní odhad proti cíli (chybějící část šrafovaně) a pod tím porce – všechny pruhy v jedné mřížce na stejné ose, bez sčítání
        j, cil, dnes = str(g.get("jednotka") or ""), g.get("cil"), g.get("dnes")
        dnes = dnes if isinstance(dnes, list) and len(dnes) == 2 and all(cis(x) for x in dnes) else [dnes, dnes] if cis(dnes) else None
        dop = [d for d in g.get("porce") or [] if isinstance(d, dict) and d.get("n") and cis(d.get("h")) and d["h"] > 0][:4]
        if not (cis(cil) and cil > 0 and dnes):
            return ""
        mx = max([cil, dnes[1], *(d["h"] for d in dop)])
        w = lambda h: f'{100 * h / mx:.2f}%'
        dnes_t = f'{tis(dnes[0])}–{tis(dnes[1])}' if dnes[0] != dnes[1] else tis(dnes[0])
        stred = (dnes[0] + dnes[1]) / 2
        pop = str(g.get("dnes_popis") or "")
        return (f'<figure class="jg jg-dene" style="margin:12px 0 8px"><p class="jg-h"><span>Cíl <b>{tis(cil)} {e(j)}</b> denně</span></p><ul class="jg-por">'
                f'<li class="jg-dn"><span>Teď průměrně za den{" – " + e(pop) if pop else ""}</span><span class="jg-bar" aria-hidden="true"><i class="jg-p" style="width:{w(stred)}" title="Teď průměrně za den {dnes_t} {e(j)}"></i>'
                + (f'<i class="jg-f0" style="width:{w(cil - stred)}" title="Do cíle chybí asi {tis(cil - stred)} {e(j)}"></i>' if cil > stred else "")
                + f'</span><b>{dnes_t} {e(j)}</b></li>'
                + (f'<li class="jg-pt"><span>Kolik má jedna porce</span></li>'
                   + "".join(f'<li><span>{e(d["n"])}</span><span class="jg-bar" aria-hidden="true"><i class="jg-f{min(i, 3)}" style="width:{w(d["h"])}"></i></span><b>{tis(d["h"])} {e(j)}</b></li>'
                             for i, d in enumerate(dop, 1)) if dop else "")
                + "</ul></figure>")
    if typ == "energie":
        vy, pr = g.get("vydej"), g.get("prijem")
        if not (cis(vy) and cis(pr) and vy > 0 and pr > 0):
            return ""
        mx, rozdil = max(vy, pr), pr - vy
        return (f'<figure class="jg" style="margin:12px 0 8px"><div class="jg-en">'
                f'<span>Tělo spálí asi</span><div class="jg-bar" aria-hidden="true"><i class="jg-v" style="width:{100 * vy / mx:.2f}%" title="Výdej asi {tis(vy)} kcal"></i></div><b>{tis(vy)} kcal</b>'
                f'<span>Jíte asi</span><div class="jg-bar" aria-hidden="true"><i class="jg-p" style="width:{100 * pr / mx:.2f}%" title="Příjem asi {tis(pr)} kcal"></i>'
                + (f'<i class="jg-f0" style="width:{100 * -rozdil / mx:.2f}%" title="Schodek {tis(-rozdil)} kcal"></i>' if rozdil < 0 else "")
                + f'</div><b>{tis(pr)} kcal</b></div>'
                f'<figcaption class="jg-sum">{"Schodek" if rozdil < 0 else "Přebytek" if rozdil > 0 else "Rozdíl"} asi <b>{tis(abs(rozdil))} kcal</b> denně'
                + (' (šrafovaně) – výdej je odhad, řiďte se vývojem váhy.' if rozdil < 0 else ' – výdej je odhad, řiďte se vývojem váhy.') + "</figcaption></figure>")
    return ""


CSS_MAKRA = (
    ".mk-bar{display:flex;height:14px;border-radius:99px;overflow:hidden;margin:12px 0 4px;gap:2px}.mk-bar i{display:block;transition:flex-grow .35s}"
    ".mk-b{background:var(--accent)}.mk-t{background:var(--warn)}.mk-s{background:var(--ok)}"
    ".mk-rows{list-style:none;margin:12px 0 0;padding:0;display:grid;gap:10px}.mk-rows li{display:grid;grid-template-columns:14px 1fr auto;gap:4px 10px;align-items:baseline}"
    ".mk-rows .dot{width:12px;height:12px;border-radius:50%;align-self:center}.mk-rows b{font-variant-numeric:tabular-nums}.mk-rows small{grid-column:2/4;color:var(--ink-2);font-size:.75rem}"
    ".mk-kcal{font-variant-numeric:tabular-nums}@media (prefers-reduced-motion:reduce){.mk-bar i{transition:none}}"
    # jídelníček: pro co je sestavený (nad záložkami) a nabídka přepočtu pod kalkulačkou
    ".jp-pro{display:flex;flex-wrap:wrap;align-items:center;gap:0 12px;margin:0 0 12px;padding:2px 4px 2px 16px;border:1px solid var(--line);border-radius:12px;background:var(--surface)}"
    ".jp-pro p{margin:0;flex:1 1 240px;padding:10px 0;font-size:.875rem}.jp-pro p b{font-weight:600}"
    ".jp-pro a{display:inline-flex;align-items:center;min-height:44px;padding:0 12px;border-radius:8px;font-weight:600;font-size:.875rem;text-decoration:none}.jp-pro a:hover{background:var(--surface-2)}"
    ".jp-stav{margin:0}.jp-stav b{font-variant-numeric:tabular-nums}"
    ".jp-akce{display:flex;flex-direction:column;align-items:flex-start;gap:8px;margin:16px 0 0}.jp-akce[hidden]{display:none}.jp-akce p{margin:0}"
    ".jp-radek{align-self:stretch;padding:8px 12px;border-radius:8px;background:var(--surface-2);font-family:var(--f-mono);font-size:.875rem;overflow-wrap:anywhere}"
    ".jp-akce .btn{min-height:40px}"
    "@media (max-width:639px){.jp-akce .btn{align-self:stretch;justify-content:center;min-height:44px}.jp-pro p{padding-bottom:0}.jp-pro a{margin-left:-12px}}"
)

# nastavení, pro které Claude jídelníček sestavil (jidelnicek.json → položka druh „cil“ → nastaveni) → kódy kalkulačky
NAST_CIL = {"udrzet": "u", "zhubnout": "z", "pribrat": "p"}
NAST_AKT = {"sedava": 0, "aktivni": 1, "velmi_aktivni": 2}
NAST_CIL_T = {"u": "udržení váhy", "z": "hubnutí", "p": "přibírání"}
NAST_AKT_T = {0: "aktivita sedavá", 1: "aktivita aktivní", 2: "aktivita velmi aktivní"}
NAST_POS_T = {0: "bez posilování", 1: "s posilováním"}

JS_JPREP = r"""<script>
(function(){
const P=document.getElementById('jd-prepocet'),R=document.getElementById('mk-kalk');if(!P||!R)return;
const D=JSON.parse(P.querySelector('.jp-data').textContent),q=s=>P.querySelector(s);
const T=k=>{const e=P.querySelector('.ck-tx [data-k="'+k+'"]');return e?e.cloneNode(true):document.createElement('span')},tx=k=>T(k).textContent;
const c=x=>Math.round(x).toLocaleString(EVLOC),pop=m=>tx('a-'+m.akt)+', '+tx('p-'+m.pos);
let radek='';
function kresli(m){
 const pl=D.plan,stej=pl&&pl.cil===m.cil&&pl.akt===m.akt&&pl.pos===m.pos;
 /* stejné nastavení, ale energie vyjde jinak (změnila se váha) – rozdíl aspoň 100 kcal, menší je v rámci odhadu */
 const st=!D.ma?'novy':!pl?'nevi':!stej?'jiny':(pl.kcal&&Math.abs(pl.kcal-m.kcal)>=100?'kcal':'ok');
 const s=T('s-'+st),v={puv:pl?tx('c-'+pl.cil):'',puvd:pl?pop(pl):'',nove:tx('c-'+m.cil),noved:pop(m),kcal:c(m.kcal),b:c(m.b),kcalp:pl&&pl.kcal?c(pl.kcal):''};
 s.querySelectorAll('[data-v]').forEach(e=>{e.textContent=v[e.dataset.v]});
 q('.jp-stav').replaceChildren(...s.childNodes);
 q('.jp-akce').hidden=st==='ok';
 radek=tx(st==='novy'?'l-novy':'l-prep')+' '+tx('k-'+m.cil)+', '+tx('l-akt')+' '+tx('ka-'+m.akt)+', '+tx('l-pos')+' '+tx('kp-'+m.pos)+' (≈ '+c(m.kcal)+' kcal, '+tx('l-b')+' '+c(m.b)+' g)';
 q('.jp-radek').textContent=radek;q('.jp-kop').textContent=tx('b-kop')}
q('.jp-kop').addEventListener('click',ev=>{const b=ev.currentTarget,ok=()=>{b.textContent=tx('b-ok')};
 if(navigator.clipboard&&window.isSecureContext)navigator.clipboard.writeText(radek).then(ok,()=>prompt(tx('b-prompt'),radek));else prompt(tx('b-prompt'),radek)});
R.addEventListener('mk-zmena',ev=>kresli(ev.detail));if(R.evMk)kresli(R.evMk);
})();
</script>"""


def prepocet_jidelnicku(plan, ma_plan):
    """Panel pod kalkulačkou: nabídne přepočet jídelníčku, když se výběr v kalkulačce liší od nastavení, pro které ho
    Claude sestavil (plan = {cil, akt, pos, kcal} nebo None = neznámé); bez jídelníčku výzva ho sestavit. Web jídelníček
    nepočítá – tlačítko zkopíruje jeden řádek, který uživatel vloží Claudovi (jako WHO-5)."""
    tx = ('<div class="ck-tx">'
          '<span data-k="c-u">udržení váhy</span><span data-k="c-z">hubnutí</span><span data-k="c-p">přibírání</span>'
          + "".join(f'<span data-k="a-{k}">{t}</span>' for k, t in NAST_AKT_T.items())
          + "".join(f'<span data-k="p-{k}">{t}</span>' for k, t in NAST_POS_T.items())
          + '<span data-k="k-u">udržet váhu</span><span data-k="k-z">zhubnout</span><span data-k="k-p">přibrat</span>'
          '<span data-k="ka-0">sedavá</span><span data-k="ka-1">aktivní</span><span data-k="ka-2">velmi aktivní</span>'
          '<span data-k="kp-0">ne</span><span data-k="kp-1">ano</span>'
          '<span data-k="l-prep">Strava: přepočítej zásady na cíl</span><span data-k="l-novy">Strava: sestav zásady na cíl</span>'
          '<span data-k="l-akt">aktivita</span><span data-k="l-pos">posiluji</span><span data-k="l-b">bílkoviny</span>'
          '<span data-k="b-kop">Zkopírovat pro Claude</span><span data-k="b-ok">Zkopírováno – vložte Claudovi</span>'
          '<span data-k="b-prompt">Zkopírujte a vložte Claudovi:</span>'
          '<span data-k="s-ok"><b>Zásady odpovídají tomuto nastavení.</b> Když v kalkulačce změníte cíl, aktivitu nebo posilování, '
          'nabídne se tu přepočet.</span>'
          '<span data-k="s-jiny">Zásady jsou sestavené pro <b data-v="puv"></b> (<span data-v="puvd"></span>). V kalkulačce je teď vybráno '
          '<b data-v="nove"></b> (<span data-v="noved"></span>) – asi <b data-v="kcal"></b> kcal a <b data-v="b"></b> g bílkovin denně.</span>'
          '<span data-k="s-kcal">Zásady počítají asi s <b data-v="kcalp"></b> kcal denně, teď vychází asi <b data-v="kcal"></b> kcal – '
          'nejspíš se od té doby změnila váha.</span>'
          '<span data-k="s-nevi">U zásad není uložené, pro jaký cíl je Claude sestavil. Můžete je nechat sestavit přesně pro '
          '<b data-v="nove"></b> (<span data-v="noved"></span>) – asi <b data-v="kcal"></b> kcal a <b data-v="b"></b> g bílkovin denně.</span>'
          '<span data-k="s-novy">Claude vám sestaví zásady pro <b data-v="nove"></b> (<span data-v="noved"></span>) – asi '
          '<b data-v="kcal"></b> kcal a <b data-v="b"></b> g bílkovin denně. Zeptá se ještě, co nejíte, a zásady přizpůsobí vašim nemocem a lékům.</span>'
          '</div>')
    data = json.dumps({"ma": bool(ma_plan), "plan": plan})
    return (f'<div class="panel" id="jd-prepocet"><h2>{"Zásady a váš cíl" if ma_plan else "Zatím žádné zásady"}</h2>'
            '<p class="jp-stav" aria-live="polite"></p>'
            '<div class="jp-akce" hidden><output class="jp-radek"></output>'
            '<button type="button" class="btn jp-kop">Zkopírovat pro Claude</button>'
            f'<p class="small muted">Text vložte do rozhovoru s Claudem. Zásady {"přepočítá" if ma_plan else "sestaví"} a uloží – pak je uvidíte tady.</p></div>'
            + tx + f'<script type="application/json" class="jp-data">{data}</script>{JS_JPREP}</div>')


def kalkulacka_makra(vek, pohl, kg, cm, ledviny, odkazy, start=None, tempo_ted=None, akt_pozn=""):
    """Panel na Jídelníčku: kolik energie a bílkovin, tuků, sacharidů podle postavy a cíle. Jen dospělí s váhou, výškou
    a pohlavím; jinak výzva doplnit údaje. ledviny = chronická nemoc ledvin (bílkoviny se pak nezvyšují).
    start = {cil: u/z/p, akt: 0–2, pos: 0/1} – nastavení, pro které je sestavený jídelníček (kalkulačka začne na něm).
    tempo_ted = skutečná změna váhy v kg za týden podle vážení (záporná = ubývá) nebo None – text tempa pak říká obojí."""
    if not (vek and vek >= 18 and kg and cm and pohl in ("muz", "zena")):
        return ('<div class="panel"><h2>Kolik jíst podle vaší postavy</h2><p style="margin:0">Pro výpočet energie a rozpadu na bílkoviny, tuky '
                'a sacharidy chybí váha, výška, věk nebo pohlaví. Řekněte je Claudovi.</p></div>')
    bmi = kg / (cm / 100) ** 2
    s0 = {"cil": "u", "akt": 0, "pos": 0, **(start or {})}
    if bmi < 18.5 and s0["cil"] == "z":
        s0["cil"] = "u"
    data = json.dumps({"vek": vek, "muz": pohl == "muz", "kg": kg, "cm": cm, "ledviny": bool(ledviny), "s0": s0,
                       "tt": round(tempo_ted, 1) if isinstance(tempo_ted, (int, float)) else None})

    def seg(k, moz, vych, zakaz=()):
        return (f'<div class="ck-seg" data-k="{k}" role="group">' + "".join(
            f'<button type="button" data-v="{v}" aria-pressed="{"true" if v == vych else "false"}"{" disabled" if v in zakaz else ""}>{t}</button>'
            for v, t in moz) + '</div>')
    podvaha = bmi < 18.5
    dlg = ('<dialog class="dlg" id="mk-dlg" aria-labelledby="mk-dlg-h" onclick="if(event.target===this)this.close()"><div class="dlg-in">'
           '<div class="dlg-hl"><div><h2 id="mk-dlg-h">Jak se to počítá</h2></div>'
           '' + DLG_X + '</div>'
           '<div class="ck-nav">'
           f'<h3>Energie</h3><p>Kolik tělo spálí v klidu, odhaduje rovnice Mifflin–St Jeor z váhy, výšky, věku a pohlaví ({odkazy[0]}). Krát úroveň '
           f'aktivity podle FAO/WHO: sedavá 1,4–1,7, aktivní 1,7–2,0, velmi aktivní 2,0–2,4 (<a href="{MAKRA_WEB["fao"]}" target="_blank" rel="noopener">FAO 2001</a>; '
           'počítá se se středem). Je to odhad – u konkrétního člověka se může lišit o stovky kalorií. Nejlepší kontrola je vývoj váhy.</p>'
           f'<h3>Hubnutí a nabírání</h3><p>Na hubnutí o 600 kcal denně méně, zpočátku asi 0,5–1 kg týdně (<a href="{MAKRA_WEB["nhs"]}" target="_blank" rel="noopener">NHS</a>). '
           f'Tělo se ale přizpůsobí a hubnutí se časem zpomalí ({odkazy[1]}). Na nabírání asi o 10 % víc než spotřeba – přehled pro posilující ({odkazy[4]}), '
           'důkazy jsou slabší.</p>'
           f'<h3>Bílkoviny</h3><p>Dospělí 0,83 g na kg váhy denně (<a href="{MAKRA_WEB["efsa_b"]}" target="_blank" rel="noopener">EFSA</a>), od 65 let 1,0 g ({odkazy[5]}). '
           f'Při hubnutí 1,2 g – nad 1,05 g/kg si lidé ve studiích udrželi víc svalů ({odkazy[2]}). Při posilování 1,6 g – nad tím už svaly ve studiích '
           f'skoro nepřibývaly ({odkazy[3]}). Při BMI nad 30 se počítá z váhy při BMI 30, aby číslo nebylo přehnané (návrh odborníků, ne pevné pravidlo).</p>'
           f'<h3>Tuky a sacharidy</h3><p>Tuky 20–30 % energie (<a href="{MAKRA_WEB["efsa"]}" target="_blank" rel="noopener">EFSA</a> a '
           f'<a href="{MAKRA_WEB["who"]}" target="_blank" rel="noopener">WHO 2023</a>; nasycených méně než 10 %), zbytek sacharidy (EFSA 45–60 %), '
           'vlákniny aspoň 25 g denně. Víc než přesný poměr záleží na tom, z čeho: zelenina, luštěniny, celozrnné, ořechy a olej místo sladkého a tučného masa.</p>'
           '</div></div></dialog>')
    poz = f'<p class="small ck-tip">{akt_pozn}</p>' if akt_pozn else ""   # aktivita nastavená výchozí (sedavá), ale v profilu je pohyb
    if ledviny:
        poz = '<p class="small ck-lekar"><b>Máte nemoc ledvin</b> – bílkoviny kalkulačka nezvyšuje. Kolik jich jíst, určí lékař nebo nutriční terapeut.</p>'
    if podvaha:
        poz += '<p class="small ck-lekar"><b>BMI pod 18,5</b> – hubnutí kalkulačka nenabízí. Jak bezpečně přibrat, poradí praktický lékař nebo nutriční terapeut.</p>'
    return (f'<div class="panel" id="mk-kalk"><div class="ph"><div><h2>Kolik jíst podle vaší postavy</h2></div><div class="ck-akce">'
            f'<button type="button" class="btn ghost sm" aria-haspopup="dialog" onclick="document.getElementById(\'mk-dlg\').showModal()">{ikona("help")}<span>Jak se to počítá</span></button></div></div>'
            + puvod(f"<span>{cislo(kg)} kg, {cislo(cm)} cm, {vek} let, {'muž' if pohl == 'muz' else 'žena'}</span>.")
            + '<div class="ck-grid"><div class="ck-lev"><div class="ck-vysl" aria-live="polite">'
            '<div class="ck-hl"><span class="ck-pop">Energie denně</span></div><span class="kr-big"><span class="mk-kcal"></span> kcal</span>'
            '<p class="ck-veta mk-tempo"></p><p class="small ck-lekar mk-pod" hidden><b>To je méně, než tělo spálí v klidu.</b> Tak velké omezení '
            'raději jen s nutričním terapeutem.</p>'
            '<div class="mk-bar" aria-hidden="true"><i class="mk-b"></i><i class="mk-t"></i><i class="mk-s"></i></div>'
            '<ul class="mk-rows">'
            '<li><span class="dot mk-b"></span><span>Bílkoviny <b class="mk-bg"></b> g</span><span class="muted mk-bp"></span><small class="mk-bk"></small></li>'
            '<li><span class="dot mk-t"></span><span>Tuky <b class="mk-tg"></b> g</span><span class="muted mk-tp"></span><small class="mk-tk"></small></li>'
            '<li><span class="dot mk-s"></span><span>Sacharidy <b class="mk-sg"></b> g</span><span class="muted mk-sp"></span><small class="mk-sk"></small></li>'
            '<li><span class="dot" style="background:var(--line)"></span><span>Vláknina aspoň <b>25</b> g</span><span></span><small>zelenina, luštěniny, celozrnné</small></li>'
            '</ul></div></div>'
            '<div class="ck-ovl">'
            f'<div class="ck-r"><div class="ck-l"><span class="ck-lt">Cíl</span></div>{seg("cil", [("u", "Udržet"), ("z", "Zhubnout"), ("p", "Přibrat")], s0["cil"], ("z",) if podvaha else ())}</div>'
            f'<div class="ck-r"><div class="ck-l"><span class="ck-lt">Aktivita</span><span class="ck-h muted">práce i volný čas</span></div>{seg("akt", [(0, "Sedavá"), (1, "Aktivní"), (2, "Velmi aktivní")], s0["akt"])}</div>'
            f'<div class="ck-r"><div class="ck-l"><span class="ck-lt">Posilujete pravidelně?</span></div>{seg("pos", [(0, "Ne"), (1, "Ano")], s0["pos"])}</div>'
            + poz
            + '<p class="ck-tip">Je to odhad. Řiďte se vývojem váhy: važte se ráno, jednou dvakrát týdně, a po pár týdnech podle trendu upravte.</p>'
            '</div></div>' + dlg
            + f'<script type="application/json" class="mk-data">{data}</script>{JS_MAKRA}</div>')


# „Co kdyby“ – Jídlo: co dělá s tělem málo / hodně nasycených tuků, soli, vlákniny, volných cukrů, ovoce se zeleninou
# a uzenin. Bílkoviny tu nejsou – cíl bílkovin počítá Strava → Kolik jíst (kalkulacka_makra), aby nebyl na dvou místech.
# Čísla (ověřeno 2026-12-16): Nasycené tuky ≤ 10 % energie (WHO); náhrada 1 % energie z nasycených tuků nenasycenými (PUFA)
# LDL −0,055 mmol/l (Mensink, WHO 2016); méně nasycených tuků = KV příhody RR 0,79, celková úmrtnost beze změny (Hooper
# 2020, 32428300). Sůl < 5 g (WHO); −4,4 g/den: systolický −5,39 (hypertenze) / −2,42 mmHg (He 2013, 23558162) – přepočet
# úměrou. Vláknina ≥ 25 g (WHO), nejnižší riziko 25–29 g; na 8 g/den víc RR úmrtí 0,93, ICHS 0,81, cukrovka 2. typu 0,85
# (Reynolds 2019, 30638909; observační). Volné cukry < 10 % energie (~50 g), ideálně ~25 g (WHO 2015); omezení −0,80 kg
# (Te Morenga 2012, 23321486). Ovoce a zelenina ≥ 400 g (WHO); na 200 g/den víc RR úmrtí 0,90, přínos do 800 g (Aune 2017,
# 28338764; observační). Uzeniny: WCRF „very little, if any, processed meat“ (přesvědčivý důkaz – příčina rakoviny tlustého
# střeva); na 50 g/den víc RR 1,18 (1,10–1,28), přibližně lineárně do ~140 g (Chan 2011, 21674008; ověřeno 2026-12-23,
# PubMed E-utilities). Výpočet energie pro nasycené tuky a cukry: 2 000 kcal denně (jako u WHO příkladů).
JIDLO_ZDROJE = ["32428300", "23558162", "30638909", "23321486", "28338764", "21674008"]
JIDLO_WHO = {"mensink": "https://iris.who.int/handle/10665/246104",
             "cukry": "https://www.who.int/news/item/04-03-2015-who-calls-on-countries-to-reduce-sugars-intake-among-adults-and-children",
             "strava": "https://www.who.int/news-room/fact-sheets/detail/healthy-diet",
             "sul": "https://www.who.int/news-room/fact-sheets/detail/salt-reduction",
             "wcrf": "https://www.wcrf.org/research-policy/evidence-for-our-recommendations/limit-red-processed-meat/"}

JS_JIDLO = r"""<script>
(function(){
const R=document.getElementById('sim-jidlo');if(!R)return;
const D=JSON.parse(R.querySelector('.jd-data').textContent),q=s=>R.querySelector(s),I=[...R.querySelectorAll('.ck-ovl input[type=range]')];
const f=(x,d)=>x.toLocaleString(EVLOC,{minimumFractionDigits:d||0,maximumFractionDigits:d||0}),pr=r=>Math.round((1-r)*100)+' %';
const S0={};I.forEach(el=>{S0[el.id]=+el.value;el.parentNode.style.setProperty('--d',(el.value-el.min)/(el.max-el.min))});
const val=id=>+q('#'+id).value;
function radek(k,ch,txt){const r=q('.jd-r-'+k);const c=r.querySelector('.chip');c.className='chip '+ch[0];c.textContent=ch[1];r.querySelector('.jd-t').innerHTML=txt;return ch[0]==='ok'||ch[0]===''}
function kresli(){
 I.forEach(el=>{el.style.setProperty('--p',((el.value-el.min)/(el.max-el.min)*100)+'%');el.parentNode.style.setProperty('--f',(el.value-el.min)/(el.max-el.min))});
 let ok=0;const t=val('jd-t'),s=val('jd-s'),v=val('jd-v'),c=val('jd-c'),z=val('jd-z'),u=val('jd-u');
 q('.jd-tv').textContent=f(t);q('.jd-tp').textContent='≈ '+f(t*900/D.e,0)+' % energie';q('.jd-sv').textContent=f(s,1);q('.jd-vv').textContent=f(v);q('.jd-cv').textContent=f(c);q('.jd-zv').textContent=f(z);q('.jd-uv').textContent=f(u);
 const tp=t*900/D.e,dl=Math.max(0,tp-10);
 ok+=radek('t',tp<=10?['ok','V pořádku']:tp<=13?['mild','Trochu víc']:['warn','Hodně'],
  tp<=10?'V doporučení WHO – nejvýš 10 % energie.':'Kdybyste je snížili na 10 % energie a nahradili rostlinnými oleji, ořechy nebo semínky, LDL cholesterol by klesl asi o <b>'+f(dl*0.055,2)+' mmol/l</b>. Ve studiích méně nasycených tuků znamenalo asi o 21 % méně příhod srdce a cév.');
 const ds=Math.max(0,s-5);
 ok+=radek('s',s<=5?['ok','V pořádku']:s<=8?['mild','Trochu víc']:['warn','Hodně'],
  s<=5?'V doporučení WHO – méně než 5 g denně.':'Se solí pod 5 g by horní tlak klesl asi o <b>'+f(ds/4.4*2.42,1)+' mmHg</b>, při vysokém tlaku asi o <b>'+f(ds/4.4*5.39,1)+' mmHg</b>. Víc v simulaci <a href="#tlak">Krevní tlak</a>.');
 const dv=Math.max(0,25-v)/8;
 ok+=radek('v',v>=25?['ok','V pořádku']:v>=18?['mild','Trochu málo']:['warn','Málo'],
  v>=25?(v<=29?'Pásmo, kde bylo riziko ve studiích nejnižší (25–29 g).':'Dost – WHO radí aspoň 25 g denně.')
  :'Lidé, kteří jedli o '+f(25-v)+' g vlákniny denně víc, měli asi o <b>'+pr(Math.pow(.93,dv))+'</b> nižší riziko úmrtí, o '+pr(Math.pow(.81,dv))+' nemocí srdce a o '+pr(Math.pow(.85,dv))+' cukrovky 2. typu.');
 ok+=radek('c',c<=D.ic?['ok','Ideál']:c<=D.lc?['ok','V limitu']:['warn','Nad limitem'],
  c<=D.ic?'Pod '+D.ic+' g denně (5 % energie) – to, co WHO radí jako ideál.':c<=D.lc?'V limitu WHO (10 % energie, u vás asi '+D.lc+' g). Pod '+D.ic+' g by to bylo ještě lepší.'
  :'Víc volných cukrů souvisí s vyšší váhou a se zubním kazem. Když lidé ve studiích cukry omezili, zhubli v průměru asi o 0,8 kg.');
 const dzz=Math.max(0,800-z)/200;
 ok+=radek('z',z>=400?['ok','V pořádku']:z>=200?['mild','Trochu málo']:['warn','Málo'],
  (z<400?'WHO radí aspoň 400 g denně. ':z>=800?'Víc, než kde studie ještě viděly další přínos (800 g). ':'')+(z<800?'Každých 200 g denně navíc (asi 2 porce) souviselo s asi o 10 % nižším rizikem úmrtí – až do 800 g. Z '+f(z)+' g na 800 g by to bylo asi o <b>'+pr(Math.pow(.9,dzz))+'</b>.':''));
 const ur=Math.round((Math.pow(1.18,u/50)-1)*100);
 ok+=radek('u',u<=0?['ok','Doporučení']:u<=20?['mild','Trochu']:['warn','Hodně'],
  u<=0?'Podle doporučení – uzenin co nejméně, nebo vůbec.':'Kdo jedl o 50 g uzenin denně víc (asi jeden párek), měl ve studiích asi o 18 % vyšší riziko rakoviny tlustého střeva. Při '+f(u)+' g denně by to bylo asi o <b>'+ur+' %</b> víc než bez uzenin – jde o poměr rizik, ne o pravděpodobnost, že onemocníte.');
 q('.kr-big').textContent=ok+' z 6';
 q('.ck-reset').hidden=I.every(el=>+el.value===S0[el.id])}
I.forEach(el=>el.addEventListener('input',kresli));
q('.ck-reset').addEventListener('click',()=>{I.forEach(el=>{el.value=S0[el.id]});kresli()});
kresli()})();
</script>"""

CSS_JIDLO = (
    ".jd-list{display:flex;flex-direction:column;gap:12px;margin:16px 0 0;padding:0;list-style:none}.jd-list li{display:flex;flex-direction:column;gap:4px}"
    ".jd-list .jd-h{display:flex;align-items:center;gap:8px;font-weight:600}.jd-list .jd-t{margin:0;font-size:.875rem;color:var(--ink-2);min-height:4.5em}"
    "#sim-jidlo .ck-h b,#sim-jidlo .jd-pod{font-variant-numeric:tabular-nums}"   # méně skoků textu při posouvání
    # na mobilu jsou texty nad posuvníky – místo podle nejdelšího textu řádku (změřeno při 390 px), ať posuvník neuteče pod prstem
    "@media (max-width:639px){.jd-r-t .jd-t{min-height:9em}.jd-r-c .jd-t{min-height:6em}.jd-r-z .jd-t{min-height:7.5em}.jd-r-u .jd-t{min-height:7.5em}}"
    ".jd-list .jd-t b{color:var(--ink);font-variant-numeric:tabular-nums}.jd-pod{font-size:.75rem;color:var(--ink-2);font-weight:400}"
)


# pole profilu s denním příjmem (g, odhad uživatele nebo Claude z popisu jídelníčku) → posuvník; bez údaje doporučení
JIDLO_POLE = {"t": ("nasycene_tuky_g_denne", "nasycené tuky"), "s": ("sul_g_denne", "sůl"),
              "v": ("vlaknina_g_denne", "vláknina"), "c": ("volne_cukry_g_denne", "volné cukry"), "z": ("ovoce_zelenina_g_denne", "ovoce a zelenina"),
              "u": ("uzeniny_g_denne", "uzeniny")}


def jidlo_energie(j_plan, vek, pohl, kg, cm):
    """Energie (kcal denně), ze které simulace Jídlo počítá % energie: z jídelníčku (nastaveni.kcal), jinak udržovací odhad
    Mifflin–St Jeor × 1,55 (sedavá, jako kalkulačka Kolik jíst), jinak None (→ 2 000 kcal jako u příkladů WHO).
    Vrací (kcal, odkud) – odkud: "plan" / "odhad" / None."""
    if j_plan and isinstance(j_plan.get("kcal"), (int, float)) and 1000 <= j_plan["kcal"] <= 5000:
        return int(j_plan["kcal"]), "plan"
    if vek and vek >= 18 and isinstance(kg, (int, float)) and cm and pohl in ("muz", "zena"):
        bmr = 10 * kg + 6.25 * cm - 5 * vek + (5 if pohl == "muz" else -161)
        return int(round(bmr * 1.55 / 50) * 50), "odhad"
    return None, None


def simulator_jidlo(vek, vaha, odkazy, vaha_d=None, P=None, energie=(None, None)):
    """Panel Jídlo na stránce Co kdyby (bez bílkovin – ty jsou ve Stravě → Kolik jíst). vek, vaha, vaha_d se už nepoužívají
    (zůstávají kvůli volání). P = profil: pole JIDLO_POLE (g denně). Posuvník začne na hodnotě z profilu (značka „vaše hodnota“),
    bez ní na doporučení (WHO) – ne na průměru, který by vypadal jako údaj o uživateli.
    odkazy = HTML odkazy v pořadí JIDLO_ZDROJE. energie = (kcal, odkud) z jidlo_energie – z ní se počítají % energie
    u nasycených tuků a volných cukrů (bez ní 2 000 kcal)."""
    P = P or {}
    kcal, kcal_odkud = energie if isinstance(energie, tuple) else (None, None)
    E = kcal or 2000
    E_txt = f"{E:,}".replace(",", " ")   # 2 300 s pevnou mezerou
    lim_c, ide_c = round(E * 0.10 / 4), round(E * 0.05 / 4)   # 10 % energie: tuk 9, cukr 4 kcal/g
    vlastni = {}   # klíč → (hodnota v g, položka profilu)
    for k, (pole, _) in JIDLO_POLE.items():
        x = cislo_z((P.get(pole) or {}).get("hodnota"))
        if x is not None:
            vlastni[k] = (x, P[pole])
    st_j = [stari_span(pol.get("zjisteno")) for _, pol in vlastni.values()]
    z_dat = ", ".join([f"<span>{JIDLO_POLE[k][1]} {cislo(x)} g denně</span>" + s[0] for (k, (x, _)), s in zip(vlastni.items(), st_j)]
                      + ([f"<span>energie {E_txt} kcal denně ({'podle vašeho cíle' if kcal_odkud == 'plan' else 'odhad z postavy'})</span>"] if kcal_odkud else []))
    zbyva = [n for k, (_, n) in JIDLO_POLE.items() if k not in vlastni]
    chybi = ", ".join(([("kolik čeho jíte" if len(zbyva) == len(JIDLO_POLE) else ", ".join(zbyva))
                        + " – posuvníky začínají na doporučených hodnotách, posuňte je podle toho, jak jíte vy"] if zbyva else []))
    stare = any(s[1] for s in st_j)
    puvod_html = puvod(z_dat + "." + (STARI_VETA if stare else "") if z_dat else "", chybi + "." if chybi else "")
    data = json.dumps({"e": E, "lc": lim_c, "ic": ide_c})
    w = lambda k, t: f'<a href="{JIDLO_WHO[k]}" target="_blank" rel="noopener">{t}</a>'

    def zac(k, doporuceni, mn, mx, krok):   # počáteční hodnota a značka: z profilu („vaše hodnota“), jinak doporučení bez značky
        if k not in vlastni:
            return doporuceni, False
        x = vlastni[k][0]
        return min(mx, max(mn, round(x / krok) * krok)), True

    def posuvnik(id_, popis, trida, mn, mx, krok, start, jednotka, pod=""):
        hodnota, moje = start
        return (f'<div class="ck-r"><div class="ck-l"><label for="{id_}">{popis}</label><span class="ck-h"><b class="{trida}"></b> {jednotka}{pod}</span></div>'
                f'<div class="ck-sw"><input class="ck-s" type="range" id="{id_}" min="{mn}" max="{mx}" step="{krok}" value="{hodnota:g}">'
                + ('<span class="ck-dnes">vaše hodnota</span>' if moje else '') + '</div></div>')
    radky = [("t", "Nasycené tuky"), ("s", "Sůl"), ("v", "Vláknina"), ("c", "Volné cukry"), ("z", "Ovoce a zelenina"), ("u", "Uzeniny")]
    dlg = ('<dialog class="dlg" id="jd-dlg" aria-labelledby="jd-dlg-h" onclick="if(event.target===this)this.close()"><div class="dlg-in">'
           '<div class="dlg-hl"><div><h2 id="jd-dlg-h">Jak simulátor funguje</h2><p class="small muted">Jídlo – co dělá s tělem málo nebo hodně živin</p></div>'
           '' + DLG_X + '</div>'
           '<div class="ck-nav">'
           '<h3>Co počítá</h3><p>Nastavíte, kolik čeho jíte průměrně za den. U každé živiny uvidíte pásmo podle doporučení a co by změna znamenala podle studií. '
           + (f'Nasycené tuky a cukry se přepočítávají na {E_txt} kcal denně – '
              + ('energii pro váš cíl ve stravě.' if kcal_odkud == "plan" else
                 'odhad, kolik spálíte při sedavém režimu (stejně jako kalkulačka Kolik jíst na stránce Strava).' if kcal_odkud == "odhad" else
                 'jako v příkladech WHO; s vaší váhou, výškou a věkem by se počítalo s vaší energií.')
              + ' Žádná potravina není zakázaná – jde o to, co jíte většinou.</p>')
           + f'<h3>Nasycené tuky</h3><p>WHO radí nejvýš 10 % energie. Když se 1 % energie z nasycených tuků nahradí nenasycenými (rostlinné oleje, ořechy), klesne LDL cholesterol asi o 0,055 mmol/l ({w("mensink", "WHO 2016")}). '
           f'V pokusech vedlo omezení nasycených tuků asi k o 21 % méně srdečních a cévních příhod; na celkovou úmrtnost vliv neměl ({odkazy[0]}).</p>'
           f'<h3>Sůl</h3><p>WHO radí méně než 5 g denně ({w("sul", "WHO")}). O 4,4 g soli denně méně snížilo horní tlak asi o 5,4 mmHg u lidí s vysokým tlakem a o 2,4 mmHg u ostatních ({odkazy[1]}). '
           'Simulátor to přepočítává úměrou – je to odhad.</p>'
           f'<h3>Vláknina</h3><p>WHO radí aspoň 25 g denně ({w("strava", "WHO")}). Nejnižší riziko měli lidé s 25–29 g. Na každých 8 g denně navíc bylo riziko úmrtí nižší asi o 7 %, nemocí srdce o 19 % a cukrovky 2. typu o 15 % ({odkazy[2]}).</p>'
           f'<h3>Volné cukry</h3><p>Přidaný cukr, med, sirupy a džusy – ne cukr v čerstvém ovoci, zelenině a mléce. WHO radí méně než 10 % energie (při {E_txt} kcal asi {lim_c} g), ideálně pod 5 % (asi {ide_c} g); '
           f'víc souvisí se zubním kazem a vyšší váhou ({w("cukry", "WHO 2015")}). Když dospělí cukry omezili, zhubli v průměru o 0,8 kg ({odkazy[3]}).</p>'
           f'<h3>Ovoce a zelenina</h3><p>WHO radí aspoň 400 g denně ({w("strava", "WHO")}). Každých 200 g denně navíc souviselo s asi o 10 % nižším rizikem úmrtí, přínos rostl až do 800 g ({odkazy[4]}).</p>'
           f'<h3>Uzeniny</h3><p>Salám, párky, šunka, slanina a jiné uzené, nasolené nebo konzervované maso. Světový fond pro výzkum rakoviny radí jíst jich co nejméně, nebo vůbec – že způsobují rakovinu tlustého střeva, je podle něj prokázané ({w("wcrf", "WCRF")}). '
           f'Na každých 50 g denně navíc bylo riziko vyšší asi o 18 % ({odkazy[5]}). Je to poměr rizik: když je riziko nízké, i o 18 % vyšší zůstává nízké.</p>'
           '<h3>Je to odhad</h3><p>U vlákniny, ovoce, zeleniny a uzenin jde o souvislosti ve skupinách lidí, ne o důkaz příčiny – kdo jí víc vlákniny, žije často i jinak zdravěji. '
           'Sůl a nasycené tuky vycházejí z pokusů. Nejde o předpověď pro vás; stravu můžete probrat s lékařem nebo nutričním terapeutem.</p>'
           '</div></div></dialog>')
    return (f'<div class="panel" id="sim-jidlo"><div class="ph"><div><h2>Jídlo</h2></div>'
            '<div class="ck-akce"><button type="button" class="btn ghost sm ck-reset" hidden>Vrátit na výchozí</button>'
            f'<button type="button" class="btn ghost sm" aria-haspopup="dialog" onclick="document.getElementById(\'jd-dlg\').showModal()">{ikona("help")}<span>Jak to funguje</span></button></div></div>'
            + puvod_html
            + '<div class="ck-grid"><div class="ck-lev"><div class="ck-vysl" aria-live="polite">'
            '<div class="ck-hl"><span class="ck-pop">V doporučeném pásmu</span></div>'
            '<span class="kr-big"></span>'
            '<ul class="jd-list">' + "".join(f'<li class="jd-r-{k}"><span class="jd-h">{n} <span class="chip"></span></span><p class="jd-t"></p></li>' for k, n in radky) + '</ul></div>'
            '<p class="ck-tip">Žádná potravina není zakázaná. Záleží na tom, co jíte většinou – jeden dort ani jeden salát nic nezmění.</p>'
            '<p class="small sim-odk" style="margin:8px 0 0"><a href="jidelnicek.html#kolik">Kolik energie a bílkovin potřebujete vy&nbsp;→</a></p>'
            '</div><div class="ck-ovl">'
            + posuvnik("jd-t", "Nasycené tuky", "jd-tv", 5, 60, 1, zac("t", 22, 5, 60, 1), "g denně", ' <span class="jd-pod jd-tp"></span>')
            + posuvnik("jd-s", "Sůl", "jd-sv", 2, 15, 0.5, zac("s", 5, 2, 15, 0.5), "g denně")
            + posuvnik("jd-v", "Vláknina", "jd-vv", 5, 45, 1, zac("v", 27, 5, 45, 1), "g denně")
            + posuvnik("jd-c", "Volné cukry", "jd-cv", 0, 150, 5, zac("c", min(150, round(ide_c / 5) * 5), 0, 150, 5), "g denně")
            + posuvnik("jd-z", "Ovoce a zelenina", "jd-zv", 0, 1000, 50, zac("z", 400, 0, 1000, 50), "g denně")
            + posuvnik("jd-u", "Uzeniny", "jd-uv", 0, 150, 5, zac("u", 0, 0, 150, 5), "g denně")
            + '</div></div>' + dlg + mini_souhrn("sim-jidlo", "V pásmu")
            + f'<script type="application/json" class="jd-data">{data}</script>{JS_JIDLO}</div>')


def simulator_findrisc(findr, vaha, pas_cm, vyska, vek, pohl,zdroj_html="", zdroje_pas=("", ""), zdroj_pohyb="", kdy="", pohyb_min=None, vaha_d=None, pas_d=None):
    """Panel „Co kdyby…“ na stránce Rizika; prázdný řetězec, když chybí FINDRISC, váha, pas, výška nebo věk."""
    if not (findr and isinstance(vaha, (int, float)) and isinstance(pas_cm, (int, float)) and isinstance(vyska, (int, float)) and vek):
        return ""
    vst = findr.get("vstupy") or {}

    def body(k):
        m = re.search(r"→\s*(\d+)\s*$", str(vst.get(k, "")))
        return int(m.group(1)) if m else 0

    def zname(k, body_ne):   # 1 = ano (0 bodů), 0 = ne; neznámo → ano a poznámka
        m = re.search(r"→\s*(\d+)\s*$", str(vst.get(k, "")))
        return (1, False) if not m else ((0 if int(m.group(1)) >= body_ne else 1), True)
    pohyb, pohyb_z = zname("pohyb_30_min_denne", 2)
    zel, zel_z = zname("zelenina_ovoce_denne", 1)
    pm = cislo_z((pohyb_min or {}).get("hodnota"))
    if not pohyb_z and pm is not None:   # FINDRISC bez odpovědi → profil `pohyb_svizny_min_denne`
        pohyb, pohyb_z = (1 if pm >= 30 else 0), True
    # stáří údajů za hodnotou (váha, pas, svižný pohyb z profilu); u starších než rok výzva k novému měření
    st_v, st_p = stari_span(vaha_d), stari_span(pas_d)
    st_m = stari_span(pohyb_min.get("zjisteno")) if pm is not None and not zname("pohyb_30_min_denne", 2)[1] else ("", False)
    stare_f = st_v[1] or st_p[1] or st_m[1]
    pohyb_txt = ((f", <span>svižný pohyb {cislo(pm)} min denně</span>{st_m[0]}" if pm is not None and not zname("pohyb_30_min_denne", 2)[1]
                  else f", <span>pohyb 30 min denně: {'ano' if pohyb else 'ne'}</span>" if pohyb_z else "")
                 + (f", <span>zelenina nebo ovoce {'každý den' if zel else 'ne každý den'}</span>" if zel_z else ""))
    data = json.dumps({"vyska": vyska, "vek": vek, "pohl": pohl, "vaha": vaha, "pas": pas_cm, "pohyb": pohyb, "zel": zel,
                       "rodina": body("diabetes_v_rodine"), "tlak": body("leky_na_tlak"), "glyk": body("drive_vysoka_glykemie"),
                       "kg": PAS_NA_KG["zena" if pohl == "zena" else "muz"], "odch": PAS_ODCHYLKA})
    v_min, v_max = int(min(vaha - 25, 50)), int(max(vaha + 30, 120))
    p_min, p_max = int(min(pas_cm - 25, 65)), int(max(pas_cm + 30, 125))
    kg_txt = cislo(PAS_NA_KG["zena" if pohl == "zena" else "muz"])
    pasma = [("0–6", "nízké", "1 ze 100", "ok"), ("7–11", "mírně zvýšené", "4 ze 100", "mild"), ("12–14", "střední", "17 ze 100", "warn"),
             ("15–20", "vysoké", "33 ze 100", "bad"), ("21–26", "velmi vysoké", "50 ze 100", "crit")]
    dlg = ('<dialog class="dlg" id="ck-dlg" aria-labelledby="ck-dlg-h" onclick="if(event.target===this)this.close()"><div class="dlg-in">'
           '<div class="dlg-hl"><div><h2 id="ck-dlg-h">Jak simulátor funguje</h2><p class="small muted">Cukrovka – riziko cukrovky 2. typu v příštích 10 letech</p></div>'
           '' + DLG_X + '</div>'
           '<div class="ck-nav">'
           f'<h3>Co počítá</h3><p>Riziko cukrovky 2. typu v příštích 10 letech podle finského dotazníku FINDRISC{(" (" + zdroj_html + ")") if zdroj_html else ""}. '
           'Body se sčítají z věku, BMI, obvodu pasu, pohybu, zeleniny a ovoce, léků na tlak, dříve zjištěného vysokého cukru a cukrovky v rodině – celkem 0 až 26.</p>'
           '<table class="ck-pt"><thead><tr><th scope="col">Body</th><th scope="col">Riziko</th><th scope="col">Onemocní do 10 let asi</th></tr></thead><tbody>'
           + "".join(f'<tr><td class="num">{b}</td><td><span class="chip {c}"><i></i>{n}</span></td><td>{z}</td></tr>' for b, n, z, c in pasma)
           + '</tbody></table>'
           '<h3>Jak na to</h3><p>Posuňte váhu nebo pas, přepněte pohyb a zeleninu, nebo zvolte, v kolika letech – věk přidává body, i když se nic jiného nezmění. Čárkované kolečko na oblouku a značky „vaše váha“ a „váš pas“ '
           'u posuvníků ukazují, odkud simulace začíná. Tlačítko „Vrátit na výchozí“ vrátí všechno zpět.</p>'
           f'<h3>Pas a váha</h3><p>Pas se s váhou mění v průměru o {kg_txt} cm na kilo – tolik vychází z klinických studií hubnutí ({zdroje_pas[0]}). '
           f'Bez změny váhy ho posunete nejvýš o {PAS_ODCHYLKA} cm: tolik může ubrat pohyb, i když váha stojí ({zdroje_pas[1]}). '
           'U jednotlivých lidí se to liší o několik centimetrů.</p>'
           '<h3>Pohyb a zelenina</h3><p>Když je nemáte v datech, simulátor počítá s „Ano“. U pohybu je to světový průměr: dost se hýbe asi 7 z 10 dospělých '
           f'({zdroj_pohyb}). U zeleniny světový údaj nemáme. Nastavte, jak to opravdu máte – a řekněte to Claudovi, zapíše to.</p>'
           '<h3>Co změnit nejde</h3><p>Věk a cukrovka v rodině jsou v pruhu šedé. Přesto se vyplatí hlídat to, co ovlivnit jde.</p>'
           '<h3>Je to odhad</h3><p>Čísla platí pro skupiny lidí, ne přesně pro vás, a nejde o diagnózu. Vyšší skóre je důvod nechat si u praktického lékaře '
           'změřit cukr v krvi (glykémii).</p></div></div></dialog>')

    def seg(k, moznosti):
        return (f'<div class="ck-seg" role="group" data-k="{k}">'
                + "".join(f'<button type="button" data-v="{v}" aria-pressed="false">{t}</button>' for v, t in moznosti) + "</div>")
    tx = ('<div class="ck-tx" aria-hidden="true">'
          '<span data-k="f-vek">Věk</span><span data-k="f-bmi">BMI</span><span data-k="f-pas">Pas</span><span data-k="f-pohyb">Pohyb</span>'
          '<span data-k="f-zel">Zelenina a ovoce</span><span data-k="f-rodina">Cukrovka v rodině</span><span data-k="f-tlak">Léky na tlak</span>'
          '<span data-k="f-glyk">Dříve vysoký cukr</span>'
          '<span data-k="p1">nízké riziko</span><span data-k="p4">mírně zvýšené riziko</span><span data-k="p17">střední riziko</span>'
          '<span data-k="p33">vysoké riziko</span><span data-k="p50">velmi vysoké riziko</span>'
          '<span data-k="d-up">+<b data-v="a"></b> proti výchozímu</span><span data-k="d-down">−<b data-v="a"></b> proti výchozímu</span><span data-k="d-0">beze změny</span>'
          '<span data-k="t-pas-nad">Pas od <b data-v="a"></b> cm přidává 3 body – je to teď vaše největší páka.</span>'
          '<span data-k="t-pas-nad4">Pas nad <b data-v="a"></b> cm přidává 4 body (od <b data-v="c"></b> cm 3 body) – je to teď vaše největší páka.</span>'
          '<span data-k="t-pas-vaha"> Pod <b data-v="a"></b> cm se ale bez změny váhy nedostanete – posuňte i váhu.</span>'
          '<span data-k="t-pas-blizko">Hranice je <b data-v="a"></b> cm a chybí vám do ní jen <b data-v="b"></b> cm. Za ní přibudou 3 body – hlídejte hlavně pas.</span>'
          '<span data-k="t-pohyb">Denní pohyb aspoň 30 minut by vrátil 2 body.</span>'
          '<span data-k="t-bmi">Váha nad <b data-v="b"></b> kg (BMI 25) přidává body.</span>'
          '<span data-k="t-zel">Zelenina nebo ovoce každý den by vrátily 1 bod.</span>'
          '<span data-k="t-ok">Všechno, co můžete ovlivnit, máte teď na nule. Body tvoří jen věci, které změnit nejdou.</span>'
'</div>')
    return (f'<div class="panel" id="sim-cukrovka"><div class="ph"><div><h2>Cukrovka</h2></div>'
            '<div class="ck-akce"><button type="button" class="btn ghost sm ck-reset" hidden>Vrátit na výchozí</button>'
            f'<button type="button" class="btn ghost sm" aria-haspopup="dialog" onclick="document.getElementById(\'ck-dlg\').showModal()">{ikona("help")}<span>Jak to funguje</span></button></div></div>'
            + puvod(f'<span>váha {cislo(round(vaha))} kg</span>{st_v[0]}, <span>pas {cislo(round(pas_cm))} cm</span>{st_p[0]}, <span>věk {vek}</span>{pohyb_txt}.'
                    + (STARI_VETA if stare_f else ""),
                    "; ".join(([] if pohyb_z else ["pohyb – nastaveno „Ano“ podle světového průměru (tak to má 7 z 10 dospělých)"])
                              + ([] if zel_z else ["zelenina – nastaveno „Ano“ (světový průměr neznáme)"])) + ("." if not (pohyb_z and zel_z) else ""))
            + '<div class="ck-grid"><div class="ck-lev"><div class="ck-vysl" aria-live="polite">'
            '<div class="ck-hl"><span class="ck-pop">Riziko cukrovky</span><div class="ck-st"><span class="chip ck-p"></span></div></div>'
            '<div class="ck-g"><svg viewBox="0 0 200 172" aria-hidden="true"></svg><div class="ck-c"><span class="ck-n"></span><span class="ck-z">bodů z 26</span>'
            '<span class="chip ck-d" hidden></span></div></div>'
            # kolik ze 100 podle pásma FINDRISC: Teď (výchozí hodnoty) a Se změnami (posuvníky)
            + sto_box() + '<p class="small sto-v">Tolik lidí ze 100 s vašimi hodnotami onemocní do 10 let cukrovkou 2. typu. Počet se mění skokem, jen když body přejdou do jiného pásma.</p>'
            '<div class="ck-skl"><span class="ck-lt">Z čeho se body skládají</span>'
            '<div class="ck-bar" aria-hidden="true"></div><ul class="ck-leg"></ul></div>'
            '</div></div>'
            '<div class="ck-ovl">'
            f'<div class="ck-r"><div class="ck-l"><label for="ck-v">Váha</label><span class="ck-h"><b class="ck-vv"></b> kg<span class="ck-dl ck-vd"></span></span></div>'
            f'<div class="ck-sw"><input class="ck-s" type="range" id="ck-v" min="{v_min}" max="{v_max}" step="0.1" value="{round(vaha, 1)}"><span class="ck-dnes">vaše váha</span></div></div>'
            f'<div class="ck-r"><div class="ck-l"><label for="ck-pas">Obvod pasu</label><span class="ck-h"><b class="ck-pv"></b> cm<span class="ck-dl ck-pd"></span></span></div>'
            f'<div class="ck-sw"><input class="ck-s" type="range" id="ck-pas" min="{p_min}" max="{p_max}" step="1" value="{round(pas_cm)}"><span class="ck-dnes">váš pas</span><span class="ck-lim" role="status" aria-live="polite">{ikona("info")}<span class="ck-lim-n" data-k="t-lim-nah">Bez změny váhy pas nahoru jen o {PAS_ODCHYLKA}&nbsp;cm – pro víc posuňte i váhu.</span><span class="ck-lim-n" data-k="t-lim-dol">Bez změny váhy pas dolů jen o {PAS_ODCHYLKA}&nbsp;cm – pro víc posuňte i váhu.</span></span></div></div>'
            f'<div class="ck-r ck-inl"><div class="ck-l"><span class="ck-lt">Pohyb aspoň 30 minut denně</span></div>{seg("pohyb", [(0, "Ne"), (1, "Ano")])}</div>'
            f'<div class="ck-r ck-inl"><div class="ck-l"><span class="ck-lt">Zelenina nebo ovoce každý den</span></div>{seg("zel", [(0, "Ne"), (1, "Ano")])}</div>'
            f'<div class="ck-r"><div class="ck-l"><span class="ck-lt">Váš věk</span><span class="small muted">s věkem riziko roste</span></div>'
            f'{seg("roky", [(0, f"{vek} (dnes)"), (10, str(vek + 10)), (20, str(vek + 20)), (30, str(vek + 30))])}</div>'
            '<p class="ck-tip"></p></div></div>'
            + dlg + '<div class="ck-mini" aria-hidden="true"><b class="ck-mn"></b><span class="ck-mz">bodů</span><span class="chip ck-mp"></span><span class="chip ck-md" hidden></span></div>' + tx
            + f'<script type="application/json" id="ck-data">{data}</script>{JS_SIM}</div>')


def findrisc_skala(text):
    """FINDRISC 0–26 s pásmy (Lindström 2003, verze 0–26) a vyznačeným rozmezím bodů."""
    m = re.search(r"(\d+)\s*[–-]\s*(\d+)", text or "") or re.search(r"(\d+)", text or "")
    if not m:
        return ""
    a = int(m.group(1))
    b = int(m.group(2)) if m.lastindex and m.lastindex > 1 else a
    pasma = [(0, 7, "ok", "nízké"), (7, 12, "mild", "mírně zvýšené"), (12, 15, "warn", "střední"), (15, 21, "bad", "vysoké"), (21, 27, "crit", "velmi vysoké")]
    seg = "".join(f'<div class="seg {c}" style="flex:{d - o}" title="{o}–{d - 1} b.: {t}"></div>' for o, d, c, t in pasma)
    vlevo, sirka = a / 26 * 100, max((b - a) / 26 * 100, 1.5)
    return (f'<div class="skala"><div class="segs">{seg}</div><div class="znacka" style="left:{vlevo:.1f}%;width:{sirka:.1f}%"></div></div>'
            f'<div class="skala-osa"><span>0</span><span>7</span><span>12</span><span>15</span><span>21</span><span>26 b.</span></div>')


def whtr_skala(whtr, odhad=False):
    """Poměr pas/výška na stupnici 0,3–0,8 s pásmy NICE NG246 (zdravé 0,4–0,49, zvýšené 0,5–0,59, vysoké od 0,6)."""
    if not isinstance(whtr, (int, float)):
        return ""
    pasma = [(0.3, 0.4, "", "pod běžným rozmezím"), (0.4, 0.5, "ok", "zdravé"), (0.5, 0.6, "warn", "zvýšené riziko"), (0.6, 0.8, "bad", "vysoké riziko")]
    seg = "".join(f'<div class="seg {c}" style="flex:{round((d - o) * 100)}{"" if c else ";background:var(--line)"}" title="{cislo(o)}–{cislo(d)}: {t}"></div>'
                  for o, d, c, t in pasma)
    vlevo = (min(max(whtr, 0.3), 0.8) - 0.3) / 0.5 * 100
    return (f'<div class="skala" role="img" aria-label="poměr pas/výška {cislo(whtr)}{" (odhad)" if odhad else ""}"><div class="segs">{seg}</div>'
            f'<div class="znacka" style="left:calc({vlevo:.1f}% - 3px);width:6px"></div></div>'
            '<div class="skala-osa"><span>0,3</span><span>0,4</span><span>0,5</span><span>0,6</span><span>0,7</span><span>0,8</span></div>'
            '<p class="small muted" style="margin:4px 0 0">' + chip("zdravé 0,4–0,49", "ok") + " " + chip("zvýšené 0,5–0,59", "warn") + ' '
            '' + chip("vysoké od 0,6", "bad") + '</p>')


def denni_davka(x):
    """(složka, množství za den) pro doplněk: množství na jednotku × počet jednotek z dávkování (je-li jasný)."""
    n = 1.0
    davk, na = (x.get("davkovani") or "").lower(), (x.get("slozky_na") or "").lower()
    m = re.match(r"\s*(\d+(?:[.,]\d+)?)\s*(tob|kaps|tabl|kap|dávk|tbl|stück|hub)", davk)
    if m and any(k in na for k in ("tob", "kaps", "tabl", "kap", "dávk")):
        n = float(m.group(1).replace(",", "."))
    for s in x.get("slozky") or []:
        yield s, s["mnozstvi"] * n


# ---------- vzhled ----------
# Vnitřní posuvné oblasti (design.md „Posouvání uvnitř stránky“): jeden posuvník jako u obsahu stránky a nápověda
# posouvání = vyblednutí okraje (překryv v barvě podkladu, ne maska – ta by schovala okraj, zaoblení i stín).
EV_POSUVNE = (".side .navlist", ".mp-seznam", ".dlg", ".tw", ".mp-sh-obs", ".kl-ds", ".kl-alb-g", ".fk-odnes")
EV_FADE = EV_POSUVNE + (".ob .ob-karty", ".ck-tabs", ".kl-alb-f")   # pásy se skrytým posuvníkem: nápovědou je jen vyblednutí


def _posuvnik(sel):
    """Fluent posuvník: 12 px, bez šipek, průhledná dráha, palec jen při myši nad oblastí (třída .sb z JS)."""
    s = lambda suf: ",".join(x + suf for x in sel)
    c = "color-mix(in srgb,var(--ink-2) 55%,transparent)"
    return ("@supports not selector(::-webkit-scrollbar){" + s("") + "{scrollbar-width:thin;scrollbar-color:transparent transparent}"
            + s(":hover") + "{scrollbar-color:" + c + " transparent}}"
            + s("::-webkit-scrollbar") + "{width:12px;height:12px;background:transparent}"
            + s("::-webkit-scrollbar-button") + "{display:none;width:0;height:0}"
            + s("::-webkit-scrollbar-track") + "," + s("::-webkit-scrollbar-corner") + "{background:transparent}"
            + s("::-webkit-scrollbar-thumb") + "{background:transparent;border:3px solid transparent;border-radius:999px;background-clip:padding-box}"
            + s(".sb::-webkit-scrollbar-thumb") + "{background-color:" + c + "}")


# Vyblednutí: JS dá oblasti třídu evf-y (svisle) / evf-x (flex řádek) a evf-t/-b/-l/-r, když je tím směrem kam posouvat.
# Přechod = lepivé ::before/::after s nulovým vlivem na rozvržení (záporné okraje vyrovnají výšku/šířku, padding i gap).
CSS_EVF = (
    ".evf-y::before,.evf-y::after,.evf-x::before,.evf-x::after{content:'';position:sticky;z-index:3;display:block;flex:none;pointer-events:none;opacity:0;transition:opacity .15s}"
    # svisle: nulová výška a žádné okraje (v blokovém rozvržení by se záporné okraje slučovaly s okraji obsahu
    # a posunuly ho); přechod kreslí border-image-outset – kreslí mimo rámeček a neovlivní rozměry ani posouvání
    ".evf-y::before,.evf-y::after{height:0;border:0 solid;margin-left:calc(-1*var(--evf-pl,0px));margin-right:calc(-1*var(--evf-pr,0px))}"
    ".evf-y::before{top:var(--evf-top,0px);margin-bottom:calc(-1*var(--evf-gap,0px));border-image:linear-gradient(color-mix(in srgb,var(--evf-bg,var(--surface)) 92%,transparent),transparent) fill 0/0/0 0 48px 0}"
    ".evf-y::after{bottom:var(--evf-ib,0px);margin-top:calc(-1*var(--evf-gap,0px));border-image:linear-gradient(transparent,color-mix(in srgb,var(--evf-bg,var(--surface)) 92%,transparent)) fill 0/0/48px 0 0 0}"
    ".evf-x::before,.evf-x::after{width:40px;align-self:stretch;margin-top:calc(-1*var(--evf-pt,0px));margin-bottom:calc(-1*var(--evf-pb,0px))}"
    ".evf-x::before{left:0;margin-left:calc(-1*var(--evf-pl,0px));margin-right:calc(var(--evf-pl,0px) - 40px - var(--evf-gap,0px));background:linear-gradient(to right,color-mix(in srgb,var(--evf-bg,var(--surface)) 92%,transparent),transparent)}"
    ".evf-x::after{right:0;margin-left:calc(var(--evf-pr,0px) - 40px - var(--evf-gap,0px));margin-right:calc(-1*var(--evf-pr,0px));background:linear-gradient(to left,color-mix(in srgb,var(--evf-bg,var(--surface)) 92%,transparent),transparent)}"
    ".evf-y.evf-t::before,.evf-y.evf-b::after,.evf-x.evf-l::before,.evf-x.evf-r::after{opacity:1}"
    ".evf-s{overscroll-behavior:contain}"
    "@media (prefers-reduced-motion:reduce){.evf-y::before,.evf-y::after,.evf-x::before,.evf-x::after{transition:none}}"
    "@media print{.evf-y::before,.evf-y::after,.evf-x::before,.evf-x::after{display:none}}"
    "@media (min-width:901px){" + _posuvnik(("main",)) + "}"
    "@media (hover:hover) and (pointer:fine){" + _posuvnik(EV_POSUVNE) + "}"
)
JS_EVF = (r"""/* posuvník jen u oblasti pod myší, kterou by kolečko posunulo (vždy jen jeden): Chrome posuvník po :hover nepřekreslí, po změně třídy ano */
(function(){const S='""" + ",".join(("main",) + EV_POSUVNE) + r"""';
const jde=e=>e.scrollHeight>e.clientHeight+1||e.scrollWidth>e.clientWidth+1;document.addEventListener('mouseover',ev=>{const t=ev.target;if(!t.closest)return;let c=t.closest(S);while(c&&!jde(c))c=c.parentElement&&c.parentElement.closest(S);document.querySelectorAll('.sb').forEach(e=>{if(e!==c)e.classList.remove('sb')});if(c)c.classList.add('sb')});
document.documentElement.addEventListener('mouseleave',()=>document.querySelectorAll('.sb').forEach(e=>e.classList.remove('sb')))})();
/* nápověda posouvání: vyblednutí okraje jen tím směrem, kam je co posouvat (scroll + ResizeObserver; CSS_EVF) */
(function(){const SEL='""" + ",".join(EV_FADE) + r"""',V=new Set(),px=v=>parseFloat(v)||0;
const barva=el=>{for(let e=el;e;e=e.parentElement){const c=getComputedStyle(e).backgroundColor;if(c&&c!=='transparent'&&!/^rgba\(.*,\s*0\)$|\/\s*0\)$/.test(c))return c}return ''};
const u=el=>{const x=el.__evf==='x',m=x?el.scrollWidth-el.clientWidth:el.scrollHeight-el.clientHeight,p=x?Math.abs(el.scrollLeft):el.scrollTop;
 el.classList.toggle('evf-s',m>1);el.classList.toggle(x?'evf-l':'evf-t',p>(el.__evfA||0)+2);el.classList.toggle(x?'evf-r':'evf-b',m-p>(el.__evfB||0)+2)};
function styl(el){const s=getComputedStyle(el),a=/flex/.test(s.display)&&/row/.test(s.flexDirection)&&s.flexWrap==='nowrap'?'x':'y',st=el.style;
 if(el.__evf!==a){el.classList.remove('evf-x','evf-y','evf-t','evf-b','evf-l','evf-r');el.classList.add('evf-'+a);el.__evf=a}
 ['Top','Right','Bottom','Left'].forEach((k,i)=>st.setProperty('--evf-p'+'trbl'[i],px(s['padding'+k])+'px'));
 /* prázdný padding (i ten, na který přichytí scroll-snap) není obsah – nápověda až za ním */
 el.__evfA=px(a==='x'?s.paddingLeft:s.paddingTop);el.__evfB=a==='x'?px(s.paddingRight):Math.max(0,px(s.paddingBottom)-px(getComputedStyle(el,'::after').bottom));
 st.setProperty('--evf-gap',(/flex|grid/.test(s.display)?px(a==='x'?s.columnGap:s.rowGap):0)+'px');
 const b=barva(el);if(b)st.setProperty('--evf-bg',b);
 const h=el.querySelector(':scope>.dlg-in>.dlg-hl');st.setProperty('--evf-top',(h&&getComputedStyle(h).position==='sticky'?h.offsetHeight:0)+'px');u(el)}
const RO=new ResizeObserver(es=>{const z=new Set();es.forEach(e=>z.add(e.target.__evfP||e.target));z.forEach(el=>{if(el.isConnected)styl(el)})});
const sled=el=>[...el.children].forEach(c=>{if(!c.__evfP){c.__evfP=el;RO.observe(c)}});
const MO=new MutationObserver(ms=>ms.forEach(m=>{sled(m.target);u(m.target)}));
function init(el){if(V.has(el))return;V.add(el);el.addEventListener('scroll',()=>u(el),{passive:true});RO.observe(el);sled(el);MO.observe(el,{childList:true});styl(el)}
const vse=()=>{V.forEach(el=>{if(!el.isConnected){V.delete(el);RO.unobserve(el)}});document.querySelectorAll(SEL).forEach(init)};
const rezim=()=>{V.forEach(el=>{if(el.isConnected)styl(el)});setTimeout(()=>V.forEach(el=>{if(el.isConnected)styl(el)}),700)};
vse();document.addEventListener('DOMContentLoaded',vse);document.addEventListener('evido-nova',vse);
new MutationObserver(rezim).observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']});
matchMedia('(prefers-color-scheme: dark)').addEventListener('change',rezim)})();""")


CSS = """
/* Layout: aplikace s bočním menu (desktop) / horní lištou (mobil); obsah v kartách, souhrn nad detailem. */
:root{
 --bg:#eef3f2;--bg-out:#dde6e4;--surface:#ffffff;--surface-2:#f4f8f7;--ink:#13201f;--ink-2:#556664;--line:#d9e3e1;
 --accent:#0d7a72;--accent-ink:#ffffff;--accent-soft:#dcefec;--tep:#0fa394;
 --ok:#18703f;--ok-soft:#e1f3e8;--mild:#7c8a12;--mild-soft:#f1f4d8;--susp:#6b5ca5;--warn:#935400;--warn-soft:#fbeedb;--bad:#b8342f;--bad-soft:#fbe4e2;--crit:#8e1f2b;
 --band:rgba(31,138,79,.10);--shadow:0 0 2px rgba(0,0,0,.12),0 2px 4px rgba(0,0,0,.14);--shadow8:0 0 2px rgba(0,0,0,.12),0 4px 8px rgba(0,0,0,.14);
 --c0:#0d7a72;--c1:#3b63c4;--c2:#a14fb3;--c3:#c4672b;--c4:#2f8f3e;--c5:#b8456a;--c6:#5b6ad0;--c7:#8a7a16;
 --f-display:"Space Grotesk","Segoe UI",system-ui,sans-serif;--f-body:"IBM Plex Sans","Segoe UI",system-ui,sans-serif;--f-mono:"IBM Plex Mono",ui-monospace,Consolas,monospace;
 --r:12px;color-scheme:light}
@media screen and (prefers-color-scheme:dark){:root:not([data-theme="light"]){
 --bg:#0c1413;--bg-out:#060b0a;--surface:#131e1d;--surface-2:#182624;--ink:#e2ebe9;--ink-2:#93a6a3;--line:#243433;
 --accent:#4cc3b3;--accent-ink:#06201d;--accent-soft:#163a35;--tep:#8fe0d6;
 --ok:#56c788;--ok-soft:#163323;--mild:#c4cf5a;--mild-soft:#2c3014;--susp:#ab9ee6;--warn:#e9a64a;--warn-soft:#3a2a12;--bad:#ff8077;--bad-soft:#3d1c1a;--crit:#ff5c6c;
 --band:rgba(86,199,136,.12);--shadow:0 0 2px rgba(0,0,0,.24),0 2px 4px rgba(0,0,0,.28);--shadow8:0 0 2px rgba(0,0,0,.24),0 4px 8px rgba(0,0,0,.28);
 --c0:#4cc3b3;--c1:#7d9cf0;--c2:#d18ae0;--c3:#eb9a63;--c4:#6fcb7c;--c5:#ea86a6;--c6:#99a3f2;--c7:#d4c35a;color-scheme:dark}}
@media screen{:root[data-theme="dark"]{--tep:#8fe0d6;--bg:#0c1413;--bg-out:#060b0a;--surface:#131e1d;--surface-2:#182624;--ink:#e2ebe9;--ink-2:#93a6a3;--line:#243433;
 --accent:#4cc3b3;--accent-ink:#06201d;--accent-soft:#163a35;--ok:#56c788;--ok-soft:#163323;--mild:#c4cf5a;--mild-soft:#2c3014;--susp:#ab9ee6;--warn:#e9a64a;--warn-soft:#3a2a12;
 --bad:#ff8077;--bad-soft:#3d1c1a;--crit:#ff5c6c;--band:rgba(86,199,136,.12);--shadow:0 0 2px rgba(0,0,0,.24),0 2px 4px rgba(0,0,0,.28);--shadow8:0 0 2px rgba(0,0,0,.24),0 4px 8px rgba(0,0,0,.28);
 --c0:#4cc3b3;--c1:#7d9cf0;--c2:#d18ae0;--c3:#eb9a63;--c4:#6fcb7c;--c5:#ea86a6;--c6:#99a3f2;--c7:#d4c35a;color-scheme:dark}}
*{box-sizing:border-box}html,body{margin:0}[hidden]{display:none!important}
/* vysvětlivky: tečkované podtržení, krátký popis při najetí / fokusu, klik → slovníček */
.term{color:inherit;text-decoration-line:underline;text-decoration-style:solid;text-decoration-color:var(--ink-2);text-decoration-color:color-mix(in srgb,var(--ink-2) 50%,transparent);text-underline-offset:3px;text-decoration-thickness:1px;position:relative;cursor:help}
.term:hover,.term:focus-visible,.term.open{color:var(--accent);text-decoration-color:var(--accent);text-decoration-style:dotted;text-decoration-thickness:2px}
.bez-pojmu .term.sl{text-decoration:none;cursor:inherit;pointer-events:none}.bez-pojmu .term.sl::after{content:none!important}
.term:hover::after,.term:focus-visible::after{content:attr(data-tip);position:absolute;left:var(--tip-x,0px);top:calc(100% + 4px);z-index:40;width:max-content;max-width:min(300px,80vw);
 background:var(--ink);color:var(--surface);font:500 .75rem/1.4 var(--f-body);padding:8px 10px;border-radius:4px;box-shadow:var(--shadow8);white-space:normal;text-transform:none;letter-spacing:0;pointer-events:none}
/* kondice */
.kondice{display:flex;flex-direction:column;gap:12px}.k-head{display:flex;flex-wrap:wrap;align-items:baseline;gap:6px 12px}
.k-num{font-family:var(--f-display);font-size:2.5rem;font-weight:700;line-height:1;font-variant-numeric:tabular-nums}.k-num small{font-size:1rem;color:var(--ink-2);font-weight:500}
.k-bar{display:flex;gap:4px;height:14px}.k-bar span{flex:1;border-radius:4px;background:var(--line);position:relative}
.k-bar span.ok{background:var(--ok)}.k-bar span.warn{background:var(--warn)}.k-bar span.bad{background:var(--bad)}
.k-items{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:6px 16px;list-style:none;margin:0;padding:0}
.k-items li{display:flex;gap:8px;align-items:baseline;font-size:.875rem}.k-items li i{width:9px;height:9px;border-radius:4px;flex:none;transform:translateY(1px)}
.k-items li i.ok{background:var(--ok)}.k-items li i.warn{background:var(--warn)}.k-items li i.bad{background:var(--bad)}.k-items li i.neutral{background:var(--line)}
.k-items li span{color:var(--ink-2)}
/* rizika */
.risk{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(320px,100%),1fr));gap:16px}.risk .panel{display:flex;flex-direction:column;gap:8px}.risk .panel p{margin:0;font-size:.875rem}
.risk .co{background:var(--surface-2);border-radius:8px;padding:8px 10px;font-size:.875rem}
.osa-r{list-style:none;margin:0;padding:0 0 0 16px;border-left:2px solid var(--line);display:flex;flex-direction:column;gap:12px}
.osa-r li{position:relative}.osa-r li::before{content:"";position:absolute;left:-25px;top:6px;width:12px;height:12px;border-radius:50%;background:var(--accent);box-shadow:0 0 0 4px var(--surface)}
.osa-r li.dnes::before{background:var(--warn)}.osa-r b.num{display:inline-block;min-width:92px}
/* slovníček */
.slovnik{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(300px,100%),1fr));gap:12px}.slovnik .panel{padding:12px 16px;scroll-margin-top:20px}
.slovnik .panel:target{border-color:var(--accent);box-shadow:0 0 0 3px var(--accent-soft)}.slovnik p{margin:4px 0 0;font-size:.875rem}
body{background:var(--bg);color:var(--ink);font:16px/1.5 var(--f-body);-webkit-font-smoothing:antialiased}
a{color:var(--accent);text-underline-offset:2px}a:focus-visible,button:focus-visible,input:focus-visible,summary:focus-visible{outline:2px solid var(--accent);outline-offset:2px;border-radius:4px}
h1,h2,h3{font-family:var(--f-display);letter-spacing:-.01em;text-wrap:balance;margin:0}
h1{font-size:2rem;font-weight:700;line-height:1.2}h2{font-size:1.25rem;font-weight:600}h3{font-size:1rem;font-weight:600}
.mono{font-family:var(--f-mono);font-variant-numeric:tabular-nums}.num{font-variant-numeric:tabular-nums}
.muted{color:var(--ink-2)}.small{font-size:.875rem}.eyebrow{font-size:.75rem;color:var(--ink-2);font-weight:600}
/* aplikace */
.app{display:grid;grid-template-columns:248px minmax(0,1fr);min-height:100vh}
.side{position:sticky;top:0;height:100vh;overflow:hidden;background:var(--surface);border-right:1px solid var(--line);padding:12px 12px 10px;display:flex;flex-direction:column;gap:8px}
.side .navlist{flex:1 1 auto;min-height:0;overflow-y:auto;margin:0 -12px;padding:0 12px}   /* malá obrazovka: posouvá se jen seznam, patička zůstane */
.brand{display:flex;flex-direction:column;gap:4px;padding:0 8px;color:var(--ink)}
.brand .row{display:flex;align-items:baseline;gap:10px}
.brand .wm{display:flex;align-items:baseline;gap:8px;text-decoration:none;color:inherit;font-family:"Segoe UI",system-ui,-apple-system,"Helvetica Neue",Arial,sans-serif;text-transform:lowercase;white-space:nowrap}
.brand{--wm:28px}.brand b{font-weight:700;font-size:var(--wm);line-height:1}.brand small{font-weight:600;font-size:14px;color:var(--ink-2)}
/* tep: zub má pevnou velikost, čára za ním se jen prodlužuje (netloustne) */
.brand .tep{display:flex;align-items:center;font-size:var(--wm);height:.818em;margin:-.18em 0 0;overflow:hidden}.brand .tep svg{display:block;height:100%;width:2.6em;flex:none;overflow:visible;fill:none;stroke:var(--tep);stroke-width:3px;stroke-linecap:round;stroke-linejoin:round}

/* lupa (jen telefon): spodek kresby na účaří nápisu; neviditelná plocha pro prst 44 px */
.lupa{display:none;position:relative;margin-left:auto;padding:0;border:0;background:none;color:var(--ink);cursor:pointer;align-items:baseline;gap:6px;font:inherit;font-size:.875rem;font-weight:600;align-self:baseline}.lupa svg{align-self:center}
.lupa svg{display:block;width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:2.2;stroke-linecap:round}.lupa::after{content:"";position:absolute;inset:-12px}
.hledat-ok{display:none;align-items:center;flex:none;border:0;border-radius:4px;background:var(--accent);color:var(--accent-ink);font:inherit;font-size:.875rem;font-weight:600;padding:0 12px;min-height:36px;cursor:pointer}.hledat-ok:focus-visible{outline:2px solid var(--ink);outline-offset:2px}.zrusit{display:none;border:0;background:none;color:var(--accent);font:inherit;font-weight:600;padding:8px 2px;cursor:pointer}
.side form{position:relative;margin:0 8px}.side form svg{position:absolute;left:10px;top:50%;transform:translateY(-50%);width:17px;height:17px}
.side input{width:100%;height:32px;padding:4px 10px 4px 32px;border:1px solid var(--line);border-radius:8px;background:var(--surface-2);color:var(--ink);font:inherit;font-size:.875rem}
.navlist{display:flex;flex-direction:column;gap:0}
.navlist a{display:flex;gap:12px;align-items:center;min-height:36px;padding:4px 10px;border-radius:8px;color:var(--ink-2);text-decoration:none;font-weight:500}
.side .navlist a{flex:1 1 0;min-height:28px;max-height:38px;padding-block:0;border-block:2px solid transparent;background-clip:padding-box}.navlist a:hover{background:var(--surface-2);color:var(--ink)}.navlist a.on{background:var(--accent-soft);color:var(--ink)}.navlist a.on .ico{stroke:var(--accent)}
.ico{width:19px;height:19px;stroke:currentColor;stroke-width:1.8;fill:none;stroke-linecap:round;stroke-linejoin:round;flex:none}
.side-foot{flex:none;font-size:.75rem;color:var(--ink-2);padding:8px 4px 0;line-height:1.5;border-top:1px solid var(--line);display:flex;flex-direction:column;gap:6px}
.zdroje-s{font-size:.875rem;color:var(--ink-2);margin:6px 0 0}.zdroje-s>span{font-weight:600}.zdroje-s ul{margin:2px 0 0;padding-left:16px}.zdroje-s li{margin:2px 0}
.dg-pryc .dg-nm{color:var(--ink-2)}
.samo-g{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(260px,100%),1fr));gap:12px}.samo{border:1px solid var(--line);border-radius:12px;padding:12px 12px}.samo h3{margin:0 0 6px;font-size:1rem}.samo p{margin:0 0 8px}
.side-foot a{color:var(--ink-2);text-decoration:none}.side-foot a:hover,.side-foot a.on{color:var(--ink)}
.pata-radek{display:flex;align-items:center;gap:8px}.pata-ikony{display:flex;flex:1;justify-content:space-evenly;gap:4px}
.pata-ikony a{display:grid;place-items:center;width:34px;height:34px;border-radius:8px;border:1px solid var(--line)}.pata-ikony a:hover,.pata-ikony a.on{background:var(--surface-2);color:var(--ink)}.pata-ikony .ico{width:17px;height:17px}
@media screen and (min-width:901px) and (max-height:900px){.side .navlist a{font-size:.875rem}.side .navgroup{padding-top:8px;padding-bottom:2px;margin-top:4px}}@media screen and (min-width:901px) and (max-height:760px){.side{padding-top:12px;gap:6px}.side .navgroup{padding-top:6px;margin-top:2px}.navlist>.navgroup:first-child{margin-top:0}.pata-ikony a{width:30px;height:30px}.side-foot{gap:4px;padding-top:6px}}@media screen and (min-width:901px) and (max-height:800px){.side .navlist a{min-height:24px}.side .navgroup{padding-top:3px;padding-bottom:1px;margin-top:0;line-height:15px}}@media screen and (min-width:901px) and (max-height:740px){.side .navgroup{font-size:0;line-height:0;padding:0;margin:4px -12px}.side form{display:none}.side.hledam form{display:block}.side .lupa{display:inline-flex}.side .lupa span{display:none}.side.hledam .lupa{display:none}.brand{--wm:24px}.brand small{font-size:12px}}@media screen and (min-width:901px) and (max-height:700px){.side{padding:8px 10px 6px;gap:4px}.side .navgroup{margin:2px -12px}.brand{--wm:20px;gap:2px}.side-foot{padding-top:4px;gap:0}.pata-ikony a{width:28px;height:28px;border-color:transparent}.pata-ikony .ico{width:16px;height:16px}}   /* 1366 × 760: celé menu bez posouvání; pod 740 px nadpisy skupin jen jako čára a hledání jako lupa (24 px = minimum cíle WCAG 2.2) */
.side-foot .dot{display:inline-block;width:7px;height:7px;border-radius:50%;background:var(--ok);margin-right:6px}
main{min-width:0;padding-block:28px 64px;padding-left:max(28px,env(safe-area-inset-left,0px));padding-right:max(28px,env(safe-area-inset-right,0px))}
.wrap{max-width:1180px;margin:0 auto;display:flex;flex-direction:column;gap:20px}
.head{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:flex-end;gap:8px 20px}.head p{margin:4px 0 0;color:var(--ink-2)}
h1.bc .bc-r{color:var(--ink-2);text-decoration:none;border-radius:8px;padding:0 4px;margin-left:-4px}h1.bc .bc-r:hover{background:var(--surface-2);color:var(--ink)}h1.bc .bc-r:focus-visible{outline:2px solid var(--ink);outline-offset:0}
h1.bc .bc-o{display:inline-block;color:var(--ink-2);margin:0 .15em;vertical-align:middle;line-height:0}h1.bc .bc-o .ico{width:.7em;height:.7em}
h1.bc-1{display:flex;align-items:center;min-width:0;white-space:nowrap}h1.bc-1 .bc-r,h1.bc-1 .bc-o{flex:none}h1.bc-1 .bc-t{min-width:0;overflow:hidden;text-overflow:ellipsis}.head:has(h1.bc-1)>div{min-width:0;flex:1 1 auto}.head:has(.sh-tb){flex-wrap:nowrap}.head:has(.sh-tb)>div{min-width:0;flex:1 1 auto}.sh-tb{flex:none}@media (max-width:900px){.sh-tb{display:none!important}}@media (max-width:1199px){.sh-tb{min-width:44px;min-height:44px;padding:0;justify-content:center}.sh-tb span{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}}
/* karty a mřížky */
.panel{background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:16px 20px;box-shadow:var(--shadow);min-width:0}
.panel>h2,.panel>.ph{margin-bottom:12px}.ph{display:flex;justify-content:space-between;align-items:baseline;gap:10px}
.g2{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:16px}.g3{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px}
.g-main{display:grid;grid-template-columns:minmax(0,1.6fr) minmax(0,1fr);gap:16px;align-items:start}
.stack{display:flex;flex-direction:column;gap:16px}.str-p>.panel+.panel{margin-top:20px}
/* dlaždice */
.tiles{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px}
.tile{background:var(--surface);border:1px solid var(--line);border-radius:var(--r);padding:12px 16px;box-shadow:var(--shadow);display:flex;flex-direction:column;gap:2px;min-width:0}
.tile .v{font-family:var(--f-display);font-size:2rem;font-weight:600;line-height:1.15;font-variant-numeric:tabular-nums}.tile .v small{font-size:1rem;color:var(--ink-2);font-weight:500;margin-left:4px}
.tile .d{font-size:.875rem;color:var(--ink-2)}.tile .spark{margin-top:6px}
/* čipy */
.chip{display:inline-flex;align-items:center;gap:6px;font-size:.75rem;font-weight:600;padding:2px 8px;border-radius:99px;white-space:nowrap;background:var(--surface-2);color:var(--ink-2);border:1px solid var(--line)}@media (max-width:399px){.chip{max-width:100%;white-space:normal;overflow-wrap:anywhere}}   /* dlouhý štítek („naposledy …, příště v plánu …“) se na úzkém telefonu zalomí, nepřeteče */
.chip i{width:7px;height:7px;border-radius:50%;background:currentColor;display:inline-block}
.chip.ok{background:var(--ok-soft);color:var(--ok);border-color:transparent}.chip.warn{background:var(--warn-soft);color:var(--warn);border-color:transparent}
.chip.bad{background:var(--bad-soft);color:color-mix(in srgb,var(--bad) 85%,var(--ink));border-color:transparent}.chip.accent{background:var(--accent-soft);color:color-mix(in srgb,var(--accent) 85%,var(--ink));border-color:transparent}
.c0{--odd:var(--c0)}.c1{--odd:var(--c1)}.c2{--odd:var(--c2)}.c3{--odd:var(--c3)}.c4{--odd:var(--c4)}.c5{--odd:var(--c5)}.c6{--odd:var(--c6)}.c7{--odd:var(--c7)}
.chip.susp{background:color-mix(in srgb,var(--susp) 14%,var(--surface));color:color-mix(in srgb,var(--susp) 80%,var(--ink));border-color:transparent}.chip.odd{color:color-mix(in srgb,var(--odd) 75%,var(--ink));background:var(--surface);border-color:var(--line)}
/* seznamy */
.list{list-style:none;margin:0;padding:0}.list>li{display:flex;gap:12px;align-items:flex-start;padding:12px 0;border-top:1px solid var(--line)}
/* dlouhé slovo (DOI, URL, název) se zalomí uvnitř položky / hlavičky, místo aby stránku roztáhlo do šířky */
main{overflow-wrap:break-word}html[lang=de] main :is(p,li,td,dd,label,.small,h2,h3){hyphens:auto}   /* dlouhá německá složená slova se dělí podle slabik, nepřetékají */
.list>li>*,.head>div{min-width:0}.list>li:first-child{border-top:0;padding-top:2px}
.list .when{min-width:112px;display:flex;flex-direction:column;align-items:flex-start;gap:4px}.list .when b{font-size:.875rem;font-weight:600;font-variant-numeric:tabular-nums;white-space:nowrap}
.zpr.plain::before{display:none}
.rec{display:flex;flex-direction:column;gap:6px;padding:12px 0 12px 12px;border-top:1px solid var(--line);border-left:4px solid transparent}.rec:first-child{border-top:0;padding-top:0}
.rec h3{display:flex;flex-wrap:wrap;gap:8px;align-items:center}.rec p{margin:0}
details summary{cursor:pointer;color:var(--ink-2);font-size:.875rem;list-style:none}details summary::-webkit-details-marker{display:none}details summary::before{content:"";display:inline-block;width:6px;height:6px;margin:0 8px 2px 2px;border-right:2px solid currentColor;border-bottom:2px solid currentColor;transform:rotate(-45deg);transition:transform .15s}details[open] summary::before{transform:rotate(45deg)}
/* tabulky */
.tw{overflow-x:auto;position:relative;display:flex}.tw>table{flex:none}.tw td.dl{min-width:14em}table{border-collapse:collapse;width:100%;font-size:.875rem}th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top}
th{color:var(--ink-2);font-weight:600;font-size:.75rem;}td.num{white-space:nowrap}
tr.mimo td.hv{color:var(--warn);font-weight:600}
/* grafy */
svg.graf{width:100%;height:auto;display:block}.pasmo{fill:var(--band)}.pasmo-t{fill:var(--ok);font:600 9.5px var(--f-body);opacity:.8}.mrizka{stroke:var(--line);stroke-dasharray:2 4}
.plocha{fill:var(--accent);opacity:.09}.cara{fill:none;stroke:var(--accent);stroke-width:2.2;stroke-linejoin:round;stroke-linecap:round}
.bod{fill:var(--surface);stroke:var(--accent);stroke-width:2}.bod.posl{fill:var(--accent)}.bod.mimo{stroke:var(--warn)}.bod.mimo.posl{fill:var(--warn)}
.osa{fill:var(--ink-2);font:12px var(--f-mono)}.hodn{fill:var(--ink-2);font:12px var(--f-mono)}.hodn.posl{fill:var(--ink);font-weight:600;font-size:12px}
svg.spark{width:100%;height:36px}
/* laboratoř */
.labs{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(330px,100%),1fr));gap:16px}
.lab-top{display:flex;justify-content:space-between;align-items:flex-start;gap:10px;margin-bottom:6px}
.lab-v{font-family:var(--f-display);font-size:1.75rem;font-weight:600;font-variant-numeric:tabular-nums;line-height:1.1}.lab-v small{font-size:.875rem;color:var(--ink-2);font-weight:500;margin-left:4px}
/* časová osa zpráv */
.filtry{display:flex;flex-wrap:wrap;gap:8px}.filtry button{font:inherit;font-size:.875rem;font-weight:500;display:inline-flex;align-items:center;gap:8px;border:1px solid var(--line);background:var(--surface);color:var(--ink);border-radius:99px;padding:4px 12px;cursor:pointer}
.filtry button i{width:8px;height:8px;border-radius:50%;background:var(--odd,var(--ink-2))}.filtry button .n{color:var(--ink-2);font-family:var(--f-mono);font-size:.75rem}
.filtry button.on{background:var(--ink);color:var(--surface);border-color:var(--ink)}.filtry button.on .n{color:inherit;opacity:.7}.filtry button:disabled{color:var(--ink-2);background:var(--surface-2);border-style:dashed;cursor:default}
.lab-rcv{margin:6px 0 0;color:var(--ink-2)}.lab-rcv .chip{margin-right:4px}.lab-rcv>span:not(.chip)+span{display:block;margin-top:2px}
.rok{display:grid;grid-template-columns:72px minmax(0,1fr);gap:0 16px}.rok>h2{font-family:var(--f-mono);font-size:1rem;color:var(--ink-2);padding-top:12px;position:sticky;top:10px;align-self:start}
.osa-z{border-left:2px solid var(--line);padding-left:20px;display:flex;flex-direction:column;gap:10px;padding-block:10px}
.zpr{position:relative;display:block;background:var(--surface);border:1px solid var(--line);border-radius:12px;padding:12px 16px;text-decoration:none;color:var(--ink);box-shadow:var(--shadow);transition:border-color .15s,transform .15s}
.zpr:hover{border-color:var(--odd);transform:translateX(2px)}.zpr::before{content:"";position:absolute;left:-30px;top:17px;width:12px;height:12px;border-radius:50%;background:var(--odd);box-shadow:0 0 0 4px var(--bg)}
.zpr .hl{display:flex;flex-wrap:wrap;gap:6px 12px;align-items:center;margin-bottom:4px}.zpr .hl b{font-variant-numeric:tabular-nums;font-size:.875rem;font-weight:600;color:var(--ink-2)}
.zpr p{margin:0;font-size:.875rem;color:var(--ink-2);display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
/* detail zprávy */
.prepis{font-size:.875rem}.prepis h2,.prepis h3{margin:16px 0 6px}.prepis p,.prepis ul{}
.btn{display:inline-flex;align-items:center;gap:8px;background:var(--accent);color:var(--accent-ink);text-decoration:none;font-weight:600;padding:8px 12px;border-radius:8px;font-size:.875rem;border:0;cursor:pointer;font-family:inherit}
.btn svg{stroke:currentColor}.btn.ghost{background:var(--surface-2);color:var(--ink);border:1px solid var(--line)}
.btn-row{display:flex;flex-wrap:wrap;align-items:center;gap:8px}.btn-row>.btn{height:40px;box-sizing:border-box}
.btn{transition:background-color .15s,border-color .15s}.btn:hover{background:color-mix(in srgb,var(--accent) 88%,var(--ink))}.btn:active{background:color-mix(in srgb,var(--accent) 78%,var(--ink))}.btn.ghost:hover{background:color-mix(in srgb,var(--ink) 6%,var(--surface-2));border-color:color-mix(in srgb,var(--ink) 25%,var(--line))}.btn.ghost:active{background:color-mix(in srgb,var(--ink) 10%,var(--surface-2))}.btn:focus-visible{outline:2px solid var(--ink);outline-offset:2px}@media (prefers-reduced-motion:reduce){.btn{transition:none}}
.back{display:inline-flex;gap:6px;align-items:center;color:var(--ink-2);text-decoration:none;font-size:.875rem}
dl.kv{display:grid;grid-template-columns:auto minmax(0,1fr);gap:0 16px;margin:0}dl.kv dt{color:var(--ink-2);font-size:.875rem}dl.kv dd{margin:0}
/* skóre */
.skala{position:relative;margin-top:10px}.segs{display:flex;height:10px;border-radius:99px;overflow:hidden;gap:2px}
.seg.ok{background:var(--ok)}.seg.mild{background:var(--mild)}.seg.warn{background:var(--warn)}.seg.bad{background:var(--bad)}.seg.crit{background:var(--crit)}.seg{opacity:.35}
.znacka{position:absolute;top:-4px;height:18px;border:2.5px solid var(--ink);border-radius:4px;background:transparent}
.skala-osa{display:flex;justify-content:space-between;font:12px var(--f-mono);color:var(--ink-2);margin-top:6px}
.score{padding:12px 0;border-top:1px solid var(--line)}.score:first-of-type{border-top:0;padding-top:0}.score .sv{font-family:var(--f-display);font-weight:600;font-size:1.25rem}
/* doplňky */
.dn{display:grid;grid-template-columns:120px minmax(0,1fr)}.dn-c{position:relative;padding:14px 20px 14px 0;color:var(--ink-2);font-size:.875rem;font-weight:600}.dn-c::after{content:"";position:absolute;right:-1px;top:0;bottom:0;width:2px;background:var(--line)}.dn-c::before{content:"";position:absolute;right:-6px;top:20px;width:12px;height:12px;border-radius:50%;background:var(--accent);z-index:1}.dn>.dn-c:first-child::after{top:20px}.dn>.dn-c:nth-last-child(2)::after{bottom:auto;height:26px}.dn>.dn-c:first-child:nth-last-child(2)::after{display:none}.dn-s{padding:4px 0 4px 24px;border-bottom:1px solid var(--line)}.dn-s:last-child{border-bottom:0}.dn-r{display:grid;grid-template-columns:minmax(0,1fr) auto auto;align-items:center;gap:4px 16px;padding:8px 0}.dn-r+.dn-r{border-top:1px dashed var(--line)}.dn-n{display:flex;flex-direction:column;min-width:0}.lek-st{display:flex;gap:8px;flex-wrap:wrap;align-items:center}.dn-r .akce-t{margin:0}.dlg.dlg-w{width:min(880px,calc(100vw - 32px))}.hist-a .dlg{text-align:left;white-space:normal}#hist-t td{vertical-align:middle}.pg{display:flex;align-items:center;justify-content:center;gap:16px;margin-top:12px}.pg .akce-t:disabled{opacity:.4;cursor:default}.hist-a{text-align:right;white-space:nowrap}.hist-a .akce-t{margin:0}.lek-dlg{display:flex;flex-direction:column;gap:16px;padding-top:16px}.lek-dlg:empty{display:none}.dlg-hl:has(+.lek-dlg:empty){border-bottom:0;padding-bottom:0}.lek-dlg p{margin:0}.lek-dlg .dose{margin-top:8px;max-width:420px}.ia-stav{display:flex;gap:8px;align-items:flex-start;font-size:.875rem;color:var(--ink-2);margin:0 0 8px}.ia-stav b{color:var(--ok)}.ia-stav.ia-pozor b{color:var(--warn)}.lek-pozor{border-left:3px solid var(--warn);padding-left:12px}.nv-lbl{color:var(--k-ink);font-size:1.25rem;line-height:1.3;font-weight:600;margin:0 0 12px}.nv-g:not([hidden])~.nv-g:not([hidden]){margin-top:12px;padding-top:12px;border-top:1px dashed var(--k-line)}.nv-sk{margin:0 0 6px;font-size:1rem;font-weight:600;color:var(--k-ink);line-height:1.4}.nv-ob+.nv-ob{margin-top:8px}.nv-obor,.nv-st{display:inline-block;margin:0 0 4px;padding:0 6px;font-size:.75rem;font-weight:600;line-height:20px;color:var(--k-2,var(--ink-2));border:1px solid var(--k-line,var(--line));border-radius:2px}.nv-ot{margin:0;padding:0;list-style:none}.nv-ot li{display:flex;gap:8px;margin:0 0 4px;line-height:1.5}.nv-ot li:last-child{margin-bottom:0}.nv-cb{flex:none;color:var(--k-2,var(--ink-2))}.nv-otp .nv-cb{width:20px;height:20px;margin-top:2px;border-radius:50%;background:var(--accent-soft);color:color-mix(in srgb,var(--accent) 80%,var(--ink));font-size:.75rem;font-weight:600;display:grid;place-items:center}.karta.nv-list header{margin-bottom:16px}@media (max-width:639px){.nv-list .nv-vyv li{grid-template-columns:minmax(0,1fr);gap:0;margin-bottom:6px}}.nv-list .nv-s+.nv-s{margin-top:16px;padding-top:16px;border-top:1px solid var(--k-line)}.nv-list .nv-lbl{break-after:avoid}.nv-p{break-inside:avoid}.nv-p+.nv-p{margin-top:12px;padding-top:12px;border-top:1px dashed var(--k-line)}.nv-od{margin-left:4px;font-size:.875rem;font-weight:400;color:var(--k-2)}.nv-var{margin:0 0 4px;font-size:.875rem;font-weight:600}.nv-kv{margin:0;padding:0;list-style:none;font-size:.875rem;line-height:1.5}.nv-kv b{font-weight:600}.nv-p .nv-st{margin-top:8px}.nv-pod+.nv-pod{margin-top:8px}.nv-vse{display:inline-flex;align-items:center;min-height:32px;font-size:.875rem}@media (pointer:coarse){.nv-vse{min-height:44px}}.nv-vyv{margin:0;padding:0;list-style:none;font-size:.875rem;line-height:1.5}.nv-vyv li{display:grid;grid-template-columns:92px minmax(0,1fr);gap:8px;margin:0 0 2px}.nv-vyv b{font-weight:600;white-space:nowrap}.nv-pk{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin:0 0 16px}.nv-pozn{min-height:110px}@media (max-width:639px){.dn{grid-template-columns:84px minmax(0,1fr)}.dn-c{padding-right:14px}.dn-s{padding-left:16px}.dn-r{grid-template-columns:minmax(0,1fr)}.dn-r .akce-t{justify-self:start;margin-left:-8px}}

.dose{display:grid;grid-template-columns:minmax(0,1fr) auto 48px;gap:4px 12px;font-size:.875rem;align-items:baseline}.dose .num{text-align:right;white-space:nowrap}
.bar{grid-column:1/-1;height:7px;background:var(--surface-2);border-radius:99px;overflow:hidden;border:1px solid var(--line)}.bar span{display:block;height:100%;background:var(--ok);border-radius:99px}
.bar span.warn{background:var(--warn)}.bar span.bad{background:var(--bad)}
.note{font-size:.875rem;color:var(--ink-2);background:var(--surface-2);border-radius:8px;padding:8px 12px;margin:0}.note.sos{color:var(--ink);background:var(--bad-soft);border-left:4px solid var(--bad);padding:12px 16px}.note.sos a.tel{color:var(--ink);font-weight:700;text-decoration:underline;white-space:nowrap;display:inline-block;min-height:24px}



.kdy{display:flex;gap:8px;align-items:flex-start;background:var(--accent-soft);border-radius:8px;padding:8px 10px}.kdy .ico{stroke:var(--accent);margin-top:2px}
.pripad>summary{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:6px 12px;cursor:pointer;list-style:none}.pripad>summary::-webkit-details-marker{display:none}
.pripad h3,.pripad .pr-s>h2{margin:0 0 8px;font-size:1rem;font-weight:600}.pripad>summary .pr-n{font-size:1.25rem;font-weight:600;color:var(--ink)}.pr-s{margin-top:16px;padding-top:16px;border-top:1px solid var(--line)}.pr-pozor{margin:12px 0 0;padding:12px 16px;border-radius:8px;background:var(--warn-soft,var(--surface-2));border:1px solid var(--warn,var(--line))}.pr-pozor .pr-pod{font-weight:600;margin:0 0 4px}.pr-varsb,.pr-vyvsb{margin-top:12px}.pr-varsb>summary,.pr-vyvsb>summary{cursor:pointer;color:var(--ink-2);font-size:.875rem}.pr-vyvsb>summary{color:var(--ink)}.pr-vyvsb[open]>summary{margin-bottom:8px}.pr-s>h3+.rec{border-top:0;padding-top:0}.pr-ted+.pr-s{border-top:0;padding-top:0;margin-top:20px}.pr-s.pr-ted{border-top:0;padding:12px 16px;background:var(--surface-2);border-radius:8px}.pr-s>p{margin:0}.pr-s>p+p{margin-top:8px}.pr-ph{font-size:.875rem;color:var(--ink-2)}.pr-s>.pr-pod:first-of-type{margin-top:0}.pr-s>.pr-pod{margin:12px 0 4px;font-size:.875rem;font-weight:600;color:var(--ink-2)}.pr-var li{display:flex;gap:10px;align-items:center;padding:4px 0;border:0}.pr-var-hl li{font-weight:600}.pr-var-hl .muted{font-weight:400}.pr-var+.pr-var{margin-top:2px}.pr-s>.pr-popis{margin:0 0 8px}.pr-kv{font-size:.875rem}.pr-kv>dt{font-weight:600}.pr-vyv{list-style:none;margin:0;padding:0;font-size:.875rem;line-height:1.5}.pr-vyv li{position:relative;display:grid;grid-template-columns:112px minmax(0,1fr);gap:12px;padding:0 0 8px 20px}.pr-vyv li::before{content:"";position:absolute;left:4px;top:6px;width:8px;height:8px;border-radius:50%;background:var(--surface);border:2px solid var(--ink-2);box-sizing:border-box}.pr-vyv li::after{content:"";position:absolute;left:7px;top:16px;bottom:-4px;width:2px;background:color-mix(in srgb,var(--ink-2) 40%,transparent)}.pr-vyv li:last-child::after{display:none}.pr-vyv .pr-d{font-weight:600;font-variant-numeric:tabular-nums;white-space:nowrap}.pr-vyv .pr-ost{color:var(--ink-2)}.pr-vyv .pr-kl{font-weight:600}.pr-vyv .pr-kl::before{left:2px;top:4px;width:12px;height:12px;background:var(--accent);border:0}.pr-vse>summary{cursor:pointer;color:var(--accent);font-size:.875rem;font-weight:600;min-height:32px;display:flex;align-items:center}.pr-vse[open]>summary{margin-bottom:8px}.pr-vse:not([open]) .pr-skr,.pr-vse[open] .pr-zob{display:none}.pr-s:has(.pr-vse[open]) .pr-kratky{display:none}@media (pointer:coarse){.pr-vse>summary{min-height:44px}}@media (max-width:639px){.pr-vyv li{grid-template-columns:minmax(0,1fr);gap:0}.pripad>summary .pr-n{font-size:1.125rem}.pripad>summary>span.ph{flex:1 1 100%}}.pripad>summary>.ph{flex:1;justify-content:flex-start;align-items:center;gap:10px}.pripad>summary::before,.pripad[open]>summary::before{content:none;display:none}.pripad>summary .pr-n{padding-left:24px;text-indent:-24px}.pripad>summary .pr-n::before{content:"";display:inline-block;width:8px;height:8px;margin:0 18px 0 -2px;vertical-align:.2em;border-right:2px solid var(--ink-2);border-bottom:2px solid var(--ink-2);transform:rotate(-45deg);transition:transform .15s}.pripad[open]>summary .pr-n::before{transform:rotate(45deg)}@media (max-width:639px){.pripad>summary .pr-n::before{margin:0 16px 0 0}}.pripad>summary b{font-size:1rem}.pripad .rec p{margin:0}
.who5 fieldset{border:0;border-top:1px solid var(--line);margin:0;padding:12px 0}.who5 legend{font-weight:600;padding:0 0 6px}
.w5opt{display:grid;grid-template-columns:repeat(6,1fr);gap:4px}@media (max-width:560px){.w5opt{grid-template-columns:repeat(3,1fr)}}.w5opt label{position:relative;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center;gap:2px;min-height:56px;border:1px solid var(--line);border-radius:8px;padding:6px 4px;cursor:pointer;font-size:.75rem;line-height:1.2;color:var(--ink-2);background:var(--surface)}.w5opt label b{font-size:1.25rem;line-height:1;color:var(--ink)}
.w5opt label:has(input:checked){border-color:var(--accent);background:var(--accent);color:var(--accent-ink)}.w5opt label:has(input:checked) b{color:var(--accent-ink)}.w5opt label:has(input:focus-visible){outline:2px solid var(--accent);outline-offset:2px}.w5opt input{position:absolute;opacity:0;pointer-events:none}.w5akce{display:flex;flex-wrap:wrap;gap:8px;margin:8px 0}.w5out{border-top:1px solid var(--line);padding-top:10px}
.pm{display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px 16px;font-size:.875rem}.pm ul{list-style:none;margin:4px 0 0;padding:0;display:flex;flex-direction:column;gap:4px}
.pm li{display:flex;gap:6px}.pm .zn{font-style:normal;font-weight:700;min-width:12px}.pm-plus .zn{color:var(--ok)}.pm-minus .zn{color:var(--bad)}
.zm{list-style:none;margin:0;padding:0}.zm li{display:flex;gap:12px;align-items:baseline;padding:8px 0;border-top:1px solid var(--line)}.zm li:first-child{border-top:0}
.zm .zt{min-width:92px;font-size:.75rem;color:var(--ink-2);}.zm a{color:inherit;text-decoration:none}@media (pointer:coarse){.zm li{padding:4px 0}.zm a{display:inline-flex;align-items:center;min-height:44px}}.zm a:hover{text-decoration:underline}
.qlinks{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:12px}.qlinks a{display:flex;flex-direction:column;gap:4px;padding:12px 12px;border:1px solid var(--line);border-radius:12px;color:inherit;text-decoration:none}
.qlinks a:hover{border-color:var(--accent)}.qlinks b{display:flex;gap:8px;align-items:center}.qlinks span{font-size:.875rem;color:var(--ink-2)}
.verdikt{border-top:1px solid var(--line);padding-top:10px;margin-top:2px;display:flex;flex-direction:column;gap:6px}.verdikt p{margin:0;font-size:.875rem}
.summary{display:flex;flex-direction:column;gap:10px}.summary p{margin:0;font-size:1rem;line-height:1.6}
.facts{display:flex;flex-wrap:wrap;gap:8px}.facts>*{min-width:0;max-width:100%;overflow-wrap:anywhere;white-space:normal}
.mini{list-style:none;margin:0;padding:0;display:flex;flex-direction:column}.mini li{display:flex;justify-content:space-between;align-items:center;gap:10px;padding:8px 0;border-top:1px solid var(--line)}
.mini li:first-child{border-top:0;padding-top:0}.mini .r{display:flex;align-items:center;gap:8px;white-space:nowrap}.mini .r .num{font-weight:500}
/* diagnózy */
.dg{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(280px,100%),1fr));gap:12px}
.dg .panel{padding:12px 16px;display:flex;flex-direction:column;gap:6px}.dg .panel p{margin:0;font-size:.875rem}.dg-zpr{display:flex;align-items:center;gap:8px;margin:auto -8px -4px;padding:8px;min-height:44px;width:calc(100% + 16px);border:0;border-radius:8px;background:none;font:inherit;font-size:.875rem;font-weight:600;color:var(--accent);text-align:left;text-decoration:none;cursor:pointer}.dg-zpr:hover{background:var(--band)}.dg-zpr:focus-visible{outline:2px solid var(--accent);outline-offset:0}.dg-zpr .muted{font-weight:400}.dg-zpr .ico{width:16px;height:16px}.dg-sip{width:16px;height:16px;flex:none;margin-left:auto;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;stroke-linejoin:round}.dlg{border:0;padding:0;border-radius:8px;width:min(640px,calc(100vw - 32px));max-height:min(85vh,760px);background:var(--surface);color:var(--ink);box-shadow:0 0 8px rgba(0,0,0,.12),0 32px 64px rgba(0,0,0,.28)}.dlg::backdrop{background:rgba(0,0,0,.4)}.dlg-in{padding:20px 24px 16px}.dlg-hl{display:flex;align-items:flex-start;justify-content:space-between;gap:16px;position:sticky;top:0;z-index:1;background:var(--surface);margin:-20px -24px 0;padding:20px 24px 12px;border-bottom:1px solid var(--line)}.dlg-l li:first-child{border-top:0}.dlg-hl h2{margin:0;font-size:1.25rem}.dlg-hl p{margin:4px 0 0}.dlg-x{flex:none;display:inline-flex;align-items:center;justify-content:center;width:40px;height:40px;margin:-8px -12px 0 0;border:0;border-radius:8px;background:none;color:var(--ink);cursor:pointer}.dlg-x:hover{background:var(--band)}.dlg-x svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round}.dlg-l{list-style:none;margin:0;padding:0}.dlg-l li{border-top:1px solid var(--line)}.dlg-l a{display:flex;align-items:flex-start;gap:12px;padding:10px 8px;margin:0 -8px;border-radius:8px;color:var(--ink);text-decoration:none}.dlg-l a:hover{background:var(--band)}.dlg-l a:hover b{text-decoration:underline}.dlg-d{flex:none;width:6.5rem;font-size:.875rem;color:var(--ink-2);padding-top:1px}.dlg-t{flex:1;min-width:0;font-size:.875rem}.dlg-t b{color:var(--accent)}.dlg-t .chip{margin-left:4px;vertical-align:1px}.dlg-t .muted{display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden;margin-top:2px}.dlg-l .dg-sip{margin-top:2px;color:var(--ink-2)}@media (max-width:560px){.dlg-in{padding:16px}.dlg-hl{margin:-16px -16px 0;padding:16px 16px 12px}.dlg-l a{flex-wrap:wrap;gap:2px 12px}.dlg-d{width:auto;order:0}.dlg-t{flex-basis:100%;order:1}.dlg-l .dg-sip{display:none}}.nowrap{white-space:nowrap}
.vax{display:flex;flex-direction:column;gap:0}.vax li{display:grid;grid-template-columns:100px minmax(0,1fr) auto;gap:12px;align-items:baseline}.list.vax li.muted{display:block;grid-column:1/-1}
/* hledání */
.big-search{width:100%;font:inherit;font-size:1rem;padding:12px 16px;border-radius:12px;border:1px solid var(--line);background:var(--surface);color:var(--ink)}
/* pole hledání na stránce = SearchBox jako v menu (lupa vlevo, křížek jen s textem) */
.sbox{position:relative;flex:none;min-width:0}.sbox>.ico{position:absolute;left:14px;top:50%;transform:translateY(-50%);width:18px;height:18px;color:var(--ink-2);pointer-events:none}
.sbox .big-search{width:100%;height:44px;padding:8px 44px 8px 42px;border-radius:8px}.sbox .big-search::-webkit-search-cancel-button{-webkit-appearance:none;display:none}
.sbox .hl-x{right:4px;width:36px;height:36px}.sbox .hl-x svg{width:16px;height:16px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round}.sbox-m{margin:0 0 12px}
@media (min-width:901px){body:has(.sbox-str) .side form{display:none}}
mark{background:var(--warn-soft);color:inherit;border-radius:4px}
/* karta pacienta */
.karta{--k-bg:#fff;--k-ink:#111;--k-2:#555;--k-line:#ddd;--k-acc:#0d7a72;background:var(--k-bg);color:var(--k-ink);max-width:820px;width:100%;margin:0 auto;padding:28px 32px;border-radius:var(--r);box-shadow:var(--shadow);border:1px solid var(--line)}
.kdg+.kdg{margin-top:10px;padding-top:8px;border-top:1px dashed var(--k-line)}.kdg-h{display:block;font-size:.75rem;font-weight:600;color:var(--k-2);margin-bottom:2px}.kdg ul{margin:0;padding-left:1.1em}.kdg li{margin:2px 0;padding-left:2px}.karta header{display:flex;justify-content:space-between;align-items:flex-end;border-bottom:3px solid var(--k-acc);padding-bottom:10px;margin-bottom:8px}
.karta h1,.karta .k-h1{font-family:var(--f-display);font-weight:700;line-height:1.2;font-size:1.5rem;color:var(--k-ink)}@media screen{.karta .k-h1{display:none}.karta header{justify-content:flex-end}}.karta .kid{font:12px var(--f-mono);color:var(--k-2)}
.karta table th{color:var(--k-2);width:190px;text-transform:none;letter-spacing:0;font-size:.875rem}.karta table td,.karta table th{border-bottom:1px solid var(--k-line);color:var(--k-ink)}

/* telefon: menší okraje, řádky tabulky pod sebou (popisek nad hodnotou); tisk A4 beze změny */
@media screen and (max-width:640px){.karta{padding:16px 16px}.karta header{flex-wrap:wrap;gap:2px 12px}.karta h1{font-size:1.25rem}
 .karta table,.karta tbody,.karta tr,.karta th,.karta td{display:block;width:auto}.karta table{border-collapse:separate}
 .karta tr{border-bottom:1px solid var(--k-line);padding:8px 0}.karta table th,.karta table td{border:0;padding:0}.karta table th{width:auto;font-size:.75rem;margin-bottom:2px}.karta .nv-lbl{font-size:1.125rem}
 .karta td{overflow-wrap:anywhere}}
.footer{color:var(--ink-2);font-size:.75rem;margin-top:8px}
/* nastavení – přepínač vzhledu */
.seg-ctl{display:inline-flex;gap:4px;padding:4px;background:var(--surface-2);border:1px solid var(--line);border-radius:12px;flex-wrap:wrap}
.seg-ctl label{display:inline-flex;align-items:center;gap:8px;padding:8px 12px;border-radius:8px;cursor:pointer;font-weight:500;color:var(--ink-2)}
.seg-ctl input{position:absolute;opacity:0;pointer-events:none}.seg-ctl label:has(input:checked){background:var(--accent-soft);color:var(--ink);font-weight:600;box-shadow:inset 0 0 0 2px var(--accent)}
.seg-ctl label:has(input:focus-visible){outline:2px solid var(--ink);outline-offset:1px}
#zamek{display:none}html.zamceno #zamek{display:flex;position:fixed;inset:0;z-index:9999;background:var(--bg);align-items:center;justify-content:center;padding:24px;text-align:center}html.zamceno body>*:not(#zamek){visibility:hidden}.zamek-in{display:flex;flex-direction:column;align-items:center;gap:12px;max-width:320px}.zamek-in h2{margin:0}
.set-row{display:grid;grid-template-columns:minmax(0,1fr) auto;align-items:center;gap:12px 24px;padding:12px 0;border-top:1px solid var(--line)}.set-row>:only-child{grid-column:1/-1}@media (max-width:639px){.set-row{grid-template-columns:minmax(0,1fr)}}   /* každý řádek stejně: popis vlevo, přepínač vpravo (telefon pod sebou) */
.set-row:first-of-type{border-top:0;padding-top:4px}.set-row p{margin:2px 0 0;color:var(--ink-2);font-size:.875rem}
@media (max-width:1100px){.tiles{grid-template-columns:repeat(2,minmax(0,1fr))}.g3{grid-template-columns:1fr 1fr}.g3>:nth-child(3):last-child{grid-column:1/-1}}
@media (max-width:900px){.app{grid-template-columns:1fr;align-content:start}.side{position:sticky;top:env(safe-area-inset-top,0px);height:auto;z-index:20;flex-direction:row;flex-wrap:wrap;align-items:center;padding:10px max(16px,env(safe-area-inset-left,0px));gap:10px;border-right:0;border-bottom:1px solid var(--line)}
 .brand{flex:1 1 100%}.lupa{display:inline-flex}.side form{display:none;flex:1;min-width:150px}.side.hledam .brand{display:none}.side.hledam .zrusit{display:block}.side.hledam form{display:flex;gap:8px;align-items:stretch}.side.hledam form input{flex:1;min-width:0}.side.hledam .hledat-ok{display:inline-flex}.brand{--wm:25px}.brand .tep{margin-top:-.23em}.brand small{font-size:13px}.side .navlist{flex-direction:row;overflow-x:auto;width:100%;gap:4px}.side .navlist a{white-space:nowrap;padding:6px 10px}.side-foot{display:none}
 main{padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}.g2,.g3,.g-main{grid-template-columns:minmax(0,1fr)}.rok{grid-template-columns:1fr}.rok>h2{position:static}}
@media (max-width:560px){.tiles{grid-template-columns:1fr 1fr}.tile .v{font-size:1.5rem}h1{font-size:1.5rem}.vax li{grid-template-columns:1fr}}
/* ---- úpravy podle UX auditu ---- */
.eyebrow{font-size:.75rem}
.navgroup{font-size:.75rem;color:var(--ink-2);font-weight:600;padding:12px 20px 4px;margin:6px -12px 0;border-top:1px solid var(--line);line-height:1.3}.navlist>.navgroup:first-child{margin-top:0}
.pata{color:var(--ink-2);font-size:.875rem;border-top:1px solid var(--line);padding-top:12px;margin-top:10px}
.mobnav{display:none}dl.kv>dt,dl.kv>dd,.autor dl>dt,.autor dl>dd{padding:8px 0;border-bottom:1px solid var(--line);margin:0}dl.kv>dt:last-of-type,dl.kv>dd:last-of-type,.autor dl>dt:last-of-type,.autor dl>dd:last-of-type{border-bottom:0}@media (max-width:560px){dl.kv,.autor dl{grid-template-columns:minmax(0,1fr)}dl.kv>dt,.autor dl>dt{border-bottom:0;padding-bottom:0}}.sbal{border:1px solid var(--line);border-radius:8px;margin:0 0 12px}.sbal>summary{cursor:pointer;display:flex;align-items:center;justify-content:space-between;gap:8px 16px;flex-wrap:wrap;padding:8px 16px;min-height:44px;border-radius:8px;font-size:1rem}.sbal>summary::before,.sbal[open]>summary::before{content:none;display:none}.sbal>summary>span:first-child{color:var(--ink)}.sbal>summary:hover{background:var(--band)}.sbal>summary:focus-visible{outline:2px solid var(--accent);outline-offset:2px}.sbal[open] .sb-z,.sbal:not([open]) .sb-s{display:none}.sbal-x{display:inline-flex;align-items:center;gap:4px;font-size:.875rem;font-weight:600;color:var(--accent)}.sbal-x svg{width:16px;height:16px;fill:none;stroke:currentColor;stroke-width:2;transition:transform .15s}.sbal[open] .sbal-x svg{transform:rotate(180deg)}.sbal>summary{border-bottom:1px solid transparent}.sbal[open]>summary{border-bottom-color:var(--line);border-radius:8px 8px 0 0}.sbal-in{padding:4px 16px 12px}.zdroje-ul{margin:8px 0 0;padding-left:20px}.zdroje-ul li{margin:4px 0}@media (prefers-reduced-motion:reduce){.sbal-x svg{transition:none}}.autor dl{display:grid;grid-template-columns:minmax(0,10rem) minmax(0,1fr);gap:0 16px;margin:8px 0}.autor dt{opacity:.75}.autor dd{margin:0}.autor dd ul{margin:0;padding-left:20px}@media (max-width:560px){.autor dl{grid-template-columns:minmax(0,1fr);gap:0}}.graf-box{position:relative;min-height:190px}svg.graf text{paint-order:stroke;stroke:var(--surface);stroke-width:3px;stroke-linejoin:round}.pasmo-t{font-size:12px}.pata-ikony a.on{color:var(--accent);background:var(--accent-soft)}.skip{position:absolute;left:8px;top:-60px;z-index:100;background:var(--accent);color:var(--accent-ink);padding:8px 12px;border-radius:8px}.skip:focus{top:8px}
.term.tip-nahoru:hover::after,.term.tip-nahoru:focus-visible::after,.term.tip-nahoru.open::after{top:auto;bottom:calc(100% + 4px)}
.term.open::after{content:attr(data-tip);position:absolute;left:var(--tip-x,0px);top:calc(100% + 4px);z-index:40;width:max-content;max-width:min(300px,80vw);background:var(--ink);color:var(--surface);font:500 .75rem/1.4 var(--f-body);padding:8px 10px;border-radius:4px;box-shadow:var(--shadow8);white-space:normal}
.osa,.hodn{font-size:12px}.hodn.posl{font-size:12px}.pasmo-t{font-size:12px}

/* kondice po řádcích */
.k-legend{display:flex;flex-wrap:wrap;gap:6px 16px;font-size:.875rem;color:var(--ink-2)}
.k-group{display:flex;flex-direction:column;gap:6px}.k-group h3{font-size:1rem}
.k-rows{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(min(320px,100%),1fr));gap:8px 20px}main p a,main li a,main td a{overflow-wrap:anywhere}
.k-rows a{display:grid;grid-template-columns:28px minmax(0,1fr);gap:10px;align-items:start;padding:8px 10px;border-radius:8px;text-decoration:none;color:var(--ink)}
.k-rows a:hover{background:var(--surface-2)}.k-rows .k-sim{display:block;padding:0 10px 6px 48px;color:var(--ink-2)}.k-rows .k-sim a{display:inline;padding:0;color:var(--accent);text-decoration:underline}.k-rows .k-sim a:hover{background:none}.k-rows b{display:block}.k-rows span.p{display:block;color:var(--ink-2);font-size:.875rem;line-height:1.4}
.ikst{width:26px;height:26px;border-radius:50%;display:grid;place-items:center;font-weight:700;font-size:.875rem}
.ikst.ok{background:var(--ok-soft);color:var(--ok)}.ikst.warn{background:var(--warn-soft);color:var(--warn)}.ikst.bad{background:var(--bad-soft);color:var(--bad)}
.ikst.neutral{background:var(--surface-2);color:var(--ink);border:1.5px dashed var(--ink-2)}
.k-bar span.neutral{border-color:var(--ink-2);background:repeating-linear-gradient(45deg,color-mix(in srgb,var(--ink-2) 45%,transparent),color-mix(in srgb,var(--ink-2) 45%,transparent) 3px,transparent 3px,transparent 7px)}
/* slovníček v řádcích */
.gl{display:flex;flex-direction:column;gap:6px}.az{display:flex;flex-wrap:wrap;gap:4px;margin:8px 0}
.az a{font-family:var(--f-mono);font-weight:600;text-decoration:none;padding:4px 8px;border-radius:4px;background:var(--surface-2);color:var(--ink)}.az a:hover{background:var(--accent-soft)}
.gl-group h2{font-family:var(--f-mono);color:var(--accent);font-size:1rem;padding:10px 0 4px;border-bottom:2px solid var(--line);scroll-margin-top:16px}
.gl-row{display:grid;grid-template-columns:minmax(150px,220px) minmax(0,1fr);gap:4px 20px;padding:10px 0;border-bottom:1px solid var(--line);scroll-margin-top:16px}
.gl-row p{margin:0}.gl-t b{display:block}.gl-t span{display:block;font-size:.75rem;color:var(--ink-2)}.gl-row.hit,.gl-row:target{background:var(--accent-soft);border-radius:8px;padding-inline:8px}
@media (max-width:639px){.gl-row{grid-template-columns:1fr}}
/* rizika v řádcích */
.r-list{display:flex;flex-direction:column}
.r-row{border-top:1px solid var(--line)}.r-row:first-child{border-top:0}
.r-row>summary{display:grid;grid-template-columns:minmax(150px,220px) 150px minmax(0,1fr) 24px;gap:8px 16px;align-items:center;padding:12px 4px;cursor:pointer;color:var(--ink);font-size:1rem}
.r-row>summary::before{content:none}.r-row>summary>.chip{justify-self:start}.r-row>summary::after{content:"";width:8px;height:8px;border-right:2px solid var(--ink-2);border-bottom:2px solid var(--ink-2);transform:rotate(-45deg);justify-self:center;grid-column:4;transition:transform .15s}.r-row[open]>summary::after{transform:rotate(45deg)}
.lab-den>summary{display:flex;align-items:center;gap:8px 16px;padding:4px 0;color:var(--ink);font-size:1rem}
.lab-den>summary::before,.lab-den[open]>summary::before{content:none}
.lab-den>summary::after{content:"";flex:none;width:8px;height:8px;margin:0 4px 0 4px;border-right:2px solid var(--ink-2);border-bottom:2px solid var(--ink-2);transform:rotate(-45deg);transition:transform .15s}
.lab-den[open]>summary::after{transform:rotate(45deg)}
.lab-den-d{flex:none;width:6.5rem;font-weight:600}
.lab-den-t{flex:1;min-width:0;display:flex;flex-direction:column;gap:2px}
.lab-den>summary>.chip{flex:none}
.lab-den[open]>summary{margin-bottom:8px}
tr.lab-sk th{text-align:left;font-size:.875rem;font-weight:600;color:var(--ink-2);padding:16px 8px 4px;border-bottom:1px solid var(--line)}
tr.lab-sk:first-child th{padding-top:4px}
table.lab-t{width:100%}table.lab-t td.hv{white-space:nowrap}table.lab-t td.mez{white-space:nowrap}
@media (min-width:561px){table.lab-t td.mez{font-size:.875rem}}
@media (max-width:560px){table.lab-t thead{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
table.lab-t,table.lab-t tbody{display:block}table.lab-t tr.lab-sk{display:block}table.lab-t tr.lab-sk th{display:block;padding:16px 0 4px}
table.lab-t tr:not(.lab-sk){display:grid;grid-template-columns:minmax(0,1fr) auto;column-gap:12px;align-items:baseline;padding:8px 0;border-bottom:1px solid var(--line)}
table.lab-t td{display:block;border:0;padding:0}table.lab-t td:first-child{grid-row:1/3}table.lab-t td.hv,table.lab-t td.mez{text-align:right}
table.lab-t td.mez{font-size:.75rem}}
@media (max-width:560px){.lab-den>summary{flex-wrap:wrap}.lab-den-d{width:auto}.lab-den-t{order:3;flex-basis:100%}.lab-den>summary>.chip{margin-left:auto}}
.r-row>summary .r-co{color:var(--ink-2);font-size:.875rem}.r-body{padding:0 4px 12px;display:flex;flex-direction:column;gap:6px}.r-body p{margin:0}
@media (max-width:700px){.r-row>summary{grid-template-columns:1fr auto}.r-row>summary .r-co{grid-column:1/-1}.r-row>summary::after{grid-column:2;grid-row:1}}
.maplink{font-size:.875rem;white-space:nowrap}.sr{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip:rect(0 0 0 0);clip-path:inset(50%);white-space:nowrap;border:0}
.kal{display:flex;flex-wrap:wrap;gap:6px 12px;align-items:center;margin-top:8px}.btn.sm{padding:4px 10px;font-size:.875rem}.btn .ico{width:16px;height:16px}
/* nabídka „Přidat do kalendáře“ */
.kalmenu{position:relative;display:inline-block}.kalpop .k-and,.kalpop .k-ios,html.android .kalpop .k-pc,html.ios .kalpop .k-pc{display:none}html.android .kalpop .k-and,html.ios .kalpop .k-ios{display:flex}html.ios .kalpop .k-ios{order:-1}.kalmenu>summary{list-style:none;color:var(--ink);font-size:.875rem;min-height:36px}
.kalmenu>summary::-webkit-details-marker{display:none}.pl-txt{flex:1;min-width:0}.akce-t{background:none;border:0;color:var(--accent);font:inherit;font-size:.875rem;font-weight:600;padding:8px;margin:4px 0 0 -8px;border-radius:4px;cursor:pointer}.akce-t:hover{background:var(--surface-2)}.pl-txt .kal{margin-top:4px}.kalmenu.tiche>summary{background:none;border-color:transparent;color:var(--accent);padding-inline:8px;margin-left:-8px;font-weight:600}.kalmenu.tiche>summary:hover{background:var(--surface-2)}details.kalmenu>summary::before,details.kalmenu[open]>summary::before{content:none}.kalmenu>summary::after{content:"";display:inline-block;width:6px;height:6px;margin:0 2px 3px 6px;border-right:2px solid var(--ink-2);border-bottom:2px solid var(--ink-2);transform:rotate(45deg)}
.kalpop{position:absolute;left:0;top:calc(100% + 6px);z-index:15;min-width:270px;max-width:min(330px,86vw);background:var(--surface);border:1px solid var(--line);border-radius:12px;box-shadow:var(--shadow8);padding:6px;display:flex;flex-direction:column}
.kalpop a{display:flex;flex-direction:column;gap:2px;padding:10px 12px;border-radius:8px;text-decoration:none;color:var(--ink);min-height:44px}
.kalpop a:hover,.kalpop a:focus-visible{background:var(--surface-2)}.kalpop a b{font-weight:600;font-size:.875rem}.kalpop a span{color:var(--ink-2);font-size:.75rem;line-height:1.35}
.todo .kalpop{left:auto;right:0}
/* Tělo a kondice */
.puv{font-size:.75rem;font-weight:600;color:var(--ink-2);border:1px dashed var(--line);border-radius:99px;padding:1px 8px;white-space:nowrap}.leg .puv{border:0;padding:0;margin:0;font-size:inherit;color:var(--ink)}
.styl td:first-child,.styl td:nth-child(4){white-space:nowrap}.styl .st{display:inline-flex;gap:8px;align-items:center;white-space:nowrap;vertical-align:middle}
.tile .chip{align-self:flex-start;margin-top:4px}.tiles.t5{gap:16px}.t5 .tile{padding:16px;gap:4px}.t5 .tile .eyebrow{font-size:.875rem;font-weight:600;color:var(--ink-2)}.t5 .tile .v{margin:0 0 4px}.t5 .tile .d{line-height:1.45}.t5 .tile .d .puv{margin-left:4px;vertical-align:1px}.t5 .tile .chip{margin-top:8px}.styl tr{scroll-margin-top:120px}.styl tr:target td,.styl tr.ev-cil td{background:var(--accent-soft)}.styl td{transition:background .6s}
.odhad{font-style:italic}.leg{display:flex;flex-wrap:wrap;gap:6px 12px;align-items:center;font-size:.875rem;color:var(--ink-2)}
.vg .bod{fill:var(--surface)}.vg .bod.posl{fill:var(--accent)}.vg .hranice{stroke:var(--warn);stroke-width:1.5;stroke-dasharray:5 4}.vg .hranice-t{fill:var(--warn);font:600 11px var(--f-body)}
.graf .bod.odhad{stroke-dasharray:2 2;fill:var(--surface)}.graf .cara.odhad{stroke-dasharray:5 5;opacity:.7}.vg .cara.odhad{stroke-dasharray:5 5;opacity:.7}.vg .hranice.obez{stroke:var(--bad)}.vg .hranice-t.obez{fill:var(--bad)}
.vc-cil{stroke:var(--ink);stroke-width:1.5;opacity:.75}.vc-plan{fill:none;stroke:var(--ink-2);stroke-width:2;stroke-dasharray:8 5;stroke-linecap:round}.vc-pas{fill:var(--band)}.vc-bud{fill:var(--surface-2)}.vc-dnes{stroke:var(--ink-2);stroke-width:1;stroke-dasharray:2 3}.vc-t2{fill:var(--ink-2);font:600 11px var(--f-body)}.vc-kon{fill:var(--surface);stroke:var(--ink);stroke-width:2}.vc-sw-bud{flex:none;width:24px;height:12px;border-radius:2px;background:var(--surface-2);border:1px solid var(--line)}.vc-t{fill:var(--ink);font:600 11px var(--f-body)}
.vc-leg{display:flex;flex-wrap:wrap;gap:4px 16px;margin:8px 0 0;padding:0;list-style:none;font-size:.875rem;color:var(--ink-2)}.vc-leg li{display:inline-flex;align-items:center;gap:6px}.vc-leg svg{flex:none;width:24px;height:8px;overflow:visible}.vc-sw-pas{flex:none;width:24px;height:12px;border-radius:2px;background:var(--band);border:1px solid color-mix(in srgb,var(--ok) 45%,transparent)}
.vc-stav{display:flex;gap:10px;align-items:flex-start;margin:12px 0 0;padding:12px 16px;border-radius:12px;background:var(--accent-soft)}.vc-stav.ok{background:var(--ok-soft)}.vc-stav.warn{background:var(--warn-soft)}.vc-stav .ico{flex:none;width:20px;height:20px;margin-top:1px;color:var(--accent)}.vc-stav.ok .ico{color:var(--ok)}.vc-stav.warn .ico{color:var(--warn)}.vc-stav p{margin:0;font-size:.875rem}.vc-stav b{font-weight:600}
.jp-vaha{flex:1 1 100%;display:flex;flex-wrap:wrap;align-items:center;gap:0 12px;border-top:1px solid var(--line)}
.vrozsah{display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center;margin:0 0 6px}.vrozsah label{font-size:.875rem;color:var(--ink-2);display:flex;gap:6px;align-items:center}
.vrozsah select{font:inherit;font-size:.875rem;color:var(--ink);background:var(--surface);border:1px solid var(--line);border-radius:8px;padding:4px 8px;min-height:36px}
.tiles.t5{grid-template-columns:repeat(5,minmax(0,1fr))}
@media (max-width:1100px){.tiles.t5{grid-template-columns:repeat(3,minmax(0,1fr))}}
@media (max-width:560px){.tiles.t5{grid-template-columns:1fr 1fr}}
@media (max-width:639px){.kalpop{left:0;right:auto}}.kalmenu.nahoru .kalpop{top:auto;bottom:calc(100% + 4px)}
@media (max-width:700px){.styl thead{display:none}.styl tr{display:grid;grid-template-columns:1fr;border-bottom:1px solid var(--line);padding:8px 0}.styl td{border:0;padding:4px 4px}.styl td[data-l]::before{content:attr(data-l) ": ";color:var(--ink-2);font-size:.75rem}}
/* úkoly nahoře */
.todo{list-style:none;margin:0;padding:0;display:flex;flex-direction:column}
.todo li{display:grid;grid-template-columns:64px minmax(0,1fr) auto;gap:12px;align-items:center;padding:12px 0;border-bottom:1px solid var(--line)}.todo li:last-child{border-bottom:0}
.todo li.todo-0{display:block;color:var(--ink-2)}.todo .uk-t{font-weight:600}
.todo .d{font-variant-numeric:tabular-nums;font-size:.75rem;color:var(--ink-2);min-width:0}.todo .d b{display:block;font-size:1rem;color:var(--ink)}
.uk-hw{display:block;margin-top:4px}.uk-akce{display:flex;flex-wrap:wrap;align-items:center;gap:0 4px;margin-left:-8px}.uk-hot{font:inherit;font-size:.875rem;font-weight:600;color:var(--accent);background:none;border:0;padding:4px 8px;border-radius:4px;cursor:pointer;min-height:32px}.uk-hot:hover,.uk-akce .kalmenu.tiche>summary:hover{background:var(--surface-2)}.uk-akce .kalmenu.tiche>summary{margin:0;min-height:32px;padding:4px 8px;border:0;height:auto}.uk-akce .kalmenu.tiche>summary .ico{display:none}.uk-pozn{display:block;color:var(--ink-2)}.uk-ok .uk-t,.uk-ok .pl-txt>div:first-child{text-decoration:line-through;color:var(--ink-2)}.uk-ok .chip.warn,.uk-ok .kalmenu,.uk-ok .d-kdy{display:none}.uk-ok .d,.uk-ok .when{opacity:.6}@media (pointer:coarse){.uk-hot{min-height:44px}}.todo li.po:not(.uk-ok) .d{color:var(--warn)}.todo .chip{vertical-align:1px;margin-left:4px}
/* Přehled: souhrn „Jak na tom jste“ (počty + pruh + dlaždice oblastí) a dvojice rovnocenných bloků vedle sebe */
.pr-hero{display:flex;flex-direction:column;gap:16px}
/* souhrn „Jak na tom jste“: řádek s počty pod nadpisem a tenký pruh z dílků (jeden na oblast); pořadí v textu
   i v pruhu: v pořádku → pozornost → vysoké riziko → bez dat (reference/design.md → Přehled) */
.pr-sub{display:flex;flex-wrap:wrap;gap:2px 14px;margin:2px 0 0;font-size:.875rem;color:var(--ink-2)}.pr-sub span{display:inline-flex;align-items:center;gap:6px}
.pr-li{width:8px;height:8px;border-radius:50%;flex:none}.pr-li.ok{background:var(--ok)}.pr-li.warn{background:var(--warn)}.pr-li.bad{background:var(--bad)}.pr-li.neutral{background:color-mix(in srgb,var(--ink-2) 40%,var(--surface))}
.pr-hero>.ph{margin-bottom:0}.pr-bar{display:flex;gap:4px;height:8px;margin:0;padding:0;list-style:none}.pr-bar i{flex:1;border-radius:4px}.pr-bar .ok{background:var(--ok)}.pr-bar .warn{background:var(--warn)}.pr-bar .bad{background:var(--bad)}.pr-bar .neutral{background:color-mix(in srgb,var(--ink-2) 40%,var(--surface))}

.pr-hero{container-type:inline-size}.pr-obl{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}@container (min-width:880px){.pr-obl{grid-template-columns:repeat(5,minmax(0,1fr))}}
.pr-o{display:flex;flex-direction:column;border:1px solid var(--line);border-radius:12px;background:var(--surface);transition:box-shadow .2s,border-color .2s}
.pr-o.warn{background:color-mix(in srgb,var(--warn-soft) 70%,var(--surface));border-color:var(--warn)}
.pr-o.bad{background:color-mix(in srgb,var(--bad-soft) 70%,var(--surface));border-color:var(--bad)}
.pr-o.neutral{background:var(--surface-2)}.pr-o:hover{box-shadow:var(--shadow8);border-color:var(--accent)}
.pr-o>a{flex:1;display:flex;flex-direction:column;gap:4px;padding:12px 16px;color:var(--ink);text-decoration:none;border-radius:12px}.pr-o>a:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
.pr-oh{display:flex;align-items:flex-start;gap:8px;font-size:.875rem;line-height:20px}.pr-oh .ikst{flex:none}.pr-oh .ikst{width:20px;height:20px;font-size:.75rem}.pr-o.neutral .ikst{background:var(--surface)}
.pr-v{font-family:var(--f-display);font-size:1.25rem;font-weight:600;line-height:1.3;font-variant-numeric:tabular-nums}
.pr-p{font-size:.875rem;color:var(--ink-2);line-height:1.4}
.pr-o .k-sim{display:block;padding:0 16px 12px;font-size:.75rem;color:var(--ink-2)}.pr-o .k-sim a{color:var(--accent)}
.pr-par{display:flex;flex-wrap:wrap;gap:20px;align-items:stretch}.pr-par>*{flex:1 1 min(440px,100%);min-width:0}
.pr-par>.pr-ukoly{flex:3 1 min(440px,100%)}.pr-par>.mp-hero{flex:2 1 min(340px,100%)}   /* úkoly víc místa (60 : 40) – hlavní práce Přehledu; bez breakpointu, zalomí se samo */.pr-par:empty{display:none}
/* Přehled: Jak na tom jste | Objevujte vedle sebe, když má obsah aspoň 800 px (kontejner, ne okno – menu vedle bere místo);
   dlaždice v mřížce 6 sloupců se šířkou podle sire_dlazdic (s6 celá, s3 polovina, jinak třetina). reference/design.md → Přehled */
.pr-top{container:prtop/inline-size}.pr-in>.panel{margin:0}.pr-in>.panel+.panel{margin-top:20px}
@container prtop (min-width:800px){
.pr-in.s-ob{display:grid;grid-template-columns:minmax(0,2fr) minmax(0,1fr);gap:20px;align-items:stretch}.pr-in.s-ob>.panel+.panel{margin-top:0}
/* oba panely stejně vysoké (spodní hrany zarovnané): karty Objevujte se rozdělí o zbylou výšku, odkaz karty dole */
.s-ob>.ob{display:flex;flex-direction:column}.s-ob>.ob>.ob-karty{flex:1}.s-ob .ob-karty>.ob-k{flex:1 1 auto}
.s-ob .pr-obl{grid-template-columns:repeat(6,minmax(0,1fr))!important;gap:8px}.s-ob .pr-o{grid-column:span 2}.s-ob .pr-o.s3{grid-column:span 3}.s-ob .pr-o.s6{grid-column:1/-1}
.s-ob .pr-o>a{padding:12px;gap:2px}.s-ob .pr-v{font-size:1.25rem}.s-ob .pr-p{font-size:.75rem}
.s-ob .ob-karty{display:flex;flex-direction:column;gap:8px}.s-ob .ob-k{padding:12px 16px;gap:4px}.s-ob .ob-t{font-size:1rem}
.s-ob .ob-x{font-size:.75rem;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}}
/* telefon: karty Objevujte vedle sebe na posouvání prstem (kus další karty napoví), tečky ukazují, kde jste */
@media (max-width:639px){.ob .ob-karty{display:flex;overflow-x:auto;scroll-snap-type:x mandatory;gap:12px;margin:0 -16px;padding:0 16px 4px;scrollbar-width:none}
.ob .ob-karty::-webkit-scrollbar{display:none}.ob .ob-karty>.ob-k{flex:0 0 82%;scroll-snap-align:start}
.ob-tecky{display:flex;justify-content:center;gap:6px;margin-top:8px}.ob-tecky i{width:6px;height:6px;border-radius:3px;background:var(--line);transition:width .2s,background .2s}.ob-tecky i.on{width:16px;background:var(--accent)}}
.ob-tecky{display:none}@media (max-width:639px){.ob-tecky{display:flex}}.pr-par>.panel{margin:0}
.pr-par2 .hr-karta{flex-wrap:wrap;align-content:center}.pr-par2 .hr-tx{flex-basis:calc(100% - 64px)}.pr-par2 .hr-btn{margin-left:64px}
.pr-obl{grid-template-columns:repeat(2,minmax(0,1fr));gap:8px}.pr-o>a{padding:12px}.pr-o .k-sim{padding:0 12px 12px}.pr-v{font-size:1rem}.pr-par2 .hr-btn{margin-left:0}}
.kal-ik{min-width:36px;min-height:36px;padding:0;justify-content:center}.kal-ik svg{margin:0}
@media (max-width:900px){.todo li:has(.kal-ik){grid-template-columns:auto minmax(0,1fr) auto}.todo li:has(.kal-ik) .kalmenu{grid-column:auto}.todo li:has(.kal-ik) .kalpop{left:auto;right:0}.kal-ik{min-width:44px;min-height:44px}}
@media (max-width:639px){.todo li:has(.kal-ik){grid-template-columns:minmax(0,1fr) auto;column-gap:8px}.todo li:has(.kal-ik)>.d{grid-column:1;grid-row:1}.todo li:has(.kal-ik)>span:not(.d){grid-column:1;grid-row:2}.todo li:has(.kal-ik) .kalmenu{grid-column:2;grid-row:1/span 2;align-self:start}}
/* Přehled: mapa těla jako výrazná karta */
.mp-hero{position:relative;margin:0;--fw:clamp(140px,30%,190px)}   /* šířka postavy: dost velká, aby byly vidět body (rozhodnutí autora 2026-12-23) */
.mp-hero-fig{position:absolute;right:20px;top:76px;bottom:16px;width:var(--fw);display:block}.mp-hero-fig .mp-fig{position:absolute;right:0;bottom:0;height:min(100%,calc(var(--fw) * 500 / 280));width:auto;flex:none;margin:0;transition:transform .3s;transform-origin:50% 100%}.mp-hero .mp-zl{display:none}.mp-hero:hover .mp-hero-fig .mp-fig{transform:scale(1.03)}
.mp-hero .mp-z{width:12px;height:12px;margin:-6px 0 0 -6px}.mp-hero .mp-z.st-prodelana{width:10px;height:10px;margin:-5px 0 0 -5px}
.mp-hero-t{display:flex;flex-direction:column;gap:8px;min-width:0}.mp-hero-t h2{margin:0}.mp-hero-v{margin:0;color:var(--ink-2)}
.mp-hero-l{list-style:none;margin:4px 0 0;padding:0;display:flex;flex-direction:column}
.mp-hero-l a{display:grid;grid-template-columns:10px minmax(0,1fr) 18px;gap:0 10px;align-items:center;padding:8px;margin:0 -8px;border-radius:8px;color:var(--ink);text-decoration:none;min-height:44px}
.mp-hero-l a:hover{background:var(--surface-2)}.mp-hero-l b{font-weight:600;font-size:.875rem}.mp-hero-l span{grid-column:2;font-size:.75rem;color:var(--ink-2)}.mp-hero-l .mp-sip{grid-column:3;grid-row:1/span 2;color:var(--ink-2)}.mp-hero-l .mp-dot{grid-row:1;align-self:center}
.mp-hero-l{margin-right:calc(var(--fw) + 16px)}.mp-hero-dal{margin:2px calc(var(--fw) + 16px) 0 0}.mp-hero-dal a{color:var(--ink-2)}.mp-hero-t>.ph{margin-bottom:0}
@media (max-width:639px){.mp-hero{--fw:116px}.mp-hero-fig{right:16px;bottom:12px;top:72px}}
/* Přehled: Objevujte – 3 náhodné karty */
.ob-karty{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(260px,100%),1fr));gap:12px}
@media (min-width:640px){:not(.s-ob)>.ob>.ob-karty::before,:not(.s-ob)>.ob>.ob-karty::after{display:none}}   /* vyblednutí jen u posuvného pásu v mobilu – v mřížce by pseudo-prvek zabral první buňku */
.ob-k{display:flex;flex-direction:column;gap:8px;padding:16px;border:1px solid var(--line);border-radius:12px;background:var(--surface-2);color:var(--ink);text-decoration:none;min-width:0;transition:box-shadow .2s,border-color .2s}
a.ob-k:hover{box-shadow:var(--shadow8);border-color:var(--accent)}a.ob-k:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
.ob-e{display:inline-flex;align-items:center;gap:6px;font-size:.75rem;font-weight:600;color:var(--ink-2)}.ob-e{line-height:16px}.ob-e .ico{width:14px;height:14px;flex:none}
.ob-t{font-family:var(--f-display);font-size:1rem;font-weight:600;line-height:1.4}.ob-x{font-size:.875rem;color:var(--ink-2);line-height:1.45}
.ob-a{margin-top:auto;padding-top:4px;font-size:.875rem;font-weight:600;color:var(--accent)}.ob-a{text-decoration:none}.ob-f .ob-a:hover,a.ob-k:hover .ob-a{text-decoration:underline}.ob-vys:focus{outline:none}.ob-f .ob-a{align-self:flex-start}
.ob-f{background:color-mix(in srgb,var(--accent-soft) 70%,var(--surface-2))}
.ob-volby{display:flex;gap:8px}.ob-volby .btn{flex:1;justify-content:center;min-height:36px;background:var(--surface)}
.ob-vys{display:flex;flex-direction:column;gap:6px}.ob-vys:empty{display:none}.ob-ver{display:flex;align-items:center;gap:8px}.ob-arg{font-size:.875rem;line-height:1.45}.ob-zd{font-size:.75rem;color:var(--ink-2)}
.ob-ok{border-color:color-mix(in srgb,var(--ok) 45%,var(--line))}.ob-ne{border-color:color-mix(in srgb,var(--warn) 45%,var(--line))}
#ob-mix .ico{width:16px;height:16px}
@media (pointer:coarse){.ob-volby .btn{min-height:44px}}
@media (pointer:coarse){.pr-o .k-sim a,.ob-a,.ob-zd a{position:relative;color:var(--ink-2);text-decoration-color:color-mix(in srgb,var(--ink-2) 45%,transparent)}.ob-zd a:hover{color:var(--ink)}.pr-o .k-sim a::after,.ob-f .ob-a::after,.ob-zd a::after{content:"";position:absolute;inset:-12px -4px}.dlg-x,.hl-x{min-width:44px;min-height:44px}.side .zrusit{min-height:44px}.skip{min-height:44px}h1.bc .bc-r,a.tel,a.mp-odk{position:relative}h1.bc .bc-r::after,a.mp-odk::after{content:"";position:absolute;inset:-8px -4px}a.mp-odk::after{inset:-12px -4px}a.tel::after{content:"";position:absolute;inset:-14px -4px}}
@media (prefers-reduced-motion:reduce){.ob-k,.mp-hero-fig .mp-fig{transition:none}.mp-hero:hover .mp-hero-fig .mp-fig{transform:none}}
@media (prefers-reduced-motion:reduce){.pr-o{transition:none}}
/* shrnutí v odrážkách */
.body-list{margin:0;padding:0;list-style:none;display:flex;flex-direction:column;gap:8px}
.body-list li{display:grid;grid-template-columns:22px minmax(0,1fr);gap:8px;font-size:1rem}.body-list li .ico{stroke:var(--accent)}
/* typ zdroje doporučení */
.rec.postup{border-left-color:var(--accent)}.rec.lekar{border-left-color:var(--ink-2)}
.rec.uvaha{border-left:4px dashed var(--ink-2)}.rec .verify{font-size:.75rem;color:var(--ink-2)}
@media (max-width:900px){
 .side .navlist,.side-foot,.side .navgroup{display:none!important}.side{padding:10px max(16px,env(safe-area-inset-left,0px))}
 .mobnav{display:flex;position:fixed;left:0;right:0;bottom:0;z-index:30;background:var(--surface);border-top:1px solid var(--line);
  padding:6px max(8px,env(safe-area-inset-left,0px)) calc(6px + env(safe-area-inset-bottom,0px)) max(8px,env(safe-area-inset-right,0px));display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:4px}
 .mobnav a{display:flex;flex-direction:column;align-items:center;gap:2px;font-size:.75rem;color:var(--ink-2);text-decoration:none;padding:4px 2px;border-radius:8px;min-width:0;white-space:nowrap}
 .mobnav a.on{color:color-mix(in srgb,var(--accent) 80%,var(--ink));background:var(--accent-soft)}
 .msheet{margin:auto 0 0;width:100%;max-width:100%;height:calc(100dvh - 12px - env(safe-area-inset-top,0px));max-height:none;border-radius:12px 12px 0 0;padding-bottom:env(safe-area-inset-bottom,0px)}.msheet .dlg-in{padding:16px 16px 12px}.msheet .dlg-hl{margin:-16px -16px 12px;padding:16px;align-items:center;border-bottom:1px solid var(--line)}.msheet .dlg-x{margin:-8px -8px -8px 0}.msheet .menu-vse{margin:0;padding:0;overflow:visible}.msheet[open]{animation:msheet .2s ease-out}@keyframes msheet{from{transform:translateY(24px);opacity:0}}@media (prefers-reduced-motion:reduce){.msheet[open]{animation:none}}main:focus{outline:none}main.nav-in>.wrap{animation:nav-in .16s ease-out}@keyframes nav-in{from{opacity:0}}html.nacita main>.wrap{opacity:.55;transition:opacity .2s}@media (prefers-reduced-motion:reduce){main.nav-in>.wrap{animation:none}}.menu-vse{display:flex;flex-direction:column;gap:2px}.menu-vse a{padding:10px 12px;font-size:1rem}.menu-vse .navgroup{padding:16px 12px 4px;margin:8px 0 0}.menu-vse .navgroup:first-child{padding-top:0;margin-top:0;border-top:0}
 main{padding-top:16px;padding-bottom:calc(90px + env(safe-area-inset-bottom,0px))}
 html{scroll-padding-top:calc(80px + env(safe-area-inset-top,0px));scroll-padding-bottom:calc(72px + env(safe-area-inset-bottom,0px))}/* fokus z klávesnice se neschová pod hlavičku (69 px) ani pod spodní lištu (60 px) – WCAG 2.4.11 */
 .todo .kalpop{left:auto;right:0}}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}
@media screen{[data-theme="dark"] .karta{--k-bg:var(--surface);--k-ink:var(--ink);--k-2:var(--ink-2);--k-line:var(--line);--k-acc:var(--accent)}}@media screen and (prefers-color-scheme:dark){:root:not([data-theme="light"]) .karta{--k-bg:var(--surface);--k-ink:var(--ink);--k-2:var(--ink-2);--k-line:var(--line);--k-acc:var(--accent)}}@media (min-width:901px){body{background:var(--bg-out)}.app{gap:12px;padding:12px}.side{top:12px;height:calc(100vh - 24px);border:1px solid var(--line);border-radius:16px}main::-webkit-scrollbar-track{margin-block:16px}main:focus{outline:none}.app{height:100vh;min-height:0}main{background:var(--bg);border:1px solid var(--line);border-radius:16px;height:calc(100vh - 24px);overflow-y:auto;overscroll-behavior:contain;padding-inline:32px;padding-top:20px}main>.wrap>.head h1{line-height:1.2}.wrap{max-width:1600px}}@media (display-mode:standalone) and (max-width:900px){html{height:100%}body{height:100%;display:flex;flex-direction:column;overflow:hidden}.app{flex:1 1 auto;min-height:0;display:flex;flex-direction:column}.side{position:static;flex:none}main{flex:1 1 auto;min-height:0;overflow-y:auto;overscroll-behavior-y:contain;padding-bottom:28px}.mobnav{position:relative;flex:none}}.tisk-pata{display:none}@media (max-width:639px){.tisk-btn{display:none}}
ol.start{margin:4px 0 0;padding-left:22px}ol.start li{margin:8px 0}
.hist-ovl{display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center;margin:0 0 12px}.hist-ovl .sbox{flex:1 1 220px}
thead:has(.th-raz) th{vertical-align:middle}
.th-raz{font:inherit;font-weight:inherit;color:inherit;background:none;border:0;padding:0;min-height:44px;display:flex;align-items:center;gap:6px;cursor:pointer;text-align:left}
.th-raz:hover{color:var(--accent)}.th-raz .sip{font-size:.75rem;min-width:.8em}
@media print{.jp-pro a,.ck-akce,.ck-seg button[aria-pressed="false"]{display:none!important}.ck-seg button{border:0!important;background:none!important;color:inherit!important;padding:0!important;font-weight:600}.str-p[hidden]{display:block!important}.side,.noprint,.mobnav,.skip,.pata,.ck-tabs,.ck-akce,.ck-mini,.sim-odk{display:none!important}.tisk-pata{display:block;margin:12px 0 0;color:var(--ink-2)}.ck-grid,.ck-vysl,.kr-odem li{break-inside:avoid}main{padding-bottom:0!important}.karta th,.karta td{padding-top:4px!important;padding-bottom:4px!important}.app{display:block}body{background:#fff}main{padding:0;border:0;border-radius:0;background:none;min-height:0;height:auto;overflow:visible}.app{padding:0;height:auto}.karta{box-shadow:none;border:0;padding:0;max-width:none}@page{size:A4;margin:14mm}}
/* Telefon (Fluent 2 small + medium, pod 640 px): text dostane celou šířku – nic vedle sebe, co ho mačká do úzkého sloupce */
@media (max-width:639px){.panel{padding:16px}.ph{flex-wrap:wrap;row-gap:6px}.ph>h2,.ph>h3{flex:1 1 auto;min-width:0}.dg-ch{min-width:0;overflow-wrap:anywhere}.dg-ch .term.mkn{white-space:normal;overflow-wrap:anywhere;min-width:0;max-width:100%}.todo li{grid-template-columns:minmax(0,1fr);gap:8px}.todo .d{display:flex;align-items:baseline;gap:8px;min-width:0;text-align:left}.todo .d b{display:inline;font-size:1rem}.list>li:has(>.when),.list>li:has(>.chip:first-child){flex-direction:column;gap:6px}.list>li>.when{flex-direction:row;align-items:center;min-width:0;gap:8px}.zm li{flex-direction:column;gap:2px}.zm .zt{min-width:0}.lab-top{flex-wrap:wrap}table.stk thead{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}table.stk,table.stk tbody,table.stk tr,table.stk td{display:block;width:auto;max-width:none!important}table.stk tr{padding:10px 0;border-bottom:1px solid var(--line)}table.stk tr:last-child{border-bottom:0}table.stk td{border:0;padding:2px 0}table.stk td[data-l]:not(:first-child)::before{content:attr(data-l);display:block;font-size:.75rem;color:var(--ink-2);margin-top:4px}table.stk td:first-child{font-size:1rem}table.stk thead .th-raz{visibility:hidden}}
/* hledání v hlavičce (Fluent 2 SearchBox): lupa vlevo, křížek jen s textem, návrhy pod polem, Enter = všechny výsledky */
::highlight(ev-hledat),::highlight(ev-hledat-m){background:color-mix(in srgb,var(--warn) 35%,transparent);color:inherit}.hl-uk{margin-top:4px;padding-left:8px;border-left:2px solid var(--line);color:var(--ink-2)}.side input{padding-right:36px}.side input::-webkit-search-cancel-button{-webkit-appearance:none;display:none}.hl-x{position:absolute;right:2px;top:50%;transform:translateY(-50%);width:32px;height:32px;padding:0;border:0;border-radius:4px;background:none;color:var(--ink-2);display:inline-flex;align-items:center;justify-content:center;cursor:pointer}.hl-x[hidden]{display:none}.hl-x:hover{background:var(--surface)}.side form .hl-x svg{position:static;transform:none;width:16px;height:16px;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round}.hl-nav{position:absolute;left:0;right:0;top:calc(100% + 4px);z-index:40;background:var(--surface);border:1px solid var(--line);border-radius:8px;box-shadow:var(--shadow8);padding:4px;max-height:min(70vh,560px);overflow:auto}.hl-nav[hidden]{display:none}.side.hledam{overflow:visible}.hl-nav a{display:flex;flex-direction:column;justify-content:center;gap:2px;min-height:44px;padding:6px 10px;border-radius:4px;color:var(--ink);text-decoration:none}.hl-nav a b{font-weight:600;font-size:.875rem;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}.hl-nav a span{font-size:.75rem;color:var(--ink-2)}.hl-nav a:hover,.hl-nav a.on{background:var(--surface-2)}.hl-nav .hl-vse{margin-top:4px;border-top:1px solid var(--line);border-radius:0 0 4px 4px;color:var(--accent);font-weight:600;font-size:.875rem}.hl-nav p{margin:0;padding:10px;color:var(--ink-2);font-size:.875rem}
/* dlaždice Tělo: karta aspoň 240 px široká (Fluent – karty se přeskládají, nemačkají) */
.tiles.t5{grid-template-columns:repeat(auto-fill,minmax(240px,1fr))}
.jak-pas{margin:8px 0 0}.hodnoty td,.hodnoty th[scope=row]{vertical-align:baseline;font-size:.875rem;text-align:left}.hodnoty th[scope=row]{font-weight:600;color:var(--ink)}.hodnoty .h-v,.hodnoty .h-kdy{white-space:nowrap}.hodnoty .chip{margin-left:6px}@media (max-width:639px){.hodnoty,.hodnoty tbody{display:block}.hodnoty thead{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}.hodnoty tr{display:grid;grid-template-columns:minmax(0,1fr) auto;column-gap:12px;row-gap:2px;padding:10px 0;border-bottom:1px solid var(--line)}.hodnoty tr:last-child{border-bottom:0}.hodnoty td,.hodnoty th[scope=row]{display:block;border:0;padding:0}.hodnoty td{min-width:0!important;max-width:none!important}.hodnoty td:nth-child(2){text-align:right}.hodnoty .h-kdy,.hodnoty .h-po{grid-column:1/-1;font-size:.75rem;color:var(--ink-2);white-space:normal}.hodnoty .h-po:empty{display:none}}.graf-h{margin:16px 0 4px;font-size:1rem}.graf-h:first-of-type{margin-top:4px}.graf-msg{margin:8px 0}.jak-pas ol{margin:6px 0 0;padding-left:1.3em;display:flex;flex-direction:column;gap:2px}
/* Fluent 2: dotykové cíle aspoň 44 × 44 px */
/* MessageBar warning (Fluent 2): panel Pozor na Přehledu, kombinace léků */
.pz{background:var(--warn-soft);border:1px solid color-mix(in srgb,var(--warn) 40%,transparent);border-left:4px solid var(--warn)}
.pz-in{display:flex;gap:12px;align-items:flex-start}.pz-ik{flex:none;display:grid;place-items:center;width:24px;height:24px;border-radius:50%;background:var(--warn);color:var(--surface);font-weight:700;font-size:.875rem;margin-top:2px}
.pz h2{margin:0 0 6px;font-size:1rem}.pz-l{margin:0;padding-left:18px}.pz-l li{margin:4px 0}.pz-l a{white-space:nowrap}
/* ---- dávka C (design.md): pořadí Přehledu v telefonu, nízké okno, jednotné rozbalovače, dotykové cíle ---- */
.term.tip-x::after{content:none!important}
a.term.mkn{font:400 .75rem/1.4 var(--f-mono);color:var(--ink-2);white-space:nowrap}
/* Přehled v telefonu: Jak na tom jste → (Pozor) → Co máte udělat → Mapa → Objevujte → doporučení → změny (bloky .wrap jsou flex column) */
@media (max-width:639px){.pr-top,.pr-in,.pr-par{display:contents}.pr-in>.panel,.pr-par>.panel{margin:0!important}
 .wrap:has(.pr-hero)>.pz{order:1}.pr-par>.pr-ukoly{order:2}.pr-par>.mp-hero{order:3}.pr-in>.ob,.wrap>.ob{order:4}.wrap>.pr-dop{order:5}.wrap>#zmeny{order:6}.wrap>.pata{order:7}}
/* telefon na šířku / zoom 200 % (nízké okno): horní lišta odjede s obsahem, spodní lišta jen ikony, mapa do výšky okna mezi lištami */
@media (max-width:900px) and (max-height:500px){.side{position:static}.mobnav{padding-top:2px;padding-bottom:calc(2px + env(safe-area-inset-bottom,0px))}
 .mobnav a{padding:2px;min-height:44px;justify-content:center}.mobnav a span{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
 main{padding-bottom:calc(64px + env(safe-area-inset-bottom,0px))}html{scroll-padding-top:8px;scroll-padding-bottom:56px}
 .mp{--mp-h:max(240px,calc(100dvh - 72px))}}
/* rozbalovače: jeden vzhled jako .sbal – celý řádek klikací, šipka vpravo (dolů / nahoru), aspoň 24 px, dotyk 44 px */
details:not(.sbal):not(.pripad):not(.r-row):not(.lab-den):not(.kalmenu):not(.pr-vse):not(.mp-vic)>summary:not(.btn){position:relative;display:block;padding-right:28px;min-height:24px;border-radius:4px}
details:not(.sbal):not(.pripad):not(.r-row):not(.lab-den):not(.kalmenu):not(.pr-vse):not(.mp-vic)>summary:not(.btn)::before{content:none;display:none}
details:not(.sbal):not(.pripad):not(.r-row):not(.lab-den):not(.kalmenu):not(.pr-vse):not(.mp-vic)>summary:not(.btn)::after{content:"";position:absolute;right:8px;top:50%;width:7px;height:7px;margin-top:-6px;border-right:2px solid currentColor;border-bottom:2px solid currentColor;transform:rotate(45deg);transition:transform .15s}
details:not(.sbal):not(.pripad):not(.r-row):not(.lab-den):not(.kalmenu):not(.pr-vse):not(.mp-vic)[open]>summary:not(.btn)::after{transform:rotate(225deg);margin-top:-2px}
details:not(.sbal):not(.pripad):not(.r-row):not(.lab-den):not(.kalmenu):not(.pr-vse):not(.mp-vic)>summary:not(.btn):hover{background:var(--band)}
details.panel:not(.pripad):not(.lab-den)>summary:not(.btn){margin:-4px -8px;padding:4px 36px 4px 8px}details.panel:not(.pripad):not(.lab-den)>summary:not(.btn)::after{right:16px}
@media (pointer:coarse){details>summary,details:not(.sbal):not(.pripad):not(.r-row):not(.lab-den):not(.kalmenu):not(.pr-vse):not(.mp-vic)>summary:not(.btn),.uk-hot,.uk-akce .kalmenu.tiche>summary{min-height:44px}details:not(.sbal):not(.pripad):not(.r-row):not(.lab-den):not(.kalmenu):not(.pr-vse):not(.mp-vic)>summary:not(.btn){display:flex;align-items:center;flex-wrap:wrap;column-gap:0;padding-block:0}}
/* dotykové cíle: drobky v titulku 44 px na dotyku, drobné odkazy a rozbalovače aspoň 24 px (WCAG 2.2) */
@media not (pointer:coarse){.maplink,a.small{display:inline-block;min-height:24px}}@media (pointer:coarse){h1.bc .bc-r{display:inline-flex;align-items:center;min-height:44px;vertical-align:middle}h1.bc .bc-r::after{content:none}}
.pr-jak{white-space:nowrap}.pr-hero>.ph{flex-wrap:nowrap}.pr-hero>.ph>div{flex:1 1 auto;min-width:0}@media (max-width:639px){.btn.pr-jak{position:relative;align-self:flex-start;justify-content:center;width:32px;min-width:32px;height:32px;min-height:32px;padding:0}.pr-jak span{display:none}}@media (max-width:639px) and (pointer:coarse){.pr-jak::after{content:"";position:absolute;inset:-6px}}
/* patička: dotyková plocha odkazů přes ::after (min-height by roztáhl řádkování textu) */
@media (pointer:coarse){.pata a{position:relative;display:inline-block}.pata a::after{content:"";position:absolute;inset:-12px -4px}}
.uvod-l{margin:0;padding-left:20px}.uvod-l li{margin:2px 0}
@media (pointer:coarse){.brand .wm{position:relative}.brand .wm::after{content:"";position:absolute;inset:-10px -4px}.btn,.filtry button,.seg-ctl label,summary.btn,.kalmenu>summary,.vrozsah select,.side input,.hledat-ok,summary{min-height:44px}a.small,a.maplink,a.back,.az a,.akce-t,div.small.muted>a:not(.term){display:inline-flex;align-items:center;min-height:44px}.az a{min-width:44px;justify-content:center}details summary{padding-block:11px}input[type=radio],input[type=checkbox]{width:20px;height:20px}label:has(>input[type=radio]),label:has(>input[type=checkbox]){min-height:44px;align-items:center}.term-mkn,.mkn{min-height:44px;display:inline-flex;align-items:center}}
""" + CSS_SIM + CSS_SH + CSS_KROKY + CSS_TLAK + CSS_SRDCE + CSS_VIZ + CSS_SEZENI + CSS_OBRAZOVKA + CSS_ALKOHOL + CSS_NAPOJE + CSS_KOURENI + CSS_JIDLO + CSS_MAKRA + CSS_POSIL + CSS_EVF


JS_TERM = """<script>
function evPojmy(){if(document.documentElement.classList.contains('bez-pojmu'))document.querySelectorAll('.term.sl').forEach(t=>t.tabIndex=-1)}evPojmy();document.addEventListener('evido-nova',evPojmy);
/* vysvětlivky: na dotykových zařízeních první klepnutí ukáže popisek, druhé otevře slovníček */
function tipPos(t){if(!t)return;t.style.setProperty('--tip-x','0px');requestAnimationFrame(()=>{const r=t.getClientRects()[0]||t.getBoundingClientRect(),vw=document.documentElement.clientWidth;const a=getComputedStyle(t,'::after');let w=parseFloat(a.width)+parseFloat(a.paddingLeft||0)+parseFloat(a.paddingRight||0);if(!w)w=Math.min(300,vw*.8);let x=Math.min(0,vw-12-r.left-w);x=Math.max(x,12-r.left);t.style.setProperty('--tip-x',x+'px');const sc=t.closest('main')||document.documentElement,dol=Math.min(innerHeight,sc===document.documentElement?innerHeight:sc.getBoundingClientRect().bottom);const h=parseFloat(a.height)+16||80;const hore=Math.max(0,sc===document.documentElement?0:sc.getBoundingClientRect().top);t.classList.toggle('tip-nahoru',r.top-h-8>hore||r.bottom+h+8>dol)})}
['mouseover','focusin'].forEach(n=>document.addEventListener(n,ev=>{const t=ev.target.closest&&ev.target.closest('.term');if(t)tipPos(t)}));
/* křížek „Vymazat“ u polí hledání na stránce: viditelný jen s textem, vymaže a vrátí fokus (stránka dostane událost input) */
const evSbox=()=>document.querySelectorAll('.sbox').forEach(b=>{const i=b.querySelector('input'),x=b.querySelector('.hl-x');if(i&&x)x.hidden=!i.value});document.addEventListener('DOMContentLoaded',evSbox);document.addEventListener('evido-nova',evSbox);
document.addEventListener('input',ev=>{const b=ev.target.closest&&ev.target.closest('.sbox');if(b)b.querySelector('.hl-x').hidden=!ev.target.value});
document.addEventListener('click',ev=>{const x=ev.target.closest&&ev.target.closest('.sbox .hl-x');if(!x)return;const i=x.parentNode.querySelector('input');i.value='';x.hidden=true;i.dispatchEvent(new Event('input',{bubbles:true}));i.focus()});
/* bublina nad odkazem (pod ním jen když nahoře není místo); Esc ji zavře (WCAG 1.4.13), znovu se ukáže po dalším najetí / fokusu */
document.addEventListener('keydown',ev=>{if(ev.key==='Escape')document.querySelectorAll('.term').forEach(t=>{if(t.matches(':hover,:focus-visible,.open')){t.classList.remove('open');t.classList.add('tip-x')}})});
['mouseout','focusout'].forEach(n=>document.addEventListener(n,ev=>{const t=ev.target.closest&&ev.target.closest('.term');if(t)t.classList.remove('tip-x')}));
document.addEventListener('click',ev=>{const t=ev.target.closest('.term');document.querySelectorAll('.term.open').forEach(x=>{if(x!==t)x.classList.remove('open')});
 if(!t)return;if(matchMedia('(hover: none)').matches&&!t.classList.contains('open')){ev.preventDefault();t.classList.add('open');tipPos(t)}});
/* main se fokusuje jen po měkké navigaci (JS_NAV) – při prvním načtení ne (čtečka by přeskočila začátek, rámeček na obsahu) */
""" + JS_EVF + """
/* nabídka kalendáře: zavřít kliknutím jinam, výběrem volby nebo klávesou Esc */
const evStk=()=>document.querySelectorAll('table.stk').forEach(t=>{const h=[...t.querySelectorAll('thead th')].map(th=>th.querySelector('.sr')?'':th.textContent.replace(/[▲▼]/g,'').trim());t.querySelectorAll('tbody tr').forEach(tr=>[...tr.children].forEach((td,i)=>{if(h[i])td.dataset.l=h[i]}))});document.addEventListener('DOMContentLoaded',evStk);document.addEventListener('evido-nova',evStk);(function(){const f=document.querySelector('.side form[role=search]');if(!f)return;const i=f.querySelector('input'),x=f.querySelector('.hl-x'),nav=f.querySelector('.hl-nav');let akt=-1,nac=null;const T0='Nic nenalezeno.',TV='Všechny výsledky';
""" + JS_NORM + JS_ESC + JS_ZVYRAZNI + """
const nacti=()=>nac||(nac=new Promise(r=>{if(typeof IDX!=='undefined')return r();if(window.evSifra)return evSifra.skript('hledat.js').then(r,r);const sc=document.createElement('script');sc.src='hledat.js';sc.onload=sc.onerror=r;document.head.appendChild(sc)}));
const zavri=()=>{if(window.CSS&&CSS.highlights)CSS.highlights.delete('ev-hledat-m');nav.hidden=true;i.setAttribute('aria-expanded','false');i.removeAttribute('aria-activedescendant');akt=-1};
function ukaz(){x.hidden=!i.value;const t=norm(i.value).split(/\\s+/).filter(Boolean);if(!t.length||typeof IDX==='undefined'){zavri();return}
 const s=evSlova(IDX.map(o=>o.n),t);let r=evRad(IDX.filter(o=>s.every(w=>evMa(o.n,w))),s);if(!r.length&&s.length>1)r=IDX.map((o,k)=>[s.filter(w=>evMa(o.n,w)).length,k,o]).filter(z=>z[0]).sort((a,b)=>b[0]-a[0]||a[1]-b[1]).map(z=>z[2]);const top=r.slice(0,6);
 nav.innerHTML=(top.length?top.map((o,k)=>'<a role="option" aria-selected="false" id="hl-o'+k+'" href="'+esc(o.u)+'"><b>'+esc(o.t)+'</b><span>'+esc(o.k)+'</span></a>').join(''):'<p>'+T0+'</p>')
  +(r.length>top.length?'<a role="option" aria-selected="false" id="hl-o'+top.length+'" class="hl-vse" href="hledat.html?q='+encodeURIComponent(i.value)+'">'+TV+' ('+r.length+')&nbsp;→</a>':'');
 nav.hidden=false;i.setAttribute('aria-expanded','true');akt=-1;zvyrazni([...nav.querySelectorAll('a:not(.hl-vse) b')],s,'ev-hledat-m')}
function posun(d){const o=[...nav.querySelectorAll('a')];if(!o.length)return;akt=(akt+d+o.length)%o.length;o.forEach((a,k)=>{a.classList.toggle('on',k===akt);a.setAttribute('aria-selected',String(k===akt))});i.setAttribute('aria-activedescendant',o[akt].id);o[akt].scrollIntoView({block:'nearest'})}
i.addEventListener('focus',()=>{nacti().then(()=>{if(i.value)ukaz()})});
i.addEventListener('input',()=>{x.hidden=!i.value;nacti().then(ukaz)});
i.addEventListener('keydown',ev=>{if(ev.key==='ArrowDown'){ev.preventDefault();if(nav.hidden)ukaz();posun(1)}else if(ev.key==='ArrowUp'){ev.preventDefault();posun(-1)}
 else if(ev.key==='Enter'&&akt>=0&&!nav.hidden){ev.preventDefault();location.href=nav.querySelectorAll('a')[akt].href}else if(ev.key==='Escape'&&!nav.hidden){ev.preventDefault();zavri()}});
x.addEventListener('click',()=>{i.value='';x.hidden=true;zavri();i.focus()});
document.addEventListener('click',ev=>{if(!f.contains(ev.target))zavri()});
f.addEventListener('submit',ev=>{if(!i.value.trim())ev.preventDefault()})})();
/* mobilní menu: otevření = záznam v historii, tlačítko Zpět menu zavře (ne stránku) */
window.evMenu=d=>{d.showModal();try{history.pushState(Object.assign({},history.state||{},{menu:1}),'')}catch(x){}
 d.addEventListener('close',()=>{if(history.state&&history.state.menu)history.back()},{once:true})};
addEventListener('popstate',()=>{const d=document.getElementById('mmenu');if(d&&d.open&&!(history.state&&history.state.menu))d.close()});
(function(){var u=navigator.userAgent,h=document.documentElement;if(/iPhone|iPad|iPod/.test(u)||(navigator.platform==='MacIntel'&&navigator.maxTouchPoints>1))h.classList.add('ios');else if(/Android/.test(u))h.classList.add('android')})();document.addEventListener('click',ev=>{document.querySelectorAll('details.kalmenu[open]').forEach(d=>{if(!d.contains(ev.target)||ev.target.closest('.kalpop a'))d.open=false})});
document.addEventListener('toggle',ev=>{const d=ev.target;if(!(d instanceof HTMLDetailsElement)||!d.classList.contains('kalmenu'))return;const p=d.querySelector('.kalpop');if(!p)return;d.classList.remove('nahoru');p.style.left=p.style.right='';if(!d.open)return;const r=p.getBoundingClientRect(),vw=document.documentElement.clientWidth,nav=document.querySelector('.mobnav'),dol=nav&&nav.offsetParent!==null?nav.getBoundingClientRect().top:innerHeight;if(r.bottom>dol-8&&d.getBoundingClientRect().top-r.height-12>0)d.classList.add('nahoru');if(r.left<8){p.style.left='0px';p.style.right='auto';const r2=p.getBoundingClientRect();if(r2.left<8)p.style.left=(8-r2.left)+'px'}else if(r.right>vw-8){p.style.left='auto';p.style.right='0px';const r2=p.getBoundingClientRect();if(r2.right>vw-8)p.style.right=(r2.right-vw+8)+'px'}},true);
document.addEventListener('keydown',ev=>{if(ev.key!=='Escape')return;document.querySelectorAll('details.kalmenu[open]').forEach(d=>{d.open=false;d.querySelector('summary').focus()})});
</script>"""


# Přechod mezi stránkami bez načítání (prohlížeč pak neukazuje svou čáru načítání nahoře): odkaz na stránku ve stejné
# složce se stáhne na pozadí (už při dotyku / najetí myší) a vymění se jen obsah, menu a spodní lišta. Skripty z obsahu
# se spustí znovu (v bloku {}, ať nekolidují const/let), ostatní skripty se obnoví událostí „evido-nova“.
# Cokoli selže (soubor z disku, vypršelé přihlášení, chyba) → obyčejné načtení stránky.
# „Mám hotovo“ u úkolů (Přehled, Plán): web data neměnní – značka se uloží v prohlížeči (localStorage ev_hotovo), úkol přestane
# svítit „po termínu“ a ukáže se výzva říct to Evidu (zapíše do plan.json). Po zápisu úkol z plánovaných zmizí sám.
def uk_akce(nazev, kal=""):
    """Akce u úkolu (Přehled i Plán stejně): tichá tlačítka „Mám hotovo“ a „Přidat do kalendáře“ v jednom řádku;
    aria-label nese název úkolu (čtečka v seznamu jinak slyší pět stejných tlačítek)."""
    return (f'<span class="uk-hw"><span class="uk-akce"><button type="button" class="uk-hot" aria-pressed="false" data-n="{e(nazev)}" '
            f'aria-label="Mám hotovo: {e(nazev)}">Mám hotovo</button>{kal}</span>'
            '<span class="uk-pozn small" hidden>Označeno v tomto prohlížeči. Řekněte Claudovi „hotovo“ – zapíše to do vašich dat.</span></span>')
JS_HOTOVO = r"""<script>(()=>{const K='ev_hotovo';let H={};try{H=JSON.parse(localStorage.getItem(K)||'{}')||{}}catch(x){}
const ukaz=()=>document.querySelectorAll('[data-ukol]').forEach(li=>{const on=!!H[li.dataset.ukol],b=li.querySelector('.uk-hot');li.classList.toggle('uk-ok',on);
 if(b){b.setAttribute('aria-pressed',String(on));b.textContent=on?'Vrátit':'Mám hotovo';if(b.dataset.n)b.setAttribute('aria-label',b.textContent+': '+b.dataset.n)}const p=li.querySelector('.uk-pozn');if(p)p.hidden=!on});
ukaz();if(window.__ukHot)return;window.__ukHot=1;
document.addEventListener('click',ev=>{const b=ev.target.closest('.uk-hot');if(!b)return;const li=b.closest('[data-ukol]');if(!li||!li.dataset.ukol)return;
 try{H=JSON.parse(localStorage.getItem(K)||'{}')||{}}catch(x){H={}}
 if(H[li.dataset.ukol])delete H[li.dataset.ukol];else H[li.dataset.ukol]=new Date().toISOString().slice(0,10);
 try{localStorage.setItem(K,JSON.stringify(H))}catch(x){}ukaz()})})()</script>"""
JS_NAV = r"""<script>
(function(){
if(location.protocol==='file:'||!window.fetch||!history.pushState||!window.DOMParser)return;
var H=document.documentElement,M=document.getElementById('obsah');if(!M)return;
var bezHezkych=/[.]html$/.test(location.pathname);
var dir=function(u){return u.pathname.replace(/[^/]*$/,'')},cur=location.pathname+location.search,cekaji={},cislo=0,nacteno={};
[].forEach.call(document.scripts,function(x){if(x.src)nacteno[x.src]=1});
try{history.scrollRestoration='manual'}catch(x){}
function uloz(){try{var st=history.state||{};st.evn=1;st.y=[M.scrollTop,window.scrollY];history.replaceState(st,'')}catch(x){}}
uloz();var ut;function ulozPozdeji(){clearTimeout(ut);ut=setTimeout(uloz,150)}
M.addEventListener('scroll',ulozPozdeji,{passive:true});addEventListener('scroll',ulozPozdeji,{passive:true});
function vhodny(a,ev){
 if(!a||(a.target&&a.target!=='_self')||a.hasAttribute('download'))return null;
 if(ev&&(ev.defaultPrevented||ev.button>0||ev.metaKey||ev.ctrlKey||ev.shiftKey||ev.altKey))return null;
 var u;try{u=new URL(a.getAttribute('href'),location.href)}catch(x){return null}
 if(u.origin!==location.origin||!/[.]html$/.test(u.pathname)||dir(u)!==dir(location))return null;
 u.puv=u.href;if(bezHezkych)return u.hash&&u.pathname===location.pathname&&u.search===location.search?null:u;   // prostý statický server (python -m http.server) adresy bez .html nezná
 u.pathname=u.pathname.replace(/(^|[/])index[.]html$/,'$1').replace(/[.]html$/,'');
 if(u.hash&&u.pathname===location.pathname.replace(/(^|[/])index[.]html$/,'$1').replace(/[.]html$/,'')&&u.search===location.search)return null;
 return u}
function stahni(h){h=h.split('#')[0];if(!cekaji[h]){cekaji[h]=fetch(h,{credentials:'same-origin'}).then(function(r){
  if(!r.ok||r.redirected||!/text[/]html/.test(r.headers.get('content-type')||''))throw 0;return r.text()}).then(function(t){return window.evSifra?evSifra.otevri(t):t});   // šifrovaná kopie v mobilu (sifra.js)
 cekaji[h].catch(function(){delete cekaji[h]});setTimeout(function(){delete cekaji[h]},20000)}return cekaji[h]}
function skripty(){var ch=Promise.resolve();[].slice.call(M.querySelectorAll('script')).forEach(function(o){
 if(o.type&&!/javascript/.test(o.type))return;
 ch=ch.then(function(){return new Promise(function(hot){var n=document.createElement('script');
  if(o.src){if(nacteno[o.src]&&!o.hasAttribute('data-znovu')){o.remove();return hot()}
   nacteno[o.src]=1;n.src=o.src;n.onload=n.onerror=function(){hot()};o.replaceWith(n)}
  else{n.textContent='{'+o.textContent+'\n}';o.replaceWith(n);hot()}})})});return ch}
function vymen(t,d){
 var nm=d.getElementById('obsah');if(!nm)throw 0;
 document.title=d.title;var j=/EVJ=\{[^}]*u:"([^"]*)"/.exec(t);if(j&&window.EVJ)EVJ.u=j[1];
 ['.side .navlist','.side-foot','.mobnav'].forEach(function(s){var a=document.querySelector(s),b=d.querySelector(s);if(a&&b){var y=a.scrollTop;a.innerHTML=b.innerHTML;a.scrollTop=y}});
 var o=document.getElementById('mmenu'),p=d.getElementById('mmenu');if(o){if(o.open)o.close();o.remove()}if(p)document.querySelector('.mobnav').after(document.adoptNode(p));
 var sd=document.querySelector('.side');if(sd&&sd.classList.contains('hledam')){sd.classList.remove('hledam');sd.style.minHeight=''}
 var hn=document.querySelector('.hl-nav');if(hn)hn.hidden=true;
 if(document.activeElement&&document.activeElement.blur)document.activeElement.blur();
 window.evidoObdobi=null;M.innerHTML=nm.innerHTML;
 M.classList.remove('nav-in');void M.offsetWidth;M.classList.add('nav-in')}
function jdi(h,rezim,y,puv){var n=++cislo;if(rezim!=='pop')uloz();
 var tm=setTimeout(function(){H.classList.add('nacita')},250);
 stahni(h).catch(function(){if(!puv||puv===h)throw 0;bezHezkych=true;h=puv;return stahni(h)}).then(function(t){if(n!==cislo)return;var d=new DOMParser().parseFromString(t,'text/html');
  if(!d.getElementById('obsah'))throw 0;
  var ot=function(x){var m=x.querySelector('meta[name=ev-otisk]');return m?m.content:''};if(ot(d)!==ot(document))throw 0;   // web přestavěný jinými styly → načíst celou stránku
  if(rezim==='push')history.pushState({evn:1},'',h);else if(rezim==='replace')history.replaceState({evn:1},'',h);
  cur=location.pathname+location.search;vymen(t,d);
  return skripty().then(function(){if(n!==cislo)return;
   document.dispatchEvent(new Event('evido-nova'));
   var c=location.hash&&document.getElementById(decodeURIComponent(location.hash.slice(1)));
   if(y){M.scrollTop=y[0];window.scrollTo(0,y[1])}else if(c)c.scrollIntoView();else{M.scrollTop=0;window.scrollTo(0,0)}
   M.focus({preventScroll:true});
   var oz=document.getElementById('nav-ozn');if(!oz){oz=document.createElement('p');oz.id='nav-ozn';oz.className='sr';oz.setAttribute('aria-live','polite');document.body.appendChild(oz)}
   oz.textContent='';setTimeout(function(){oz.textContent=document.title},60)})})
 .catch(function(){if(n!==cislo)return;if(rezim==='push')location.href=h;else location.reload()})
 .then(function(){if(n===cislo){clearTimeout(tm);H.classList.remove('nacita')}})}
function odkaz(ev){return ev.target.closest&&ev.target.closest('a[href]')}
document.addEventListener('pointerdown',function(ev){var u=ev.button===0&&vhodny(odkaz(ev));if(u)stahni(u.href)},{capture:true,passive:true});
var hv;document.addEventListener('mouseover',function(ev){clearTimeout(hv);var u=vhodny(odkaz(ev));if(u)hv=setTimeout(function(){stahni(u.href)},80)});
document.addEventListener('click',function(ev){var u=vhodny(odkaz(ev),ev);if(!u)return;ev.preventDefault();
 jdi(u.href,u.pathname+u.search===location.pathname+location.search||(history.state&&history.state.menu)?'replace':'push',null,u.puv)});
addEventListener('popstate',function(ev){if(location.pathname+location.search===cur)return;jdi(location.href,'pop',ev.state&&ev.state.y)});
})();
</script>"""


# Zámek aplikace otiskem prstu (bezpečný kontext – https nebo 127.0.0.1): WebAuthn s ověřovačem telefonu, klíč se nikam
# neposílá. Je to zámek obrazovky navíc – data chrání hlavně přihlášení Cloudflare Access a zámek telefonu.
# „odemceno“ = poslední chvíle, kdy byla aplikace odemčená a v popředí (obnoví se při načtení, kliknutí, odchodu ze
# stránky); zamkne se tedy až po minutě mimo aplikaci, ne minutu po odemčení.
JS_ZAMEK_HLAVA = r"""(function(){try{if(window.isSecureContext&&!/^[0-9.]+$|:/.test(location.hostname)&&localStorage.getItem("zamek_id")){var o=+sessionStorage.getItem("odemceno")||0;if(Date.now()-o>60000)document.documentElement.classList.add("zamceno")}}catch(x){}})();"""
JS_ZAMEK = r"""(function(){
function b64(u){return btoa(String.fromCharCode.apply(null,new Uint8Array(u))).replace(/\+/g,"-").replace(/\//g,"_").replace(/=+$/,"")}
function z64(s){s=s.replace(/-/g,"+").replace(/_/g,"/");while(s.length%4)s+="=";var r=atob(s),a=new Uint8Array(r.length);for(var i=0;i<r.length;i++)a[i]=r.charCodeAt(i);return a}
function nahodne(n){var a=new Uint8Array(n);crypto.getRandomValues(a);return a}
function ls(k,v){try{if(v===undefined)return localStorage.getItem(k);if(v===null)localStorage.removeItem(k);else localStorage.setItem(k,v)}catch(x){return null}}
function ss(k,v){try{sessionStorage.setItem(k,v)}catch(x){}}
var H=document.documentElement,bezi=false;
function overit(){if(bezi)return Promise.reject("bezi");bezi=true;var id=ls("zamek_id");
 return navigator.credentials.get({publicKey:{challenge:nahodne(32),allowCredentials:[{type:"public-key",id:z64(id)}],userVerification:"required",timeout:60000}})
 .then(function(){bezi=false;ss("odemceno",String(Date.now()))},function(e){bezi=false;throw e})}
function odemknout(auto){var m=document.getElementById("zamek-msg");if(m)m.textContent="";
 overit().then(function(){H.classList.remove("zamceno")},function(e){if(e!=="bezi"&&m&&!auto)m.textContent="Neověřeno. Zkuste to znovu."})}
window.zamekOdemknout=function(){odemknout(false)};
window.zamekZrusit=function(){if(!confirm("Zrušit zámek? Budete se muset znovu přihlásit kódem z e-mailu."))return;ls("zamek_id",null);(window.evSifra?evSifra.zapomen():Promise.resolve()).then(function(){location.href=evOnline()?"/cdn-cgi/access/logout":"index.html"})};
function cerstve(){if(ls("zamek_id")&&!H.classList.contains("zamceno"))ss("odemceno",String(Date.now()))}
cerstve();addEventListener("pagehide",cerstve);document.addEventListener("click",cerstve,true);
document.addEventListener("visibilitychange",function(){if(!ls("zamek_id"))return;
 if(document.hidden){cerstve();ss("pryc",String(Date.now()))}else{var p=+sessionStorage.getItem("pryc")||0;if(p&&Date.now()-p>60000){ss("odemceno","0");H.classList.add("zamceno");odemknout(true)}}});
document.addEventListener("DOMContentLoaded",function(){
 if(H.classList.contains("zamceno"))odemknout(true);nast()});
document.addEventListener("evido-nova",nast);
function nast(){
 var box=document.getElementById("zamek-nast");if(!box)return;
 var lze=window.isSecureContext&&!/^[0-9.]+$|:/.test(location.hostname)&&window.PublicKeyCredential&&PublicKeyCredential.isUserVerifyingPlatformAuthenticatorAvailable;
 var st=document.getElementById("zamek-stav"),bt=document.getElementById("zamek-btn");
 function ukaz(){var on=!!ls("zamek_id");st.textContent=on?"Zapnuto – po otevření a po minutě mimo aplikaci se zeptá na otisk prstu.":"Vypnuto.";bt.textContent=on?"Vypnout zámek":"Zapnout zámek (otisk / Face ID)"}
 if(!lze){st.textContent=/^[0-9.]+$|:/.test(location.hostname)?"Tady (web jen na tomto počítači) zámek nejde zapnout – zapíná se ve verzi otevřené z internetu.":"Tento prohlížeč zámek nepodporuje.";bt.style.display="none";return}
 PublicKeyCredential.isUserVerifyingPlatformAuthenticatorAvailable().then(function(ok){if(!ok){st.textContent="Toto zařízení nemá otisk prstu ani jiný zámek, který by šlo použít.";bt.style.display="none";return}ukaz()});
 bt.addEventListener("click",function(){
  if(ls("zamek_id")){overit().then(function(){ls("zamek_id",null);ukaz()},function(){st.textContent="Neověřeno – zámek zůstává zapnutý."});return}
  navigator.credentials.create({publicKey:{challenge:nahodne(32),rp:{name:"Evido",id:location.hostname},user:{id:nahodne(16),name:"zamek-aplikace",displayName:"Zámek aplikace Evido"},
   pubKeyCredParams:[{type:"public-key",alg:-7},{type:"public-key",alg:-257}],authenticatorSelection:{authenticatorAttachment:"platform",userVerification:"required",residentKey:"discouraged"},timeout:60000,attestation:"none"}})
  .then(function(c){ls("zamek_id",b64(c.rawId));ss("odemceno",String(Date.now()));ukaz()},function(){st.textContent="Nepovedlo se – zkuste to znovu."})});
}})();"""
ZAMEK_HTML = ('<div id="zamek"><div class="zamek-in"><img src="icon-192.png" alt="Evido" width="96" height="96">'
              '<h2>Evido je zamčené</h2><button class="btn" type="button" onclick="zamekOdemknout()">Odemknout (otisk / Face ID)</button>'
              '<p id="zamek-msg" class="small muted"></p><button class="btn ghost sm" type="button" onclick="zamekZrusit()">Nejde to? Zrušit zámek a přihlásit se znovu</button></div></div>')


# Laboratoř → Všechny výsledky podle data: hledání za psaní (jako historie léků). Shoda v hlavičce odběru (datum, co, kdo)
# ukáže celý odběr; shoda v názvu vyšetření nebo skupině ukáže jen ty řádky a odběr rozbalí. Po smazání se vše vrátí.
HL_X = ('<button type="button" class="hl-x" aria-label="Vymazat" hidden><svg viewBox="0 0 24 24" aria-hidden="true">'
        '<path d="M6 6l12 12M18 6L6 18"/></svg></button>')


def pole_hledani(input_html, trida=""):
    """Pole hledání na stránce = stejný Fluent SearchBox jako v menu: lupa vlevo, křížek „Vymazat“ jen s textem (JS_TERM)."""
    return f'<div class="sbox{" " + trida if trida else ""}">{ikona("search")}{input_html}{HL_X}</div>'


LAB_HLEDAT = ('<div class="hist-ovl">' + pole_hledani('<input type="search" id="lq" class="big-search" placeholder="Hledat, např. kreatinin, cukr, ledviny, 2018…" '
              'aria-label="Hledat ve výsledcích" aria-describedby="lq-pocet">') + '<span id="lq-pocet" class="small muted" aria-live="polite"></span></div>')
LAB_HLEDAT_JS = ("<script>" + JS_ZVYRAZNI + "(()=>{" + JS_NORM + "const Q=document.getElementById('lq'),P=document.getElementById('lq-pocet'),D=[...document.querySelectorAll('details.lab-den')];"
              "const puv=D.map(d=>d.open),sl=v=>norm(v).replace(/[^a-z0-9]+/g,' ').trim();"
              # shoda od začátku slova (data-s a data-n začínají mezerou), jednopísmenné slovo jen celé; víc slov = všechna
              "const ma=(n,w)=>(n+' ').includes(' '+w+(w.length>1?'':' '));"
              "Q.addEventListener('input',()=>{const q0=sl(Q.value),t=q0?q0.split(' '):[],T=[];"
              "if(t.length)D.forEach(d=>d.querySelectorAll('tbody tr:not(.lab-sk)').forEach(r=>T.push(d.dataset.s+' '+(r.dataset.n||''))));"
              "const s=t.length?evSlova(T,t,ma):[];let nd=0,nr=0;"
              "D.forEach((d,i)=>{const cely=!s.length||s.every(w=>ma(d.dataset.s,w));let v=0,sk=null,skv=0;"
              "const fin=()=>{if(sk)sk.hidden=!skv};"
              "d.querySelectorAll('tbody tr').forEach(r=>{if(r.classList.contains('lab-sk')){fin();sk=r;skv=0;return}"
              "r.hidden=!cely&&!s.every(w=>ma(d.dataset.s+' '+(r.dataset.n||''),w));if(!r.hidden){v++;skv++}});fin();"
              "d.hidden=!v;if(v){nd++;nr+=v}d.open=s.length?(!cely||d.open):puv[i]});"
              "P.textContent=s.length?(nd?nr+' '+(nr==1?'výsledek':nr<5?'výsledky':'výsledků')+' v '+nd+' '+(nd==1?'odběru':'odběrech'):'Nic nenalezeno.'):'';"
              "zvyrazni(D.filter(d=>!d.hidden),s)})})()</script>")


JS_OBJEVUJTE = r"""(()=>{const box=document.getElementById('ob-karty');if(!box)return;let D;try{D=JSON.parse(document.getElementById('ob-data').textContent)}catch(x){return}
const T=[...document.querySelectorAll('#ob-txt span')].map(s=>s.textContent);
""" + JS_ESC + r"""
const SILA={mec:T[8],kopi:T[9],dyka:T[10]};
let posl=[];try{posl=JSON.parse(sessionStorage.getItem('ob_posl'))||[]}catch(x){}
// náhodný prvek; když to jde, jiný než minule (po obnovení stránky se nemá opakovat totéž)
const nah=(a,kl)=>{if(!a||!a.length)return null;const b=a.filter(x=>!posl.includes(kl+(x.id||x.u)));const z=b.length?b:a;return z[Math.floor(Math.random()*z.length)]};
const odkaz=c=>`<a class="ob-k" href="${esc(c.u)}"><span class="ob-e">${c.i}${esc(c.k)}</span><b class="ob-t">${esc(c.t)}</b><span class="ob-x">${esc(c.x)}</span><span class="ob-a">${esc(c.a)} →</span></a>`;
// „Víte, že…“: pravdivá podoba ověřeného tvrzení ze hry, hned s vysvětlením a zdrojem (bez hádání – to je ve hře)
const fakt=v=>{const zd=v.pmid?`<a href="https://pubmed.ncbi.nlm.nih.gov/${esc(v.pmid)}/" target="_blank" rel="noopener noreferrer">${esc(v.zdroj)}<span class="sr"> ${esc(T[11])}</span></a>`:esc(v.zdroj);
 return `<div class="ob-k ob-f" data-id="${esc(v.id)}"><span class="ob-e">${document.querySelector('#ob-h').dataset.ik||''}${esc(T[0])}</span><b class="ob-t">${esc(v.t)}</b>`
 +`<span class="ob-x">${esc(v.arg)}</span>${v.zdroj?`<span class="ob-zd">${zd}</span>`:''}<a class="ob-a" href="pravda.html">${esc(T[7])}&nbsp;→</a></div>`};
let F={};
// prostřední karta: nejdřív druh podle vah (simulace / jídelníček / výzkum), ne stejný jako minule, když je jiný; pak položka
const VAHY={s:.5,j:.35,n:.15};
function druh(){let pd='';try{pd=sessionStorage.getItem('ob_druh')||''}catch(x){}
 let ks=Object.keys(VAHY).filter(k=>D.p[k]&&D.p[k].length);if(ks.length>1)ks=ks.filter(k=>k!==pd);if(!ks.length)return 's';
 const sum=ks.reduce((a,k)=>a+VAHY[k],0);let r=Math.random()*sum,v=ks[ks.length-1];for(const k of ks){if((r-=VAHY[k])<0){v=k;break}}
 try{sessionStorage.setItem('ob_druh',v)}catch(x){}return v}
function vykresli(){const fm=D.f.filter(v=>v.tm),f=(fm.length&&Math.random()<.7)?nah(fm,'f'):nah(D.f,'f'),p=nah(D.p[druh()],'p'),h=nah(D.h,'h');F={};const k=[];
 if(f){F[f.id]=f;k.push(fakt(f))}if(p)k.push(odkaz(p));if(h)k.push(odkaz(h));
 box.innerHTML=k.join('');posl=[f&&'f'+f.id,p&&'p'+p.u,h&&'h'+h.u].filter(Boolean);try{sessionStorage.setItem('ob_posl',JSON.stringify(posl))}catch(x){}}
// tečky pod kartami (telefon): jedna na kartu, zvýrazněná ta, která je vidět
const TE=document.getElementById('ob-tecky');
function tecky(){if(!TE)return;const n=box.children.length;TE.innerHTML='<i></i>'.repeat(n);tecka()}
function tecka(){if(!TE||!box.children.length)return;const w=box.children[0].getBoundingClientRect().width+12,i=Math.min(box.children.length-1,Math.round(box.scrollLeft/(w||1)));[...TE.children].forEach((t,j)=>t.classList.toggle('on',j===i))}
box.addEventListener('scroll',tecka,{passive:true});
document.getElementById('ob-mix').addEventListener('click',()=>{vykresli();box.scrollLeft=0;tecky()});
vykresli();tecky()})()"""


JS_ZMENY = r"""let ul=null;try{ul=JSON.parse(localStorage.getItem(K))}catch(x){}
""" + JS_ESC + r"""
const cz=d=>{const p=d.split('-');return p.length===3?evDat(p[0],p[1],p[2]):d};
const li=z=>`<li><span class="zt">${esc(z.t)}</span><a href="${esc(z.u)}">${esc(z.x)}</a>${z.n?`<span class="chip ${z.n==='nové'?'accent':'neutral'}">${z.n}</span>`:''}</li>`;
// víc změn stejného druhu (a stejného stavu nové / změněno) = jeden řádek „3 doporučení →“ na stránku druhu
const TV={'Zpráva':['zpráva','zprávy','zpráv'],'Laboratoř':['odběr','odběry','odběrů'],'Skutečná změna':['skutečná změna','skutečné změny','skutečných změn'],
 'Doplněk':['doplněk','doplňky','doplňků'],'Plán':['položka plánu','položky plánu','položek plánu'],'Riziko':['riziko','rizika','rizik'],
 'Diagnóza':['diagnóza','diagnózy','diagnóz'],'Potíž':['potíž','potíže','potíží'],'Novinka':['novinka','novinky','novinek']};
const tvar=(t,n)=>{const f=TV[t];if(!f)return t.toLowerCase();return n===1?f[0]:n<5?f[1]:f[2]};
function seskup(xs){const out=[],g={};for(const z of xs){const k=z.t+'|'+(z.n||'');if(g[k]){g[k].c.push(z);continue}g[k]={c:[z]};out.push(g[k])}
 return out.map(o=>o.c.length<2?o.c[0]:{...o.c[0],x:o.c.length+' '+tvar(o.c[0].t,o.c.length)+'\u00a0→',u:o.c[0].u.split('#')[0]})}
function vykresli(){let xs,pod;
 if(ul&&ul.k){xs=Z.filter(z=>!(z.k in ul.k)||ul.k[z.k]!==z.s).map(z=>({...z,n:(z.k in ul.k)?'změněno':'nové'}));pod='Od vaší poslední návštěvy '+cz(ul.d)+'.'}
 else{const od=new Date(DNES);od.setDate(od.getDate()-30);const ods=od.toISOString().slice(0,10);xs=Z.filter(z=>z.d&&z.d>=ods&&z.d<=DNES);
  pod='Za posledních 30 dní. Klikněte na „Mám přečteno“ a příště uvidíte jen novinky.'}
 const nz=xs.length;xs=seskup(xs);
 document.getElementById('zm-pod').textContent=nz?pod:(ul&&ul.d?'Od vaší návštěvy '+cz(ul.d)+' nic nového.':'Za posledních 30 dní nic nového.');
 document.getElementById('zm-list').innerHTML=xs.slice(0,3).map(li).join('');
 const v=document.getElementById('zm-vic');v.hidden=xs.length<=3;v.querySelector('summary').textContent='Zobrazit další změny ('+(xs.length-3)+')';
 document.getElementById('zm-list2').innerHTML=xs.slice(3).map(li).join('');
 document.getElementById('zm-ok').hidden=!nz}   /* prázdný stav: není co označit */
document.getElementById('zm-ok').addEventListener('click',()=>{ul={d:DNES,k:Object.fromEntries(Z.map(z=>[z.k,z.s]))};try{localStorage.setItem(K,JSON.stringify(ul))}catch(x){}vykresli()});
vykresli()})()</script>"""


def menu_vse(aktivni=""):
    """Celé menu jako na počítači (skupiny, ikony, patička) – pro stránku Menu i vysouvací panel v telefonu."""
    sk = [(g, ps + ([("psychika.html", "Psychická pohoda", "heart")] if PSYCHIKA_WEB and g == NAV_PSYCHIKA else [])) for g, ps in NAV_VSE]
    return ('<nav class="navlist menu-vse" aria-label="Celé menu">' + "".join(
        (f'<div class="navgroup">{e(g)}</div>' if g else "") + "".join(
            f'<a href="{u}"{" class=on aria-current=page" if u == aktivni else ""}>{ikona(i)}<span>{t}</span></a>' for u, t, i in ps)
        for g, ps in sk) + "</nav>")


_OTISK = {}


def otisk_vzhledu():
    """Otisk stylů a skriptů stránky. JS_NAV vyměňuje jen obsah – když se otisk nové stránky liší (web se mezitím
    přestavěl), načte ji celou, jinak by zůstaly staré styly z první otevřené stránky."""
    k = (len(CSS), len(JS_NAV))
    if k not in _OTISK:
        _OTISK.clear()
        _OTISK[k] = hashlib.sha1((CSS + JS_ZAMEK + JS_NAV + JS_TERM + JS_GRAF).encode("utf-8")).hexdigest()[:12]
    return _OTISK[k]


# Content-Security-Policy (bez frame-ancestors – v meta nefunguje; ten je v hlavičkách nasadit.py) a bez Referer:
# stránka smí načíst jen vlastní soubory, 3D model jako blob a obrázky data:; odesílat jen na sebe
# formáty podle jazyka stránky (<html lang>, nastaví ho preklad.py): EVLOC = locale pro Intl, EVD = desetinný
# oddělovač, evDat(r,m,d) = datum (cs „2. 12. 2026“, de „2.12.2026“, en „2 Dec 2026“) – jedno místo místo podmínek ve skriptech
JS_LOKALE = ('var EVLG=document.documentElement.lang||"cs",EVLOC=EVLG==="en"?"en-GB":EVLG==="de"?"de-DE":EVLG==="sk"?"sk-SK":"cs-CZ",EVD=EVLG==="en"?".":",";'
             'function evDat(r,m,d){r=+r;m=+m;d=+d;if(EVLG==="en")return new Date(Date.UTC(r,m-1,d)).toLocaleDateString("en-GB",'
             '{day:"numeric",month:"short",year:"numeric",timeZone:"UTC"});return EVLG==="de"?d+"."+m+"."+r:d+". "+m+". "+r}')

CSP_META = ('<meta http-equiv="Content-Security-Policy" content="default-src \'self\'; script-src \'self\' \'unsafe-inline\'; '
            'style-src \'self\' \'unsafe-inline\'; img-src \'self\' data: blob:; connect-src \'self\'; form-action \'self\'; '
            'base-uri \'none\'"><meta name="referrer" content="no-referrer">')


def stranka(nazev, obsah, aktivni="", podtitul="", pata=True):
    skupiny = [(g, ps + ([("psychika.html", "Psychická pohoda", "heart")] if PSYCHIKA_WEB and g == NAV_PSYCHIKA else [])) for g, ps in NAV_SKUPINY]
    nav = "".join((f'<div class="navgroup">{e(g)}</div>' if g else "") + "".join(
        f'<a href="{u}" class="{"on" if u == aktivni else ""}"{" aria-current=page" if u == aktivni else ""}>{ikona(i)}<span>{t}</span></a>' for u, t, i in ps)
        for g, ps in skupiny)
    pata_ik = "".join(f'<a href="{u}" title="{t}" aria-label="{t}"{" class=on aria-current=page" if u == aktivni else ""}>{ikona(i)}</a>' for u, t, i in NAV_PATA + NAV_IKONY)
    mob_akt = aktivni if aktivni in [u for u, _, _ in NAV_MOBIL] else "vice.html"
    mob = "".join(f'<a href="{u}" class="{"on" if u == mob_akt else ""}"{" aria-current=page" if u == mob_akt else ""}'
                  + (' aria-haspopup="dialog" onclick="var d=document.getElementById(&quot;mmenu&quot;);if(d&amp;&amp;d.showModal&amp;&amp;window.evMenu){event.preventDefault();evMenu(d)}"' if u == "vice.html" else "")
                  + f'>{ikona(i)}<span>{t}</span></a>' for u, t, i in NAV_MOBIL)
    msheet = ('' if aktivni == "vice.html" else
              '<dialog class="dlg msheet" id="mmenu" aria-labelledby="mmenu-h" onclick="if(event.target===this)this.close()"><div class="dlg-in">'
              '<div class="dlg-hl"><h2 id="mmenu-h">Menu</h2><button type="button" class="dlg-x" aria-label="Zavřít" onclick="this.closest(&quot;dialog&quot;).close()">'
              '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button></div>' + menu_vse(aktivni) + '</div></dialog>')
    return (f'<!doctype html><html lang="cs"><head><meta charset="utf-8">{CSP_META}<!--EVJ--><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
            f'<meta name="robots" content="noindex"><title>{e(nazev)} · Evido</title>'
            f'<link rel="icon" type="image/png" href="favicon-32.png">'
            f'<script>{JS_LOKALE}{JS_ZAMEK_HLAVA}</script>'
            f'<meta name="theme-color" content="#ffffff" media="(prefers-color-scheme: light)"><meta name="theme-color" content="#131e1d" media="(prefers-color-scheme: dark)">'
            f'<script>function evTema(t){{document.querySelectorAll("meta[name=theme-color]").forEach(function(m){{if(!m.dataset.m)m.dataset.m=m.media;m.media=t?"all":m.dataset.m;if(t)m.content=t==="dark"?"#131e1d":"#ffffff";else m.content=/dark/.test(m.media)?"#131e1d":"#ffffff"}})}}'
            f'try{{var t=localStorage.getItem("tema");if(t==="light"||t==="dark"){{document.documentElement.dataset.theme=t;evTema(t)}}if(localStorage.getItem("pojmy")==="ne")document.documentElement.classList.add("bez-pojmu")}}catch(x){{}}</script>'
            f'<link rel="manifest" href="manifest.webmanifest" crossorigin="use-credentials">'
            f'<link rel="apple-touch-icon" href="icon-180.png"><meta name="mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-capable" content="yes"><meta name="apple-mobile-web-app-status-bar-style" content="default"><meta name="apple-mobile-web-app-title" content="evido">'
            f'<script>if("serviceWorker"in navigator&&location.protocol==="https:")navigator.serviceWorker.register("sw.js").catch(function(){{}});'
            f'function evOnline(){{return {"true" if ONLINE else "false"}&&!/^(127[.]|localhost$|[[])/.test(location.hostname)}}function evOdhl(){{if(!evOnline())document.querySelectorAll("a[href=\'/cdn-cgi/access/logout\']").forEach(function(a){{a.remove()}})}}document.addEventListener("DOMContentLoaded",evOdhl);document.addEventListener("evido-nova",evOdhl)</script>'
            f'<meta name="ev-otisk" content="{otisk_vzhledu()}"><link rel="stylesheet" href="fonts.css"><style>{CSS}</style><script>{JS_ZAMEK}</script></head><body>{ZAMEK_HTML}<a class="skip" href="#obsah">Přeskočit na obsah</a><div class="app">'
            f'<aside class="side"><div class="brand"><div class="row"><a class="wm" href="index.html"><b>evido</b><small>{e(podtitul_aplikace())}</small></a>'
            f'<button type="button" class="lupa" aria-label="Hledat" onclick="var s=this.closest(&quot;.side&quot;);s.style.minHeight=s.getBoundingClientRect().height+&quot;px&quot;;s.classList.add(&quot;hledam&quot;);s.querySelector(&quot;input&quot;).focus()">'
            f'<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5l5 5"/></svg><span>Hledat</span></button></div>'
            f'<span class="tep" aria-hidden="true"><svg viewBox="2.95 13.66 18.05 5.68"><path vector-effect="non-scaling-stroke" d="M4 16.5H9.5L10.8 14.2L12.6 18.8L13.9 16.5H400"/></svg></span></div>'
            f'<form action="hledat.html" role="search">{ikona("search")}<input type="search" name="q" placeholder="Hledat…" aria-label="Hledat ve vašich datech" enterkeyhint="search" autocomplete="off" role="combobox" aria-autocomplete="list" aria-expanded="false" aria-controls="hl-nav"><button type="button" class="hl-x" aria-label="Vymazat" hidden><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 7l10 10M17 7L7 17"/></svg></button><div class="hl-nav" id="hl-nav" role="listbox" aria-label="Návrhy" hidden></div></form>'
            f'<button type="button" class="zrusit" onclick="var s=this.closest(&quot;.side&quot;);s.classList.remove(&quot;hledam&quot;);s.style.minHeight=&quot;&quot;">Zrušit</button>'
            f'<nav class="navlist">{nav}</nav>'
            f'<div class="side-foot"><div class="pata-radek">'
            f'<span class="pata-ikony">{pata_ik}</span></div></div></aside>'
            f'<main id="obsah" tabindex="-1"><div class="wrap">{obsah}' + (f'<footer class="pata">Není zdravotnický prostředek a nenahrazuje lékaře, lékárníka ani jiné zdravotníky – informace a podklad pro rozhovor s nimi; výstupy AI mohou být chybné. · <a href="zdroje.html">Zdroje</a> · '
            f'<a href="slovnik.html">Slovníček</a>&nbsp;· <a href="jak.html#nahlasit">Nahlásit chybu</a> · aktualizováno {datum(DNES.isoformat())}'
            f'<br>Vytvořeno se skillem <a href="{ZDROJ_URL}" target="_blank" rel="noopener">Evido</a> <span>{VERZE}</span> – otevřený nástroj pro vedení vlastní zdravotní dokumentace.</footer>' if pata else '') + f'</div></main></div>'
            f'<nav class="mobnav" aria-label="Hlavní navigace">{mob}</nav>{msheet}{JS_TERM}{JS_GRAF}{JS_NAV}<script src="chat.js" defer></script></body></html>')


BC_O = '<span class="bc-o" aria-hidden="true"><svg class="ico" viewBox="0 0 24 24"><path d="M9 6l6 6-6 6"/></svg></span>'


def drobky(rodic, url, nazev):
    """Titulek podstránky jako drobečková navigace „Rodič › název“ (Fluent 2 Breadcrumb) – stejně u zpráv, zdrojů, her
    i simulací (tam ho skládá JS_SH): rodič = šedý odkaz zpět, název = poslední položka. Žádný zvláštní odkaz „← Všechny…“."""
    return f'<h1 class="bc"><a class="bc-r" href="{url}">{rodic}</a>{BC_O}<span class="bc-t">{nazev}</span></h1>'


def tisk_tl(popis="Vytisknout / uložit PDF", trida=""):
    """Tlačítko tisku v řádku titulku stránky (jako Simulace): pod 1200 px jen ikona, do 900 px skryté."""
    return (f'<button type="button" class="btn ghost noprint tisk-btn sh-tb{" " + trida if trida else ""}" title="{e(popis)}"'
            + ('' if trida else ' onclick="print()"') + f'>{ikona("doc")}<span>{e(popis)}</span></button>')


def hlava(nadpis, podtitul="", vpravo="", rodic=None):
    h1 = drobky(rodic[0], rodic[1], nadpis) if rodic else f"<h1>{nadpis}</h1>"
    return f'<div class="head"><div>{h1}{f"<p>{podtitul}</p>" if podtitul else ""}</div>{vpravo}</div>'


def aplikace_soubory():
    """Instalace na plochu telefonu (PWA): manifest, ikony, service worker BEZ ukládání dat do telefonu."""
    json.dump({"name": "evido – " + podtitul_aplikace().lower(), "short_name": "evido", "lang": JAZYK, "start_url": "index.html", "scope": "./",
               "display": "standalone", "background_color": "#131e1d", "theme_color": "#131e1d",   # úvodní obrazovka v barvě lišt aplikace (tmavý režim)
               "icons": [{"src": "icon-192.png", "sizes": "192x192", "type": "image/png", "purpose": "any"},
                         {"src": "icon-512.png", "sizes": "512x512", "type": "image/png", "purpose": "any"},
                         {"src": "icon-512-maskable.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}]},
              open(os.path.join(OUT, "manifest.webmanifest"), "w", encoding="utf-8"), ensure_ascii=False)
    # jen síť – nic se necachuje (zdravotní data nezůstávají v telefonu); navigace (i přihlášení Access) jdou mimo SW
    open(os.path.join(OUT, "sw.js"), "w", encoding="utf-8").write(
        "self.addEventListener('install',function(){self.skipWaiting()});\n"
        "self.addEventListener('activate',function(e){e.waitUntil(self.clients.claim())});\n"
        "self.addEventListener('fetch',function(e){if(e.request.mode==='navigate')return;e.respondWith(fetch(e.request))});\n")
    # ikony značky Evido jsou hotové ve web_assets/ikony (generuje tools/ikony.py)
    ik = os.path.join(ASSETS, "ikony")
    if os.path.isdir(ik):
        for n in os.listdir(ik):
            shutil.copy2(os.path.join(ik, n), os.path.join(OUT, n))
    else:
        print("Upozornění: chybí web_assets/ikony – spusťte tools/ikony.py.")


_HREF_RE = re.compile(r'(\s(?:href|src|action|formaction)=")([^"]*)"', re.I)
_SPATNE_SCHEMA = re.compile(r"^(?:javascript|vbscript|data|file):", re.I)


def bezpecna_url(u):
    """Jen http(s), mailto, tel a relativní odkazy. Prohlížeč ze schématu vypouští mezery a řídicí znaky
    („java\tscript:“ by fungovalo), proto je odstraníme i před kontrolou. Nebezpečné → "#"."""
    holy = re.sub(r"[\x00-\x20]", "", html.unescape(u or ""))
    return "#" if _SPATNE_SCHEMA.match(holy) else u


def bezpecne_odkazy(text):
    """Pojistka pro celé HTML: žádný odkaz z dat (zdroje, novinky, lékaři) nesmí spustit skript."""
    return _HREF_RE.sub(lambda m: m.group(1) + bezpecna_url(m.group(2)) + '"', text)


def zapis_soubor(jmeno, text):
    jmeno = adresy.soubor(jmeno)   # v kódu česky (hry.html), na webu anglicky (games.html)
    if jmeno.endswith(".html"):
        evj = ""
        if ALT_JAZYK:   # přepínač jazyka: zapamatovaná volba přesměruje na stejnou stránku v druhém jazyce
            jiny, url = (ALT_JAZYK, f"{ALT_JAZYK}/{jmeno}") if JAZYK == PRIMARNI_JAZYK else (PRIMARNI_JAZYK, f"../{jmeno}")
            evj = (f'<script>window.EVJ={{c:"{JAZYK}",o:"{jiny}",u:"{url}"}};'
                   'try{if(localStorage.getItem("jazyk")===EVJ.o)location.replace(EVJ.u)}catch(x){}</script>')
        text = text.replace("<!--EVJ-->", evj, 1)
        # zdroj, který uživatel v knihovně nemá, nemá v textu nechat prázdnou citaci „( — )“
        text = text.replace(' (<span class="muted">—</span>)', "").replace('(<span class="muted">—</span>)', "")
    if JAZYK != "cs" and (jmeno.endswith(".html") or jmeno == "hledat.js"):
        from preklad import preloz_html
        if jmeno == "hledat.js":   # index hledání = jeden skript (druhy výsledků, popisky, klíčová slova)
            text = preloz_html("<script>" + text + "</script>", JAZYK)[len("<script>"):-len("</script>")]
        else:
            text = preloz_html(text, JAZYK)
    if VYNUCENY_JAZYK and jmeno.endswith(".html"):   # druhý jazyk v dist/<jazyk>/: PDF zpráv jsou sdílené o úroveň výš
        text = text.replace('"soubory/', '"../soubory/')
    if jmeno.endswith(".html"):
        text = bezpecne_odkazy(text)
    if jmeno.endswith(".html") or jmeno == "hledat.js":   # i index hledání (jinak staré české adresy → přesměrování a plné načtení)
        text = adresy.prepis(text)
    with open(os.path.join(OUT, jmeno), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    if PAMET is not None:
        PAMET[os.path.join(OUT, jmeno)] = text


def nazev_odd(z):
    if z.get("typ") == "vypis_pojistovny":
        return "Výpis pojišťovny"
    return ODDELENI_NAZEV.get(z.get("oddeleni"), z.get("oddeleni"))


# ---------- stavba ----------
# ---------- mapa těla (3D, three.js) ----------
# Místa na těle. Strana „p“/„l“ je z pohledu člověka: jeho pravá ruka je na obrazovce vlevo (postava stojí čelem k nám).
MISTA = {"hlava": "Hlava a mozek", "oci": "Oči", "krk": "Krk a štítná žláza", "hrudnik": "Srdce a plíce", "zada": "Záda a páteř",
         "bricho": "Břicho a trávení", "ledviny": "Ledviny", "panev": "Pánev, močové a pohlavní orgány", "ruka_p": "Pravá ruka", "ruka_l": "Levá ruka",
         "ruka": "Ruka (strana neuvedena)", "noha_p": "Pravá noha", "noha_l": "Levá noha", "noha": "Noha (strana neuvedena)", "cele": "Celé tělo"}
# Odhad místa z názvu diagnózy (pořadí je důležité: „krční páteř“ dřív než „páteř“). Přesné místo lze zapsat polem `misto`.
MISTO_SLOVA = [
    (r"\boka\b|\boko\b|oční|očí|zrak|amblyop|sítnic|glaukom|katarakt|šedý zákal|zelený zákal", "oci"),
    (r"mozk|mozek|cerebr|\bhlav(?!n)|migrén|epilep|závrat|otřes", "hlava"),
    (r"štítn|thyre|tyre|krční páteř|\bkrk|hrtan|mandl|\bucho\b|\buši\b|ušní", "krk"),
    (r"\bsrd|koronár|hypertenz|arytm|fibrilac|plic|astma|bronch|pneum|infarkt|krevn\w* tlak|vysok\w* tlak|cholesterol|lipid", "hrudnik"),
    (r"žalud|jater|játr|hepat|střev|slinivk|pankrea|žluč|reflux|pálení žáhy|kolitid|crohn|cukrovk|diabet", "bricho"),
    (r"ledvin|nefr", "ledviny"),
    (r"měchýř|močov|prostat|varl|varik|spermat|zoosperm|anál|fisur|fissur|konečn|hemoroid|děloh|vaječn|pohlavn|tříseln|kýl", "panev"),
    (r"(?<!krční )páteř|bedern|lumbál|\bzad\b|\bzády\b|\bzádech\b|ischias|výhřez|plotén", "zada"),
    (r"zápěst|\bruk|ruční|karpál|loket|lokt|ulnar|radiál|median|ramen|\bprst|dlaň|triquetr|člunkov|horních končetin", "ruka"),
    (r"kotník|kolen|kyčl|\bnoh|chodidl|lýtk|stehn|achill|hlezn|dolních končetin", "noha"),
]
MISTO_OBLAST = {"mocove": "panev", "srdce": "hrudnik", "plice": "hrudnik", "traveni": "bricho", "hormony": "krk", "oci": "oci",
                "usi": "krk", "psychika": "hlava"}   # když název nic neprozradí; jinak „Celé tělo“
# Laboratorní parametr → místo (orgán, ke kterému hodnota patří). Nenajde-li se, je to „Celé tělo“ (krev, záněty, protilátky).
# skupiny vyšetření pro tabulku „Všechny výsledky podle data“: (regex na název parametru, název skupiny) – první shoda platí,
# proto moč a likvor dřív než játra a ledviny (moč chemicky – bilirubin patří k moči); pořadí zobrazení = LAB_SKUP_PORADI
LAB_SKUP = [(r"^moč|^urin", "Moč"), (r"likvor|oligoklon", "Likvor (mozkomíšní mok)"), (r"spermiogram|ejakulát", "Spermiogram"),
            (r"erytrocyt|hemoglobin|hematokrit|\bmcv\b|\bmch\b|\bmchc\b|leukocyt|trombocyt|\brdw|neutrofil|lymfocyt|monocyt|eozinofil|bazofil", "Krevní obraz"),
            (r"cholesterol|triacylglycerol|triglycerid|aterogen|lipoprotein|\bapo", "Tuky v krvi (cholesterol)"),
            (r"glukóz|hba1c|glykovan", "Cukr"), (r"\balt\b|\bast\b|\bggt\b|\balp\b|bilirubin|fib-4|jatern|albumin", "Játra"),
            (r"kreatinin|egfr|močovin|kyselina močová|sodík|draslík|chlorid|vápník|fosfor|hořčík", "Ledviny a minerály"),
            (r"železo|ferritin|feritin|transferin", "Železo"), (r"\btsh\b|ft4|ft3|tyrox", "Štítná žláza"),
            (r"\bcrp\b|sedimentace", "Zánět"), (r"borel|borrelia|covid|aslo|pcr", "Infekce"),
            (r"^anti-|\banf\b|\bana\b|\brf\b|revmatoid|ccp|\bena\b|sklerodermie|myositis", "Autoprotilátky"),
            (r"\bpsa\b|\bafp\b|\bhcg\b|testosteron", "Hormony a nádorové markery"),
            (r"vitamin|25.?\(?oh\)?|\bb12\b|kobalamin|folát|kyselina listová", "Vitaminy"), (r"\binr\b|quick|\baptt\b|d-dimer|fibrinogen", "Srážení krve")]
LAB_SKUP_PORADI = ["Krevní obraz", "Tuky v krvi (cholesterol)", "Cukr", "Játra", "Ledviny a minerály", "Železo", "Štítná žláza", "Zánět",
                   "Vitaminy", "Srážení krve", "Moč", "Infekce", "Autoprotilátky", "Hormony a nádorové markery", "Likvor (mozkomíšní mok)", "Spermiogram", "Ostatní"]


def jednotka_hezky(j):
    """ukat/l → µkat/l, umol/l → µmol/l, 10^12/l → 10¹²/l (v datech jsou jednotky psané ASCII, jak je přepsal člověk)."""
    j = re.sub(r"^u(?=(mol|kat|g|l)\b|mol|kat|g/)", "µ", str(j or ""))
    return re.sub(r"\^(\d+)", lambda m: m.group(1).translate(str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")), j)


def slova_hledani(t):
    """Text pro hledání od začátku slova: bez diakritiky, malá písmena, jen písmena a číslice oddělené mezerou."""
    return re.sub(r"[^a-z0-9]+", " ", bez_diakritiky(str(t or "")).lower()).strip()


def lab_skupina(parametr):
    t = str(parametr or "").lower()
    return next((n for vz, n in LAB_SKUP if re.search(vz, t)), "Ostatní")


LAB_MISTO = [(r"^moč|^urin|močovin|kreatinin|kyselina močová|egfr|sodík|draslík|chlorid", "ledviny"), (r"tsh|ft4|ft3|tyrox|thyre", "krk"),
             (r"\balt\b|\bast\b|ggt|\balp\b|bilirubin|albumin", "bricho"), (r"glukóz|hba1c|glyk", "bricho"),
             (r"cholesterol|\bhdl|\bldl|triacyl|lipid", "hrudnik"), (r"\bpsa\b|spermiogram|ejakulát|\bhcg\b|\bafp\b|testosteron", "panev"),
             (r"likvor", "hlava")]


def dg_nazev(x):
    """Název diagnózy pro laika: pole `laicky` (lidský název bez zkratek), jinak název ze zprávy."""
    return str(x.get("laicky") or x.get("nazev") or "")


def misto_diagnozy(x):
    """Místa na těle pro diagnózu: pole `misto` (text nebo seznam), jinak odhad z názvu, jinak z oblasti."""
    m = x.get("misto")
    if m:
        return [k for k in ([m] if isinstance(m, str) else m) if k in MISTA] or ["cele"]
    # místo z odborného názvu ze zprávy; lidský název (laicky) jen když odborný nic nenajde – jinak by „hlavně pravé“
    # posunulo stranu a „mozkomíšní mok“ přidalo hlavu
    if x.get("laicky") and x.get("nazev") and not any(re.search(vz, str(x["nazev"]).lower()) for vz, _ in MISTO_SLOVA):
        return misto_diagnozy({**x, "nazev": x["laicky"], "laicky": None})
    t = str(x.get("nazev") or x.get("laicky") or "").lower()
    strana = ("p" if re.search(r"vpravo|pravé|pravý|pravá|pravého|\bdx\b|dext|\brechts|\bright\b", t) else "") + ("l" if re.search(r"vlevo|levé|levý|levá|levého|l\. ?sin|sinist|\blinks|\bleft\b", t) else "")
    if re.search(r"oboustrann|\bobou\b|\boba\b", t):
        strana = "pl"
    vysl = []
    for vzor, k in MISTO_SLOVA:
        if re.search(vzor, t):
            # bez strany jedno místo „Ruka (strana neuvedena)“ – dvě značky by vypadaly jako dvě nemoci
            vysl += [f"{k}_{s}" for s in strana] if k in ("ruka", "noha") and strana else [k]
    if not vysl:   # oblast z dat, jinak z kapitoly MKN (I10 → srdce) – stejně jako skupiny na stránce Diagnózy;
        # kapitola „hormony a metabolismus“ (E) je moc široká (obezita, cholesterol) – štítnou žlázu najde už název
        ob = x.get("oblast") or ((mkn_kapitola(x.get("mkn10")) or (None, None))[1])
        vysl = [MISTO_OBLAST.get(ob, "cele") if not (ob == "hormony" and not x.get("oblast")) else "cele"]
    return list(dict.fromkeys(vysl))


# ---------- Mapa těla (3D sklo HuBMAP HRA) – druhé zobrazení stránky Diagnózy ----------
# Přepínač „Tělo | Seznam“ nahoře na Diagnózách (diagnozy.html ↔ mapa.html; menu zvýrazní Diagnózy). Model a plakáty jsou
# ve web_assets/telo: scena.js (společná stavba scény), nahled.py (plakáty telo-*.webp a kotvy-2d.json – spouští se jednou po
# sestavení modelu a po každé změně záběru celého těla – natočení AZ0, FOV, vzdálenost –, jinak plakát a 2D značky
# neodpovídají 3D; ne při buildu). Stránka se vykreslí s plakátem a HTML značkami v % (funguje hned a i bez WebGL), 3D se
# načte líně, až je scéna vidět; kreslí se jen na požádání (let kamery, tažení, změna velikosti), bez autorotace a bez zoomu.
# Barvy značek jen ze stavu diagnózy a výsledků mimo normu – žádné hodnocení rizika.
SUKL_LEK = "https://prehledy.sukl.cz/prehled_leciv.html#/leciva/{}"   # stránka přípravku v databázi SÚKL (tools/sukl.py)
TELO_DIR = os.path.join(ASSETS, "telo")
# místo → (orgány ke zvýraznění, poloměr skvrny na kůži v m (0 = bez skvrny), výška záběru v m, posun středu záběru dolů v m)
MISTA_3D = {"hlava": (["mozek"], 0, .45, .12), "oci": (["oci"], 0, .45, 0), "krk": (["dychaci", "mandle"], .08, .45, 0), "hrudnik": (["srdce", "plice", "prsa"], 0, .7, 0),
            "bricho": (["jatra", "slinivka", "streva", "slezina"], 0, .7, 0), "ledviny": (["ledviny"], 0, .7, 0), "panev": (["mocove", "kosti_panve", "prostata", "rodidla"], .09, .7, 0),
            "zada": (["micha", "plotenky"], .12, .8, 0), "ruka_p": ([], .11, .8, 0), "ruka_l": ([], .11, .8, 0), "noha_p": (["koleno_p"], .14, .8, 0),
            "noha_l": (["koleno_l"], .14, .8, 0),
            "ruka": ([], 0, .8, 0), "noha": (["koleno_p", "koleno_l"], 0, .8, 0),   # strana neuvedena: bez značky a skvrny, záběr celého těla
            "cele": (["tepny", "zily"], 0, 0, 0)}
# stavy diagnóz na jednom místě (mapa, legenda, seznam, karta): stav → (popisek, třída štítku, pořadí);
# „lab“ = místo na mapě jen s výsledkem mimo normu. Barvy: reference/design.md → Jednotná pravidla
# úroveň rizika (rizika.json) → (popisek, třída štítku); červená jen u „zvýšené“
# barvy pásem jako všude jinde (FINDRISC, SCORE2, simulace): mírně zvýšené = mild, zvýšené / střední = warn;
# červená (bad) jen se slovem „vysoké“ (reference/design.md → Barvy štítků)
def uroven_rizika(r, hodnoceni):
    """Štítek úrovně rizika (UROVEN); u cukrovky ho zpřesní poslední skóre FINDRISC (15–20 bodů vysoké, nad 20 velmi
    vysoké), aby karta rizika neříkala „zvýšené“, když dotazník a simulace na téže stránce píšou „vysoké“."""
    u = UROVEN.get(r.get("uroven"), (r.get("uroven"), "neutral"))
    if r.get("uroven") == "zvysene" and re.search(r"cukrov|diabet", f'{r.get("id")} {r.get("oblast")}'.lower()):
        f = next((h for h in sorted(hodnoceni or [], key=lambda h: str(h.get("datum") or ""), reverse=True) if str(h.get("nastroj") or "").startswith("FINDRISC")), None)
        m = re.match(r"\s*(\d+)", str((f or {}).get("vysledek") or ""))
        if m and int(m.group(1)) >= 15:
            u = ("velmi vysoké" if int(m.group(1)) > 20 else "vysoké", "warn")
    return u


UROVEN = {"nizke": ("nízké", "ok"), "bezne": ("běžné", "neutral"), "mirne": ("mírně zvýšené", "mild"), "zvysene": ("zvýšené", "warn"), "neznamo": ("zatím nelze určit", "neutral"), "netyka_se": ("netýká se", "neutral")}
DG_STAV = {"aktivni": ("aktivní", "accent", 0), "podezreni": ("podezření", "susp", 1), "lab": ("mimo normu", "warn", 2),
           "prodelana": ("prodělané", "neutral", 3)}
MAPA_PORADI = {k: v[2] for k, v in DG_STAV.items()}
MAPA_STAV = {k: v[0] for k, v in DG_STAV.items()}


def st_dg(x):
    """Stav diagnózy pro třídu CSS (st-…): jen známé hodnoty, jinak „neutral“ – text z dat nesmí do atributu."""
    st = x.get("stav") if isinstance(x, dict) else x
    return st if st in ("aktivni", "podezreni", "prodelana", "lab") else "neutral"


def kotvy_tela():
    f = os.path.join(TELO_DIR, "kotvy-2d.json")
    if os.path.isfile(f):
        return json.load(open(f, encoding="utf-8"))
    return {"velikost": [280, 500], **{s: {"kotvy": {}, "zepredu": {}, "zezadu": {}} for s in ("muz", "zena")}}


def mapa_modely(P):
    """Modely těla podle profilu (`pohlavi`); bez údaje oba a přepínač Muž | Žena na mapě."""
    s = str((P.get("pohlavi") or {}).get("hodnota") or "")
    return (s, [s]) if s in ("muz", "zena") else ("", ["muz", "zena"])


def organy_mista(k, m):
    """Orgány 3D modelu ke zvýraznění u místa k. Mandle jen při diagnóze na krku (ne kvůli výsledku mimo normu, např. TSH) –
    jinak by v obličeji působily jako dvě nevysvětlené skvrny (rozhodnutí autora 2026-12-27)."""
    return [o for o in MISTA_3D[k][0] if o != "mandle" or m.get("krk", {}).get("dg")]


def mapa_mista(D):
    """Místa na těle se záznamy: (m, mista) – m[místo] = diagnózy, zprávy, poslední výsledky, stav; mista v pořadí
    aktivní → podezření → výsledek mimo normu → prodělané, Celé tělo vždy poslední."""
    zpr_id = {z["id"]: z for z in D["zpravy"]}
    m = {k: {"dg": [], "zpr": {}, "lab": []} for k in MISTA}
    for x in D["diagnozy"]:
        ids = [i for i in dict.fromkeys([x.get("zdroj_id"), *(x.get("zpravy") or [])]) if i in zpr_id]
        for k in misto_diagnozy(x):
            m[k]["dg"].append(x)
            m[k]["zpr"].update({i: zpr_id[i] for i in ids})
    posl = {}
    for r in D["laborator"]:
        kl = lab_klic(r.get("parametr"))   # stejný parametr pod jiným názvem (jiná laboratoř) = jeden výsledek
        if r.get("datum", "") >= posl.get(kl, {}).get("datum", ""):
            posl[kl] = r
    for p, r in posl.items():
        k = next((k for vzor, k in LAB_MISTO if re.search(vzor, f"{p} {r.get('parametr', '')}".lower())), "cele")
        m[k]["lab"].append(r)
    for v in m.values():
        v["dg"].sort(key=lambda x: (MAPA_PORADI.get(x.get("stav"), 4), -int(re.sub(r"\D", "", str(x.get("od") or "0"))[:8] or 0)))
        v["mimo"] = [r for r in v["lab"] if r.get("priznak") in ("H", "L")]
        stavy = {x.get("stav") for x in v["dg"]}
        v["st"] = (next((s for s in ("aktivni", "podezreni") if s in stavy), "") or ("lab" if v["mimo"] else "")
                   or ("prodelana" if v["dg"] else ""))
    mista = [k for k in MISTA if m[k]["st"]]
    mista.sort(key=lambda k: list(MISTA).index(k))   # od hlavy k patě (pořadí MISTA), ruce a nohy jako páry, celé tělo nakonec
    return m, mista


def mapa_kopiruj(modely, s3d):
    """Do dist/telo: plakáty vždy (prázdný stav, dlaždice na Přehledu); model, scéna, licence a three.js jen když je co ukázat."""
    if not os.path.isdir(TELO_DIR):
        return
    os.makedirs(os.path.join(OUT, "telo"), exist_ok=True)
    jm = [f"telo-{s}{z}{t}.webp" for s in modely for z in ("", "-zezadu") for t in ("", "-tmava")]
    if s3d:
        jm += [f"telo-{s}.glb" for s in modely] + ["scena.js", "LICENSE"]
        if os.path.isfile(os.path.join(ASSETS, "three", "three-evido.min.js")):   # three.js (MIT)
            shutil.copy2(os.path.join(ASSETS, "three", "three-evido.min.js"), os.path.join(OUT, "three-evido.min.js"))
            if os.path.isfile(os.path.join(ASSETS, "three", "LICENSE")):   # MIT vyžaduje přiložit licenci ke kopii
                shutil.copy2(os.path.join(ASSETS, "three", "LICENSE"), os.path.join(OUT, "three-LICENSE.txt"))
    for f in jm:
        if os.path.isfile(os.path.join(TELO_DIR, f)):
            shutil.copy2(os.path.join(TELO_DIR, f), os.path.join(OUT, "telo", f))


def mapa_css_plakat(modely):
    """Plakát jako CSS proměnná podle modelu, strany a režimu (světlý/tmavý i ruční přepínač tématu) – žádné obrázky ve style."""
    r = [(f'.mp-fig[data-s="{s}"]' + ('[data-st="zezadu"]' if z else ""), f"telo/telo-{s}{z}") for s in modely for z in ("", "-zezadu")]
    svetla = "".join(f"{sel}{{--mp-img:url({u}.webp)}}" for sel, u in r)
    tmava = lambda pred: "".join(f"{pred} {sel}{{--mp-img:url({u}-tmava.webp)}}" for sel, u in r)
    return svetla + "@media screen and (prefers-color-scheme:dark){" + tmava(':root:not([data-theme="light"])') + "}@media screen{" + tmava(':root[data-theme="dark"]') + "}"


def mapa_prepinac(aktivni):
    """Přepínač zobrazení Diagnóz (Fluent segment): Tělo = mapa.html, Seznam = diagnozy.html."""
    return ('<nav class="dg-prep" aria-label="Zobrazení diagnóz">' + "".join(
        f'<a href="{u}"' + (' aria-current="page"' if u == aktivni else "") + f'>{ikona(i)}<span>{t}</span></a>'
        for u, t, i in (("mapa.html", "Tělo", "body"), ("diagnozy.html", "Seznam", "steth"))) + "</nav>")


def mapa_pin(k, st, poz, tag="button"):
    x, y = poz if poz else (0, 0)
    a = (' type="button" tabindex="-1"' if tag == "button" else "")
    return (f'<{tag} class="mp-z st-{st_dg(st)}{" vlevo" if x > 60 else ""}" data-m="{k}"{a}'
            + (f' style="left:{x}%;top:{y}%"' if poz else " hidden") + f'><span class="mp-zl">{e(MISTA[k])}</span></{tag}>')


def mapa_dlazdice(D, P):
    """Karta na Přehledu: seznam nejvýš 4 míst s odkazem rovnou na místo (mapa.html#m=<místo>) a stavem, malá postava
    v rohu jako upoutávka, v hlavičce odkaz Celá mapa →. Bez počtů diagnóz (jedna diagnóza bývá na víc místech – součty
    by nesouhlasily) a bez plného tlačítka (hlavní práce Přehledu jsou úkoly). Bez míst se nezobrazí."""
    m, mista = mapa_mista(D)
    if not mista:
        return ""
    sex, modely = mapa_modely(P)
    s0 = modely[0]
    K = kotvy_tela()[s0]
    telo = [k for k in mista if k != "cele"]
    # bez značek na postavě – místa i stav jsou v seznamu vedle (rozhodnutí autora 2026-12-25)
    je3d = os.path.isfile(os.path.join(TELO_DIR, f"telo-{s0}.glb"))
    # vybrat nejdůležitější (i Celé tělo – krev, cévy), ukázat ve stejném pořadí jako mapa a Diagnózy (od hlavy k patě)
    vyber = sorted(mista, key=lambda k: (MAPA_PORADI.get(m[k]["st"], 4), -len(m[k]["dg"])))[:4]
    vyber.sort(key=mista.index)
    zbyva = len(mista) - len(vyber)
    ST_T = {**MAPA_STAV, "lab": "výsledek mimo normu"}
    def popis(k):
        return ST_T.get(m[k]["st"], "")
    radky = "".join(f'<li><a href="mapa.html#m={k}"><i class="mp-dot st-{st_dg(m[k]["st"])}" aria-hidden="true"></i><b>{e(MISTA[k])}</b>'
                    f'<span>{e(popis(k))}</span>{SIPKA_SVG}</a></li>' for k in vyber)
    # 3D jako na mapě (jen orgány míst se záznamem, natočení 20°), vykreslené jednou; bez WebGL / při šetření daty plakát
    d3 = {"glb": f"telo/telo-{s0}.glb", "k3": {k: K["kotvy"][k] for k in telo if k in K.get("kotvy", {})},
          "sit": sorted({o for k in mista for o in organy_mista(k, m)})} if je3d else None
    return (f'<style>{CSS_MAPA_ZAKLAD}{mapa_css_plakat(modely)}{CSS_HERO_3D if d3 else ""}</style>'
            # s 3D místo plakátu (všechny orgány → bliknutí, než 3D ukáže jen místa se záznamem) tep; bez JS plakát
            f'<div class="panel mp-hero{" mp-lin mp-ceka" if d3 else ""}"><a class="mp-hero-fig" href="mapa.html" tabindex="-1" aria-hidden="true">'
            + ('<noscript><style>.mp-ceka .mp-fig::before{opacity:1}.mp-ceka .mp-fig>*{visibility:visible}.mp-ceka .mp-nac{display:none}</style></noscript>'
               '<canvas class="mp-hcv"></canvas>' + MP_NAC if d3 else "")
            + f'<span class="mp-fig" data-s="{s0}" data-st="zepredu"></span></a>'
            f'<div class="mp-hero-t"><div class="ph"><h2>Mapa vašeho těla</h2><a class="small" href="mapa.html"><span class="mp-2dt">Celá mapa →</span><span class="mp-3dt" hidden>Celá mapa ve 3D →</span></a></div>'
            + f'<ul class="mp-hero-l">{radky}</ul>'
            + (f'<p class="small muted mp-hero-dal"><a href="mapa.html">+{zbyva} {tvar(zbyva, "další místo", "další místa", "dalších míst")}</a></p>'
               if zbyva else '') + '</div></div>'
            + (f'<script>window.evHero3d={json.dumps(d3, ensure_ascii=False)};{JS_HERO_3D}</script>' if d3 else ""))


_TEP_SVG = '<svg viewBox="2.95 13.66 18.05 5.68" aria-hidden="true"><path vector-effect="non-scaling-stroke" d="M4 16.5H9.5L10.8 14.2L12.6 18.8L13.9 16.5H20"/></svg>'
MP_NAC = f'<span class="mp-nac" role="status">{_TEP_SVG}{_TEP_SVG}<span class="sr">Načítám 3D model</span></span>'
CSS_MP_NAC = (
    # načítání 3D: místo plakátu (všechny orgány zepředu → bliknutí) tep jako v logu
    ".mp-nac{display:none;position:absolute;inset:0;margin:auto;width:112px;height:36px}.mp-ceka .mp-nac{display:block}.mp-ceka .mp-fig::before{opacity:0}.mp-ceka .mp-fig>*{visibility:hidden}"
    ".mp-nac svg{display:block;width:100%;height:100%;overflow:visible;fill:none;stroke:var(--tep,var(--accent));stroke-width:3px;stroke-linecap:round;stroke-linejoin:round}"
    ".mp-nac svg{position:absolute;inset:0}.mp-nac svg:first-of-type{opacity:.22}.mp-nac svg+svg{-webkit-mask:linear-gradient(90deg,#0000 0 20%,#000 38% 62%,#0000 80% 100%) 0 0/250% 100%;mask:linear-gradient(90deg,#0000 0 20%,#000 38% 62%,#0000 80% 100%) 0 0/250% 100%;animation:mp-tep 1.2s linear infinite}"
    "@keyframes mp-tep{from{-webkit-mask-position:100% 0;mask-position:100% 0}to{-webkit-mask-position:0 0;mask-position:0 0}}"
    "@media (prefers-reduced-motion:reduce){.mp-nac svg+svg{-webkit-mask:none;mask:none;animation:mp-pul 1.6s ease-in-out infinite alternate}@keyframes mp-pul{from{opacity:.35}to{opacity:1}}}")
CSS_HERO_3D = (CSS_MP_NAC + ".mp-hcv{position:absolute;inset:0;width:100%;height:100%;display:block;opacity:0}.mp-hero.mp-3d .mp-hcv{opacity:1}"
               ".mp-hero.mp-3d .mp-fig::before{opacity:0}.mp-hero .mp-nac{width:72px;height:24px}")
# Přehled: jeden snímek 3D těla (stejná scéna jako mapa) a značky promítnuté z kotev; překreslí se při změně velikosti a motivu
JS_HERO_3D = r"""(function(){var H=document.querySelector('.mp-hero.mp-lin'),D=window.evHero3d;if(!H||!D)return;
var CV=H.querySelector('.mp-hcv'),FIG=H.querySelector('.mp-fig');
var ok=(function(){try{var c=document.createElement('canvas');return!!(window.WebGLRenderingContext&&(c.getContext('webgl2')||c.getContext('webgl')))}catch(x){return false}})();
if(!ok||(navigator.connection&&navigator.connection.saveData)){H.classList.remove('mp-lin','mp-ceka');return}
var T3=H.querySelector('.mp-3dt'),T2=H.querySelector('.mp-2dt');if(T3&&T2){T3.hidden=false;T2.hidden=true}   /* „ve 3D“ jen s WebGL */
/* plakát hned; three.js a model (~1 MB) až když je karta vidět a prohlížeč nemá co dělat (jako na Mapě těla) */
var io=new IntersectionObserver(function(z){if(!z.some(function(x){return x.isIntersecting}))return;io.disconnect();
 (window.requestIdleCallback||function(f){setTimeout(f,50)})(function(){if(document.contains(H))start()})});io.observe(H);
function start(){
function skript(src,glob){return window[glob]?Promise.resolve():new Promise(function(a,b){var s=document.querySelector('script[data-mp="'+glob+'"]');
 if(!s){s=document.createElement('script');s.src=src;s.dataset.mp=glob;document.head.appendChild(s)}s.addEventListener('load',a);s.addEventListener('error',b)})}
var G=window.evTeloGlb=window.evTeloGlb||{},g=G[D.glb]||(G[D.glb]=fetch(D.glb).then(function(r){if(!r.ok)throw new Error('glb');return r.arrayBuffer()}));
g.catch(function(){delete G[D.glb]});
Promise.all([skript('three-evido.min.js','THREE').then(function(){return skript('telo/scena.js','EvTelo')}),g]).then(function(v){
 if(!document.contains(H))return;var T=THREE,E=EvTelo,geo=E.geometrie(T,v[1]).geo,S=E.scena(T,geo),F=E.cele(geo),vid={};
 D.sit.forEach(function(i){vid[i]=1});for(var id in S.ORG)S.ORG[id].visible=!!vid[id];
 var ren=new T.WebGLRenderer({canvas:CV,antialias:true,alpha:true,powerPreference:'low-power'});ren.setPixelRatio(Math.min(devicePixelRatio||1,2));
 var cam=new T.PerspectiveCamera(E.FOV,1,.05,60),c=new T.Vector3(F.c[0],F.c[1],F.c[2]),p=new T.Vector3(),sm=new T.Vector3(),nn=new T.Vector3();
 var PIN={};[].forEach.call(FIG.querySelectorAll('.mp-z'),function(z){PIN[z.dataset.m]=z});
 var tm=function(){var x=getComputedStyle(document.documentElement).getPropertyValue('--surface').trim(),k=new T.Color(x||'#fff');return k.r+k.g+k.b<1.2};
 var A=H.querySelector('.mp-hero-fig');
 /* plocha pro tělo: od šipek seznamu po pravý okraj karty – tělo na jejím středu */
 function plocha(){var rh=H.getBoundingClientRect(),L=0;[].forEach.call(H.querySelectorAll('.mp-hero-l .mp-sip'),function(x){L=Math.max(L,x.getBoundingClientRect().right-rh.left)});
  if(L&&L<rh.width-80){A.style.left=L+'px';A.style.right='0';A.style.width='auto'}}
 function kresli(){plocha();var w=CV.clientWidth,h=CV.clientHeight;if(!w||!h)return;ren.setSize(w,h,false);cam.aspect=w/h;
  cam.position.copy(c).add(new T.Vector3().setFromSpherical(new T.Spherical(E.vzdal(F.h,F.w,w/h)*1.04,E.POL,-Math.PI/9)));cam.lookAt(c);cam.updateProjectionMatrix();
  S.nastav({dk:tm()});ren.render(S.sc,cam);
  var rc=CV.getBoundingClientRect(),rf=FIG.getBoundingClientRect();
  for(var k in PIN){var a=D.k3[k],z=PIN[k];if(!a){z.hidden=true;continue}p.set(a.p[0],a.p[1],a.p[2]);
   sm.copy(cam.position).sub(p).normalize();var vis=sm.dot(nn.set(a.n[0],a.n[1],a.n[2]))>=-.3;p.project(cam);
   var x=(p.x+1)/2*w+rc.left-rf.left,y=(1-p.y)/2*h+rc.top-rf.top;z.hidden=!vis;z.style.left=(x/rf.width*100)+'%';z.style.top=(y/rf.height*100)+'%'}
  H.classList.add('mp-3d');H.classList.remove('mp-ceka')}
 kresli();var ro=new ResizeObserver(function(){if(document.contains(H))kresli();else ro.disconnect()});ro.observe(CV);
 matchMedia('(prefers-color-scheme:dark)').addEventListener('change',kresli);
 new MutationObserver(kresli).observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']});
 /* po posunu a otočení telefonu překreslit celé plátno */
 var io2=new IntersectionObserver(function(z){if(!document.contains(H)){io2.disconnect();return}if(z.some(function(x){return x.isIntersecting}))kresli()},{threshold:[0,.25,.5,.75,1]});io2.observe(CV);
 addEventListener('orientationchange',function(){if(document.contains(H))setTimeout(kresli,150)});
}).catch(function(){H.classList.remove('mp-ceka')})}})();"""


SIPKA_SVG = '<svg class="mp-sip" viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg>'


# Společná hlavička obou zobrazení Diagnóz (Tělo i Seznam): legenda stavů s počty diagnóz místo podtitulu;
# poznámka o původu diagnóz je malým písmem dole na obou stránkách
def mapa_legenda(D, s_lab=False):
    """Jen stavy, které v datech jsou, všechny s počtem (diagnózy; u „mimo normu“ výsledky – jen na mapě); nic = bez legendy."""
    n = {s: sum(1 for x in D["diagnozy"] if x.get("stav") == s) for s in DG_STAV}
    if s_lab:
        m, mista = mapa_mista(D)
        n["lab"] = sum(len(m[k]["mimo"]) for k in mista) if mista else 0
    else:
        n["lab"] = 0
    pol = [(s, t, n[s]) for s, (t, _, _) in DG_STAV.items() if n[s]]
    return ('<span class="mp-leg">' + "".join(f'<span><i class="mp-dot st-{s}" aria-hidden="true"></i>{t} {c}</span>' for s, t, c in pol)
            + "</span>") if pol else ""


# aktivní diagnóza barvou značky (je vaše, ne poplach); oranžová jen pro výsledek mimo normu, fialová podezření, šedá prodělané
CSS_MP_DOT = (".mp-dot{display:inline-block;flex:none;width:10px;height:10px;border-radius:50%;background:var(--accent)}.mp-dot.st-podezreni{background:var(--susp,var(--mild))}"
              ".mp-dot.st-lab{background:none;box-shadow:inset 0 0 0 2.5px var(--warn)}.mp-dot.st-prodelana{width:8px;height:8px;margin:1px;background:none;box-shadow:inset 0 0 0 1.5px var(--ink-2)}")   # tečky legendy i na Seznamu


DG_POZNAMKA = ('<p class="small muted" style="margin-top:16px">Diagnózy jsou převzaté ze zpráv lékařů – Evido žádné nestanovuje. '
               'Nemoci v rodině jsou ve <a href="rizika.html">Zdravotních rizicích</a>.</p>')


def mapa_tela_html(D, P):
    m, mista = mapa_mista(D)
    sex, modely = mapa_modely(P)
    s0 = sex or modely[0]
    mapa_kopiruj(modely, bool(mista))
    K = kotvy_tela()
    styl = f"<style>{CSS_MAPA_PREP}{CSS_MAPA_ZAKLAD}{CSS_MAPA}{mapa_css_plakat(modely)}</style>"
    if not mista:
        return (styl + f'<div class="panel mp-prazdno"><span class="mp-fig" data-s="{s0}" data-st="zepredu" aria-hidden="true"></span>'
                '<div><p>Zatím tu nic není. Mapa se naplní, až budou v datech diagnózy nebo výsledky.</p>'
                f'<p class="small"><a class="mp-odk" href="jak.html">Jak poslat zprávu {SIPKA_SVG}</a></p></div></div>')

    def zadni(k, s=s0):
        a = K[s]["kotvy"].get(k)
        return bool(a) and a["n"][2] < 0

    def popis(k):
        v, c = m[k], []
        if v["st"] in ("aktivni", "podezreni", "prodelana"):
            c.append(MAPA_STAV[v["st"]])
        if v["dg"]:
            c.append(f'{len(v["dg"])} {tvar(len(v["dg"]), "diagnóza", "diagnózy", "diagnóz")}')
        if v["zpr"]:
            c.append(f'{len(v["zpr"])} {tvar(len(v["zpr"]), "zpráva", "zprávy", "zpráv")}')
        if v["mimo"]:
            c.append(f'{len(v["mimo"])} {tvar(len(v["mimo"]), "výsledek", "výsledky", "výsledků")} mimo normu')
        if k == "cele":
            c.append("krev a celkové")
        elif zadni(k):
            c.append("zezadu")
        return " · ".join(c)

    def detail(k):
        v = m[k]
        dg = "".join(f'<li><i class="mp-dot st-{st_dg(x)}" aria-hidden="true"></i><span><b>{ev(dg_nazev(x))}</b>'
                     f'<span class="small muted">{e(MAPA_STAV.get(x.get("stav"), x.get("stav") or ""))}{" · od " + datum(x.get("od")) if x.get("od") else ""}</span></span></li>'
                     for x in v["dg"])
        zpr = sorted(v["zpr"].items(), key=lambda t: t[1].get("datum", ""), reverse=True)
        def zp_li(cast):
            return "".join(f'<li><a href="zprava-{e(i)}.html"><span class="num">{datum(z.get("datum"))}</span><span class="mp-zt"><b>{e(nazev_odd(z))}</b>'
                           f'<span class="small muted">{e(z.get("shrnuti") or "")}</span></span>{SIPKA_SVG}</a></li>' for i, z in cast)
        zp = zp_li(zpr[:3])
        # další zprávy toho místa se rozbalí na místě (stránka Zprávy by ukázala všechny, ne jen tohoto místa)
        zp_dalsi = (f'<details class="mp-vic"><summary class="mp-odk">Další zprávy ({len(zpr) - 3}) {SIPKA_SVG}</summary>'
                    f'<ul class="mp-zp">{zp_li(zpr[3:])}</ul></details>' if len(zpr) > 3 else "")
        lab = "".join(f'<li><b>{e(r.get("parametr"))}</b> <span class="num">{cislo(r.get("hodnota"))} {e(r.get("jednotka") or "")}</span> '
                      f'{chip("pod normou" if r.get("priznak") == "L" else "nad normou" if r.get("priznak") == "H" else "mimo normu", "warn")}'
                      f'<span class="small muted"> · {datum(r.get("datum"))}</span></li>' for r in v["mimo"])
        v_norme = len(v["lab"]) - len(v["mimo"])
        dgid = lambda x: "dg-" + re.sub(r"[^a-zA-Z0-9_-]", "", str(x.get("id") or ""))
        odkaz = ""
        if len(v["dg"]) == 1:
            odkaz = f'<a class="mp-odk" href="diagnozy.html#{dgid(v["dg"][0])}">Diagnóza {e(dg_nazev(v["dg"][0]))} {SIPKA_SVG}</a>'
        elif v["dg"]:
            odkaz = f'<a class="mp-odk" href="diagnozy.html#{dgid(v["dg"][0])}">Diagnózy v seznamu {SIPKA_SVG}</a>'
        return (f'<div class="mp-d" id="mp-d-{k}" data-m="{k}" hidden>'
                + (f'<h3>Diagnózy</h3><ul class="mp-dg">{dg}</ul>' if dg else "")
                + (f'<h3>Zprávy</h3><ul class="mp-zp">{zp}</ul>' + zp_dalsi if zp else "")
                + ((f'<h3>Výsledky</h3>' + (f'<ul class="mp-lab">{lab}</ul>' if lab else "")
                    + (f'<p class="small muted">{"Další poslední" if lab else "Poslední"} hodnoty ({v_norme}) jsou v normě. <a href="laborator.html">Laboratoř&nbsp;→</a></p>' if v_norme else ""))
                   if v["lab"] else "")
                + (f'<p>{odkaz}</p>' if odkaz else "") + "</div>")

    radky = "".join(f'<li><button type="button" class="mp-b" data-m="{k}" aria-expanded="false" aria-controls="mp-d-{k}">'
                    f'<i class="mp-dot st-{st_dg(m[k]["st"])}" aria-hidden="true"></i><span class="mp-bt"><b>{e(MISTA[k])}</b>'
                    f'<span class="small muted">{popis(k)}</span></span>{SIPKA_SVG}</button>{detail(k)}</li>' for k in mista)
    telo = [k for k in mista if k != "cele"]
    piny = "".join(mapa_pin(k, m[k]["st"], K[s0]["zepredu"].get(k)) for k in telo)
    n_zad = sum(1 for k in telo if zadni(k))
    cele = m.get("cele") if "cele" in mista else None
    cip = ""   # čip „Celé tělo“ ve scéně odebrán (autor: zbytečný) – celé tělo je řádek v seznamu
    seg = lambda cls, lab, pol: (f'<div class="mp-seg {cls}" role="group" aria-label="{lab}">' + "".join(
        f'<button type="button" {a}="{h}" aria-pressed="{"true" if i == 0 else "false"}">{t}' + ('<span class="mp-n" hidden></span>' if a == "data-st" else "") + "</button>"
        for i, (a, h, t) in enumerate(pol)) + "</div>")
    lista = (f'<div class="mp-lista">{cip}<button type="button" class="mp-btn mp-odd" hidden><svg viewBox="0 0 24 24" aria-hidden="true">'
             '<circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5l5 5M7.5 10.5h6"/></svg><span>Oddálit</span></button><span class="mp-sp"></span><span class="mp-tah" aria-hidden="true">Tažením tělo otočíte</span>'
             + ("" if sex else seg("mp-model", "Model těla", [("data-s", "muz", "Muž"), ("data-s", "zena", "Žena")]))
             + "</div>")   # přepínač Zepředu / Zezadu odebrán (autor 2026-12-23): strana se přepne sama podle vybraného místa, ve 3D tažením
    data = {"glb": {s: f"telo/telo-{s}.glb" for s in modely}, "sex": sex or None, "sexy": modely,
            "k3": {s: {k: K[s]["kotvy"][k] for k in telo if k in K[s]["kotvy"]} for s in modely},
            "p2": {s: {st: {k: K[s][st][k] for k in telo if k in K[s][st]} for st in ("zepredu", "zezadu")} for s in modely},
            "mista": {k: {"st": m[k]["st"], "sit": organy_mista(k, m), "r": MISTA_3D[k][1], "h": MISTA_3D[k][2], "dy": MISTA_3D[k][3]} for k in mista},
            "poradi": mista}
    ik = lambda d: f'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="{d}"/></svg>'
    return (styl + f'<div id="mapa" class="mp"><div class="mp-lev"><div class="panel mp-scena mp-ceka"><noscript><style>.mp-ceka .mp-fig::before{{opacity:1}}.mp-ceka .mp-fig>*{{visibility:visible}}.mp-nac{{display:none!important}}</style></noscript><p class="sr mp-live" aria-live="polite"></p>'
            f'<div class="mp-plocha"><canvas class="mp-cv" aria-hidden="true"></canvas>'
            + MP_NAC +
            f'<div class="mp-fig" data-s="{s0}" data-st="zepredu" aria-hidden="true">{piny}</div>'
            f'<span class="mp-tip" hidden></span></div>{lista}</div></div>'
            f'<div class="mp-bok"><div class="panel mp-seznam"><h2 class="sr">Místa</h2><ul class="mp-list">{radky}</ul>'
            '<p class="small muted mp-pozn">Místo je odvozené z názvu diagnózy nebo výsledku a může být nepřesné.</p></div></div>'
            '<div class="mp-sheet" role="dialog" aria-modal="false" aria-labelledby="mp-sh-h" hidden>'
            '<button type="button" class="mp-uch" aria-label="Zvětšit nebo zmenšit panel"></button>'
            '<div class="mp-sh-hl"><div><h2 id="mp-sh-h" tabindex="-1"></h2><p class="small muted mp-sh-s"></p></div>'
            f'<button type="button" class="mp-ik" data-k="-1" aria-label="Předchozí místo">{ik("M6 15l6-6 6 6")}</button>'
            f'<button type="button" class="mp-ik" data-k="1" aria-label="Další místo">{ik("M6 9l6 6 6-6")}</button>'
            f'<button type="button" class="mp-ik mp-x" aria-label="Zavřít">{ik("M6 6l12 12M18 6L6 18")}</button></div><div class="mp-sh-obs"></div></div></div>'
            '<noscript><style>.mp-d{display:block!important}</style></noscript>'
            f'<script type="application/json" id="mapa-data">{json.dumps(data, ensure_ascii=False, separators=(",", ":"))}</script>{JS_MAPA}')


# základ sdílený s dlaždicí na Přehledu: plakát a značky
CSS_MAPA_ZAKLAD = (
    ".mp-fig{position:relative;display:block;aspect-ratio:280/500}"
    ".mp-fig::before{content:'';position:absolute;inset:0;background:var(--mp-img) center/100% 100% no-repeat;transition:opacity .15s}"
    ".mp-z{position:absolute;z-index:2;display:block;box-sizing:border-box;width:16px;height:16px;margin:-8px 0 0 -8px;padding:0;border-radius:50%;"
    "border:2px solid var(--surface);background:var(--accent);box-shadow:var(--shadow8);color:var(--ink);font:inherit}"
    ".mp-z.st-podezreni{background:var(--susp,var(--mild))}.mp-z.st-lab{background:var(--surface);box-shadow:inset 0 0 0 3px var(--warn),var(--shadow8)}"
    ".mp-z.st-prodelana{width:12px;height:12px;margin:-6px 0 0 -6px;background:var(--surface);box-shadow:inset 0 0 0 2px var(--ink-2),var(--shadow8)}"
    ".mp-zl{display:none}"
    + CSS_MP_DOT +
    # dlaždice na Přehledu
    ".mp-tile{display:grid;grid-template-columns:88px minmax(0,1fr);gap:16px;align-items:center;color:inherit;text-decoration:none;transition:box-shadow .2s}"
    ".mp-tile:hover{box-shadow:var(--shadow8)}.mp-tile:focus-visible{outline:2px solid var(--ink);outline-offset:2px}"
    ".mp-tile .mp-z{width:8px;height:8px;margin:-4px 0 0 -4px;border-width:1px;box-shadow:none}.mp-tile .mp-z.st-prodelana{width:7px;height:7px;margin:-3.5px 0 0 -3.5px}"
    ".mp-tile-t{display:flex;flex-direction:column;gap:4px;min-width:0}.mp-tile-t b{font-size:1rem}.mp-tile-t>span:not(.mp-tile-l){font-size:.875rem;color:var(--ink-2)}"
    ".mp-tile-l{display:inline-flex;align-items:center;gap:2px;font-weight:600;color:var(--accent)}"
    ".mp-sip{flex:none;width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}"
)

CSS_MAPA_PREP = (
    # přepínač Tělo | Seznam (Fluent segment, odkazy)
    ".dg-prep{display:inline-flex;gap:2px;padding:2px;border:1px solid var(--line);border-radius:8px;background:var(--surface)}"
    ".dg-prep a{display:inline-flex;align-items:center;gap:6px;min-height:36px;padding:4px 14px;border-radius:4px;color:var(--ink-2);font-weight:500;text-decoration:none}"
    ".dg-prep a .ico{width:18px;height:18px}.dg-prep a:hover{background:var(--surface-2);color:var(--ink)}"
    ".dg-prep a[aria-current]{background:var(--accent-soft);color:var(--ink);font-weight:600;box-shadow:inset 0 0 0 2px var(--accent)}"
    ".dg-prep a:focus-visible{outline:2px solid var(--ink);outline-offset:1px}@media (pointer:coarse){.dg-prep a{min-height:44px}}"
    ".dg-mapa{display:inline-flex;align-items:center;min-height:32px;margin-top:4px;font-size:.875rem;color:var(--accent);text-decoration:none}.dg-mapa:hover{text-decoration:underline}"
    "@media (pointer:coarse){.dg-mapa{min-height:44px}}"
)

CSS_MAPA = (
    # rozvržení: počítač dva sloupce (scéna sticky), telefon jeden sloupec a spodní panel
    ".mp{--mp-h:clamp(440px,calc(100dvh - 176px),760px);display:grid;grid-template-columns:clamp(360px,36%,480px) minmax(0,1fr);gap:24px;align-items:start}"
    ".mp-lev{position:sticky;top:16px;display:flex;flex-direction:column;gap:8px;min-width:0}"
    ".mp-scena{position:relative;display:flex;flex-direction:column;height:var(--mp-h);padding:8px;overflow:hidden;"
    "background:radial-gradient(ellipse 60% 55% at 50% 42%,var(--surface) 0%,var(--surface-2) 100%)}"
    ".mp-plocha{position:relative;flex:1;min-height:0}"
    ".mp-cv{position:absolute;inset:0;display:block;width:100%;height:100%;opacity:0;transition:opacity .15s;touch-action:pan-y;cursor:grab;outline:0}"
    + CSS_MP_NAC +
    ".mp-cv:active{cursor:grabbing}.mp-cv.nad{cursor:pointer}.mp-3d .mp-cv{opacity:1;transition:none}.mp-3d .mp-fig::before{opacity:0}"
    ".mp-plocha>.mp-fig{position:absolute;top:0;left:50%;height:100%;transform:translateX(-50%);pointer-events:none}"
    ".mp-plocha .mp-z{pointer-events:auto;cursor:pointer}.mp-plocha .mp-z::after{content:'';position:absolute;inset:-10px;border-radius:50%}"
    ".mp-z.hl,.mp-z:hover{outline:2px solid var(--ink);outline-offset:2px}"
    ".mp-z.on{width:22px;height:22px;margin:-11px 0 0 -11px;outline:3px solid var(--ink);outline-offset:2px;z-index:3}"
    ".mp-z.on .mp-zl{display:block;position:absolute;left:calc(100% + 10px);top:50%;transform:translateY(-50%);padding:4px 10px;border-radius:6px;"
    "background:var(--surface);color:var(--ink);box-shadow:var(--shadow8);font:600 .875rem/1.3 var(--f-body);white-space:nowrap;pointer-events:none}"
    ".mp-z.on.vlevo .mp-zl{left:auto;right:calc(100% + 10px)}"
    ".mp-tah{display:none;font-size:.75rem;line-height:16px;color:var(--ink-2);align-self:flex-end}.mp-scena.mp-3d .mp-tah{display:inline}"   # nápověda jen ve 3D (otáčí se tažením); bez WebGL se strana přepne sama podle místa a po zrušení výběru vrátí zepředu
    ".mp-tip{position:absolute;z-index:4;padding:4px 10px;border-radius:6px;background:var(--surface);color:var(--ink);box-shadow:var(--shadow8);"
    "font-size:.875rem;white-space:nowrap;pointer-events:none;transform:translate(-50%,calc(-100% - 14px))}.mp-tip.dole{transform:translate(-50%,14px)}"   # u horního okraje (temeno) pod značkou
    ".mp-lista{display:flex;flex-wrap:wrap;align-items:center;gap:8px;padding:8px 0 0;min-height:44px}@media (pointer:coarse){.mp-lista{min-height:52px}}.mp-sp{flex:1}"
    ".mp-btn,.mp-cip{display:inline-flex;align-items:center;gap:6px;min-height:36px;padding:4px 12px;border:1px solid var(--line);border-radius:999px;"
    "background:var(--surface);color:var(--ink);font:600 .875rem/1.2 var(--f-body);cursor:pointer;box-shadow:var(--shadow)}"
    ".mp-btn svg{width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round}.mp-btn:hover,.mp-cip:hover{background:var(--surface-2)}"
    ".mp-cip[aria-pressed=true]{background:var(--accent-soft);box-shadow:inset 0 0 0 2px var(--accent)}"
    ".mp-seg{display:inline-flex;gap:2px;padding:2px;border:1px solid var(--line);border-radius:8px;background:var(--surface)}"
    ".mp-seg button{display:inline-flex;align-items:center;gap:6px;min-height:32px;padding:2px 10px;border:0;border-radius:6px;background:none;"
    "color:var(--ink-2);font:500 .875rem/1.2 var(--f-body);cursor:pointer}.mp-seg button:hover{background:var(--surface-2);color:var(--ink)}"
    ".mp-seg button[aria-pressed=true]{background:var(--accent-soft);color:var(--ink);font-weight:600;box-shadow:inset 0 0 0 2px var(--accent)}"
    ".mp-n{display:inline-grid;place-items:center;min-width:20px;height:20px;padding:0 6px;box-sizing:border-box;border-radius:999px;background:var(--surface-2);"
    "color:var(--ink);font-size:.75rem;font-weight:600;font-variant-numeric:tabular-nums}.mp-n[hidden],.mp-seg [aria-pressed=true] .mp-n{display:none}"
    ".mp button:focus-visible{outline:2px solid var(--ink);outline-offset:2px}"
    ".head .mp-leg{justify-content:flex-start;font-size:.875rem;margin-top:4px}"
    ".mp-leg{display:flex;flex-wrap:wrap;justify-content:center;gap:2px 14px;font-size:.75rem;color:var(--ink-2)}.mp-leg span{display:inline-flex;align-items:center;gap:6px}"
    # seznam míst (akordeon) a obsah místa
    ".mp-bok{min-width:0}.mp-seznam{padding:12px 8px 8px;height:var(--mp-h);overflow:auto}"
    ".mp-seznam .ph{padding:4px 12px 0;margin-bottom:8px;flex-wrap:wrap}"
    ".mp-list{list-style:none;margin:0;padding:0}.mp-list>li+li{border-top:1px solid var(--line)}"
    ".mp-b{display:flex;align-items:center;gap:12px;width:100%;min-height:56px;padding:8px 12px;border:0;border-radius:8px;background:none;color:var(--ink);font:inherit;text-align:left;cursor:pointer}"
    ".mp-b:hover,.mp-b.hl{background:var(--surface-2)}.mp-b[aria-expanded=true]{background:var(--accent-soft);box-shadow:inset 0 0 0 2px var(--accent)}"
    ".mp-bt{flex:1;min-width:0;display:flex;flex-direction:column}.mp-bt b{font-weight:600}.mp-b .mp-sip{color:var(--ink-2);transition:transform .15s}"
    ".mp-b[aria-expanded=true] .mp-sip{transform:rotate(90deg)}"
    ".mp-d{padding:4px 12px 12px}.mp-d h3{margin:12px 0 4px;font-size:.875rem;font-weight:600;color:var(--ink-2)}.mp-d p{margin:8px 0 0}"
    ".mp-dg{list-style:none;margin:0;padding:0}.mp-dg li{display:flex;gap:10px;align-items:flex-start;padding:4px 0}.mp-dg .mp-dot{margin-top:7px}"
    ".mp-dg li>span{display:flex;flex-direction:column}"
    ".mp-zp,.mp-lab{list-style:none;margin:0;padding:0}.mp-lab li{padding:4px 0}"
    ".mp-zp a{display:grid;grid-template-columns:max-content minmax(0,1fr) 18px;gap:8px;align-items:start;padding:8px 0;color:inherit;text-decoration:none}"
    ".mp-zp li+li a{border-top:1px solid var(--line)}.mp-zp a:hover b{text-decoration:underline}.mp-zp .num{font-weight:600;font-variant-numeric:tabular-nums;white-space:nowrap;min-width:84px}"
    ".mp-zt{display:flex;flex-direction:column;min-width:0}.mp-zp .mp-sip{margin-top:3px;color:var(--ink-2)}"
    ".mp-odk{display:inline-flex;align-items:center;gap:2px;font-size:.875rem;font-weight:600;color:var(--accent);text-decoration:none}.mp-odk:hover{text-decoration:underline}"
    "summary.mp-odk{cursor:pointer;list-style:none}summary.mp-odk::before{content:none}summary.mp-odk::-webkit-details-marker{display:none}summary.mp-odk svg{transform:rotate(90deg);transition:transform .15s}"
    ".mp-vic[open]>summary.mp-odk svg{transform:rotate(-90deg)}.mp-vic>.mp-zp{margin-top:8px}@media (prefers-reduced-motion:reduce){summary.mp-odk svg{transition:none}}"
    ".mp-pozn{margin:8px 12px 4px}"
    ".mp-prazdno{display:grid;grid-template-columns:120px minmax(0,1fr);gap:20px;align-items:center}.mp-prazdno .mp-fig{opacity:.6}.mp-prazdno p{margin:0 0 4px}"
    # spodní panel (telefon): nemodální, nad spodní lištou webu; scéna zůstane vidět nad ním
    ".mp-sheet{display:none}"
    "@media (max-width:900px){.mp{--mp-h:clamp(340px,49svh,440px);grid-template-columns:minmax(0,1fr);gap:16px}.mp-lev{position:static}"
    ".mp-seznam{height:auto;max-height:none;overflow:visible}.mp-sh-on .mp-lista{visibility:hidden}"
    ".mp-sheet:not([hidden]){position:fixed;left:0;right:0;bottom:var(--mp-sb,64px);z-index:25;display:flex;flex-direction:column;height:52svh;"
    "background:var(--surface);border-radius:16px 16px 0 0;box-shadow:0 -2px 6px rgba(0,0,0,.08),0 -8px 24px rgba(0,0,0,.16);animation:mp-in .15s ease-out}"
    ".mp-sheet.velky{height:calc(90svh - var(--mp-sb,64px))}@keyframes mp-in{from{opacity:0}}"
    "body.mp-sh-pad main{padding-bottom:calc(52svh + 90px)}"
    ".mp-uch{display:block;flex:none;width:100%;height:22px;padding:0;border:0;background:none;cursor:grab;touch-action:none}"
    ".mp-uch::before{content:'';display:block;width:36px;height:4px;margin:8px auto 0;border-radius:2px;background:var(--line)}"
    ".mp-sh-hl{display:flex;align-items:flex-start;gap:2px;padding:0 8px 8px 16px;border-bottom:1px solid var(--line)}.mp-sh-hl>div{flex:1;min-width:0;padding-top:6px}"
    ".mp-sh-hl h2{outline:0}.mp-sh-hl p{margin:2px 0 0}"
    ".mp-ik{display:grid;place-items:center;flex:none;width:44px;height:44px;border:0;border-radius:8px;background:none;color:var(--ink);cursor:pointer}.mp-ik:hover{background:var(--surface-2)}"
    ".mp-ik svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}"
    ".mp-sh-obs{flex:1;min-height:0;overflow:auto;padding:0 16px 16px}@media (max-width:900px){.mp-sh-obs{padding-bottom:calc(84px + env(safe-area-inset-bottom,0px));--evf-ib:calc(68px + env(safe-area-inset-bottom,0px))}}.mp-sh-obs .mp-d{padding:0}}"
    "@media (max-width:560px){.mp-prazdno{grid-template-columns:80px minmax(0,1fr)}}"
    "@media (prefers-reduced-motion:reduce){.mp-cv,.mp-fig::before,.mp-b .mp-sip,.mp-tile{transition:none}.mp-sheet:not([hidden]){animation:none}}"
    "@media print{.mp-lev,.mp-sheet{display:none!important}.mp{grid-template-columns:1fr}.mp-d[hidden]{display:block!important}}"
)

# hry na celou obrazovku (Pravda/lež, Kvíz, Víc nebo míň): po dobu hry je zbytek stránky inert (Tab neuteče pod překryv,
# čtečka ho nečte); když se zavře návod nebo dialog a fokus spadne na <body>, vrátí se na první ovládací prvek hry
# (WCAG 2.4.3, 2.4.7, 2.4.11). Engine (fakta.js, kalorie.js) se nemění – jen se sleduje třída kl-full a atribut hidden.
# Zámek aplikace (#zamek) a dialogy zůstávají ovladatelné.
JS_KL_FOKUS = """<script>(()=>{const R=document.querySelector('.kl');if(!R)return;let zam=[];
const vidi=e=>e.getClientRects().length>0,SEL='button,a[href],input,select,textarea,[tabindex]:not([tabindex="-1"])';
function zamkni(on){zam.forEach(e=>{e.inert=false;e.removeAttribute('aria-hidden')});zam=[];if(!on)return;
 for(let x=R;x&&x.parentElement&&x!==document.body;x=x.parentElement)[...x.parentElement.children].forEach(c=>{
  if(c!==x&&!c.inert&&c.id!=='zamek'&&!/^(SCRIPT|STYLE|TEMPLATE|DIALOG)$/.test(c.tagName)){c.inert=true;c.setAttribute('aria-hidden','true');zam.push(c)}})}
const prvni=()=>{const v=[...R.querySelectorAll(SEL)].filter(e=>!e.disabled&&vidi(e));return v.find(e=>!e.closest('.kl-top'))||v[0]};
/* jen když zmizel prvek, který měl fokus (Rozumím, volba režimu) – klik myší mimo tlačítka fokus nepřesouvá */
let plno=null,posl=null;R.addEventListener('focusin',e=>{posl=e.target});
new MutationObserver(()=>{const f=R.classList.contains('kl-full');if(f!==plno){plno=f;zamkni(f)}
 const a=document.activeElement;if(f&&posl&&!vidi(posl)&&(!a||a===document.body||a===posl)){posl=null;const p=prvni();if(p)p.focus({preventScroll:true})}})
 .observe(R,{attributes:true,subtree:true,attributeFilter:['class','hidden']});
})()</script>"""


JS_MAPA = r"""<script>
(()=>{const R=document.getElementById('mapa');if(!R)return;if(window.evMapaStop)evMapaStop();
const D=JSON.parse(document.getElementById('mapa-data').textContent);
const q=s=>R.querySelector(s),qa=s=>[...R.querySelectorAll(s)];
const RM=matchMedia('(prefers-reduced-motion: reduce)'),MOB=matchMedia('(max-width:900px)');
const SC=q('.mp-scena'),PL=q('.mp-plocha'),FIG=q('.mp-fig'),TIP=q('.mp-tip'),LIVE=q('.mp-live'),SH=q('.mp-sheet'),SHO=q('.mp-sh-obs'),ODD=q('.mp-odd'),CIP=q('.mp-cip');
let CV=q('.mp-cv');
const uklid=[],on=(o,t,f,p)=>{o.addEventListener(t,f,p);uklid.push(()=>o.removeEventListener(t,f,p))};
const PIN={},BTN={},DET={};qa('.mp-z').forEach(z=>PIN[z.dataset.m]=z);
qa('.mp-b').forEach(b=>{BTN[b.dataset.m]=b;DET[b.dataset.m]=document.getElementById(b.getAttribute('aria-controls'))});
const naz=k=>BTN[k].querySelector('b').textContent,pop=k=>BTN[k].querySelector('.mp-bt>span').textContent;
let sex=D.sex;if(!sex){try{sex=localStorage.getItem('mapa_model')}catch(x){}if(!D.sexy.includes(sex))sex=D.sexy[0]}
let strana='zepredu',vybrano='',T3=null,konec=false;
const zad=k=>{const a=(D.k3[sex]||{})[k];return!!a&&a.n[2]<0};
const SEG=qa('.mp-strana [data-st]'),MOD=qa('.mp-model [data-s]');
/* plakát a značky v % (než se načte 3D, a bez WebGL) */
function plakat(){FIG.dataset.s=sex;FIG.dataset.st=strana;if(T3)return;const P=(D.p2[sex]||{})[strana]||{};
 for(const k in PIN){const p=P[k],z=PIN[k];z.hidden=!p;if(p){z.style.left=p[0]+'%';z.style.top=p[1]+'%';z.classList.toggle('vlevo',p[0]>60)}}}
function segment(){SEG.forEach(b=>b.setAttribute('aria-pressed',b.dataset.st===strana));
 const n={zepredu:0,zezadu:0};for(const k of D.poradi)if(k!=='cele')n[zad(k)?'zezadu':'zepredu']++;
 SEG.forEach(b=>{const s=b.querySelector('.mp-n');s.textContent=n[b.dataset.st];s.hidden=!n[b.dataset.st]});
 MOD.forEach(b=>b.setAttribute('aria-pressed',b.dataset.s===sex))}
const mobH=()=>{const n=document.querySelector('.mobnav');return n&&n.offsetParent!==null?n.offsetHeight:0};
const horniH=()=>{const s=document.querySelector('.side');return MOB.matches&&s?s.getBoundingClientRect().height:0};
/* detail místa: na počítači pod řádkem (akordeon), na telefonu ve spodním panelu */
function umisti(){const k=vybrano,m=MOB.matches&&!!k;
 for(const x in DET){const li=BTN[x].parentNode;if(!(m&&x===k)&&DET[x].parentNode!==li)li.appendChild(DET[x])}
 if(m){SHO.appendChild(DET[k]);SH.querySelector('h2').textContent=naz(k);q('.mp-sh-s').textContent=pop(k);R.style.setProperty('--mp-sb',mobH()+'px');
  SH.hidden=false;R.classList.add('mp-sh-on');document.body.classList.add('mp-sh-pad')}
 else{SH.hidden=true;SH.classList.remove('velky');R.classList.remove('mp-sh-on');document.body.classList.remove('mp-sh-pad')}}
function vyber(k,o){o=o||{};if(k&&!BTN[k])k='';const pred=vybrano;vybrano=k;
 for(const m in BTN){const a=m===k;BTN[m].setAttribute('aria-expanded',a);DET[m].hidden=!a}
 for(const m in PIN)PIN[m].classList.toggle('on',m===k);
 if(CIP){CIP.setAttribute('aria-pressed',k==='cele');CIP.hidden=!!k&&k!=='cele'&&!MOB.matches}
 ODD.hidden=!k||k==='cele'||MOB.matches;oddTxt();
 if(k&&k!=='cele'){const s=zad(k)?'zezadu':'zepredu';if(s!==strana){strana=s;segment();plakat()}}
 /* bez 3D (plakát) se tělo tažením neotočí: po zrušení výběru zpátky zepředu, ať jsou vidět značky předních míst */
 else if(!T3&&strana!=='zepredu'){strana='zepredu';segment();plakat()}
 umisti();
 /* otevření detailu = nový záznam v historii (Zpět ho zavře), přepnutí na jiné místo jen přepíše adresu */
 try{const st=history.state||{},u=k?'#m='+k:location.pathname+location.search;
  if(o.hist||o.zdroj==='init'||k===pred);else if(k&&!pred)history.pushState(Object.assign({},st,{mp:1}),'',u);
  else if(!k&&st.mp)history.back();else history.replaceState(st,'',u)}catch(x){}
 LIVE.textContent=k?naz(k)+': '+pop(k):'';
 if(k&&MOB.matches&&!pred){SC.style.scrollMarginTop=(horniH()+8)+'px';SC.scrollIntoView({block:'start',behavior:RM.matches||o.hned?'auto':'smooth'})}
 if(k&&MOB.matches&&o.fokus!==false&&o.zdroj!=='init')SH.querySelector('h2').focus({preventScroll:true});
 if(T3)T3.vyber(o.hned)}
/* „Oddálit“ jen když se opravdu přiblížilo (3D a místo se záběrem); jinak tlačítko jen ruší výběr */
function oddTxt(){const z=!!T3&&!!(D.k3[sex]||{})[vybrano]&&!!D.mista[vybrano];ODD.querySelector('span').textContent=z?'Oddálit':'Zrušit výběr';ODD.querySelector('svg').style.display=z?'':'none'}
function zpet(){const p=vybrano;vyber('');if(p&&BTN[p])BTN[p].focus({preventScroll:true})}
const hashM=()=>{const h=/^#(?:m=)?([a-z_]+)$/.exec(location.hash);return h&&BTN[h[1]]?h[1]:''};
/* ovládání */
on(q('.mp-list'),'click',ev=>{const b=ev.target.closest('.mp-b');if(b)vyber(b.dataset.m===vybrano?'':b.dataset.m,{zdroj:'seznam'})});
/* zásahové plochy blízkých značek (oči a krk) se překrývají: vybrat značku nejblíž místu klepnutí, ne tu, která je navrchu */
on(FIG,'click',ev=>{let z=ev.target.closest('.mp-z');if(!z)return;if(ev.detail){let nej=1e9;qa('.mp-z').forEach(o=>{if(o.hidden||!o.offsetParent)return;const r=o.getBoundingClientRect(),d=Math.hypot(r.left+r.width/2-ev.clientX,r.top+r.height/2-ev.clientY);if(d<nej){nej=d;z=o}})}vyber(z.dataset.m,{zdroj:'znacka',fokus:false})});
function tip(k,x,y){if(!k){TIP.hidden=true;return}const r=PL.getBoundingClientRect();TIP.textContent=naz(k);TIP.style.left=(x-r.left)+'px';TIP.style.top=(y-r.top)+'px';TIP.classList.toggle('dole',y-r.top<56);TIP.hidden=false}
on(FIG,'pointerover',ev=>{const z=ev.target.closest('.mp-z');if(!z)return;const k=z.dataset.m;if(BTN[k])BTN[k].classList.add('hl');
 if(ev.pointerType==='mouse'&&k!==vybrano){const r=z.getBoundingClientRect();tip(k,r.left+r.width/2,r.top)}});
on(FIG,'pointerout',ev=>{const z=ev.target.closest('.mp-z');if(!z)return;if(BTN[z.dataset.m])BTN[z.dataset.m].classList.remove('hl');tip('')});
on(q('.mp-list'),'pointerover',ev=>{const b=ev.target.closest('.mp-b');qa('.mp-z.hl').forEach(z=>z.classList.remove('hl'));if(b&&PIN[b.dataset.m])PIN[b.dataset.m].classList.add('hl')});
on(q('.mp-list'),'pointerleave',()=>qa('.mp-z.hl').forEach(z=>z.classList.remove('hl')));
if(CIP)on(CIP,'click',()=>vyber(vybrano==='cele'?'':'cele',{zdroj:'cip'}));
on(ODD,'click',zpet);on(q('.mp-x'),'click',zpet);
SEG.forEach(b=>on(b,'click',()=>{if(b.dataset.st===strana)return;strana=b.dataset.st;segment();plakat();if(T3)T3.strana()}));
MOD.forEach(b=>on(b,'click',()=>{if(b.dataset.s===sex)return;sex=b.dataset.s;try{localStorage.setItem('mapa_model',sex)}catch(x){}
 segment();if(T3){T3.stop();T3=null;const n=CV.cloneNode();CV.replaceWith(n);CV=n;SC.classList.remove('mp-3d');SC.classList.add('mp-ceka');zacni()}plakat()}));
qa('.mp-ik[data-k]').forEach(b=>on(b,'click',()=>{const P=D.poradi,i=P.indexOf(vybrano);if(i<0)return;vyber(P[(i+ +b.dataset.k+P.length)%P.length],{zdroj:'sipka'})}));
{const U=q('.mp-uch');let ty=null;
 on(U,'pointerdown',ev=>{ty=ev.clientY;try{U.setPointerCapture(ev.pointerId)}catch(x){}});
 on(U,'pointerup',ev=>{if(ty===null)return;const d=ev.clientY-ty;ty=null;const v=SH.classList.contains('velky');
  if(d>40&&!v)zpet();else{SH.classList.toggle('velky',d<-40?true:d>40?false:!v);if(T3)T3.vyber(true)}});
 on(U,'keydown',ev=>{if(ev.key==='Enter'||ev.key===' '){ev.preventDefault();SH.classList.toggle('velky');if(T3)T3.vyber(true)}})}
on(document,'keydown',ev=>{if(ev.key==='Escape'&&vybrano&&!document.querySelector('dialog[open]'))zpet()});
on(window,'hashchange',()=>{const h=hashM();if(h!==vybrano)vyber(h,{hist:true})});
on(window,'popstate',()=>{const h=hashM();if(h!==vybrano)vyber(h,{hist:true})});
const mobZm=()=>{vyber(vybrano,{hned:true,fokus:false})};MOB.addEventListener('change',mobZm);uklid.push(()=>MOB.removeEventListener('change',mobZm));
window.evMapaStop=()=>{konec=true;uklid.forEach(f=>f());uklid.length=0;if(T3)T3.stop();T3=null;document.body.classList.remove('mp-sh-pad');window.evMapaStop=null};
on(document,'evido-nova',()=>{if(!document.contains(R)&&window.evMapaStop)evMapaStop()});
segment();plakat();
{const h=hashM();vyber(h||(D.poradi.length===1&&D.poradi[0]==='cele'?'cele':''),{hned:true,zdroj:'init'})}
/* ---------- 3D: jen s WebGL a bez šetření daty; three.js, scéna a model se stáhnou, až je scéna vidět ---------- */
const glOK=(()=>{try{const c=document.createElement('canvas');return!!(window.WebGLRenderingContext&&(c.getContext('webgl2')||c.getContext('webgl')))}catch(x){return false}})();
const sd=navigator.connection&&navigator.connection.saveData;
function skript(src,glob){return window[glob]?Promise.resolve():new Promise((ok,ko)=>{let s=document.querySelector('script[data-mp="'+glob+'"]');
 if(!s){s=document.createElement('script');s.src=src;s.dataset.mp=glob;document.head.appendChild(s)}s.addEventListener('load',ok);s.addEventListener('error',ko)})}
function zacni(){const s=sex,u=D.glb[s],G=window.evTeloGlb=window.evTeloGlb||{};
 const g=G[u]||(G[u]=fetch(u).then(r=>{if(!r.ok)throw new Error('glb');return r.arrayBuffer()}));g.catch(()=>{delete G[u]});
 Promise.all([skript('three-evido.min.js','THREE').then(()=>skript('telo/scena.js','EvTelo')),g]).then(([,buf])=>{
  if(konec||s!==sex||T3)return;try{T3=init3d(buf)}catch(x){T3=null;SC.classList.remove('mp-3d','mp-ceka');plakat()}oddTxt()}).catch(()=>{SC.classList.remove('mp-ceka')})}
if(!glOK||sd)SC.classList.remove('mp-ceka');   /* bez 3D hned plakát; s 3D tep (třída už v HTML – plakát nebliká) */
if(glOK&&!sd){const io=new IntersectionObserver(z=>{if(z.some(x=>x.isIntersecting)){io.disconnect();(window.requestIdleCallback||(f=>setTimeout(f,50)))(()=>{if(!konec)zacni()})}});
 io.observe(SC);uklid.push(()=>io.disconnect())}

function init3d(buf){
 const T=THREE,E=EvTelo,{geo}=E.geometrie(T,buf),S=E.scena(T,geo),F0=E.cele(geo),K3=D.k3[sex]||{};
 /* model má všechny orgány; vidět jsou jen ty, jejichž místo má záznam (diagnóza, zpráva, výsledek) – ostatní by jen rušily */
 {const vid=new Set(Object.values(D.mista).flatMap(m=>m.sit||[]));for(const id in S.ORG)S.ORG[id].visible=vid.has(id)}
 const ren=new T.WebGLRenderer({canvas:CV,antialias:true,alpha:true,powerPreference:'low-power'});ren.setPixelRatio(Math.min(devicePixelRatio||1,2));
 const cam=new T.PerspectiveCamera(E.FOV,1,.05,60),ctl=new T.OrbitControls(cam,CV);
 ctl.enablePan=false;ctl.enableZoom=false;ctl.enableDamping=false;ctl.rotateSpeed=.7;ctl.minPolarAngle=ctl.maxPolarAngle=E.POL;
 CV.style.touchAction='pan-y';   /* svislé tažení posouvá stránkou, vodorovné otáčí tělem */
 const css=n=>getComputedStyle(R).getPropertyValue(n).trim(),tmavy=()=>{const c=new T.Color(css('--surface')||'#fff');return c.r+c.g+c.b<1.2};
 const AZ0=-Math.PI/9;   /* celé tělo natočené o 20° – je vidět prostorově; změna → přegenerovat plakáty (web_assets/telo/nahled.py) */
 const BAR={aktivni:'--accent',podezreni:'--susp',lab:'--warn',prodelana:'--ink-2'};
 const ORGM={mozek:'hlava',srdce:'hrudnik',plice:'hrudnik',jatra:'bricho',slinivka:'bricho',streva:'bricho',slezina:'bricho',ledviny:'ledviny',mocove:'panev',micha:'zada',oci:'oci',koleno_p:'noha_p',koleno_l:'noha_l',dychaci:'krk',plotenky:'zada',mandle:'krk',prsa:'hrudnik',kosti_panve:'panev',prostata:'panev',rodidla:'panev'};
 function obarvi(){const k=vybrano,M=D.mista[k],sit={},a=K3[k];if(M)M.sit.forEach(i=>sit[i]=1);
  S.nastav({dk:tmavy(),vyber:!!M,sit,barva:M?new T.Color(css(BAR[M.st])||'#888'):null,spot:M&&M.r&&a?a.p:null,spotR:M?M.r:0,cele:k==='cele',plice:k==='hrudnik'})}
 /* kamera: záběr podle místa (výška k), na telefonu do pruhu nad spodním panelem (posun pohledu), let s plynulým rozjezdem a dojezdem */
 let fly=null,ofs=0;const ez=p=>p<.5?4*p*p*p:1-Math.pow(-2*p+2,3)/2;
 function pas(){if(!MOB.matches||SH.hidden)return null;const h=CV.clientHeight,top=horniH()+8+(CV.getBoundingClientRect().top-SC.getBoundingClientRect().top);
  const y1=Math.min(h,innerHeight-mobH()-SH.offsetHeight-top);return y1>100&&y1<h-4?{y0:0,y1}:null}
 function cil(){const k=vybrano,M=D.mista[k],a=K3[k],w=CV.clientWidth||1,h=CV.clientHeight||1,P=pas(),hh=P?P.y1-P.y0:h;let F;
  if(M&&a&&k!=='cele'){const lim=/^(ruka|noha)_/.test(k);F={c:[a.p[0]*(lim?.6:1),a.p[1]-(M.dy||0),0],h:M.h,w:M.h*.8,az:a.n[2]<0?Math.PI:0}}
  else F={c:F0.c,h:F0.h,w:F0.w,az:(strana==='zezadu'?Math.PI:0)+AZ0};
  return{c:new T.Vector3(...F.c),d:E.vzdal(F.h*h/hh,F.w,w/h)*1.04,az:F.az,ofs:P?h/2-(P.y0+P.y1)/2:0}}
 const stav=()=>new T.Spherical().setFromVector3(cam.position.clone().sub(ctl.target));
 function kam(c,d,az,o){ctl.target.copy(c);cam.position.copy(c).add(new T.Vector3().setFromSpherical(new T.Spherical(d,E.POL,az)));cam.lookAt(c);
  ofs=o;const w=CV.clientWidth,h=CV.clientHeight;if(o&&w&&h)cam.setViewOffset(w,h,0,o,w,h);else cam.clearViewOffset()}
 function jdi(hned,az){const s=stav();let C;
  if(az!==undefined)C={c:ctl.target.clone(),d:s.radius,az,ofs};else C=cil();
  if(hned||RM.matches||!s.radius){fly=null;kam(C.c,C.d,C.az,C.ofs);chci();return}
  let da=C.az-s.theta;da=Math.atan2(Math.sin(da),Math.cos(da));
  const dur=Math.min(800,Math.max(500,450+Math.abs(da)*90+ctl.target.distanceTo(C.c)*300+Math.abs(C.d-s.radius)*30));
  fly={t0:performance.now(),dur,c0:ctl.target.clone(),c1:C.c,d0:s.radius,d1:C.d,a0:s.theta,da,o0:ofs,o1:C.ofs};chci()}
 /* kreslení jen na požádání; nic mimo obrazovku ani na skryté kartě */
 let raf=0,videt=true,ceka=false,prvni=true;const chci=()=>{if(!raf)raf=requestAnimationFrame(krok)};
 const v=new T.Vector3(),sm=new T.Vector3(),nn=new T.Vector3();
 function piny(){const w=CV.clientWidth,h=CV.clientHeight,rc=CV.getBoundingClientRect(),rf=FIG.getBoundingClientRect(),fl=rf.left-rc.left,ft=rf.top-rc.top;
  for(const k in PIN){const a=K3[k],z=PIN[k];if(!a){z.hidden=true;continue}
   v.set(...a.p);sm.copy(cam.position).sub(v).normalize();const vis=sm.dot(nn.set(...a.n))>=-.3;v.project(cam);
   const x=(v.x+1)/2*w,y=(1-v.y)/2*h;z.hidden=!vis||x<0||x>w||y<0||y>h;z.style.left=(x-fl)+'px';z.style.top=(y-ft)+'px';z.classList.toggle('vlevo',x>w*.6)}}
 function krok(t){raf=0;if(!videt||document.hidden){ceka=true;return}
  if(fly){const p=Math.min(1,(t-fly.t0)/fly.dur),e=ez(Math.max(0,p));kam(fly.c0.clone().lerp(fly.c1,e),fly.d0+(fly.d1-fly.d0)*e,fly.a0+fly.da*e,fly.o0+(fly.o1-fly.o0)*e);
   if(p>=1)fly=null;else chci()}
  ren.render(S.sc,cam);piny();if(prvni){prvni=false;SC.classList.add('mp-3d');SC.classList.remove('mp-ceka')}}
 const zmena=()=>{chci();if(fly)return;const st=Math.cos(stav().theta)>=0?'zepredu':'zezadu';if(st!==strana){strana=st;segment();FIG.dataset.st=st}};
 ctl.addEventListener('change',zmena);
 /* telefon někdy ukáže jen tu část plátna, která byla při kreslení vidět (zbytek prázdný) – po posunu, otočení
    a každé změně viditelnosti se překreslí celé plátno */
 const io=new IntersectionObserver(z=>{videt=z[z.length-1].isIntersecting;ceka=false;if(videt)chci()},{threshold:[0,.1,.2,.3,.4,.5,.6,.7,.8,.9,1]});io.observe(CV);
 const vis=()=>{if(!document.hidden&&ceka){ceka=false;chci()}};document.addEventListener('visibilitychange',vis);
 let sct=0;const posun=()=>{clearTimeout(sct);sct=setTimeout(chci,100)};
 const vel=()=>{const w=CV.clientWidth,h=CV.clientHeight;if(!w||!h)return;ren.setSize(w,h,false);cam.aspect=w/h;cam.updateProjectionMatrix();jdi(true)};
 const ro=new ResizeObserver(vel);ro.observe(CV);
 const M0=document.getElementById('obsah'),SCR=[window,M0].filter(Boolean),ori=()=>setTimeout(vel,150);
 SCR.forEach(o=>o.addEventListener('scroll',posun,{passive:true}));addEventListener('resize',posun);addEventListener('orientationchange',ori);
 /* orgán se záznamem: najetí ukáže název, klepnutí vybere místo (cévy ne – jsou všude) */
 const ray=new T.Raycaster(),uk=new T.Vector2();let dolu=null;
 function zasah(ev){const r=CV.getBoundingClientRect();uk.set((ev.clientX-r.left)/r.width*2-1,-(ev.clientY-r.top)/r.height*2+1);ray.setFromCamera(uk,cam);
  const o=Object.values(S.ORG).filter(x=>D.mista[ORGM[x.userData.id]]&&!(x.material.transparent&&x.material.opacity<.5));
  const h=ray.intersectObjects(o,false)[0];return h?ORGM[h.object.userData.id]:''}
 const pm=ev=>{if(ev.pointerType!=='mouse'||ev.buttons)return;const k=zasah(ev);CV.classList.toggle('nad',!!k);tip(k&&k!==vybrano?k:'',ev.clientX,ev.clientY)};
 const pd=ev=>{dolu=[ev.clientX,ev.clientY]};
 const pu=ev=>{if(!dolu||Math.hypot(ev.clientX-dolu[0],ev.clientY-dolu[1])>6){dolu=null;return}dolu=null;const k=zasah(ev);if(k){tip('');vyber(k,{zdroj:'3d',fokus:false})}};
 const pl=()=>{CV.classList.remove('nad');tip('')};
 CV.addEventListener('pointermove',pm);CV.addEventListener('pointerdown',pd);CV.addEventListener('pointerup',pu);CV.addEventListener('pointerleave',pl);
 const mo=new MutationObserver(()=>{obarvi();chci()});mo.observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']});
 const mq=matchMedia('(prefers-color-scheme: dark)'),fm=()=>{obarvi();chci()};mq.addEventListener('change',fm);
 obarvi();vel();jdi(true);
 return{vyber(hned){obarvi();jdi(hned)},strana(){jdi(false,(strana==='zezadu'?Math.PI:0)+AZ0)},
  stop(){cancelAnimationFrame(raf);clearTimeout(sct);io.disconnect();ro.disconnect();SCR.forEach(o=>o.removeEventListener('scroll',posun));removeEventListener('resize',posun);removeEventListener('orientationchange',ori);mo.disconnect();mq.removeEventListener('change',fm);document.removeEventListener('visibilitychange',vis);
   CV.removeEventListener('pointermove',pm);CV.removeEventListener('pointerdown',pd);CV.removeEventListener('pointerup',pu);CV.removeEventListener('pointerleave',pl);
   ctl.dispose();S.dispose();Object.values(geo).forEach(g=>g.dispose());ren.dispose();try{ren.forceContextLoss()}catch(x){}}}}
})();
</script>"""


# Nastavení → O webu → Zdroje a licence: plná atribuce modelu těla (CC BY 4.0 vyžaduje autora, název, licenci, odkaz a označení úprav)
_CC = '<a href="https://creativecommons.org/licenses/by/4.0/" target="_blank" rel="noopener">CC BY 4.0</a>'
LICENCE_HTML = (
    '<div class="set-row" id="licence"><div><b>Zdroje a licence</b>'
    '<p><b>3D model těla</b> (Mapa těla): upraveno z <i>HuBMAP CCF 3D Reference Object Library</i>, verze 1.2 '
    '(Human Reference Atlas, HRA) – Browne K., Schlehlein H., Herr II B. W., Quardokus E., Bueckle A., Börner K. (2022), '
    '<a href="https://hubmapconsortium.github.io/ccf/pages/ccf-3d-reference-library.html" target="_blank" rel="noopener">HuBMAP Consortium</a>, '
    f'licence {_CC}. Modely Visible Human pocházejí z projektu Visible Human (U.S. National Library of Medicine).</p>'
    '<p><b>Mozek</b>: Ding S.-L., Royall J. J., Sunkin S. M. a kol. (2020), <i>Allen Human Reference Atlas – 3D, 2020</i> '
    f'(RRID:SCR_017764, verze 1.0.0), © 2019 Allen Institute for Brain Science, licence {_CC} (soubor z HRA verze 1.3).</p>'
    '<p><b>Úpravy</b>: výběr orgánů, zjednodušení sítí, vyhlazení mozku a srdce, přepočet na výšku 1,8 m. '
    'Model slouží k ilustraci, ne k diagnostice. Postup: <code>web_assets/telo/sestav.mjs</code>, <code>nahled.py</code> a <code>LICENSE</code> ve skillu.</p>'
    '<p><b>three.js</b> (3D zobrazení): © three.js authors, licence MIT.</p>'
    '<p><b>Písma</b>: IBM Plex Sans a IBM Plex Mono (© 2017 IBM Corp.), Space Grotesk (© 2020 The Space Grotesk Project Authors), '
    'licence <a href="https://openfontlicense.org/" target="_blank" rel="noopener">SIL Open Font License 1.1</a>.</p>'
    '<p><b>Ikony jídel</b> ve hrách: <a href="https://github.com/microsoft/fluentui-emoji" target="_blank" rel="noopener">Fluent Emoji 3D</a> '
    '(© Microsoft Corporation, licence MIT) a vlastní kresby v jejich stylu.</p>'
    '<p><b>Nutriční hodnoty</b> ve hrách: USDA FoodData Central, Ciqual (ANSES, Licence Ouverte 2.0), etikety výrobců; '
    'obsahuje údaje z <a href="https://world.openfoodfacts.org" target="_blank" rel="noopener">Open Food Facts</a> (licence ODbL).</p>'
    '<p><b>Názvy výrobků a značek</b> ve hrách patří jejich vlastníkům. Uvádíme je jen k popisu výrobku a jeho složení podle etikety, '
    'bez log a obalů; s výrobci nemáme žádný vztah.</p>'
    '<p>Přehled všech převzatých částí: <code>THIRD_PARTY_NOTICES.md</code> v repozitáři.</p></div></div>')


CSS_FAKTA = """<style>
/* Pravda, nebo lež? a Kvíz – sdílí shell hry Víc, nebo míň? (kl-*); tady jen karta s výrokem a odpovědi */
.fk-hra{flex:1;display:flex;flex-direction:column;gap:12px;padding:4px 12px 12px;padding-bottom:max(12px,env(safe-area-inset-bottom,0px));max-width:560px;width:100%;margin:0 auto;min-height:0}
.fk-hra[hidden]{display:none}
.kl-res .fk-hra{padding-bottom:calc(var(--vysH,0px) + 12px)}
.fk-deck{position:relative;flex:1;min-height:200px;touch-action:none}
.fk-karta{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:16px;padding:24px 20px;border-radius:20px;color:#fff;text-align:center;cursor:grab;
 background:radial-gradient(90% 75% at 50% 30%,hsl(var(--h,200) 60% 52%),hsl(var(--h,200) 50% 30%) 75%,hsl(var(--h,200) 45% 22%));box-shadow:0 10px 30px rgba(0,0,0,.35);
 transition:transform .28s cubic-bezier(.2,.8,.2,1),box-shadow .2s;user-select:none;-webkit-user-select:none}
.fk-karta.tah{transition:none;cursor:grabbing}
.fk-karta.fk-in{animation:fkIn .3s cubic-bezier(.2,1.2,.4,1)}@keyframes fkIn{from{transform:translateY(40px) scale(.92);opacity:0}}
.fk-text{margin:0;font-size:1.5rem;font-weight:700;line-height:1.3;text-shadow:0 1px 3px rgba(0,0,0,.45);overflow-wrap:anywhere}
.fk-ot{margin:0;font-size:1rem;font-weight:600;color:rgba(255,255,255,.9)}
.fk-stav{min-height:0;margin:0;font-size:1.25rem;font-weight:800}.fk-stav:empty{display:none}
.fk-karta.ok{box-shadow:0 0 0 4px #3ccf6e,0 10px 30px rgba(0,0,0,.35)}.fk-karta.ne{box-shadow:0 0 0 4px #ff6b6b,0 10px 30px rgba(0,0,0,.35)}
.fk-karta.ok .fk-stav,.fk-karta.ne .fk-stav{padding:4px 16px;border-radius:999px;background:rgba(0,0,0,.4)}
.fk-karta.ok .fk-ot,.fk-karta.ne .fk-ot{display:none}
.fk-odnes{text-align:left;margin:16px 0 0;max-height:45vh;overflow:auto}.fk-odnes h3{margin:0 0 8px;font-size:1rem}.fk-odnes .fk-vys{margin:0 0 12px}
.fk-karta.fk-k-up{box-shadow:0 0 0 4px #5ee08a,0 10px 30px rgba(0,0,0,.35)}
/* ukázka tahu na první kartě (jako u Víc, nebo míň?): nahoru se zeleným okrajem (pravda), dolů s červeným (lež) */
.fk-karta.kl-ukaz{animation:fkUkaz 9s ease-in-out .6s 2}
@keyframes fkUkaz{0%,19%,23%,42%,100%{translate:0 0;rotate:0deg}10%{translate:0 -26px;rotate:-1.5deg;box-shadow:0 0 0 4px #5ee08a,0 10px 30px rgba(0,0,0,.35)}32%{translate:0 26px;rotate:1.5deg;box-shadow:0 0 0 4px #ff8f8f,0 10px 30px rgba(0,0,0,.35)}}
@media (prefers-reduced-motion:reduce){.fk-karta.kl-ukaz{animation:none}}.fk-karta.fk-k-dn{box-shadow:0 0 0 4px #ff8f8f,0 10px 30px rgba(0,0,0,.35)}
.fk-vol{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.fk-vol button{display:flex;align-items:center;justify-content:center;gap:8px;min-height:56px;padding:0 12px;border-radius:16px;border:0;font:inherit;font-weight:700;font-size:1.25rem;line-height:1;white-space:nowrap;cursor:pointer;color:#10201a;transition:transform .12s,filter .15s,opacity .15s}
.fk-vol button:hover:not(:disabled){filter:brightness(1.07)}.fk-vol button:active:not(:disabled){transform:scale(.96)}.fk-vol button:disabled{opacity:.4;cursor:default}
.fk-ano{background:#5ee08a}.fk-ne{background:#ff8f8f}
.fk-otazka{margin:4px 0 0;font-size:1.5rem;font-weight:700;line-height:1.3}
.fk-odp{display:grid;gap:10px}
.fk-o{display:grid;grid-template-columns:36px 1fr;align-items:center;gap:12px;min-height:64px;padding:10px 14px;border-radius:16px;border:1px solid rgba(255,255,255,.18);background:rgba(255,255,255,.1);color:#fff;font:inherit;font-size:1rem;line-height:1.35;text-align:left;cursor:pointer;transition:background-color .15s,transform .12s}
.fk-o:hover:not(:disabled){background:rgba(255,255,255,.18)}.fk-o:active:not(:disabled){transform:scale(.985)}.fk-o:disabled{cursor:default}
.fk-pis{display:grid;place-items:center;width:36px;height:36px;border-radius:50%;background:rgba(255,255,255,.16);font-weight:700}
.fk-o.ok{background:#1f7a45;border-color:#5ee08a}.fk-o.ne{background:#8a2c2c;border-color:#ff8f8f}.fk-o.ok,.fk-o.ne{grid-template-columns:36px 1fr auto}.fk-o.ok::after,.fk-o.ne::after{font-weight:700;font-size:1.1rem}.fk-o.ok::after{content:"✓"}.fk-o.ne::after{content:"✕"}.fk-pam{margin:0 0 12px;color:var(--ink-2)}.fk-karta.ok .fk-stav::before{content:"✓ "}.fk-karta.ne .fk-stav::before{content:"✕ "}
.fk-o:disabled:not(.ok):not(.ne){opacity:.6}
.fk-panel p{margin:6px 0 0}.fk-arg{font-size:.875rem;line-height:1.45}
.fk-zdroj{font-size:.75rem;color:var(--ink-2)}.fk-zdroj a{color:var(--accent)}
.fk-vys{margin-top:8px}.fk-vt{font-weight:600;font-size:.875rem;line-height:1.4}.fk-vt .chip{margin-right:4px}
.fk-tvoje{margin-top:12px!important;font-size:.75rem;font-weight:600;color:var(--ink-2)}
.kl-vys .kl-akce{justify-content:flex-end}
@media (orientation:landscape) and (max-height:500px){.fk-text,.fk-otazka{font-size:1.25rem}.fk-o{min-height:48px}}
</style>"""


def fakta_vyroky():
    """Výroky pro Pravda, nebo lež? a Kvíz z web_assets/hra/obsah.json: každé tvrzení ve dvou podobách (tvrzeni a obracene
    s opačným verdiktem, stejný zdroj). id = tvrzení (obě podoby ho sdílejí, aby kvíz nedal obě naráz)."""
    try:
        obsah = json.load(open(os.path.join(ASSETS, "hra", "obsah.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return []
    v = []
    for o in obsah.get("ostrovy", []):
        for f in o.get("fakta", []):
            pravda = f.get("verdikt") == "fakt"
            spol = {"id": f["id"], "temata": f.get("temata") or [], "arg": f.get("argument", ""), "zdroj": f.get("zdroj", ""), "pmid": str(f.get("pmid") or ""), "dukaz": f.get("dukaz", ""),
                    "pozor_leky": f.get("pozor_leky") or []}
            v.append({**spol, "t": f["tvrzeni"], "pravda": pravda})
            if f.get("obracene"):
                v.append({**spol, "t": f["obracene"], "pravda": not pravda})
    return v


PODNUZ_JS = ("a.js", "b.js", "c.js", "engine.js")   # pořadí: varianty se zapíšou do window.PN_VAR, engine je pak spustí


def podnuz_js():
    """Pod nůž!: varianty a engine z web_assets/hra/podnuz/ spojené do jednoho skriptu (podnuz.js v dist/)."""
    d = os.path.join(ASSETS, "hra", "podnuz")
    try:
        return "\n".join(open(os.path.join(d, f), encoding="utf-8").read() for f in PODNUZ_JS)
    except OSError:
        return ""


def podnuz_html():
    """Pod nůž! (zkušební verze) – akční hra: potraviny vylétají zespodu, tahem se seká to, co splňuje pravidlo kola (sůl,
    vláknina, bílkoviny – nikdy kalorie ani cukr). Tři varianty k vyzkoušení: A Vlny, B Dvě misky, C Naslepo. Hra běží přes
    celou obrazovku (#pn), stránka ukazuje úvod a karty variant. Data = výtah z kalorie.json, ikony kalorie_ikony/. Žádná osobní data."""
    hra = os.path.join(ASSETS, "hra")
    try:
        pol = ("id", "nazev", "porce", "ikona", "ik3d", "kat", "sul", "vlak", "bilk")   # bez kcal a cukru – nejsou pravidlem hry
        pot = [{k: p.get(k) for k in pol} for p in json.load(open(os.path.join(hra, "kalorie.json"), encoding="utf-8")).get("potraviny", [])
               if p.get("ik3d") and (p.get("alk") or 0) <= 0.5]   # alkohol do hry o jídle nepatří
        data = json.dumps({"potraviny": pot}, ensure_ascii=False).replace("</", "<\\/")
        css = open(os.path.join(hra, "podnuz", "podnuz.css"), encoding="utf-8").read()
    except (OSError, ValueError):
        data, css = "null", ""
    v = "?v=" + hashlib.sha1(podnuz_js().encode("utf-8")).hexdigest()[:10]
    IK_X = '<svg class="pn-ik" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>'
    mod = lambda k, i, t, s: (f'<button type="button" class="kl-mod" data-pn="{k}"><i aria-hidden="true">{i}</i><b>{t}</b><span>{s}</span>'
                              '<small>Zkušební</small></button>')
    return (f'{CSS_KAL}<style>{css}</style><div class="pn-strana">'
            '<div class="kl-karta kl-uvod">'
            '<div class="head kl-uh">' + drobky("Hry", "hry.html", "Pod nůž!") + '</div>'
            f'<p class="pn-zkus">{chip("Zkušební verze – vyberte, která vás baví", "neutral")}</p>'
            '<p class="kl-lead">Zespodu vylétají potraviny. Tahem prstu nebo myši přesekněte jen ty, které splňují pravidlo kola – '
            'třeba „aspoň 0,5 g soli na porci“. Pozor na zrádné kusy, které tak nevypadají. Nic není zakázané.</p>'
            '<div class="kl-mody pn-mody">'
            + mod("A", "🌊", "A · Vlny", "6 vln po 6 potravinách, každá vlna má své pravidlo. Potraviny letí po jedné, se sérií správných odpovědí rychleji. Sekáte jen to, co pravidlo splňuje. 3 životy, série násobí body.")
            + mod("B", "🥣", "B · Dvě misky", "Každou potravinu přeseknete a tahem pošlete doleva (splňuje), nebo doprava (nesplňuje). Bez životů.")
            + mod("C", "🙈", "C · Naslepo", "Během kola žádná nápověda. Po kole odhalení: všechno seřazené podle hodnoty s čarou hranice.")
            + '</div><div class="kl-mira"><button type="button" class="kl-chip pn-bklid" aria-pressed="false">Klidný režim</button>'
            '<button type="button" class="kl-chip pn-bbezc" aria-pressed="false">Bez čísel</button></div>'
            '<p class="small muted" style="margin:0 0 8px">Klidný režim: potraviny pomalu plují a stačí na ně klepnout; ovládání i klávesnicí '
            '(šipky nahoru a dolů vyberou, Enter přesekne, v Dvou miskách šipka vlevo nebo vpravo pošle do misky). Zapne se sám, '
            'pokud máte v zařízení omezené animace.</p>'
            '<details class="kl-info"><summary>O hře a zdrojích</summary><p>Pravidla jsou jen o soli, vláknině a bílkovinách na jednu porci – '
            'kalorie ani cukr pravidlem nikdy nejsou. Hranice: sůl aspoň 0,5 g a vláknina aspoň 2,5 g na porci, tedy desetina toho, '
            'co WHO radí za den (soli méně než 5 g, vlákniny aspoň 25 g); bílkoviny aspoň 10 g na porci (zvoleno podle dat hry, ať je v každé vlně '
            'rozumně správných i zrádných kusů). Hodnoty potravin jsou z USDA FoodData Central, Ciqual 2025 a údajů výrobců – '
            'stejně jako ve hře Víc, nebo míň?. Ikony Fluent Emoji 3D (Microsoft, MIT). Hra nepracuje s vašimi daty, nastavení se ukládá jen v tomto prohlížeči.</p></details></div>'
            # herní plocha přes celou obrazovku
            '<div id="pn" class="pn" hidden>'
            '<canvas class="pn-c" tabindex="0" role="application" aria-roledescription="hra" aria-describedby="pn-pr" aria-label="Herní plocha. Tahem prstem nebo myší '
            'přesekněte potraviny podle pravidla. Klidný režim: klepnutí, nebo šipky nahoru a dolů a Enter. Escape hru pozastaví."></canvas>'
            f'<div class="pn-top"><button type="button" class="pn-pill pn-x" aria-label="Ukončit hru a vrátit se na stránku hry" title="Ukončit hru">{IK_X}</button>'
            '<span class="pn-pill pn-pravidlo" id="pn-pr" hidden><span class="pn-pi" aria-hidden="true"></span><span class="pn-pt"></span><span class="pn-prog"></span></span>'
            '<span class="pn-sp"></span><span class="pn-pill pn-body"><small>Body</small> <b>0</b></span>'
            '<span class="pn-pill pn-serie" hidden><small>Série</small> <b>×1</b></span>'
            '<span class="pn-pill pn-zivoty" hidden><span class="pn-srd"></span><span class="sr"></span></span>'
            '<span class="pn-pill pn-cas" hidden><b>0:20</b></span>'
            '<span class="pn-pill pn-kosik" hidden><span aria-hidden="true">🧺</span><small>V košíku</small> <b>0</b></span>'
            '<button type="button" class="pn-pill pn-bpauza" aria-label="Pozastavit">❚❚</button></div>'
            '<div class="pn-misky" hidden><button type="button" class="pn-miska l" tabindex="-1"><span class="sm" aria-hidden="true">← ▲</span><b></b><span class="pn-mk"></span></button>'
            '<button type="button" class="pn-miska p" tabindex="-1"><span class="sm" aria-hidden="true">▼ →</span><b></b><span class="pn-mk"></span></button></div>'
            '<div class="pn-banner" hidden></div><div class="pn-toast" hidden></div>'
            '<section class="pn-karta pn-pauza" hidden role="dialog" aria-modal="true" aria-labelledby="pn-ph"><div class="pn-in"><h2 id="pn-ph">Pozastaveno</h2>'
            '<div class="pn-akce"><button type="button" class="btn pn-dal">Hrát dál</button><button type="button" class="btn ghost pn-ukoncit">Ukončit a vyhodnotit</button></div></div></section>'
            '<section class="pn-karta pn-odhal" hidden role="dialog" aria-modal="true" aria-label="Odhalení kola"><div class="pn-in"></div></section>'
            '<section class="pn-karta pn-konec" hidden role="dialog" aria-modal="true" aria-label="Vyhodnocení"><div class="pn-in"></div></section>'
            '<p class="sr pn-sr" aria-live="polite"></p></div></div>'
            f'<script type="application/json" id="pn-data">{data}</script><script src="podnuz.js{v}" data-znovu></script>')


def fakta_html(hra):
    """hra = "pravda" (Pravda, nebo lež?) nebo "kviz" (Kvíz); engine web_assets/hra/fakta.js, žádná osobní data."""
    vyroky = fakta_vyroky()
    data = json.dumps(vyroky, ensure_ascii=False).replace("</", "<\\/")
    pocet = len({x["id"] for x in vyroky})
    # Kvíz: skutečné otázky se 4 odpověďmi (web_assets/hra/kviz.json, správná první, každá s ověřeným zdrojem)
    try:
        otazky = json.load(open(os.path.join(ASSETS, "hra", "kviz.json"), encoding="utf-8")) if hra == "kviz" else []
    except (OSError, ValueError):
        otazky = []
    # otázka o pravidlech jedné země (pole „zeme“: pojišťovna, screening, linky v ČR) jen uživateli z té země
    otazky = [q for q in otazky if str(q.get("zeme") or ZEME).upper() == ZEME]
    otazky = otazky if len(otazky) >= 10 else []
    q_data = json.dumps(otazky, ensure_ascii=False).replace("</", "<\\/")
    IK_X = '<svg class="kl-svg" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>'
    mod = lambda m, ik, n, s, hl="": (f'<button type="button" class="kl-mod{hl}" data-mod="{m}"><i aria-hidden="true">{ik}</i><b>{n}</b><span>{s}</span>'
                                      f'<small data-rek="{m}"></small></button>')
    if hra == "pravda":
        nazev, lead = "Pravda, nebo lež?", "Tvrzení o zdraví, jaká slýcháte kolem sebe. Platí, nebo ne? Ke každému je vysvětlení a studie, ze které vychází."
        kroky = ('<li>Na kartě je <b>tvrzení o zdraví</b>.</li><li>Myslíte, že platí? Táhněte kartu <b>nahoru</b> nebo klepněte na <b>▲ Pravda</b>. '
                 'Neplatí? <b>Dolů</b>, nebo <b>▼ Lež</b>. Na počítači šipky ↑ a ↓.</li><li>Po odpovědi uvidíte, <b>proč</b> to tak je a odkud to víme.</li>')
        plocha = ('<div class="fk-deck"><article class="fk-karta"><p class="fk-text"></p><p class="fk-ot" aria-hidden="true">Pravda, nebo lež?</p><p class="fk-stav" aria-hidden="true"></p></article></div>'
                  '<div class="fk-vol"><button type="button" class="fk-ano">▲ Pravda</button><button type="button" class="fk-ne">▼ Lež</button></div>')
    else:
        nazev, lead = "Kvíz", ("Otázky o zdraví, jídle, pohybu, spánku a prevenci – vždy čtyři odpovědi, jedna správná. Ke každé je vysvětlení a zdroj."
                               if otazky else "Čtyři tvrzení o zdraví – jedno je jiné než ostatní. Najdete, co platí a co je mýtus? Ke každé odpovědi je vysvětlení a studie.")
        kroky = ('<li>Přečtěte si <b>otázku</b>.</li><li>Klepněte na jednu ze <b>čtyř odpovědí</b> (na počítači klávesy 1–4).</li>'
                 '<li>Po odpovědi uvidíte, <b>proč</b> to tak je a odkud to víme.</li>') if otazky else ('<li>Přečtěte si otázku: hledáte, <b>co platí</b>, nebo <b>co je mýtus</b>.</li><li>Klepněte na jednu ze <b>čtyř odpovědí</b> (na počítači klávesy 1–4).</li>'
                 '<li>Po odpovědi uvidíte, <b>proč</b> to tak je a odkud to víme.</li>')
        plocha = '<p class="fk-otazka"></p><div class="fk-odp" role="group" aria-label="Odpovědi"></div>'
    return (f'{CSS_KAL}{CSS_FAKTA}<div id="fakta" class="kl" data-hra="{hra}">'
            f'<div class="kl-top"><a class="kl-pill kl-x" href="hry.html" title="Zpět ke hrám" aria-label="Odejít ze hry">{IK_X}</a>'
            f'<button type="button" class="kl-pill kl-bnav" title="Jak se hraje" aria-label="Jak se hraje">{ikona("help", "kl-svg")}</button>'
            '<span class="kl-sp"></span><span class="kl-pill kl-h1" aria-hidden="true"></span><span class="sr kl-hsr"></span></div>'
            f'<div class="fk-hra" hidden>{plocha}</div>'
            '<div class="kl-vys"><p class="kl-ver"></p><div class="fk-panel"></div>'
            '<div class="kl-akce"><button type="button" class="btn kl-dal">Další</button></div></div>'
            '<div class="kl-karta kl-uvod">'
            f'<div class="head kl-uh">{drobky("Hry", "hry.html", nazev)}</div><p class="kl-lead">{lead}</p><div class="kl-mody">'
            + mod("serie", ikona("target"), "Série", "Jedna chyba a konec.", " hl")
            + mod("kolo", ikona("list"), "10 otázek", "V klidu, bez konce po chybě.")
            + '</div><details class="kl-info"><summary>O hře a zdrojích</summary>'
            + (f'<p>{len(otazky)} otázek, každá má ověřený zdroj – doporučení WHO a odborných společností, souhrny studií nebo randomizované studie. '
               'Hra nepracuje s vašimi daty, rekord se ukládá jen v tomto prohlížeči.</p></details></div>' if otazky else
               f'<p>{pocet} tvrzení o zdraví, každé má zdroj – nejčastěji souhrn studií nebo randomizovanou studii (odkaz vede do PubMedu). '
            'Verdikt odpovídá závěru studie; u studií, které jen ukazují souvislost, to tvrzení říká („souvisí s“). '
               'Hra nepracuje s vašimi daty, rekord se ukládá jen v tomto prohlížeči.</p></details></div>')
            + '<div class="kl-karta kl-navod" hidden role="dialog" aria-modal="true" aria-labelledby="kl-nv-h"><h2 id="kl-nv-h">Jak se hraje</h2>'
            f'<ol class="kl-kroky">{kroky}</ol><button type="button" class="btn kl-nv-ok">Rozumím</button></div>'
            '<div class="kl-karta kl-opust" hidden role="alertdialog" aria-modal="true" aria-labelledby="kl-op-h" aria-describedby="kl-op-p">'
            '<h2 id="kl-op-h">Ukončit hru?</h2><p id="kl-op-p">Rozehraná hra skončí. Rekord zůstane uložený.</p>'
            '<div class="kl-op-ak"><button type="button" class="btn kl-op-dal">Hrát dál</button><button type="button" class="btn ghost kl-op-konec">Ukončit</button></div></div>'
            '<div class="kl-karta kl-konec" hidden role="dialog" aria-modal="true" aria-labelledby="kl-kh"><h2 class="kl-kh" id="kl-kh">Konec hry</h2><div class="kl-vysl"></div><div class="fk-odnes"></div>'
            '<div class="kl-ib"><button type="button" class="btn kl-znovu">Hrát znovu</button><button type="button" class="btn ghost kl-jiny">Jiný režim</button>'
            '<a class="btn ghost" href="hry.html">Další hry</a></div></div>'
            '<p class="sr kl-sr" aria-live="polite"></p></div>'
            f'<script type="application/json" id="fk-data">{data}</script>'
            + (f'<script type="application/json" id="fk-otazky">{q_data}</script>' if otazky else "")
            + f'<script src="fakta.js{_v("hra/fakta.js")}" data-znovu></script>' + JS_KL_FOKUS)


CSS_KAL = """<style>
.kl{position:relative;min-height:max(520px,calc(100dvh - 120px));border-radius:12px;overflow:hidden;overflow:clip;border:1px solid var(--line);
 background:radial-gradient(120% 80% at 50% 0%,#2b3a4a,#141b24 70%);color:#fff;-webkit-user-select:none;user-select:none;display:flex;flex-direction:column}
.kl:not(.kl-full) .kl-top{display:none}.kl:not(.kl-full) .kl-nast{top:96px;right:0}
.kl.kl-full{position:fixed;inset:0;min-height:0;border:0;border-radius:0;z-index:200}
.kl:not(.kl-full){min-height:0;background:none;border:0;border-radius:0;overflow:visible;color:var(--ink)}
.kl:not(.kl-full):has(.kl-alb:not([hidden])){min-height:max(520px,calc(100dvh - 120px))}
.kl:not(.kl-full):has(.kl-alb:not([hidden])) .kl-uvod{visibility:hidden}
.kl.kl-full{animation:klFull .3s cubic-bezier(.2,.8,.2,1)}
@keyframes klFull{from{opacity:0;transform:scale(.98)}}
.kl-top{display:flex;align-items:center;gap:8px;padding:10px 12px;padding-top:max(10px,env(safe-area-inset-top,0px))}
.kl-pill{display:inline-flex;align-items:center;justify-content:center;gap:4px;min-height:36px;background:rgba(255,255,255,.12);border:1px solid rgba(255,255,255,.18);border-radius:999px;padding:0 14px;font-size:.875rem;line-height:1;white-space:nowrap;color:#fff}
.kl-top .kl-h1{min-height:44px;min-width:0;gap:6px;padding:0 16px;overflow:hidden}
.kl-hl{font-size:.75rem;opacity:.75}.kl-h1 b{font-size:1.125rem}.kl-hz{opacity:.75;font-variant-numeric:tabular-nums}
@media (max-width:480px){.kl-top .kl-h1{padding:0 10px;gap:4px;white-space:nowrap}}@media (max-width:374px){.kl-top{gap:6px;padding-left:8px;padding-right:8px}.kl-top .kl-h1{padding:0 10px;gap:4px;white-space:nowrap}.kl-hl{display:none}}
.kl-pill b{font-size:1rem;font-variant-numeric:tabular-nums}.kl-sp{flex:1}.kl-pill:empty,.kl-pill[hidden]{display:none}
.kl-top button,.kl-top a{min-height:44px;min-width:44px;padding:0 14px;cursor:pointer;font:inherit;font-weight:600;text-decoration:none;transition:background-color .15s}
.kl-top .kl-x,.kl-top .kl-bnast,.kl-top .kl-bnav,.kl-top .kl-bhist{width:44px;padding:0;font-size:1.125rem}
.kl-top button:hover,.kl-top a:hover,.kl-top [aria-expanded="true"]{background:rgba(255,255,255,.2)}.kl-top button:active,.kl-top a:active{background:rgba(255,255,255,.28)}
/* tlačítka ve hře: text vždy na střed, jeden řádek, dotykový cíl ≥ 44 px, stavy hover / stisk */
.kl .btn{min-height:44px;justify-content:center;text-align:center;padding:0 16px;white-space:nowrap;transition:filter .15s,transform .12s}
.kl-svg{width:20px;height:20px;flex:none;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
.kl .btn:hover{filter:brightness(1.08)}.kl .btn:active{transform:scale(.97)}.kl .btn.ghost:hover{filter:none;background:var(--line)}
.kl :focus-visible{outline:2px solid #fff;outline-offset:2px}.kl-karta :focus-visible,.kl-vys :focus-visible,.kl-nast :focus-visible{outline-color:var(--ink)}
.kl-h1.kl-pop{animation:klPop .4s cubic-bezier(.2,1.6,.4,1)}
@keyframes klPop{40%{transform:scale(1.3)}}
.kl-hra,.kl-odh,.kl-ser{flex:1;display:flex;flex-direction:column;gap:12px;padding:4px 12px 12px;padding-bottom:max(12px,env(safe-area-inset-bottom,0px));max-width:560px;width:100%;margin:0 auto;min-height:0}
.kl-hra[hidden],.kl-odh[hidden],.kl-ser[hidden]{display:none}
.kl-deck{position:relative;flex:1;min-height:0;touch-action:none;outline:none}
.kl-c{position:absolute;left:0;top:0;width:100%;height:100%;border-radius:20px;overflow:hidden;background:hsl(var(--h,200) 45% 26%);box-shadow:0 10px 30px rgba(0,0,0,.35);
 transition:transform .28s cubic-bezier(.2,.8,.2,1),opacity .28s,box-shadow .2s;will-change:transform}
.kl-c.s-b{z-index:3;cursor:grab}.kl-c.tah{transition:none;cursor:grabbing}
.kl-ovl-tl .kl-c.s-b{cursor:default}
.kl-c.s-n{z-index:2;transform:translateY(14px) scale(.94);opacity:.8}
.kl-c.s-n::after{content:"";position:absolute;inset:0;background:rgba(0,0,0,.4)}
.kl-c.s-in{z-index:1;transform:translateY(50px) scale(.86);opacity:0}
.kl-ph{position:absolute;inset:0;display:grid;place-items:center;padding:72px 0 48%;font-size:clamp(4rem,14vh,7rem);
 background:radial-gradient(90% 75% at 50% 32%,hsl(var(--h,200) 75% 66%),hsl(var(--h,200) 55% 34%) 75%,hsl(var(--h,200) 50% 22%))}
.kl-ph img{width:min(60%,36vh);max-width:240px;aspect-ratio:1;object-fit:contain;filter:drop-shadow(0 14px 18px rgba(0,0,0,.35));-webkit-user-drag:none}
.kl-c.s-b .kl-ph img{animation:klIn2 .35s cubic-bezier(.2,1.4,.4,1)}
@keyframes klIn2{from{transform:scale(.7)}}
.kl-ph::after{content:"";position:absolute;inset:0;background:linear-gradient(180deg,rgba(0,0,0,0) 55%,rgba(0,0,0,.35) 100%)}
.kl-i{position:absolute;right:4px;top:4px;z-index:3;width:44px;height:44px;border:0;background:none;color:#fff;font:italic 700 1rem/1 Georgia,serif;cursor:pointer;display:none;place-items:center}
.kl-i::before{content:"";position:absolute;inset:8px;border-radius:50%;background:rgba(0,0,0,.45);border:1px solid rgba(255,255,255,.5);z-index:-1}
.kl-c.s-a .kl-i,.kl-c.s-b.odh .kl-i{display:grid}.kl-c.s-a,.kl-c.s-b.odh{cursor:pointer}
.kl-ds{position:absolute;left:50%;bottom:0;z-index:12;width:min(620px,100%);max-height:80%;overflow:auto;transform:translateX(-50%);background:var(--surface);color:var(--ink);border-radius:20px 20px 0 0;box-shadow:0 -8px 30px rgba(0,0,0,.45);padding:14px 16px;padding-bottom:max(14px,env(safe-area-inset-bottom,0px));animation:klDs .22s cubic-bezier(.2,.8,.2,1)}
.kl-ds[hidden],.kl-ds-s[hidden]{display:none}.kl-ds .kl-cmp{margin:0 0 8px}
.kl-ds-s{position:absolute;inset:0;z-index:11;background:rgba(0,0,0,.45);animation:klFade .2s}@keyframes klFade{from{opacity:0}}
.kl-ds-hl{display:flex;align-items:center;justify-content:space-between;gap:8px;margin:-4px -8px 4px 0}.kl-ds-hl h2{margin:0;font-size:1.25rem}
.kl-ds-z,.kl-alb-x{flex:none;display:grid;place-items:center;width:44px;height:44px;padding:0;border-radius:8px;border:0;background:none;color:var(--ink-2);cursor:pointer}
.kl-ds-z:hover,.kl-alb-x:hover{background:var(--surface-2);color:var(--ink)}
@keyframes klDs{from{transform:translate(-50%,40%);opacity:0}}
/* mimo hru (album z úvodu): okno uprostřed jako album, ne u spodního okraje stránky */
.kl:not(.kl-full) .kl-ds{top:50%;bottom:auto;transform:translate(-50%,-50%);width:min(560px,calc(100% - 24px));max-height:calc(100% - 24px);border-radius:16px;animation:klIn .22s cubic-bezier(.2,.8,.2,1)}.kl:not(.kl-full) .kl-ds-s{border-radius:16px}
/* velká karta: sloupec na střed – menší obrázek, pod ním název a porce (to hlavní), pod tím ? / kcal */
.kl-inf{position:absolute;left:0;right:0;top:53%;padding:0 16px;z-index:1;display:flex;flex-direction:column;align-items:center;text-align:center;gap:12px}
.kl-tx{min-width:0;max-width:100%}
.kl-n{margin:0;font-size:1.5rem;font-weight:700;line-height:1.2;text-shadow:0 1px 3px rgba(0,0,0,.5)}
/* názvy potravin malým písmenem (angrešt, ne Angrešt) – jen zobrazení, data i překlady zůstávají */
.kl-n::first-letter,.kl-s-tx b::first-letter,.kl-ak b::first-letter,.kl-det-h b::first-letter{text-transform:lowercase}
.kl-n.kl-zn::first-letter,.kl-s-tx b.kl-zn::first-letter,.kl-ak.kl-zn b::first-letter,.kl-det-h b.kl-zn::first-letter{text-transform:none}   /* značky („Monster Energy“) */
.kl-p{margin:2px 0 0;font-size:1rem;color:rgba(255,255,255,.9)}
/* telefon na výšku: hlavní je text (hlavně porce – podle ní se rozhoduje), obrázek jen pomáhá poznat potravinu */
@media (orientation:portrait){/* obrázek stojí vždy nad textem: spodní hrana kousek nad polovinou karty, výška podle volného místa pod štítkem – nepřekryje se */
 .kl-c:not(.s-a):not(.s-g) .kl-ph img{position:absolute;left:0;right:0;margin:0 auto;bottom:calc(50% - 16px);width:auto;height:min(24vh,calc(50% - 100px));max-width:50%}
 .kl-c:not(.s-a):not(.s-g) .kl-inf{top:calc(50% + 40px);gap:24px}
 .kl-c:not(.s-a):not(.s-g) .kl-n{font-size:1.75rem}.kl-c:not(.s-a):not(.s-g) .kl-p{margin-top:4px;font-size:1.25rem;font-weight:600;color:#fff;text-shadow:0 1px 3px rgba(0,0,0,.5)}}
/* ? (po odhalení číslo) a kcal vedle sebe, dvojice na střed */
.kl-num{flex:none;display:flex;justify-content:center;align-items:baseline;line-height:1}
/* otázka patří k hádané kartě: „víc, nebo míň než 66?“ pod otazníkem */
.kl-ot{display:none;margin:-16px 0 0;font-size:1rem;font-weight:600;color:rgba(255,255,255,.92);text-shadow:0 1px 3px rgba(0,0,0,.5)}.kl-c.s-b:not(.odh) .kl-ot{display:block}
.kl-kc{display:block;font-size:4.5rem;font-weight:800;font-variant-numeric:tabular-nums;color:#ffd166;text-shadow:0 2px 8px rgba(0,0,0,.5)}
.kl-kj{margin-left:6px;font-size:1.25rem;font-weight:600;color:rgba(255,255,255,.85)}
.kl-c.skryto .kl-kc{color:#fff}.kl-c.odh .kl-num{display:none}
.kl-pr{display:none;margin:0 0 2px;font-size:.75rem;font-weight:600;color:rgba(255,255,255,.85)}
.kl-big{display:none;flex-direction:column;align-items:center;text-align:center;
 padding:8px 20px;border-radius:20px;background:rgba(0,0,0,.4)}
.kl-c.odh .kl-big{display:flex;animation:klNum .35s cubic-bezier(.2,1.5,.4,1)}
@keyframes klNum{from{transform:scale(.6);opacity:0}}
.kl-big b{font-size:4.5rem;line-height:1;font-weight:800;color:#ffd166;font-variant-numeric:tabular-nums}.kl-big span{font-size:1.25rem;font-weight:600;margin-left:6px}
.kl-bn{margin:0;display:flex;justify-content:center;align-items:baseline}
.kl-big em{font-style:normal;font-weight:700;font-size:1.25rem;margin-top:2px}.kl-c.ok .kl-big em{color:#7ee8a2}.kl-big-i{display:none;margin-top:4px;font-size:.75rem;opacity:.85}.kl-c.aut .kl-big-i{display:block}
.kl-deck:focus-visible{outline:none}
.kl-st{position:absolute;left:50%;top:40%;z-index:2;padding:6px 16px;border:4px solid;border-radius:12px;font-size:2rem;font-weight:800;letter-spacing:.04em;opacity:0;pointer-events:none;
 transform:translate(-50%,-50%) rotate(-10deg);background:rgba(0,0,0,.25)}
.kl-st-v{color:#5ee08a;border-color:#5ee08a}.kl-st-m{color:#7cc4ff;border-color:#7cc4ff;transform:translate(-50%,-50%) rotate(10deg)}
.kl-st-v.plac{animation:klPlacV .22s ease-out}.kl-st-m.plac{animation:klPlacM .22s ease-out}
@keyframes klPlacV{from{transform:translate(-50%,-50%) rotate(-10deg) scale(1.35)}}@keyframes klPlacM{from{transform:translate(-50%,-50%) rotate(10deg) scale(1.35)}}
.kl-ovl-tah .kl-vol{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap}
/* panel s výsledkem nesmí zakrýt název a porci: obsah odhalené karty vyjede nad něj (--pres spočítá JS) */
.kl-res .kl-c.s-b .kl-inf,.kl-res .kl-c.s-b .kl-ph{transition:translate .25s cubic-bezier(.2,.8,.2,1)}
.kl-res .kl-c.s-b .kl-inf{translate:0 calc(var(--pres,0px)*-1)}.kl-res .kl-c.s-b .kl-ph{translate:0 calc(var(--pres,0px)*-1)}
.kl-c.ok{box-shadow:0 0 0 4px #3ccf6e,0 10px 30px rgba(0,0,0,.35)}.kl-c.ne{box-shadow:0 0 0 4px #ff6b6b,0 10px 30px rgba(0,0,0,.35);animation:klShake .4s}
@keyframes klShake{20%{transform:translateX(-10px)}40%{transform:translateX(9px)}60%{transform:translateX(-6px)}80%{transform:translateX(3px)}}
/* štítek se známou porcí (na výšku): malá karta v rohu */
@media (orientation:portrait),(max-width:599px){
 .kl-c.s-a,.kl-c.s-g{top:12px;left:12px;width:min(calc(100% - 24px),440px);height:92px;z-index:5;border-radius:14px;transform:rotate(-2deg);box-shadow:0 8px 22px rgba(0,0,0,.5);outline:2px solid rgba(255,255,255,.85)}
 .kl-c.s-g{z-index:6;transform:translate(-140%,-60%) rotate(-30deg);opacity:0;pointer-events:none}
 .kl-c.s-a .kl-ph,.kl-c.s-g .kl-ph{right:auto;width:84px;padding:0}.kl-c.s-a .kl-ph::after,.kl-c.s-g .kl-ph::after{display:none}
 .kl-c.s-a .kl-ph img,.kl-c.s-g .kl-ph img{position:static;margin:0;height:auto;max-width:none;width:64px;animation:none}
 .kl-c.s-a .kl-inf,.kl-c.s-g .kl-inf{left:84px;top:0;bottom:0;padding:6px 16px 6px 14px;flex-direction:row;align-items:center;text-align:left}
 .kl-c.s-a .kl-tx,.kl-c.s-g .kl-tx{flex:1}.kl-c.s-a .kl-num,.kl-c.s-g .kl-num{display:block;text-align:right}.kl-c.s-a .kl-kj,.kl-c.s-g .kl-kj{margin:0;font-size:.75rem;font-weight:400}
 .kl-c.s-a .kl-i{left:40px;right:auto;top:48px;font-size:.875rem}.kl-c.s-a .kl-i::before{inset:10px}
 .kl-c.s-a .kl-n,.kl-c.s-g .kl-n{font-size:1rem}.kl-c.s-a .kl-p,.kl-c.s-g .kl-p{font-size:.75rem}.kl-c.s-a .kl-kc,.kl-c.s-g .kl-kc{font-size:2rem}
 }
.kl-c.s-a .kl-st,.kl-c.s-a .kl-big,.kl-c.s-g .kl-big{display:none}
.kl-vs{display:none}
/* na šířku (PC, telefon naležato): dvě stejné karty vedle sebe */
@media (orientation:landscape) and (min-width:600px){
 .kl-hra{max-width:980px}
 .kl-c.s-a,.kl-c.s-g{width:calc(50% - 26px);z-index:3}
 .kl-c.s-g{z-index:4;transform:translate(-30%,-120%) rotate(-20deg);opacity:0;pointer-events:none}
 .kl-c.s-b,.kl-c.s-n,.kl-c.s-in{left:calc(50% + 26px);width:calc(50% - 26px)}
 .kl-c .kl-ph img{position:absolute;left:0;right:0;margin:0 auto;bottom:calc(50% + 40px);width:auto;height:min(26vh,calc(50% - 64px));max-height:200px;max-width:60%}.kl-c .kl-inf{top:calc(50% - 16px);gap:24px}

 .kl-vs{display:grid;place-items:center;position:absolute;left:50%;top:50%;z-index:7;transform:translate(-50%,-50%);width:44px;height:44px;border-radius:50%;background:#fff;color:#1b2430;font-weight:800;font-size:.875rem;box-shadow:0 4px 14px rgba(0,0,0,.35)}
 .kl-res .kl-c.s-a .kl-inf,.kl-res .kl-c.s-a .kl-ph{transition:translate .25s cubic-bezier(.2,.8,.2,1)}
 .kl-res .kl-c.s-a .kl-inf{translate:0 calc(var(--pres,0px)*-1)}.kl-res .kl-c.s-a .kl-ph{translate:0 calc(var(--pres,0px)*-1)}
 .kl-res .kl-vs{opacity:0}
 /* tlačítka patří k hádané kartě: leží uvnitř pravé karty dole (obě karty mají stejný obrys) */
 .kl-hra:not([hidden]){display:grid;grid-template-rows:minmax(0,1fr) auto}
 .kl-deck{grid-area:1/1}
 .kl-vol{grid-area:1/1;align-self:end;justify-self:end;position:relative;z-index:8;width:calc(50% - 26px - 32px);margin:0 16px 16px 0;transition:opacity .2s}
 .kl-vol button{box-shadow:0 2px 8px rgba(0,0,0,.3)}
 .kl-res .kl-vol{opacity:0;pointer-events:none}
}
/* telefon naležato: karta je nízká – obrázek vlevo, text na střed vpravo */
@media (orientation:landscape) and (max-height:520px){.kl-vys{max-height:62%}.kl-c .kl-ph{padding:0 56% 0 0}.kl-c .kl-ph img{position:static;margin:0;height:auto;width:min(80%,34vh);max-width:none;max-height:none}
 .kl-c .kl-ph::after{background:linear-gradient(90deg,rgba(0,0,0,0) 40%,rgba(0,0,0,.35))}
 .kl-c .kl-inf{top:0;bottom:0;left:40%;padding:8px 44px;justify-content:center;gap:6px}.kl-n{font-size:1.25rem}.kl-big b{font-size:2.5rem}.kl-tip{display:none}}
/* telefon naležato: na velké číslo nad panelem není místo – výsledek se ukáže jako na levé kartě (číslo vpravo dole + poměr) */
@media (orientation:landscape) and (max-height:520px){
 .kl-res .kl-c .kl-ph,.kl-res .kl-c .kl-big,.kl-res .kl-c .kl-inf{translate:none!important}.kl-res .kl-c .kl-inf{justify-content:flex-start}
 .kl-c .kl-num{display:block;text-align:center}.kl-c .kl-kj{margin:0;font-size:.75rem;font-weight:400}.kl-c .kl-ot{margin:0;font-size:.75rem}
 .kl-res .kl-c.s-b.odh .kl-big{display:none}.kl-res .kl-c.odh .kl-num{display:block}
 .kl-bezc.kl-res .kl-c.s-b.odh .kl-big{display:flex;translate:none;flex-direction:row;align-items:baseline;gap:8px;padding:4px 12px;border-radius:12px}
 .kl-bezc.kl-res .kl-c.s-b.odh .kl-big b{font-size:1.5rem}.kl-bezc.kl-res .kl-c.s-b.odh .kl-big em{font-size:1rem}
 .kl-res .kl-c.s-b .kl-num::before{content:attr(data-pom);display:block;margin-bottom:4px;font-size:.875rem;font-weight:700;color:#fff}.kl-res .kl-c.s-b.ok .kl-num::before{color:#7ee8a2}
 .kl-res .kl-s-ik,.kl-res .kl-s-h{display:none}
 .kl-vol{margin:0 12px 12px 0;width:calc(50% - 26px - 24px);gap:8px}.kl-hra .kl-vol .kl-vic,.kl-hra .kl-vol .kl-min{min-height:48px;font-size:1rem}
 .kl-c.s-b .kl-inf,.kl-c.s-n .kl-inf{bottom:60px}.kl-res .kl-c.s-b .kl-inf{bottom:0}}
.kl-tut{position:absolute;left:50%;top:50%;z-index:8;transform:translate(-50%,-50%);width:min(86%,340px);padding:14px 16px;border-radius:16px;background:rgba(10,14,20,.82);text-align:center;pointer-events:none}
.kl-tut p{margin:8px 0 0;font-size:1rem;line-height:1.4;text-wrap:balance}.kl-tut-h{display:block;font-size:2.5rem;line-height:1;margin:12px 0}
@media (orientation:landscape) and (min-width:600px){.kl-tut{left:calc(75% + 13px);width:min(40%,340px)}}
.kl-tut-tah .kl-tut-h{animation:klRuka 1.8s ease-in-out infinite}
@keyframes klRuka{0%,100%{transform:translateY(0)}25%{transform:translateY(-12px)}75%{transform:translateY(12px)}}
/* ukázka tahu na první kartě: karta sama povyjede nahoru (razítko VÍC) a dolů (MÍŇ), dokud hráč poprvé neodpoví;
   translate/rotate (ne transform) – skládá se s rozložením balíčku a tahem prstem */
.kl-c.kl-ukaz{animation:klUkaz 9s ease-in-out .6s 2}
@keyframes klUkaz{0%,19%,23%,42%,100%{translate:0 0;rotate:0deg}10%{translate:0 -26px;rotate:-1.5deg}32%{translate:0 26px;rotate:1.5deg}}
.kl-c.kl-ukaz .kl-st-v{animation:klUkazV 9s ease-in-out .6s 2}.kl-c.kl-ukaz .kl-st-m{animation:klUkazM 9s ease-in-out .6s 2}
@keyframes klUkazV{0%,2%,18%,100%{opacity:0}10%{opacity:.8}}@keyframes klUkazM{0%,24%,40%,100%{opacity:0}32%{opacity:.8}}
@media (prefers-reduced-motion:reduce){.kl-c.kl-ukaz,.kl-c.kl-ukaz .kl-st{animation:none}}
.kl-vol{display:grid;grid-template-columns:1fr 1fr;gap:10px}
.kl-vol button{display:flex;align-items:center;justify-content:center;gap:8px;min-height:56px;padding:0 12px;border-radius:16px;border:0;font:inherit;font-weight:700;font-size:1.25rem;line-height:1;white-space:nowrap;cursor:pointer;color:#10201a;transition:transform .12s,filter .15s,opacity .15s}
.kl-vol button:hover:not(:disabled){filter:brightness(1.07)}.kl-vol button:active:not(:disabled){transform:scale(.96)}.kl-ovl-tl .kl-vol button{min-height:80px;font-size:1.5rem}
.kl-vic{background:#5ee08a}.kl-min{background:#7cc4ff}
.kl-vol button:disabled{opacity:.4;cursor:default}
.kl-tip{margin:0;text-align:center;font-size:.75rem;color:rgba(255,255,255,.75)}.kl-tip:empty{display:none}
.kl-konf{position:absolute;z-index:8;width:10px;height:14px;border-radius:2px;pointer-events:none;animation:klKonf .9s cubic-bezier(.2,.7,.3,1) forwards}
@keyframes klKonf{to{transform:translate(var(--dx),var(--dy)) rotate(var(--r));opacity:0}}
/* panel s výsledkem: kompaktní, podrobnosti pod „Proč?“ */
.kl-vys{position:absolute;left:50%;bottom:0;z-index:9;width:min(620px,100%);max-height:70%;overflow:auto;transform:translate(-50%,110%);transition:transform .25s cubic-bezier(.2,.8,.2,1);
 background:var(--surface);color:var(--ink);border-radius:20px 20px 0 0;box-shadow:0 -8px 30px rgba(0,0,0,.35);padding:16px 16px 12px;padding-bottom:max(12px,env(safe-area-inset-bottom,0px));visibility:hidden}
.kl-vys.on{transform:translate(-50%,0);visibility:visible}
.kl-vys p{margin:0}.kl-ver{font-weight:700;font-size:1rem;line-height:1.35}.kl-cmp{margin-top:4px!important;font-size:.875rem;line-height:1.45;color:var(--ink)}
.kl-vys.ok .kl-ver{color:var(--ok)}.kl-vys.ne .kl-ver{color:var(--bad)}
/* akce: odkaz „Proč?“ vlevo (zarovnaný s textem), hlavní „Další“ vpravo – v dosahu palce */
.kl-akce{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-top:8px}
.kl-proc-b{display:inline-flex;align-items:center;gap:6px;min-height:44px;margin-left:-8px;padding:0 8px;border:0;border-radius:8px;background:none;color:var(--accent);font:inherit;font-size:.875rem;font-weight:600;cursor:pointer;white-space:nowrap}
.kl-proc-b:hover{background:var(--accent-soft)}
.kl-proc-b::after{content:"";width:7px;height:7px;border-right:2px solid currentColor;border-bottom:2px solid currentColor;transform:rotate(-45deg)}
.kl-vys .kl-dal{min-width:128px;min-height:48px;font-size:1rem;border-radius:12px}
.kl-detw{display:none}
.kl-det{padding:12px 0 8px;border-top:1px solid var(--line);font-size:.875rem;line-height:1.45}.kl-det p{margin:0 0 4px}
.kl-nz{white-space:nowrap}.kl-det-h{display:flex;align-items:baseline;justify-content:space-between;gap:12px;margin:0 0 2px!important;font-size:1rem}
.kl-det-h span{flex:none;font-weight:700;font-variant-numeric:tabular-nums}.kl-det-p{color:var(--ink-2)}
.kl-pruh-h{margin:8px 0 0!important;font-size:.75rem;font-weight:600;color:var(--ink-2)}.kl-pruh{display:flex;height:12px;border-radius:6px;overflow:hidden;margin:4px 0}.kl-leg span{white-space:nowrap}.kl-pruh i{display:block;height:100%}
.kl-leg{display:flex;flex-wrap:wrap;gap:4px 12px;font-size:.75rem;color:var(--ink-2)}.kl-leg i{display:inline-block;width:10px;height:10px;border-radius:2px;margin-right:4px;vertical-align:-1px}
.kl-mak{font-size:.75rem;color:var(--ink-2)}
.kl-cas{height:4px;border-radius:2px;background:var(--line);overflow:hidden;margin:8px 0 0}.kl-cas i{display:block;height:100%;background:var(--accent);transform-origin:left;transform:scaleX(0)}
.kl-vys.auto .kl-cas i{animation:klCas var(--t,1.8s) linear forwards}
@keyframes klCas{from{transform:scaleX(1)}to{transform:scaleX(0)}}
.kl-vys:not(.auto) .kl-cas{display:none}
/* Odhadni číslo */
.kl-o-k{position:relative;flex:1;min-height:180px;border-radius:20px;overflow:hidden;background:hsl(var(--h,200) 45% 26%);box-shadow:0 10px 30px rgba(0,0,0,.35)}
.kl-o-k .kl-ph img{position:absolute;left:0;right:0;margin:0 auto;bottom:calc(50% - 24px);width:auto;height:min(22vh,calc(50% - 40px));max-height:200px;max-width:50%}.kl-o-k .kl-inf{top:calc(50% + 48px)}
.kl-o-k .kl-n{font-size:1.75rem}.kl-o-k .kl-p{margin-top:4px;font-size:1.25rem;font-weight:600;color:#fff;text-shadow:0 1px 3px rgba(0,0,0,.5)}
.kl-o-ov{display:flex;align-items:baseline;justify-content:center;gap:6px}.kl-o-v{font-size:2.5rem;font-weight:800;font-variant-numeric:tabular-nums;color:#ffd166}
.kl-o-r{width:100%;height:44px;accent-color:#ffd166}
.kl-o-stopa{position:relative;height:28px;margin:-4px 8px 0}.kl-o-stopa[hidden]{display:none}
.kl-o-g,.kl-o-k2{position:absolute;top:0;transform:translateX(-50%);font-size:.75rem;white-space:nowrap}
.kl-o-g::before,.kl-o-k2::before{content:"";display:block;width:2px;height:10px;margin:0 auto 2px;background:currentColor}
.kl-o-k2::before{translate:var(--tk,0px) 0}
.kl-o-g{display:none}.kl-o-k2{color:#ffd166;font-weight:700}   /* tip ukazuje sám jezdec posuvníku */
.kl-o-tip,.kl-s-ok{display:flex;align-items:center;justify-content:center;flex:none;min-height:52px;border-radius:16px;border:0;font:inherit;font-weight:700;font-size:1.25rem;line-height:1;background:#ffd166;color:#2a1d00;cursor:pointer;transition:transform .12s,filter .15s}
.kl-o-tip:hover:not(:disabled),.kl-s-ok:hover:not(:disabled){filter:brightness(1.06)}.kl-o-tip:active:not(:disabled),.kl-s-ok:active:not(:disabled){transform:scale(.97)}
.kl-o-tip:disabled,.kl-s-ok:disabled{background:rgba(255,255,255,.1);color:rgba(255,255,255,.55);cursor:default}
/* po vyhodnocení (Odhad, Seřaď) uvolní obsah místo pro panel – posuvník se skutečností i karty zůstanou vidět */
.kl-res .kl-odh,.kl-res .kl-ser{padding-bottom:calc(var(--vysH,0px) + 8px)}.kl-res .kl-o-tip,.kl-res .kl-s-ok{display:none}.kl-res.kl-bezpos .kl-ser{padding-bottom:max(12px,env(safe-area-inset-bottom,0px))}.kl-res.kl-bezpos .kl-s-ok{display:flex;visibility:hidden}
/* Seřaď 4 */
.kl-s-h{margin:0;text-align:center;font-size:1rem;text-wrap:balance}
.kl-s-g{flex:1;display:grid;grid-template-columns:1fr 1fr;grid-auto-rows:1fr;gap:10px;min-height:0}
.kl-s{position:relative;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:4px;padding:10px;border-radius:16px;border:3px solid transparent;cursor:pointer;color:#fff;font:inherit;text-align:center;overflow:hidden;
 background:radial-gradient(90% 75% at 50% 30%,hsl(var(--h,200) 62% 52%),hsl(var(--h,200) 50% 26%));min-height:44px;text-shadow:0 1px 3px rgba(0,0,0,.45);transition:transform .12s,border-color .15s}
.kl-s:active{transform:scale(.97)}
.kl-s-ik img{width:min(72px,12vh);aspect-ratio:1;object-fit:contain;filter:drop-shadow(0 6px 8px rgba(0,0,0,.3))}
.kl-s-ik{margin-top:auto}.kl-s-tx{margin-bottom:auto}.kl-ser .kl-s-k{padding:6px 14px;border-radius:12px}.kl-ser .kl-s-k b{font-size:1.5rem;line-height:1.15}.kl-ser .kl-s-k{min-height:40px;justify-content:center}.kl-ser .kl-s-k:empty{display:flex;visibility:hidden}@media (orientation:portrait){.kl-ser .kl-s-k{margin-bottom:24px}}.kl-s-tx b{display:block;font-size:1rem;line-height:1.25}.kl-s-tx small{font-size:.75rem;opacity:.92}
.kl-s-c{position:absolute;left:8px;top:8px;width:32px;height:32px;border-radius:50%;display:grid;place-items:center;font-weight:800;font-size:1rem;text-shadow:none}
.kl-s.vyb{border-color:#ffd166}.kl-s.vyb .kl-s-c{background:#ffd166;color:#2a1d00}
.kl-s.ok{border-color:#3ccf6e}.kl-s.ne{border-color:#ff6b6b}
.kl-s-z svg{width:18px;height:18px;fill:none;stroke:currentColor;stroke-width:2.5;stroke-linecap:round;stroke-linejoin:round}.kl-s-z{position:absolute;left:46px;top:8px;width:32px;height:32px;border-radius:50%;display:grid;place-items:center;text-shadow:none}.kl-s.ok .kl-s-z{background:#3ccf6e;color:#06210f}.kl-s.ne .kl-s-z{background:#ff6b6b;color:#2a0606}.kl-cmp:empty{display:none}.kl-s-k{display:flex;flex-direction:column;align-items:center;gap:2px;margin-top:2px;padding:4px 10px;border-radius:10px;background:rgba(0,0,0,.45);text-shadow:none}.kl-s-k:empty{display:none}
.kl-s-k b{font-weight:800;color:#ffd166;font-size:1rem;font-variant-numeric:tabular-nums}.kl-s-k small{font-size:.75rem;font-weight:600}
/* Seřaď 4 – vyhodnocení jako stupnice: karty přeskládané do správného pořadí (na výšku řádky, na šířku sloupce),
   vlevo nahoře správné místo (neutrální kolečko – žlutá zůstává jen hodnotám), vpravo ✓, nebo ✕ + „Váš tip: N.“; chybná karta čárkovaně */
.kl-s-vys .kl-s{cursor:default}.kl-s-vys .kl-s:active{transform:none}
.kl-s-vys .kl-s.ne{border-style:dashed}
.kl-s-vys .kl-s-c{background:rgba(0,0,0,.4);color:#fff;box-shadow:inset 0 0 0 2px rgba(255,255,255,.55)}
.kl-s-vys .kl-s-z{left:auto;right:8px;width:auto;min-width:32px;gap:6px;display:flex;align-items:center;padding:0;border-radius:999px;background:none!important}
.kl-s-z i{width:28px;height:28px;border-radius:50%;display:grid;place-items:center;flex:none}.kl-s.ok .kl-s-z i{background:#3ccf6e;color:#06210f}.kl-s.ne .kl-s-z i{background:#ff6b6b;color:#2a0606}
.kl-s-vys .kl-s.ne .kl-s-z{padding:2px 10px 2px 2px;background:rgba(0,0,0,.62)!important;box-shadow:inset 0 0 0 2px #ff6b6b;color:#fff;font-size:.8125rem;font-weight:700;white-space:nowrap}
.kl-s-bar{display:block;align-self:stretch;height:8px;border-radius:4px;background:rgba(0,0,0,.3);overflow:hidden}
.kl-s-bar i{display:block;height:100%;width:calc(var(--v) * 100%);min-width:4px;border-radius:4px;background:#ffd166;transform-origin:left;animation:klBar .6s .35s cubic-bezier(.2,.8,.2,1) both}
@keyframes klBar{from{transform:scaleX(0)}}@keyframes klBarV{from{transform:scaleY(0)}}
.kl-odnes{display:block;margin-top:6px;padding:6px 10px;border-radius:8px;border-left:3px solid var(--accent);background:var(--surface-2)}
@media (orientation:portrait),(max-width:599px){
 .kl-s-g.kl-s-vys{grid-template-columns:1fr;grid-auto-rows:minmax(0,1fr);gap:8px}
 .kl-s-vys .kl-s{display:grid;grid-template-columns:32px 48px minmax(0,1fr) auto;grid-template-areas:"c ik tx z" "c ik bar k";align-items:center;column-gap:10px;row-gap:4px;padding:6px 10px;text-align:left}
 .kl-s-vys .kl-s-c{position:static;grid-area:c}.kl-s-vys .kl-s-z{position:static;grid-area:z;justify-self:end}
 .kl-s-vys .kl-s-ik{grid-area:ik;margin:0}.kl-s-vys .kl-s-ik img{width:min(48px,8vh)}
 .kl-s-vys .kl-s-tx{grid-area:tx;margin:0;align-self:center}
 .kl-ser .kl-s-vys .kl-s-k{grid-area:k;flex-direction:row;align-items:baseline;gap:3px;margin:0;min-height:0;padding:2px 8px;justify-self:end}
 .kl-ser .kl-s-vys .kl-s-k b{font-size:1.125rem}.kl-ser .kl-s-vys .kl-s-k:empty{display:none}
 .kl-s-vys .kl-s-bar{grid-area:bar}
}
@media (orientation:portrait) and (max-height:720px){   /* malé telefony: stupnice bez porce a pokynu, menší obrázek */
 .kl-res .kl-s-h{display:none}.kl-s-vys .kl-s-tx small{display:none}.kl-s-vys .kl-s{padding:4px 8px;column-gap:8px}
 .kl-s-vys .kl-s-ik img{width:36px}.kl-s-vys .kl-s-tx b{font-size:.875rem}.kl-s-g.kl-s-vys{gap:6px}
}
@media (orientation:landscape) and (min-width:600px){
 .kl-ser{max-width:980px}.kl-s-g{grid-template-columns:repeat(4,1fr);grid-auto-rows:auto;align-content:center}.kl-s{min-height:min(240px,100%);padding:40px 8px 10px}
 .kl-s-vys .kl-s-z{top:8px}.kl-ser .kl-s-vys .kl-s-k{margin-bottom:6px;flex-direction:row;align-items:baseline;gap:3px}
 .kl-s-vys .kl-s-bar{align-self:center;width:44px;height:min(110px,14vh);background:none;display:flex;align-items:flex-end;border-radius:0;overflow:visible;border-bottom:2px solid rgba(255,255,255,.35)}
 .kl-s-vys .kl-s-bar i{width:100%;height:calc(var(--v) * 100%);min-height:4px;border-radius:6px 6px 0 0;transform-origin:bottom;animation-name:klBarV}
 .kl-odh{max-width:980px;display:grid;grid-template-columns:minmax(0,1.15fr) minmax(0,1fr);grid-template-rows:1fr auto auto auto auto 1fr;column-gap:24px;row-gap:8px}
 .kl-odh>*{grid-column:2}.kl-o-k{grid-column:1;grid-row:1/-1;min-height:0}.kl-o-ov{grid-row:2}.kl-o-r{grid-row:3}.kl-o-stopa{grid-row:4}.kl-o-tip{grid-row:5}}
/* karty: úvod, konec, album, nastavení */
.kl-karta{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);width:min(560px,calc(100% - 24px));max-height:calc(100% - 24px);overflow:auto;
 padding:18px 20px;border-radius:16px;background:var(--surface);color:var(--ink);border:1px solid var(--line);box-shadow:0 8px 30px rgba(0,0,0,.4);z-index:10}
.kl-karta:not([hidden]){animation:klIn .25s cubic-bezier(.2,.8,.2,1)}
@keyframes klIn{from{opacity:0;transform:translate(-50%,-47%) scale(.97)}}
.kl-karta.kl-uvod{position:static;transform:none;width:auto;max-width:none;max-height:none;overflow:visible;padding:0;background:none;border:0;box-shadow:none;border-radius:0}
.kl-karta.kl-uvod:not([hidden]){animation:none}
.kl-zpet{display:inline-flex;align-items:center;gap:4px;min-height:44px;margin:-14px 0 -6px -6px;padding:0 6px;color:var(--ink-2);text-decoration:none;font-size:.875rem;font-weight:600}.kl-zpet:hover{color:var(--accent)}
.kl-uh{align-items:center;flex-wrap:nowrap}
.kl-ikb{flex:none;width:44px;height:44px;padding:0;border-radius:8px;border:1px solid var(--line);background:var(--surface);color:var(--ink-2);cursor:pointer;display:grid;place-items:center}.kl-ikb:hover{background:var(--surface-2);color:var(--ink)}
.kl-ikb[aria-expanded="true"]{background:var(--accent-soft);color:var(--accent);border-color:var(--accent)}
.kl-uvod .kl-lead{margin:4px 0 12px;color:var(--ink-2)}
.kl-mira{display:flex;flex-wrap:wrap;gap:6px;margin:0 0 16px}
.kl-uvod .kl-klid{margin:8px 0 4px;padding:10px 12px;border-radius:8px;background:var(--surface-2);color:var(--ink-2);font-size:.875rem;line-height:1.45}
.kl-mod:disabled{cursor:default;opacity:.6;box-shadow:none;transform:none}.kl-mod:disabled::after{display:none}
.kl-dava{margin:0 0 6px;font-size:.875rem}.kl-pozor{margin:0 0 8px;padding:8px 12px;border-radius:8px;background:var(--mild-soft);font-size:.875rem}.kl-pozor a{color:inherit}.kl-radost{display:block;margin-top:4px;color:var(--ink-2)}.kl-dava b{font-weight:600}.kl-dava .kl-nz{white-space:normal}
/* štítek „ultrazpracované“ (NOVA 4) – nenápadný, jen informace; vysvětlení po rozbalení (funguje i dotykem) */
.kl-upf{display:inline-block;padding:0 8px;border-radius:99px;border:1px solid var(--line);background:var(--surface-2);color:var(--ink-2);font-size:.75rem;font-weight:600;line-height:1.6;white-space:nowrap}
.kl-upf-d{margin:4px 0 6px;font-size:.8125rem;color:var(--ink-2);text-align:left}
.kl-upf-d summary{display:inline-flex;align-items:center;flex-wrap:wrap;gap:4px 6px;min-height:32px;cursor:pointer;list-style:none;border-radius:8px}
.kl-upf-d summary::-webkit-details-marker{display:none}
.kl-upf-d summary:focus-visible{outline:2px solid var(--ink);outline-offset:2px}
.kl-upf-d p{margin:4px 0 0!important;line-height:1.45}.kl-upf-d a{color:var(--accent)}
@media (pointer:coarse){.kl-upf-d summary{min-height:44px}}
.kl-bezc .kl-num,.kl-bezc .kl-bn span{display:none!important}.kl-bezc .kl-big b{font-size:3.5rem}
.kl-pomoc{margin-top:8px;font-size:.875rem;color:var(--ink-2)}.kl-pomoc a{white-space:nowrap}
.kl-karta h2{margin:0 0 8px}.kl-karta h3{font-size:1rem;margin:12px 0 6px}.kl-karta p{margin:0 0 10px}
/* akce na konci: hlavní tlačítko přes celou šířku, dvě vedlejší pod ním stejně široké; drží se dole i při posouvání */
.kl-ib{position:sticky;bottom:-18px;display:grid;grid-template-columns:1fr 1fr;gap:8px;margin:16px -20px -18px;padding:12px 20px 18px;background:var(--surface)}
.kl-ib .btn{width:100%;min-height:48px;font-size:1rem}.kl-ib .kl-znovu{grid-column:1/-1}
.kl-mody{display:grid;grid-template-columns:1fr;gap:8px;margin:0 0 8px}
.kl:not(.kl-full) .kl-hra,.kl:not(.kl-full) .kl-odh,.kl:not(.kl-full) .kl-ser{display:none}
.kl-mod,.kl-radek{display:grid;grid-template-columns:44px 1fr 24px;grid-template-areas:"i b ch" "i s ch" "i r ch";align-items:center;column-gap:14px;row-gap:0;
 padding:12px 12px 12px 14px;border-radius:12px;border:1px solid var(--line);background:var(--surface);color:var(--ink);box-shadow:var(--shadow);font:inherit;text-align:left;cursor:pointer;min-height:72px;transition:box-shadow .15s,transform .15s}
.kl-mod:hover,.kl-radek:hover{box-shadow:var(--shadow8);border-color:color-mix(in srgb,var(--accent) 45%,var(--line))}
.kl-mod:active,.kl-radek:active{transform:scale(.985)}
.kl-mod i,.kl-radek i{grid-area:i;align-self:center;width:44px;height:44px;border-radius:12px;display:grid;place-items:center;background:var(--accent-soft);font-style:normal;font-size:1.5rem;line-height:1}
.kl-mod b{grid-area:b;font-size:1rem;line-height:1.3}
.kl-mod span{grid-area:s;font-size:.875rem;color:var(--ink-2);line-height:1.35}
.kl-mod small{grid-area:r;font-size:.75rem;font-weight:600;color:color-mix(in srgb,var(--accent) 85%,var(--ink));margin-top:2px}
.kl-mod small:empty{display:none}
/* Denní výzva: první řádek přes celou šířku, štítek stavu (text i tvar), tečky 7 dní (dnešek čárkovaně), řada jen když trvá */
.kl-mody-dn{grid-template-columns:1fr!important}
.kl-mod-dn{border-color:color-mix(in srgb,var(--accent) 35%,var(--line));background:var(--accent-soft)}.kl-mod i .ico,.kl-radek i .ico{width:24px;height:24px;color:var(--accent)}
.kl-mod-dn small{display:flex;align-items:center;flex-wrap:wrap;gap:4px 10px;margin-top:6px}
.kl-mod-dn small span{font-size:.75rem;line-height:1.35;color:inherit}
.kl-mod-dn .kl-dn-st{display:inline-flex;align-items:center;padding:2px 8px;border-radius:999px;background:var(--accent);color:var(--accent-ink);font-weight:700}
.kl-mod-dn .kl-dn-st.hot{background:var(--ok-soft);color:var(--ok);box-shadow:inset 0 0 0 1px color-mix(in srgb,var(--ok) 40%,transparent)}
.kl-dn-t{display:inline-flex;gap:4px}.kl-dn-t i{width:8px;height:8px;border-radius:50%;background:var(--line)}.kl-dn-t i.ok{background:var(--accent)}
.kl-dn-t i.dnes{background:transparent;box-shadow:inset 0 0 0 1.5px var(--accent)}
.kl-dn-r:empty{display:none}
.kl-volna{margin:20px 0 8px!important;font-size:1rem;font-weight:600;line-height:1.4;color:var(--ink)}
.kl-uvod .kl-mira{margin-bottom:10px}
.kl-mod::after,.kl-radek::after{content:"";grid-area:ch;justify-self:center;width:8px;height:8px;border-top:2px solid var(--ink-2);border-right:2px solid var(--ink-2);transform:rotate(45deg)}
.kl-radek[hidden]{display:none}
.kl-navod,.kl-opust{z-index:13;box-shadow:0 0 0 100vmax rgba(0,0,0,.55),0 8px 30px rgba(0,0,0,.4)}
.kl:not(.kl-full) .kl-navod{box-shadow:var(--shadow8)}
.kl:not(.kl-full):has(.kl-navod:not([hidden])){min-height:max(520px,calc(100dvh - 120px))}
.kl:not(.kl-full):has(.kl-navod:not([hidden])) .kl-uvod{visibility:hidden}
.kl-kroky{margin:0 0 12px;padding-left:22px;display:grid;gap:10px}.kl-kroky li{padding-left:4px}
.kl-nv-p{font-size:.875rem;color:var(--ink-2)}.kl-nv-ok{width:100%}
.kl-opust{width:min(360px,calc(100% - 32px))}:is(.kl-nast,.kl-nv-nast) fieldset:first-child{border-top:0;margin-top:0}:is(.kl-nast,.kl-nv-nast) fieldset+fieldset{border-top:0;margin-top:0}.kl-navod.s2 .kl-kroky,.kl-navod.s2 .kl-nv-p,.kl-navod:not(.s2) .kl-nv-s2p,.kl-navod:not(.s2) .kl-nv-nast{display:none}.kl-nv-nast .kl-nast-pozn{display:none}.kl-navod.s2 .kl-nv-ok{position:sticky;bottom:0;box-shadow:0 0 0 14px var(--surface)}.kl-nv-s2p{margin:0 0 4px;color:var(--ink-2);font-size:.875rem}.kl-nv-nast{margin-bottom:8px}.kl-op-ak{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:16px}
.kl-radek{width:100%;min-height:52px;padding:4px 12px 4px 4px;border-color:transparent;grid-template-areas:"i b n ch";grid-template-columns:44px 1fr auto 24px;background:transparent;box-shadow:none}
.kl-radek b{font-size:.875rem;font-weight:600}
.kl-radek span{font-size:.75rem;font-weight:600;color:var(--ink-2);padding:2px 8px;border-radius:999px;background:var(--surface-2);grid-area:n}
.kl-radek::after{grid-area:ch}
.kl-radek i{width:36px;height:36px;border-radius:10px;background:var(--surface-2);font-size:1.25rem;justify-self:center}
.kl-radek:hover{box-shadow:none;background:var(--surface-2);border-color:transparent}
.kl-info{margin-top:0}
@media (min-width:720px){
 .kl-mody{grid-template-columns:repeat(2,1fr)}
}
.kl-info summary{cursor:pointer;min-height:44px;display:inline-flex;align-items:center;gap:4px;padding:0 8px;margin-left:-8px;border-radius:8px;color:var(--ink-2);font-size:.875rem}
.kl-info summary::-webkit-details-marker{display:none}.kl-info summary:hover{background:var(--surface-2);color:var(--ink)}
.kl-info p{font-size:.875rem;color:var(--ink-2)}
.kl-vysl{display:grid;grid-template-columns:repeat(2,1fr);gap:8px;margin:0 0 6px}.kl-vysl div{padding:8px;border-radius:8px;background:var(--surface-2);text-align:center;font-size:.875rem;color:var(--ink-2)}
.kl-vysl b{display:block;font-size:2rem;color:var(--ink)}
.kl-mrz{display:flex;flex-wrap:wrap;gap:6px;justify-content:center}.kl-mrz span{width:40px;height:40px}.kl-mrz img,.kl-mini img{width:100%;height:100%;object-fit:contain}
.kl-prek{display:flex;gap:12px;align-items:center;margin:12px 0;padding:10px;border-radius:12px;background:var(--surface-2);text-align:left}
.kl-prek .kl-mini{flex:none;width:56px;height:56px}.kl-prek p{margin:0;font-size:.875rem}
.kl-konec{text-align:center}.kl-konec h2{font-size:1.5rem;margin-bottom:12px}.kl-kh.ne{color:var(--bad)}
.kl-chybaw{margin:0 0 12px;padding:12px;border-radius:12px;background:var(--surface-2)}
.kl-chybaw p{margin:10px 0 0;font-size:.875rem;line-height:1.45}.kl-chybaw .kl-proc-b{margin:4px 0 -6px}
.kl-par{display:grid;grid-template-columns:1fr auto 1fr;align-items:stretch;gap:8px}
.kl-pp{display:flex;flex-direction:column;align-items:center;gap:2px;font-size:.875rem;line-height:1.3}
.kl-pp .kl-mini{width:56px;height:56px;margin-bottom:4px}.kl-pp small{color:var(--ink-2)}
.kl-pp b{margin-top:auto;padding-top:4px;font-size:1.125rem}/* kalorie obou potravin na stejné výšce, i když se název zalomí */
.kl-par-vs{align-self:center;display:grid;place-items:center;width:32px;height:32px;border-radius:50%;background:var(--surface);color:var(--ink-2);font-size:.75rem;font-weight:700}
.kl-vysl .kl-novy{background:var(--accent-soft)}.kl-vysl .kl-novy b{color:var(--accent)}
@media (max-height:520px){.kl-konec{width:min(640px,calc(100% - 24px))}.kl-konec h2{font-size:1.25rem;margin-bottom:8px}.kl-vysl b{font-size:1.5rem}.kl-vysl div{padding:6px}
 .kl-prek{margin:8px 0;padding:8px}.kl-prek .kl-mini{width:40px;height:40px}.kl-chybaw{padding:8px;margin-bottom:8px}.kl-pp .kl-mini{width:40px;height:40px}.kl-mrz span{width:32px;height:32px}.kl-konec h3{margin:8px 0 4px}
 .kl-ib{grid-template-columns:2fr 1fr 1fr;margin-top:8px;padding-top:8px}.kl-ib .kl-znovu{grid-column:auto}}

.kl-alb{width:min(760px,calc(100% - 24px));height:calc(100% - 24px);display:flex;flex-direction:column}
.kl-alb[hidden]{display:none}
.kl-alb-hl{display:flex;align-items:flex-start;gap:8px}.kl-alb-t{flex:1;min-width:0}.kl-alb-hl h2{margin:0}.kl-alb-poc{margin:2px 0 0;color:var(--ink-2);font-size:.875rem}.kl-alb-bar{display:flex;align-items:center;gap:8px;margin:12px 0 8px}
.kl-alb-f{flex:1;min-width:0;display:flex;gap:6px;overflow-x:auto;scrollbar-width:none}.kl-alb-f::-webkit-scrollbar{display:none}
.kl-chip{flex:none;min-height:44px;padding:0 14px;border-radius:999px;border:1px solid var(--line);background:var(--surface-2);color:var(--ink);font:inherit;font-size:.875rem;cursor:pointer}
.kl-chip[aria-pressed="true"]{background:var(--accent);border-color:var(--accent);color:var(--surface)}
.kl-alb-v{display:flex;flex:none;border:1px solid var(--line);border-radius:999px;overflow:hidden}.kl-alb-v button{display:grid;place-items:center;width:44px;height:42px;padding:0;border:0;background:none;color:var(--ink-2);cursor:pointer}.kl-alb-v button+button{border-left:1px solid var(--line)}.kl-alb-v button[aria-pressed="true"]{background:var(--surface-2);color:var(--accent)}.kl-alb-g.sez{display:block}.kl-alb-g.sez .kl-det:first-child{border-top:0;padding-top:4px}.kl-alb-vse{display:block;width:100%;margin:12px 0 4px}.kl-alb-pr{grid-column:1/-1;margin:16px 0}.kl-alb-g{flex:1;min-height:0;overflow:auto}.kl-alb-m{display:grid;grid-template-columns:repeat(auto-fill,minmax(120px,1fr));gap:8px;align-content:start}
.kl-ak{display:flex;flex-direction:column;align-items:center;text-align:center;gap:2px;padding:8px;border-radius:12px;color:#fff;
 background:radial-gradient(90% 75% at 50% 30%,hsl(var(--h,200) 60% 48%),hsl(var(--h,200) 50% 24%));text-shadow:0 1px 3px rgba(0,0,0,.45)}
.kl-ak img{width:56px;height:56px;object-fit:contain}.kl-ak b{font-size:.875rem;line-height:1.2}.kl-ak small{font-size:.75rem;opacity:.9}.kl-ak span{font-size:.75rem;font-weight:700;color:#ffd166}
button.kl-ak{border:0;font:inherit;cursor:pointer;transition:transform .12s}button.kl-ak:hover{transform:translateY(-2px)}button.kl-ak:focus-visible{outline:2px solid var(--accent);outline-offset:2px}.kl-ak.nezn{background:var(--surface-2);color:var(--ink-2);min-height:96px;justify-content:center}.kl-ak .kl-ak-q{font-size:2rem;font-weight:800;color:var(--ink-2)}
.kl-nast{position:absolute;left:12px;top:62px;z-index:11;max-height:calc(100% - 74px);overflow:auto;width:min(340px,calc(100% - 24px));background:var(--surface);color:var(--ink);border:1px solid var(--line);border-radius:12px;
 box-shadow:0 8px 24px rgba(0,0,0,.35);padding:8px 14px}
:is(.kl-nast,.kl-nv-nast) label{display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:44px;cursor:pointer}
:is(.kl-nast,.kl-nv-nast) input{width:20px;height:20px;accent-color:var(--accent)}
:is(.kl-nast,.kl-nv-nast) small{display:block;color:var(--ink-2);font-size:.75rem}.kl-nast-pozn{margin:0 0 4px;color:var(--ink-2);font-size:.75rem}
:is(.kl-nast,.kl-nv-nast) fieldset{border:0;border-top:1px solid var(--line);border-bottom:1px solid var(--line);margin:4px 0;padding:4px 0}:is(.kl-nast,.kl-nv-nast) legend{padding:6px 0 0;font-weight:600;font-size:.875rem}
:is(.kl-nast,.kl-nv-nast) fieldset label{justify-content:flex-end;flex-direction:row-reverse}
.kl:not(.kl-hraje) .kl-hra,.kl:not(.kl-hraje) .kl-odh,.kl:not(.kl-hraje) .kl-ser{filter:blur(3px);opacity:.45}
@media (max-height:560px){.kl-kc{font-size:2.5rem}.kl-vol button{min-height:44px;font-size:1rem}}
/* míchaná Denní výzva: barva míry vždy s ikonou a názvem (štítek v liště, otázka na kartě, mezihra); světlé barvy, tmavý text */
.kl{--mc:#ffd166}.kl[data-mira="cukr"],.kl-dsk[data-m="cukr"]{--mc:#ffb3d9}.kl[data-mira="vlak"],.kl-dsk[data-m="vlak"]{--mc:#b5e48c}
.kl[data-mira="sul"],.kl-dsk[data-m="sul"]{--mc:#dfe6f0}.kl[data-mira="bilk"],.kl-dsk[data-m="bilk"]{--mc:#f6b38a}.kl-dsk[data-m="kcal"]{--mc:#ffd166}
.kl-mix .kl-top .kl-h1{background:var(--mc);border-color:var(--mc);color:#1b2430;transition:background-color .3s}.kl-mix .kl-hl{opacity:.85;font-weight:600}
.kl-hi{font-style:normal;font-size:1.125rem;line-height:1}
.kl-mix .kl-c.s-b:not(.odh) .kl-ot{margin-top:-8px;padding:6px 14px;border-radius:999px;background:var(--mc);color:#1b2430;text-shadow:none;box-shadow:0 2px 8px rgba(0,0,0,.3)}
.kl-ot i{font-style:normal}
.kl-mzm{position:absolute;inset:0;z-index:9;display:flex;align-items:center;justify-content:center;border-radius:20px;background:rgba(10,14,20,.72);cursor:pointer;animation:klFade .2s}
.kl-mzm[hidden]{display:none}
.kl-mzm-k{display:flex;flex-direction:column;align-items:center;gap:4px;max-width:min(320px,86%);padding:20px 28px;border-radius:20px;background:var(--mc);color:#1b2430;text-align:center;box-shadow:0 10px 30px rgba(0,0,0,.45);animation:klNum .35s cubic-bezier(.2,1.5,.4,1)}
.kl-mzm-ik{font-size:3rem;line-height:1}.kl-mzm-t{font-size:.875rem;font-weight:600}.kl-mzm b{font-size:2rem;font-weight:800;line-height:1.15}.kl-mzm small{font-size:.875rem;font-weight:600}
.kl-dsum{display:flex;flex-wrap:wrap;justify-content:center;align-items:center;gap:6px;margin:8px 0 4px!important}
.kl-dsk{display:inline-flex;align-items:center;gap:6px;min-height:32px;padding:2px 12px 2px 4px;border-radius:999px;background:var(--surface-2);font-size:.875rem;color:var(--ink)}
.kl-dsk i{display:grid;place-items:center;width:26px;height:26px;border-radius:50%;background:var(--mc);font-style:normal;font-size:.875rem}.kl-dsk b{font-variant-numeric:tabular-nums}.kl-dsep{display:none}
.kl-dvet{margin:8px 0 0!important;font-size:.875rem;line-height:1.45}
@media (prefers-reduced-motion:reduce){.kl,.kl *,.kl-vys{transition:none!important;animation:none!important}}
</style>"""


def kalorie_html():
    """Víc, nebo míň? – hra o kaloriích v porcích (režimy Série, Zkoumání, Odhadni číslo, Seřaď 4; album);
    data web_assets/hra/kalorie.json (USDA FDC, Ciqual 2025, údaje výrobců / Open Food Facts), ikony web_assets/hra/kalorie_ikony/
    (Fluent Emoji 3D, Microsoft, MIT), engine kalorie.js, žádná osobní data."""
    try:
        data = json.dumps(json.load(open(os.path.join(ASSETS, "hra", "kalorie.json"), encoding="utf-8")), ensure_ascii=False).replace("</", "<\\/")
    except (OSError, ValueError):
        data = "null"
    IK_X = '<svg class="kl-svg" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>'
    mod = lambda m, ik, n, s, hl="": (f'<button type="button" class="kl-mod{hl}" data-mod="{m}"><i aria-hidden="true">{ik}</i><b>{n}</b><span>{s}</span>'
                                      f'<small data-rek="{m}"></small></button>')
    return (f'{CSS_KAL}<div id="kal" class="kl">'
            # ovládání vlevo pohromadě (✕ zcela vlevo – konvence herní relace; odchod navíc potvrzuje dialog), skóre vpravo
            f'<div class="kl-top"><a class="kl-pill kl-x" href="hry.html" title="Zpět ke hrám" aria-label="Odejít ze hry">{IK_X}</a>'
            f'<button type="button" class="kl-pill kl-bnav" title="Jak se hraje" aria-label="Jak se hraje">{ikona("help", "kl-svg")}</button>'
            f'<button type="button" class="kl-pill kl-bhist" title="Potraviny z této hry" aria-label="Potraviny z této hry" aria-haspopup="dialog">{ikona("history", "kl-svg")}</button>'
            f'<button type="button" class="kl-pill kl-bnast" aria-expanded="false" aria-controls="kl-nast" title="Nastavení" aria-label="Nastavení">{ikona("gear", "kl-svg")}</button>'
            '<span class="kl-sp"></span>'
            '<span class="kl-pill kl-h1" aria-hidden="true"></span><span class="sr kl-hsr"></span></div>'
            '<div class="kl-nast" id="kl-nast" hidden><fieldset><legend>Potraviny</legend><p class="kl-nast-pozn">Změna začne novou hru.</p>'
            '<label>Všechny <input type="radio" name="kl-sada" value="vse"></label>'
            '<label>Základní suroviny <input type="radio" name="kl-sada" value="suroviny"></label>'
            '<label>Hotová jídla, sladkosti a nápoje <input type="radio" name="kl-sada" value="jidla"></label></fieldset>'
            '<fieldset><legend>Čísla</legend>'
            '<label>Ukazovat kalorie <input type="radio" name="kl-bezc" value="0"></label>'
            '<label><span>Bez čísel, jen víc / míň<small>Kalorie uvidíte až v Podrobnostech.</small></span><input type="radio" name="kl-bezc" value="1"></label></fieldset>'
            '<fieldset><legend>Porovnávat</legend>'
            '<label>Běžné porce <input type="radio" name="kl-g100" value="0"></label>'
            '<label>Vždy 100 g <input type="radio" name="kl-g100" value="1"></label></fieldset>'
            '<fieldset class="kl-jen-dotyk"><legend>Ovládání</legend>'
            '<label>Tah kartou (větší karta) <input type="radio" name="kl-ovl" value="tah"></label>'
            '<label>Tah kartou i tlačítka <input type="radio" name="kl-ovl" value="oboji"></label>'
            '<label>Jen tlačítka (bez tahu) <input type="radio" name="kl-ovl" value="tl"></label></fieldset>'
            '<fieldset><legend>Po správné odpovědi</legend>'
            '<label><span>Rovnou další karta<small>Podrobnosti uvidíte klepnutím na kartu.</small></span><input type="radio" name="kl-auto" value="1"></label>'
            '<label>Počkat na tlačítko Další <input type="radio" name="kl-auto" value="0"></label></fieldset>'
            '<p class="kl-pomoc">Trápí vás myšlenky na jídlo nebo váhu? Nejste v tom sami: '
            '<a href="https://www.anabell.cz/sluzby/linka-anabell/" target="_blank" rel="noopener">Linka Anabell</a> <a href="tel:+420774467293">774 467 293</a>.</p></div>'
            '<div class="kl-hra" hidden><div class="kl-deck" tabindex="-1" aria-label="Karty"><span class="kl-vs" aria-hidden="true">vs</span>'
            '<div class="kl-tut" hidden><span class="kl-tut-h" aria-hidden="true">👆</span><p class="kl-tut-t"></p></div>'
            '<div class="kl-mzm" hidden></div></div>'   # míchaná Denní výzva: mezihra „Teď porovnáváte: Sůl“ (obsah a oznámení čtečce dává JS)
            '<div class="kl-vol"><button type="button" class="kl-vic" aria-label="Víc kalorií">▲ Víc</button><button type="button" class="kl-min" aria-label="Míň kalorií">▼ Míň</button></div>'
            '<p class="kl-tip"></p></div>'
            '<div class="kl-odh" hidden><div class="kl-o-k"></div><div class="kl-o-ov" aria-hidden="true"><span class="kl-o-v">200</span><span>kcal</span></div>'
            '<input type="range" class="kl-o-r" min="0" max="600" step="5" value="200" aria-label="Váš odhad v kilokaloriích">'
            '<div class="kl-o-stopa" hidden><span class="kl-o-g">váš tip</span><span class="kl-o-k2">skutečnost <b></b></span></div>'
            '<button type="button" class="kl-o-tip">Tipnout</button></div>'
            '<div class="kl-ser" hidden><p class="kl-s-h">Klepejte <b>od nejméně kalorií</b> (1) po nejvíc (4).</p><div class="kl-s-g"></div>'
            '<button type="button" class="kl-s-ok" disabled>Zkontrolovat</button></div>'
            '<div class="kl-vys" aria-live="polite"><p class="kl-ver"></p><p class="kl-cmp"></p>'
            '<div class="kl-akce"><button type="button" class="kl-proc-b" aria-haspopup="dialog">Podrobnosti</button><button type="button" class="btn kl-dal">Další</button></div>'
            '<div class="kl-detw"></div><div class="kl-cas"><i></i></div></div>'
            '<div class="kl-ds-s" hidden></div><div class="kl-ds" role="dialog" aria-modal="true" aria-labelledby="kl-ds-h" hidden>'
            f'<div class="kl-ds-hl"><h2 id="kl-ds-h">Podrobnosti</h2><button type="button" class="kl-ds-z" aria-label="Zavřít">{IK_X}</button></div>'
            '<div class="kl-ds-b"></div></div>'
            '<div class="kl-karta kl-uvod">'
            '<div class="head kl-uh">' + drobky("Hry", "hry.html", "Víc, nebo míň?") + '</div>'
            '<p class="kl-lead">Kolik energie mají běžné porce jídla? Často to překvapí. Vyberte, jak chcete hrát.</p>'
            # Denní výzva první (přes celou šířku, stav dne a tečky dní dává JS); je vždy míchaná, volba míry platí jen pro volnou hru
            '<div class="kl-mody kl-mody-dn">'
            + mod("dnes", ikona("cal"), "Denní výzva", "Míchaná: kalorie, cukry, vláknina, sůl a bílkoviny. 10 dvojic.", " kl-mod-dn")
            + '</div><h2 class="kl-volna" id="kl-volna">Volná hra – co porovnávat</h2>'
            # co porovnáváme: kalorie, nebo jedna živina (nasycené tuky ne – jejich limit je podíl z energie, ne gramy)
            '<div class="kl-mira" role="group" aria-labelledby="kl-volna">' + "".join(f'<button type="button" class="kl-chip" data-mira="{k}" aria-pressed="{str(k == "kcal").lower()}">{n}</button>' for k, n in (("kcal", "Kalorie"), ("bilk", "Bílkoviny"), ("cukr", "Cukry"), ("vlak", "Vláknina"), ("sul", "Sůl"))) + '</div><div class="kl-mody">'
            + mod("serie", ikona("target"), "Série", "Jedna chyba a konec.", " hl")
            + mod("zkoum", ikona("search"), "Zkoumání", "Bez konce, v klidu.")
            + mod("serad", ikona("sort"), "Seřaď 4", "Od nejméně kalorií. 5 kol.")
            + mod("odhad", ikona("slider"), "Odhadni číslo", "Kolik kcal má porce? 5 kol.")
            + '</div><button type="button" class="kl-alb-b kl-radek"><i aria-hidden="true">' + ikona("book") + '</i><b>Album potravin</b><span></span></button>'
            # ohled na hráče s problematickým vztahem k jídlu: kalorie = energie, ne známka; žádné jídlo není zakázané
            '<p class="kl-klid">Kalorie jsou energie, kterou tělo potřebuje každý den. Žádná potravina není zakázaná. Záleží na množství a na tom, jak často si ji dáte.</p>'
            '<details class="kl-info"><summary>O hře, zdroje a licence</summary>'
            '<p>Kalorie říkají jen to, kolik energie jídlo obsahuje – ne jestli je „dobré“, nebo „špatné“. '
            'Hodnoty: <a href="https://fdc.nal.usda.gov/" target="_blank" rel="noopener">USDA FoodData Central</a> (SR Legacy, FNDDS), <a href="https://ciqual.anses.fr/" target="_blank" rel="noopener">Ciqual 2025</a> (ANSES, Licence Ouverte), '
            'u českých jídel bez vlastního záznamu receptura z položek těchto databází a u značkových výrobků údaje výrobců a řetězců z etiket – část podle komunitní databáze '
            '<a href="https://world.openfoodfacts.org/" target="_blank" rel="noopener">Open Food Facts</a> (ODbL). U každé potraviny je odkaz přímo na záznam. '
            'Hodnoty jsou přepočítané na porci uvedenou na kartě; <span class="kl-pocet"></span> potravin. Podíl energie z tuku, sacharidů a bílkovin je přibližný (Atwaterovy faktory: tuk 9, sacharidy a bílkoviny 4, alkohol 7 kcal/g; FAO 2003). Sůl je přepočtená ze sodíku (sodík × 2,5), kde zdroj uvádí jen sodík. '
            'Ikony: <a href="https://github.com/microsoft/fluentui-emoji" target="_blank" rel="noopener">Fluent Emoji</a> (Microsoft, licence MIT) a vlastní kresby v jejich stylu; u značkových výrobků bez log a obalů (názvy patří jejich vlastníkům, s výrobci nemáme žádný vztah). Rekordy a album se ukládají jen v tomto prohlížeči.</p>'
            # kontakty ověřené 2026-12-10 na webech provozovatelů (anabell.cz, linkabezpeci.cz, linkapsychickepomoci.cz)
            '<p><b>Trápí vás myšlenky na jídlo, váhu nebo kalorie?</b> Nejste v tom sami a dá se z toho dostat. '
            + ('Poruchy příjmu potravy: <a href="https://www.anabell.cz/sluzby/linka-anabell/" target="_blank" rel="noopener">Linka Anabell</a> '
               '<a href="tel:+420774467293">774 467 293</a> (všední dny, i chat a e-mailová poradna). '
               'Děti a studenti do 26 let: <a href="https://www.linkabezpeci.cz/" target="_blank" rel="noopener">Linka bezpečí</a> <a href="tel:116111">116 111</a> (nonstop). '
               'Dospělí v krizi: <a href="https://www.linkapsychickepomoci.cz/" target="_blank" rel="noopener">Linka první psychické pomoci</a> <a href="tel:116123">116 123</a> (nonstop).'
               if ZEME == "CZ" else   # jiná země: krizová linka z profilu (tisnova_cisla), kterou Claude dohledá při zadání země
               f'<span>Krizová linka: {krize_veta()}.</span> '
               + '<span>Promluvte si s lékařem – poruchy příjmu potravy se dají léčit.</span>')
            + '</p></details></div>'
            '<div class="kl-karta kl-navod" hidden role="dialog" aria-modal="true" aria-labelledby="kl-nv-h"><h2 id="kl-nv-h">Jak se hraje</h2>'
            '<ol class="kl-kroky"><li class="kl-nv-a"></li><li class="kl-nv-c"></li><li class="kl-nv-o"></li>'
            '<li>Po odpovědi klepněte na kartu a uvidíte, <b>proč</b> to tak je.</li></ol>'
            '<p class="kl-nv-p"></p><p class="kl-nv-s2p">Zkontrolujte, jak chcete hrát. Změníte to kdykoli pod ⚙.</p><div class="kl-nv-nast"></div>'
            '<button type="button" class="btn kl-nv-ok">Hrát</button></div>'
            '<div class="kl-karta kl-opust" hidden role="alertdialog" aria-modal="true" aria-labelledby="kl-op-h" aria-describedby="kl-op-p">'
            '<h2 id="kl-op-h">Ukončit hru?</h2><p id="kl-op-p">Rozehraná hra skončí. Rekordy zůstanou uložené.</p>'
            '<div class="kl-op-ak"><button type="button" class="btn kl-op-dal">Hrát dál</button><button type="button" class="btn ghost kl-op-konec">Ukončit</button></div></div>'
            '<div class="kl-karta kl-konec" hidden role="dialog" aria-modal="true" aria-labelledby="kl-kh"><h2 class="kl-kh" id="kl-kh">Konec hry</h2><div class="kl-chybaw" hidden></div><div class="kl-vysl"></div>'
            '<div class="kl-prekw"></div><div class="kl-poz"></div>'
            '<div class="kl-ib"><button type="button" class="btn kl-znovu">Hrát znovu</button><button type="button" class="btn ghost kl-jiny">Jiný režim</button>'
            '<button type="button" class="btn ghost kl-alb-b">Album</button></div></div>'
            '<div class="kl-karta kl-alb" hidden role="dialog" aria-modal="true" aria-labelledby="kl-alb-h"><div class="kl-alb-hl"><div class="kl-alb-t"><h2 id="kl-alb-h">📖 Album potravin</h2><p class="kl-alb-poc"></p></div>'
            f'<button type="button" class="kl-alb-x" aria-label="Zavřít album">{IK_X}</button></div><div class="kl-alb-bar"><div class="kl-alb-f" role="group" aria-label="Kategorie"></div><div class="kl-alb-v" role="group" aria-label="Zobrazení">'
            f'<button type="button" data-v="mriz" aria-label="Mřížka" title="Mřížka">{ikona("grid", "kl-svg")}</button>'
            f'<button type="button" data-v="seznam" aria-label="Seznam s podrobnostmi" title="Seznam s podrobnostmi">{ikona("menu", "kl-svg")}</button></div></div>'
            '<div class="kl-alb-g"></div></div>'
            '<p class="sr kl-sr" aria-live="polite"></p></div>'
            f'<script type="application/json" id="kal-data">{data}</script><script src="kalorie.js{_v("hra/kalorie.js")}" data-znovu></script>' + JS_KL_FOKUS)


def build():
    global JAZYK
    global VERZE
    try:
        VERZE = "v" + re.search(r"^## (\d+\.\d+\.\d+)", open(os.path.join(os.path.dirname(ASSETS), "CHANGELOG.md"), encoding="utf-8").read(), re.M).group(1)
    except (OSError, AttributeError):
        VERZE = ""
    _p = nacti_bezpecne("profil", {})   # jazyk aplikace (jazyk_webu), jinak jazyk výstupů AI (jazyk), jinak čeština
    global PODTITUL_PROFIL, JAZYK_UZIVATELE
    JAZYK_UZIVATELE = VYNUCENY_JAZYK or str((_p.get("jazyk_webu") or {}).get("hodnota") or (_p.get("jazyk") or {}).get("hodnota") or "cs").lower()
    # rozhraní v jazyce uživatele jen s hotovým překladem (web_assets/preklady/<jazyk>.json), jinak česky
    # EVIDO_BEZ_PREKLADU=1 (testy.py): hlavní web česky, ať očekávané české texty platí i u osoby s jiným jazykem
    # (překlad hlídá preklad.py pokryti / prohlizec); podtitulek loga a druhý jazyk zůstávají
    JAZYK = (VYNUCENY_JAZYK if VYNUCENY_JAZYK else "cs" if os.environ.get("EVIDO_BEZ_PREKLADU") else
             JAZYK_UZIVATELE if JAZYK_UZIVATELE == "cs" or os.path.isfile(os.path.join(ASSETS, "preklady", f"{JAZYK_UZIVATELE}.json")) else "cs")
    PODTITUL_PROFIL = str((_p.get("nazev_aplikace") or {}).get("hodnota") or "").strip() or None
    nacti_slovnik()
    D = {s: nacti_bezpecne(s, []) for s in ("zpravy", "laborator", "diagnozy", "leky", "plan", "doporuceni", "zdroje",
                                          "lekari", "ockovani", "mereni", "hodnoceni", "rodina", "zakroky", "pravidla_prevence", "rizika", "pripady", "dotazniky", "novinky", "jidelnicek", "autori", "alergie")}
    P = nacti_bezpecne("profil", {})
    AKT = nacti_bezpecne("aktivita", {})   # data z hodinek a telefonu (aktivita.py)
    if not isinstance(AKT, dict):
        AKT = {}
    # průměr kroků za 30 dní z hodinek/telefonu = „měření“ kroky, je-li novější než kroky z rozhovoru (simulace Kroky, Začněte tady)
    _ak = aktivita_prumer(AKT, "kroky")
    if _ak and not any(m.get("typ") == "kroky" and str(m.get("datum") or "") >= _ak[2] for m in D["mereni"] if isinstance(m, dict)):
        D["mereni"] = D["mereni"] + [{"id": "aktivita-kroky", "datum": _ak[2], "typ": "kroky", "hodnota": round(_ak[0]), "jednotka": "za den", "puvod": "zarizeni"}]
    if os.environ.get("EVIDO_BEZ_CITLIVYCH"):
        # citlivé záznamy (uživatel je nechce mít mimo počítač): pryč i výsledky a originály z citlivé zprávy
        citl_zpr = {z.get("id") for z in D["zpravy"] if z.get("citlive")}
        for s in ("diagnozy", "zpravy", "rodina", "pripady", "zakroky", "laborator"):
            D[s] = [x for x in D[s] if not (isinstance(x, dict) and (x.get("citlive") or (s == "laborator" and x.get("zprava") in citl_zpr)))]
    # mimo normu: příznak H/L z laboratoře; chybí-li a číslo leží mimo meze, doplní se tady (jen v paměti) – všechna místa
    # webu pak čtou jeden údaj a výsledek mimo normu se neschová jen proto, že příznak nikdo nezapsal
    for x in D["laborator"]:
        h, lo, hi = x.get("hodnota"), x.get("ref_od"), x.get("ref_do")
        if not x.get("priznak") and isinstance(h, (int, float)) and not isinstance(h, bool):
            if isinstance(hi, (int, float)) and h > hi:
                x["priznak"] = "H"
            elif isinstance(lo, (int, float)) and h < lo:
                x["priznak"] = "L"
    # nespolehlivé číslo (jen v paměti): fyziologicky nemožné pro parametr a jednotku, nebo přepis z fotky, který uživatel
    # ještě neověřil – web ho ukáže s varováním a nepoužije do simulací a výpočtů rizika (SCORE2, eGFR…)
    for x in D["laborator"]:
        if isinstance(x.get("hodnota"), (int, float)) and not isinstance(x.get("hodnota"), bool):
            if lab_neverohodna(x.get("parametr"), x["hodnota"], x.get("jednotka")):
                x["_nespol"] = "nemozne"
            elif re.search(r"neov[eě][rř]en", str(x.get("poznamka") or ""), re.I):
                x["_nespol"] = "neovereno"
    global PSYCHIKA_WEB, ONLINE
    _cf = os.path.join(ROOT, "web", "cloudflare.json")
    ONLINE = json.load(open(_cf, encoding="utf-8")) if os.path.isfile(_cf) else None
    PSYCHIKA_WEB = (P.get("web_psychika") or {}).get("hodnota") is True
    global CISLA, ZEME
    zeme = ZEME = str((P.get("zeme") or {}).get("hodnota") or "CZ").upper()
    CISLA = dict(CISLA_ZEME.get(zeme) or {"zachranka": "112", "krize": "", "krize_nazev": ""})   # neznámá země: Claude dohledá a zapíše do profilu tisnova_cisla
    CISLA.update({k: v for k, v in ((P.get("tisnova_cisla") or {}).get("hodnota") or {}).items() if v})
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, "soubory"))
    if os.path.isdir(ASSETS):
        shutil.copytree(os.path.join(ASSETS, "fonts"), os.path.join(OUT, "fonts"))
        shutil.copy2(os.path.join(ASSETS, "fonts.css"), os.path.join(OUT, "fonts.css"))
        if os.path.isfile(os.path.join(ASSETS, "chat.js")):   # chat s Claudem – ukáže se jen při `web.py serve`
            cjs = open(os.path.join(ASSETS, "chat.js"), encoding="utf-8").read()
            if JAZYK != "cs":   # okno chatu v jazyce webu (tabulky web_assets/preklady/, část „js“)
                from preklad import preloz_chat
                cjs = preloz_chat(cjs, JAZYK)
            with open(os.path.join(OUT, "chat.js"), "w", encoding="utf-8", newline="\n") as f:
                f.write(cjs)
        # three.js, model těla a plakáty (web_assets/telo, HuBMAP HRA CC BY 4.0) kopíruje mapa_kopiruj() – jen co Mapa těla potřebuje
        if os.path.isfile(os.path.join(ASSETS, "hra", "fakta.js")):   # Pravda, nebo lež? a Kvíz
            shutil.copy2(os.path.join(ASSETS, "hra", "fakta.js"), os.path.join(OUT, "fakta.js"))
        if ZKUSEBNI and (pn_js := podnuz_js()):   # Pod nůž! (zkušební): varianty + engine v jednom souboru
            open(os.path.join(OUT, "podnuz.js"), "w", encoding="utf-8").write(pn_js)
        if os.path.isfile(os.path.join(ASSETS, "hra", "kalorie.js")):   # Víc, nebo míň? (prototyp)
            shutil.copy2(os.path.join(ASSETS, "hra", "kalorie.js"), os.path.join(OUT, "kalorie.js"))
        if os.path.isdir(os.path.join(ASSETS, "hra", "kalorie_ikony")):   # ikony jídel (Fluent Emoji 3D, Microsoft, MIT; vlastni/ = ikony_jidel.py)
            shutil.copytree(os.path.join(ASSETS, "hra", "kalorie_ikony"), os.path.join(OUT, "kalorie_ikony"))
    aplikace_soubory()
    pocty = {}
    for z in D["zpravy"]:
        pocty[nazev_odd(z)] = pocty.get(nazev_odd(z), 0) + 1
    ODD_BARVA.clear()
    ODD_BARVA.update({o: f"c{i % BARVY_ODD}" for i, (o, _) in enumerate(sorted(pocty.items(), key=lambda t: -t[1]))})
    lekari = {x["id"]: x for x in D["lekari"]}
    zdroje = {x["id"]: x for x in D["zdroje"]}
    _pv = lambda k: (P.get(k) or {}).get("hodnota")
    _vysky = sorted([m for m in D["mereni"] if m.get("typ") == "vyska" and isinstance(m.get("hodnota"), (int, float))], key=lambda m: str(m.get("datum") or ""))

    def pv(k):
        """Hodnota z profilu; výška = novější z profilu (zjisteno) a z posledního měření výšky."""
        if k == "vyska_cm" and _vysky and str(_vysky[-1].get("datum") or "") >= str((P.get(k) or {}).get("zjisteno") or ""):
            return _vysky[-1]["hodnota"]
        return _pv(k)
    # které simulátory se na stránce Simulace vykreslí (stejné podmínky jako simulator_*) – pro odkazy „Vyzkoušejte“
    # z míst, kde uživatel hodnotu vidí (Laboratoř, Tělo, Rizika); cukrovku (FINDRISC) řeší stránka Rizika sama
    _rn = pv("rok_narozeni")
    _vek = DNES.year - int(_rn) if str(_rn or "").isdigit() else None
    _tl = sorted([m for m in D["mereni"] if m.get("typ") == "tlak" and m.get("datum")], key=lambda m: m["datum"])
    SIM_OK = {"srdce": bool(_vek) and pv("pohlavi") in SCORE2_K, "kroky": bool(_vek), "kondice": bezec(D, P), "sezeni": True,
              "tlak": bool(_tl) and bool(re.match(r"\d+/", str(_tl[-1].get("hodnota") or "")))}
    hledani = []

    def zdroj_odkaz(zid):
        z = zdroje.get(zid)
        if not z:
            return e(zid)
        g = tecky(z.get("grade") or "")
        return f'<a href="zdroj-{e(zid)}.html">{e(z.get("nazev"))}</a> <span class="muted small">{e(z.get("rok"))}{" · " + g if g else ""}</span>'

    def zdroje_seznam(ids, nadpis="Zdroje"):
        """Zdroje pod sebou (ne slepené středníky)."""
        ids = [z for z in ids or [] if z]
        return (f'<div class="zdroje-s"><span>{nadpis}</span><ul>{"".join("<li>" + zdroj_odkaz(z) + "</li>" for z in ids)}</ul></div>') if ids else ""

    soubor_ver = {}   # id zprávy → [(klíč, zobrazit, stáhnout)]: „zac“ schválená začerněná kopie, „orig“ originál
    for z in D["zpravy"]:
        src = os.path.join(ROOT, z.get("soubor") or "")
        if z.get("soubor") and os.environ.get("EVIDO_SOUBORY") == "zacernene":   # kopie pro mobil: jen začerněné kopie
            import chat_akce
            jm = chat_akce.zacernena_kopie(z["soubor"], os.path.join(OUT, "soubory"))
            if jm:
                soubor_ver[z["id"]] = [("zac", "soubory/" + jm, "soubory/" + jm)]
        elif z.get("soubor") and os.path.isfile(src) and not uvnitr(src, ROOT):   # „../“ nebo absolutní cesta mimo osobní složku
            print(f'Originál zprávy {z.get("id")} leží mimo osobní složku – do webu ho nekopíruji.', file=sys.stderr)
        elif z.get("soubor") and os.path.isfile(src):
            shutil.copy2(src, os.path.join(OUT, "soubory", os.path.basename(src)))
            orig = "soubory/" + os.path.basename(src)
            ver = []
            try:   # schválená začerněná kopie → druhá verze (výchozí v okně)
                import chat_akce
                jm = chat_akce.zacernena_kopie(z["soubor"], os.path.join(OUT, "soubory"))
            except Exception as ex:   # kopie je doplněk – web se sestaví i bez ní
                print(f'Začerněnou kopii zprávy {z.get("id")} se nepodařilo připravit ({ex.__class__.__name__}).', file=sys.stderr)
                jm = None
            if jm:
                ver.append(("zac", "soubory/" + jm, "soubory/" + jm))
            nahl = orig
            if src.lower().endswith((".heic", ".heif")):   # prohlížeče HEIC neukážou → JPG jen pro okno (bez EXIF/GPS)
                jh = nahled_heic(src, os.path.join(OUT, "soubory"))
                nahl = "soubory/" + jh if jh else ""
            ver.append(("orig", nahl, orig))
            soubor_ver[z["id"]] = ver
    lab_podle_zpravy = {}
    for x in D["laborator"]:
        lab_podle_zpravy.setdefault(x.get("zprava"), []).append(x)

    _lab_sk = {}
    for x in D["laborator"]:
        if isinstance(x.get("hodnota"), (int, float)):
            _lab_sk.setdefault(lab_klic(x.get("parametr") or ""), []).append(x)
    # stejný počet desetin u všech hodnot jednoho parametru (1,2 a 1,25 → 1,20 a 1,25) – karta, graf i Všechny hodnoty
    lab_des = {k: min(3, max((len(f"{r['hodnota']:g}".partition(".")[2]) for r in v if isinstance(r.get("hodnota"), (int, float))
                                 and "e" not in f"{r['hodnota']:g}"), default=0)) for k, v in _lab_sk.items()}
    cislo_lab = lambda x, k: (f"{x:.{lab_des.get(k, 0)}f}".replace(".", ",") if isinstance(x, (int, float)) and not isinstance(x, bool) and lab_des.get(k) is not None else cislo(x))
    def lab_nespol_znacka(x):
        if not x.get("_nespol"):
            return ""
        t = ("Toto číslo nemůže být správně – nejspíš překlep při přepisu. Ověřte ho podle originálu zprávy."
             if x["_nespol"] == "nemozne" else "Číslo přepsané z fotky, zatím neověřené. Porovnejte ho s originálem zprávy.")
        return f' <span class="chip warn" title="{e(t)}">ověřit</span>'

    def lab_tabulka(radky, s_datem=False, skupiny=False):
        if not radky:
            return ""
        h = ("<th>Datum</th>" if s_datem else "") + ("<th>Vyšetření</th>" if skupiny else "<th>Parametr</th>") + "<th>Hodnota</th><th>Meze</th>"
        b = []
        _sk = (lambda r: (LAB_SKUP_PORADI.index(lab_skupina(r.get("parametr"))),)) if skupiny else (lambda r: ())
        posl_sk = None
        for x in sorted(radky, key=lambda r: (*_sk(r), r.get("datum", ""), r.get("parametr", ""))):
            if skupiny and lab_skupina(x.get("parametr")) != posl_sk:   # mezititulek skupiny (Krevní obraz, Játra…)
                posl_sk = lab_skupina(x.get("parametr"))
                b.append(f'<tr class="lab-sk"><th colspan="{3 + s_datem}" scope="colgroup">{e(posl_sk)}</th></tr>')
            p = x.get("priznak") or ""
            mez = ""
            if x.get("ref_od") is not None and x.get("ref_do") is not None:
                mez = f'{cislo(x.get("ref_od"))}–{cislo(x.get("ref_do"))}'
            elif x.get("ref_od") is not None or x.get("ref_do") is not None:   # jednostranná mez: „do 5,0“ / „od 1,0“, ne „– 5,0“
                mez = f'do {cislo(x.get("ref_do"))}' if x.get("ref_do") is not None else f'od {cislo(x.get("ref_od"))}'
            elif x.get("ref_text"):   # norma slovy u kvalitativních výsledků („negativní“ – močový proužek); text z dat
                mez = f'<span>{e(str(x["ref_text"]))}</span>'
            elif p in ("H", "L"):   # doklad jen označil mimo normu (např. portál), čísla mezí neuvedl – nic nedomýšlet
                mez = "neuvedena" if skupiny else "neuvedeny"
            jedn = jednotka_hezky(x.get("jednotka")) if x.get("jednotka") not in (None, "neuvedeno", "bez jednotky") else ""
            dn = f' data-n=" {e(slova_hledani(str(x.get("parametr") or "") + " " + lab_skupina(x.get("parametr"))))}"' if skupiny else ""
            b.append(f'<tr class="{"mimo" if p in ("H", "L") else ""}"{dn}>{"<td class=num>" + datum(x.get("datum")) + "</td>" if s_datem else ""}<td>{e(re.sub(r"^[a-zěščřžýáíéúů](?=[a-zěščřžýáíéúů])", lambda m: m.group(0).upper(), str(x.get("parametr") or "")))}</td>'
                     f'<td class="num hv">{cislo_lab(x.get("hodnota"), lab_klic(x.get("parametr") or ""))} {e(jedn)} {("↑" if p == "H" else "↓" if p == "L" else "")}{lab_nespol_znacka(x)}</td>'
                     f'<td class="num muted mez">{("norma " + mez) if skupiny and mez else mez}</td></tr>')
        # se skupinami vlastní tabulka (na mobilu řádek = název vlevo, výsledek a norma vpravo); jinak skládaná .stk
        return f'<div class="tw"><table class="{"lab-t" if skupiny else "stk"}"><thead><tr>{h}</tr></thead><tbody>{"".join(b)}</tbody></table></div>'

    # ===== zprávy: detail =====
    for z in D["zpravy"]:
        prepis_md = ""
        if z.get("prepis") and os.path.isfile(os.path.join(ROOT, z["prepis"])):
            with open(os.path.join(ROOT, z["prepis"]), encoding="utf-8") as f:
                prepis_md = f.read()
        odd = nazev_odd(z)
        lek = lekari.get(z.get("lekar")) or {}
        dop = "".join(f"<li>{e(d)}</li>" for d in z.get("doporuceni_lekare") or [])
        labs = lab_podle_zpravy.get(z["id"])
        pdf = (originaly_tlacitka(soubor_ver[z["id"]]) if z["id"] in soubor_ver
               else "" if not z.get("soubor")
               else '<span class="muted small">Originál se na web nahraje až po začernění.</span>' if os.environ.get("EVIDO_SOUBORY") == "zacernene"
               else '<span class="muted small">Originál na tomto počítači chybí.</span>')
        # akce zprávy v hlavičce u titulku (Fluent 2 Page header): na počítači vpravo, v mobilu hned pod titulkem
        obsah = (hlava(f'{e(odd)}', f'{datum(z.get("datum"))} · {e(lek.get("jmeno", ""))}',
                       f'<div class="btn-row zpr-akce" data-zprava="{e(z["id"])}">{pdf}</div>', ("Zprávy", "zpravy.html"))
                 + f'<div class="g-main"><div class="stack"><div class="panel"><h2>Shrnutí</h2><p style="font-size:1rem;margin:0">{ev(z.get("shrnuti"))}</p>'
                 + (f'<h2 style="margin:20px 0 8px">Doporučení lékaře</h2><ul style="margin:0">{dop}</ul>' if dop else "") + "</div>"
                 + (f'<div class="panel"><h2>Laboratorní hodnoty</h2>{lab_tabulka(labs)}</div>' if labs else "")
                 + (f'<details class="panel" open><summary>Přepis zprávy</summary><div class="prepis">{md(rozdel_prepis(prepis_md)[0])}</div>'
                    f'<details style="margin-top:12px"><summary>Technické údaje přepisu</summary><pre class="small muted" style="white-space:pre-wrap">{e(_bez_komentaru(rozdel_prepis(prepis_md)[1]))}</pre></details></details>' if prepis_md else "")
                 + f'</div><div class="stack"><div class="panel"><dl class="kv"><dt>Datum</dt><dd class="num">{datum(z.get("datum"))}</dd><dt>Oddělení</dt><dd>{e(odd)}</dd>'
                 + f'<dt>Lékař</dt><dd>{e(lek.get("jmeno", "—"))}<br><span class="muted small">{e(lek.get("pracoviste", ""))}</span></dd>'
                 + f'<dt>Typ</dt><dd>{e(TYP_ZPRAVY.get(z.get("typ"), z.get("typ")))}</dd><dt>Diagnózy</dt><dd class="num">{e(", ".join(z.get("diagnozy") or [])) or "—"}</dd></dl>'
                 + '</div></div></div>')
        zapis_soubor(f'zprava-{z["id"]}.html', stranka(f"{odd} {datum(z.get('datum'))}", obsah, "zpravy.html"))
        text = re.sub(r"[#|*`\-]+", " ", prepis_md)
        hledani.append({"t": f"{odd} · {datum(z.get('datum'))}", "k": "Zpráva", "u": f'zprava-{z["id"]}.html', "s": z.get("shrnuti") or "",
                        "x": " ".join([odd or "", z.get("shrnuti") or "", " ".join(z.get("diagnozy") or []), text])})

    # ===== zprávy: časová osa =====
    zpr = sorted(D["zpravy"], key=lambda z: z.get("datum", ""), reverse=True)
    klinicke = [z for z in zpr if z.get("typ") != "vypis_pojistovny"]
    vypisy = [z for z in zpr if z.get("typ") == "vypis_pojistovny"]
    filtry = filtr_skupina("odd", "Oddělení", "Vše", len(zpr), [(o, o, n, barva_odd(o)) for o, n in sorted(pocty.items(), key=lambda t: (-t[1], t[0].lower()))])
    roky = {}
    for z in klinicke:
        roky.setdefault(z.get("datum", "")[:4], []).append(z)
    if vypisy:
        roky["Výpisy"] = vypisy   # výpisy z pojišťovny mají datum stažení, ne péče → samostatně na konec
    osa = "".join(
        f'<section class="rok" data-rok><h2>{r}</h2><div class="osa-z">' + "".join(
            f'<a class="zpr {barva_odd(nazev_odd(z))}" data-o="{e(nazev_odd(z))}" href="zprava-{z["id"]}.html"><div class="hl"><b>{datum(z.get("datum"), True)}</b>'
            f'{chip(nazev_odd(z), "odd", True)}<span class="muted small">{e((lekari.get(z.get("lekar")) or {}).get("jmeno", ""))}</span></div><p>{e(z.get("shrnuti"))}</p></a>'
            for z in zz) + "</div></section>" for r, zz in roky.items())
    js = ("<script>" + FILTR_JS + ";evFiltry((k,o)=>{document.querySelectorAll('.zpr').forEach(c=>c.hidden=!!o&&c.dataset.o!==o);"
          "document.querySelectorAll('[data-rok]').forEach(s=>s.hidden=![...s.querySelectorAll('.zpr')].some(c=>!c.hidden))})</script>")
    _nv = len(zpr) - len(klinicke)
    zpr_pod = (f"{len(klinicke)} {tvar(len(klinicke), 'lékařská zpráva', 'lékařské zprávy', 'lékařských zpráv')}"
               + (f" a {_nv} {tvar(_nv, 'výpis', 'výpisy', 'výpisů')} z pojišťovny" if _nv else "")
               + ", " + "–".join(dict.fromkeys([zpr[-1]["datum"][:4], zpr[0]["datum"][:4]])) if zpr else
               "Zatím žádné zprávy. Vyfoťte nebo naskenujte zprávu od lékaře a řekněte Claudovi „tady je zpráva“ – zařadí ji sem a vysvětlí.")
    zapis_soubor("zpravy.html", stranka("Zprávy", hlava("Zprávy", zpr_pod)
                                         + (f'{filtry}<div>{osa}</div>{js}' if zpr else ""), "zpravy.html"))

    # ===== laboratoř =====
    skupiny = {}
    for x in D["laborator"]:
        if isinstance(x.get("hodnota"), (int, float)) and x.get("datum"):
            skupiny.setdefault(lab_klic(x["parametr"]), []).append(x)
    sledovane = {k: sorted(v, key=lambda r: r["datum"]) for k, v in skupiny.items() if len({r["datum"] for r in v}) >= 2}
    LAB_ZMENY = {}   # parametr → (věta o skutečné změně, třída) – plní lab_zmena(); používá Přehled
    na_redeni = any(je_na_redeni(x) for x in D["leky"] if x.get("stav") in ("uziva", "obcas"))
    try:
        BV = json.load(open(os.path.join(ASSETS, "biologicka_variabilita.json"), encoding="utf-8"))
    except (OSError, ValueError):
        BV = {"metoda": {}, "parametry": []}
    bv_cvi = {n: p for p in BV["parametry"] for n in p["nazvy"]}

    def lab_zmena(k, v):
        """Je rozdíl mezi dvěma výsledky skutečná změna, nebo běžné kolísání? Hranice = log-normální RCV (Fokkema 2006)
        z biologické variability CVI (publikované studie) a předpokládané nepřesnosti laboratoře CVA = 0,75 × CVI."""
        p = bv_cvi.get(k.lower()) or bv_cvi.get(k.lower().split(" (")[0].strip())   # „Hemoglobin (HGB)“ → „hemoglobin“
        hodnoty = [r for r in v if isinstance(r.get("hodnota"), (int, float)) and r["hodnota"] > 0]
        if not p or len(hodnoty) < 2:
            return ""
        zdr = BV.get("zdroje", {}).get(p.get("zdroj"))
        odkaz_zdr = (f' · <a href="https://pubmed.ncbi.nlm.nih.gov/{zdr["pmid"]}/" target="_blank" rel="noopener noreferrer" title="{e(zdr["text"])}">zdroj kolísání</a>'
                     if zdr else "")
        if p.get("rcv") is False:   # vitamin D: sezónní, ne ustálený stav → hranice z biologické variability nedává smysl
            a, b = hodnoty[-2], hodnoty[-1]
            ma, mb = int(a["datum"][5:7] or 0), int(b["datum"][5:7] or 0)
            jine_obdobi = ma and mb and min(abs(ma - mb), 12 - abs(ma - mb)) > 2
            return (f'<p class="lab-rcv small">{chip("mění se s ročním obdobím", "neutral", True)} '
                    '<span>Hladina během roku přirozeně kolísá (koncem zimy bývá nejnižší), hranici běžného kolísání proto nepočítáme.</span> '
                    '<span>Porovnávejte výsledky ze stejného ročního období.</span>'
                    + (f' <span>Poslední dva odběry ({datum(a["datum"])} a {datum(b["datum"])}) jsou z různého ročního období.</span>' if jine_obdobi else "")
                    + odkaz_zdr + '</p>')
        m = BV["metoda"]
        cvi = p["cvi"] / 100
        sigma = math.sqrt(math.log((cvi ** 2) * (1 + m.get("cva_nasobek_cvi", 0.75) ** 2) + 1))
        nahoru, dolu = math.exp(m.get("z", 1.96) * math.sqrt(2) * sigma) - 1, 1 - math.exp(-m.get("z", 1.96) * math.sqrt(2) * sigma)
        a, b = hodnoty[-2], hodnoty[-1]
        zmena = b["hodnota"] / a["hodnota"] - 1
        smer = "vzrostla" if zmena > 0 else "klesla"
        skutecna = zmena > nahoru or -zmena > dolu
        jine_lab = a.get("laborator") and b.get("laborator") and a["laborator"] != b["laborator"]
        vety = [f'Oproti {datum(a["datum"])} {smer} o {abs(zmena) * 100:.0f}\u00a0%.',   # každá věta zvlášť (<span>) – překlad po větách
                # lidsky; přesná hranice (± %) jen v bublině odkazu „Jak se to počítá“
                ("Pravděpodobně skutečná změna – rozdíl je větší, než jaký bývá mezi dvěma odběry jen náhodou. Stojí za řeč s lékařem."
                 if skutecna else "Takový rozdíl bývá mezi dvěma odběry i u zdravého člověka.")]
        hranice_t = f'Hranice běžného kolísání: +{nahoru * 100:.0f}\u00a0% / −{dolu * 100:.0f}\u00a0%'
        # pomalý posun jedním směrem: 3+ výsledky, každý další výš (nebo níž) a od prvního už přes hranici
        h = [r["hodnota"] for r in hodnoty]
        stale = len(h) >= 3 and (all(y > x for x, y in zip(h, h[1:])) or all(y < x for x, y in zip(h, h[1:])))
        celkem = h[-1] / h[0] - 1
        posun = False
        if stale and not skutecna and (celkem > nahoru or -celkem > dolu):
            skutecna = posun = True
            vety.append(f'Od {datum(hodnoty[0]["datum"])} ale {"stoupá" if celkem > 0 else "klesá"} při každém odběru, celkem o {abs(celkem) * 100:.0f}\u00a0% '
                        '– to už je pravděpodobně skutečný posun.')
            smer, zmena = ("vzrostla" if celkem > 0 else "klesla"), celkem
        lepsi = skutecna and LAB_PRIZNIVY.get(k, 0) * zmena > 0 and not (b.get("priznak") or "")   # zlepšení a v normě
        if lepsi:
            vety[1 if len(vety) > 1 and not posun else -1] = ("Pravděpodobně skutečná změna – a k lepšímu." if not posun else
                f'Od {datum(hodnoty[0]["datum"])} se při každém odběru zlepšuje, celkem o {abs(zmena) * 100:.0f}\u00a0% – pravděpodobně skutečný posun k lepšímu.')
        if skutecna:
            LAB_ZMENY[k] = (f'{"vzestup" if zmena > 0 else "pokles"} o {abs(zmena) * 100:.0f}\u00a0% {"od " + datum(hodnoty[0]["datum"]) if posun else "oproti " + datum(a["datum"])}'
                            + (" – zlepšení" if lepsi else " – pravděpodobně skutečná změna"), "ok" if lepsi else "warn")
        return (f'<p class="lab-rcv small">{chip("zlepšení" if lepsi else "dlouhodobý posun" if posun else "skutečná změna" if skutecna else "běžné kolísání", "ok" if lepsi else "warn" if skutecna else "neutral", True)} '
                + " ".join(f"<span>{e(x)}</span>" for x in vety
                           + (["Výsledky jsou z různých laboratoří, porovnání je méně jisté."] if jine_lab else [])
                           + (["Kolísání tohoto parametru známe jen z malých studií – hranice je orientační."] if p.get("jista") is False else []))
                + f'<span class="lab-rcv-o"><a href="jak.html#zmena" title="{e(hranice_t)}">Jak se to počítá</a>' + odkaz_zdr + '</span></p>')

    def lab_kotva(k):
        """Kotva karty parametru (laborator.html#lab-hdlcholesterol) – odkazuje na ni Přehled."""
        return "lab-" + re.sub(r"[^a-zA-Z0-9_-]", "", unicodedata.normalize("NFKD", k).encode("ascii", "ignore").decode()).lower()

    def lab_dialog(k, v):
        """Všechny hodnoty parametru v dialogu (jako „Zprávy (N)“ u diagnóz) – karta zůstane krátká."""
        did = "dlg-lab-" + re.sub(r"[^a-zA-Z0-9_-]", "", unicodedata.normalize("NFKD", k).encode("ascii", "ignore").decode())
        return (f'<button type="button" class="akce-t" aria-haspopup="dialog" onclick="document.getElementById(\'{did}\').showModal()">'
                f'Všechny hodnoty ({len(v)})</button>'
                f'<dialog class="dlg" id="{did}" aria-labelledby="{did}-h" onclick="if(event.target===this)this.close()"><div class="dlg-in">'
                f'<div class="dlg-hl"><div><h2 id="{did}-h">{e(k)}</h2><p class="small muted">Všechny hodnoty</p></div>'
                f'' + DLG_X + f'</div>'
                f'{lab_tabulka(v, True)}</div></dialog>')

    def lab_red_upoz(k, v):
        """Feritin / hemoglobin při léku na ředění krve: pod normou, skutečný pokles, nebo feritin pod 45 µg/l i „v normě“
        laboratoře → může jít o skryté krvácení (nedostatek železa často z chronické ztráty krve, hlavně z trávicího traktu –
        British Society of Gastroenterology 2021, PMID 34497146: 45 µg/l = navržená hranice pro hledání zdroje ztrát).
        Stejné upozornění na kartě v Laboratoři, v panelu Pozor na Přehledu a na listu Na návštěvu lékaře."""
        if not (na_redeni and v and re.match(r"ferritin|feritin|hemoglobin", k.lower())):
            return False
        posl = v[-1]
        jedn = next((r.get("jednotka") for r in reversed(v) if r.get("jednotka") not in (None, "neuvedeno", "bez jednotky")), "")
        return ((posl.get("priznak") or "") == "L" or str(LAB_ZMENY.get(k, ("",))[0]).startswith("pokles")
                or (re.match(r"ferritin|feritin", k.lower()) and isinstance(posl.get("hodnota"), (int, float)) and posl["hodnota"] < 45
                    and bool(re.search(r"µg/l|μg/l|ug/l|ng/ml", (jedn or "").lower()))))

    def lab_karta(k, v):
        posl = v[-1]
        jedn = next((r.get("jednotka") for r in reversed(v) if r.get("jednotka") not in (None, "neuvedeno", "bez jednotky")), "")
        ref = next(((r.get("ref_od"), r.get("ref_do")) for r in reversed(v) if r.get("ref_od") is not None or r.get("ref_do") is not None), (None, None))
        p = posl.get("priznak") or ""
        rok = posl["datum"][:4]
        stary = (DNES - jako_datum(posl["datum"])).days > 365
        red = lab_red_upoz(k, v)
        stav = (chip(f"pod normou · {rok}", "warn", True) if p == "L" else chip(f"nad normou · {rok}", "warn", True) if p == "H"
                else chip("v normě – zeptat se lékaře", "warn", True) if red   # „v normě“ zeleně by upozornění pod grafem popíralo
                else chip("v normě" + (f" · {rok}" if stary else ""), "neutral" if stary else "ok", True))   # rok jen u starého (jinak opakuje „poslední …“)
        body = [(jako_datum(r["datum"]), r["hodnota"], r.get("priznak") or "") for r in v]
        # při upozornění na skryté krvácení nepsat „běžné kolísání – bývá i u zdravého“: uklidňovalo by tam, kde má jít k lékaři
        zmena_html = "" if red else lab_zmena(k, v)
        red_pozor = ""
        if red:
            red_pozor = ('<div class="lek-pozor" style="margin:8px 0 0"><p class="small" style="margin:0"><span><b>Berete lék na ředění krve.</b></span> '
                         '<span>Pokles zásob železa nebo krevního barviva může být známkou skrytého krvácení, nejčastěji do trávicího traktu.</span> '
                         '<span>Proberte to s lékařem brzy, ne až při příští kontrole – lék sami nevysazujte.</span> '
                         '<span class="muted">Podle</span> <a href="https://pubmed.ncbi.nlm.nih.gov/34497146/" target="_blank" rel="noopener noreferrer">'
                         'doporučení British Society of Gastroenterology (2021)</a></p></div>')
        return (f'<div class="panel" id="{lab_kotva(k)}"><div class="lab-top"><div><h3>{ev(k)}</h3><div class="muted small num">poslední {datum(posl["datum"])}</div></div>{stav}</div>'
                f'<div class="lab-v">{cislo_lab(posl["hodnota"], k)}<small>{e(jedn)}</small></div>{svg_graf(body, jedn, ref, obdobi=True)}{zmena_html}{red_pozor}'
                + ('<p class="small muted" style="margin:4px 0 0">Laboratoř u této hodnoty normu neuvedla – výklad proberte s lékařem.</p>' if ref == (None, None) and len(v) > 1 else '')
                + ('<p class="small" style="margin:4px 0 0"><b>Poslední číslo je potřeba ověřit podle originálu zprávy.</b> '
                   + ('Takovou hodnotu člověk mít nemůže – nejspíš jde o překlep při přepisu.' if posl.get("_nespol") == "nemozne" else 'Bylo přepsané z fotky a zatím ho nikdo nezkontroloval.')
                   + ' Do simulací a výpočtů rizika se nepočítá.</p>' if posl.get("_nespol") else '')
                + (sim_odkaz("srdce", "Co cholesterol znamená pro riziko infarktu a mrtvice? Vyzkoušejte")
                   if SIM_OK["srdce"] and k in ("Cholesterol celkový", "HDL cholesterol", "LDL cholesterol") else "")
                + lab_dialog(k, v) + '</div>')
    poradi = sorted(sledovane, key=lambda k: (LAB_PORADI.index(k) if k in LAB_PORADI else 99, k))

    # odhad funkce ledvin z kreatininu: CKD-EPI 2021 bez rasy (Inker 2021, PMID 34554658); kategorie G1–G5 podle KDIGO 2024
    def egfr(kreat_umol, vek, zena):
        k, a = (0.7, -0.241) if zena else (0.9, -0.302)
        s = kreat_umol / 88.4   # µmol/l → mg/dl
        return 142 * min(s / k, 1) ** a * max(s / k, 1) ** -1.200 * 0.9938 ** vek * (1.012 if zena else 1)
    G_KAT = [(90, "G1", "normální nebo vysoká", "ok"), (60, "G2", "mírně snížená", "neutral"), (45, "G3a", "mírně až středně snížená", "warn"),
             (30, "G3b", "středně až výrazně snížená", "bad"), (15, "G4", "výrazně snížená", "bad"), (0, "G5", "selhání ledvin", "bad")]
    rok_nar, pohl = P.get("rok_narozeni", {}).get("hodnota"), str((P.get("pohlavi") or {}).get("hodnota") or "").lower()
    egfr_radky = []
    for r in sorted(D["laborator"], key=lambda r: r.get("datum", "")):
        n, j = r.get("parametr", "").lower(), str(r.get("jednotka") or "").lower().replace("µ", "u").replace("μ", "u")
        if (n.startswith("kreatinin") and "moč" not in n and "clear" not in n and isinstance(r.get("hodnota"), (int, float)) and not r.get("_nespol")
                and isinstance(rok_nar, int) and pohl in ("muz", "muž", "zena", "žena") and j in ("umol/l", "mg/dl")):
            vek = int(r["datum"][:4]) - rok_nar
            if vek >= 18:
                g = egfr(r["hodnota"] * (88.4 if j == "mg/dl" else 1), vek, pohl.startswith("z") or pohl.startswith("ž"))
                egfr_radky.append((r, g, next(t for t in G_KAT if g >= t[0])))
    if egfr_radky:
        r, g, kat = egfr_radky[-1]
        egfr_panel = (f'<div class="panel" id="egfr"><div class="lab-top"><div><h3>Funkce ledvin – odhad (eGFR)</h3>'
                      f'<div class="muted small num">z kreatininu {datum(r["datum"])}</div></div>{chip(kat[1] + " · " + kat[2], kat[3] if kat[3] != "ok" or (DNES - jako_datum(r["datum"])).days <= 365 else "neutral", True)}</div>'
                      f'<div class="lab-v">{g:.0f}<small>ml/min/1,73 m²</small></div>'
                      + (f'<p class="small muted" style="margin:4px 0 0">Dřívější: {", ".join(datum(x.get("datum")) + f": {gg:.0f}" for x, gg, _ in egfr_radky[:-1])}</p>' if len(egfr_radky) > 1 else "")
                      + '<details style="margin:8px 0 0"><summary class="small">Jak to číst</summary><p class="small" style="margin:6px 0 0">'
                      'Spočítáno z kreatininu, věku a pohlaví rovnicí CKD-EPI 2021 '
                      '(<a href="https://pubmed.ncbi.nlm.nih.gov/34554658/" target="_blank" rel="noopener noreferrer">Inker 2021</a>); kategorie podle '
                      '<a href="https://pubmed.ncbi.nlm.nih.gov/38490803/" target="_blank" rel="noopener noreferrer">KDIGO 2024</a>. Jeden výsledek nic nediagnostikuje: '
                      'nemoc ledvin se posuzuje až podle opakovaných odběrů (déle než 3 měsíce) a bílkoviny v moči. Kreatinin zvyšují i velká svalová hmota, '
                      'maso před odběrem nebo doplněk kreatin – odhad pak vychází horší, než ledviny jsou. Přesnější je doplnit cystatin C (ptejte se lékaře).</p></details></div>')
    else:
        egfr_panel = ""
    podle_data = {}
    for x in D["laborator"]:
        podle_data.setdefault(x.get("datum", ""), []).append(x)
    _zpr = {z["id"]: z for z in D["zpravy"]}

    def odber_html(d, r):
        """Jeden odběr: datum, co se vyšetřovalo (skupiny), kdo ho zadal / laboratoř, počet hodnot a stav; uvnitř tabulka po skupinách."""
        sk = sorted({lab_skupina(q.get("parametr")) for q in r}, key=LAB_SKUP_PORADI.index)
        ost = "Ostatní" in sk and len(sk) > 1   # „Ostatní“ v nadpisu nic neříká – ale nadpis nesmí zamlčet, že tam jsou i další hodnoty
        sk = [x for x in sk if x != "Ostatní"] or sk
        sk = [sk[0]] + [x[0].lower() + x[1:] for x in sk[1:]]   # „Krevní obraz, játra a cukr“ – velké jen první
        co = ", ".join(sk) + (" a další" if ost else "") if len(sk) <= 5 else ", ".join(sk[:4]) + " a další"
        z = _zpr.get(r[0].get("zprava"))
        lab = re.sub(r"\s*\(\?\)$", "", str(r[0].get("laborator") or ""))
        kdo = [nazev_odd(z)] if z and not (nazev_odd(z) == "Laboratoř" and lab and not lab.lower().startswith("neuveden")) else []
        if lab and not lab.lower().startswith("neuveden"):
            kdo.append(lab)
        mimo = sum(1 for q in r if q.get("priznak") in ("H", "L"))
        s_mezi = all(q.get("ref_od") is not None or q.get("ref_do") is not None for q in r)   # „vše v mezích“ jen když meze mají všechny
        stav = chip(f'{mimo} mimo normu', "warn") if mimo else chip("vše v normě", "ok") if s_mezi else ""
        hl = " " + slova_hledani(" ".join([datum(d), d, *kdo, lab]))   # bez „co“ – skupiny hledají řádky, ne celý odběr
        return (f'<details class="panel lab-den" data-s="{e(hl)}"><summary><span class="lab-den-d num">{datum(d)}</span>'
                f'<span class="lab-den-t"><b>{e(co)}</b><span class="small muted">{len(r)} {tvar(len(r), "hodnota", "hodnoty", "hodnot")}'
                f'{" · " + e(" · ".join(kdo)) if kdo else ""}</span></span>{stav}</summary>{lab_tabulka(r, skupiny=True)}'
                + (f'<p class="small" style="margin:12px 0 0"><a href="zprava-{e(z["id"])}.html">Otevřít zprávu&nbsp;→</a></p>' if z else "") + '</details>')
    vsechny = "".join(odber_html(d, r) for d, r in sorted(podle_data.items(), reverse=True))
    # jedna věta shrnutí lidskou řečí (testy s uživateli: „chybí mi, jestli je to celkově dobré“) – z posledního výsledku
    # každého parametru; u ředění krve navíc poslední INR nahoře
    _posl = [max(v, key=lambda r: r.get("datum") or "") for v in skupiny.values() if v]
    _slovni = {}   # kvalitativní výsledky („pozitivní“, „2+“ z proužku) – do souhrnu také, i když graf nemají
    for x in D["laborator"]:
        if isinstance(x.get("hodnota"), str) and x.get("datum"):
            _slovni.setdefault(lab_klic(x["parametr"]), []).append(x)
    _posl += [max(v, key=lambda r: r.get("datum") or "") for v in _slovni.values()]
    _mimo = sorted({r["parametr"] for r in _posl if (r.get("priznak") or "") in ("H", "L")})
    _inr = max((r for r in D["laborator"] if (r.get("parametr") or "").strip().upper() == "INR"), key=lambda r: r.get("datum") or "", default=None)
    # hodnoty s upozorněním „proberte s lékařem brzy“ (i v normě) – Přehled (panel Pozor) a list Na návštěvu lékaře
    LAB_BRZY = [(k, max(v, key=lambda r: r.get("datum") or "")) for k, v in sorted(skupiny.items())
                if lab_red_upoz(k, sorted(v, key=lambda r: r.get("datum") or ""))]
    _brzy_n = [k for k, _ in LAB_BRZY if k not in _mimo]
    lab_shrnuti = ""
    if _posl:
        lab_shrnuti = ('<div class="panel lab-shrnuti"><p style="margin:0">'
                       + (f'<b>Z {len(_posl)} vyšetřených hodnot {tvar(len(_mimo), "je", "jsou", "je")} při posledním měření mimo normu {len(_mimo)}:</b> {e(", ".join(_mimo))}. '
                          '<span>Neznamená to hned nemoc – proberte je s lékařem' + ('; ostatní jsou v normě.</span>' if not _brzy_n else '.</span>') if _mimo else
                          f'<b>Všech {len(_posl)} {tvar(len(_posl), "vyšetřená hodnota je", "vyšetřené hodnoty jsou", "vyšetřených hodnot je")} '
                          'při posledním měření v normě.</b>')
                       # počet karet s grafem (aspoň 2 odběry) je menší než počet hodnot – řekne, kde jsou ostatní
                       + (f' <span>Graf vývoje mají níž {len(sledovane)} z nich (změřené aspoň dvakrát), ostatní jsou dole ve Všech výsledcích podle data.</span>'
                          if sledovane and len(sledovane) < len(_posl) else "")
                       + (f' <span><b>{e(", ".join(_brzy_n))}</b> {"je" if len(_brzy_n) == 1 else "jsou"} v normě, ale u léku na ředění krve '
                          'stojí za to probrat to s lékařem brzy (viz karta níž).</span>' if _brzy_n else "")
                       + (f' <span>Poslední <b>INR {e(cislo(_inr["hodnota"]) if isinstance(_inr.get("hodnota"), (int, float)) else str(_inr.get("hodnota")))}</b> '
                          f'({datum(_inr.get("datum"))}) – cílové rozmezí vám určuje lékař.</span>' if _inr and na_redeni else "")
                       + '</p></div>')
    if podle_data:   # starý poslední odběr: hodnoty už nemusí platit – jedna věta nahoře (velká čísla v kartách jinak působí aktuálně)
        _pd = max(podle_data)
        _let = (DNES - jako_datum(_pd)).days // 365
        if _let >= 2:
            lab_shrnuti = (f'<div class="panel lab-shrnuti"><p style="margin:0"><b>Poslední odběr je z {datum(_pd)} – před {_let} {tvar(_let, "rokem", "lety", "lety")}.</b> '
                           '<span>Hodnoty už nemusí platit. Při příští preventivní prohlídce požádejte o nový odběr krve.</span></p></div>') + lab_shrnuti
    _krit = lab_kriticke(D["laborator"], na_redeni)
    if _krit:   # nad shrnutím: hodnoty, které laboratoř hlásí lékaři hned (RCPath G158) – laicky, bez paniky, s jasným krokem
        lab_shrnuti = ('<div class="panel lek-pozor lab-krit" role="alert"><p style="margin:0"><b>Velmi neobvyklá hodnota: '
                       + e(", ".join(f'{n} {cislo(r["hodnota"])} {r.get("jednotka") or ""}'.strip() + f' ({datum(r.get("datum"))})' for n, r in _krit))
                       + '.</b> <span>Laboratoř takové výsledky obvykle hlásí lékaři hned. Pokud o nich váš lékař ještě neví, '
                       'ozvěte se mu ještě dnes (mimo ordinační hodiny pohotovost). Při potížích – slabost, bušení srdce, zmatenost, '
                       f'krvácení – volejte {tel(CISLA.get("zachranka") or "112")}.</span></p></div>') + lab_shrnuti
    zapis_soubor("laborator.html", stranka("Laboratoř",
        hlava("Laboratoř", (f"{len(D['laborator'])} {tvar(len(D['laborator']), 'výsledek', 'výsledky', 'výsledků')} {('z let ' + min(podle_data)[:4] + '–' + max(podle_data)[:4]) if min(podle_data)[:4] != max(podle_data)[:4] else 'z roku ' + min(podle_data)[:4]}. Zelené pásmo = norma laboratoře, pokud je známá.")
              if podle_data else "Zatím žádné výsledky krve ani moči. Pošlete Claudovi výsledky z laboratoře (fotka nebo PDF) – uvidíte tu vývoj hodnot v čase.")
        + lab_shrnuti
        + (obdobi_ovladani(int(min(podle_data)[:4]), DNES.year, 10) if podle_data else "")
        + (f'<div class="labs">{"".join(lab_karta(k, sledovane[k]) for k in poradi)}{egfr_panel}</div>'
           + f'<div class="head"><h2>Všechny výsledky podle data</h2></div>{LAB_HLEDAT if len(podle_data) > 1 else ""}<div class="stack" style="gap:12px">{vsechny}</div>{LAB_HLEDAT_JS if len(podle_data) > 1 else ""}' if podle_data else ""), "laborator.html"))
    for k, v in skupiny.items():
        hledani.append({"t": k, "k": "Laboratoř", "u": f'laborator.html#{lab_kotva(k)}' if k in sledovane else "laborator.html", "s": ", ".join(f'{datum(r["datum"])}: {cislo(r["hodnota"])}' for r in sorted(v, key=lambda r: r["datum"])[-3:]), "x": k})

    # ===== léky a doplňky =====
    PORADI_KDY = ["nalacno", "snidane", "obed", "vecere", "pred_spanim", "dle_potreby"]
    uziva = sorted((x for x in D["leky"] if x.get("stav") in ("uziva", "obcas")),   # podle času užívání, pak léky před doplňky, abecedně
                   key=lambda x: (min((PORADI_KDY.index(k) for k in x.get("kdy") or [] if k in PORADI_KDY), default=99),
                                  x.get("typ") == "doplnek", (x.get("nazev") or "").lower()))
    hist = sorted([x for x in D["leky"] if x.get("stav") == "vysazeno"], key=lambda x: str(x.get("od") or ""), reverse=True)

    def pm_html(h):
        """Plusy a minusy doplňku (z hodnocení) ve dvou sloupcích."""
        if not (h.get("plusy") or h.get("minusy")):
            return ""
        sl = lambda t, cls, zn, xs: (f'<div class="pm-{cls}"><b>{t}</b><ul>' + "".join(f'<li><i class="zn" aria-hidden="true">{zn}</i><span>{ev(x)}</span></li>' for x in xs) + "</ul></div>") if xs else ""
        return f'<div class="pm">{sl("Pro", "plus", "+", h.get("plusy"))}{sl("Proti", "minus", "−", h.get("minusy"))}</div>'

    zdroje_vse = zdroje   # lek_dialog má vlastní proměnnou zdroje (seznam pod hodnocením)
    vek_ted = DNES.year - int(pv("rok_narozeni")) if pv("rok_narozeni") else None

    def lek_dialog(x, did):
        """Podrobnosti přípravku v okně: hodnocení, Pro / Proti, denní dávka (pruh vůči EFSA UL), načasování, zdroje."""
        radky = []
        for s_, mnozstvi in denni_davka(x):
            jedn = s_["jednotka"].replace("ug", "µg")
            mn = f'<span class="num">{cislo(round(mnozstvi, 2))} {e(jedn)}</span>'
            mnozstvi, j2 = na_jednotku_ul(s_["latka"], mnozstvi, jedn)
            if j2 != jedn:   # vitamin D v IU → i v µg
                jedn = j2
                mn = mn.replace("</span>", f' = {cislo(round(mnozstvi, 1))} µg</span>')
            ul = ul_pro(s_["latka"], jedn)
            if ul:
                pct = mnozstvi / ul[1] * 100
                cls = "bad" if pct > 100 else "warn" if pct > 75 else ""
                radky.append(f'<span>{e(s_["latka"])}</span>{mn}<span class="num muted">{pct:.0f} %</span>'
                             f'<div class="bar" title="{pct:.0f} % horní bezpečné hranice EFSA ({e(ul[3])})"><span class="{cls}" style="width:{min(pct, 100):.1f}%"></span></div>')
            else:
                radky.append(f'<span>{e(s_["latka"])}</span>{mn}<span></span>')
        s_pruhem = any('class="bar"' in r for r in radky)
        if not radky:   # u léků na předpis je složení dané názvem a dávkou – hláška o etiketě by mátla
            slozeni = '<p class="small muted">Složení zatím neznámé – chybí údaj z etikety.</p>' if x.get("typ") == "doplnek" else ""
        elif len(radky) > 1 or s_pruhem:   # jedna látka bez hranice = totéž co dávka v hlavičce → nezobrazovat
            slozeni = f'<div class="dose">{"".join(radky)}</div>' + (
                '<p class="small muted">Procento a pruh ukazují, kolik z nejvyšší bezpečné denní dávky berete (hranice EFSA pro dospělé). Plný pruh by znamenal hranici.</p>' if s_pruhem else "")
        else:
            slozeni = ""
        nazev = (x.get("nazev") or "").partition("(")[0]   # údaje z obalu (výrobce, balení) v okně nejsou – nepomáhají rozhodnout
        h = x.get("hodnoceni") or {}
        rozvrh = x.get("rozvrh") or {}
        kdy = ", ".join(dict(SLOTY).get(k, k) for k in x.get("kdy") or [])
        meta = " · ".join(f"<span>{t}</span>" for t in (e(x.get("davkovani") or ""), e(kdy), e(rozvrh.get("jak") or "")) if t)
        hod = ""
        if h:
            hod = (f'<div class="lek-st">{chip(VERDIKT_T.get(h.get("verdikt"), h.get("verdikt")), VERDIKT.get(h.get("verdikt"), "neutral"), True)}'
                   + (f'<span class="muted small">{e(DRUH[h["druh"]][0])}</span>' if h.get("druh") in DRUH else "") + '</div>'
                   + f'<p>{ev(h.get("text"))}</p>' + pm_html(h))
        zdroje = (f'<details><summary>Zdroje ({len(h["zdroje"])})</summary><ul class="small">'
                  + "".join("<li>" + zdroj_odkaz(z) + "</li>" for z in h["zdroje"]) + '</ul></details>') if h.get("zdroje") else ""
        kosti = "".join(f'<p class="small"><span>{e(t)}</span>' + (f' <a href="zdroj-{e(z)}.html">Zdroj</a>' if z in zdroje_vse else "") + '</p>'
                        for t, z in lek_kosti(x, vek_ted))
        kosti = f'<div><div class="eyebrow">Kosti a pády – probrat s lékařem</div>{kosti}</div>' if kosti else ""
        # „Na co si dát pozor“: u léku na ředění krve pevný obecný blok (MedlinePlus, NICE NG232), u ostatních volitelné
        # pole pozor[] (krátké věty z SPC/PIL, zdroj v pozor_zdroje) – reference/data.md → leky.json
        pozor_li = []
        zk = lambda zid, t: f' (<a href="zdroj-{e(zid)}.html">{e(t)}</a>)' if zid in zdroje_vse else ""   # zdroj jen když je v zdroje.json
        if je_na_redeni(x):
            vka = any(k in ((x.get("ucinna_latka") or "") + " " + (x.get("nazev") or "")).lower() for k in VKA)
            pozor_li += ['<b>Známky krvácení – ozvěte se lékaři hned:</b> černá nebo krvavá stolice, krev v moči, krvácení z nosu nebo dásní, '
                         'které nepřestává, vykašlávání či zvracení krve, velké modřiny bez úrazu, náhlá silná bolest hlavy.',
                         f'<b>Po úderu do hlavy</b> jděte ještě týž den k lékaři nebo na pohotovost, i když se cítíte dobře{zk("nice_ng232_2023", "NICE NG232")}.',
                         '<b>Nový lék, doplněk nebo bylinku</b> (i proti bolesti, ginkgo, rybí tuk, třezalku) nejdřív proberte s lékařem nebo v lékárně.']
            if vka:
                pozor_li += ['<b>Vitamin K jezte pravidelně, bez velkých výkyvů</b> – listová zelenina (kapusta, špenát, brokolice) nevadí, '
                             'jen ať jí není jeden týden hodně a druhý vůbec. <a href="jidelnicek.html">Strava&nbsp;→</a>',
                             'Účinek hlídá krevní test <b>INR</b> – výsledky a vývoj najdete v <a href="laborator.html">Laboratoři&nbsp;→</a>']
                pozor_li[-1] += zk("medlineplus_warfarin", "MedlinePlus")
        pozor_li += [ev(t) for t in x.get("pozor") or []]
        pozor_z = ", ".join(zdroj_odkaz(z) for z in x.get("pozor_zdroje") or [])
        pozor = (f'<div class="lek-pozor"><div class="eyebrow">Na co si dát pozor</div><ul class="small" style="margin:4px 0 0;padding-left:18px">'
                 + "".join(f'<li>{t}</li>' for t in pozor_li) + '</ul>'
                 + (f'<p class="small muted" style="margin:4px 0 0">Podle: {pozor_z}</p>' if pozor_z else "") + '</div>') if pozor_li else ""
        # „Co to je“ (1–2 laické věty z bodu 1 příbalové informace) a odkaz na leták: kód SÚKL → stránka přípravku
        # v databázi SÚKL (vždy aktuální PIL a SPC; tools/sukl.py), jinde letak_url – reference/data.md → leky.json
        co = ""
        if x.get("co_to_je"):
            co_z = ", ".join(zdroj_odkaz(z) for z in x.get("co_to_je_zdroje") or [])
            co = (f'<div><div class="eyebrow">Co to je</div><p class="small">{ev(x["co_to_je"])}'
                  + (f' <span class="muted">({co_z})</span>' if co_z else "") + '</p></div>')
        kod = str(x.get("sukl") or "").strip()
        lurl = SUKL_LEK.format(kod) if re.fullmatch(r"\d{7}", kod) else (x.get("letak_url") or "")
        letak = (f'<p class="small"><a href="{e(lurl)}" target="_blank" rel="noopener">Příbalový leták'
                 + (' a souhrn údajů (SÚKL)' if re.fullmatch(r"\d{7}", kod) else '') + '&nbsp;↗</a></p>') if lurl.startswith("https://") else ""
        vys = x.get("stav") == "vysazeno"   # historie léků: období a proč skončil, místo dávkování „kdy brát“
        if vys:
            meta = f'<span>Užíváno {datum(x.get("od"))} – {datum(x.get("do"))}</span>' + (f' · <span>{e(x["davkovani"])}</span>' if x.get("davkovani") else "")
        konec = (f'<div><div class="eyebrow">Proč skončil</div><p class="small">{ev(x["duvod_vysazeni"])}</p></div>'
                 if vys and x.get("duvod_vysazeni") else "")
        return (f'<dialog class="dlg dlg-w" id="{did}" aria-labelledby="{did}-h" onclick="if(event.target===this)this.close()"><div class="dlg-in">'
                f'<div class="dlg-hl"><div><h2 id="{did}-h">{e(nazev.strip())}</h2><p class="small">{meta}</p>'
                + (f'<p class="small muted">{"Důvod: " if vys else ""}{e(x["duvod"])}</p>' if x.get("duvod") else "") + '</div>'
                f'' + DLG_X + f'</div>'
                + '<div class="lek-dlg">' + konec + co + hod
                + (f'<div><div class="eyebrow">Složení denní dávky</div>{slozeni}</div>' if slozeni else "")
                + (f'<div><div class="eyebrow">Proč v tuto dobu</div><p class="small">{ev(rozvrh["proc"])}</p></div>' if rozvrh.get("proc") else "")
                + (f'<div class="lek-pozor"><div class="eyebrow">Pozor – střet s lékem, který berete</div><p class="small">{ev(x["interakce_aktualni"])}</p></div>'
                   if x.get("interakce_aktualni") else "")
                + (f'<div><div class="eyebrow">Může se tlouct s léky</div><p class="small">{ev(x["interakce_leky"])}. '
                   '<span>Kdybyste některý z nich dostal, řekněte lékaři nebo v lékárně, že tento přípravek berete.</span>'
                   + (" " + ", ".join(zdroj_odkaz(z) for z in x.get("interakce_zdroje") or []) if x.get("interakce_zdroje") else "") + '</p></div>'
                   if x.get("interakce_leky") else "")
                + pozor + kosti + zdroje + letak + '</div></div></dialog>')

    NEUV_HTML = '<span class="muted small">neuvedeno</span>'

    def lek_radek(x):
        did = "dlg-lek-" + re.sub(r"[^a-zA-Z0-9_-]", "", str(x.get("id") or id(x)))
        h = x.get("hodnoceni") or {}
        jak = (x.get("rozvrh") or {}).get("jak")
        stitky = (   # bez „na předpis“ – panel se tak jmenuje
            chip("pozor: interakce", "warn", True) if x.get("interakce_aktualni") else "") + (
            chip(VERDIKT_T.get(h.get("verdikt"), h.get("verdikt")), VERDIKT.get(h.get("verdikt"), "neutral"), True) if h else "")
        return (f'<div class="dn-r"><span class="dn-n"><b>{e(kratky(x))}</b>'
                f'<span class="muted small">{e(x.get("davkovani") or "dávkování neuvedeno")}{" · " + e(jak) if jak else ""}</span></span>'
                f'<span class="lek-st">{stitky}</span>'
                f'<button type="button" class="akce-t" aria-haspopup="dialog" onclick="document.getElementById(\'{did}\').showModal()">Podrobnosti ›</button>'
                + lek_dialog(x, did) + '</div>')

    def den_osa(polozky, nadpis, rev=None, stav=""):
        """Svislá osa dne: jen časy, kdy se něco bere (prázdné skryté); bez určeného času na konci."""
        if not polozky:
            return ""
        radky = []
        for slot, jm in SLOTY:
            xs = [x for x in polozky if (x.get("kdy") or [None])[0] == slot]
            if xs:
                radky.append(f'<div class="dn-c">{jm}</div><div class="dn-s">{"".join(lek_radek(x) for x in xs)}</div>')
        bez = [x for x in polozky if not x.get("kdy") or x["kdy"][0] not in dict(SLOTY)]
        if bez:
            radky.append(f'<div class="dn-c">Neurčeno</div><div class="dn-s">{"".join(lek_radek(x) for x in bez)}</div>')
        hl = f'<div class="ph"><h2>{nadpis}</h2>' + (f'<span class="muted small">revize {datum(rev.get("datum"))}</span>' if rev else "") + '</div>'
        uvod = f'<p class="small" style="margin:0 0 8px">{e(rev.get("souhrn") or rev.get("text"))}</p>' if rev else ""
        zdr = (f'<details style="margin-top:8px"><summary>Zdroje revize ({len(rev["zdroje"])})</summary><ul class="small">'
               + "".join("<li>" + zdroj_odkaz(z) + "</li>" for z in rev["zdroje"]) + '</ul></details>') if rev and rev.get("zdroje") else ""
        return f'<div class="panel">{hl}{uvod}{stav}<div class="dn">{"".join(radky)}</div>{zdr}</div>'

    SLOTY = [("nalacno", "Nalačno"), ("snidane", "Snídaně"), ("obed", "Oběd"), ("vecere", "Večeře"), ("pred_spanim", "Před spaním"), ("dle_potreby", "Podle potřeby")]

    def kratky(x):
        return (x.get("nazev") or "").split("(")[0].strip()

    leky_rx = [x for x in uziva if x.get("typ") != "doplnek"]
    stretu = [x for x in uziva if x.get("interakce_aktualni")]
    rev = next((x for x in D["doporuceni"] if x.get("tema") == "doplňky" and x.get("stav") == "aktivni"), None)
    doplnky_u = [x for x in uziva if x.get("typ") == "doplnek"]
    # „nic nenalezeno“ smí web říct jen po skutečné kontrole (revize doplňků + u každého doplňku vyplněné interakce_leky)
    # a nikdy jako ✓ – nenalezeno ≠ bezpečné (hodnotitelé: zelená fajfka u warfarinu + ginkga falešně uklidňuje)
    overeno = bool(rev) and bool(doplnky_u) and all(x.get("interakce_leky") for x in doplnky_u)
    # automatická pojistka: známé rizikové kombinace mezi tím, co uživatel bere (nezávisle na ruční revizi)
    komb = rizikove_kombinace(uziva)
    if stretu:
        ia_stav = (f'<p class="ia-stav ia-pozor">⚠<span><b>Interakce:</b> pozor u {len(stretu)} '
                   f'{tvar(len(stretu), "přípravku", "přípravků", "přípravků")} – podrobnosti u nich; proberte s lékařem nebo v lékárně.</span></p>')
    elif overeno:
        ia_stav = (f'<p class="ia-stav">ⓘ<span><b>Interakce:</b> <span>Revize {datum(rev.get("datum"))} v ověřených zdrojích nenašla střet mezi vašimi přípravky.</span> '
                   '<span>Neznamená to jistotu – každý nový lék, doplněk nebo bylinu ukažte lékaři nebo lékárníkovi.</span></span></p>')
    elif doplnky_u and leky_rx:
        # nad osou je známá riziková kombinace → nepsat „nikdo nezkontroloval“ (laik by to četl jako rozpor)
        ia_stav = ('<p class="ia-stav ia-pozor">ⓘ<span><b>Interakce:</b> <span>'
                   + (f'Výše {tvar(len(komb), "je známá riziková kombinace", "jsou známé rizikové kombinace", "jsou známé rizikové kombinace")}; '
                      'celou kontrolu všech přípravků zatím nikdo neudělal.' if komb else
                      'Léky a doplňky zatím nikdo nezkontroloval, jestli se spolu nesnesou.') + '</span> '
                   '<span>Řekněte Claudovi „zkontroluj interakce“, nebo se zeptejte v lékárně – doplňky a byliny mohou měnit účinek léků.</span></span></p>')
    else:
        ia_stav = ""
    interakce = ""
    # stejný MessageBar (warning) jako panel Pozor na Přehledu: ikona „!“ + nadpis h2, výchozí okraj panelu
    komb_html = ('<section class="panel pz komb" aria-labelledby="komb-h"><div class="pz-in"><span class="pz-ik" aria-hidden="true">!</span><div>'
                 '<h2 id="komb-h">Pozor na tyto kombinace</h2><ul class="pz-l">'
                 + "".join(f'<li><b>{e(a)} + {e(b)}</b> – {e(t)}'
                           + (f' <a href="zdroj-{e(z)}.html">zdroj&nbsp;→</a>' if z in zdroje else "") + '</li>'
                           for t, z, a, b in komb)
                 + '</ul><p class="small muted" style="margin:6px 0 0">Nic sami nevysazujte – proberte to s lékařem nebo v lékárně.</p></div></div></section>') if komb else ""
    hd = lambda x: "dlg-hist-" + re.sub(r"[^a-zA-Z0-9_-]", "", str(x.get("id") or id(x)))
    # historie: výchozí řazení podle názvu, přepínač na datum (nejnověji ukončené nahoře), hledání podle názvu za psaní
    t_hist = "".join(f'<tr data-n="{e(bez_diakritiky(x.get("nazev") or "").lower())}" data-d="{e(str(x.get("do") or x.get("od") or ""))}">'
                     f'<td>{e(x.get("nazev"))}</td><td class="num">{datum(x.get("od"))} – {datum(x.get("do"))}</td>'
                     f'<td class="hist-a"><button type="button" class="akce-t" aria-haspopup="dialog" onclick="document.getElementById(\'{hd(x)}\').showModal()">Podrobnosti ›</button>'
                     + lek_dialog(x, hd(x)) + '</td></tr>'
                     for x in sorted(hist, key=lambda x: bez_diakritiky(x.get("nazev") or "").lower()))
    # klasické řazení: klik na záhlaví sloupce (Přípravek / Období) řadí, další klik obrátí směr; šipka ukazuje směr
    hist_ovl = ('<div class="hist-ovl">' + pole_hledani('<input type="search" id="hq" class="big-search" placeholder="Hledat podle názvu…" aria-label="Hledat v historii léků">') + '</div>'
                '<p id="hnic" class="muted small" hidden>Nic nenalezeno.</p>'
                "<script>" + JS_ZVYRAZNI + "(()=>{const T=document.getElementById('hist-t'),Q=document.getElementById('hq'),N=document.getElementById('hnic');"
                "" + JS_NORM + ""
                "const R=[...T.rows],PS=50,G=document.getElementById('hpg');let pg=0;"
                # stránkování po 50 (jen když je víc položek); hledání a řazení vrací na 1. stranu
                "const ukaz=()=>{const V=R.filter(r=>r.dataset.f!=='1'),n=Math.max(1,Math.ceil(V.length/PS));if(pg>=n)pg=n-1;"
                "R.forEach(r=>r.hidden=true);V.forEach((r,i)=>r.hidden=i<pg*PS||i>=(pg+1)*PS);N.hidden=V.length>0;"
                "if(G){G.hidden=V.length<=PS;G.querySelector('.pg-t').textContent='Strana '+(pg+1)+' z '+n;G.querySelector('.pg-p').disabled=pg===0;G.querySelector('.pg-n').disabled=pg>=n-1}};"
                "if(G)G.querySelectorAll('button').forEach(b=>b.onclick=()=>{pg+=b.classList.contains('pg-n')?1:-1;ukaz();T.closest('.panel').scrollIntoView({block:'start'})});"
                "Q.addEventListener('input',()=>{const t=norm(Q.value).split(/\\s+/).filter(Boolean),q=t.length?evSlova(R.map(r=>r.dataset.n),t):[];"
                "R.forEach(r=>r.dataset.f=q.length&&!q.every(w=>evMa(r.dataset.n,w))?'1':'0');pg=0;ukaz();zvyrazni(R.filter(r=>!r.hidden),q)});ukaz();"
                "const H=[...T.closest('table').querySelectorAll('th[data-s]')];"
                "H.forEach(th=>th.querySelector('button').onclick=()=>{const k=th.dataset.s;"
                "const sm=th.getAttribute('aria-sort')==='ascending'?'descending':th.getAttribute('aria-sort')==='descending'?'ascending':(k==='d'?'descending':'ascending');"
                "H.forEach(x=>{x.removeAttribute('aria-sort');x.querySelector('.sip').textContent=''});th.setAttribute('aria-sort',sm);"
                "th.querySelector('.sip').textContent=sm==='ascending'?'▲':'▼';const z=sm==='ascending'?1:-1;"
                "R.sort((a,c)=>{const x=a.dataset[k],y=c.dataset[k];return !x-!y||z*x.localeCompare(y)}).forEach(r=>T.appendChild(r));pg=0;ukaz()})})()</script>"
                ) if len(hist) > 1 else ""
    th_raz = (lambda k, t, sm="": f'<th data-s="{k}"{f" aria-sort={chr(34)}{sm}{chr(34)}" if sm else ""}><button type="button" class="th-raz">{t}'
              f'<span class="sip" aria-hidden="true">{"▲" if sm == "ascending" else ""}</span></button></th>') if len(hist) > 1 else (lambda k, t, sm="": f"<th>{t}</th>")
    zapis_soubor("leky.html", stranka("Léky a doplňky",
        hlava("Léky a doplňky", "")   # léky před doplňky; co uživatel nebere, se nevypisuje (ani „žádný lék na předpis“)
        + komb_html
        + den_osa(leky_rx, "Léky na předpis", stav=ia_stav)
        + den_osa([x for x in uziva if x.get("typ") == "doplnek"], "Doplňky", rev, "" if leky_rx else ia_stav) + interakce
        + ('<p class="note">Změny léků jen po dohodě s lékařem.</p>' if leky_rx else "")   # bez léků na předpis zbytečné
        + ('' if uziva or hist else '<div class="panel"><p style="margin:0">Zatím tu nic není. Řekněte Claudovi, jaké léky a doplňky berete – stačí vyfotit krabičky nebo lékový záznam z eReceptu. Zapíše, kdy je brát, a zkontroluje, jestli se spolu nepotkávají.</p></div>')
        # historie: řádek = název a období, podrobnosti (důvod, proč skončil, Co to je, leták) v okně; nad 50 položek stránkování
        + (f'<section class="panel" aria-labelledby="hist-h"><h2 id="hist-h" style="margin:0;font-size:1.25rem">Historie léků</h2><div style="margin-top:12px">{hist_ovl.split("<script>")[0]}<div class="tw"><table class="stk"><thead><tr>{th_raz("n", "Přípravek", "ascending")}{th_raz("d", "Období")}<th><span class="sr">Podrobnosti</span></th></tr></thead>'
           f'<tbody id="hist-t">{t_hist}</tbody></table></div>'
           + ('<nav class="pg" id="hpg" aria-label="Stránky historie léků" hidden><button type="button" class="akce-t pg-p">‹ Předchozí</button>'
              '<span class="pg-t small muted" aria-live="polite"></span><button type="button" class="akce-t pg-n">Další ›</button></nav>' if len(hist) > 50 else "")
           + f'{"<script>" + hist_ovl.split("<script>")[1] if hist_ovl else ""}</div></section>' if hist else ""), "leky.html"))
    for x in D["leky"]:
        hledani.append({"t": x.get("nazev"), "k": "Lék / doplněk", "u": "leky.html", "s": f'{ {"uziva": "užívá", "obcas": "občas", "vysazeno": "vysazeno"}.get(x.get("stav"), x.get("stav") or "")} · {x.get("davkovani") or ""}',
                        "x": " ".join(str(x.get(k) or "") for k in ("nazev", "ucinna_latka", "duvod", "poznamka"))})

    # ===== plán =====
    planovano = sorted([x for x in D["plan"] if x.get("stav") == "planovano" and x.get("typ") != "otazka"], key=lambda x: str(x.get("termin") or "9999"))
    otazky = [x for x in D["plan"] if x.get("stav") == "planovano" and x.get("typ") == "otazka"]
    hotovo = sorted([x for x in D["plan"] if x.get("stav") != "planovano"], key=lambda x: str(x.get("termin") or ""), reverse=True)
    TYP = {"prevence": "prevence", "kontrola": "kontrola", "ockovani": "očkování", "vysetreni": "vyšetření", "revize": "revize", "ukol": "úkol"}

    # kalendář: .ics pro každý termín s datem (celodenní událost, připomínka den předem a v 9:00 v den termínu)
    os.makedirs(os.path.join(OUT, "kalendar"), exist_ok=True)
    ics_esc = lambda s: str(s).replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    def kratky_nazev(x):
        return x["nazev"].split("(")[0].split(" – ")[0].strip()

    def ics_fold(radek):
        """Zalomení řádků podle RFC 5545 (max. 75 bajtů, pokračování začíná mezerou)."""
        out, b = [], radek.encode("utf-8")
        while len(b) > 73:
            i = 73
            while (b[i] & 0xC0) == 0x80:   # nezlomit uprostřed znaku UTF-8
                i -= 1
            out.append(b[:i].decode("utf-8"))
            b = b[i:]
        out.append(b.decode("utf-8"))
        return "\r\n ".join(out) + "\r\n"

    def ics_vevent(x):
        d0 = jako_datum(x["termin"])
        popis = f'{x["nazev"]}\n\nZ aplikace Evido ({TYP.get(x.get("typ"), x.get("typ"))}). Nenahrazuje lékaře ani jiné zdravotníky.'
        return ("BEGIN:VEVENT\r\n" + ics_fold(f'UID:{x["id"]}@moje-zdravi.local') + f"DTSTAMP:{stamp}\r\n"
                f'DTSTART;VALUE=DATE:{d0:%Y%m%d}\r\nDTEND;VALUE=DATE:{d0 + dt.timedelta(days=1):%Y%m%d}\r\n'
                + ics_fold(f"SUMMARY:{ics_esc(kratky_nazev(x))}") + ics_fold(f"DESCRIPTION:{ics_esc(popis)}") + "TRANSP:TRANSPARENT\r\n"
                "BEGIN:VALARM\r\nACTION:DISPLAY\r\nDESCRIPTION:Připomínka\r\nTRIGGER:-PT15H\r\nEND:VALARM\r\nEND:VEVENT\r\n")

    def ics_soubor(udalosti):
        return ("BEGIN:VCALENDAR\r\nVERSION:2.0\r\nPRODID:-//Moje zdravi//web.py//CS\r\nCALSCALE:GREGORIAN\r\nMETHOD:PUBLISH\r\n"
                + "".join(udalosti) + "END:VCALENDAR\r\n")
    s_datem = [x for x in planovano if x.get("termin") and len(x["termin"]) >= 7]
    for x in s_datem:
        with open(os.path.join(OUT, "kalendar", f'{x["id"]}.ics'), "w", encoding="utf-8", newline="") as f:
            f.write(ics_soubor([ics_vevent(x)]))

    def kal_menu(x, popisek="Přidat do kalendáře", jen_ikona=False):
        """iPhone/iPad: kalendář v iPhonu (.ics → systémové okno, i pro Google účet přidaný v iPhonu) nebo Google.
        Android: Google nebo soubor (telefon nabídne aplikaci). Počítač: Google, Outlook na webu, stáhnout .ics."""
        if not (x.get("termin") and len(x["termin"]) >= 7):
            return ""
        d0 = jako_datum(x["termin"])
        g = ("https://calendar.google.com/calendar/render?action=TEMPLATE&amp;text=" + urllib.parse.quote(kratky_nazev(x))
             + f"&amp;dates={d0:%Y%m%d}/{d0 + dt.timedelta(days=1):%Y%m%d}")
        o = ("https://outlook.live.com/calendar/0/deeplink/compose?path=%2Fcalendar%2Faction%2Fcompose&amp;rru=addevent&amp;subject="
             + urllib.parse.quote(kratky_nazev(x)) + f"&amp;startdt={d0:%Y-%m-%d}&amp;enddt={d0 + dt.timedelta(days=1):%Y-%m-%d}&amp;allday=true")
        ics = f'kalendar/{x["id"]}.ics'
        nova = '<span class="sr">(otevře se v nové záložce)</span>'
        _ik = " kal-ik" if jen_ikona else ""
        _ti = ' title="' + e(popisek) + '"' if jen_ikona else ""
        _po = '<span class="sr">' + e(popisek) + '</span>' if jen_ikona else e(popisek)
        return (f'<details class="kalmenu"><summary class="btn ghost sm{_ik}"{_ti}>{ikona("cal")}{_po}</summary><div class="kalpop">'
                f'<a href="{g}" target="_blank" rel="noopener noreferrer"><b>Google Kalendář ↗</b>{nova}</a>'
                f'<a class="k-pc" href="{o}" target="_blank" rel="noopener noreferrer"><b>Outlook.com ↗</b>{nova}</a>'
                f'<a class="k-pc" href="{ics}" download type="text/calendar"><b>Stáhnout soubor (.ics)</b></a>'
                f'<a class="k-ios" href="{ics}" type="text/calendar"><b>Kalendář v iPhonu</b></a>'
                f'<a class="k-and" href="{ics}" type="text/calendar"><b>Jiná aplikace</b></a>'
                '</div></details>')

    def kal_tiche(x):   # tichá „Přidat do kalendáře“ (Fluent subtle) – stejně na Přehledu i v Plánu
        return kal_menu(x).replace('class="kalmenu"', 'class="kalmenu tiche"', 1)

    def plan_li(x):
        t, c = kdy(x.get("termin"))
        return (f'<li class="pl{" po" if c == "bad" else ""}" data-ukol="{e(x.get("id") or "")}"><div class="when"><b>{datum(x.get("termin")) or "—"}</b>{chip(t, c)}</div>'
                f'<div class="pl-txt"><div>{e(x.get("nazev"))}</div>{uk_akce(kratky_nazev(x), kal_tiche(x))}</div></li>')
    STAV_PLAN = {"planovano": "plánováno", "hotovo": "hotovo", "zruseno": "zrušeno"}
    _pt = "".join(plan_li(x) for x in planovano if x.get("termin") and (jako_datum(x["termin"]) - DNES).days <= 400)
    # potíže po lhůtě (pripad_po_lhute) nahoře – termín nemají, ale k lékaři je čas teď
    _pt = "".join(f'<li class="pl po"><div class="when"><b>teď</b>{chip("čas k lékaři", "warn")}</div>'
                  f'<div class="pl-txt"><div><a href="pripady.html#{e(p_["id"])}">{e(p_.get("nazev"))}</a> – {e(pripad_po_lhute(p_))}. '
                  'Objednejte se a napište Claudovi termín.</div></div></li>'
                  for p_ in D["pripady"] if pripad_po_lhute(p_)) + _pt
    plan_terminy = ('<div class="panel"><div class="ph"><h2>Termíny a úkoly</h2></div>'
                    + (f'<ul class="list">{_pt}</ul>' if _pt else '<p class="small muted" style="margin:0">Žádný termín. Až budete objednaní (k lékaři, na odběr, očkování), řekněte to Claudovi – termín sem zapíše a připomene.</p>') + '</div>')
    plan_otazky = (f'<div class="panel"><div class="ph"><h2>Otázky pro lékaře</h2></div>'
                   + '<p class="small muted" style="margin:0 0 8px">Vezměte si je na příští návštěvu – <a href="navsteva.html">list k vytištění i s léky a výsledky&nbsp;→</a></p>'
                   + '<ul class="list">'
                   + ("".join(f'<li><div>{ev(x.get("nazev"))}</div></li>' for x in otazky)
                      or "{PLAN_OTAZKY_PRAZDNE}") + "</ul></div>")   # doplní se u zápisu plan.html – navržené otázky (_navrh) vznikají až u listu Na návštěvu
    plan_hotovo = (f'<details class="panel"><summary>Hotové a zrušené ({len(hotovo)})</summary><ul class="list" style="margin-top:8px">'
                   + "".join(f'<li><div class="when"><b>{datum(x.get("termin")) or "—"}</b>{chip(STAV_PLAN.get(x.get("stav"), x.get("stav")), "neutral")}</div><div class="small">{e(x.get("nazev"))}</div></li>' for x in hotovo)
                   + "</ul></details>") if hotovo else ""

    # ===== diagnózy, očkování, rodina, lékaři =====

    def dg_oblast(x):
        return x.get("oblast") if x.get("oblast") in OBLASTI else ((mkn_kapitola(x.get("mkn10")) or (None, "ostatni"))[1])

    def dg_karta(x):
        st = DG_STAV.get(x.get("stav"), ("neznámý stav", "neutral"))   # neznámou hodnotu z dat neukazovat doslova
        dgid = re.sub(r"[^a-zA-Z0-9_-]", "", str(x.get("id") or ""))
        mm = misto_diagnozy(x)[0]
        return (f'<div class="panel{" dg-pryc" if x.get("stav") == "prodelana" else ""}"' + (f' id="dg-{dgid}"' if dgid else "") + f'><div class="ph"><span class="num muted small">od {datum(x.get("od")) or "?"}</span>'
                f'<span class="dg-ch">{chip(st[0], st[1]) if x.get("stav") != "aktivni" else ""}{" " + mkn_chip(x["mkn10"]) if x.get("mkn10") else ""}</span></div>'
                f'<p><i class="mp-dot dg-dot st-{st_dg(x)}" aria-hidden="true"></i><b class="dg-nm">{ev(dg_nazev(x))}</b></p>'
                + (f'<p class="small muted dg-orig">Ve zprávě: {ev(x.get("nazev"))}</p>' if x.get("laicky") else "")
                + f'<div class="muted small">{e((lekari.get(x.get("stanovil")) or {}).get("jmeno", x.get("stanovil") or ""))}</div>{dg_zpravy(x)}<a class="dg-mapa" href="mapa.html#m={mm}">Ukázat na mapě</a></div>')

    zpr_id = {z["id"]: z for z in D["zpravy"]}

    def dg_zpravy(x):
        """Zprávy k diagnóze: jedna = přímý odkaz; víc = tlačítko, které otevře okno se všemi (podle data)."""
        ids = [i for i in dict.fromkeys([x.get("zdroj_id"), *(x.get("zpravy") or [])]) if i in zpr_id]
        if not ids:
            return ""
        sipka = '<svg class="dg-sip" viewBox="0 0 24 24" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg>'
        if len(ids) == 1:
            z = zpr_id[ids[0]]
            return (f'<a class="dg-zpr" href="zprava-{e(ids[0])}.html">{ikona("doc")}<span>Zpráva</span>'
                    f'<span class="muted">{datum(z.get("datum"))}</span>{sipka}</a>')
        did = "dlg-" + re.sub(r"[^a-zA-Z0-9_-]", "", str(x.get("id") or id(x)))
        radky = []
        for i in sorted(ids, key=lambda i: zpr_id[i].get("datum", "")):
            z = zpr_id[i]
            lek = (lekari.get(z.get("lekar")) or {}).get("jmeno", "")
            zdroj = chip("z ní pochází", "accent") if i == x.get("zdroj_id") else ""
            radky.append(f'<li><a href="zprava-{e(i)}.html"><span class="dlg-d num">{datum(z.get("datum"))}</span>'
                         f'<span class="dlg-t"><b>{e(nazev_odd(z))}</b>{" · " + e(lek) if lek else ""} {zdroj}'
                         f'<span class="muted small">{e(z.get("shrnuti") or "")}</span></span>{sipka}</a></li>')
        return (f'<button type="button" class="dg-zpr" aria-haspopup="dialog" onclick="document.getElementById(\'{did}\').showModal()">'
                f'{ikona("doc")}<span>Zprávy ({len(ids)})</span>{sipka}</button>'
                f'<dialog class="dlg" id="{did}" aria-labelledby="{did}-h" onclick="if(event.target===this)this.close()"><div class="dlg-in">'
                f'<div class="dlg-hl"><div><h2 id="{did}-h">Zprávy k diagnóze</h2><p class="small muted">{e(dg_nazev(x))}</p></div>'
                f'' + DLG_X + f'</div>'
                f'<ul class="dlg-l">{"".join(radky)}</ul></div></dialog>')
    ock = sorted(D["ockovani"], key=lambda x: x.get("datum", ""), reverse=True)
    # nemoci, proti kterým očkování chrání – bez těch, které už říká název vakcíny („chřipka 2026/27“ → ne znovu „chřipka“)
    proti_txt = lambda x: ", ".join(p for p in x.get("proti") or [] if str(p).lower()[:5] not in str(x.get("vakcina") or "").lower())
    skup = {}
    podez = [x for x in D["diagnozy"] if x.get("stav") == "podezreni"]   # nepotvrzené zvlášť a sbalené – vedle potvrzených zbytečně straší
    for x in D["diagnozy"]:
        if x.get("stav") != "podezreni":
            skup.setdefault(dg_oblast(x), []).append(x)
    for xs in skup.values():
        xs.sort(key=lambda x: (MAPA_PORADI.get(x.get("stav"), 4), -int(re.sub(r"\D", "", str(x.get("od") or "0"))[:8] or 0)))
    poradi_obl = sorted(skup, key=lambda o: (-sum(1 for x in skup[o] if x.get("stav") == "aktivni"), list(OBLASTI).index(o)))
    sekce = ('<div class="panel"><p class="muted" style="margin:0">Zatím žádné diagnózy. Přibudou ze zpráv, které Claudovi pošlete, '
             'nebo mu napište, s čím se léčíte.</p></div>' if not D["diagnozy"] else
             "".join(f'<div class="head"><h2>{e(OBLASTI[o])}</h2></div><div class="dg">{"".join(dg_karta(x) for x in skup[o])}</div>' for o in poradi_obl)
             + (f'<details class="panel dg-podez" style="margin-top:20px"><summary><b>Podezření – nepotvrzeno ({len(podez)})</b></summary>'
                '<p class="small muted" style="margin:8px 0 12px">Lékař na ně pomýšlel, ale diagnóza potvrzená není. Neznamená to, že nemoc máte – '
                'pokud vás to znepokojuje, zeptejte se při příští návštěvě.</p>'
                f'<div class="dg">{"".join(dg_karta(x) for x in podez)}</div></details>' if podez else ""))
    # Diagnózy mají dvě zobrazení se stejným přepínačem nahoře: Tělo (mapa.html – vlastní adresa
    # kvůli odkazům mapa.html#m=<místo>) a Seznam (diagnozy.html); menu vede na tělo (výchozí pohled) a zvýrazní Diagnózy na obou
    zapis_soubor("diagnozy.html", stranka("Diagnózy",
        hlava("Diagnózy", mapa_legenda(D), mapa_prepinac("diagnozy.html"))
        + f"<style>{CSS_MAPA_PREP}.head .mp-leg{{display:flex;flex-wrap:wrap;gap:2px 14px;font-size:.875rem;color:var(--ink-2);margin-top:4px}}"
          f".head .mp-leg span{{display:inline-flex;align-items:center;gap:6px}}{CSS_MP_DOT}.mp-dot.dg-dot{{margin:0 8px 0 0;vertical-align:.05em}}.mp-dot.dg-dot.st-prodelana{{margin:1px 9px 1px 1px}}</style>" + sekce + DG_POZNAMKA, "mapa.html"))
    zapis_soubor("mapa.html", stranka("Diagnózy – mapa těla", hlava("Diagnózy", mapa_legenda(D, s_lab=True), mapa_prepinac("mapa.html"))
        + mapa_tela_html(D, P) + DG_POZNAMKA, "mapa.html"))
    hry = [("kalorie.html", "food", "Víc, nebo míň?", "Kolik energie mají běžné porce? Víc, nebo míň, odhad čísla i řazení – a album poznaných potravin. Kalorie jsou jen energie: žádné jídlo není zakázané.", "Hrát"),
           ("pravda.html", "verify", "Pravda, nebo lež?", "Tvrzení o zdraví, jaká slýcháte kolem sebe. Platí, nebo ne? Táhněte kartu nahoru, nebo dolů.", "Hrát"),
           ("kviz.html", "help", "Kvíz", "Otázky o spánku, jídle, pohybu, prevenci a duševním zdraví. Čtyři odpovědi, jedna správná.", "Hrát")]
    if JAZYK in JAZYKY_BEZ_JIDEL:   # hra s českými jídly (Svíčková, rohlík) v jazyce, kde by nedávala smysl: karta ani hledání
        hry = [h for h in hry if h[0] != "kalorie.html"]
    zapis_soubor("hry.html", stranka("Hry", hlava("Hry", "Krátké hry o zdraví. Všechna čísla a tvrzení mají ověřený zdroj; hry nepracují s vašimi daty.")
        + '<div style="display:grid;gap:12px">' + "".join(
            f'<a class="panel hr-karta" href="{u}"><span class="hr-ik">{ikona(i)}</span><span class="hr-tx"><b>{t}'
            + (" " + chip("zkušební") if u == "podnuz.html" else "") + f'</b><span>{s}</span></span>'
            f'<span class="hr-sip" aria-hidden="true">{SIPKA_SVG}</span></a>' for u, i, t, s, b in hry) + '</div>', "hry.html", pata=False))   # celá karta je odkaz; opakovaná akce = šipka, ne 5 plných tlačítek
    zapis_soubor("pravda.html", stranka("Pravda, nebo lež?", fakta_html("pravda"), "hry.html", pata=False))
    zapis_soubor("kviz.html", stranka("Kvíz", fakta_html("kviz"), "hry.html", pata=False))
    for stara in ("hra.html", "arena.html", "vymena.html", "talir.html"):   # zrušené hry (Strážce pravdy, Aréna důkazů, Lepší výměna, Postav talíř): staré adresy vedou na Hry
        zapis_soubor(stara, '<!DOCTYPE html><html lang="cs"><head><meta charset="utf-8"><title>Evido</title>'
                     '<meta http-equiv="refresh" content="0;url=hry.html"></head><body><a href="hry.html">Hry</a></body></html>')
    zapis_soubor("kalorie.html", stranka("Víc, nebo míň?", kalorie_html(), "hry.html", pata=False))
    # Pod nůž! (zkušební, tři varianty A/B/C) je zatím skrytá: není na Hrách, v Objevujte ani ve vyhledávání; stránka se dál
    # sestaví (přímá adresa podnuz.html pro autora). Zveřejnit = vrátit kartu do seznamu `hry` a záznam do `hledani`.
    if ZKUSEBNI:   # do běžného webu (a vydání) nepatří; autor si ji zapne EVIDO_ZKUSEBNI=1
        zapis_soubor("podnuz.html", stranka("Pod nůž!", podnuz_html(), "hry.html", pata=False))
    hledani.append({"t": "Hry", "k": "Stránka", "u": "hry.html", "s": "hry o zdraví: kalorie, mýty, kvíz", "x": "hry hra zábava kalorie víc míň pravda lež kvíz mýty"})
    if JAZYK not in JAZYKY_BEZ_JIDEL:
        hledani.append({"t": "Víc, nebo míň?", "k": "Stránka", "u": "kalorie.html", "s": "hra: hádejte kalorie v porcích", "x": "hra kalorie porce víc míň energie"})
    hledani.append({"t": "Pravda, nebo lež?", "k": "Stránka", "u": "pravda.html", "s": "hra: platí tvrzení o zdraví, nebo ne?", "x": "hra pravda lež mýtus fakt tvrzení"})
    hledani.append({"t": "Kvíz", "k": "Stránka", "u": "kviz.html", "s": "hra: otázka a čtyři odpovědi o zdraví", "x": "hra kvíz otázky mýtus fakt tvrzení"})
    i_sim_hledani = len(hledani)   # simulace se sem doplní až po sestavení stránky Simulace – jen ty, které uživatel má
    hledani.append({"t": "Mapa těla", "k": "Stránka", "u": "mapa.html", "s": "diagnózy, zprávy a výsledky na 3D těle", "x": "mapa těla 3D tělo postava orgány diagnózy na těle"})
    # rodinná anamnéza – samostatně (o příbuzných, ne o uživateli); slouží hlavně k odhadu rizik a volbě prevence
    rod_pol = "".join(f'<li>{chip(x.get("pribuzny", "").replace("dedecek_m", "dědeček (matka)").replace("_m", " (matka)").replace("_o", " (otec)"), "neutral")}<div>{e(x.get("nemoc"))}'
                      f'<div class="muted small">{("od ~" + str(x["vek_vzniku"]) + " let") if x.get("vek_vzniku") else ""}{(" · zemřel v " + str(x["zemrel_ve_veku"])) if x.get("zemrel_ve_veku") else ""}</div></div></li>' for x in D["rodina"])
    rodina_panel = ('<div class="panel" id="rodina"><div class="ph"><h2>Nemoci v rodině</h2></div>'
                    '<p class="small muted" style="margin:0 0 6px">Ovlivňují, jaká vyšetření a prevenci doporučit.</p>'
                    + (f'<ul class="list">{rod_pol}</ul>' if rod_pol else '<p class="muted" style="margin:0">Zatím nic. Napište Claudovi, jaké nemoci jsou ve vaší rodině (rodiče, sourozenci, prarodiče).</p>')
                    + '</div>')
    # stará adresa (záložky): rodinná anamnéza je teď panel na stránce Zdravotní rizika
    zapis_soubor("rodina.html", '<!DOCTYPE html><html lang="cs"><head><meta charset="utf-8"><title>Evido</title>'
                 '<meta http-equiv="refresh" content="0;url=rizika.html#rodina"></head><body><a href="rizika.html#rodina">Zdravotní rizika</a></body></html>')
    for x in D["rodina"]:
        hledani.append({"t": x.get("nemoc"), "k": "Rodina", "u": "rizika.html#rodina", "s": x.get("pribuzny", ""), "x": " ".join(str(x.get(k) or "") for k in ("nemoc", "pribuzny", "poznamka"))})
    # lékaři – nejdřív ti, u kterých byl v posledních 3 letech; „naposledy“ = novější z pole a z poslední zprávy od lékaře
    _lek_zpr = {}
    for z in D["zpravy"]:
        if z.get("lekar") and str(z.get("datum") or "") > _lek_zpr.get(z["lekar"], ""):
            _lek_zpr[z["lekar"]] = str(z["datum"])
    nap = lambda x: max(str(x.get("naposledy") or ""), _lek_zpr.get(x.get("id"), "")) or None

    def lek_radek(x):
        prac = re.sub(r",?\s*IČ[PO]?\s*[\d /]+", "", x.get("pracoviste") or "").strip(" ,")
        prac = re.sub(r"\s*\((výkony|IČP)[^)]*\)", "", prac)
        jmeno = (x.get("jmeno") or "").replace("(?)", "").strip()
        dotaz = prac if any(c.isdigit() for c in prac) or "," in prac else f"{jmeno} {prac}".strip()
        mapa = (f'<a class="maplink" href="https://www.google.com/maps/search/?api=1&amp;query={urllib.parse.quote(dotaz)}" target="_blank" rel="noopener noreferrer" '
                f'title="Otevře Google Maps v nové záložce (odešle Googlu název pracoviště)">Mapa ↗</a>') if dotaz else ""
        return (f'<tr><td><b>{e((x.get("jmeno") or "").replace("(?)", "(neověřeno)"))}</b></td><td>{e(ODDELENI_NAZEV.get(x.get("obor"), x.get("obor")))}</td>'
                f'<td class="small muted" style="max-width:340px">{e(prac)}</td><td class="num">{datum(nap(x)) if nap(x) else NEUV_HTML}</td><td>{mapa}</td></tr>')
    lek_vse = sorted(D["lekari"], key=lambda x: str(nap(x) or ""), reverse=True)
    # bez data návštěvy (lékař zapsaný z rozhovoru) = současný: nevíme, že je dřívější – praktik nesmí zapadnout mezi „Dřívější“
    lek_ted = [x for x in lek_vse if not nap(x) or (DNES - jako_datum(nap(x))).days <= 1100]
    lek_driv = [x for x in lek_vse if x not in lek_ted]
    tab = lambda xs: f'<div class="tw"><table class="stk"><thead><tr><th>Jméno</th><th>Obor</th><th>Pracoviště</th><th>Naposledy</th><th><span class="sr">Mapa</span></th></tr></thead><tbody>{"".join(lek_radek(x) for x in xs)}</tbody></table></div>'
    zapis_soubor("lekari.html", stranka("Lékaři", hlava("Lékaři", (f"Lékařů a pracovišť: {len(lek_vse)}." + (f" Z toho dřívější (naposledy před víc než 3 lety): {len(lek_driv)}." if lek_driv else "")) if lek_vse else
                                                     "Zatím žádní lékaři. Napište Claudovi svého praktického lékaře a zubaře – další přibudou ze zpráv.")
        + ((f'<div class="panel"><h2>{"Současní (poslední 3 roky)" if lek_driv else "Vaši lékaři"}</h2>{tab(lek_ted)}</div>' if lek_ted else "")
           + (f'<details class="panel"><summary>Dřívější ({len(lek_driv)})</summary>{tab(lek_driv)}</details>' if lek_driv else "")), "lekari.html"))
    hledani.append({"t": "Lékaři", "k": "Stránka", "u": "lekari.html", "s": "lékaři a pracoviště", "x": "lékař lékaři doktor ordinace pracoviště"})
    for x in lek_vse:
        _obor = ODDELENI_NAZEV.get(x.get("obor"), x.get("obor") or "")
        hledani.append({"t": (x.get("jmeno") or "").replace("(?)", "").strip() or _obor, "k": "Lékař", "u": "lekari.html", "s": _obor,
                        "x": f'{_obor} {LEKAR_SLOVA.get(x.get("obor"), "")} {x.get("pracoviste") or ""}'})
    for x in D["diagnozy"]:
        hledani.append({"t": dg_nazev(x), "k": "Diagnóza", "u": "diagnozy.html", "s": f'{str(MAPA_STAV.get(x.get("stav"), x.get("stav") or "")).capitalize()} · od {datum(x.get("od"))}', "x": " ".join(str(x.get(k) or "") for k in ("nazev", "laicky", "mkn10", "poznamka"))})

    # ===== zdroje – knihovna: seznam + detail každého zdroje =====
    TYPZ = {"guideline_cz": "České postupy a předpisy", "guideline_narodni": "Národní postupy a předpisy", "guideline_int": "Mezinárodní doporučené postupy", "cochrane": "Systematické přehledy",
            "metaanalyza": "Systematické přehledy", "rct": "Studie", "observacni": "Studie", "efsa": "Bezpečné dávky (EFSA, NIH)", "ods": "Bezpečné dávky (EFSA, NIH)", "jine": "Ostatní (pojišťovna, odborná stanoviska)"}
    TYP1 = {"guideline_cz": ("český postup / předpis", "Oficiální český předpis nebo doporučený postup."),
            "guideline_narodni": ("národní postup / předpis", "Oficiální předpis nebo doporučený postup země, kde žijete."),
            "guideline_int": ("mezinárodní doporučený postup", "Doporučení odborné společnosti nebo WHO – shrnuje mnoho studií."),
            "cochrane": ("Cochrane přehled", "Systematický přehled všech kvalitních studií k otázce – nejspolehlivější typ souhrnu."),
            "metaanalyza": ("metaanalýza", "Statistické spojení výsledků více studií."),
            "rct": ("randomizovaná studie", "Pokus, kde o léčbě rozhoduje los – ukazuje příčinu, ale jen v podmínkách studie."),
            "observacni": ("observační studie", "Sleduje lidi bez zásahu – ukazuje souvislost, ne nutně příčinu."),
            "spc": ("SPC léku", "Oficiální informace o léku pro lékaře (SÚKL)."),
            "ods": ("NIH ODS", "Přehled amerického úřadu pro doplňky stravy (NIH)."),
            "efsa": ("EFSA", "Evropský úřad pro bezpečnost potravin – bezpečné dávky."),
            "jine": ("jiné", "Pojišťovna, úřad nebo odborné stanovisko.")}
    GRADE_LAICKY = {"vysoka": "silný důkaz – mnoho kvalitních studií se shoduje", "stredni": "dobrý důkaz – další výzkum to asi nezmění zásadně",
                    "nizka": "slabý důkaz – může se ukázat jinak", "velmi_nizka": "velmi nejisté – spíš hypotéza"}
    pouziti = {}   # id zdroje → [(kde, text, odkaz)]
    MISTA = {"doporuceni": ("Doporučení", "doporuceni.html"), "leky": ("Léky a doplňky", "doporuceni.html#doplnky"), "rizika": ("Zdravotní rizika", "rizika.html"),
             "pravidla_prevence": ("Prevence", "prevence.html"), "plan": ("Plán", "plan.html"), "hodnoceni": ("Hodnocení", "rizika.html"),
             "diagnozy": ("Diagnózy", "diagnozy.html"), "pripady": ("Potíže a příznaky", "pripady.html"), "novinky": ("Z výzkumu", "vyzkum.html"), "jidelnicek": ("Strava", "jidelnicek.html")}

    def projdi(hodnota, klic, kolekce, zaznam):
        if isinstance(hodnota, dict):
            for k, v in hodnota.items():
                projdi(v, k, kolekce, zaznam)
        elif isinstance(hodnota, list):
            for v in hodnota:
                projdi(v, klic, kolekce, zaznam)
        elif isinstance(hodnota, str) and "zdroj" in (klic or "") and hodnota in zdroje:
            kde, url = MISTA.get(kolekce, (kolekce, "index.html"))
            if kolekce == "novinky" and zaznam.get("typ") == "tvrzeni":
                kde, url = "Z výzkumu – mýty a fakta", "vyzkum.html"
            nazev = (zaznam.get("souhrn") or zaznam.get("nazev") or zaznam.get("oblast") or zaznam.get("tema") or zaznam.get("nastroj") or "").split("(")[0].strip()
            polozka = (kde, nazev, url)
            if polozka not in pouziti.setdefault(hodnota, []):
                pouziti[hodnota].append(polozka)
    for kolekce in MISTA:
        for zaznam in D.get(kolekce) or []:
            if kolekce == "pravidla_prevence" and str(zaznam.get("zeme") or "CZ").upper() != zeme:
                continue   # pravidla jiné země se na Prevenci neukazují – nepočítat je ani do „použito N×“
            projdi(zaznam, "", kolekce, zaznam)

    def zdroj_url(z):
        return f'https://pubmed.ncbi.nlm.nih.gov/{z["pmid"]}/' if z.get("pmid") else (f'https://doi.org/{z["doi"]}' if z.get("doi") else z.get("url"))

    def zdroj_detail(z):
        typ, typ_pop = TYP1.get(z.get("typ"), (z.get("typ"), ""))
        g = z.get("grade") or ""
        stari = DNES.year - int(z["rok"]) if str(z.get("rok") or "").isdigit() else None
        stary_postup = stari is not None and stari >= 5 and z.get("typ") in ("guideline_cz", "guideline_narodni", "guideline_int")
        overeno_staro = z.get("overeno_dne") and (DNES - jako_datum(z["overeno_dne"])).days > 365
        url = zdroj_url(z)
        pou = pouziti.get(z["id"], [])
        return (hlava(e(z.get("nazev")), f'{e(z.get("autori") or "")} · {e(z.get("rok"))}' + (f' · {e(z["verze"])}' if z.get("verze") else ""), "", ("Zdroje", "zdroje.html"))
            + '<div class="facts">' + chip(typ, "accent") + (chip(f'{GRADE[g]} {GRADE_LAICKY[g]}', "ok" if g in ("vysoka", "stredni") else "neutral") if g in GRADE else chip("síla důkazu neuvedena", "neutral"))
            + (chip(f"postup z roku {z['rok']} – ověřit, zda nevyšla novější verze", "warn") if stary_postup else "")
            + (chip("ověřeno před víc než rokem – ověřit znovu", "warn") if overeno_staro else "") + "</div>"
            + f'<div class="panel"><h2>Laicky</h2><p style="margin:0">{ev(z.get("laicky") or "—")}</p>'
            + (f'<p class="small muted" style="margin:10px 0 0">{e(typ_pop)}</p>' if typ_pop else "") + "</div>"
            + (f'<div class="panel"><h2>Co přesně říká</h2><p style="margin:0">{ev(z["fakta"])}</p>'
               '<p class="small muted" style="margin:10px 0 0">Výtah z původního textu (při ověření), ne celý obsah.</p></div>' if z.get("fakta") else "")
            + (f'<div class="panel"><h2>Kde se používá</h2><ul class="list">'
               + "".join(f'<li>{chip(k)}<span><a href="{u}">{e(t) or "—"}</a></span></li>' for k, t, u in pou) + "</ul></div>" if pou else
               '<div class="panel"><h2>Kde se používá</h2><p class="muted small" style="margin:0">Zatím nikde – jen v knihovně.</p></div>')
            + '<div class="panel"><h2>Původní zdroj a ověření</h2><ul class="list small">'
            + ((f'<li><b>Odkaz</b><a href="{e(url)}" target="_blank" rel="noopener noreferrer">{e(url)} ↗</a></li>' if bezpecna_url(url) != "#"
                else f'<li><b>Odkaz</b><span>{e(url)} <span class="muted">(odkaz není platný)</span></span></li>') if url else "")
            + (f'<li><b>PMID</b>{e(z["pmid"])}</li>' if z.get("pmid") else "") + (f'<li><b>DOI</b>{e(z["doi"])}</li>' if z.get("doi") else "")
            + f'<li><b>Ověřeno</b><span>{datum(z.get("overeno_dne"))}{(" – " + e(z["overeni"])) if z.get("overeni") else ""}</span></li>'
            + (f'<li><b>Poznámka</b><span>{ev(z["poznamka"])}</span></li>' if z.get("poznamka") else "") + "</ul></div>")
    for z in D["zdroje"]:
        zapis_soubor(f'zdroj-{z["id"]}.html', stranka(z.get("nazev") or z["id"], zdroj_detail(z), "zdroje.html"))
        hledani.append({"t": z.get("nazev"), "k": "Zdroj", "u": f'zdroj-{z["id"]}.html', "s": z.get("laicky") or "",
                        "x": " ".join(str(z.get(k) or "") for k in ("nazev", "autori", "rok", "laicky", "fakta"))})
    skup = {}
    for z in D["zdroje"]:
        skup.setdefault(TYPZ.get(z.get("typ"), "Ostatní"), []).append(z)

    def zdroj_li(z):
        g = GRADE.get(z.get("grade") or "", "")
        n = len(pouziti.get(z["id"], []))
        return (f'<li><div><a href="zdroj-{z["id"]}.html"><b>{e(z.get("nazev"))}</b></a> <span class="muted small">{e(z.get("rok"))}{" · " + g if g else ""}'
                f'{" · použito " + str(n) + "×" if n else ""}</span><div class="small" style="margin-top:3px">{ev(z.get("laicky") or "")}</div></div></li>')
    hledani.append({"t": "Zdroje", "k": "Stránka", "u": "zdroje.html", "s": "ověřené zdroje – doporučené postupy, přehledy, studie",
                    "x": "zdroje literatura studie citace doporučené postupy"})
    zapis_soubor("zdroje.html", stranka("Zdroje", hlava("Zdroje", f'{len(D["zdroje"])} ověřených zdrojů. Každá citace ověřena přes PubMed, DOI nebo oficiální stránku. '
                                                        'Kliknutím otevřete shrnutí, co zdroj přesně říká a kde ho aplikace používá.')
        + '<div class="panel"><h2>Jak číst zdroje</h2><ul class="small" style="margin:0;padding-left:20px">'
          '<li><b>Síla důkazu</b> ●●●● silný · ●●●○ dobrý · ●●○○ slabý · ●○○○ velmi nejistý.</li>'
          '<li><b>Novější neznamená automaticky lepší.</b> Když se zdroje rozcházejí, uvádíme oba s rokem, typem a silou důkazu. '
          'Větší váhu má kvalitnější typ (doporučený postup, systematický přehled) než jedna nová studie.</li>'
          '<li><b>Doporučené postupy starší 5 let</b> jsou označené – mohly být mezitím aktualizované.</li></ul></div>'
        + "".join(f'<div class="panel"><h2>{e(n)}</h2><ul class="list">' + "".join(zdroj_li(z) for z in sorted(zz, key=lambda z: str(z.get("nazev")))) + "</ul></div>"
                  for n, zz in sorted(skup.items())), "zdroje.html"))

    # ===== případy (nové potíže a jejich vývoj) =====
    STAV_P = {"otevreny": ("Řeší se", "warn"), "u_lekare": ("U lékaře", "accent"), "uzavreny": ("Uzavřeno", "neutral")}
    # „ne“ bez zelené fajfky – laik by fajfku u varovného příznaku přečetl jako „ano, mám“
    VAR = {"ano": ("bad", "!", "máte"), "ne": ("neutral", "–", "nemáte"), "nevi": ("neutral", "?", "zatím nevíte")}

    # naléhavost potíže (pripady.md bod 5) a strukturovaný popis (anamneza) – pořadí, jak se ptá lékař
    NAL_P = {"zachranka": ("Záchranka", "bad"), "dnes": ("K lékaři dnes", "warn"), "brzy": ("K lékaři brzy", "neutral"), "doma": ("Zatím doma", "neutral")}
    ANAM_P = (("misto", "Kde"), ("zacatek", "Začátek"), ("charakter", "Jaké to je"), ("vyzarovani", "Kam se šíří"), ("pridruzene", "K tomu"),
              ("prubeh", "Průběh"), ("zhorsuje", "Zhoršuje"), ("pomaha", "Pomáhá"), ("sila", "Síla 0–10"), ("omezeni", "Co kvůli tomu nejde"),
              # tvar podle pohlaví z profilu, neuvedené neutrálně (žádné „zkoušel(a)“)
              ("zkousel", {"muz": "Co už zkoušel", "zena": "Co už zkoušela"}.get(str(pv("pohlavi") or "").lower(), "Co už jste zkusili")))

    def anam_txt(v):
        if isinstance(v, list):
            return "; ".join(", ".join(str(x.get(k)) for k in ("co", "jak_dlouho", "efekt") if x.get(k)) if isinstance(x, dict) else str(x) for x in v)
        return f"{v}/10" if isinstance(v, (int, float)) else str(v)

    def doba_trvani(dni):
        """Trvání potíže lidsky: do 2 měsíců ve dnech, do 2 let v měsících, pak v letech."""
        def tvar(n, jeden, dva_az_ctyri, pet):
            return f"{n} {jeden if n == 1 else dva_az_ctyri if 2 <= n <= 4 else pet}"
        if dni < 60:
            return tvar(dni, "den", "dny", "dní")
        if dni < 730:
            return tvar(dni // 30, "měsíc", "měsíce", "měsíců")
        return tvar(dni // 365, "rok", "roky", "let")

    def obor_q(x):
        return x.get("oddeleni") or "prakticky"

    def obory_poradi(obory):
        return sorted(obory, key=lambda o: (o != "prakticky", o))   # nejdřív praktik, pak ostatní abecedně

    _vice_oboru = len({obor_q(x) for x in otazky}) > 1

    def otazky_obory(qs, znacka="☐"):
        """Otázky po oborech se štítkem oboru (štítky, když jsou otázky pro víc lékařů) – stejně na listu Na návštěvu
        lékaře i na stránce Potíže. Bloky nesou data-obor pro přepínač „Otázky pro“ na listu."""
        stitky = _vice_oboru or len({obor_q(x) for x in qs}) > 1
        out = ""
        for o in obory_poradi({obor_q(x) for x in qs}):
            nad = f'<p class="nv-obor" data-obor="{e(o)}">{e(ODDELENI_NAZEV.get(o, o))}</p>' if stitky else ""
            out += (f'<div class="nv-ob" data-obor="{e(o)}">{nad}<ul class="nv-ot">'
                    + "".join(f'<li><span class="nv-cb" aria-hidden="true">{znacka}</span><span>{ev(x.get("nazev"))}</span></li>'
                              for x in qs if obor_q(x) == o) + '</ul></div>')
        return out

    def pripad_karta(p, rozbalit=False):   # rozbalit: jediná řešená potíž je hned otevřená
        # datum v Vývoji = odkaz na zprávu z téhož dne (nejdřív zprávy připojené k potíži); nepropojené zprávy zvlášť pod „Zprávy“
        zprava_d = {z["id"]: z for z in D["zpravy"]}
        po_dnech = {}
        for i in list(p.get("zpravy") or []) + [z["id"] for z in D["zpravy"]]:
            if i in zprava_d and zprava_d[i].get("datum"):
                po_dnech.setdefault(zprava_d[i]["datum"], i)
        dny_deniku = {d.get("datum") for d in p.get("denik") or []}
        zbyle = [i for i in p.get("zpravy") or [] if i in zprava_d and zprava_d[i].get("datum") not in dny_deniku]

        def pripad_den(d):
            i = po_dnech.get(d)
            return f'<a href="zprava-{e(i)}.html">{datum(d)}</a>' if i else datum(d)
        st = STAV_P.get(p.get("stav"), (p.get("stav"), "neutral"))
        otq = [x for x in D["plan"] if x.get("pripad") == p["id"] and x.get("typ") == "otazka"]
        var = p.get("varovne") or []
        trvani = (DNES - jako_datum(p["od"])).days if p.get("od") and p.get("stav") != "uzavreny" else None
        otevr = p.get("stav") != "uzavreny"
        nal = NAL_P.get(p.get("nalehavost")) if otevr else None
        ph = p.get("prehodnotit_do") if otevr else None
        ph_prosel = bool(ph) and jako_datum(ph) < DNES
        po_lhute = pripad_po_lhute(p)   # trvá déle, než je lhůta z kdy_k_lekari, nebo prošlo prehodnotit_do
        an = p.get("anamneza") or {}
        # popis: nejdřív totéž, co jde na list Na návštěvu (pevné pořadí), pak ostatní údaje
        hlavni_k = ("misto", "charakter", "sila", "zhorsuje", "pomaha", "zkousel")
        an_r = [(n, an.get(k)) for k, n in sorted(ANAM_P, key=lambda kn: hlavni_k.index(kn[0]) if kn[0] in hlavni_k else 99) if an.get(k) not in (None, "", [])]

        def sekce(nadpis, obsah, trida=""):   # jedna stavba všech sekcí karty: nadpis 16 px + obsah, mezi sekcemi čára
            return f'<section class="pr-s{trida}"><h2>{nadpis}</h2>{obsah}</section>'

        def var_li(v):
            t, zn, slovo = VAR.get(v.get("vysledek"), VAR["nevi"])
            return (f'<li class="pr-var-{e(v.get("vysledek") or "nevi")}"><span class="ikst {t}" aria-hidden="true">{zn}</span>'
                    f'<div>{ev(v.get("text"))} <span class="muted small">– {slovo}</span></div></li>')
        var_ano = [v for v in var if v.get("vysledek") == "ano"]
        var_ost = [v for v in var if v.get("vysledek") != "ano"]
        # varovný příznak, který uživatel má („ano“) = bezpečnost má přednost: výrazně úplně nahoře; ostatní (ne / nevím) sbalené ve Shrnutí
        var_hore = ((f'<div class="pr-pozor"><p class="pr-pod">Máte varovný příznak</p><ul class="list pr-var pr-var-hl">{"".join(var_li(v) for v in var_ano)}</ul>'
                     + zdroje_seznam(p.get("varovne_zdroje"), "Podle") + '</div>') if var_ano else "")
        kdy = ((f'<p class="pr-kdy"><b>Kdy k lékaři:</b> {ev(p["kdy_k_lekari"])}'
                + (f' <span class="small muted">({", ".join(zdroj_odkaz(z) for z in p.get("kdy_k_lekari_zdroje") or [])})</span>' if p.get("kdy_k_lekari_zdroje") else "")
                + '</p>' if p.get("kdy_k_lekari") and otevr else "")
               + (f'<p class="pr-ph">' + (f'<b>Termín {datum(ph)}, do kdy se to mělo zlepšit, prošel.</b> Napište Claudovi, jak se potíž vyvíjí.'
                  if ph_prosel else f'Když se to do <b>{datum(ph)}</b> nezlepší nebo se objeví varovné příznaky, jděte k lékaři.') + '</p>'
                  if ph and (ph_prosel or not po_lhute) else ""))   # po lhůtě nevzdalovat návštěvu pozdějším termínem
        # po lhůtě „zatím žádný nemáte“ neuklidňovat – k lékaři je čas i bez varovného příznaku
        var_sbal = (f'<details class="pr-varsb"><summary>Varovné příznaky ({len(var_ost)}){" – ostatní" if var_ano else "" if po_lhute else " – zatím žádný nemáte"}</summary>'
                    f'<ul class="list pr-var">{"".join(var_li(v) for v in var_ost)}</ul>' + ("" if var_ano else zdroje_seznam(p.get("varovne_zdroje"), "Podle"))
                    + '</details>') if var_ost else ""
        shrnuti = ((f'<p class="pr-popis">{ev(p["popis"])}</p>' if p.get("popis") else "") + kdy
                   + ('<dl class="kv pr-kv">' + "".join(f'<dt>{n}</dt><dd>{ev(anam_txt(v))}</dd>' for n, v in an_r[:5]) + '</dl>' if an_r else "")
                   + (f'<details class="pr-varsb"><summary>Další údaje ({len(an_r) - 5})</summary><dl class="kv pr-kv">'
                      + "".join(f'<dt>{n}</dt><dd>{ev(anam_txt(v))}</dd>' for n, v in an_r[5:]) + '</dl></details>' if len(an_r) > 5 else "")   # jako list Na návštěvu: max. 5 údajů
                   + var_sbal)
        # vývoj: chronologicky, klíčové body zvýrazněné; dlouhý (víc než 8) zkrácený na klíčové + poslední 3, celý pod „Zobrazit celý vývoj“
        den = sorted(p.get("denik") or [], key=lambda d: d.get("datum") or "")

        def vyv_ul(polozky, trida="pr-vyv"):
            return (f'<ol class="{trida}">' + "".join(
                f'<li class="{"pr-kl" if d.get("klicove") else "pr-ost"}"><span class="pr-d">{pripad_den(d.get("datum"))}</span><span>{ev(d.get("text"))}</span></li>'
                for d in polozky) + '</ol>')
        if len(den) > 8:
            vyber = set(range(len(den) - 3, len(den))) | ({i for i, d in enumerate(den) if d.get("klicove")} or {0})   # bez klíčových první záznam (jako na listu)
            vyvoj = (vyv_ul([d for i, d in enumerate(den) if i in vyber], "pr-vyv pr-kratky")
                     + f'<details class="pr-vse"><summary><span class="pr-zob">Zobrazit celý vývoj ({len(den)})</span><span class="pr-skr">Jen hlavní body</span></summary>{vyv_ul(den)}</details>')
        else:
            vyvoj = vyv_ul(den) if den else ""
        # v titulku vždy stav a naléhavost (u otevřené) – sbalená karta řekne, jak na tom potíž je
        return (f'<details class="panel pripad" id="{e(p["id"])}"{" open" if rozbalit else ""}><summary><span class="ph" style="margin:0">'
                f'<b class="pr-n">{e(p.get("nazev"))}</b>' + chip(st[0], st[1], True)
                + (chip(nal[0], nal[1]) if nal and not po_lhute else "")   # po lhůtě naléhavost nahradí „čas k lékaři“
                + (chip("čas k lékaři", "warn", True) if po_lhute else "") + f'</span><span class="muted small">od {datum(p.get("od"))}'
                + (f' · {doba_trvani(trvani)}' if trvani is not None else f' – {datum(p.get("do"))}' if p.get("do") else "") + '</span></summary>'
                + var_hore
                + (f'<div class="lek-pozor pr-lhuta" style="margin:12px 0 0"><p class="small" style="margin:0"><b>Je čas jít k lékaři:</b> <span>{e(po_lhute)}.</span> '
                   '<span>I když varovné příznaky nemáte, objednejte se – a napište Claudovi, jak to dopadlo.</span></p></div>' if po_lhute and not var_ano else "")
                + (sekce("Shrnutí", shrnuti) if shrnuti else "")
                + (sekce("Vývoj", f'<details class="pr-vyvsb"><summary>{len(den)} {tvar(len(den), "záznam", "záznamy", "záznamů")} · '
                         f'{datum(den[0].get("datum"))} – {datum(den[-1].get("datum"))}</summary>{vyvoj}</details>') if vyvoj else "")
                + (sekce("Otázky pro lékaře", f'<div class="nv-otp">{otazky_obory(otq, "?")}</div>') if otq else "")
                + (sekce("Co zkusit", "".join(
                    f'<div class="rec {e(c.get("druh"))}"><p>{ev(c.get("text"))} {chip(DRUH.get(c.get("druh"), (c.get("druh"), "neutral"))[0], DRUH.get(c.get("druh"), ("", "neutral"))[1])}</p>'
                    + ('<span class="verify">Úvaha AI – ověřte u lékaře.</span>' if c.get("druh") == "uvaha" else "")
                    + zdroje_seznam(c.get("zdroje")) + "</div>"
                    for c in p.get("co_zkusit") or [])) if p.get("co_zkusit") else "")
                + (sekce("Jak to dopadlo", f'<p>{ev(p["zaver"])}</p>') if p.get("zaver") else "")
                + (sekce("Zprávy", '<ul class="list">' + "".join(
                    f'<li><a href="zprava-{e(i)}.html"><b>{datum(zprava_d[i].get("datum"))}</b> · {e(nazev_odd(zprava_d[i]))}</a></li>'
                    for i in sorted(zbyle, key=lambda i: zprava_d[i].get("datum") or "")) + "</ul>") if zbyle else "")
                + "</details>")
    pripady = sorted(sorted(D["pripady"], key=lambda p: p.get("od") or "", reverse=True),   # nejnovější nahoře, otevřené před uzavřenými
                     key=lambda p: {"otevreny": 0, "u_lekare": 1}.get(p.get("stav"), 2))
    pripady_otevrene = [p for p in pripady if p.get("stav") != "uzavreny"]
    pripady_obsah = (hlava("Potíže a příznaky", "Co vás trápí a řešíte – od prvních příznaků po vyřešení. Ke každé: varovné příznaky, co zkusit podle ověřených zdrojů, "
                                      "kdy k lékaři a otázky pro něj.")
        + f'<p class="note sos"><b>Bolest na hrudi, náhlá dušnost, příznaky mrtvice, silné krvácení nebo bezvědomí: volejte {tel(CISLA["zachranka"])}.</b> '
          + f'Psychická krize: {krize_veta()}.'
          + (f' Zdravotní rada, když nejde o život: {tel(CISLA["rada"])} ({e(CISLA.get("rada_nazev") or "")}).' if CISLA.get("rada") else '') + '</p>'
        + ("".join(pripad_karta(p, len(pripady_otevrene) == 1 and p in pripady_otevrene) for p in pripady) if pripady else
           '<div class="panel"><h2>Zatím žádné potíže</h2><p style="margin:0">Když vás něco trápí – třeba pálí žáha, bolí záda nebo hůř spíte – '
           'napište to Claudovi (např. „pálí mě žáha“). Projde s vámi varovné příznaky, zeptá se na pár věcí, poradí ověřené první kroky '
           'a připraví otázky pro lékaře. Potíž se pak objeví tady a můžete sledovat, jak se vyvíjí.</p></div>'))
    zapis_soubor("pripady.html", stranka("Potíže a příznaky", pripady_obsah, "pripady.html"))
    hledani.append({"t": "Potíže a příznaky", "k": "Stránka", "u": "pripady.html", "s": "co vás trápí a řešíte", "x": "případy pripady potíže obtíže příznaky žáha bolest"})
    for p in D["pripady"]:
        hledani.append({"t": p.get("nazev"), "k": "Potíž", "u": f'pripady.html#{p["id"]}', "s": STAV_P.get(p.get("stav"), ("",))[0],
                        "x": " ".join(str(p.get(k) or "") for k in ("nazev", "popis", "zaver"))})

    # ===== jídelníček =====
    JID = sorted(D["jidelnicek"], key=lambda x: x.get("poradi") or 0)

    def zasada_html(x):
        druh = x.get("vyrok")
        pl = plneni_zasady(x)
        return (f'<div class="rec {e(druh)}" id="{e(x["id"])}"><h3>{e(x.get("nazev"))} {chip(DRUH.get(druh, (druh, "neutral"))[0], DRUH.get(druh, ("", "neutral"))[1])}'
                + (f' {chip(pl[0], pl[1])}' if pl else "") + f'</h3>'
                f'<p>{ev(x.get("text"))}</p>' + graf_jidelnicek(x.get("graf"))
                + (f'<p class="small"><b>Pro vás:</b> {ev(x["proc"])}</p>' if x.get("proc") else "")
                + ('<span class="verify">Úvaha AI – ověřte u lékaře.</span>' if druh == "uvaha" else "")
                + (f'<details><summary>Zdroje</summary><ul class="small">{"".join("<li>" + zdroj_odkaz(z) + "</li>" for z in x["zdroje"])}</ul></details>' if x.get("zdroje") else "")
                + "</div>")
    j_cil = [x for x in JID if x.get("druh") == "cil"]
    j_zas = [x for x in JID if x.get("druh") == "zasada"]
    # warfarin a podobné léky (antagonisté vitaminu K): vitamin K ze stravy mění jejich účinek – stálé množství týden
    # po týdnu, ne velké dávky listové zeleniny, změny stravy s lékařem (MedlinePlus, Warfarin, revize 03/2026)
    vka = next(((x.get("ucinna_latka") or x["nazev"]) for x in uziva if x.get("typ") != "doplnek"
                and any(k in ((x.get("ucinna_latka") or "") + " " + x["nazev"]).lower() for k in VKA)), None)
    vka_pozor = (f'<div class="lek-pozor" style="margin:0 0 16px"><div class="eyebrow"><span>Berete</span> {e(vka.split("(")[0].strip())}</div><p class="small" style="margin:0">'
                 '<span>Vitamin K ze stravy mění účinek léku. Potraviny s vitaminem K (hlavně zelenou listovou zeleninu, např. špenát nebo kapustu) '
                 'jezte týden po týdnu v podobném množství a nejezte jich najednou hodně.</span> '
                 '<span>Zeleninu nevyřazujte – jde o stálost. Než stravu změníte (třeba začnete hubnout), řekněte to lékaři, který vám hlídá INR.</span> '
                 '<a href="https://medlineplus.gov/druginfo/meds/a682277.html" target="_blank" rel="noopener noreferrer">MedlinePlus</a></p></div>') if vka else ""
    # kalkulačka energie a makroživin z postavy (poslední váha, výška, věk, pohlaví); nemoc ledvin = bílkoviny nezvyšovat
    _vahy_j = sorted([m for m in D["mereni"] if m.get("typ") == "vaha" and isinstance(m.get("hodnota"), (int, float))], key=lambda m: m["datum"])
    _rn = cislo_z(pv("rok_narozeni"))
    # nastavení, pro které Claude jídelníček sestavil (položka „cil“ → nastaveni); kalkulačka na něm začne a při jiném
    # výběru nabídne přepočet (zkopírovat řádek pro Claude – web jídelníček sám nepřepočítá)
    _n = next((c["nastaveni"] for c in j_cil if isinstance(c.get("nastaveni"), dict)), None)
    j_plan = ({"cil": NAST_CIL.get(_n.get("cil")), "akt": NAST_AKT.get(_n.get("aktivita")), "pos": 1 if _n.get("posilovani") else 0,
               "kcal": _n.get("kcal") if isinstance(_n.get("kcal"), (int, float)) else None} if _n else None)
    if j_plan and (j_plan["cil"] is None or j_plan["akt"] is None):
        j_plan = None
    vaha_cil = cil_vahy(_n, _vahy_j, DNES) if j_plan else None   # váha proti cíli: graf na Tělo, stav v pruhu jídelníčku
    makra_html = kalkulacka_makra(DNES.year - int(_rn) if _rn else None, pv("pohlavi"), _vahy_j[-1]["hodnota"] if _vahy_j else None, cislo_z(pv("vyska_cm")),
                                  any(str(d.get("mkn10") or "").upper().startswith("N18") and d.get("stav") != "vyleceno" for d in D["diagnozy"]),
                                  [f'<a href="https://pubmed.ncbi.nlm.nih.gov/{pm}/" target="_blank" rel="noopener">{n}</a>' for pm, n in zip(MAKRA_ZDROJE, MAKRA_NAZVY)],
                                  {k: j_plan[k] for k in ("cil", "akt", "pos")} if j_plan else None, tempo_vahy(_vahy_j),
                                  # bez nastavení jídelníčku začíná kalkulačka na sedavé aktivitě; když profil říká, že se člověk hýbe, upozornit
                                  "" if j_plan else (
                                      f'<b>Aktivitu upřesněte.</b> Kalkulačka začíná na sedavé, ale podle vašich údajů se hýbete ({e(str(pv("pohyb") or "pravidelný pohyb"))}). '
                                      'Vyberte níž, co sedí na celý váš den – energie se přepočítá.'
                                      if pv("pohyb") or pv("beh_aspon_1x_tydne") is True or (cislo_z(pv("pohyb_svizny_min_denne")) or 0) >= 30
                                      or (cislo_z(pv("posilovani_min_tydne")) or 0) > 0 else ""))
    kalk_ok = 'id="mk-kalk"' in makra_html
    if JID:
        # záložky jako na stránce Tělo: Zásady (cíl + zásady, výchozí) · Kolik jíst (kalkulačka + přepočet);
        # upozornění na warfarin a „pro co jsou zásady“ zůstávají nad záložkami. Vzorový týden jídel Evido zatím nesestavuje.
        j_zasady = (f"<style>{CSS_JGRAF}</style>" + "".join(f'<div class="panel"><h2>{e(c.get("nazev"))}</h2><p>{ev(c.get("text"))}</p>{graf_jidelnicek(c.get("graf"))}'
                            + (f'<p class="small"><b>Pro vás:</b> {ev(c["proc"])}</p>' if c.get("proc") else "")
                            + zdroje_seznam(c.get("zdroje")) + "</div>" for c in j_cil)
                    + (f'<div class="panel"><h2>Zásady</h2>{"".join(zasada_html(x) for x in j_zas)}</div>' if j_zas else ""))
        j_pro = ""
        if j_plan:
            j_pro = ('<div class="jp-pro"><p><span>Zásady jsou sestavené pro</span> <b>' + NAST_CIL_T[j_plan["cil"]] + '</b> · '
                     + NAST_AKT_T[j_plan["akt"]] + ' · ' + NAST_POS_T[j_plan["pos"]]
                     + (' · asi ' + f'{round(j_plan["kcal"]):,}'.replace(",", " ") + ' kcal denně' if j_plan["kcal"] else "") + '</p><a href="#kolik">Změnit cíl</a>'
                     # váha proti cíli: jen věta stavu a odkaz na graf (graf je jeden – na stránce Tělo, design.md)
                     + (f'<div class="jp-vaha"><p><span>Váha:</span> <b>{e(vaha_cil["veta"])}</b></p><a href="telo.html#vaha">Graf váhy&nbsp;→</a></div>' if vaha_cil else "")
                     + '</div>')
        jid_obsah = (hlava("Strava", "Zásady sestavené pro vás – podle ověřených zdrojů a doporučení vašich lékařů – a kolik jíst.")
            + vka_pozor + j_pro
            + zalozky_stranky([("zasady", "Zásady", j_zasady, False),
                               ("kolik", "Kolik jíst", makra_html + (prepocet_jidelnicku(j_plan, True) if kalk_ok else ""), False)], "Části stránky Strava"))
    else:
        jid_obsah = (hlava("Strava", "Zásady sestavené pro vás a kolik jíst.") + vka_pozor + makra_html
                     + (prepocet_jidelnicku(None, False) if kalk_ok else
                        '<div class="panel"><h2>Zatím žádné zásady</h2><p style="margin:0">Napište Claudovi „poraď mi se stravou“. '
                        'Zeptá se na cíl (udržet, zhubnout, nabrat) a na to, co nejíte, a sestaví zásady podle vašich nemocí a léků.</p></div>'))
    zapis_soubor("jidelnicek.html", stranka("Strava", jid_obsah, "jidelnicek.html"))
    for x in JID:
        if x.get("druh") == "den":   # starý vzorový týden – web ho už neukazuje
            continue
        hledani.append({"t": x.get("nazev"), "k": "Strava", "u": f'jidelnicek.html#{x["id"]}' if x.get("druh") == "zasada" else "jidelnicek.html",
                        "s": x.get("text") or "", "x": " ".join([str(x.get("nazev") or ""), str(x.get("text") or "")])})

    # ===== novinky a ověřená tvrzení =====
    TYP_N = {"studie": ("Nová studie", "accent"), "postup": ("Nový postup", "accent"), "bezpecnost": ("Bezpečnost", "warn"), "tvrzeni": ("Ověřené tvrzení", "neutral")}
    # verdikt tvrzení = druh informace, ne zdravotní stav: podloženo barvou značky (jako „Podle postupů“), žádná zelená ani červená
    VERD = {"podlozeno": ("podloženo", "accent"), "castecne": ("zčásti", "neutral"), "nepodlozeno": ("nepodloženo", "warn"),
            "vyvraceno": ("vyvráceno", "warn"), "nejasne": ("nejasné", "neutral")}

    AUTORI = {a.get("id"): a for a in D["autori"] if isinstance(a, dict)}

    def publikace_text(pb):
        """Počet odborných článků (PubMed) lidsky; None = jméno nejde jednoznačně spočítat."""
        if not isinstance(pb, dict):
            return ""
        p = pb.get("pocet")
        if p is None and not pb.get("dotaz"):
            return ev(pb.get("poznamka"))
        t = ("v PubMed žádný odborný článek" if p == 0 else
             f"{p} {tvar(p, 'odborný článek', 'odborné články', 'odborných článků')} v PubMed" if isinstance(p, int) else "počet nejde zjistit")
        return f"<span>{e(t)}</span>" + (f" – {ev(pb['poznamka'])}" if pb.get("poznamka") else "")

    def autor_blok(n):
        """Strukturovaně, kdo tvrzení říká: kdo to je, vzdělání, čemu se věnuje, publikace, co prodává (střet zájmů)."""
        a = AUTORI.get(n.get("autor"))
        odkaz = (f'<a href="{e(n["odkaz_tvrzeni"])}" target="_blank" rel="noopener noreferrer">odkaz ↗</a>' if n.get("odkaz_tvrzeni") else "")
        kde = " · ".join(x for x in (e(n.get("kdo_tvrdi") or ""), odkaz) if x)
        if not a:
            return f' <span class="small muted">({kde})</span>' if kde else ""
        radky = [("Kde zaznělo", kde), ("Kdo to je", ev(a.get("kdo_je"))), ("Vzdělání", ev(a.get("vzdelani"))),
                 ("Čemu se věnuje", e(", ".join(a.get("temata") or []))), ("Vědecké publikace", publikace_text(a.get("publikace"))),
                 ("Lidé", "<ul>" + "".join(f'<li><b>{e(c.get("jmeno"))}</b>{" (" + e(c["role"]) + ")" if c.get("role") else ""}'
                                            f'{" – " + ev(c["vzdelani"]) if c.get("vzdelani") else ""}'
                                            f'{"<br><span class=small>Publikace:</span> " + publikace_text(c["publikace"]) if c.get("publikace") else ""}</li>'
                                            for c in a.get("lide") or []) + "</ul>" if a.get("lide") else ""),
                 ("Střet zájmů", ev(a.get("prodava"))),   # co prodává / kdo sponzoruje
                 ("Kritika", ev(a.get("kritika")))]
        def popisek(u):   # doména, u více stránek téhož webu i poslední část adresy
            c = [x for x in re.sub(r"^https?://(www[.])?", "", u).split("/") if x]
            return c[0] + (" › " + c[-1] if len(c) > 1 and len({re.sub(r"^https?://(www[.])?", "", v).split("/")[0] for v in a.get("info_zdroje")}) < len(a.get("info_zdroje")) else "")
        info = " · ".join(f'<a href="{e(u)}" target="_blank" rel="noopener noreferrer">{e(popisek(u))} ↗</a>' for u in a.get("info_zdroje") or [])
        # sbalené (hlavní je tvrzení a verdikt); v titulku jen kdo a střet zájmů, zbytek uvnitř – akordeon podle Fluent 2
        return (f'<details class="sbal autor"><summary><span><b>Kdo to tvrdí:</b> {e(a.get("nazev"))}'
                + '</span><span class="sbal-x"><span class="sb-z">Podrobnosti</span><span class="sb-s">Skrýt</span> <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></span></summary>'
                '<div class="sbal-in"><dl>' + "".join(f"<dt>{t}</dt><dd>{h}</dd>" for t, h in radky if h and h.strip()) + '</dl>'
                + (f'<div class="small muted">Ověřeno {datum(a["overeno_dne"])}' if a.get("overeno_dne") else '<div class="small muted">')
                + (f'{" · " if a.get("overeno_dne") else ""}podle: {info}' if info else "") + '</div></div></details>')

    def sbalit_zdroje(ids):
        """Zdroje u novinky sbalené (akordeon jako „Kdo to tvrdí“) – seznam bývá dlouhý."""
        ids = [z for z in ids or [] if z]
        if not ids:
            return ""
        return (f'<details class="sbal"><summary><span><b>Zdroje</b> ({len(ids)})</span>'
                '<span class="sbal-x"><span class="sb-z">Zobrazit</span><span class="sb-s">Skrýt</span> <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></span></summary>'
                f'<div class="sbal-in"><ul class="zdroje-ul">{"".join("<li>" + zdroj_odkaz(z) + "</li>" for z in ids)}</ul></div></details>')

    def novinka_karta(n):
        t = TYP_N.get(n.get("typ"), (n.get("typ"), "neutral"))
        v = VERD.get(n.get("verdikt"))
        return (f'<div class="panel vz-k" id="{e(n["id"])}" data-druh="{"tvrzeni" if n.get("typ") == "tvrzeni" else "novinky"}" data-tema="{e(n.get("tema") or "")}"><div class="ph"><h2>{e(n.get("nazev"))}</h2><span>{"" if n.get("typ") == "tvrzeni" and v else chip(t[0], t[1])}{" " + chip("Studie: " + v[0], v[1], True) if v else ""}</span></div>'
                f'<div class="small muted" style="margin-top:-6px">{datum(n.get("datum"))}{" · " + e(n["tema"]) if n.get("tema") else ""}</div>'
                + (f'<p><b>Tvrdí:</b> {ev(n["tvrzeni"])}' + ("" if AUTORI.get(n.get("autor")) else autor_blok(n)) + "</p>"
                   + (autor_blok(n) if AUTORI.get(n.get("autor")) else "") if n.get("tvrzeni") else "")
                + (f'<p>{"<b>Studie říkají:</b> " if n.get("tvrzeni") else ""}{ev(n.get("shrnuti"))}</p>' if n.get("shrnuti") else "")
                + (f'<p><b>Pro vás:</b> {ev(n["dopad"])}</p>' if n.get("dopad") else "")
                + sbalit_zdroje(n.get("zdroje")) + "</div>")
    nov = [n for _, n in sorted(enumerate(D["novinky"]), key=lambda t: (t[1].get("datum") or "", t[0]), reverse=True)]   # nejnovější práce nahoře

    # Z výzkumu: novinky (nové studie, postupy, bezpečnost) a mýty a fakta (rozbory tvrzení) v jednom přehledu s filtry
    # (druh a téma); ?druh=tvrzeni|novinky přednastaví filtr – staré stránky Novinky a Mýty a fakta sem přesměrují
    ted = [n for n in nov if (DNES - jako_datum(n["datum"])).days <= 365]
    star = [n for n in nov if n not in ted]
    _n_t = sum(1 for n in nov if n.get("typ") == "tvrzeni")
    _poc_t = {}   # pořadí témat řeší filtr_skupina / evFiltry (podle počtu, česká abeceda)
    for n in nov:
        if n.get("tema"):
            _poc_t[n["tema"]] = _poc_t.get(n["tema"], 0) + 1
    _temata = sorted(_poc_t, key=lambda t: (-_poc_t[t], t.lower()))   # nejčastější téma první; česká abeceda při shodě – JS níže
    vz_filtry = (filtr_skupina("druh", "Druh", "Vše", len(nov), [("tvrzeni", "Mýty a fakta", _n_t, ""), ("novinky", "Novinky", len(nov) - _n_t, "")], "pevne")
                 + (filtr_skupina("tema", "Téma", "Všechna témata", len(nov), [(t, t, _poc_t[t], "") for t in _temata], trida="vz-t") if len(_temata) > 1 else "")) if nov else ""
    # hledání v textu karet (bez ohledu na diakritiku) + filtry druh a téma; při hledání se rozbalí Starší než rok
    vz_js = ("<script>" + JS_ZVYRAZNI + "{const S={druh:'',tema:'',q:[]},K=[...document.querySelectorAll('.vz-k')];"
             + JS_NORM + "const TX=new Map(K.map(k=>{const c=k.cloneNode(true);c.querySelectorAll('details').forEach(d=>d.remove());return[k,norm(c.textContent)]}));"
             "function uk(){K.forEach(k=>k.hidden=!!(S.druh&&k.dataset.druh!==S.druh||S.tema&&k.dataset.tema!==S.tema||S.q.length&&!S.q.every(w=>evMa(TX.get(k),w))));"
             "document.querySelectorAll('.vz-star').forEach(d=>{d.hidden=!d.querySelector('.vz-k:not([hidden])');if(S.q.length&&!d.hidden)d.open=true});"
             "const p=document.querySelector('.vz-nic');if(p)p.hidden=K.some(k=>!k.hidden);"
             # počty u filtrů podle druhého filtru a hledání (fazety): téma bez karet v daném druhu se vypne
             "const sed=(k,x,v)=>(x!=='druh'&&S.druh&&k.dataset.druh!==S.druh)||(x!=='tema'&&S.tema&&k.dataset.tema!==S.tema)||(S.q.length&&!S.q.every(w=>evMa(TX.get(k),w)))||(v&&k.dataset[x]!==v);"
             "document.querySelectorAll('.filtry button[data-k]').forEach(b=>{const x=b.dataset.k,c=K.filter(k=>!sed(k,x,b.dataset.v)).length;"
             "b.querySelector('.n').textContent=c;b.disabled=!c&&b.dataset.v!==S[x]})}"
             + FILTR_JS + ";const N=evFiltry((k,v)=>{S[k]=v;uk()});"
             "const q=new URLSearchParams(location.search).get('druh');if(q==='tvrzeni'||q==='novinky')S.druh=q;"
             "const h=location.hash&&document.getElementById(decodeURIComponent(location.hash.slice(1)));"
             "if(h&&h.classList.contains('vz-k')&&S.druh&&h.dataset.druh!==S.druh)S.druh='';N('druh',S.druh);uk();"
             "if(h){const d=h.closest('details');if(d)d.open=true}"
             + "const I=document.getElementById('vz-q');if(I)I.addEventListener('input',()=>{const t=norm(I.value).split(/\\s+/).filter(Boolean);S.q=t.length?evSlova([...TX.values()],t):[];uk();"
             "zvyrazni(K.filter(k=>!k.hidden),S.q)})}</script>")
    obsah = (hlava("Z výzkumu", "Nové studie k vašim tématům a rozbory tvrzení z podcastů, článků a videí – vždy se silou důkazu "
                   "a s tím, co to znamená pro vás. U tvrzení i to, kdo ho šíří a zda má na věci doložený finanční zájem.")
             + (pole_hledani('<input type="search" id="vz-q" class="big-search" placeholder="Hledat ve studiích a tvrzeních…" aria-label="Hledat v Z výzkumu">', "sbox-m") if len(nov) > 3 else "")
             + vz_filtry + '<div style="margin-top:16px">'
             + ("".join(novinka_karta(n) for n in ted) if ted else "")
             + ('<div class="panel vz-nic" hidden><p style="margin:0">V tomto výběru nic není.</p></div>' if nov else
                '<div class="panel"><p style="margin:0">Zatím nic. Napište Claudovi „co je nového k mým tématům?“ (nejlépe jednou za měsíc) '
                'nebo „ověř tohle tvrzení: …“ s odkazem na článek, podcast nebo video.</p></div>')
             + (f'<details class="panel vz-star"><summary>Starší než rok ({len(star)})</summary>{"".join(novinka_karta(n) for n in star)}</details>' if star else "")
             + "</div>" + (vz_js if nov else ""))
    zapis_soubor("vyzkum.html", stranka("Z výzkumu", obsah, "vyzkum.html"))
    hledani.append({"t": "Z výzkumu", "k": "Stránka", "u": "vyzkum.html", "s": "nové studie a ověřená tvrzení k vašim tématům",
                    "x": "výzkum studie novinky mýty fakta tvrzení"})
    for _stara, _druh in (("novinky.html", "novinky"), ("tvrzeni.html", "tvrzeni")):   # staré adresy (záložky, odkazy) → Z výzkumu s filtrem
        zapis_soubor(_stara, f'<!doctype html><meta charset="utf-8"><title>Z výzkumu</title><meta name="robots" content="noindex">'
                             f'<script>location.replace("vyzkum.html?druh={_druh}"+location.hash)</script><a href="vyzkum.html?druh={_druh}">Z výzkumu</a>')
    for n in D["novinky"]:
        je_t = n.get("typ") == "tvrzeni"
        hledani.append({"t": n.get("nazev"), "k": "Ověřené tvrzení" if je_t else "Novinka", "u": f'vyzkum.html#{n["id"]}', "s": n.get("shrnuti") or "",
                        "x": " ".join([str(n.get(k) or "") for k in ("nazev", "tema", "tvrzeni", "shrnuti", "dopad", "kdo_tvrdi")]
                                      + [str((AUTORI.get(n.get("autor")) or {}).get("nazev") or "")])})

    # ===== přehled =====
    vahy = sorted([m for m in D["mereni"] if m.get("typ") == "vaha" and isinstance(m.get("hodnota"), (int, float))], key=lambda m: m["datum"])
    tlaky = sorted([m for m in D["mereni"] if m.get("typ") == "tlak"], key=lambda m: m["datum"])
    bmi = sorted([h for h in D["hodnoceni"] if h.get("nastroj") == "BMI"], key=lambda h: h["datum"])
    try:
        _vy = float(pv("vyska_cm") or 0)
    except (TypeError, ValueError):
        _vy = 0
    if vahy and _vy and (not bmi or bmi[-1]["datum"] < vahy[-1]["datum"]):   # BMI z poslední váhy a výšky, když není novější zapsané
        bmi = bmi + [{"nastroj": "BMI", "vysledek": round(vahy[-1]["hodnota"] / (_vy / 100) ** 2, 1), "datum": vahy[-1]["datum"], "puvod": "vypocet"}]
    pas = sorted([m for m in D["mereni"] if m.get("typ") == "pas"], key=lambda m: m["datum"])
    letos = [m for m in vahy if m["datum"][:4] == str(DNES.year)]
    delta = (vahy[-1]["hodnota"] - letos[0]["hodnota"]) if len(letos) >= 2 else None
    blizko = [x for x in planovano if x.get("termin") and (jako_datum(x["termin"]) - DNES).days <= 60]
    PRIORITA = {"lekar": 0, "postup": 1, "uvaha": 2}

    def rec_html(x):
        druh = x.get("druh")
        return (f'<div class="rec {e(druh)}"><h3>{e(x.get("tema", "").capitalize())} {chip(DRUH.get(druh, (druh, "neutral"))[0], DRUH.get(druh, ("", "neutral"))[1])}</h3>'
                f'<p>{ev(x.get("souhrn") or x.get("text"))}</p>'
                + ('<span class="verify">Úvaha AI – ověřte u lékaře.</span>' if druh == "uvaha" else "")
                + (f'<details><summary>Podrobnosti a zdroje</summary>' + (f'<p class="small" style="margin:6px 0">{ev(x.get("text"))}</p>' if x.get("souhrn") and x.get("text") else "") +
                   f'<ul class="small">{"".join("<li>" + zdroj_odkaz(z) + "</li>" for z in x.get("zdroje") or [])}</ul></details>' if x.get("souhrn") or x.get("zdroje") else "")
                + "</div>")
    aktivni_dop = sorted([x for x in D["doporuceni"] if x.get("stav") == "aktivni"], key=lambda x: PRIORITA.get(x.get("druh"), 3))
    dop_html = "".join(rec_html(x) for x in aktivni_dop[:3]) + (
        f'<details><summary>Další doporučení ({len(aktivni_dop) - 3})</summary>{"".join(rec_html(x) for x in aktivni_dop[3:])}</details>' if len(aktivni_dop) > 3 else "")
    # poslední preventivní prohlídka: novější z profilu a z hotové položky plánu (pravidlo preventivní prohlídky nebo název) –
    # Claude zapíše hotovou prohlídku do plánu i do profilu, ale stačí jedno z toho
    pp = max([str(pv("posledni_preventivni_prohlidka") or "")] + [str(x.get("termin") or "") for x in D["plan"] if x.get("stav") == "hotovo"
             and x.get("typ") == "prevence" and re.search(r"preventivn\w* prohl", (str(x.get("pravidlo") or "").replace("_", " ") + " " + str(x.get("nazev") or "")).lower())
             and not re.search(r"zub|stomat|dentál|zahn|dental", (str(x.get("pravidlo") or "") + " " + str(x.get("nazev") or "")).lower())]) or None
    # poslední výsledek každého parametru – i když má jen jeden odběr (sledovane = aspoň dva, pro grafy vývoje)
    lab_posl_vse = {k: max(v, key=lambda r: r.get("datum") or "") for k, v in skupiny.items()}
    mimo = [k for k in sorted(lab_posl_vse, key=lambda k: (LAB_PORADI.index(k) if k in LAB_PORADI else 99, k))
            if (lab_posl_vse[k].get("priznak") or "") in ("H", "L")]
    posl_lab = max((x["datum"] for x in D["laborator"] if x.get("datum")), default="")
    dg_akt = [x for x in D["diagnozy"] if x.get("stav") == "aktivni"]
    nejnovejsi = {}   # validovaná skóre (FINDRISC…) – na stránce Rizika
    for h in D["hodnoceni"]:
        if h.get("nastroj") != "BMI" and (h["nastroj"] not in nejnovejsi or h["datum"] > nejnovejsi[h["nastroj"]]["datum"]):
            nejnovejsi[h["nastroj"]] = h
    skore = "".join(f'<div class="score"><div class="eyebrow">{ev(h["nastroj"])}</div><div class="sv">{ev(h.get("vysledek"))}</div>'
                    + (findrisc_skala(str(h.get("vysledek"))) if h["nastroj"].startswith("FINDRISC") else "") + "</div>" for h in nejnovejsi.values())

    # kondice: kolik oblastí je v cíli (přehled, ne validované skóre) – každá oblast má kritérium, odkaz a ikonu stavu
    def bez_dat(vyzva):   # jeden prázdný stav všech dlaždic: „bez údajů“ + šedý řádek s tím, co udělat (design.md → Prázdné stavy)
        return ("neutral", "bez údajů", vyzva)

    def stav_lab(k):   # → (stav, hodnota, poznámka)
        if k not in lab_posl_vse:
            return bez_dat("změřit při příštím odběru krve")
        r = lab_posl_vse[k]
        stary = (DNES - jako_datum(r["datum"])).days > 3 * 365
        mimo_n = (r.get("priznak") or "") in ("H", "L")
        posun = LAB_ZMENY.get(k)   # skutečná změna podle RCV – i v normě stojí za řeč s lékařem
        return ("warn" if mimo_n or (posun and posun[1] == "warn" and not stary) else "neutral" if stary else "ok",
                f'{cislo(r["hodnota"])} {r.get("jednotka", "")}'.strip(),
                f'z roku {r["datum"][:4]}' + (" – mimo normu" if mimo_n else " – starší údaj, změřit" if stary else "")
                + (f'; {posun[0].split(" – ")[0]}' if posun else ""))
    pohyb_dop = any(x.get("tema") == "pohyb" and x.get("stav") == "aktivni" for x in D["doporuceni"])
    tlak_stary = not tlaky or (DNES - jako_datum(tlaky[-1]["datum"])).days > 2 * 365
    tlak_k = tlak_kat(tlaky[-1].get("hodnota")) if tlaky else None
    # velmi vysoký tlak (od 180/110, reference/bezpecnost.md): klidná věta s jasným krokem na Přehledu i Tělu, bez nabídky simulace
    tlak_akut = bool(tlak_k and tlak_k[1] == "velmi vysoký" and not tlak_stary)
    tlak_veta = (f'<div class="panel lek-pozor tlak-akut" role="alert"><p style="margin:0"><b>Poslední tlak {e(tlaky[-1]["hodnota"])} '
                 f'({datum(tlaky[-1]["datum"])}) je velmi vysoký.</b> <span>Změřte ho znovu za pár minut, vsedě a v klidu. Pokud zůstane '
                 'takhle vysoko, ozvěte se lékaři ještě dnes (mimo ordinační hodiny pohotovost). Při bolesti na hrudi, dušnosti nebo '
                 f'poruše řeči či vidění volejte {tel(CISLA.get("zachranka") or "112")}.</span></p></div>') if tlak_akut else ""
    ko_st = koureni_stav(pv("koureni"))
    tet = next((x for x in sorted(D["ockovani"], key=lambda x: x.get("datum", ""), reverse=True) if any("tetanus" in p.lower() for p in x.get("proti") or [])), None)
    # Pohyb: minuty svižného pohybu z profilu (pohyb_svizny_min_denne) → stav podle WHO; jen volný popis pohybu z rozhovoru
    # → „z vaší odpovědi“ s výzvou potvrdit minuty (ne „neověřeno“, jako by uživatel nic neřekl)
    _pm_d = cislo_z(pv("pohyb_svizny_min_denne"))
    _poh_t = str(pv("pohyb") or "").strip()
    if pohyb_dop or (_pm_d is not None and _pm_d * 7 < 150):
        obl_pohyb = ("warn", "pod cílem", (f"asi {round(_pm_d * 7)} min týdně; " if _pm_d is not None else "") + "WHO: 150–300 min týdně a 2× posilování")
    elif _pm_d is not None:
        obl_pohyb = ("ok", f"{round(_pm_d * 7)} min týdně", "WHO: 150–300 min týdně a 2× posilování")
    elif _poh_t:
        obl_pohyb = ("neutral", "z vaší odpovědi", f"„{_poh_t if len(_poh_t) <= 60 else _poh_t[:57].rsplit(' ', 1)[0] + '…'}“ – potvrďte Claudovi minuty týdně")
    else:
        obl_pohyb = bez_dat("řekněte Claudovi, kolik minut týdně se hýbete")
    oblasti = [  # (název, stav, hodnota, poznámka, odkaz) – hodnota velkým písmem na dlaždici, poznámka pod ní
        ("Pohyb", *obl_pohyb, "telo.html#pohyb"),
        ("Obvod pasu", *((stav_pasu(pas[-1]["hodnota"], pv("pohlavi"), pv("vyska_cm"))[0], f'{cislo(pas[-1]["hodnota"])} cm',
                          stav_pasu(pas[-1]["hodnota"], pv("pohlavi"), pv("vyska_cm"))[2]) if pas else bez_dat("změřte pas a řekněte to Claudovi")), "telo.html#pas"),
        ("BMI", *((stav_bmi(bmi[-1]["vysledek"])[0], cislo(round(float(bmi[-1]["vysledek"]), 1)) if isinstance(bmi[-1]["vysledek"], (int, float)) else cislo(bmi[-1]["vysledek"]),
                   "zdravé 18,5–24,9 podle WHO") if bmi else bez_dat("řekněte Claudovi váhu a výšku")), "telo.html#bmi"),
        ("Krevní tlak", *(("neutral" if tlak_stary or not tlak_k else tlak_k[0], tlaky[-1]["hodnota"],
                           f'z roku {tlaky[-1]["datum"][:4]} – změřit' if tlak_stary else (tlak_k[1] if tlak_k else "")) if tlaky else bez_dat("změřte tlak a řekněte to Claudovi")), "telo.html#tlak"),
        # bez výsledku vede dlaždice na Laboratoř bez kotvy (karta parametru neexistuje)
        *((n_, *stav_lab(n_), f'laborator.html#{lab_kotva(n_)}' if n_ in sledovane else "laborator.html")
          for n_ in ("HDL cholesterol", "LDL cholesterol", "Glukóza nalačno")),
        ("Kouření", *(({"nekouri": "ok", "byvaly": "ok", "kouri": "bad"}[ko_st],
                       {"nekouri": "nekouříte", "byvaly": "dříve jste kouřili", "kouri": "kouříte"}[ko_st],
                       "nejúčinnější změna pro zdraví je přestat" if ko_st == "kouri" else "") if ko_st in ("nekouri", "byvaly", "kouri")
                      else bez_dat("řekněte Claudovi, jestli kouříte")), "telo.html#koureni"),
        ("Prevence", *((("warn" if (DNES - jako_datum(pp)).days > 730 else "ok"), datum(str(pp)[:7]),
                        "poslední prohlídka" + (" – po termínu" if (DNES - jako_datum(pp)).days > 730 else "")) if pp
                       else bez_dat("řekněte Claudovi, kdy jste byli na preventivní prohlídce")), "prevence.html"),
        ("Očkování", *((("ok" if (DNES - jako_datum(tet["datum"])).days < 3650 else "warn"), f'tetanus {datum(tet["datum"])[-4:]}',
                        "platí" if (DNES - jako_datum(tet["datum"])).days < 3650 else "přeočkovat") if tet
                       else bez_dat(OCK_PRAZDNE.lower().replace("očkování zatím ", "zatím ") + " – pošlete Claudovi fotku průkazu")), "prevence.html"),
    ]
    # Kondice a pády: jen když je test kondice pod hranicí ve věku, pro který platí (stejné hranice jako Tělo → Testy kondice:
    # 5× vstát ze židle nad 15 s od 60 let – EWGSOP2; stoj na jedné noze pod 10 s od 50 let – Araujo 2022)
    _mer_p = lambda typ: max((m for m in D["mereni"] if m.get("typ") == typ and isinstance(m.get("hodnota"), (int, float))), key=lambda m: m["datum"], default=None)
    _zid, _sto = _mer_p("vstavani_zidle"), _mer_p("stoj_jedna_noha")
    _kond = ([f'5× vstát ze židle {cislo(_zid["hodnota"])} s'] if _zid and _vek and _vek >= 60 and _zid["hodnota"] > 15 else []) + (
        [f'stoj na jedné noze {cislo(_sto["hodnota"])} s'] if _sto and _vek and _vek >= 50 and _sto["hodnota"] < 10 else [])
    if _kond:
        oblasti.append(("Kondice a pády", "warn", "pod hranicí", " · ".join(_kond) + " – trénovat sílu a rovnováhu", "telo.html#testy-kondice"))
    IK = {"ok": "✓", "warn": "!", "bad": "!", "neutral": "?"}
    pocet = {s: sum(1 for o in oblasti if o[1] == s) for s in ("ok", "warn", "bad", "neutral")}
    v_cili, k_reseni, chybi = pocet["ok"], pocet["warn"] + pocet["bad"], pocet["neutral"]
    # u položek k řešení / bez aktuálních dat odkaz na simulátor, který údaj používá (jen vykreslené simulátory)
    SIM_OK["cukrovka"] = bool(pas and vahy and pv("vyska_cm") and pv("rok_narozeni") and any(h["nastroj"].startswith("FINDRISC") for h in D["hodnoceni"]))
    SIM_N = {"tlak": "Krevní tlak", "srdce": "Srdce a cévy", "cukrovka": "Cukrovka"}
    SIM_OBL = {"Krevní tlak": ("tlak", "srdce"), "HDL cholesterol": ("srdce",), "LDL cholesterol": ("srdce",), "Glukóza nalačno": ("cukrovka",)}

    def k_sim(n, s):
        o = [k for k in SIM_OBL.get(n, ()) if SIM_OK.get(k)] if s != "ok" and not tlak_akut else []
        return (f'<span class="k-sim small"><span>Vyzkoušejte v simulaci:</span> '
                + " · ".join(f'<a href="simulace.html#{k}">{SIM_N[k]}</a>' for k in o) + "</span>") if o else ""

    def k_rows(stavy):   # řádkový seznam oblastí (stránka Doporučení → „V pořádku“)
        return '<ul class="k-rows">' + "".join(f'<li><a href="{u}"><span class="ikst {s}" aria-hidden="true">{IK[s]}</span><span><b>{e(n)}</b>'
                                               f'<span class="p">{e(h + (" – " + t if t else ""))}</span></span></a>{k_sim(n, s)}</li>'
                                               for n, s, h, t, u in oblasti if s in stavy) + "</ul>"

    # souhrn „Jak na tom jste“: počty, pruh i dlaždice v jednom pořadí – v pořádku → pozornost → vysoké riziko → bez dat
    POR = {"ok": 0, "warn": 1, "bad": 2, "neutral": 3}
    STAV_T = {"ok": "v pořádku", "warn": "potřebuje pozornost", "bad": "k řešení s lékařem", "neutral": "bez aktuálních dat"}   # stejně jako legenda
    obl_serazene = sorted(oblasti, key=lambda o: POR[o[1]])

    def pruh():   # jeden dílek na oblast, stejné pořadí jako text nad ním a dlaždice pod ním
        return (f'<div class="pr-bar" role="img" aria-label="{souhrn_txt}">'
                + "".join(f'<i class="{o[1]}"></i>' for o in obl_serazene) + '</div>')

    # šířky dlaždic v rozložení vedle Objevujte (mřížka 6 sloupců – reference/design.md → Přehled): plynule po třech
    # v pořadí stavů, roztáhne se jen neúplný poslední řádek (1 = celá šířka, 2 = napůl) – velikost dlaždice nenese význam
    def sire_dlazdic(obl):
        n = len(obl)
        return {obl[-1][0]: "s6"} if n % 3 == 1 else {o[0]: "s3" for o in obl[-2:]} if n % 3 == 2 else {}
    SIRE = sire_dlazdic(obl_serazene)


    def dlazdice(n, s, h, t, u):
        return (f'<li class="pr-o {s}{" " + SIRE[n] if n in SIRE else ""}"' + f'><a href="{u}"><span class="pr-oh"><span class="ikst {s}" aria-hidden="true">{IK[s]}</span><b>{e(n)}</b></span>'
                f'<span class="pr-v">{e(h)}</span>'
                + (f'<span class="pr-p">{e(t)}</span>' if t else "")
                + f'<span class="sr">{STAV_T[s]}</span></a>{k_sim(n, s)}</li>')
    pocty = [(s_, c, t) for s_, c, t in (("ok", v_cili, "v pořádku"),
             ("warn", pocet["warn"], tvar(pocet["warn"], "potřebuje pozornost", "potřebují pozornost", "potřebuje pozornost")),
             ("bad", pocet["bad"], "k řešení s lékařem"), ("neutral", chybi, "bez aktuálních dat")) if c]
    souhrn_txt = " · ".join(f"{c} {t}" for _, c, t in pocty)
    # počet k řešení / s vysokým rizikem je odkaz na první takovou dlaždici (na telefonu bývá až dole – design.md → Přehled)
    sub = "".join(f'<span><i class="pr-li {s_}" aria-hidden="true"></i>'
                  + f'{c} {t}' + '</span>'
                  for s_, c, t in pocty)
    # cíl uživatele (profil cil) se na Přehledu nevypisuje – jen opakoval jeho větu; dál řídí výběr témat Objevujte
    # „Jak hodnotíme“: vysvětlení dlaždic v dialogu místo poznámky pod nimi (vzor dialogů simulací, Fluent Dialog)
    PR_JAK = (f'<button type="button" class="btn ghost sm pr-jak" aria-haspopup="dialog" aria-label="Jak hodnotíme" title="Jak hodnotíme" '
              f'onclick="document.getElementById(\'pr-dlg\').showModal()">{ikona("help")}<span>Jak hodnotíme</span></button>')   # na mobilu jen ikona
    PR_DLG = ('<dialog class="dlg" id="pr-dlg" aria-labelledby="pr-dlg-h" onclick="if(event.target===this)this.close()"><div class="dlg-in">'
              '<div class="dlg-hl"><div><h2 id="pr-dlg-h">Jak hodnotíme oblasti</h2><p class="small muted">Jak na tom jste – co znamenají dlaždice</p></div>' + DLG_X + '</div>'
              '<h3>Kontrolní seznam, ne známka</h3><p>Každá dlaždice porovná váš poslední údaj s cílem z doporučeného postupu '
              'nebo s normou laboratoře. Neříká, jak zdraví jste – jen kde je co probrat nebo změřit. Diagnózu stanoví jen lékař.</p>'
              '<h3>Co znamenají značky</h3><ul class="list">'
              f'<li><span class="ikst warn" aria-hidden="true">!</span><div><b>K řešení</b> – údaj je mimo cíl nebo normu, nebo se výsledek krve skutečně změnil (víc než běžné kolísání).</div></li>'
              f'<li><span class="ikst neutral" aria-hidden="true">?</span><div><b>Bez aktuálních dat</b> – údaj chybí nebo je starý (tlak víc než 2 roky, krevní testy víc než 3 roky). Stačí ho změřit.</div></li>'
              f'<li><span class="ikst ok" aria-hidden="true">✓</span><div><b>V pořádku</b> – údaj je v cíli nebo v normě.</div></li></ul>'
              '<h3>Odkud jsou cíle</h3><p>Pohyb a BMI podle WHO, obvod pasu podle ESC, krevní tlak podle ESC 2024 (pod 120/70 v pořádku, '
              '120–139/70–89 zvýšený, od 140/90 vysoký, od 180/110 velmi vysoký – změřit znovu a ozvat se lékaři ještě dnes), krevní testy podle norem vaší laboratoře, preventivní prohlídka a očkování '
              'podle pravidel vaší země. Jedno měření nic neurčuje – rozhoduje opakované.</p>'
              '<h3>Podrobnosti</h3><p>Klepněte na dlaždici – otevře se stránka s vývojem, zdrojem a tím, co s tím dělat.</p>'
              '</div></dialog>')
    kondice = (f'<section class="panel pr-hero" aria-labelledby="pr-h"><div class="ph"><div><h2 id="pr-h">Jak na tom jste</h2><p class="pr-sub">{sub}</p></div>{PR_JAK}</div>'
               + pruh() +
               f'<ul class="pr-obl">{"".join(dlazdice(*o) for o in obl_serazene)}</ul>'
               + PR_DLG + '</section>')
    rizika_vyznam = [r for r in D["rizika"] if r.get("uroven") in ("zvysene", "mirne")]
    # co máte udělat – nejbližší úkoly
    # jen prošlé a do 3 měsíců (vzdálené termíny patří do Plánu); datum z názvu pryč – je vlevo (reference/design.md)
    ukoly = [x for x in planovano if x.get("termin") and jako_datum(x["termin"]) <= DNES + dt.timedelta(days=92)][:3]
    def bez_data(t, d):
        return re.sub(rf"\s*\bdo\s+{d.day}\.\s*{d.month}\.(\s*{d.year})?", "", t).strip() or t
    todo = "".join(f'<li data-ukol="{e(x.get("id") or "")}"{" class=po" if jako_datum(x["termin"]) < DNES else ""}><span class="d"><b>{jako_datum(x["termin"]).day}. {jako_datum(x["termin"]).month}.</b><span class="d-kdy">{e(kdy(x["termin"])[0])}</span></span>'
                   f'<span><span class="uk-t">{ev(bez_data(x["nazev"].split("(")[0].split(" – ")[0].strip(), jako_datum(x["termin"])))}</span>'
                   + (" " + chip("po termínu", "warn") if jako_datum(x["termin"]) < DNES else "")
                   + uk_akce(kratky_nazev(x), kal_tiche(x)) + '</span></li>' for x in ukoly)

    # ===== co se změnilo od minula – prohlížeč (localStorage) porovná otisky dat s tím, co uživatel viděl naposledy =====
    def otisk(*casti):
        return hashlib.md5(json.dumps(casti, ensure_ascii=False, sort_keys=True, default=str).encode("utf-8")).hexdigest()[:8]
    zm = []   # {k: klíč, s: otisk, t: typ, x: text, u: odkaz, d: datum události}
    for z in D["zpravy"]:
        zm.append({"k": "z:" + z["id"], "s": otisk(z.get("shrnuti"), z.get("stav")), "t": "Zpráva", "x": f'{nazev_odd(z)}: {z.get("shrnuti") or ""}',
                   "u": f'zprava-{z["id"]}.html', "d": z.get("datum") or ""})
    lab_dny = {}
    for r in D["laborator"]:
        if r.get("datum"):
            lab_dny.setdefault(r["datum"], []).append(r)
    for d0, rr in lab_dny.items():
        mimo_d = [r["parametr"] for r in rr if (r.get("priznak") or "") in ("H", "L")]
        zm.append({"k": "l:" + d0, "s": otisk([(r.get("parametr"), r.get("hodnota")) for r in rr]), "t": "Laboratoř",
                   "x": f'{len(rr)} {tvar(len(rr), "hodnota", "hodnoty", "hodnot")} z odběru {datum(d0)}' + (f' – mimo normu: {", ".join(mimo_d)}' if mimo_d else " – vše v normě"), "u": "laborator.html", "d": d0})
    for k, (text, tr) in LAB_ZMENY.items():   # skutečná změna / dlouhodobý posun – vyskočí jako nové, když přibude výsledek, který ji ukáže
        zm.append({"k": "lz:" + k, "s": otisk(sledovane[k][-1]["datum"], text), "t": "Zlepšení" if tr == "ok" else "Skutečná změna", "x": f'{k}: {text}',
                   "u": f'laborator.html#{lab_kotva(k)}', "d": sledovane[k][-1]["datum"]})
    TYP_MER = {"vaha": ("Váha", "kg"), "tlak": ("Krevní tlak", "mmHg"), "pas": ("Obvod pasu", "cm"), "vyska": ("Výška", "cm"), "tep": ("Tep", "/min"),
               "vstavani_zidle": ("5× vstát ze židle", "s"), "stoj_jedna_noha": ("Stoj na jedné noze", "s"), "stisk": ("Síla stisku", "kg"),
               "glykemie": ("Glykémie", "mmol/l"), "spanek_hodin": ("Spánek", "h"), "kroky": ("Kroky", "za den"), "beh_rychlost": ("Rychlost běhu", "km/h")}
    for m in D["mereni"]:
        n, j = TYP_MER.get(m.get("typ"), (str(m.get("typ")).replace("_", " ").capitalize(), m.get("jednotka") or ""))
        hod = cislo(m.get("hodnota")) if isinstance(m.get("hodnota"), (int, float)) else m.get("hodnota")
        zm.append({"k": "m:" + str(m.get("id")), "s": otisk(m.get("hodnota")), "t": "Měření", "x": f'{n} {hod} {j} ({datum(m.get("datum"))})', "u": "telo.html", "d": m.get("datum") or ""})
    for o in D["ockovani"]:
        zm.append({"k": "o:" + str(o.get("id")), "s": otisk(o.get("vakcina"), o.get("datum")), "t": "Očkování", "x": f'{o.get("vakcina")}' + (f' ({proti_txt(o)})' if proti_txt(o) else ""),
                   "u": "prevence.html", "d": o.get("datum") or ""})
    for x in D["doporuceni"]:
        zm.append({"k": "d:" + x["id"], "s": otisk(x.get("souhrn") or x.get("text"), x.get("stav")), "t": "Doporučení",
                   "x": (x.get("souhrn") or x.get("text") or "") + ("" if x.get("stav") == "aktivni" else " (už neplatí)"), "u": "doporuceni.html", "d": x.get("datum") or ""})
    for x in uziva:
        h = x.get("hodnoceni") or {}
        if h:
            zm.append({"k": "h:" + x["id"], "s": otisk(h.get("verdikt"), h.get("text"), h.get("plusy"), h.get("minusy")), "t": "Doplněk",
                       "x": f'{kratky(x)}: {h.get("verdikt")}', "u": "doporuceni.html#doplnky", "d": h.get("datum") or ""})
    for x in D["plan"]:
        if x.get("typ") != "otazka":
            konec = {"hotovo": " – hotovo", "zruseno": " – zrušeno"}.get(x.get("stav"), f' – {datum(x.get("termin"))}' if x.get("termin") else "")
            zm.append({"k": "p:" + x["id"], "s": otisk(x.get("stav"), x.get("termin")), "t": "Plán", "x": kratky_nazev(x) + konec, "u": "plan.html", "d": ""})
    for r in D["rizika"]:
        zm.append({"k": "r:" + str(r.get("id")), "s": otisk(r.get("uroven"), r.get("shrnuti")), "t": "Riziko",
                   "x": f'{r.get("oblast")}: {UROVEN.get(r.get("uroven"), (r.get("uroven"),))[0]}', "u": "rizika.html", "d": r.get("datum") or ""})
    for x in D["diagnozy"]:
        zm.append({"k": "g:" + str(x.get("id")), "s": otisk(x.get("stav")), "t": "Diagnóza",
                   "x": f'{(x.get("laicky") or (x.get("nazev") or "").split("(")[0].strip())} ({MAPA_STAV.get(x.get("stav"), x.get("stav") or "")})', "u": "diagnozy.html", "d": x.get("od") or ""})
    for p in D["pripady"]:
        zm.append({"k": "c:" + p["id"], "s": otisk(p.get("stav"), p.get("denik"), p.get("zaver")), "t": "Potíž",
                   "x": f'{p.get("nazev")} – {STAV_P.get(p.get("stav"), (p.get("stav"),))[0].lower()}', "u": f'pripady.html#{p["id"]}', "d": p.get("od") or ""})
    for n in D["novinky"]:
        je_t = n.get("typ") == "tvrzeni"
        zm.append({"k": "n:" + n["id"], "s": otisk(n.get("shrnuti"), n.get("verdikt"), n.get("dopad")), "t": "Tvrzení" if je_t else "Novinka", "x": n.get("nazev") or "",
                   "u": f'{"tvrzeni" if je_t else "novinky"}.html#{n["id"]}', "d": n.get("datum") or ""})
    zm.sort(key=lambda z: z["d"], reverse=True)
    zm_json = json.dumps(zm, ensure_ascii=False).replace("</", "<\\/")
    zmeny = ('<div class="panel" id="zmeny"><div class="ph"><h2>Co se změnilo od minula</h2><button class="btn ghost sm" id="zm-ok" hidden>Mám přečteno</button></div>'
             '<p class="small muted" id="zm-pod" style="margin:-6px 0 8px"></p><ul class="zm" id="zm-list"></ul>'
             '<details id="zm-vic" hidden><summary class="small"></summary><ul class="zm" id="zm-list2"></ul></details>'
             '<noscript><p class="small muted">Přehled změn potřebuje JavaScript.</p></noscript></div>'
             f'<script>(()=>{{const Z={zm_json},DNES="{DNES.isoformat()}",K="zmeny_videno";' + JS_ZMENY)

    # rychlé odkazy do sekcí – jedna věta stavu u každé
    posl_k = klinicke[0] if klinicke else None
    ql = [("doporuceni.html", "rec", "Doporučení", f'{len(aktivni_dop)} aktivních, doplňky s plusy a minusy'),
          ("telo.html", "body", "Tělo a kondice", (f'Váha {cislo(vahy[-1]["hodnota"])} kg' + (f', BMI {cislo(bmi[-1]["vysledek"])}' if bmi else "")) if vahy else "váha, BMI, pas, tlak"),
          ("laborator.html", "lab", "Laboratoř", (f"Poslední odběr {posl_lab[:4]}" + (f'; mimo normu {", ".join(mimo)}' if mimo else "; v normě")
                                                   + (f'; skutečná změna: {", ".join(LAB_ZMENY)}' if LAB_ZMENY else "")) if posl_lab else "zatím bez výsledků"),
          ("zpravy.html", "file", "Zprávy", f'Poslední {datum(posl_k["datum"])}, {nazev_odd(posl_k)}' if posl_k else "zatím žádné"),
          ("leky.html", "pill", "Léky a doplňky", f'{len(uziva)} {tvar(len(uziva), "přípravek", "přípravky", "přípravků")}' + (f', {len(leky_rx)} na předpis' if leky_rx else "")),
          ("pripady.html", "chat", "Potíže a příznaky", (f'{len(pripady_otevrene)} se řeší: ' + ", ".join(p.get("nazev") or "" for p in pripady_otevrene)) if pripady_otevrene else "Nic neřešíte. Trápí-li vás něco, napište Claudovi."),
          ("rizika.html", "shield", "Zdravotní rizika", ("Věnovat pozornost: " + ", ".join(r["oblast"] for r in rizika_vyznam)) if rizika_vyznam
           else f'{len(D["rizika"])} {tvar(len(D["rizika"]), "oblast hodnocena", "oblasti hodnoceny", "oblastí hodnoceno")}, nic zvýšeného' if D["rizika"]
           else "zatím nehodnoceno – řekněte Claudovi „zhodnoť moje rizika“"),
          ("diagnozy.html", "steth", "Diagnózy", f'{len(dg_akt)} {tvar(len(dg_akt), "aktivní diagnóza", "aktivní diagnózy", "aktivních diagnóz")}')]
    qlinks = ('<div class="panel"><h2>Kam dál</h2><div class="qlinks">'
              + "".join(f'<a href="{u}"><b>{ikona(i)}{e(t)}</b><span>{e(s)}</span></a>' for u, i, t, s in ql) + "</div></div>")
    # nový uživatel bez dat: místo uklidňujícího „Nic naléhavého“ první kroky (hodnotitelé: nevím, co udělat jako první)
    zacatek = not pv("rok_narozeni") and not klinicke and not D["laborator"] and not D["leky"]
    start = ('<div class="panel"><h2>Začněte ve 3 krocích</h2><ol class="start">'
             '<li><b>Napište Claudovi „začneme“ a řekněte, co chcete řešit</b> – prevenci, váhu, kondici, léky a doplňky, '
             'nebo konkrétní potíž. Po pár otázkách dostanete první radu.</li>'
             '<li><b>Přidejte první lékařskou zprávu nebo výsledky krve.</b> Stačí fotka nebo PDF a věta „tady je zpráva“.</li>'
             '<li><b>Řekněte, čím se léčí rodiče a sourozenci.</b> Zpřesní to prevenci i odhad rizik.</li></ol>'
             '<p class="small muted" style="margin:8px 0 0">Údaje jsou jen v tomto počítači. Při rozhovoru je čte Claude – '
             '<a href="jak.html">jak to funguje a kam data jdou&nbsp;→</a></p></div>') if zacatek else ""
    uvod = ('<div class="panel uvod" id="uvod" hidden><div class="ph" style="margin:0"><h2>Poprvé tady?</h2><button class="btn ghost sm" id="uvod-x">Zavřít</button></div>'
            '<p style="margin:6px 0 0">Za dvě minuty: odkud jsou údaje, jak je aplikace hodnotí a co nedělá. <a href="jak.html">Jak to funguje&nbsp;→</a></p>'
            # málo údajů (pod 3 dlaždice s daty): co říct Claudovi, ať se Přehled zaplní; web je jen k prohlížení
            + ('<p style="margin:12px 0 4px"><b>Co říct Claudovi, ať se tu objeví vaše údaje:</b></p><ul class="uvod-l">'
               '<li>„Měřím 170 cm a vážím 72 kg, pas mám 84 cm.“</li>'
               '<li>„Poslední tlak mám 125/80.“</li>'
               '<li>„Tady je zpráva od lékaře“ – a přiložte fotku nebo PDF.</li>'
               '<li>„Jak jsem na tom s prevencí?“</li></ul>'
               '<p class="small muted" style="margin:6px 0 0">Údaje zapisuje Claude v rozhovoru na počítači. Tento web (i v telefonu) slouží k prohlížení – nic se v něm nevyplňuje.</p>'
               if sum(1 for o in oblasti if o[1] != "neutral") < 3 else "")
            + f'<p class="small muted" style="margin:6px 0 0">Evido nenahrazuje lékaře, lékárníka ani jiné zdravotníky. V nouzi volejte {tel(CISLA.get("zachranka") or "112")}.</p></div>'
            '<script>(()=>{const u=document.getElementById("uvod");let v=null;try{v=localStorage.getItem("uvod_videno")}catch(x){}if(!v)u.hidden=false;'
            'document.getElementById("uvod-x").addEventListener("click",()=>{u.hidden=true;try{localStorage.setItem("uvod_videno","1")}catch(x){}'
            # fokus by po skrytí tlačítka spadl na začátek stránky – přesunout na souhrn hned pod úvodem
            'const h=document.getElementById("pr-h")||document.querySelector("main h2");if(h){h.tabIndex=-1;h.focus()}})})()</script>')
    # lákadlo na stránku Simulace: stejné pořadí jako „Začněte tady“ (zacni_tady), jen údaje, které už v datech jsou
    _m = re.match(r"(\d+)/", str(tlaky[-1].get("hodnota") or "")) if tlaky else None
    _kr = sorted([m for m in D["mereni"] if m.get("typ") == "kroky"], key=lambda m: m["datum"])
    _z = zacni_tady(ko_st == "kouri", int(_m.group(1)) if _m else None,
                    pas[-1]["hodnota"] if pas and isinstance(pas[-1].get("hodnota"), (int, float)) else None,
                    80 if pv("pohlavi") == "zena" else 94,
                    _kr[-1]["hodnota"] if _kr and isinstance(_kr[-1].get("hodnota"), (int, float)) else None,
                    cislo_z((P.get("alkohol_davek_tydne") or {}).get("hodnota")), cislo_z((P.get("sezeni_hodin_denne") or {}).get("hodnota")),
                    {"koureni": bool(_vek), "tlak": SIM_OK["tlak"], "srdce": SIM_OK["srdce"], "cukrovka": SIM_OK["cukrovka"], "kroky": SIM_OK["kroky"]})
    sim_hacek = None if tlak_akut else ("simulace.html#" + _z[0], _z[2])
    # nadpis karty = téma simulace (stejné názvy jako nadpisy na stránce Simulace – mají překlad), ne obecné „Simulace“
    sim_nazev = {"koureni": "Kouření", "srdce": "Srdce a cévy" if SIM_OK["srdce"] else "Krevní tlak", "cukrovka": "Cukrovka 2. typu",
                 "kroky": "Kroky", "sezeni": "Sezení a obrazovka", "alkohol": "Alkohol"}.get(_z[0], "Simulace")
    # simulace „z vašich dat“ jen když nějaká data jsou (měření, laboratoř, dotazníky, životní styl z profilu) – nový uživatel jinak
    sim_z_dat = bool(D["mereni"] or D["laborator"] or D["hodnoceni"] or any((P.get(k) or {}).get("hodnota") not in (None, "")
                     for k in ("koureni", "alkohol_davek_tydne", "sezeni_hodin_denne", "pohyb", "kroky_denne")))

    # „Objevujte“: při každém načtení 3 náhodné karty (jako náhodné modely na úvodní stránce výukové aplikace):
    # 1) Víte, že… – pravdivá podoba ověřeného tvrzení z her (obsah.json, zdroj s PMID) s vysvětlením; hádání je ve hře;
    # 2) pro vás – podle produktové revize: nejdřív se náhodně vybere druh (simulace 50 %, zásada z jídelníčku 35 %, novinka
    #    z výzkumu 15 %; prázdné druhy se vynechají, stejný druh dvakrát po sobě jen když jiný není), pak položka v něm.
    #    Ověřená tvrzení (rozbory z médií) sem nepatří – kryla se s kartou Pravda, nebo lež?;
    # 3) hra. Žádný nový text o zdraví – jen obsah, který už má zdroj. Tlačítko Zamíchat vybere znovu.
    def prvni_veta(t, n=130):   # ~3 řádky v úzkém sloupci; delší věta se utne u čárky / pomlčky, až pak u slova
        t = str(t or "").strip()
        m0 = re.match(r"(.+?[.!?])(\s|$)", t)
        t = m0.group(1) if m0 else t
        if len(t) <= n:
            return t
        c = max(t.rfind(", ", 0, n), t.rfind(" – ", 0, n))
        return (t[:c] if c > n * 0.5 else t[:n].rsplit(" ", 1)[0]).rstrip(" ,–") + "…"
    pro_vas = {"s": [{"k": "Simulace z vašich dat" if sim_z_dat else "Simulace", "i": ikona("spark"), "t": sim_nazev, "x": sim_hacek[1], "u": sim_hacek[0], "a": "Vyzkoušet"}] if sim_hacek else [],
               "j": [{"k": "Z vašich zásad stravy", "i": ikona("food"), "t": x.get("nazev") or "", "x": prvni_veta(x.get("proc") or x.get("text")),
                      "u": f'jidelnicek.html#{x["id"]}', "a": "Zobrazit zásadu"} for x in D["jidelnicek"] if x.get("druh") == "zasada" and x.get("nazev")],
               "n": [{"k": "Z výzkumu pro vás", "i": ikona("news"), "t": n.get("nazev") or "", "x": prvni_veta(n.get("dopad") or n.get("shrnuti")),
                      "u": f'vyzkum.html#{n["id"]}', "a": "Číst"} for n in D["novinky"] if n.get("typ") != "tvrzeni"]}
    hry_k = [{"k": "Hra", "i": ikona("game"), "t": t, "x": prvni_veta(x), "u": u, "a": "Hrát"} for u, i, t, x, _ in hry if u != "pravda.html"]
    # Pravda, nebo lež? podle témat uživatele: tvrzení mají štítky `temata` (obsah.json), témata uživatele se poznají z aktivních
    # doporučení, zvýšených rizik, novinek, aktivních diagnóz, cíle, užívaných doplňků a léků a kouření. JS pak ze 70 % vybere
    # tvrzení k jeho tématu (bez popisku – téma se nevypisuje), jinak náhodné – aby hra nebyla jen o tom, co už zná.
    TEMATA_HRY = {   # téma: slova v datech uživatele; pořadí = přednost štítku (konkrétní dřív než obecné jídlo)
        "srdce a cévy": r"lipid|cholesterol|srdce a cévy|krevní tlak|hypertenz", "cukrovka": r"cukrovk|diabet|cukr v krvi|glyk",
        "kosti a klouby": r"kost|kloub|zápěst|páteř|záda|hypermobil", "doplňky": r"doplň|doplnek", "léky": r"lék na předpis",
        "pohyb": r"pohyb|kondic|sport|posilov", "spánek": r"spán|nespav", "duševní zdraví": r"psych|stres|úzkost|depres",
        "kouření": r"kouří|kuřák", "alkohol": r"alkohol", "oči": r"\boči\b|obrazovk|zrak", "prevence": r"prevenc|očkov",
        "jídlo": r"výživ|jídel|hubnut|strav|sladidl"}
    _uziv = " ".join([*(x.get("tema") or "" for x in D["doporuceni"] if x.get("stav") == "aktivni"),
                      *(x.get("oblast") or "" for x in D["rizika"] if x.get("uroven") in ("mirne", "zvysene")),
                      *(x.get("tema") or "" for x in D["novinky"]),
                      *(f'{x.get("nazev") or ""} {x.get("laicky") or ""}' for x in D["diagnozy"] if x.get("stav") == "aktivni"),
                      str(pv("cil") or ""), "doplněk" if any(x.get("typ") == "doplnek" for x in uziva) else "",
                      "lék na předpis" if leky_rx else "", "kouří" if ko_st == "kouri" else "", "výživa" if D.get("jidelnicek") else ""]).lower()
    moje_temata = [t for t, ru in TEMATA_HRY.items() if re.search(ru, _uziv)]
    vyroky = [{**{k: v[k] for k in ("id", "t", "arg", "zdroj", "pmid", "dukaz")},
               "tm": next((t for t in moje_temata if t in v["temata"]), "")} for v in fakta_vyroky() if v["pravda"]
              # fakt o doplňku, který se s lékem uživatele tluče (pozor_leky v obsah.json: red_krve = lék na ředění krve), na Přehledu
              # vynechat – „brusinky pomáhají“ by uživateli warfarinu mohlo znít jako rada
              and not ("red_krve" in v.get("pozor_leky", []) and any(je_na_redeni(x) for x in uziva))]   # jen pravdivá podoba
    # fakta „Víte, že…“ i do hledání (stejný výběr jako na Přehledu – bez faktů, které se tlučou s lékem uživatele)
    hledani += [{"t": v["t"], "k": "Víte, že…", "u": "pravda.html", "s": v["arg"], "x": v.get("zdroj") or ""} for v in vyroky
                if os.path.isfile(os.path.join(ASSETS, "hra", "fakta.js"))]
    obj_json = json.dumps({"f": vyroky, "p": pro_vas, "h": hry_k}, ensure_ascii=False).replace("</", "<\\/")
    objevujte = (f'<section class="panel ob" aria-labelledby="ob-h"><div class="ph"><div><h2 id="ob-h" data-ik="{html.escape(ikona("verify"))}">Objevujte</h2></div>'
                 f'<button type="button" class="btn ghost sm" id="ob-mix">{ikona("spark")}Zamíchat</button></div>'
                 '<div class="ob-karty" id="ob-karty"></div><div class="ob-tecky" id="ob-tecky" aria-hidden="true"></div>'
                 '<div hidden id="ob-txt"><span>Víte, že…</span><span>Pravda</span><span>Lež</span><span>Správně!</span>'
                 '<span>Tentokrát ne.</span><span>pravda</span><span>lež</span><span>Další ve hře Pravda, nebo lež?</span><span>souhrn studií</span>'
                 '<span>odborné doporučení nebo randomizovaná studie</span><span>pozorovací studie</span><span>(otevře se v nové záložce)</span></div>'
                 f'<script type="application/json" id="ob-data">{obj_json}</script><script>{JS_OBJEVUJTE}</script>'
                 '<noscript><p class="small muted">Karty potřebují JavaScript.</p></noscript></section>') if vyroky or any(pro_vas.values()) or hry_k else ""

    # Přehled – rozvržení: souhrn „Jak na tom jste“ přes celou šířku; pod ním dvojice rovnocenných bloků
    # (Co máte udělat | Mapa těla), Objevujte (3 náhodné karty), doporučení; Co se změnilo na konci (po „Mám přečteno“ je prázdné)
    ukoly_html = ("" if zacatek and not todo else
                  f'<div class="panel pr-ukoly"><div class="ph"><h2>Co máte udělat</h2><a class="small" href="plan.html">Celý plán&nbsp;→</a></div><ul class="todo">{todo or TODO_PRAZDNE}</ul>'
                  + (f'<p class="small" style="margin:12px 0 0"><a href="navsteva.html">Otázky pro lékaře na příští návštěvu ({len(otazky)})&nbsp;→</a></p>' if otazky else "") + "</div>" + JS_HOTOVO)
    mapa_html = mapa_dlazdice(D, P)
    # „Pozor“ nad Jak na tom jste (MessageBar warning, Fluent 2): rizikové kombinace léků, hodnoty z laboratoře „proberte
    # s lékařem brzy“, kritické hodnoty a potíže po lhůtě – co se nesmí ztratit mezi dlaždicemi; každá položka s odkazem na detail
    _tucne = lambda t: (f'<b>{e(t.split(":", 1)[0])}:</b> {e(t.split(":", 1)[1].strip())}' if ":" in t else e(t))   # „Warfarin + ginkgo: …“
    pozor_pol = ([(_tucne(t), "leky.html", "Léky") for t, z, a, b in komb]
                 + [(f'<b>{e(n)} {cislo(r["hodnota"])} {e(r.get("jednotka") or "")}</b> ({datum(r.get("datum"))}): <span>hodnota, kterou laboratoř hlásí lékaři hned – '
                     'pokud o ní lékař neví, ozvěte se mu ještě dnes.</span>', "laborator.html", "Laboratoř") for n, r in _krit]
                 + [(f'<b>{e(k)} {cislo(r["hodnota"]) if isinstance(r.get("hodnota"), (int, float)) else e(str(r.get("hodnota")))} {e(r.get("jednotka") or "")}</b> '
                     f'({datum(r.get("datum"))}): <span>Berete lék na ředění krve – pokles zásob železa nebo krevního barviva může znamenat skryté krvácení. '
                     'Proberte to s lékařem brzy.</span>', f'laborator.html#{lab_kotva(k)}', "Laboratoř") for k, r in LAB_BRZY]
                 + [(f'<b>{e(p_.get("nazev"))}:</b> <span>{e(pripad_po_lhute(p_))} – čas k lékaři.</span>', f'pripady.html#{e(p_["id"])}', "Potíže")
                    for p_ in pripady_otevrene if pripad_po_lhute(p_)])
    pozor_html = ('<section class="panel pz" role="region" aria-labelledby="pz-h"><div class="pz-in"><span class="pz-ik" aria-hidden="true">!</span><div>'
                  '<h2 id="pz-h">Pozor – proberte s lékařem</h2><ul class="pz-l">'
                  + "".join(f'<li><span>{t}</span> <a href="{u}">{n}&nbsp;→</a></li>' for t, u, n in pozor_pol)
                  + '</ul><p class="small muted" style="margin:6px 0 0">Léky sami nevysazujte ani neměňte.</p></div></div></section>') if pozor_pol else ""
    # prázdný stav doporučení: „až Claude zná vaše údaje“ jen bez dat – s daty (oblasti k řešení, Pozor) by si to odporovalo
    DOP_PRAZDNE = ("Claude zatím doporučení nesepsal – řekněte mu „zhodnoť moje zdraví“. Co z vašich údajů vychází k řešení, "
                   "ukazuje Jak na tom jste a Pozor na Přehledu."
                   if any(o[1] in ("warn", "bad") for o in oblasti) or pozor_pol else
                   "Zatím žádná doporučení. Vzniknou, až Claude zná vaše údaje – řekněte mu „zhodnoť moje zdraví“.")
    obsah = (hlava("Přehled", "")
             + (start or uvod) + tlak_veta + pozor_html
             # Jak na tom jste a Objevujte vedle sebe (na úzké obrazovce pod sebou) – reference/design.md → Přehled
             + ("" if zacatek else (f'<div class="pr-top"><div class="pr-in{" s-ob" if objevujte else ""}">{kondice}{objevujte}</div></div>'))
             + (f'<div class="pr-par">{ukoly_html}{mapa_html}</div>' if ukoly_html or mapa_html else "")
             + (objevujte if zacatek else "")
             + (f'<div class="panel pr-dop"><div class="ph"><h2>Nejdůležitější doporučení</h2><a class="small" href="doporuceni.html">Všechna doporučení&nbsp;→</a></div>'
                + ("".join(rec_html(x) for x in aktivni_dop[:3]) if aktivni_dop else
                   f'<p class="muted" style="margin:0">{DOP_PRAZDNE}</p>') + '</div>')
             + zmeny)   # „Kam dál“ zrušeno – jen opakovalo menu (produktová revize)
    zapis_soubor("index.html", stranka("Přehled", obsah, "index.html"))

    # ===== doporučení (hlavní výstup skillu) =====
    s_hodn = [x for x in uziva if x.get("hodnoceni")]

    def doplnek_radek(x):   # řádek jako na stránce Léky; plusy, minusy a zdroje ve stejném okně
        h = x["hodnoceni"]
        did = "dlg-dop-" + re.sub(r"[^a-zA-Z0-9_-]", "", str(x.get("id") or id(x)))
        return (f'<div class="dn-r"><span class="dn-n"><b>{e(kratky(x))}</b>'
                f'<span class="muted small">{e(x.get("davkovani") or "dávkování neuvedeno")}</span></span>'
                f'<span class="lek-st">{chip(VERDIKT_T.get(h.get("verdikt"), h.get("verdikt")), VERDIKT.get(h.get("verdikt"), "neutral"), True)}</span>'
                f'<button type="button" class="akce-t" aria-haspopup="dialog" onclick="document.getElementById(\'{did}\').showModal()">Podrobnosti ›</button>'
                + lek_dialog(x, did) + '</div>')

    v_poradku = [o for o in oblasti if o[1] == "ok"]
    neplatne = [x for x in D["doporuceni"] if x.get("stav") != "aktivni"]
    STAV_DOP = {"splneno": "splněno", "neplati": "neplatí"}
    dopl_zvazit = [x for x in s_hodn if VERDIKT.get(x["hodnoceni"].get("verdikt")) == "warn"]
    dop_obsah = (hlava("Doporučení", 'Co doporučuji podle vašich údajů – i co je v pořádku a stačí nechat. '
                       'Doporučení lékařů jsou ve <a href="zpravy.html">zprávách</a>.')
        + (f'<div class="panel"><div class="ph"><h2>Co udělat</h2></div>{"".join(rec_html(x) for x in aktivni_dop)}</div>' if aktivni_dop else
           f'<div class="panel"><div class="ph"><h2>Co udělat</h2></div><p class="muted" style="margin:0">{DOP_PRAZDNE}</p></div>')
        # bez sepsaných doporučení aspoň oblasti, které z dat vycházejí k řešení – stránka nesmí působit, že je vše v pořádku
        + (f'<div class="panel"><div class="ph"><h2>K řešení podle vašich údajů</h2><a class="small" href="index.html">Přehled&nbsp;→</a></div>{k_rows(("bad", "warn"))}</div>'
           if not aktivni_dop and any(o[1] in ("warn", "bad") for o in oblasti) else "")
        + ('<div class="panel" id="doplnky"><div class="ph"><h2>Doplňky: ponechat, nebo zvážit?</h2></div>'
           + (('<p class="small muted" style="margin:-6px 0 4px">Rozhodnutí je vaše; můžete ho probrat s lékařem.</p>'
               f'<div class="dpl">{"".join(doplnek_radek(x) for x in dopl_zvazit)}</div>') if dopl_zvazit else "")
           + (f'<p class="small" style="margin:{"8px" if dopl_zvazit else "0"} 0 0"><span>{"Ostatní doplňky můžete nechat, jak jsou" if dopl_zvazit else "Doplňky můžete nechat, jak jsou"}</span> – '
              '<a href="leky.html">podrobnosti v Lécích a doplňcích</a>.</p>' if len(dopl_zvazit) < len(s_hodn) else "")
           + '</div>' if s_hodn else "")
        + (f'<div class="panel"><div class="ph"><h2>V pořádku – stačí nechat, jak to je</h2></div>{k_rows(("ok",))}</div>' if v_poradku else "")
        + (f'<div class="panel"><div class="ph"><h2>Probrat s lékařem</h2><a class="small" href="plan.html">Plán&nbsp;→</a></div><ul class="list">'
           + "".join(f'<li>{chip("?", "accent")}<div>{ev(x.get("nazev"))}</div></li>' for x in otazky) + "</ul></div>" if otazky else "")
        + (f'<details class="panel"><summary>Splněná a neplatná doporučení ({len(neplatne)})</summary>'
           + "".join(f'<div class="small" style="padding:8px 0;border-top:1px solid var(--line)">{chip(STAV_DOP.get(x.get("stav"), x.get("stav")), "neutral")} '
                     f'{datum(x.get("datum"))} – {ev(x.get("souhrn") or x.get("text"))}</div>' for x in neplatne)
           + "</details>" if neplatne else "")
        + ('<p class="note">Změny léků jen po dohodě s lékařem.</p>' if leky_rx else ""))   # bez léků na předpis zbytečné
    zapis_soubor("doporuceni.html", stranka("Doporučení", dop_obsah, "doporuceni.html"))
    hledani.append({"t": "Doporučení", "k": "Stránka", "u": "doporuceni.html", "s": "co dělat, doplňky – plusy a minusy, co je v pořádku",
                    "x": "doporučení doporuceni rady co dělat doplňky plusy minusy ponechat zvážit v pořádku"})

    # ===== tělo a kondice =====
    PUVOD = {"doklad": "od lékaře", "zprava": "od lékaře", "pamet": "vaše odpověď", "odhad": "odhad", "vypocet": "výpočet", "zarizeni": "z hodinek"}
    pf = lambda k: P.get(k) or {}

    def puv(p, kdy=None):
        t = PUVOD.get(p, p or "")
        return f' <span class="puv">{e(t)}{(" · " + datum(kdy)) if kdy else ""}</span>' if t else ""

    def stary(d, roku=2):
        return (DNES - jako_datum(d)).days > roku * 365

    def zdroj_kratce(zid, text, url=None):   # url = náhradní odkaz, který web už používá jinde (simulace), když zdroj v datech není
        z = zdroje.get(zid)
        if not z:
            return f'<a href="{e(url)}" target="_blank" rel="noopener">{e(text)}</a>' if url else '<span class="muted">—</span>'
        return f'<a href="zdroj-{e(zid)}.html" title="{e(z.get("nazev"))}">{e(text)}</a>'
    vysky = sorted([m for m in D["mereni"] if m.get("typ") == "vyska"], key=lambda m: m["datum"])
    tepy = sorted([m for m in D["mereni"] if m.get("typ") == "tep"], key=lambda m: m["datum"])
    vyska = pv("vyska_cm")
    hranice25 = round(25 * (vyska / 100) ** 2, 1) if isinstance(vyska, (int, float)) else None
    hranice30 = round(30 * (vyska / 100) ** 2, 1) if isinstance(vyska, (int, float)) else None
    # odhad = původ „odhad“, „cca“ v poznámce, nebo údaj z paměti bez „změřeno…“ na začátku poznámky (doma páskou = změřeno)
    _pp = (pas[-1].get("poznamka") or "") if pas else ""
    pas_cca = bool(pas) and (pas[-1].get("puvod") == "odhad" or "cca" in _pp or (pas[-1].get("puvod") == "pamet" and not _pp.lower().startswith("změřeno")))
    whtr = round(pas[-1]["hodnota"] / vyska, 2) if pas and isinstance(vyska, (int, float)) and vyska else None   # poměr pas/výška (NICE NG246)
    vyska_m = [m for m in vysky if m.get("hodnota") == vyska]   # měření s hodnotou z profilu (poslední = datum na dlaždici)
    vyska_jine = [m for m in vysky if m.get("hodnota") != vyska]
    # tabulka Hodnoty (Fluent 2 data table: běžné písmo; štítek jen u odhadu)
    def radek(udaj, hodnota, jednotka, m, pozn, cls="", odhad=False):
        h = f'{hodnota}&nbsp;{jednotka}' if hodnota else '<span class="muted">neuvedeno</span>'
        odh = odhad or (m or {}).get("puvod") == "odhad"
        kdy = (datum(m["datum"]) if m and m.get("datum") else "") + (" " + chip("odhad", "neutral") if odh and hodnota else "")
        _c = ' class="' + cls + '"' if cls else ""
        return f'<tr{_c}><th scope="row">{udaj}</th><td class="h-v">{h}</td><td class="h-kdy">{kdy}</td><td class="h-po">{pozn}</td></tr>'
    vyska_jinde = (f'jinde: {", ".join(cislo(h) + " cm (" + ", ".join(sorted(dict.fromkeys(m["datum"][:4] for m in vyska_jine if m["hodnota"] == h))) + ")" for h in dict.fromkeys(m["hodnota"] for m in vyska_jine))}' if vyska_jine else "")
    t_tiles = (
        radek("Váha", cislo(vahy[-1]["hodnota"]) if vahy else "", "kg", vahy[-1] if vahy else None,
              (("−" if delta < 0 else "+" if delta > 0 else "") + cislo(abs(delta)) + " kg od ledna") if delta is not None else "")
        + radek("Výška", cislo(vyska) if vyska else "", "cm", vyska_m[-1] if vyska_m else None, vyska_jinde)
        + radek("BMI", cislo(bmi[-1]["vysledek"]) if bmi else "", "kg/m²", bmi[-1] if bmi else None, "zdravé 18,5–24,9", "m-bmi")
        + radek("Obvod pasu", (("≈ " if pas_cca else "") + cislo(pas[-1]["hodnota"])) if pas else "", "cm", pas[-1] if pas else None,
                (f'{"≈ " if pas_cca else ""}{cislo(whtr)} výšky · cíl pod 0,5') if whtr else ("změřit páskou" if not pas else ""), "m-whtr", pas_cca)
        + radek("Krevní tlak", e(tlaky[-1]["hodnota"]) if tlaky else "", "mmHg", tlaky[-1] if tlaky else None,
                ((("tep " + cislo(tepy[-1]["hodnota"]) + "/min") if tepy and tlaky and tepy[-1]["datum"] == tlaky[-1]["datum"] else "")
                 + ((" · starší údaj – změřit") if tlaky and stary(tlaky[-1]["datum"]) else ""))))
    hranice18 = round(18.5 * (vyska / 100) ** 2, 1) if isinstance(vyska, (int, float)) else None
    hranice_bmi = ([(hranice18, f"podváha pod {cislo(hranice18)} kg (BMI 18,5)", "podv"), (hranice25, f"nadváha od {cislo(hranice25)} kg (BMI 25)", "nadv"),
                    (hranice30, f"obezita od {cislo(hranice30)} kg (BMI 30)", "obez")] if hranice25 else [])
    graf = graf_vaha([(m["datum"], m["hodnota"], m.get("puvod")) for m in vahy], hranice_bmi, DNES.year)   # jen naměřená data – plán (cíl) je na Jídelníčku
    t_graf = (f'<div class="panel" id="vaha"><div class="ph"><h2>{"Váha a pas v čase" if pas else "Váha v čase"}</h2></div>'
              + (graf.replace('<div id="vaha-graf"', '<h3 class="graf-h">Váha</h3><div id="vaha-graf"', 1) if pas else graf)

              + (f'<p class="small muted m-bmi" style="margin:8px 0 0">Při výšce {e(vyska)} cm (WHO): podváha pod {cislo(hranice18)} kg (BMI 18,5), '
               f'zdravá váha {cislo(hranice18)}–{cislo(hranice25)} kg, nadváha od {cislo(hranice25)} kg (BMI 25), obezita od {cislo(hranice30)} kg (BMI 30). '
               'Čára hranice se v grafu ukáže, až se k ní vaše váha přiblíží. BMI nerozlišuje svaly a tuk, proto se hodnotí spolu s obvodem pasu.</p>' if hranice25 else '') + '{T_PAS_GRAF}</div>')
    # měřítko postavy: BMI / poměr pas–výška / obojí (NICE NG246: u BMI pod 35 obojí) – volba v tomto prohlížeči
    pasy = sorted(pas or [], key=lambda m: m["datum"])
    t_pas = ""
    if isinstance(vyska, (int, float)) and vyska:
        p5, p6, p4 = round(0.5 * vyska, 1), round(0.6 * vyska, 1), round(0.4 * vyska, 1)
        graf_pas = svg_graf([(jako_datum(m["datum"]), m["hodnota"], ("O" if m.get("puvod") == "odhad" else "") + ("M" if len(m["datum"]) == 7 else "")) for m in pasy], "cm", (p4, p5), obdobi=True, text=f"zdravý pas {cislo(p4)}–{cislo(p5)} cm")
        t_pas = (f'<div class="panel m-whtr"><div class="ph"><h2>Poměr pas/výška</h2></div>'
                 + (f'<p class="small" style="margin:0 0 6px">Teď {"≈ " if pas_cca else ""}<b>{cislo(whtr)}</b> ({"≈ " if pas_cca else ""}{cislo(pasy[-1]["hodnota"])} cm : {cislo(vyska)} cm)'
                    f'{" – odhad, změřte páskou" if pas_cca else ""}</p>' + whtr_skala(whtr, pas_cca) if whtr else "")
                 + f'<p class="small muted" style="margin:8px 0 0">Při výšce {e(vyska)} cm: zdravý pas pod {cislo(p5)} cm, '
                   f'zvýšené riziko {cislo(p5)}–{cislo(p6)} cm, vysoké od {cislo(p6)} cm ({zdroj_kratce("nice_ng246_2025", "NICE")}).'
                 + (f' Hodnocení na Přehledu u mužů používá pevnou hranici ESC 94 cm (od 102 cm vysoké riziko); poměr pas/výška bere ohled na výšku, proto vám vychází {"přísnější" if p5 < 94 else "mírnější"} hranice. Obojí je doložené.'
                    if pv("pohlavi") == "muz" and abs(p5 - 94) >= 1 else "") + '</p></div>')
        if graf_pas and len(pasy) >= 2:
            t_graf = t_graf.replace("{T_PAS_GRAF}", '<h3 class="graf-h">Obvod pasu</h3>' + graf_pas)
        elif len(pasy) == 1:
            t_graf = t_graf.replace("{T_PAS_GRAF}", '<h3 class="graf-h">Obvod pasu</h3><p class="muted small" style="margin:0">Graf potřebuje aspoň '
                                    '2 měření pasu – zatím je jedno. Změřte znovu za pár týdnů; víte-li, jaký byl pas dřív, Claude ho zapíše jako odhad.</p>')
    t_meritko = ('<div class="panel"><div class="ph"><h2>Jak se hodnotí postava</h2></div>'
                 f'<p class="small" style="margin:0 0 8px">Používají se dvě měřítka. Doporučený postup NICE radí hodnotit <b>obě spolu</b> '
                 f'(u BMI pod 35) – každé ukáže něco jiného ({zdroj_kratce("nice_ng246_2025", "NICE")}).</p><ul class="list small">'
                 f'<li><div><b>BMI</b> (váha a výška) – jednoduché a používané všude. Nerozlišuje ale svaly a tuk ani to, kde tuk je '
                 f'({zdroj_kratce("who_obezita_fakta_2026", "WHO")}).</div></li>'
                 f'<li><div><b>Poměr pas/výška</b> – obvod pasu dělený výškou; ukazuje tuk na břiše, který s rizikem souvisí nejvíc. '
                 f'Funguje i u svalnatých lidí a riziko odhalí o něco lépe než BMI ({zdroj_kratce("ashwell_whtr_2012", "31 studií")}); '
                 f'potřebuje změřit pas páskou.</div></li></ul>'
                 + '<details class="jak-pas"><summary class="small">Jak změřit pas</summary><ol class="small">'
                   '<li>Stůjte rovně, břicho volně, bez oblečení v pase.</li>'
                   '<li>Najděte spodní žebro a horní okraj kyčelní kosti (na boku).</li>'
                   '<li>Krejčovský metr dejte do poloviny mezi ně – u většiny lidí zhruba v úrovni pupku – vodorovně kolem těla.</li>'
                   '<li>Metr přiložte, ale neutahujte; měřte po normálním výdechu.</li>'
                   f'<li>Měřte pokaždé stejně – pak jdou výsledky porovnat. ({zdroj_kratce("nice_ng246_2025", "NICE")})</li></ol></details></div>')
    # životní styl vs. cíl – (id, oblast, odpověď, původ, zjištěno, cíl, zdroj, (stav, text))
    pohyb_txt = str(pf("pohyb").get("hodnota") or "")
    sila_neuv = not pohyb_txt or "silový trénink neuveden" in pohyb_txt
    bmi_v = bmi[-1]["vysledek"] if bmi else None
    pas_v = pas[-1]["hodnota"] if pas else None
    # síla nohou a pády (reference/kosti.md): test 5× vstát ze židle (EWGSOP2) od 60 let nebo když je změřený;
    # pády za posledních 12 měsíců (profil pady_12m, World Guidelines for Falls Prevention 2022) od 65 let
    vek_t = DNES.year - int(pv("rok_narozeni")) if pv("rok_narozeni") else None
    zidle = sorted([m for m in D["mereni"] if m.get("typ") == "vstavani_zidle"], key=lambda m: m["datum"])
    radky_kosti = []
    # Testy kondice (reference/kosti.md → Testy kondice): ukazatele, ne cíle léčby – „znát své tělo“. Každý test se ukáže
    # od věku, pro který je ověřený, nebo když je změřený: židle od 60 (EWGSOP2), stoj na jedné noze od 50 (Araujo 2022,
    # 51–75 let), stisk od 35 (PURE 35–70 let; měří se siloměrem u lékaře / fyzioterapeuta)
    mer = lambda typ: sorted([m for m in D["mereni"] if m.get("typ") == typ], key=lambda m: m["datum"])
    stoj, stisk = mer("stoj_jedna_noha"), mer("stisk")
    pohl_t = pv("pohlavi")
    testy_k = []   # (id, název, jak, výsledek, měření, hranice, zdroj, (stav, text))
    pod_v = lambda n: bool(vek_t) and vek_t < n   # pod věkem, pro který je test ověřený → bez hodnocení, jen výchozí bod
    if True:
        zs = zidle[-1]["hodnota"] if zidle else None
        testy_k.append(("sila", "Síla nohou – 5× vstát ze židle",
                        "Sedněte si na židli bez opěrek, ruce zkřížené na hrudi. Změřte, za kolik sekund 5× vstanete a zase sednete. Ať u vás někdo stojí.",
                        f"{cislo(zs)} s" if zs is not None else None, zidle[-1] if zidle else None,
                        "do 15 s; déle znamená nízkou sílu nohou", zdroj_kratce("ewgsop2_2019", "EWGSOP2 2019"),
                        ("neutral", "výchozí bod") if pod_v(60) else (("ok", "v normě") if zs <= 15 else ("warn", "nízká síla – probrat s lékařem")) if zs is not None else ("neutral", "změřit")))
    if True:
        ss = stoj[-1]["hodnota"] if stoj else None
        testy_k.append(("rovnovaha", "Rovnováha – stoj na jedné noze",
                        "Stůjte na jedné noze, druhou nohu opřete o lýtko stojící nohy, ruce podél těla, dívejte se před sebe. "
                        "Vydržíte 10 sekund? Máte 3 pokusy. Stůjte u zdi nebo židle, ať se můžete chytit.",
                        f"{cislo(ss)} s" if ss is not None else None, stoj[-1] if stoj else None,
                        "aspoň 10 s; kdo ve věku 51–75 let nevydrží, mívá v dalších letech horší zdraví (souvislost, ne příčina) – rovnováha se dá natrénovat",
                        zdroj_kratce("araujo_stoj_2022", "Araujo 2022"),
                        ("neutral", "výchozí bod") if pod_v(50) else (("ok", "zvládnuto") if ss >= 10 else ("warn", "pod 10 s – trénovat rovnováhu")) if ss is not None else ("neutral", "vyzkoušet")))
    if True:
        sk = stisk[-1]["hodnota"] if stisk else None
        hr = 27 if pohl_t == "muz" else 16 if pohl_t == "zena" else None
        testy_k.append(("stisk", "Síla stisku ruky",
                        "Měří se siloměrem (dynamometrem) – zeptejte se praktika nebo fyzioterapeuta. Bez siloměru přeskočte.",
                        f"{cislo(sk)} kg" if sk is not None else None, stisk[-1] if stisk else None,
                        (f"nízká síla pod {hr} kg; " if hr else "nízká síla pod 27 kg (muži) / 16 kg (ženy); ")
                        + "slabší stisk souvisí s horším zdravím (souvislost, ne příčina) – posilováním se dá zlepšit",
                        zdroj_kratce("ewgsop2_2019", "EWGSOP2") + " · " + zdroj_kratce("leong_stisk_2015", "PURE 2015"),
                        ("neutral", "výchozí bod") if pod_v(35) else ((("ok", "v normě") if sk >= hr else ("warn", "nízká síla – probrat s lékařem")) if hr else ("neutral", "zapsáno"))
                        if sk is not None else ("neutral", "jen se siloměrem")))
    VEK_T = {"sila": 60, "rovnovaha": 50, "stisk": 35}   # od kolika let je test ověřený (hranice platí)
    def test_li(i, n, jak, v, m, hra, zd, s, st):
        return (f'<li id="{i}"><span class="ikst {s}" aria-hidden="true">{IK[s]}</span><div><b>{e(n)}</b> <span class="muted small">· od {VEK_T[i]} let</span>'
                + (f' – <span class="num">{e(v)}</span>{puv(m.get("puvod"), m.get("datum"))}' if v else "")
                + f'<div class="small">{e(jak)}</div><div class="small muted"><span>Hranice: {e(hra)}</span> ({zd}) · <span>{e(st)}</span></div></div></li>')
    ted_t = [x for x in testy_k if x[3] is not None or not pod_v(VEK_T[x[0]])]
    pozdeji_t = [x for x in testy_k if x not in ted_t]
    t_testy = ('<div class="panel" id="testy-kondice"><div class="ph"><h2>Testy kondice</h2></div>'
               '<p class="small muted" style="margin:0 0 8px">Jednoduché testy, které podle studií souvisejí s tím, jak dlouho a ve zdraví žijeme. '
               'Nejsou diagnóza – ukazují, kde trénovat. Výsledek řekněte Claudovi, zapíše ho a ukáže vývoj.</p>'
               + (f'<ul class="list">{"".join(test_li(i, n, jak, v, m, hra, zd, s, st) for i, n, jak, v, m, hra, zd, (s, st) in ted_t)}</ul>' if ted_t else "")
               + ('<p class="small" style="margin:8px 0">Pro váš věk je nejlepším ukazatelem <b>kondice</b> (jak dobře zvládáte vytrvalostní zátěž) – '
                  'u dospělých souvisí s menším rizikem nemocí srdce a s delším zdravým životem (<a href="https://pubmed.ncbi.nlm.nih.gov/19454641/" target="_blank" rel="noopener">Kodama 2009</a>).' + (' <a href="simulace.html#kondice">Vyzkoušejte simulaci Kondice&nbsp;→</a>' if SIM_OK["kondice"] else "") + '</p>' if not ted_t else "")
               + (f'<details class="pozdeji"><summary class="small">Později: {len(pozdeji_t)} {tvar(len(pozdeji_t), "test", "testy", "testů")} pro starší věk</summary>'
                  '<p class="small muted" style="margin:6px 0">Tyto testy studie ověřily u starších lidí; pro mladší hranice neexistují. '
                  'Výsledek si ale můžete zapsat jako výchozí bod a později porovnat.</p>'
                  f'<ul class="list">{"".join(test_li(i, n, jak, v, m, hra, zd, s, st) for i, n, jak, v, m, hra, zd, (s, st) in pozdeji_t)}</ul></details>' if pozdeji_t else "")
               + '</div>')
    if vek_t and vek_t >= 65:
        pd = pf("pady_12m")
        n_p = pd.get("hodnota")
        # pád zapsaný v diagnózách (např. „zlomenina předloktí po pádu“) – nesmí zůstat „neuvedeno“
        pad_dg = max((x for x in D["diagnozy"] if re.search(r"\bpád|\bupad|\bspad|\bfall\b|\bsturz", str(x.get("nazev") or ""), re.I)), key=lambda x: str(x.get("od") or ""), default=None)
        pad_txt = f'v diagnózách: {dg_nazev(pad_dg)}' + (f' ({str(pad_dg["od"])[:4]})' if pad_dg and pad_dg.get("od") else "") if pad_dg else ""
        radky_kosti.append(("pady", "Pády", (f"{n_p}× za poslední rok" if n_p else "žádný za poslední rok") if n_p is not None else pad_txt or "neuvedeno",
                            pd.get("puvod") if n_p is not None else None, pd.get("zjisteno") if n_p is not None else None,
                            "pád za poslední rok, nejistota při chůzi nebo strach z pádu → probrat s lékařem",
                            zdroj_kratce("pady_wgfp_2022", "WGFP 2022"),
                            (("warn", "probrat s lékařem") if n_p else ("ok", "bez pádu")) if n_p is not None
                            else ("warn", "pád v minulosti – probrat s lékařem") if pad_dg else ("neutral", "doplnit")))
    # Jak se chránit před pádem: od 65 let a jen když pád / nejistota / slabý test naznačuje riziko (WGFP 2022, STOPPFall; reference/kosti.md)
    pady_riziko = vek_t and vek_t >= 65 and (any(r[0] == "pady" and r[7][0] == "warn" for r in radky_kosti)
                                             or any(m["hodnota"] < 10 for m in mer("stoj_jedna_noha")[-1:])
                                             or any(m["hodnota"] > 15 for m in zidle[-1:]))
    na_red = any(je_na_redeni(x) for x in D["leky"] if x.get("stav") in ("uziva", "obcas"))
    t_pady = (f'<div class="panel" id="jak-nepadat"><div class="ph"><h2>Jak se chránit před pádem</h2></div>'
              '<ul class="list small">'
              f'<li><div><b>Cvičte rovnováhu a sílu aspoň 3× týdně, nejméně 12 týdnů.</b> <span>Nejlépe ověřená ochrana před pády; '
              f'vhodné cviky ukáže fyzioterapeut, pomáhá i tai-chi.</span> ({zdroj_kratce("pady_wgfp_2022", "WGFP 2022")})</div></li>'
              f'<li><div><b>Nechte lékaře projít léky.</b> <span>Některé léky na spaní, uklidnění, náladu nebo bolest zvyšují riziko pádu – '
              f'nikdy je ale nevysazujte sami.</span> ({zdroj_kratce("stoppfall_2021", "STOPPFall")})</div></li>'
              '<li><div><b>Řekněte lékaři o každém pádu</b> <span>i o tom, že se při chůzi cítíte nejistě nebo se pádu bojíte – lékař riziko vyšetří.</span></div></li>'
              + (f'<li><div><b>Berete lék na ředění krve:</b> <span>po úderu do hlavy jděte ještě týž den k lékaři nebo na pohotovost, '
                 f'i když se cítíte dobře.</span> ({zdroj_kratce("nice_ng232_2023", "NICE NG232")})</div></li>' if na_red else "")
              + '</ul></div>') if pady_riziko else ""
    _alk = cislo_z(pf("alkohol_davek_tydne").get("hodnota"))   # jednotka: standardní dávky (10 g alkoholu) týdně
    alk_txt = ((f'{cislo(_alk)} {"dávka" if _alk == 1 else "dávky" if 2 <= _alk <= 4 and _alk == int(_alk) else "dávek"} týdně' if _alk is not None
                else str(pf("alkohol_davek_tydne").get("hodnota"))) if pf("alkohol_davek_tydne").get("hodnota") not in (None, "") else "neuvedeno")
    radky = [
        ("pohyb", "Pohyb", pohyb_txt or "neuvedeno", pf("pohyb").get("puvod"), pf("pohyb").get("zjisteno"),
         "150–300 min týdně středně intenzivního pohybu (nebo 75–150 min intenzivního)", zdroj_kratce("who_pohyb_2020", "WHO 2020", WHO_POHYB_2020),
         ("warn", "pod cílem") if pohyb_dop else ("neutral", "neověřeno")),
        ("posilovani", "Posilování", "neuvedeno" if sila_neuv else "viz Pohyb", None, None,
         "aspoň 2 dny v týdnu posilovat hlavní svalové skupiny", zdroj_kratce("who_pohyb_2020", "WHO 2020", WHO_POHYB_2020), ("neutral", "doplnit")),
        *radky_kosti,
        ("sezeni", "Sezení", f'{pf("sezeni_hodin_denne").get("hodnota") or "neuvedeno"} h denně' if pf("sezeni_hodin_denne").get("hodnota") else "neuvedeno",
         pf("sezeni_hodin_denne").get("puvod"), pf("sezeni_hodin_denne").get("zjisteno"),
         "méně sezení je přínosné (přesnou hranici WHO neuvádí)", zdroj_kratce("who_pohyb_2020", "WHO 2020", WHO_POHYB_2020), ("neutral", "bez hranice")),
        ("bmi", "BMI", cislo(bmi_v) if bmi_v is not None else "neuvedeno", "vypocet" if bmi else None, bmi[-1]["datum"] if bmi else None,
         "18,5–24,9 (pod 18,5 podváha, od 25 nadváha, od 30 obezita)", " · ".join(x for x in (zdroj_kratce("who_obezita_fakta_2026", "WHO"), zdroj_kratce("nice_ng246_2025", "NICE")) if "muted" not in x) or '<span class="muted">—</span>',
         stav_bmi(bmi_v)),
        ("whtr", "Pas / výška", (("≈ " if pas_cca else "") + cislo(whtr) + f' ({cislo(pas_v)} cm : {cislo(vyska)} cm)') if whtr else "neuvedeno", "vypocet" if whtr else None, pas[-1]["datum"] if pas else None,
         "pod 0,5 – pas menší než polovina výšky (0,5–0,59 zvýšené riziko, od 0,6 vysoké)", zdroj_kratce("nice_ng246_2025", "NICE 2025"),
         ((("ok", "v cíli") if whtr < 0.5 else ("warn", "zvýšené riziko") if whtr < 0.6 else ("bad", "vysoké riziko")) if not (pas_cca and 0.47 <= whtr < 0.53) else ("neutral", "těsně u hranice – změřit páskou")) if whtr else ("neutral", "změřit pas")),
        ("pas", "Obvod pasu", (("≈ " if pas_cca else "") + f"{cislo(pas_v)} cm") if pas_v is not None else "neuvedeno", pas[-1].get("puvod") if pas else None, pas[-1]["datum"] if pas else None,
         *(("muži pod 94 cm (od 102 cm vysoké riziko)", zdroj_kratce("esc_prevence_2021", "ESC 2021"), stav_pasu(pas_v, pohl, vyska)[:2])
           if pohl == "muz" else   # hranice pro ženy zatím neověřené – hodnotí se poměr pas/výška (NICE, platí pro obě pohlaví)
           ("hodnotí se poměr pas/výška (řádek výš)", '<span class="muted">—</span>', ("neutral", "viz Pas / výška") if pas_v is not None else ("neutral", "změřit")))),
        ("tlak", "Krevní tlak", f'{tlaky[-1]["hodnota"]} mmHg' if tlaky else "neuvedeno", tlaky[-1].get("puvod") if tlaky else None, tlaky[-1]["datum"] if tlaky else None,
         "pod 120/70; při léčbě cíl určí lékař",
         '<a href="https://pubmed.ncbi.nlm.nih.gov/39210715/" target="_blank" rel="noopener">ESC 2024</a>',
         ("neutral", "změřit") if not tlaky else ("neutral", "starší údaj – změřit") if tlak_stary
         else (tlak_k[0], tlak_k[1]) if tlak_k else ("neutral", "nejde vyhodnotit")),
        ("spanek", "Spánek", pf("spanek").get("hodnota") or "neuvedeno", pf("spanek").get("puvod"), pf("spanek").get("zjisteno"),
         "ověřený zdroj zatím nemáme", '<span class="muted">—</span>', ("neutral", "bez hodnocení")),
        ("spanek_pravidelnost", "Pravidelnost spánku", pf("spanek_pravidelnost").get("hodnota") or "neuvedeno", pf("spanek_pravidelnost").get("puvod"), pf("spanek_pravidelnost").get("zjisteno"),
         "usínat a vstávat každý den ve stejnou dobu, i o víkendu (lidé s pravidelným spánkem byli ve studiích zdravější než ti s nepravidelným, víc než podle délky spánku; přesnou hranici studie neuvádí)",
         zdroj_kratce("windred_spanek_2024", "Windred 2024"), ("neutral", "bez hranice") if pf("spanek_pravidelnost").get("hodnota") else ("neutral", "doplnit")),
        ("strava", "Strava", pf("strava").get("hodnota") or "neuvedeno", pf("strava").get("puvod"), pf("strava").get("zjisteno"),
         "ověřený zdroj zatím nemáme", '<span class="muted">—</span>', ("neutral", "bez hodnocení")),
        ("alkohol", "Alkohol", alk_txt, pf("alkohol_davek_tydne").get("puvod"), pf("alkohol_davek_tydne").get("zjisteno"),
         "čím méně, tím lépe – bezpečné množství neexistuje; nejnižší riziko úmrtí měli lidé s nejvýš 100 g (10 dávkami) týdně",
         f'<a href="{ALKOHOL_WHO}" target="_blank" rel="noopener">WHO 2023</a> · <a href="https://pubmed.ncbi.nlm.nih.gov/{ALKOHOL_ZDROJE[0]}/" target="_blank" rel="noopener">Wood 2018</a>',
         ("neutral", "bez hranice") if pf("alkohol_davek_tydne").get("hodnota") is not None else ("neutral", "doplnit")),
        ("koureni", "Kouření", pf("koureni").get("hodnota") or "neuvedeno", pf("koureni").get("puvod"), pf("koureni").get("zjisteno"),
         "nekouřit", '<span class="muted">—</span>',
         {"nekouri": ("ok", "v cíli"), "byvaly": ("ok", "v cíli"), "kouri": ("bad", "kouříte")}.get(ko_st, ("neutral", "neuvedeno"))),
    ]
    t_styl = ('<div class="panel"><h2>Životní styl a cíle</h2><p class="small muted" style="margin:0 0 8px">Vaše odpovědi z rozhovoru a měření proti cílům z doporučených postupů. '
              'Kde ověřený zdroj chybí, hodnocení neuvádíme.</p><div class="tw"><table class="styl stk"><thead><tr><th>Oblast</th><th>Vaše údaje</th><th>Cíl</th><th>Zdroj</th><th>Stav</th></tr></thead><tbody>'
              + "".join(f'<tr id="{i}"{" class=m-bmi" if i == "bmi" else " class=m-whtr" if i in ("whtr", "pas") else ""}><td><b>{e(n)}</b></td><td data-l="Vaše údaje">{ev(odp)}{puv(p, z) if p else ""}</td><td data-l="Cíl">{e(cil)}</td><td data-l="Zdroj">{zd}</td>'
                        f'<td data-l="Stav"><span class="st"><span class="ikst {s}" aria-hidden="true">{IK[s]}</span>{e(st)}</span></td></tr>'
                        for i, n, odp, p, z, cil, zd, (s, st) in radky)
              + "</tbody></table></div></div>")
    dop_telo = [x for x in aktivni_dop if x.get("tema") in ("pohyb", "hmotnost", "spánek", "spanek")
                or any("pohyb" in z for z in (x.get("zdroje") or []))]   # např. příspěvek pojišťovny na pohyb
    uvaha_sezeni = (f'<div class="rec uvaha"><h3>Sezení {chip("Úvaha AI", "neutral")}</h3>'
                    '<p>Při práci vsedě vstát a projít se zhruba jednou za hodinu. WHO doporučuje sezení omezovat, konkrétní interval ale neuvádí.</p>'
                    '<span class="verify">Úvaha AI – ověřte u lékaře.</span></div>')
    t_dop = (f'<div class="panel"><div class="ph"><h2>Co pro lepší kondici</h2></div>'
             + "".join(rec_html(x) for x in dop_telo) + uvaha_sezeni + "</div>")
    chybi_t = []
    if sila_neuv:
        chybi_t.append("Posilování – kolikrát týdně a jak dlouho?")
    if vek_t and vek_t >= 60 and not zidle:
        chybi_t.append("Síla nohou a rovnováha – vyzkoušejte testy kondice níže a výsledek řekněte Claudovi.")
    if any(r[0] == "pady" for r in radky_kosti) and pf("pady_12m").get("hodnota") is None:
        chybi_t.append("Pády – upadli jste za poslední rok? Cítíte se při chůzi nejistě, nebo se pádu bojíte?")
    for k, n in (("sezeni_hodin_denne", "Sezení"), ("spanek", "Spánek"), ("strava", "Strava")):
        pozn = pf(k).get("poznamka") or ""
        if "neuveden" in pozn:
            chybi_t.append(f"{n}: {pozn}")
    if tlak_stary:
        chybi_t.append(f'Krevní tlak – poslední měření {datum(tlaky[-1]["datum"]) if tlaky else "chybí"}, změřit (třeba při preventivce nebo darování krve).')
    if pas and len(pas) == 1 and not pas_cca:
        chybi_t.append("Obvod pasu – zatím jedno měření; vývoj ukáže až druhé. Změřte znovu za pár týdnů, nebo řekněte, jaký byl pas dřív (zapíše se jako odhad).")
    if not pas or pas_cca:
        chybi_t.append(("Obvod pasu změřit páskou (teď odhad z paměti)" if pas else "Obvod pasu – zatím neměřeno; změřte páskou")
                       + ": v polovině mezi spodním žebrem a vrcholem kyčle (těsně nad pupkem), po přirozeném výdechu (NICE).")
    t_chybi = ('<div class="panel"><h2>Co chybí</h2><p class="small muted" style="margin:0 0 8px">Doplnit v rozhovoru – zpřesní hodnocení i doporučení.</p><ul class="list">'
               + ("".join(f'<li><span class="ikst neutral" aria-hidden="true">?</span><div>{ev(t)}</div></li>' for t in chybi_t) or "<li class=muted>Nic nechybí – údaje pro hodnocení máte doplněné.</li>") + "</ul></div>")
    t_psyche = ('<p class="small muted" style="margin:0">Psychická pohoda ke zdraví patří. <a href="psychika.html">Krátký dotazník WHO-5 si můžete vyplnit pro sebe&nbsp;→</a> '
                + (f'V krizi volejte {krize_veta()}.' if CISLA.get("krize") else f'V krizi volejte {tel(CISLA["zachranka"])}; krizovou {krize_veta()}.') + '</p>')
    # legenda štítků původu patří pod tabulku, kde štítky jsou (Životní styl), ne do hlavičky stránky
    leg = (f'<span class="leg" style="margin-top:12px">Odkud údaj je: <span class="puv">od lékaře</span> = zpráva nebo doklad · '
           f'<span class="puv">vaše odpověď</span> = z rozhovoru · <span class="puv">odhad</span> = dopočet · <span class="puv">výpočet</span> = z jiných údajů</span>')
    t_graf = t_graf.replace("{T_PAS_GRAF}", "")
    # krevní tlak v čase: horní a dolní zvlášť (jako Váha a pas), pásmo = nezvýšený tlak pod 120/70 (ESC 2024, tlak_kat)
    _tl = [(m, re.match(r"\s*(\d{2,3})\s*/\s*(\d{2,3})", str(m.get("hodnota") or ""))) for m in tlaky]
    _tl = [(jako_datum(m["datum"] + ("-15" if len(m["datum"]) == 7 else "")), int(x.group(1)), int(x.group(2)),
            ("O" if m.get("puvod") == "odhad" else "") + ("M" if len(m["datum"]) == 7 else "")) for m, x in _tl if x and len(str(m.get("datum") or "")) >= 7]
    t_tlak = (f'<div class="panel" id="tlak-graf"><div class="ph"><h2>Krevní tlak v čase</h2></div>'
              '<h3 class="graf-h">Horní (systolický)</h3>' + svg_graf([(d, h, p_) for d, h, _, p_ in _tl], "mmHg", (None, 120), obdobi=True, text="nezvýšený pod 120")
              + '<h3 class="graf-h">Dolní (diastolický)</h3>' + svg_graf([(d, l, p_) for d, _, l, p_ in _tl], "mmHg", (None, 70), obdobi=True, text="nezvýšený pod 70")
              + '<p class="small muted" style="margin:8px 0 0">Nezvýšený tlak je pod 120/70, zvýšený 120–139/70–89, vysoký od 140/90 '
                '(<a href="https://pubmed.ncbi.nlm.nih.gov/39210715/" target="_blank" rel="noopener">ESC 2024</a>). Jedno měření nerozhoduje – záleží na průměru víc měření.</p></div>'
              ) if len(_tl) >= 2 else ""
    t_sim = " · ".join(f'<a href="simulace.html#{k}">{n}</a>' for k, n in (("tlak", "Krevní tlak"), ("srdce", "Srdce a cévy"), ("kroky", "Kroky"),
                                                                          ("kondice", "Kondice"), ("sezeni", "Sezení")) if SIM_OK[k])
    t_sim = f'<p class="small sim-odk" style="margin:12px 0 0"><span>Co by se změnilo? Vyzkoušejte v simulaci:</span> {t_sim}</p>' if t_sim and not tlak_akut else ""
    t_hodnoty = (f'<div class="panel"><div class="tw"><table class="hodnoty"><thead><tr><th>Údaj</th><th>Hodnota</th>'
                 f'<th>Datum</th><th>Poznámka</th></tr></thead><tbody>{t_tiles}</tbody></table></div>{t_sim}</div>' + t_meritko + t_graf + t_tlak + t_pas)
    # záložky (Fluent 2 TabList, stejné chování jako Simulace): hash = id záložky nebo id prvku uvnitř (#testy-kondice);
    # tečka u záložky = je tam něco k řešení; tisk a stránka bez JS ukážou všechny panely
    _tk_pozor = bool(t_pady) or ' bad' in t_testy
    zal = [("hodnoty", "Hodnoty", t_hodnoty, False), ("styl", "Životní styl", t_styl[:-len("</div>")] + leg + "</div>" + panel_aktivita(AKT) + t_dop, False),
           ("kondice", "Kondice a pády", t_testy + t_pady, _tk_pozor),
           ("chybi", "Co chybí" + (f' <span class="tab-n">{len(chybi_t)}</span>' if chybi_t else ""), t_chybi, False)]
    telo_tabs = zalozky_stranky(zal)
    zapis_soubor("telo.html", stranka("Tělo a kondice", hlava("Tělo a kondice") + tlak_veta + telo_tabs + t_psyche, "telo.html"))
    hledani.append({"t": "Tělo a kondice", "k": "Stránka", "u": "telo.html", "s": "váha, BMI, obvod pasu, tlak, pohyb, spánek",
                    "x": "tělo kondice váha vaha bmi výška pas tlak pohyb sport posilování sezení spánek strava alkohol kouření testy kondice rovnováha stisk židle pády"})

    # ===== psychická pohoda (WHO-5) – výsledky jen při výslovném souhlasu (profil web_psychika) =====
    WHO5 = ["Byl/a jsem veselý/á a v dobré náladě", "Byl/a jsem klidný/á a uvolněný/á", "Byl/a jsem aktivní a plný/á elánu",
            "Probouzel/a jsem se osvěžený/á a odpočinutý/á", "Můj každodenní život byl naplněn věcmi, které mne zajímají"]
    _pw = str(pv("pohlavi") or "").lower()   # rod je známý z profilu – jedna varianta místo „Byl/a … veselý/á“
    if _pw in ("muz", "zena"):
        WHO5 = [re.sub(r"(\w+)/(\w+)", lambda m: m.group(1) if _pw == "muz" else (m.group(1) + m.group(2) if m.group(2) == "a" and m.group(1).endswith("l") else m.group(1)[:-1] + m.group(2)), t) for t in WHO5]
    STUPNE = ["celou dobu", "většinu doby", "více než polovinu doby", "méně než polovinu doby", "občas", "nikdy"]
    KRATCE = ["celou dobu", "většinu doby", "víc než polovinu", "méně než polovinu", "občas", "nikdy"]
    test = ('<form class="panel who5" id="who5"><h2>Dotazník WHO‑5 – vyplňte pro sebe</h2>'
            '<p class="small muted" style="margin:0 0 10px">U každého tvrzení vyberte, jak často to platilo <b>v posledních dvou týdnech</b>. '
            'Vyšší číslo = lepší pohoda. Výsledek se spočítá jen v tomto prohlížeči; uložit ho můžete do tohoto zařízení a do Evida ho přenesete '
            'tlačítkem „Zkopírovat pro Claude“.</p>'
            + "".join(f'<fieldset><legend>{i + 1}. {e(t)}</legend><div class="w5opt">'
                      + "".join(f'<label><input type="radio" name="q{i}" value="{5 - j}" aria-label="{5 - j} – {e(STUPNE[j])}"><b>{5 - j}</b><span>{e(k)}</span></label>'
                                for j, k in enumerate(KRATCE))
                      + "</div></fieldset>" for i, t in enumerate(WHO5))
            + '<div id="w5out" class="w5out" aria-live="polite"></div></form>'
            '<div class="panel" id="w5ulozene" hidden><h2>Uloženo v tomto zařízení</h2>'
            '<p class="small muted" style="margin:0 0 8px">Zatím jen v tomto prohlížeči. Do Evida se dostane, až výsledek zkopírujete a vložíte Claudovi.</p>'
            '<ul class="list" id="w5seznam"></ul></div>'
            r"""<script>(()=>{const f=document.getElementById("who5"),o=document.getElementById("w5out"),P=document.getElementById("w5ulozene"),L=document.getElementById("w5seznam");
const K="who5";const nacti=()=>{try{return JSON.parse(localStorage.getItem(K))||[]}catch(x){return[]}};const uloz=a=>{try{localStorage.setItem(K,JSON.stringify(a))}catch(x){}};
const dnes=()=>{const t=new Date(),z=n=>String(n).padStart(2,"0");return t.getFullYear()+"-"+z(t.getMonth()+1)+"-"+z(t.getDate())};
const dat=d=>{const p=d.split("-");return evDat(p[0],p[1],p[2])};const txt=r=>"WHO-5 "+r.d+": "+r.v.join(", ")+" ("+r.v.reduce((a,b)=>a+b,0)+"/25)";
const kopiruj=(t,btn)=>{const ok=()=>{btn.textContent="Zkopírováno – vložte Claudovi"};if(navigator.clipboard&&window.isSecureContext)navigator.clipboard.writeText(t).then(ok,()=>prompt("Zkopírujte:",t));else prompt("Zkopírujte:",t)};
const kresli=()=>{const a=nacti();P.hidden=!a.length;L.innerHTML="";a.slice().reverse().forEach((r,i)=>{const h=r.v.reduce((x,y)=>x+y,0),li=document.createElement("li");
li.innerHTML=`<div class="when"><b>${dat(r.d)}</b></div><div>${h} z 25 · ${h*4} %<div class="w5akce"><button type="button" class="btn ghost sm" data-k>Zkopírovat pro Claude</button><button type="button" class="btn ghost sm" data-s>Smazat</button></div></div>`;
li.querySelector("[data-k]").onclick=e=>kopiruj(txt(r),e.target);li.querySelector("[data-s]").onclick=()=>{const b=nacti();b.splice(b.length-1-i,1);uloz(b);kresli()};L.appendChild(li)})};
f.addEventListener("change",()=>{const v=[0,1,2,3,4].map(i=>{const r=f.querySelector(`input[name=q${i}]:checked`);return r?+r.value:null});
if(v.includes(null)){o.textContent="Odpovězeno "+v.filter(x=>x!==null).length+" z 5.";return}
const h=v.reduce((a,b)=>a+b,0),p=h*4,nizko=v.some(x=>x<=1);
o.innerHTML=`<p><b>Hrubé skóre ${h} z 25 · ${p} %</b></p>`+(h<13
?`<p><b>Pod 50 %: nízká duševní pohoda.</b> Podle WHO je to důvod probrat, jak se máte, s praktickým lékařem nebo psychologem. Není to diagnóza.</p>`
:nizko?`<p>Celkově nad hranicí 50 %, ale u některého tvrzení jste odpověděl/a 0 nebo 1 – i to stojí za rozhovor s lékařem (česká verze dotazníku).</p>`
:`<p>Nad hranicí 50 %: nízkou pohodu dotazník neukazuje.</p>`)
+`<div class="w5akce"><button type="button" class="btn" id="w5uloz">Uložit výsledek</button><button type="button" class="btn ghost" id="w5kop">Zkopírovat pro Claude</button></div>`
+`<p class="small muted">Změna o 10 % a víc je významná.</p>`;
const r={d:dnes(),v};document.getElementById("w5kop").onclick=e=>kopiruj(txt(r),e.target);
document.getElementById("w5uloz").onclick=e=>{const a=nacti().filter(x=>x.d!==r.d);a.push(r);uloz(a);kresli();e.target.textContent="Uloženo";e.target.disabled=true}});
kresli()})()</script>""")
    w5 = sorted([x for x in D.get("dotazniky") or [] if x.get("nastroj") == "WHO-5"], key=lambda x: x.get("datum") or "")
    vysledky = ""
    if PSYCHIKA_WEB:
        def w5_radek(i, x):
            """Řádek výsledku; klepnutím dialog s odpověďmi na jednotlivé otázky (body 5 = celou dobu … 0 = nikdy)."""
            sk = int(x.get("skore") or 0)
            did = f"dlg-w5-{i}"
            od = x.get("odpovedi") or []
            rad = "".join(f'<tr><td>{e(WHO5[k])}</td><td>{e(STUPNE[5 - int(v)]) if isinstance(v, (int, float)) and 0 <= v <= 5 else "—"}</td>'
                          f'<td class="num">{e(v)}</td></tr>' for k, v in enumerate(od[:5]))
            return (f'<li><button type="button" class="w5-r" aria-haspopup="dialog" onclick="document.getElementById(\'{did}\').showModal()">'
                    f'<b>{datum(x.get("datum"))}</b><span>{sk} z 25 · {sk * 4} %{" – pod hranicí 50 %" if sk < 13 else ""}</span>{SIPKA_SVG}</button>'
                    f'<dialog class="dlg" id="{did}" aria-labelledby="{did}-h" onclick="if(event.target===this)this.close()"><div class="dlg-in">'
                    f'<div class="dlg-hl"><div><h2 id="{did}-h">WHO-5 · {datum(x.get("datum"))}</h2><p class="small muted">{sk} z 25 bodů · {sk * 4} %'
                    f'{" – pod hranicí 50 %, důvod probrat to s lékařem" if sk < 13 else ""}</p></div>' + DLG_X + '</div>'
                    + (f'<div class="tw"><table class="stk"><thead><tr><th>V posledních dvou týdnech</th><th>Jak často</th><th>Body</th></tr></thead><tbody>{rad}</tbody></table></div>'
                       if rad else '<p class="muted">Odpovědi na jednotlivé otázky nejsou uložené.</p>')
                    + (f'<p class="small muted">{ev(x.get("poznamka"))}</p>' if x.get("poznamka") else "") + '</div></dialog></li>')
        vysledky = ('<div class="panel"><h2>Vaše výsledky WHO-5</h2>'
                    + ('<ul class="list w5-l">' + "".join(w5_radek(i, x) for i, x in enumerate(reversed(w5))) + "</ul>"
                       '<style>.w5-l>li{padding:0}.w5-r{all:unset;box-sizing:border-box;cursor:pointer;display:grid;grid-template-columns:auto minmax(0,1fr) 18px;gap:12px;align-items:center;'
                       'width:100%;min-height:44px;padding:10px 8px;margin:0 -8px;border-radius:8px;color:var(--ink)}.w5-r:hover{background:var(--surface-2)}'
                       '.w5-r:focus-visible{outline:2px solid var(--accent);outline-offset:2px}.w5-r .mp-sip{width:18px;height:18px;fill:none;stroke:var(--ink-2);stroke-width:2}</style>'
                       if w5 else '<p class="muted small" style="margin:0">Zatím žádný uložený výsledek.</p>') + "</div>")
    psych_obsah = (hlava("Psychická pohoda", "Volitelná sekce. Duševní zdraví patří ke zdraví stejně jako tlak nebo cholesterol.")
        + f'<p class="note sos"><b>Myšlenky na sebevraždu nebo pocit, že to nezvládáte: volejte {tel(CISLA.get("krize") or CISLA["zachranka"])}</b>'
          + (f' ({e(CISLA["krize_nazev"])})' if CISLA.get("krize") and CISLA.get("krize_nazev") else '')
          + (f' nebo <b>{tel(CISLA["zachranka"])}</b>' if CISLA.get("krize") else '') + '. Hned, nečekejte na dotazník.</p>'
        + test + vysledky
        + '<details class="panel"><summary>O dotazníku a licenci</summary><p class="small">WHO-5 je krátký dotazník Světové zdravotnické organizace o duševní pohodě. '
          'Hrubé skóre 0–25, procenta = skóre × 4. Pod 50 % (hrubé skóre pod 13) je podle WHO nízká pohoda a důvod k dalšímu vyšetření, např. deprese. '
          f'Zdroje: {zdroj_odkaz("who5_2024")}; {zdroj_odkaz("topp_who5_2015")}.</p>'
          '<p class="small muted">World Health Organization. The World Health Organization-Five Well-Being Index (WHO-5). Geneva: World Health Organization; 2024. '
          'License: CC BY-NC-SA 3.0 IGO. Česká verze: © Psychiatric Research Unit, WHO Collaborating Center for Mental Health, Frederiksborg General Hospital, Hillerød '
          '(WHO-5 Index emoční pohody, verze 1998). „This translation was not created by the World Health Organization (WHO). WHO is not responsible for the content '
          'or accuracy of this translation. The original English edition shall be the binding and authentic edition.“</p></details>')
    zapis_soubor("psychika.html", stranka("Psychická pohoda", psych_obsah, "psychika.html"))

    # ===== jak to funguje (onboarding) =====
    jak = (hlava("Jak to funguje", "Krátký průvodce: odkud jsou údaje, jak je aplikace hodnotí a co nedělá.")
        + '<div class="panel"><h2>Dvě části</h2><ul class="list">'
          '<li><span class="chip accent">1</span><div><b>Claude ve VS Code</b> – s ním mluvíte. Přepisuje zprávy od lékařů, dohledává a ověřuje zdroje '
          '(PubMed, doporučené postupy, SÚKL, EFSA), zapisuje údaje a připravuje doporučení a otázky pro lékaře.</div></li>'
          '<li><span class="chip accent">2</span><div><b>Tento web</b> – jen zobrazuje, co je zapsané, a počítá podle pevných pravidel (BMI, poměr pas/výška, termíny). '
          'Neobsahuje žádnou umělou inteligenci a nic sám nikam neposílá.</div></li></ul>'
          '<p class="small muted" style="margin:8px 0 0">Nová data přidáte tak, že je napíšete nebo pošlete Claudovi – např. „byl jsem u doktora, tady je zpráva“, '
          '„pálí mě žáha“, „přidej doplněk“, „jak jsem na tom s prevencí?“. Claude pak web aktualizuje – stačí obnovit stránku.</p></div>'
        + '<div class="panel"><h2>Odkud údaje jsou</h2><p class="small" style="margin:0 0 8px">U hodnot vidíte malý štítek původu:</p><ul class="list">'
          '<li><span class="puv">od lékaře</span><div>ze zprávy, výpisu nebo dokladu – nejspolehlivější</div></li>'
          '<li><span class="puv">vaše odpověď</span><div>z rozhovoru, podle paměti</div></li>'
          '<li><span class="puv">odhad</span><div>dopočet nebo přibližná hodnota</div></li>'
          '<li><span class="puv">výpočet</span><div>spočítáno z jiných údajů (např. BMI z váhy a výšky)</div></li></ul></div>'
        + '<div class="panel" id="zmena"><h2>Skutečná změna, nebo kolísání?</h2>'
          '<p style="margin:0 0 8px">Každá hodnota v krvi přirozeně kolísá – ze dne na den, podle jídla, spánku nebo denní doby – a k tomu má každé měření malou chybu. '
          'Rozdíl mezi dvěma odběry proto nemusí znamenat, že se něco změnilo.</p>'
          '<p style="margin:0 0 8px">U parametrů, pro které jsou publikované studie o tomto kolísání, aplikace spočítá hranici. Když ji rozdíl překročí, '
          'jde <b>pravděpodobně o skutečnou změnu</b> (s 95% jistotou). Když ne, je to <b>v mezích běžného kolísání</b>. '
          'Ani skutečná změna ale neznamená nemoc – a hodnota v normě může mít trend, který stojí za řeč s lékařem.</p>'
          '<p class="small muted" style="margin:0">Metoda: hranice změny (reference change value) v log-normální podobě (Fokkema 2006, '
          '<a href="https://pubmed.ncbi.nlm.nih.gov/16873298/" target="_blank" rel="noopener noreferrer">PMID 16873298</a>); kolísání v rámci jedince z publikovaných studií '
          '(u každého parametru citace v datech); nepřesnost laboratoře neznáme, proto předpoklad 0,75 × biologické kolísání (Fraser 1997, '
          '<a href="https://pubmed.ncbi.nlm.nih.gov/9022883/" target="_blank" rel="noopener noreferrer">PMID 9022883</a>) – hranice je tak spíš přísnější. '
          'U výsledků z různých laboratoří je porovnání méně jisté.</p></div>'
        + '<div class="panel"><h2>Tři druhy doporučení</h2>'
          f'<div class="rec postup"><h3>Podle postupů {chip(*DRUH["postup"])}</h3><p>Stojí na doporučeném postupu nebo silném důkazu a má zdroj. Okraj v barvě Evida. Říká, odkud rada je – ne že ji už splňujete.</p></div>'
          f'<div class="rec lekar"><h3>Probrat s lékařem {chip(*DRUH["lekar"])}</h3><p>Týká se léků, diagnóz nebo vyšetření, nebo důkazy na jasnou radu nestačí. Plný šedý okraj.</p></div>'
          f'<div class="rec uvaha"><h3>Úvaha AI {chip(*DRUH["uvaha"])}</h3><p>Souvislost nebo domněnka, kterou nikdo nepotvrdil. Přerušovaný okraj – ověřte u lékaře.</p></div></div>'
        + '<div class="panel"><h2>Jak číst hodnocení</h2><ul class="small" style="margin:0;padding-left:20px">'
          '<li><b>Síla důkazu</b> ●●●● silný · ●●●○ dobrý · ●●○○ slabý · ●○○○ velmi nejistý (u studií).</li>'
          '<li><b>Jak na tom jste</b> (na Přehledu) je kontrolní seznam oblastí podle cílů z postupů (WHO, ESC, NICE) – ne celkové skóre zdraví.</li>'
          '<li><b>Hraniční hodnota neznamená nemoc.</b> Laboratorní meze jsou z laboratoře; „mimo normu“ je důvod se zeptat, ne diagnóza.</li>'
          '<li><b>Novější zdroj neznamená automaticky lepší</b> – při rozporu uvádíme oba (<a href="zdroje.html">knihovna zdrojů</a>).</li>'
          '<li>Neznámé pojmy jsou tečkovaně podtržené – najetím (klepnutím) se ukáže vysvětlení, celé ve <a href="slovnik.html">slovníčku</a>.</li></ul></div>'
        + '<div class="panel"><h2>Co aplikace nedělá</h2><ul class="small" style="margin:0;padding-left:20px">'
          '<li>Není zdravotnický prostředek: slouží ke vzdělávání a vedení osobních záznamů. Nestanovuje diagnózy a nenahrazuje lékaře, lékárníka ani jiné zdravotníky (sestru, fyzioterapeuta, nutričního terapeuta, psychologa…) – připravuje pro ně podklady a otázky.</li>'
          '<li>Pracuje s umělou inteligencí, jejíž výstupy mohou být chybné nebo neúplné. Autor Evida za ně ani za jejich použití neručí; důležité věci si ověřte u lékaře nebo lékárníka.</li>'
          '<li>Nemění ani nevysazuje léky. Změny léků jen po dohodě s lékařem.</li>'
          '<li>Zdravotní obsah Evida (pravidla prevence, výpočty rizik, texty) zatím neprošel revizí lékaře – doporučení stojí na citovaných postupech a studiích. Autor hledá lékaře, kteří by ho prošli.</li>'
          + f'<li>Neřeší akutní stavy: <b>bolest na hrudi, náhlá dušnost, příznaky mrtvice, silné krvácení, bezvědomí → {tel(CISLA["zachranka"])}</b>'
          + f'; psychická krize → {krize_veta()}' + '.</li></ul></div>'
        + ('<div class="panel"><h2>Aplikace v telefonu</h2><ul class="small" style="margin:0;padding-left:20px">'
           f'<li>Adresa: <b>{e(ONLINE.get("adresa", ""))}</b>. Přihlašujete se kódem, který vám přijde e-mailem; přihlášení vydrží měsíc.</li>'
           '<li><b>Android (Chrome):</b> otevřete adresu, přihlaste se, menu ⋮ → <b>Instalovat aplikaci</b>.</li>'
           '<li><b>iPhone (Safari):</b> otevřete adresu, přihlaste se, Sdílet → <b>Přidat na plochu</b>.</li>'
           '<li><b>Otisk prstu / Face ID:</b> v aplikaci Více → Nastavení → Zámek aplikace → Zapnout. Pak se po otevření a po minutě mimo aplikaci zeptá na otisk.</li>'
           '<li><b>Odhlásit</b> najdete v menu Více. Verze v telefonu se aktualizuje, když Claude uloží změny.</li></ul></div>' if ONLINE else '')
        + '<div class="panel"><h2>Ptát se Clauda odjinud</h2><ul class="small" style="margin:0;padding-left:20px">'
          '<li><b>Tady na počítači:</b> když web běží z Claude Code, je vpravo dole tlačítko <b>Chat</b>.</li>'
          '<li><b>Z mobilu, počítač zapnutý:</b> napište Claudovi „chci psát z mobilu“ – nastaví Remote Control a v aplikaci Claude v telefonu pak funguje všechno jako tady, včetně zápisu.</li>'
          '<li><b>Bez zapnutého počítače:</b> napište „chci Evido v aplikaci Claude“. Claude připraví soubory pro Projekt v aplikaci Claude (skill a otisk vašich dat), které si tam sami nahrajete. Tam se můžete ptát a posílat videa k ověření, ale nic se nezapisuje – co je potřeba zapsat, vám Claude shrne a vy to vložíte sem. Otisk vašich dat se tím uloží do vašeho účtu Claude.</li></ul></div>'
        + '<div class="panel"><h2>Soukromí</h2><ul class="small" style="margin:0;padding-left:20px">'
          + ('<li>Na počítači web běží jen lokálně (127.0.0.1). Pro mobil je kopie na Cloudflare Pages; otevře ji jen váš e-mail po přihlášení kódem (Cloudflare Access). ' + ('Kopie je u Cloudflare zašifrovaná vaším heslem – server vidí jen nečitelná data; v telefonu ji odemkne heslo a pak otisk.</li>'
             if os.path.isfile(os.path.join(ROOT, "web", "sifra.json")) else 'Kopie je uložená u Cloudflare a není zašifrovaná vaším heslem – přihlášení a otisk řídí, kdo se dovnitř dostane. Šifrování vlastním heslem zapnete: řekněte Claudovi „zašifruj mobil“.</li>')
             if ONLINE else '<li>Web běží jen na tomto počítači (adresa 127.0.0.1) a není přístupný z internetu.</li>')
          + 
          '<li>Ven odchází jen to, na co sami kliknete: „Outlook“ a „Google Kalendář“ v nabídce Kalendář (název a datum termínu), „Mapa“ (název pracoviště), odkazy na zdroje.</li>'
          '<li>Claude neběží ve vašem počítači: co si přečte (zprávu, výsledky, vaše odpovědi), se odešle na servery firmy Anthropic, tam se zpracuje a odpověď se vrátí sem. Jinak to s dnešní umělou inteligencí nejde (stejně funguje i ChatGPT). Zpracování probíhá mimo EU (převážně v USA). Jak dlouho se text uchovává a jestli se z něj model smí učit, určuje nastavení soukromí vašeho účtu Claude (Model Improvement).</li>'
          '<li>Evido nemá žádný server ani databázi uživatelů – autor vaše data nevidí. Chrání je váš počítač: heslo a šifrování disku (BitLocker, FileVault).</li>'
          '<li>Originály zpráv zůstávají ve složce <code>dokumenty/</code> a nejdou do gitu; rodné číslo ani hesla se neukládají.</li></ul></div>')
    # Nahlásit chybu (odkaz z patičky každé stránky): hlášení připraví Claude bez osobních údajů, odešle ho uživatel sám
    jak += ('<div class="panel" id="nahlasit"><h2>Nahlásit chybu nebo nápad</h2><ol class="small" style="margin:0;padding-left:20px">'
            '<li>Řekněte Claudovi <b>„připrav report pro autora Evida“</b>. Sepíše, co jste dělali, co jste čekali a co se stalo – bez jmen, diagnóz, léků a čísel z vašich dat.</li>'
            '<li>Přečtěte si ho. Je-li tam cokoli osobního, nechte to Clauda smazat. Snímek obrazovky přiložte jen oříznutý.</li>'
            f'<li>Odešlete ho sami přes <a href="{ZDROJ_URL}/issues/new/choose" target="_blank" rel="noopener">formulář na GitHubu ↗</a> '
            '(potřebujete účet na GitHubu; hlášení je veřejné).</li></ol>'
            '<p class="small muted" style="margin:8px 0 0">Claude nic neodesílá sám. Verzi Evida, kterou máte, uvádí patička stránky.</p></div>')
    zapis_soubor("jak.html", stranka("Jak to funguje", jak, "jak.html"))
    hledani.append({"t": "Jak to funguje", "k": "Stránka", "u": "jak.html", "s": "průvodce aplikací, soukromí, jak číst hodnocení",
                    "x": "jak to funguje návod průvodce nápověda soukromí původ údajů úvaha AI síla důkazu"})

    # ===== karta pacienta =====
    # registrující praktik (poznámka „registr…“), jinak první praktik v seznamu – karta nesmí ukázat „—“, když praktika známe
    prakt = (next((x for x in D["lekari"] if x.get("obor") == "prakticky" and "registr" in (x.get("poznamka") or "")), None)
             or next((x for x in D["lekari"] if x.get("obor") == "prakticky"), None))
    zub = next((x for x in D["lekari"] if x.get("obor") == "zubni"), None)
    # aktivní diagnózy seskupené podle oblasti těla – stejné pořadí jako na stránce Diagnózy (nejvíc aktivních nahoře)
    skup_akt = {}
    for x in (x for x in dg_akt if not x.get("citlive")):   # citlivou diagnózu karta neukazuje (ukazuje se ji kdekomu)
        skup_akt.setdefault(dg_oblast(x), []).append(x)
    karta_dg = "".join(f'<div class="kdg"><span class="kdg-h">{e(OBLASTI[o])}</span><ul>{"".join("<li>" + e(x.get("nazev").split("(")[0].strip()) + "</li>" for x in skup_akt[o])}</ul></div>'
                       for o in sorted(skup_akt, key=lambda o: (-len(skup_akt[o]), list(OBLASTI).index(o))))
    # léky na ředění krve – pro nového lékaře nejdůležitější řádek karty (krvácení, zákroky, interakce)
    karta_red = [x["nazev"] for x in uziva if je_na_redeni(x)]
    inr = max((x for x in D["laborator"] if (x.get("parametr") or "").strip().upper() == "INR"), key=lambda x: x.get("datum") or "", default=None)
    karta_zak = "<br>".join(e(x.get("nazev", "")) + (f' ({e(str(x["datum"])[:4])})' if x.get("datum") else "")
                            for x in sorted(D["zakroky"], key=lambda x: str(x.get("datum") or ""), reverse=True)
                            if x.get("typ") in ("operace", "implantat") and not x.get("citlive"))
    karta_zak = karta_zak or e(" · ".join(v for v in (pv("operace"), pv("implantaty")) if v)) or "neuvedeno"
    # alergie a nežádoucí účinky: primárně alergie.json (data.md), text v profilu jen jako záloha starších dat;
    # anafylaxe a těžká reakce tučně – pro záchranáře nejdůležitější řádek
    def al_txt(x):
        t = e(" – ".join(str(v) for v in (x.get("latka"), x.get("projev")) if v))
        return f"<b>{t} (anafylaxe)</b>" if x.get("typ_reakce") == "anafylaxe" else f"<b>{t} (těžká reakce)</b>" if x.get("zavaznost") == "tezka" else t
    _al_j = [x for x in D["alergie"] if x.get("typ_reakce") != "nezadouci_ucinek"]
    _nu_j = [x for x in D["alergie"] if x.get("typ_reakce") == "nezadouci_ucinek"]
    _al = pv("alergie")
    karta_al = ("<br>".join(al_txt(x) for x in _al_j) if _al_j else
                e(_al) if _al and _al.strip().lower() not in ("ne", "žádné", "zadne", "none", "no") else
                "bez známých alergií" if _al else "neuvedeno")
    karta_nu = "<br>".join(al_txt(x) for x in _nu_j) if _nu_j else e(pv("nezadouci_ucinky_leku") or "neuvedeno")
    karta_prakt = ", ".join(e(v) for v in ((prakt or {}).get("jmeno"), (prakt or {}).get("pracoviste")) if v) or "neuvedeno"
    # hlavička jako ostatní stránky (hlava + h1, tisk v řádku titulku); titulek listu jen v tisku (na obrazovce by byl dvakrát)
    karta = (hlava("Karta pacienta", "Shrnutí na jeden list A4 pro nového lékaře.", tisk_tl()).replace('class="head"', 'class="head noprint"', 1)
             + '<div class="karta">'
             f'<header><span class="k-h1" aria-hidden="true">Karta pacienta</span><span class="kid">aktualizováno {datum(DNES.isoformat())}</span></header><table><tbody>'
             f'<tr><th>Rok narození</th><td>{e(pv("rok_narozeni") or "neuvedeno")}</td></tr>'
             + f'<tr><th>Kontakt v nouzi</th><td>{e(pv("kontakt_nouze")) if pv("kontakt_nouze") else "neuvedeno"}</td></tr>'
             + (f'<tr><th>⚠ Ředění krve</th><td><b>{e(", ".join(karta_red))}</b>'
                + (f'; poslední INR {e(str(inr.get("hodnota")).replace(".", ","))} ({datum(inr.get("datum"))})' if inr else "") + '</td></tr>' if karta_red else "")
             + f'<tr><th>Alergie</th><td>{karta_al}</td></tr><tr><th>Krevní skupina</th><td>{e(pv("krevni_skupina") or "neuvedeno")}</td></tr>'
             f'<tr><th>Nežádoucí účinky léků</th><td>{karta_nu}</td></tr>'
             f'<tr><th>Léky na předpis</th><td>{"<br>".join(e(x["nazev"]) + (" – " + e(x["davkovani"]) if x.get("davkovani") else "") + (", " + e((x.get("rozvrh") or {}).get("jak")) if (x.get("rozvrh") or {}).get("jak") else "") for x in uziva if x.get("typ") != "doplnek") or ("žádné" if D["leky"] else "neuvedeno")}</td></tr>'
             f'<tr><th>Doplňky</th><td>{"<br>".join(e(x["nazev"].split("(")[0].strip()) + (" – " + e(x["davkovani"]) if x.get("davkovani") else "") for x in uziva if x.get("typ") == "doplnek") or ("žádné" if D["leky"] else "neuvedeno")}</td></tr>'
             f'<tr><th>Diagnózy (aktivní)</th><td>{karta_dg or ("žádné" if D["diagnozy"] else "neuvedeno")}</td></tr>'
             f'<tr><th>Operace / implantáty</th><td>{karta_zak}</td></tr>'
             f'<tr><th>Očkování</th><td>{"<br>".join(datum(x.get("datum")) + " " + e(x.get("vakcina")) + (" (" + e(proti_txt(x)) + ")" if proti_txt(x) else "") for x in ock) or "neuvedeno"}</td></tr>'
             f'<tr><th>Praktický lékař</th><td>{karta_prakt}</td></tr>'
             f'<tr><th>Zubař</th><td>{", ".join(e(v) for v in ((zub or {}).get("jmeno"), (zub or {}).get("pracoviste")) if v) or "neuvedeno"}</td></tr>'
             # pojišťovna jen v Česku (jinde jiný systém); číslo pojištěnce se nikdy neukládá (CLAUDE.md)
             + (f'<tr><th>Pojišťovna</th><td>{e(pv("pojistovna") or "neuvedeno")}</td></tr>' if zeme == "CZ" else "")
             + f'</tbody></table>'
             f'<p class="footer" style="color:var(--k-2)">Sestaveno z osobní zdravotní dokumentace; nenahrazuje lékařskou zprávu.</p></div>'
             '<details class="panel noprint" style="margin:16px 0 0"><summary>Jak mít to nejdůležitější v telefonu (i na zamčené obrazovce)</summary>'
             '<p class="small" style="margin:8px 0">Záchranáři umí zdravotní údaje najít i v zamčeném telefonu. Vyplňte tam hlavně '
             '<b>lék na ředění krve</b>, <b>alergie</b>, hlavní nemoci a <b>kontakt na blízkého</b>.</p><ul class="list small">'
             '<li><div><b>iPhone:</b> aplikace Zdraví → vaše fotka vpravo nahoře → Zdravotní ID → Upravit; zapněte „Zobrazit při zamknutí“.</div></li>'
             '<li><div><b>Android:</b> Nastavení → Bezpečnost a nouzové situace → Zdravotní informace (a Nouzové kontakty). Názvy se podle výrobce mohou lišit.</div></li>'
             '<li><div><b>Na papíře:</b> vytiskněte tuto kartu a noste ji v peněžence u kartičky pojišťovny.</div></li></ul>'
             + ('' if pv("kontakt_nouze") else '<p class="small muted" style="margin:8px 0 0">Kontakt na blízkého na kartě zatím chybí – řekněte Claudovi jméno a telefon, zapíše ho.</p>')
             + '</details>')
    zapis_soubor("karta.html", stranka("Karta pacienta", karta, "karta.html"))

    # ===== list na návštěvu lékaře (A4): otázky, změny léků, výsledky mimo meze, potíže – co říct a na co se zeptat =====
    _pul_roku = (DNES - dt.timedelta(days=183)).isoformat()
    _zmeny = sorted([("nasazeno", x) for x in D["leky"] if str(x.get("od") or "") >= _pul_roku and x.get("stav") in ("uziva", "obcas")]
                    + [("vysazeno", x) for x in D["leky"] if str(x.get("do") or "") >= _pul_roku and x.get("stav") == "vysazeno"],
                    key=lambda z: str(z[1].get("od") if z[0] == "nasazeno" else z[1].get("do")), reverse=True)
    _mimo_r = sorted((r for r in _posl if (r.get("priznak") or "") in ("H", "L")), key=lambda r: r.get("parametr") or "")
    _potize = [x for x in D.get("pripady") or [] if x.get("stav") not in ("uzavreny",)]
    _brzy_r = [(k, r) for k, r in LAB_BRZY if (r.get("priznak") or "") not in ("H", "L")]   # mimo normu už jsou v _mimo_r
    # navržené otázky z dat (bez zásahu Clauda): rizikové kombinace, hodnoty „proberte brzy“, potíže po lhůtě – ať se na list
    # dostane, co je na Přehledu v panelu Pozor; vlastní otázky z plánu jsou pod nimi
    _navrh = ([f'Beru {a} a {b}. Je ta kombinace pro mě bezpečná, nebo mám něco změnit?' for _, _, a, b in komb]
              + [f'{r["parametr"]} mám {cislo(r["hodnota"]) if isinstance(r.get("hodnota"), (int, float)) else r.get("hodnota")} {r.get("jednotka") or ""} '
                 '(' + ("mimo normu" if (r.get("priznak") or "") in ("H", "L") else "v normě") + ') a beru lék na ředění krve. Nemůže jít o skryté krvácení? Potřebuji další vyšetření?'
                 for _, r in LAB_BRZY]
              + [f'{x.get("nazev")}: {pripad_po_lhute(x)}. Co je potřeba vyšetřit?' for x in _potize if pripad_po_lhute(x)])
    nv_navrh = ('<div class="nv-g nv-navrh"><p class="nv-sk">Navrženo z vašich dat</p><ul class="nv-ot">'
                + "".join(f'<li><span class="nv-cb" aria-hidden="true">☐</span><span>{e(t)}</span></li>' for t in _navrh) + '</ul></div>') if _navrh else ""

    _poradi_p = {p["id"]: i for i, p in enumerate(pripady)}   # potíže v pořadí stránky Potíže (otevřené, nejnovější nahoře)
    _potize = sorted(_potize, key=lambda x: _poradi_p.get(x.get("id"), 999))

    def otazky_podle_potizi(otazky):
        """Otázky seskupené podle potíže (pořadí jako sekce Potíže, zbytek „Další otázky“) a uvnitř podle oboru (otazky_obory)."""
        nazvy = {p["id"]: p.get("nazev", "") for p in D.get("pripady") or []}
        skupiny = {}
        for x in otazky:
            skupiny.setdefault(x.get("pripad") if x.get("pripad") in nazvy else None, []).append(x)
        poradi = sorted((k for k in skupiny if k), key=lambda k: _poradi_p.get(k, 999)) + ([None] if None in skupiny else [])
        if poradi == [None]:
            return otazky_obory(otazky)
        return "".join(f'<div class="nv-g"><p class="nv-sk">{e(nazvy[k]) if k else "Další otázky"}</p>{otazky_obory(skupiny[k])}</div>' for k in poradi)

    def tvar_n(n, jeden, dva_az_ctyri, pet):
        return f"{n} {jeden if n == 1 else dva_az_ctyri if 2 <= n <= 4 else pet}"

    def nv_potiz(x):
        """Potíž na listu – lékař má pár minut: název + od kdy, varovné příznaky s „ano“, nejvýš 5 klíčových údajů v pevném
        pořadí, pak vývoj jen z klíčových záznamů deníku (bez označení první + poslední 3). Vše ostatní je na stránce Potíže."""
        an = x.get("anamneza") or {}
        ma = lambda k: an.get(k) not in (None, "", [])
        trv = (DNES - jako_datum(x["od"])).days if x.get("od") else None
        radky = []
        for k, n in (("misto", "Kde"), ("charakter", "Jaké to je"), ("sila", "Síla 0–10")):
            if ma(k):
                radky.append(f'<b>{n}:</b> {e(anam_txt(an[k]))}')
        zp = " · ".join(f'<b>{n}:</b> {e(anam_txt(an[k]))}' for k, n in (("zhorsuje", "Zhoršuje"), ("pomaha", "Pomáhá")) if ma(k))
        if zp:
            radky.append(zp)
        if ma("zkousel"):
            radky.append(f'<b>{dict(ANAM_P)["zkousel"]}:</b> {e(anam_txt(an["zkousel"]))}')
        if not radky and isinstance(x.get("popis"), str):   # bez strukturovaného popisu aspoň krátký popis
            radky.append(e(x["popis"]))
        var = [v.get("text") for v in x.get("varovne") or [] if v.get("vysledek") == "ano"]
        den = sorted(x.get("denik") or [], key=lambda d: d.get("datum") or "")
        vyv = [d for d in den if d.get("klicove")] or (den if len(den) <= 4 else den[:1] + den[-3:])
        return ('<div class="nv-p">'
                f'<p class="nv-sk">{e(x.get("nazev"))}'
                + (f' <span class="nv-od">od {datum(x["od"])}' + (f' · {doba_trvani(trv)}' if trv is not None and trv >= 0 else "") + '</span>' if x.get("od") else "") + '</p>'
                + (f'<p class="nv-var">⚠ Varovné příznaky: {e(", ".join(var))}</p>' if var else "")
                + ('<ul class="nv-kv">' + "".join(f'<li>{r}</li>' for r in radky) + '</ul>' if radky else "")
                + (f'<p class="nv-st">Vývoj</p><ul class="nv-vyv">' + "".join(f'<li><b>{datum(d.get("datum"))}</b><span>{e(d.get("text"))}</span></li>' for d in vyv) + '</ul>'
                   + (f'<a class="nv-vse noprint" href="pripady.html#{e(x["id"])}">Celý vývoj ({tvar_n(len(den), "záznam", "záznamy", "záznamů")}) na stránce Potíže&nbsp;→</a>'
                      if len(vyv) < len(den) else "") if vyv else "")
                + '</div>')

    def nv_sekce(nazev, obsah):
        return f'<section class="nv-s"><div class="nv-lbl" role="heading" aria-level="2">{nazev}</div>{obsah}</section>'

    def nv_pod(stitek, obsah):   # podčást sekce (Léky na předpis, Doplňky…) se štítkem jako obor u otázek
        return f'<div class="nv-pod"><p class="nv-st">{stitek}</p><div>{obsah}</div></div>'

    _obory_q = obory_poradi({obor_q(x) for x in otazky})
    _pro_koho = (filtr_skupina("obor", "Otázky pro koho", "Všem lékařům", len(otazky),
                               [(o, ODDELENI_NAZEV.get(o, o), sum(1 for x in otazky if obor_q(x) == o), "") for o in _obory_q], trida="nv-filtr")
                 + "<script>" + FILTR_JS + ";evFiltry((k,v)=>{const a=!v;"
                 'document.querySelectorAll(".nv-ob").forEach(b=>b.hidden=!a&&b.dataset.obor!==v);'
                 'document.querySelectorAll(".nv-obor").forEach(p=>p.hidden=!a);'
                 'document.querySelectorAll(".nv-g:not(.nv-navrh)").forEach(g=>g.hidden=![...g.querySelectorAll(".nv-ob")].some(b=>!b.hidden))})</script>'
                 ) if len(_obory_q) > 1 else ""
    navsteva = (hlava("Na návštěvu lékaře", 'Jeden list na návštěvu: co lékaři říct a na co se zeptat. Vytiskněte ho, nebo ho ukažte v telefonu. '
                      '<a href="karta.html">Karta pacienta&nbsp;→</a>', tisk_tl()).replace('class="head"', 'class="head noprint"', 1)
                + (f'<div class="noprint nv-pk"><span class="small muted">Otázky pro:</span>{_pro_koho}</div>' if _pro_koho else "")
                + '<div class="karta nv-list">'
                f'<header><span class="k-h1" aria-hidden="true">Na návštěvu lékaře</span><span class="kid">připraveno {datum(DNES.isoformat())}</span></header>'
                # rozvržení: sekce pod sebou přes celou šířku (nadpis sekce nad obsahem, žádný levý sloupec); prázdné sekce chybí, kromě Alergií a Poznámek
                + nv_sekce("Otázky", (nv_navrh + (otazky_podle_potizi(otazky) if otazky else "")) if otazky or nv_navrh
                           else '<span class="muted">Zatím žádné – Claude je připraví, když mu řeknete, proč k lékaři jdete.</span>')
                + (nv_sekce("Potíže", "".join(nv_potiz(x) for x in _potize)) if _potize else "")
                + nv_sekce("Léky a doplňky",
                           nv_pod("Léky na předpis", e(", ".join(kratky(x) + (f' ({x["davkovani"]})' if x.get("davkovani") else "") for x in uziva if x.get("typ") != "doplnek")) or "žádné")
                           + nv_pod("Doplňky", e(", ".join(kratky(x) for x in uziva if x.get("typ") == "doplnek")) or "žádné")
                           + (nv_pod("Změny léků za ½ roku", "<br>".join(f'{"+ nasazeno" if s == "nasazeno" else "– vysazeno"} {datum(x.get("od") if s == "nasazeno" else x.get("do"))}: {e(kratky(x))}'
                                                                     + (f' ({e(x["duvod_vysazeni"])})' if s == "vysazeno" and x.get("duvod_vysazeni") else "") for s, x in _zmeny)) if _zmeny else "")
                           + (nv_pod("⚠ Kombinace léků", "<br>".join(f'{e(a)} + {e(b)}' for _, _, a, b in komb)) if komb else ""))
                + (nv_sekce("Výsledky mimo normu", "<br>".join([f'{e(r["parametr"])}: <b>{cislo(r["hodnota"]) if isinstance(r.get("hodnota"), (int, float)) else e(str(r.get("hodnota")))}</b> {e(r.get("jednotka") or "")} '
                                                              f'({"nad" if r.get("priznak") == "H" else "pod"} normou, {datum(r.get("datum"))})' for r in _mimo_r]
                                                             + [f'{e(r["parametr"])}: <b>{cislo(r["hodnota"]) if isinstance(r.get("hodnota"), (int, float)) else e(str(r.get("hodnota")))}</b> {e(r.get("jednotka") or "")} '
                                                                f'(v normě, ale u léku na ředění krve proberte brzy, {datum(r.get("datum"))})' for _, r in _brzy_r])) if _mimo_r or _brzy_r else "")
                + nv_sekce("Alergie", karta_al)
                + nv_sekce("Poznámky z návštěvy", '<div class="nv-pozn"></div>')
                + '<p class="footer" style="color:var(--k-2)">Sestaveno z osobní zdravotní dokumentace; nenahrazuje lékařskou zprávu. '
                'Co lékař řekne, pak řekněte Claudovi (nebo pošlete zprávu) – zapíše to a pohlídá další kroky.</p></div>')
    zapis_soubor("navsteva.html", stranka("Na návštěvu lékaře", navsteva, "navsteva.html"))

    # ===== slovníček =====
    def hlavni_term(s):
        if s.get("heslo"):   # heslo jako v rejstříku: podstatné jméno, pak přívlastek („Vřed, žaludeční“ pod V)
            return s["heslo"]
        t = [x for x in s["termy"] if x[0] not in "●"]
        return (t[0][0].upper() + t[0][1:]) if t else "Síla důkazu (●●●○)"
    sl = sorted(SLOVNIK, key=lambda s: bez_diakritiky(hlavni_term(s)))
    pismena = {}
    for s in sl:
        pismena.setdefault(bez_diakritiky(hlavni_term(s))[0].upper(), []).append(s)

    def gl_row(s):
        alias = list({x.lower(): x for x in reversed(s["termy"][1:]) if x[0] not in "●" and x.lower() != hlavni_term(s).lower()}.values())[::-1]
        return (f'<div class="gl-row" id="{s["id"]}" data-n="{e(bez_diakritiky(" ".join(s["termy"]) + " " + s["kratce"] + " " + s["dlouze"]))}">'
                f'<div class="gl-t"><b>{e(hlavni_term(s))}</b>{"<span>" + e(", ".join(alias)) + "</span>" if alias else ""}</div>'
                f'<div><p>{e(s["kratce"])}</p><p class="muted small">{e(s["dlouze"])}</p></div></div>')
    gl_js = """<script>""" + JS_ZVYRAZNI + """const Q=document.getElementById('gq');""" + JS_NORM + """
/* jednoznakový dotaz nefiltruje (písmeno je skoro všude; na písmena je rejstřík A–Z) */
function f(){const t=norm(Q.value).split(/\\s+/).filter(Boolean),R=[...document.querySelectorAll('.gl-row')],q=t.join('').length>1?evSlova(R.map(r=>r.dataset.n),t):[];R.forEach(r=>r.hidden=!!q.length&&!q.every(w=>evMa(r.dataset.n,w)));
document.querySelectorAll('.gl-group').forEach(g=>g.hidden=![...g.querySelectorAll('.gl-row')].some(r=>!r.hidden));
document.getElementById('gnic').hidden=!!document.querySelector('.gl-row:not([hidden])');
zvyrazni([...document.querySelectorAll('.gl-row:not([hidden])')],q)}
Q.addEventListener('input',f);if(location.hash){const r=document.getElementById(decodeURIComponent(location.hash.slice(1)));if(r)r.classList.add('hit')}</script>"""
    zapis_soubor("slovnik.html", stranka("Slovníček", hlava("Slovníček", f"{len(sl)} pojmů. Tečkovaně podtržené slovo na kterékoli stránce ukáže krátké vysvětlení.")
        + '<div class="panel gl">' + pole_hledani('<input type="search" id="gq" class="big-search" placeholder="Hledat pojem, např. HDL nebo cukr…" aria-label="Hledat ve slovníčku">')
        + '<nav class="az" aria-label="Písmena">' + "".join(f'<a href="#l-{p}">{p}</a>' for p in pismena) + "</nav>"
        + "".join(f'<section class="gl-group"><h2 id="l-{p}">{p}</h2>{"".join(gl_row(s) for s in ss)}</section>' for p, ss in pismena.items())
        + '<p id="gnic" class="muted" hidden>Nic nenalezeno. Zkuste jiné slovo nebo <a href="hledat.html">hledání v celé dokumentaci</a>.</p></div>' + gl_js, "slovnik.html"))
    for s in SLOVNIK:
        hledani.append({"t": s["termy"][0], "k": "Slovníček", "u": f'slovnik.html#{s["id"]}', "s": s["kratce"], "x": " ".join(s["termy"]) + " " + s["dlouze"]})

    # ===== rizika a prevence =====
    rok_nar = int(pv("rok_narozeni")) if pv("rok_narozeni") else None
    pohl = pv("pohlavi") or "vse"   # muz / zena – pravidla prevence a samovyšetření podle pohlaví
    # pravidla prevence jen pro zemi uživatele (pole zeme u pravidla, chybí = CZ): česká pravidla Britovi neplatí
    # (hrazení pojišťovnou, metodické pokyny MZ) – bez pravidel pro jeho zemi výzva, ať je Claude dohledá
    # (reference/rozhovor.md „Jazyk a země“)
    _prav_vse = D["pravidla_prevence"]
    D["pravidla_prevence"] = [x for x in _prav_vse if str(x.get("zeme") or "CZ").upper() == zeme]
    prav_jinde = bool(_prav_vse) and not D["pravidla_prevence"]   # pravidla jsou, ale pro jinou zemi
    prav_cz = zeme == "CZ"
    ma_pravidla = any(x.get("typ") not in ("samovysetreni", "prispevek") for x in D["pravidla_prevence"])
    vek = DNES.year - rok_nar if rok_nar else None

    def riziko_karta(r):
        u = uroven_rizika(r, D["hodnoceni"])
        return (f'<div class="panel"><div class="ph"><h3>{ev(r.get("oblast"))}</h3>{chip(u[0], u[1], True)}</div>'
                + (f'<div class="co"><b>Co dělat:</b> {ev(r.get("co_delat"))}</div>' if r.get("co_delat") else "")
                + f'<p>{ev(r.get("shrnuti"))}</p>'
                + (f'<div class="small muted">{" · ".join(ev(f) for f in r.get("faktory") or [])}</div>' if r.get("faktory") else "")
                + (f'<details><summary>Zdroje ({len(r["zdroje"])})</summary><ul class="small">{"".join("<li>" + zdroj_odkaz(z) + "</li>" for z in r["zdroje"])}</ul></details>' if r.get("zdroje") else "")
                + "</div>")
    # časová osa: termíny z plánu (prevence, očkování, revize) + milníky z pravidel prevence podle věku
    # výluky pravidel prevence: kdo už nemoc má (nebo je kvůli ní ve sledování), tomu se screening nenabízí –
    # pole vyluka_mkn (začátky kódů MKN-10) a vyluka_text (regulární výraz v názvu diagnózy)
    _dg_platne = [x for x in D["diagnozy"] if x.get("stav") != "podezreni"]
    def vylouceno(pr):
        kody = [str(k).upper().replace(".", "") for k in pr.get("vyluka_mkn") or []]
        vz = pr.get("vyluka_text")
        # ročníky narození (např. test na hepatitidu C jednou pro narozené 1975–1995)
        if rok_nar and ((pr.get("rok_narozeni_od") and rok_nar < pr["rok_narozeni_od"])
                        or (pr.get("rok_narozeni_do") and rok_nar > pr["rok_narozeni_do"])):
            return True
        return any((kody and any(str(x.get("mkn10") or "").upper().replace(".", "").startswith(k) for k in kody))
                   or (vz and re.search(vz, str(x.get("nazev") or ""), re.I)) for x in _dg_platne)
    osa_pol = [(x["termin"], x["nazev"], x.get("typ"), x.get("pravidlo"), None) for x in D["plan"] if x.get("stav") == "planovano" and x.get("typ") in ("prevence", "ockovani", "revize") and x.get("termin")]
    v_planu = {x.get("pravidlo") for x in D["plan"] if x.get("pravidlo")} | {x["id"] for x in D["pravidla_prevence"] if x.get("typ") == "prispevek" and x.get("id")}
    if rok_nar:
        _kur = koureni_stav(pv("koureni")) in ("kouri", "byvaly", None)   # neznámé kouření: pravidlo pro kuřáky radši ukázat
        for pr in D["pravidla_prevence"]:
            if (pr.get("jen_kuraci") and not _kur) or vylouceno(pr):
                continue
            if pr["id"] not in v_planu and pr.get("typ") != "samovysetreni" and pr.get("od_veku") and pr["od_veku"] > (vek or 0) and pr.get("pohlavi") in (pohl, "vse"):
                osa_pol.append((f'{rok_nar + pr["od_veku"]}', pr["nazev"], "prevence", pr["id"], pr["od_veku"]))
    # pravidla, kterým věk už odpovídá (→ Co máte hotové / Co udělat teď) (časová osa ukazuje jen budoucí milníky) – s posledním
    # provedením z plánu (stav hotovo + pravidlo), pokud ho data znají; jinak výzva zjistit
    naroky = []
    # rizikové faktory nemocí srdce a cév z diagnóz (vysoký tlak, cukrovka, vysoký cholesterol) – pro intervaly „s rizikovými faktory“
    _rf_kv = any(re.match(r"I1[0-5]|E1[0-4]|E78", str(x.get("mkn10") or "").upper().replace(".", ""))
                 or re.search(r"hypertenz|hyperton|bluthochdruck|vysok\w* (krevn\w* |krvn\w* )?tlak|diabet|cukrovk|cholesterin|cholesterol", str(x.get("nazev") or ""), re.I) for x in _dg_platne)

    def interval_pr(pr):
        """→ (interval v měsících, poznámka): pole intervaly [{od_veku, mesicu, rizikove_faktory}] (seřazené podle věku)
        přebije interval_mesicu od daného věku; s rizikove_faktory platí kratší interval jen s nimi – kde je diagnózy
        neukazují, raději kratší a „ověřte u lékaře“ (rizikové faktory jako kouření nebo rodinu data znát nemusí)."""
        m, pozn = pr.get("interval_mesicu"), ""
        for iv in sorted(pr.get("intervaly") or [], key=lambda i: i.get("od_veku") or 0):
            if vek is not None and vek >= (iv.get("od_veku") or 0) and iv.get("mesicu"):
                pozn = ("" if not iv.get("rizikove_faktory") or _rf_kv else
                        f"po {iv['mesicu'] // 12 if iv['mesicu'] % 12 == 0 else iv['mesicu']} {'letech' if iv['mesicu'] % 12 == 0 else 'měsících'} "
                        "při rizikových faktorech (vysoký tlak, cukrovka, cholesterol, kouření) – ověřte u lékaře, zda je máte")
                m = iv["mesicu"]
        return m, pozn
    if rok_nar:
        for pr in D["pravidla_prevence"]:
            if (pr.get("typ") == "samovysetreni" or pr.get("pohlavi") not in (pohl, "vse") or (pr.get("jen_kuraci") and not _kur) or vylouceno(pr)
                    or pr.get("od_veku") is None or pr["od_veku"] > vek or (pr.get("do_veku") is not None and vek > pr["do_veku"])):
                continue
            if pr.get("typ") == "prispevek":   # příspěvek pojišťovny z fondu prevence (reference/data.md): jen platný, stav = do kdy zažádat
                if pr.get("plati_do") and str(pr["plati_do"]) < DNES.isoformat():
                    continue
                naroky.append((True, pr, (f'příspěvek pojišťovny{" – zažádat do " + datum(pr["plati_do"]) if pr.get("plati_do") else ""}', "accent"), "", ""))
                continue
            hotovo = max((str(x.get("termin") or "") for x in D["plan"] if x.get("pravidlo") == pr["id"] and x.get("stav") == "hotovo" and x.get("termin")), default="")
            jine = ""   # nejnovější ze všech zdrojů – starší hotová položka plánu nesmí přebít novější očkování nebo odběr
            if True:   # očkování: poslední záznam v ockovani.json se stejnou nemocí (chřipka, pneumokok, tetanus)
                # skupiny názvů jedné nemoci; černý kašel před tetanem (pravidlo „…s přeočkováním proti tetanu“ je o černém kašli)
                kmen = next((sk for sk in (("černý kaš", "černému kašl", "pertus"), ("chřip", "influenz"), ("pneumok",), ("tetan",), ("klíšť",),
                                           ("pásov", "zoster"), ("rsv", "syncyt"), ("hpv", "papilom"))
                             if any(k in (pr["nazev"] + " " + pr["id"]).lower() for k in sk)), None) if "očkov" in (pr["nazev"] + pr["id"]).lower() or "ockov" in pr["id"] else None
                if kmen:
                    jine = max((str(x.get("datum") or "") for x in ock if any(k in str(p).lower() for p in x.get("proti") or [] for k in kmen)), default="")
                elif "lipidogram" in pr["nazev"].lower():   # lipidogram: poslední odběr cholesterolu v laboratoři
                    jine = max((str(x.get("datum") or "") for x in D["laborator"] if "cholesterol" in str(x.get("parametr") or "").lower()), default="")
                elif pr.get("hotovo_lab"):   # obecně: poslední laboratorní výsledek, jehož název odpovídá regulárnímu výrazu
                    jine = max((str(x.get("datum") or "") for x in D["laborator"] if re.search(pr["hotovo_lab"], str(x.get("parametr") or ""), re.I)), default="")
            _pr_txt = (pr["id"].replace("_", " ") + " " + pr["nazev"]).lower()
            if re.search(r"zub|stomat|dentál|zahn|dental", _pr_txt):   # prohlídka u zubaře: poslední návštěva zubaře, ne preventivka u praktika
                jine = max([jine] + [str(x.get("naposledy") or "") for x in D["lekari"] if x.get("obor") == "zubni"])
            elif re.search(r"preventivn\w* prohl", _pr_txt) and pp:
                jine = max(jine, str(pp))
            hotovo = max(hotovo, jine)
            v_pl = min((str(x["termin"]) for x in D["plan"] if x.get("pravidlo") == pr["id"] and x.get("stav") == "planovano" and x.get("termin")), default="")
            interval, i_pozn = interval_pr(pr)
            if v_pl and hotovo:   # hotové i s dalším termínem v plánu → do „Co máte hotové“ (Přehled ho ukazuje jako hotové)
                stav = (f"naposledy {datum(hotovo)}, příště v plánu {datum(v_pl) if len(v_pl) > 4 else v_pl}", "ok")
                v_pl = ""
            elif v_pl:
                stav = (f"v plánu {datum(v_pl) if len(v_pl) > 4 else v_pl}", "neutral")
            elif hotovo and interval:
                d0 = jako_datum(hotovo)
                m = d0.month - 1 + interval
                dalsi = dt.date(d0.year + m // 12, m % 12 + 1, 1)
                stav = ((f"naposledy {datum(hotovo)} – je čas znovu", "warn") if dalsi <= DNES
                        else (f"naposledy {datum(hotovo)}, příště {dalsi.month}/{dalsi.year}", "ok"))
            elif hotovo:
                stav = (f"naposledy {datum(hotovo)}", "neutral")
            else:
                stav = ("kdy naposledy, nevíme", "neutral")
            naroky.append((stav[1] != "warn", pr, stav, v_pl, i_pozn))
    naroky.sort(key=lambda x: (x[0], x[1]["nazev"]))
    # „Co vám nejvíc pomůže“: nejvýš 3 páky životního stylu z dat (jen kde je údaj a je mimo doporučení), každá s odkazem
    # na svou simulaci – prevence a simulace spolu souvisejí. Bez nových čísel: ta jsou ověřená v simulacích.
    paky = []
    if koureni_stav(pv("koureni")) == "kouri":
        paky.append(("Přestat kouřit", "Největší jednotlivá změna pro zdraví – a čím dřív, tím víc let přinese. Pomůže praktický lékař.", "koureni" if vek else None))   # simulace Kouření potřebuje věk
    _alk = cislo_z(pv("alkohol_davek_tydne"))
    if _alk is not None and _alk * 10 > 100:
        paky.append(("Méně alkoholu", f"Asi {round(_alk * 10)} g týdně – nad 100 g týdně se ve studiích zkracuje život. Bezpečné množství neexistuje.", "alkohol"))
    _poh = cislo_z(pv("pohyb_svizny_min_denne"))
    if _poh is not None and _poh * 7 < 150:
        paky.append(("Víc pohybu", f"Asi {round(_poh * 7)} min svižného pohybu týdně – WHO doporučuje 150–300 minut.", "sezeni"))   # simulace Sezení počítá s minutami svižného pohybu
    try:
        _sbp = int(str(tlaky[-1]["hodnota"]).split("/")[0]) if tlaky else None
    except (TypeError, ValueError):
        _sbp = None
    if _sbp and _sbp >= 140:
        paky.append(("Snížit krevní tlak", f"Poslední horní tlak {_sbp} mmHg. Co pomůže (sůl, pohyb, váha) ukáže simulace; léky jen s lékařem.", "tlak"))
    # posilování: minuty z profilu (posilovani_min_tydne), jinak jídelníček (nastaveni.posilovani), jinak zmínka v popisu pohybu;
    # páka jen když data výslovně říkají „neposiluje“ (ne při neznámu) – poslední v pořadí
    _mt = cislo_z(pv("posilovani_min_tydne"))
    posil_data = ((_mt > 0) if _mt is not None else _n["posilovani"] if isinstance(_n, dict) and isinstance(_n.get("posilovani"), bool)
                  else True if not sila_neuv and re.search(r"posil|fitk", pohyb_txt.lower()) else None)
    _poh_sv = cislo_z(pv("pohyb_svizny_min_denne"))
    if posil_data is False:
        paky.append(("Začít posilovat", "WHO doporučuje posilovat aspoň 2 dny v týdnu. Lidé, kteří posilovali asi 30–60 minut týdně, měli ve studiích nižší riziko úmrtí.", "posilovani"))
    _pak_n = lambda n, k: ('<a href="simulace.html#' + k + '"><b>' + e(n) + '</b></a>') if k else '<b>' + e(n) + '</b>'
    paky_html = ('<div class="panel"><div class="ph"><h2>Co vám nejvíc pomůže</h2></div>'
                 '<p class="small muted" style="margin:0 0 6px">Z vašich dat – kde je největší prostor pro zlepšení. Klepněte a vyzkoušejte si, co by změna přinesla.</p>'
                 '<ul class="list">' + "".join(f'<li>{chip(i + 1, "accent")}<div>{_pak_n(n, k)}'
                                                f'<div class="muted small">{e(t)}</div></div></li>' for i, (n, t, k) in enumerate(paky[:3])) + '</ul></div>') if paky else ""
    vax_ul = (f'<ul class="list vax">'
           + "".join(f'<li><b class="num">{datum(x.get("datum"))}</b><span><b>{e(x.get("vakcina"))}</b> <span class="muted small">{e(proti_txt(x))}</span></span>'
                     f'<span class="muted small">{e(x.get("davka") or "")}</span></li>' for x in ock)
           + ("" if ock else f'<li class="muted">{OCK_PRAZDNE}. Pošlete Claudovi fotku očkovacího průkazu – zapíše data a hlídá přeočkování.</li>')
           + "</ul>")
    # ===== Očkování a prevence: Co máte hotové → Co udělat teď → Brzy na řadě (5 let) → Později podle věku → Samovyšetření =====
    # (reference/design.md „Očkování a prevence“): každé pravidlo jen jednou; milník téže nemoci jako položka výš = poznámka u ní
    _NEMOCI = (("černý kaš", "černému kašl", "pertus"), ("chřip", "influenz"), ("pneumok",), ("tetan",), ("klíšť",),
               ("pásov", "zoster"), ("rsv", "syncyt"), ("hpv", "papilom"))
    nemoc = lambda t: frozenset(sk for sk in _NEMOCI if any(k in str(t).lower() for k in sk))   # i víc nemocí (černý kašel + tetanus)
    hranice = dt.date(DNES.year + 5, DNES.month, min(DNES.day, 28)).isoformat()
    pol = lambda n, **k: {"n": n, "pozn": [], "nem": nemoc(n), **k}
    ted, hotove, brzy, pozdeji = [], [], [], []
    plan_prav = {o[3] for o in osa_pol if o[4] is None and o[3]}
    for _, pr, st_, vpl, i_pozn in naroky:
        if vpl:   # v plánu: termín patří do Brzy / Později (jednou – položka plánu s tímto pravidlem tam už může být)
            if pr["id"] not in plan_prav:
                osa_pol.append((vpl, pr["nazev"], "prevence", pr["id"], None))
            continue
        # podminka_zena / podminka_muz: část podmínky jen pro jedno pohlaví (neznámé pohlaví → ukázat)
        _pod = "; ".join(x for x in (pr.get("podminka"), *(pr.get("podminka_" + g) for g in ("zena", "muz") if pohl in (g, "vse"))) if x)
        it = pol(pr["nazev"], pod=_pod, st=st_, prispevek=pr.get("typ") == "prispevek", id=pr["id"], lab=bool(pr.get("hotovo_lab")))
        # vyšetření ledvin: krevní část (eGFR / kreatinin) už může být hotová – nechybí „všechno“, jen moč na ACR
        if st_[0] == "kdy naposledy, nevíme" and re.search(r"ledvin", pr["id"] + " " + pr["nazev"].lower()):
            _egfr = max((str(x.get("datum") or "") for x in D["laborator"] if re.search(r"egfr|kreatinin", str(x.get("parametr") or ""), re.I)
                         and not re.search(r"albumin|moč|urin|harn", str(x.get("parametr") or ""), re.I)), default="")
            if _egfr:
                it["cast"] = f"Krev (eGFR, kreatinin) máte z {datum(_egfr)}. Chybí bílkovina v moči (ACR) – řekněte si o ni při příští preventivce nebo odběru."
        if i_pozn:
            it["pozn"].append(i_pozn)
        (ted if st_[1] == "warn" or st_[0] == "kdy naposledy, nevíme" or it["prispevek"] else hotove).append(it)
    ted.sort(key=lambda x: (x["st"][1] != "warn", x["prispevek"], x["n"]))
    milniky = []
    for t, n, _typ, prid, od in sorted(osa_pol, key=lambda o: o[0]):
        if od is None:
            if prid and any(x.get("id") == prid for x in hotove):   # termín už je ve stavu hotové položky („příště v plánu …“)
                continue
            # naplánované přeočkování téže nemoci jako hotové očkování → „příště“ u něj, ne zvlášť
            cil_ = next((x for x in hotove if x["nem"] & nemoc(n)), None)
            if cil_:
                cil_["pozn"].append(f"v plánu {datum(t) if len(t) > 4 else t}: {n}")
            else:
                (brzy if t <= hranice else pozdeji).append(pol(n, t=t, plan=True))
        else:
            milniky.append((t, n, od))
    for t, n, od in milniky:
        cil_ = next((x for x in ted + hotove + brzy if x["nem"] & nemoc(n)), None)
        if cil_:
            cil_["pozn"].append(f"od {od} let: {n}")
        else:
            (brzy if t <= hranice else pozdeji).append(pol(n, t=t, od=od))
    pozn_html = lambda x: "".join(f'<div class="muted small">{ev(p_)}</div>' for p_ in x["pozn"])

    def ted_li(x):
        if x["st"][1] == "warn" or x["prispevek"]:
            akce = f'<div style="margin-top:4px">{chip(x["st"][0], x["st"][1])}</div>'
        else:
            akce = (f'<div class="small" style="margin-top:4px">{e(x["cast"])}</div>' if x.get("cast") else
                    '<div class="small" style="margin-top:4px">' + ("Kdy jste to měli naposledy?" if x.get("lab") else "Kdy jste byli naposledy?")
                    + ' Řekněte Claudovi – pohlídá další termín.</div>')
        return (f'<li><div><b>{ev(x["n"])}</b>' + (f'<div class="muted small">{ev(x["pod"])}</div>' if x.get("pod") else "")
                + akce + pozn_html(x) + '</div></li>')

    def osa_li(x):
        t = x["t"]
        return (f'<li class="{"dnes" if t <= (DNES + dt.timedelta(days=60)).isoformat() else ""}"><b class="num">{datum(t) if len(t) > 4 else t}</b> '
                f'{ev(x["n"])} <span class="muted small">· {e(kdy(t)[0])}{" · v plánu" if x.get("plan") else ""}</span>{pozn_html(x)}</li>')
    pohl_txt = " pro muže" if pohl == "muz" else " pro ženy" if pohl == "zena" else ""
    # tři stavy (design.md „Očkování a prevence“): úkoly · pravidla pro zemi chybí → výzva · pravidla jsou a vše splněno → „nic nechybí“
    PREV_VYZVA = ('Pravidla prevence pro vaši zemi zatím nejsou'
                  + (' (zapsaná jsou jen pro jinou zemi)' if prav_jinde else '')
                  + '. Řekněte Claudovi „jak jsem na tom s prevencí“ – dohledá je z oficiálních zdrojů a doplní, co vám chybí.')
    ted_html = ('<div class="panel"><div class="ph"><h2>Co udělat teď</h2></div>'
                + (('<ul class="list">' + "".join(ted_li(x) for x in ted) + '</ul>') if ted
                   else f'<p class="muted" style="margin:0">{PREV_VYZVA}</p>' if not ma_pravidla
                   else '<p class="muted" style="margin:0">Teď vám nic nechybí – všechno, na co máte podle věku nárok, je hotové nebo v plánu.</p>')
                + '</div>') if rok_nar else ""
    brzy_html = ('<div class="panel"><div class="ph"><h2>Brzy na řadě</h2><span class="muted small">do 5 let</span></div>'
                 + (f'<ul class="osa-r">{"".join(osa_li(x) for x in brzy)}</ul>' if brzy else
                    '<p class="muted small" style="margin:0">V příštích 5 letech nic nového – další milníky jsou níž podle věku.</p>' if ma_pravidla else
                    '<p class="muted small" style="margin:0">Až Claude doplní pravidla prevence, uvidíte tu, co vás čeká v příštích 5 letech.</p>')
                 + '</div>')
    hot_li = lambda x: (f'<li><div><b>{ev(x["n"])}</b>' + (f'<div class="muted small">{ev(x["pod"])}</div>' if x.get("pod") else "")
                        + f'<div style="margin-top:4px">{chip(x["st"][0], x["st"][1])}</div>{pozn_html(x)}</div></li>')
    hot_ock = [x for x in hotove if "očkov" in x["n"].lower()]
    hot_vys = [x for x in hotove if x not in hot_ock]
    # nic hotového ani zapsaného očkování → panel se jmenuje „Očkování“ (prázdné „Co máte hotové“ by znělo jako výčitka)
    _hot_prazdne = not hot_vys and not hot_ock and not ock
    hotove_html = (f'<div class="panel"><div class="ph"><h2>{"Očkování" if _hot_prazdne else "Co máte hotové"}</h2></div>'
                   + (('<h3 class="pv-pod">Prohlídky a vyšetření</h3><ul class="list">' + "".join(hot_li(x) for x in hot_vys) + '</ul>') if hot_vys else "")
                   + ("" if _hot_prazdne else '<h3 class="pv-pod">Očkování</h3>') + (('<ul class="list">' + "".join(hot_li(x) for x in hot_ock) + '</ul>'
                                                            + '<p class="small muted pv-pod2">Všechna očkování z průkazu</p>') if hot_ock and ock else "") + vax_ul + '</div>')
    skup_p = {}
    for x in pozdeji:
        skup_p.setdefault(x.get("od") or (int(x["t"][:4]) - rok_nar if rok_nar else 0), []).append(x)
    pozdeji_html = ('<div class="panel"><div class="ph"><h2>Později podle věku</h2></div><p class="muted small" style="margin:0">'
                    + ('Podle věku vás už nic dalšího nečeká – pravidelné prohlídky pokračují podle termínů výš.' if ma_pravidla else
                       'Až Claude doplní pravidla prevence, uvidíte tu milníky podle věku.') + '</p></div>') if not pozdeji else (
                   '<details class="sbal pv-pozdeji"><summary><span><b>Později podle věku</b> (' + str(len(pozdeji)) + ')</span>'
                    '<span class="sbal-x"><span class="sb-z">Zobrazit</span><span class="sb-s">Skrýt</span> <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></span></summary>'
                    '<div class="sbal-in">' + "".join(f'<h3 class="pv-pod">Od {k} let</h3><ul class="list">' + "".join(
                        f'<li><div>{ev(x["n"])} <span class="muted small">· {datum(x["t"]) if len(x["t"]) > 4 else x["t"]}{" · v plánu" if x.get("plan") else ""}</span>{pozn_html(x)}</div></li>'
                        for x in xs) + '</ul>' for k, xs in sorted(skup_p.items())) + '</div></details>')
    findr = next((h for h in sorted(D["hodnoceni"], key=lambda h: h["datum"], reverse=True) if h["nastroj"].startswith("FINDRISC")), None)
    # pořadí jako na Přehledu: v pořádku → pozornost → bez dat (rozhodnutí autora 2026-12-23)
    SKUP_R = [("Běžné riziko", ("bezne", "nizke"), "Stejné jako u ostatních mužů vašeho věku; prevence přijde podle věku." if pohl == "muz" else
              "Stejné jako u ostatních žen vašeho věku; prevence přijde podle věku." if pohl == "zena" else
              "Stejné jako u ostatních lidí vašeho věku; prevence přijde podle věku."),
              ("Věnovat pozornost", ("zvysene", "mirne"), "Tady má smysl něco dělat už teď."),
              ("Zatím nelze určit", ("neznamo",), "Chybí aktuální měření – doplní se při preventivní prohlídce."),
              ("Netýká se", ("netyka_se",), "")]

    def riziko_radek(r):
        u = uroven_rizika(r, D["hodnoceni"])
        prvni = re.split(r"(?<=[.!?])\s", r.get("co_delat") or "")[0]
        return (f'<details class="r-row"><summary><b>{e(r.get("oblast"))}</b>{chip(u[0], u[1], True)}<span class="r-co">{e(prvni)}</span></summary>'
                f'<div class="r-body"><p>{ev(r.get("shrnuti"))}</p>'
                + (f'<p class="small"><b>Co na tom má vliv:</b> {" · ".join(ev(f) for f in r.get("faktory") or [])}</p>' if r.get("faktory") else "")
                + (f'<p class="small"><b>Co dělat:</b> {ev(r.get("co_delat"))}</p>' if r.get("co_delat") else "")
                + (f'<details><summary>Zdroje ({len(r["zdroje"])})</summary><ul class="small">{"".join("<li>" + zdroj_odkaz(z) + "</li>" for z in r["zdroje"])}</ul></details>' if r.get("zdroje") else "")
                + "</div></details>")
    pocty_r = {n: [r for r in D["rizika"] if r.get("uroven") in ur] for n, ur, _ in SKUP_R}
    def odkaz_pmid(pm):
        return next((f'<a href="zdroj-{e(z["id"])}.html">{e(z["autori"].split()[0])} {z["rok"]}</a>' for z in zdroje.values() if str(z.get("pmid")) == pm),
                    f'<a href="https://pubmed.ncbi.nlm.nih.gov/{pm}/" target="_blank" rel="noopener">PMID {pm}</a>')
    sim_html = simulator_findrisc(findr, vahy[-1]["hodnota"] if vahy else None, pas[-1]["hodnota"] if pas else None, vyska, vek, pohl,
                                  next((f'<a href="zdroj-{e(z)}.html">zdroj</a>' for z in zdroje if "findrisc" in z.lower()), ""),
                                  tuple(", ".join(next((f'<a href="zdroj-{e(z["id"])}.html">{e(z["autori"].split()[0])} {z["rok"]}</a>' for z in zdroje.values() if str(z.get("pmid")) == pm),
                                                       f'<a href="https://pubmed.ncbi.nlm.nih.gov/{pm}/" target="_blank" rel="noopener">PMID {pm}</a>') for pm in skup)
                                        for skup in PAS_ZDROJE), odkaz_pmid("38942042"),
                                  max(vahy[-1]["datum"], pas[-1]["datum"]) if vahy and pas else "", P.get("pohyb_svizny_min_denne"),
                                  vahy[-1].get("datum") if vahy else None, pas[-1].get("datum") if pas else None)
    SKORE_PRAZDNE = ('<p class="small muted" style="margin:0">Zatím žádné. Skóre (třeba riziko cukrovky nebo nemocí srdce) Claude spočítá '
                     'při celkovém vyhodnocení, až bude znát váš věk, tlak, cholesterol a další údaje.</p>' if not sim_html and not SIM_OK["srdce"] else "")
    rizika_obsah = (hlava("Zdravotní rizika", f"Odhad podle vašich dat, rodiny a {'českých pravidel prevence' if prav_cz else 'pravidel prevence vaší země'}{' pro muže' if pohl == 'muz' else ' pro ženy' if pohl == 'zena' else ''}{(' ve věku ' + str(vek) + ' let') if vek else ''}. Nejde o diagnózu. "
                          '<a href="prevence.html">Kdy která prevence&nbsp;→</a>')
                    + paky_html
                    # široký displej: rizika vlevo, Skóre a rodina ve sloupci vpravo; telefon: Skóre → rizika → rodina
                    + '<div class="rz-grid"><div class="panel rz-skore"><h2>Skóre</h2>' + (skore or SKORE_PRAZDNE)
                    + ('<p class="small" style="margin:12px 0 0"><a href="simulace.html#cukrovka">Co by riziko cukrovky změnilo? Vyzkoušejte&nbsp;→</a></p>' if sim_html else "")
                    + (sim_odkaz("srdce", "Jaké je vaše riziko infarktu a mrtvice – za 10 let i celoživotně? Vyzkoušejte") if SIM_OK["srdce"] else "")
                    + '</div><div class="rz-skup">'
                    + "".join('<div class="panel"><div class="ph"><h2>' + n + '</h2></div>'
                              + ('<p class="small muted" style="margin:0 0 6px">' + e(pop) + '</p>' if pop else "")
                              + '<div class="r-list">' + "".join(riziko_radek(r) for r in pocty_r[n]) + '</div></div>' for n, _, pop in SKUP_R if pocty_r[n])
                    + '</div>' + (f'<div class="rz-rod">{rodina_panel}</div>' if rodina_panel else "") + '</div>'
                    + '<style>.rz-grid{display:grid;gap:20px;align-content:start}.rz-skup{display:flex;flex-direction:column;gap:20px;min-width:0}'
                      '.rz-grid>*>.panel,.rz-grid>.panel{margin:0}#rodina .list>li>.chip{flex:none}'
                      # ve sloupci vedle Skóre: název a štítek na řádku, co dělat pod nimi přes celou šířku (čtivější než 3 úzké sloupce)
                      '@media (min-width:640px){.rz-skup .r-row>summary{grid-template-columns:minmax(0,1fr) auto 24px;gap:4px 16px}.rz-skup .r-row>summary .r-co{grid-column:1/3;grid-row:2}.rz-skup .r-row>summary::after{grid-column:3;grid-row:1/span 2}}'
                      '@media (min-width:1280px){.rz-grid{grid-template-columns:minmax(0,1.7fr) minmax(340px,1fr);grid-template-rows:auto 1fr}'
                      '.rz-skup{grid-column:1;grid-row:1/span 2}.rz-skore{grid-column:2;grid-row:1}.rz-rod{grid-column:2;grid-row:2;align-self:start}}</style>')
    zapis_soubor("rizika.html", stranka("Zdravotní rizika", rizika_obsah, "rizika.html"))
    # Simulace: interaktivní simulace (odhady z dat uživatele a ověřených zdrojů)
    tlak_html = simulator_tlak(tlaky[-1] if tlaky else None, vahy[-1]["hodnota"] if vahy else None, vyska, tuple(odkaz_pmid(pm) for pm in TLAK_ZDROJE),
                               vahy[-1].get("datum") if vahy else None)
    kroky_z = sorted([m for m in D["mereni"] if m.get("typ") == "kroky"], key=lambda m: m["datum"])
    kroky_html = simulator_kroky(vek, kroky_z[-1] if kroky_z else None, tuple(
        next((f'<a href="zdroj-{e(z["id"])}.html">{e(z["autori"].split()[0])} {z["rok"]}</a>' for z in zdroje.values() if str(z.get("pmid")) == pm),
             f'<a href="https://pubmed.ncbi.nlm.nih.gov/{pm}/" target="_blank" rel="noopener">PMID {pm}</a>') for (pm,) in KROKY_ZDROJE))
    behy = sorted([m for m in D["mereni"] if m.get("typ") == "beh_rychlost"], key=lambda m: m["datum"])
    beh_f = P.get("beh_aspon_1x_tydne")
    _poh = P.get("pohyb") or {}
    if not beh_f and re.search(r"\bběh|\bběhá|\bbeh|\bbehá|\brunning\b|\bjogg|\blauf|\bläuft", str(_poh.get("hodnota") or "").lower()):
        beh_f = {"hodnota": True, "zjisteno": _poh.get("zjisteno")}   # běh zmíněný v popisu pohybu = běhá aspoň 1× týdně
    kondice_html = simulator_kondice(behy[-1] if behy else None, tuple(odkaz_pmid(pm) for pm in KONDICE_ZDROJE), beh_f)
    # SCORE2: neplatí s cukrovkou (E10–E14) ani po nemoci srdce a cév (I20–I25, I60–I74, G45) – i prodělané
    dg_vse = [x for x in D["diagnozy"] if x.get("stav") != "podezreni"]
    dg_m = lambda x: str(x.get("mkn10") or "").upper().replace(".", "")
    dg_t = lambda x: str(x.get("nazev") or "").lower()
    dg_dm = next((x for x in dg_vse if re.match(r"E1[0-4]", dg_m(x)) or re.search(r"\bdiabet|\bcukrovk", dg_t(x))), None)
    dm1 = bool(dg_dm) and (dg_m(dg_dm).startswith("E10") or bool(re.search(r"1\. ?typu|typ(u)?[- ]1\b|type 1", dg_t(dg_dm))))
    s2_vyluka = ("srdce" if any(re.match(r"I2[0-5]|I6\d|I7[0-4]|G45", dg_m(x)) or re.search(r"infarkt|angina pectoris|ischemick\w* chorob\w* srdc|mrtvic|cévní mozkov|cievn\w* mozgov|mozgov\w* príhod|schlaganfall|koronar\w* herz|\bkhk\b|apoplex", dg_t(x)) for x in dg_vse)
                 else "cukrovka1" if dm1 else None)
    # do výpočtů jen spolehlivá čísla (nemožná a neověřená z fotky ne – ukáže je jen Laboratoř s varováním)
    sk_vyp = {k: [r for r in v if not r.get("_nespol")] for k, v in skupiny.items()}
    lab_posl = lambda k: max(sk_vyp.get(k) or [], key=lambda r: r["datum"], default=None)
    lab_vzor = lambda vz: max((r for k, v in sk_vyp.items() if re.search(vz, k.lower()) for r in v), key=lambda r: r["datum"], default=None)
    s2_dm = None
    if dg_dm and not dm1:
        gf = lab_vzor(r"egfr|ckd-epi|glomerul|odhad\w* gf")
        kr = None if gf else lab_vzor(r"^kreatinin")
        s2_dm = {"hba1c": lab_vzor(r"hba1c|hb a1c|glykovan"),
                 "egfr": float(gf["hodnota"]) if gf else egfr_ckdepi2009(float(kr["hodnota"]) * (88.4 if "mg" in str(kr.get("jednotka", "")).lower() else 1), vek, pohl) if kr and vek else None,
                 "egfr_z": "lab" if gf else "kreatinin" if kr else None, "egfr_d": (gf or kr or {}).get("datum"),
                 "vdg": int(str(dg_dm["od"])[:4]) - rok_nar if dg_dm.get("od") and rok_nar and str(dg_dm["od"])[:4].isdigit() else None}
    # fibrilace / flutter síní (I48): SCORE2 riziko mrtvice z arytmie nezahrnuje – výrazně upozornit (výsledek zůstává)
    s2_fs = any(dg_m(x).startswith("I48") or re.search(r"fibrilac\w* síní|fibrilác\w* predsien|flutter|atrial fibrillation|vorhofflimmern|vorhofflattern", dg_t(x)) for x in dg_vse)
    s2_pozor = ("Máte fibrilaci síní. Riziko mrtvice z ní tento výpočet nezahrnuje – posuzuje ho lékař jiným skóre. "
                "Lék na ředění krve nikdy nevysazujte ani neměňte sami, ať vyjde číslo jakékoli.") if s2_fs else ""
    # rovnice jsou přepočtené jen pro skupinu zemí s vysokým rizikem (Česko); jiná země → skupinu podle ESC 2021 zapíše
    # Claude do profilu rizikovy_region (nizke / stredni / vysoke / velmi_vysoke) – web jen upozorní, nepřepočítává
    # skupina podle země z tabulky ESC_REGION; profil rizikovy_region jen pro zemi, která v tabulce není (nebo ji přebije)
    s2_reg = str(pv("rizikovy_region") or ESC_REGION.get(zeme, "")).lower()
    if s2_reg != "vysoke":
        s2_pozor = (f"<span>{s2_pozor}</span> " if s2_pozor else "") + "<span>Výpočet je přepočtený pro země s vysokým rizikem nemocí srdce a cév (např. Česko).</span> <span>" + {
            "nizke": "Vaše země patří podle ESC mezi země s nízkým rizikem – skutečné riziko bude spíš nižší.",
            "stredni": "Vaše země patří podle ESC mezi země se středním rizikem – skutečné riziko bude spíš nižší.",
            "velmi_vysoke": "Vaše země patří podle ESC mezi země s velmi vysokým rizikem – skutečné riziko bude spíš vyšší."}.get(
            s2_reg, "Řekněte Claudovi, ať zjistí, do které skupiny zemí podle ESC patříte.") + "</span>"
    srdce_html = simulator_srdce(vek, pohl, tlaky[-1] if tlaky else None, lab_posl("Cholesterol celkový"), lab_posl("HDL cholesterol"),
                                 pv("koureni"), s2_vyluka, s2_dm, tuple(odkaz_pmid(pm) for pm in SCORE2_ZDROJE + (LIFECVD2_ZDROJ,)), s2_pozor)
    posil_html = simulator_posilovani([odkaz_pmid(x) for x in POSIL_ZDROJE], cislo_z(pv("posilovani_min_tydne")), posil_data,
                                      (_poh_sv * 7 >= 150) if _poh_sv is not None else None)
    # energie pro % energie (Jídlo, Slazené nápoje): jídelníček, jinak odhad z postavy, jinak 2 000 kcal
    j_energie = jidlo_energie(j_plan, vek, pv("pohlavi"), vahy[-1]["hodnota"] if vahy else None, cislo_z(pv("vyska_cm")))
    # rozcestník Simulace (varianta A návrhu): 3 skupiny karet, sloučené pohledy Srdce a tlak, Sezení a obrazovka;
    # Jídlo a Slazené nápoje zvlášť (staré kotvy #jidlo a #napoje vedou každá na svůj pohled);
    # Kondice jen tomu, kdo běhá (jinak by ukazovala pomlčku), Kouření jen kuřákům (a nahoře)
    s2_ok = 'class="s2-data"' in srdce_html   # SCORE2 se počítá (ne výluka) → přínos nižšího tlaku jen přes SCORE2
    if s2_ok and tlak_html:
        srdce_html = simulator_srdce(vek, pohl, tlaky[-1] if tlaky else None, lab_posl("Cholesterol celkový"), lab_posl("HDL cholesterol"),
                                     pv("koureni"), s2_vyluka, s2_dm, tuple(odkaz_pmid(pm) for pm in SCORE2_ZDROJE + (LIFECVD2_ZDROJ,)), s2_pozor, True)
        tlak_html = simulator_tlak(tlaky[-1], vahy[-1]["hodnota"] if vahy else None, vyska, tuple(odkaz_pmid(pm) for pm in TLAK_ZDROJE),
                                   vahy[-1].get("datum") if vahy else None, True)
    kouri_ted = koureni_stav(pv("koureni")) == "kouri" and bool(vek)
    koureni_html = simulator_koureni(vek, pohl, [odkaz_pmid(x) for x in KOURENI_ZDROJE]) if kouri_ted else ""
    sezeni_p, obr_p, alk_p = P.get("sezeni_hodin_denne"), P.get("obrazovka_hodin_denne"), P.get("alkohol_davek_tydne")
    kr_n = kroky_z[-1]["hodnota"] if kroky_z and isinstance(kroky_z[-1].get("hodnota"), (int, float)) else None
    po_m, sz_h, al_d = cislo_z(pv("posilovani_min_tydne")), cislo_z((sezeni_p or {}).get("hodnota")), cislo_z((alk_p or {}).get("hodnota"))
    mez = lambda n: f"{n:,.0f}".replace(",", " ")
    sim_skupiny = [
        ("srdce", "Srdce a metabolismus", "riziko nemocí", [
            dict(id="koureni", nazev="Kouření", kratky="Kouření", ikona="pulse", otazka="Co přinese přestat – a jak záleží na tom, kdy",
                 panely=[koureni_html], z=("#sim-koureni .kr-big", "", "přestat teď: ")),
            dict(id="srdce", nazev="Srdce a tlak" if srdce_html and tlak_html else "Srdce a cévy" if srdce_html else "Krevní tlak",
                 kratky="Srdce a tlak" if srdce_html and tlak_html else "Srdce" if srdce_html else "Tlak", ikona="heart",
                 otazka="Riziko infarktu a mrtvice a co ho sníží" if s2_ok else "Co sníží horní tlak" if tlak_html else "Riziko infarktu a mrtvice",
                 panely=[srdce_html, tlak_html],
                 z=("#sim-srdce .kr-big", "#sim-srdce .s2-kat", "", " za 10 let", " celoživotně") if s2_ok
                 else ("#sim-tlak .ck-n", "#sim-tlak .tl-kat", "horní tlak ", " mmHg") if tlak_html else None,
                 cip="" if s2_ok or tlak_html else "nepočítá se"),
            dict(id="cukrovka", nazev="Cukrovka", kratky="Cukrovka", ikona="drop", otazka="Váha, pas a pohyb – riziko za 10 let",
                 panely=[sim_html], z=("#sim-cukrovka .ck-n", "#sim-cukrovka .ck-p", "", " bodů z 26"))]),
        ("pohyb", "Pohyb", "delší život, méně nemocí", [
            dict(id="kroky", nazev="Kroky", kratky="Kroky", ikona="steps", otazka="Kolik kroků denně se vyplatí?",
                 panely=[kroky_html], cip=f"{mez(kr_n)} kroků denně" if kr_n else "kroky bez dat"),
            dict(id="posilovani", nazev="Posilování", kratky="Posilování", ikona="dumbbell", otazka="Posilování a vytrvalost spolu",
                 panely=[posil_html], cip=f"{mez(po_m)} min týdně" if po_m is not None else "bez posilování" if posil_data is False else "bez dat"),
            dict(id="sezeni", nazev="Sezení a obrazovka", kratky="Sezení", ikona="monitor", otazka="Kolik pohybu vyrovná sezení – a čas u obrazovky",
                 panely=[simulator_sezeni(odkaz_pmid("27475271"), odkaz_pmid("21767731"), odkaz_pmid("38942042"), sezeni_p, P.get("pohyb_svizny_min_denne")),
                         simulator_obrazovka(vek, [odkaz_pmid(x) for x in OBRAZOVKA_ZDROJE], obr_p, P.get("pohyb_svizny_min_denne"))],
                 cip=f"sezení {e(str(sezeni_p['hodnota']))} h denně" if sz_h is not None else "sezení bez dat"),
            dict(id="kondice", nazev="Kondice", kratky="Kondice", ikona="body", otazka="Rychlost běhu a riziko",
                 panely=[kondice_html if SIM_OK["kondice"] else ""], z=("#sim-kondice .kr-big", "#sim-kondice .ko-kat", "", " MET"))]),
        ("jidlo", "Jídlo a pití", "co to dělá s tělem", [
            dict(id="jidlo", nazev="Jídlo", kratky="Jídlo", ikona="food", otazka="Sůl, cukr, tuky, vláknina, ovoce a zelenina",
                 panely=[simulator_jidlo(vek, vahy[-1]["hodnota"] if vahy else None, [odkaz_pmid(x) for x in JIDLO_ZDROJE], vahy[-1].get("datum") if vahy else None, P, j_energie)],
                 z=("#sim-jidlo .kr-big", "", "", " v doporučeném pásmu") if any(P.get(v[0]) for v in JIDLO_POLE.values()) else None, cip="" if any(P.get(v[0]) for v in JIDLO_POLE.values()) else "jídlo bez dat"),
            dict(id="napoje", nazev="Slazené nápoje", kratky="Nápoje", ikona="cup", otazka="Kolik cukru vypijete a co to dělá",
                 panely=[simulator_napoje([odkaz_pmid(x) for x in NAPOJE_ZDROJE], j_energie)]),
            dict(id="alkohol", nazev="Alkohol", kratky="Alkohol", ikona="glass", otazka="Dávky týdně a délka života",
                 panely=[simulator_alkohol([odkaz_pmid(x) for x in ALKOHOL_ZDROJE], alk_p)], z=("#sim-alkohol .al-pasmo", "#sim-alkohol .al-pasmo") if al_d is not None else None, cip="" if al_d is not None else "alkohol bez dat")])]
    # „Začněte tady“: stejné pořadí jako lákací karta na Přehledu (zacni_tady)
    _m = re.match(r"(\d+)/", str(tlaky[-1].get("hodnota") or "")) if tlaky else None
    sim_zacni = zacni_tady(bool(koureni_html), int(_m.group(1)) if _m else None,
                           pas[-1]["hodnota"] if pas and isinstance(pas[-1].get("hodnota"), (int, float)) else None,
                           80 if pohl == "zena" else 94, kr_n, al_d, sz_h,
                           {"koureni": bool(koureni_html), "tlak": bool(tlak_html), "srdce": bool(s2_ok), "cukrovka": bool(sim_html), "kroky": bool(kroky_html)})
    # tisk: vytiskne se jen otevřená záložka s aktuálním nastavením; záložky a tlačítka se skryjí, dole datum a upozornění
    cokdyby_obsah = (hlava("Simulace", "Vyzkoušejte, co vašemu zdraví pomůže – rovnou s vašimi daty." if sim_z_dat else
                           "Vyzkoušejte, co vašemu zdraví pomůže. Až Claude zapíše vaše údaje, simulace začnou z nich.",
                           f'<button type="button" class="btn ghost noprint tisk-btn sh-tb" style="visibility:hidden" title="Vytisknout / uložit PDF" onclick="print()">{ikona("doc")}<span>Vytisknout / uložit PDF</span></button>')
                    + (rozcestnik_simulaci(sim_skupiny, sim_zacni) or '<div class="panel"><p style="margin:0">Zatím tu nic není: simulátor „Co kdyby…“ potřebuje váhu, obvod pasu, výšku, '
                       'rok narození a vyhodnocený dotazník FINDRISC. Řekněte Claudovi, ať je doplní.</p></div>'))
    cokdyby_obsah += (f'<p class="tisk-pata small">Vytištěno z Evida {datum(DNES.isoformat())}. Simulace je odhad podle studií, '
                      'ne diagnóza – výsledky proberte s lékařem.</p>')
    zapis_soubor("simulace.html", stranka("Simulace", cokdyby_obsah, "simulace.html"))
    # do hledání jen simulace, které se sestavily (stejný filtr jako rozcestnik_simulaci), s názvem karty
    SIM_HLEDAT = {"koureni": "kouření cigarety kouřit přestat nikotin", "srdce": "srdce cévy tlak krevní tlak cholesterol infarkt mrtvice riziko",
                  "cukrovka": "cukrovka diabetes cukr glukóza pas", "kroky": "kroky chůze pohyb chodit",
                  "posilovani": "posilování síla svaly cvičení", "sezeni": "sezení sedím kancelář záda obrazovka",
                  "kondice": "kondice zdatnost běh dech vytrvalost", "jidlo": "jídlo strava zelenina ovoce",
                  "napoje": "nápoje pití limonáda cukr slazené", "alkohol": "alkohol pivo víno pití"}
    hledani[i_sim_hledani:i_sim_hledani] = [{"t": f"Simulace: {x['nazev']}", "k": "Simulace", "u": f"simulace.html#{x['id']}",
                                             "s": "co by se změnilo, kdybyste…", "x": "simulace " + SIM_HLEDAT.get(x["id"], "")}
                                            for _g in sim_skupiny for x in _g[3] if any(x["panely"])]
    # plán a prevence: termíny, otázky, časová osa prevence, očkování
    # Plán bez vlastních otázek nesmí tvrdit „žádné“, když list Na návštěvu má otázky navržené z dat (stejná data, jiná stránka)
    plan_otazky_hot = plan_otazky.replace("{PLAN_OTAZKY_PRAZDNE}", (
        f"<li><div>Z vašich dat jsou navržené otázky ({len(_navrh)}) – najdete je na <a href=\"navsteva.html\">listu Na návštěvu lékaře&nbsp;→</a></div></li>"
        if _navrh else "<li class=muted>Zatím žádné. Claude je připraví ke každé zprávě a doporučení – laicky, abyste je mohli lékaři rovnou přečíst.</li>"))
    zapis_soubor("plan.html", stranka("Plán",
        hlava("Plán", 'Co je na řadě a otázky na příští návštěvu. Prevence podle věku a očkování: <a href="prevence.html">Očkování a prevence&nbsp;→</a>')
        + f'<div class="stack">{plan_terminy}{plan_otazky_hot}{plan_hotovo}</div>{JS_HOTOVO}', "plan.html"))
    samo = [pr for pr in D["pravidla_prevence"] if pr.get("typ") == "samovysetreni" and pr.get("pohlavi") in (pohl, "vse")
            and (not vek or not pr.get("od_veku") or vek >= pr["od_veku"])]

    def samo_karta(pr):
        nav = zdroje.get(pr.get("odkaz") or "")
        dom = re.sub(r"^https?://(www\.)?|/.*$", "", nav["url"]) if nav and nav.get("url") else ""
        return (f'<div class="samo"><h3>{e(pr["nazev"])}</h3><p>{ev(pr.get("jak"))}</p>'
                + (f'<p><a class="btn ghost" href="{e(nav["url"])}" target="_blank" rel="noopener noreferrer">Jak na to – {e(dom)} ↗</a></p>' if dom else "")
                + (f'<p class="small"><b>Kdy k lékaři:</b> {ev(pr.get("kdy_k_lekari"))}</p>' if pr.get("kdy_k_lekari") else "")
                + (f'<details><summary class="small">Co říkají studie</summary><p class="small">{ev(pr.get("dukaz"))}</p>'
                   f'<ul class="small">{"".join("<li>" + zdroj_odkaz(z) + "</li>" for z in pr.get("zdroje") or [pr.get("zdroj")])}</ul></details>' if pr.get("dukaz") else "")
                + "</div>")
    samo_html = (f'<div class="panel"><div class="ph"><h2>Samovyšetření – znát své tělo</h2></div>'
                 '<p class="small muted" style="margin:0 0 10px">Podrobné návody mají specializované weby – odkazujeme na ně. '
                 'Nejde o povinnost: že pravidelné samovyšetření prodlužuje život, studie neprokázaly. Pomáhá ale znát své tělo a změnu hned ukázat lékaři.</p>'
                 + (f'<div class="samo-g">{"".join(samo_karta(pr) for pr in samo)}</div>' if samo else
                    ('<p class="muted small" style="margin:0">Návody se vyberou podle roku narození a pohlaví – řekněte je Claudovi.</p>' if ma_pravidla and not (rok_nar and pohl in ("muz", "zena")) else
                     '<p class="muted small" style="margin:0">Pro váš věk a pohlaví tu zatím žádný návod není.</p>' if ma_pravidla else
                     '<p class="muted small" style="margin:0">Návody k samovyšetření pro vaši zemi zatím nejsou – Claude je doplní spolu s pravidly prevence.</p>'))
                 + '</div>')
    OSA_PRAZDNA = '<li class="muted">Osa se vyplní podle roku narození a pohlaví – řekněte je Claudovi.</li>'
    zapis_soubor("prevence.html", stranka("Očkování a prevence",
        hlava("Očkování a prevence", f'Co máte hotové, co udělat teď a co vás čeká – podle {"českých pravidel" if prav_cz else "pravidel vaší země"}{pohl_txt}. Konkrétní termíny jsou v <a href="plan.html">Plánu</a>.')

        + (hotove_html + ted_html + brzy_html + pozdeji_html if rok_nar else f'<div class="panel"><ul class="osa-r">{OSA_PRAZDNA}</ul></div>' + hotove_html)
        + '<style>.pv-pod{margin:16px 0 4px;font-size:1rem;font-weight:600}.panel>.pv-pod:first-of-type,.sbal-in>.pv-pod:first-child{margin-top:0}.pv-pozdeji{background:var(--surface)}.pv-pod2{margin:12px 0 4px}</style>'
        + samo_html, "prevence.html"))
    # hledání: obě stránky a jejich položky (hledá se podle toho, co uživatel na stránce vidí – „zubař“, „pásový opar“)
    hledani.append({"t": "Očkování a prevence", "k": "Stránka", "u": "prevence.html", "s": "očkování, preventivní prohlídky a vyšetření podle věku",
                    "x": "očkování vakcína prevence preventivní prohlídka screening samovyšetření"})
    hledani.append({"t": "Plán", "k": "Stránka", "u": "plan.html", "s": "termíny, úkoly a otázky pro lékaře", "x": "plán termíny úkoly objednání otázky"})
    for x in ock:
        hledani.append({"t": x.get("vakcina"), "k": "Očkování", "u": "prevence.html", "s": " · ".join(v for v in (datum(x.get("datum")), proti_txt(x)) if v),
                        "x": " ".join(str(v) for v in [x.get("vakcina"), *(x.get("proti") or [])] if v) + " očkování"})
    _v_hl = set()
    for x in ted + hotove + brzy + pozdeji:
        if x["n"] not in _v_hl:
            _v_hl.add(x["n"])
            hledani.append({"t": x["n"], "k": "Prevence", "u": "prevence.html", "s": x["st"][0] if x.get("st") else (datum(x["t"]) if len(x.get("t") or "") > 4 else x.get("t") or ""),
                            "x": (x.get("pod") or "") + " prevence"})
    for x in planovano:
        if x.get("nazev") not in _v_hl:
            hledani.append({"t": x.get("nazev"), "k": "Plán", "u": "plan.html", "s": datum(x.get("termin")) or "", "x": "termín plán úkol"})
    # „Menu“ pro mobil – celé menu jako na počítači (skupiny, ikony, patička)
    zapis_soubor("vice.html", stranka("Menu", hlava("Menu") + '<div class="panel">' + menu_vse() + "</div>", "vice.html"))

    # ===== nastavení =====
    volby = [("system", "Podle systému", "monitor"), ("light", "Světlý", "sun"), ("dark", "Tmavý", "moon")]
    nastaveni = (hlava("Nastavení", "Nastavení se ukládá jen v tomto prohlížeči.")
                 + '<div class="panel"><h2>Vzhled</h2><div class="set-row"><div><b>Barevný režim</b><p>„Podle systému“ přebírá nastavení Windows nebo telefonu.</p></div>'
                 + '<div class="seg-ctl" role="radiogroup" aria-label="Barevný režim">'
                 + "".join(f'<label><input type="radio" name="tema" id="tema-{v}" value="{v}">{ikona(i)}{t}</label>' for v, t, i in volby)
                 + '</div></div>'
                 + ('<div class="set-row"><div><b>Jazyk aplikace</b><p>Menu, nadpisy a tlačítka. Vaše údaje (zprávy, doporučení) zůstávají v jazyce, ve kterém je Claude zapsal.</p></div>'
                    '<div class="seg-ctl" role="radiogroup" aria-label="Jazyk aplikace">'
                    + "".join(f'<label><input type="radio" name="jazyk" value="{k}" lang="{k}">{JAZYKY_NAZEV.get(k, k)}</label>' for k in (PRIMARNI_JAZYK, ALT_JAZYK))
                    + '</div></div>' if ALT_JAZYK else '')
                 + '<div class="set-row"><div><b>Zvýrazňovat pojmy</b><p>Podtržené odborné pojmy v textu ukážou vysvětlení po najetí nebo klepnutí. Vypnutím zmizí podtržení; kódy diagnóz a síla důkazu zůstanou. Slovníček najdete v menu.</p></div>'
                 + '<div class="seg-ctl" role="radiogroup" aria-label="Zvýrazňovat pojmy">'
                 + f'<label><input type="radio" name="pojmy" value="ano">Ano</label><label><input type="radio" name="pojmy" value="ne">Ne</label>'
                 + '</div></div></div>'
                 + ('<div class="panel" id="zamek-nast"><h2>Zámek aplikace</h2><div class="set-row"><div><b>Otisk prstu</b><p id="zamek-stav">…</p>'
                    '<p>Zámek platí jen v tomto zařízení a jen ve verzi otevřené z internetu (telefon: otisk prstu nebo Face ID, počítač: Windows Hello). Data dál chrání přihlášení e-mailem a zámek telefonu.</p></div>'
                    '<button class="btn" type="button" id="zamek-btn">Zapnout zámek (otisk / Face ID)</button></div></div>' if ONLINE else '')   # zámek jen pro verzi z internetu (Cloudflare), lokálně nejde použít
                 + '<div class="panel"><h2>O webu</h2><div class="set-row"><div><b>Data</b><p>Web ukazuje vaše data uložená v tomto počítači. Když Claudovi něco řeknete nebo pošlete zprávu, web aktualizuje – stačí obnovit stránku.</p></div></div>'
                 + '<div class="set-row"><div><b>Soukromí</b><p>' + ('Na počítači web běží jen u vás. Kopie pro mobil je uložená u služby Cloudflare a otevře ji jen váš e-mail po přihlášení kódem.'
                                                                         if ONLINE else 'Web běží jen na tomto počítači a z internetu není přístupný.')
                 + ' Stránky nic nestahují z internetu; ven jde jen to, na co sami kliknete (odkazy na zdroje, mapa, kalendář). Co čte Claude, zpracují servery firmy Anthropic – podrobně v <a href="jak.html">Jak to funguje</a>.' + (' Výsledky dotazníků o psychické pohodě jsou na webu, protože jste to povolili; vypnout to můžete požádáním Clauda.' if PSYCHIKA_WEB else ' Dotazníky o psychice se na web nedávají.') + '</p></div></div>'
                 + LICENCE_HTML + '</div>'
                 + """<script>
const R=document.querySelectorAll('input[name=tema]');let ulozeno='system';try{ulozeno=localStorage.getItem('tema')||'system'}catch(x){}
R.forEach(r=>{r.checked=r.value===ulozeno;r.addEventListener('change',()=>{const v=r.value;
 if(v==='system')delete document.documentElement.dataset.theme;else document.documentElement.dataset.theme=v;if(window.evTema)evTema(v==='system'?'':v);
 try{v==='system'?localStorage.removeItem('tema'):localStorage.setItem('tema',v)}catch(x){}})});
document.querySelectorAll('input[name=jazyk]').forEach(r=>{r.checked=window.EVJ&&r.value===EVJ.c;r.addEventListener('change',()=>{
 try{localStorage.setItem('jazyk',r.value)}catch(x){}if(window.EVJ&&r.value!==EVJ.c)location.href=EVJ.u})});
let pj='ano';try{pj=localStorage.getItem('pojmy')||'ano'}catch(x){}
document.querySelectorAll('input[name=pojmy]').forEach(r=>{r.checked=r.value===pj;r.addEventListener('change',()=>{
 document.documentElement.classList.toggle('bez-pojmu',r.value==='ne');try{r.value==='ne'?localStorage.setItem('pojmy','ne'):localStorage.removeItem('pojmy')}catch(x){}})});</script>""")
    zapis_soubor("nastaveni.html", stranka("Nastavení", nastaveni, "nastaveni.html"))

    # ===== hledání =====
    # stránky i s lidovými slovy, která lidé hledají (testy s uživateli: „karta“, „záchranka“, „jídlo“, „upadnout“)
    STRANKY_HLED = [
        ("Přehled", "index.html", "souhrn na první pohled", "přehled domů úvod souhrn co je nového změny k řešení"),
        ("Léky a doplňky", "leky.html", "co berete, kdy a proč", "léky prášky tablety doplňky vitaminy interakce střet dávka kdy brát ráno večer"),
        ("Laboratoř", "laborator.html", "výsledky krve a moči", "laboratoř krev odběr výsledky moč hodnoty norma cholesterol cukr železo"),
        ("Zprávy od lékařů", "zpravy.html", "lékařské zprávy a přepisy", "zprávy lékař doktor nález vyšetření propouštěcí"),
        ("Diagnózy", "diagnozy.html", "nemoci a jejich stav", "diagnózy nemoci onemocnění choroby"),
        ("Lékaři", "lekari.html", "kdo vás léčí, kontakty", "lékaři doktoři ordinace kontakt telefon praktik specialista"),
        ("Plán", "plan.html", "termíny a otázky pro lékaře", "plán termíny návštěva objednat kontrola kdy k lékaři otázky"),
        ("Očkování a prevence", "prevence.html", "co a kdy podle věku", "prevence očkování vakcína screening preventivka prohlídka mamografie kolonoskopie nárok"),
        ("Zdravotní rizika", "rizika.html", "odhad rizik podle vašich dat", "rizika riziko srdce infarkt mrtvice cukrovka rakovina kosti pády"),
        ("Simulace", "simulace.html", "co by se změnilo, kdyby…", "simulace co kdyby kalkulačka výpočet riziko"),
        ("Na návštěvu lékaře", "navsteva.html", "list k vytištění: otázky, léky, výsledky", "návštěva lékař doktor ordinace prohlídka otázky vytisknout tisk list papír s sebou kontrola"),
        ("Karta pacienta", "karta.html", "pro záchranáře a nového lékaře", "karta pacienta záchranka záchranáři pohotovost nouze emergency zdravotní id telefon peněženka alergie"),
        ("Strava", "jidelnicek.html", "co jíst a proč", "strava jídelníček jídlo strava jíst potraviny dieta vitamin k hubnutí vápník"),
        ("Slovníček", "slovnik.html", "co znamenají odborná slova", "slovníček pojmy slova zkratky vysvětlení"),
        ("Psychická pohoda", "psychika.html", "dotazník WHO-5", "psychika nálada smutek úzkost stres deprese pohoda"),
        ("Nastavení", "nastaveni.html", "vzhled, jazyk, soukromí", "nastavení tmavý režim jazyk písmo soukromí"),
    ]
    _maji = {x.get("u") for x in hledani if x.get("k") == "Stránka"}
    hledani += [{"t": t, "k": "Stránka", "u": u, "s": s, "x": x} for t, u, s, x in STRANKY_HLED if u not in _maji]
    for x in hledani:
        if x.get("u") == "telo.html":   # pády a rovnováha patří k Tělu (testy kondice, Jak se chránit před pádem)
            x["x"] = x.get("x", "") + " pád pády upadnout upadla zakopnout rovnováha síla"
    for x in hledani:   # původní text skrytých polí zůstává (výsledek ukáže řádek s nálezem); bez diakritiky se doplní v JS
        x["x"] = str(x.get("x") or "")
    zapis_soubor("hledat.js", "const IDX=" + json.dumps(hledani, ensure_ascii=False) + ";"
                 "IDX.forEach(o=>{o.n=(o.x+' '+o.t+' '+o.s).toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,'')});")
    hjs = r"""<script src="hledat.js"></script><script>
""" + JS_NORM + r"""
""" + JS_ESC + r"""
""" + JS_ZVYRAZNI + r"""
const inp=document.getElementById('q');inp.value=new URLSearchParams(location.search).get('q')||'';
/* řádek s nálezem ze skrytého textu (přepis zprávy, poznámka): úryvek kolem prvního slova, které není v názvu ani popisu */
/* jen u položek s opravdovým textem (přepis zprávy, popis potíže, výklad pojmu) – jinde jsou ve skrytém poli jen hledací synonyma */
const UK_DRUHY=['Zpráva','Potíž','Slovníček','Rodina','Ověřené tvrzení','Novinka'];
function ukazka(x,s){if(!UK_DRUHY.includes(x.k))return'';const v=norm(x.t+' '+x.s),w=s.find(w=>!evMa(v,w));if(!w||!x.x)return'';const n=norm(x.x);let p=n.indexOf(w);if(p<0)return'';
 const a=Math.max(0,p-60),b=Math.min(x.x.length,p+w.length+100);return'<div class="small hl-uk">'+(a?'…':'')+esc(x.x.slice(a,b))+(b<x.x.length?'…':'')+'</div>'}
function run(){const t=norm(inp.value).split(/\s+/).filter(Boolean);const out=document.getElementById('vysl');zvyrazni([],[]);
 try{history.replaceState(history.state,'',inp.value.trim()?'?q='+encodeURIComponent(inp.value.trim()):location.pathname)}catch(x){}
 if(!t.length){out.innerHTML='<p class="muted">Hledá ve zprávách včetně přepisů, v laboratoři, lécích a diagnózách, ale i ve zdrojích a hrách. Diakritika nevadí.</p>';return}
 const s=evSlova(IDX.map(x=>x.n),t);let r=evRad(IDX.filter(x=>s.every(w=>evMa(x.n,w))),s),cast=false;
 if(!r.length&&s.length>1){r=IDX.map((x,k)=>[s.filter(w=>evMa(x.n,w)).length,k,x]).filter(z=>z[0]).sort((a,b)=>b[0]-a[0]||a[1]-b[1]).map(z=>z[2]);cast=r.length>0}
 if(!r.length){out.innerHTML='<p class="muted small">Nic jsme nenašli. Zkuste jiné nebo kratší slovo (např. „tlak“ místo „tlaku“), nebo se zeptejte Clauda.</p>';return}
 out.innerHTML='<p class="muted small">'+(cast?'Nic neobsahuje všechna slova – výsledky s některým z nich: ':'Nalezeno: ')+r.length+'</p><ul class="list">'+r.map(x=>{const p=String(x.s||'');return'<li><span class="chip accent">'+esc(x.k)+'</span><div><a href="'+esc(x.u)+'"><b>'+esc(x.t)+'</b></a><div class="small muted">'+esc(p.slice(0,220))+(p.length>220?'…':'')+'</div>'+ukazka(x,s)+'</div></li>'}).join('')+'</ul>';zvyrazni([out],s)}
inp.addEventListener('input',run);run();</script>"""
    zapis_soubor("hledat.html", stranka("Hledat", hlava("Hledat") + pole_hledani('<input type="search" id="q" aria-label="Hledat ve vašich datech" class="big-search" placeholder="např. cholesterol, ferritin, očkování, praktik" autofocus>', "sbox-str")
                                         + f'<div class="panel" id="vysl"></div>{hjs}', ""))
    print(f"web/dist: zpráv {len(D['zpravy'])}, sledovaných lab. parametrů {len(sledovane)}, písma {'ano' if os.path.isdir(ASSETS) else 'NE (web_assets chybí)'}")




def chat_kontext(k):
    """Kontext z okna chatu (stránka, jazyk) → úvodní řádek pro Clauda. Jen názvy a id, žádné hodnoty; tvar se ověří."""
    if not isinstance(k, dict):
        return []
    stranka = re.sub(r"[^\w ,.()–-]", "", str(k.get("titulek") or ""))[:80].strip()
    jazyk = str(k.get("jazyk") or "")
    # jazyk sestaveného webu = jazyk uživatele (nový uživatel si ho nevybírá – web je postavený v jazyce systému)
    zac = [f"[Web je v jazyce: {jazyk} – odpovídej v něm; nemá-li profil `jazyk`, zapiš ho bez ptaní]"] \
        if re.fullmatch(r"[a-z]{2}", jazyk) else []
    return zac + ([f"[Uživatel je na stránce {stranka}]"] if stranka else [])


def serve(port):
    build_vse()
    class Handler(http.server.SimpleHTTPRequestHandler):
        # adresy bez .html jako na Cloudflare Pages: /games → games.html, /games.html → přesměrovat na /games
        def do_GET(self):
            cesta = self.path.split("?")[0]
            if cesta == "/api/chat/stav":
                if self._host_ok():
                    import chat, chat_akce
                    self._json(200, {**chat.stav(), **(chat_akce.stav() if chat.stav().get("ok") else {})})
                return
            if cesta.startswith("/api/zaklad/"):   # nezačerněný podklad k výběru zakrytí – jen tomuto oknu, jen při kontrole
                if self._host_ok():
                    import chat_akce
                    casti = cesta.split("/")
                    obsah = chat_akce.zaklad(casti[3] if len(casti) > 3 else "", casti[4] if len(casti) > 4 else "")
                    if obsah is None:
                        return self._json(404, {"chyba": "není"})
                    self.send_response(200)
                    self.send_header("Content-Type", "image/jpeg")
                    self.send_header("Content-Length", str(len(obsah)))
                    self.send_header("Cache-Control", "no-store")
                    self.send_header("Cross-Origin-Resource-Policy", "same-origin")
                    self.end_headers()
                    self.wfile.write(obsah)
                return
            if cesta.startswith("/api/zacerneni-zpravy/"):   # detail zprávy: má začernění, které jde zkontrolovat znovu?
                if self._host_ok():
                    import chat_akce
                    m = chat_akce.zacerneni_zpravy(cesta.split("/")[3] if len(cesta.split("/")) > 3 else "")
                    self._json(200, {"id": m["id"], "stav": m["stav"]} if m else {})   # bez začernění: prázdné, ne chyba
                return
            if cesta.startswith("/api/kontrola/"):   # položka ke kontrole (zacernit.py obrazek z Claude Code → okno)
                if self._host_ok():
                    import chat_akce
                    m = chat_akce.meta(cesta.split("/")[3] if len(cesta.split("/")) > 3 else "")
                    if not m or m.get("stav") not in ("kontrola", "schvaleno"):
                        return self._json(404, {"chyba": "není"})
                    if m["stav"] == "schvaleno":   # už zkontrolovaná – okno nabídne znovuověření
                        return self._json(200, {"id": m["id"], "stav": "schvaleno"})
                    self._json(200, chat_akce._pro_okno(m))
                return
            if cesta.startswith("/api/prouzek/nahled/"):   # kontrolní obrázek odečtu proužku, podle id
                if self._host_ok():
                    import chat_akce
                    obsah = chat_akce.prouzek_nahled(cesta.split("/")[4] if len(cesta.split("/")) > 4 else "")
                    if obsah is None:
                        return self._json(404, {"chyba": "není"})
                    self.send_response(200)
                    self.send_header("Content-Type", "image/jpeg")
                    self.send_header("Content-Length", str(len(obsah)))
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    self.wfile.write(obsah)
                return
            if cesta.startswith("/api/nahled/"):   # jen začerněná kopie (nikdy originál), podle id – žádná cesta z požadavku
                if self._host_ok():
                    import chat_akce
                    casti = cesta.split("/")
                    obsah, typ = chat_akce.nahled(casti[3] if len(casti) > 3 else "", casti[4] if len(casti) > 4 else "")
                    if obsah is None:
                        return self._json(404, {"chyba": "není"})
                    self.send_response(200)
                    self.send_header("Content-Type", typ)
                    self.send_header("Content-Length", str(len(obsah)))
                    self.send_header("Cache-Control", "no-store")
                    self.end_headers()
                    self.wfile.write(obsah)
                return
            if self._host_ok() and not self._bez_html():
                super().do_GET()
        def _post_ok(self, typ="application/json"):   # jen z webu Evido na tomto počítači: Origin + vlastní hlavička (CSRF)
            puvod = (self.headers.get("Origin") or "").lower()
            if puvod not in (f"http://127.0.0.1:{port}", f"http://localhost:{port}") or self.headers.get("X-Evido") != "1" \
                    or not (self.headers.get("Content-Type") or "").startswith(typ):
                self._json(403, {"chyba": "jen z webu Evido na tomto počítači"})
                return False
            return True
        def _telo(self, limit):
            delka = int(self.headers.get("Content-Length") or 0)
            if not 0 < delka <= limit:
                raise ValueError
            return self.rfile.read(delka)
        def do_POST(self):   # chat s Claudem (tools/chat.py, chat_akce.py) – jen z tohoto webu: Host + Origin + vlastní hlavička
            if not self._host_ok():
                return
            import chat_akce
            if self.path == "/api/nahrat":   # tělo = bajty souboru (ne multipart – formulář cizí stránky by ho uměl poslat)
                if not self._post_ok("application/octet-stream"):
                    return
                try:
                    bajty = self._telo(chat_akce.MAX_BAJTU)
                except ValueError:
                    return self._json(400, {"chyba": "Soubor je prázdný nebo větší než 25 MB."})
                zid, chyba = chat_akce.uloz_nahrany(bajty)
                return self._json(400, {"chyba": chyba}) if chyba else self._json(200, chat_akce.zpracuj(zid))
            if self.path == "/api/prouzek":   # fotka močového proužku – odečet bez Clauda (chat_akce.prouzek_nahrat)
                if not self._post_ok("application/octet-stream"):
                    return
                try:
                    bajty = self._telo(chat_akce.MAX_BAJTU)
                except ValueError:
                    return self._json(400, {"chyba": "Soubor je prázdný nebo větší než 25 MB."})
                return self._json(200, chat_akce.prouzek_nahrat(bajty))
            akce = {"/api/vyber", "/api/prouzek/zapsat", "/api/zpracovat", "/api/docernit", "/api/schvalit", "/api/nezpracovat", "/api/znovu", "/api/otocit", "/api/otevrit", "/api/akce", "/api/akce/zpet"}
            if self.path not in akce | {"/api/chat"}:
                return self._json(404, {"chyba": "neznámá adresa"})
            if not self._post_ok():
                return
            try:
                data = json.loads(self._telo(65536 if self.path in ("/api/docernit", "/api/vyber") else 16384).decode("utf-8"))
                if not isinstance(data, dict):
                    raise ValueError
            except (ValueError, UnicodeDecodeError):
                return self._json(400, {"chyba": "špatná zpráva"})
            zid = str(data.get("id") or "")
            def cele(v):   # číslo strany / směru z prohlížeče; nesmysl = 0 (funkce ho odmítnou), ne pád spojení
                try:
                    return int(v or 0)
                except (TypeError, ValueError, OverflowError):
                    return 0
            def obnov_kopii(orig):
                """Kopie bez osobních údajů ve webu hned podle posledního schválení (jinak by se stahovala stará až do buildu)."""
                if orig:
                    try:
                        chat_akce.zacernena_kopie(orig, os.path.join(OUT, "soubory"))
                    except Exception as x:   # web se opraví při příštím sestavení
                        print("Kopii bez osobních údajů se nepodařilo obnovit:", x)
            if self.path == "/api/zpracovat":
                return self._json(200, chat_akce.zpracuj(zid))
            if self.path == "/api/docernit":
                chyba = chat_akce.docernit(zid, cele(data.get("strana")), data.get("obdelniky"), data.get("text"))
                return self._json(400 if chyba else 200, {"chyba": chyba} if chyba else {"ok": True})
            if self.path == "/api/schvalit":
                m, chyba = chat_akce.schvalit(zid)
                if not chyba:
                    obnov_kopii((m or {}).get("original"))
                return self._json(400 if chyba else 200, {"chyba": chyba} if chyba else {"ok": True})
            if self.path == "/api/otocit":   # otočení strany fotky v okně kontroly
                chyba = chat_akce.otocit(zid, cele(data.get("strana")), cele(data.get("smer")))
                return self._json(400 if chyba else 200, {"chyba": chyba} if chyba else {"ok": True})
            if self.path == "/api/znovu":   # znovuověření schválené kopie
                okno, chyba = chat_akce.znovu(zid)
                return self._json(400 if chyba else 200, {"chyba": chyba} if chyba else okno)
            if self.path == "/api/nezpracovat":
                orig = (chat_akce.meta(zid) or {}).get("original")
                chat_akce.nezpracovat(zid)
                obnov_kopii(orig)   # „Přeskočit“ u znovuověření vrací dřívější kopii
                return self._json(200, {"ok": True})
            if self.path == "/api/otevrit":
                chyba = chat_akce.otevrit_slozku(zid)
                return self._json(400 if chyba else 200, {"chyba": chyba} if chyba else {"ok": True})
            if self.path == "/api/vyber":
                chyba = chat_akce.vyber(zid, cele(data.get("strana")), data.get("zap"), data.get("vlastni"))
                return self._json(400 if chyba else 200, {"chyba": chyba} if chyba else {"ok": True})
            if self.path == "/api/prouzek/zapsat":
                return self._json(200, chat_akce.prouzek_zapsat(zid, data.get("datum"), data.get("hodnoty")))
            if self.path == "/api/akce":
                return self._json(200, chat_akce.provest(zid, data.get("rozhodnuti") == "ano"))
            if self.path == "/api/akce/zpet":
                return self._json(200, chat_akce.vratit(zid))
            try:   # /api/chat
                zprava = str(data.get("zprava") or "").strip()[:4000]
                relace = str(data.get("relace") or "")
                if not zprava or (relace and not re.fullmatch(r"[0-9a-f-]{36}", relace)):
                    raise ValueError
                uvod = chat_kontext(data.get("kontext"))
                soubor = str(data.get("soubor") or "")
                if soubor:   # schválená kopie zprávy (uživatel ji zkontroloval v okně)
                    m = chat_akce.meta(soubor)
                    if not m or m.get("stav") != "schvaleno" or m.get("predano"):
                        raise ValueError
                    m["predano"] = True
                    chat_akce._uloz_meta(soubor, m, "zacernene")
                    uvod.append(chat_akce.zprava_pro_clauda(m))
            except (ValueError, AttributeError, TypeError):
                return self._json(400, {"chyba": "špatná zpráva"})
            import chat
            chat_akce.zrusit_cekajici()
            uvod = [f"[{p}]" for p in chat_akce.vezmi_poznamky()] + uvod
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.end_headers()
            try:
                for u in chat.odpovez("\n".join(uvod + [zprava]), relace or None):
                    self.wfile.write(("data: " + json.dumps(u, ensure_ascii=False) + "\n\n").encode("utf-8"))
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):   # uživatel zavřel stránku
                pass
        def _json(self, kod, data):
            b = json.dumps(data, ensure_ascii=False).encode("utf-8")
            self.send_response(kod)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.end_headers()
            self.wfile.write(b)
        def do_HEAD(self):
            if self._host_ok() and not self._bez_html():
                super().do_HEAD()
        def _host_ok(self):   # proti DNS rebinding: cizí stránka s doménou přesměrovanou na 127.0.0.1 nesmí číst data
            host = (self.headers.get("Host") or "").lower()
            if host in (f"127.0.0.1:{port}", f"localhost:{port}"):
                return True
            self.send_error(403, "Forbidden", "Jen pro tento počítač: otevřete http://127.0.0.1:%d" % port)   # stavový řádek jen ASCII
            return False
        def _bez_html(self):   # /games.html, /hry.html i /hry (stará česká adresa) → /games
            p = urllib.parse.urlsplit(self.path)
            d, _, j = p.path.rpartition("/")
            nove = adresy.soubor(j if j.endswith(".html") else j + ".html")[:-5] if j else j
            if not j.endswith(".html") and nove == j:
                return False
            cil = d + "/" + ("" if nove == "index" else nove)
            self.send_response(302)   # ne 301 – prohlížeč by si ho pamatoval
            self.send_header("Location", cil + ("?" + p.query if p.query else ""))
            self.end_headers()
            return True
        def translate_path(self, path):
            f = super().translate_path(path)
            return f + ".html" if not os.path.exists(f) and os.path.isfile(f + ".html") else f
        def end_headers(self):   # lokálně vždy ověřit novou verzi – po buildu žádné staré soubory z cache prohlížeče
            self.send_header("Cache-Control", "no-cache")
            super().end_headers()
        def log_message(self, *a, **k):
            pass
    handler = functools.partial(Handler, directory=OUT)
    class Server(http.server.ThreadingHTTPServer):
        request_queue_size = 64   # výchozích 5 na Windows při načtení stránky (písma, ikony) občas odmítne spojení
    srv = Server(("127.0.0.1", port), handler)   # jen lokálně, nikdy 0.0.0.0
    print(f"Běží na http://127.0.0.1:{port}/  (jen tento počítač; ukončení Ctrl+C)", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


JAZYKY_NAZEV = {"cs": "Čeština", "sk": "Slovenčina", "en": "English", "de": "Deutsch"}
JAZYKY_BEZ_JIDEL = ("de", "en", "sk")   # hra Víc, nebo míň? (česká jídla a porce, engine kalorie.js česky) se v těchto jazycích nenabízí – stránka zůstane na přímé adrese
DRUHY_JAZYK = {"cs": "en", "de": "en", "en": "cs", "sk": "cs"}   # druhý jazyk v Nastavení (přepínač); jen s hotovou tabulkou překladu


def build_vse():
    """Web v jazyce z profilu do dist/ a v druhém jazyce (DRUHY_JAZYK) do dist/<jazyk>/ – PDF zpráv jen jednou (sdílené)."""
    global OUT, PRIMARNI_JAZYK, ALT_JAZYK
    _p = nacti_bezpecne("profil", {})
    PRIMARNI_JAZYK = str((_p.get("jazyk_webu") or {}).get("hodnota") or (_p.get("jazyk") or {}).get("hodnota") or "cs").lower()
    alt = DRUHY_JAZYK.get(PRIMARNI_JAZYK)
    # druhý jazyk jen u oficiálních jazyků (cs, de, en) a jen s hotovou tabulkou; jiný jazyk má web jen ve svém jazyce
    ma = lambda j: j == "cs" or os.path.isfile(os.path.join(ASSETS, "preklady", f"{j}.json"))
    ALT_JAZYK = alt if alt and ma(alt) and ma(PRIMARNI_JAZYK) else None
    build()
    if not ALT_JAZYK:
        return
    hlavni, OUT = OUT, os.path.join(OUT, ALT_JAZYK)
    global VYNUCENY_JAZYK
    try:
        VYNUCENY_JAZYK = ALT_JAZYK
        build()
    finally:
        OUT, VYNUCENY_JAZYK = hlavni, None
    alt_dir = os.path.join(hlavni, ALT_JAZYK)
    shutil.rmtree(os.path.join(alt_dir, "soubory"), ignore_errors=True)


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 2
    if argv[1] == "build":
        koren_ven = OUT
        build_vse()
        if PAMET is not None:
            sys.stdout.write(PAMET_ZNACKA + json.dumps({os.path.relpath(k, koren_ven).replace(os.sep, "/"): v for k, v in PAMET.items()},
                                                       ensure_ascii=False))
    elif argv[1] == "serve":
        serve(int(argv[argv.index("--port") + 1]) if "--port" in argv else 8765)
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
