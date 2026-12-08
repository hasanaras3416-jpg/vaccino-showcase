"""Generate KiCad 7 hierarchical schematic from design.py.

Every pin gets a short wire stub ending in a label (local/global) or a power
symbol; unconnected pins get a no-connect flag. Run:  python3 gen_sch.py OUTDIR
"""
import math, os, sys, uuid as _uuid
from collections import defaultdict
from sexpr import Sym, dump, find, findall
from kilib import get_symbol, pins
import design

PROJECT = "sem-g4-driver"
REV, DATE = "0.3.1", "2026-12-07"
GRID = 2.54
STUB = 2.54 * 2
_ns = _uuid.UUID("6b1f0c1e-5e4d-4c11-9a39-7c2f3e3d0a01")


def U(*key):
    return str(_uuid.uuid5(_ns, "/".join(map(str, key))))


def snap(v):
    return round(round(v / 1.27) * 1.27, 4)


def font(size=1.27, hide=False, justify=None):
    e = [Sym("effects"), [Sym("font"), [Sym("size"), size, size]]]
    if justify:
        e.append([Sym("justify")] + [Sym(j) for j in justify.split()])
    if hide:
        e.append(Sym("hide"))
    return e


def prop(name, value, x, y, idx, hide=False, angle=0, justify=None):
    return [Sym("property"), name, value, [Sym("at"), x, y, angle], font(hide=hide, justify=justify)]


# ---------------------------------------------------------------- refs
def assign_refs(comps):
    counters = defaultdict(int)
    for comp in comps:
        if comp["prefix"] == "#FLG":
            counters["#FLG"] += 1
            comp["ref"] = "#FLG%02d" % counters["#FLG"]
            continue
        counters[comp["prefix"]] += 1
        comp["ref"] = "%s%d" % (comp["prefix"], counters[comp["prefix"]])


def units_of(sym):
    """Units a symbol is drawn in (unit 0 = pins common to every unit)."""
    us = sorted({p["unit"] for p in pins(sym)} - {0})
    return us or [1]


def resolve_pins(comp, sym, unit=None):
    """(pin dict, net) for every pin; with `unit`, only that unit's pins (+ common pins on the
    first unit, so each common pin is wired once)."""
    ps = pins(sym)
    if unit is not None:
        first = units_of(sym)[0]
        ps = [p for p in ps if p["unit"] == unit or (p["unit"] == 0 and unit == first)]
    nets = comp["nets"]
    out = []
    for p in ps:
        if p["number"] in nets:
            net = nets[p["number"]]
        elif p["name"] in nets:
            net = nets[p["name"]]
        else:
            net = None
        out.append((p, net))
    return out


def outward(angle):
    """Direction (dx, dy) in *schematic* coords pointing away from the body."""
    a = math.radians(angle)
    dx, dy = -math.cos(a), -math.sin(a)  # symbol coords (y up)
    return round(dx), round(-dy)


# ---------------------------------------------------------------- build
def build():
    comps = design.COMPONENTS
    assign_refs(comps)
    # net -> sheets (global vs local labels)
    net_sheets = defaultdict(set)
    for comp in comps:
        for n in comp["nets"].values():
            net_sheets[n].add(comp["sheet"])
    syms = {}
    for comp in comps:
        if comp["lib"] not in syms:
            syms[comp["lib"]] = get_symbol(comp["lib"])
    # sanity: every declared pin key must exist
    errors = []
    for comp in comps:
        sym = syms[comp["lib"]]
        ps = pins(sym)
        keys = {p["number"] for p in ps} | {p["name"] for p in ps}
        for k in comp["nets"]:
            if k not in keys:
                errors.append("%s (%s): pin '%s' yok" % (comp["ref"], comp["lib"], k))
        if comp["prefix"] not in ("#FLG", "H") and ps:
            for p, n in resolve_pins(comp, sym):
                if n is None and p["type"] != "no_connect":
                    errors.append("%s: pin %s/%s bağlantısız tanımlı değil" % (comp["ref"], p["number"], p["name"]))
    if errors:
        print("\n".join(errors))
        sys.exit(1)
    return comps, syms, net_sheets


