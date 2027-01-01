#!/usr/bin/env python3
"""Automatický test skillu na vymyšlených uživatelích (nikdy nesahá na vaši složku personal-data/).

Použití (z kořene repozitáře, na Windows `python -I -X utf8 …`):
  testy.py              pro každou personu (nový uživatel + tests/<jméno>/) založí dočasnou složku, spustí kontrolu dat
                        a postaví web; ohlásí, co selhalo
  testy.py --nechat     dočasné složky nesmaže (vypíše cestu – web si lze prohlédnout)
  testy.py --jen <persona>   jen jedna persona (a testy bez person); bez testu čisté kopie skillu

Dnešní datum je pro testy pevné (EVIDO_DNES, výchozí 2026-12-25), aby výsledky nezávisely na dni spuštění. Nástroje
se spouští s EVIDO_ROOT = dočasná složka persony – skutečná personal-data/ se nikdy nečte.

Ruční scénáře (rozhovor, interakce, jiný jazyk) a co má skill udělat: reference/testy.md.
"""
import json, os, shutil, subprocess, sys, tempfile

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)   # python -I složku skriptu do cesty nepřidá
import adresy   # stránky se v kódu jmenují česky, v dist/ anglicky
TESTY = os.path.join(TOOLS, "..", "tests")
SKILL = os.path.abspath(os.path.join(TOOLS, ".."))
os.environ.setdefault("EVIDO_DNES", "2026-12-25")   # pevné „dnes“ – očekávané texty (lhůty, termíny) nezávisí na dni spuštění
STRANKY = ["index", "vyzkum", "novinky", "tvrzeni", "doporuceni", "plan", "karta", "zpravy", "laborator", "leky", "prevence", "diagnozy", "rodina",
           "lekari", "telo", "pripady", "jidelnicek", "rizika", "slovnik", "zdroje", "jak", "nastaveni", "vice", "podnuz", "mapa"]
# persona → [(stránka, text, má tam být?)]
OCEKAVANI = {"jana": [("leky", "Warfarin", True), ("diagnozy", "I48", True), ("prevence", "pro ženy", True),
                      ("vyzkum", "Kdo to tvrdí:", True), ("vyzkum", "Střet zájmů", True), ("vyzkum", 'data-v="tvrzeni"', True), ("tvrzeni", "research.html?druh=tvrzeni", True),
                      ("laborator", "mění se s ročním obdobím", True), ("laborator", "v normě – zeptat se lékaře", True), ("laborator", "British Society of Gastroenterology (2021)", True),
                      # feritin u ředění krve: s upozorněním na krvácení bez uklidňujícího „běžné kolísání“ (zdravotní logika, QA 2026-12-25)
                      ("laborator", "jen z malých studií", False),
                      ("pripady", "K lékaři brzy", False), ("pripady", "<h2>Shrnutí</h2>", True), ("pripady", "nezlepší nebo se objeví", False), ("pripady", "čas k lékaři", True), ("pripady", "Je čas jít k lékaři", True),
                      # kašel 24 dní > lhůta 3 týdny: panel Pozor na Přehledu, řádek v Plánu, navržené otázky na list; warfarin: blok Na co si dát pozor;
                      # fakta o doplňcích, které se tlučou s warfarinem, Přehled neukazuje
                      ("index", 'id="pz-h">Pozor – proberte s lékařem', True), ("index", "Warfarin + ginkgo:</b>", True), ("index", "Kondice a pády", True),
                      ("index", "z vaší odpovědi", True), ("index", '"id": "ji-brusinky"', False), ("plan", "čas k lékaři", True),
                      ("navsteva", "Navrženo z vašich dat", True), ("navsteva", "v normě, ale u léku na ředění krve proberte brzy", True),
                      ("leky", "Na co si dát pozor", True), ("leky", "Vitamin K jezte pravidelně", True), ("navsteva", "Jaké to je:</b> suchý", True), ("jidelnicek", "Kolik jíst podle vaší postavy", True),
                      ("jidelnicek", 'aria-label="Části stránky Strava"', True), ("jidelnicek", "Zásady jsou sestavené pro</span> <b>udržení váhy", True),
                      ("jidelnicek", 'id="jd-prepocet"', True), ("jidelnicek", "Zásady a váš cíl", True),
                      # vzorový týden jídel web už nemá (stránka Strava = zásady a kolik jíst)
                      ("jidelnicek", 'class="tyd-tab"', False), ("jidelnicek", "Vzorový týden", False), ("jidelnicek", "<h1>Strava</h1>", True),
                      # zrušené hry Postav talíř a Lepší výměna: na Hrách nejsou
                      ("hry", "Postav talíř", False), ("hry", "Lepší výměna", False),
                      # hra Pod nůž! (zkušební, zatím skrytá): tři varianty, data bez kalorií a cukru, engine s prahy
                      ("hry", "Pod nůž!", False),   # zatím skrytá (jen přímá adresa)
                      ("podnuz", "Zkušební verze", True),
                      ("podnuz", 'data-pn="A"', True), ("podnuz", 'data-pn="B"', True), ("podnuz", 'data-pn="C"', True), ("podnuz", 'id="pn-data"', True),
                      ("podnuz", '"kcal":', False), ("podnuz", '"cukr":', False), ("podnuz.js", "const PRAHY = {", True), ("podnuz.js", "PN_VAR", True),
                      # hra Víc, nebo míň?: míchaná Denní výzva (mezihra se změnou míry, text režimu)
                      ("kalorie", '<div class="kl-mzm" hidden>', True), ("kalorie", "Míchaná: kalorie, cukry, vláknina, sůl a bílkoviny", True),
                      # úvod: Denní výzva první přes celou šířku, míra jen pro volnou hru; Seřaď 4: stupnice, body 4 − karet k přesunu, nový klíč rekordu
                      ("kalorie", 'class="kl-mod kl-mod-dn" data-mod="dnes"', True), ("kalorie", ">Volná hra – co porovnávat</h2>", True),
                      ("kalorie.js", "function seradOprava(", True), ("kalorie.js", "rekSerad2", True), ("kalorie.js", "Váš tip: ", True),
                      ("kalorie.js", "patří na ${pr + 1}.</b>", False),
                      # váha proti cíli (nastaveni: udržet 61 kg od 2026-11-02): stav jen v pruhu jídelníčku; graf na Těle = jen naměřená data
                      ("telo", '"cil": {"typ": "u"', False), ("telo", 'class="vc-leg"', False), ("jidelnicek", "Váha se drží v pásmu 59–63 kg", True),
                      ("telo", '<div class="panel" id="vaha">', True), ("jidelnicek", '<div class="jp-vaha">', True), ("jidelnicek", 'href="body.html#vaha"', True),
                      # simulace Posilování: karta na rozcestníku, výchozí z jídelníčku (bez posilování), páka na Prevenci
                      ("simulace", 'data-sim="posilovani"', True), ("simulace", 'id="jd-u"', True), ("simulace", 'id="jd-b"', False), ("simulace", 'href="meal-plan.html#kolik"', True), ("simulace", 'id="sim-posilovani"', True),
                      ("simulace", "<b>Z vašich dat:</b> <span>bez posilování</span>", True), ("rizika", "Začít posilovat", True),
                      # rozcestník Simulace (varianta A): žádná řada záložek, „Začněte tady“ z dat (tlak 148), sloučené pohledy;
                      # Tlak pod Srdcem bez čipů Ettehad (přínos tlaku jen přes SCORE2), 100 srdcí (místo 3D srdce a teček) a stužka let bez infarktu
                      ("simulace", 'id="sh-hub"', True), ("simulace", 'role="tablist" aria-label="Simulace"', False),
                      ("simulace", "Začněte tady<span class=\"sr\"> (tlak 148", True), ("simulace", 'data-p="sim-srdce sim-tlak"', True),
                      ("simulace", 'class="kr-odem tl-rr"', False), ("simulace", 'class="ck-pri tl-s2"', True),
                      ("simulace", 'class="s2-hrt"', False), ("simulace", 's2-lide', False), ("simulace", '<canvas class="s2', False),
                      ("simulace", '<div class="tz tz-hl">', True), ("simulace", '<div class="s2-viz"><dl class="sto">', False), ("simulace", 'class="ck-seg s2-pp"', False), ("simulace", "se změnami by se tomu vyhnuli", False),
                      ("simulace", 'class="viz-i', False), ("simulace", "function obarvi(", False), ("simulace", "function sto(el,n,n0,f,u,jv)", True),
                      ("simulace", "Léta bez infarktu a mrtvice", True),
                      # výsledky simulací: stupnice a čísla Teď / Se změnami, žádné ilustrace (police, sklenice, 100 teček)
                      ("simulace", 'class="ob-kruh"', False), ("simulace", "Poloha dílků neznamená denní dobu", False),
                      ("simulace", "Číslo na praporku", False), ("simulace", 'class="sn-plech', False), ("simulace", 'class="ck-metr', False), ("simulace", 'class="po4"', True), ("simulace", 'class="ck-pt po-komb"', False),
                      ("simulace", 'class="al-pol"', False), ("simulace", 'class="sn-gl"', False), ("simulace", 'class="ku-lide"', False),
                      ("simulace", '<div class="tl-sk al-sk"', True),
                      ("simulace", 'data-p="sim-sezeni sim-obrazovka"', True), ("index", '#nahlasit">Nahlásit chybu</a>', True), ("jak", 'id="nahlasit"', True), ("simulace", 'data-sim="kondice"', False),
                      # 3D tělo na Simulaci odebráno (model zůstává pro Mapu těla): žádné plátno, model, three.js ani atribuce; Jídlo a Nápoje dvě karty
                      ("simulace", "tl-cv", False), ("simulace", "tl-mini", False), ("simulace", ".glb", False), ("simulace", "three-evido", False), ("simulace", "data-telo", False),
                      ("simulace", "Na těle", False),
                      # Mapa těla (3D sklo HRA) = druhé zobrazení Diagnóz: přepínač na obou stránkách, menu zvýrazní Diagnózy, odkaz z karty
                      # (deep link #m=), dlaždice na Přehledu, model podle pohlaví, atribuce v Nastavení; three/GLB jen na mapě (over)
                      ("diagnozy", '<nav class="dg-prep"', True), ("mapa", '<nav class="dg-prep"', True), ("mapa", '<a href="body-map.html" class="on" aria-current=page>', True), ("diagnozy", '<a href="body-map.html" class="on" aria-current=page>', True),
                      ("diagnozy", 'class="dg-mapa" href="body-map.html#m=hrudnik"', True), ("diagnozy", 'id="dg-fibrilace_sini"', True), ("mapa", "(?:m=)?", True),
                      ("mapa", 'data-m="hrudnik" aria-expanded="false"', True), ("mapa", "telo/telo-zena.glb", True), ("mapa", "telo/telo-muz.glb", False),
                      ("mapa", 'class="mp-cv"', True), ("index", '<div class="panel mp-hero', True), ("index", "<h2>Mapa vašeho těla</h2>", True), ("index", "mp-hero-b", False), ("index", "aktivních diagnóz a další", False),
                      ("nastaveni", 'id="licence"', True), ("nastaveni", "HuBMAP CCF 3D Reference Object Library", True), ("nastaveni", "Allen Human Reference Atlas", True), ("simulace", 'data-sim="jidlo"', True), ("simulace", 'data-sim="napoje"', True),
                      # simulace Slazené nápoje: vlastní karta ve skupině Jídlo a pití, energie z jídelníčku; štítek „ultrazpracované“ ve hře Víc, nebo míň?
                      ("simulace", 'data-p="sim-napoje sim-jidlo"', False), ("simulace", 'id="sim-napoje"', True),
                      ("simulace", "<span>energie 1 750 kcal denně (podle vašeho cíle)</span>", True),
                      ("kalorie.js", "UPF_TXT", True)],
             "ukazka": [("kviz", "v ČR přeočkovávají", True), ("prevence", "naposledy 18. 11. 2026, příště 11/2028", True),   # lipidogram od 40 let po 2 letech (intervaly)
                        ("prevence", "naposledy 20. 11. 2025, příště 11/2027", True),   # EKG: vysoký tlak v diagnózách → 2 roky
                        ("prevence", "příště v plánu 20. 11. 2027", True), ("prevence", "Teď vám nic nechybí", False),
                        ("karta", "<th>Pojišťovna</th>", True), ("pripady", "čas k lékaři", False), ("index", "čas k lékaři", False),   # bolest zad: praktik ji už řešil (stav u_lekare) – lhůta splněná
                        # víc než 3 novinky → hledání v Z výzkumu; vysazené léky → historie s hledáním
                        ("vyzkum", 'id="vz-q"', True), ("leky", 'id="hq"', True), ("leky", "Omeprazol STADA 20 mg", True),
                      ("leky", "prehled_leciv.html#/leciva/0257013", True), ("leky", ">Co to je</div>", True)],
             # německá data (jednotky mg/dl a g/dl, německé názvy, Marcumar, Vorhofflimmern): bezpečnostní hlídání musí fungovat
             "lena": [("index", "hemoglobin 6,8 g/dl", True), ("index", "ještě dnes", True), ("laborator", "skrytého krvácení", True),
                      ("index", "Lék na ředění krve + lék proti bolesti", True), ("laborator", "Cholesterol celkový", True),
                      ("simulace", "celkový cholesterol 5,3 mmol/l", True), ("simulace", "HDL 1,4 mmol/l", True),
                      ("simulace", "Máte fibrilaci síní", True), ("simulace", "nekouříte", True),
                      ("jidelnicek", "vitaminem K", True), ("karta", "INR 2,6", True), ("pripady", "TelefonSeelsorge", True),
                      ("pripady", 'href="tel:112"', True), ("pripady", 'href="tel:116117"', True),
                      # balíček země DE (zeme.py DE): německá pravidla místo českých
                      ("prevence", "Gesundheits-Check-up beim Hausarzt", True), ("prevence", "Mammographie", True),
                      ("prevence", "Lipidogram", False), ("prevence", "Pravidla prevence pro vaši zemi zatím nejsou", False),
                      ("prevence", "Prostata", False),
                      ("kviz", "v ČR přeočkovávají", False), ("kviz", "Kolik hodin spánku", True)],   # otázky o pravidlech ČR jen v ČR
             # slovenská data (Hemoglobín, Kreatinín, warfarín, „nefajčím“), balíček země SK (zeme.py SK)
             "zuzana": [("index", "hemoglobin 68 g/l", True), ("index", "ještě dnes", True), ("index", "Lék na ředění krve + lék proti bolesti", True),
                        ("simulace", "Máte fibrilaci síní", True), ("simulace", "nekouříte", True), ("simulace", "celkový cholesterol 5,6", True),
                        ("pripady", 'href="tel:155"', True), ("karta", "INR 2,4", True),
                        ("prevence", "Skríningová mamografia", True), ("prevence", "Preventívna prehliadka u všeobecného lekára", True),
                        ("prevence", "Lipidogram", False), ("prevence", "Gesundheits-Check-up", False), ("prevence", "Preventívna prehliadka u urológa", False),
                        ("kviz", "v ČR přeočkovávají", False),
                        # nemožné číslo (cholesterol 56 mmol/l) a neověřený přepis z fotky: Laboratoř je označí, simulace je nepoužije
                        ("laborator", "Takovou hodnotu člověk mít nemůže", True), ("laborator", "Číslo přepsané z fotky, zatím neověřené", True),
                        ("simulace", "celkový cholesterol 56", False),
                        # citlivá diagnóza (citlive: true): lokální web ano, karta pacienta ne (mobil viz over)
                        ("diagnozy", "Depresívna epizóda", True), ("karta", "Depresívna", False)],
             "alex": [("prevence", "Pravidla prevence pro vaši zemi zatím nejsou", True), ("prevence", "Lipidogram", False),   # GB: česká pravidla se neukazují
                      ("prevence", "Teď vám nic nechybí", False), ("karta", "<th>Pojišťovna</th>", False), ("karta", "<th>Kontakt v nouzi</th>", True),
                      ("pripady", 'href="tel:999"', True), ("pripady", "Samaritans", True),
                      ("jidelnicek", "Zatím žádné zásady", True), ("jidelnicek", "Strava: sestav zásady na cíl", True), ("jidelnicek", 'aria-label="Části stránky Strava"', False),
("simulace", "Přestat ve věku", True), ("simulace", '<svg class="ku-svg" viewBox="0 0 340 166" role="img"', True), ("simulace", "studie číslo neuvádí", True), ("simulace", 'class="ko-zav-svg', False), ("simulace", '"h": 7.9', True),("simulace", "Začněte tady<span class=\"sr\"> (kouření)", True), ("simulace", 'data-sim="kondice"', True), ("rizika", "Přestat kouřit", True), ("telo", 'class="vc-stav', False), ("simulace", 'id="sim-posilovani"', True), ("rizika", "Začít posilovat", False), ("simulace", "Méně alkoholu", False), ("index", ">My health<", True), ("index", ">Moje zdraví<", False),
         # bez diagnóz a výsledků: mapa v prázdném stavu bez 3D, na Přehledu žádná dlaždice
         ("mapa", "Zatím tu nic není", True), ("mapa", 'class="mp-cv"', False), ("index", '<div class="panel mp-hero', False), ("diagnozy", '<nav class="dg-prep"', True)]}   # rozhraní česky (bez překladu), podtitulek loga v jazyce uživatele

