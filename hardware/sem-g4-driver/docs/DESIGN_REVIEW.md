# SEM-G4 rev 0.3.1 — Üretim Öncesi Tasarım İncelemesi

**Kart:** SEM-G4, 48 V / 1 kW, 3 fazlı BLDC/PMSM motor sürücü (Shell Eco-marathon)
**Tarih:** 2026-12-06  **Revizyon:** rev 0.3.1  **Kaynak:** `kicad/sem-g4-driver.kicad_pcb` (repo commit'i bu belgeyle aynı)
**Kapsam:** Şema, PCB yerleşimi ve yönlendirmesi, üretilebilirlik (DFM), montaj (DFA), test edilebilirlik (DFT), mekanik, yurt içi tedarik, firmware parametreleri.

> Bu inceleme dosyalar ve simülasyonlar üzerinden yapıldı. Kart henüz fiziksel olarak üretilip ölçülmedi. "Doğrulandı" denen her madde hangi araçla doğrulandığını söyler. Fiziksel ölçüm gerektiren maddeler Bölüm 7'de ayrıca listelenmiştir.

## 1. Sonuç

| Karar | Açıklama |
|---|---|
| **Üretime verilebilir (prototip partisi, 5 adet)** | DRC: 0 hata, 0 bağlantısız, 0 footprint hatası (6 kozmetik silk uyarısı). Şema netlist'i tasarım amacıyla birebir. Bütün sanal testler geçiyor (SPICE 42/42, SIL 49/49). Isıl değerler tahmin; ilk kartta ölçülmeli (Bölüm 7, `REV031_ANALIZ.md` §6) |
| Siparişten önce yapılacak 3 iş | (1) Bütün parçaların sipariş günü stok kontrolü ([TEDARIK.md](TEDARIK.md)), (2) PCB üreticisine sipariş parametrelerinin teyidi ([MANUFACTURING.md](MANUFACTURING.md)), (3) alüminyum L baranın kesilip delinmesi, (4) üreticinin 2 oz bakırda 0.2 mm yol/aralığı yapabildiğinin teyidi, (5) alınacak 470 µF kondansatörün Ø16 mm / 7.5 mm aralık ve 105 °C olduğunun teyidi. Ayrıntı: Bölüm 8 |

**rev 0.3.1 incelemesi:** rev 0.3 üretimden önce yeniden gözden geçirildi; zayıf gate sürücüsü, DC link ısınması, dar akım payı ve kart üzerindeki sıcaklık ölçümü düzeltildi. Neyin neden değiştiği ve kanıtları: [REV031_ANALIZ.md](REV031_ANALIZ.md). Aşağıdaki tablolar rev 0.3.1 değerleriyle güncellendi.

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

- **Neden 2 katman yeterli:** Şönt 1 mΩ yerine 5 mΩ seçildi; akım sinyali 23.5 mV/A (rev 0.3.1, ±66 A), rev 0.2'nin 20 mV/A'sinden büyük ve dış kuvvetlendiricinin girişi Kelvin bağlantılı. Kesintisiz bir GND düzlemi yok; bunun yerine iki yüzdeki GND dökümleri 437 GND via'sıyla birleştirildi (3 mm ızgaralı dikiş via'ları ve ada köprüleri). Gürültü payı ilk kartta ölçülmeli (Bölüm 7).
- **Bedeli:** Analog ölçüm 4 katmana göre daha gürültüye açık; MCU altında ayrı GND adası, şönt dönüşlerinde via ızgaraları ve alt katmana kilitli GND kolları bunu telafi etmek için eklendi.
- **Stack-up:** Standart 1.6 mm FR-4, 1 oz bakır (istenirse 2 oz). Empedans kontrolü gerekmez.

## 4. İnceleme kontrol listesi

### 4.1 Şema

