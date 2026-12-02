# SEM-G4 Üretim Rehberi (PCB fabrikası + SMT montaj)

**Durum (2026-12-02):** Kart tamamen yönlendirildi. DRC: **0 ihlal, 0 eksik bağlantı**. `fab/` klasöründeki dosyalar siparişe hazır. Siparişten önce Bölüm 4'teki montaj açısı kontrolü yapılmalı.

## 1. Sipariş parametreleri (JLCPCB örneği, PCBWay'de karşılıkları aynı)

| Parametre | Değer | Neden |
|---|---|---|
| Katman | 4 | L1 sinyal+güç, L2 GND, L3 +BATT/GND, L4 sinyal+güç |
| Boyut | 140 × 100 mm | |
| Kalınlık | 1.6 mm | Standart, M4 cıvatalı pabuçlar için yeterince sağlam |
| **Dış bakır** | **1 oz** | JLCPCB'de 2 oz dış bakırla en ince yol/aralık 0.2 mm. MCU çevresi 0.15 mm ile çizildiği için 2 oz **seçilmemeli** |
| İç bakır | 1 oz (varsa), yoksa 0.5 oz | +BATT düzlemi ~40 mm genişliğinde, 0.5 oz'da da kabul edilebilir |
| Yüzey kaplama | **ENIG** | LQFP-64'ün 0.5 mm aralıklı pinleri ve SuperSO8 pedleri için düz yüzey. HASL bu adımda lehim köprüsü riski taşır |
| Lehim maskesi | Yeşil (maske köprüsü en ince) | Siyah/beyaz maskede ince pin aralıklarında köprü kalkabilir |
| Silkscreen | Beyaz | Logolar ve etiketler 1.0 mm üstü yazı, 0.15 mm üstü çizgi |
| Via | Kapalı (tented) | Kart ayarlarında açık |
| Kenar | Düz kesim, panel gerekmez | 140×100 mm SMT montaj için yeterince büyük |
| Empedans kontrolü | Gerekmez | USB 2.0 FS (12 Mbit/s) kısa iz |

