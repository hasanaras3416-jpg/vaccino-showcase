# SEM-G4 — Mühendis Değerlendirme Rehberi

**rev 0.3.1 · Aralık 2026**

Bu kartı üretime vermeden önce deneyimli gözlerin bakmasını istiyoruz. Bu belge 10 dakikada kartı tanıtır, hangi dosyanın nerede olduğunu gösterir ve özellikle görüşünüzü almak istediğimiz konuları listeler. Sonunda bulgularınızı yazabileceğiniz bir tablo var.

**rev 0.3'ün ana kuralı:** Bütün parçalar Türkiye'den, mümkünse stoktan alınabilmeli (öncelikle direnc.net). rev 0.2'deki bazı parçalar (STM32G474, SMD 100 V MOSFET'ler, LM5109B, LM5164) yurt içinde bulunamadığı için devre bu kurala göre yeniden kuruldu ve kart 2 katmana indirildi. Parça parça kaynaklar: `03_Uretim/SEM-G4_Yurt_Ici_Tedarik.pdf`.

**rev 0.3.1:** Üretimden önceki son iç incelemede gate sürücüsü, DC link ve akım payı güçlendirildi (IR2110S, 4× 470 µF, snubber, fan, 40 A tepe / 30 A sürekli). Gerekçeler ve SPICE karşılaştırmaları: Rev 0.3.1 Analizi (`REV031_ANALIZ`).

## 1. Kart bir bakışta

