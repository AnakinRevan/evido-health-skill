// Sestavení 3D těla pro Mapu těla (Evido): telo-muz.glb a telo-zena.glb z HuBMAP HRA 3D Reference Object Library. Plakáty a kotvy značek pak nahled.py.
// Licence modelu: CC BY 4.0 (viz LICENSE vedle). Skript je součást skillu (MIT); stažená data do repa nepatří.
//
// 1) Stáhnout zdrojové GLB (bez účtu) do prázdné složky mimo repo, např. hra/M a hra/F:
//      https://raw.githubusercontent.com/hubmapconsortium/ccf-releases/main/v1.2/models/<soubor>
//      mozek z v1.3 (bajtově shodný s v1.2, ale ve v1.3 výslovně CC BY 4.0):
//      https://raw.githubusercontent.com/hubmapconsortium/ccf-releases/main/v1.3/models/Allen_<M|F>_Brain.glb
//    Soubory (# = M nebo F): Allen_#_Brain, VH_#_Skin, VH_#_Spinal_Cord, VH_#_Heart, VH_#_Blood_Vasculature, VH_#_Lung,
//    VH_#_Liver, VH_#_Pancreas, VH_#_Small_Intestine, SBU_#_Intestine_Large, VH_#_Kidney_L, VH_#_Kidney_R,
//    VH_#_Ureter_L, VH_#_Ureter_R, VH_#_Urinary_Bladder, VH_#_Eye_L, VH_#_Eye_R, VH_#_Knee_L, VH_#_Knee_R,
//    VH_#_Spleen, VH_#_Pelvis, VH_M_Prostate, VH_F_Uterus, VH_F_Ovary_L/R, VH_F_Fallopian_Tube_L/R (vše .glb).
//    Z v1.3 (uložit jako VH_F_Mammary_Gland_L/R.glb): 3d-vh-f-mammary-gland-l/r.glb.
//    Z v1.4 (uložit jako VH_#_Tonsil_L/R.glb): 3d-vh-<m|f>-palatine-tonsil-l/r.glb. Hrtan a průdušnice jsou
//    už v souboru plic v1.2 – vyčlení se z něj podle názvu uzlu.
//    Ploténky (uložit jako VH_#_Disk.glb): https://cdn.humanatlas.io/digital-objects/ref-organ/intervertebral-disk-<male|female>/v1.0/
//    assets/3d-vh-<m|f>-intervertebral-disk.glb (CC BY 4.0).
// 2) Knihovny do jiné prázdné složky:  npm install @gltf-transform/core@4 meshoptimizer@1
// 3) node sestav.mjs --moduly <složka s node_modules> --muz <složka M> --zena <složka F> [--ven <výstup>]
//    (výchozí výstup = složka tohoto skriptu). Data se jen čtou jako geometrie, nic z nich se nespouští.
//
// Výstup: glTF 2.0 (GLB), jedna síť na soustavu (uzel = id: kuze, mozek, micha, srdce, tepny, zily, plice, jatra,
// slinivka, streva, ledviny, mocove, slezina, oci, koleno_p, koleno_l, dychaci, mandle, kosti_panve, prostata (muž),
// rodidla, prsa (žena), plotenky – strana z pohledu člověka: jeho pravé = -x). Poloha int16 (KHR_mesh_quantization, měřítko v uzlu), indexy uint16/32,
// pořadí optimalizované pro gzip. Normály se dopočítají v prohlížeči (hladké – vrcholy jsou svařené).
// Souřadnice: y nahoru, +z dopředu, výška kůže 1,8, chodidla na -0,9. V scenes[0].extras.kotvy jsou změřená místa pro
// značky „tady měníte“ (pas, kotníky, paže).
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const arg = k => { const i = process.argv.indexOf('--' + k); return i > 0 ? process.argv[i + 1] : null; };
const MOD = arg('moduly'), ZDROJ = { M: arg('muz'), F: arg('zena') };
const VEN = arg('ven') || path.dirname(fileURLToPath(import.meta.url));
if (!MOD || (!ZDROJ.M && !ZDROJ.F)) { console.error('Použití: node sestav.mjs --moduly <dir> --muz <dir> --zena <dir> [--ven <dir>]'); process.exit(1); }
const req = createRequire(path.resolve(MOD, 'x.js'));
const { NodeIO } = req('@gltf-transform/core');
const { MeshoptSimplifier, MeshoptEncoder } = req('meshoptimizer');
await MeshoptSimplifier.ready; await MeshoptEncoder.ready;
const io = new NodeIO();

