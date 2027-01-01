"""Serverová část chatu v lokálním webu Evido: nahrání zprávy, začernění, kontrola uživatelem, návrhy akcí.

Zásada: Claude navrhuje, uživatel rozhoduje, server provádí – z pevného seznamu. Claude v chatu nesmí číst originály
(`dokumenty/`) ani nezkontrolované kopie (`pracovni/kontrola/`) – zákaz je v chat.py. Kopie se do
`pracovni/zacernene/`, odkud ji Claude smí číst, dostane jen po kliknutí uživatele „Schválit“.

Toky:
  nahrát → uloz_nahrany() (originál pod neutrálním názvem do dokumenty/prijato/) → zpracuj() (začernění bez Clauda:
  PDF s textem → text, fotka/sken → OCR navrhne obdélníky) → okno: u fotky podklad + návrhy, uživatel vypne, co má
  zůstat vidět, a přidá vlastní (vyber() → kopie se překreslí), u textu docernit() → schvalit() (podklady z*.jpg smaže)
  / nezpracovat(). Z Claude Code totéž přes zacernit.py obrazek → pridat_existujici() → web s ?kontrola=<id>
  navrh.py (Claude) → cekajici() (popis karty z dat, ne od Clauda) → provest() / vratit()
  fotka proužku → prouzek_nahrat() (odečet prouzek_foto.py, bez Clauda) → uživatel opraví a potvrdí → prouzek_zapsat()
"""
import io, json, os, re, secrets, shutil, subprocess, sys, threading, time
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spolecne import ROOT, CISLA_ZEME
import zacerneni

MAX_BAJTU = 25 * 1024 * 1024
MAX_STRAN = 20
PLATNOST_NAVRHU = 30 * 60   # s – starší návrh už neprovést
ID = re.compile(r"^[0-9A-Za-z_-]{6,40}$")
STITKY = {"leky": "léky a doplňky", "diagnozy": "diagnózy", "laborator": "laboratoř", "mereni": "měření", "plan": "plán",
          "ockovani": "očkování", "alergie": "alergie", "rodina": "rodinná anamnéza", "zakroky": "zákroky",
          "pripady": "potíže", "doporuceni": "doporučení", "lekari": "lékaři", "zpravy": "zprávy", "profil": "profil",
          "jidelnicek": "strava", "rizika": "rizika", "hodnoceni": "hodnocení", "prepisy": "přepisy zpráv", "cile": "cíle", "STAV": "poznámky"}
POZNAMKY = []        # rozhodnutí uživatele, která Claude dostane na začátku příští zprávy
_zamek = threading.Lock()
_zamky_id = {}


def _pod_zamkem(f):
    """Operace s jedním začerněním jedna po druhé (RLock: znovu() volá zpracuj() a nezpracovat())."""
    import functools
    @functools.wraps(f)
    def obal(zid, *a, **k):
        if not ID.match(str(zid or "")):   # neplatné id: funkce ho odmítne sama, zámek nezakládat
            return f(zid, *a, **k)
        with _zamek:
            z = _zamky_id.setdefault(str(zid), threading.RLock())
        with z:
            return f(zid, *a, **k)
    return obal


def _cesta(*c):
    return os.path.join(ROOT, *c)


def _druh_souboru(b):
    """Typ podle prvních bajtů (ne podle přípony ani hlavičky)."""
    if b[:5] == b"%PDF-":
        return "pdf"
    if b[:3] == b"\xff\xd8\xff":
        return "jpg"
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return "png"
    if b[4:8] == b"ftyp" and b[8:12] in (b"heic", b"heix", b"mif1", b"msf1", b"hevc", b"heim", b"heis"):
        return "heic"
    return None


# ===== stav pro okno =====
def stav():
    import zacerneni_obraz as zo
    tess = zo.tesseract()
    jazyky = zo.dostupne_jazyky(tess) if tess else set()
    zeme, novy = "CZ", True
    try:
        p = json.load(open(_cesta("data", "profil.json"), encoding="utf-8-sig"))
        zeme = str((p.get("zeme") or {}).get("hodnota") or "CZ").upper()
        novy = not (p.get("jazyk") or {}).get("hodnota")      # úvodní rozhovor ještě neproběhl → okno nabídne jazyk
    except (OSError, ValueError, AttributeError):
        pass
    return {"ocr": bool(tess), "ocr_chybi": [j for j in ("ces", "slk", "deu") if tess and j not in jazyky],
            "jmeno": bool(zacerneni.nacti_hashe()), "tisnove": CISLA_ZEME.get(zeme, {}).get("zachranka", "112"),
            "git": os.path.isdir(_cesta(".git")), "novy": novy}


# ===== nahrání a začernění =====
def uloz_nahrany(bajty):
    """Uloží originál pod neutrálním názvem (původní název souboru bývá jméno pacienta). → (id, None) / (None, chyba)"""
    if not 0 < len(bajty) <= MAX_BAJTU:
        return None, "Soubor je prázdný nebo větší než 25 MB."
    druh = _druh_souboru(bajty)
    if not druh:
        return None, "Soubor se nepodařilo načíst. Podporované jsou JPG, PNG, HEIC a PDF do 25 MB."
    zid = time.strftime("%Y-%m-%d_%H%M%S") + "_" + secrets.token_hex(2)
    os.makedirs(_cesta("dokumenty", "prijato"), exist_ok=True)
    nazev = f"{zid}.{druh}"
    with open(_cesta("dokumenty", "prijato", nazev), "wb") as f:
        f.write(bajty)
    os.makedirs(_cesta("pracovni", "kontrola", zid), exist_ok=True)
    _uloz_meta(zid, {"id": zid, "original": f"dokumenty/prijato/{nazev}", "druh": druh, "stav": "nahrano"})
    return zid, None


def _meta_cesta(zid, slozka="kontrola"):
    return _cesta("pracovni", slozka, zid, "meta.json")


def _uloz_meta(zid, meta, slozka="kontrola"):
    p = _meta_cesta(zid, slozka)
    with open(p + ".tmp", "w", encoding="utf-8") as f:   # celý soubor naráz – čtení nikdy nevidí půlku
        json.dump(meta, f, ensure_ascii=False)
    os.replace(p + ".tmp", p)


def meta(zid):
    if not ID.match(zid or ""):
        return None
    for slozka in ("kontrola", "zacernene"):
        try:
            return json.load(open(_meta_cesta(zid, slozka), encoding="utf-8"))
        except (OSError, ValueError):
            pass
    return None


