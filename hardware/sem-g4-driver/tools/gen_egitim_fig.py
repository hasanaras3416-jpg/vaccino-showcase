"""Figures for the SEM-G4 study guide (docs/egitim/SEM-G4_Ders_Kitabi.md).

  python3 tools/gen_egitim_fig.py        -> docs/egitim/img/*.png

Waveforms and plots are computed from the design values in this repository (design.py,
mc_config.h, REV031_ANALIZ.md).  Circuit drawings are simplified teaching diagrams, not the
schematic.  Board views are drawn on top of docs/pcb_routed.png from the real footprint positions.
"""
import math
import os
import sys

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle, Polygon, FancyBboxPatch, Arc

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "docs", "egitim", "img")
os.makedirs(OUT, exist_ok=True)

G, Y, R_, B, K, GR = "#0b3d2e", "#c99a06", "#c0392b", "#2c6fbb", "#1d2328", "#8a949b"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.grid": True, "grid.alpha": 0.3,
                     "axes.spines.top": False, "axes.spines.right": False})


def save(fig, name):
    fig.savefig(os.path.join(OUT, name), dpi=170, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("img", name)


# --------------------------------------------------------------------------- drawing helpers
class Sch:
    """Tiny schematic drawer: components are drawn along a segment (x1,y1)-(x2,y2)."""

    def __init__(self, w, h, scale=0.9):
        self.fig, self.ax = plt.subplots(figsize=(w * scale, h * scale))
        self.ax.set_xlim(0, w)
        self.ax.set_ylim(0, h)
        self.ax.set_aspect("equal")
        self.ax.axis("off")

    def w(self, *pts, c=K, lw=1.4):
        xs, ys = zip(*pts)
        self.ax.plot(xs, ys, color=c, lw=lw, solid_capstyle="round")

    def dot(self, x, y, c=K):
        self.ax.add_patch(Circle((x, y), 0.07, color=c, zorder=5))

    def t(self, x, y, s, size=8, c=K, ha="center", va="center", bold=False, rot=0):
        self.ax.text(x, y, s, fontsize=size, color=c, ha=ha, va=va, rotation=rot,
                     fontweight="bold" if bold else "normal", zorder=6)

    def _frame(self, x1, y1, x2, y2, body):
        d = np.array([x2 - x1, y2 - y1], float)
        L = np.hypot(*d)
        u = d / L
        n = np.array([-u[1], u[0]])
        m = np.array([(x1 + x2) / 2, (y1 + y2) / 2])
        a, b = m - u * body / 2, m + u * body / 2
        self.w((x1, y1), tuple(a))
        self.w(tuple(b), (x2, y2))
        return m, u, n, a, b

    def res(self, x1, y1, x2, y2, label="", side=1, body=0.9, c=K):
        m, u, n, a, b = self._frame(x1, y1, x2, y2, body)
        pts = [a]
        for k in range(1, 7):
            pts.append(a + u * body * k / 7 + n * 0.16 * (1 if k % 2 else -1))
        pts.append(b)
        self.w(*[tuple(p) for p in pts], c=c)
        if label:
            p = m + n * 0.42 * side
            self.t(p[0], p[1], label, ha="center")

    def cap(self, x1, y1, x2, y2, label="", side=1, pol=False):
        m, u, n, a, b = self._frame(x1, y1, x2, y2, 0.16)
        for e in (a, b):
            self.w(tuple(e + n * 0.32), tuple(e - n * 0.32), lw=2)
        if pol:
            p = a - u * 0.15 + n * 0.32
            self.t(p[0], p[1], "+", size=7)
        if label:
            p = m + n * 0.75 * side
            self.t(p[0], p[1], label)

    def diode(self, x1, y1, x2, y2, label="", side=1, c=K):
        """anode at (x1,y1), cathode at (x2,y2)"""
        m, u, n, a, b = self._frame(x1, y1, x2, y2, 0.45)
        self.ax.add_patch(Polygon([a + n * 0.22, a - n * 0.22, b], closed=True, fc=c, ec=c))
        self.w(tuple(b + n * 0.22), tuple(b - n * 0.22), c=c, lw=2)
        if label:
            p = m + n * 0.5 * side
            self.t(p[0], p[1], label)

    def ind(self, x1, y1, x2, y2, label="", side=1):
        m, u, n, a, b = self._frame(x1, y1, x2, y2, 1.0)
        for k in range(4):
            c0 = a + u * (0.125 + 0.25 * k)
            ang = math.degrees(math.atan2(u[1], u[0]))
            self.ax.add_patch(Arc(tuple(c0), 0.25, 0.32, angle=ang, theta1=0, theta2=180, color=K, lw=1.4))
        if label:
            p = m + n * 0.45 * side
            self.t(p[0], p[1], label)

    def nmos(self, x, y, label="", diode=True):
        """drain at (x, y+0.8), source at (x, y-0.8), gate at (x-0.8, y)"""
        self.w((x, y + 0.8), (x, y + 0.4), (x - 0.25, y + 0.4))
        self.w((x, y - 0.8), (x, y - 0.4), (x - 0.25, y - 0.4))
        self.w((x - 0.25, y + 0.55), (x - 0.25, y - 0.55), lw=2.2)
        self.w((x - 0.4, y + 0.4), (x - 0.4, y - 0.4), lw=1.6)
        self.w((x - 0.8, y), (x - 0.4, y))
        self.ax.add_patch(Polygon([(x - 0.25, y - 0.4), (x - 0.05, y - 0.33), (x - 0.05, y - 0.47)], fc=K))
        if diode:
            self.w((x, y + 0.4), (x + 0.35, y + 0.4))
            self.w((x, y - 0.4), (x + 0.35, y - 0.4))
            self.diode(x + 0.35, y - 0.4, x + 0.35, y + 0.4)
        if label:
            self.t(x + 0.55, y, label, ha="left", size=8)

    def gnd(self, x, y):
        self.w((x, y), (x, y - 0.2))
        for k, hw in enumerate((0.3, 0.2, 0.1)):
            self.w((x - hw, y - 0.2 - 0.09 * k), (x + hw, y - 0.2 - 0.09 * k), lw=1.3)

    def box(self, x, y, w, h, title="", fc="#eef3f0", ec=G, size=8.5):
        self.ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.12",
                                         fc=fc, ec=ec, lw=1.4))
        if title:
            self.t(x + w / 2, y + h - 0.3, title, size=size, bold=True, c=G)

    def opamp(self, x, y, label="", s=1.0):
        """inputs at (x, y±0.4s): - top, + bottom; output at (x+1.6s, y)"""
        self.ax.add_patch(Polygon([(x, y + 0.9 * s), (x, y - 0.9 * s), (x + 1.6 * s, y)], closed=True,
                                  fc="white", ec=K, lw=1.4))
        self.t(x + 0.2, y + 0.4 * s, "−", size=10)
        self.t(x + 0.2, y - 0.4 * s, "+", size=9)
        if label:
            self.t(x + 0.6 * s, y - 1.15 * s, label, size=7.5)

    def nand(self, x, y, label=""):
        """inputs at (x-0.3, y±0.25), output at (x+1.4, y)"""
        for dy in (0.25, -0.25):
            self.w((x - 0.3, y + dy), (x, y + dy))
        self.w((x, y + 0.45), (x + 0.5, y + 0.45))
        self.w((x, y - 0.45), (x + 0.5, y - 0.45))
        self.w((x, y + 0.45), (x, y - 0.45))
        self.ax.add_patch(Arc((x + 0.5, y), 0.9, 0.9, theta1=-90, theta2=90, color=K, lw=1.4))
        self.ax.add_patch(Circle((x + 1.03, y), 0.08, fc="white", ec=K, lw=1.2))
        self.w((x + 1.11, y), (x + 1.4, y))
        if label:
            self.t(x + 0.45, y, label, size=6.5)

    def hop(self, x, y, r=0.15):
        """wire crossing without connection on a horizontal wire: call after drawing the two halves"""
        self.ax.add_patch(Arc((x, y), 2 * r, 2 * r, theta1=0, theta2=180, color=K, lw=1.4))

    def save(self, name):
        save(self.fig, name)


