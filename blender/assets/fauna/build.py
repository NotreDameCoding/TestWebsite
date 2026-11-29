"""Phase 4: other marine life -> .build/raw/fauna.glb (open water) and .build/raw/benthos.glb (seabed).

Open water: moon jelly, crown jelly, comb jelly, siphonophore, salp chain, lanternfish, glass squid, pteropod.
Seabed:     glass sponge, crinoid (feather star), brittle star, anemone, urchin, tube-worm cluster, sea cucumber.
All are smaller / dimmer than the hero jellyfish by design.  Vertex colour a = glow weight; _SWAY = motion weight
(0 anchored -> 1 free tip / tail); jellies carry _RADIAL (0 apex -> 1 margin) for the bell pulse.  Anchors -> meta JSON.

  blender -b --factory-startup -P blender/assets/fauna/build.py -- --family fauna|benthos [--export ..glb] [--meta ..json] [--preview ..png]
"""
import os, sys, colorsys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../lib"))
from common import *

SEED = 9091
L = "abcdef"
ANCHORS = {}
def hsv(h, s, v, a=1.0): c = colorsys.hsv_to_rgb(h % 1.0, s, v); return tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c) + (a,)

# ------------------------------------------------------------------ shared: bell (jellies)
def dome(B, R, H, segs, rings, col, lobes=0, lamp=0.0, thick=0.02, flare=0.1, ofs=Vector((0, 0, 0))):
    """Two-surface bell, apex at +z, margin at z~0.  Returns the margin ring (outer) positions."""
    out, inn = [], []
    for i in range(rings + 1):
        t = i / rings; th = t * 1.45; r = R * math.sin(th) * (1 + flare * smooth(0.7, 1.0, t)); z = H * math.cos(th) ** 0.9
        k_t = max(0.0, thick * (1 - t)) + 0.004
        if i == 0:
            out.append([B.vert(ofs + Vector((0, 0, z)), col(t, False), _RADIAL=0.0, _INNER=0.0)] * segs)
            inn.append([B.vert(ofs + Vector((0, 0, z - k_t)), col(t, True), _RADIAL=0.0, _INNER=1.0)] * segs); continue
        ro, ri = [], []
        for j in range(segs):
            a = 2 * math.pi * j / segs; k = 1 + (lamp * smooth(0.55, 1.0, t) * math.cos(lobes * a) if lobes else 0.0)
            x, y = r * k * math.cos(a), r * k * math.sin(a)
            ro.append(B.vert(ofs + Vector((x, y, z)), col(t, False), _RADIAL=t, _INNER=0.0))
            sc = max(0.0, 1 - k_t * 1.2 / max(r, 1e-4)); ri.append(B.vert(ofs + Vector((x * sc, y * sc, z - k_t)), col(t, True), _RADIAL=t, _INNER=1.0))
        out.append(ro); inn.append(ri)
    for grid in (out, inn):
        for i in range(rings):
            for j in range(segs):
                a, b, c, d = grid[i][j], grid[i][(j + 1) % segs], grid[i + 1][(j + 1) % segs], grid[i + 1][j]
                if i == 0: B.face(a, c, d)
                else: B.face(a, b, c, d)
    for j in range(segs): B.face(out[-1][j], out[-1][(j + 1) % segs], inn[-1][(j + 1) % segs], inn[-1][j])
    return [Vector(B.v[i]) for i in out[-1]]

def strand(B, root, d, length, rad, n, sides, c0, c1, curl=0.0, ph=0.0, glow=(0.2, 0.7)):
    pts = []; side = Vector((-d.y, d.x, 0.0)) if abs(d.z) < 0.9 else Vector((1, 0, 0))
    for i in range(n):
        u = i / (n - 1); pts.append(root + d * (length * u) + side * (curl * math.sin(u * 4 + ph) * u) + Vector((0, 0, -0.01 * length * u * u)))
    tube(B, pts, [rad * (1 - 0.8 * u / 1) + 0.0004 for u in (i / (n - 1) for i in range(n))], sides, lambda i, u: lerp3(c0, c1, u)[:3] + (lerp(glow[0], glow[1], u),), lambda i, u: {"_SWAY": u})

