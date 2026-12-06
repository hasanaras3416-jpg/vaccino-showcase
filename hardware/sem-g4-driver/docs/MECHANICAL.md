# SEM-G4 Mekanik Veriler (rev 0.3.1, şase yerleşimi için)

Konumlar `kicad/sem-g4-driver.kicad_pcb` dosyasından ölçüldü. Bileşen yükseklikleri ve ağırlıklar datasheet tipik değerlerinden yapılmış **tahmindir**. İlk kart geldiğinde tartılıp ölçülmeli.

## 1. Dosyalar (`mech/` klasörü)

| Dosya | Kullanım |
|---|---|
| `SEM-G4_board.step` | KiCad'den dışa aktarılan, gerçek ölçülü çıplak PCB (delikler dahil). Bileşen 3B modelleri yok: dışa aktarıldığı ortamda KiCad 3B kütüphanesi kurulu değildi; bileşen hacmi için STL zarfını kullanın |
| `SEM-G4_envelope.stl` | Montajlı kartın basitleştirilmiş zarfı. Her bileşen gerçek konumunda kutu veya silindir olarak çizildi. M4 cıvata boşlukları ve **alüminyum L bara** dahil. Şase yerleşimi ve çakışma kontrolü için |
| `SEM-G4_outline.dxf` | Kart dış hattı, delikler ve bileşen courtyard'ları (2B, 1:1 mm) |

STL'nin orijini kartın sol alt köşesidir (güç kenarının karşısındaki kenar). X sağa, Y güç kenarına doğru, Z yukarı. Z=0 PCB'nin alt yüzüdür. Yeniden üretmek için: `python3 tools/gen_envelope.py kicad/sem-g4-driver.kicad_pcb mech/SEM-G4_envelope.stl`

## 2. Boyutlar

| Ölçü | Değer |
|---|---|
| Kart | **150 × 100 mm**, 1.6 mm FR-4, **2 katman** |
| Alüminyum L bara (MOSFET soğutucusu) | 20 × 20 × 3 mm L profil, ~95 mm boy (x 7–102). Dik kanat TO-220 tırnaklarına dayanır. Yatay kanat iki M3 ile karta vidalanır ve **üst kenardan ~11 mm dışarı taşar** |
| PCB üstünde en yüksek parça | **~33.5 mm**: 4× 470 µF / 100 V elektrolitik (Ø16 × 31.5 mm + 2 mm pay), y ≈ 44 mm sırasında (x 14–93) |
| Diğer yükseklikler | L bara 20 mm, TO-220 MOSFET'ler ~19.5 mm, tunik (KK) konnektörler dişi soket takılıyken ~15 mm, SWD header 9 mm (üstüne dişi jumper takılır), bobinler 8 / 4.5 mm, M4 cıvata başı + pabuç ~6 mm |
| PCB altında | THT bacakları (~1.5 mm) ve M4 somunları (~6 mm). Altta SMD parça yok |
| Montajlı kart zarfı | ~161 × 100 × ~41 mm (bara taşması dahil; 6 mm alt boşluk + 1.6 mm PCB + 33.5 mm) |
| Önerilen kutu (iç) | **168 × 106 × 45 mm** (rev 0.3'te 34 mm idi; 470 µF kondansatörler 11 mm daha uzun). Dış ölçü 2 mm duvarla ≈ **172 × 110 × 49 mm** |
| Fan | 40 × 40 × 10 mm, 12 V, L baranın dik kanadına üflüyecek şekilde kutuda veya baraya iki vidayla. Kablo J15'e (FAN, (101, 26.6)) |
| Bara NTC'si | M3 halka uçlu 10k NTC, bara vidalarından birinin altına (MOSFET'lere en yakın olanı). Kablo J6'ya (NTC, (101, 15)) |

## 3. Montaj delikleri ve konnektör konumları

Koordinatlar kartın **sol üst köşesinden** (güç kenarı üstte), X sağa, Y aşağı, mm.

| Öğe | Konum (X, Y) | Not |
|---|---|---|
| M3 montaj delikleri H1–H4 | (4, 4), (138, 4), (4, 96), (146, 96) | Ø3.2 mm. Kartı kutuya bağlar |
| M3 bara delikleri H5, H6 | (12, 4), (98, 4) | L baranın yatay kanadı buradan karta vidalanır |
| BAT+ / BAT− (M4 pabuç) | (8, 14) / (8, 27) | Sol üst köşe, 4 mm² kablo |
| PHASE A / B / C (M4 pabuç) | (28, 20) / (54, 20) / (80, 20) | MOSFET sırasının hemen altında, 4 mm² kablo. Kablolar baranın üstünden üst kenara çıkar |
| Sinyal konnektörleri (2.54 mm tunik, dikey) | X 146, Y 6–80 | Sağ kenar boyunca, yukarıdan aşağı: HALL/TEMP (6), GAZ/FREN (24), ESTOP (38.5), CAN ×2 (48, 57), UART (66), I2C (79.5). Kablolar yukarı çıkar |
| SWD (1×5, 2.54 mm, programlama) | (102, 96) | Alt kenarda. Kapak açılınca ST-Link jumper kabloları takılabilmeli |
| RESET butonu | (126.6, 87.7) | |
| LED'ler PWR / RUN / FAULT | (42.8, 97.5) / (85.8, 91.2) / (93.4, 91.2) | Kapakta pencere veya ışık borusu önerilir |