# --------------------------------------------------------------------------- 1. inverter overview
def fig_inverter():
    s = Sch(13.8, 7.6)
    s.w((1, 7), (9.2, 7))
    s.w((1, 0.6), (9.2, 0.6))
    s.t(0.5, 7, "+BATT\n48 V", size=8, bold=True, c=R_)
    s.t(0.5, 0.6, "GND", size=8, bold=True)
    s.cap(1.6, 7, 1.6, 0.6, "DC link\n4×470 µF\n+ 6×1 µF", side=-1, pol=True)
    for i, (ph, x) in enumerate(zip("ABC", (3.4, 5.6, 7.8))):
        s.w((x, 7), (x, 6.3))
        s.nmos(x, 5.5)
        s.w((x, 4.7), (x, 3.3))
        s.nmos(x, 2.5)
        s.w((x, 1.7), (x, 1.5))
        s.res(x, 1.5, x, 0.6, "", body=0.5)
        s.t(x + 0.55, 1.05, "5 mΩ", size=7)
        s.dot(x, 4.0)
        s.t(x - 1.2, 5.5, "üst", size=7, c=GR)
        s.t(x - 1.2, 2.5, "alt", size=7, c=GR)
        s.w((x, 4.0), (x + 0.9, 4.0))
        s.ax.annotate("", xy=(x + 1.15, 4.0), xytext=(x + 0.85, 4.0),
                      arrowprops=dict(arrowstyle="-|>", color=B, lw=1.2))
        s.t(x + 1.25, 4.0, ph, size=10, bold=True, c=B, ha="left")
        s.t(x + 0.25, 3.7, "SW_" + ph, size=7, c=B, ha="left")
    # motor star, drawn separately; letters match the arrows
    cx, cy = 11.4, 3.6
    for k, ang in enumerate((90, 210, 330)):
        a = math.radians(ang)
        ex, ey = cx + 1.9 * math.cos(a), cy + 1.9 * math.sin(a)
        mx, my = cx + 0.45 * math.cos(a), cy + 0.45 * math.sin(a)
        s.ind(ex, ey, mx, my)
        s.w((mx, my), (cx, cy))
        s.ax.add_patch(Circle((ex, ey), 0.12, fc="white", ec=B, lw=1.4, zorder=6))
        s.t(ex + 0.35 * math.cos(a), ey + 0.35 * math.sin(a), "ABC"[k], size=10, bold=True, c=B)
    s.dot(cx, cy)
    s.t(cx + 0.18, cy + 0.3, "yıldız noktası", size=7, ha="left")
    s.t(11.4, 6.6, "Motor (3 sargı)", size=8.5, bold=True, c=G)
    s.t(5.6, 7.35, "Üç yarım köprü (6× IRFB4110)", size=9, bold=True, c=G)
    s.save("f01_evirici.png")


