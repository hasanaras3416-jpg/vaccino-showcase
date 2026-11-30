"""
SEM-G4 motor sürücü — devre tanımı (tek kaynak).

Bu dosya şemanın kendisidir: her bileşen, değeri, footprint'i, üretici parça
numarası ve her pinin bağlandığı net burada tanımlanır. gen_sch.py bu tanımdan
KiCad şema dosyalarını üretir; gen_bom.py malzeme listesini çıkarır.

Pin anahtarları: önce pin numarası, eşleşmezse pin adı aranır (aynı adı taşıyan
tüm pinler aynı nete bağlanır). "NC" bağlantısız pin demektir.

Durum notu: değerler mühendislik hesabına dayanır; "VERIFY" etiketli değerler
ilgili datasheet ile doğrulanmadan üretime gönderilmemelidir (docs/PLAN.md).
"""

POWER_NETS = {
    "GND": "power:GND",
    "+BATT": "power:+BATT",
    "+12V": "power:+12V",
    "+5V": "power:+5V",
    "+3V3": "power:+3V3",
    "+3.3VA": "power:+3.3VA",
}

SHEETS = [
    ("power", "Güç girişi ve besleme zinciri"),
    ("bridge", "Üç fazlı güç katı"),
    ("sense", "Akım, gerilim ve sıcaklık ölçümü"),
    ("mcu", "STM32G474 mikrodenetleyici"),
    ("io", "Sensör, haberleşme ve kullanıcı arayüzü"),
]

COMPONENTS = []  # filled by c()


def c(sheet, prefix, lib, value, fp, nets, mpn="", mfr="", note="", dnp=False, group=None):
    COMPONENTS.append(dict(sheet=sheet, prefix=prefix, lib=lib, value=value, fp=fp,
                           nets=nets, mpn=mpn, mfr=mfr, note=note, dnp=dnp, group=group))


# ----- footprint shortcuts -----
R0603 = "Resistor_SMD:R_0603_1608Metric"
R0805 = "Resistor_SMD:R_0805_2012Metric"
R1206 = "Resistor_SMD:R_1206_3216Metric"
R2512 = "Resistor_SMD:R_2512_6332Metric"
C0603 = "Capacitor_SMD:C_0603_1608Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
C1206 = "Capacitor_SMD:C_1206_3216Metric"
C1210 = "Capacitor_SMD:C_1210_3225Metric"
LED0603 = "LED_SMD:LED_0603_1608Metric"
M4PAD = "MountingHole:MountingHole_4.3mm_M4_Pad_Via"
NETTIE = "NetTie:NetTie-2_SMD_Pad0.5mm"
TP = "TestPoint:TestPoint_Pad_D1.5mm"


def R(sheet, val, a, b, fp=R0603, mpn="", note="", dnp=False, group=None):
    c(sheet, "R", "Device:R", val, fp, {"1": a, "2": b}, mpn=mpn, note=note, dnp=dnp, group=group)


def C(sheet, val, a, b, fp=C0603, mpn="", note="", dnp=False, group=None):
    c(sheet, "C", "Device:C", val, fp, {"1": a, "2": b}, mpn=mpn, note=note, dnp=dnp, group=group)


# =====================================================================
# 1) GÜÇ GİRİŞİ VE BESLEME ZİNCİRİ  (48 V -> 12 V -> 5 V -> 3.3 V)
# =====================================================================
S = "power"
c(S, "J", "Connector_Generic:Conn_01x01", "BATT+", M4PAD, {"1": "+BATT"},
  note="M4 kablo pabucu, 4 mm² (AWG12) kablo", group="in")
c(S, "J", "Connector_Generic:Conn_01x01", "BATT-", M4PAD, {"1": "GND"},
  note="M4 kablo pabucu, 4 mm² (AWG12) kablo", group="in")
c(S, "D", "Device:D_Zener", "SMCJ58A", "Diode_SMD:D_SMC", {"1": "+BATT", "2": "GND"},
  mpn="SMCJ58A", mfr="Littelfuse", note="TVS, 58 V standoff (13S tam dolu 54.6 V)", group="in")
