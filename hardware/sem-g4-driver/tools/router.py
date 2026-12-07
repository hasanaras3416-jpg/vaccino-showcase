"""Small grid A* autorouter for the SEM-G4 board (F.Cu / B.Cu + vias).

Not a replacement for an engineer: it connects the remaining ratsnest after the
power copper (route_power.py) is in place, obeying net-class clearances, and
reports what it could not route.  Usage:  python3 router.py BOARD.kicad_pcb
"""
import heapq, math, sys, time
from collections import defaultdict
import numpy as np
import pcbnew

G = 0.2                     # grid pitch (mm)
EDGE = 0.5                  # copper-to-edge
VIA_D, VIA_H = 0.6, 0.3
VIA_COST = 8.0
MAX_EXPAND = 2000000
LAYERS = (pcbnew.F_Cu, pcbnew.B_Cu)
CLASS_CLR = {"Default": 0.2, "HV": 0.6, "Power": 0.25, "USB": 0.2}   # = gen_pcb.py net classes (DRC)
MARGIN = 0.01


def mm(v):
    return pcbnew.ToMM(v)


class Router:
    def __init__(self, path):
        self.path = path
        self.b = pcbnew.LoadBoard(path)
        pcbnew.ZONE_FILLER(self.b).Fill(self.b.Zones())
        bb = self.b.GetBoardEdgesBoundingBox()
        self.x0, self.y0 = mm(bb.GetLeft()), mm(bb.GetTop())
        self.W = int(round(mm(bb.GetWidth()) / G)) + 1
        self.H = int(round(mm(bb.GetHeight()) / G)) + 1
        self.xs = self.x0 + np.arange(self.W) * G
        self.ys = self.y0 + np.arange(self.H) * G
        self.netcode = {}
        self.netname = {}
        for name, ni in self.b.GetNetsByName().items():
            self.netcode[str(name)] = ni.GetNetCode()
            self.netname[ni.GetNetCode()] = str(name)
        self.cls = {code: self.b.FindNet(name).GetNetClassName() if code else "Default"
                    for name, code in self.netcode.items()}
        # planes: (net code, layer) zones on inner layers
        self.inner = [z for z in self.b.Zones() if z.GetLayer() in (pcbnew.In1_Cu, pcbnew.In2_Cu)]
        self.profiles = {}
        self.tie_rects = []
        self.tie_pads = {pd.m_Uuid.AsString() for fp in self.b.GetFootprints() if fp.IsNetTie() for pd in fp.Pads()}
        self.mcu_ref = next((fp.GetReference() for fp in self.b.GetFootprints()
                             if fp.GetValue().startswith("STM32")), None)
        self.mcu_nets = set()
        for fp in self.b.GetFootprints():
            if fp.GetReference() == self.mcu_ref:
                self.mcu_nets = {pd.GetNetCode() for pd in fp.Pads() if pd.GetNetCode()}
        self.new_tracks = 0
        self.new_vias = 0

    # ------------------------------------------------------------ geometry
    def clr(self, a, b):
        return max(CLASS_CLR.get(self.cls.get(a, "Default"), 0.2), CLASS_CLR.get(self.cls.get(b, "Default"), 0.2))

    def width_for(self, code):
        n = self.netname[code].split("/")[-1]
        c = self.cls.get(code, "Default")
        if code in self.mcu_nets and c != "HV":
            return 0.15
        if c == "HV":
            return 0.3
        if n in ("+12V", "+5V", "+3V3", "+3.3VA", "+5V_EXT") or c == "Power":
            return 0.4
        if n.startswith(("LO_", "G_", "PWM_")) or c == "USB":
            return 0.3
        return 0.2

    def obstacles(self):
        """List of (net, kind, layers, geom) for every copper item."""
        obs = []
        for fp in self.b.GetFootprints():
            for pad in fp.Pads():
                bb = pad.GetBoundingBox()
                layers = [L for L in LAYERS if pad.IsOnLayer(L)]
                has_hole = pad.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH)
                if pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                    layers = list(LAYERS)
                obs.append((pad.GetNetCode(), "rect", layers,
                            (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())), has_hole))
        for fp in self.b.GetFootprints():
            if fp.IsNetTie():
                # tie pads are connected by route_power.py; the router keeps out completely
                bb = fp.GetBoundingBox(False, False)
                self.tie_rects.append((mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())))
            if fp.GetReference() == self.mcu_ref:
                # keep the F.Cu area inside the pin ring free for the MCU's own fan-out
                pads = list(fp.Pads())
                xs = sorted(mm(pd.GetPosition().x) for pd in pads)
                ys = sorted(mm(pd.GetPosition().y) for pd in pads)
                inset = 1.6
                obs.append((0, "rect", [pcbnew.F_Cu], (xs[0] + inset, ys[0] + inset, xs[-1] - inset, ys[-1] - inset), False))
        for t in self.b.GetTracks():
            if isinstance(t, pcbnew.PCB_VIA):
                p = t.GetPosition()
                obs.append((t.GetNetCode(), "circle", list(LAYERS), (mm(p.x), mm(p.y), mm(t.GetWidth()) / 2), True))
            else:
                s, e = t.GetStart(), t.GetEnd()
                obs.append((t.GetNetCode(), "seg", [t.GetLayer()],
                            (mm(s.x), mm(s.y), mm(e.x), mm(e.y), mm(t.GetWidth()) / 2), False))
        for z in self.b.Zones():
            if z.GetLayer() in LAYERS:
                poly = z.GetFilledPolysList(z.GetLayer())
                for i in range(poly.OutlineCount()):
                    ol = poly.Outline(i)
                    pts = [(mm(ol.CPoint(k).x), mm(ol.CPoint(k).y)) for k in range(ol.PointCount())]
                    obs.append((z.GetNetCode(), "poly", [z.GetLayer()], pts, False))
        return obs

    def _rect_mask(self, l, t, r, b, d):
        ix0 = max(0, int(math.floor((l - d - self.x0) / G)))
        ix1 = min(self.W - 1, int(math.ceil((r + d - self.x0) / G)))
        iy0 = max(0, int(math.floor((t - d - self.y0) / G)))
        iy1 = min(self.H - 1, int(math.ceil((b + d - self.y0) / G)))
        if ix1 < ix0 or iy1 < iy0:
            return None
        X = self.xs[ix0:ix1 + 1][None, :]
        Y = self.ys[iy0:iy1 + 1][:, None]
        return ix0, iy0, X, Y

    def raster(self, kind, geom, d):
        """Yield (slice_y, slice_x, boolmask) of grid cells within distance d of the item."""
        if kind == "rect":
            l, t, r, b = geom
            m = self._rect_mask(l, t, r, b, d)
            if m is None:
                return None
            ix0, iy0, X, Y = m
            dx = np.maximum(np.maximum(l - X, 0), X - r)
            dy = np.maximum(np.maximum(t - Y, 0), Y - b)
            mask = np.hypot(dx, dy) < d
        elif kind == "circle":
            cx, cy, rr = geom
            m = self._rect_mask(cx - rr, cy - rr, cx + rr, cy + rr, d)
            if m is None:
                return None
            ix0, iy0, X, Y = m
            mask = np.hypot(X - cx, Y - cy) < rr + d
        elif kind == "seg":
            x1, y1, x2, y2, hw = geom
            m = self._rect_mask(min(x1, x2) - hw, min(y1, y2) - hw, max(x1, x2) + hw, max(y1, y2) + hw, d)
            if m is None:
                return None
            ix0, iy0, X, Y = m
            vx, vy = x2 - x1, y2 - y1
            L2 = vx * vx + vy * vy
            if L2 == 0:
                tt = np.zeros_like(X + Y)
            else:
                tt = np.clip(((X - x1) * vx + (Y - y1) * vy) / L2, 0, 1)
            mask = np.hypot(X - (x1 + tt * vx), Y - (y1 + tt * vy)) < hw + d
        else:  # poly (even-odd) + distance to edges
            pts = geom
            xsP = [p[0] for p in pts]
            ysP = [p[1] for p in pts]
            m = self._rect_mask(min(xsP), min(ysP), max(xsP), max(ysP), d)
            if m is None:
                return None
            ix0, iy0, X, Y = m
            Xb, Yb = np.broadcast_arrays(X, Y)
            inside = np.zeros(Xb.shape, bool)
            near = np.zeros(Xb.shape, bool)
            n = len(pts)
            for i in range(n):
                xa, ya = pts[i]
                xb, yb = pts[(i + 1) % n]
                cond = ((ya > Yb) != (yb > Yb)) & (Xb < (xb - xa) * (Yb - ya) / ((yb - ya) or 1e-12) + xa)
                inside ^= cond
                if d > 0:
                    vx, vy = xb - xa, yb - ya
                    L2 = vx * vx + vy * vy or 1e-12
                    tt = np.clip(((Xb - xa) * vx + (Yb - ya) * vy) / L2, 0, 1)
                    near |= np.hypot(Xb - (xa + tt * vx), Yb - (ya + tt * vy)) < d
            mask = inside | near
        return iy0, ix0, mask

    # ------------------------------------------------------------ grids
    def build_profile(self, w, clr_self):
        """owner grid per layer for a (track width, own clearance) profile.  0 free, code, -1 conflict."""
        grids = {L: np.zeros((self.H, self.W), np.int32) for L in LAYERS}
        own = {L: np.zeros((self.H, self.W), np.int32) for L in LAYERS}
        for code, kind, layers, geom, hole in self.obs:
            d = max(clr_self, CLASS_CLR.get(self.cls.get(code, "Default"), 0.2)) + w / 2 + MARGIN
            if code == 0:
                d = max(d, 0.3 + w / 2)
            r = self.raster(kind, geom, d)
            if r is None:
                continue
            iy, ix, mask = r
            for L in layers:
                sub = grids[L][iy:iy + mask.shape[0], ix:ix + mask.shape[1]]
                cur = sub[mask]
                cur = np.where(cur == 0, code if code else -1, np.where(cur == code, code, -1))
                sub[mask] = cur
            if kind in ("rect", "circle", "poly") and code:
                r0 = self.raster(kind, geom, 0.0 if kind != "circle" else 0.0)
                if r0 is not None:
                    iy0, ix0, m0 = r0
                    for L in layers:
                        own[L][iy0:iy0 + m0.shape[0], ix0:ix0 + m0.shape[1]][m0] = code
        # edge keep-out
        e = int(math.ceil((EDGE + w / 2) / G))
        for L in LAYERS:
            g = grids[L]
            g[:e, :] = -1
            g[-e:, :] = -1
            g[:, :e] = -1
            g[:, -e:] = -1
            o = own[L]
            g[o > 0] = o[o > 0]
        for rct in self.tie_rects:
            r = self.raster("rect", rct, 0.15 + w / 2 + MARGIN)
            if r is not None:
                iy, ix, mask = r
                grids[pcbnew.F_Cu][iy:iy + mask.shape[0], ix:ix + mask.shape[1]][mask] = -1
        return grids

    def via_grid(self, clr_self):
        g = np.zeros((self.H, self.W), np.int32)
        for code, kind, layers, geom, hole in self.obs:
            d = max(clr_self, CLASS_CLR.get(self.cls.get(code, "Default"), 0.2)) + VIA_D / 2 + MARGIN
            if hole:
                d = max(d, 0.5 + VIA_H / 2 + 0.4)
            r = self.raster(kind, geom, d)
            if r is None:
                continue
            iy, ix, mask = r
            sub = g[iy:iy + mask.shape[0], ix:ix + mask.shape[1]]
            cur = sub[mask]
            sub[mask] = np.where(cur == 0, code if code else -1, np.where(cur == code, code, -1))
            if hole:  # a via never sits on another hole, even same net
                r2 = self.raster(kind, geom, 0.5 + VIA_H / 2 + 0.3)
                if r2 is not None:
                    iy2, ix2, m2 = r2
                    g[iy2:iy2 + m2.shape[0], ix2:ix2 + m2.shape[1]][m2] = -1
        e = int(math.ceil((EDGE + VIA_D / 2) / G)) + 1
        g[:e, :] = g[-e:, :] = -1
        g[:, :e] = g[:, -e:] = -1
        return g

    def profile(self, code):
        w = self.width_for(code)
        c = CLASS_CLR.get(self.cls.get(code, "Default"), 0.2)
        key = (w, c)
        if key not in self.profiles:
            self.profiles[key] = (self.build_profile(w, c), self.via_grid(c), w, c)
        return self.profiles[key]

    def stamp(self, code, kind, layers, geom, hole):
        """Add a new item to every cached profile."""
        self.obs.append((code, kind, layers, geom, hole))
        for (w, c), (grids, vg, _, _) in self.profiles.items():
            d = max(c, CLASS_CLR.get(self.cls.get(code, "Default"), 0.2)) + w / 2 + MARGIN
            r = self.raster(kind, geom, d)
            if r is not None:
                iy, ix, mask = r
                for L in layers:
                    sub = grids[L][iy:iy + mask.shape[0], ix:ix + mask.shape[1]]
                    cur = sub[mask]
                    sub[mask] = np.where(cur == 0, code, np.where(cur == code, code, -1))
            d = max(c, CLASS_CLR.get(self.cls.get(code, "Default"), 0.2)) + VIA_D / 2 + MARGIN
            if hole:
                d = max(d, 0.5 + VIA_H / 2 + 0.4)
            r = self.raster(kind, geom, d)
            if r is not None:
                iy, ix, mask = r
                sub = vg[iy:iy + mask.shape[0], ix:ix + mask.shape[1]]
                cur = sub[mask]
                sub[mask] = np.where(cur == 0, code, np.where(cur == code, code, -1))

    # ------------------------------------------------------------ connectivity
    def islands(self, code):
        """Union-find over items of a net; returns list of islands (lists of items)."""
        items = []
        for fp in self.b.GetFootprints():
            for pad in fp.Pads():
                if pad.GetNetCode() == code:
                    items.append(("pad", pad))
        for t in self.b.GetTracks():
            if t.GetNetCode() == code:
                items.append(("via" if isinstance(t, pcbnew.PCB_VIA) else "trk", t))
        zones = [z for z in self.b.Zones() if z.GetNetCode() == code]
        parent = list(range(len(items) + len(zones)))

        def find(a):
            while parent[a] != a:
                parent[a] = parent[parent[a]]
                a = parent[a]
            return a

        def union(a, b):
            parent[find(a)] = find(b)

        def pts_layers(kind, it):
            if kind == "pad":
                ls = [L for L in (pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu) if it.IsOnLayer(L)]
                return [it.GetPosition()], ls
            if kind == "via":
                return [it.GetPosition()], [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]
            return [it.GetStart(), it.GetEnd()], [it.GetLayer()]

        geo = [pts_layers(k, it) for k, it in items]
        for i, (k, it) in enumerate(items):
            for j in range(i + 1, len(items)):
                k2, it2 = items[j]
                if not set(geo[i][1]) & set(geo[j][1]):
                    continue
                hit = False
                for p in geo[j][0]:
                    if it.HitTest(p, 1000):
                        hit = True
                        break
                if not hit:
                    for p in geo[i][0]:
                        if it2.HitTest(p, 1000):
                            hit = True
                            break
                if hit:
                    union(i, j)
        for zi, z in enumerate(zones):
            L = z.GetLayer()
            for i, (k, it) in enumerate(items):
                if L not in geo[i][1]:
                    continue
                if k == "pad":
                    # pad touches zone if its centre or any corner is in the filled area
                    bb = it.GetBoundingBox()
                    probe = [it.GetPosition(), bb.GetOrigin(), bb.GetEnd(),
                             pcbnew.VECTOR2I(bb.GetLeft(), bb.GetBottom()), pcbnew.VECTOR2I(bb.GetRight(), bb.GetTop())]
                else:
                    probe = geo[i][0]
                if any(z.HitTestFilledArea(L, p) for p in probe):
                    union(i, len(items) + zi)
        groups = defaultdict(list)
        for i, it in enumerate(items):
            groups[find(i)].append(it)
        for zi, z in enumerate(zones):
            groups[find(len(items) + zi)].append(("zone", z))
        return [g for g in groups.values() if any(k == "pad" for k, _ in g) or any(k == "zone" for k, _ in g)]

    def cells_of(self, island, grids, code):
        cells = []
        for kind, it in island:
            if kind == "pad" and it.m_Uuid.AsString() in self.tie_pads:
                continue
            if kind == "pad" or kind == "via":
                bb = it.GetBoundingBox()
                l, t, r, b = mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom())
                ix0, ix1 = int(math.ceil((l - self.x0) / G)), int(math.floor((r - self.x0) / G))
                iy0, iy1 = int(math.ceil((t - self.y0) / G)), int(math.floor((b - self.y0) / G))
                if ix1 < ix0:
                    ix0 = ix1 = int(round((mm(it.GetPosition().x) - self.x0) / G))
                if iy1 < iy0:
                    iy0 = iy1 = int(round((mm(it.GetPosition().y) - self.y0) / G))
                for L in LAYERS:
                    if kind == "pad" and not it.IsOnLayer(L):
                        continue
                    g = grids[L]
                    for iy in range(max(iy0, 0), min(iy1, self.H - 1) + 1):
                        for ix in range(max(ix0, 0), min(ix1, self.W - 1) + 1):
                            if g[iy, ix] != code:
                                continue
                            pt = pcbnew.VECTOR2I(pcbnew.FromMM(float(self.x0 + ix * G)),
                                                 pcbnew.FromMM(float(self.y0 + iy * G)))
                            if it.HitTest(pt, 0):
                                cells.append((L, ix, iy))
            elif kind == "trk":
                s, e = it.GetStart(), it.GetEnd()
                n = max(1, int(mm((e - s).EuclideanNorm()) / G))
                for k in range(n + 1):
                    x = mm(s.x) + (mm(e.x) - mm(s.x)) * k / n
                    y = mm(s.y) + (mm(e.y) - mm(s.y)) * k / n
                    ix, iy = int(round((x - self.x0) / G)), int(round((y - self.y0) / G))
                    if 0 <= ix < self.W and 0 <= iy < self.H and grids[it.GetLayer()][iy, ix] == code:
                        cells.append((it.GetLayer(), ix, iy))
            elif kind == "zone" and it.GetLayer() in LAYERS:
                L = it.GetLayer()
                poly = it.GetFilledPolysList(L)
                for i in range(poly.OutlineCount()):
                    ol = poly.Outline(i)
                    pts = [(mm(ol.CPoint(k).x), mm(ol.CPoint(k).y)) for k in range(ol.PointCount())]
                    r = self.raster("poly", pts, 0.0)
                    if r is None:
                        continue
                    iy, ix, mask = r
                    ys, xs = np.nonzero(mask)
                    for a, b in zip(xs[::2], ys[::2]):
                        if grids[L][iy + b, ix + a] == code:
                            cells.append((L, int(ix + a), int(iy + b)))
        return cells

    def plane_at(self, code, ix, iy):
        p = pcbnew.VECTOR2I(pcbnew.FromMM(self.x0 + ix * G), pcbnew.FromMM(self.y0 + iy * G))
        for z in self.inner:
            if z.GetNetCode() == code and z.HitTestFilledArea(z.GetLayer(), p):
                return True
        return False

    # ------------------------------------------------------------ search
    def astar(self, code, starts, targets, grids, vg, allow_plane):
        tset = set(targets)
        if not tset and not allow_plane:
            return None
        if tset:
            txs = [t[1] for t in tset]
            tys = [t[2] for t in tset]
            bx0, bx1, by0, by1 = min(txs), max(txs), min(tys), max(tys)
        else:
            bx0 = bx1 = by0 = by1 = None

        def h(ix, iy):
            if bx0 is None:
                return 0.0
            dx = max(bx0 - ix, 0, ix - bx1)
            dy = max(by0 - iy, 0, iy - by1)
            return (max(dx, dy) + 0.414 * min(dx, dy)) * 0.999

        free = {L: (grids[L] == 0) | (grids[L] == code) for L in LAYERS}
        vfree = (vg == 0) | (vg == code)
        openq = []
        came = {}
        gbest = {}
        for s in starts:
            gbest[s] = 0.0
            came[s] = None
            heapq.heappush(openq, (h(s[1], s[2]), 0.0, s))
        moves = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0),
                 (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)]
        n = 0
        plane_checked = {}
        while openq:
            f, g, node = heapq.heappop(openq)
            if g > gbest.get(node, 1e18) + 1e-9:
                continue
            n += 1
            if n > MAX_EXPAND:
                return None
            if node in tset and came[node] is not None:
                return self._path(came, node), None
            L, ix, iy = node
            if allow_plane and came[node] is not None and vfree[iy, ix]:
                key = (ix, iy)
                if key not in plane_checked:
                    plane_checked[key] = self.plane_at(code, ix, iy)
                if plane_checked[key]:
                    return self._path(came, node), (ix, iy)
            for dx, dy, cst in moves:
                jx, jy = ix + dx, iy + dy
                if not (0 <= jx < self.W and 0 <= jy < self.H):
                    continue
                if not free[L][jy, jx]:
                    continue
                if dx and dy and not (free[L][iy, jx] and free[L][jy, ix]):
                    continue
                pen = 0.0
                prev = came[node]
                if prev is not None and prev[0] == L and (ix - prev[1], iy - prev[2]) != (dx, dy):
                    pen = 0.3
                nb = (L, jx, jy)
                ng = g + cst + pen
                if ng < gbest.get(nb, 1e18):
                    gbest[nb] = ng
                    came[nb] = node
                    heapq.heappush(openq, (ng + h(jx, jy), ng, nb))
            if vfree[iy, ix]:
                for L2 in LAYERS:
                    if L2 != L and free[L2][iy, ix]:
                        nb = (L2, ix, iy)
                        ng = g + VIA_COST
                        if ng < gbest.get(nb, 1e18):
                            gbest[nb] = ng
                            came[nb] = node
                            heapq.heappush(openq, (ng + h(ix, iy), ng, nb))
        return None

    def _path(self, came, node):
        path = [node]
        while came[path[-1]] is not None:
            path.append(came[path[-1]])
        return path[::-1]

    # ------------------------------------------------------------ commit
    def commit(self, code, path, plane_via, w):
        ni = self.b.FindNet(self.netname[code])
        pts = path
        # split into layer runs, compress collinear points
        runs = []
        cur = [pts[0]]
        for p in pts[1:]:
            if p[0] != cur[-1][0]:
                runs.append(cur)
                self.add_via(ni, code, p[1], p[2])
                cur = [p]
            else:
                cur.append(p)
        runs.append(cur)
        for run in runs:
            if len(run) < 2:
                continue
            simp = [run[0]]
            for i in range(1, len(run) - 1):
                a, b, c = simp[-1], run[i], run[i + 1]
                d1 = (b[1] - a[1], b[2] - a[2])
                d2 = (c[1] - b[1], c[2] - b[2])
                if d1[0] * d2[1] - d1[1] * d2[0] != 0:
                    simp.append(b)
            simp.append(run[-1])
            for a, b in zip(simp, simp[1:]):
                t = pcbnew.PCB_TRACK(self.b)
                t.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(self.x0 + a[1] * G), pcbnew.FromMM(self.y0 + a[2] * G)))
                t.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(self.x0 + b[1] * G), pcbnew.FromMM(self.y0 + b[2] * G)))
                t.SetWidth(pcbnew.FromMM(w))
                t.SetLayer(a[0])
                t.SetNet(ni)
                self.b.Add(t)
                self.new_tracks += 1
                self.stamp(code, "seg", [a[0]], (self.x0 + a[1] * G, self.y0 + a[2] * G,
                                                 self.x0 + b[1] * G, self.y0 + b[2] * G, w / 2), False)
        if plane_via:
            self.add_via(ni, code, *plane_via)

    def add_via(self, ni, code, ix, iy):
        v = pcbnew.PCB_VIA(self.b)
        x, y = self.x0 + ix * G, self.y0 + iy * G
        v.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y)))
        v.SetWidth(pcbnew.FromMM(VIA_D))
        v.SetDrill(pcbnew.FromMM(VIA_H))
        v.SetNet(ni)
        self.b.Add(v)
        self.new_vias += 1
        self.stamp(code, "circle", list(LAYERS), (x, y, VIA_D / 2), True)

    # ------------------------------------------------------------ main
    def run(self, priority=(), save=True):
        t0 = time.time()
        self.obs = self.obstacles()
        plane_nets = {z.GetNetCode() for z in self.inner}
        work = []
        for code, name in self.netname.items():
            if code == 0 or name.startswith("unconnected-"):
                continue
            isl = self.islands(code)
            need = len(isl) - 1 if code not in plane_nets else sum(
                1 for g in isl if not any(k in ("via",) for k, _ in g) and not any(
                    k == "pad" and it.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for k, it in g)
                and not any(k == "zone" and it.GetLayer() in (pcbnew.In1_Cu, pcbnew.In2_Cu) for k, it in g))
            if need > 0:
                # span for ordering
                xs, ys = [], []
                for g in isl:
                    for k, it in g:
                        if k == "pad":
                            xs.append(mm(it.GetPosition().x))
                            ys.append(mm(it.GetPosition().y))
                span = (max(xs) - min(xs) + max(ys) - min(ys)) if xs else 0
                work.append((span, code))
        work.sort()
        pr = {name: i for i, name in enumerate(priority)}
        work.sort(key=lambda sc: (pr.get(self.netname[sc[1]].split("/")[-1], 10 ** 6),
                                  0 if sc[1] in self.mcu_nets else 1, sc[0]))
        failed = []
        for span, code in work:
            grids, vg, w, c = self.profile(code)
            name = self.netname[code].split("/")[-1]
            isl = self.islands(code)
            plane = code in plane_nets
            if plane:
                # every island that is not already on the plane gets a path to a plane via
                for g in isl:
                    on_plane = any(k == "via" for k, _ in g) or any(
                        k == "pad" and it.GetAttribute() == pcbnew.PAD_ATTRIB_PTH for k, it in g) or any(
                        k == "zone" and it.GetLayer() in (pcbnew.In1_Cu, pcbnew.In2_Cu) for k, it in g)
                    if on_plane:
                        continue
                    starts = self.cells_of(g, grids, code)
                    res = self.astar(code, starts, [], grids, vg, True) if starts else None
                    if res:
                        self.commit(code, res[0], res[1], w)
                    else:
                        failed.append(name + " (düzleme)")
                continue
            isl.sort(key=lambda g: -len(g))
            tree = isl[0]
            rest = isl[1:]
            tree_cells = self.cells_of(tree, grids, code)
            while rest:
                tgt_cells = []
                owner = {}
                for gi, g in enumerate(rest):
                    for cell in self.cells_of(g, grids, code):
                        tgt_cells.append(cell)
                        owner[cell] = gi
                res = self.astar(code, tree_cells, tgt_cells, grids, vg, False) if tree_cells and tgt_cells else None
                if not res:
                    failed.append(name)
                    # try connecting remaining islands among themselves later by KiCad user
                    break
                path, _ = res
                gi = owner[path[-1]]
                self.commit(code, path, None, w)
                tree_cells += [p for p in path] + self.cells_of(rest[gi], grids, code)
                rest.pop(gi)
        if save:
            self.b.Save(self.path)
        print("Router: %d yol, %d via, %.0f s" % (self.new_tracks, self.new_vias, time.time() - t0))
        if failed:
            print("Yönlendirilemeyen (%d): %s" % (len(failed), ", ".join(sorted(set(failed)))))
        return failed


