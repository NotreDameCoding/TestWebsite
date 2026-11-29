import { BatchedMesh, Group, Matrix4, Mesh, Quaternion, Vector3, type BufferGeometry, type MeshStandardMaterial } from "three";
import { bq, bv } from "../core/coords";
import { asset, loadGLB, meshesByName, toCommonGeometry } from "../core/assets";
import type { QualityCfg } from "../core/quality";
import { makeWorldMaterial } from "./materials";
import type { WorldUniforms } from "./uniforms";
import type { Emitter } from "./glowField";

export interface ManifestInstance { a: string; p: number[]; q: number[]; s: number; z: number; f?: { m?: string; n?: number; r?: number; kind?: string; spd?: number }; }
export interface Manifest {
  zones: string[]; lod: { near: number; far: number; scale_k: number; skip_mid: string[]; terrain: { near: number; far: number } };
  terrain: { file: string; chunks: Record<string, { min: number[]; max: number[] }> };
  assets: Record<string, { file: string; lods: Record<string, number>; radius: number }>; instances: ManifestInstance[]; emitters: Emitter[];
}
const GLASS = new Set(["moon", "crown", "comb", "siphono", "salp", "squid", "pteropod", "sponge"]);
const isGlass = (a: string) => GLASS.has(a.split("_")[0]);

interface Item { id: number; pos: Vector3; scale: number; lodIds: number[]; skipMid: boolean; lod: number; visible: boolean; asset: string; }
interface Batch { mesh: BatchedMesh; items: Item[]; name: string; }
interface TerrainRow { y0: number; y1: number; lods: Mesh[]; lod: number; }

export class Environment {
  readonly group = new Group();
  batches: Batch[] = []; terrain: TerrainRow[] = []; manifest!: Manifest; instanceCount = 0;
  private frame = 0; private lastCam = new Vector3(1e9, 0, 0);
  constructor(private u: WorldUniforms, private q: QualityCfg) {}

