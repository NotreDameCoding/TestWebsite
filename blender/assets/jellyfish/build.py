"""Phase 3: the Bioluminescent Abyss jellyfish (rest pose + rig data).

Follows the owner's reference jellyfish (flat-crowned dome with a flared brim and frayed fringe,
fine radial ribs, blue -> lavender -> pink body, speckled photophores, a beaded glowing band
under the bell, a clumpy frilly orange-pink central mass, lacy violet oral arms, many long thin
threads with a few thick dark ones) within the blueprint constraints (1.1 m bell, ~2.4:1,
14 lobes, 4 gonads, radial + ring canals, manubrium, 4 oral arms 1.2-1.6x, 12-18 tentacles
1.5-2x bell diameter).

Deterministic: fixed seed.  Units: metres.  Blender Z up; bell margin plane at z = 0, apex at +z,
strands hang toward -z.  glTF export converts to Y-up.

Per-vertex data exported to the GLB (custom attributes + COLOR_0):
  bell:        _RADIAL (0 apex -> 1 margin arc length), _LOBE (cos(14*phi), continuous lobe phase),
               _INNER (0 exumbrella / 1 subumbrella: distinct inner and outer surfaces)
  strands:     _STRAND (chain id; fine strands/fringe reuse their parent's chain id),
               _S (distance from root / parent chain length, 0..1)
  COLOR_0:     rgb = glow tint, a = glow weight (the runtime shaders drive emission with it)

Usage:
  blender -b --factory-startup -P blender/assets/jellyfish/build.py -- \
      [--export .build/raw/jellyfish.glb] [--meta .build/raw/jellyfish.meta.json] \
      [--preview docs/renders/phase3] [--samples 64] [--save .build/jellyfish.blend]
"""
import bpy, bmesh, math, random, sys, os, json
from mathutils import Vector, Quaternion

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(name, default=None):
    return argv[argv.index(name) + 1] if name in argv else default
SEED = 20261129
rng = random.Random(SEED)

# ----------------------------------------------------------------------------- dimensions
BELL_D = 1.1                       # bell diameter (owner: slightly wider)
LOBES = 14
P = 112                            # azimuth segments (8 per lobe)
N_TENT, N_ARMS, N_FINE, N_FRINGE = 16, 4, 44, 96

def clamp01(x): return max(0.0, min(1.0, x))
def smooth(e0, e1, x):
    t = clamp01((x - e0) / (e1 - e0)); return t * t * (3 - 2 * t)
def lerp(a, b, t): return a + (b - a) * t
def lerp3(a, b, t): return tuple(lerp(x, y, t) for x, y in zip(a, b))

def hexlin(h, a=1.0):
    h = h.lstrip("#"); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple((x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c) + (a,)

# palette sampled from the reference
TEAL, BLUE, LAV, PINK = hexlin("#3F8CD6"), hexlin("#6F8FE6"), hexlin("#A48DE8"), hexlin("#FF9AB0")
ORANGE, ROSE, VIOLET, DEEPV, GREEN, CYAN, YELLOW, MAGENTA, TEALG = (hexlin(h) for h in
    ("#FFA25C", "#FF86B8", "#7A55D8", "#4A2F9A", "#8CFFA8", "#8FF4FF", "#FFD27A", "#C04AD0", "#3FD0C0"))

# ----------------------------------------------------------------------------- mesh builder
class MB:
    """Raw mesh builder carrying custom float attributes and a glow-tint vertex colour."""
    def __init__(self, glow=1.0): self.v, self.f, self.col, self.attr, self.glow = [], [], [], {}, glow
    def vert(self, co, col=(1, 1, 1, 1), **a):
        col = (col[0], col[1], col[2], col[3] * self.glow)          # glow weight scale: owner asked for a calmer glow
        i = len(self.v); self.v.append((co[0], co[1], co[2])); self.col.append(col)
        for k, val in a.items(): self.attr.setdefault(k, {})[i] = val
        return i
    def face(self, *idx): self.f.append(idx)
    def build(self, name, smooth_shading=True):
        me = bpy.data.meshes.new(name); me.from_pydata(self.v, [], self.f); me.update()
        n = len(self.v)
        for k, d in self.attr.items():
            at = me.attributes.new(k, 'FLOAT', 'POINT'); at.data.foreach_set("value", [d.get(i, 0.0) for i in range(n)])
        ca = me.attributes.new("Col", 'FLOAT_COLOR', 'POINT')
        ca.data.foreach_set("color", [c for col in self.col for c in col])
        me.color_attributes.active_color = ca
        if smooth_shading:
            for p in me.polygons: p.use_smooth = True
        return me

def tri_count(me): return sum(len(p.vertices) - 2 for p in me.polygons)

# ----------------------------------------------------------------------------- bell
def build_profile():
    pts = []
    N1, rd, zd, Hd, thmax = 28, 0.428, 0.060, 0.395, 1.36
    for i in range(N1):
        th = thmax * i / N1
        pts.append((rd * math.sin(th), zd + Hd * math.cos(th) ** 0.85))
    end = (rd * math.sin(thmax), zd + Hd * math.cos(thmax) ** 0.85)
    ctrl = [pts[-1], end, (0.462, 0.128), (0.512, 0.066), (0.543, 0.024), (0.556, 0.004), (0.560, -0.010)]
    N2 = 16
    for k in range(N2):
        u = k / N2 * (len(ctrl) - 2)       # catmull-rom over ctrl[1:]
        i = int(u); t = u - i
        p0, p1, p2, p3 = ctrl[max(0, i)], ctrl[i + 1], ctrl[min(len(ctrl) - 1, i + 2)], ctrl[min(len(ctrl) - 1, i + 3)]
        pts.append(tuple(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t ** 3)
                         for a, b, c, d in zip(p0, p1, p2, p3)))
    pts.append(ctrl[-1])
    return pts

