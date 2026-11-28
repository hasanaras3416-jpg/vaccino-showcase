/*
 * VACCİNO — uygulama arayüzünün tek veri kaynağı.
 * Kaynaklar: ekip kararları (27 Kasım 2026, mekanik devir kaydı bölüm 10–16), platform/data/project.json (R01),
 * Ø30 boru STEP çizimi (27 Kasım 2026) ve 2027 Official Rules Chapter I / Chapter IV (ADC).
 * Kurallar:
 *  - Hiçbir değer uydurulmaz. Bilinmeyen alan "Seçilmedi" ya da "model bilinmiyor" yazar.
 *  - Her sayı bir doğruluk rozeti taşır: `rozet` (aşağıdaki anahtarlar). Eski `dogrula: true` → "Doğrulanacak".
 *  - "Ekip beyanı" hem ekip kararlarını hem ekibin ölçüm/tartı bildirimlerini kapsar.
 *  - Kuraldan gelen sayılar "Doğrulanacak": 2027 Chapter I/IV esas; Chapter II yalnız 2026 referansı.
 *  - Bırakılan planlar yalnızca `eskiPlan` arşivinde ve "Eski plan" rozetiyle durur.
 */

import hardpoints from './hardpoints.json' with {type: 'json'};
import suspResults from './susp_results.json' with {type: 'json'};

/* Süspansiyon sayıları elle yazılmaz: konumlar hardpoints.json (mekanik ekip), hesaplar susp_results.json (susp_calc.py). */
const HP = hardpoints, HV = hardpoints.vehicle, AX = suspResults.axles, ST = suspResults.steering;
const trN = n => Math.round(n).toLocaleString('tr-TR');
const sgn = (n, k) => `${n > 0 ? '+' : n < 0 ? '−' : ''}${Math.abs(n).toFixed(k)}`;
const yz = p => [p[2], p[1]], mid = (a, b) => a.map((v, i) => (v + b[i]) / 2);
const armLen = (key, arm) => { const a = HP[key][arm], i = yz(mid(a.pivot_fore, a.pivot_aft)), o = yz(a.outer); return Math.round(Math.hypot(o[0] - i[0], o[1] - i[1])); };
const coilAngle = key => {   // coilover dikeyden açı (önden görünüş), susp_calc.py analyse ile aynı tanım
  const lo = HP[key].lower_arm, cv = HP[key].coilover, i = yz(mid(lo.pivot_fore, lo.pivot_aft)), o = yz(lo.outer), f = cv.lower.fraction, t = yz(cv.upper);
  const s = [i[0] + f * (o[0] - i[0]), i[1] + f * (o[1] - i[1])]; return Math.atan2(Math.abs(s[0] - t[0]), Math.abs(s[1] - t[1])) * 180 / Math.PI;
};
const both = fn => [fn('front'), fn('rear')];

export const rozetler = {beyan: 'Ekip beyanı', aday: 'Aday', tahmin: 'Tahmin', dogrula: 'Doğrulanacak', eski: 'Eski plan'};
/* Rozetli satır: metin + rozet. */
const r = (metin, rozet) => ({metin, rozet});

export const site = {
  ad: 'VACCİNO',
  tanim: 'Lise öğrencilerinin geliştirdiği otonom elektrikli yarış aracı',
  okul: 'OİB Lisesi',
  sehir: 'Bursa',
  sezon: '2026/27',
  durum: {etiket: 'Tasarım ve prototip aşaması', not: 'Yarış başvuruları ve teknik uygunluk henüz doğrulanmadı.'},
  meta: {
    baslik: 'VACCİNO — Otonom elektrikli yarış aracı',
    aciklama: 'OİB Lisesi öğrencilerinin geliştirdiği otonom elektrikli yarış aracı VACCİNO: 3B araç, sistemler, yarışlar ve destek.'
  }
};

/* Genel ekranındaki 4 büyük sayı. */
export const stats = [
  {deger: 'Mart 2026', etiket: 'Kuruluş', kaynak: 'Takım kaydı', rozet: 'beyan'},
  {deger: '2.830 × 1.230', birim: 'mm', etiket: 'Şasi çizimi (Ø30 boru)', kaynak: 'Tekerlek ve kabuk hariç', rozet: 'aday'},
  {deger: '48 V · 864', birim: 'Wh', etiket: 'Akü adayı', kaynak: '15S3P LiFePO₄', rozet: 'aday'},
  {deger: '60 V · 1.000', birim: 'Wh', etiket: 'Shell üst sınırı', kaynak: '2027 Chapter I', rozet: 'dogrula'}
];

