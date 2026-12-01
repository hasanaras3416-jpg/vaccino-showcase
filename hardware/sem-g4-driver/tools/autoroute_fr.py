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
print("DSN: %s (%d locked items)" % (dsn, n))

cmd = ["java", "-jar", jar, "-de", dsn, "-do", ses, "-mp", passes]
print("running:", " ".join(cmd), flush=True)
r = subprocess.run(cmd + ["--gui.enabled=false"], timeout=3 * 3600)
if r.returncode != 0 or not os.path.exists(ses):
    # Freerouting 1.x does not know --gui.enabled; retry without it
    r = subprocess.run(cmd, timeout=3 * 3600)
if not os.path.exists(ses):
    sys.exit("Freerouting produced no session file")

b = pcbnew.LoadBoard(board_path)
if not pcbnew.ImportSpecctraSES(b, ses):
    sys.exit("SES import failed")
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(board_path)
b = pcbnew.LoadBoard(board_path)
b.BuildConnectivity()
print("Freerouting done: %d unconnected" % b.GetConnectivity().GetUnconnectedCount(True))
for f in (dsn, ses):
    os.remove(f)
