#!/usr/bin/env python3
"""Runs the SEM-G4 ngspice testbenches and checks pass criteria.  Usage: python3 run_spice.py"""
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
results = []


def ngspice(netlist: str) -> str:
    with tempfile.NamedTemporaryFile("w", suffix=".cir", delete=False) as f:
        f.write(netlist)
        path = f.name
    try:
        r = subprocess.run(["ngspice", "-b", path], capture_output=True, text=True, timeout=900)
        return r.stdout + r.stderr
    finally:
        os.remove(path)


def values(out: str) -> dict:
    v = {}
    num = r"([-+]?\d+(?:\.\d*)?(?:[eE][-+]?\d+)?)"
    for m in re.finditer(r"RESULT\s+(?:\S+\s+)?(\S+)\s+" + num + r"\s*$", out, re.M):
        v[m.group(1)] = float(m.group(2))
    for m in re.finditer(r"^(\w+)\s+=\s+([-+0-9.eE]+)", out, re.M):
        v.setdefault(m.group(1), float(m.group(2)))
    return v


def check(name, value, ok, unit="", note=""):
    results.append((name, value, ok, unit, note))
    print("  %-4s %-44s %12.4g %-4s %s" % ("PASS" if ok else "FAIL", name, value, unit, note))


# ------------------------------------------------------------- current sense
def csa():
    print("== Akım ölçüm kuvvetlendiricisi (3 kanal TLV9062, tamponlu 1.65 V referans) + LM393 eşiği")
    base = open(os.path.join(HERE, "csa.cir")).read().split(".control")[0]

    def op(ia, ib, ic):
        net = base.replace(".param ia=0", ".param ia=%g" % ia).replace(".param ib=0", ".param ib=%g" % ib) \
                  .replace(".param ic=0", ".param ic=%g" % ic)
        net += (".control\nop\necho RESULT outa $&v(outa)\necho RESULT outb $&v(outb)\n"
                "echo RESULT octh $&v(octh)\nquit\n.endc\n.end\n")
        v = values(ngspice(net))
        return v["outa"], v["outb"], v["octh"]

    off, _, octh = op(0, 0, 0)
    pts = [(i, op(i, -i / 2, -i / 2)[0]) for i in range(-80, 81, 5)]
    by = dict(pts)
    gain = (by[-10] - by[10]) / 20.0                                     # V/A around zero
    lin = max(abs((off - v) / gain - i) for i, v in pts if abs(i) <= 60)
    sat = [i for i, v in pts if v <= 0.021 or v >= 3.279]
    _, outb, _ = op(60, 0, 0)
    xt = abs((off - outb) / gain)
    i_trip = (octh - off) / gain
    ac = values(ngspice(open(os.path.join(HERE, "csa.cir")).read().split(".control")[0] +
                        ".control\nalter VSA ac = 1m\nac dec 50 100 10Meg\nlet mag = abs(v(outa)) / 1e-3\n"
                        "meas ac f3db when mag = 3.323 fall=1\necho RESULT f3db $&f3db\nquit\n.endc\n.end\n"))
    check("Sıfır akım çıkışı (ofset)", off, 1.60 < off < 1.70, "V", "tamponlu 10k/10k bölücü")
    check("Kazanç", gain * 1000, abs(gain * 1000 - 23.5) < 0.5, "mV/A", "hedef 23.5 mV/A (G=4.7, 5 mΩ)")
    check("Doğrusallık hatası (±60 A)", lin, lin < 0.5, "A")
    check("Doyum başlangıcı", min([abs(i) for i in sat]) if sat else 999, not sat or min(abs(i) for i in sat) >= 65,
          "A", "ölçüm aralığı ±66 A (40 A tepe + yazılım OC 52 A)")
    check("Kanallar arası etkileşim (A=60 A, B=C=0)", xt, xt < 0.5, "A", "PWM tepesinde ΣI=0 olduğundan pratikte ~0")
    check("-3 dB bant genişliği", ac["f3db"] / 1000, ac["f3db"] > 50e3, "kHz", "akım döngüsü 1 kHz")
    check("LM393 aşırı akım eşiği", i_trip, 55 <= i_trip <= 64, "A",
          "OCP_TH %.2f V; kuvvetlendirici çıkışı bu değeri aşınca sürücüler kesilir" % octh)


