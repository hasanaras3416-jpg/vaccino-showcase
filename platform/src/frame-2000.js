/* Ø30 STEP şasisine dingil 2000 ADAYI değişiklikleri ve denetimleri. frame-step.glb değişmez; ağ çalışma anında düzenlenir.
   Süspansiyon çemberleri hardpoints.json › frame_tubes listesinden (sağ + sol ayna); eski x=470/600 çemberleri ve y=246
   enine borular yok (mekanik metin 1). Kuyruk köşegeni kalan parçası x ≤ 2140'ta düğümde biter (mekanik metin 3).
   Yardımcılar (boru modeli, mesafe, kesim) frame-1900.js / frame-1900-r2.js'ten kopyalandı; eski dosyalar yüklenmez.
   Ölçüler 3B ağ yüzeyinden; CAD ölçümü değildir. ADAY – doğrulanmadı. */
import {layout2000, visualConstants} from './hardpoints.js';
import {toGlb} from './kinematics.js';
import {mountLegs} from './suspension-2000.js';

export const TUBE_R = 15;
export const tailDiagonals = Object.freeze([          // merkez hattı noktalarına doğru oturtulmuş eksen (artık sapma ≈ 10 mm)
  {a: [2138, 399, 599], b: [2816, 307, 240]},
  {a: [2138, 400, -600], b: [2810, 307, -245]}
]);

const sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
const lerp = (a, b, t) => [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t];
export function pointSegment(p, a, b) {
  const ab = sub(b, a), t = Math.max(0, Math.min(1, dot(sub(p, a), ab) / dot(ab, ab)));
  const q = lerp(a, b, t), d = sub(p, q); return {d: Math.hypot(...d), q, t};
}
export function segmentSegment(a, b, c, d, steps = 64) {   // örnekleyerek en kısa mesafe (görsel kontrol için yeterli)
  let best = {d: Infinity};
  for (let i = 0; i <= steps; i++) { const p = lerp(a, b, i / steps), r = pointSegment(p, c, d); if (r.d < best.d) best = {d: r.d, p, q: r.q}; }
  return best;
}
/* Kuyruk köşegeninin silinen kısmı mı? (x > tailCutX ve kuyruk düğümünden önce) */
function onCutDiagonal(p, radius, cutX) {
  for (const {a, b} of tailDiagonals) {
    const r = pointSegment(p, a, b);
    if (r.d < radius && r.q[0] > cutX && r.q[0] < b[0] - 30) return true;
  }
  return false;
}


/* Aday borular (STEP mm): hardpoints.json › frame_tubes (sağ + sol ayna) ve arka alçak raylar (görsel sabit, dosyada yok).
   Önceki x=470/600 çemberleri ve y=246 enine borular kaldırıldı (mekanik metin 1). */
export function newTubes2000(layout = layout2000) {
  const f = layout.frame, tubes = layout.frameTubes.map(t => ({...t, hp: true}));
  for (const s of [-1, 1]) tubes.push({ad: `Arka alçak ray (${s > 0 ? 'sağ' : 'sol'})`, a: [f.lowRails.x[0], f.lowRails.y, s * f.lowRails.z], b: [f.lowRails.x[1], f.lowRails.y, s * f.lowRails.z], kind: 'ray', s});
  return tubes;
}

/* Frame ağından kuyruk köşegeninin silinen kısmındaki üçgenleri çıkarır (geometri kopyalanır). Dönüş: silinen üçgen sayısı. */
export function cutTailDiagonals(mesh, cutX = layout2000.frame.tailCutX) {
  const g = mesh.geometry.clone(), pos = g.attributes.position, idx = g.index;
  const P = i => [pos.getX(i) * 1000 + 1400, pos.getY(i) * 1000 - 135, pos.getZ(i) * 1000];
  const keep = []; let removed = 0;
  for (let i = 0; i < idx.count; i += 3) {
    const a = P(idx.getX(i)), b = P(idx.getX(i + 1)), c = P(idx.getX(i + 2));
    const m = [(a[0] + b[0] + c[0]) / 3, (a[1] + b[1] + c[1]) / 3, (a[2] + b[2] + c[2]) / 3];
    if (onCutDiagonal(m, TUBE_R + 8, cutX)) { removed++; continue; }
    keep.push(idx.getX(i), idx.getX(i + 1), idx.getX(i + 2));
  }
  g.setIndex(keep); g.computeBoundingBox(); g.computeBoundingSphere();
  mesh.geometry = g; return removed;
}
/* STEP ağındaki bir noktanın adı: kuyruk köşegeninin kalan parçası mı, başka bir STEP borusu mu */
export function stepTubeName(p) {
  for (const {a, b} of tailDiagonals) { const r = pointSegment(p, a, b); if (r.d < TUBE_R + 8) return `Kuyruk köşegeni (${p[2] > 0 ? 'sağ' : 'sol'}, x ${Math.round(a[0])}→kesim)`; }
  return `STEP şasi borusu (x ≈ ${Math.round(p[0])}, y ≈ ${Math.round(p[1])}, z ≈ ${Math.round(p[2])})`;
}

