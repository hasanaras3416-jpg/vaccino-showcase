# SEM-G4 rev 0.3.1 Üretim Rehberi (PCB + montaj)

**Durum:** DRC 0 hata / 0 bağlantısız, 6 kozmetik silk uyarısı ([TEST_REPORT.md](TEST_REPORT.md) §2, `docs/drc_report.txt`). rev 0.3.1 değişiklikleri: [REV031_ANALIZ.md](REV031_ANALIZ.md). `fab/` klasöründeki dosyalar siparişe hazır.

rev 0.3 yurt içinde üretilmek üzere sadeleştirildi: **2 katman**, en ince yol ve aralık **0.2 mm**, en küçük delik 0.3 mm, bütün parçalar yurt içinden ([TEDARIK.md](TEDARIK.md)).

## 1. Sipariş parametreleri

| Parametre | Değer | Neden |
|---|---|---|
| Katman | **2** | Üst: sinyal + faz/SRC bakırı + GND dökümü. Alt: +BATT bandı ve parmakları + sinyal + GND dökümü |
| Boyut | 150 × 100 mm | |
| Kalınlık | 1.6 mm | Standart. M4 cıvatalı pabuçlar ve bara vidaları için yeterince sağlam |
| Bakır | **2 oz (70 µm), zorunlu** | 40 A tepe / 30 A sürekli için faz ve +BATT bakırı 2 oz'a göre hesaplandı. **Siparişten önce üreticiye 2 oz'da 0.2 mm yol/aralık yapıp yapmadığını sorun**; bazı üreticiler 2 oz için 0.25 mm ister. Yapamıyorsa bildirin, kart sinyal tarafında 0.25 mm'ye genişletilir |
| Yüzey kaplama | **HASL (kurşunsuz)** veya ENIG | LQFP-100 (0.5 mm aralık) için ENIG daha düz yüzey verir. HASL da elle/fırın lehimle olur, köprüye dikkat |
| Lehim maskesi | Yeşil | En yaygın, maske köprüsü en ince |
| Silkscreen | Beyaz | Yazılar ≥ 1.0 mm, çizgiler ≥ 0.15 mm |
| Via | Kapalı (tented) | Kart dosyasında açık |
| Kenar | Düz kesim, panel gerekmez | |
| Empedans kontrolü | Gerekmez | En hızlı hat CAN 1 Mbit/s |

## 2. Kartın üretim kurallarına uyumu

Yurt içi üreticilerin tipik 2 katman sınırları 0.15 / 0.15 mm yol/aralık, 0.3 mm delik civarındadır. Kart bunun üstünde, rahat bir payla çizildi:

| Kural | Kartta |
|---|---|
| En ince yol / aralık | **0.2 / 0.2 mm** (sinyal 0.25 mm), +12V/+5V 0.5 mm, 48 V netleri 0.5 mm yol / **0.6 mm aralık** |
| Via delik / çap | 0.3 / 0.6–0.65 mm, 0.4 / 0.8 mm (güç) |
| Delik–delik aralığı | ≥ 0.5 mm (DRC) |
| Montaj delikleri (M3, NPTH) | Çevresinde iki katmanda Ø8 mm bakırsız bölge (vida/rondela hiçbir nete değmez) |
| Bakır–kenar | ≥ 0.5 mm (DRC) |
| Silkscreen–ped | Silkscreen pedin üzerine binmiyor (DRC) |
| Courtyard çakışması | 0 |
| XL7015 (TO-252-5) pinleri | Paketin kendi pin aralığı 1.14 mm (pinler arası 0.34 mm). Yalnızca bu paketin içinde 0.3 mm'ye izin veren özel kural var (`kicad/sem-g4-driver.kicad_dru`) |

## 3. Dosyalar (`fab/` klasörü)

| Dosya | Üreticiye |
|---|---|
| `SEM-G4_gerber.zip` | PCB siparişi: Gerber katmanları (yalnız F/B bakır, maske, pasta, silkscreen, kenar; iç katman dosyası yok) + PTH/NPTH delik dosyaları |
| `SEM-G4_BOM_JLC.csv` | Montaj BOM'u: Comment, Designator, Footprint, MPN |
| `SEM-G4_CPL.csv` | Montaj: SMD parça konumları ve açıları |

Hepsi tek komutla yeniden üretilir: `tools/build.sh --fab`

## 4. Montaj

