# Anahtarlama, çınlama, snubber ve DC link

## Hedefler

- Anahtarlama anında neden gerilim sıçraması olduğunu açıklamak.
- RC snubber'ın nasıl çalıştığını ve kaybını hesaplamak.
- DC link kondansatörlerinin neden bu kadar büyük olduğunu anlatmak.

## Kavram: döngü endüktansı

Üst MOSFET kapandığında motor akımı aniden alt MOSFET'in diyotuna geçer. Bu akım geçişi bir
**döngü** içinde olur: DC link kondansatörü → üst MOSFET → alt MOSFET → şönt → GND → kondansatöre
geri. Bu döngünün bakır yolları, bacakları ve kondansatör içi bağlantıları birkaç on nH
endüktans oluşturur ($L_{döngü}$).

Akım bu endüktansta birkaç on ns içinde değişince $v = L \cdot di/dt$ kadar bir gerilim, bara
gerilimine eklenir. Endüktans ve MOSFET'in çıkış kapasitesi ($C_{oss}$) bir LC devresi
oluşturduğu için gerilim tek sıçrayıp kalmaz, sönümlenerek **çınlar**:

$$f_{çınlama} = \frac{1}{2\pi\sqrt{L_{döngü} \, C_{oss}}}$$

Çınlamanın iki zararı var: (1) tepe gerilim MOSFET'in 100 V sınırına yaklaşabilir, (2) onlarca
MHz'lik çınlama yayınım (EMI) yapar ve analog ölçümleri bozar.

## Snubber

Çınlamayı söndürmek için faz düğümü ile GND (burada SRC, şöntün üst ucu) arasına bir **seri R + C**
konur. Kondansatör yüksek frekansta kısa devre gibi davranır, direnç de LC'nin enerjisini ısıya
çevirerek çınlamayı söndürür.

![Üst MOSFET kapanırken Vds. Kırmızı snubbersız, yeşil snubberlı. Tepe değerleri SPICE'tan, dalga biçimi temsili.](../img/f11_cinlama.png)

**Bu kartta:** Her faz için 2.2 Ω + 2.2 nF (100 V). SPICE sonuçları (54.6 V bara, 42 A, en kötü
durum):

| | Vds tepe | IRFB4110 sınırı |
|---|---|---|
| Snubbersız | 94.9 V | 100 V (pay %5: kabul edilemez) |
| 2.2 Ω + 2.2 nF ile | 72.9 V | %80 düşürme sınırı 80 V'un altında |

Snubber bu yüzden **zorunlu**. Ayrıca yerleşimde snubber MOSFET'lere olabildiğince yakın konur:
uzaktaki bir snubber kendi yolunun endüktansı yüzünden işe yaramaz.

## Hesap örneği: snubber kaybı

Snubber kondansatörü her anahtarlamada bara gerilimine dolar ve boşalır; her seferinde
$\tfrac12 C V^2$ enerji direnç üzerinde harcanır. Bir periyotta iki geçiş var:

$$P = C V^2 f = 2.2\text{n} \cdot 54.6^2 \cdot 20\text{k} = 0.131\ \text{W}$$

Direnç 1206 kılıf (0.25 W): %52 yük, kabul edilebilir. Kondansatör büyütülürse sönüm iyileşir ama
kayıp aynı oranda artar. 2.2 nF bir uzlaşmadır.

## DC link

Batarya ile sürücü arasında genellikle 0.5–2 m kablo vardır: bu kablo µH mertebesinde
endüktanstır. Anahtarlama anında gereken ani akımı bu kablo veremez. DC link kondansatörleri
MOSFET'lerin dibinde bu akımı sağlar ve bara gerilimini sabit tutar.

İki tür kondansatör birlikte kullanılır:

| Tür | Kartta | Görevi |
|---|---|---|
| Elektrolitik | 4× 470 µF / 100 V, 105 °C | Enerji deposu, düşük frekanslı dalgalanma |
| Seramik (MLCC) | 6× 1 µF / 100 V | Çok düşük endüktans, yüksek frekanslı akım |

**Ripple akımı:** PWM'den dolayı kondansatörlerden sürekli bir AC akım geçer. Bu akım kondansatörün
iç direncinde (ESR) ısı üretir ve ömrü belirler. Kaba kural: toplam kondansatör ripple'ı
faz akımının ~%55–60'ı kadardır. SPICE sonucu, dört kondansatöre bölünmüş hâliyle:

| Faz akımı | Kondansatör başına ripple (SPICE) | Çekirdek ısınması, fanlı |
|---|---|---|
| 6 A rms (yarış) | 0.87 A | 0.9 K |
| 20 A rms (motor etiketi) | 2.89 A | 10 K |
| 28.3 A rms (40 A tepe, ≤ 30 s) | 4.09 A | 20 K (kısa süreli) |

Kısaca: kondansatör başına ripple ≈ $0.145 \cdot I_{faz,rms}$.

<div class="note">
Rev 0.3'te 4× 220 µF genel amaçlı kondansatör vardı; 20 A'de datasheet ripple sınırının ~3 katına
çıkıyordu. Rev 0.3.1'de 470 µF / 100 V / 105 °C düşük ESR'liye geçildi
(<code>REV031_ANALIZ.md</code>, madde 3).
</div>

## Kendini sına

1. Döngü endüktansı 20 nH, $C_{oss}$ 1 nF olsa çınlama frekansı yaklaşık kaç MHz olur?
2. Snubber direncini 0 Ω yaparsak (sadece C) ne olur?
3. Bara 48 V iken snubber kaybı kaç W olur?
4. Elektrolitikler yeterince büyükken MLCC'lere neden hâlâ ihtiyaç var?
5. Batarya kablosunu 3 m'ye uzatırsak hangi parçanın işi zorlaşır?

## Tezgâhta

- Faz düğümünü osiloskopla ölçerken prob **yay GND ucuyla** (kısa toprak) kullanılmalı. Uzun
  timsah GND kablosu kendi 100+ nH'lik endüktansıyla sahte çınlama gösterir.
- Kapanış anındaki tepe gerilimi ilk olarak düşük akımda (5–10 A) ölç ve SPICE ile karşılaştır.
  Tepe 80 V'a yaklaşıyorsa akımı artırma.
