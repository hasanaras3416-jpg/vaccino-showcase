# SEM-G4 rev 0.2 — Üretim Öncesi Tasarım İncelemesi

**Kart:** SEM-G4, 48 V / 1 kW, 3 fazlı BLDC/PMSM motor sürücü (Shell Eco-marathon)
**Tarih:** 2026-12-02  **Revizyon:** rev 0.2  **Kaynak:** `kicad/sem-g4-driver.kicad_pcb` (repo commit'i bu belgeyle aynı)
**Kapsam:** Şema, PCB yerleşimi ve yönlendirmesi, üretilebilirlik (DFM), montaj (DFA), test edilebilirlik (DFT), mekanik, firmware parametreleri.

> Bu inceleme dosyalar ve simülasyonlar üzerinden yapıldı. Kart henüz fiziksel olarak üretilip ölçülmedi. "Doğrulandı" denen her madde aşağıda hangi araçla doğrulandığını söyler. Fiziksel ölçüm gerektiren maddeler Bölüm 7'de ayrıca listelenmiştir.

## 1. Sonuç

| Karar | Açıklama |
|---|---|
| **Üretime verilebilir (prototip partisi, 5 adet)** | DRC 0 ihlal, 0 eksik bağlantı. Şema netlist'i tasarım amacıyla birebir. Bütün sanal testler geçiyor (SPICE'ta iki madde motorun ihtiyacının üstündeki 30 A rms sürekli yükte, Bölüm 6) |
| Siparişten önce yapılacak 3 iş | (1) Fabrikanın parça eşleştirmesi ve stok kontrolü, (2) montaj önizlemesinde parça açıları, (3) fabrikanın kenar boşluğu kuralı. Ayrıntı: Bölüm 8 |

## 2. Katman yapısı: 4 katman

| Katman | İçerik |
|---|---|
| L1 (üst, F.Cu) | Sinyal yolları + güç bakırı (faz, +BATT, şönt) + bütün SMD parçalar |
| L2 (In1.Cu) | **Kesintisiz GND düzlemi** (tek parça, üzerinde hiç sinyal yok) |
| L3 (In2.Cu) | Güç bölgesinin altında **+BATT düzlemi**, kontrol bölgesinin altında GND |
| L4 (alt, B.Cu) | Sinyal yolları + güç bakırının paralel kopyası |

- **Neden 2 katman değil:** STM32'nin dahili kuvvetlendiricileri 1 mΩ şöntlerden ~20 mV/A sinyal ölçüyor. Altında kesintisiz bir GND düzlemi olmadan 20 kHz anahtarlama gürültüsü ölçüme karışır. 48 V batarya akımı da iç katmandaki geniş +BATT düzleminden taşınıyor.
- **Neden 6 katman değil:** Yüksek hızlı hat yok (en hızlısı CAN 1 Mbit/s). 6 katman fiyatı belirgin artırır, kazanç getirmez.
- **Stack-up:** Fabrikanın standart 1.6 mm, 4 katman yapısı. Empedans kontrolü gerekmez. Bakır: dış 1 oz, iç 1 oz (iç 0.5 oz da kabul edilebilir).

## 3. Dış incelemeden gelen iki yorum ve yapılanlar

### 3.1 "Yollar keskin"

Doğru tespit. Otomatik yönlendirici (Freerouting) yolların çoğunu 45° kırımlarla çizmişti, ama ped girişlerinde ve sıkışık yerlerde dik ve dar açılar bırakmıştı. Ölçüm (rev 0.2 ilk yönlendirme): **146 dik açı (90°), 9 dar açı (< 90°)**.

