/* Varianta B – Dvě misky: každou potravinu přeseknout a směrem tahu poslat doleva (splňuje pravidlo) nebo doprava (nesplňuje).
   Bez životů: 3 kola × 20 s (klid: 3 kola × 8 potravin, bez času). Špatná miska → kus přeskočí do správné + vysvětlení. */
(window.PN_VAR = window.PN_VAR || {}).B = {
  slovo: 'Doleva',
  init(G) {   // misky jsou tlačítka jen v klidném režimu (klepnout na potravinu, pak na misku)
    for (const [s, l] of [['.pn-miska.l', true], ['.pn-miska.p', false]]) G.klik(G.q(s), () => { if (G.klid && G.beh && G.V === this) this.posli(G, l); });
  },
  dno(G) { const m = G.q('.pn-misky'); return m ? m.getBoundingClientRect().height + 4 : 120; },
  start(G) {
    this.poradi = PN.zamichej(['sul', 'vlak', 'bilk']); this.kolo = 0; this.konci = false; this.kola = [];
    G.q('.pn-misky').hidden = false; G.resize();
    for (const m of G.root.querySelectorAll('.pn-miska')) m.tabIndex = G.klid ? 0 : -1;
    G.hud({ body: 0, serie: 0, zivoty: null, kosik: null, pravidlo: null, cas: G.klid ? null : 20 });
    this.dalsi(G);
  },
  dalsi(G) {
    const k = this.poradi[this.kolo]; this.kolo++;
    G.pravidlo = k; G.rychl = 1 + (this.kolo - 1) * .12; this.tv = 20; this.n = 0; this.sp = .5; this.ceka = false;
    this.ted = { k, l: [], p: [] }; this.kola.push(this.ted);
    const P = PN.PRAV[k];
    const ml = G.q('.pn-miska.l'), mp = G.q('.pn-miska.p');
    ml.querySelector('b').textContent = G.bezc ? P.hodne : P.cislo.replace('aspoň', 'Aspoň');
    mp.querySelector('b').textContent = G.bezc ? P.malo : `Méně než ${P.cislo.replace('aspoň ', '')}`;
    ml.setAttribute('aria-label', `Levá miska: ${ml.querySelector('b').textContent}`); mp.setAttribute('aria-label', `Pravá miska: ${mp.querySelector('b').textContent}`);
    for (const m of [ml, mp]) m.querySelector('.pn-mk').innerHTML = '';
    G.hud({ pravidlo: k, prog: 1, cas: G.klid ? null : 20 });
    G.ukazBanner(`Kolo ${this.kolo} ze 3 · tahem doleva, nebo doprava`, k);
  },
  tick(G, dt) {
    if (this.konci) return;
    if (this.ceka) { if (!G.items.length && !G.kusy.length) this.kolo >= 3 ? this.dohrat(G) : this.dalsi(G); return; }
    if (G.klid) { G.hud({ prog: 1 - this.n / 8 }); if (this.n >= 8) { this.ceka = true; return; } }
    else { this.tv -= dt; G.hud({ prog: this.tv / 20, cas: this.tv }); if (this.tv <= 0) { this.ceka = true; return; } }
    this.sp -= dt;
    const naplose = G.items.length;
    if (this.sp <= 0 && (!G.klid || (naplose < 3 && this.n + naplose < 8))) {
      const n = !G.klid && Math.random() < .25 ? 2 : 1;
      for (let i = 0; i < n; i++) G.spawn(G.vyber(G.pravidlo, { pCil: .5, pZr: .55 }), { doba: 16 });
      this.sp = G.klid ? 3 : 1.25 / G.rychl + Math.random() * .3;
    }
  },
  miska(G, l) { const m = G.q(l ? '.pn-miska.l' : '.pn-miska.p'), r = m.getBoundingClientRect(), c = G.q('.pn-c').getBoundingClientRect(); return { x: r.left + r.width / 2 - c.left, y: r.top + r.height * .55 - c.top, el: m }; },
  pridej(G, it, l, opr) {
    const m = this.miska(G, l), s = document.createElement('span'); s.className = opr ? 'opr' : '';
    s.innerHTML = `<img src="${G.esc(it.p.ik)}" alt="">`; const mk = m.el.querySelector('.pn-mk'); mk.prepend(s); while (mk.children.length > 6) mk.lastChild.remove();
    (l ? this.ted.l : this.ted.p).push({ p: it.p, opr });
  },
  rez(G, it, smer) {
    if (!smer) return null;
    this.n++;
    const doLeva = smer < 0, dobre = doLeva === it.cil, kam = this.miska(G, doLeva);
    if (dobre) {
      const m = G.serieOK(); G.body(10 * m); G.zapis(it, 'ok-rez');
      G.text(it.x, it.y - it.r - 18, it.p.n, G.hodn(it.p, it.k) + (m > 1 ? `  +${10 * m}` : ''), true);
      G.ozn(`Správně. ${it.p.nf}: ${G.hodn(it.p, it.k)}.`);
      kam.hotovo = () => this.pridej(G, it, doLeva, false);
    } else {
      G.serieKonec(); G.zapis(it, 'rez');
      G.text(it.x, it.y - it.r - 18, it.p.n, G.hodn(it.p, it.k), false);
      G.toast(it, `Patří do ${doLeva ? 'pravé' : 'levé'} misky`);
      if (!G.klid) G.slow = .6;
      kam.hotovo = () => {   // přeskok do správné misky
        const cil = this.miska(G, !doLeva); cil.doba = G.klid ? 1 : .6; cil.hotovo = () => this.pridej(G, it, !doLeva, true);
        G.kusy.push({ o: it.o, p: it.p, r: it.r * .7, x: kam.x, y: kam.y, sx: kam.x, sy: kam.y, a: 0, s: 1, spin: 0, vs: 0, zivot: cil.doba, max: cil.doba, kam: cil });
        G.kusy.push({ o: it.o, p: it.p, r: it.r * .7, x: kam.x, y: kam.y, sx: kam.x, sy: kam.y, a: 0, s: -1, spin: 0, vs: 0, zivot: cil.doba, max: cil.doba, kam: cil });
        const e = (doLeva ? G.q('.pn-miska.p') : G.q('.pn-miska.l')); e.classList.add('hint'); setTimeout(() => e.classList.remove('hint'), 1200);
      };
    }
    return kam;
  },
  unik(G, it) {
    if (this.konci) return;
    this.n++; G.serieKonec(); G.zapis(it, 'prop');
    G.text(it.x, G.dno - 40, it.p.n, 'propadlo', null);
    G.ozn(`${it.p.nf} propadlo. Patřilo by ${it.cil ? 'doleva' : 'doprava'}: ${G.hodn(it.p, it.k)}.`);
  },
  // klidný režim: klepnutí vybere, miska (klepnutí nebo šipka ←/→) pošle
  klep(G, it) {
    for (const i of G.items) i.sel = false;
    it.sel = true; G.fokus = it;
    G.ozn(`Vybráno: ${it.p.nf}. Doleva: ${G.q('.pn-miska.l b').textContent}. Doprava: ${G.q('.pn-miska.p b').textContent}. Šipka vlevo nebo vpravo, nebo klepněte na misku.`);
  },
  posli(G, l) { const it = G.items.find(i => i.sel) || G.fokus; if (!it) { G.ozn('Nejdřív vyberte potravinu klepnutím nebo šipkou nahoru či dolů.'); return; } it.sel = false; G.rez(it, l ? -1 : 1, Math.PI / 2); },
  klavesa(G, e) { if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') { e.preventDefault(); this.posli(G, e.key === 'ArrowLeft'); } },
  dohrat(G) { this.konci = true; G.konec(this.prehled(G)); },
  prehled(G) {
    const li = x => `<li class="${x.opr ? 'spatne' : ''}"><img src="${G.esc(x.p.ik)}" alt="">${G.esc(x.p.n)} <span class="pn-hodn">${G.bezc ? '' : PN.des(x.p[this.k]) + ' g'}</span><span class="x" aria-label="${x.opr ? 'chyba, přesunuto' : 'správně'}">${x.opr ? '✗' : '✓'}</span></li>`;
    return this.kola.map((kolo, i) => { this.k = kolo.k; const P = PN.PRAV[kolo.k], s = a => a.slice().sort((x, y) => y.p[kolo.k] - x.p[kolo.k]);
      return `<details class="pn-det"${i === this.kola.length - 1 ? ' open' : ''}><summary>Obsah misek – kolo ${i + 1}: ${G.esc(G.bezc ? P.hodne : P.cislo)}</summary><div class="pn-sloupce">` +
        `<div><h4>Vlevo: ${G.esc(G.bezc ? P.hodne : P.cislo)}</h4><ul class="pn-mini">${s(kolo.l).map(li).join('') || '<li>nic</li>'}</ul></div>` +
        `<div><h4>Vpravo: ${G.esc(G.bezc ? P.malo : 'méně')}</h4><ul class="pn-mini">${s(kolo.p).map(li).join('') || '<li>nic</li>'}</ul></div></div></details>`; }).join('') +
      '<p class="pn-kontext">✗ = poslali jste do druhé misky, hra kus přesunula sem.</p>';
  },
  chip(G, z) { return z.typ === 'rez' ? `<span class="pn-chip bad">✗ patří ${z.cil ? 'doleva' : 'doprava'}</span>` : z.typ === 'prop' ? `<span class="pn-chip miss">○ propadlo</span>` : '<span class="pn-chip ok">✓ správně</span>'; },
  proc(G, z) { return z.cil ? `Pravidlo „${G.pravText(z.k)}“ splňuje – patří do levé misky.` : `Pravidlo „${G.pravText(z.k)}“ nesplňuje – patří do pravé misky.`; },
  konecNadpis(G) { return 'Všechna 3 kola za vámi'; }
};
