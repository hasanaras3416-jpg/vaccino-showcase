"""Cost workbook (xlsx) from the BOM.  Usage: python3 gen_cost.py ../bom/BOM.csv OUT.xlsx

rev 0.3: every part is chosen to be bought in Turkey (mainly direnc.net).  Prices found on
direnc.net (2026-12) are converted at the sheet's TL/USD rate; the others are estimates.
Prices change: enter real quotes in "Gerçek teklif". Column "Gerçek teklif"
lets the team enter real quotes; every total is a formula and updates.
"""
import csv, sys
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.comments import Comment
from openpyxl.utils import get_column_letter

# (value or MPN match) -> (unit USD estimate, note)
PRICE_BY_MPN = {
    # rev 0.3 — yurt içi (direnc.net) fiyatları: KDV dahil TL / 42 TL/USD; diğerleri tahmin
    "STM32F407VGT6": 8.89, "IR2104STRPBF": 1.31, "IRFB4110PBF": 1.80, "TLV9062IDR": 1.20,
    "LM393DT": 0.10, "74HC08D": 0.22, "SN65HVD230DR": 3.33, "SM712-02HTG": 0.40,
    "XL7015E1": 0.80, "MP1584EN-LF-Z": 1.18, "AMS1117-3.3": 0.09, "ES1D": 0.15, "SMBJ58A": 0.25,
    "SS310": 0.20, "SS34": 0.10, "BAT54S": 0.05, "5mR 2512 %1 3W": 1.00,
    "220uF 100V 13x21 mm": 0.45, "8 MHz SMD 5032, CL 18-20 pF": 0.25,
    # rev 0.3.1 additions (direnc.net / Karaköy, KDV dahil TL / 42; 470 uF: genel seri, low-ESR ~2 USD)
    "IR2110STRPBF": 0.95, "74HC00D": 0.22, "AO3400A": 0.05, "1N4148W": 0.02,
    "470uF 100V 105C 16x31.5 mm": 0.80, "2 pin 2.54 mm tunik erkek, dik": 0.02,
    "3 pin 2.54 mm tunik erkek, dik": 0.03, "4 pin 2.54 mm tunik erkek, dik": 0.04,
    "5 pin 2.54 mm tunik erkek, dik": 0.05, "6 pin 2.54 mm tunik erkek, dik": 0.06,
}
PRICE_BY_VALUE = {"100uH 1A": 0.60, "15uH 2A": 0.30, "100uF 25V": 0.10, "22uF 10V tantal": 0.15,
                  "600R@100MHz": 0.05, "500mA": 0.10, "RESET": 0.05}
FREE = {"Net tie (PCB içi)", "Test noktası", "Montaj deliği", "Lehim köprüsü"}


def generic_price(cat, value, fp):
    if cat == "Direnç":
        if "0.1%" in value:
            return 0.15
        if fp.startswith("R_1206"):
            return 0.02
        if fp.startswith("R_0805"):
            return 0.01
        return 0.005
    if cat == "Kapasitör":
        if fp.startswith("C_1206"):
            return 0.06
        if fp.startswith("C_0805"):
            return 0.02
        return 0.01
    if value == "SWD":
        return 0.05
    if cat == "Konnektör / ped":
        return 0.0
    return 0.10


ARIAL = "Arial"
H_FILL = PatternFill("solid", start_color="1F2937")
IN_FILL = PatternFill("solid", start_color="FFFF00")
SUB_FILL = PatternFill("solid", start_color="E5E7EB")
BLUE = Font(name=ARIAL, color="0000FF")
BLACK = Font(name=ARIAL)
BOLD = Font(name=ARIAL, bold=True)
GREEN = Font(name=ARIAL, color="008000")
HDR = Font(name=ARIAL, bold=True, color="FFFFFF")
thin = Side(style="thin", color="BFBFBF")
BOX = Border(left=thin, right=thin, top=thin, bottom=thin)
USD = '$#,##0.00;($#,##0.00);"-"'
TRY = '#,##0" ₺";(#,##0" ₺");"-"'


def header(ws, row, cols):
    for i, h in enumerate(cols, 1):
        c = ws.cell(row=row, column=i, value=h)
        c.font, c.fill, c.border = HDR, H_FILL, BOX
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")