@_pod_zamkem
def zpracuj(zid):
    """Začerní nahraný soubor (bez Clauda). Vrátí meta pro okno: strany, počty, varování, stav."""
    import zacerneni_obraz as zo
    m = meta(zid)
    if not m or m.get("stav") not in ("nahrano", "chybi_ocr", "kontrola"):
        return {"chyba": "Soubor už není k dispozici."}
    slozka = _cesta("pracovni", "kontrola", zid)
    hashe = zacerneni.nacti_hashe()
    tess = zo.tesseract()
    jazyky = [j for j in zo.JAZYKY if j in zo.dostupne_jazyky(tess)] if tess else []
    pocty, strany = Counter(), []
    orig = _cesta(*m["original"].split("/"))
    try:
        if m["druh"] == "pdf":
            from pypdf import PdfReader
            casti = []
            for i, s in enumerate(PdfReader(orig).pages, 1):
                if i > MAX_STRAN:
                    break
                t = (s.extract_text() or "").strip()
                if len(t) >= 40:
                    casti.append(("text", t))
                else:
                    from PIL import Image
                    obr = sorted(s.images, key=lambda x: len(x.data), reverse=True)
                    if obr:
                        casti.append(("obraz", Image.open(io.BytesIO(obr[0].data)).convert("RGB")))
                    else:   # strana jako kresba (vektor): bez textu i obrázku – vykreslit, umí-li to pypdfium2 (volitelné)
                        casti.append(_vykresli_pdf(orig, i - 1))
        else:
            casti = [("obraz", zo.otevri(orig))]
    except Exception:   # poškozený soubor – nic z něj neukazovat
        m["stav"] = "chyba"
        _uloz_meta(zid, m)
        return {"chyba": "Soubor se nepodařilo načíst. Podporované jsou JPG, PNG, HEIC a PDF do 25 MB."}
    if any(d == "obraz" for d, _ in casti) and not jazyky:
        m["stav"] = "chybi_ocr"
        _uloz_meta(zid, m)
        return _pro_okno(m)
    for n, (druh, obsah) in enumerate(casti, 1):
        if druh == "text":
            text, p = zacerneni.zacernit(obsah, hashe)
            open(os.path.join(slozka, f"s{n}.txt"), "w", encoding="utf-8").write(text)
            pocty += p
            strany.append({"n": n, "typ": druh, "pocty": dict(p)})
            continue
        elif druh == "obraz":
            # podklad (nezačerněný, ve čtecí poloze) + návrhy zakrytí; kopii s{n}.jpg kreslí _vykresli podle výběru
            # uživatele. Podklad leží jen v pracovni/kontrola/ (Claude ho číst nesmí) a schvalit() ho smaže.
            obsah, sl = zo.ocr_otocene(obsah, tess, jazyky)
            nv, p = zo.navrhy(sl, hashe)
            W, H = obsah.size
            zo.uloz(obsah, os.path.join(slozka, f"z{n}.jpg"))
            s = {"n": n, "typ": druh, "vlastni": [], "navrhy": [
                {"id": k, "druh": d, "zap": True, "box": [round(max(x0, 0) / W, 5), round(max(y0, 0) / H, 5),
                                                          round((min(x1, W) - max(x0, 0)) / W, 5), round((min(y1, H) - max(y0, 0)) / H, 5)]}
                for k, (x0, y0, x1, y1, d) in enumerate(nv)]}
            _vykresli(zid, s)
            pocty += p
            strany.append(s)
            continue
        else:
            continue
        pocty += p
        strany.append({"n": n, "typ": druh})
    if not strany:   # nic ke kontrole (strany jen jako kresba bez pypdfium2) – prázdnou kontrolu nejde schválit
        m["stav"] = "chyba"
        _uloz_meta(zid, m)
        return {"chyba": PDF_KRESBA}
    m.update(stav="kontrola", strany=strany, pocty=_spocti(strany),
             varovani=(["jazyky:" + ",".join(j for j in ("ces", "slk", "deu") if j not in jazyky)]
                       if any(s["typ"] == "obraz" for s in strany) and {"ces", "slk", "deu"} - set(jazyky) else [])
             + ([] if hashe else ["jmeno"]))
    _uloz_meta(zid, m)
    return _pro_okno(m)


def _spocti(strany):
    """Počty pro souhrn podle toho, co je opravdu zakryté: zapnuté návrhy, vlastní obdélníky, začernění v textu."""
    c = Counter()
    for s in strany:
        if "navrhy" in s:
            c.update(n["druh"] for n in s["navrhy"] if n.get("zap"))
            if s.get("vlastni"):
                c["ručně"] += len(s["vlastni"])
        else:
            c.update(s.get("pocty") or {})
    return dict(c)


def _vykresli(zid, s):
    """Začerněná kopie strany z podkladu: zapnuté návrhy + vlastní obdélníky uživatele (vše v poměru 0–1)."""
    import zacerneni_obraz as zo
    from PIL import Image
    slozka = _cesta("pracovni", "kontrola", zid)
    im = Image.open(os.path.join(slozka, f"z{s['n']}.jpg")).convert("RGB")
    W, H = im.size
    boxy = [n["box"] for n in s.get("navrhy", []) if n.get("zap")] + list(s.get("vlastni", []))
    obd = [(x * W, y * H, (x + w) * W, (y + h) * H) for x, y, w, h in boxy]
    zo.vykresli(im, obd).save(os.path.join(slozka, f"s{s['n']}.jpg"), "JPEG", quality=85)   # nový obrázek, bez EXIF


def _box(o):
    x, y, w, h = (min(max(float(v), 0.0), 1.0) for v in o)
    if w <= 0 or h <= 0:
        raise ValueError
    return [round(x, 5), round(y, 5), round(min(w, 1 - x), 5), round(min(h, 1 - y), 5)]


@_pod_zamkem
def vyber(zid, n, zap, vlastni):
    """Výběr uživatele na straně fotky: zap = {id návrhu: true/false}, vlastni = [[x, y, w, h], …] → nová kopie."""
    m = meta(zid)
    if not m or m.get("stav") != "kontrola":
        return "Kopie už není ke kontrole."
    s = next((x for x in m.get("strany", []) if x["n"] == n and "navrhy" in x), None)
    if not s:
        return "Strana neexistuje."
    if not isinstance(zap, dict) or not isinstance(vlastni, list) or len(vlastni) > 200:
        return "Špatný výběr."
    try:
        for nv in s["navrhy"]:
            if str(nv["id"]) in zap:
                nv["zap"] = bool(zap[str(nv["id"])])
        s["vlastni"] = [_box(o) for o in vlastni]
    except (TypeError, ValueError):
        return "Špatný obdélník."
    _vykresli(zid, s)
    m["pocty"] = _spocti(m["strany"])
    _uloz_meta(zid, m)
    return None


