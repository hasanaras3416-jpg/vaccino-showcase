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
MIN_ISLAND = 10.0 # mm^2: padless pour islands smaller than this are not stitched (zone filler removes them)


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
    # second pass: pour islands the 3 mm grid missed (e.g. the copper inside the LQFP-100 ring, where
    # the bottom layer is busy) get one via on a 0.25 mm search grid
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    extra = 0
    for z in zf + zb:
        other = zb if z in zf else zf
        polys = z.GetFilledPolysList(z.GetLayer())
        for i in range(polys.OutlineCount()):
            outline = polys.Outline(i)
            if outline.Area() < pcbnew.FromMM(1.5) ** 2:
                continue
            if any(outline.PointInside(pcbnew.VECTOR2I(pcbnew.FromMM(vx), pcbnew.FromMM(vy))) for vx, vy in vias):
                continue
            ob = outline.BBox()
            done = False
            yy = pcbnew.ToMM(ob.GetTop())
            while yy <= pcbnew.ToMM(ob.GetBottom()) and not done:
                xx = pcbnew.ToMM(ob.GetLeft())
                while xx <= pcbnew.ToMM(ob.GetRight()) and not done:
                    if (all(math.hypot(xx - hx, yy - hy) - (hd + VIA[1]) / 2 >= 0.6 for hx, hy, hd in holes)
                            and covered([z], xx, yy) and covered(other, xx, yy)):
                        v = pcbnew.PCB_VIA(b)
                        v.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(xx), pcbnew.FromMM(yy)))
                        v.SetWidth(pcbnew.FromMM(VIA[0]))
                        v.SetDrill(pcbnew.FromMM(VIA[1]))
                        v.SetNet(gnd)
                        b.Add(v)
                        vias.append((xx, yy))
                        holes.append((xx, yy, VIA[1]))
                        extra += 1
                        done = True
                    xx += 0.25
                yy += 0.25
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())

    # third pass: groups of pour pieces that are tied to each other but not to the main pour (the
    # LQFP island and its bottom spokes can end up fenced in by signal tracks on both layers).  Pieces
    # are joined by GND vias and THT pads; for each group that is not the largest, look for a spot where
    # one of its pieces lies over a piece of the main group on the other layer and drop a via there.
    def pieces():
        out = []
        for z in zf + zb:
            fp = z.GetFilledPolysList(z.GetLayer())
            for i in range(fp.OutlineCount()):
                out.append((z.GetLayer(), fp.Outline(i)))
        return out
    joins = [v.GetPosition() for v in b.GetTracks() if v.Type() == pcbnew.PCB_VIA_T and v.GetNetCode() == gnd.GetNetCode()]
    joins += [p.GetPosition() for p in b.GetPads()
              if p.GetNetCode() == gnd.GetNetCode() and p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
    pc = pieces()
    par = list(range(len(pc)))

    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    for pt in joins:
        hit = [k for k, (_, o) in enumerate(pc) if o.PointInside(pt)]
        for h in hit[1:]:
            par[find(h)] = find(hit[0])
    groups = {}
    for k in range(len(pc)):
        groups.setdefault(find(k), []).append(k)
    main_g = max(groups.values(), key=lambda ks: sum(pc[k][1].Area() for k in ks))
    bridged = 0
    for ks in groups.values():
        has_pad = any(p.IsOnLayer(pc[k][0]) and pc[k][1].PointInside(p.GetPosition())
                      for k in ks for p in b.GetPads() if p.GetNetCode() == gnd.GetNetCode())
        # a group that carries a GND pad must reach the main pour whatever its size (e.g. a crystal
        # load cap or a decoupling cap whose GND via lands in a small piece); padless leftovers
        # below 100 mm^2 are not worth a via
        if ks is main_g or (not has_pad and sum(pc[k][1].Area() for k in ks) < pcbnew.FromMM(20) ** 2 / 4):
            continue
        done = False
        for k in ks:
            lay, o = pc[k]
            mains = [pc[m][1] for m in main_g if pc[m][0] != lay]
            ob = o.BBox()
            yy = pcbnew.ToMM(ob.GetTop())
            while yy <= pcbnew.ToMM(ob.GetBottom()) and not done:
                xx = pcbnew.ToMM(ob.GetLeft())
                while xx <= pcbnew.ToMM(ob.GetRight()) and not done:
                    ring = [(xx, yy)] + [(xx + r * math.cos(a), yy + r * math.sin(a))
                                         for a in [j * math.pi / 4 for j in range(8)]]
                    if (all(o.PointInside(pcbnew.VECTOR2I(pcbnew.FromMM(px), pcbnew.FromMM(py))) for px, py in ring)
                            and any(all(m.PointInside(pcbnew.VECTOR2I(pcbnew.FromMM(px), pcbnew.FromMM(py)))
                                        for px, py in ring) for m in mains)
                            and all(math.hypot(xx - hx, yy - hy) - (hd + VIA[1]) / 2 >= 0.6 for hx, hy, hd in holes)):
                        v = pcbnew.PCB_VIA(b)
                        v.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(xx), pcbnew.FromMM(yy)))
                        v.SetWidth(pcbnew.FromMM(VIA[0]))
                        v.SetDrill(pcbnew.FromMM(VIA[1]))
                        v.SetNet(gnd)
                        b.Add(v)
                        holes.append((xx, yy, VIA[1]))
                        bridged += 1
                        done = True
                    xx += 0.25
                yy += 0.25
            if done:
                break
        if not done:
            bb = pc[ks[0]][1].BBox()
            print("stitch_gnd: UYARI: GND bölgesi ana döküme bağlanamadı, (%.1f, %.1f) mm" %
                  (pcbnew.ToMM(bb.GetCenter().x), pcbnew.ToMM(bb.GetCenter().y)))
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())

    # fourth pass (rev 0.3.1, dış inceleme): pour islands that carry no pad and no track are only
    # "fed" by the stitch vias above.  A small one (< MIN_ISLAND) does nothing useful but adds a
    # sliver of copper with tight clearances, so its vias are removed and the zone filler drops the
    # island.  A larger padless island that hangs on a single via gets a second one.
    pruned, doubled = 0, 0
    loose = lambda v: not any(t.Type() == pcbnew.PCB_TRACE_T and t.GetNetCode() == gnd.GetNetCode()
                              and (t.GetStart() == v.GetPosition() or t.GetEnd() == v.GetPosition())
                              for t in b.GetTracks())
    gpads = [p for p in b.GetPads() if p.GetNetCode() == gnd.GetNetCode()]
    gtrk = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and t.GetNetCode() == gnd.GetNetCode()]

    def padless(lay, o):
        return (not any(p.IsOnLayer(lay) and o.PointInside(p.GetPosition()) for p in gpads)
                and not any(t.GetLayer() == lay and (o.PointInside(t.GetStart()) or o.PointInside(t.GetEnd()))
                            for t in gtrk))
    for _ in range(4):
        gv = [v for v in b.GetTracks() if v.Type() == pcbnew.PCB_VIA_T and v.GetNetCode() == gnd.GetNetCode() and loose(v)]
        kill = []
        for lay, o in pieces():
            if o.Area() >= pcbnew.FromMM(1) ** 2 * MIN_ISLAND or not padless(lay, o):
                continue
            kill += [v for v in gv if o.PointInside(v.GetPosition()) and v not in kill]
        if not kill:
            break
        for v in kill:
            b.Remove(v)
        pruned += len(kill)
        pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    holes = [(pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y), pcbnew.ToMM(p.GetDrillSize().x))
             for p in b.GetPads() if p.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)]
    holes += [(pcbnew.ToMM(v.GetPosition().x), pcbnew.ToMM(v.GetPosition().y), pcbnew.ToMM(v.GetDrill()))
              for v in b.GetTracks() if v.Type() == pcbnew.PCB_VIA_T]
    gv = [v for v in b.GetTracks() if v.Type() == pcbnew.PCB_VIA_T and v.GetNetCode() == gnd.GetNetCode()]
    for lay, o in pieces():
        if not padless(lay, o):
            continue
        inside = [v for v in gv if o.PointInside(v.GetPosition())]
        if len(inside) != 1:
            continue
        v0 = (pcbnew.ToMM(inside[0].GetPosition().x), pcbnew.ToMM(inside[0].GetPosition().y))
        others = [pc2 for l2, pc2 in pieces() if l2 != lay]
        ob = o.BBox()
        done = False
        yy = pcbnew.ToMM(ob.GetTop())
        while yy <= pcbnew.ToMM(ob.GetBottom()) and not done:
            xx = pcbnew.ToMM(ob.GetLeft())
            while xx <= pcbnew.ToMM(ob.GetRight()) and not done:
                ring = [(xx, yy)] + [(xx + r * math.cos(a), yy + r * math.sin(a)) for a in [j * math.pi / 4 for j in range(8)]]
                inr = lambda poly: all(poly.PointInside(pcbnew.VECTOR2I(pcbnew.FromMM(px), pcbnew.FromMM(py))) for px, py in ring)
                if (math.hypot(xx - v0[0], yy - v0[1]) >= 2.0 and inr(o) and any(inr(m) for m in others)
                        and all(math.hypot(xx - hx, yy - hy) - (hd + VIA[1]) / 2 >= 0.6 for hx, hy, hd in holes)):
                    v = pcbnew.PCB_VIA(b)
                    v.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(xx), pcbnew.FromMM(yy)))
                    v.SetWidth(pcbnew.FromMM(VIA[0]))
                    v.SetDrill(pcbnew.FromMM(VIA[1]))
                    v.SetNet(gnd)
                    b.Add(v)
                    holes.append((xx, yy, VIA[1]))
                    doubled += 1
                    done = True
                xx += 0.25
            yy += 0.25
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(path)
    print("stitch_gnd: %d GND stitching vias (+%d for islands, +%d bridges, -%d on small padless islands, +%d second vias)"
          % (added, extra, bridged, pruned, doubled))


if __name__ == "__main__":
    main(sys.argv[1])
    sys.stdout.flush()
    os._exit(0)
