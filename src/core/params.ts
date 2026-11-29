/** URL harness: ?p= freeze scroll progress, ?t= freeze time (renders one deterministic frame), ?q= quality, ?reduce=1, ?debug */
export interface Params { p: number | null; t: number | null; q: "low" | "med" | "high" | null; reduce: boolean; sim: boolean; debug: boolean; bloom: boolean; off: Set<string>; res: [number, number] | null; }
export function readParams(): Params {
  const s = new URLSearchParams(location.search);
  const num = (k: string) => (s.has(k) && s.get(k) !== "" && !Number.isNaN(Number(s.get(k))) ? Number(s.get(k)) : null);
  const q = s.get("q");
  const res = s.get("res")?.split("x").map(Number);
  return {
    p: num("p"), t: num("t"), q: q === "low" || q === "med" || q === "high" ? q : null,
    reduce: s.get("reduce") === "1", sim: s.get("sim") === "1", debug: s.has("debug"), bloom: s.get("bloom") !== "0", off: new Set((s.get("off") ?? "").split(",").filter(Boolean)), res: res && res.length === 2 && res.every(Number.isFinite) ? [res[0], res[1]] : null,
  };
}