// rozpočet trojúhelníků; mozek a srdce víc a bez „sloppy“ zjednodušení (zblízka hladké)
const CIL = { kuze: 12000, mozek: 13000, micha: 900, srdce: 9000, tepny: 7000, zily: 4500, plice: 5500, jatra: 2200,
  slinivka: 1100, streva: 3800, ledviny: 1800, mocove: 1100, slezina: 900, oci: 1200, koleno_p: 1600, koleno_l: 1600,
  dychaci: 1400, plotenky: 2400, mandle: 300, kosti_panve: 2600, prostata: 400, rodidla: 900, prsa: 1400 };
const HLADKE = new Set(['mozek', 'srdce']);

async function zGlb(soubor, filtr) {
  const doc = await io.read(soubor);
  const P = [], I = [];
  for (const n of doc.getRoot().listNodes()) {
    const m = n.getMesh(); if (!m) continue;
    if (filtr && !filtr(n.getName())) continue;
    const W = n.getWorldMatrix();
    for (const pr of m.listPrimitives()) {
      const pos = pr.getAttribute('POSITION'), ind = pr.getIndices(), base = P.length / 3, v = [0, 0, 0];
      for (let i = 0; i < pos.getCount(); i++) { pos.getElement(i, v);
        P.push(W[0]*v[0]+W[4]*v[1]+W[8]*v[2]+W[12], W[1]*v[0]+W[5]*v[1]+W[9]*v[2]+W[13], W[2]*v[0]+W[6]*v[1]+W[10]*v[2]+W[14]); }
      if (ind) for (let i = 0; i < ind.getCount(); i++) I.push(base + ind.getScalar(i));
      else for (let i = 0; i < pos.getCount(); i++) I.push(base + i);
    }
  }
  return { P, I };
}
const spoj = (...a) => { const P = [], I = []; for (const g of a) { const o = P.length / 3; for (const p of g.P) P.push(p); for (const i of g.I) I.push(i + o); } return { P, I }; };

