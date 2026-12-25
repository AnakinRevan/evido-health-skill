/* Varianta C – Naslepo s odhalením: během kola žádná zpětná vazba (jen „do košíku“), víc zrádných kusů.
   Po kole Odhalení: všechny potraviny kola na stupnici podle hodnoty s čarou hranice; body až tady. Bez životů. */
(window.PN_VAR = window.PN_VAR || {}).C = {
  slovo: 'Pod nůž',
  bezSerie: true,   // během kola bez zpětné vazby → série se nepočítá (konec hry dlaždici „Nejdelší série“ nemá)
  start(G) {
    this.poradi = PN.zamichej(['sul', 'vlak', 'bilk']); this.kolo = 0; this.konci = false;
    G.hud({ body: 0, serie: 0, zivoty: null, pravidlo: null, kosik: 0, cas: G.klid ? null : 20 });
    this.dalsi(G);
  },
  delka(G) { return G.klid ? 30 : 20; },
  dalsi(G) {
    G.karta('.nic');
    const k = this.poradi[this.kolo]; this.kolo++;
    G.pravidlo = k; G.rychl = 1 + (this.kolo - 1) * .1; this.tv = this.delka(G); this.sp = .5; this.ceka = false; this.odhal = false; this.videno = [];
    G.hud({ pravidlo: k, prog: 1, kosik: 0, cas: G.klid ? null : this.tv });
    G.ukazBanner(`Kolo ${this.kolo} ze 3 · naslepo – výsledky až na konci kola`, k);
  },
  tick(G, dt) {
    if (this.konci || this.odhal) return;
    if (this.ceka) { if (!G.items.length && !G.kusy.length) this.odhalit(G); return; }
    this.tv -= dt; G.hud({ prog: this.tv / this.delka(G), cas: G.klid ? null : this.tv });
    if (this.tv <= 0) { this.ceka = true; return; }
    this.sp -= dt;
    if (this.sp <= 0) {
      const n = !G.klid && Math.random() < .35 ? 2 : 1;
      for (let i = 0; i < n; i++) G.spawn(G.vyber(G.pravidlo, { pCil: .5, pZr: .75 }), { doba: 15 });
      this.sp = G.klid ? 2.4 : 1.05 / G.rychl + Math.random() * .35;
    }
  },
  rez(G, it) {
    this.videno.push({ it, rez: true });
    G.hud({ kosik: this.videno.filter(v => v.rez).length });
    G.text(it.x, it.y - it.r - 18, it.p.n, 'do košíku', null);
    G.ozn(`${it.p.nf} do košíku.`);
  },
  unik(G, it) { this.videno.push({ it, rez: false }); },
  odhalit(G) {
    this.odhal = true;
    const k = G.pravidlo, P = PN.PRAV[k];
    const rows = this.videno.slice().sort((a, b) => b.it.p[k] - a.it.p[k]);
    let body = 0, ok = 0, hran = false, html = '', i = 0;
    for (const v of rows) {
      const it = v.it, cil = it.cil;
      if (!hran && !cil) { html += `<li class="hran">${G.bezc ? `▲ ${G.esc(P.hodne)} · ${G.esc(P.malo)} ▼` : `▲ hranice: ${G.esc(P.cislo)} ▼`}</li>`; hran = true; }
      let chip, typ;
      if (v.rez && cil) { typ = 'ok-rez'; body += 10; ok++; chip = '<span class="pn-chip ok">✓ seknuto správně</span>'; }
      else if (v.rez) { typ = 'rez'; body -= 5; chip = '<span class="pn-chip bad">✗ seknuto zbytečně</span>'; }
      else if (cil) { typ = 'unik'; chip = '<span class="pn-chip miss">○ uteklo</span>'; }
      else { typ = 'ok-nech'; ok++; chip = '<span class="pn-chip neu">✓ správně necháno</span>'; }
      G.zapis(it, typ);
      html += `<li class="anim ${typ === 'ok-nech' ? 'nech' : ''}" style="animation-delay:${Math.min(i++, 14) * 60}ms"><img src="${G.esc(it.p.ik)}" alt=""><span class="n"><b>${G.esc(it.p.nf)}</b><span class="pn-hodn">${G.esc(G.hodn(it.p, k))}</span> · ${G.esc(it.p.porce)}</span>${chip}</li>`;
    }
    if (!hran) html += `<li class="hran">▲ hranice ▼</li>`;
    body = Math.max(0, body); G.body(body);
    const zr = rows.filter(v => v.it.zr && (v.rez !== v.it.cil));
    const posl = this.kolo >= 3;
    G.q('.pn-odhal .pn-in').innerHTML = `<h2>Odhalení · kolo ${this.kolo}</h2><p class="pn-sub">${P.ik} ${G.esc(G.pravText(k))} na porci · nahoře splňuje, dole ne</p>` +
      `<div class="pn-cisla"><div><small>Body za kolo</small><b>+${body}</b></div><div><small>Správně</small><b>${ok} z ${rows.length}</b></div><div><small>V košíku</small><b>${rows.filter(v => v.rez).length}</b></div></div>` +
      (zr.length ? `<p class="pn-kontext">Nachytalo vás: ${zr.slice(0, 3).map(v => '<b>' + G.esc(v.it.p.n) + '</b>').join(', ')}.</p>` : '') +
      `<ol class="pn-stup" aria-label="Potraviny kola seřazené od nejvíc ${G.esc(P.gen)}">${html}</ol>` +
      `<p class="pn-kontext">${G.esc(G.ctx(k))}</p>` +
      `<div class="pn-akce"><button type="button" class="btn pn-dalsi">${posl ? 'Celkové vyhodnocení' : 'Další kolo'}</button></div>`;
    G.karta('.pn-odhal'); G.q('.pn-odhal').scrollTop = 0;
    G.ozn(`Odhalení kola ${this.kolo}. Správně ${ok} z ${rows.length}, ${body} bodů.`);
    const b = G.q('.pn-dalsi'); b.focus({ preventScroll: true });
    b.addEventListener('click', () => posl ? (this.konci = true, G.konec()) : this.dalsi(G));
  },
  chip(G, z) { return z.typ === 'rez' ? '<span class="pn-chip bad">✗ seknuto zbytečně</span>' : z.typ === 'unik' ? '<span class="pn-chip miss">○ uteklo</span>' : '<span class="pn-chip ok">✓ trefa</span>'; },
  konecNadpis() { return 'Tři kola naslepo za vámi'; }
};
