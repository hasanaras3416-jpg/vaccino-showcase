# SEM-G4 rev 0.3.1 — Test Raporu

**Tarih:** 2026-12-06  **Revizyon:** rev 0.3.1 (STM32F407, IRFB4110 + IR2110S, 4× 470 µF, snubber, fan, 2 katman 2 oz kart)
Bütün testler bu tarihte, bu revizyon üzerinde yeniden çalıştırıldı. Hiçbiri fiziksel kart üzerinde değil: kart henüz üretilmedi. Fiziksel testler için `DESIGN_REVIEW.md` Bölüm 7 ve `REV031_ANALIZ.md` Bölüm 6. rev 0.3'e göre neyin neden değiştiği: [REV031_ANALIZ.md](REV031_ANALIZ.md).

## Özet

| # | Test | Araç | Sonuç |
|---|---|---|---|
| 1 | Şema ↔ tasarım amacı (netlist doğrulama) | `tools/verify.py` (KiCad netlist) | ✅ GEÇTİ — 269 bileşen |
| 2 | PCB tasarım kuralları (DRC) | KiCad 7 DRC | ✅ 0 hata, 0 bağlantısız ped, 0 footprint hatası; 6 kozmetik silk uyarısı |
| 3 | Ek yerleşim ölçümleri | pcbnew betiği | ✅ GND dökümü tek grup (`stitch_gnd.py` + `gnd_tie.py`); Kelvin döngü alanı 29–31 mm² |
| 3b | Bağımsız DRC/DFM denetimi | ayrı inceleme ajanı, kendi geometri kontrolü | Bkz. `REV031_ANALIZ.md` §10 |
| 4 | Devre simülasyonu | ngspice | ✅ 42 / 42 (yeni: DC link ısıl ölçütü, yarım köprü anahtarlama) |
| 5 | Haberleşme protokolü | `test_proto` (C) | ✅ 612 / 612 |
| 6 | Kontrol birimleri | `test_units` (C) | ✅ 23 / 23 |
| 7 | Sanal sürüş (firmware + motor/araç modeli) | `test_sil` (C) | ✅ 18 senaryo, 49 / 49 kontrol |
| 8 | C ↔ Python protokol uyumu | `tools/test_cross.py` | ✅ GEÇTİ |
| 9 | Firmware derleme | arm-none-eabi-gcc | ✅ Sürücü (STM32F407) 19 896 B, araç kartı (STM32F103) 6 308 B |
| 10 | Yetenek (performans) simülasyonu | `capability` | ✅ Rapor üretildi (aşağıda) |

## 1. Şema doğrulaması

`verify.py` KiCad'in ürettiği netlist'i `tools/design.py` içindeki tasarım amacıyla karşılaştırır: açık devre, kısa devre, tek pinli net, beslenmeyen güç neti, eksik footprint. Sonuç: **GEÇTİ**, 269 bileşen. STM32F407'nin kullanılmayan pinleri tasarımda açıkça "bağlantısız" işaretlidir.

Not: KiCad 7 komut satırında ERC (elektriksel kural kontrolü) yok; bu yüzden netlist tabanlı doğrulama kullanıldı.

## 2. DRC

