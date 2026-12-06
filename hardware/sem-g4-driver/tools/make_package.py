"""Build a shareable review package (folder + zip) for management and reviewing engineers.

  python3 tools/make_package.py OUTDIR [mermaid.min.js]

Documents in docs/ are converted to styled A4 PDFs (pandoc -> HTML -> Chromium print); fab,
KiCad, mechanical and image files are copied into numbered folders; the tracked source tree is
added as a zip (git archive).  With a local mermaid.min.js the ```mermaid diagrams are drawn,
otherwise they stay as text.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
NAME = "SEM-G4_Surucu_rev0.3.1"
FOOTER = "SEM-G4 48 V / 1 kW motor sürücü · rev 0.3.1 · Vaccino Shell Eco-marathon"

CSS = """
@page { size: A4; margin: 18mm 16mm 18mm 16mm; }
html { font-family: 'Inter', 'DejaVu Sans', sans-serif; font-size: 10pt; color: #1d2328; line-height: 1.45; }
body { margin: 0; }
h1 { font-size: 20pt; color: #0b3d2e; border-bottom: 3px solid #e2b007; padding-bottom: 6px; margin: 0 0 10px; }
h2 { font-size: 13.5pt; color: #0b3d2e; margin: 20px 0 6px; page-break-after: avoid; }
h3 { font-size: 11pt; color: #23443a; margin: 14px 0 4px; page-break-after: avoid; }
p, li { orphans: 3; widows: 3; }
table { border-collapse: collapse; width: 100%; margin: 6px 0 10px; font-size: 9pt; page-break-inside: auto; }
tr { page-break-inside: avoid; }
th { background: #0b3d2e; color: #fff; text-align: left; font-weight: 600; padding: 5px 7px; }
td { border-bottom: 1px solid #d9dfdc; padding: 4px 7px; vertical-align: top; }
tr:nth-child(even) td { background: #f4f7f5; }
code { font-family: 'DejaVu Sans Mono', monospace; font-size: 8.5pt; background: #eef2f0; padding: 0 3px; border-radius: 3px; }
pre { background: #f2f5f3; border: 1px solid #d9dfdc; border-radius: 4px; padding: 8px 10px; font-size: 8pt;
      white-space: pre-wrap; page-break-inside: avoid; }
pre code { background: none; padding: 0; }
pre.mermaid { background: #fff; border: none; text-align: center; }
blockquote { margin: 8px 0; padding: 6px 12px; border-left: 4px solid #e2b007; background: #fffaf0; }
img { max-width: 100%; display: block; margin: 8px auto; border-radius: 4px; }
a { color: #0b5c45; }
ul.task-list { list-style: none; padding-left: 1em; }
table.feedback td { height: 15mm; border: 1px solid #c9d1cd; }
table.feedback { table-layout: fixed; }
"""

# (source markdown relative to ROOT, folder, pdf name, title)
DOCS = [
    ("docs/YONETICI_OZETI.md", "01_Yonetim", "SEM-G4_Yonetici_Ozeti.pdf", "Yönetici Özeti"),
    ("docs/MUHENDIS_DEGERLENDIRME.md", "02_Muhendislik", "SEM-G4_Muhendis_Degerlendirme_Rehberi.pdf", "Mühendis Değerlendirme Rehberi"),
    ("docs/REV031_ANALIZ.md", "02_Muhendislik", "SEM-G4_Rev031_Analiz.pdf", "Rev 0.3.1 Analizi"),
    ("docs/DESIGN_REVIEW.md", "02_Muhendislik", "SEM-G4_Tasarim_Incelemesi.pdf", "Tasarım İncelemesi"),
    ("docs/TEST_REPORT.md", "02_Muhendislik", "SEM-G4_Test_Raporu.pdf", "Test Raporu"),
    ("docs/PLAN.md", "02_Muhendislik", "SEM-G4_Tasarim_Plani.pdf", "Tasarım Planı"),
    ("docs/FIRMWARE.md", "02_Muhendislik", "SEM-G4_Yazilim.pdf", "Yazılım"),
    ("sim/spice/results.md", "02_Muhendislik", "SEM-G4_SPICE_Sonuclari.pdf", "SPICE Sonuçları"),
    ("docs/TEDARIK.md", "03_Uretim", "SEM-G4_Yurt_Ici_Tedarik.pdf", "Yurt İçi Tedarik"),
    ("docs/MANUFACTURING.md", "03_Uretim", "SEM-G4_Uretim_Rehberi.pdf", "Üretim Rehberi"),
    ("docs/MECHANICAL.md", "05_Mekanik", "SEM-G4_Mekanik_Veriler.pdf", "Mekanik Veriler"),
]

COPIES = [
    ("bom/SEM-G4_Maliyet.xlsx", "01_Yonetim/SEM-G4_Maliyet.xlsx"),
    ("docs/schematic.pdf", "02_Muhendislik/SEM-G4_Sema.pdf"),
    ("fab/SEM-G4_gerber.zip", "03_Uretim/SEM-G4_gerber.zip"),
    ("fab/SEM-G4_BOM_JLC.csv", "03_Uretim/SEM-G4_BOM_montaj.csv"),
    ("fab/SEM-G4_CPL.csv", "03_Uretim/SEM-G4_CPL_parca_konumlari.csv"),
    ("bom/BOM.csv", "03_Uretim/SEM-G4_BOM_tam_liste.csv"),
    ("docs/drc_report.txt", "03_Uretim/SEM-G4_DRC_raporu.txt"),
    ("kicad/sem-g4-driver.kicad_pro", "04_KiCad_Projesi/sem-g4-driver.kicad_pro"),
    ("kicad/sem-g4-driver.kicad_pcb", "04_KiCad_Projesi/sem-g4-driver.kicad_pcb"),
    ("kicad/sem-g4-driver.kicad_dru", "04_KiCad_Projesi/sem-g4-driver.kicad_dru"),
    ("kicad/SEM_G4.kicad_sym", "04_KiCad_Projesi/SEM_G4.kicad_sym"),
    ("kicad/sym-lib-table", "04_KiCad_Projesi/sym-lib-table"),
    ("mech/SEM-G4_board.step", "05_Mekanik/SEM-G4_kart.step"),
    ("mech/SEM-G4_envelope.stl", "05_Mekanik/SEM-G4_montajli_zarf.stl"),
    ("mech/SEM-G4_outline.dxf", "05_Mekanik/SEM-G4_dis_hat.dxf"),
    ("docs/pcb_routed.png", "06_Gorseller/pcb_on_yuz.png"),
    ("docs/pcb_back.png", "06_Gorseller/pcb_arka_yuz.png"),
    ("firmware/docs/drive_cycle.svg", "06_Gorseller/surus_dongusu_simulasyonu.svg"),
]

README = """# SEM-G4 Motor Sürücü — Değerlendirme Klasörü

**rev 0.3.1 · Vaccino Shell Eco-marathon takımı**

Bu klasör, takımın tasarladığı 48 V / 1000 W motor sürücü kartının bütün belgelerini içerir. rev 0.3'te bütün parçalar **yurt içinden** (öncelikle direnc.net) alınabilecek şekilde seçildi ve kart **2 katmana** indirildi. rev 0.3.1'de üretim öncesi son incelemeyle akım ve ısıl marj artırıldı (IR2110S sürücüler, 4× 470 µF, snubber, fan, 40 A tepe / 30 A sürekli; gerekçeler `02_Muhendislik/SEM-G4_Rev031_Analiz.pdf`). Kart üretime hazır, henüz fiziksel olarak üretilmedi.

## Kim neyi okumalı

| Okuyucu | Başlangıç | Süre |
|---|---|---|
| **İdare / yönetim** | `01_Yonetim/SEM-G4_Yonetici_Ozeti.pdf` | 5 dakika |
| **Değerlendiren mühendis** | `02_Muhendislik/SEM-G4_Muhendis_Degerlendirme_Rehberi.pdf`, sonra Tasarım İncelemesi ve Test Raporu | 20–60 dakika |
| **PCB fabrikası** | `03_Uretim/` klasörü ve Üretim Rehberi | — |
| **Mekanik ekip** | `05_Mekanik/` | 10 dakika |

## Klasörler

| Klasör | İçerik |
|---|---|
| `01_Yonetim` | Yönetici özeti (durum, maliyet, riskler, istenen onay), maliyet tablosu (Excel) |
| `02_Muhendislik` | Değerlendirme rehberi ve geri bildirim tablosu, rev 0.3.1 analizi, tasarım incelemesi, test raporu, şema, tasarım planı, yazılım, SPICE sonuçları |
| `03_Uretim` | Yurt içi tedarik listesi (direnc.net bağlantılarıyla), Gerber ve delik dosyaları (zip), montaj BOM'u, parça konumları (CPL), tam BOM, DRC raporu, üretim rehberi |
| `04_KiCad_Projesi` | KiCad projesi: şema (6 sayfa), PCB ve proje sembol kütüphanesi. `sem-g4-driver.kicad_pro` ile açın |
| `05_Mekanik` | Kartın STEP modeli, alüminyum MOSFET barası dahil montajlı kartın basitleştirilmiş 3B zarfı (STL), 2B dış hat (DXF), ölçü ve ağırlık belgesi |
| `06_Gorseller` | Kartın üst ve alt yüz görüntüleri, sürüş simülasyonu grafiği |
| `07_Kaynak_Kod` | Şemayı ve PCB'yi üreten betikler, firmware, simülasyonlar (zip) |

## Özet rakamlar

| | |
|---|---|
| Kart | 150 × 100 mm, 2 katman, 2 oz, 258 parça (213'ü SMD dizgi / CPL) |
| Tasarım kuralı kontrolü (DRC) | 0 hata, 0 eksik bağlantı (6 kozmetik silk uyarısı) |
| Sanal testler | Protokol 612/612 · birim 23/23 · sürüş senaryoları 49/49 · SPICE 42/42 |
| Tahmini maliyet | 5 prototip ~526 USD / ~22 100 TL (kart başı ~99 USD / ~4 420 TL) |

Geri bildirimlerinizi değerlendirme rehberinin son sayfasındaki tabloya yazabilirsiniz.
"""


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode:
        sys.exit("failed: %s\n%s%s" % (" ".join(cmd), r.stdout, r.stderr))
    return r.stdout


def to_html(md_path, title, tmp, css_path):
    out = os.path.join(tmp, os.path.basename(md_path) + ".html")
    run(["pandoc", "-f", "gfm", "-t", "html5", "--standalone", "--embed-resources",
         "--metadata", "pagetitle=" + title, "--css", css_path,
         "--resource-path", os.path.dirname(md_path), "-o", out, md_path])
    html = open(out, encoding="utf-8").read()
    # pandoc writes ```mermaid as <pre class="mermaid"><code>..</code></pre>; mermaid wants the bare text
    html = html.replace('<pre class="mermaid"><code>', '<pre class="mermaid">').replace("</code></pre>", "</pre>")
    open(out, "w", encoding="utf-8").write(html)
    return out


def main(outdir, mermaid_js=None):
    pkg = os.path.join(outdir, NAME)
    if os.path.exists(pkg):
        shutil.rmtree(pkg)
    os.makedirs(pkg)
    tmp = tempfile.mkdtemp()
    css = os.path.join(tmp, "style.css")
    open(css, "w").write(CSS)
    readme_md = os.path.join(tmp, "BENI_OKU.md")
    open(readme_md, "w", encoding="utf-8").write(README)

    jobs = [(to_html(readme_md, "Beni Oku", tmp, css), os.path.join(pkg, "00_BENI_OKU.pdf"))]
    for src, folder, pdf, title in DOCS:
        os.makedirs(os.path.join(pkg, folder), exist_ok=True)
        jobs.append((to_html(os.path.join(ROOT, src), title, tmp, css), os.path.join(pkg, folder, pdf)))

    js = """
const {chromium} = require('playwright');
const jobs = %s, mermaid = %s, footer = %s;
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage();
  for (const [html, pdf] of jobs) {
    await p.goto('file://' + html);
    if (mermaid && await p.locator('pre.mermaid').count()) {
      await p.addScriptTag({path: mermaid});
      await p.evaluate(async () => { mermaid.initialize({startOnLoad: false, theme: 'neutral'});
                                     await mermaid.run({querySelector: 'pre.mermaid'}); });
    }
    await p.pdf({path: pdf, format: 'A4', printBackground: true, preferCSSPageSize: true,
                 displayHeaderFooter: true, headerTemplate: '<span></span>',
                 footerTemplate: '<div style="font-size:7pt;color:#7a8580;width:100%%;padding:0 16mm;' +
                   'display:flex;justify-content:space-between;font-family:Inter,sans-serif"><span>' + footer +
                   '</span><span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>'});
    console.log('pdf', pdf.split('/').slice(-2).join('/'));
  }
  await b.close();
})();
""" % (json.dumps(jobs), json.dumps(mermaid_js), json.dumps(FOOTER))
    jsf = os.path.join(tmp, "print.js")
    open(jsf, "w").write(js)
    print(run(["node", jsf]), end="")

    for src, dst in COPIES:
        d = os.path.join(pkg, dst)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copy2(os.path.join(ROOT, src), d)
    for f in sorted(os.listdir(os.path.join(ROOT, "kicad"))):
        if f.endswith(".kicad_sch"):
            shutil.copy2(os.path.join(ROOT, "kicad", f), os.path.join(pkg, "04_KiCad_Projesi", f))
    open(os.path.join(pkg, "04_KiCad_Projesi", "OKU_BENI.txt"), "w", encoding="utf-8").write(
        "sem-g4-driver.kicad_pro dosyasını KiCad ile açın.\n"
        "KiCad 7 ile oluşturuldu; KiCad 8/9 açarken yükseltmeyi sorar (yükseltilen dosyalar KiCad 7'de açılmaz).\n"
        "Sembol ve footprint'ler dosyaların içine gömülüdür. XL7015 ve MP1584 sembolleri ayrıca\n"
        "SEM_G4.kicad_sym proje kütüphanesindedir (sym-lib-table ile otomatik yüklenir).\n")

    os.makedirs(os.path.join(pkg, "07_Kaynak_Kod"), exist_ok=True)
    rel = os.path.relpath(ROOT, run(["git", "-C", ROOT, "rev-parse", "--show-toplevel"]).strip())
    run(["git", "-C", ROOT, "archive", "--format=zip", "--prefix=sem-g4-driver/",
         "-o", os.path.join(pkg, "07_Kaynak_Kod", "SEM-G4_kaynak_kod.zip"), "HEAD:" + rel])

    zpath = os.path.join(outdir, NAME + ".zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for base, _, files in os.walk(pkg):
            for f in sorted(files):
                full = os.path.join(base, f)
                z.write(full, os.path.relpath(full, outdir))
    shutil.rmtree(tmp)
    print("package ->", pkg, "\nzip     ->", zpath, "(%.1f MB)" % (os.path.getsize(zpath) / 1e6))


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]) if len(sys.argv) > 2 else None)
