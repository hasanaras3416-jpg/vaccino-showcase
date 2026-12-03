# SEM-G4 — Mühendis Değerlendirme Rehberi

**rev 0.2 · Aralık 2026**

Bu kartı üretime vermeden önce deneyimli gözlerin bakmasını istiyoruz. Bu belge 10 dakikada kartı tanıtır, hangi dosyanın nerede olduğunu gösterir ve özellikle görüşünüzü almak istediğimiz konuları listeler. Sonunda bulgularınızı yazabileceğiniz bir tablo var.

## 1. Kart bir bakışta

| Özellik | Değer |
|---|---|
| Uygulama | Shell Eco-marathon aracı, 48 V / 1000 W / 20 A, 3 fazlı BLDC/PMSM, 5 telli hall, diferansiyelli motor |
| Besleme | 48 V nominal (13S), 60 V mutlak sınır; SMCJ58A TVS |
| MCU | STM32G474RET6: dahili 3 OPAMP akım ölçümü, 3 komparatör + DAC ile donanım aşırı akım kesmesi (TIM1 break) |
| Güç katı | 6× BSC035N10NS5 (100 V, 3.5 mΩ), 3× LM5109B yarım köprü sürücü, 3× 1 mΩ alt taraf şönt (Kelvin) |
| Beslemeler | LM5164 (48 → 12 V), AP63205 (12 → 5 V), TLV75733 (5 → 3.3 V) |
| Kontrol | Hall destekli FOC, 20 kHz merkez hizalı PWM, 300 ns dead-time |
| Haberleşme | UART (araç STM32F, COBS + CRC16), CAN (TJA1051), I2C; yükleme SWD |
| Güvenlik | Donanım ESTOP zinciri (7× 74LVC1G08 AND kapısı, kablo kopunca kapanır), 200 ms haberleşme bekçisi |
| PCB | 140 × 100 mm, 4 katman (L2 kesintisiz GND, L3 +BATT/GND), 1 oz, ENIG; tek yüz SMD (188 parça) |

## 2. Dosya haritası

| Klasör | İçerik |
|---|---|
| `02_Muhendislik` | Tasarım incelemesi, test raporu, şema PDF, tasarım planı (hesaplar, pin haritası), yazılım belgesi, bu rehber |
| `03_Uretim` | Gerber, delik, BOM, CPL, DRC raporu, üretim rehberi |
| `04_KiCad_Projesi` | KiCad projesi (KiCad 7 ile oluşturuldu; 8/9 açarken yükseltir) |
| `05_Mekanik` | STEP, basitleştirilmiş 3B zarf (STL), DXF, ölçü ve ağırlık belgesi |
| `07_Kaynak_Kod` | Şema/PCB üreten betikler, firmware, simülasyonlar (SPICE ve sanal sürüş) |

## 3. Görüşünüzü özellikle almak istediğimiz konular

### Güç katı ve yerleşim

1. Faz hücresi yerleşimi: MOSFET'ler, sürücü ve dekuplaj kondansatörleri arasındaki akım döngüsü yeterince küçük mü? (`06_Gorseller/pcb_on_yuz.png`, faz A/B/C üstte)
2. Şönt Kelvin bağlantıları net-tie ile pedin dış tarafından alınıyor. Bu yaklaşım ve kuvvetlendiriciye giden yollar uygun mu?
3. Şönt GND dönüşü GND düzlemine faz başına 7/5/7 via (0.8/0.4 mm) ile iniyor. 20 A tepe için yeterli mi?
4. Anahtarlama düğümünde snubber yeri var ama takılmıyor (DNP). İlk testte gerekir mi?

### Analog ve kontrol

5. Gerilim ölçüm hatları (VA/VB/VC_SENSE) otomatik yönlendirmede uzun gidiyor; GND düzleminin üzerinde ve RC filtreli. Kabul edilebilir mi, yoksa elle kısaltılmalı mı?
6. Akım ölçümü: G=20 fark kuvvetlendirici, 1.65 V ofset, ±75 A ölçüm aralığı, 437 kHz bant. Sizce mantıklı mı?

### Güvenlik ve dayanıklılık

7. ESTOP zinciri: donanım AND kapıları + TIM1 break. Eksik bir hata senaryosu görüyor musunuz?
8. DC link: 4× 220 µF / 100 V elektrolitik + 2.2 µF MLCC'ler. Motor nominali ~6 A, tepe 20 A. Yeterli mi?
9. 48–60 V netlerinde 0.6 mm aralık (IPC-2221B B2). Araç ortamı (titreşim, nem) için ek önlem (konformal kaplama) önerir misiniz?

### Üretim

10. DFM: en ince yol/aralık 0.15 mm, via 0.3/0.6 mm, en yakın SMD ped kenara 2.5 mm. Çalıştığınız fabrikalar için sorun var mı?

### Yazılım (isteğe bağlı)

11. Koruma eşikleri (`firmware/driver/core/mc_config.h`): faz akımı 40 A (ilk denemelerde 25 A önerildi), aşırı gerilim 58 V, düşük gerilim 32 V, MOSFET sıcaklık sınırı 105 °C.

## 4. Bilinen sınırlar (zaten farkındayız)

- Kart fiziksel olarak üretilmedi; bütün testler simülasyon. Fiziksel test listesi: Tasarım İncelemesi Bölüm 7.
- DC link kondansatörleri sürekli 30 A rms'de sınırı aşıyor (SPICE); bu motor için gerekmeyen bir yük.
- Motor ve araç parametreleri simülasyonda tahmin.
- KiCad 7 komut satırında ERC yok; şema netlist tabanlı bir betikle doğrulandı.

<div style="page-break-before: always"></div>

## 5. Geri bildirim tablosu

Önem: **K** = kritik (üretimden önce düzeltilmeli) · **Ö** = önemli (ilk revizyonda) · **T** = tavsiye

<table class="feedback">
<colgroup><col style="width:4%"><col style="width:22%"><col style="width:36%"><col style="width:10%"><col style="width:28%"></colgroup>
<tr><th>#</th><th>Konu / dosya / parça</th><th>Bulgu</th><th>Önem (K/Ö/T)</th><th>Önerilen çözüm</th></tr>
<tr><td>1</td><td></td><td></td><td></td><td></td></tr>
<tr><td>2</td><td></td><td></td><td></td><td></td></tr>
<tr><td>3</td><td></td><td></td><td></td><td></td></tr>
<tr><td>4</td><td></td><td></td><td></td><td></td></tr>
<tr><td>5</td><td></td><td></td><td></td><td></td></tr>
<tr><td>6</td><td></td><td></td><td></td><td></td></tr>
<tr><td>7</td><td></td><td></td><td></td><td></td></tr>
<tr><td>8</td><td></td><td></td><td></td><td></td></tr>
</table>

**Değerlendiren:** ______________________________ **Tarih:** ______________

**Genel görüş:** ☐ Üretime verilebilir  ☐ Düzeltmelerle verilebilir  ☐ Önce büyük değişiklik gerekli
