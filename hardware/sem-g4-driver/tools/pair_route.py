"""Route the current-sense lines as coupled (differential) pairs, before Freerouting.

Why: the shunt voltage is a few mV per amp and the phase current switches at 20 kHz right next to
it.  Any loop between the + and - sense lines picks up that magnetic field, so the two lines of a
pair must run side by side (0.25 mm tracks, 0.2 mm gap) instead of taking separate paths.

Pairs (per phase X = A, B, C):
  SHX_P / SHX_N : Kelvin tap at the shunt (net-tie stubs from route_power.py) -> 1k input resistors
  ISX_P / ISX_N : 1 nF differential filter capacitor -> op-amp inputs
Each pair = a shared trunk (grid A*, both tracks offset from one centre line) plus a short private
fan-out at each end.  All tracks are on F.Cu and locked, so Freerouting keeps them.  If the + and -
lines would have to cross between the two ends, the two 1k resistors swap places (same part).

Usage: python3 pair_route.py BOARD.kicad_pcb
"""
import heapq
import math
import sys
import numpy as np
from matplotlib.path import Path
import pcbnew

G = 0.1                 # grid (mm)
W = 0.25                # track width
D = 0.225               # centre line -> track centre (gap 0.2 mm)
MARGIN = 0.07           # grid rounding allowance
LAYER = pcbnew.F_Cu      # pads / anchors
VIA_D, VIA_H, VIA_COST = 0.6, 0.3, 25.0
OX, OY = 50.0, 50.0
CLR = {"HV": 0.6, "Power": 0.25}
AMP_PINS = {"A": ("U7", "3", "2"), "B": ("U7", "5", "6"), "C": ("U8", "3", "2")}   # (+, -)
DIRS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]
mm, nm = pcbnew.ToMM, pcbnew.FromMM


def short(n):
    return n.split("/")[-1]