# persona → {začátek názvu látky: % horní hranice EFSA} z davky.py (vitamin D v IU se přepočítá na µg, 1 µg = 40 IU)
DAVKY = {"jana": {"vitamin D3": 20}, "ukazka": {"vitamin D3": 25}}


def spust(args, cwd, env=None):
    """Nástroj s osobní složkou persony (EVIDO_ROOT = cwd/personal-data, existuje-li) – nikdy ne skutečná data."""
    prost = {**os.environ, "EVIDO_ZKUSEBNI": "1"}   # testy ověřují i zkušební hru
    prost.pop("EVIDO_ROOT", None)
    if os.path.isfile(os.path.join(cwd, "personal-data", "data", "STAV.md")):
        prost["EVIDO_ROOT"] = os.path.join(cwd, "personal-data")
    r = subprocess.run([sys.executable, "-I", "-X", "utf8"] + args, cwd=cwd, capture_output=True, text=True, encoding="utf-8",
                       env={**prost, **(env or {})})
    return r.returncode, (r.stdout + r.stderr).strip()


def pamet_buildu(out):
    """Výstup web.py build s EVIDO_PAMET=1 → (text výstupu, {stránka: obsah}). Za stránkami může být chybový výstup."""
    pred, _, za = out.partition("\x00EVIDO-PAMET\x00")
    if not za:
        return out, {}
    pamet, konec = json.JSONDecoder().raw_decode(za)
    return pred + za[konec:], pamet