# --------------------------------------------------------------------------- 2. half bridge detail
def fig_half_bridge():
    s = Sch(15.6, 10.4)
    s.w((7.0, 9.8), (14.8, 9.8))
    s.t(15.2, 9.8, "+BATT", size=8, bold=True, c=R_)
    s.box(0.6, 2.4, 3.4, 6.6, "IR2110S")
    for lab, y in (("VB", 8.2), ("HO", 7.3), ("VS", 6.4), ("VCC", 4.5), ("LO", 3.7), ("COM", 2.9)):
        s.t(3.75, y, lab, size=7.5, ha="right")
        s.w((4.0, y), (4.4, y))
    for lab, y, net in (("HIN", 7.3, "PWM_A (PA8)"), ("LIN", 6.6, "PWMN_A (PE8)"), ("SD", 5.9, "SD_HW"),
                        ("VDD", 5.2, "+3V3")):
        s.t(0.85, y, lab, size=7.5, ha="left")
        s.w((0.6, y), (0.15, y))
        s.t(0.1, y + 0.22, net, size=6.5, ha="left", c=B)
    s.t(2.3, 3.6, "10k pull-down\nHIN, LIN → GND", size=6.5, c=GR)
    s.w((4.4, 4.5), (5.0, 4.5))
    s.t(5.2, 4.5, "+12V", size=7.5, ha="left", c=R_)
    # bootstrap
    s.t(4.35, 9.3, "+12V", size=7.5, ha="right", c=R_)
    s.w((4.4, 9.3), (4.9, 9.3))
    s.diode(4.9, 9.3, 6.0, 9.3, "ES1D", side=1)
    s.w((6.0, 9.3), (6.0, 8.2), (4.4, 8.2))
    s.dot(6.0, 8.2)
    s.cap(6.0, 8.2, 6.0, 7.6, "", side=-1)
    s.t(5.3, 7.95, "2.2 µF\nbootstrap", size=7, ha="right")
    s.w((6.0, 7.6), (6.0, 7.45))
    s.w((6.0, 7.15), (6.0, 6.4), (4.4, 6.4))
    s.dot(6.0, 6.4)
    # HO with a hop over the bootstrap wire
    s.w((4.4, 7.3), (5.85, 7.3))
    s.hop(6.0, 7.3)
    s.w((6.15, 7.3), (6.6, 7.3))
    s.res(6.6, 7.3, 8.0, 7.3, "", body=0.7)
    s.t(7.3, 6.95, "10 Ω açma", size=6.5)
    s.w((8.0, 7.3), (8.8, 7.3))
    s.dot(6.75, 7.3)
    s.w((6.75, 7.3), (6.75, 7.85))
    s.res(6.75, 7.85, 7.75, 7.85, "", body=0.5)
    s.diode(8.5, 7.85, 7.75, 7.85)
    s.w((8.5, 7.85), (8.5, 7.3))
    s.dot(8.5, 7.3)
    s.t(7.6, 8.25, "2.2 Ω + 1N4148W: hızlı kapama", size=6.3)
    s.nmos(9.6, 7.3, "Q üst\nIRFB4110")
    s.w((9.6, 8.1), (9.6, 9.8))
    s.dot(9.6, 9.8)
    s.res(8.5, 7.3, 8.5, 6.1, "10k", side=-1, body=0.5)
    s.w((8.5, 6.1), (9.6, 6.1))
    s.dot(9.6, 6.1)
    s.w((9.6, 6.5), (9.6, 5.5))
    s.w((6.0, 6.4), (6.0, 5.5), (9.6, 5.5))
    s.dot(9.6, 5.5)
    s.w((9.6, 5.5), (14.8, 5.5))
    s.t(15.2, 5.5, "Motor\nfazı A", size=8, bold=True, c=B)
    s.t(6.3, 5.75, "VS = SW_A (faz düğümü)", size=7, c=B, ha="left")
    # low side
    s.w((4.4, 3.7), (6.6, 3.7))
    s.res(6.6, 3.7, 8.2, 3.7, "", body=0.7)
    s.t(7.4, 3.35, "10 Ω (+2.2 Ω/diyot)", size=6.5)
    s.w((8.2, 3.7), (8.8, 3.7))
    s.nmos(9.6, 3.7, "Q alt\nIRFB4110")
    s.w((9.6, 4.5), (9.6, 5.5))
    s.w((4.4, 2.9), (5.0, 2.9), (5.0, 1.2), (9.6, 1.2))
    # shunt + Kelvin
    s.w((9.6, 2.9), (9.6, 2.45))
    s.dot(9.6, 2.75)
    s.dot(9.6, 2.45)
    s.t(8.75, 2.55, "SRC_A", size=7, c=B)
    s.res(9.6, 2.45, 9.6, 1.2, "", body=0.6)
    s.t(8.8, 1.8, "5 mΩ\nşönt", size=7)
    s.w((9.6, 1.2), (11.0, 1.2), (11.0, 0.8))
    s.gnd(11.0, 0.8)
    s.w((9.6, 2.45), (12.9, 2.45), c=Y, lw=1.6)
    s.w((9.8, 1.2), (9.8, 0.95), (12.9, 0.95), c=Y, lw=1.6)
    s.t(13.0, 2.45, "SHA_P → ölçüm\nkuvvetlendiricisi", size=7, ha="left", c=Y)
    s.t(13.0, 0.95, "SHA_N: şönt pedinden\nayrı (Kelvin) hat", size=7, ha="left", c=Y)
    # snubber SW -> SRC
    s.dot(11.9, 5.5)
    s.w((11.9, 5.5), (11.9, 5.1))
    s.res(11.9, 5.1, 11.9, 4.1, "2.2 Ω", side=1, body=0.6)
    s.cap(11.9, 4.1, 11.9, 3.3, "2.2 nF", side=1)
    s.w((11.9, 3.3), (11.9, 2.75), (9.6, 2.75))
    s.t(13.3, 4.4, "RC\nsnubber", size=7, ha="left", c=GR)
    # local MLCC
    s.w((14.0, 9.8), (14.0, 8.6))
    s.cap(14.0, 8.6, 14.0, 7.6, "2×1 µF", side=-1)
    s.w((14.0, 7.6), (14.0, 7.2))
    s.gnd(14.0, 7.2)
    s.save("f02_yarim_kopru.png")


# --------------------------------------------------------------------------- 3. current sense amp
def fig_sense():
    s = Sch(13, 6.6)
    s.t(0.2, 4.6, "SHA_N\n(GND, şönt pedi)", size=7.5, ha="left", c=Y)
    s.t(0.2, 2.6, "SHA_P\n(SRC_A)", size=7.5, ha="left", c=Y)
    s.w((1.6, 4.6), (2.0, 4.6))
    s.res(2.0, 4.6, 3.6, 4.6, "1 kΩ", body=0.7)
    s.w((1.6, 2.6), (2.0, 2.6))
    s.res(2.0, 2.6, 3.6, 2.6, "1 kΩ", side=-1, body=0.7)
    s.w((3.6, 4.6), (5.6, 4.6))
    s.w((3.6, 2.6), (5.6, 2.6))
    s.dot(4.3, 4.6)
    s.dot(4.3, 2.6)
    s.cap(4.3, 4.6, 4.3, 2.6, "1 nF", side=-1)
    s.opamp(6.6, 3.6, "TLV9062")
    s.w((5.6, 4.6), (5.6, 4.0), (6.6, 4.0))        # N -> '-'
    s.w((5.6, 2.6), (5.6, 3.2), (6.6, 3.2))        # P -> '+'
    s.t(4.9, 4.85, "ISA_N", size=6.5, c=B)
    s.t(4.9, 2.35, "ISA_P", size=6.5, c=B)
    s.dot(5.6, 2.6)
    s.w((5.6, 2.6), (5.6, 1.7))
    s.res(5.6, 1.7, 5.6, 0.6, "4.7 kΩ", side=-1, body=0.6)
    s.t(5.6, 0.3, "VREF_IS = 1.65 V", size=7, c=B)
    s.dot(5.6, 4.6)
    s.w((5.6, 4.6), (5.6, 5.4))
    s.res(5.6, 5.4, 8.9, 5.4, "4.7 kΩ", side=-1, body=0.8)
    s.w((5.6, 5.4), (5.6, 6.1))
    s.cap(5.6, 6.1, 8.9, 6.1, "47 pF", side=1)
    s.w((8.9, 6.1), (8.9, 3.6))
    s.w((8.2, 3.6), (10.0, 3.6))
    s.dot(8.9, 3.6)
    s.dot(8.9, 5.4)
    s.t(10.1, 3.6, "ISA_OUT → PC0 (ADC)\n            → LM393 (aşırı akım)\n            → TP6", size=7.5,
        ha="left", c=B)
    s.t(10.6, 1.4, "Vout = 1.65 V + 4.7·(V_P − V_N)\n= 1.65 V − 23.5 mV/A · I_faz", size=8, c=G, bold=True)
    s.save("f03_akim_olcum.png")


