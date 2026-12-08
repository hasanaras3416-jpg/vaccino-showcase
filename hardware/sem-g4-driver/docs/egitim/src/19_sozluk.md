# Sözlük

| Terim | Anlamı |
|---|---|
| **ADC** | Analog-dijital dönüştürücü. Gerilimi sayıya çevirir (burada 12 bit, 0–3.3 V). |
| **Akı bağı (ψ)** | Mıknatısın sargıyla bağlantılı manyetik akısı (Wb). Zıt EMK = ω·ψ. |
| **Alçak taraf (low side)** | Yarım köprünün GND'ye bağlı alt MOSFET'i. |
| **Anti-windup** | Çıkış doyduğunda PI integralinin şişmesini önleyen yöntem. |
| **ARR** | Auto-Reload Register: zamanlayıcının sayacağı tepe değer (4200). |
| **Bootstrap** | Üst MOSFET'in kapı sürücüsünü besleyen, alt MOSFET iletirken dolan kondansatör. |
| **BKIN / break** | TIM1'in acil durdurma girişi. Düşük olunca PWM çıkışları donanımla kapanır. |
| **Buck** | Gerilim düşüren anahtarlamalı dönüştürücü. |
| **CCR** | Capture/Compare Register: PWM görev oranını belirleyen karşılaştırma değeri. |
| **Clarke dönüşümü** | Üç faz akımını iki sabit eksene (α, β) çevirir. |
| **COBS** | Veriden 0x00 baytlarını kaldıran kodlama; 0x00 çerçeve sonu olur. |
| **CRC** | Döngüsel artıklık denetimi: veri bozulmasını yakalayan kontrol değeri. |
| **d ekseni / q ekseni** | Rotorla dönen eksenler: d mıknatıs yönünde, q ona dik (torku q üretir). |
| **DC link** | Bataryayla evirici arasındaki büyük kondansatör grubu. |
| **Derating (azaltma)** | Sıcaklık veya gerilim sınıra yaklaştıkça izin verilen akımı düşürmek. |
| **DRC** | Design Rule Check: PCB'nin kurallara uyup uymadığını kontrol eden yazılım. |
| **Elektriksel açı** | Mekanik açı × kutup çifti sayısı. |
| **ESTOP** | Acil durdurma. |
| **Fail-safe** | Arıza olduğunda güvenli duruma geçen tasarım. |
| **FOC** | Alan yönelimli denetim (Field Oriented Control). |
| **Gövde diyotu** | MOSFET'in yapısında doğal olarak bulunan, kaynaktan akaca ileten diyot. |
| **Görev oranı (duty)** | Bir PWM periyodunda üst MOSFET'in açık kaldığı oran. |
| **Hall sensörü** | Manyetik alanı algılayan sensör; rotor konumunu 60° hassasiyetle verir. |
| **HV sınıfı** | KiCad'de 48 V taşıyan netlerin toplandığı, 0.6 mm aralık kuralı olan net sınıfı. |
| **I²t** | Akımın karesinin zaman integrali; ısınmanın ölçüsü. |
| **IPC-2221B** | PCB tasarımı için genel standart (yalıtım aralığı tabloları dahil). |
| **Kelvin bağlantısı** | Ölçüm hatlarının güç akımı taşımayan ayrı yollarla doğrudan ölçüm noktasından alınması. |
| **Kutup çifti (p)** | Rotordaki N-S mıknatıs çiftlerinin sayısı. |
| **Miller platosu** | MOSFET anahtarlanırken kapı geriliminin bir süre sabit kaldığı bölge. |
| **MOE** | Main Output Enable: TIM1 çıkışlarının ana anahtarı. |
| **Net-tie** | KiCad'de iki neti tek bir noktada bilinçli olarak birleştiren özel parça. |
| **Ofset** | Akım 0 iken ölçülen değer (burada ~1.65 V). |
| **Ölü zaman** | Bir MOSFET kapandıktan sonra diğeri açılmadan önce beklenen süre (400 ns). |
| **Park dönüşümü** | Sabit α-β eksenlerini rotorla dönen d-q eksenlerine çevirir. |
| **PI denetleyici** | Oransal + integral denetleyici. |
| **PWM** | Darbe genişlik modülasyonu. |
| **Rds(on)** | MOSFET tam açıkken akaç-kaynak direnci. |
| **Ripple** | Dalgalanma (akım veya gerilimde). |
| **Rth** | Isıl direnç (K/W). |
| **Shoot-through** | Aynı koldaki üst ve alt MOSFET'in birlikte iletmesi: kısa devre. |
| **SIL** | Software-in-the-loop: gerçek yazılımın bir benzetim modeline karşı çalıştırılması. |
| **Snubber** | Anahtarlama çınlamasını söndüren RC devresi. |
| **SPICE** | Devre benzetim programı (burada ngspice). |
| **SVPWM** | Uzay vektörü PWM; bara gerilimini %15.5 daha verimli kullanır. |
| **Şönt** | Akım ölçmek için kullanılan çok küçük değerli direnç. |
| **TP** | Test noktası. |
| **UVLO** | Düşük gerilim kilidi: besleme düşükse entegrenin çıkışlarını kapatması. |
| **Yüzen (floating)** | GND'ye değil, değişen bir düğüme (faz düğümü) göre tanımlı gerilim alanı. |
| **Zıt EMK** | Dönen motorun sargılarda ürettiği, hızla orantılı gerilim. |
