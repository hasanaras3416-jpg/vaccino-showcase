# Yarım köprü ve üç fazlı evirici

## Hedefler

- Bir yarım köprünün çıkışında PWM ile ortalama gerilim üretmeyi açıklamak.
- Ölü zamanın neden gerekli olduğunu ve bu kartta nasıl ayarlandığını bilmek.
- İletim kaybını hesaplayabilmek.

## Kavram: yarım köprü

İki MOSFET'i üst üste koy: üstteki akacını +BATT'a, alttakinin kaynağını GND'ye bağla. Aradaki
noktaya **faz düğümü** (SW) denir ve motor kablosu buraya bağlanır.

- Üst açık, alt kapalı → SW = +48 V.
- Üst kapalı, alt açık → SW = 0 V.
- **İkisi birden açık → +48 V ile GND arasında kısa devre (shoot-through).** Yüzlerce amper
  akar, MOSFET'ler saniyenin binde biri içinde yanabilir.
- İkisi birden kapalı → SW'yi motor akımı belirler: akım hangi yöndeyse o taraftaki gövde
  diyotu iletir.

Bu iki durum arasında saniyede 20 000 kez gidip gelirsek ve üstün açık kaldığı oran **D**
(görev oranı, duty) ise, SW'nin **ortalama** gerilimi:

$$\overline{V_{SW}} = D \cdot V_{bus}$$

Motor sargısı bir bobin olduğu için bu darbeleri "ortalar": akım neredeyse düzgün kalır, sadece
küçük bir dalgalanma (ripple) olur. Yani PWM ile **ayarlanabilir bir gerilim kaynağı** elde
ettik.

## Üç fazlı evirici

Üç yarım köprü yan yana konunca üç fazlı evirici olur. Her fazın görev oranı ayrı ayarlanır.
Motoru döndüren şey üç faz düğümü arasındaki **farklardır**.