# --------------------------------------------------------------------------- 4. protection logic
def fig_protection():
    s = Sch(15.2, 7.2)
    ys = (6.2, 4.9, 3.6, 2.3)
    labs = ("ISA_OUT > 3.05 V", "ISB_OUT > 3.05 V", "ISC_OUT > 3.05 V", "VBUS_SENSE > 2.79 V")
    s.box(0.2, 1.6, 3.6, 5.3, "2× LM393")
    for y, l in zip(ys, labs):
        s.t(0.4, y, l, size=7, ha="left")
        s.w((3.6, y), (4.4, y))
        s.ax.add_patch(Polygon([(3.25, y + 0.2), (3.25, y - 0.2), (3.6, y)], fc="white", ec=K))
    s.w((4.4, 6.2), (4.4, 2.3))
    s.dot(4.4, 4.25)
    s.w((4.4, 4.25), (5.7, 4.25))
    s.t(0.4, 1.3, "açık kolektör çıkışlar: biri aktif olursa OCP_N = 0", size=6.5, ha="left", c=GR)
    s.dot(5.0, 4.25)
    s.res(5.0, 4.25, 5.0, 5.6, "", body=0.5)
    s.t(5.0, 5.9, "10k → +3V3", size=6.5)
    s.t(4.55, 4.5, "OCP_N", size=7, c=B, ha="left")
    # ESTOP input
    s.t(0.3, 0.6, "ESTOP_IN (NC buton, +5 V'tan)", size=7, ha="left", c=R_)
    s.w((3.0, 0.6), (3.2, 0.6))
    s.res(3.2, 0.6, 4.4, 0.6, "10k", body=0.6)
    s.w((4.4, 0.6), (5.4, 0.6))
    s.dot(4.8, 0.6)
    s.t(4.8, 0.2, "47k→GND, BAT54S kıskaç", size=6.3, c=GR)
    s.w((5.4, 0.6), (5.4, 3.75), (5.7, 3.75))
    s.t(5.5, 1.6, "ESTOP_OK", size=7, c=B, ha="left")
    # gate 1: BRK = NAND(OCP_N, ESTOP_OK)
    s.nand(6.0, 4.0, "1")
    s.t(7.65, 4.3, "BRK", size=7, c=B)
    s.w((7.4, 4.0), (7.8, 4.0))
    s.dot(7.8, 4.0)
    s.w((7.8, 4.25), (7.8, 3.75))
    s.w((7.8, 4.25), (8.1, 4.25))
    s.w((7.8, 3.75), (8.1, 3.75))
    # gate 2: BRK_N = NOT(BRK)
    s.nand(8.4, 4.0, "2")
    s.w((9.8, 4.0), (10.2, 4.0))
    s.dot(10.2, 4.0)
    s.t(9.95, 4.75, "BRK_N", size=7, c=B)
    s.w((10.2, 4.0), (10.2, 6.1), (11.2, 6.1))
    s.t(11.25, 6.1, "→ TIM1_BKIN (PB12): yazılım\n    PWM'i kilitler (MOE = 0)", size=7.5, ha="left")
    s.w((10.2, 4.0), (10.2, 4.25), (10.5, 4.25))
    s.w((10.35, 2.7), (10.35, 3.75), (10.5, 3.75))
    s.t(10.35, 2.3, "DRV_EN_MCU\n(PD14, 10k→GND)", size=7, c=B)
    # gate 3: SD_HW = NAND(BRK_N, DRV_EN)
    s.nand(10.8, 4.0, "3")
    s.w((12.2, 4.0), (12.4, 4.0))
    s.t(12.45, 4.0, "SD_HW → 3× IR2110S SD\n(1 = altı FET kapalı)", size=7.5, ha="left", c=R_)
    s.t(12.0, 1.2, "SD_HW = 0 (sürücüler çalışır) yalnız\nESTOP_OK = 1, OCP_N = 1, DRV_EN = 1 iken",
        size=7.5, c=G, bold=True)
    s.t(8.2, 6.8, "74HC00 (dörtlü NAND, 3 kapı kullanılıyor)", size=8, bold=True, c=G)
    s.save("f04_koruma_lojigi.png")


# --------------------------------------------------------------------------- 5. buck converter
def fig_buck():
    s = Sch(12, 5.2)
    s.t(0.3, 4.0, "+BATT\n39–55 V", size=8, ha="left", c=R_, bold=True)
    s.w((1.4, 4.0), (2.2, 4.0))
    s.box(2.2, 3.4, 1.8, 1.2, "")
    s.t(3.1, 4.25, "XL7015", size=7.5, bold=True, c=G)
    s.t(3.1, 3.75, "iç anahtar", size=6.5)
    s.w((4.0, 4.0), (5.0, 4.0))
    s.dot(5.0, 4.0)
    s.t(5.0, 4.35, "BUCK12_SW", size=7, c=B)
    s.diode(5.0, 1.0, 5.0, 4.0, "SS310", side=1)
    s.gnd(5.0, 1.0)
    s.ind(5.0, 4.0, 7.2, 4.0, "100 µH", side=1)
    s.w((7.2, 4.0), (10.6, 4.0))
    s.dot(7.8, 4.0)
    s.cap(7.8, 4.0, 7.8, 1.0, "100 µF\n+10 µF", side=1, pol=True)
    s.gnd(7.8, 1.0)
    s.dot(9.6, 4.0)
    s.res(9.6, 4.0, 9.6, 2.6, "24k", side=-1, body=0.6)
    s.dot(9.6, 2.6)
    s.res(9.6, 2.6, 9.6, 1.0, "2.7k", side=-1, body=0.6)
    s.gnd(9.6, 1.0)
    s.w((9.6, 2.6), (10.4, 2.6))
    s.t(10.5, 2.6, "FB → XL7015\n(1.25 V)", size=7, ha="left", c=B)
    s.t(10.7, 4.0, "+12V\n12.36 V", size=8, ha="left", c=R_, bold=True)
    s.t(6.0, 0.4, "Vout = 1.25 V × (1 + 24k / 2.7k) = 12.36 V", size=8, c=G, bold=True)
    s.save("f05_buck.png")


