"""Phase 4: the Gate (hero arch of the abyssal basin) -> .build/raw/gate.glb   (gate_L0/L1/L2).

A natural rock arch ~52 m wide / ~30 m tall, swept along a half circle with a varying, heavily displaced cross-section
(large bites, ridged fractures, stepped strata); legs continue below z=0 so they bury into the basin floor.
Local origin = arch centre on the ground plane; arch lies in the XZ plane (open toward -Y/+Y).
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../lib"))
from common import *
SEED = 7071
def make_gate(lod):
    r = random.Random(SEED); off = Vector((r.uniform(0, 50), r.uniform(0, 50), r.uniform(0, 50)))
    pn, rn = (200, 100, 44)[lod], (44, 26, 12)[lod]; R, m0 = 26.0, 5.6; B = MB(); rings = []
    for i in range(pn + 1):
        t = -0.14 + (math.pi + 0.28) * i / pn; ctr = Vector((R * math.cos(t), 0, R * math.sin(t))); rad = Vector((math.cos(t), 0, math.sin(t)))
        mr = m0 * (1 + 0.30 * fbm(t * 2.2 + off.x, 0.5, off.y, 2) + 0.55 * smooth(0.72, 1.0, abs(math.cos(t))))        # thicker legs
        ring = []
        for j in range(rn):
            a = 2 * math.pi * j / rn; loc = rad * math.cos(a) + Vector((0, 1.15 * math.sin(a), 0)); p = ctr + loc * mr
            d = 2.4 * fbm(p.x * 0.10 + off.x, p.y * 0.10 + off.y, p.z * 0.10 + off.z, 3) + 1.0 * (ridged(p.x * 0.30 + off.x, p.y * 0.30, p.z * 0.30 + off.z, 3) - 0.6)
            d += 0.25 * fbm(p.x * 1.2 + off.x, p.y * 1.2, p.z * 1.2 + off.z, 2) - 0.9 * smooth(0.8, 1.0, (p.z * 0.16 + off.z) % 1.0)
            q = p + loc * d; n = max(0.0, loc.z)                                                                 # up-facing -> silt
            band = smooth(0.8, 1.0, (p.z * 0.16 + off.z) % 1.0)
            c = lerp3(ROCK_DARK, ROCK_MID, 0.35 + 0.35 * fbm(p.x * 0.2, p.y * 0.2, p.z * 0.2, 2) - 0.2 * band)
            c = lerp3(c + (1,), SILT, 0.45 * n)[:3]; c = tuple(x * (0.7 + 0.3 * smooth(-3, 12, p.z)) for x in c)
            ring.append(B.vert(q, c + (0.0,)))
        rings.append(ring)
    for i in range(pn):
        for j in range(rn): B.face(rings[i][j], rings[i][(j + 1) % rn], rings[i + 1][(j + 1) % rn], rings[i + 1][j])
    return B.build(f"gate_L{lod}")
if __name__ == "__main__":
    clear_scene(); mat = export_material("GateMat", (0.8, 0.85, 0.9, 1.0), 0.95); objs, meta = [], dict(seed=SEED, assets={"gate": {"lods": {}}})
    for lod in range(3):
        me = make_gate(lod); me.materials.append(mat); objs.append(add_object(me)); meta["assets"]["gate"]["lods"][str(lod)] = tri_count(me)
    meta["total_tris"] = sum(meta["assets"]["gate"]["lods"].values()); print("GATE", meta["assets"]["gate"]["lods"])
    if arg("--export"): export_glb(objs, arg("--export"))
    if arg("--meta"): write_meta(arg("--meta"), meta)
    if arg("--preview"): preview_sheet([[objs[0]]], arg("--preview"), res=(1600, 900), samples=24, glow_strength=0.0, light_power=70.0)