for _ in range(4):
    c(S, "C", "Device:C_Polarized", "220uF 100V", "Capacitor_THT:CP_Radial_D12.5mm_P5.00mm",
      {"1": "+BATT", "2": "GND"}, mpn="EEU-FR2A221", mfr="Panasonic",
      note="Low-ESR DC link. SPICE: 10 A rms fazda 1.5 A/kond. (uygun); sürekli >15 A rms için >=3 A ripple polimer-hibrit seçin. VERIFY", group="bulk")
C(S, "100nF 100V", "+BATT", "GND", fp=C0805, mpn="GRM21BR72A104KAC4L", group="bulk")

# LM5164 100 V senkron buck: +BATT -> +12V (gate sürücü beslemesi)
c(S, "U", "Regulator_Switching:LM5164DDA", "LM5164DDA",
  "Package_SO:HSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.1mm_ThermalVias",
  {"VIN": "+BATT", "GND": "GND", "EP": "GND", "EN/UVLO": "BUCK12_EN", "RON": "BUCK12_RON",
   "FB": "BUCK12_FB", "PGOOD": "NC", "BST": "BUCK12_BST", "SW": "BUCK12_SW"},
  mpn="LM5164DDAR", mfr="Texas Instruments", note="100 V, 1 A COT buck", group="b12")
C(S, "2.2uF 100V", "+BATT", "GND", fp=C1210, mpn="GRM32ER72A225KA35L", group="b12")
R(S, "1M", "+BATT", "BUCK12_EN", note="UVLO açılış 1.5 V x (1M+110k)/110k = 15.1 V (datasheet: üst direnç ~1 MΩ)", group="b12")
R(S, "110k", "BUCK12_EN", "GND", group="b12")
R(S, "100k", "BUCK12_RON", "GND", note="100k -> 300 kHz (datasheet örneği ile aynı)", group="b12")
C(S, "2.2nF", "BUCK12_BST", "BUCK12_SW", note="BST kapasitörü", group="b12")
c(S, "L", "Device:L", "47uH 1.5A", "Inductor_SMD:L_Bourns_SRR1260", {"1": "BUCK12_SW", "2": "+12V"},
  mpn="SRR1260-470M", mfr="Bourns", group="b12")
R(S, "453k", "+12V", "BUCK12_FB", note="Vout = 1.2 V x (1 + 453k/49.9k) = 12.1 V", group="b12")
R(S, "49.9k", "BUCK12_FB", "GND", group="b12")
R(S, "453k", "BUCK12_SW", "BUCK12_RR", note="Tip-3 ripple RA: 48->12 V, 300 kHz için FB'de ~20 mV", group="b12")
C(S, "3.3nF", "BUCK12_RR", "+12V", note="Cr", group="b12")
C(S, "56pF", "BUCK12_RR", "BUCK12_FB", note="CB (datasheet tip-3 örneği)", group="b12")
for _ in range(2):
    C(S, "22uF 25V", "+12V", "GND", fp=C1210, mpn="GRM32ER71E226KE15L", group="b12")

# AP63205: +12V -> +5V (sabit 5 V çıkışlı)
c(S, "U", "Regulator_Switching:AP63205WU", "AP63205WU", "Package_TO_SOT_SMD:TSOT-23-6",
  {"IN": "+12V", "EN": "+12V", "GND": "GND", "FB": "+5V", "SW": "BUCK5_SW", "BST": "BUCK5_BST"},
  mpn="AP63205WU-7", mfr="Diodes Inc.", note="32 V, 2 A, 1.1 MHz", group="b5")
C(S, "10uF 25V", "+12V", "GND", fp=C0805, mpn="GRM21BR61E106KA73L", group="b5")
C(S, "100nF", "BUCK5_BST", "BUCK5_SW", group="b5")
c(S, "L", "Device:L", "4.7uH 2A", "Inductor_SMD:L_Bourns_SRN6045TA", {"1": "BUCK5_SW", "2": "+5V"},
  mpn="SRN6045TA-4R7M", mfr="Bourns", group="b5")