**Kablo payı:** Faz ve batarya kabloları üst kenardan çıkar. Pabuç, bara taşması ve kablo bükümü için üst kenarın önünde **en az 40 mm** boşluk bırakın. Faz kabloları hall/sinyal kablolarından ayrı güzergâhtan gitmeli.

## 4. Ağırlık tahmini

| Kalem | Tahmin |
|---|---|
| Çıplak PCB (FR-4 24 cm³, 2 katman 35 µm bakır, maske) | ~50 g |
| 6× IRFB4110 TO-220 | ~12 g |
| 4× 470 µF elektrolitik (Ø16 × 31.5) | ~40 g |
| Bobinler, entegreler, ~190 pasif, konnektörler, lehim (2 oz bakır dahil) | ~30 g |
| **Montajlı kart** | **~130 g (±15 g)** |
| 40 mm fan + halka NTC + kabloları | ~20 g |
| Alüminyum L bara (20×20×3, 95 mm) | ~28 g |
| 6× izolasyon pedi + burç, 8× M3 vida/somun | ~10 g |
| 5× M4 cıvata/somun/pul + 4× M3 dikme | ~25 g |
| 3D baskı kutu (PETG, 2 mm duvar) | ~130–160 g |
| **Toplam sürücü modülü (kablosuz)** | **~350–380 g** (yerleşim için **400 g** ayırın) |
| 4 mm² kablo | ~45 g/m (5 kablo; uzunluğa göre ekleyin) |

## 5. Isı

Hesaplanan toplam kayıp (bkz. [PLAN.md](PLAN.md) §3.2): nominal ~6 A'de **~3.5 W**, sürekli 20 A'de **~18 W** (tahmin; [REV031_ANALIZ.md](REV031_ANALIZ.md) §4). Kaybın büyük kısmı MOSFET'lerde (~12 W) ve L baraya aktarılır.
- 6 A'de L bara fansız yeterli. Kutu tamamen kapalı olmamalı: baranın üzerinde havalandırma yarıkları açın.
- Fansız güvenli sürekli akım tahmini ~11–12 A rms. Bunun üstü için fan gerekli: firmware bara > 45 °C veya ortalama akım > 12 A olunca fanı açar. Fan havası hem baraya hem kondansatör sırasına değmeli; kutuya bir giriş ve bir çıkış açıklığı koyun.
- Baranın dış yüzü ayrıca alüminyum şaseye termal pedle bağlanabilirse marj artar. İlk testlerde bara ve kondansatör sıcaklığı ölçülmeli.
- MOSFET tırnakları drain'e bağlıdır. Baraya **mutlaka silikon ped + plastik burçla izoleli** vidalanmalı. Bara şaseye bağlanacaksa bu kural daha da önemlidir.

## 6. Mekanik sohbet için hazır istem

Aşağıdaki metni `mech/` klasöründeki dosyalarla birlikte mekanik tasarım sohbetine verin:

```
Elektrikli aracımızın şasesine bir motor sürücü kartı yerleştireceğiz. Ekteki dosyalar:
- SEM-G4_board.step: PCB (150 x 100 x 1.6 mm), gerçek delikler.
- SEM-G4_envelope.stl: montajlı kartın basitleştirilmiş zarfı (bileşenler kutu/silindir,
  alüminyum L bara dahil). Orijin kartın sol alt köşesi, Z=0 PCB alt yüzü, mm.
- SEM-G4_outline.dxf: 2B dış hat ve delikler.

İstenen:
1. Kart için bir kutu tasarla: iç ölçü en az 168 x 106 x 45 mm, 2 mm duvar,
   PCB alttan 6 mm dikmelerle 4 adet M3 delikten tutulsun. Delik konumları (sol üst köşeden,
   X sağa, Y aşağı): (4,4), (138,4), (4,96), (146,96).
2. Kartın üst kenarında 20x20x3 mm alüminyum L bara var (x 7-102). Bara üst kenardan ~11 mm
   dışarı taşar ve 20 mm yüksektir. Altı MOSFET buna vidalı, ısının çoğu buradan atılır:
   baranın üzeri havalandırmalı olsun, mümkünse bara dış yüzü kutu dışına baksın.
3. Açıklıklar: üst kenarda 5 adet M4 kablo pabucu (4 mm² kablo) için kablo çıkışı:
   BAT+ (8,14), BAT- (8,27), PHASE A/B/C (28,20), (54,20), (80,20).
   Sağ kenarda (X 146, Y 6-80) dikey 2.54 mm tunik konnektörlerden kablolar yukarı çıkıyor:
   kapakta bu bölge için kablo geçişi. Alt kenarda (102,96) SWD programlama header'ı: kapak
   açılınca erişilebilsin.
4. LED'ler için ışık penceresi: (42.8,97.5), (85.8,91.2), (93.4,91.2).
5. Kutunun şasedeki yerini öner: batarya ile motor arasındaki kablo yolu kısa olsun,
   faz kabloları sinyal kablolarından ayrı gitsin, üst kenarın önünde 40 mm kablo payı kalsın.
6. Ağırlık bütçesi: montajlı kart ~130 g, bara + vidalar ~65 g, fan ~20 g, kutu hedefi ≤ 160 g.
   Toplam ≤ 400 g.
7. 40x40x10 mm 12 V fan için yer: baranın dik kanadına ve y≈44 mm'deki 4 adet Ø16 x 33 mm
   kondansatör sırasına hava üflesin; kutuda hava girişi ve çıkışı olsun.
Şasenin çizimini/STEP dosyasını da ekliyorum; kutuyu ve bağlantı braketini buna göre yerleştir.
```
