# Akım ölçümü

## Hedefler

- Alçak taraf şönt ölçümünün avantajını ve sınırını bilmek.
- Kelvin bağlantısının neden zorunlu olduğunu açıklamak.
- Fark kuvvetlendiricisinin çıkışını hesaplamak ve ADC değerini ampere çevirmek.

## Kavram: neden akım ölçüyoruz?

FOC (Bölüm 11) bir **akım denetleyicisidir**: motorun torku akımla orantılıdır, yani torku
denetlemek akımı denetlemek demektir. Ayrıca bütün korumaların (aşırı akım, I²t) temeli akım
ölçümüdür. Ölçüm yanlışsa motor yanlış döner; ölçüm gecikirse koruma geç kalır.

Üç yaygın yöntem var:

| Yöntem | Artı | Eksi |
|---|---|---|
| Hall etkili akım sensörü | Yalıtımlı, kayıpsız | Pahalı, sıcaklıkla kayar, büyük |
| Faz hattında şönt | Akımı her an görür | Ortak mod gerilimi 0–48 V arası zıplar: özel kuvvetlendirici gerekir |
| **Alçak taraf şönt** (bu kart) | Ortak mod ≈ 0 V, ucuz op-amp yeter | Akımı yalnızca alt MOSFET iletirken görür |

Biz üçüncüsünü seçtik ve "yalnızca alt MOSFET iletirken" kısıtını ADC zamanlamasıyla (Bölüm 10)
çözdük.

## Devre

![Faz A akım kuvvetlendiricisi (öğretim çizimi). Kazanç 4.7k / 1k = 4.7.](../img/f03_akim_olcum.png)

Bu bir **fark kuvvetlendiricisidir**. Dört direnç eşit oranlıysa ($R_2/R_1$ = 4.7k/1k):

$$V_{çıkış} = V_{REF} + \frac{R_2}{R_1}(V_P - V_N) = 1.65\ \text{V} + 4.7\,(V_P - V_N)$$

- $V_P$: şöntün **MOSFET tarafı** (SRC_A), Kelvin hattı SHA_P üzerinden.
- $V_N$: şöntün **GND tarafı**, Kelvin hattı SHA_N üzerinden.
- $V_{REF}$ = 1.65 V: 3.3 V'u 10k/10k ile ikiye bölüp ikinci TLV9062'nin boş yarısıyla tamponlayan
  referans. Çıkış 0 A'de orta noktada durur, böylece hem pozitif hem negatif akım ölçülür.

**Akımın yönü ve işaret:** Akım motora doğru akarken (pozitif faz akımı) alt MOSFET iletimdeyse,
akım GND'den şönte, şöntten yukarı MOSFET'e doğru akar. Yani SRC_A, GND'nin **altına** iner:
$V_P - V_N < 0$, çıkış 1.65 V'un altına düşer.

$$V_{çıkış} = 1.65\ \text{V} - 23.5\ \text{mV/A} \cdot I_{faz}$$

Yazılım bunu tersine çevirir: `ia = (ofset − v) · k`. Burada $k = 1/0.0235$ = 42.55 A/V'tur.

