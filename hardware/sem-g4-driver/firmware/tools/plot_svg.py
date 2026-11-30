#!/usr/bin/env python3
"""Dependency-free SVG plot of the SIL drive cycle (build/drive_cycle.csv -> docs/drive_cycle.svg)."""
import csv
import os
import sys

src, dst = sys.argv[1], sys.argv[2]
rows = list(csv.DictReader(open(src)))
t = [float(r["t_s"]) for r in rows]
panels = [
    ("Hız (km/h)", [("speed_kmh", "#2563eb", "hız")]),
    ("Akım (A)", [("iq_ref_A", "#f59e0b", "Iq referans"), ("iq_A", "#dc2626", "Iq ölçülen"),
                  ("ibus_A", "#16a34a", "batarya")]),
    ("Bara gerilimi (V)", [("vbus_V", "#7c3aed", "Vbus")]),
    ("MOSFET sıcaklığı (°C)", [("t_fet_C", "#ea580c", "Tfet")]),
]
W, PH, ML, MR, MT, GAP = 960, 150, 70, 20, 40, 30
H = MT + len(panels) * (PH + GAP) + 30
out = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" '
       'font-family="Arial, sans-serif" font-size="12">' % (W, H, W, H),
       '<rect width="100%" height="100%" fill="#ffffff"/>',
       '<text x="%d" y="22" font-size="15" font-weight="bold" fill="#111827">SEM-G4 SIL: pulse-and-glide, '
       '2 km (firmware + motor/araç modeli)</text>' % ML]
tmin, tmax = min(t), max(t)
for i, (title, series) in enumerate(panels):
    y0 = MT + i * (PH + GAP)
    vals = [float(r[k]) for k, _, _ in series for r in rows]
    lo, hi = min(vals), max(vals)
    if hi - lo < 1e-6:
        hi = lo + 1
    pad = (hi - lo) * 0.08
    lo, hi = lo - pad, hi + pad
    sx = lambda x: ML + (x - tmin) / (tmax - tmin) * (W - ML - MR)
    sy = lambda v: y0 + PH - (v - lo) / (hi - lo) * PH
    out.append('<rect x="%d" y="%d" width="%d" height="%d" fill="none" stroke="#d1d5db"/>' % (ML, y0, W - ML - MR, PH))
    out.append('<text x="%d" y="%d" fill="#374151" font-weight="bold">%s</text>' % (ML, y0 - 6, title))
    for k in range(5):
        v = lo + (hi - lo) * k / 4
        out.append('<text x="%d" y="%.1f" text-anchor="end" fill="#6b7280">%.1f</text>' % (ML - 6, sy(v) + 4, v))
        out.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="#f3f4f6"/>' % (ML, W - MR, sy(v), sy(v)))
    step = max(1, len(rows) // 1500)
    for j, (key, color, label) in enumerate(series):
        pts = " ".join("%.1f,%.1f" % (sx(t[n]), sy(float(rows[n][key]))) for n in range(0, len(rows), step))
        out.append('<polyline fill="none" stroke="%s" stroke-width="1.3" points="%s"/>' % (color, pts))
        out.append('<text x="%d" y="%d" fill="%s">%s</text>' % (W - MR - 110 * (len(series) - j), y0 - 6, color, label))
for k in range(7):
    x = tmin + (tmax - tmin) * k / 6
    out.append('<text x="%.1f" y="%d" text-anchor="middle" fill="#6b7280">%.0f s</text>' % (
        ML + (x - tmin) / (tmax - tmin) * (W - ML - MR), H - 10, x))
out.append("</svg>")
os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
open(dst, "w").write("\n".join(out))
print("plot ->", dst)
