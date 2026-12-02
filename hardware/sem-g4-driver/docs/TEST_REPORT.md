# SEM-G4 rev 0.2 — Test Raporu

**Tarih:** 2026-12-02  **Revizyon:** rev 0.2 (USB kaldırılmış, köşeleri pahlanmış, şönt dönüşü güçlendirilmiş kart)
Bütün testler bu tarihte, bu revizyon üzerinde yeniden çalıştırıldı. Hiçbiri fiziksel kart üzerinde değil: kart henüz üretilmedi. Fiziksel testler için `DESIGN_REVIEW.md` Bölüm 7.

## Özet

| # | Test | Araç | Sonuç |
|---|---|---|---|
| 1 | Şema ↔ tasarım amacı (netlist doğrulama) | `tools/verify.py` (KiCad netlist) | ✅ GEÇTİ — 228 bileşen, 125 net |
| 2 | PCB tasarım kuralları (DRC) | KiCad 7 DRC | ✅ 0 ihlal, 0 eksik bağlantı, 0 footprint hatası |
| 3 | Ek yerleşim ölçümleri | pcbnew betiği | ✅ GND düzlemi tek parça, iç katmanda sinyal yok, delik aralığı ≥ 0.502 mm, görünür keskin köşe yok |
| 4 | Devre simülasyonu | ngspice 42 | ⚠️ 22 kontrolden 20'si geçti; 2'si bu motor için gerekmeyen 30 A rms sürekli yükte |
| 5 | Haberleşme protokolü | `test_proto` (C) | ✅ 612 / 612 |
| 6 | Kontrol birimleri | `test_units` (C) | ✅ 23 / 23 |
| 7 | Sanal sürüş (firmware + motor/araç modeli) | `test_sil` (C) | ✅ 16 senaryo, 41 / 41 kontrol |
| 8 | C ↔ Python protokol uyumu | `tools/test_cross.py` | ✅ GEÇTİ |
| 9 | Firmware derleme | arm-none-eabi-gcc 13.2 | ✅ Sürücü 19.7 KB, araç kartı 6.3 KB |
| 10 | Yetenek (performans) simülasyonu | `capability` | ✅ Rapor üretildi (aşağıda) |

## 1. Şema doğrulaması

