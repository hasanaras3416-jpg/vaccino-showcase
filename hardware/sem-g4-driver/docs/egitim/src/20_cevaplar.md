# Cevap anahtarı

## Bölüm 1

1. Hayır. Gazı araç kontrolcüsünden UART üzerinden **DRIVE** çerçevesiyle, binde (‰) bir tork
   isteği olarak alır (veya hız/duty modunda ilgili setpoint).
2. 6 MOSFET: 3 üst, 3 alt.
3. Donanım: LM393 karşılaştırıcılar → 74HC00 → SD_HW (üç IR2110S kapanır) ve aynı anda TIM1 BKIN.
   CPU'ya hiç ihtiyaç yoktur.
4. Anahtarlama akımının döngüsünü (ve endüktansını) küçültmek için. Bataryanın yanında olsaydı
   anahtarlama akımı kablo endüktansından geçerdi: büyük gerilim sıçramaları, çınlama ve EMI.

## Bölüm 2

1. $40 \cdot 0.005 = 0.2$ V; $40^2 \cdot 0.005 = 8$ W (anlık; ısınmayı rms akım belirler).
2. Kondansatör **gerilimi**, bobin **akımı** tutar.
3. $5\text{n} \cdot 30 / 15\text{n} = 10$ V.
4. Kapı, kaynak ve akaçla birlikte bir kapasite oluşturur; MOSFET'i açıp kapatmak yük
   taşımak demektir. Sürücü kısa sürede büyük tepe akımı verebilmeli; harcanan güç
   $Q_g \cdot V \cdot f$.
5. LM393 açık kolektördür: yalnızca 0'a çeker, kimse 1'e zorlamaz. Birden fazla çıkış aynı hatta
   çatışmaz (kablolu VE). TLV9062 itme-çekme çıkışlıdır: biri 3.3 V'a, diğeri 0 V'a sürerse
   çıkışlar birbirini kısa devre eder.

## Bölüm 3

1. $6 \cdot 4 = 24$ değişim.
2. Geçersiz kod: hall kablosu kopmuş veya sensör beslemesi gitmiş. 5 ms sürerse HALL hatası.
3. $V_{max} = 0.95 \cdot 54.6 / 1.732 = 29.9$ V; $\omega_e = 29.9/0.0189 = 1584$ rad/s;
   $\omega_m = 396$ rad/s → **~3780 d/dk**.
4. En yüksek hız ψ ile ters orantılı azalır: $3300 \cdot 0.0189/0.025 ≈ 2500$ d/dk. Amper başına
   tork ise $0.025/0.0189 = 1.32$ kat artar.
5. Yedeklilik ve tanı: bir kanal bozulursa (ör. op-amp arızası) toplamın sıfır olmaması bunu
   gösterir. Ayrıca üç ölçümle gürültü ortalanır.

## Bölüm 4

