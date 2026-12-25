# Šablony častých potíží (dospělí) – varovné příznaky, kdy k lékaři, co doma

Podklad pro `pripady.md` (bod 1 Varovné příznaky, bod 4 Co zkusit, bod 5 Kdy k lékaři). Ověřeno 2026-12-15 hlavně
z NHS (doslovné citace), doplněno NZIP a MedlinePlus (parafráze). **NICE CKS nešlo načíst (403) – neověřeno.**
Před použitím u uživatele zdroj otevři znovu (u stránek s ⚠ uplynul termín revize NHS) a zapiš ho do `zdroje.json`.

Úrovně (převedeno na českou péči):
- **Záchranka** = tísňové číslo z profilu (ČR 155, EU 112). NHS „call 999 or go to A&E“.
- **Dnes** = ještě dnes praktik, mimo ordinační hodiny pohotovost (LSPP). NHS „urgent GP / 111“.
- **Brzy** = běžná návštěva praktika v nejbližších dnech. NHS „see a GP“.

Otázky na varovné příznaky klaď jako ano/ne (`varovne[]` v `pripady.json`). Kterékoli „ano“ → úroveň podle šablony.
Domácí kroky bez dávkování léků; volně prodejné léky jen „poraďte se v lékárně“ (pozor na NSAID u ředění krve,
nemoci ledvin, žaludku – `bezpecnost.md`).

## 1) Bolest hlavy
- **Záchranka:** začala náhle a je extrémně silná (maximum za pár minut); křeče; necitlivost nebo slabost těla či
  obličeje; potíže mluvit, chodit, udržet rovnováhu; zmatenost nebo ospalost; ztráta zraku; horečka + ztuhlá šíje nebo
  vadí světlo; vyrážka, která nezmizí pod skleničkou; úraz hlavy v posledních 3 měsících (na ředění krve viz `bezpecnost.md`).
- **Dnes:** se zvracením; s potížemi se zrakem; horší při kašli, kýchání, předklonu nebo námaze; bolest čelisti při
  jídle nebo citlivá kůže na spáncích (hlavně po 50 letech).
- **Brzy:** domácí péče nepomáhá; bolesti se opakují; nové každodenní bolesti; změna charakteru; nová bolest hlavy po
  50 letech nebo v těhotenství; léky proti bolesti víc než 10 dní v měsíci (bolest z nadužívání léků).
- **Doma:** pít dost vody; odpočinek, uvolnění; nevynechávat jídlo; pravidelný spánek; přestávky od obrazovky; bez alkoholu.
- **Zdroje:** NHS „Headaches“ (nhs.uk/conditions/headaches, revize 4/2024); NZIP „Bolest hlavy“
  (nzip.cz/clanek/2485-bolest-hlavy, 11/2025).

## 2) Bolest dolní části zad
- **Záchranka:** bolest, mravenčení, slabost nebo necitlivost v obou nohách; ztráta citu kolem genitálií nebo konečníku;
  nejde močit nebo únik moči či stolice; po vážném úrazu; s bolestí na hrudi.
- **Dnes:** horečka, zimnice, celkově je zle; silná bolest, která začala náhle nebo se rychle zhoršuje.
- **Brzy:** po několika týdnech se nelepší; hubnutí bez snahy; horší v noci a v klidu; boule nebo změna tvaru zad;
  bolest mezi lopatkami; omezuje běžný den.
- **Doma:** zůstat v pohybu a v běžných činnostech, neležet dlouho; teplý nebo studený obklad; protahování (`kosti.md`).
- **Zdroj:** NHS „Back pain“ (nhs.uk/conditions/back-pain, revize 3/2026); id `nhs_bolest_zad_2026`.

## 3) Pálení žáhy, trávicí potíže ⚠
- **Záchranka:** tlak nebo svírání na hrudi, bolest do paže, krku, čelisti, pocení, dušnost – **infarkt se může projevit
  jako „trávicí potíže“**; zvracení krve nebo „kávové sedliny“; černá dehtovitá stolice.
- **Dnes:** potíže se rychle zhoršují.
- **Brzy:** potíže většinu dní nebo opakovaně; úprava režimu a léky z lékárny nepomáhají; jídlo uvízne v krku / těžké
  polykání; hubnutí bez snahy; opakované zvracení; chudokrevnost z nedostatku železa; bulka v břiše.
