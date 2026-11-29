import { BufferAttribute, BufferGeometry, Matrix4, Mesh, Object3D, Vector3 } from "three";
import { GLTFLoader, type GLTF } from "three/addons/loaders/GLTFLoader.js";
import { MeshoptDecoder } from "three/addons/libs/meshopt_decoder.module.js";

/** Base-aware public asset URL (Vite `base`: "/" locally, repo path on GitHub Pages, "./" for the self-contained preview). */
export const asset = (path: string) => import.meta.env.BASE_URL + path.replace(/^\//, "").replace(import.meta.env.VITE_PREVIEW ? /\.glb$/ : /^$/, ".wasm");   // preview host serves binaries only as .wasm
const loader = new GLTFLoader(); loader.setMeshoptDecoder(MeshoptDecoder);
const cache = new Map<string, Promise<GLTF>>();
export function loadGLB(url: string): Promise<GLTF> {
  if (!cache.has(url)) cache.set(url, loader.loadAsync(url));
  return cache.get(url)!;
}

/** The one vertex layout every batched/instanced world geometry is normalised to (BatchedMesh requires identical layouts). */
export const COMMON_ATTRS = ["position", "normal", "color", "_sway"] as const;

/** GLB node -> plain float32 geometry in the node's WORLD frame (undoes KHR_mesh_quantization scale/offset), with exactly COMMON_ATTRS. */
export function toCommonGeometry(mesh: Mesh, bake = true): BufferGeometry {
  mesh.updateWorldMatrix(true, false);
  const src = mesh.geometry, n = src.attributes.position.count, out = new BufferGeometry(), m = bake ? mesh.matrixWorld : new Matrix4();
  const pos = new Float32Array(n * 3), nor = new Float32Array(n * 3), col = new Float32Array(n * 4), sway = new Float32Array(n);
  const P = src.attributes.position, N = src.attributes.normal, C = src.attributes.color, S = src.attributes._sway;
  const v = new Vector3(), nm = new Matrix4().extractRotation(m);
  for (let i = 0; i < n; i++) {
    v.set(P.getX(i), P.getY(i), P.getZ(i)).applyMatrix4(m); pos[i * 3] = v.x; pos[i * 3 + 1] = v.y; pos[i * 3 + 2] = v.z;
    if (N) { v.set(N.getX(i), N.getY(i), N.getZ(i)).applyMatrix4(nm).normalize(); nor[i * 3] = v.x; nor[i * 3 + 1] = v.y; nor[i * 3 + 2] = v.z; } else nor[i * 3 + 1] = 1;
    if (C) { col[i * 4] = C.getX(i); col[i * 4 + 1] = C.getY(i); col[i * 4 + 2] = C.getZ(i); col[i * 4 + 3] = C.itemSize > 3 ? C.getW(i) : 0; } else { col[i * 4] = col[i * 4 + 1] = col[i * 4 + 2] = 1; }
    if (S) sway[i] = S.getX(i);
  }
  out.setAttribute("position", new BufferAttribute(pos, 3)); out.setAttribute("normal", new BufferAttribute(nor, 3));
  out.setAttribute("color", new BufferAttribute(col, 4)); out.setAttribute("_sway", new BufferAttribute(sway, 1));
  if (src.index) { const idx = src.index, ia = new Uint32Array(idx.count); for (let i = 0; i < idx.count; i++) ia[i] = idx.getX(i); out.setIndex(new BufferAttribute(ia, 1)); }
  out.computeBoundingBox(); out.computeBoundingSphere(); return out;
}

/** name -> mesh for every mesh node in a loaded GLB. */
export function meshesByName(gltf: GLTF): Map<string, Mesh> {
  const map = new Map<string, Mesh>(); gltf.scene.updateMatrixWorld(true);
  gltf.scene.traverse((o: Object3D) => { if ((o as Mesh).isMesh) map.set(o.name, o as Mesh); });
  return map;
}

/** GLB mesh -> float32 geometry (world frame of the node) preserving the listed attributes (position/normal transformed; others copied as floats). */
export function flattenGeometry(mesh: Mesh, names: string[]): BufferGeometry {
  mesh.updateWorldMatrix(true, false);
  const src = mesh.geometry, n = src.attributes.position.count, out = new BufferGeometry(), m = mesh.matrixWorld, nm = new Matrix4().extractRotation(m), v = new Vector3();
  for (const name of names) {
    const a = src.attributes[name]; if (!a) continue; const arr = new Float32Array(n * a.itemSize);
    for (let i = 0; i < n; i++) {
      if (name === "position") { v.set(a.getX(i), a.getY(i), a.getZ(i)).applyMatrix4(m); arr[i * 3] = v.x; arr[i * 3 + 1] = v.y; arr[i * 3 + 2] = v.z; }
      else if (name === "normal") { v.set(a.getX(i), a.getY(i), a.getZ(i)).applyMatrix4(nm).normalize(); arr[i * 3] = v.x; arr[i * 3 + 1] = v.y; arr[i * 3 + 2] = v.z; }
      else { arr[i * a.itemSize] = a.getX(i); if (a.itemSize > 1) arr[i * a.itemSize + 1] = a.getY(i); if (a.itemSize > 2) arr[i * a.itemSize + 2] = a.getZ(i); if (a.itemSize > 3) arr[i * a.itemSize + 3] = a.getW(i); }
    }
    out.setAttribute(name, new BufferAttribute(arr, a.itemSize));
  }
  if (src.index) { const idx = src.index, ia = new Uint32Array(idx.count); for (let i = 0; i < idx.count; i++) ia[i] = idx.getX(i); out.setIndex(new BufferAttribute(ia, 1)); }
  out.computeBoundingBox(); out.computeBoundingSphere(); return out;
}
