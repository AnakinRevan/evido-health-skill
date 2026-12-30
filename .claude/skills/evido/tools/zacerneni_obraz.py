"""Začernění osobních údajů na fotkách a skenech zpráv dřív, než je uvidí AI (používá zacernit.py obrazek).

Postup: lokální OCR (Tesseract, běží jen v počítači) přečte obrázek i s polohou každého slova → na přečtený text se
použijí stejná pravidla jako u PDF s textem (zacerneni.py) → na místa nálezů se do KOPIE obrázku nakreslí černé
obdélníky. Originál zůstává beze změny; kopie se ukládá nově, bez metadat EXIF (poloha GPS z mobilu, model telefonu).

Slabé místo: co OCR přečte špatně, to pravidla nepoznají. Proto se ze skenu navíc preventivně zakryjí dlouhá čísla
a nejistě přečtená čísla a výsledek si má uživatel prohlédnout sám, než ho Claude přečte.
"""
import glob, io, os, re, shutil, subprocess, tempfile
from collections import Counter

import zacerneni

JAZYKY = ("ces", "slk", "deu", "eng")
PRIPONY = (".jpg", ".jpeg", ".png", ".heic", ".heif", ".tif", ".tiff", ".bmp", ".webp")
MAXPX = 2400          # výstup: delší strana (stačí na čtení, menší soubor)
NEJISTE_CONF = 40     # OCR jistota pod touto hranicí + aspoň 5 číslic → zakrýt preventivně


