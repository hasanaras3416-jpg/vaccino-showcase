"""Referans eğrisi: susp_calc.py'nin (mekanik ekip, DEĞİŞTİRİLMEZ) kendi fonksiyonlarıyla tekerlek hareketi
-25 / -12.5 / 0 / +12.5 / +25 mm'de kamber ve coilover boyunu yazar. susp_results.json'da -25 mm kamberi
olmadığı için JS dört-çubuk çözücüsü testi (tools/suspension/check-kinematics.mjs) bunu kullanır.
Kullanım (platform/data içinden):  python ../../tools/suspension/export_curve.py hardpoints.json
Çıktı: susp_curve.json (çalışma dizinine)."""
import sys, os, json, hashlib, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import susp_calc as S

def main(path):
    raw = open(path, 'rb').read(); J = json.loads(raw); V = J['vehicle']
    S.R_T = V['tyre_R']
    out = {'input_sha1': hashlib.sha1(raw).hexdigest()[:12], 'source': 'susp_calc.py (axle_2d, at_dy)', 'axles': {}}
    for name in ('front', 'rear'):
        ax = J[name]; PL, PU, BL0, BU0, WC0 = S.axle_2d(ax, [])
        f = ax['coilover']['lower']['fraction']; T = np.array(S._yz(ax['coilover']['upper'])); PLn = np.array(PL)
        rows = []
        for dy in (-25, -12.5, 0, 12.5, 25):
            r = S.at_dy(PL, PU, BL0, BU0, WC0, dy)
            if dy == 0: r = (np.array(BL0), np.array(BU0), np.array(WC0), 0.0)
            BL, BU, WC, th = r
            rows.append({'travel_mm': dy, 'camber_deg': round(-math.degrees(th), 4),
                         'coilover_mm': round(float(np.linalg.norm(PLn + f * (BL - PLn) - T)), 3)})
        out['axles'][name] = rows
    json.dump(out, open('susp_curve.json', 'w', newline='\n'), indent=1, ensure_ascii=False)
    print(json.dumps(out, indent=1, ensure_ascii=False))

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else 'hardpoints.json')
