"""Simplified 3D envelope of the assembled SEM-G4 board for chassis layout (STL, mm).

Every footprint becomes a box (or a cylinder for the DC-link capacitors) at its real position
with a conservative height from the table below; M4 lugs get a bolt/nut keep-out on both sides.
Origin: board top-left corner, X right, Y towards the board's top edge (KiCad Y is flipped),
Z up from the bottom face of the PCB.  Usage: python3 gen_envelope.py BOARD.kicad_pcb OUT.stl
"""
import math
import sys
import pcbnew

OX = OY = 50.0
W, H, T = 140.0, 100.0, 1.6

# footprint name fragment -> component height above the PCB top (mm), datasheet typ / max
HEIGHT = [
    ("CP_Radial_D12.5mm", 25.0),     # 220 uF 100 V radial, 12.5 mm dia (check exact length)
    ("SRR1260", 6.0), ("SRN6045", 4.5),
    ("JST_PH", 6.0), ("USB_C", 3.3), ("PinHeader_2x05_P1.27", 5.0),
    ("D_SMC", 2.7), ("D_SMA", 2.4), ("C_1210", 2.5), ("TDSON", 1.1), ("SOIC", 1.75),
    ("HSOP", 1.7), ("LQFP", 1.6), ("R_2512", 0.7), ("SW_SPST_B3U", 1.6), ("Crystal", 0.8),
]
SKIP = ("MountingHole_3.2mm", "NetTie", "TestPoint", "SolderJumper", "Fiducial")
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
            tris += cyl(cx, cy, 6.25, T, T + h) + cyl(cx, cy, 2.0, -THT_LEADS, 0)
        else:
            tris += box(x0, y0, T, x1, y1, T + h)
            if any(p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for p in f.Pads()):
                tris += box(x0, y0, -THT_LEADS, x1, y1, 0)
        top = max(top, h)
    write_stl(tris, out)
    print("envelope: %.0f x %.0f mm, %.1f mm above PCB top, %.1f mm below (M4 nuts), %d triangles -> %s"
          % (W, H, top, LUG_BOT, len(tris), out))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
