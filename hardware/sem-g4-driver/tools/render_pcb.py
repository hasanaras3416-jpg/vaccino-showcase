"""Render the board's top and bottom side to PNG for the documents.

  python3 render_pcb.py BOARD.kicad_pcb OUT_DIR

kicad-cli exports each side as an SVG (copper, mask, silkscreen, outline; KiCad's default colours),
which Chromium (Playwright) rasterises on a dark background.  Writes pcb_routed.png (top) and
pcb_back.png (bottom, mirrored as seen from below).
"""
import json
import os
import subprocess
import sys
import tempfile

SIDES = {
    "pcb_routed.png": ("F.Cu,F.Mask,F.Silkscreen,Edge.Cuts", False),
    "pcb_back.png": ("B.Cu,B.Mask,B.Silkscreen,Edge.Cuts", True),
}
WIDTH_PX = 2400


def main(board, out_dir):
    tmp = tempfile.mkdtemp()
    jobs = []
    for name, (layers, mirror) in SIDES.items():
        svg = os.path.join(tmp, name.replace(".png", ".svg"))
        cmd = ["kicad-cli", "pcb", "export", "svg", "--layers", layers, "--exclude-drawing-sheet",
               "--page-size-mode", "2", "-o", svg, board]
        if mirror:
            cmd.insert(4, "--mirror")
        subprocess.run(cmd, check=True, capture_output=True)
        jobs.append((svg, os.path.join(os.path.abspath(out_dir), name)))
    js = """
const {chromium} = require('playwright');
const fs = require('fs');
const path = require('path');
const jobs = %s;
(async () => {
  const b = await chromium.launch();
  const p = await b.newPage({deviceScaleFactor: 1});
  for (const [svg, png] of jobs) {
    const html = svg.replace(/\\.svg$/, '.html');
    fs.writeFileSync(html, '<html><body style="margin:0;background:#101418">' +
      '<img id="i" style="display:block;width:%dpx;padding:24px;box-sizing:content-box" src="' +
      path.basename(svg) + '"></body></html>');
    await p.goto('file://' + html);
    await p.waitForFunction(() => { const i = document.getElementById('i'); return i.complete && i.naturalWidth > 0; });
    const box = await p.locator('#i').boundingBox();
    await p.setViewportSize({width: Math.ceil(box.width), height: Math.ceil(box.height)});
    await p.locator('#i').screenshot({path: png});
    console.log('png', png);
  }
  await b.close();
})();
""" % (json.dumps(jobs), WIDTH_PX)
    jsf = os.path.join(tmp, "r.js")
    open(jsf, "w").write(js)
    subprocess.run(["node", jsf], check=True)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