- **Doma:** menší a častější jídla; nejíst 3–4 h před spaním; zvýšit hlavu a ramena v posteli; omezit kávu, alkohol;
  nekouřit; nic těsného v pase; ibuprofen ani aspirin, pokud nejsou předepsané. Zkontroluj doplňky (omega-3, železo).
- **Zdroje:** NHS „Heartburn and acid reflux“ (11/2023 ⚠), NHS „Indigestion“ (5/2023 ⚠), NHS „Heart attack“ (3/2026),
  MedlinePlus „Heartburn“ (1/2025).

## 4) Kašel ⚠
- Obvykle odezní sám za **3–4 týdny**.
- **Záchranka:** velmi těžké dýchání, modrání rtů, bolest na hrudi s dušností (obecné varovné příznaky).
- **Dnes:** kašel velmi silný nebo se rychle zhoršuje; je velmi zle; bolest na hrudi; těžko se dýchá; vykašlávání krve;
  oteklé bolestivé uzliny na krku.
- **Brzy:** kašel **déle než 3 týdny**; hubnutí bez příčiny; oslabená imunita (chemoterapie, cukrovka). Kuřák s
  novým nebo změněným kašlem → říct lékaři (souvisí s `plice_ldct`).
- **Doma:** odpočinek, hodně tekutin; při horečce zůstat doma.
- **Zdroj:** NHS „Cough“ (nhs.uk/conditions/cough, 12/2023 ⚠).

## 5) Závratě ⚠
- **Záchranka:** příznaky mrtvice (FAST: pokleslý koutek, slabost ruky, porucha řeči) i když odezněly; závrať s bolestí
  na hrudi, nepravidelným tepem, dušností, mdlobou; po úrazu hlavy; s křečemi; náhlá silná bolest hlavy.
- **Dnes:** žádný ověřený zdroj samostatně neuvádí – při nejistotě praktik ještě dnes.
- **Brzy:** neodchází nebo se vrací; se zhoršeným sluchem, hučením v uších, dvojitým viděním; poprvé; **po nasazení
  nového léku** (projdi léky – tlak, léky na spaní, `PADY_LEKY`); mdloby.
- **Doma:** lehnout si, pak pomalu vstávat; pít; bez alkoholu; neřídit, nelézt na žebřík, neobsluhovat stroje.
  Od 65 let závrať = riziko pádu (`kosti.md`).
- **Zdroje:** NHS „Dizziness“ (nhs.uk/symptoms/dizziness, 4/2023 ⚠); NHS „Stroke – Symptoms“ (9/2024); MedlinePlus „Dizziness“ (4/2025).

## 6) Únava ⚠
- **Ihned k lékaři / záchranka:** zmatenost; málo nebo žádná moč; nový otok a rychlé přibírání; myšlenky na
  sebepoškození → krizová linka a záchranka (`bezpecnost.md`).
- **Brzy:** únava **několik týdnů** bez jasné příčiny; s hubnutím, horečkou, nočním pocením; se zimomřivostí, zácpou,
  suchou kůží (štítná žláza); smutek, ztráta radosti (PHQ-2); léky, které unavují.
- **Data uživatele (úvaha AI, ne ze zdroje):** krevní obraz, feritin, TSH, glykémie, vitamin B12 – co chybí, je otázka pro lékaře.
- **Doma:** pravidelný spánek 7–9 h ve stejnou dobu; pohyb; bez obrazovky hodinu před spaním; méně alkoholu a kofeinu večer.
- **Zdroje:** NHS „Tiredness and fatigue“ (6/2023 ⚠); MedlinePlus „Fatigue“ (5/2025).

## 7) Pálení při močení (ženy)
- **Záchranka:** zmatenost, výrazná ospalost, potíže mluvit.
- **Dnes:** horečka nad 38 °C, zimnice, bolest v boku nebo zádech, zvracení (možný zánět ledvin); krev v moči;
  těhotenství; věk 65+; cukrovka, katétr, oslabená imunita; bez zlepšení **do 48 hodin**.
- **Brzy:** opakované infekce (2 za půl roku nebo 3 za rok) → vždy lékař. **V ČR antibiotika jen od praktika nebo
  gynekologa** (britské „jděte do lékárny“ neplatí).
- **Doma:** pít tolik, aby moč byla světlá (1–2 l denně); močit pravidelně; teplo na podbřišek; omezit kávu a alkohol.
- **Zdroje:** NHS „Cystitis“ (7/2025); NZIP „Infekce močových cest“ (nzip.cz/clanek/2832-infekce-mocovych-cest, 8/2026).

