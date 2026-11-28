/* Dört-çubuk çözücü (önden görünüş, z–y). suspension-1900.js'teki cornerSolver ile birebir aynı kod; eski dosyalar
   sahnede yüklenmediği için buraya taşındı. Python karşılığı tools/suspension/susp_calc.py (at_dy); uyum testi:
   tools/suspension/check-kinematics.mjs (npm run check:kinematics). Koordinatlar STEP mm; sahneye toGlb ile. */
export const toGlb = ([x, y, z]) => [(x - 1400) / 1000, (y + 135) / 1000, z / 1000];
const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);

/* Bir köşe için çözücü. Dönüş: {wheel:[z,y], camberDeg, coilover, lower:[z,y], upper:[z,y], mount:[z,y]} */
export function cornerSolver(corner, wheelZ, wheelY) {
  const Li = corner.lower.inner, Lo = corner.lower.outer, Ui = corner.upper.inner, Uo = corner.upper.outer, top = corner.coilover.top;
  const lL = dist(Li, Lo), lU = dist(Ui, Uo), lUp = dist(Lo, Uo), at = corner.coilover.lowerAt;
  const up0 = Math.atan2(Uo[1] - Lo[1], Uo[0] - Lo[0]);
  const ux0 = (Uo[0] - Lo[0]) / lUp, uy0 = (Uo[1] - Lo[1]) / lUp;
  const wl = [(wheelZ - Lo[0]) * ux0 + (wheelY - Lo[1]) * uy0, -(wheelZ - Lo[0]) * uy0 + (wheelY - Lo[1]) * ux0];   // teker merkezi dikme ekseninde
  const phi0 = Math.atan2(Lo[1] - Li[1], Lo[0] - Li[0]);
  function pose(phi) {
    const L = [Li[0] + lL * Math.cos(phi), Li[1] + lL * Math.sin(phi)];
    const d = dist(L, Ui), a = (lU * lU - lUp * lUp + d * d) / (2 * d), h = Math.sqrt(Math.max(0, lU * lU - a * a));
    const ex = [(L[0] - Ui[0]) / d, (L[1] - Ui[1]) / d], P = [Ui[0] + a * ex[0], Ui[1] + a * ex[1]];
    const c1 = [P[0] + h * ex[1], P[1] - h * ex[0]], c2 = [P[0] - h * ex[1], P[1] + h * ex[0]];
    const U = dist(c1, Uo) < dist(c2, Uo) ? c1 : c2;
    const ux = (U[0] - L[0]) / lUp, uy = (U[1] - L[1]) / lUp;
    const wheel = [L[0] + wl[0] * ux - wl[1] * uy, L[1] + wl[0] * uy + wl[1] * ux];
    const mount = [Li[0] + at * (L[0] - Li[0]), Li[1] + at * (L[1] - Li[1])];
    // Dikme açısı artınca üst uç içeri yatar → negatif kamber
    const camberDeg = -(Math.atan2(U[1] - L[1], U[0] - L[0]) - up0) * 180 / Math.PI;
    return {wheel, camberDeg, coilover: dist(mount, top), lower: L, upper: U, mount};
  }
  return travel => {
    let lo = phi0 - .5, hi = phi0 + .5;
    for (let i = 0; i < 60; i++) { const mid = (lo + hi) / 2; if (pose(mid).wheel[1] - wheelY < travel) lo = mid; else hi = mid; }
    return pose((lo + hi) / 2);
  };
}

