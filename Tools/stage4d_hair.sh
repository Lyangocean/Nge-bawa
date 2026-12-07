#!/usr/bin/env bash
# Stage 4D hair pipeline (isolated; writes Art/Blockout/stage4d/). Run from the repo root in Git Bash.
#   bash Tools/stage4d_hair.sh [prepare|decimate|render|compare|all] [chosen tag for compare, default 10k]
set -euo pipefail
B="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}"
PY=(uv run --no-project --python 3.12 --with numpy --with scipy --with trimesh --with embreex --with pymeshlab --with networkx --with pillow python)
O=Art/Blockout/stage4d
step="${1:-all}"
chosen="${2:-10k}"
if [[ $step == all || $step == prepare ]]; then "${PY[@]}" Art/Scripts/stage4d_hair.py prepare; fi
if [[ $step == all || $step == decimate ]]; then "${PY[@]}" Art/Scripts/stage4d_hair.py decimate; fi
if [[ $step == all || $step == render ]]; then
  for t in displaced_full culled_full 6k 10k 15k; do
    for m in clay textured; do
      d=$O/renders_$t; [[ $m == textured ]] && d=${d}_textured
      "$B" --background --factory-startup --python Art/Scripts/feasibility_render.py -- $O/student_hair_$t.glb $d 0 $m > /dev/null
    done
    "$B" --background --factory-startup --python Art/Scripts/stage4d_holes_render.py -- $O/student_hair_$t.glb $O/holes_$t.png | grep HOLES
  done
fi
if [[ $step == all || $step == compare ]]; then "${PY[@]}" Art/Scripts/stage4d_compare.py "$chosen"; fi