class Grid:
    def __init__(self, b):
        self.b = b
        bb = b.GetBoardEdgesBoundingBox()
        self.x0, self.y0 = mm(bb.GetLeft()), mm(bb.GetTop())
        self.nx = int(round(mm(bb.GetWidth()) / G)) + 1
        self.ny = int(round(mm(bb.GetHeight()) / G)) + 1
        self.items = [(p.GetNetname(), p.GetNetClassName(), p) for p in b.GetPads()]
        self.items += [(t.GetNetname(), t.GetNetClassName(), t) for t in b.GetTracks()]
        self.zones = list(b.Zones())
        self.holes = [(mm(p.GetPosition().x), mm(p.GetPosition().y), mm(p.GetDrillSize().x) / 2)
                      for p in b.GetPads() if p.GetDrillSize().x > 0]
        self.holes += [(mm(v.GetPosition().x), mm(v.GetPosition().y), mm(v.GetDrill()) / 2)
                       for v in b.GetTracks() if v.Type() == pcbnew.PCB_VIA_T]

    def cell(self, x, y):
        return int(round((x - self.x0) / G)), int(round((y - self.y0) / G))

    def xy(self, i, j):
        return self.x0 + i * G, self.y0 + j * G

    def fill_poly(self, grid, poly):
        for k in range(poly.OutlineCount()):
            o = poly.Outline(k)
            pts = np.array([(mm(o.CPoint(i).x), mm(o.CPoint(i).y)) for i in range(o.PointCount())])
            if len(pts) < 3:
                continue
            i0, j0 = self.cell(pts[:, 0].min(), pts[:, 1].min())
            i1, j1 = self.cell(pts[:, 0].max(), pts[:, 1].max())
            i0, j0, i1, j1 = max(i0 - 1, 0), max(j0 - 1, 0), min(i1 + 1, self.nx - 1), min(j1 + 1, self.ny - 1)
            if i1 < i0 or j1 < j0:
                continue
            ii, jj = np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1), indexing="ij")
            q = np.stack([self.x0 + ii.ravel() * G, self.y0 + jj.ravel() * G], axis=1)
            inside = Path(pts).contains_points(q).reshape(ii.shape)
            grid[i0:i1 + 1, j0:j1 + 1] |= inside

    def fill_seg(self, grid, x1, y1, x2, y2, r):
        i0, j0 = self.cell(min(x1, x2) - r, min(y1, y2) - r)
        i1, j1 = self.cell(max(x1, x2) + r, max(y1, y2) + r)
        i0, j0, i1, j1 = max(i0, 0), max(j0, 0), min(i1, self.nx - 1), min(j1, self.ny - 1)
        if i1 < i0 or j1 < j0:
            return
        ii, jj = np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1), indexing="ij")
        px, py = self.x0 + ii * G, self.y0 + jj * G
        dx, dy = x2 - x1, y2 - y1
        L2 = dx * dx + dy * dy
        t = np.zeros_like(px) if L2 == 0 else np.clip(((px - x1) * dx + (py - y1) * dy) / L2, 0, 1)
        grid[i0:i1 + 1, j0:j1 + 1] |= (px - x1 - t * dx) ** 2 + (py - y1 - t * dy) ** 2 < r * r

    def via_ok(self, own):
        """Cells where a 0.6/0.3 mm via of the pair can go: copper clear on both layers and
        0.5 mm drill-to-drill to every other hole."""
        ok = ~(self.blocked(own, VIA_D / 2, pcbnew.F_Cu) | self.blocked(own, VIA_D / 2, pcbnew.B_Cu))
        hg = np.zeros((self.nx, self.ny), dtype=bool)
        for x, y, r in self.holes:
            self.fill_seg(hg, x, y, x, y, r + VIA_H / 2 + 0.5 + MARGIN)
        return ok & ~hg

    def blocked(self, own, half, layer=pcbnew.F_Cu):
        """Cells where a centre line with copper half-width `half` would violate clearance."""
        g = np.zeros((self.nx, self.ny), dtype=bool)
        for net, cls, it in self.items:
            if short(net) in own and net:
                continue
            if isinstance(it, pcbnew.PAD):
                if not (it.IsOnLayer(layer) or it.GetDrillSize().x > 0):
                    continue
            elif it.Type() != pcbnew.PCB_VIA_T and it.GetLayer() != layer:
                continue
            infl = half + max(CLR.get(cls, 0.2), 0.2) + MARGIN
            if isinstance(it, pcbnew.PAD):
                poly = pcbnew.SHAPE_POLY_SET()
                lay = layer if it.IsOnLayer(layer) else pcbnew.F_Cu
                it.TransformShapeToPolygon(poly, lay, nm(infl + 0.01), nm(0.01))
                self.fill_poly(g, poly)
            elif it.Type() == pcbnew.PCB_VIA_T:
                p = it.GetPosition()
                self.fill_seg(g, mm(p.x), mm(p.y), mm(p.x), mm(p.y), mm(it.GetWidth()) / 2 + infl)
            else:
                s, e = it.GetStart(), it.GetEnd()
                self.fill_seg(g, mm(s.x), mm(s.y), mm(e.x), mm(e.y), mm(it.GetWidth()) / 2 + infl)
        for z in self.zones:
            if not z.IsOnLayer(layer):
                continue
            if z.GetIsRuleArea():
                if not z.GetDoNotAllowTracks():
                    continue
                poly = z.Outline().CloneDropTriangulation()
                poly.Inflate(nm(half + MARGIN), 16)
            elif z.GetNetname() == "GND":
                continue                          # the pour re-fills around the pair
            else:
                poly = z.Outline().CloneDropTriangulation()
                poly.Inflate(nm(half + max(CLR.get(z.GetNetClassName(), 0.2), 0.2) + MARGIN), 16)
            self.fill_poly(g, poly)
        e = int(math.ceil((0.5 + half) / G))      # copper-to-edge 0.5 mm
        g[:e, :] = g[-e:, :] = True
        g[:, :e] = g[:, -e:] = True
        return g


