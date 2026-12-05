"""Post-route clean-up, checked against KiCad's own DRC.

1. Track segments narrower than MIN_W (the router's short neck-downs at pin entries) are widened
   to MIN_W; any widening that creates a DRC violation is undone.
2. Vias and track segments that DRC reports as dangling are removed when that does not open a
   connection.
Usage: python3 cleanup_pcb.py BOARD.kicad_pcb
"""
import math
import os
import re
import sys
import tempfile
import pcbnew

MIN_W = 0.2


def drc(board):
    rep = tempfile.mktemp(suffix=".txt")
    pcbnew.WriteDRCReport(board, rep, pcbnew.EDA_UNITS_MILLIMETRES, True)
    txt = open(rep).read()
    os.remove(rep)
    items = []
    for block in txt.split("\n[")[1:]:
        kind = block.split("]")[0]
        pts = [(float(x), float(y)) for x, y in re.findall(r"@\(([-\d.]+) mm, ([-\d.]+) mm\)", block)]
        items.append((kind, pts))
    return items


def near(t, pts, tol=0.05):
    for x, y in pts:
        p = pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))
        if t.HitTest(p, pcbnew.FromMM(tol)):
            return True
    return False


_keep = []   # removed SWIG items stay referenced (KiCad 7 frees them twice otherwise)


EDGE = 0.5   # board setup copper-to-edge clearance


def edge_vias(b):
    """Move vias the router left closer than EDGE to the board edge inwards (with their track ends);
    a move that creates any new DRC item is undone."""
    bb = b.GetBoardEdgesBoundingBox()
    L, T, R, B = (pcbnew.ToMM(v) for v in (bb.GetLeft(), bb.GetTop(), bb.GetRight(), bb.GetBottom()))
    moved = 0
    for v in [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and not t.IsLocked()]:
        x, y = pcbnew.ToMM(v.GetPosition().x), pcbnew.ToMM(v.GetPosition().y)
        r = pcbnew.ToMM(v.GetWidth()) / 2 + EDGE + 0.05
        nx, ny = min(max(x, L + r), R - r), min(max(y, T + r), B - r)
        if (nx, ny) == (x, y):
            continue
        old = v.GetPosition()
        new = pcbnew.VECTOR2I(pcbnew.FromMM(nx), pcbnew.FromMM(ny))
        ends = []
        for t in b.GetTracks():
            if t.Type() != pcbnew.PCB_TRACE_T or t.GetNetCode() != v.GetNetCode():
                continue
            for get, put in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
                if get() == old:
                    ends.append(put)
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        before = {(k, tuple(p)) for k, p in drc(b) if k != "copper_edge_clearance"}
        v.SetPosition(new)
        for put in ends:
            put(new)
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        after = {(k, tuple(p)) for k, p in drc(b) if k != "copper_edge_clearance"}
        if after - before:
            v.SetPosition(old)
            for put in ends:
                put(old)
        else:
            moved += 1
    print("cleanup: moved %d vias away from the board edge" % moved)


def _pt(v):
    return (v.x, v.y)


