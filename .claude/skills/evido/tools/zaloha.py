#!/usr/bin/env python3
"""Šifrovaná záloha celého repa (data, přepisy, originály zpráv v dokumenty/, skill, historie gitu) do 7-Zip archivu.

Použití (z kořene projektu, na Windows `python -I -X utf8 …`) – SPOUŠTÍ UŽIVATEL SÁM V TERMINÁLU (zadává heslo):
  zaloha.py vytvor [--cil SLOŽKA]   vytvoří evido-zaloha-RRRR-MM-DD.7z (AES-256, zašifrované i názvy souborů)
                                     výchozí složka: Google Drive pro počítač (G:\\Můj disk / My Drive, na macOS
                                     ~/Library/CloudStorage/GoogleDrive-*/My Drive), jinak
                                     %USERPROFILE%\\evido-zaloha – odtud ji nahrajte na drive.google.com
  zaloha.py over <archiv>           zkontroluje, že archiv jde otevřít a není poškozený (zeptá se na heslo)
  zaloha.py obnov <archiv> <složka>  rozbalí zálohu do PRÁZDNÉ složky (zeptá se na heslo)

Heslo si nástroj nikdy nebere ani neukládá – ptá se na něj přímo 7-Zip. Heslo BEZ DIAKRITIKY (terminál ji může
zakódovat jinak než okno 7-Zipu) a raději ho VLOŽTE ze správce hesel (Ctrl+V), nepište ručně (česká klávesnice má
v horní řadě ěščř místo čísel). Průzkumník Windows šifrovaný .7z neotevře (ani „Extrahovat vše“) – otevírá se
7-Zipem: Start → „7-Zip File Manager“ → najít soubor (nabídka pravého tlačítka 7-Zip nemusí být k dispozici). Uložte heslo do správce hesel; bez hesla
zálohu neotevře nikdo, ani vy. Nevynechává se nic důležitého; vynechá se jen to, co jde znovu vytvořit
(web/dist, node_modules, snímky z testovacího prohlížeče, mezikroky fotek v pracovni/, __pycache__).
"""
import datetime, glob, os, shutil, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -I složku skriptu do cesty nepřidá
import spolecne

def koren():
    """Kořen projektu = složka nad osobní složkou (personal-data/) – zálohuje se celé repo i se skillem."""
    r = spolecne.ROOT
    return os.path.dirname(r) if os.path.basename(r) == spolecne.OSOBNI else r
VYNECHAT = [os.path.join("personal-data", "web", "dist"), ".playwright-mcp",   # mezikroky převodu fotek (originály jsou v personal-data/dokumenty/)
            os.path.join("personal-data", "pracovni", "foto"), os.path.join("personal-data", "pracovni", "foto_rot"), os.path.join("personal-data", "pracovni", "kontrola_orez")]
VYNECHAT_VSUDE = ["node_modules", "__pycache__", "*.7z"]


def sedm_zip():
    # Windows 7z; macOS / Linux 7zz (oficiální 7-Zip) nebo 7za (p7zip)
    for p in (shutil.which("7z"), shutil.which("7zz"), shutil.which("7za"), r"C:\Program Files\7-Zip\7z.exe", r"C:\Program Files (x86)\7-Zip\7z.exe"):
        if p and os.path.isfile(p):
            return p
    sys.exit("CHYBA: 7-Zip nenalezen. Nainstalujte ho z https://www.7-zip.org/ a spusťte znovu.")


def vychozi_cil():
    mac = sorted(glob.glob(os.path.join(os.path.expanduser("~"), "Library", "CloudStorage", "GoogleDrive-*", d))
                 for d in ("My Drive", "Můj disk"))   # Google Drive pro macOS
    for d in ["G:\\Můj disk", "G:\\My Drive"] + [x for s in mac for x in s]:
        if os.path.isdir(d):
            return os.path.join(d, "evido-zaloha")
    return os.path.join(os.path.expanduser("~"), "evido-zaloha")


def argumenty_vytvor(archiv, heslo_prepinac="-p"):
    """Příkaz pro 7-Zip (spouští se ze složky nad repem, aby archiv obsahoval složku repa)."""
    jmeno = os.path.basename(koren())
    return ([sedm_zip(), "a", "-t7z", "-mx=5", "-mhe=on", heslo_prepinac, archiv, jmeno]
            + [f"-x!{os.path.join(jmeno, v)}" for v in VYNECHAT] + [f"-xr!{v}" for v in VYNECHAT_VSUDE])


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__)
        return 2
    prikaz = argv[1]
    if prikaz == "vytvor":
        cil = argv[argv.index("--cil") + 1] if "--cil" in argv else vychozi_cil()
        os.makedirs(cil, exist_ok=True)
        archiv = os.path.join(cil, f"evido-zaloha-{datetime.date.today().isoformat()}.7z")
        if os.path.exists(archiv):
            sys.exit(f"CHYBA: {archiv} už existuje – smažte ho nebo zvolte jinou složku (--cil).")
        print("7-Zip se teď zeptá na heslo (2×). Nejdřív si heslo uložte do správce hesel a pak ho sem VLOŽTE (Ctrl+V),\n"
              "nepište ručně. Bez diakritiky. Při psaní se nic nezobrazuje – to je v pořádku.\n")
        r = subprocess.run(argumenty_vytvor(archiv), cwd=os.path.dirname(koren()))
        if r.returncode != 0 or not os.path.isfile(archiv):
            print("\nZáloha se NEPOVEDLA (viz hláška 7-Zipu výše).")
            return 1
        mb = os.path.getsize(archiv) / 1e6
        print(f"\nHotovo: {archiv} ({mb:.0f} MB)")
        if not (archiv.startswith("G:") or "CloudStorage" in archiv):
            print("Nahrajte soubor na drive.google.com (Nový → Nahrát soubor). Staré zálohy tam můžete po čase mazat.")
        print("Průzkumník Windows šifrovaný archiv neotevře – to je v pořádku; otevírá se 7-Zipem.")
        print("Doporučeno: zkontrolovat archiv příkazem  zaloha.py over \"" + archiv + "\"")
        return 0
    if prikaz == "over" and len(argv) > 2:
        r = subprocess.run([sedm_zip(), "t", "-p", argv[2]])
        print("\nArchiv je v pořádku." if r.returncode == 0 else "\nArchiv NEJDE otevřít (špatné heslo nebo poškozený soubor).")
        return r.returncode
    if prikaz == "obnov" and len(argv) > 3:
        cil = argv[3]
        if os.path.isdir(cil) and os.listdir(cil):
            sys.exit("CHYBA: cílová složka není prázdná – obnovujte do prázdné, ať se nic nepřepíše.")
        os.makedirs(cil, exist_ok=True)
        r = subprocess.run([sedm_zip(), "x", "-p", f"-o{cil}", argv[2]])
        print(f"\nObnoveno do {cil}." if r.returncode == 0 else "\nObnova se NEPOVEDLA.")
        return r.returncode
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
