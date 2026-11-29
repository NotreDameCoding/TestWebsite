"""Phase 4: grotto set (opening-chapter framing) -> .build/raw/grotto.glb  (overhang roof, left/right walls, floor lip, hanging branches).

Reuses the rock generator (cleaved facets, strata, cracks) at much larger scale with rugged amplitudes; the overhang keeps its rough
underside (no flattened base).  Local origin = centre of each piece; compose.py places them (positions from the Phase 2 storyboards).
"""
import os, sys, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "../../lib"))
from common import *
spec = importlib.util.spec_from_file_location("rocks_build", os.path.join(HERE, "../rocks/build.py")); RB = importlib.util.module_from_spec(spec); spec.loader.exec_module(RB)
SEED = 6061
RB.KINDS.update({
    "overhang": dict(sc=(14.0, 9.5, 2.6), cuts=(5, 7), dist=(0.58, 0.80), sub=(6, 5, 4), fs=0.22, amp=(2.2, 0.9, 0.14), strata=(2.6, 0.30), pal=(ROCK_DARK, ROCK_MID), base=False),
    "gwall":    dict(sc=(4.2, 6.5, 8.5), cuts=(6, 8), dist=(0.55, 0.78), sub=(6, 5, 4), fs=0.28, amp=(1.5, 0.6, 0.10), strata=(2.2, 0.28), pal=(ROCK_DARK, ROCK_MID), base=False),
    "glip":     dict(sc=(7.0, 3.5, 2.2), cuts=(4, 6), dist=(0.58, 0.80), sub=(5, 4, 3), fs=0.35, amp=(0.9, 0.4, 0.08), strata=(3.0, 0.20), pal=(ROCK_MID, ROCK_LIGHT), base=True),
})
def hanging(v, lod):
    r = random.Random(SEED + 90 + v * 13); B = MB(); sides, segs = (5, 4, 3)[lod], (14, 8, 4)[lod]; col = lambda i, u: lerp3(BASALT, ROCK_MID, 0.4 * u)[:3] + (0.0,)
    def branch(p, d, Ln, rad, dep):
        pts = [p]
        for i in range(segs):
            d = (d + Vector((r.uniform(-.25, .25), r.uniform(-.25, .25), -0.05))).normalized(); pts.append(pts[-1] + d * Ln / segs)
        tube(B, pts, [rad * (1 - 0.8 * i / segs) + 0.004 for i in range(segs + 1)], sides, col, lambda i, u: {"_SWAY": u})
        if dep:
            for _ in range(r.choice([1, 2, 2])):
                pi = r.randint(segs // 3, segs - 1); nd = (d + Vector((r.uniform(-1, 1), r.uniform(-1, 1), -0.3)) * 0.9).normalized()
                branch(pts[pi], nd, Ln * 0.55, rad * 0.55, dep - 1)
    branch(Vector((0, 0, 0)), Vector((r.uniform(-.2, .2), r.uniform(-.2, .2), -1)).normalized(), r.uniform(1.8, 3.4), 0.045, 2 if lod < 2 else 1)
    return B.build(f"hang_{'abcd'[v]}_L{lod}")
if __name__ == "__main__":
    clear_scene(); mat = export_material("GrottoMat", (0.8, 0.85, 0.9, 1.0), 0.95); objs, meta, groups = [], dict(seed=SEED, assets={}), {}
    for nm, kind, nv in (("grotto_roof", "overhang", 2), ("grotto_wall", "gwall", 3), ("grotto_lip", "glip", 2)):
        for v in range(nv):
            for lod in range(3):
                me = RB.make_rock(kind, v + 3, lod); me.name = f"{nm}_{'abc'[v]}_L{lod}"; me.materials.append(mat); objs.append(add_object(me))
                meta["assets"].setdefault(f"{nm}_{'abc'[v]}", {"lods": {}})["lods"][str(lod)] = tri_count(me)
                if lod == 0: groups.setdefault(nm, []).append(objs[-1])
    for v in range(4):
        for lod in range(3):
            me = hanging(v, lod); me.materials.append(mat); objs.append(add_object(me))
            meta["assets"].setdefault(f"hang_{'abcd'[v]}", {"lods": {}})["lods"][str(lod)] = tri_count(me)
            if lod == 0: groups.setdefault("hang", []).append(objs[-1])
    meta["total_tris"] = sum(sum(a["lods"].values()) for a in meta["assets"].values())
    print("GROTTO", len(objs), "nodes", meta["total_tris"], "tris;", {k: v["lods"]["0"] for k, v in meta["assets"].items()})
    if arg("--export"): export_glb(objs, arg("--export"))
    if arg("--meta"): write_meta(arg("--meta"), meta)
    if arg("--preview"): preview_sheet([groups["grotto_roof"] + groups["grotto_lip"], groups["grotto_wall"], groups["hang"]], arg("--preview"), res=(1800, 1000), samples=24, glow_strength=0.0, light_power=60.0)