  async load(url = asset("world-manifest.json"), onProgress?: (f: number) => void) {
    const man: Manifest = (this.manifest = await (await fetch(url)).json());
    const solid = makeWorldMaterial(this.u, "solid", this.q.glowCount), glass = makeWorldMaterial(this.u, "glass", this.q.glowCount);
    const coolSolid = makeWorldMaterial(this.u, "solid", this.q.glowCount, 0.72, 0.8), coolGlass = makeWorldMaterial(this.u, "glass", this.q.glowCount, 0.72, 0.8);
    const rockSolid = makeWorldMaterial(this.u, "solid", this.q.glowCount, 0, 0.4), faunaGlass = makeWorldMaterial(this.u, "glass", this.q.glowCount, 0.4), faunaSolid = makeWorldMaterial(this.u, "solid", this.q.glowCount, 0.4);   // rock = dark silhouettes; creatures lean cyan, never white   // corals + fronds are tinted blue-white (reference)
    const isCool = (key: string) => /models\/(coral|flora)\.glb/.test(key);
    const files = [...new Set(Object.values(man.assets).map((a) => a.file)), man.terrain.file]; let done = 0;
    const gltfs = new Map(await Promise.all(files.map(async (f) => { const g = await loadGLB(asset(f)); onProgress?.(++done / files.length * 0.8); return [f, g] as const; })));

    // ---- terrain rows (plain meshes, LOD by distance along the descent)
    const tmeshes = meshesByName(gltfs.get(man.terrain.file)!);
    for (const [key, c] of Object.entries(man.terrain.chunks)) {
      const [cx, cy] = key.split("_"); const lods: Mesh[] = [];
      for (let l = 0; l < 3; l++) { const src = tmeshes.get(`terrain_${cx}_${cy}_L${l}`); if (!src) continue; const m = new Mesh(toCommonGeometry(src), rockSolid); m.visible = false; m.frustumCulled = true; lods.push(m); this.group.add(m); }
      this.terrain.push({ y0: c.min[1], y1: c.max[1], lods, lod: -1 });
    }

    // ---- per-asset LOD geometries (normalised layout), grouped into batches per file + material class
    const geo = new Map<string, BufferGeometry[]>();
    for (const [asset, info] of Object.entries(man.assets)) {
      const meshes = meshesByName(gltfs.get(info.file)!), arr: BufferGeometry[] = [];
      for (let l = 0; l < 3; l++) { const m = meshes.get(`${asset}_L${l}`); if (m) arr.push(toCommonGeometry(m)); }
      geo.set(asset, arr);
    }
    type Rec = { a: string; pos: Vector3; q: Quaternion; s: number };
    const groups = new Map<string, Rec[]>();
    const push = (r: Rec) => { const key = `${man.assets[r.a].file}|${isGlass(r.a) ? "glass" : "solid"}`; (groups.get(key) ?? groups.set(key, []).get(key)!).push(r); };
    let seed = 12345; const rnd = () => ((seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296);
    const gauss = () => (rnd() + rnd() + rnd() - 1.5) * 1.6;
    for (const it of man.instances) {
      if (it.a === "krill") continue;
      const pos = bv(it.p[0], it.p[1], it.p[2]), qt = bq(it.q), f = it.f;
      if (f && (f.m === "school" || f.m === "swarm")) {
        if (!this.q.fauna) continue; const n = Math.min(f.n ?? 40, this.q.schoolMax), r = f.r ?? 2, base = rnd() * 6.283;
        for (let k = 0; k < n; k++) push({ a: it.a, pos: new Vector3(pos.x + gauss() * r * 0.5, pos.y + gauss() * r * 0.3, pos.z + gauss() * r * 0.5), q: new Quaternion().setFromAxisAngle(new Vector3(0, 1, 0), base + (rnd() - 0.5) * 0.7), s: it.s * (0.9 + rnd() * 0.2) });
        continue;
      }
      if (f && !this.q.fauna) continue;
      push({ a: it.a, pos, q: qt, s: it.s });
    }
    const rule = man.lod, mat = new Matrix4(), one = new Vector3();
    for (const [key, recs] of groups) {
      const assets = [...new Set(recs.map((r) => r.a))]; let mv = 0, mi = 0;
      for (const a of assets) for (const g of geo.get(a)!) { mv += g.attributes.position.count; mi += g.index!.count; }
      const isGlassKey = key.endsWith("glass"), isFauna = key.includes("models/fauna.glb"), isRock = /models\/(rocks|grotto|gate)\.glb/.test(key);
      const kind = isGlassKey ? (isCool(key) ? coolGlass : isFauna ? faunaGlass : glass) : (isCool(key) ? coolSolid : isFauna ? faunaSolid : isRock ? rockSolid : solid);
      const bm = new BatchedMesh(recs.length, mv, mi, kind as MeshStandardMaterial); bm.perObjectFrustumCulled = true; bm.sortObjects = isGlassKey; bm.frustumCulled = false;
      const ids = new Map<string, number[]>(); for (const a of assets) ids.set(a, geo.get(a)!.map((g) => bm.addGeometry(g)));
      const items: Item[] = [];
      for (const r of recs) {
        const lodIds = ids.get(r.a)!, id = bm.addInstance(lodIds[lodIds.length - 1]); mat.compose(r.pos, r.q, one.set(r.s, r.s, r.s)); bm.setMatrixAt(id, mat);
        items.push({ id, pos: r.pos, scale: r.s, lodIds, skipMid: rule.skip_mid.some((p) => r.a.startsWith(p)), lod: lodIds.length - 1, visible: true, asset: r.a });
      }
      this.group.add(bm); this.batches.push({ mesh: bm, items, name: key }); this.instanceCount += recs.length;
    }
    onProgress?.(1);
  }

  /** Per-frame: terrain row LOD + per-instance LOD / distance culling (throttled; only when the camera moved). */
  update(cam: Vector3, force = false) {
    this.frame++; if (!force && this.frame % 4 !== 0 && cam.distanceToSquared(this.lastCam) < 0.25) return; this.lastCam.copy(cam);
    const rule = this.manifest.lod, ls = this.q.lodScale, yb = -cam.z;
    for (const row of this.terrain) {
      const d = Math.max(row.y0 - yb, yb - row.y1, 0), lod = d > 330 ? -1 : d < rule.terrain.near * ls ? 0 : d < rule.terrain.far * ls ? 1 : 2;
      if (lod !== row.lod) { row.lods.forEach((m, i) => (m.visible = i === Math.min(lod, row.lods.length - 1) && lod >= 0)); row.lod = lod; }
    }
    for (const b of this.batches) for (const it of b.items) {
      const d = it.pos.distanceTo(cam), k = Math.max(1, it.scale * rule.scale_k), maxD = this.q.maxDist * (it.scale > 6 ? 3 : 1);
      const vis = d < maxD; if (vis !== it.visible) { b.mesh.setVisibleAt(it.id, vis); it.visible = vis; }
      if (!vis) continue;
      const near = rule.near * ls * k, far = rule.far * ls * k, lod = d < near ? 0 : it.skipMid ? 2 : d < far ? 1 : 2, l = Math.min(lod, it.lodIds.length - 1);
      if (l !== it.lod) { b.mesh.setGeometryIdAt(it.id, it.lodIds[l]); it.lod = l; }
    }
  }
}