# --------------------------------------------------------------------------- 6. PWM + dead time + ADC trigger
def fig_pwm():
    ARR = 4200
    t = np.linspace(0, 100e-6, 20001)
    T = 50e-6
    ccr = 0.35 * ARR
    dt = 3e-6                            # dead time drawn exaggerated (real: 0.4 us)

    def count(tt):                       # window starts at a counter peak
        ph = ((tt + T / 2) % T) / T
        return np.where(ph < 0.5, ph * 2 * ARR, (1 - ph) * 2 * ARR)

    cnt = count(t)
    ref = count(t) < ccr                 # PWM mode 1: OC1REF high while counter < CCR
    refd = count(t - dt) < ccr
    hin = ref & refd                     # rising edge delayed by dead time
    lin = (~ref) & (~refd)               # complementary, also delayed
    fig, ax = plt.subplots(4, 1, figsize=(8, 6.2), sharex=True, gridspec_kw={"height_ratios": [2, 1, 1, 1]})
    us = t * 1e6
    ax[0].plot(us, cnt, color=G, lw=1.4, label="TIM1 sayacı (0 → 4200 → 0)")
    ax[0].axhline(ccr, color=Y, lw=1.4, ls="--", label="CCR1 = görev oranı × 4200")
    ax[0].axhline(ARR - 60, color=R_, lw=1, ls=":", label="CCR4 = 4140: ADC tetik (TRGO)")
    for k in (0, 2, 4):
        for a_ in ax:
            a_.axvline(k * 25, color=R_, lw=0.8, alpha=0.5)
    ax[0].set_ylabel("sayaç")
    ax[0].legend(loc="upper center", bbox_to_anchor=(0.5, 1.32), ncol=3, fontsize=7, framealpha=0.95)
    ax[1].fill_between(us, 0, hin.astype(float), color=B, alpha=0.8, step="pre")
    ax[1].set_ylabel("HIN\n(üst)")
    ax[2].fill_between(us, 0, lin.astype(float), color=R_, alpha=0.8, step="pre")
    ax[2].set_ylabel("LIN\n(alt)")
    sw = np.where(hin, 48, np.where(lin, 0, 48 * 0 + 0))
    ax[3].plot(us, sw, color=K, lw=1.2)
    ax[3].set_ylabel("SW (V)")
    ax[3].set_xlabel("zaman (µs) — 20 kHz, bir periyot 50 µs")
    for a in ax[1:3]:
        a.set_yticks([])
        a.set_ylim(-0.1, 1.2)
    ax[1].annotate("ölü zaman\n(gerçekte 400 ns, burada\nabartılı çizildi)", xy=(18.0, 0.5), xytext=(36, 0.55),
                   fontsize=7, arrowprops=dict(arrowstyle="->", lw=0.8))
    ax[3].text(50, 26, "ADC örneği (kırmızı çizgiler):\nalt FET iletimde,\nşöntten akım geçiyor", fontsize=7, ha="center",
               color=R_)
    save(fig, "f06_pwm.png")


# --------------------------------------------------------------------------- 7. hall sensors
def fig_hall():
    th = np.linspace(0, 720, 2000)
    h1 = ((th % 360) < 180).astype(float)
    h2 = (((th - 120) % 360) < 180).astype(float)
    h3 = (((th - 240) % 360) < 180).astype(float)
    fig, ax = plt.subplots(figsize=(8, 3.4))
    for k, (h, c, n) in enumerate(((h1, B, "HALL1"), (h2, R_, "HALL2"), (h3, G, "HALL3"))):
        ax.fill_between(th, 2.4 * (2 - k), 2.4 * (2 - k) + 1.6 * h, step="pre", color=c, alpha=0.75)
        ax.text(-12, 2.4 * (2 - k) + 0.8, n, ha="right", va="center", fontsize=8, color=c)
    code = (h1 + 2 * h2 + 4 * h3).astype(int)
    for s0 in range(0, 720, 60):
        m = s0 + 30
        ax.text(m, 7.5, str(code[np.searchsorted(th, m)]), ha="center", fontsize=8.5, fontweight="bold")
        ax.axvline(s0, color=GR, lw=0.6)
    ax.text(360, 8.4, "hall kodu (H1 + 2·H2 + 4·H3) — her 60° elektriksel açıda bir değişir", ha="center",
            fontsize=8)
    ax.set_yticks([])
    ax.set_xticks(range(0, 721, 60))
    ax.set_xlabel("rotor açısı (elektriksel derece). 4 kutup çifti: 1 mekanik tur = 4 elektriksel tur")
    ax.set_ylim(-0.3, 8.9)
    ax.set_xlim(-60, 720)
    ax.grid(False)
    save(fig, "f07_hall.png")


# --------------------------------------------------------------------------- 8. Clarke / Park
def fig_clarke_park():
    t = np.linspace(0, 2 * 2 * np.pi, 600)
    I = 20.0
    ia, ib, ic = I * np.cos(t), I * np.cos(t - 2 * np.pi / 3), I * np.cos(t + 2 * np.pi / 3)
    al = (2 * ia - ib - ic) / 3
    be = (ib - ic) / np.sqrt(3)
    th = t - np.pi / 2               # rotor angle such that current is on q axis
    d = al * np.cos(th) + be * np.sin(th)
    q = -al * np.sin(th) + be * np.cos(th)
    fig, ax = plt.subplots(1, 3, figsize=(10, 2.9))
    x = np.degrees(t)
    for y, c, n in ((ia, B, "ia"), (ib, R_, "ib"), (ic, G, "ic")):
        ax[0].plot(x, y, color=c, label=n)
    ax[0].set_title("1) Üç faz akımı (A)", fontsize=9)
    ax[1].plot(x, al, color=B, label="iα")
    ax[1].plot(x, be, color=R_, label="iβ")
    ax[1].set_title("2) Clarke: iki eksen (sabit)", fontsize=9)
    ax[2].plot(x, d, color=GR, label="id")
    ax[2].plot(x, q, color=Y, lw=2, label="iq")
    ax[2].set_title("3) Park: rotorla dönen eksen", fontsize=9)
    ax[2].set_ylim(-25, 25)
    for a in ax:
        a.legend(fontsize=7, loc="lower right")
        a.set_xlabel("elektriksel açı (°)")
        a.set_xticks([0, 180, 360, 540, 720])
    fig.tight_layout()
    save(fig, "f08_clarke_park.png")


