<div class="cover">
<div class="cover-kicker">Vaccino · Shell Eco-marathon</div>
<div class="cover-title">SEM-G4 Motor Sürücüsü</div>
<div class="cover-sub">48 V / 1 kW fırçasız DC (BLDC) sürücüyü<br>baştan sona, adım adım öğrenmek için ders kitabı</div>
<div class="cover-meta">Kart sürümü rev 0.3.1 · Yazılım 0.4 · Aralık 2026</div>
<div class="cover-box">
<b>Bu kitap kimin için?</b> Devreyi kendisi kurup çalıştıracak, ölçüp arıza arayacak ve
gerektiğinde değiştirecek ekip üyesi için. Ohm yasasını bilmek yeterli; geri kalan her şey
sırayla anlatılıyor.
</div>
<div class="cover-warn">
<b>Dürüstlük notu:</b> Kart henüz üretilip tezgâhta denenmedi. Kitaptaki sayılar şemadan,
hesaplardan, SPICE ve yazılım-döngüde (SIL) benzetimlerden geliyor. Tahmin olan değerler her
yerde <b>TAHMİN</b> diye işaretli. Bunlar ilk ölçümlerde doğrulanmalı.
</div>
</div>

<div class="toc-page">

# İçindekiler {.unnumbered}

| Bölüm | Konu | Ne öğreneceksin |
|---|---|---|
| 0 | Bu kitap nasıl çalışılır | Çalışma planı, işaretler |
| 1 | Büyük resim ve kart turu | Kartın 9 bölgesi, enerji ve bilgi akışı |
| 2 | Elektrik tazelemesi | Kondansatör, bobin, diyot, MOSFET, op-amp, karşılaştırıcı |
| 3 | BLDC motor nasıl döner | Kutup çifti, hall sensörleri, zıt EMK |
| 4 | Yarım köprü ve üç fazlı evirici | PWM, ölü zaman, iletim kaybı |
| 5 | Kapı sürme ve bootstrap | IR2110S, kapı dirençleri, yüzen besleme |
| 6 | Anahtarlama, çınlama, snubber, DC link | Parazitik endüktans, RC snubber, kondansatör ripple'ı |
| 7 | Akım ölçümü | Şönt, Kelvin bağlantısı, fark kuvvetlendiricisi |
| 8 | Donanım korumaları | LM393, 74HC00, ESTOP zinciri, doğruluk tablosu |
| 9 | Besleme zinciri | 48 → 12 → 5 → 3.3 V, buck çalışma ilkesi |
| 10 | Mikrodenetleyici, TIM1 ve ADC zamanlaması | Merkez hizalı PWM, ADC tetiği |
| 11 | FOC yazılımı adım adım | Clarke, Park, PI, SVPWM, hall açı kestirimi, durum makinesi |
| 12 | Yazılım korumaları | Sınırlar, I²t, fan, stall, iletişim kesilmesi |
| 13 | Haberleşme | UART, COBS, CRC16 |
| 14 | Isıl tasarım | Kayıplar, ısıl direnç, fan |
| 15 | PCB tasarımı | 2 oz bakır, yalıtım aralıkları, GND, Kelvin çiftleri |
| 16 | Doğrulama | SPICE ve SIL neyi kanıtlar, neyi kanıtlamaz |
| 17 | Tezgâh laboratuvarı | İlk enerji verme, beklenen test noktası değerleri |
| 18 | Arıza arama rehberi | Belirti → sebep → ölçüm |
| 19 | Sözlük | Terimler |
| 20 | Cevap anahtarı | Bütün soruların cevapları |

</div>

# Bu kitap nasıl çalışılır

## Hedef

Bu kitabın sonunda şunları yapabilmelisin:

1. Karttaki her bloğun ne işe yaradığını ve neden orada olduğunu anlatmak.
2. Kartın üzerindeki önemli değerleri (12.36 V, 23.5 mV/A, 59.5 A, 400 ns, 20 kHz…) kendin hesaplamak.
3. Kartı ilk kez güvenle enerjilendirmek ve her test noktasında ne görmen gerektiğini bilmek.
4. Bir arıza olduğunda nereden başlayacağını bilmek.
5. Yazılımın motoru nasıl döndürdüğünü (FOC) adım adım izlemek.

## Her bölümün yapısı

Bölümler hep aynı sırayla ilerler:

- **Hedefler:** Bölüm bitince neyi bileceğin.
- **Kavram:** Konunun genel anlatımı. Bu kart olmasa da geçerli bilgi.
- **Bu kartta:** Aynı konunun SEM-G4'teki gerçek parçaları ve değerleri.
- **Hesap örneği:** Karttaki bir değeri sayılarla birlikte adım adım çıkarırız.
- **Kendini sına:** Birkaç soru. Cevaplar Bölüm 20'de.
- **Tezgâhta:** Kart geldiğinde bu konuyla ilgili neyi ölçeceğin.

## İşaretler

> **İpucu** kutuları sarı kenarlıdır: kısa yol, akılda tutma yolu.

<div class="warn">
<b>Dikkat</b> kutuları kırmızıdır: yanlış yapılırsa bir şey yanar veya biri yaralanır.
</div>

<div class="note">
<b>TAHMİN</b> etiketi taşıyan değer ölçülmedi. Motor parametreleri ve ısıl değerler
böyledir.
</div>

## Önerilen çalışma planı

| Gün | Bölümler | Yaklaşık süre |
|---|---|---|
| 1 | 0, 1, 2 | 2 saat |
| 2 | 3, 4 | 2 saat |
| 3 | 5, 6 | 2 saat |
| 4 | 7, 8 | 2.5 saat |
| 5 | 9, 10 | 2 saat |
| 6 | 11 | 3 saat (en yoğun bölüm) |
| 7 | 12, 13, 14 | 2 saat |
| 8 | 15, 16 | 1.5 saat |
| 9 | 17, 18 ve kart elindeyse uygulama | 3 saat |

Her bölümün sonunda soruları **cevaba bakmadan** çöz. Bir soruyu yapamıyorsan bölümü tekrar
oku, sonra cevap anahtarına bak. Hesap sorularını kâğıt kalemle yap: hesap makinesi yeter.

## Yanında açık tutman gereken dosyalar

Bu kitap depodaki şu dosyalara dayanıyor. Bir değerden şüphelenirsen asıl kaynak onlardır:

| Dosya | İçerik |
|---|---|
| `docs/schematic.pdf` | Şemanın tamamı (kitaptaki çizimler sadeleştirilmiş öğretim çizimleridir) |
| `firmware/driver/core/mc_config.h` | Yazılımdaki bütün sınırlar ve motor değerleri |
| `firmware/driver/core/mc.c` | FOC denetim çekirdeği |
| `docs/REV031_ANALIZ.md` | Rev 0.3.1 akım, ısıl ve yalıtım analizi |
| `docs/FIRMWARE.md` | Protokol, güvenlik tablosu, testler |
| `docs/MANUFACTURING.md` | Üretim, test noktası koordinatları |
| `sim/spice/results.md` | SPICE sonuçları |

<div class="note">
Kitaptaki devre çizimleri <b>öğretim amaçlı sadeleştirilmiş</b> çizimlerdir. Parça
numaraları, bypass kondansatörleri ve bazı yardımcı dirençler atlanmıştır. Lehimleme veya
ölçüm yaparken her zaman <code>docs/schematic.pdf</code> ve KiCad dosyası esas alınır.
</div>
