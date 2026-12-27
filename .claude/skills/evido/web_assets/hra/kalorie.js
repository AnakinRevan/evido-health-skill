/* Víc, nebo míň? – hra o kaloriích (nebo bílkovinách, cukrech, vláknině, soli) v běžných porcích. Režimy: Série (jedna chyba = konec), Zkoumání (bez konce),
   Denní výzva (míchaná: míra se mění po 2 kolech, kolo Dvě tváře), Odhadni číslo (posuvník), Seřaď 4 (od nejméně kalorií). Album poznaných potravin.
   Data: kalorie.json (USDA FoodData Central SR Legacy a FNDDS, Ciqual 2025, údaje výrobců) vložené do stránky; ikony kalorie_ikony/
   (Fluent Emoji 3D, Microsoft, MIT). Žádná osobní data; rekordy, album a nastavení jen v localStorage. */
(() => {
'use strict';
const root = document.getElementById('kal'); if (!root) return;
// při navigaci bez načtení stránky se hra spouští znovu: stará instance po odchodu uklidí globální posluchače
const UKLID = new AbortController(); const zije = () => root.isConnected || (UKLID.abort(), false);
const naslouchej = (t, ev, f) => t.addEventListener(ev, e => { if (zije()) f(e); }, { signal: UKLID.signal });
const q = s => root.querySelector(s), qa = s => [...root.querySelectorAll(s)];
const TEST = /test/.test(location.hash);
const DOTYK = matchMedia('(pointer:coarse)').matches;
const KLID = matchMedia('(prefers-reduced-motion: reduce)').matches;
let DATA = null; try { DATA = JSON.parse(document.getElementById('kal-data').textContent); } catch (e) { DATA = null; }
const POT = (DATA && DATA.potraviny) || [], KAT = (DATA && DATA.kategorie) || {};
// hra bere potraviny ze zvolené sady (nastavení), volitelně přepočtené na 100 g; album a počty pracují se všemi
const SADY = { suroviny: ['ovoce', 'zelenina', 'orechy', 'mlecne', 'maso', 'pecivo', 'tuky'], jidla: ['jidla', 'sladke', 'napoje'] };
const na100 = p => { const k = 100 / p.g, r = x => x == null ? x : Math.round(x * k * 10) / 10;
  return { ...p, g: 100, porce: '100 g', kcal: Math.round(p.kcal100), tuk: r(p.tuk), sach: r(p.sach), cukr: r(p.cukr), bilk: r(p.bilk), nasyc: r(p.nasyc), vlak: r(p.vlak), sul: p.sul == null ? null : Math.round(p.sul * k * 100) / 100,
    voda: p.voda == null ? null : Math.round(p.voda * k), alk: p.alk ? r(p.alk) : p.alk }; };
let HRA = POT;
const KLIC = 'evKal1';
// zvuk na dotykových zařízeních ve výchozím stavu vypnutý (Web Audio na iOS nerespektuje tichý režim)
// rekSerad2: Seřaď 4 od 2026-12 počítá body jako 4 − počet karet k přesunu (dřív karty na přesném místě) – starý rekSerad se nesrovnává ani nezobrazuje
let ul = { rek: 0, rekOdhad: 0, rekSerad2: 0, auto: true, ovl: 'tah', album: {}, tut: false, navod: false, v: 3, sada: 'vse', g100: false, bezc: false };
try { const u = JSON.parse(localStorage.getItem(KLIC) || 'null'); if (u && typeof u === 'object') { ul = Object.assign(ul, u, { album: u.album || {} }); if (!u.v) ul.ovl = 'tah'; if ((u.v || 0) < 3) { ul.auto = true; ul.v = 3; } } } catch (e) { /* bez úložiště */ }   // v3: automatické pokračování je výchozí
const uloz = () => { try { localStorage.setItem(KLIC, JSON.stringify(ul)); } catch (e) { /* bez úložiště */ } };
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
// název na kartě začíná malým písmenem (CSS ::first-letter); značky s dalším velkým písmenem („Monster Energy“) ne
const zn = p => /\p{Lu}/u.test(String(p.nazev).slice(1)) ? ' kl-zn' : '';
const cislo = n => String(Math.round(n)).replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
const des = n => String(Math.round(n * 10) / 10).replace('.', ',');
// náhoda: běžně Math.random; v Denní výzvě generátor se semínkem z data (všichni mají ten den stejné dvojice)
let RNG = Math.random;
const mulberry32 = s => () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
const nahodny = a => a[RNG() * a.length | 0];
// poměr „N×“ čitelně: od 3× celé číslo, nad 10× už jen „přes 10×“ (u porcí s téměř nulovou energií je přesné číslo bez významu)
const krat = r => r >= 10 ? 'přes 10×' : (r >= 3 ? cislo(r) : des(r)) + '×';
const ikona = p => `<img src="${esc(p.ik3d || '')}" alt="" draggable="false">`;
const hue = p => [...p.id].reduce((a, c) => (a * 31 + c.charCodeAt(0)) % 360, 7);
// co se porovnává: kalorie, nebo jedna živina (g v porci). tol = rozdíl, který se počítá jako „skoro stejně“
// (pod přesností tabulek), eps = dolní mez jmenovatele poměru (nula cukru vs. 10 g není „nekonečněkrát víc“),
// start = nejmenší hodnota první známé karty. Rekordy má každá míra zvlášť.
// ik = ikona míry (štítek v míchané Denní výzvě, vždy s textem; barva podle data-mira v CSS)
const MIRY = {
  kcal: { n: 'Kalorie', gen: 'kalorií', j: 'kcal', tol: 0, eps: 1, start: 60, ik: '🔥' },
  bilk: { n: 'Bílkoviny', gen: 'bílkovin', j: 'g bílkovin', tol: 1, eps: .5, start: 5, ik: '💪' },
  cukr: { n: 'Cukry', gen: 'cukrů', j: 'g cukrů', tol: 1, eps: .5, start: 5, ik: '🍬' },
  vlak: { n: 'Vláknina', gen: 'vlákniny', j: 'g vlákniny', tol: .5, eps: .3, start: 2, ik: '🌾' },
  sul: { n: 'Sůl', gen: 'soli', j: 'g soli', tol: .2, eps: .05, start: .8, ik: '🧂' } };
// míra hry: Denní výzva má vlastní (střídá se po dnech), jinak volba hráče
let miraHry = null;
const mira = () => miraHry || ul.mira;
const KCAL = () => !MIRY[mira()] || mira() === 'kcal';
const M = () => MIRY[mira()] || MIRY.kcal;
const val = p => KCAL() ? p.kcal : p[mira()];
// sůl pod 1 g na setiny (0,17 g), jinak desetiny
const fmt = n => KCAL() ? cislo(n) : mira() === 'sul' && n < 1 ? (n > 0 && n < .01 ? 'pod 0,01' : String(Math.round(n * 100) / 100).replace('.', ','))
  : (n > 0 && n < .1 ? 'pod 0,1' : des(n));
const rk = k => KCAL() ? k : k + '_' + mira();   // klíč rekordu pro zvolenou míru
// Denní výzva (míchaná): číslo dne (místní datum), semínko; 5 bloků po 2 kolech – každá míra 2×, pořadí bloků podle
// semínka dne. „Dvě tváře“: kolo DVE_TVARE (9.) je stejná dvojice jako kolo před ním, jen v míře dalšího bloku.
const DNES_KOL = 10, DNES_MIRY = ['kcal', 'cukr', 'vlak', 'sul', 'bilk'], DVE_TVARE = 8;
function dnes() {
  const t = new Date(), idx = Math.floor(Date.UTC(t.getFullYear(), t.getMonth(), t.getDate()) / 864e5), seed = idx * 2654435761 >>> 0;
  const r = mulberry32(seed ^ 0x5bd1e995), o = [...DNES_MIRY];   // vlastní generátor – pořadí neovlivní výběr dvojic
  for (let i = o.length - 1; i > 0; i--) { const j = r() * (i + 1) | 0; [o[i], o[j]] = [o[j], o[i]]; }
  return { idx, seed, poradi: o, miry: o.flatMap(m => [m, m]) };
}
// odehrané dny Denní výzvy (čísla dní); starší uložení mělo jen poslední den a délku řady
const dnyHrane = () => Array.isArray(ul.dnyH) ? ul.dnyH : ul.dnesD ? Array.from({ length: Math.min(ul.dnesRada || 1, 14) }, (_, k) => ul.dnesD - k).reverse() : [];
// dočasně jiná míra (výběr a popisky karet pro jiné kolo míchané výzvy)
const sM = (m, f) => { const s = miraHry; miraHry = m; try { return f(); } finally { miraHry = s; } };

// zvuk a vibrace hra nemá (pro hráče bez přínosu) – volání zůstávají jako prázdná
const zvuk = () => {}, vib = () => {};

// ---------- vysvětlení – jen z dat daných potravin ----------
// podíl energie podle Atwaterových faktorů (tuk 9, sacharidy a bílkoviny 4, alkohol 7 kcal/g; FAO 2003) – proto „asi“
const podily = p => { const t = p.tuk * 9, s = p.sach * 4, b = p.bilk * 4, a = (p.alk || 0) * 7, x = t + s + b + a || 1; return { t: t / x, s: s / x, b: b / x, a: a / x }; };
function rys(p) {   // čím je potravina „hustá“ (nebo řídká) – krátce
  const d = podily(p);
  if (p.voda != null && p.voda / p.g >= .8 && p.kcal100 < 60) return `z ${Math.round(100 * p.voda / p.g)} % voda`;
  if (d.a >= .4) return 'hodně energie z alkoholu (7 kcal/g)';
  if (p.cukr != null && p.cukr * 4 / (p.kcal || 1) >= .6) return 'hlavně cukr';
  if (d.t >= .5) return 'hlavně tuk (9 kcal/g)';
  if (d.b >= .5) return 'hlavně bílkoviny';
  if (d.s >= .6) return 'hlavně sacharidy';
  return 'tuk, sacharidy i bílkoviny';
}
const pct = n => Math.round(n) + ' %';
// název uprostřed věty: malé první písmeno, značky (velké písmeno i dál v názvu – stejné pravidlo jako zn()) beze změny
const mal = s => /\p{Lu}/u.test(String(s).slice(1)) ? s : s.charAt(0).toLowerCase() + s.slice(1);
function srovnaniZ(a, b) {   // totéž pro živinu: obsah ve 100 g × velikost porce
  const z = M(), [v, m] = val(b) >= val(a) ? [b, a] : [a, b], h = p => val(p) * 100 / p.g, vh = h(v), mh = h(m);
  const dh = vh / Math.max(z.eps, mh), dg = v.g / Math.max(1, m.g), stejne = Math.abs(val(v) - val(m)) <= Math.max(z.tol, .05 * val(v));
  if (ul.bezc) {
    if (stejne) return `Skoro stejně: ${v.nazev} i ${mal(m.nazev)} mají podobně ${z.gen}.`;
    if (Math.abs(v.g - m.g) < .5) return `${v.nazev}: ve stejném množství víc ${z.gen}.`;
    if (dh > 1 / 1.1 && dh < 1.1 && dg >= 1) return `Ve 100 g je ${z.gen} podobně, rozhoduje větší porce: ${mal(v.nazev)} ${cislo(v.g)} g vs. ${cislo(m.g)} g.`;
    if (dh >= 1 && dg >= 1) return `${v.nazev}: víc ${z.gen} ve 100 g a k tomu větší porce.`;
    if (dh >= 1) return `${v.nazev}: menší porce, ale víc ${z.gen} ve 100 g.`;
    return `${v.nazev}: méně ${z.gen} ve 100 g, ale větší porce.`;
  }
  if (stejne) return `Skoro stejně: ${v.nazev} ${fmt(val(v))} g, ${mal(m.nazev)} ${fmt(val(m))} g ${z.gen}.`;
  if (Math.abs(v.g - m.g) < .5) return `${v.nazev}: ve stejném množství víc ${z.gen} – ${fmt(vh)} vs. ${fmt(mh)} g/100 g.`;
  if (dh > 1 / 1.1 && dh < 1.1 && dg >= 1) return `Ve 100 g je ${z.gen} podobně (${fmt(vh)} vs. ${fmt(mh)} g), rozhoduje větší porce: ${mal(v.nazev)} ${cislo(v.g)} g vs. ${cislo(m.g)} g.`;
  if (dh >= 1 && dg >= 1) return `${v.nazev}: víc ${z.gen} ve 100 g (${fmt(vh)} vs. ${fmt(mh)} g) a k tomu větší porce.`;
  if (dh >= 1) return `${v.nazev}: menší porce (${cislo(v.g)} g vs. ${cislo(m.g)} g), ale víc ${z.gen} ve 100 g – ${fmt(vh)} vs. ${fmt(mh)} g.`;
  return `${v.nazev}: méně ${z.gen} ve 100 g, ale ${krat(dg)} větší porce (${cislo(v.g)} g vs. ${cislo(m.g)} g).`;
}
function srovnani(a, b) {   // proč má jedna porce víc než druhá: hustota energie × velikost porce
  if (!KCAL()) return srovnaniZ(a, b);
  const [v, m] = b.kcal >= a.kcal ? [b, a] : [a, b];
  const dh = v.kcal100 / Math.max(1, m.kcal100), dg = v.g / Math.max(1, m.g);
  let s;
  if (ul.bezc) {   // režim bez čísel: jen slovy (gramy porce jsou na kartě, kalorie až v Podrobnostech)
    if (Math.abs(v.kcal - m.kcal) / Math.max(v.kcal, m.kcal, 1) <= .05) return `Skoro stejně: ${v.nazev} i ${mal(m.nazev)} mají podobně energie.`;
    // název nikdy není podmětem slovesa (hranolky „má“) – za dvojtečkou jen tvary stejné pro všechny rody a čísla
    if (Math.abs(v.g - m.g) < .5) return `${v.nazev}: ve stejném množství víc energie.`;
    if (dh > 1 / 1.1 && dh < 1.1 && dg >= 1) return `Energie ve 100 g je podobná, rozhoduje větší porce: ${mal(v.nazev)} ${cislo(v.g)} g vs. ${cislo(m.g)} g.`;
    if (dh >= 1 && dg >= 1) return `${v.nazev}: hustší energie a k tomu větší porce.`;
    if (dh >= 1) return `${v.nazev}: menší porce, ale hustší energie.`;
    return `${v.nazev}: méně hustá energie, ale větší porce.`;   // bez násobků – i poměr je číslo
  }
  if (Math.abs(v.kcal - m.kcal) / Math.max(v.kcal, m.kcal, 1) <= .05) s = `Skoro stejně: ${v.nazev} ${cislo(v.kcal)} kcal, ${mal(m.nazev)} ${cislo(m.kcal)} kcal.`;
  else if (Math.abs(v.g - m.g) < .5) s = `${v.nazev}: ve stejném množství víc energie – ${cislo(v.kcal100)} vs. ${cislo(m.kcal100)} kcal/100 g.`;
  else if (dh > 1 / 1.1 && dh < 1.1 && dg >= 1) s = `Energie ve 100 g je podobná (${cislo(v.kcal100)} vs. ${cislo(m.kcal100)} kcal), rozhoduje větší porce: ${mal(v.nazev)} ${cislo(v.g)} g vs. ${cislo(m.g)} g.`;
  else if (dh >= 1 && dg >= 1) s = `${v.nazev}: hustší energie (${cislo(v.kcal100)} vs. ${cislo(m.kcal100)} kcal/100 g) a k tomu větší porce.`;
  else if (dh >= 1) s = `${v.nazev}: menší porce (${cislo(v.g)} g vs. ${cislo(m.g)} g), ale ${dh >= 1.95 ? krat(dh) + ' ' : ''}hustší energie – ${cislo(v.kcal100)} vs. ${cislo(m.kcal100)} kcal/100 g.`;
  else s = `${v.nazev}: méně hustá energie, ale ${krat(dg)} větší porce (${cislo(v.g)} g vs. ${cislo(m.g)} g).`;
  return s;
}
const IK_OK = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>';
const IK_NE = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6.5 6.5l11 11M17.5 6.5l-11 11"/></svg>';
const GRAMY = { t: 'tuk', s: 'sach', b: 'bilk', a: 'alk' };
const PRUH = [['t', 'tuk', '#f4a259'], ['s', 'sacharidy', '#7cc4ff'], ['b', 'bílkoviny', '#5ee08a'], ['a', 'alkohol', '#c49cff']];
// údaje oddělené „·“: každý drží pohromadě („voda 75 g“ se nerozdělí), řádek se láme jen za tečkou
const nz = a => a.filter(Boolean).map((x, i, v) => `<span class="kl-nz">${x}${i < v.length - 1 ? ' ·' : ''}</span>`).join(' ');
// co porce tělu dává – kladně a jen z dat (vláknina a vitaminy jen u ovoce, zeleniny a ořechů, kde jich je typicky dost);
// kalorie samy o sobě nejsou „špatné“ – hra má ukazovat i užitek jídla (ohled na hráče s problematickým vztahem k jídlu)
function prinos(p) {
  const d = podily(p), r = [];
  if (p.bilk >= 8) r.push(`bílkoviny ${des(p.bilk)} g – stavební látka těla`);
  if (d.s >= .4 && p.sach >= 12) r.push(p.cukr != null && p.cukr >= p.sach * .6 ? 'rychlou energii z cukru' : 'sacharidy – hlavní palivo pro mozek a svaly');
  if (d.t >= .4 && p.tuk >= 5) r.push('tuky – mimo jiné ke vstřebání vitaminů A, D, E a K');
  if (p.vlak >= 3) r.push(`vlákninu ${des(p.vlak)} g (WHO radí aspoň 25 g denně)`);
  if (['ovoce', 'zelenina'].includes(p.kat)) r.push('vitaminy');
  if (p.voda != null && p.voda / p.g >= .8 && d.a < .4) r.push(p.kat === 'napoje' ? 'tekutiny' : 'hodně vody');
  return r;
}
// na co myslet – jen co je doložené (WHO), věcně a bez strašení; jídlo je radost, záleží jak často a kolik.
// Zpracované maso = IARC skupina 1, červené maso (maso savců) = 2A (WHO Q&A); volné cukry pod 10 % energie (~50 g
// při 2 000 kcal), ideálně pod 5 % (~25 g) – cukr v čerstvém ovoci, zelenině a mléce se nepočítá, med a džusy ano
// (WHO 2015); alkohol – bezpečné množství pro zdraví neexistuje (WHO Europe 2023).
const W_MASO = 'https://www.who.int/news-room/questions-and-answers/item/cancer-carcinogenicity-of-the-consumption-of-red-meat-and-processed-meat';
const W_CUKR = 'https://www.who.int/news/item/04-03-2015-who-calls-on-countries-to-reduce-sugars-intake-among-adults-and-children';
const W_ALK = 'https://www.who.int/europe/news/item/04-01-2023-no-level-of-alcohol-consumption-is-safe-for-our-health';
const ZPRAC = new Set(['slanina', 'salam', 'klobasa', 'parky', 'sunka', 'tlacenka', 'jitrnice', 'pastika', 'utopenec', 'jerky', 'choucroute',
  'toast', 'bageta', 'pizza_salam', 'hotdog', 'smaz_syr', 'palac_slana', 'bramb_slanina', 'hrachova', 'parek_rohlik', 'corn_dog',
  'chlebicek', 'quiche', 'carbonara', 'vlassky', 'cordon']);
const CERVENE = new Set(['karbanatek', 'veprova', 'steak', 'kotleta', 'krkovice', 'panenka', 'zebirka', 'hovezi_var', 'teleci', 'tatarak',
  'sekana', 'kralik', 'hamburger', 'cheeseburger', 'mcd_big_mac', 'mcd_cheeseburger', 'bolonske', 'lasagne', 'chilli', 'hovezi_vino',
  'musaka', 'svickova', 'koprovka', 'rajska_omacka', 'kulicky', 'plnene_zeli', 'pho']);
// nápoje, jejichž cukr je hlavně z mléka nebo zeleniny (ne volné cukry)
const BEZ_VOLNYCH = new Set(['latte', 'ledove_latte', 'cappuccino', 'ovesny_napoj', 'sojovy_napoj', 'mandlovy_napoj', 'rajcatovy_dzus', 'kokosova_voda']);
// sůl: WHO méně než 5 g denně (fact sheet Salt reduction); nasycené MK: nejvýš 10 % energie (WHO 2023) = asi 22 g
// při 2 000 kcal. Poznámka až od čtvrtiny denního limitu v porci (sůl 1,25 g, nasycené 5,5 g) – drobnosti nestraší.
const W_SUL = 'https://www.who.int/news-room/fact-sheets/detail/salt-reduction';
const W_TUK = 'https://www.who.int/news/item/17-07-2023-who-updates-guidelines-on-fats-and-carbohydrates';
const odk = (u, t) => `<a href="${u}" target="_blank" rel="noopener">${t}</a>`;
function pozor(p) {
  const r = [];
  if (p.alk && p.alk / p.g >= .012) r.push(`alkohol – pro zdraví neexistuje bezpečné množství, riziko rakoviny roste od první skleničky (${odk(W_ALK, 'WHO')})`);
  if (['sladke', 'napoje'].includes(p.kat) && p.cukr >= 5 && !BEZ_VOLNYCH.has(p.id)) r.push(`cukry ${des(p.cukr)} g – WHO radí přidaných cukrů (i medu a džusů) méně než 50 g denně, ideálně kolem 25 g (${odk(W_CUKR, 'WHO')})`);
  if (p.sul >= 1.25) r.push(`sůl ${des(p.sul)} g – asi ${pct(p.sul / 5 * 100)} z denního maxima 5 g (${odk(W_SUL, 'WHO')})`);
  if (p.nasyc >= 5.5) r.push(`nasycené tuky ${des(p.nasyc)} g – WHO radí nejvýš 10 % energie, při 2 000 kcal asi 22 g denně (${odk(W_TUK, 'WHO')})`);
  if (ZPRAC.has(p.id)) r.push(`zpracované maso (uzeniny) – WHO ho řadí mezi prokázané příčiny rakoviny; riziko roste s množstvím (${odk(W_MASO, 'WHO')})`);
  else if (CERVENE.has(p.id)) r.push(`červené maso – WHO ho řadí jako pravděpodobnou příčinu rakoviny; riziko roste s množstvím (${odk(W_MASO, 'WHO')})`);
  return r;
}
// štítek „ultrazpracované“ (NOVA 4) – jen informace, ne bodované pravidlo; příznak upf v kalorie.json jen u jednoznačných
// výrobků (Monteiro 2019, PMID 30744710; souvislost se zdravím: umbrella review Lane 2024, PMID 38418082 – observační)
const UPF_TXT = 'Ultrazpracované (NOVA 4): průmyslový výrobek s přísadami, které se doma nepoužívají (aromata, barviva, emulgátory, sladidla, sirupy). '
  + 'Ve velkých studiích souvisí častá konzumace s horším zdravím. Nevadí občas, ale neměl by tvořit základ jídelníčku.';
const upfInfo = (co = '') => `<details class="kl-upf-d"><summary><span class="kl-upf">ultrazpracované</span>${co ? ' ' + co : ''}</summary><p>${UPF_TXT} `
  + `Zdroj: ${odk('https://pubmed.ncbi.nlm.nih.gov/30744710/', 'Monteiro 2019')}, ${odk('https://pubmed.ncbi.nlm.nih.gov/38418082/', 'Lane 2024')}.</p></details>`;
function detail(p) {   // okno Podrobnosti: hustota, co dává tělu, na co myslet, podíl energie (pruh), makra, zdroj
  const d = podily(p), seg = PRUH.filter(([k]) => d[k] > .005), pr = prinos(p), po = pozor(p);
  return `<div class="kl-det"><p class="kl-det-h"><b class="${zn(p).trim()}">${esc(p.nazev)}</b><span>${cislo(p.kcal)} kcal</span></p>`
    + `<p class="kl-det-p">${nz([esc(p.porce), `${cislo(p.kcal100)} kcal/100 g`, rys(p)])}</p>`
    + (p.upf ? upfInfo('Co to znamená?') : '')
    + (pr.length ? `<p class="kl-dava"><b>Dává tělu:</b> ${nz(pr)}</p>` : '')
    + (po.length ? `<p class="kl-pozor"><b>Na co myslet:</b> ${po.join('; ')}. <span class="kl-radost">Žádná potravina není zakázaná. Záleží na množství a na tom, jak často si ji dáte.</span></p>` : '')
    + `<p class="kl-pruh-h">Odkud je energie</p><div class="kl-pruh" role="img" aria-label="Podíl na energii: ${seg.map(([k, n]) => n + ' asi ' + pct(100 * d[k])).join(', ')}">`
    + seg.map(([k, , c]) => `<i style="width:${100 * d[k]}%;background:${c}"></i>`).join('') + '</div>'
    // každá složka jednou: gramy · podíl na energii (dřív zvlášť procenta a pod tím znovu gramy)
    // cukry jsou součást sacharidů (jako na etiketě: „sacharidy … z toho cukry“); zbytek je hlavně škrob
    + `<p class="kl-leg">${seg.map(([k, n, c]) => `<span><i style="background:${c}"></i>${n} ${des(p[GRAMY[k]])} g${k === 't' && p.nasyc != null ? ` (z toho nasycené ${des(p.nasyc)} g)` : ''}${k === 's' && p.cukr != null ? ` (z toho cukry ${des(p.cukr)} g)` : ''} · ${pct(100 * d[k])}</span>`).join('')}</p>`
    + ((p.vlak != null || p.sul != null || p.voda != null) ? `<p class="kl-mak">${nz([p.vlak != null ? `vláknina ${des(p.vlak)} g` : '', p.sul != null ? `sůl ${p.sul < 0.1 ? 'pod 0,1' : des(p.sul)} g` : '', p.voda != null ? `voda ${p.voda < 10 ? des(p.voda) : cislo(p.voda)} g` : ''])}</p>` : '')
    + `<p class="kl-mak">Zdroj: <a href="${esc(p.url)}" target="_blank" rel="noopener" title="${esc(p.srcNazev)}">${esc(p.src)}</a></p></div>`;   // odkaz vede přímo na záznam, název záznamu jen v popisku
}

// ---------- prvky ----------
const kNav = q('.kl-navod'), kOp = q('.kl-opust');

// modální okna (Jak se hraje, Odejít ze hry): dokud jsou otevřená, zbytek stránky je inert – Tab ani čtečka se nedostanou
// na tlačítka pod ztmavením (role=dialog aria-modal to samo nezajistí)
const inertMap = new Map();
function modalni(el) {
  const prepni = () => {
    if (!el.hidden && !inertMap.has(el)) {
      const l = [];
      for (let n = el; n.parentElement && n !== document.body; n = n.parentElement)
        for (const s of n.parentElement.children) if (s !== n && !s.inert && s.tagName !== 'SCRIPT') { s.inert = true; l.push(s); }
      inertMap.set(el, l);
    } else if (el.hidden && inertMap.has(el)) { inertMap.get(el).forEach(s => { s.inert = false; }); inertMap.delete(el); }
  };
  new MutationObserver(prepni).observe(el, { attributes: true, attributeFilter: ['hidden'] }); prepni();
}
modalni(kNav); modalni(kOp);
const deck = q('.kl-deck'), vys = q('.kl-vys'), kUvod = q('.kl-uvod'), kKonec = q('.kl-konec'), kAlb = q('.kl-alb');
const bVic = q('.kl-vic'), bMin = q('.kl-min'), sr = q('.kl-sr');
const rezimy = { serie: q('.kl-hra'), zkoum: q('.kl-hra'), dnes: q('.kl-hra'), odhad: q('.kl-odh'), serad: q('.kl-ser') };
const ozn = t => { sr.textContent = ''; setTimeout(() => { sr.textContent = t; }, 50); };
const albumPridej = (...ps) => { let z = false; ps.forEach(p => { if (p && !ul.album[p.id]) { ul.album[p.id] = 1; z = true; } }); if (z) uloz(); };

function novaKarta(p, slot) {
  const el = document.createElement('article');
  el.className = 'kl-c skryto ' + slot; el.style.setProperty('--h', hue(p)); el._p = p;
  el.innerHTML = `<div class="kl-ph">${ikona(p)}</div><button type="button" class="kl-i" aria-label="Podrobnosti: ${esc(p.nazev)}">i</button>`
    + `<div class="kl-st kl-st-v" aria-hidden="true">VÍC</div><div class="kl-st kl-st-m" aria-hidden="true">MÍŇ</div>`
    + `<div class="kl-inf"><div class="kl-tx"><p class="kl-n${zn(p)}">${esc(p.nazev)}</p><p class="kl-p">${esc(p.porce)}</p></div>`
    + `<div class="kl-num"><b class="kl-kc">?</b><span class="kl-kj">${M().j}</span></div><p class="kl-ot" aria-hidden="true">${otazka()}</p>`
    // výsledek se ukáže na místě otazníku (pod textem), ne přes obrázek
    + `<div class="kl-big" aria-hidden="true"><p class="kl-bn"><b></b><span>${M().j}</span></p><em></em><small class="kl-big-i">klepnutím podrobnosti</small></div></div>`;
  const img = el.querySelector('.kl-ph img');
  img.addEventListener('error', () => { const s = document.createElement('span'); s.textContent = p.ikona; img.replaceWith(s); });
  el.querySelector('.kl-i').addEventListener('click', e => { e.stopPropagation(); ukazDetail(el); });
  deck.appendChild(el);
  return el;
}
const ukazKcal = (el, n) => { el.querySelector('.kl-kc').textContent = fmt(n); el.classList.remove('skryto'); };
// otázka na hádané kartě; v míchané výzvě vždy s mírou a ikonou (štítek v barvě míry)
function otazka() { return st.miry ? `<i aria-hidden="true">${M().ik}</i> Víc, nebo míň ${M().gen}?` : `Víc, nebo míň${KCAL() ? '' : ' ' + M().gen}?`; }
// popisky karty podle aktuální míry (míchaná výzva mění míru mezi koly)
function popisKarty(el) {
  if (!el) return;
  el.querySelector('.kl-kj').textContent = el.querySelector('.kl-bn span').textContent = M().j; el.querySelector('.kl-ot').innerHTML = otazka();
}
// hádaná karta znovu zakrytá (Dvě tváře: stejná dvojice, jiná míra)
function zakryj(el) {
  el.classList.remove('ok', 'ne', 'odh', 'aut'); el.classList.add('skryto');
  el.querySelector('.kl-kc').textContent = '?'; el.querySelector('.kl-big b').textContent = el.querySelector('.kl-big em').textContent = '';
  delete el.querySelector('.kl-num').dataset.pom;
}
const popisky = () => { bVic.setAttribute('aria-label', 'Víc ' + M().gen); bMin.setAttribute('aria-label', 'Míň ' + M().gen); };
// míchaná výzva: barva a štítek míry (data-mira na kořeni), mezihra „Teď: SŮL“ – asi 1 s, nebo do klepnutí / Enteru
const nastavMiru = () => { root.classList.toggle('kl-mix', !!st.miry); if (st.miry) root.dataset.mira = mira(); else delete root.dataset.mira; };
const mzm = q('.kl-mzm'); let mzmHotovo = null;
function mezihra(dva, hotovo) {
  const z = M();
  if (!mzm) { hotovo(); return; }
  mzm.innerHTML = `<div class="kl-mzm-k"><span class="kl-mzm-ik" aria-hidden="true">${z.ik}</span><span class="kl-mzm-t">Teď porovnáváte</span><b>${z.n}</b>`
    // bez čísel ani jednotka (g, kcal) – jen název míry
    + (dva ? '<small>Dvě tváře: stejná dvojice, jiná míra.</small>' : ul.bezc ? '' : `<small>${z.j === 'kcal' ? 'kilokalorie' : z.j} v porci</small>`) + '</div>';
  mzm.hidden = false; st.rezim = 'mezihra'; tlacitka(false);
  ozn(`Teď porovnáváte: ${z.n.toLowerCase()}.${dva ? ' Stejná dvojice, jiná míra.' : ''}`);
  mzmHotovo = () => { mzmHotovo = null; clearTimeout(st.mzmT); mzm.hidden = true; hotovo(); };
  st.mzmT = setTimeout(() => { if (mzmHotovo) mzmHotovo(); }, dva ? 1800 : 1200);
}
if (mzm) mzm.addEventListener('click', () => { if (mzmHotovo) mzmHotovo(); });
const slot = (el, s) => { el.classList.remove('s-a', 's-b', 's-n', 's-g', 's-in'); el.classList.add(s); };
// FLIP: změna místa karty jen přes transform (bez přepočtu rozložení v každém snímku)
function presun(el, s) {
  if (KLID) { slot(el, s); return; }
  const r0 = el.getBoundingClientRect(); slot(el, s); const r1 = el.getBoundingClientRect();
  if (!r1.width || !r1.height) return;
  el.style.transition = 'none'; el.style.transformOrigin = '0 0';
  el.style.transform = `translate(${r0.left - r1.left}px,${r0.top - r1.top}px) scale(${r0.width / r1.width},${r0.height / r1.height})`;
  void el.offsetWidth;
  el.style.transition = ''; el.style.transform = '';
  setTimeout(() => { el.style.transformOrigin = ''; }, 320);
}

// ---------- stav ----------
const st = { mod: null, rezim: 'uvod', a: null, b: null, n: null, elA: null, elB: null, elN: null, bZal: false, nZal: false,
  serie: 0, kolo: 0, ok: 0, nedavne: [], chyba: null, prekv: null, videno: new Set(), timer: 0, novyRek: false, body: 0, oKolo: 0, oP: null, sKolo: 0, sP: [], sPor: [],
  miry: null, skore: {}, dveT: '', nK: 0, mzmT: 0 };   // míchaná výzva: míra každého kola, správně/kol po mírách, věta Dvě tváře, kolo karty N
const zrusMezihru = () => { clearTimeout(st.mzmT); mzmHotovo = null; if (mzm) mzm.hidden = true; };
// poměr hodnot; rozdíl do 1,5× tolerance míry = 1 (taková dvojice by byla „skoro stejně“ a hra ji nevybere)
const pom = (x, y) => { const a = val(x), b = val(y), z = M();
  return Math.abs(a - b) <= 1.5 * z.tol ? 1 : Math.max(a, b) / Math.max(z.eps, Math.min(a, b)); };
// nikdy dvojice se stejnou hodnotou: rozdíl nad toleranci míry a jiné zobrazené číslo (po zaokrouhlení) – platí i pro nouzové výběry
const ruzne = (x, y) => pom(x, y) > 1 && fmt(val(x)) !== fmt(val(y));
// výběr další porce: ze začátku velký rozdíl, pak menší (nejvýš do poměru 1,15 – menší rozdíl už je hod mincí);
// asi každé 3. kolo „záludná“ dvojice: větší porce má méně kalorií; stejná ikona ani nedávné potraviny se neopakují
// dva = druhá míra (Dvě tváře): dvojice musí mít jasný rozdíl i v ní, přednost má ta, kde se vítěz otočí
function vyber(a, krome, k, dva) {
  const minPom = k < 3 ? 1.8 : k < 6 ? 1.5 : k < 10 ? 1.3 : k < 15 ? 1.2 : 1.15;   // obtížnost roste plynule
  const c = HRA.filter(p => p !== a && p !== krome && p.ik3d !== a.ik3d && !st.nedavne.includes(p.id) && ruzne(p, a)
    && (!dva || sM(dva, () => ruzne(p, a))));   // Dvě tváře: jasný rozdíl v obou mírách
  let v = c.filter(p => pom(p, a) >= minPom && (k < 3 || pom(p, a) < 4)), zal = false;
  if (dva) {
    const sg = p => Math.sign(val(p) - val(a)), v2 = v.filter(p => sM(dva, () => pom(p, a)) >= 1.3), ot = v2.filter(p => sg(p) !== sM(dva, () => sg(p)));
    if (v2.length) v = ot.length ? ot : v2;
  } else if (k >= 2 && RNG() < .3) {   // záludná dvojice asi v každém 3. kole, ale ne předvídatelně
    const z = v.filter(p => (p.g > a.g * 1.25 && val(p) < val(a)) || (p.g * 1.25 < a.g && val(p) > val(a)));
    if (z.length) { v = z; zal = true; }
  }
  if (!v.length) v = c.filter(p => pom(p, a) >= 1.15); if (!v.length) v = c;
  if (!v.length) v = HRA.filter(p => p !== a && ruzne(p, a) && (!dva || sM(dva, () => ruzne(p, a))));
  if (!v.length) v = HRA.filter(p => p !== a && ruzne(p, a));
  const p = nahodny(v); st.nedavne.push(p.id); if (st.nedavne.length > Math.min(40, HRA.length - 6)) st.nedavne.shift();
  return { p, zal };
}
// míra kola k (míchaná výzva), jinak míra hry; výběr porce pro kolo k v jeho míře
const mk = k => st.miry ? st.miry[Math.min(k, st.miry.length - 1)] : miraHry;
const vyberKolo = (a, krome, k) => sM(mk(k), () => vyber(a, krome, k, st.miry && k === DVE_TVARE - 1 ? st.miry[DVE_TVARE] : null));
function hud() {
  // jeden ukazatel ve všech režimech: popisek + aktuální skóre (rekord až na konci hry)
  const h1 = q('.kl-h1');
  // číslo kola: při otázce (a mezi koly) příští kolo, během vyhodnocení a na konci to právě odehrané (počítadla se zvyšují už při odpovědi)
  const dalsi = !['odhaleni', 'vysledek', 'konec'].includes(st.rezim) ? 1 : 0;
  const ko = st.mod === 'odhad' ? st.oKolo : st.sKolo, kolo = Math.min(ko + dalsi, 5);
  const kd = Math.min(st.kolo + dalsi, DNES_KOL);
  const t = { serie: ['Série', `<b>${st.serie}</b>`, `Série ${st.serie}`],
    zkoum: ['Správně', `<b>${st.ok}</b><span class="kl-hz">z ${st.kolo}</span>`, `Správně ${st.ok} z ${st.kolo}`],
    // míchaná výzva: místo „Dnes“ míra kola (ikona + název, štítek v barvě míry)
    dnes: [M().n, `<b>${st.ok}</b><span class="kl-hz">· ${kd}/${DNES_KOL}</span>`, `${M().n}. Správně ${st.ok}, kolo ${kd} z ${DNES_KOL}`],
    odhad: ['Body', `<b>${st.body}</b><span class="kl-hz">· ${kolo}/5</span>`, `Body ${st.body}, kolo ${kolo} z 5`] }[st.mod === 'serad' ? 'odhad' : st.mod];
  h1.hidden = !t; if (!t) return;
  h1.innerHTML = `${st.miry ? `<i class="kl-hi" aria-hidden="true">${M().ik}</i>` : ''}<span class="kl-hl">${t[0]}</span>${t[1]}`; q('.kl-hsr').textContent = t[2];
}
const pop = () => { if (KLID) return; const s = q('.kl-h1'); s.classList.remove('kl-pop'); void s.offsetWidth; s.classList.add('kl-pop'); };
const tlacitka = on => { bVic.disabled = bMin.disabled = !on; };
function ovladani() {
  root.classList.remove('kl-ovl-tah', 'kl-ovl-tl', 'kl-ovl-oboji'); root.classList.add('kl-ovl-' + (DOTYK ? ul.ovl : 'oboji'));
  q('.kl-tip').textContent = !DOTYK ? 'Klávesy ↑ = víc, ↓ = míň, Enter = další' : '';
}
function ukaz(mod) {   // přepne obrazovku režimu
  Object.values(rezimy).forEach(e => { e.hidden = true; }); if (rezimy[mod]) rezimy[mod].hidden = false;
}
function start(mod) {
  if (POT.length < 6) return;
  // Denní výzva: všichni mají ten den stejných 10 dvojic (semínko z data), míra se mění po 2 kolech; jinak běžná náhoda
  const dn = mod === 'dnes', d = dn ? dnes() : null; RNG = dn ? mulberry32(d.seed) : Math.random; miraHry = dn ? d.miry[0] : null;
  if (mod === 'odhad' && !KCAL()) mod = 'serie';   // Odhadni číslo je jen pro kalorie
  // míchaná výzva: jen potraviny se všemi pěti hodnotami (míra se mění, dvojice Dvě tváře se porovná ve dvou)
  const s = dn ? null : SADY[ul.sada]; HRA = POT.filter(p => (!s || s.includes(p.kat)) && (dn ? DNES_MIRY.every(m => p[m] != null) : val(p) != null)); if (ul.g100 && !dn) HRA = HRA.map(na100);
  clearTimeout(st.timer); zavriPanel(); zrusMezihru();
  Object.assign(st, { mod, rezim: 'otazka', serie: 0, kolo: 0, ok: 0, nedavne: [], chyba: null, prekv: null, videno: new Set(), novyRek: false, body: 0, oKolo: 0, sKolo: 0,
    miry: dn ? d.miry : null, skore: {}, dveT: '', nK: 1 });
  popisky(); nastavMiru();
  kUvod.hidden = kKonec.hidden = kAlb.hidden = true;
  root.classList.add('kl-full', 'kl-hraje'); ukaz(mod); ovladani();
  if (mod === 'odhad') { hud(); return odhadKolo(); }
  if (mod === 'serad') { hud(); return seradKolo(); }
  deck.querySelectorAll('.kl-c').forEach(e => e.remove());
  // první dvojice snadná (velký rozdíl)
  st.a = nahodny(HRA.filter(p => val(p) >= M().start)); st.nedavne = [st.a.id];
  const b = vyberKolo(st.a, null, 0), n = vyberKolo(b.p, st.a, 1);
  st.b = b.p; st.bZal = b.zal; st.n = n.p; st.nZal = n.zal;
  st.elA = novaKarta(st.a, 's-a'); ukazKcal(st.elA, val(st.a));
  st.elB = novaKarta(st.b, 's-b'); st.elN = sM(mk(1), () => novaKarta(st.n, 's-n'));
  st.videno.add(st.a.id); albumPridej(st.a);
  tlacitka(true); hud();
  const tah = DOTYK && ul.ovl !== 'tl';
  // ukázka tahu: první karta sama povyjede nahoru (VÍC) a dolů (MÍŇ), dokud hráč poprvé neodpoví (dřív tmavý rámeček přes kartu)
  q('.kl-tut').hidden = true;
  // ukázka zvlášť pro každý režim (Série, Zkoumání, Denní výzva) – dřív jen v prvním hraném
  if (!(ul.tutM || {})[mod] && (tah || !DOTYK)) { st.elB.classList.add('kl-ukaz'); st.elB.querySelector('.kl-ot').textContent = tah ? 'Táhněte nahoru = víc, dolů = míň' : 'Táhněte kartu, nebo šipky ↑ ↓'; }
  root.classList.toggle('kl-tut-tah', tah); kOp.hidden = true;
  if (!ul.navod && kNav.hidden) navod(true);   // (změna potravin v úvodním nastavení hru restartuje – návod znovu neotevírat)
  deck.focus({ preventScroll: true });
  // míchaná výzva: hned první míra – je-li otevřený návod, až po jeho zavření (jinak by mezihra zmizela pod ním)
  if (st.miry) { const sp = () => mezihra(false, () => { st.rezim = 'otazka'; tlacitka(true); oznamDvojici(); }); if (!kNav.hidden) st.poNavodu = sp; else sp(); }
  else oznamDvojici();
}
const oznamDvojici = () => ozn(`${st.a.nazev}, ${st.a.porce}${ul.bezc ? '' : `: ${fmt(val(st.a))} ${M().j}`}. Hádejte: ${st.b.nazev}, ${st.b.porce}. `
  + (!KCAL() || st.miry ? `Víc, nebo míň ${M().gen}?` : ul.bezc ? 'Víc, nebo míň energie?' : 'Víc, nebo míň?'));

// ---------- odpověď (Série, Zkoumání) ----------
let animId = 0;
function napocitej(el, cil, ms, hotovo) {
  const id = ++animId;
  if (KLID || ms <= 0) { el.textContent = fmt(cil); hotovo(); return; }
  const t0 = performance.now(); let posl = -1;
  const krok = t => { if (id !== animId) return; const p = Math.min(1, (t - t0) / ms), v = cil * (1 - Math.pow(1 - p, 3));
    el.textContent = fmt(v); if ((v / 40 | 0) !== posl) { posl = v / 40 | 0; zvuk('tik'); }
    if (p < 1) requestAnimationFrame(krok); else hotovo(); };
  requestAnimationFrame(krok);
}
function konfety(el) {
  if (KLID) return;
  const rr = root.getBoundingClientRect(), r = el.getBoundingClientRect();
  const x0 = r.left - rr.left + r.width / 2, y0 = r.top - rr.top + r.height * .4, B = ['#ffd166', '#5ee08a', '#7cc4ff', '#ff7aa8', '#fff'];
  for (let i = 0; i < 26; i++) {
    const s = document.createElement('i'); s.className = 'kl-konf';
    const u = Math.random() * Math.PI * 2, d = 80 + Math.random() * Math.min(220, r.width * .6);
    s.style.cssText = `left:${x0}px;top:${y0}px;background:${B[i % B.length]};--dx:${Math.cos(u) * d}px;--dy:${Math.sin(u) * d - 60}px;--r:${Math.random() * 720 - 360}deg`;
    root.appendChild(s); setTimeout(() => s.remove(), 1000);
  }
}
function panel(tr, verdikt, veta, detHtml, tlac, vetaHtml) {   // vetaHtml: věta už je bezpečné HTML (Seřaď: tučné názvy, „Co si odnést“)
  vys.classList.remove('ok', 'ne', 'stejne', 'auto'); vys.classList.add('on', tr);
  q('.kl-ver').textContent = verdikt; q('.kl-cmp')[vetaHtml ? 'innerHTML' : 'textContent'] = veta; q('.kl-detw').innerHTML = detHtml;
  q('.kl-dal').textContent = tlac;
  // panel nesmí zakrýt podstatné: výška panelu pro Odhad / Seřaď (uvolní místo), u karet posun obsahu nad panel
  const rr = root.getBoundingClientRect(), h = vys.offsetHeight, d = deck.getBoundingClientRect();
  root.style.setProperty('--vysH', h + 'px');
  // posun karty jen o tolik, o kolik by panel zakryl text (název, porce, kcal) – ne podle spodku karty
  const tx = [...qa('.kl-c.s-a .kl-inf, .kl-c.s-b .kl-inf')].map(e => e.getBoundingClientRect().bottom);
  root.style.setProperty('--pres', Math.max(0, Math.round((tx.length ? Math.max(...tx) : d.bottom) - (rr.bottom - h) + 8)) + 'px');
  // Seřaď: když panel karty nezakryje (PC), nic se neposouvá – místo se uvolní jen tam, kde je potřeba
  const spod = st.mod === 'serad' ? Math.max(...[...qa('.kl-s')].map(b => b.getBoundingClientRect().bottom)) : Infinity;   // karty, ne celá mřížka
  root.classList.toggle('kl-bezpos', spod <= rr.bottom - h - 8);
  root.classList.add('kl-res');
}
function zavriPanel() { clearTimeout(st.timer); vys.classList.remove('on', 'auto'); root.classList.remove('kl-res'); q('.kl-ds').hidden = q('.kl-ds-s').hidden = true; }
function odpovez(smer) {
  if (st.rezim !== 'otazka' || !['serie', 'zkoum', 'dnes'].includes(st.mod) || !kNav.hidden || !kOp.hidden || !kAlb.hidden) return;
  st.rezim = 'odhaleni'; st.kolo++; tlacitka(false);
  if (!(ul.tutM || {})[st.mod]) { ul.tutM = Object.assign({}, ul.tutM, { [st.mod]: true }); ul.tut = true; uloz(); q('.kl-tut').hidden = true; }
  st.elB.classList.remove('kl-ukaz');
  const a = st.a, b = st.b, el = st.elB, va = val(a), vb = val(b), rel = Math.abs(vb - va) / Math.max(va, vb, M().eps);
  const stejne = rel <= .05 || Math.abs(vb - va) <= M().tol, ok = stejne || (smer === 'vic' ? vb > va : vb < va);
  el.classList.add('odh'); el.classList.remove('skryto');
  const big = el.querySelector('.kl-big b');
  const hotovo = f => ul.bezc ? (big.textContent = stejne ? '≈' : vb > va ? 'víc' : 'míň', f()) : napocitej(big, vb, 450, f);   // bez čísel: jen víc / míň
  hotovo(() => {
    ukazKcal(el, vb); st.videno.add(b.id); albumPridej(b);
    el.querySelector('.kl-num').dataset.pom = el.querySelector('.kl-big em').textContent = (() => {   // poměr jen při výrazném rozdílu (od 2×) – čte se na první pohled
      if (stejne) return 'skoro stejně';
      if (ul.bezc) return '';   // bez čísel ani poměr
      const smer = vb >= va ? 'víc' : 'míň', mn = Math.min(va, vb);
      if (mn <= 0) return `mnohem ${smer}`;   // proti nule násobek nedává smysl
      const r = Math.max(va, vb) / mn;   // ze skutečných hodnot (eps jen jinde proti dělení nulou)
      return r < 2 ? '' : `${krat(r)} ${smer}`; })();
    el.classList.add(ok ? 'ok' : 'ne'); zvuk(ok ? 'spravne' : 'spatne');
    if (st.miry) { const s = st.skore[mira()] = st.skore[mira()] || [0, 0]; s[1]++; if (ok) s[0]++; }   // souhrn po mírách
    if (ok) {
      st.serie++; st.ok++; hud(); pop(); vib(15);
      const rek = st.mod === 'serie' && st.serie > (ul[rk('rek')] || 0) && !st.novyRek && ul[rk('rek')] > 0;   // rekord zvolené míry
      if (rek) st.novyRek = true;
      if (rek || st.serie % 5 === 0) { konfety(el); zvuk(rek ? 'rekord' : 'milnik'); }
    } else {
      st.serie = 0; vib([50, 40, 80]); st.prekv = st.prekv || { a, b, m: mira() }; hud();
      if (st.mod === 'serie') st.chyba = { a, b };
    }
    if (ok && st.bZal && !st.prekv) st.prekv = { a, b, m: mira() };
    const dva = st.miry && st.kolo === DVE_TVARE + 1;   // právě odehrané kolo Dvě tváře
    if (dva) st.dveT = dveTvare(a, b);
    const zal = st.bZal ? ' Záludná dvojice!' : '', cmp = srovnani(a, b) + (dva ? ' ' + st.dveT : '');
    st.rezim = 'vysledek';
    ozn(`${ok ? 'Správně' : 'Chyba'}. ${ul.bezc ? '' : `${b.nazev}: ${fmt(vb)} ${M().j}. `}${cmp}`);
    if (ul.auto && !dva && !st.chyba) {   // automaticky (i po chybě, delší pauza na přečtení): bez textového panelu – výsledek je na kartě, podrobnosti klepnutím na kartu (zastaví); Dvě tváře vždy s panelem
      if (!ul.detOk) el.classList.add('aut'); st.timer = setTimeout(pokracuj, ok ? 1600 : 2600);   // ne přes zkrácené animace
    } else if (ul.auto && dva) {   // Dvě tváře v automatickém režimu: panel se srovnáním, sám pokračuje (lišta času), klepnutím hned
      panel(stejne ? 'stejne' : ok ? 'ok' : 'ne', (stejne ? '≈ Skoro stejně – platí obojí.' : ok ? '✓ Správně!' : '✕ Chyba!') + zal,
        cmp, detail(a) + detail(b), 'Další');
      const t = 4500; vys.style.setProperty('--t', t / 1000 + 's'); vys.classList.add('auto'); st.timer = setTimeout(pokracuj, t);
    } else if (st.chyba) {   // chyba v Sérii: bez mezikroku – po chvilce (ať je vidět číslo na kartě) rovnou výsledek s „Chyba!“
      st.timer = setTimeout(konec, KLID ? 400 : 1100);
    } else {
      panel(stejne ? 'stejne' : ok ? 'ok' : 'ne', (stejne ? '≈ Skoro stejně – platí obojí.' : ok ? '✓ Správně!' : '✕ Chyba!') + zal,
        cmp, detail(a) + detail(b), 'Další');
      q('.kl-dal').focus({ preventScroll: true });
    }
  });
}
// Dvě tváře: kdo vyhrál v míře předchozího kola a kdo teď (bez čísel – platí i v režimu bez čísel)
function dveTvare(a, b) {
  const m1 = st.miry[DVE_TVARE - 1], m2 = st.miry[DVE_TVARE], z1 = MIRY[m1], z2 = MIRY[m2];
  const vit = m => sM(m, () => pom(a, b) === 1 ? null : val(b) > val(a) ? b : a), v1 = vit(m1), v2 = vit(m2);
  // název nikdy není podmětem slovesa (rod a číslo) – jen za pomlčkou
  if (!v1 && !v2) return 'Dvě tváře: v obou mírách skoro stejně.';
  if (!v1 || !v2) return `Dvě tváře: víc ${(v1 ? z1 : z2).gen} – ${mal((v1 || v2).nazev)}; ${(v1 ? z2 : z1).n.toLowerCase()} skoro stejně.`;
  return v1 === v2 ? `Dvě tváře: víc ${z1.gen} i ${z2.gen} – ${mal(v1.nazev)}. Vítěz zůstal stejný.`
    : `Dvě tváře: víc ${z1.gen} – ${mal(v1.nazev)}, víc ${z2.gen} – ${mal(v2.nazev)}. Vítěz se otočil!`;
}
function pokracuj() {
  if (st.rezim !== 'vysledek') return;
  zavriPanel();
  if (st.mod === 'odhad') return odhadDalsi();
  if (st.mod === 'serad') return seradDalsi();
  if (st.chyba || (st.mod === 'dnes' && st.kolo >= DNES_KOL)) return konec();
  st.rezim = 'prechod';
  const dva = st.miry && st.kolo === DVE_TVARE;   // Dvě tváře: stejná dvojice zůstane, hádaná karta se znovu zakryje
  if (dva) { zakryj(st.elB); st.bZal = false; }
  else {
    const pryc = st.elA; slot(pryc, 's-g'); setTimeout(() => pryc.remove(), 350);
    st.elB.classList.remove('ok', 'ne', 'odh', 'aut'); presun(st.elB, 's-a');
    slot(st.elN, 's-b');
    st.a = st.b; st.elA = st.elB; st.b = st.n; st.bZal = st.nZal; st.elB = st.elN;
    // karta N je pro příští kolo; před koly Dvě tváře (stejná dvojice) až pro kolo po nich
    const kN = st.kolo + 1 + (st.miry && st.kolo + 1 === DVE_TVARE ? 1 : 0);
    const n = vyberKolo(st.b, st.a, kN); st.n = n.p; st.nZal = n.zal; st.nK = kN; st.elN = sM(mk(kN), () => novaKarta(st.n, 's-in'));
    void st.elN.offsetWidth; slot(st.elN, 's-n');
  }
  // míchaná výzva: nová míra – popisky karet A a B, hodnota známé karty, štítek a mezihra
  const zmena = st.miry && mk(st.kolo) !== miraHry;
  if (zmena) { miraHry = mk(st.kolo); popisKarty(st.elA); popisKarty(st.elB); ukazKcal(st.elA, val(st.a)); popisky(); nastavMiru(); hud(); }
  const dal = () => { st.rezim = 'otazka'; tlacitka(true); hud(); oznamDvojici(); deck.focus({ preventScroll: true }); };
  setTimeout(() => zmena ? mezihra(dva, dal) : dal(), KLID ? 0 : 280);
}

// ---------- Odhadni číslo ----------
const oRange = q('.kl-o-r'), oVal = q('.kl-o-v'), oCard = q('.kl-o-k');
function odhadKolo() {
  st.rezim = 'otazka';
  const c = HRA.filter(p => !st.nedavne.includes(p.id)); st.oP = nahodny(c);
  oRange.max = Math.max(600, Math.ceil(Math.max(...HRA.map(x => x.kcal)) / 100) * 100); st.nedavne.push(st.oP.id);
  const p = st.oP;
  oCard.style.setProperty('--h', hue(p));
  oCard.innerHTML = `<div class="kl-ph">${ikona(p)}</div><div class="kl-inf"><div class="kl-tx"><p class="kl-n${zn(p)}">${esc(p.nazev)}</p><p class="kl-p">${esc(p.porce)}</p></div></div>`;
  oRange.value = 200; oRange.disabled = false; oZobraz(); q('.kl-o-tip').disabled = false; q('.kl-o-stopa').hidden = true;
  hud(); ozn(`Kolik kilokalorií má ${p.nazev}, ${p.porce}? Nastavte posuvník.`);
  if (!DOTYK) oRange.focus({ preventScroll: true });
}
const oZobraz = () => { oVal.textContent = cislo(+oRange.value); oRange.setAttribute('aria-valuetext', oRange.value + ' kcal'); };
function odhadTip() {
  if (st.mod !== 'odhad' || st.rezim !== 'otazka') return;
  st.rezim = 'vysledek'; oRange.disabled = true; q('.kl-o-tip').disabled = true;
  const p = st.oP, g = +oRange.value, k = p.kcal, chyba = Math.abs(g - k) / Math.max(k, 40), body = Math.round(100 * Math.max(0, 1 - chyba));
  st.body += body; st.oKolo++; st.videno.add(p.id); albumPridej(p); hud();
  const max = +oRange.max, s = q('.kl-o-stopa'); s.hidden = false;
  s.querySelector('.kl-o-g').style.left = (100 * g / max) + '%'; s.querySelector('.kl-o-k2').style.left = (100 * Math.min(k, max) / max) + '%';
  const k2 = s.querySelector('.kl-o-k2'); k2.querySelector('b').textContent = cislo(k);
  k2.style.translate = ''; k2.style.removeProperty('--tk');   // popisek u okraje nevyjede ven, čárka zůstane na hodnotě
  const rs = s.getBoundingClientRect(), r2 = k2.getBoundingClientRect(), pos = Math.max(0, rs.left - 8 - r2.left) - Math.max(0, r2.right - rs.right - 8);
  if (pos) { k2.style.translate = pos + 'px 0'; k2.style.setProperty('--tk', -pos + 'px'); }
  const tr = body >= 80 ? 'ok' : body >= 40 ? 'stejne' : 'ne';
  zvuk(body >= 80 ? 'spravne' : body >= 40 ? 'tik' : 'spatne'); if (body >= 90) { konfety(oCard); vib(15); }
  panel(tr, `${body >= 90 ? '🎯 Přesně!' : body >= 70 ? '✓ Blízko!' : body >= 40 ? 'Ujde to.' : '✕ Daleko.'} ${body ? '+' : ''}${body} ${body === 1 ? 'bod' : body > 1 && body < 5 ? 'body' : 'bodů'}`,
    `Váš tip ${cislo(g)}, skutečnost ${cislo(k)} kcal.` + ` ${p.nazev}: ${cislo(p.kcal100)} kcal/100 g – ${rys(p)}.`, detail(p), st.oKolo >= 5 ? 'Výsledek' : 'Další');
  q('.kl-dal').focus({ preventScroll: true });
}
function odhadDalsi() { if (st.oKolo >= 5) return konec(); odhadKolo(); }

// ---------- Seřaď 4 ----------
function ctyri() {   // 4 potraviny s dost rozdílnými kaloriemi a různými ikonami
  for (let t = 0; t < 300; t++) {
    const v = [], c = HRA.filter(p => !st.nedavne.includes(p.id));
    while (v.length < 4) { const p = nahodny(c); if (!v.includes(p) && !v.some(x => x.ik3d === p.ik3d)) v.push(p); }
    if (v.every((x, i) => v.every((y, j) => i === j || pom(x, y) >= 1.2))) return v;
  }
  const v = [];   // nouzově: postupně přidávat porce s jinou hodnotou než všechny dosud vybrané (nikdy dvě stejné)
  const m = HRA.slice(); for (let i = m.length - 1; i > 0; i--) { const j = RNG() * (i + 1) | 0; [m[i], m[j]] = [m[j], m[i]]; }
  for (const p of m) { if (v.every(x => ruzne(x, p) && x.ik3d !== p.ik3d)) v.push(p); if (v.length === 4) return v; }
  return v.length === 4 ? v : HRA.slice(0, 4);
}
function seradKolo() {
  st.rezim = 'otazka'; st.sP = ctyri(); st.sP.forEach(p => st.nedavne.push(p.id)); st.sPor = [];
  q('.kl-s-h').innerHTML = `Klepejte <b>od nejméně ${M().gen}</b> (1) po nejvíc (4).`;
  const g = q('.kl-s-g'); g.innerHTML = ''; g.classList.remove('kl-s-vys');
  st.sP.forEach((p, i) => {
    const b = document.createElement('button'); b.type = 'button'; b.className = 'kl-s'; b.style.setProperty('--h', hue(p)); b.dataset.i = i;
    b.innerHTML = `<span class="kl-s-ik">${ikona(p)}</span><span class="kl-s-tx"><b class="${zn(p).trim()}">${esc(p.nazev)}</b><small>${esc(p.porce)}</small></span><span class="kl-s-c" aria-hidden="true"></span><span class="kl-s-k"></span>`;
    b.addEventListener('click', () => seradKlik(i)); g.appendChild(b);
  });
  seradStav(); hud(); ozn(`Seřaďte čtyři porce od nejméně ${M().gen}. Klepněte na ně postupně.`);
}
function seradKlik(i) {
  if (st.rezim !== 'otazka') return;
  const k = st.sPor.indexOf(i);
  if (k >= 0) st.sPor.splice(k, 1); else st.sPor.push(i);   // zrušená karta vypadne, ostatní se přečíslují (3 → 2, 4 → 3)
  zvuk('tik'); seradStav();
}
function seradStav() {
  qa('.kl-s').forEach((b, i) => {
    const k = st.sPor.indexOf(i); b.querySelector('.kl-s-c').textContent = k >= 0 ? k + 1 : '';
    b.classList.toggle('vyb', k >= 0); b.setAttribute('aria-pressed', String(k >= 0)); b.setAttribute('aria-label', `${st.sP[i].nazev}, ${st.sP[i].porce}${k >= 0 ? ', pořadí ' + (k + 1) : ''}`);
  });
  q('.kl-s-ok').disabled = st.sPor.length < 4 || st.rezim !== 'otazka';
}
function seradOver() {
  if (st.mod !== 'serad' || st.rezim !== 'otazka' || st.sPor.length < 4) return;
  st.rezim = 'vysledek';
  const P = st.sP, spr = P.map((p, i) => i).sort((x, y) => val(P[x]) - val(P[y]));
  const moje = st.sPor.map(i => P[i]), sprP = spr.map(i => P[i]);
  // karta je „na místě“, i když si ji hráč prohodil se skoro stejnou porcí (pod přesností tabulek)
  const naMiste = i => { const m = st.sPor.indexOf(i); return m === spr.indexOf(i) || blizko(P[i], sprP[m]); };
  // body = 4 − nejmenší počet karet, které je třeba přesunout (karty mimo nejdelší už seřazenou podřadu v pořadí hráče)
  const presunout = seradOprava(moje), body = 4 - presunout.length;
  const spatne = P.filter((p, i) => !naMiste(i)), obracene = moje.every((p, k) => p === sprP[3 - k]);
  const prohozena = !obracene && spatne.length === 2 && st.sPor.indexOf(P.indexOf(spatne[0])) === spr.indexOf(P.indexOf(spatne[1]));
  const g = q('.kl-s-g'), karty = [...g.querySelectorAll('.kl-s')], r0 = KLID ? null : karty.map(b => b.getBoundingClientRect());
  const max = Math.max(M().eps, ...P.map(val)), j = M().j;
  karty.forEach(b => {
    const i = +b.dataset.i, p = P[i], tip = st.sPor.indexOf(i) + 1, misto = spr.indexOf(i) + 1, ok = naMiste(i);
    b.classList.remove('vyb'); b.classList.add(ok ? 'ok' : 'ne');
    b.querySelector('.kl-s-c').textContent = misto;   // správné místo (stupnice); hráčův tip jen u chybných karet
    // ✓ / ✕ tvarem i barvou; „Váš tip“ jen tam, kde se liší
    b.querySelector('.kl-s-c').insertAdjacentHTML('afterend', `<span class="kl-s-z" aria-hidden="true"><i>${ok ? IK_OK : IK_NE}</i>${ok ? '' : `<span>Váš tip: ${tip}.</span>`}</span>`);
    // bez čísel jen pořadí – bez hodnot a proužků
    b.querySelector('.kl-s-k').innerHTML = ul.bezc ? '' : `<b>${fmt(val(p))}</b><small>${j}</small>`;
    if (!ul.bezc) b.insertAdjacentHTML('beforeend', `<span class="kl-s-bar" aria-hidden="true"><i style="--v:${Math.max(.02, val(p) / max).toFixed(3)}"></i></span>`);
    b.setAttribute('aria-label', `${misto}. místo: ${p.nazev}, ${p.porce}${ul.bezc ? '' : `, ${fmt(val(p))} ${j}`}. ${ok ? 'Správně.' : `Váš tip: ${tip}. místo.`}`);
    st.videno.add(p.id);
  });
  spr.forEach(i => g.appendChild(karty.find(b => +b.dataset.i === i)));   // karty do správného pořadí (i pro čtečku)
  g.classList.add('kl-s-vys');
  q('.kl-s-h').innerHTML = `Správné pořadí: <b>od nejméně ${M().gen}</b> (1) po nejvíc (4)`;
  albumPridej(...P); st.body += body; st.sKolo++; hud(); q('.kl-s-ok').disabled = true;
  zvuk(body === 4 ? 'spravne' : 'spatne'); if (body === 4) { konfety(g); vib(15); }
  // věta: co přesně se stalo + jedna věc, kterou si odnést (proč to klame – hustota energie × porce)
  const B = p => `<b>${esc(zn(p) ? p.nazev : p.nazev[0].toLowerCase() + p.nazev.slice(1))}</b>`, H = p => ul.bezc ? '' : ` (${fmt(val(p))} ${j})`;
  const nejvic = (dv) => dv.sort((x, y) => pom(y[0], y[1]) - pom(x[0], x[1]))[0];   // nejvýraznější omyl
  let veta = '', par = null;
  if (body === 4) veta = '';
  else if (obracene) { veta = `Seřadili jste obráceně, od nejvíc. Tady platí <b>1 = nejméně</b> ${M().gen}.`; par = [sprP[0], sprP[3]]; }
  else if (prohozena) {   // název jen v 1. pádě (rod a číslo se neskloňují)
    const [m, v] = [...spatne].sort((x, y) => val(x) - val(y));
    veta = `Správně je dřív ${B(m)}${H(m)}, až pak ${B(v)}${H(v)}.`; par = spatne;
  }
  else {
    veta = presunout.map((p, k) => `${k ? B(p) : `<b>${esc(p.nazev)}</b>`} patří na ${sprP.indexOf(p) + 1}. místo`).join(', ')
      + (body >= 2 ? ` – ostatní ${body === 3 ? 'tři' : 'dvě'} máte správně za sebou.` : '.');
    // dvojice, kterou hráč seřadil opačně, s přesouvanou kartou
    par = nejvic(presunout.flatMap(p => moje.filter(o => o !== p && !blizko(o, p) && (moje.indexOf(o) < moje.indexOf(p)) !== (val(o) < val(p))).map(o => [p, o])));
  }
  if (par) veta += ` <span class="kl-odnes"><b>Co si odnést:</b> ${esc(srovnani(par[0], par[1]))}</span>`;
  const bt = body === 1 ? 'bod' : body < 5 ? 'body' : 'bodů';
  const ver = body === 4 ? '✓ Všechno správně! +4 body'
    : obracene ? `✕ Obráceně · +${body} ${bt}` : `${body >= 3 ? 'Skoro!' : '✕'} ${prohozena ? 'Jedna prohozená dvojice' : `Stačilo přesunout ${4 - body === 1 ? '1 kartu' : (4 - body) + ' karty'}`} · +${body} ${bt}`;
  ozn('Správné pořadí od nejméně: ' + sprP.map(p => ul.bezc ? p.nazev : `${p.nazev} ${fmt(val(p))} ${j}`).join(', ') + '.');
  panel(body === 4 ? 'ok' : body >= 2 ? 'stejne' : 'ne', ver, veta, P.map(detail).join(''), st.sKolo >= 5 ? 'Výsledek' : 'Další', true);
  // přeskládání (FLIP): každá karta dojede z místa, kde ji hráč viděl; KLID = hned konečný stav
  if (r0) {
    karty.forEach((b, k) => { const r1 = b.getBoundingClientRect(); b.style.transition = 'none'; b.style.transform = `translate(${r0[k].left - r1.left}px,${r0[k].top - r1.top}px)`; });
    void g.offsetWidth;
    karty.forEach(b => { b.style.transition = 'transform .45s cubic-bezier(.2,.8,.2,1)'; b.style.transform = ''; });
    setTimeout(() => karty.forEach(b => { b.style.transition = ''; }), 500);
  }
  q('.kl-dal').focus({ preventScroll: true });
}
// skoro stejné hodnoty (pod přesností tabulek) se počítají jako zaměnitelné
function blizko(x, y) { const d = Math.abs(val(x) - val(y)); return d / Math.max(val(x), val(y), M().eps) <= .05 || d <= M().tol; }
// nejmenší oprava pořadí: karty mimo nejdelší podřadu, která je v pořadí hráče už seřazená (vzestupně, zaměnitelné smí obráceně)
function seradOprava(por) {
  const n = por.length, L = Array(n).fill(1), pr = Array(n).fill(-1);
  for (let i = 0; i < n; i++) for (let k = 0; k < i; k++) if ((val(por[k]) <= val(por[i]) || blizko(por[k], por[i])) && L[k] + 1 > L[i]) { L[i] = L[k] + 1; pr[i] = k; }
  const drz = new Set(); for (let k = L.indexOf(Math.max(...L)); k >= 0; k = pr[k]) drz.add(k);
  return por.filter((p, i) => !drz.has(i));
}
function seradDalsi() { if (st.sKolo >= 5) return konec(); seradKolo(); }

// ---------- konec, album ----------
function konec() {
  zavriPanel(); st.rezim = 'konec'; root.classList.remove('kl-hraje');
  let rek = 0, novy = false, hl = '', pop2 = '';
  if (st.mod === 'serie') {
    novy = st.ok > (ul[rk('rek')] || 0); if (novy) ul[rk('rek')] = st.ok; rek = ul[rk('rek')];
    hl = `<div><b>${st.ok}</b>správně v řadě</div><div${novy && st.chyba ? ' class="kl-novy"' : ''}><b>${rek}</b>${novy && st.chyba ? '🏆 nový rekord' : 'váš rekord'}</div>`;
  }
  else if (st.mod === 'dnes') {
    const d = dnes();   // započítá se jen první hra dne (další jsou na zkoušku)
    if (ul.dnesD !== d.idx) {
      ul.dnyH = dnyHrane().concat(d.idx).slice(-14);   // odehrané dny (tečky v úvodu)
      ul.dnesRada = ul.dnesD === d.idx - 1 ? (ul.dnesRada || 0) + 1 : 1; ul.dnesD = d.idx; ul.dnesOk = st.ok;
    }
    const r = ul.dnesRada;
    hl = `<div><b>${st.ok}</b>z ${DNES_KOL} správně</div><div><b>${r}</b>${r === 1 ? 'den' : r < 5 ? 'dny' : 'dní'} v řadě</div>`;
  }
  else if (st.mod === 'zkoum') hl = `<div><b>${st.ok}</b>správně</div><div><b>${st.kolo}</b>kol</div>`;
  else {
    const k = st.mod === 'odhad' ? 'rekOdhad' : rk('rekSerad2'), max = st.mod === 'odhad' ? 500 : 20;
    novy = st.body > (ul[k] || 0); if (novy) ul[k] = st.body; rek = ul[k];
    hl = `<div><b>${st.body}</b>${`bodů z ${max}`}</div><div><b>${rek}</b>váš rekord</div>`;
  }
  uloz(); if (novy && rek) zvuk('rekord');
  q('.kl-kh').textContent = st.chyba ? '✕ Chyba!' : novy && rek ? '🏆 Nový rekord!' : st.mod === 'dnes' ? 'Dnešní výzva hotová' : st.mod === 'zkoum' ? 'Hotovo' : 'Konec hry';
  q('.kl-kh').classList.toggle('ne', !!st.chyba);
  // chyba v Sérii: obě potraviny vedle sebe, proč to bylo jinak a Podrobnosti – nahoře, před skóre
  const pp = p => `<div class="kl-pp"><span class="kl-mini">${ikona(p)}</span><span>${esc(p.nazev)}</span><small>${esc(p.porce)}</small>${ul.bezc ? '' : `<b>${fmt(val(p))} ${M().j}</b>`}</div>`;
  q('.kl-chybaw').innerHTML = st.chyba ? `<div class="kl-par">${pp(st.chyba.a)}<span class="kl-par-vs" aria-hidden="true">vs</span>${pp(st.chyba.b)}</div>`
    + `<p>${esc(srovnani(st.chyba.a, st.chyba.b))}</p><button type="button" class="kl-proc-b kl-k-det" aria-haspopup="dialog">Podrobnosti</button>` : '';
  q('.kl-chybaw').hidden = !st.chyba;
  q('.kl-vysl').innerHTML = hl;
  const vid = POT.filter(p => st.videno.has(p.id));
  q('.kl-poz').innerHTML = vid.length ? `<h3>${`Poznali jste ${vid.length} ${vid.length === 1 ? 'potravinu' : vid.length < 5 ? 'potraviny' : 'potravin'}`}</h3><div class="kl-mrz">`
    + vid.slice(0, 24).map(p => `<span title="${esc(p.nazev)}${ul.bezc ? '' : `: ${cislo(p.kcal)} kcal`}">${ikona(p)}</span>`).join('') + '</div>' : '';
  const c = !st.chyba && st.prekv;   // u chyby je dvojice nahoře (kl-chybaw)
  // míchaná výzva: skóre po mírách v pořadí dne („Kalorie 2/2 · Sůl 1/2 …“), věta Dvě tváře
  if (st.miry) pop2 = '<p class="kl-dsum">' + [...new Set(st.miry)].map(m => { const s = st.skore[m] || [0, 0];
    return `<span class="kl-dsk" data-m="${m}"><i aria-hidden="true">${MIRY[m].ik}</i>${MIRY[m].n} <b>${s[0]}/${s[1]}</b></span>`; }).join('<span class="kl-dsep" aria-hidden="true">·</span>') + '</p>'
    + (st.dveT ? `<p class="kl-dvet">${esc(st.dveT)}</p>` : '');
  // ikona potraviny, o které věta mluví (srovnani() začíná tou s vyšší hodnotou v míře dvojice)
  if (c) pop2 += `<div class="kl-prek"><span class="kl-mini">${ikona(sM(c.m || miraHry, () => val(c.b) >= val(c.a) ? c.b : c.a))}</span><p><b>${st.miry ? `Dnes vás překvapilo (${MIRY[c.m].n.toLowerCase()}):` : 'Nejzáludnější dvojice:'}</b> ${esc(sM(c.m || miraHry, () => srovnani(c.a, c.b)))}</p></div>`;
  q('.kl-prekw').innerHTML = pop2;
  kKonec.hidden = false; q('.kl-znovu').focus({ preventScroll: true });
}
// úvodní věta podle míry; u cukrů pozor: hra počítá všechny cukry, limit WHO platí jen pro volné (přidané, med, džusy)
const LEAD = {
  kcal: 'Kolik energie mají běžné porce jídla? Často to překvapí. Vyberte, jak chcete hrát.',
  bilk: 'Kolik bílkovin mají běžné porce jídla? Bílkoviny tělo potřebuje na stavbu a obnovu svalů a tkání.',
  cukr: 'Kolik cukrů mají běžné porce? Počítají se všechny cukry – i z ovoce a mléka, které WHO do limitu přidaných cukrů nepočítá.',
  vlak: 'Kolik vlákniny mají běžné porce? WHO radí aspoň 25 g vlákniny denně.',
  sul: 'Kolik soli mají běžné porce? WHO radí méně než 5 g soli denně.' };
let albKat = '';
const akKarta = p => `<button type="button" class="kl-ak${zn(p)}" data-id="${esc(p.id)}" aria-haspopup="dialog" style="--h:${hue(p)}">${ikona(p)}<b>${esc(p.nazev)}</b><small>${esc(p.porce)}</small>${ul.bezc ? '' : `<span>${cislo(p.kcal)} kcal · ${cislo(p.kcal100)}/100 g</span>`}</button>`;
// potraviny této hry v pořadí, jak přišly (s hodnotami, jak byly ve hře – i po 100 g)
const tatoHra = () => [...st.videno].map(id => HRA.find(p => p.id === id) || POT.find(p => p.id === id)).filter(Boolean);
function album() {
  const zn = POT.filter(p => ul.album[p.id]).length, hra = st.rezim !== 'uvod' ? tatoHra() : [];
  if (albKat === 'hra' && st.rezim === 'uvod') albKat = '';
  q('.kl-alb-poc').textContent = `Poznáno ${zn} ze ${POT.length}`;
  q('.kl-alb-f').innerHTML = [...(st.rezim !== 'uvod' ? [['hra', `Tato hra (${hra.length})`]] : []), ['', 'Vše'], ...Object.entries(KAT)]
    .map(([k, n]) => `<button type="button" class="kl-chip" aria-pressed="${k === albKat}" data-k="${k}">${esc(n)}</button>`).join('');
  const sez = ul.albV === 'seznam', g = q('.kl-alb-g');
  qa('.kl-alb-v button').forEach(b => b.setAttribute('aria-pressed', b.dataset.v === (sez ? 'seznam' : 'mriz')));
  g.classList.toggle('sez', sez);
  // mřížka je uvnitř obalu .kl-alb-m: posouvá se blok .kl-alb-g (nápověda posouvání v mřížce nejde – přidala by řádek)
  const dej = h => { g.innerHTML = sez ? h : `<div class="kl-alb-m">${h}</div>`; };
  if (albKat === 'hra') {
    dej(hra.length ? hra.map(sez ? detail : akKarta).join('') : `<p class="muted kl-alb-pr">Potraviny z této hry se tu objeví po první odpovědi.</p>`);
    return;
  }
  // podle abecedy (česky); nepoznané až na konci – mezi poznanými by „?“ prozradilo začáteční písmeno
  const abc = (x, y) => x.nazev.localeCompare(y.nazev, 'cs');
  const vyb = POT.filter(p => !albKat || p.kat === albKat), zn2 = vyb.filter(p => ul.album[p.id]).sort(abc), nez = vyb.filter(p => !ul.album[p.id]).sort(abc);
  if (sez) {   // seznam: podrobnosti pod sebou; nepoznané až na přání (album jinak hru neprozradí)
    dej((zn2.length ? zn2.map(detail).join('') : `<p class="muted kl-alb-pr">Zatím nic poznaného – hrajte a potraviny přibudou.</p>`)
      + (nez.length ? (albVse ? nez.map(detail).join('') : `<button type="button" class="btn ghost kl-alb-vse">Ukázat i nepoznané (${nez.length})</button>`) : ''));
  } else dej(zn2.map(akKarta).join('') + `<div class="kl-ak nezn" aria-label="Zatím nepoznáno"><span class="kl-ak-q">?</span></div>`.repeat(nez.length));
}
let albVse = false;
let albOd = null;
function otevriAlbum(kat, od) {
  albKat = kat; albOd = od || null; clearTimeout(st.timer); if (!pNast.hidden) nast(false);
  album(); kAlb.hidden = false; q('.kl-alb-g').scrollTop = 0; q('.kl-alb-x').focus({ preventScroll: true });
}
function zavriAlbum() {
  if (kAlb.hidden) return; kAlb.hidden = true;
  (albOd || (st.rezim === 'konec' ? q('.kl-znovu') : q('.kl-alb-b'))).focus({ preventScroll: true });
  if (st.rezim === 'vysledek' && (ul.auto || st.chyba) &&!vys.classList.contains('on') && q('.kl-ds').hidden && root.classList.contains('kl-hraje')) pokracuj();   // auto čekalo
}
function uvod() {
  miraHry = null; RNG = Math.random; zrusMezihru(); st.poNavodu = null; st.miry = null; nastavMiru();
  zavriPanel(); st.rezim = 'uvod'; root.classList.remove('kl-hraje', 'kl-full'); kKonec.hidden = kAlb.hidden = true; kUvod.hidden = false;
  const rt = 'rekord', z = M();
  q('[data-rek="serie"]').textContent = ul[rk('rek')] ? `${rt} ${ul[rk('rek')]}` : '';
  q('[data-rek="odhad"]').textContent = ul.rekOdhad ? `${rt} ${ul.rekOdhad}/500` : '';
  // nové bodování Seřaď 4: starý rekord (jiná stupnice) se nezobrazuje, jen jednou vysvětlí, proč rekord chybí
  q('[data-rek="serad"]').textContent = ul[rk('rekSerad2')] ? `${rt} ${ul[rk('rekSerad2')]}/20` : ul[rk('rekSerad')] ? 'nové bodování, rekord od začátku' : '';
  // co porovnáváme: úvodní věta, popisky režimů a pokyn k řazení podle míry
  qa('.kl-mira button').forEach(b => b.setAttribute('aria-pressed', b.dataset.mira === (KCAL() ? 'kcal' : ul.mira)));
  q('.kl-lead').textContent = LEAD[KCAL() ? 'kcal' : ul.mira];
  q('.kl-klid').textContent = (KCAL() ? 'Kalorie jsou energie, kterou tělo potřebuje každý den. ' : '') + 'Žádná potravina není zakázaná. Záleží na množství a na tom, jak často si ji dáte.';
  q('.kl-mod[data-mod="serad"] span').textContent = `Od nejméně ${z.gen}. 5 kol.`;
  q('.kl-s-h b').textContent = `od nejméně ${z.gen}`;
  // Odhadni číslo je hádání čísla – v režimu bez čísel se nedá hrát; jen pro kalorie
  const bOdh = q('.kl-mod[data-mod="odhad"]'); bOdh.disabled = !!ul.bezc || !KCAL();
  if (!KCAL()) q('[data-rek="odhad"]').textContent = 'Jen pro kalorie.';
  else if (ul.bezc) q('[data-rek="odhad"]').textContent = 'Vypnuto v režimu bez čísel (⚙).';
  // Denní výzva: co je dnes na řadě, nebo dnešní výsledek
  const d = dnes(), bD = q('[data-rek="dnes"]');
  if (bD) {
    q('.kl-mod[data-mod="dnes"] span').textContent = `Dnes míchaná: ${d.poradi.map(m => MIRY[m].n.toLowerCase()).join(', ')}. ${DNES_KOL} dvojic.`;
    // stav dne (štítek tvarem i textem) a tečky posledních 7 dní; řada jen když trvá – žádné hlášky o ztrátě
    const hot = ul.dnesD === d.idx, h = dnyHrane(), r = ul.dnesD >= d.idx - 1 ? ul.dnesRada || 0 : 0;
    const tecky = [6, 5, 4, 3, 2, 1, 0].map(k => `<i class="${h.includes(d.idx - k) ? 'ok' : k ? '' : 'dnes'}"></i>`).join('');
    bD.innerHTML = `<span class="kl-dn-st${hot ? ' hot' : ''}">${hot ? `✓ Dnes hotovo ${ul.dnesOk}/${DNES_KOL}` : 'Dnes čeká'}</span>`
      + `<span class="kl-dn-t" aria-hidden="true">${tecky}</span>`
      + `<span class="kl-dn-r">${r >= 2 ? `${r} ${r < 5 ? 'dny' : 'dní'} v řadě` : ''}${hot ? `${r >= 2 ? ' · ' : ''}zítra nová` : ''}</span>`;
  }
  q('.kl-alb-b span').textContent = `${POT.filter(p => ul.album[p.id]).length}/${POT.length}`;
  q('.kl-uvod .kl-alb-b').hidden = !POT.some(p => ul.album[p.id]);   // nováček album nevidí, dokud nic nepozná
}

// ---------- ovládání ----------
bVic.addEventListener('click', () => odpovez('vic'));
bMin.addEventListener('click', () => odpovez('min'));
q('.kl-dal').addEventListener('click', pokracuj);
// „Podrobnosti“ otevře totéž okno s podrobnostmi jako klepnutí na kartu (obsah připravil panel())
q('.kl-proc-b').addEventListener('click', () => {
  clearTimeout(st.timer); vys.classList.remove('auto'); dsPokr = false; dsOd = q('.kl-proc-b');
  q('.kl-ds-b').innerHTML = q('.kl-detw').innerHTML;
  dS.hidden = dSs.hidden = false; q('.kl-ds-z').focus({ preventScroll: true });
});
vys.addEventListener('click', e => { if (vys.classList.contains('auto') && !e.target.closest('a,button')) pokracuj(); });
qa('.kl-mod').forEach(b => b.addEventListener('click', () => start(b.dataset.mod)));
q('.kl-znovu').addEventListener('click', () => start(st.mod));
qa('.kl-mira button').forEach(b => b.addEventListener('click', () => { ul.mira = b.dataset.mira; uloz(); uvod(); }));
q('.kl-jiny').addEventListener('click', uvod);
q('.kl-chybaw').addEventListener('click', e => {   // Podrobnosti k dvojici, na které hra skončila (okno se otevře nad výsledkem)
  const b = e.target.closest('.kl-k-det'); if (!b || !st.chyba) return;
  dsPokr = false; dsOd = b;
  q('.kl-ds-b').innerHTML = `<p class="kl-cmp">${esc(srovnani(st.chyba.a, st.chyba.b))}</p>` + detail(st.chyba.a) + detail(st.chyba.b);
  dS.hidden = dSs.hidden = false; q('.kl-ds-z').focus({ preventScroll: true });
});
q('.kl-uvod .kl-alb-b').addEventListener('click', e => otevriAlbum('', e.currentTarget));
q('.kl-konec .kl-alb-b').addEventListener('click', e => otevriAlbum(st.videno.size ? 'hra' : '', e.currentTarget));
q('.kl-bhist').addEventListener('click', e => otevriAlbum('hra', e.currentTarget));   // historie této hry
q('.kl-alb-x').addEventListener('click', zavriAlbum);
// karta v albu → stejné okno Podrobnosti (v „Tato hra“ s hodnotami, jak byly ve hře)
qa('.kl-alb-v button').forEach(b => b.addEventListener('click', () => { ul.albV = b.dataset.v; uloz(); album(); q('.kl-alb-g').scrollTop = 0; }));
q('.kl-alb-g').addEventListener('click', e => {
  if (e.target.closest('.kl-alb-vse')) { albVse = true; album(); return; }
  const b = e.target.closest('.kl-ak[data-id]'); if (!b) return;
  const p = (albKat === 'hra' ? tatoHra() : POT).find(x => String(x.id) === b.dataset.id); if (!p) return;
  dsPokr = false; dsOd = b; q('.kl-ds-b').innerHTML = detail(p);
  dS.hidden = dSs.hidden = false; q('.kl-ds-z').focus({ preventScroll: true });
});
q('.kl-alb-f').addEventListener('click', e => { const b = e.target.closest('.kl-chip'); if (b) { albKat = b.dataset.k; album(); } });
oRange.addEventListener('input', () => { oZobraz(); if (+oRange.value % 50 === 0) zvuk('tik'); });
q('.kl-o-tip').addEventListener('click', odhadTip);
q('.kl-s-ok').addEventListener('click', seradOver);
// podrobnosti ke kartě: klepnutí na kartu nebo ⓘ; v automatickém režimu zastaví a zavření (✕) jde dál
const dS = q('.kl-ds'); let dsPokr = false;
let dsOd = null;
function ukazDetail(el) {
  dsOd = null;
  const p = el._p, par = st.rezim === 'vysledek' && (el === st.elA || el === st.elB);
  if (!p || (el === st.elB && !par)) return;   // hádanou kartu před odpovědí neprozradit
  dsPokr = par && (ul.auto || !!st.chyba) && !vys.classList.contains('on'); clearTimeout(st.timer);   // čekalo auto / výsledek po chybě
  if (!ul.detOk) { ul.detOk = true; uloz(); }   // nápověda „klepnutím podrobnosti“ už není potřeba
  q('.kl-ds-b').innerHTML = par ? `<p class="kl-cmp">${esc(srovnani(st.a, st.b))}</p>` + detail(st.a) + detail(st.b) : detail(p);
  dS.hidden = dSs.hidden = false; q('.kl-ds-z').focus({ preventScroll: true });
}
function zavriDetail() {
  if (dS.hidden) return; dS.hidden = dSs.hidden = true;
  if (dsPokr) { dsPokr = false; pokracuj(); } else (dsOd || deck).focus({ preventScroll: true });
}
const dSs = q('.kl-ds-s');
[q('.kl-ds-z'), dSs].forEach(e => e.addEventListener('click', zavriDetail));
deck.addEventListener('click', e => { const c = e.target.closest('.kl-c'); if (c && (c === st.elA || c === st.elB) && !e.target.closest('button')) ukazDetail(c); });
// ---------- návod: poprvé před Sérií / Zkoumáním, kdykoli z úvodu ----------
let navOd = null;
function navod(poStartu, od) {
  navOd = od || null; clearTimeout(st.timer); if (!pNast.hidden) nast(false);
  const sirka = matchMedia('(orientation:landscape) and (min-width:600px)').matches;
  q('.kl-nv-a').innerHTML = (sirka ? '<b>Vlevo</b>' : '<b>Nahoře</b>') + (ul.bezc ? ' je první porce.' : KCAL() ? ' je známá porce i s kaloriemi.' : ` je známá porce i s gramy ${M().gen}.`);
  q('.kl-nv-c').innerHTML = (sirka ? '<b>Vpravo</b>' : '<b>Velká karta</b>') + ' je porce, kterou hádáte: má víc, nebo míň ' + (!KCAL() ? M().gen + '?' : ul.bezc ? 'energie?' : 'kalorií?');
  q('.kl-nv-o').innerHTML = !DOTYK ? 'Šipka <b>↑ = víc</b>, <b>↓ = míň</b>, nebo tlačítka pod kartami.'
    : ul.ovl === 'tl' ? 'Klepněte na <b>▲ Víc</b>, nebo <b>▼ Míň</b>.'
    : ul.ovl === 'tah' ? 'Táhněte kartu <b>nahoru = víc</b>, <b>dolů = míň</b>.'
    : 'Táhněte kartu <b>nahoru = víc</b>, <b>dolů = míň</b>, nebo použijte tlačítka.';
  q('.kl-nv-p').textContent = DOTYK ? 'Ovládání (tah, nebo tlačítka) změníte v nastavení ⚙.' : 'Další volby najdete v nastavení ⚙.';
  kNav.classList.remove('s2'); q('#kl-nv-h').textContent = 'Jak se hraje';
  kNav.dataset.start = '';   // poprvé jen návod, bez druhého kroku s nastavením (to je pod ⚙)
  q('.kl-nv-ok').textContent = poStartu ? 'Hrát' : 'Rozumím';
  kNav.hidden = false; q('.kl-nv-ok').focus({ preventScroll: true });
}
function zavriNavod() {
  if (kNav.hidden) return;
  const box = q('.kl-nv-nast');
  if (kNav.dataset.start && !kNav.classList.contains('s2')) {   // poprvé: po návodu ještě nastavení k potvrzení
    box.append(...pNast.children); sync(); kNav.classList.add('s2'); q('#kl-nv-h').textContent = 'Nastavení';
    q('.kl-nv-ok').textContent = 'Hrát'; kNav.scrollTop = 0; q('.kl-nv-ok').focus({ preventScroll: true }); return;
  }
  if (kNav.classList.contains('s2')) { pNast.append(...box.children); kNav.classList.remove('s2'); }
  kNav.hidden = true;
  if (!ul.navod) { ul.navod = true; uloz(); }
  if (st.poNavodu) { const f = st.poNavodu; st.poNavodu = null; f(); }
  (navOd || deck).focus({ preventScroll: true });
  if (st.rezim === 'vysledek' && (ul.auto || st.chyba) &&!vys.classList.contains('on') && q('.kl-ds').hidden && root.classList.contains('kl-hraje')) pokracuj();   // auto čekalo
}
q('.kl-nv-ok').addEventListener('click', zavriNavod);
q('.kl-bnav').addEventListener('click', e => navod(false, e.currentTarget));
// ---------- ✕ uprostřed rozehrané hry: zeptat se ----------
let odchod = false;
const bX = q('.kl-top .kl-x');
const rozehrano = () => root.classList.contains('kl-hraje') && (st.kolo + st.oKolo + st.sKolo > 0 || (st.mod === 'serad' && st.sPor && st.sPor.length > 0));
function hratDal() {
  kOp.hidden = true; bX.focus({ preventScroll: true });
  if (st.rezim === 'vysledek' && (ul.auto || st.chyba) &&!vys.classList.contains('on') && q('.kl-ds').hidden) pokracuj();   // auto čekalo
}
bX.addEventListener('click', e => {
  if (odchod || !rozehrano()) return;
  e.preventDefault(); clearTimeout(st.timer); kOp.hidden = false; q('.kl-op-dal').focus({ preventScroll: true });
});
q('.kl-op-dal').addEventListener('click', hratDal);
q('.kl-op-konec').addEventListener('click', () => {
  if (st.mod === 'serie' && st.ok > (ul[rk('rek')] || 0)) { ul[rk('rek')] = st.ok; uloz(); }   // rekord série neztratit
  odchod = true; kOp.hidden = true; bX.click();
});
// nastavení
const pNast = q('.kl-nast'), bNast = q('.kl-bnast');
function zmenaPotravin() {   // jiné potraviny = nová hra (rekord série se neztratí)
  if (st.mod === 'serie' && st.ok > (ul[rk('rek')] || 0)) ul[rk('rek')] = st.ok;
  uloz(); nast(false); if (root.classList.contains('kl-hraje')) start(st.mod);
}
qa('input[name="kl-sada"]').forEach(r => r.addEventListener('change', () => { if (r.checked) { ul.sada = r.value; zmenaPotravin(); } }));
qa('input[name="kl-g100"]').forEach(r => r.addEventListener('change', () => { if (r.checked) { ul.g100 = r.value === '1'; zmenaPotravin(); } }));
// režim bez čísel: kalorie se ukážou až v Podrobnostech; rozehraná hra začne znovu (Odhadni číslo → zpět na výběr režimu)
const bezCisel = () => root.classList.toggle('kl-bezc', !!ul.bezc);
bezCisel();
qa('input[name="kl-bezc"]').forEach(r => r.addEventListener('change', () => {
  if (!r.checked) return; ul.bezc = r.value === '1'; bezCisel();
  if (st.mod === 'serie' && st.ok > (ul[rk('rek')] || 0)) ul[rk('rek')] = st.ok;
  uloz(); nast(false);
  if (root.classList.contains('kl-hraje')) { if (st.mod === 'odhad' && ul.bezc) uvod(); else start(st.mod); }
  else if (st.rezim === 'uvod') uvod();
}));
const sync = () => { qa('input[name="kl-bezc"]').forEach(r => { r.checked = r.value === (ul.bezc ? '1' : '0'); }); qa('input[name="kl-auto"]').forEach(r => { r.checked = r.value === (ul.auto ? '1' : '0'); }); qa('input[name="kl-g100"]').forEach(r => { r.checked = r.value === (ul.g100 ? '1' : '0'); }); qa('input[name="kl-sada"]').forEach(r => { r.checked = r.value === ul.sada; }); qa('input[name="kl-ovl"]').forEach(r => { r.checked = r.value === ul.ovl; }); };
qa('input[name="kl-auto"]').forEach(r => r.addEventListener('change', () => { if (r.checked) { ul.auto = r.value === '1'; uloz(); } }));
qa('input[name="kl-ovl"]').forEach(r => r.addEventListener('change', () => { if (r.checked) { ul.ovl = r.value; uloz(); ovladani(); } }));
const nast = on => { pNast.hidden = !on; bNast.setAttribute('aria-expanded', on ? 'true' : 'false'); if (on) { sync(); pNast.querySelector('input:not([hidden] *)').focus(); } };
bNast.addEventListener('click', e => { e.stopPropagation(); nast(pNast.hidden); });
naslouchej(document, 'click', e => { if (!pNast.hidden && !e.target.closest('.kl-nast,.kl-bnast')) nast(false); });
if (!DOTYK) qa('.kl-jen-dotyk').forEach(e => { e.hidden = true; });
naslouchej(window, 'keydown', e => {
  if (!kOp.hidden) { if (e.key === 'Escape') hratDal(); return; }
  if (!kNav.hidden) { if (e.key === 'Escape') zavriNavod(); return; }
  if (!dS.hidden) { if (e.key === 'Escape') zavriDetail(); return; }
  if (!kAlb.hidden) { if (e.key === 'Escape') zavriAlbum(); return; }
  if (e.key === 'Escape') { if (!pNast.hidden) { nast(false); bNast.focus(); } return; }
  if (e.target.closest && e.target.closest('input,textarea,select')) { if (e.key === 'Enter' && st.mod === 'odhad') odhadTip(); return; }
  const k = e.key.toLowerCase();
  if (st.rezim === 'mezihra') { if ((k === 'enter' || k === ' ') && mzmHotovo) { e.preventDefault(); mzmHotovo(); } return; }   // šipky během mezihry neodpovídají
  if (st.rezim === 'otazka' && (k === 'arrowup' || k === 'w')){ e.preventDefault(); odpovez('vic'); }
  else if (st.rezim === 'otazka' && (k === 'arrowdown' || k === 's')) { e.preventDefault(); odpovez('min'); }
  else if (st.rezim === 'vysledek' && (k === 'enter' || k === ' ') && !(e.target.closest && e.target.closest('button,a'))) { e.preventDefault(); pokracuj(); }
});
// tah kartou: karta jde za prstem (i myší), natáčí se, razítko VÍC / MÍŇ; při překročení hranice „plácne“ a cvakne
let tah = null; const HRANICE = 70;
deck.addEventListener('pointerdown', e => {
  if (e.target.closest('a,button') || st.rezim !== 'otazka' || !st.elB || !st.elB.contains(e.target) || (DOTYK && ul.ovl === 'tl')) return;
  tah = { id: e.pointerId, y: e.clientY, x: e.clientX, t: performance.now(), dx: 0, dy: 0, za: 0 }; st.elB.classList.remove('kl-ukaz');
  st.elB.classList.add('tah'); try { st.elB.setPointerCapture(e.pointerId); } catch (er) { /* nic */ }
});
deck.addEventListener('pointermove', e => {
  if (!tah || e.pointerId !== tah.id) return;
  tah.dx = e.clientX - tah.x; tah.dy = e.clientY - tah.y;
  const el = st.elB, k = Math.max(-1, Math.min(1, -tah.dy / HRANICE));
  el.style.transform = `translate(${tah.dx * .5}px,${tah.dy}px) rotate(${tah.dx * .06 + tah.dy * .02}deg)`;
  const sv = el.querySelector('.kl-st-v'), sm = el.querySelector('.kl-st-m');
  sv.style.opacity = Math.max(0, k); sm.style.opacity = Math.max(0, -k);
  const za = Math.abs(tah.dy) >= HRANICE ? Math.sign(-tah.dy) : 0;
  if (za && za !== tah.za) { const s = za > 0 ? sv : sm; s.classList.remove('plac'); void s.offsetWidth; s.classList.add('plac'); vib(8); zvuk('plac'); }
  tah.za = za;
});
const pust = (e, zrus) => {
  if (!tah || e.pointerId !== tah.id) return;
  const el = st.elB, { dx, dy } = tah, rychle = Math.abs(dy) / Math.max(1, performance.now() - tah.t) > .5;
  tah = null; el.classList.remove('tah');
  const sv = el.querySelector('.kl-st-v'), sm = el.querySelector('.kl-st-m');
  const hotovo = !zrus && Math.abs(dy) > Math.abs(dx) * .8 && (Math.abs(dy) >= HRANICE || (rychle && Math.abs(dy) > 30));
  el.style.transform = ''; sv.style.opacity = sm.style.opacity = ''; sv.classList.remove('plac'); sm.classList.remove('plac');
  if (hotovo) odpovez(dy < 0 ? 'vic' : 'min');
};
deck.addEventListener('pointerup', e => pust(e, false)); deck.addEventListener('pointercancel', e => pust(e, true));
// tah po výsledku = další (jen na kartě nebo panelu, ne v posuvníku)
let tah2 = null;
root.addEventListener('pointerdown', e => { if (st.rezim === 'vysledek' && !e.target.closest('a,button,input,.kl-nast,.kl-det,.kl-ds,.kl-ds-s')) tah2 = { y: e.clientY, id: e.pointerId }; });
root.addEventListener('pointerup', e => { if (tah2 && e.pointerId === tah2.id && Math.abs(e.clientY - tah2.y) > 60) pokracuj(); tah2 = null; });

q('.kl-pocet').textContent = POT.length; ovladani(); uvod();
if (TEST) window.__kal = { st, POT, odpovez, pokracuj, start, konec, ul, srovnani, rys, vyber, odhadTip, seradKlik, seradOver, otevriAlbum, zavriAlbum, tatoHra, uvod, dnes, mira, dalMezihra: () => mzmHotovo && mzmHotovo() };
})();