def over(persona, nechat):
    tmp = tempfile.mkdtemp(prefix=f"evido-test-{persona}-")
    chyby = []
    try:
        kod, out = spust([os.path.join(TOOLS, "zalozit.py"), "--cil", tmp] + ([] if persona == "novy" else ["--persona", persona]), tmp)
        if kod:
            return [f"zalozit.py: {out}"], tmp
        # země s balíčkem (zeme/<ISO>/): použít ho jako Claude při rozhovoru (zeme.py) – česká pravidla ze šablony nahradí
        try:
            zeme_p = str(json.load(open(os.path.join(tmp, "personal-data", "data", "profil.json"), encoding="utf-8")).get("zeme", {}).get("hodnota") or "CZ")
        except (OSError, ValueError, AttributeError):
            zeme_p = "CZ"
        if zeme_p != "CZ" and os.path.isdir(os.path.join(SKILL, "zeme", zeme_p)):
            kod, out = spust([os.path.join(TOOLS, "zeme.py"), zeme_p], tmp)
            if kod:
                chyby.append("zeme.py: " + out[-300:])
        kod, out = spust([os.path.join(TOOLS, "kontrola.py")], tmp)
        if persona == "xss":   # škodlivá data: kontrola je má odmítnout, ale nesmí spadnout
            if "Traceback" in out or "chyb 0" in out:
                chyby.append("kontrola.py: škodlivá data nepoznala nebo spadla – " + out[-300:])
        elif kod or "chyb 0" not in out:
            chyby.append("kontrola.py: " + " | ".join(l for l in out.splitlines() if "CHYBA" in l or "chyb " in l)[:600])
        if persona in DAVKY:
            kod, out = spust([os.path.join(TOOLS, "davky.py"), "--json"], tmp)
            try:
                latky = json.JSONDecoder().raw_decode(out[out.index("{"):])[0]["latky"] if not kod else []
            except ValueError:
                latky = []
            for latka, pct in DAVKY[persona].items():
                ma = next((r["procent"] for r in latky if r["latka"].startswith(latka)), "nic" if not kod else out[-200:])
                if ma != pct:
                    chyby.append(f"davky.py: {latka} čekám {pct} % hranice, je {ma}")
        kod, out = spust([os.path.join(TOOLS, "web.py"), "build"], tmp, {"EVIDO_BEZ_PREKLADU": "1", "EVIDO_PAMET": "1"})   # očekávání jsou česky
        out, pamet = pamet_buildu(out)
        # stránky z paměti buildu, ne z disku (antivirus by každý čerstvý soubor při čtení prověřoval ~0,4 s)
        cti = lambda jm: pamet[jm] if jm in pamet else open(os.path.join(dist, jm), encoding="utf-8").read()
        if kod:
            chyby.append("web.py build: " + out[-600:])
        else:
            dist = os.path.join(tmp, "personal-data", "web", "dist")
            chybi = [s for s in STRANKY if not os.path.isfile(os.path.join(dist, adresy.soubor(s + ".html")))]
            if chybi:
                chyby.append("chybí stránky: " + ", ".join(chybi))
            # three.js a model těla načítá jen Mapa těla a dlaždice mapy na Přehledu (jinde ani odkaz na skript nebo GLB)
            smi = {adresy.soubor("mapa.html"), adresy.soubor("index.html")}
            for jm in (os.listdir(dist) if persona == "ukazka" else []):
                if jm.endswith(".html") and jm not in smi:
                    t = cti(jm)
                    if "three-evido" in t or ".glb" in t:
                        chyby.append(f"{jm}: three.js nebo model těla mimo Mapu těla")
            if os.path.isfile(os.path.join(dist, "three-evido.min.js")) and not os.path.isfile(os.path.join(dist, "three-LICENSE.txt")):
                chyby.append("three.js bez licence (three-LICENSE.txt) v dist/")
            if persona == "xss":
                chyby += over_xss(dist, cti)
            for stranka, text, ma in OCEKAVANI.get(persona, []):
                jm = stranka if stranka.endswith(".js") else adresy.soubor(stranka + ".html")   # .js = soubor v dist/ (herní engine)
                obsah = cti(jm) if jm in pamet or os.path.isfile(os.path.join(dist, jm)) else ""
                if (text in obsah) != ma:
                    chyby.append(f"{stranka}: {'chybí' if ma else 'nemá tam být'} „{text}“")
            if persona == "zuzana":   # kopie pro mobil (nasadit.py): záznam „citlive: true“ nikde, ani v hledání
                mob = os.path.join(tmp, "mobil")
                kod, out = spust([os.path.join(TOOLS, "web.py"), "build"], tmp,
                                 {"EVIDO_BEZ_PREKLADU": "1", "EVIDO_WEB_VEN": mob, "EVIDO_BEZ_CITLIVYCH": "1", "EVIDO_PAMET": "1"})
                out, pm = pamet_buildu(out)
                if kod:
                    chyby.append("web.py build bez citlivých: " + out[-400:])
                else:
                    for kor, _, jm in os.walk(mob):
                        for f in jm:
                            rel = os.path.relpath(os.path.join(kor, f), mob).replace(os.sep, "/")
                            if f.endswith((".html", ".js")) and "Depresívna" in (pm[rel] if rel in pm else open(os.path.join(kor, f), encoding="utf-8").read()):
                                chyby.append(f"kopie pro mobil: citlivá diagnóza v {f}")
                    if not os.path.isfile(os.path.join(mob, adresy.soubor("diagnozy.html"))):
                        chyby.append("kopie pro mobil se nepostavila do EVIDO_WEB_VEN")
        return chyby, tmp
    finally:
        if not nechat:
            shutil.rmtree(tmp, ignore_errors=True)


def over_cil_vahy():
    """Stav váhy proti cíli (web.cil_vahy) na vymyšlených řadách vážení → seznam chyb."""
    import datetime as dt
    import web
    dnes = dt.date(2026, 12, 17)
    vahy = lambda *b: [{"datum": d, "hodnota": v} for d, v in b]
    z = {"cil": "zhubnout", "aktivita": "sedava", "vaha_start": 84, "vaha_cil": 80, "od": "2026-10-01"}
    p = {"cil": "pribrat", "aktivita": "sedava", "vaha_start": 50, "vaha_cil": 54, "od": "2026-10-01"}
    u = {"cil": "udrzet", "aktivita": "sedava", "vaha_cil": 70, "od": "2026-10-01"}
    pripady = [  # (nastaveni, vážení, začátek očekávané věty)
        (z, vahy(("2026-10-01", 84)), "Zatím málo vážení"),
        (z, vahy(("2026-10-01", 84), ("2026-10-15", 83.1), ("2026-10-29", 82.0), ("2026-11-12", 81.0)), "Jdete podle plánu"),
        (z, vahy(("2026-10-01", 84), ("2026-10-15", 83), ("2026-11-12", 82.9), ("2026-11-19", 82.9)), "Poslední 3 týdny váha neubývá"),
        (z, vahy(("2026-10-01", 84), ("2026-10-08", 82.5)), "Hubnete rychleji než 1 kg"),
        (z, vahy(("2026-10-01", 84), ("2026-12-01", 79.8)), "Cíl 80 kg je splněný"),
        (p, vahy(("2026-10-01", 50), ("2026-10-15", 51), ("2026-11-12", 51.1)), "Poslední 3 týdny váha nepřibývá"),
        (u, vahy(("2026-10-05", 70.5), ("2026-11-05", 71)), "Váha se drží v pásmu 68–72 kg"),
        (u, vahy(("2026-10-05", 70.5), ("2026-11-05", 73)), "Váha je nad pásmem"),
        ({"cil": "zhubnout", "aktivita": "sedava"}, vahy(("2026-10-01", 84), ("2026-10-08", 83)), None),   # bez čísel = graf jako dosud
    ]
    chyby = []
    for n, b, veta in pripady:
        v = web.cil_vahy(n, b, dnes)
        ma = v["veta"] if v else None
        if (ma is None) != (veta is None) or (veta and not ma.startswith(veta)):
            chyby.append(f"cil_vahy {n['cil']} {[x['hodnota'] for x in b]}: čekám „{veta}…“, je „{ma}“")
    return chyby


def over_python310(slozka=None):
    """f-stringy s vnořenými stejnými uvozovkami, zpětným lomítkem nebo komentářem ve výrazu umí až Python 3.12 (PEP 701);
    na 3.10/3.11 by se nástroj ani nespustil. Tokenizér 3.12+ je rozpozná (FSTRING_START); na starším Pythonu se test přeskočí."""
    import io, tokenize
    if not hasattr(tokenize, "FSTRING_START"):
        return []
    q = lambda t: (lambda s: s[:3] if s[:3] in ('"""', "'''") else s[:1])(t.lstrip("rRbBfFuU"))
    chyby = []
    slozka = slozka or os.path.dirname(os.path.abspath(__file__))
    for f in sorted(os.listdir(slozka)):
        if not f.endswith(".py"):
            continue
        cesta = os.path.join(slozka, f)
        zas = []
        for t in tokenize.generate_tokens(io.StringIO(open(cesta, encoding="utf-8").read()).readline):
            if t.type == tokenize.FSTRING_START:
                if zas and any(q(t.string)[0] == z[0] for z in zas):
                    chyby.append(f"{f}:{t.start[0]}: vnořený f-string se stejnými uvozovkami")
                zas.append(q(t.string))
            elif t.type == tokenize.FSTRING_END:
                zas.pop()
            elif zas and t.type == tokenize.STRING and (q(t.string)[0] in [z[0] for z in zas] or "\\" in t.string):
                chyby.append(f"{f}:{t.start[0]}: řetězec se stejnými uvozovkami nebo se zpětným lomítkem uvnitř f-stringu")
            elif len(zas) >= 2 and t.type == tokenize.FSTRING_MIDDLE and "\\" in t.string:   # f-string uvnitř výrazu f-stringu
                chyby.append(f"{f}:{t.start[0]}: zpětné lomítko ve vnořeném f-stringu")
            elif zas and t.type == tokenize.COMMENT:
                chyby.append(f"{f}:{t.start[0]}: komentář uvnitř f-stringu")
    return chyby


def over_podnuz():
    """Hra Pod nůž!: prahy pravidel (jediné místo v engine.js) jen sůl, vláknina, bílkoviny – nikdy kalorie ani cukr;
    v kalorie.json pro každé pravidlo dost potravin, které ho splňují i nesplňují → seznam chyb."""
    import re
    hra = os.path.join(TOOLS, "..", "web_assets", "hra")
    js = open(os.path.join(hra, "podnuz", "engine.js"), encoding="utf-8").read()
    m = re.search(r"const PRAHY = \{([^}]*)\}", js)
    if not m:
        return ["engine.js: chybí konstanta PRAHY"]
    prahy = {k: float(v) for k, v in re.findall(r"(\w+):\s*([\d.]+)", m.group(1))}
    chyby = [f"PRAHY: nepovolené pravidlo {k}" for k in prahy if k not in ("sul", "vlak", "bilk")]
    chyby += [f"{f}: pravidlo s kaloriemi nebo cukrem" for f in ("a.js", "b.js", "c.js", "engine.js")
              if re.search(r"pravidlo\s*=\s*[\x27\x22](kcal|cukr)", open(os.path.join(hra, "podnuz", f), encoding="utf-8").read())]
    pot = json.load(open(os.path.join(hra, "kalorie.json"), encoding="utf-8"))["potraviny"]
    for k, t in prahy.items():
        ano = sum(1 for p in pot if p.get(k) is not None and p.get("ik3d") and p[k] >= t)
        ne = sum(1 for p in pot if p.get(k) is not None and p.get("ik3d") and p[k] < t)
        if min(ano, ne) < 40:
            chyby.append(f"pravidlo {k} >= {t}: málo potravin (splňuje {ano}, nesplňuje {ne})")
    return chyby


