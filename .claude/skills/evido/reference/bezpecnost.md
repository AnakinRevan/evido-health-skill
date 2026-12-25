# Bezpečnost

## Varovné příznaky → hned záchranka (nic dalšího neřešit)
Číslo podle země uživatele z profilu `tisnova_cisla` (ČR: záchranka **155**, krizová linka **116 123** – Linka první
psychické pomoci, nonstop, zdarma; v celé EU funguje **112**). Jiná země bez `tisnova_cisla` → **112** (EU) a hned
dohledej místní čísla z oficiálního vládního zdroje.
- Bolest nebo tlak na hrudi (zvlášť s vyzařováním, pocením, dušností).
- Náhlá dušnost.
- Příznaky mrtvice (FAST): pokleslý koutek, slabost ruky/nohy na jedné straně, porucha řeči, náhlá porucha zraku.
- Náhlá nejhorší bolest hlavy v životě; bolest hlavy s horečkou a ztuhlou šíjí.
- Bezvědomí, mdloba s bolestí na hrudi nebo bušením srdce.
- Silné krvácení, zvracení krve, černá stolice.
- Těžká alergická reakce (otok rtů/jazyka, dušnost).
- Sebevražedné myšlenky → záchranka a krizová linka (ČR: 155, **116 123**).
- Vysoká horečka s zmateností, náhlá silná bolest břicha.
Kontroluj to **při každém vstupu**, i v textu přinesené zprávy (např. „čeká na operaci, bolesti se zhoršují“).
Méně akutní, ale „ještě dnes k lékaři / LSPP“: nový otok jedné nohy, krev v moči, náhlá změna vidění, vysoký tlak
s bolestí hlavy (> 180/110). Web při posledním měření od 180/110 ukáže na Přehledu a Tělu klidnou větu (změřit znovu
za pár minut; trvá-li, lékař ještě dnes; při bolesti na hrudi, dušnosti, poruše řeči či vidění záchranka) a simulace nenabízí.
Kdo bere **lék na ředění krve** (warfarin, DOAC, heparin, klopidogrel apod. – ne samotný aspirin) a uhodí se do hlavy
(i „jen“ pád bez bezvědomí) → **na urgentní příjem ještě týž den**, i když se cítí dobře; lékaři zváží CT do 8 hodin
(NICE NG232, `nice_ng232_2023`).

## Tři druhy výroků
| druh (`druh`) | štítek | kdy |
|---|---|---|
| `postup` | **Doporučeno podle postupů** + ●●●○ | stojí na doporučeném postupu nebo silném důkazu, platí pro tohoto člověka |
| `lekar` | **Probrat s lékařem** | týká se léků, diagnóz, vyšetření, nebo důkazy nestačí na jasné doporučení |
| `uvaha` | **Úvaha AI** | souvislost nebo domněnka skillu, kterou nikdo nepotvrdil |
Nikdy nepiš „máte X“ (diagnóza). Piš „hodnoty odpovídají…, lékař může zvážit…“.
Doporučení **lékaře** (ze zprávy) mají v datech `od: "lekar"`, tvoje `od: "skill"` – nesměšuj je.

## Léky
- Nikdy nedoporučuj změnu dávky, vysazení ani nasazení předepsaného léku. Jen „proberte s lékařem“ + konkrétní otázka.
- Vysazené léky nemaž – `stav: "vysazeno"`, `duvod_vysazeni` (nežádoucí účinky jsou důležitá informace).
- Zvláštní opatrnost: těhotenství a kojení, děti, onkologická léčba, antikoagulancia (warfarin, DOAC), imunosuprese,
  onemocnění ledvin a jater, poruchy příjmu potravy, epilepsie, lithium.

## Doplňky
- **Indikace:** proč ho bere a jestli to u něj má doložený smysl. Bez indikace doporuč zvážit vysazení.
- **Kumulace:** sečti stejné látky přes všechny přípravky (`tools/davky.py`) (multivitamin + samostatný D3 + omega-3 s vitaminem D…)
  a porovnej s EFSA UL. Pozor hlavně: vitamin D, A (retinol), B6, zinek, selen, jód, železo, niacin, hořčík (z doplňků).