/* Direksiyon parçaları (STEP mm, r = yarıçap). Kremayer x, y = tie_rod.inner (hardpoints); yarı boy görsel sabit.
   Rot kolu ve direksiyon kolu ÇİZİLMEZ: rot kolunun z değeri dosyada yok. */
export function steering2000(layout = layout2000, wheelCenter = [1250, 540, 0]) {
  const [x, y] = layout.tieRod.inner, half = visualConstants.rackHalf;
  return [{ad: 'Kremayer', a: [x, y, -half], b: [x, y, half], r: visualConstants.rackR},
          {ad: 'Direksiyon kolonu', a: wheelCenter, b: [x, y, 0], r: 13}];
}

function tubeMesh(T, a, b, r, material) {
  const A = new T.Vector3(...toGlb(a)), B = new T.Vector3(...toGlb(b)), d = B.clone().sub(A);
  const m = new T.Mesh(new T.CylinderGeometry(r / 1000, r / 1000, d.length(), 16), material);
  m.position.copy(A.add(B).multiplyScalar(.5)); m.quaternion.setFromUnitVectors(new T.Vector3(0, 1, 0), d.normalize()); return m;
}
export function buildFrameAdditions2000(T, material, layout = layout2000) {
  const g = new T.Group(); g.name = 'FrameAdditions2000';
  for (const t of newTubes2000(layout)) { const m = tubeMesh(T, t.a, t.b, TUBE_R, material); m.name = t.ad; g.add(m); }
  return g;
}
export function buildSteering2000(T, materials, layout = layout2000) {
  const g = new T.Group(); g.name = 'Steering2000';
  for (const p of steering2000(layout)) g.add(tubeMesh(T, p.a, p.b, p.r, p.ad === 'Kremayer' ? materials.rack : materials.rod));
  return g;
}
/* Orta motor + yarım diferansiyel birimi arka dingilde, akslar teker göbeklerine. Temsili kutu (önceki temsili birimle aynı boy). */
export function buildDrivetrain2000(T, material, layout = layout2000) {
  const g = new T.Group(); g.name = 'Drivetrain2000';
  const x = layout.axles.rear, y = layout.wheelY, hub = layout.track.rear / 2 - 60;
  const box = new T.Mesh(new T.BoxGeometry(.22, .2, .26), material); box.position.set(...toGlb([x, y + 20, 0])); g.add(box);
  for (const s of [-1, 1]) g.add(tubeMesh(T, [x, y, s * 120], [x, y, s * hub], 13, material));
  return g;
}
export const driveUnitBox = (layout = layout2000) => ({min: [layout.axles.rear - 110, layout.wheelY + 20 - 100, -130], max: [layout.axles.rear + 110, layout.wheelY + 20 + 100, 130]});
export function luggageBox(layout = layout2000) {
  const [lx, lz, ly] = layout.luggage.size, x1 = 2120;
  return {min: [x1 - lx, 15, -lz / 2], max: [x1, 15 + ly, lz / 2]};
}
export function buildLuggage(T, material, layout = layout2000) {
  const b = luggageBox(layout), size = [0, 1, 2].map(i => (b.max[i] - b.min[i]) / 1000), c = toGlb([0, 1, 2].map(i => (b.max[i] + b.min[i]) / 2));
  const m = new T.Mesh(new T.BoxGeometry(...size), material); m.position.set(...c); m.name = 'Luggage2000'; return m;
}

