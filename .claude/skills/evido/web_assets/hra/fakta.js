/* Pravda, nebo lež? a Kvíz – hry nad ověřenými tvrzeními o zdraví (obsah.json → výroky vložené do stránky jako #fk-data).
   Vzhled a ovládání sdílí s Víc, nebo míň? (třídy kl-*). Pravda, nebo lež?: karta s výrokem, tah nahoru = pravda,
   dolů = lež (nebo tlačítka / šipky). Kvíz: otázka a 4 odpovědi (klepnutí nebo klávesy 1–4).
   Režimy: Série (jedna chyba a konec) a 10 otázek. Žádná osobní data; rekordy jen v localStorage. */
(() => {
'use strict';
const root = document.getElementById('fakta'); if (!root) return;
const UKLID = new AbortController(); const zije = () => root.isConnected || (UKLID.abort(), false);
const naslouchej = (t, ev, f) => t.addEventListener(ev, e => { if (zije()) f(e); }, { signal: UKLID.signal });
const q = s => root.querySelector(s), qa = s => [...root.querySelectorAll(s)];
const HRA = root.dataset.hra === 'kviz' ? 'kviz' : 'pravda';
const DOTYK = matchMedia('(pointer:coarse)').matches;
const KLID = matchMedia('(prefers-reduced-motion: reduce)').matches;

let V = []; try { V = JSON.parse(document.getElementById('fk-data').textContent) || []; } catch (e) { V = []; }
// Kvíz: skutečné otázky se 4 odpověďmi (kviz.json; správná je v datech první, hra je míchá). Bez nich starý režim nad výroky.
let Q = []; try { const el = document.getElementById('fk-otazky'); Q = el ? JSON.parse(el.textContent) || [] : []; } catch (e) { Q = []; }
const KLIC = 'evFakta1';
let ul = { rek: { pravda: 0, kviz: 0 }, navod: { pravda: false, kviz: false }, tut: false, zn: { pravda: {}, kviz: {} } };
try { const u = JSON.parse(localStorage.getItem(KLIC) || 'null'); if (u && typeof u === 'object') ul = { rek: Object.assign(ul.rek, u.rek), navod: Object.assign(ul.navod, u.navod), tut: !!u.tut, zn: Object.assign(ul.zn, u.zn) }; } catch (e) { /* bez úložiště */ }
const uloz = () => { try { localStorage.setItem(KLIC, JSON.stringify(ul)); } catch (e) { /* bez úložiště */ } };
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const zamichej = a => { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.random() * (i + 1) | 0; [a[i], a[j]] = [a[j], a[i]]; } return a; };
const hue = s => [...String(s)].reduce((a, c) => (a * 31 + c.charCodeAt(0)) % 360, 7);
const KOL = 10;
// paměť: co hráč umí (2), co se učí (1 = jednou správně po chybě) a kde chyboval (0); chyby se vracejí dřív, umím později
const ZN = () => ul.zn[HRA] || (ul.zn[HRA] = {});
const poradi = (a, klic) => a.map(x => [x, (ZN()[klic(x)] ?? 1) + Math.random() * 1.6]).sort((x, y) => y[1] - x[1]).map(x => x[0]);   // pop() bere od konce = nejnižší skóre
function zapamatuj(id, ok) {
  const z = ZN(), pred = z[id];
  z[id] = ok ? (pred === 0 ? 1 : 2) : 0;
  if (ok && pred === 0) st.oprav++;
  uloz();
}
const OTAZKY = HRA === 'kviz' && Q.length >= KOL;
// síla důkazu podle typu zdroje (obsah.json: dukaz)
const SILA = { mec: 'souhrn studií', kopi: 'odborné doporučení nebo randomizovaná studie', dyka: 'pozorovací studie' };
const zdroj = v => `<p class="fk-zdroj">${SILA[v.dukaz] ? esc(SILA[v.dukaz]) + ' · ' : ''}${v.pmid
  ? `<a href="https://pubmed.ncbi.nlm.nih.gov/${esc(v.pmid)}/" target="_blank" rel="noopener">${esc(v.zdroj)}</a>`
  : v.url ? `<a href="${esc(v.url)}" target="_blank" rel="noopener">${esc(v.zdroj)}</a>` : esc(v.zdroj)}</p>`;
const vysvetli = v => `<div class="fk-vys"><p class="fk-vt"><span class="chip ${v.pravda ? 'ok' : 'bad'}">${v.pravda ? 'pravda' : 'lež'}</span> ${esc(v.t)}</p>`
  + `<p class="fk-arg">${esc(v.arg)}</p>${zdroj(v)}</div>`;

// ---------- prvky ----------
const kUvod = q('.kl-uvod'), kKonec = q('.kl-konec'), kNav = q('.kl-navod'), kOp = q('.kl-opust');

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
const vys = q('.kl-vys'), sr = q('.kl-sr'), hraEl = q('.fk-hra');
const ozn = t => { sr.textContent = ''; setTimeout(() => { sr.textContent = t; }, 50); };
const st = { mod: null, rezim: 'uvod', kolo: 0, ok: 0, serie: 0, chyba: null, balicek: [], qbal: [], ot: null, videno: new Set(), chyby: [] };

function hud() {
  const h = q('.kl-h1'), k = Math.min(st.kolo + (st.rezim === 'otazka' ? 1 : 0), KOL);
  const t = st.mod === 'serie' ? ['Série', `<b>${st.serie}</b>`, `Série ${st.serie}`]
    : ['Správně', `<b>${st.ok}</b><span class="kl-hz">· ${k}/${KOL}</span>`, `Správně ${st.ok}, otázka ${k} z ${KOL}`];
  h.innerHTML = `<span class="kl-hl">${t[0]}</span>${t[1]}`; q('.kl-hsr').textContent = t[2];
}
const pop = () => { if (KLID) return; const s = q('.kl-h1'); s.classList.remove('kl-pop'); void s.offsetWidth; s.classList.add('kl-pop'); };
// další výrok z balíčku (každé tvrzení jednou, pak znovu zamíchat); u Kvízu bez dvou podob téhož tvrzení
function dalsiVyrok(krome) {
  for (let pokus = 0; pokus < 2; pokus++) {
    if (!st.balicek.length) st.balicek = poradi(V, v => v.id).reverse();   // výroky se berou od začátku
    const i = st.balicek.findIndex(v => !krome.has(v.id)); if (i >= 0) return st.balicek.splice(i, 1)[0];
    st.balicek = [];
  }
  return V[0];
}

// ---------- otázka ----------
function otazka() {
  st.rezim = 'otazka'; zavriPanel(); hud();
  if (HRA === 'pravda') {
    // každé tvrzení jen v jedné podobě, dokud se neprojdou všechna
    if (st.videno.size >= new Set(V.map(x => x.id)).size) st.videno.clear();
    const v = dalsiVyrok(st.videno); st.videno.add(v.id); st.ot = { v };
    const c = q('.fk-karta'); c.className = 'fk-karta'; c.style.setProperty('--h', hue(v.id)); c.style.transform = '';
    q('.fk-text').textContent = v.t; q('.fk-stav').textContent = '';
    // ukázka tahu: dokud hráč poprvé neodpoví, karta sama povyjede nahoru (pravda) a dolů (lež)
    if (!ul.tut) c.classList.add('kl-ukaz');
    q('.fk-ot').textContent = ul.tut ? 'Pravda, nebo lež?' : (DOTYK ? 'Táhněte nahoru = pravda, dolů = lež' : 'Táhněte kartu, nebo šipky ↑ ↓');
    if (!KLID) { c.classList.add('fk-in'); setTimeout(() => c.classList.remove('fk-in'), 300); }
    tlacitka(true); ozn(`${v.t} Pravda, nebo lež?`);
  } else if (OTAZKY) {
    // skutečná otázka: každá jednou za hru (balíček), odpovědi zamíchané
    if (!st.qbal.length) st.qbal = poradi(Q, o => o.id);
    const o = st.qbal.pop();
    st.ot = { o, moznosti: zamichej(o.odpovedi.map((t, i) => ({ t, ok: i === 0 }))) };
    q('.fk-otazka').textContent = o.otazka;
    q('.fk-odp').innerHTML = st.ot.moznosti.map((v, i) => `<button type="button" class="fk-o" data-i="${i}"><span class="fk-pis" aria-hidden="true">${'ABCD'[i]}</span><span>${esc(v.t)}</span></button>`).join('');
    ozn(o.otazka + ' ' + st.ot.moznosti.map((v, i) => `${'ABCD'[i]}: ${v.t}`).join('. '));
  } else {
    // „Co platí?“ = 1 pravdivý výrok + 3 nepravdivé; „Co je mýtus?“ = naopak – vždy 4 různá tvrzení
    const hledaPravdu = Math.random() < .6, pouzite = new Set(), moznosti = [];
    const vezmi = pravda => { let v; for (let n = 0; n < 200; n++) { v = dalsiVyrok(pouzite); if (v.pravda === pravda) break; st.balicek.push(v); } pouzite.add(v.id); return v; };
    moznosti.push(vezmi(hledaPravdu)); for (let i = 0; i < 3; i++) moznosti.push(vezmi(!hledaPravdu));
    st.ot = { hledaPravdu, moznosti: zamichej(moznosti) };
    q('.fk-otazka').textContent = hledaPravdu ? 'Co z toho platí?' : 'Co z toho je mýtus?';
    q('.fk-odp').innerHTML = st.ot.moznosti.map((v, i) => `<button type="button" class="fk-o" data-i="${i}"><span class="fk-pis" aria-hidden="true">${'ABCD'[i]}</span><span>${esc(v.t)}</span></button>`).join('');
    ozn(q('.fk-otazka').textContent + ' ' + st.ot.moznosti.map((v, i) => `${'ABCD'[i]}: ${v.t}`).join('. '));
  }
}
const tlacitka = on => { qa('.fk-vol button').forEach(b => { b.disabled = !on; }); };

function vyhodnot(ok, verdikt, obsah) {
  st.kolo++;
  if (ok) { st.ok++; st.serie++; pop(); } else { st.serie = 0; if (st.mod === 'serie') st.chyba = true; }
  st.rezim = 'vysledek'; hud();
  vys.classList.remove('ok', 'ne'); vys.classList.add('on', ok ? 'ok' : 'ne');
  q('.kl-ver').textContent = verdikt; q('.fk-panel').innerHTML = obsah;
  const posledni = st.chyba || (st.mod === 'kolo' && st.kolo >= KOL);
  q('.kl-dal').textContent = posledni ? 'Výsledek' : 'Další';
  root.style.setProperty('--vysH', vys.offsetHeight + 'px'); root.classList.add('kl-res');
  ozn(verdikt + ' ' + vys.querySelector('.fk-panel').textContent);
  q('.kl-dal').focus({ preventScroll: true });
}
function zavriPanel() { vys.classList.remove('on'); root.classList.remove('kl-res'); }

function odpovezPravda(rekl) {   // rekl: true = pravda, false = lež
  if (st.rezim !== 'otazka' || !kNav.hidden || !kOp.hidden) return;
  const v = st.ot.v, ok = rekl === v.pravda, c = q('.fk-karta');
  tlacitka(false); c.style.transform = ''; c.classList.remove('kl-ukaz');
  if (!ul.tut) { ul.tut = true; uloz(); }
  c.classList.add(ok ? 'ok' : 'ne', rekl ? 'fk-up' : 'fk-dn');
  q('.fk-stav').textContent = v.pravda ? 'Pravda' : 'Lež';
  if (!ok) st.chyby.push({ t: v.t + (v.pravda ? ' – platí.' : ' – neplatí.'), arg: v.arg, z: v });
  zapamatuj(v.id, ok);
  vyhodnot(ok, ok ? '✓ Správně!' : '✕ Chyba!', `<p class="fk-arg">${esc(v.arg)}</p>${zdroj(v)}`);
}
function odpovezKviz(i) {
  if (st.rezim !== 'otazka' || !kNav.hidden || !kOp.hidden) return;
  if (st.ot.o) {   // skutečná otázka
    const m = st.ot.moznosti, sp = m.findIndex(v => v.ok), ok = i === sp, o = st.ot.o;
    qa('.fk-o').forEach((b, j) => { b.disabled = true; b.classList.toggle('ok', j === sp); b.classList.toggle('ne', j === i && !ok); });
    if (!ok) st.chyby.push({ t: o.otazka + ' ' + m[sp].t, arg: o.vysvetleni, z: o });
    zapamatuj(o.id, ok);
    return vyhodnot(ok, ok ? '✓ Správně!' : '✕ Chyba!',
      `<div class="fk-vys"><p class="fk-vt">${ok ? '' : 'Správně je: '}<b>${esc(m[sp].t)}</b></p><p class="fk-arg">${esc(o.vysvetleni)}</p>${zdroj(o)}</div>`);
  }
  const m = st.ot.moznosti, sp = m.findIndex(v => v.pravda === st.ot.hledaPravdu), ok = i === sp;
  qa('.fk-o').forEach((b, j) => { b.disabled = true; b.classList.toggle('ok', j === sp); b.classList.toggle('ne', j === i && !ok); });
  vyhodnot(ok, ok ? '✓ Správně!' : '✕ Chyba!',
    vysvetli(m[sp]) + (ok ? '' : `<p class="fk-tvoje">Vaše odpověď:</p>` + vysvetli(m[i])));
}
function dalsi() {
  if (st.rezim !== 'vysledek') return;
  if (st.chyba || (st.mod === 'kolo' && st.kolo >= KOL)) return konec();
  otazka();
}

// ---------- začátek a konec ----------
function start(mod) {
  if (V.length < 8) return;
  Object.assign(st, { mod, kolo: 0, ok: 0, serie: 0, chyba: null, balicek: poradi(V, v => v.id).reverse(), qbal: poradi(Q, o => o.id), videno: new Set(), chyby: [], oprav: 0 });
  kUvod.hidden = kKonec.hidden = kOp.hidden = true; root.classList.add('kl-full', 'kl-hraje'); hraEl.hidden = false;
  otazka();
  if (!ul.navod[HRA]) navod();
}
function konec() {
  zavriPanel(); st.rezim = 'konec'; root.classList.remove('kl-hraje');
  let novy = false;
  if (st.mod === 'serie') { novy = st.ok > ul.rek[HRA]; if (novy) { ul.rek[HRA] = st.ok; uloz(); } }
  q('.kl-kh').textContent = st.mod === 'serie' ? (novy && st.ok ? '🏆 Nový rekord!' : 'Konec série')
    : st.ok === KOL ? 'Bez chyby!' : 'Hotovo';
  // co si odnést: tvrzení a otázky, u kterých hráč chyboval, s vysvětlením a zdrojem (nejvýš 5)
  // paměť: kolik dřívějších chyb hráč teď zvládl a kolik z celé sady už umí
  const zn = ZN(), celk = OTAZKY ? Q.length : new Set(V.map(v => v.id)).size, umi = Object.values(zn).filter(x => x === 2).length;
  const pamet = (st.oprav ? `<p class="fk-pam"><b>Napravili jste ${st.oprav} ${st.oprav === 1 ? 'dřívější chybu' : st.oprav < 5 ? 'dřívější chyby' : 'dřívějších chyb'}.</b> ` : '<p class="fk-pam">')
    + `Umíte ${Math.min(umi, celk)} z ${celk} ${OTAZKY ? 'otázek' : 'tvrzení'}. Co jste spletli, se vrátí v příštích hrách.</p>`;
  q('.fk-odnes').innerHTML = pamet + (st.chyby.length ? '<h3>Co si odnést</h3>' + st.chyby.slice(-5).map(c => `<div class="fk-vys"><p class="fk-vt"><b>${esc(c.t)}</b></p><p class="fk-arg">${esc(c.arg)}</p>${zdroj(c.z)}</div>`).join('') : '');
  q('.kl-vysl').innerHTML = st.mod === 'serie'
    ? `<div><b>${st.ok}</b>správně v řadě</div>${ul.rek[HRA] ? `<div${novy && st.ok ? ' class="kl-novy"' : ''}><b>${ul.rek[HRA]}</b>váš rekord</div>` : ''}`
    : `<div><b>${st.ok}</b>správně</div><div><b>${KOL}</b>otázek</div>`;
  kKonec.hidden = false; q('.kl-znovu').focus({ preventScroll: true });
}
function uvod() {
  zavriPanel(); st.rezim = 'uvod'; root.classList.remove('kl-hraje', 'kl-full'); kKonec.hidden = true; hraEl.hidden = true; kUvod.hidden = false;
  q('[data-rek="serie"]').textContent = ul.rek[HRA] ? `rekord ${ul.rek[HRA]}` : '';
}
function navod() { kNav.hidden = false; q('.kl-nv-ok').focus({ preventScroll: true }); }
function zavriNavod() { kNav.hidden = true; if (!ul.navod[HRA]) { ul.navod[HRA] = true; uloz(); } }

// ---------- ovládání ----------
qa('.kl-mod').forEach(b => b.addEventListener('click', () => start(b.dataset.mod)));
q('.kl-znovu').addEventListener('click', () => start(st.mod));
q('.kl-jiny').addEventListener('click', uvod);
let dalPu = 0;   // Chrome po švihu kartou někdy po klepnutí nepošle click – dotyk vyřídí pointerup, click se pak neopakuje
let dalPd = false;
q('.kl-dal').addEventListener('pointerdown', () => { dalPd = true; });
q('.kl-dal').addEventListener('pointerup', e => { const z = dalPd; dalPd = false; if (e.pointerType === 'mouse' || !z) return; dalPu = Date.now(); dalDuch = true; dalsi(); });
q('.kl-dal').addEventListener('click', () => { if (Date.now() - dalPu < 700) return; dalsi(); });
// po dotyku na „Další“ pošle prohlížeč ještě dodatečný click na totéž místo – tam už je tlačítko nové otázky (▼ Lež);
// ten klik zahodit, jinak by se další otázka sama zodpověděla
// (jen první click do 400 ms – rychlé vědomé klepnutí na odpověď hned potom už projde)
let dalDuch = false;
document.addEventListener('click', e => { const duch = dalDuch && Date.now() - dalPu < 400; dalDuch = false; if (duch && !e.target.closest('.kl-dal')) { e.preventDefault(); e.stopImmediatePropagation(); } }, true);
q('.kl-nv-ok').addEventListener('click', zavriNavod);
q('.kl-bnav').addEventListener('click', navod);
if (HRA === 'pravda') {
  q('.fk-ano').addEventListener('click', () => odpovezPravda(true));
  q('.fk-ne').addEventListener('click', () => odpovezPravda(false));
  // tah kartou: nahoru = pravda, dolů = lež (od 70 px nebo rychlým švihem)
  const c = q('.fk-karta'); let y0 = null, t0 = 0;
  c.addEventListener('pointerdown', e => { if (st.rezim !== 'otazka') return; y0 = e.clientY; t0 = performance.now(); c.setPointerCapture(e.pointerId); c.classList.add('tah'); c.classList.remove('kl-ukaz'); });
  c.addEventListener('pointermove', e => { if (y0 == null) return; const d = e.clientY - y0; c.style.transform = `translateY(${d}px) rotate(${d / 40}deg)`;
    c.classList.toggle('fk-k-up', d < -30); c.classList.toggle('fk-k-dn', d > 30); });
  const pust = e => { if (y0 == null) return; const d = e.clientY - y0, rych = Math.abs(d) / Math.max(1, performance.now() - t0); y0 = null;
    c.classList.remove('tah', 'fk-k-up', 'fk-k-dn');
    if (Math.abs(d) > 70 || (Math.abs(d) > 30 && rych > .6)) odpovezPravda(d < 0); else c.style.transform = ''; };
  c.addEventListener('pointerup', pust); c.addEventListener('pointercancel', pust);
} else q('.fk-odp').addEventListener('click', e => { const b = e.target.closest('.fk-o'); if (b) odpovezKviz(+b.dataset.i); });
// ✕ uprostřed rozehrané hry: zeptat se
let odchod = false; const bX = q('.kl-top .kl-x');
bX.addEventListener('click', e => { if (odchod || !root.classList.contains('kl-hraje') || !st.kolo) return; e.preventDefault(); kOp.hidden = false; q('.kl-op-dal').focus({ preventScroll: true }); });
q('.kl-op-dal').addEventListener('click', () => { kOp.hidden = true; bX.focus({ preventScroll: true }); });
q('.kl-op-konec').addEventListener('click', () => { if (st.mod === 'serie' && st.ok > ul.rek[HRA]) { ul.rek[HRA] = st.ok; uloz(); } odchod = true; kOp.hidden = true; bX.click(); });
naslouchej(window, 'keydown', e => {
  if (!kOp.hidden) { if (e.key === 'Escape') q('.kl-op-dal').click(); return; }
  if (!kNav.hidden) { if (e.key === 'Escape') zavriNavod(); return; }
  if (!root.classList.contains('kl-hraje') || e.altKey || e.ctrlKey || e.metaKey) return;
  if (st.rezim === 'otazka') {
    if (HRA === 'pravda' && (e.key === 'ArrowUp' || e.key === 'ArrowDown')) { e.preventDefault(); odpovezPravda(e.key === 'ArrowUp'); }
    if (HRA === 'kviz' && /^[1-4]$/.test(e.key)) { e.preventDefault(); odpovezKviz(+e.key - 1); }
  } else if (st.rezim === 'vysledek' && e.key === 'Enter' && document.activeElement !== q('.kl-dal')) { e.preventDefault(); dalsi(); }
});
uvod();
if (/test/.test(location.hash)) window.__fakta = { st, start, odpovezPravda, odpovezKviz };
})();
