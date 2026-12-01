"""Import a Freerouting Specctra session (.ses) into a KiCad board without the GUI.

KiCad 7's pcbnew.ImportSpecctraSES() only works inside the PCB editor, so this reads the
session's network_out (wires and vias) and adds them as tracks.  Items that already exist on
the board (locked power copper exported in the DSN) are skipped.

Usage: python3 ses_import.py BOARD.kicad_pcb BOARD.ses
"""
import re
import sys
import os
import pcbnew

sys.path.insert(0, os.path.dirname(__file__))
from sexpr import parse


def find(e, key):
    return [x for x in e if isinstance(x, list) and x and x[0] == key]


def main(board_path, ses_path):
    tree = parse(open(ses_path, encoding="utf-8").read())[0]
    routes = find(tree, "routes")[0]
    res = find(routes, "resolution")[0]
    per_mm = {"um": 1000.0, "mm": 1.0, "mil": 1000 / 25.4}[str(res[1])] * float(res[2])

    def pt(x, y):
        return pcbnew.VECTOR2I(pcbnew.FromMM(float(x) / per_mm), pcbnew.FromMM(-float(y) / per_mm))

    stacks = {}
    for ps in find(find(routes, "library_out")[0], "padstack") if find(routes, "library_out") else []:
        m = re.search(r"_(\d+):(\d+)_um", ps[1])
        stacks[ps[1]] = (int(m.group(1)) / 1000.0, int(m.group(2)) / 1000.0)

    b = pcbnew.LoadBoard(board_path)
    layers = {b.GetLayerName(l): l for l in range(pcbnew.PCB_LAYER_ID_COUNT)}
    nets = b.GetNetsByName()
    have_seg, have_via = set(), set()
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_VIA_T:
            p = t.GetPosition()
            have_via.add((t.GetNetCode(), p.x // 1000, p.y // 1000))
        else:
            a, c = t.GetStart(), t.GetEnd()
            k = sorted([(a.x // 1000, a.y // 1000), (c.x // 1000, c.y // 1000)])
            have_seg.add((t.GetLayer(), t.GetNetCode(), tuple(k)))

    added_s = added_v = 0
    for net in find(find(routes, "network_out")[0], "net"):
        name = net[1]
        ni = nets[name] if nets.has_key(name) else None
        if ni is None:
            print("WARN: net not on board:", name)
            continue
        code = ni.GetNetCode()
        for w in find(net, "wire"):
            path = find(w, "path")[0]
            layer, width, xy = layers[str(path[1])], float(path[2]) / per_mm, path[3:]
            pts = [pt(xy[i], xy[i + 1]) for i in range(0, len(xy) - 1, 2)]
            for a, c in zip(pts, pts[1:]):
                k = sorted([(a.x // 1000, a.y // 1000), (c.x // 1000, c.y // 1000)])
                if (layer, code, tuple(k)) in have_seg or (a.x == c.x and a.y == c.y):
                    continue
                t = pcbnew.PCB_TRACK(b)
                t.SetStart(a)
                t.SetEnd(c)
                t.SetWidth(pcbnew.FromMM(width))
                t.SetLayer(layer)
                t.SetNetCode(code)
                b.Add(t)
                added_s += 1
        for v in find(net, "via"):
            p = pt(v[2], v[3])
            if (code, p.x // 1000, p.y // 1000) in have_via:
                continue
            dia, drill = stacks.get(v[1], (0.6, 0.3))
            via = pcbnew.PCB_VIA(b)
            via.SetPosition(p)
            via.SetWidth(pcbnew.FromMM(dia))
            via.SetDrill(pcbnew.FromMM(drill))
            via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
            via.SetNetCode(code)
            b.Add(via)
            added_v += 1
    b.Save(board_path)
    print("SES import: %d segments, %d vias added" % (added_s, added_v))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
