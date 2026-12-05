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
    pts = [(i, op(i, -i / 2, -i / 2)[0]) for i in range(-60, 61, 5)]
    by = dict(pts)
    gain = (by[-10] - by[10]) / 20.0                                     # V/A around zero
    lin = max(abs((off - v) / gain - i) for i, v in pts if abs(i) <= 45)
    sat = [i for i, v in pts if v <= 0.021 or v >= 3.279]
    _, outb, _ = op(45, 0, 0)
    xt = abs((off - outb) / gain)
    i_trip = (octh - off) / gain
    ac = values(ngspice(open(os.path.join(HERE, "csa.cir")).read().split(".control")[0] +
                        ".control\nalter VSA ac = 1m\nac dec 50 100 10Meg\nlet mag = abs(v(outa)) / 1e-3\n"
                        "meas ac f3db when mag = 4.384 fall=1\necho RESULT f3db $&f3db\nquit\n.endc\n.end\n"))
    check("Sıfır akım çıkışı (ofset)", off, 1.60 < off < 1.70, "V", "tamponlu 10k/10k bölücü")
    check("Kazanç", gain * 1000, abs(gain * 1000 - 31.0) < 0.6, "mV/A", "hedef 31 mV/A (G=6.2, 5 mΩ)")
    check("Doğrusallık hatası (±45 A)", lin, lin < 0.5, "A")
    check("Doyum başlangıcı", min([abs(i) for i in sat]) if sat else 999, not sat or min(abs(i) for i in sat) >= 50,
          "A", "ölçüm aralığı ±50 A")
    check("Kanallar arası etkileşim (A=45 A, B=C=0)", xt, xt < 0.5, "A", "PWM tepesinde ΣI=0 olduğundan pratikte ~0")
    check("-3 dB bant genişliği", ac["f3db"] / 1000, ac["f3db"] > 50e3, "kHz", "akım döngüsü 1 kHz")
    check("LM393 aşırı akım eşiği", i_trip, 40 <= i_trip <= 48, "A",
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
    check("ESTOP_OK @ 3.3 V giriş", v[3.3]["ok"], v[3.3]["ok"] > 2.4, "V", "74HC08 VIH = 0.7 x 3.3 = 2.31 V")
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
                        "VHI hi 0 PULSE(0 1 2u 10n 10n %gu 50u)" % (ton * 1e6 - 0.52))
        n = n.replace("VLI li 0 PULSE(1 0 1.7u 10n 10n 48.6u 50u)",
                      "VLI li 0 PULSE(1 0 1.48u 10n 10n %gu 50u)" % (ton * 1e6 + 0.52))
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
    # (label, V amplitude, phase lead) chosen for ~10 A rms (SEM economy driving) and the design maximum
    cases = [("ölçülen nominal, 6 A rms", 8.49), ("motor etiketi, 20 A rms", 28.28)]
    for label, ipk in cases:
        net = base.replace(".param ipk=42.4 lag=25.8", ".param ipk=%g lag=25.8" % ipk)
        net = net.split(".control")[0] + """.control
tran 50n 25m 0 50n uic
meas tran ia_rms rms i(VIA) from=10m to=25m
meas tran ve_max max v(bus_e) from=10m to=25m
meas tran ve_min min v(bus_e) from=10m to=25m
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
        print("  -- %s: faz akımı %.1f A rms" % (label, v["ia_rms"]))
        check("Elektrolitik başına ripple (%s)" % label, v["ie_cap"], v["ie_cap"] < 1.2, "A rms",
              "220 µF/100 V 105 °C genel amaçlı ≈ 1.2 A (VERIFY: Lescon datasheet)")
        check("MLCC başına ripple (%s)" % label, v["im_cap"], v["im_cap"] < 2.0, "A rms")
        check("Bara dalgalanması, elektrolitik düğümü (%s)" % label, v["ve_pp"], v["ve_pp"] < 2.0, "V p-p")
    print("  bilgi: elektrolitik başına ripple / faz akımı oranı %.3f A/A" % ratio)


if __name__ == "__main__":
    for f in (csa, estop, bootstrap, divider, dclink):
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
