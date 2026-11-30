#!/usr/bin/env python3
"""
SEM-G4 host tool: talks to the vehicle controller (STM32F) over its host UART,
or directly to the driver UART for bench work (--direct).

  python3 sem_host.py monitor /dev/ttyUSB0 [--csv log.csv]
  python3 sem_host.py auto    /dev/ttyUSB0 --throttle 300 --seconds 10   (AUTO mode, wheels lifted first!)
  python3 sem_host.py param   /dev/ttyUSB0 MAX_PHASE_CURRENT_mA 30000
  python3 sem_host.py clear   /dev/ttyUSB0
  python3 sem_host.py learn-halls /dev/ttyUSB0          (wheels lifted, driver idle)
  python3 sem_host.py selftest                          (protocol self-test, no hardware)

Requires pyserial for hardware commands:  pip install pyserial
"""
import argparse
import struct
import sys
import time

# --------------------------------------------------------------------- protocol
MSG = dict(DRIVE=0x01, SET_PARAM=0x02, CLEAR_FAULT=0x03, TLM_FAST=0x81, TLM_SLOW=0x82, PARAM_ACK=0x83,
           HOST_CMD=0x10, HOST_MODE=0x11, VC_STATUS=0x90)
PARAMS = dict(MAX_PHASE_CURRENT_mA=1, MAX_REGEN_CURRENT_mA=2, MAX_BUS_CURRENT_mA=3, RAMP_mA_PER_MS=4,
              MAX_RPM=5, SPEED_KP_x1000=6, SPEED_KI_x1000=7, HALL_LEARN=20)
STATES = {0: "INIT", 1: "IDLE", 2: "RUN", 3: "FAULT", 4: "CALIB", 0xFF: "?"}
FAULTS = ["OC_HW", "OC_SW", "OVERVOLT", "UNDERVOLT", "OT_FET", "OT_MOTOR", "HALL", "COMM_TIMEOUT",
          "ESTOP", "CALIB", "THROTTLE_AT_EN", "STALL"]
WARNINGS = ["DERATE_TEMP", "DERATE_VOLT", "CURRENT_LIMIT", "HALL_GLITCH"]
VC_FAULTS = ["PEDAL_RANGE", "HOST_TIMEOUT", "DRIVER_TIMEOUT", "DRIVER_FAULT"]


def crc16(data: bytes) -> int:
    crc = 0xFFFF
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if crc & 0x8000 else (crc << 1) & 0xFFFF
    return crc


def cobs_encode(data: bytes) -> bytes:
    out = bytearray([0])
    code_pos, code = 0, 1
    for b in data:
        if b == 0:
            out[code_pos] = code
            code_pos, code = len(out), 1
            out.append(0)
        else:
            out.append(b)
            code += 1
            if code == 0xFF:
                out[code_pos] = code
                code_pos, code = len(out), 1
                out.append(0)
    out[code_pos] = code
    return bytes(out)


def cobs_decode(data: bytes):
    out = bytearray()
    i = 0
    while i < len(data):
        code = data[i]
        if code == 0 or i + code > len(data):
            return None
        out += data[i + 1:i + code]
        i += code
        if code != 0xFF and i != len(data):
            out.append(0)
    return bytes(out)


def frame(msg_type: int, payload: bytes = b"") -> bytes:
    raw = bytes([msg_type, len(payload)]) + payload
    return cobs_encode(raw + struct.pack("<H", crc16(raw))) + b"\x00"


class Receiver:
    def __init__(self):
        self.buf = bytearray()
        self.ok = self.bad = 0

    def feed(self, data: bytes):
        for b in data:
            if b:
                self.buf.append(b)
                continue
            raw = cobs_decode(bytes(self.buf)) if self.buf else None
            self.buf.clear()
            if not raw or len(raw) < 4 or raw[1] + 4 != len(raw):
                self.bad += 1
                continue
            if struct.unpack("<H", raw[-2:])[0] != crc16(raw[:-2]):
                self.bad += 1
                continue
            self.ok += 1
            yield raw[0], raw[2:-2]


