#!/usr/bin/env python3
"""Low-cost motion previews of the REAL site (headless Chromium, SwiftShader).  Nothing is re-implemented: the page runs with ?sim=1, the script
moves the NATIVE scroll position (window.scrollTo) and calls window.__abyss.step(dt), which runs the same engine.update/render as the live loop
with a fixed dt, so the velocity-aware motion system sees real scroll input.  Frames get a small HUD and are encoded with ffmpeg.

  PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers python3 tools/preview_motion.py --scenario full --out docs/renders/refine --res 800x450 --fps 15
Scenarios: full | interaction | all.   Also writes traces (JSON + a PNG graph) so the physical response can be inspected numerically.
"""
import argparse, json, math, os, subprocess, sys, time, urllib.request, shutil
from playwright.sync_api import sync_playwright
from PIL import Image, ImageDraw, ImageFont

ap = argparse.ArgumentParser(); ap.add_argument("--scenario", default="all"); ap.add_argument("--out", default="docs/renders/refine"); ap.add_argument("--res", default="800x450")
ap.add_argument("--fps", type=int, default=15); ap.add_argument("--q", default="med"); ap.add_argument("--port", type=int, default=5198); ap.add_argument("--keep", action="store_true"); a = ap.parse_args()
root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..")); out = os.path.join(root, a.out); os.makedirs(out, exist_ok=True)
W, H = (int(x) for x in a.res.split("x")); DT = 1.0 / a.fps