def over_vyroky_kladne():
    """Pravda, nebo lež? a Kvíz: výroky jsou vždy kladné (tvrdí, že se něco děje, ne že se neděje) – záporná obrácená
    podoba se nepoužívá (obracene = ""). Hra Víc, nebo míň?: pravidlo „nikdy stejné hodnoty“ (ruzne) ve výběru dvojic → chyby."""
    import re
    hra = os.path.join(TOOLS, "..", "web_assets", "hra")
    neg = re.compile(r"(?<![\wá-ž])(ne(?!moc|běžc|j)[a-zá-ž]{2,}|nic|nijak|žádn[a-zá-ž]*|ani)(?![\wá-ž])", re.I)
    obsah = json.load(open(os.path.join(hra, "obsah.json"), encoding="utf-8"))
    chyby = [f"obsah.json {f['id']}: záporný výrok „{t}“" for o in obsah["ostrovy"] for f in o["fakta"]
             for t in (f.get("tvrzeni"), f.get("obracene")) if t and neg.search(t)]
    js = open(os.path.join(hra, "kalorie.js"), encoding="utf-8").read()
    if "const ruzne = " not in js or js.count("ruzne(") < 5:
        chyby.append("kalorie.js: výběr dvojic nehlídá stejné hodnoty (ruzne)")
    return chyby


def over_originaly():
    """Originály zpráv a šifrovaná kopie: do webu jen soubory uvnitř osobní složky (web.uvnitr); bez pdf_online=true se nahraje kopie webu
    bez soubory/ a lokální web zůstane celý (nasadit.k_nahrani – bez Cloudflare) → seznam chyb."""
    import web, nasadit
    chyby = []
    tmp = tempfile.mkdtemp(prefix="evido-test-nasazeni-")
    try:
        koren = os.path.join(tmp, "personal-data")
        dist = os.path.join(koren, "web", "dist")
        for f in ("index.html", os.path.join("soubory", "zprava.pdf"), os.path.join("en", "index.html")):
            os.makedirs(os.path.dirname(os.path.join(dist, f)), exist_ok=True)
            open(os.path.join(dist, f), "w", encoding="utf-8").write("x")
        open(os.path.join(tmp, "mimo.pdf"), "w", encoding="utf-8").write("x")
        for soubor, ma in (("web/dist/soubory/zprava.pdf", True), ("../mimo.pdf", False), (os.path.join(tmp, "mimo.pdf"), False)):
            if web.uvnitr(os.path.join(koren, soubor), koren) != ma:
                chyby.append(f"uvnitr: „{soubor}“ {'má' if ma else 'nemá'} být uvnitř osobní složky")
        nasadit.SIFRA = os.path.join(tmp, "zadny-klic.json")   # bez šifrování (klíč uživatele testy nepoužívají)
        cil = nasadit.k_nahrani(dist, True, os.path.join(tmp, "k-nahrani"))
        if cil == dist or not os.path.isfile(os.path.join(cil, "soubory", "zprava.pdf")):
            chyby.append("k_nahrani(pdf_online=true): má se nahrát kopie celého webu i s originály")
        for pdf in (False, None):   # bez výslovného souhlasu originály nenahrávat
            cil = nasadit.k_nahrani(dist, pdf, os.path.join(tmp, "k-nahrani"))
            if cil == dist or os.path.exists(os.path.join(cil, "soubory")):
                chyby.append(f"k_nahrani(pdf_online={pdf}): v nahrávané složce jsou originály zpráv (soubory/)")
            if not all(os.path.isfile(os.path.join(cil, f)) for f in ("index.html", os.path.join("en", "index.html"))):
                chyby.append(f"k_nahrani(pdf_online={pdf}): chybí stránky webu")
        if not os.path.isfile(os.path.join(dist, "soubory", "zprava.pdf")):
            chyby.append("k_nahrani: lokální web přišel o originály zpráv")
        # šifrovaná kopie (nasadit.py heslo): stránky jen jako obal s heslem, originály nečitelné, neznámý soubor = stop
        try:
            uzel = nasadit.node()
        except SystemExit:
            uzel = None
        if uzel:
            import base64, hashlib
            open(os.path.join(dist, "index.html"), "w", encoding="utf-8").write("<html lang=\"cs\"><title>Přehled · Evido</title>TAJNE-DATA</html>")
            open(os.path.join(dist, "soubory", "zprava.pdf"), "w", encoding="utf-8").write("TAJNE-PDF")
            nasadit.SIFRA = os.path.join(tmp, "sifra.json")
            sul = os.urandom(16)
            json.dump({"klic": hashlib.pbkdf2_hmac("sha256", b"testovaci-heslo", sul, 100000, 32).hex(),
                       "sul": base64.b64encode(sul).decode(), "kol": 100000}, open(nasadit.SIFRA, "w"))
            for sl in ("kalendar", "fonts"):   # druhý jazyk webu (en/…) má vlastní kalendář a písma
                os.makedirs(os.path.join(dist, "en", sl), exist_ok=True)
            open(os.path.join(dist, "en", "kalendar", "termin.ics"), "w", encoding="utf-8").write("TAJNE-ICS")
            open(os.path.join(dist, "en", "fonts", "OFL.txt"), "w", encoding="utf-8").write("licence")
            cil = nasadit.k_nahrani(dist, True, os.path.join(tmp, "k-nahrani"))
            for f in ("index.html", os.path.join("en", "index.html"), os.path.join("soubory", "zprava.pdf"), os.path.join("en", "kalendar", "termin.ics")):
                obsah = open(os.path.join(cil, f), "rb").read()
                if b"TAJNE" in obsah or (f.endswith(".html") and b"x-evido-sifra" not in obsah):
                    chyby.append(f"šifrovaná kopie: {f} není zašifrovaný")
            sj = os.path.join(cil, "sifra.js")
            if not os.path.isfile(sj) or "__SUL__" in open(sj, encoding="utf-8").read():
                chyby.append("šifrovaná kopie: chybí sifra.js se solí")
            open(os.path.join(dist, "neco-noveho.json"), "w", encoding="utf-8").write("{}")
            try:
                nasadit.k_nahrani(dist, True, os.path.join(tmp, "k-nahrani"))
                chyby.append("šifrovaná kopie: neznámý soubor (neco-noveho.json) nezastavil nahrání")
            except SystemExit:
                pass
            if "TAJNE-PDF" not in open(os.path.join(dist, "soubory", "zprava.pdf"), encoding="utf-8").read():
                chyby.append("šifrování změnilo lokální web (má jen kopii)")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return chyby


def over_xss(dist, cti=None):
    """Web persony xss (škodlivé HTML a odkazy v textech i výčtech): žádný odkaz javascript: a po otevření stránek
    (a psaní do hledání) žádný dialog. Prohlížeč (playwright), je-li nainstalovaný; jinak jen kontrola souborů."""
    import html as h, re
    chyby = []
    for jm in sorted(os.listdir(dist)):
        if jm.endswith(".html"):
            t = cti(jm) if cti else open(os.path.join(dist, jm), encoding="utf-8").read()
            if re.search(r"""\s(?:href|src|action)=["']?\s*(?:java|vb)script:""", re.sub(r"[\x00-\x20]", "", h.unescape(t)).replace("href=", " href=").replace("src=", " src="), re.I):
                chyby.append(f"{jm}: odkaz javascript:")
            if re.search(r"<(?:script|img)[^>]*>\s*alert\(|<img src=x onerror", re.sub(r"<script[^>]*>.*?</script>", "", t, flags=re.S | re.I)):
                chyby.append(f"{jm}: neescapované HTML z dat")
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        return chyby
    import pathlib
    dialogy = []
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page()
            pg.set_default_timeout(3000)   # skryté pole nečekat 30 s
            pg.on("dialog", lambda d: (dialogy.append(f"{pg.url.rsplit('/', 1)[-1]}: {d.message}"), d.dismiss()))
            for jm in sorted(os.listdir(dist)):
                if not jm.endswith(".html"):
                    continue
                pg.goto(pathlib.Path(dist, jm).as_uri())
                pg.wait_for_timeout(100)
                for pole in pg.query_selector_all("input[type=search]"):
                    if not pole.is_visible():
                        continue
                    try:
                        for q in ("img", "onerror", "script"):
                            pole.fill(q)
                            pg.wait_for_timeout(120)
                    except Exception:   # skryté pole (menu v telefonu) nebo stránka mezitím přesměrovala
                        pass
            b.close()
    except Exception as chyba:   # prohlížeč chybí (playwright bez chromia) – stačí kontrola souborů
        print(f"   (prohlížeč pro test xss nejde spustit: {str(chyba)[:120]})")
    return chyby + [f"dialog: {d}" for d in dialogy]