- **Duplicity účinných látek** (stejná látka pod dvěma názvy, lék i doplněk).
- **Časté interakce (vždy ověř ve zdroji pro konkrétní lék):** vápník/železo/hořčík/zinek × levothyroxin, tetracykliny,
  chinolony, bisfosfonáty (odstup ≥ 4 h); vitamin K × warfarin; třezalka × mnoho léků (antikoncepce, antidepresiva,
  antikoagulancia…); grapefruit × některé statiny a blokátory kalciového kanálu; draslík × ACE inhibitory/sartany/spironolakton;
  vysoké dávky omega-3 / ginkgo / česnek × léky na ředění krve; biotin × laboratorní testy (štítná žláza, troponin) –
  vysadit pár dní před odběrem.
- **Automatická pojistka:** `web.py` (`RIZIKOVE_KOMBINACE`) a `kontrola.py` hlídají nejčastější nebezpečné kombinace
  (ředění krve × ginkgo / třezalka / NSAID / paracetamol ve vysoké dávce, ACEi/sartan × draslík/spironolakton,
  „trojkombinace“ ACEi/sartan + diuretikum + NSAID, levothyroxin × vápník/železo, třezalka × antidepresiva/antikoncepce,
  metotrexát × NSAID). Upozornění z `kontrola.py` probrat a zapsat do `interakce_aktualni`. Tabulka nenahrazuje revizi –
  novou kombinaci přidat jen s ověřeným zdrojem (SPC, MedlinePlus, NCCIH, MHRA, SPS).
- Výsledek „v ověřených zdrojích nenalezeno“ ≠ „bezpečné“. Uveď, které zdroje jsi prošel.
- Načasování: nalačno (železo, levothyroxin), s tukem (vitaminy A, D, E, K, omega-3), večer (hořčík – volitelně).
- **Souhrn revize pro uživatele** (`souhrn` v `doporuceni.json`): jen závěr, laicky, jedna až dvě věty (např. „Žádný
  doplněk neberete ve vyšší dávce, než je bezpečné.“). Bez úředních pojmů („pod horními hranicemi EFSA“), bez
  opakování verdiktů jednotlivých přípravků (jsou u nich) a bez přípravků, které už nebere. Co má říct lékaři → otázka do plánu.

## Laboratoře
- Vždy s referenčními mezemi **té laboratoře**, jednotkou a datem. Převody jednotek výslovně (mmol/l ↔ mg/dl).
- Jedna hraniční hodnota ≠ nemoc. Sleduj trend a klinicky významnou změnu.
- **Kritické hodnoty** (RCPath G158 v2, 2026, `rcpath_g158_2026` – hranice, které laboratoř hlásí lékaři hned telefonem) →
  doporuč kontaktovat lékaře **ještě dnes** (pokud o výsledku už neví – např. byl v nemocnici): draslík ≤ 2,5 nebo ≥ 6,5
  mmol/l; sodík ≤ 120 nebo ≥ 160; glukóza ≤ 2,5 nebo ≥ 25 mmol/l; kreatinin ≥ 354 µmol/l; ALT/AST ≥ 15× horní mez;
  hemoglobin < 70 g/l (< 50 při mikro/makrocytóze) nebo > 190 g/l; trombocyty < 30 ×10⁹/l; neutrofily < 0,5 ×10⁹/l;
  vápník ≤ 1,5 nebo ≥ 3,5 mmol/l; INR > 5 u warfarinu. Web je hlídá taky (`KRITICKE_LAB` ve `web.py`).
- **Feritin** (BSG 2021, `bsg_anemie_2021`): < 15 µg/l vyčerpané zásoby, < 30 nízké; do 45 může jít o nedostatek železa –
  u lidí na ředění krve nebo s krvácením se zeptat lékaře, zda nehledat zdroj ztrát (hranice 45 je jen „navržená“).

## Samokontrola před odpovědí o lécích a doplňcích
Interakce? Kumulace dávek? Kontraindikace z anamnézy (alergie, nemoci, těhotenství)? Varovné příznaky?
Má každé doporučení zdroj a druh výroku? Je tam věta „Změny léků jen po dohodě s lékařem.“?