/* Ölçüm modeli: kesilmiş Frame ağının üçgenleri (STEP mm) + aday borular (analitik, Ø30). ≤ 0 temas/çakışma. CAD ölçümü değildir. */
export function frameModel2000(mesh, layout = layout2000) {
  const g = mesh.geometry, pos = g.attributes.position, idx = g.index, n = idx.count / 3;
  const tris = new Float64Array(n * 9), box = new Float64Array(n * 6);
  for (let t = 0; t < n; t++) for (let k = 0; k < 3; k++) {
    const i = idx.getX(t * 3 + k), o = t * 9 + k * 3;
    tris[o] = pos.getX(i) * 1000 + 1400; tris[o + 1] = pos.getY(i) * 1000 - 135; tris[o + 2] = pos.getZ(i) * 1000;
  }
  for (let t = 0; t < n; t++) for (let a = 0; a < 3; a++) {
    const v = [tris[t * 9 + a], tris[t * 9 + 3 + a], tris[t * 9 + 6 + a]];
    box[t * 6 + a] = Math.min(...v); box[t * 6 + 3 + a] = Math.max(...v);
  }
  return {tris, box, n, tubes: newTubes2000(layout)};
}

function closestOnTriangle(p, a, b, c) {      // Ericson, Real-Time Collision Detection 5.1.5
  const ab = sub(b, a), ac = sub(c, a), ap = sub(p, a), d1 = dot(ab, ap), d2 = dot(ac, ap);
  if (d1 <= 0 && d2 <= 0) return a;
  const bp = sub(p, b), d3 = dot(ab, bp), d4 = dot(ac, bp);
  if (d3 >= 0 && d4 <= d3) return b;
  const vc = d1 * d4 - d3 * d2;
  if (vc <= 0 && d1 >= 0 && d3 <= 0) return lerp(a, b, d1 / (d1 - d3));
  const cp = sub(p, c), d5 = dot(ab, cp), d6 = dot(ac, cp);
  if (d6 >= 0 && d5 <= d6) return c;
  const vb = d5 * d2 - d1 * d6;
  if (vb <= 0 && d2 >= 0 && d6 <= 0) return lerp(a, c, d2 / (d2 - d6));
  const va = d3 * d6 - d5 * d4;
  if (va <= 0 && d4 - d3 >= 0 && d5 - d6 >= 0) return lerp(b, c, (d4 - d3) / ((d4 - d3) + (d5 - d6)));
  const den = 1 / (va + vb + vc), v = vb * den, w = vc * den;
  return [a[0] + ab[0] * v + ac[0] * w, a[1] + ab[1] * v + ac[1] * w, a[2] + ab[2] * v + ac[2] * w];
}
const triAt = (m, t) => [0, 3, 6].map(o => [m.tris[t * 9 + o], m.tris[t * 9 + o + 1], m.tris[t * 9 + o + 2]]);
/* Noktanın en yakın boru yüzeyine uzaklığı (mm). Ağ içindeki nokta için değer 0 ya da küçük çıkar (yüzeye uzaklık). */
export function clearance(p, model, limit = 400) {
  let best = {mm: Infinity, ad: 'STEP şasi borusu', at: null};
  for (let t = 0; t < model.n; t++) {
    const b = model.box, o = t * 6;
    const dx = Math.max(b[o] - p[0], 0, p[0] - b[o + 3]), dy = Math.max(b[o + 1] - p[1], 0, p[1] - b[o + 4]), dz = Math.max(b[o + 2] - p[2], 0, p[2] - b[o + 5]);
    if (Math.hypot(dx, dy, dz) > Math.min(limit, best.mm)) continue;
    const q = closestOnTriangle(p, ...triAt(model, t)), d = Math.hypot(p[0] - q[0], p[1] - q[1], p[2] - q[2]);
    if (d < best.mm) best = {mm: d, ad: 'STEP şasi borusu', at: q};
  }
  for (const tube of model.tubes) { const r = pointSegment(p, tube.a, tube.b), d = r.d - TUBE_R; if (d < best.mm) best = {mm: d, ad: tube.ad, at: r.q}; }
  return best;
}
/* Ölçüm modelini bir bölgeye indirger (çok noktalı ölçümlerde hız için). min/max STEP mm, pad mm. */
export function subModel(model, min, max, pad = 200) {
  const keep = [];
  for (let t = 0; t < model.n; t++) {
    const o = t * 6, b = model.box;
    if (b[o + 3] < min[0] - pad || b[o] > max[0] + pad || b[o + 4] < min[1] - pad || b[o + 1] > max[1] + pad || b[o + 5] < min[2] - pad || b[o + 2] > max[2] + pad) continue;
    keep.push(t);
  }
  const tris = new Float64Array(keep.length * 9), box = new Float64Array(keep.length * 6);
  keep.forEach((t, i) => { tris.set(model.tris.subarray(t * 9, t * 9 + 9), i * 9); box.set(model.box.subarray(t * 6, t * 6 + 6), i * 6); });
  return {tris, box, n: keep.length, tubes: model.tubes};
}