for _ in range(2):
    C(S, "22uF 10V", "+5V", "GND", fp=C0805, mpn="GRM21BR61A226ME44L", group="b5")

# TLV75733: +5V -> +3V3
c(S, "U", "Regulator_Linear:TLV75733PDBV", "TLV75733PDBV", "Package_TO_SOT_SMD:SOT-23-5",
  {"IN": "+5V", "EN": "+5V", "GND": "GND", "OUT": "+3V3", "NC": "NC"},
  mpn="TLV75733PDBVR", mfr="Texas Instruments", note="1 A LDO", group="ldo")
C(S, "1uF", "+5V", "GND", group="ldo")
C(S, "1uF", "+3V3", "GND", group="ldo")
c(S, "FB", "Device:FerriteBead_Small", "600R@100MHz", "Inductor_SMD:L_0805_2012Metric",
  {"1": "+3V3", "2": "+3.3VA"}, mpn="BLM21PG601SN1D", mfr="Murata", note="Analog besleme filtresi", group="ldo")
C(S, "1uF", "+3.3VA", "GND", group="ldo")
C(S, "100nF", "+3.3VA", "GND", group="ldo")
R(S, "2.2k", "+3V3", "LED_PWR", group="ldo")
c(S, "D", "Device:LED", "GREEN PWR", LED0603, {"K": "GND", "A": "LED_PWR"},
  mpn="LTST-C191KGKT", mfr="Lite-On", group="ldo")

for net in ["+BATT", "GND", "+12V", "+5V", "+3V3", "+3.3VA"]:
    c(S, "#FLG", "power:PWR_FLAG", "PWR_FLAG", "", {"1": net}, group="flags")
for net in ["+BATT", "+12V", "+5V", "+3V3", "GND"]:
    c(S, "TP", "Connector:TestPoint", net, TP, {"1": net}, group="tp")

