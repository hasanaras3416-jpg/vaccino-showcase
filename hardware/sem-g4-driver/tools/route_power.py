"""Power copper for the 2-layer rev 0.3 board: GND pours, +BATT band and fingers, phase pours,
Kelvin taps and stitching vias.

Run after gen_pcb.py, before routing signals:  python3 route_power.py BOARD.kicad_pcb

B.Cu: GND pour over the whole board + a +BATT band under the heatsink bar that reaches every
high-side drain pin (TO-220 middle pin) from behind, and +BATT fingers down to the DC-link caps.
F.Cu: per phase a SW pour (high-side source, low-side drain, phase lug) and a SRC pour (low-side
source to the shunt); GND pour in every free area.  Every via is placed only after a clearance
check against all copper of other nets.
"""
import math, sys
import pcbnew
from gen_pcb import OX, OY, BOARD_W, BOARD_H, PHASE_X, FINGERS, CELL_W, BULK_Y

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


def keepout(layer, pts, tracks=True, vias=False, pour=False):
    """Rule area on one layer (exported to Freerouting as a keepout)."""
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    z.SetLayer(layer)
    z.SetDoNotAllowTracks(tracks)
    z.SetDoNotAllowVias(vias)
    z.SetDoNotAllowCopperPour(pour)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(False)
    ol = z.Outline()
    ol.NewOutline()
    for x, y in pts:
        ol.Append(MM(OX + x), MM(OY + y))
    board.Add(z)
    return z


HOLE_KEEPOUT_R = 4.0   # mm: M3 screw head 5.5 mm, washer 7 mm, plus margin


def hole_ring(fp, r=HOLE_KEEPOUT_R, n=24):
    cx, cy = pcbnew.ToMM(fp.GetPosition().x) - OX, pcbnew.ToMM(fp.GetPosition().y) - OY
    return [(cx + r * math.cos(2 * math.pi * k / n), cy + r * math.sin(2 * math.pi * k / n)) for k in range(n)]


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def net_clearance(name):
    n = board.FindNet(name)
    cls = n.GetNetClassName() if n else ""
    return HV_CLEAR if cls == "HV" else (0.25 if cls == "Power" else LV_CLEAR)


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


