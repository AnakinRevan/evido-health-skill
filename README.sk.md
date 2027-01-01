# Evido – Moje zdravie

🇬🇧 [English](README.md) · 🇨🇿 [Česky](README.cs.md) · 🇸🇰 **Slovensky** · 🇩🇪 [Deutsch](README.de.md)

![Evido – celé vaše zdravie na jednom mieste. Skill pre Claude Code: 3D mapa tela, graf LDL cholesterolu, prehľad zdravia a panel Objavujte](docs/img/banner.png)

**Celé vaše zdravie na jednom mieste – evidenciu za vás vedie zdravotný radca postavený na doložených zdrojoch.**
Správy, výsledky, lieky, očkovanie aj prevencia sú v jednej evidencii vo vašom počítači. Pošlite mu správu od lekára,
výsledky krvi alebo fotku škatuľky liekov: zapíše ich do vašej zdravotnej dokumentácie, vysvetlí ich ľudskou rečou,
sčíta dávky doplnkov výživy, dohľadá známe interakcie liekov v overených zdrojoch, pripomenie prevenciu, na ktorú máte
nárok, a pripraví otázky pre lekára. Z toho všetkého zostaví prehľadnú aplikáciu pre počítač aj mobil.

Na rozhovor s Claudom potrebujete **počítač**; telefón je voliteľný – len na prezeranie aplikácie.