# =====================================================================
# 2) ÜÇ FAZLI GÜÇ KATI  (her faz: LM5109B + 2x BSC035N10NS5 + 1 mΩ şönt)
# =====================================================================
S = "bridge"
for ph in "ABC":
    g = "ph" + ph
    c(S, "U", "Driver_FET:LM5109BMA", "LM5109BMA", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
      {"VDD": "+12V", "HI": f"PWM_{ph}H", "LI": f"PWM_{ph}L", "VSS": "GND",
       "LO": f"LO_{ph}", "HS": f"SW_{ph}", "HO": f"HO_{ph}", "HB": f"HB_{ph}"},
      mpn="LM5109BMAX/NOPB", mfr="Texas Instruments", note="100 V yarım köprü sürücü, 1 A", group=g)
    R(S, "10k", f"PWM_{ph}H", "GND", note="Boot sırasında kapalı tut", group=g)
    R(S, "10k", f"PWM_{ph}L", "GND", group=g)
    C(S, "1uF 25V", "+12V", "GND", fp=C0805, group=g)
    C(S, "100nF", "+12V", "GND", group=g)
    c(S, "D", "Device:D", "ES1D", "Diode_SMD:D_SMA", {"K": f"HB_{ph}", "A": "+12V"},
      mpn="ES1D", mfr="onsemi", note="Bootstrap diyot, 200 V ultra hızlı", group=g)
    C(S, "1uF 25V", f"HB_{ph}", f"SW_{ph}", fp=C0805, note="Bootstrap kapasitörü", group=g)
    R(S, "4.7R", f"HO_{ph}", f"G_{ph}H", note="Gate direnci, EMI/hız ayarı", group=g)
    R(S, "4.7R", f"LO_{ph}", f"G_{ph}L", group=g)
    R(S, "10k", f"G_{ph}H", f"SW_{ph}", group=g)
    R(S, "10k", f"G_{ph}L", f"SRC_{ph}", group=g)
    c(S, "Q", "Transistor_FET:BSC035N10NS5", "BSC035N10NS5", "Package_TO_SOT_SMD:TDSON-8-1",
      {"D": "+BATT", "G": f"G_{ph}H", "S": f"SW_{ph}"},
      mpn="BSC035N10NS5ATMA1", mfr="Infineon", note="100 V, 3.5 mΩ, SuperSO8", group=g)
    c(S, "Q", "Transistor_FET:BSC035N10NS5", "BSC035N10NS5", "Package_TO_SOT_SMD:TDSON-8-1",
      {"D": f"SW_{ph}", "G": f"G_{ph}L", "S": f"SRC_{ph}"},
      mpn="BSC035N10NS5ATMA1", mfr="Infineon", group=g)
    R(S, "1mR 3W", f"SRC_{ph}", "GND", fp=R2512, mpn="WSLP25121L000FEA", note="Akım şöntü. VERIFY", group=g)
    c(S, "NT", "Device:NetTie_2", "NetTie", NETTIE, {"1": f"SRC_{ph}", "2": f"SH{ph}_P"},
      note="Kelvin ölçüm, şönt pedinden", group=g)
    c(S, "NT", "Device:NetTie_2", "NetTie", NETTIE, {"1": "GND", "2": f"SH{ph}_N"},
      note="Kelvin ölçüm, şönt pedinden", group=g)
    for _ in range(3):
        C(S, "2.2uF 100V", "+BATT", "GND", fp=C1210, mpn="GRM32ER72A225KA35L",
          note="Köprüye en yakın dekuplaj", group=g)
    R(S, "2.2R", f"SW_{ph}", f"SNB_{ph}", fp=R1206, note="RC snubber (opsiyonel)", dnp=True, group=g)
    C(S, "2.2nF 100V", f"SNB_{ph}", f"SRC_{ph}", fp=C0805, dnp=True, group=g)
    c(S, "J", "Connector_Generic:Conn_01x01", f"PHASE_{ph}", M4PAD, {"1": f"SW_{ph}"},
      note="M4 kablo pabucu, motor fazı", group=g)

# =====================================================================
# 3) ÖLÇÜM  (G4 dahili OPAMP1/2/3 ile fark kuvvetlendiricisi, G=20)
# =====================================================================
S = "sense"
for ph in "ABC":
    g = "is" + ph
    R(S, "1k 0.1%", f"SH{ph}_P", f"IS{ph}_P", group=g)
    R(S, "20k 0.1%", f"IS{ph}_P", "VREF_IS", group=g)
    R(S, "1k 0.1%", f"SH{ph}_N", f"IS{ph}_N", group=g)
    R(S, "20k 0.1%", f"IS{ph}_N", f"IS{ph}_OUT", group=g)
    C(S, "1nF", f"IS{ph}_P", f"IS{ph}_N", note="Fark filtresi ~80 kHz", group=g)
    C(S, "22pF", f"IS{ph}_N", f"IS{ph}_OUT", group=g)
g = "vref"
R(S, "1.65k", "+3.3VA", "VREF_IS", note="1.65k/2.2k: 3 kuvvetlendiricinin ~7k yükü altında 1.66 V (SPICE)", group=g)
R(S, "2.2k", "VREF_IS", "GND", group=g)
C(S, "1uF", "VREF_IS", "GND", group=g)
g = "vbus"
R(S, "100k", "+BATT", "VBUS_SENSE", fp=R0805, group=g)
R(S, "5.1k", "VBUS_SENSE", "GND", group=g)
C(S, "10nF", "VBUS_SENSE", "GND", group=g)
for ph in "ABC":
    R(S, "100k", f"SW_{ph}", f"V{ph}_SENSE", fp=R0805, group="v" + ph)
    R(S, "5.1k", f"V{ph}_SENSE", "GND", group="v" + ph)
    C(S, "1nF", f"V{ph}_SENSE", "GND", group="v" + ph)
