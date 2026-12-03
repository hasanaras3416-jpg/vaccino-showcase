// Gerçek hat güzergâhları (araclar/site_hatlar.py → assets/vehicle/hatlar.json): fren hatlarının merkez çizgileri (CAD ile aynı)
// ve elektrik demeti ön tasarımı. Fren akış noktaları bu eğrileri izler; elektrik hatları sahnede ayrı bir grupta çizilir.
export const FREN_RENK = {on: 0x55bfff, arka: 0xe18a5b, motorlu: 0xa78bfa};
export const ELEKTRIK_RENK = {'48v': 0xe18a5b, '12v': 0xcbb98b, veri: 0x5aa9e6, acil: 0xe5484d};

function yol(T, noktalar) {
  const c = new T.CurvePath();
  for (let i = 0; i < noktalar.length - 1; i++) c.add(new T.LineCurve3(new T.Vector3(...noktalar[i]), new T.Vector3(...noktalar[i + 1])));
  return c;
}

export async function createFlowLines(T, {url}) {
  const veri = await (await fetch(url)).json();
  const fren = veri.fren.map(h => ({curve: yol(T, h.noktalar), color: FREN_RENK[h.devre] ?? FREN_RENK.arka, ad: h.ad}));
  const grup = new T.Group(); grup.name = 'elektrik-demeti'; grup.visible = false;
  const elektrik = [];
  for (const h of veri.elektrik) {
    const curve = yol(T, h.noktalar), color = ELEKTRIK_RENK[h.tur] ?? 0xffffff;
    const r = h.tur === '48v' ? .0055 : h.tur === 'veri' ? .003 : .004;
    const mat = new T.MeshStandardMaterial({color, emissive: color, emissiveIntensity: .35, roughness: .5, metalness: .1});
    const parcalar = [];
    for (let i = 0; i < h.noktalar.length - 1; i++) {   // köşeli güzergâh: her doğru parça ayrı tüp
      const a = new T.Vector3(...h.noktalar[i]), b = new T.Vector3(...h.noktalar[i + 1]), L = a.distanceTo(b);
      if (L < 1e-4) continue;
      const m = new T.Mesh(new T.CylinderGeometry(r, r, L, 10), mat);
      m.position.copy(a).add(b).multiplyScalar(.5); m.quaternion.setFromUnitVectors(new T.Vector3(0, 1, 0), b.clone().sub(a).normalize());
      grup.add(m); parcalar.push(m);
    }
    elektrik.push({curve, color, tur: h.tur, ad: h.islev});
  }
  for (const [ad, p] of Object.entries(veri.bilesen)) {   // bileşen düğümleri
    const m = new T.Mesh(new T.SphereGeometry(.012, 16, 12), new T.MeshStandardMaterial({color: 0xf5f2ed, emissive: 0xcbb98b, emissiveIntensity: .4}));
    m.position.set(...p); m.name = ad; grup.add(m);
  }
  return {fren, elektrik, grup};
}
