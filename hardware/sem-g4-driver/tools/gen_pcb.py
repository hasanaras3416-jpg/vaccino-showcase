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

BOARD_W, BOARD_H = 140.0, 100.0
OX, OY = 50.0, 50.0  # page offset

# Hand floorplan of one phase cell, by component order in design.py (dx, dy, rot).
# Commutation loop: MLCC(+BATT->GND) | QH | QL | shunt kept within ~15 mm.
# Gate loop: driver -> 4.7R -> gate, driver directly right of the FETs.
PHASE_CELL = [
    (28.0, 14.0, 180),  # 0  LM5109B (çıkışlar sola, MOSFET'lere bakar)
    (33.5, 9.0, 0),     # 1  PWM_H pulldown
    (33.5, 11.0, 0),    # 2  PWM_L pulldown
    (33.0, 17.5, 90),   # 3  VDD 1uF
    (34.8, 17.5, 90),   # 4  VDD 100nF
    (29.6, 21.5, 0),    # 5  bootstrap diode
    (25.0, 21.5, 90),   # 6  bootstrap cap
    (21.8, 11.0, 0),    # 7  gate R high
    (21.8, 19.3, 0),    # 8  gate R low
    (21.8, 13.0, 0),    # 9  G-S pulldown high
    (21.8, 21.3, 0),    # 10 G-S pulldown low
    (16.0, 8.0, 90),    # 11 high-side FET (drain üstte)
    (16.0, 16.0, 90),   # 12 low-side FET (drain = faz düğümü)
    (16.0, 24.0, 0),    # 13 shunt
    (12.0, 27.2, 0),    # 14 Kelvin + net tie
    (20.0, 27.2, 0),    # 15 Kelvin - net tie
    (7.5, 15.5, 0),     # 16 MLCC
    (7.5, 19.0, 0),     # 17 MLCC
    (7.5, 22.5, 0),     # 18 MLCC
    (3.5, 26.5, 90),    # 19 snubber R (DNP)
    (7.5, 26.5, 0),     # 20 snubber C (DNP)
    (5.5, 7.0, 0),      # 21 phase M4 pad
]
PHASE_X = {"phA": 22.0, "phB": 58.0, "phC": 94.0}
FIXED = {  # group -> list of (x, y, rot) in component order
    "in": [(8, 13, 0), (8, 25, 0), (17, 19, 90)],
    "bulk": [(34, 38, 0), (62, 38, 0), (98, 38, 0), (120, 38, 0), (48, 38, 0)],
}
# functional regions for auto-packed groups (x, y, w, h)
REGIONS = {
    "b12":   (2, 41, 21, 41),
    "b5":    (24, 48, 17, 19),
    "ldo":   (24, 67, 17, 17),
    "tp":    (24, 86, 18, 10),
    "isA":   (42, 48, 13, 24), "isB": (55, 48, 13, 24), "isC": (68, 48, 13, 24),
    "vref":  (42, 72, 8, 12), "vbus": (50, 72, 8, 12),
    "vA": (58, 72, 7, 12), "vB": (65, 72, 7, 12), "vC": (72, 72, 8, 12),
    "ntc":   (81, 26, 12, 5),
    "mcu":   (81, 48, 20, 20), "dec": (81, 68, 20, 8), "deca": (101, 68, 9, 8),
    "clk":   (101, 48, 9, 9), "rst": (101, 57, 9, 11),
    "swd":   (81, 76, 11, 9), "led": (92, 76, 9, 9),
    "usb":   (80, 85, 17, 14), "i2c": (97, 86, 13, 10),
    "safety": (71, 30.5, 19, 16),
    "f":     (110.5, 47, 8, 6), "estop": (119, 46, 17, 10),
    "hall":  (110.5, 56, 28, 10), "thr": (110.5, 66, 28, 10),
    "can":   (110.5, 76, 28, 12), "uart": (110.5, 88, 14, 10),
}
HOLES = [(4, 36), (136, 34), (4, 96), (136, 96)]
# hand fixes applied after packing (ref -> dx, dy in mm).  USB-C: shell face on the board edge
# so a cable plug seats fully; its CC/VBUS parts move up into the freed space.
NUDGE = {"J14": (0, 5.3), "R82": (0, -7.0), "R83": (0, -7.0), "C83": (0, -7.0), "U16": (1.0, 0)}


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
        "classes": [netclass("Default", 0.15, 0.25),
                    netclass("HV", 0.6, 0.5, 0.8, 0.4),        # 48-60 V nets, IPC-2221 B2 external
                    netclass("Power", 0.15, 1.0, 0.8, 0.4),    # high-current low-voltage
                    netclass("USB", 0.15, 0.3)],
        "meta": {"version": 3},
        "netclass_patterns": [{"netclass": "HV", "pattern": p} for p in
                              ["+BATT", "SW_*", "HB_*", "HO_*", "G_?H", "SNB_*", "BUCK12_SW", "BUCK12_BST",
                               "BUCK12_EN", "BUCK12_RR"]] +
                             [{"netclass": "Power", "pattern": p} for p in ["GND", "SRC_*", "+12V", "+5V"]] +
                             [{"netclass": "USB", "pattern": p} for p in ["USB_DP", "USB_DM"]],
    }
    pro["board"] = {"design_settings": {"rules": {
        "min_clearance": 0.15, "min_track_width": 0.15, "min_via_diameter": 0.5,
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


def main(netfile, out):
    comps, syms, _ = build()
    pin_net = read_netlist(netfile)
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(4)
    ds = board.GetDesignSettings()
    ds.m_TrackMinWidth = MM(0.15)
    ds.m_MinClearance = MM(0.15)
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
        if group in PHASE_X or group in FIXED:
            if group in PHASE_X:
                spots = [(PHASE_X[group] + dx, 2.0 + dy, r) for dx, dy, r in PHASE_CELL]
            else:
                spots = FIXED[group]
            for fp, (x, y, r) in zip(fps, spots):
                fp.SetOrientationDegrees(r)
                fp.SetPosition(pcbnew.VECTOR2I(MM(OX + x), MM(OY + y)))
            continue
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

    # GND planes on In1 and In2 (team decides final split in layout review)
    for layer in (pcbnew.In1_Cu, pcbnew.In2_Cu):
        z = pcbnew.ZONE(board)
        z.SetLayer(layer)
        z.SetNet(netinfo["GND"])
        z.SetLocalClearance(MM(0.3))
        z.SetMinThickness(MM(0.25))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        ol = z.Outline()
        ol.NewOutline()
        for x, y in [(0.5, 0.5), (BOARD_W - 0.5, 0.5), (BOARD_W - 0.5, BOARD_H - 0.5), (0.5, BOARD_H - 0.5)]:
            ol.Append(MM(OX + x), MM(OY + y))
        board.Add(z)

    # silkscreen labels
    def text(s, x, y, size=1.5, layer=pcbnew.F_SilkS):
        t = pcbnew.PCB_TEXT(board)
        t.SetText(s)
        t.SetLayer(layer)
        t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
        t.SetTextThickness(MM(size * 0.15))
        t.SetPosition(pcbnew.VECTOR2I(MM(OX + x), MM(OY + y)))
        board.Add(t)
    for g, x in PHASE_X.items():
        text("PHASE " + g[-1], x + 6, 13.5, 1.2)

    report_overlaps(board)
    board.Save(out)
    write_project(os.path.splitext(out)[0] + ".kicad_pro")
    # zones are filled in a separate step (fill_zones.py) on a board loaded from disk
    print("PCB: %d footprint, %d net -> %s" % (len(board.GetFootprints()), len(netinfo), out))
    if overflow:
        print("UYARI: bölgesine sığmayanlar:", ", ".join(overflow))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