PROFILE = build_profile()
_cum = [0.0]
for a, b in zip(PROFILE, PROFILE[1:]): _cum.append(_cum[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
S_OF = [c / _cum[-1] for c in _cum]
M = len(PROFILE)
NORMALS = []
for i in range(M):
    a, b = PROFILE[max(0, i - 1)], PROFILE[min(M - 1, i + 1)]
    dr, dz = b[0] - a[0], b[1] - a[1]; l = math.hypot(dr, dz) or 1
    NORMALS.append((-dz / l, dr / l))           # outward / up-facing normal of the exumbrella

def thick(s): return 0.052 * (1 - s) ** 1.3 + 0.007

def bell_point(i, phi, d):
    """Point on the bell at profile index i, azimuth phi, depth d (0 = outer, 1 = inner surface)."""
    r, z = PROFILE[i]; s = S_OF[i]
    w = smooth(0.52, 1.0, s)
    lobe = math.cos(LOBES * phi)
    r *= 1 + w * 0.040 * lobe
    z += w * 0.020 * lobe + w ** 2 * 0.010 * math.sin(3 * LOBES * phi + 1.3) + w ** 3 * 0.006 * math.sin(7 * LOBES * phi)
    r += w ** 2 * 0.006 * math.sin(4 * LOBES * phi + 0.5)
    r *= 1 + 0.0055 * math.sin(36 * phi) * (1 - w) * min(1.0, s * 6)      # fine radial ribs
    nr, nz = NORMALS[i]; t = thick(s) * d
    r -= nr * t; z -= nz * t
    return Vector((r * math.cos(phi), r * math.sin(phi), z))

def bell_colour(s):
    if s < 0.45: c = lerp3(TEAL, BLUE, s / 0.45)
    elif s < 0.8: c = lerp3(BLUE, LAV, (s - 0.45) / 0.35)
    else: c = lerp3(LAV, PINK, (s - 0.8) / 0.2)
    return c[:3] + (0.25 + 0.75 * smooth(0.6, 1.0, s),)       # alpha = glow weight, strongest at the rim

def build_bell():
    B = MB(); out, inn = [], []
    for i in range(M):
        s = S_OF[i]
        if i == 0:
            vo = B.vert(bell_point(0, 0, 0), bell_colour(s), _RADIAL=0.0, _LOBE=1.0, _INNER=0.0); out.append([vo] * P)
            vi = B.vert(bell_point(0, 0, 1), bell_colour(s), _RADIAL=0.0, _LOBE=1.0, _INNER=1.0); inn.append([vi] * P)
            continue
        ro, ri = [], []
        for j in range(P):
            phi = 2 * math.pi * j / P
            ro.append(B.vert(bell_point(i, phi, 0), bell_colour(s), _RADIAL=s, _LOBE=math.cos(LOBES * phi), _INNER=0.0))
            ri.append(B.vert(bell_point(i, phi, 1), bell_colour(s), _RADIAL=s, _LOBE=math.cos(LOBES * phi), _INNER=1.0))
        out.append(ro); inn.append(ri)
    for grid in (out, inn):
        for i in range(M - 1):
            for j in range(P):
                a, b, c, d = grid[i][j], grid[i][(j + 1) % P], grid[i + 1][(j + 1) % P], grid[i + 1][j]
                if i == 0: B.face(a, c, d)
                else: B.face(a, b, c, d)
    for j in range(P):                                           # rim joins outer to inner
        B.face(out[-1][j], out[-1][(j + 1) % P], inn[-1][(j + 1) % P], inn[-1][j])
    bm = bmesh.new(); me0 = B.build("tmp"); bm.from_mesh(me0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me0); bm.free()
    me0.name = "Jelly_Bell"
    for p in me0.polygons: p.use_smooth = True
    return me0

# ----------------------------------------------------------------------------- generic tube / ribbon
def frames(pts):
    T = []
    for i in range(len(pts)):
        a, b = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        T.append((b - a).normalized())
    N = Vector((1, 0, 0)) if abs(T[0].x) < 0.9 else Vector((0, 1, 0))
    N = (N - T[0] * N.dot(T[0])).normalized(); out = []
    for t in T:
        N = (N - t * N.dot(t))
        N = N.normalized() if N.length > 1e-6 else Vector((1, 0, 0))
        out.append((t, N, t.cross(N)))
    return out

def tube(B, pts, radii, sides, attr_fn, col_fn, cap=True):
    fr = frames(pts); rings = []; n = len(pts)
    for i, (p, (t, N, Bn)) in enumerate(zip(pts, fr)):
        u = i / (n - 1); ring = []
        for k in range(sides):
            a = 2 * math.pi * k / sides
            ring.append(B.vert(p + (N * math.cos(a) + Bn * math.sin(a)) * radii[i], col_fn(i, u), **attr_fn(i, u)))
        rings.append(ring)
    for i in range(n - 1):
        for k in range(sides):
            B.face(rings[i][k], rings[i][(k + 1) % sides], rings[i + 1][(k + 1) % sides], rings[i + 1][k])
    if cap:
        tip = B.vert(pts[-1] + fr[-1][0] * radii[-1], col_fn(n - 1, 1.0), **attr_fn(n - 1, 1.0))
        for k in range(sides): B.face(rings[-1][k], rings[-1][(k + 1) % sides], tip)
    return rings

def ribbon(B, pts, widths, side0, nx, amp, freq, phase, attr_fn, col_fn, curl=0.0, edge_out=None):
    """Frilled ribbon along a centre line: lateral frills + out-of-plane ruffles, edge-weighted."""
    fr = frames(pts); n = len(pts); S = side0.normalized(); rows = []
    for i, (p, (t, _, _)) in enumerate(zip(pts, fr)):
        S = (S - t * S.dot(t)).normalized(); Nrm = t.cross(S); u = i / (n - 1); row = []
        for j in range(nx + 1):
            q = (j / nx - 0.5) * 2; e = abs(q)
            lat = q * widths[i] * 0.5 * (1 + 0.34 * e * (math.sin(freq * 1.37 * u * 6.283 + phase + q * 2.1) + 0.5 * math.sin(freq * 2.9 * u * 6.283 + 2 * phase)))
            oop = amp * (e ** 1.3) * (math.sin(freq * u * 6.283 + phase + q * 1.7) + 0.65 * math.sin(freq * 2.3 * u * 6.283 + 1.7 * phase + q)) / 1.4
            oop *= (0.35 + 0.65 * smooth(0, 0.2, u))
            oop += curl * widths[i] * q * q
            c = col_fn(i, u, e)
            vi = B.vert(p + S * lat + Nrm * oop, c, **attr_fn(i, u)); row.append(vi)
            if edge_out is not None and (j == 0 or j == nx): edge_out.append(Vector(B.v[vi]))
        rows.append(row)
    for i in range(n - 1):
        for j in range(nx): B.face(rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j])
    return rows

def rot_z(v, a): return Vector((v.x * math.cos(a) - v.y * math.sin(a), v.x * math.sin(a) + v.y * math.cos(a), v.z))

# ----------------------------------------------------------------------------- canals, ring, gonads, photophores
def build_canals():
    B = MB(0.65)
    for k in range(16):                                           # 16 radial canals under the exumbrella
        phi = 2 * math.pi * (k + 0.5) / 16
        idx = range(7, M - 3, 2)
        pts = [bell_point(i, phi, 0.5) for i in idx]
        rad = [0.0032 * (1 - 0.4 * S_OF[i]) for i in idx]
        tube(B, pts, rad, 4, lambda i, u: {}, lambda i, u: (ROSE[:3] + (0.35 + 0.5 * u,)))
    ring = [bell_point(M - 4, 2 * math.pi * j / 160, 0.6) for j in range(161)]   # the ring canal
    tube(B, ring, [0.0045] * len(ring), 5, lambda i, u: {}, lambda i, u: (ORANGE[:3] + (1.0,)), cap=False)
    return B.build("Jelly_Canals")

def ico(B, c, r, col, subdiv=0):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=r)
    idx = [B.vert(c + v.co, col) for v in bm.verts]
    for f in bm.faces: B.face(*[idx[v.index] for v in f.verts])
    bm.free()

