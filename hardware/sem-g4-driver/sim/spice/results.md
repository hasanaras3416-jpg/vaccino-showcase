| Sonuç | Kontrol | Değer | Birim | Not |
|---|---|---|---|---|
| ✅ | Sıfır akım çıkışı (ofset) | 1.662 | V | firmware açılışta kalibre eder |
| ✅ | Kazanç | 20 | mV/A | hedef 20 mV/A (G=20, 1 mΩ) |
| ✅ | Doğrusallık hatası (±75 A) | 0.0008002 | A |  |
| ✅ | Doyum başlangıcı | 999 | A | ölçüm aralığı |
| ✅ | Kanallar arası etkileşim (A=60 A, B=C=0) | 0.1185 | A | PWM tepesinde ΣI=0 olduğundan pratikte ~0 |
| ✅ | -3 dB bant genişliği | 437.4 | kHz | akım döngüsü 1 kHz |
| ✅ | ESTOP_OK @ 3.3 V giriş | 2.721 | V | 74LVC1G08 VIH = 2.0 V |
| ✅ | ESTOP_OK @ 5.0 V giriş | 3.398 | V | G4 analog modda ≤ 3.6 V |
| ✅ | ESTOP_OK @ 6.0 V giriş (aşırı) | 3.417 | V | BAT54S kıskacı |
| ✅ | Kablo kopunca ESTOP_OK < 0.8 V süresi | 1.192 | ms | + TIM1 BKIN filtresi |
| ✅ | Bootstrap min (HB-HS), %97 duty | 12.67 | V | LM5109 UVLO ≈ 6.7 V |
| ✅ | Gate-source tepe, %97 duty | 12.97 | V | BSC035N10NS5 Vgs max 20 V |
| ✅ | Bootstrap min (HB-HS), %50 duty | 11.86 | V | LM5109 UVLO ≈ 6.7 V |
| ✅ | Gate-source tepe, %50 duty | 11.93 | V | BSC035N10NS5 Vgs max 20 V |
| ✅ | Faz bölücü %1 oturma süresi | 22.36 | µs | 1 PWM periyodu = 50 µs |
| ✅ | ADC tam ölçeği | 68.01 | V | 13S tam dolu 54.6 V + pay |
| ✅ | Elektrolitik başına ripple (SEM tipik yük, 10 A rms) | 1.511 | A rms | 220 µF/100 V low-ESR ≈ 1.5-2 A |
| ✅ | MLCC başına ripple (SEM tipik yük, 10 A rms) | 0.166 | A rms |  |
| ✅ | Bara dalgalanması, elektrolitik düğümü (SEM tipik yük, 10 A rms) | 1.108 | V p-p |  |
| ❌ | Elektrolitik başına ripple (tasarım maksimumu, 30 A rms) | 4.534 | A rms | 220 µF/100 V low-ESR ≈ 1.5-2 A |
| ✅ | MLCC başına ripple (tasarım maksimumu, 30 A rms) | 0.4982 | A rms |  |
| ❌ | Bara dalgalanması, elektrolitik düğümü (tasarım maksimumu, 30 A rms) | 3.324 | V p-p |  |
