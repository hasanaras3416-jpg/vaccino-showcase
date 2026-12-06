# SEM-G4 Yazılım Mimarisi, Protokol ve Sanal Testler

**Durum (2026-12-06, rev 0.3.1, FW 0.4):** Kontrol yazılımı, araç kontrolcüsü ve PC aracı yazıldı. Tüm sanal testler geçiyor. İki firmware de ARM için derleniyor. **Gerçek donanımda henüz çalıştırılmadı.** İlk enerji verme adımları için Bölüm 7'ye bakın.

## 1. Sistem mimarisi

```mermaid
flowchart LR
  PEDAL[Gaz pedalı<br/>potansiyometre / hall] -->|ADC| VC
  BRAKE[Fren anahtarı] -->|GPIO| VC
  KEY[Kontak / arm] -->|GPIO| VC
  PC[Ana bilgisayar<br/>otonom sürüş] <-->|UART 230400<br/>HOST_CMD / telemetri| VC[Araç kontrolcüsü<br/>STM32F103]
  VC <-->|UART 230400<br/>DRIVE / TLM| DRV[SEM-G4 sürücü<br/>STM32F407VGT6]
  ESTOP[Acil stop butonu<br/>veya otonom watchdog] -->|ESTOP girişi<br/>donanım kesmesi| DRV
  DRV -->|3 faz| MOT[Motor 48 V 1 kW]
  MOT -->|5 telli hall + NTC| DRV
```

Görev dağılımı:
- **Sürücü (STM32F407VGT6):** Akım kontrolü (FOC), bütün güç katı korumaları ve enerji ölçümü yapar. Gazı "tork isteği" (‰) olarak alır.
- **Araç kontrolcüsü (STM32F):** Gaz kaynağına karar verir (pedal veya ana bilgisayar), freni ve pedal arızasını uygular, telemetriyi ana bilgisayara iletir.
- **Ana bilgisayar:** Otonom modda gaz komutu gönderir, telemetriyi kaydeder.

## 2. Kablolama