def main(bom_csv, out):
    rows = list(csv.DictReader(open(bom_csv, encoding="utf-8")))
    wb = Workbook()

    # ---------------- Özet ----------------
    s = wb.active
    s.title = "Özet"
    s["A1"] = "SEM-G4 48 V / 1 kW Motor Sürücü — Maliyet Özeti (rev 0.3.1)"
    s["A1"].font = Font(name=ARIAL, bold=True, size=14)
    s["A2"] = "Sarı hücreler girdi: kart adedi, yedek oranı, döviz kuru. Diğer hücreler formül."
    s["A2"].font = Font(name=ARIAL, italic=True, color="555555")
    inputs = [("Üretilecek kart adedi", 5, "0", "İlk prototip partisi"),
              ("Yedek parça oranı", 0.10, "0.0%", "Lehim hatası, kayıp ve bring-up sırasında yanan parçalar için"),
              ("Döviz kuru (₺ / USD)", 42.0, '0.00" ₺"', "VARSAYIM: güncel kurla değiştirin")]
    for i, (k, v, fmt, note) in enumerate(inputs):
        r = 4 + i
        s.cell(row=r, column=1, value=k).font = BOLD
        c = s.cell(row=r, column=2, value=v)
        c.font, c.fill, c.number_format, c.border = BLUE, IN_FILL, fmt, BOX
        s.cell(row=r, column=3, value=note).font = Font(name=ARIAL, italic=True, color="555555")
    s["B6"].comment = Comment("Varsayım: 1 USD = 42 ₺. Sipariş günündeki kurla güncelleyin.", "Claude")

    header(s, 9, ["Kalem", "Kart başı (USD)", "Toplam (USD)", "Toplam (₺)", "Kaynak"])
    lines = [
        ("Elektronik bileşenler", "='BOM Fiyat'!J{tot}", "='BOM Fiyat'!L{tot}", "BOM Fiyat sayfası (yedek dahil sipariş)"),
        ("PCB üretimi + SMT montaj", "=C11/$B$4", "='PCB ve Montaj'!E{pcbtot}", "PCB ve Montaj sayfası"),
        ("Mekanik / kablo / ısı", "=C12/$B$4", "='Ek Malzeme'!E{extot}", "Ek Malzeme sayfası"),
    ]
    for i, (k, f1, f2, src) in enumerate(lines):
        r = 10 + i
        s.cell(row=r, column=1, value=k).font = BLACK
        s.cell(row=r, column=5, value=src).font = Font(name=ARIAL, color="555555")
    s.cell(row=13, column=1, value="GENEL TOPLAM").font = BOLD
    for r in range(9, 14):
        for col in range(1, 6):
            s.cell(row=r, column=col).border = BOX
    s.column_dimensions["A"].width = 30
    s.column_dimensions["B"].width = 18
    s.column_dimensions["C"].width = 18
    s.column_dimensions["D"].width = 18
    s.column_dimensions["E"].width = 44
    s["A15"] = "Not: Birim fiyatlar tahminidir (10-50 adet fiyat kademesi, 2025-2026 distribütör seviyeleri) ve canlı olarak çekilmemiştir."
    s["A16"] = "Gerçek teklif geldikçe 'BOM Fiyat' sayfasındaki 'Gerçek teklif' sütununa girin; tüm toplamlar otomatik güncellenir."
    s["A17"] = "rev 0.3.1: bütün parçalar yurt içinden (öncelik direnc.net); fiyatlar KDV dahil TL'den çevrildi veya tahmindir."
    for a in ("A15", "A16", "A17"):
        s[a].font = Font(name=ARIAL, italic=True, color="555555")

    # ---------------- BOM Fiyat ----------------
    b = wb.create_sheet("BOM Fiyat")
    cols = ["Kategori", "Referanslar", "Kart başı adet", "Değer", "Footprint", "Üretici", "MPN",
            "Tahmini birim (USD)", "Gerçek teklif birim (USD)", "Kart başı tutar (USD)",
            "Sipariş adedi", "Sipariş tutarı (USD)", "Not"]
    header(b, 1, cols)
    r = 2
    for row in rows:
        cat, value, fp, mpn = row["Kategori"], row["Değer"], row["Footprint"], row["MPN"]
        dnp = row["Takılacak"].startswith("Hayır")
        if cat in FREE:
            price, note = 0.0, "PCB üzerinde, maliyet yok"
        elif cat == "Konnektör / ped" and value.startswith(("BATT", "PHASE")):
            price, note = 0.0, "PCB pedi; cıvata/pabuç Ek Malzeme sayfasında"
        elif mpn in PRICE_BY_MPN:
            price, note = PRICE_BY_MPN[mpn], "Tahmini"
        elif value in PRICE_BY_VALUE:
            price, note = PRICE_BY_VALUE[value], "Tahmini"
        else:
            price, note = generic_price(cat, value, fp), "Tahmini, genel parça (yurt içi tipik fiyat)"
        if dnp:
            note = "DNP: opsiyonel, sipariş edilmez"
        vals = [cat, row["Referanslar"], int(row["Adet"]), value, fp, row["Üretici"], mpn, price, None]
        for ci, v in enumerate(vals, 1):
            c = b.cell(row=r, column=ci, value=v)
            c.font, c.border = BLACK, BOX
        b.cell(row=r, column=3).font = BLUE
        b.cell(row=r, column=8).font = BLUE
        b.cell(row=r, column=8).number_format = USD
        gi = b.cell(row=r, column=9)
        gi.fill, gi.font, gi.number_format = IN_FILL, BLUE, USD
        unit = "IF(I{r}<>\"\",I{r},H{r})".format(r=r)
        qty = "0" if dnp else "C{r}".format(r=r)
        b.cell(row=r, column=10, value="={q}*{u}".format(q=qty, u=unit)).number_format = USD
        b.cell(row=r, column=11, value=("=0" if dnp else "=ROUNDUP(C{r}*Özet!$B$4*(1+Özet!$B$5),0)".format(r=r)))
        b.cell(row=r, column=12, value="=K{r}*{u}".format(r=r, u=unit)).number_format = USD
        for ci in (10, 11, 12):
            b.cell(row=r, column=ci).font = BLACK
            b.cell(row=r, column=ci).border = BOX
        n = b.cell(row=r, column=13, value=note)
        n.font, n.border = Font(name=ARIAL, color="555555"), BOX
        r += 1
    last = r - 1
    tot = r
    b.cell(row=tot, column=1, value="TOPLAM").font = BOLD
    b.cell(row=tot, column=3, value="=SUM(C2:C{l})".format(l=last)).font = BOLD
    for ci, colL in ((10, "J"), (11, "K"), (12, "L")):
        c = b.cell(row=tot, column=ci, value="=SUM({c}2:{c}{l})".format(c=colL, l=last))
        c.font = BOLD
        if ci != 11:
            c.number_format = USD
    for ci in range(1, 14):
        b.cell(row=tot, column=ci).fill = SUB_FILL
        b.cell(row=tot, column=ci).border = BOX
    b["H1"].comment = Comment("Tahmini fiyat, 10-50 adet kademesi, canlı çekilmedi. "
                              "Kaynak: 2025-2026 DigiKey/Mouser/LCSC tipik seviyeleri.", "Claude")
    b["I1"].comment = Comment("Gerçek teklifi buraya girin. Doluysa tahmini fiyatın yerine kullanılır.", "Claude")
    widths = [16, 34, 9, 16, 26, 18, 22, 12, 12, 13, 10, 13, 40]
    for i, w in enumerate(widths, 1):
        b.column_dimensions[get_column_letter(i)].width = w
    b.freeze_panes = "C2"
    b.auto_filter.ref = "A1:M{l}".format(l=last)

    # ---------------- PCB ve Montaj ----------------
    p = wb.create_sheet("PCB ve Montaj")
    header(p, 1, ["Kalem", "Açıklama", "Birim (USD)", "Adet", "Tutar (USD)"])
    pcb_lines = [
        ("PCB üretimi", "Yurt içi, 2 katman, 150×100 mm, 1.6 mm, 2 oz (70 µm) bakır ZORUNLU, HASL/ENIG, 5 adet (tahmin, teklif alın)", 90.0, 1, "parti"),
        ("Stencil", "Çelik stencil (yurt içi dizgi / elle montaj)", 15.0, 1, "adet"),
        ("SMT dizgi", "Yurt içi dizgi atölyesi, kart başı (tahmin)", 15.0, "=Özet!B4", "kart"),
        ("THT lehim", "6x TO-220, 4 elektrolitik, konnektörler (elle)", 2.0, "=Özet!B4", "kart"),
        ("Kargo", "Yurt içi kargo", 5.0, 1, "gönderi"),
    ]
    for i, (k, d, u, q, unit) in enumerate(pcb_lines):
        rr = 2 + i
        p.cell(row=rr, column=1, value=k).font = BLACK
        p.cell(row=rr, column=2, value=d).font = Font(name=ARIAL, color="555555")
        cu = p.cell(row=rr, column=3, value=u)
        cu.font, cu.number_format = BLUE, USD
        cq = p.cell(row=rr, column=4, value=q)
        cq.font = GREEN if isinstance(q, str) else BLUE
        p.cell(row=rr, column=5, value="=C{r}*D{r}".format(r=rr)).number_format = USD
        for ci in range(1, 6):
            p.cell(row=rr, column=ci).border = BOX
    pcbtot = 2 + len(pcb_lines)
    p.cell(row=pcbtot, column=1, value="TOPLAM").font = BOLD
    c = p.cell(row=pcbtot, column=5, value="=SUM(E2:E{l})".format(l=pcbtot - 1))
    c.font, c.number_format = BOLD, USD
    for ci in range(1, 6):
        p.cell(row=pcbtot, column=ci).fill = SUB_FILL
        p.cell(row=pcbtot, column=ci).border = BOX
    p.cell(row=pcbtot + 2, column=1,
           value="Tahmini: yurt içi 2 katman PCB ve dizgi fiyat düzeyleri. Kesin fiyat için Gerber + BOM + CPL ile üreticiden teklif alın.").font = \
        Font(name=ARIAL, italic=True, color="555555")
    for i, w in enumerate([24, 62, 12, 8, 14], 1):
        p.column_dimensions[get_column_letter(i)].width = w

    # ---------------- Ek Malzeme ----------------
    e = wb.create_sheet("Ek Malzeme")
    header(e, 1, ["Kalem", "Açıklama", "Birim (USD)", "Adet", "Tutar (USD)"])
    ex_lines = [
        ("M4 cıvata + somun + pul", "Batarya ve faz pabuçları, kart başı 5 set", 0.30, "=5*Özet!B4"),
        ("M4 kablo pabucu (AWG12)", "Kart başı 5 adet", 0.25, "=5*Özet!B4"),
        ("2.54 mm tunik dişi konnektör + krimp", "7 konnektör/kart, kablo dahil", 1.00, "=Özet!B4"),
        ("Alüminyum L soğutucu bara", "~95x20x20 mm, 3 mm et, MOSFET + kart delikleri", 4.00, "=Özet!B4"),
        ("TO-220 izolasyon pedi + burç", "6 set/kart (silikon ped + plastik burç)", 0.15, "=6*Özet!B4"),
        ("M3 vida + somun (MOSFET ve bara)", "8 set/kart", 0.05, "=8*Özet!B4"),
        ("M3 montaj vidası + spacer", "4 set/kart", 0.80, "=Özet!B4"),
        ("Silikon kablo 4 mm² (AWG12)", "Kırmızı/siyah/3 faz, metre", 2.00, 5),
        ("12 V fan 40×40×10 mm", "rev 0.3.1: bara üzerine, J15 (FAN 12V); sürekli 20 A için gerekli", 3.00, "=Özet!B4"),
        ("M3 halka NTC 10k B3950 + kablo", "rev 0.3.1: bara üzerine vidalanır, J6 (NTC BAR)", 1.00, "=Özet!B4"),
        ("Gümrük / vergi", "yurt içi tedarik: gerekmez", 0.00, 1),
    ]
    for i, (k, d, u, q) in enumerate(ex_lines):
        rr = 2 + i
        e.cell(row=rr, column=1, value=k).font = BLACK
        e.cell(row=rr, column=2, value=d).font = Font(name=ARIAL, color="555555")
        cu = e.cell(row=rr, column=3, value=u)
        cu.font, cu.number_format = BLUE, USD
        if k.startswith("Gümrük"):
            cu.fill = IN_FILL
        cq = e.cell(row=rr, column=4, value=q)
        cq.font = GREEN if isinstance(q, str) else BLUE
        e.cell(row=rr, column=5, value="=C{r}*D{r}".format(r=rr)).number_format = USD
        for ci in range(1, 6):
            e.cell(row=rr, column=ci).border = BOX
    extot = 2 + len(ex_lines)
    e.cell(row=extot, column=1, value="TOPLAM").font = BOLD
    c = e.cell(row=extot, column=5, value="=SUM(E2:E{l})".format(l=extot - 1))
    c.font, c.number_format = BOLD, USD
    for ci in range(1, 6):
        e.cell(row=extot, column=ci).fill = SUB_FILL
        e.cell(row=extot, column=ci).border = BOX
    for i, w in enumerate([30, 46, 12, 10, 14], 1):
        e.column_dimensions[get_column_letter(i)].width = w

    # fill Özet formulas now that totals are known
    for i, (k, f1, f2, src) in enumerate(lines):
        rr = 10 + i
        c1 = s.cell(row=rr, column=2, value=f1.format(tot=tot, pcbtot=pcbtot, extot=extot))
        c2 = s.cell(row=rr, column=3, value=f2.format(tot=tot, pcbtot=pcbtot, extot=extot))
        c3 = s.cell(row=rr, column=4, value="=C{r}*$B$6".format(r=rr))
        c1.font = GREEN if "!" in f1 else BLACK
        c2.font = GREEN
        c1.number_format = c2.number_format = USD
        c3.number_format = TRY
    for ci, colL in ((2, "B"), (3, "C"), (4, "D")):
        c = s.cell(row=13, column=ci, value="=SUM({c}10:{c}12)".format(c=colL))
        c.font = BOLD
        c.number_format = TRY if ci == 4 else USD
        c.fill = SUB_FILL
    s.cell(row=13, column=1).fill = SUB_FILL
    s.cell(row=13, column=5).fill = SUB_FILL
    s.cell(row=14, column=1, value="Kart başı toplam (₺)").font = BOLD
    c = s.cell(row=14, column=4, value="=D13/B4")
    c.font, c.number_format = BOLD, TRY

    for ws in wb.worksheets:
        ws.sheet_view.showGridLines = False
    wb.save(out)
    print("xlsx ->", out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
