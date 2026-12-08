# Haberleşme

## Hedefler

- UART çerçeve yapısını okuyabilmek.
- COBS kodlamasını elle yapabilmek.
- CRC'nin neyi yakaladığını bilmek.

## Fiziksel katman

- **USART3** (PB10 TX, PB11 RX), **230 400 baud**, 8N1.
- Bir bayt 10 bit (başlangıç + 8 veri + bitiş): $230400 / 10 = 23\,040$ bayt/s.
- Kablo kısa (< 1 m), bükümlü, GND birlikte taşınmalı. Daha uzun ve gürültülü hatlar için kartta
  CAN donanımı hazır (SN65HVD230), protokolü yol haritasında.

## Çerçeve yapısı

```
COBS( [tip][uzunluk][veri ...][CRC16 lo][CRC16 hi] )  0x00
```

| Tip | Yön | İçerik | Sıklık |
|---|---|---|---|
| 0x01 DRIVE | araç → sürücü | sıra no, mod (0 kapalı / 1 tork / 2 hız / 3 duty), bayraklar (ENABLE, REGEN, REVERSE), setpoint | 50 Hz |
| 0x02 SET_PARAM | araç → sürücü | parametre no, int32 değer | olaya bağlı |
| 0x03 CLEAR_FAULT | araç → sürücü | — | olaya bağlı |
| 0x81 TLM_FAST | sürücü → araç | durum, hatalar, uyarılar, Vbus, I_bat, Iq, Iq_ref, rpm, duty | her DRIVE'a cevap |
| 0x82 TLM_SLOW | sürücü → araç | sıcaklıklar, enerji (mWh), şarj (mAh), süre, hall sayacı, sürüm | 5 Hz |
| 0x83 PARAM_ACK | sürücü → araç | parametre no, ok, geçerli değer | SET_PARAM'a cevap |

Bütün çok baytlı alanlar **little-endian**'dır (düşük bayt önce).

## COBS: neden ve nasıl?

Seri hatta bir çerçevenin nerede bittiğini bilmek gerekir. Basit çözüm: sonuna 0x00 koy. Ama
verinin içinde de 0x00 olabilir (ör. setpoint = 0). **COBS** (Consistent Overhead Byte Stuffing),
verinin içindeki bütün 0x00'ları kaldırır. Böylece 0x00 yalnızca çerçeve sonunda görülür.

**Kural:** Veriyi sıfırlarda bölersin. Her parçanın önüne "bir sonraki sıfıra kadar kaç bayt var
(+1)" yazarsın. Sıfırların kendisi kaybolur; alıcı bu sayılardan yerlerini bulur.

**Örnek:** Veri `11 22 00 33`.

1. İlk parça `11 22` (2 bayt), arkasından bir sıfır geliyor → önüne `03` yaz.
2. İkinci parça `33` (1 bayt), veri bitiyor → önüne `02` yaz.
3. Sonuç: `03 11 22 02 33`, ardından çerçeve sonu `00`.

Alıcı: `03` → sonraki 2 baytı al (`11 22`), sonra bir sıfır ekle. `02` → 1 bayt al (`33`), veri
bitti (sondaki sıfır eklenmez).

**Avantajı:** Bozuk bir bayt en fazla bir çerçeveyi kaybettirir; bir sonraki 0x00'da alıcı
yeniden senkronize olur. Ek yük en fazla her 254 baytta 1 bayttır.

## CRC16-CCITT

Çerçevenin sonuna eklenen 16 bitlik kontrol değeri. Alıcı aynı hesabı yapar; sonuç tutmazsa
çerçeve atılır. CRC16, **bütün tek ve çift bit hatalarını** ve 16 bitten kısa bütün hata
patlamalarını yakalar.

**Test sonucu** (`test_proto`, 612/612): 0–300 bayt COBS gidiş-dönüş, her tek bit hatasının
reddi ve 10⁻³ bit hata oranında 10 000 çerçeve. Hiçbir bozuk paket kabul edilmedi.

## Güvenlik kuralları

- **İletişim kesilmesi:** RUN durumunda 200 ms boyunca DRIVE gelmezse köprü kapanır. DRIVE 50 Hz'de
  geldiği için bu, art arda ~10 çerçeve kaybı demektir. Bağlantı geri gelse bile ENABLE bırakılıp
  tekrar verilmeden araç yeniden çalışmaz (T06: 191 ms'de kapandı).
- **Enable anında gaz basılı:** reddedilir (T03).
- **SET_PARAM** değerleri sürücü tarafında sınırlanır. Örneğin akım sınırı 40 A'den fazla
  yapılamaz. PARAM_ACK geçerli değeri geri bildirir.

## Hesap örneği: bant genişliği

DRIVE çerçevesi kabaca 2 (tip, uzunluk) + ~8 (veri) + 2 (CRC) + 1–2 (COBS) + 1 (sonlandırıcı)
≈ 15 bayt. 50 Hz'de $15 \cdot 50 = 750$ bayt/s. TLM_FAST cevabı ~25 bayt, 50 Hz'de 1250 bayt/s.
Toplam ~2 kB/s, hattın kapasitesinin (23 kB/s) %10'undan az. Bol pay var.

## Kendini sına

1. `00 00` verisini COBS ile kodla.
2. `05 AA BB CC DD` COBS verisini çöz.
3. Bir çerçevede bir bit bozulursa ne olur? Bir sonraki çerçeve etkilenir mi?
4. DRIVE 20 Hz'e düşürülürse iletişim zaman aşımı kaç çerçeve kaybına karşılık gelir?
5. CRC olmasaydı ve gürültü setpoint baytını 0x05'ten 0xF5'e çevirseydi ne olurdu?

## Tezgâhta

- `python3 tools/sem_host.py monitor PORT --direct` ile telemetriyi izle. Durum IDLE olmalı,
  Vbus doğru okunmalı.
- USB-seri adaptörün TX/RX'ini çapraz bağla, GND'yi unutma. 3.3 V lojik seviyesinde bir adaptör
  kullan.
