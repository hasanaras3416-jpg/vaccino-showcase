# SEM-G4 — 48 V / 1 kW Motor Sürücü (rev 0.3)

Shell Eco-marathon aracı için STM32F407 tabanlı, üç fazlı FOC motor sürücü. rev 0.3'te bütün parçalar **yurt içinden** (öncelikle direnc.net) alınabilecek şekilde seçildi ve kart **2 katmana** indirildi.

| | |
|---|---|
| MCU | STM32F407VGT6 (LQFP-100), 8 MHz kristal MCU'nun yanında |
| Güç katı | 3× IR2104S + 6× IRFB4110 (TO-220, 100 V, 3.7 mΩ), alüminyum L baraya izoleli |
| Akım ölçümü | 3× 5 mΩ şönt, TLV9062 fark kuvvetlendirici (G = 6.2, ±50 A) |
| Donanım koruması | LM393 ile aşırı akım (45 A) ve aşırı gerilim (57.5 V), 74HC08 ile ESTOP + enable → IR2104 ~SD ve TIM1 BKIN |
| Besleme | XL7015 (48→12 V) → MP1584EN (12→5 V) → AMS1117-3.3 |
| Arayüz | CAN (SN65HVD230 + SM712), UART, I2C, hall + motor NTC, gaz/fren; 2.54 mm tunik konnektörler. Yükleme: 1×5 2.54 mm SWD (ST-Link V2) |
| Kart | 150 × 100 mm, 2 katman, en ince yol/aralık 0.2 mm |

**Durum:** rev 0.3. Şema doğrulandı (234 bileşen). PCB yönlendirildi; DRC sonucu → [docs/TEST_REPORT.md](docs/TEST_REPORT.md) ve [docs/drc_report.txt](docs/drc_report.txt).
Yazılım (sürücü + araç STM32F + PC aracı) ve sanal testler (protokol 612/612, birim 23/23, SIL 41/41, SPICE 21/23) → [docs/FIRMWARE.md](docs/FIRMWARE.md)

- **Yurt içi tedarik listesi (direnc.net bağlantıları, stok durumu, yedekler):** [docs/TEDARIK.md](docs/TEDARIK.md)
- Tasarım ve hesaplar: [docs/PLAN.md](docs/PLAN.md)
- Şema PDF: [docs/schematic.pdf](docs/schematic.pdf)
- PCB: [docs/pcb_routed.png](docs/pcb_routed.png) · [docs/pcb_back.png](docs/pcb_back.png) · Üretim dosyaları: `fab/`
- **Üretim öncesi tasarım incelemesi:** [docs/DESIGN_REVIEW.md](docs/DESIGN_REVIEW.md) · **Test raporu:** [docs/TEST_REPORT.md](docs/TEST_REPORT.md)
- Üretim rehberi (sipariş parametreleri, montaj): [docs/MANUFACTURING.md](docs/MANUFACTURING.md)
- Mekanik veriler (ölçü, ağırlık, soğutucu bara, STEP/STL/DXF): [docs/MECHANICAL.md](docs/MECHANICAL.md)
- BOM: [bom/BOM.csv](bom/BOM.csv) · Maliyet (Excel): [bom/SEM-G4_Maliyet.xlsx](bom/SEM-G4_Maliyet.xlsx)

Açmak için: KiCad 7 veya daha yeni bir sürümle `kicad/sem-g4-driver.kicad_pro` dosyasını açın.
Yeniden üretmek için: `tools/build.sh` (KiCad 7 `kicad-cli` ve `pcbnew` Python modülü gerekir).
