"""Začernění osobních údajů v textu lékařských zpráv dřív, než ho uvidí AI (používá pdf_text.py a zacernit.py).

Zakrývá vzory (rodné číslo CZ/SK, číslo pojištěnce, IBAN, telefon, e-mail, adresu za slovy „bytem“, „bydliště“ …,
datum narození za „nar.“, „geb.“ …) a jméno a adresu uživatele. Ty se poznají podle solených hashů slov uložených
v osobní složce (`zacerneni.json`, vytvoří `zacernit.py nastavit`) – čitelné jméno ani adresa nikde uložené nejsou.
Zakrytý údaj nahradí značka v hranatých závorkách: [rodné číslo], [jméno], [adresa] …
"""
import hashlib, json, os, re, secrets, unicodedata
from collections import Counter

SOUBOR = "zacerneni.json"
ITERACE = 1000            # pbkdf2 na slovo – zpomalí zkoušení slovníku jmen, text zprávy zpracuje do vteřiny
MIN_DELKA = 3             # kratší slova se nehashují (čísla domů, předložky)
SAMOHLASKY = "aeiouy"

ZNACKA = re.compile(r"\[[^\[\]\n]{1,30}\]")   # už zakryté / „[?]“ – do nich se nesahá

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}")
IBAN = re.compile(r"\b[A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]{4}){2,7}(?:[ ]?[A-Z0-9]{1,3})?\b")
# rodné číslo CZ/SK: RRMMDD/XXX(X); měsíc +50 ženy, +20/+70 od 2004; i bez lomítka a i když za ním hned pokračuje text
RC = re.compile(r"(?<!\d)(\d{2})([0-35-8]\d)([0-3]\d)(\s?/\s?|)(\d{3,4})(?!\d)")
POJ_POPIS = re.compile(r"(?i:(č(?:íslo|\.)\s*pojištěnce|č(?:íslo|\.)\s*poistenca|číslo\s+pojistky|"
                       r"(?:Kranken)?versichertennummer|Vers\.?-Nr\.?|KVNR))(\s*[:.]?\s*)([A-Z0-9](?:[A-Z0-9-]|[ ]?/[ ]?){4,18}[A-Z0-9])(?![\w/])")
KVNR = re.compile(r"\b[A-Z]\d{9}\b")   # DE Krankenversichertennummer
TELEFON = re.compile(r"(?<![\w+])(?:\+|00)(?:420|421|49)[ /-]?\(?\d{1,4}\)?(?:[ /-]?\d){5,10}(?!\d)"
                     r"|(?<![\d,.\w/])(?:[2-7]\d{2}[ ]?\d{3}[ ]?\d{3}|0\d{3}[ ]?\d{3}[ ]?\d{3})(?![\d,.]\d|\w)")
_DATUM = (r"(?:\d{1,2}\.\s?\d{1,2}\.\s?(?:\d{4}|\d{2})|\d{4}-\d{2}-\d{2}|\d{1,2}\.\s?[^\W\d_]{3,}\s\d{4}|"
          r"\d{1,2}/\d{1,2}/\d{4}|\d{4})")
NAROZENI = re.compile(r"(?i)\b(nar\.|narozen[aáý]?|datum\s+narození|dátum\s+narodenia|narodený|narodená|"
                      r"geb\.|geboren(?:\s+am)?|Geburtsdatum)(\s*[:.]?\s*)(" + _DATUM + r")(?!\d)")
ADRESA_RADEK = re.compile(r"(?im)\b(bytem|bydliště|bydlisko|trvalý\s+pobyt|trvalé\s+bydlisko|adresa|Anschrift|Adresse|Wohnort)\b"
                          r"(\s*[:.,-]?\s*)(\S[^\n]*)$")
SLOVO = re.compile(r"[^\W\d_]+")


def normalizuj(slovo):
    """Malá písmena bez diakritiky („Vzorový“ → „vzorovy“)."""
    s = unicodedata.normalize("NFKD", slovo.lower())
    return "".join(c for c in s if not unicodedata.combining(c))


def _hash(sul, slovo):
    return hashlib.pbkdf2_hmac("sha256", slovo.encode("utf-8"), bytes.fromhex(sul), ITERACE).hex()


def _tvary(slovo):
    """Normalizovaná slova k uložení: celé slovo a kmen bez koncové samohlásky (Vzorový → vzorovy, vzorov)."""
    n = normalizuj(slovo)
    if len(n) < MIN_DELKA:
        return set()
    tvary = {n}
    if n[-1] in SAMOHLASKY and len(n) - 1 >= 4:
        tvary.add(n[:-1])
    return tvary


def vytvor_hashe(jmena, adresy, sul=None):
    """Z textů (jméno, příjmení / ulice, obec) vrátí slovník se solenými hashi slov – bez čitelných hodnot."""
    sul = sul or secrets.token_hex(16)
    def hashe(texty):
        slova = set()
        for t in texty:
            for s in SLOVO.findall(t or ""):
                slova |= _tvary(s)
        return sorted(_hash(sul, s) for s in slova)
    return {"verze": 1, "sul": sul, "iterace": ITERACE, "jmeno": hashe(jmena), "adresa": hashe(adresy)}


