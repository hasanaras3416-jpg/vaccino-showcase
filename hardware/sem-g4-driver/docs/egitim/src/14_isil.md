# Isıl tasarım

## Hedefler

- MOSFET kayıplarını iletim ve anahtarlama olarak ayırmak.
- Isıl direnç ile sıcaklık artışını hesaplamak.
- Fanın neden gerektiğini sayılarla göstermek.

<div class="note">
<b>Bütün bölüm TAHMİN'dir.</b> Bara ısıl direnci ve kayıplar hesapla bulundu, ölçülmedi. İlk
tezgâh testlerinden biri bu bölümü doğrulamaktır (<code>REV031_ANALIZ.md</code> §6, madde 4).
</div>

## Kavram: ısıl Ohm yasası

Isı akışı elektrik akımına benzer:

| Elektrik | Isı |
|---|---|
| Akım (A) | Güç (W) |
| Gerilim farkı (V) | Sıcaklık farkı (K) |
| Direnç (Ω) | Isıl direnç (K/W) |

$$\Delta T = P \cdot R_{th}$$

Isı, MOSFET'in yarı iletken ekleminden (junction) kılıfa, kılıftan ısıl pede, pedden alüminyum
baraya, baradan havaya akar. Her basamak bir ısıl dirençtir; seri bağlıdırlar.

## Bu kartta

- 6 MOSFET, TO-220 kılıfta, alüminyum L baraya vidalı (aralarında yalıtkan ısıl ped).
- Baranın üzerinde M3 halka NTC (bir MOSFET vidasının altında): `TEMP_FET`.
- 12 V fan, baranın üzerine üflüyor.

| Değer (20 A rms faz, TAHMİN) | |
|---|---|
| İletim kaybı (6 FET, sıcak $R_{DS(on)}$ 5.5 mΩ) | ~7.1 W |
| Anahtarlama kaybı (IR2110S ile) | ~4.9 W |
| Toplam | ~12 W |
| Bara $R_{th}$, doğal taşınım | ~6.7 K/W |
| Bara $R_{th}$, fanla | ~2 K/W |
| Ortam | 40 °C (en kötü) |

Kayıp modeli: iletim akımın karesiyle, anahtarlama akımla doğrusal artar:

$$P(I) ≈ 7.1 \left(\frac{I}{20}\right)^2 + 4.9 \left(\frac{I}{20}\right)\ \text{W}$$

![Solda kayıp, sağda bara sıcaklığı. Fansız 20 A'de bara 105 °C kesme sınırını geçer.](../img/f12_isil.png)

## Hesap örneği: üç çalışma noktası

**20 A, fansız:** $\Delta T = 12 \cdot 6.7 = 80\ \text{K}$ → bara **120 °C**. 105 °C kesme sınırının
üstünde: **kabul edilemez**.

**20 A, fanlı:** $\Delta T = 12 \cdot 2 = 24\ \text{K}$ → bara **64 °C**. Rahat.

**6 A (yarış), fansız:** $P = 7.1 \cdot 0.09 + 4.9 \cdot 0.3 = 0.64 + 1.47 = 2.1\ \text{W}$.
$\Delta T = 2.1 \cdot 6.7 = 14\ \text{K}$ → bara **~54 °C**. Fan gerekmez.

Dikkat: düşük akımda **anahtarlama kaybı baskındır** (1.47 W'a karşı 0.64 W). Yüksek akımda
iletim kaybı baskın olur.

**Fansız güvenli sürekli akım:** Bara 85 °C'yi (azaltma başlangıcı) geçmesin:
$P \le 45 / 6.7 = 6.7\ \text{W}$. Bu, ~13 A'e karşılık gelir. Belgelerde payla "~11–12 A rms"
yazıyor.

## Bir tutarsızlık ve neden ölçmemiz gerektiği

SPICE benzetimi faz başına anahtarlama kaybını **2.48 W** buldu (ölü zamandaki diyot iletimi
dahil), yani üç fazda ~7.4 W. Yukarıdaki elle tahmin 4.9 W. Fark, iki yöntemin varsayımlarından
geliyor (MOSFET modeli, diyot toparlanması, ölü zaman). SPICE değeri doğruysa 20 A'de toplam
kayıp ~14.5 W, fanlı bara ~69 °C olur. Sonuç değişmiyor (fanla güvenli, fansız değil) ama
**tezgâh ölçümü olmadan hangisinin doğru olduğunu bilemeyiz**.

## Eklem sıcaklığı

Bara sıcaklığı MOSFET'in içindeki eklemden daha düşüktür. MOSFET başına ~2 W (20 A, fanlı) ve
eklemden baraya ~1.5 K/W (kılıf + ped, TAHMİN) ile eklem baradan ~3 K sıcaktır: ~67 °C.
IRFB4110'un sınırı 175 °C. Pay çok büyük; asıl sınır baranın ve kondansatörlerin sıcaklığıdır.

## Kondansatörler de ısınır

DC link kondansatörlerinin ömrü sıcaklıkla yarıya iner (her 10 °C'de kabaca iki kat). Bölüm 6'daki
ripple tablosu: 20 A'de fanla çekirdek +10 K, fansız +28 K. Uzun süre fansız 20 A, kondansatörler
için de uygun değil.

## Kendini sına

1. 15 A'de toplam kayıp kaç W? Fansız bara kaç °C olur?
2. Fan bozulursa 20 A'de çalışan araçta ne olur? Hangi koruma devreye girer?
3. Ortam 25 °C olsa fansız güvenli akım artar mı?
4. Düşük akımda neden anahtarlama kaybı daha önemli? PWM frekansını 20'den 15 kHz'e düşürmek
   yarışta neyi değiştirir, neyi bozar?
5. Isıl ped yerine termal macun + mika kullanılırsa $R_{th}$ nasıl değişir?

## Tezgâhta

`REV031_ANALIZ.md` §6, madde 4: Bara NTC'si + kondansatör gövdesine bir termokupl. Fren yüklü
motorla 10 A, 15 A ve 20 A rms'de her biri 10 dakika, fan açık ve kapalı. Hedef: bara < 80 °C,
kondansatör gövdesi ortam + 15 K'den az. Ölçülen $R_{th}$ ile bu bölümdeki tahmin karşılaştırılır
ve `MC_I_CONT` ile fan eşikleri buna göre ayarlanır.