`verify.py` KiCad'in ürettiği netlist'i `tools/design.py` içindeki tasarım amacıyla karşılaştırır: açık devre, kısa devre, tek pinli net, beslenmeyen güç neti, eksik footprint. Sonuç: **GEÇTİ**, 228 bileşen, KiCad 125 net / tasarım 113 net (fark: KiCad'in bağlantısız pinler için açtığı tekil netler).

Not: KiCad 7 komut satırında ERC (elektriksel kural kontrolü) yok; bu yüzden netlist tabanlı doğrulama kullanıldı.

## 2. DRC

`docs/drc_report.txt`: **0 DRC violations, 0 unconnected pads, 0 footprint errors.** Kurallar `.kicad_pro` içinde: en az yol/aralık 0.15 mm, 48 V netlerinde 0.6 mm, delik–delik 0.5 mm, bakır–kenar 0.5 mm, silkscreen kuralları.

## 3. Yerleşim ölçümleri

| Ölçüm | Değer |
|---|---|
| Yol parçası | 1575 (üst 1058, alt 517), toplam 4.8 m |
| Via | 405: 0.6/0.3 mm ×147, 0.65/0.3 mm ×164, 0.8/0.4 mm ×94 |
| İç katmanda sinyal | Yok |
| In1.Cu GND düzlemi | Tek parça |
| Şönt GND dönüş via'sı (faz A/B/C) | 7 / 5 / 7 |
| En küçük delik–delik aralığı | 0.502 mm |
| Görünür keskin köşe | Yok (ayrıntı: `DESIGN_REVIEW.md` 3.1) |
| Faz bakırı en dar kesit | 2.8 mm × 1.6 mm, üst + alt (≈ 0.14 mΩ) |
| En yakın SMD ped – kart kenarı | 2.52 mm |

## 4. SPICE devre simülasyonu (`sim/spice/run_spice.py`)

| Devre | Kontrol | Sonuç | Değer |
|---|---|---|---|
| Akım ölçüm kuvvetlendiricisi | Kazanç | ✅ | 20 mV/A (G=20, 1 mΩ) |
| | Doğrusallık (±75 A) | ✅ | 0.8 mA hata |
| | Doyum | ✅ | ölçüm aralığının dışında |
| | Kanallar arası etkileşim | ✅ | 0.12 A |
| | −3 dB bant genişliği | ✅ | 437 kHz (akım döngüsü 1 kHz) |
| Acil durdurma girişi | 3.3 V girişte ESTOP_OK | ✅ | 2.72 V (eşik 2.0 V) |
| | 5 V girişte | ✅ | 3.40 V (MCU sınırı 3.6 V) |
| | 6 V aşırı girişte | ✅ | 3.42 V (BAT54S kıskacı) |
| | Kablo koparsa kesme süresi | ✅ | 1.19 ms |
| Bootstrap | %97 doluluk, HB–HS en az | ✅ | 12.67 V (UVLO 6.7 V) |
| | %97 doluluk, gate tepe | ✅ | 12.97 V (sınır 20 V) |
| | %50 doluluk, HB–HS en az | ✅ | 11.86 V |
| | %50 doluluk, gate tepe | ✅ | 11.93 V |
| Faz / bara gerilim bölücüsü | %1 oturma süresi | ✅ | 22.4 µs (PWM periyodu 50 µs) |
| | ADC tam ölçeği | ✅ | 68.0 V |
| DC link, 10 A rms faz | Elektrolitik başına ripple | ✅ | 1.51 A rms |
| | MLCC başına ripple | ✅ | 0.17 A rms |
| | Bara dalgalanması | ✅ | 1.11 V p-p |
| DC link, 30 A rms faz | Elektrolitik başına ripple | ❌ | 4.53 A rms (sınır ~1.5–2 A) |
| | MLCC başına ripple | ✅ | 0.50 A rms |
| | Bara dalgalanması | ❌ | 3.32 V p-p |

**Başarısız iki kontrolün değerlendirmesi:** 30 A rms *sürekli* faz akımı tasarımın üst sınır senaryosu. Motorunuz 20 A değerinde ve ölçtüğünüz nominal ~6 A. Ripple faz akımıyla orantılı (0.151 A/A): 6 A'de kondansatör başına ~0.9 A, 20 A'de ~3 A (yalnızca kısa süreli). Sürekli 15 A rms üstü gerekirse polimer-hibrit kondansatöre geçilmeli.

## 5–8. Firmware testleri (`firmware/`, `make test`)

- **test_proto (612 kontrol):** COBS çerçeveleme, CRC16, mesaj paketleme/çözme, bozuk/eksik çerçeveler, sınır değerleri.
- **test_units (23 kontrol):** Clarke/Park dönüşümleri, SVPWM, PI denetleyici (anti-windup), NTC tablosu, hall tablosu.
- **test_sil (41 kontrol, 16 senaryo):** Gerçek sürücü ve araç kartı C kodu, motor + inverter (dead-time dahil) + 170 kg araç + batarya + ısıl model + ADC gürültüsü ile birlikte çalıştırıldı.

| Senaryo | Sonuç |
|---|---|
| T01 Akım ölçüm ofset kalibrasyonu | ✅ |
| T02 Hall tablosunu otomatik öğrenme | ✅ |
| T03 Gaz basılıyken enable reddi (kaçak çalışma önleme) | ✅ |
| T04 Pedalla hızlanma, akım sınırları | ✅ |
| T05 Akım döngüsü basamak yanıtı | ✅ |
| T06 Sürüşte UART kopması → köprü 191 ms'de kapanır (sınır 200 ms) | ✅ |
| T07 Otonom mod: bilgisayar gazı, bilgisayar susması, sürücü pedalının öncelik alması | ✅ |
| T08 Fren anahtarı gazı sıfırlar | ✅ |
| T09 Pedal kablosu kopması → hata, sıfır gaz | ✅ |
| T10 Faz kısa devresi → bir PWM periyodunda kesme, kilitli hata | ✅ |
| T11 Sürüşte hall konnektörü çıkması → hall hatası | ✅ |
| T12 MOSFET aşırı sıcaklık: önce akım düşürme, sonra kesme | ✅ |
| T13 Batarya gerilim düşmesi: akım düşürme, sonra düşük gerilim kesmesi | ✅ |
| T14 Kilitli teker (sıkışmış fren) → 3 s sonra hata | ✅ |
| T15 Gürültülü UART (10⁻⁴ bit hata oranı) ile sürüş | ✅ |
| T16 Pulse-and-glide, 2 km | ✅ 23.9 km/s ortalama, 7.15 Wh/km, MOSFET en fazla 34 °C |

- **test_cross:** C'nin ürettiği TLM_FAST, TLM_SLOW, VC_STATUS çerçeveleri Python araç tarafından doğru çözülüyor; Python'un DRIVE çerçevesi C ile bayt bayt aynı.
- **Derleme:** Sürücü (STM32G474) 19 692 B kod, araç kartı (STM32F103) 6 308 B. Bağlayıcının `_read/_write is not implemented` uyarıları newlib'in kullanılmayan dosya fonksiyonlarına ait; firmware bunları çağırmıyor.

## 10. Yetenek simülasyonu (`make capability`)

Araç: 170 kg, tekerlek yarıçapı 0.254 m, aktarma 6.67, Crr 0.006, CdA 0.3 m² (varsayım; mekanik veriler gelince güncellenecek). Motor parametreleri tahmin.

| Ölçüt | Sonuç |
|---|---|
| Tepe güç | 1023 W mekanik çıkış (1260 W batarya girişi), 2400 d/dk |
| Azami hız, düz yol | 45.2 km/s (gerilim sınırlı; motor 3129 d/dk ≈ teker 469 d/dk, etiket 450 d/dk ile tutarlı) |
| Azami hız, %5 eğim | 30.6 km/s |
| 0–30 km/s | 14.1 s |
| Sabit hız tüketimi | 20 km/s: 4.87 Wh/km · 25 km/s: 5.82 Wh/km · 30 km/s: 7.00 Wh/km |
| Rejeneratif fren (30 → 10 km/s) | Kinetik enerjinin %58.8'i geri kazanıldı |
| Tork yanıtı (t90) | 90 ms (rampa açık), 4.2 ms (rampa kapalı) |

## Yapılmayan testler (dürüst liste)

| Test | Neden yapılmadı / ne zaman |
|---|---|
| Fiziksel kart ölçümleri | Kart üretilmedi. `DESIGN_REVIEW.md` Bölüm 7 |
| Isıl simülasyon (FEA) | Kayıplar hesapla tahmin edildi (`DESIGN_REVIEW.md` 4.3); ilk kartta termal kamera ile ölçülmeli |
| EMC / yayılım | Laboratuvar ölçümü gerektirir |
| Sinyal bütünlüğü simülasyonu | Yüksek hızlı hat yok; gerekmedi |
| 3B çakışma kontrolü (bileşen modelleri ile) | Kurulu KiCad'de 3B modeller yok; bunun yerine `mech/SEM-G4_envelope.stl` zarf modeli üretildi |

## Testleri yeniden çalıştırma

```bash
cd hardware/sem-g4-driver/tools && ./build.sh            # şema + doğrulama + BOM
./build.sh --fab                                         # DRC + üretim dosyaları
cd ../sim/spice && python3 run_spice.py                  # SPICE
cd ../../firmware && bash ext/fetch.sh && make test driver vehicle capability
```
