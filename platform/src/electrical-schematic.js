// Elektrik akış şeması (2B, SVG): akünün + ucundan sigorta, kontaktör ve joulemetre üzerinden motor sürücüsüne ve 48→12 V
// dönüştürücüye; oradan bilgisayar, sensörler, kontrol kartları ve aktüatörlere. Akış kesikli çizgi animasyonuyla gösterilir.
// Kaynak: Vaccino Cilt 2 mimari v1 (araclar/rapor_cilt2.py). Hareket azaltma tercihinde animasyon durur.
const NS = 'http://www.w3.org/2000/svg';
const D = [   // [id, etiket, alt etiket, x, y, tür]
  ['bms', 'BMS', 'paket içinde', 95, 130, 'enerji'],
  ['aku', 'Akü 15s3p LFP', '48 V · 864 Wh', 95, 250, 'enerji'],
  ['korna', 'Korna', 'doğrudan aküden', 95, 370, 'yardimci'],
  ['f1', 'Ana sigorta F1', '40 A · + kutba ≤ 300 mm', 265, 250, 'koruma'],
  ['k1', 'Kontaktör K1', 'NO · mantıksız bobin', 435, 250, 'koruma'],
  ['acil', 'Acil durdurma zinciri', 'iç · dış · ana anahtar', 435, 120, 'acil'],
  ['joule', 'Joulemetre', 'bütün enerji ölçülür', 605, 250, 'koruma'],
  ['sem', 'SEM-G4 sürücü', 'FOC · STM32G474', 800, 140, 'guc'],
  ['motor', 'Diferansiyelli motor', '48 V · 1 kW', 985, 140, 'guc'],
  ['dcdc', 'DC-DC 48→12 V', '≥ 200 W', 800, 330, 'yardimci'],
  ['sensor', 'LiDAR + ZED 2i', 'Hesai JT128 · stereo', 985, 265, 'bilgisayar'],
  ['jetson', 'Jetson AGX Orin', 'otonom bilgisayar (ICS)', 985, 390, 'bilgisayar'],
  ['k1kart', 'Araç kartı #1', 'STM32F103 · gaz', 800, 520, 'kart'],
  ['nextion', 'Nextion 7"', 'sürücü ekranı', 800, 620, 'kart'],
  ['k2kart', 'Fren kartı #2', 'STM32F103', 435, 480, 'kart'],
  ['fmotor', 'Fren motoru', 'MC2 vidalı mil', 265, 480, 'aktuator'],
  ['k3kart', 'Direksiyon kartı #3', 'STM32F103', 435, 600, 'kart'],
  ['step', 'Step motor', '+ kavrama', 265, 600, 'aktuator'],
];
const E = [   // [kaynak, hedef, tür, etiket, güzergâh]  güzergâh: {via: x} dikey hat x'te; {vh: true} önce dikey sonra yatay
  ['aku', 'bms', 'p48', ''], ['aku', 'f1', 'p48', ''], ['f1', 'k1', 'p48', ''], ['k1', 'joule', 'p48', ''],
  ['joule', 'sem', 'p48', '4 mm²'], ['sem', 'motor', 'p48', ''], ['joule', 'dcdc', 'p48', '1 mm²'], ['aku', 'korna', 'p12', ''],
  ['acil', 'k1', 'acil', 'bobin'],
  ['dcdc', 'sensor', 'p12', '12 V'], ['dcdc', 'jetson', 'p12', ''], ['dcdc', 'k1kart', 'p12', '12 V'],
  ['dcdc', 'k2kart', 'p12', '12 V', {via: 655}], ['dcdc', 'k3kart', 'p12', '', {via: 655}],
  ['k1kart', 'nextion', 'veri', 'UART'], ['k2kart', 'fmotor', 'p12', ''], ['k3kart', 'step', 'p12', ''],
  ['sensor', 'jetson', 'veri', 'Ethernet · USB'], ['jetson', 'k1kart', 'veri', 'CAN', {vh: true}], ['k1kart', 'sem', 'veri', 'UART', {via: 716}],
  ['k1kart', 'k2kart', 'veri', 'CAN', {via: 590}], ['k2kart', 'k3kart', 'veri', 'CAN'],
];
const LEJANT = [['p48', '48 V güç'], ['p12', '12 V yardımcı'], ['veri', 'Veri (CAN · UART · Ethernet)'], ['acil', 'Acil durdurma']];
const W = 150, H = 50;