# --------------------------------------------------------------------------- 9. sense transfer
def fig_sense_tf():
    i = np.linspace(-80, 80, 400)
    v = np.clip(1.65 - 0.0235 * i, 0.03, 3.27)
    fig, ax = plt.subplots(figsize=(7, 3.6))
    ax.plot(i, v, color=G, lw=2)
    ax.axhline(3.046, color=R_, ls="--", lw=1)
    ax.text(-78, 3.1, "OCP_TH 3.05 V → LM393 keser (≈ −59.5 A)", color=R_, fontsize=7.5)
    ax.axhline(1.65, color=GR, ls=":", lw=1)
    ax.text(30, 1.72, "0 A = 1.65 V (VREF)", fontsize=7.5, color=GR)
    for x in (-66, 66):
        ax.axvline(x, color=B, ls=":", lw=1)
    ax.text(0, 0.25, "ölçüm aralığı ±66 A (ADC 0.1–3.2 V)", ha="center", fontsize=7.5, color=B)
    ax.axvspan(-40, 40, color=Y, alpha=0.12)
    ax.text(0, 2.75, "kontrol sınırı ±40 A", ha="center", fontsize=7.5, color="#7a5d00")
    ax.set_xlabel("faz akımı (A), + = motora doğru")
    ax.set_ylabel("ISx_OUT (V)")
    ax.set_ylim(0, 3.4)
    save(fig, "f09_olcum_egrisi.png")


# --------------------------------------------------------------------------- 10. bootstrap
def fig_bootstrap():
    T = 50e-6
    t = np.linspace(0, 6 * T, 3000)
    v = np.zeros_like(t)
    vb = 12.3                             # representative; SPICE minimum 12.15 V (50 %) / 12.94 V (97 %)
    C = 1.2e-6                            # 2.2 uF X7R at 12 V bias (effective)
    q = 140e-9 + 30e-6 * T                # gate charge + quiescent over one period (approx.)
    val = vb
    duty = 0.9
    for k, tt in enumerate(t):
        ph = (tt % T) / T
        if ph < duty:   # high side on: cap discharges (gate charge at start, then quiescent)
            if ph < 0.01:
                val = vb - 140e-9 / C * ph / 0.01
            else:
                val = vb - 140e-9 / C - 30e-6 * (ph - 0.01) * T / C
        else:
            val = vb
        v[k] = val
    fig, ax = plt.subplots(figsize=(7, 2.8))
    ax.plot(t * 1e6, v, color=G, lw=1.6)
    ax.axhline(10.0, color=R_, ls="--", lw=1)
    ax.text(5, 10.15, "~10 V altına inmesin (MOSFET tam açık kalsın)", fontsize=7.5, color=R_)
    ax.set_ylim(9.5, 13.2)
    ax.set_xlabel("zaman (µs), görev oranı %90")
    ax.set_ylabel("VB − VS (V)")
    ax.text(150, 10.75, "üst FET açılırken kapı yükü (~140 nC) düşüşü: ΔV = Q/C ≈ 0.12 V;\n"
            "alt FET iletimdeyken ES1D'den yeniden dolar.  Temsili çizim;\n"
            "SPICE en düşük VB−VS: %50 görevde 12.15 V, %97 görevde 12.94 V", fontsize=7.5, ha="center")
    save(fig, "f10_bootstrap.png")


# --------------------------------------------------------------------------- 11. snubber ringing (representative)
def fig_ringing():
    t = np.linspace(-20e-9, 300e-9, 2000)

    def wave(peak, zeta, f):
        out = np.zeros_like(t)
        m = t > 0
        tr = 15e-9
        rise = np.clip(t / tr, 0, 1) * 54.6
        wn = 2 * np.pi * f
        wd = wn * np.sqrt(1 - zeta ** 2)
        ring = (peak - 54.6) * np.exp(-zeta * wn * (t - tr)) * np.cos(wd * (t - tr) - 0)
        out = np.where(t < tr, rise, 54.6 + ring)
        return out
    fig, ax = plt.subplots(figsize=(7, 3))
    ax.plot(t * 1e9, wave(94.9, 0.05, 60e6), color=R_, lw=1.3, label="snubbersız (SPICE tepe 94.9 V)")
    ax.plot(t * 1e9, wave(72.9, 0.35, 45e6), color=G, lw=1.8, label="2.2 Ω + 2.2 nF ile (SPICE tepe 72.9 V)")
    ax.axhline(100, color=K, ls="--", lw=1)
    ax.text(150, 101.5, "IRFB4110 V(BR)DSS = 100 V", fontsize=7.5)
    ax.axhline(80, color=Y, ls=":", lw=1)
    ax.text(150, 81.5, "tasarım sınırı %80 = 80 V", fontsize=7.5, color="#7a5d00")
    ax.set_xlabel("zaman (ns)")
    ax.set_ylabel("Vds (V)")
    ax.legend(fontsize=7.5, loc="lower right")
    ax.text(105, 28, "Temsili çizim: frekans ve sönüm örnek;\ntepe değerleri SPICE'tan (54.6 V, 42 A)",
            fontsize=7, color=GR)
    save(fig, "f11_cinlama.png")