| Özellik | Değer |
|---|---|
| Uygulama | Shell Eco-marathon aracı, 48 V / 1000 W / 20 A, 3 fazlı BLDC/PMSM, 5 telli hall, diferansiyelli motor |
| Besleme | 48 V nominal (13S), 60 V mutlak sınır; SMBJ58A TVS |
| MCU | STM32F407VGT6 (LQFP-100, 168 MHz, 8 MHz kristal MCU'nun hemen yanında) |
| Güç katı | 6× IRFB4110 (TO-220, 100 V, 3.7 mΩ) alüminyum L baraya izoleli, 3× IR2110S yarım köprü sürücü (2 A; dead-time TIM1'de 400 ns), 10 Ω açma / 1N4148W + 2.2 Ω kapama, faz başına RC snubber (2.2 Ω + 2.2 nF), 3× 5 mΩ 2512 alt taraf şönt (Kelvin, net-tie) |
| Akım ölçümü | 2× TLV9062 fark kuvvetlendirici, G = 4.7 (23.5 mV/A, ±66 A), VREF 1.65 V tamponlu |
| Donanım koruması | 2× LM393: faz akımı > ~60 A veya bara > 57.5 V; 74HC00 ile SD_HW = NOT(BRK_N AND DRV_EN_MCU) üç IR2110S'nin SD girişine gider; BRK_N aynı zamanda TIM1 BKIN |
| Beslemeler | XL7015 (48 → 12.4 V), MP1584EN (12 → 5 V), AMS1117-3.3 |
| Kontrol | Hall destekli FOC, 20 kHz merkez hizalı PWM, ADC1/2/3 eşzamanlı enjekte ölçüm |
| Haberleşme | UART (araç STM32F, COBS + CRC16), CAN (SN65HVD230 + SM712 koruma), I2C; yükleme SWD (1×5, 2.54 mm) |
| PCB | 150 × 100 mm, **2 katman**, en ince yol/aralık 0.2 mm; SMD'lerin hepsi üstte, pasifler 0805 |

## 2. Dosya haritası

| Klasör | İçerik |
|---|---|
| `02_Muhendislik` | Tasarım incelemesi, test raporu, şema PDF, tasarım planı (hesaplar, pin haritası), yazılım belgesi, SPICE sonuçları, bu rehber |
| `03_Uretim` | Yurt içi tedarik listesi, Gerber, delik, BOM, CPL, DRC raporu, üretim rehberi |
| `04_KiCad_Projesi` | KiCad projesi (KiCad 7 ile oluşturuldu; 8/9/10 açarken yükseltir) |
| `05_Mekanik` | STEP, basitleştirilmiş 3B zarf (STL, L bara dahil), DXF, ölçü ve ağırlık belgesi |
| `07_Kaynak_Kod` | Şema/PCB üreten betikler, firmware, simülasyonlar (SPICE ve sanal sürüş) |

## 3. Görüşünüzü özellikle almak istediğimiz konular

### Güç katı ve yerleşim

1. **2 katman güç katı:** +BATT alt katmanda bir bant (bara altında) ve her DC link kondansatörüne giden parmaklarla dağıtılıyor; faz (SW) ve SRC bakırı üstte. GND her iki katmanda döküm, 3 mm ızgarada dikiş via'larıyla birleştiriliyor. Kart 2 oz bakırla sipariş edilecek; 40 A tepe / 30 A sürekli için yeterli mi?
2. **TO-220 + L bara:** MOSFET tırnakları üst kenarda tek bir alüminyum L baraya izoleli vidalanıyor. Gate döngüsü (IR2110S → 10 Ω / diyot + 2.2 Ω → TO-220 bacağı) ve dekuplaj (faz başına 2× 1 µF 1206) yerleşimi uygun mu?
3. Şönt Kelvin bağlantıları net-tie ile pedin iç tarafından alınıyor. Şönt GND dönüşü faz başına via ızgarasıyla alt GND'ye iniyor. Uygun mu?
4. Anahtarlama düğümünde RC snubber takılı (2.2 Ω 1206 + 2.2 nF). SPICE'ta Vds tepe 95 V → 73 V, direnç kaybı 0.13 W. Değerler ve yeri uygun mu?

### Analog ve kontrol

5. 2 katmanda kesintisiz bir GND düzlemi yok; analog ölçüm (akım, faz gerilimleri) üst/alt GND dökümü ve dikiş via'larına güveniyor. Şönt sinyali 1 mΩ yerine 5 mΩ seçilerek (23.5 mV/A) gürültüye karşı ~4 kat pay alındı. Yeterli mi?
6. MCU altında üstte ayrı bir GND adası var; VSS pinleri buna kısa yollarla, ada via'larla alt GND'ye ve köprü via'sıyla ana döküme bağlı. Bu yaklaşım uygun mu?

### Güvenlik ve dayanıklılık

7. Donanım kesme zinciri: LM393 (OCP ~60 A, OV 57.5 V) + ESTOP → 74HC00 → IR2110S SD ve TIM1 BKIN. IR2110S'nin dahili dead-time'ı yok; HIN/LIN 10k pull-down, TIM1 idle low. Eksik bir hata senaryosu görüyor musunuz?
8. DC link: 4× 470 µF / 100 V 105 °C elektrolitik (Ø16 × 31.5) + 6× 1 µF / 100 V MLCC. 20 A rms'de kondansatör başına 2.9 A ripple (SPICE); ölçütümüz ısıl (ESR 0.10 Ω varsayımıyla fanlı ~10 K). Varsayımlar makul mü?
9. IR2110S 3.3 V lojikle (VDD = 3.3 V) sürülüyor; SPICE'ta 20 A'de faz başına 2.48 W anahtarlama kaybı, Vth 2 V köşesinde kısmi kısa devre yok. Kart parazitikleri tahmin (bara 12 nH). Gate ağı ve 400 ns dead-time uygun mu?
10. 48–60 V netlerinde 0.6 mm aralık (IPC-2221B B2). Araç ortamı (titreşim, nem) için konformal kaplama önerir misiniz?

### Üretim

11. DFM: en ince yol/aralık 0.2 mm, via 0.3/0.6 mm, 2 katman, **2 oz**. Bildiğiniz yerli üreticiler için sorun var mı?

### Yazılım (isteğe bağlı)

12. Koruma eşikleri (`firmware/driver/core/mc_config.h`): faz akımı 40 A tepe / 30 A sürekli (I²t), yazılım anlık kesme 52 A, donanım ~60 A, fan 45/40 °C, aşırı gerilim 58 V, düşük gerilim 32 V, MOSFET sıcaklık sınırı 105 °C.

## 4. Bilinen sınırlar (zaten farkındayız)

- Kart fiziksel olarak üretilmedi; bütün testler simülasyon. Fiziksel test listesi: Tasarım İncelemesi Bölüm 7.
- Isıl değerler tahmin. Fansız güvenli sürekli akım ~11–12 A rms; üstünde fan gerekli (termostatlı).
- Sürekli %4 eğim; %5 yalnızca 40 A artırma süresince (~25 s). Sürekli %5 motorun tork sınırında.
- 6 kozmetik silk uyarısı (kondansatör "+" işareti diyot çerçevesine değiyor).
- Bazı parçalarda direnc.net'te "tükendi" görüldü; yedekleri tedarik listesinde.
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