function el(tag, attrs = {}, parent) {
  const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs)) e.setAttribute(k, v);
  if (parent) parent.append(e);
  return e;
}

export function electricalSchematic() {
  const wrap = document.createElement('figure');
  wrap.className = 'elec-schematic';
  const svg = el('svg', {viewBox: '0 0 1080 660', role: 'img', 'aria-labelledby': 'elec-schematic-title'});
  el('title', {id: 'elec-schematic-title'}, svg).textContent = 'Vaccino elektrik akış şeması: akü, koruma, motor sürücüsü, dönüştürücü, bilgisayar, kartlar ve aktüatörler';
  const pos = Object.fromEntries(D.map(([id, , , x, y]) => [id, {x, y}]));
  const kenarlar = el('g', {class: 'es-edges'}, svg);
  for (const [a, b, tur, etiket, g = {}] of E) {
    const p = pos[a], q = pos[b];
    let d, lx, ly;
    if (g.via !== undefined) {                     // yatay → via'da dikey → yatay
      const sx = p.x + (g.via < p.x ? -W / 2 : W / 2), ex = q.x + (g.via < q.x ? -W / 2 : W / 2);
      d = `M${sx},${p.y} L${g.via},${p.y} L${g.via},${q.y} L${ex},${q.y}`; lx = g.via + 5; ly = (p.y + q.y) / 2;
    } else if (g.vh) {                             // dikey → yatay
      const sy = p.y + (q.y > p.y ? H / 2 : -H / 2), ex = q.x + (q.x > p.x ? -W / 2 : W / 2);
      d = `M${p.x},${sy} L${p.x},${q.y} L${ex},${q.y}`; lx = p.x + 5; ly = (sy + q.y) / 2;
    } else if (q.x === p.x) {
      const sy = p.y + (q.y > p.y ? H / 2 : -H / 2), ey = q.y + (q.y > p.y ? -H / 2 : H / 2);
      d = `M${p.x},${sy} L${q.x},${ey}`; lx = p.x + 5; ly = (sy + ey) / 2 + 4;
    } else {
      const sx = p.x + (q.x > p.x ? W / 2 : -W / 2), ex = q.x + (q.x > p.x ? -W / 2 : W / 2), mx = (sx + ex) / 2;
      d = `M${sx},${p.y} L${mx},${p.y} L${mx},${q.y} L${ex},${q.y}`; lx = mx + 5; ly = q.y === p.y ? p.y - 6 : (p.y + q.y) / 2;
    }
    el('path', {d, class: `es-base es-${tur}`}, kenarlar);
    el('path', {d, class: `es-flow es-${tur}`}, kenarlar);
    if (etiket) { const t = el('text', {x: lx, y: ly, class: 'es-label'}, kenarlar); t.textContent = etiket; }
  }
  const dugumler = el('g', {class: 'es-nodes'}, svg);
  for (const [id, ad, alt, x, y, tur] of D) {
    const g = el('g', {class: `es-node es-n-${tur}`, transform: `translate(${x - W / 2},${y - H / 2})`}, dugumler);
    el('rect', {width: W, height: H, rx: 8}, g);
    const t1 = el('text', {x: 12, y: 21, class: 'es-name'}, g); t1.textContent = ad;
    const t2 = el('text', {x: 12, y: 38, class: 'es-sub'}, g); t2.textContent = alt;
  }
  const legend = document.createElement('figcaption');
  legend.className = 'es-legend';
  for (const [tur, ad] of LEJANT) {
    const s = document.createElement('span'); s.className = `es-key es-k-${tur}`; s.textContent = ad; legend.append(s);
  }
  const not = document.createElement('p'); not.className = 'es-note';
  not.textContent = 'Acil durdurma K1 kontaktörünü açınca tahrik bataryası bütün araç elektriğinden ayrılır (Madde 37e); yalnız korna aküden beslenebilir. Ürün seçimleri ve kablo boyları Cilt 2 ön tasarımıdır.';
  wrap.append(svg, legend, not);
  return wrap;
}