def tesseract():
    """Cesta k programu tesseract, nebo None."""
    kandidati = [shutil.which("tesseract"),
                 os.path.expandvars(r"%ProgramFiles%\Tesseract-OCR\tesseract.exe"),
                 os.path.expandvars(r"%ProgramFiles(x86)%\Tesseract-OCR\tesseract.exe"),
                 os.path.expandvars(r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe"),
                 "/opt/homebrew/bin/tesseract", "/usr/local/bin/tesseract", "/usr/bin/tesseract"]
    return next((p for p in kandidati if p and "%" not in p and os.path.isfile(p)), None)


def dostupne_jazyky(tess):
    r = subprocess.run([tess, "--list-langs"], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return {l.strip() for l in (r.stdout + r.stderr).splitlines()[1:] if re.fullmatch(r"[a-z_]{3,}", l.strip())}


NAVOD = """Chybí lokální OCR Tesseract{co}. Nainstalujte ho (jednou, spouští uživatel sám):
  Windows:  winget install --id tesseract-ocr.tesseract   – v instalátoru u „Additional language data“
            zaškrtněte Czech, Slovak a German (případně stáhněte ces/slk/deu.traineddata
            z github.com/tesseract-ocr/tessdata_fast do složky Tesseract-OCR\\tessdata)
  macOS:    brew install tesseract tesseract-lang
  Linux:    sudo apt install tesseract-ocr tesseract-ocr-ces tesseract-ocr-slk tesseract-ocr-deu
Do té doby fotky a skeny začerněte ručně (fix, editor obrázků) – nebo je Claude přečte celé, jen když s tím souhlasíte."""


def otevri(cesta):
    """Obrázek jako RGB (otočení podle EXIF); HEIC jen s pillow-heif."""
    from PIL import Image, ImageOps
    if cesta.lower().endswith((".heic", ".heif")):
        try:
            import pillow_heif
            pillow_heif.register_heif_opener()
        except ImportError:
            raise SystemExit("CHYBA: fotka HEIC potřebuje pillow-heif (reference/instalace.md).")
    return ImageOps.exif_transpose(Image.open(cesta)).convert("RGB")


def obrazky(cesta):
    """[(název, obrázek)]: soubor obrázku, nebo naskenované stránky PDF (stránky s textem řeší pdf_text.py)."""
    from PIL import Image
    zaklad = os.path.splitext(os.path.basename(cesta))[0]
    if not cesta.lower().endswith(".pdf"):
        return [(zaklad, otevri(cesta))]
    from pypdf import PdfReader
    vysledek = []
    for i, strana in enumerate(PdfReader(cesta).pages, 1):
        if len((strana.extract_text() or "").strip()) >= 40:
            continue
        obr = sorted(strana.images, key=lambda x: len(x.data), reverse=True)
        if obr:
            vysledek.append((f"{zaklad}-s{i}", Image.open(io.BytesIO(obr[0].data)).convert("RGB")))
    return vysledek


def ocr(im, tess, jazyky):
    """TSV z Tesseractu; malý obrázek se pro OCR zvětší (polohy se přepočtou zpět)."""
    meritko = 2 if max(im.size) < 2000 else 1
    pracovni = im.convert("L")
    if meritko > 1:
        pracovni = pracovni.resize((im.width * meritko, im.height * meritko))
    tmp = tempfile.mkdtemp(prefix="evido-ocr-")
    try:
        p = os.path.join(tmp, "s.png")
        pracovni.save(p)
        r = subprocess.run([tess, p, "stdout", "-l", "+".join(jazyky), "tsv"], capture_output=True,
                           text=True, encoding="utf-8", errors="replace")
        if r.returncode:
            raise RuntimeError(r.stderr[-300:])
        return r.stdout, meritko
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def ocr_otocene(im, tess, jazyky):
    """Fotky bývají na šířku a list otočený o ±90°: když OCR v původní poloze přečte málo, zkusí i otočení a vezme
    polohu s nejvíc jistě přečtenými slovy. Vrátí (obrázek ve zvolené poloze, slova)."""
    def skore(sl):
        return sum(1 for s in sl if s["conf"] >= 60 and len(s["text"]) >= 3)
    tsv, m = ocr(im, tess, jazyky)
    nej = (im, slova(tsv, m))
    if skore(nej[1]) >= 40:
        return nej
    orig, puvodni = nej, skore(nej[1])
    for uhel in (90, 270, 180):
        ot = im.rotate(uhel, expand=True)
        tsv, m = ocr(ot, tess, jazyky)
        sl = slova(tsv, m)
        if skore(sl) > skore(nej[1]):
            nej = (ot, sl)
    # otočit jen s jasnou převahou (Tesseract přečte kus textu i bokem): o čtvrtinu a aspoň o 3 slova víc;
    # jinak původní poloha – špatné otočení se v okně opraví tlačítkem
    if nej[0] is not im and skore(nej[1]) < max(puvodni * 1.25, puvodni + 3):
        return orig
    return nej


def slova(tsv, meritko=1):
    """Slova z TSV: {text, box (x0, y0, x1, y1), conf, radek}."""
    vystup = []
    for radek in tsv.splitlines()[1:]:
        c = radek.split("\t")
        if len(c) < 12 or c[0] != "5" or not c[11].strip():
            continue
        l, t, w, h = (int(c[i]) // meritko for i in (6, 7, 8, 9))
        vystup.append({"text": c[11].strip(), "box": (l, t, l + max(w, 1), t + max(h, 1)), "conf": float(c[10]),
                       "radek": (c[1], c[2], c[3], c[4])})
    return vystup


def text_slov(sl):
    """Text pro pravidla (slova na řádku mezerou, řádky novým řádkem) a poloha každého slova v něm."""
    casti, polohy, delka, posl = [], [], 0, None
    for i, s in enumerate(sl):
        odd = "" if posl is None else (" " if s["radek"] == posl else "\n")
        casti.append(odd + s["text"])
        delka += len(odd)
        polohy.append((delka, delka + len(s["text"])))
        delka += len(s["text"])
        posl = s["radek"]
    return "".join(casti), polohy


def navrhy(sl, hashe=None):
    """Návrhy zakrytí: [(x0, y0, x1, y1, druh)] v pixelech obrázku (s přesahem) a Counter. Slova v úsecích ze
    zacerneni.zacernit_useky(sken=True) a navíc nejistě přečtená čísla; souvislý úsek na jednom řádku jedním obdélníkem."""
    text, polohy = text_slov(sl)
    useky = zacerneni.zacernit_useky(text, hashe, sken=True)
    pocty = Counter(d for _, _, d in useky)
    skupiny = {}   # (úsek, řádek) → indexy slov
    for ui, (a, b, _) in enumerate(useky):
        for i, (x, y) in enumerate(polohy):
            if x < b and a < y:
                skupiny.setdefault((ui, sl[i]["radek"]), []).append(i)
    zakryta = {i for v in skupiny.values() for i in v}
    for i, s in enumerate(sl):
        if i not in zakryta and 0 <= s["conf"] < NEJISTE_CONF and len(re.findall(r"\d", s["text"])) >= 5:
            skupiny[("nejiste", i)] = [i]
            pocty["nejisté číslo"] += 1
    vysledek = []
    for klic, idx in skupiny.items():
        x0 = min(sl[i]["box"][0] for i in idx); y0 = min(sl[i]["box"][1] for i in idx)
        x1 = max(sl[i]["box"][2] for i in idx); y1 = max(sl[i]["box"][3] for i in idx)
        o = max(3, (y1 - y0) // 4)   # přesah – OCR rámeček bývá těsný, okraj písmen nesmí vykouknout
        druh = "nejisté číslo" if klic[0] == "nejiste" else useky[klic[0]][2]
        vysledek.append((x0 - o, y0 - o, x1 + o, y1 + o, druh))
    return vysledek, pocty


def vykresli(im, obdelniky):
    """Kopie obrázku s černými obdélníky [(x0, y0, x1, y1), …] v pixelech."""
    from PIL import ImageDraw
    vysledek = im.copy()
    kresli = ImageDraw.Draw(vysledek)
    for x0, y0, x1, y1 in obdelniky:
        kresli.rectangle((x0, y0, x1, y1), fill=(0, 0, 0))
    return vysledek


def zacernit_obrazek(im, sl, hashe=None):
    """Vrátí (kopie se zakrytím všech návrhů, Counter) – bez výběru uživatelem (testy, rychlé použití)."""
    n, pocty = navrhy(sl, hashe)
    return vykresli(im, [b[:4] for b in n]), pocty


def uloz(im, cesta):
    """Uloží zmenšenou kopii jako JPEG bez metadat (EXIF/GPS se nepřenáší)."""
    from PIL import Image
    im = im.copy()
    im.thumbnail((MAXPX, MAXPX), Image.LANCZOS)
    os.makedirs(os.path.dirname(cesta), exist_ok=True)
    im.save(cesta, "JPEG", quality=85)
    return cesta


def soubory(cesta):
    if os.path.isdir(cesta):
        return sorted(p for p in glob.glob(os.path.join(cesta, "*")) if p.lower().endswith(PRIPONY + (".pdf",)))
    return [cesta]