/* Araç ekranı parça listesi. `id` 3B sahnedeki parça kimliğiyle aynıdır. */
export const parts = [
  {id: 'frame', ad: 'Şasi', grup: 'Mekanik', durum: 'Ø30 boru çizimi', rozet: 'aday',
    gorev: 'Tüm parçaları bir arada tutan alüminyum boru iskelet (space frame).',
    olcu: [r('2.830 × 1.230 × 980 mm (boy × genişlik × yükseklik; tekerlek ve kabuk hariç)', 'aday'), r('Ø30 × 2 mm alüminyum 6061-T6 boru', 'beyan'), r('İskelet ≈ 17 kg (plaka ve kaynak hariç)', 'tahmin'), r(`Dingil ${trN(HV.wheelbase)} adayında tekerler şasi içinde; toplam boy ≈ şasi boyu 2.830 mm`, 'aday')],
    ayrinti: ['Ön ve arka çift salıncak. Koltuk ve direksiyon kutusunun mil çıkışı araç ortasında.', 'İmalatçı Şahinler Metal; imalat tarihi belli değil.', 'Bağlantı noktaları kilitlenmeden imalata verilmeyecek.', 'Çizimde olmayan tekerlek, süspansiyon, tahrik, koltuk, direksiyon ve kabuk 3B’de temsilidir.', r('Ön cam direkleri şasi gövdesinden ayrı çizilmiş; kaynakla bağlanıp bağlanmayacağı ve yük taşıyıp taşımadığı doğrulanacak.', 'beyan')]},
  {id: 'suspension', ad: 'Süspansiyon', grup: 'Mekanik', durum: 'Çift salıncak · ön ve arka', rozet: 'beyan',
    gorev: 'Tekerlekleri şasiye bağlar, yol hareketini karşılar.',
    olcu: [r('Göbek rulmanı adayı DAC35680037 (35 × 68 × 37 mm)', 'aday')],
    ayrinti: ['Bağlantı noktaları, kinematik ve taşıma kapasitesi açık.', 'Tahrikli arka tekerlekte kanallı göbek veya aks ucu gerekir.']},
  {id: 'steering', ad: 'Direksiyon', grup: 'Mekanik', durum: 'Kremayer · merkez girişli', rozet: 'beyan',
    gorev: 'Tekerlekleri yönlendirir; elle ve otonom kullanılacak.',
    olcu: [r('Step motor NEMA 43 olarak anılıyor (eski raporda NEMA 34)', 'dogrula')],
    ayrinti: ['Direksiyon mili araç ortasında.', 'Elle ve otonom kullanım için step motorlu dişli kutusu yapılacak.', 'Direksiyon kutusu: Seçilmedi.', 'Açı geri bildirimi için AS5048A adayı.']},
  {id: 'brake', ad: 'Fren', grup: 'Mekanik', durum: 'Dört disk · çift hidrolik devre', rozet: 'beyan',
    gorev: 'Aracı yavaşlatır ve durdurur.',
    olcu: ['Disk çapı ve kaliper: Seçilmedi', 'Ticari parça kullanılacak'],
    ayrinti: [r('Madde 51: dört diskli hidrolik, çift devre, disk en az 3 mm', 'dogrula'), 'Motor birimindeki mekanik kaliper sökülecek, kullanılmayacak.', '3B görseldeki disk ve kaliperler temsilidir.']},
  {id: 'motor', ad: 'Motor ve aktarma', grup: 'Mekanik', durum: 'Orta motor · yarım diferansiyel', rozet: 'beyan',
    gorev: 'Tek orta motor, yarım diferansiyel ve mafsallı akslarla arka tekerleklere güç gönderir.',
    olcu: [r('Etiket: 48 V · 1000 W · 450 dev/dk · 20 A', 'dogrula'), r('3 fazlı, hall sensörlü', 'beyan')],
    ayrinti: ['Marka ve model: Seçilmedi / model bilinmiyor; numune test edilecek.', r('450 dev/dk etiket değeri; motor milinde mi çıkışta mı olduğu doğrulanacak. 48 V × 20 A = 960 W, etiketteki 1000 W’tan düşük.', 'dogrula'), 'Dişli oranı, aks mili ve flanş henüz bilinmiyor.', 'Zincir ve hub motor planı bırakıldı (bkz. eski plan arşivi).', '3B görseldeki motor ve dişli kutusu temsilidir.']},
  {id: 'clutch', ad: 'Ayırıcı', grup: 'Mekanik', durum: 'İsteğe bağlı konsept', rozet: 'dogrula',
    gorev: 'Motor ile tekerlek arasındaki bağı açmayı amaçlar.',
    olcu: [],
    ayrinti: ['Yeni tahrik biriminde kullanılıp kullanılmayacağı açık.', 'Kavrama tipi, aktüatör ve konum geri bildirimi seçilmedi.']},
  {id: 'diff', ad: 'Diferansiyel ve akslar', grup: 'Mekanik', durum: 'Yarım diferansiyel · mafsallı aks', rozet: 'beyan',
    gorev: 'Gücü iki arka tekerleğe dağıtır.',
    olcu: [],
    ayrinti: ['Diferansiyel dişlilerine uyan aks mili aranıyor.', 'Aks boyu ve mafsal açıları doğrulanmadı.']},
  {id: 'seat', ad: 'Sürücü koltuğu', grup: 'Mekanik', durum: 'Araç ortasında', rozet: 'beyan',
    gorev: 'Sürücünün oturma alanı.',
    olcu: [],
    ayrinti: ['Koltuk araç ortasında; direksiyon mili de ortada.', 'Koltuk modeli ve konumu açık soru.', 'Kemer bağlantısı ve pedal erişimi belirlenecek.']},
  {id: 'battery', ad: 'Batarya', grup: 'Elektrik', durum: 'Aday', rozet: 'aday',
    gorev: 'Motoru ve elektroniği besleyen enerji paketi.',
    olcu: [r('15S3P LiFePO₄ · 48 V · 18 Ah · 864 Wh', 'aday'), r('Tam dolu 54,75 V (3,65 V/hücre)', 'aday'), r('Şimdilik 9×5 kutu ≈ 316 × 220 × 90 mm', 'tahmin')],
    ayrinti: [r('Dingil 2000 adayında kutu diferansiyelin arkasında, x ≈ 2.600–2.820 mm. Önceki konumdaki arka halka çakışması (x = 2150) bu yerleşimde yok.', 'aday'), 'Hücre adayı IFR32700 3,2 V 6 Ah.', 'Kutu seçimi değişebilir; sürücü bölmesinin arkasında kalmalı.', 'Hücre, BMS, şarj cihazı ve güvenlik tasarımı seçilmedi.', r('Shell sınırı: 60 V ve 1.000 Wh', 'dogrula')]},
  {id: 'drive', ad: 'Motor sürücüsü', grup: 'Elektrik', durum: 'Seçilmedi', rozet: 'dogrula',
    gorev: 'Motora ne zaman, ne kadar güç gideceğini yönetir.',
    olcu: ['Yeni araç için sürücü seçilmedi'],
    ayrinti: [r('Mileage’da ticari sürücü kabul edilmez; amaca özel sürücü gerekir (Madde 66a).', 'dogrula'), r('ADC’de bu şart yok (Madde 402b).', 'dogrula'), 'PC-2’nin Curtis 1232SE sürücüsü arızalı; yeni araç için aday değil.']},
  {id: 'pc', ad: 'Araç bilgisayarı', grup: 'Elektrik', durum: 'Tercih adayı', dogrula: true,
    gorev: 'Kamera verisini işler, sürüş kararını hazırlar.',
    olcu: ['Seeed reComputer Super J401', 'Jetson Orin NX 16 GB'],
    ayrinti: ['3B konumu temsili (koltuk yanı); kesin yer belirlenmedi.', 'JetPack, ZED SDK ve ROS 2 sürümleri birlikte doğrulanacak.', 'Takıma ait yarış bilgisayarı kesinleşmedi.']},
  {id: 'camera', ad: 'Kamera ve sensörler', grup: 'Elektrik', durum: 'Tedarik önceliği', dogrula: true,
    gorev: 'Aracın önünü ve çevresini görmesini sağlar.',
    olcu: ['Stereolabs ZED 2i · 2,1 mm polarizeli', 'SKU ZED-221120'],
    ayrinti: ['Önde orta hatta, rijit ve açısı ayarlanabilir montaj.', '3B LiDAR adayları: Livox Mid-360S ve Hesai JT128.']},
  {id: 'hmi', ad: 'Nextion ekranı', grup: 'Elektrik', durum: 'Ekran adayı', dogrula: true,
    gorev: 'Sürücüye aracın durumunu gösterir.',
    olcu: ['Nextion NX4827T043 adayı'],
    ayrinti: ['Bağlantılar ve konum görüşle birlikte kontrol edilecek.']},
  {id: 'power', ad: 'Besleme ve koruma', grup: 'Elektrik', durum: 'Örnek adaylar', dogrula: true,
    gorev: 'Yardımcı sistemleri besler, devreyi korur.',
    olcu: ['Mean Well RSD-100C-12 (12 V DC-DC)', 'TE EV200A1ANA kontaktör', 'Eaton JJN Class T sigorta'],
    ayrinti: ['Değerler akım ve kalkış ölçümüyle seçilecek.', 'Güvenli duruş zinciri ayrı teknik tasarım gerektirir.']},
  {id: 'software', ad: 'Otonom yazılım', grup: 'Yazılım', durum: 'Geliştirme mimarisi', dogrula: true,
    gorev: 'Görüntüyü anlar, yolu belirler, komut üretir.',
    olcu: ['CARLA 0.9.15 · Town10HD_Opt'],
    ayrinti: ['Önce simülasyonda, sonra kontrollü araç testinde doğrulanacak.']}
];