// svaření vrcholů, zjednodušení, Taubinovo vyhlazení (mozek, srdce), pořadí pro vertex cache
function zpracuj({ P, I }, cil, hladke) {
  const map = new Map(), P2 = [], remap = new Uint32Array(P.length / 3);
  for (let i = 0; i < P.length / 3; i++) {
    const k = Math.round(P[i*3] * 2000) + ',' + Math.round(P[i*3+1] * 2000) + ',' + Math.round(P[i*3+2] * 2000);
    let j = map.get(k); if (j === undefined) { j = P2.length / 3; map.set(k, j); P2.push(P[i*3], P[i*3+1], P[i*3+2]); }
    remap[i] = j;
  }
  let idx = new Uint32Array(I.length); for (let i = 0; i < I.length; i++) idx[i] = remap[I[i]];
  // degenerované trojúhelníky pryč
  { const o = []; for (let t = 0; t < idx.length; t += 3) { const a = idx[t], b = idx[t+1], c = idx[t+2]; if (a !== b && b !== c && a !== c) o.push(a, b, c); } idx = Uint32Array.from(o); }
  let pos = new Float32Array(P2); const t0 = idx.length / 3;
  if (t0 > cil) {
    let [s] = MeshoptSimplifier.simplify(idx, pos, 3, cil * 3, hladke ? 0.02 : 0.05, []);
    if (!hladke && s.length / 3 > cil * 1.3) { const [t] = MeshoptSimplifier.simplifySloppy(s, pos, 3, null, cil * 3, 1); if (t.length) s = t; }
    if (hladke && s.length / 3 > cil * 1.15) { const [t] = MeshoptSimplifier.simplify(s, pos, 3, cil * 3, 1, ['LockBorder']); s = t; }
    idx = s;
  }
  // kompakce
  { const used = new Int32Array(pos.length / 3).fill(-1), P3 = [], i2 = new Uint32Array(idx.length);
    for (let i = 0; i < idx.length; i++) { const v = idx[i]; if (used[v] < 0) { used[v] = P3.length / 3; P3.push(pos[v*3], pos[v*3+1], pos[v*3+2]); } i2[i] = used[v]; }
    pos = new Float32Array(P3); idx = i2; }
  if (hladke) taubin(pos, idx, 6);
  const [rm, n] = MeshoptEncoder.reorderMesh(idx, true, false);
  const p2 = new Float32Array(n * 3); for (let i = 0; i < rm.length; i++) if (rm[i] !== 0xffffffff) for (let a = 0; a < 3; a++) p2[rm[i]*3+a] = pos[i*3+a];
  return { pos: p2, idx, t0 };
}
function taubin(pos, idx, kroku) {
  const n = pos.length / 3, sous = Array.from({ length: n }, () => new Set());
  for (let t = 0; t < idx.length; t += 3) for (let k = 0; k < 3; k++) { const a = idx[t+k], b = idx[t+(k+1)%3]; sous[a].add(b); sous[b].add(a); }
  const krok = lam => { const o = new Float32Array(pos);
    for (let i = 0; i < n; i++) { const s = sous[i]; if (!s.size) continue; let x = 0, y = 0, z = 0;
      for (const j of s) { x += pos[j*3]; y += pos[j*3+1]; z += pos[j*3+2]; }
      o[i*3] += lam * (x / s.size - pos[i*3]); o[i*3+1] += lam * (y / s.size - pos[i*3+1]); o[i*3+2] += lam * (z / s.size - pos[i*3+2]); }
    pos.set(o); };
  for (let k = 0; k < kroku; k++) { krok(0.5); krok(-0.53); }
}

function bbox(P) { const mn = [1e9, 1e9, 1e9], mx = [-1e9, -1e9, -1e9]; for (let i = 0; i < P.length; i++) { const a = i % 3; if (P[i] < mn[a]) mn[a] = P[i]; if (P[i] > mx[a]) mx[a] = P[i]; } return { mn, mx }; }
function normalizace(kuzeP) {
  const { mn, mx } = bbox(kuzeP); const k = 1.8 / (mx[1] - mn[1]);
  const cx = (mn[0] + mx[0]) / 2, cz = (mn[2] + mx[2]) / 2;
  return (P) => { const o = new Array(P.length); for (let i = 0; i < P.length; i += 3) { o[i] = (P[i] - cx) * k; o[i+1] = (P[i+1] - mn[1]) * k - 0.9; o[i+2] = (P[i+2] - cz) * k; } return o; };
}
// průřez kůže ve výšce y: elipsa (střed, poloosy) bodů, které splní filtr
function rez(pos, y, f, tl = 0.012) {
  let x0 = 1e9, x1 = -1e9, z0 = 1e9, z1 = -1e9, n = 0;
  for (let i = 0; i < pos.length; i += 3) { const x = pos[i], yy = pos[i+1], z = pos[i+2];
    if (Math.abs(yy - y) < tl && f(x, z)) { n++; x0 = Math.min(x0, x); x1 = Math.max(x1, x); z0 = Math.min(z0, z); z1 = Math.max(z1, z); } }
  const r = v => Math.round(v * 1000) / 1000;
  return { c: [r((x0 + x1) / 2), r(y), r((z0 + z1) / 2)], rx: r((x1 - x0) / 2 * 1.06 + 0.004), rz: r((z1 - z0) / 2 * 1.06 + 0.004), n };
}

