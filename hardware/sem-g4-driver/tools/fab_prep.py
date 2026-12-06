"""Manufacturing preparation of the routed board (idempotent, run after routing):

  - reference designators -> Fab layers (assembly drawing); silkscreen keeps only labels that
    meet JLCPCB rules (>= 1.0 mm text, >= 0.15 mm line, >= 0.15 mm from pads)
  - connector / LED / button / test-point labels, battery polarity, HV warning, board info
  - Shell + Vaccino logos (from platform/assets/branding) on F.SilkS (small) and B.SilkS (large)
  - 3 global fiducials for SMT assembly
  - vias tented (covered by solder mask)

Usage: python3 fab_prep.py BOARD.kicad_pcb
"""
import os
import sys
import numpy as np
import pcbnew
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
BRAND = os.path.normpath(os.path.join(HERE, "../../../platform/assets/branding"))
MM = pcbnew.FromMM
OX, OY, BW, BH = 50.0, 50.0, 140.0, 100.0
TAG = "FAB_PREP"
TXT_H, TXT_T = 1.2, 0.18          # label text: JLCPCB min 1.0 mm / 0.15 mm
PAD_CLR = 0.25                    # silkscreen to pad clearance (JLCPCB min 0.15 mm)

board = None
group = None
occ = {}                          # side -> boolean grid (0.1 mm) of keep-out for new silkscreen
G = 0.1


def P(x, y):
    return pcbnew.VECTOR2I(MM(OX + x), MM(OY + y))


# ------------------------------------------------------------------ occupancy
def frange(a, b, st):
    n = int(round((b - a) / st))
    return [a + i * st for i in range(n + 1)]


def build_occupancy():
    global BW, BH
    bb = board.GetBoardEdgesBoundingBox()          # the board grew past the old 140 x 100 constant
    BW, BH = pcbnew.ToMM(bb.GetRight()) - OX, pcbnew.ToMM(bb.GetBottom()) - OY
    nx, ny = int(BW / G), int(BH / G)
    for side, cu, silk, crt in (("F", pcbnew.F_Cu, pcbnew.F_SilkS, pcbnew.F_CrtYd),
                                ("B", pcbnew.B_Cu, pcbnew.B_SilkS, pcbnew.B_CrtYd)):
        m = np.zeros((ny, nx), bool)

        def mark(bb, pad):
            x0 = int(max(0, (pcbnew.ToMM(bb.GetLeft()) - OX - pad) / G))
            x1 = int(min(nx - 1, (pcbnew.ToMM(bb.GetRight()) - OX + pad) / G))
            y0 = int(max(0, (pcbnew.ToMM(bb.GetTop()) - OY - pad) / G))
            y1 = int(min(ny - 1, (pcbnew.ToMM(bb.GetBottom()) - OY + pad) / G))
            if x1 >= x0 and y1 >= y0:
                m[y0:y1 + 1, x0:x1 + 1] = True

        for fp in board.GetFootprints():
            for pd in fp.Pads():
                if pd.IsOnLayer(cu) or pd.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
                    mark(pd.GetBoundingBox(), PAD_CLR)
            for item in fp.GraphicalItems():
                if item.GetLayer() == silk:
                    mark(item.GetBoundingBox(), 0.15)
            c = fp.GetCourtyard(crt)
            if not c.IsEmpty() and fp.GetReference().startswith(("H",)):
                mark(c.BBox(), 0.2)
        for d in board.GetDrawings():
            if d.GetLayer() == silk:
                mark(d.GetBoundingBox(), 0.2)
        e = int(1.0 / G)
        m[:e, :] = m[-e:, :] = True
        m[:, :e] = m[:, -e:] = True
        occ[side] = m


def free(side, x0, y0, x1, y1):
    m = occ[side]
    a, b = int(x0 / G), int(x1 / G)
    c, d = int(y0 / G), int(y1 / G)
    if a < 0 or c < 0 or b >= m.shape[1] or d >= m.shape[0]:
        return False
    return not m[c:d + 1, a:b + 1].any()


def reserve(side, x0, y0, x1, y1, pad=0.2):
    m = occ[side]
    a, b = max(0, int((x0 - pad) / G)), min(m.shape[1] - 1, int((x1 + pad) / G))
    c, d = max(0, int((y0 - pad) / G)), min(m.shape[0] - 1, int((y1 + pad) / G))
    m[c:d + 1, a:b + 1] = True