def redraw_necks(b):
    """The router squeezes a track past an obstacle by narrowing it for a few tenths of a mm.  Each
    chain of such narrow segments is replaced by a straight or 45-degree path of MIN_W between the
    chain's two ends; a path is kept only if DRC finds nothing new."""
    w = pcbnew.FromMM(MIN_W)
    fixed = 0
    done = set()
    for seed in [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and t.GetWidth() < w - 10]:
        if seed.IsLocked():
            continue
        same = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and t.GetNetCode() == seed.GetNetCode()
                and t.GetLayer() == seed.GetLayer()]
        key = lambda t: (_pt(t.GetStart()), _pt(t.GetEnd()), t.GetWidth())   # SWIG proxies differ per lookup
        if key(seed) in done:
            continue
        chain, grow = [t for t in same if key(t) == key(seed)][:1], True
        while grow:
            grow = False
            keys = {key(t) for t in chain}
            pts = {p for t in chain for p in (_pt(t.GetStart()), _pt(t.GetEnd()))}
            for t in same:
                if key(t) not in keys and t.GetWidth() <= w + 10 and ({_pt(t.GetStart()), _pt(t.GetEnd())} & pts):
                    chain.append(t)
                    keys.add(key(t))
                    grow = True
        for t in chain:
            done.add(key(t))
        cnt = {}
        for t in chain:
            for p in (_pt(t.GetStart()), _pt(t.GetEnd())):
                cnt[p] = cnt.get(p, 0) + 1
        ends = [p for p, k in cnt.items() if k == 1]
        if len(ends) != 2:
            continue
        (ax, ay), (bx, by) = ends
        dx, dy = bx - ax, by - ay
        s = lambda v: (v > 0) - (v < 0)
        d = min(abs(dx), abs(dy))
        paths = [[(ax, ay), (bx, by)],
                 [(ax, ay), (ax + s(dx) * d, ay + s(dy) * d), (bx, by)],     # 45 deg first
                 [(ax, ay), (bx - s(dx) * d, by - s(dy) * d), (bx, by)]]    # straight first
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
        b.BuildConnectivity()
        base_unc = b.GetConnectivity().GetUnconnectedCount(True)
        before = {(k, tuple(p)) for k, p in drc(b)}
        for t in chain:
            b.Remove(t)
            _keep.append(t)
        ok = False
        for path in paths:
            new = []
            for (x0, y0), (x1, y1) in zip(path, path[1:]):
                if (x0, y0) == (x1, y1):
                    continue
                t = pcbnew.PCB_TRACK(b)
                t.SetStart(pcbnew.VECTOR2I(int(x0), int(y0)))
                t.SetEnd(pcbnew.VECTOR2I(int(x1), int(y1)))
                t.SetWidth(w)
                t.SetLayer(seed.GetLayer())
                t.SetNetCode(seed.GetNetCode())
                b.Add(t)
                new.append(t)
            pcbnew.ZONE_FILLER(b).Fill(b.Zones())
            b.BuildConnectivity()
            after = {(k, tuple(p)) for k, p in drc(b)}
            if not (after - before) and b.GetConnectivity().GetUnconnectedCount(True) <= base_unc:
                ok = True
                break
            for t in new:
                b.Remove(t)
                _keep.append(t)
        if ok:
            fixed += 1
        elif os.environ.get("CLEANUP_DEBUG"):
            print("  neck %s: new DRC items %s" % (seed.GetNetname(), sorted(after - before)[:3]))
        else:
            for t in chain:
                b.Add(t)
    return fixed


def main(path):
    b = pcbnew.LoadBoard(path)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    edge_vias(b)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    before = {(k, tuple(p)) for k, p in drc(b)}
    # 1. widen
    thin = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and t.GetWidth() < pcbnew.FromMM(MIN_W) - 10]
    old_w = {id(t): t.GetWidth() for t in thin}
    for t in thin:
        t.SetWidth(pcbnew.FromMM(MIN_W))
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    new = [(k, p) for k, p in drc(b) if (k, tuple(p)) not in before and k in ("clearance", "hole_clearance",
                                                                            "solder_mask_bridge")]
    undone = 0
    for t in thin:
        if any(near(t, p) for _, p in new):
            t.SetWidth(old_w[id(t)])
            undone += 1
    print("cleanup: widened %d thin segments to %.2f mm (%d kept narrow for clearance)"
          % (len(thin) - undone, MIN_W, undone))
    if undone:
        print("cleanup: re-drew %d narrow neck(s) at %.2f mm" % (redraw_necks(b), MIN_W))
    # 2. dangling vias / tracks
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.BuildConnectivity()
    base = b.GetConnectivity().GetUnconnectedCount(True)
    dang = [p for k, p in drc(b) if k in ("via_dangling", "track_dangling")]
    removed = 0
    for pts in dang:
        for it in list(b.GetTracks()):
            if it.IsLocked() or not near(it, pts[:1], 0.01):
                continue
            b.Remove(it)
            b.BuildConnectivity()
            if b.GetConnectivity().GetUnconnectedCount(True) > base:
                b.Add(it)
                b.BuildConnectivity()
            else:
                _keep.append(it)
                removed += 1
            break
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(path)
    print("cleanup: removed %d dangling vias/segments" % removed)


if __name__ == "__main__":
    main(sys.argv[1])
    sys.stdout.flush()
    os._exit(0)