> [!IMPORTANT]
> **Slovenčina je v beta verzii.** Slovenské rozhranie a pravidlá pre Slovensko boli preložené, resp. pripravené
> s pomocou AI a zatiaľ ich neskontroloval rodený hovoriaci ani lekár na Slovensku. Spätnú väzbu veľmi uvítame:
> cez [formulár pre spätnú väzbu](https://github.com/MiroTheNut/evido-health-skill/issues/new/choose)
> alebo – pre odborníkov – cez [odbornú revíziu](docs/medical-review.md) (v angličtine).

**Nenahrádza lekára, lekárnika ani iných zdravotníkov** (sestru, fyzioterapeuta, nutričného terapeuta, psychológa
a ďalších). Dáva do poriadku vaše záznamy a pripravuje pre nich informácie a otázky. Pri každej rade je zdroj a sila
dôkazu; čo zdroj nemá, je označené ako „Úvaha AI“. **V núdzi:** na Slovensku **112** (tiesňová linka) alebo
**155** (záchranná služba); v duševnej kríze Linka dôvery Nezábudka **0800 800 566** (nonstop, zadarmo). V EÚ platí
112, v Spojenom kráľovstve 999, v USA 911.

### Na čo Evido je
Evido je **nástroj na informácie a poriadok** v zdravotných záznamoch jedného dospelého človeka – na vzdelávanie
a vedenie osobných záznamov. **Nie je zdravotníckou pomôckou:** nestanovuje diagnózy, neodporúča ani nemení liečbu
chorôb, nerozhoduje o liekoch, nie je určené na akútne stavy ani na sledovanie choroby. Všeobecné rady (pohyb, jedlo,
prevencia) pochádzajú z publikovaných odporúčaných postupov a nie sú individuálnou lekárskou radou. Skóre a simulácie
(napr. riziko srdca) sú odhady pre skupinu ľudí z publikovaných modelov, slúžia na pochopenie – nie sú predpoveďou pre
vás. Dohľadanie interakcií môže niečo prehliadnuť; vždy sa opýtajte lekára alebo lekárnika. O vašom zdraví rozhodujete
vy s lekárom.

**Zdravotný obsah zatiaľ neprešiel revíziou lekára.** Každé odporúčanie musí citovať odporúčaný postup alebo štúdiu,
odborná kontrola však zatiaľ chýba – pozri [Odborná revízia](#odborná-revízia--hľadám-lekára).

**Postavené hlavne pre Česko, Slovensko a Nemecko v beta verzii:** ukážka a prvé pripravené pravidlá prevencie sú
české; Slovensko a Nemecko majú vlastné pravidlá prevencie a tiesňové čísla v beta verzii a rozhranie aplikácie je aj
slovensky, anglicky a nemecky (beta). Claude hovorí vaším jazykom a vie dohľadať pravidlá inej krajiny, počítajte však
s viacerými ručnými krokmi.

## Ako to vyzerá

Na snímkach je **české rozhranie** s **vymyslenou ukážkovou osobou**; po slovensky vyzerá aplikácia rovnako, len so
slovenskými textami.

| | |
|---|---|
| ![Laboratórne výsledky s grafmi a normami](docs/img/laborator.png) | ![Stránka Diagnózy s 3D mapou tela (záznamy autora)](docs/img/mapa.png) |
| **Laboratórium** – grafy za zvolené obdobie, normy a či je zmena pravdepodobne skutočná, alebo len bežné kolísanie | **Mapa tela v 3D** – kam v tele vaše záznamy patria; vidieť sú len orgány so záznamom |
| ![Simulácia Srdce a cievy](docs/img/simulace.png) | ![List na návštevu lekára](docs/img/navsteva.png) |
| **Simulácie „čo keby“** – odhad publikovaného modelu, aké riziko infarktu a mozgovej príhody za 10 rokov majú ľudia s hodnotami ako vy a čo ho zníži | **Na návštevu lekára** – otázky, ťažkosti, lieky a výsledky na jednom liste na tlač |
| <img src="docs/img/hra.png" width="280" alt="Hra o zdraví v telefóne (české rozhranie)"> | <img src="docs/img/telefon.png" width="280" alt="Prehľad v telefóne"> |
| **Hry o zdraví** – hrou o zdravotných tvrdeniach, na počítači aj v telefóne; po slovensky je kvíz a „Pravda, alebo lož?“ (zobrazená hra s českými porciami jedál sa po slovensky neponúka) | **V telefóne** – rovnaká aplikácia, len na prezeranie |

![Z výskumu: zdravotné tvrdenie overené proti štúdiám](docs/img/myty.png)
**Z výskumu** – nové štúdie k vašim témam a tvrdenia z podcastov alebo videí overené proti štúdiám: čo hovoria štúdie, kto to tvrdí a či má na veci doložený finančný záujem, s otvorenými zdrojmi. Vyhľadávanie a filtre podľa druhu a témy.

![Chat s Claudom v aplikácii na počítači](docs/img/chat.png)
**Opýtajte sa Clauda priamo v aplikácii** – keď aplikácia beží na vašom počítači (z Claude Code alebo dvojklikom na `Evido.bat` / `Evido.command`), okno chatu odpovedá z vašich záznamov, vie zapísať nové údaje a ponúka klikacie nápovedy. Vo verzii v mobile nie je.

![Kroky, spánok a pokojový tep z iPhonu a hodiniek ako mesačné grafy](docs/img/hodinky.png)
**Hodinky a telefón** – v aplikácii Zdravie v iPhone exportujte dáta a ZIP dajte Claudovi: kroky, spánok, pokojový tep, variabilita tepu a VO2max ako priemery za 30 dní a mesačné grafy za posledný rok. Číta sa vo vašom počítači a ukladajú sa len denné súhrny. (Vymyslené dáta, české rozhranie.)

![Kontrola začiernenej kópie lekárskej správy, kým ju Claude uvidí](docs/img/kontrola.png)
**Nahrajte správu, najprv ju skontrolujte** – fotku alebo PDF pretiahnite do chatu: osobné údaje sa začiernia na vašom počítači, vy prejdete každú stranu (a môžete ručne dočierniť) a až potom kópiu číta Claude. Originál zostáva vo vašom priečinku; stránka správy potom ukazuje kópiu a originál je o jedno kliknutie ďalej. (Vymyslená správa, české rozhranie.)


Ukážková osoba je vymyslená (testovacie dáta v `.claude/skills/evido/tests/ukazka/`). Jedinou výnimkou je **stránka
Diagnózy s 3D mapou tela**: pochádza z vlastných záznamov autora, so súhlasom autora (len miesta na tele a počty – bez
názvov diagnóz a dát).

## Čo potrebujete
- Počítač s Windows, macOS alebo Linuxom a **Python 3.10 alebo novší**. Vyskúšané na Windows 11; macOS a Linux by mali
  fungovať – spätná väzba je vítaná.
- Platené predplatné [Claude](https://claude.com/pricing), ktoré zahŕňa Claude Code (asistenta, s ktorým sa budete
  rozprávať) – **stačí Claude Pro**. Bezplatný tarif Claude Code nezahŕňa; namiesto predplatného sa dá platiť podľa spotreby
  cez účet Claude Console (API) (overené v decembri 2026, aktuálne ceny na odkaze).
- Asi 20 minút na inštaláciu. Programovať nemusíte – všetko sa ovláda písaním bežných viet. Inštalácia programov vám
  nie je príjemná? Inštaláciu vám môže urobiť niekto skúsenejší (asi 20 minút), potom už len píšete.
- Len pre voliteľný prístup z mobilu: bezplatný účet Cloudflare a Node.js (Claude vás prevedie, pozri nižšie).

**Koľko to minie z predplatného (namerané v decembri 2026, Claude Opus 5.5):** rýchly štart – od „Začnime“ cez jazyk,
súhlas, cieľ a päť otázok po prvé vyhodnotenie a aplikáciu – zabral 7 správ a asi 45 volaní modelu. To je zhruba
**4,7 milióna vstupných tokenov (asi 98 % znovu načítaných z vyrovnávacej pamäte, čo je lacné) a 26 tisíc výstupných**,
teda asi **2,3 USD v cenách API**. S predplatným Pro alebo Max sa to len započíta do limitov a pohodlne sa to zmestí do
jednej relácie. Bežné otázky potom stoja oveľa menej: prvá správa konverzácie načíta asi 25–30 tisíc tokenov a samotné
zostavenie aplikácie nestojí skoro nič, pretože beží v Pythone vo vašom počítači. Viac minie prečítanie dlhej lekárskej
správy alebo celý vstupný rozhovor.

**Cudzie slová, každé jednou vetou:** *Python* je bezplatný program, v ktorom bežia pomocné nástroje Evida. *VS Code*
je bezplatný editor, v ktorom si s Claudom píšete. *Claude Code* je verzia Clauda, ktorá vie pracovať so súbormi vo
vašom počítači. *GitHub* je web, kde je Evido zverejnené. *ZIP* je jeden zabalený súbor, v ktorom je celý priečinok.
*Príkaz* je pokyn, ktorý Claude spustí vo vašom počítači (nástroje Evida sú povolené vopred, ostatné povoľujete vy).

## Inštalácia krok za krokom
1. **Python 3.10 alebo novší** (pomocné nástroje): stiahnite ho z [python.org](https://www.python.org/downloads/)
   a nainštalujte. Na Windows pri inštalácii **zaškrtnite „Add python.exe to PATH“** (keď príkaz `python` otvorí
   Microsoft Store, vypnite v nastaveniach Windows „Aliasy spúšťania aplikácií“ pri Pythone). Na macOS a Linuxe sa
   príkaz zvyčajne volá `python3` – Claude to vie. Na macOS nainštalujte Python z python.org, aj keď systém ponúka
   vlastný; overíte to v aplikácii Terminál príkazom `python3 --version` (malo by sa objaviť 3.10 alebo vyššie).
2. **VS Code** (program, v ktorom sa s Claudom rozprávate): stiahnite z
   [code.visualstudio.com](https://code.visualstudio.com/) a nainštalujte.
3. **Rozšírenie Claude Code:** vo VS Code vľavo kliknite na ikonu Rozšírenia (štyri štvorčeky), vyhľadajte
   „Claude Code“, kliknite na Inštalovať a prihláste sa svojím účtom Claude. *Malo by sa objaviť: ikona Claude vo
   VS Code a po prihlásení okno na písanie.*
4. **Evido:** na stránke projektu na GitHube (https://github.com/MiroTheNut/evido-health-skill) kliknite na zelené
   tlačidlo **Code → Download ZIP**. ZIP rozbaľte do priečinka, ktorý nebudete mazať (napr. Dokumenty\Evido).
5. Vo VS Code **Súbor → Otvoriť priečinok…** a vyberte rozbalený priečinok. Keď sa VS Code opýta, či priečinku
   dôverujete, potvrďte.
6. Otvorte panel Claude (ikona Claude vpravo hore alebo v ľavom paneli) a napíšte:
   **„Nainštaluj knižnice pre Evido“**. Claude to urobí za vás (na povolenie príkazov odpovedajte „Áno“).
   *Malo by sa objaviť: Claude ohlási, že knižnice sú nainštalované.*
7. Napíšte **„Začnime“** (alebo „let's start“). *Malo by sa objaviť: Claude založí priečinok `personal-data/`
   a opýta sa, akým jazykom chcete hovoriť.*

Radšej terminál? Claude Code funguje aj ako program v príkazovom riadku (CLI): otvorte terminál v priečinku Evida,
spustite `claude` a píšte rovnaké vety.

**Bez VS Code – len aplikácia s chatom:** nainštalujte Python (krok 1) a Claude Code ako program
v príkazovom riadku ([claude.com/claude-code](https://claude.com/claude-code)), raz sa prihláste príkazom `claude`
v termináli a potom v priečinku Evida dvakrát kliknite na **`Evido.bat`** (Windows) alebo **`Evido.command`** (macOS;
na Linuxe `./Evido.command`). Ponúkne inštaláciu knižníc, založí priečinok `personal-data/`, postaví vašu aplikáciu
a otvorí ju v prehliadači – tam kliknite na „Chat“ a chat vás prevedie úvodným rozhovorom. Čierne okno nechajte počas práce
otvorené. Chat zvládne základné veci – otázky, vysvetlenia, zápis do dát, spracovanie správy. Nastavenie
začierňovania mena, kópie do mobilu alebo zálohy sa robí ďalej v Claude Code.

**Povolenie príkazov:** nástroje Evida (`python -I -X utf8 .claude/skills/evido/tools/…`) sú povolené vopred v súbore
projektu `.claude/settings.json`, takže ich Claude spúšťa bez pýtania. Pri ostatných príkazoch sa pýta. Keď vám príkaz
nič nehovorí, niečo maže alebo posiela dáta na internet, odpovedzte „Nie“ a opýtajte sa Clauda, čo robí.
**Jednoduché pravidlo: ak si nie ste istí, opýtajte sa „čo ten príkaz robí?“ a až potom povoľte.**

## Ako to prebieha
- **Začiatok (10 minút):** Claude sa opýta na jazyk a krajinu, vysvetlí, ako zaobchádza s dátami, a opýta sa, **čo
  chcete riešiť** – prevenciu, váhu, kondíciu, lieky a doplnky, konkrétnu ťažkosť, alebo chorobu, s ktorou sa liečite.
  Po piatich otázkach dostanete prvú radu a vašu aplikáciu.
- **Potom postupne:** doplníte správy, výsledky a lieky (stačia fotky alebo PDF) a Claude sa dopýta na zvyšok. Nič nie
  je povinné, každú otázku môžete preskočiť.
- **Aplikáciu** otvoríte vetou „Otvor webovú aplikáciu“. Beží len vo vašom počítači.
- **Mobil (skúšobný):** napíšte „chcem to v mobile“ a Claude vás krok za krokom prevedie. Kópia aplikácie **aj
  s vašimi dátami** sa potom nahrá do **vášho vlastného účtu Cloudflare**, chránená prihlásením Cloudflare Access (váš
  e-mail a jednorazový kód), prihlásiť sa môžete len vy. Odporúčame kópiu zašifrovať vlastným heslom – Cloudflare potom
  uchováva len nečitateľné dáta. V telefóne potom prejdete dva kroky: prihlásenie Cloudflare (e-mail a kód) overí, že
  ste to vy, a vaše heslo odomkne dáta – zadáte ho len raz na zariadení. Prečo oboje: prihlásenie nepustí dnu cudzích,
  ale bez vášho hesla by kópiu mohol prečítať sám Cloudflare. Ak chcete mať všetko len v počítači, mobil vynechajte.
- **Písať Claudovi z mobilu (Remote Control):** aplikácia v mobile vyššie je na prezeranie. Ak chcete z telefónu
  s Evidom *hovoriť* – pridať správu, na niečo sa opýtať –, spustite v termináli v priečinku Evido
  `claude remote-control`, nechajte ho bežať a reláciu otvorte v aplikácii Claude v mobile. Všetko ďalej beží na vašom
  počítači (musí zostať zapnutý) a nič sa nenahráva do Cloudflare. Potrebujete Claude Code v termináli a tarif Pro
  alebo vyšší; pozri [dokumentáciu Remote Control](https://code.claude.com/docs/en/remote-control.md). V telefóne
  zatiaľ neotestované – budeme radi za spätnú väzbu.
- **Radšej aplikáciu než VS Code?** Aplikácia Claude pre Windows a macOS má záložku **Code**, ktorá pracuje s miestnym
  priečinkom: otvorte v nej priečinok Evido a píšte rovnaké vety
  ([dokumentácia](https://code.claude.com/docs/en/desktop.md)).
- **Evido ako Projekt v aplikácii Claude (len na čítanie, bez počítača):** napíšte „chcem Evido v aplikácii Claude“.
  Claude pripraví dva súbory, ktoré si sami nahráte: skill (bez osobných údajov) a odtlačok vašich dát, k tomu pokyny
  pre Projekt v aplikácii Claude (web, mobil, desktop). Tam sa môžete pýtať a posielať videá či články na overenie aj
  pri vypnutom počítači, ale nič sa neukladá: čo treba zapísať, Claude zhrnie a vy to doma vložíte do Claude Code.
  Nahraním odtlačku sa vaše zdravotné údaje uložia do vášho účtu Claude – je to vaša voľba; lepší je súkromný účet než
  pracovný. V claude.ai musia byť zapnuté skilly a spúšťanie kódu.
- **Chat v aplikácii na počítači:** keď web beží z Claude Code na vašom počítači, je vpravo dole tlačidlo
  **Chat** a s Evidom môžete písať priamo na stránke (prototyp; vo verzii v mobile nie je). Keďže sa na povolenie nikdy
  nepýta, smie čítať len váš osobný priečinok a skill a sťahovať stránky len z overených zdravotných zdrojov (PubMed,
  WHO, NICE, ŠÚKL a podobne); iný odkaz, napríklad článok na overenie, dajte Claudovi v Claude Code.

### Čo môžete Claudovi napísať

| Situácia | Napíšte |
|---|---|
| Boli ste u lekára | „Bol som u lekára, tu je správa“ + fotka alebo PDF |
| Prišli výsledky krvi | „Tu sú výsledky“ + fotka |
| Niečo vás trápi | „Páli ma záha“, „bolí ma chrbát už týždeň“ |
| Odmerali ste sa | „Tlak 128/82, váha 72 kg“ |
| Nový liek alebo doplnok | „Začal som brať…“ + fotka škatuľky |
| Idete k lekárovi | „Priprav mi list na návštevu“ |
| Evido bez počítača | „Chcem Evido v aplikácii Claude“ |
| Prevencia | „Ako som na tom s prevenciou?“ |
| Jedlo, chudnutie | „Chcem schudnúť“, „koľko mám jesť?“ |

## Čo vie
- **Prehľad:** ako na tom ste na prvý pohľad, rámček „Pozor – preberte s lekárom“ (napr. riziková kombinácia liekov,
  veľmi neobvyklý výsledok alebo ťažkosť, ktorá trvá príliš dlho), najbližšie úlohy a 3D mapa vášho tela.
- **Správy a výsledky:** prepis a vysvetlenie správ (aj z fotiek), laboratórne výsledky s grafmi za zvolené obdobie
  a zhrnutím jednou vetou, upozornenie na veľmi neobvyklé hodnoty. Domáce močové prúžky (URS-14 a pod.): výsledok
  zadáte, alebo ho nechajte prečítať z fotky vedľa farebnej stupnice, aj v okne chatu (skúšobne).
- **Lieky a doplnky:** rozvrh užívania, súčet dávok voči bezpečným hraniciam, známe interakcie dohľadané v overených
  zdrojoch pri pridaní lieku alebo na požiadanie (napr. liek na riedenie krvi s ginkgom alebo ibuprofénom) – lekárnika
  to nenahrádza.
- **Očkovanie a prevencia:** čo vám hradí poisťovňa a kedy – čo máte hotové, čo urobiť teraz, čo príde do piatich
  rokov a neskôr podľa veku, k tomu samovyšetrenie; plán a kalendár. Pre Slovensko má Evido pripravené pravidlá
  preventívnych prehliadok a skríningov (beta) podľa slovenských predpisov. Vlastné pripravené pravidlá má aj Česko
  a Nemecko (beta); v iných krajinách Claude pravidlá dohľadá.
- **Ťažkosti:** krátke zhrnutie a vývoj, varovné príznaky, na ktoré treba dať pozor (vždy s radou ísť k lekárovi), čo
  skúsiť doma podľa odporúčaných postupov, otázky pre lekára a upozornenie „čas ísť k lekárovi“, keď ťažkosť trvá
  dlhšie, než by mala.
- **Lekár:** karta pacienta pre záchranárov a nového lekára, list na návštevu na vytlačenie.
- **Dáta z hodiniek a telefónu (Zdravie v iPhone):** v aplikácii Zdravie exportujte všetky dáta a ZIP dajte
  Claudovi – kroky, spánok, pokojový tep, variabilita tepu a VO2max sa objavia ako mesačné grafy v Životnom štýle.
  Číta sa vo vašom počítači a uložia sa len denné súhrny (trasy GPS ani EKG sa nečítajú). Android zatiaľ nie.
- **Vyhľadávanie** vo všetkých vašich záznamoch, nájdené slová sú zvýraznené.
- **Bonus:** zásady stravy a koľko jesť, simulácie „čo keby“, hry o zdraví (po slovensky kvíz a „Pravda, alebo lož?“),
  Z výskumu (nové štúdie a tvrdenia overené proti štúdiám).

## Kde sú vaše dáta a kto ich číta
- **Zdravotné údaje sú veľmi osobná vec.** Patria k tomu najcitlivejšiemu, čo o sebe máte – čo z nich Claudovi
  zveríte, je vaše rozhodnutie a vaše riziko. Skôr než začnete, prečítajte si celý tento oddiel.
- **Úprimne hneď na začiatku:** súbory sú u vás, ale čo Claude číta (správy, výsledky, váš rozhovor), odchádza na
  spracovanie na servery firmy Anthropic v USA. Úplné súkromie to teda nie je – rozhodnite sa podľa toho (podrobnosti
  nižšie).
- Všetko osobné je v priečinku `personal-data/` vo vašom počítači. Do projektu na GitHube sa **nikdy neodošle**.
  Evido nemá **žiadny server ani databázu používateľov** – autor vaše dáta nikdy nevidí, takže nie je čo uniknúť
  centrálne. Chráni ich váš počítač: heslo na prihlásenie a zapnuté šifrovanie disku (BitLocker vo Windows, FileVault
  na Macu); Claude vám to pripomenie.
- Čo Claude číta, spracúva firma Anthropic (rovnako ako pri každej AI v cloude). Skill to na začiatku vysvetlí a opýta
  sa na súhlas. Či sa vaše rozhovory smú použiť na tréning modelov Anthropic, rozhodujete vy: skontrolujte nastavenie
  „Model Improvement“ v nastaveniach súkromia Claude
  ([ako to funguje](https://privacy.claude.com/en/articles/10023580-is-my-data-used-for-model-training)).
  Anthropic spracúva dáta mimo EÚ (prevažne v USA) podľa svojich podmienok – skôr než sa rozhodnete, prečítajte si ich,
  hlavne pri zdravotných dátach. Pri pracovnom účte tieto nastavenia riadi správca organizácie; na zdravotné dáta je
  lepší súkromný účet.
- **Chcete, aby Claude videl menej?** Správy si pred vložením anonymizujte: začiernite alebo orežte meno, rodné číslo,
  adresu, číslo poistenca a pečiatku lekára (na papieri fixkou pred skenovaním, v PDF alebo fotke v ľubovoľnom
  editore). Evido funguje rovnako aj bez nich. Samotný zdravotný obsah (diagnózy, výsledky, lieky) však prečítať musí,
  inak nie je čo vyhodnotiť. **Začiernenie však nie je anonymita:** Anthropic vie, z ktorého účtu správy prišli, a
  kombinácia diagnóz, liekov a dátumov vyšetrení môže človeka prezradiť aj bez mena. Začiernenie len uberie údaje navyše.
  **PDF s textom sa začierni samo:** skôr než ho Claude prečíta, `pdf_text.py` vo vašom počítači zakryje rodné číslo,
  číslo poistenca, telefón, e-mail, číslo účtu (IBAN) a adresu – a po jednorazovom nastavení, ktoré spustíte sami
  v termináli (`zacernit.py nastavit`, ukladajú sa len solené odtlačky), aj vaše meno a bydlisko. **Fotky a skeny**
  sa dajú začierniť tiež, keď si nainštalujete bezplatný lokálny program na čítanie textu Tesseract: uložte ich do
  priečinka `dokumenty/` namiesto vloženia do chatu a Claude z nich urobí kópiu s čiernymi obdĺžnikmi. Tú si skôr, než
  ju Claude prečíta, sami skontrolujte – čítanie textu môže prehliadnuť pečiatku, rukou písaný alebo zle čitateľný riadok.
- Keď zapnete mobil, kópia aplikácie s vašimi dátami je vo vašom účte Cloudflare (pozri vyššie). Prihlásenie a zámok
  odtlačkom prsta riadia, **kto sa dovnútra dostane**. **Zapnite šifrovanie vlastným heslom** (Claude ho ponúkne,
  heslo zadávate sami v termináli) a kópia sa pred nahraním zašifruje – Cloudflare potom uchováva len nečitateľné dáta
  a telefón ich rozšifruje, keď raz zadáte heslo. Bez neho kópia zašifrovaná vaším heslom nie je.
- **Citlivé záznamy zostanú v počítači:** diagnóza, správa alebo záznam rodinnej anamnézy, ktoré označíte ako citlivé
  (napr. psychiatria alebo genetika – Claude sa opýta), sa do kópie v mobile ani na kartu pacienta nedostanú. Claude
  ich číta ďalej.
- Rodné číslo, číslo poistenca ani heslá sa neukladajú.
- **Záloha:** Claude s vami na začiatku dohodne zálohu (synchronizácia priečinka cez Google Drive / OneDrive, alebo
  šifrovaný archív). Bez zálohy o dáta pri strate počítača prídete.

## Aktualizácia a zmazanie
- **Evido samo stráži aktualizácie:** na začiatku konverzácie, najviac raz za týždeň, sa opýta GitHubu na číslo
  poslednej verzie. Nič o vás sa neposiela – GitHub vidí len vašu internetovú adresu. Ak je novšia verzia, Claude vám
  to povie a ponúkne aktualizáciu. Nechcete? Povedzte Claudovi „nestráž aktualizácie“.
- **Nová verzia:** vaše dáta sú len v `personal-data/`. Stiahnite nový ZIP, rozbaľte ho do **nového** priečinka, potom
  doň **presuňte** priečinok `personal-data/` zo starého priečinka a nový priečinok otvorte vo VS Code. Starý priečinok
  si nechajte, kým neoveríte, že všetko funguje. (S gitom: `git pull` – vaše dáta v repozitári nie sú a zostanú bez
  zmeny.) Čo je nové, je v [prehľade zmien](.claude/skills/evido/CHANGELOG.md) (v angličtine).
- **Zmazať všetko:** zmažte priečinok Evida (aj s `personal-data/`), jeho zálohu a – ak ste nastavili mobil – projekt
  vo vašom účte Cloudflare.

## Jazyky a krajiny
- Claude s vami hovorí a píše vaším jazykom. Čo spíše (odporúčania, prepisy, zásady stravy), zostáva v tomto jazyku –
  nič sa automaticky neprekladá.
- Rozhranie aplikácie je **česky**, **slovensky**, **anglicky** a **nemecky** (slovenčina, angličtina a nemčina
  v beta verzii – preložené s pomocou AI, zatiaľ bez kontroly rodenými hovoriacimi). Podtitul loga („Moje zdravie“) sa
  riadi vaším jazykom. Pre iný jazyk Claude ponúkne preložiť rozhranie doň (po aktualizáciách skillu môže byť potrebné
  preklad doplniť).
- **Krajiny:** pripravené pravidlá prevencie, tiesňové čísla a jednotky sú pre **Česko** a v beta verzii pre
  **Slovensko** a **Nemecko**. Pre iné krajiny Claude miestne pravidlá dohľadá.
- Vlastné pokyny skillu sú po česky; Claude sa nimi riadi v akomkoľvek jazyku.

## Časté otázky
- **Koľko to stojí?** Evido je zadarmo. Platíte len Claude: tarif Pro alebo vyšší, alebo kredit API podľa spotreby – bezplatný tarif
  Claude Code nezahŕňa.
- **Môže sa pomýliť?** Áno. Claude môže zle prečítať správu alebo prehliadnuť interakciu a odporúčania sa menia. Preto
  má každá rada zdroj, domnienky sú označené ako „Úvaha AI“ a na liekoch sa nič nemení bez lekára. Dôležité veci si
  vždy overte u lekára alebo lekárnika.
- **Čo keď prestanem?** Dáta zostanú vo vašom priečinku ako bežné súbory (JSON, PDF). Aplikácia funguje aj bez Clauda,
  len sa už nebude aktualizovať.
- **Funguje to na Slovensku?** Áno, v beta verzii: rozhranie po slovensky, slovenské pravidlá preventívnych prehliadok
  a skríningov a slovenské tiesňové čísla. Ukážkové dáta sú české a slovenský obsah zatiaľ neskontroloval lekár – výsledky
  si overte u lekára. Hra *Víc, nebo míň?* pracuje s českými jedlami a porciami, preto sa po slovensky neponúka; otázky
  kvízu o českých pravidlách sa ukazujú len používateľom v Česku. V iných krajinách musí Claude pravidlá vašej krajiny
  dohľadať a odhady rizika srdca priradiť k rizikovej skupine vašej krajiny; počítajte s viacerými ručnými krokmi.

## Spätná väzba
Našli ste chybu alebo máte nápad? Povedzte Claudovi „priprav report pre autora Evida“. Spíše krátke hlásenie bez vašich
osobných údajov, ukáže vám ho a uloží do súboru. Odošlete ho sami cez
[formulár na GitHube](https://github.com/MiroTheNut/evido-health-skill/issues/new/choose) (hlásenia sú verejné,
formulár preto chce potvrdiť, že v nich nie sú osobné ani zdravotné údaje). Rovnaký návod je aj v aplikácii: päta
stránky → „Nahlásiť chybu“. Ak prikladáte snímky obrazovky, najprv orežte alebo zakryte všetko osobné. Claude sám nič
neodosiela. Bezpečnostná chyba alebo omylom zverejnené osobné údaje: pozri [SECURITY.md](SECURITY.md) (v angličtine).

## Odborná revízia – hľadám lekára
Ste lekár alebo lekárka, lekárnik, sestra či iný zdravotník? Technická stránka Evida je otestovaná, zdravotný obsah –
bezpečnostné pravidlá, pravidlá prevencie pre Slovensko a Česko, výpočty rizík, hra o mýtoch – by však mal prejsť
rukami niekoho z odboru, nie zostať na AI. Pomôže aj jedna oblasť alebo jediné pravidlo, nič inštalovať nemusíte:
**[čo prejsť a ako dať vedieť](docs/medical-review.md)** (v angličtine; po česky
[medical-review.cs.md](docs/medical-review.cs.md)).

## Pre pokročilých
- **OpenAI Codex alebo Google Antigravity namiesto Claude Code:** oba čítajú `AGENTS.md` a skill v `.agents/skills/`
  a chat v lokálnom webe ich použije, keď Claude Code nemáte. Zámky súkromia sú tam slabšie: Codex stráži len zakázané
  príkazy (`.codex/rules/`, keď projekt označíte ako dôveryhodný), Antigravity len pravidlá, ktoré si raz zapíšete
  príkazom `python -I -X utf8 .claude/skills/evido/tools/agenti.py antigravity --zapsat`, a čítanie priečinka nezakáže
  ani jeden. Text ide k OpenAI alebo Googlu namiesto Anthropic. Podrobnosti: `.claude/skills/evido/reference/instalace.md`.
- Klonovanie namiesto ZIP: `git clone https://github.com/MiroTheNut/evido-health-skill.git`
- Knižnice ručne: `pip install -r .claude/skills/evido/requirements.txt` (nástrahy na Windows:
  `.claude/skills/evido/reference/instalace.md`, po česky).
- História zmien dát: urobte z `personal-data/` vlastné súkromné git repo (`git init` vnútri); skill potom dáta po
  každom kroku uloží tam.
- Štruktúra:

  ```text
  .claude/skills/evido/   skill: SKILL.md, návody (reference/), nástroje (tools/), šablóna (template/), testovací používatelia (tests/)
  .claude/skills/evido/zeme/SK/   pravidlá prevencie a zdroje pre Slovensko (beta)
  docs/img/               snímky do tohto README (vymyslená ukážková osoba; mapa tela zo záznamov autora)
  personal-data/          vaše osobné dáta – vytvorí sa pri „Začnime“, do gitu nejde
  ```

## Zodpovednosť
Evido sa poskytuje „tak, ako je“, bez akejkoľvek záruky (pozri licenciu MIT v [LICENSE](LICENSE)). Pracuje s modelom
umelej inteligencie (Claude), ktorého výstupy môžu byť chybné alebo neúplné. Autor neručí za to, čo umelá inteligencia
navrhne, za rozhodnutia urobené na tomto základe ani za to, ako ostatní tento softvér používajú, upravujú alebo šíria.
Evido používate na vlastnú zodpovednosť; čokoľvek dôležité pre zdravie si overte u lekára, lekárnika alebo iného
zdravotníka. Na vlastné riziko tiež rozhodujete, aké zdravotné údaje zveríte Claudovi (Anthropic) a prípadne
Cloudflare – autor k vašim dátam nemá prístup, a nemôže ich preto ani chrániť, ani zmazať.

Záväzné je anglické znenie tohto README ([README.md](README.md)).

## Licencia
MIT – pozri [LICENSE](LICENSE). Písma, ikony, 3D model tela, three.js a údaje o potravinách majú vlastné licencie – pozri
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). Pri šírení upravených verzií zachovajte uvedenie autora a odkaz na
tento repozitár (päta aplikácie ho obsahuje).

Dotazník WHO-5 (Index well-being) je © Svetová zdravotnícka organizácia, licencia
[CC BY-NC-SA 3.0 IGO](https://creativecommons.org/licenses/by-nc-sa/3.0/igo/) – len nekomerčne; licencia MIT sa naň
nevzťahuje.
