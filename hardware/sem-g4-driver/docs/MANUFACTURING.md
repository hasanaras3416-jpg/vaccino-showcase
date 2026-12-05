# SEM-G4 rev 0.3 Üretim Rehberi (PCB + montaj)

**Durum:** DRC sonucu ve parça sayıları için [DESIGN_REVIEW.md](DESIGN_REVIEW.md) Bölüm 1 ve `docs/drc_report.txt`. `fab/` klasöründeki dosyalar siparişe hazır.

rev 0.3 yurt içinde üretilmek üzere sadeleştirildi: **2 katman**, en ince yol ve aralık **0.2 mm**, en küçük delik 0.3 mm, bütün parçalar yurt içinden ([TEDARIK.md](TEDARIK.md)).

## 1. Sipariş parametreleri

| Parametre | Değer | Neden |
|---|---|---|
| Katman | **2** | Üst: sinyal + faz/SRC bakırı + GND dökümü. Alt: +BATT bandı ve parmakları + sinyal + GND dökümü |
| Boyut | 150 × 100 mm | |
| Kalınlık | 1.6 mm | Standart. M4 cıvatalı pabuçlar ve bara vidaları için yeterince sağlam |
| Bakır | **1 oz (35 µm)**, istenirse 2 oz | En ince yol/aralık 0.2 mm, 2 oz bakırla da çoğu yerli üreticinin sınırının içinde. 2 oz, 20 A'de faz ve +BATT bakırının ısınmasını yarıya indirir |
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
| Bakır–kenar | ≥ 0.5 mm (DRC) |
| Silkscreen–ped | Silkscreen pedin üzerine binmiyor (DRC) |
| Courtyard çakışması | 0 |
| XL7015 (TO-252-5) pinleri | Paketin kendi pin aralığı 1.14 mm (pinler arası 0.34 mm). Yalnızca bu paketin içinde 0.3 mm'ye izin veren özel kural var (`kicad/sem-g4-driver.kicad_dru`) |

## 3. Dosyalar (`fab/` klasörü)

| Dosya | Üreticiye |
|---|---|
| `SEM-G4_gerber.zip` | PCB siparişi: Gerber katmanları (2 bakır, maske, silkscreen, kenar) + PTH/NPTH delik dosyaları |
| `SEM-G4_BOM_JLC.csv` | Montaj BOM'u: Comment, Designator, Footprint, MPN |
| `SEM-G4_CPL.csv` | Montaj: SMD parça konumları ve açıları |

Hepsi tek komutla yeniden üretilir: `tools/build.sh --fab`

## 4. Montaj

**SMD (tek yüz, hepsi üstte):** Bütün entegreler, pasifler, şöntler, diyotlar, bobinler. Alt yüzde SMD parça yok; tek SMT geçişi veya elle lehim yeterli. Montaj makinesi için 3 fiducial var. Pasifler 0805 seçildi: elle lehimlenebilir ve yurt içinde yaygın.

**THT (elle):** 6× IRFB4110 (TO-220, dik), 4× 220 µF elektrolitik, 2.54 mm tunik konnektörler, 1×5 SWD header, RESET butonu. M4 pabuçlar lehimsiz, cıvata + somun.

Dikkat edilecekler:
1. **MOSFET montaj sırası:** Önce L barayı karta vidalayın (H5, H6). TO-220'leri izolasyon pedi ve burçla baraya vidalayın, **sonra** bacaklarını lehimleyin. Böylece bacaklara mekanik gerilim binmez.
2. **İzolasyon:** TO-220 tırnağı drain'dir. Lehimden sonra her tırnak ile bara arasında multimetreyle açık devre ölçün.
3. **Polarite:** Elektrolitiklerin "+" işareti, SMBJ58A TVS'nin ve diğer diyotların katot çizgisi, LED yönü, entegrelerde pin-1.
4. **LQFP-100:** Önce iki köşe pini puntalayın, hizayı büyüteçle kontrol edin, sonra sürükleme (drag) lehim + flux; köprüleri fitille temizleyin.
5. **Montaj hizmeti kullanılırsa:** CPL açıları üreticinin kütüphanesine göre farklı yorumlanabilir. Önizlemede SOT-23, SOIC-8/14, SOT-223, TO-252, LQFP-100, diyot ve LED yönlerini kontrol edin.

Parçaların yurt içi kaynakları, stok durumu ve yedekleri: [TEDARIK.md](TEDARIK.md).

## 5. İlk kart geldiğinde: muayene ve test

1. **Görsel kontrol:** LQFP-100 ve SOIC'lerde lehim köprüsü, ters takılı parça, TO-220 izolasyonu.
2. **Direnç ölçümü (enerji vermeden):** +BATT–GND > 10 kΩ (kondansatör şarjı geçtikten sonra); +12V, +5V, +3V3 ile GND arasında kısa devre olmamalı; her faz ile +BATT/GND arasında diyot düşümü görülmeli.
3. **`PLAN.md` Bölüm 8:** Akım sınırlı güç kaynağıyla kademeli enerji verme.
4. **`FIRMWARE.md` Bölüm 7:** SWD ile yükleme, motor parametreleri, hall öğrenme.
5. 6 A ve 20 A'de MOSFET barası ve şönt sıcaklığı (termokupl veya termal kamera).

## 6. Kartı yeniden yönlendirmek (Freerouting)

Freerouting 2.6.0 (açık kaynak autorouter, Java 25 ister). Yerleşim veya şema değişirse:

```bash
cd hardware/sem-g4-driver/tools
./build.sh --pcb --force --fr     # yerleşim -> güç bakırı -> Freerouting -> temizlik -> pah -> GND dikiş via'ları -> DRC -> Gerber
```

Akış: `route_power.py` güç bakırını, Kelvin bağlantılarını, MCU altındaki GND adasını ve yasak bölgeleri (net-tie köprüleri, MCU gövdesi altı) çizip kilitler. Sinyallerin hepsini Freerouting çizer (`autoroute_fr.py`, `ses_import.py`). Sonra sırasıyla `cleanup_pcb.py` (kenara çok yakın via'ları içeri alır, 0.2 mm altındaki daralmaları genişletir, boşta kalan via/yolları siler), `chamfer_corners.py` (dik köşelere 45° pah), `fix_holes.py` (delik aralığı) ve `stitch_gnd.py` (2 katmanda üst ve alt GND dökümlerini 3 mm ızgarada via'larla birleştirir) çalışır. Her adım KiCad DRC'si ile kontrol edilir.

## 7. Yasal / kurumsal not

Kartın iki yüzünde Shell ve Vaccino logoları var. Shell logosu Shell'in tescilli markasıdır. Sponsorluk ve yarışma kapsamındaki kullanımın Shell Eco-marathon marka kurallarına uygun olduğunu organizasyonla teyit edin.
