#!/usr/bin/env python3
"""Cross-check: frames built by the C firmware code must decode identically in the Python host tool,
and frames built in Python must be byte-identical to C."""
import os
import struct
import subprocess
import sys

sys.path.insert(0, os.path.dirname(__file__))
import sem_host as h  # noqa: E402

exe = sys.argv[1]
out = subprocess.run([exe], capture_output=True, text=True, check=True).stdout.split("\n")
vec = dict(line.split(" ", 1) for line in out if line.strip())
fail = 0


def check(cond, msg):
    global fail
    print(("  ok   " if cond else "  FAIL ") + msg)
    fail += 0 if cond else 1


rx = h.Receiver()
t, p = next(rx.feed(bytes.fromhex(vec["TLM_FAST"])))
k, d = h.decode(t, p)
check(k == "TLM_FAST" and d["vbus_mV"] == 54600 and d["ibus_mA"] == -1200 and d["rpm"] == -3000
      and d["faults"] == 0x90, "C TLM_FAST decodes in Python: %s" % d)
t, p = next(rx.feed(bytes.fromhex(vec["TLM_SLOW"])))
k, d = h.decode(t, p)
check(d["temp_fet_dC"] == 853 and d["temp_motor_dC"] == -100 and d["energy_mWh"] == 123456, "C TLM_SLOW decodes")
t, p = next(rx.feed(bytes.fromhex(vec["VC_STATUS"])))
k, d = h.decode(t, p)
check(d["mode"] == 1 and d["throttle_pm"] == 400 and d["drv_state"] == 2, "C VC_STATUS decodes")
py = h.frame(h.MSG["DRIVE"], struct.pack("<BBBh", 9, 1, 1, 0)).hex()
check(py == vec["DRIVE"], "Python DRIVE frame byte-identical to C (%s)" % py)
h.selftest()
print("test_cross: %s" % ("OK" if fail == 0 else "%d FAILED" % fail))
sys.exit(1 if fail else 0)
