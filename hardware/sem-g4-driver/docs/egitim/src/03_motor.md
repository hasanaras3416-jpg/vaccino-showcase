# BLDC motor nasıl döner?

## Hedefler

- Kutup çifti, elektriksel açı ve mekanik açı arasındaki ilişkiyi kurmak.
- Hall sensörlerinin rotor konumunu nasıl 60° hassasiyetle verdiğini açıklamak.
- Zıt EMK'nın motorun en yüksek hızını nasıl sınırladığını hesaplamak.

## Kavram: döner manyetik alan

Fırçasız DC motorda **mıknatıslar rotordadır**, **sargılar statordadır**. Statordaki üç sargıdan
uygun akımlar geçirilirse statorda dönen bir manyetik alan oluşur. Rotordaki mıknatıslar bu
alanı takip eder. Tork en büyük olduğunda stator alanı rotor alanına **90° dik** durur. FOC'un
(Bölüm 11) bütün amacı bu 90°'yi her an korumaktır.

Üç sargı genellikle **yıldız (Y)** bağlıdır: her sargının bir ucu ortak bir noktada buluşur,
diğer uçları A, B, C kablolarıdır. Kirchhoff akım yasasından dolayı
$i_a + i_b + i_c = 0$ olur. Yani iki akımı bilirsek üçüncüsünü hesaplayabiliriz. Biz yine de
üçünü de ölçüyoruz: biri arızalanırsa fark edilir.

## Kutup çifti ve elektriksel açı

Rotorda birden çok N-S mıknatıs çifti olabilir. Bu motorda **4 kutup çifti** var (TAHMİN,
ölçülecek). Rotor bir mekanik tur atınca, sargılar 4 tam elektriksel periyot görür:

$$\theta_e = p \cdot \theta_m \qquad \omega_e = p \cdot \omega_m$$

Yazılımdaki bütün açılar **elektriksel** açıdır. "Hall her 60°'de değişir" dediğimizde 60°
elektriksel, yani $60/4 = 15°$ mekaniktir.

## Hall sensörleri

Motorun içinde, statora 120° elektriksel aralıklarla yerleştirilmiş üç hall sensörü vardır.
Her biri altından N kutbu geçerken 1, S kutbu geçerken 0 verir. Üçü birlikte 3 bitlik bir sayı
oluşturur:

$$\text{kod} = H_1 + 2 H_2 + 4 H_3$$

![Hall sinyalleri. Bir elektriksel turda 6 farklı kod görülür; 0 ve 7 hiç görülmez.](../img/f07_hall.png)

Üç sinyal 6 farklı kod üretir (1…6). **0 (000) ve 7 (111) geçersizdir**: görülürse ya kablo
kopmuştur ya da sensör beslemesi gitmiştir. Yazılım 5 ms boyunca geçersiz kod görürse HALL
hatası verir.

Kodların sırası (5-1-3-2-6-4 gibi) ve hangi kodun hangi açıya karşılık geldiği motordan
motora değişir. Bu yüzden yazılımda bir **hall öğrenme** rutini vardır (Bölüm 11): motoru
bilinen bir açıya çekip hangi kodun okunduğunu kaydeder ve tabloyu flash'a yazar.

**Bu kartta:** hall girişleri PC6/PC7/PC8'e gider. Hall sensörleri genellikle açık kolektör
çıkışlıdır; karttaki çekme dirençleri onları lojik 1'e çeker. Hall konnektöründe +5 V
besleme ve GND de vardır.

## Zıt EMK

Dönen mıknatıs, sargılarda gerilim üretir: motor aynı zamanda bir **jeneratördür**. Bu gerilime
**zıt elektromotor kuvvet** (zıt EMK, back-EMF) denir ve hızla doğru orantılıdır:

$$e = \omega_e \cdot \psi$$

Burada $\psi$ **akı bağı**dır (flux linkage, Wb). Bu motor için $\psi$ = 0.0189 Wb (TAHMİN).

Sürücü motora akım basabilmek için zıt EMK'dan **daha yüksek** gerilim uygulamak zorundadır.
Uygulayabileceği en yüksek faz gerilimi (tepe) $V_{bus}/\sqrt{3}$'tür (nedeni Bölüm 11'de).
Yazılım bunun %95'ini kullanır:

$$V_{max} = 0.95 \cdot \frac{V_{bus}}{\sqrt{3}}$$

Zıt EMK bu değere ulaştığında motor daha fazla hızlanamaz.

![Zıt EMK ve kullanılabilir gerilim. Kesişim noktası en yüksek hızdır.](../img/f14_emk.png)

## Hesap örneği: en yüksek hız

48 V bara için: $V_{max} = 0.95 \cdot 48 / 1.732 = 26.3\ \text{V}$.

En yüksek elektriksel açısal hız:
$\omega_e = V_{max} / \psi = 26.3 / 0.0189 = 1392\ \text{rad/s}$.

Mekanik: $\omega_m = 1392 / 4 = 348\ \text{rad/s}$, yani
$348 \cdot 60 / (2\pi) = 3323\ \text{d/dk}$.

Yazılımdaki `MC_RPM_MAX_DEFAULT` 3300 d/dk ile tutarlı. Dişli oranı 6.67 (TAHMİN) ile tekerlekte
$3300/6.67 ≈ 495\ \text{d/dk}$. Motor etiketi 450 d/dk diyor; arada küçük bir pay var.

Batarya boşaldıkça (39 V'a indikçe) bu hız ~2700 d/dk'ya düşer: grafikteki kırmızı çizgi.

<div class="note">
<b>TAHMİN:</b> Kutup çifti, ψ, R ve L ölçülmedi. İlk çalıştırmada ölçülecekler
(<code>FIRMWARE.md</code> §7). ψ ölçümü: motoru elle veya başka bir motorla sabit hızda
döndür, iki faz arasındaki gerilimin tepe değerini osiloskopla ölç. Faz-faz tepe
$= \sqrt{3}\, \omega_e \psi$.
</div>

## Tork

Yüzey mıknatıslı motorda tork, q ekseni akımıyla (Bölüm 11) doğru orantılıdır:

$$T = \frac{3}{2} \, p \, \psi \, i_q$$

Bu motor için: $T = 1.5 \cdot 4 \cdot 0.0189 \cdot i_q = 0.113\ \text{N·m/A}$. 20 A'de motor
milinde 2.27 N·m, dişliden sonra tekerlekte ~15 N·m (kayıplar hariç, TAHMİN).

## Kendini sına

1. 4 kutup çiftli motorda mekanik bir turda kaç hall kodu değişimi olur?
2. Hall kodu 7 okunursa ne düşünürsün?
3. Batarya 54.6 V (tam dolu) iken en yüksek motor hızı yaklaşık kaç d/dk olur?
4. ψ gerçekte 0.0189 değil 0.025 Wb çıkarsa en yüksek hız artar mı azalır mı? Tork ne olur?
5. Neden iki faz akımı yetebilirken üç faz akımını da ölçüyoruz?

## Tezgâhta

- Motor kartsız iken hall konnektörüne 5 V ver, motoru elle yavaşça çevir ve üç hall çıkışını
  multimetre veya osiloskopla izle. Bir mekanik turda kaç değişim saydığını yaz; 6'ya böl:
  kutup çifti sayısı.
- Faz-faz direncini ölç (miliohm metre veya 4 tel), ikiye böl: $R_{faz}$.
