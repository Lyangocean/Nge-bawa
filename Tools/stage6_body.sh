#!/usr/bin/env bash
# Stage 6 body and clothing retopology (isolated; writes Art/Blockout/stage6/). Run from the repo root in Git Bash.
#   bash Tools/stage6_body.sh [fit|bake|checks|ears|render|compare|all]
#   fit     template wrap + rigid parts (collar, knot, flip-flops)          -> template.npz, rigid.npz, preview.glb
#   bake    Blender UVs + colour bake, fills, Warm A, final GLBs           -> student_stage6*.glb, atlases
#   checks  intersections in the final GLB                                -> checks.json
#   ears    ear flare evaluation (not applied; see report)                 -> ears.json
#   render  review renders before (stage 5) and after                      -> views_before/, views_after/, renders*/
#   compare sheets                                                         -> *.png
set -euo pipefail
B="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}"
PY=(uv run --no-project --python 3.12 --with numpy --with scipy --with trimesh --with embreex --with pymeshlab --with networkx
    --with rtree --with pillow --with shapely python)
O=Art/Blockout/stage6
BEFORE=Art/Blockout/stage5/student_stage5.glb
AFTER=$O/student_stage6.glb
R=Art/Scripts/stage6_render.py
QUADS=Student_Body,Student_Longyi
step="${1:-all}"
for s in fit bake checks ears; do
  if [[ $step == all || $step == "$s" ]]; then "${PY[@]}" Art/Scripts/stage6_body.py "$s"; fi
done
if [[ $step == all || $step == render ]]; then
  for p in full longyi neck feet ears; do
    "$B" --background --factory-startup --python $R -- $BEFORE $O/views_before/$p $p textured,clay,wire > /dev/null
    "$B" --background --factory-startup --python $R -- $AFTER $O/views_after/$p $p textured,clay,wire "" $QUADS > /dev/null
  done
  for p in shoulder elbow hand; do
    "$B" --background --factory-startup --python $R -- $BEFORE $O/views_before/$p $p clay > /dev/null
    "$B" --background --factory-startup --python $R -- $AFTER $O/views_after/$p $p clay,wire "" $QUADS > /dev/null
  done
  for p in hip knee; do
    "$B" --background --factory-startup --python $R -- $BEFORE $O/views_before/$p $p clay > /dev/null
    "$B" --background --factory-startup --python $R -- $AFTER $O/views_after/$p $p clay,wire Student_Longyi,Student_Knot $QUADS > /dev/null
  done
  "$B" --background --factory-startup --python Art/Scripts/feasibility_render.py -- $AFTER $O/renders 0 clay > /dev/null
  "$B" --background --factory-startup --python Art/Scripts/feasibility_render.py -- $AFTER $O/renders_textured 0 textured > /dev/null
fi
if [[ $step == all || $step == compare ]]; then "${PY[@]}" Art/Scripts/stage6_compare.py; fi
