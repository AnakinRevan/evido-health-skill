#!/usr/bin/env python3
"""Tvrdé zámky soukromí: git hooky, které nehlídá model, ale git sám (platí i pro push, který udělá člověk ručně).

Použití (z kořene repozitáře, na Windows `python -I -X utf8 …`):
  zamky.py            nainstaluje / obnoví zámky (opakované spuštění nevadí; cizí hook nikdy nepřepíše)
  zamky.py stav       vypíše, které zámky platí; kód 1, když některý chybí

Zámky:
  - repo skillu, `.git/hooks/pre-push`: před každým pushem spustí `publikuj.py kontrola --push <remote>/<větev>`
    (soubory i všechny odesílané commity); nález nebo chybějící Python → push se zastaví.
  - `personal-data/.git/hooks/pre-push` (má-li osobní složka vlastní git): zastaví každý push – osobní data se nikam
    neposílají (záloha = synchronizace složky, ne git remote).
Druhou vrstvou jsou pravidla v `.claude/settings.json` (Claude Code je vynucuje bez ohledu na model): `git push` vždy
čeká na potvrzení člověkem; `git add -f`, `--no-verify`, `core.hooksPath`, `curl`/`wget` jsou zakázané a Claude nesmí
číst nezačerněné podklady (`pracovni/kontrola/`). Kdo začerňuje vše, může si zakázat i čtení originálů:
`.claude/settings.local.json` → `"deny": ["Read(**/personal-data/dokumenty/**)"]` (jen u sebe – bez začernění je Claude číst musí).
"""
import os, stat, subprocess, sys

SKILL = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
KOREN = os.path.abspath(os.path.join(SKILL, "..", "..", ".."))
ZNACKA = "# evido-zamek"

PYTHON = r'''for p in python3 python py; do
  if command -v "$p" >/dev/null 2>&1 && "$p" -c "import sys; sys.exit(sys.version_info < (3, 10))" >/dev/null 2>&1; then
    PY="$p"; break
  fi
done
if [ -z "$PY" ]; then
  echo "Evido: nenašel jsem Python 3.10+, kontrolu osobních údajů nejde spustit – push zastaven." >&2
  exit 1
fi
'''

HOOK_SKILL = "#!/bin/sh\n" + ZNACKA + r''' – repo skillu: před pushem kontrola osobních údajů (tools/zamky.py)
remote="$1"
cd "$(git rev-parse --show-toplevel)" || exit 1
PY=""
''' + PYTHON + r'''rc=0
while read -r lref lsha rref rsha; do
  case "$lsha" in *[!0]*) ;; *) continue ;; esac      # mazání větve na remote – nic se neposílá
  cil=""
  case "$rref" in refs/heads/*)
    vetev="${rref#refs/heads/}"
    git rev-parse --verify --quiet "$remote/$vetev" >/dev/null && cil="$remote/$vetev" ;;
  esac
  if [ -n "$cil" ]; then
    "$PY" -I -X utf8 .claude/skills/evido/tools/publikuj.py kontrola --push "$cil" </dev/null || rc=1
  else
    "$PY" -I -X utf8 .claude/skills/evido/tools/publikuj.py kontrola --push </dev/null || rc=1
  fi
done
if [ "$rc" != 0 ]; then
  echo "Evido: push zastaven – kontrola osobních údajů nehlásí „čisto“ (viz výše)." >&2
fi
exit $rc
'''

HOOK_DATA = "#!/bin/sh\n" + ZNACKA + r''' – osobní složka: nikdy nikam nepushovat (tools/zamky.py)
echo "Evido: personal-data/ jsou soukromá zdravotní data – push zastaven. Zálohujte synchronizací složky." >&2
exit 1
'''


def cile():
    """(popis, cesta k .git, obsah hooku) – jen repozitáře, které existují."""
    out = []
    for popis, koren, obsah in (("repo skillu", KOREN, HOOK_SKILL),
                                ("osobní složka", os.path.join(KOREN, "personal-data"), HOOK_DATA)):
        if os.path.isdir(os.path.join(koren, ".git")):
            out.append((popis, os.path.join(koren, ".git", "hooks", "pre-push"), obsah))
    return out


def stav_hooku(cesta, obsah):
    if not os.path.isfile(cesta):
        return "chybí"
    txt = open(cesta, encoding="utf-8", errors="replace").read()
    if ZNACKA not in txt:
        return "cizí"
    return "platí" if txt == obsah else "zastaralý"


def hooks_path(git_dir):
    r = subprocess.run(["git", "-C", os.path.dirname(git_dir), "config", "--get", "core.hooksPath"],
                       capture_output=True, text=True)
    return r.stdout.strip()


def main(argv):
    if len(argv) > 1 and argv[1] in ("-h", "--help"):
        print(__doc__)
        return 2
    jen_stav = len(argv) > 1 and argv[1] == "stav"
    seznam = cile()
    if not seznam:
        print("Žádný git repozitář – zámky nejsou potřeba (skill bez gitu nic nepushuje).")
        return 0
    chybi = 0
    for popis, cesta, obsah in seznam:
        jiny = hooks_path(os.path.dirname(os.path.dirname(cesta)))
        if jiny:
            print(f"  POZOR {popis}: git používá jiné hooky (core.hooksPath={jiny}) – zámek by se nespustil; "
                  f"vypněte to: git config --unset core.hooksPath")
            chybi += 1
            continue
        s = stav_hooku(cesta, obsah)
        if s == "cizí":
            print(f"  POZOR {popis}: {cesta} už obsahuje vlastní hook – nepřepisuji; spojte je ručně.")
            chybi += 1
        elif s == "platí":
            print(f"  ✓ {popis}: zámek platí")
        elif jen_stav:
            print(f"  ✗ {popis}: zámek {s}")
            chybi += 1
        else:
            os.makedirs(os.path.dirname(cesta), exist_ok=True)
            with open(cesta, "w", encoding="utf-8", newline="\n") as f:
                f.write(obsah)
            os.chmod(cesta, os.stat(cesta).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
            print(f"  ✓ {popis}: zámek {'obnoven' if s == 'zastaralý' else 'nainstalován'}")
    return 1 if chybi else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