`docs/drc_report.txt`: **0 DRC hatası, 0 bağlantısız ped, 0 footprint hatası** (KiCad 7 DRC motoru, `pcbnew.WriteDRCReport`; kicad-cli 7'de `pcb drc` komutu yok. Bakır dökümler doldurulmuş hâlde, 2026-12-07, dış inceleme ve bağımsız denetim düzeltmeleri sonrası). **6 uyarı** (`silk_overlap`): 16 mm kondansatörlerin "+" işareti bootstrap diyotlarının silk çerçevesine değiyor. Yalnızca baskı; üretime ve elektriğe etkisi yok.

Kurallar `.kicad_pro` içinde: en az yol/aralık **0.2 mm** (sinyal yolları 0.25 mm), 48 V netlerinde (HV sınıfı, 20 net) 0.6 mm aralık, +12V/+5V 0.5 mm yol, delik–delik 0.5 mm, bakır–kenar 0.5 mm, montaj deliklerinin çevresinde 4 mm bakırsız bölge, silkscreen kuralları. `kicad/sem-g4-driver.kicad_dru` içindeki açık istisnalar: XL7015'in kendi TO-252-5 pinleri (0.3 mm); aynı fazın yüzen kapı alanı (HB/HO/G/GOFF/SW, aralarında en çok ~12 V) 0.2 mm; +12V ile HB_x arası 0.5 mm (IPC-2221B A6, 51–100 V). Gerekçeler `REV031_ANALIZ.md` §10'da. Kart 2 oz bakırla sipariş edilecek; üreticinin 2 oz için en ince yol/aralık değeri sipariş öncesi teyit edilmeli.

Yönlendirme sonrası elle düzeltmeler (listesi `REV031_ANALIZ.md` §10.4): HALL1 via sıçraması, HALL2_IN köşesi, SHA_P/SHB_P çıkışı, D5/D8/D11 çevresindeki +12V yolları ve via'ları, BUCK12_SW köşegeni, bir GND via'sının 0.06 mm kaydırılması. Montaj deliği yasak bölgeleri ve HV desenleri artık betiklerde. **`tools/build.sh --pcb --force` yeniden yönlendirir ve elle yapılan düzeltmeleri siler**; yalnız `--fab` güvenlidir.

## 3. Yerleşim ölçümleri

| Ölçüm | Değer |
|---|---|
| Yol segmenti | 2 259 (üst 1 579, alt 680), toplam 6.98 m |
| Yol genişlikleri | 0.2 mm × 6, 0.25 mm × 1 852, 0.3 mm × 30, 0.38 mm × 1, 0.4 mm × 3, 0.5 mm × 359, 0.6 mm × 9; güç bakırı döküm |
| Via | 719 (0.6/0.3 mm × 422, 0.65/0.3 mm × 251, 0.8/0.4 mm × 46) |
| GND via'sı | 428 (montaj deliği bölgelerindeki 7 via kaldırıldı) |
| MCU altındaki GND adası | Ana döküme bağlı (köprü via'sı) |
| Bileşen | 269 footprint (11 yeni hata ayıklama test noktası pedi dahil), SMD'lerin hepsi üst yüzde |
| Şönt Kelvin döngü alanı (SHA/SHB/SHC) | 31 / 29 / 30 mm² (önce 410 / 325 / 549 mm²) |
| Pedsiz GND döküm parçası | 24 (önce 37); 10 mm²'den küçük olanlar yalnız işlevli via'ların çevresindeki halka |
| Dizgi dosyası (CPL) | 213 parça; BOM 80 satır |

## 4. SPICE devre simülasyonu (`sim/spice/run_spice.py`)

| Sonuç | Kontrol | Değer | Birim | Not |
|---|---|---|---|---|
| ✅ | Sıfır akım çıkışı (ofset) | 1.649 | V | tamponlu 10k/10k bölücü |
| ✅ | Kazanç | 23.5 | mV/A | hedef 23.5 mV/A (G=4.7, 5 mΩ) |
| ✅ | Doğrusallık hatası (±60 A) | 0.0005107 | A |  |
| ✅ | Doyum başlangıcı | 70 | A | ölçüm aralığı ±66 A (40 A tepe + yazılım OC 52 A) |
| ✅ | Kanallar arası etkileşim (A=60 A, B=C=0) | 0.002128 | A | PWM tepesinde ΣI=0 olduğundan pratikte ~0 |
| ✅ | -3 dB bant genişliği | 579.4 | kHz | akım döngüsü 1 kHz |
| ✅ | LM393 aşırı akım eşiği | 59.46 | A | OCP_TH 3.05 V; kuvvetlendirici çıkışı bu değeri aşınca sürücüler kesilir |
| ✅ | ESTOP_OK @ 3.3 V giriş | 2.721 | V | 74HC00 VIH = 0.7 x 3.3 = 2.31 V |
| ✅ | ESTOP_OK @ 5.0 V giriş | 3.398 | V | F407 PB13 5 V toleranslı |
| ✅ | ESTOP_OK @ 6.0 V giriş (aşırı) | 3.417 | V | BAT54S kıskacı |
| ✅ | Kablo kopunca ESTOP_OK < 0.8 V süresi | 1.192 | ms | + TIM1 BKIN filtresi |
| ✅ | Bootstrap min (VB-VS), %97 duty | 12.94 | V | IRFB4110 tam iletim için ≥ 10 V |
| ✅ | Gate-source tepe, %97 duty | 13.24 | V | IRFB4110 Vgs max 20 V |
| ✅ | Bootstrap min (VB-VS), %50 duty | 12.15 | V | IRFB4110 tam iletim için ≥ 10 V |
| ✅ | Gate-source tepe, %50 duty | 12.22 | V | IRFB4110 Vgs max 20 V |
| ✅ | Faz bölücü %1 oturma süresi | 22.36 | µs | 1 PWM periyodu = 50 µs |
| ✅ | ADC tam ölçeği | 68.01 | V | 13S tam dolu 54.6 V + pay |
| ✅ | Elektrolitik başına ripple (ölçülen nominal, 6 A rms) | 0.8685 | A rms | bilgi; fansız çekirdek ısınması ≈ 2 K |
| ✅ | Elektrolitik çekirdek ısınması, fanlı (ölçülen nominal, 6 A rms) | 0.9051 | K | kısa süreli / bilgi; ESR 0.10 Ω, Rth 12 K/W (VERIFY: tezgâh) |
| ✅ | MLCC başına ripple (ölçülen nominal, 6 A rms) | 0.1696 | A rms |  |
| ✅ | Bara dalgalanması, 1 µs süzülmüş (ölçülen nominal, 6 A rms) | 0.2187 | V p-p |  |
| ✅ | Elektrolitik başına ripple (motor etiketi, 20 A rms) | 2.893 | A rms | bilgi; fansız çekirdek ısınması ≈ 28 K |
| ✅ | Elektrolitik çekirdek ısınması, fanlı (motor etiketi, 20 A rms) | 10.04 | K | ölçüt ≤ 20 K; ESR 0.10 Ω, Rth 12 K/W (VERIFY: tezgâh) |
| ✅ | MLCC başına ripple (motor etiketi, 20 A rms) | 0.5651 | A rms |  |
| ✅ | Bara dalgalanması, 1 µs süzülmüş (motor etiketi, 20 A rms) | 0.7289 | V p-p |  |
| ✅ | Elektrolitik başına ripple (sürekli sınır 30 A tepe) | 3.069 | A rms | bilgi; fansız çekirdek ısınması ≈ 31 K |
| ✅ | Elektrolitik çekirdek ısınması, fanlı (sürekli sınır 30 A tepe) | 11.3 | K | ölçüt ≤ 20 K; ESR 0.10 Ω, Rth 12 K/W (VERIFY: tezgâh) |
| ✅ | MLCC başına ripple (sürekli sınır 30 A tepe) | 0.5995 | A rms |  |
| ✅ | Bara dalgalanması, 1 µs süzülmüş (sürekli sınır 30 A tepe) | 0.7732 | V p-p |  |
| ✅ | Elektrolitik başına ripple (artırma 40 A tepe, ≤30 s) | 4.092 | A rms | bilgi; fansız çekirdek ısınması ≈ 55 K |
| ✅ | Elektrolitik çekirdek ısınması, fanlı (artırma 40 A tepe, ≤30 s) | 20.09 | K | kısa süreli / bilgi; ESR 0.10 Ω, Rth 12 K/W (VERIFY: tezgâh) |
| ✅ | MLCC başına ripple (artırma 40 A tepe, ≤30 s) | 0.7993 | A rms |  |
| ✅ | Bara dalgalanması, 1 µs süzülmüş (artırma 40 A tepe, ≤30 s) | 1.031 | V p-p |  |
| ✅ | Anahtarlama kaybı, faz başına (20 A, 48 V) | 2.482 | W | iki FET, açma+kapama+ölü zaman; IR2104S ile ≈ 3.4-4.0 W idi |
| ✅ | Alt FET Vds tepe (42 A, 54.6 V) | 61.25 | V | IRFB4110 100 V; %80 düşürme sınırı 80 V |
| ✅ | Üst FET Vds tepe (42 A, 54.6 V) | 72.92 | V | kapanış aşımı |
| ✅ | Miller gerilimi, kapalı alt FET (42 A) | 1.027 | V | IRFB4110 Vgs(th) min 2.0 V |
| ✅ | Alt FET enerjisi üst FET açılışında, Vth 2.0 V köşesi (42 A) | 0 | µJ | kısmi kısa devre (shoot-through) ölçüsü |
| ✅ | Miller gerilimi, Vth 2.0 V köşesi | 0 | V |  |
| ✅ | Vds tepe snubbersız (bilgi) | 94.85 | V | takılı snubber ile 72.9 V |
| ✅ | Snubber direnci kaybı (2.2 nF, 54.6 V, 20 kHz) | 0.1312 | W | C·V²·f; 1206 0.25 W, %66 düşürme |
| ✅ | Karşılaştırma: IR2104S ile aynı köşe (rev 0.3, bilgi) | 32.51 | µJ | rev 0.3.1 değişikliğinin gerekçesi |

**DC link ölçütü:** rev 0.3'te ripple akımı "genel amaçlı kondansatörün datasheet değeri" ile karşılaştırılıyordu; markası belli olmayan bir parça için bu değer güvenilir değil. rev 0.3.1'de ölçüt ısıl: çekirdek ısınması ΔT = I²·ESR·Rth ≤ 20 K (ESR 0.10 Ω varsayım, Rth 12 K/W fanlı / 33 K/W doğal). Fansız sürekli 20 A uygun değildir. Bara dalgalanması ideal anahtarların ESL tepelerini dışlamak için 1 µs RC ile süzülerek ölçülür.

**Anahtarlama modeli:** IRFB4110 VDMOS (datasheet kapı yüküne kalibre), sürücü en kötü durum 2.0 A / 6 Ω, kart parazitikleri tahmini (bara 12 nH, drain 4.5 nH, source 7.5 nH, gate 8 nH). Gerçek değerler ilk kartta osiloskopla doğrulanmalı.

## 5–8. Firmware testleri (`firmware/`, `make test`)

- **test_proto (612 kontrol):** COBS çerçeveleme, CRC16, mesaj paketleme/çözme, bozuk/eksik çerçeveler, sınır değerleri. 10⁻³ bit hata oranında 10 000 çerçevede hiçbir bozuk paket kabul edilmedi.
- **test_units (23 kontrol):** NTC dönüşümü, hall tablosu flash kaydı, pedal ölü bölgesi, rampa, otonom moda giriş kuralları.
- **test_sil (49 kontrol, 18 senaryo):** Gerçek sürücü ve araç kartı C kodu; motor + inverter (TIM1'in 400 ns dead-time'ı, IR2110S anahtarlama süresi, IRFB4110 direnci dahil) + 170 kg araç + batarya + ısıl model + ADC gürültüsü ile çalıştırıldı. Akım ölçüm modeli rev 0.3.1 değerlerini (5 mΩ, G = 4.7) `mc_config.h`'den alır.

| Senaryo | Sonuç |
|---|---|
| T01 Akım ölçüm ofset kalibrasyonu | ✅ |
| T02 Hall tablosunu otomatik öğrenme | ✅ en kötü hata 2.6° |
| T03 Gaz basılıyken enable reddi (kaçak çalışma önleme) | ✅ |
| T04 Pedalla hızlanma, akım sınırları | ✅ Iq takip hatası 0.12 A rms, tepe faz 17.4 A |
| T05 Akım döngüsü basamak yanıtı (15 A) | ✅ yükselme ~0.45 ms, aşma yok |
| T06 Sürüşte UART kopması → köprü 191 ms'de kapanır (sınır 200 ms) | ✅ |
| T07 Otonom mod: bilgisayar gazı, bilgisayar susması, sürücü pedalının öncelik alması | ✅ |
| T08 Fren anahtarı gazı sıfırlar | ✅ |
| T09 Pedal kablosu kopması → hata, sıfır gaz | ✅ |
| T10 Faz kısa devresi → bir PWM periyodunda kesme, kilitli hata | ✅ |
| T11 Sürüşte hall konnektörü çıkması → hall hatası | ✅ |
| T12 MOSFET aşırı sıcaklık: önce akım düşürme (95 °C'de 11.8 A), sonra kesme | ✅ |
| T13 Batarya gerilim düşmesi: akım düşürme, sonra düşük gerilim kesmesi | ✅ |
| T14 Kilitli teker (sıkışmış fren) → 3 s sonra hata | ✅ |
| T15 Gürültülü UART (10⁻⁴ bit hata oranı) ile sürüş | ✅ |
| T17 I²t artırma: 40 A tepe, 24.8 s'de geri çekilme, 50 s'de 30.4 A, 60 s dinlenince geri gelir | ✅ |
| T18 Fan termostatı (45/40 °C, 10 s) ve bara NTC'si kopuk → 12 A sınır, fan açık | ✅ |
| T16 Pulse-and-glide, 2 km | ✅ 23.6 km/s ortalama, 7.36 Wh/km, sürüş verimi %84.8, MOSFET en fazla 43.9 °C |

- **test_cross:** C'nin ürettiği TLM_FAST, TLM_SLOW, VC_STATUS çerçeveleri Python araç tarafından doğru çözülüyor; Python'un DRIVE çerçevesi C ile bayt bayt aynı.
- **Derleme:** Sürücü (STM32F407, 168 MHz, LL sürücüleri) 19 896 B kod, araç kartı (STM32F103) 6 308 B. Bağlayıcının `_read/_write is not implemented` uyarıları newlib'in kullanılmayan dosya fonksiyonlarına ait; firmware bunları çağırmıyor.

## 10. Yetenek simülasyonu (`make capability`)

Araç: 170 kg, tekerlek yarıçapı 0.254 m, aktarma 6.67, Crr 0.006, CdA 0.3 m² (varsayım; mekanik veriler gelince güncellenecek). Motor parametreleri tahmin. Faz akımı sınırı 40 A tepe, I²t ile 30 A sürekli (`mc_config.h`).

| Ölçüt | Sonuç |
|---|---|
| Azami hız, düz yol | 45.0 km/s (gerilim sınırlı, motor 3139 d/dk) |
| 0–10 / 0–20 / 0–30 km/s (tam gaz) | 4.6 / 9.2 / 14.1 s (rev 0.3: 0–30 km/s 19.7 s) |
| Sabit hız tüketimi | 20 km/s: 4.92 Wh/km · 25 km/s: 5.87 Wh/km · 30 km/s: 7.05 Wh/km |
| Rejeneratif fren (30 → 10 km/s) | Kinetik enerjinin %58.0'i geri kazanıldı |
| Tork yanıtı (t90) | 90 ms (rampa açık), 4.2 ms (rampa kapalı) |

**Eğim (duruştan tam gaz):**

| Eğim | 20 s sonra | 150 s sonra | Sınırlayan |
|---|---|---|---|
| %0 | 39.0 km/s | 45.0 km/s | gerilim |
| %3 | 21.4 km/s | 38.3 km/s | gerilim |
| %4 | 14.3 km/s | 21.3 km/s | 30 A sürekli sınır |
| %5 | 7.0 km/s (40 A) | tutamıyor | artırma bitince motor torku yetmiyor |
| %6 | tutamıyor | — | 40 A da yetmiyor |

%5 eğim ~34 A sürekli q-akımı ister; bu motor etiket akımının 1.7 katı, yani motorun sınırı. Açıklama `REV031_ANALIZ.md` §3.

## Yapılmayan testler (dürüst liste)

| Test | Neden yapılmadı / ne zaman |
|---|---|
| Fiziksel kart ölçümleri | Kart üretilmedi. `DESIGN_REVIEW.md` Bölüm 7 |
| Isıl simülasyon (FEA) | Kayıplar hesapla tahmin edildi (`PLAN.md` 3.2, `REV031_ANALIZ.md` §4); ilk kartta bara, şönt ve kondansatör sıcaklığı 10/15/20 A'de fanlı ve fansız ölçülmeli |
| EMC / yayılım | Laboratuvar ölçümü gerektirir |
| Sinyal bütünlüğü simülasyonu | Yüksek hızlı hat yok; gerekmedi |
| 3B çakışma kontrolü (bileşen modelleri ile) | Yapılmadı; bunun yerine `mech/SEM-G4_envelope.stl` zarf modeli üretildi |
| Parça stokları | direnc.net sayfalarına bakıldı (`TEDARIK.md`); sipariş günü yeniden kontrol edilmeli |

## Testleri yeniden çalıştırma

```bash
cd hardware/sem-g4-driver/tools && ./build.sh            # şema + doğrulama + BOM
./build.sh --fab                                         # DRC + üretim dosyaları
cd ../sim/spice && python3 run_spice.py                  # SPICE
cd ../../firmware && bash ext/fetch.sh && make test driver vehicle capability
```
