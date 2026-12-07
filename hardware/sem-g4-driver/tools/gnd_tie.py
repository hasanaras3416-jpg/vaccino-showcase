"""Tie GND pour pieces that carry a GND pad but are cut off from the main pour.

stitch_gnd.py joins pour islands with vias wherever a piece lies over the main pour on the other
layer.  A small piece fenced in by signal tracks on both layers (e.g. the GND via of a crystal load
capacitor or of a decoupling capacitor) has no such spot, so the pad would float.  For each such
group this script routes a 0.25 mm GND track (F.Cu / B.Cu, vias allowed) from the pad to the
nearest GND via or THT pad of the main group, using the clearance-aware grid of pair_route.py.

Usage: python3 gnd_tie.py BOARD.kicad_pcb
"""
import math
import os
import sys
import numpy as np
import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pair_route as pr


def groups(b, gnd):
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    pc = []
    for z in b.Zones():
        if z.GetNetCode() != gnd or z.GetIsRuleArea():
            continue
        for lay in z.GetLayerSet().Seq():
            fp = z.GetFilledPolysList(lay)
            for i in range(fp.OutlineCount()):
                pc.append((lay, fp.Outline(i)))
    par = list(range(len(pc)))

    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a

    def join(hs):
        for h in hs[1:]:
            par[find(h)] = find(hs[0])
    vias = [v for v in b.GetTracks() if v.Type() == pcbnew.PCB_VIA_T and v.GetNetCode() == gnd]
    pads = [p for p in b.GetPads() if p.GetNetCode() == gnd]
    for v in vias:
        join([k for k, (l, o) in enumerate(pc) if o.PointInside(v.GetPosition())])
    for p in pads:
        join([k for k, (l, o) in enumerate(pc) if p.IsOnLayer(l) and o.PointInside(p.GetPosition())])
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_TRACE_T and t.GetNetCode() == gnd:
            join([k for k, (l, o) in enumerate(pc)
                  if l == t.GetLayer() and (o.PointInside(t.GetStart()) or o.PointInside(t.GetEnd()))])
    gr = {}
    for k in range(len(pc)):
        gr.setdefault(find(k), []).append(k)
    main = max(gr.values(), key=lambda ks: sum(pc[k][1].Area() for k in ks))

    def members(ks, items, on_layer):
        return [it for it in items if any(on_layer(it, pc[k][0]) and pc[k][1].PointInside(it.GetPosition()) for k in ks)]
    pad_on = lambda p, l: p.IsOnLayer(l)
    any_on = lambda v, l: True
    out = []
    for ks in gr.values():
        if ks is main:
            continue
        gp = members(ks, pads, pad_on)
        if gp:
            out.append(gp)
    targets = members(main, vias, any_on) + [p for p in members(main, pads, pad_on)
                                             if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH]
    return out, targets


def main(path):
    b = pcbnew.LoadBoard(path)
    gnd = b.FindNet("GND").GetNetCode()
    isolated, targets = groups(b, gnd)
    tied = 0
    for gp in isolated:
        p = gp[0]
        sx, sy = pr.mm(p.GetPosition().x), pr.mm(p.GetPosition().y)
        g = pr.Grid(b)
        blk = {l: g.blocked({"GND"}, pr.W / 2, l) for l in (pcbnew.F_Cu, pcbnew.B_Cu)}
        vok = g.via_ok({"GND"})
        sl = pcbnew.F_Cu if p.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
        s = g.cell(sx, sy)
        for l in blk:
            blk[l][s[0] - 2:s[0] + 3, s[1] - 2:s[1] + 3] = False
        near = sorted(targets, key=lambda t: math.hypot(pr.mm(t.GetPosition().x) - sx, pr.mm(t.GetPosition().y) - sy))
        done = False
        for t in near[:12]:
            tx, ty = pr.mm(t.GetPosition().x), pr.mm(t.GetPosition().y)
            e = g.cell(tx, ty)
            path_ = pr.astar2(blk, vok, (s[0], s[1], sl), (e[0], e[1], sl))
            if path_:
                pr.emit(b, "GND", g, path_, head=(sx, sy), tail=(tx, ty))
                tied += 1
                done = True
                print("gnd_tie: %s-%s ana GND'ye bağlandı (%.1f, %.1f) -> (%.1f, %.1f)" %
                      (p.GetParent().GetReference(), p.GetNumber(), sx - 50, sy - 50, tx - 50, ty - 50))
                break
        if not done:
            print("gnd_tie: UYARI: %s-%s bağlanamadı" % (p.GetParent().GetReference(), p.GetNumber()))
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.Save(path)
    print("gnd_tie: %d ayrık GND grubu bağlandı, %d kaldı" % (tied, len(isolated) - tied))


if __name__ == "__main__":
    main(sys.argv[1])
    sys.stdout.flush()
    os._exit(0)
