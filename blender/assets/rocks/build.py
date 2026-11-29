"""Phase 4: rock families -> .build/raw/rocks.glb (boulders, cliff blocks + ledges, basalt columns, distant spires).

Procedural, deterministic.  Each rock: noise-warped icosphere -> planar cuts (flat facets) -> scaled -> multi-scale
displacement along normals + strata notches -> flat buried base.  Vertex colour: strata-banded rock tone, cavity
darkening, pale silt on up-facing surfaces; glow weight 0.   LODs re-run the generator at lower subdivision.

  blender -b --factory-startup -P blender/assets/rocks/build.py -- [--export .build/raw/rocks.glb] [--meta public/models/rocks.meta.json] [--preview docs/renders/phase4/rocks.png]
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../lib"))
from common import *

SEED = 4041
LETTERS = "abcdef"
KINDS = {
    #            xyz scale          cuts   plane dist     subdiv per LOD   noise amps (large, ridge, fine)  strata  palette
    "boulder": dict(sc=(1.00, 0.90, 0.72), cuts=(3, 5), dist=(0.60, 0.80), sub=(5, 4, 3), amp=(0.17, 0.07, 0.022), strata=(15, 0.020), pal=(ROCK_MID, ROCK_LIGHT)),
    "ledge":   dict(sc=(1.80, 1.15, 0.38), cuts=(4, 6), dist=(0.58, 0.78), sub=(5, 4, 3), amp=(0.15, 0.07, 0.020), strata=(22, 0.028), pal=(ROCK_DARK, ROCK_MID)),
    "block":   dict(sc=(1.20, 1.00, 1.60), cuts=(5, 7), dist=(0.56, 0.76), sub=(6, 5, 4), amp=(0.13, 0.06, 0.018), strata=(12, 0.030), pal=(ROCK_DARK, ROCK_MID)),
    "spire":   dict(sc=(0.55, 0.50, 2.30), cuts=(2, 3), dist=(0.66, 0.84), sub=(3, 2, 2), amp=(0.14, 0.06, 0.0), strata=(10, 0.03), pal=(ROCK_DARK, ROCK_DARK)),
}

def rock_seed(kind, v): return SEED + sum(ord(c) for c in kind) * 131 + v * 977

def make_rock(kind, v, lod):
    P = KINDS[kind]; r = random.Random(rock_seed(kind, v)); bm = ico_bm(P["sub"][lod])
    off = Vector((r.uniform(0, 50), r.uniform(0, 50), r.uniform(0, 50)))
    # planar cuts on the unit sphere -> flat facets with crisp edges
    for _ in range(r.randint(*P["cuts"])):
        ang, el = r.uniform(0, 6.283), r.uniform(-0.2, 0.9) if kind in ("block", "spire") else r.uniform(-0.9, 0.9)
        n = Vector((math.cos(ang) * math.cos(el), math.sin(ang) * math.cos(el), math.sin(el))).normalized(); d = r.uniform(*P["dist"])
        for vt in bm.verts:
            s = vt.co.dot(n)
            if s > d: vt.co -= n * (s - d)
    sx, sy, sz = (c * r.uniform(0.85, 1.15) for c in P["sc"])
    for vt in bm.verts: vt.co = Vector((vt.co.x * sx, vt.co.y * sy, vt.co.z * sz))
    bm.normal_update(); A0, A1, A2 = P["amp"]; sf, sa = P["strata"]; info = {}; fs = P.get("fs", 1.0)      # fs scales noise frequency (big pieces = big features)
    for vt in bm.verts:
        p = vt.co; n = vt.normal.copy()
        d = A0 * fbm(p.x * 0.9 * fs + off.x, p.y * 0.9 * fs + off.y, p.z * 0.9 * fs + off.z, 3)
        d += A1 * (ridged(p.x * 2.2 * fs + off.x, p.y * 2.2 * fs + off.y, p.z * 2.2 * fs + off.z, 3) - 0.6)
        if A2: d += A2 * fbm(p.x * 6 * fs + off.x, p.y * 6 * fs + off.y, p.z * 6 * fs + off.z, 2)
        # strata: sawtooth bands -> a sudden recess at the top of each layer = stepped shelves
        ph = (p.z * sf / 6.283 + 0.35 * fbm(p.x * 0.6, p.y * 0.6, p.z * 0.4 + off.z, 2)) % 1.0
        band = smooth(0.80, 1.0, ph); d -= sa * band
        # cracks: thin grooves along cellular boundaries
        cr = cracks(p.x * 1.5 * fs, p.y * 1.5 * fs, p.z * 1.5 * fs, off); groove = 1.0 - smooth(0.0, 0.10, cr); d -= 0.035 * groove / max(fs, 0.2) ** 0.5
        vt.co = p + n * d; info[vt.index] = (d, band, n.z, groove, fbm(p.x * 0.8 + off.x, p.y * 0.8, p.z * 0.8, 2))
    # second, post-displacement cleave: a few planes shear off bumps -> flat faces with noisy, crisp edges
    for _ in range(r.randint(2, 4)):
        ang, el = r.uniform(0, 6.283), r.uniform(-0.1, 0.8)
        n = Vector((math.cos(ang) * math.cos(el), math.sin(ang) * math.cos(el), math.sin(el))).normalized()
        dd = max(vt.co.dot(n) for vt in bm.verts) * r.uniform(0.84, 0.93)
        for vt in bm.verts:
            s_ = vt.co.dot(n)
            if s_ > dd: vt.co -= n * (s_ - dd)
    if P.get("base", True):
        zmin = -0.55 * sz
        for vt in bm.verts:
            if vt.co.z < zmin: vt.co.z = zmin
        lo = min(vt.co.z for vt in bm.verts)
        for vt in bm.verts: vt.co.z -= lo - 0.08 * sz                  # base sits just under z=0 so instances bury cleanly
    mark_sharp(bm, 0.62); c0, c1 = P["pal"]; MIN = hexlin("#3C3558")
    def col(vt):
        d, band, nz, groove, mn = info[vt.index]; cav = clamp01(0.66 + d / (A0 * 3.2 + 1e-6))
        c = lerp3(c0, c1, 0.30 + 0.45 * band + 0.25 * mn)
        c = lerp3(c, MIN, clamp01(0.55 * (mn + 0.3)) * 0.35)          # faint violet mineral staining
        c = tuple(x * (0.52 + 0.48 * cav) * (1 - 0.35 * groove) for x in c[:3])
        if nz > 0.5: c = lerp3(c + (1,), SILT, 0.5 * clamp01((nz - 0.5) / 0.35))[:3]
        return c + (0.0,)
    return mesh_from_bm(bm, f"{kind}_{LETTERS[v]}_L{lod}", col)

# ----------------------------------------------------------------------------- basalt columns
def hex_r(theta, R):
    t = (theta % (math.pi / 3)) - math.pi / 6
    return R * math.cos(math.pi / 6) / math.cos(t)

def make_column(v, lod):
    r = random.Random(SEED + 7000 + v * 313); off = Vector((r.uniform(0, 50), r.uniform(0, 50), r.uniform(0, 50)))
    H = [7.0, 10.0, 13.0, 16.0, 9.0][v % 5]; R = r.uniform(0.95, 1.7); nz = (16, 8, 4)[lod]; m = (24, 12, 6)[lod]
    lean = Vector((r.uniform(-0.05, 0.05), r.uniform(-0.05, 0.05), 0)); tilt = Vector((r.uniform(-0.35, 0.35), r.uniform(-0.35, 0.35), 0))
    B = MB(); rings = []
    for k in range(nz + 1):
        u = k / nz; z = u * H; ring = []
        for j in range(m):
            th = 2 * math.pi * j / m; rr = hex_r(th, R) * (1 - 0.05 * u)
            x, y = rr * math.cos(th), rr * math.sin(th)
            rn = 0.035 * fbm(x * 0.7 + off.x, y * 0.7 + off.y, z * 0.35 + off.z, 3) + 0.012 * math.sin(z * 2.1 + off.x + j * 0.2)
            rn += -0.07 * smooth(0.88, 1.0, (z * 0.55 + off.y) % 1.0)                 # recessed joint lines between basalt segments
            ex, ey = x * (1 + rn / R), y * (1 + rn / R)
            zz = z
            if k == nz: zz = z + (tilt.x * x + tilt.y * y) + 0.5 * fbm(x * 0.9 + off.x, y * 0.9 + off.y, off.z, 3)     # broken, tilted top
            pos = Vector((ex, ey, zz)) + lean * (z * z / max(H, 1))
            corner = 1.0 if j % (m // 6) == 0 else 0.0
            band = 0.5 + 0.5 * math.sin(z * 1.7 + off.z + fbm(x, y, z * 0.3, 2) * 2)
            c = lerp3(BASALT, BASALT_LIGHT, 0.25 + 0.35 * band + 0.25 * corner)
            c = tuple(x * (0.55 + 0.45 * smooth(0, 0.35, u)) for x in c[:3]) + (0.0,)
            ring.append(B.vert(pos, c))
        rings.append(ring)
    for k in range(nz):
        for j in range(m): B.face(rings[k][j], rings[k][(j + 1) % m], rings[k + 1][(j + 1) % m], rings[k + 1][j])
    top = B.vert(sum((Vector(B.v[i]) for i in rings[-1]), Vector()) / m, lerp3(BASALT_LIGHT, SILT, 0.5)[:3] + (0.0,))
    for j in range(m): B.face(rings[-1][j], rings[-1][(j + 1) % m], top)
    me = B.build(f"column_{LETTERS[v]}_L{lod}", smooth_shading=False)
    bm = bmesh.new(); bm.from_mesh(me)
    for f_ in bm.faces: f_.smooth = True
    mark_sharp(bm, 0.45); bm.to_mesh(me); bm.free(); return me

# ----------------------------------------------------------------------------- build
def build_all():
    clear_scene(); objs = {}; meta = dict(seed=SEED, assets={})
    def add(me, group, name):
        ob = add_object(me, me.name); me.materials.append(MAT); objs.setdefault(group, []).append(ob)
        meta["assets"].setdefault(name, {"lods": {}})["lods"][me.name.split("_L")[-1]] = tri_count(me)
    global MAT; MAT = export_material("RockMat", (0.8, 0.85, 0.9, 1.0), 0.95)
    for v in range(6):
        for lod in range(3): add(make_rock("boulder", v, lod), "boulder", f"boulder_{LETTERS[v]}")
    for v, kind in enumerate(["ledge", "ledge", "ledge", "block", "block", "block"]):
        nm = f"cliff_{LETTERS[v]}"
        for lod in range(3):
            me = make_rock(kind, v, lod); me.name = f"{nm}_L{lod}"; add(me, "cliff", nm)
    for v in range(5):
        for lod in range(3): add(make_column(v, lod), "column", f"column_{LETTERS[v]}")
    for v in range(4):
        me = make_rock("spire", v, 0); me.name = f"spire_{LETTERS[v]}_L0"; add(me, "spire", f"spire_{LETTERS[v]}")
        for lod in (1, 2):
            me = make_rock("spire", v, lod); me.name = f"spire_{LETTERS[v]}_L{lod}"; add(me, "spire", f"spire_{LETTERS[v]}")
    return objs, meta

if __name__ == "__main__":
    objs, meta = build_all()
    allobs = [o for g in objs.values() for o in g]
    meta["total_tris"] = sum(sum(a["lods"].values()) for a in meta["assets"].values())
    print("ROCKS", len(allobs), "objects", meta["total_tris"], "tris total;", {k: sum(sum(a["lods"].values()) for n, a in meta["assets"].items() if n.startswith(k)) for k in ("boulder", "cliff", "column", "spire")})
    if arg("--export"): export_glb(allobs, arg("--export"))
    if arg("--meta"): write_meta(arg("--meta"), meta)
    if arg("--preview"):
        L0 = lambda g: [o for o in objs[g] if o.name.endswith("L0")]
        if arg("--group", "ground") == "ground": rows = [L0("boulder"), L0("cliff")]
        else: rows = [L0("column"), L0("spire")]
        preview_sheet(rows, arg("--preview"), res=(1800, 1000), samples=24, glow_strength=0.0)
