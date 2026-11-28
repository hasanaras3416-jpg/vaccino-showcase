#!/usr/bin/env node
/*
 * Kinematik uyum testi: Araç sayfasındaki kaydırıcının JS dört-çubuk çözücüsü (platform/src/kinematics.js, girdi
 * platform/src/hardpoints.js → hardpoints.json) ile mekanik ekibin Python hesabı (tools/suspension/susp_calc.py)
 * aynı sonucu vermeli. Referans: susp_results.json (MR, coilover boyu, +25 kamber) ve susp_curve.json
 * (export_curve.py: susp_calc.py fonksiyonlarıyla −25…+25 mm kamber / coilover boyu).
 * Şart: ±25 mm'de |Δkamber| ≤ 0,05°, |Δcoilover boyu| ≤ 0,5 mm. Aşarsa çıkış kodu 1.
 * Kullanım: npm run check:kinematics
 */
import {readFileSync} from 'node:fs';
import {fileURLToPath, pathToFileURL} from 'node:url';
import {dirname, join} from 'node:path';

const root = join(dirname(fileURLToPath(import.meta.url)), '..', '..');
const {layout2000: L, suspResults: R} = await import(pathToFileURL(join(root, 'platform/src/hardpoints.js')).href);
const {cornerSolver} = await import(pathToFileURL(join(root, 'platform/src/kinematics.js')).href);
const curve = JSON.parse(readFileSync(join(root, 'platform/data/susp_curve.json'), 'utf8'));
const TOL_CAMBER = 0.05, TOL_LEN = 0.5;
const problems = [], rows = [];
const check = (where, js, py, tol, unit) => {
  const d = Math.abs(js - py); rows.push(`${where}: JS ${js.toFixed(3)} · Python ${py.toFixed(3)} · fark ${d.toFixed(3)} ${unit}`);
  if (!(d <= tol)) problems.push(`${where}: fark ${d.toFixed(3)} ${unit} > ${tol} ${unit} (JS ${js.toFixed(3)}, Python ${py.toFixed(3)})`);
};
for (const key of ['front', 'rear']) {
  const c = L.corners[key], solve = cornerSolver(c, c.wheelCenter[2], c.wheelCenter[1]), res = R.axles[key];
  const rest = solve(0), ad = key === 'front' ? 'Ön' : 'Arka';
  // 1) susp_curve.json: tüm noktalar (±25, ±12.5, 0)
  for (const p of curve.axles[key]) {
    const s = solve(p.travel_mm);
    check(`${ad} ${p.travel_mm > 0 ? '+' : ''}${p.travel_mm} mm kamber`, s.camberDeg, p.camber_deg, TOL_CAMBER, '°');
    check(`${ad} ${p.travel_mm > 0 ? '+' : ''}${p.travel_mm} mm coilover`, s.coilover, p.coilover_mm, TOL_LEN, 'mm');
  }
  // 2) susp_results.json: statik boy, +25 kamber kazancı, MR'den türetilen ±25 boyları (yuvarlama payı ≤ 0,05 mm)
  check(`${ad} statik coilover (results)`, rest.coilover, res.coilover_len_mm, TOL_LEN, 'mm');
  check(`${ad} +25 mm kamber (results)`, solve(25).camberDeg - rest.camberDeg, res.camber_gain_deg_per_25, TOL_CAMBER, '°');
  check(`${ad} +25 mm coilover (results MR_bump)`, solve(25).coilover, res.coilover_len_mm - 25 * res.MR_bump, TOL_LEN, 'mm');
  check(`${ad} −25 mm coilover (results MR_droop)`, solve(-25).coilover, res.coilover_len_mm + 25 * res.MR_droop, TOL_LEN, 'mm');
}
if (curve.input_sha1 !== R.input_sha1) problems.push(`susp_curve.json input_sha1 (${curve.input_sha1}) ≠ susp_results.json (${R.input_sha1})`);
if (process.argv.includes('-v')) for (const line of rows) console.log('  ' + line);
if (problems.length) {
  console.error(`Kinematik uyum: ${problems.length} hata (JS çözücü ↔ susp_calc.py)`);
  for (const line of problems) console.error(`  - ${line}`);
  process.exit(1);
}
console.log(`Kinematik uyum: JS ↔ Python ${rows.length} karşılaştırma, kamber ≤ ${TOL_CAMBER}°, boy ≤ ${TOL_LEN} mm.`);
