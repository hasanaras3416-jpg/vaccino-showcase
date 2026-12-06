# SEM-G4 Motor Sürücü — Yönetici Özeti

**Vaccino Shell Eco-marathon takımı · rev 0.3.1 · Aralık 2026**

## Kısaca

Takım, aracın motorunu sürecek elektronik kartı (motor sürücü) kendisi tasarladı. rev 0.3'te **bütün parçalar Türkiye'den, çoğunlukla stoktan** alınabilecek şekilde yeniden seçildi ve kart yerli üreticilerin rahatça yapabileceği **2 katmana** indirildi. rev 0.3.1'de, üretimden önceki son incelemede bulunan akım ve ısınma riskleri giderildi: daha güçlü MOSFET sürücüleri, daha büyük kondansatörler, termostatlı fan ve kısa süreli 40 A artırma. Tasarım tamamlandı, üretim dosyaları hazır, bilgisayar testlerinin hepsi geçti. Kart henüz fiziksel olarak üretilmedi. İlk adım olarak **5 adet prototip için onay** istiyoruz.

![SEM-G4 kartı, üst yüz](pcb_routed.png)

## Ne yaptık

| | |
|---|---|
| **Ne** | 48 V, 1000 W, 3 fazlı motor sürücü kartı, 150 × 100 mm |
| **Hangi motor için** | Aracımızın 48 V / 1000 W / 20 A diferansiyelli motoru. Motor hazır bir sürücüyle denendi: boşta 1.5 A, frenle yüklendiğinde en fazla 20 A |
| **Nasıl kontrol edilir** | Pedal veya aracın ana bilgisayarı, araçtaki STM32F üzerinden gaz komutu gönderir. Sürücü anlık akım, sıcaklık, hız ve enerji verisini geri yollar |
| **Güvenlik** | Acil durdurma girişi motoru donanımla keser (kablo koparsa da keser). Aşırı akım (~60 A) ve aşırı gerilim (57.5 V) donanımla, sıcaklık, düşük gerilim ve haberleşme kopması yazılımla korunur |
| **Parçalar** | Hepsi yurt içinden; ana kaynak direnc.net. Parça parça bağlantılar ve yedekler: Yurt İçi Tedarik Listesi |

**Neden kendi sürücümüz:** Yarışmada asıl ölçüt enerji verimliliği. Kendi sürücümüzle verimi ölçebiliyor, her sürüşün enerji ve sıcaklık verisini kaydedebiliyor, otonom sürüş bilgisayarını doğrudan bağlayabiliyoruz. Hazır bir sürücüde bu verilere ve ayarlara erişim sınırlıdır.

## rev 0.3.1'de ne değişti (üretim öncesi inceleme)

| Bulgu | Yapılan |
|---|---|
| MOSFET sürücüsü zayıftı; sıcak MOSFET'te kısmi kısa devre riski | Daha güçlü IR2110S sürücü + hızlı kapama devresi. Simülasyonda risk kalmadı, anahtarlama kaybı ~%30 azaldı |
| Kondansatörler sürekli 20 A'de fazla ısınıyordu | 4× 470 µF (daha büyük), fanla sınırın içinde |
| Yokuşta akım payı azdı | Kısa süreli 40 A (~25 s), sonra otomatik olarak 30 A. 0–30 km/s 19.7 s'den 14.1 s'ye indi |
| Sürekli yüksek yükte soğutma | Termostatlı 12 V fan; sıcaklık doğrudan MOSFET barasından ölçülüyor |
| Anahtarlamada gerilim tepeleri | Her faza RC snubber: tepe 95 V'tan 73 V'a (MOSFET 100 V) |

Ayrıntı: Rev 0.3.1 Analizi.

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
| Devre şeması | ✅ Tamamlandı, otomatik doğrulamadan geçti (258 parça) |
| Kart çizimi (PCB) | ✅ Tamamlandı; tasarım kuralları kontrolü 0 hata |
| Kartın yazılımı | ✅ Yeni işlemciye taşındı, derleniyor; sanal ortamda 18 sürüş senaryosu (49 kontrol) geçti |
| Devre simülasyonları | ✅ 42 kontrolün hepsi geçti |
| Yurt içi tedarik listesi | ✅ Hazır; birkaç parçada stok teyidi gerekiyor |
| Prototip üretimi | ⏳ Onay bekliyor |
| Fiziksel test ve araçta deneme | ⏳ Prototip geldikten sonra |