/* Sistemler ekranı. Her sekme kısa kartlardan oluşur; `ayrinti` çekmecede açılır. */
export const systems = {
  mekanik: {
    ad: 'Mekanik', ozet: 'Şasi, süspansiyon, direksiyon, fren ve aktarma.',
    derin: {etiket: 'Mekanik 3B sergisi', href: '#/mechanical'},
    kartlar: [
      {baslik: 'Şasi', deger: '2.830 × 1.230 mm', not: 'Ø30 × 2 mm alüminyum boru', rozet: 'aday',
        ayrinti: ['STEP çizimi; yükseklik 980 mm, tekerlek ve kabuk hariç.', r('Boru Ø30 × 2 mm, alüminyum 6061-T6.', 'beyan'), r('İskelet ≈ 17 kg; plaka, kaynak ve bağlantılar hariç.', 'tahmin'), r(`Dingil ${trN(HV.wheelbase)} adayında tekerler şasi içinde; toplam boy ≈ şasi boyu 2.830 mm.`, 'aday'), 'İmalatçı Şahinler Metal; tarih belli değil.', 'Bağlantı noktaları kilitlenmeden imalata verilmeyecek.', 'Kaynak bölgesi dayanımı ve yuvarlanma koruması ayrıca doğrulanacak.', 'Çizimde olmayan parçalar 3B’de temsilidir.'], href: '#/mechanical/chassis'},
      {baslik: 'Tahrik', deger: 'Orta motor', not: 'Yarım diferansiyel · mafsallı aks', rozet: 'beyan',
        ayrinti: ['Zincir ve hub motor bırakıldı (Eski plan).', r('Motor etiketi 48 V · 1000 W · 450 dev/dk; anlamı doğrulanacak.', 'dogrula'), 'Marka ve model: Seçilmedi / model bilinmiyor; numune test edilecek.', r('450 dev/dk etiket değeri; motor milinde mi çıkışta mı olduğu doğrulanacak.', 'dogrula'), r('48 V × 20 A = 960 W; etiketteki 1000 W ile uyuşmuyor. Etiket yaklaşık kabul edilir.', 'dogrula'), 'Dişli oranı, aks mili ve flanş henüz bilinmiyor.', 'Birimin üstündeki disk fren sökülecek.', r('Seyir hedefi 30–35 km/sa; Mileage’ı bitirmek için gereken ortalama ≥ 25 km/sa (2026 Chapter II referansı).', 'tahmin'), r('Basit tur modeliyle gereken seyir hızı ≈ 27,4 km/sa.', 'tahmin')], href: '#/mechanical/transmission'},
      {baslik: 'Süspansiyon ve direksiyon', deger: 'Çift salıncak', not: 'Ön ve arka · merkez girişli kremayer', rozet: 'beyan',
        ayrinti: ['Bağlantı noktaları ve kinematik açık; STEP çiziminde bağlantı tablası yok.', r(`Alt kol: ön ${armLen('front', 'lower_arm')} mm, arka ${armLen('rear', 'lower_arm')} mm; coilover ön ≈${Math.round(AX.front.coilover_len_mm)} mm / arka ≈${Math.round(AX.rear.coilover_len_mm)} mm; MR ${AX.front.MR} / ${AX.rear.MR}; strok ≥${HP.front.coilover.stroke_min} mm (dingil ${trN(HV.wheelbase)} adayı, CAD’de doğrulanmadı).`, 'aday'),
          r(`Yay Ks ön ${AX.front.Ks_N_per_mm} N/mm (${AX.front.Ks_lb_per_in} lb/in), arka ${AX.rear.Ks_N_per_mm} N/mm (${AX.rear.Ks_lb_per_in} lb/in); damper c düşük/yüksek ön ${AX.front.c_low_Ns_per_m} / ${AX.front.c_high_Ns_per_m}, arka ${AX.rear.c_low_Ns_per_m} / ${AX.rear.c_high_Ns_per_m} Ns/m.`, 'aday'),
          r(`Roll center ${AX.front.roll_center_mm.toFixed(1)} / ${AX.rear.roll_center_mm.toFixed(1)} mm; kamber kazancı ${sgn(AX.front.camber_gain_deg_per_25, 2)}° / ${sgn(AX.rear.camber_gain_deg_per_25, 2)}° (+25 mm); gereken strok ≈${AX.front.shock_travel_needed_mm} / ≈${AX.rear.shock_travel_needed_mm} mm.`, 'aday'),
          r(`Direksiyon açısı: dış ${ST.outer_deg}°, iç ${ST.inner_deg}°, stoper ${ST.stop_inner_deg}° (Ackermann doğrulanmadı).`, 'aday'),
          r(`Ön ağırlık payı ${HV.front_weight_share} (varsayım); yay ve damper buna bağlı.`, 'dogrula'),
          r('Rot kolu z değerleri hardpoints.json’da yok; rot kolu çizilmedi.', 'dogrula'), r('Göbek rulmanı adayı DAC35680037.', 'aday'), 'Direksiyon: kremayer, mil çıkışı araç ortasında; direksiyon kutusu seçilmedi.', r('Step motor NEMA 43 olarak anılıyor; etiket teyidi bekliyor.', 'dogrula'), 'Elle ve otonom kullanım için dişli kutusu yapılacak.', r('Tekerlek 16 inç; jant ve lastik alınmadı.', 'beyan'), r('Kural: 14–18 inç jant, lastik en az 80 mm.', 'dogrula'), r('Lastik dış çapı ≈ 500 mm varsayımı.', 'tahmin')], href: '#/mechanical/suspension'},
      {baslik: 'Fren', deger: '4 disk · çift devre', not: 'Hidrolik · disk ve kaliper seçilmedi', rozet: 'beyan',
        ayrinti: [r('Madde 51: tek pedal, çift devre, disk en az 3 mm.', 'dogrula'), 'Ticari parça; disk çapı ve kaliper: Seçilmedi.'], href: '#/mechanical/braking'}
    ]
  },
  elektrik: {
    ad: 'Elektrik', ozet: 'Batarya, sürücü, kontrol ve besleme.',
    derin: {etiket: 'Elektrik 3B sergisi', href: '#/electrical'},
    kartlar: [
      {baslik: 'Akü adayı', deger: '48 V · 864 Wh', not: '15S3P LiFePO₄ · şimdilik 9×5 kutu', rozet: 'aday',
        ayrinti: [r('Kutu ≈ 316 × 220 × 90 mm.', 'tahmin'), r('Tam dolu 54,75 V.', 'aday'), r('Shell sınırı: 60 V ve 1.000 Wh.', 'dogrula'), 'Hücre, BMS ve şarj cihazı seçilmedi.'], href: '#/electrical/battery'},
      {baslik: 'Motor sürücüsü', deger: 'Seçilmedi', not: 'Mileage’da amaca özel sürücü şart', rozet: 'dogrula',
        ayrinti: [r('Madde 66a: Mileage’da ticari sürücü kabul edilmez.', 'dogrula'), r('ADC’de bu şart yok (Madde 402b).', 'dogrula'), 'Tartılan 0,9 kg’lık birimin modeli bilinmiyor.'], href: '#/electrical/control'},
      {baslik: 'Araç kontrolü', deger: 'NUCLEO-G474RE', not: 'TCAN1042HGV ile tezgâh adayı', rozet: 'aday',
        ayrinti: ['Mevcut ESP32 erken prototipte kullanılabilir.', 'CAN altyapısı henüz doğrulanmadı.']},
      {baslik: 'Besleme ve koruma', deger: '12 V DC-DC', not: 'Mean Well RSD-100C-12 adayı', rozet: 'aday',
        ayrinti: ['TE EV200A1ANA kontaktör ve Eaton JJN Class T sigorta örnek adaylar.', 'Ön şarj ve koruma ölçümle seçilecek.'], href: '#/electrical/auxiliary'}
    ],
    /* Önceki sezon aracı: yeni araçla aynı ızgarada gösterilmez; Sistemler › Elektrik altında kapalı bölüm. */
    oncekiSezon: {baslik: 'Önceki sezon (PC-2)', not: 'Yeni araçta kullanılmıyor. Envanterde: E01, T06.', kartlar: [
      {baslik: 'PC-2 test platformu', deger: '48 V · 4 kW', not: 'Önceki sezon aracı · 3300 dev/dk', rozet: 'beyan',
        ayrinti: ['Curtis 1232SE sürücü, kısa devreden sonra çalışmadı; yeni araç için aday değil.', 'MOSFET arızası bir tahmin; ölçüm kaydı bekleniyor.', 'Uzaktan kumandalı sürüş yeniden test edilmeli.']},
      {baslik: 'Eski batarya', deger: '48 V · 100 Ah', not: 'LiFePO₄ · JK BMS · ~50–52 kg', rozet: 'beyan',
        ayrinti: ['Yaklaşık 4,8 kWh; incelenen yarış sınırının üzerinde.', 'Yalnızca tezgâh ve platform envanteri.']}
    ]}
  },
  yazilim: {
    ad: 'Yazılım', ozet: 'Simülasyon, algılama ve araç kontrolü.',
    derin: {etiket: 'Yazılım sergisi', href: '#/autonomy'},
    kartlar: [
      {baslik: 'CARLA simülasyonu', deger: '0.9.15', not: 'RGB ve semantic kamera', rozet: 'beyan',
        ayrinti: ['Harita: Town10HD_Opt.', 'OpenCV Canny/Hough ile şerit çizgisi tespiti çalıştı.', 'PID direksiyon fazla hassastı.'], href: '#/autonomy/simulation'},
      {baslik: 'Segmentasyon denemesi', deger: 'mIoU 0,7135', not: 'Yol IoU 0,8594 · çizgi 0,3147', dogrula: true,
        ayrinti: ['Değerler eğitim kaydından doğrulanacak.', 'Pist veya fiziksel araç başarısı değildir.'], href: '#/autonomy/vision'},
      {baslik: 'Geçen sezon çalışmaları', deger: 'Gazebo · CARLA', not: 'Park, şerit takibi, tabela', dogrula: true,
        ayrinti: ['SegNet ve CLRNet denendi; YOLO incelendi.', 'ESP32 kontrol altyapısı ve RViz görselleştirme çalışıldı.', 'Komutlar, sürümler ve test kayıtları teyit bekliyor.']},
      {baslik: 'Araçta veri akışı', deger: 'Kamera → CAN', not: 'Algılama, planlama, komut · plan',
        ayrinti: ['Kamera/LiDAR → araç bilgisayarı → CAN → kontrol MCU’su.', 'Direksiyon, çekiş ve fren; hız/açı geri bildirimi.', 'Güvenlik ve acil kesme ayrıca tasarlanacak.']}
    ],
    hat: ['CARLA bağlantısı', 'RGB kamera ve OpenCV', 'Şerit / hedef noktası', 'PID direksiyon', 'Hız ve fren', 'Dur çizgisi', 'Engel', 'Shell pist senaryosu', 'ROS 2 / gerçek araç']
  },
  surucu: {
    ad: 'Sürücü', ozet: 'Referans sürücü 174 cm ve teçhizat (görsel kontrol).',
    derin: {etiket: 'Sürücü Stüdyosu', href: '#/driver'},
    kartlar: [
      {baslik: 'Referans sürücü', deger: '174 cm', not: 'Yatık oturuş ≈ 40° (Tahmin)', rozet: 'tahmin', ayrinti: ['Kalça x ≈ 1.450, y ≈ 150 mm (Varsayım).', 'Ayak merkezi x ≈ 630, z ± 100 mm (Varsayım); pedal yeri değişirse değişir.', 'Oturuş açısı ve göz noktası şasi ve koltuk seçilince doğrulanacak.']},
      {baslik: 'Teçhizat', deger: 'Seçilmedi', not: 'Kask, tulum, eldiven, ayakkabı (3B temsili)', rozet: 'dogrula', ayrinti: ['Kask: kapalı yüzlü yarış kaskı; ürün ve güvenlik standardı kural kitabından belirlenecek.', 'Tulum: tek parça; yalnız VACCİNO “V” işareti, sponsor logosu yok.', 'Eldiven ve kapalı sürüş ayakkabısı: ürün seçimi doğrulanmadı.']},
      {baslik: 'Emniyet kemeri', deger: '5 noktalı', not: 'Madde 29 · bağlantı ≥ 200 N', rozet: 'dogrula', ayrinti: ['Ürün seçilmedi. Bağlantı noktaları şasi ana yapısına.']}
    ],
    not: 'Temel model MakeHuman (CC0). Ayrıntı: docs/ASSETS.md.'
  },
  nextion: {
    ad: 'Nextion', ozet: 'Kokpit ekranı arayüz taslağı.',
    kartlar: [
      {baslik: 'Ekran adayı', deger: 'NX4827T043', not: 'Nextion kokpit ekranı', rozet: 'aday', ayrinti: ['Panel çözünürlüğü ve seri komutlar ayrıca belirlenecek.']},
      {baslik: 'Sürüş ekranı', deger: 'Hız · mod', not: 'Örnek değerler', dogrula: false, ayrinti: ['Tarayıcıda çalışan prototip; donanıma bağlı değil.']},
      {baslik: 'Enerji ekranı', deger: 'Gerilim · akım', not: 'Örnek değerler', dogrula: false, ayrinti: ['Gerçek telemetri bağlı değil.']},
      {baslik: 'Sistem ekranı', deger: 'Durum', not: 'Örnek değerler', dogrula: false, ayrinti: ['Güvenlik göstergeleri ayrıca tasarlanacak.']}
    ]
  }
};

