"""Grouped BOM (CSV + Markdown) from design.py.  Usage: python3 gen_bom.py OUTDIR"""
import csv, os, sys
from collections import OrderedDict
from gen_sch import build

CATEGORY = [
    ("U", "Entegreler"), ("Q", "MOSFET"), ("D", "Diyot / LED / TVS"), ("L", "Bobin"),
    ("FB", "Ferrit"), ("Y", "Kristal"), ("F", "Sigorta"), ("R", "Direnç"), ("TH", "Termistör"),
    ("C", "Kapasitör"), ("J", "Konnektör / ped"), ("SW", "Buton"), ("JP", "Lehim köprüsü"),
    ("NT", "Net tie (PCB içi)"), ("TP", "Test noktası"), ("H", "Montaj deliği"),
]


def main(outdir):
    comps, _, _ = build()
    rows = OrderedDict()
    for c in comps:
        if c["ref"].startswith("#"):
            continue
        key = (c["prefix"], c["value"], c["fp"], c["mpn"], c["dnp"])
        if key not in rows:
            rows[key] = dict(refs=[], value=c["value"], fp=c["fp"].split(":")[-1], mpn=c["mpn"],
                             mfr=c["mfr"], note=c["note"], dnp=c["dnp"], prefix=c["prefix"])
        rows[key]["refs"].append(c["ref"])
        if c["note"] and not rows[key]["note"]:
            rows[key]["note"] = c["note"]
    order = {p: i for i, (p, _) in enumerate(CATEGORY)}
    items = sorted(rows.values(), key=lambda r: (order.get(r["prefix"], 99), r["dnp"], r["value"]))
    os.makedirs(outdir, exist_ok=True)
    with open(os.path.join(outdir, "BOM.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Kategori", "Referanslar", "Adet", "Değer", "Footprint", "Üretici", "MPN",
                    "Takılacak", "Doğrulama", "Not"])
        for r in items:
            cat = dict(CATEGORY).get(r["prefix"], r["prefix"])
            verify = "VERIFY" in r["note"]
            w.writerow([cat, " ".join(r["refs"]), len(r["refs"]), r["value"], r["fp"], r["mfr"], r["mpn"],
                        "Hayır (DNP)" if r["dnp"] else "Evet", "Datasheet kontrolü" if verify else "",
                        r["note"].replace(" VERIFY", "").replace("VERIFY", "").strip(" .")])
    placed = sum(len(r["refs"]) for r in items if not r["dnp"] and r["prefix"] not in ("NT", "H", "TP"))
    print("BOM: %d satır, %d takılacak parça -> %s" % (len(items), placed, outdir))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "../bom")
