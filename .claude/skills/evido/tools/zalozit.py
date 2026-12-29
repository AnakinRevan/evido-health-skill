#!/usr/bin/env python3
"""Založí osobní složku `personal-data/` ze šablony (první spuštění po naklonování repozitáře – „začneme“).

Použití (z kořene repozitáře, na Windows `python -I -X utf8 …`):
  zalozit.py        vytvoří personal-data/ (data, přepisy, dokumenty, pracovní soubory, web) – existující složku nikdy nepřepíše
  zalozit.py --cil <složka> [--persona <jméno>]
                    testovací uživatel: založí <složka>/personal-data/ mimo vaše data; s --persona přidá vymyšlená data
                    ze `tests/<jméno>/` (bez --persona = nový uživatel). Nástroje pak spouštějte s aktuální složkou <složka>.
                    Scénáře: reference/testy.md

`personal-data/` je ve veřejném repozitáři skillu v .gitignore: data uživatele zůstávají jen u něj (zálohu řeší synchronizace
složky – viz reference/rozhovor.md → „Kde budou data“).
"""
import os, shutil, subprocess, sys

SKILL = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
KOREN_REPA = os.path.abspath(os.path.join(SKILL, "..", "..", ".."))
SABLONA = os.path.join(SKILL, "template", "personal-data")
TESTY = os.path.join(SKILL, "tests")


def main(argv):
    if len(argv) > 1 and argv[1] in ("-h", "--help"):
        print(__doc__)
        return 2
    arg = lambda n: argv[argv.index(n) + 1] if n in argv and argv.index(n) + 1 < len(argv) else None
    koren, persona = arg("--cil"), arg("--persona")
    if persona and not koren:
        print("CHYBA: --persona jen spolu s --cil (testovací data nikdy do vaší osobní složky).")
        return 1
    if persona and not os.path.isdir(os.path.join(TESTY, persona)):
        print(f"CHYBA: neznámá persona {persona!r}; dostupné: {', '.join(sorted(os.listdir(TESTY)))}")
        return 1
    cil = os.path.join(os.path.abspath(koren) if koren else KOREN_REPA, "personal-data")
    if os.path.exists(os.path.join(cil, "data", "STAV.md")):
        print(f"Osobní složka už existuje: {cil} – nic neměním.")
        return 0
    if os.path.exists(cil) and os.listdir(cil):
        print(f"CHYBA: {cil} existuje a není prázdná, ale chybí v ní data/STAV.md – zkontrolujte ji ručně.")
        return 1
    shutil.copytree(SABLONA, cil, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".gitkeep"))
    if persona:
        shutil.copytree(os.path.join(TESTY, persona), cil, dirs_exist_ok=True)
    if not koren:   # tvrdé zámky soukromí (git hooky) – jen pro skutečnou osobní složku, ne pro testovací
        subprocess.run([sys.executable, "-I", "-X", "utf8", os.path.join(SKILL, "tools", "zamky.py")])
    print(f"Založeno: {cil}\nDalší krok: vstupní rozhovor (SKILL.md → „Na začátku každé konverzace“).")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