/* Konumlandırılmış teker (merkez c, aks yönü u) ile boru yüzeyi arasındaki en küçük boşluk (mm). */
export function wheelGap(model, c, u, layout = layout2000) {
  const R = layout.wheelR, W = layout.wheelW;
  const gapOf = p => { const v = sub(p, c), a = dot(v, u), rad = Math.hypot(v[0] - a * u[0], v[1] - a * u[1], v[2] - a * u[2]), dz = Math.abs(a) - W / 2;
    return dz <= 0 ? rad - R : rad <= R ? dz : Math.hypot(rad - R, dz); };
  let best = {mm: Infinity, at: null, ad: 'STEP şasi borusu'};
  for (let t = 0; t < model.n; t++) {
    const b = model.box, o = t * 6;
    if (b[o + 3] < c[0] - R - 150 || b[o] > c[0] + R + 150 || b[o + 4] < c[1] - R - 150 || b[o + 1] > c[1] + R + 150 ||
        Math.max(Math.abs(b[o + 2]), Math.abs(b[o + 5])) < Math.abs(c[2]) - R - 150) continue;
    const T3 = triAt(model, t);
    const len = Math.max(Math.hypot(...sub(T3[1], T3[0])), Math.hypot(...sub(T3[2], T3[0])), Math.hypot(...sub(T3[2], T3[1])));
    const k = Math.min(60, Math.max(2, Math.ceil(len / 5)));
    for (let i = 0; i <= k; i++) for (let j = 0; j <= k - i; j++) {
      const s = i / k, w = j / k, p = [0, 1, 2].map(q => T3[0][q] + (T3[1][q] - T3[0][q]) * s + (T3[2][q] - T3[0][q]) * w);
      const g = gapOf(p); if (g < best.mm) best = {mm: g, at: p, ad: null};
    }
  }
  if (best.at && best.ad === null) best.ad = stepTubeName(best.at);
  for (const tube of model.tubes) for (let i = 0; i <= 80; i++) {
    const p = lerp(tube.a, tube.b, i / 80), g = gapOf(p) - TUBE_R;
    if (g < best.mm) best = {mm: g, at: p, ad: tube.ad};
  }
  return best;
}
function rotateAbout(p, a, axis, deg) {        // Rodrigues: p'yi a noktasından geçen eksen etrafında döndür
  const n = Math.hypot(...axis), k = axis.map(v => v / n), th = deg * Math.PI / 180, v = sub(p, a);
  const c = Math.cos(th), s = Math.sin(th), kv = dot(k, v), cr = [k[1] * v[2] - k[2] * v[1], k[2] * v[0] - k[0] * v[2], k[0] * v[1] - k[1] * v[0]];
  return [0, 1, 2].map(i => a[i] + v[i] * c + cr[i] * s + k[i] * kv * (1 - c));
}

/* Bilgi kartı denetimleri (sağ taraf, +z). solve(key, travel) → cornerSolver çıktısı.
   Dönüş: [{grup, ad, mm (null = ölçülemedi), sinir, fail, not, boru}] — kırmızılar gizlenmez. */