## 8) Průjem (a zvracení)
- Obvykle odezní za **5–7 dní**.
- **Záchranka:** zvracení krve nebo „kávové sedliny“; náhlá silná bolest břicha; velmi těžké dýchání.
- **Dnes:** neudrží tekutiny; krev ve stolici; průjem **déle než 7 dní** nebo zvracení **déle než 2 dny**; známky
  odvodnění (málo tmavé moči, závrať) i přes pití.
- **Brzy:** starší člověk nebo oslabená imunita; po návratu z cest.
- **Doma:** hodně tekutin po doušcích (rehydratační roztok z lékárny); jíst, až to půjde; bez džusů a sycených nápojů;
  do práce až 2 dny bez průjmu a zvracení; mýt si ruce.
- **Zdroj:** NHS „Diarrhoea and vomiting“ (12/2023).

## 9) Bolest v krku
- Obvykle odezní **do týdne**.
- **Záchranka:** nejde polykat nebo dýchat; slintání; pískavý zvuk při nádechu. Nejet sám autem.
- **Dnes:** velmi vysoká horečka, třesavka; odvodnění; oslabená imunita.
- **Brzy:** nelepší se **po týdnu**; časté bolesti v krku; bulka na krku nebo v ústech; afta **déle než 3 týdny**.
- **Doma:** kloktat teplou slanou vodu; pít; měkká studená jídla; nekouřit; odpočinek.
- **Zdroj:** NHS „Sore throat“ (4/2024).

## 10) Bolest břicha
- **Záchranka:** náhlá a silná; zvracení krve, zelené nebo „kávové“ zvratky; hodně krve z konečníku nebo černá stolice;
  nejde močit; nejde stolice ani plyny; tvrdé napjaté břicho; vyrážka nemizící při zatlačení; dušnost; bolest se šíří
  do hrudi, krku, ramene. Nejet sám autem, vzít s sebou léky.
- **Dnes:** náhle se výrazně zhorší; těhotenství; krev ve stolici; neobvyklé krvácení z pochvy; zvracení nebo průjem
  několik dní.
- **Brzy:** potíže se vracejí nebo neodcházejí (**týden a déle**, bez zlepšení za 24–48 h); nadýmání déle než 2 dny;
  bulka v břiše; hubnutí bez příčiny; pálení při močení.
- **Doma:** pít po doušcích; pár hodin lehká strava; léky jen po poradě (u ředění krve žádné NSAID).
- **Zdroje:** NHS „Stomach ache“ (10/2026); MedlinePlus „Abdominal pain“ (1/2026).

Šablony 11–15 ověřeny 2026-12-16 z NHS (doslovné citace u revize). Položky označené „(úvaha AI)“ nejsou ze zdroje –
uživateli je podej jako „obecná rada, ověřte s lékařem“, nebo vynech.

## 11) Bušení srdce (palpitace)
- Obvykle neškodné (stres, kofein, alkohol, kouření), u části lidí ale jde o poruchu rytmu – to posoudí lékař.
- **Záchranka:** bušení právě trvá a neodchází, nebo je s bolestí na hrudi, dušností, pocitem na omdlení či mdlobou.
  Nejet sám autem.
- **Dnes:** bušení odeznělo, ale bylo s bolestí na hrudi, dušností nebo mdlobou.
- **Brzy:** vrací se nebo je častější; trvá déle než pár minut; známá nemoc srdce; v rodině nemoc srdce nebo náhlé úmrtí
  (`rodina.json`).
- **Pro lékaře si poznamenat:** kdy, jak dlouho, pravidelné/nepravidelné, tep v tu chvíli (hodinky, tlakoměr), co
  předcházelo. Záznam EKG z hodinek ukázat lékaři – hodinky rytmus nediagnostikují.
- **Projdi data:** nové léky a doplňky (kofein, „spalovače“, předtréninkové přípravky, léky na astma a štítnou žlázu),
  TSH, krevní obraz, AUDIT-C.
- **Doma:** omezit spouštěče – stres, kouření, kofein, alkohol.
- **Zdroj:** NHS „Heart palpitations“ (3/2026).

