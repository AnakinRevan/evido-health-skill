# Evido – Moje zdraví

🇬🇧 [English](README.md) · 🇨🇿 **Česky** · 🇸🇰 [Slovensky](README.sk.md) · 🇩🇪 [Deutsch](README.de.md)

![Evido – celé vaše zdraví na jednom místě. Skill pro Claude Code: 3D mapa těla, graf LDL cholesterolu, přehled zdraví a panel Objevujte](docs/img/banner-cs.png)

**Celé vaše zdraví na jednom místě – evidenci za vás vede zdravotní rádce postavený na doložených zdrojích.** Zprávy,
výsledky, léky, očkování i prevence jsou v jedné evidenci u vás v počítači. Pošlete mu zprávu od lékaře, výsledky krve
nebo fotku krabičky léků: zapíše je do vaší zdravotní dokumentace, vysvětlí je lidskou řečí, sečte dávky doplňků, dohledá známé
interakce léků v ověřených zdrojích, připomene prevenci, na kterou máte nárok, a připraví otázky pro lékaře. Z toho všeho sestaví přehlednou aplikaci
pro počítač i mobil.

K rozhovoru s Claudem potřebujete **počítač**; telefon je volitelný – jen k prohlížení aplikace.

**Nenahrazuje lékaře, lékárníka ani jiné zdravotníky** (sestru, fyzioterapeuta, nutričního terapeuta, psychologa
a další). Dává do pořádku vaše záznamy a připravuje pro ně informace a otázky. U každé rady je
zdroj a síla důkazu; co zdroj nemá, je označené jako „úvaha AI“. Při akutních potížích volejte záchranku: 155 nebo 112 v Česku a v EU, 999 ve Spojeném království, 911 v USA.

### K čemu Evido je
Evido je **nástroj pro informace a pořádek** ve zdravotních záznamech jednoho dospělého člověka – ke vzdělávání
a vedení osobních záznamů. **Není zdravotnický prostředek:** nestanovuje diagnózy, nedoporučuje ani nemění léčbu nemocí,
nerozhoduje o lécích, není určené pro akutní stavy ani pro sledování nemoci. Obecné rady (pohyb, jídlo, prevence)
pocházejí z publikovaných doporučených postupů a nejsou individuální lékařskou radou. Skóre a simulace (např. riziko srdce) jsou odhady pro skupinu lidí z publikovaných modelů, slouží
k pochopení – nejsou předpovědí pro vás. Dohledání interakcí může něco minout; vždy se zeptejte lékaře nebo lékárníka.
O vašem zdraví rozhodujete vy s lékařem.