## Simülasyonda performans

Bunlar bilgisayar simülasyonu sonuçlarıdır. Araç ağırlığı (170 kg) ve aerodinamik değerler tahmindir; gerçek değerler mekanik ekipten gelince güncellenecek. Yazılımdaki faz akımı sınırı 40 A kısa süreli, 30 A sürekli (motor etiketi 20 A).

| Ölçüt | Sonuç |
|---|---|
| 0–30 km/s (tam gaz) | 14.1 s |
| Azami hız (düz yol) | 45 km/s |
| 20 km/s sabit hızda tüketim | 4.9 Wh/km |
| Yarış tarzı sürüş (hızlan–süzül), 2 km | 7.4 Wh/km, ortalama 24 km/s |
| Frenlemede geri kazanılan enerji | %58 |
| Yokuş | %4'ü sürekli, %5'i ~25 saniyeliğine çıkabiliyor (motorun kendi sınırı) |

## Maliyet (tahmini)

| Kalem | 5 kart toplamı |
|---|---|
| Elektronik bileşenler (%10 yedek dahil) | 252 USD |
| Kart üretimi + dizgi (yurt içi, tahmin, 2 oz bakır) | 195 USD |
| Mekanik, soğutucu bara, fan, kablo, bağlantı malzemesi | 79 USD |
| **Toplam** | **526 USD** (kart başı ~99 USD) |

TL karşılığı, 42 TL/USD varsayımıyla yaklaşık **22.100 TL** (kart başı ~4.400 TL). rev 0.3'e göre +54 USD: güçlü sürücüler, büyük kondansatörler, kalın bakır, fan. Ana parçaların fiyatları direnc.net'ten (KDV dahil) alındı, diğerleri tahmindir. Kesin fiyat üretici teklifi ve sipariş günündeki stokla belli olur. Ayrıntı: `SEM-G4_Maliyet.xlsx`.

## Riskler ve önlemler

| Risk | Önlem |
|---|---|
| İlk prototipte montaj veya tasarım hatası | 5 adet: biri hata ayıklamaya, biri yedeğe. Kart, akım sınırlı güç kaynağıyla adım adım çalıştırılacak (prosedür hazır) |
| Bazı parçalarda stok bitmesi | direnc.net'te birkaç parçada "tükendi" görüldü; her biri için yurt içi yedek yazıldı. Sipariş günü stok kontrol edilecek |
| Kart ısınması | Normal kullanımda (6 A) kayıp ~3.5 W, fan gerekmez. Sürekli 20 A'de ~18 W: fan otomatik açılır. Isı hesapları tahmindir; ilk kartta 10/15/20 A'de ölçülecek |
| Sürekli yüksek yükte kondansatör zorlanması | 470 µF'a büyütüldü; fanla sınırın içinde. Alınacak markanın değerleri kontrol edilecek |
| Dik yokuş | %4 sürekli, %5 yaklaşık 25 s çıkılabiliyor. Daha uzun %5 yokuşta sınır motorun kendisi; pist profili kontrol edilmeli |
| Yazılım hataları motoru zorlar | Sanal testler geçti; ilk denemelerde akım sınırı düşük tutulacak, teker havada test |
| Shell logosunun kartta kullanımı | Organizasyonun marka kurallarıyla teyit edilecek |

## Sizden istediğimiz

1. **5 adet prototip ve ~526 USD (~22.100 TL) bütçe onayı.**
2. Test için ekipman erişimi: akım sınırlı laboratuvar güç kaynağı, osiloskop, ST-Link V2 programlayıcı (yurt içinde ~150–300 TL).

## Sonraki adımlar

1. Parçaların stok teyidi ve siparişi, PCB üreticisinden teklif.
2. Kartlar gelince görsel kontrol ve adım adım enerji verme.
3. Masada motor testi (teker havada), akım ve sıcaklık ölçümleri.
4. Araçta deneme sürüşü ve enerji tüketimi ölçümü.
