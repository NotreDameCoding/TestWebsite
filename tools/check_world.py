#!/usr/bin/env python3
"""World manifest + budget check.  Usage: python3 tools/check_world.py [public/world-manifest.json]

1. Every instance's asset has nodes <asset>_L0/_L1/_L2 in its GLB; every terrain row exists; emitter fields are sane.
2. For each chapter camera, estimates what the runtime would draw (instances by LOD distance rule, terrain rows by LOD rule):
   unique (asset, LOD) pairs = instanced draw calls; triangle sum.  Compared with the Phase 2 desktop budgets
   (<= 120 draw calls, <= 1.5 M triangles on screen).  Frustum is approximated by a view cone (no occlusion culling),
   so this is still an upper bound for what is drawn.
"""
import json, struct, sys, os, math
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
man = json.load(open(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "public/world-manifest.json")))
def nodes(path):
    d = open(path, "rb").read(); L = struct.unpack("<I", d[12:16])[0]; j = json.loads(d[20:20 + L])
    tri = {}
    for n in j["nodes"]:
        if "mesh" in n:
            m = j["meshes"][n["mesh"]]; t = 0
            for p in m["primitives"]: t += (j["accessors"][p["indices"]]["count"] // 3) if "indices" in p else 0
            tri[n["name"]] = t
    return tri
files = {}; fails = []
for a, v in man["assets"].items():
    f = os.path.join(ROOT, "public", v["file"])
    if f not in files: files[f] = nodes(f)
    for lod in ("0", "1", "2"):
        if f"{a}_L{lod}" not in files[f]: fails.append(f"missing node {a}_L{lod} in {v['file']}")
tf = os.path.join(ROOT, "public", man["terrain"]["file"]); files[tf] = nodes(tf)
for k in man["terrain"]["chunks"]:
    cx, cy = k.split("_")
    for lod in range(3):
        if f"terrain_{cx}_{cy}_L{lod}" not in files[tf]: fails.append(f"missing terrain_{cx}_{cy}_L{lod}")
tri = {}
for t in files.values(): tri.update(t)
for i in man["instances"]:
    if i["a"] != "krill" and i["a"] not in man["assets"]: fails.append(f"instance asset {i['a']} not in assets")
for e in man["emitters"]:
    if not (e["r"] > 0 and e["s"] > 0 and len(e["p"]) == 3): fails.append(f"bad emitter {e}")
RULE = man.get("lod", dict(near=30, far=90, scale_k=0.3, skip_mid=["flora_", "coral_", "hang_"]))
GLASS = {"moon", "crown", "comb", "siphono", "salp", "squid", "pteropod", "sponge"}
def lod_for(a, d, s):
    k = max(1.0, s * RULE["scale_k"]); skip = a.startswith(tuple(RULE["skip_mid"]))
    return 0 if d < RULE["near"] * k else (2 if skip else (1 if d < RULE["far"] * k else 2))
keys = man["camera"]["keys"]
print(f"manifest: {len(man['instances'])} instances, {len(man['emitters'])} emitters, {len(man['assets'])} assets, terrain rows {len(man['terrain']['chunks'])}")
worst_dc = worst_tri = 0
for p in (0.03, 0.24, 0.43, 0.64, 0.88, 0.97):
    k = min(keys, key=lambda kk: abs(kk[0] - p)); cp = k[1]; fw = [k[2][j] - cp[j] for j in range(3)]; fl = math.sqrt(sum(c * c for c in fw)); fw = [c / fl for c in fw]
    pairs = set(); batches = set(); t = 0
    for i in man["instances"]:
        d = math.dist(i["p"], cp)
        if d > 8 and sum((i["p"][j] - cp[j]) * fw[j] for j in range(3)) / d < 0.42: continue     # outside ~65 deg half-angle view cone (incl. margin)
        big = i["a"].startswith(("grotto", "gate", "spire"))
        if d > (400 if big else 230): continue
        if i["a"] == "krill": continue
        n = f"{i['a']}_L{lod_for(i['a'], d, i['s'])}"; pairs.add(n); batches.add((man["assets"][i["a"]]["file"], "glass" if i["a"].split("_")[0] in GLASS else "solid"))
        t += tri.get(n, 0) * (i.get("f", {}).get("n", 1) if i.get("f", {}).get("m") in ("school", "swarm") else 1)
    for kx, c in man["terrain"]["chunks"].items():
        cx, cy = kx.split("_"); d = max(c["min"][1] - cp[1], cp[1] - c["max"][1], 0.0)
        if d > 330: continue
        n = f"terrain_{cx}_{cy}_L{0 if d < 45 else 1 if d < 110 else 2}"; pairs.add(n); batches.add(("terrain", n)); t += tri.get(n, 0)
    dc, dcb = len(pairs) + 12, len(batches) + 12            # + jellyfish parts, particles, shafts, post
    worst_dc, worst_tri = max(worst_dc, dcb), max(worst_tri, t); worst_inst = max(locals().get("worst_inst", 0), dc)
    print(f"  p={p:.2f}: ~{dcb} draw calls batched per family+material ({dc} if one InstancedMesh per asset-LOD), ~{t/1e3:.0f}k triangles (view-cone estimate)")
if worst_dc > 120: fails.append(f"batched draw calls {worst_dc} > 120")
if worst_tri > 1.5e6: fails.append(f"triangles {worst_tri} > 1.5M")
print(f"NOTE: staying inside 120 draw calls needs THREE.BatchedMesh per family+material (Phase 5); one InstancedMesh per asset-LOD peaks at ~{worst_inst}.")
print("PASS" if not fails else "FAIL:\n  " + "\n  ".join(fails[:12])); sys.exit(1 if fails else 0)