def estop():
    print("== Acil durdurma girişi (ESTOP_IN → ESTOP_OK)")
    base = open(os.path.join(HERE, "estop.cir")).read().split(".control")[0]
    v = {}
    for vin in (3.3, 5.0, 6.0):
        net = base.replace("VIN in 0 PWL(0 0 1m 0 1.001m 5 20m 5 20.001m 0 40m 0)", "VIN in 0 %g" % vin)
        net += ".control\nop\necho RESULT ok $&v(ok)\necho RESULT i33 $&i(V33)\nquit\n.endc\n.end\n"
        v[vin] = values(ngspice(net))
    tr = values(ngspice(base + ".control\ntran 1u 40m\nmeas tran t_off when v(ok)=0.8 fall=1\n"
                               "echo RESULT t_off $&t_off\nquit\n.endc\n.end\n"))
    check("ESTOP_OK @ 3.3 V giriş", v[3.3]["ok"], v[3.3]["ok"] > 2.4, "V", "74HC00 VIH = 0.7 x 3.3 = 2.31 V")
    check("ESTOP_OK @ 5.0 V giriş", v[5.0]["ok"], 2.4 < v[5.0]["ok"] <= 3.65, "V", "F407 PB13 5 V toleranslı")
    check("ESTOP_OK @ 6.0 V giriş (aşırı)", v[6.0]["ok"], v[6.0]["ok"] <= 3.70, "V", "BAT54S kıskacı")
    check("Kablo kopunca ESTOP_OK < 0.8 V süresi", (tr["t_off"] - 20e-3) * 1000, (tr["t_off"] - 20e-3) < 5e-3, "ms",
          "+ TIM1 BKIN filtresi")


def bootstrap():
    print("== Bootstrap beslemesi (yüksek taraf gate sürüşü)")
    net = open(os.path.join(HERE, "bootstrap.cir")).read().split(".control")[0]
    for duty, label in ((0.97, "%97 duty"), (0.50, "%50 duty")):
        ton = duty * 50e-6
        n = net.replace("VHI hi 0 PULSE(0 1 2u 10n 10n 48.0u 50u)",
                        "VHI hi 0 PULSE(0 1 2u 10n 10n %gu 50u)" % (ton * 1e6 - 0.40))
        n = n.replace("VLI li 0 PULSE(1 0 1.7u 10n 10n 48.6u 50u)",
                      "VLI li 0 PULSE(1 0 1.6u 10n 10n %gu 50u)" % (ton * 1e6 + 0.40))
        n += (".control\ntran 20n 4m uic\nlet vb = v(hb) - v(sw)\nlet vg = v(g_hi_ref) - v(sw)\n"
              "meas tran vbmin min vb from=2m to=4m\nmeas tran vgmax max vg from=2m to=4m\n"
              "echo RESULT vbmin $&vbmin\necho RESULT vgmax $&vgmax\nquit\n.endc\n.end\n")
        v = values(ngspice(n))
        check("Bootstrap min (VB-VS), " + label, v["vbmin"], v["vbmin"] > 10.0, "V", "IRFB4110 tam iletim için ≥ 10 V")
        check("Gate-source tepe, " + label, v["vgmax"], 9.5 < v["vgmax"] < 13.5, "V", "IRFB4110 Vgs max 20 V")


def divider():
    print("== Faz / bara gerilim bölücüsü")
    v = values(ngspice(open(os.path.join(HERE, "phase_div.cir")).read()))
    check("Faz bölücü %1 oturma süresi", v["settle_us"], v["settle_us"] < 50, "µs", "1 PWM periyodu = 50 µs")
    check("ADC tam ölçeği", v["fullscale_V"], v["fullscale_V"] > 60, "V", "13S tam dolu 54.6 V + pay")


