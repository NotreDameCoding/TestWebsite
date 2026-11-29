#!/usr/bin/env python3
"""Export the narrative/camera/light source of truth (blender/layout/narrative.py, pure Python) to public/narrative.json for the runtime."""
import importlib.util, json, os
root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
spec = importlib.util.spec_from_file_location("narrative", os.path.join(root, "blender/layout/narrative.py"))
N = importlib.util.module_from_spec(spec); spec.loader.exec_module(N)
out = json.loads(N.to_json())
os.makedirs(os.path.join(root, "public"), exist_ok=True)
json.dump(out, open(os.path.join(root, "public/narrative.json"), "w"), separators=(",", ":"))
print("wrote public/narrative.json", {k: (len(v) if hasattr(v, "__len__") else v) for k, v in out.items()})