/* Planlanan testler (project.json · tests). Sonuç verisi yok. */
export const tests = [
  {sistem: 'mekanik', baslik: 'Tam süspansiyon hareketi', durum: 'Planlandı', yontem: 'Aks boy değişimi, mafsal açısı ve kaliper boşluğu ölçülecek.'},
  {sistem: 'mekanik', baslik: 'Motor + diferansiyel karakterizasyonu', durum: 'Planlandı', yontem: 'Boşta çıkış devri, toplam oran ve tork sabiti ölçülecek.'},
  {sistem: 'elektrik', baslik: 'Akım sınırlı tezgâh', durum: 'Planlandı', yontem: 'Faz akımı, bara gerilimi, PWM kesme ve sıcaklık kaydı.'},
  {sistem: 'yazilim', baslik: 'Algılama ve tam duruş', durum: 'Planlandı', yontem: 'Şerit takibi, çizgiden önce duruş, koyu engel mesafesi.'}
];

/* Yarışlar. Logo kullanılmaz; yalnızca metin. */
export const races = [
  {
    id: 'shell', ad: 'Shell Eco-marathon', alt: 'Polonya 2027 · Urban Concept / Battery Electric',
    genel: [
      {baslik: 'Kategori', deger: 'Urban Concept', not: 'Battery Electric', rozet: 'beyan'},
      {baslik: 'Tarih ve yer', deger: '8–12 Haziran 2027', not: 'Polonya', rozet: 'dogrula',
        ayrinti: ['Önceki kontrolde görünen resmî tarih; resmî takvimden yeniden kontrol edilecek.']},
      {baslik: 'Durum', deger: 'Takım oluşturuldu', not: 'Teknik paket gönderilmedi', rozet: 'dogrula',
        ayrinti: ['Portalda takım oluşturuldu (ekip beyanı).', 'Teknik paket gönderilmedi; gönderim ve kabul teyit edilmedi.']},
      {baslik: 'Hedefimiz', deger: 'ADC öncelikli', not: 'Mileage kuralları da gözetiliyor', rozet: 'beyan',
        ayrinti: [r('Autonomous Driving Competition: araç pistte kendi gider, dur çizgisinde durur, engelden kaçar. Güvenlik sürücüsü araçta oturur (Madde 405).', 'dogrula'), r('Mileage Challenge: sürücü kullanır; geçerli sürüş km/kWh ile değerlendirilir. Amaca özel motor sürücüsü ve bagaj alanı gerekir.', 'dogrula')]}
    ],
    basvuru: ['Team Manager ve Faculty Advisor profilleri', 'Ön / arka 3/4 açı araç görselleri', 'Bir dakikadan kısa video', 'Enerji ve çekiş blok şemaları', 'En fazla üç sayfa otonom teknoloji PDF’i', 'Belgeleme ve motivasyon metni'],
    kurallar: [
      {baslik: 'Azami gerilim', deger: '60 V', not: 'Araç üzerinde, tasarım gereği'},
      {baslik: 'Lityum batarya', deger: '1.000 Wh', not: 'Azami enerji'},
      {baslik: 'Toplam genişlik', deger: '1.200–1.300 mm', not: 'Aynalar hariç, Urban Concept'},
      {baslik: 'Araç kütlesi', deger: '225 kg', not: 'Sürücü hariç üst sınır'},
      {baslik: 'Jant çapı', deger: '14–18 inç', not: 'Gerçek jant çapı'},
      {baslik: 'Lastik genişliği', deger: '≥ 80 mm', not: 'Takılı lastikte'},
      {baslik: 'Fren · Madde 51', deger: '4 disk · çift devre', not: 'Hidrolik, ticari parça, disk ≥ 3 mm'},
      {baslik: 'Sürücü ağırlığı · Madde 20', deger: '≥ 70 kg', not: 'Tam teçhizatla; hafif sürücüde balast'},
      {baslik: 'Kask çevresi · Madde 26', deger: '≥ 50 mm', not: 'Yuvarlanma koruması ile kask arası'},
      {baslik: 'Motor sürücüsü · Madde 66a', deger: 'Amaca özel', not: 'Mileage için; ADC’de 402b kaldırır'},
      {baslik: 'İki yarış · Madde 403', deger: '2 başvuru', not: '2027’de aynı araçla; ayrı teknik kontrol'},
      {baslik: 'ADC sürücüsü · Madde 405', deger: 'Araçta', not: 'Güvenlik sürücüsü her zaman araçta'}
    ],
    kuralNotu: '2027 Official Rules Chapter I ve Chapter IV (ADC) esas alındı. Chapter II yalnız 2026 referansı; 2027 Chapter II yayımlanınca yeniden kontrol edilecek.',
    acikKontrol: ['Turuncu durum lambası', 'Organizatör durum rölesi', 'Bağımsız güvenlik işlevleri'],
    takvim: [
      {tarih: '13 Kasım 2026', baslik: 'Sezon planı başlangıcı', tur: 'İç plan', dogrula: true},
      {tarih: 'Ocak 2027 ortası', baslik: 'Araç tekerlekleri üzerinde', tur: 'İç hedef', dogrula: true},
      {tarih: '22 Şubat 2027', baslik: 'İç başvuru hazırlığı', tur: 'İç öneri', dogrula: true},
      {tarih: '1 Mart 2027', baslik: 'Teknik başvuru kapanışı', tur: 'Resmî takvim', dogrula: true},
      {tarih: '8 Mart – 10 Mayıs 2027', baslik: 'Lojistik dönemi', tur: 'Resmî takvim', dogrula: true},
      {tarih: '15 Nisan 2027', baslik: 'Araç ve test hedefi', tur: 'İç hedef', dogrula: true},
      {tarih: '8–12 Haziran 2027', baslik: 'Yarış', tur: 'Resmî takvim', dogrula: true}
    ],
    baglantilar: [
      {etiket: 'Resmî kurallar', href: 'https://www.shellecomarathon.com/about/global-rules.html'},
      {etiket: 'Katılımcı merkezi', href: 'https://www.shellecomarathon.com/about/participant-hub.html'}
    ]
  },
  {
    id: 'teknofest', ad: 'TEKNOFEST Robotaksi', alt: 'Özgün Araç kategorisi',
    genel: [
      {baslik: 'Kategori', deger: 'Özgün Araç', not: 'Robotaksi · ilk sezon hedefi'},
      {baslik: 'Tarih ve yer', deger: 'Açıklanmadı', not: 'Şartname kontrol edilecek',
        ayrinti: ['2027 şartnamesi ve takvimi resmî sayfadan kontrol edilecek; tarih yazılmadı.']},
      {baslik: 'Durum', deger: 'KTR geçildi', not: 'İlk sezon · ekip beyanı', rozet: 'dogrula',
        ayrinti: ['Elenme aşaması: test ve simülasyon videosu; resmî aşama adı kontrol edilecek.']},
      {baslik: 'Hedefimiz', deger: '2027 başvurusu', not: 'Başvuru durumu bilinmiyor', rozet: 'dogrula'}
    ],
    basvuru: [],
    kurallar: [
      {baslik: '2027 şartnamesi', deger: 'Kontrol edilecek', not: 'Robotaksi 2026 belgeleri geçmiş referans'}
    ],
    kuralNotu: 'KTR’de geçen ZED 2 ve VLP-16 adları takılı donanım kanıtı sayılmaz.',
    acikKontrol: [],
    takvim: [],
    baglantilar: [
      {etiket: 'Resmî yarışma sayfası', href: 'https://www.teknofest.org/tr/yarismalar/robotaksi-binek-otonom-arac-yarismasi/'}
    ]
  }
];

