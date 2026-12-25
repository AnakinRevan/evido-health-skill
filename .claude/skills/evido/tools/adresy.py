"""Adresy stránek webu: v kódu se stránky jmenují česky (hry.html), ven jdou anglicky (games.html).

Na serveru (místní web.py serve i Cloudflare Pages) se ukazují bez přípony: /games, /en/games.
Odkazy uvnitř webu .html mají, aby web šel otevřít i přímo ze souborů (file://).
Staré české adresy přesměrovává soubor _redirects (Cloudflare) – záložky a ikona na ploše dál fungují.
"""
import re

STRANKY = {
    "index": "index", "plan": "plan", "simulace": "simulations", "hry": "games", "hra": "guardian-of-truth",
    "arena": "evidence-arena", "pravda": "true-or-false", "kviz": "quiz", "kalorie": "more-or-less", "vymena": "better-swap", "talir": "build-a-plate", "podnuz": "slice","doporuceni": "recommendations", "zpravy": "reports",
    "laborator": "lab", "leky": "medications", "prevence": "prevention", "diagnozy": "diagnoses", "mapa": "body-map",
    "rodina": "family-history", "rizika": "risks", "lekari": "doctors", "karta": "patient-card", "navsteva": "doctor-visit", "telo": "body",
    "pripady": "health-issues", "jidelnicek": "meal-plan", "psychika": "wellbeing", "novinky": "news", "vyzkum": "research",
    "tvrzeni": "claims", "slovnik": "glossary", "zdroje": "sources", "jak": "how-it-works", "nastaveni": "settings",
    "vice": "menu", "hledat": "search"}
PREDPONY = {"zprava-": "report-", "zdroj-": "source-"}   # zprava-<id>.html → report-<id>.html

# jen odkazy uvnitř webu: za uvozovkou, = nebo závorkou, případně s ../ nebo en/ – ne adresy cizích webů (https://…/plan.html)
_RE = re.compile(r'(?<=["\'=(])((?:\.\./|[a-z]{2}/)?)(?:(' + "|".join(sorted(STRANKY, key=len, reverse=True))
                 + r')|(zprava-|zdroj-)([^"\'\s<>#?/]+?))\.html')


def soubor(jmeno):
    """Český název souboru → anglický (hry.html → games.html). Neznámý název nechá být."""
    if jmeno.endswith(".html"):
        z = jmeno[:-5]
        if z in STRANKY:
            return STRANKY[z] + ".html"
        for cz, en in PREDPONY.items():
            if z.startswith(cz):
                return en + z[len(cz):] + ".html"
    return jmeno


def prepis(text):
    """Všechny odkazy na stránky webu v HTML přepíše na anglické názvy."""
    return _RE.sub(lambda m: m.group(1) + (STRANKY[m.group(2)] if m.group(2) else PREDPONY[m.group(3)] + m.group(4)) + ".html", text)


def presmerovani(jazyky=("en", "cs")):
    """Obsah souboru _redirects pro Cloudflare Pages: staré české adresy → nové (i s .html, i v jazykových složkách)."""
    radky = []
    for pre in [""] + [f"/{j}" for j in jazyky]:
        for cz, en in STRANKY.items():
            if cz != en:
                radky += [f"{pre}/{cz} {pre}/{en} 301", f"{pre}/{cz}.html {pre}/{en} 301"]
        for cz, en in PREDPONY.items():
            radky += [f"{pre}/{cz}* {pre}/{en}:splat 301"]
    return "\n".join(radky) + "\n"
