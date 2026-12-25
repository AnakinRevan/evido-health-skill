/* Pod nůž! (zkušební verze) – společný engine tří variant (a.js / b.js / c.js). web.py je spojí do podnuz.js:
   nejdřív varianty (zapíšou se do window.PN_VAR), pak tento engine. Canvas 2D, pointer events, bez knihoven.
   Data: výtah z kalorie.json v <script id="pn-data"> (web.py). Ikony: kalorie_ikony/ (Fluent Emoji 3D, Microsoft, MIT; vlastni/).
   Zásady: jen sůl, vláknina, bílkoviny – nikdy kalorie ani cukr jako pravidlo (ohled na vztah k jídlu); jedno pravidlo najednou;
   klidný režim = pomalé plutí + klepnutí + klávesnice; barva nikdy sama (✓ ✗ ○ + text); aria-live oznámení.
   Žádná osobní data; nastavení jen v localStorage. */
(() => {
'use strict';
const root = document.getElementById('pn'); if (!root) return;
// při navigaci bez načtení stránky se skript spouští znovu: stará instance po odchodu uklidí globální posluchače
const UKLID = new AbortController(); const zije = () => root.isConnected || (UKLID.abort(), false);
const naslouchej = (t, ev, f, o = {}) => t.addEventListener(ev, e => { if (zije()) f(e); }, Object.assign({ signal: UKLID.signal }, o));

// ---------- PRAHY PRAVIDEL (jediné místo) ----------
// Gramy na porci. Sůl a vláknina = desetina denní míry WHO (sůl < 5 g, vláknina ≥ 25 g); bílkoviny 10 g zvolené z rozložení
// dat (~27 % potravin), ať je v každé vlně rozumný poměr. Kalorie ani cukr pravidlem nikdy nejsou.
const PRAHY = { sul: 0.5, vlak: 2.5, bilk: 10 };

const des = n => { const r = n > 0 && n < 1 ? Math.round(n * 100) / 100 : Math.round(n * 10) / 10; return String(r).replace('.', ','); };
const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const zamichej = a => { a = a.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.random() * (i + 1) | 0; [a[i], a[j]] = [a[j], a[i]]; } return a; };
const PRAV = {
  sul: { k: 'sul', t: PRAHY.sul, ik: '🧂', gen: 'soli', hodne: 'hodně soli', malo: 'málo soli', cislo: `aspoň ${des(PRAHY.sul)} g soli`,
    ctx: `${des(PRAHY.sul)} g na porci je desetina z 5 g soli, které WHO radí za den nejvýš.`, ctxBez: '„Hodně soli“ tu znamená aspoň desetinu toho, co WHO radí za celý den.' },
  vlak: { k: 'vlak', t: PRAHY.vlak, ik: '🌾', gen: 'vlákniny', hodne: 'hodně vlákniny', malo: 'málo vlákniny', cislo: `aspoň ${des(PRAHY.vlak)} g vlákniny`,
    ctx: `${des(PRAHY.vlak)} g na porci je desetina z 25 g vlákniny, které WHO radí za den.`, ctxBez: '„Hodně vlákniny“ tu znamená aspoň desetinu toho, co WHO radí za den.' },
  bilk: { k: 'bilk', t: PRAHY.bilk, ik: '💪', gen: 'bílkovin', hodne: 'hodně bílkovin', malo: 'málo bílkovin', cislo: `aspoň ${des(PRAHY.bilk)} g bílkovin`,
    ctx: 'Pro srovnání z dat hry: vejce má asi 6 g, běžná porce masa kolem 25 g.', ctxBez: '„Hodně bílkovin“ tu znamená víc, než má jedno vejce.' } };

// ---------- data: zkrácené názvy a „zrádné“ kusy (podle mediánu kategorie a blízkosti hranice) ----------
let RAW = []; try { RAW = (JSON.parse(document.getElementById('pn-data').textContent) || {}).potraviny || []; } catch (e) { RAW = []; }
const P = RAW.filter(p => p.ik3d).map(p => ({ id: p.id, nf: p.nazev, n: p.nazev.replace(/\s*\(.*?\)\s*/g, ' ').trim() || p.nazev, porce: p.porce,
  ik: p.ik3d, e: p.ikona || '', kat: p.kat, sul: p.sul, vlak: p.vlak, bilk: p.bilk, z: {} }));
const median = a => { a = a.slice().sort((x, y) => x - y); const m = a.length >> 1; return a.length % 2 ? a[m] : (a[m - 1] + a[m]) / 2; };
const POOL = {};
for (const k in PRAV) {
  const t = PRAV[k].t, med = {};
  for (const p of P) if (p[k] != null) (med[p.kat] = med[p.kat] || []).push(p[k]);
  for (const kat in med) med[kat] = median(med[kat]);
  for (const p of P) if (p[k] != null) { const v = p[k], cil = v >= t, m = med[p.kat]; p.z[k] = (cil && m < t * .6) || (!cil && m >= t) || (v >= t * .7 && v < t * 1.4); }
  POOL[k] = P.filter(p => p[k] != null);
}

const VAR = window.PN_VAR || {};
const PN = window.PN = { PRAV, PRAHY, des, esc, zamichej };
const KLIC = 'evPodnuz1';
let ul = { klid: matchMedia('(prefers-reduced-motion: reduce)').matches, bezc: false };
try { const u = JSON.parse(localStorage.getItem(KLIC) || 'null'); if (u && typeof u === 'object') Object.assign(ul, u); } catch (e) { /* bez úložiště */ }
const uloz = () => { try { localStorage.setItem(KLIC, JSON.stringify(ul)); } catch (e) { /* bez úložiště */ } };

const q = s => root.querySelector(s);
const c = q('.pn-c'), ctx = c.getContext('2d', { alpha: true });
let V = null;
const G = PN.G = { W: 0, H: 0, R: 40, dpr: 1, t: 0, top: 0, dno: 0, beh: false, pauza: false, items: [], kusy: [], texty: [], castice: [], stopa: [], rychl: 1, slow: 0,
  pravidlo: 'sul', skore: 0, serie: 0, maxSerie: 0, zaznam: [], posledni: [], fokus: null, banner: false };
Object.defineProperty(G, 'V', { get: () => V });
Object.defineProperty(G, 'klid', { get: () => ul.klid });
Object.defineProperty(G, 'bezc', { get: () => ul.bezc });

// ---------- obrázky (předkreslené do 160 px kvůli výkonu i SVG) ----------
const IMG = new Map();
const obr = (p, hotovo) => {
  let o = IMG.get(p.ik); if (o) { if (hotovo) hotovo(); return o; }
  o = { c: null }; IMG.set(p.ik, o);
  const im = new Image(); im.decoding = 'async';
  // jen stáhnout a dekódovat; do plátna 160 px se obrázek překreslí až při prvním kreslení (rozložené v čase, ne stovky naráz)
  im.onload = () => { const hot = () => { o.im = im; if (hotovo) hotovo(); }; im.decode ? im.decode().then(hot, hot) : hot(); };
  im.onerror = () => { if (hotovo) hotovo(); };   // bez obrázku se kreslí emoji z dat
  im.src = p.ik; return o; };
// stahování ikon nanejvýš po 4 najednou
const fronta = []; let stahuje = 0;
const stahujDal = () => { while (stahuje < 4 && fronta.length) { const p = fronta.shift(); if (IMG.has(p.ik)) continue; stahuje++; obr(p, () => { stahuje--; stahujDal(); }); } };

// ---------- texty hodnot ----------
G.cil = (p, k = G.pravidlo) => p[k] >= PRAV[k].t;
G.hodn = (p, k = G.pravidlo) => ul.bezc ? (G.cil(p, k) ? PRAV[k].hodne : PRAV[k].malo) : `${des(p[k])} g ${PRAV[k].gen}`;
G.pravText = (k = G.pravidlo) => ul.bezc ? PRAV[k].hodne : PRAV[k].cislo;
G.ctx = k => ul.bezc ? PRAV[k].ctxBez : PRAV[k].ctx;
const sr = q('.pn-sr');
G.ozn = t => { sr.textContent = ''; setTimeout(() => { sr.textContent = t; }, 40); };

// ---------- výběr potravin: poměr cílových a „zrádných“ kusů ----------
const vyberNove = (k, o = {}) => {
  const pCil = o.pCil ?? .45, pZr = o.pZr ?? .5;
  const cil = Math.random() < pCil, zr = Math.random() < pZr, bylo = new Set(G.posledni);
  let kand = POOL[k].filter(p => G.cil(p, k) === cil && !!p.z[k] === zr && !bylo.has(p.id));
  if (!kand.length) kand = POOL[k].filter(p => G.cil(p, k) === cil && !bylo.has(p.id));
  if (!kand.length) kand = POOL[k];
  const p = kand[Math.random() * kand.length | 0];
  G.posledni.push(p.id); if (G.posledni.length > 40) G.posledni.shift();
  return p; };
// zásoba: každé pravidlo má 3 předem vybrané potraviny, jejichž ikony se už stahují – hra nestahuje stovky ikon naráz
// (zdržovalo to slabé telefony) a přesto potravina vyletí rovnou s obrázkem
const zas = {};
G.priprav = (k, o) => { const z = zas[k] || (zas[k] = []); while (z.length < 3) { const p = vyberNove(k, o); z.push(p); fronta.push(p); } stahujDal(); };
G.vyber = (k = G.pravidlo, o = {}) => { G.priprav(k, o); const p = zas[k].shift(); G.priprav(k, o); return p; };
G.vyberNove = vyberNove;

// ---------- plátno ----------
const resize = () => {
  if (root.hidden) return;
  const r = c.getBoundingClientRect(); G.dpr = Math.min(2, devicePixelRatio || 1);
  G.W = r.width; G.H = r.height; c.width = Math.round(G.W * G.dpr); c.height = Math.round(G.H * G.dpr);
  G.R = Math.max(V && V.rMin || 32, Math.min(V && V.rMax || 54, Math.min(G.W, G.H) * (V && V.velikost || .085)));   // varianta může chtít větší
  G.top = q('.pn-top').getBoundingClientRect().bottom - r.top;
  G.dno = G.H - (V && V.dno ? V.dno(G) : 0); };
naslouchej(window, 'resize', resize);

// ---------- předměty ----------
const draha = () => {   // volný pruh pro klidné plutí
  const n = Math.max(2, Math.floor(G.W / (G.R * 2.8))), w = G.W / n, obs = new Set(G.items.filter(i => i.y > G.H * .55).map(i => Math.floor(i.x / w)));
  const volne = [...Array(n).keys()].filter(i => !obs.has(i)); const i = volne.length ? volne[Math.random() * volne.length | 0] : Math.random() * n | 0;
  return w * (i + .5); };
G.spawn = (p, o = {}) => {
  const r = G.R, k = o.k || G.pravidlo;
  const it = { p, r, k, cil: G.cil(p, k), zr: !!p.z[k], o: obr(p), rot: (Math.random() - .5) * .4, vr: (Math.random() - .5) * (ul.klid ? 0 : o.stred ? .6 : 2.4), vek: 0 };
  if (ul.klid) { it.mod = 'float'; it.x0 = it.x = draha(); it.y = G.dno + r + 10; it.vy = -(G.dno - G.top + 2 * r) / (o.doba || 14); it.faze = Math.random() * 6; }
  else {
    const s = G.rychl, g = G.H * 1.2 * s * s, vrch = G.top + r * 1.3 + Math.random() * G.H * .25, h = G.dno + r - vrch;
    it.mod = 'arc'; it.g = g; it.x = G.W * (o.stred ? .3 + Math.random() * .4 : .12 + Math.random() * .76); it.y = G.dno + r; it.vy = -Math.sqrt(2 * g * h);
    const T = 2 * -it.vy / g, xt = G.W * (o.stred ? .4 + Math.random() * .2 : .25 + Math.random() * .5); it.vx = (xt - it.x) / T;
  }
  G.items.push(it); return it; };

// ---------- řez ----------
G.rez = (it, smer = 0, uhel = null) => {
  const i = G.items.indexOf(it); if (i < 0) return; G.items.splice(i, 1);
  if (G.fokus === it) G.fokus = null;
  const a = uhel ?? (Math.random() - .5) * .8, nx = -Math.sin(a), ny = Math.cos(a);
  const kam = V.rez(G, it, smer);   // varianta může vrátit cíl, kam kusy odletí (miska)
  const dk = kam ? (kam.doba || (ul.klid ? .9 : .55)) : null, z0 = dk || (ul.klid ? .9 : 1.1);
  for (const s of [-1, 1]) G.kusy.push({ o: it.o, p: it.p, r: it.r, x: it.x, y: it.y, sx: it.x, sy: it.y, a, s, spin: 0, vs: s * (ul.klid ? .4 : 2.5),
    vx: (it.vx || 0) * .3 + nx * s * (ul.klid ? 30 : 140), vy: (it.vy || 0) * .2 + ny * s * (ul.klid ? 30 : 140) - (ul.klid ? 0 : 80), zivot: z0, max: z0, kam });
  if (!ul.klid) for (let j = 0; j < 8; j++) { const u = Math.random() * 6.28, v = 80 + Math.random() * 160; G.castice.push({ x: it.x, y: it.y, vx: Math.cos(u) * v, vy: Math.sin(u) * v, z: .45 }); }
};
G.text = (x, y, t1, t2, stav) => G.texty.push({ x, y: Math.max(G.top + 60, y), t1, t2, stav, vek: 0, max: ul.klid ? 2.2 : 1.5 });
// typ: ok-rez (správný řez / miska), ok-nech (správně necháno), rez (zbytečný řez / špatná miska), unik (správný kus utekl), prop (B: propadlo)
G.zapis = (it, typ) => G.zaznam.push({ p: it.p, k: it.k, cil: it.cil, zr: it.zr, typ });

// ---------- vysvětlení po chybě ----------
const toast = q('.pn-toast'); let toastT = 0;
// „na porci (…)“ – když porce sama končí závorkou s gramy, bez druhých závorek
G.naPorci = porce => /\(/.test(porce) ? `na porci – ${esc(porce)}` : `na porci (${esc(porce)})`;
G.toast = (it, nadpis, dobre = false) => {
  const p = it.p, k = it.k;
  toast.className = 'pn-toast ' + (dobre ? 'dobre' : 'spatne');
  toast.innerHTML = `<img src="${esc(p.ik)}" alt=""><div><h3><span class="zn" aria-hidden="true">${dobre ? '✓' : '✗'}</span>${esc(nadpis)}</h3>` +
    `<p><b>${esc(p.nf)}</b>: <span class="pn-hodn">${esc(G.hodn(p, k))}</span> ${G.naPorci(p.porce)}.</p></div>`;
  toast.hidden = false; toastT = ul.klid ? 5 : 3.2;
  G.ozn(`${nadpis} ${p.nf}: ${G.hodn(p, k)} na porci.`); };
G.toastSkryj = () => { toast.hidden = true; toastT = 0; };

// ---------- horní lišta ----------
const srd = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 21s-7.5-4.6-9.6-9.1C.9 8.6 3 5 6.6 5c2 0 3.4 1.1 4.4 2.6C12 6.1 13.4 5 15.4 5 19 5 21.1 8.6 19.6 11.9 17.5 16.4 12 21 12 21z" fill="CURR" stroke="#fff" stroke-width="1.6"/></svg>';
G.hud = o => {
  if ('pravidlo' in o) { const k = o.pravidlo; q('.pn-pravidlo').hidden = !k; if (k) { q('.pn-pt').innerHTML = `${esc(V.slovo || 'Pod nůž')}: <b>${esc(G.pravText(k))}</b>${ul.bezc ? '' : ' <em>na porci</em>'}`; q('.pn-pi').textContent = PRAV[k].ik; } }
  if ('body' in o) q('.pn-body b').textContent = o.body;
  if ('serie' in o) { const e = q('.pn-serie'); e.hidden = o.serie < 2; e.querySelector('b').textContent = '×' + o.serie; }
  if ('zivoty' in o) { const e = q('.pn-zivoty'); e.hidden = o.zivoty == null; if (o.zivoty != null) { e.querySelector('.pn-srd').innerHTML = [0, 1, 2].map(i => srd.replace('CURR', i < o.zivoty ? '#f28b82' : 'none').replace('<svg', `<svg class="${i < o.zivoty ? '' : 'ztr'}"`)).join(''); e.querySelector('.sr').textContent = `Životy: ${o.zivoty} ze 3`; } }
  if ('cas' in o) { const e = q('.pn-cas'); e.hidden = o.cas == null; if (o.cas != null) e.querySelector('b').textContent = `0:${String(Math.max(0, Math.ceil(o.cas))).padStart(2, '0')}`; }
  if ('kosik' in o) { const e = q('.pn-kosik'); e.hidden = o.kosik == null; if (o.kosik != null) e.querySelector('b').textContent = o.kosik; }
  if ('prog' in o) q('.pn-prog').style.transform = `scaleX(${Math.max(0, Math.min(1, o.prog))})`;
};

// ---------- banner nového pravidla ----------
const ban = q('.pn-banner'); let banT = null;
G.ukazBanner = (nad, k, hotovo, delka) => {
  G.priprav(k); G.banner = true; ban.innerHTML = `<small>${esc(nad)}</small><strong>${PRAV[k].ik} ${esc(V.slovo || 'Pod nůž')}: ${esc(G.pravText(k))}</strong><p>${esc(G.ctx(k))}</p>`;
  ban.hidden = false; G.ozn(`${nad}. Nové pravidlo: ${G.pravText(k)}. ${G.ctx(k)}`);
  clearTimeout(banT); banT = setTimeout(() => { ban.hidden = true; G.banner = false; hotovo && hotovo(); }, delka ?? (ul.klid ? 3600 : 2400)); };

// ---------- vstup: tah (akce) / klepnutí (klidný režim) / klávesnice ----------
let ptr = null;
const bod = e => { const r = c.getBoundingClientRect(); return { x: e.clientX - r.left, y: e.clientY - r.top, t: performance.now() }; };
const zasah = (a, b, it) => {   // úsečka a–b protne kruh předmětu?
  const dx = b.x - a.x, dy = b.y - a.y, l = dx * dx + dy * dy; let u = l ? ((it.x - a.x) * dx + (it.y - a.y) * dy) / l : 0; u = Math.max(0, Math.min(1, u));
  const px = a.x + u * dx - it.x, py = a.y + u * dy - it.y; return px * px + py * py < (it.r * .95) ** 2; };
c.addEventListener('pointerdown', e => { if (!G.beh || G.pauza) return; e.preventDefault(); try { c.setPointerCapture(e.pointerId); } catch (x) { /* nic */ } const b = bod(e); ptr = { id: e.pointerId, a: b, draha: 0 }; G.stopa = [b]; });
c.addEventListener('pointermove', e => {
  if (!ptr || e.pointerId !== ptr.id) return;
  const evs = e.getCoalescedEvents ? e.getCoalescedEvents() : [e];
  for (const ev of (evs.length ? evs : [e])) {
    const b = bod(ev), a = ptr.a; ptr.draha += Math.hypot(b.x - a.x, b.y - a.y); ptr.a = b; G.stopa.push(b);
    if (ul.klid || Math.hypot(b.x - a.x, b.y - a.y) < 2) continue;
    const stary = G.stopa.find(s => b.t - s.t < 90) || a, sm = Math.sign(b.x - stary.x) || Math.sign(b.x - a.x);
    for (const it of G.items.slice()) if (!it.sel && zasah(a, b, it)) G.rez(it, sm, Math.atan2(b.y - a.y, b.x - a.x));
  }
});
const konecTahu = e => {
  if (!ptr || e.pointerId !== ptr.id) return; const b = bod(e);
  if (ptr.draha < 12 && G.beh && !G.pauza) {   // klepnutí
    const it = G.items.find(i => Math.hypot(i.x - b.x, i.y - b.y) < i.r * 1.15);
    if (it && ul.klid) V.klep ? V.klep(G, it) : G.rez(it, 0);
    else if (it && !ul.klid) G.text(it.x, it.y - it.r - 20, 'Tahem přes potravinu', '', null);
  }
  ptr = null; };
c.addEventListener('pointerup', konecTahu); c.addEventListener('pointercancel', konecTahu);
c.addEventListener('keydown', e => {
  if (!G.beh || G.pauza) return;
  const seznam = G.items.filter(i => i.y < G.dno + i.r * .3).sort((a, b) => a.x - b.x);
  if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
    e.preventDefault(); if (!seznam.length) return;
    let i = seznam.indexOf(G.fokus); i = i < 0 ? 0 : (i + (e.key === 'ArrowDown' ? 1 : -1) + seznam.length) % seznam.length;
    G.fokus = seznam[i]; G.ozn(`Vybráno: ${G.fokus.p.nf}.`);
  } else if ((e.key === 'Enter' || e.key === ' ') && G.fokus) { e.preventDefault(); V.klep ? V.klep(G, G.fokus) : G.rez(G.fokus, 0); }
  else if (e.key === 'Escape') { e.preventDefault(); G.pauzni(true); }
  else if (V.klavesa) V.klavesa(G, e);
});

// ---------- smyčka ----------
let pred = 0;
const krok = now => {
  if (!G.beh) return;
  if (!zije()) { G.beh = false; document.documentElement.classList.remove('pn-hraje'); return; }
  requestAnimationFrame(krok);
  let dt = Math.min(.05, (now - pred) / 1000 || 0); pred = now;
  if (G.pauza) return draw();
  if (toastT > 0 && (toastT -= dt) <= 0) toast.hidden = true;
  if (G.slow > 0) { G.slow -= dt; dt *= .3; }
  G.t += dt;
  if (!G.banner) V.tick(G, dt);
  for (const it of G.items.slice()) {
    it.vek += dt;
    if (it.sel) continue;
    if (it.mod === 'arc') { it.vy += it.g * dt; it.x += it.vx * dt; it.y += it.vy * dt; it.rot += it.vr * dt; }
    else { it.y += it.vy * dt; it.x = it.x0 + Math.sin(G.t * .7 + it.faze) * 12; }
    const pryc = it.mod === 'arc' ? (it.vy > 0 && it.y > G.dno + it.r + 4) : it.y < G.top - it.r * .4;
    if (pryc) { G.items.splice(G.items.indexOf(it), 1); if (G.fokus === it) G.fokus = null; V.unik(G, it); }
  }
  for (const k of G.kusy.slice()) {
    k.zivot -= dt;
    if (k.kam) { const u = Math.min(1, 1 - k.zivot / k.max), e = u * u * (3 - 2 * u); k.x = k.sx + (k.kam.x - k.sx) * e + k.s * 8 * (1 - e); k.y = k.sy + (k.kam.y - k.sy) * e - Math.sin(u * Math.PI) * 70; k.spin += k.vs * dt; if (k.zivot <= 0) { G.kusy.splice(G.kusy.indexOf(k), 1); if (k.kam.hotovo && !k.kam.done) { k.kam.done = 1; k.kam.hotovo(); } } continue; }
    k.vy += (ul.klid ? 60 : G.H * 1.1) * dt; k.x += k.vx * dt; k.y += k.vy * dt; k.spin += k.vs * dt;
    if (k.zivot <= 0) G.kusy.splice(G.kusy.indexOf(k), 1);
  }
  for (const p of G.castice.slice()) { p.z -= dt; p.vy += 600 * dt; p.x += p.vx * dt; p.y += p.vy * dt; if (p.z <= 0) G.castice.splice(G.castice.indexOf(p), 1); }
  for (const t of G.texty.slice()) { t.vek += dt; if (t.vek > t.max) G.texty.splice(G.texty.indexOf(t), 1); }
  const ted = performance.now(); while (G.stopa.length && ted - G.stopa[0].t > 140) G.stopa.shift();
  draw();
};

const pill = (x, y, w, h) => { const r = h / 2; ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r); ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath(); };
const zkrat = (t, max) => { if (ctx.measureText(t).width <= max) return t; while (t.length > 3 && ctx.measureText(t + '…').width > max) t = t.slice(0, -1); return t + '…'; };
const predkresli = o => {
  const im = o.im, cv = document.createElement('canvas'); cv.width = cv.height = 160; const x = cv.getContext('2d');
  const w0 = im.naturalWidth || 160, h0 = im.naturalHeight || 160, s = Math.min(150 / w0, 150 / h0);
  x.drawImage(im, (160 - w0 * s) / 2, (160 - h0 * s) / 2, w0 * s, h0 * s); o.c = cv; o.im = null; };