def dclink():
    print("== DC link (20 kHz SVPWM, açık çevrim motor modeli)")
    base = open(os.path.join(HERE, "dclink.cir")).read()
    # 4x 470 uF / 100 V 105 C 16x31.5 mm.  Generic parts: datasheet ripple ~0.72 A at 120 Hz / 105 C.
    # The pass criterion is thermal, not the catalogue number: core rise dT = I^2 * ESR * Rth with
    # ESR 0.10 ohm (20 kHz, assumed) and Rth 12 K/W with fan airflow (33 K/W natural convection,
    # surface 20 cm^2).  dT <= 20 K keeps the cap below ~70 C at 50 C air: > 30000 h by the 10 K rule.
    # Bus ripple is read through a 1 us RC (scope / ADC bandwidth): the ideal 0 ns switches of this
    # model put ESL spikes on the bus that real ~100 ns edges (see switching()) do not make.
    esr, rth_fan, rth_nat = 0.10, 12.0, 33.0
    cases = [("ölçülen nominal, 6 A rms", 8.49, False), ("motor etiketi, 20 A rms", 28.28, True),
             ("sürekli sınır 30 A tepe", 30.0, True), ("artırma 40 A tepe, ≤30 s", 40.0, False)]
    for label, ipk, must in cases:
        net = base.replace(".param ipk=42.4 lag=25.8", ".param ipk=%g lag=25.8" % ipk)
        net = net.split(".control")[0] + """RF bus_e fil 100
CF fil 0 10n
.control
tran 50n 25m 0 50n uic
meas tran ia_rms rms i(VIA) from=10m to=25m
meas tran ve_max max v(fil) from=10m to=25m
meas tran ve_min min v(fil) from=10m to=25m
meas tran ie_rms rms i(LE) from=10m to=25m
meas tran im_rms rms i(LM) from=10m to=25m
let ve_pp = ve_max - ve_min
let ie_cap = ie_rms / 4
let im_cap = im_rms / 6
echo RESULT ia_rms $&ia_rms
echo RESULT ve_pp $&ve_pp
echo RESULT ie_cap $&ie_cap
echo RESULT im_cap $&im_cap
quit
.endc
.end
"""
        v = values(ngspice(net))
        ratio = v["ie_cap"] / v["ia_rms"]
        dt_fan = v["ie_cap"] ** 2 * esr * rth_fan
        dt_nat = v["ie_cap"] ** 2 * esr * rth_nat
        print("  -- %s: faz akımı %.1f A rms" % (label, v["ia_rms"]))
        check("Elektrolitik başına ripple (%s)" % label, v["ie_cap"], True, "A rms",
              "bilgi; fansız çekirdek ısınması ≈ %.0f K" % dt_nat)
        check("Elektrolitik çekirdek ısınması, fanlı (%s)" % label, dt_fan, dt_fan <= 20.0 or not must, "K",
              ("ölçüt ≤ 20 K" if must else "kısa süreli / bilgi") + "; ESR 0.10 Ω, Rth 12 K/W (VERIFY: tezgâh)")
        check("MLCC başına ripple (%s)" % label, v["im_cap"], v["im_cap"] < 2.0, "A rms")
        check("Bara dalgalanması, 1 µs süzülmüş (%s)" % label, v["ve_pp"], v["ve_pp"] < 2.0, "V p-p")
    print("  bilgi: elektrolitik başına ripple / faz akımı oranı %.3f A/A" % ratio)


# ------------------------------------------------- half-bridge switching
MOSFET = (".model IRFB4110 VDMOS(Vto={vto} Kp=60 lambda=0.002 Rd=1.2m Rs=0.8m Rg=1.3 Cgs=8.5n Cgdmax=4n "
          "Cgdmin=0.12n A=0.25 Cjo=6n M=0.6 Vj=0.8 Is=5n N=1.1 Rb=2m Tt=3n)")


