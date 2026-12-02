# SEM-G4 — 48 V / 1 kW Motor Sürücü (rev 0.2)

Shell Eco-marathon aracı için STM32G474 tabanlı, üç fazlı FOC motor sürücü.

| | |
|---|---|
| MCU | STM32G474RET6, dahili OPAMP ile 3 şönt akım ölçümü, COMP+DAC ile donanım aşırı akım kesmesi |
| Güç katı | 3× LM5109B + 6× BSC035N10NS5 (100 V, 3.5 mΩ) |
| Besleme | LM5164 (48→12 V) → AP63205 (12→5 V) → TLV75733 (3.3 V) |
| Arayüz | CAN, UART, I2C, hall + motor NTC, gaz/fren. Yükleme: SWD (ST-Link) |
| Kart | 140 × 100 mm, 4 katman |
| Otonom kontrol | CAN (2 konnektör) + donanım enable / acil durdurma girişi |

**Durum:** rev 0.2. Şema doğrulandı (228 bileşen). PCB tamamen yönlendirildi: DRC 0 hata, 0 eksik bağlantı, üretim dosyaları hazır → [docs/PLAN.md](docs/PLAN.md) Bölüm 13.
Yazılım (sürücü + araç STM32F + PC aracı) ve sanal testler (protokol 612/612, SIL 41/41, SPICE 20/22) → [docs/FIRMWARE.md](docs/FIRMWARE.md)

- Şema PDF: [docs/schematic.pdf](docs/schematic.pdf)
- PCB: [docs/pcb_routed.png](docs/pcb_routed.png) · DRC: [docs/drc_report.txt](docs/drc_report.txt) · Üretim dosyaları: `fab/`
- **Üretim öncesi tasarım incelemesi:** [docs/DESIGN_REVIEW.md](docs/DESIGN_REVIEW.md) · **Test raporu:** [docs/TEST_REPORT.md](docs/TEST_REPORT.md)
- Üretim rehberi (fabrika siparişi, DFM, montaj): [docs/MANUFACTURING.md](docs/MANUFACTURING.md)
- Mekanik veriler (ölçü, ağırlık, şase yerleşimi, STEP/STL/DXF): [docs/MECHANICAL.md](docs/MECHANICAL.md)
- BOM: [bom/BOM.csv](bom/BOM.csv) · Maliyet (Excel, tahmini fiyatlar): [bom/SEM-G4_Maliyet.xlsx](bom/SEM-G4_Maliyet.xlsx)

Açmak için: KiCad 7 veya daha yeni bir sürümle `kicad/sem-g4-driver.kicad_pro` dosyasını açın.
Yeniden üretmek için: `tools/build.sh` (KiCad 7 `kicad-cli` ve `pcbnew` Python modülü gerekir).