def _otoc_stranu(zid, s, smer):
    """Podklad strany i obdélníky (návrhy, vlastní) o 90°; úhel si strana pamatuje (znovuověření ho zopakuje)."""
    from PIL import Image
    p = _cesta("pracovni", "kontrola", zid, f"z{s['n']}.jpg")
    im = Image.open(p).convert("RGB")
    im.transpose(Image.Transpose.ROTATE_270 if smer == 1 else Image.Transpose.ROTATE_90).save(p, "JPEG", quality=95)
    # [x, y, w, h] v poměru 0–1: doprava (x, y) → (1 − y − h, x), doleva (x, y) → (y, 1 − x − w); šířka ↔ výška
    ot = (lambda b: [round(1 - b[1] - b[3], 5), b[0], b[3], b[2]]) if smer == 1 else (lambda b: [b[1], round(1 - b[0] - b[2], 5), b[3], b[2]])
    for x in s["navrhy"]:
        x["box"] = ot(x["box"])
    s["vlastni"] = [ot(o) for o in s.get("vlastni", [])]
    s["otoceni"] = (s.get("otoceni", 0) + 90 * smer) % 360


@_pod_zamkem
def otocit(zid, n, smer):
    """Otočení strany fotky o 90° (smer = 1 doprava, -1 doleva), když ji OCR nepostavilo správně: podklad, návrhy
    i vlastní obdélníky se otočí spolu, kopie se překreslí."""
    m = meta(zid)
    if not m or m.get("stav") != "kontrola":
        return "Kopie už není ke kontrole."
    s = next((x for x in m.get("strany", []) if x["n"] == n and "navrhy" in x), None)
    if not s or smer not in (1, -1):
        return "Stranu otočit nejde."
    _otoc_stranu(zid, s, smer)
    _vykresli(zid, s)
    _uloz_meta(zid, m)
    return None


@_pod_zamkem
def zaklad(zid, n):
    """Nezačerněný podklad strany – jen pro výběr v okně uživatele, jen dokud je kopie ke kontrole."""
    m = meta(zid)
    if not m or m.get("stav") != "kontrola" or not str(n).isdigit():
        return None
    p = _cesta("pracovni", "kontrola", zid, f"z{int(n)}.jpg")
    return open(p, "rb").read() if os.path.isfile(p) else None


def pridat_existujici(cesta):
    """Zpráva, která už je v osobní složce (Claude Code: zacernit.py obrazek) → položka ke kontrole. → (id, chyba)"""
    if not os.path.isabs(cesta) and not os.path.exists(cesta) and os.path.exists(os.path.join(ROOT, cesta)):
        cesta = os.path.join(ROOT, cesta)   # relativně k osobní složce (dokumenty/…)
    cesta = os.path.abspath(cesta)
    if not os.path.isfile(cesta):
        return None, "Soubor neexistuje."
    if os.path.commonpath([cesta, os.path.abspath(ROOT)]) != os.path.abspath(ROOT) or not os.path.isfile(cesta):
        return None, "Soubor musí být v osobní složce."
    with open(cesta, "rb") as f:
        druh = _druh_souboru(f.read(16))
    if not druh:
        return None, "Nepodporovaný soubor (JPG, PNG, HEIC, PDF)."
    zid = time.strftime("%Y-%m-%d_%H%M%S") + "_" + secrets.token_hex(2)
    os.makedirs(_cesta("pracovni", "kontrola", zid), exist_ok=True)
    _uloz_meta(zid, {"id": zid, "original": os.path.relpath(cesta, ROOT).replace(os.sep, "/"), "druh": druh,
                     "stav": "nahrano", "z": "claude-code"})
    return zid, None


def _pro_okno(m):
    return {"id": m["id"], "stav": m["stav"], "strany": m.get("strany", []), "souhrn": zacerneni.souhrn(Counter(m.get("pocty") or {})),
            "varovani": m.get("varovani", []), "druh": m.get("druh"), "znovu": bool(m.get("znovu"))}


@_pod_zamkem
def nahled(zid, n):
    """(obsah, content-type) začerněné strany – nikdy originál; jen ze složky kontrola/zacernene podle id."""
    m = meta(zid)
    if not m or not str(n).isdigit():
        return None, None
    s = next((x for x in m.get("strany", []) if x["n"] == int(n)), None)
    if not s:
        return None, None
    slozka = "zacernene" if m["stav"] == "schvaleno" else "kontrola"
    p = _cesta("pracovni", slozka, zid, f"s{n}." + ("jpg" if s["typ"] == "obraz" else "txt"))
    if not os.path.isfile(p):
        return None, None
    return open(p, "rb").read(), ("image/jpeg" if s["typ"] == "obraz" else "text/plain; charset=utf-8")


@_pod_zamkem
def docernit(zid, n, obdelniky=None, text=None):
    """Ruční dočernění: obdélníky [[x, y, w, h], …] v poměru 0–1 (obrázek), nebo text (všechny výskyty → [začerněno]).
    Jen přidává černou – nic nejde odkrýt."""
    m = meta(zid)
    if not m or m.get("stav") != "kontrola":
        return "Kopie už není ke kontrole."
    s = next((x for x in m.get("strany", []) if x["n"] == n), None)
    if not s:
        return "Strana neexistuje."
    p = _cesta("pracovni", "kontrola", zid, f"s{n}." + ("jpg" if s["typ"] == "obraz" else "txt"))
    if s["typ"] == "obraz" and "navrhy" in s:   # nový tvar: obdélníky se přidají k vlastním a kopie se překreslí
        if not isinstance(obdelniky, list) or not 0 < len(obdelniky) <= 200:
            return "Žádné obdélníky."
        try:
            s["vlastni"] = s.get("vlastni", []) + [_box(o) for o in obdelniky]
        except (TypeError, ValueError):
            return "Špatný obdélník."
        _vykresli(zid, s)
    elif s["typ"] == "obraz":
        from PIL import Image, ImageDraw
        if not isinstance(obdelniky, list) or not 0 < len(obdelniky) <= 200:
            return "Žádné obdélníky."
        im = Image.open(p).convert("RGB")
        k = ImageDraw.Draw(im)
        for o in obdelniky:
            try:
                x, y, w, h = (min(max(float(v), 0.0), 1.0) for v in o)
            except (TypeError, ValueError):
                return "Špatný obdélník."
            k.rectangle((x * im.width, y * im.height, (x + w) * im.width, (y + h) * im.height), fill=(0, 0, 0))
        im.save(p, "JPEG", quality=85)
    else:
        t = str(text or "").strip()
        if not 2 <= len(t) <= 500:
            return "Označte text k začernění."
        obsah = open(p, encoding="utf-8").read()
        if t not in obsah:
            return "Označený text jsem v kopii nenašel."
        open(p, "w", encoding="utf-8").write(obsah.replace(t, "[začerněno]"))
        s.setdefault("pocty", {})
        s["pocty"]["ručně"] = s["pocty"].get("ručně", 0) + obsah.count(t)
    m["rucne"] = m.get("rucne", 0) + 1   # počet ručních dočernění (ne režim „úplně ručně“ – to je bez_navrhu)
    m["pocty"] = _spocti(m.get("strany", []))
    _uloz_meta(zid, m)
    return None


