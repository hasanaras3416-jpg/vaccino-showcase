# SEM-G4 Mekanik Veriler (şase yerleşimi için)

Değerler `kicad/sem-g4-driver.kicad_pcb` dosyasından ölçüldü. Bileşen yükseklikleri ve ağırlıklar datasheet tipik değerlerinden yapılan **tahmindir**; ilk kart geldiğinde tartılıp ölçülmeli.

## 1. Dosyalar (`mech/` klasörü)

| Dosya | Kullanım |
|---|---|
| `SEM-G4_board.step` | Çıplak PCB, delikler dahil, gerçek ölçü (KiCad dışa aktarımı, bileşen modeli yok) |
| `SEM-G4_envelope.stl` | Basitleştirilmiş montajlı kart zarfı: her bileşen gerçek konumunda kutu/silindir, M4 cıvata boşlukları dahil. Şase yerleşimi ve çakışma kontrolü için |
| `SEM-G4_outline.dxf` | Kart dış hattı, delikler ve bileşen courtyard'ları (2B, 1:1 mm) |

STL'nin orijini kartın sol alt köşesidir (aşağıdaki çizimde "alt kenar" USB tarafı). X sağa, Y güç kenarına doğru, Z yukarı. Z=0 PCB'nin alt yüzüdür. Yeniden üretmek için: `python3 tools/gen_envelope.py kicad/sem-g4-driver.kicad_pcb mech/SEM-G4_envelope.stl`

## 2. Boyutlar

| Ölçü | Değer |
|---|---|
| Kart | **140 × 100 mm**, 1.6 mm FR-4, 4 katman |
| PCB üstünde en yüksek parça | **~25 mm**: 4× 220 µF / 100 V elektrolitik, Ø12.5 mm. Datasheet'ten kesin boy teyit edilmeli |
| Diğer yükseklikler | Bobin L1 6 mm, JST-PH konnektörler 6 mm, M4 cıvata başı + pabuç ~6 mm, MOSFET 1.1 mm |
| PCB altında | Bütün SMD parçalar üst yüzde. Altta yalnızca kesilmiş THT bacakları (~1.5 mm) ve M4 somunları (~6 mm) |
| Montajlı kart zarfı | 140 × 100 × ~33 mm (6 mm alt boşluk + 1.6 mm PCB + 25 mm) |
| Önerilen kutu (iç) | 146 × 106 × 36 mm. Dış ölçü 2 mm duvarla ≈ **150 × 110 × 40 mm** |

## 3. Montaj delikleri ve konnektör konumları

Koordinatlar kartın **sol üst köşesinden** (güç kenarı üstte, USB altta), X sağa, Y aşağı, mm.

| Öğe | Konum (X, Y) | Not |
|---|---|---|
| M3 montaj deliği H1 | (4, 36) | Ø3.2 mm, ped Ø7 mm |
| M3 montaj deliği H2 | (136, **34**) | H1 ile aynı hizada **değil** (2 mm fark) |
| M3 montaj deliği H3 | (4, 96) | |
| M3 montaj deliği H4 | (136, 96) | |
| BAT+ / BAT− (M4 pabuç) | (8, 13) / (8, 25) | Sol üst köşe, 4 mm² kablo |
| PHASE A / B / C (M4 pabuç) | (27.5, 9) / (63.5, 9) / (99.5, 9) | Üst kenar boyunca, 4 mm² kablo |
| Sinyal konnektörleri (JST-PH, dikey) | X 110–135, Y 46–92 | ESTOP, HALL, GAZ/FREN, CAN×2, UART, I2C. Kablolar yukarı çıkar |
| USB-C | (85.5, 95.8), alt kenarda | Kutuda bu kenarda ~13 × 7 mm açıklık bırakın |
| SWD (programlama) | (82.8, 77.4) | Kapak açılınca erişilebilir olmalı |
| LED'ler PWR / RUN / FAULT | (36, 72) / (97.2, 77) / (97.2, 79) | Kapakta pencere veya ışık borusu önerilir |

