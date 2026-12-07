#!/usr/bin/env bash
# Şemayı, netlisti, doğrulamayı, BOM'u ve PDF'i yeniden üretir.
#   ./build.sh                     şema + BOM + PDF (PCB'ye dokunmaz)
#   ./build.sh --pcb --force       PCB'yi baştan üretir ve dahili router ile çizer
#   ./build.sh --pcb --force --fr  PCB'yi baştan üretir ve Freerouting ile çizer (önerilen)
#   ./build.sh --fab               mevcut PCB'den üretim dosyaları (fab_prep + DRC + Gerber/CPL/BOM)
# PCB'yi elle düzenlemeye başladıktan sonra --pcb kullanmayın: kart baştan üretilir.
set -euo pipefail
cd "$(dirname "$0")"
K=../kicad
B="$K/sem-g4-driver.kicad_pcb"
export KICAD7_FOOTPRINT_DIR=${KICAD7_FOOTPRINT_DIR:-/usr/share/kicad/footprints}

python3 gen_sch.py "$K"
kicad-cli sch export netlist -o "$K/sem-g4-driver.net" "$K/sem-g4-driver.kicad_sch" >/dev/null
python3 verify.py "$K/sem-g4-driver.net"
python3 gen_bom.py ../bom
python3 gen_cost.py ../bom/BOM.csv ../bom/SEM-G4_Maliyet.xlsx
kicad-cli sch export pdf -o ../docs/schematic.pdf "$K/sem-g4-driver.kicad_sch" >/dev/null

fab() {
  python3 fab_prep.py "$B"
  python3 fill_zones.py "$B"
  python3 -c "
import pcbnew
b = pcbnew.LoadBoard('$B')
pcbnew.WriteDRCReport(b, '../docs/drc_report.txt', pcbnew.EDA_UNITS_MILLIMETRES, True)"
  grep -E 'Found' ../docs/drc_report.txt
  rm -rf ../fab && python3 gen_fab.py "$B" ../fab
  rm -f "$K"/*.kicad_prl
}

if [[ " $* " == *" --pcb "* ]]; then
  if [[ -f "$B" && " $* " != *" --force "* ]]; then
    echo "PCB zaten var; elle layout'u korumak için atlandı (üzerine yazmak için: --pcb --force)."
  else
    python3 gen_pcb.py "$K/sem-g4-driver.net" "$B"
    python3 route_power.py "$B"
    python3 pair_route.py "$B"             # shunt Kelvin + amp inputs as coupled differential pairs
    if [[ " $* " == *" --fr "* ]]; then
      python3 autoroute_fr.py "$B"
    else
      python3 router.py "$B" 4
    fi
    python3 cleanup_pcb.py "$B"            # >= 0.2 mm tracks, dangling vias/segments (DRC-checked)
    python3 chamfer_corners.py "$B"        # 90° / acute corners -> 45° chamfers (DRC-checked)
    python3 chamfer_corners.py "$B" 0.2    # second pass, smaller cut for tight spots
    python3 fix_holes.py "$B"              # drill-to-drill >= 0.5 mm (vias next to THT pins)
    python3 stitch_gnd.py "$B"             # 2 layers: tie every GND pour island to the other layer
    python3 gnd_tie.py "$B"                # GND pads left on a fenced-in pour piece: track to the main pour
    python3 fill_zones.py "$B"
    fab
  fi
elif [[ " $* " == *" --fab "* ]]; then
  fab
fi
echo "Tamam."
