"""Vlastní ikony potravin pro hru „Víc, nebo míň?“ ve stylu Fluent Emoji 3D.

Kde Fluent Emoji nemá přesnou ikonu (švestky, květák, řepa…), nakreslí se vlastní: tvary potraviny jsou popsané
v web_assets/hra/kalorie_tvary.json, styl (přechody, stíny, odlesky) dodá tento nástroj. Styl se tak dá kdykoli
změnit všem ikonám najednou a nové suroviny ho dostanou automaticky.

  kresli [id …]   vykreslí SVG do web_assets/hra/kalorie_ikony/vlastni/<id>.svg a v kalorie.json nastaví ik3d
  nahled [id …]   HTML přehled vlastních ikon vedle ikon Fluent (--vystup soubor.html, jinak do dočasné složky)
  kontrola        každá ikona existuje, tvary a SVG sedí, žádná potravina nemá zástupnou ikonu (koule, čtverec, košík)

Prvky v kalorie_tvary.json (pořadí = pořadí kreslení, souřadnice v ploše 100 × 100, smí přesahovat):
  {"tvar": "<SVG path, jen absolutní M L C Q Z>", "barva": "#rrggbb", "lesk": 0–1}
  {"kruh": [x, y, r], …}   {"hrbol": [x, y, rx, ry, pocet, amplituda, seed], …}   (hrbolatý ovál)
  {"list": [x_baze, y_baze, x_spicka, y_spicka, sirka], …}
  {"stonek": "<SVG path>", "barva": …, "sirka": n}   (oblá trubička bez výplně)
"""
import argparse, colorsys, json, math, os, re, sys, tempfile
from pathlib import Path

HRA = Path(__file__).resolve().parent.parent / "web_assets" / "hra"
DATA, TVARY, IKONY = HRA / "kalorie.json", HRA / "kalorie_tvary.json", HRA / "kalorie_ikony"
VLASTNI = IKONY / "vlastni"
# zástupné ikony bez vazby na konkrétní jídlo – potravina s nimi má dostat vlastní ikonu
ZASTUPNE = {"red_circle", "purple_circle", "brown_circle", "green_circle", "red_square", "white_large_square", "basket"}


# ---------- barvy ----------
def _hx(c): return tuple(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5))
def _tohex(t): return "#" + "".join(f"{max(0, min(255, round(v * 255))):02x}" for v in t)
def mix(c, d, k): return _tohex(tuple(x * (1 - k) + y * k for x, y in zip(_hx(c), _hx(d))))
def tone(c, dl):
    h, l, s = colorsys.rgb_to_hls(*_hx(c)); return _tohex(colorsys.hls_to_rgb(h, max(0, min(1, l + dl)), s))


# ---------- geometrie ----------
def _list(bx, by, tx, ty, w):
    dx, dy = tx - bx, ty - by; L = math.hypot(dx, dy); nx, ny = -dy / L, dx / L
    mx, my = bx + dx * .45, by + dy * .45
    return (f"M{bx} {by} C{mx + nx * w * 1.3:.1f} {my + ny * w * 1.3:.1f} {tx + nx * w * .4:.1f} {ty + ny * w * .4:.1f} {tx} {ty} "
            f"C{tx - nx * w * .4:.1f} {ty - ny * w * .4:.1f} {mx - nx * w * 1.3:.1f} {my - ny * w * 1.3:.1f} {bx} {by} Z")

def _hrbol(cx, cy, rx, ry, n=9, amp=.05, seed=1):
    p = [(cx + rx * (1 + amp * math.sin(k * 2.7 + seed)) * math.cos(2 * math.pi * k / n),
          cy + ry * (1 + amp * math.sin(k * 2.7 + seed)) * math.sin(2 * math.pi * k / n)) for k in range(n)]
    d = f"M{(p[0][0] + p[1][0]) / 2:.1f} {(p[0][1] + p[1][1]) / 2:.1f}"
    for k in range(n):
        a, b = p[(k + 1) % n], p[(k + 2) % n]
        d += f" Q{a[0]:.1f} {a[1]:.1f} {(a[0] + b[0]) / 2:.1f} {(a[1] + b[1]) / 2:.1f}"
    return d + " Z"

def _kruh(x, y, r):
    k = .5523 * r
    return (f"M{x - r} {y} C{x - r} {y - k:.2f} {x - k:.2f} {y - r} {x} {y - r} C{x + k:.2f} {y - r} {x + r} {y - k:.2f} {x + r} {y} "
            f"C{x + r} {y + k:.2f} {x + k:.2f} {y + r} {x} {y + r} C{x - k:.2f} {y + r} {x - r} {y + k:.2f} {x - r} {y} Z")

def cesta(e):
    """Prvek → (SVG path, je_stonek)."""
    if "tvar" in e: return e["tvar"], False
    if "kruh" in e: return _kruh(*e["kruh"]), False
    if "hrbol" in e: return _hrbol(*e["hrbol"]), False
    if "list" in e: return _list(*e["list"]), False
    if "stonek" in e: return e["stonek"], True
    raise ValueError(f"neznámý prvek: {e}")