# ------------------------------------------------------------------ OPEN WATER
def make_moon(v, lod):
    r = random.Random(SEED + 10 + v * 7); B = MB(); R = 0.25 * (1 + 0.15 * v); H = R * 0.5; segs, rings = (40, 24, 14)[lod], (12, 8, 5)[lod]
    pale, pink = hexlin("#BFD8F2"), hexlin("#E6B8F0")
    rim = dome(B, R, H, segs, rings, lambda t, inn: lerp3(pale, pink, 0.5 * t)[:3] + (0.06 + 0.3 * smooth(0.85, 1.0, t),), lobes=8, lamp=0.04, thick=0.018, flare=0.1)
    for k in range(4):                                                           # four horseshoe gonads seen through the bell
        a0 = k * math.pi / 2 + 0.35; pts = [Vector((0.42 * R * math.cos(a0 + (m / 10 - 0.5) * 1.8), 0.42 * R * math.sin(a0 + (m / 10 - 0.5) * 1.8), H * 0.42)) for m in range(11)]
        tube(B, pts, [0.010 + 0.006 * math.sin(math.pi * m / 10) for m in range(11)], 5 if lod == 0 else 3, lambda i, u: hexlin("#E9A8E0")[:3] + (0.45,), lambda i, u: {"_SWAY": 0.0})
    n = (64, 32, 0)[lod]
    for j in range(0, len(rim), max(1, len(rim) // n) if n else 999): strand(B, rim[j], Vector((0.1 * math.cos(2 * math.pi * j / len(rim)), 0.1 * math.sin(2 * math.pi * j / len(rim)), -1)).normalized(), R * r.uniform(0.35, 0.7), 0.0018, 4, 3, pale, pink, 0.01, r.uniform(0, 6))
    for k in range(4): strand(B, Vector((0.05 * math.cos(k * 1.57), 0.05 * math.sin(k * 1.57), 0.0)), Vector((0.2 * math.cos(k * 1.57), 0.2 * math.sin(k * 1.57), -1)).normalized(), R * 1.3, 0.012, 9 if lod == 0 else 5, 4, pink, pale, 0.05, k)
    me = B.build(f"moon_{L[v]}_L{lod}")
    if lod == 0: ANCHORS[f"moon_{L[v]}"] = [dict(pos=[0, 0, H * 0.4], color="violet", radius=0.12, strength=6)]
    return me

def make_crown(v, lod):
    r = random.Random(SEED + 20); B = MB(); R = 0.22; H = R * 0.58; segs, rings = (44, 26, 16)[lod], (12, 8, 5)[lod]
    d0, d1, ring_c = hexlin("#5A1028"), hexlin("#B02A4E"), hexlin("#6FB8FF")
    rim = dome(B, R, H, segs, rings, lambda t, inn: lerp3(d0, d1, 0.6 * t)[:3] + (0.04 + 0.1 * smooth(0.7, 1, t),), lobes=22, lamp=0.10, thick=0.02, flare=0.04)
    ring = [Vector((R * 0.98 * math.cos(2 * math.pi * j / 48), R * 0.98 * math.sin(2 * math.pi * j / 48), 0.012)) for j in range(49)]    # the glowing blue ring of Atolla
    tube(B, ring, [0.009] * 49, 5 if lod == 0 else 3, lambda i, u: ring_c[:3] + (1.0,), lambda i, u: {"_SWAY": 0.0}, cap=False)
    for k in range(8):
        a = 2 * math.pi * k / 8; Ln = R * (0.55 if k else 2.4)
        strand(B, Vector((R * 0.9 * math.cos(a), R * 0.9 * math.sin(a), 0.0)), Vector((0.15 * math.cos(a), 0.15 * math.sin(a), -1)).normalized(), Ln, 0.011, 10 if lod == 0 else 5, 5 if lod == 0 else 3, d0, d1, 0.03, k, (0.2, 0.8))
    me = B.build(f"crown_a_L{lod}")
    if lod == 0: ANCHORS["crown_a"] = [dict(pos=[R * math.cos(a), R * math.sin(a), 0.01], color="cyan", radius=0.06, strength=5) for a in (0.0, 2.1, 4.2)]
    return me

def make_comb(v, lod):
    r = random.Random(SEED + 30 + v * 5); B = MB(); Rx, Hz = 0.12 * (1 + 0.2 * v), 0.2 * (1 + 0.15 * v); sub = (3, 2, 1)[lod]
    bm = ico_bm(sub); body = [B.vert(Vector((vt.co.x * Rx, vt.co.y * Rx, vt.co.z * Hz)), hexlin("#9CC8E8")[:3] + (0.04,), _SWAY=0.0) for vt in bm.verts]
    for f_ in bm.faces: B.face(*[body[vt.index] for vt in f_.verts])
    bm.free(); steps = (18, 10, 6)[lod]
    for k in range(8):                                                           # eight rainbow comb rows (iridescent cilia plates)
        a = 2 * math.pi * k / 8; pts = [Vector((1.03 * Rx * math.sin(math.pi * u) * math.cos(a), 1.03 * Rx * math.sin(math.pi * u) * math.sin(a), Hz * math.cos(math.pi * u))) for u in [0.1 + 0.8 * m / steps for m in range(steps + 1)]]
        ribbon(B, pts, [0.016] * (steps + 1), Vector((-math.sin(a), math.cos(a), 0)), 1, lambda i, u, e: hsv(u * 1.2 + 0.55 + k * 0.02, 0.7, 1.0, 0.95), lambda i, u: {"_SWAY": 0.0}, amp=0.008, freq=steps * 0.5, phase=k)
    if lod < 2:
        for k in (0, 1):
            a = k * math.pi; strand(B, Vector((0.5 * Rx * math.cos(a), 0.5 * Rx * math.sin(a), -0.9 * Hz)), Vector((0.1 * math.cos(a), 0.1 * math.sin(a), -1)).normalized(), 0.7, 0.003, 14 if lod == 0 else 7, 3, hexlin("#9CC8E8"), hexlin("#FFD2F0"), 0.06, k, (0.1, 0.6))
    me = B.build(f"comb_{L[v]}_L{lod}")
    if lod == 0: ANCHORS[f"comb_{L[v]}"] = [dict(pos=[1.03 * Rx * math.cos(a), 1.03 * Rx * math.sin(a), 0.0], color="cyan", radius=0.05, strength=6) for a in (0.0, 2.1, 4.2)]
    return me

def make_siphono(v, lod):
    r = random.Random(SEED + 40 + v * 9); B = MB(); Ln = 3.2 + 1.8 * v; n = (70, 38, 20)[lod]; ph = r.uniform(0, 6); orange, pink, amber = hexlin("#FF9A5A"), hexlin("#FF86B8"), hexlin("#FFD27A")
    spine = [Vector((0.16 * math.sin(i / n * 6 + ph) * smooth(0, 0.2, i / n), 0.16 * math.cos(i / n * 5 + ph) * smooth(0, 0.2, i / n), -Ln * i / n)) for i in range(n + 1)]
    tube(B, spine, [0.010 * (1 - 0.5 * i / n) + 0.003 for i in range(n + 1)], 5 if lod == 0 else 3, lambda i, u: lerp3(pink, orange, u)[:3] + (0.25 + 0.4 * u,), lambda i, u: {"_SWAY": u})
    for k in range((9, 6, 4)[lod]):                                              # nectophores: the swimming bells at the head
        a = 2 * math.pi * k / 9; dome(B, 0.045, 0.03, 14 if lod == 0 else 8, 5 if lod == 0 else 3, lambda t, inn: lerp3(pink, amber, t)[:3] + (0.3 + 0.5 * t,), lobes=0, thick=0.006,
                                       ofs=spine[1] + Vector((0.05 * math.cos(a), 0.05 * math.sin(a), 0.02 * (k % 3) - 0.05)))
    for i in range(int(n * 0.12), n, (3, 5, 8)[lod]):                           # zooids with trailing filaments
        p = spine[i]; bm = ico_bm(1 if lod == 0 else 0, 0.016); idx = [B.vert(p + vt.co, lerp3(orange, amber, r.random())[:3] + (0.9,), _SWAY=i / n) for vt in bm.verts]
        for f_ in bm.faces: B.face(*[idx[vt.index] for vt in f_.verts])
        bm.free()
        if lod == 0:
            for _ in range(2): strand(B, p, Vector((r.uniform(-.4, .4), r.uniform(-.4, .4), -1)).normalized(), r.uniform(0.12, 0.3), 0.0018, 6, 3, orange, amber, 0.03, r.uniform(0, 6), (0.3, 0.9))
    me = B.build(f"siphono_{L[v]}_L{lod}")
    if lod == 0: ANCHORS[f"siphono_{L[v]}"] = [dict(pos=[round(c, 3) for c in spine[int(n * f)]], color="orange", radius=0.06, strength=7) for f in (0.15, 0.5, 0.85)]
    return me

def make_salp(v, lod):
    r = random.Random(SEED + 50); B = MB(); units = (10, 8, 6)[lod]; sides = (14, 10, 6)[lod]; glass = hexlin("#CFE8F8"); nuc = hexlin("#9A8CFF")
    for u in range(units):
        cz = -0.17 * u; cx = 0.06 * math.sin(u * 0.6); cy = 0.04 * math.cos(u * 0.5); rings = []
        for k in range(5):
            t = k / 4; z = cz + 0.14 * (0.5 - t); rr = 0.052 * (0.8 + 0.4 * math.sin(math.pi * t) ** 0.5) * (1 + 0.06 * math.cos(u))
            rings.append([B.vert(Vector((cx + rr * math.cos(2 * math.pi * j / sides), cy + rr * math.sin(2 * math.pi * j / sides), z)), glass[:3] + (0.06 + (0.25 if k in (1, 3) else 0.0),), _SWAY=u / units) for j in range(sides)])
        for k in range(4):
            for j in range(sides): B.face(rings[k][j], rings[k][(j + 1) % sides], rings[k + 1][(j + 1) % sides], rings[k + 1][j])
        bm = ico_bm(1 if lod == 0 else 0, 0.018); idx = [B.vert(Vector((cx, cy, cz)) + vt.co, nuc[:3] + (0.8,), _SWAY=u / units) for vt in bm.verts]
        for f_ in bm.faces: B.face(*[idx[vt.index] for vt in f_.verts])
        bm.free()
    me = B.build(f"salp_a_L{lod}")
    if lod == 0: ANCHORS["salp_a"] = [dict(pos=[0.0, 0.0, -0.17 * k], color="violet", radius=0.05, strength=4) for k in (2, 6)]
    return me

def lathe_x(B, prof, sides, col, sway_fn=lambda t: 0.0, squash=(1.0, 1.0)):
    """Solid of revolution along +x; prof = [(t, radius)], returns ring index lists."""
    rings = []
    for t, rr in prof:
        ring = []
        for j in range(sides):
            a = 2 * math.pi * j / sides; ring.append(B.vert(Vector((t, rr * squash[0] * math.cos(a), rr * squash[1] * math.sin(a))), col(t, a), _SWAY=sway_fn(t)))
        rings.append(ring)
    for i in range(len(prof) - 1):
        for j in range(sides): B.face(rings[i][j], rings[i][(j + 1) % sides], rings[i + 1][(j + 1) % sides], rings[i + 1][j])
    return rings

def make_fish(v, lod):
    B = MB(); Ln = 0.14; ns, sides = (14, 8, 5)[lod], (10, 6, 4)[lod]; back, belly = hexlin("#2A3A58"), hexlin("#A8C0D2")
    prof = [(Ln * i / ns, 0.020 * (math.sin(math.pi * min(1, 0.04 + 0.96 * i / ns)) ** 0.7) * (1 - 0.45 * (i / ns) ** 2)) for i in range(ns + 1)]
    rings = lathe_x(B, prof, sides, lambda t, a: lerp3(back, belly, 0.5 - 0.5 * math.sin(a))[:3] + (0.0,), lambda t: smooth(0.35, 1.0, t / Ln) ** 1.4)
    tail = Ln * 1.0; t0 = [B.vert(Vector((tail, 0, 0)), back[:3] + (0.0,), _SWAY=1.0), B.vert(Vector((tail + 0.034, 0.002, 0.026)), back[:3] + (0.0,), _SWAY=1.0), B.vert(Vector((tail + 0.034, 0.002, -0.026)), back[:3] + (0.0,), _SWAY=1.0)]
    B.face(*t0); B.face(t0[0], t0[2], t0[1])
    d0 = [B.vert(Vector((Ln * 0.42, 0, 0.018)), back[:3] + (0.0,), _SWAY=0.5), B.vert(Vector((Ln * 0.58, 0, 0.018)), back[:3] + (0.0,), _SWAY=0.6), B.vert(Vector((Ln * 0.56, 0, 0.040)), back[:3] + (0.0,), _SWAY=0.7)]
    B.face(*d0); B.face(d0[0], d0[2], d0[1])
    for sgn in (-1, 1):
        p0 = [B.vert(Vector((Ln * 0.28, sgn * 0.014, -0.004)), back[:3] + (0.0,), _SWAY=0.2), B.vert(Vector((Ln * 0.36, sgn * 0.016, -0.004)), back[:3] + (0.0,), _SWAY=0.2), B.vert(Vector((Ln * 0.30, sgn * 0.034, -0.014)), back[:3] + (0.0,), _SWAY=0.3)]
        B.face(*p0); B.face(p0[0], p0[2], p0[1])
    if lod == 0:
        for k in range(8):                                                       # photophore row along the belly
            bm = ico_bm(0, 0.0026); idx = [B.vert(Vector((Ln * (0.2 + 0.07 * k), 0.0, -0.0185 * (math.sin(math.pi * (0.2 + 0.07 * k)) ** 0.7))) + vt.co, hexlin("#9FF4FF")[:3] + (1.0,), _SWAY=0.3) for vt in bm.verts]
            for f_ in bm.faces: B.face(*[idx[vt.index] for vt in f_.verts])
            bm.free()
        for sgn in (-1, 1):
            bm = ico_bm(1, 0.0036); idx = [B.vert(Vector((Ln * 0.07, sgn * 0.011, 0.005)) + vt.co, (0.02, 0.02, 0.03, 0.0), _SWAY=0.0) for vt in bm.verts]
            for f_ in bm.faces: B.face(*[idx[vt.index] for vt in f_.verts])
            bm.free()
    me = B.build(f"fish_a_L{lod}")
    if lod == 0: ANCHORS["fish_a"] = [dict(pos=[Ln * 0.5, 0, -0.018], color="cyan", radius=0.02, strength=2)]
    return me

def make_squid(v, lod):
    r = random.Random(SEED + 60); B = MB(); Ln = 0.34; ns, sides = (18, 10, 6)[lod], (14, 8, 6)[lod]; glass, spot = hexlin("#9FC8E8"), hexlin("#FF9A8A")
    prof = [(-Ln * 0.62 + Ln * i / ns, 0.052 * math.sin(math.pi * (0.02 + 0.96 * i / ns) ** 0.7) * (1.0 if i / ns > 0.2 else 0.4 + 3.0 * i / ns)) for i in range(ns + 1)]
    rings = lathe_x(B, prof, sides, lambda t, a: lerp3(glass, spot, 0.35 * (0.5 + 0.5 * math.sin(a * 5 + t * 40)))[:3] + (0.04,), lambda t: 0.0)
    for sgn in (-1, 1):                                                          # rear fins
        f0 = [B.vert(Vector((-Ln * 0.6, 0, 0)), glass[:3] + (0.05,), _SWAY=0.5), B.vert(Vector((-Ln * 0.28, sgn * 0.06, 0)), glass[:3] + (0.05,), _SWAY=1.0), B.vert(Vector((-Ln * 0.28, 0, 0)), glass[:3] + (0.05,), _SWAY=0.2)]
        B.face(*f0); B.face(f0[0], f0[2], f0[1])
    head = Ln * 0.38
    for sgn in (-1, 1):
        bm = ico_bm(2 if lod == 0 else 1, 0.020); idx = [B.vert(Vector((head, sgn * 0.040, 0.01)) + vt.co, (0.02, 0.03, 0.05, 0.0), _SWAY=0.0) for vt in bm.verts]
        for f_ in bm.faces: B.face(*[idx[vt.index] for vt in f_.verts])
        bm.free()
    for k in range(8): a = 2 * math.pi * k / 8; strand(B, Vector((head + 0.02, 0.02 * math.cos(a), 0.02 * math.sin(a))), Vector((1, 0.35 * math.cos(a), 0.35 * math.sin(a))).normalized(), 0.12, 0.004, 6 if lod == 0 else 3, 4 if lod == 0 else 3, glass, spot, 0.02, k, (0.1, 0.5))
    for k in (0, 1): strand(B, Vector((head + 0.02, 0.012 * (1 - 2 * k), 0.0)), Vector((1, 0.2 * (1 - 2 * k), 0.05)).normalized(), 0.36, 0.0035, 12 if lod == 0 else 6, 3, glass, hexlin("#FFD2B0"), 0.03, k, (0.1, 0.8))
    if lod == 0:
        for k in range(10):                                                      # firefly-squid photophores along the mantle
            a = 2 * math.pi * k / 10; bm = ico_bm(0, 0.004); idx = [B.vert(Vector((-0.05 + 0.014 * k, 0.052 * math.cos(a), 0.052 * math.sin(a)) ) + vt.co, hexlin("#8FF4FF")[:3] + (1.0,), _SWAY=0.0) for vt in bm.verts]
            for f_ in bm.faces: B.face(*[idx[vt.index] for vt in f_.verts])
            bm.free()
    me = B.build(f"squid_a_L{lod}")
    if lod == 0: ANCHORS["squid_a"] = [dict(pos=[-0.05 + 0.05 * k, 0.05, 0.0], color="cyan", radius=0.04, strength=5) for k in range(3)]
    return me

def make_pteropod(v, lod):
    B = MB(); sh = hexlin("#D8C8F0"); bm = ico_bm(1 if lod == 0 else 0, 0.008); idx = [B.vert(vt.co * Vector((1, 1, 1.4)), sh[:3] + (0.2,), _SWAY=0.0) for vt in bm.verts]
    for f_ in bm.faces: B.face(*[idx[vt.index] for vt in f_.verts])
    bm.free()
    for sgn in (-1, 1):
        w = [B.vert(Vector((0, sgn * 0.004, 0.002)), sh[:3] + (0.4,), _SWAY=0.0), B.vert(Vector((0.012, sgn * 0.02, 0.004)), sh[:3] + (0.6,), _SWAY=1.0), B.vert(Vector((-0.012, sgn * 0.02, 0.004)), sh[:3] + (0.6,), _SWAY=1.0)]
        B.face(*w); B.face(w[0], w[2], w[1])
    me = B.build(f"pteropod_a_L{lod}")
    if lod == 0: ANCHORS["pteropod_a"] = [dict(pos=[0, 0, 0], color="violet", radius=0.01, strength=1.2)]
    return me

# ------------------------------------------------------------------ SEABED (benthos)
def make_sponge(v, lod):
    r = random.Random(SEED + 100 + v * 11); B = MB(); H = 1.0 + 0.3 * v; segs, rings = (44, 26, 14)[lod], (40, 24, 12)[lod]; R0 = 0.17 + 0.03 * v; lat = 9 + v * 2
    pale, glow = hexlin("#7E95A6"), hexlin("#9FE8F0")
    def prof(t): return R0 * (0.55 + 0.45 * smooth(0, 0.3, t)) * (1 + 0.18 * math.sin(math.pi * t) ** 1.5) * (1 - 0.15 * smooth(0.85, 1, t))
    outer, inner = [], []
    for i in range(rings + 1):
        t = i / rings; z = H * t; rr = prof(t); ro, ri = [], []
        for j in range(segs):
            a = 2 * math.pi * j / segs; latt = math.cos(lat * a + 9 * t) * math.cos(lat * a - 9 * t)           # diamond lattice (Euplectella)
            k = 1 + 0.05 * max(0.0, latt) + 0.015 * math.sin(26 * t)
            c = lerp3(pale, hexlin("#A9C0CE"), 0.5 + 0.5 * latt)[:3] + (0.03 + 0.10 * max(0.0, latt) ** 2,)
            ro.append(B.vert(Vector((rr * k * math.cos(a), rr * k * math.sin(a), z)), c, _SWAY=0.0)); ri.append(B.vert(Vector((rr * 0.86 * math.cos(a), rr * 0.86 * math.sin(a), z)), (0.3, 0.38, 0.42, 0.0), _SWAY=0.0))
        outer.append(ro); inner.append(ri)
    for grid in (outer, inner):
        for i in range(rings):
            for j in range(segs): B.face(grid[i][j], grid[i][(j + 1) % segs], grid[i + 1][(j + 1) % segs], grid[i + 1][j])
    for j in range(segs): B.face(outer[-1][j], outer[-1][(j + 1) % segs], inner[-1][(j + 1) % segs], inner[-1][j])
    for _ in range((14, 8, 3)[lod]):                                            # basal spicule tuft
        a = r.uniform(0, 6.283); strand(B, Vector((R0 * 0.4 * math.cos(a), R0 * 0.4 * math.sin(a), 0.02)), Vector((0.5 * math.cos(a), 0.5 * math.sin(a), -1)).normalized(), 0.18, 0.004, 4, 3, pale, pale, 0.01, a, (0.0, 0.1))
    me = B.build(f"sponge_{L[v]}_L{lod}")
    if lod == 0: ANCHORS[f"sponge_{L[v]}"] = [dict(pos=[0, 0, H * 0.9], color="cyan", radius=0.1, strength=6)]
    return me

def make_crinoid(v, lod):
    r = random.Random(SEED + 200 + v * 13); B = MB(); cols = [(hexlin("#FF9A5A"), hexlin("#FFD27A")), (hexlin("#7A55D8"), hexlin("#FF86B8"))][v % 2]; narm = (12, 8, 5)[lod]; sg = 5 if lod == 0 else 3
    stalk = [Vector((0.04 * math.sin(i * 0.5), 0.03 * math.cos(i * 0.4), 0.05 * i)) for i in range(8)]
    tube(B, stalk, [0.012] * 8, sg, lambda i, u: cols[0][:3] + (0.05,), lambda i, u: {"_SWAY": 0.0}, cap=False)
    top = stalk[-1]
    for k in range(narm):
        a = 2 * math.pi * k / narm; d = Vector((math.cos(a) * 0.9, math.sin(a) * 0.9, 0.55)).normalized(); pts = [top]
        for m in range(1, 9): d = (d + Vector((0, 0, 0.06)) + Vector((r.uniform(-.05, .05), r.uniform(-.05, .05), 0))).normalized(); pts.append(pts[-1] + d * 0.05)
        tube(B, pts, [0.006 * (1 - 0.7 * m / 8) + 0.0012 for m in range(9)], 3, lambda i, u: lerp3(cols[0], cols[1], u)[:3] + (0.1 + 0.5 * u ** 2,), lambda i, u: {"_SWAY": u})
        if lod < 2:
            for m in range(2, 8, 1 if lod == 0 else 2):
                for sgn in (-1, 1):
                    side = Vector((-d.y, d.x, 0)).normalized() * sgn; tube(B, [pts[m], pts[m] + (side * 0.9 + Vector((0, 0, 0.3))).normalized() * 0.05], [0.0022, 0.0012], 3, lambda i, u: cols[1][:3] + (0.3 + 0.5 * u,), lambda i, u: {"_SWAY": 0.8})
    me = B.build(f"crinoid_{L[v]}_L{lod}")
    if lod == 0: ANCHORS[f"crinoid_{L[v]}"] = [dict(pos=[round(c, 3) for c in top + Vector((0, 0, 0.2))], color="orange" if v % 2 == 0 else "rose", radius=0.06, strength=5)]
    return me

def make_brittle(v, lod):
    r = random.Random(SEED + 300 + v * 17); B = MB(); c0, c1 = [(hexlin("#B8442A"), hexlin("#FFB070")), (hexlin("#3A2A55"), hexlin("#B89CFF"))][v % 2]
    bm = ico_bm(2 if lod == 0 else 1, 0.05); idx = [B.vert(vt.co * Vector((1, 1, 0.35)) + Vector((0, 0, 0.02)), c0[:3] + (0.0,), _SWAY=0.0) for vt in bm.verts]
    for f_ in bm.faces: B.face(*[idx[vt.index] for vt in f_.verts])
    bm.free()
    for k in range(5):
        a = 2 * math.pi * k / 5 + r.uniform(-0.2, 0.2); n = (14, 8, 4)[lod]; ph = r.uniform(0, 6)
        pts = [Vector((math.cos(a) * 0.05 + math.cos(a) * 0.016 * i + 0.012 * math.sin(i * 0.9 + ph) * -math.sin(a), math.sin(a) * 0.05 + math.sin(a) * 0.016 * i + 0.012 * math.sin(i * 0.9 + ph) * math.cos(a), 0.012 + 0.004 * math.sin(i * 0.5))) for i in range(n)]
        tube(B, pts, [0.0075 * (1 - 0.75 * i / n) + 0.001 for i in range(n)], 5 if lod == 0 else 3, lambda i, u: lerp3(c0, c1, u)[:3] + (0.05 + 0.3 * u ** 2,), lambda i, u: {"_SWAY": u})
    me = B.build(f"brittle_{L[v]}_L{lod}")
    if lod == 0: ANCHORS[f"brittle_{L[v]}"] = [dict(pos=[0, 0, 0.04], color="orange", radius=0.03, strength=2)]
    return me

def make_anemone(v, lod):
    r = random.Random(SEED + 400 + v * 19); B = MB(); c0, c1, kind = [(hexlin("#4A2E7A"), hexlin("#B7A8FF"), "violet"), (hexlin("#2A6A70"), hexlin("#A6FFD0"), "seafoam")][v % 2]
    col = [Vector((0.0, 0.0, 0.0)), Vector((0, 0, 0.1)), Vector((0, 0, 0.2))]
    tube(B, col, [0.075, 0.065, 0.085], 10 if lod == 0 else 6, lambda i, u: lerp3(c0, c1, 0.3 * u)[:3] + (0.04,), lambda i, u: {"_SWAY": 0.0}, cap=False)
    for k in range((46, 26, 12)[lod]):
        a = r.uniform(0, 6.283); rr = r.uniform(0.01, 0.085); d = Vector((math.cos(a) * 0.9, math.sin(a) * 0.9, 1.0)).normalized(); ph = r.uniform(0, 6)
        pts = [Vector((math.cos(a) * rr, math.sin(a) * rr, 0.2))]
        for m in range(1, 7): d = (d + Vector((math.cos(a) * 0.25, math.sin(a) * 0.25, -0.1)) * 0.2 + Vector((0.12 * math.sin(m + ph), 0.12 * math.cos(m * 1.2 + ph), 0))).normalized(); pts.append(pts[-1] + d * 0.032)
        tube(B, pts, [0.006 * (1 - 0.7 * m / 6) + 0.0012 for m in range(7)], 3, lambda i, u: lerp3(c0, c1, u)[:3] + (0.1 + 0.7 * u ** 2,), lambda i, u: {"_SWAY": u})
    me = B.build(f"anemone_{L[v]}_L{lod}")
    if lod == 0: ANCHORS[f"anemone_{L[v]}"] = [dict(pos=[0, 0, 0.34], color=kind, radius=0.08, strength=6)]
    return me

def make_urchin(v, lod):
    r = random.Random(SEED + 500); B = MB(); body, tipc = hexlin("#3A2A55"), hexlin("#C8A8FF"); bm = ico_bm(2 if lod == 0 else 1, 0.05); idx = [B.vert(vt.co * Vector((1, 1, 0.85)) + Vector((0, 0, 0.045)), body[:3] + (0.0,), _SWAY=0.0) for vt in bm.verts]
    for f_ in bm.faces: B.face(*[idx[vt.index] for vt in f_.verts])
    bm.free(); sp = ico_bm((2, 1, 1)[lod], 1.0)
    for vt in sp.verts:
        n = vt.co.normalized()
        if n.z < -0.35: continue
        base = Vector((0, 0, 0.045)) + n * Vector((0.05, 0.05, 0.043)); Ln = r.uniform(0.05, 0.085)
        tube(B, [base, base + n * Ln], [0.0032, 0.0006], 3, lambda i, u: lerp3(body, tipc, u)[:3] + (0.05 + 0.3 * u,), lambda i, u: {"_SWAY": u * 0.3})
    sp.free()
    me = B.build(f"urchin_a_L{lod}")
    if lod == 0: ANCHORS["urchin_a"] = [dict(pos=[0, 0, 0.1], color="violet", radius=0.04, strength=2)]
    return me

def make_tubeworm(v, lod):
    r = random.Random(SEED + 600 + v * 23); B = MB(); white, red = hexlin("#E8E0E8"), hexlin("#E03050"); n = (16, 10, 5)[lod]; anchors = []
    for t in range(n):
        a, rr = r.uniform(0, 6.283), r.uniform(0.0, 0.12); H = r.uniform(0.3, 0.95); lean = Vector((r.uniform(-.25, .25), r.uniform(-.25, .25), 0)); o = Vector((math.cos(a) * rr, math.sin(a) * rr, -0.02))
        pts = [o + Vector((lean.x * (i / 6) ** 2 * H, lean.y * (i / 6) ** 2 * H, H * i / 6)) for i in range(7)]
        tube(B, pts, [0.014 - 0.002 * i / 6 for i in range(7)], 5 if lod == 0 else 3, lambda i, u: white[:3] + (0.06,), lambda i, u: {"_SWAY": u ** 1.3}, cap=False)
        top = pts[-1]
        for k in range((5, 3, 0)[lod]):                                          # red gill plume
            ang = 2 * math.pi * k / 5; strand(B, top, Vector((0.5 * math.cos(ang), 0.5 * math.sin(ang), 1)).normalized(), 0.05, 0.004, 4, 3, red, hexlin("#FF8FA8"), 0.01, k, (0.4, 0.9))
        if lod == 2:
            bm = ico_bm(0, 0.012); idx = [B.vert(top + vt.co, red[:3] + (0.6,), _SWAY=1.0) for vt in bm.verts]
            for f_ in bm.faces: B.face(*[idx[vt.index] for vt in f_.verts])
            bm.free()
        if t < 3: anchors.append(dict(pos=[round(c, 3) for c in top], color="rose", radius=0.05, strength=6))
    me = B.build(f"tubeworm_{L[v]}_L{lod}")
    if lod == 0: ANCHORS[f"tubeworm_{L[v]}"] = anchors
    return me

def make_cucumber(v, lod):
    r = random.Random(SEED + 700); B = MB(); n = (20, 12, 6)[lod]; c0 = hexlin("#D0B0D0"); ph = r.uniform(0, 6)
    pts = [Vector((0.34 * i / n - 0.17, 0.03 * math.sin(i / n * 5 + ph), 0.03)) for i in range(n + 1)]
    tube(B, pts, [0.036 * (math.sin(math.pi * (0.06 + 0.88 * i / n)) ** 0.6) + 0.004 for i in range(n + 1)], 9 if lod == 0 else 5, lambda i, u: lerp3(c0, hexlin("#8A6A9A"), 0.4 + 0.2 * math.sin(i * 1.7))[:3] + (0.0,), lambda i, u: {"_SWAY": 0.0})
    me = B.build(f"cucumber_a_L{lod}")
    return me

FAMILIES = {
    "fauna": [("moon", make_moon, 2), ("crown", make_crown, 1), ("comb", make_comb, 2), ("siphono", make_siphono, 2), ("salp", make_salp, 1), ("fish", make_fish, 1), ("squid", make_squid, 1), ("pteropod", make_pteropod, 1)],
    "benthos": [("sponge", make_sponge, 3), ("crinoid", make_crinoid, 2), ("brittle", make_brittle, 2), ("anemone", make_anemone, 2), ("urchin", make_urchin, 1), ("tubeworm", make_tubeworm, 2), ("cucumber", make_cucumber, 1)],
}

if __name__ == "__main__":
    fam = arg("--family", "fauna"); clear_scene()
    glass = export_material("FaunaGlass", (0.8, 0.9, 1.0, 0.4), 0.3); glass.blend_method = 'BLEND'; glass.use_backface_culling = False
    solid = export_material("FaunaSolid", (0.8, 0.85, 0.9, 1.0), 0.8); solid.use_backface_culling = False
    GLASS = {"moon", "crown", "comb", "siphono", "salp", "squid", "pteropod", "sponge"}
    objs, groups, meta = [], {}, dict(seed=SEED, family=fam, assets={}, anchors={})
    for prefix, fn, nv in FAMILIES[fam]:
        for v in range(nv):
            for lod in range(3):
                me = fn(v, lod); me.materials.append(glass if prefix in GLASS else solid); ob = add_object(me); objs.append(ob)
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
        rows = list(groups.values()); preview_sheet(rows, arg("--preview"), res=(1800, 1100), samples=28, glow_strength=3.0, light_power=60.0, spacing=1.4)