![Üç yarım köprü (öğretim çizimi). Her alt MOSFET'in altında akım ölçüm şöntü var.](../img/f01_evirici.png)

**Bu kartta:** Her fazda bir üst + bir alt IRFB4110 var. Şöntler alt MOSFET'in kaynağı ile GND
arasındadır (**alçak taraf akım ölçümü**). Bunun bir sonucu var: şöntten akım ancak **alt
MOSFET iletirken** geçer. Bu yüzden ADC'yi tam o anda örneklememiz gerekir (Bölüm 10).

## Ölü zaman (dead time)

MOSFET'ler anında açılıp kapanmaz. Kapatma komutu verildikten sonra MOSFET'in gerçekten
kapanması onlarca, bazen yüz ns'den fazla sürer. Üst MOSFET'i kapatıp **aynı anda** alt
MOSFET'i açarsak, kısa bir süre ikisi birden iletir: shoot-through.

Çözüm: birini kapattıktan sonra diğerini açmadan önce **bir süre beklemek**. Bu bekleme süresine
ölü zaman denir. Bu sürede ikisi de kapalıdır ve motor akımı gövde diyotundan akar.

![TIM1 sayacı, HIN/LIN sinyalleri ve faz düğümü gerilimi. Ölü zaman görünsün diye abartılı çizildi.](../img/f06_pwm.png)

**Bu kartta:** IR2110S'in **kendi içinde ölü zaman üretmez**: HIN ve LIN girişleri birbirinden
bağımsızdır. Ölü zamanı MCU'nun TIM1 zamanlayıcısı üretir:

$$t_{DT} = DTG \cdot t_{DTS} = 67 \cdot \frac{1}{168\ \text{MHz}} = 67 \cdot 5.95\ \text{ns} = 399\ \text{ns}$$

Neden 400 ns? IRFB4110'un kapanma gecikmesi + düşme süresi, kapı direnciyle birlikte
~100–150 ns civarındadır. IR2110S'in iki kanal arasındaki gecikme farkı da birkaç on ns'dir.
400 ns, bunların iki-üç katı güvenli bir paydır. Daha uzun ölü zaman güvenli ama kayıplıdır
(diyot daha uzun iletir) ve düşük hızda akım dalga biçimini bozar.

<div class="warn">
<b>Dikkat:</b> HIN ve LIN girişlerinde 10 kΩ'luk aşağı çekme dirençleri var. MCU resetteyken
veya yazılım yüklenirken pinler yüzer kalır; bu dirençler girişleri 0'da tutar ve hiçbir MOSFET
açılmaz. Ayrıca MCU açılışta <code>DRV_EN_MCU</code>'yu 0 tutar, bu da SD_HW'yi 1 yapar ve üç
sürücüyü kapalı tutar (Bölüm 8). Yani güvenlik iki katmanlı.
</div>

## Görev oranı sınırı

Yazılım görev oranını **0.02 ile 0.97** arasında tutar. Neden %100'e çıkmıyoruz?

1. **Bootstrap** (Bölüm 5): üst MOSFET'in sürücüsü, alt MOSFET iletirken dolan bir kondansatörden
   beslenir. Alt MOSFET hiç iletmezse kondansatör boşalır.
2. **Akım ölçümü** (Bölüm 10): şöntten ancak alt MOSFET iletirken akım geçer. %97 görevde alt
   MOSFET her periyotta $0.03 \cdot 50 = 1.5\ \mu s$ iletir; ölü zaman çıkınca ~1.1 µs kalır.
   ADC örneklemesi ~0.7 µs sürer, yani sığar.

## İletim kaybı

Açık bir MOSFET bir dirençtir: $P = I^2 R_{DS(on)}$. Sinüs akımda her fazın akımı her an ya üst
ya alt MOSFET'ten geçer, yani bir faz için iletim kaybı ≈ $I_{rms}^2 \cdot R_{DS(on)}$.

## Hesap örneği: 20 A'de iletim kaybı

Faz akımı 20 A rms, MOSFET sıcak ($R_{DS(on)}$ ≈ 5.5 mΩ):

- Bir faz: $20^2 \cdot 0.0055 = 2.2\ \text{W}$
- Üç faz: $3 \cdot 2.2 = 6.6\ \text{W}$

`REV031_ANALIZ.md` §4'teki ~7.1 W, buna şönt ve bakır yolların payını da ekler. Yarış ortalaması
6 A'de aynı hesap: $3 \cdot 36 \cdot 0.0055 = 0.6\ \text{W}$. Kayıp **akımın karesiyle** artar:
akım 3 kat azalınca kayıp 9 kat azalır. Eco-marathon için bu çok iyi bir haber.

**Ölü zaman kaybı (kaba hesap):** Diyot ~0.9 V düşürür, her periyotta iki ölü zaman vardır:
$P ≈ 0.9 \cdot 20 \cdot 2 \cdot 400\text{n} \cdot 20\text{k} = 0.29\ \text{W}$ faz başına.

## Kendini sına

1. Görev oranı 0.30 ve bara 48 V ise faz düğümünün ortalama gerilimi nedir?
2. Ölü zaman sırasında motor akımı pozitifse (motora doğru), hangi MOSFET'in gövde diyotu
   iletir? SW gerilimi ne olur?
3. DTG = 100 olsaydı ölü zaman kaç ns olurdu? (Not: DTG < 128 iken formül aynı.)
4. 30 A rms'de üç fazın iletim kaybı yaklaşık kaç W olur? 20 A'ye göre oranı nedir?
5. IR2110S yerine içinde ölü zaman üreten bir sürücü (ör. IR2104S) kullansaydık neyi kaybederdik,
   neyi kazanırdık?

## Tezgâhta

- **Motorsuz ve düşük gerilimle** (12–15 V, akım sınırlı güç kaynağı) PWM'i başlat. Osiloskopla
  bir fazın HIN ve LIN'ini aynı anda izle: ikisinin hiçbir zaman birlikte yüksek olmadığını ve
  aralarında ~400 ns boşluk olduğunu gör.
- Faz düğümünü (SW_A) GND'ye göre ölç: 0 ile bara gerilimi arasında kare dalga görmelisin.
