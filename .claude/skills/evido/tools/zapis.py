#!/usr/bin/env python3
"""Přidá, změní nebo smaže jednu položku v datech (data/<soubor>.json) – formát souboru zůstane jednotný.

Použití (z kořene projektu, na Windows `python -I -X utf8 …`):
  zapis.py <soubor> <vstup.json> [--sloucit | --prepsat] [--bez-webu]
    soubor      např. leky, zpravy, laborator, plan, zdroje …  (seznamy položek s polem „id“)
    vstup.json  soubor s jedním objektem JSON nebo seznamem objektů (napiš ho nástrojem Write do pracovni/);
                „-“ = ze standardního vstupu. Každý objekt musí mít „id“.
    --sloucit   u existující položky změní/doplní jen uvedená pole, ostatní nechá
    --prepsat   nahradí existující položku celou (pole, která vstup nemá, zmizí)
    Bez přepínače: nová položka se přidá; existující se nezmění, pokud by tím zmizela pole (vypíše je).

  zapis.py profil <vstup.json>
    Vstup = objekt {"pole": {"hodnota": …, "puvod": …, "zjisteno": …}, …} – sloučí se do data/profil.json.

  zapis.py <soubor> --smazat <id>
    Odstraní položku (u léků raději stav „vysazeno“ – historie je důležitá).

Po úspěšném zápisu se web sám přestaví (web.py build), jakmile má profil `cil` – tedy od rychlého startu dál,
kdy už je na webu co ukázat. Přepínač --bez-webu přestavění vynechá (dávka zápisů; přestav pak jednou ručně).
Zápis je hotový i tehdy, když se stavba webu nepovede – nástroj to jen ohlásí.

Po zápisu spusť kontrola.py. Ruční skripty ani `sed` na data nepoužívej.
"""
import json, os, socket, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -I složku skriptu do cesty nepřidá
from spolecne import nacti, uloz, cesta


def vstup(arg):
    if arg == "-":
        return json.load(sys.stdin)
    with open(arg, encoding="utf-8-sig") as f:
        return json.load(f)


def main(argv):
    if len(argv) < 3 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 2
    soubor = argv[1].removesuffix(".json")
    if not os.path.isfile(cesta(soubor)) and soubor in ("autori",):   # přidáno v 0.13 – starší data ho nemají
        uloz(soubor, [])
    if not os.path.isfile(cesta(soubor)):
        print(f"CHYBA: soubor data/{soubor}.json neexistuje.")
        return 1
    data = nacti(soubor)

    if soubor == "profil":
        novy = vstup(argv[2])
        if not isinstance(novy, dict):
            print("CHYBA: profil čeká objekt {pole: {hodnota, puvod, zjisteno}}.")
            return 1
        for k, v in novy.items():
            if not isinstance(v, dict) or "hodnota" not in v:
                print(f"CHYBA: pole profilu „{k}“ musí být objekt s klíčem „hodnota“.")
                return 1
            data[k] = {**data.get(k, {}), **v}
        uloz(soubor, data)
        print(f"profil: zapsáno {len(novy)} polí ({', '.join(novy)})")
        return 0

    if not isinstance(data, list):
        print(f"CHYBA: data/{soubor}.json není seznam položek.")
        return 1

    if argv[2] == "--smazat":
        if len(argv) < 4:
            print("CHYBA: chybí id.")
            return 1
        pred = len(data)
        data = [p for p in data if p.get("id") != argv[3]]
        if len(data) == pred:
            print(f"CHYBA: položka „{argv[3]}“ v {soubor} není.")
            return 1
        uloz(soubor, data)
        print(f"{soubor}: smazáno {argv[3]}")
        return 0

    rezim = argv[3] if len(argv) > 3 else ""
    if rezim not in ("", "--sloucit", "--prepsat"):
        print(f"CHYBA: neznámý přepínač {rezim}")
        return 2
    nove = vstup(argv[2])
    if isinstance(nove, dict):
        nove = [nove]
    index = {p.get("id"): i for i, p in enumerate(data)}
    hlaseni, chyba = [], False
    for p in nove:
        pid = p.get("id")
        if not pid:
            print("CHYBA: položka bez „id“ – nic nezapsáno.")
            return 1
        if pid not in index:
            data.append(p)
            index[pid] = len(data) - 1
            hlaseni.append(f"+ {pid}")
            continue
        stara = data[index[pid]]
        if rezim == "--sloucit":
            data[index[pid]] = {**stara, **p}
            hlaseni.append(f"~ {pid} (sloučeno: {', '.join(k for k in p if k != 'id')})")
        elif rezim == "--prepsat":
            data[index[pid]] = p
            hlaseni.append(f"= {pid} (přepsáno)")
        else:
            chybi = [k for k in stara if k not in p]
            if chybi:
                print(f"POZOR: {pid} už existuje a vstup nemá pole {', '.join(chybi)} – použij --sloucit nebo --prepsat.")
                chyba = True
            else:
                data[index[pid]] = p
                hlaseni.append(f"= {pid} (nahrazeno)")
    if chyba:
        print("Nic nezapsáno.")
        return 1
    uloz(soubor, data)
    print(f"{soubor}: " + "; ".join(hlaseni))
    return 0


PORT = 8765


def server_bezi(port=PORT):
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=0.5):
            return True
    except OSError:
        return False


def prestav_web():
    """Po zápisu přestaví web, má-li profil cíl (od rychlého startu je co ukázat). Chyba stavby zápis nezruší."""
    try:
        cil = (nacti("profil").get("cil") or {}).get("hodnota")
    except Exception:
        return
    if not cil:
        return
    web = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web.py")
    vysledek = subprocess.run([sys.executable, "-I", "-X", "utf8", web, "build"],
                              capture_output=True, text=True, encoding="utf-8", errors="replace")
    if vysledek.returncode != 0:
        print("POZOR: zápis je uložený, ale web se nepřestavěl:\n" + (vysledek.stderr or vysledek.stdout).strip()[-800:])
        return
    if server_bezi():
        print(f"web: přestavěn – http://127.0.0.1:{PORT} (stačí obnovit stránku)")
    else:
        print(f"web: přestavěn, ale server neběží – spusť `web.py serve` na pozadí a dej uživateli odkaz "
              f"http://127.0.0.1:{PORT}")


if __name__ == "__main__":
    bez_webu = "--bez-webu" in sys.argv
    argv = [a for a in sys.argv if a != "--bez-webu"]
    kod = main(argv)
    if kod == 0 and not bez_webu:
        prestav_web()
    sys.exit(kod)