## 12) Dušnost ⚠
- **Záchranka:** velmi těžké dýchání (lapá po dechu, dusí se, nedokáže domluvit); tíha nebo svírání na hrudi, bolest do
  paží, zad, krku nebo čelisti; modré, šedé nebo velmi bledé rty či kůže; náhlá zmatenost.
- **Dnes:** dušnost větší než obvykle; s nevolností nebo zvracením; vykašlává krev; bolest nebo otok jedné nohy
  (šablona 13); bušení srdce.
- **Brzy:** zhoršuje se při běžných činnostech nebo vleže; s oteklými kotníky; kašel 3 týdny a déle.
- **Projdi data:** kouření (→ screening plic), nemoci srdce a plic, NT-proBNP, krevní obraz (chudokrevnost), nové léky.
- **Doma:** nic, co by oddálilo lékaře; při astmatu nebo CHOPN postup podle akčního plánu od lékaře.
- **Zdroj:** NHS „Shortness of breath“ (1/2024 ⚠ revize do 1/2027).

## 13) Bolest nebo otok jedné nohy (možná sraženina) ⚠
- **Záchranka:** příznaky sraženiny **a k tomu** dušnost nebo bolest na hrudi. Nejet sám autem, vzít s sebou léky.
- **Dnes:** pulzující bolest v jedné noze (obvykle lýtko nebo stehno); otok jedné nohy; zarudlá nebo tmavší kůže
  v bolestivém místě; nateklé žíly. Těhotná nebo do 6 týdnů po porodu → porodnice.
- **Zvyšuje riziko (zeptej se):** věk nad 60; nadváha; kouření; prodělaná sraženina; hormonální antikoncepce nebo HRT;
  nádor; srdeční selhání; nedávná operace nebo hospitalizace; ležení 3 dny a déle; cesta delší než 4 hodiny;
  těhotenství nebo šestinedělí; odvodnění.
- **Projdi data:** `leky.json` (antikoncepce, HRT), `zakroky.json` (operace v posledních týdnech), `diagnozy.json`.
- **Doma:** nic místo lékaře. Rozhodnutí o vyšetření (D-dimery, ultrazvuk) patří lékaři – skóre (Wells) nepočítej.
- **Zdroj:** NHS „Deep vein thrombosis“ (4/2026).

## 14) Krev ve stolici, změna stolice
- Často hemoroidy nebo trhlinka, ale stejné příznaky má i rakovina tlustého střeva – proto vždy k lékaři, i u mladých.
- **Záchranka:** krvácení z konečníku nepřestává; hodně krve nebo velké sraženiny.
- **Dnes:** černá nebo tmavě červená stolice; krvavý průjem.
- **Brzy (vždy):** krev ve stolici nebo z konečníku; změna stolice (častěji, řidčeji, stálé nutkání); bolest břicha,
  nadýmání; bulka v břiše; hubnutí bez snahy; velká únava nebo dušnost (chudokrevnost).
- **Navázat na prevenci:** při příznacích se **nečeká na screening** – screening je jen pro lidi bez potíží.
- **Projdi data:** ředění krve, NSAID, železo (stolici barví do černa – i tak říct lékaři), rodina s rakovinou střeva.
- **Zdroj:** NHS „Bowel cancer – symptoms“ (9/2026).

## 15) Potíže s močením (muži)
- Slabý nebo přerušovaný proud, pocit nevyprázdnění, odkapávání, časté nebo naléhavé močení, vstávání v noci. Častá
  příčina je nezhoubné zvětšení prostaty; posoudí lékař.
- **Záchranka / ještě dnes urgentní příjem:** vůbec nemůže močit (bolestivý plný měchýř).
- **Dnes:** krev v moči; bolest při močení; horečka s bolestí v kříži.
- **Brzy:** obtíže nebo časté močení, které obtěžují.
- **Projdi data:** léky zhoršující močení (některé léky na alergii a nachlazení, antidepresiva – „probrat s lékařem“),
  diuretika; PSA je rozhodnutí s lékařem.
- **Zdroj:** NHS „Prostate enlargement“ (4/2025). Dotazník IPSS (Barry 1992, PMID 1279218) – pásma zatím neověřena,
  nepoužívat.

## Neověřeno (doplnit, až to půjde)
NICE CKS ke všem tématům (403); SVL ČLS JEP; úroveň „dnes“ u závratí; NZIP ke kašli a průjmu; Ottawa pravidla (kotník)
a hranice STOP-Bang, GAD-7, IPSS – ověřit z plného textu, než se použijí.