PDF_KRESBA = ("Z tohoto PDF se nepodařilo získat stránky – nejsou v něm text ani obrázek, jen kresba. "
              "Vyfoťte nebo naskenujte papírovou zprávu, nebo doinstalujte čtení takových PDF (reference/instalace.md → pypdfium2).")


def _vykresli_pdf(orig, index):
    """Strana PDF jako obrázek (200 dpi) přes pypdfium2, je-li nainstalované; jinak („prazdna“, None)."""
    try:
        import pypdfium2 as pdfium
    except ImportError:
        return ("prazdna", None)
    doc = pdfium.PdfDocument(orig)
    try:
        return ("obraz", doc[index].render(scale=200 / 72).to_pil().convert("RGB"))
    finally:
        doc.close()


@_pod_zamkem
def schvalit(zid):
    """Uživatel kopii zkontroloval → přesun do pracovni/zacernene/ (tam ji Claude smí číst). → (meta, chyba)"""
    m = meta(zid)
    if not m or m.get("stav") != "kontrola" or not m.get("strany"):
        return None, "Kopie už není ke kontrole."
    for f in os.listdir(_cesta("pracovni", "kontrola", zid)):   # nezačerněné podklady nesmí ke Claudovi
        if re.fullmatch(r"z\d+\.jpg", f):
            os.remove(_cesta("pracovni", "kontrola", zid, f))
    shutil.rmtree(_cesta("pracovni", "kontrola", zid, "_puvodni"), ignore_errors=True)   # záloha při znovuověření
    cil = _cesta("pracovni", "zacernene", zid)
    shutil.rmtree(cil, ignore_errors=True)
    os.makedirs(os.path.dirname(cil), exist_ok=True)
    shutil.move(_cesta("pracovni", "kontrola", zid), cil)
    m["stav"] = "schvaleno"
    m["schvaleno_kdy"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    m.pop("znovu", None)
    _uloz_meta(zid, m, "zacernene")
    return m, None


@_pod_zamkem
def znovu(zid):
    """Znovuověření: schválenou kopii vrátí ke kontrole – z originálu znovu podklady a návrhy, dřívější výběr uživatele
    (vypnuté návrhy, vlastní obdélníky, ručně začerněný text) zůstane. Dřívější kopie se přesně zazálohuje
    (kontrola/<id>/_puvodni/) – „Přeskočit“ ji vrátí beze změny. → (meta pro okno, chyba)"""
    m = meta(zid)
    if not m or not ID.match(zid or ""):
        return None, "Zpráva neexistuje."
    if m.get("stav") == "kontrola":
        return _pro_okno(m), None
    if m.get("stav") == "nahrano":
        return None, "Zpráva se právě připravuje, chvilku strpení."
    if m.get("stav") != "schvaleno":
        return None, "Tuto zprávu znovu zkontrolovat nejde."
    if any(x["typ"] == "obraz" and "navrhy" not in x for x in m.get("strany", [])):
        return None, "Tuto zprávu začernila starší verze Evida – znovu zkontrolovat nejde. Nahrajte ji prosím znovu."
    if not os.path.isfile(_cesta(*m["original"].split("/"))):
        return None, "Originál už v osobní složce není – znovu zkontrolovat nejde."
    # zámek souborem: platí i mezi webem a `zacernit.py znovu`; zapomenutý (pád) po 10 minutách propadne
    zamek = _cesta("pracovni", f".znovu-{zid}.zamek")
    try:
        if os.path.isfile(zamek) and time.time() - os.path.getmtime(zamek) > 600:
            os.remove(zamek)
        os.close(os.open(zamek, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
    except FileExistsError:
        return None, "Zpráva se právě připravuje, chvilku strpení."
    try:
        m = meta(zid)   # stav znovu až pod zámkem – mezitím mohlo doběhnout jiné znovuověření
        if not m or m.get("stav") != "schvaleno":
            return (_pro_okno(m), None) if m and m.get("stav") == "kontrola" else (None, "Zpráva se právě připravuje, chvilku strpení.")
        stare = {x["n"]: x for x in m.get("strany", [])}
        slozka = _cesta("pracovni", "kontrola", zid)
        shutil.rmtree(slozka, ignore_errors=True)
        os.makedirs(os.path.dirname(slozka), exist_ok=True)
        shutil.move(_cesta("pracovni", "zacernene", zid), slozka)
        zaloha = os.path.join(slozka, "_puvodni")
        os.makedirs(zaloha)
        texty = {}
        for f in os.listdir(slozka):
            if f == "meta.json" or re.fullmatch(r"s\d+\.(jpg|txt)", f):
                shutil.copy2(os.path.join(slozka, f), os.path.join(zaloha, f))
            mt = re.fullmatch(r"s(\d+)\.txt", f)
            if mt:
                texty[int(mt.group(1))] = open(os.path.join(slozka, f), encoding="utf-8").read()
            if re.fullmatch(r"s\d+\.(jpg|txt)", f):
                os.remove(os.path.join(slozka, f))
        m["stav"] = "nahrano"
        m["znovu"] = True
        _uloz_meta(zid, m)
        r = zpracuj(zid)
        if r.get("chyba") or r.get("stav") != "kontrola":
            nezpracovat(zid)   # vrátit dřívější kopii
            return None, r.get("chyba") or "Zprávu se nepodařilo znovu připravit – dřívější kopie zůstala."
        m = meta(zid)
        hashe = zacerneni.nacti_hashe()
        for x in m.get("strany", []):
            if x["typ"] == "text" and x["n"] in texty:   # dřívější začerněný text (i ruční „[začerněno]“) + nová pravidla
                t, _ = zacerneni.zacernit(texty[x["n"]], hashe)
                open(os.path.join(slozka, f"s{x['n']}.txt"), "w", encoding="utf-8").write(t)
                x["pocty"] = (stare.get(x["n"]) or {}).get("pocty") or x.get("pocty") or {}
            if m.get("bez_navrhu") and "navrhy" in x:   # úplně ručně i při znovuověření – bez návrhů programu
                x["navrhy"] = []
            uhel = (stare.get(x["n"]) or {}).get("otoceni", 0)
            if "navrhy" in x and uhel:   # dřívější otočení uživatele – vlastní obdélníky jsou v otočené poloze
                for _ in range(uhel // 90):
                    _otoc_stranu(zid, x, 1)
        _obnov_vyber(zid, m, stare)
        m["pocty"] = _spocti(m["strany"])
        _uloz_meta(zid, m)
        return _pro_okno(m), None
    finally:
        try:
            os.remove(zamek)
        except OSError:
            pass


def _obnov_vyber(zid, m, stare):
    """Dřívější výběr na stejné strany (návrhy podle id – OCR téhož souboru je stejné) a nové kopie."""
    for s in m.get("strany", []):
        st = stare.get(s["n"])
        if not st or "navrhy" not in s:
            continue
        vyp = {x["id"] for x in st.get("navrhy", []) if not x.get("zap")}
        for x in s["navrhy"]:
            x["zap"] = x["id"] not in vyp
        s["vlastni"] = list(st.get("vlastni", []))
        _vykresli(zid, s)


@_pod_zamkem
def bez_navrhu(zid):
    """Úplně ručně: okno bez návrhů programu – uživatel zakryje všechno sám (fotka zůstane otočená podle OCR)."""
    m = meta(zid)
    if not m or m.get("stav") != "kontrola":
        return "Kopie už není ke kontrole."
    for s in m.get("strany", []):
        if "navrhy" in s:
            s["navrhy"] = []
            _vykresli(zid, s)
    m["pocty"] = _spocti(m["strany"])
    m["bez_navrhu"] = True
    _uloz_meta(zid, m)
    return None


NAHRADY = {"≤": "<=", "≥": ">=", "≈": "~", "≠": "!=", "→": "->", "←": "<-", "↑": "^", "↓": "v", "‰": " promile",
           "α": "alfa", "β": "beta", "γ": "gama", "δ": "delta", "μ": "u", "Ω": "Ohm", "✓": "ano", "✗": "ne", "×": "x",
           "−": "-", "–": "-", "—": "-", "„": '"', "“": '"', "”": '"', "‚": "'", "‘": "'", "’": "'", "…": "...", "ı": "i", "Œ": "OE", "œ": "oe"}
PISMO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "web_assets", "fonts", "IBMPlexSans-400-{}.woff2")


def _rozsirena(c):
    """Znak z rozšířené latinky (č, ř, ž, ľ, ő…) – písmo webu je rozdělené na latin a latin-ext."""
    k = ord(c)
    return 0x100 <= k <= 0x2AF or 0x1E00 <= k <= 0x1EFF


def _text_na_obrazky(text):
    """Začerněný text strany (s{n}.txt) → stránky A4 (150 dpi) jako obrázky: „[rodné číslo]“ apod. jako černý pruh se
    štítkem, ostatní text čitelně. Pro mobil, kde se textové strany PDF jinak neukážou. → [PIL.Image]"""
    from PIL import Image, ImageDraw, ImageFont
    W, H, OKRAJ, VEL, RADEK = 1240, 1754, 110, 26, 40
    pisma = {v: [ImageFont.truetype(PISMO.format(x), v) for x in ("latin", "latin-ext")] for v in (VEL, 18)}   # 18 = štítek
    for v in pisma:   # záloha pro znaky, které písmo webu nemá (≤ ≥ → α β …): systémové písmo, když je
        for jm in ("DejaVuSans.ttf", "arial.ttf", "Arial Unicode.ttf", "segoeui.ttf"):
            try:
                pisma[v].append(ImageFont.truetype(jm, v))
                break
            except OSError:
                pass
    def tvar(f, c):   # vykreslený znak jako bajty – shoda s „\ue000“ (soukromá oblast) = písmo znak nemá
        o = Image.new("L", (2 * VEL, 2 * VEL))
        ImageDraw.Draw(o).text((2, 2), c, font=f, fill=255)
        return o.tobytes()
    prazdny = {v: [tvar(f, "\ue000") for f in pisma[v]] for v in pisma}
    volba = {}
    def font(c, mala=False):
        v = 18 if mala else VEL
        if (c, v) not in volba:
            poradi = sorted(range(len(pisma[v])), key=lambda i: (i >= 2, i != (1 if _rozsirena(c) else 0)))
            volba[(c, v)] = next((pisma[v][i] for i in poradi if c.isspace() or tvar(pisma[v][i], c) != prazdny[v][i]), None)
        return volba[(c, v)]
    def znaky(t, mala=False):   # znak, který žádné písmo nemá → přepis („≤“ → „<=“), jinak „?“
        for c in t:
            if font(c, mala):
                yield c, font(c, mala)
            else:
                for z in NAHRADY.get(c, "?"):
                    yield z, font(z, mala) or pisma[18 if mala else VEL][0]
    def sirka(t, mala=False):
        return sum(f.getlength(c) for c, f in znaky(t, mala))
    def pis(x, y, t, mala=False, barva="black"):
        for c, f in znaky(t, mala):
            kr.text((x, y), c, font=f, fill=barva)
            x += f.getlength(c)
    znacka = re.compile(r"\[(" + "|".join(re.escape(z) for z in sorted(zacerneni.ZNACKY, key=len, reverse=True)) + r")\]")
    def casti(slovo):   # „[telefon].“ → [("telefon", True), (".", False)]; „[mmol/l]“ zůstane textem
        out, posl = [], 0
        for mt in znacka.finditer(slovo):
            if mt.start() > posl:
                out.append((slovo[posl:mt.start()], False))
            out.append((mt.group(1), True))
            posl = mt.end()
        if posl < len(slovo):
            out.append((slovo[posl:], False))
        return out
    def rozdel(t):   # slovo delší než řádek (URL…) → kusy po znacích
        kusy, kus = [], ""
        for c in t:
            if kus and sirka(kus + c) > W - 2 * OKRAJ:
                kusy.append(kus)
                kus = ""
            kus += c
        return kusy + [kus]
    stranky, im, kr, y = [], None, None, 0
    def nova():
        nonlocal im, kr, y
        im = Image.new("RGB", (W, H), "white")
        kr = ImageDraw.Draw(im)
        y = OKRAJ
        stranky.append(im)
    nova()
    mezera = sirka(" ")
    for odstavec in text.replace("\r", "").split("\n"):
        slova = []
        for sl in re.findall(r"(?:" + znacka.pattern.replace("\\[(", "\\[(?:", 1) + r"|[^\s\[]|\[)+", odstavec):   # „[rodné číslo],“ = jedno slovo
            slova += [sl] if znacka.search(sl) or sirka(sl) <= W - 2 * OKRAJ else rozdel(sl)
        if not slova:
            y += RADEK // 2
            continue
        x = OKRAJ
        for slovo in slova:
            cs = casti(slovo)
            w = sum(sirka(t, True) + 16 if z else sirka(t) for t, z in cs)
            if x > OKRAJ and x + w > W - OKRAJ:
                x, y = OKRAJ, y + RADEK
            if y + RADEK > H - OKRAJ:
                nova()
                x = OKRAJ
            for t, z in cs:
                if z:
                    kw = sirka(t, True) + 16
                    kr.rectangle((x, y + 4, x + kw, y + RADEK - 6), fill="black")
                    pis(x + 8, y + 9, t, True, "white")
                    x += kw
                else:
                    pis(x, y + 4, t)
                    x += sirka(t)
            x += mezera
        y += RADEK
    return stranky


def zacernena_kopie(soubor, cil):
    """Do mobilu místo originálu: schválená začerněná kopie zprávy s originálem `soubor` (fotky i textové strany jako
    obrázek se začerněným textem; jedna strana → JPG, víc → PDF) do složky `cil`. → název souboru, nebo None (zpráva nemá začerněné fotky)."""
    nalez = []
    try:
        ids = os.listdir(_cesta("pracovni", "zacernene"))
    except OSError:
        return None
    for zid in ids:
        m = meta(zid)
        if m and m.get("stav") == "schvaleno" and m.get("original") == soubor:
            nalez.append(m)
    if not nalez:
        return None
    m = max(nalez, key=lambda x: x["id"])
    from PIL import Image
    obr, jen_fotka = [], None
    for s in sorted(m.get("strany", []), key=lambda x: x["n"]):   # všechny strany v pořadí: fotky i začerněný text
        p = _cesta("pracovni", "zacernene", m["id"], f"s{s['n']}." + ("jpg" if s["typ"] == "obraz" else "txt"))
        if not os.path.isfile(p):
            continue
        if s["typ"] == "obraz":
            obr.append(Image.open(p).convert("RGB"))
            jen_fotka = p
        else:
            obr += _text_na_obrazky(open(p, encoding="utf-8").read())
    if not obr:
        return None
    os.makedirs(cil, exist_ok=True)
    zaklad = "zacernena_kopie_" + m["id"]   # ne jméno originálu – to často obsahuje jméno pacienta
    if len(obr) == 1 and jen_fotka:
        shutil.copyfile(jen_fotka, os.path.join(cil, zaklad + ".jpg"))   # kopie je už bez EXIF
        return zaklad + ".jpg"
    if len(obr) == 1:
        obr[0].save(os.path.join(cil, zaklad + ".jpg"), "JPEG", quality=85)
        return zaklad + ".jpg"
    obr[0].save(os.path.join(cil, zaklad + ".pdf"), "PDF", save_all=True, append_images=obr[1:], resolution=150,
                title="Kopie bez osobních údajů", author="", subject="", creator="Evido", producer="Evido")
    return zaklad + ".pdf"


def zacerneni_zpravy(zprava_id):
    """Začernění, ze kterého vznikla zpráva ze zpravy.json (podle originálu v „soubor“) → meta, nebo None."""
    try:
        zpr = next((z for z in json.load(open(_cesta("data", "zpravy.json"), encoding="utf-8-sig"))
                    if isinstance(z, dict) and z.get("id") == zprava_id), None)
    except (OSError, ValueError):
        return None
    if not zpr or not zpr.get("soubor"):
        return None
    nalez = []
    for slozka in ("kontrola", "zacernene"):
        try:
            ids = os.listdir(_cesta("pracovni", slozka))
        except OSError:
            continue
        for zid in ids:
            m = meta(zid)
            if m and m.get("original") == zpr["soubor"] and m.get("stav") in ("kontrola", "schvaleno"):
                nalez.append(m)
    return max(nalez, key=lambda m: m["id"]) if nalez else None


@_pod_zamkem
def nezpracovat(zid):
    m = meta(zid)
    zaloha = _cesta("pracovni", "kontrola", zid, "_puvodni")
    if m and m.get("stav") != "schvaleno" and os.path.isdir(zaloha):
        # znovuověření přeskočeno → přesně dřívější schválená kopie (záloha), nic z nového výběru
        cil = _cesta("pracovni", "zacernene", zid)
        shutil.rmtree(cil, ignore_errors=True)
        shutil.move(zaloha, cil)
        shutil.rmtree(_cesta("pracovni", "kontrola", zid), ignore_errors=True)
        return None
    if m and m.get("stav") == "kontrola" and m.get("schvaleno_kdy"):   # jednou schválenou zprávu nikdy nemazat
        schvalit(zid)
        return None
    if m and m.get("stav") != "schvaleno":
        shutil.rmtree(_cesta("pracovni", "kontrola", zid), ignore_errors=True)
    return None


def otevrit_slozku(zid):
    p = _cesta("pracovni", "kontrola", zid)
    if ID.match(zid or "") and os.path.isdir(p) and hasattr(os, "startfile"):
        os.startfile(p)
        return None
    return "Složku se nepodařilo otevřít."


def zprava_pro_clauda(m):
    """Pokyn pro Clauda ke zpracování schválené kopie (cesty od kořene repozitáře, mimo něj absolutní)."""
    import chat
    try:
        data = os.path.relpath(ROOT, chat.REPO)
    except ValueError:
        data = ".."
    data = (ROOT if data.startswith("..") else data).replace(os.sep, "/")
    soubory = ", ".join(f"{data}/pracovni/zacernene/{m['id']}/s{s['n']}." + ("jpg" if s["typ"] == "obraz" else "txt")
                        for s in m["strany"])
    return ("Nová zpráva od lékaře ke zpracování. Uživatel zkontroloval začerněnou kopii: " + soubory + ". "
            f"Originál je uložený jako {m['original']} – NEOTEVÍREJ ho; do zpravy.json ho zapiš jako „soubor“. "
            "Zpracuj podle reference/zpravy.md (přepis do prepisy/, zapis.py; čísla přečtená z obrázku ukaž uživateli "
            "v krátké tabulce k ověření). Značky [jméno], [rodné číslo] apod. nedohledávej ani nedoplňuj.")


# ===== návrhy akcí (navrh.py) =====
def _navrh_cesta(nid):
    return _cesta("pracovni", "navrhy", nid + ".json")


def _nacti_navrh(nid):
    if not ID.match(nid or ""):
        return None
    try:
        return json.load(open(_navrh_cesta(nid), encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _uloz_navrh(n):
    with open(_navrh_cesta(n["id"]), "w", encoding="utf-8") as f:
        json.dump(n, f, ensure_ascii=False)


def _git(*args):
    return subprocess.run(["git", "-C", ROOT, *args], capture_output=True, text=True, encoding="utf-8", errors="replace")


def _popis_zaznamu(soubor, x):
    nazev = next((str(x[k]) for k in ("nazev", "parametr", "latka", "co", "typ", "pribuzny") if x.get(k)), str(x.get("id")))
    kdy = str(x.get("datum") or x.get("od") or "")[:10]
    return nazev[:80] + (f" ({kdy})" if kdy else "")


def _karta(n):
    """Popis karty sestavený z dat (ne z textu Clauda)."""
    if n["akce"] == "ulozit":
        zmeny = [l[3:].strip().strip('"') for l in _git("status", "--porcelain").stdout.splitlines() if l.strip()]
        stitky = sorted({STITKY.get(os.path.splitext(os.path.basename(z))[0] if z.startswith("data/") else z.split("/")[0], "ostatní")
                         for z in zmeny})
        if not zmeny:
            return None
        return {"id": n["id"], "akce": "ulozit", "nadpis": "Claude chce: Uložit změny do historie dat",
                "radky": ["Změněno: " + ", ".join(stitky)], "dusledek": "Jde vrátit zpět.",
                "hlavni": "Uložit", "vedlejsi": "Ne, teď ne", "pozor": False}
    if n["akce"] == "smazat":
        try:
            data = json.load(open(_cesta("data", n["soubor"] + ".json"), encoding="utf-8-sig"))
            x = next(x for x in data if isinstance(x, dict) and str(x.get("id")) == n["zaznam"])
        except (OSError, ValueError, StopIteration):
            return None
        popis = _popis_zaznamu(n["soubor"], x)
        kratce = popis.split(" (")[0][:40]
        return {"id": n["id"], "akce": "smazat", "nadpis": "Claude chce: Smazat záznam",
                "radky": [f"{popis} – {STITKY.get(n['soubor'], n['soubor'])}"],
                "dusledek": "Záznam zmizí z webu. Hned potom ho jde vrátit zpět.",
                "hlavni": f"Smazat „{kratce}“", "vedlejsi": "Nechat", "pozor": True}
    return None


def cekajici(od):
    """Karty návrhů vzniklých od času `od` (jedna odpověď Clauda)."""
    slozka = _cesta("pracovni", "navrhy")
    karty = []
    for f in sorted(os.listdir(slozka)) if os.path.isdir(slozka) else []:
        n = _nacti_navrh(f[:-5]) if f.endswith(".json") else None
        if n and n.get("stav") == "ceka" and n.get("cas", 0) >= od - 1:
            k = _karta(n)
            if k:
                karty.append(k)
            else:
                n["stav"] = "neplatny"
                _uloz_navrh(n)
    return karty[-1:]   # jedna čekající karta naráz


def zrusit_cekajici():
    """Uživatel místo kliknutí napsal zprávu → čekající návrhy se neprovedou (Claude se to dozví)."""
    slozka = _cesta("pracovni", "navrhy")
    for f in os.listdir(slozka) if os.path.isdir(slozka) else []:
        n = _nacti_navrh(f[:-5]) if f.endswith(".json") else None
        if n and n.get("stav") == "ceka":
            n["stav"] = "ne"
            _uloz_navrh(n)
            POZNAMKY.append("Uživatel tvůj návrh neschválil (napsal další zprávu) – neprovedeno.")


def _prestav_web():
    web = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web.py")
    threading.Thread(target=lambda: subprocess.run([sys.executable, "-I", "-X", "utf8", web, "build"], cwd=os.path.dirname(ROOT),
                                                   capture_output=True), daemon=True).start()


def provest(nid, ano):
    """→ {"ok", "text", "zpet"} nebo {"chyba"}"""
    with _zamek:
        n = _nacti_navrh(nid)
        if n and n.get("stav") not in (None, "ceka"):
            return {"chyba": "Tohle už je vyřízené."}
        if not n or time.time() - n.get("cas", 0) > PLATNOST_NAVRHU:
            return {"chyba": "Vypršelo – Claude se zeptá znovu, bude-li to potřeba."}
        if not ano:
            n["stav"] = "ne"
            _uloz_navrh(n)
            POZNAMKY.append(f"Uživatel návrh ({n['akce']}) odmítl – neprovedeno.")
            return {"ok": True, "text": "Neprovedeno – rozhodli jste se nechat."}
        if n["akce"] == "ulozit":
            _git("add", "-A")
            r = _git("commit", "-q", "-m", "Chat: uložení změn dat")
            if r.returncode and "nothing to commit" not in r.stdout + r.stderr:
                return {"chyba": "Nepovedlo se: " + (r.stderr or r.stdout).strip()[-200:]}
            n["stav"] = "provedeno"
            _uloz_navrh(n)
            POZNAMKY.append("Uživatel povolil uložení změn do historie dat – uloženo.")
            return {"ok": True, "text": "Uloženo."}
        if n["akce"] == "smazat":
            p = _cesta("data", n["soubor"] + ".json")
            try:
                data = json.load(open(p, encoding="utf-8-sig"))
            except (OSError, ValueError):
                return {"chyba": "Nepovedlo se: soubor s daty nejde přečíst."}
            zbytek = [x for x in data if not (isinstance(x, dict) and str(x.get("id")) == n["zaznam"])]
            if len(zbytek) == len(data):
                return {"chyba": "Nepovedlo se: záznam už neexistuje."}
            git = os.path.isdir(_cesta(".git"))
            if git and _git("status", "--porcelain").stdout.strip():   # dosavadní změny zvlášť – vrácení vrátí jen smazání
                _git("add", "-A")
                _git("commit", "-q", "-m", "Chat: stav před smazáním záznamu")
            from spolecne import uloz
            uloz(n["soubor"], zbytek)
            if git:
                _git("add", "-A")
                _git("commit", "-q", "-m", f"Chat: smazán záznam {n['soubor']}/{n['zaznam']}")
                n["commit"] = _git("rev-parse", "HEAD").stdout.strip()
            n["stav"] = "provedeno"
            _uloz_navrh(n)
            _prestav_web()
            POZNAMKY.append(f"Uživatel povolil smazání záznamu {n['soubor']}/{n['zaznam']} – smazáno.")
            return {"ok": True, "text": "Smazáno. Web se přestavuje.", "zpet": bool(n.get("commit"))}
    return {"chyba": "Neznámá akce."}


def vratit(nid):
    with _zamek:
        n = _nacti_navrh(nid)
        if not n or n.get("stav") != "provedeno" or not n.get("commit"):
            return {"chyba": "Vrátit už nejde."}
        r = _git("revert", "--no-edit", n["commit"])
        if r.returncode:
            return {"chyba": "Nepovedlo se vrátit: " + (r.stderr or r.stdout).strip()[-200:]}
        n["stav"] = "vraceno"
        _uloz_navrh(n)
        _prestav_web()
        POZNAMKY.append(f"Uživatel smazání záznamu {n['soubor']}/{n['zaznam']} vrátil zpět – záznam je znovu v datech.")
        return {"ok": True, "text": "Vráceno zpět. Web se přestavuje."}


def vezmi_poznamky():
    with _zamek:
        p = list(POZNAMKY)
        POZNAMKY.clear()
    return p


# ===== močový proužek z fotky (prouzek_foto.py – bez Clauda) =====
# Fotka proužku nemá osobní údaje, nezačerňuje se. Zůstává v pracovni/prouzky/ (Claude ji číst nesmí – chat.py);
# odečet běží programově na tomto počítači, Claude dostane až hodnoty potvrzené uživatelem.
def _prouzek_cesta(pid, *c):
    return _cesta("pracovni", "prouzky", pid, *c)


def _prouzek_meta(pid):
    if not ID.match(pid or ""):
        return None
    try:
        return json.load(open(_prouzek_cesta(pid, "meta.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return None


def prouzek_nahrat(bajty):
    """Uloží fotku proužku, odečte ji a vrátí návrh pro okno: {id, datum, polozky, varovani} / {chyba}."""
    import prouzek, prouzek_foto
    if not 0 < len(bajty) <= MAX_BAJTU:
        return {"chyba": "Soubor je prázdný nebo větší než 25 MB."}
    druh = _druh_souboru(bajty)
    if druh not in ("jpg", "png", "heic"):
        return {"chyba": "Proužek pošlete jako fotku (JPG, PNG nebo HEIC)."}
    pid = time.strftime("%Y-%m-%d_%H%M%S") + "_" + secrets.token_hex(2)
    os.makedirs(_prouzek_cesta(pid), exist_ok=True)
    foto = _prouzek_cesta(pid, "foto." + druh)
    with open(foto, "wb") as f:
        f.write(bajty)
    try:
        v = prouzek_foto.odecti(foto)
    except Exception as e:   # poškozená fotka apod. – okno dostane srozumitelnou chybu, ne pád serveru
        return {"chyba": f"Fotku se nepodařilo přečíst ({type(e).__name__})."}
    if v.get("obraz") is not None:
        prouzek_foto.kontrolni_obrazek(v, _prouzek_cesta(pid, "kontrola.jpg"))   # nová kopie, bez EXIF
    if "chyba" in v:
        return {"chyba": v["chyba"], "id": pid, "nahled": os.path.isfile(_prouzek_cesta(pid, "kontrola.jpg"))}
    jaz = prouzek.jazyk()
    def slovo(h):   # popisek volby: slovo v jazyce uživatele, čísla s desetinnou čárkou (kromě angličtiny)
        if h in ("neg", "stopy", "poz", "norm"):
            return prouzek.SLOVA[jaz].get(h, h)
        return h if jaz == "en" else re.sub(r"(\d)\.(\d)", r"\1,\2", h)

    def poradi(h):   # spojené varianty stupnice seřadit: neg/norm → stopy → 1+ … 4+ / čísla vzestupně → poz
        pevne = {"neg": -2, "norm": -2, "stopy": -1, "poz": 1e9}
        if h in pevne:
            return pevne[h]
        m = re.match(r"\d+(?:[.,]\d+)?", h)
        return float(m.group(0).replace(",", ".")) if m else 1e8
    polozky = []
    for x in v["vysledky"]:
        moznosti = []
        for var in prouzek_foto.STUPNE[x["klic"]]:
            for h in var:
                if h not in moznosti:
                    moznosti.append(h)
        moznosti.sort(key=poradi)
        polozky.append({"klic": x["klic"], "nazev": prouzek.NAZVY[jaz][x["klic"]], "hodnota": x["hodnota"],
                        "jiste": x["jiste"], "moznosti": [[h, slovo(h)] for h in moznosti]})
    meta = {"id": pid, "datum": v.get("datum"), "profil": v["profil"], "polozky": polozky, "stav": "odecteno"}
    with open(_prouzek_cesta(pid, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, ensure_ascii=False)
    return {"id": pid, "datum": v.get("datum") or time.strftime("%Y-%m-%d"), "polozky": polozky,
            "varovani": v.get("varovani", []), "nahled": True}


def prouzek_nahled(pid):
    if not _prouzek_meta(pid) and not (ID.match(pid or "") and os.path.isfile(_prouzek_cesta(pid, "kontrola.jpg"))):
        return None
    p = _prouzek_cesta(pid, "kontrola.jpg")
    return open(p, "rb").read() if os.path.isfile(p) else None


def prouzek_zapsat(pid, datum, hodnoty):
    """Uživatel hodnoty potvrdil (případně opravil) → prouzek.py zapsat. Hodnoty jen z možností odečtu."""
    import prouzek
    with _zamek:
        m = _prouzek_meta(pid)
        if not m or m.get("stav") != "odecteno":
            return {"chyba": "Tohle už je vyřízené."}
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(datum or "")):
            return {"chyba": "Zadejte datum odběru."}
        if not isinstance(hodnoty, dict):
            return {"chyba": "Chybí hodnoty."}
        args = []
        for x in m["polozky"]:
            h = hodnoty.get(x["klic"])
            if h is None or h == "":
                continue   # políčko, které uživatel vynechal (nečitelné), se nezapíše
            if h not in [o[0] for o in x["moznosti"]]:
                return {"chyba": "Neplatná hodnota."}
            args.append(f"{x['klic']}={h}")
        if not args:
            return {"chyba": "Není co zapsat."}
        git = os.path.isdir(_cesta(".git"))
        if git and _git("status", "--porcelain").stdout.strip():   # dosavadní změny zvlášť – vrácení vrátí jen proužek
            _git("add", "-A")
            _git("commit", "-q", "-m", "Chat: stav před zápisem proužku")
        nastroj = os.path.join(os.path.dirname(os.path.abspath(__file__)), "prouzek.py")
        cas = time.strftime("%H:%M")
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", nastroj, "zapsat", datum, *args, "--cas", cas,
                            "--znacka", m.get("profil", "").upper().replace("URS", "URS-"), "--poznamka",
                            {"cs": "odečteno z fotky", "sk": "odčítané z fotky", "de": "vom Foto abgelesen"}.get(prouzek.jazyk(), "read from a photo"),
                            "--bez-webu"], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           cwd=os.path.dirname(ROOT), env={**os.environ, "EVIDO_ROOT": ROOT})
        if r.returncode:
            return {"chyba": "Nepovedlo se zapsat: " + (r.stdout + r.stderr).strip()[-200:]}
        n = {"id": "prouzek_" + pid, "akce": "prouzek", "soubor": "laborator", "zaznam": f"proužek {datum}",
             "stav": "provedeno", "cas": time.time()}
        if git:
            _git("add", "-A")
            _git("commit", "-q", "-m", f"Chat: močový proužek z fotky {datum}")
            n["commit"] = _git("rev-parse", "HEAD").stdout.strip()
        os.makedirs(_cesta("pracovni", "navrhy"), exist_ok=True)
        _uloz_navrh(n)
        m["stav"] = "zapsano"
        with open(_prouzek_cesta(pid, "meta.json"), "w", encoding="utf-8") as f:
            json.dump(m, f, ensure_ascii=False)
        _prestav_web()
        souhrn = [l for l in r.stdout.splitlines() if l.strip()]
        POZNAMKY.append(f"Uživatel zapsal domácí močový proužek z fotky ({datum}, odečet programem, hodnoty potvrdil): "
                        + " ".join(args) + ". " + " ".join(souhrn[-3:])
                        + " Výklad podle reference/prouzky.md (orientační, pozitivní nález ověřit v laboratoři).")
        return {"ok": True, "text": souhrn[0] if souhrn else "Zapsáno.", "zpet": bool(n.get("commit"))}
