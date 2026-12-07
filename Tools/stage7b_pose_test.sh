#!/usr/bin/env bash
# Stage 7B (isolated): static deformation tests on a copy of the Stage 7A rig. Test-only: the rig, meshes, weights,
# shape keys and materials are never edited; only pose data and per-pose actions are stored in the test file.
#   bash Tools/stage7b_pose_test.sh <scratch_dir> <low|high|sweep> [build|render|measure|sheets|all] [<stage7a_rest_renders_dir>]
# Writes only Art/Blockout/stage7b/ and <scratch_dir>. "high" is defined but was NOT run (stopped after low-stress failures).
set -euo pipefail
cd "$(dirname "$0")/.."
SCR="${1:?scratch dir}"; TIER="${2:?tier}"; STEP="${3:-all}"; REST7A="${4:-}"
BLENDER="/c/Program Files/Blender Foundation/Blender 5.3/blender.exe"
PY=(uv run --no-project --python 3.12 --with numpy --with scipy --with trimesh --with embreex --with shapely --with rtree
    --with networkx --with pillow python)
run() { [[ "$STEP" == all || "$STEP" == "$1" ]]; }
[[ -f Art/Blockout/stage7b/student_stage7b_posetest.blend ]] || cp Art/Blockout/stage7a/student_stage7a_rig.blend Art/Blockout/stage7b/student_stage7b_posetest.blend
run build && "$BLENDER" --background --factory-startup --python Art/Scripts/stage7b_pose_test.py -- "$SCR" "$TIER" build 2>&1 | grep -E "STAGE7B|Error|Traceback" | cut -c1-300
[[ "$TIER" != sweep ]] && run render && "$BLENDER" --background --factory-startup --python Art/Scripts/stage7b_pose_test.py -- "$SCR" "$TIER" render 2>&1 | grep -E "STAGE7B_RENDER |Error|Traceback"
run measure && "${PY[@]}" Art/Scripts/stage7b_measure.py "$SCR" "$TIER" | tail -1
[[ -n "$REST7A" ]] && run sheets && "${PY[@]}" Art/Scripts/stage7b_sheets.py "$SCR" "$REST7A" | cut -c1-200
exit 0