g = "ntc"
R(S, "10k", "+3.3VA", "TEMP_FET", group=g)
c(S, "TH", "Device:Thermistor_NTC", "10k B3380", R0603, {"1": "TEMP_FET", "2": "GND"},
  mpn="NCP18XH103F03RB", mfr="Murata", note="MOSFET'lerin yanına yerleştir", group=g)
C(S, "100nF", "TEMP_FET", "GND", group=g)

# =====================================================================
# 4) MCU  STM32G474RET6 (LQFP-64)
# =====================================================================
S = "mcu"
mcu = {
    "1": "+3V3",            # VBAT
    "2": "DRV_EN_MCU", "3": "NC", "4": "NC",  # PC13 sürücü enable, PC14..PC15
    "5": "OSC_IN", "6": "OSC_OUT",            # PF0/PF1 HSE 8 MHz
    "7": "NRST",            # PG10-NRST
    "8": "VA_SENSE", "9": "VB_SENSE", "10": "VC_SENSE",   # PC0..PC2 ADC12_IN6..8
    "11": "TEMP_FET",       # PC3
    "12": "VBUS_SENSE",     # PA0
    "13": "ISA_P", "14": "ISA_OUT", "17": "ISA_N",        # OPAMP1 VINP/VOUT/VINM
    "15": "GND", "16": "+3V3",
    "18": "TEMP_MOTOR",     # PA4
    "19": "ISB_N", "20": "ISB_OUT", "21": "ISB_P",        # OPAMP2 VINM/VOUT/VINP
    "22": "THROTTLE",       # PC4
    "23": "NC",             # PC5
    "24": "ISC_P", "25": "ISC_OUT", "26": "ISC_N",        # OPAMP3 VINP/VOUT/VINM
    "27": "GND", "28": "+3.3VA", "29": "+3.3VA",
    "30": "UART_TX", "33": "UART_RX",                     # PB10/PB11 USART3
    "31": "GND", "32": "+3V3",
    "34": "ESTOP_OK",       # PB12 TIM1_BKIN (donanım break)
    "35": "PWM_AL_M", "36": "PWM_BL_M", "37": "PWM_CL_M", # PB13..15 TIM1_CH1N..3N
    "38": "HALL1", "39": "HALL2", "40": "HALL3",          # PC6..PC8 TIM3_CH1..3
    "41": "BRAKE",          # PC9
    "42": "PWM_AH_M", "43": "PWM_BH_M", "44": "PWM_CH_M", # PA8..PA10 TIM1_CH1..3
    "45": "USB_DM", "46": "USB_DP",
    "47": "GND", "48": "+3V3",
    "49": "SWDIO", "50": "SWCLK",
    "51": "I2C_SCL",        # PA15 I2C1_SCL
    "52": "AUX_IN", "53": "LED_STATUS", "54": "LED_FAULT",  # PC10..PC12
    "55": "NC",             # PD2
    "56": "SWO",            # PB3
    "57": "NC",             # PB4
    "58": "CAN_RX", "59": "CAN_TX",                       # PB5/PB6 FDCAN2
    "60": "I2C_SDA",        # PB7 I2C1_SDA
    "61": "BOOT0",          # PB8-BOOT0
    "62": "NC",             # PB9
    "63": "GND", "64": "+3V3",
}
c(S, "U", "MCU_ST_STM32G4:STM32G474RETx", "STM32G474RET6", "Package_QFP:LQFP-64_10x10mm_P0.5mm",
  mcu, mpn="STM32G474RET6", mfr="STMicroelectronics", note="170 MHz Cortex-M4F, 6 OPAMP, 7 COMP, HRTIM",
  group="mcu")
for _ in range(4):
    C(S, "100nF", "+3V3", "GND", group="dec")
