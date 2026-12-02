"""Power copper: plane split, per-phase pours and stitching vias.

Run after gen_pcb.py, before routing signals:  python3 route_power.py BOARD.kicad_pcb

Stack-up (JLCPCB 4L, 1.6 mm):  F.Cu signal + power pours | In1.Cu solid GND |
In2.Cu +BATT under the power stage, GND under the control section | B.Cu signal + pours.
Every via is placed only after a clearance check against all copper of other nets.
"""
import math, sys
import pcbnew
from gen_pcb import OX, OY, BOARD_W, BOARD_H, PHASE_X

MM = pcbnew.FromMM
POWER_VIA = (0.8, 0.4)    # diameter, drill (mm)
SMALL_VIA = (0.6, 0.3)
HV_CLEAR = 0.6
LV_CLEAR = 0.2

board = None
nets = {}
vias_added = 0


def P(x, y):
    return pcbnew.VECTOR2I(MM(OX + x), MM(OY + y))


def zone(net, layer, pts, priority=0, clearance=0.3, thermal=False):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(nets[net])
    z.SetLocalClearance(MM(clearance))
    z.SetMinThickness(MM(0.25))
    z.SetAssignedPriority(priority)
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL if thermal else pcbnew.ZONE_CONNECTION_FULL)
    z.SetThermalReliefGap(MM(0.3))
    z.SetThermalReliefSpokeWidth(MM(0.5))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in pts:
        ol.Append(MM(OX + x), MM(OY + y))
    board.Add(z)
    return z


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def net_clearance(name):
    n = board.FindNet(name)
    return HV_CLEAR if n and n.GetNetClassName() == "HV" else LV_CLEAR


def copper_items():
    items = []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            items.append((pad.GetNetname(), pad.GetBoundingBox(), pad.IsOnCopperLayer() and pad.GetAttribute() == pcbnew.PAD_ATTRIB_PTH, pad))
    for t in board.GetTracks():
        items.append((t.GetNetname(), t.GetBoundingBox(), isinstance(t, pcbnew.PCB_VIA), t))
    return items


_cache = None


def can_place(net, x, y, d, extra_items=()):
    """True if a through via (all layers) at board mm x,y keeps clearance to other-net copper."""
    global _cache
    if _cache is None:
        _cache = copper_items()
    r = d / 2
    cx, cy = OX + x, OY + y
    if x - r < 0.8 or y - r < 0.8 or x + r > BOARD_W - 0.8 or y + r > BOARD_H - 0.8:
        return False
    for other, bb, _, item in list(_cache) + list(extra_items):
        clr = max(net_clearance(net), net_clearance(other))
        has_hole = isinstance(item, pcbnew.PCB_VIA) or (isinstance(item, pcbnew.PAD) and
                                                         item.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH))
        # same net: just avoid stacking on top of pads of SMD parts (via-in-pad) and other vias
        if other == net:
            clr = 0.15
            if isinstance(item, pcbnew.PAD) and item.GetAttribute() == pcbnew.PAD_ATTRIB_SMD:
                clr = 0.1
        if has_hole:
            clr = max(clr, 0.6)   # hole-to-hole 0.5 mm + margin
        left, top = pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop())
        right, bottom = pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())
        dx = max(left - cx, 0, cx - right)
        dy = max(top - cy, 0, cy - bottom)
        if math.hypot(dx, dy) < r + clr:
            return False
    return True


def via(net, x, y, size=POWER_VIA, check=True):
    global vias_added, _cache
    d, h = size
    if check and not can_place(net, x, y, d):
        return False
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(P(x, y))
    v.SetWidth(MM(d))
    v.SetDrill(MM(h))
    v.SetNet(nets[net])
    board.Add(v)
    vias_added += 1
    if _cache is not None:
        _cache.append((net, v.GetBoundingBox(), True, v))
    return True


def via_grid(net, x0, y0, x1, y1, pitch=1.3, size=POWER_VIA):
    n = 0
    y = y0
    while y <= y1 + 1e-6:
        x = x0
        while x <= x1 + 1e-6:
            n += via(net, x, y, size)
            x += pitch
        y += pitch
    return n


