#!/usr/bin/env bash
# Stage 7A (isolated): capture -> rig (skeleton, weights, Hitched, GLB) -> Blender source -> cross-check -> renders.
#   bash Tools/stage7a_rig.sh <scratch_dir> [capture|rig|blend|check|render|all]
# Writes only Art/Blockout/stage7a/ and <scratch_dir>. Production files are read, never written.
set -euo pipefail
cd "$(dirname "$0")/.."
SCR="${1:?scratch dir}"
STEP="${2:-all}"
BLENDER="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
PY=(uv run --no-project --python 3.12 --with numpy --with scipy --with trimesh --with embreex --with pymeshlab
    --with networkx --with rtree --with pillow --with shapely python)
run() { [[ "$STEP" == all || "$STEP" == "$1" ]]; }
run capture && "${PY[@]}" Art/Scripts/stage7a_capture.py "$SCR/fit" | tail -2
run rig && "${PY[@]}" Art/Scripts/stage7a_rig.py | head -1
run blend && "$BLENDER" --background --factory-startup --python Art/Scripts/stage7a_build_blend.py -- "$SCR/blend" 2>&1 | grep -E "STAGE7A_BLEND|Error|Traceback" | cut -c1-400
run check && "${PY[@]}" Art/Scripts/stage7a_checks.py "$SCR/blend/blender_export.glb" | cut -c1-300
if run render; then
  for j in skeleton weights; do
    "$BLENDER" --background --factory-startup --python Art/Scripts/stage7a_render.py -- "$SCR/r_$j" "$j" 2>&1 | grep -E "STAGE7A_RENDER|Error|Traceback"
  done
fi
