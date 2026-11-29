#!/usr/bin/env bash
# Şemayı, netlisti, doğrulamayı, BOM'u ve PDF'i yeniden üretir.
# PCB yalnızca --pcb verilirse ve kart henüz yoksa üretilir (elle layout'un üzerine yazmamak için).
set -euo pipefail
cd "$(dirname "$0")"
K=../kicad
python3 gen_sch.py "$K"
kicad-cli sch export netlist -o "$K/sem-g4-driver.net" "$K/sem-g4-driver.kicad_sch" >/dev/null
python3 verify.py "$K/sem-g4-driver.net"
python3 gen_bom.py ../bom
python3 gen_cost.py ../bom/BOM.csv ../bom/SEM-G4_Maliyet.xlsx
kicad-cli sch export pdf -o ../docs/schematic.pdf "$K/sem-g4-driver.kicad_sch" >/dev/null
if [[ "${1:-}" == "--pcb" ]]; then
  if [[ -f "$K/sem-g4-driver.kicad_pcb" && "${2:-}" != "--force" ]]; then
    echo "PCB zaten var; elle layout'u korumak için atlandı (üzerine yazmak için: --pcb --force)."
  else
    python3 gen_pcb.py "$K/sem-g4-driver.net" "$K/sem-g4-driver.kicad_pcb"
    python3 route_power.py "$K/sem-g4-driver.kicad_pcb"
    python3 router.py "$K/sem-g4-driver.kicad_pcb" 4
    python3 fill_zones.py "$K/sem-g4-driver.kicad_pcb"
  fi
fi
echo "Tamam."