def build_ring_beads():
    """Beaded orange/pink glowing band seen through the lower bell (reference) + a margin bead row."""
    B = MB(0.65)
    for j in range(110):                                          # margin row
        phi = 2 * math.pi * j / 110 + rng.uniform(-0.01, 0.01)
        c = bell_point(M - 3, phi, 0.3)
        ico(B, c, rng.uniform(0.006, 0.010), (lerp3(ROSE, ORANGE, rng.random())[:3] + (1.0,)), 0)
    for row, (idx, n, r0, r1, dd) in enumerate(((M - 8, 130, 0.007, 0.013, 1.35), (M - 11, 100, 0.006, 0.011, 1.45))):
        for j in range(n):                                        # inner band: dense, irregular, hangs below the dome
            phi = 2 * math.pi * j / n + rng.uniform(-0.03, 0.03)
            c = bell_point(idx + rng.randint(-1, 1), phi, dd) + Vector((0, 0, -0.015 - 0.01 * rng.random()))
            c *= Vector((0.93, 0.93, 1))
            ico(B, c, rng.uniform(r0, r1), (lerp3(ORANGE, ROSE, rng.random())[:3] + (1.0,)), 1)
    return B.build("Jelly_RingBeads")

def build_gonads():
    B = MB(0.65)
    for k in range(4):                                            # four horseshoe gonads
        c0 = math.pi / 4 + k * math.pi / 2; span = math.radians(118)
        i = 13; pts = []; rad = []
        for m in range(41):
            u = m / 40; phi = c0 + (u - 0.5) * span
            wob = 1 + 0.10 * math.sin(u * math.pi * 3 + k)
            p = bell_point(i + int(3 * math.sin(u * math.pi)), phi, 1.12)
            pts.append(p * Vector((wob, wob, 1))); rad.append(0.011 + 0.014 * math.sin(u * math.pi) ** 0.7)
        tube(B, pts, rad, 6, lambda i, u: {}, lambda i, u: (lerp3(ROSE, ORANGE, u)[:3] + (0.55,)))
    return B.build("Jelly_Gonads")

def build_photophores():
    B = MB(0.65); pal = [(GREEN, .32), (ROSE, .28), (ORANGE, .22), (CYAN, .18)]
    for _ in range(260):
        s_i = int(M * (0.10 + 0.90 * rng.random() ** 0.9)) - 1
        s_i = max(6, min(M - 4, s_i)); phi = rng.uniform(0, 2 * math.pi)
        c = bell_point(s_i, phi, -0.18)
        q = rng.random(); acc = 0
        for col, wt in pal:
            acc += wt
            if q <= acc: break
        ico(B, c, rng.uniform(0.0035, 0.0085), col[:3] + (rng.uniform(0.6, 1.0),))
    glints = rng.sample(ARM_EDGE, min(200, len(ARM_EDGE))) + rng.sample(FRILL_PTS, min(240, len(FRILL_PTS)))
    for p in glints:                                              # orange glints along the frilled arms and the central mass
        ico(B, p, rng.uniform(0.0028, 0.0058), (lerp3(ORANGE, ROSE, rng.random() ** 2)[:3] + (1.0,)))
    return B.build("Jelly_Photophores")

