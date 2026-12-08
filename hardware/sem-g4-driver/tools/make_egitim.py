"""Build the SEM-G4 study book (Turkish) as an A4 PDF.

  python3 tools/gen_egitim_fig.py            # figures -> docs/egitim/img/
  python3 tools/make_egitim.py [mermaid.min.js]

Chapters are docs/egitim/src/NN_*.md (pandoc markdown with $math$), concatenated in name order,
converted with pandoc (MathML, embedded images) and printed with Chromium (playwright).  With a
local mermaid.min.js the ```mermaid diagrams are drawn, otherwise they stay as text.
Output: docs/egitim/SEM-G4_Ders_Kitabi.pdf
"""
import glob
import json
import os
import re
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC = os.path.join(ROOT, "docs", "egitim", "src")
OUT = os.path.join(ROOT, "docs", "egitim", "SEM-G4_Ders_Kitabi.pdf")
FOOTER = "SEM-G4 Motor Sürücüsü · Ders Kitabı · rev 0.3.1"

CSS = """
@page { size: A4; margin: 18mm 17mm 18mm 17mm; }
html { font-family: 'Inter', 'DejaVu Sans', sans-serif; font-size: 10.2pt; color: #1d2328; line-height: 1.5; }
body { margin: 0; counter-reset: ch -1; }
h1 { font-size: 21pt; color: #0b3d2e; border-bottom: 3px solid #e2b007; padding-bottom: 6px;
     margin: 0 0 12px; page-break-before: always; }
h1:not(.unnumbered) { counter-increment: ch; }
h1:not(.unnumbered)::before { content: "BÖLÜM " counter(ch); display: block; font-size: 9.5pt;
     letter-spacing: 2px; color: #b08900; font-weight: 700; margin-bottom: 2px; }
h2 { font-size: 13.5pt; color: #0b3d2e; margin: 20px 0 6px; page-break-after: avoid; }
h3 { font-size: 11pt; color: #23443a; margin: 14px 0 4px; page-break-after: avoid; }
p, li { orphans: 3; widows: 3; }
table { border-collapse: collapse; width: 100%; margin: 6px 0 12px; font-size: 9pt; page-break-inside: auto; }
tr { page-break-inside: avoid; }
th { background: #0b3d2e; color: #fff; text-align: left; font-weight: 600; padding: 5px 7px; }
td { border-bottom: 1px solid #d9dfdc; padding: 4px 7px; vertical-align: top; }
tr:nth-child(even) td { background: #f4f7f5; }
code { font-family: 'DejaVu Sans Mono', monospace; font-size: 8.5pt; background: #eef2f0; padding: 0 3px; border-radius: 3px; }
pre { background: #f2f5f3; border: 1px solid #d9dfdc; border-radius: 4px; padding: 8px 10px; font-size: 8pt;
      white-space: pre-wrap; page-break-inside: avoid; }
pre code { background: none; padding: 0; }
pre.mermaid { background: #fff; border: none; text-align: center; }
div.sourceCode { background: none; }
blockquote { margin: 10px 0; padding: 6px 12px; border-left: 4px solid #e2b007; background: #fffaf0; }
blockquote p { margin: 3px 0; }
.warn { margin: 10px 0; padding: 7px 12px; border-left: 4px solid #c0392b; background: #fdf1ef; page-break-inside: avoid; }
.note { margin: 10px 0; padding: 7px 12px; border-left: 4px solid #2a6fbb; background: #eef4fb; page-break-inside: avoid; }
.warn p, .note p { margin: 3px 0; }
figure { margin: 10px 0 14px; page-break-inside: avoid; text-align: center; }
figure img { max-width: 100%; max-height: 205mm; display: block; margin: 0 auto; }
figcaption { font-size: 8.6pt; color: #4d5a55; margin-top: 4px; font-style: italic; }
img { max-width: 100%; }
math[display="block"] { margin: 8px 0; font-size: 11pt; }
ul.task-list { list-style: none; padding-left: 0.6em; }
ul.task-list li input { margin-right: 6px; }
a { color: #0b5c45; }
.cover { height: 250mm; display: flex; flex-direction: column; justify-content: center;
         background: linear-gradient(160deg, #0b3d2e 0%, #13563f 70%, #1d6b4f 100%); color: #fff;
         margin: -2mm -3mm 0; padding: 0 16mm; border-radius: 6px; }
.cover-kicker { letter-spacing: 3px; text-transform: uppercase; color: #e2b007; font-weight: 700; font-size: 10pt; }
.cover-title { font-size: 38pt; font-weight: 800; margin: 10px 0 6px; line-height: 1.1; }
.cover-sub { font-size: 15pt; color: #dfe9e4; margin-bottom: 18px; }
.cover-meta { font-size: 10pt; color: #b9cfc6; margin-bottom: 26px; }
.cover-box { background: rgba(255,255,255,0.08); border-left: 4px solid #e2b007; padding: 10px 14px;
             font-size: 10pt; margin-bottom: 12px; border-radius: 3px; }
.cover-warn { background: rgba(0,0,0,0.18); padding: 10px 14px; font-size: 9.5pt; border-radius: 3px; color: #f1f5f3; }
.toc-page h1 { page-break-before: always; }
.toc-page td:first-child { width: 12mm; font-weight: 700; color: #0b3d2e; text-align: center; }
.end { margin-top: 24px; padding: 10px 14px; background: #f4f7f5; border-top: 3px solid #e2b007; font-size: 9pt; color: #4d5a55; }
"""


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode:
        sys.exit("failed: %s\n%s%s" % (" ".join(cmd), r.stdout, r.stderr))
    if r.stderr.strip():
        print(r.stderr.strip(), file=sys.stderr)
    return r.stdout


