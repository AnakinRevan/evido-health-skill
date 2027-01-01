#!/usr/bin/env python3
"""Kontrola vzhledu webu podle `reference/design.md` (Fluent 2) – bod „Hotovo, když“ jedním příkazem.

Použití (z kořene projektu, na Windows `python -I -X utf8 …`; nejdřív `web.py build`):
  vzhled.py              hlavní stránky (CZ i EN) + jedna ukázková zpráva a zdroj
  vzhled.py --vse        všechny stránky (pomalé – stovky stránek)
  vzhled.py body.html    jen vybrané stránky (cesty relativně k web/dist/)

Otevírá `web/dist/` přímo ze souborů (file://, bez serveru) v prohlížeči Chromium a hlídá:
  přetékání do šířky (320, 360, 390, 1280 px) · text ve sloupci užším než polovina šířky (360 px)
  · dotykové cíle pod 44 px (390 px, dotyk) · kontrast textu 4,5 : 1 / velký 3 : 1 (světlý i tmavý režim)
  · verzálky · písmo mimo typovou řadu · boční menu se vejde do 1366 × 760 (níž se posouvá).
Výjimky podle design.md: odkazy uvnitř věty (i pojmy `.term`), odkaz „Přeskočit na obsah“, prvek se zvětšenou
klikací plochou přes `::after`, přepínač uvnitř popisku vysokého aspoň 44 px. Logo (`.brand`) a grafy (SVG) mají
vlastní písmo.

Návratový kód 0 = vše v pořádku, 1 = nálezy. Potřebuje Playwright (volitelná knihovna, `reference/instalace.md`).
"""
import os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -I složku skriptu do cesty nepřidá
from spolecne import ROOT

DIST = os.path.join(ROOT, "web", "dist")
RADA = {12, 14, 16, 20, 24, 28, 32, 40}   # typová řada Fluent 2 (40 = Large title – velká čísla)

JS_PRETEK = """() => { const d=document.documentElement; if (d.scrollWidth <= d.clientWidth+1) return [];
  const W=d.clientWidth, o=[];
  document.querySelectorAll('body *').forEach(e=>{ if (e.closest('svg')) return; const r=e.getBoundingClientRect();
    if (r.width && r.right>W+1 && ![...e.children].some(c=>c.getBoundingClientRect().right>W+1))
      o.push(e.tagName.toLowerCase()+(e.className?'.'+String(e.className).split(' ')[0]:'')+' „'+e.textContent.trim().slice(0,40)+'“'); });
  return ['stránka široká '+d.scrollWidth+' px'+(o.length?' – '+o.slice(0,2).join(', '):'')]; }"""

JS_UZKY = """() => { const W=document.documentElement.clientWidth, o=[];
  // innerText = jen viditelný text (bez obsahu zavřeného <dialog> v buňce – tam je vidět jen tlačítko)
  document.querySelectorAll('main p, main li, main td, main dd').forEach(e=>{ const r=e.getBoundingClientRect(), t=e.innerText.trim();
    if (e.matches('.pr-o')) return;   // dlaždice Přehledu jsou na telefonu po dvou záměrně (design.md → Přehled)
    if (r.width && t.length>40 && r.width < W*0.5) o.push(Math.round(r.width)+' px „'+t.slice(0,40)+'“'); });
  return o.slice(0,3); }"""

JS_CILE = """() => { const o=[];
  document.querySelectorAll('a[href],button,input,select,summary,[role=button]').forEach(e=>{
    const r=e.getBoundingClientRect(), cs=getComputedStyle(e);
    if (!r.width || cs.visibility==='hidden' || e.matches('.term,.skip')) return;
    if (e.tagName==='A' && !e.className && e.closest('p,li,td,dd')) return;          // odkaz ve větě
    const a=getComputedStyle(e,'::after'); if (a.content!=='none' && a.position==='absolute') return;   // zvětšená plocha
    const l=e.closest('label'); if (l && l.getBoundingClientRect().height>=44) return;
    if (r.height<44 || r.width<24) o.push(e.tagName.toLowerCase()+(e.className?'.'+String(e.className).split(' ')[0]:'')
      +' '+Math.round(r.width)+'×'+Math.round(r.height)+' „'+(e.textContent||e.value||'').trim().slice(0,25)+'“'); });
  return o; }"""