def cesta(slozka=None):
    if slozka is None:
        from spolecne import ROOT
        slozka = ROOT
    return os.path.join(slozka, SOUBOR)


def uloz_hashe(data, slozka=None):
    p = cesta(slozka)
    with open(p + ".tmp", "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, indent=1)
        f.write("\n")
    os.replace(p + ".tmp", p)
    return p


def nacti_hashe(slozka=None):
    """Hashe z osobní složky, nebo None (ještě nenastaveno)."""
    p = cesta(slozka)
    if not os.path.isfile(p):
        return None
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def _uvnitr(spany, a, b):
    return any(x <= a and b <= y for x, y in spany)


def _zakryj_slova(text, hashe, pocty):
    """Slova, jejichž hash (celé slovo nebo bez 1–3 koncových písmen – skloňování) je v hashích → [jméno]/[adresa]."""
    if not hashe:
        return text
    sul = hashe["sul"]
    sady = {"jméno": set(hashe.get("jmeno", [])), "adresa": set(hashe.get("adresa", []))}
    znacky = [m.span() for m in ZNACKA.finditer(text)]
    cache = {}
    def druh(slovo):
        n = normalizuj(slovo)
        if n in cache:
            return cache[n]
        vysledek = None
        for ubrat in range(0, 4):
            if len(n) - ubrat < MIN_DELKA:
                break
            h = _hash(sul, n[:len(n) - ubrat])
            for nazev, sada in sady.items():
                # u adresy méně skloňování (nejvýš 2 písmena, kmen aspoň 4) – obec „Testov“ nesmí zakrýt „testovací“
                if h in sada and (nazev == "jméno" or ubrat == 0 or (ubrat <= 2 and len(n) - ubrat >= 4)):
                    vysledek = nazev
                    break
            if vysledek:
                break
        cache[n] = vysledek
        return vysledek
    vystup, posl = [], 0
    for m in SLOVO.finditer(text):
        if len(m.group()) < MIN_DELKA or _uvnitr(znacky, *m.span()):
            continue
        d = druh(m.group())
        if d:
            vystup.append(text[posl:m.start()] + f"[{d}]")
            posl = m.end()
            pocty[d] += 1
    vystup.append(text[posl:])
    text = "".join(vystup)
    # číslo domu za ulicí a PSČ před obcí patří k adrese
    text = re.sub(r"\[adresa\](\s+\d+[a-zA-Z]?(?:/\d+[a-zA-Z]?)?)\b", "[adresa]", text)
    text = re.sub(r"(?<!\d)\d{3}\s?\d{2}\s+\[adresa\]", "[adresa]", text)
    return text


def _platne_rc(m):
    """Bez lomítka jen platné rodné číslo (datum, u 10 číslic dělitelnost 11) – jinak to může být číslo vzorku."""
    if m.group(4).strip():
        return True
    mesic, den = int(m.group(2)), int(m.group(3))
    if mesic > 50:
        mesic -= 50
    if mesic > 20:
        mesic -= 20
    if not (1 <= mesic <= 12 and 1 <= den <= 31):
        return False
    cislo = m.group(1) + m.group(2) + m.group(3) + m.group(5)
    if len(cislo) == 9:
        return int(m.group(1)) < 54   # devítimístná čísla jen do roku 1953
    zbytek = int(cislo[:9]) % 11
    return int(cislo) % 11 == 0 or (zbytek == 10 and cislo[-1] == "0")


def zacernit(text, hashe=None):
    """Vrátí (začerněný text, Counter počtů podle druhu). hashe = výsledek nacti_hashe() (None = jméno a adresu
    uživatele nezakrývat, jen vzory)."""
    pocty = Counter()

    def nahrad(vzor, znacka, txt, skupina=None, podminka=None):
        def f(m):
            if podminka and not podminka(m):
                return m.group()
            pocty[znacka] += 1
            if skupina is None:
                return f"[{znacka}]"
            return m.group()[:m.start(skupina) - m.start()] + f"[{znacka}]" + m.group()[m.end(skupina) - m.start():]
        return vzor.sub(f, txt)

    text = nahrad(EMAIL, "e-mail", text)
    text = nahrad(IBAN, "IBAN", text)
    text = nahrad(POJ_POPIS, "číslo pojištěnce", text, skupina=3)
    text = nahrad(RC, "rodné číslo", text, podminka=_platne_rc)
    text = nahrad(KVNR, "číslo pojištěnce", text)
    text = nahrad(NAROZENI, "datum narození", text, skupina=3)
    text = nahrad(TELEFON, "telefon", text)
    text = nahrad(ADRESA_RADEK, "adresa", text, skupina=3)
    text = _zakryj_slova(text, hashe, pocty)
    return text, pocty


def souhrn(pocty):
    """„zakryto: 2× jméno, 1× rodné číslo“ – jen počty, nikdy hodnoty."""
    if not pocty:
        return "zakryto: nic"
    return "zakryto: " + ", ".join(f"{n}× {d}" for d, n in sorted(pocty.items(), key=lambda x: (-x[1], x[0])))