def _body(d):
    """Body křivky (vzorkované) pro výpočet ohraničení – podporuje absolutní M L C Q Z."""
    tok = re.findall(r"[MLCQZ]|-?\d*\.?\d+(?:e-?\d+)?", d)
    out, i, cmd, cur = [], 0, None, (0.0, 0.0)
    while i < len(tok):
        if tok[i] in "MLCQZ": cmd = tok[i]; i += 1
        if cmd == "Z": continue
        n = {"M": 2, "L": 2, "Q": 4, "C": 6}[cmd]
        v = [float(x) for x in tok[i:i + n]]; i += n
        if cmd in "ML": cur = (v[0], v[1]); out.append(cur)
        else:
            ps = [cur] + [(v[j], v[j + 1]) for j in range(0, n, 2)]
            for s in range(1, 13):
                t = s / 12
                if cmd == "Q": f = [(1 - t) ** 2, 2 * (1 - t) * t, t * t]
                else: f = [(1 - t) ** 3, 3 * (1 - t) ** 2 * t, 3 * (1 - t) * t * t, t ** 3]
                out.append((sum(a * p[0] for a, p in zip(f, ps)), sum(a * p[1] for a, p in zip(f, ps))))
            cur = ps[-1]
    return out


# ---------- vykreslení ----------
def svg(prvky, uid="i"):
    """Tvary → SVG ve stylu Fluent 3D: přechod do teplého světla a fialového stínu, světlý lem dole,
    stín mezi částmi, široký měkký odlesk, stonky jako trubičky. ViewBox oříznutý na obsah (čtverec)."""
    defs = [f'<radialGradient id="{uid}l" cx="34%" cy="24%" r="42%"><stop offset="0" stop-color="#fff" stop-opacity=".55"/>'
            f'<stop offset=".55" stop-color="#fff" stop-opacity=".12"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></radialGradient>']
    telo, x0, y0, x1, y1 = [], 1e9, 1e9, -1e9, -1e9
    for i, e in enumerate(prvky):
        d, stonek = cesta(e); c = e["barva"]; okraj = e.get("sirka", 0) / 2
        for x, y in _body(d):
            x0, y0, x1, y1 = min(x0, x - okraj), min(y0, y - okraj), max(x1, x + okraj), max(y1, y + okraj)
        if stonek:
            w = e.get("sirka", 3)
            telo.append(f'<g fill="none" stroke-linecap="round"><path d="{d}" stroke="{tone(c, -.18)}" stroke-width="{w}"/>'
                        f'<path d="{d}" stroke="{c}" stroke-width="{w * .62:.2f}" transform="translate(-{w * .1:.2f} -{w * .1:.2f})"/>'
                        f'<path d="{d}" stroke="{tone(c, .25)}" stroke-width="{max(.5, w * .2):.2f}" opacity=".8" transform="translate(-{w * .22:.2f} -{w * .22:.2f})"/></g>')
            continue
        g, f = f"{uid}g{i}", f"{uid}f{i}"
        defs.append(f'<radialGradient id="{g}" cx="30%" cy="22%" r="95%"><stop offset="0" stop-color="{mix(c, "#FFF3D6", .42)}"/>'
                    f'<stop offset=".45" stop-color="{c}"/><stop offset="1" stop-color="{mix(tone(c, -.16), "#3A1E70", .3)}"/></radialGradient>')
        defs.append(f'<filter id="{f}" x="-25%" y="-25%" width="150%" height="150%" color-interpolation-filters="sRGB">'
                    f'<feDropShadow dx="1" dy="2.5" stdDeviation="2.2" flood-color="{mix(c, "#24103F", .7)}" flood-opacity=".35" result="ao"/>'
                    f'<feGaussianBlur in="SourceAlpha" stdDeviation="4" result="b"/><feOffset in="b" dx="-4" dy="-5" result="o1"/>'
                    f'<feComposite in="SourceAlpha" in2="o1" operator="out" result="sh"/>'
                    f'<feFlood flood-color="{mix(c, "#2A1452", .62)}" flood-opacity=".5"/><feComposite in2="sh" operator="in" result="shc"/>'
                    f'<feGaussianBlur in="SourceAlpha" stdDeviation="1.3" result="b2"/><feOffset in="b2" dy="-2.2" result="o2"/>'
                    f'<feComposite in="SourceAlpha" in2="o2" operator="out" result="rim"/>'
                    f'<feFlood flood-color="{mix(c, "#FFFFFF", .45)}" flood-opacity=".75"/><feComposite in2="rim" operator="in" result="rimc"/>'
                    f'<feMerge><feMergeNode in="ao"/><feMergeNode in="SourceGraphic"/><feMergeNode in="shc"/><feMergeNode in="rimc"/></feMerge></filter>')
        lesk = e.get("lesk", 1)
        telo.append(f'<g filter="url(#{f})"><path d="{d}" fill="url(#{g})"/>'
                    + (f'<path d="{d}" fill="url(#{uid}l)" opacity="{lesk}"/>' if lesk else "") + "</g>")
    s = max(x1 - x0, y1 - y0) * 1.1; cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    vb = f"{cx - s / 2:.1f} {cy - s / 2:.1f} {s:.1f} {s:.1f}"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" width="256" height="256">'
            f'<defs>{"".join(defs)}</defs>{"".join(telo)}</svg>\n')


