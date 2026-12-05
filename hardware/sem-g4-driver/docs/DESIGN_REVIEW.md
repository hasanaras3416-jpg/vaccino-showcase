# SEM-G4 rev 0.3 — Üretim Öncesi Tasarım İncelemesi

**Kart:** SEM-G4, 48 V / 1 kW, 3 fazlı BLDC/PMSM motor sürücü (Shell Eco-marathon)
**Tarih:** 2026-12-05  **Revizyon:** rev 0.3  **Kaynak:** `kicad/sem-g4-driver.kicad_pcb` (repo commit'i bu belgeyle aynı)
**Kapsam:** Şema, PCB yerleşimi ve yönlendirmesi, üretilebilirlik (DFM), montaj (DFA), test edilebilirlik (DFT), mekanik, yurt içi tedarik, firmware parametreleri.

> Bu inceleme dosyalar ve simülasyonlar üzerinden yapıldı. Kart henüz fiziksel olarak üretilip ölçülmedi. "Doğrulandı" denen her madde hangi araçla doğrulandığını söyler. Fiziksel ölçüm gerektiren maddeler Bölüm 7'de ayrıca listelenmiştir.

## 1. Sonuç

| Karar | Açıklama |
|---|---|
| **Üretime verilebilir (prototip partisi, 5 adet)** | DRC: 0 ihlal, 0 bağlantısız, 0 footprint hatası. Şema netlist'i tasarım amacıyla birebir. Sanal testler geçiyor; SPICE'ta iki madde sürekli 20 A rms yükte (Bölüm 6) |
| Siparişten önce yapılacak 3 iş | (1) Bütün parçaların sipariş günü stok kontrolü ([TEDARIK.md](TEDARIK.md)), (2) PCB üreticisine sipariş parametrelerinin teyidi ([MANUFACTURING.md](MANUFACTURING.md)), (3) alüminyum L baranın kesilip delinmesi. Ayrıntı: Bölüm 8 |

## 2. rev 0.3'te istenen değişiklikler ve yapılanlar

| İstek | Yapılan | Kanıt |
|---|---|---|
| Bütün parçalar yurt içinden, çoğunlukla stoktan | Yurt içinde bulunamayan STM32G474, BSC035N10NS5, LM5109B, LM5164, AP63205, TLV75733, 1 mΩ şönt, JST-PH yerine STM32F407VGT6, IRFB4110, IR2104S, XL7015, MP1584EN, AMS1117-3.3, 5 mΩ şönt, 2.54 mm tunik | `TEDARIK.md`: her ana parça için direnc.net bağlantısı, durum ve yedek |
| SWD 1.27 mm yerine 2.54 mm, erişilebilir | 1×5 2.54 mm erkek header (+3V3, SWDIO, SWCLK, GND, NRST), alt kenarda (102, 96) | Şema, PCB |
| CAN TVS'si yurt içinden | NUP2105L yerine SM712 (SOT-23, direnc.net'te var) | Şema |
| Mümkünse 2 katman | 2 katman. +BATT alt katmanda bant + parmak, faz bakırı üstte, GND iki katmanda döküm ve dikiş via'ları | Bölüm 3 |
| Yollar arası açılsın, 0.2 mm olabilir | En ince yol ve aralık 0.2 mm (rev 0.2'de 0.15 mm); sinyal yolları 0.25 mm | DRC kuralları |
| Entegre daha boş alana | MCU sağ orta bölgede (118, 70), çevresinde ~10 mm boşluk | PCB |
| Kristal MCU'ya yakın | 8 MHz kristal PH0/PH1 pinlerinin ~5 mm yanında, yük kondansatörleri hemen bitişiğinde | PCB |
| Şema sayfası çerçeveye sığsın (KiCad 10 ekran görüntüsü) | Kök sayfadaki bloklar ve notlar yeniden yerleştirildi | `docs/schematic.pdf` |

## 3. Katman yapısı: 2 katman

| Katman | İçerik |
|---|---|
| Üst (F.Cu) | Bütün SMD parçalar, sinyal yolları, her fazın SW ve SRC bakırı, faz başına +BATT parmağı, GND dökümü, MCU altında GND adası |
| Alt (B.Cu) | +BATT bandı (bara altında, bütün yüksek taraf drain'lerine) + her DC link kondansatörüne giden parmaklar, sinyal yolları, GND dökümü |

- **Neden 2 katman yeterli:** Şönt 1 mΩ yerine 5 mΩ seçildi; akım sinyali 31 mV/A, rev 0.2'nin 20 mV/A'sinden büyük ve dış kuvvetlendiricinin girişi Kelvin bağlantılı. Kesintisiz bir GND düzlemi yok; bunun yerine iki yüzdeki GND dökümleri 490 GND via'sıyla birleştirildi (327'si 3 mm ızgaralı dikiş via'sı). Gürültü payı ilk kartta ölçülmeli (Bölüm 7).
- **Bedeli:** Analog ölçüm 4 katmana göre daha gürültüye açık; MCU altında ayrı GND adası, şönt dönüşlerinde via ızgaraları ve alt katmana kilitli GND kolları bunu telafi etmek için eklendi.
- **Stack-up:** Standart 1.6 mm FR-4, 1 oz bakır (istenirse 2 oz). Empedans kontrolü gerekmez.

## 4. İnceleme kontrol listesi

### 4.1 Şema

| Kontrol | Sonuç | Kanıt |
|---|---|---|
| Netlist tasarım amacıyla aynı (açık/kısa devre, tek pinli net, beslenmeyen güç neti, eksik footprint) | ✅ 234 bileşen | `tools/verify.py` |
| MCU pin fonksiyonları (TIM1 CH1–3 + BKIN, ADC1/2/3, USART3, CAN1, I2C1, SWD) | ✅ | `PLAN.md` Bölüm 4 pin haritası |
| XL7015, MP1584EN, AMS1117 değerleri | ✅ | Datasheet uygulama devreleri (`PLAN.md` 3.7) |
| Akım ölçüm ofseti (VREF 1.65 V, tamponlu) | ✅ | SPICE 1.649 V |
| Donanım aşırı akım ve aşırı gerilim (LM393) | ✅ | SPICE: 45.07 A; OV eşiği hesapla 57.5 V |
| Acil durdurma (ESTOP) güvenli tarafta | ✅ | Kablo koparsa 1.2 ms içinde IR2104 ~SD düşer (SPICE). 74HC08 + TIM1 BKIN |
| Bootstrap beslemesi %97 doluluk oranında | ✅ | SPICE: VB–VS en az 12.96 V |
| Aşırı gerilim koruması | ✅ | SMBJ58A TVS (13S tam dolu 54.6 V) |
| BOOT0 güvenli seviye | ✅ | 10k pull-down, her zaman flash'tan açılır |

### 4.2 Güç yolu ve akım kapasitesi

| Kontrol | Sonuç | Açıklama |
|---|---|---|
| Batarya ve faz pabuçları | ✅ | M4, 4.3 mm kaplamalı delik, iki katmana bağlı |
| +BATT dağıtımı | ✅ | Alt katmanda üst kenar boyunca bant (bütün yüksek taraf drain'leri) ve her elektrolitiğe parmak; üstte parmak kopyaları |
| Faz bakırı (SW) ve SRC | ✅ | Üst katmanda faz başına poligon; alt taraf source'u dik şönte iner |
| Şönt GND dönüşü | ✅ | Faz başına via ızgarası ile alt GND'ye |
| Kelvin ölçüm (şönt → kuvvetlendirici) | ✅ | Net-tie ile şönt pedinin iç kenarından; net-tie köprüsü döküm ve diğer yollardan yasak bölgeyle korunuyor |
| MCU toprağı | ✅ | Üstte GND adası, VSS pinlerine kısa yollar, 9 via, alt katmanda iki kilitli GND kolu ile ana GND'ye |
| Yalıtım aralığı (48–60 V netleri) | ✅ | 0.6 mm (IPC-2221B, dış katman, kaplamasız, 31–150 V). XL7015'in kendi pinleri istisna (paket pin aralığı) |

### 4.3 Isıl tahmin (hesap, ölçüm değil)

| Çalışma noktası | Toplam kayıp | Yorum |
|---|---|---|
| 6 A faz (ölçtüğünüz nominal) | ~5 W | Çoğu IR2104'ün yavaş anahtarlamasından (MOSFET'lerde). TO-220'ler alüminyum barada; kutu havalandırmalı olmalı |
| 20 A faz (motor etiketi) | ~22 W | Kısa süreli bara karşılar. Sürekli 20 A için bara kutu dışına bakmalı veya şaseye termal pedle bağlanmalı. rev 0.4 önerisi: IR2110S gibi daha güçlü sürücü |

### 4.4 Yönlendirme kalitesi

| Ölçüm | Değer | Yorum |
|---|---|---|
| Yol uzunluğu | 5.95 m, 1 640 segment (üst 1 072, alt 568) | 2 katman için makul |
| En ince yol | 0.2 mm (yalnızca 5 kısa segment, MCU/IR2104 ped çıkışlarında) | Sinyal yollarının geneli 0.25 mm |
| Via | 742 adet; 490'ı GND | Güç via'ları 0.8/0.4 mm |
| 90° / dar açılı köşe | Pah kırıldı (2 geçiş) | Üretim ve EMI için |
| MCU GND adası | Tek parça, alt yüze 2 kol | Kristal ve ayırma kapasitörleri bu adada |

### 4.5 Üretilebilirlik (DFM)

| Kural | Tipik yurt içi 2 katman sınırı | Kartta | Durum |
|---|---|---|---|
| Yol / aralık | ~0.15 / 0.15 mm | 0.2 / 0.2 mm | ✅ |
| Via delik / çap | ~0.3 / 0.6 mm | 0.3 / 0.6–0.65 mm, 0.4 / 0.8 mm | ✅ |
| Delik–delik | 0.5 mm | 0.577 mm | ✅ |
| Bakır–kenar | 0.3–0.5 mm | ≥ 0.5 mm (DRC) | ✅ |
| Silkscreen ped üzerinde | Olmamalı | Yok (DRC) | ✅ |
| Via'lar | Kapalı (tented) | Kapalı | ✅ |

### 4.6 Montaj (DFA)

| Kontrol | Sonuç |
|---|---|
| SMD parçalar | **Tek yüz** (hepsi üstte), 204 parça, 0805 pasifler. Elle de lehimlenebilir |
| THT parçalar | 6× TO-220, 4× elektrolitik, 7× tunik konnektör, 1× SWD header, RESET butonu |
| Fiducial | 3 adet |
| Polarite işaretleri | Elektrolitik "+", diyot katot, LED ve entegre pin-1 işaretleri silkscreen'de |
| Montaj sırası | Önce L bara karta, sonra TO-220'ler izoleli olarak baraya, en son bacak lehimi (`MANUFACTURING.md` 4) |

### 4.7 Test edilebilirlik (DFT)

| Öğe | Durum |
|---|---|
| Test noktaları | +BATT, +12V, +5V, +3V3, GND (Ø1.5 mm ped) |
| Programlama / hata ayıklama | 1×5 2.54 mm SWD, ST-Link V2 ile dişi-dişi jumper kablo |
| Durum göstergesi | PWR, RUN, FAULT LED'leri |
| İlk enerji verme prosedürü | `PLAN.md` Bölüm 8, `MANUFACTURING.md` Bölüm 5 |

### 4.8 Mekanik

Kart 150 × 100 mm, PCB üstünde en yüksek parça ~22.5 mm (elektrolitik), L bara 20 mm ve üst kenardan ~11 mm taşar. Montajlı kart ~105 g, kutulu modül ~300–330 g (tahmin). Ayrıntı: `MECHANICAL.md`, `mech/`.

## 5. Firmware parametreleri

| Parametre | Değer | Neden |
|---|---|---|
| Faz akımı sınırı (`MC_I_MAX_DEFAULT`) | 30 A | Motor etiketi 20 A. İlk denemelerde `SET_PARAM` ile 15–20 A önerilir |
| Yazılım anlık kesme / donanım kesme | 42 A / 45 A | Ölçüm aralığı ±50 A |
| Batarya akımı sınırı | 25 A | 1000 W / 48 V ≈ 21 A |
| Aşırı / düşük gerilim | 58 V / 32 V | Donanım OV 57.5 V |

## 6. Bilinen sınırlar (kabul edildi)

| Madde | Değerlendirme |
|---|---|
| DC link kondansatörleri, sürekli 20 A rms | SPICE: kondansatör başına 2.86 A rms ripple, tipik elektrolitiğin üstünde. 6 A nominalde 0.86 A. Sürekli yüksek yükte yüksek ripple dereceli seri veya daha fazla kondansatör |
| IR2104 anahtarlama kaybı | 20 A'de ~12 W. Bara ve havalandırma gerekli; rev 0.4'te daha güçlü sürücü düşünülmeli |
| 2 katmanda analog gürültü | Ölçüm doğruluğu ilk kartta kontrol edilecek (Bölüm 7) |
| Eğim kabiliyeti | 30 A sınırında simülasyonda ~%4 eğim. Pist profiline göre sınır yazılımdan artırılabilir |
| Motor modeli | Simülasyondaki motor parametreleri tahmin. Gerçek değerler ilk çalıştırmada ölçülmeli |
| Stok | Birkaç parçada direnc.net'te "tükendi" görüldü; yedekleri `TEDARIK.md`'de |

## 7. Fiziksel olarak doğrulanması gerekenler (ilk kart)

1. Büyüteçle: LQFP-100 ve SOIC lehim köprüsü; TO-220 tırnaklarının baradan izolasyonu (multimetre).
2. Enerjisiz direnç ölçümleri: +BATT–GND, besleme rayları kısa devre değil.
3. Akım sınırlı güç kaynağıyla kademeli enerji: 15 V → 24 V → 48 V; +12 V / +5 V / +3V3.
4. Gate sinyalleri ve dead-time (osiloskop), SW düğümünde çınlama; gerekirse snubber (DNP) takılır.
5. Akım ölçümü: sıfır ofset 1.65 V ± 0.1 V, bilinen yükle kazanç, PWM anındaki gürültü.
6. Termal: 6 A ve 20 A'de bara, MOSFET ve şönt sıcaklığı.
7. Elektrolitik kondansatörün gerçek boyu ve kart ağırlığı.

## 8. Siparişten önce yapılacaklar

1. **Stok:** `TEDARIK.md`'deki her satırı sipariş günü direnc.net'te kontrol edin; ⚠️ işaretlilerde yedek hazır.
2. **PCB üreticisi:** 2 katman, 1.6 mm, 1 oz (veya 2 oz), HASL/ENIG, yeşil maske, tented via, 0.2/0.2 mm. Gerber zip'i yükleyip önizlemede katmanları kontrol edin.
3. **Mekanik:** 20×20×3 mm alüminyum L profil ~95 mm kesilip MOSFET ve bara delikleri delinmeli (`MECHANICAL.md`).
4. **Logo:** Shell logosu tescilli markadır. Organizasyonun marka kurallarına uygunluğunu teyit edin.

## 9. Üreticiye gidecek dosyalar

| Dosya | İçerik |
|---|---|
| `fab/SEM-G4_gerber.zip` | Gerber katmanları + PTH/NPTH delik dosyaları |
| `fab/SEM-G4_BOM_JLC.csv` | Montaj BOM'u: Comment, Designator, Footprint, MPN |
| `fab/SEM-G4_CPL.csv` | Parça konumları ve açıları (186 SMD) |
| `docs/MANUFACTURING.md` | Sipariş parametreleri ve montaj notları |
| `docs/schematic.pdf` | Şema |
