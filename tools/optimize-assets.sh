#!/usr/bin/env bash
# Raw Blender GLB -> optimised runtime GLB (meshopt-compressed; Blender's Draco is unavailable in this build).
# Usage: tools/optimize-assets.sh .build/raw/jellyfish.glb public/models/jellyfish.glb
set -euo pipefail
in="$1"; out="$2"; mkdir -p "$(dirname "$out")"
# dedup + prune keep node/mesh structure (the runtime shades parts by mesh name); meshopt compresses vertex/index data.
npx -y @gltf-transform/cli@4 dedup "$in" .build/_opt1.glb >/dev/null
npx -y @gltf-transform/cli@4 prune .build/_opt1.glb .build/_opt2.glb >/dev/null
npx -y @gltf-transform/cli@4 meshopt .build/_opt2.glb "$out" --level medium >/dev/null
rm -f .build/_opt1.glb .build/_opt2.glb; ls -l "$out"