**Zdravotní obsah zatím neprošel revizí lékaře.** Každé doporučení musí citovat doporučený postup nebo studii, odborná
kontrola ale zatím chybí – viz [Odborná revize](#odborná-revize--hledám-lékaře).

**Postavené hlavně pro Česko, Německo ve zkušebním provozu:** ukázka a připravená pravidla prevence jsou české; Německo
má vlastní pravidla, tísňová čísla a laboratorní jednotky ve zkušebním provozu a rozhraní aplikace je i anglicky
a německy (zkušební provoz). Claude mluví vaším jazykem a umí dohledat pravidla jiné země, počítejte ale s více
ručními kroky.

## Jak to vypadá

| | |
|---|---|
| ![Laboratoř s grafy a normami](docs/img/laborator.png) | ![Stránka Diagnózy s 3D mapou těla (záznamy autora)](docs/img/mapa.png) |
| **Laboratoř** – grafy za zvolené období, normy a jestli je změna pravděpodobně skutečná, nebo jen běžné kolísání | **Mapa těla ve 3D** – kam v těle vaše záznamy patří; vidět jsou jen orgány se záznamem |
| ![Simulace Srdce a cévy](docs/img/simulace.png) | ![List na návštěvu lékaře](docs/img/navsteva.png) |
| **Simulace „co kdyby“** – odhad publikovaného modelu, jaké riziko infarktu a mrtvice za 10 let mají lidé s hodnotami jako vy, a co ho sníží | **Na návštěvu lékaře** – otázky, potíže, léky a výsledky na jednom listu k tisku |
| <img src="docs/img/hra.png" width="280" alt="Hra Víc, nebo míň? v telefonu"> | <img src="docs/img/telefon.png" width="280" alt="Přehled v telefonu"> |
| **Hry o zdraví** – o jídle a zdravotních tvrzeních hrou, na počítači i v telefonu | **V telefonu** – stejná aplikace, jen k prohlížení |

![Z výzkumu: zdravotní tvrzení ověřené proti studiím](docs/img/myty.png)
**Z výzkumu** – nové studie k vašim tématům a tvrzení z podcastů nebo videí ověřená proti studiím: co říkají studie, kdo to tvrdí a zda má na věci doložený finanční zájem, s otevřenými zdroji. Hledání a filtry podle druhu a tématu.

![Chat s Claudem v aplikaci na počítači](docs/img/chat.png)
**Zeptejte se Clauda přímo v aplikaci** – když aplikace běží na vašem počítači (z Claude Code nebo dvojklikem na `Evido.bat` / `Evido.command`), okno chatu odpovídá z vašich záznamů, umí zapsat nové údaje a nabízí klikací nápovědy. Ve verzi v mobilu není.

![Kroky, spánek a klidový tep z iPhonu a hodinek jako měsíční grafy](docs/img/hodinky.png)
**Hodinky a telefon** – v aplikaci Zdraví v iPhonu exportujte data a ZIP dejte Claudovi: kroky, spánek, klidový tep, variabilita tepu a VO2max jako průměry za 30 dní a měsíční grafy za poslední rok. Čte se na vašem počítači a ukládají se jen denní souhrny. (Smyšlená data.)

![Kontrola začerněné kopie lékařské zprávy, než ji Claude uvidí](docs/img/kontrola.png)
**Nahrajte zprávu, nejdřív ji zkontrolujte** – fotku nebo PDF přetáhněte do chatu: osobní údaje se začerní na vašem počítači, vy projdete každou stranu (a můžete ručně dočernit) a teprve pak kopii čte Claude. Originál zůstává ve vaší složce; stránka zprávy pak ukazuje kopii a originál je o jedno kliknutí dál. (Smyšlená zpráva.)


Na snímcích je **vymyšlená ukázková osoba** (testovací data v `.claude/skills/evido/tests/ukazka/`). Jedinou výjimkou
je **stránka Diagnózy s 3D mapou těla**: pochází z vlastních záznamů autora, se souhlasem autora (jen místa na těle
a počty – bez názvů diagnóz a dat).

## Co potřebujete
- Počítač s Windows, macOS nebo Linuxem a **Python 3.10 nebo novější**. Vyzkoušeno na Windows 11; macOS a Linux by
  měly fungovat – zpětná vazba je vítaná.
- Placené předplatné [Claude](https://claude.com/pricing), které zahrnuje Claude Code (asistenta, se kterým budete
  mluvit) – **stačí Claude Pro**. Bezplatný tarif Claude Code nezahrnuje; místo předplatného jde platit podle spotřeby přes
  účet Claude Console (API) (ověřeno v prosinci 2026, aktuální ceny na odkazu).
- Asi 20 minut na instalaci. Programovat nemusíte – všechno se ovládá psaním běžných vět. Instalace programů vám
  není příjemná? Instalaci vám může udělat někdo zkušenější (asi 20 minut), pak už jen píšete.
- Jen pro volitelný přístup z mobilu: bezplatný účet Cloudflare a Node.js (Claude vás provede, viz níže).

**Kolik to spotřebuje z předplatného (změřeno v prosinci 2026, Claude Opus 5.5):** rychlý start – od „začneme“ přes
jazyk, souhlas, cíl a pět otázek po první vyhodnocení a aplikaci – zabral 7 zpráv a asi 45 volání modelu. To je zhruba
**4,7 milionu vstupních tokenů (asi 98 % znovu načteno z mezipaměti, což je levné) a 26 tisíc výstupních**, tedy asi
**2,3 USD v cenách API**. S předplatným Pro nebo Max se to jen započítá do limitů a pohodlně se to vejde do jedné
relace. Běžné dotazy potom stojí mnohem méně: první zpráva konverzace načte asi 25–30 tisíc tokenů a samotné sestavení
aplikace nestojí skoro nic, protože běží v Pythonu ve vašem počítači. Víc spotřebuje přečtení dlouhé lékařské zprávy
nebo celý vstupní rozhovor.

**Cizí slova, každé jednou větou:** *Python* je bezplatný program, ve kterém běží pomocné nástroje Evida. *VS Code* je
bezplatný editor, ve kterém si s Claudem píšete. *Claude Code* je verze Clauda, která umí pracovat se soubory ve vašem
počítači. *GitHub* je web, kde je Evido zveřejněné. *ZIP* je jeden zabalený soubor, ve kterém je celá složka.
*Příkaz* je pokyn, který Claude spustí ve vašem počítači (nástroje Evida jsou povolené předem, ostatní povolujete vy).

## Instalace krok za krokem
1. **Python 3.10 nebo novější** (pomocné nástroje): stáhněte ho z [python.org](https://www.python.org/downloads/)
   a nainstalujte. Na Windows při instalaci **zaškrtněte „Add python.exe to PATH“** (když příkaz `python` otevře
   Microsoft Store, vypněte v nastavení Windows „Aliasy pro spouštění aplikací“ u Pythonu). Na macOS a Linuxu se
   příkaz obvykle jmenuje `python3` – Claude to ví. Na macOS nainstalujte Python z python.org, i když systém nabízí
   vlastní; ověříte to v aplikaci Terminál příkazem `python3 --version` (mělo by se objevit 3.10 nebo vyšší).
2. **VS Code** (program, ve kterém s Claudem mluvíte): stáhněte z [code.visualstudio.com](https://code.visualstudio.com/)
   a nainstalujte.
3. **Rozšíření Claude Code:** ve VS Code vlevo klikněte na ikonu Rozšíření (čtyři čtverečky), vyhledejte
   „Claude Code“, klikněte na Instalovat a přihlaste se svým účtem Claude. *Mělo by se objevit: ikona Claude ve VS Code
   a po přihlášení okno pro psaní.*
4. **Evido:** na stránce projektu na GitHubu (https://github.com/MiroTheNut/evido-health-skill) klikněte na zelené tlačítko **Code → Download ZIP**. ZIP rozbalte do
   složky, kterou nebudete mazat (např. Dokumenty\Evido).
5. Ve VS Code **Soubor → Otevřít složku…** a vyberte rozbalenou složku. Když se VS Code zeptá, jestli složce důvěřujete,
   potvrďte.
6. Otevřete panel Claude (ikona Claude vpravo nahoře nebo v levém panelu) a napište:
   **„Nainstaluj knihovny pro Evido“**. Claude to udělá za vás (na povolení příkazů odpovídejte „Ano“).
   *Mělo by se objevit: Claude ohlásí, že knihovny jsou nainstalované.*
7. Napište **„začneme“**. *Mělo by se objevit: Claude založí složku `personal-data/` a zeptá se, jakým jazykem chcete mluvit.*

Raději terminál? Claude Code funguje i jako program v příkazové řádce (CLI): otevřete terminál ve složce Evida,
spusťte `claude` a pište stejné věty.

**Bez VS Code – jen aplikace s chatem:** nainstalujte Python (krok 1) a Claude Code jako program v příkazové
řádce ([claude.com/claude-code](https://claude.com/claude-code)), jednou se přihlaste příkazem `claude` v terminálu
a pak ve složce Evida dvakrát klikněte na **`Evido.bat`** (Windows) nebo **`Evido.command`** (macOS; na Linuxu
`./Evido.command`). Nabídne instalaci knihoven, založí složku `personal-data/`, postaví vaši aplikaci a otevře ji
v prohlížeči – tam klikněte na „Chat“ a chat vás provede úvodním rozhovorem. Černé okno nechte po dobu práce otevřené.
Chat zvládne základní věci – otázky, vysvětlení, zápis do dat, zpracování zprávy. Nastavení začerňování jména,
kopie do mobilu nebo zálohy se dělá dál v Claude Code.

**Povolení příkazů:** nástroje Evida (`python -I -X utf8 .claude/skills/evido/tools/…`) jsou povolené předem
v souboru projektu `.claude/settings.json`, takže je Claude spouští bez ptaní. U ostatních příkazů se ptá. Když vám příkaz nic neříká, něco maže nebo
posílá data na internet, odpovězte „Ne“ a zeptejte se Clauda, co dělá. **Jednoduché pravidlo: nejste-li si jistí,
zeptejte se „co ten příkaz dělá?“ a teprve pak povolte.**

## Jak to probíhá
- **Začátek (10 minut):** Claude se zeptá na jazyk a zemi, vysvětlí, jak zachází s daty, a zeptá se, **co chcete
  řešit** – prevenci, váhu, kondici, léky a doplňky, konkrétní potíž, nebo nemoc, se kterou se léčíte. Po pěti otázkách
  dostanete první radu a vaši aplikaci.
- **Pak postupně:** doplníte zprávy, výsledky a léky (stačí fotky nebo PDF) a Claude se doptá na zbytek. Nic není
  povinné, každou otázku můžete přeskočit.
- **Aplikaci** otevřete větou „otevři web“. Běží jen ve vašem počítači.
- **Mobil (zkušební):** napište „chci to v mobilu“ a Claude vás krok za krokem provede. Kopie aplikace **i s vašimi
  daty** se pak nahraje do **vašeho vlastního účtu Cloudflare**, chráněná přihlášením Cloudflare Access (váš e-mail
  a jednorázový kód), přihlásit se můžete jen vy. Doporučujeme kopii zašifrovat vlastním heslem – Cloudflare pak
  uchovává jen nečitelná data. V telefonu pak projdete dva kroky: přihlášení Cloudflare (e-mail a kód) ověří, že jste
  to vy, a vaše heslo odemkne data – zadáte ho jen jednou na zařízení. Proč obojí: přihlášení nepustí dovnitř cizí,
  ale bez vašeho hesla by kopii mohl přečíst sám Cloudflare.
  Chcete-li mít všechno jen v počítači, mobil vynechte.
- **Psát Claudovi z mobilu (Remote Control):** aplikace v mobilu výše je na prohlížení. Chcete-li z telefonu s Evidem
  *mluvit* – přidat zprávu, na něco se zeptat –, spusťte v terminálu ve složce Evido `claude remote-control`, nechte ho
  běžet a relaci otevřete v aplikaci Claude v mobilu. Všechno dál běží na vašem počítači (musí zůstat zapnutý) a nic se
  nenahrává do Cloudflare. Potřebujete Claude Code v terminálu a tarif Pro nebo vyšší; viz
  [dokumentace Remote Control](https://code.claude.com/docs/en/remote-control.md). V telefonu zatím neotestováno –
  budeme rádi za zpětnou vazbu.
- **Raději aplikaci než VS Code?** Aplikace Claude pro Windows a macOS má záložku **Code**, která pracuje s místní
  složkou: otevřete v ní složku Evido a pište stejné věty ([dokumentace](https://code.claude.com/docs/en/desktop.md)).
- **Evido jako Projekt v aplikaci Claude (jen pro čtení, bez počítače):** napište „chci Evido v aplikaci Claude“.
  Claude připraví dva soubory, které si sami nahrajete: skill (bez osobních údajů) a otisk vašich dat, k tomu pokyny
  pro Projekt v aplikaci Claude (web, mobil, desktop). Tam se můžete ptát a posílat videa či články k ověření i při
  vypnutém počítači, ale nic se neukládá: co je potřeba zapsat, Claude shrne a vy to doma vložíte do Claude Code.
  Nahráním otisku se vaše zdravotní údaje uloží do vašeho účtu Claude – je to vaše volba; lepší je soukromý účet než
  pracovní. V claude.ai musí být zapnuté skilly a spouštění kódu.
- **Chat v aplikaci na počítači:** když web běží z Claude Code na vašem počítači, je vpravo dole tlačítko
  **Chat** a s Evidem můžete psát přímo na stránce (prototyp; ve verzi v mobilu není). Protože se na povolení nikdy
  neptá, smí číst jen vaši osobní složku a skill a stahovat stránky jen z ověřených zdravotních zdrojů (PubMed, WHO,
  NICE, SÚKL a podobně); jiný odkaz, třeba článek k ověření, dejte Claudovi v Claude Code.

### Co můžete Claudovi napsat

| Situace | Napište |
|---|---|
| Byli jste u lékaře | „Byl jsem u doktora, tady je zpráva“ + fotka nebo PDF |
| Přišly výsledky krve | „Tady jsou výsledky“ + fotka |
| Něco vás trápí | „Pálí mě žáha“, „bolí mě záda už týden“ |
| Změřili jste se | „Tlak 128/82, váha 72 kg“ |
| Nový lék nebo doplněk | „Začal jsem brát…“ + fotka krabičky |
| Jdete k lékaři | „Připrav mi list na návštěvu“ |
| Evido bez počítače | „Chci Evido v aplikaci Claude“ |
| Prevence | „Jak jsem na tom s prevencí?“ |
| Jídlo, hubnutí | „Chci zhubnout“, „kolik mám jíst?“ |

## Co umí
- **Přehled:** jak na tom jste na první pohled, rámeček „Pozor – proberte s lékařem“ (např. riziková kombinace léků,
  velmi neobvyklý výsledek nebo potíž, která trvá příliš dlouho), nejbližší úkoly a 3D mapa vašeho těla.
- **Zprávy a výsledky:** přepis a vysvětlení zpráv (i z fotek), laboratoře s grafy za zvolené období a shrnutím
  jednou větou, upozornění na velmi neobvyklé hodnoty. Domácí močové proužky (URS-14 apod.): výsledek zadáte, nebo
  ho nechte přečíst z fotky vedle barevné stupnice, i v okně chatu (zkušebně).
- **Léky a doplňky:** rozvrh užívání, součet dávek proti bezpečným hranicím, známé interakce dohledané v ověřených
  zdrojích při přidání léku nebo na požádání (např. lék na ředění krve s ginkgem nebo ibuprofenem) – lékárníka to
  nenahrazuje.
- **Očkování a prevence:** co vám hradí pojišťovna a kdy – co máte hotové, co udělat teď, co přijde do pěti let
  a později podle věku, k tomu samovyšetření (pro ČR připravené, jinde Claude pravidla dohledá); plán a kalendář.
- **Potíže:** krátké shrnutí a vývoj, varovné příznaky, na které dát pozor (vždy s radou jít k lékaři), co zkusit doma
  podle doporučených postupů, otázky pro lékaře a upozornění „čas k lékaři“, když potíž trvá déle, než by měla.
- **Lékař:** karta pacienta pro záchranáře a nového lékaře, list na návštěvu k vytištění.
- **Data z hodinek a telefonu (Zdraví v iPhonu):** v aplikaci Zdraví exportujte všechna data a ZIP dejte Claudovi –
  kroky, spánek, klidový tep, variabilita tepu a VO2max se objeví jako měsíční grafy v Životním stylu. Čte se na vašem
  počítači a uloží se jen denní souhrny (trasy GPS ani EKG se nečtou). Android zatím ne.
- **Hledání** ve všech vašich záznamech, nalezená slova jsou zvýrazněná.
- **Bonus:** zásady stravy a kolik jíst, simulace „co kdyby“, hry o zdraví, Z výzkumu (nové studie a tvrzení ověřená proti studiím).

## Kde jsou vaše data a kdo je čte
- **Zdravotní údaje jsou velmi osobní věc.** Patří k tomu nejcitlivějšímu, co o sobě máte – co z nich Claudovi
  svěříte, je vaše rozhodnutí a vaše riziko. Než začnete, přečtěte si tento oddíl celý.
- **Upřímně hned na začátku:** soubory jsou u vás, ale co Claude čte (zprávy, výsledky, váš rozhovor), odchází ke
  zpracování na servery firmy Anthropic v USA. Úplné soukromí to tedy není – rozhodněte se podle toho (podrobnosti níže).
- Všechno osobní je ve složce `personal-data/` ve vašem počítači. Do projektu na GitHubu se **nikdy neodešle**.
  Evido nemá **žádný server ani databázi uživatelů** – autor vaše data nikdy nevidí, takže není co uniknout centrálně.
  Chrání je váš počítač: heslo k přihlášení a zapnuté šifrování disku (BitLocker ve Windows, FileVault na Macu);
  Claude vám to připomene.
- Co Claude čte, zpracovává firma Anthropic (stejně jako u každé AI v cloudu). Skill to na začátku vysvětlí a zeptá
  se na souhlas. Jestli se vaše rozhovory smí použít k tréninku modelů Anthropic, rozhodujete vy: zkontrolujte
  nastavení „Model Improvement“ v nastavení soukromí Claude ([jak to funguje](https://privacy.claude.com/en/articles/10023580-is-my-data-used-for-model-training)).
  Anthropic data zpracovává mimo EU (převážně v USA) podle svých podmínek – než se rozhodnete, přečtěte si je, hlavně
  u zdravotních dat. U pracovního účtu tato nastavení řídí správce organizace; na zdravotní data je lepší soukromý účet.
- **Chcete, aby Claude viděl méně?** Zprávy si před vložením anonymizujte: začerněte nebo ořízněte jméno, rodné
  číslo, adresu, číslo pojištěnce a razítko lékaře (na papíře fixou před skenováním, v PDF nebo fotce v libovolném
  editoru). Evido funguje stejně i bez nich. Samotný zdravotní obsah (diagnózy, výsledky, léky) ale přečíst musí,
  jinak není co vyhodnotit. **Začernění ale není anonymita:** Anthropic ví, ze kterého účtu zprávy přišly, a kombinace
  diagnóz, léků a dat vyšetření může člověka prozradit i bez jména. Začernění jen ubere údaje navíc.
  **PDF s textem se začerní samo:** než ho Claude přečte, `pdf_text.py` ve vašem počítači zakryje rodné číslo, číslo
  pojištěnce, telefon, e-mail, číslo účtu (IBAN) a adresu – a po jednorázovém nastavení, které spustíte sami
  v terminálu (`zacernit.py nastavit`, ukládají se jen solené otisky), i vaše jméno a bydliště. **Fotky a skeny**
  se dají začernit taky, když si nainstalujete bezplatný lokální program na čtení textu Tesseract: uložte je do
  složky `dokumenty/` místo vložení do chatu a Claude z nich udělá kopii s černými obdélníky. Tu si před tím, než ji
  Claude přečte, sami zkontrolujte – čtení textu může přehlédnout razítko, ručně psaný nebo špatně čitelný řádek.
- Když zapnete mobil, kopie aplikace s vašimi daty je ve vašem účtu Cloudflare (viz výše). Přihlášení a zámek
  otiskem prstu řídí, **kdo se dovnitř dostane**. **Zapněte šifrování vlastním heslem** (Claude ho nabídne, heslo
  zadáváte sami v terminálu) a kopie se před nahráním zašifruje – Cloudflare pak uchovává jen nečitelná data a telefon
  je rozšifruje, až jednou zadáte heslo. Bez něj kopie zašifrovaná vaším heslem není.
- **Citlivé záznamy zůstanou v počítači:** diagnóza, zpráva nebo záznam rodinné anamnézy, které označíte jako citlivé
  (např. psychiatrie nebo genetika – Claude se zeptá), se do kopie v mobilu ani na kartu pacienta nedostanou. Claude je
  čte dál.
- Rodné číslo, číslo pojištěnce ani hesla se neukládají.
- **Záloha:** Claude s vámi na začátku domluví zálohu (synchronizace složky přes Google Drive / OneDrive, nebo
  šifrovaný archiv). Bez zálohy o data při ztrátě počítače přijdete.

## Aktualizace a smazání
- **Evido samo hlídá aktualizace:** na začátku konverzace, nejvýš jednou týdně, se zeptá GitHubu na číslo poslední
  verze. Nic o vás se neposílá – GitHub vidí jen vaši internetovou adresu. Je-li novější verze, Claude vám to řekne
  a nabídne aktualizaci. Nechcete? Řekněte Claudovi „nehlídej aktualizace“.
- **Nová verze:** vaše data jsou jen v `personal-data/`. Stáhněte nový ZIP, rozbalte ho do **nové** složky, pak do ní
  **přesuňte** složku `personal-data/` ze staré složky a novou složku otevřete ve VS Code. Starou složku si nechte, dokud
  neověříte, že vše funguje. (S gitem: `git pull` – vaše data v repozitáři nejsou a zůstanou beze změny.) Co je nového,
  je v [přehledu změn](.claude/skills/evido/CHANGELOG.md).
- **Smazat všechno:** smažte složku Evida (i s `personal-data/`), její zálohu a – pokud jste nastavili mobil – projekt
  ve vašem účtu Cloudflare.

## Jazyky
- Claude s vámi mluví a píše vaším jazykem. Co sepíše (doporučení, přepisy, zásady stravy), zůstává v tomto jazyce – nic
  se automaticky nepřekládá.
- Rozhraní aplikace je **česky**, **slovensky**, **anglicky** a **německy** (slovenština, angličtina a němčina ve zkušebním provozu – přeloženo
  s pomocí AI, zatím bez kontroly rodilými mluvčími). Podtitulek loga („Moje zdraví“) se řídí vaším jazykem. Pro jiný
  jazyk Claude nabídne přeložit rozhraní do něj (po aktualizacích skillu může být potřeba překlad doplnit).
- **Země:** připravená pravidla prevence, tísňová čísla a jednotky jsou pro **Česko** a ve zkušebním provozu pro
  **Slovensko** a **Německo** (zákonné pojištění – pravidla G-BA a STIKO; Evido rozumí německým jednotkám mg/dl). Pro jiné země
  Claude místní pravidla dohledá.
- Vlastní pokyny skillu jsou česky; Claude se jimi řídí v jakémkoli jazyce.

## Časté otázky
- **Kolik to stojí?** Evido je zdarma. Platíte jen Claude: tarif Pro nebo vyšší, nebo kredit API podle spotřeby – bezplatný tarif
  Claude Code nezahrnuje.
- **Může se splést?** Ano. Claude může špatně přečíst zprávu nebo přehlédnout interakci a doporučení se mění. Proto
  má každá rada zdroj, domněnky jsou označené jako „Úvaha AI“ a na lécích se nic nemění bez lékaře. Důležité věci si
  vždy ověřte u lékaře nebo lékárníka.
- **Co když přestanu?** Data zůstanou ve vaší složce jako běžné soubory (JSON, PDF). Aplikace funguje i bez Clauda,
  jen se už nebude aktualizovat.
- **Funguje to i mimo Česko?** Německo je podporované ve zkušební verzi (beta): rozhraní německy nebo anglicky,
  německá pravidla prevence (prohlídky a screeningy hrazené GKV, očkování podle STIKO) a německé jednotky (mg/dl).
  Jinde to funguje částečně: Claude mluví vaším jazykem a rozhraní může být česky, anglicky nebo německy, ale pravidla
  prevence vaší země musí Claude dohledat a odhady rizika srdce přiřadit k rizikové skupině vaší země. Počítejte
  s více ručními kroky a výsledky si ověřte u lékaře. Hra *Víc, nebo míň?* pracuje s českými jídly a porcemi, proto je
  jen v češtině.

## Zpětná vazba
Našli jste chybu nebo máte nápad? Řekněte Claudovi „připrav report pro autora Evida“. Sepíše krátké hlášení bez vašich
osobních údajů, ukáže vám ho a uloží do souboru. Odešlete ho sami přes
[formulář na GitHubu](https://github.com/MiroTheNut/evido-health-skill/issues/new/choose) (hlášení jsou veřejná, formulář
proto chce potvrdit, že v nich nejsou osobní ani zdravotní údaje). Stejný návod je i v aplikaci: patička → „Nahlásit
chybu“. Přikládáte-li snímky obrazovky, nejdřív ořízněte nebo zakryjte vše osobní. Claude sám nic neodesílá.
Bezpečnostní chyba nebo omylem zveřejněné osobní údaje: viz [SECURITY.md](SECURITY.md).

## Odborná revize – hledám lékaře
Jste lékař nebo lékařka, lékárník, sestra či jiný zdravotník? Technická stránka Evida je otestovaná, zdravotní obsah –
bezpečnostní pravidla, česká pravidla prevence, výpočty rizik, hra o mýtech – by ale měl projít rukama někoho z oboru,
ne zůstat na AI. Pomůže i jedna oblast nebo jediné pravidlo, nic instalovat nemusíte:
**[co projít a jak dát vědět](docs/medical-review.cs.md)**.

## Pro pokročilé
- **OpenAI Codex nebo Google Antigravity místo Claude Code:** oba čtou `AGENTS.md` a skill v `.agents/skills/` a chat
  v lokálním webu je použije, když Claude Code nemáte. Zámky soukromí jsou tam slabší: Codex hlídá jen zakázané příkazy
  (`.codex/rules/`, až projekt označíte jako důvěryhodný), Antigravity jen pravidla, která si jednou zapíšete příkazem
  `python -I -X utf8 .claude/skills/evido/tools/agenti.py antigravity --zapsat`, a čtení složky nezakáže ani jeden.
  Text jde k OpenAI nebo Googlu místo Anthropic. Podrobnosti: `.claude/skills/evido/reference/instalace.md`.
- Klonování místo ZIP: `git clone https://github.com/MiroTheNut/evido-health-skill.git`
- Knihovny ručně: `pip install -r .claude/skills/evido/requirements.txt` (pasti na Windows:
  `.claude/skills/evido/reference/instalace.md`).
- Historie změn dat: udělejte z `personal-data/` vlastní soukromé git repo (`git init` uvnitř); skill pak data po
  každém kroku uloží tam.
- Struktura:

  ```text
  .claude/skills/evido/   skill: SKILL.md, návody (reference/), nástroje (tools/), šablona (template/), testovací uživatelé (tests/)
  docs/img/               snímky do tohoto README (vymyšlená ukázková osoba; mapa těla ze záznamů autora)
  personal-data/          vaše osobní data – vytvoří se při „začneme“, do gitu nejde
  ```

## Odpovědnost
Evido se poskytuje „tak, jak je“, bez jakékoli záruky (viz licence MIT v [LICENSE](LICENSE)). Pracuje s modelem
umělé inteligence (Claude), jehož výstupy mohou být chybné nebo neúplné. Autor neručí za to, co umělá inteligence
navrhne, za rozhodnutí podle toho učiněná ani za to, jak ostatní tento software používají, upravují nebo šíří. Evido
používáte na vlastní odpovědnost; cokoli důležitého pro zdraví si ověřte u lékaře, lékárníka nebo jiného zdravotníka.
Na vlastní riziko také rozhodujete, jaké zdravotní údaje svěříte Claudovi (Anthropic) a případně Cloudflare – autor
k vašim datům nemá přístup, a nemůže je proto ani chránit, ani smazat.

## Licence
MIT – viz [LICENSE](LICENSE). Písma, ikony, 3D model těla, three.js a údaje o potravinách mají vlastní licence – viz
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Při šíření upravených verzí zachovejte uvedení autora a odkaz na tento repozitář
(patička aplikace ho obsahuje).

Dotazník WHO-5 (Index well-being) je © Světová zdravotnická organizace, licence
[CC BY-NC-SA 3.0 IGO](https://creativecommons.org/licenses/by-nc-sa/3.0/igo/) – jen nekomerčně; licence MIT se na něj
nevztahuje.