async function telo(p, dir) {
  const f = (n, filtr) => zGlb(path.join(dir, n.replace('#', p) + '.glb'), filtr);
  const art = n => /arter|aorta|trunk|arch/i.test(n) && !/vein|vena/i.test(n), ven = n => /vein|vena/i.test(n);
  // hrtan a průdušnice (krk) jsou v souboru plic; průdušky v hrudníku zůstávají u plic (najetí na hrudník ≠ krk)
  const dych = n => /cricoid|epiglot|thyroid_cart|arytenoid|corniculate|trache|carina/i.test(n), jen_plice = n => !dych(n);
  const je = async (n, filtr) => fs.existsSync(path.join(dir, n.replace('#', p) + '.glb')) ? f(n, filtr) : { P: [], I: [] };
  const zlaza = n => !/fat|ligament/i.test(n);   // prsní žláza bez tuku a vazů (zakryly by srdce)
  const sk = {
    kuze: await f('VH_#_Skin'), mozek: await f('Allen_#_Brain'), micha: await f('VH_#_Spinal_Cord'), srdce: await f('VH_#_Heart'),
    tepny: await f('VH_#_Blood_Vasculature', art), zily: await f('VH_#_Blood_Vasculature', ven), plice: await f('VH_#_Lung', jen_plice), dychaci: await f('VH_#_Lung', dych),
    jatra: await f('VH_#_Liver'), slinivka: await f('VH_#_Pancreas'),
    streva: spoj(await f('VH_#_Small_Intestine'), await f('SBU_#_Intestine_Large')),
    ledviny: spoj(await f('VH_#_Kidney_L'), await f('VH_#_Kidney_R')),
    mocove: spoj(await f('VH_#_Ureter_L'), await f('VH_#_Ureter_R'), await f('VH_#_Urinary_Bladder')),
    slezina: await f('VH_#_Spleen'), oci: spoj(await f('VH_#_Eye_L'), await f('VH_#_Eye_R')),
    koleno_p: await f('VH_#_Knee_R'), koleno_l: await f('VH_#_Knee_L'),
    plotenky: await f('VH_#_Disk', n => !/nucleus/i.test(n)),   // jádro ploténky je uvnitř – neviditelné
    mandle: spoj(await f('VH_#_Tonsil_L'), await f('VH_#_Tonsil_R')),
    kosti_panve: await f('VH_#_Pelvis', n => !/spongy/i.test(n)),   // houbovitá kost je uvnitř kompaktní – neviditelná
    prostata: await je('VH_#_Prostate'),
    rodidla: spoj(await je('VH_#_Uterus'), await je('VH_#_Ovary_L'), await je('VH_#_Ovary_R'), await je('VH_#_Fallopian_Tube_L'), await je('VH_#_Fallopian_Tube_R')),
    prsa: spoj(await je('VH_#_Mammary_Gland_L', zlaza), await je('VH_#_Mammary_Gland_R', zlaza)),
  };
  const nf = normalizace(sk.kuze.P);
  const vys = {}, stat = {};
  for (const k in sk) { if (!sk[k].I.length) continue; const r = zpracuj({ P: nf(sk[k].P), I: sk[k].I }, CIL[k], HLADKE.has(k)); vys[k] = r; stat[k] = [r.t0, r.idx.length / 3]; }
  // kotvy na kůži: pas (výška 61 % postavy), kotníky, paže
  const K = vys.kuze.pos;
  const kotvy = {
    pas: rez(K, 0.2, x => Math.abs(x) < 0.19),
    kotnik_l: rez(K, -0.8, x => x > 0.02), kotnik_p: rez(K, -0.8, x => x < -0.02),
  };
  // paže: průřez s víc body, zrcadlově na obě strany (tenká vrstva kůže na paži má málo vrcholů)
  const pl = rez(K, 0.42, x => x > 0.2, 0.015), pp = rez(K, 0.42, x => x < -0.2, 0.015), pa = pl.n >= pp.n ? pl : { ...pp, c: [-pp.c[0], pp.c[1], pp.c[2]] };
  kotvy.paze_l = pa; kotvy.paze_p = { ...pa, c: [-pa.c[0], pa.c[1], pa.c[2]] };
  return { vys, stat, kotvy };
}

