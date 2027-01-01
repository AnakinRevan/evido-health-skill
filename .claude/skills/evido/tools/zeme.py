#!/usr/bin/env python3
"""Balíček země: pravidla prevence a jejich zdroje pro zemi uživatele (složka `zeme/<ISO>/` ve skillu).

Použití (z kořene repozitáře, na Windows `python -I -X utf8 …`):
  zeme.py            vypíše dostupné balíčky (země, stav, počet pravidel)
  zeme.py <ISO>      použije balíček: v `data/pravidla_prevence.json` nahradí pravidla jiných zemí (šablona je česká)
                     pravidly balíčku – vlastní pravidla té země, která balíček nemá, ponechá; zdroje balíčku doplní
                     nebo aktualizuje v `data/zdroje.json`. Spouští Claude po zápisu `zeme` v profilu
                     (reference/rozhovor.md → „Jazyk a země“). Opakované spuštění = aktualizace na novou verzi balíčku.

Balíček `zeme/<ISO>/`: `zeme.json` (název, stav, jazyk, jednotky, zdroj informací o lécích), `pravidla_prevence.json`
(formát reference/data.md), `zdroje.json` (formát zdrojů, typ `guideline_narodni`). Tísňová čísla a skupina SCORE2
jsou v tools/spolecne.py (CISLA_ZEME, ESC_REGION).
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -I složku skriptu do cesty nepřidá
from spolecne import nacti, uloz, cesta

ZEME = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "zeme")


def balicky():
    out = []
    for iso in sorted(os.listdir(ZEME)) if os.path.isdir(ZEME) else []:
        p = os.path.join(ZEME, iso, "zeme.json")
        if os.path.isfile(p):
            info = json.load(open(p, encoding="utf-8"))
            prav = json.load(open(os.path.join(ZEME, iso, "pravidla_prevence.json"), encoding="utf-8"))
            out.append((iso, info, len(prav)))
    return out


def pouzij(iso):
    slozka = os.path.join(ZEME, iso)
    if not os.path.isfile(os.path.join(slozka, "zeme.json")):
        print(f"CHYBA: balíček země {iso} není (dostupné: {', '.join(b[0] for b in balicky()) or 'žádné'}). "
              f"Pravidla dohledej a zapiš přes zapis.py (reference/rozhovor.md).")
        return 1
    nove = json.load(open(os.path.join(slozka, "pravidla_prevence.json"), encoding="utf-8"))
    zdroje_b = json.load(open(os.path.join(slozka, "zdroje.json"), encoding="utf-8"))
    for p in nove:
        if p.get("zeme") != iso:
            print(f"CHYBA: pravidlo {p.get('id')} v balíčku nemá zeme = {iso} – nic nezapsáno.")
            return 1
    stara = nacti("pravidla_prevence") if os.path.isfile(cesta("pravidla_prevence")) else []
    ids = {p["id"] for p in nove}
    vlastni = [p for p in stara if (p.get("zeme") or "CZ") == iso and p.get("id") not in ids]
    pryc = [p for p in stara if (p.get("zeme") or "CZ") != iso]
    uloz("pravidla_prevence", nove + vlastni)
    zdroje = nacti("zdroje") if os.path.isfile(cesta("zdroje")) else []
    index = {z.get("id"): i for i, z in enumerate(zdroje)}
    pridano = 0
    for z in zdroje_b:
        if z["id"] in index:
            zdroje[index[z["id"]]] = z
        else:
            zdroje.append(z)
            pridano += 1
    uloz("zdroje", zdroje)
    print(f"Země {iso}: {len(nove)} pravidel z balíčku, ponecháno {len(vlastni)} vlastních, odebráno {len(pryc)} pravidel "
          f"jiných zemí; zdroje: {pridano} nových, {len(zdroje_b) - pridano} aktualizovaných. Teď spusť kontrola.py a web.py build.")
    return 0


def main(argv):
    if len(argv) > 1 and argv[1] in ("-h", "--help"):
        print(__doc__)
        return 2
    if len(argv) > 1:
        return pouzij(argv[1].upper())
    for iso, info, n in balicky():
        print(f"{iso}  {info.get('nazev', '')}: {n} pravidel · {info.get('stav', '')}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