def bbox_pins(sym, unit=None):
    ps = pins(sym)
    if unit is not None:
        ps = [p for p in ps if p["unit"] in (unit, 0)]
    if not ps:
        return (-2.54, -2.54, 2.54, 2.54)
    xs = [p["x"] for p in ps]
    ys = [-p["y"] for p in ps]
    return (min(xs), min(ys), max(xs), max(ys))


def label_len(net):
    return len(net) * 1.0 + 3.0


def fields(comp, sym, X, Y, bx0, by0, bx1, by1, ref_hidden, unit=1):
    ps = [p for p in pins(sym) if p["unit"] in (unit, 0)]
    vertical = any(abs(math.sin(math.radians(p["angle"]))) > 0.5 for p in ps)
    if vertical and len(ps) <= 3 or (vertical and bx1 - bx0 < 6):
        xr = round(X + bx1 + 3.81, 2)
        return [prop("Reference", comp["ref"], xr, round(Y - 1.27, 2), 0, hide=ref_hidden, justify="left"),
                prop("Value", comp["value"], xr, round(Y + 1.27, 2), 1, justify="left")]
    return [prop("Reference", comp["ref"], X, round(Y + by0 - 2.54, 2), 0, hide=ref_hidden),
            prop("Value", comp["value"], X, round(Y + by1 + 2.54, 2), 1)]


