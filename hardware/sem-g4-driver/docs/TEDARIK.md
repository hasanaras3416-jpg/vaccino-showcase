# SEM-G4 rev 0.3 — Yurt İçi Tedarik Listesi

**Kural:** Bütün bileşenler Türkiye'den, mümkünse stoktan alınabilmeli. Öncelikli kaynak [direnc.net](https://www.direnc.net).
**Durum tarihi:** 2026-12-05. Stok ve fiyatlar hızla değişir; sipariş günü her satırı sitede kontrol edin.

Durum sütunu:
- ✅ **Listede** — ürün sayfası direnc.net'te bulundu, sayfada "Tükendi" etiketi görülmedi.
- ⚠️ **Kontrol** — ürün var ama bazı sayfalarda "Tükendi" / "Stokta yok" görüldü; yedeği yazılı.
- 🔎 **Genel parça** — tek tek aranmadı; yurt içinde yaygın bulunan standart bir parça (0805 pasif vb.).

## Ana bileşenler

| Görev | Parça (kart üzerinde) | Adet | Durum | Kaynak | Yedek / not |
|---|---|---|---|---|---|
| Mikrodenetleyici | STM32F407VGT6 (LQFP-100) | 1 | ✅ Listede (~373 TL) | [direnc.net STM sayfası](https://www.direnc.net/stm-mikrodenetleyici) | STM32G474 yurt içinde yok (Özdisan'da stok 0) |
| MOSFET | IRFB4110PBF (TO-220, 100 V, 3.7 mΩ) | 6 | ⚠️ Kontrol | [direnc.net IRFB4110](https://www.direnc.net/irfb4110pbf-n-kanal-mosfet-to220-100v-180a) | Bir kategori sayfasında "Tükendi" görüldü. Yedek: IRFP4310Z (TO-247) aynı devrede çalışır, footprint farklı |
| Yarım köprü sürücü | IR2104S (SOIC-8) | 3 | ⚠️ Kontrol (~55 TL) | [direnc.net IR2104 SOIC-8](https://www.direnc.net/ir2104-smd-mosfet-surucu-entegresi-soic8-en) | Bir listede stokta yok. Yedek: IRS2104S (aynı pinout, 3.3 V lojikle daha rahat) |
| Akım kuvvetlendiricisi | TLV9062IDR (SOIC-8, 10 MHz) | 2 | ✅ Listede | [direnc.net TLV9062](https://www.direnc.net/tlv9062idr-10mhz-opamp-entegresi-soic8-en) | |
| Aşırı akım karşılaştırıcısı | LM393DT (SOIC-8) | 2 | ✅ Listede (~4 TL) | [direnc.net LM393DT](https://www.direnc.net/lm393dt-smd-soic8-komparator-entegresi-en) | |
| Güvenlik lojiği | 74HC08 (SOIC-14) | 1 | ✅ Listede (~9 TL) | [direnc.net 74HC08](https://www.direnc.net/74hc08-smd-quad-2-input-and-gate-en) | |
| CAN alıcı-verici | SN65HVD230DR (SOIC-8, 3.3 V) | 1 | ⚠️ Kontrol (~140 TL) | [direnc.net SN65HVD230](https://www.direnc.net/sn65hvd230dr-smd-can-arayuz-entegresi-en) | Bir sayfada tükendi. Yedek: [TJA1042T](https://www.direnc.net/tja1042t-45ma-smd-yuksek-hizli-can-alici-verici-entegre-soic8-en) (pin dizilimi aynı; ancak 5 V ister: pin 3 +3V3 yerine +5V'a bağlanmalı, RXD çıkışı 5 V olur ve F407'nin PB8 pini 5 V toleranslıdır) |
| CAN koruması | SM712 (SOT-23) | 1 | ✅ Listede | [direnc.net SM712](https://www.direnc.net/sm712-tct-12v-400w-sot23-diyot-en) | NUP2105L yerine |
| 48 → 12 V | XL7015E1 (TO-252-5) | 1 | ✅ Listede (~34 TL) | [direnc.net XL7015](https://www.direnc.net/xl7015e1-50khz-100v-08a-dc-dc-voltaj-regulator-to252) | Devre XLSEMI datasheet uygulama devresine göre |
| 12 → 5 V | MP1584EN (SOIC-8 EP) | 1 | ✅ Listede (~50 TL) | [direnc.net MP1584](https://www.direnc.net/mp1584en-lf-z-soic8-dc-dc-voltaj-regulator-entegresi) | Değerler MPS datasheet 5 V tablosundan |
| 5 → 3.3 V | AMS1117-3.3 (SOT-223) | 1 | ⚠️ Kontrol (~4 TL) | [direnc.net AMS1117 3V3](https://www.direnc.net/ams1117-smd-3v3-dogrusal-voltaj-regulatoru-en) | Bir sayfada tükendi. Yedek: LM1117-3.3 (aynı pinout) |
| Akım şöntü | 5 mΩ 2512 %1 3 W (Isabellenhütte) | 3 | ✅ Listede | [direnc.net 5mR 2512](https://www.direnc.net/5mr-2512-sont-direnc-en) | 1 mΩ yurt içinde bulunamadı; kazanç 6.2'ye ayarlandı |
| Bootstrap diyodu | ES1D (SMA) | 3 | ✅ Listede (~6 TL) | [direnc.net ES1D](https://www.direnc.net/es1d-1a-200v-hizli-diyot-do214ac-sma) | Yedek: US1M |
| DC link | 220 µF 100 V elektrolitik, Ø13 × 21 mm | 4 | ✅ Listede (Lescon) | [direnc.net 220 µF](https://www.direnc.net/220uf-capacitor) | 105 °C / low-ESR seri tercih edilir; ripple akımı datasheet'ten kontrol |
| Konnektörler | 2.54 mm tunik erkek, dik (3/4/5/6 pin) | 7 | ✅ Listede (~1 TL) | [direnc.net 2.54 mm tunik](https://www.direnc.net/254-mm-tunic) | Kablo tarafı: dişi tunik + krimp |
| Programlama | 1×5 2.54 mm erkek pin header | 1 | ✅ Listede | [direnc.net 1x5 header](https://www.direnc.net/5-pin-1x5-254mm-erkek-pin-header-tht) | ST-Link V2'ye dişi-dişi jumper |

## Genel parçalar (🔎 sipariş öncesi doğrulayın)

| Parça | Adet | Not |
|---|---|---|
| 0805 dirençler (%1) ve kondansatörler (X7R) | ~150 | Yurt içinde yaygın. 0603 yerine 0805 seçildi: stok ve elle lehim kolaylığı |
| 1 µF 100 V 1206 X7R | 7 | Köprü dekuplajı ve XL7015 girişi |
| 10 µF 25 V / 22 µF 10 V 1206 | 5 | Besleme filtreleri |
| 100 µF 25 V SMD elektrolitik (6.3 × 7.7) | 1 | XL7015 çıkışı |
| 22 µF 10 V tantal (A kılıf) | 1 | AMS1117 çıkışı |
| SMBJ58A TVS (SMB) | 1 | direnc.net'te SMBJ serisi var, 58 V varyantı listede görülmedi. Yedek: başka satıcıdan SMBJ58A veya P6KE68A (THT) |
| SS310 (SMC) / SS34 (SMA) Schottky | 1 / 1 | Buck regülatörler |
| BAT54S (SOT-23) | 1 | ESTOP kıskacı |
| 100 µH 1 A ve 15 µH 2 A SMD güç bobini | 1 / 1 | 12 × 12 mm ve 7 × 7 mm |
| 8 MHz SMD kristal 5032, 2 pin | 1 | CL 18-20 pF |
| 10k NTC 0805 B3950 | 1 | MOSFET sıcaklığı |
| 600 Ω ferrit 0805, 0.5 A PTC sigorta 1206 | 1 / 1 | |
| 6 × 6 mm tact buton (THT) | 1 | RESET |
| 0805 LED (yeşil ×2, kırmızı ×1) | 3 | |

## Mekanik

| Parça | Adet | Not |
|---|---|---|
| Alüminyum L profil (soğutucu bara), ~95 × 20 × 20 mm, 3 mm et | 1 | Kartın üst kenarına iki M3 ile vidalanır, 6 MOSFET tırnağı buna vidalanır |
| TO-220 silikon izolasyon pedi + plastik burç | 6 | MOSFET tırnakları drain'e bağlıdır: bara ile mutlaka izole edin |
| M3 vida + somun | 8 | 6 MOSFET + 2 bara |
| M4 cıvata + somun + pul, M4 kablo pabucu (4 mm²) | 5 | Batarya ve faz bağlantıları |