# ----------------------------------------------------------------------------- manubrium (the glowing frilled mass)
FRILL_PTS = []
def build_manubrium():
    B = MB(0.65)
    pts = [Vector((0.012 * math.sin(i), 0, 0.16 - i * 0.012)) for i in range(0, 28)]
    rad = [0.062 + 0.040 * smooth(0, 1, i / 27) + 0.008 * math.sin(i * 1.3) for i in range(28)]
    tube(B, pts, rad, 12, lambda i, u: {}, lambda i, u: (lerp3(VIOLET, ROSE, u)[:3] + (0.10 + 0.25 * u,)), cap=False)
    # clumpy lettuce-frill mass (reference: wide, bright orange-pink clusters ~0.45 m across, 0.13-0.32 m below the margin)
    for k in range(15):
        a0 = 2 * math.pi * k / 15 + rng.uniform(-0.15, 0.15)
        rr = rng.uniform(0.09, 0.23); z0 = rng.uniform(-0.11, -0.19); L = rng.uniform(0.12, 0.22)
        pts = []
        for m in range(22):
            u = m / 21
            ang = a0 + 0.7 * u * (1 if k % 2 else -1)
            pts.append(Vector((math.cos(ang), math.sin(ang), 0)) * (rr + 0.05 * math.sin(u * 4 + k)) + Vector((0, 0, z0 - L * u)))
        wid = [0.10 * (0.45 + 0.55 * math.sin(math.pi * min(1, (i / 21) * 1.1 + 0.08))) + 0.02 for i in range(22)]
        ribbon(B, pts, wid, Vector((math.cos(a0 + 1.57), math.sin(a0 + 1.57), 0)), 6, 0.042, 11 + rng.random() * 6, rng.uniform(0, 6),
               lambda i, u: {}, lambda i, u, e: (lerp3(lerp3(VIOLET, ROSE, 0.35 + 0.3 * u), ORANGE, clamp01(e * e * 1.2))[:3] + (clamp01(0.12 + 0.88 * e ** 1.6),)), curl=0.45, edge_out=FRILL_PTS)
    return B.build("Jelly_Manubrium")

# ----------------------------------------------------------------------------- oral arms
ARM_META = []
ARM_EDGE = []
def build_oral_arms():
    B = MB()
    lens = [1.62, 1.52, 1.40, 1.32]; tilt = [1.0, -0.8, 0.55, -0.35]       # two big arms swing out, as in the reference
    for k in range(N_ARMS):
        a0 = math.pi / 4 + k * math.pi / 2 + rng.uniform(-0.15, 0.15); L = lens[k]
        out = Vector((math.cos(a0), math.sin(a0), 0)); side = Vector((-math.sin(a0), math.cos(a0), 0))
        root = out * 0.10 + Vector((0, 0, -0.20))
        pts = []
        for m in range(92):
            u = m / 91
            sw = tilt[k] * 0.5 * u ** 1.25
            pts.append(root + out * (0.10 * u + sw * 0.7) + side * (0.14 * math.sin(u * 3.1 + k * 1.3) * u + sw * 0.55) + Vector((0, 0, -L * u * (1 - 0.1 * abs(tilt[k]) * u))))
        wid = [0.17 * (1 - 0.8 * u) ** 1.1 * (1 + 0.18 * math.sin(u * 17 + k)) + 0.014 for u in (m / 91 for m in range(92))]
        ribbon(B, pts, wid, Vector((math.cos(a0 + 1.2), math.sin(a0 + 1.2), 0)), 12, 0.046, 5.5 + 0.8 * k, rng.uniform(0, 6),
               lambda i, u, k=k: {"_STRAND": float(N_TENT + k), "_S": u},
               lambda i, u, e: (lerp3(BLUE, VIOLET, smooth(0.0, 0.7, u))[:3] + (clamp01(0.10 + 0.90 * e ** 2.2) * (1 - 0.45 * u),)), curl=0.55, edge_out=ARM_EDGE)
        ARM_META.append(dict(chain=N_TENT + k, length=L, root=[round(c, 4) for c in root], spine=[[round(c, 3) for c in pts[i]] for i in range(0, len(pts), 6)]))
    return B.build("Jelly_OralArms")

# ----------------------------------------------------------------------------- tentacles, fine strands, fringe
TENT_META = []
STYLES = ["sinuous"] * 8 + ["straightish"] * 3 + ["wavy"] * 2 + ["curl"] * 3          # 16 main tentacles
SCHEMES = {                                   # three-stop gradients root -> mid -> tip (reference palette)
    "violet_flame": [DEEPV, VIOLET, ORANGE], "blue_teal": [BLUE, TEALG, hexlin("#6FD8E8")], "rose_gold": [VIOLET, ROSE, YELLOW],
    "deep_bead": [DEEPV, DEEPV, VIOLET], "lilac_pink": [LAV, ROSE, PINK], "amber_thread": [ORANGE, YELLOW, YELLOW],
    "midnight": [DEEPV, BLUE, LAV]}
CURRENT_PSI = 1.1                             # shared water current: every strand bends the same way, so they sway as one family