JS_KONTRAST = r"""() => {
  // barvu převede prohlížeč (canvas) – umí i color(srgb 0–1 …) z color-mix(), který by čtení čísel jako 0–255 pokazilo
  const cv=document.createElement('canvas'); cv.width=cv.height=1; const cx=cv.getContext('2d',{willReadFrequently:true}), pam={};
  const rgba=c=>{if(!(c in pam)){cx.clearRect(0,0,1,1);cx.fillStyle='rgba(0,0,0,0)';cx.fillStyle=c;cx.fillRect(0,0,1,1);const d=cx.getImageData(0,0,1,1).data;pam[c]=[d[0],d[1],d[2],d[3]/255]}return pam[c]};
  const L=c=>{const m=rgba(c);const f=v=>{v/=255;return v<=.03928?v/12.92:Math.pow((v+.055)/1.055,2.4)};return .2126*f(m[0])+.7152*f(m[1])+.0722*f(m[2])};
  const bg=e=>{for(;e;e=e.parentElement){const c=getComputedStyle(e).backgroundColor;if(rgba(c)[3]>.9)return c}return 'rgb(255,255,255)'};
  const o=[];
  document.querySelectorAll('body *').forEach(e=>{
    if (e.closest('svg,script,style') || ![...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim())) return;
    const cs=getComputedStyle(e); if (cs.visibility==='hidden' || !e.getBoundingClientRect().width || +cs.opacity<1) return;
    if (rgba(cs.color)[3]<1) return;   // poloprůhledný text se nehodnotí
    const k=(Math.max(L(cs.color),L(bg(e)))+.05)/(Math.min(L(cs.color),L(bg(e)))+.05), fs=parseFloat(cs.fontSize);
    const velky=fs>=24||(fs>=18.5&&+cs.fontWeight>=700);
    if (k<(velky?3:4.5)*0.995) o.push(e.tagName.toLowerCase()+(e.className?'.'+String(e.className).split(' ').join('.'):'')+' '+k.toFixed(2)+' : 1'); });
  return [...new Set(o)]; }"""

JS_VERZALKY = """() => [...document.querySelectorAll('body *')].filter(e=>getComputedStyle(e).textTransform==='uppercase'&&e.textContent.trim())
  .map(e=>e.tagName.toLowerCase()+(e.className?'.'+String(e.className).split(' ')[0]:''))"""

JS_PISMO = """(rada) => { const ok=new Set(rada), o=new Set();
  document.querySelectorAll('body *').forEach(e=>{
    if (e.closest('.brand,svg,script,style,noscript') || ![...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim())) return;
    const f=Math.round(parseFloat(getComputedStyle(e).fontSize)*10)/10;
    if (!ok.has(f)) o.add(f+' px '+e.tagName.toLowerCase()+(e.className?'.'+String(e.className).split(' ')[0]:'')); });
  return [...o]; }"""

JS_MENU = """() => { const n=document.querySelector('.side .navlist'); if (!n) return [];
  const o=n.scrollHeight>n.clientHeight+1 ? ['menu je vyšší než okno ('+n.scrollHeight+' > '+n.clientHeight+' px)'] : [];
  n.querySelectorAll('.navlist a').forEach(a=>{ const lh=parseFloat(getComputedStyle(a).lineHeight)||20;
    const t=a.querySelector('span')||a; if (t.getBoundingClientRect().height > lh*1.6) o.push('název na dva řádky: „'+a.textContent.trim()+'“'); });
  return o; }"""


def presmerovani(cesta):
    """Stránka jen přesměrovává (stará adresa, např. rodinná anamnéza → Zdravotní rizika) – nemá co kontrolovat."""
    with open(cesta, encoding="utf-8") as f:
        return 'http-equiv="refresh"' in f.read(400)


def vyber_stranky(argv):
    vse = sorted(os.path.relpath(os.path.join(d, f), DIST).replace(os.sep, "/")
                 for d, _, fs in os.walk(DIST) for f in fs if f.endswith(".html") and not presmerovani(os.path.join(d, f)))
    jmena = [a for a in argv if not a.startswith("--")]
    if jmena:
        chybi = [j for j in jmena if j not in vse]
        if chybi:
            sys.exit("Stránka v web/dist/ neexistuje: " + ", ".join(chybi))
        return jmena
    if "--vse" in argv:
        return vse
    vyber, videno = [], set()
    for s in vse:   # z detailních stránek (zpráva, zdroj) jen první od každého druhu a jazyka
        m = re.match(r"(.*/)?(zdroj|zprava)-", s)
        if m:
            if m.group(0) in videno:
                continue
            videno.add(m.group(0))
        vyber.append(s)
    return vyber


