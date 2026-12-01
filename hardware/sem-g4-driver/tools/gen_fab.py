"""Manufacturing outputs for JLCPCB (or any fab):  python3 gen_fab.py BOARD.kicad_pcb OUTDIR

  OUTDIR/gerber/*      Gerber X2 + Excellon drill (zip it and upload)
  OUTDIR/SEM-G4_CPL.csv   pick & place (JLC column names)
  OUTDIR/SEM-G4_BOM_JLC.csv  Comment, Designator, Footprint, MPN (JLC format)
"""
import csv, os, subprocess, sys, zipfile
sys.path.insert(0, os.path.dirname(__file__))
from gen_sch import build

LAYERS = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts"


def run(*args):
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode:
        print(r.stdout, r.stderr)
        raise SystemExit("komut başarısız: " + " ".join(args))


def main(board, out):
    g = os.path.join(out, "gerber")
    os.makedirs(g, exist_ok=True)
    run("kicad-cli", "pcb", "export", "gerbers", "--layers", LAYERS, "--subtract-soldermask",
        "--no-netlist", "-o", g + "/", board)
    run("kicad-cli", "pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th",
        "--generate-map", "--map-format", "gerberx2", "-o", g + "/", board)
    zpath = os.path.join(out, "SEM-G4_gerber.zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(g)):
            z.write(os.path.join(g, f), f)
    pos = os.path.join(out, "pos_raw.csv")
    run("kicad-cli", "pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both",
        "--exclude-fp-th", "-o", pos, board)
    comps = {c["ref"]: c for c in build()[0] if not c["ref"].startswith("#")}
    with open(pos) as f, open(os.path.join(out, "SEM-G4_CPL.csv"), "w", newline="") as o:
        w = csv.writer(o)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        n = 0
        for r in csv.DictReader(f):
            ref = r["Ref"]
            if ref.startswith(("NT", "TP", "H", "FID")) or comps.get(ref, {}).get("dnp"):
                continue
            w.writerow([ref, r["PosX"] + "mm", r["PosY"] + "mm", "Top" if r["Side"] == "top" else "Bottom",
                        r["Rot"]])
            n += 1
    os.remove(pos)
    groups = {}
    for ref, c in comps.items():
        if c["dnp"] or ref.startswith(("NT", "TP", "H", "J")) and c["fp"].startswith("MountingHole"):
            continue
        if ref.startswith(("NT", "TP", "H")):
            continue
        key = (c["value"], c["fp"].split(":")[-1], c["mpn"])
        groups.setdefault(key, []).append(ref)
    with open(os.path.join(out, "SEM-G4_BOM_JLC.csv"), "w", newline="") as o:
        w = csv.writer(o)
        w.writerow(["Comment", "Designator", "Footprint", "MPN", "LCSC Part #"])
        for (val, fp, mpn), refs in sorted(groups.items()):
            w.writerow([val, ",".join(sorted(refs, key=lambda r: (r.rstrip("0123456789"), int(r.lstrip("ABCDEFGHIJKLMNOPQRSTUVWXYZ#") or 0)))),
                        fp, mpn, ""])
    print("Üretim dosyaları -> %s  (CPL %d parça, BOM %d satır)" % (out, n, len(groups)))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