PROTECTED = ("GND", "+BATT", "SW_", "SRC_", "SH", "HB_", "HO_", "LO_", "G_")


def unconnected_count(path):
    b = pcbnew.LoadBoard(path)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    b.BuildConnectivity()
    return b.GetConnectivity().GetUnconnectedCount(True)


def rip_up_reroute(path, failed, rounds=2):
    """For each failed net: remove signal nets crossing its area, route it first, re-route the victims.
    Keep the result only if the board-wide unconnected count drops."""
    import os, shutil
    base = path[:-len(".kicad_pcb")]
    tmp = base + "_rrr"
    best = unconnected_count(path)
    print("RRR başlangıç: %d bağlanmamış bağlantı" % best, flush=True)
    for rnd in range(rounds):
        improved = False
        for name in list(dict.fromkeys(n.replace(" (düzleme)", "") for n in failed)):
            shutil.copy(path, tmp + ".kicad_pcb")
            if os.path.exists(base + ".kicad_pro"):
                shutil.copy(base + ".kicad_pro", tmp + ".kicad_pro")
            r = Router(tmp + ".kicad_pcb")
            code = next((c for c, n in r.netname.items() if n.split("/")[-1] == name), None)
            if code is None:
                continue
            xs, ys = [], []
            for fp in r.b.GetFootprints():
                for pd in fp.Pads():
                    if pd.GetNetCode() == code:
                        xs.append(mm(pd.GetPosition().x))
                        ys.append(mm(pd.GetPosition().y))
            if not xs:
                continue
            m = 3.0
            l, t, rr_, bt = min(xs) - m, min(ys) - m, max(xs) + m, max(ys) + m
            victims = set()
            for tr in r.b.GetTracks():
                n = r.netname.get(tr.GetNetCode(), "").split("/")[-1]
                if not n or n.startswith(PROTECTED) or tr.GetNetCode() == code:
                    continue
                p1 = tr.GetPosition() if isinstance(tr, pcbnew.PCB_VIA) else tr.GetStart()
                if l <= mm(p1.x) <= rr_ and t <= mm(p1.y) <= bt:
                    victims.add(tr.GetNetCode())
            vnames = [r.netname[v].split("/")[-1] for v in victims]
            del r
            # remove victims in a separate load (in-place removal confuses the SWIG board proxy)
            bb_ = pcbnew.LoadBoard(tmp + ".kicad_pcb")
            dead = [tr for tr in bb_.GetTracks() if tr.GetNetCode() in victims]
            for tr in dead:
                bb_.Delete(tr)
            bb_.Save(tmp + ".kicad_pcb")
            del bb_
            r = Router(tmp + ".kicad_pcb")
            f2 = r.run(priority=[name] + vnames, save=True)
            now = unconnected_count(tmp + ".kicad_pcb")
            print("  RRR %s (%d kurban): %d -> %d" % (name, len(victims), best, now), flush=True)
            if now < best:
                shutil.copy(tmp + ".kicad_pcb", path)
                best = now
                failed = f2
                improved = True
        if not improved:
            break
    for ext in (".kicad_pcb", ".kicad_pro"):
        if os.path.exists(tmp + ext):
            os.remove(tmp + ext)
    print("RRR sonu: %d bağlanmamış bağlantı" % best)
    return best