def halfbridge_net(i_load, vbus, vto, isrc, isnk, rint, rg_off, dt, snubber=True):
    """One phase leg with the rev 0.3.1 layout parasitics (estimated from the copper geometry):
    bus 12 nH, drain 4.5 nH, source 7.5 nH, gate loop 8 nH.  The driver output is a current source
    clamped to the datasheet source/sink current.  Ideal bootstrap; the load is a constant current
    out of the phase node (motor inductance over one PWM period).  The IRFB4110 VDMOS model is
    calibrated to the datasheet gate charge (Qgs 38, Qgd 42, Qg ~140 nC, plateau ~5.2 V)."""
    t_lo_off, t_hi_on, t_hi_off = 2e-6, 2e-6 + dt, 12e-6
    t_lo_on = t_hi_off + dt

    def drv(n, ref, ctl, gate):
        s = "B%s %s o%s I = max(-%g, min(%g, (12*v(%s) - v(o%s,%s))/%g))\n" % (n, ref, n, isnk, isrc, ctl, n, ref, rint)
        s += "C%s o%s %s 50p\nR%sg o%s %sx 10\n" % (n, n, ref, n, n, gate)
        if rg_off:
            s += "D%s %sx xd%s DOFF\nR%sd xd%s o%s %g\n" % (n, gate, n, n, n, n, rg_off)
        s += "L%sg %sx %s 8n\n" % (n, gate, gate)
        return s

    def pwl(a, b, lvl):
        return "PWL(0 %d %g %d %g %d %g %d %g %d)" % (lvl, a, lvl, a + 1e-9, 1 - lvl, b, 1 - lvl, b + 1e-9, lvl)
    snb = "RSN sw snb 2.2\nCSN snb src 2.2n\n" if snubber else ""
    return """* SEM-G4 rev 0.3.1 half bridge
%s
.model DOFF D(Is=1n Rs=0.3 N=1.8 Cjo=2p Tt=4n)
VB bus 0 %g
RB bus b1 0.01
LB b1 b2 30n
CE b2 0 1880u
CM b2 0m1 3u
RM 0m1 0m2 2m
LM 0m2 0 1n
LP b2 dh 12n
VDH dh dhi 0
LD1 dhi dh2 4.5n
MH dh2 gh sh2 sh2 IRFB4110
LS1 sh2 sw 7.5n
LD2 sw dl2 4.5n
ML dl2 gl sl2 sl2 IRFB4110
LS2 sl2 src 7.5n
VDL src src2 0
RSH src2 gnd2 5m
LR gnd2 0 3n
I1 sw ld %g
VLD ld 0 24
VCH ch 0 %s
VCL cl 0 %s
%s%sRGH gh sw 10k
RGL gl src 10k
%sBGL vgl 0 V = v(gl)-v(sl2)
BDL vdsl 0 V = v(dl2)-v(sl2)
BDH vdsh 0 V = v(dh2)-v(sh2)
BPH ph 0 V = v(dh2,sh2)*i(VDH)
BPL pl 0 V = v(dl2,sl2)*i(VDL)
.control
set noaskquit
tran 0.2n 20u 0 0.2n
meas tran e_h integ v(ph) from=0 to=20u
meas tran e_l integ v(pl) from=0 to=20u
meas tran el_dt integ v(pl) from=%g to=%g
meas tran vgl_bump max v(vgl) from=%g to=%g
meas tran vdsl_max max v(vdsl) from=%g to=19u
meas tran vdsh_max max v(vdsh) from=%g to=19u
echo RESULT e_h $&e_h
echo RESULT e_l $&e_l
echo RESULT el_dt $&el_dt
echo RESULT vgl_bump $&vgl_bump
echo RESULT vdsl_max $&vdsl_max
echo RESULT vdsh_max $&vdsh_max
quit
.endc
.end
""" % (MOSFET.format(vto=vto), vbus, i_load, pwl(t_hi_on, t_hi_off, 0), pwl(t_lo_off, t_lo_on, 1),
       drv("H", "sw", "ch", "gh"), drv("L", "0", "cl", "gl"), snb,
       t_hi_on - 0.1e-6, t_hi_on + 1.2e-6, t_hi_on, t_hi_on + 1e-6, t_hi_on, t_hi_off)


