/* Chat s Claudem v lokálním webu Evido. Tlačítko se ukáže jen tehdy, když web běží přes `web.py serve` na tomto
   počítači a Claude Code je k dispozici (GET /api/chat/stav). Na nasazeném webu adresa neexistuje – nic se neukáže.
   Umí: otázky (odpověď po kouscích, POST /api/chat), kontext stránky,
   nahrání zprávy (začerní server, uživatel zkontroluje v náhledu, Claude čte až schválenou kopii) a karty návrhů
   (Claude navrhne, uživatel rozhodne, server provede). Návrh UX: Fluent 2, reference/design.md. */
(function () {
  if (!/^(127\.0\.0\.1|localhost)$/.test(location.hostname)) return;
  var KLIC = "evido-chat";
  var st = { relace: "", zpravy: [], otevreno: false };
  try { Object.assign(st, JSON.parse(sessionStorage.getItem(KLIC) || "{}")); } catch (e) {}
  // bez tlačítka „nový rozhovor“: nový začne sám se zavřením záložky (sessionStorage) nebo po 30 min nečinnosti –
  // dlouhý rozhovor by každou další zprávu prodražoval a Claude by tahal starý kontext
  if (st.cas && Date.now() - st.cas > 30 * 60 * 1000) { st.relace = ""; st.zpravy = []; }
  function uloz() { st.cas = Date.now(); try { sessionStorage.setItem(KLIC, JSON.stringify(st)); } catch (e) {} }
  var SRV = {};

  // všechny texty okna na jednom místě (překlad: web_assets/preklady/<jazyk>.json, část „js“)
  var T = {
    fab: "Chat", hlava: "Claude · Evido", umi: "Co chat umí", zavrit: "Zavřít", minim: "Zavřít – rozhovor zůstane", fabDal: "Pokračovat v rozhovoru",
    panel: "Chat s Claudem", odpovida: "Odpovídá: ", pole: "Napište zprávu…", poleLbl: "Zpráva pro Clauda", poslat: "Poslat",
    priloha: "Přidat zprávu od lékaře nebo močový proužek",
    menuZprava: "Zpráva od lékaře", menuZpravaP: "Fotka nebo PDF. Osobní údaje se nejdřív začerní.",
    menuProuzek: "Močový proužek", menuProuzekP: "Fotka proužku na tmavé podložce vedle stupnice na dóze.",
    prouzekH: "Močový proužek (fotka)", ctuBarvy: "Porovnávám barvy se stupnicí na tomto počítači…",
    prouzekKontrola: "Porovnejte hodnoty s proužkem. Oranžové jsem nepřečetl jistě – vyberte správnou.",
    prouzekOk: "Porovnejte hodnoty s proužkem a případně je opravte.", nejiste: "nejisté", necitelne: "nečitelné – nezapisovat",
    datumOdberu: "Datum odběru", zapsatLab: "Zapsat do Laboratoře", prouzekSoukromi: "Fotka zůstává na tomto počítači. Claude dostane jen zapsané hodnoty.",
    zapsanoLab: "Zapsáno do Laboratoře. Výsledek je orientační – pozitivní nález patří k ověření v laboratoři.",
    vysvetlit: "Vysvětlit výsledek", vysvetlitMsg: "Vysvětli mi výsledek močového proužku, který je teď zapsaný.",
    kontrolniObr: "Co program na fotce našel (zelená = jisté, oranžová = nejisté)", vetsi: "Zobrazit větší",
    jakFotit: "Jak fotit: proužek položte na tmavou matnou podložku a hned vedle dózu se stupnicí štítkem k foťáku. Denní světlo, bez blesku, shora, celé a ostře.",
    chPodklad: "Podklad je světlý. Položte proužek na tmavou matnou podložku a vyfoťte znovu.",
    chProuzek: "Proužek jsem na fotce nenašel. Má ležet celý na tmavé podložce, rovně a ostře.",
    chStupnice: "Nenašel jsem stupnici nebo nesedí na proužek URS-14. Vyfoťte proužek vedle štítku dózy, celý štítek ostře a bez odlesku.",
    chPresvetleno: "Fotka je přesvětlená, barvy nemusí sedět. Zkontrolujte všechny hodnoty.",
    chKonec: "Nejde poznat, kterým koncem proužek odpovídá stupnici. Zkontrolujte hodnoty podle obrázku.",
    prazdnyH: "S čím vám pomůžu", prazdnyP: "Odpovídám z vašich dat na tomto počítači. Nenahrazuji lékaře.",
    zpet: "Zpět k rozhovoru",
    umiH: "Umím", umi1: "Vysvětlit vaše výsledky, léky, diagnózy a zprávy srozumitelně.",
    umi2: "Zapsat nový lék, doplněk, měření nebo potíž do vašich dat.",
    umi3: "Zpracovat zprávu od lékaře – fotku nebo PDF. Osobní údaje se nejdřív začerní na tomto počítači.",
    umi6: "Přečíst domácí močový proužek z fotky – barvy porovná program na tomto počítači.",
    umi4: "Hledat ve zdrojích: doporučené postupy, studie, příbalové letáky.", umi5: "Připravit otázky pro lékaře.",
    neumiH: "Neumím (tady v okně)", neumi1: "Nefunguji v mobilu ani na zveřejněném webu – jen na tomto počítači.",
    neumi2: "Neinstaluji programy a neměním nastavení počítače.",
    neumi3: "Nic bez vašeho souhlasu nemažu ani neukládám do historie dat. Když to bude potřeba, zeptám se.",
    neumi4: "Zprávu z mobilu sem nenahraji – nejdřív si ji přeneste do počítače.",
    neumi5: "Nenahrazuji lékaře. Při náhlých potížích volejte ",
    umiPata: "Co mi napíšete, se zpracuje na serverech firmy Anthropic.", umiPataOdkaz: "Jak to funguje ›",
    premysli: "Claude přemýšlí…", pise: "Claude píše…", spojeni: "Spojení s Claudem selhalo.",
    zmena: "Vaše data se změnila. Obnovte stránku, ať vidíte novou verzi.", obnovit: "Obnovit",
    pustte: "Pusťte soubory sem", pustteP: "Fotky nebo PDF. Osobní údaje se nejdřív začerní na tomto počítači.",
    souborN: "Zpráva", fotka: "fotka", pdf: "PDF", nahravam: "Nahrávám…", zacernuji: "Začerňuji osobní údaje na tomto počítači…",
    cekaKontrola: "Zkontrolujte kopii bez osobních údajů. Claude ji zatím nevidí.", zkontrolovat: "Zkontrolovat",
    cte: "Claude čte zprávu…", hotovo: "Zpracováno. Výsledek je v odpovědi výše.", zobrazit: "Zobrazit zprávy ›",
    nezprac: "Nezpracováno. Originál zůstal ve vašich dokumentech.", zrusit: "Zrušit", zkusit: "Zkusit znovu",
    chybiOcr: "Na tomto počítači chybí program, který fotky začerňuje (Tesseract). PDF s textem jde zpracovat i bez něj.",
    jakOcr: "Jak ho nainstalovat", jazyky: "Zprávy v němčině a slovenštině se začerňují hůř. Zkontrolujte je zvlášť pečlivě.",
    jmeno: "Vaše jméno a adresa se zatím nezačerňují. Nastavíte je jedním příkazem v terminálu.",
    kopirovat: "Zkopírovat příkaz", zkopirovano: "Zkopírováno", chybaSoubor: "Soubor se nepodařilo načíst. Podporované jsou JPG, PNG, HEIC a PDF do 25 MB.",
    zakryto: "Zakryto: ",
    ocrH: "Jak nainstalovat Tesseract", ocr1: "Tesseract je bezplatný program, který přečte text z fotky. Běží jen ve vašem počítači.",
    ocr2: "Otevřete terminál (ve Windows: Start → napište „Terminal“) a vložte:", ocr3: "V instalátoru zaškrtněte u „Additional language data“ češtinu, slovenštinu a němčinu.",
    ocr4: "Pak tady klikněte na „Zkusit znovu“.",
    dlgH: "Zkontrolujte začernění", nicH: "Nic není zakryté", nicP: "Na kopii není nic zakryté. Claude uvidí celou zprávu, i se jménem a čísly, pokud na ní jsou. Opravdu schválit?", nicAno: "Přesto schválit", ccNeslo: "Některou zprávu nešlo schválit", dokoncitK: "Dokončit kontrolu", cekaSchv: "Kopie bez osobních údajů čeká na schválení.", nicZpet: "Zpět ke kontrole", strana: "Strana ", ze: " ze ", naCo: "Na co se dívat",
    naCoSeznam: "Zkontrolujte, že je zakryté: jméno · adresa · rodné číslo · číslo pojištěnce · telefon a e-mail · razítko a podpis · ručně psané poznámky · čárový nebo QR kód.",
    mohl: "Program mohl něco přehlédnout. Claude kopii uvidí až po vašem potvrzení.",
    dobre: "Schválit", prohlednete: "Prohlédněte všechny strany ", neco: "Dočernit", nezpracovavat: "Přeskočit",
    proc: "Nejdřív prohlédněte všechny strany", schvalitVse: "Schválit vše", ccZadna: "Nic ke kontrole – tyto zprávy už jsou zkontrolované.", ccZnovuH: "Už zkontrolováno", ccZnovuP: "Chcete začernění upravit? Uvidíte svůj dřívější výběr a můžete ho změnit. Do nového schválení Claude kopii neuvidí.", znovu: "Upravit začernění", ccNenalezenoH: "Nic ke kontrole", znovuHotovoCC: "Hotovo. Nová kopie bez osobních údajů je připravená – v Claude Code napište „hotovo“ a Claude zprávu přečte znovu.", nastroje: "Nástroje obrázku", skrytNavrhy: "Skrýt zakrytí (jen pro prohlížení)", ukazatNavrhy: "Zobrazit zakrytí", otocitL: "Otočit doleva", otocitP: "Otočit doprava", pripravuji: "Připravuji…", vynechanaZnovu: "Nic se nezmění – Claude dál vidí dřívější kopii.",
    znovuPozdeji: "Odloženo. Dokud kontrolu nedokončíte, Claude kopii nevidí – dokončíte ji tlačítkem „Dokončit kontrolu“.",
    ccHotovoVic: "Hotovo. Kopie bez osobních údajů jsou připravené – vraťte se do Claude Code a napište tam „hotovo“.",
    ccOdlozeno: "Odloženo. Kontrolu dokončíte, až Claude okno otevře znovu.", ccNenalezeno: "Tuto zprávu ke kontrole jsem nenašel.", vyberRucne: "Táhněte myší nebo prstem přes všechno, co má být zakryté (jméno, adresa, rodné číslo, telefon, razítko…). Kliknutím na černý obdélník ho zase zrušíte.", znovuTip: "Změnit, co je na kopii bez osobních údajů zakryté", znovuHotovo: "Hotovo. Nová kopie bez osobních údajů je připravená – napište Claudovi, ať zprávu podle ní přečte znovu.", znovuBeze: "Nic se nezměnilo – Claude dál vidí dřívější kopii.", dokoncit: "Dokončit", pozdeji: "Zavřít – rozhodnu později",
    nezpracovatTuto: "Tuto zprávu nezpracovávat", vynechana: "Tato zpráva se nezpracuje – Claude ji neuvidí.", predchoziNe: "Toto je první strana",
    predchozi: "‹ Předchozí", dalsi: "Další ›", prizpusobit: "Přizpůsobit", zSirka: "Šířka", zVel: "Velikost zobrazení", zOkno: "Přizpůsobit oknu", zSirce: "Přizpůsobit šířce", z100: "100 % (skutečná velikost)", zmensit: "Zmenšit", zvetsit: "Zvětšit",
    tahnete: "Táhněte přes místo, které chcete zakrýt.", ulozitZ: "Uložit začernění", zpetZ: "Zpět", jinde: "Upravit v jiném programu",
    oznacte: "Označte myší text, který chcete zakrýt.", zacernitText: "Začernit označený text",
    mys: "Návrhy zakrytí zapnete a vypnete i klávesnicí (Tab a mezerník). Vlastní zakrytí se kreslí myší nebo prstem.",
    vyberInfo: "Černé bude zakryté. Klikněte na obdélník, který má zůstat vidět (třeba telefon oddělení). Táhněte myší nebo prstem přes místo, které chcete zakrýt navíc.",
    zakrytoBox: "Zakryto – kliknutím nechat vidět", odkrytoBox: "Zůstane vidět – kliknutím zakrýt", vlastniBox: "Vaše zakrytí – kliknutím odebrat",
    ukladam: "Ukládám výběr…", zpravaN: "Zpráva ", ccHotovo: "Hotovo. Kopie bez osobních údajů je připravená – vraťte se do Claude Code a napište tam „hotovo“.",
    ccH: "Kontrola dokončena", ccOdlozH: "Kontrola odložena", ccSchv: "Schváleno: ", ccPresk: "Přeskočeno: ", ccPozdeji: "Odloženo na později: ", ccNesloPocet: "Nešlo schválit: ",
    ccNic: "Nic nebylo schváleno. Originály zůstaly ve vašich dokumentech.",
    zpracuj: "Zpracuj prosím tuto zprávu od lékaře.", ceka: "Claude žádá o povolení: ", vypr: "Vypršelo – Claude se zeptá znovu, bude-li to potřeba.",
    uvodH: "Vítejte v Evidu", uvodP: "Pomůžu vám dát dohromady vaše zdravotní údaje a porozumět jim. Začneme krátkým rozhovorem.",
    uvodStart: "Začneme", uvodData: "Kam jdou moje data?",
    hinty: "Návrhy, co napsat", coUmis: "Co umíš?", napsat: "Napsat Claudovi", nepovedlo: "Nepovedlo se: ", vratit: "Vrátit zpět", neprov: "Neprovedeno – rozhodli jste se nechat."
  };
  // jazyk sestaveného webu (okno se překládá při stavbě webu – web.py, tabulky web_assets/preklady/, část „js“);
  // posílá se Claudovi, ať se nový uživatel na jazyk neptá
  var JAZYK = (document.documentElement.lang || "cs").slice(0, 2).toLowerCase();
  // volby na výběr: Claude je dá jako poslední řádek „[[volby: A | B]]“ (pokyn v chat.py) → tlačítka pod odpovědí
  var VOLBY = /\n?[ \t]*\[\[\s*volby\s*:([^\]\n]*)\]\][ \t]*\n*$/i;
  function rozdel(t) {
    var m = t.match(VOLBY);
    if (m) return { t: t.slice(0, m.index), v: m[1].split("|").map(function (x) { return x.trim().slice(0, 80); }).filter(Boolean).slice(0, 5) };
    return { t: t.replace(/\n?[ \t]*\[\[[^\]\n]*\]?$/, ""), v: [] };   // rozepsaný řádek voleb během psaní neukazovat
  }
  var NAVRHY = {
    "": ["Co je u mě teď nejdůležitější?", "Na co se zeptat lékaře příště?"],
    lab: ["Co znamenají moje poslední výsledky?", "Které výsledky mám probrat s lékařem?"],
    medications: ["Nekříží se mi některé léky nebo doplňky?", "Kdy mám co brát?"],
    diagnoses: ["Vysvětli mi moje diagnózy jednoduše", "Co mám hlídat?"],
    "meal-plan": ["Kolik bílkovin denně potřebuji?", "Sedí moje strava k mému cíli?"]
  };

  fetch("/api/chat/stav", { cache: "no-store" }).then(function (r) { return r.ok ? r.json() : null; })
    .then(function (s) { if (s && s.ok) { SRV = s; jinyNastroj(s.agent); postav(); } }).catch(function () {});
  // chat může běžet přes Codex nebo Antigravity (chat.py) – texty okna pak jmenují ten nástroj, ne Clauda
  function jinyNastroj(jm) {
    if (!jm || /^Claude/.test(jm)) return;
    ["hlava", "panel", "poleLbl", "pise", "premysli", "cte", "spojeni", "ceka", "vypr", "prouzekSoukromi", "cekaKontrola", "mohl"].forEach(function (k) {
      if (typeof T[k] !== "string") return;
      T[k] = T[k].replace(/\bClaude(?! Code)\b/g, jm)   // 1. pád ve všech jazycích; čeština a slovenština skloňují
        .replace(/\bClaud(em|om|ovi)\b/g, jm === "Codex" ? "Codex$1" : jm).replace(/\bClauda\b/g, jm);
    });
  }

  var CSS = ".ch-fab{position:fixed;right:24px;bottom:24px;z-index:60;display:inline-flex;align-items:center;gap:8px;min-height:48px;padding:0 20px;border:0;border-radius:24px;background:var(--accent);color:#fff;font:inherit;font-weight:600;box-shadow:0 8px 16px rgba(0,0,0,.14),0 0 2px rgba(0,0,0,.12);cursor:pointer}"
    + ".ch-fab:hover{filter:brightness(1.08)}.ch-p :focus-visible,.ch-fab:focus-visible,.ch-dlg :focus-visible{outline:2px solid var(--ink);outline-offset:2px}"
    + ".ch-fab svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linejoin:round;flex:none}"
    + ".ch-p{position:fixed;right:24px;bottom:24px;z-index:61;display:flex;flex-direction:column;width:min(420px,calc(100vw - 32px));height:min(640px,calc(100vh - 48px));background:var(--surface);color:var(--ink);border:1px solid var(--line);border-radius:12px;box-shadow:0 14px 28px rgba(0,0,0,.18),0 0 8px rgba(0,0,0,.12);overflow:hidden}"
    + ".ch-p[hidden],.ch-fab[hidden],.ch-p [hidden]{display:none!important}"
    + ".ch-h{display:flex;align-items:center;gap:4px;padding:8px 8px 8px 16px;border-bottom:1px solid var(--line)}.ch-h b{flex:1;font-size:1rem}"
    + ".ch-ib{display:grid;place-items:center;width:36px;height:36px;border:0;border-radius:4px;background:none;color:var(--ink-2);font:inherit;cursor:pointer}.ch-ib:hover{background:var(--surface-2)}.ch-ib:disabled{opacity:.4;cursor:default;background:none}"
    + ".ch-ib svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}"
    + ".ch-m{flex:1;overflow-y:auto;padding:16px;display:flex;flex-direction:column;gap:12px;position:relative}"
    + ".ch-b{max-width:88%;padding:8px 12px;border-radius:4px;line-height:1.45;overflow-wrap:anywhere}.ch-b p{margin:0 0 8px}.ch-b p:last-child{margin:0}.ch-b ul{margin:4px 0;padding-left:20px}.ch-b blockquote{margin:4px 0 8px;padding:2px 0 2px 12px;border-left:3px solid var(--accent)}"
    + ".ch-b table{border-collapse:collapse;margin:4px 0;font-size:.875rem}.ch-b td,.ch-b th{border:1px solid var(--line);padding:4px 8px;text-align:left}"
    + ".ch-u{align-self:flex-end;background:var(--accent);color:#fff;white-space:pre-wrap}.ch-a{align-self:flex-start;background:var(--surface-2)}.ch-a a{color:var(--accent)}"
    + ".ch-st{min-height:0;padding:0 16px;font-size:.875rem;color:var(--ink-2)}.ch-st:not(:empty){padding:8px 16px}.ch-st:not(:empty):before{content:'';display:inline-block;width:8px;height:8px;margin-right:8px;border-radius:50%;background:var(--accent);animation:ch-pulz 1s ease-in-out infinite alternate}"
    + "@keyframes ch-pulz{from{opacity:.3}to{opacity:1}}@media (prefers-reduced-motion:reduce){.ch-st:before{animation:none!important}}"
    + ".ch-e{align-self:stretch;padding:8px 12px;border-radius:8px;background:var(--warn-soft);font-size:.875rem}"
    + ".ch-r{align-self:stretch;display:flex;flex-wrap:wrap;align-items:center;gap:8px;padding:8px 12px;border-radius:8px;background:var(--accent-soft);font-size:.875rem}.ch-r span{flex:1 1 180px}"
    + ".ch-btn{min-height:32px;padding:0 12px;border:1px solid var(--line);border-radius:4px;background:var(--surface);color:var(--ink);font:inherit;font-size:.875rem;font-weight:600;cursor:pointer}.ch-btn:hover{background:var(--surface-2)}"
    + ".ch-btn.pri{border-color:var(--accent);background:var(--accent);color:#fff}.ch-btn.pri:hover{filter:brightness(1.08)}.ch-btn[aria-disabled=true],.ch-btn:disabled{opacity:.5;cursor:default}.ch-btn:disabled:hover{background:var(--surface)}"
    + ".ch-btn.tichy{border-color:transparent;background:none;color:var(--accent)}"
    + ".ch-pr{align-self:stretch;display:flex;flex-direction:column;gap:8px}.ch-pr h3{margin:0;font-size:1rem}.ch-pr p{margin:0;color:var(--ink-2);font-size:.875rem;line-height:1.45}"
    + ".ch-sug{display:flex;flex-wrap:wrap;gap:8px}.ch-sug button{min-height:32px;padding:4px 12px;border:1px solid var(--line);border-radius:16px;background:var(--surface);color:var(--ink);font:inherit;font-size:.875rem;text-align:left;cursor:pointer}.ch-sug button:hover{border-color:var(--accent);background:var(--accent-soft)}"
    + ".ch-lnk{align-self:flex-start;padding:0;border:0;background:none;color:var(--accent);font:inherit;font-size:.875rem;cursor:pointer}.ch-lnk:hover{text-decoration:underline}"
    + ".ch-help{display:flex;flex-direction:column;gap:12px;font-size:.875rem;line-height:1.45}.ch-help h3{margin:4px 0 0;font-size:1rem}.ch-help ul{margin:0;padding-left:20px}.ch-help li{margin:0 0 4px}.ch-help .muted{color:var(--ink-2);font-size:.75rem}"
    + ".ch-help code{display:block;padding:8px;border-radius:4px;background:var(--surface-2);font-size:.8125rem;overflow-wrap:anywhere}"
    + ".ch-card{align-self:stretch;display:flex;flex-direction:column;gap:8px;padding:12px;border:1px solid var(--line);border-left:4px solid var(--accent);border-radius:8px;background:var(--surface);font-size:.875rem}"
    + ".ch-card.pozor{border-left-color:var(--warn)}.ch-card h4{margin:0;font-size:.875rem}.ch-card p{margin:0}.ch-card .muted{color:var(--ink-2);font-size:.75rem}.ch-card .ch-akce{display:flex;flex-wrap:wrap;gap:8px}"
    + ".ch-card.soubor{border-left-color:var(--line)}.ch-card.soubor.ceka{border-left-color:var(--accent);background:var(--accent-soft)}"
    + ".ch-bar{height:2px;border-radius:1px;background:var(--surface-2);overflow:hidden}.ch-bar i{display:block;height:100%;width:30%;background:var(--accent);animation:ch-bar 1.2s linear infinite}.ch-bar.det i{animation:none;transition:width .2s}"
    + "@keyframes ch-bar{from{margin-left:-30%}to{margin-left:100%}}@media (prefers-reduced-motion:reduce){.ch-bar i{animation:none;width:100%;opacity:.5}}"
    + ".ch-varov{padding:8px;border-radius:4px;background:var(--warn-soft)}"
    // menu přílohy (Fluent 2 menu: plocha s vrženým stínem, položky 40px s popiskem)
    + ".ch-menu{position:absolute;left:12px;bottom:68px;z-index:6;display:flex;flex-direction:column;min-width:240px;max-width:calc(100% - 24px);padding:4px;border:1px solid var(--line);border-radius:8px;background:var(--surface);box-shadow:0 8px 16px rgba(0,0,0,.14),0 0 2px rgba(0,0,0,.12)}"
    + ".ch-menu[hidden]{display:none}.ch-menu button{display:flex;flex-direction:column;align-items:flex-start;gap:2px;min-height:40px;padding:8px 12px;border:0;border-radius:4px;background:none;color:var(--ink);font:inherit;font-size:.875rem;font-weight:600;text-align:left;cursor:pointer}"
    + ".ch-menu button:hover,.ch-menu button:focus-visible{background:var(--surface-2)}.ch-menu small{color:var(--ink-2);font-size:.75rem;font-weight:400}"
    // karta proužku: kontrolní obrázek, hodnoty k opravě, datum
    + ".ch-pr-img{display:block;width:100%;max-height:180px;object-fit:contain;border-radius:4px;background:#222}"
    + ".ch-pr-t{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.2fr);gap:4px 8px;align-items:center}"
    + ".ch-pr-t label{overflow-wrap:anywhere}.ch-pr-t select,.ch-pr-d input{box-sizing:border-box;min-height:32px;width:100%;padding:0 8px;border:1px solid var(--line);border-bottom-color:var(--ink-2);border-radius:4px;background:var(--surface);color:var(--ink);font:inherit;font-size:.875rem}"
    + ".ch-pr-t select.nej{border-color:var(--warn);background:var(--warn-soft)}.ch-pr-t .nej-t{color:var(--warn);font-size:.75rem;font-weight:600}"
    + ".ch-pr-d{display:flex;align-items:center;gap:8px}.ch-pr-d input{width:auto}"
    + "@media (pointer:coarse){.ch-pr-t select,.ch-pr-d input{min-height:44px}.ch-menu button{min-height:44px}}"
    + ".ch-pr{margin:auto 0;align-items:center;text-align:center}.ch-pr h3{font-size:1.25rem}"
    + ".ch-hint button{max-width:100%;overflow:hidden;white-space:nowrap;text-overflow:ellipsis}"
    + ".ch-hint{display:flex;flex-wrap:wrap;gap:8px;padding:8px 12px 0}.ch-hint:empty{display:none}"
    + ".ev-rekni{display:inline;padding:0;border:0;background:none;color:var(--accent);font:inherit;text-decoration:underline;text-underline-offset:2px;cursor:pointer}.ev-rekni:hover{text-decoration-thickness:2px}.ev-rekni:focus-visible{outline:2px solid var(--ink);outline-offset:2px}"
    + ".ch-f{display:flex;gap:8px;align-items:flex-end;padding:12px 12px 8px;border-top:1px solid var(--line)}"
    + ".ch-f textarea{box-sizing:border-box;flex:1;height:40px;min-height:40px;max-height:140px;resize:none;padding:9px 12px;border:1px solid var(--line);border-bottom-color:var(--ink-2);border-radius:4px;background:var(--surface);color:var(--ink);font:inherit;line-height:20px}"
    // Fluent 2 pole: při zaměření jen spodní linka v barvě značky (2px), žádný tmavý rámeček kolem
    + ".ch-f textarea:hover{border-color:var(--ink-2)}.ch-p .ch-f textarea:focus,.ch-p .ch-f textarea:focus-visible{outline:none;border-bottom:2px solid var(--accent);padding-bottom:8px}"
    + ".ch-f .ch-ib{width:40px;height:40px;flex:none}"
    + "@media (pointer:coarse){.ch-f textarea{height:44px;min-height:44px;padding-top:11px;padding-bottom:11px}.ch-p .ch-f textarea:focus,.ch-p .ch-f textarea:focus-visible{padding-bottom:10px}}"
    + ".ch-f .ch-send{display:grid;place-items:center;width:40px;height:40px;flex:none;padding:0;border:0;border-radius:4px;background:var(--accent);color:#fff;cursor:pointer}.ch-send svg{width:20px;height:20px;fill:none;stroke:currentColor;stroke-width:1.8;stroke-linejoin:round;stroke-linecap:round}@media (pointer:coarse){.ch-f .ch-send{width:44px;height:44px}}.ch-f .ch-send:disabled{opacity:.5;cursor:default}"
    + ".ch-f .ch-ib{width:40px;height:40px}"
    + ".ch-drop{position:absolute;inset:8px;z-index:5;display:none;flex-direction:column;align-items:center;justify-content:center;gap:4px;padding:16px;border:2px dashed var(--accent);border-radius:12px;background:var(--accent-soft);text-align:center}.ch-drop b{font-size:1rem}.ch-drop span{font-size:.875rem;color:var(--ink-2)}.ch-p.tah .ch-drop{display:flex}"
    + ".ch-dlg{width:calc(100vw - 48px);height:calc(100dvh - 48px);max-width:1600px;max-height:none;padding:0;border:1px solid var(--line);border-radius:12px;background:var(--surface);color:var(--ink);box-shadow:0 28px 56px rgba(0,0,0,.28)}.ch-dlg::backdrop{background:rgba(0,0,0,.4)}"
    + ".ch-dlg[open]{display:flex;flex-direction:column}.ch-dh{display:flex;align-items:center;gap:12px;padding:8px 8px 8px 24px;border-bottom:1px solid var(--line)}.ch-dh h2{flex:1;margin:0;font-size:1.25rem}.ch-dh span{color:var(--ink-2);font-size:.875rem}"
    + ".ch-db{flex:1;display:grid;grid-template-columns:clamp(240px,22vw,320px) minmax(0,1fr);min-height:0}.ch-dl{padding:16px 24px;border-right:1px solid var(--line);overflow:auto;font-size:.875rem;line-height:1.45}.ch-dl summary{margin:0 0 8px;font-weight:600;cursor:pointer;min-height:24px}.ch-dl .ch-dinfo,.ch-dl .ch-varov{margin:0 0 16px}.ch-dlinfo:empty{display:none}.ch-dl p{margin:0 0 12px}.ch-dl .muted{color:var(--ink-2)}"
    + ".ch-dv{position:relative;overflow:auto;background:var(--surface-2);padding:8px}.ch-dv img{display:block;max-width:100%;margin:0 auto;user-select:none;-webkit-user-drag:none}.ch-dv.plna img{max-width:none}.ch-dv.plna .ch-wrap{max-width:none;display:block;width:fit-content;margin:0 auto}"
    + ".ch-dv pre{margin:0;padding:16px;background:var(--surface);border-radius:4px;white-space:pre-wrap;font:.875rem/1.5 'IBM Plex Mono',ui-monospace,monospace}.ch-dv mark{background:var(--accent-soft);color:inherit;border-radius:2px}"
    + ".ch-wrap{position:relative;display:inline-block;max-width:100%}.ch-dv:not(.plna) .ch-wrap{display:block;width:fit-content;margin:0 auto}.ch-wrap canvas{position:absolute;inset:0;width:100%;height:100%;cursor:crosshair;touch-action:none}"
    + ".ch-dp{display:flex;flex-direction:column;min-width:0;min-height:0}.ch-dp .ch-dv{flex:1;min-height:0}"
    + ".ch-dnav{display:flex;align-items:center;gap:4px;min-height:40px;padding:0 8px;border-bottom:1px solid var(--line);font-size:.875rem;background:var(--surface)}.ch-dnav .ch-ib{flex:none}.ch-dv:focus-visible{outline-offset:-2px}.ch-dlg.ch-mini{border-radius:12px}@media (max-width:640px){.ch-df .ch-vyn{flex:1 0 100%}}@media (max-width:400px){.ch-dnav{gap:0;padding:0 4px}.ch-zoom{min-width:0}}@media (pointer:coarse){.ch-lnk{display:inline-flex;align-items:center;min-height:44px}}.ch-dnav .sp{flex:1}"
    + ".ch-sep{width:1px;height:20px;background:var(--line);margin:0 4px}.ch-ib[aria-pressed=true]{background:var(--surface-2);color:var(--ink)}"
    + ".ch-dv.bez-boxu .ch-box{opacity:0;pointer-events:none}.ch-dv.bez-boxu .ch-vrstva{pointer-events:none;cursor:default}"
    + ".ch-df{display:flex;flex-wrap:wrap;align-items:center;gap:8px;padding:12px 24px;border-top:1px solid var(--line)}.ch-df .sp{flex:1}.ch-df .muted{color:var(--ink-2);font-size:.875rem}"
    + ".ch-vrstva{position:absolute;inset:0;cursor:crosshair;touch-action:none}.ch-dv.plna .ch-vrstva,.ch-dv.plna .ch-wrap canvas{touch-action:pan-x pan-y}"
    + ".ch-box{position:absolute;box-sizing:border-box;padding:0;border:2px dashed var(--warn);border-radius:2px;background:rgba(255,255,255,.08);cursor:pointer}"
    + ".ch-box.zap{border:1px solid #000;background:#000}.ch-box.zap:hover,.ch-box.zap:focus-visible{background:rgba(0,0,0,.45)}"
    + ".ch-box:focus-visible{outline:3px solid var(--accent);outline-offset:1px}.ch-box.vl{border-color:var(--accent)}"
    + ".ch-tah{position:absolute;box-sizing:border-box;border:2px dashed #000;background:rgba(0,0,0,.35);pointer-events:none}"
    + ".ch-dlg.ch-mini{width:min(440px,calc(100vw - 32px));height:fit-content;max-height:90vh}.ch-mini .ch-mb{padding:16px 24px;font-size:.875rem;line-height:1.45}.ch-mini .ch-mb p{margin:0 0 8px}"
    + ".ch-vyn{display:inline-flex;align-items:center;gap:8px;min-height:32px;font-size:.875rem;cursor:pointer}.ch-vyn input{width:18px;height:18px;margin:0;accent-color:var(--accent)}"
    // Další / Schválit / Schválit vše stejně široké → Přeskočit vedle neposkočí
    + ".ch-dlg:not(.ch-mini) .ch-df .ch-btn.pri{min-width:128px}"
    // velikost zobrazení (Fluent 2 Menu button): pevná šířka, aby −/+ neskákaly; nabídka pod tlačítkem
    + ".ch-zw{position:relative}.ch-zoom{display:inline-flex;align-items:center;justify-content:center;gap:4px;min-width:112px;font-variant-numeric:tabular-nums}"
    + ".ch-sip{width:12px;height:12px;fill:none;stroke:currentColor;stroke-width:2.5;stroke-linecap:round}.ch-zoom[aria-expanded=true] .ch-sip{transform:rotate(180deg)}"
    + ".ch-zmenu{left:50%;bottom:auto;top:calc(100% + 4px);transform:translateX(-50%);z-index:8}.ch-zmenu button{flex-direction:row;align-items:center;gap:8px;min-height:32px;font-weight:400;white-space:nowrap;padding:0 12px 0 8px}@media (pointer:coarse){.ch-zmenu button{min-height:44px}}"
    + ".ch-ck{width:16px;height:16px;flex:none;fill:none;stroke:currentColor;stroke-width:2;stroke-linecap:round;visibility:hidden}.ch-zmenu [aria-checked=true] .ch-ck{visibility:visible}.ch-zsep{height:1px;margin:4px 0;background:var(--line)}"
    + ".ch-dinfo{margin:0 0 8px;padding:8px 12px;border-radius:4px;background:var(--accent-soft);font-size:.875rem}"
    + ".ch-sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}"
    + "@media (pointer:coarse){.ch-ib,.ch-f .ch-ib{width:44px;height:44px}.ch-btn,.ch-sug button{min-height:44px}}"
    + "@media (max-width:900px){.ch-fab{bottom:88px;right:16px}.ch-p{right:8px;left:8px;bottom:8px;width:auto;height:calc(100dvh - 16px)}.ch-dlg{width:100vw;height:100dvh;border-radius:0}.ch-db{grid-template-columns:1fr;grid-template-rows:auto minmax(0,1fr)}.ch-dl{border-right:0;border-bottom:1px solid var(--line);max-height:40vh;padding:8px 16px}.ch-dl summary{display:flex;align-items:center;min-height:44px;margin:0}.ch-dl .ch-dinfo,.ch-dl .ch-varov{margin:0 0 8px}.ch-dv{padding:0}}"
    + "@media print{.ch-fab,.ch-p{display:none!important}}";

  function esc(t) { return String(t).replace(/[&<>"']/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]; }); }
  function inline(t) {   // t už je escapovaný
    return t.replace(/\*\*(.+?)\*\*/g, "<b>$1</b>").replace(/(^|[\s(„])\*([^*\s][^*]*?)\*(?=$|[\s.,;:!?)“])/g, "$1<i>$2</i>")
      .replace(/\[([^\]]+)\]\((https?:\/\/[^)\s]+)\)/g, '<a href="$2" target="_blank" rel="noopener noreferrer">$1</a>');
  }
  function md(t) {   // tučné, kurzíva, odkazy, odrážky, citace, nadpisy (tučně), jednoduché tabulky a odstavce – jinak prostý text
    var out = [], seznam = false, tab = false;
    function zavri() { if (seznam) { out.push("</ul>"); seznam = false; } if (tab) { out.push("</table>"); tab = false; } }
    esc(t).split(/\n/).forEach(function (r) {
      if (/^\s*\|.*\|\s*$/.test(r)) {
        if (/^\s*\|[\s:|-]+\|\s*$/.test(r)) return;   // oddělovač hlavičky
        if (seznam) { out.push("</ul>"); seznam = false; }
        if (!tab) { out.push("<table>"); tab = true; }
        out.push("<tr>" + r.trim().slice(1, -1).split("|").map(function (c) { return "<td>" + inline(c.trim()) + "</td>"; }).join("") + "</tr>");
        return;
      }
      var q = r.match(/^\s*&gt;\s?(.*)$/);
      if (q) { zavri(); if (q[1].trim()) out.push("<blockquote>" + inline(q[1]) + "</blockquote>"); return; }
      var h = r.match(/^\s*#{1,6}\s+(.*)$/);
      if (h) { zavri(); out.push("<p><b>" + inline(h[1]) + "</b></p>"); return; }
      var m = r.match(/^\s*(?:[-*•]|\d+\.)\s+(.*)$/);
      if (m) { if (tab) { out.push("</table>"); tab = false; } if (!seznam) { out.push("<ul>"); seznam = true; } out.push("<li>" + inline(m[1]) + "</li>"); return; }
      zavri();
      if (r.trim()) out.push("<p>" + inline(r) + "</p>");
    });
    zavri();
    return out.join("");
  }
  // štítky začernění v textu (zacerneni.py ZNACKY) – jiné hranaté závorky („[mmol/l]“) jsou běžný text
  var ZNACKY = /\[(e-mail|IBAN|číslo pojištěnce|rodné číslo|datum narození|telefon|adresa|dlouhé číslo|jméno|začerněno)\]/g;
  var IK = {
    chat: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 5.5A2.5 2.5 0 0 1 6.5 3h11A2.5 2.5 0 0 1 20 5.5v8a2.5 2.5 0 0 1-2.5 2.5H10l-4.5 4v-4A2.5 2.5 0 0 1 4 13.5z"/></svg>',
    x: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>',
    otL: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M4 4v5h5"/><path d="M4.6 9A8 8 0 1 1 4 13"/></svg>',
    oko: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z"/><circle cx="12" cy="12" r="3"/></svg>',
    okoNe: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z"/><circle cx="12" cy="12" r="3"/><path d="M4 4l16 16"/></svg>',
    minus: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12h14"/></svg>',
    plus: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg>',
    otP: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 4v5h-5"/><path d="M19.4 9A8 8 0 1 0 20 13"/></svg>',
    help: '<svg viewBox="0 0 24 24" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .9-1 1.6v.6M12 17h.01"/></svg>',
    poslat: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5.5 12L3.6 4.6a.7.7 0 0 1 1-.8l15.8 7.6a.7.7 0 0 1 0 1.2L4.6 20.2a.7.7 0 0 1-1-.8zm0 0h6.5"/></svg>',
    spona: '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 11.5l-7.8 7.8a5 5 0 0 1-7.1-7.1l8.5-8.5a3.3 3.3 0 0 1 4.7 4.7l-8.5 8.5a1.7 1.7 0 0 1-2.4-2.4l7.8-7.8"/></svg>'
  };
  function strankaKlic() { var p = location.pathname.split("/").pop().replace(/\.html$/, ""); return p === "index" ? "" : p; }
  function strankaNazev() { var h = document.querySelector("main h1, h1"); return (h ? h.textContent : document.title).trim().slice(0, 80); }

  function postav() {
    var s = document.createElement("style"); s.textContent = CSS; document.head.appendChild(s);
    var fab = document.createElement("button");
    fab.type = "button"; fab.className = "ch-fab"; fab.innerHTML = IK.chat + "<span>" + esc(st.zpravy.length ? T.fabDal : T.fab) + "</span>";
    var p = document.createElement("section");
    p.className = "ch-p"; p.hidden = true; p.setAttribute("role", "complementary"); p.setAttribute("aria-label", T.panel);
    p.innerHTML = '<div class="ch-h"><b title="' + esc(T.odpovida + (SRV.agent || "Claude Code")) + '">' + esc(T.hlava) + '</b>'
      + '<button type="button" class="ch-ib ch-umi" title="' + esc(T.umi) + '" aria-label="' + esc(T.umi) + '">' + IK.help + '</button>'
      + '<button type="button" class="ch-ib ch-zav" title="' + esc(T.minim) + '" aria-label="' + esc(T.minim) + '">' + IK.x + '</button></div>'
      + '<div class="ch-m" role="log" aria-live="polite" aria-relevant="additions"></div>'
      + '<div class="ch-m ch-help" hidden></div>'
      + '<div class="ch-st" role="status"></div><div class="ch-sr" aria-live="assertive"></div>'
      + '<div class="ch-hint ch-sug" aria-label="' + esc(T.hinty) + '" role="group"></div>'
      + '<form class="ch-f"><button type="button" class="ch-ib ch-spona" title="' + esc(T.priloha) + '" aria-label="' + esc(T.priloha) + '">' + IK.spona + '</button>'
      + '<input type="file" class="ch-in-z" multiple accept="image/jpeg,image/png,image/heic,.heic,.heif,application/pdf" hidden>'
      + '<input type="file" class="ch-in-p" accept="image/jpeg,image/png,image/heic,.heic,.heif" hidden>'
      + '<textarea rows="1" placeholder="' + esc(T.pole) + '" aria-label="' + esc(T.poleLbl) + '" enterkeyhint="send"></textarea><button type="submit" class="ch-send" title="' + esc(T.poslat) + '" aria-label="' + esc(T.poslat) + '">' + IK.poslat + '</button></form>'
      + '<div class="ch-menu" role="menu" hidden><button type="button" role="menuitem" data-m="z">' + esc(T.menuZprava) + '<small>' + esc(T.menuZpravaP) + '</small></button>'
      + '<button type="button" role="menuitem" data-m="p">' + esc(T.menuProuzek) + '<small>' + esc(T.menuProuzekP) + '</small></button></div>'
      + '<div class="ch-drop" aria-hidden="true"><b>' + esc(T.pustte) + '</b><span>' + esc(T.pustteP) + '</span></div>';
    document.body.appendChild(fab); document.body.appendChild(p);
    var m = p.querySelector(".ch-m"), help = p.querySelector(".ch-help"), f = p.querySelector("form"), ta = f.querySelector("textarea"),
      btn = f.querySelector(".ch-send"), stav = p.querySelector(".ch-st"), hlas = p.querySelector(".ch-sr"), hint = p.querySelector(".ch-hint"),
      vstup = f.querySelector(".ch-in-z"), vstupP = f.querySelector(".ch-in-p"), menu = p.querySelector(".ch-menu");
    var bezi = false, fronta = [];

    function rolovat() { m.scrollTop = m.scrollHeight; }
    function ohlas(t) { hlas.textContent = ""; setTimeout(function () { hlas.textContent = t; }, 50); }
    function bublina(kdo, text) {
      var d = document.createElement("div");
      d.className = "ch-b " + (kdo === "u" ? "ch-u" : "ch-a");
      if (kdo === "u") { d.textContent = text; }
      else d.innerHTML = md(rozdel(text).t);
      m.appendChild(d); rolovat(); return d;
    }
    function el(tag, cls, text) { var x = document.createElement(tag); if (cls) x.className = cls; if (text != null) x.textContent = text; return x; }
    function tlacitko(text, cls, fn) { var b = el("button", "ch-btn " + (cls || ""), text); b.type = "button"; b.onclick = fn; return b; }

    // --- prázdný stav a nápověda ---
    // nápovědy: jeden řádek klikacích vět přímo nad polem (návrhy ke stránce, k položce, volby od Clauda, jazyk)
    function hinty(seznam) {
      hint.innerHTML = "";
      (seznam || []).forEach(function (x) {
        var t = x.t || x, b = el("button", "", t); b.type = "button"; b.title = t;
        b.onclick = x.fn || function () { odeslat(t); };
        hint.appendChild(b);
      });
    }
    function vychoziHinty() {
      if (st.zpravy.length) { var posl = st.zpravy[st.zpravy.length - 1]; return hinty(posl.k === "a" ? rozdel(posl.t).v : []); }
      if (SRV.novy) return hinty([T.uvodStart, T.uvodData, { t: T.coUmis, fn: function () { ukazHelp("umi"); } }]);
      hinty((NAVRHY[strankaKlic()] || NAVRHY[""]).concat([{ t: T.coUmis, fn: function () { ukazHelp("umi"); } }]));
    }
    function prazdny() {
      var w = el("div", "ch-pr");
      if (SRV.novy) { w.appendChild(el("h3", "", T.uvodH)); w.appendChild(el("p", "", T.uvodP)); m.appendChild(w); return; }
      w.appendChild(el("h3", "", T.prazdnyH)); w.appendChild(el("p", "", T.prazdnyP));
      m.appendChild(w);
    }
    function ukazHelp(co) {
      var odkaz = location.pathname.replace(/[^/]*$/, "") + "how-it-works";
      help.innerHTML = "";
      var z = el("button", "ch-lnk", "‹ " + T.zpet); z.type = "button"; z.onclick = function () { help.hidden = true; m.hidden = false; ta.focus(); };
      help.appendChild(z);
      if (co === "umi") {
        var u = [T.umi1, T.umi2, T.umi3, T.umi6, T.umi4, T.umi5], n = [T.neumi1, T.neumi2, T.neumi3, T.neumi4, T.neumi5 + (SRV.tisnove || "112") + "."];
        help.insertAdjacentHTML("beforeend", "<h3>" + esc(T.umiH) + "</h3><ul>" + u.map(function (x) { return "<li>" + esc(x) + "</li>"; }).join("") + "</ul>"
          + "<h3>" + esc(T.neumiH) + "</h3><ul>" + n.map(function (x) { return "<li>" + esc(x) + "</li>"; }).join("") + "</ul>"
          + '<p class="muted">' + esc(T.umiPata) + ' <a href="' + esc(odkaz) + '">' + esc(T.umiPataOdkaz) + "</a></p>");
      } else {
        help.insertAdjacentHTML("beforeend", "<h3>" + esc(T.ocrH) + "</h3><p>" + esc(T.ocr1) + "</p><p>" + esc(T.ocr2) + "</p>");
        var c = "winget install --id tesseract-ocr.tesseract";
        help.appendChild(el("code", "", c));
        help.appendChild(tlacitko(T.kopirovat, "", function (e) { kopiruj(c, e.target); }));
        help.insertAdjacentHTML("beforeend", "<p>" + esc(T.ocr3) + "</p><p>" + esc(T.ocr4) + "</p>");
      }
      m.hidden = true; help.hidden = false; z.focus();
    }
    function kopiruj(t, b) { (navigator.clipboard ? navigator.clipboard.writeText(t) : Promise.reject()).then(function () { b.textContent = T.zkopirovano; }).catch(function () {}); }

    function vykresli() {
      m.innerHTML = "";
      if (!st.zpravy.length) prazdny();
      st.zpravy.forEach(function (z) { bublina(z.k, z.t); });
      vychoziHinty();
    }
    function otevri(ano) {
      st.otevreno = ano; uloz(); p.hidden = !ano; fab.hidden = ano;
      // minimalizované okno s rozběhnutým rozhovorem: tlačítko říká, že jde navázat
      fab.querySelector("span").textContent = !ano && st.zpravy.length ? T.fabDal : T.fab;
      if (ano) { vykresli(); ta.focus(); } else fab.focus();
    }
    fab.onclick = function () { otevri(true); };
    p.querySelector(".ch-zav").onclick = function () { otevri(false); };
    p.querySelector(".ch-umi").onclick = function () { ukazHelp("umi"); };
    p.addEventListener("keydown", function (e) { if (e.key === "Escape") otevri(false); });
    ta.addEventListener("input", function () { ta.style.height = "auto"; ta.style.height = Math.min(ta.scrollHeight + ta.offsetHeight - ta.clientHeight, 140) + "px"; });
    ta.addEventListener("keydown", function (e) { if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); f.requestSubmit(); } });
    f.onsubmit = function (e) { e.preventDefault(); var t = ta.value.trim(); if (t) odeslat(t); };

    // „Napište Claudovi „začneme““ apod. na stránce → odkaz, který otevře chat a větu pošle (jen tady, s běžícím chatem;
    // v překladech funguje taky – hledá jméno Claude a za ním větu v uvozovkách)
    var VETA = /(Claud\w*[^„“"”\n]{0,40}?)([„“"])([^„“”"\n]{2,60})([“”"])/;
    function pripojVety() {
      var koren = document.querySelector("main") || document.body, uzly = [];
      var w = document.createTreeWalker(koren, NodeFilter.SHOW_TEXT, { acceptNode: function (n) {
        return n.parentElement && !n.parentElement.closest(".ch-p,.ch-dlg,script,style,button,a,textarea,code") && VETA.test(n.nodeValue)
          ? NodeFilter.FILTER_ACCEPT : NodeFilter.FILTER_REJECT; } });
      while (w.nextNode()) uzly.push(w.currentNode);
      uzly.forEach(function (n) {
        var x = n.nodeValue.match(VETA), od = x.index + x[1].length, veta = x[3];
        var zbytek = n.splitText(od); zbytek.nodeValue = zbytek.nodeValue.slice(x[2].length + veta.length + x[4].length);
        var b = el("button", "ev-rekni", x[2] + veta + x[4]); b.type = "button"; b.title = T.napsat;
        b.onclick = function () { if (p.hidden) otevri(true); help.hidden = true; m.hidden = false; odeslat(veta); };
        n.parentNode.insertBefore(b, zbytek);
      });
    }
    pripojVety();
    document.addEventListener("evido-nova", function () { pripojVety(); });

    // --- odeslání zprávy ---
    function odeslat(text, soubor, karta) {
      if (bezi) { fronta.push([text, soubor, karta]); return; }
      if (!st.zpravy.length) m.innerHTML = "";
      help.hidden = true; m.hidden = false;
      var kontext = { titulek: strankaNazev(), jazyk: JAZYK };
      hinty([]);
      bezi = true; btn.disabled = true; ta.value = ""; ta.style.height = "";
      m.querySelectorAll(".ch-card.navrh .ch-akce").forEach(function (a) { var k = a.closest(".ch-card"); a.replaceWith(el("p", "muted", T.neprov)); k.classList.add("hotova"); });
      st.zpravy.push({ k: "u", t: text }); uloz(); bublina("u", text);
      stav.textContent = T.premysli;
      var odp = "", bubl = null, zmena = false, karty = [];
      function hotovo() {
        bezi = false; btn.disabled = false; stav.textContent = "";
        if (bubl) bubl.removeAttribute("aria-busy");
        if (odp) { st.zpravy.push({ k: "a", t: odp }); uloz(); }
        karty.forEach(kartaNavrhu);
        if (!karty.length) vychoziHinty();
        if (karta) karta.hotovo();
        if (zmena) {
          var r = el("div", "ch-r"); r.appendChild(el("span", "", T.zmena)); r.appendChild(tlacitko(T.obnovit, "", function () { location.reload(); }));
          m.appendChild(r);
        }
        rolovat();
        if (fronta.length) { var dalsi = fronta.shift(); setTimeout(function () { odeslat.apply(null, dalsi); }, 0); }
        else if (!m.querySelector(".ch-card.navrh:not(.hotova)")) ta.focus();
      }
      function chyba(t) { var d = el("div", "ch-e", t); m.appendChild(d); rolovat(); }
      function udalost(u) {
        if (u.typ === "text") {
          if (!bubl) { bubl = bublina("a", ""); bubl.setAttribute("aria-busy", "true"); }
          odp += u.text; bubl.innerHTML = md(rozdel(odp).t); stav.textContent = T.pise;
        } else if (u.typ === "novy_blok") {
          if (odp && !/\n\n$/.test(odp)) odp += "\n\n";
        } else if (u.typ === "stav") {
          stav.textContent = u.text;
        } else if (u.typ === "chyba") {
          chyba(u.text);
        } else if (u.typ === "navrh") {
          karty.push(u.karta);
        } else if (u.typ === "konec") {
          if (u.relace) { st.relace = u.relace; uloz(); }
          zmena = !!u.zmena;
        }
        rolovat();
      }
      fetch("/api/chat", {
        method: "POST", headers: { "Content-Type": "application/json", "X-Evido": "1" },
        body: JSON.stringify({ zprava: text, relace: st.relace || "", kontext: kontext, soubor: soubor || "" })
      }).then(function (r) {
        if (!r.ok || !r.body) throw new Error(r.status);
        var rd = r.body.getReader(), dek = new TextDecoder(), buf = "";
        function cti() {
          return rd.read().then(function (x) {
            if (x.done) return;
            buf += dek.decode(x.value, { stream: true });
            var casti = buf.split("\n\n"); buf = casti.pop();
            casti.forEach(function (c) { if (c.indexOf("data: ") === 0) { try { udalost(JSON.parse(c.slice(6))); } catch (e) {} } });
            return cti();
          });
        }
        return cti();
      }).catch(function () { chyba(T.spojeni); }).then(hotovo);
    }

    // --- karta návrhu (Claude navrhne, uživatel rozhodne, server provede) ---
    function post(url, data) {
      return fetch(url, { method: "POST", headers: { "Content-Type": "application/json", "X-Evido": "1" }, body: JSON.stringify(data) })
        .then(function (r) { return r.json(); });
    }
    function kartaNavrhu(k) {
      var c = el("div", "ch-card navrh" + (k.pozor ? " pozor" : "")); c.setAttribute("role", "group");
      var hid = "chk-" + k.id; c.setAttribute("aria-labelledby", hid);
      var h = el("h4", "", k.nadpis); h.id = hid; c.appendChild(h);
      k.radky.forEach(function (r) { c.appendChild(el("p", "", r)); });
      c.appendChild(el("p", "muted", k.dusledek));
      var a = el("div", "ch-akce");
      var ano = tlacitko(k.hlavni, "pri", function () { rozhodni(true); }), ne = tlacitko(k.vedlejsi, "", function () { rozhodni(false); });
      ano.setAttribute("aria-label", k.hlavni);
      [ano, ne].forEach(function (b) { b.setAttribute("aria-disabled", "true"); });
      if (k.pozor) { a.appendChild(ne); a.appendChild(ano); } else { a.appendChild(ano); a.appendChild(ne); }
      c.appendChild(a); m.appendChild(c); rolovat();
      setTimeout(function () { [ano, ne].forEach(function (b) { b.removeAttribute("aria-disabled"); }); }, 1000);   // proti omylu
      ohlas(T.ceka + k.nadpis.replace(/^[^:]*:\s*/, "") + ".");
      function vysledek(r) {
        var t = r.chyba ? T.nepovedlo + r.chyba.replace(/^Nepovedlo se:\s*/, "") : r.text;
        var w = el("div", "ch-akce"); w.appendChild(el("p", r.chyba ? "" : "muted", t));
        if (r.zpet) w.appendChild(tlacitko(T.vratit, "tichy", function () {
          post("/api/akce/zpet", { id: k.id }).then(function (x) { w.replaceWith(el("p", "muted", x.chyba || x.text)); stav.textContent = ""; ohlas(x.chyba || x.text); });
        }));
        a.replaceWith(w); a = w; c.classList.add("hotova"); ohlas(t); ta.focus();
      }
      function rozhodni(jo) {
        if (ano.getAttribute("aria-disabled") === "true") return;
        post("/api/akce", { id: k.id, rozhodnuti: jo ? "ano" : "ne" }).then(vysledek).catch(function () { vysledek({ chyba: T.spojeni }); });
      }
    }

    // --- nahrání zprávy ---
    // sponka → menu: zpráva od lékaře (začernění) nebo močový proužek (odečet barev bez Clauda)
    var spona = p.querySelector(".ch-spona");
    spona.setAttribute("aria-haspopup", "menu"); spona.setAttribute("aria-expanded", "false");
    function menuZavri(fokus) { menu.hidden = true; spona.setAttribute("aria-expanded", "false"); if (fokus) spona.focus(); }
    spona.onclick = function () {
      if (!menu.hidden) return menuZavri();
      menu.hidden = false; spona.setAttribute("aria-expanded", "true"); menu.querySelector("button").focus();
    };
    menu.addEventListener("keydown", function (e) {
      var b = Array.prototype.slice.call(menu.querySelectorAll("button")), i = b.indexOf(document.activeElement);
      if (e.key === "Escape") { e.preventDefault(); e.stopPropagation(); menuZavri(true); }
      else if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); b[(i + (e.key === "ArrowDown" ? 1 : b.length - 1)) % b.length].focus(); }
      else if (e.key === "Tab") menuZavri();
    });
    document.addEventListener("click", function (e) { if (!menu.hidden && !menu.contains(e.target) && !spona.contains(e.target)) menuZavri(); });
    menu.onclick = function (e) {
      var b = e.target.closest("button"); if (!b) return;
      menuZavri(); (b.getAttribute("data-m") === "p" ? vstupP : vstup).click();
    };
    vstupP.onchange = function () { if (vstupP.files[0]) prouzek(vstupP.files[0]); vstupP.value = ""; };
    vstup.onchange = function () { Array.prototype.forEach.call(vstup.files, nahraj); vstup.value = ""; };
    var hloubka = 0;
    p.addEventListener("dragenter", function (e) { if (e.dataTransfer && Array.prototype.indexOf.call(e.dataTransfer.types, "Files") >= 0) { e.preventDefault(); hloubka++; p.classList.add("tah"); } });
    p.addEventListener("dragover", function (e) { if (p.classList.contains("tah")) e.preventDefault(); });
    p.addEventListener("dragleave", function () { if (--hloubka <= 0) { hloubka = 0; p.classList.remove("tah"); } });
    p.addEventListener("drop", function (e) {
      if (!p.classList.contains("tah")) return;
      e.preventDefault(); hloubka = 0; p.classList.remove("tah");
      Array.prototype.forEach.call(e.dataTransfer.files, nahraj);
    });
    var poradi = 0;
    function nahraj(soubor) {
      if (!st.zpravy.length && m.querySelector(".ch-pr")) m.innerHTML = "";
      help.hidden = true; m.hidden = false;
      var cislo = ++poradi, druh = /pdf$/i.test(soubor.type) || /\.pdf$/i.test(soubor.name) ? T.pdf : T.fotka;
      var c = el("div", "ch-card soubor"), h = el("h4", "", T.souborN + " " + cislo + " (" + druh + ")"), telo = el("div");
      c.appendChild(h); c.appendChild(telo); m.appendChild(c); rolovat();
      var zid = "";
      function stavKarty(text, bar, akce, varovani) {
        telo.innerHTML = ""; telo.style.display = "flex"; telo.style.flexDirection = "column"; telo.style.gap = "8px";
        if (text) telo.appendChild(el("p", "", text));
        if (bar) { var b = el("div", "ch-bar" + (bar === "det" ? " det" : "")); b.appendChild(el("i")); telo.appendChild(b); }
        (varovani || []).forEach(function (v) { telo.appendChild(v); });
        if (akce && akce.length) { var a = el("div", "ch-akce"); akce.forEach(function (x) { a.appendChild(x); }); telo.appendChild(a); }
        rolovat();
        return telo.querySelector(".ch-bar i");
      }
      var bar = stavKarty(T.nahravam, "det", [tlacitko(T.zrusit, "", function () { xhr.abort(); })]);
      var xhr = new XMLHttpRequest();
      xhr.open("POST", "/api/nahrat");
      xhr.setRequestHeader("Content-Type", "application/octet-stream"); xhr.setRequestHeader("X-Evido", "1");
      xhr.upload.onprogress = function (e) { if (e.lengthComputable && bar) { bar.style.width = Math.round(100 * e.loaded / e.total) + "%"; if (e.loaded >= e.total) stavKarty(T.zacernuji, "ind"); } };
      xhr.onload = function () { var r = {}; try { r = JSON.parse(xhr.responseText); } catch (e) {} vysledek(r); };
      xhr.onerror = function () { vysledek({ chyba: T.chybaSoubor }); };
      xhr.onabort = function () { c.remove(); };
      xhr.send(soubor);
      function vysledek(r) {
        if (r.chyba || !r.id) { stavKarty("", null, [tlacitko(T.zavrit, "", function () { c.remove(); })], [el("p", "ch-varov", r.chyba || T.chybaSoubor)]); return; }
        zid = r.id;
        if (r.stav === "chybi_ocr") {
          stavKarty("", null, [tlacitko(T.jakOcr, "pri", function () { ukazHelp("ocr"); }),
            tlacitko(T.zkusit, "", function () { stavKarty(T.zacernuji, "ind"); post("/api/zpracovat", { id: zid }).then(vysledek); }),
            tlacitko(T.zrusit, "", function () { post("/api/nezpracovat", { id: zid }); stavKarty(T.nezprac); })], [el("p", "ch-varov", T.chybiOcr)]);
          return;
        }
        var var_ = [];
        (r.varovani || []).forEach(function (v) {
          if (v.indexOf("jazyky:") === 0) var_.push(el("p", "ch-varov", T.jazyky));
          if (v === "jmeno") {
            var w = el("div", "ch-varov"); w.appendChild(el("p", "", T.jmeno));
            var cmd = "python -I -X utf8 .claude/skills/evido/tools/zacernit.py nastavit";
            w.appendChild(tlacitko(T.kopirovat, "tichy", function (e) { kopiruj(cmd, e.target); })); var_.push(w);
          }
        });
        c.classList.add("ceka");
        var souhrn = el("p", "muted", T.zakryto + r.souhrn.replace(/^zakryto:\s*/, ""));
        stavKarty(T.cekaKontrola, null, [tlacitko(T.zkontrolovat, "pri", function () { kontrola([r], function (v) { hotovaKontrola(v[r.id] || ""); }); })], var_.concat([souhrn]));
        ohlas(T.cekaKontrola);
      }
      function hotovaKontrola(vysl) {
        c.classList.remove("ceka");
        if (vysl === "ne") { stavKarty(T.nezprac); return; }   // na serveru to vyřídil průvodce
        if (vysl !== "ok") return;
        stavKarty(T.cte, "ind");
        odeslat(T.zpracuj, zid, { hotovo: function () {
          var l = el("a", "ch-lnk", T.zobrazit); l.href = location.pathname.replace(/[^/]*$/, "") + "reports";
          stavKarty(T.hotovo, null, [l]);
        } });
      }
    }

    // --- močový proužek z fotky: odečet na serveru bez Clauda (prouzek_foto.py), uživatel opraví a potvrdí ---
    var CHYBY_PROUZKU = [[/^Podklad je světlý/, "chPodklad"], [/^Proužek jsem na fotce nenašel/, "chProuzek"],
      [/^(Stupnici výrobce|Na proužku jsem nerozeznal)/, "chStupnice"], [/^Fotka je přesvětlená/, "chPresvetleno"], [/^Nejde poznat/, "chKonec"]];
    function textServeru(t) { for (var i = 0; i < CHYBY_PROUZKU.length; i++) if (CHYBY_PROUZKU[i][0].test(t)) return T[CHYBY_PROUZKU[i][1]]; return t; }
    function prouzek(soubor) {
      if (!st.zpravy.length && m.querySelector(".ch-pr")) m.innerHTML = "";
      help.hidden = true; m.hidden = false;
      var c = el("div", "ch-card soubor"), telo = el("div");
      telo.style.display = "flex"; telo.style.flexDirection = "column"; telo.style.gap = "8px";
      c.appendChild(el("h4", "", T.prouzekH)); c.appendChild(telo); m.appendChild(c);
      function obsah(uzly) { telo.innerHTML = ""; uzly.forEach(function (u) { if (u) telo.appendChild(u); }); rolovat(); }
      function bar() { var b = el("div", "ch-bar"); b.appendChild(el("i")); return b; }
      function obrazek(id) {
        var a = el("a"); a.href = "/api/prouzek/nahled/" + encodeURIComponent(id) + "?t=" + Date.now(); a.target = "_blank"; a.rel = "noopener"; a.title = T.vetsi;
        var i = el("img", "ch-pr-img"); i.src = a.href; i.alt = T.kontrolniObr; a.appendChild(i); return a;
      }
      function chybaKarty(t) { var x = telo.querySelector(".ch-pr-ch") || el("p", "ch-varov ch-pr-ch"); x.textContent = t; telo.insertBefore(x, telo.lastChild); ohlas(t); }
      function akce(seznam) { var a = el("div", "ch-akce"); seznam.forEach(function (x) { a.appendChild(x); }); return a; }
      obsah([el("p", "", T.ctuBarvy), bar()]);
      var xhr = new XMLHttpRequest();
      xhr.open("POST", "/api/prouzek");
      xhr.setRequestHeader("Content-Type", "application/octet-stream"); xhr.setRequestHeader("X-Evido", "1");
      xhr.onload = function () { var r = {}; try { r = JSON.parse(xhr.responseText); } catch (e) {} hotovo(r); };
      xhr.onerror = function () { hotovo({ chyba: T.chybaSoubor }); };
      xhr.send(soubor);
      function hotovo(r) {
        if (r.chyba || !r.polozky) {
          obsah([el("p", "ch-varov", textServeru(r.chyba || T.chybaSoubor)), r.nahled && r.id ? obrazek(r.id) : null,
            el("p", "muted", T.jakFotit), akce([tlacitko(T.zavrit, "", function () { c.remove(); })])]);
          ohlas(textServeru(r.chyba || T.chybaSoubor));
          return;
        }
        c.classList.add("ceka");
        var nejiste = r.polozky.some(function (x) { return !x.jiste; });
        var tab = el("div", "ch-pr-t"), vyber = {};
        r.polozky.forEach(function (x, i) {
          var idp = "ch-pr-" + r.id + "-" + i, l = el("label", "", x.nazev); l.htmlFor = idp;
          if (!x.jiste) { l.appendChild(document.createTextNode(" ")); l.appendChild(el("span", "nej-t", T.nejiste)); }
          var s = el("select", x.jiste ? "" : "nej"); s.id = idp;
          x.moznosti.forEach(function (o) { var op = el("option", "", o[1]); op.value = o[0]; if (o[0] === x.hodnota) op.selected = true; s.appendChild(op); });
          var nic = el("option", "", T.necitelne); nic.value = ""; s.appendChild(nic);
          if (!x.hodnota) s.value = "";
          vyber[x.klic] = s; tab.appendChild(l); tab.appendChild(s);
        });
        var d = el("div", "ch-pr-d"), dl = el("label", "", T.datumOdberu), di = el("input"); di.type = "date"; di.value = r.datum || ""; di.id = "ch-pr-d-" + r.id; dl.htmlFor = di.id;
        d.appendChild(dl); d.appendChild(di);
        var varov = (r.varovani || []).map(function (v) { return el("p", "ch-varov", textServeru(v)); });
        var zapsat = tlacitko(T.zapsatLab, "pri", function () {
          if (zapsat.getAttribute("aria-disabled") === "true") return;
          var h = {}; Object.keys(vyber).forEach(function (k) { h[k] = vyber[k].value; });
          zapsat.setAttribute("aria-disabled", "true");
          post("/api/prouzek/zapsat", { id: r.id, datum: di.value, hodnoty: h }).then(function (x) {
            if (x.chyba) { zapsat.removeAttribute("aria-disabled"); chybaKarty(x.chyba); return; }
            c.classList.remove("ceka");
            var a = [tlacitko(T.vysvetlit, "pri", function () { odeslat(T.vysvetlitMsg); })];
            if (x.zpet) a.push(tlacitko(T.vratit, "", function () {
              post("/api/akce/zpet", { id: "prouzek_" + r.id }).then(function (y) { obsah([el("p", "muted", y.chyba || y.text)]); ohlas(y.chyba || y.text); });
            }));
            obsah([el("p", "", T.zapsanoLab), akce(a)]); ohlas(T.zapsanoLab);
          }).catch(function () { zapsat.removeAttribute("aria-disabled"); chybaKarty(T.spojeni); });
        });
        obsah([obrazek(r.id), el("p", "", nejiste ? T.prouzekKontrola : T.prouzekOk)].concat(varov,
          [tab, d, el("p", "muted", T.prouzekSoukromi), akce([zapsat, tlacitko(T.zrusit, "", function () { c.remove(); })])]));
        ohlas(nejiste ? T.prouzekKontrola : T.prouzekOk);
      }
    }

    // --- dialog kontroly začernění (+ ruční dočernění) ---
    // Průvodce kontrolou: všechny čekající zprávy v jednom okně (Fluent 2: Předchozí / Další, na konci jedno
    // potvrzení). Krok = strana zprávy. U víc zpráv jde každou vynechat zaškrtnutím; „Schválit vše“ až po prohlédnutí
    // všech stran zpráv, které se zpracují. hotovo({id: "ok"|"ne"}) – nebo {} po zavření křížkem (rozhodne se později).
    function kontrola(zpravy, hotovo) {
      var kroky = [], k = 0, videno = {}, vynech = {}, rezim = "", obdelniky = [], ukladani = Promise.resolve(), casovace = {};
      zpravy.forEach(function (r, zi) { r.strany.forEach(function (_, si) { kroky.push({ z: zi, s: si }); }); });
      var vice = zpravy.length > 1;
      function akt() { var x = kroky[k]; return { r: zpravy[x.z], s: zpravy[x.z].strany[x.s], zi: x.z, si: x.s }; }
      // výběr zakrytí na fotkách: návrhy programu (zapnuté) jde vypnout, vlastní obdélníky přidat; kopii kreslí server
      function ulozVyber(rid, s) {
        var klic = rid + "/" + s.n;
        clearTimeout(casovace[klic]);
        casovace[klic] = setTimeout(function () {
          delete casovace[klic];
          var zap = {}; s.navrhy.forEach(function (x) { zap[x.id] = !!x.zap; });
          ukladani = ukladani.then(function () { return post("/api/vyber", { id: rid, strana: s.n, zap: zap, vlastni: s.vlastni }); })
            .then(function (x) { if (x && x.chyba) alertMsg(x.chyba); }).catch(function () { alertMsg(T.spojeni); });
        }, 250);
      }
      function hotovoUkladani() {   // odložená uložení poslat hned a počkat na všechna
        Object.keys(casovace).forEach(function (klic) {
          clearTimeout(casovace[klic]); delete casovace[klic];
          var id = klic.split("/")[0], n = +klic.split("/")[1], r = zpravy.filter(function (z) { return z.id === id; })[0];
          var s = r && r.strany.filter(function (x) { return x.n === n; })[0]; if (!s) return;
          var zap = {}; s.navrhy.forEach(function (x) { zap[x.id] = !!x.zap; });
          ukladani = ukladani.then(function () { return post("/api/vyber", { id: id, strana: n, zap: zap, vlastni: s.vlastni }); });
        });
        return ukladani;
      }
      function vyberStrany(w, rid, s) {
        var vr = el("div", "ch-vrstva"); w.appendChild(vr);
        function pct(b) { return "left:" + b[0] * 100 + "%;top:" + b[1] * 100 + "%;width:" + b[2] * 100 + "%;height:" + b[3] * 100 + "%"; }
        function krabice() {
          vr.innerHTML = "";
          s.navrhy.forEach(function (x) {
            var b = el("button", "ch-box" + (x.zap ? " zap" : "")); b.type = "button"; b.style.cssText = pct(x.box);
            b.setAttribute("aria-pressed", x.zap ? "true" : "false"); b.title = x.zap ? T.zakrytoBox : T.odkrytoBox; b.setAttribute("aria-label", b.title);
            b.onclick = function (e) { e.stopPropagation(); x.zap = !x.zap; krabice(); ulozVyber(rid, s); vr.querySelectorAll(".ch-box")[s.navrhy.indexOf(x)].focus(); };
            vr.appendChild(b);
          });
          s.vlastni.forEach(function (o, j) {
            var b = el("button", "ch-box zap vl"); b.type = "button"; b.style.cssText = pct(o); b.title = T.vlastniBox; b.setAttribute("aria-label", T.vlastniBox);
            b.onclick = function (e) { e.stopPropagation(); s.vlastni.splice(j, 1); krabice(); ulozVyber(rid, s); };
            vr.appendChild(b);
          });
        }
        krabice();
        var zac = null, tah = null;
        function bod(e) { var b = vr.getBoundingClientRect(); return [Math.min(Math.max((e.clientX - b.left) / b.width, 0), 1), Math.min(Math.max((e.clientY - b.top) / b.height, 0), 1)]; }
        vr.addEventListener("pointerdown", function (e) { if (e.target !== vr) return; zac = bod(e); vr.setPointerCapture(e.pointerId); tah = el("div", "ch-tah"); vr.appendChild(tah); });
        vr.addEventListener("pointermove", function (e) {
          if (!zac) return; var b = bod(e);
          tah.dataset.o = JSON.stringify([Math.min(zac[0], b[0]), Math.min(zac[1], b[1]), Math.abs(b[0] - zac[0]), Math.abs(b[1] - zac[1])]);
          tah.style.cssText = pct(JSON.parse(tah.dataset.o));
        });
        vr.addEventListener("pointerup", function () {
          if (!zac) return; var o = tah.dataset.o ? JSON.parse(tah.dataset.o) : null; zac = null; tah.remove();
          if (o && o[2] > 0.004 && o[3] > 0.004) { s.vlastni.push(o); krabice(); ulozVyber(rid, s); }
        });
      }
      var d = document.createElement("dialog"); d.className = "ch-dlg"; d.setAttribute("aria-labelledby", "ch-dlg-h");
      d.innerHTML = '<div class="ch-dh"><h2 id="ch-dlg-h">' + esc(T.dlgH) + '</h2><span class="ch-dpos"></span>'
        + '<button type="button" class="ch-ib ch-dzav" aria-label="' + esc(T.pozdeji) + '" title="' + esc(T.pozdeji) + '">' + IK.x + '</button></div>'
        + '<div class="ch-db"><div class="ch-dl"><div class="ch-dlinfo" aria-live="polite"></div><details class="ch-dlnap" open><summary>' + esc(T.naCo) + '</summary><p>' + esc(T.naCoSeznam) + '</p><p class="muted">' + esc(T.mohl) + '</p>'
        + '<p class="muted ch-sr">' + esc(T.mys) + '</p></details></div>'
        // nástroje obrázku nad fotkou (Fluent 2 Toolbar): otočit, zvětšení | skrýt návrhy; dole jen rozhodnutí
        + '<div class="ch-dp"><div class="ch-dnav" role="toolbar" aria-label="' + esc(T.nastroje) + '">'
        + '<button type="button" class="ch-ib ch-otL" aria-label="' + esc(T.otocitL) + '" title="' + esc(T.otocitL) + '">' + IK.otL + '</button>'
        + '<button type="button" class="ch-ib ch-otP" aria-label="' + esc(T.otocitP) + '" title="' + esc(T.otocitP) + '">' + IK.otP + '</button>'
        + '<span class="ch-sep" aria-hidden="true"></span>'
        + '<button type="button" class="ch-ib ch-zm" aria-label="' + esc(T.zmensit) + '" title="' + esc(T.zmensit) + ' (−)">' + IK.minus + '</button>'
        + '<span class="ch-zw"><button type="button" class="ch-btn tichy ch-zoom" aria-haspopup="menu" aria-expanded="false" aria-controls="ch-zmenu"><span class="ch-zt"></span>'
        + '<svg class="ch-sip" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 9l6 6 6-6"/></svg></button>'
        + '<div class="ch-menu ch-zmenu" id="ch-zmenu" role="menu" aria-label="' + esc(T.zVel) + '" hidden>'
        + [["0", T.zOkno], ["-1", T.zSirce], ["0.5", "50 %"], ["1", T.z100], ["2", "200 %"]].map(function (x) {
            return '<button type="button" role="menuitemradio" aria-checked="false" tabindex="-1" data-z="' + x[0] + '"><svg class="ch-ck" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>' + esc(x[1]) + '</button>'
              + (x[0] === "-1" ? '<span class="ch-zsep" role="separator"></span>' : ""); }).join("")
        + '</div></span>'
        + '<button type="button" class="ch-ib ch-zv" aria-label="' + esc(T.zvetsit) + '" title="' + esc(T.zvetsit) + ' (+)">' + IK.plus + '</button><span class="sp"></span>'
        + '<button type="button" class="ch-ib ch-oko" aria-pressed="false"></button></div>'
        + '<div class="ch-dv" tabindex="0"></div></div></div>'
        + '<div class="ch-df"></div>';
      document.body.appendChild(d);
      var dv = d.querySelector(".ch-dv"), df = d.querySelector(".ch-df"), pos = d.querySelector(".ch-dpos"), zoom = d.querySelector(".ch-zoom");
      function zavri(vysl) { hotovoUkladani().then(function () { d.close(); d.remove(); hotovo(vysl); }); }
      d.querySelector(".ch-dzav").onclick = function () { zavri({}); };
      d.addEventListener("cancel", function (e) { e.preventDefault(); if (rezim) { rezim = ""; ukaz(); } else zavri({}); });
      // otočení strany o 90° (OCR fotku občas postaví špatně); zakrytí se otočí s ní – jen u fotek s výběrem
      function otocit(smer) {
        var a = akt();
        if (a.s.typ !== "obraz" || !a.s.navrhy || otaci) return;
        otaci = true; d.querySelector(".ch-otL").disabled = d.querySelector(".ch-otP").disabled = true;
        hotovoUkladani().then(function () { return post("/api/otocit", { id: a.r.id, strana: a.s.n, smer: smer }); }).then(function (x) {
          if (x.chyba) return alertMsg(x.chyba);
          var ot = smer === 1 ? function (b) { return [1 - b[1] - b[3], b[0], b[3], b[2]]; } : function (b) { return [b[1], 1 - b[0] - b[2], b[3], b[2]]; };
          a.s.navrhy.forEach(function (n) { n.box = ot(n.box); });
          a.s.vlastni = a.s.vlastni.map(ot);
          ukaz();
        }).catch(function () { alertMsg(T.spojeni); }).then(function () {
          otaci = false; d.querySelector(".ch-otL").disabled = d.querySelector(".ch-otP").disabled = false;
        });
      }
      var otaci = false;
      var vybranyText = "";
      function priVyberu() {
        if (!d.isConnected) return document.removeEventListener("selectionchange", priVyberu);
        var v = window.getSelection(), t = String(v || "").trim();
        if (t && v.anchorNode && dv.contains(v.anchorNode)) vybranyText = t;
      }
      document.addEventListener("selectionchange", priVyberu);
      var oko = d.querySelector(".ch-oko");
      function okoStav() {
        var skryto = dv.classList.contains("bez-boxu"), t = skryto ? T.ukazatNavrhy : T.skrytNavrhy;
        oko.innerHTML = skryto ? IK.okoNe : IK.oko; oko.title = t; oko.setAttribute("aria-label", T.skrytNavrhy); oko.setAttribute("aria-pressed", skryto ? "true" : "false");
      }
      // jen pro prohlížení fotky bez obdélníků – co se zakryje, se nemění; mezitím nejde kreslit
      oko.onclick = function () { dv.classList.toggle("bez-boxu"); okoStav(); };
      okoStav();
      d.querySelector(".ch-otL").onclick = function () { otocit(-1); };
      d.querySelector(".ch-otP").onclick = function () { otocit(1); };
      // „Přizpůsobit“ = celá strana vidět i na výšku (fotky z mobilu): výška obrázku podle volného místa v okně
      // zvětšení: zm = 0 → přizpůsobit oknu, jinak měřítko vůči skutečné velikosti (−/+ po ×1,25, 10–400 %)
      var zm = 0, zmAkt = 1, zmFit = 1;
      function prizpusob() {
        if (!d.isConnected) return window.removeEventListener("resize", prizpusob);
        var img = dv.querySelector(".ch-wrap img");
        if (!img) return;
        if (zm > 0) { img.style.maxHeight = ""; img.style.width = img.naturalWidth * zm + "px"; dv.classList.add("plna"); }
        else if (zm < 0) {   // přizpůsobit šířce: celá šířka okna, výška se posouvá (místo na posuvník)
          var cs2 = getComputedStyle(dv), sir = dv.clientWidth - parseFloat(cs2.paddingLeft) - parseFloat(cs2.paddingRight);
          if (img.naturalHeight * sir / img.naturalWidth > dv.clientHeight && dv.scrollHeight <= dv.clientHeight) sir -= 17;
          img.style.maxHeight = ""; img.style.width = Math.min(sir, img.naturalWidth * 4) + "px"; dv.classList.add("plna");
        }
        else {
          img.style.width = ""; dv.classList.remove("plna");
          var cs = getComputedStyle(dv), zbyva = dv.clientHeight - parseFloat(cs.paddingTop) - parseFloat(cs.paddingBottom);
          [].forEach.call(dv.children, function (c) { if (!c.classList.contains("ch-wrap")) zbyva -= c.offsetHeight + 8; });
          img.style.maxHeight = Math.max(240, zbyva) + "px";
        }
        if (img.naturalWidth) { zmAkt = img.getBoundingClientRect().width / img.naturalWidth; if (!zm) zmFit = zmAkt; zoomText();
          d.querySelector(".ch-zv").disabled = zmAkt >= 3.99; d.querySelector(".ch-zm").disabled = zmAkt <= Math.min(0.1, zmFit) + 0.001; }
      }
      // čtečka: jméno tlačítka začíná tím, co je vidět (WCAG 2.5.3); změnu oznámí živá oblast
      var zoomSr = el("span", "ch-sr"); zoomSr.setAttribute("aria-live", "polite"); zoom.after(zoomSr);
      // v klidu název režimu („Přizpůsobit“, „Šířka“), po −/+ nebo pevné volbě procento; zaškrtnutá položka nabídky
      var zt = zoom.querySelector(".ch-zt"), zmenu = d.querySelector(".ch-zmenu"), zpol = function () { return Array.prototype.slice.call(zmenu.querySelectorAll("button")); };
      function zoomText() {
        var p = zm === 0 ? T.prizpusobit : zm < 0 ? T.zSirka : Math.round(zm * 100) + " %";
        zpol().forEach(function (b) { b.setAttribute("aria-checked", String(+b.dataset.z === zm)); });
        zoom.setAttribute("aria-label", T.zVel + ": " + (zm === 0 ? T.zOkno : zm < 0 ? T.zSirce : p));
        if (zt.textContent === p) return; var bylo = zt.textContent; zt.textContent = p; if (bylo) zoomSr.textContent = p;
      }
      function zmZavri(f) { zmenu.hidden = true; zoom.setAttribute("aria-expanded", "false"); if (f) zoom.focus(); }
      function zmOtevri() { zmenu.hidden = false; zoom.setAttribute("aria-expanded", "true"); (zpol().filter(function (b) { return b.getAttribute("aria-checked") === "true"; })[0] || zpol()[0]).focus(); }
      zoom.addEventListener("keydown", function (e) { if (e.key === "ArrowDown") { e.preventDefault(); zmOtevri(); } });
      zmenu.addEventListener("keydown", function (e) {
        var b = zpol(), i = b.indexOf(document.activeElement);
        if (e.key === "ArrowDown") b[(i + 1) % b.length].focus(); else if (e.key === "ArrowUp") b[(i + b.length - 1) % b.length].focus();
        else if (e.key === "Home") b[0].focus(); else if (e.key === "End") b[b.length - 1].focus();
        else if (e.key === "Escape") zmZavri(true); else if (e.key === "Tab") { zmZavri(); return; } else return;
        e.preventDefault(); e.stopPropagation();
      });
      zmenu.onclick = function (e) { var b = e.target.closest("button"); if (!b) return; zm = +b.dataset.z; zmZavri(true); prizpusob(); };
      d.addEventListener("click", function (e) { if (!zmenu.hidden && !e.target.closest(".ch-zw")) zmZavri(); });
      function krok(f) {
        if (!dv.querySelector(".ch-wrap img")) return;
        var n = Math.min(4, Math.max(Math.min(0.1, zmFit), zmAkt * f));
        var t = zmFit * 0.03;   // přichytit na „přizpůsobit“ jen při skutečném přechodu přes něj
        zm = (zmAkt > zmFit + t && n < zmFit - t) || (zmAkt < zmFit - t && n > zmFit + t) ? 0
          : (zmAkt > 1.03 && n < 0.97) || (zmAkt < 0.97 && n > 1.03) || Math.abs(n - 1) < 0.03 ? 1 : n;   // zastávky: přizpůsobit a 100 %
        prizpusob();
      }
      window.addEventListener("resize", prizpusob);
      zoom.onclick = function () { if (zmenu.hidden) zmOtevri(); else zmZavri(); };
      d.querySelector(".ch-zm").onclick = function () { krok(0.8); };
      d.querySelector(".ch-zv").onclick = function () { krok(1.25); };
      d.addEventListener("keydown", function (e) {   // klávesy +/− v celém okně (jako v okně originálu), ne při psaní
        if (e.ctrlKey || e.metaKey || e.altKey || /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName) || !dv.querySelector(".ch-wrap img")) return;
        if (e.key === "+" || e.key === "=") { krok(1.25); e.preventDefault(); } else if (e.key === "-") { krok(0.8); e.preventDefault(); }
        else if (e.key === "0" || e.key === "1") { zm = +e.key; prizpusob(); e.preventDefault(); }   // 0 = přizpůsobit oknu, 1 = 100 %
      });
      function url(r, s) { return "/api/nahled/" + encodeURIComponent(r.id) + "/" + s.n + "?t=" + Date.now(); }
      function jit(o) { if (k + o >= 0 && k + o < kroky.length) { k += o; rezim = ""; ukaz(); dv.focus(); } }
      // potřebné kroky = strany zpráv, které se zpracují
      function potreba() { return kroky.filter(function (x) { return !vynech[x.z]; }); }
      function ukaz() {
        var a = akt(), r = a.r, s = a.s; videno[k] = true; obdelniky = [];
        pos.textContent = (vice ? T.zpravaN + (a.zi + 1) + T.ze + zpravy.length + " · " : "") + T.strana + (a.si + 1) + T.ze + r.strany.length;
        d.querySelector(".ch-dnav").style.display = s.typ === "obraz" ? "" : "none";
        d.querySelector(".ch-otL").hidden = d.querySelector(".ch-otP").hidden = oko.hidden = d.querySelector(".ch-sep").hidden = !(s.navrhy && !rezim);
        zoomText();
        dv.innerHTML = ""; var info = d.querySelector(".ch-dlinfo"); info.innerHTML = "";
        if (vynech[a.zi]) info.appendChild(el("p", "ch-varov", r.znovu ? T.vynechanaZnovu : T.vynechana));
        if (rezim) info.appendChild(el("p", "ch-dinfo", s.typ === "obraz" ? T.tahnete : T.oznacte));
        if (s.typ === "obraz" && s.navrhy && !rezim) {
          if (!vynech[a.zi]) info.appendChild(el("p", "ch-dinfo", s.navrhy.length || s.vlastni.length ? T.vyberInfo : T.vyberRucne));
          var w2 = el("div", "ch-wrap"), img2 = el("img"); img2.alt = T.strana + (a.si + 1); img2.draggable = false;
          img2.onload = prizpusob;
          img2.src = "/api/zaklad/" + encodeURIComponent(r.id) + "/" + s.n + "?t=" + Date.now(); w2.appendChild(img2); dv.appendChild(w2);
          vyberStrany(w2, r.id, s);
        } else if (s.typ === "obraz") {
          var w = el("div", "ch-wrap"), img = el("img"); img.alt = T.strana + (a.si + 1); img.addEventListener("load", prizpusob); img.src = url(r, s); w.appendChild(img); dv.appendChild(w);
          if (rezim) kresleni(w, img);
        } else {
          fetch(url(r, s), { cache: "no-store" }).then(function (x) { return x.text(); }).then(function (t) {
            var pre = el("pre"); pre.innerHTML = esc(t).replace(ZNACKY, function (z) { return "<mark>" + z + "</mark>"; }); dv.appendChild(pre);
          });
        }
        paticka();
      }
      function dokoncit(btn) {
        btn.setAttribute("aria-disabled", "true"); btn.textContent = T.ukladam;
        var vysl = {}, chyba = "";
        hotovoUkladani().then(function () {
          return zpravy.reduce(function (pr, r, zi) {
            return pr.then(function () {   // chyba u jedné zprávy nezastaví ostatní
              if (vynech[zi]) { vysl[r.id] = "ne"; return post("/api/nezpracovat", { id: r.id }); }
              var zle = function (txt) { vysl[r.id] = "chyba"; chyba = chyba || (zpravy.length > 1 ? T.zpravaN + (zi + 1) + ": " : "") + txt; };
              return post("/api/schvalit", { id: r.id }).then(function (x) { if (x.chyba) zle(x.chyba); else vysl[r.id] = "ok"; },
                function () { zle(T.spojeni); });
            });
          }, Promise.resolve());
        }).then(function () {
          if (chyba && !Object.keys(vysl).some(function (k) { return vysl[k] !== "chyba"; })) {
            Object.keys(vysl).forEach(function (k) { delete vysl[k]; }); alertMsg(chyba); paticka(); return;
          }
          d.close(); d.remove(); hotovo(vysl, chyba);   // část schválena; co nešlo, zůstane ke kontrole
          if (chyba && hotovo.length < 2) maly(T.ccNeslo, chyba);   // volající bez vlastního souhrnu
        }).catch(function () { alertMsg(T.spojeni); paticka(); });
      }
      // schválení kopie, na které není nic zakryté (všechny návrhy vypnuté, žádné vlastní) → potvrzení, výchozí je návrat
      function nicZakryto(dal) {
        var i = kroky.findIndex(function (x, j) {
          var r = zpravy[x.z]; if (vynech[x.z] || kroky.findIndex(function (y) { return y.z === x.z; }) !== j) return false;
          return r.strany.every(function (s) { return s.typ === "obraz" && s.navrhy && !s.vlastni.length && !s.navrhy.some(function (n) { return n.zap; }); });
        });
        if (i < 0) return dal();
        var m = document.createElement("dialog"); m.className = "ch-dlg ch-mini"; m.setAttribute("aria-labelledby", "ch-nic-h"); m.setAttribute("role", "alertdialog");
        m.innerHTML = '<div class="ch-dh"><h2 id="ch-nic-h">' + esc(T.nicH) + '</h2></div><div class="ch-mb"></div><div class="ch-df"><span class="sp"></span></div>';
        var np = el("p", "", T.nicP); np.id = "ch-nic-p"; m.setAttribute("aria-describedby", "ch-nic-p"); m.querySelector(".ch-mb").appendChild(np);
        var zpet = tlacitko(T.nicZpet, "pri", function () { m.close(); m.remove(); if (k !== i) { k = i; rezim = ""; ukaz(); } dv.focus(); });
        m.querySelector(".ch-df").appendChild(zpet);
        m.querySelector(".ch-df").appendChild(tlacitko(T.nicAno, "", function () { m.close(); m.remove(); dal(); }));
        m.addEventListener("cancel", function () { m.remove(); dv.focus(); });   // Esc = zpět ke kontrole, fokus nezůstane na <body>
        document.body.appendChild(m); m.showModal(); zpet.focus();
      }
      function paticka() {
        df.innerHTML = "";
        var a = akt(), r = a.r, s = a.s;
        if (rezim) {   // ruční dočernění textu (a starších stran bez výběru)
          var jinde = tlacitko(T.jinde, "tichy", function () { post("/api/otevrit", { id: r.id }); });
          df.appendChild(jinde); df.appendChild(el("span", "sp"));
          if (s.typ === "obraz") {
            df.appendChild(tlacitko(T.ulozitZ, "pri", function () {
              if (!obdelniky.length) { rezim = ""; ukaz(); return; }
              post("/api/docernit", { id: r.id, strana: s.n, obdelniky: obdelniky }).then(function (x) { if (x.chyba) alertMsg(x.chyba); rezim = ""; ukaz(); });
            }));
            df.appendChild(tlacitko(T.zpetZ, "", function () { obdelniky.pop(); prekresli && prekresli(); }));
          } else {
            df.appendChild(tlacitko(T.zacernitText, "pri", function () {
              var t = vybranyText;   // Chromium výběr v modálním dialogu kliknutím na tlačítko smaže – uložený při selectionchange
              post("/api/docernit", { id: r.id, strana: s.n, text: t }).then(function (x) { if (x.chyba) alertMsg(x.chyba); else { rezim = ""; ukaz(); } });
            }));
          }
          df.appendChild(tlacitko(T.zrusit, "", function () { rezim = ""; ukaz(); }));
          return;
        }
        // vlevo: vynechání zprávy (u víc zpráv) a stav; vpravo: Předchozí | Další / Schválit (vše), Dočernit, Přeskočit
        if (vice) {
          var lb = el("label", "ch-vyn"), cb = el("input"); cb.type = "checkbox"; cb.checked = !!vynech[a.zi];
          cb.onchange = function () { vynech[a.zi] = cb.checked; ukaz(); };
          lb.appendChild(cb); lb.appendChild(document.createTextNode(" " + T.nezpracovatTuto)); df.appendChild(lb);
        }
        var posledni = k === kroky.length - 1, pot = potreba(), zbyva = pot.filter(function (x) { return !videno[kroky.indexOf(x)]; }).length;
        // „Dočernit“ jen u stran bez návrhů → vlevo, aby pravá skupina (Předchozí | Další | Přeskočit) mezi stranami neskákala
        if (!(s.typ === "obraz" && s.navrhy) && !vynech[a.zi]) df.appendChild(tlacitko(T.neco, "", function () { rezim = "kresli"; ukaz(); }));
        if (posledni && zbyva) df.appendChild(el("span", "muted", T.prohlednete + "(" + (pot.length - zbyva) + T.ze + pot.length + ")"));
        df.appendChild(el("span", "sp"));
        if (kroky.length > 1) {   // Předchozí drží směr vlevo od Další (výjimka z „hlavní první“, design.md)
          var pred = tlacitko(T.predchozi, "", function () { jit(-1); });
          if (k === 0) { pred.disabled = true; pred.title = T.predchoziNe; }
          df.appendChild(pred);
        }
        if (!posledni) df.appendChild(tlacitko(T.dalsi, "pri", function () { jit(1); }));
        else {
          var nic = !pot.length;
          var zprav = zpravy.filter(function (_, zi) { return !vynech[zi]; }).length;   // „Schválit vše“ jen u víc schvalovaných
          var ok = tlacitko(nic ? T.dokoncit : zprav > 1 ? T.schvalitVse : T.dobre, "pri", function () { if (ok.getAttribute("aria-disabled") !== "true") nicZakryto(function () { dokoncit(ok); }); });
          if (zbyva) { ok.setAttribute("aria-disabled", "true"); ok.title = T.proc; }
          df.appendChild(ok);
        }
        if (!vice) df.appendChild(tlacitko(T.nezpracovavat, "", function () {   // i v Claude Code a u znovuověření (vrátí dřívější kopii)
          var v = {}; v[r.id] = "ne";
          hotovoUkladani().then(function () { return post("/api/nezpracovat", { id: r.id }); }).then(function () { d.close(); d.remove(); hotovo(v); })
            .catch(function () { alertMsg(T.spojeni); });
        }));
      }
      function alertMsg(t) { var x = el("p", "ch-varov", t); df.prepend(x); setTimeout(function () { x.remove(); }, 6000); }
      var prekresli = null;
      function kresleni(w, img) {
        var cv = el("canvas"), g = cv.getContext("2d"), zac = null, ak = null;
        w.appendChild(cv);
        function velikost() { if (!cv.isConnected) return; cv.width = img.clientWidth; cv.height = img.clientHeight; prekresli(); }
        if (window.ResizeObserver) new ResizeObserver(velikost).observe(img);   // po zvětšení ostré plátno
        prekresli = function () {
          g.clearRect(0, 0, cv.width, cv.height); g.fillStyle = "#000";
          obdelniky.forEach(function (o) { g.fillRect(o[0] * cv.width, o[1] * cv.height, o[2] * cv.width, o[3] * cv.height); });
          if (ak) { g.setLineDash([6, 4]); g.strokeStyle = "#000"; g.lineWidth = 2; g.strokeRect(ak[0] * cv.width, ak[1] * cv.height, ak[2] * cv.width, ak[3] * cv.height); g.setLineDash([]); }
        };
        if (img.complete) velikost(); else img.onload = velikost;
        function bod(e) { var b = cv.getBoundingClientRect(); return [Math.min(Math.max((e.clientX - b.left) / b.width, 0), 1), Math.min(Math.max((e.clientY - b.top) / b.height, 0), 1)]; }
        cv.addEventListener("pointerdown", function (e) { zac = bod(e); cv.setPointerCapture(e.pointerId); });
        cv.addEventListener("pointermove", function (e) { if (!zac) return; var b = bod(e); ak = [Math.min(zac[0], b[0]), Math.min(zac[1], b[1]), Math.abs(b[0] - zac[0]), Math.abs(b[1] - zac[1])]; prekresli(); });
        cv.addEventListener("pointerup", function () { if (ak && ak[2] > 0.003 && ak[3] > 0.003) obdelniky.push(ak); zac = null; ak = null; prekresli(); });
      }
      d.addEventListener("keydown", function (e) { if ((e.ctrlKey || e.metaKey) && e.key === "z" && rezim && prekresli) { e.preventDefault(); obdelniky.pop(); prekresli(); } });
      if (window.matchMedia("(max-width:900px)").matches) d.querySelector(".ch-dlnap").open = false;
      d.showModal(); ukaz(); dv.focus();
    }

    // detail zprávy (web.py serve): tlačítko „Dokončit kontrolu“ / „Upravit začernění“, vznikla-li zpráva z fotky se začerněním
    var zprAkce = document.querySelector(".zpr-akce[data-zprava]");
    if (zprAkce) fetch("/api/zacerneni-zpravy/" + encodeURIComponent(zprAkce.dataset.zprava), { cache: "no-store" })
      .then(function (x) { return x.ok ? x.json() : null; }).catch(function () { return null; }).then(function (z) {
        if (!z || !z.id) return;
        var ceka = z.stav === "kontrola", popis = ceka ? T.dokoncitK : T.znovu;   // rozdělaná kontrola → dokončit
        var b = el("button", "btn ghost", popis); b.type = "button"; if (!ceka) b.title = T.znovuTip;
        function hotovo() { b.disabled = false; b.removeAttribute("aria-busy"); b.textContent = popis; }
        b.onclick = function () {
          if (b.disabled) return;   // OCR trvá pár sekund – žádný druhý požadavek dvojklikem
          b.disabled = true; b.setAttribute("aria-busy", "true"); b.textContent = T.pripravuji;
          post("/api/znovu", { id: z.id }).then(function (r) {
            hotovo();
            if (r.chyba) return maly(T.ccZnovuH, r.chyba);
            kontrola([r], function (v) {
              if (v[z.id] === "ok") maly(T.ccH, T.znovuHotovo);
              else if (v[z.id] === "ne") maly(T.ccH, r.znovu ? T.znovuBeze : T.ccNic);
              else maly(T.ccOdlozH, T.znovuPozdeji);
            });
          }).catch(function () { hotovo(); maly(T.ccZnovuH, T.spojeni); });
        };
        zprAkce.appendChild(b);
        if (ceka) { var pozn = el("span", "muted small zpr-ceka", T.cekaSchv); pozn.id = "zpr-ceka"; b.setAttribute("aria-describedby", "zpr-ceka"); zprAkce.appendChild(pozn); }
      });
    function maly(titulek, text) {   // malý dialog: titulek, text, „Zavřít“ (Fluent 2)
      var d = document.createElement("dialog"); d.className = "ch-dlg ch-mini"; d.setAttribute("aria-labelledby", "ch-m-h");
      d.innerHTML = '<div class="ch-dh"><h2 id="ch-m-h">' + esc(titulek) + '</h2></div><div class="ch-mb"></div><div class="ch-df"><span class="sp"></span></div>';
      d.querySelector(".ch-mb").appendChild(el("p", "", text));
      var z = tlacitko(T.zavrit, "pri", function () { d.close(); d.remove(); });
      d.querySelector(".ch-df").appendChild(z);
      d.addEventListener("cancel", function () { d.remove(); });
      document.body.appendChild(d); d.showModal(); z.focus();
    }

    // zacernit.py obrazek (Claude Code) otevře web s ?kontrola=<id>,… → rovnou dialog výběru zakrytí, výsledek v okně chatu
    var ccId = (new URLSearchParams(location.search).get("kontrola") || "").split(",").filter(function (x) { return /^[0-9A-Za-z_-]{6,40}$/.test(x); });
    if (ccId.length) {
      history.replaceState(null, "", location.pathname);
      var ccN = ccId.length, ccPocet = { ok: 0, ne: 0, pozdeji: 0, vraceno: 0, okZnovu: 0, chyba: 0 }, ccChyba = "";
      // po poslední zprávě souhrn v malém dialogu (Fluent 2: titulek, text, „Zavřít“) – chat se neotevírá
      function souhrnCC(text, titulek, akce) {
        var d = document.createElement("dialog"); d.className = "ch-dlg ch-mini"; d.setAttribute("aria-labelledby", "ch-cc-h");
        d.innerHTML = '<div class="ch-dh"><h2 id="ch-cc-h">' + esc(titulek || (!ccPocet.ok && !ccPocet.ne && !ccPocet.vraceno && ccPocet.pozdeji ? T.ccOdlozH : T.ccH)) + '</h2></div><div class="ch-mb"></div><div class="ch-df"><span class="sp"></span></div>';
        var b = d.querySelector(".ch-mb");
        b.appendChild(el("p", "", text || (ccPocet.ok && ccPocet.okZnovu === ccPocet.ok ? T.znovuHotovoCC : ccPocet.ok > 1 ? T.ccHotovoVic : ccPocet.ok ? T.ccHotovo : ccPocet.vraceno ? T.znovuBeze : ccPocet.pozdeji && !ccPocet.ne ? T.ccOdlozeno : T.ccNic)));
        if (ccChyba) b.appendChild(el("p", "ch-varov", T.ccNeslo + " – " + ccChyba));
        var radky = [[T.ccSchv, ccPocet.ok], [T.ccPresk, ccPocet.ne], [T.ccPozdeji, ccPocet.pozdeji], [T.ccNesloPocet, ccPocet.chyba]].filter(function (x) { return x[1]; });
        if (!text && (ccN > 1 || ccPocet.pozdeji)) b.appendChild(el("p", "muted", radky.map(function (x) { return x[0] + x[1]; }).join(" · ")));
        // s akcí (znovuověření): hlavní akce první, „Zavřít“ vedle (design.md → Tlačítka v dialogu)
        if (akce) d.querySelector(".ch-df").appendChild(tlacitko(akce[0], "pri", function () { d.close(); d.remove(); akce[1](); }));
        var z = tlacitko(T.zavrit, akce ? "" : "pri", function () { d.close(); d.remove(); });
        d.querySelector(".ch-df").appendChild(z);
        d.addEventListener("cancel", function () { d.remove(); });
        document.body.appendChild(d); d.showModal(); z.focus();
      }
      function pruvodce(seznam) {
        ccN = seznam.length;
        kontrola(seznam, function (v, chyba) {
          ccChyba = chyba ? textServeru(chyba) : "";
          seznam.forEach(function (r) { ccPocet[v[r.id] || "pozdeji"]++; if (v[r.id] === "ne" && r.znovu) ccPocet.vraceno++; if (v[r.id] === "ok" && r.znovu) ccPocet.okZnovu++; });
          souhrnCC();
        });
      }
      Promise.all(ccId.map(function (id) {
        return fetch("/api/kontrola/" + encodeURIComponent(id), { cache: "no-store" }).then(function (x) { return x.ok ? x.json() : null; }).catch(function () { return null; });
      })).then(function (vse) {
        vse = vse.filter(Boolean);
        var seznam = vse.filter(function (r) { return r.stav === "kontrola"; });
        var hotove = vse.filter(function (r) { return r.stav === "schvaleno"; });
        if (seznam.length) return pruvodce(seznam);
        if (!hotove.length) return souhrnCC(T.ccNenalezeno, T.ccNenalezenoH);   // neznámé id – neukázat nic by mátlo
        // všechny už schválené → znovuověření: zpět ke kontrole se starým výběrem
        souhrnCC(T.ccZnovuP, T.ccZnovuH, [T.znovu, function () {
          hotove.reduce(function (pr, r) {
            return pr.then(function (acc) { return post("/api/znovu", { id: r.id }).then(function (x) { if (!x.chyba) acc.push(x); return acc; }); });
          }, Promise.resolve([])).then(function (zpet) { if (zpet.length) pruvodce(zpet); else souhrnCC(T.ccZadna); });
        }]);
      });
    }
    if (st.otevreno) otevri(true);   // otevře se jen kliknutím (po načtení stránky zůstane otevřený, byl-li)
  }
})();
