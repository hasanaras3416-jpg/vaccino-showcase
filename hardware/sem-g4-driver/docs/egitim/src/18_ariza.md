# Arıza arama rehberi

Her satırda belirti, olası sebep ve ilk yapılacak ölçüm var. Sırayla, **en basitten** başla.

## Besleme

| Belirti | Olası sebep | İlk ölçüm |
|---|---|---|
| Kaynak hemen akım sınırına dayanıyor | +BATT–GND kısa devre: ters kondansatör, delinmiş MOSFET, lehim köprüsü | Enerjiyi kes; +BATT–GND direnci; MOSFET'lerin D–S'sini tek tek ölç |
| +12V yok | XL7015 arızalı, SS310 ters, bobin kopuk | TP2; XL7015 EN pini; BUCK12_SW'de anahtarlama var mı (osiloskop) |
| +12V 12.36 V değil | FB bölücü yanlış direnç | 24k / 2.7k değerlerini ölç |
| +5V yok, +12V var | MP1584 arızalı veya EN | TP3; MP1584 SW pininde ~900 kHz |
| +3V3 yok, +5V var | AMS1117 ters/arızalı, +3V3 tarafında kısa | TP4; AMS1117 ısınıyor mu |
| +3.3VA düşük | Ferrit boncuk açık, analog tarafta kısa | TP14 ile TP4'ü karşılaştır |

## MCU ve yazılım

| Belirti | Olası sebep | İlk ölçüm |
|---|---|---|
| ST-Link bağlanmıyor | SWD kablosu ters, NRST, MCU beslemesi | +3V3; SWDIO/SWCLK pin sırası |
| LED'ler yanmıyor | Yazılım çalışmıyor, kristal salınmıyor | 8 MHz kristal (osiloskop, ×10 prob) |
| Kırmızı LED yanık, CALIBRATION hatası | Akım ofseti 1.65 ± 0.1 V dışında | TP6/7/8 ve TP9; TLV9062 beslemesi; VREF bölücüsü |
| Telemetri gelmiyor | TX/RX ters, GND yok, yanlış baud | USB-seri adaptörün 230400 8N1 ayarı |

## Koruma

| Belirti | Olası sebep | İlk ölçüm |
|---|---|---|
| OCP_N sürekli 0 | Bir ISx_OUT > 3.05 V veya VBUS_SENSE > 2.79 V; LM393'te +5V yok | TP6/7/8, TP13; LM393 pin 8 = 5 V |
| SD_HW hep 3.3 V, enable veriliyor | ESTOP_OK = 0, OCP_N = 0 veya DRV_EN_MCU gelmiyor | TP12, TP10; PD14 |
| ESTOP_OK düşük, buton kapalı | Buton NC değil, kablo kopuk, konnektör +5 V vermiyor | ESTOP pin 1–2 arası; pin 2 gerilimi |
| Rastgele OC_HW hataları | OCP_N'ye gürültü kuplajı, eşik bölücüde yanlış direnç | OCP_N'yi osiloskopla izle; OCP_TH = 3.05 V mı |

## Güç katı

| Belirti | Olası sebep | İlk ölçüm |
|---|---|---|
| Bir faz çıkışı hep 0 | Üst sürücü çalışmıyor: bootstrap diyot/kondansatör, IR2110S | Alt MOSFET G–S darbeleri var mı; VB–VS (diferansiyel prob) |
| Bir faz çıkışı hep bara geriliminde | Alt sürücü çalışmıyor veya LIN gelmiyor | LIN pininde PWM; LO pininde darbe |
| MOSFET ısınıyor, motor yok | Kısmi shoot-through, ölü zaman yanlış, kapı yavaş | HIN–LIN arası boşluk; G–S kenar süreleri |
| Çok çınlama, Vds tepe > 80 V | Snubber takılı değil/yanlış, prob toprağı uzun | Yay GND ucu ile tekrar ölç; snubber 2.2 Ω / 2.2 nF |
| Snubber direnci çok sıcak | C değeri büyük, frekans yanlış | $P = CV^2 f$ ile karşılaştır |

## Motor

| Belirti | Olası sebep | İlk ölçüm |
|---|---|---|
| HALL hatası | Hall kablosu, 5 V besleme yok, çekme direnci | Hall pinlerinde 0/1 değişimi (motoru elle çevir) |
| Motor titriyor, dönmüyor | Hall tablosu yanlış, faz sırası yanlış | Hall öğrenmeyi tekrarla; iki fazı yer değiştirip tekrar öğren |
| Motor ters dönüyor | Faz sırası veya REVERSE bayrağı | Hall öğrenme yönü; DRIVE bayrakları |
| Gürültülü dönüş, $i_d$ büyük | Hall açı kayması | Hall öğrenme; ψ değeri |
| Akım salınıyor (vınlama) | PI kazançları yüksek: L tahmini yanlış | L'yi ölç, `mc_config.h`'yi güncelle |
| Hız 3300 d/dk'ya çıkmıyor | Zıt EMK sınırı (Bölüm 3), düşük batarya | Vbus; duty_mag telemetrisi (1'e yakınsa gerilim doymuş) |
| Kalkışta takılma | Hall dilim ortası açısı ±30° | Normal; tork sınırını ve rampayı kontrol et |
| STALL hatası | Fren basılıyken gaz, mekanik sıkışma | Tekerlek serbest mi |

## Altın kurallar

1. **Bir seferde bir şeyi değiştir.** Değiştirdiğini yaz.
2. Ölçmeden parça değiştirme.
3. Önce beslemeyi doğrula: arızaların yarısı besleme kaynaklıdır.
4. Osiloskopta **kısa toprak ucu** kullan. Yüksek tarafı diferansiyel probsuz ölçme.
5. Bir MOSFET yandıysa kapı sürücüsü de hasar görmüş olabilir: ikisini birlikte kontrol et.
