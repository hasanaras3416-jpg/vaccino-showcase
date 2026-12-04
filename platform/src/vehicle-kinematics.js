// Süspansiyon yaylanması ve direksiyon dönüşü — CAD kinematik çözücüsünden (araclar/site_kinematik.py) üretilen tablo.
// Her köşe/parça grubu için yaylanma × kremayer ızgarasında 3×4 afin matris (site çerçevesi). Ara değerleme çift doğrusal.
// Parçalar adlarından sınıflandırılır (GLB düğüm adları = CAD etiketleri).
const GRUPLAR = [
  ['alt', /^(alt_salincak|civata_M10x50_amortisor_alt)/], ['ust', /^ust_salincak/], ['coilover', /^coilover/],
  ['rot', /^(rot_on|toe_kolu)/], ['dik', /^(porya|kaliper_zarfi|P8_|P9_|P13_)/],
  ['aks', /^P6_/], ['aks_dis', /^(P7_|P5_kardan_dis|P10_kardan_korugu_dis)/]
];
const DIREKSIYON = /^direksiyon_(simidi|cabuk|kolonu|kardan)/;

// Senaryo (16 s döngü): tümsek, çukur, yalpa, direksiyon kilitten kilide, slalom — src/animasyon.py DON_* ile aynı
const SURE = 16, RM = 48;
const KRM = [[0,0],[1,0],[3,RM],[4,RM],[6,-RM],[7,-RM],[8.5,0],[9.5,0],[10.5,RM*.6],[11.5,-RM*.6],[12.5,RM*.6],[13.5,-RM*.6],[14.5,0],[SURE,0]];
const YAY = [[0,[0,0]],[3,[0,0]],[3.5,[20,20]],[4,[-25,-25]],[4.5,[0,0]],[6,[0,0]],[6.5,[20,-20]],[7,[-20,20]],[7.5,[0,0]],
             [10.5,[0,0]],[11.5,[12,-12]],[12.5,[-12,12]],[13.5,[12,-12]],[14.5,[0,0]],[SURE,[0,0]]];
function ease(a, b, u) { u = Math.min(Math.max(u, 0), 1); const k = (1 - Math.cos(Math.PI * u)) / 2; return Array.isArray(a) ? a.map((v, i) => v + (b[i] - v) * k) : a + (b - a) * k; }
function anahtar(t, keys) { for (let i = 0; i < keys.length - 1; i++) { const [t0, v0] = keys[i], [t1, v1] = keys[i + 1]; if (t >= t0 && t <= t1) return ease(v0, v1, (t - t0) / (t1 - t0)); } return keys[keys.length - 1][1]; }