Yapılan: `tools/chamfer_corners.py` her serbest köşeyi (iki yolun bir pedin veya via'nın dışında birleştiği nokta) her kolda 0.5 mm geri kesip 45° pahla birleştiriyor. Her değişiklik KiCad DRC ile kontrol ediliyor; ihlal oluşturan pah geri alınıyor. Bu adım artık yönlendirme akışının parçası.

Son kartta açı dağılımı (iki yolun birleştiği noktalar): 135° → 971, 180° → 47, 90° → 49, 45° → 7. Kalan "keskin" noktaların tamamı görünmez veya normal:

| Tür | Adet | Neden sorun değil |
|---|---|---|
| Pedin içinde | 54 | Ped bakırı köşeyi tamamen kaplar |
| Via üstünde | 7 | Via halkası kaplar |
| T bağlantısı (3+ yol) | 40 | Normal dallanma |
| Serbest köşe | 7 | Bir kolu 0.0001–0.07 mm (yol genişliği 0.25 mm'nin altında); yolun yuvarlak ucu kaplar, görünür köşe değildir |

### 3.2 "USB bağlantısı yanlış ve maliyetli"

Elektriksel olarak bağlantı doğruydu (D+/D− her iki sıradan ESD entegresine, CC1/CC2'de 5.1k, kılıfta 1M/4.7nF). Ama yorum özünde haklıydı:
- D+/D− konnektörün altından via'larla katman değiştiriyordu, yol çizimi dağınıktı.
- Konnektörün 4 kılıf bacağı delikliydi (THT); SMT'den sonra ayrı bir lehim adımı gerektiriyordu.
- 0.5 mm aralıklı 16 pinli ince ped, montaj riskini artırıyordu.

Karar (proje sahibiyle): **USB kaldırıldı.** Kaldırılanlar: USB-C konnektör, USBLC6-2SC6, 2× 5.1k, 1M, 4.7nF ve BOOT butonu.
- Firmware yükleme: SWD konnektöründen ST-Link ile. Profesyonel kartlarda standart yöntem budur.
- BOOT butonu da kaldırıldı, çünkü STM32G474'ün dahili bootloader'ı kartın UART pinlerini (PB10/PB11) desteklemiyor ([ST topluluk yanıtı](https://community.st.com/stm32-mcus-products-25/bootloader-for-stm32g474qet6-usable-uart-pins-149802)); USB olmadan butonun kullanımı kalmıyordu. BOOT0 pull-down direnci duruyor: kart her zaman flash'tan açılır.
- Ayar ve telemetri değişmedi: araçtaki STM32F ile UART, ayrıca CAN.
- Sonuç: 235 → **228 parça**, kart başı maliyet ~106 → **~104 USD** (5 adet, tahmini).

## 4. İnceleme kontrol listesi

### 4.1 Şema

| Kontrol | Sonuç | Kanıt |
|---|---|---|
| Netlist tasarım amacıyla aynı (açık/kısa devre, tek pinli net, beslenmeyen güç neti, eksik footprint) | ✅ 228 bileşen, 125 net | `tools/verify.py` |
| MCU pin fonksiyonları (ADC, OPAMP, COMP, TIM1, FDCAN2, USART3) | ✅ | ST açık pin verisiyle; rev 0.2'de PA11/PA12 boşaltıldı |
| LM5164, LM5109B, AP63205 değerleri | ✅ | Datasheet tipik devreleriyle karşılaştırıldı (`PLAN.md` Bölüm 7) |
| Akım ölçüm ofseti (VREF 1.65 V) | ✅ | SPICE: 2.2k ile 1.43 V çıkıyordu, 1.65k'ya düzeltildi |
| Acil durdurma (ESTOP) güvenli tarafta | ✅ | Kablo koparsa 1.2 ms içinde köprü kapanır (SPICE). Donanım AND kapıları + TIM1 break |
| Bootstrap beslemesi %97 doluluk oranında | ✅ | SPICE: HB–HS en az 12.67 V (UVLO 6.7 V) |
| Aşırı gerilim koruması | ✅ | SMCJ58A TVS, 58 V (13S tam dolu 54.6 V) |
| BOOT0 güvenli seviye | ✅ | 10k pull-down |

### 4.2 Güç yolu ve akım kapasitesi

| Kontrol | Sonuç | Açıklama |
|---|---|---|
| Batarya ve faz pabuçları | ✅ | M4, 4.3 mm kaplamalı delik + her pabuçta 8 adet 0.6 mm via, 4 katmanı birleştiriyor |
| +BATT dağıtımı | ✅ | İç katmanda 139 × 61 mm düzlem + faz başına üst/alt yüzde +BATT bakırı ve via alanı |
| Faz bakırı (SW) | ✅ | Üst ve alt yüzde paralel, faz başına 169 mm². En dar kesit: 2.8 mm × 1.6 mm boyunda, iki katmanda ≈ 0.14 mΩ → 20 A'de 56 mW. Kısa boyun, ısı geniş bakıra yayılıyor |
| Şönt GND dönüşü → GND düzlemi | ✅ (iyileştirildi) | Önce faz başına 3 via vardı. Şimdi faz A/B/C: **7 / 5 / 7 via** (0.8/0.4 mm). Faz B'de sağdaki NTC bölücüsü alanı sınırlıyor |
| Kelvin ölçüm (şönt → kuvvetlendirici) | ✅ | Net-tie ile şönt pedinin dış tarafından alınıyor; güç akımı ölçüm yolundan geçmiyor |
| Yalıtım aralığı (48–60 V netleri) | ✅ | 0.6 mm (IPC-2221B, dış katman, kaplamasız, 31–150 V) |

### 4.3 Isıl tahmin (hesap, ölçüm değil)

| Çalışma noktası | Toplam kayıp | Yorum |
|---|---|---|
| 6 A faz (ölçtüğünüz nominal) | ~1.5 W | İletim ~0.4 W, anahtarlama ~0.35 W, dead-time diyot ~0.2 W, şönt 0.05 W, besleme + lojik ~0.5 W. Soğutucu gerekmez |
| 20 A faz (motor etiketi, frenli denemede görülen) | ~7–8 W | Kısa süreli kart bakırı karşılar. Sürekli 20 A için kutuya havalandırma veya MOSFET altına alüminyum plaka önerilir |

### 4.4 Yönlendirme kalitesi

| Kontrol | Sonuç |
|---|---|
| Eksik bağlantı | ✅ 0 |
| İç katmanlarda sinyal | ✅ Yok (Freerouting iç katmanlara kapatıldı) |
| GND düzlemi bütünlüğü | ✅ In1.Cu tek parça |
| Keskin köşeler | ✅ Görünür keskin köşe yok (Bölüm 3.1) |
| Delik–delik aralığı | ✅ En az 0.502 mm (sınır 0.5 mm) |
| Yol genişlikleri | 0.15 mm (MCU çevresi), 0.25 mm (sinyal), 0.5 mm (48 V lojik), 1.0 mm (besleme rayları) |
| Toplam | 1575 yol parçası (üst 1058, alt 517), 4.8 m; 405 via |
| Bilinen zayıflık | Analog ölçüm hatlarının bir kısmı (VA/VB/VC_SENSE) otomatik yönlendirmede uzun gidiyor. Hepsi kesintisiz GND düzleminin üzerinde ve kartta RC filtreli; ölçüm doğruluğu ilk kartta kontrol edilmeli (Bölüm 7) |

### 4.5 Üretilebilirlik (DFM)

| Kural | Tipik fabrika sınırı (JLCPCB, 4 katman, 1 oz) | Kartta | Durum |
|---|---|---|---|
| Yol / aralık | 0.09 / 0.09 mm | 0.15 / 0.15 mm | ✅ |
| Via delik / çap | 0.2 / 0.45 mm | 0.3 / 0.6–0.65 mm, 0.4 / 0.8 mm | ✅ |
| Delik–delik | 0.5 mm | 0.502 mm | ✅ |
| Halka (annular ring) | 0.13 mm | ≥ 0.15 mm | ✅ |
| Bakır–kenar | 0.3 mm | 0.5 mm | ✅ |
| Silkscreen yazı / çizgi | 1.0 / 0.15 mm | ≥ 1.0 / 0.18 mm | ✅ |
| Silkscreen ped üzerinde | Olmamalı | Yok (DRC) | ✅ |
| Via'lar | Kapalı (tented) | Kapalı | ✅ |
| Yüzey kaplama | — | ENIG (LQFP-64 0.5 mm aralık için düz yüzey) | ✅ |

### 4.6 Montaj (DFA)

| Kontrol | Sonuç |
|---|---|
| SMD parçalar | **Tek yüz** (hepsi üstte): 188 parça. Alt yüzde SMD yok, tek SMT geçişi yeterli |
| THT parçalar | 4× elektrolitik, 7× JST-PH, 1× SWD header (montaj hizmetinde THT seçeneği veya elle) |
| Fiducial | 3 adet, 1 mm bakır / 2 mm maske açıklığı |
| Polarite işaretleri | Elektrolitik "+", diyot katot, LED ve entegre pin-1 işaretleri silkscreen'de |
| Referans yazıları | F.Fab katmanında (montaj çiziminde var, kartta basılı değil). Silkscreen'de yalnızca konnektör etiketleri, logolar, test noktaları |
| Parça kenar boşluğu | En yakın SMD ped kenara **2.52 mm** (U1). Fabrika konveyör için daha fazlasını isterse kenar rayı (edge rail) ekletin |

### 4.7 Test edilebilirlik (DFT)

| Öğe | Durum |
|---|---|
| Test noktaları | +BATT, +12V, +5V, +3V3, GND (Ø1.5 mm ped) |
| Programlama / hata ayıklama | 10 pin Cortex SWD (SWO dahil) |
| Durum göstergesi | PWR, RUN, FAULT LED'leri |
| İlk enerji verme prosedürü | `PLAN.md` Bölüm 8, `MANUFACTURING.md` Bölüm 5 |

### 4.8 Mekanik

Kart 140 × 100 mm, PCB üstünde en yüksek parça ~25 mm (elektrolitik), altta 6 mm (M4 somun). Montajlı kart ~95 g, kutulu modül ~230–260 g (tahmin). Ayrıntı ve şase dosyaları: `MECHANICAL.md`, `mech/`.

## 5. Firmware parametre önerisi

| Parametre | Şu an | Öneri | Neden |
|---|---|---|---|
| Faz akımı sınırı (`MC_I_MAX_DEFAULT`) | 40 A | İlk denemelerde **25 A**, sonra en fazla 30 A | Motor etiketi 20 A. Sınır UART üzerinden `SET_PARAM` (ID 1) ile değiştirilebilir; kod değişikliği gerekmez |
| Batarya akımı sınırı | 25 A | Değişmesin | 1000 W / 48 V ≈ 21 A |

## 6. Bilinen sınırlar (kabul edildi)

| Madde | Değerlendirme |
|---|---|
| DC link kondansatörleri, 30 A rms sürekli | SPICE: kondansatör başına 4.5 A rms ripple, sınırın üstünde. **Bu motor için geçerli değil:** 6 A nominalde ~0.9 A, 20 A'de ~3 A (kısa süreli). Sürekli 15 A rms üstü gerekirse polimer-hibrit kondansatör |
| Analog ölçüm yol uzunlukları | Bölüm 4.4. Ölçüm doğruluğu ilk kartta kalibrasyonla kontrol edilecek |
| Motor modeli | Simülasyondaki motor parametreleri (direnç, endüktans, akı) tahmin. Etiket değerleriyle tutarlı (450 d/dk). Gerçek değerler ilk çalıştırmada firmware'in hall öğrenme ve kalibrasyonuyla alınmalı |

## 7. Fiziksel olarak doğrulanması gerekenler (ilk kart)

1. Görsel ve röntgen yoksa büyüteçle: LQFP-64 ve SOIC-8 lehim köprüsü, MOSFET altında boşluk.
2. Enerjisiz direnç ölçümleri: +BATT–GND, besleme rayları kısa devre değil.
3. Akım sınırlı güç kaynağıyla kademeli enerji: 15 V → 24 V → 48 V; +12 V / +5 V / +3V3.
4. Gate sinyalleri ve dead-time (osiloskop), SW düğümünde çınlama.
5. Akım ölçümü: sıfır ofset 1.65 V ± 0.1 V, bilinen yükle kazanç.
6. Termal: 6 A ve 20 A'de MOSFET ve şönt sıcaklığı (termal kamera / termokupl).
7. Elektrolitik kondansatörün gerçek boyu (tasarımda 25 mm varsayıldı) ve kart ağırlığı.

## 8. Siparişten önce yapılacaklar

1. **Parça eşleştirme ve stok:** `fab/SEM-G4_BOM_JLC.csv` dosyasında MPN'ler dolu, fabrikanın kendi parça kodu (ör. LCSC) sütunu boş. Fabrika MPN ile eşleştirir; özellikle STM32G474RET6, LM5109B, LM5164, BSC035N10NS5 stoklarını teyit edin. Eşdeğer seçimi: `MANUFACTURING.md` Bölüm 4.
2. **Montaj önizlemesi:** CPL açıları fabrikanın kütüphanesine göre farklı yorumlanabilir. Sipariş ekranının 3B önizlemesinde SOT-23 ailesi, SOIC-8, TDSON-8, HSOP-8, LQFP-64, LED ve diyot yönlerini kontrol edin.
3. **Kenar boşluğu:** Fabrikaya "en yakın SMD parça kenara 2.5 mm; kenar rayı gerekiyor mu?" diye sorun.
4. **Logo:** Shell logosu tescilli markadır. Organizasyonun marka kurallarına uygunluğunu teyit edin.

## 9. Fabrikaya gidecek dosyalar

| Dosya | İçerik |
|---|---|
| `fab/SEM-G4_gerber.zip` | 11 Gerber katmanı + PTH/NPTH delik dosyaları (Gerber X2, Excellon) |
| `fab/SEM-G4_BOM_JLC.csv` | Montaj BOM'u: Comment, Designator, Footprint, MPN |
| `fab/SEM-G4_CPL.csv` | Parça konumları ve açıları (188 SMD) |
| `docs/MANUFACTURING.md` | Sipariş parametreleri (4 katman, 1.6 mm, 1 oz, ENIG, yeşil maske, tented via) |
| `docs/schematic.pdf` | Şema (montaj sırasında soru olursa) |