export function runChecks2000(model, solve, layout = layout2000) {
  const out = [], L = layout, st = steering2000(L), tubes = newTubes2000(L).filter(t => t.s === 1), springR = L.coilover.springD / 2, damperR = L.coilover.damperD / 2;
  const add = (grup, ad, mm, opts = {}) => out.push({grup, ad, mm, ...opts, fail: opts.fail ?? (mm == null ? false : opts.sinir != null ? mm < opts.sinir : mm <= 0)});
  const sign = t => `${t > 0 ? '+' : ''}${t} mm`;
  // Ön teker: statik ve tam kilit (king-pin = rotillerden geçen eksen). Açılar susp_results.json › steering
  const fc = L.corners.front, fw = fc.wheelCenter;
  const g0 = wheelGap(model, fw, [0, 0, 1], L); add('Teker', 'Ön teker – en yakın boru (statik)', g0.mm, {boru: g0.ad});
  const kpA = [fc.lower.outerX, fc.lower.outer[1], fc.lower.outer[0]], kpB = [fc.upper.outerX, fc.upper.outer[1], fc.upper.outer[0]], kp = sub(kpB, kpA);
  const S = L.steering;
  for (const [deg, ad] of [[S.inner_deg, `iç ${S.inner_deg}°`], [S.stop_inner_deg, `stoper ${S.stop_inner_deg}° (iç)`], [-S.outer_deg, `dış ${S.outer_deg}°`]]) {
    const c = rotateAbout(fw, kpA, kp, deg), u = sub(rotateAbout([fw[0], fw[1], fw[2] + 1], kpA, kp, deg), c), g = wheelGap(model, c, u, L);
    add('Teker', `Ön teker – tam kilit, ${ad}`, g.mm, {boru: g.ad, not: 'Ackermann doğrulanmadı'});
  }
  // Arka teker: droop / 0 / bump stop / +25, kamber dahil; hedef dinamik ≥ 25 mm
  const rc = L.corners.rear, rx = rc.wheelCenter[0];
  for (const t of [L.droop, 0, L.bumpStop, L.travel]) {
    const p = solve('rear', t), th = p.camberDeg * Math.PI / 180, g = wheelGap(model, [rx, p.wheel[1], p.wheel[0]], [0, -Math.sin(th), Math.cos(th)], L);
    add('Teker', `Arka teker – en yakın boru (${sign(t)})`, g.mm, {sinir: L.wheelClearanceMin, boru: g.ad});
  }
  // Arka coilover – tahrik aksı (aks ekseni). CV körüğü çapı verilmedi: eksen–eksen ve yay yüzeyi–aks ekseni verilir
  for (const t of [L.droop, 0, L.bumpStop, L.travel]) {
    const p = solve('rear', t), coil = [[rc.coilover.plane, p.mount[1], p.mount[0]], [rc.coilover.topX, rc.coilover.top[1], rc.coilover.top[0]]];
    const shaft = [[rx, L.wheelY, 120], [rx, p.wheel[1], p.wheel[0] - 60]], d = segmentSegment(...coil, ...shaft).d;
    add('Coilover', `Arka coilover – tahrik aksı (${sign(t)})`, d - springR, {not: `eksen–eksen ${Math.round(d)} mm; yay yüzeyi – aks ekseni. CV körüğü yarıçapı bu değerden küçük olmalı (körük çapı verilmedi)`});
  }
  // Ön coilover – rot kolu: rot kolu z değeri yok → ölçülemez
  add('Coilover', 'Ön coilover – rot kolu', null, {not: 'ölçülemedi: rot kolu z değeri hardpoints.json’da yok'});
  // Coilover – çember dikmeleri (aynı aks): eksen mesafesi (yay merkezi – dikme) ve yüzey boşluğu
  for (const [key, ad] of [['front', 'Ön'], ['rear', 'Arka']]) {
    const c = L.corners[key], p = solve(key, 0), A = [c.coilover.plane, p.mount[1], p.mount[0]], B = [c.coilover.topX, c.coilover.top[1], c.coilover.top[0]];
    const mid = [0, 1, 2].map(i => B[i] + (A[i] - B[i]) * .58);
    for (const post of tubes.filter(t => t.kind === 'dikme' && Math.abs(t.a[0] - c.wheelCenter[0]) < 200)) {
      const axis = segmentSegment(A, B, post.a, post.b).d;   // coilover ekseni (alt uç – üst bağlantı) – dikme ekseni, en kısa
      const gap = Math.min(segmentSegment(B, mid, post.a, post.b).d - damperR - TUBE_R, segmentSegment(mid, A, post.a, post.b).d - springR - TUBE_R);
      add('Coilover', `${ad} coilover – ${post.ad}`, gap, {not: `coilover ekseni – dikme ekseni en kısa ${Math.round(axis)} mm; değer = gövde/yay yüzeyi – boru yüzeyi`, boru: post.ad});
    }
  }
  // Direksiyon: rot kolu kuralı (dikme ekseninin ≥ 40 mm önü) yalnız x'ten; z yok
  const frontPost = tubes.filter(t => t.kind === 'dikme' && t.a[0] < fc.wheelCenter[0]).sort((a, b) => a.a[0] - b.a[0])[0];
  for (const [nm, p] of [['iç', L.tieRod.inner], ['dış', L.tieRod.outer]])
    add('Direksiyon', `Rot kolu ${nm} ucu – ${frontPost.name} ekseni (yalnız x farkı)`, frontPost.a[0] - p[0], {sinir: visualConstants.steeringRuleAheadOfPost, not: 'z değeri yok; yanal mesafe ölçülemedi'});
  const rack = st.find(p => p.ad === 'Kremayer'), col = st.find(p => p.ad === 'Direksiyon kolonu');
  const nearestTube = (a, b, r) => newTubes2000(L).map(t => ({t, d: segmentSegment(a, b, t.a, t.b).d - r - TUBE_R})).reduce((x, y) => (y.d < x.d ? y : x));
  const rk = nearestTube(rack.a, rack.b, rack.r); add('Direksiyon', 'Kremayer – en yakın aday boru', rk.d, {boru: rk.t.ad, not: `kremayer yarı boyu ${visualConstants.rackHalf} mm temsili`});
  const cl = nearestTube(col.a, col.b, col.r); add('Direksiyon', 'Kolon – en yakın aday boru', cl.d, {boru: cl.t.ad});
  return out;
}
/* Bağlantı noktaları – en yakın boru (bacak başına en kötüsü) + coilover alt bağlantısı (çapraz boru / braket boyu) */
export function mountPoints2000(model, layout = layout2000) {
  const rows = [], name = r => (r.ad === 'STEP şasi borusu' && r.at ? stepTubeName(r.at) : r.ad);
  for (const [key, ad] of [['front', 'Ön'], ['rear', 'Arka']]) {
    const c = layout.corners[key];
    const worst = pts => pts.map(p => clearance(p, model)).reduce((a, b) => (b.mm > a.mm ? b : a));
    const row = (label, r) => ({ad: label, boru: name(r), mm: r.mm});
    rows.push(row(`${ad} alt kol iç pivot`, worst(c.legs.map(x => [x, c.lower.inner[1], c.lower.inner[0]]))));
    rows.push(row(`${ad} üst kol iç pivot`, worst(c.upperLegs.map(x => [x, c.upper.inner[1], c.upper.inner[0]]))));
    rows.push(row(`${ad} coilover üst bağlantı`, clearance([c.coilover.topX, c.coilover.top[1], c.coilover.top[0]], model)));
    const mountZ = c.lower.inner[0] + c.coilover.lowerAt * (c.lower.outer[0] - c.lower.inner[0]), legs = mountLegs(c, c.lower.outer[0], mountZ);
    rows.push({ad: `${ad} coilover alt bağlantı (düzlem x ${c.coilover.plane}; bacaklar x ≈ ${legs.xs.map(Math.round).join(' / ')})`, mm: legs.bracket, kind: legs.kind, braket: true});
  }
  return rows;
}

