# SEM-G4 — 48 V / 1 kW Motor Sürücü: Tasarım ve Proje Planı

**Durum:** rev 0.3 (2026-12-05). Bütün parçalar yurt içinden (öncelik direnc.net) stoktan alınabilecek şekilde yeniden seçildi, kart 2 katmana indirildi. Üretim durumu için Bölüm 13, tedarik listesi için [TEDARIK.md](TEDARIK.md).

> Bu tasarım [paltatech/VESC-controller](https://github.com/paltatech/VESC-controller) projesinden fikir alır (donanım aşırı akım kesmesi, boot sırasında gate'lerin kapalı tutulması, filtrelenmiş ölçüm girişleri). Devre o projeden kopyalanmadı, sıfırdan çizildi.

### rev 0.3'te ne değişti (rev 0.2'ye göre)

| Konu | rev 0.2 | rev 0.3 | Neden |
|---|---|---|---|
| MCU | STM32G474RET6 (LQFP-64) | **STM32F407VGT6** (LQFP-100) | G474 yurt içinde yok. F407: CAN, FPU, 3 ADC, direnc.net'te stokta |
| MOSFET | 6× BSC035N10NS5 (SMD) | **6× IRFB4110** (TO-220) + alüminyum L bara | Düşük dirençli 100 V SMD MOSFET yurt içinde yok |
| Gate sürücü | 3× LM5109B | **3× IR2104S** | Yurt içi stok; dahili dead-time, tek PWM girişi |
| Akım ölçümü | 1 mΩ + G4 dahili OPAMP | **5 mΩ + 2× TLV9062** (G = 6.2) | 1 mΩ şönt yurt içinde yok, F407'de OPAMP yok |
| Aşırı akım | G4 COMP + DAC | **2× LM393** (45 A ve 57.5 V) | F407'de komparatör yok |
| Güvenlik lojiği | 7× 74LVC1G08 | **1× 74HC08** → IR2104 ~SD | Daha az parça, yurt içi stok |
| Besleme | LM5164 → AP63205 → TLV75733 | **XL7015 → MP1584 → AMS1117** | Yurt içi stok |
| CAN | TJA1051 + NUP2105L | **SN65HVD230 + SM712** | Yurt içi stok |
| Konnektör | JST-PH 2.0 mm | **2.54 mm tunik**; SWD 1×5 2.54 mm header kart kenarında | Yurt içi stok, ST-Link V2 jumper kablosu doğrudan takılır |
| Pasifler | 0603 | **0805** | Yurt içi stok, elle lehim |
| PCB | 4 katman, 140 × 100 mm | **2 katman, 150 × 100 mm**, en ince yol/aralık 0.2 mm | Yurt içi üretim kolaylığı ve maliyet |

---

## 1. Hedef özellikler

| Parametre | Hedef | Not |
|---|---|---|
| Batarya | 48 V nominal (13S Li-ion, 39–54.6 V) | Yarışma kitabındaki gerilim sınırını kontrol edin |
| Mutlak maksimum giriş | 60 V, 100 V MOSFET sınıfı | Donanım aşırı gerilim kesmesi 57.5 V |
| Sürekli güç | 1 kW (≈ 21 A DC) | |
| Faz akımı | Ölçüm aralığı ±50 A, donanım kesmesi 45 A, yazılım sınırı 30 A (varsayılan) | Motor etiketi 20 A |
| Kontrol | Hall destekli FOC | Kendi firmware'imiz ([FIRMWARE.md](FIRMWARE.md)) |
| PWM | 20 kHz, merkez hizalı | IR2104 dahili dead-time 520 ns |
| Haberleşme | UART (araç STM32F), CAN, I2C. Yükleme: SWD | |
| Kart | **150 × 100 mm, 2 katman**, 1.6 mm, 1 oz | En ince yol 0.2 mm (kısa pin çıkışları dahil), aralık 0.2 mm, 48 V netlerinde 0.6 mm |
| Motor | 48 V, 1000 W, 450 dev/dk, 20 A, 3 faz BLDC, diferansiyelle birleşik | 5 telli hall: +5 V, GND, HA, HB, HC |
| Motor ölçümü (2026-12-01) | Boşta 1.5 A, fren %50 sıkılı 7 A, tam sıkılı en fazla 20 A | Takımın tahmini: yarışta nominal ~6 A |
| Otonom kontrol | CAN (2 paralel konnektör) + donanım acil durdurma girişi | UART yedek kanal |

## 2. Mimari

```mermaid
flowchart LR
  BAT[48 V Batarya] -->|M4 pabuç| IN[TVS SMBJ58A + 4x220uF + 6x1uF]
  IN --> BR[3 faz köprü<br/>6x IRFB4110 TO-220<br/>alüminyum barada]
  IN --> B12[XL7015<br/>48→12 V]
  B12 --> DRV[3x IR2104S]
  B12 --> B5[MP1584<br/>12→5 V]
  B5 --> LDO[AMS1117<br/>5→3.3 V]
  DRV --> BR
  BR -->|U V W| MOT[Motor]
  BR --> SH[3x 5 mΩ şönt]
  SH --> AMP[2x TLV9062<br/>G = 6.2]
  AMP --> MCU[STM32F407VGT6<br/>TIM1, 3 ADC, CAN]
  AMP --> OCP[2x LM393<br/>45 A / 57.5 V]
  OCP --> AND[74HC08]
  ES[ESTOP girişi<br/>fail-safe] --> AND
  MCU -->|DRV_EN| AND
  AND -->|EN_HW → ~SD| DRV
  AND -->|BRK_N| MCU
  MCU -->|3 PWM| DRV
  MOT -->|Hall + NTC| MCU
  MCU --- IO[UART · CAN · I2C · gaz/fren]
```

### Neden bu parçalar?

| Blok | Seçim | Gerekçe |
|---|---|---|
| MCU | **STM32F407VGT6** | direnc.net'te stokta. 168 MHz Cortex-M4F (mevcut kayan noktalı firmware doğrudan taşındı), dahili CAN, üç ADC ile üç faz akımı aynı anda örneklenir. Alternatifler: F401 (CAN yok), F103 (FPU yok) |
| Gate sürücü | **3× IR2104S** | Yurt içi stok. Tek PWM girişi ve dahili 520 ns dead-time sayesinde shoot-through yazılımla oluşamaz. ~SD girişi donanım kesmesine bağlı |
| MOSFET | **IRFB4110** (100 V, 3.7 mΩ, TO-220) | Yurt içinde bulunan en düşük dirençli 100 V MOSFET. TO-220 tırnakları kartın üst kenarındaki alüminyum L baraya izoleli vidalanır |
| Akım ölçümü | 3× 5 mΩ şönt + TLV9062 fark kuvvetlendiricisi (G = 6.2) | 31 mV/A, ±50 A. Dördüncü kuvvetlendirici 1.65 V referansı tamponlar |
| Donanım koruması | 2× LM393 + 74HC08 | Akım > 45 A veya bara > 57.5 V ya da ESTOP açılırsa IR2104'ler yazılımdan bağımsız kapanır |
| Besleme | XL7015 → MP1584 → AMS1117 | Değerler üretici datasheet uygulama devrelerinden |
| Güç bağlantısı | M4 cıvatalı kablo pabucu pedleri | Araçtaki titreşimde lehim pedinden daha güvenilir |

## 3. Hesaplar

### 3.1 Gerilim payı
- 13S tam dolu: 54.6 V. TVS SMBJ58A: standoff 58 V. Donanım aşırı gerilim kesmesi 57.5 V (LM393, VBUS bölücüsü).
- MOSFET V(BR)DSS 100 V. IR2104'ün VS pini −5 V'a kadar dayanır; komütasyon döngüsünü kısa tutmak için her fazda iki 1 µF/100 V MLCC köprünün hemen altında, +BATT parmağının üzerinde.

### 3.2 Kayıplar (hesap)

| | 6 A faz (nominal) | 20 A faz (motor etiketi) |
|---|---|---|
| İletim (3 faz, Rds sıcakken 5.5 mΩ) | ~0.6 W | ~6.6 W |
| Anahtarlama (IR2104 ~0.2/0.36 A sürüş, geçiş ~0.45 µs) | ~3.5 W | ~12 W |
| Şönt (3× 5 mΩ, alt taraf) | ~0.3 W | ~3 W |
| Lojik ve besleme | ~0.5 W | ~0.5 W |
| **Toplam** | **~5 W** | **~22 W** |

- IR2104'ün düşük sürme akımı anahtarlama kaybını baskın yapıyor. **İyileştirme seçeneği (rev 0.4):** yurt içinde bulunan IR2110S (2 A sürüş) geçiş süresini ~5 kat kısaltır, anahtarlama kaybı 20 A'de ~2–3 W'a iner. Bunun için TIM1 tamamlayıcı çıkışları (CHxN) ve yazılım dead-time kullanılır.
- 20 A sürekli çalışmada bara ve TO-220'ler için alüminyum bara + kutu havalandırması gerekir; Eco-marathon tipik yükünde (~6 A) kayıp küçüktür.

### 3.3 Akım ölçümü
- Şönt 5 mΩ: 6 A'de 0.18 W, 20 A'de 2 W (3 W sınıf, 2512).
- Fark kuvvetlendiricisi: R_in = 1 kΩ, R_f = 6.2 kΩ → G = 6.2. 31 mV/A. Referans 1.65 V (10k/10k bölücü, TLV9062 ile tamponlu).
- Çıkış 1.65 V ± 1.55 V → **±50 A**. 12 bit ADC ile ≈ 26 mA/LSB.
- Giriş filtresi: 2 × 1 kΩ ve 1 nF → ~80 kHz. Kuvvetlendirici bant genişliği 485 kHz (SPICE).
- Dirençler %1 (yurt içi). 0.1 % bulunursa CMRR iyileşir; kazanç hatası firmware kalibrasyonuyla düzeltilir.

### 3.4 Donanım koruması
- **Aşırı akım:** LM393, her faz kuvvetlendiricisinin çıkışını OCP_TH = 3.3 × 12k/13k = 3.05 V ile karşılaştırır → (3.05 − 1.65) / 0.031 = **45 A** (SPICE: 45.07 A). LM393'ün giriş ortak mod aralığı VCC − 1.5 V olduğu için 5 V ile beslenir.
- **Aşırı gerilim:** dördüncü karşılaştırıcı VBUS_SENSE'i OV_TH = 2.79 V ile karşılaştırır → **57.5 V**.
- Açık-kollektör çıkışlar OCP_N'de birleşir (aktif düşük, 10k pull-up, 100 pF filtre).
- **Tek yönlü:** donanım kesmesi alçak taraf şöntünden toprağa akan yönde (kısa devre, shoot-through) çalışır. Ters yöndeki büyük akımı yazılım (42 A) keser.

### 3.5 Donanım enable / acil durdurma
- `BRK_N = ESTOP_OK AND OCP_N` → TIM1 break girişi (PB12): yazılım PWM'i kilitler.
- `EN_HW = BRK_N AND DRV_EN_MCU` → üç IR2104'ün ~SD girişi: altı MOSFET'in hepsi donanımla kapanır, MCU kilitlense bile.
- **Fail-safe:** ESTOP girişi 47k ile GND'ye çekili. Buton açılırsa veya kablo koparsa EN_HW düşer. 10k + BAT54S, 5 V girişi ~3.4 V'a kıskaçlar (74HC08 VIH = 2.31 V, F407 PB13 5 V toleranslı).
- Yarışma kurallarındaki acil stop genellikle batarya hattını kontaktörle keser; bu giriş ona ek bir katmandır.

### 3.6 DC link
- 4× 220 µF/100 V elektrolitik (Ø13 × 21 mm) + 6× 1 µF/100 V MLCC.
- SPICE: kondansatör başına ripple ≈ 0.143 × I_faz. 6 A'de 0.86 A (uygun), 20 A sürekli çalışmada 2.9 A (genel amaçlı elektrolitik için fazla). 20 A yalnızca hızlanmada kısa süre görülür; sürekli yüksek yük beklenirse low-ESR 105 °C seri veya 6 kondansatör.

### 3.7 Besleme zinciri
- **XL7015** (XLSEMI datasheet Rev 1.6): FB 1.25 V, 24k/2.7k → 12.36 V. 100 µH, SS310, 33 nF CFF, 100 µF + 10 µF çıkış. 48 V girişte önerilen en fazla yük 0.4 A; ihtiyaç ~0.15 A (gate sürüşü ~20 mA + 5 V zinciri).
- **MP1584** (MPS datasheet): FB 0.8 V, 210k/40.2k → 5.0 V. RFREQ 100k → ~900 kHz. 15 µH, SS34, 2× 22 µF, kompanzasyon 100k + 150 pF (datasheet 5 V tablosu). EN 100k/33k ile ~3 V.
- **AMS1117-3.3:** 5 V'tan 3.3 V, ~150 mA yük, 0.26 W. Çıkışta 22 µF tantal (kararlılık için ESR).

## 4. MCU pin haritası (STM32F407VGT6, LQFP-100)

| Fonksiyon | Pin | Çevre birimi |
|---|---|---|
| PWM A / B / C → IR2104 IN | PA8 / PA9 / PA10 | TIM1_CH1/2/3 (AF1) |
| Break (BRK_N) | PB12 | TIM1_BKIN (AF1) |
| ESTOP_OK / OCP_N izleme | PB13 / PB14 | GPIO, OCP_N ayrıca EXTI14 (düşen kenar) |
| Sürücü enable (DRV_EN_MCU) | PD14 | GPIO, 10k pull-down |
| Faz akımı A / B / C | PC0 / PC1 / PC2 | ADC123_IN10/11/12 (enjekte, TIM1 TRGO ile eş zamanlı) |
| Faz gerilimi A / B / C | PC3 / PA0 / PA1 | ADC123_IN13/0/1 |
| Bara gerilimi | PA4 | ADC12_IN4 |
| MOSFET NTC / motor NTC | PA5 / PA6 | ADC12_IN5/6 |
| Gaz | PA7 | ADC12_IN7 |
| Akım referansı (1.65 V) | PB0 | ADC12_IN8 (teşhis) |
| Hall 1/2/3 | PC6 / PC7 / PC8 | GPIO (TIM3_CH1..3 de mümkün) |
| Fren / yardımcı giriş | PC9 / PC10 | GPIO |
| UART TX / RX | PB10 / PB11 | USART3 (AF7) |
| CAN RX / TX | PB8 / PB9 | CAN1 (AF9) |
| I2C SCL / SDA | PB6 / PB7 | I2C1 (AF4) |
| LED durum / hata | PD12 / PD13 | GPIO |
| SWD | PA13, PA14, NRST | 1×5 2.54 mm header |
| HSE 8 MHz | PH0 / PH1 | Kristal MCU'nun hemen solunda |
| BOOT0 | pin 94 | 10k pull-down |

## 5. Malzeme listesi

Tam liste: [`../bom/BOM.csv`](../bom/BOM.csv) (`tools/design.py`'den otomatik). Tedarik bağlantıları ve stok durumu: [TEDARIK.md](TEDARIK.md). Maliyet: [`../bom/SEM-G4_Maliyet.xlsx`](../bom/SEM-G4_Maliyet.xlsx).

## 6. Proje fazları

| Faz | İş | Çıktı |
|---|---|---|
| **F1** Tedarik | TEDARIK.md'deki ⚠️ satırların stok kontrolü, sipariş | Parçalar |
| **F2** Üretim | Yurt içi 2 katman PCB, stencil, dizgi ([MANUFACTURING.md](MANUFACTURING.md)) | Kartlar |
| **F3** Mekanik | Alüminyum L bara, izolasyon pedleri, kutu ([MECHANICAL.md](MECHANICAL.md)) | Montajlı sürücü |
| **F4** Bring-up | Bölüm 8 | Çalışan donanım |
| **F5** Firmware | Kalibrasyon, hall öğrenme, motor parametreleri, CAN protokolü | Dönen motor |
| **F6** Verim testi | Tezgâh yükü ile verim haritası, ısıl test, PWM frekansı | Verim raporu |
| **F7** Araç entegrasyonu | Kablo demeti, CAN telemetri, acil stop, yarış ayarları | Yarışa hazır sürücü |

## 7. Doğrulama listesi

- [x] XL7015 pinleri ve uygulama devresi: XLSEMI datasheet Rev 1.6 (direnc.net'in barındırdığı PDF)
- [x] MP1584 pinleri, FB, FREQ, 5 V kompanzasyon: MPS datasheet (direnc.net'in barındırdığı PDF)
- [x] IR2104, TLV9062, LM393, 74LS08 (74HC08 ile aynı pin dizilimi), SN65HVD230, SM712, AMS1117, STM32F407VGTx: KiCad resmi kütüphane sembolleri ve footprint'leri
- [x] Akım ölçümü, aşırı akım eşiği, ESTOP, bootstrap, bölücüler: SPICE ([TEST_REPORT.md](TEST_REPORT.md))
- [ ] TEDARIK.md'deki ⚠️ satırlar (IRFB4110, IR2104S, SN65HVD230, AMS1117): sipariş günü stok
- [ ] 220 µF elektrolitiğin ripple akımı (Lescon datasheet)
- [ ] F407 pin haritası: CubeMX ile `.ioc` oluşturulup çakışma kontrolü (saat ağacı ve AF'ler firmware'de LL ile yazıldı)
- [ ] Yarışma kitabı: gerilim sınırı, acil stop kontaktörü, sigorta ve joulemetre gereksinimleri

## 8. İlk enerji verme (bring-up) prosedürü

**Güvenlik:** Akım sınırlı laboratuvar güç kaynağı kullanın. İlk denemelerde batarya kullanmayın. Göz koruması kullanın.

1. **Görsel kontrol:** LQFP-100 ve SOIC'lerde lehim köprüsü, diyot/elektrolitik yönü. MOSFET tırnaklarının baradan izole olduğunu multimetreyle doğrulayın (tırnak = drain).
2. **Enerjisiz ölçüm:** +BATT–GND, +12V, +5V, +3V3 kısa devre değil.
3. **Yalnızca besleme:** MOSFET'ler takılmadan 15 V, akım sınırı 100 mA. +12 V (TP), +5 V, +3V3. Sonra 24 V ve 48 V.
4. **MCU:** ST-Link V2 ile SWD'den LED programı. UART yankı, CAN loopback.
5. **Koruma:** ESTOP konnektörü takılı değilken EN_HW = 0 olmalı. OCP_TH'ye geçici düşük eşik vererek (ör. 12k yerine 2k) OCP_N'nin düştüğünü görün, sonra geri takın.
6. **Gate sinyalleri:** MOSFET'ler takılı değilken HO–VS ve LO'yu osiloskopla ölçün, dead-time ~520 ns.
7. **Köprü, düşük gerilim:** 12 V, 0.5 A sınır, motor bağlı değil; SW düğümünde çınlama.
8. **Akım ölçümü:** Sıfır akımda ofset 1.65 V ± 0.1 V; bilinen yükle kazanç.
9. **Motor:** 24 V, düşük akım sınırı, teker havada: hall öğrenme, sonra FOC; kademeli 48 V.

## 9. Layout özeti

1. **Güç katı (üst kenar):** Altı TO-220 dik, tırnaklar üst kenara bakar. Alüminyum L bara kartın üst kenarına (y 0–8 mm) iki M3 ile vidalanır; MOSFET'ler baraya izoleli vidalanır.
2. **+BATT:** Alt katmanda barın altından geçen bant, her yüksek taraf MOSFET'in orta bacağına (drain) arkadan ulaşır; fazlar arasındaki parmaklarla DC link kondansatörlerine iner.
3. **Faz (SW) ve SRC:** Üst katmanda her fazın SW alanı faz pabucunu içerir; SRC alanı alt taraf MOSFET'ten dik şönte iner. Kelvin ölçüm şönt pedlerinden net-tie ile alınır.
4. **GND:** İki katmanda da boş alanlara GND dökümü; 3 mm ızgarada dikiş via'ları; MCU'nun altında GND adası ve VSS pinlerinden kısa izler.
5. **Kontrol bölgesi:** MCU sağ altta (boş bölge), kristal PH0/PH1 pinlerinin hemen yanında, SWD alt kenarda, konnektörler sağ kenarda.
6. **Kurallar:** 0.2 mm yol / 0.2 mm aralık, 48 V netleri 0.6 mm, delik–delik 0.5 mm. XL7015'in kendi pin aralığı (0.34 mm) için yalnızca kılıf içinde geçerli bir DRC istisnası var (`kicad/sem-g4-driver.kicad_dru`).

## 10. Firmware

Kontrol çekirdeği (FOC, korumalar, protokol) donanımdan bağımsızdır ve rev 0.3'te değişmedi; yalnızca kart katmanı (`firmware/driver/board/board.c`) F407'ye taşındı. Ayrıntı: [FIRMWARE.md](FIRMWARE.md).

## 11. Riskler

| Risk | Önlem |
|---|---|
| Yurt içi stok değişir | TEDARIK.md'de her ana parça için yedek |
| IR2104'ün 3.3 V lojik girişi (VIH 3 V) sınırda | IRS2104S tercih edilir (VIH 2.5 V); bring-up'ta osiloskopla kontrol |
| Anahtarlama kaybı (IR2104 yavaş) | Eco-marathon yükünde küçük; gerekirse rev 0.4'te IR2110S |
| MOSFET tırnağı = drain | İzolasyon pedi + plastik burç zorunlu; montajdan sonra direnç ölçümü |
| 20 A sürekli yükte DC link ripple | Low-ESR kondansatör veya ek kondansatör |
| 2 katmanda ölçüm gürültüsü | Kelvin bağlantı, kuvvetlendiricilerde RC filtre, eş zamanlı ADC örnekleme; ilk kartta ölçülecek |

## 12. Dosya yapısı ve dosyaları yeniden üretme

```
hardware/sem-g4-driver/
├── docs/          PLAN (bu dosya), TEDARIK, DESIGN_REVIEW, TEST_REPORT, MANUFACTURING, MECHANICAL, FIRMWARE
├── bom/           BOM.csv, SEM-G4_Maliyet.xlsx
├── kicad/         KiCad 7 projesi (KiCad 8/9 ile de açılır), SEM_G4.kicad_sym (XL7015, MP1584 sembolleri)
├── fab/           Gerber, delik, CPL, montaj BOM'u
├── mech/          STEP, STL zarf, DXF
├── firmware/      sürücü (F407) ve araç kartı (F103) firmware'i, testler
├── sim/spice/     devre simülasyonları
└── tools/         design.py (devrenin tek kaynağı), gen_sch, gen_pcb, route_power, autoroute_fr, ...
```

`tools/build.sh` şemayı, BOM'u ve PDF'i; `build.sh --pcb --force --fr` kartı baştan (yerleşim → güç bakırı → Freerouting → temizlik → pahlama → GND dikişi → üretim dosyaları) üretir. Kart KiCad'de elle düzenlenmeye başlandıktan sonra `--pcb` **çalıştırılmamalı**.

## 13. Üretim durumu (rev 0.3)

Güncel durum, DRC sonucu ve testler: [DESIGN_REVIEW.md](DESIGN_REVIEW.md) ve [TEST_REPORT.md](TEST_REPORT.md).
