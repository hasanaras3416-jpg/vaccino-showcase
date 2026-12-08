# Elektrik tazelemesi

## Hedefler

- Kartta kullanılan altı temel parçanın davranışını tek cümleyle söyleyebilmek.
- Kondansatör ve bobin için iki temel denklemi kullanabilmek.
- MOSFET'in "açık" ve "kapalı" hâlini kapı gerilimiyle ilişkilendirebilmek.

## Direnç

Ohm yasası: $V = I \cdot R$. Güç: $P = I^2 R = V^2 / R$.

**Bu kartta en önemli direnç** 5 mΩ şönttür. 20 A geçtiğinde üzerinde
$V = 20 \cdot 0.005 = 0.1\ \text{V}$ düşer. Bu gerilim küçüktür (kayıp az olsun diye), ama
kuvvetlendirilerek ölçülebilir. Harcadığı güç $P = 20^2 \cdot 0.005 = 2\ \text{W}$ olur; bu yüzden
3 W'lık 2512 kılıf seçilmiştir.

**Gerilim bölücü:** iki dirençle büyük bir gerilim küçültülür.

$$V_{çıkış} = V_{giriş} \cdot \frac{R_{alt}}{R_{üst} + R_{alt}}$$

Kartta VBUS ölçümü: 100 kΩ üstte, 5.1 kΩ altta. 48 V için
$48 \cdot 5.1 / 105.1 = 2.33\ \text{V}$. MCU'nun ADC'si en fazla 3.3 V görebilir, yani
$3.3 \cdot 105.1/5.1 = 68\ \text{V}$'a kadar ölçebiliriz.

## Kondansatör

Kondansatör **yük depolar** ve **gerilimin ani değişmesine direnir**.

$$Q = C \cdot V \qquad i = C \frac{dV}{dt}$$

İkinci denklem şunu söyler: gerilimi hızlı değiştirmek için büyük akım gerekir. Bu yüzden
kondansatör bir "gerilim yastığıdır". Kartta üç rolde görürsün:

| Rol | Örnek | Neden |
|---|---|---|
| Enerji deposu | DC link 4× 470 µF | Anahtarlama anındaki ani akımı batarya kablosu yerine kondansatör verir |
| Yerel besleme (bypass/dekuplaj) | Her entegrenin yanında 100 nF | Entegrenin kısa akım darbelerini karşılar |
| Filtre | Akım ölçümünde 1 nF | Yüksek frekanslı gürültüyü bastırır |

**Bootstrap** kondansatörü (Bölüm 5) ise taşınabilir bir pil gibi davranır: alt MOSFET
iletimdeyken dolar, üst MOSFET'i sürerken boşalır.

## Bobin (endüktans)

Bobin **akımın ani değişmesine direnir**:

$$v = L \frac{di}{dt}$$

Kondansatörün tersi gibi düşün: bobinden geçen akımı aniden kesemezsin. Kesmeye çalışırsan
gerilim yükselir. Kartta iki türlü bobinle karşılaşırsın:

1. **İstediğimiz bobinler:** XL7015 buck dönüştürücüdeki 100 µH bobin. Motor sargıları da
   bobindir (L ≈ 250 µH, TAHMİN). PWM ile motora darbe gerilim veririz ama sargı endüktansı
   sayesinde akım düzgün kalır.
2. **İstemediğimiz bobinler (parazitik):** Her bakır yol, her bacak birkaç nH endüktansa sahiptir.
   10 nH'lik bir yolda akım 40 A'den 0'a 20 ns'de değişirse:
   $v = 10\text{n} \cdot 40 / 20\text{n} = 20\ \text{V}$ fazladan gerilim! Bölüm 6'daki çınlamanın
   ve snubber'ın sebebi budur.

> **İpucu:** "Kondansatör gerilimi, bobin akımı tutar." Bu tek cümle güç elektroniğinin yarısıdır.

## Diyot

Akımı tek yönde geçirir. İleri yönde iletirken üzerinde gerilim düşer (silisyumda ~0.7 V,
Schottky'de ~0.3–0.5 V).

| Kartta | Tür | Görevi |
|---|---|---|
| ES1D | Hızlı toparlanmalı | Bootstrap şarj diyotu (200 V) |
| SS310 | Schottky, 3 A | XL7015 buck'ın serbest dolaşım diyotu |
| 1N4148W | Küçük sinyal | Kapıyı hızlı boşaltma yolu |
| BAT54S | Çift Schottky | ESTOP girişini 0…3.3 V arasına kıskaçlama |
| MOSFET gövde diyotu | MOSFET'in içinde | Ölü zamanda akımı taşır |

## MOSFET

N kanal MOSFET üç bacaklı bir anahtardır: **Kapı (G)**, **Akaç (D)**, **Kaynak (S)**.

- $V_{GS}$ ≈ 0 V → kapalı: D ile S arası açık devre (sadece µA sızıntı).
- $V_{GS}$ ≥ 10 V → tam açık: D ile S arası çok küçük bir direnç, $R_{DS(on)}$.
- Aradaki bölgede (yaklaşık 2–6 V) MOSFET **yarı açıktır** ve büyük güç harcar. Bu bölgeden
  olabildiğince hızlı geçmek istenir.

Kapı, aslında bir **kondansatördür**. MOSFET'i açmak için kapıya yük ($Q_g$) koymak, kapatmak
için geri almak gerekir. IRFB4110'da tam açmak için $Q_g$ ≈ 140 nC (10–12 V'ta, yaklaşık değer).