/* Envanter: sensör envanteri R01 + ATLAS donanım listesi. Fiyatlar teklif değildir. */
export const inventoryCategories = ['Sensör', 'Hesaplama', 'Tahrik', 'Kontrol', 'Enerji', 'Mekanik', 'Atölye'];
export const inventoryStatuses = ['Elde', 'Tedarik önceliği', 'Aday', 'Karara bağlı', 'Arızalı', 'Model bilinmiyor', 'Eski plan'];
export const inventory = [
  {id: 'S01', ad: 'Ön stereo kamera', model: 'ZED 2i · 2,1 mm polarizeli (ZED-221120)', kategori: 'Sensör', durum: 'Tedarik önceliği', adet: '1', ekip: 'Yazılım + donanım',
    not: 'USB 3; RGB ve derinlik, 30 Hz başlangıç hedefi.', fiyat: '12 Kasım aramasında ~92,6–145,5 bin TL (liste fiyatı, teklif değil)', kaynak: 'Sensör envanteri R01'},
  {id: 'S02', ad: 'IMU', model: 'ZED 2i dahili IMU', kategori: 'Sensör', durum: 'Aday', adet: 'S01 içinde', ekip: 'Yazılım', not: 'İvme ve açısal hız; dururken sapma doğrulanacak.', kaynak: 'Sensör envanteri R01'},
  {id: 'S03', ad: 'Direksiyon açısı', model: 'Infineon AS5048A', kategori: 'Sensör', durum: 'Aday', adet: '1', ekip: 'Elektrik + mekanik', not: 'SPI → MCU → CAN, 50 Hz hedef.', kaynak: 'Sensör envanteri R01'},
  {id: 'S04', ad: 'Arka teker hızları', model: 'Honeywell 1GT101DC + dişli hedef', kategori: 'Sensör', durum: 'Aday', adet: '2', ekip: 'Elektrik + mekanik', not: 'Darbe → MCU timer → CAN, 50 Hz hedef.', kaynak: 'Sensör envanteri R01'},
  {id: 'S05', ad: 'Fren hareketi ve pedal', model: 'Aktüatör konumu + pedal anahtarı', kategori: 'Sensör', durum: 'Model bilinmiyor', adet: '1 + 1', ekip: 'Elektrik + mekanik', not: 'Komut ve gerçek hareket karşılaştırılacak.', kaynak: 'Sensör envanteri R01'},
  {id: 'S06', ad: 'Motor rotor konumu', model: 'Hall sensörleri veya enkoder', kategori: 'Sensör', durum: 'Karara bağlı', adet: '1 set', ekip: 'Elektrik', not: 'Motorla birlikte seçilecek.', kaynak: 'Sensör envanteri R01'},
  {id: 'S07', ad: 'Güç katı ölçümleri', model: 'Faz şöntleri + Vbus + sıcaklık', kategori: 'Sensör', durum: 'Karara bağlı', adet: '1 set', ekip: 'Elektrik', not: 'Kartla birlikte seçilecek.', kaynak: 'Sensör envanteri R01'},
  {id: 'S08', ad: 'Batarya ölçümleri', model: '15S LiFePO₄ uyumlu BMS', kategori: 'Sensör', durum: 'Model bilinmiyor', adet: '1', ekip: 'Elektrik', not: 'Paket V/A, SoC, hücre sıcaklığı.', kaynak: 'Sensör envanteri R01'},
  {id: 'S09', ad: 'Ayırıcı konumu', model: 'Konum anahtarları + çıkış mili enkoderi', kategori: 'Sensör', durum: 'Karara bağlı', adet: '1 set', ekip: 'Mekanik + elektrik', not: 'Kavrama kararı açık.', kaynak: 'Sensör envanteri R01'},
  {id: 'S10', ad: '3B LiDAR · aday A', model: 'Livox Mid-360S', kategori: 'Sensör', durum: 'Aday', adet: '1 (S11 alternatifi)', ekip: 'Yazılım', not: '−7°…+52°, yaklaşık 200 bin nokta/sn.', fiyat: '~118,7 bin TL (liste fiyatı, teklif değil)', kaynak: 'Sensör envanteri R01 · ATLAS'},
  {id: 'S11', ad: '3B LiDAR · aday B', model: 'Hesai JT128', kategori: 'Sensör', durum: 'Aday', adet: '1 (S10 alternatifi)', ekip: 'Yazılım', not: '−4,4°…+90,5°; dikey açının çoğu yukarı.', kaynak: 'Sensör envanteri R01 · ATLAS'},
  {id: 'S12', ad: 'Aşağı bakan kamera', model: 'USB UVC kamera', kategori: 'Sensör', durum: 'Karara bağlı', adet: '0–1', ekip: 'Yazılım', not: 'ZED ile çizgi erken kaybolursa değerlendirilecek.', kaynak: 'Sensör envanteri R01'},
  {id: 'S13', ad: 'Kısa mesafe', model: 'Benewake TFmini Plus', kategori: 'Sensör', durum: 'Aday', adet: 'İlk deneme 2', ekip: 'Elektrik + yazılım', not: 'İki ön köşede deneme.', kaynak: 'Sensör envanteri R01'},
  {id: 'S14', ad: 'GNSS', model: 'Okuldaki mevcut modül', kategori: 'Sensör', durum: 'Model bilinmiyor', adet: '1', ekip: 'Yazılım + elektrik', not: 'Model ve port saptanacak.', kaynak: 'Sensör envanteri R01'},
  {id: 'L01', ad: 'LiDAR kıyas referansı', model: 'Hesai PandarXT32', kategori: 'Sensör', durum: 'Aday', adet: '—', ekip: 'Yazılım', not: '−16°…+15° görüş; karşılaştırma için.', kaynak: 'ATLAS'},
  {id: 'L02', ad: 'Eski LiDAR adayı', model: 'Velodyne VLP-16', kategori: 'Sensör', durum: 'Aday', adet: '—', ekip: 'Yazılım', not: 'İkinci el ise arayüz kutusu ve kayıt aranacak.', kaynak: 'ATLAS'},
  {id: 'H01', ad: 'Araç bilgisayarı', model: 'Seeed reComputer Super J401 / Jetson Orin NX 16 GB', kategori: 'Hesaplama', durum: 'Aday', adet: '1', ekip: 'Yazılım', not: 'Tercih adayı.', fiyat: 'Kit ~86,2–90,7 bin TL (liste fiyatı, teklif değil)', kaynak: 'ATLAS'},
  {id: 'H02', ad: 'Yükseltme seçeneği', model: 'Jetson AGX Orin 64 GB', kategori: 'Hesaplama', durum: 'Karara bağlı', adet: '—', ekip: 'Yazılım', not: 'Test sonuçları yükseltme gereksinimini belirleyecek.', fiyat: '~250,9 bin TL (önceki liste, teklif değil)', kaynak: 'ATLAS'},
  {id: 'H03', ad: 'Ekip geliştirme bilgisayarı', model: 'i7 · 32 GB RAM · RTX 5050', kategori: 'Hesaplama', durum: 'Elde', adet: '1', ekip: 'Yazılım', not: 'Proje kaydındaki en güçlü ekip bilgisayarı.', kaynak: 'ATLAS'},
  {id: 'T07', ad: 'Motor + diferansiyel birimi', model: 'Model bilinmiyor · etiket 48 V, 1000 W, 450 dev/dk, 20 A', kategori: 'Tahrik', durum: 'Elde', adet: '1', ekip: 'Elektrik + mekanik', not: '3 fazlı, hall sensörlü; dişli/diferansiyel gövdeli. Tartı 7,5 kg (aks milleri hariç). Numune test edilecek.', kaynak: 'Ekip kaydı · 27 Kasım 2026'},
  {id: 'T08', ad: 'Motor sürücüsü (tartılan birim)', model: 'Model bilinmiyor', kategori: 'Tahrik', durum: 'Model bilinmiyor', adet: '1', ekip: 'Elektrik', not: 'Tartı 0,9 kg. Yeni araç için sürücü seçilmedi.', kaynak: 'Ekip kaydı · 27 Kasım 2026'},
  {id: 'T06', ad: 'PC-2 tahrik sürücüsü', model: 'Curtis 1232SE', kategori: 'Tahrik', durum: 'Arızalı', adet: '1', ekip: 'Elektrik', not: 'Kısa devreden sonra çalışmadı. Yeni araç için aday değil.', kaynak: 'ATLAS'},
  {id: 'T01', ad: 'Motor numunesi', model: 'Arora 48 V 500 W', kategori: 'Tahrik', durum: 'Eski plan', adet: '1', ekip: 'Elektrik + mekanik', not: 'Hub motor planı bırakıldı (27 Kasım 2026).', kaynak: 'ATLAS'},
  {id: 'T02', ad: 'Motor tedarik adayı', model: 'UUMotor U48500S 48 V 500 W', kategori: 'Tahrik', durum: 'Eski plan', adet: '—', ekip: 'Elektrik + mekanik', not: 'Hub motor planı bırakıldı (27 Kasım 2026).', kaynak: 'ATLAS'},
  {id: 'T03', ad: 'Yüksek tork adayı', model: 'QS260 14″ 27H V1 48 V 1.000 W', kategori: 'Tahrik', durum: 'Eski plan', adet: '—', ekip: 'Elektrik + mekanik', not: 'Hub motor planı bırakıldı (27 Kasım 2026).', kaynak: 'ATLAS'},
  {id: 'T04', ad: 'Okuldaki hub motor', model: '52 V · 1200 W olarak anıldı', kategori: 'Tahrik', durum: 'Eski plan', adet: '1', ekip: 'Mekanik', not: 'Hub motor planı bırakıldı (27 Kasım 2026).', kaynak: 'ATLAS'},
  {id: 'T05', ad: 'Tezgâh / ADC sürücüsü', model: 'Flipsky 75100 Pro V2.0', kategori: 'Tahrik', durum: 'Eski plan', adet: '—', ekip: 'Elektrik', not: 'Eski adaydı. Yeni araç için sürücü seçilmedi.', kaynak: 'ATLAS'},
  {id: 'C01', ad: 'Kontrol tezgâh kartı', model: 'NUCLEO-G474RE + TI TCAN1042HGV', kategori: 'Kontrol', durum: 'Aday', adet: '—', ekip: 'Elektrik', not: 'CAN ile araç kontrolü.', kaynak: 'ATLAS'},
  {id: 'C02', ad: 'Erken prototip kartı', model: 'ESP32', kategori: 'Kontrol', durum: 'Elde', adet: '—', ekip: 'Elektrik', not: 'Geçmiş ESP-NOW çalışması.', kaynak: 'ATLAS'},
  {id: 'C03', ad: 'Direksiyon step motoru', model: 'NEMA 43 olarak anılan motor + DM860H benzeri sürücü', kategori: 'Kontrol', durum: 'Elde', adet: '1', ekip: 'Mekanik + elektrik', not: 'PC-2’de. Eski raporda NEMA 34 yazıyor; etiket ve yük testi bekliyor.', kaynak: 'ATLAS'},
  {id: 'C04', ad: 'Lineer aktüatör', model: 'BTS7960 sürücülü', kategori: 'Kontrol', durum: 'Elde', adet: '2', ekip: 'Mekanik + elektrik', not: 'PC-2’de; hareket aralığı ölçülecek.', kaynak: 'ATLAS'},
  {id: 'C05', ad: 'Kokpit ekranı', model: 'Nextion NX4827T043', kategori: 'Kontrol', durum: 'Aday', adet: '1', ekip: 'Elektrik + yazılım', not: 'Arayüz taslağı tarayıcıda.', kaynak: 'ATLAS'},
  {id: 'E01', ad: 'Eski batarya', model: '48 V 100 Ah LiFePO₄ · JK BMS', kategori: 'Enerji', durum: 'Elde', adet: '1', ekip: 'Elektrik', not: '~50–52 kg; yarış sınırının üzerinde.', kaynak: 'ATLAS'},
  {id: 'E02', ad: 'Yeni batarya paketi', model: '15S3P LiFePO₄ · 48 V 18 Ah', kategori: 'Enerji', durum: 'Karara bağlı', adet: '1', ekip: 'Elektrik', not: '864 Wh nominal hedef.', kaynak: 'ATLAS · project.json'},
  {id: 'E03', ad: 'Hücre adayı', model: 'Atakale/SoliCELL IFR32700 3,2 V 6 Ah', kategori: 'Enerji', durum: 'Aday', adet: '45', ekip: 'Elektrik', not: '15S3P için 45 hücre.', kaynak: 'ATLAS'},
  {id: 'E04', ad: '12 V DC-DC', model: 'Mean Well RSD-100C-12', kategori: 'Enerji', durum: 'Aday', adet: '—', ekip: 'Elektrik', not: 'Örnek aday.', kaynak: 'ATLAS'},
  {id: 'E05', ad: 'Ana kontaktör', model: 'TE EV200A1ANA', kategori: 'Enerji', durum: 'Aday', adet: '—', ekip: 'Elektrik', not: 'Örnek aday.', kaynak: 'ATLAS'},
  {id: 'E06', ad: 'Ana sigorta', model: 'Eaton JJN Class T ailesi', kategori: 'Enerji', durum: 'Aday', adet: '—', ekip: 'Elektrik', not: 'Değer akım ölçümüyle seçilecek.', kaynak: 'ATLAS'},
  {id: 'M01', ad: 'Göbek rulmanı', model: 'DAC35680037 (35 × 68 × 37 mm)', kategori: 'Mekanik', durum: 'Aday', adet: '—', ekip: 'Mekanik', not: 'Dört bijon göbekle değerlendirildi; tahriksiz ön teker için uygun olabilir.', kaynak: 'ATLAS'},
  {id: 'M02', ad: 'Sürücü koltuğu', model: 'Otomobil koltuğu (elde)', kategori: 'Mekanik', durum: 'Elde', adet: '—', ekip: 'Mekanik', not: 'Tartı 14,7 kg. Gerekirse yeni yarış koltuğu alınacak.', kaynak: 'Ekip kaydı · 27 Kasım 2026'},
  {id: 'M03', ad: 'Direksiyon kutusu', model: 'Model belirtilmedi', kategori: 'Mekanik', durum: 'Karara bağlı', adet: '1', ekip: 'Mekanik', not: 'Tartı 6,1 kg; daha hafifi seçilebilir. Merkez girişli kremayer gerekiyor.', kaynak: 'Ekip kaydı · 27 Kasım 2026'},
  {id: 'A01', ad: 'Ölçüm aletleri', model: 'Multimetre ve osiloskop', kategori: 'Atölye', durum: 'Elde', adet: '—', ekip: 'Elektrik', not: 'Atölyede mevcut.', kaynak: 'ATLAS'},
  {id: 'A02', ad: 'Ayarlı güç kaynağı', model: 'Model belirtilmedi', kategori: 'Atölye', durum: 'Elde', adet: '—', ekip: 'Elektrik', not: 'Atölyede mevcut.', kaynak: 'ATLAS'},
  {id: 'A03', ad: 'Lehimleme ekipmanı', model: 'Model belirtilmedi', kategori: 'Atölye', durum: 'Elde', adet: '—', ekip: 'Elektrik', not: 'Atölyede mevcut.', kaynak: 'ATLAS'}
];

