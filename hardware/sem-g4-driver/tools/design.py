"""
SEM-G4 motor sürücü — devre tanımı (tek kaynak), rev 0.3.

Bu dosya şemanın kendisidir: her bileşen, değeri, footprint'i, üretici parça
numarası ve her pinin bağlandığı net burada tanımlanır. gen_sch.py bu tanımdan
KiCad şema dosyalarını üretir; gen_bom.py malzeme listesini çıkarır.

Pin anahtarları: önce pin numarası, eşleşmezse pin adı aranır (aynı adı taşıyan
tüm pinler aynı nete bağlanır). "NC" bağlantısız pin demektir.

rev 0.3 (2026-12): bütün parçalar yurt içinden (öncelik direnc.net) tedarik
edilebilecek şekilde seçildi. Ana değişiklikler: STM32F407VGT6, IRFB4110 (TO-220,
alüminyum baraya vidalı), IR2104S, 5 mΩ şönt + harici TLV9062 kuvvetlendiriciler,
LM393 ile donanım aşırı akım/gerilim kesmesi, XL7015 + MP1584 + AMS1117 besleme,
SN65HVD230 + SM712 CAN, 2.54 mm konnektörler, 0805 pasifler, 2 katman PCB.

rev 0.3.1 (2026-12): sürekli 20 A rms ve 40 A tepe için güçlendirme.
  - IR2104S -> IR2110S (2 A / 2 A, ayrı HIN/LIN, dead-time TIM1'de): SPICE'ta düşük eşikli
    (sıcak) MOSFET'lerde IR2104S kolunda kısmi kısa devre (shoot-through) görüldü.
  - Kapı: açılış 10R, kapanış 1N4148W + 2.2R (hızlı kapanış, Miller tutma).
  - RC snubber (2.2R + 2.2nF) artık takılı.
  - 74HC08 -> 74HC00: IR2110'un SD girişi aktif yüksek.
  - DC link 4x 470 uF / 100 V 16x31.5 mm.  Akım ölçüm kazancı 6.2 -> 4.7 (±66 A),
    donanım aşırı akım eşiği ~60 A.  Fan çıkışı (MCU kontrollü) ve baraya kablolu NTC girişi.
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
    ("mcu", "STM32F407 mikrodenetleyici"),
    ("io", "Sensör, haberleşme ve kullanıcı arayüzü"),
]

COMPONENTS = []  # filled by c()


def c(sheet, prefix, lib, value, fp, nets, mpn="", mfr="", note="", dnp=False, group=None):
    COMPONENTS.append(dict(sheet=sheet, prefix=prefix, lib=lib, value=value, fp=fp,
                           nets=nets, mpn=mpn, mfr=mfr, note=note, dnp=dnp, group=group))


# ----- footprint shortcuts (0805 varsayılan: yurt içi stok ve elle lehim kolaylığı) -----
R0805 = "Resistor_SMD:R_0805_2012Metric"
R1206 = "Resistor_SMD:R_1206_3216Metric"
R2512 = "Resistor_SMD:R_2512_6332Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
C1206 = "Capacitor_SMD:C_1206_3216Metric"
LED0805 = "LED_SMD:LED_0805_2012Metric"
M4PAD = "MountingHole:MountingHole_4.3mm_M4_Pad_Via"
NETTIE = "NetTie:NetTie-2_SMD_Pad0.5mm"
TP = "TestPoint:TestPoint_Pad_D1.5mm"
SOIC8 = "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm"
KK = "Connector_Molex:Molex_KK-254_AE-6410-%02dA_1x%02d_P2.54mm_Vertical"   # 2.54 mm "tunik"


def kk(n):
    return KK % (n, n)


def R(sheet, val, a, b, fp=R0805, mpn="", mfr="", note="", dnp=False, group=None):
    c(sheet, "R", "Device:R", val, fp, {"1": a, "2": b}, mpn=mpn, mfr=mfr, note=note, dnp=dnp, group=group)


def C(sheet, val, a, b, fp=C0805, mpn="", note="", dnp=False, group=None):
    c(sheet, "C", "Device:C", val, fp, {"1": a, "2": b}, mpn=mpn, note=note, dnp=dnp, group=group)


# =====================================================================
# 1) GÜÇ GİRİŞİ VE BESLEME ZİNCİRİ  (48 V -> 12 V -> 5 V -> 3.3 V)
# =====================================================================
S = "power"
c(S, "J", "Connector_Generic:Conn_01x01", "BATT+", M4PAD, {"1": "+BATT"},
  note="M4 kablo pabucu, 4 mm² (AWG12) kablo", group="in")
c(S, "J", "Connector_Generic:Conn_01x01", "BATT-", M4PAD, {"1": "GND"},
  note="M4 kablo pabucu, 4 mm² (AWG12) kablo", group="in")
c(S, "D", "Device:D_Zener", "SMBJ58A", "Diode_SMD:D_SMB", {"1": "+BATT", "2": "GND"},
  mpn="SMBJ58A", mfr="STMicroelectronics / Littelfuse",
  note="TVS, 58 V standoff, 600 W (13S tam dolu 54.6 V). Yoksa P6KE68A (THT) aynı yere", group="in")
for _ in range(4):
    c(S, "C", "Device:C_Polarized", "470uF 100V", "Capacitor_THT:CP_Radial_D16.0mm_P7.50mm",
      {"1": "+BATT", "2": "GND"}, mpn="470uF 100V 105C 16x31.5 mm",
      mfr="Yurt içi (Karaköy Elektronik, direnc.net); low-ESR seri tercih (Nichicon PW, Rubycon ZLH)",
      note="DC link. 20 A rms sürekli yükte kondansatör başına ~2.9 A ripple: fan havası kondansatörlere de değmeli",
      group="bulk")
C(S, "100nF 100V", "+BATT", "GND", group="bulk")

# XL7015 100 V buck: +BATT -> +12V (gate sürücü + 5 V zinciri)  [XLSEMI datasheet Rev 1.6]
c(S, "U", "SEM_G4:XL7015", "XL7015E1", "Package_TO_SOT_SMD:TO-252-5_TabPin3",
  {"VIN": "+BATT", "SW": "BUCK12_SW", "GND": "GND", "FB": "BUCK12_FB", "EN": "GND"},
  mpn="XL7015E1", mfr="XLSEMI", note="5-80 V (abs. 100 V) giriş, 0.8 A, 150 kHz. EN düşük = çalışır", group="b12")
C(S, "1uF 100V", "+BATT", "GND", fp=C1206, note="VIN dekuplaj, entegreye en yakın", group="b12")
c(S, "D", "Device:D_Schottky", "SS310", "Diode_SMD:D_SMC", {"K": "BUCK12_SW", "A": "GND"},
  mpn="SS310", mfr="MCC / Taiwan Semi", note="100 V 3 A Schottky (datasheet uygulama devresi)", group="b12")
c(S, "L", "Device:L", "100uH 1A", "Inductor_SMD:L_12x12mm_H8mm", {"1": "BUCK12_SW", "2": "+12V"},
  note="SMD güç bobini 12x12 mm, Isat >= 1 A", group="b12")
R(S, "24k", "+12V", "BUCK12_FB", note="Vout = 1.25 x (1 + 24k/2.7k) = 12.36 V", group="b12")
R(S, "2.7k", "BUCK12_FB", "GND", group="b12")
C(S, "33nF", "+12V", "BUCK12_FB", note="CFF (datasheet)", group="b12")
c(S, "C", "Device:C_Polarized", "100uF 25V", "Capacitor_SMD:CP_Elec_6.3x7.7",
  {"1": "+12V", "2": "GND"}, note="SMD elektrolitik", group="b12")
C(S, "10uF 25V", "+12V", "GND", fp=C1206, group="b12")

# MP1584EN: +12V -> +5V  [MPS datasheet: 5 V için L 15-22 uH, C 22 uF, R3 100k, C3 150 pF]
c(S, "U", "SEM_G4:MP1584", "MP1584EN", "Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.29x3mm",
  {"VIN": "+12V", "EN": "BUCK5_EN", "SW": "BUCK5_SW", "GND": "GND", "EP": "GND", "FB": "BUCK5_FB",
   "COMP": "BUCK5_COMP", "FREQ": "BUCK5_FREQ", "BST": "BUCK5_BST"},
  mpn="MP1584EN-LF-Z", mfr="MPS", note="28 V, 3 A buck", group="b5")
C(S, "10uF 25V", "+12V", "GND", fp=C1206, group="b5")
R(S, "100k", "+12V", "BUCK5_EN", group="b5")
R(S, "33k", "BUCK5_EN", "GND", note="EN ~3 V", group="b5")
R(S, "100k", "BUCK5_FREQ", "GND", note="RFREQ 100k -> ~900 kHz (datasheet)", group="b5")
R(S, "100k", "BUCK5_COMP", "BUCK5_CC", note="Kompanzasyon R3 (datasheet Tablo 3, 5 V)", group="b5")
C(S, "150pF", "BUCK5_CC", "GND", note="C3", group="b5")
C(S, "100nF", "BUCK5_BST", "BUCK5_SW", note="BST", group="b5")
c(S, "D", "Device:D_Schottky", "SS34", "Diode_SMD:D_SMA", {"K": "BUCK5_SW", "A": "GND"},
  mpn="SS34", mfr="MCC / Taiwan Semi", note="40 V 3 A Schottky", group="b5")
c(S, "L", "Device:L", "15uH 2A", "Inductor_SMD:L_7.3x7.3_H4.5", {"1": "BUCK5_SW", "2": "+5V"},
  note="SMD güç bobini 7x7 mm", group="b5")
R(S, "210k", "+5V", "BUCK5_FB", note="R1 = 50.25 x (5 - 0.8) = 211k (datasheet)", group="b5")
R(S, "40.2k", "BUCK5_FB", "GND", group="b5")
for _ in range(2):
    C(S, "22uF 10V", "+5V", "GND", fp=C1206, group="b5")

# AMS1117-3.3: +5V -> +3V3
c(S, "U", "Regulator_Linear:AMS1117-3.3", "AMS1117-3.3", "Package_TO_SOT_SMD:SOT-223-3_TabPin2",
  {"VI": "+5V", "VO": "+3V3", "GND": "GND"}, mpn="AMS1117-3.3", mfr="AMS",
  note="1 A LDO. Yoksa LM1117-3.3 aynı pin dizilimi", group="ldo")
C(S, "10uF 10V", "+5V", "GND", fp=C1206, group="ldo")
c(S, "C", "Device:C_Polarized", "22uF 10V tantal", "Capacitor_Tantalum_SMD:CP_EIA-3216-18_Kemet-A",
  {"1": "+3V3", "2": "GND"}, note="AMS1117 kararlılığı için ESR'li çıkış kondansatörü", group="ldo")
c(S, "FB", "Device:FerriteBead_Small", "600R@100MHz", "Inductor_SMD:L_0805_2012Metric",
  {"1": "+3V3", "2": "+3.3VA"}, note="Analog besleme filtresi", group="ldo")
C(S, "1uF", "+3.3VA", "GND", group="ldo")
C(S, "100nF", "+3.3VA", "GND", group="ldo")
R(S, "1k", "+3V3", "LED_PWR", group="ldo")
c(S, "D", "Device:LED", "YEŞİL PWR", LED0805, {"K": "GND", "A": "LED_PWR"}, group="ldo")

for net in ["+BATT", "GND", "+12V", "+5V", "+3V3", "+3.3VA"]:
    c(S, "#FLG", "power:PWR_FLAG", "PWR_FLAG", "", {"1": net}, group="flags")
for net in ["+BATT", "+12V", "+5V", "+3V3", "GND"]:
    c(S, "TP", "Connector:TestPoint", net, TP, {"1": net}, group="tp")

# =====================================================================
# 2) ÜÇ FAZLI GÜÇ KATI  (her faz: IR2110S + 2x IRFB4110 + 5 mΩ şönt)
#    IR2110S: HIN = üst FET, LIN = alt FET (TIM1 CHx / CHxN, dead-time 400 ns TIM1'de).
#    SD yüksek = iki çıkış da kapalı (donanım güvenlik zinciri SD_HW buraya gelir).
#    Kapı: açılış 10R; kapanış 1N4148W + 2.2R paralel yol (hızlı kapanış, Miller tutma).
# =====================================================================
S = "bridge"
for ph in "ABC":
    g = "ph" + ph
    c(S, "U", "SEM_G4:IR2110S", "IR2110S", "Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm",
      {"VDD": "+3V3", "HIN": f"PWM_{ph}", "SD": "SD_HW", "LIN": f"PWMN_{ph}", "VSS": "GND",
       "VB": f"HB_{ph}", "HO": f"HO_{ph}", "VS": f"SW_{ph}", "VCC": "+12V", "LO": f"LO_{ph}", "COM": "GND",
       "NC": "NC"},
      mpn="IR2110STRPBF", mfr="Infineon", note="Yüksek/alçak taraf sürücü, 2 A / 2 A, VDD = 3.3 V lojik (direnc.net stokta)",
      group=g)
    R(S, "10k", f"PWM_{ph}", "GND", note="MCU reset/boot sırasında üst FET kapalı", group=g)
    R(S, "10k", f"PWMN_{ph}", "GND", note="MCU reset/boot sırasında alt FET kapalı", group=g)
    C(S, "1uF 25V", "+12V", "GND", group=g)
    C(S, "100nF", "+12V", "GND", group=g)
    C(S, "100nF", "+3V3", "GND", note="VDD (lojik besleme)", group=g)
    c(S, "D", "Device:D", "ES1D", "Diode_SMD:D_SMA", {"K": f"HB_{ph}", "A": "+12V"},
      mpn="ES1D", mfr="Vishay", note="Bootstrap diyot, 200 V 1 A hızlı (yoksa US1M)", group=g)
    C(S, "2.2uF 25V", f"HB_{ph}", f"SW_{ph}", note="Bootstrap: Qg 150 nC; 12 V'ta ~1.2 uF efektif -> 0.13 V düşüş", group=g)
    R(S, "10R", f"HO_{ph}", f"G_{ph}H", note="Açılış gate direnci", group=g)
    c(S, "D", "Device:D", "1N4148W", "Diode_SMD:D_SOD-123", {"A": f"G_{ph}H", "K": f"GOFF_{ph}H"},
      mpn="1N4148W", note="Kapanış yolu (hızlı kapanış)", group=g)
    R(S, "2.2R", f"GOFF_{ph}H", f"HO_{ph}", group=g)
    R(S, "10R", f"LO_{ph}", f"G_{ph}L", group=g)
    c(S, "D", "Device:D", "1N4148W", "Diode_SMD:D_SOD-123", {"A": f"G_{ph}L", "K": f"GOFF_{ph}L"},
      mpn="1N4148W", group=g)
    R(S, "2.2R", f"GOFF_{ph}L", f"LO_{ph}", group=g)
    R(S, "10k", f"G_{ph}H", f"SW_{ph}", group=g)
    R(S, "10k", f"G_{ph}L", f"SRC_{ph}", group=g)
    c(S, "Q", "Device:Q_NMOS_GDS", "IRFB4110PBF", "Package_TO_SOT_THT:TO-220-3_Vertical",
      {"D": "+BATT", "G": f"G_{ph}H", "S": f"SW_{ph}"},
      mpn="IRFB4110PBF", mfr="Infineon", note="100 V, 3.7 mΩ, TO-220; alüminyum baraya izoleli vidalanır", group=g)
    c(S, "Q", "Device:Q_NMOS_GDS", "IRFB4110PBF", "Package_TO_SOT_THT:TO-220-3_Vertical",
      {"D": f"SW_{ph}", "G": f"G_{ph}L", "S": f"SRC_{ph}"},
      mpn="IRFB4110PBF", mfr="Infineon", group=g)
    R(S, "5mR 3W", f"SRC_{ph}", "GND", fp=R2512, mpn="5mR 2512 %1 3W", mfr="Isabellenhütte (direnc.net)",
      note="Akım şöntü", group=g)
    c(S, "NT", "Device:NetTie_2", "NetTie", NETTIE, {"1": f"SRC_{ph}", "2": f"SH{ph}_P"},
      note="Kelvin ölçüm, şönt pedinden", group=g)
    c(S, "NT", "Device:NetTie_2", "NetTie", NETTIE, {"1": "GND", "2": f"SH{ph}_N"},
      note="Kelvin ölçüm, şönt pedinden", group=g)
    for _ in range(2):
        C(S, "1uF 100V", "+BATT", "GND", fp=C1206, note="Köprüye en yakın dekuplaj (X7R)", group=g)
    R(S, "2.2R", f"SW_{ph}", f"SNB_{ph}", fp=R1206, note="RC snubber, takılı (SPICE: Vds tepe 95 V -> 73 V); ~0.13 W", group=g)
    C(S, "2.2nF 100V", f"SNB_{ph}", f"SRC_{ph}", fp=C1206, note="C0G veya X7R", group=g)
    c(S, "J", "Connector_Generic:Conn_01x01", f"PHASE_{ph}", M4PAD, {"1": f"SW_{ph}"},
      note="M4 kablo pabucu, motor fazı", group=g)

# =====================================================================
# 3) ÖLÇÜM  (harici TLV9062 fark kuvvetlendiricisi G = 4.7; LM393 donanım kesmesi)
#    5 mΩ x 4.7 = 23.5 mV/A;  ±66 A -> 1.65 V ± 1.55 V  (rev 0.3.1: 40 A tepe akım için)
# =====================================================================
S = "sense"
OPAMP = "Amplifier_Operational:TLV9062"
for ph in "ABC":
    g = "is" + ph
    R(S, "1k", f"SH{ph}_P", f"IS{ph}_P", note="%1 (0.1% bulunursa daha iyi CMRR)", group=g)
    R(S, "4.7k", f"IS{ph}_P", "VREF_IS", note="G = 4.7k/1k (%1)", group=g)
    R(S, "1k", f"SH{ph}_N", f"IS{ph}_N", group=g)
    R(S, "4.7k", f"IS{ph}_N", f"IS{ph}_OUT", group=g)
    C(S, "1nF", f"IS{ph}_P", f"IS{ph}_N", note="Fark filtresi ~80 kHz", group=g)
    C(S, "47pF", f"IS{ph}_N", f"IS{ph}_OUT", note="~720 kHz", group=g)
c(S, "U", OPAMP, "TLV9062IDR", SOIC8,
  {"3": "ISA_P", "2": "ISA_N", "1": "ISA_OUT", "5": "ISB_P", "6": "ISB_N", "7": "ISB_OUT",
   "8": "+3.3VA", "4": "GND"}, mpn="TLV9062IDR", mfr="Texas Instruments", note="10 MHz RRIO, faz A ve B", group="amp")
c(S, "U", OPAMP, "TLV9062IDR", SOIC8,
  {"3": "ISC_P", "2": "ISC_N", "1": "ISC_OUT", "5": "VREF_DIV", "6": "VREF_IS", "7": "VREF_IS",
   "8": "+3.3VA", "4": "GND"}, mpn="TLV9062IDR", mfr="Texas Instruments",
  note="Faz C + 1.65 V referans tamponu", group="amp")
for _ in range(2):
    C(S, "100nF", "+3.3VA", "GND", group="amp")
R(S, "10k", "+3.3VA", "VREF_DIV", group="amp")
R(S, "10k", "VREF_DIV", "GND", group="amp")
C(S, "100nF", "VREF_DIV", "GND", group="amp")

# Donanım koruması: LM393 açık-kollektör çıkışları OCP_N'de birleşir (wired-OR, aktif düşük).
#   akım > ~60 A (IS_OUT > 3.05 V) veya bara > ~57.5 V  ->  OCP_N = 0  ->  sürücüler kapanır (SD_HW)
#   ve TIM1 break (BRK_N).  (rev 0.3.1: sürücüler SD_HW ile kapanır) LM393 giriş ortak mod aralığı VCC-1.5 V olduğu için 5 V ile beslenir.
CMP = "Comparator:LM393"
c(S, "U", CMP, "LM393", SOIC8,
  {"2": "ISA_OUT", "3": "OCP_TH", "1": "OCP_N", "6": "ISB_OUT", "5": "OCP_TH", "7": "OCP_N",
   "8": "+5V", "4": "GND"}, mpn="LM393DT", mfr="STMicroelectronics", note="Faz A, B aşırı akım", group="ocp")
c(S, "U", CMP, "LM393", SOIC8,
  {"2": "ISC_OUT", "3": "OCP_TH", "1": "OCP_N", "6": "VBUS_SENSE", "5": "OV_TH", "7": "OCP_N",
   "8": "+5V", "4": "GND"}, mpn="LM393DT", mfr="STMicroelectronics", note="Faz C aşırı akım + bara aşırı gerilim", group="ocp")
for _ in range(2):
    C(S, "100nF", "+5V", "GND", group="ocp")
R(S, "1k", "+3.3VA", "OCP_TH", note="3.3 x 12/13 = 3.05 V -> (3.05-1.65)/0.0235 = 59.6 A", group="ocp")
R(S, "12k", "OCP_TH", "GND", group="ocp")
C(S, "100nF", "OCP_TH", "GND", group="ocp")
R(S, "1.5k", "+3.3VA", "OV_TH", note="3.3 x 8.2/9.7 = 2.79 V -> 2.79 x 20.6 = 57.5 V", group="ocp")
R(S, "8.2k", "OV_TH", "GND", group="ocp")
C(S, "100nF", "OV_TH", "GND", group="ocp")
R(S, "10k", "+3V3", "OCP_N", note="Açık-kollektör pull-up", group="ocp")
C(S, "100pF", "OCP_N", "GND", note="~1 µs filtre (anahtarlama sivrilerine karşı)", group="ocp")

g = "vbus"
R(S, "100k", "+BATT", "VBUS_SENSE", group=g)
R(S, "5.1k", "VBUS_SENSE", "GND", group=g)
C(S, "10nF", "VBUS_SENSE", "GND", group=g)
for ph in "ABC":
    R(S, "100k", f"SW_{ph}", f"V{ph}_SENSE", group="v" + ph)
    R(S, "5.1k", f"V{ph}_SENSE", "GND", group="v" + ph)
    C(S, "1nF", f"V{ph}_SENSE", "GND", group="v" + ph)
g = "ntc"
R(S, "10k", "+3.3VA", "TEMP_FET", group=g)
c(S, "TH", "Device:Thermistor_NTC", "10k B3950", R0805, {"1": "TEMP_FET", "2": "GND"},
  note="Yedek: kart üstü NTC (bara sıcaklığını geç görür). Varsayılan kablolu bara NTC'si", dnp=True, group=g)
c(S, "J", "Connector_Generic:Conn_01x02", "NTC BAR", kk(2), {"1": "TEMP_FET", "2": "GND"},
  mpn="2 pin 2.54 mm tunik erkek, dik",
  note="10k B3950 vidalı (M3 halka) NTC, bir MOSFET vidasının altına. Takılı değilse firmware sürmez (sensör açık hatası)",
  group=g)
C(S, "100nF", "TEMP_FET", "GND", group=g)

# =====================================================================
# 4) MCU  STM32F407VGT6 (LQFP-100)
# =====================================================================
S = "mcu"
from kilib import get_symbol as _gs, pins as _pins  # noqa: E402

mcu = {
    "VBAT": "+3V3", "VDD": "+3V3", "VSS": "GND", "VSSA": "GND", "VREF+": "+3.3VA", "VDDA": "+3.3VA",
    "VCAP_1": "VCAP1", "VCAP_2": "VCAP2",
    "PH0": "OSC_IN", "PH1": "OSC_OUT", "NRST": "NRST", "BOOT0": "BOOT0",
    # ADC (ADC123 üçlü enjekte: üç faz akımı aynı anda örneklenir)
    "PC0": "ISA_OUT", "PC1": "ISB_OUT", "PC2": "ISC_OUT",          # ADC123_IN10..12
    "PC3": "VA_SENSE", "PA0": "VB_SENSE", "PA1": "VC_SENSE",       # ADC123_IN13, IN0, IN1
    "PA4": "VBUS_SENSE", "PA5": "TEMP_FET", "PA6": "TEMP_MOTOR",   # ADC12_IN4..6
    "PA7": "THROTTLE", "PB0": "VREF_IS",                            # ADC12_IN7, IN8
    # TIM1: CH1..3 (IR2110 HIN) + CH1N..3N (LIN, AF1 PE8/PE10/PE12) + break
    "PA8": "PWM_A", "PA9": "PWM_B", "PA10": "PWM_C", "PB12": "BRK_N",
    "PE8": "PWMN_A", "PE10": "PWMN_B", "PE12": "PWMN_C",
    "PD15": "FAN_PWM",                                              # TIM4_CH4
    "PB13": "ESTOP_OK", "PB14": "OCP_N", "PD14": "DRV_EN_MCU",
    # hall: TIM3_CH1..3
    "PC6": "HALL1", "PC7": "HALL2", "PC8": "HALL3", "PC9": "BRAKE", "PC10": "AUX_IN",
    "PB10": "UART_TX", "PB11": "UART_RX",                           # USART3 (araç kartı)
    "PB8": "CAN_RX", "PB9": "CAN_TX",                               # CAN1
    "PB6": "I2C_SCL", "PB7": "I2C_SDA",                             # I2C1
    "PA13": "SWDIO", "PA14": "SWCLK",
    "PD12": "LED_STATUS", "PD13": "LED_FAULT",
}
for _p in _pins(_gs("MCU_ST_STM32F4:STM32F407VGTx")):
    if _p["number"] not in mcu and _p["name"] not in mcu:
        mcu[_p["number"]] = "NC"
c(S, "U", "MCU_ST_STM32F4:STM32F407VGTx", "STM32F407VGT6", "Package_QFP:LQFP-100_14x14mm_P0.5mm",
  mcu, mpn="STM32F407VGT6", mfr="STMicroelectronics",
  note="168 MHz Cortex-M4F, CAN, 3 ADC (direnc.net stokta)", group="mcu")
for _ in range(6):
    C(S, "100nF", "+3V3", "GND", note="Her VDD pinine bir tane", group="dec")
C(S, "4.7uF", "+3V3", "GND", group="dec")
C(S, "100nF", "+3V3", "GND", note="VBAT pini", group="dec")
C(S, "2.2uF", "VCAP1", "GND", note="VCAP_1 (düşük ESR seramik)", group="dec")
C(S, "2.2uF", "VCAP2", "GND", note="VCAP_2", group="dec")
C(S, "1uF", "+3.3VA", "GND", note="VDDA", group="deca")
C(S, "100nF", "+3.3VA", "GND", note="VDDA", group="deca")
C(S, "1uF", "+3.3VA", "GND", note="VREF+", group="deca")
C(S, "100nF", "+3.3VA", "GND", note="VREF+", group="deca")
c(S, "Y", "Device:Crystal", "8MHz", "Crystal:Crystal_SMD_5032-2Pin_5.0x3.2mm",
  {"1": "OSC_IN", "2": "OSC_OUT"}, mpn="8 MHz SMD 5032, CL 18-20 pF",
  note="MCU'nun PH0/PH1 pinlerine en kısa yoldan", group="clk")
C(S, "20pF", "OSC_IN", "GND", group="clk")
C(S, "20pF", "OSC_OUT", "GND", group="clk")
C(S, "100nF", "NRST", "GND", group="rst")
c(S, "SW", "Switch:SW_Push", "RESET", "Button_Switch_THT:SW_PUSH_6mm", {"1": "NRST", "2": "GND"},
  note="6x6 mm tact buton", group="rst")
R(S, "10k", "BOOT0", "GND", note="BOOT0 = 0: her zaman flash'tan açılır (yükleme SWD ile)", group="rst")
c(S, "J", "Connector_Generic:Conn_01x05", "SWD", "Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical",
  {"1": "+3V3", "2": "SWDIO", "3": "SWCLK", "4": "GND", "5": "NRST"},
  note="ST-Link V2 (2.54 mm dişi-dişi jumper kablolarla); kart kenarında", group="swd")

# --- Donanım enable / acil durdurma / aşırı akım (74HC00, dörtlü NAND) ---
#   BRK    = NAND(ESTOP_OK, OCP_N)      arıza = 1
#   BRK_N  = NAND(BRK, BRK)             -> TIM1 break (aktif düşük, yazılım PWM'i kilitler)
#   SD_HW  = NAND(BRK_N, DRV_EN_MCU)    -> üç IR2110'un SD girişi (1 = kapalı, yazılımdan bağımsız)
c(S, "U", "74xx:74LS00", "74HC00", "Package_SO:SOIC-14_3.9x8.7mm_P1.27mm",
  {"1": "ESTOP_OK", "2": "OCP_N", "3": "BRK", "4": "BRK", "5": "BRK", "6": "BRK_N",
   "9": "BRK_N", "10": "DRV_EN_MCU", "8": "SD_HW", "12": "GND", "13": "GND", "11": "NC", "14": "+3V3", "7": "GND"},
  mpn="74HC00D", mfr="Nexperia / TI", note="Dörtlü NAND; 3 kapı kullanılıyor, boştakinin girişleri GND",
  group="safety")
C(S, "100nF", "+3V3", "GND", group="safety")
R(S, "10k", "DRV_EN_MCU", "GND", note="Reset sırasında DRV_EN = 0 -> SD_HW = 1 (sürücü kapalı)", group="safety")
R(S, "10k", "+3V3", "SD_HW", note="Kapı çıkışı her zaman sürülü; ek güvenlik", group="safety")

R(S, "1k", "LED_STATUS", "LED_ST_A", group="led")
c(S, "D", "Device:LED", "YEŞİL RUN", LED0805, {"K": "GND", "A": "LED_ST_A"}, group="led")
R(S, "1k", "LED_FAULT", "LED_FL_A", group="led")
c(S, "D", "Device:LED", "KIRMIZI FAULT", LED0805, {"K": "GND", "A": "LED_FL_A"}, group="led")

# =====================================================================
# 5) GİRİŞ / ÇIKIŞ  (2.54 mm "tunik" konnektörler)
# =====================================================================
S = "io"
c(S, "F", "Device:Polyfuse", "500mA", "Fuse:Fuse_1206_3216Metric", {"1": "+5V", "2": "+5V_EXT"},
  note="1206 PTC sigorta 0.5 A, harici 5 V çıkış koruması", group="f")
c(S, "J", "Connector_Generic:Conn_01x06", "HALL/TEMP", kk(6),
  {"1": "+5V_EXT", "2": "GND", "3": "HALL1_IN", "4": "HALL2_IN", "5": "HALL3_IN", "6": "MTEMP_IN"},
  mpn="6 pin 2.54 mm tunik erkek, dik", group="hall")
for i in "123":
    R(S, "4.7k", "+3V3", f"HALL{i}_IN", group="hall")
    R(S, "1k", f"HALL{i}_IN", f"HALL{i}", group="hall")
    C(S, "1nF", f"HALL{i}", "GND", group="hall")
R(S, "10k", "+3.3VA", "MTEMP_IN", note="Motor NTC 10k pull-up", group="hall")
R(S, "1k", "MTEMP_IN", "TEMP_MOTOR", group="hall")
C(S, "100nF", "TEMP_MOTOR", "GND", group="hall")

c(S, "J", "Connector_Generic:Conn_01x05", "THROTTLE", kk(5),
  {"1": "+5V_EXT", "2": "GND", "3": "THR_IN", "4": "BRAKE_IN", "5": "AUX_IN_RAW"},
  mpn="5 pin 2.54 mm tunik erkek, dik", note="Hall gaz (0-5 V), fren anahtarı, yardımcı giriş", group="thr")
R(S, "10k", "THR_IN", "THROTTLE", note="0-5 V -> 0-3.33 V", group="thr")
R(S, "20k", "THROTTLE", "GND", group="thr")
C(S, "100nF", "THROTTLE", "GND", group="thr")
R(S, "10k", "+3V3", "BRAKE_IN", group="thr")
R(S, "1k", "BRAKE_IN", "BRAKE", group="thr")
C(S, "100nF", "BRAKE", "GND", group="thr")
R(S, "10k", "+3V3", "AUX_IN_RAW", group="thr")
R(S, "1k", "AUX_IN_RAW", "AUX_IN", group="thr")
C(S, "100nF", "AUX_IN", "GND", group="thr")

c(S, "J", "Connector_Generic:Conn_01x03", "ESTOP", kk(3),
  {"1": "+5V_EXT", "2": "ESTOP_IN", "3": "GND"}, mpn="3 pin 2.54 mm tunik erkek, dik",
  note="Pin1-Pin2 arası NC acil stop butonu veya otonom bilgisayardan 3.3-5 V enable. Açık devre = DUR", group="estop")
R(S, "10k", "ESTOP_IN", "ESTOP_OK", note="Seri akım sınırlama", group="estop")
R(S, "47k", "ESTOP_OK", "GND", note="Kablo koparsa DUR (fail-safe); 3.3 V girişte 2.7 V", group="estop")
c(S, "D", "Diode:BAT54S", "BAT54S", "Package_TO_SOT_SMD:SOT-23", {"A": "GND", "K": "+3V3", "COM": "ESTOP_OK"},
  mpn="BAT54S", mfr="Nexperia", note="5 V girişi ~3.6 V'a kıskaçlar", group="estop")
C(S, "100nF", "ESTOP_OK", "GND", group="estop")

c(S, "U", "Interface_CAN_LIN:SN65HVD230", "SN65HVD230DR", SOIC8,
  {"D": "CAN_TX", "R": "CAN_RX", "VCC": "+3V3", "GND": "GND", "Rs": "GND", "Vref": "NC",
   "CANH": "CANH", "CANL": "CANL"}, mpn="SN65HVD230DR", mfr="Texas Instruments",
  note="3.3 V CAN, 1 Mbit/s. Rs = GND: yüksek hız modu. Yoksa TJA1042T (5 V) kullanılabilir", group="can")
C(S, "100nF", "+3V3", "GND", group="can")
R(S, "120R", "CANH", "CAN_TERM", group="can")
c(S, "JP", "Jumper:SolderJumper_2_Open", "CAN TERM", "Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm",
  {"A": "CAN_TERM", "B": "CANL"}, note="Hattın sonundaysa kapat", group="can")
c(S, "D", "Diode:SM712_SOT23", "SM712", "Package_TO_SOT_SMD:SOT-23",
  {"A1": "CANH", "A2": "CANL", "common": "GND"}, mpn="SM712-02HTG", mfr="Semtech",
  note="CAN hattı ESD/darbe koruması (-7/+12 V), direnc.net'te stokta", group="can")
for _ in range(2):
    c(S, "J", "Connector_Generic:Conn_01x03", "CAN", kk(3),
      {"1": "CANH", "2": "CANL", "3": "GND"}, mpn="3 pin 2.54 mm tunik erkek, dik",
      note="İki konnektör paralel: hat zincirleme geçer (otonom bilgisayar <-> sürücü <-> diğer düğümler)", group="can")

c(S, "J", "Connector_Generic:Conn_01x04", "UART", kk(4),
  {"1": "+5V_EXT", "2": "UART_TX_C", "3": "UART_RX_C", "4": "GND"}, mpn="4 pin 2.54 mm tunik erkek, dik",
  note="Araç STM32F kartı / telemetri", group="uart")
R(S, "100R", "UART_TX", "UART_TX_C", group="uart")
R(S, "100R", "UART_RX_C", "UART_RX", group="uart")

c(S, "J", "Connector_Generic:Conn_01x04", "I2C", kk(4),
  {"1": "+3V3", "2": "GND", "3": "I2C_SCL", "4": "I2C_SDA"}, mpn="4 pin 2.54 mm tunik erkek, dik",
  note="IMU / ek sensör", group="i2c")
R(S, "4.7k", "+3V3", "I2C_SCL", group="i2c")
R(S, "4.7k", "+3V3", "I2C_SDA", group="i2c")

# Soğutma fanı (12 V, <= 0.2 A): MCU sıcaklığa göre açar.  XL7015 bütçesi: ~0.15 A + fan 0.2 A < 0.4 A
c(S, "J", "Connector_Generic:Conn_01x02", "FAN 12V", kk(2), {"1": "+12V", "2": "FAN_N"},
  mpn="2 pin 2.54 mm tunik erkek, dik", note="40-50 mm 12 V fan, en fazla 0.2 A; baraya ve DC link kondansatörlerine üflemeli",
  group="fan")
c(S, "Q", "Device:Q_NMOS_GSD", "AO3400A", "Package_TO_SOT_SMD:SOT-23", {"G": "FAN_G", "S": "GND", "D": "FAN_N"},
  mpn="AO3400A", mfr="Alpha & Omega", note="30 V 5.7 A, 2.5 V kapı (3.3 V ile tam iletim)", group="fan")
R(S, "100R", "FAN_PWM", "FAN_G", group="fan")
R(S, "100k", "FAN_G", "GND", note="Reset sırasında fan kapalı", group="fan")
c(S, "D", "Device:D", "1N4148W", "Diode_SMD:D_SOD-123", {"A": "FAN_N", "K": "+12V"},
  mpn="1N4148W", note="Fan bobini serbest geçiş diyodu", group="fan")

for _ in range(4):
    c(S, "H", "Mechanical:MountingHole", "M3", "MountingHole:MountingHole_3.2mm_M3", {}, group="mech")
for _ in range(2):
    c(S, "H", "Mechanical:MountingHole", "M3 BAR", "MountingHole:MountingHole_3.2mm_M3", {},
      note="Alüminyum L soğutucu baranın karta vidalanması", group="mech")

# Hata ayıklama test noktaları (rev 0.3.1, dış inceleme önerisi): osiloskop / multimetre ucuyla
# ölçülecek sinyaller.  Her biri kartta kendi netinin yakınına yerleştirilir (gen_pcb.py, "dtp").
# Hall, gaz, UART, CAN ve NTC sinyalleri konnektör pinlerinden ölçülebildiği için ayrıca konmadı.
# PWM hatları da konmadı: MCU çevresine konan 6 test noktası LQFP-100 fan-out'unu tıkayıp 21 bağlantıyı
# yönlendirilemez bıraktı; PWM'ler IR2110S'nin HIN / LIN pinlerinden (SOIC-16W, 1.27 mm) prob ile ölçülür.
DEBUG_TP = ["ISA_OUT", "ISB_OUT", "ISC_OUT", "VREF_IS", "OCP_N", "SD_HW", "ESTOP_OK",
            "VBUS_SENSE", "+3.3VA", "GND", "GND"]
for net in DEBUG_TP:
    c(S, "TP", "Connector:TestPoint", net, TP, {"1": net}, note="Hata ayıklama test noktası", group="dtp")
