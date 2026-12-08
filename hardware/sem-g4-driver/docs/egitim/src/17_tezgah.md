# Tezgâh laboratuvarı: ilk enerji verme

## Hedefler

- Kartı ilk kez güvenli bir sırayla enerjilendirmek.
- Her test noktasında beklenen değeri bilmek ve sonucu kaydetmek.

<div class="warn">
<b>Güvenlik:</b> 48 V DC tek başına çoğu durumda öldürücü değildir, ama batarya kısa devrede
yüzlerce amper verir: kablolar erir, yangın çıkar. İlk denemeler <b>akım sınırlı laboratuvar
güç kaynağıyla</b> yapılır, batarya en son. Motor bağlıyken tekerlekler havada olur. Gözlük tak.
Kart çalışırken HV bölgesine dokunma.
</div>

## Gereken ekipman

- Akım sınırlı laboratuvar güç kaynağı (0–60 V, en az 3 A)
- Multimetre
- Osiloskop (en az 2 kanal, ≥ 50 MHz), mümkünse diferansiyel prob
- ST-Link V2 (SWD)
- 3.3 V USB-seri adaptör
- Motor, tekerlekleri havaya kaldıracak sehpa
- Acil stop butonu (NC)

## Test noktaları

| TP | Sinyal | Beklenen değer | Not |
|---|---|---|---|
| TP1 | +BATT | Kaynak gerilimi | |
| TP2 | +12V | 12.36 V | XL7015 |
| TP3 | +5V | ~4.98 V | MP1584 |
| TP4 | +3V3 | 3.30 V | AMS1117 |
| TP5, TP15, TP16 | GND | 0 V | Prob toprağını buraya bağla |
| TP6 / TP7 / TP8 | ISA / ISB / ISC_OUT | 1.65 V (0 A'de) | 23.5 mV/A, akım motora doğru → düşer |
| TP9 | VREF_IS | 1.65 V | |
| TP10 | OCP_N | 3.3 V normal, 0 V tetiklenmiş | |
| TP11 | SD_HW | 3.3 V sürücüler kapalı, 0 V açık | |
| TP12 | ESTOP_OK | ~3.4 V (5 V giriş), 0 V basılı | |
| TP13 | VBUS_SENSE | 48 V'ta 2.33 V | ×20.61 |
| TP14 | +3.3VA | 3.30 V | |

Koordinatlar `MANUFACTURING.md`'de. TP6–TP9 ve TP15'in silkscreen etiketi sığmadı; yerlerini
oradaki tablodan bul. PWM test noktası yok: HIN/LIN'i IR2110S'in pinlerinden ölç (SOIC-16W,
pin aralığı 1.27 mm, rahat problanır).

## Adım adım

### Adım 0: görsel kontrol ve direnç ölçümü (enerji yok)

- [ ] Lehim köprüsü, ters takılmış parça (elektrolitik kutbu, diyot yönü, entegre pin 1) yok.
- [ ] +BATT–GND, +12V–GND, +5V–GND, +3V3–GND kısa devre değil.
- [ ] Bir MOSFET'in G–S direnci ~10 kΩ.

### Adım 1: besleme zinciri (15 V, akım sınırı 100 mA, MOSFET'ler takılı ama motor yok)

- [ ] Akım birkaç on mA'de oturuyor (sınıra dayanmıyor).
- [ ] TP2 +12V: ____ V (beklenen: XL7015 15 V girişte 12 V'a yakın veya biraz altı)
- [ ] TP3 +5V: ____ V
- [ ] TP4 +3V3: ____ V, TP14 +3.3VA: ____ V
- [ ] Gerilimi 48 V'a çıkar (akım sınırı 200 mA). TP2: ____ V (12.36 ± 0.4)

### Adım 2: yazılım yükleme

- [ ] ST-Link ile SWD başlığına bağlan (1 +3V3, 2 SWDIO, 3 SWCLK, 4 GND, 5 NRST).
- [ ] `st-flash write build/sem_g4_driver.bin 0x08000000`
- [ ] Yeşil LED yanıp sönüyor, kırmızı sönük → ofset kalibrasyonu geçti.

### Adım 3: analog ve koruma zinciri (48 V, motor yok)

- [ ] TP6/7/8: ____ / ____ / ____ V (1.65 ± 0.05)
- [ ] TP9 VREF_IS: ____ V
- [ ] TP13 VBUS_SENSE: ____ V (48 V'ta 2.33)
- [ ] TP10 OCP_N: ____ V (3.3)
- [ ] TP11 SD_HW: ____ V (yazılım enable vermeden 3.3)
- [ ] ESTOP butonuna bas: TP12 → 0 V, TP11 3.3 V'ta kalıyor. Bırak: TP12 ~3.4 V.
- [ ] Telemetri: `sem_host.py monitor PORT --direct` → durum IDLE, Vbus ≈ 48.0 V.

### Adım 4: PWM ve ölü zaman (12–15 V, motor yok)

- [ ] Duty modunda düşük görevle enable ver.
- [ ] TP11 SD_HW → 0 V.
- [ ] Osiloskop: HIN_A ve LIN_A asla birlikte yüksek değil; aralarında ~400 ns.
- [ ] Frekans 20.00 kHz.
- [ ] SW_A: 0 ile bara gerilimi arasında kare dalga.
- [ ] Alt MOSFET G–S: ~12 V darbeler, aşım < 15 V.

### Adım 5: motor parametreleri

- [ ] Faz-faz direnci ÷ 2 = R: ____ Ω
- [ ] Endüktans (LCR metre, faz-faz ÷ 2) = L: ____ µH
- [ ] Kutup çifti (bir mekanik turda hall geçişi ÷ 6): ____
- [ ] ψ (sabit hızda faz-faz EMK tepe / (√3 · ωe)): ____ Wb
- [ ] Değerleri `mc_config.h`'ye yaz, yeniden derle ve yükle.

### Adım 6: hall öğrenme (24 V, akım sınırı 2 A, tekerlek havada)

- [ ] `sem_host.py learn-halls PORT`
- [ ] Motor ~3.5 s yavaşça dönüyor ve duruyor. Tablo flash'a yazıldı.

### Adım 7: ilk dönüş

- [ ] `param PORT MAX_PHASE_CURRENT_mA 10000` (10 A ile başla)
- [ ] `auto PORT --direct --throttle 100` (binde 100)
- [ ] Motor düzgün ve sessiz dönüyor. Telemetride $i_d$ ≈ 0.
- [ ] ESTOP testi: dönerken butona bas → motor hemen serbest.
- [ ] UART kablosunu çek → 200 ms içinde durur.

### Adım 8: batarya ve yük testleri

- [ ] Akım sınırlı kaynaktan bataryaya geç (sigorta takılı!).
- [ ] Isıl test (Bölüm 14).

## Sonuç kaydı

Her ölçümü tarih ve kart seri numarasıyla bir deftere veya depoda bir dosyaya yaz. Beklenenden
%5'ten fazla sapan her değeri Bölüm 18'e göre incele.