/* Ayak/bacak zarfı bir x aralığında (varsayılan çember aralığı x 370–500): pts STEP mm noktalar.
   Dönüş: {n, y:[min,max], z:[min,max], worst:{mm, ad, p}, hits:[{ad, mm}]} (hits: yüzeye ≤ 0 olan borular) */
export function envelopeAt(pts, model, xRange = [370, 500]) {
  const inside = pts.filter(p => p[0] >= xRange[0] && p[0] <= xRange[1]);
  if (!inside.length) return {n: 0, xRange};
  const ext = k => [Math.min(...inside.map(p => p[k])), Math.max(...inside.map(p => p[k]))];
  const local = subModel(model, [xRange[0], ext(1)[0], ext(2)[0]], [xRange[1], ext(1)[1], ext(2)[1]], 250);
  let worst = {mm: Infinity}; const hits = new Map();
  for (const p of inside) {
    const r = clearance(p, local, 250), ad = r.ad === 'STEP şasi borusu' && r.at ? stepTubeName(r.at) : r.ad;
    if (r.mm < worst.mm) worst = {mm: r.mm, ad, p};
    if (r.mm <= 0) hits.set(ad, Math.min(hits.get(ad) ?? Infinity, r.mm));
  }
  return {n: inside.length, xRange, y: ext(1), z: ext(2), worst, hits: [...hits].map(([ad, mm]) => ({ad, mm}))};
}