def switching():
    print("== Yarım köprü anahtarlama (IRFB4110 VDMOS, IR2110S, 10R açma / 1N4148W+2.2R kapama, RC snubber)")
    drv = (2.0, 2.0, 6.0, 2.2, 400e-9)      # IR2110S worst case 2.0 A, ~6 ohm; TIM1 dead time 400 ns
    v20 = values(ngspice(halfbridge_net(20.0, 48.0, 3.6, *drv)))
    p_sw = (v20["e_h"] + v20["e_l"]) * 20e3
    check("Anahtarlama kaybı, faz başına (20 A, 48 V)", p_sw, p_sw < 3.0, "W",
          "iki FET, açma+kapama+ölü zaman; IR2104S ile ≈ 3.4-4.0 W idi")
    v42 = values(ngspice(halfbridge_net(42.0, 54.6, 3.6, *drv)))
    check("Alt FET Vds tepe (42 A, 54.6 V)", v42["vdsl_max"], v42["vdsl_max"] < 80, "V",
          "IRFB4110 100 V; %80 düşürme sınırı 80 V")
    check("Üst FET Vds tepe (42 A, 54.6 V)", v42["vdsh_max"], v42["vdsh_max"] < 80, "V", "kapanış aşımı")
    check("Miller gerilimi, kapalı alt FET (42 A)", v42["vgl_bump"], v42["vgl_bump"] < 2.0, "V",
          "IRFB4110 Vgs(th) min 2.0 V")
    vhot = values(ngspice(halfbridge_net(42.0, 54.6, 2.0, *drv)))
    check("Alt FET enerjisi üst FET açılışında, Vth 2.0 V köşesi (42 A)", vhot["el_dt"] * 1e6, vhot["el_dt"] < 30e-6,
          "µJ", "kısmi kısa devre (shoot-through) ölçüsü")
    check("Miller gerilimi, Vth 2.0 V köşesi", vhot["vgl_bump"], vhot["vgl_bump"] < 2.0, "V")
    vns = values(ngspice(halfbridge_net(42.0, 54.6, 3.6, *drv, snubber=False)))
    check("Vds tepe snubbersız (bilgi)", max(vns["vdsl_max"], vns["vdsh_max"]), True, "V",
          "takılı snubber ile %.1f V" % max(v42["vdsl_max"], v42["vdsh_max"]))
    p_snb = 2.2e-9 * 54.6 ** 2 * 20e3
    check("Snubber direnci kaybı (2.2 nF, 54.6 V, 20 kHz)", p_snb, p_snb < 0.17, "W",
          "C·V²·f; 1206 0.25 W, %66 düşürme")
    old = values(ngspice(halfbridge_net(42.0, 54.6, 2.0, 0.13, 0.27, 15.0, 0, 520e-9)))
    check("Karşılaştırma: IR2104S ile aynı köşe (rev 0.3, bilgi)", old["el_dt"] * 1e6, True, "µJ",
          "rev 0.3.1 değişikliğinin gerekçesi")


if __name__ == "__main__":
    for f in (csa, estop, bootstrap, divider, dclink, switching):
        try:
            f()
        except Exception as e:  # report and continue
            results.append((f.__name__, 0, False, "", "testbench hatası: %s" % e))
            print("  FAIL %s testbench hatası: %s" % (f.__name__, e))
    fails = [r for r in results if not r[2]]
    print("\nSPICE: %d kontrol, %d geçti, %d başarısız" % (len(results), len(results) - len(fails), len(fails)))
    with open(os.path.join(HERE, "results.md"), "w") as o:
        o.write("| Sonuç | Kontrol | Değer | Birim | Not |\n|---|---|---|---|---|\n")
        for name, val, ok, unit, note in results:
            o.write("| %s | %s | %.4g | %s | %s |\n" % ("✅" if ok else "❌", name, val, unit, note))
    sys.exit(1 if fails else 0)