| Araç kontrolcüsü (STM32F103) | Bağlantı | Karşı taraf |
|---|---|---|
| PA9 USART1_TX | → | Sürücü UART konnektörü pin 3 (UART_RX_C) |
| PA10 USART1_RX | ← | Sürücü UART konnektörü pin 2 (UART_TX_C) |
| GND | — | Sürücü UART konnektörü pin 4 |
| PA2 / PA3 USART2 | ↔ | Ana bilgisayar UART'ı veya USB-seri adaptör |
| PA0 ADC | ← | Pedal sinyali (5 V pedal için 2:3 bölücü: 10k / 20k) |
| PB12 | ← | Fren anahtarı (GND'ye kapanır = fren) |
| PB13 | ← | Kontak/arm anahtarı (GND'ye kapanır = açık) |

Sürücü tarafındaki diğer bağlantılar:
- **ESTOP konnektörü:** pin 1 +5 V, pin 2 ESTOP_IN, pin 3 GND. Pin 1 ile pin 2 arasına **normalde kapalı (NC)** acil stop butonu bağlanır. Otonom bilgisayar bu girişi 3.3–5 V'luk "her şey yolunda" sinyaliyle de sürebilir. Buton açılırsa, kablo koparsa veya bilgisayar sinyali keserse gate'ler donanımla kapanır.
- **UART:** Kısa (< 1 m), bükümlü kablo ile GND birlikte taşınmalı. Daha uzun ve gürültülü hatlarda aynı protokol CAN üzerinden de taşınabilir (kartta hazır, firmware'de yol haritasında).

## 3. UART protokolü (`firmware/common/sem_proto.h`)

**Çerçeve yapısı:** `COBS( [tip][uzunluk][veri…][CRC16-CCITT lo][hi] ) 0x00`
- 0x00 baytı yalnızca çerçeve sonunda bulunur. Bozuk bir bayt en fazla bir çerçeveyi kaybettirir, akış hemen yeniden senkronize olur.
- Bütün alanlar little-endian.

| Tip | Yön | İçerik | Sıklık |
|---|---|---|---|
| 0x01 DRIVE | araç → sürücü | seq, mod (0 kapalı / 1 tork / 2 hız / 3 duty), bayraklar (ENABLE, REGEN, REVERSE), setpoint (‰ veya rpm) | 50 Hz |
| 0x02 SET_PARAM | araç → sürücü | id, int32 değer (akım sınırları, rampa, maks. rpm, hız PI, hall öğrenme) | olaya bağlı |
| 0x03 CLEAR_FAULT | araç → sürücü | — | olaya bağlı |
| 0x81 TLM_FAST | sürücü → araç | durum, hatalar, uyarılar, Vbus, I_batarya, Iq, Iq_ref, rpm, duty | her DRIVE'a cevap |
| 0x82 TLM_SLOW | sürücü → araç | T_MOSFET, T_motor, enerji (mWh), şarj (mAh), çalışma süresi, hall sayacı, sürüm | 5 Hz |
| 0x83 PARAM_ACK | sürücü → araç | id, ok, geçerli değer | SET_PARAM'a cevap |
| 0x10 HOST_CMD | bilgisayar → araç | gaz ‰, enable, regen | ≥ 10 Hz |
| 0x11 HOST_MODE | bilgisayar → araç | 0 manuel / 1 otonom | olaya bağlı |
| 0x90 VC_STATUS | araç → bilgisayar | mod, hatalar, müdahale, gaz, pedal, fren, sürücü durumu | 20 Hz |

## 4. Güvenlik mantığı

| Durum | Davranış | Nerede | Test |
|---|---|---|---|
| Aşırı akım (yazılım, 52 A) | Bir PWM periyodunda köprü kapanır, hata kilitlenir (CLEAR_FAULT gerekir) | sürücü | T10 |
| Aşırı akım (donanım, ~60 A) | LM393 → BRK_N → 74HC00 → IR2110S SD + TIM1 BKIN, CPU'dan bağımsız | sürücü HW | SPICE (59.5 A) |
| Acil durdurma | ESTOP_OK → 74HC00 → SD_HW = NOT(BRK_N AND DRV_EN_MCU) → üç IR2110S'nin SD girişi; aynı anda TIM1 BKIN | sürücü HW | SPICE |
| UART kesilmesi | 200 ms içinde köprü kapanır. Bağlantı gelse bile pedal bırakılana kadar yeniden başlamaz | sürücü + araç | T06 (191 ms) |
| Enable anında gaz basılı | Reddedilir (kaçak çalışmaya karşı) | sürücü | T03 |
| Fren | Gaz anında 0, tork ≈ 12 ms'de sıfır | araç + sürücü | T08 |
| Pedal kablosu kopması | Hata, gaz 0 | araç | T09 |
| Ana bilgisayar susması (otonom) | 200 ms'de gaz 0 | araç | T07 |
| Emniyet sürücüsü pedala basarsa (otonom) | Kontrol manuele geçer | araç | T07 |
| Hall kablosu çıkması | 5 ms'de hata | sürücü | T11 |
| MOSFET sıcaklığı (bara NTC'si) | 85 °C'den itibaren akım düşürülür, 105 °C'de kesilir | sürücü | T12 |
| Faz akımı sınırı | 40 A tepe; I²t bütçesi ((40² − 30²) × 30 s) dolunca son %20'de 30 A'e iner, rejeneratif akım da sayılır. SET_PARAM en fazla 40 A | sürücü | T17 |
| Fan | Bara > 45 °C veya 1 s ortalama akım > 12 A → açık; < 40 °C ve akım düşük, en az 10 s sonra kapalı (PD15) | sürücü | T18 |
| Bara NTC'si kopuk (< −35 °C) | Akım 12 A ile sınırlanır, fan sürekli açık, uyarı | sürücü | T18 |
| Düşük batarya | 38 V'tan itibaren akım düşürülür, 32 V'ta kesilir | sürücü | T13 |
| Stall (tekerlek kilitli) | Yüksek akım, 3 s dönmeme → hata | sürücü | T14 |

## 5. Sanal testler

Bütün testler `firmware/` klasöründe `make test` ile çalışır. SPICE testleri `sim/spice/run_spice.py` ile çalışır.

### 5.1 Protokol ve birim testleri
- **test_proto, 612/612:** CRC test vektörü, 0–300 bayt COBS gidiş-dönüş, her tek-bit hatasının reddi, 10⁻³ bit hata oranında 10 000 çerçeve. Hiçbir bozuk paket kabul edilmedi.
- **test_units, 23/23:** NTC dönüşümü (−20…120 °C, ±0.05 °C), hall tablosu flash kaydı (CRC, silinmiş flash, bozuk kayıt), pedal ölü bölgesi, rampa ve otonom moda giriş kuralları.
- **test_cross:** Python PC aracı ile C firmware'in ürettiği çerçeveler bayt bayt aynı.

### 5.2 Yazılım-döngüde (SIL) testler, 49/49
Gerçek firmware kodu (sürücü `mc.c` + araç `vc.c` + protokol) değiştirilmeden şu modele karşı çalıştırıldı:
- 3 fazlı PMSM, dead-time'lı invertör, şönt/ADC gürültüsü ve kuantalaması;
- 170 kg araç (yuvarlanma + aerodinamik + dişli), batarya iç direnci, MOSFET ısıl modeli;
- 230400 baud UART bayt akışı.

| Test | Sonuç |
|---|---|
| T01 Akım ofseti kalibrasyonu | 3 kanal < 2 mV hata |
| T02 Hall tablosunu otomatik öğrenme (sensör ofseti bilinmiyor) | En kötü hata 2.6° |
| T03 Gaz basılıyken enable | Reddedildi, motor dönmedi |
| T04 Pedalla hızlanma | Iq takip hatası 0.27 A rms, akım ve batarya sınırları içinde |
| T05 Akım döngüsü adım cevabı | %10–90 yükselme 0.5 ms, aşma yok |
| T06 UART kopması | Köprü 191 ms'de kapandı, pedal bırakılana kadar yeniden başlamadı |
| T07 Otonom mod | Gaz takibi, bilgisayar susunca 0, pedal müdahalesiyle manuele geçiş |
| T08–T09 Fren / pedal kopması | Gaz 0, tork hızla sıfır |
| T10 Kısa devre | Bir PWM periyodunda kesme, kilitli hata, CLEAR_FAULT ile çıkış |
| T11–T14 Hall, sıcaklık, düşük gerilim, stall | Hepsi doğru tepki |
| T15 Gürültülü UART (BER 10⁻⁴) | Hatasız sürüş |
| T16 2 km "pulse & glide" (20↔30 km/h) | 7.2 Wh/km, sürüş verimi %82.9, sürücünün enerji sayacı ±%1.3 |
| T17 I²t artırma (dinamometre, 300 d/dk) | 40 A, 24.8 s'de geri çekilme, 50 s'de 30.4 A, 60 s dinlenince 40 A geri |
| T18 Fan termostatı + kopuk bara NTC'si | 35 °C kapalı, 50 °C açık, 42 °C açık kalır, 38 °C'de 10 s sonra kapanır; NTC kopuk → Iq 11.9 A, fan açık |

![Sürüş çevrimi](../firmware/docs/drive_cycle.svg)

**Testlerin yakaladığı ve düzeltilen hatalar:**
1. Tork azaltma rampası çok yavaştı: frenden 65 ms sonra hâlâ 16 A vardı. Şimdi azalma 10 kat daha hızlı.
2. Köprü kapalıyken telemetrideki Iq değeri son ölçümde donup kalıyordu.
3. Hall tablosunun flash kaydı 8 baytın katı değildi (52 B). Yazma döngüsü struct'ın dışına okuyacaktı. Kayıt 56 B'a çıkarıldı ve derleme anı kontrolü eklendi.

### 5.3 Devre seviyesi (SPICE / ngspice), 42/42
Sonuç tablosu: [`../sim/spice/results.md`](../sim/spice/results.md)

**rev 0.3.1 ölçüm zinciri:** 5 mΩ şönt × 4.7 kazanç = 23.5 mV/A, ofset ~1.65 V, ölçüm aralığı ±66 A (doyum 70 A), bant genişliği 579 kHz. VREF TLV9062'nin bir katıyla tamponlanıyor. LM393 aşırı akım eşiği 59.5 A, bootstrap gerilimi %97 dolulukta 12.94 V.

**PWM:** IR2110S'nin dahili dead-time'ı yok. TIM1 tamamlayıcı çıkışlar: CHx → HIN, CHxN (PE8/PE10/PE12) → LIN, BDTR dead-time 400 ns (DTG = 67 @ 168 MHz; `board.c`'de `_Static_assert`). Reset'te ve MOE = 0 iken altı çıkış da düşük (idle low), HIN/LIN'de 10k pull-down var.

**DC link ve anahtarlama:** DC link ölçütü ısıl (kondansatör çekirdek ısınması ≤ 20 K, fanlı); 4× 470 µF ile 30 A sürekli sınırda 11.3 K. Yarım köprü modelinde faz başına anahtarlama kaybı 20 A'de 2.48 W, Vds tepe 72.9 V (snubber takılı), Vth 2.0 V köşesinde kısmi kısa devre yok. Ayrıntı: [REV031_ANALIZ.md](REV031_ANALIZ.md).

**Bilinen tasarım sınırı:** Alçak taraf şöntler, yüksek taraf iletimdeyken oluşan bir faz–GND kısa devresini göremez. Bunu yazılım koruması bir sonraki örnekte (≤ 50 µs) yakalar. Donanım komparatörü şoot-through ve faz–+BATT kısa devrelerini yakalar. Tamamen kapatmak için ileride DC bara şöntü eklenebilir.

## 6. Derleme

```bash
cd hardware/sem-g4-driver/firmware
./ext/fetch.sh            # ST CMSIS + LL sürücüleri (BSD-3), ARM CMSIS (Apache-2.0), bir kez
make test                 # bütün testler (gcc)
make driver               # build/sem_g4_driver.bin    (STM32F407, ~19.9 KB flash)
make vehicle              # build/sem_vehicle_f103.bin (STM32F103, ~6.3 KB flash)
python3 ../sim/spice/run_spice.py   # SPICE testleri (ngspice)
```

Yükleme yöntemleri:
- **Sürücü:** ST-Link V2 ile kartın alt kenarındaki **1×5 2.54 mm SWD header**'dan (1 +3V3, 2 SWDIO, 3 SWCLK, 4 GND, 5 NRST; dişi-dişi jumper kablo yeterli). Komut: `st-flash write build/sem_g4_driver.bin 0x08000000` veya STM32CubeProgrammer. Kartta USB yok; yükleme SWD ile yapılır.
- **Araç kartı:** ST-Link.

## 7. İlk çalıştırma (donanım geldiğinde)

1. `PLAN.md` Bölüm 8'deki besleme rayı kontrollerini yapın.
2. Sürücüyü yükleyin. Kırmızı LED sönük, yeşil LED yanıp sönüyorsa ofset kalibrasyonu geçmiş demektir.
3. `python3 tools/sem_host.py monitor PORT --direct` ile telemetriyi görün. Durum IDLE olmalı ve Vbus doğru okunmalı.
4. **Motor parametrelerini ölçün** ve `mc_config.h`'ye girin. Şu anki değerler tahmin:
   - Faz-faz direnci: LCR metre veya 4 telli ölçüm, ÷2.
   - Endüktans.
   - Kutup çifti sayısı: Motor elle bir tur çevrilir, hall geçişleri sayılır ÷ 6.
   - Akı (flux linkage): Motor sabit devirde döndürülür, faz-faz EMK tepe değeri ölçülür.
5. **Tekerlekler havadayken** `sem_host.py learn-halls PORT` çalıştırın. Hall tablosu öğrenilir ve flash'a kaydedilir.
6. Akım sınırını düşük tutarak başlayın: `param PORT MAX_PHASE_CURRENT_mA 10000`. Ardından `auto PORT --direct --throttle 100`.
7. Araç kontrolcüsünü bağlayın, pedal kalibrasyonunu kontrol edin (`vc.c` → `pedal_v_min` / `pedal_v_max`).

## 8. Yol haritası (yazılım)

- [ ] Motor parametre tanıma rutini (R, L, akı) firmware'e eklenmesi
- [ ] CAN (bxCAN1, PB8/PB9) üzerinden aynı protokol: uzun ve gürültülü hatlar için
- [ ] Parametrelerin flash'a kaydı (şu an yalnızca hall tablosu)
- [ ] Sensörsüz gözlemci: hall arızasında acil sürüş, yüksek hızda daha düzgün açı
- [ ] Verim optimizasyonu: PWM frekansı ve dead-time telafisi, gerçek araçta Wh/km ölçümüyle
- [ ] Hızlı döngü süresinin gerçek kartta ölçülmesi (F407'de CORDIC yok; `sinf`/`cosf` FPU ile 50 µs bütçenin rahatça içinde olduğu tahmin ediliyor). Gerekirse tablo tabanlı sin/cos
- [ ] Bootloader ve sahada güncelleme
