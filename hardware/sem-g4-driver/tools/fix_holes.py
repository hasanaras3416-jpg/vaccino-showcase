"""Fix drilled holes closer than the fab's hole-to-hole limit: push vias away from through-hole
pads, then push apart vias whose drilled holes are closer than the fab's hole-to-hole limit.

Freerouting knows copper clearances but not the drill-to-drill rule (0.5 mm at JLCPCB), so a
few signal vias end up 0.45-0.49 mm apart.  Each offending pair is moved apart along the line
joining them (a few hundredths of a millimetre) and the track ends sitting on the via follow.
Locked (power) vias are not moved.  Usage: python3 fix_holes.py BOARD.kicad_pcb [min_mm]
"""
import math
import sys
import pcbnew


def push_from_pth(b, min_gap, margin=0.01):
    """Move a via that is drilled too close to a through-hole pad away from that pad (along the
    line joining them) until the drill-to-drill gap is met; its track ends follow."""
    pth = [p for p in b.GetPads() if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)]
    tracks = [t for t in b.GetTracks() if t.Type() != pcbnew.PCB_VIA_T]
    moved = 0
    for v in [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]:
        if v.IsLocked():
            continue
        for p in pth:
            vp, pp = v.GetPosition(), p.GetPosition()
            dx, dy = pcbnew.ToMM(vp.x - pp.x), pcbnew.ToMM(vp.y - pp.y)
            d = math.hypot(dx, dy)
            lim = (pcbnew.ToMM(p.GetDrillSize().x) + pcbnew.ToMM(v.GetDrill())) / 2 + min_gap
            if d < 1e-6 or d >= lim - 0.0005:
                continue
            step = lim + margin - d
            new = pcbnew.VECTOR2I(vp.x + pcbnew.FromMM(dx / d * step), vp.y + pcbnew.FromMM(dy / d * step))
            for t in tracks:
                if t.GetNetCode() != v.GetNetCode():
                    continue
                if (t.GetStart() - vp).EuclideanNorm() < 2000:
                    t.SetStart(new)
                if (t.GetEnd() - vp).EuclideanNorm() < 2000:
                    t.SetEnd(new)
            v.SetPosition(new)
            moved += 1
    return moved


def main(path, min_gap=0.5, margin=0.003, rounds=6):
    b = pcbnew.LoadBoard(path)
    print("fix_holes: %d vias pushed away from through-hole pads" % push_from_pth(b, min_gap))
    moved = 0
    for _ in range(rounds):
        vias = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
        tracks = [t for t in b.GetTracks() if t.Type() != pcbnew.PCB_VIA_T]
        bad = 0
        for i, a in enumerate(vias):
            pa = a.GetPosition()
            for c in vias[i + 1:]:
                pc = c.GetPosition()
                dx, dy = pcbnew.ToMM(pc.x - pa.x), pcbnew.ToMM(pc.y - pa.y)
                d = math.hypot(dx, dy)
                lim = (pcbnew.ToMM(a.GetDrill()) + pcbnew.ToMM(c.GetDrill())) / 2 + min_gap
                if d >= lim - 0.0005 or d < 1e-6:   # KiCad DRC allows 0.4995
                    continue
                need = lim + margin
                bad += 1
                ux, uy = dx / d, dy / d
                movers = [v for v in (a, c) if not v.IsLocked()]
                if not movers:
                    print("WARN: locked vias too close at", pcbnew.ToMM(pa))
                    continue
                step = (need - d) / len(movers)
                for v in movers:
                    sgn = -1 if v is a else 1
                    old = v.GetPosition()
                    new = pcbnew.VECTOR2I(old.x + pcbnew.FromMM(sgn * ux * step),
                                          old.y + pcbnew.FromMM(sgn * uy * step))
                    for t in tracks:
                        if t.GetNetCode() != v.GetNetCode():
                            continue
                        if t.GetStart() == old:
                            t.SetStart(new)
                        if t.GetEnd() == old:
                            t.SetEnd(new)
                    v.SetPosition(new)
                    moved += 1
                pa = a.GetPosition()
        if not bad:
            break
    b.Save(path)
    print("fix_holes: %d via moves" % moved)


if __name__ == "__main__":
    import os
    main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 0.5)
    sys.stdout.flush()
    os._exit(0)                # skip GC of removed SWIG objects (board is already saved)
