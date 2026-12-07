"""Route all signal nets with Freerouting (https://freerouting.app), keeping the power copper.

  1. expects a board straight after route_power.py (power pours, stitching vias, Kelvin taps)
  2. locks every existing track/via, exports Specctra DSN
  3. runs Freerouting headless:  java -jar <jar> -de board.dsn -do board.ses -mp <passes>
  4. imports the SES session, refills zones

Usage: python3 autoroute_fr.py BOARD.kicad_pcb [freerouting.jar] [max_passes]
Default jar: $FREEROUTING_JAR or /home/user/ext/freerouting/freerouting-2.6.0-executable.jar
(download: https://repo1.maven.org/maven2/app/freerouting/freerouting/2.6.0/, check the .sha1)
"""
import os
import subprocess
import sys
import pcbnew

board_path = sys.argv[1]
jar = sys.argv[2] if len(sys.argv) > 2 else os.environ.get(
    "FREEROUTING_JAR", "/home/user/ext/freerouting/freerouting-2.6.0-executable.jar")
passes = sys.argv[3] if len(sys.argv) > 3 else "100"
base = os.path.splitext(board_path)[0]
dsn, ses = base + ".dsn", base + ".ses"

b = pcbnew.LoadBoard(board_path)
n = 0
for t in b.GetTracks():
    t.SetLocked(True)          # power copper from route_power.py must not be moved
    n += 1
b.Save(board_path)
b = pcbnew.LoadBoard(board_path)
if not pcbnew.ExportSpecctraDSN(b, dsn):
    sys.exit("DSN export failed")
# In1 (GND) and In2 (+BATT/GND) are planes: keep the autorouter off them, otherwise it routes
# signals there and splits the GND reference plane into islands.
txt = open(dsn, encoding="utf-8").read()
for lay in ("In1.Cu", "In2.Cu"):
    txt = txt.replace("(layer %s\n      (type signal)" % lay, "(layer %s\n      (type power)" % lay)
# Freerouting checks copper clearance but not drill-to-drill spacing (JLC: 0.5 mm).  Routing
# with 0.65 mm via pads makes 0.65 + 0.15 clearance = 0.8 mm pitch -> 0.5 mm between 0.3 mm holes.
import re
txt = re.sub(r"Via\[0-(\d)\]_600:300_um", r"Via[0-\1]_650:300_um", txt)
m = re.search(r'\(padstack "Via\[0-\d\]_650:300_um"', txt)
if m:
    j = txt.index("(attach", m.start())
    txt = txt[:m.start()] + txt[m.start():j].replace(" 600)", " 650)") + txt[j:]
# rev 0.3.1 (dış inceleme: "bazı yerler çok yakın"): FR_CLEARANCE=250 routes the Default class with
# 0.25 mm instead of the 0.2 mm DRC minimum and falls back to 0.2 mm if nets stay unrouted.  On this
# 2-layer board three 0.25 mm runs left 23-35 connections open (MCU fan-out), so 0.2 mm is the default.
base_txt = txt
snap = board_path + ".pre_fr"
import shutil
shutil.copy(board_path, snap)
for clr in (os.environ.get("FR_CLEARANCE", "200"), "200"):
    txt = base_txt.replace("(clearance 200.1", "(clearance %s.1" % clr)
    open(dsn, "w", encoding="utf-8").write(txt)
    print("DSN: %s (%d locked items, inner layers = planes, Default clearance %s um)" % (dsn, n, clr))
    if os.path.exists(ses):
        os.remove(ses)
    cmd = ["java", "-jar", jar, "-de", dsn, "-do", ses, "-mp", passes]
    print("running:", " ".join(cmd), flush=True)
    r = subprocess.run(cmd + ["--gui.enabled=false"], timeout=3 * 3600)
    if r.returncode != 0 or not os.path.exists(ses):
        # Freerouting 1.x does not know --gui.enabled; retry without it
        r = subprocess.run(cmd, timeout=3 * 3600)
    if not os.path.exists(ses):
        sys.exit("Freerouting produced no session file")
    shutil.copy(snap, board_path)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import ses_import
    ses_import.main(board_path, ses)
    chk = pcbnew.LoadBoard(board_path)
    pcbnew.ZONE_FILLER(chk).Fill(chk.Zones())
    chk.BuildConnectivity()
    left = chk.GetConnectivity().GetUnconnectedCount(True)
    print("clearance %s um: %d unconnected" % (clr, left))
    if left == 0 or clr == "200":
        break
    shutil.copy(snap, board_path)
os.remove(snap)

# KiCad 7's ImportSpecctraSES() needs the GUI editor, so our own reader (ses_import) is used above
b = pcbnew.LoadBoard(board_path)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
# Kelvin tap stubs from route_power.py that Freerouting bypassed (it joined at the pad) are
# left with a free end: remove them so no sense-line antenna remains.
b.BuildConnectivity()
conn = b.GetConnectivity()
base = conn.GetUnconnectedCount(True)
dangling = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and conn.TestTrackEndpointDangling(t, False)]
removed = 0
for t in dangling:          # keep a stub if removing it would open a connection
    b.Remove(t)
    b.BuildConnectivity()
    if b.GetConnectivity().GetUnconnectedCount(True) > base:
        b.Add(t)
        b.BuildConnectivity()
    else:
        removed += 1
print("removed %d of %d dangling stubs" % (removed, len(dangling)))
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(board_path)
b = pcbnew.LoadBoard(board_path)
b.BuildConnectivity()
print("Freerouting done: %d unconnected" % b.GetConnectivity().GetUnconnectedCount(True))
for f in (dsn, ses):
    os.remove(f)
