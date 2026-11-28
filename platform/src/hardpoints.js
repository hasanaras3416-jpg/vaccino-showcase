/* Süspansiyon TEK KAYNAĞI. Konumlar platform/data/hardpoints.json'dan (mekanik ekip, değiştirilmez), hesap sonuçları
   platform/data/susp_results.json'dan (tools/suspension/susp_calc.py çıktısı) okunur. Bu dosyada süspansiyon ölçüsü
   yazılmaz; yalnız JSON → sahne biçimi dönüşümü yapılır. Sağ taraf +z, sol taraf ayna (z işareti ters).
   ADAY – doğrulanmadı: CAD/FEM ile doğrulanmadı. Eksenler STEP mm: X boyuna (0 burun), Y düşey (zemin boru y=0), Z yanal. */
import hardpoints from '../data/hardpoints.json' with {type: 'json'};
import suspResults from '../data/susp_results.json' with {type: 'json'};
export {hardpoints, suspResults};

const V = hardpoints.vehicle;
const yz = p => [p[2], p[1]];                                    // 3B (x,y,z) → önden görünüş (z,y)
const mid = (a, b) => a.map((v, i) => (v + b[i]) / 2);

/* Köşe (önden görünüş): A-kol iç pivotu = ön/arka pivot ortası (susp_calc.py axle_2d ile aynı). legs = pivot x'leri. */
function corner(key) {
  const ax = hardpoints[key], lo = ax.lower_arm, up = ax.upper_arm, cv = ax.coilover;
  return {
    legs: [lo.pivot_fore[0], lo.pivot_aft[0]], upperLegs: [up.pivot_fore[0], up.pivot_aft[0]],
    lower: {inner: yz(mid(lo.pivot_fore, lo.pivot_aft)), outer: yz(lo.outer), outerX: lo.outer[0]},
    upper: {inner: yz(mid(up.pivot_fore, up.pivot_aft)), outer: yz(up.outer), outerX: up.outer[0]},
    coilover: {lowerAt: cv.lower.fraction, top: yz(cv.upper), topX: cv.upper[0], plane: cv.lower.plane_x, strokeMin: cv.stroke_min},
    wheelCenter: ax.wheel_center
  };
}
/* frame_tubes: dosyada yalnız +z yarısı var → sağ (+z) ve sol (−z ayna) */
const mirror = p => [p[0], p[1], -p[2]];
const frameTubes = hardpoints.frame_tubes.flatMap(t => [
  {ad: `${t.name} (sağ)`, name: t.name, a: t.from, b: t.to, s: 1, kind: /dikme/.test(t.name) ? 'dikme' : /bag/.test(t.name) ? 'boyuna' : 'boru', note: t.note},
  {ad: `${t.name} (sol)`, name: t.name, a: mirror(t.from), b: mirror(t.to), s: -1, kind: /dikme/.test(t.name) ? 'dikme' : /bag/.test(t.name) ? 'boyuna' : 'boru', note: t.note}
]);

/* hardpoints.json'da OLMAYAN görsel/yerleşim sabitleri. Süspansiyon kinematiğine girmez; bilgi kartında listelenir. */
export const visualConstants = Object.freeze({
  damperD: 36, springD: 60,                              // coilover görsel çapları (önceki mekanik metin)
  rackHalf: 220, rackR: 20,                              // kremayer yarı boyu (temsili; rot kolu z'si dosyada yok)
  lowRails: {y: 15, z: 275, x: [2300, 2800]},            // arka alçak raylar (r2 adayı; arka dikmeler bunun üstünden kalkar)
  tailCutX: 2140,                                        // kuyruk köşegeni kalan parçası düğümde biter (mekanik metin 3, ekip seçimi)
  wheelClearanceMin: 25,                                 // hedef: dinamik ≥ 25 mm (mekanik metin 3)
  steeringRuleAheadOfPost: 40,                           // rot kolu dikme ekseninin ≥ 40 mm önünde (önceki mekanik yanıt)
  battery: {x: [2600, 2820]}, luggage: {size: [500, 400, 200]}, driverX: 1500
});

export const layout2000 = Object.freeze({
  status: 'ADAY – doğrulanmadı', version: hardpoints.version, date: hardpoints.date,
  axles: {front: V.x_front, rear: V.x_rear}, wheelbase: V.wheelbase,
  track: {front: V.track_front, rear: V.track_rear}, wheelY: V.wheel_center_y, wheelR: V.tyre_R, wheelW: V.tyre_W, groundY: V.ground_y,
  corners: {front: corner('front'), rear: corner('rear')},
  travel: Math.max(V.wheel_travel.bump, V.wheel_travel.droop),   // kaydırıcı ±; test ±25
  bumpStop: V.wheel_travel.bump, droop: -V.wheel_travel.droop,
  frameTubes, tieRod: hardpoints.front.tie_rod,
  steering: suspResults.steering, turning: V.turning,
  coilover: {damperD: visualConstants.damperD, springD: visualConstants.springD},
  frame: {tailCutX: visualConstants.tailCutX, lowRails: visualConstants.lowRails},
  battery: visualConstants.battery, luggage: visualConstants.luggage, driverX: visualConstants.driverX,
  wheelClearanceMin: visualConstants.wheelClearanceMin
});