def over_vypocty():
    """Výpočty webu proti referenčním případům z původních článků → seznam chyb."""
    import web
    chyby = []

    def sedi(co, je, ma, tol):
        if abs(je - ma) > tol:
            chyby.append(f"{co}: čekám {ma} ± {tol}, je {je:.2f}")
    # SCORE2 (PMID 34120177, abstrakt): 50 let, kuřák, TK 140, TC 5,5, HDL 1,3 – nízký region muž 5,9 / žena 4,2 %,
    # velmi vysoký 14,0 / 13,7 %; škály regionů ze Suppl. Methods Table 3 (web počítá s „high“ = Česko)
    regiony = {"nizky": {"muz": (-.5699, .7476), "zena": (-.7380, .7019)}, "velmi_vysoky": {"muz": (.5836, .8294), "zena": (.9412, .8329)},
               "stredni": {"muz": (-.1565, .8009), "zena": (-.3143, .7701)}}
    puvodni, puvodni_op = dict(web.SCORE2_REGION), dict(web.SCORE2_OP_REGION)
    try:
        for reg, muz, zena in (("nizky", 5.9, 4.2), ("velmi_vysoky", 14.0, 13.7)):
            web.SCORE2_REGION.update(regiony[reg])
            sedi(f"SCORE2 {reg} muž", web.score2("muz", 50, 140, 5.5, 1.3, True), muz, .1)
            sedi(f"SCORE2 {reg} žena", web.score2("zena", 50, 140, 5.5, 1.3, True), zena, .1)
        # SCORE2-Diabetes (PMID 37247330): střední region, 60 let, nekuřák, 140, TC 5,5, HDL 1,3
        web.SCORE2_REGION.update(regiony["stredni"])
        sedi("SCORE2-Diabetes muž (HbA1c 50, eGFR 90)", web.score2("muz", 60, 140, 5.5, 1.3, False, {"hba1c": 50, "egfr": 90, "vdg": 60}), 11.0, .1)
        sedi("SCORE2-Diabetes žena (HbA1c 70, eGFR 60)", web.score2("zena", 60, 140, 5.5, 1.3, False, {"hba1c": 70, "egfr": 60, "vdg": 50}), 12.7, .1)
        # SCORE2-OP (PMID 34120185, příklad z přílohy): 75 let, kuřák, 140, 5,5, 1,3 – nepřepočtené riziko muž 29,7 / žena 24,4 %
        web.SCORE2_OP_REGION.update({"muz": (0, 1), "zena": (0, 1)})
        sedi("SCORE2-OP muž", web.score2("muz", 75, 140, 5.5, 1.3, True), 29.7, .1)
        sedi("SCORE2-OP žena", web.score2("zena", 75, 140, 5.5, 1.3, True), 24.4, .1)
    finally:
        web.SCORE2_REGION.update(puvodni)
        web.SCORE2_OP_REGION.update(puvodni_op)
    # LIFE-CVD2 (PMID 38752762): 40letý kuřák, který přestane – zisk let bez příhody v nízkém 5,0 a velmi vysokém regionu 6,3;
    # Česko (high) musí ležet mezi nimi
    bez = web.life_cvd2("muz", 40, 140, 5.5, 1.3, True)[1]
    s = web.life_cvd2("muz", 40, 140, 5.5, 1.3, True, .60, .73)[1]
    zisk = web.vek_pri_preziti(s) - web.vek_pri_preziti(bez)
    if not 5.0 <= zisk <= 6.3:
        chyby.append(f"LIFE-CVD2: zisk let po odvykání (40 let, high region) {zisk:.2f} není mezi 5,0 a 6,3")
    # eGFR CKD-EPI 2009 (Levey 2009, PMID 19414839): ručně z rovnice
    sedi("eGFR muž 50 let, kreatinin 1,0 mg/dl", web.egfr_ckdepi2009(88.4, 50, "muz"), 87.4, .2)
    sedi("eGFR žena 50 let, kreatinin 0,7 mg/dl", web.egfr_ckdepi2009(61.88, 50, "zena"), 101.0, .2)
    sedi("eGFR žena 60 let, kreatinin 1,2 mg/dl", web.egfr_ckdepi2009(106.08, 60, "zena"), 49.1, .2)
    # FINDRISC (Lindström 2003): pásma 0–6, 7–11, 12–14, 15–20, 21–26 bodů
    sk = web.findrisc_skala("12–14")
    for pasmo in ("0–6 b.", "7–11 b.", "12–14 b.", "15–20 b.", "21–26 b."):
        if f'title="{pasmo}' not in sk:
            chyby.append(f"FINDRISC: chybí pásmo {pasmo}")
    if 'left:46.2%;width:7.7%' not in sk:
        chyby.append("FINDRISC: značka 12–14 bodů není na 46,2 % stupnice")
    # vitamin D: 1 µg = 40 IU (NIH ODS); jiné látky a jednotky beze změny
    for vstup, ma in ((("Vitamin D3", 1000, "IU"), (25.0, "µg")), (("vitamin D", 400, "iu"), (10.0, "µg")),
                      (("vitamin K", 100, "IU"), (100, "IU")), (("vitamin D3", 20, "µg"), (20, "µg"))):
        if web.na_jednotku_ul(*vstup) != ma:
            chyby.append(f"na_jednotku_ul{vstup}: čekám {ma}, je {web.na_jednotku_ul(*vstup)}")
    return chyby


def over_bezpecnost():
    """Odkazy a text z dat: nebezpečné schéma → "#", HTML escapované (e, md) → seznam chyb."""
    import web
    chyby = []
    for u in ("java\tscript:alert(1)", "JaVaScRiPt:alert(1)", "&#106;avascript:alert(1)", " javascript:alert(1)", "data:text/html,x", "vbscript:x"):
        if web.bezpecna_url(u) != "#":
            chyby.append(f"bezpecna_url({u!r}) propustí nebezpečný odkaz")
    for u in ("https://pubmed.ncbi.nlm.nih.gov/1/", "zdroj-a.html", "mailto:a@example.com", "tel:155"):
        if web.bezpecna_url(u) != u:
            chyby.append(f"bezpecna_url({u!r}) změní bezpečný odkaz")
    if "</script>" in web.e("</script><b>") or "<b>" in web.e("</script><b>"):
        chyby.append("e(): neescapuje HTML")
    m = web.md("# A</script>\n\n<script>alert(1)</script> text\n\n- <img src=x onerror=alert(1)>")
    if "<script" in m or "</script" in m or "<img" in m:
        chyby.append("md(): propustí HTML z přepisu")
    return chyby