def main(argv):
    if "-h" in argv or "--help" in argv:
        print(__doc__)
        return 0
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        sys.exit("Chybí knihovna Playwright (volitelná). Instalace: reference/instalace.md → „Kontrola vzhledu“.")
    if not os.path.isfile(os.path.join(DIST, "index.html")):
        sys.exit("Web není sestavený – nejdřív: python -I -X utf8 .claude/skills/evido/tools/web.py build")
    stranky = vyber_stranky(argv[1:])
    print(f"Kontroluji {len(stranky)} stránek (web/dist/)…", flush=True)

    nalezy = {}   # (kontrola, popis) -> [stránka (režim, šířka)]
    def zapis(kontrola, popisy, stranka, kde):
        for p in popisy:
            mista = nalezy.setdefault((kontrola, p), [])
            if f"{stranka} ({kde})" not in mista:
                mista.append(f"{stranka} ({kde})")

    # (šířka, výška, dotyk, režimy, kontroly)
    PRUCHODY = [(320, 700, True, ("light", "dark"), ("pretek",)),
                (360, 760, True, ("light",), ("pretek", "uzky")),
                (390, 844, True, ("light",), ("pretek", "cile")),
                (1280, 800, False, ("light", "dark"), ("pretek", "kontrast", "verzalky", "pismo")),
                (1366, 760, False, ("light",), ("menu",))]
    with sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except Exception:
            sys.exit("Playwright nemá prohlížeč – spusť jednou: python -m playwright install chromium")
        for w, h, dotyk, rezimy, kontroly in PRUCHODY:
            for rezim in rezimy:
                ctx = b.new_context(viewport={"width": w, "height": h}, has_touch=dotyk, is_mobile=dotyk, color_scheme=rezim)
                pg = ctx.new_page()
                for s in stranky:
                    if "menu" in kontroly and s not in ("index.html", "en/index.html"):
                        continue
                    pg.goto("file:///" + os.path.join(DIST, s).replace(os.sep, "/").lstrip("/"))
                    kde = f"{'tmavý' if rezim == 'dark' else 'světlý'}, {w} px"
                    if "pretek" in kontroly and (rezim == "light" or w == 320):
                        zapis("Přetéká do šířky", pg.evaluate(JS_PRETEK), s, kde)
                    if "uzky" in kontroly:
                        zapis("Text v úzkém sloupci", pg.evaluate(JS_UZKY), s, kde)
                    if "cile" in kontroly:
                        zapis("Dotykový cíl pod 44 px", pg.evaluate(JS_CILE), s, kde)
                    if "kontrast" in kontroly:
                        zapis("Kontrast pod limitem", pg.evaluate(JS_KONTRAST), s, kde)
                    if "verzalky" in kontroly and rezim == "light":
                        zapis("Verzálky", pg.evaluate(JS_VERZALKY), s, kde)
                    if "pismo" in kontroly and rezim == "light":
                        zapis("Písmo mimo typovou řadu", pg.evaluate(JS_PISMO, sorted(RADA)), s, kde)
                    if "menu" in kontroly:
                        zapis("Boční menu", pg.evaluate(JS_MENU), s, kde)
                ctx.close()
        b.close()

    if not nalezy:
        print("Vzhled v pořádku: nic nepřetéká, žádný úzký sloupec, dotykové cíle 44 px, kontrast projde "
              "ve světlém i tmavém režimu, bez verzálek, písmo v typové řadě, menu se vejde.")
        return 0
    posledni = None
    for (kontrola, popis), kde in sorted(nalezy.items()):
        if kontrola != posledni:
            print(f"\n{kontrola}:")
            posledni = kontrola
        dalsi = f" (+ {len(kde) - 2} dalších)" if len(kde) > 2 else ""
        print(f"  {popis} – {', '.join(kde[:2])}{dalsi}")
    print(f"\nNálezů: {len(nalezy)}. Pravidla a výjimky: reference/design.md.")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
