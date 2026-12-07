"""Create the initial PCB (floorplan) from the KiCad netlist using pcbnew.

What it does:  loads every footprint, assigns nets from the netlist exported by
KiCad, links each footprint to its schematic symbol (so F8 'Update PCB from
Schematic' keeps working), sets a 4-layer stackup, JLCPCB-compatible rules,
board outline, ground planes and places parts in functional blocks.
What it does NOT do: routing. Power-stage routing is a manual engineering task
(see docs/LAYOUT_GUIDE.md).

Usage: python3 gen_pcb.py NETLIST OUT.kicad_pcb
"""
import sys, os
from collections import defaultdict
import pcbnew
from sexpr import parse, find, findall
import design
from gen_sch import build, U

FPDIR = "/usr/share/kicad/footprints"
MM = pcbnew.FromMM

BOARD_W, BOARD_H = 150.0, 100.0
OX, OY = 50.0, 50.0  # page offset

# rev 0.3, 2 layers.  Power stage along the top edge: six IRFB4110 (TO-220, vertical) stand in a
# row with their tabs towards the top edge, where an aluminium L-bar sits on the board (y 0..8)
# and the tabs are screwed to it.  The drain (middle pin) is reached from behind on the bottom
# layer: a +BATT band runs under the bar foot.  Below the pins (top layer): SW pour with the phase
# lug, SRC pour down to the vertical shunt, gate driver further down.  +BATT reaches the DC-link
# capacitors through bottom-layer fingers between the phase cells.
# Phase cell, component order as in design.py (dx from cell origin, absolute y, rotation).
PHASE_CELL = [
    # rev 0.3.1: IR2110S (SOIC-16W, rot 270: power pins 1..8 on the top row facing the FETs, LO on the
    # right / HO on the left; logic pins 9..16 on the bottom row facing the MCU)
    (10.0, 36.0, 270),  # 0  IR2110S
    (11.6, 43.6, 0),    # 1  HIN pulldown
    (15.1, 43.6, 0),    # 2  LIN pulldown
    (17.4, 38.2, 90),   # 3  VCC 1uF
    (19.5, 38.8, 90),   # 4  VCC 100nF
    (8.1, 43.6, 0),     # 5  VDD 100nF (pin 11 above it)
    (1.5, 35.9, 90),    # 6  bootstrap diode (clear of the DC-link cap circle below)
    (3.6, 30.6, 90),    # 7  bootstrap cap (VB/VS pins 7/6 on the top-left)
    (1.0, 17.0, 90),    # 8  gate R on, high
    (3.1, 17.6, 90),    # 9  turn-off diode, high
    (5.2, 17.0, 90),    # 10 turn-off R, high
    (17.4, 33.4, 90),   # 11 gate R on, low
    (19.5, 34.0, 90),   # 12 turn-off diode, low
    (21.6, 33.4, 90),   # 13 turn-off R, low
    (1.0, 21.4, 90),    # 14 G-S pulldown high
    (21.6, 37.6, 90),   # 15 G-S pulldown low
    (2.5, 12.0, 0),     # 16 high-side FET (pins G D S, tab to the top edge)
    (14.5, 12.0, 0),    # 17 low-side FET
    (21.5, 25.0, 270),  # 18 shunt, vertical: SRC pad on top
    (24.5, 22.4, 0),    # 19 Kelvin + net tie (right of the SRC pad)
    (24.5, 27.6, 0),    # 20 Kelvin - net tie (right of the GND pad)
    (24.6, 32.2, 90),   # 21 MLCC +BATT/GND over the bottom +BATT finger
    (24.6, 37.2, 90),   # 22 MLCC
    (8.8, 27.8, 0),     # 23 snubber R: SW pad on a lobe of the SW pour
    (13.8, 27.8, 0),    # 24 snubber C: SRC pad tied to the SRC pour by a locked track
    (12.0, 20.0, 0),    # 25 phase M4 pad
]
PHASE_X = {"phA": 16.0, "phB": 42.0, "phC": 68.0}
CELL_W = 26.0
FINGERS = [14.6, 40.6, 66.6, 92.6]     # x of the bottom +BATT fingers = DC-link capacitor + pads
BULK_Y = 44.25                          # y of the DC-link capacitor + pads (finger ends here)
FIXED = {  # group -> list of (x, y, rot) in component order
    "in": [(8, 14, 0), (8, 27, 0), (4, 36, 90)],
    # 16 mm caps, + pad on the finger end (y 44.25), GND pad 7.5 mm below; body centre y 48
    "bulk": [(FINGERS[0], BULK_Y, 270), (FINGERS[1], BULK_Y, 270), (FINGERS[2], BULK_Y, 270),
             (FINGERS[3], BULK_Y, 270), (4.0, 44, 90)],
    "mcu": [(118, 70, 0)],
    # rev 0.3.1 (dış inceleme): ölçüm filtreleri yükseltecin hemen üstünde.  Her fazda 1k P/N
    # dirençleri yan yana durur, Kelvin hattı şöntten buraya çift (diferansiyel) olarak gelir
    # (pair_route.py); 1 nF fark kondansatörü iki direncin hemen altında, oradan yükseltece yine çift.
    "isA": None, "isB": None, "isC": None,
    # U7 (faz A+B) iki hücrenin arasında, U8 (faz C + VREF tamponu) C hücresinin altında; ayırma
    # kondansatörleri ve VREF bölücüsü kendi yükseltecinin yanında
    "amp": [(57.0, 70.5, 0), (95.0, 70.5, 0), (57.0, 76.2, 0), (97.95, 76.2, 0),
            (91.05, 76.2, 0), (94.5, 76.2, 0), (101.4, 76.2, 0)],
    # crystal right next to PH0/PH1 (pins 12/13, left side of the LQFP-100), load caps beside it
    "clk": [(105.0, 70.0, 90), (105.0, 64.6, 0), (105.0, 75.4, 0)],
    "swd": [(102.0, 96.0, 90)],
    "hall": [(146.0, 6.0, 270)], "thr": [(146.0, 24.0, 270)], "estop": [(146.0, 38.5, 270)],
    "can": [], "uart": [(146.0, 66.0, 270)], "i2c": [(146.0, 79.5, 270)],
}
# sense filter cell, component order as in design.py: 1k P, 4.7k P, 1k N, 4.7k N, 1 nF, 47 pF
IS_CELL = [(1.5, 1.8, 270), (8.0, 6.5, 90), (3.6, 1.8, 270), (10.1, 6.5, 90), (2.55, 4.9, 0), (10.1, 2.2, 90)]
# connectors that are not the first member of their group: (group, index) -> (x, y, rot)
FIXED_MEMBERS = {("can", "J"): [(146.0, 48.0, 270), (146.0, 57.0, 270)]}
# functional regions for auto-packed groups (x, y, w, h)
REGIONS = {
    "b12":   (1, 56.6, 37, 25.4),
    "b5":    (9, 82, 27, 17),
    "ldo":   (37, 86, 17, 13),
    "tp":    (39, 79.5, 16, 6),
    # her fazın filtre hücresi kendi şöntünün (NT1/NT3/NT5, x = 41 / 67 / 93) tam altında: Kelvin
    # çifti kısa ve dik iner, MCU ile sürücüler arasındaki sinyal koridorunu kesmez
    "isA":   (39, 57, 12, 9), "isB": (65.5, 57, 12, 9), "isC": (91.5, 57, 12, 9),
    "amp":   (53, 67, 10, 10),
    "ocp":   (56, 79, 23, 20),
    "vbus":  (52, 57, 8, 10), "vA": (79, 68, 8, 10), "vB": (79, 57, 8, 10), "vC": (69, 68, 8, 10),
    "ntc":   (99, 9, 11, 13),
    "fan":   (99, 23, 11, 15),
    "dec":   (108, 80, 24, 7), "deca": (104, 51, 14, 7),
    "rst":   (121, 86, 17, 12),
    "led":   (80, 90, 18, 8),
    "safety": (80, 79, 20, 10),
    "f":     (110, 89, 8, 5),
    "hall":  (110, 2, 20, 19), "thr": (110, 22, 20, 13), "estop": (124, 36, 14, 8),
    "can":   (119, 42, 21, 10), "uart": (133, 62, 8, 9), "i2c": (133, 74, 8, 9),
}
for _g in ("isA", "isB", "isC"):
    FIXED[_g] = [(REGIONS[_g][0] + dx, REGIONS[_g][1] + dy, r) for dx, dy, r in IS_CELL]