def make_sheet(sheet_name, title, comps, syms, net_sheets, root_uuid, sheet_uuid, page):
    items = []
    lib_used = {}
    pwr_count = [0]
    # group components
    groups = []
    for comp in comps:
        if comp["sheet"] != sheet_name:
            continue
        if groups and groups[-1][0] == comp["group"]:
            groups[-1][1].append(comp)
        else:
            groups.append((comp["group"], [comp]))

    # layout: each group is a column block; blocks flow into rows
    x0, y0 = 25.4, 30.48
    page_w = 0
    cursor_x, cursor_y, row_h = x0, y0, 0
    max_w = 380
    placements = []
    for gname, members in groups:
        # compute block size
        cells = []
        for comp, unit in [(cm, u) for cm in members for u in units_of(syms[cm["lib"]])]:
            sym = syms[comp["lib"]]
            bx0, by0, bx1, by1 = bbox_pins(sym, unit)
            lmax = {"l": 0, "r": 0, "u": 0, "d": 0}
            for p, n in resolve_pins(comp, sym, unit):
                dx, dy = outward(p["angle"])
                L = STUB + (label_len(n) if n and n not in design.POWER_NETS and n != "NC" else 5)
                side = "r" if dx > 0 else "l" if dx < 0 else ("d" if dy > 0 else "u")
                lmax[side] = max(lmax[side], L)
            textw = max(len(comp["value"]), len(comp.get("ref", ""))) * 1.1 + 4
            w = max((bx1 - bx0) + lmax["l"] + lmax["r"] + 6, (bx1 - bx0) + textw * 2 + 4)
            h = (by1 - by0) + lmax["u"] + lmax["d"] + 8
            cells.append(((comp, unit), bx0, by0, w, h, lmax))
        # members stacked in sub-columns of up to ~120 mm height
        col_x = 0
        col_y = 0
        col_w = 0
        block_w = 0
        block_h = 0
        local = []
        for comp, bx0, by0, w, h, lmax in cells:
            if col_y + h > 130 and col_y > 0:
                col_x += col_w
                col_y = 0
                col_w = 0
            local.append((comp, col_x + lmax["l"] - bx0 + 3, col_y + lmax["u"] - by0 + 5))
            col_y += h
            col_w = max(col_w, w)
            block_w = max(block_w, col_x + col_w)
            block_h = max(block_h, col_y)
        if cursor_x + block_w > x0 + max_w and cursor_x > x0:
            cursor_x = x0
            cursor_y += row_h + 10
            row_h = 0
        for comp, lx, ly in local:
            placements.append((comp, snap((cursor_x + lx) / GRID * GRID), snap(cursor_y + ly)))
        # group frame title
        items.append([Sym("text"), "[%s]" % gname, [Sym("at"), snap(cursor_x), snap(cursor_y + 1.27), 0],
                      font(1.5, justify="left bottom"), [Sym("uuid"), U(sheet_name, "grp", gname)]])
        cursor_x += block_w + 8
        row_h = max(row_h, block_h)
        page_w = max(page_w, cursor_x)
    page_h = cursor_y + row_h + 20

    for (comp, unit), X, Y in placements:
        X = round(round(X / GRID) * GRID, 4)
        Y = round(round(Y / GRID) * GRID, 4)
        sym = syms[comp["lib"]]
        lib_used[comp["lib"]] = sym
        bx0, by0, bx1, by1 = bbox_pins(sym, unit)
        cu = U(sheet_name, comp["ref"]) if unit == units_of(sym)[0] else U(sheet_name, comp["ref"], "u", unit)
        ref_hidden = comp["ref"].startswith("#")
        s = [Sym("symbol"), [Sym("lib_id"), comp["lib"]], [Sym("at"), X, Y, 0], [Sym("unit"), unit],
             [Sym("in_bom"), Sym("no" if comp["ref"].startswith("#") else "yes")],
             [Sym("on_board"), Sym("no" if comp["ref"].startswith("#") else "yes")],
             [Sym("dnp"), Sym("yes" if comp["dnp"] else "no")],
             [Sym("uuid"), cu],
             *fields(comp, sym, X, Y, bx0, by0, bx1, by1, ref_hidden, unit),
             prop("Footprint", comp["fp"], X, Y, 2, hide=True),
             prop("Datasheet", "", X, Y, 3, hide=True)]
        if comp["mpn"]:
            s.append(prop("MPN", comp["mpn"], X, Y, 4, hide=True))
        if comp["mfr"]:
            s.append(prop("Manufacturer", comp["mfr"], X, Y, 5, hide=True))
        if comp["note"]:
            s.append(prop("Note", comp["note"], X, Y, 6, hide=True))
        seen_pos = {}
        for p, n in resolve_pins(comp, sym, unit):
            s.append([Sym("pin"), p["number"], [Sym("uuid"), U(sheet_name, comp["ref"], "pin", p["number"])]])
        s.append([Sym("instances"), [Sym("project"), PROJECT,
                  [Sym("path"), "/%s/%s" % (root_uuid, sheet_uuid), [Sym("reference"), comp["ref"]], [Sym("unit"), unit]]]])
        items.append(s)

        # connections
        for p, n in resolve_pins(comp, sym, unit):
            px = round(X + p["x"], 4)
            py = round(Y - p["y"], 4)
            key = (px, py)
            if key in seen_pos:
                if seen_pos[key] != n:
                    raise SystemExit("%s: stacked pins different nets" % comp["ref"])
                continue
            seen_pos[key] = n
            if n is None:
                continue
            if n == "NC":
                items.append([Sym("no_connect"), [Sym("at"), px, py], [Sym("uuid"), U(sheet_name, comp["ref"], "nc", p["number"])]])
                continue
            if comp["prefix"] == "#FLG" or (comp["lib"].startswith("power:")):
                # PWR_FLAG: attach power symbol directly via stub
                pass
            dx, dy = outward(p["angle"])
            ex, ey = round(px + dx * STUB, 4), round(py + dy * STUB, 4)
            items.append([Sym("wire"), [Sym("pts"), [Sym("xy"), px, py], [Sym("xy"), ex, ey]],
                          [Sym("stroke"), [Sym("width"), 0], [Sym("type"), Sym("default")]],
                          [Sym("uuid"), U(sheet_name, comp["ref"], "w", p["number"])]])
            if n in design.POWER_NETS:
                lib = design.POWER_NETS[n]
                psym = get_symbol(lib)
                lib_used[lib] = psym
                pwr_count[0] += 1
                is_gnd = n == "GND"
                if is_gnd:
                    rot = {(0, 1): 0, (0, -1): 180, (1, 0): 90, (-1, 0): 270}[(dx, dy)]
                else:
                    rot = {(0, -1): 0, (0, 1): 180, (1, 0): 270, (-1, 0): 90}[(dx, dy)]
                ref = "#PWR%s%03d" % (page, pwr_count[0])
                pu = U(sheet_name, "pwr", pwr_count[0])
                vy = ey + (5.08 if (is_gnd and rot == 0) else -5.08 if rot == 0 else 0)
                items.append([Sym("symbol"), [Sym("lib_id"), lib], [Sym("at"), ex, ey, rot], [Sym("unit"), 1],
                              [Sym("in_bom"), Sym("yes")], [Sym("on_board"), Sym("yes")], [Sym("dnp"), Sym("no")],
                              [Sym("uuid"), pu],
                              prop("Reference", ref, ex, ey, 0, hide=True),
                              prop("Value", n, ex + (dx * 3), vy, 1),
                              prop("Footprint", "", ex, ey, 2, hide=True),
                              prop("Datasheet", "", ex, ey, 3, hide=True),
                              [Sym("pin"), "1", [Sym("uuid"), U(sheet_name, "pwr", pwr_count[0], "p")]],
                              [Sym("instances"), [Sym("project"), PROJECT,
                               [Sym("path"), "/%s/%s" % (root_uuid, sheet_uuid), [Sym("reference"), ref], [Sym("unit"), 1]]]]])
            else:
                glob = len(net_sheets[n]) > 1
                ang = {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): 270}[(dx, dy)]
                just = "left" if ang in (0, 90) else "right"
                if glob:
                    items.append([Sym("global_label"), n, [Sym("shape"), Sym("bidirectional")],
                                  [Sym("at"), ex, ey, ang], [Sym("fields_autoplaced")],
                                  font(justify=just), [Sym("uuid"), U(sheet_name, comp["ref"], "gl", p["number"])],
                                  [Sym("property"), "Intersheetrefs", "${INTERSHEET_REFS}", [Sym("at"), ex, ey, 0],
                                   font(hide=True)]])
                else:
                    items.append([Sym("label"), n, [Sym("at"), ex, ey, ang], [Sym("fields_autoplaced")],
                                  font(justify=just + " bottom"), [Sym("uuid"), U(sheet_name, comp["ref"], "ll", p["number"])]])

    paper = "A3"
    if page_w > 420 or page_h > 297:
        paper = "A2"
    if page_w > 594 or page_h > 420:
        paper = "A1"
    libs = [Sym("lib_symbols")] + list(lib_used.values())
    doc = [Sym("kicad_sch"), [Sym("version"), 20230121], [Sym("generator"), Sym("eeschema")],
           [Sym("uuid"), sheet_uuid], [Sym("paper"), paper],
           [Sym("title_block"), [Sym("title"), title], [Sym("date"), DATE], [Sym("rev"), REV],
            [Sym("company"), "Vaccino - SEM-G4 48V/1kW BLDC/PMSM sürücü"],
            [Sym("comment"), 1, "Otomatik üretildi: tools/gen_sch.py (kaynak: tools/design.py)"],
            [Sym("comment"), 2, "rev 0.3: yurt içi tedarik edilebilir parçalar, 2 katman PCB"]],
           libs] + items
    return doc


