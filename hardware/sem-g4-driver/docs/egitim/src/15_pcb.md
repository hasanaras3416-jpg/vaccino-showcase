# PCB tasarımı

## Hedefler

- 2 katmanlı bir güç kartında yerleşimin mantığını açıklamak.
- Yüksek gerilim yalıtım aralıklarını ve IPC kurallarını bilmek.
- Kelvin çiftleri, GND dökümü ve yasak bölgelerin neden orada olduğunu anlatmak.
- Dış incelemeden çıkan dersleri bilmek.

## Kart özeti

| Özellik | Değer |
|---|---|
| Boyut | 150 × 100 mm, 1.6 mm FR-4 |
| Katman | 2 (üst ve alt), alt yüzde SMD parça yok |
| Bakır | **2 oz (70 µm), zorunlu** |
| En ince yol / aralık | 0.2 / 0.2 mm (sinyal 0.25 mm) |
| 48 V netleri | 0.5 mm yol / **0.6 mm aralık** |
| DRC | 0 hata, 0 bağlantısız (6 kozmetik silkscreen uyarısı) |

## Yerleşim mantığı

Bölüm 1'deki kart haritasına bak. Yerleşim, **akımın yolunu kısaltmak** ve **gürültülü ile hassas
bölgeleri ayırmak** üzerine kurulu:

1. MOSFET'ler bir kenarda sıralı, hepsi tek bir alüminyum baraya vidalı.
2. DC link kondansatörleri MOSFET sırasının hemen önünde: Bölüm 6'daki döngü endüktansı küçük.
3. Kapı sürücüler MOSFET'lerin dibinde: kapı döngüsü kısa (kapı yolunun endüktansı çınlama ve
   yanlış açılma yapar).
4. Şöntler ve kuvvetlendiriciler güç katının hemen altında: Kelvin hatları kısa.
5. MCU ve konnektörler güç katından en uzak köşede.
6. Besleme zinciri ayrı bir köşede, kendi GND dönüşüyle.

