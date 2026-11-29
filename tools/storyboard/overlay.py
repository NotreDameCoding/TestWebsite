"""Phase 2 storyboard overlay: sets the real copy, nav and depth gauge (design tokens from
docs/VISUAL_ARCHITECTURE.md) over a Blender storyboard frame, to judge typography and
negative space on the actual composition.  Layout aid; the production UI is built in Phase 7.

Usage (needs fonts:  npm i --prefix .build/fonts @fontsource-variable/fraunces @fontsource-variable/hanken-grotesk):
  PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers python3 tools/storyboard/overlay.py \
      docs/renders/phase2/story_desktop_p0.03.png 0.03 out.png
"""
import sys, os, json, html, importlib.util, pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("narrative", ROOT / "blender/layout/narrative.py")
N = importlib.util.module_from_spec(spec); spec.loader.exec_module(N)
FONTS = ROOT / ".build/fonts/node_modules/@fontsource-variable"

def chapter_at(p):
    for c in N.CHAPTERS:
        if c["p_range"][0] <= p <= c["p_range"][1]:
            return c
    return N.CHAPTERS[-1]

def depth_at(p):
    cs = N.CHAPTERS
    for a, b in zip(cs, cs[1:]):
        if a["rest_p"] <= p <= b["rest_p"]:
            t = (p - a["rest_p"]) / (b["rest_p"] - a["rest_p"])
            return round(a["depth_label_m"] + (b["depth_label_m"] - a["depth_label_m"]) * t, -1)
    return cs[0]["depth_label_m"] if p < cs[0]["rest_p"] else cs[-1]["depth_label_m"]

TEMPLATE = (ROOT / "tools/storyboard/overlay.html").read_text()

def render(img, p, out):
    from PIL import Image
    w, h = Image.open(img).size
    c = chapter_at(p)
    lines = c["copy"] if c["text_slot"] and abs(p - c["rest_p"]) <= 0.06 else []   # copy rests near rest_p only
    page = (TEMPLATE
            .replace("{{FONTS}}", FONTS.as_uri())
            .replace("{{IMG}}", pathlib.Path(img).resolve().as_uri())
            .replace("{{SLOT}}", (c["text_slot"] or "none") if lines else "none")
            .replace("{{LAYOUT}}", "portrait" if w / h < 0.8 else "desktop")
            .replace("{{H1}}", html.escape(lines[0]) if lines else "")
            .replace("{{DEK}}", html.escape(lines[1]) if len(lines) > 1 else "")
            .replace("{{CONTACT}}", "1" if c["id"] == "contact" and lines else "0")
            .replace("{{DEPTH}}", f"{int(depth_at(p)):,} m")
            .replace("{{GAUGE}}", f"{p * 100:.1f}"))
    tmp = ROOT / ".build/overlay_tmp.html"; tmp.write_text(page)
    scale = 1 if w <= 640 else 1
    vw, vh = (w, h) if w / h >= 0.8 else (390, int(390 * h / w))
    with sync_playwright() as pw:
        b = pw.chromium.launch(); pg = b.new_page(viewport={"width": vw, "height": vh}, device_scale_factor=w / vw)
        pg.goto(tmp.as_uri()); pg.wait_for_timeout(400); pg.evaluate("document.fonts.ready")
        pg.screenshot(path=out); b.close()
    print("overlay", out, c["id"], depth_at(p))

if __name__ == "__main__":
    render(sys.argv[1], float(sys.argv[2]), sys.argv[3])
