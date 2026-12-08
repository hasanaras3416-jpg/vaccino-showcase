# Besleme zinciri

## Hedefler

- 48 V'tan 3.3 V'a kadar olan zinciri ve her rayın kimi beslediğini bilmek.
- Buck dönüştürücünün çalışma ilkesini açıklamak.
- Geri besleme bölücüsünden çıkış gerilimini hesaplamak.

## Zincir

```mermaid
flowchart LR
  B[+BATT 39–55 V] --> X[XL7015<br/>buck] --> V12[+12V<br/>12.36 V]
  V12 --> IR[3× IR2110S<br/>VCC + bootstrap]
  V12 --> FAN[Fan<br/>AO3400A]
  V12 --> M[MP1584<br/>buck] --> V5[+5V]
  V5 --> L[AMS1117-3.3<br/>doğrusal] --> V33[+3V3]
  V5 --> CMP[LM393, hall, ESTOP]
  V33 --> MCU[STM32F407, 74HC00,<br/>IR2110S VDD, CAN]
  V33 --> FB[ferrit boncuk] --> VA[+3.3VA<br/>TLV9062, VREF, eşikler]
```

Neden doğrudan 48 V'tan 3.3 V'a inmiyoruz? Her basamağın bir görevi var:

| Ray | Kim kullanıyor | Neden bu gerilim |
|---|---|---|
| +12V | IR2110S, bootstrap, fan | MOSFET kapısı 10–15 V ister |
| +5V | LM393, hall sensörleri, ESTOP butonu | LM393 ortak mod aralığı, hall sensörleri 5 V |
| +3V3 | MCU, lojik | STM32'nin besleme gerilimi |
| +3.3VA | Analog ölçüm | Ferritle dijital gürültüden ayrılmış temiz 3.3 V |

## Kavram: buck dönüştürücü

Doğrusal regülatör (AMS1117 gibi) fazla gerilimi ısıya çevirir: 48 V'tan 12 V'a 0.15 A çekerken
$(48-12) \cdot 0.15 = 5.4\ \text{W}$ ısı! Bu yüzden büyük gerilim düşüşlerinde **anahtarlamalı**
dönüştürücü (buck) kullanılır.

![XL7015 buck dönüştürücü (öğretim çizimi).](../img/f05_buck.png)

Buck, aslında Bölüm 4'teki yarım köprünün küçük bir kopyasıdır:

1. İç anahtar kapanır: giriş, bobin üzerinden çıkışa akım verir; bobin akımı artar.
2. İç anahtar açılır: bobin akımı kesilemez (Bölüm 2!). Akım SS310 Schottky diyotu üzerinden
   dolaşmaya devam eder; bobin akımı azalır.
3. Ortalama çıkış ≈ $D \cdot V_{giriş}$. Denetleyici, FB pinindeki gerilimi 1.25 V'ta tutacak
   şekilde D'yi ayarlar.

Verim tipik olarak %85–90'dır. Aynı 12 V / 0.15 A çıkış için girişten yalnızca
$1.8 / 0.87 / 48 ≈ 43\ \text{mA}$ çekilir.

## Hesap örneği: geri besleme bölücüleri

**XL7015** (FB = 1.25 V, 24 kΩ üst, 2.7 kΩ alt):

$$V_{out} = 1.25 \cdot \left(1 + \frac{24}{2.7}\right) = 1.25 \cdot 9.89 = 12.36\ \text{V}$$

**MP1584** (FB = 0.8 V, 210 kΩ üst, 40.2 kΩ alt):

$$V_{out} = 0.8 \cdot \left(1 + \frac{210}{40.2}\right) = 0.8 \cdot 6.22 = 4.98\ \text{V}$$

MP1584 yaklaşık 900 kHz'te anahtarlar. Yüksek frekans küçük bobin ve kondansatör demektir.

**AMS1117-3.3** doğrusaldır: 5 V'tan 3.3 V'a, ~0.1 A'de $(5-3.3) \cdot 0.1 = 0.17\ \text{W}$ ısı. Bu
küçük güçte doğrusal regülatör uygundur ve buck'ın dalgalanmasını da temizler.

## +12V bütçesi

| Tüketici | Akım |
|---|---|
| Kapı sürme (6 MOSFET, Bölüm 5) | ~17 mA |
| IR2110S sükunet akımları | birkaç mA |
| 5 V zinciri (MP1584 üzerinden, MCU vb.) | ~0.1 A |
| **Ara toplam** | **~0.15 A** |
| Fan (seçilecek fana göre) | ~0.2 A |

XL7015 datasheet'i 48 V girişte en fazla ~0.4 A yük öneriyor (`PLAN.md`). Fan açıkken pay
azalır. Fan seçilirken akımına dikkat et.

## Yalıtım notu

XL7015'in giriş pini 48 V, komşu pinleri düşük gerilimdir ve pinler arası mesafe 0.34 mm'dir.
Bu, kartın genel 0.6 mm yüksek gerilim kuralını sağlamaz. Bu yüzden `.kicad_dru` dosyasında
**yalnızca bu kılıfın içinde** geçerli bir istisna vardır (Bölüm 15). Parçanın kendi yapısından
gelen bir durumdur.

## Kendini sına

1. XL7015 bölücüsünde 24k yerine 22k takılsa çıkış kaç volt olur? IR2110S için sorun olur mu?
2. Neden +3.3VA ayrı bir ray? Ferrit boncuk ne işe yarar?
3. 48 V'tan 12 V'a doğrusal regülatörle 0.35 A çekseydik kaç W ısı oluşurdu?
4. LM393 neden +3V3 yerine +5V ile besleniyor? (İpucu: Bölüm 8.)
5. MP1584 bozulup çıkışı 12 V'a kısa devre olursa hangi parçalar tehlikeye girer?

## Tezgâhta

**İlk enerjide akım sınırlı laboratuvar güç kaynağı kullan** (Bölüm 17):

| Test noktası | Beklenen |
|---|---|
| TP1 +BATT | Kaynak gerilimi |
| TP2 +12V | 12.36 V (±%3) |
| TP3 +5V | ~4.98 V |
| TP4 +3V3 | 3.30 V |
| TP14 +3.3VA | 3.30 V |

Her rayı bir öncekinden önce kontrol et: +12V yoksa +5V'u aramanın anlamı yok.
