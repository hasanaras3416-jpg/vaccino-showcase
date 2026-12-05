# SEM-G4 rev 0.3 — Test Raporu

**Tarih:** 2026-12-05  **Revizyon:** rev 0.3 (yurt içi parçalar, STM32F407, IRFB4110 + IR2104S, 2 katman kart)
Bütün testler bu tarihte, bu revizyon üzerinde yeniden çalıştırıldı. Hiçbiri fiziksel kart üzerinde değil: kart henüz üretilmedi. Fiziksel testler için `DESIGN_REVIEW.md` Bölüm 7.

## Özet

| # | Test | Araç | Sonuç |
|---|---|---|---|
| 1 | Şema ↔ tasarım amacı (netlist doğrulama) | `tools/verify.py` (KiCad netlist) | ✅ GEÇTİ — 234 bileşen |
| 2 | PCB tasarım kuralları (DRC) | KiCad 7 DRC | ✅ 0 ihlal, 0 bağlantısız ped, 0 footprint hatası |
| 3 | Ek yerleşim ölçümleri | pcbnew betiği | ✅ GND adası tek parça; delik–delik ≥ 0.577 mm; SMD ped–kenar ≥ 1.52 mm |
| 4 | Devre simülasyonu | ngspice | ⚠️ 23 kontrolden 21'i geçti; 2'si sürekli 20 A rms yükte (DC link ripple) |
| 5 | Haberleşme protokolü | `test_proto` (C) | ✅ 612 / 612 |
| 6 | Kontrol birimleri | `test_units` (C) | ✅ 23 / 23 |
| 7 | Sanal sürüş (firmware + motor/araç modeli) | `test_sil` (C) | ✅ 16 senaryo, 41 / 41 kontrol |
| 8 | C ↔ Python protokol uyumu | `tools/test_cross.py` | ✅ GEÇTİ |
| 9 | Firmware derleme | arm-none-eabi-gcc | ✅ Sürücü (STM32F407) 19 340 B, araç kartı (STM32F103) 6 308 B |
| 10 | Yetenek (performans) simülasyonu | `capability` | ✅ Rapor üretildi (aşağıda) |

## 1. Şema doğrulaması

`verify.py` KiCad'in ürettiği netlist'i `tools/design.py` içindeki tasarım amacıyla karşılaştırır: açık devre, kısa devre, tek pinli net, beslenmeyen güç neti, eksik footprint. Sonuç: **GEÇTİ**, 234 bileşen. STM32F407'nin kullanılmayan pinleri tasarımda açıkça "bağlantısız" işaretlidir.

Not: KiCad 7 komut satırında ERC (elektriksel kural kontrolü) yok; bu yüzden netlist tabanlı doğrulama kullanıldı.

## 2. DRC

`docs/drc_report.txt`: **0 DRC ihlali, 0 bağlantısız ped, 0 footprint hatası** (KiCad 7 `kicad-cli pcb drc`, bakır dökümler doldurulmuş hâlde, 2026-12-05).

Kurallar `.kicad_pro` içinde: en az yol/aralık **0.2 mm** (sinyal yolları 0.25 mm), 48 V netlerinde 0.6 mm aralık, +12V/+5V 0.5 mm yol, delik–delik 0.5 mm, bakır–kenar 0.5 mm, silkscreen kuralları. Tek istisna XL7015'in kendi TO-252-5 pinleri: paket pin aralığı 1.14 mm olduğundan yalnızca paketin içinde 48 V netleri arasında 0.3 mm'ye izin verilir (`kicad/sem-g4-driver.kicad_dru`).

## 3. Yerleşim ölçümleri

| Ölçüm | Değer |
|---|---|
| Yol segmenti | 1 640 (üst 1 072, alt 568), toplam 5.95 m |
| Yol genişlikleri | 0.2 mm × 5, 0.25 mm × 1 281, 0.3 mm × 30, 0.4 mm × 2, 0.5 mm × 322; güç bakırı döküm |
| Via | 742 (0.6/0.3 mm × 475, 0.65/0.3 mm × 214, 0.8/0.4 mm × 53) |
| GND via'sı | 490 (327'si dikiş via'sı) |
| En küçük delik–delik boşluğu | 0.577 mm (kural 0.5 mm) |
| MCU altındaki GND adası | Tek parça; alt yüze 2 kol ile bağlı |
| SMD parça | 204 footprint, hepsi üst yüzde; en yakın SMD ped–kart kenarı 1.52 mm (C9) |
| Dizgi dosyası (CPL) | 186 parça; BOM 74 satır |

## 4. SPICE devre simülasyonu (`sim/spice/run_spice.py`)

