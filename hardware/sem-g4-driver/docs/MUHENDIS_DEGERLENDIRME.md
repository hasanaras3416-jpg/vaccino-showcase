# SEM-G4 — Mühendis Değerlendirme Rehberi

**rev 0.3 · Aralık 2026**

Bu kartı üretime vermeden önce deneyimli gözlerin bakmasını istiyoruz. Bu belge 10 dakikada kartı tanıtır, hangi dosyanın nerede olduğunu gösterir ve özellikle görüşünüzü almak istediğimiz konuları listeler. Sonunda bulgularınızı yazabileceğiniz bir tablo var.

**rev 0.3'ün ana kuralı:** Bütün parçalar Türkiye'den, mümkünse stoktan alınabilmeli (öncelikle direnc.net). rev 0.2'deki bazı parçalar (STM32G474, SMD 100 V MOSFET'ler, LM5109B, LM5164) yurt içinde bulunamadığı için devre bu kurala göre yeniden kuruldu ve kart 2 katmana indirildi. Parça parça kaynaklar: `03_Uretim/SEM-G4_Yurt_Ici_Tedarik.pdf`.

## 1. Kart bir bakışta

| Özellik | Değer |
|---|---|
| Uygulama | Shell Eco-marathon aracı, 48 V / 1000 W / 20 A, 3 fazlı BLDC/PMSM, 5 telli hall, diferansiyelli motor |
| Besleme | 48 V nominal (13S), 60 V mutlak sınır; SMBJ58A TVS |
| MCU | STM32F407VGT6 (LQFP-100, 168 MHz, 8 MHz kristal MCU'nun hemen yanında) |
| Güç katı | 6× IRFB4110 (TO-220, 100 V, 3.7 mΩ) alüminyum L baraya izoleli, 3× IR2104S yarım köprü sürücü (dahili 520 ns dead-time), 3× 5 mΩ 2512 alt taraf şönt (Kelvin, net-tie) |
| Akım ölçümü | 2× TLV9062 fark kuvvetlendirici, G = 6.2 (31 mV/A, ±50 A), VREF 1.65 V tamponlu |
| Donanım koruması | 2× LM393: faz akımı > 45 A veya bara > 57.5 V; 74HC08 ile ESTOP ve MCU enable'ı AND'lenip IR2104 ~SD girişlerine gider; aynı sinyal TIM1 BKIN |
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

1. **2 katman güç katı:** +BATT alt katmanda bir bant (bara altında) ve her DC link kondansatörüne giden parmaklarla dağıtılıyor; faz (SW) ve SRC bakırı üstte. GND her iki katmanda döküm, 3 mm ızgarada dikiş via'larıyla birleştiriliyor. 20 A tepe için yeterli mi? 2 oz bakır önerir misiniz?
2. **TO-220 + L bara:** MOSFET tırnakları üst kenarda tek bir alüminyum L baraya izoleli vidalanıyor. Gate döngüsü (IR2104 → 10 Ω → TO-220 bacağı) ve dekuplaj (faz başına 2× 1 µF 1206) yerleşimi uygun mu?
3. Şönt Kelvin bağlantıları net-tie ile pedin iç tarafından alınıyor. Şönt GND dönüşü faz başına via ızgarasıyla alt GND'ye iniyor. Uygun mu?
4. Anahtarlama düğümünde RC snubber yeri var ama takılmıyor (DNP). İlk testte gerekir mi?

### Analog ve kontrol

5. 2 katmanda kesintisiz bir GND düzlemi yok; analog ölçüm (akım, faz gerilimleri) üst/alt GND dökümü ve dikiş via'larına güveniyor. Şönt sinyali 1 mΩ yerine 5 mΩ seçilerek (31 mV/A) gürültüye karşı 5 kat pay alındı. Yeterli mi?
6. MCU altında üstte ayrı bir GND adası var; VSS pinleri buna kısa yollarla, ada da 9 via ile alt GND'ye bağlı. Bu yaklaşım uygun mu?

### Güvenlik ve dayanıklılık

7. Donanım kesme zinciri: LM393 (OCP 45 A, OV 57.5 V) + ESTOP → 74HC08 → IR2104 ~SD ve TIM1 BKIN. Eksik bir hata senaryosu görüyor musunuz?
8. DC link: 4× 220 µF / 100 V elektrolitik + 6× 1 µF / 100 V MLCC. Nominal ~6 A'de ripple sınır içinde; **sürekli 20 A'de kondansatör başına 2.9 A ripple** (SPICE), tipik elektrolitiğin üstünde. Low-ESR seri mi, daha fazla kondansatör mü?
9. IR2104'ün sürüş akımı düşük (~0.2/0.36 A); IRFB4110'un büyük gate yükünde anahtarlama kaybı baskın (hesap: 20 A'de ~12 W). rev 0.4 için IR2110S gibi daha güçlü bir sürücü önerir misiniz?
10. 48–60 V netlerinde 0.6 mm aralık (IPC-2221B B2). Araç ortamı (titreşim, nem) için konformal kaplama önerir misiniz?

### Üretim

11. DFM: en ince yol/aralık 0.2 mm, via 0.3/0.6 mm, 2 katman. Bildiğiniz yerli üreticiler için sorun var mı?

### Yazılım (isteğe bağlı)

12. Koruma eşikleri (`firmware/driver/core/mc_config.h`): faz akımı 30 A (yazılım anlık kesme 42 A, donanım 45 A), aşırı gerilim 58 V, düşük gerilim 32 V, MOSFET sıcaklık sınırı 105 °C.

## 4. Bilinen sınırlar (zaten farkındayız)

- Kart fiziksel olarak üretilmedi; bütün testler simülasyon. Fiziksel test listesi: Tasarım İncelemesi Bölüm 7.
- DC link kondansatörleri sürekli 20 A rms'de ripple sınırını aşıyor (SPICE). 6 A nominalde sorun yok.
- IR2104 ile anahtarlama kaybı yüksek; sürekli 20 A'de bara ve kutu havalandırması gerekir.
- 30 A faz akımı sınırıyla simülasyonda araç en fazla ~%4 eğim çıkabiliyor; sınır `SET_PARAM` ile 40 A'e çıkarılabilir.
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
