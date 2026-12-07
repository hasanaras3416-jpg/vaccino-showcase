# SEM-G4 rev 0.3.1 — Üretim Öncesi Analiz

**Tarih:** 2026-12-06 · **Kapsam:** rev 0.3'ün "yarın üretilecekmiş gibi" gözden geçirilmesi, bulunan risklerin giderilmesi ve bütün testlerin yeniden koşturulması.

Bu belgedeki sayılar simülasyon ve hesaptır. Isıl değerler (bara, kondansatör, Tj) özellikle **tahmindir** ve ilk kartta tezgâhta ölçülmelidir (§6). Kart henüz üretilmedi.

## 1. rev 0.3'te bulunan sorunlar

| # | Sorun | Nasıl bulundu | Önem |
|---|---|---|---|
| 1 | IR2104S'nin zayıf sürüşü (0.21 A açma / 0.36 A kapama, en kötü 0.13/0.27 A). Sıcak veya eşiği düşük (Vth ≈ 2 V) bir MOSFET'te, karşı FET açılırken Miller akımı kapalı FET'i kısmen açıyor | SPICE yarım köprü (§2): 18 A'de alt FET'te periyot başına 114 µJ ek enerji, üç fazda toplam ~26 W | **Yüksek**: ısıl kaçak riski |
| 2 | Anahtarlama kaybı yüksek (20 A'de faz başına 3.4–4 W) | SPICE | Orta |
| 3 | 4× 220 µF genel amaçlı elektrolitik: 20 A'de kondansatör başına 2.9 A rms ripple, datasheet değerinin ~3 katı | SPICE DC link | Orta–yüksek: ömür, ısınma |
| 4 | Ölçüm aralığı ±50 A, donanım kesmesi 45 A: 30 A'nin üstüne çıkmak için pay yok | Hesap | Orta |
| 5 | %5 eğim için ~34 A q-akımı gerekiyor; 30 A sabit sınırla araç %4'ün üstünde duruyor | Yetenek simülasyonu | Orta (pist profiline bağlı) |
| 6 | Sürekli 20 A'de bara doğal taşınımla ısıl olarak yetmiyor (fansız güvenli sürekli akım ~11–12 A rms) | Isıl hesap (§4) | Yüksek, yalnız uzun süreli yükte |
| 7 | Kart üzerindeki 0805 NTC MOSFET sıcaklığını değil kart sıcaklığını ölçüyor | Gözden geçirme | Orta |

**Düzeltme (önceki raporumdaki hata):** Önceki değerlendirmede IR2184S'nin IR2104S ile "pin uyumlu" ve "10 kat hızlı" olduğunu söylemiştim. İkisi de yanlıştı: IR2184'ün pin dizilimi farklı, hız kazancı ~2 kat. IR2184S ayrıca yurt içinde yalnızca 2500 adetlik makarayla bulunabildiği için seçilmedi. Seçilen IR2110S'nin pin dizilimi Infineon datasheet'inden (PD60147, s. 4) okunarak doğrulandı.

## 2. Gate sürücü kararı (SPICE)

Model: IRFB4110 VDMOS, datasheet kapı yüküne kalibre (Qgs ≈ 38 nC, Qgd ≈ 42 nC, Qg ≈ 140 nC, plato ≈ 5.2 V). Kart parazitikleri bakır geometrisinden tahmin edildi: bara 12 nH, drain 4.5 nH, source 7.5 nH, gate döngüsü 8 nH. Sürücü çıkışı datasheet kaynak/batma akımıyla sınırlı akım kaynağı olarak modellendi.

Ön çalışma, 18 A, 48 V, periyot başına enerji (iki FET; scratch modeli, Vth 3.6 V tipik):

| Sürücü / gate ağı | E (µJ) | Vth 2.0 V köşesinde alt FET enerjisi | Not |
|---|---|---|---|
| IR2104S tipik, 10 Ω | 172 | 114 µJ (kısmi shoot-through, toplam 434 µJ) | rev 0.3 |
| IR2104S en kötü, 10 Ω | 200 | — | |
| IR2110S, 10 Ω | 119 | — | snubbersız SW tepe 66 V |
| IR2110S, 4.7 Ω | 98 | — | snubbersız SW tepe 76 V, EMI yüksek |
| **IR2110S, 10 Ω açma + 1N4148W/2.2 Ω kapama** | **104** | **7 µJ (toplam 123 µJ)** | **Seçilen**, snubbersız SW tepe 69 V |

Seçilen ağ (run_spice.py, en kötü 2.0 A sürücü, 42 A, 54.6 V, snubber takılı):

| Kontrol | Sonuç | Sınır |
|---|---|---|
| Anahtarlama kaybı, faz başına (20 A, 48 V) | 2.48 W | < 3 W |
| Üst / alt FET Vds tepe | 72.9 / 61.3 V | < 80 V (100 V'un %80'i) |
| Snubbersız Vds tepe (bilgi) | 94.9 V | snubber zorunlu |
| Miller gerilimi, kapalı alt FET | 1.03 V | < 2.0 V (Vth min) |
| Vth 2.0 V köşesinde alt FET enerjisi | 0 µJ (IR2104S: 32.5 µJ, aynı köşe) | < 30 µJ |
| Snubber direnci kaybı | 0.13 W | 1206: 0.25 W |
| Bootstrap min (VB–VS), %97 doluluk | 12.94 V | ≥ 10 V |

Dead-time: IR2110S'nin dahili dead-time'ı yok. TIM1 BDTR'de 400 ns (DTG = 67 × 5.95 ns), derleme zamanında `_Static_assert` ile kontrol ediliyor. IR2110S ton/toff 120/94 ns ve MOSFET kapanma kuyruğu için yeterli pay.

## 3. Akım sınırı: 40 A tepe / 30 A sürekli

İstenen "sürücünün verebileceği akım gerekirse artırılsın" maddesi şöyle uygulandı:

| Katman | rev 0.3 | rev 0.3.1 |
|---|---|---|
| Ölçüm aralığı (TLV9062, G) | ±50 A (6.2) | **±66 A (4.7)**, doyum 70 A (SPICE) |
| Donanım kesmesi (LM393) | 45 A | **59.5 A** (SPICE) |
| Yazılım anlık kesme | 42 A | **52 A** |
| Kontrol sınırı | 30 A | **40 A, ~25 s'den sonra I²t ile 30 A'e iner** |
| SET_PARAM üst sınırı | 60 A (riskliydi) | **40 A** |

I²t: 30 A'in üstündeki i² farkı biriktirilir; bütçe (40² − 30²) × 30 s = 21 000 A²s. Bütçenin %80'ine kadar 40 A serbest, son %20'de sınır doğrusal olarak 30 A'e iner. 30 A'in altında bütçe dolar (20 A'de ~42 s'de tam). MOSFET'ler bara NTC'si ile doğrudan korunur; I²t sensörü olmayan parçaları (DC link kondansatörleri, motor sargısı) korur.

SIL testi T17 (dinamometre, 300 dev/dk): 3 s ve 20 s'de 40 A, geri çekilme 24.8 s'de başlıyor, 50 s'de 30.4 A, 60 s dinlenmeden sonra 40 A tekrar kullanılabilir.

### Eğim yeteneği (yetenek simülasyonu, 170 kg, tam gaz, duruştan)

| Eğim | 20 s sonra | 150 s sonra | Sınırlayan |
|---|---|---|---|
| %0 | 39.0 km/s | 45.0 km/s | gerilim |
| %3 | 21.4 km/s | 38.3 km/s | gerilim |
| %4 | 14.3 km/s | 21.3 km/s | 30 A sürekli sınır (sürdürülebilir) |
| %5 | 7.0 km/s (40 A artırma) | **tutamıyor** | Artırma bitince motor torku yetmiyor |
| %6 | **tutamıyor** | — | 40 A da yetmiyor |

0–30 km/s tam gazda: 14.1 s (rev 0.3: 19.7 s).

**Yorum:** %5 eğimi sürekli çıkmak ~34 A q-akımı ister. Bu motorun etiket akımının (20 A) 1.7 katı ve sürücünün değil **motorun** sınırıdır. %5 rampa ~25 s'den kısa sürüyorsa (12 km/s hızda ~80 m) artırma yeter. Pist profilinde daha uzun bir %5 bölüm varsa 30 A sürekli sınır tezgâh ısıl testinden sonra yükseltilebilir; bu ancak motor sıcaklığı ölçülürken yapılmalı. Motor durunca 3 s sonra stall koruması köprüyü kapatır; sürücü frene basmalıdır.

## 4. Isıl hesap (TAHMİN)

| Kalem (20 A rms faz) | Değer |
|---|---|
| İletim kaybı (6 FET, Rds sıcak 5.5 mΩ) | ~7.1 W |
| Anahtarlama (IR2110S) | ~4.9 W |
| MOSFET toplamı | ~12 W |
| Bara Rth, doğal taşınım / fanla | ~6.7 K/W / ~2 K/W |
| Fanla bara / Tj (40 °C ortam) | ~64 °C / ~67 °C |
| Fansız güvenli sürekli akım | ~11–12 A rms |

Takımın ölçümüne göre yarışta nominal ~6 A; bu yükte fan gerekmez. Fan termostatlıdır: bara > 45 °C veya 1 s ortalama akım > 12 A olunca açılır, < 40 °C ve akım düşük olunca en az 10 s sonra kapanır. Bara NTC'si kopuk okunursa (< −35 °C) fan sürekli açılır ve akım 12 A ile sınırlanır (SIL T18).

### DC link (SPICE, kondansatör başına)

| Faz akımı | Ripple | Çekirdek ısınması, fanla / fansız | Bara dalgalanması (1 µs süzülmüş) |
|---|---|---|---|
| 6 A rms (nominal) | 0.87 A | 0.9 / 2 K | 0.22 V p-p |
| 20 A rms (motor etiketi) | 2.89 A | 10 / 28 K | 0.73 V p-p |
| 21.2 A rms (30 A tepe sürekli) | 3.07 A | 11.3 / 31 K | 0.77 V p-p |
| 28.3 A rms (40 A tepe, ≤ 30 s) | 4.09 A | 20 / 55 K (kısa süreli) | 1.03 V p-p |

Varsayımlar: ESR 0.10 Ω (20 kHz), Rth fanla 12 K/W, doğal taşınımda 33 K/W. Ölçüt: sürekli çalışmada ≤ 20 K. **Uzun süre 20 A'de fansız çalışma kondansatörler için de uygun değildir.**

## 5. Kart değişiklikleri

- U4–U6: IR2110S (SOIC-16W). VDD = 3.3 V (lojik eşiği 3.3 V ile uyumlu), VSS = GND, HIN/LIN 10k pull-down, VCC 1 µF + 100 nF, VDD 100 nF.
- Bootstrap: ES1D + 2.2 µF/25 V.
- Gate: 10 Ω açma; 1N4148W (SOD-123) + 2.2 Ω kapama; 10k G–S.
- Snubber: her fazda 2.2 Ω 1206 + 2.2 nF/100 V 1206, faz düğümü ile şönt üst ucu arasında, takılı.
- C1–C4: 470 µF/100 V 105 °C, Ø16 × 31.5 mm, P 7.5 mm.
- Akım kuvvetlendiricisi geri besleme dirençleri 6.2k → 4.7k.
- U12: 74HC08 → 74HC00; SD_HW 10k pull-up, DRV_EN_MCU 10k pull-down.
- Fan sürücüsü: J15 (2 pin), AO3400A, 100 Ω gate, 100k pull-down, 1N4148W serbest geçiş diyotu; PD15.
- J6 (2 pin): bara üzerindeki M3 halka NTC (10k B3950). Kart üzerindeki TH1 takılmaz (DNP).
- Yeniden yönlendirme: Freerouting, DRC **0 hata, 0 bağlantısız**; 6 kozmetik silk uyarısı (16 mm kondansatörün "+" işareti bootstrap diyotunun çerçevesine değiyor, üretime etkisi yok).
- Yönlendirme sonrası elle düzeltmeler: HALL1 yolundaki gereksiz via çifti kaldırıldı (boşluk ihlali), SHA_N'de 0.5 mm açık uç kısaltıldı, MCU altındaki GND adası ana döküme bir via ile bağlandı (`stitch_gnd.py` artık bunu kendisi yapıyor).
- Üretim betiği hataları da düzeltildi: `fab_prep.py` kart genişliğini 140 mm sanıyordu; bu yüzden sağ kenardaki konnektör etiketleri (HALL, GAZ/FREN, ESTOP, CAN, UART, I2C) rev 0.3'te hiç basılmıyordu. Artık basılıyor; FAN ve NTC etiketleri eklendi.

## 6. Tezgâh doğrulama planı (ilk kart)

1. MOSFET'siz: HO/LO dalga şekli, HIN/LIN arası 400 ns, MCU reset'teyken (SWD ile tutulu) iki çıkış da düşük, SD_HW yüksek.
2. 12 V, motorsuz: SW düğümü çınlaması; snubber direnci sıcaklığı.
3. Akım ölçümü: bilinen yükle 23.5 mV/A, ofset 1.65 V.
4. Isıl: bara NTC'si + bir termokupl kondansatör gövdesine. Fren yüklü motorla 10 A, 15 A, 20 A rms, her biri 10 dk, fan açık ve kapalı. Hedef: bara < 80 °C, kondansatör gövdesi ortam + 15 K'den az.
5. Ölçülen bara Rth ile §4'teki tahmin karşılaştırılır; MC_I_CONT ve fan eşikleri buna göre ayarlanır.

## 7. Bütün testler (2026-12-06)

| Test | Sonuç |
|---|---|
| Protokol birim testleri | 612 / 612 |
| Birim testleri (NTC, hall kaydı, araç kontrolcüsü) | 23 / 23 |
| SIL sürüş senaryoları (T01–T18) | 49 / 49 |
| C ↔ Python çapraz protokol testi | OK |
| SPICE (akım ölçümü, ESTOP, bootstrap, bölücü, DC link, anahtarlama) | 42 / 42 |
| Firmware derleme: sürücü (F407) / araç (F103) | 19.9 kB / 6.3 kB, hatasız |
| Şema doğrulama (verify.py) | Geçti, 269 parça (11 hata ayıklama test noktası dahil) |
| DRC | 0 hata, 0 bağlantısız, 6 kozmetik uyarı |

## 8. Maliyet etkisi

5 kart için ~472 USD → **~526 USD** (~22 100 TL, kur 42). Fark: IR2110S, 470 µF kondansatörler, 2 oz PCB, fan ve halka NTC.

## 9. Açık kalan riskler

- Isıl sayılar tahmindir. İlk kartta §6 ölçülmeden sürekli 20 A'e çıkılmamalı.
- Genel amaçlı 470 µF kondansatörlerin ESR'si bilinmiyor; alınan markanın datasheet'i kontrol edilmeli, low-ESR seri tercih edilmeli.
- 2 oz bakırda üreticinin en ince yol/aralık değeri (0.2 mm) teyit edilmeli; bazı üreticiler 2 oz için 0.25 mm ister.
- Motor parametreleri (R, L, akı) tahmin; eğim sonuçları ölçülen değerlerle yeniden hesaplanmalı.
- Sürekli %5 eğim motorun sınırında; bu bir sürücü sorunu değil.

## Kaynaklar

- Infineon IR2110(S) datasheet, PD60147: pin dizilimi (s. 4), IO± 2.0 A min / 2.5 A tipik, ton/toff 120/94 ns, VDD 3.3–20 V lojik.
- Infineon IR2104(S) datasheet: IO+ 0.21 A / IO− 0.36 A tipik, dahili 520 ns dead-time.
- Infineon IRFB4110 datasheet: Qg, Qgs, Qgd, Vgs(th) 2.0–4.0 V, Rds(on).
- Tedarik: direnc.net (IR2110S, 39.70 TL), Özdisan (IR2184S, 2500 adetlik minimum sipariş), tunelkom ve Karaköy satıcıları (470 µF/100 V 16×31.5 mm). Bağlantılar [TEDARIK.md](TEDARIK.md)'de.
