"""Replace 90-degree and acute track corners with 45-degree chamfers.

The autorouter leaves some right-angle and sharper bends (mostly at pad entries and in tight
spots).  Every free corner (exactly two segments of one net meeting on one layer, not on a pad or
via) whose inside angle is <= 90 degrees is cut back by up to CMAX on each leg and joined by a
short diagonal, so each bend becomes >= 112.5 degrees.  The board is then checked with KiCad's DRC
and any chamfer near a new violation is undone.  Usage: python3 chamfer_corners.py BOARD.kicad_pcb
"""
import math
import os
import re
import sys
import tempfile
from collections import defaultdict
import pcbnew

CMAX = 0.5          # mm, longest cut-back per leg
FRACTION = 0.45     # never cut more than this share of a leg
LIMIT_DEG = 91.0    # chamfer corners with inside angle up to this


def drc_points(board, path):
    rep = tempfile.mktemp(suffix=".txt")
    pcbnew.WriteDRCReport(board, rep, pcbnew.EDA_UNITS_MILLIMETRES, True)
    txt = open(rep).read()
    os.remove(rep)
    pts, unconnected = [], 0
    for block in txt.split("\n["):
        kind = block.split("]")[0].strip("[")
        if kind in ("silk_over_copper", "silk_overlap", "silk_edge_clearance"):
            continue
        if kind == "unconnected_items":
            unconnected += 1
        for x, y in re.findall(r"@\(([-\d.]+) mm, ([-\d.]+) mm\)", block):
            pts.append((float(x), float(y)))
    return pts, unconnected, re.findall(r"\*\* Found (\d+) DRC violations", txt)


def main(path, cmax=CMAX):
    b = pcbnew.LoadBoard(path)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    base_pts, base_unc, _ = drc_points(b, path)
    base_set = {(round(x, 2), round(y, 2)) for x, y in base_pts}

    vias = {(v.GetPosition().x, v.GetPosition().y) for v in b.GetTracks() if v.Type() == pcbnew.PCB_VIA_T}
    pads = list(b.GetPads())
    node = defaultdict(list)
    for t in b.GetTracks():
        if t.Type() != pcbnew.PCB_TRACE_T:
            continue
        for end in (0, 1):
            p = t.GetStart() if end == 0 else t.GetEnd()
            node[(t.GetLayer(), t.GetNetCode(), p.x, p.y)].append((t, end))

    done = []   # (seg1, end1, old1, seg2, end2, old2, new_seg, corner_mm)
    for (layer, net, x, y), ends in node.items():
        if len(ends) != 2 or (x, y) in vias:
            continue
        pt = pcbnew.VECTOR2I(x, y)
        if any(p.GetNetCode() == net and p.IsOnLayer(layer) and p.HitTest(pt) for p in pads):
            continue
        (s1, e1), (s2, e2) = ends
        if s1 is s2:
            continue
        o1 = s1.GetEnd() if e1 == 0 else s1.GetStart()
        o2 = s2.GetEnd() if e2 == 0 else s2.GetStart()
        v1 = (o1.x - x, o1.y - y)
        v2 = (o2.x - x, o2.y - y)
        l1, l2 = math.hypot(*v1), math.hypot(*v2)
        if not l1 or not l2:
            continue
        ang = math.degrees(math.acos(max(-1.0, min(1.0, (v1[0] * v2[0] + v1[1] * v2[1]) / (l1 * l2)))))
        if ang > LIMIT_DEG:
            continue
        d = min(pcbnew.FromMM(cmax), FRACTION * l1, FRACTION * l2)
        if d < pcbnew.FromMM(0.05):
            continue
        p1 = pcbnew.VECTOR2I(int(x + v1[0] / l1 * d), int(y + v1[1] / l1 * d))
        p2 = pcbnew.VECTOR2I(int(x + v2[0] / l2 * d), int(y + v2[1] / l2 * d))
        (s1.SetStart if e1 == 0 else s1.SetEnd)(p1)
        (s2.SetStart if e2 == 0 else s2.SetEnd)(p2)
        n = pcbnew.PCB_TRACK(b)
        n.SetStart(p1)
        n.SetEnd(p2)
        n.SetLayer(layer)
        n.SetNetCode(net)
        n.SetWidth(min(s1.GetWidth(), s2.GetWidth()))
        n.SetLocked(s1.IsLocked() and s2.IsLocked())
        b.Add(n)
        done.append((s1, e1, pt, s2, e2, pt, n, (pcbnew.ToMM(x), pcbnew.ToMM(y))))
    print("chamfered %d corners" % len(done))

    for rnd in range(4):
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        pts, unc, _ = drc_points(b, path)
        new = [p for p in pts if (round(p[0], 2), round(p[1], 2)) not in base_set]
        if not new and unc <= base_unc:
            break
        keep = []
        undone = 0
        for item in done:
            s1, e1, o1, s2, e2, o2, n, (cx, cy) = item
            near = any(math.hypot(px - cx, py - cy) < 1.5 for px, py in new)
            if near or (unc > base_unc and rnd >= 1):
                (s1.SetStart if e1 == 0 else s1.SetEnd)(o1)
                (s2.SetStart if e2 == 0 else s2.SetEnd)(o2)
                b.Remove(n)
                undone += 1
            else:
                keep.append(item)
        done = keep
        print("  round %d: %d new DRC items, %d unconnected -> undid %d chamfers" % (rnd + 1, len(new), unc, undone))
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(path)
    print("kept %d chamfers" % len(done))


if __name__ == "__main__":
    main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else CMAX)
