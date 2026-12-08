# Mikrodenetleyici, TIM1 ve ADC zamanlaması

## Hedefler

- 20 kHz PWM'in 168 MHz saatten nasıl üretildiğini hesaplamak.
- Merkez hizalı PWM'in avantajını açıklamak.
- ADC'nin neden sayacın tepesine yakın bir anda tetiklendiğini anlatmak.

## STM32F407 kısaca

- ARM Cortex-M4F, **168 MHz**, donanım kayan nokta birimi (FPU). FOC'daki sin/cos ve çarpmalar
  bu sayede hızlıdır.
- 8 MHz kristal → PLL: $8 / 8 \cdot 336 / 2 = 168\ \text{MHz}$.
- Üç ayrı 12 bit ADC (ADC1/2/3): üç faz akımı **aynı anda** örneklenebilir.
- **TIM1**: motor denetimi için özel zamanlayıcı. Tamamlayıcı çıkışlar, ölü zaman üreteci ve
  break girişi var.

## Pin haritası (önemli olanlar)

| Pin | Sinyal | Görev |
|---|---|---|
| PA8 / PA9 / PA10 | PWM_A/B/C (TIM1_CH1/2/3) | IR2110S HIN (üst MOSFET) |
| PE8 / PE10 / PE12 | PWMN_A/B/C (TIM1_CH1N/2N/3N) | IR2110S LIN (alt MOSFET) |
| PB12 | BRK_N (TIM1_BKIN) | Donanım break, aktif düşük |
| PB13 / PB14 | ESTOP_OK / OCP_N | Durum girişleri (OCP_N kesme üretir) |
| PD14 | DRV_EN_MCU | 74HC00 üzerinden SD_HW |
| PD15 | FAN_PWM | AO3400A üzerinden fan |
| PC0 / PC1 / PC2 | ISA/ISB/ISC_OUT | ADC1/2/3, akım |
| PA4 | VBUS_SENSE | ADC1, bara gerilimi |
| PA5 / PA6 | TEMP_FET / TEMP_MOTOR | NTC'ler |
| PB0 | VREF_IS | 1.65 V referansı (tanı) |
| PC6 / PC7 / PC8 | HALL1/2/3 | Hall girişleri |
| PB10 / PB11 | USART3 TX/RX | Araç kontrolcüsü bağlantısı |
| PB8 / PB9 | CAN1 RX/TX | Yol haritasında |
| PD12 / PD13 | LED_STATUS / LED_FAULT | Durum LED'leri |

## Merkez hizalı PWM

TIM1 **yukarı-aşağı** sayar: 0'dan ARR = 4200'e çıkar, sonra 0'a iner. Bir tam periyot
$2 \cdot 4200 = 8400$ saat vuruşudur:

$$f_{PWM} = \frac{168\ \text{MHz}}{2 \cdot 4200} = 20\ \text{kHz}$$