def over_zacerneni_obraz():
    """Začernění fotky/skenu (zacerneni_obraz) na připraveném výstupu OCR – bez Tesseractu → seznam chyb."""
    import zacerneni, zacerneni_obraz as zo
    from PIL import Image
    radky = [["Pacient:", "Jan", "Vzorový,", "RČ", "850101/1234"], ["Tel.:", "+420", "601", "234", "567"],
             ["Hemoglobin", "135", "g/l", "LDL", "3,4", "mmol/l"], ["Vzorek", "85O1O11233"], ["Kód", "A12B34567"],
             ["Bytem:", "Nová", "12,", "Testov"]]
    tsv, boxy = ["level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext"], {}
    for r, slova in enumerate(radky, 1):
        x = 20
        for w, t in enumerate(slova, 1):
            sirka = 14 * len(t)
            conf = 20 if t == "A12B34567" else 90
            tsv.append(f"5\t1\t1\t1\t{r}\t{w}\t{x}\t{r * 60}\t{sirka}\t30\t{conf}\t{t}")
            boxy[(r, t)] = (x + sirka // 2, r * 60 + 15)   # střed slova
            x += sirka + 20
    im = Image.new("RGB", (1200, 450), (200, 200, 200))
    tmp = tempfile.mkdtemp(prefix="evido-test-obraz-")
    chyby = []
    try:
        zacerneni.uloz_hashe(zacerneni.vytvor_hashe(["Jan", "Vzorový"], ["Nová", "Testov"]), tmp)
        vysledek, pocty = zo.zacernit_obrazek(im, zo.slova("\n".join(tsv)), zacerneni.nacti_hashe(tmp))
        cerne = lambda k: vysledek.getpixel(boxy[k]) == (0, 0, 0)
        for k in [(1, "Jan"), (1, "Vzorový,"), (1, "850101/1234"), (2, "601"), (2, "567"), (4, "85O1O11233"),
                  (5, "A12B34567"), (6, "Nová"), (6, "Testov")]:
            if not cerne(k):
                chyby.append(f"nezakryto: {k[1]}")
        for k in [(1, "Pacient:"), (3, "Hemoglobin"), (3, "135"), (3, "3,4"), (3, "mmol/l"), (4, "Vzorek")]:
            if cerne(k):
                chyby.append(f"zakryt zdravotní údaj nebo popisek: {k[1]}")
        if vysledek.getpixel((boxy[(2, "601")][0] + 30, boxy[(2, "601")][1])) != (0, 0, 0):
            chyby.append("telefon: mezera mezi skupinami číslic zůstala vidět (má být jeden obdélník)")
        if im.getpixel(boxy[(1, "Jan")]) != (200, 200, 200):
            chyby.append("změnil se originál (má se kreslit do kopie)")
        ven = zo.uloz(vysledek, os.path.join(tmp, "z", "a.jpg"))
        if Image.open(ven).getexif():
            chyby.append("uložená kopie má EXIF (poloha GPS z mobilu by odešla s ní)")
        if "nejisté číslo" not in pocty or "dlouhé číslo" not in pocty:
            chyby.append(f"chybí preventivní zakrytí nejistého / dlouhého čísla: {dict(pocty)}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return chyby


def over_prouzek_foto():
    """Odečet močového proužku z fotky na umělých fotkách (otočená stupnice, dva sloupce, bledá políčka) → seznam chyb."""
    import prouzek_foto as pf
    tmp = tempfile.mkdtemp(prefix="evido-test-prouzek-")
    chyby = []
    try:
        for kw in [dict(seed=1), dict(seed=2, dva_sloupce=True, uhel=-9), dict(seed=3, otoceni_stupnice=90),
                   dict(seed=4, otoceni_stupnice=180, stupne={"nit": 0, "mal": 0, "bil": 0}), dict(seed=6, profil="urs10")]:
            cesta = os.path.join(tmp, "p.jpg")
            pravda = pf.vyrob_ukazku(cesta, **kw)
            v = pf.odecti(cesta, kw.get("profil", "urs14"))
            if "chyba" in v:
                chyby.append(f"{kw}: {v['chyba']}")
                continue
            for x in v["vysledky"]:
                ocek = pf.STUPNE[x["klic"]][0][pravda[x["klic"]]]
                if x["hodnota"] != ocek and x["jiste"]:
                    chyby.append(f"{kw}: {x['klic']} = {x['hodnota']} označeno jako jisté, správně {ocek}")
            if sum(x["hodnota"] == pf.STUPNE[x["klic"]][0][pravda[x["klic"]]] for x in v["vysledky"]) < len(v["vysledky"]) - 1:
                chyby.append(f"{kw}: víc než jedno políčko odečteno špatně")
        # data z hodinek (aktivita.py): kroky ze dvou zařízení se nesčítají, bdění a „v posteli“ se do spánku nepočítá,
        # libry → kg, nesmysl mimo meze pryč
        import aktivita, io
        R = lambda t, z, k, h, v, u="": (f'<Record type="{t}" sourceName="{z}" unit="{u}" startDate="{k} +0100" '
                                         f'endDate="{h} +0100" value="{v}"/>')
        Q = "HKQuantityTypeIdentifier"
        xml = ('<?xml version="1.0"?><HealthData locale="cs_CZ">'
               + R(Q + "StepCount", "iPhone", "2026-12-01 08:00:00", "2026-12-01 09:00:00", 4000)
               + R(Q + "StepCount", "Hodinky", "2026-12-01 08:00:00", "2026-12-01 09:00:00", 3000)
               + R(Q + "StepCount", "Hodinky", "2026-12-01 18:00:00", "2026-12-01 19:00:00", 3000)
               + R("HKCategoryTypeIdentifierSleepAnalysis", "Hodinky", "2026-11-30 23:00:00", "2026-12-01 03:00:00", "HKCategoryValueSleepAnalysisAsleepCore")
               + R("HKCategoryTypeIdentifierSleepAnalysis", "Hodinky", "2026-12-01 03:00:00", "2026-12-01 03:30:00", "HKCategoryValueSleepAnalysisAwake")
               + R("HKCategoryTypeIdentifierSleepAnalysis", "Hodinky", "2026-12-01 03:30:00", "2026-12-01 06:30:00", "HKCategoryValueSleepAnalysisAsleepREM")
               + R("HKCategoryTypeIdentifierSleepAnalysis", "iPhone", "2026-11-30 22:00:00", "2026-12-01 07:00:00", "HKCategoryValueSleepAnalysisInBed")
               + R(Q + "BodyMass", "Váha", "2026-12-01 07:00:00", "2026-12-01 07:00:00", 176.4, "lb")
               + R(Q + "RestingHeartRate", "Hodinky", "2026-12-01 20:00:00", "2026-12-01 20:00:00", 900)
               + "</HealthData>")
        dny, _ = aktivita.precti_apple(io.BytesIO(xml.encode()))
        if dny.get("2026-12-01") != {"kroky": 6000, "spanek_h": 7.0, "vaha_kg": 80.0}:
            chyby.append(f"aktivita: čekám kroky 6000 (jen hodinky), spánek 7 h, váha 80 kg, bez tepu 900 – je {dny.get('2026-12-01')}")
        # chat bez dotazů na povolení: číst jen osobní složku a skill, stahovat jen z ověřených zdrojů
        import chat
        if any(x in ("Read", "Glob", "Grep", "WebFetch") for x in chat.POVOLENO) or not all(
                x.startswith(("WebFetch(domain:", "Read(", "Glob(", "Grep(", "Bash(", "PowerShell(", "Write(", "Edit(")) or x in ("Skill", "WebSearch")
                for x in chat.POVOLENO):
            chyby.append("chat: povolení čtení nebo stahování bez omezení")
        # chat: nahrání → návrh → zápis jen z nabídnutých hodnot (chat_akce, bez Clauda a bez přestavby webu)
        import chat_akce
        chat_akce._prestav_web = lambda: None
        cesta = os.path.join(tmp, "chat.jpg")
        pf.vyrob_ukazku(cesta, seed=8)
        r = chat_akce.prouzek_nahrat(open(cesta, "rb").read())
        if r.get("chyba") or len(r.get("polozky", [])) != 14:
            chyby.append(f"chat: odečet fotky selhal: {r.get('chyba')}")
        else:
            hodn = {x["klic"]: x["hodnota"] for x in r["polozky"]}
            if not chat_akce.prouzek_zapsat(r["id"], "2026-12-20", {**hodn, "glu": "<script>"}).get("chyba"):
                chyby.append("chat: zápis přijal hodnotu, kterou okno nenabídlo")
            z = chat_akce.prouzek_zapsat(r["id"], "2026-12-20", hodn)
            lab = json.load(open(os.path.join(os.environ["EVIDO_ROOT"], "data", "laborator.json"), encoding="utf-8"))
            if not z.get("ok") or sum(1 for x in lab if x.get("datum") == "2026-12-20" and "_prouzek" in str(x.get("id"))) != 14:
                chyby.append(f"chat: zápis proužku neprošel: {z}")
            if not chat_akce.prouzek_zapsat(r["id"], "2026-12-20", hodn).get("chyba"):
                chyby.append("chat: stejný odečet šel zapsat dvakrát")
            if not any("proužek" in t for t in chat_akce.vezmi_poznamky()):
                chyby.append("chat: Claude se o zapsaném proužku nedozví (poznámka chybí)")
        if chat_akce.prouzek_nahrat(b"%PDF-1.4 x").get("chyba") is None:
            chyby.append("chat: PDF místo fotky proužku neodmítnuto")
        from PIL import Image
        Image.new("RGB", (800, 600), (235, 235, 230)).save(os.path.join(tmp, "svetly.jpg"))
        if "chyba" not in pf.odecti(os.path.join(tmp, "svetly.jpg")):
            chyby.append("světlá fotka bez proužku nehlásí chybu")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return chyby


def over_vyber_zakryti():
    """Výběr zakrytí na fotce (chat_akce.vyber): vypnutý návrh zůstane vidět, vlastní obdélník zakryje, podklad
    se schválením smaže a cizí obdélník neprojde → seznam chyb."""
    import chat_akce
    from PIL import Image
    zid = "test-vyber-" + str(os.getpid())
    slozka = os.path.join(os.environ["EVIDO_ROOT"], "pracovni", "kontrola", zid)
    os.makedirs(slozka, exist_ok=True)
    chyby = []
    try:
        Image.new("RGB", (400, 200), (255, 255, 255)).save(os.path.join(slozka, "z1.jpg"))
        s = {"n": 1, "typ": "obraz", "vlastni": [], "navrhy": [{"id": 0, "druh": "telefon", "zap": True, "box": [0.1, 0.1, 0.2, 0.2]},
                                                              {"id": 1, "druh": "rodné číslo", "zap": True, "box": [0.6, 0.1, 0.2, 0.2]}]}
        chat_akce._uloz_meta(zid, {"id": zid, "stav": "kontrola", "strany": [s], "druh": "png"})
        if chat_akce.vyber(zid, 1, {"0": False}, [[0.1, 0.6, 0.2, 0.2]]):
            chyby.append("výběr neprošel")
        im = Image.open(os.path.join(slozka, "s1.jpg")).convert("L")
        bod = lambda x, y: im.getpixel((int(x * 400), int(y * 200)))
        if bod(0.2, 0.2) < 200:
            chyby.append("vypnutý návrh je v kopii pořád černý")
        if bod(0.7, 0.2) > 50 or bod(0.2, 0.7) > 50:
            chyby.append("zapnutý návrh nebo vlastní obdélník v kopii chybí")
        if not chat_akce.vyber(zid, 1, {}, [["a", 0, 1, 1]]) or not chat_akce.vyber(zid, 1, {}, [[0, 0, 0, 0]]):
            chyby.append("vadný obdélník prošel")
        if chat_akce.zaklad(zid, 1) is None:
            chyby.append("podklad pro okno není k dispozici")
        # otočení doprava: obrázek na výšku, zapnutý návrh (rodné číslo) se otočí s ním; doleva zpět
        if chat_akce.otocit(zid, 1, 1):
            chyby.append("otočení neprošlo")
        im = Image.open(os.path.join(slozka, "s1.jpg")).convert("L")
        if im.size != (200, 400) or im.getpixel((160, 280)) > 50 or im.getpixel((40, 280)) < 200:
            chyby.append("po otočení zakrytí nesedí")
        chat_akce.otocit(zid, 1, -1)
        if Image.open(os.path.join(slozka, "s1.jpg")).size != (400, 200) or chat_akce.meta(zid)["strany"][0]["navrhy"][1]["box"] != [0.6, 0.1, 0.2, 0.2]:
            chyby.append("otočení tam a zpět nevrátilo původní stav")
        m, chyba = chat_akce.schvalit(zid)
        hotovo = os.path.join(os.environ["EVIDO_ROOT"], "pracovni", "zacernene", zid)
        if chyba or any(f.startswith("z") for f in os.listdir(hotovo)):
            chyby.append("po schválení zůstal nezačerněný podklad u kopie pro Clauda")
        if chat_akce.zaklad(zid, 1) is not None:
            chyby.append("podklad jde stáhnout i po schválení")
        # znovuověření (OCR nahrazené stubem): dřívější výběr zůstane, ruční začernění textu taky, „Přeskočit“ vrátí
        # přesně dřívější kopii, dvojí volání nic nerozbije
        m = chat_akce.meta(zid)
        orig = os.path.join(os.environ["EVIDO_ROOT"], "dokumenty", zid + ".png")
        os.makedirs(os.path.dirname(orig), exist_ok=True)
        Image.new("RGB", (400, 200), (255, 255, 255)).save(orig)
        m["original"] = "dokumenty/" + zid + ".png"
        m["strany"].append({"n": 2, "typ": "text", "pocty": {}})
        open(os.path.join(hotovo, "s2.txt"), "w", encoding="utf-8").write("Pacient [začerněno], nález v normě.")
        chat_akce._uloz_meta(zid, m, "zacernene")
        puvodni_s1 = open(os.path.join(hotovo, "s1.jpg"), "rb").read()
        def stub(z):
            mm = chat_akce.meta(z)
            sl = os.path.join(os.environ["EVIDO_ROOT"], "pracovni", "kontrola", z)
            Image.new("RGB", (400, 200), (255, 255, 255)).save(os.path.join(sl, "z1.jpg"))
            open(os.path.join(sl, "s2.txt"), "w", encoding="utf-8").write("Pacient Jan Vzorovy, nález v normě.")
            st = [{"n": 1, "typ": "obraz", "vlastni": [], "navrhy": [{"id": 0, "druh": "telefon", "zap": True, "box": [0.1, 0.1, 0.2, 0.2]},
                                                                      {"id": 1, "druh": "rodné číslo", "zap": True, "box": [0.6, 0.1, 0.2, 0.2]}]},
                  {"n": 2, "typ": "text", "pocty": {}}]
            chat_akce._vykresli(z, st[0])
            mm.update(stav="kontrola", strany=st, pocty={})
            chat_akce._uloz_meta(z, mm)
            return chat_akce._pro_okno(mm)
        puv, chat_akce.zpracuj = chat_akce.zpracuj, stub
        try:
            okno, chyba = chat_akce.znovu(zid)
        finally:
            chat_akce.zpracuj = puv
        m = chat_akce.meta(zid)
        if chyba or not okno.get("znovu") or [x["zap"] for x in m["strany"][0]["navrhy"]] != [False, True] or not m["strany"][0]["vlastni"]:
            chyby.append("znovuověření nevrátilo dřívější výběr: " + str(chyba))
        if "Jan Vzorovy" in open(os.path.join(slozka, "s2.txt"), encoding="utf-8").read():
            chyby.append("znovuověření zahodilo ruční začernění textu")
        if m.get("pocty", {}).get("telefon"):
            chyby.append("souhrn počítá vypnutý návrh jako zakrytý")
        chat_akce.vyber(zid, 1, {"0": True, "1": False}, [])
        chat_akce.nezpracovat(zid)
        if (chat_akce.meta(zid) or {}).get("stav") != "schvaleno" or open(os.path.join(hotovo, "s1.jpg"), "rb").read() != puvodni_s1 \
                or os.path.isdir(slozka):
            chyby.append("přeskočené znovuověření nevrátilo přesně dřívější kopii")
        # jednou schválenou zprávu „Přeskočit“ nesmaže ani bez zálohy
        shutil.move(hotovo, slozka)
        m = chat_akce.meta(zid)
        m["stav"] = "kontrola"
        Image.new("RGB", (400, 200), (255, 255, 255)).save(os.path.join(slozka, "z1.jpg"))
        chat_akce._uloz_meta(zid, m)
        chat_akce.nezpracovat(zid)
        if (chat_akce.meta(zid) or {}).get("stav") != "schvaleno":
            chyby.append("přeskočení smazalo dřív schválenou kopii")
        # kopie pro mobil: fotka i začerněný text jako stránky jednoho PDF, bez čitelného originálu
        tmp_m = tempfile.mkdtemp(prefix="evido-test-mobil-")
        try:
            jm = chat_akce.zacernena_kopie("dokumenty/" + zid + ".png", tmp_m)
            from pypdf import PdfReader
            if not jm or not jm.endswith(".pdf") or len(PdfReader(os.path.join(tmp_m, jm)).pages) != 2:
                chyby.append("kopie pro mobil nemá fotku i textovou stranu: " + str(jm))
            if chat_akce._text_na_obrazky("slovo " * 3000)[1:] == []:
                chyby.append("dlouhý text se nerozdělil na víc stránek")
        finally:
            shutil.rmtree(tmp_m, ignore_errors=True)
        os.remove(orig)
    finally:
        shutil.rmtree(slozka, ignore_errors=True)
        shutil.rmtree(os.path.join(os.environ["EVIDO_ROOT"], "pracovni", "zacernene", zid), ignore_errors=True)
    return chyby


def over_zacerneni():
    """Začernění textu zprávy (zacerneni.py): vymyšlené osobní údaje zmizí, zdravotní obsah zůstane → seznam chyb."""
    import re, zacerneni
    chyby = []
    tmp = tempfile.mkdtemp(prefix="evido-test-zacerneni-")
    try:
        zacerneni.uloz_hashe(zacerneni.vytvor_hashe(["Jan", "Vzorový"], ["Nová", "Testov"]), tmp)
        hashe = zacerneni.nacti_hashe(tmp)
        ulozeno = open(zacerneni.cesta(tmp), encoding="utf-8").read().lower()
        if any(s in ulozeno for s in ("vzorov", "testov", "nova", '"jan"')):
            chyby.append("zacerneni.json obsahuje čitelné jméno nebo adresu")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    text = ("Interní ambulance, MUDr. Petra Lékařová\n"
            "Pacient: Jan Vzorový, nar. 1. 1. 1985, RČ 850101/1234\n"
            "Bytem: Nová 12, 123 45 Testov\n"
            "Tel.: +420 601 234 567, mobil 602123456, e-mail jan.vzorovy@example.com\n"
            "Číslo pojištěnce: 8501011233\n"
            "IBAN CZ65 0800 0000 1920 0014 5399\n"
            "Kontaktní osoba: 0901 234 567 (SK), dátum narodenia: 1.1.1985\n"
            "DE: Krankenversichertennummer A123456789, geb. 01.01.1985, +49 30 1234567\n"
            "Bez lomítka: 8501011233Pacient\n"
            "Pana Vzorového jsme vyšetřili, panu Janu Vzorovému doporučujeme kontrolu.\n"
            "Anamnéza: I10 Esenciální hypertenze, odběr 12. 3. 2026, další kontrola 2026-06-12.\n"
            "Hemoglobin 135 g/l, LDL 3,4 mmol/l, Leukocyty 6,5 10^9/l, Trombocyty 250 10^9/l, glykémie 5,2 mmol/l.\n"
            "Doporučeno: kontrola za 3 měsíce, TK 135/85, puls 72/min, váha 82 kg.\n")
    vysledek, pocty = zacerneni.zacernit(text, hashe)
    for citlive in ("850101", "8501011233", "601 234 567", "602123456", "jan.vzorovy", "example.com", "1. 1. 1985",
                    "1.1.1985", "01.01.1985", "CZ65", "5399", "Nová", "123 45", "Testov", "Vzorov", "0901 234 567",
                    "A123456789", "30 1234567"):
        if citlive.lower() in vysledek.lower():
            chyby.append(f"zůstal citlivý údaj: {citlive}")
    if re.search(r"\bJan[a-z]*\b", vysledek):
        chyby.append("zůstalo křestní jméno")
    for zdravotni in ("I10 Esenciální hypertenze", "odběr 12. 3. 2026", "kontrola 2026-06-12", "Hemoglobin 135 g/l",
                      "LDL 3,4 mmol/l", "Leukocyty 6,5 10^9/l", "Trombocyty 250 10^9/l", "glykémie 5,2 mmol/l",
                      "kontrola za 3 měsíce", "TK 135/85", "puls 72/min", "váha 82 kg", "MUDr. Petra Lékařová", "Pacient"):
        if zdravotni not in vysledek:
            chyby.append(f"zakryl zdravotní obsah: {zdravotni}")
    for druh in ("jméno", "adresa", "rodné číslo", "telefon", "e-mail", "datum narození", "IBAN", "číslo pojištěnce"):
        if not pocty.get(druh):
            chyby.append(f"nic nezakryto jako [{druh}]")
    bez, _ = zacerneni.zacernit(text)   # bez nastavených hashů: vzory ano, jméno zůstane
    if "[rodné číslo]" not in bez or "Vzorového" not in bez:
        chyby.append("bez hashů: vzory se nezakryly nebo se zakrylo jméno")
    if "1234" in zacerneni.souhrn(pocty) or "Jan" in zacerneni.souhrn(pocty):
        chyby.append("souhrn vypisuje hodnoty")
    return chyby


def over_preklady():
    """Každá tabulka překladu (web_assets/preklady/<jazyk>.json) pokrývá všechny texty rozhraní testovacích osob
    a nemá klíče, které se už nepoužívají (preklad.py pokryti vse – stavby osob jednou pro všechny jazyky) → chyby."""
    chyby = []
    slozka = os.path.join(SKILL, "web_assets", "preklady")
    if not os.path.isdir(slozka) or not any(f.endswith(".json") for f in os.listdir(slozka)):
        return chyby
    tmp = tempfile.mkdtemp(prefix="evido-test-preklad-")
    os.makedirs(os.path.join(tmp, "data"))
    open(os.path.join(tmp, "data", "STAV.md"), "w", encoding="utf-8").close()   # prázdná osobní složka (nástroje ji vyžadují)
    try:   # seznam chybějících se zapíše do dočasné složky, ne do osobní
        r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(TOOLS, "preklad.py"), "pokryti", "vse"],
                           cwd=tmp, capture_output=True, text=True, encoding="utf-8", env={**os.environ, "EVIDO_ROOT": tmp})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    if r.returncode:
        bloky, j = {}, None
        for l in (r.stdout + r.stderr).splitlines():
            if l.startswith("== ") and l.endswith(" =="):
                j = l[3:-3]
            elif l.strip():
                bloky.setdefault(j, []).append(l)
        for j, radky in bloky.items():
            if radky and not radky[-1].startswith("Chybí: 0, zastaralé: 0"):
                chyby.append(f"{j}.json: " + " | ".join(radky[-4:])[:400] + f" (doplň: preklad.py pokryti {j})")
    return chyby