/* Driver Studio ürün kartları. Marka/model uydurulmaz: seçilmemişse "Seçilmedi". */
export const driverGear = {
  helmet: {ad: 'Kask', tur: 'Kapalı yüzlü yarış kaskı, ayrı vizör', urun: 'Seçilmedi', standart: r('Kural kitabındaki sürücü teçhizatı maddesine göre belirlenecek', 'dogrula'), kaynak: '3B temsili · MakeHuman CC0 türevi'},
  suit: {ad: 'Tulum', tur: 'Tek parça sürücü tulumu', urun: 'Seçilmedi', standart: r('Kural kitabındaki sürücü teçhizatı maddesine göre belirlenecek', 'dogrula'), kaynak: '3B temsili · yalnız VACCİNO “V”, sponsor logosu yok'},
  glove: {ad: 'Eldiven', tur: 'Sürüş eldiveni', urun: 'Seçilmedi', standart: r('Belirlenecek', 'dogrula'), kaynak: '3B temsili · MakeHuman CC0 türevi'},
  shoes: {ad: 'Ayakkabı', tur: 'Kapalı sürüş ayakkabısı', urun: 'Seçilmedi', standart: r('Belirlenecek', 'dogrula'), kaynak: '3B temsili · MakeHuman CC0 shoes06 türevi'},
  harness: {ad: 'Emniyet kemeri', tur: '5 noktalı emniyet kemeri', urun: 'Seçilmedi', standart: r('Madde 29: 5 nokta, bağlantı ≥ 200 N, ana yapıya bağlı', 'dogrula'), kaynak: '3B temsili şerit ve döner kilit'}
};
export const driverInfo = {
  referans: r('Referans sürücü 174 cm', 'beyan'),
  balast: r('Urban Concept’te en az sürücü ağırlığı 70 kg (tam teçhizatla); hafif sürücüde balast gerekir.', 'dogrula'),
  modlar: {
    adc: r('ADC: güvenlik sürücüsü her zaman araçta; eller direksiyondan bağımsız iki güvenlik cihazında, simide uzanamaz (Madde 405, 412f). Cihaz konumu: Aday.', 'dogrula'),
    mileage: r('Mileage: sürücü eller simitte. Simit konumu temsilidir (kalçanın ≈ 200 mm önünde).', 'tahmin')
  },
  poz: r('Kalça x ≈ 1.450, y ≈ 150 mm; sırt ≈ 40°; ayak merkezi x ≈ 630, z ± 100 mm (pedal yeri kesin değil)', 'tahmin')
};

