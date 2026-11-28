"""Fill all zones of a saved board (separate process: pcbnew needs a loaded board)."""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(sys.argv[1])
print("zones filled")
