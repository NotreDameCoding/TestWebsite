#!/usr/bin/env python3
"""Asset budget + attribute check for GLB files (reads the glTF JSON chunk; works on meshopt-compressed files).
Usage: python3 tools/check_glb.py public/models/jellyfish.glb [--max-tris 90000] [--max-mb 6] [--require _RADIAL,_STRAND,...]"""
import json, struct, sys, os
path = sys.argv[1]
def opt(name, default): return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default
max_tris, max_mb = int(opt("--max-tris", 90000)), float(opt("--max-mb", 6))
required = opt("--require", "").split(",") if opt("--require", "") else []
d = open(path, "rb").read()
assert d[:4] == b"glTF", "not a GLB"
L = struct.unpack("<I", d[12:16])[0]; j = json.loads(d[20:20 + L])
tris, attrs, fails = 0, set(), []
for m in j["meshes"]:
    for p in m["primitives"]:
        attrs |= set(p["attributes"])
        if "indices" in p: tris += j["accessors"][p["indices"]]["count"] // 3
        else: tris += j["accessors"][p["attributes"]["POSITION"]]["count"] // 3
mb = os.path.getsize(path) / 1e6
print(f"{os.path.basename(path)}: {len(j['meshes'])} meshes, {tris} tris, {mb:.2f} MB, attributes {sorted(attrs)}")
print("extensions used:", j.get("extensionsUsed", []))
if tris > max_tris: fails.append(f"triangles {tris} > {max_tris}")
if mb > max_mb: fails.append(f"size {mb:.2f} MB > {max_mb} MB")
for r in required:
    if r not in attrs: fails.append(f"missing attribute {r}")
print("PASS" if not fails else "FAIL: " + "; ".join(fails)); sys.exit(1 if fails else 0)
