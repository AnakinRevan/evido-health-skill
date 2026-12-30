#!/usr/bin/env python3
"""Fotky lékařských zpráv: převod z mobilu (HEIC), náhledový přehled a spojení stránek do jednoho PDF.

Použití (z kořene projektu, na Windows `python -I -X utf8 …`):
  foto.py prevod <slozka> <cil> [--max 2400]
      Všechny fotky (HEIC/HEIF/JPG/PNG) ze složky → JPG do <cil> (otočené podle EXIF, delší strana max. --max px).
      Originály se nemění. Cíl dej do pracovni/ (není v gitu).
  foto.py nahled <slozka> <vystup_prefix> [--sloupcu 4] [--na_list 12]
      Přehledové listy s očíslovanými miniaturami (jméno souboru pod každou) → <vystup_prefix>_1.jpg, _2.jpg…
      Slouží k rychlému roztřídění, které fotky patří k jaké zprávě a které je potřeba otočit.
  foto.py pdf <vystup.pdf> <obrazek>[:otoceni] … [--bez-orezu] [--max 1800] [--kvalita 75]
      Spojí fotky do jednoho PDF v daném pořadí. Volitelné otočení po směru hodinových ručiček: soubor.jpg:90 / :180 / :270.
      Každou stránku automaticky ořízne na list papíru (stůl, desky pryč) a zmenší (delší strana --max px).
      Ořez zkontroluj (`nahled` výsledků); kde ořízne text, dej za stránku „!“ (soubor.jpg:90!) = bez ořezu.
      Originál zprávy pak patří do dokumenty/RRRR/<id>.pdf.

Potřebuje: pillow, pillow-heif (instalace viz CLAUDE.md – mimo --user).
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -I složku skriptu do cesty nepřidá
import spolecne  # noqa: F401  (UTF-8 výstup)

try:
    from PIL import Image, ImageDraw, ImageOps
except ImportError:
    sys.exit("CHYBA: chybí pillow – nainstaluj: $env:PIP_USER='0'; python -m pip install pillow pillow-heif")
try:
    import pillow_heif
    pillow_heif.register_heif_opener()
except ImportError:
    pillow_heif = None

PRIPONY = (".heic", ".heif", ".jpg", ".jpeg", ".png")


def fotky(slozka):
    return sorted(os.path.join(slozka, f) for f in os.listdir(slozka) if f.lower().endswith(PRIPONY))


def otevri(p):
    if p.lower().endswith((".heic", ".heif")) and pillow_heif is None:
        sys.exit("CHYBA: chybí pillow-heif (HEIC z mobilu) – nainstaluj: $env:PIP_USER='0'; python -m pip install pillow-heif")
    return ImageOps.exif_transpose(Image.open(p)).convert("RGB")


def prevod(slozka, cil, maxpx=2400):
    os.makedirs(cil, exist_ok=True)
    seznam = fotky(slozka)
    for p in seznam:
        im = otevri(p)
        im.thumbnail((maxpx, maxpx))
        ven = os.path.join(cil, os.path.splitext(os.path.basename(p))[0] + ".jpg")
        im.save(ven, "JPEG", quality=88)
    print(f"převedeno {len(seznam)} fotek → {cil}")


def nahled(slozka, prefix, sloupcu=4, na_list=12):
    seznam = fotky(slozka)
    w, h, pop = 600, 800, 40
    for list_i in range(0, len(seznam), na_list):
        cast = seznam[list_i:list_i + na_list]
        radku = (len(cast) + sloupcu - 1) // sloupcu
        plat = Image.new("RGB", (sloupcu * w, radku * (h + pop)), "white")
        kresli = ImageDraw.Draw(plat)
        for i, p in enumerate(cast):
            im = otevri(p)
            im.thumbnail((w - 10, h - 10))
            x, y = (i % sloupcu) * w, (i // sloupcu) * (h + pop)
            plat.paste(im, (x + (w - im.width) // 2, y + (h - im.height) // 2))
            kresli.text((x + 10, y + h + 8), f"{list_i + i + 1}: {os.path.basename(p)}", fill="black", font_size=24)
        ven = f"{prefix}_{list_i // na_list + 1}.jpg"
        plat.save(ven, "JPEG", quality=80)
        print(ven)


def orez(im, okraj=0.02):
    """Ořízne fotku na list papíru = největší souvislá světlá a málo barevná plocha (desky a stůl jsou barevné/tmavé).
    Text uvnitř listu se před hledáním „zalije“, aby list tvořil jeden celek. Nenajde-li rozumný list, nechá fotku celou."""
    try:
        import numpy as np
    except ImportError:
        return im
    from collections import deque
    from PIL import ImageFilter
    maly = im.copy()
    maly.thumbnail((300, 300))
    a = np.asarray(maly).astype(int)
    papir = (a.max(axis=2) > 150) & (a.max(axis=2) - a.min(axis=2) < 50)
    m = Image.fromarray((papir * 255).astype("uint8")).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.MinFilter(5))
    papir = np.asarray(m) > 127
    h, w = papir.shape
    znacka = np.zeros((h, w), dtype=np.int32)
    nejvetsi, cislo, c = 0, 0, 0
    for y0, x0 in zip(*np.nonzero(papir)):
        if znacka[y0, x0]:
            continue
        c += 1
        fronta, plocha = deque([(y0, x0)]), 0
        znacka[y0, x0] = c
        while fronta:
            y, x = fronta.popleft()
            plocha += 1
            for yy, xx in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= yy < h and 0 <= xx < w and papir[yy, xx] and not znacka[yy, xx]:
                    znacka[yy, xx] = c
                    fronta.append((yy, xx))
        if plocha > nejvetsi:
            nejvetsi, cislo = plocha, c
    if nejvetsi < 0.05 * h * w:
        return im
    list_ = znacka == cislo
    # jen řádky/sloupce, kde list zabírá podstatnou část – úzké výběžky do pozadí (nohy, stůl) odpadnou
    radky, sloupce = list_.sum(axis=1), list_.sum(axis=0)
    ry = np.nonzero(radky > 0.4 * radky.max())[0]
    sx = np.nonzero(sloupce > 0.4 * sloupce.max())[0]
    t, b, l, r = ry[0], ry[-1], sx[0], sx[-1]
    k = im.width / w
    t, b = max(t - okraj * h, 0), min(b + 1 + okraj * h, h)
    l, r = max(l - okraj * w, 0), min(r + 1 + okraj * w, w)
    return im.crop((int(l * k), int(t * k), int(r * k), int(b * k)))


def pdf(vystup, polozky, orezat=True, maxpx=1800, kvalita=75):
    stranky = []
    for pol in polozky:
        tato_bez = pol.endswith("!")                   # „soubor.jpg:90!“ = tuto stránku neořezávat
        soubor, _, uhel = pol.rstrip("!").partition(":")
        im = otevri(soubor)
        if uhel:
            im = im.rotate(-int(uhel), expand=True)   # PIL otáčí proti směru hodinových ručiček
        if orezat and not tato_bez:
            im = orez(im)
        im.thumbnail((maxpx, maxpx))
        stranky.append(im)
    if not stranky:
        sys.exit("CHYBA: žádné obrázky.")
    os.makedirs(os.path.dirname(os.path.abspath(vystup)), exist_ok=True)
    stranky[0].save(vystup, "PDF", save_all=True, append_images=stranky[1:], resolution=150, quality=kvalita)
    print(f"{vystup}: {len(stranky)} stran, {os.path.getsize(vystup) // 1024} KB")


def main(argv):
    if len(argv) < 3 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 2
    prikaz, args = argv[1], argv[2:]
    spolecne.hlidej_chat(*[a for a in args if not a.startswith("--")])
    volby = {}
    for i in range(len(args) - 1, -1, -1):
        if args[i].startswith("--") and i + 1 < len(args):
            volby[args[i][2:]] = int(args[i + 1])
            del args[i:i + 2]
    if prikaz == "prevod" and len(args) == 2:
        prevod(*args, maxpx=volby.get("max", 2400))
    elif prikaz == "nahled" and len(args) == 2:
        nahled(*args, sloupcu=volby.get("sloupcu", 4), na_list=volby.get("na_list", 12))
    elif prikaz == "pdf" and len(args) >= 2:
        bez = "--bez-orezu" in args
        args = [a for a in args if a != "--bez-orezu"]
        pdf(args[0], args[1:], orezat=not bez, maxpx=volby.get("max", 1800), kvalita=volby.get("kvalita", 75))
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