# debug test points: each one goes to the free spot nearest to its net (place_test_points)
DTP_KEEPOUT = [(0, 0, 97, 34), (0, 34, 97, 57), (106, 58, 131, 83)]   # power stage, DC-link row (Kelvin pair channels), MCU fan-out
DTP_GND_TARGETS = [(58.0, 64.0), (100.0, 47.0)]
HOLES = [(4, 4), (146, 96), (4, 96), (138, 4), (12, 4), (98, 4)]   # 4 board corners + 2 heatsink bar
# hand fixes applied after packing (ref -> dx, dy in mm)
NUDGE = {"U1": (2.5, 0), "C6": (2.5, 0), "D2": (2.5, 0)}   # XL7015: its VIN/SW pins point at the left edge, leave room for the tracks


def read_netlist(path):
    root = parse(open(path).read())[0]
    pin_net = {}
    for net in findall(find(root, "nets"), "net"):
        name = find(net, "name")[1]
        for node in findall(net, "node"):
            pin_net[(find(node, "ref")[1], find(node, "pin")[1])] = name
    return pin_net


def load_fp(fpid):
    lib, name = fpid.split(":")
    fp = pcbnew.FootprintLoad(os.path.join(FPDIR, lib + ".pretty"), name)
    if fp is None:
        raise SystemExit("footprint yok: " + fpid)
    return fp


