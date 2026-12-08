# FOC yazılımı adım adım

## Hedefler

- `mc_fast()` içinde her 50 µs'de olan işlemleri sırasıyla anlatabilmek.
- Clarke ve Park dönüşümlerinin neden yapıldığını açıklamak.
- PI kazançlarının (kp = 1.571, ki = 628) nereden geldiğini hesaplamak.
- Hall açı kestirimini, ofset kalibrasyonunu, hall öğrenmeyi ve durum makinesini anlatmak.

<div class="note">
Bu bölümdeki kod parçaları <code>firmware/driver/core/mc.c</code>'den sadeleştirilerek
alınmıştır. Okurken dosyayı yanında aç.
</div>

## Büyük resim: iki döngü

| Döngü | Sıklık | Fonksiyon | İşi |
|---|---|---|---|
| Hızlı | 20 kHz (her PWM periyodu) | `mc_fast()` | Akım ölç, açı bul, PI, görev oranları, anlık korumalar |
| Yavaş | 1 kHz | `mc_slow()` | Sıcaklık, gerilim, I²t, fan, durum makinesi, akım referansı |

Haberleşme (`mc_on_packet()`) paket geldikçe çalışır ve sadece istekleri kaydeder.

```mermaid
flowchart LR
  ADC[3 akım<br/>ADC] --> CL[Clarke<br/>abc → αβ]
  HALL[Hall] --> TH[Açı θ<br/>kestirimi]
  CL --> PK[Park<br/>αβ → dq]
  TH --> PK
  PK --> PI[PI d, PI q<br/>+ ileri besleme]
  REF[iq_ref<br/>mc_slow'dan] --> PI
  PI --> IPK[Ters Park<br/>dq → αβ]
  TH --> IPK
  IPK --> SV[Min/max<br/>modülasyon]
  SV --> PWM[3 görev oranı<br/>TIM1 CCR]
```

## Adım 1: akımları ölç

```c
const float k = 1.0f / (MC_CSA_GAIN * MC_SHUNT_OHM);   /* 1 / 0.0235 = 42.55 A/V */
mc.ia = (mc.offs[0] - in->v_ia) * k;                  /* çıkış düşerse akım pozitif */
mc.ib = (mc.offs[1] - in->v_ib) * k;
mc.ic = (mc.offs[2] - in->v_ic) * k;
mc.vbus = in->v_bus_adc * MC_VBUS_DIV;                /* × 20.61 */
```

`offs[]` açılıştaki kalibrasyonda ölçülen 0 A gerilimleridir (Adım 8).

## Adım 2: Clarke dönüşümü (abc → αβ)

Üç faz akımı birbirine bağımlıdır ($i_a + i_b + i_c = 0$). Bilgi aslında **iki boyutludur**.
Clarke dönüşümü üç akımı sabit (dönmeyen) iki eksene, α ve β'ya izdüşürür:

$$i_\alpha = \frac{2 i_a - i_b - i_c}{3} \qquad i_\beta = \frac{i_b - i_c}{\sqrt{3}}$$

Bu "genlik korumalı" biçimdir: faz akımının tepesi 20 A ise $i_\alpha$ ve $i_\beta$'nın tepesi de
20 A olur. α ve β hâlâ sinüs dalgasıdır, motor döndükçe dönerler.

## Adım 3: Park dönüşümü (αβ → dq)

Şimdi bu iki ekseni **rotorla birlikte döndürürüz**. Rotorun elektriksel açısı θ ise:

$$i_d = i_\alpha \cos\theta + i_\beta \sin\theta \qquad i_q = -i_\alpha \sin\theta + i_\beta \cos\theta$$

- **d ekseni** (direct): rotor mıknatısının yönü. Bu yöndeki akım tork üretmez.
- **q ekseni** (quadrature): mıknatısa 90° dik. **Torku bu akım üretir.**

![Üç faz akımı → Clarke ile iki sinüs → Park ile iki sabit değer. Sabit değerler PI ile kolayca denetlenir.](../img/f08_clarke_park.png)

Sihir şurada: motor sabit torkla dönerken $i_d$ ve $i_q$ **sabit sayılardır** (DC). PI
denetleyiciler sabit değerleri sıfır hatayla izleyebilir, ama dönen sinüsleri iyi izleyemez.
FOC'un bütün fikri budur.

Bu sürücüde hedef $i_d = 0$ (mıknatıslı motorda en verimli), $i_q$ = tork isteği.

## Adım 4: PI akım denetleyicileri

Her eksen için:

$$v = k_p \cdot e + \int k_i \cdot e \, dt \qquad e = i_{ref} - i_{ölçülen}$$