def seg_clear(net, x1, y1, x2, y2, w, skip):
    """Sample a track segment and check clearance to other-net copper (skip = items it may touch)."""
    n = max(2, int(math.hypot(x2 - x1, y2 - y1) / 0.15))
    for i in range(n + 1):
        t = i / n
        x, y = x1 + (x2 - x1) * t, y1 + (y2 - y1) * t
        cx, cy = OX + x, OY + y
        for other, bb, _, item in _cache:
            if other == net or item in skip:
                continue
            clr = max(net_clearance(net), net_clearance(other))
            left, top = pcbnew.ToMM(bb.GetLeft()), pcbnew.ToMM(bb.GetTop())
            right, bottom = pcbnew.ToMM(bb.GetRight()), pcbnew.ToMM(bb.GetBottom())
            dx = max(left - cx, 0, cx - right)
            dy = max(top - cy, 0, cy - bottom)
            if math.hypot(dx, dy) < w / 2 + clr:
                return False
    return True


def track(net, x1, y1, x2, y2, w, layer):
    global _cache
    if _cache is None:
        _cache = copper_items()
    t = pcbnew.PCB_TRACK(board)
    t.SetStart(P(x1, y1))
    t.SetEnd(P(x2, y2))
    t.SetWidth(MM(w))
    t.SetLayer(layer)
    t.SetNet(nets[net])
    board.Add(t)
    _cache.append((net, t.GetBoundingBox(), False, t))


def via_near_pad(pad, size=SMALL_VIA, max_r=2.2):
    """One stitching via next to an SMD pad (GND/+BATT) on the closest free spot."""
    net = pad.GetNetname()
    c = pad.GetPosition()
    cx, cy = pcbnew.ToMM(c.x) - OX, pcbnew.ToMM(c.y) - OY
    bb = pad.GetBoundingBox()
    hw, hh = pcbnew.ToMM(bb.GetWidth()) / 2, pcbnew.ToMM(bb.GetHeight()) / 2
    for dist in (0.55, 0.9, 1.3, 1.8, max_r):
        for ang in range(0, 360, 30):
            a = math.radians(ang)
            # point on a ring just outside the pad rectangle
            x = cx + math.cos(a) * (hw + size[0] / 2 + dist - 0.4)
            y = cy + math.sin(a) * (hh + size[0] / 2 + dist - 0.4)
            w = min(0.5, 2 * min(hw, hh))
            if not can_place(net, x, y, size[0]) or not seg_clear(net, cx, cy, x, y, w, skip=(pad,)):
                continue
            via(net, x, y, size, check=False)
            layer = pcbnew.F_Cu if pad.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu
            track(net, cx, cy, x, y, w, layer)
            return True
    return False