![Faz A bölgesinin yakın görünümü: MOSFET'ler, kapı dirençleri, bootstrap, snubber, şönt ve kuvvetlendirici.](../img/f17_faz_a.png)

## Neden 2 oz bakır?

Bir bakır yolun taşıyabileceği akım, kesitine ve izin verilen sıcaklık artışına bağlıdır. 2 oz
bakır 1 oz'un iki katı kalınlıktadır: aynı genişlikte iki kat kesit, kabaca yarı direnç.

Faz ve +BATT bakırı 40 A tepe / 30 A sürekli için 2 oz'a göre hesaplandı. 1 oz ile bu yollar ya iki
kat geniş olmalıydı (yer yok) ya da çok ısınırdı.

**Bedeli:** Kalın bakırı ince aralıkla aşındırmak zordur. Birçok üretici 2 oz için en az 0.2 mm,
bazıları 0.25 mm aralık ister. 0.25 mm ile yeniden yönlendirme denendi ama 2 katmanda tamamlanmadı
(LQFP-100 ve yoğun analog bölge). **Siparişten önce üreticiye 2 oz'da 0.2 mm yapıp yapmadığı
sorulmalı** (`MANUFACTURING.md`).

## Yalıtım aralıkları (IPC-2221B)

İki iletken arasındaki gerilim farkı arttıkça aralarındaki mesafe de artmalıdır; yoksa nem, toz ve
kirlenmeyle yüzeyden atlama (arc) veya sızıntı olabilir. IPC-2221B Tablo 6-1:

| Durum | Gerilim | En az aralık |
|---|---|---|
| B2: dış katman, kaplamasız | 31–150 V | **0.6 mm** |
| B4: kalıcı polimer kaplamalı | 31–150 V | 0.13 mm |
| A6: kaplamasız bileşen ucu | 51–100 V | 0.5 mm |

Kartta 48 V (ve rejeneratif frenlemede 55+ V) taşıyan netler **HV sınıfında** toplanır:
+BATT, SW_x, HB_x, HO_x, G_xH, GOFF_xH, SNB_x, BUCK12_SW. Toplam **20 net**. Bu netlerin diğer
her şeye mesafesi 0.6 mm'dir.

**Bilinçli istisnalar** (`kicad/sem-g4-driver.kicad_dru` dosyasında, her biri gerekçesiyle):

| İstisna | Aralık | Gerekçe |
|---|---|---|
| XL7015'in kendi pinleri | 0.3 mm | Parçanın pin aralığı 0.34 mm; yalnız kılıf içinde geçerli |
| Aynı fazın yüzen kapı alanı (ör. HO_A–HB_A–G_AH) | 0.2 mm | Bu netlerin hepsi SW_x ile birlikte yüzer, aralarındaki fark ≤ 12 V |
| +12V ile HB_x (bootstrap düğümü) | 0.5 mm | Fark ~48–60 V; IPC A6 (51–100 V) 0.5 mm istiyor |

> **İpucu:** "Yüzen alan" kavramı önemli: HB_A ile HO_A'nın GND'ye göre gerilimi 60 V'a kadar
> çıkar, ama **birbirlerine göre** farkları bootstrap gerilimini (~12 V) geçmez. Yalıtım,
> iki iletkenin **birbirine göre** gerilimine göre seçilir.

## GND

2 katmanlı kartta ayrı bir GND katmanı yoktur. Bunun yerine her iki yüzdeki boş alanlar GND ile
**doldurulur** (copper pour) ve 3 mm aralıklı via'larla birbirine **dikilir** (`stitch_gnd.py`):

- Bu, dönüş akımlarına düşük empedanslı bir yol verir.
- Pedsiz, çok küçük (< 10 mm²) GND adacıkları beslenmez: anten gibi davranırlar.
- Tek bir via'ya asılı büyük adacıklara ikinci via eklenir.
- MCU'nun altındaki GND adası ana dökümle birleştirilmiştir.

**Analog ve güç dönüşü:** Şönt ölçümü, güç akımının geçtiği GND bakırına değil, Kelvin hatlarıyla
doğrudan şönt pedine bağlanır (Bölüm 7). Böylece güç GND'sindeki gerilim düşümleri ölçüme girmez.

## Kelvin çiftleri

SHx_P/N (şönt → kuvvetlendirici girişi) ve ISx_P/N (direnç ağı → op-amp) hatları **0.25 mm yol,
0.2 mm aralıkla bitişik çift** olarak `pair_route.py` ile çizilir ve kilitlenir. Otomatik
yönlendirici (Freerouting) onlara dokunmaz. Net-tie parçaları, güç bakırı ile ölçüm hattının
şönt pedinde birleştiği tek noktayı tanımlar; net-tie köprülerinin çevresi dökümden korunur.

## Yasak bölgeler (keepout)

| Nerede | Neden |
|---|---|
| Montaj deliklerinin çevresi, Ø8 mm, iki katman | Metal vida ve rondela 48 V'u GND'ye kısa devre yapmasın |
| Net-tie köprüleri | Döküm, Kelvin ayrımını bozmasın |
| MCU gövdesinin altı | Pin fan-out'u ve ısıl ped düzeni için |

## Dış incelemeden çıkan dersler

Kart, bir mühendisin gözden geçirmesinden ve bağımsız bir denetimden sonra düzeltildi
(`REV031_ANALIZ.md` §10). En öğretici bulgular:

1. **"DRC 0 hata" her zaman güvenli demek değildir.** HV net sınıfı desenleri, hiyerarşik net
   adlarını (`/Üç fazlı güç katı/HB_A`) yakalamıyordu. Yani 0.6 mm kuralı aslında çoğu 48 V
   netine **uygulanmıyordu**. Desenler düzeltilince DRC 83 ihlal gösterdi. 49'u yüzen alan içi
   (istisna yazıldı), gerisi elle açıldı.
2. **Montaj deliklerinde bakır.** Netsiz NPTH delikler dökümle çevriliydi: +BATT, delik kenarına
   0.25 mm mesafedeydi. DRC netsiz deliği ihlal saymıyordu. Şimdi Ø8 mm yasak bölge var.
3. **Gerber paketinde iç katmanlar.** Boş In1/In2 dosyaları zip'teydi; üretici kartı 4 katman diye
   fiyatlayabilirdi. Kaldırıldı.
4. **Kelvin hatları ayrı yollardan gidiyordu** (döngü alanı büyük). Bitişik çifte geçildi.
5. **Test noktası yoktu.** 11 hata ayıklama test noktası eklendi (Bölüm 17).

**Ders:** Otomatik kontrol, ancak kurallar doğru yazılmışsa işe yarar. Her kuralı bir kez "kasıtlı
ihlal" yaparak test etmek iyi bir alışkanlıktır.

<div class="warn">
<b>Dikkat:</b> Bazı düzeltmeler elle yapıldı (<code>REV031_ANALIZ.md</code> §10.4). Kartı
<code>build.sh --pcb --force</code> ile sıfırdan yeniden yönlendirmek bunları siler. Yalnız
<code>--fab</code> güvenlidir.
</div>

## Kendini sına

1. HO_A ile G_AH arasında 0.2 mm yeterliyken, HO_A ile GND arasında neden 0.6 mm gerekiyor?
2. Kart konformal kaplama (lak) ile kaplanırsa hangi IPC satırı geçerli olur?
3. 2 oz bakır üreticide 0.25 mm aralık şart koşulursa iki seçenek nedir?
4. Montaj deliğinin çevresinde neden yalnızca lehim maskesine güvenilmiyor?
5. Kelvin hatlarının otomatik yönlendiriciye bırakılmasının riski nedir?

## Tezgâhta

- Kart geldiğinde, enerji vermeden önce büyüteçle HV bölgesine bak: lehim artığı, köprü, ezik
  maske var mı?
- Multimetreyle +BATT–GND, +12V–GND, +5V–GND, +3V3–GND dirençlerini ölç. Hiçbiri kısa devre
  olmamalı. (+BATT–GND kondansatörler yüzünden önce düşük okur, sonra yükselir.)
