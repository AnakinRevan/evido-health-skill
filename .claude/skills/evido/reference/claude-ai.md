# Evido v aplikaci Claude (claude.ai, Projekt) – poradce jen pro čtení

Doma (Claude Code na počítači) se data vedou a zapisují. V aplikaci Claude (web claude.ai, mobil, desktop) může mít
uživatel **Projekt** se skillem a otiskem dat: ptá se, posílá odkazy na videa a články k ověření, chce vysvětlit
výsledek – i když počítač neběží. **Zapisovat se tam nedá** (soubory Projektu jsou jen ke čtení a co Claude zapíše
v pískovišti, přežije nejvýš do konce rozhovoru). Proto dvě kopie dat nikdy „nežijí“ zvlášť: pravda je doma.

Kdy nabídnout: uživatel chce Evido „v mobilu bez zapnutého počítače“, „jako Projekt“, „v aplikaci Claude“, nebo
chce posílat videa k ověření z telefonu. Je-li počítač běžně zapnutý, lepší je Remote Control (`mobil.md`) – funguje
všechno včetně zápisu. Obojí jde mít zároveň.

## Příprava (v Claude Code, doma)
1. `python -I -X utf8 .claude/skills/evido/tools/claude_ai.py vse` → do `personal-data/claude-ai/`:
   - `evido-skill.zip` – skill bez osobních dat (návody a pár nástrojů; web, nasazení a testy zůstávají doma),
   - `evido-data-RRRR-MM-DD.json` – otisk dat k dnešku (`--s-prepisy` přidá přepisy zpráv: víc kontextu, ale větší
     a citlivější soubor – jen když uživatel chce),
   - `pokyny-projektu.txt` – text do pokynů Projektu.
2. **Řekni lidsky, co odchází kam:** skill neobsahuje nic osobního; otisk dat jsou jeho zdravotní údaje a nahráním
   je uloží do svého účtu Claude (firma Anthropic) – tam zůstanou, dokud je ze Projektu nesmaže. U **firemního
   účtu** dodej, že soubory pak leží v prostoru organizace a vlastní skilly i přístup k síti řídí správce – na
   zdravotní data je lepší soukromý účet. Bez jeho rozhodnutí nic nenahrávej (ani nemůžeš – nahrává sám).
3. Kroky pro uživatele (nahrává sám v prohlížeči, ideálně na počítači):
   1. claude.ai → **Plugins** (nebo `claude.ai/plugins`) → **Add** → **Upload plugin** → `evido-skill.zip`
      (ve starším rozhraní **Customize → Skills → + → Upload a skill**). Musí být zapnuté spouštění kódu
      (Nastavení → Capabilities → Code execution / tvorba souborů).
   2. **Projects → New project** „Evido“ → do **Instructions** vložit `pokyny-projektu.txt` → do **Files** nahrát
      `evido-data-….json`.
   3. Nový chat v Projektu – i v mobilní aplikaci Claude.
4. **Aktualizace:** otisk je stav k datu. Po větší změně (nová zpráva, výsledky) znovu `claude_ai.py data` a v Projektu
   starý soubor smazat a nahrát nový. Nová verze Evida → znovu `claude_ai.py skill` a skill nahradit.

## Chování v claude.ai (režim jen pro čtení)
Poznáš ho tak, že chybí složka `personal-data/` a v Projektu je soubor `evido-data-….json` (klíč `evido_otisk`).
- Data čti z otisku (`soubory` → `profil.json`, `leky.json`, `STAV.md`…; formát `data.md`). Na začátku řekni jednou
  větou, k jakému datu otisk je (`evido_otisk.datum`); je-li starší než měsíc, připomeň aktualizaci (kroky výše).
- Na výpočty (`kontrola.py`, `davky.py`) otisk rozbal do pískoviště: najdi ho (`find / -name "evido-data-*.json"
  2>/dev/null`) a `python -I -X utf8 <skill>/tools/claude_ai.py rozbal <otisk>`; pak nástroje spouštěj z té složky.
  Je to jen pracovní kopie.
- **Nezapisuj** (`zapis.py` tu nemá smysl, web se tu nestaví). Co by se mělo zapsat – nový lék, výsledek, termín,
  otázka pro lékaře, ověřené tvrzení se zdrojem –, dej na konec odpovědi do bloku:

  ```
  Pro Claude Code (vložte do Evida na počítači):
  - zapsat: … (co, kdy, odkud, zdroj)
  ```
  a řekni, ať ho uživatel zkopíruje do Claude Code. Tam se zapíše obvyklou cestou (`zapis.py`, kontrola, web).
- Ověřování odkazů (YouTube, články) podle `novinky.md` a `zdroje.md`. Přepis videa si v pískovišti nestáhneš, když síť
  nepustí – pracuj s tím, co je dostupné (název, popis, co uživatel přepíše), a řekni poctivě, co ověřit nešlo.
- `pubmed.py` a `sukl.py` potřebují síť; když je pískoviště zablokuje, hledej přes vyhledávání na webu
  (obecně, nikdy s osobními údaji) a citaci doplň s PMID/DOI.
- Vše ostatní (tři pravidla, jak mluvit, druhy výroků, soukromí) platí beze změny.
