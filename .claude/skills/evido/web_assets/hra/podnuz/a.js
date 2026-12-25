/* Varianta A – Vlny: vždy jen JEDNA potravina na obrazovce, pomalý let (dá se v klidu přečíst a rozhodnout).
   Po každém řezu i propuštění krátké vyhodnocení (správně / špatně + hodnota) a chvilka pauzy, než přiletí další.
   Rychlost mírně roste se sérií správných odpovědí, po chybě klesne zpět na start; strop drží čitelnost.
   Vlna = 6 potravin s jedním pravidlem (sůl, vláknina, bílkoviny), 6 vln; 3 životy; série násobí body. */
(window.PN_VAR = window.PN_VAR || {}).A = {
  slovo: 'Pod nůž',
  // větší potravina a velký název (20 px = 1,25rem) – čitelnost na mobilu
  velikost: .16, rMin: 52, rMax: 84, pismoJmeno: 20,
  NA_VLNU: 6, VLN: 6,
  RYCHL_START: .5, RYCHL_KROK: .04, RYCHL_STROP: .74,   // let ~4,4 s na startu, nejrychleji ~3 s
  start(G) {
    this.poradi = PN.zamichej(['sul', 'vlak', 'bilk']); this.vlna = 0; this.zivoty = 3; this.konci = false; this.vyhra = false;
    this.rychl = this.RYCHL_START;
    G.hud({ body: 0, serie: 0, zivoty: 3, cas: null, kosik: null, pravidlo: null });
    this.dalsi(G);
  },
  dalsi(G) {
    const k = this.poradi[this.vlna % 3]; this.vlna++;
    G.pravidlo = k; this.n = 0; this.pauza = .4; this.ceka = false;
    G.hud({ pravidlo: k, prog: 1 });
    G.ukazBanner(`Vlna ${this.vlna} ze ${this.VLN} · ${this.NA_VLNU} potravin`, k);
  },
  tick(G, dt) {
    if (this.konci || G.items.length || G.kusy.length) return;   // jen jedna potravina najednou
    if ((this.pauza -= dt) > 0) return;
    if (this.n >= this.NA_VLNU) { G.toastSkryj(); this.vlna >= this.VLN ? this.dohrat(G) : this.dalsi(G); return; }
    G.toastSkryj();
    G.rychl = this.rychl; this.n++;
    G.spawn(G.vyber(G.pravidlo, { pCil: .45, pZr: .55 }), { doba: 11, stred: true });
  },
  // po vyhodnocení pauza, ať se dá přečíst; po chybě delší
  hotovo(G, dobre) {
    G.hud({ prog: 1 - this.n / this.NA_VLNU });
    this.pauza = dobre ? (G.klid ? 1.8 : 1.3) : (G.klid ? 3.2 : 2.6);
    this.rychl = dobre ? Math.min(this.RYCHL_STROP, this.rychl + this.RYCHL_KROK) : this.RYCHL_START;
  },
  rez(G, it) {
    if (it.cil) {
      const m = G.serieOK(); G.body(10 * m); G.zapis(it, 'ok-rez');
      G.toast(it, m > 1 ? `Správně, pod nůž · +${10 * m} bodů` : 'Správně, pod nůž', true);
      this.hotovo(G, true);
    } else {
      G.serieKonec(); G.zapis(it, 'rez');
      G.toast(it, 'Tohle pod nůž nepatřilo'); this.ztrata(G); this.hotovo(G, false);
    }
  },
  unik(G, it) {
    if (it.cil) { G.serieKonec(); G.zapis(it, 'unik'); G.toast(it, 'Tohle mělo jít pod nůž'); this.ztrata(G); this.hotovo(G, false); }
    else { G.zapis(it, 'ok-nech'); G.toast(it, 'Správně necháno', true); this.hotovo(G, true); }
  },
  ztrata(G) {
    this.zivoty--; G.hud({ zivoty: this.zivoty });
    if (this.zivoty <= 0 && !this.konci) { this.konci = true; setTimeout(() => G.konec(), 2200); }
  },
  dohrat(G) { this.konci = true; this.vyhra = true; G.konec(); },
  konecNadpis(G) { return this.vyhra ? `Všech ${this.VLN} vln zvládnuto` : `Konec ve vlně ${this.vlna}`; }
};