/* Driver Studio · Ergonomi görünümü. Mesafeler 3B modelden canlı ölçülür; sınırlar kural kitabından (Doğrulanacak). */
export const driverErgonomics = {
  olcumler: [
    {id: 'helmetRoof', ad: 'Kask tepesi – çatı borusu altı', sinir: '≥ 50 mm', madde: 'Madde 26b', rozet: 'dogrula'},
    {id: 'helmetHoop', ad: 'Kask arkası – arka halka', sinir: '≥ 50 mm', madde: 'Madde 26b', rozet: 'dogrula'},
    {id: 'toeNose', ad: 'Ayak ucu – burun ucu', sinir: '≥ 100 mm', madde: 'Madde 25a-ii', rozet: 'dogrula', not: 'Pedal yeri değişirse bu değer değişir.'},
    {id: 'cabinHeight', ad: 'İç yükseklik (taban borusu üstü – çatı borusu altı)', sinir: '≈ 920 mm', madde: 'Madde 45f: ≥ 880', rozet: 'dogrula'},
    {id: 'shoulderWidth', ad: 'Omuz hizası iç genişlik (arka halka)', sinir: '≥ 700 mm', madde: 'Madde 45f', rozet: 'dogrula'}
  ],
  // Bacak/ayak – en yakın boru artık sahnede ölçülür (driver.js · legClearance, dingil 2000 adayı şasi)
  not: 'Görsel kontrol; mühendislik doğrulaması değil. Ölçüler Ø30 STEP çizimi ve referans sürücü (174 cm) modelinden alınır.'
};

/* Araç ekranı: Şasi durumu kartı */
export const chassisStatus = {
  baslik: 'Şasi durumu',
  satirlar: [
    r('Çizim 2.830 × 1.230 × 980 mm (tekerlek ve kabuk hariç)', 'beyan'),
    r('İmalata serbest bırakma bekliyor; bağlantı noktaları kilitlenmeden imalat yok', 'beyan'),
    r('Yer yüksekliği ≈ 120 mm (en alçak boru dış yüzü – zemin)', 'tahmin'),
    r('Kural: yer yüksekliği ≥ 100 mm, sürücü ve balast ile', 'dogrula'),
    r(`Dingil x ≈ ${trN(HV.x_front)} / ${trN(HV.x_rear)} mm (ön / arka) · dingil mesafesi ${trN(HV.wheelbase)} mm`, 'aday'),
    r(`İz ≈ ${trN(HV.track_front)} / ${trN(HV.track_rear)} mm (ön / arka)`, 'aday'),
    r(`Alt kol: ön ${armLen('front', 'lower_arm')} mm, arka ${armLen('rear', 'lower_arm')} mm (hardpoints.json ${HP.version})`, 'aday'),
    r('Akü x ≈ 2.600–2.820 mm, diferansiyel arkasında; kuyruk köşegeni kalan parçası x ≤ 2.140’ta düğümde biter (dingil 2000 adayı)', 'aday')
  ],
  eklenecek: {baslik: 'Şasiye eklenecekler', rozet: 'beyan',
    maddeler: ['Omuz hizası enine boru', 'Çatı orta enine boru', 'Taban paneli', 'Sürücü–enerji bölmesi paneli', 'Balast ve çekme kancası noktaları', 'Çelik akü tepsisi']},
  not: 'Tekerlek, süspansiyon, tahrik, koltuk, direksiyon ve kabuk 3B’de temsilidir. Ön cam direkleri şasi gövdesinden ayrı çizilmiştir.'
};

/* Süspansiyon ADAYI · dingil mesafesi hardpoints.json'dan. Tüm sayılar hardpoints.json (konum) ve susp_results.json (susp_calc.py) dosyalarından
   üretilir; burada elle süspansiyon sayısı yazılmaz. ADAY – doğrulanmadı (CAD/FEM'de doğrulanmadı). */
export const suspension2000 = {
  baslik: `Süspansiyon adayı · dingil mesafesi ${trN(HV.wheelbase)}`,
  etiket: 'ADAY – doğrulanmadı',
  kaynak: `Konumlar: platform/data/hardpoints.json (${HP.version}, ${HP.date}) · hesap: tools/suspension/susp_calc.py → susp_results.json (input_sha1 ${suspResults.input_sha1})`,
  sutunlar: ['', 'Ön', 'Arka'],
  satirlar: [
    ['Alt kol / üst kol (önden görünüş)', ...both(k => `${armLen(k, 'lower_arm')} / ${armLen(k, 'upper_arm')} mm`)],
    ['Coilover (boy, dikeyden açı)', ...both(k => `≈${AX[k].coilover_len_mm.toFixed(1)} mm, ${coilAngle(k).toFixed(1)}°`)],
    ['Coilover düzlemi · üst bağlantı', ...both(k => `x ${HP[k].coilover.lower.plane_x} · (x ${HP[k].coilover.upper[0]}, y ${HP[k].coilover.upper[1]}, z ±${HP[k].coilover.upper[2]})`)],
    ['MR (ort.; bump / droop)', ...both(k => `${AX[k].MR} (${AX[k].MR_bump} / ${AX[k].MR_droop})`)],
    ['Yay (Ks)', ...both(k => `${AX[k].Ks_N_per_mm} N/mm (${AX[k].Ks_lb_per_in} lb/in)`)],
    ['Damper c düşük/yüksek hız', ...both(k => `${AX[k].c_low_Ns_per_m} / ${AX[k].c_high_Ns_per_m} Ns/m`)],
    ['Kamber kazancı (+25 mm bump)', ...both(k => `${sgn(AX[k].camber_gain_deg_per_25, 2)}°`)],
    ['Roll center (zeminden)', ...both(k => `${AX[k].roll_center_mm.toFixed(1)} mm`)],
    ['Tekerlek hareketi: bump stop / droop', ...both(() => `+${HV.wheel_travel.bump} / −${HV.wheel_travel.droop} mm`)],
    ['Gereken strok', ...both(k => `≈${AX[k].shock_travel_needed_mm} mm`)],
    ['Coilover stroku (en az)', ...both(k => `≥${HP[k].coilover.stroke_min} mm`)],
    ['Temas noktası yanal kayma (+25 mm)', ...both(k => `${sgn(AX[k]['scrub_mm_at_+25'], 2)} mm`)],
    ['Tekerlek rate Kw', ...both(k => `${AX[k].Kw_N_per_mm} N/mm`)],
    ['Yaylı kütle (köşe)', ...both(k => `${AX[k].sprung_kg} kg`)],
    ['Doğal frekans · sönüm ζ düşük/yüksek', ...both(k => `${HV.ride_freq_Hz[k]} Hz · ${HV.zeta.low} / ${HV.zeta.high}`)]
  ],
  uyarilar: suspResults.warnings,
  dogrulanacak: [
    r(`Ön ağırlık payı ${HV.front_weight_share} (varsayım; toplam ${HV.mass_total_kg} kg). Yay, damper ve tekerlek yükü buna bağlı.`, 'dogrula'),
    r(`Rot kolu z değerleri yok (hardpoints.json: "${HP.front.tie_rod.note}"). Rot kolu çizilmedi; rot kolu denetimleri ölçülemedi.`, 'dogrula')
  ],
  ackermann: `Ackermann %100 (L=${HV.wheelbase}, iz ${HV.track_front}, hedef R ${HV.turning.R_target_m} m, ölçüm "${HV.turning.measure}"): dış ${ST.outer_deg}°, iç ${ST.inner_deg}°, stoper (iç) ${ST.stop_inner_deg}°.`,
  donusKurali: r('Dönüş yarıçapı ≤6 m (daire merkezi – dış tekerlek). Ölçüm noktası kuralda yazmıyor; Shell\'e sorulacak.', 'dogrula'),
  direksiyon: ST,
  mekanikBaslik: 'Şasi değişiklikleri · mekanik ekip metni (aynen; hepsi aday, CAD’de doğrulanmadı)',
  mekanikMetin: "1) Ayak çakışması: konum değil, enine boru sorun\n\nÖnceki varsayımım yanlıştı: çemberi öne alınca çakışma −8'den −10'a büyüdü. \"Ayaklar x≳630'da\" demiştim, öyle değilmiş. Ayak/bacak zarfı çember aralığında zaten var.\nÇözüm: çemberlerin y=246'daki enine borularını kaldır. Dikmeler z=±250'de kalsın (taban/ray'dan y=246'ya, gerekirse burun üst rayına kadar). Dikme üstleri arasına boyuna bağ koy: ön x=370→500, arka x=2360→2540.\nRijitlik: enine rijitlik tabandan ve mevcut burun/üst raylardan gelecek. FEM bakmalı.\nRapor: hangi boruyla çakıştığını ve ayak/bacak zarfının y ve z aralığını x=370–500'de ver.\n\n2) Coilover dikmeden geçiyor: düzlemini çemberden çıkar\n\nÜst bağlantı: (z=250, y=246), yani boyuna bağın üstünde. Ön x=450, arka x=2395. MR biraz yükseliyor: ön 0.591, arka 0.654.\nÖn düzlem: x=450 (dingil). Alt uç A-kolun çapraz borusuna bağlanır, bacaklar o noktada x≈430/463. Rot kolu x≈330'da olduğu için çakışma kalmaz.\nArka düzlem: x=2395, tahrik aksından 55 mm uzak. Alt uç bacaktan yaklaşık 33 mm braketle bağlanır. CV körüğü ile coilover arasındaki en küçük mesafeyi ölç.\nDikmeye mesafe: yay merkezi ile dikme arası yaklaşık 46 mm.\n\n3) Arka teker +25 mm'de 11 mm\n\nEn yakın boru: muhtemelen x≤2175'te biten \"temsili\" kısa parça. Teker ön kenarı x≈2200. Hangi boru olduğunu raporla.\nÇözüm: o parçayı düğümde bitir (x≤2140) ya da sil.\nBump stop: +20 yerine +15 mm düşünülebilir. Hedef: dinamik ≥25 mm.\n\nYeni değerler (eski 19.9 yay/damper değerlerini geçersiz kılar)\n| | Ön | Arka |\n|---|---|---|\n| MR | 0.591 | 0.654 |\n| Coilover boyu | ≈290 mm | ≈262 mm |\n| Yay | 22.0 N/mm (125 lb/in) | 31.8 N/mm (182 lb/in) |\n| Damper düşük/yüksek | 2015 / 930 Ns/m | 2626 / 1212 Ns/m |\n| Gereken strok | ≈26 mm | ≈29 mm |\nStrok için ≥35 mm koru. Roll center 35.5/37.0 mm, kamber kazancı −0.69/−0.82°."
};