def decode(t: int, p: bytes):
    if t == MSG["TLM_FAST"] and len(p) == 18:
        k = ("seq", "state", "faults", "warnings", "vbus_mV", "ibus_mA", "iq_mA", "iq_ref_mA", "rpm", "duty_pm")
        return "TLM_FAST", dict(zip(k, struct.unpack("<BBHBHhhhhh", p[:17])))
    if t == MSG["TLM_SLOW"] and len(p) == 23:
        k = ("temp_fet_dC", "temp_motor_dC", "energy_mWh", "charge_mAh", "uptime_ms", "hall_count",
             "fw_major", "fw_minor", "proto")
        return "TLM_SLOW", dict(zip(k, struct.unpack("<hhIIIIBBB", p)))
    if t == MSG["PARAM_ACK"] and len(p) == 6:
        return "PARAM_ACK", dict(zip(("id", "ok", "value"), struct.unpack("<BBi", p)))
    if t == MSG["VC_STATUS"] and len(p) == 11:
        k = ("mode", "faults", "override", "throttle_pm", "pedal_pm", "brake", "drv_state", "drv_faults")
        return "VC_STATUS", dict(zip(k, struct.unpack("<BBBhhBBH", p)))
    return "UNKNOWN_%02X" % t, {"raw": p.hex()}


def bits(v, names):
    return ",".join(n for i, n in enumerate(names) if v & (1 << i)) or "-"


# --------------------------------------------------------------------- commands
def open_port(port):
    try:
        import serial  # type: ignore
    except ImportError:
        sys.exit("pyserial gerekli:  pip install pyserial")
    return serial.Serial(port, 230400, timeout=0.01)


def host_cmd(throttle, enable=1, regen=0):
    return frame(MSG["HOST_CMD"], struct.pack("<hBB", throttle, enable, regen))


def drive_cmd(seq, throttle, enable=1):
    return frame(MSG["DRIVE"], struct.pack("<BBBh", seq & 0xFF, 1, 1 if enable else 0, throttle))


def run_monitor(ser, seconds=None, csv_path=None, send=None, period=0.05):
    rx = Receiver()
    fast, slow, vc = {}, {}, {}
    csv = open(csv_path, "w") if csv_path else None
    if csv:
        csv.write("t_s,state,faults,vbus_V,ibus_A,iq_A,iq_ref_A,rpm,duty,t_fet_C,t_motor_C,energy_Wh,vc_mode,throttle\n")
    t0 = time.time()
    t_send = 0
    seq = 0
    try:
        while seconds is None or time.time() - t0 < seconds:
            now = time.time()
            if send and now - t_send >= period:
                t_send = now
                seq += 1
                ser.write(send(seq))
            for t, p in rx.feed(ser.read(512)):
                kind, d = decode(t, p)
                if kind == "TLM_FAST":
                    fast = d
                elif kind == "TLM_SLOW":
                    slow = d
                elif kind == "VC_STATUS":
                    vc = d
                elif kind == "PARAM_ACK":
                    print("PARAM_ACK", d)
            if fast and now - getattr(run_monitor, "_last", 0) > 0.2:
                run_monitor._last = now
                line = ("%6.1fs %-5s V=%5.2f Ibat=%6.2f Iq=%6.2f/%6.2f rpm=%6d duty=%4.2f Tfet=%5.1f Tmot=%5.1f "
                        "E=%6.2fWh F[%s] W[%s]" % (
                            now - t0, STATES.get(fast["state"], "?"), fast["vbus_mV"] / 1000, fast["ibus_mA"] / 1000,
                            fast["iq_mA"] / 1000, fast["iq_ref_mA"] / 1000, fast["rpm"], fast["duty_pm"] / 1000,
                            slow.get("temp_fet_dC", 0) / 10, slow.get("temp_motor_dC", 0) / 10,
                            slow.get("energy_mWh", 0) / 1000, bits(fast["faults"], FAULTS),
                            bits(fast["warnings"], WARNINGS)))
                if vc:
                    line += " | VC %s thr=%d pedal=%d brake=%d F[%s]" % (
                        "AUTO" if vc["mode"] else "MAN", vc["throttle_pm"], vc["pedal_pm"], vc["brake"],
                        bits(vc["faults"], VC_FAULTS))
                print(line, flush=True)
                if csv:
                    csv.write("%.2f,%d,%d,%.3f,%.3f,%.3f,%.3f,%d,%.3f,%.1f,%.1f,%.3f,%d,%d\n" % (
                        now - t0, fast["state"], fast["faults"], fast["vbus_mV"] / 1000, fast["ibus_mA"] / 1000,
                        fast["iq_mA"] / 1000, fast["iq_ref_mA"] / 1000, fast["rpm"], fast["duty_pm"] / 1000,
                        slow.get("temp_fet_dC", 0) / 10, slow.get("temp_motor_dC", 0) / 10,
                        slow.get("energy_mWh", 0) / 1000, vc.get("mode", -1), vc.get("throttle_pm", 0)))
    except KeyboardInterrupt:
        pass
    finally:
        if csv:
            csv.close()
    print("frames ok %d, bad %d" % (rx.ok, rx.bad))


