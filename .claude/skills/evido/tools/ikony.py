#!/usr/bin/env python3
"""Vygeneruje ikony značky Evido do web_assets/ikony/ (spouští se jen při změně loga; výsledné PNG jsou ve skillu).

Logo: zelený čtverec se zaoblenými rohy, bílý nápis „evido“ a pod ním světle zelená křivka tepu.
Všude celý nápis (rozhodnutí uživatele – i na záložce prohlížeče). Parametr mala= (zkratka „e“) se nepoužívá.
Použití (z kořene projektu): python -I -X utf8 .claude/skills/evido/tools/ikony.py   (potřebuje Pillow a písmo
Segoe UI Bold – Windows; jinde se zkusí Arial/DejaVu Bold).
"""
import os, sys
from PIL import Image, ImageDraw, ImageFont

ZEL, TEP = "#0d7a72", "#8fe0d6"
K = 4
CIL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "web_assets", "ikony")
PISMA = [r"C:\Windows\Fonts\segoeuib.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", r"C:\Windows\Fonts\arialbd.ttf"]


def pismo(sz):
    for p in PISMA:
        if os.path.isfile(p):
            return ImageFont.truetype(p, sz)
    sys.exit("CHYBA: nenalezeno tučné písmo (Segoe UI / Arial / DejaVu).")


def car(d, body, w, c):
    d.line(body, fill=c, width=w, joint="curve")
    for x, y in body:
        d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=c)


def ikona(v, mala=False, skala=1.0, kulate=True):
    V = v * K
    im = Image.new("RGBA", (V, V), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    if kulate:
        d.rounded_rectangle([0, 0, V - 1, V - 1], radius=int(V * 0.22), fill=ZEL)
    else:
        d.rectangle([0, 0, V, V], fill=ZEL)
    st = lambda x, y: (V / 2 + (x - 12) * V / 24 * skala, V / 2 + (y - 12) * V / 24 * skala)
    if mala:
        txt, sz, ty = "e", 0.62, 9.6
        tep = [(5, 17.5), (9.5, 17.5), (10.8, 15.2), (12.6, 19.8), (13.9, 17.5), (19, 17.5)]
        sirka = 0.05
    else:
        txt, sz, ty = "evido", 0.30, 10.1
        tep = [(4, 16.5), (9.5, 16.5), (10.8, 14.2), (12.6, 18.8), (13.9, 16.5), (20, 16.5)]
        sirka = 0.045
    f = pismo(int(V * sz * skala))
    bx = d.textbbox((0, 0), txt, font=f)
    cx, cy = st(12, ty)
    d.text((cx - (bx[2] - bx[0]) / 2 - bx[0], cy - (bx[3] - bx[1]) / 2 - bx[1]), txt, fill="white", font=f)
    car(d, [st(x, y) for x, y in tep], int(V * sirka * skala), TEP)
    return im.resize((v, v), Image.LANCZOS)


def main():
    os.makedirs(CIL, exist_ok=True)
    vystup = {"icon-192.png": ikona(192), "icon-512.png": ikona(512),
              "icon-512-maskable.png": ikona(512, skala=0.78, kulate=False),   # Android ořízne do kruhu – obsah v bezpečné zóně
              "icon-180.png": ikona(180, skala=0.92, kulate=False),            # iPhone zaobluje rohy sám
              "logo-64.png": ikona(64), "favicon-32.png": ikona(32)}
    for n, im in vystup.items():
        im.save(os.path.join(CIL, n))
    print("Hotovo:", ", ".join(vystup))


if __name__ == "__main__":
    main()