Kaynaklar: [JLCPCB kabiliyetleri](https://jlcpcb.com/capabilities/pcb-capabilities), [JLCPCB bakır kalınlığı](https://jlcpcb.com/help/article/jlcpcb-copper-weight), [silkscreen kuralları](https://jlcpcb.com/blog/pcb-silkscreen).

## 2. Kartın üretim kurallarına uyumu

| Kural | JLCPCB sınırı | Kartta | Durum |
|---|---|---|---|
| En ince yol / aralık (1 oz) | 0.09 / 0.09 mm | 0.15 / 0.15 mm (MCU), 0.6 mm (48 V netleri) | ✅ |
| Via delik / çap | 0.2 / 0.45 mm | 0.3 / 0.6 mm (güç), 0.3 / 0.65 mm (sinyal), 0.4 / 0.8 mm | ✅ |
| Delik–delik aralığı | 0.5 mm | ≥ 0.5 mm | ✅ |
| Halka (annular ring) | 0.13 mm (1 oz) | 0.15 mm | ✅ |
| Bakır–kenar | 0.3 mm | 0.5 mm | ✅ |
| Silkscreen yazı / çizgi | 1.0 mm / 0.15 mm | 1.0–2.0 mm / 0.18 mm | ✅ |
| Silkscreen–ped | 0.15 mm | ≥ 0.25 mm | ✅ |
| Fiducial (montaj) | önerilir | 3 adet, 1 mm bakır, 2 mm maske açıklığı | ✅ |
| Courtyard çakışması | — | 0 | ✅ |
| DRC | — | 0 ihlal | ✅ |
| Bağlanmamış | 0 olmalı | 0 | ✅ |
| İç katmanlar | — | Sinyal yok, In1 GND tek parça | ✅ |
| USB-C konumu | Ağız kart kenarında | Kenarda (fiş tam oturur) | ✅ |

## 3. Dosyalar (`fab/` klasörü)

| Dosya | Fabrikaya |
|---|---|
| `SEM-G4_gerber.zip` | PCB siparişi: 11 Gerber katmanı + PTH/NPTH delik dosyaları |
| `SEM-G4_BOM_JLC.csv` | SMT montaj: Comment, Designator, Footprint, MPN. "LCSC Part #" sütununu JLC'nin parça eşleştiricisinde doldurun |
| `SEM-G4_CPL.csv` | SMT montaj: parça konumları ve açıları (194 SMD parça) |

Hepsi tek komutla yeniden üretilir: `tools/build.sh --fab`

## 4. Montaj stratejisi

**SMT, fabrikada:** 194 SMD parça (MCU, sürücüler, MOSFET'ler, şöntler, pasifler, JST konnektörler hariç).

**Elle lehimlenecek (THT):** 4× 220 µF elektrolitik, JST-PH konnektörleri (JLC'de THT montaj da seçilebilir), SWD header, M4 cıvatalı pabuçlar (lehim yok, cıvata + somun).

JLC montajında dikkat edilecekler:
1. **Dönüş açıları:** JLC'nin kütüphanesi bazı footprint'leri KiCad'den farklı açıyla tanımlar. Sipariş ekranındaki 3B önizlemede özellikle şunları kontrol edin: SOT-23 / SOT-23-5 / SOT-23-6, SOIC-8 (LM5109, TJA1051), TDSON-8 (MOSFET), HSOP-8 (LM5164), LQFP-64, USB-C ve LED'ler. Pin-1 işareti ile footprint'in pin-1'i eşleşmeli. Yanlışsa CPL'de açıyı 90/180° düzeltin.
2. **Basic / Extended parçalar:** 0603 dirençler ve kondansatörler "basic" seçilirse kurulum ücreti düşer. MCU, sürücüler ve MOSFET'ler "extended" olacak.
3. **Stok:** BSC035N10NS5, LM5109B, LM5164 ve STM32G474RET6 stokta değilse eşdeğerleri:

   | Parça | Eşdeğer seçerken dikkat |
   |---|---|
   | MOSFET | Aynı TDSON-8 footprint'inde 100 V OptiMOS, RDS(on) ≤ 4 mΩ |
   | Gate sürücü | LM5109A/B aynı pinout |
   | MCU | STM32G474RET**6** veya **3** (sıcaklık sınıfı) |

4. **Polarite:** Elektrolitiklerin "+" işaretine ve SMCJ58A TVS'nin katot çizgisine dikkat edin.

## 5. İlk kart geldiğinde: muayene ve test

1. **Görsel kontrol:** Lehim köprüsü (özellikle LQFP-64 ve SOIC-8), MOSFET pedlerinde boşluk, ters takılı parça.
2. **Direnç ölçümü (enerji vermeden):** +BATT–GND > 10 kΩ (kondansatör şarjı geçtikten sonra); +12V, +5V, +3V3 ile GND arasında kısa devre olmamalı; her SW_x ile +BATT/GND arasında diyot düşümü görülmeli.
3. **`PLAN.md` Bölüm 8:** Akım sınırlı güç kaynağıyla kademeli enerji verme.
4. **`FIRMWARE.md` Bölüm 7:** Firmware yükleme, motor parametreleri, hall öğrenme.
5. Termal kamera veya termokupl ile 10 A sürekli yükte MOSFET ve şönt sıcaklığı.

## 6. Kartı yeniden yönlendirmek (Freerouting)

Freerouting 2.6.0 (açık kaynak autorouter, Java 25 ister) Maven Central'dan indirilip SHA1 ile doğrulanır (`b3623cb0…fee`). Yerleşim veya şema değişirse:

```bash
cd hardware/sem-g4-driver/tools
./build.sh --pcb --force --fr     # yerleşim -> güç bakırı -> Freerouting -> logo/etiket/fiducial -> DRC -> Gerber
```

Bu komut kartı baştan üretir. Güç bakırı (faz poligonları, Kelvin bağlantıları, via'lar) kilitlenir, sinyallerin hepsini Freerouting çizer. Sonunda `docs/drc_report.txt` dosyasında "0 DRC violations" ve "0 unconnected pads" görülmeli.

Akıştaki ayarlar (`autoroute_fr.py`): iç katmanlar "power" işaretlenir (Freerouting GND düzlemine sinyal çizmez), sinyal via'ları 0.65 mm ile çizilir (delik aralığı), oturum `ses_import.py` ile içeri alınır (KiCad 7 arayüzsüz içe aktaramıyor), kullanılmayan Kelvin uçları silinir. Freerouting tek yönlendirmede ~20 dakika sürer ve 0 eksik bağlantıya ulaşana kadar kendi içinde yeniden dener.

## 7. Yasal / kurumsal not

Kartın iki yüzünde Shell ve Vaccino logoları var. Shell logosu Shell'in tescilli markasıdır. Sponsorluk ve yarışma kapsamındaki kullanımın Shell Eco-marathon marka kurallarına uygun olduğunu organizasyonla teyit edin.