**Kazançlar nereden geliyor?** Motorun bir fazı, R ve L'den oluşan birinci derece bir sistemdir.
Kutbu $R/L = 0.1 / 250\mu = 400\ \text{rad/s}$'dir. PI'ın sıfırını bu kutbun üstüne koyarsak
($k_i / k_p = R / L$) kutup ve sıfır birbirini götürür ve kapalı döngü, istenen bant genişliği
$\omega_c$ ile basit bir birinci derece sistem olur:

$$k_p = L \cdot \omega_c \qquad k_i = R \cdot \omega_c$$

Akım döngüsü bant genişliği 1 kHz seçilmiş: $\omega_c = 2\pi \cdot 1000 = 6283\ \text{rad/s}$.

$$k_p = 250\mu \cdot 6283 = 1.571\ \text{V/A} \qquad k_i = 0.1 \cdot 6283 = 628\ \text{V/(A·s)}$$

Kapalı döngünün zaman sabiti $\tau = 1/\omega_c = 0.159\ \text{ms}$, %10–90 yükselme süresi
$2.2 \tau = 0.35\ \text{ms}$.

![10 A'lik iq adımına ideal yanıt. SIL testi T05 0.5 ms ölçtü, aşma yok.](../img/f15_adim.png)

**Neden 1 kHz?** PWM 20 kHz, yani her periyotta bir ölçüm. Akım döngüsü bant genişliği, örnekleme
frekansının yaklaşık 1/10–1/20'si civarında tutulur; daha hızlısı kararsızlığa yaklaşır. 1 kHz
güvenli ve araç için fazlasıyla hızlıdır (tork 1 ms'de oturur).

<div class="note">
<b>TAHMİN:</b> R ve L ölçülmediği için kp ve ki de tahmindir. L gerçekte iki katı çıkarsa
bant genişliği yarıya düşer (daha yavaş ama kararlı). Motor ölçülünce
<code>mc_config.h</code> güncellenir ve kazançlar kendiliğinden yeniden hesaplanır.
</div>

### Ayrıştırma (decoupling) ileri beslemesi

Dönen eksenlerde d ve q birbirini etkiler, ayrıca zıt EMK q eksenine biner:

$$v_d = R i_d + L \frac{di_d}{dt} - \omega_e L i_q \qquad
v_q = R i_q + L \frac{di_q}{dt} + \omega_e L i_d + \omega_e \psi$$

Kod, bilinen terimleri doğrudan ekler; PI yalnızca kalan küçük hatayla uğraşır:

```c
float ff_d = -mc.omega_e * MC_L_PHASE * mc.iq;
float ff_q =  mc.omega_e * (MC_L_PHASE * mc.id + MC_FLUX_LINKAGE);   /* zıt EMK */
float vd_u = mc.kp * ed + mc.int_d + ff_d;
float vq_u = mc.kp * eq + mc.int_q + ff_q;
```

### Doyma ve anti-windup

Uygulanabilecek gerilim sınırlıdır: $v_{max} = 0.95 \cdot V_{bus} / \sqrt{3}$. Önce $v_d$ sınırlanır,
$v_q$ geri kalan payı kullanır (vektör uzunluğu $v_{max}$'ı aşmasın):

```c
vd = clampf(vd_u, -vmax, vmax);
float vq_lim = sqrtf(vmax*vmax - vd*vd);
vq = clampf(vq_u, -vq_lim, vq_lim);
mc.int_d += mc.ki * MC_TS * ed + (vd - vd_u) * 0.5f;    /* geri hesaplama */
mc.int_q += mc.ki * MC_TS * eq + (vq - vq_u) * 0.5f;
```

**Windup** nedir? Çıkış doyduğunda hata kapanmaz, integral büyümeye devam eder. Doyma bitince
şişmiş integral büyük bir aşmaya yol açar. **Geri hesaplama** (back-calculation): doyma
miktarını ($v - v_u$, negatif) integrale geri ekleyerek onu sınırda tutar.

## Adım 5: ters Park ve modülasyon

$v_d, v_q$ önce sabit eksenlere ($v_\alpha, v_\beta$), sonra üç faza çevrilir:

$$v_\alpha = v_d \cos\theta - v_q \sin\theta \qquad v_\beta = v_d \sin\theta + v_q \cos\theta$$

$$v_a = v_\alpha \qquad v_b = -\tfrac12 v_\alpha + \tfrac{\sqrt3}{2} v_\beta \qquad
v_c = -\tfrac12 v_\alpha - \tfrac{\sqrt3}{2} v_\beta$$

Sonra **min/max enjeksiyonu** gelir:

```c
float off = 0.5f * (max(va,vb,vc) + min(va,vb,vc));
duty[i] = clampf(0.5f + (v[i] - off) / vbus, 0.02f, 0.97f);
```

Üç faza aynı ofseti eklemek motorun gördüğü **faz-faz** gerilimlerini değiştirmez (motor yıldız
bağlı, ortak bileşeni görmez). Ama tepe değerleri düşürür, böylece bara gerilimi daha verimli
kullanılır:

| Modülasyon | Tepe faz gerilimi | 48 V'ta |
|---|---|---|
| Saf sinüs | $V_{bus}/2$ | 24.0 V |
| Min/max (= SVPWM) | $V_{bus}/\sqrt{3}$ | 27.7 V (%15.5 fazla) |

Bu yöntem matematiksel olarak klasik "uzay vektörü PWM" (SVPWM) ile aynı sonucu verir, ama sektör
hesabı gerektirmez.

## Adım 6: hall ile açı kestirimi

Hall sensörleri açıyı yalnızca 60°'lik dilimlerle verir. FOC ise sürekli bir θ ister. Yazılım üç
şey yapar:

1. **Geçiş anı:** Hall kodu değiştiği anda rotor iki dilimin tam sınırındadır. θ bu sınır
   açısına eşitlenir.
2. **Hız:** İki geçiş arasındaki süreden: $\omega_e = (\pi/3) / \Delta t$. Gürültüye karşı
   yumuşatılır: `period = 0.7·period + 0.3·dt`.
3. **Ara değerleme:** İki geçiş arasında θ = sınır + $\omega_e \cdot t$. Ama asla 60°'den fazla
   ilerletilmez (bir sonraki geçiş gecikse bile).

```c
if (fabsf(mc.rpm) < MC_HALL_INTERP_MIN_RPM) {     /* 60 d/dk altı */
    mc.theta_e = ang[h];                            /* dilimin ortası */
} else {
    float adv = clampf(mc.omega_e * since * MC_TS, -PI/3, PI/3);
    mc.theta_e = boundary + adv;
}
```

**Çok düşük hızda** (60 d/dk altı, kalkış) hız güvenilir değildir; θ dilimin ortası alınır. Bu
±30° hata demektir; tork $\cos 30° = 0.87$ oranında azalır ama motor yine de kalkar.

**Hata tespiti:** Geçersiz kod (0/7) 5 ms sürerse HALL hatası. Bir dilim atlanırsa (ör. 1'den
doğrudan 2'ye) uyarı verilir ve hız güncellenmez.

## Adım 7: güç ve enerji

```c
float p = 1.5f * (vd * mc.id + vq * mc.iq);    /* W, bataryadan çekilen (+) */
mc.ibus = p / mc.vbus;
mc.energy_J += p * MC_TS;
```

1.5 katsayısı genlik korumalı dönüşümden gelir. Eco-marathon'da en önemli telemetri budur:
harcanan enerji (mWh) ve şarj (mAh) TLM_SLOW ile gönderilir.

## Adım 8: açılışta ofset kalibrasyonu

Köprü kapalıyken (akım kesin 0) 2000 örnek (0.1 s) alınır ve ortalaması `offs[]` olur. Her biri
1.65 ± 0.1 V aralığında olmalıdır; değilse **CALIBRATION** hatası verilir ve kart çalışmaz. Bu,
bozuk bir op-amp'ı veya kopuk bir VREF'i motoru döndürmeden yakalar.

## Adım 9: hall öğrenme

Hall kodunun hangi açıya karşılık geldiğini bulmak için:

1. Köprü **d ekseninde 8 A** akım basar. Bu akım rotoru, akım vektörünün açısına çeker
   (mıknatıs alana hizalanır).
2. Akım vektörü saniyede **2 elektriksel tur** hızla yavaşça döndürülür. Rotor onu takip eder.
3. İlk tur oturma için atlanır. Sonraki turlarda her hall kodu için, o kod okunurken vektörün
   açısının sin ve cos'u toplanır.
4. 7 tur sonunda (3.5 s) her kodun açısı **dairesel ortalama** ile bulunur:
   $\theta_h = \text{atan2}(\sum \sin, \sum \cos)$. (Düz ortalama 350° ile 10°'yi 180° yapardı!)
5. Altı kodun hepsi en az 50 örnekle görüldüyse tablo geçerlidir ve flash'a yazılır. Değilse
   HALL hatası.

<div class="warn">
<b>Dikkat:</b> Hall öğrenme sırasında motor kendiliğinden döner. <b>Tekerlekler havada</b>
olmalı ve kimse tekerleğin yanında durmamalı.
</div>

## Adım 10: durum makinesi

```mermaid
stateDiagram-v2
  [*] --> CALIB: açılış
  CALIB --> IDLE: ofsetler tamam
  CALIB --> FAULT: ofset ±0.1 V dışında
  IDLE --> RUN: ENABLE + gaz ≤ %2 + iletişim var
  IDLE --> FAULT: ENABLE anında gaz basılı
  RUN --> IDLE: ENABLE kalktı
  RUN --> FAULT: herhangi bir hata
  FAULT --> IDLE: kilitsiz hata geçti / CLEAR_FAULT
  IDLE --> CALIB: hall öğrenme komutu
```

| Hata | Kilitli mi? | Nasıl temizlenir |
|---|---|---|
| Aşırı akım (yazılım / donanım) | Evet | CLEAR_FAULT komutu |
| HALL | Evet | CLEAR_FAULT |
| CALIBRATION | Evet | CLEAR_FAULT (veya reset) |
| Aşırı/düşük gerilim, sıcaklık | Hayır, histerezisli | Değer normale dönünce |
| ESTOP | Hayır | Buton kapanınca |
| İletişim kesilmesi, stall, enable'da gaz | Yarı | ENABLE bırakılınca |

**Enable anında gaz koruması:** Sürücü etkinleştirilirken gaz binde 20'den fazlaysa çalışmaz.
Pedal sıkışmışken kontak açılırsa araç fırlamasın diye.

## Adım 11: akım referansı (`mc_slow`, 1 kHz)

Tork modunda: $i_{q,ref} = \text{setpoint}/1000 \cdot I_{max}$ (I_max varsayılan 40 A). Sonra
sırayla:

1. Rejeneratif izin yoksa negatif istek 0 yapılır; rejeneratif akım 15 A ile sınırlıdır.
2. I²t ve sensör sınırı ($i_{lim}$, Bölüm 12) uygulanır.
3. Hız 3300 d/dk'yı aşarsa istek 200 d/dk içinde doğrusal olarak sıfıra indirilir.
4. Tahmini batarya akımı 25 A'i aşarsa istek orantılı küçültülür.
5. Sıcaklık ve gerilim azaltma katsayısı (`derate`) ile çarpılır.
6. **Rampa:** Tork artarken 200 A/s ile, azalırken 10 kat hızlı (2000 A/s). Fren veya pedal
   bırakma anında tork hızla düşer.

Hız modunda bir PI (kp = 0.02 A/(d/dk), ki = 0.2) aynı referansı üretir.

## Hesap örneği: bir döngü

Motor 2000 d/dk'da, $i_q$ = 10 A, $i_d$ = 0 isteniyor ve ölçülüyor.

- $\omega_e = 2000 \cdot 2\pi/60 \cdot 4 = 838\ \text{rad/s}$
- İleri besleme: $v_q = 838 \cdot (0 + 0.0189) = 15.8\ \text{V}$ (zıt EMK)
- Direnç düşümü: $R i_q = 0.1 \cdot 10 = 1\ \text{V}$ (bunu PI'ın integrali sağlar)
- $v_d = -\omega_e L i_q = -838 \cdot 250\mu \cdot 10 = -2.1\ \text{V}$
- Toplam vektör: $\sqrt{16.8^2 + 2.1^2} = 16.9\ \text{V}$; $v_{max}$ = 26.3 V. Pay var, doyma yok.
- Saf sinüs modülasyonda görev oranı $0.5 \pm 16.9/48 = 0.5 \pm 0.35$ salınırdı. Min/max
  enjeksiyonu tepeyi $\sqrt3/2$ oranında basar: $0.5 \pm 0.30$, yani görev oranları ~0.20 ile
  ~0.80 arasında değişir (dalga biçimi sinüs değil, "eyer" şeklindedir).

## Kendini sına

1. Motor sabit hızda ve sabit torkta dönerken $i_\alpha$ ve $i_q$ nasıl görünür?
2. Hedef $i_d$ neden 0? $i_d$ negatif yapılırsa ne olur? (İpucu: alan zayıflatma.)
3. L = 500 µH ölçülürse kp ve ki ne olur?
4. Hall öğrenmede açıların neden düz değil dairesel ortalamayla bulunduğunu bir örnekle anlat.
5. Rampa yukarı yönde yavaş, aşağı yönde hızlı. Neden?
6. 40 d/dk'da θ hatası en fazla kaç derecedir? Torku ne kadar azaltır?

## Tezgâhta

- İlk dönüşü **duty modunda** (mod 3) ve düşük görevle yap: bu modda PI çalışmaz, $v_q$ doğrudan
  ayarlanır. Motor dönüyorsa hall tablosu ve faz sırası doğrudur.
- Telemetrideki $i_d$'ye bak: tork modunda 0 civarında kalmalı. Büyük ve işaretli bir $i_d$,
  hall tablosunda açı kayması olduğunu gösterir; hall öğrenmeyi tekrarla.
