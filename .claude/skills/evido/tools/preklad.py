#!/usr/bin/env python3
"""Překlad rozhraní webu (menu, nadpisy, tlačítka, vysvětlivky) – data uživatele se nepřekládají (jsou v jeho jazyce).

Jak to funguje: web se generuje česky; při jiném jazyce (profil `jazyk`) se v hotovém HTML nahradí texty rozhraní
podle tabulky `web_assets/preklady/<jazyk>.json`. Klíčem je text uzlu, ve kterém jsou čísla, data a vložený text
z dat nahrazené zástupci: {0}, {1} … (čísla), {D0} … (data), {X} (text z dat uživatele).
„3 věci k vyřízení“ i „5 věcí k vyřízení“ tak mají jeden řádek tabulky.

Použití (z kořene projektu, na Windows `python -I -X utf8 …`):
  preklad.py vytahni [jazyk]   sestaví web nanečisto s ANONYMIZOVANÝMI daty (do tabulky se nedostane nic osobního),
                               vytáhne texty rozhraní, které v tabulce chybí → pracovni/preklad_<jazyk>_chybi.json
  preklad.py chybi [jazyk]     sestaví web v daném jazyce nanečisto (anonymně) a vypíše, co zůstalo česky
  preklad.py pokryti [jazyk]   pro nového uživatele a všechny testovací osoby (tests/, každá v dočasné složce) vypíše
                               texty, které v tabulce chybí, a zastaralé klíče, které už web nepoužívá; kód 1 = něco
  preklad.py prohlizec [jazyk] totéž v prohlížeči (Playwright): po spuštění skriptů vypíše česká slova, která zůstala
                               na stránkách – odhalí i texty skládané ve skriptech, které „chybi“ nevidí
Tabulka: {"texty": {"<český klíč>": "<překlad>"}, "js": {"<český řetězec ve skriptu>": "<překlad>"},
          "chat": {"<text okna chatu (chat.js)>": "<překlad>"}}
"""
import html as H, json, os, re, shutil, sys, tempfile

SKILL = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spolecne import ROOT as KOREN   # osobní složka (personal-data/)
PREKLADY = os.path.join(SKILL, "web_assets", "preklady")

SKRIPT = re.compile(r"(<script\b[^>]*>.*?</script>|<style\b[^>]*>.*?</style>)", re.S)
UZEL = re.compile(r">([^<>]+)<")
ATRIBUT = re.compile(r'\b(title|placeholder|aria-label|alt|data-tip)="([^"]*)"')
DATUM_RE = r"\b\d{1,2}\. ?\d{1,2}\.(?: \d{4})?(?!\d)"
DATUM = re.compile(r"\b(\d{1,2})\. ?(\d{1,2})\.(?: (\d{4}))?(?!\d)")
CISLO_RE = r"\d+(?:,\d+)?"
CISLO = re.compile(r"(?<![\w{])\d+(?:,\d+)?(?![\w}])")
ZASTUPCE = re.compile(r"Zq\d+")
CESKE = re.compile(r"[áčďéěíňóřšťúůýžÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ]")
# ve slovenštině je většina české diakritiky taky – česky je jen ř, ů, ě a slova, která slovenština nemá
CESKE_SK = re.compile(r"[řůěŘŮĚ]")
# (ne „zdraví, výsledky, nastavení, také, nebo“ – i slovenské tvary: „o zdraví“, „v nastavení“, nebo = obloha)
CESKA_SLOVA_SK = {"není", "jste", "jsou", "jsem", "když", "který", "která", "které", "kterou", "jako", "pouze", "jen",
                  "pro", "zda", "co", "jak", "proč", "tady", "teď", "dnešní", "lékař", "léky", "zpráva", "zprávy", "potíže", "hledat"}


def je_cesky(slovo, jazyk):
    """Slovo, které v textu jazyka `jazyk` zůstalo česky (diakritika; u slovenštiny jen čistě česká písmena a slova)."""
    if jazyk == "sk":
        return bool(CESKE_SK.search(slovo)) or slovo.lower() in CESKA_SLOVA_SK
    return bool(CESKE.search(slovo))
