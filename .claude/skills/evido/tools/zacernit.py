#!/usr/bin/env python3
"""Začernění osobních údajů v textu zpráv dřív, než ho uvidí AI.

Použití:
  zacernit.py nastavit         jednorázově – SPOUŠTÍ UŽIVATEL SÁM v terminálu (ptá se na jméno a adresu, psaní je skryté);
                               do osobní složky uloží zacerneni.json jen se solenými hashi slov, nikdy čitelné hodnoty
  zacernit.py stav             je nastaveno? kolik hashů (bez hodnot)
  zacernit.py text <soubor>    začerní existující textový soubor na místě (přepis, vložený text) a vypíše počty
  zacernit.py obrazek <soubor|složka> [--ukazat]
                               fotka / sken (JPG, PNG, HEIC, naskenované PDF): lokální OCR (Tesseract) najde osobní
                               údaje a do KOPIE v pracovni/zacernene/ nakreslí černé obdélníky (bez EXIF/GPS);
                               originál nečti. Vypíše jen počty. --ukazat = otevře složku s výsledkem uživateli.
                               Výsledek si uživatel prohlédne SÁM – Claude ho čte až po jeho „ok“.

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


def obrazek(cesta, ukazat=False):
    import zacerneni_obraz as zo
    from spolecne import ROOT
    tess = zo.tesseract()
    if not tess:
        print(zo.NAVOD.format(co=""))
        return 1
    jaz = [j for j in zo.JAZYKY if j in zo.dostupne_jazyky(tess)]
    chybi = [j for j in ("ces", "slk", "deu") if j not in jaz]
    if not jaz:
        print(zo.NAVOD.format(co=" s jazyky"))
        return 1
    data = zacerneni.nacti_hashe()
    cil = os.path.join(ROOT, "pracovni", "zacernene")
    hotovo = 0
    for soubor in zo.soubory(cesta):
        stranky = zo.obrazky(soubor)
        if not stranky:
            print(f"{os.path.basename(soubor)}: žádná naskenovaná stránka (PDF s textem → pdf_text.py)")
            continue
        for nazev, im in stranky:
            im, sl = zo.ocr_otocene(im, tess, jaz)   # kopie vyjde ve čtecí poloze (otočená, jak ji OCR přečetlo)
            vysledek, pocty = zo.zacernit_obrazek(im, sl, data)
            ven = zo.uloz(vysledek, os.path.join(cil, nazev + ".jpg"))
            print(f"{ven}: {zacerneni.souhrn(pocty)}" + (" – OCR tu skoro nic nepřečetlo, zkontrolujte celé ručně" if len(sl) < 15 else ""))
            hotovo += 1
    if chybi:
        print(f"Pozor: Tesseract nemá jazyky {', '.join(chybi)} – u zpráv v tomto jazyce čte špatně písmena jako ü, ß, ľ, ô"
              " a jméno s nimi pak projde nezakryté. Doinstalujte je (reference/instalace.md → Začernění fotek a skenů).")
    if not data:
        print("Jméno a adresa uživatele se nezačerňují – není nastaveno (zacernit.py nastavit, spouští uživatel).")
    if hotovo:
        print("DALŠÍ KROK: ať si uživatel výsledek prohlédne sám (OCR může něco přehlédnout – razítko, ručně psané,\n"
              "špatně čitelné) a případně dočerní. Claude kopii přečte až po jeho „ok“; originál nečte.")
        if ukazat and hasattr(os, "startfile"):
            os.startfile(cil)
    return 0 if hotovo else 1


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
        return obrazek(argv[2], "--ukazat" in argv)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