def in_zone(net, layer, x, y):
    pt = pcbnew.VECTOR2I(MM(OX + x), MM(OY + y))
    return any(z.GetNetname() == net and z.GetLayer() == layer and z.Outline().Contains(pt)
               for z in board.Zones() if not z.GetIsRuleArea())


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
            if net == "+BATT" and not in_zone("+BATT", pcbnew.B_Cu, x, y):
                continue   # a via with +BATT copper on one layer only would dangle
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
    for n in ["GND", "+BATT"] + [f"{k}_{ph}" for ph in "ABC" for k in ("SW", "SRC")]:  # noqa
        if n not in by_short:
            raise SystemExit("net bulunamadı: " + n)
        nets[n] = by_short[n]
    nets.update({str(k): v for k, v in board.GetNetsByName().items()})

    # --- GND pours on both layers (lowest priority: fill whatever is left) ---
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        zone("GND", layer, rect(0.5, 0.5, BOARD_W - 0.5, BOARD_H - 0.5), priority=0)

    # --- board edge: no tracks or vias within 0.75 mm (the router only keeps its 0.2 mm default
    #     clearance to the outline; the board rule is 0.5 mm copper-to-edge) ---
    E = 0.75
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        for r in (rect(0, 0, BOARD_W, E), rect(0, BOARD_H - E, BOARD_W, BOARD_H),
                  rect(0, E, E, BOARD_H - E), rect(BOARD_W - E, E, BOARD_W, BOARD_H - E)):
            keepout(layer, r, tracks=True, vias=True)

    # --- B.Cu +BATT: band under the bar (reaches the drain pins at y 12 from behind), the BAT+
    #     lug, and one finger per DC-link capacitor ---
    band = [(0.6, 0.6), (102.0, 0.6), (102.0, 12.6), (13.4, 12.6), (13.4, 19.0), (0.6, 19.0)]
    zone("+BATT", pcbnew.B_Cu, band, priority=2, clearance=HV_CLEAR)
    for f in FINGERS:
        zone("+BATT", pcbnew.B_Cu, rect(f - 1.15, 12.0, f + 1.15, BULK_Y + 1.35), priority=2, clearance=HV_CLEAR)

    # --- F.Cu per-phase pours (coordinates relative to the cell, see gen_pcb.PHASE_CELL) ---
    for g, X in PHASE_X.items():
        ph = g[-1]
        sw, src = f"SW_{ph}", f"SRC_{ph}"
        T = lambda pts: [(X + x, y) for x, y in pts]
        # SW: tongue on the high-side source pin, tongue on the low-side drain pin, joined below
        # the low-side gate pin; the phase lug sits in the middle
        # (rev 0.3.1: a lobe at the bottom left carries the snubber resistor's SW pad)
        swp = [(6.5, 10.4), (9.0, 10.4), (9.0, 14.0), (16.1, 14.0), (16.1, 10.4), (18.0, 10.4),
               (18.0, 26.0), (8.4, 26.0), (8.4, 28.9), (6.5, 28.9)]
        # SRC: low-side source pin down to the upper (SRC) pad of the vertical shunt
        srcp = [(18.7, 10.4), (21.0, 10.4), (21.0, 13.6), (23.3, 13.6), (23.3, 22.9), (18.7, 22.9)]
        zone(sw, pcbnew.F_Cu, T(swp), priority=3, clearance=HV_CLEAR)
        zone(src, pcbnew.F_Cu, T(srcp), priority=3)
        # shunt return: GND vias beside and below the lower shunt pad (left of the +BATT finger)
        via_grid("GND", X + 19.6, 29.6, X + 22.1, 31.0, pitch=1.2)
        for vy in (26.9, 28.1):
            via("GND", X + 19.25, vy, SMALL_VIA)
        # snubber capacitor SRC pad -> SRC pour (between the SW pour and the shunt return vias)
        for (x1, y1), (x2, y2) in zip([(15.26, 27.8), (18.35, 27.8), (18.35, 23.0)],
                                      [(18.35, 27.8), (18.35, 23.0), (19.3, 22.4)]):
            track(src, X + x1, y1, X + x2, y2, 0.6, pcbnew.F_Cu)
        # Kelvin taps: from the inner edge of each shunt pad to pad 1 of its net tie
        shunt = tie_p = tie_n = None
        for fp in board.GetFootprints():
            px = pcbnew.ToMM(fp.GetPosition().x) - OX
            if not (X < px < X + CELL_W):
                continue
            if fp.GetReference().startswith("R") and fp.GetValue().startswith("5mR"):
                shunt = fp
            elif fp.IsNetTie():
                py = pcbnew.ToMM(fp.GetPosition().y) - OY
                if py < 25:
                    tie_p = fp
                else:
                    tie_n = fp
        for tie in (tie_p, tie_n):
            p1 = [pd for pd in tie.Pads() if pd.GetNumber() == "1"][0]
            p2 = [pd for pd in tie.Pads() if pd.GetNumber() == "2"][0]
            sp = [pd for pd in shunt.Pads() if pd.GetNetname() == p1.GetNetname()][0]
            sx, sy = pcbnew.ToMM(sp.GetPosition().x) - OX, pcbnew.ToMM(sp.GetPosition().y) - OY
            tx, ty = pcbnew.ToMM(p1.GetPosition().x) - OX, pcbnew.ToMM(p1.GetPosition().y) - OY
            n1, n2 = p1.GetNetname(), p2.GetNetname()
            nets.setdefault(n1, board.FindNet(n1))
            nets.setdefault(n2, board.FindNet(n2))
            track(n1, sx + 1.2, sy, tx - 0.4, sy, 0.3, pcbnew.F_Cu)
            track(n1, tx - 0.4, sy, tx - 0.4, ty, 0.3, pcbnew.F_Cu)
            track(n1, tx - 0.4, ty, tx, ty, 0.3, pcbnew.F_Cu)
            x2 = pcbnew.ToMM(p2.GetPosition().x) - OX
            track(n2, x2, ty, x2 + 0.9, ty, 0.25, pcbnew.F_Cu)
            # the tie's copper bridge is a graphic polygon the router cannot see: keep pours and
            # other tracks off it (the Kelvin tracks leave from the pad centres, outside this box)
            mx = (tx + x2) / 2
            keepout(pcbnew.F_Cu, rect(mx - 0.8, ty - 0.55, mx + 0.8, ty + 0.55), tracks=False, pour=True)
            keepout(pcbnew.F_Cu, rect(mx - 0.3, ty - 0.3, mx + 0.3, ty + 0.3), tracks=True)

    # --- MCU: GND island under the LQFP body; every VSS pin gets a short track inwards to it, and
    #     the island has vias to the bottom GND pour (fine-pitch pins cannot be reached by a pour) ---
    # M3 mounting holes are bare (NPTH): keep all copper 4 mm from the centre on both sides, so the
    # screw head / washer / standoff (and the heatsink-bar screws) sit on bare laminate instead of
    # bridging +BATT on the bottom to GND on the top through the solder mask (dış DFM denetimi)
    for fp in board.GetFootprints():
        if fp.GetReference().startswith("H") and str(fp.GetFPID().GetLibItemName()).startswith("MountingHole"):
            for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
                keepout(layer, hole_ring(fp), tracks=True, vias=True, pour=True)
    for fp in board.GetFootprints():
        if fp.GetValue() != "STM32F407VGT6":
            continue
        cx, cy = pcbnew.ToMM(fp.GetPosition().x) - OX, pcbnew.ToMM(fp.GetPosition().y) - OY
        # island 5.8 mm, foreign tracks kept out to 5.6 mm: the 0.2 mm band left over is narrower
        # than the pour's minimum width, so no loose sliver of the island can form there
        zone("GND", pcbnew.F_Cu, rect(cx - 5.8, cy - 5.8, cx + 5.8, cy + 5.8), priority=1)
        keepout(pcbnew.F_Cu, rect(cx - 5.6, cy - 5.6, cx + 5.6, cy + 5.6), tracks=True)
        # no pour between the pins: the 0.5 mm pitch leaves only slivers that end up unconnected
        R, I = 9.5, 5.8
        for r in (rect(cx - R, cy - R, cx + R, cy - I), rect(cx - R, cy + I, cx + R, cy + R),
                  rect(cx - R, cy - I, cx - I, cy + I), rect(cx + I, cy - I, cx + R, cy + I)):
            keepout(pcbnew.F_Cu, r, tracks=False, pour=True)
        via_grid("GND", cx - 3.0, cy - 3.0, cx + 3.0, cy + 3.0, pitch=3.0, size=SMALL_VIA)
        # bottom-layer spokes from the island vias out past the pin field: signal tracks cut the
        # bottom pour under the LQFP, so without them the island (all VSS pins) can end up joined
        # to nothing but itself.  Locked before routing, so the router goes around them.
        for ux, uy in ((1, 0), (0, 1), (0, -1)):
            for dist in (11.0, 11.8, 12.6, 13.4, 14.2):
                ex, ey = cx + ux * dist, cy + uy * dist
                if via("GND", ex, ey, SMALL_VIA):
                    track("GND", cx + ux * 3.0, cy + uy * 3.0, ex, ey, 0.4, pcbnew.B_Cu)
                    break
        for pad in fp.Pads():
            if pad.GetNetname() != "GND":
                continue
            px, py = pcbnew.ToMM(pad.GetPosition().x) - OX, pcbnew.ToMM(pad.GetPosition().y) - OY
            if abs(px - cx) > abs(py - cy):
                track("GND", px, py, cx + (5.75 if px > cx else -5.75), py, 0.25, pcbnew.F_Cu)
            else:
                track("GND", px, py, px, cy + (5.75 if py > cy else -5.75), 0.25, pcbnew.F_Cu)
    # --- XL7015 (TO-252-5, 1.14 mm pin pitch): VIN and SW leave the package straight out, so the
    #     48 V nets keep their spacing; the router continues from the track ends ---
    for fp in board.GetFootprints():
        if fp.GetValue() != "XL7015E1":
            continue
        for pad in fp.Pads():
            if pad.GetNumber() in ("1", "2"):
                px, py = pcbnew.ToMM(pad.GetPosition().x) - OX, pcbnew.ToMM(pad.GetPosition().y) - OY
                nets.setdefault(pad.GetNetname(), board.FindNet(pad.GetNetname()))
                track(pad.GetNetname(), px, py, px - 2.6, py, 0.5, pcbnew.F_Cu)

    # --- exposed thermal pads (MP1584): vias inside the pad ---
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNumber() == "9" and pad.GetNetname() == "GND" and fp.GetValue() == "MP1584EN":
                px, py = pcbnew.ToMM(pad.GetPosition().x) - OX, pcbnew.ToMM(pad.GetPosition().y) - OY
                for dy in (-0.75, 0.75):
                    via("GND", px, py + dy, SMALL_VIA, check=False)

    # --- stitching vias next to every SMD pad of GND / +BATT outside the pours ---
    misses = []
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetAttribute() != pcbnew.PAD_ATTRIB_SMD or pad.GetNetname() not in ("GND", "+BATT"):
                continue
            if fp.GetReference().startswith(("Q", "NT")) or fp.GetValue() == "STM32F407VGT6":
                continue
            if pad.GetNumber() == "9" and fp.GetValue() == "MP1584EN":
                continue
            if fp.GetReference().startswith("R") and fp.GetValue().startswith("5mR"):
                continue
            # large pads get two vias
            area = pcbnew.ToMM(pad.GetBoundingBox().GetWidth()) * pcbnew.ToMM(pad.GetBoundingBox().GetHeight())
            ok = via_near_pad(pad)
            if area > 2.5:
                via_near_pad(pad)
            if not ok:
                misses.append("%s.%s" % (fp.GetReference(), pad.GetNumber()))
    # --- locked spine down each +BATT finger (after the vias, so it does not block their spots):
    #     the router treats a pour as crossable and would cut a finger with a sense line, leaving a
    #     DC-link capacitor on an island.  The spine skips any other-net via in its way. ---
    W = 0.5
    others = [(pcbnew.ToMM(v.GetPosition().x) - OX, pcbnew.ToMM(v.GetPosition().y) - OY,
               pcbnew.ToMM(v.GetWidth()) / 2)
              for v in board.GetTracks() if v.Type() == pcbnew.PCB_VIA_T and v.GetNetname() != "+BATT"]
    for f in FINGERS:
        y, y_end, start = 12.6, BULK_Y, 12.6
        blocked = sorted((vy, r) for vx, vy, r in others if abs(vx - f) < W / 2 + r + HV_CLEAR and 12.6 < vy < BULK_Y)
        for vy, r in blocked:
            stop = vy - (W / 2 + r + HV_CLEAR)
            if stop > start + 0.5:
                track("+BATT", f, start, f, stop, W, pcbnew.B_Cu)
            start = max(start, vy + W / 2 + r + HV_CLEAR)
        if y_end > start + 0.5:
            track("+BATT", f, start, f, y_end, W, pcbnew.B_Cu)
    board.Save(path)
    print("Güç bakırı: %d zone, %d via eklendi" % (len(list(board.Zones())), vias_added))
    if misses:
        print("Via yeri bulunamayan pedler (elle bağlanacak):", ", ".join(misses))


if __name__ == "__main__":
    main(sys.argv[1])
