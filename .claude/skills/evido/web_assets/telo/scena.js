/* Evido – 3D tělo pro Mapu těla: společná stavba scény pro web (mapa.html) i pro plakáty a kotvy (nahled.py).
   Model: HuBMAP HRA 3D Reference Object Library (CC BY 4.0), sestavený v sestav.mjs. Potřebuje jen THREE
   (three-evido.min.js); nic nestahuje a nic nekreslí sám – kreslí volající (kreslení jen na požádání). */
window.EvTelo = (function () {
  'use strict';
  const FOV = 20, POL = Math.PI * .49;   // úzký zorný úhel, kamera ve výšce očí (širší úhel a pohled shora tělo zavalí)
  /* orgány v barvách soustav (jako v atlasu) */
  const SOUSTAVY = { mozek: 0xe2b53a, micha: 0xe2b53a, srdce: 0xc0392f, tepny: 0xd2443a, zily: 0x3f66c9, plice: 0xe39aa2, jatra: 0x9a4836,
    slinivka: 0xe0ae6a, streva: 0xe3958a, ledviny: 0x9e3f55, mocove: 0xd3a13c,
    slezina: 0x7d3c5a, oci: 0x8fb3d9, koleno_p: 0xd9c9a3, koleno_l: 0xd9c9a3,
    dychaci: 0xc9a9a6, plotenky: 0x8fc1c9, mandle: 0xd46a7e, kosti_panve: 0xe6dcc3, prostata: 0xb5677d, rodidla: 0xc76b8a, prsa: 0xe8b4a8 };

  /* GLB ze sestav.mjs: poloha int16 × měřítko + posun v uzlu (KHR_mesh_quantization), indexy 16/32 bit.
     Vlastní malá čtečka – celý GLTFLoader by pro jeden známý soubor zbytečně zvětšil three-evido.min.js. */
  function geometrie(T, buf) {
    const dv = new DataView(buf); if (dv.getUint32(0, true) !== 0x46546c67) throw new Error('glb');
    const jl = dv.getUint32(12, true), J = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 20, jl))), bo = 28 + jl, geo = {};
    J.nodes.forEach(n => {
      const pm = J.meshes[n.mesh].primitives[0], pa = J.accessors[pm.attributes.POSITION], ia = J.accessors[pm.indices];
      const pv = J.bufferViews[pa.bufferView], iv = J.bufferViews[ia.bufferView], q = new Int16Array(buf, bo + pv.byteOffset, pa.count * 3), p = new Float32Array(q.length);
      for (let i = 0; i < q.length; i++) { const a = i % 3; p[i] = q[i] * n.scale[a] + n.translation[a]; }
      const g = new T.BufferGeometry(); g.setAttribute('position', new T.BufferAttribute(p, 3));
      g.setIndex(new T.BufferAttribute(ia.componentType === 5125 ? new Uint32Array(buf, bo + iv.byteOffset, ia.count) : new Uint16Array(buf, bo + iv.byteOffset, ia.count), 1));
      g.computeVertexNormals(); g.computeBoundingSphere(); g.computeBoundingBox(); geo[n.name] = g;
    });
    return { geo, K: (J.scenes[0].extras || {}).kotvy || {} };
  }

  /* záběr celého těla: střed, výška a šířka (m) – stejný pro plakát i 3D, takže plakát sedí na první snímek */
  function cele(geo) { const b = geo.kuze.boundingBox; return { c: [0, (b.min.y + b.max.y) / 2, 0], h: (b.max.y - b.min.y) * 1.06, w: 1.05, az: 0 }; }
  /* vzdálenost kamery, aby se výška h i šířka w vešly do plátna s poměrem stran aspect */
  function vzdal(h, w, aspect) { const t = Math.tan(FOV * Math.PI / 360); return Math.max(h / (2 * t), w / (2 * t * aspect)); }

  /* Kotvy značek změřené paprskem na kůži (bod a vnější normála). Zepředu paprsek ve směru −z, zezadu +z, hlava shora.
     Používá jen nahled.py (výsledek je v kotvy-2d.json); web kotvy neměří. */
  function mer(T, geo, K) {
    const r3 = v => Math.round(v * 1000) / 1000, P = geo.kuze.attributes.position.array, bb = geo.kuze.boundingBox;
    const ymin = bb.min.y, Hh = bb.max.y - ymin, yf = f => ymin + Hh * f;
    const kuze = new T.Mesh(geo.kuze, new T.MeshBasicMaterial({ side: T.DoubleSide })), ray = new T.Raycaster();
    const hit = (o, d) => {
      ray.set(new T.Vector3(...o), new T.Vector3(...d).normalize()); const h = ray.intersectObject(kuze, false)[0]; if (!h) return null;
      const n = h.face.normal.clone(); if (n.dot(ray.ray.direction) > 0) n.negate();
      const p = h.point.clone().addScaledVector(n, .004); return { p: [p.x, p.y, p.z].map(r3), n: [n.x, n.y, n.z].map(r3) };
    };
    const pred = (x, y) => hit([x, y, 2], [0, 0, -1]), zad = (x, y) => hit([x, y, -2], [0, 0, 1]);
    const rez = (f, y, tl) => { const o = []; for (let i = 0; i < P.length; i += 3) if (Math.abs(P[i + 1] - y) < tl && f(P[i])) o.push(P[i]); return o; };
    const A = {};
    A.hlava = hit([0, 2, .03], [0, -1, 0]); if (A.hlava) A.hlava.n = [0, 1, 0];   // temeno: vidět zepředu i zezadu, nepřekrývá oči
    A.oci = pred(0, yf(.935)); A.krk = pred(0, yf(.85));   // štítná žláza: polovina krku, těsně pod hrtanem (ne pod bradou, ne u klíčních kostí)
    const hc = geo.srdce.boundingSphere.center; A.hrudnik = pred(hc.x, hc.y);
    const yp = K.pas ? K.pas.c[1] : yf(.61);
    A.bricho = pred(0, yp + .02); A.zada = zad(0, yp - .03);
    { const L = geo.ledviny.attributes.position.array; let sx = 0, sy = 0, n = 0;   // levá ledvina (jeho levá = +x)
      for (let i = 0; i < L.length; i += 3) if (L[i] > 0) { sx += L[i]; sy += L[i + 1]; n++; }
      A.ledviny = zad(sx / n, sy / n); }
    A.panev = pred(0, yf(.52));
    for (const [s, k] of [[-1, 'p'], [1, 'l']]) {
      /* zápěstí: nejužší vodorovný řez paže nad rukou; koleno: střed řezu nohy ve 28,5 % výšky */
      let best = null;
      for (let y = .22; y > .085; y -= .005) {   // nad dlaní (níž by našel prsty)
        const xs = rez(x => s * x > .25, y, .006); if (xs.length < 6) continue;
        const w = Math.max(...xs) - Math.min(...xs); if (!best || w < best.w) best = { w, y, cx: (Math.max(...xs) + Math.min(...xs)) / 2 };
      }
      if (best) A['ruka_' + k] = pred(best.cx, best.y);
      const ky = yf(.285), ks = rez(x => s * x > .03 && s * x < .3, ky, .008);
      if (ks.length) A['noha_' + k] = pred(ks.reduce((a, b) => a + b, 0) / ks.length, ky);
    }
    for (const k in A) if (!A[k]) delete A[k];
    return A;
  }

  /* Scéna: orgány (neprůhledné, okraj „uRim“ v barvě stavu), skleněná kůže (fresnel, odlesky, zadní stěny slabě),
     skvrna na kůži (uS střed, uSR poloměr – místa bez vlastní sítě), měkký stín. three-evido nemá Vector4: vec3 + float. */
  function scena(T, geo) {
    const sc = new T.Scene(), mats = [], vse = [], ORG = {};
    sc.add(new T.HemisphereLight(0xffffff, 0x9aa4b0, 1.5));
    const sv = new T.DirectionalLight(0xffffff, 1.7); sv.position.set(-1.2, 2.5, 2.2); sc.add(sv);
    const sv2 = new T.DirectionalLight(0xdfe8ff, .9); sv2.position.set(1.6, .6, -2); sc.add(sv2);
    for (const id in SOUSTAVY) {
      if (!geo[id]) continue; const m = new T.MeshStandardMaterial({ color: SOUSTAVY[id], roughness: .4, metalness: 0 }); mats.push(m);
      m.userData.rim = { value: new T.Color(0) };
      m.onBeforeCompile = s => { s.uniforms.uRim = m.userData.rim;
        s.fragmentShader = 'uniform vec3 uRim;\n' + s.fragmentShader.replace('#include <emissivemap_fragment>',
          '#include <emissivemap_fragment>\n totalEmissiveRadiance+=uRim*(0.18+pow(1.0-clamp(abs(dot(normal,normalize(vViewPosition))),0.0,1.0),1.6));'); };
      const x = new T.Mesh(geo[id], m); x.userData.id = id; sc.add(x); ORG[id] = x;
    }
    const kU = { uC: { value: new T.Color() }, uRim: { value: new T.Color() }, uA0: { value: .05 }, uA1: { value: .55 }, uSp: { value: 1 },
      uS: { value: new T.Vector3() }, uSR: { value: 0 }, uSC: { value: new T.Color() }, uCel: { value: 0 } };
    const VS = 'varying vec3 vN;varying vec3 vV;varying vec3 vP;void main(){vec4 mv=modelViewMatrix*vec4(position,1.0);vN=normalize(normalMatrix*normal);vV=-mv.xyz;vP=position;gl_Position=projectionMatrix*mv;}';
    const FS = 'uniform vec3 uC;uniform vec3 uRim;uniform float uA0;uniform float uA1;uniform float uSp;uniform vec3 uS;uniform float uSR;uniform vec3 uSC;uniform float uCel;varying vec3 vN;varying vec3 vV;varying vec3 vP;\n'
      + 'void main(){vec3 n=normalize(vN),v=normalize(vV);\n#ifdef ZADNI\n n=-n;\n#endif\n'
      + 'float f=pow(1.0-clamp(abs(dot(n,v)),0.0,1.0),2.4);float sp=uSR>0.0?1.0-smoothstep(uSR*0.35,uSR,distance(vP,uS)):0.0;vec3 r=mix(uRim,uSC,uCel);\n'
      + 'float nh=max(dot(n,normalize(normalize(vec3(-0.45,0.7,0.6))+v)),0.0),s=pow(nh,70.0)*0.5+pow(nh,9.0)*0.07+pow(max(dot(n,normalize(normalize(vec3(0.8,-0.1,-0.6))+v)),0.0),20.0)*0.12;\n'
      + '#ifdef ZADNI\n float a=uA0*0.5+f*uA1*0.22;s=0.0;\n#else\n float a=uA0+f*uA1+s*uSp*0.6+sp*0.38+uCel*0.05;\n#endif\n'
      + 'vec3 c=mix(uC,r,f)+vec3(s*uSp);c=mix(c,uSC,sp*0.75);gl_FragColor=vec4(c,clamp(a,0.0,1.0));}';
    const kuze = new T.Mesh(geo.kuze, new T.ShaderMaterial({ uniforms: kU, transparent: true, depthWrite: false, vertexShader: VS, fragmentShader: FS }));
    const kuzeZ = new T.Mesh(geo.kuze, new T.ShaderMaterial({ uniforms: kU, transparent: true, depthWrite: false, side: 1, defines: { ZADNI: 1 }, vertexShader: VS, fragmentShader: FS }));
    kuze.renderOrder = 3; kuzeZ.renderOrder = 2.5; sc.add(kuzeZ, kuze); mats.push(kuze.material, kuzeZ.material);
    const stc = document.createElement('canvas'); stc.width = stc.height = 64;
    { const x = stc.getContext('2d'), g = x.createRadialGradient(32, 32, 1, 32, 32, 32); g.addColorStop(0, 'rgba(255,255,255,.34)'); g.addColorStop(.5, 'rgba(255,255,255,.14)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, 64, 64); }
    const stin = new T.Mesh(new T.PlaneGeometry(1.1, .6), new T.MeshBasicMaterial({ transparent: true, depthWrite: false, color: 0, map: new T.CanvasTexture(stc) }));
    stin.rotation.x = -Math.PI / 2; stin.position.set(0, geo.kuze.boundingBox.min.y - .015, -.04); sc.add(stin); vse.push(stin.geometry); mats.push(stin.material);
    /* o: dk (tmavý režim), vyber (něco vybráno → ostatní orgány ztlumit), sit {id:1} (orgány vybraného místa), barva (THREE.Color stavu),
       spot [x,y,z] a spotR (skvrna na kůži), cele (celé tělo: cévy + slabě kůže), plice (plíce a prsní žláza napůl průhledné, ať je vidět srdce) */
    function nastav(o) {
      const dk = !!o.dk, sit = o.sit || {}, b = o.barva || new T.Color(0);
      kU.uC.value.set(dk ? 0x9fb6cc : 0xb7c8d8); kU.uRim.value.set(dk ? 0xe8f2ff : 0x6f8aa6); kU.uA0.value = dk ? .035 : .055; kU.uA1.value = dk ? .52 : .6; kU.uSp.value = dk ? 1 : .75;
      kU.uSC.value.copy(b); kU.uSR.value = o.spot ? (o.spotR || .1) : 0; if (o.spot) kU.uS.value.set(...o.spot); kU.uCel.value = o.cele ? .55 : 0;
      for (const id in ORG) {
        const x = ORG[id], m = x.material, s = !!sit[id], tlum = o.vyber && !s, pl = s && (id === 'plice' || id === 'prsa') && o.plice, pr = tlum || pl;
        const zm = m.transparent !== pr; m.color.set(tlum ? (dk ? 0x55606a : 0xc4ccd4) : SOUSTAVY[id]); m.transparent = pr;
        m.opacity = tlum ? (dk ? .22 : .28) : pl ? .55 : 1; m.depthWrite = !pr; x.renderOrder = pr ? 1 : 0;
        m.userData.rim.value.set(0); if (s) m.userData.rim.value.copy(b).multiplyScalar(dk ? 1.1 : .95); if (zm) m.needsUpdate = true;
      }
    }
    function dispose() { vse.forEach(g => g.dispose()); mats.forEach(m => { if (m.map) m.map.dispose(); m.dispose(); }); }
    return { sc, ORG, kuze, nastav, dispose };
  }
  return { FOV, POL, SOUSTAVY, geometrie, cele, vzdal, mer, scena };
})();