const kresliObr = (o, p, r) => { if (!o.c && o.im) predkresli(o); if (o.c) ctx.drawImage(o.c, -r, -r, 2 * r, 2 * r); else { ctx.font = `${r * 1.2}px "Segoe UI Emoji",sans-serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle'; ctx.fillText(p.e || '●', 0, 0); } };
const PISMO = '"IBM Plex Sans","Segoe UI",sans-serif';
const draw = () => {
  ctx.setTransform(G.dpr, 0, 0, G.dpr, 0, 0); ctx.clearRect(0, 0, G.W, G.H);
  const pj = V.pismoJmeno || 13; ctx.font = `600 ${pj}px ${PISMO}`;   // jmenovka; varianta může chtít větší písmo
  ctx.save(); ctx.beginPath(); ctx.rect(0, 0, G.W, G.dno); ctx.clip();   // pod miskami (B) se nekreslí
  for (const it of G.items) {
    ctx.save(); ctx.translate(it.x, it.y);
    ctx.fillStyle = 'rgba(255,255,255,.10)'; ctx.beginPath(); ctx.arc(0, 0, it.r * 1.02, 0, 6.283); ctx.fill();   // podložka – čitelnost na tmavém
    if (it === G.fokus || it.sel) { ctx.lineWidth = 4; ctx.strokeStyle = '#ffd166'; ctx.setLineDash([8, 6]); ctx.beginPath(); ctx.arc(0, 0, it.r * 1.12, 0, 6.283); ctx.stroke(); ctx.setLineDash([]); }
    ctx.save(); ctx.rotate(it.rot); kresliObr(it.o, it.p, it.r); ctx.restore();
    ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
    const t = zkrat(it.p.n, V.pismoJmeno ? G.W - 40 : 150), w = ctx.measureText(t).width + (pj > 13 ? 24 : 16), ph = pj + 9;
    const lx = Math.max(4 + w / 2 - it.x, Math.min(G.W - 4 - w / 2 - it.x, 0));   // jmenovka celá v okně
    ctx.fillStyle = 'rgba(255,255,255,.96)'; pill(lx - w / 2, it.r * .82, w, ph); ctx.fill();
    ctx.fillStyle = '#13201f'; ctx.fillText(t, lx, it.r * .82 + ph / 2 + .5);
    ctx.restore();
  }
  ctx.restore();
  for (const k of G.kusy) {   // půlky po řezu
    ctx.globalAlpha = k.kam ? 1 : Math.max(0, Math.min(1, k.zivot / k.max * 1.6));
    const sc = k.kam ? .5 + .5 * Math.max(0, k.zivot / k.max) : 1;
    ctx.save(); ctx.translate(k.x, k.y); ctx.scale(sc, sc); ctx.rotate(k.a + k.spin);
    ctx.beginPath(); ctx.rect(-k.r * 1.3, k.s > 0 ? 0 : -k.r * 1.3, k.r * 2.6, k.r * 1.3); ctx.clip();
    ctx.rotate(-k.a); kresliObr(k.o, k.p, k.r); ctx.restore();
  }
  ctx.globalAlpha = 1;
  ctx.fillStyle = '#ffffff'; for (const p of G.castice) { ctx.globalAlpha = Math.max(0, p.z * 2); ctx.fillRect(p.x - 2, p.y - 2, 4, 4); } ctx.globalAlpha = 1;
  if (G.stopa.length > 1 && !ul.klid) {   // stopa nože
    ctx.lineCap = 'round'; ctx.lineJoin = 'round';
    for (let i = 1; i < G.stopa.length; i++) { const u = i / G.stopa.length; ctx.strokeStyle = `rgba(207,250,244,${u})`; ctx.lineWidth = 1 + u * 6;
      ctx.beginPath(); ctx.moveTo(G.stopa[i - 1].x, G.stopa[i - 1].y); ctx.lineTo(G.stopa[i].x, G.stopa[i].y); ctx.stroke(); }
  }
  ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
  for (const t of G.texty) {   // štítky po řezu: značka ✓ ✗ + text, barva jen navíc
    const u = t.vek / t.max, y = Math.max(G.top + 22, t.y - u * (ul.klid ? 10 : 36)); ctx.globalAlpha = u > .7 ? (1 - u) / .3 : 1;
    ctx.font = `600 15px ${PISMO}`;
    const zn = t.stav === true ? '✓ ' : t.stav === false ? '✗ ' : '', kon = t.t2 ? ' · ' + t.t2 : '';
    const s = zn + zkrat(t.t1, Math.max(60, G.W - 40 - ctx.measureText(zn + kon).width)) + kon;
    const w = ctx.measureText(s).width + 24; t.x = Math.max(w / 2 + 8, Math.min(G.W - w / 2 - 8, t.x));
    ctx.fillStyle = t.stav === true ? '#d9f5e3' : t.stav === false ? '#fde2df' : 'rgba(255,255,255,.95)'; pill(t.x - w / 2, y - 16, w, 32); ctx.fill();
    ctx.lineWidth = 2; ctx.strokeStyle = t.stav === true ? '#1e7b45' : t.stav === false ? '#b3261e' : '#556664'; ctx.stroke();
    ctx.fillStyle = t.stav === true ? '#0f3d24' : t.stav === false ? '#5c1410' : '#13201f'; ctx.fillText(s, t.x, y + 1);
  }
  ctx.globalAlpha = 1;
};

// ---------- průběh ----------
const karta = s => { for (const k of root.querySelectorAll('.pn-karta')) k.hidden = !k.matches(s); };
let posledniKarta = null;
G.start = () => {
  root.classList.toggle('klid', ul.klid);
  karta('.nic'); Object.assign(G, { t: 0, items: [], kusy: [], texty: [], castice: [], stopa: [], skore: 0, serie: 0, maxSerie: 0, zaznam: [], pauza: false, fokus: null, slow: 0, banner: false });
  toast.hidden = true; ban.hidden = true; q('.pn-top').hidden = false; q('.pn-misky').hidden = true;
  resize(); G.beh = true; pred = performance.now();
  V.start(G); requestAnimationFrame(krok); c.focus({ preventScroll: true }); };
G.hraj = (id, odkud) => {
  if (!VAR[id]) return; V = VAR[id]; posledniKarta = odkud || null;
  root.className = 'pn var-' + id.toLowerCase(); root.hidden = false;
  document.documentElement.classList.add('pn-hraje');
  G.start(); };
G.zavri = () => {
  G.beh = false; G.pauza = false; clearTimeout(banT); root.hidden = true; document.documentElement.classList.remove('pn-hraje');
  if (posledniKarta) posledniKarta.focus({ preventScroll: true }); };
G.body = n => { G.skore += n; G.hud({ body: G.skore }); };
G.serieOK = () => { G.serie++; G.maxSerie = Math.max(G.maxSerie, G.serie); G.hud({ serie: G.serie }); return Math.min(5, 1 + Math.floor(G.serie / 3)); };
G.serieKonec = () => { G.serie = 0; G.hud({ serie: 0 }); };
G.pauzni = (ano = true) => { if (!G.beh) return; G.pauza = ano; karta(ano ? '.pn-pauza' : '.nic'); if (ano) q('.pn-dal').focus(); else { pred = performance.now(); c.focus({ preventScroll: true }); } };
naslouchej(document, 'visibilitychange', () => { if (document.hidden && G.beh && !G.pauza) G.pauzni(true); });
// tlačítka v herní ploše: Chrome po rychlém tahu bere první klepnutí jako „zastavení švihu“ a click nepošle –
// dotyk proto spouští akci už při zvednutí prstu (pointerup na stejném tlačítku), myš a klávesnice přes click
const klik = (el, f) => {
  let dotyk = 0, dolu = false;
  el.addEventListener('pointerdown', e => { dolu = e.pointerType !== 'mouse'; });
  el.addEventListener('pointerup', e => { if (dolu && e.pointerType !== 'mouse') { dolu = false; dotyk = performance.now(); f(); } });
  el.addEventListener('click', () => { if (performance.now() - dotyk > 600) f(); }); };
G.klik = klik;
klik(q('.pn-bpauza'), () => G.pauzni(true));
klik(q('.pn-x'), G.zavri);
q('.pn-dal').addEventListener('click', () => G.pauzni(false));
q('.pn-ukoncit').addEventListener('click', () => { G.pauza = false; G.konec(); });
Object.assign(G, { karta, q, root, obr, resize, esc });

// ---------- vyhodnocení ----------
// „Nejvíc vás zaskočilo“: zrádné kusy výš, propadlé (B, hráč nestihl rozhodnout) vždy až za skutečnými omyly, pak vzdálenost
// od hranice (oříznutá na 1, ať velmi vzdálený kus nepřebije pořadí skupin)
const prekvapeni = z => (z.zr ? 2 : 0) - (z.typ === 'prop' ? 3 : 0) + Math.min(1, Math.abs(z.p[z.k] - PRAV[z.k].t) / PRAV[z.k].t);
PN.prekvapeni = prekvapeni;
const radek = z => {
  const chip = V.chip ? V.chip(G, z) : z.typ === 'rez' ? '<span class="pn-chip bad">✗ pod nůž nepatřilo</span>' : z.typ === 'unik' ? '<span class="pn-chip miss">○ mělo jít pod nůž</span>' :
    z.typ === 'ok-rez' ? '<span class="pn-chip ok">✓ seknuto správně</span>' : '<span class="pn-chip ok">✓ správně necháno</span>';
  return `<li><img src="${esc(z.p.ik)}" alt=""><div class="t"><b>${esc(z.p.nf)}</b><span class="pn-hodn">${esc(G.hodn(z.p, z.k))}</span> <span>· ${esc(z.p.porce)}</span></div>${chip}</li>`; };
G.konec = (extra = '') => {
  G.beh = false; toast.hidden = true; ban.hidden = true; clearTimeout(banT);
  const z = G.zaznam, chyby = z.filter(x => x.typ === 'rez' || x.typ === 'unik' || x.typ === 'prop'), ok = z.filter(x => x.typ.startsWith('ok')).length;
  const dleId = new Map(); for (const x of chyby.slice().sort((a, b) => prekvapeni(b) - prekvapeni(a))) if (!dleId.has(x.p.id)) dleId.set(x.p.id, x);
  const top = [...dleId.values()];
  const zrOK = z.filter(x => x.typ.startsWith('ok') && x.zr && !dleId.has(x.p.id)).sort((a, b) => prekvapeni(b) - prekvapeni(a));
  const pamet = [...top.slice(1, 4), ...zrOK].filter((x, i, a) => a.findIndex(y => y.p.id === x.p.id) === i).slice(0, 3);
  const hl = top[0];
  const pravidla = [...new Set(z.map(x => x.k))];
  const zask = hl ? `<h3>Nejvíc vás zaskočilo…</h3><div class="pn-zask"><img src="${esc(hl.p.ik)}" alt=""><div><strong>${esc(hl.p.nf)}</strong>` +
    `<p><span class="pn-hodn">${esc(G.hodn(hl.p, hl.k))}</span> ${G.naPorci(hl.p.porce)}. ${V.proc ? V.proc(G, hl) : hl.typ === 'unik' ? 'Vypadá nevinně, ale pravidlo „' + esc(G.pravText(hl.k)) + '“ splňuje – mělo jít pod nůž.' : 'Pravidlo „' + esc(G.pravText(hl.k)) + '“ nesplňuje – pod nůž nepatřilo.'}</p></div></div>`
    : '<h3>Bez jediné chyby</h3><p class="pn-kontext">Žádná zrádná potravina vás nenachytala. Zkuste to znovu – potraviny se pokaždé mění.</p>';
  q('.pn-konec .pn-in').innerHTML = `<h2>${esc(V.konecNadpis ? V.konecNadpis(G) : 'Konec hry')}</h2>` +
    `<div class="pn-cisla"><div><small>Body</small><b>${G.skore}</b></div><div><small>Správně</small><b>${ok} z ${z.length}</b></div>${V.bezSerie ? '' : `<div><small>Nejdelší série</small><b>${G.maxSerie}</b></div>`}</div>` +
    extra + zask + (pamet.length ? `<h3>3 potraviny k zapamatování</h3><ul class="pn-pamet">${pamet.map(radek).join('')}</ul>` : '') +
    `<p class="pn-kontext">${pravidla.map(k => esc(G.ctx(k))).join(' ')} Žádná potravina není zakázaná – záleží na porci a na tom, jak často ji jíte.</p>` +
    '<div class="pn-akce"><button type="button" class="btn pn-znovu">Hrát znovu</button><button type="button" class="btn ghost pn-jina">Jiná varianta</button></div>';
  karta('.pn-konec'); q('.pn-top').hidden = true; q('.pn-misky').hidden = true;
  G.ozn(`Konec hry. ${G.skore} bodů, správně ${ok} z ${z.length}.` + (hl ? ` Nejvíc vás zaskočilo: ${hl.p.nf}, ${G.hodn(hl.p, hl.k)}.` : ''));
  q('.pn-znovu').addEventListener('click', G.start); q('.pn-jina').addEventListener('click', G.zavri);
  q('.pn-znovu').focus({ preventScroll: true });
  draw();
};

// ---------- stránka: karty variant a nastavení ----------
const strana = root.parentElement;
for (const b of strana.querySelectorAll('[data-pn]')) b.addEventListener('click', () => G.hraj(b.dataset.pn, b));
const prepinac = (sel, klic) => { const b = strana.querySelector(sel); if (!b) return; const ukaz = () => b.setAttribute('aria-pressed', String(!!ul[klic])); ukaz();
  b.addEventListener('click', () => { ul[klic] = !ul[klic]; uloz(); ukaz(); }); };
prepinac('.pn-bklid', 'klid'); prepinac('.pn-bbezc', 'bezc');
for (const id in VAR) if (VAR[id].init) VAR[id].init(G);
// testovací háček (testy přes Playwright): přesekne kus, který (ne)splňuje pravidlo
window.__pn = { G, rezat: (cil, smer) => { const it = G.items.find(i => i.cil === cil && i.y < G.dno - i.r && i.y > G.top); if (it) G.rez(it, smer ?? (cil ? -1 : 1), -.4); return !!it; } };
})();