![Kuvvetlendirici çıkışı ile faz akımı ilişkisi. Ölçüm aralığı ±66 A; donanım koruması tek yönde ~−59.5 A'de keser.](../img/f09_olcum_egrisi.png)

## Filtreler

| Parça | Nerede | Kesim frekansı | Görevi |
|---|---|---|---|
| 1 nF | İki giriş arasında (ISA_P–ISA_N) | $1/(2\pi \cdot 2\text{k} \cdot 1\text{n})$ ≈ 80 kHz | Anahtarlama sivrilerini fark modunda süzer |
| 47 pF | Geri besleme direncine paralel | $1/(2\pi \cdot 4.7\text{k} \cdot 47\text{p})$ ≈ 720 kHz | Op-amp kararlılığı ve RF gürültüsü |

80 kHz, 20 kHz PWM'in 4 katıdır: anahtarlama gürültüsünü bastırır ama akım değişimini fazla
geciktirmez (gecikme ~2 µs).

## Kelvin bağlantısı

5 mΩ şöntte 20 A için yalnızca 100 mV oluşur. Şöntü ana GND bakırına bağlayan yolun kendisi de
direnç taşır: 0.5 mΩ'luk bir bakır parçası bile ölçüme %10 hata ekler. Ayrıca anahtarlama
akımının geçtiği bakırda $L \cdot di/dt$ gerilimleri vardır.

Çözüm **Kelvin (4 telli) bağlantıdır**: ölçüm hatları (SHA_P, SHA_N) doğrudan **şönt pedlerinin
iç kenarından** alınır ve güç akımının geçmediği ayrı, ince, yan yana iki yol olarak
kuvvetlendiriciye gider.

**Bu kartta:**

- Şönt pedleri ile ölçüm hatları KiCad'de **net-tie** parçalarıyla ayrılmıştır. Böylece yazılım
  (DRC) güç bakırı ile ölçüm hattını yanlışlıkla birleştiremez.
- SHx_P / SHx_N ve ISx_P / ISx_N hatları **0.25 mm yol / 0.2 mm aralıkla bitişik çift**
  olarak çizilmiştir (`pair_route.py`).
- **Neden bitişik çift?** İki hat arasındaki alan ne kadar küçükse, dışarıdaki değişken manyetik
  alanın bu döngüde indüklediği gerilim o kadar küçük olur. Bu gerilim iki hatta **eşit** biner
  (ortak mod) ve fark kuvvetlendiricisi onu reddeder. Hatlar ayrı yollardan gitseydi döngü
  büyük olurdu ve gürültü doğrudan fark sinyaline eklenirdi.

<div class="note">
Bu iyileştirme dış inceleme sırasında gelen bir öneriyle yapıldı
(<code>REV031_ANALIZ.md</code> §10). İlk yönlendirmede P ve N hatları farklı yollardan
gidiyordu. Hatlar artık bitişik çift olarak kilitli, Freerouting onlara dokunmuyor.
</div>

## Ortak mod reddi ve direnç toleransı

Fark kuvvetlendiricisinin ortak mod gerilimini (iki girişe birlikte binen gerilim) ne kadar iyi
reddettiği, dört direncin oranlarının ne kadar eşit olduğuna bağlıdır. %1'lik dirençlerle
ortak mod reddi kabaca 40 dB civarındadır. Bunun anlamı: iki hatta birlikte 100 mV gürültü
binerse çıkışa ~1 mV ≈ 0.04 A hata gelir. Kabul edilebilir. 0.1%'lik dirençle bu 10 kat
iyileşir (BOM notunda yazıyor).

## Hesap örneği: ADC'den ampere

Kuvvetlendirici çıkışı 1.180 V okunuyor, ofset kalibrasyonu 1.652 V bulmuş:

$$I = \frac{1.652 - 1.180}{0.0235} = \frac{0.472}{0.0235} = 20.1\ \text{A}\ \text{(motora doğru)}$$

**Çözünürlük:** Bir ADC basamağı 0.806 mV, yani $0.806 / 23.5 = 0.034\ \text{A}$ = 34 mA.

**Aralık:** ADC'nin kenarlarına 0.1 V pay bırakarak: $(1.65 - 0.1)/0.0235 = 66\ \text{A}$.

**Op-amp girişindeki gerilim:** + girişte $V_P$ ile $V_{REF}$ arasında 1k/4.7k bölücü var:
$1.65 \cdot 1/5.7 ≈ 0.29\ \text{V}$. TLV9062 rail-to-rail girişli olduğu için bu sorun değildir.

## Kendini sına

1. Kuvvetlendirici çıkışı 2.12 V okunuyorsa (ofset 1.65 V) akım kaç amper ve hangi yöndedir?
2. Kazancı 4.7 yerine 10 yapsaydık ölçüm aralığı kaç ampere düşerdi? 40 A tepe için yeterli olur
   muydu?
3. Kelvin bağlantısı olmasaydı ve şönt ile GND arasında 0.5 mΩ bakır olsaydı, 20 A'de ölçüm
   hatası yüzde kaç olurdu?
4. 1 nF filtre kondansatörünü 10 nF yapsaydık ne kazanır, ne kaybederdik?
5. VREF neden doğrudan 10k/10k bölücüden değil, bir op-amp tamponundan geliyor?

## Tezgâhta

- Kart enerjili, motor bağlı değil: TP6, TP7, TP8 (ISA/ISB/ISC_OUT) ve TP9 (VREF_IS) ≈ 1.65 V
  olmalı. Aralarındaki fark birkaç mV'u geçmemeli.
- Laboratuvar güç kaynağıyla bir şönte bilinen bir DC akım (ör. 5 A) geçir. Çıkış
  $1.65 \mp 0.1175$ V olmalı. Kazancı böylece doğrulayabilirsin.