// zápis GLB (glTF 2.0) bez další knihovny
function zapisGlb(soubor, { vys, kotvy }, info) {
  const bufs = [], views = [], acc = [], meshes = [], nodes = []; let off = 0;
  const pridej = (ta, target) => { const b = Buffer.from(ta.buffer, ta.byteOffset, ta.byteLength); const pad = (4 - (b.length % 4)) % 4;
    views.push({ buffer: 0, byteOffset: off, byteLength: b.length, target }); bufs.push(b, Buffer.alloc(pad)); off += b.length + pad; return views.length - 1; };
  for (const [id, { pos, idx }] of Object.entries(vys)) {
    const { mn, mx } = bbox(pos), sc = mx.map((v, a) => (v - mn[a]) / 65534 || 1e-6), q = new Int16Array(pos.length);
    for (let i = 0; i < pos.length; i++) { const a = i % 3; q[i] = Math.max(-32767, Math.min(32767, Math.round((pos[i] - mn[a]) / sc[a]) - 32767)); }
    const qmn = [0, 1, 2].map(a => Math.min(...q.filter((_, i) => i % 3 === a))), qmx = [0, 1, 2].map(a => Math.max(...q.filter((_, i) => i % 3 === a)));
    const vp = pridej(q, 34962), u32 = pos.length / 3 > 65535, ii = u32 ? idx : Uint16Array.from(idx), vi = pridej(ii, 34963);
    acc.push({ bufferView: vp, componentType: 5122, count: pos.length / 3, type: 'VEC3', min: qmn, max: qmx });
    acc.push({ bufferView: vi, componentType: u32 ? 5125 : 5123, count: ii.length, type: 'SCALAR' });
    meshes.push({ name: id, primitives: [{ attributes: { POSITION: acc.length - 2 }, indices: acc.length - 1 }] });
    // dekvantizace v uzlu: p = q*sc + (mn + 32767*sc)
    nodes.push({ name: id, mesh: meshes.length - 1, scale: sc, translation: mn.map((m, a) => m + 32767 * sc[a]) });
  }
  const json = { asset: { version: '2.0', generator: 'Evido sestav.mjs', copyright: info.copyright },
    extensionsUsed: ['KHR_mesh_quantization'], extensionsRequired: ['KHR_mesh_quantization'],
    scene: 0, scenes: [{ nodes: nodes.map((_, i) => i), extras: { kotvy, pohlavi: info.pohlavi } }], nodes, meshes, accessors: acc,
    bufferViews: views, buffers: [{ byteLength: off }] };
  let js = Buffer.from(JSON.stringify(json)); js = Buffer.concat([js, Buffer.alloc((4 - js.length % 4) % 4, 0x20)]);
  const bin = Buffer.concat(bufs), hl = Buffer.alloc(12), hj = Buffer.alloc(8), hb = Buffer.alloc(8);
  hl.writeUInt32LE(0x46546c67, 0); hl.writeUInt32LE(2, 4); hl.writeUInt32LE(12 + 8 + js.length + 8 + bin.length, 8);
  hj.writeUInt32LE(js.length, 0); hj.writeUInt32LE(0x4e4f534a, 4); hb.writeUInt32LE(bin.length, 0); hb.writeUInt32LE(0x004e4942, 4);
  fs.writeFileSync(soubor, Buffer.concat([hl, hj, js, hb, bin]));
}

const COPY = 'Model: HuBMAP HRA 3D Reference Object Library (v1.2; mozek Allen Human Reference Atlas 3D, soubor HRA v1.3), CC BY 4.0, https://creativecommons.org/licenses/by/4.0/ – upraveno (Evido: výběr orgánů, zjednodušení, vyhlazení)';
for (const [p, jm] of [['M', 'telo-muz.glb'], ['F', 'telo-zena.glb']]) {
  if (!ZDROJ[p]) continue;
  const t = await telo(p, ZDROJ[p]);
  const ven = path.join(VEN, jm); zapisGlb(ven, t, { pohlavi: p, copyright: COPY });
  const troj = Object.values(t.stat).reduce((s, x) => s + x[1], 0);
  console.log(jm, Math.round(fs.statSync(ven).size / 1024), 'KiB,', troj, 'trojúhelníků', JSON.stringify(t.stat));
  console.log('  kotvy', JSON.stringify(t.kotvy));
}