**IRFB4110'un önemli değerleri:**

| Parametre | Değer | Anlamı |
|---|---|---|
| $V_{DSS}$ | 100 V | Bunu aşan gerilim MOSFET'i deler. 48 V sistemde 2× pay |
| $R_{DS(on)}$ | 3.7 mΩ (25 °C), ~5.5 mΩ (sıcakta) | İletim kaybını belirler |
| $Q_g$ | ~140 nC | Kapı sürücünün ne kadar yük taşıyacağı |
| Gövde diyotu | var | D'den S'ye ters yönde akım geçirebilir |

<div class="warn">
<b>Dikkat:</b> Kapı en fazla ±20 V dayanır. Kapıyı hiç bağlamadan (yüzer bırakarak) yüksek
gerilim verirsen MOSFET kendiliğinden yarı açılabilir. Bu yüzden her kapıda G–S arası 10 kΩ
direnç vardır.
</div>

## Op-amp (işlemsel kuvvetlendirici)

İki girişi (+ ve −) ve bir çıkışı vardır. Negatif geri beslemeyle kullanıldığında iki giriş
gerilimini eşit tutmaya çalışır. Kartta TLV9062, şönt gerilimini **fark kuvvetlendiricisi**
olarak 4.7 kat büyütür (Bölüm 7). TLV9062 "rail-to-rail" bir op-amptır: çıkışı 0 V'a ve 3.3 V'a
birkaç on mV kadar yaklaşabilir.

## Karşılaştırıcı

Op-amp'a benzer ama geri besleme yoktur: (+) > (−) ise çıkış "yüksek", değilse "düşük".
LM393 **açık kolektör** çıkışlıdır: çıkış ya GND'ye çeker ya da hiçbir şey yapmaz (yüksek
empedans). Böylece dört karşılaştırıcının çıkışı tek bir hatta (OCP_N) bağlanabilir: biri bile
tetiklenirse hat 0'a çekilir. Buna **kablolu VE** (wired-AND) denir.

## Mantık kapısı: NAND

74HC00 dört adet 2 girişli NAND kapısı içerir. NAND'ın çıkışı yalnızca **iki giriş birden 1**
olduğunda 0'dır. NAND'ın iki girişi birleştirilirse **DEĞİL** (NOT) kapısı olur.

| A | B | NAND |
|---|---|---|
| 0 | 0 | 1 |
| 0 | 1 | 1 |
| 1 | 0 | 1 |
| 1 | 1 | 0 |

## Hesap örneği: VBUS çözünürlüğü

ADC 12 bittir: 0–3.3 V aralığını 4096 basamağa böler. Bir basamak
$3.3 / 4096 = 0.806\ \text{mV}$. Bölücüden geri hesaplayınca VBUS'ta bir basamak
$0.806\text{m} \cdot 20.61 = 16.6\ \text{mV}$ eder. Bataryayı 17 mV hassasiyetle görürüz; aşırı
gerilim koruması (58 V) ve düşük gerilim koruması (32 V) için fazlasıyla yeterli.

## Kendini sına

1. 5 mΩ şöntten 40 A geçerse üzerinde kaç volt düşer, kaç watt harcanır?
2. "Kondansatör ___ tutar, bobin ___ tutar." Boşlukları doldur.
3. 5 nH'lik bir yolda akım 30 A'den 0'a 15 ns'de düşerse kaç volt sıçrama oluşur?
4. MOSFET'in kapısı neden bir kondansatör gibi düşünülür? Bunun kapı sürücüye etkisi nedir?
5. LM393'ün çıkışları neden doğrudan birbirine bağlanabiliyor da TLV9062'nin çıkışları
   bağlanamıyor?

## Tezgâhta

- Multimetreyle 5 mΩ şöntü doğrudan ölçmeye çalışma: problarının direnci (~0.1–0.3 Ω) şöntten
  çok büyüktür. Şönt, akım geçirilip gerilim ölçülerek (4 telli yöntem) kontrol edilir.
- Kart enerjisizken bir MOSFET'in G–S direncini ölç: ~10 kΩ görmelisin (çekme direnci).
