# Donanım korumaları

## Hedefler

- Yazılımdan bağımsız korumanın neden gerekli olduğunu açıklamak.
- LM393 eşiklerini hesaplamak.
- 74HC00 mantığını doğruluk tablosuyla çözmek.
- ESTOP zincirinin "arızada güvenli" (fail-safe) tasarımını anlatmak.

## Kavram: savunma katmanları

Yazılım hata yapabilir: sonsuz döngüye girebilir, bir kesme kaçırabilir, yanlış derlenmiş
olabilir. Bir kısa devrede akım mikrosaniyeler içinde yüzlerce ampere çıkar. Bu yüzden en
tehlikeli durumlar **iki katmanda** korunur:

| Katman | Ne yapar | Tepki süresi |
|---|---|---|
| 1. Yazılım | Her PWM periyodunda akımı ölçer, 52 A'de köprüyü kapatır | ≤ 50 µs |
| 2. Donanım | LM393 + 74HC00, ~60 A'de veya ESTOP'ta sürücüleri kapatır | ~1–2 µs, CPU'dan bağımsız |

Donanım eşiği yazılımınkinden **yüksektir** (59.5 A > 52 A). Normalde yazılım önce davranır;
donanım yalnızca yazılım bir şekilde başaramazsa devreye girer.

## Devre

![Koruma mantığı (öğretim çizimi). Açık kolektör karşılaştırıcılar OCP_N'de birleşir, üç NAND kapısı SD_HW ve BRK_N'yi üretir.](../img/f04_koruma_lojigi.png)

### Karşılaştırıcılar (2× LM393)