def netclass(name, clearance, track, via_d=0.6, via_h=0.3):
    return {"name": name, "clearance": clearance, "track_width": track, "via_diameter": via_d,
            "via_drill": via_h, "microvia_diameter": 0.3, "microvia_drill": 0.1,
            "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25, "diff_pair_width": 0.2,
            "line_style": 0, "wire_width": 6, "bus_width": 12,
            "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)"}


def write_project(path):
    """Net classes + JLCPCB 4-layer rules live in the .kicad_pro in KiCad 7."""
    import json
    pro = json.load(open(path)) if os.path.exists(path) else {}
    pro.setdefault("meta", {"filename": os.path.basename(path), "version": 1})
    pro["net_settings"] = {
        "classes": [netclass("Default", 0.2, 0.25),                 # 0.2 mm min spacing (yurt içi üretim)
                    netclass("HV", 0.6, 0.5, 0.8, 0.4),        # 48-60 V nets, IPC-2221 B2 external
                    netclass("Power", 0.25, 0.5, 0.8, 0.4)],   # supply rails (GND: pours + default)
        "meta": {"version": 3},
        "netclass_patterns": [{"netclass": "HV", "pattern": p} for p in
                              # hierarchical sheet nets carry a "/Sheet name/" prefix: match both
                              ["+BATT", "SW_*"] + [q + n for n in ("HB_*", "HO_*", "G_?H", "GOFF_?H", "SNB_*", "BUCK12_SW")
                                                   for q in ("", "*/")]] +
                             [{"netclass": "Power", "pattern": p} for p in ["+12V", "+5V"]],
    }
    pro["board"] = {"design_settings": {"rules": {
        "min_clearance": 0.2, "min_track_width": 0.2, "min_via_diameter": 0.5,
        "min_through_hole_diameter": 0.2, "min_hole_to_hole": 0.5, "min_copper_edge_clearance": 0.5,
        "min_hole_clearance": 0.25, "min_silk_clearance": 0.0, "min_text_height": 0.8,
        "allow_blind_buried_vias": False, "allow_microvias": False}}}
    json.dump(pro, open(path, "w"), indent=2)


def courtyard_box(fp):
    cy = fp.GetCourtyard(pcbnew.F_CrtYd)
    bb = cy.BBox() if not cy.IsEmpty() else fp.GetBoundingBox(False, False)
    return (pcbnew.ToMM(bb.GetLeft()) - OX, pcbnew.ToMM(bb.GetTop()) - OY,
            pcbnew.ToMM(bb.GetRight()) - OX, pcbnew.ToMM(bb.GetBottom()) - OY)