def make_params(style, r):
    p = dict(a0=r.uniform(0.2, 0.55), pull=r.uniform(0.7, 1.3), psi0=CURRENT_PSI + r.uniform(-0.8, 0.8), twist=r.uniform(-0.5, 0.5),
             f1=r.uniform(0.6, 1.2), f2=r.uniform(1.6, 2.4), p1=r.uniform(0, 6.283), p2=r.uniform(0, 6.283),
             A1=r.uniform(0.35, 0.9), A2=r.uniform(0.08, 0.28), coilK=0.0, coilW=0.0)
    if style == "straightish": p.update(A1=r.uniform(0.12, 0.3), A2=0.05, pull=r.uniform(1.0, 1.5))
    elif style == "wavy": p.update(f1=r.uniform(1.5, 2.3), A1=r.uniform(0.6, 1.0))
    elif style == "curl": p.update(coilK=r.uniform(3.5, 5.5), coilW=r.uniform(6.0, 9.0))      # one soft curl at the tip
    return p

def jitter_params(p, r):
    """A fine thread follows its parent tentacle with small differences, so the bundle flows together."""
    q = dict(p); q["a0"] *= r.uniform(0.85, 1.2); q["A1"] *= r.uniform(0.8, 1.2); q["A2"] *= r.uniform(0.7, 1.3)
    q["p1"] += r.uniform(-0.5, 0.5); q["p2"] += r.uniform(-0.6, 0.6); q["psi0"] += r.uniform(-0.3, 0.3); q["pull"] *= r.uniform(0.85, 1.15)
    return q

def walk_path(root, outdir, L, n, p):
    """Centreline from integrated curvature (exact length L): gentle sinusoidal bends about a shared current,
    optional soft tip curl, and a gravity pull so every strand hangs."""
    step = L / (n - 1)
    d = (outdir * math.sin(p["a0"]) + Vector((0, 0, -1)) * math.cos(p["a0"])).normalized()
    pts = [Vector(root)]
    for i in range(1, n):
        u = i / (n - 1); sdist = u * L
        side = d.cross(Vector((1, 0, 0)) if abs(d.z) > 0.9 else Vector((0, 0, 1))).normalized(); up = d.cross(side)
        psi = p["psi0"] + p["twist"] * u
        bend = p["A1"] * math.sin(6.283 * p["f1"] * u + p["p1"]) + p["A2"] * math.sin(6.283 * p["f2"] * u + p["p2"])
        d = Quaternion(side * math.cos(psi) + up * math.sin(psi), bend * step) @ d
        if p["coilK"] and u > 0.7:
            w = smooth(0.7, 0.85, u); cw = p["coilW"] * sdist
            d = Quaternion(side * math.cos(cw) + up * math.sin(cw), p["coilK"] * w * step) @ d
        d = (d + Vector((0, 0, -1)) * p["pull"] * step).normalized()
        if d.z > -0.3: d = (d + Vector((0, 0, -1)) * (0.35 + 0.3 * (d.z + 0.3))).normalized()
        pts.append(pts[-1] + d * step)
    return pts

def strand_look(r, thick, scheme_name=None):
    """Thickness profile + colour scheme per strand: varied, but within one family."""
    r0 = r.uniform(0.0080, 0.0125) if thick else r.uniform(0.0032, 0.0055)
    nodular = thick and r.random() < 0.25
    nf, nph, namp = r.uniform(6, 11), r.uniform(0, 6.283), r.uniform(0.4, 0.7)
    nod = (lambda u: max(0.0, math.sin(6.283 * nf * u + nph)) ** 4) if nodular else (lambda u: 0.0)
    if scheme_name is None:
        scheme_name = r.choice(["deep_bead", "deep_bead", "violet_flame", "midnight"] if thick
                               else ["blue_teal", "blue_teal", "lilac_pink", "rose_gold", "violet_flame", "midnight", "amber_thread"])
    scheme = SCHEMES[scheme_name]; gamma, bf, bph, bamp = r.uniform(0.9, 1.3), r.uniform(6, 14), r.uniform(0, 6.283), r.uniform(0.05, 0.12)
    taper = r.uniform(0.75, 0.9); tp = r.uniform(1.0, 1.3)
    def radius(u): return r0 * (1 - taper * u) ** tp * (1 + namp * nod(u)) + 0.0007
    def colour(u):
        pp = clamp01(u) ** gamma
        c = lerp3(scheme[0], scheme[1], pp / 0.5) if pp < 0.5 else lerp3(scheme[1], scheme[2], (pp - 0.5) / 0.5)
        k = 1 + bamp * math.sin(6.283 * bf * u + bph)
        glow = 0.16 + 0.50 * smooth(0.25, 1.0, u) + (0.4 * nod(u) if nodular else 0.0)
        return tuple(clamp01(x * k) for x in c[:3]) + (clamp01(glow),)
    return radius, colour, scheme_name

TENT_PARAMS = []; TENT_SCHEME = []
def build_tentacles():
    B = MB()
    base = [2 * math.pi * (i + 0.5) / N_TENT + rng.uniform(-0.12, 0.12) for i in range(N_TENT)]
    styles = list(STYLES); rng.shuffle(styles)
    for k, phi in enumerate(base):
        L = rng.uniform(1.65, 2.25)
        root = bell_point(M - 2, phi, 0.5); od = Vector((math.cos(phi), math.sin(phi), 0))
        n = 64; prm = make_params(styles[k], rng); pts = walk_path(root, od, L, n, prm)
        radius, colour, sname = strand_look(rng, k % 3 != 2)
        TENT_PARAMS.append(prm); TENT_SCHEME.append(sname)
        tube(B, pts, [radius(m / (n - 1)) for m in range(n)], 5, lambda i, u, k=k: {"_STRAND": float(k), "_S": u}, lambda i, u: colour(u))
        TENT_META.append(dict(chain=k, length=L, root=[round(c, 4) for c in root], phi=round(phi, 4), style=styles[k], scheme=sname,
                              spine=[[round(c, 3) for c in pts[i]] for i in range(0, n, 4)]))
    return B.build("Jelly_Tentacles")