PWM modu 1'de çıkış, sayaç CCR değerinin **altındayken** yüksektir. Görev oranı $D$ için
$CCR = D \cdot 4200$. Sayacın dibi (0) civarında üst MOSFET açık, tepesi (4200) civarında alt
MOSFET açıktır (Bölüm 4'teki grafik).

**Neden merkez hizalı?**

1. Üç fazın darbeleri aynı merkeze (sayacın dibine) göre simetriktir. Anahtarlama anları
   periyoda yayılır; akım dalgalanması ve EMI azalır.
2. Sayacın tepesinde **üç alt MOSFET de** aynı anda iletir (görev oranı ≤ 0.97 olduğu sürece).
   Bu, üç şöntten birden akım ölçmek için en temiz andır.

**Çözünürlük:** 4200 basamak. 48 V barada bir basamak $48 / 4200 = 11.4\ \text{mV}$ gerilim adımı
demektir. Fazlasıyla yeterli.

## ADC tetiği

TIM1'in 4. kanalı (CH4) PWM üretmez, yalnızca ADC'yi tetikler:

- $CCR4 = ARR - 60 = 4140$. Sayaç 4140'ı geçince OC4REF sinyali TRGO olarak ADC'lere gider.
- Tetik anı, tepeden $60 \cdot 5.95\ \text{ns} = 357\ \text{ns}$ önce.
- ADC örnekleme süresi: 21 MHz ADC saatinde 15 döngü ≈ 0.71 µs. Yani örnekleme, tepenin
  yaklaşık ±0.36 µs çevresine yayılır. Tam alt MOSFET iletiminin ortası.
- ADC1: ISA ve VBUS, ADC2: ISB, ADC3: ISC (enjekte dizisi). Üçü aynı tetikle eşzamanlı çalışır.
- Dönüşüm bitince ADC kesmesi `mc_fast()`'ı çağırır: **20 kHz denetim döngüsü**.

```mermaid
sequenceDiagram
  participant T as TIM1 sayacı
  participant A as ADC1/2/3
  participant C as CPU (mc_fast)
  T->>A: CCR4 = 4140 (tepeden 357 ns önce) TRGO
  A->>A: örnekle (0.71 µs) + dönüştür
  A->>C: JEOS kesmesi
  C->>C: akım → Clarke/Park → PI → SVPWM
  C->>T: yeni CCR1/2/3 (önyüklemeli, bir sonraki güncellemede geçerli)
```

**Neden tam tepede değil?** Tepede anahtarlama yoktur: alt MOSFET'ler bir süredir açıktır ve
anahtarlama gürültüsü sönmüştür. Ama örnekleme 0.71 µs sürdüğü için tetiği biraz erken vermek,
örnekleme penceresini tepenin etrafına ortalar.

**Görev oranı 0.97 sınırı burada da önemli:** %97'de alt MOSFET'in açık kalma süresi 1.5 µs,
ölü zamanlar düşünce ~1.1 µs. Örnekleme penceresi (0.71 µs) hâlâ içine sığar.

## Güncelleme ve önyükleme

CCR değerleri **önyüklemeli** (preload) yazılır: yazılım yeni değeri hemen yazar, ama donanım onu
ancak bir sonraki güncelleme olayında kullanır. `RepetitionCounter = 1` ile güncelleme her
periyotta bir kez, sayacın tepesinde olur. Böylece bir PWM darbesinin ortasında görev oranı
değişmez ve yarım darbe oluşmaz.

## Break ve MOE

- **MOE** (Main Output Enable): TIM1'in altı çıkışının ana anahtarı. Açılışta 0'dır; yazılım
  köprüyü çalıştırmak istediğinde 1 yapar.
- Break girişi (BKIN, PB12) düşük olursa donanım MOE'yi anında 0'a çeker. Otomatik geri açılma
  kapalıdır: yazılım bilerek açmadıkça çıkışlar kapalı kalır.
- MOE = 0 iken çıkışlar yüksek empedanstır; HIN/LIN'deki 10 kΩ çekme dirençleri onları 0'da tutar.

## Hesap örneği: CCR'den gerilime

Bir fazın görev oranı 0.62 isteniyor: $CCR = 0.62 \cdot 4200 = 2604$. Faz düğümünün ortalaması
$0.62 \cdot 48 = 29.8\ \text{V}$. Ölü zaman bunu akım yönüne göre $±V_{bus} \cdot t_{DT} \cdot f$
kadar kaydırır: $48 \cdot 400\text{n} \cdot 20\text{k} = 0.38\ \text{V}$ (bu basit yazılımda
dengelenmiyor, PI denetleyici telafi ediyor).

## Kendini sına

1. ARR 4200 yerine 3360 olsaydı PWM frekansı kaç kHz olurdu?
2. ADC'yi sayacın dibinde (0) tetikleseydik ne ölçerdik?
3. Neden üç ayrı ADC kullanılıyor, tek ADC ile sırayla ölçülemez mi?
4. CCR değeri bir periyodun ortasında değişseydi ne olurdu?
5. Break sinyali geldikten sonra yazılım MOE'yi tekrar açmazsa ne olur? Bu iyi mi kötü mü?

## Tezgâhta

- Osiloskobun bir kanalını LIN_A'ya (IR2110S pini), diğerini bir GPIO'ya bağla (yazılımda
  `mc_fast()` başında pin set, sonunda reset eklenebilir). ADC kesmesinin LIN darbesinin
  ortasına denk geldiğini ve `mc_fast()`'ın 50 µs'nin ne kadarını kullandığını gör.
- PWM frekansını ölç: 20.00 kHz.