def report_overlaps(board):
    fps = list(board.GetFootprints())
    boxes = [(fp.GetReference(), courtyard_box(fp)) for fp in fps]
    hits = []
    for i in range(len(boxes)):
        r1, a = boxes[i]
        if a[0] < 0 or a[1] < 0 or a[2] > BOARD_W or a[3] > BOARD_H:
            hits.append("%s kart dışına taşıyor %s" % (r1, tuple(round(v, 1) for v in a)))
        for j in range(i + 1, len(boxes)):
            r2, b = boxes[j]
            ox = min(a[2], b[2]) - max(a[0], b[0])
            oy = min(a[3], b[3]) - max(a[1], b[1])
            if ox > 0.05 and oy > 0.05:
                hits.append("%s <-> %s çakışma %.1fx%.1f mm" % (r1, r2, ox, oy))
    print("Courtyard kontrolü: %d sorun" % len(hits))
    for h in hits:
        print("  ", h)


def place_test_points(board, tps):
    """Put each debug test point on the free spot closest to its net's other pads: short stubs,
    nothing in the power stage or the MCU fan-out, 1.2 mm of routing room around every courtyard."""
    import math
    boxes = []
    for fp in board.GetFootprints():
        if fp in tps:
            continue
        x0, y0, x1, y1 = courtyard_box(fp)
        boxes.append((x0 - 1.2, y0 - 1.2, x1 + 1.2, y1 + 1.2))
    caps = [(x, BULK_Y + 3.75, 8.8) for x in FINGERS]        # 16 mm DC-link bodies (centre, r)
    R = 1.1                                                  # TP courtyard half size
    gnd_i = 0
    for tp in tps:
        net = tp.Pads()[0].GetNetname()
        if net == "GND":
            tx, ty = DTP_GND_TARGETS[gnd_i % len(DTP_GND_TARGETS)]
            gnd_i += 1
        else:
            pads = [p for p in board.GetPads() if p.GetNetname() == net and p.GetParent() not in tps]
            # MCU-driven logic (PWM): probe next to the MCU, so the stub stays off the power stage
            mcu = [p for p in pads if p.GetParent().GetValue().startswith("STM32")]
            if net.startswith("PWM") and mcu:
                pads = mcu
            pts = [(pcbnew.ToMM(p.GetPosition().x) - OX, pcbnew.ToMM(p.GetPosition().y) - OY) for p in pads]
            tx, ty = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
        best = None
        for i in range(int(3.0 / 0.5), int((BOARD_W - 3.0) / 0.5)):
            for j in range(int(3.0 / 0.5), int((BOARD_H - 3.0) / 0.5)):
                x, y = i * 0.5, j * 0.5
                d = math.hypot(x - tx, y - ty)
                if best and d >= best[0]:
                    continue
                if any(k[0] - R < x < k[2] + R and k[1] - R < y < k[3] + R for k in DTP_KEEPOUT):
                    continue
                if any(math.hypot(x - cx, y - cy) < r + R for cx, cy, r in caps):
                    continue
                if any(b[0] - R < x < b[2] + R and b[1] - R < y < b[3] + R for b in boxes):
                    continue
                best = (d, x, y)
        if best is None:
            print("UYARI: test noktası için yer yok:", net)
            continue
        _, x, y = best
        tp.SetPosition(pcbnew.VECTOR2I(MM(OX + x), MM(OY + y)))
        boxes.append((x - R - 0.6, y - R - 0.6, x + R + 0.6, y + R + 0.6))
        print("TP %-5s %-10s (%.1f, %.1f)  ağırlık merkezine %.1f mm" % (tp.GetReference(), net, x, y, best[0]))