/* Belirsiz konular: Sistemler › Mekanik ekranındaki "Açık sorular" kartı. */
export const acikSorular = [
  {soru: 'Alt kol boyu', not: `Ön ${armLen('front', 'lower_arm')} mm, arka ${armLen('rear', 'lower_arm')} mm (dingil ${trN(HV.wheelbase)} adayı; CAD’de doğrulanmadı).`, rozet: 'aday'},
  {soru: 'Koltuk konumu ve modeli', not: 'Elde bir otomobil koltuğu var; gerekirse yarış koltuğu alınacak.'},
  {soru: 'Motor dişli oranı', not: 'Aks mili ve flanş da bilinmiyor; numune testiyle ölçülecek.'},
  {soru: 'Şasi imalat tarihi', not: 'İmalatçı Şahinler Metal; bağlantı noktaları kilitlenmeden imalat yok.'},
  {soru: 'Jant ve lastik', not: '16 inç hedef; henüz alınmadı.'},
  {soru: 'Fren diski ve kaliper', not: 'Seçilmedi.'},
  {soru: 'Motor sürücüsü', not: 'Seçilmedi; Mileage için amaca özel sürücü gerekir.'},
  {soru: 'Ön cam direkleri', not: 'Ön cam direklerinin görüş (Madde 28) ve roll-bar hesabına etkisi doğrulanacak.'}
];

/* Bırakılan planlar. Arayüzde yalnızca "Eski plan arşivi" içinde ve "Eski plan" rozetiyle görünür. */
export const eskiPlan = {
  tarih: '27 Kasım 2026',
  gorsel: {src: 'assets/archive/v2-sasi.jpg', alt: 'Eski V2 şasi yerleşiminin sitedeki 3B görünümü (Eski plan)', baslik: 'V2 şasi 3B görünümü'},
  not: 'Yeni tahrik: tek orta motor + yarım diferansiyel + mafsallı aks.',
  maddeler: [
    {baslik: 'İki arka hub motor', not: 'V2 eskiz yerleşimi.'},
    {baslik: 'Tek hub motor · sağ arka tekerlek', not: 'Sitedeki aktarma karşılaştırma konsepti.'},
    {baslik: 'Zincir / kayış-kasnak aktarma', not: 'Merkezi motorun ilk aktarma taslağı.'},
    {baslik: 'Arora 48 V 500 W', not: 'Eldeki hub motor numunesi.'},
    {baslik: 'UUMotor U48500S 48 V 500 W', not: 'Dış tedarik adayı.'},
    {baslik: 'QS260 14″ 48 V 1.000 W', not: 'Yüksek tork hub motor adayı.'},
    {baslik: 'Okuldaki hub motorlar', not: '52 V 1200 W ve 48 V 800 W olarak anıldı.'},
    {baslik: 'Flipsky 75100 Pro V2.0', not: 'Tezgâh / ADC sürücü adayı.'},
    {baslik: 'V2 şasi ≈ 2.675 × 1.183 mm', not: 'Ø40 × 2 boru CAD varsayımıyla. 3B görünümü 28 Kasım 2026’da Ø30 çizimiyle değiştirildi.'},
    {baslik: 'Golf tipi direksiyon kutusu', not: 'Yerini merkez girişli kremayer aldı.'}
  ]
};

/* Takım ve Destek */
export const team = {
  okul: {ad: 'OİB Lisesi', sehir: 'Bursa', alan: 'Elektrik-Elektronik alanı öğrencileri'},
  bilgiler: [
    {baslik: 'Kuruluş', deger: 'Mart 2026', not: 'OİB Lisesi'},
    /* Ekip bilgisi doğrulanana kadar sitede gizli (hidden: true). İç notlar sitede gösterilmez. */
    {baslik: 'Çekirdek kadro', deger: '7 kişi', not: '', hidden: true, icNot: 'Eski materyallerde 9 kişi yazıyor'},
    {baslik: 'İlk sezon', deger: '~17 kişi', not: 'Elektrik, mekanik, yazılım, PR', hidden: true},
    {baslik: 'Yazılım desteği', deger: '3 tecrübeli üye', not: '', hidden: true, icNot: 'Katılımı düşünülüyor'}
  ],
  ihtiyaclar: [
    {baslik: 'Şasi imalatı', not: 'Alüminyum şasi imalatı ve mühendislik desteği.',
      ayrinti: ['İmalatçı Şahinler Metal; imalat tarihi belli değil.', 'Öğrenciler gereksinim, CAD, montaj ve entegrasyonda sorumlu.', 'CAD ve araç tesisatında destek açığı var.']},
    {baslik: 'Sensör ve hesaplama', not: 'ZED 2i, 3B LiDAR ve Jetson Orin NX.',
      ayrinti: ['Birinci öncelik ZED 2i 2,1 mm polarizeli (ZED-221120).', 'LiDAR adayları: Livox Mid-360S, Hesai JT128.', 'Araç bilgisayarı adayı: reComputer Super J401.']},
    {baslik: 'Mentorluk', not: 'CAD, güvenlik ve yarış kuralları.',
      ayrinti: ['Fiziksel güvenlik ve acil kesme danışmanla tasarlanacak.', 'Şasi taşıyıcı hesabı için mühendislik desteği.']}
  ],
  /* Görüşme düzeyindeki kurumlar. Hiçbiri onaylı sponsor değildir. Teyit edilene kadar sitede gizli. */
  gorusmelerGizli: true,
  gorusmeler: [
    {ad: 'Mahatron', durum: 'Görüşüldü', not: 'Motor/tahrik verisi ve numune; imzalı destek yok'},
    {ad: 'Ficosa', durum: 'Aday', not: 'ADAS, ödünç sensör, mentorluk'},
    {ad: 'Monster', durum: 'Aday', not: 'Bilgisayar desteği'},
    {ad: 'Yeşilova, T-Kare, Ford Otosan, Mercedes Hasmer, Akıltar, Merksen, Köritsan, Camsan Alüminyum, Beyçelik', durum: 'Konuşulan bağlantı', not: 'Teyit düzeyi belirsiz'}
  ],
  /* Değer "[...]" biçiminde yer tutucu ya da boşsa sitede gösterilmez; gerçek bilgi girilince bölüm görünür. */
  iletisim: [
    {etiket: 'Takım kaptanı', deger: '[ad soyad]'},
    {etiket: 'E-posta', deger: '[takım e-postası]'},
    {etiket: 'Sosyal medya', deger: '[hesap adı]'}
  ]
};

/* ROS 2 / CAN prototip veri arayüzleri (Sensör envanteri R01 · Veri arayüzleri). Kimlik, hız ve zaman aşımı entegrasyonda belirlenecek. */
export const interfaces = [
  {id: 'I01', sinyal: 'RGB, derinlik, IMU', yol: 'Kamera sürücüsü → ROS 2', birim: 'Görüntü, m, m/s², rad/s'},
  {id: 'I02', sinyal: 'Arka teker hızları', yol: 'MCU → CAN → ROS 2', birim: 'rad/s, sol ve sağ ayrı'},
  {id: 'I03', sinyal: 'Direksiyon açısı', yol: 'MCU → CAN → ROS 2', birim: 'rad; öneri sol pozitif'},
  {id: 'I04', sinyal: 'Fren durumu', yol: 'MCU → CAN → ROS 2', birim: 'Konum %, pedal, hata bitleri'},
  {id: 'I05', sinyal: 'Sürücü ve batarya', yol: 'Sürücü/BMS → CAN → ROS 2', birim: 'V, A, °C, arıza, SoC %'},
  {id: 'I06', sinyal: 'Ayırıcı durumu', yol: 'MCU → CAN → ROS 2', birim: 'Bağlı / ayrık / belirsiz'},
  {id: 'I07', sinyal: '3B nokta bulutu', yol: 'LiDAR Ethernet → ROS 2', birim: 'PointCloud2, metre'},
  {id: 'I08', sinyal: 'Araç modu ve emniyet', yol: 'Araç MCU → CAN → ROS 2', birim: 'Sürüş modu, izin, arıza'}
];