| Kontrol | Sonuç | Kanıt |
|---|---|---|
| Netlist tasarım amacıyla aynı (açık/kısa devre, tek pinli net, beslenmeyen güç neti, eksik footprint) | ✅ 269 bileşen | `tools/verify.py` |
| MCU pin fonksiyonları (TIM1 CH1–3 + CH1N–3N (PE8/10/12) + BKIN, fan PD15, ADC1/2/3, USART3, CAN1, I2C1, SWD) | ✅ | `PLAN.md` Bölüm 4 pin haritası |
| XL7015, MP1584EN, AMS1117 değerleri | ✅ | Datasheet uygulama devreleri (`PLAN.md` 3.7) |
| Akım ölçüm ofseti (VREF 1.65 V, tamponlu) | ✅ | SPICE 1.649 V |
| Donanım aşırı akım ve aşırı gerilim (LM393) | ✅ | SPICE: 59.46 A; OV eşiği hesapla 57.5 V |
| Acil durdurma (ESTOP) güvenli tarafta | ✅ | Kablo koparsa 1.2 ms içinde SD_HW yükselir ve üç IR2110S kapanır (SPICE). 74HC00 + TIM1 BKIN |
| Bootstrap beslemesi %97 doluluk oranında | ✅ | SPICE: VB–VS en az 12.94 V (IR2110S) |
| Gate sürüşü ve dead-time | ✅ | IR2110S, 10 Ω açma / 1N4148W + 2.2 Ω kapama; TIM1 400 ns. SPICE: 2.48 W/faz, Miller 1.03 V, Vth 2 V köşesinde kısmi kısa devre yok |
| Anahtarlama aşımı | ✅ | RC snubber takılı: Vds tepe 72.9 V (snubbersız 94.9 V) |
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
| Yalıtım aralığı (48–60 V netleri) | ✅ | 0.6 mm (IPC-2221B B2, dış katman, kaplamasız, 31–150 V), HV sınıfında 20 net. Açık istisnalar `.kicad_dru`'da: XL7015'in kendi pinleri; aynı fazın yüzen kapı alanı içi (≤ 12 V fark) 0.2 mm; +12V–HB_x 0.5 mm (IPC-2221B A6, 51–100 V). Bkz. REV031_ANALIZ §10.3 |
| Montaj delikleri | ✅ | Çevresinde Ø8 mm bakırsız bölge; vida/rondela +BATT ya da GND'ye değmez (bağımsız denetim bulgusu, düzeltildi) |
| Gerber paketi | ✅ | Yalnız 2 bakır katman (iç katman dosyaları çıkarıldı) |

### 4.3 Isıl tahmin (hesap, ölçüm değil)

| Çalışma noktası | Toplam kayıp | Yorum |
|---|---|---|
| 6 A faz (ölçtüğünüz nominal) | ~3.5 W | Fansız yeterli. TO-220'ler alüminyum barada; kutu havalandırmalı olmalı |
| 20 A faz (motor etiketi) | ~18 W (MOSFET ~12 W) | Fan gerekli (termostatlı, otomatik). Fanla bara ~64 °C, Tj ~67 °C (40 °C ortam). Fansız güvenli sürekli akım ~11–12 A rms |

### 4.4 Yönlendirme kalitesi