# --------------------------------------------------------------------------- 12. thermal estimate
def fig_thermal():
    i = np.linspace(0, 30, 200)
    p = 7.1 * (i / 20) ** 2 + 4.9 * (i / 20)
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.3))
    ax[0].plot(i, p, color=G, lw=2)
    ax[0].plot(i, 7.1 * (i / 20) ** 2, color=B, ls="--", label="iletim ∝ I²")
    ax[0].plot(i, 4.9 * (i / 20), color=R_, ls="--", label="anahtarlama ∝ I")
    ax[0].set_xlabel("faz akımı (A rms)")
    ax[0].set_ylabel("6 MOSFET kaybı (W)")
    ax[0].legend(fontsize=7.5)
    ax[0].set_title("Kayıp (tahmin)", fontsize=9)
    for rth, c, n in ((6.7, R_, "doğal taşınım 6.7 K/W"), (2.0, B, "fanla 2 K/W")):
        ax[1].plot(i, 40 + p * rth, color=c, lw=2, label=n)
    ax[1].axhline(85, color=Y, ls="--", lw=1)
    ax[1].text(1, 87, "85 °C: yazılım akımı azaltmaya başlar", fontsize=7.5, color="#7a5d00")
    ax[1].axhline(105, color=R_, ls=":", lw=1)
    ax[1].text(1, 107, "105 °C: kesme", fontsize=7.5, color=R_)
    ax[1].axvline(6, color=GR, ls=":", lw=1)
    ax[1].text(6.3, 45, "yarış nominal\n~6 A", fontsize=7, color=GR)
    ax[1].set_xlabel("faz akımı (A rms)")
    ax[1].set_ylabel("bara sıcaklığı (°C), ortam 40 °C")
    ax[1].legend(fontsize=7.5, loc="upper left", bbox_to_anchor=(0, 0.86))
    ax[1].set_title("Bara sıcaklığı (TAHMİN, tezgâhta ölçülecek)", fontsize=9)
    ax[1].set_ylim(35, 130)
    fig.tight_layout()
    save(fig, "f12_isil.png")


# --------------------------------------------------------------------------- 13. I2t limiter
def fig_i2t():
    dt = 0.01
    t = np.arange(0, 140, dt)
    budget = (40 ** 2 - 30 ** 2) * 30.0
    acc = 0.0
    lim_l, i_l, f_l = [], [], []
    for tt in t:
        demand = 40.0 if tt < 70 else 0.0
        frac = acc / budget
        lim = 40.0 if frac < 0.8 else 30 + 10 * (1 - frac) / 0.2
        i_now = min(demand, lim)
        acc = min(max(acc + (i_now ** 2 - 30 ** 2) * dt, 0), budget)
        lim_l.append(lim)
        i_l.append(i_now)
        f_l.append(100 * acc / budget)
    fig, ax = plt.subplots(figsize=(8, 3.2))
    ax.plot(t, i_l, color=G, lw=2, label="faz akımı (istek 40 A, 70 s'de bırakılıyor)")
    ax.plot(t, lim_l, color=R_, ls="--", lw=1.2, label="akım sınırı")
    ax.set_ylabel("A")
    ax.set_xlabel("zaman (s)")
    ax2 = ax.twinx()
    ax2.plot(t, f_l, color=Y, lw=1.2, label="I²t bütçesi doluluğu (%)")
    ax2.set_ylabel("bütçe (%)")
    ax2.grid(False)
    ax.set_ylim(-2, 45)
    ax2.set_ylim(-5, 112)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, fontsize=7.5, loc="center right")
    save(fig, "f13_i2t.png")


# --------------------------------------------------------------------------- 14. back-EMF vs speed
def fig_emf():
    rpm = np.linspace(0, 4000, 300)
    psi, p = 0.0189, 4
    we = rpm / 60 * 2 * np.pi * p
    fig, ax = plt.subplots(figsize=(7, 3.3))
    ax.plot(rpm, we * psi, color=G, lw=2, label="zıt EMK (faz tepe) = ωe·ψ")
    for vb, c in ((39, R_), (48, B), (54.6, GR)):
        v = 0.95 * vb / np.sqrt(3)
        ax.axhline(v, color=c, ls="--", lw=1)
        ax.text(80, v + 0.5, "%.1f V bara → kullanılabilir %.1f V" % (vb, v), fontsize=7.5, color=c)
    ax.axvline(3300, color=Y, ls=":", lw=1.2)
    ax.text(3320, 5, "MC_RPM_MAX\n3300 d/dk", fontsize=7.5, color="#7a5d00")
    ax.set_xlabel("motor hızı (d/dk), dişli öncesi")
    ax.set_ylabel("V (faz, tepe)")
    ax.legend(fontsize=7.5, loc="lower right")
    ax.set_title("Motor değerleri TAHMİN (mc_config.h): ψ = 0.0189 Wb, 4 kutup çifti", fontsize=8.5)
    save(fig, "f14_emk.png")


# --------------------------------------------------------------------------- 15. current loop step
def fig_step():
    t = np.linspace(0, 2e-3, 500)
    tau = 1 / (2 * np.pi * 1000)
    y = 10 * (1 - np.exp(-t / tau))
    fig, ax = plt.subplots(figsize=(6.5, 2.8))
    ax.plot(t * 1e3, y, color=G, lw=2, label="iq (ideal model, bant genişliği 1 kHz)")
    ax.step([0, 0, 2], [0, 10, 10], color=R_, ls="--", lw=1, where="post", label="iq_ref adımı 10 A")
    t10, t90 = tau * np.log(1 / 0.9), tau * np.log(10)
    ax.axvspan(t10 * 1e3, t90 * 1e3, color=Y, alpha=0.15)
    ax.text(0.95, 4, "%%10–90 = 2.2·τ = %.2f ms\n(SIL testi T05: 0.5 ms, aşma yok)" % ((t90 - t10) * 1e3),
            fontsize=7.5)
    ax.set_xlabel("zaman (ms)")
    ax.set_ylabel("A")
    ax.legend(fontsize=7.5, loc="lower right")
    save(fig, "f15_adim.png")


