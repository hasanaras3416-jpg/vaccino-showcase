/* Çift salıncak + coilover ADAYI, dingil 2000 (hardpoints.json → hardpoints.js · layout2000). Kinematik önden
   görünüşte çözülür (kinematics.js · cornerSolver; Python karşılığı susp_calc.py). A-kol bacakları pivot_fore /
   pivot_aft x'lerinde; coilover kendi düzleminde (coilover.lower.plane_x), üst ucu coilover.upper noktasında.
   Coilover alt ucu alt kolun fraction oranındadır (önden görünüş). O noktada bacaklar eğik olduğu için başka x'tedir:
   düzlem iki bacağın arasında kalırsa bacaklar arasına çapraz boru (ön), dışında kalırsa en yakın bacağa braket (arka)
   çizilir. Rakamlar dosyadan; burada süspansiyon ölçüsü yazılmaz. ADAY – doğrulanmadı. */
import {layout2000} from './hardpoints.js';
import {cornerSolver, toGlb} from './kinematics.js';

/* Coilover alt ucundaki (aynı z) bacak x'leri ve bağlantı biçimi. outerX: rotil x (dosyada lower_arm.outer[0]). */
export function mountLegs(corner, lowerOuterZ = corner.lower.outer[0], mountZ) {
  const k = (mountZ - corner.lower.inner[0]) / (lowerOuterZ - corner.lower.inner[0]);
  const xs = corner.legs.map(lx => lx + (corner.lower.outerX - lx) * k), plane = corner.coilover.plane;
  const between = plane >= Math.min(...xs) && plane <= Math.max(...xs);
  const nearest = xs.reduce((a, b) => (Math.abs(b - plane) < Math.abs(a - plane) ? b : a));
  return {xs, between, nearest, bracket: between ? 0 : Math.abs(nearest - plane), kind: between ? 'çapraz boru' : 'braket'};
}

export function buildSuspension2000(T, layout = layout2000) {
  const mat = (color, metalness = .3, roughness = .45) => new T.MeshStandardMaterial({color, metalness, roughness});
  const arm = mat(0x56606a, .58), machined = mat(0xbec7ce, .64, .3), damper = mat(0x2b3238, .4, .5), spring = mat(0xcbb98b, .5, .4), bracket = mat(0xe9a85b, .45, .4);
  const unitCyl = new T.CylinderGeometry(1, 1, 1, 18), ball = new T.SphereGeometry(1, 12, 8);
  const helix = []; for (let i = 0; i <= 160; i++) { const t = i / 160, a = t * 9 * 2 * Math.PI; helix.push(new T.Vector3(Math.cos(a), t, Math.sin(a))); }
  const springGeo = new T.TubeGeometry(new T.CatmullRomCurve3(helix), 160, .09, 6, false);
  const group = new T.Group(); group.name = 'Suspension2000';
  const up = new T.Vector3(0, 1, 0);
  const rod = (r, material) => { const m = new T.Mesh(unitCyl, material); m.userData.r = r; group.add(m); return m; };
  const joint = (r, material = arm) => { const m = new T.Mesh(ball, material); m.scale.setScalar(r); group.add(m); return m; };
  function place(m, a, b) {
    const v = new T.Vector3(...a), w = new T.Vector3(...b), d = w.clone().sub(v), len = Math.max(d.length(), 1e-6);
    m.position.copy(v.add(w).multiplyScalar(.5)); m.quaternion.setFromUnitVectors(up, d.normalize()); m.scale.set(m.userData.r, len, m.userData.r);
  }
  const corners = [];
  for (const key of ['front', 'rear']) for (const s of [-1, 1]) {
    const c = layout.corners[key], wc = c.wheelCenter;
    corners.push({key, s, c, solve: cornerSolver(c, wc[2], wc[1]),
      P: ([z, y], px) => toGlb([px, y, s * z]),
      m: {lowLegs: c.legs.map(() => rod(.011, arm)), upLegs: c.upperLegs.map(() => rod(.011, arm)), upright: rod(.02, machined), spindle: rod(.018, machined),
          damperBody: rod(layout.coilover.damperD / 2000, damper), shaft: rod(.008, machined), spring: (() => { const m = new T.Mesh(springGeo, spring); group.add(m); return m; })(),
          bracket: rod(.008, bracket), pivots: [...c.legs, ...c.upperLegs].map(() => joint(.015)), ballLow: joint(.017), ballUp: joint(.017), mountLow: joint(.014), mountTop: joint(.014)}});
  }
  const springR = layout.coilover.springD / 2000;
  function setTravel(travel = 0) {
    const out = {};
    for (const k of corners) {
      const {c, P, m, s} = k, p = k.solve(travel), plane = c.coilover.plane, wc = c.wheelCenter;
      c.legs.forEach((lx, i) => { place(m.lowLegs[i], P(c.lower.inner, lx), P(p.lower, c.lower.outerX)); m.pivots[i].position.set(...P(c.lower.inner, lx)); });
      c.upperLegs.forEach((lx, i) => { place(m.upLegs[i], P(c.upper.inner, lx), P(p.upper, c.upper.outerX)); m.pivots[i + c.legs.length].position.set(...P(c.upper.inner, lx)); });
      place(m.upright, P(p.lower, c.lower.outerX), P(p.upper, c.upper.outerX));
      place(m.spindle, P([(p.lower[0] + p.upper[0]) / 2, p.wheel[1]], wc[0]), P(p.wheel, wc[0]));
      m.ballLow.position.set(...P(p.lower, c.lower.outerX)); m.ballUp.position.set(...P(p.upper, c.upper.outerX));
      // Coilover: alt ucu kendi düzleminde (plane_x), üst ucu coilover.upper (x = topX)
      const a = P(p.mount, plane), b = P(c.coilover.top, c.coilover.topX), A = new T.Vector3(...a), B = new T.Vector3(...b), axis = B.clone().sub(A), len = axis.length();
      place(m.damperBody, B.clone().addScaledVector(axis, -.58).toArray(), b);
      place(m.shaft, a, B.clone().addScaledVector(axis, -.5).toArray());
      m.spring.position.copy(A.clone().addScaledVector(axis, .12)); m.spring.quaternion.setFromUnitVectors(up, axis.clone().normalize()); m.spring.scale.set(springR, len * .8, springR);
      m.mountLow.position.copy(A); m.mountTop.position.copy(B);
      const legs = mountLegs(c, p.lower[0], p.mount[0]);
      if (legs.between) place(m.bracket, P(p.mount, Math.min(...legs.xs)), P(p.mount, Math.max(...legs.xs)));   // bacaklar arası çapraz boru
      else place(m.bracket, a, P(p.mount, legs.nearest));                                                     // en yakın bacağa braket
      if (s === 1) out[k.key] = {camberDeg: p.camberDeg, coilover: p.coilover, wheelDz: p.wheel[0] - wc[2], wheelDy: p.wheel[1] - wc[1],
        mount: p.mount, wheel: p.wheel, lower: p.lower, upper: p.upper, bracket: legs.bracket, mountKind: legs.kind};
    }
    return out;
  }
  const rest = setTravel(0);
  return {group, setTravel, rest};
}