C(S, "4.7uF", "+3V3", "GND", fp=C0805, group="dec")
C(S, "100nF", "+3V3", "GND", note="VBAT pini", group="dec")
C(S, "1uF", "+3.3VA", "GND", note="VDDA", group="deca")
C(S, "100nF", "+3.3VA", "GND", note="VDDA", group="deca")
C(S, "1uF", "+3.3VA", "GND", note="VREF+", group="deca")
C(S, "100nF", "+3.3VA", "GND", note="VREF+", group="deca")
c(S, "Y", "Device:Crystal_GND24", "8MHz", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
  {"1": "OSC_IN", "3": "OSC_OUT", "2": "GND", "4": "GND"},
  mpn="ABM8-8.000MHZ-B2-T", mfr="Abracon", note="CL=18 pF -> 2x 27 pF (stray ~4.5 pF)", group="clk")
C(S, "27pF", "OSC_IN", "GND", group="clk")
C(S, "27pF", "OSC_OUT", "GND", group="clk")
C(S, "100nF", "NRST", "GND", group="rst")
c(S, "SW", "Switch:SW_Push", "RESET", "Button_Switch_SMD:SW_SPST_B3U-1000P", {"1": "NRST", "2": "GND"},
  mpn="B3U-1000P", mfr="Omron", group="rst")
R(S, "10k", "BOOT0", "GND", group="rst")
c(S, "SW", "Switch:SW_Push", "BOOT (USB DFU)", "Button_Switch_SMD:SW_SPST_B3U-1000P",
  {"1": "+3V3", "2": "BOOT0"}, mpn="B3U-1000P", mfr="Omron",
  note="BOOT basılıyken RESET -> USB DFU ile ST-Link'siz yükleme", group="rst")
c(S, "J", "Connector:Conn_ARM_JTAG_SWD_10", "SWD", "Connector_PinHeader_1.27mm:PinHeader_2x05_P1.27mm_Vertical",
  {"1": "+3V3", "2": "SWDIO", "3": "GND", "4": "SWCLK", "5": "GND", "6": "SWO", "7": "NC",
   "8": "NC", "9": "GND", "10": "NRST"}, note="ST-Link V2/V3, 10 pin Cortex Debug", group="swd")
# --- Donanım enable / acil durdurma kapılaması (rev0.2) ---
# EN_HW = ESTOP_OK AND DRV_EN_MCU;  PWM_xx (sürücüye) = PWM_xx_M AND EN_HW
# Yazılım kilitlense bile ESTOP hattı açılınca 6 gate sinyali de donanımla düşer.
SOT235 = "Package_TO_SOT_SMD:SOT-23-5"
c(S, "U", "74xGxx:74LVC1G08", "74LVC1G08", SOT235,
  {"1": "ESTOP_OK", "2": "DRV_EN_MCU", "3": "GND", "4": "EN_HW", "5": "+3V3"},
  mpn="SN74LVC1G08DBVR", mfr="Texas Instruments", note="EN_HW = ESTOP_OK & DRV_EN_MCU", group="safety")
C(S, "100nF", "+3V3", "GND", group="safety")
R(S, "10k", "DRV_EN_MCU", "GND", note="Reset sırasında sürücü kapalı", group="safety")
R(S, "10k", "EN_HW", "GND", group="safety")
for sig in ["AH", "AL", "BH", "BL", "CH", "CL"]:
    c(S, "U", "74xGxx:74LVC1G08", "74LVC1G08", SOT235,
      {"1": f"PWM_{sig}_M", "2": "EN_HW", "3": "GND", "4": f"PWM_{sig}", "5": "+3V3"},
      mpn="SN74LVC1G08DBVR", mfr="Texas Instruments", group="safety")
    C(S, "100nF", "+3V3", "GND", group="safety")

R(S, "1k", "LED_STATUS", "LED_ST_A", group="led")
c(S, "D", "Device:LED", "GREEN STATUS", LED0603, {"K": "GND", "A": "LED_ST_A"},
  mpn="LTST-C191KGKT", mfr="Lite-On", group="led")