def build_fine():
    B = MB()
    for k in range(N_FINE):
        parent = k % N_TENT; pm = TENT_META[parent]
        phi = pm["phi"] + rng.uniform(-0.16, 0.16)
        L = rng.uniform(0.5, 1.5) * (pm["length"] / 1.9)
        root = bell_point(M - 2, phi, 0.5); od = Vector((math.cos(phi), math.sin(phi), 0))
        n = 24; pts = walk_path(root, od, L, n, jitter_params(TENT_PARAMS[parent], rng))
        sch = TENT_SCHEME[parent] if rng.random() < 0.6 else None            # mostly the parent's colours, some accents
        if sch in ("deep_bead",): sch = "midnight"
        radius, colour, _ = strand_look(rng, False, sch)
        tube(B, pts, [radius(m / (n - 1)) * 0.5 + 0.0004 for m in range(n)], 4,
             lambda i, u, p=parent, L=L, pl=pm["length"]: {"_STRAND": float(p), "_S": u * L / pl}, lambda i, u: colour(u))
    return B.build("Jelly_FineStrands")

def build_fringe():
    """Short frayed filaments around the skirt (tattered on one side, like the reference)."""
    B = MB()
    for k in range(N_FRINGE):
        phi = 2 * math.pi * k / N_FRINGE + rng.uniform(-0.02, 0.02)
        frayed = 1.0 + 3.0 * max(0.0, math.cos(phi - 2.9)) ** 2          # extra long on the left, like the reference
        L = rng.uniform(0.05, 0.13) * frayed
        root = bell_point(M - 1, phi, 0.3); od = Vector((math.cos(phi), math.sin(phi), 0))
        pts = [root + od * (0.07 * frayed * (m / 4) ** 1.2) + Vector((0, 0, -L * (m / 4) * 0.8 + 0.01 * math.sin(k + m))) for m in range(5)]
        tube(B, pts, [0.0018 * (1 - m / 5) + 0.0003 for m in range(5)], 3, lambda i, u, k=k: {"_STRAND": 100.0 + (k % 8), "_S": u},
             lambda i, u: (lerp3(PINK, LAV, u)[:3] + (0.5,)))
    return B.build("Jelly_Fringe")

# ----------------------------------------------------------------------------- assembly + materials
def export_materials():
    mats = {}
    def mk(name, base, alpha=1.0, rough=0.5, emit=None, emit_s=0.0, blend=False):
        m = bpy.data.materials.new(name); m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = base; b.inputs["Alpha"].default_value = alpha; b.inputs["Roughness"].default_value = rough
        if emit is not None:
            b.inputs["Emission Color"].default_value = emit; b.inputs["Emission Strength"].default_value = emit_s
        if blend: m.blend_method = 'BLEND'
        m.use_backface_culling = False
        mats[name] = m
    mk("JellyBell", hexlin("#8FA6E8"), 0.32, 0.18, hexlin("#7A8FE8"), 0.4, True)
    mk("JellyGlow", hexlin("#FFA25C"), 1.0, 0.4, hexlin("#FFA25C"), 1.0)
    mk("JellyArms", hexlin("#8A6AE0"), 0.6, 0.4, hexlin("#FF9A8A"), 0.5, True)
    mk("JellyManubrium", hexlin("#8A5AD0"), 0.7, 0.4, hexlin("#FF9A8A"), 0.8, True)
    mk("JellyStrands", hexlin("#5A3AB0"), 0.7, 0.5, hexlin("#6A4BD0"), 0.3, True)
    mk("JellyPhotophores", hexlin("#CFFFE0"), 1.0, 0.3, hexlin("#CFFFE0"), 2.0)
    return mats

def assemble():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    mats = export_materials()
    root = bpy.data.objects.new("Jellyfish", None); bpy.context.scene.collection.objects.link(root)
    parts = [("bell", build_bell, "JellyBell"), ("canals", build_canals, "JellyGlow"), ("ringbeads", build_ring_beads, "JellyGlow"),
             ("gonads", build_gonads, "JellyGlow"),
             ("manubrium", build_manubrium, "JellyManubrium"), ("oralarms", build_oral_arms, "JellyArms"), ("photophores", build_photophores, "JellyPhotophores"),
             ("tentacles", build_tentacles, "JellyStrands"), ("fine", build_fine, "JellyStrands"), ("fringe", build_fringe, "JellyStrands")]
    stats = {}; objs = {}
    for key, fn, mname in parts:
        me = fn(); ob = bpy.data.objects.new(me.name, me); ob.parent = root
        me.materials.append(mats[mname]); bpy.context.scene.collection.objects.link(ob)
        stats[me.name] = dict(verts=len(me.vertices), tris=tri_count(me)); objs[key] = ob
    stats["_total_tris"] = sum(v["tris"] for k, v in stats.items() if not k.startswith("_"))
    return root, objs, stats