# ---------- data ----------
def nacti(soubor=None):
    data = json.loads(DATA.read_text(encoding="utf-8"))
    t = Path(soubor) if soubor else TVARY
    tvary = json.loads(t.read_text(encoding="utf-8")) if t.exists() else {"tvary": {}}
    return data, tvary

def uloz_data(data):
    DATA.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")

def kresli(ids):
    data, tvary = nacti(); T = tvary["tvary"]; P = {p["id"]: p for p in data["potraviny"]}
    ids = ids or list(T)
    VLASTNI.mkdir(exist_ok=True)
    for i in ids:
        if i not in T: sys.exit(f"{i}: v kalorie_tvary.json nejsou tvary")
        if i not in P: sys.exit(f"{i}: potravina není v kalorie.json")
        (VLASTNI / f"{i}.svg").write_text(svg(T[i]["prvky"], i), encoding="utf-8", newline="\n")
        P[i]["ik3d"] = f"kalorie_ikony/vlastni/{i}.svg"
        print(f"{i}: {P[i]['nazev']} → vlastni/{i}.svg")
    uloz_data(data)

def nahled(ids, vystup, soubor=None):
    data, tvary = nacti(soubor); T = tvary["tvary"]; P = {p["id"]: p for p in data["potraviny"]}
    ids = ids or list(T)
    karty = "".join(f'<figure><div>{svg(T[i]["prvky"], i)}</div><figcaption>{P.get(i, {}).get("nazev", i)}</figcaption></figure>' for i in ids)
    vzor = "".join(f'<figure><div><img src="{(IKONY / (n + ".webp")).as_uri()}"></div><figcaption>Fluent: {n}</figcaption></figure>'
                   for n in ("red_apple", "cherries", "broccoli", "carrot", "grapes") if (IKONY / (n + ".webp")).exists())
    html = ('<!DOCTYPE html><meta charset="utf-8"><title>Vlastní ikony potravin</title><style>body{font:14px "Segoe UI",sans-serif;margin:16px}'
            'section{display:flex;flex-wrap:wrap;gap:12px}figure{margin:0;text-align:center;width:132px}figure div{height:120px;border-radius:12px;'
            'background:#f2f2f2;display:grid;place-items:center}figure svg,figure img{width:104px;height:104px}.t figure div{background:#1d2633}</style>'
            f'<h2>Vlastní ikony</h2><section>{karty}</section><h2>Tmavé pozadí</h2><section class="t">{karty}</section>'
            f'<h2>Fluent pro srovnání</h2><section>{vzor}</section>')
    out = Path(vystup) if vystup else Path(tempfile.gettempdir()) / "ikony_jidel_nahled.html"
    out.write_text(html, encoding="utf-8"); print(out)

def kontrola():
    data, tvary = nacti(); T = tvary["tvary"]; chyby, upoz = [], []
    for p in data["potraviny"]:
        ik = p.get("ik3d", "")
        if not ik or not (HRA / ik).exists(): chyby.append(f"{p['id']}: ikona {ik or '(chybí)'} neexistuje")
        elif "/vlastni/" in ik:
            if p["id"] not in T: chyby.append(f"{p['id']}: vlastní ikona bez tvarů v kalorie_tvary.json")
            elif (HRA / ik).read_text(encoding="utf-8") != svg(T[p["id"]]["prvky"], p["id"]):
                chyby.append(f"{p['id']}: SVG neodpovídá tvarům – spusť: ikony_jidel.py kresli {p['id']}")
        elif Path(ik).stem in ZASTUPNE:
            upoz.append(f"{p['id']} ({p['nazev']}): zástupná ikona {Path(ik).stem} – nakresli vlastní")
    ids = {p["id"] for p in data["potraviny"]}
    chyby += [f"{i}: tvary pro potravinu, která není v kalorie.json" for i in T if i not in ids]
    for u in upoz: print("upozornění:", u)
    for c in chyby: print("CHYBA:", c)
    print(f"Potravin {len(ids)}, vlastních ikon {sum('/vlastni/' in p.get('ik3d', '') for p in data['potraviny'])}, "
          f"chyb {len(chyby)}, upozornění {len(upoz)}")
    return 1 if chyby else 0

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("prikaz", choices=["kresli", "nahled", "kontrola"])
    ap.add_argument("id", nargs="*")
    ap.add_argument("--vystup")
    ap.add_argument("--tvary", help="nahled: tvary z jiného souboru (rozpracované návrhy)")
    a = ap.parse_args()
    if a.prikaz == "kresli": kresli(a.id)
    elif a.prikaz == "nahled": nahled(a.id, a.vystup, a.tvary)
    else: sys.exit(kontrola())