export async function createKinematics(T, {url, frame, wheels, rollers}) {
  const tablo = await (await fetch(url)).json();
  const {dy: DY, rack: RK} = tablo;
  const parcalar = [];            // {node, kose, grup, pre, post}
  const sinif = ad => {
    for (const [g, re] of GRUPLAR) if (re.test(ad)) {
      const on = /_on(_|$)/.test(ad), arka = /_arka(_|$)/.test(ad) || /^P\d/.test(ad);
      if (!on && !arka) return null;
      return {kose: `${on ? 'on' : 'arka'}_${/_sag(_|$)/.test(ad) ? 'sag' : 'sol'}`, grup: g};
    }
    return null;
  };
  frame.updateMatrixWorld(true);
  const direksiyon = [];
  const secili = new Set();
  const atasiSecili = o => { for (let a = o.parent; a; a = a.parent) if (secili.has(a)) return true; return false; };
  frame.traverse(o => {
    if (!o.userData?.cadNode || atasiSecili(o)) return;
    const s = sinif(o.name);
    if (s || DIREKSIYON.test(o.name)) secili.add(o);
    if (s) parcalar.push({node: o, ...s});
    else if (DIREKSIYON.test(o.name)) direksiyon.push({node: o});
  });
  for (const p of [...parcalar, ...direksiyon]) {
    p.node.updateWorldMatrix(true, false);
    p.P = p.node.parent.matrixWorld.clone(); p.Pi = p.P.clone().invert(); p.L0 = p.node.matrix.clone();
    p.node.matrixAutoUpdate = false;
  }
  // tekerler: teker grubunun üstüne bir kinematik sarmalayıcı (dönüş tekerin kendi ekseninde kalır)
  const sar = [];
  for (const r of rollers) {
    const k = `${r.rear ? 'arka' : 'on'}_${r.right ? 'sag' : 'sol'}`;
    const g = new T.Group(); g.name = `kin_${k}`; g.matrixAutoUpdate = false;
    r.wheel.parent.add(g); g.add(r.wheel); g.updateWorldMatrix(true, false);
    sar.push({node: g, kose: k, P: g.parent.matrixWorld.clone(), Pi: g.parent.matrixWorld.clone().invert()});
  }
  const kolA = new T.Vector3(...tablo.kolon.a), kolB = new T.Vector3(...tablo.kolon.b), kolU = kolB.clone().sub(kolA).normalize();
  const M4 = new T.Matrix4(), W = new T.Matrix4(), R4 = new T.Matrix4();

  function matris(kose, grup, dy, rk) {
    const izgara = tablo.kose[kose];
    const fi = Math.min(Math.max((dy - DY[0]) / (DY[1] - DY[0]), 0), DY.length - 1.0001);
    const i = Math.floor(fi), a = fi - i;
    const satir = izgara[0].length;
    let j = 0, b = 0;
    if (satir > 1) { const fj = Math.min(Math.max((rk - RK[0]) / (RK[1] - RK[0]), 0), RK.length - 1.0001); j = Math.floor(fj); b = fj - j; }
    const m = new Array(12).fill(0);
    for (const [ii, wa] of [[i, 1 - a], [i + 1, a]]) for (const [jj, wb] of (satir > 1 ? [[j, 1 - b], [j + 1, b]] : [[0, 1]])) {
      const v = izgara[ii][jj][grup]; if (!v) return null;
      for (let k = 0; k < 12; k++) m[k] += v[k] * wa * wb;
    }
    return M4.set(m[0], m[1], m[2], m[3], m[4], m[5], m[6], m[7], m[8], m[9], m[10], m[11], 0, 0, 0, 1);
  }
  function uygula(p, T4) {                     // dünya dönüşümü T4: L' = P⁻¹ · T4 · P · L0
    W.copy(p.Pi).multiply(T4).multiply(p.P);
    if (p.L0) W.multiply(p.L0);
    p.node.matrix.copy(W); p.node.matrixWorldNeedsUpdate = true;
  }
  let zaman = 0;
  function poz(t) {
    const [yl, yr] = anahtar(t, YAY), rk = anahtar(t, KRM);
    const dyK = {on_sol: yl, arka_sol: yl, on_sag: yr, arka_sag: yr};
    const rkK = k => (k.startsWith('on') ? rk : 0);   // sağ köşe aynalaması tabloda yapıldı (site_kinematik.py); burada tekrar ters çevrilmez
    for (const p of parcalar) { const m = matris(p.kose, p.grup, dyK[p.kose], rkK(p.kose)); if (m) uygula(p, m); }
    for (const s of sar) { const m = matris(s.kose, 'dik', dyK[s.kose], rkK(s.kose)); if (m) uygula(s, m); }
    const aci = rk / RM * Math.PI * tablo.kolon.tam_tur_derece / 180;
    R4.makeTranslation(kolA.x, kolA.y, kolA.z).multiply(new T.Matrix4().makeRotationAxis(kolU, -aci)).multiply(new T.Matrix4().makeTranslation(-kolA.x, -kolA.y, -kolA.z));
    for (const d of direksiyon) uygula(d, R4);
  }
  poz(0);
  return {
    tick(dt) { zaman = (zaman + dt) % SURE; poz(zaman); },
    reset() { zaman = 0; poz(0); },
    get time() { return zaman; }
  };
}