def astar(blk, starts, goals, turn=(0.0, 0.25, 0.9)):
    """8-connected A* with turn penalties; >90 degree turns are not allowed.  starts / goals: sets
    of cells.  Returns the list of cells or None."""
    goals = set(goals)
    gl = list(goals)
    gx = np.array([c[0] for c in gl]); gy = np.array([c[1] for c in gl])

    def h(c):
        dx = np.abs(gx - c[0]); dy = np.abs(gy - c[1])
        return float(np.min(np.maximum(dx, dy) + 0.4142 * np.minimum(dx, dy)))
    # bound the search to the box around starts and goals
    allc = list(starts) + gl
    bi0 = max(min(c[0] for c in allc) - 150, 0); bi1 = min(max(c[0] for c in allc) + 150, blk.shape[0] - 1)
    bj0 = max(min(c[1] for c in allc) - 150, 0); bj1 = min(max(c[1] for c in allc) + 150, blk.shape[1] - 1)
    openq, best, prev = [], {}, {}
    for s in starts:
        for d in range(8):
            st = (s[0], s[1], d)
            best[st] = 0.0
            heapq.heappush(openq, (h(s), 0.0, st))
    hc = {}
    n = 0
    while openq:
        f, g, st = heapq.heappop(openq)
        if best.get(st, 1e18) < g:
            continue
        n += 1
        if n > 3000000:
            return None
        i, j, d = st
        if (i, j) in goals:
            path = [(i, j)]
            while st in prev:
                st = prev[st]
                path.append((st[0], st[1]))
            return path[::-1]
        for nd in (d, (d + 1) % 8, (d - 1) % 8, (d + 2) % 8, (d - 2) % 8):
            dt = min((nd - d) % 8, (d - nd) % 8)
            di, dj = DIRS[nd]
            ni, nj = i + di, j + dj
            if not (bi0 <= ni <= bi1 and bj0 <= nj <= bj1) or blk[ni, nj]:
                continue
            if di and dj and (blk[i + di, j] and blk[i, j + dj]):
                continue
            ng = g + (1.4142 if di and dj else 1.0) + turn[dt] * 10
            ns = (ni, nj, nd)
            if ng < best.get(ns, 1e18):
                best[ns] = ng
                prev[ns] = st
                if (ni, nj) not in hc:
                    hc[(ni, nj)] = h((ni, nj))
                heapq.heappush(openq, (ng + hc[(ni, nj)], ng, ns))
    return None


def astar2(blk, vok, start, goal):
    """Fan-out A*: blk = {layer: grid}, layer change allowed where vok.  start/goal: (i, j, layer).
    Returns [(i, j, layer), ...] or None."""
    L = list(blk)
    gi, gj, gl = goal
    i0 = max(min(start[0], gi) - 80, 0); i1 = min(max(start[0], gi) + 80, vok.shape[0] - 1)
    j0 = max(min(start[1], gj) - 80, 0); j1 = min(max(start[1], gj) + 80, vok.shape[1] - 1)

    def h(i, j, l):
        dx, dy = abs(i - gi), abs(j - gj)
        return max(dx, dy) + 0.4142 * min(dx, dy) + (VIA_COST if l != gl else 0)
    openq, best, prev = [], {}, {}
    for d in range(8):
        st = (start[0], start[1], start[2], d)
        best[st] = 0.0
        heapq.heappush(openq, (h(*start), 0.0, st))
    n = 0
    while openq:
        f, g, st = heapq.heappop(openq)
        if best.get(st, 1e18) < g:
            continue
        n += 1
        if n > 1500000:
            return None
        i, j, l, d = st
        if (i, j, l) == goal:
            path = [(i, j, l)]
            while st in prev:
                st = prev[st]
                path.append(st[:3])
            return path[::-1]
        moves = []
        for nd in (d, (d + 1) % 8, (d - 1) % 8, (d + 2) % 8, (d - 2) % 8):
            dt = min((nd - d) % 8, (d - nd) % 8)
            di, dj = DIRS[nd]
            moves.append((i + di, j + dj, l, nd, (1.4142 if di and dj else 1.0) + (0, 2.5, 9)[dt]))
        if vok[i, j]:
            for ol in L:
                if ol != l:
                    moves.append((i, j, ol, d, VIA_COST))
        for ni, nj, nl, nd, c in moves:
            if not (i0 <= ni <= i1 and j0 <= nj <= j1) or (blk[nl][ni, nj] and (ni, nj, nl) != goal):
                continue
            ns = (ni, nj, nl, nd)
            ng = g + c
            if ng < best.get(ns, 1e18):
                best[ns] = ng
                prev[ns] = st
                heapq.heappush(openq, (ng + h(ni, nj, nl), ng, ns))
    return None


def corners(path):
    """Cell path -> vertices where the direction changes."""
    if len(path) < 2:
        return list(path)
    out = [path[0]]
    for a, b, c in zip(path, path[1:], path[2:]):
        if (b[0] - a[0], b[1] - a[1]) != (c[0] - b[0], c[1] - b[1]):
            out.append(b)
    out.append(path[-1])
    return out