def sm(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def ramp(segs):
    """segs = [(duration_s, p_from, p_to, ease)] -> function t -> p (piecewise, eased)."""
    def f(t):
        acc = 0.0
        for d, p0, p1, ease in segs:
            if t <= acc + d or (d, p0, p1, ease) == segs[-1]:
                u = (t - acc) / d if d > 0 else 1.0; u = max(0.0, min(1.0, u)); return p0 + (p1 - p0) * (sm(u) if ease == "s" else u)
            acc += d
        return segs[-1][2]
    f.total = sum(s[0] for s in segs); return f

# the complete cinematic descent: one deliberate scroll from top to bottom, a little rest at each chapter
FULL = ramp([(3.0, 0.0, 0.0, "l"), (6.0, 0.0, 0.14, "s"), (6.0, 0.14, 0.32, "s"), (1.5, 0.32, 0.34, "l"), (6.0, 0.34, 0.54, "s"), (1.2, 0.54, 0.54, "l"), (6.0, 0.54, 0.76, "s"), (6.0, 0.76, 0.95, "s"), (6.0, 0.95, 1.0, "s")])
# representative interaction tests, one after another (each labelled in the HUD)
TESTS = [
    ("SLOW down", ramp([(1.0, 0.10, 0.10, "l"), (9.0, 0.10, 0.20, "l"), (2.5, 0.20, 0.20, "l")])),
    ("MODERATE down", ramp([(0.6, 0.20, 0.20, "l"), (3.5, 0.20, 0.42, "l"), (2.5, 0.42, 0.42, "l")])),
    ("FAST down (flick)", ramp([(0.6, 0.42, 0.42, "l"), (1.1, 0.42, 0.74, "l"), (3.0, 0.74, 0.74, "l")])),
    ("STOP midway", ramp([(0.4, 0.74, 0.74, "l"), (1.6, 0.74, 0.86, "l"), (4.0, 0.86, 0.86, "l")])),
    ("REVERSE during descent", ramp([(2.0, 0.86, 0.96, "l"), (2.6, 0.96, 0.62, "l"), (2.0, 0.62, 0.80, "l"), (2.6, 0.80, 0.48, "l"), (3.0, 0.48, 0.48, "l")])),
    ("UP after settling", ramp([(0.5, 0.48, 0.48, "l"), (3.0, 0.48, 0.97, "s"), (3.5, 0.97, 0.97, "l"), (4.0, 0.97, 0.55, "l"), (3.0, 0.55, 0.55, "l")])),
]

srv = subprocess.Popen(["npx", "vite", "--port", str(a.port), "--strictPort", "--host", "127.0.0.1"], cwd=root, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
font = ImageFont.load_default()
def hud(img, label, tr, t):
    d = ImageDraw.Draw(img, "RGBA"); w, h = img.size
    d.rectangle([0, 0, w, 20], fill=(2, 8, 18, 170)); d.text((6, 5), f"{label}   t={t:5.1f}s", fill=(220, 239, 242, 255), font=font)
    # scroll bar: target (white) / jelly pJ (cyan) / camera pC (orange)
    x0, x1, y = 10, w - 10, h - 14; d.rectangle([x0, y - 3, x1, y + 3], fill=(255, 255, 255, 40))
    for key, col, off in (("target", (255, 255, 255, 255), -9), ("pJ", (110, 230, 255, 255), 0), ("pC", (255, 170, 90, 255), 9)):
        xx = x0 + (x1 - x0) * tr[key]; d.polygon([(xx, y + off // 3), (xx - 3, y + off // 3 - 6), (xx + 3, y + off // 3 - 6)], fill=col)
    d.text((10, h - 30), f"scroll v {tr['v']:+.3f}/s  speed {tr['speed']:.2f}  tentacle lag ({tr['tent'][0]:+.2f},{tr['tent'][1]:+.2f}) m  arm lag ({tr['arm'][0]:+.2f},{tr['arm'][1]:+.2f}) m", fill=(180, 230, 255, 255), font=font)
    return img

def run(pg, name, label_fn, fn, total, frames_dir, holds=0):
    os.makedirs(frames_dir, exist_ok=True); n = int(total * a.fps); trace = []
    for i in range(n + int(holds * a.fps)):
        t = i * DT; p = fn(min(t, total)); label = label_fn(t)
        tr = pg.evaluate("([p, dt]) => { const m = Math.max(0, document.documentElement.scrollHeight - innerHeight); scrollTo(0, p * m); return window.__abyss.step(dt); }", [p, DT])
        tr["t"] = t; tr["label"] = label; trace.append(tr)
        pg.screenshot(path=os.path.join(frames_dir, f"f{i:05d}.jpg"), type="jpeg", quality=82)
        img = hud(Image.open(os.path.join(frames_dir, f"f{i:05d}.jpg")).convert("RGB"), label, tr, t); img.save(os.path.join(frames_dir, f"f{i:05d}.jpg"), quality=86)
        if i % 60 == 0: print(f"  {name} {i}/{n}", flush=True)
    return trace

def encode(frames_dir, path):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(a.fps), "-i", os.path.join(frames_dir, "f%05d.jpg"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "27", path], check=True)

def graph(trace, path, title):
    """Plain PIL line graph: scroll target / jelly pJ / camera pC (progress) and tentacle lag magnitude vs time."""
    w, h = 1400, 700; im = Image.new("RGB", (w, h), (6, 14, 28)); d = ImageDraw.Draw(im); T = trace[-1]["t"] or 1
    d.text((16, 10), title, fill=(220, 239, 242), font=font)
    def panel(y0, y1, series, lab, ymin, ymax):
        d.rectangle([60, y0, w - 20, y1], outline=(60, 90, 120)); d.text((8, y0), lab, fill=(150, 200, 230), font=font)
        for key, col in series:
            pts = [(60 + (w - 80) * tr["t"] / T, y1 - (y1 - y0) * (tr[key] - ymin) / max(1e-9, ymax - ymin)) if not callable(key) else None for tr in trace]
            d.line(pts, fill=col, width=2)
    for tr in trace: tr["lagT"] = math.hypot(tr["tent"][0], tr["tent"][1], tr["tent"][2]); tr["lagA"] = math.hypot(tr["arm"][0], tr["arm"][1], tr["arm"][2]); tr["absv"] = abs(tr["v"])
    panel(40, 330, [("target", (255, 255, 255)), ("pJ", (110, 230, 255)), ("pC", (255, 170, 90))], "scroll progress: target (white), jelly pJ (cyan), camera pC (orange)", 0, 1)
    vmax = max(0.3, max(tr["absv"] for tr in trace)); lmax = max(0.7, max(tr["lagT"] for tr in trace))
    panel(360, 520, [("absv", (255, 255, 255))], f"|scroll velocity| (0..{vmax:.2f} progress/s)", 0, vmax)
    panel(540, 690, [("lagT", (170, 140, 255)), ("lagA", (255, 140, 190))], f"appendage trail (m): tentacles (violet), oral arms (pink)  0..{lmax:.2f}", 0, lmax)
    im.save(path)

try:
    for _ in range(60):
        try: urllib.request.urlopen(f"http://127.0.0.1:{a.port}/", timeout=1); break
        except Exception: time.sleep(0.5)
    with sync_playwright() as pw:
        br = pw.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        pg = br.new_page(viewport={"width": W, "height": H}); logs = []
        pg.on("console", lambda m: logs.append((m.type, m.text)) if m.type == "error" else None); pg.on("pageerror", lambda e: logs.append(("pageerror", str(e))))
        pg.goto(f"http://127.0.0.1:{a.port}/?sim=1&q={a.q}&res={a.res}"); pg.wait_for_function("window.__abyss && (window.__abyss.ready || window.__abyss.error)", timeout=240000)
        res = {}
        if a.scenario in ("full", "all"):
            print("full sequence", flush=True); fd = os.path.join(root, ".build/frames_full"); shutil.rmtree(fd, ignore_errors=True)
            tr = run(pg, "full", lambda t: "FULL DESCENT (one slow native scroll, top to bottom)", FULL, FULL.total, fd, holds=2.0); encode(fd, os.path.join(out, "full_sequence.mp4")); graph(tr, os.path.join(out, "trace_full.png"), "Full descent: scroll vs response")
            json.dump([{k: v for k, v in x.items() if k in ("t", "target", "pJ", "pC", "v", "speed", "tent", "arm")} for x in tr], open(os.path.join(out, "trace_full.json"), "w")); res["full"] = len(tr)
            if not a.keep: shutil.rmtree(fd, ignore_errors=True)
        if a.scenario in ("interaction", "all"):
            print("interaction tests", flush=True); fd = os.path.join(root, ".build/frames_int"); shutil.rmtree(fd, ignore_errors=True); os.makedirs(fd); allt = []; idx = 0; off = 0.0
            pg.evaluate("() => { scrollTo(0, 0); }")
            for label, fn in TESTS:
                sub = os.path.join(root, ".build/frames_part"); shutil.rmtree(sub, ignore_errors=True)
                tr = run(pg, label, lambda t, l=label: f"TEST: {l}", fn, fn.total, sub)
                for f in sorted(os.listdir(sub)): os.replace(os.path.join(sub, f), os.path.join(fd, f"f{idx:05d}.jpg")); idx += 1
                for x in tr: x["t"] += off
                off += fn.total + DT; allt += tr
            encode(fd, os.path.join(out, "interaction_tests.mp4")); graph(allt, os.path.join(out, "trace_interaction.png"), "Interaction tests (slow, moderate, fast, stop, reverse, up-after-settle): scroll vs response")
            json.dump([{k: v for k, v in x.items() if k in ("t", "label", "target", "pJ", "pC", "v", "speed", "tent", "arm", "settled")} for x in allt], open(os.path.join(out, "trace_interaction.json"), "w"))
            if not a.keep: shutil.rmtree(fd, ignore_errors=True); shutil.rmtree(os.path.join(root, ".build/frames_part"), ignore_errors=True)
        errs = [l for l in logs if l[0] in ("error", "pageerror")]
        print("CONSOLE ERRORS:", len(errs)); [print("  ", e) for e in errs[:5]]; br.close(); sys.exit(1 if errs else 0)
finally:
    srv.terminate()
