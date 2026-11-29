#!/usr/bin/env python3
"""Serve the repo + a node_modules dir, load tools/glb-test/jelly.html in headless Chromium, assert no console errors,
check rig attributes, and save a screenshot.  Usage: PLAYWRIGHT_BROWSERS_PATH=/opt/pw-browsers python3 tools/glb-test/run.py OUT.png [yaw]"""
import sys, json, threading, http.server, socketserver, os, functools
from playwright.sync_api import sync_playwright
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
NM = os.path.join(ROOT, ".build/glbtest/node_modules")
class H(http.server.SimpleHTTPRequestHandler):
    def translate_path(self, p):
        p = p.split("?")[0]
        if p.startswith("/node_modules/"): return os.path.join(NM, p[len("/node_modules/"):])
        return os.path.join(ROOT, p.lstrip("/"))
    def log_message(self, *a): pass
srv = socketserver.TCPServer(("127.0.0.1", 0), H); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
out = sys.argv[1]; yaw = sys.argv[2] if len(sys.argv) > 2 else "-35"
errs = []
with sync_playwright() as p:
    b = p.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
    pg = b.new_page(viewport={"width": 760, "height": 950})
    pg.on("console", lambda m: errs.append(m.text) if m.type in ("error", "warning") and "GL Driver Message" not in m.text else None)   # SwiftShader perf notices are not errors; pg.on("pageerror", lambda e: errs.append(str(e)))
    pg.goto(f"http://127.0.0.1:{port}/tools/glb-test/jelly.html?yaw={yaw}"); pg.wait_for_function("window.__ready === true", timeout=60000)
    rep = pg.evaluate("window.__report"); pg.screenshot(path=out); b.close()
need = {"_radial", "_lobe", "_inner", "_strand", "_s", "color"}   # three.js names COLOR_0 "color"
allattrs = set(a for m in rep.get("meshes", {}).values() for a in m["attrs"])
print(json.dumps({k: v for k, v in rep.items() if k != "meshes"}), "| meshes:", len(rep.get("meshes", {})), "| attrs:", sorted(allattrs))
fail = []
if "error" in rep: fail.append(rep["error"])
if not need <= allattrs: fail.append(f"missing attributes {sorted(need - allattrs)}")
if errs: fail.append(f"console: {errs[:3]}")
b = rep.get("bounds"); 
if b and not (b["max"][1] > 0.3 and b["min"][1] < -1.5): fail.append(f"not upright / wrong extents {b}")
print("PASS" if not fail else "FAIL " + "; ".join(map(str, fail))); sys.exit(1 if fail else 0)