def over_agenti():
    """Codex a Antigravity: vygenerované AGENTS.md / skill / pravidla sedí se zdrojem; chat rozumí jejich výstupu
    (ukázky podle dokumentace – skutečné nástroje tu nejsou); volba nástroje přes EVIDO_AGENT."""
    import json, agenti, chat
    chyby = []
    if os.path.isfile(os.path.join(agenti.REPO, "CLAUDE.md")) and not agenti.kontrola_tiche():
        chyby.append("AGENTS.md / .agents/skills / .codex/rules neodpovídají zdroji – spusť agenti.py generuj")
    pr = agenti.pravidla_antigravity(originaly=True, chat=True)
    for x in ("command(curl)", "command(regex:git .*--no-verify)"):
        if x not in pr["deny"]:
            chyby.append(f"Antigravity: chybí zákaz {x}")
    if not any(x.startswith("read_file(") and x.endswith("/pracovni/kontrola)") for x in pr["deny"]) or \
            not any(x.endswith("/dokumenty)") for x in pr["deny"]):
        chyby.append("Antigravity: chybí zákaz čtení podkladů / originálů")
    if any("nasadit.py" in x or "zaloha.py" in x for x in pr["allow"]):
        chyby.append("Antigravity: chat smí nasazení nebo zálohu")
    codex = [{"type": "thread.started", "thread_id": "t-1"}, {"type": "turn.started"},
             {"type": "item.started", "item": {"id": "i1", "type": "command_execution",
              "command": "python -I -X utf8 .claude/skills/evido/tools/zapis.py pridat leky", "status": "in_progress"}},
             {"type": "item.completed", "item": {"id": "i2", "type": "agent_message", "text": "Zapsáno."}},
             {"type": "turn.completed", "usage": {}}]
    st = {"relace": None, "zmena": False, "konec": False}
    ev = list(chat._udalosti_codex([json.dumps(x) for x in codex] + ["nejson"], st))
    if not (st == {"relace": "t-1", "zmena": True, "konec": True} and {"typ": "text", "text": "Zapsáno."} in ev
            and any(e["typ"] == "stav" for e in ev)):
        chyby.append(f"chat: výstup Codexu špatně přečtený ({st}, {ev})")
    agy = [{"event": "init", "conversation_id": "c-1", "init": {"cwd": ".", "tools": []}},
           {"event": "step_update", "step_update": {"conversation_id": "c-1", "step_index": 1, "state": "ACTIVE", "step_type": "tool",
            "tool_info": {"name": "run_command", "parameters": {"command": "python -I -X utf8 .claude/skills/evido/tools/web.py build"}}}},
           {"event": "step_update", "step_update": {"conversation_id": "c-1", "step_index": 2, "state": "ACTIVE", "step_type": "agent_response", "text_delta": "Ahoj"}},
           {"event": "step_update", "step_update": {"conversation_id": "c-1", "step_index": 2, "state": "DONE", "step_type": "agent_response", "text_delta": "!"}},
           {"event": "result", "result": {"conversation_id": "c-1", "status": "SUCCESS", "response": "Ahoj!"}}]
    st = {"relace": None, "zmena": False, "konec": False}
    ev = list(chat._udalosti_agy([json.dumps(x) for x in agy], st))
    if not (st == {"relace": "c-1", "zmena": True, "konec": True} and "".join(e.get("text", "") for e in ev if e["typ"] == "text") == "Ahoj!"):
        chyby.append(f"chat: výstup Antigravity špatně přečtený ({st}, {ev})")
    st = {"relace": None, "zmena": False, "konec": False}
    ev = list(chat._udalosti_agy([json.dumps({"event": "result", "result": {"status": "ERROR", "error": {"message": "x"}}})], st))
    if not any(e["typ"] == "chyba" for e in ev):
        chyby.append("chat: chyba Antigravity se neukáže")
    puvodni = {k: os.environ.get(k) for k in ("EVIDO_AGENT", "EVIDO_CODEX")}
    try:
        os.environ["EVIDO_AGENT"], os.environ["EVIDO_CODEX"] = "codex", sys.executable   # libovolný existující soubor
        if chat.najdi_agenta() != ("codex", sys.executable):
            chyby.append("chat: EVIDO_AGENT=codex nevybere Codex")
    finally:
        for k, v in puvodni.items():
            os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
    return chyby


