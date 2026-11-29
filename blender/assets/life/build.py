"""Phase 4: living layer -> .build/raw/coral.glb and .build/raw/flora.glb.

Coral: branching (recursive), fan (gorgonian net), brain-mound (winding grooves), tube clusters.
Flora: frond clusters, bulb stalks, feather (sea-pen) plants, glow pods.
Vertex colour: rgb = tint, a = GLOW weight (tips, bulbs, speckles).  _SWAY = 0 base -> 1 tip (sway amplitude weight).
Emitter anchors (where the runtime glow field attaches lights) go to the meta JSON.

  blender -b --factory-startup -P blender/assets/life/build.py -- --family coral|flora [--export .build/raw/X.glb] [--meta .build/raw/X.meta.json] [--preview out.png]
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../lib"))
from common import *

SEED = 5051
L = "abcdef"
TINTS = [  # (base, tip, glow colour)  -- pale blue-white and violet-blue corals as in the owner's background reference
    (hexlin("#1F4650"), hexlin("#9FE8F0"), "cyan"), (hexlin("#2A3A66"), hexlin("#A8B8FF"), "violet"),
    (hexlin("#1F5048"), hexlin("#A6FFD0"), "seafoam"), (hexlin("#3E2E62"), hexlin("#FFB4DA"), "rose")]
ANCHORS = {}

def ramp(base, tip, s, a0=0.10, a1=0.85, s0=0.55):
    c = lerp3(base, tip, smooth(0.1, 1.0, s)); return c[:3] + (clamp01(a0 + a1 * smooth(s0, 1.0, s)),)

# ============================================================== CORAL
def make_branching(v, lod):
    r = random.Random(SEED + 100 + v * 17); base, tip, kind = TINTS[v % 4]
    sides, segs, depth = (6, 4, 3)[lod], (6, 4, 2)[lod], (3, 3, 2)[lod]; B = MB(); leaves = []
    est = 2.4
    def grow(p, d, Ln, rad, dep, s0):
        pts = [p]
        for i in range(segs):
            d = (d + Vector((r.uniform(-.28, .28), r.uniform(-.28, .28), r.uniform(0.0, 0.22)))).normalized()
            pts.append(pts[-1] + d * (Ln / segs))
        cum = [s0 + Ln * i / segs / est for i in range(segs + 1)]
        tube(B, pts, [rad * (1 - 0.5 * i / segs) for i in range(segs + 1)], sides,
             lambda i, u: ramp(base, tip, cum[i]) , lambda i, u: {"_SWAY": min(1.0, cum[i])}, cap=(dep == 0))
        if dep > 0:
            for _ in range(r.choice([2, 2, 3])):
                nd = (d + Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(0.2, 0.9))) * 0.85).normalized()
                grow(pts[-1], nd, Ln * 0.76, rad * 0.66, dep - 1, cum[-1])
        else: leaves.append(pts[-1])
    for t in range(3):
        a = r.uniform(0, 6.283)
        grow(Vector((math.cos(a) * 0.20 * t, math.sin(a) * 0.20 * t, -0.05)), Vector((r.uniform(-.35, .35), r.uniform(-.35, .35), 1)).normalized(), r.uniform(0.65, 0.95), 0.105 - 0.01 * t, depth, 0.0)
    me = B.build(f"coral_branch_{L[v]}_L{lod}")
    if lod == 0: ANCHORS[f"coral_branch_{L[v]}"] = [dict(pos=[round(c, 3) for c in p], color=kind, radius=0.12, strength=24) for p in sorted(leaves, key=lambda q: -q.z)[:3]]
    return me

def make_fan(v, lod):
    """Gorgonian fan: a few primary ribs that SPLIT part-way out, wobbling cross-veins, cupped and irregular."""
    r = random.Random(SEED + 200 + v * 19); base, tip, kind = TINTS[(v + 1) % 4]; B = MB()
    prim, rs, sides = (7, 5, 4)[lod], (6, 4, 3)[lod], (5, 4, 3)[lod]; R = r.uniform(1.0, 1.5); spread = r.uniform(0.9, 1.1); off = r.uniform(0, 30)
    def pt(rad, a, u):
        x = rad * math.sin(a); z = 0.25 + rad * math.cos(a) * 0.92
        y = 0.22 * u * u + 0.16 * fbm(x * 1.3 + off, z * 1.3, 0.7, 2) + 0.04 * math.sin(a * 5 + off)
        return Vector((x, y, z))
    children = []; tips = []
    for k in range(prim):
        a = (k / (prim - 1) - 0.5) * 2 * spread + r.uniform(-0.07, 0.07)
        us = [i / rs for i in range(rs + 1)]
        inner = [pt(0.12 + u * 0.5 * R, a, u * 0.5) for u in us]                       # base -> split point (half length)
        tube(B, inner, [0.024 * (1 - 0.35 * u) for u in us], sides, lambda i, u: ramp(base, tip, u * 0.5, 0.06, 0.5, 0.5), lambda i, u: {"_SWAY": u * 0.5})
        kids = []
        for sgn in (-1, 1):
            da = sgn * r.uniform(0.07, 0.11); ph = r.uniform(0, 6)
            path = [pt(0.12 + (0.5 + 0.5 * u) * R, a + da * u + 0.025 * math.sin(u * 5 + ph), 0.5 + 0.5 * u) for u in us]
            tube(B, path, [0.017 * (1 - 0.55 * u) + 0.004 for u in us], sides, lambda i, u: ramp(base, tip, 0.5 + 0.5 * u, 0.08, 0.8, 0.45), lambda i, u: {"_SWAY": 0.5 + 0.5 * u})
            kids.append(path); tips.append(path[-1])
        children.append(kids)
    for k in range(prim - 1):                                                          # cross-veins between neighbouring children
        A, Bk = children[k][1], children[k + 1][0]
        for i in range(1, rs + 1, 1 if lod == 0 else 2):
            if r.random() < 0.82:
                w = lambda p: p + Vector((r.uniform(-.02, .02), r.uniform(-.02, .02), r.uniform(-.02, .02)))
                tube(B, [w(A[i]), w((A[i] + Bk[i]) / 2 + Vector((0, r.uniform(-.02, .04), -0.03))), w(Bk[i])], [0.006] * 3, 3,
                     lambda j, u, i=i: ramp(base, tip, 0.5 + 0.5 * i / rs, 0.05, 0.5, 0.5), lambda j, u, i=i: {"_SWAY": 0.5 + 0.5 * i / rs}, cap=False)
    tube(B, [Vector((0, 0, -0.05)), Vector((0, 0.03, 0.3))], [0.06, 0.04], 5, lambda i, u: base[:3] + (0.0,), lambda i, u: {"_SWAY": 0.0}, cap=False)
    me = B.build(f"coral_fan_{L[v]}_L{lod}")
    if lod == 0: ANCHORS[f"coral_fan_{L[v]}"] = [dict(pos=[round(c, 3) for c in tips[i]], color=kind, radius=0.10, strength=20) for i in (1, len(tips) // 2, len(tips) - 2)]
    return me

def make_mound(v, lod):
    r = random.Random(SEED + 300 + v * 23); base, tip, kind = TINTS[(v + 2) % 4]; off = Vector((r.uniform(0, 40), r.uniform(0, 40), r.uniform(0, 40)))
    bm = ico_bm((5, 4, 3)[lod]); info = {}
    for vt in bm.verts: vt.co = Vector((vt.co.x * r.uniform(0.9, 1.15), vt.co.y * r.uniform(0.9, 1.15), vt.co.z * 0.6))
    bm.normal_update()
    for vt in bm.verts:
        p = vt.co; n = vt.normal.copy()
        meander = abs(fbm(p.x * 2.1 + off.x, p.y * 2.1 + off.y, p.z * 2.1 + off.z, 2)); groove = 1.0 - smooth(0.0, 0.085, meander)
        d = -0.055 * groove + 0.03 * fbm(p.x * 0.9 + off.x, p.y * 0.9, p.z * 0.9 + off.z, 2)
        vt.co = p + n * d; info[vt.index] = (groove, p.z)
    for vt in bm.verts: vt.co.z = max(vt.co.z, -0.30)
    for vt in bm.verts: vt.co.z += 0.25
    def col(vt):
        g, z = info[vt.index]; c = lerp3(base, tip, 0.25 + 0.5 * smooth(-0.1, 0.5, z)); c = tuple(x * (1 - 0.45 * g) for x in c[:3])
        return c + (0.05 + 0.18 * smooth(0.2, 0.6, z) * (1 - g),)
    me = mesh_from_bm(bm, f"coral_mound_{L[v]}_L{lod}", col, {"_SWAY": lambda vt: 0.0})
    if lod == 0: ANCHORS[f"coral_mound_{L[v]}"] = [dict(pos=[0.0, 0.0, 0.62], color=kind, radius=0.14, strength=16)]
    return me

def make_tubes(v, lod):
    r = random.Random(SEED + 400 + v * 29); base, tip, kind = TINTS[(v + 3) % 4]; B = MB()
    n, sides, segs = (10, 6, 3)[lod], (8, 6, 4)[lod], (5, 3, 2)[lod]; anchors = []
    for t in range(n):
        a, rr = r.uniform(0, 6.283), r.uniform(0.0, 0.4); H = r.uniform(0.35, 1.2); r0 = r.uniform(0.055, 0.115)
        lean = Vector((r.uniform(-0.25, 0.25), r.uniform(-0.25, 0.25), 0)); o = Vector((math.cos(a) * rr, math.sin(a) * rr, -0.05))
        pts = [o + Vector((lean.x * (i / segs) ** 2 * H, lean.y * (i / segs) ** 2 * H, H * i / segs)) for i in range(segs + 1)]
        rings = tube(B, pts, [r0 * (1 - 0.25 * i / segs) for i in range(segs + 1)], sides, lambda i, u: ramp(base, tip, u, 0.05, 0.95, 0.75), lambda i, u: {"_SWAY": u}, cap=False)
        top = pts[-1]; inner = [B.vert(top + Vector((0, 0, -0.10)) + (Vector(B.v[rings[-1][k]]) - top) * 0.62, tip[:3] + (0.95,), _SWAY=1.0) for k in range(sides)]
        for k in range(sides): B.face(rings[-1][k], rings[-1][(k + 1) % sides], inner[(k + 1) % sides], inner[k])
        c = B.vert(top + Vector((0, 0, -0.16)), tip[:3] + (1.0,), _SWAY=1.0)
        for k in range(sides): B.face(inner[k], inner[(k + 1) % sides], c)
        if t < 3: anchors.append(dict(pos=[round(x, 3) for x in top], color=kind, radius=0.09, strength=18))
    me = B.build(f"coral_tube_{L[v]}_L{lod}")
    if lod == 0: ANCHORS[f"coral_tube_{L[v]}"] = anchors
    return me

# ============================================================== FLORA
TEAL_D, SEA = hexlin("#1B4A52"), hexlin("#9CFFC4")
def make_fronds(v, lod):
    r = random.Random(SEED + 500 + v * 31); B = MB(); kind = ["seafoam", "cyan", "seafoam", "violet"][v % 4]
    base = [TEAL_D, hexlin("#223F66"), TEAL_D, hexlin("#2E2B5E")][v % 4]; tipc = [SEA, hexlin("#9FE8F0"), SEA, hexlin("#B7A8FF")][v % 4]
    n, segs = (5 + v % 3, 4 + v % 2, 3)[lod] if lod == 0 else ((4, 3)[lod - 1], (14, 7)[lod - 1]), (26, 14, 7)[lod]
    n = (5 + v % 3, 4, 3)[lod]
    for t in range(n):
        a, rr = r.uniform(0, 6.283), r.uniform(0.0, 0.35); H = r.uniform(1.5, 2.7); w0 = r.uniform(0.10, 0.20); ph = r.uniform(0, 6.283); lean = r.uniform(0.1, 0.45)
        o = Vector((math.cos(a) * rr, math.sin(a) * rr, -0.05)); dirv = Vector((math.cos(a + r.uniform(-.5, .5)), math.sin(a + r.uniform(-.5, .5)), 0))
        pts = [o + dirv * (lean * (i / segs) ** 2 * H) + Vector((0.07 * math.sin(i / segs * 6 + ph), 0.07 * math.cos(i / segs * 5 + ph), H * i / segs)) for i in range(segs + 1)]
        wid = [w0 * math.sin(math.pi * min(1, i / segs * 0.9 + 0.1)) ** 0.6 + 0.012 for i in range(segs + 1)]
        ribbon(B, pts, wid, Vector((-dirv.y, dirv.x, 0)) + Vector((0, 0, 0.001)), 2, lambda i, u, e: ramp(base, tipc, u, 0.10, 0.75, 0.3), lambda i, u: {"_SWAY": u ** 1.2},
               amp=0.03, freq=5 + r.random() * 3, phase=ph, edge_wave=0.25)
    me = B.build(f"flora_frond_{L[v]}_L{lod}")
    if lod == 0: ANCHORS[f"flora_frond_{L[v]}"] = [dict(pos=[0.0, 0.0, 1.8], color=kind, radius=0.12, strength=14)]
    return me

def make_bulbs(v, lod):
    r = random.Random(SEED + 600 + v * 37); B = MB(); kinds = ["seafoam", "cyan", "violet"]; anchors = []
    n, segs, sub = (3 + v % 2, 2, 1)[lod], (14, 7, 4)[lod], (2, 1, 1)[lod]
    for t in range(n):
        a, rr = r.uniform(0, 6.283), r.uniform(0.0, 0.4); H = r.uniform(0.8, 2.1); lean = r.uniform(0.15, 0.5); kind = kinds[(v + t) % 3]; gc = GLOW[kind]
        o = Vector((math.cos(a) * rr, math.sin(a) * rr, -0.05)); dirv = Vector((math.cos(a), math.sin(a), 0)); ph = r.uniform(0, 6)
        pts = [o + dirv * (lean * (i / segs) ** 1.6 * H) + Vector((0.05 * math.sin(i / segs * 5 + ph), 0.05 * math.cos(i / segs * 4 + ph), H * i / segs)) for i in range(segs + 1)]
        tube(B, pts, [0.022 * (1 - 0.4 * i / segs) for i in range(segs + 1)], 5 if lod == 0 else 4, lambda i, u: lerp3(TEAL_D, gc, 0.4 * u)[:3] + (0.15 * u,), lambda i, u: {"_SWAY": u ** 1.3}, cap=True)
        br = r.uniform(0.06, 0.12); bm = ico_bm(sub, br)
        idx = [B.vert(pts[-1] + vt.co * Vector((1, 1, 1.25)), gc[:3] + (1.0,), _SWAY=1.0) for vt in bm.verts]
        for f_ in bm.faces: B.face(*[idx[vt.index] for vt in f_.verts])
        bm.free()
        if lod == 0:
            for _ in range(10):
                d = Vector((r.gauss(0, 1), r.gauss(0, 1), r.gauss(0, 1))).normalized() * (br * 1.9 + r.uniform(0, 0.06))
                b2 = ico_bm(0, r.uniform(0.008, 0.016)); j = [B.vert(pts[-1] + d + vt.co, gc[:3] + (1.0,), _SWAY=1.0) for vt in b2.verts]
                for f_ in b2.faces: B.face(*[j[vt.index] for vt in f_.verts])
                b2.free()
        anchors.append(dict(pos=[round(x, 3) for x in pts[-1]], color=kind, radius=br, strength=22))
    me = B.build(f"flora_bulb_{L[v]}_L{lod}")
    if lod == 0: ANCHORS[f"flora_bulb_{L[v]}"] = anchors
    return me

def make_feather(v, lod):
    r = random.Random(SEED + 700 + v * 41); B = MB(); kind = ["cyan", "violet"][v % 2]; gc = GLOW[kind]; H = r.uniform(1.0, 1.8)
    segs = (16, 8, 4)[lod]; pts = [Vector((0.06 * math.sin(i / segs * 3 + v), 0.04 * math.cos(i / segs * 2), H * i / segs - 0.05)) for i in range(segs + 1)]
    tube(B, pts, [0.03 * (1 - 0.6 * i / segs) for i in range(segs + 1)], 6 if lod == 0 else 4, lambda i, u: lerp3(TEAL_D, gc, 0.3 * u)[:3] + (0.1 + 0.3 * u,), lambda i, u: {"_SWAY": u ** 1.2}, cap=True)
    nb = (12, 6, 3)[lod]
    for k in range(nb):
        u = 0.30 + 0.65 * k / max(1, nb - 1); p = pts[min(segs, int(u * segs))]; Ln = 0.34 * (1 - u * 0.7)
        for side in (-1, 1):
            a = r.uniform(0, 6.283) if False else (math.pi / 2 if side > 0 else -math.pi / 2) + r.uniform(-0.3, 0.3)
            d = Vector((math.cos(a) * 0.9, math.sin(a) * 0.3, 0.55)).normalized()
            bp = [p + d * (Ln * i / 3) + Vector((0, 0, -0.03 * (i / 3) ** 2)) for i in range(4)]
            tube(B, bp, [0.009, 0.008, 0.006, 0.004], 3, lambda i, u2: lerp3(TEAL_D, gc, 0.5 + 0.5 * u2)[:3] + (0.15 + 0.85 * u2 ** 2,), lambda i, u2, u=u: {"_SWAY": min(1.0, u + 0.1 * u2)}, cap=True)
    me = B.build(f"flora_feather_{L[v]}_L{lod}")
    if lod == 0: ANCHORS[f"flora_feather_{L[v]}"] = [dict(pos=[round(x, 3) for x in pts[-1]], color=kind, radius=0.08, strength=16)]
    return me

def make_pod(v, lod):
    r = random.Random(SEED + 800 + v * 43); kind = ["seafoam", "cyan"][v % 2]; gc = GLOW[kind]; B = MB()
    bm = ico_bm((2, 1, 1)[lod], 0.24); idx = [B.vert(vt.co * Vector((1, 1, 0.55)) + Vector((0, 0, 0.05)), lerp3(ROCK_MID, SILT, 0.4)[:3] + (0.0,), _SWAY=0.0) for vt in bm.verts]
    for f_ in bm.faces: B.face(*[idx[vt.index] for vt in f_.verts])
    bm.free()
    for _ in range((22, 12, 6)[lod]):
        a, rr = r.uniform(0, 6.283), r.uniform(0.0, 0.2); s = r.uniform(0.016, 0.04); p = Vector((math.cos(a) * rr, math.sin(a) * rr, 0.16 - 0.5 * rr * rr + r.uniform(0, 0.05)))
        b2 = ico_bm(1 if lod == 0 else 0, s); j = [B.vert(p + vt.co, gc[:3] + (1.0,), _SWAY=0.0) for vt in b2.verts]
        for f_ in b2.faces: B.face(*[j[vt.index] for vt in f_.verts])
        b2.free()
    me = B.build(f"flora_pod_{L[v]}_L{lod}")
    if lod == 0: ANCHORS[f"flora_pod_{L[v]}"] = [dict(pos=[0.0, 0.0, 0.22], color=kind, radius=0.12, strength=18)]
    return me

FAMILIES = {
    "coral": [("coral_branch", make_branching, 4), ("coral_fan", make_fan, 3), ("coral_mound", make_mound, 3), ("coral_tube", make_tubes, 3)],
    "flora": [("flora_frond", make_fronds, 4), ("flora_bulb", make_bulbs, 3), ("flora_feather", make_feather, 2), ("flora_pod", make_pod, 2)],
}

if __name__ == "__main__":
    fam = arg("--family", "coral"); clear_scene(); mat = export_material(fam.title() + "Mat", (0.8, 0.9, 0.95, 1.0), 0.7)
    objs, groups, meta = [], {}, dict(seed=SEED, family=fam, assets={}, anchors={})
    for prefix, fn, nv in FAMILIES[fam]:
        for v in range(nv):
            for lod in range(3):
                me = fn(v, lod); me.materials.append(mat); ob = add_object(me); objs.append(ob)
                nm = f"{prefix}_{L[v]}"; meta["assets"].setdefault(nm, {"lods": {}})["lods"][str(lod)] = tri_count(me)
                if lod == 0: groups.setdefault(prefix, []).append(ob)
    meta["anchors"] = ANCHORS
    for ob in objs:
        nm = ob.name.rsplit("_L", 1)[0]
        if ob.name.endswith("_L0") and nm in ANCHORS: ob["anchors"] = json.dumps(ANCHORS[nm])
    meta["total_tris"] = sum(sum(a["lods"].values()) for a in meta["assets"].values())
    print(fam.upper(), len(objs), "nodes", meta["total_tris"], "tris;", {k: v["lods"]["0"] for k, v in meta["assets"].items()})
    if arg("--export"): export_glb(objs, arg("--export"))
    if arg("--meta"): write_meta(arg("--meta"), meta)
    if arg("--preview"):
        rows = list(groups.values()); preview_sheet(rows, arg("--preview"), res=(1800, 1100), samples=28, glow_strength=3.0, light_power=60.0)