# vlastní názvy s diakritikou, které v překladu zůstávají (úřady, značky) – nejsou nepřeložený text
VLASTNI_NAZVY = re.compile(r"SÚKL|ÚZIS|SZÚ|ČLS JEP|ČR|Čeština|sautéed"   # sautéed = anglický název zdroje (Ciqual)
                           # hra Víc, nebo míň?: databáze, výrobci, značky a česká jídla jménem; francouzské názvy záznamů Ciqual
                           r"|Plzeňský Prazdroj|Nestlé|Studentská pečeť|Dobré ráno|Tuzemák|Větrník|Svíčková|chlebíček"
                           r"|chlupaté knedlíky|[Bb]ábovka|[Šš]kubánky|[Vv]lašský|[Pp]ochoutkový|pâté|Canapés|gélifié")
JS_RETEZEC = re.compile(r'"([^"\\\n{}<>]*[áčďéěíňóřšťúůýžÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ][^"\\\n{}<>]*)"'
                        r"|'([^'\\\n{};<>]*[áčďéěíňóřšťúůýžÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ][^'\\\n{};<>]*)'")
# druh výsledku hledání: „"k": "…"“ v indexu (hledat.js) a klíče mapy priorit „'…':číslo“ (evRad) – i bez diakritiky
# („Prevence“, „Rodina“, „Strava“), které JS_RETEZEC nevidí; obojí se musí přeložit stejně
DRUH_HLEDANI = re.compile(r'(?<="k": ")([^"\\\n]+)(?=")|(?<=[{,\s]\')([^\'\\\n]+)(?=\':\d)')
# nadpis karty v datech JSON („"t": "Kroky"“) bez diakritiky – JS_RETEZEC ho nevidí; přes tabulku textů (i s čísly)
NADPIS_BEZ_DIAKR = re.compile(r'(?<="t": ")([^"\\\náčďéěíňóřšťúůýžÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ]+)(?=")')
JSON_USEK = re.compile(r'"\s*[,:]\s*"')   # „…", "…“ / „…": "…“ uvnitř '…' = úsek dat JSON, ne řetězec
DESET = re.compile(r"(?<=\d),(?=\d)")
MES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def tabulka(jazyk):
    p = os.path.join(PREKLADY, f"{jazyk}.json")
    t = json.load(open(p, encoding="utf-8")) if os.path.isfile(p) else {}
    return {d: {k: v for k, v in t.get(d, {}).items() if v} for d in ("texty", "js", "chat")}


def normalizuj(text):
    """'Stav k 2. 12. 2026, 3 věci' → ('Stav k {D0}, {0} věci', ['2. 12. 2026'], ['3'])"""
    data, cisla = [], []

    def d(m):
        data.append(m.group(0))
        return "{D%d}" % (len(data) - 1)

    def c(m):
        cisla.append(m.group(0))
        return "{%d}" % (len(cisla) - 1)
    t = ZASTUPCE.sub("{X}", text)
    t = DATUM.sub(d, t)
    t = CISLO.sub(c, t)
    return t, data, cisla


def datum_en(s):
    m = DATUM.fullmatch(s.strip())
    if not m:
        return s
    den, mes, rok = int(m.group(1)), int(m.group(2)), m.group(3)
    return (f"{den} {MES[mes - 1]}" + (f" {rok}" if rok else "")) if 1 <= mes <= 12 else s


def datum_de(s):
    """„2. 12. 2026“ → „2.12.2026“ (DIN 5008)."""
    m = DATUM.fullmatch(s.strip())
    if not m:
        return s
    return f"{int(m.group(1))}.{int(m.group(2))}." + (m.group(3) or "")


# formáty jazyka rozhraní: (datum z českého „2. 12. 2026“, desetinný oddělovač); jazyk bez záznamu = české formáty
LOKALE = {"en": (datum_en, "."), "de": (datum_de, ",")}
JAZYK = "cs"   # nastaví preloz_html


def fdatum(s):
    return LOKALE.get(JAZYK, (lambda x: x, ","))[0](s)