R(S, "1k", "LED_FAULT", "LED_FL_A", group="led")
c(S, "D", "Device:LED", "RED FAULT", LED0603, {"K": "GND", "A": "LED_FL_A"},
  mpn="LTST-C191KRKT", mfr="Lite-On", group="led")

# =====================================================================
# 5) GİRİŞ / ÇIKIŞ
# =====================================================================
S = "io"
c(S, "F", "Device:Polyfuse", "500mA", "Fuse:Fuse_1206_3216Metric", {"1": "+5V", "2": "+5V_EXT"},
  mpn="0ZCJ0050AF2E", mfr="Bel Fuse", note="Harici 5 V çıkış koruması", group="f")
c(S, "J", "Connector_Generic:Conn_01x06", "HALL/TEMP", "Connector_JST:JST_PH_B6B-PH-K_1x06_P2.00mm_Vertical",
  {"1": "+5V_EXT", "2": "GND", "3": "HALL1_IN", "4": "HALL2_IN", "5": "HALL3_IN", "6": "MTEMP_IN"},
  mpn="B6B-PH-K-S", mfr="JST", group="hall")
for i in "123":
    R(S, "4.7k", "+3V3", f"HALL{i}_IN", group="hall")
    R(S, "1k", f"HALL{i}_IN", f"HALL{i}", group="hall")
    C(S, "1nF", f"HALL{i}", "GND", group="hall")
R(S, "10k", "+3.3VA", "MTEMP_IN", note="Motor NTC 10k pull-up", group="hall")
R(S, "1k", "MTEMP_IN", "TEMP_MOTOR", group="hall")
C(S, "100nF", "TEMP_MOTOR", "GND", group="hall")

c(S, "J", "Connector_Generic:Conn_01x05", "THROTTLE", "Connector_JST:JST_PH_B5B-PH-K_1x05_P2.00mm_Vertical",
  {"1": "+5V_EXT", "2": "GND", "3": "THR_IN", "4": "BRAKE_IN", "5": "AUX_IN_RAW"},
  mpn="B5B-PH-K-S", mfr="JST", note="Hall gaz (0-5 V), fren anahtarı, yardımcı giriş", group="thr")
R(S, "10k", "THR_IN", "THROTTLE", note="0-5 V -> 0-3.33 V", group="thr")
R(S, "20k", "THROTTLE", "GND", group="thr")
C(S, "100nF", "THROTTLE", "GND", group="thr")
R(S, "10k", "+3V3", "BRAKE_IN", group="thr")
R(S, "1k", "BRAKE_IN", "BRAKE", group="thr")
C(S, "100nF", "BRAKE", "GND", group="thr")
R(S, "10k", "+3V3", "AUX_IN_RAW", group="thr")
R(S, "1k", "AUX_IN_RAW", "AUX_IN", group="thr")
C(S, "100nF", "AUX_IN", "GND", group="thr")

c(S, "J", "Connector_Generic:Conn_01x03", "ESTOP", "Connector_JST:JST_PH_B3B-PH-K_1x03_P2.00mm_Vertical",
  {"1": "+5V_EXT", "2": "ESTOP_IN", "3": "GND"}, mpn="B3B-PH-K-S", mfr="JST",
  note="Pin1-Pin2 arası NC acil stop butonu veya otonom bilgisayardan 3.3-5 V enable. Açık devre = DUR", group="estop")
R(S, "10k", "ESTOP_IN", "ESTOP_OK", note="Seri akım sınırlama", group="estop")
R(S, "47k", "ESTOP_OK", "GND", note="Kablo koparsa DUR (fail-safe); 3.3 V girişte 2.7 V", group="estop")
c(S, "D", "Diode:BAT54S", "BAT54S", "Package_TO_SOT_SMD:SOT-23", {"A": "GND", "K": "+3V3", "COM": "ESTOP_OK"},
  mpn="BAT54S", mfr="Nexperia", note="5 V girişi ~3.6 V'a kıskaçlar (reset'te pin analog modda)", group="estop")
C(S, "100nF", "ESTOP_OK", "GND", group="estop")