def main(netfile, out):
    comps, syms, _ = build()
    pin_net = read_netlist(netfile)
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(2)
    ds = board.GetDesignSettings()
    ds.m_TrackMinWidth = MM(0.2)
    ds.m_MinClearance = MM(0.2)
    ds.m_ViasMinSize = MM(0.6)
    ds.m_MinThroughDrill = MM(0.2)
    ds.m_CopperEdgeClearance = MM(0.5)
    ds.m_HoleToHoleMin = MM(0.5)
    # nets
    netinfo = {}
    for name in sorted(set(pin_net.values())):
        ni = pcbnew.NETINFO_ITEM(board, name)
        board.Add(ni)
        netinfo[name] = ni

    sheet_uuid = {name: U("sheet", name) for name, _ in design.SHEETS}
    placed = defaultdict(list)
    for comp in comps:
        if comp["ref"].startswith("#") or not comp["fp"]:
            continue
        fp = load_fp(comp["fp"])
        lib_nick, fp_name = comp["fp"].split(":")
        fp.SetFPID(pcbnew.LIB_ID(lib_nick, fp_name))
        fp.SetReference(comp["ref"])
        fp.SetValue(comp["value"])
        rt = fp.Reference()
        rt.SetTextSize(pcbnew.VECTOR2I(MM(0.8), MM(0.8)))
        rt.SetTextThickness(MM(0.12))
        fp.SetPath(pcbnew.KIID_PATH("/%s/%s" % (sheet_uuid[comp["sheet"]], U(comp["sheet"], comp["ref"]))))
        if comp["dnp"]:
            fp.SetAttributes(fp.GetAttributes() | pcbnew.FP_EXCLUDE_FROM_BOM | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
        for pad in fp.Pads():
            n = pin_net.get((comp["ref"], pad.GetNumber()))
            if n:
                pad.SetNet(netinfo[n])
        board.Add(fp)
        placed[comp["group"]].append(fp)

    # place: shelf packing inside region
    overflow = []
    for group, fps in placed.items():
        if group == "mech":
            for fp, (hx, hy) in zip(fps, HOLES):
                fp.SetPosition(pcbnew.VECTOR2I(MM(OX + hx), MM(OY + hy)))
            continue
        if group == "dtp":
            continue                      # placed last, next to their nets (place_test_points)
        if group in PHASE_X:
            for fp, (dx, y, r) in zip(fps, PHASE_CELL):
                fp.SetOrientationDegrees(r)
                fp.SetPosition(pcbnew.VECTOR2I(MM(OX + PHASE_X[group] + dx), MM(OY + y)))
            continue
        if group in FIXED:
            # the first members take the fixed spots, members named in FIXED_MEMBERS (by reference
            # prefix) take theirs, everything else is packed into the group's region below
            spots = list(FIXED[group])
            member_spots = {k[1]: list(v) for k, v in FIXED_MEMBERS.items() if k[0] == group}
            rest = []
            for fp in fps:
                pre = fp.GetReference().rstrip("0123456789")
                if member_spots.get(pre):
                    x, y, r = member_spots[pre].pop(0)
                elif spots:
                    x, y, r = spots.pop(0)
                else:
                    rest.append(fp)
                    continue
                fp.SetOrientationDegrees(r)
                fp.SetPosition(pcbnew.VECTOR2I(MM(OX + x), MM(OY + y)))
            if not rest:
                continue
            fps = rest
        rx, ry, rw, rh = REGIONS[group]
        # biggest first
        fps.sort(key=lambda f: -(f.GetCourtyard(pcbnew.F_CrtYd).BBox().GetArea()
                                  if not f.GetCourtyard(pcbnew.F_CrtYd).IsEmpty() else 0))
        cx, cy, shelf = rx, ry, 0.0
        for fp in fps:
            cy_ = fp.GetCourtyard(pcbnew.F_CrtYd)
            bb = cy_.BBox() if not cy_.IsEmpty() else fp.GetBoundingBox(False, False)
            w = pcbnew.ToMM(bb.GetWidth()) + 0.4
            h = pcbnew.ToMM(bb.GetHeight()) + 0.4
            if cx + w > rx + rw and cx > rx:
                cx = rx
                cy += shelf
                shelf = 0.0
            if cy + h > ry + rh:
                overflow.append(fp.GetReference())
            # anchor offset: courtyard center vs position
            pos = fp.GetPosition()
            offx = pcbnew.ToMM(bb.GetCenter().x - pos.x)
            offy = pcbnew.ToMM(bb.GetCenter().y - pos.y)
            fp.SetPosition(pcbnew.VECTOR2I(MM(OX + cx + w / 2 - offx), MM(OY + cy + h / 2 - offy)))
            cx += w
            shelf = max(shelf, h)

    for fps in placed.values():
        for fp in fps:
            if fp.GetReference() in NUDGE:
                dx, dy = NUDGE[fp.GetReference()]
                p = fp.GetPosition()
                fp.SetPosition(pcbnew.VECTOR2I(p.x + MM(dx), p.y + MM(dy)))

    # outline
    pts = [(0, 0), (BOARD_W, 0), (BOARD_W, BOARD_H), (0, BOARD_H)]
    for i in range(4):
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetWidth(MM(0.1))
        (x1, y1), (x2, y2) = pts[i], pts[(i + 1) % 4]
        seg.SetStart(pcbnew.VECTOR2I(MM(OX + x1), MM(OY + y1)))
        seg.SetEnd(pcbnew.VECTOR2I(MM(OX + x2), MM(OY + y2)))
        board.Add(seg)

    # silkscreen labels
    def text(s, x, y, size=1.5, layer=pcbnew.F_SilkS):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(s)
        t.SetLayer(layer)
        t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
        t.SetTextThickness(MM(size * 0.15))
        t.SetPosition(pcbnew.VECTOR2I(MM(OX + x), MM(OY + y)))
        board.Add(t)

    place_test_points(board, placed.get("dtp", []))
    report_overlaps(board)
    board.Save(out)
    write_project(os.path.splitext(out)[0] + ".kicad_pro")
    # custom DRC rule: the XL7015's own TO-252-5 pins are 1.14 mm apart (0.34 mm gap), less than the
    # 0.6 mm used for 48 V nets elsewhere; the part is rated for it, so the gap is allowed inside its
    # courtyard only.  Tracks leave its VIN/SW pins straight out (route_power.py).
    xl = [fp.GetReference() for fp in board.GetFootprints() if fp.GetValue() == "XL7015E1"]
    with open(os.path.splitext(out)[0] + ".kicad_dru", "w") as f:
        f.write("(version 1)\n")
        for ref in xl:
            f.write('(rule "XL7015 package pin pitch %s"\n  (constraint clearance (min 0.3mm))\n'
                    '  (condition "A.insideCourtyard(\'%s\') && B.insideCourtyard(\'%s\') && '
                    '(A.NetClass == \'HV\' || B.NetClass == \'HV\')"))\n' % (ref, ref, ref))
        # Floating high-side domain of one phase: HB_x (bootstrap), HO_x, G_xH, GOFF_xH and SW_x all ride
        # on SW_x and stay within ~12 V of each other (bootstrap voltage).  The 0.6 mm HV clearance is meant
        # for 48 V against ground-referenced copper, not for these nets against each other; inside one
        # domain the default 0.2 mm applies.  Different phases and +12V / GND / the Kelvin lines keep 0.6 mm.
        # +12V (gate-drive supply) against a bootstrap node HB_x: up to 48 V + 12 V = 60 V when the phase is
        # high.  IPC-2221B table 6-1 asks 0.5 mm for an uncoated component termination at 51-100 V (A6);
        # one +12V track runs 0.53 mm from the D8 cathode pad and cannot move (SD_HW beside it).
        f.write('(rule "+12V - önyükleme düğümü (IPC-2221B A6, 51-100 V)"\n  (constraint clearance (min 0.5mm))\n'
                '  (condition "(A.NetName == \'+12V\' && B.NetName == \'*HB_?\') || '
                '(B.NetName == \'+12V\' && A.NetName == \'*HB_?\')"))\n')
        for ph in "ABC":
            dom = ["*HB_%s" % ph, "*HO_%s" % ph, "*G_%sH" % ph, "*GOFF_%sH" % ph, "*SW_%s" % ph]
            side = lambda s: "(" + " || ".join("%s.NetName == '%s'" % (s, n) for n in dom) + ")"
            f.write('(rule "Faz %s yüzen kapı alanı"\n  (constraint clearance (min 0.2mm))\n'
                    '  (condition "%s && %s"))\n' % (ph, side("A"), side("B")))
    # zones are filled in a separate step (fill_zones.py) on a board loaded from disk
    print("PCB: %d footprint, %d net -> %s" % (len(board.GetFootprints()), len(netinfo), out))
    if overflow:
        print("UYARI: bölgesine sığmayanlar:", ", ".join(overflow))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
