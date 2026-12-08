# Yazılım korumaları

## Hedefler

- Yazılımdaki bütün sınırları ve nedenlerini bilmek.
- I²t sınırlayıcısının bütçesini hesaplamak.
- Fan termostatının mantığını açıklamak.

## Sınırlar tablosu (`mc_config.h`)

| Koruma | Değer | Davranış | Döngü |
|---|---|---|---|
| Anlık aşırı akım | 52 A (herhangi bir faz) | Köprü bir PWM periyodunda kapanır, hata kilitlenir | 20 kHz |
| Donanım aşırı akım | ~60 A (LM393) | OCP_N kesmesi, hata kilitlenir | kesme |
| Aşırı gerilim | 58 V'ta kes, 56 V'ta bırak | Histerezisli | 1 kHz |
| Düşük gerilim | 32 V'ta kes, 35 V'ta bırak | Histerezisli | 1 kHz |
| Gerilim azaltma | 38 V'tan 32 V'a doğrusal | Akım sınırı azalır | 1 kHz |
| MOSFET sıcaklığı | 85 °C'den azaltma, 105 °C'de kes | Bara NTC'si | 1 kHz |
| Motor sıcaklığı | 100 °C'den azaltma, 125 °C'de kes | Motor NTC'si (takılıysa) | 1 kHz |
| Bara NTC'si kopuk | < −35 °C okunursa | Akım 12 A ile sınırlı, fan sürekli açık | 1 kHz |
| Faz akımı tepe | 40 A | I²t ile 30 A'e iner | 1 kHz |
| Rejeneratif akım | 15 A | | 1 kHz |
| Batarya akımı | 25 A (tahmini) | İstek orantılı küçülür | 1 kHz |
| Hız | 3300 d/dk motor | 200 d/dk içinde tork sıfıra iner | 1 kHz |
| Stall | $i_q$ > %75 sınır ve < 10 d/dk, 3 s | Hata | 1 kHz |
| İletişim kesilmesi | 200 ms DRIVE yok | Köprü kapanır | 1 kHz |
| Enable'da gaz | > binde 20 | Reddedilir | 1 kHz |
| Hall | 5 ms geçersiz kod | Hata, kilitli | 20 kHz |

**Neden 52 A?** Normal tepe 40 A. 52 A, PI aşımı ve ölçüm gürültüsü için %30 pay bırakır ama
donanımın 59.5 A'inden önce davranır.

**Neden histerezis?** Bara 58.0 V'ta kesilip 57.9 V'ta açılsaydı, rejeneratif frenleme sırasında
sürücü saniyede yüzlerce kez açılıp kapanırdı. 2 V'luk aralık bunu önler.

## I²t sınırlayıcısı

40 A kısa süreli (yokuş, kalkış) güvenlidir ama sürekli değildir. Kondansatörler, motor sargısı
ve bakır yollar dakikalar mertebesinde ısınır ve hiçbirinde sıcaklık sensörü yok. I²t
sınırlayıcı bu parçaların ısınmasını **akımın karesinin zaman integrali** ile taklit eder.

**Bütçe:** 30 A'in üstündeki $i^2$ fazlası biriktirilir:

$$B = (I_{tepe}^2 - I_{sürekli}^2) \cdot t_{artırma} = (40^2 - 30^2) \cdot 30 = 700 \cdot 30 = 21\,000\ \text{A}^2\text{s}$$

Her milisaniyede: `i2t += (i² − 30²) · 0.001`, 0 ile B arasında sınırlanır.

- Bütçenin **%80'ine** kadar sınır 40 A.
- Son %20'de sınır doğrusal olarak **30 A'e** iner.
- 30 A'in altında çalışılınca bütçe geri dolar (soğuma).

![40 A isteniyor: 24 s sonra sınır düşmeye başlıyor, 30 A'e oturuyor. İstek bırakılınca bütçe boşalıyor.](../img/f13_i2t.png)

## Hesap örneği: I²t süreleri

**Soğuk başlangıçta 40 A:** Dolma hızı $40^2 - 30^2 = 700\ \text{A}^2$/s. %80'e ulaşma:
$0.8 \cdot 21000 / 700 = 24\ \text{s}$. SIL testi T17: geri çekilme 24.8 s'de başladı. ✔

**20 A'de soğuma:** Boşalma hızı $30^2 - 20^2 = 500\ \text{A}^2$/s. Tam bütçe $21000/500 = 42\ \text{s}$'de
boşalır.

**Yarış (6 A):** Boşalma $900 - 36 = 864\ \text{A}^2$/s, tam bütçe ~24 s'de geri gelir.

Rejeneratif akım da sayılır: aynı parçaları ısıtır.

## Azaltma (derating)

Sıcaklık ve gerilim azaltması bir katsayı ile yapılır:

$$d_{sıcaklık} = \frac{T_{kes} - T}{T_{kes} - T_{azalt}} \quad (0…1 \text{ arası sınırlı})$$

Örnek: bara 95 °C. $d = (105 - 95) / (105 - 85) = 0.5$. İstenen tork yarıya iner. 105 °C'de 0
olur, hata kesmeden önce tork zaten sıfırdır. Sürücü için tork birden kesilmez, yavaşça azalır;
araç güvenliği açısından bu önemlidir.

Gerilim: $d_V = (V - 32)/(38 - 32)$. 35 V'ta $d_V = 0.5$.

## Fan termostatı

Fan (12 V, AO3400A MOSFET'iyle PD15'ten sürülür) şu durumda açılır:

- Bara > **45 °C**, **veya**
- 1 s ortalama faz akımı > **12 A** (ısı gelmeden önce erken başla), **veya**
- Bara NTC'si kopuk (bilgi yok: güvenli taraf), **veya**
- MOSFET aşırı sıcaklık hatası var.

Kapanması için **hepsi** gerekir: bara < 40 °C, ortalama akım < 8.4 A (12 A'in %70'i), en az 10 s
açık kalmış olmak. Bu histerezis ve bekleme, fanın sürekli aç-kapa yapmasını önler.

Yarışta (~6 A, bara ~50 °C altı, TAHMİN) fan büyük ihtimalle kapalı kalır: enerji tasarrufu.

## Stall

Tekerlek bir engele takılırsa motor dönmez ama tork ister. Bu durumda tüm akım tek bir fazdan
sürekli akabilir (dönme olmadığı için akım fazlar arasında paylaşılmaz) ve o fazın MOSFET'leri ile
sargısı hızla ısınır. $i_q$ sınırın %75'inden büyük ve hız 10 d/dk'nın altında 3 s sürerse
hata verilir. ENABLE bırakılınca temizlenir.

## Kendini sına

1. Soğuk motorda 35 A istenirse sınır ne zaman düşmeye başlar?
2. Bara 90 °C ve batarya 36 V. Toplam azaltma katsayısı nedir? (İpucu: ikisinin küçüğü alınır.)
3. Fan 45 °C'de açıldı, bara 2 s sonra 39 °C'ye düştü. Fan kapanır mı?
4. Bara NTC'si takılmadan araç sürülürse ne olur? Neden bu tasarım tercihi yapılmış?
5. Stall koruması 3 s yerine 0.3 s olsaydı hangi durumda sorun çıkarırdı?

## Tezgâhta

- Bara NTC'sini çıkar: telemetride sıcaklık < −35 °C, fan açık, akım sınırı 12 A görülmeli.
- Isıtıcı tabanca ile barayı 50 °C'ye ısıt (motor kapalı): fan açılmalı. Soğuyunca 40 °C altında
  ve 10 s sonra kapanmalı.