**Kablo payı:** Faz ve batarya kabloları üst kenardan çıkar. Pabuç ve kablo bükümü için üst kenarın önünde **en az 30 mm** boşluk bırakın. Faz kabloları ile hall/sinyal kabloları ayrı güzergâhtan gitmeli.

## 4. Ağırlık tahmini

| Kalem | Tahmin |
|---|---|
| Çıplak PCB (FR-4 22.4 cm³ + 4 katman bakır + maske) | ~55 g |
| 4× 220 µF elektrolitik | ~20 g |
| Bobinler, MOSFET'ler, entegreler, ~190 pasif, konnektörler, lehim | ~20 g |
| **Montajlı kart** | **~95 g (±15 g)** |
| 5× M4 cıvata/somun/pul + 4× M3 dikme | ~25 g |
| 3D baskı kutu (PETG, 2 mm duvar) | ~110–140 g |
| *alternatif:* 2 mm alüminyum taban plakası | ~90 g |
| **Toplam sürücü modülü (kablosuz)** | **~230–260 g** (yerleşim için **300 g** ayırın) |
| 4 mm² kablo | ~45 g/m (5 kablo; uzunluğa göre ekleyin) |

## 5. Isı

Nominal ~6 A faz akımında köprü + şönt + lojik kaybı **~1.5 W**. Soğutucu gerekmez. 20 A tepe akımda kısa süreli **6–8 W** çıkar; bunu kart bakırı karşılar. Kutu tamamen kapalı olmamalı: üst kapakta MOSFET sırasının üzerinde havalandırma yarıkları önerilir. Daha uzun süre yüksek yük beklenirse MOSFET bölgesinin altına termal ped ile alüminyum taban plakası eklenebilir.

## 6. Mekanik sohbet için hazır istem

Aşağıdaki metni `mech/` klasöründeki dosyalarla birlikte mekanik tasarım sohbetine verin:

```
Elektrikli aracımızın şasesine bir motor sürücü kartı yerleştireceğiz. Ekteki dosyalar:
- SEM-G4_board.step: çıplak PCB (140 x 100 x 1.6 mm), gerçek delikler.
- SEM-G4_envelope.stl: montajlı kartın basitleştirilmiş zarfı (bileşenler kutu/silindir).
  Orijin kartın sol alt köşesi, Z=0 PCB alt yüzü, mm.
- SEM-G4_outline.dxf: 2B dış hat ve delikler.

İstenen:
1. Kart için bir kutu tasarla: iç ölçü en az 146 x 106 x 36 mm, 2 mm duvar,
   PCB alttan 6 mm dikmelerle 4 adet M3 delikten tutulsun. Delik konumları (sol üst köşeden,
   X sağa, Y aşağı): (4,36), (136,34), (4,96), (136,96). H2 bilerek 2 mm yukarıda.
2. Açıklıklar: üst kenarda 5 adet M4 kablo pabucu (4 mm² kablo) için kablo çıkışı:
   BAT+ (8,13), BAT- (8,25), PHASE A/B/C (27.5,9), (63.5,9), (99.5,9).
   Alt kenarda USB-C için 13 x 7 mm açıklık, merkez X=85.5.
   Sağ tarafta (X 110-135, Y 46-92) dikey JST-PH konnektörlerden kablolar yukarı çıkıyor:
   kapakta bu bölge için kablo geçişi.
3. Üst kapakta MOSFET sırasının üzerinde (Y 0-30 bölgesi) havalandırma yarıkları ve
   LED'ler için ışık penceresi.
4. Kutunun şasedeki yerini öner: batarya ile motor arasındaki kablo yolu kısa olsun,
   faz kabloları sinyal kablolarından ayrı gitsin, üst kenarın önünde 30 mm kablo bükümü payı kalsın.
5. Ağırlık bütçesi: montajlı kart ~95 g, vida/dikmeler ~25 g, kutu hedefi ≤ 130 g (PETG veya
   ince alüminyum taban). Toplam ≤ 300 g.
Şasenin çizimini/STEP dosyasını da ekliyorum; kutuyu ve bağlantı braketini buna göre yerleştir.
```
