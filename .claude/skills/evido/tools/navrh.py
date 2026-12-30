#!/usr/bin/env python3
"""Návrh akce, kterou v chatu webu Evido musí povolit uživatel (Claude ji sám provést nesmí).

Použití (spouští Claude v chatu lokálního webu):
  navrh.py ulozit                   uložit změny dat do historie (git osobní složky)
  navrh.py smazat <soubor> <id>     smazat jeden záznam, např. `navrh.py smazat leky vitamin_d3`

Nástroj nic neprovede – jen zapíše návrh do pracovni/navrhy/. Okno chatu ukáže kartu s tlačítkem; popis na ní
sestaví server z dat (ne z textu Clauda). Provede ji `web.py serve` až po kliknutí uživatele (chat_akce.py).
"""
import json, os, re, secrets, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -I složku skriptu do cesty nepřidá
from spolecne import ROOT

SOUBORY = ("leky", "diagnozy", "laborator", "mereni", "plan", "ockovani", "alergie", "rodina", "zakroky", "pripady",
           "doporuceni", "lekari", "zpravy", "jidelnicek", "rizika", "hodnoceni")


def zapis(navrh):
    slozka = os.path.join(ROOT, "pracovni", "navrhy")
    os.makedirs(slozka, exist_ok=True)
    navrh.update(id=secrets.token_hex(8), cas=time.time(), stav="ceka")
    with open(os.path.join(slozka, navrh["id"] + ".json"), "w", encoding="utf-8") as f:
        json.dump(navrh, f, ensure_ascii=False)
    print("Návrh čeká na rozhodnutí uživatele (v okně se ukáže tlačítko). Neprováděj nic dalšího a nepiš, že je hotovo.")
    return 0


def main(argv):
    if len(argv) == 2 and argv[1] == "ulozit":
        if not os.path.isdir(os.path.join(ROOT, ".git")):
            print("Osobní složka nemá vlastní git – ukládat do historie není kam.")
            return 1
        return zapis({"akce": "ulozit"})
    if len(argv) == 4 and argv[1] == "smazat":
        soubor, zaznam = argv[2].removesuffix(".json"), argv[3]
        if soubor not in SOUBORY or not re.fullmatch(r"[\w.:-]{1,120}", zaznam):
            print(f"Neznámý soubor nebo id. Soubory: {', '.join(SOUBORY)}")
            return 1
        try:
            data = json.load(open(os.path.join(ROOT, "data", soubor + ".json"), encoding="utf-8-sig"))
        except (OSError, ValueError):
            data = []
        if not any(isinstance(x, dict) and str(x.get("id")) == zaznam for x in data):
            print(f"Záznam „{zaznam}“ v {soubor}.json není.")
            return 1
        return zapis({"akce": "smazat", "soubor": soubor, "zaznam": zaznam})
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