def selftest():
    assert crc16(b"123456789") == 0x29B1
    import random
    random.seed(1)
    for n in range(0, 300):
        data = bytes(random.choice([0, random.randrange(256)]) for _ in range(n))
        enc = cobs_encode(data)
        assert 0 not in enc and cobs_decode(enc) == data, n
    rx = Receiver()
    f = frame(MSG["TLM_FAST"], struct.pack("<BBHBHhhhhhB", 7, 2, 0x10, 0, 54600, -1200, 25000, 26000, 3000, 950, 0))
    got = list(rx.feed(f))
    assert got and decode(*got[0])[1]["vbus_mV"] == 54600
    print("python protocol selftest OK")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["monitor", "auto", "param", "clear", "learn-halls", "selftest"])
    ap.add_argument("port", nargs="?")
    ap.add_argument("name", nargs="?")
    ap.add_argument("value", nargs="?", type=int)
    ap.add_argument("--csv")
    ap.add_argument("--seconds", type=float)
    ap.add_argument("--throttle", type=int, default=0, help="per-mille, AUTO mode")
    ap.add_argument("--direct", action="store_true", help="port is the driver UART (no vehicle controller)")
    a = ap.parse_args()
    if a.cmd == "selftest":
        return selftest()
    ser = open_port(a.port)
    if a.cmd == "monitor":
        if a.direct:   # keep the driver's comm watchdog fed with a disabled DRIVE
            run_monitor(ser, a.seconds, a.csv, send=lambda s: drive_cmd(s, 0, enable=0))
        else:
            run_monitor(ser, a.seconds, a.csv)
    elif a.cmd == "auto":
        if a.direct:
            # bench: arm with zero throttle for 0.5 s, then apply
            t0 = time.time()
            run_monitor(ser, a.seconds or 10, a.csv,
                        send=lambda s: drive_cmd(s, a.throttle if time.time() - t0 > 0.5 else 0))
        else:
            ser.write(frame(MSG["HOST_MODE"], bytes([1])))
            t0 = time.time()
            run_monitor(ser, a.seconds or 10, a.csv,
                        send=lambda s: host_cmd(a.throttle if time.time() - t0 > 0.5 else 0))
            ser.write(frame(MSG["HOST_MODE"], bytes([0])))
    elif a.cmd == "param":
        pid = PARAMS[a.name] if a.name in PARAMS else int(a.name)
        ser.write(frame(MSG["SET_PARAM"], struct.pack("<Bi", pid, a.value)))
        run_monitor(ser, 1.0)
    elif a.cmd == "clear":
        ser.write(frame(MSG["CLEAR_FAULT"]))
        run_monitor(ser, 1.0)
    elif a.cmd == "learn-halls":
        print("UYARI: tekerlekler yerden kesilmiş olmalı. 5 saniye içinde başlıyor...")
        time.sleep(5)
        ser.write(frame(MSG["SET_PARAM"], struct.pack("<Bi", PARAMS["HALL_LEARN"], 1)))
        run_monitor(ser, 6.0)


if __name__ == "__main__":
    main()
