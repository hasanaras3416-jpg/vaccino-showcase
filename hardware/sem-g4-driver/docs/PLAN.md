# SEM-G4 — 48 V / 1 kW Motor Sürücü: Tasarım ve Proje Planı

**Durum:** rev 0.2 (2026-11-29). Şema motor ve otonom kontrol gereksinimlerine göre güncellendi, pin haritası ST verisiyle ve kritik değerler datasheet'lerle doğrulandı. PCB'de güç katı bakırı ve otomatik yol çizimi var. Üretim durumu için Bölüm 13'e bakın.

> Bu tasarım [paltatech/VESC-controller](https://github.com/paltatech/VESC-controller) projesinden fikir alır (donanım aşırı akım kesmesi, boot sırasında gate'lerin kapalı tutulması, filtrelenmiş ölçüm girişleri). Devre o projeden kopyalanmadı, sıfırdan çizildi.

---

## 1. Hedef özellikler

| Parametre | Hedef | Not |
|---|---|---|
| Batarya | 48 V nominal (13S Li-ion, 39–54.6 V) | Yarışma kitabındaki gerilim sınırını kontrol edin |
| Mutlak maksimum giriş | 60 V sürekli, 100 V MOSFET sınıfı | Regen ve indüktif sıçrama payı |
| Sürekli güç | 1 kW (≈21 A DC) | |
| Faz akımı | 30 A RMS sürekli, 60 A tepe | Ölçüm aralığı ±82 A |
| Kontrol | FOC (sensörlü: hall, sensörsüz: gözlemci) | ST MC SDK veya özel firmware |
| PWM | 20–30 kHz, merkez hizalı | |
| Verim hedefi | ≥ %98 (güç katı, tipik yük) | Shell Eco-marathon'da asıl metrik |
| Haberleşme | CAN, USB-C, UART (Nextion/telemetri), I2C | |
| Kart | 140 × 100 mm, 4 katman, 1 oz dış / 1 oz iç bakır, ENIG | 2 oz dış bakırda JLCPCB en az 0.2 mm yol/aralık ister, MCU çevresi buna uymaz ([MANUFACTURING.md](MANUFACTURING.md)) |
| Motor | 48 V, 1000 W, 450 dev/dk, 20 A nominal, 3 faz BLDC, diferansiyelle birleşik | 5 telli hall: +5 V, GND, HA, HB, HC |
| Motor ölçümü (2026-12-01, hazır sürücüyle) | Boşta (aks bağlı değil) 1.5 A, fren diski %50 sıkılı 7 A, tam sıkılı en fazla 20 A | Takımın tahmini: yarışta nominal ~6 A. Kesin enerji haritası mekanik veriler (araç kütlesi, tekerlek, aktarma oranı) gelince çıkarılacak |
| Otonom kontrol | CAN (FDCAN2, 2 paralel konnektör) + donanım enable / acil durdurma girişi | UART yedek kanal |

## 2. Mimari

```mermaid
flowchart LR
  BAT[48 V Batarya] -->|M4 pabuç| IN[TVS + DC link 4x220uF + 10x2.2uF]
  IN --> BR[3 faz köprü<br/>6x BSC035N10NS5]
  IN --> B12[LM5164<br/>48→12 V]
  B12 --> DRV[3x LM5109B<br/>yarım köprü sürücü]
  B12 --> B5[AP63205<br/>12→5 V]
  B5 --> LDO[TLV75733<br/>5→3.3 V]
  DRV --> BR
  BR -->|U V W| MOT[Motor]
  BR --> SH[3x 1 mΩ şönt]
  SH --> MCU
  LDO --> MCU[STM32G474RET6<br/>OPAMP1-3, COMP, TIM1]
  MCU -->|PWM 6 kanal| AND[7x 74LVC1G08<br/>donanım enable]
  ES[ESTOP girişi<br/>fail-safe] --> AND
  AND --> DRV
  MOT -->|Hall + NTC| MCU
  MCU --- IO[CAN · USB-C · UART · I2C · gaz/fren]
```

### Neden bu parçalar?

| Blok | Seçim | Gerekçe |
|---|---|---|
| MCU | **STM32G474RET6** | Dahili 6 OPAMP (akım ölçümü için harici kuvvetlendirici gerekmiyor), 7 komparatör + DAC (donanım aşırı akım kesmesi TIM1 break girişine bağlanır), 170 MHz FPU, CORDIC. ST Motor Control SDK resmi olarak destekliyor. ST'nin B-G431B-ESC1 kartı da dahili OPAMP'larla 3 şönt ölçüm yapar. |
| Gate sürücü | **3× LM5109B** (100 V yarım köprü) | Basit, ucuz, SOIC-8 kılıf. Bir faz yanarsa yalnızca o entegre değişir, hata ayıklaması kolay. Entegre DRV835x'e göre daha öğretici. 3.3 V lojik girişleri MCU'ya doğrudan bağlanır. |
| MOSFET | **BSC035N10NS5** (100 V, 3.5 mΩ, SuperSO8) | Düşük Qg sayesinde LM5109'un 1 A'lik sürüşüyle hızlı anahtarlanır. Elle lehimlenebilir. Gerekirse aynı footprint'te başka 100 V OptiMOS parçalarına geçilebilir. |
| Akım ölçümü | 3× 1 mΩ alçak taraf şönt + G4 OPAMP (G = 20) | Kelvin bağlantı için net-tie kullanıldı. 3 şönt sayesinde her PWM durumunda 2 faz ölçülebilir. |
| Besleme | LM5164 → AP63205 → TLV75733 | LM5164 100 V girişli olduğu için doğrudan bataryadan çalışır. 12 V ray gate sürücülerini besler. |
| Güç bağlantısı | M4 cıvatalı kablo pabucu pedleri | Araçtaki titreşimde lehim pedinden çok daha güvenilir. |

## 3. Hesaplar

### 3.1 Gerilim payı
- 13S tam dolu: 54.6 V. TVS SMCJ58A: standoff 58 V, tipik kırılma 64–71 V, kıskaçlama ≈ 94 V (Ipp'de).
- MOSFET V(BR)DSS 100 V. Bu, kıskaçlama gerilimi ve anahtarlama sıçramasından sonra küçük ama yeterli bir pay bırakır. **Layout'ta komütasyon döngüsü (MLCC → QH → QL → şönt) mutlaka kısa tutulmalı.**

### 3.2 MOSFET kayıpları (faz başına, 30 A RMS)
- İletim: I²·R(DS,on) ≈ 30² × 3.5 mΩ × 1.5 (125 °C katsayısı) ≈ **4.7 W/faz** (yüksek ve alçak taraf arasında paylaşılır).
- Anahtarlama (yaklaşık): 0.5 · V · I · (tr + tf) · f ≈ 0.5 × 54 × 30 × 60 ns × 20 kHz ≈ **1 W/faz**. Gerçek değer ölçülmeli.
- 1 kW sürekli yükte toplam ≈ 17 W kayıp, yani ≈ %98.3 verim. Eco-marathon'daki tipik ortalama güç (birkaç yüz W) için verim %99'a yaklaşır.
- Soğutma: MOSFET'lerin altına termal via dizisi ve kartın alt yüzüne ısı pedi ile alüminyum plaka.

### 3.3 Akım ölçümü
- Şönt: 1 mΩ. 30 A'de 0.9 W (2512 kılıf, 3 W sınıf).
- Fark kuvvetlendiricisi: R_in = 1 kΩ, R_f = 20 kΩ → G = 20. Referans gerilimi VREF_IS = 1.65 V.
- Çıkış: 1.65 V ± 20 × I × 1 mΩ. Tam ölçek ±1.65 V, yani **±82 A**. Çözünürlük (12 bit) ≈ 40 mA/LSB.
- Giriş filtresi: 2 kΩ ve 1 nF ile fc ≈ 80 kHz.
- Dirençler %0.1 olmalı. CMRR doğrudan direnç eşleşmesine bağlıdır.

### 3.4 Donanım aşırı akım kesmesi (OCP)
- ST verisi kontrol edildi: OPAMP1/2 çıkış pinleri (PA2, PA6) komparatör girişi **değil**. Bu yüzden komparatörler OPAMP'ların + girişlerine bağlanır: **PA1 → COMP1_INP, PA7 → COMP2_INP, PB0 → COMP4_INP**. ST'nin B-G431B-ESC1 kartı da aynı yöntemi kullanır.
- + girişteki gerilim: V = 0.952 × V_şönt + 78.6 mV (VREF_IS = 1.65 V, 1k/20k bölücü). 60 A'de 135.7 mV. DAC çözünürlüğü yaklaşık 0.84 A/LSB.
- Komparatör çıkışları dahili olarak TIM1 BKIN2'ye bağlanır. PWM bir saat çevriminde kesilir, yazılım hatası olsa bile. Donanım değişikliği gerekmedi.

### 3.4b Donanım enable / acil durdurma (rev 0.2)
- 6 PWM hattı, 74LVC1G08 AND kapılarından geçer. Kapıların ortak enable'ı **EN_HW = ESTOP_OK AND DRV_EN_MCU**.
- **Fail-safe:** ESTOP girişi 47k ile GND'ye çekilidir. Acil stop butonu (NC kontak, +5V_EXT → ESTOP_IN) açılırsa ya da kablo koparsa EN_HW düşer ve 6 gate sinyali de donanımla sıfırlanır. MCU kilitlense bile bu çalışır.
- Otonom bilgisayar ESTOP_IN'i 3.3 V veya 5 V lojikle sürebilir (watchdog enable). 10k seri direnç + BAT54S kıskacı ESTOP_OK'u ≤ 3.6 V'ta tutar, çünkü G4 pinleri reset sonrasında analog moddadır ve bu modda 5 V toleranslı değildir.
- ESTOP_OK aynı zamanda PB12 = TIM1_BKIN'e bağlıdır, firmware durumdan haberdar olur. DRV_EN_MCU (PC13) 10k ile GND'ye çekilidir, reset sırasında sürücü kapalıdır.
- Not: Yarışma kurallarındaki acil stop genellikle batarya hattını kontaktörle keser. Bu giriş ona ek bir katmandır, onun yerine geçmez.

### 3.5 DC link
- Kapasitör ripple akımı en kötü durumda ≈ 0.5 × I_faz,RMS ≈ 15 A (sürekli 30 A'de). Bu yükü çoğunlukla 10 adet 2.2 µF/100 V MLCC (1210) taşır, elektrolitikler enerji deposu görevi görür.
- Eco-marathon'daki düşük ortalama akımda bu fazlasıyla yeterli. 1 kW sürekli çalışma planlanıyorsa elektrolitiklerin sıcaklığı ölçülmeli.

### 3.6 Besleme zinciri
- LM5164 (datasheet SNVSAU4 ile doğrulandı): V_FB = 1.2 V (1.181–1.218 V). 453 k / 49.9 k → 12.1 V. R_ON = 100 k → 300 kHz (datasheet örneğiyle aynı). EN eşiği 1.5 V yükselen. 1 M / 110 k → 15.1 V'ta açılır. Tip-3 ripple: RA 453 k, CA 3.3 nF, CB 56 pF; 48→12 V'ta FB'de ≈ 20 mV. 15 V tezgâh testinde ripple ≈ 5 mV'a düşer, hafif frekans titremesi normaldir.
- 12 V yük: 3 sürücü (Qg × 2 × f × 3 ≈ 10 mA) + AP63205 girişi (≈ 70 mA) → yaklaşık 0.1 A. LM5164 1 A kapasiteli.

## 4. MCU pin haritası (STM32G474RET6, LQFP-64)

| Fonksiyon | Pin | Çevre birimi |
|---|---|---|
| PWM AH / BH / CH | PA8 / PA9 / PA10 | TIM1_CH1/2/3 |
| PWM AL / BL / CL | PB13 / PB14 / PB15 | TIM1_CH1N/2N/3N |
| Akım A (+, –, çıkış) | PA1, PA3, PA2 | OPAMP1 |
| Akım B (+, –, çıkış) | PA7, PA5, PA6 | OPAMP2 |
| Akım C (+, –, çıkış) | PB0, PB2, PB1 | OPAMP3 |
| Bus gerilimi | PA0 | ADC12_IN1 |
| Faz gerilimleri A/B/C | PC0 / PC1 / PC2 | ADC12_IN6/7/8 |
| MOSFET NTC / motor NTC | PC3 / PA4 | ADC |
| Gaz | PC4 | ADC2_IN5 |
| Hall 1/2/3 | PC6 / PC7 / PC8 | TIM3_CH1/2/3 |
| Fren / yardımcı giriş | PC9 / PC10 | GPIO |
| Acil durdurma (ESTOP_OK) | PB12 | TIM1_BKIN |
| Sürücü enable (DRV_EN_MCU) | PC13 | GPIO, 10k pull-down |
| LED durum / hata | PC11 / PC12 | GPIO |
| CAN RX / TX | PB5 / PB6 | FDCAN2 |
| UART TX / RX | PB10 / PB11 | USART3 |
| I2C SCL / SDA | PA15 / PB7 | I2C1 |
| USB D– / D+ | PA11 / PA12 | USB FS |
| SWD | PA13, PA14, PB3 (SWO), NRST | |
| HSE 8 MHz | PF0 / PF1 | |
| BOOT0 | PB8 | 10 k pull-down + DFU butonu |

**Doğrulandı (rev 0.2):** Tablodaki 35 fonksiyonun hepsi ST'nin resmi [STM32_open_pin_data](https://github.com/STMicroelectronics/STM32_open_pin_data) verisinde (`STM32G474R(B-C-E)Tx.xml`) ilgili pinde mevcut. Firmware başlarken CubeMX `.ioc` dosyası yine de oluşturulmalı (saat ağacı ve DMA için).

## 5. Malzeme listesi

Tam liste: [`../bom/BOM.csv`](../bom/BOM.csv). 81 satır, yaklaşık 191 takılacak parça, `tools/design.py` dosyasından otomatik üretilir.

| Kritik parça | Adet | MPN |
|---|---|---|
| MCU | 1 | STM32G474RET6 |
| Gate sürücü | 3 | LM5109BMAX/NOPB |
| MOSFET | 6 (+2 yedek) | BSC035N10NS5ATMA1 |
| Şönt 1 mΩ | 3 | WSLP25121L000FEA (veya eşdeğer 2512, 3 W) |
| 100 V buck | 1 | LM5164DDAR |
| 5 V buck | 1 | AP63205WU-7 |
| 3.3 V LDO | 1 | TLV75733PDBVR |
| CAN alıcı-verici | 1 | TJA1051T/3 |
| DC link MLCC | 10 | GRM32ER72A225KA35L (2.2 µF 100 V 1210) |
| DC link elektrolitik | 4 | 220 µF 100 V, 12.5 mm, low-ESR |
| TVS | 1 | SMCJ58A |

Genel pasifler (0603 direnç ve kapasitör) herhangi bir X7R / %1 parça olabilir. JLCPCB'nin "basic parts" kütüphanesinden seçilirse montaj ücreti düşer. **İstisna:** akım ölçüm dirençleri (1 k / 20 k) %0.1 olmalı.

## 6. Proje fazları

| Faz | İş | Çıktı | Süre (tahmini) |
|---|---|---|---|
| **F0** Karar | Motor seçimi kesinleşir (hub / merkezi, Kv, hall var mı?), yarışma kuralları gözden geçirilir | Motor parametreleri, gerilim sınırı | 1 hafta |
| **F1** Şema incelemesi | Bölüm 7'deki doğrulama listesi kapatılır, CubeMX `.ioc` dosyası oluşturulur, takım şemayı sayfa sayfa inceler | rev 0.2 şema | 1–2 hafta |
| **F2** Layout | Güç katı elle yerleştirilir ve çizilir (Bölüm 9), ardından sinyal yolları, DRC sıfırlanır | Gerber + pozisyon dosyası | 2–3 hafta |
| **F3** Üretim | JLCPCB 4 katman, 1 oz bakır, ENIG, SMD montaj. İlk sipariş 5 kart ([MANUFACTURING.md](MANUFACTURING.md)) | Kartlar | 2 hafta |
| **F4** Bring-up | Bölüm 8'deki prosedür: besleme rayları → MCU → gate sinyalleri → düşük gerilimde köprü | Çalışan donanım | 1 hafta |
| **F5** Firmware | ST MC SDK (Motor Control Workbench) ile FOC. Motor profili çıkarılır, hall + sensörsüz modlar denenir | Dönen motor | 2–4 hafta |
| **F6** Verim testi | Dinamometre veya tezgâh yükü ile verim haritası, ısıl test, PWM frekansı ve dead-time optimizasyonu | Verim raporu | 2 hafta |
| **F7** Araç entegrasyonu | Kutu, kablo demeti, CAN telemetri, acil stop, yarış ayarları | Yarışa hazır sürücü | 2 hafta |

## 7. Üretim öncesi doğrulama listesi

Üretici sitelerine bu ortamdan erişilemedi. Doğrulamalar ST'nin açık pin verisi ve web araması ile yapıldı, kaynaklar satırlarda.

- [x] LM5164: V_FB 1.2 V, EN 1.5 V, R_ON 100 k = 300 kHz, tip-3 ağı → değerler düzeltildi ([TI SNVSAU4](https://www.ti.com/lit/pdf/SNVSAU4))
- [x] LM5109B: **dahili bootstrap diyotu yok**, harici diyot gerekli → ES1D tasarımda. V_IH en kötü 2.2 V, 3.3 V lojik uygun ([TI LM5109B](https://www.ti.com/lit/gpn/LM5109B))
- [x] AP63205: 4.7 µH, 2×22 µF çıkış, 100 nF BST — datasheet tipik devresiyle aynı ([Diodes AP6320x](https://www.mouser.com/datasheet/2/115/AP63200_AP63201_AP63203_AP63205-1525010.pdf))
- [x] STM32G474: 35 pin fonksiyonu ST açık pin verisiyle doğrulandı. OCP komparatörleri OPAMP + girişlerine taşındı (3.4)
- [x] BSC035N10NS5: KiCad resmi kütüphanesinin sembol ve footprint'i (TDSON-8-1) kullanıldı
- [ ] WSLP2512 1 mΩ şönt: tedarik sırasında eşdeğeri seçilebilir (2512, 1 mΩ, ≥ 2 W)
- [ ] EEU-FR2A221: stok ve ölçü (12.5 mm çap, 5 mm adım footprint). Eşdeğer 100 V / 220 µF low-ESR olabilir
- [ ] USB-C HRO TYPE-C-31-M-12: sipariş edilen parçanın footprint ile eşleştiği kontrol edilmeli
- [ ] Yarışma kitabı: gerilim sınırı, acil stop kontaktörü, sigorta ve joulemetre gereksinimleri

## 8. İlk enerji verme (bring-up) prosedürü

**Güvenlik:** Akım sınırlı laboratuvar güç kaynağı kullanın. İlk denemelerde batarya kullanmayın. Kartı yanmaz bir zeminde çalıştırın. Göz koruması kullanın.

1. **Görsel kontrol:** Lehim köprüsü var mı, MOSFET'ler ve diyotların yönü doğru mu? +BATT ile GND arasında direnç ölçümü yapın (kısa devre olmamalı).
2. **Yalnızca besleme zinciri:** Köprüdeki MOSFET'ler takılmadan veya gate dirençleri sökülmüşken 15 V verin, akım sınırı 100 mA. Kontrol edin: +12 V (TP), +5 V, +3V3. Ardından 24 V ve 48 V'ta aynı ölçümler.
3. **MCU:** SWD veya USB DFU ile LED yakıp söndüren bir program yükleyin. USB enumerate oluyor mu? CAN loopback çalışıyor mu?
4. **Gate sinyalleri:** MOSFET'ler takılı değilken PWM çıkışlarını osiloskopla ölçün: dead-time doğru mu, HO–HS arasında 12 V var mı?
5. **Köprü, düşük gerilim:** MOSFET'ler takılı, 12 V, akım sınırı 0.5 A, motor bağlı değil. Sabit duty cycle ile SW_x düğümlerini ölçün, çınlama ve sıçramayı kontrol edin.
6. **Akım ölçümü kalibrasyonu:** Sıfır akımda ofseti okuyun. Bilinen bir yükle (güç direnci) kazancı doğrulayın.
7. **OCP testi:** DAC eşiğini düşük ayarlayın (örneğin 5 A) ve kesmenin tetiklendiğini doğrulayın.
8. **Motor:** 24 V, düşük akım sınırı ile önce hall sıralamasını doğrulayın, sonra açık çevrim ve FOC. Gerilimi kademeli olarak 48 V'a çıkarın.

## 9. Layout rehberi (F2 için)

1. **Komütasyon döngüsü:** Her fazda MLCC (+BATT→GND) → QH drain → QL source → şönt → GND döngüsünü 1 cm² altında tutun. Mevcut floorplan bu düzene göre yapıldı (MLCC'ler köprünün solunda).
2. **Katmanlar:** L1 güç poligonları (+BATT, SW_x), L2 kesintisiz GND, L3 GND + sinyal, L4 güç poligonları ve ısı. +BATT ve SW_x için yüzeyde geniş poligon kullanın, L4'te paralelleyin, aralarında yoğun via dizisi olsun.
3. **Akım taşıma:** 1 oz bakırda faz poligonları ön ve arka yüzde paralel (~8 mm), +BATT iç düzlemde. 30 A'de faz başına ≈0.3 W ısınma. Pabuç pedlerinden köprüye giden yolu kısa tutun.
4. **Kelvin ölçüm:** SHx_P ve SHx_N yollarını şönt pedlerinden (net-tie noktasından) diferansiyel çift olarak, birbirine paralel ve yakın çizip MCU'ya taşıyın. Güç akımı bu yollardan geçmemeli.
5. **Gate döngüsü:** HO–gate ve HS–source yollarını yan yana çizin. LO yolu ile GND dönüşü de yan yana olmalı.
6. **Isıl tasarım:** Her MOSFET drain pedinin altına 0.3 mm'lik via dizisi koyun, alt yüzde açık bakır alanı bırakın (ısı pedi ve alüminyum plaka için). NTC (TH1) faz B köprüsünün yanında. Layout'ta alçak taraf MOSFET'e daha da yaklaştırın.
7. **Aralıklar:** HV net sınıfı (48–60 V netleri) için 0.6 mm aralık tanımlandı (IPC-2221 B2, dış katman). KiCad bunu otomatik uygular.
8. **Analog bölge:** OPAMP ölçüm dirençleri MCU'ya yakın. +3.3VA ferritinden sonra dekuplaj VDDA ve VREF+ pinlerinin hemen yanında olmalı.

> **Önemli:** Layout başladıktan sonra `tools/gen_pcb.py` **tekrar çalıştırılmamalı**, aksi halde elle yapılan yerleşimin üzerine yazar. Şema değişikliklerini KiCad'de *Tools → Update PCB from Schematic (F8)* ile aktarın. Footprint'ler sembollere bağlı olduğu için senkron korunur.

## 10. Firmware planı

- **Hızlı yol:** ST Motor Control Workbench + MC SDK (STM32G474 için resmi destek). Kart tanımı bu pin haritasıyla oluşturulur. Akım ölçümü "3 şönt, dahili OPAMP" modunda ayarlanır.
- **Verim odaklı ayarlar:** MTPA, alan zayıflatma kapalı, PWM frekansının ve dead-time'ın ölçümle optimize edilmesi, düşük hızda hall ve yüksek hızda sensörsüz gözlemciye geçiş.
- **Telemetri:** CAN üzerinden akım, gerilim, sıcaklık ve enerji (Wh) bilgisi. UART üzerinden Nextion ekran.

## 11. Riskler

| Risk | Etki | Önlem |
|---|---|---|
| Yazılım hatasıyla aynı fazda iki MOSFET'in birden açılması (shoot-through) | MOSFET yanması | TIM1 donanım dead-time'ı + COMP ile OCP. rev0.2'de LM5109 girişlerine donanım kilitlemesi (74LVC kapılar) eklenebilir |
| 100 V'a yakın gerilim sıçraması | MOSFET hasarı | Kısa komütasyon döngüsü, RC snubber footprint'leri (DNP) hazır, gate direnci ayarlanabilir |
| Datasheet doğrulanmamış değerler | Besleme çalışmaz | Bölüm 7 tamamlanmadan sipariş verilmez |
| Takım deneyimi | Gecikme | Bring-up'ın adım adım yapılması, her fazın bağımsız test edilmesi |

## 12. Dosya yapısı ve dosyaları yeniden üretme

```
hardware/sem-g4-driver/
├── docs/PLAN.md                 ← bu dosya
├── docs/schematic.pdf           ← şemanın PDF çıktısı
├── docs/pcb_floorplan.png       ← yerleşim görüntüsü
├── bom/BOM.csv                  ← malzeme listesi
├── kicad/                       ← KiCad 7 projesi (KiCad 8/9 ile de açılır)
│   ├── sem-g4-driver.kicad_pro / .kicad_sch / .kicad_pcb
│   └── power, bridge, sense, mcu, io .kicad_sch   (5 alt sayfa)
└── tools/
    ├── design.py     ← DEVRENİN TEK KAYNAĞI (bileşenler + netler)
    ├── gen_sch.py    ← şema üretici
    ├── verify.py     ← KiCad netlistini tasarımla karşılaştırır (ERC-benzeri)
    ├── gen_pcb.py    ← ilk PCB/floorplan (yalnızca bir kez!)
    ├── gen_bom.py    ← BOM
    └── build.sh      ← hepsini çalıştırır
```

Rev 0.1 için karar şu: şema şimdilik `design.py` üzerinden üretiliyor. Takım KiCad'de doğrudan çalışmaya geçmeye karar verdiğinde `.kicad_sch` dosyaları kaynak olur ve jeneratör bırakılır.

Rev 0.2'de eklenen araçlar: `route_power.py` (güç bakırı ve via'lar), `router.py` (ızgara tabanlı A* router, sök-ve-yeniden-çiz), `gen_fab.py` (Gerber, delik, CPL, JLC BOM → `fab/`).

## 13. Üretim durumu (rev 0.2, 2026-11-30)

| Kontrol | Durum |
|---|---|
| Şema bağlantı doğrulaması (`verify.py`) | ✅ Geçti (235 bileşen, 131 net) |
| MCU pin haritası (ST açık pin verisi) | ✅ 35/35 fonksiyon doğrulandı |
| Kritik datasheet değerleri | ✅ LM5164, LM5109B, AP63205 (Bölüm 7) |
| Courtyard çakışması | ✅ 0 |
| DRC: aralık / kısa devre / delik | ✅ 0 hata ([drc_report.txt](drc_report.txt)) |
| DRC: boşta yol / via | ✅ 0 |
| Güç katı bakırı (faz, +BATT, şönt, Kelvin) | ✅ Tamam |
| Sinyal yolları | ⚠️ Otomatik router ile çizildi. **18 bağlantı eksik** (aşağıda) |
| Silkscreen | ⚠️ 148 kozmetik uyarı (referans yazıları üst üste). Üretimi engellemez, toparlanması önerilir |
| Gerber / delik / CPL / JLC BOM | ✅ `fab/` klasöründe üretiliyor. **Eksik bağlantılar tamamlanmadan sipariş verilmemeli** |

**Eksik 18 bağlantı:** AUX_IN, BOOT0, CAN_RX, ESTOP_OK, ISC_P, ISC_N, LED_STATUS, PWM_BL, PWM_CH_M, PWM_CL_M, TEMP_MOTOR, USB_DP, USB_DM, VA_SENSE, VB_SENSE, VBUS_SENSE ve GND/+BATT düzlemine inen birkaç ped. KiCad'de *Route → Interactive Router* (push-and-shove) ile ratsnest çizgilerini takip ederek tamamlanabilir, yaklaşık 1 saatlik iş. Sonrasında DRC'de 0 bağlantı eksik kalmalı.

**Bilinen sınırlamalar:**
- Sinyal yolları otomatik router ile çizildi. Analog ölçüm hatlarında (VA/VB/VC/VBUS_SENSE, ISx) yer yer uzun ve çapraz yollar var. Son sürümde bu hatların MCU'ya kısa yoldan ve kesintisiz GND düzlemi üzerinden gitmesi için elle iyileştirme önerilir.
- JLCPCB montajında bazı footprint'lerin döndürme açıları farklı yorumlanabilir. Siparişte JLC'nin önizleme ekranında kontrol edilmeli.
- Layout bundan sonra KiCad'de elle düzenlenecekse `build.sh --pcb` **çalıştırılmamalı**, aksi halde kart baştan üretilir. Şema değişiklikleri F8 ile aktarılmalı.

**Rev 0.2 sanal test sonrası değişiklikler (2026-11-30):**
- VREF_IS bölücüsünün üst direnci 2.2k → **1.65k** (R44). SPICE, eski değerle akım ölçüm ofsetinin 1.43 V çıktığını ve firmware kalibrasyonunun bu yüzden kartı başlatmayacağını gösterdi.
- DC link kondansatörleri SEM görev profili için uygun. Sürekli > 15 A rms faz akımı gerekiyorsa polimer-hibrit kondansatör (≥ 3 A ripple) seçin.
- Yazılım, protokol ve sanal test sonuçları: [FIRMWARE.md](FIRMWARE.md)
