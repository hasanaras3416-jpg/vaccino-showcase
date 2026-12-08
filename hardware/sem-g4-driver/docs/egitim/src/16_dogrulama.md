# Doğrulama: neyi bildik, neyi bilmiyoruz?

## Hedefler

- SPICE, SIL ve birim testlerinin ne kanıtladığını ve neyi kanıtlamadığını ayırt etmek.
- Tezgâhta ilk neyi doğrulamamız gerektiğini bilmek.

## Test türleri

| Tür | Sonuç | Ne test eder | Ne test etmez |
|---|---|---|---|
| Protokol testi | 612/612 | COBS, CRC, bozuk çerçeve reddi | Gerçek kablodaki gürültü |
| Birim testleri | 23/23 | NTC dönüşümü, flash kaydı, pedal, rampa | Donanım çevre birimleri |
| SIL (yazılım-döngüde) | 49/49 | **Gerçek** `mc.c` kodunu bir motor + araç modeline karşı çalıştırır | Gerçek motorun parametreleri, ADC zamanlaması, gerçek gürültü |
| SPICE (devre) | 42/42 | Analog devreler, kapı sürme, snubber, koruma eşikleri, DC link | PCB parazitikleri (yaklaşık), sıcaklık, parça toleransları (kısmen) |
| KiCad DRC | 0 hata | Kural ihlali | Yanlış yazılmış kurallar (Bölüm 15) |

## SIL ne yapar?

Firmware'in denetim çekirdeği (`mc.c`), araç kontrolcüsü (`vc.c`) ve protokol kodu
**hiç değiştirilmeden** bir PC'de derlenir ve şu modele bağlanır:

- 3 fazlı PMSM motor, ölü zamanlı evirici, şönt/ADC gürültüsü ve kuantalama
- 170 kg araç (yuvarlanma, aerodinamik, dişli), batarya iç direnci, MOSFET ısıl modeli
- 230 400 baud UART bayt akışı

Seçme sonuçlar:

| Test | Sonuç |
|---|---|
| T01 Ofset kalibrasyonu | 3 kanal < 2 mV hata |
| T02 Hall öğrenme (sensör ofseti bilinmiyor) | En kötü hata 2.6° |
| T05 Akım adım cevabı | %10–90 0.5 ms, aşma yok |
| T06 UART kopması | 191 ms'de kapandı |
| T10 Kısa devre | Bir PWM periyodunda kesme, kilitli hata |
| T16 2 km "pulse & glide" | 7.2 Wh/km, enerji sayacı ±%1.3 |
| T17 I²t | 24.8 s'de geri çekilme |
| T18 Fan + kopuk NTC | Doğru histerezis, NTC kopukken 11.9 A |

**Testlerin yakaladığı gerçek hatalar** (SIL'in değerini gösterir):

1. Tork azaltma rampası çok yavaştı: frenden 65 ms sonra hâlâ 16 A vardı. Azalma 10 kat
   hızlandırıldı.
2. Köprü kapalıyken telemetrideki $i_q$ son değerde donup kalıyordu.
3. Hall tablosunun flash kaydı 8 baytın katı değildi; yazma döngüsü yapının dışına okuyacaktı.

## SPICE ne yapar?

ngspice ile kartın analog bölümleri üretici modelleriyle benzetilir. Önemli sonuçlar:

| Ölçüm | Sonuç |
|---|---|
| Sıfır akım çıkışı | 1.649 V |
| LM393 aşırı akım eşiği | 59.46 A |
| ESTOP_OK, 3.3 V / 5 V girişte | 2.72 V / 3.40 V |
| Kablo kopunca ESTOP_OK < 0.8 V | 1.19 ms |
| Bootstrap en düşük (VB−VS) | 12.15 V (%50), 12.94 V (%97) |
| Üst FET Vds tepe (42 A, 54.6 V) | 72.9 V (snubbersız 94.9 V) |
| Miller gerilimi, kapalı alt FET (42 A) | 1.03 V (eşik 2.0 V'un altında: yanlış açılma yok) |

**IR2104S'ten IR2110S'e geçişin sebebi SPICE'tır:** Rev 0.3'teki IR2104S, sıcakta eşiği düşmüş
MOSFET'lerle benzetildiğinde kolda kısmi shoot-through gösterdi. IR2110S ile ayrı HIN/LIN, ölü
zamanın TIM1'de ayarlanması ve hızlı kapanış yolu bu sorunu giderdi.

## Henüz bilmediklerimiz (dürüst liste)

1. **Motor parametreleri** (R, L, ψ, kutup çifti): TAHMİN. PI kazançları ve hız sınırı bunlara bağlı.
2. **Isıl direnç ve kayıplar:** TAHMİN; elle hesap ile SPICE arasında anahtarlama kaybında fark var
   (Bölüm 14).
3. **Gerçek PCB parazitikleri:** Çınlama tepeleri SPICE'taki tahmini endüktansa göre. Gerçek değer
   farklı olabilir.
4. **Üretim:** 2 oz bakırda 0.2 mm aralık üreticide teyit edilmedi.
5. **EMI:** Hiç ölçülmedi.

<div class="warn">
<b>Dikkat:</b> Benzetimler tasarımın <b>mantığını</b> doğrular; donanımın <b>gerçekte</b> çalıştığını
kanıtlamaz. Kart geldiğinde Bölüm 17'deki sırayı atlamadan uygula.
</div>

## Kendini sına

1. SIL testleri geçti. Bu, motorun gerçekte ilk denemede düzgün döneceği anlamına gelir mi? Neden?
2. SPICE'ın bulduğu hangi sorun bir parça değişikliğine yol açtı?
3. DRC "0 hata" diyor ama bir 48 V net GND'ye 0.3 mm uzaklıkta. Bu nasıl olabilir?
4. Benzetimlerde olmayan ama tezgâhta mutlaka ölçülmesi gereken üç şey say.

## Tezgâhta

`REV031_ANALIZ.md` §6'daki doğrulama planı (ilk kart):

1. **MOSFET'siz:** HO/LO dalga şekli, HIN/LIN arası 400 ns, MCU resetteyken iki çıkış da düşük,
   SD_HW yüksek.
2. **12 V, motorsuz:** SW düğümü çınlaması, snubber direnci sıcaklığı.
3. **Akım ölçümü:** bilinen yükle 23.5 mV/A, ofset 1.65 V.
4. **Isıl:** Bölüm 14.
5. Ölçülen $R_{th}$ ile tahmin karşılaştırılır, sınırlar ayarlanır.