def validate(objs):
    """Hard checks of the blueprint anatomy + rig data; raises on failure."""
    def attr_vals(ob, name):
        a = ob.data.attributes[name]; v = [0.0] * len(a.data); a.data.foreach_get("value", v); return v
    ok = []
    def check(cond, msg):
        ok.append((bool(cond), msg))
        if not cond: print("VALIDATE FAIL:", msg)
    check(LOBES in (12, 13, 14, 15, 16), f"marginal lobes {LOBES} in 12-16")
    ratio = BELL_D / PROFILE[0][1]; check(2.2 <= ratio <= 2.6, f"bell diameter:height {ratio:.2f} in 2.2-2.6 (owner: wider)")
    bell = objs["bell"]; rad = attr_vals(bell, "_RADIAL"); lobe = attr_vals(bell, "_LOBE"); inn = attr_vals(bell, "_INNER")
    check(min(rad) >= 0 and max(rad) <= 1.0001, "_RADIAL within 0..1"); check(min(lobe) >= -1.0001 and max(lobe) <= 1.0001, "_LOBE within -1..1")
    check(set(round(v) for v in inn) == {0, 1}, "_INNER has both surfaces")
    check(len(TENT_META) == N_TENT and 12 <= N_TENT <= 18, f"{N_TENT} tentacles in 12-18")
    check(all(1.5 * BELL_D <= t["length"] <= 2.1 * BELL_D for t in TENT_META), "tentacle lengths 1.5-2.1x bell diameter")
    check(len(ARM_META) == 4 and all(1.2 * BELL_D <= a["length"] <= 1.6 * BELL_D for a in ARM_META), "4 oral arms 1.2-1.6x bell diameter")
    for key in ("tentacles", "fine", "oralarms", "fringe"):
        o = objs[key]; st = attr_vals(o, "_STRAND"); sv = attr_vals(o, "_S")
        check(min(sv) >= -1e-6 and max(sv) <= 1.0001, f"{key}: _S within 0..1")
        ids = set(int(v) for v in st)
        lim = set(range(N_TENT + N_ARMS)) | set(range(100, 108))
        check(ids <= lim, f"{key}: _STRAND ids valid {sorted(ids)[:6]}...")
    n = sum(1 for o in objs.values() for _ in [0])
    bad = [m for c, m in ok if not c]
    print("VALIDATE", "OK" if not bad else "FAILED", f"({len(ok) - len(bad)}/{len(ok)} checks)")
    if bad: raise SystemExit(1)

def write_meta(path, stats):
    xs = [v for o in bpy.context.scene.objects if o.type == 'MESH' for v in (o.matrix_world @ Vector(c) for c in o.bound_box)]
    lo = Vector((min(v.x for v in xs), min(v.y for v in xs), min(v.z for v in xs)))
    hi = Vector((max(v.x for v in xs), max(v.y for v in xs), max(v.z for v in xs)))
    meta = dict(seed=SEED, units="m", up="z (glTF export converts to Y-up)",
                bell=dict(diameter=BELL_D, lobes=LOBES, height=round(PROFILE[0][1], 4), ratio=round(BELL_D / PROFILE[0][1], 3)),
                counts=dict(tentacles=N_TENT, oral_arms=N_ARMS, fine_strands=N_FINE, fringe=N_FRINGE),
                chains=TENT_META + ARM_META, bounds=dict(min=[round(c, 3) for c in lo], max=[round(c, 3) for c in hi]),
                attributes=dict(bell=["_RADIAL", "_LOBE(cos 14phi)"], strands=["_STRAND(chain id; 100+ = fringe)", "_S"], color="COLOR_0 rgb tint, a glow weight"),
                stats=stats)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    json.dump(meta, open(path, "w"), indent=1)

def export_glb(path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_attributes=True, export_colors=True, export_extras=False,
                              export_cameras=False, export_lights=False, export_animations=False, export_yup=True)

# ----------------------------------------------------------------------------- preview (Cycles; swaps in rich emission/translucency shaders)
def node_mat(name, build):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); sh = build(nt); nt.links.new(sh, out.inputs[0]); m.use_backface_culling = False
    return m