**SMD (tek yüz, hepsi üstte):** Bütün entegreler, pasifler, şöntler, diyotlar, bobinler. Alt yüzde SMD parça yok; tek SMT geçişi veya elle lehim yeterli. Montaj makinesi için 3 fiducial var. Pasifler 0805 seçildi: elle lehimlenebilir ve yurt içinde yaygın.

**THT (elle):** 6× IRFB4110 (TO-220, dik), 4× 470 µF / 100 V elektrolitik (Ø16 × 31.5 mm, 7.5 mm bacak aralığı), 2.54 mm tunik konnektörler (FAN J15 ve bara NTC'si J6 dahil), 1×5 SWD header, RESET butonu. M4 pabuçlar lehimsiz, cıvata + somun.

Dikkat edilecekler:
1. **MOSFET montaj sırası:** Önce L barayı karta vidalayın (H5, H6). TO-220'leri izolasyon pedi ve burçla baraya vidalayın, **sonra** bacaklarını lehimleyin. Böylece bacaklara mekanik gerilim binmez.
2. **İzolasyon:** TO-220 tırnağı drain'dir. Lehimden sonra her tırnak ile bara arasında multimetreyle açık devre ölçün.
3. **Polarite:** Elektrolitiklerin "+" işareti, SMBJ58A TVS'nin ve diğer diyotların katot çizgisi, LED yönü, entegrelerde pin-1.
4. **LQFP-100:** Önce iki köşe pini puntalayın, hizayı büyüteçle kontrol edin, sonra sürükleme (drag) lehim + flux; köprüleri fitille temizleyin.
5. **IR2110S (SOIC-16W):** Pin-1 çentiği/noktası silkscreen'deki pin-1 işaretiyle aynı köşede olmalı. Üç sürücü aynı yönde. Geniş gövde (7.5 mm); SOIC-16 dar gövdeyle karıştırmayın.
6. **Snubber'lar (her fazda 2.2 Ω 1206 + 2.2 nF/100 V 1206) takılı olmalı.** Snubbersız SPICE'ta Vds tepe 95 V (FET 100 V). DNP yapmayın.
7. **Kapama diyotları 1N4148W (SOD-123):** katot çizgisi gate direncine değil sürücü çıkışına (HO/LO) bakar; silkscreen'e göre takın.
8. **TH1 (karttaki 0805 NTC) takılmaz (DNP);** sıcaklık bara üzerindeki halka NTC'den (J6) okunur. J6 boş kalırsa firmware akımı 12 A ile sınırlar ve fanı sürekli çalıştırır.
9. **Montaj hizmeti kullanılırsa:** CPL açıları üreticinin kütüphanesine göre farklı yorumlanabilir. Önizlemede SOT-23, SOIC-8/14/16W, SOD-123, SOT-223, TO-252, LQFP-100, diyot ve LED yönlerini kontrol edin.

Parçaların yurt içi kaynakları, stok durumu ve yedekleri: [TEDARIK.md](TEDARIK.md).

## 5. İlk kart geldiğinde: muayene ve test

1. **Görsel kontrol:** LQFP-100 ve SOIC'lerde lehim köprüsü, ters takılı parça, TO-220 izolasyonu.
2. **Direnç ölçümü (enerji vermeden):** +BATT–GND > 10 kΩ (kondansatör şarjı geçtikten sonra); +12V, +5V, +3V3 ile GND arasında kısa devre olmamalı; her faz ile +BATT/GND arasında diyot düşümü görülmeli.
3. **`PLAN.md` Bölüm 8:** Akım sınırlı güç kaynağıyla kademeli enerji verme.
4. **`FIRMWARE.md` Bölüm 7:** SWD ile yükleme, motor parametreleri, hall öğrenme.
5. Isıl test: 10, 15, 20 A rms, fanlı ve fansız; bara, şönt ve bir kondansatör gövdesi (termokupl veya termal kamera). Ayrıntı [REV031_ANALIZ.md](REV031_ANALIZ.md) §6.
6. Osiloskopla HIN/LIN dead-time (400 ns) ve SW düğümü aşımı (hedef < 80 V).

### Hata ayıklama test noktaları (rev 0.3.1)

Ø1.5 mm çıplak ped (montaj yok, BOM maliyeti yok). Koordinatlar kartın sol üst köşesinden, mm. TP6–TP9 ve TP15'in silkscreen etiketi sığmadı; yerleri bu tablodan bulunur.

| TP | Net | x, y (mm) | Ne için |
|---|---|---|---|
| TP1–TP5 | +BATT, +12V, +5V, +3V3, GND | 40.5–52.3, 81.0 | Besleme zinciri (rev 0.3'ten beri) |
| TP6 | ISA_OUT | 37.0, 59.0 | Faz A akım yükselteci çıkışı (1.65 V ± 23.5 mV/A) |
| TP7 | ISB_OUT | 62.0, 59.0 | Faz B akım yükselteci çıkışı |
| TP8 | ISC_OUT | 63.5, 62.0 | Faz C akım yükselteci çıkışı |
| TP9 | VREF_IS | 60.5, 62.0 | 1.65 V ofset referansı |
| TP10 | OCP_N | 60.0, 65.5 | Donanım aşırı akım çıkışı (aktif düşük) |
| TP11 | SD_HW | 34.0, 59.0 | Gate sürücü kapatma hattı |
| TP12 | ESTOP_OK | 103.5, 37.5 | Acil stop zinciri durumu |
| TP13 | VBUS_SENSE | 52.5, 64.0 | DC bara gerilim bölücüsü |
| TP14 | +3.3VA | 79.0, 64.0 | Analog 3.3 V |
| TP15, TP16 | GND | 57.0, 64.0 ve 103.5, 47.0 | Prob toprak noktaları (ölçüm noktalarının yanında) |

Hall, gaz/fren, UART, CAN ve NTC sinyalleri konnektör pinlerinden ölçülür. PWM hatları için test noktası konmadı: MCU çevresine konan 6 ped LQFP-100 fan-out'unu tıkayıp kartı yönlendirilemez yapıyordu. PWM, IR2110S'nin HIN/LIN pinlerinden (SOIC-16W) prob ile ölçülür.

## 6. Kartı yeniden yönlendirmek (Freerouting)

Freerouting 2.6.0 (açık kaynak autorouter, Java 25 ister). Yerleşim veya şema değişirse:

```bash
cd hardware/sem-g4-driver/tools
# DİKKAT: rev 0.3.1 kartında yönlendirme sonrası elle düzeltmeler var (liste: REV031_ANALIZ.md §10.4).
# --pcb --force bunu siler; yalnızca Gerber yenilemek için ./build.sh --fab kullanın.
# Freerouting rastgele; her çalıştırma farklı sonuç verir, sonuç DRC ile kontrol edilmeli (~40 dk).
./build.sh --pcb --force --fr     # yerleşim -> güç bakırı -> Freerouting -> temizlik -> pah -> GND dikiş via'ları -> DRC -> Gerber
```

Akış: `route_power.py` güç bakırını, Kelvin bağlantılarını, MCU altındaki GND adasını ve yasak bölgeleri (net-tie köprüleri, MCU gövdesi altı) ve montaj deliklerinin çevresindeki Ø8 mm bakır yasak bölgelerini çizip kilitler. `pair_route.py` şönt Kelvin hatlarını (SHx_P/N) ve yükselteç girişlerini (ISx_P/N) 0.25 mm yol / 0.2 mm aralıklı bitişik çift olarak çizip kilitler. Kalan sinyallerin hepsini Freerouting çizer (`autoroute_fr.py`, `ses_import.py`; varsayılan aralık 0.2 mm, `FR_CLEARANCE=250` ile 0.25 mm denenebilir). Sonra sırasıyla `cleanup_pcb.py` (kenara çok yakın via'ları içeri alır, 0.2 mm altındaki daralmaları genişletir, boşta kalan via/yolları siler), `chamfer_corners.py` (dik köşelere 45° pah), `fix_holes.py` (delik aralığı) `stitch_gnd.py` (2 katmanda üst ve alt GND dökümlerini 3 mm ızgarada via'larla birleştirir; pedsiz 10 mm²'den küçük adacıkları beslemez, tek via'ya asılı büyük adacığa ikinci via koyar) ve `gnd_tie.py` (ana dökümden kopuk kalmış bir GND pedini izle bağlar) çalışır. Her adım KiCad DRC'si ile kontrol edilir.

## 7. Yasal / kurumsal not

Kartın iki yüzünde Shell ve Vaccino logoları var. Shell logosu Shell'in tescilli markasıdır. Sponsorluk ve yarışma kapsamındaki kullanımın Shell Eco-marathon marka kurallarına uygun olduğunu organizasyonla teyit edin.