def fcislo(s):
    return s.replace(",", LOKALE.get(JAZYK, (None, ","))[1])


def fmt_text(text):
    """Data a desetinná čísla v textu bez překladu (text z dat) do formátu jazyka."""
    t = DATUM.sub(lambda m: fdatum(m.group(0)), text)
    return DESET.sub(LOKALE.get(JAZYK, (None, ","))[1], t)


_VZORY = {}


def vzory(T):
    """Klíče se zástupcem {X} (text z dat uprostřed věty) → regulární výrazy."""
    k = id(T)
    if k not in _VZORY:
        vz = []
        for klic, cil in T.items():
            if "{X}" not in klic:
                continue
            casti = re.split(r"(\{X\}|\{D\d+\}|\{\d+\})", klic)
            r, x = "", 0
            for c in casti:
                if c == "{X}":
                    r += f"(?P<X{x}>.+?)"
                    x += 1
                elif re.fullmatch(r"\{D\d+\}", c):
                    r += f"(?P<D{c[2:-1]}>{DATUM_RE})"
                elif re.fullmatch(r"\{\d+\}", c):
                    r += f"(?P<N{c[1:-1]}>{CISLO_RE})"
                else:
                    r += re.escape(c)
            try:
                vz.append((re.compile(r + r"\Z", re.S), cil))
            except re.error:
                pass
        _VZORY[k] = vz
    return _VZORY[k]


def dosad(cil, g):
    x = 0
    while "{X}" in cil and f"X{x}" in g:
        cil = cil.replace("{X}", g[f"X{x}"], 1)
        x += 1
    for kk, vv in g.items():
        if vv is None or kk[0] == "X":
            continue
        if kk[0] == "D":
            cil = cil.replace("{%s}" % kk, fdatum(vv))
        else:
            cil = cil.replace("{%s}" % kk[1:], fcislo(vv))
    return cil


def preloz_text(text, T):
    jadro = text.strip()
    if not jadro:
        return text
    if not re.search(r"[A-Za-zÀ-ž]", jadro):   # samotné datum / číslo → formát jazyka
        return fmt_text(text)
    if jadro in T:
        cil = T[jadro]
    else:
        klic, data, cisla = normalizuj(jadro)
        if klic in T:
            cil = T[klic]
            for i, x in enumerate(data):
                cil = cil.replace("{D%d}" % i, fdatum(x))
            for i, x in enumerate(cisla):
                cil = cil.replace("{%d}" % i, fcislo(x))
        else:
            for rx, c in vzory(T):
                m = rx.match(jadro)
                if m:
                    cil = dosad(c, m.groupdict())
                    break
            else:
                # bez překladu (text z dat): aspoň data a desetinná čísla ve formátu jazyka
                return fmt_text(text)
    zac = text[:len(text) - len(text.lstrip())]
    kon = text[len(text.rstrip()):]
    return zac + cil + kon


# okno chatu (web_assets/chat.js): překládá se jen textová část (tabulky T a NAVRHY…) – přesně podle „chat“,
# i texty bez diakritiky („Poslat“); zbytek skriptu (CSS, kód) zůstane netknutý. Vlastní část tabulky proto, že klíče
# z „js“ se v ostatních skriptech nahrazují i jako podřetězce (krátké „ze“ by je rozbilo).
CHAT_LITERAL = re.compile(r'"((?:[^"\\\n]|\\.)*)"')
CHAT_NEPREKLADAT = {"Claude · Evido", "PDF", "100 %", "cs"}


def chat_texty(js):
    a, b = js.find("var T = {"), js.find('fetch("/api/chat/stav"')
    if a < 0 or b < a:
        return a, b, []
    return a, b, [t for t in CHAT_LITERAL.findall(js[a:b])
                  if re.search(r"[A-Za-zÀ-ž]{2}", t) and not re.fullmatch(r"[a-z]+-[a-z-]+", t) and t.strip() not in CHAT_NEPREKLADAT]