| Ölçüm | Değer | Yorum |
|---|---|---|
| Yol uzunluğu | 6.98 m, 2 263 segment (üst 1 582, alt 681) | 2 katman için makul |
| Şönt Kelvin hatları | 0.25 mm / 0.2 mm aralıklı bitişik çift, her faz ~30 mm, döngü alanı 29–31 mm² (önce 325–549 mm²) | Dış inceleme önerisi; `pair_route.py`. Filtre hücreleri şöntlerin altına taşındı |
| Yükselteç girişleri (ISx_P/N) | Bitişik çift, 10–15 mm | 1 nF fark kondansatöründen yükseltece |
| En ince yol | 0.2 mm (yalnızca 6 kısa segment, ped çıkışlarında) | Sinyal yollarının geneli 0.25 mm |
| Via | 726 adet; 435'i GND | Güç via'ları 0.8/0.4 mm |
| 90° / dar açılı köşe | Pah kırıldı (2 geçiş) | Üretim ve EMI için |
| MCU GND adası | Ana döküme bağlı (köprü via'sı, `stitch_gnd.py`) | Kristal ve ayırma kapasitörleri bu adada |
| GND adacıkları | Pedsiz parça 37 → 24; pedsiz < 10 mm² adacıklar artık beslenmiyor, kalanlar işlevli via'ların halkası | Dış inceleme önerisi |

### 4.5 Üretilebilirlik (DFM)

| Kural | Tipik yurt içi 2 katman sınırı | Kartta | Durum |
|---|---|---|---|
| Yol / aralık | ~0.15 / 0.15 mm (1 oz); 2 oz'da üreticiye sorulmalı | 0.2 / 0.2 mm, **2 oz** | ⚠️ Teyit |
| Via delik / çap | ~0.3 / 0.6 mm | 0.3 / 0.6–0.65 mm, 0.4 / 0.8 mm | ✅ |
| Delik–delik | 0.5 mm | 0.577 mm | ✅ |
| Bakır–kenar | 0.3–0.5 mm | ≥ 0.5 mm (DRC) | ✅ |
| Silkscreen ped üzerinde | Olmamalı | Yok (DRC) | ✅ |
| Silkscreen çakışması | Kozmetik | 6 uyarı: kondansatör "+" işareti diyot çerçevesine değiyor | ✅ Kabul |
| Via'lar | Kapalı (tented) | Kapalı | ✅ |

### 4.6 Montaj (DFA)

| Kontrol | Sonuç |
|---|---|
| SMD parçalar | **Tek yüz** (hepsi üstte), 214 parça, 0805 pasifler. Elle de lehimlenebilir |
| THT parçalar | 6× TO-220, 4× 470 µF elektrolitik (Ø16), 9× tunik konnektör (FAN, NTC dahil), 1× SWD header, RESET butonu |
| Fiducial | 3 adet |
| Polarite işaretleri | Elektrolitik "+", diyot katot, LED ve entegre pin-1 işaretleri silkscreen'de |
| Montaj sırası | Önce L bara karta, sonra TO-220'ler izoleli olarak baraya, en son bacak lehimi (`MANUFACTURING.md` 4) |

### 4.7 Test edilebilirlik (DFT)

| Öğe | Durum |
|---|---|
| Test noktaları | +BATT, +12V, +5V, +3V3, GND + 11 hata ayıklama noktası: ISA/ISB/ISC_OUT, VREF_IS, OCP_N, SD_HW, ESTOP_OK, VBUS_SENSE, +3.3VA, 2× GND (Ø1.5 mm ped; tablo `MANUFACTURING.md` §5) |
| Programlama / hata ayıklama | 1×5 2.54 mm SWD, ST-Link V2 ile dişi-dişi jumper kablo |
| Durum göstergesi | PWR, RUN, FAULT LED'leri |
| İlk enerji verme prosedürü | `PLAN.md` Bölüm 8, `MANUFACTURING.md` Bölüm 5 |

### 4.8 Mekanik

Kart 150 × 100 mm, PCB üstünde en yüksek parça ~33.5 mm (470 µF elektrolitik; kutu iç yüksekliği 45 mm olmalı), L bara 20 mm ve üst kenardan ~11 mm taşar. Montajlı kart ~130 g, fanlı kutulu modül ~350–380 g (tahmin). Ayrıntı: `MECHANICAL.md`, `mech/`.

## 5. Firmware parametreleri

| Parametre | Değer | Neden |
|---|---|---|
| Faz akımı sınırı | 40 A tepe, I²t ile 30 A sürekli | Motor etiketi 20 A. İlk denemelerde `SET_PARAM` ile 15–20 A önerilir; üst sınır 40 A |
| Yazılım anlık kesme / donanım kesme | 52 A / ~60 A | Ölçüm aralığı ±66 A |
| Fan | 45 °C açık / 40 °C kapalı, > 12 A ortalamada açık, en az 10 s | Bara NTC'si |
| Bara NTC'si kopuk | 12 A sınır, fan sürekli açık | |
| Batarya akımı sınırı | 25 A | 1000 W / 48 V ≈ 21 A |
| Aşırı / düşük gerilim | 58 V / 32 V | Donanım OV 57.5 V |

## 6. Bilinen sınırlar (kabul edildi)

| Madde | Değerlendirme |
|---|---|
| DC link kondansatörleri | 4× 470 µF; 20 A rms'de kondansatör başına 2.89 A, fanla çekirdek ısınması ~10 K (ESR varsayımı 0.10 Ω). Fansız sürekli 20 A uygun değil. Alınan markanın ESR'si kontrol edilmeli |
| Isıl hesaplar | Tahmin; ilk kartta 10/15/20 A, fanlı ve fansız ölçülmeli |
| 2 katmanda analog gürültü | Ölçüm doğruluğu ilk kartta kontrol edilecek (Bölüm 7) |
| Eğim kabiliyeti | %4 sürekli; %5 yalnızca 40 A artırma süresince (~25 s). Sürekli %5 motorun tork sınırında (~34 A gerekir) |
| Yönlendirme sonrası elle düzeltmeler | `build.sh --pcb --force` bunları siler; Gerber için yalnızca `--fab` kullanılmalı |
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