| Devre | Kontrol | Sonuç | Değer |
|---|---|---|---|
| Akım ölçüm kuvvetlendiricisi (TLV9062, G = 6.2, 5 mΩ) | Sıfır akım ofseti | ✅ | 1.649 V (tamponlu VREF) |
| | Kazanç | ✅ | 31 mV/A |
| | Doğrusallık (±45 A) | ✅ | 0.6 mA hata |
| | Doyum başlangıcı | ✅ | 55 A (ölçüm aralığı ±50 A) |
| | Kanallar arası etkileşim | ✅ | 1 mA |
| | −3 dB bant genişliği | ✅ | 485 kHz (akım döngüsü 1 kHz) |
| Donanım aşırı akım (LM393) | Kesme eşiği | ✅ | 45.07 A |
| Acil durdurma girişi | 3.3 V girişte ESTOP_OK | ✅ | 2.72 V (74HC08 eşiği 2.31 V) |
| | 5 V girişte | ✅ | 3.40 V (F407 PB13 5 V toleranslı) |
| | 6 V aşırı girişte | ✅ | 3.42 V (BAT54S kıskacı) |
| | Kablo koparsa kesme süresi | ✅ | 1.19 ms |
| Bootstrap (IR2104, IRFB4110 15 nF gate) | %97 doluluk, VB–VS en az | ✅ | 12.96 V (tam iletim ≥ 10 V) |
| | %97 doluluk, gate tepe | ✅ | 13.23 V (sınır 20 V) |
| | %50 doluluk, VB–VS en az | ✅ | 12.14 V |
| | %50 doluluk, gate tepe | ✅ | 12.21 V |
| Faz / bara gerilim bölücüsü | %1 oturma süresi | ✅ | 22.4 µs (PWM periyodu 50 µs) |
| | ADC tam ölçeği | ✅ | 68.0 V |
| DC link, 6 A rms faz (ölçülen nominal) | Elektrolitik başına ripple | ✅ | 0.86 A rms |
| | MLCC başına ripple | ✅ | 0.16 A rms |
| | Bara dalgalanması | ✅ | 1.12 V p-p |
| DC link, 20 A rms faz (motor etiketi, sürekli) | Elektrolitik başına ripple | ❌ | 2.86 A rms (genel amaçlı 220 µF/100 V ≈ 1.2 A) |
| | MLCC başına ripple | ✅ | 0.53 A rms |
| | Bara dalgalanması | ❌ | 3.74 V p-p |

**Başarısız iki kontrolün değerlendirmesi:** Ripple faz akımıyla orantılı. Ölçtüğünüz nominal 6 A'de kondansatörler rahat sınırda. 20 A *sürekli* olursa kondansatörler ısınır ve ömürleri kısalır; kısa süreli (kalkış, yokuş) kullanımda sorun değildir. Sürekli 20 A gerekiyorsa yüksek ripple dereceli (low-ESR, 105 °C) seri seçilmeli; kondansatör sayısını artırmak da ripple'ı böler. Kesin ripple değeri seçilen Lescon serisinin datasheet'inden kontrol edilmeli.

## 5–8. Firmware testleri (`firmware/`, `make test`)

- **test_proto (612 kontrol):** COBS çerçeveleme, CRC16, mesaj paketleme/çözme, bozuk/eksik çerçeveler, sınır değerleri. 10⁻³ bit hata oranında 10 000 çerçevede hiçbir bozuk paket kabul edilmedi.
- **test_units (23 kontrol):** NTC dönüşümü, hall tablosu flash kaydı, pedal ölü bölgesi, rampa, otonom moda giriş kuralları.
- **test_sil (41 kontrol, 16 senaryo):** Gerçek sürücü ve araç kartı C kodu; motor + inverter (IR2104'ün 520 ns dead-time'ı, IRFB4110 direnci dahil) + 170 kg araç + batarya + ısıl model + ADC gürültüsü ile çalıştırıldı. Akım ölçüm modeli rev 0.3 değerlerini (5 mΩ, G = 6.2) `mc_config.h`'den alır.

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
| T16 Pulse-and-glide, 2 km | ✅ 23.6 km/s ortalama, 7.36 Wh/km, sürüş verimi %84.8, MOSFET en fazla 43.9 °C |

- **test_cross:** C'nin ürettiği TLM_FAST, TLM_SLOW, VC_STATUS çerçeveleri Python araç tarafından doğru çözülüyor; Python'un DRIVE çerçevesi C ile bayt bayt aynı.
- **Derleme:** Sürücü (STM32F407, 168 MHz, LL sürücüleri) 19 340 B kod, araç kartı (STM32F103) 6 308 B. Bağlayıcının `_read/_write is not implemented` uyarıları newlib'in kullanılmayan dosya fonksiyonlarına ait; firmware bunları çağırmıyor.

## 10. Yetenek simülasyonu (`make capability`)

Araç: 170 kg, tekerlek yarıçapı 0.254 m, aktarma 6.67, Crr 0.006, CdA 0.3 m² (varsayım; mekanik veriler gelince güncellenecek). Motor parametreleri tahmin. Faz akımı sınırı 30 A (`MC_I_MAX_DEFAULT`).

| Ölçüt | Sonuç |
|---|---|
| Tepe güç | 884 W mekanik çıkış (1048 W batarya girişi), 2600 d/dk |
| Azami hız, düz yol | 44.8 km/s (gerilim sınırlı, motor 3067 d/dk) |
| Eğim | 30 A sınırında %5 eğimde araç duruyor (tahmini sınır ~%4). Sınır `SET_PARAM` ile 40 A'e çıkarılırsa ~%6. SEM pistleri için genelde yeterli; pist profiliyle kontrol edilmeli |
| 0–30 km/s | 19.7 s (tam gaz) |
| Sabit hız tüketimi | 20 km/s: 4.98 Wh/km · 25 km/s: 5.93 Wh/km · 30 km/s: 7.11 Wh/km |
| Rejeneratif fren (30 → 10 km/s) | Kinetik enerjinin %57.0'si geri kazanıldı |
| Tork yanıtı (t90) | 67 ms (rampa açık), 2.9 ms (rampa kapalı) |

rev 0.2'ye göre fark: faz akımı sınırı 40 A'den 30 A'e indi (motor etiketi 20 A, donanım kesmesi 45 A). Tepe güç bu yüzden ~1020 W'tan ~880 W'a düştü.

## Yapılmayan testler (dürüst liste)

| Test | Neden yapılmadı / ne zaman |
|---|---|
| Fiziksel kart ölçümleri | Kart üretilmedi. `DESIGN_REVIEW.md` Bölüm 7 |
| Isıl simülasyon (FEA) | Kayıplar hesapla tahmin edildi (`PLAN.md` 3.2); ilk kartta bara ve şönt sıcaklığı ölçülmeli |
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
