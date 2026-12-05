| Sonuç | Kontrol | Değer | Birim | Not |
|---|---|---|---|---|
| ✅ | Sıfır akım çıkışı (ofset) | 1.649 | V | tamponlu 10k/10k bölücü |
| ✅ | Kazanç | 31 | mV/A | hedef 31 mV/A (G=6.2, 5 mΩ) |
| ✅ | Doğrusallık hatası (±45 A) | 0.0005646 | A |  |
| ✅ | Doyum başlangıcı | 55 | A | ölçüm aralığı ±50 A |
| ✅ | Kanallar arası etkileşim (A=45 A, B=C=0) | 0.0009678 | A | PWM tepesinde ΣI=0 olduğundan pratikte ~0 |
| ✅ | -3 dB bant genişliği | 485.4 | kHz | akım döngüsü 1 kHz |
| ✅ | LM393 aşırı akım eşiği | 45.07 | A | OCP_TH 3.05 V; kuvvetlendirici çıkışı bu değeri aşınca sürücüler kesilir |
| ✅ | ESTOP_OK @ 3.3 V giriş | 2.721 | V | 74HC08 VIH = 0.7 x 3.3 = 2.31 V |
| ✅ | ESTOP_OK @ 5.0 V giriş | 3.398 | V | F407 PB13 5 V toleranslı |
| ✅ | ESTOP_OK @ 6.0 V giriş (aşırı) | 3.417 | V | BAT54S kıskacı |
| ✅ | Kablo kopunca ESTOP_OK < 0.8 V süresi | 1.192 | ms | + TIM1 BKIN filtresi |
| ✅ | Bootstrap min (VB-VS), %97 duty | 12.96 | V | IRFB4110 tam iletim için ≥ 10 V |
| ✅ | Gate-source tepe, %97 duty | 13.23 | V | IRFB4110 Vgs max 20 V |
| ✅ | Bootstrap min (VB-VS), %50 duty | 12.14 | V | IRFB4110 tam iletim için ≥ 10 V |
| ✅ | Gate-source tepe, %50 duty | 12.21 | V | IRFB4110 Vgs max 20 V |
| ✅ | Faz bölücü %1 oturma süresi | 22.36 | µs | 1 PWM periyodu = 50 µs |
| ✅ | ADC tam ölçeği | 68.01 | V | 13S tam dolu 54.6 V + pay |
| ✅ | Elektrolitik başına ripple (ölçülen nominal, 6 A rms) | 0.8588 | A rms | 220 µF/100 V 105 °C genel amaçlı ≈ 1.2 A (VERIFY: Lescon datasheet) |
| ✅ | MLCC başına ripple (ölçülen nominal, 6 A rms) | 0.158 | A rms |  |
| ✅ | Bara dalgalanması, elektrolitik düğümü (ölçülen nominal, 6 A rms) | 1.122 | V p-p |  |
| ❌ | Elektrolitik başına ripple (motor etiketi, 20 A rms) | 2.861 | A rms | 220 µF/100 V 105 °C genel amaçlı ≈ 1.2 A (VERIFY: Lescon datasheet) |
| ✅ | MLCC başına ripple (motor etiketi, 20 A rms) | 0.5265 | A rms |  |
| ❌ | Bara dalgalanması, elektrolitik düğümü (motor etiketi, 20 A rms) | 3.736 | V p-p |  |
