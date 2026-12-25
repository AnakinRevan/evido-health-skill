#!/usr/bin/env python3
"""Součet stejných látek přes všechny užívané doplňky a léky proti horním bezpečným hranicím EFSA (UL).

Použití (z kořene projektu, na Windows `python -I -X utf8 …`):
  davky.py            tabulka: látka · z čeho · denně celkem · hranice · % hranice
  davky.py --json     totéž jako JSON (pro další zpracování)

Bere přípravky se stavem „uziva“ nebo „obcas“ a jejich `slozky[]` (z etikety); denní dávku dopočítá z `davkovani`
stejně jako web. Hranice (UL) jsou v `web.py` (seznam UL, zdroje v zdroje.json – efsa_*, scf_*).
Upozornění: dávka z běžného jídla se nepočítá; u hořčíku platí hranice jen pro doplňky. Přípravek bez složení
(chybí etiketa) se vypíše zvlášť – jeho podíl neznáme.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -I složku skriptu do cesty nepřidá
from spolecne import nacti
from web import UL, denni_davka, na_jednotku_ul

PREVOD = {("g", "mg"): 1000, ("mg", "mg"): 1, ("µg", "mg"): 0.001, ("mg", "µg"): 1000, ("µg", "µg"): 1, ("g", "µg"): 1e6}


def jednotka(j):
    return (j or "").replace("ug", "µg").replace("mcg", "µg")


def main(argv):
    leky = [x for x in nacti("leky") if x.get("stav") in ("uziva", "obcas")]
    soucty, bez = {}, []
    for x in leky:
        if not x.get("slozky"):
            bez.append(x.get("nazev"))
            continue
        for s, mnozstvi in denni_davka(x):
            mnozstvi, j = na_jednotku_ul(s["latka"], mnozstvi, jednotka(s.get("jednotka")))   # vitamin D: IU → µg
            ul = next((u for u in UL if u[0] in s["latka"].lower()), None)
            klic = ul[3] if ul else s["latka"].split("(")[0].strip().lower()
            cil_j = ul[2] if ul else j
            k = 1 if j == cil_j else PREVOD.get((j, cil_j))
            if k is None:      # neznámý převod – nesčítat naslepo a neporovnávat s hranicí v jiné jednotce
                klic, cil_j, k, ul = f'{klic} [{j}]', j, 1, None
            nazev = s["latka"].split("(")[0].strip() + (f" (hranice {ul[3]})" if ul else "")
            r = soucty.setdefault(klic, {"latka": nazev, "jednotka": cil_j, "celkem": 0.0, "z": [], "ul": ul[1] if ul else None})
            r["celkem"] += mnozstvi * k
            r["z"].append(f'{(x.get("nazev") or "").split("(")[0].strip()} ({round(mnozstvi * k, 3):g} {cil_j})')
    radky = sorted(soucty.values(), key=lambda r: -(r["celkem"] / r["ul"]) if r["ul"] else 0)
    for r in radky:
        r["procent"] = round(r["celkem"] / r["ul"] * 100) if r["ul"] else None
    if "--json" in argv:
        print(json.dumps({"latky": radky, "bez_slozeni": bez}, ensure_ascii=False, indent=1))
        return 0
    print("Látka (horní hranice EFSA)                       denně        % hranice  z čeho")
    for r in radky:
        pct = f'{r["procent"]:>4} %' + (" !" if r["procent"] > 100 else " ~" if r["procent"] > 75 else "  ") if r["procent"] is not None else "   –    "
        print(f'{r["latka"][:48]:<48} {r["celkem"]:>8g} {r["jednotka"]:<3} {pct}  {"; ".join(r["z"])}')
    if bez:
        print("\nBez složení (chybí etiketa, nezapočteno): " + ", ".join(bez))
    nad = [r["latka"] for r in radky if r["procent"] and r["procent"] > 100]
    print("\n" + (f"NAD HRANICÍ: {', '.join(nad)} – probrat s lékařem / lékárníkem." if nad else "Žádná látka nepřekračuje hranici EFSA."))
    print("Jídlo se nepočítá. Změny léků jen po dohodě s lékařem.")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