c(S, "U", "Interface_CAN_LIN:TJA1051T-3", "TJA1051T/3", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
  {"TXD": "CAN_TX", "RXD": "CAN_RX", "VCC": "+5V", "VIO": "+3V3", "GND": "GND", "S": "GND",
   "CANH": "CANH", "CANL": "CANL"}, mpn="TJA1051T/3,118", mfr="NXP", group="can")
C(S, "100nF", "+5V", "GND", group="can")
C(S, "100nF", "+3V3", "GND", group="can")
R(S, "120R", "CANH", "CAN_TERM", group="can")
c(S, "JP", "Jumper:SolderJumper_2_Open", "CAN TERM", "Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm",
  {"A": "CAN_TERM", "B": "CANL"}, note="Hattın sonundaysa kapat", group="can")
c(S, "D", "Power_Protection:NUP2105L", "NUP2105L", "Package_TO_SOT_SMD:SOT-23",
  {"1": "CANH", "2": "CANL", "A": "GND"}, mpn="NUP2105LT1G", mfr="onsemi", note="CAN ESD koruması", group="can")
for _ in range(2):
    c(S, "J", "Connector_Generic:Conn_01x03", "CAN", "Connector_JST:JST_PH_B3B-PH-K_1x03_P2.00mm_Vertical",
      {"1": "CANH", "2": "CANL", "3": "GND"}, mpn="B3B-PH-K-S", mfr="JST",
      note="İki konnektör paralel: hat zincirleme geçer (otonom bilgisayar <-> sürücü <-> diğer düğümler)", group="can")

c(S, "J", "Connector_Generic:Conn_01x04", "UART", "Connector_JST:JST_PH_B4B-PH-K_1x04_P2.00mm_Vertical",
  {"1": "+5V_EXT", "2": "UART_TX_C", "3": "UART_RX_C", "4": "GND"}, mpn="B4B-PH-K-S", mfr="JST",
  note="Telemetri / Nextion ekran", group="uart")
R(S, "100R", "UART_TX", "UART_TX_C", group="uart")
R(S, "100R", "UART_RX_C", "UART_RX", group="uart")

c(S, "J", "Connector_Generic:Conn_01x04", "I2C", "Connector_JST:JST_PH_B4B-PH-K_1x04_P2.00mm_Vertical",
  {"1": "+3V3", "2": "GND", "3": "I2C_SCL", "4": "I2C_SDA"}, mpn="B4B-PH-K-S", mfr="JST",
  note="IMU / ek sensör", group="i2c")
R(S, "4.7k", "+3V3", "I2C_SCL", group="i2c")
R(S, "4.7k", "+3V3", "I2C_SDA", group="i2c")

c(S, "J", "Connector:USB_C_Receptacle_USB2.0_16P", "USB-C", "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",
  {"VBUS": "USB_VBUS", "CC1": "USB_CC1", "CC2": "USB_CC2", "D+": "USB_DP", "D-": "USB_DM",
   "GND": "GND", "SHIELD": "USB_SHLD", "SBU1": "NC", "SBU2": "NC"},
  mpn="TYPE-C-31-M-12", mfr="Korean Hroparts", note="VESC benzeri konfigürasyon / DFU", group="usb")
R(S, "5.1k", "USB_CC1", "GND", group="usb")
R(S, "5.1k", "USB_CC2", "GND", group="usb")
R(S, "1M", "USB_SHLD", "GND", group="usb")
C(S, "4.7nF", "USB_SHLD", "GND", group="usb")
c(S, "U", "Power_Protection:USBLC6-2SC6", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6",
  {"1": "USB_DM", "6": "USB_DM", "3": "USB_DP", "4": "USB_DP", "5": "USB_VBUS", "2": "GND"},
  mpn="USBLC6-2SC6", mfr="STMicroelectronics", group="usb")

for _ in range(4):
    c(S, "H", "Mechanical:MountingHole", "M3", "MountingHole:MountingHole_3.2mm_M3", {}, group="mech")