def preloz_chat(js, jazyk):
    if jazyk in ("cs", "", None):
        return js
    J = tabulka(jazyk)["chat"]
    a, b, _ = chat_texty(js)
    if a < 0:
        return js
    def lit(m):   # klíč tabulky je bez okrajových mezer („Strana “ → „Strana“), mezery zůstanou
        v = m.group(1)
        k = v.strip()
        if k not in J:
            return m.group(0)
        return '"' + v[:len(v) - len(v.lstrip())] + J[k].replace('"', "'") + v[len(v.rstrip()):] + '"'
    usek = CHAT_LITERAL.sub(lit, js[a:b])
    return js[:a] + usek + js[b:]


def preloz_html(html, jazyk):
    global JAZYK
    if jazyk in ("cs", "", None):
        return html
    JAZYK = jazyk
    tab = tabulka(jazyk)
    T, J = tab["texty"], tab["js"]
    casti = SKRIPT.split(html)
    out = []
    for i, c in enumerate(casti):
        if i % 2:   # skript / styl: přesně zadané řetězce, pak české řetězcové literály přes tabulku textů
            if c.startswith("<script"):
                # nejdřív celé literály (přesně z „js“, jinak vzor z „texty“), teprve pak kousky – jinak by krátký klíč
                # („denně“) přepsal kus delší věty a ta by se v tabulce už nenašla.
                # '…' s úsekem JSON uvnitř („McDonald's“ mezi dvěma apostrofy) není řetězec – nesahat
                def lit(m):
                    if m.group(1) is not None:
                        v = m.group(1)
                        return '"' + (J[v] if v in J else preloz_text(v, T)).replace('"', "'") + '"'
                    v = m.group(2)
                    if JSON_USEK.search(v):
                        return m.group(0)
                    return "'" + (J[v] if v in J else preloz_text(v, T)).replace("'", "’") + "'"
                c = NADPIS_BEZ_DIAKR.sub(lambda m: (J.get(m.group(1)) or preloz_text(m.group(1), T)).replace('"', "'"), c)
                c = DRUH_HLEDANI.sub(lambda m: (lambda v: J.get(v) or T.get(v) or v)(m.group(1) or m.group(2)), c)
                c = JS_RETEZEC.sub(lit, c)
                for k in sorted(J, key=len, reverse=True):
                    c = c.replace(k, J[k].replace("'", "’"))   # apostrof by ukončil řetězec v '…'

            out.append(c)
            continue
        c = UZEL.sub(lambda m: ">" + H.escape(preloz_text(H.unescape(m.group(1)), T), quote=False) + "<", c)
        c = ATRIBUT.sub(lambda m: f'{m.group(1)}="' + H.escape(preloz_text(H.unescape(m.group(2)), T)) + '"', c)
        out.append(c)
    vysl = "".join(out)
    if jazyk in ("de", "en"):   # citace „Hooper L a kol.“ (i v datech her bez diakritiky) → mezinárodní „et al.“; slovenština má „a kol.“ taky
        vysl = re.sub(r"(?<=\S) a kol\.(?=[\s<\"',)]|$)", " et al.", vysl)
    return vysl.replace('<html lang="cs">', f'<html lang="{jazyk}">', 1)


# ---------- vytažení textů rozhraní (nanečisto, anonymně) ----------
_ZNAME = None
_MAPA = {}


def latka_obecne(v):
    """Složka doplňku: místo textu z dat jen obecný název živiny bez diakritiky (zinc, vitamin d…), má-li horní hranici –
    aby se v anonymní stavbě vykreslil pruh dávky a jeho popisek (a dostal se do kontroly překladů). Jinak jako ostatní text."""
    web = sys.modules.get("web")
    u = web.ul_pro(v) if web and isinstance(v, str) else None
    return web.UL_ASCII.get(u[0], u[0]) if u else anonymizuj(v)