def offset(pts, d):
    """Offset an octilinear polyline (mm) by d to its left, mitred corners."""
    segs = []
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        L = math.hypot(x2 - x1, y2 - y1)
        segs.append(((x2 - x1) / L, (y2 - y1) / L))
    out = []
    for k, (x, y) in enumerate(pts):
        if k == 0:
            ux, uy = segs[0]; nx, ny = uy, -ux
            out.append((x + d * nx, y + d * ny))
        elif k == len(pts) - 1:
            ux, uy = segs[-1]; nx, ny = uy, -ux
            out.append((x + d * nx, y + d * ny))
        else:
            (ax, ay), (bx, by) = segs[k - 1], segs[k]
            n1 = (ay, -ax); n2 = (by, -bx)
            dot = n1[0] * n2[0] + n1[1] * n2[1]
            out.append((x + d * (n1[0] + n2[0]) / (1 + dot), y + d * (n1[1] + n2[1]) / (1 + dot)))
    return out


def nearest_free(blk, grid, x, y, rmax=60):
    ci, cj = grid.cell(x, y)
    for r in range(rmax):
        cand = [(ci + di, cj + dj) for di in range(-r, r + 1) for dj in range(-r, r + 1)
                if max(abs(di), abs(dj)) == r]
        cand = [c for c in cand if 0 <= c[0] < blk.shape[0] and 0 <= c[1] < blk.shape[1] and not blk[c]]
        if cand:
            return min(cand, key=lambda c: math.hypot(c[0] - ci, c[1] - cj))
    return None


def add_track(b, net, pts, layer=LAYER, locked=True):
    ni = b.FindNet(net)
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        if math.hypot(x2 - x1, y2 - y1) < 1e-4:
            continue
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(pcbnew.VECTOR2I(nm(x1), nm(y1)))
        t.SetEnd(pcbnew.VECTOR2I(nm(x2), nm(y2)))
        t.SetWidth(nm(W))
        t.SetLayer(layer)
        t.SetNet(ni)
        t.SetLocked(locked)
        b.Add(t)


def add_via(b, net, x, y):
    v = pcbnew.PCB_VIA(b)
    v.SetPosition(pcbnew.VECTOR2I(nm(x), nm(y)))
    v.SetWidth(nm(VIA_D))
    v.SetDrill(nm(VIA_H))
    v.SetNet(b.FindNet(net))
    v.SetLocked(True)
    b.Add(v)


def emit(b, net, grid, path, head=None, tail=None):
    """Fan-out cell path [(i, j, layer)] -> tracks per layer run + vias at layer changes."""
    runs, cur = [], [path[0]]
    for c in path[1:]:
        if c[2] != cur[-1][2]:
            runs.append(cur)
            cur = [c]
        else:
            cur.append(c)
    runs.append(cur)
    for k, run in enumerate(runs):
        pts = [grid.xy(i, j) for i, j in corners([(c[0], c[1]) for c in run])] if len(run) > 1 else [grid.xy(*run[0][:2])]
        if k == 0 and head:
            pts = [head] + pts
        if k == len(runs) - 1 and tail:
            pts = pts + [tail]
        add_track(b, net, pts, run[0][2])
        if k:
            add_via(b, net, *grid.xy(*run[0][:2]))


def fp_by_ref(b, ref):
    return next(f for f in b.GetFootprints() if f.GetReference() == ref)


def pad_net(fp, net):
    return next(p for p in fp.Pads() if short(p.GetNetname()) == net)


def anchor_stub(b, net):
    """End of the Kelvin stub that route_power.py drew from the net tie (free end), else the tie pad."""
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_TRACE_T and short(t.GetNetname()) == net:
            e = t.GetEnd()
            return mm(e.x), mm(e.y)
    for p in b.GetPads():
        if short(p.GetNetname()) == net and p.GetParent().IsNetTie():
            return mm(p.GetPosition().x), mm(p.GetPosition().y)


def full_name(b, n):
    for k in b.GetNetsByName().keys():
        if short(str(k)) == n:
            return str(k)
    raise KeyError(n)


def unit(dx, dy):
    L = math.hypot(dx, dy) or 1.0
    return dx / L, dy / L


def side(pt, a, bpt):
    """True if pt is on the 'left' (+normal (uy, -ux)) of the direction a->bpt."""
    dx, dy = bpt[0] - a[0], bpt[1] - a[1]
    return (dx * (pt[1] - a[1]) - dy * (pt[0] - a[0])) < 0


