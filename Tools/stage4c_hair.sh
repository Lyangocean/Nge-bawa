#!/usr/bin/env bash
# Stage 4C hair pipeline (isolated; writes Art/Blockout/stage4c/). Run from the repo root in Git Bash.
set -euo pipefail
B="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}"
PY=(uv run --no-project --python 3.12 --with numpy --with scipy --with trimesh --with pymeshlab --with networkx --with rtree --with pillow python)
O=Art/Blockout/stage4c
step="${1:-all}"
if [[ $step == all || $step == prepare ]]; then
  "${PY[@]}" Art/Scripts/stage4c_hair.py prepare
  "$B" --background --factory-startup --python Art/Scripts/stage4c_remesh.py -- $O/front_hi.glb $O/front_vox.glb 0 0.004 0.002 | grep REMESH
  "$B" --background --factory-startup --python Art/Scripts/stage4c_remesh.py -- $O/tuft_hi.glb $O/tuft_vox.glb 0 0.003 0.0015 | grep REMESH
fi
if [[ $step == all || $step == combine ]]; then
  "${PY[@]}" Art/Scripts/stage4c_hair.py combine
  "$B" --background --factory-startup --python Art/Scripts/stage4c_bake.py -- $O/hair_4a.glb $O/hair_lo.glb $O/hair_baked.glb 1024 50 $O/back_paint.glb | grep BAKED
  "$B" --background --factory-startup --python Art/Scripts/stage4c_bake.py -- $O/hair_4a.glb $O/tuft_lo.glb $O/tuft_baked.glb 256 | grep BAKED
  "${PY[@]}" Art/Scripts/stage4c_hair.py finalize
fi
if [[ $step == all || $step == render ]]; then
  for m in clay textured; do
    d=renders; [[ $m == textured ]] && d=renders_textured
    "$B" --background --factory-startup --python Art/Scripts/feasibility_render.py -- $O/student_hair_poc.glb $O/$d 0 $m > /dev/null
  done
fi
