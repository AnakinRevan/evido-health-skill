#!/usr/bin/env python3
"""Začernění osobních údajů v textu zpráv dřív, než ho uvidí AI.

Použití:
  zacernit.py nastavit         jednorázově – SPOUŠTÍ UŽIVATEL SÁM v terminálu (ptá se na jméno a adresu, psaní je skryté);
                               do osobní složky uloží zacerneni.json jen se solenými hashi slov, nikdy čitelné hodnoty
  zacernit.py stav             je nastaveno? kolik hashů (bez hodnot)
  zacernit.py text <soubor>    začerní existující textový soubor na místě (přepis, vložený text) a vypíše počty
  zacernit.py obrazek <soubor|složka> [--neotvirat]
                               fotka / sken (JPG, PNG, HEIC, PDF) z osobní složky: lokální OCR (Tesseract) NAVRHNE, co
                               zakrýt, a otevře v prohlížeči (běžící `web.py serve`) výběr: černé návrhy jde kliknutím
                               nechat vidět (třeba telefon oddělení), tažením přidat vlastní zakrytí. Po „Schválit“
                               je kopie (bez EXIF/GPS) v pracovni/zacernene/<id>/ – jen tu čti. Originál ani
                               podklady v pracovni/kontrola/ nečti. Vypíše jen počty a adresu výběru.
                               --auto = bez okna: zakryje vše, co OCR najde, a kopii rovnou schválí (jen když to
                               uživatel zvolil – víc nezakrytého riziko: razítko, ručně psané, špatně čitelné).
                               --rucne = okno bez návrhů programu: uživatel zakryje všechno sám tažením.
  zacernit.py znovu <id> [<id> …] [--neotvirat]
                               znovuověření schválené kopie (uživatel chce výběr změnit): vrátí ji ke kontrole se
                               starým výběrem a otevře okno; do nového „Schválit“ kopii nečti.

Zakrývá: rodné číslo, číslo pojištěnce, IBAN, telefon, e-mail, adresu, datum narození a (po `nastavit`) jméno a adresu
uživatele i ve skloňovaných tvarech. Značky: [jméno], [adresa], [rodné číslo] … pdf_text.py začerňuje sám.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -I složku skriptu do cesty nepřidá
import zacerneni


def _terminal():
    """Opravdový terminál? Na Windows nestačí isatty() (zařízení NUL ho splní) – getpass by čekal na konzoli věčně."""
    if not sys.stdin.isatty():
        return False
    if os.name == "nt":
        import ctypes, msvcrt
        try:
            h = msvcrt.get_osfhandle(sys.stdin.fileno())
        except OSError:
            return False
        return bool(ctypes.windll.kernel32.GetConsoleMode(h, ctypes.byref(ctypes.c_ulong())))
    return True


def nastavit():
    from getpass import getpass
    from spolecne import ROOT
    if not _terminal():
        print("CHYBA: spusť v terminálu (ptá se na údaje). Claude tento příkaz nespouští – dá ho uživateli.")
        return 1
    if zacerneni.nacti_hashe(ROOT) and input("Začernění už je nastavené. Nahradit novými údaji? [a/N] ").strip().lower() not in ("a", "ano", "y"):
        print("Beze změny.")
        return 0
    print("Zadej údaje, které se mají v textu zpráv zakrývat. Psaní se nezobrazuje; uloží se jen otisky (hashe).")
    print("Prázdné = přeskočit. Víc slov odděl mezerou (např. dvě křestní jména).")
    jmena = [getpass(f"{p}: ") for p in ("Jméno", "Příjmení", "Rodné / dřívější příjmení (nepovinné)")]
    adresy = [getpass(f"{p}: ") for p in ("Ulice (bez čísla domu)", "Obec / město", "Část obce (nepovinné)")]
    data = zacerneni.vytvor_hashe(jmena, adresy)
    if not data["jmeno"] and not data["adresa"]:
        print("Nic k uložení (slova musí mít aspoň 3 písmena).")
        return 1
    kontrola = getpass("Pro kontrolu napiš jméno a příjmení znovu (Enter = přeskočit): ")
    if kontrola.strip():
        text, pocty = zacerneni.zacernit(kontrola, data)
        zbylo = [s for s in zacerneni.SLOVO.findall(text.replace("[jméno]", "")) if len(s) >= zacerneni.MIN_DELKA]
        if zbylo or not pocty.get("jméno"):
            print("Pozor: kontrola nesedí s tím, co jsi zadal(a) poprvé – spusť `nastavit` znovu.")
            return 1
        print("Kontrola sedí.")
    p = zacerneni.uloz_hashe(data, ROOT)
    print(f"Uloženo {len(data['jmeno'])} otisků jména a {len(data['adresa'])} otisků adresy → {p}")
    return 0


def stav():
    data = zacerneni.nacti_hashe()
    if not data:
        print("Jméno a adresa se nezačerňují (není nastaveno). Spusť v terminálu:\n"
              "  python -I -X utf8 .claude/skills/evido/tools/zacernit.py nastavit")
        return 1
    print(f"Nastaveno: {len(data.get('jmeno', []))} otisků jména, {len(data.get('adresa', []))} otisků adresy.")
    return 0


def text(soubor):
    with open(soubor, encoding="utf-8-sig") as f:
        obsah = f.read()
    data = zacerneni.nacti_hashe()
    novy, pocty = zacerneni.zacernit(obsah, data)
    if novy != obsah:
        with open(soubor, "w", encoding="utf-8", newline="\n") as f:
            f.write(novy)
    print(f"{soubor}: {zacerneni.souhrn(pocty)}")
    if not data:
        print("Jméno a adresa uživatele se nezačerňují – není nastaveno (zacernit.py nastavit, spouští uživatel).")
    return 0


def obrazek(cesta, otevrit=True, port=8765, auto=False, rucne=False):
    """Fotky / skeny → položky ke kontrole (stejné jako v okně chatu): OCR navrhne, co zakrýt, uživatel v prohlížeči
    vypne návrhy, které mají zůstat vidět, přidá vlastní obdélníky a schválí. Kopie pak leží v pracovni/zacernene/<id>/."""
    import chat_akce, zacerneni_obraz as zo
    from spolecne import ROOT
    tess = zo.tesseract()
    if not tess:
        print(zo.NAVOD.format(co=""))
        return 1
    jaz = [j for j in zo.JAZYKY if j in zo.dostupne_jazyky(tess)]
    if not jaz:
        print(zo.NAVOD.format(co=" s jazyky"))
        return 1
    chybi = [j for j in ("ces", "slk", "deu") if j not in jaz]
    data = zacerneni.nacti_hashe()
    ids = []
    if not os.path.isabs(cesta) and not os.path.exists(cesta) and os.path.exists(os.path.join(ROOT, cesta)):
        cesta = os.path.join(ROOT, cesta)   # relativně k osobní složce (dokumenty/…)
    for soubor in zo.soubory(cesta):
        zid, chyba = chat_akce.pridat_existujici(soubor)
        if chyba:
            print(f"{os.path.basename(soubor)}: {chyba}")
            continue
        r = chat_akce.zpracuj(zid)
        if r.get("chyba") or r.get("stav") != "kontrola":
            print(f"{os.path.basename(soubor)}: {r.get('chyba') or 'nezpracováno (' + str(r.get('stav')) + ')'}")
            chat_akce.nezpracovat(zid)
            continue
        if rucne:   # uživatel zvolil úplně ručně: bez návrhů, zakryje vše sám
            chat_akce.bez_navrhu(zid)
            r["souhrn"] = "bez návrhů – zakryje uživatel"
        if auto:   # uživatel zvolil automaticky: všechny návrhy zůstanou, kopie rovnou ke čtení (bez okna)
            _, chyba = chat_akce.schvalit(zid)
            if chyba:
                print(f"{os.path.basename(soubor)}: {chyba}")
                continue
        print(f"{os.path.basename(soubor)} → {zid}: {r['souhrn']}")
        ids.append(zid)
    if chybi:
        print(f"Pozor: Tesseract nemá jazyky {', '.join(chybi)} – u zpráv v tomto jazyce čte špatně písmena jako ü, ß, ľ, ô"
              " a jméno s nimi pak projde nezakryté. Doinstalujte je (reference/instalace.md → Začernění fotek a skenů).")
    if not data:
        print("Jméno a adresa uživatele se nezačerňují – není nastaveno (zacernit.py nastavit, spouští uživatel).")
    if not ids:
        return 1
    if auto:
        print("AUTOMATICKY: kopie jsou v pracovni/zacernene/<id>/ (id výše). OCR mohlo přehlédnout razítko, ručně psané\n"
              "nebo špatně čitelné údaje – uživatel o tom ví (zvolil automaticky). Originál ani pracovni/kontrola/ nečti.")
        return 0
    return _okno(ids, otevrit, port, rucne)


def znovu(ids, otevrit=True, port=8765):
    """Znovuověření: schválené kopie zpět ke kontrole (se starým výběrem) a okno výběru."""
    import chat_akce
    hotove = []
    for zid in ids:
        r, chyba = chat_akce.znovu(zid)
        print(f"{zid}: {chyba}" if chyba else f"{zid}: zpět ke kontrole ({r['souhrn']})")
        if not chyba:
            hotove.append(zid)
    rucne = bool(hotove) and all((chat_akce.meta(z) or {}).get("bez_navrhu") for z in hotove)
    return _okno(hotove, otevrit, port, rucne) if hotove else 1


def _okno(ids, otevrit, port, rucne=False):
    import socket
    url = f"http://127.0.0.1:{port}/?kontrola=" + ",".join(ids)
    with socket.socket() as so:
        so.settimeout(0.5)
        bezi = so.connect_ex(("127.0.0.1", port)) == 0
    print(f"VÝBĚR: {url}")
    if not bezi:
        print(f"Web Evido neběží – spusť `python -I -X utf8 .claude/skills/evido/tools/web.py serve` (na pozadí) a adresu otevři.")
    elif otevrit:
        import webbrowser
        webbrowser.open(url)
    print("DALŠÍ KROK: uživatel v prohlížeči " + ("zakryje tažením všechno, co má být skryté (úplně ručně, bez návrhů)"
          if rucne else "zkontroluje každou stranu (vypne návrhy, které mají zůstat vidět, přidá\nvlastní zakrytí)")
          + " a klikne „Schválit“. Pak čti jen pracovni/zacernene/<id>/s*.jpg; podklady a originál ne.")
    return 0


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 2
    if argv[1] == "nastavit":
        return nastavit()
    if argv[1] == "stav":
        return stav()
    if argv[1] == "text" and len(argv) > 2:
        return text(argv[2])
    if argv[1] == "obrazek" and len(argv) > 2:
        if "--auto" in argv and "--rucne" in argv:
            print("--auto a --rucne nejdou spolu: automaticky = zakryje vše nalezené bez okna, ručně = okno bez návrhů.")
            return 2
        port = int(argv[argv.index("--port") + 1]) if "--port" in argv and argv.index("--port") + 1 < len(argv) else 8765
        return obrazek(argv[2], "--neotvirat" not in argv, port, "--auto" in argv, "--rucne" in argv)
    if argv[1] == "znovu" and len(argv) > 2:
        port = int(argv[argv.index("--port") + 1]) if "--port" in argv and argv.index("--port") + 1 < len(argv) else 8765
        return znovu([a for a in argv[2:] if not a.startswith("--") and not a.isdigit()], "--neotvirat" not in argv, port)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