def snap_ends(cpts, a, z, tol=0.35):
    """Move the first / last centre-line corner onto the exact end points a / z when the grid
    search left them a little off (so the two lines split symmetrically to their pads / vias)."""
    if math.dist(cpts[0], a) <= tol:
        cpts[0] = a
    if math.dist(cpts[-1], z) <= tol:
        cpts[-1] = z
    return cpts


def pside(p0, p1, vp, vn):
    """True if, travelling p0 -> p1, the P end vp lies 'left' of the N end vn (same convention as side())."""
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]
    return dx * (vp[1] - vn[1]) - dy * (vp[0] - vn[0]) < 0


def trunk(b, own, a, z, layers=(pcbnew.F_Cu, pcbnew.B_Cu)):
    """Centre line from a to z (mm) for a pair of `own` nets.  Returns (layer, [cells]) or None."""
    grid = Grid(b)
    for tl in layers:
        bt = grid.blocked(own, D + W / 2, tl)
        s, t = nearest_free(bt, grid, *a, rmax=12), nearest_free(bt, grid, *z, rmax=12)
        path = astar(bt, {s}, {t}) if s and t else None
        if path:
            return tl, grid, path
    return None


def via_pair(b, own, c, toward, rmax=3.0):
    """Two via sites 0.9 mm apart, across the direction `toward`, as close to c as possible.
    Returns (centre, site_left, site_right) or None."""
    g = Grid(b)
    vok = g.via_ok(own)
    ux, uy = unit(toward[0] - c[0], toward[1] - c[1])
    lx, ly = uy, -ux
    best = None
    r = 0.0
    while r <= rmax and best is None:
        n = max(1, int(2 * math.pi * r / 0.1))
        for k in range(n):
            x, y = c[0] + r * math.cos(2 * math.pi * k / n), c[1] + r * math.sin(2 * math.pi * k / n)
            sl, sr = (x + 0.45 * lx, y + 0.45 * ly), (x - 0.45 * lx, y - 0.45 * ly)
            if vok[g.cell(*sl)] and vok[g.cell(*sr)]:
                best = ((x, y), sl, sr)
                break
        r += 0.1
    return best


def fanout(b, net, a, z):
    """F.Cu track from a to z avoiding everything else; returns True on success."""
    g = Grid(b)
    blk = {pcbnew.F_Cu: g.blocked({net}, W / 2, pcbnew.F_Cu)}
    s, e = nearest_free(blk[pcbnew.F_Cu], g, *a, rmax=8), g.cell(*z)
    blk[pcbnew.F_Cu][e[0] - 2:e[0] + 3, e[1] - 2:e[1] + 3] = False
    fp = astar2(blk, np.zeros_like(blk[pcbnew.F_Cu]), (s[0], s[1], pcbnew.F_Cu), (e[0], e[1], pcbnew.F_Cu)) if s else None
    if fp is None:
        print("pair_route: %s: uç bağlantısı bulunamadı (%.2f, %.2f)" % (net, a[0] - OX, a[1] - OY))
        return False
    emit(b, full_name(b, net), g, fp, head=a, tail=z)
    return True


def draw_lines(b, P, N, cpts, p_left, layer, p_ends, n_ends):
    """Offset the centre line into the two tracks and join each end to its pad / via."""
    lines = {P: offset(cpts, D if p_left else -D), N: offset(cpts, -D if p_left else D)}
    for n, (e0, e1) in ((P, p_ends), (N, n_ends)):
        add_track(b, full_name(b, n), [e0] + lines[n] + [e1], layer)
    return sum(math.hypot(x2 - x1, y2 - y1) for (x1, y1), (x2, y2) in zip(cpts, cpts[1:]))


