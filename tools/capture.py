#!/usr/bin/env python3
"""Deterministic screenshots of the real site (headless Chromium, SwiftShader WebGL2).

  PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers python3 tools/capture.py --p 0.03 0.43 --q med --res 1280x720 --out docs/renders/phase5
Starts the Vite dev server itself, loads /?p=..&t=..&q=..&res=..&debug, waits for window.__abyss.ready, saves PNGs and prints
console errors + scene stats (draw calls, triangles).  Exit code 1 on any console error or boot failure.
"""
import argparse, json, os, subprocess, sys, time, urllib.request
from playwright.sync_api import sync_playwright
ap = argparse.ArgumentParser(); ap.add_argument("--p", nargs="+", type=float, default=[0.03]); ap.add_argument("--q", default="med"); ap.add_argument("--res", default="1280x720")
ap.add_argument("--t", type=float, default=12.0); ap.add_argument("--out", default=".build/cap"); ap.add_argument("--tag", default="site"); ap.add_argument("--port", type=int, default=5199)
ap.add_argument("--timeout", type=int, default=240); ap.add_argument("--extra", default=""); ap.add_argument("--nodebug", action="store_true"); a = ap.parse_args()
root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..")); os.makedirs(a.out, exist_ok=True)
srv = subprocess.Popen(["npx", "vite", "--port", str(a.port), "--strictPort", "--host", "127.0.0.1"], cwd=root, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(60):
        try: urllib.request.urlopen(f"http://127.0.0.1:{a.port}/", timeout=1); break
        except Exception: time.sleep(0.5)
    w, h = (int(x) for x in a.res.split("x")); bad = 0
    with sync_playwright() as pw:
        br = pw.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        for p in a.p:
            pg = br.new_page(viewport={"width": w, "height": h}); logs = []
            pg.on("console", lambda m: logs.append((m.type, m.text)) if m.type in ("error", "warning") and "GL Driver Message" not in m.text else None); pg.on("pageerror", lambda e: logs.append(("pageerror", str(e))))
            t0 = time.time(); pg.goto(f"http://127.0.0.1:{a.port}/?p={p}&t={a.t}&q={a.q}&res={a.res}{"" if a.nodebug else "&debug"}{a.extra}")
            try: pg.wait_for_function("window.__abyss && (window.__abyss.ready || window.__abyss.error)", timeout=a.timeout * 1000)
            except Exception as e: logs.append(("timeout", str(e)))
            st = pg.evaluate("window.__abyss ? {err: window.__abyss.error || null, stats: window.__abyss.ready ? window.__abyss.stats() : null} : null")
            path = os.path.join(a.out, f"{a.tag}_{a.q}_p{p:.2f}.png"); pg.screenshot(path=path)
            errs = [l for l in logs if l[0] in ("error", "pageerror", "timeout")] + ([("boot", st["err"])] if st and st.get("err") else [])
            print(f"p={p:.2f} {time.time()-t0:5.1f}s -> {path}  stats={json.dumps(st and st.get('stats'))}"); [print("   ", l[0], l[1][:300]) for l in logs[:8]]
            bad += len(errs); pg.close()
        br.close()
    print("CONSOLE ERRORS:", bad); sys.exit(1 if bad else 0)
finally:
    srv.terminate()
