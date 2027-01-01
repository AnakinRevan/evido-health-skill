#!/usr/bin/env python3
"""Vytáhne text z PDF lékařské zprávy jako koncept přepisu.

Použití: pdf_text.py <soubor.pdf> [--ven pracovni/<id>.txt]
Bez --ven zapíše do pracovni/<jméno souboru>.txt a vypíše souhrn.
Stránky s málem textu označí „SKEN“ – ty přečti jako obrázek (sken / fotka), text z nich tu nebude.
Text se hned začerní (zacerneni.py): rodné číslo, číslo pojištěnce, IBAN, telefon, e-mail, adresa, datum narození
a – po jednorázovém `zacernit.py nastavit` v terminálu – jméno a adresa uživatele. Vypíše jen počty zakrytých údajů.
Potřebuje knihovnu pypdf (`python -m pip install pypdf`). Koncept zkontroluj; osobní údaje do přepisu nepiš.
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -I složku skriptu do cesty nepřidá
from collections import Counter
from spolecne import ROOT, hlidej_chat
import zacerneni


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 2
    pdf = argv[1]
    hlidej_chat(pdf)
    try:
        from pypdf import PdfReader
    except ImportError:
        print("CHYBA: chybí pypdf – nainstaluj: python -m pip install pypdf")
        return 1
    ven = argv[argv.index("--ven") + 1] if "--ven" in argv else os.path.join(
        ROOT, "pracovni", os.path.splitext(os.path.basename(pdf))[0] + ".txt")
    os.makedirs(os.path.dirname(ven), exist_ok=True)
    reader = PdfReader(pdf)
    hashe = zacerneni.nacti_hashe(ROOT)
    casti, skeny, pocty = [], [], Counter()
    for i, strana in enumerate(reader.pages, 1):
        text = (strana.extract_text() or "").strip()
        if len(text) < 40:
            skeny.append(i)
            casti.append(f"=== strana {i}: SKEN – přečti jako obrázek ===")
        else:
            text, p = zacerneni.zacernit(text, hashe)
            pocty += p
            casti.append(f"=== strana {i} ===\n{text}")
    with open(ven, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n\n".join(casti) + "\n")
    print(f"{len(reader.pages)} stran → {ven}")
    if skeny:
        print(f"SKEN (bez textu): strany {', '.join(map(str, skeny))} – přečti je jako obrázek.")
    print(zacerneni.souhrn(pocty))
    if not hashe:
        print("Jméno a adresa uživatele se nezačerňují – ať uživatel jednou spustí v terminálu:\n"
              "  python -I -X utf8 .claude/skills/evido/tools/zacernit.py nastavit")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
