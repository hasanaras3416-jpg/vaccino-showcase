# SEM-G4 Motor Sürücü — Yönetici Özeti

**Vaccino Shell Eco-marathon takımı · rev 0.3 · Aralık 2026**

## Kısaca

Takım, aracın motorunu sürecek elektronik kartı (motor sürücü) kendisi tasarladı. rev 0.3'te **bütün parçalar Türkiye'den, çoğunlukla stoktan** alınabilecek şekilde yeniden seçildi ve kart yerli üreticilerin rahatça yapabileceği **2 katmana** indirildi. Tasarım tamamlandı, üretim dosyaları hazır, bilgisayar testleri geçti. Kart henüz fiziksel olarak üretilmedi. İlk adım olarak **5 adet prototip için onay** istiyoruz.

![SEM-G4 kartı, üst yüz](pcb_routed.png)

## Ne yaptık

| | |
|---|---|
| **Ne** | 48 V, 1000 W, 3 fazlı motor sürücü kartı, 150 × 100 mm |
| **Hangi motor için** | Aracımızın 48 V / 1000 W / 20 A diferansiyelli motoru. Motor hazır bir sürücüyle denendi: boşta 1.5 A, frenle yüklendiğinde en fazla 20 A |
| **Nasıl kontrol edilir** | Pedal veya aracın ana bilgisayarı, araçtaki STM32F üzerinden gaz komutu gönderir. Sürücü anlık akım, sıcaklık, hız ve enerji verisini geri yollar |
| **Güvenlik** | Acil durdurma girişi motoru donanımla keser (kablo koparsa da keser). Aşırı akım (45 A) ve aşırı gerilim (57.5 V) donanımla, sıcaklık, düşük gerilim ve haberleşme kopması yazılımla korunur |
| **Parçalar** | Hepsi yurt içinden; ana kaynak direnc.net. Parça parça bağlantılar ve yedekler: Yurt İçi Tedarik Listesi |

**Neden kendi sürücümüz:** Yarışmada asıl ölçüt enerji verimliliği. Kendi sürücümüzle verimi ölçebiliyor, her sürüşün enerji ve sıcaklık verisini kaydedebiliyor, otonom sürüş bilgisayarını doğrudan bağlayabiliyoruz. Hazır bir sürücüde bu verilere ve ayarlara erişim sınırlıdır.

## rev 0.3'te ne değişti

| İstek | Yapılan |
|---|---|
| Bütün parçalar yurt içinden | Yurt dışında kalan parçalar yerli stoktakilerle değiştirildi: işlemci STM32F407, MOSFET IRFB4110, sürücü IR2104, besleme XL7015 + MP1584 |
| Kart daha kolay üretilsin | 4 katmandan **2 katmana** inildi; en ince yol ve aralık 0.2 mm |
| Programlama kablosu kolay takılsın | Programlama girişi 1.27 mm yerine **2.54 mm** standart pin, kart kenarında |
| CAN koruması yurt içinden | SM712 koruma diyodu (direnc.net'te var) |
| İşlemci daha boş alana, kristal yakına | İşlemci kartın sağında boş bir alanda; kristal pinlerinin hemen yanında |

## Durum

| Aşama | Durum |
|---|---|
| Devre şeması | ✅ Tamamlandı, otomatik doğrulamadan geçti (234 parça) |
| Kart çizimi (PCB) | ✅ Tamamlandı; tasarım kuralları kontrolü sonucu Test Raporu'nda |
| Kartın yazılımı | ✅ Yeni işlemciye taşındı, derleniyor; sanal ortamda 16 sürüş senaryosu geçti |
| Devre simülasyonları | ✅ 23 kontrolden 21'i geçti; kalan 2'si sürekli 20 A yükte (bkz. Riskler) |
| Yurt içi tedarik listesi | ✅ Hazır; birkaç parçada stok teyidi gerekiyor |
| Prototip üretimi | ⏳ Onay bekliyor |
| Fiziksel test ve araçta deneme | ⏳ Prototip geldikten sonra |

## Simülasyonda performans

Bunlar bilgisayar simülasyonu sonuçlarıdır. Araç ağırlığı (170 kg) ve aerodinamik değerler tahmindir; gerçek değerler mekanik ekipten gelince güncellenecek. Yazılımdaki faz akımı sınırı 30 A (motor etiketi 20 A).

| Ölçüt | Sonuç |
|---|---|
| Azami güç (30 A sınırında) | ~880 W mekanik |
| Azami hız (düz yol) | 45 km/s |
| 20 km/s sabit hızda tüketim | 5.0 Wh/km |
| Yarış tarzı sürüş (hızlan–süzül), 2 km | 7.4 Wh/km, ortalama 24 km/s |
| Frenlemede geri kazanılan enerji | %57 |

## Maliyet (tahmini)

| Kalem | 5 kart toplamı |
|---|---|
| Elektronik bileşenler (%10 yedek dahil) | 248 USD |
| Kart üretimi + dizgi (yurt içi, tahmin) | 165 USD |
| Mekanik, soğutucu bara, kablo, bağlantı malzemesi | 59 USD |
| **Toplam** | **472 USD** (kart başı ~88 USD) |

TL karşılığı, 42 TL/USD varsayımıyla yaklaşık **19.800 TL** (kart başı ~4.000 TL). Ana parçaların fiyatları direnc.net'ten (KDV dahil) alındı, diğerleri tahmindir. Kesin fiyat üretici teklifi ve sipariş günündeki stokla belli olur. Ayrıntı: `SEM-G4_Maliyet.xlsx`.

## Riskler ve önlemler

| Risk | Önlem |
|---|---|
| İlk prototipte montaj veya tasarım hatası | 5 adet: biri hata ayıklamaya, biri yedeğe. Kart, akım sınırlı güç kaynağıyla adım adım çalıştırılacak (prosedür hazır) |
| Bazı parçalarda stok bitmesi | direnc.net'te birkaç parçada "tükendi" görüldü; her biri için yurt içi yedek yazıldı. Sipariş günü stok kontrol edilecek |
| Kart ısınması | Normal kullanımda (6 A) kayıp ~5 W; MOSFET'ler alüminyum soğutucu baraya bağlı. Sürekli 20 A'de ~22 W: kutu havalandırması gerekir. İlk testlerde ölçülecek |
| Sürekli yüksek yükte kondansatör zorlanması | 6 A'de sorun yok; sürekli 20 A'de sınırın üstünde. Gerekirse daha dayanıklı kondansatör serisi seçilecek |
| Dik yokuş | 30 A sınırıyla simülasyonda ~%4 eğim çıkılabiliyor; gerekirse sınır yazılımdan 40 A'e çıkarılabilir |
| Yazılım hataları motoru zorlar | Sanal testler geçti; ilk denemelerde akım sınırı düşük tutulacak, teker havada test |
| Shell logosunun kartta kullanımı | Organizasyonun marka kurallarıyla teyit edilecek |

## Sizden istediğimiz

1. **5 adet prototip ve ~472 USD (~19.800 TL) bütçe onayı.**
2. Test için ekipman erişimi: akım sınırlı laboratuvar güç kaynağı, osiloskop, ST-Link V2 programlayıcı (yurt içinde ~150–300 TL).

## Sonraki adımlar

1. Parçaların stok teyidi ve siparişi, PCB üreticisinden teklif.
2. Kartlar gelince görsel kontrol ve adım adım enerji verme.
3. Masada motor testi (teker havada), akım ve sıcaklık ölçümleri.
4. Araçta deneme sürüşü ve enerji tüketimi ölçümü.