1. $0.30 \cdot 48 = 14.4$ V.
2. Akım motora doğru akmaya devam etmek zorunda; GND'den gelir, yani **alt MOSFET'in gövde
   diyotu** iletir. SW ≈ −0.7 V (diyot düşümü kadar GND'nin altında, şönt düşümü eklenir).
3. $100 \cdot 5.95 = 595$ ns.
4. $3 \cdot 30^2 \cdot 0.0055 = 14.9$ W. 20 A'e göre $(30/20)^2 = 2.25$ kat.
5. IR2104S tek girişlidir, ölü zamanı içeride sabit üretir: daha az MCU pini ve yazılım hatasına
   karşı yerleşik koruma kazanılır. Ama ölü zaman ayarlanamaz ve SPICE, sıcakta eşiği düşmüş
   MOSFET'lerle kısmi shoot-through gösterdi. IR2110S ile ölü zaman yazılımda ayarlanır ve
   kapanış yolu ayrıca hızlandırılabilir.

## Bölüm 5

1. Yaklaşık $48 + 12 = 60$ V.
2. 1N4007'nin ters toparlanma süresi µs mertebesindedir. Her anahtarlamada bir süre ters iletir:
   +12V hattına akım darbesi döner, diyot ısınır, bootstrap düzgün dolmayabilir, gürültü artar.
3. $\Delta V = 140\text{n}/150\text{n} ≈ 0.93$ V. Kapı gerilimi ~11.4 V'a iner ve üst MOSFET açık
   kaldıkça sükunet akımıyla daha da düşer. Sınırda: pay azalır, düşük görevlerde sorun olmaz
   ama yüksek görevde $R_{DS(on)}$ artabilir.
4. Açılış yavaşlar: çınlama ve EMI azalır, anahtarlama kaybı artar. Kapanış diyot yolundan
   geçtiği için pek etkilenmez.
5. Bootstrap kondansatörü dolmadığı için boşalır. VB–VS IR2110S'in düşük gerilim kilidinin
   altına inince üst MOSFET kapanır. Görev oranı bu yüzden 0.97 ile sınırlı.

## Bölüm 6

1. $f = 1/(2\pi\sqrt{20\text{n} \cdot 1\text{n}}) ≈ 35.6$ MHz.
2. Sönüm olmaz: yalnız kapasite eklenir, çınlama frekansı düşer ama söndürülmez. Ayrıca her
   anahtarlamada kondansatörün dolma akımı MOSFET'ten sınırsız geçer.
3. $2.2\text{n} \cdot 48^2 \cdot 20\text{k} = 0.10$ W.
4. Elektrolitiklerin iç endüktansı (ESL) ve ESR'si yüksektir; MHz'lik akım darbelerini
   veremezler. MLCC'ler çok düşük endüktanslıdır.
5. Kablo endüktansı artar; DC link kondansatörleri daha çok ripple taşır ve bara üzerindeki
   gerilim dalgalanması ve sıçramalar büyür.

## Bölüm 7

1. $(2.12 - 1.65)/0.0235 = 20$ A, **motordan dışarı** (negatif yön; rejeneratif).
2. $23.5 \cdot 10/4.7 = 50$ mV/A → $1.55/0.05 = 31$ A. 40 A tepe için **yetmez**.
3. $0.5 / 5 = \%10$.
4. Kesim ~8 kHz olur: gürültü daha çok bastırılır, ama ~20 µs gecikme 1 kHz'lik akım döngüsüne
   faz kayması ekler ve donanım aşırı akım koruması yavaşlar.
5. Bölücünün çıkış empedansı (5 kΩ) 4.7 kΩ'luk dirençlerle yüklenirdi: VREF kayardı, kazanç
   bozulurdu ve üç kanal birbirini etkilerdi. Tampon düşük empedanslı, sabit bir referans verir.

## Bölüm 8

1. BRK_N = 1, SD_HW = 1. Sürücüler çalışmaz (yazılım kapalı tutuyor).
2. $OCP_{TH} = 3.3 \cdot 10/11 = 3.0$ V → $(3.0 - 1.65)/0.0235 ≈ 57.4$ A.
3. **Donanım** önce davranır: LM393 eşiği 57.5 V, yazılımınki 58 V. OCP_N aşırı gerilimi aşırı
   akımdan ayırmadığı için yazılım bunu `OC_HW` (kilitli) hatası olarak görür. (Parça
   toleranslarıyla sıralama değişebilir.)
4. Kablo kopması veya konnektörün çıkması fark edilmezdi: buton artık hiçbir şeyi durduramazdı.
5. Şönt akımı yükselir → ISx_OUT 3.05 V'u geçer → LM393 OCP_N'yi ~µs içinde 0'a çeker → 74HC00 →
   SD_HW = 1 → IR2110S'ler HO/LO'yu 0'a çeker → MOSFET'ler kapanır. Aynı anda BRK_N → TIM1 MOE = 0.
   CPU'ya hiç ihtiyaç yok.

## Bölüm 9

1. $1.25 \cdot (1 + 22/2.7) = 11.43$ V. IR2110S için sorun değil; kapı gerilimi biraz düşer ama
   MOSFET tam açık kalır.
2. Analog ölçümleri dijital anahtarlama gürültüsünden ayırmak için. Ferrit boncuk yüksek
   frekansta yüksek empedans gösterir, DC'yi geçirir.
3. $(48 - 12) \cdot 0.35 = 12.6$ W.
4. LM393'ün giriş ortak mod aralığı $V_{CC} - 1.5$ V. 3.3 V beslemede 3.05 V'luk eşik çalışmazdı.
5. +5V'a bağlı her şey 12 V görür: hall sensörleri, ESTOP girişi ve AMS1117 (girişte aşırı ısınma,
   çıkış 3.3 V kalsa bile termal kapanma). LM393 dayanır (36 V'a kadar).

## Bölüm 10

1. $168\text{M}/(2 \cdot 3360) = 25$ kHz.
2. Sayacın dibinde üst MOSFET'ler iletir: şöntten akım geçmez, ~0 (ve gürültü) okunurdu.
3. Üç akımın **aynı anda** örneklenmesi için. Sırayla ölçülseydi her faz farklı anda görülür,
   Clarke/Park hesabına zaman kayması girerdi.
4. Yarım veya bozuk bir darbe oluşurdu: akım sıçraması, gürültü.
5. Çıkışlar kapalı kalır. İyi: arıza sonrası köprünün kendiliğinden açılmaması güvenlidir;
   yeniden çalışma bilinçli bir karar gerektirir.

## Bölüm 11

1. $i_\alpha$ sinüs dalgasıdır (hızla dönen), $i_q$ sabit bir değerdir.
2. Yüzey mıknatıslı motorda $i_d$ tork üretmez, yalnızca kayıp üretir. Negatif $i_d$ mıknatıs
   alanını zayıflatır (alan zayıflatma): zıt EMK etkisini azaltıp daha yüksek hıza çıkmayı sağlar,
   bedeli fazla akımdır.
3. $k_p = 500\mu \cdot 6283 = 3.14$ V/A, $k_i = R \cdot \omega_c = 628$ (değişmez).
4. Bir kod hem 355° hem 5° civarında örneklendiyse düz ortalama 180° verir (tamamen yanlış).
   Dairesel ortalama birim vektörleri toplar: sonuç 0°.
5. Güvenlik: fren veya pedal bırakma anında tork hızla düşmeli. Artışın sınırlı olması
   sürüşü yumuşatır ve mekanik darbeyi azaltır.
6. 60 d/dk'nın altında θ dilimin ortası alınır: en fazla ±30° hata, tork $\cos 30° = 0.87$, yani
   ~%13 azalır.

## Bölüm 12

1. Dolma hızı $35^2 - 30^2 = 325$ A²/s; $0.8 \cdot 21000 / 325 ≈ 52$ s.
2. $d_T = (105 - 90)/20 = 0.75$; $d_V = (36 - 32)/6 = 0.67$. Küçüğü: **0.67**.
3. Hayır. En az 10 s açık kalmalı (ve ortalama akım < 8.4 A olmalı).
4. Sensör kopuk sayılır: akım 12 A ile sınırlanır, fan sürekli açık, uyarı verilir. Isıl bilgi
   olmadığında güvenli tarafta kalmak için.
5. Ağır yükte yokuş kalkışı veya yavaş itme gibi geçici durumlarda yanlış tetiklenirdi.

## Bölüm 13

1. `00 00` → `01 01 01`, ardından çerçeve sonu `00`.
2. `05 AA BB CC DD` → `AA BB CC DD`.
3. CRC tutmaz, çerçeve atılır. Bir sonraki çerçeve etkilenmez: alıcı 0x00'da yeniden senkronize
   olur.
4. $0.2 \cdot 20 = 4$ çerçeve.
5. Sürücü yanlış bir tork isteği alırdı (5 yerine 245 veya işaretli yorumla negatif bir değer).
   CRC tam bu tür hataları yakalar.

## Bölüm 14

1. $P = 7.1 \cdot 0.5625 + 4.9 \cdot 0.75 = 7.7$ W. Fansız: $7.7 \cdot 6.7 = 51$ K → ~91 °C
   (azaltma başlar).
2. Bara ısınır; 85 °C'den itibaren tork azaltılır, 105 °C'de kesilir. Bara NTC'si bunu izler.
3. Evet: izin verilen artış 60 K olur, $P \le 9$ W → ~16 A.
4. Anahtarlama kaybı akımla, iletim kaybı akımın karesiyle artar; düşük akımda doğrusal terim
   baskındır. 15 kHz anahtarlama kaybını ~%25 azaltır, ama akım dalgalanması artar ve frekans
   duyulabilir bölgeye iner (vınlama).
5. İnce mika + ısıl macun genellikle silikon pede göre daha düşük $R_{th}$ verir (daha ince),
   montaj daha zahmetlidir.

## Bölüm 15

1. Yüzen alandaki netler birbirine göre en fazla ~12 V farklıdır; HO_A ile GND arasında ise ~60 V'a
   kadar fark olur.
2. B4 (kalıcı polimer kaplamalı): 0.13 mm.
3. 1 oz'a dönmek (akım ve ısıl hesap yeniden yapılır) veya 4 katmana geçmek.
4. Lehim maskesi güvenilir bir yalıtkan değildir: rondela çizer, iğne deliği olabilir. Yalıtım
   mesafeyle sağlanmalıdır.
5. Yönlendirici P ve N hatlarını ayrı yollardan götürebilir (döngü alanı büyür) veya gürültülü
   düğümlerin yanından geçirebilir.

## Bölüm 16

1. Hayır. Motor parametreleri tahmin; gerçek gürültü, parazitikler ve ADC zamanlaması modelde
   yaklaşık.
2. IR2104S'te kısmi shoot-through → IR2110S'e geçildi.
3. Kural deseni neti yakalamıyor olabilir (ör. hiyerarşik ad) veya net yanlış sınıfta.
4. Örnek: bara ısıl direnci, motor parametreleri (R, L, ψ), anahtarlama çınlaması / EMI, gerçek
   ADC örnekleme anı.

<div class="end">
Bu kitap SEM-G4 rev 0.3.1 tasarım dosyalarından hazırlandı. Kart üretilip ölçüldükçe
TAHMİN etiketli değerler güncellenmeli. Kaynak dosyalar:
<code>docs/egitim/src/</code>, figürler: <code>tools/gen_egitim_fig.py</code>,
derleme: <code>tools/make_egitim.py</code>.
</div>