def main(outdir):
    comps, syms, net_sheets = build()
    os.makedirs(outdir, exist_ok=True)
    root_uuid = U("root")
    sheet_nodes = []
    for i, (name, title) in enumerate(design.SHEETS):
        su = U("sheet", name)
        page = str(i + 2)
        doc = make_sheet(name, title, comps, syms, net_sheets, root_uuid, su, page)
        with open(os.path.join(outdir, name + ".kicad_sch"), "w") as f:
            f.write(dump(doc) + "\n")
        # A4 frame is 297 x 210 mm with a 10 mm border: three 76 mm boxes per row fit inside
        x, y = 22 + (i % 3) * 88, 35 + (i // 3) * 58
        sheet_nodes.append([Sym("sheet"), [Sym("at"), x, y], [Sym("size"), 76, 36],
                            [Sym("fields_autoplaced")],
                            [Sym("stroke"), [Sym("width"), 0.1524], [Sym("type"), Sym("solid")]],
                            [Sym("fill"), [Sym("color"), 0, 0, 0, 0.0]],
                            [Sym("uuid"), su],
                            [Sym("property"), "Sheetname", title, [Sym("at"), x, y - 0.7, 0],
                             font(justify="left bottom")],
                            [Sym("property"), "Sheetfile", name + ".kicad_sch", [Sym("at"), x, y + 36.6, 0],
                             font(justify="left top")],
                            [Sym("instances"), [Sym("project"), PROJECT,
                             [Sym("path"), "/" + root_uuid, [Sym("page"), page]]]]])
    notes = [
        "SEM-G4 — Shell Eco-marathon için 48 V / 1 kW üç fazlı FOC motor sürücü",
        "MCU: STM32F407VGT6 (CAN, FPU, 3 ADC ile eş zamanlı faz akımı örnekleme)",
        "Güç katı: 3x IR2110S + 6x IRFB4110 (TO-220, 100 V, 3.7 mΩ) + 3x 5 mΩ şönt, TLV9062 kuvvetlendirici (G = 4.7)",
        "Koruma: LM393 aşırı akım (~60 A) / aşırı gerilim (57.5 V) + acil durdurma -> 74HC00 -> IR2110S SD (SD_HW)",
        "Besleme: XL7015 (48->12 V) -> MP1584 (12->5 V) -> AMS1117 (5->3.3 V).  Bütün parçalar yurt içi",
        "Plan, BOM ve doğrulama listesi: ../docs/PLAN.md",
    ]
    texts = [[Sym("text"), t, [Sym("at"), 22, 150 + 6 * k, 0], font(2.0 if k == 0 else 1.5, justify="left bottom"),
              [Sym("uuid"), U("root", "txt", k)]] for k, t in enumerate(notes)]
    root = [Sym("kicad_sch"), [Sym("version"), 20230121], [Sym("generator"), Sym("eeschema")],
            [Sym("uuid"), root_uuid], [Sym("paper"), "A4"],
            [Sym("title_block"), [Sym("title"), "SEM-G4 48V 1kW Motor Sürücü"], [Sym("date"), DATE],
             [Sym("rev"), REV], [Sym("company"), "Vaccino"]],
            [Sym("lib_symbols")]] + sheet_nodes + texts + [
            [Sym("sheet_instances"), [Sym("path"), "/", [Sym("page"), "1"]]]]
    with open(os.path.join(outdir, PROJECT + ".kicad_sch"), "w") as f:
        f.write(dump(root) + "\n")
    # project file
    pro = os.path.join(outdir, PROJECT + ".kicad_pro")
    if not os.path.exists(pro):
        import json
        json.dump({"meta": {"filename": PROJECT + ".kicad_pro", "version": 1},
                   "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
                   "sheets": [[root_uuid, ""]] + [[U("sheet", n), t] for n, t in design.SHEETS],
                   "boards": [], "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []}},
                  open(pro, "w"), indent=2)
    print("OK: %d bileşen, %d sayfa -> %s" % (len([c for c in comps if not c["ref"].startswith("#")]),
                                               len(design.SHEETS), outdir))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "../kicad")
