"""Connectivity check: KiCad-exported netlist vs. design.py intent, plus ERC-lite rules.

KiCad 7's CLI has no ERC, so this script re-reads the netlist that KiCad itself
extracted from the schematic and checks:
  1. every intended pin->net connection exists exactly (no shorts, no opens)
  2. no net has a single pin (dangling)
  3. every net with power-input pins is driven by a power output or PWR_FLAG
  4. no net has two push-pull outputs
  5. every footprint referenced exists in the KiCad library
Usage: python3 verify.py NETLIST
"""
import os, sys
from collections import defaultdict
from sexpr import parse, find, findall
import design
from gen_sch import build, resolve_pins

FPDIR = "/usr/share/kicad/footprints"


def main(netfile):
    comps, syms, _ = build()
    root = parse(open(netfile).read())[0]
    k_pin_net = {}
    k_net_nodes = defaultdict(list)
    for net in findall(find(root, "nets"), "net"):
        name = find(net, "name")[1]
        for node in findall(net, "node"):
            ref, pin = find(node, "ref")[1], find(node, "pin")[1]
            ptype = find(node, "pintype")
            ptype = ptype[1] if ptype else ""
            k_pin_net[(ref, pin)] = name
            k_net_nodes[name].append((ref, pin, ptype))
    errs, warns = [], []

    # 1. intended connectivity
    intended = defaultdict(set)   # design net -> {(ref,pin)}
    for comp in comps:
        if comp["ref"].startswith("#"):
            continue
        for p, n in resolve_pins(comp, syms[comp["lib"]]):
            if n and n != "NC":
                intended[n].add((comp["ref"], p["number"]))
    for n, nodes in intended.items():
        knets = {k_pin_net.get(x, "<yok>") for x in nodes}
        if len(knets) != 1:
            errs.append("AÇIK DEVRE: '%s' KiCad'de %d nete bölünmüş: %s" % (n, len(knets), sorted(knets)[:4]))
            continue
        kn = knets.pop()
        real = {(r, p) for r, p, _ in k_net_nodes[kn] if not r.startswith("#")}
        extra = real - nodes
        if extra:
            errs.append("KISA DEVRE: '%s' netinde fazladan pinler: %s" % (n, sorted(extra)[:6]))
        if kn.lstrip("/") != n and not kn.endswith("/" + n) and kn != n:
            warns.append("Net adı farklı: tasarım '%s' -> KiCad '%s'" % (n, kn))

    # 2-4. ERC-lite  (PWR_FLAG symbols are not in the netlist; take them from design)
    flagged = {c["nets"]["1"] for c in comps if c["prefix"] == "#FLG"}
    for kn, nodes in k_net_nodes.items():
        real = [x for x in nodes if not x[0].startswith("#")]
        if kn.startswith("unconnected-") or kn.startswith("Net-("):
            if len(real) > 1:
                warns.append("İsimsiz net: %s" % kn)
            continue
        if len(real) < 2:
            errs.append("TEK PİNLİ NET: %s %s" % (kn, real))
        types = [t for _, _, t in nodes]
        if any(t == "power_in" for t in types):
            driven = any(t == "power_out" for t in types) or kn.split("/")[-1] in flagged
            if not driven:
                errs.append("SÜRÜLMEYEN GÜÇ NETİ: %s" % kn)
        outs = [x for x in nodes if x[2] == "output"]
        if len(outs) > 1:
            errs.append("ÇİFT ÇIKIŞ: %s %s" % (kn, outs))

    # 5. footprints
    for comp in comps:
        fp = comp["fp"]
        if not fp:
            continue
        lib, name = fp.split(":")
        if not os.path.exists(os.path.join(FPDIR, lib + ".pretty", name + ".kicad_mod")):
            errs.append("FOOTPRINT YOK: %s %s" % (comp["ref"], fp))

    ncomp = len([c for c in comps if not c["ref"].startswith("#")])
    print("Bileşen: %d   KiCad net sayısı: %d   Tasarım net sayısı: %d" % (ncomp, len(k_net_nodes), len(intended)))
    for w in warns:
        print("UYARI:", w)
    for e in errs:
        print("HATA:", e)
    print("SONUÇ:", "GEÇTİ" if not errs else "%d HATA" % len(errs))
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
