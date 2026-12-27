#!/usr/bin/env python3
"""Plakáty a kotvy Mapy těla – spustit jednou po sestavení modelu (sestav.mjs), ne při každém buildu webu.

Použití (z kořene repozitáře):  python -I -X utf8 .claude/skills/evido/web_assets/telo/nahled.py

Otevře v Chromiu (Playwright, bez serveru) stejnou scénu jako mapa.html (scena.js, záběr celého těla natočený o 20°, FOV 20°) a zapíše
vedle sebe:
  telo-<muz|zena>[-zezadu][-tmava].webp  plakát (průhledné pozadí, 2× hustota) – na Přehledu, při načítání 3D a bez WebGL
  kotvy-2d.json  kotvy značek: 3D bod a normála na kůži (změřené paprskem, scena.js → mer) a poloha v % plakátu
                 zepředu a zezadu (jen místa, která jsou z té strany vidět)
"""
import base64, io, json, os, sys

D = os.path.dirname(os.path.abspath(__file__))
THREE = os.path.join(D, "..", "three", "three-evido.min.js")
W, H, HUST = 280, 500, 2      # plakát v CSS px (poměr stran > 0,55 → rozhoduje výška, jako v 3D) a hustota
KVALITA, KVALITA_A = 70, 40   # cíl do ~40 kB na obrázek

STRANKA = """<!doctype html><html><head><meta charset="utf-8"><style>html,body{margin:0;background:transparent}canvas{display:block}</style></head>
<body><canvas id="c"></canvas><script src="three.js"></script><script src="scena.js"></script><script>
window.kresli = async (sex) => {
  const T = THREE, buf = await (await fetch('telo-' + sex + '.glb')).arrayBuffer(), {geo, K} = EvTelo.geometrie(T, buf);
  const A = EvTelo.mer(T, geo, K), S = EvTelo.scena(T, geo), F = EvTelo.cele(geo);
  const ren = new T.WebGLRenderer({canvas: document.getElementById('c'), antialias: true, alpha: true, preserveDrawingBuffer: true});
  ren.setPixelRatio(%HUST%); ren.setSize(%W%, %H%);
  const cam = new T.PerspectiveCamera(EvTelo.FOV, %W% / %H%, .05, 60), c = new T.Vector3(...F.c), d = EvTelo.vzdal(F.h, F.w, %W% / %H%) * 1.04;
  const out = {kotvy: A, obr: {}, poz: {}};
  const AZ0 = -Math.PI / 9;   // natočení o 20° jako celé tělo v mapa.html a na Přehledu (AZ0 ve web.py)
  for (const [st, az] of [['zepredu', AZ0], ['zezadu', Math.PI + AZ0]]) {
    cam.position.copy(c).add(new T.Vector3().setFromSpherical(new T.Spherical(d, EvTelo.POL, az))); cam.lookAt(c); cam.updateMatrixWorld();
    const poz = {}, smer = new T.Vector3();
    for (const k in A) {
      const p = new T.Vector3(...A[k].p); smer.copy(cam.position).sub(p).normalize();
      if (smer.dot(new T.Vector3(...A[k].n)) < -.3) continue;   // z této strany není vidět (stejná mez jako v mapa.html)
      const v = p.clone().project(cam); poz[k] = [+((v.x + 1) / 2 * 100).toFixed(1), +((1 - v.y) / 2 * 100).toFixed(1)];
    }
    out.poz[st] = poz;
    if (S.ORG.mandle) S.ORG.mandle.visible = false;   // mandle jen na mapě při diagnóze na krku (web.py organy_mista)
    for (const dk of [false, true]) { S.nastav({dk}); ren.render(S.sc, cam); out.obr[st + (dk ? '-tmava' : '')] = ren.domElement.toDataURL('image/png'); }
  }
  return out;
};
</script></body></html>""".replace("%W%", str(W)).replace("%H%", str(H)).replace("%HUST%", str(HUST))


def main():
    from playwright.sync_api import sync_playwright
    from PIL import Image
    soubory = {"three.js": THREE, "scena.js": os.path.join(D, "scena.js"),
               "telo-muz.glb": os.path.join(D, "telo-muz.glb"), "telo-zena.glb": os.path.join(D, "telo-zena.glb")}
    typ = {".js": "text/javascript", ".glb": "model/gltf-binary"}

    def obsluha(route):
        jm = route.request.url.rsplit("/", 1)[-1]
        if jm == "r.html":
            return route.fulfill(body=STRANKA, content_type="text/html; charset=utf-8")
        if jm in soubory:
            return route.fulfill(path=soubory[jm], content_type=typ[os.path.splitext(jm)[1]])
        route.fulfill(status=404, body="")

    vysl = {"velikost": [W, H]}
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
        pg = b.new_page(viewport={"width": W, "height": H})
        chyby = []
        pg.on("pageerror", lambda e: chyby.append(str(e)))
        pg.route("http://telo.local/**", obsluha)
        pg.goto("http://telo.local/r.html")
        for sex in ("muz", "zena"):
            out = pg.evaluate(f"kresli('{sex}')")
            if chyby:
                sys.exit("Chyba ve stránce: " + "; ".join(chyby))
            for nazev, url in out["obr"].items():
                st, _, tm = nazev.partition("-")
                jm = f"telo-{sex}" + ("-zezadu" if st == "zezadu" else "") + ("-tmava" if tm else "") + ".webp"
                im = Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1]))).convert("RGBA")
                im.save(os.path.join(D, jm), "WEBP", quality=KVALITA, alpha_quality=KVALITA_A, method=6)
                print(f"{jm}: {os.path.getsize(os.path.join(D, jm)) // 1024} kB")
            vysl[sex] = {"kotvy": out["kotvy"], **out["poz"]}
        b.close()
    with open(os.path.join(D, "kotvy-2d.json"), "w", encoding="utf-8") as f:
        json.dump(vysl, f, ensure_ascii=False, separators=(",", ":"))
    print("kotvy-2d.json: " + ", ".join(f"{s}: {len(vysl[s]['kotvy'])} míst" for s in ("muz", "zena")))


if __name__ == "__main__":
    main()