# ---------------------------------------------------------------- text helpers
def add_text(s, x, y, size=TXT_H, side="F", bold=False, angle=0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    if angle:
        t.SetTextAngleDegrees(angle)
    t.SetLayer(pcbnew.F_SilkS if side == "F" else pcbnew.B_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
    t.SetTextThickness(MM(max(TXT_T, size * (0.2 if bold else 0.15))))
    t.SetPosition(P(x, y))
    if side == "B":
        t.SetMirrored(True)
    board.Add(t)
    group.AddItem(t)
    bb = t.GetBoundingBox()
    reserve(side, pcbnew.ToMM(bb.GetLeft()) - OX, pcbnew.ToMM(bb.GetTop()) - OY,
            pcbnew.ToMM(bb.GetRight()) - OX, pcbnew.ToMM(bb.GetBottom()) - OY)
    return pcbnew.ToMM(bb.GetWidth()), pcbnew.ToMM(bb.GetHeight())


def place_text(s, x, y, size=TXT_H, side="F", bold=False, also=()):
    """Free-standing text: search around (x, y), then around each spot in `also`, for a place that
    keeps silkscreen rules."""
    w, h = text_size_mm(s, size)
    for ax, ay in ((x, y),) + tuple(also):
        for dy in (0, -1.5, 1.5, -3, 3, -4.5, 4.5):
            for dx in (0, -3, 3, -6, 6, -10, 10, -15, 15):
                cx, cy = ax + dx, ay + dy
                if free(side, cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2):
                    return add_text(s, cx, cy, size, side, bold)
    print("UYARI: '%s' için yer bulunamadı" % s)


def text_size_mm(s, size):
    return len(s) * size * 0.85 + size * 0.3, size * 1.35


def label_near(fp, s, size=TXT_H, side="F", prefer=("top", "bottom", "left", "right")):
    c = fp.GetCourtyard(pcbnew.F_CrtYd if side == "F" else pcbnew.B_CrtYd)
    bb = c.BBox() if not c.IsEmpty() else fp.GetBoundingBox(False, False)
    l, t = pcbnew.ToMM(bb.GetLeft()) - OX, pcbnew.ToMM(bb.GetTop()) - OY
    r, b = pcbnew.ToMM(bb.GetRight()) - OX, pcbnew.ToMM(bb.GetBottom()) - OY
    cx, cy = (l + r) / 2, (t + b) / 2
    w, h = text_size_mm(s, size)
    cands = {
        "top": (cx, t - h / 2 - 0.25), "bottom": (cx, b + h / 2 + 0.25),
        "left": (l - w / 2 - 0.3, cy), "right": (r + w / 2 + 0.3, cy),
    }
    for key in prefer:
        for shift in (0, -1.5, 1.5, -3, 3):
            x, y = cands[key]
            if key in ("top", "bottom"):
                x += shift
            else:
                y += shift
            if free(side, x - w / 2, y - h / 2, x + w / 2, y + h / 2):
                add_text(s, x, y, size, side)
                reserve(side, x - w / 2, y - h / 2, x + w / 2, y + h / 2)
                return True
    # tall, narrow parts (edge connectors): try the text turned 90 degrees along the long side
    for x in (l - h / 2 - 0.3, r + h / 2 + 0.3):
        for shift in (0, -1.5, 1.5, -3, 3):
            y = cy + shift
            if free(side, x - h / 2, y - w / 2, x + h / 2, y + w / 2):
                add_text(s, x, y, size, side, angle=90)
                reserve(side, x - h / 2, y - w / 2, x + h / 2, y + w / 2)
                return True
    return False


# --------------------------------------------------------------------- logos
def logo(png, mask_fn, size_mm, cx, cy, side):
    """Bitmap -> silkscreen polygons (row runs merged vertically)."""
    im = np.asarray(Image.open(png).convert("RGB")).astype(int)
    mk = mask_fn(im[..., 0], im[..., 1], im[..., 2])
    ys, xs = np.nonzero(mk)
    mk = mk[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    h, w = mk.shape
    px = size_mm / max(w, h)
    # resample to ~0.05 mm pixels
    scale = max(1, int(round(0.05 / px)))
    if scale > 1:
        mk = mk[::scale, ::scale]
        px *= scale
        h, w = mk.shape
    layer = pcbnew.F_SilkS if side == "F" else pcbnew.B_SilkS
    x0 = cx - w * px / 2
    y0 = cy - h * px / 2
    open_runs = {}            # (start, end) -> top row
    n = 0

    def emit(a, bnd, top, bottom):
        nonlocal n
        xa, xb = a, bnd
        if side == "B":                       # mirror artwork for the bottom side
            xa, xb = w - bnd, w - a
        s = pcbnew.PCB_SHAPE(board)
        s.SetShape(pcbnew.SHAPE_T_RECT)
        s.SetLayer(layer)
        s.SetFilled(True)
        s.SetWidth(0)
        s.SetStart(P(x0 + xa * px, y0 + top * px))
        s.SetEnd(P(x0 + xb * px, y0 + bottom * px))
        board.Add(s)
        group.AddItem(s)
        n += 1

    for yy in range(h + 1):
        runs = set()
        if yy < h:
            row = mk[yy]
            xx = 0
            while xx < w:
                if row[xx]:
                    st = xx
                    while xx < w and row[xx]:
                        xx += 1
                    runs.add((st, xx))
                else:
                    xx += 1
        for run in list(open_runs):
            if run not in runs:
                emit(run[0], run[1], open_runs.pop(run), yy)
        for run in runs:
            open_runs.setdefault(run, yy)
    reserve(side, x0, y0, x0 + w * px, y0 + h * px, 0.5)
    return n


def shell_mask(r, g, b):
    return (r > 170) & (g < 110) & (b < 110)                 # red outline + ribs


def vaccino_mask(r, g, b):
    return (r > 110) & (g > 70) & (b < 90) & (r > b + 40)    # gold lion


# ----------------------------------------------------------------- fiducials
def fiducials():
    lib = "/usr/share/kicad/footprints/Fiducial.pretty"
    cands = [(3.5, 44.0), (BW - 3.5, 44.0), (3.5, BH - 10.0), (BW - 12.0, BH - 3.0), (40.0, BH - 3.0),
             (BW - 3.5, 70.0), (25.0, 44.0), (BW / 2, BH - 3.0)]
    tracks = [t for t in board.GetTracks()]
    placed = []
    for x, y in cands:
        if len(placed) == 3:
            break
        if not free("F", x - 1.6, y - 1.6, x + 1.6, y + 1.6):
            continue
        ok = True
        for t in tracks:
            bb = t.GetBoundingBox()
            if (pcbnew.ToMM(bb.GetLeft()) - OX < x + 2.0 and pcbnew.ToMM(bb.GetRight()) - OX > x - 2.0 and
                    pcbnew.ToMM(bb.GetTop()) - OY < y + 2.0 and pcbnew.ToMM(bb.GetBottom()) - OY > y - 2.0):
                ok = False
                break
        if not ok:
            continue
        fp = pcbnew.FootprintLoad(lib, "Fiducial_1mm_Mask2mm")
        fp.SetFPID(pcbnew.LIB_ID("Fiducial", "Fiducial_1mm_Mask2mm"))
        fp.SetReference("FID%d" % (len(placed) + 1))
        fp.Reference().SetLayer(pcbnew.F_Fab)
        fp.SetPosition(P(x, y))
        board.Add(fp)
        group.AddItem(fp)
        reserve("F", x - 2.0, y - 2.0, x + 2.0, y + 2.0, 0)
        placed.append((x, y))
    return placed


# ----------------------------------------------------------------------- main
LABELS = {  # reference value -> silkscreen label
    "BATT+": "BAT +", "BATT-": "BAT -", "HALL/TEMP": "HALL", "THROTTLE": "GAZ/FREN", "CAN": "CAN",
    "UART": "UART", "I2C": "I2C", "ESTOP": "ESTOP", "SWD": "SWD",
    "RESET": "RST", "YEŞİL PWR": "PWR", "YEŞİL RUN": "RUN", "KIRMIZI FAULT": "FAULT",
    "CAN TERM": "120R", "FAN 12V": "FAN", "NTC BAR": "NTC",
}


def trim_silk_lines_at_circles():
    """Large radial capacitors: their silkscreen circle cuts across the outline of neighbouring parts
    (rev 0.3.1, 16 mm caps next to the IR2110S).  Shorten other footprints' straight silk lines so
    they stop 0.15 mm outside each circle; lines wholly inside are dropped."""
    circles = []
    for fp in board.GetFootprints():
        for it in fp.GraphicalItems():
            if it.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS) and getattr(it, "GetShape", None) \
                    and it.GetShape() == pcbnew.SHAPE_T_CIRCLE:
                c = it.GetCenter()
                circles.append((fp, it.GetLayer(), pcbnew.ToMM(c.x), pcbnew.ToMM(c.y),
                                pcbnew.ToMM(it.GetRadius()) + pcbnew.ToMM(it.GetWidth()) / 2 + 0.15))
    n = 0
    todo = []
    for fp in board.GetFootprints():
        for it in fp.GraphicalItems():
            todo.append((fp, it))
    removes, adds = [], []
    for fp, it in todo:
        if True:
            if not (getattr(it, "GetShape", None) and it.GetShape() == pcbnew.SHAPE_T_SEGMENT):
                continue
            for cfp, lay, cx, cy, r in circles:
                if cfp is fp or lay != it.GetLayer():
                    continue
                w = pcbnew.ToMM(it.GetWidth()) / 2
                ax, ay = pcbnew.ToMM(it.GetStart().x), pcbnew.ToMM(it.GetStart().y)
                bx, by = pcbnew.ToMM(it.GetEnd().x), pcbnew.ToMM(it.GetEnd().y)
                R = r + w
                dx, dy = bx - ax, by - ay
                A = dx * dx + dy * dy
                if A == 0:
                    continue
                B = 2 * (dx * (ax - cx) + dy * (ay - cy))
                C = (ax - cx) ** 2 + (ay - cy) ** 2 - R * R
                disc = B * B - 4 * A * C
                if disc <= 0:
                    continue
                t1, t2 = (-B - disc ** 0.5) / (2 * A), (-B + disc ** 0.5) / (2 * A)
                if t2 <= 0 or t1 >= 1:
                    continue
                keep = []
                if t1 > 0:
                    keep.append((0.0, t1))
                if t2 < 1:
                    keep.append((t2, 1.0))
                pt = lambda t: pcbnew.VECTOR2I(pcbnew.FromMM(ax + dx * t), pcbnew.FromMM(ay + dy * t))
                if not keep:
                    removes.append((fp, it))
                elif len(keep) == 1:
                    it.SetStart(pt(keep[0][0]))
                    it.SetEnd(pt(keep[0][1]))
                    it.SetLocalCoord()
                else:
                    it.SetEnd(pt(keep[0][1]))
                    it.SetLocalCoord()
                    adds.append((fp, it, pt(keep[1][0]), pt(1.0)))
                n += 1
                break
    for fp, it, a, b in adds:
        dup = pcbnew.FP_SHAPE(fp, pcbnew.SHAPE_T_SEGMENT)
        dup.SetLayer(it.GetLayer())
        dup.SetWidth(it.GetWidth())
        dup.SetStart(a)
        dup.SetEnd(b)
        dup.SetLocalCoord()
        fp.Add(dup)
    for fp, it in removes:          # wholly inside a capacitor outline: shrink to nothing visible
        it.SetEnd(it.GetStart())
        it.SetWidth(0)
    return n


def main(path):
    global board, group
    board = pcbnew.LoadBoard(path)
    # idempotency: remove the previous run, save and reload (in-place removal confuses the SWIG proxy)
    old = [g for g in board.Groups() if g.GetName() == TAG]
    phase_txt = [d for d in board.GetDrawings()
                 if isinstance(d, pcbnew.PCB_TEXT) and d.GetText().startswith("PHASE ")
                 and d.GetParentGroup() is None]
    if old or phase_txt:
        for g in old:
            for it in list(g.GetItems()):
                board.Delete(it)
            board.Delete(g)
        for d in phase_txt:               # gen_pcb's labels sat on the M4 pad; re-placed below
            board.Delete(d)
        board.Save(path)
        board = pcbnew.LoadBoard(path)
    group = pcbnew.PCB_GROUP(board)
    group.SetName(TAG)
    board.Add(group)

    # 1. reference designators -> Fab
    for fp in board.GetFootprints():
        ref = fp.Reference()
        back = fp.GetLayer() == pcbnew.B_Cu
        ref.SetLayer(pcbnew.B_Fab if back else pcbnew.F_Fab)
        ref.SetTextSize(pcbnew.VECTOR2I(MM(0.6), MM(0.6)))
        ref.SetTextThickness(MM(0.09))
        fp.Value().SetVisible(False)
    # gen_pcb's "PHASE x" texts are fine (1.2 mm / 0.18 mm); enlarge stroke to the rule
    for d in board.GetDrawings():
        if isinstance(d, pcbnew.PCB_TEXT) and d.GetLayer() == pcbnew.F_SilkS:
            d.SetTextThickness(MM(max(TXT_T, pcbnew.ToMM(d.GetTextThickness()))))
    # trim_silk_lines_at_circles()   # not needed after the rev 0.3.1 logo move; kept for reference
    build_occupancy()
    # logo areas are drawn later; keep labels out of them.  rev 0.3.1: the front logos look for a free
    # square in the 10 mm columns between the 16 mm DC-link capacitors (pads avoided; vias are tented)
    logo_pos = {}
    cols = [(x, y) for x in (27.6, 53.6, 79.6) for y in frange(42, 56, 0.25)]
    for key, side, size, cands in (("shell_F", "F", 7.0, cols), ("lion_F", "F", 7.0, cols),
                                   ("shell_B", "B", 20.0, [(13.0, 78.0)]), ("lion_B", "B", 20.0, [(51.0, 84.0)])):
        for cx, cy in cands:
            if side == "B" or free(side, cx - size / 2, cy - size / 2, cx + size / 2, cy + size / 2):
                logo_pos[key] = (size, cx, cy)
                reserve(side, cx - size / 2, cy - size / 2, cx + size / 2, cy + size / 2)
                break
        else:
            print("UYARI: %s logosu için boş yer yok, atlandı" % key)

    # 2. fiducials first (they need copper-free space), then labels
    fids = fiducials()
    missing = []
    for fp in board.GetFootprints():
        if fp.GetValue().startswith("PHASE_"):
            if not label_near(fp, "PHASE " + fp.GetValue()[-1], TXT_H, "F", ("bottom", "right", "left", "top")):
                missing.append(fp.GetReference())
    for fp in board.GetFootprints():
        v = fp.GetValue()
        if v in LABELS:
            size = 2.0 if v.startswith("BATT") else TXT_H
            if not label_near(fp, LABELS[v], size) and not label_near(fp, LABELS[v], size, "B"):
                missing.append(fp.GetReference())
        elif fp.GetReference().startswith("TP"):
            if not label_near(fp, v.replace("+BATT", "BAT"), 1.0):
                missing.append(fp.GetReference())

    # 3. logos and board info
    shell_png = os.path.join(BRAND, "shell-logo.png")
    lion_png = os.path.join(BRAND, "vaccino-logo.png")
    # rev 0.3.1: front logos in the 10 mm gaps between the 16 mm DC-link capacitors (centre line y 44.25)
    nf = 0
    if "shell_F" in logo_pos:
        nf += logo(shell_png, shell_mask, *logo_pos["shell_F"], "F")
    if "lion_F" in logo_pos:
        nf += logo(lion_png, vaccino_mask, *logo_pos["lion_F"], "F")
    place_text("SEM-G4  48V 1kW  rev0.3.1", 43.0, 57.5, 1.2, "F",
               also=((110.0, 32.0), (110.0, 45.0), (70.0, 92.0), (30.0, 80.0)))
    nb = logo(shell_png, shell_mask, 20.0, 13.0, 78.0, "B")
    nb += logo(lion_png, vaccino_mask, 20.0, 51.0, 84.0, "B")
    place_text("VACCINO", 51.0, 96.2, 2.0, "B", bold=True)
    place_text("SHELL ECO-MARATHON", 13.0, 90.0, 1.4, "B")
    place_text("SEM-G4 MOTOR DRIVER  rev0.3.1  2026", 90.0, 96.2, 1.4, "B")
    place_text("48 V NOM / 60 V MAX", 20.0, 33.0, 1.4, "B", bold=True)
    place_text("HIGH CURRENT", 20.0, 36.0, 1.4, "B", bold=True)


    # 5. tent vias
    pp = board.GetPlotOptions()
    pp.SetPlotViaOnMaskLayer(False)
    board.SetPlotOptions(pp)

    board.Save(path)
    print("fab_prep: etiketler eklendi, logolar %d (ön) + %d (arka) poligon, fiducial %d: %s" % (nf, nb, len(fids), fids))
    if missing:
        print("UYARI: etiket için yer bulunamadı:", ", ".join(missing))


if __name__ == "__main__":
    main(sys.argv[1])