Dört karşılaştırıcı var. Her birinin çıkışı açık kolektördür ve hepsi OCP_N hattında birleşir
(10 kΩ ile +3V3'e çekili, 100 pF filtre):

| Karşılaştırıcı | (−) girişi | (+) girişi (eşik) | Tetiklenir |
|---|---|---|---|
| 1 | ISA_OUT | OCP_TH = 3.05 V | ISA_OUT > 3.05 V |
| 2 | ISB_OUT | OCP_TH | ISB_OUT > 3.05 V |
| 3 | ISC_OUT | OCP_TH | ISC_OUT > 3.05 V |
| 4 | VBUS_SENSE | OV_TH = 2.79 V | Bara > 57.5 V |

**Eşikler** +3.3VA'dan bölücülerle üretilir:

$$OCP_{TH} = 3.3 \cdot \frac{12\text{k}}{1\text{k} + 12\text{k}} = 3.05\ \text{V} \qquad
I_{tetik} = \frac{3.05 - 1.65}{0.0235} = 59.6\ \text{A}$$

$$OV_{TH} = 3.3 \cdot \frac{8.2\text{k}}{1.5\text{k} + 8.2\text{k}} = 2.79\ \text{V} \qquad
V_{bus,tetik} = 2.79 \cdot 20.61 = 57.5\ \text{V}$$

**Neden tek yön?** Akım koruması yalnızca kuvvetlendirici çıkışı **yükseldiğinde** tetiklenir.
Bu, akımın şöntte MOSFET'ten GND'ye doğru aktığı yöndür. İki tehlikeli durum bu yönde olur:

1. **Shoot-through** (üst ve alt birlikte açık): akım +BATT'tan üst ve alt MOSFET'ten geçip şönt
   üzerinden GND'ye akar.
2. **Motordan geri gelen büyük akım:** sert rejeneratif frenleme veya faz kablosunun +BATT'a kısa
   devresi (alt MOSFET iletirken).

Ters yöndeki aşırı akımı (motora doğru, çıkış 0 V'a gider) yazılımın 52 A koruması yakalar.

<div class="note">
<b>Neden LM393 5 V ile besleniyor?</b> LM393'ün giriş ortak mod aralığı $V_{CC} - 1.5$ V'a
kadardır. 3.3 V beslemede girişler en fazla 1.8 V'u görebilirdi; 3.05 V'luk eşik çalışmazdı. 5 V
beslemede sınır 3.5 V olur. Çıkış açık kolektör olduğu için +3V3'e çekilir ve MCU ile 74HC00
3.3 V seviyesini görür.
</div>

### NAND mantığı (74HC00)

Üç kapı kullanılır:

$$BRK = \overline{ESTOP\_OK \cdot OCP\_N}$$
$$BRK\_N = \overline{BRK \cdot BRK} = ESTOP\_OK \cdot OCP\_N$$
$$SD\_HW = \overline{BRK\_N \cdot DRV\_EN} = \overline{ESTOP\_OK \cdot OCP\_N \cdot DRV\_EN}$$

**Doğruluk tablosu** (1 = yüksek):

| ESTOP_OK | OCP_N | DRV_EN_MCU | BRK_N (→ TIM1 BKIN) | SD_HW (→ IR2110S SD) | Sonuç |
|---|---|---|---|---|---|
| 1 | 1 | 1 | 1 | **0** | Sürücüler çalışır |
| 1 | 1 | 0 | 1 | 1 | Yazılım kapattı |
| 0 | x | x | 0 | 1 | ESTOP: donanım kesmesi + PWM kilidi |
| x | 0 | x | 0 | 1 | Aşırı akım / gerilim: donanım kesmesi + PWM kilidi |

IR2110S'in SD girişi **aktif yüksektir**: SD = 1 iken HO ve LO çıkışları, HIN/LIN ne olursa olsun
0'a çekilir. Sürücülerin çalışması için **üç koşulun birden** sağlanması gerekir. Herhangi biri
bozulursa sürücüler kapanır.

Aynı anda BRK_N düşer. Bu sinyal TIM1'in **break** girişine (PB12, aktif düşük) gider: TIM1 donanım
olarak MOE bitini temizler ve altı PWM çıkışını kapatır. Ayrıca OCP_N, PB14'te bir kesme
(düşen kenar) üretir ve yazılım hatayı **kilitler** (`OC_HW`). Hata, araç kontrolcüsünden
CLEAR_FAULT gelene kadar sürer.

> **İpucu:** Neden hem SD_HW hem BKIN? SD_HW sürücüleri **anında** kapatır; BKIN ise MCU'nun
> PWM'i yeniden açmasını engeller. Arıza geçince SD_HW kendiliğinden 0'a dönebilir, ama
> BKIN'in temizlediği MOE biti yazılım izin vermeden geri gelmez.

### Reset ve açılış güvenliği

DRV_EN_MCU hattında 10 kΩ'luk aşağı çekme direnci var. MCU resetteyken pin yüzer kalır, direnç onu
0'da tutar → SD_HW = 1 → sürücüler kapalı. Yazılım ofset kalibrasyonunu bitirip her şey
yolundaysa DRV_EN'i 1 yapar.

## ESTOP zinciri

ESTOP konnektörü: pin 1 +5 V, pin 2 ESTOP_IN, pin 3 GND. Pin 1 ile 2 arasına **normalde kapalı
(NC)** acil stop butonu bağlanır.

- Buton kapalı: ESTOP_IN = 5 V. 10 kΩ seri direnç ve 47 kΩ aşağı çekme ile ESTOP_OK
  $5 \cdot 47/57 = 4.1$ V olurdu; BAT54S bunu +3V3'ün bir diyot üstüne kıskaçlar. SPICE: **3.40 V**.
- Buton basıldı, **kablo koptu** veya konnektör çıktı: ESTOP_IN boşta kalır, 47 kΩ ESTOP_OK'u 0'a
  çeker → sürücüler kapanır. SPICE: 0.8 V'un altına inmesi **1.19 ms** sürer (100 nF filtre).
- Otonom bilgisayar 3.3 V lojikle sürerse: ESTOP_OK = $3.3 \cdot 47/57$ = **2.72 V**. 74HC00
  için 1 eşiği $0.7 \cdot 3.3 = 2.31$ V, yani yeterli.

Bu tasarıma **arızada güvenli** denir: kablo kopması, gevşek konnektör veya güç kaybı gibi en
olası arızaların hepsi "dur" yönünde sonuçlanır.

## Hesap örneği: OCP filtresi

OCP_N hattında 10 kΩ çekme ve 100 pF var. Karşılaştırıcı çıkışı bıraktığında hat $τ = 10\text{k}
\cdot 100\text{p} = 1\ \mu s$ zaman sabitiyle yükselir. Düşerken ise LM393 hattı doğrudan çeker,
yani **tetiklenme hızlıdır, bırakma yavaştır**. Anahtarlama anında çok kısa (< 100 ns) bir sivri
OCP_N'yi tam düşürmeye yetmez; gerçek bir aşırı akım ise yetişir.

## Kendini sına

1. ESTOP_OK = 1, OCP_N = 1, DRV_EN_MCU = 0 iken SD_HW ve BRK_N kaçtır? Sürücüler çalışır mı?
2. OCP_TH bölücüsündeki 12 kΩ yerine 10 kΩ takılırsa akım eşiği kaç ampere düşer?
3. Bara 58 V'a çıkarsa önce hangi koruma devreye girer: yazılım mı, donanım mı?
4. ESTOP butonu NO (normalde açık) tipte bağlansaydı hangi arıza fark edilmezdi?
5. Yazılım donmuşken ve PWM çıkışları rastgele bir durumdayken shoot-through olursa ne olur?
   Adım adım anlat.

## Tezgâhta

- TP10 (OCP_N) normalde **3.3 V**. 0 V görüyorsan bir karşılaştırıcı tetiklenmiş demektir:
  ISx_OUT'ları ve VBUS_SENSE'i kontrol et.
- TP11 (SD_HW): MCU sürücüleri açmadan önce **3.3 V**, açınca **0 V**.
- TP12 (ESTOP_OK): buton kapalıyken ~3.4 V. Butona bas: 0 V'a düşmeli, TP11 (SD_HW) 3.3 V'a
  çıkmalı.
- **ESTOP testi:** Motor havadayken düşük akımla döndür ve ESTOP butonuna bas. Motor hemen
  serbest kalmalı.
