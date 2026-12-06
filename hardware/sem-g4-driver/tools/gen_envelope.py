"""Simplified 3D envelope of the assembled SEM-G4 board for chassis layout (STL, mm).

Every footprint becomes a box (or a cylinder for the DC-link capacitors) at its real position
with a conservative height from the table below; M4 lugs get a bolt/nut keep-out on both sides.
rev 0.3: the aluminium L bar (MOSFET heat sink) along the top edge is added as two boxes.
Origin: board top-left corner, X right, Y towards the board's top edge (KiCad Y is flipped),
Z up from the bottom face of the PCB.  Usage: python3 gen_envelope.py BOARD.kicad_pcb OUT.stl
"""
import math
import sys
import pcbnew

OX = OY = 50.0
W, H, T = 150.0, 100.0, 1.6

# footprint name fragment -> component height above the PCB top (mm), datasheet typ / max
HEIGHT = [
    ("CP_Radial_D16", 33.5),         # rev 0.3.1: 470 uF 100 V radial, 16 x 31.5 mm + sleeve / stand-off
    ("CP_Radial_D13", 22.5),         # 220 uF 100 V radial, 13 x 21 mm + sleeve / stand-off
    ("TO-220", 19.5),                # vertical TO-220: ~3 mm lead stand-off + 16 mm body/tab
    ("Molex_KK", 15.0),              # KK 2.54 header with the mating crimp housing plugged in
    ("PinHeader_1x05", 9.0),         # SWD header (female jumper leads go on top)
    ("L_12x12mm_H8", 8.0), ("L_7.3x7.3_H4.5", 4.5), ("CP_Elec_6.3x7.7", 7.9),
    ("SW_PUSH_6mm", 5.0), ("TO-252", 2.4), ("SOT-223", 1.8),
    ("D_SMC", 2.7), ("D_SMB", 2.5), ("D_SMA", 2.4), ("C_1206", 1.8), ("SOIC", 2.65), ("SOT-23", 1.25), ("SOD-123", 1.35),
    ("LQFP", 1.6), ("R_2512", 0.7), ("Crystal", 1.3),
]
SKIP = ("MountingHole_3.2mm", "NetTie", "TestPoint", "SolderJumper", "Fiducial")
# aluminium L bar 20 x 20 x 3 mm, x 7..102 on the board; the vertical flange touches the TO-220 tabs
# (KiCad y = 8.6), the horizontal flange is screwed to the board at y = 4 and overhangs the edge.
BAR_X = (7.0, 102.0)
BAR_TAB_Y = 8.6       # KiCad y of the TO-220 tab face
BAR_LEG, BAR_T = 20.0, 3.0
LUG = "MountingHole_4.3mm_M4"
LUG_TOP, LUG_BOT, LUG_D = 6.0, 6.0, 10.0   # bolt head + washer + ring lug / nut + thread end
THT_LEADS = 1.5                             # clipped leads under the board


def box(x0, y0, z0, x1, y1, z1):
    v = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    q = [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)]
    out = []
    for a, b, c, d in q:
        out += [(v[a], v[b], v[c]), (v[a], v[c], v[d])]
    return out


def cyl(cx, cy, r, z0, z1, n=32):
    out = []
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        p0 = (cx + r * math.cos(a0), cy + r * math.sin(a0))
        p1 = (cx + r * math.cos(a1), cy + r * math.sin(a1))
        out += [((cx, cy, z1), (*p0, z1), (*p1, z1)), ((cx, cy, z0), (*p1, z0), (*p0, z0)),
                ((*p0, z0), (*p1, z0), (*p1, z1)), ((*p0, z0), (*p1, z1), (*p0, z1))]
    return out


def write_stl(tris, path):
    with open(path, "w") as f:
        f.write("solid sem_g4\n")
        for a, b, c in tris:
            f.write("facet normal 0 0 0\n outer loop\n")
            for p in (a, b, c):
                f.write("  vertex %.3f %.3f %.3f\n" % p)
            f.write(" endloop\nendfacet\n")
        f.write("endsolid sem_g4\n")


def main(board, out):
    b = pcbnew.LoadBoard(board)
    tris = box(0, 0, 0, W, H, T)
    top = 0.0
    for f in b.GetFootprints():
        name = f.GetFPID().GetLibItemName().wx_str()
        if any(s in name for s in SKIP):
            continue
        bb = f.GetBoundingBox(False, False)
        x0, x1 = pcbnew.ToMM(bb.GetLeft()) - OX, pcbnew.ToMM(bb.GetRight()) - OX
        y0, y1 = H - (pcbnew.ToMM(bb.GetBottom()) - OY), H - (pcbnew.ToMM(bb.GetTop()) - OY)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        if LUG in name:
            tris += cyl(cx, cy, LUG_D / 2, T, T + LUG_TOP) + cyl(cx, cy, LUG_D / 2, -LUG_BOT, 0)
            top = max(top, LUG_TOP)
            continue
        h = next((v for k, v in HEIGHT if k in name), 1.0)
        if "CP_Radial" in name:
            r = 8.0 if "D16" in name else 6.25
            tris += cyl(cx, cy, r, T, T + h) + cyl(cx, cy, 2.0, -THT_LEADS, 0)
        else:
            tris += box(x0, y0, T, x1, y1, T + h)
            if any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in f.Pads()):
                tris += box(x0, y0, -THT_LEADS, x1, y1, 0)
        top = max(top, h)
    # L bar (STL Y is flipped: KiCad y -> H - y)
    yv0, yv1 = H - BAR_TAB_Y, H - (BAR_TAB_Y - BAR_T)
    tris += box(BAR_X[0], yv0, T, BAR_X[1], yv1, T + BAR_LEG)                       # vertical flange
    tris += box(BAR_X[0], yv0, T, BAR_X[1], H - (BAR_TAB_Y - BAR_LEG), T + BAR_T)   # horizontal flange
    top = max(top, BAR_LEG)
    write_stl(tris, out)
    print("envelope: %.0f x %.0f mm, %.1f mm above PCB top, %.1f mm below (M4 nuts), %d triangles -> %s"
          % (W, H, top, LUG_BOT, len(tris), out))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
