# SEM-G4 Motor Sürücü — Yönetici Özeti

**Vaccino Shell Eco-marathon takımı · rev 0.2 · Aralık 2026**

## Kısaca

Takım, aracın motorunu sürecek elektronik kartı (motor sürücü) kendisi tasarladı. **Tasarım tamamlandı ve üretim dosyaları fabrikaya verilmeye hazır.** Bütün bilgisayar testleri geçti. Kart henüz fiziksel olarak üretilmedi. İlk adım olarak **5 adet prototip siparişi için onay** istiyoruz.

![SEM-G4 kartı, üst yüz](pcb_routed.png)

## Ne yaptık

| | |
|---|---|
| **Ne** | 48 V, 1000 W, 3 fazlı motor sürücü kartı, 140 × 100 mm |
| **Hangi motor için** | Aracımızın 48 V / 1000 W / 20 A diferansiyelli motoru. Motor hazır bir sürücüyle denendi: boşta 1.5 A, frenle yüklendiğinde en fazla 20 A |
| **Nasıl kontrol edilir** | Pedal veya aracın ana bilgisayarı, araçtaki STM32F üzerinden gaz komutu gönderir. Sürücü anlık akım, sıcaklık, hız ve enerji verisini geri yollar |
| **Güvenlik** | Acil durdurma girişi donanımla motoru keser (kablo koparsa da keser). Aşırı akım, aşırı sıcaklık, düşük/yüksek gerilim ve haberleşme kopması korumaları var |

**Neden kendi sürücümüz:** Yarışmada asıl ölçüt enerji verimliliği. Kendi sürücümüzle verimi ölçebiliyor, her sürüşün enerji ve sıcaklık verisini kaydedebiliyor, otonom sürüş bilgisayarını doğrudan bağlayabiliyoruz. Hazır bir sürücüde bu verilere ve ayarlara erişim sınırlıdır.

## Durum

| Aşama | Durum |
|---|---|
| Devre şeması | ✅ Tamamlandı, otomatik doğrulamadan geçti |
| Kart çizimi (PCB) | ✅ Tamamlandı; fabrika kuralları kontrolünde 0 hata |
| Kartın yazılımı | ✅ Yazıldı, derleniyor; sanal ortamda 16 sürüş senaryosu geçti |
| Devre simülasyonları | ✅ 22 kontrolden 20'si geçti; kalan 2'si motorumuzun ihtiyacının üstünde bir yükte |
| Dış inceleme | ✅ Bir mühendis arkadaşın iki yorumu (yol köşeleri, USB) uygulandı |
| Prototip üretimi | ⏳ Onay bekliyor |
| Fiziksel test ve araçta deneme | ⏳ Prototip geldikten sonra |

## Simülasyonda performans

Bunlar bilgisayar simülasyonu sonuçlarıdır. Araç ağırlığı (170 kg) ve aerodinamik değerler tahmindir; gerçek değerler mekanik ekipten gelince güncellenecek.

| Ölçüt | Sonuç |
|---|---|
| Azami güç | 1023 W |
| Azami hız (düz yol) | 45 km/s |
| 20 km/s sabit hızda tüketim | 4.9 Wh/km |
| Yarış tarzı sürüş (hızlan–süzül), 2 km | 7.2 Wh/km, ortalama 24 km/s |
| Frenlemede geri kazanılan enerji | %59 |

## Maliyet (tahmini)

| Kalem | 5 kart toplamı |
|---|---|
| Elektronik bileşenler (%10 yedek dahil) | 278 USD |
| Kart üretimi + fabrikada dizgi (montaj) | 207 USD |
| Mekanik, kablo, bağlantı malzemesi | 70 USD |
| **Toplam** | **555 USD** (kart başı ~104 USD) |

Fiyatlar 2025–2026 distribütör seviyelerine göre tahmindir; kesin fiyat fabrika teklifiyle belli olur. Gümrük ve vergi dahil değildir. TL karşılığı, 42 TL/USD varsayımıyla yaklaşık **23.300 TL**. Ayrıntı: `SEM-G4_Maliyet.xlsx`.

## Riskler ve önlemler

| Risk | Önlem |
|---|---|
| İlk prototipte montaj veya tasarım hatası | 5 adet sipariş: biri hata ayıklamaya, biri yedeğe ayrılır. Kart, akım sınırlı güç kaynağıyla adım adım çalıştırılacak (prosedür hazır) |
| Parça stok sorunu | Ana parçaların eşdeğerleri belirlendi; sipariş öncesi fabrikayla stok teyidi |
| Yazılım hataları motoru zorlar | Sanal testler geçti; ilk denemelerde akım sınırı düşük (25 A) tutulacak, teker havada test |
| Kart ısınması | Hesaplanan kayıp normal kullanımda ~1.5 W; soğutucu gerekmiyor. İlk testlerde ölçülecek |
| Shell logosunun kartta kullanımı | Organizasyonun marka kurallarıyla teyit edilecek |

## Sizden istediğimiz

1. **5 adet prototip siparişi ve ~555 USD bütçe onayı** (gümrük hariç).
2. Test için ekipman erişimi: akım sınırlı laboratuvar güç kaynağı, osiloskop, ST-Link programlayıcı (~10–20 USD, yoksa alınmalı).

## Sonraki adımlar

1. Fabrikadan teklif ve stok teyidi, sipariş.
2. Kartlar gelince görsel kontrol ve adım adım enerji verme.
3. Masada motor testi (teker havada), akım ve sıcaklık ölçümleri.
4. Araçta deneme sürüşü ve enerji tüketimi ölçümü.
