# Büyük resim ve kart turu

## Hedefler

- Sürücünün araçtaki görevini bir cümleyle söyleyebilmek.
- Kartın 9 bölgesini fotoğrafta gösterebilmek.
- Enerjinin ve bilginin kart üzerinde hangi yoldan aktığını çizebilmek.

## Kavram: motor sürücü ne yapar?

Batarya **doğru akım** (DC) verir: iki kablo, sabit 48 V. Fırçasız motorun ise **üç sargısı**
vardır ve dönmesi için bu sargılardan sırayla, doğru anda, doğru miktarda akım geçmesi
gerekir. Sürücü, batarya ile motor arasındaki "akıllı anahtar kutusudur":

1. Rotorun nerede olduğunu **hall sensörlerinden** öğrenir.
2. Üç sargıdaki akımı **şöntlerle** ölçer.
3. İstenen torka göre her fazın gerilimini hesaplar (**FOC** algoritması).
4. Bu gerilimi altı MOSFET'i saniyede 20 000 kez açıp kapatarak (**PWM**) üretir.
5. Bir şey ters giderse (aşırı akım, aşırı gerilim, acil stop) MOSFET'leri **mikrodenetleyiciden
   bağımsız olarak** donanımla kapatır.

Araçtaki yeri şöyle:

```mermaid
flowchart LR
  PEDAL[Gaz pedalı] --> VC[Araç kontrolcüsü<br/>STM32F103]
  PC[Otonom bilgisayar] <--> VC
  VC <-->|UART 230400<br/>DRIVE / telemetri| DRV[SEM-G4 sürücü<br/>STM32F407]
  ESTOP[Acil stop butonu] -->|donanım| DRV
  BATT[Batarya 48 V] --> DRV
  DRV -->|3 faz| MOT[Motor 1 kW]
  MOT -->|hall + NTC| DRV
```

Sürücü gazı bir **tork isteği** (binde, ‰) olarak alır. Pedalı okumak, freni uygulamak ve
otonom bilgisayarla konuşmak araç kontrolcüsünün işidir. Bu ayrım bilinçlidir: hızlı ve
tehlikeli işler (akım denetimi, korumalar) sürücüde, karar işleri araç kontrolcüsündedir.

## Bu kartta: temel sayılar

| Özellik | Değer | Nereden geliyor |
|---|---|---|
| Batarya gerilimi | 48 V nominal (39–55 V çalışma) | Takımın batarya paketi |
| Güç | 1 kW sürekli hedef | Motor etiketi |
| Faz akımı | 40 A tepe (kısa süre), 30 A sürekli sınır | `mc_config.h`, I²t |
| Motor nominal akımı | 20 A | Motor etiketi (TAHMİN/etiket) |
| Yarış ortalaması | ~6 A | Eco-marathon sürüş profili (TAHMİN) |
| PWM frekansı | 20 kHz | İnsan kulağının üstü, kayıplar makul |
| MOSFET | 6× IRFB4110 (100 V, 3.7 mΩ) | TO-220, alüminyum baraya vidalı |
| Kapı sürücü | 3× IR2110S | Yüksek/alçak taraf, bootstrap |
| MCU | STM32F407VGT6, 168 MHz | FPU'lu Cortex-M4 |
| Akım ölçümü | 3× 5 mΩ şönt + TLV9062 | ±66 A ölçüm aralığı |
| Kart | 2 katman, 2 oz (70 µm) bakır, 1.6 mm FR-4 | `MANUFACTURING.md` |

## Kart turu

Aşağıdaki fotoğraf (KiCad'den çıkarılmış üst yüz görüntüsü) kartı 9 bölgeye ayırıyor. Bu
bölgeleri ezberle; kitabın geri kalanı hep bunlara dönecek.

![Kartın 9 bölgesi. Numara sırası, enerjinin ve bilginin aktığı sırayı kabaca izler.](../img/f16_kart_bolgeler.png)

1. **Güç katı.** Kartın üst kenarındaki 6 MOSFET (her faz için bir üst, bir alt) ve hemen
   altlarındaki 3 kapı sürücü. MOSFET'ler kartın dışına doğru bakar; alüminyum L baraya
   vidalanır, bara da ısıyı dağıtır.
2. **DC link.** Dört büyük 470 µF kondansatör. Bataryadan gelen kablonun endüktansına karşı
   MOSFET'lerin hemen yanında enerji deposu görevi görür.
3. **Şönt ve akım kuvvetlendiricileri.** Her alt MOSFET'in kaynağı ile GND arasında 5 mΩ şönt,
   onların üzerindeki küçük gerilimi büyüten TLV9062'ler.
4. **Besleme.** 48 V'tan 12 V (kapı sürücüler, fan), 12 V'tan 5 V, 5 V'tan 3.3 V üreten zincir.
5. **MCU.** STM32F407 ve 8 MHz kristali.
6. **Koruma.** LM393 karşılaştırıcılar ve 74HC00 NAND kapıları: MCU'dan bağımsız kapatma.
7. **Konnektörler.** Hall, gaz/fren, ESTOP, CAN, UART, I²C.
8. **Güç pabuçları.** BAT+, BAT− ve faz A/B/C için M4 cıvatalı pabuçlar.
9. **SWD.** Yazılım yükleme ve hata ayıklama başlığı (ST-Link).

## Enerji ve bilgi akışı

```mermaid
flowchart TB
  subgraph GUC[Güç yolu - kalın bakır]
    B[BAT 48 V] --> DCL[DC link<br/>4×470 µF]
    DCL --> Q[6× IRFB4110]
    Q --> SH[3× 5 mΩ şönt] --> G[GND]
    Q --> M[Motor A/B/C]
  end
  subgraph SINYAL[Sinyal yolu]
    SH --> AMP[TLV9062] --> ADC[MCU ADC]
    HALL[Hall] --> MCU[STM32F407]
    ADC --> MCU
    MCU -->|PWM| DRV[IR2110S] --> Q
    AMP --> CMP[LM393] --> NAND[74HC00] -->|SD_HW| DRV
    NAND -->|BKIN| MCU
  end
```

Bu çizimde iki ayrı dünya var. **Güç yolu** onlarca amper taşır: kalın bakır, kısa yollar, büyük
parçalar. **Sinyal yolu** miliamper ve milivolt düzeyindedir: ince yollar, gürültüden korunması
gereken analog hatlar. PCB tasarımının (Bölüm 15) çoğu, bu iki dünyanın birbirini bozmamasını
sağlamakla ilgilidir.

## Kendini sına

1. Sürücü pedalı doğrudan okur mu? Okumuyorsa gazı nereden ve hangi biçimde alır?
2. Kartta kaç MOSFET var? Bunlardan kaçı "üst", kaçı "alt" MOSFET?
3. MCU kilitlenirse (yazılım donarsa) aşırı akımda MOSFET'leri kim kapatır?
4. DC link kondansatörleri neden MOSFET'lerin hemen yanına konmuş? Bataryanın yanına konsa ne
   olurdu?

## Tezgâhta

- Kartı eline aldığında bu 9 bölgeyi gerçek kart üzerinde bul ve parmağınla göster.
- Güç pabuçlarının (8) yönlerini kontrol et: BAT+ ve BAT− yazıları silkscreen'de.