def main(path):
    global board, nets
    board = pcbnew.LoadBoard(path)
    # nets used on one sheet only carry the sheet path ("/Üç fazlı güç katı/SRC_A")
    by_short = {}
    for name, ni in board.GetNetsByName().items():
        by_short.setdefault(str(name).split("/")[-1], ni)
    nets = {}
    for n in ["GND", "+BATT"] + [f"{k}_{ph}" for ph in "ABC" for k in ("SW", "SRC")]:
        if n not in by_short:
            raise SystemExit("net bulunamadı: " + n)
        nets[n] = by_short[n]
    nets.update({str(k): v for k, v in board.GetNetsByName().items()})

    # --- plane split: replace the generated In2 GND plane ---
    for z in list(board.Zones()):
        if z.GetLayer() == pcbnew.In2_Cu:
            board.Remove(z)
    zone("+BATT", pcbnew.In2_Cu, [(0.5, 0.5), (BOARD_W - 0.5, 0.5), (BOARD_W - 0.5, 47.5), (24.5, 47.5),
                                   (24.5, 62.0), (0.5, 62.0)], priority=2, clearance=HV_CLEAR)
    zone("GND", pcbnew.In2_Cu, rect(0.5, 0.5, BOARD_W - 0.5, BOARD_H - 0.5), priority=0)

    # --- per-phase pours (coordinates relative to the phase cell, see PHASE_CELL) ---
    for g, X in PHASE_X.items():
        ph = g[-1]
        sw, src = f"SW_{ph}", f"SRC_{ph}"
        T = lambda pts: [(X + x, y) for x, y in pts]
        bat = rect(11.5, 1.2, 20.5, 11.5)
        # notch at (17.2..19.3, 12..14.2) keeps a channel for the high-side gate pin (G_xH, HV class)
        swp = [(0.8, 3.0), (10.8, 3.0), (10.8, 12.0), (17.2, 12.0), (17.2, 14.3), (19.3, 14.3),
               (19.3, 19.5), (12.4, 19.5), (12.4, 14.8), (0.8, 14.8)]
        srcp = [(11.4, 20.2), (17.2, 20.2), (17.2, 23.0), (15.0, 23.0), (15.0, 28.0), (11.4, 28.0)]
        # shunt GND return pour: as large as the neighbours allow (phase B has the NTC divider
        # to its right), filled with a 0.8/0.4 via grid so the full low-side current reaches In1
        gx = 23.3 if ph == "B" else 25.7
        gndp = [(17.6, 24.4), (23.6 if gx > 24 else gx, 24.4), (23.6 if gx > 24 else gx, 25.5),
                (gx, 25.5), (gx, 28.6), (17.6, 28.6)]
        for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
            zone("+BATT", layer, T(bat), priority=3, clearance=HV_CLEAR)
            zone(sw, layer, T(swp), priority=4, clearance=HV_CLEAR)
            zone(src, layer, T(srcp), priority=4)
            zone("GND", layer, T(gndp), priority=3)
        # vias: +BATT drain field above the high-side FET (to In2 plane, F/B pours)
        via_grid("+BATT", X + 12.3, 2.2, X + 19.8, 5.6)
        # SW: stitch F/B pours between Q_H sources and Q_L drain
        for vx in (12.9, 14.1, 15.3):
            via(sw, X + vx, 13.95)
        via_grid(sw, X + 1.4, 13.5, X + 10.2, 14.2, pitch=1.4)
        # SRC: F/B stitching
        via_grid(src, X + 12.0, 22.0, X + 14.4, 27.6, pitch=1.2)
        # GND return of the shunt -> In1 plane
        via_grid("GND", X + 20.2, 25.0, X + gx - 0.6, 28.0, pitch=1.2)
        # Kelvin taps (exact geometry; tracks enter the net-tie pads from their outer side only)
        tie = {}
        for fp in board.GetFootprints():
            if fp.IsNetTie():
                px = pcbnew.ToMM(fp.GetPosition().x) - OX
                if X < px < X + 36:
                    tie["P" if px - X < 16 else "N"] = fp
        for side, fp in tie.items():
            pads = sorted(fp.Pads(), key=lambda pd: pd.GetPosition().x)
            p1, p2 = pads
            x1 = pcbnew.ToMM(p1.GetPosition().x) - OX
            x2 = pcbnew.ToMM(p2.GetPosition().x) - OX
            yy = pcbnew.ToMM(p1.GetPosition().y) - OY
            n1, n2 = p1.GetNetname(), p2.GetNetname()
            nets.setdefault(n1, board.FindNet(n1))
            nets.setdefault(n2, board.FindNet(n2))
            # shunt pad edge -> left of pad1 -> pad1 centre
            sx = X + (13.04 if side == "P" else 18.96)
            track(n1, sx, 27.4, x1 - 0.5, yy - 0.6, 0.3, pcbnew.F_Cu)
            track(n1, x1 - 0.5, yy - 0.6, x1 - 0.5, yy, 0.3, pcbnew.F_Cu)
            track(n1, x1 - 0.5, yy, x1, yy, 0.3, pcbnew.F_Cu)
            # sense output stub to the right of pad2
            track(n2, x2, yy, x2 + 0.9, yy, 0.2, pcbnew.F_Cu)

    # --- stitching vias next to every SMD pad of GND / +BATT outside the pours ---
    misses = []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetAttribute() != pcbnew.PAD_ATTRIB_SMD or pad.GetNetname() not in ("GND", "+BATT"):
                continue
            if fp.GetReference().startswith(("Q", "NT")):
                continue
            if fp.GetReference().startswith("R") and fp.GetValue().startswith("1mR"):
                continue
            # large pads get two vias
            area = pcbnew.ToMM(pad.GetBoundingBox().GetWidth()) * pcbnew.ToMM(pad.GetBoundingBox().GetHeight())
            ok = via_near_pad(pad)
            if area > 2.5:
                via_near_pad(pad)
            if not ok:
                misses.append("%s.%s" % (fp.GetReference(), pad.GetNumber()))
    board.Save(path)
    print("Güç bakırı: %d zone, %d via eklendi" % (len(list(board.Zones())), vias_added))
    if misses:
        print("Via yeri bulunamayan pedler (elle bağlanacak):", ", ".join(misses))


if __name__ == "__main__":
    main(sys.argv[1])