def prev_materials():
    def attr(nt, name):
        a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_type = 'GEOMETRY'; a.attribute_name = name; return a
    def emit_mix(nt, col, strength, fac):
        em = nt.nodes.new("ShaderNodeEmission"); nt.links.new(col, em.inputs[0]); em.inputs[1].default_value = strength
        tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader")
        if isinstance(fac, float): mx.inputs[0].default_value = fac
        else: nt.links.new(fac, mx.inputs[0])
        nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2]); return mx.outputs[0]
    def bell(nt):
        rad = attr(nt, "_RADIAL"); inn = attr(nt, "_INNER"); ramp = nt.nodes.new("ShaderNodeValToRGB"); nt.links.new(rad.outputs["Fac"], ramp.inputs[0])
        cr = ramp.color_ramp; cr.elements[0].position = 0.0; cr.elements[0].color = hexlin("#1E8FC0")
        cr.elements.new(0.30).color = hexlin("#2F6FD8"); cr.elements.new(0.58).color = hexlin("#5B6EE2"); cr.elements.new(0.82).color = hexlin("#9A70E0"); cr.elements.new(1.0).color = hexlin("#FF8FB0")
        pale = nt.nodes.new("ShaderNodeMix"); pale.data_type = 'RGBA'
        im = nt.nodes.new("ShaderNodeMath"); im.operation = "MULTIPLY"; im.inputs[1].default_value = 0.28; nt.links.new(inn.outputs["Fac"], im.inputs[0]); nt.links.new(im.outputs[0], pale.inputs[0]); nt.links.new(ramp.outputs[0], pale.inputs[6]); pale.inputs[7].default_value = hexlin("#A8A0E8")
        lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs[0].default_value = 0.45
        m = nt.nodes.new("ShaderNodeMath"); m.operation = 'MULTIPLY_ADD'; nt.links.new(lw.outputs["Fresnel"], m.inputs[0]); m.inputs[1].default_value = 0.9; m.inputs[2].default_value = 0.10
        m2 = nt.nodes.new("ShaderNodeMath"); m2.operation = 'MULTIPLY'; nt.links.new(rad.outputs["Fac"], m2.inputs[0]); m2.inputs[1].default_value = 0.30
        m3 = nt.nodes.new("ShaderNodeMath"); nt.links.new(m.outputs[0], m3.inputs[0]); nt.links.new(m2.outputs[0], m3.inputs[1])
        m4 = nt.nodes.new("ShaderNodeMath"); m4.operation = 'MULTIPLY_ADD'; nt.links.new(inn.outputs["Fac"], m4.inputs[0]); m4.inputs[1].default_value = 0.06
        nt.links.new(m3.outputs[0], m4.inputs[2])
        return emit_mix(nt, pale.outputs[2], 0.5, m4.outputs[0])
    def glow(strength, fac):
        def f(nt):
            c = attr(nt, "Col"); return emit_mix(nt, c.outputs["Color"], strength, fac)
        return f
    def sheet(strength, base_fac):
        def f(nt):
            c = attr(nt, "Col"); fac = nt.nodes.new("ShaderNodeMath"); fac.operation = 'MULTIPLY_ADD'
            nt.links.new(c.outputs["Alpha"], fac.inputs[0]); fac.inputs[1].default_value = 0.6; fac.inputs[2].default_value = base_fac
            return emit_mix(nt, c.outputs["Color"], strength, fac.outputs[0])
        return f
    return dict(JellyBell=node_mat("pv_bell", bell), JellyGlow=node_mat("pv_glow", glow(0.75, 0.9)),
                JellyManubrium=node_mat("pv_manu", sheet(1.05, 0.28)), JellyArms=node_mat("pv_arms", sheet(1.1, 0.20)), JellyStrands=node_mat("pv_strands", sheet(1.2, 0.55)),
                JellyPhotophores=node_mat("pv_photo", glow(1.35, 0.95)))

def world_and_render(samples, res):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples; sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 2; sc.cycles.transparent_max_bounces = 24; sc.cycles.use_adaptive_sampling = True
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'None'
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld"); bg = nt.nodes.new("ShaderNodeBackground"); tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); ramp = nt.nodes.new("ShaderNodeValToRGB")
    nt.links.new(tc.outputs["Window"], sep.inputs[0]); nt.links.new(sep.outputs["Y"], ramp.inputs[0]); nt.links.new(ramp.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs[0])
    ramp.color_ramp.elements[0].color = hexlin("#040B18"); ramp.color_ramp.elements[1].color = hexlin("#10426F"); bg.inputs[1].default_value = 0.9
    sc.use_nodes = True; ct = sc.node_tree; ct.nodes.clear()
    rl = ct.nodes.new("CompositorNodeRLayers"); gl = ct.nodes.new("CompositorNodeGlare"); gl.glare_type = 'FOG_GLOW'
    gl.threshold = 0.85; gl.mix = -0.74; gl.size = 6; co = ct.nodes.new("CompositorNodeComposite")
    ct.links.new(rl.outputs["Image"], gl.inputs[0]); ct.links.new(gl.outputs[0], co.inputs[0])

def render_view(name, outdir, yaw_deg, elev_deg, dist, centre_z, fov=40.0, aspect_res=None):
    sc = bpy.context.scene; cam = bpy.data.objects.get("PV_cam")
    if cam is None:
        cd = bpy.data.cameras.new("PV_cam"); cam = bpy.data.objects.new("PV_cam", cd); sc.collection.objects.link(cam); sc.camera = cam
    cam.data.sensor_fit = 'VERTICAL'; cam.data.angle = math.radians(fov); cam.data.clip_end = 60
    y, e = math.radians(yaw_deg), math.radians(elev_deg)
    tgt = Vector((0, 0, centre_z))
    cam.location = tgt + Vector((math.sin(y) * math.cos(e), -math.cos(y) * math.cos(e), math.sin(e))) * dist
    cam.rotation_euler = (tgt - cam.location).to_track_quat('-Z', 'Y').to_euler()
    sc.render.filepath = os.path.join(outdir, name); bpy.ops.render.render(write_still=True); print("RENDERED", sc.render.filepath)

def preview(outdir, samples):
    os.makedirs(outdir, exist_ok=True)
    pm = prev_materials()
    for o in bpy.context.scene.objects:
        if o.type == 'MESH':
            key = o.material_slots[0].material.name; o.material_slots[0].material = pm[key]
    sc = bpy.context.scene
    world_and_render(samples, (760, 950))
    # full-body views at viewing distance (whole organism in frame; camera level with the bell, never below it)
    for nm, yaw, elev in (("front", 0, 4), ("three_quarter", -35, 6), ("side", -90, 3), ("back_three_quarter", 145, 6)):
        render_view(f"jelly_{nm}.png", outdir, yaw, elev, 5.6, -0.95)
    # storyboard-style landscape framing (opening chapter distance 4.5 m)
    world_and_render(samples, (1280, 720))
    render_view("jelly_opening_framing.png", outdir, -25, 6, 4.5, -0.80)

if __name__ == "__main__":
    root, objs, stats = assemble()
    print("TRIS", stats["_total_tris"], {k: v["tris"] for k, v in stats.items() if not k.startswith("_")})
    validate(objs)
    if arg("--meta"): write_meta(arg("--meta"), stats)
    if arg("--export"): export_glb(arg("--export"))
    if arg("--save"): bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(arg("--save")))
    if arg("--preview"): preview(arg("--preview"), int(arg("--samples", 48)))