def anonymizuj(x):
    """Každý text z dat → „Zq<n>“ (ASCII, stejná hodnota = stejný zástupce, aby fungovaly odkazy mezi záznamy).
    Zůstanou jen data (RRRR-MM-DD), čísla a výčtové hodnoty, které zná kód webu (jsou ve web.py v uvozovkách) –
    na nich závisí rozhraní. Tak se do tabulky překladů nedostane nic z dat uživatele (ani URL, ID či typy měření)."""
    global _ZNAME
    if _ZNAME is None:
        src = open(os.path.join(SKILL, "tools", "web.py"), encoding="utf-8").read()
        _ZNAME = set(re.findall(r'"([a-z0-9_]+)"', src))
    if isinstance(x, dict):
        return {k: ("" if k == "prepis" else latka_obecne(v) if k == "latka" else anonymizuj(v)) for k, v in x.items()}
    if isinstance(x, list):
        return [anonymizuj(v) for v in x]
    if isinstance(x, str) and x and not re.fullmatch(r"\d{4}(-\d{2}){0,2}", x) and x not in _ZNAME:
        if x not in _MAPA:
            _MAPA[x] = f"Zq{len(_MAPA) + 1}"
        return _MAPA[x]
    return x


def sestav(jazyk, cil):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import web
    puv = web.nacti
    web.nacti = lambda soubor: anonymizuj(puv(soubor))
    web.OUT = cil
    web.BEZ_OSOBNIHO = True
    web.VYNUCENY_JAZYK = jazyk
    web.PRIMARNI_JAZYK, web.ALT_JAZYK = "cs", jazyk   # i přepínač jazyka v Nastavení
    try:
        web.build()
    finally:
        web.nacti = puv


