# SEM-G4 — 48 V / 1 kW Motor Sürücü (rev 0.1 taslak)

Shell Eco-marathon aracı için STM32G474 tabanlı, üç fazlı FOC motor sürücü.

| | |
|---|---|
| MCU | STM32G474RET6, dahili OPAMP ile 3 şönt akım ölçümü, COMP+DAC ile donanım aşırı akım kesmesi |
| Güç katı | 3× LM5109B + 6× BSC035N10NS5 (100 V, 3.5 mΩ) |
| Besleme | LM5164 (48→12 V) → AP63205 (12→5 V) → TLV75733 (3.3 V) |
| Arayüz | CAN, USB-C (DFU), UART, I2C, hall + motor NTC, gaz/fren |
| Kart | 130 × 100 mm, 4 katman |

**Durum:** Şema tamam (212 bileşen, bağlantı doğrulaması geçti). PCB'de yerleşim var, yollar çizilmedi. Üretim öncesi adımlar için → [docs/PLAN.md](docs/PLAN.md)

- Şema PDF: [docs/schematic.pdf](docs/schematic.pdf)
- Yerleşim: [docs/pcb_floorplan.png](docs/pcb_floorplan.png)
- BOM: [bom/BOM.csv](bom/BOM.csv) · Maliyet (Excel, tahmini fiyatlar): [bom/SEM-G4_Maliyet.xlsx](bom/SEM-G4_Maliyet.xlsx)

Açmak için: KiCad 7 veya daha yeni bir sürümle `kicad/sem-g4-driver.kicad_pro` dosyasını açın.
Yeniden üretmek için: `tools/build.sh` (KiCad 7 `kicad-cli` ve `pcbnew` Python modülü gerekir).