def route_is(b, ph, c, amp_pins):
    """IS pair on F.Cu: 1 nF cap pads -> op-amp inputs.  Fixes the P/N order of the 1k resistors
    (and the cap) so the two lines do not cross."""
    P, N = "IS%s_P" % ph, "IS%s_N" % ph
    pp, pn = amp_pins

    def pos(p):
        return mm(p.GetPosition().x), mm(p.GetPosition().y)

    def ends():
        cp, cn = pos(pad_net(c["C"], P)), pos(pad_net(c["C"], N))
        rc = [(mm(f.GetPosition().x), mm(f.GetPosition().y)) for f in (c["RP"], c["RN"])]
        cc = pos(c["C"])
        sd = unit(cc[0] - (rc[0][0] + rc[1][0]) / 2, cc[1] - (rc[0][1] + rc[1][1]) / 2)
        a = ((cp[0] + cn[0]) / 2 + 1.3 * sd[0], (cp[1] + cn[1]) / 2 + 1.3 * sd[1])
        return cp, cn, a, sd
    ap, an = pos(pp), pos(pn)
    ac = pos(pp.GetParent())
    # outward normal of the pad row (not the direction from the package centre, which is skewed
    # for pins that are not in the middle of the row)
    dd = unit(-(ap[1] - an[1]), ap[0] - an[0])
    if dd[0] * ((ap[0] + an[0]) / 2 - ac[0]) + dd[1] * ((ap[1] + an[1]) / 2 - ac[1]) < 0:
        dd = (-dd[0], -dd[1])
    z = ((ap[0] + an[0]) / 2 + 2.0 * dd[0], (ap[1] + an[1]) / 2 + 2.0 * dd[1])
    cp, cn, a, sd = ends()
    # P/N order: decide on the straight line a->z, make the cap side agree with the amp side
    if side(cp, a, z) != side(ap, z, (2 * z[0] - a[0], 2 * z[1] - a[1])):
        p1, p2 = c["RP"].GetPosition(), c["RN"].GetPosition()
        c["RP"].SetPosition(p2); c["RN"].SetPosition(p1)
        c["C"].SetOrientationDegrees((c["C"].GetOrientationDegrees() + 180) % 360)
        cp, cn, a, sd = ends()
    r = trunk(b, {P, N}, a, z, layers=(pcbnew.F_Cu,))
    if not r:
        print("pair_route: %s/%s: gövde yolu bulunamadı" % (P, N))
        return None
    tl, g, path = r
    cpts = [g.xy(*k) for k in corners(path)]
    if len(cpts) < 2:
        return None
    # leave the cap and arrive at the amp square to the pad row, so the lines split evenly
    cmid, amid = ((cp[0] + cn[0]) / 2, (cp[1] + cn[1]) / 2), ((ap[0] + an[0]) / 2, (ap[1] + an[1]) / 2)
    cpts = ([(cmid[0] + 0.7 * sd[0], cmid[1] + 0.7 * sd[1])] + snap_ends(cpts, a, z)
            + [(amid[0] + 1.3 * dd[0], amid[1] + 1.3 * dd[1])])
    p_left = pside(cpts[0], cpts[1], cp, cn)
    if p_left != pside(cpts[-2], cpts[-1], ap, an):
        # the real path turns the other way than the straight-line guess: swap the P/N resistors
        # (and turn the cap) so the cap end agrees with the amp end.  The trunk start (midpoint of
        # the cap pads) does not move, so the same centre line is kept.
        p1, p2 = c["RP"].GetPosition(), c["RN"].GetPosition()
        c["RP"].SetPosition(p2); c["RN"].SetPosition(p1)
        c["C"].SetOrientationDegrees((c["C"].GetOrientationDegrees() + 180) % 360)
        cp, cn, _, _ = ends()
        p_left = pside(cpts[0], cpts[1], cp, cn)
        if p_left != pside(cpts[-2], cpts[-1], ap, an):
            print("pair_route: %s/%s: hatlar uçta çaprazlanıyor" % (P, N))
            return None
    return draw_lines(b, P, N, cpts, p_left, tl, (cp, ap), (cn, an))


