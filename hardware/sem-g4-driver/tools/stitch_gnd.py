"""GND stitching vias for the 2-layer board.

On two layers both GND pours get cut up by signal tracks.  A via is placed on a grid wherever the
top and the bottom GND fill both cover the via pad with margin and no other GND via is close, so
every pour island is tied to the other layer.  Usage: python3 stitch_gnd.py BOARD.kicad_pcb
"""
import math
import os
import sys
import pcbnew

PITCH = 3.0       # mm grid
VIA = (0.6, 0.3)  # diameter, drill
MARGIN = 0.45     # fill must extend this far beyond the via pad
MIN_SPACING = 2.4 # mm to the nearest existing GND via


def main(path):
    b = pcbnew.LoadBoard(path)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    gnd = b.FindNet("GND")
    zf = [z for z in b.Zones() if z.GetNetCode() == gnd.GetNetCode() and z.GetLayer() == pcbnew.F_Cu]
    zb = [z for z in b.Zones() if z.GetNetCode() == gnd.GetNetCode() and z.GetLayer() == pcbnew.B_Cu]
    vias = [(pcbnew.ToMM(v.GetPosition().x), pcbnew.ToMM(v.GetPosition().y))
            for v in b.GetTracks() if v.Type() == pcbnew.PCB_VIA_T and v.GetNetCode() == gnd.GetNetCode()]
    holes = [(pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y), pcbnew.ToMM(p.GetDrillSize().x))
             for p in b.GetPads() if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)]
    holes += [(pcbnew.ToMM(v.GetPosition().x), pcbnew.ToMM(v.GetPosition().y), pcbnew.ToMM(v.GetDrill()))
              for v in b.GetTracks() if v.Type() == pcbnew.PCB_VIA_T]
    bb = b.GetBoardEdgesBoundingBox()
    x0, y0 = pcbnew.ToMM(bb.GetLeft()) + 2, pcbnew.ToMM(bb.GetTop()) + 2
    x1, y1 = pcbnew.ToMM(bb.GetRight()) - 2, pcbnew.ToMM(bb.GetBottom()) - 2
    r = VIA[0] / 2 + MARGIN

    def covered(zones, x, y):
        for dx, dy in [(0, 0)] + [(r * math.cos(a), r * math.sin(a)) for a in [k * math.pi / 4 for k in range(8)]]:
            pt = pcbnew.VECTOR2I(pcbnew.FromMM(x + dx), pcbnew.FromMM(y + dy))
            if not any(z.HitTestFilledArea(z.GetLayer(), pt, 0) for z in zones):
                return False
        return True

    added = 0
    y = y0
    while y <= y1:
        x = x0
        while x <= x1:
            if (all(math.hypot(x - vx, y - vy) >= MIN_SPACING for vx, vy in vias)
                    and all(math.hypot(x - hx, y - hy) - (hd + VIA[1]) / 2 >= 0.6 for hx, hy, hd in holes)
                    and covered(zf, x, y) and covered(zb, x, y)):
                v = pcbnew.PCB_VIA(b)
                v.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
                v.SetWidth(pcbnew.FromMM(VIA[0]))
                v.SetDrill(pcbnew.FromMM(VIA[1]))
                v.SetNet(gnd)
                b.Add(v)
                vias.append((x, y))
                holes.append((x, y, VIA[1]))
                added += 1
            x += PITCH
        y += PITCH
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(path)
    print("stitch_gnd: %d GND stitching vias" % added)


if __name__ == "__main__":
    main(sys.argv[1])
    sys.stdout.flush()
    os._exit(0)