def over_zamky():
    """Tvrdé zámky: settings.json žádá potvrzení pushe a zakazuje obcházení; hook osobní složky push vždy zastaví."""
    import json, zamky
    chyby = []
    nast = os.path.join(SKILL, "..", "..", "settings.json")
    if os.path.isfile(nast):   # skill zkopírovaný bez repa nastavení nemá
        p = json.load(open(nast, encoding="utf-8")).get("permissions", {})
        if "Bash(git push*)" not in p.get("ask", []):
            chyby.append("settings.json: git push nečeká na potvrzení člověkem")
        for d in ("Bash(git add -f*)", "Bash(git * --no-verify*)", "Bash(curl *)", "Edit(.claude/settings.json)", "Read(**/pracovni/kontrola/**)"):
            if d not in p.get("deny", []):
                chyby.append(f"settings.json: chybí zákaz {d}")
    sh = shutil.which("sh")
    if sh:
        tmp = tempfile.mkdtemp(prefix="evido-test-zamky-")
        try:
            hook = os.path.join(tmp, "pre-push")
            with open(hook, "w", encoding="utf-8", newline="\n") as f:
                f.write(zamky.HOOK_DATA)
            if subprocess.run([sh, hook], capture_output=True).returncode == 0:
                chyby.append("hook osobní složky push nezastavil")
            if zamky.stav_hooku(hook, zamky.HOOK_DATA) != "platí" or zamky.stav_hooku(hook, zamky.HOOK_SKILL) != "zastaralý":
                chyby.append("zamky.stav_hooku špatně pozná vlastní hook")
            open(hook, "w").write("#!/bin/sh\nexit 0\n")
            if zamky.stav_hooku(hook, zamky.HOOK_DATA) != "cizí":
                chyby.append("zamky.stav_hooku by přepsal cizí hook")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return chyby


def over_licence():
    """Licence skillu (.claude/skills/evido/LICENSE) má stejné znění jako licence v kořeni repa (je-li skill v repu)."""
    koren = os.path.join(SKILL, "..", "..", "..", "LICENSE")
    if not os.path.isfile(koren):   # skill zkopírovaný bez repa
        return []
    cti = lambda f: open(f, encoding="utf-8").read().replace("\r\n", "\n").strip()
    return [] if cti(koren) == cti(os.path.join(SKILL, "LICENSE")) else ["LICENSE skillu se liší od LICENSE v kořeni repa"]


def over_cista_kopie():
    """Skill zkopírovaný do prázdné složky (jako čistý klon bez personal-data/): testy proběhnou a nástroj nikde nehlásí,
    že bere data odjinud („Používám data v …“)."""
    tmp = tempfile.mkdtemp(prefix="evido-test-kopie-")
    try:
        cil = os.path.join(tmp, ".claude", "skills", "evido")
        shutil.copytree(SKILL, cil, ignore=shutil.ignore_patterns("__pycache__", "node_modules"))
        kod, out = spust([os.path.join(cil, "tools", "testy.py"), "--jen", "novy"], tmp)
        chyby = []
        if kod:
            chyby.append("testy z čisté kopie: " + " | ".join(l for l in out.splitlines() if "CHYBA" in l or "Error" in l or "Nenašel" in l)[:600])
        if "Používám data v" in out:
            chyby.append("testy z čisté kopie sahají na data mimo dočasnou složku")
        return chyby
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv):
    if len(argv) > 1 and argv[1] in ("-h", "--help"):
        print(__doc__)
        return 2
    nechat = "--nechat" in argv
    jen = argv[argv.index("--jen") + 1] if "--jen" in argv and argv.index("--jen") + 1 < len(argv) else None
    persony = ["novy"] + sorted(d for d in os.listdir(TESTY) if os.path.isdir(os.path.join(TESTY, d)))
    if jen:
        persony = [p for p in persony if p == jen]
    # web.py a nasadit.py při importu hledají osobní složku: dát jim dočasného nového uživatele, nikdy skutečná data
    zaklad = tempfile.mkdtemp(prefix="evido-test-zaklad-")
    kod, out = spust([os.path.join(TOOLS, "zalozit.py"), "--cil", zaklad], zaklad)
    if kod:
        print("CHYBA zalozit.py: " + out)
        return 1
    os.environ["EVIDO_ROOT"] = os.path.join(zaklad, "personal-data")
    testy = [(over_cil_vahy, "cíl váhy (stav pod grafem)"), (over_podnuz, "hra Pod nůž! (prahy bez kalorií a cukru)"), (over_vyroky_kladne, "hry: kladné výroky, nikdy stejné hodnoty"),
             (over_python310, "nástroje bez syntaxe jen pro Python 3.12 (slibujeme 3.10+)"),
             (over_originaly, "originály zpráv (jen z osobní složky; bez souhlasu pdf_online → nenahrát)"),
             (over_vypocty, "výpočty (SCORE2, LIFE-CVD2, eGFR, FINDRISC, jednotky vitaminu D)"),
             (over_bezpecnost, "bezpečnost odkazů a textu z dat"), (over_zacerneni, "začernění osobních údajů v textu zpráv"), (over_zacerneni_obraz, "začernění fotek a skenů (OCR výstup → černé obdélníky)"), (over_vyber_zakryti, "výběr zakrytí na fotce (návrhy vypnout, vlastní přidat, podklad pryč)"), (over_prouzek_foto, "močový proužek z fotky (umělé fotky, nic jistě špatně; zápis z chatu)"), (over_zamky, "tvrdé zámky soukromí (settings.json, git hook)"), (over_agenti, "Codex a Antigravity (AGENTS.md, pravidla, výstup chatu)"), (over_licence, "licence skillu = licence repa")]
    # pomalé části (persony, čistá kopie) běží souběžně – každá ve vlastní dočasné složce a vlastních procesech
    from concurrent.futures import ThreadPoolExecutor
    import time
    start = time.time()
    trvani = {}

    def mer(klic, fn, *a):   # jak dlouho která část běžela (cíl: celé testy do 2 minut)
        t = time.time()
        try:
            return fn(*a)
        finally:
            trvani[klic] = time.time() - t
    pool = ThreadPoolExecutor(max_workers=12)
    preklady = pool.submit(mer, "preklady", over_preklady) if not jen else None
    kopie = pool.submit(mer, "kopie", over_cista_kopie) if not jen else None
    bezi = [(p, pool.submit(mer, p, over, p, nechat)) for p in persony]
    selhalo = 0
    try:
        for fn, popis in testy:
            chyby = mer(popis, fn)
            print(f"{'OK ' if not chyby else 'CHYBA'} {popis}")
            for c in chyby:
                print("   - " + c)
            selhalo += bool(chyby)
        if kopie:
            testy.append((over_cista_kopie, ""))
            chyby = kopie.result()
            print(f"{'OK ' if not chyby else 'CHYBA'} testy z čisté kopie skillu (bez personal-data/)")
            for c in chyby:
                print("   - " + c)
            selhalo += bool(chyby)
        if preklady:
            testy.append((over_preklady, ""))
            chyby = preklady.result()
            jaz = ", ".join(sorted(f[:-5] for f in os.listdir(os.path.join(SKILL, "web_assets", "preklady")) if f.endswith(".json")))
            print(f"{'OK ' if not chyby else 'CHYBA'} překlady rozhraní ({jaz}): nic nechybí, nic navíc")
            for c in chyby:
                print("   - " + c)
            selhalo += bool(chyby)
        for p, f in bezi:
            chyby, tmp = f.result()
            print(f"{'OK ' if not chyby else 'CHYBA'} {p}" + (f"  ({tmp})" if nechat else ""))
            for c in chyby:
                print("   - " + c)
            selhalo += bool(chyby)
    finally:
        pool.shutdown(wait=True)
        shutil.rmtree(zaklad, ignore_errors=True)
    nejdele = ", ".join(f"{k[:30]} {v:.0f} s" for k, v in sorted(trvani.items(), key=lambda x: -x[1])[:4])
    print(f"Hotovo: {len(persony) + len(testy) - selhalo}/{len(persony) + len(testy)} v pořádku za {time.time() - start:.0f} s"
          f" (nejdéle: {nejdele}).")
    return 1 if selhalo else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
