# Kapı sürme ve bootstrap

## Hedefler

- Üst MOSFET'i sürmenin neden zor olduğunu açıklamak.
- Bootstrap devresinin çalışma ilkesini çizerek anlatmak.
- Kapı dirençlerinin anahtarlama hızına etkisini bilmek.

## Kavram: üst MOSFET problemi

Alt MOSFET'in kaynağı GND'dedir: kapısına GND'ye göre 12 V vermek yeter. Üst MOSFET'in kaynağı
ise **faz düğümüne** bağlıdır ve faz düğümü 0 ile 48 V arasında gidip gelir. Üst MOSFET'i açık
tutmak için kapısının **kaynağına göre** +12 V olması gerekir, yani faz 48 V'tayken kapı
**60 V**'ta olmalıdır.

Bunun için faz düğümüyle birlikte "yüzen" bir 12 V kaynağa ihtiyaç var. En ucuz çözüm
**bootstrap**'tır.

## Bootstrap nasıl çalışır?

![Faz A yarım köprüsü (öğretim çizimi). VB–VS arasındaki 2.2 µF bootstrap kondansatörü üst sürücünün yüzen beslemesidir.](../img/f02_yarim_kopru.png)

1. **Alt MOSFET açık** → faz düğümü (VS) ≈ 0 V. Bootstrap kondansatörünün alt ucu GND'de, üst ucu
   ES1D diyotu üzerinden +12 V'a bağlı. Kondansatör ~12 V'a dolar.
2. **Alt kapanır, üst açılır** → VS 48 V'a çıkar. Kondansatör de onunla birlikte yükselir: üst
   ucu (VB) ≈ 48 + 12 = 60 V olur. ES1D artık ters kutuplanmıştır (60 V > 12 V) ve kapanır;
   kondansatör +12V hattından ayrılır.
3. IR2110S'in yüksek taraf çıkışı (HO), VB'den beslenir ve kapıya VS'ye göre ~12 V verir.
4. Üst MOSFET açık kaldıkça kondansatör yavaşça boşalır (sürücünün kendi akımı + sızıntılar).
   Alt MOSFET tekrar açılınca yeniden dolar.

Bu yüzden ES1D **en az 60 V + pay** dayanmalı (ES1D: 200 V) ve **hızlı** olmalıdır (ES1D:
ultra hızlı toparlanma). Yavaş bir diyot, her anahtarlamada +12V hattına akım darbesi geri
gönderir.

## Kondansatör ne kadar büyük olmalı?

Üst MOSFET'i her açışta kondansatörden $Q_g$ kadar yük çekilir. Kondansatördeki gerilim düşüşü:

$$\Delta V = \frac{Q_g}{C}$$

Kural: $\Delta V$ birkaç yüz mV'u geçmesin, kapı gerilimi hiçbir zaman ~10 V'un altına inmesin.

![VB − VS gerilimi: her açılışta küçük bir düşüş, alt MOSFET iletirken yeniden dolum.](../img/f10_bootstrap.png)

## Bu kartta

| Parça | Değer | Neden |
|---|---|---|
| Bootstrap C | 2.2 µF / 25 V X7R | 12 V'ta etkin kapasite ~1.2 µF (DC bias etkisi) |
| Bootstrap diyot | ES1D (200 V, hızlı) | 60 V'a dayanmalı, hızlı kapanmalı |
| Açma kapı direnci | 10 Ω | Açılış hızını sınırlar: daha az çınlama ve EMI |
| Kapatma yolu | 1N4148W + 2.2 Ω | Kapanış hızlı olsun diye, 10 Ω'u köprüler |
| G–S direnci | 10 kΩ | Sürücü yokken kapıyı kapalı tutar |
| IR2110S VCC | +12V (12.36 V) | Alt sürücünün ve bootstrap'ın beslemesi |
| IR2110S VDD | +3V3 | Lojik girişler 3.3 V uyumlu |

**Neden açma yavaş, kapama hızlı?** İki sebep:

1. Kapanış yavaş olursa MOSFET uzun süre yarı açık kalır ve ısınır.
2. Açılış biraz yavaş olursa karşı MOSFET'in gövde diyotunun ters toparlanma akımı küçülür ve
   çınlama azalır. Hızlı kapanış, ölü zamanın içinde MOSFET'in gerçekten kapanmasını da garanti
   eder.

<div class="note">
<b>X7R DC bias etkisi:</b> Seramik kondansatörlerin kapasitesi üzerlerindeki DC gerilim arttıkça
düşer. 25 V'luk 2.2 µF X7R, 12 V'ta etiket değerinin yarısı kadar kapasite gösterebilir. Hesapta
1.2 µF almamızın sebebi bu. Daha yüksek gerilimli (50 V) bir kondansatör bu etkiyi azaltır.
</div>

## Hesap örneği: bootstrap düşüşü ve kapı sürme gücü

**Düşüş:** $\Delta V = 140\text{n} / 1.2\mu = 0.117\ \text{V}$. Kondansatör 12 V'tan 11.9 V'a iner.
SPICE benzetimi en kötü durumda bile VB−VS'nin 12.15 V'un altına inmediğini gösterdi
(`sim/spice/results.md`). IRFB4110 10 V'ta tam açıktır: pay rahat.

**Kapı sürme gücü:** Her MOSFET her periyotta bir kez dolup boşalır.

$$P_{kapı} = Q_g \cdot V_{CC} \cdot f = 140\text{n} \cdot 12 \cdot 20\text{k} = 34\ \text{mW}$$

Altı MOSFET için ~0.2 W. +12V hattından çekilen ortalama akım:
$6 \cdot 140\text{n} \cdot 20\text{k} = 17\ \text{mA}$. Az, ama +12V'un toplam bütçesinde sayılır
(Bölüm 9).

**Açılış süresinin kaba tahmini:** MOSFET'in açılması sırasında kapı gerilimi Miller platosunda
(~5 V) bir süre sabit kalır. Bu sırada kapıya akan akım
$(12 - 5) / (10 + \text{iç dirençler} ≈ 13\ \Omega) ≈ 0.55\ \text{A}$. IRFB4110'un Miller yükü
$Q_{gd}$ ≈ 43 nC olduğundan geçiş $43\text{n}/0.55 ≈ 80\ \text{ns}$ sürer. Kapanışta 2.2 Ω'luk yol
sayesinde bu süre yaklaşık yarıya iner. (Değerler datasheet tipik değerlerinden kaba tahmindir.)

## Kendini sına

1. Üst MOSFET açıkken VB'nin GND'ye göre gerilimi kaç volttur?
2. ES1D yerine 1N4007 (yavaş, 1000 V) kullansak ne olur?
3. Bootstrap kondansatörü 2.2 µF yerine 220 nF (etkin ~150 nF) olsaydı ΔV ne olurdu? Sorun olur mu?
4. Kapı direncini 10 Ω'dan 47 Ω'a çıkarırsak çınlama ve kayıp nasıl değişir?
5. Motor dururken bir süre %100 görev oranıyla (sürekli üst açık) çalışmak istesek ne olurdu?

## Tezgâhta

- Diferansiyel prob yoksa yüksek tarafı **ölçme**: osiloskop GND klipsini faz düğümüne bağlamak
  osiloskobun toprağı üzerinden kısa devre yapar.
- Alt MOSFET'in G–S gerilimini (GND referanslı, güvenli) ölç: ~12 V darbeler görmelisin. Darbe
  tepesinin düz olduğuna ve aşımın 15 V'u geçmediğine bak.