# --------------------------------------------------------------------------- 16/17. board views
def board_views():
    try:
        import pcbnew
    except ImportError:
        print("pcbnew yok: kart görselleri atlandı")
        return
    from PIL import Image
    img = Image.open(os.path.join(ROOT, "docs", "pcb_routed.png")).convert("RGB")
    a = np.asarray(img).astype(int)
    bg = a[2, 2]
    mask = np.abs(a - bg).sum(axis=2) > 40
    ys, xs = np.where(mask)
    px0, px1, py0, py1 = xs.min(), xs.max(), ys.min(), ys.max()
    sx, sy = (px1 - px0) / 150.0, (py1 - py0) / 100.0

    def P(x, y):
        return px0 + x * sx, py0 + y * sy

    b = pcbnew.LoadBoard(os.path.join(ROOT, "kicad", "sem-g4-driver.kicad_pcb"))
    mm = lambda v: pcbnew.ToMM(v) - 50

    def nets(fp):
        return {p.GetNetname().split("/")[-1] for p in fp.Pads()}

    zones = [
        ("1", "Güç katı: 6× IRFB4110 + 3× IR2110S", lambda fp, n: fp.GetValue() in ("IRFB4110PBF", "IR2110S")),
        ("2", "DC link: 4× 470 µF", lambda fp, n: fp.GetValue() == "470uF 100V"),
        ("3", "Şönt + akım kuvvetlendiricileri", lambda fp, n: fp.GetValue() in ("5mR 3W", "TLV9062IDR")),
        ("4", "Besleme: 48→12→5→3.3 V", lambda fp, n: fp.GetValue() in ("XL7015E1", "MP1584EN", "AMS1117-3.3",
                                                                      "100uH 1A", "15uH 2A")),
        ("5", "MCU STM32F407 + kristal", lambda fp, n: fp.GetValue() in ("STM32F407VGT6", "8MHz")),
        ("6", "Koruma: LM393 + 74HC00", lambda fp, n: fp.GetValue() in ("LM393", "74HC00")),
        ("7", "Konnektörler (hall, gaz, ESTOP, CAN, UART, I2C)",
         lambda fp, n: fp.GetValue() in ("HALL/TEMP", "THROTTLE", "ESTOP", "CAN", "UART", "I2C")),
        ("8", "Güç pabuçları (BAT, faz A/B/C)", lambda fp, n: fp.GetValue() in ("BATT+", "BATT-", "PHASE_A",
                                                                               "PHASE_B", "PHASE_C")),
        ("9", "SWD (programlama)", lambda fp, n: fp.GetValue() == "SWD"),
    ]
    cols = [R_, Y, B, "#7d3c98", G, "#d35400", "#16a085", "#c0392b", "#2c3e50"]
    fig, ax = plt.subplots(figsize=(11, 7.6))
    ax.imshow(img)
    ax.axis("off")
    for (num, name, f), c in zip(zones, cols):
        boxes = []
        for fp in b.GetFootprints():
            if f(fp, None):
                bb = fp.GetBoundingBox(False, False)
                boxes.append((mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())))
        if not boxes:
            continue
        x0 = min(q[0] for q in boxes) - 1
        y0 = min(q[1] for q in boxes) - 1
        x1 = max(q[2] for q in boxes) + 1
        y1 = max(q[3] for q in boxes) + 1
        X0, Y0 = P(x0, y0)
        X1, Y1 = P(x1, y1)
        ax.add_patch(Rectangle((X0, Y0), X1 - X0, Y1 - Y0, fill=False, ec=c, lw=2.4, ls="-"))
        ax.text(X0 + 8, Y0 + 8, num, fontsize=13, fontweight="bold", color="white", va="top",
                bbox=dict(boxstyle="circle,pad=0.25", fc=c, ec="white"))
    leg = "\n".join("%s  %s" % (n, nm) for n, nm, _ in zones)
    fig.text(0.5, 0.02, leg, ha="center", va="top", fontsize=8.5, family="DejaVu Sans")
    save(fig, "f16_kart_bolgeler.png")

    # phase A close-up
    role = []
    for fp in b.GetFootprints():
        n, v = nets(fp), fp.GetValue()
        lab = None
        if v == "IRFB4110PBF" and "G_AH" in n:
            lab = "Q üst (A)"
        elif v == "IRFB4110PBF" and "G_AL" in n:
            lab = "Q alt (A)"
        elif v == "IR2110S" and "SW_A" in n:
            lab = "IR2110S (A)"
        elif v == "ES1D" and "HB_A" in n:
            lab = "bootstrap diyot"
        elif v.startswith("2.2uF") and "HB_A" in n:
            lab = "bootstrap C"
        elif v == "5mR 3W" and "SRC_A" in n:
            lab = "şönt 5 mΩ"
        elif v == "2.2nF 100V" and "SRC_A" in n:
            lab = "snubber C"
        elif v == "2.2R" and "SNB_A" in n:
            lab = "snubber R"
        elif v == "10R" and "G_AH" in n:
            lab = "kapı R (üst)"
        elif v == "10R" and "G_AL" in n:
            lab = "kapı R (alt)"
        elif v == "PHASE_A":
            lab = "faz A pabucu"
        elif v == "TLV9062IDR" and "ISA_OUT" in n:
            lab = "TLV9062 (A, B)"
        if lab:
            role.append((lab, mm(fp.GetPosition().x), mm(fp.GetPosition().y)))
    xs_ = [r[1] for r in role]
    ys_ = [r[2] for r in role]
    x0, x1 = min(xs_) - 6, max(xs_) + 6
    y0, y1 = min(ys_) - 6, max(ys_) + 4
    X0, Y0 = P(x0, y0)
    X1, Y1 = P(x1, y1)
    crop = img.crop((int(X0), int(Y0), int(X1), int(Y1)))
    fig, ax = plt.subplots(figsize=(9, 9 * crop.size[1] / crop.size[0]))
    ax.imshow(crop)
    ax.axis("off")
    for k, (lab, x, y) in enumerate(sorted(role, key=lambda r: (r[2], r[1]))):
        X, Yp = P(x, y)
        X, Yp = X - X0, Yp - Y0
        ax.plot(X, Yp, "o", ms=6, mfc="none", mec="white", mew=2)
        off = {"snubber C": (110, -45), "snubber R": (-130, -45), "bootstrap C": (-60, -35),
               "bootstrap diyot": (-40, 45), "IR2110S (A)": (60, 40), "kapı R (alt)": (60, -35),
               "şönt 5 mΩ": (60, -35), "faz A pabucu": (70, -35)}
        dx, dy = off.get(lab, (60 if k % 2 else -60, -25))
        ax.annotate(lab, xy=(X, Yp), xytext=(X + dx, Yp + dy), fontsize=8, color="white", fontweight="bold",
                    ha="center", arrowprops=dict(arrowstyle="-", color="white", lw=1.2),
                    bbox=dict(boxstyle="round,pad=0.2", fc=G, ec="none", alpha=0.9))
    save(fig, "f17_faz_a.png")


if __name__ == "__main__":
    for f in (fig_inverter, fig_half_bridge, fig_sense, fig_protection, fig_buck, fig_pwm, fig_hall,
              fig_clarke_park, fig_sense_tf, fig_bootstrap, fig_ringing, fig_thermal, fig_i2t, fig_emf,
              fig_step, board_views):
        f()
    sys.stdout.flush()
    os._exit(0)