def main(mermaid_js=None):
    tmp = tempfile.mkdtemp()
    css = os.path.join(tmp, "style.css")
    open(css, "w").write(CSS)
    parts = sorted(glob.glob(os.path.join(SRC, "[0-9][0-9]_*.md")))
    md = os.path.join(SRC, "_book.md")          # in SRC so ../img/ paths resolve
    with open(md, "w", encoding="utf-8") as f:
        for p in parts:
            f.write(open(p, encoding="utf-8").read().rstrip() + "\n\n")
    html = os.path.join(tmp, "book.html")
    try:
        run(["pandoc", "-f", "markdown-implicit_figures+implicit_figures", "-t", "html5", "--standalone",
             "--embed-resources", "--mathml", "--metadata", "pagetitle=SEM-G4 Ders Kitabı",
             "--css", css, "--resource-path", SRC, "-o", html, md])
    finally:
        os.remove(md)
    h = open(html, encoding="utf-8").read()
    # pandoc writes ```mermaid as <pre class="mermaid"><code>..</code></pre>; mermaid wants the bare text
    h = re.sub(r'<pre class="mermaid"><code>(.*?)</code></pre>', r'<pre class="mermaid">\1</pre>', h, flags=re.S)
    open(html, "w", encoding="utf-8").write(h)

    js = """
const {chromium} = require('playwright');
const [html, pdf, mermaid, footer] = %s;
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage();
  await p.goto('file://' + html);
  if (mermaid && await p.locator('pre.mermaid').count()) {
    await p.addScriptTag({path: mermaid});
    await p.evaluate(async () => { mermaid.initialize({startOnLoad: false, theme: 'neutral',
                                                       flowchart: {useMaxWidth: true}});
                                   await mermaid.run({querySelector: 'pre.mermaid'}); });
  }
  await p.pdf({path: pdf, format: 'A4', printBackground: true, preferCSSPageSize: true,
               displayHeaderFooter: true, headerTemplate: '<span></span>',
               footerTemplate: '<div style="font-size:7pt;color:#7a8580;width:100%%;padding:0 17mm;' +
                 'display:flex;justify-content:space-between;font-family:Inter,sans-serif"><span>' + footer +
                 '</span><span><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>'});
  await b.close();
})();
""" % json.dumps([html, OUT, mermaid_js, FOOTER])
    jsf = os.path.join(tmp, "print.js")
    open(jsf, "w").write(js)
    run(["node", jsf])
    print("pdf", os.path.relpath(OUT, ROOT))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
