| Sonuç | Kontrol | Değer | Birim | Not |
|---|---|---|---|---|
| ✅ | Sıfır akım çıkışı (ofset) | 1.649 | V | tamponlu 10k/10k bölücü |
| ✅ | Kazanç | 23.5 | mV/A | hedef 23.5 mV/A (G=4.7, 5 mΩ) |
| ✅ | Doğrusallık hatası (±60 A) | 0.0005107 | A |  |
| ✅ | Doyum başlangıcı | 70 | A | ölçüm aralığı ±66 A (40 A tepe + yazılım OC 52 A) |
| ✅ | Kanallar arası etkileşim (A=60 A, B=C=0) | 0.002128 | A | PWM tepesinde ΣI=0 olduğundan pratikte ~0 |
| ✅ | -3 dB bant genişliği | 579.4 | kHz | akım döngüsü 1 kHz |
| ✅ | LM393 aşırı akım eşiği | 59.46 | A | OCP_TH 3.05 V; kuvvetlendirici çıkışı bu değeri aşınca sürücüler kesilir |
| ✅ | ESTOP_OK @ 3.3 V giriş | 2.721 | V | 74HC00 VIH = 0.7 x 3.3 = 2.31 V |
| ✅ | ESTOP_OK @ 5.0 V giriş | 3.398 | V | F407 PB13 5 V toleranslı |
| ✅ | ESTOP_OK @ 6.0 V giriş (aşırı) | 3.417 | V | BAT54S kıskacı |
| ✅ | Kablo kopunca ESTOP_OK < 0.8 V süresi | 1.192 | ms | + TIM1 BKIN filtresi |
| ✅ | Bootstrap min (VB-VS), %97 duty | 12.94 | V | IRFB4110 tam iletim için ≥ 10 V |
| ✅ | Gate-source tepe, %97 duty | 13.24 | V | IRFB4110 Vgs max 20 V |
| ✅ | Bootstrap min (VB-VS), %50 duty | 12.15 | V | IRFB4110 tam iletim için ≥ 10 V |
| ✅ | Gate-source tepe, %50 duty | 12.22 | V | IRFB4110 Vgs max 20 V |
| ✅ | Faz bölücü %1 oturma süresi | 22.36 | µs | 1 PWM periyodu = 50 µs |
| ✅ | ADC tam ölçeği | 68.01 | V | 13S tam dolu 54.6 V + pay |
| ✅ | Elektrolitik başına ripple (ölçülen nominal, 6 A rms) | 0.8685 | A rms | bilgi; fansız çekirdek ısınması ≈ 2 K |
| ✅ | Elektrolitik çekirdek ısınması, fanlı (ölçülen nominal, 6 A rms) | 0.9051 | K | kısa süreli / bilgi; ESR 0.10 Ω, Rth 12 K/W (VERIFY: tezgâh) |
| ✅ | MLCC başına ripple (ölçülen nominal, 6 A rms) | 0.1696 | A rms |  |
| ✅ | Bara dalgalanması, 1 µs süzülmüş (ölçülen nominal, 6 A rms) | 0.2187 | V p-p |  |
| ✅ | Elektrolitik başına ripple (motor etiketi, 20 A rms) | 2.893 | A rms | bilgi; fansız çekirdek ısınması ≈ 28 K |
| ✅ | Elektrolitik çekirdek ısınması, fanlı (motor etiketi, 20 A rms) | 10.04 | K | ölçüt ≤ 20 K; ESR 0.10 Ω, Rth 12 K/W (VERIFY: tezgâh) |
| ✅ | MLCC başına ripple (motor etiketi, 20 A rms) | 0.5651 | A rms |  |
| ✅ | Bara dalgalanması, 1 µs süzülmüş (motor etiketi, 20 A rms) | 0.7289 | V p-p |  |
| ✅ | Elektrolitik başına ripple (sürekli sınır 30 A tepe) | 3.069 | A rms | bilgi; fansız çekirdek ısınması ≈ 31 K |
| ✅ | Elektrolitik çekirdek ısınması, fanlı (sürekli sınır 30 A tepe) | 11.3 | K | ölçüt ≤ 20 K; ESR 0.10 Ω, Rth 12 K/W (VERIFY: tezgâh) |
| ✅ | MLCC başına ripple (sürekli sınır 30 A tepe) | 0.5995 | A rms |  |
| ✅ | Bara dalgalanması, 1 µs süzülmüş (sürekli sınır 30 A tepe) | 0.7732 | V p-p |  |
| ✅ | Elektrolitik başına ripple (artırma 40 A tepe, ≤30 s) | 4.092 | A rms | bilgi; fansız çekirdek ısınması ≈ 55 K |
| ✅ | Elektrolitik çekirdek ısınması, fanlı (artırma 40 A tepe, ≤30 s) | 20.09 | K | kısa süreli / bilgi; ESR 0.10 Ω, Rth 12 K/W (VERIFY: tezgâh) |
| ✅ | MLCC başına ripple (artırma 40 A tepe, ≤30 s) | 0.7993 | A rms |  |
| ✅ | Bara dalgalanması, 1 µs süzülmüş (artırma 40 A tepe, ≤30 s) | 1.031 | V p-p |  |
| ✅ | Anahtarlama kaybı, faz başına (20 A, 48 V) | 2.482 | W | iki FET, açma+kapama+ölü zaman; IR2104S ile ≈ 3.4-4.0 W idi |
| ✅ | Alt FET Vds tepe (42 A, 54.6 V) | 61.25 | V | IRFB4110 100 V; %80 düşürme sınırı 80 V |
| ✅ | Üst FET Vds tepe (42 A, 54.6 V) | 72.92 | V | kapanış aşımı |
| ✅ | Miller gerilimi, kapalı alt FET (42 A) | 1.027 | V | IRFB4110 Vgs(th) min 2.0 V |
| ✅ | Alt FET enerjisi üst FET açılışında, Vth 2.0 V köşesi (42 A) | 0 | µJ | kısmi kısa devre (shoot-through) ölçüsü |
| ✅ | Miller gerilimi, Vth 2.0 V köşesi | 0 | V |  |
| ✅ | Vds tepe snubbersız (bilgi) | 94.85 | V | takılı snubber ile 72.9 V |
| ✅ | Snubber direnci kaybı (2.2 nF, 54.6 V, 20 kHz) | 0.1312 | W | C·V²·f; 1206 0.25 W, %66 düşürme |
| ✅ | Karşılaştırma: IR2104S ile aynı köşe (rev 0.3, bilgi) | 32.51 | µJ | rev 0.3.1 değişikliğinin gerekçesi |