def hesla_slovnicku():
    """Texty hesel českého slovníčku (web_assets/slovnik.json): v indexu hledání je jiný jazyk bere ze svého
    slovnik.<jazyk>.json, takže se nepřekládají tabulkou."""
    try:
        sl = json.load(open(os.path.join(SKILL, "web_assets", "slovnik.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return set()
    g = set()
    for h in sl:
        g |= {h.get("kratce", ""), h.get("dlouze", ""), " ".join(h.get("termy", [])) + " " + h.get("dlouze", "")}
        g |= set(h.get("termy", []))
    return {x.strip() for x in g if x.strip()}


# texty, které anonymní stavba nikdy neukáže (vznikají jen ze skutečných čísel nebo podle dnešního data) – v tabulkách
# zůstávají, i když je pokryti v žádné personě nenajde; nový takový text sem přidej a přelož ručně
JEN_S_DATY = {
    "ověřit", "· za {0} den", "· za {0} dny", "· za {0} dní",
    "za {0} den", "za {0} dny", "za {0} dní", "za {0} měsíc", "za {0} měsíce", "za {0} měsíců", "za {0} rok", "za {0} roky", "za {0} let",   # značka nespolehlivé hodnoty; skloňování podle počtu dní do termínu
    "Originál na tomto počítači chybí.",   # zpráva s „soubor“, jehož soubor na disku chybí – testovací osoby to nemají
    "Toto číslo nemůže být správně – nejspíš překlep při přepisu. Ověřte ho podle originálu zprávy.",
    "Číslo přepsané z fotky, zatím neověřené. Porovnejte ho s originálem zprávy.",
    "Poslední číslo je potřeba ověřit podle originálu zprávy.",
    "Takovou hodnotu člověk mít nemůže – nejspíš jde o překlep při přepisu. Do simulací a výpočtů rizika se nepočítá.",
    "Bylo přepsané z fotky a zatím ho nikdo nezkontroloval. Do simulací a výpočtů rizika se nepočítá.",
    # Laboratoř: skupiny podle názvu parametru a souhrn „mimo normu“ – anonymní stavba názvy parametrů nemá
    "Tuky v krvi (cholesterol)", "Cukr", "Játra", "Ledviny a minerály", "Železo", "Štítná žláza", "Zánět", "Vitaminy",
    "Srážení krve", "Moč", "Infekce", "Autoprotilátky", "Hormony a nádorové markery", "Likvor (mozkomíšní mok)", "Spermiogram",
    "Z {0} vyšetřených hodnot je při posledním měření mimo normu {1}:",
    "Z {0} vyšetřených hodnot jsou při posledním měření mimo normu {1}:",
    "Neznamená to hned nemoc – proberte je s lékařem.", "Neznamená to hned nemoc – proberte je s lékařem; ostatní jsou v normě.",
    "{0} mimo normu", "norma neuvedena", "neuvedeny",
}


def uzly_rozhrani(slozka):
    nalez = {}
    hesla = hesla_slovnicku()
    for f in sorted(os.listdir(slozka)):
        if not f.endswith(".html") and f not in ("hledat.js", "chat.js"):
            continue
        t = open(os.path.join(slozka, f), encoding="utf-8").read()
        if f == "chat.js":   # okno chatu: jen jeho textové tabulky (preloz_chat)
            casti, texty = [], [("c", x) for x in chat_texty(t)[2]]
        else:
            if f == "hledat.js":   # index hledání se překládá jako skript (web.py zapis_soubor)
                t = "<script>" + t + "</script>"
            casti = SKRIPT.split(t)
            texty = []
        for i, c in enumerate(casti):
            if i % 2:
                # řetězce s čísly jsou z dat (index hledání: počty, data odběrů) – překládají se vzory v „texty“, ne přesně
                texty += [("js", m.strip()) for m in re.findall(r">([^<>`$]*[áčďéěíňóřšťúůýžÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ][^<>`$]*)<", c) if m.strip() and "Zq" not in m and not re.search(r"[=(){}\[\];'\"]", m)]
                texty += [("js", a or b) for a, b in DRUH_HLEDANI.findall(c) if "Zq" not in (a or b) and not re.match(r"[a-z]:", a or b)]   # d:…, r:… = interní kód
                texty += [("js", a or b) for a, b in JS_RETEZEC.findall(c)
                          if len(a or b) < 200 and "Zq" not in (a or b) and not re.search(r"\d", a or b) and not (b and JSON_USEK.search(b))]
                # řetězce s čísly (karty „Objevujte“, popisky) – jako vzor textu s {0}, překládá je tabulka „texty“
                # (preloz_html je v literálech hledá přes preloz_text); s textem z dat (Zq…) ne
                texty += [("t", a or b) for a, b in JS_RETEZEC.findall(c)
                          if len(a or b) < 300 and "Zq" not in (a or b) and re.search(r"\d", a or b) and not (b and JSON_USEK.search(b))]
                continue
            texty += [("t", H.unescape(m)) for m in UZEL.findall(c)]
            texty += [("t", H.unescape(m[1])) for m in ATRIBUT.findall(c)]
        for druh, s in texty:
            s = s.strip()
            if not s or (f == "hledat.js" and s in hesla):
                continue
            klic = s if druh in ("js", "c") else normalizuj(s)[0]
            bez = re.sub(r"\{X\}|\{D?\d+\}", "", klic)
            if not re.search(r"[A-Za-zÀ-ž]{2}", bez):
                continue
            # v anonymní stavbě je každý zbylý text rozhraní – i bez diakritiky („Novinky“, „Rizika“); vynechat jen zkratky a jednotky
            if re.fullmatch(r"[\W\d_]*(BMI|LDL|HDL|EFSA|UL|WHO|ESC|NICE|PubMed|DOI|PMID|Evido|PDF|kg|cm|mmHg|mmol/l|µg|mg|g|ml)?[\W\d_]*", bez):
                continue
            nalez.setdefault((druh, klic), f)
    return nalez


def prohlizec(slozka, vynech=(), jazyk=""):
    """Česká slova ve viditelném textu stránek po spuštění skriptů → {slovo: [stránky]} (data jsou zástupci Zq…)."""
    import functools, http.server, socketserver, threading
    from playwright.sync_api import sync_playwright
    class Tichy(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def handle(self):   # prohlížeč při přechodu na další stránku ruší rozběhnuté požadavky – to není chyba
            try:
                super().handle()
            except (ConnectionError, OSError):
                pass
    h = functools.partial(Tichy, directory=slozka)
    srv = socketserver.TCPServer(("127.0.0.1", 0), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    nalez = {}
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            JS = ("document.body.innerText+' '+[...document.querySelectorAll('[title],[placeholder],[aria-label]')]"
                  ".map(e=>(e.title||'')+' '+(e.placeholder||'')+' '+(e.getAttribute('aria-label')||'')).join(' ')")
            for f in sorted(os.listdir(slozka)):
                if not f.endswith(".html") or f in vynech:
                    continue
                txt, chyba = None, ""
                for _ in range(2):   # každá stránka v čisté záložce; přesměrování/pád jedné nesmí shodit další
                    pg = b.new_page()
                    try:
                        pg.goto(f"http://127.0.0.1:{srv.server_address[1]}/{f}", wait_until="load", timeout=20000)
                        pg.wait_for_timeout(300)
                        pg.wait_for_load_state("load")
                        txt = pg.evaluate(JS)
                        break
                    except Exception as x:
                        chyba = str(x)[:60]
                    finally:
                        pg.close()
                if txt is None:
                    nalez.setdefault(f"(stránka se nenačetla: {chyba})", []).append(f)
                    continue
                for slovo in set(re.findall(r"[\wÀ-ž]+", VLASTNI_NAZVY.sub("", txt))):
                    if je_cesky(slovo, jazyk):
                        nalez.setdefault(slovo, []).append(f)
            b.close()
    finally:
        srv.shutdown()
    return nalez


def pokryti(jazyk):
    """Klíče rozhraní ze všech testovacích osob (každá zvlášť v podprocesu) → (chybí v tabulce, zastaralé v tabulce)."""
    import subprocess
    from concurrent.futures import ThreadPoolExecutor
    testy = os.path.join(SKILL, "tests")
    persony = ["novy"] + sorted(d for d in os.listdir(testy) if os.path.isdir(os.path.join(testy, d)) and d != "xss")
    nastroje = os.path.dirname(os.path.abspath(__file__))

    def jedna(persona):
        tmp = tempfile.mkdtemp(prefix=f"preklad-{persona}-")
        try:
            subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(nastroje, "zalozit.py"), "--cil", tmp]
                           + ([] if persona == "novy" else ["--persona", persona]), cwd=tmp, capture_output=True)
            env = {**os.environ, "EVIDO_ROOT": os.path.join(tmp, "personal-data")}
            try:   # osoba z jiné země dostane balíček své země (pravidla prevence, národní zdroje) – jako v testy.py
                zeme = json.load(open(os.path.join(tmp, "personal-data", "data", "profil.json"), encoding="utf-8")).get("zeme", {}).get("hodnota") or "CZ"
            except (OSError, ValueError):
                zeme = "CZ"
            if zeme != "CZ" and os.path.isdir(os.path.join(SKILL, "zeme", zeme)):
                subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(nastroje, "zeme.py"), zeme],
                               cwd=tmp, env=env, capture_output=True)
            r = subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(nastroje, "preklad.py"), "vytahni", jazyk],
                               cwd=tmp, env=env, capture_output=True, text=True, encoding="utf-8")
            if r.returncode:
                raise RuntimeError(f"{persona}: {r.stdout[-300:]} {r.stderr[-300:]}")
            return json.load(open(os.path.join(tmp, "personal-data", "pracovni", "preklad_klice.json"), encoding="utf-8"))
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    with ThreadPoolExecutor(max_workers=len(persony)) as ex:
        vse = list(ex.map(jedna, persony))
    tab = tabulka(jazyk)
    chybi, stare = {}, {}
    # řetězec ve skriptu se překládá přesně z „js“, jinak z „texty“ (preloz_html → lit) – stačí, je-li v jedné z nich
    pouzite = {d: set().union(*[set(v.get(d, ())) for v in vse]) for d in ("texty", "js", "chat")}
    chybi["texty"] = sorted(pouzite["texty"] - set(tab["texty"]))
    chybi["js"] = sorted(pouzite["js"] - set(tab["js"]) - set(tab["texty"]))
    stare["texty"] = sorted(set(tab["texty"]) - pouzite["texty"] - pouzite["js"] - JEN_S_DATY)
    stare["js"] = sorted(set(tab["js"]) - pouzite["js"])
    chybi["chat"] = sorted(pouzite["chat"] - set(tab["chat"]))
    stare["chat"] = sorted(set(tab["chat"]) - pouzite["chat"])
    return chybi, stare


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 2
    jazyk = argv[2] if len(argv) > 2 else "en"
    tmp = tempfile.mkdtemp(prefix="preklad_")
    try:
        if argv[1] == "vytahni":
            sestav("cs", tmp)
            tab = tabulka(jazyk)
            chybi = {"texty": {}, "js": {}, "chat": {}}
            CAST = {"t": "texty", "js": "js", "c": "chat"}
            for (druh, k), stranka in sorted(uzly_rozhrani(tmp).items(), key=lambda x: (x[1], x[0][1])):
                if k not in tab[CAST[druh]] and not (druh == "js" and k in tab["texty"]):
                    chybi[CAST[druh]][k] = ""
            p = os.path.join(KOREN, "pracovni", f"preklad_{jazyk}_chybi.json")
            json.dump(chybi, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            uz = uzly_rozhrani(tmp)
            klice = {c: sorted({k for (d, k) in uz if d == d0}) for d0, c in CAST.items()}
            json.dump(klice, open(os.path.join(KOREN, "pracovni", "preklad_klice.json"), "w", encoding="utf-8"), ensure_ascii=False)
            print(f"Chybí přeložit: {len(chybi['texty'])} textů, {len(chybi['js']) + len(chybi['chat'])} řetězců ve skriptech → {p}")
        elif argv[1] == "chybi":
            # rovná dvojitá uvozovka navíc v překladu řetězce ze skriptu by ukončila literál "…" a rozbila skript
            # (apostrof se nahrazuje sám; uvozovky, které má už český originál – HTML atributy v '…' – jsou v pořádku)
            rovne = [k for d in ("js", "chat") for k, v in tabulka(jazyk)[d].items() if v.count('"') != k.count('"')]
            for k in rovne:
                print(f"Tabulka js: rovná uvozovka \" v překladu „{k[:80]}“ – použijte “…” nebo ‘…’.")
            sestav(jazyk, tmp)
            zbyva = [(k, s) for (druh, k), s in uzly_rozhrani(tmp).items() if CESKE.search(VLASTNI_NAZVY.sub("", k))]
            for k, s in sorted(zbyva, key=lambda x: x[1]):
                print(f"{s}: {k[:110]}")
            print(f"Nepřeloženo: {len(zbyva)}")
            if rovne:
                return 1
        elif argv[1] == "pokryti":
            chybi, stare = pokryti(jazyk)
            for druh in ("texty", "js", "chat"):
                for k in chybi[druh]:
                    print(f"CHYBÍ ({druh}): {k[:110]}")
                for k in stare[druh]:
                    print(f"ZASTARALÉ ({druh}): {k[:110]}")
            p = os.path.join(KOREN, "pracovni", f"preklad_{jazyk}_chybi.json")   # k přeložení (jen texty rozhraní, nic z dat)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            json.dump({d: {k: "" for k in chybi[d]} for d in chybi}, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            n_ch, n_st = sum(map(len, chybi.values())), sum(map(len, stare.values()))
            print(f"Chybí: {n_ch}, zastaralé: {n_st}")
            return 1 if n_ch or n_st else 0
        elif argv[1] == "prohlizec":
            sestav(jazyk, tmp)
            web = sys.modules["web"]   # stránky, které se v tomto jazyce nenabízejí (hra s českými jídly)
            nalez = prohlizec(tmp, ("more-or-less.html",) if jazyk in web.JAZYKY_BEZ_JIDEL else (), jazyk)
            for slovo, st in sorted(nalez.items(), key=lambda x: (-len(x[1]), x[0])):
                print(f"{slovo}: {', '.join(st[:6])}{' …' if len(st) > 6 else ''}")
            print(f"Česká slova na stránkách: {len(nalez)}")
            return 1 if nalez else 0
        else:
            print(__doc__)
            return 2
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