def multipass(path, passes=4):
    """Re-route from the same start board, moving failed nets to the front each pass."""
    import glob, os, shutil
    base = path[:-len(".kicad_pcb")]
    pro = base + ".kicad_pro"

    def clone(dst_base):
        shutil.copy(path if dst_base != base + "_pre" else path, dst_base + ".kicad_pcb")
        if os.path.exists(pro):
            shutil.copy(pro, dst_base + ".kicad_pro")
        return dst_base + ".kicad_pcb"

    src = clone(base + "_pre")
    best, best_failed, priority = None, None, []
    for k in range(passes):
        work = base + "_pass%d" % k
        shutil.copy(src, work + ".kicad_pcb")
        if os.path.exists(pro):
            shutil.copy(pro, work + ".kicad_pro")
        failed = Router(work + ".kicad_pcb").run(priority)
        print("  geçiş %d: %d net yönlendirilemedi" % (k + 1, len(set(failed))), flush=True)
        if best_failed is None or len(set(failed)) < len(set(best_failed)):
            best, best_failed = work + ".kicad_pcb", failed
        if not failed:
            break
        priority = [n.replace(" (düzleme)", "") for n in dict.fromkeys(failed)] + \
                   [p for p in priority if p not in failed]
    shutil.copy(best, path)
    for f in glob.glob(base + "_pass*") + glob.glob(base + "_pre.*"):
        os.remove(f)
    print("En iyi sonuç: %d net kaldı: %s" % (len(set(best_failed)), ", ".join(sorted(set(best_failed)))))
    if best_failed:
        rip_up_reroute(path, best_failed)
    return best_failed


if __name__ == "__main__":
    multipass(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 4)
