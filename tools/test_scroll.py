#!/usr/bin/env python3
"""Live (unfrozen) test: native scroll drives progress; scrolling back returns to the same state; no console errors. Uses a small viewport + low tier."""
import json, os, subprocess, sys, time, urllib.request
from playwright.sync_api import sync_playwright
root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..")); port = 5198
srv = subprocess.Popen(["npx", "vite", "--port", str(port), "--strictPort", "--host", "127.0.0.1"], cwd=root, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
fails = []
try:
    for _ in range(60):
        try: urllib.request.urlopen(f"http://127.0.0.1:{port}/", timeout=1); break
        except Exception: time.sleep(0.5)
    with sync_playwright() as pw:
        br = pw.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        pg = br.new_page(viewport={"width": 640, "height": 360}); logs = []
        pg.on("console", lambda m: logs.append(m.text) if m.type == "error" and "GL Driver Message" not in m.text else None); pg.on("pageerror", lambda e: logs.append(str(e)))
        pg.goto(f"http://127.0.0.1:{port}/?q=low&debug"); pg.wait_for_function("window.__abyss && window.__abyss.ready", timeout=240000)
        def at(frac):
            pg.evaluate(f"window.scrollTo(0, {frac} * (document.documentElement.scrollHeight - window.innerHeight))"); pg.wait_for_timeout(2500)
            return pg.evaluate("window.__abyss.stats()")
        seq = [0.0, 0.25, 0.5, 0.75, 1.0, 0.5, 0.0]; res = []
        for f in seq:
            s = at(f); res.append(s["p"]); print(f"scroll {f:4.2f} -> p {s['p']:.3f}  calls {s['sceneCalls']}  tris {s['sceneTriangles']/1000:.0f}k")
            if abs(s["p"] - f) > 0.03: fails.append(f"p {s['p']:.3f} did not follow scroll {f}")
        if abs(res[2] - res[5]) > 0.02: fails.append("reverse scroll did not return to the same progress")
        pg.screenshot(path=".build/cap/live_scroll.png"); br.close()
    if logs: fails.append(f"console errors: {logs[:3]}")
finally:
    srv.terminate()
print("PASS" if not fails else "FAIL: " + "; ".join(fails)); sys.exit(1 if fails else 0)