def route_sh(b, ph, c):
    """SH pair: Kelvin stubs at the shunt -> 1k resistors.  Trunk on F.Cu if it fits, otherwise
    on B.Cu with a via pair at each end."""
    P, N = "SH%s_P" % ph, "SH%s_N" % ph
    own = {P, N}
    sp, sn = anchor_stub(b, P), anchor_stub(b, N)
    rp = pad_net(c["RP"], P).GetPosition(); rn = pad_net(c["RN"], N).GetPosition()
    rp, rn = (mm(rp.x), mm(rp.y)), (mm(rn.x), mm(rn.y))
    oth = [mm(p.GetPosition().y) for f in (c["RP"], c["RN"]) for p in f.Pads() if short(p.GetNetname()).startswith("IS")]
    up = unit(0, (rp[1] + rn[1]) / 2 - sum(oth) / len(oth))          # away from the IS pads
    smid = ((sp[0] + sn[0]) / 2, (sp[1] + sn[1]) / 2)
    rmid = ((rp[0] + rn[0]) / 2, (rp[1] + rn[1]) / 2)
    dmid = (rmid[0] + 2.6 * up[0], rmid[1] + 2.6 * up[1])
    # destination: a centred via pair 2.6 mm above the resistors (across the arrival direction), then
    # short F.Cu fan-outs to the pads; the trunk ends 0.6 mm before it, so both lines split evenly
    dv = via_pair(b, own, dmid, (dmid[0] + up[0], dmid[1] + up[1]), rmax=1.5)
    sv = via_pair(b, own, (smid[0] + 1.2, smid[1]), dmid)
    if not sv or not dv:
        print("pair_route: %s/%s: %s tarafında via çifti için yer yok" % (P, N, "şönt" if not sv else "direnç"))
        return None
    dc, dl, dr = dv
    dvp, dvn = (dl, dr) if math.dist(dl, rp) + math.dist(dr, rn) <= math.dist(dr, rp) + math.dist(dl, rn) else (dr, dl)
    sc, sl, sr = sv
    a = (sc[0] + 0.6 * unit(dc[0] - sc[0], dc[1] - sc[1])[0], sc[1] + 0.6 * unit(dc[0] - sc[0], dc[1] - sc[1])[1])
    zc = (dc[0] + 0.6 * up[0], dc[1] + 0.6 * up[1])
    r = trunk(b, own, a, zc, layers=(pcbnew.B_Cu,))
    if not r:
        print("pair_route: %s/%s: gövde yolu bulunamadı" % (P, N))
        return None
    tl, g, path = r
    cpts = [g.xy(*k) for k in corners(path)]
    if len(cpts) < 2:
        return None
    cpts = snap_ends(cpts, a, zc)
    # leave the source via pair and arrive at the destination pair square to the pair (0.5 mm straight)
    us = unit(a[0] - sc[0], a[1] - sc[1])
    a1, z1 = (a[0] + 0.5 * us[0], a[1] + 0.5 * us[1]), (zc[0] + 0.5 * up[0], zc[1] + 0.5 * up[1])
    mid = cpts[1:-1]
    cpts = [cpts[0], a1] + [q for q in mid if math.dist(q, a1) > 0.3 and math.dist(q, z1) > 0.3] + [z1, cpts[-1]]
    p_left = pside(cpts[-2], cpts[-1], dvp, dvn)                 # fixed by the resistor order
    # source sites: the 'left' site goes to whichever line runs on the left of the trunk start
    lside = pside(cpts[0], cpts[1], sl, sr)
    svp, svn = (sl, sr) if lside == p_left else (sr, sl)
    for n, v in ((P, svp), (N, svn), (P, dvp), (N, dvn)):
        add_via(b, full_name(b, n), *v)
    L = draw_lines(b, P, N, cpts, p_left, tl, (svp, dvp), (svn, dvn))
    ok = fanout(b, P, sp, svp) & fanout(b, N, sn, svn)
    ok &= fanout(b, P, dvp, rp) & fanout(b, N, dvn, rn)
    return L if ok else None


def main(path):
    b = pcbnew.LoadBoard(path)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    cells = {}
    for f in b.GetFootprints():
        nets = {short(p.GetNetname()) for p in f.Pads()}
        for ph in "ABC":
            if f.GetValue() == "1k" and nets & {"SH%s_P" % ph, "SH%s_N" % ph}:
                cells.setdefault(ph, {})["R" + ("P" if "SH%s_P" % ph in nets else "N")] = f
            if f.GetValue() == "1nF" and nets == {"IS%s_P" % ph, "IS%s_N" % ph}:
                cells.setdefault(ph, {})["C"] = f
    report = []
    for ph in "ABC":
        u, pp, pn = AMP_PINS[ph]
        amp = {p.GetNumber(): p for p in fp_by_ref(b, u).Pads()}
        L = route_is(b, ph, cells[ph], (amp[pp], amp[pn]))
        report.append(("IS%s" % ph, L))
    for ph in "ABC":
        L = route_sh(b, ph, cells[ph])
        report.append(("SH%s" % ph, L))
    b.Save(path)
    bad = 0
    for n, L in report:
        print("pair_route: %s_P/%s_N %s" % (n, n, "%.1f mm çift" % L if L else "YOK"))
        bad += L is None
    return bad


if __name__ == "__main__":
    sys.exit(1 if main(sys.argv[1]) else 0)
