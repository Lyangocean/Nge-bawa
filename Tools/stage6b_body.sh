#!/usr/bin/env bash
# Stage 6B final corrections (isolated; writes Art/Blockout/stage6b/). Run from the repo root in Git Bash.
#   bash Tools/stage6b_body.sh [fit|bake|post|checks|uvcheck|render|compare|all]
#   fit      6B template + rigid parts                                        -> template.npz, rigid.npz, preview.glb
#   bake     UVs + bake + fills + toe lines + GLBs                             -> student_stage6b*.glb, atlases
#   post     face overlay alpha blend + colour bleed; sideburn-trim variant   -> (in place), *_sideburn_trim.glb
#   checks   intersections                                                    -> checks.json
#   uvcheck  UV padding and mip bleeding, Stage 6 and 6B                       -> uv_bleed.json, uv_bleed_stage6.json
#   render   review renders: before = Stage 6, after = 6B                      -> views_before/, views_after/, renders*/
#   compare  sheets                                                           -> *.png
# The GLB viewer screenshots (model-viewer, three.js) are taken separately; see report.md.
set -euo pipefail
B="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}"
PY=(uv run --no-project --python 3.12 --with numpy --with scipy --with trimesh --with embreex --with pymeshlab --with networkx
    --with rtree --with pillow --with shapely python)
O=Art/Blockout/stage6b
BEFORE=Art/Blockout/stage6/student_stage6.glb
AFTER=$O/student_stage6b.glb
TRIM=$O/student_stage6b_sideburn_trim.glb
R=Art/Scripts/stage6_render.py
QUADS=Student_Body,Student_Longyi
step="${1:-all}"
for s in fit bake post checks; do
  if [[ $step == all || $step == "$s" ]]; then "${PY[@]}" Art/Scripts/stage6b_body.py "$s"; fi
done
if [[ $step == all || $step == uvcheck ]]; then
  "${PY[@]}" Art/Scripts/stage6b_uvcheck.py $O
  tmp=$(mktemp -d); mkdir -p "$tmp/bake"; cp Art/Blockout/stage6/lowpoly.npz "$tmp/"; cp Art/Blockout/stage6/bake/uv.npz "$tmp/bake/"
  "${PY[@]}" Art/Scripts/stage6b_uvcheck.py "$tmp" Art/Blockout/stage6/student_stage6_atlas_warm_a.png > /dev/null
  cp "$tmp/uv_bleed.json" $O/uv_bleed_stage6.json; rm -rf "$tmp"
fi
if [[ $step == all || $step == render ]]; then
  for p in full waist knot collar shoulder hand feet toes flap face; do
    hide=""; [[ $p == toes ]] && hide=Student_Longyi        # the hem covers the toes from above
    "$B" --background --factory-startup --python $R -- $BEFORE $O/views_before/$p $p textured,clay,wire "$hide" $QUADS > /dev/null
    "$B" --background --factory-startup --python $R -- $AFTER $O/views_after/$p $p textured,clay,wire "$hide" $QUADS > /dev/null
  done
  "$B" --background --factory-startup --python $R -- $BEFORE $O/views_before/ears ears textured,clay > /dev/null
  "$B" --background --factory-startup --python $R -- $AFTER $O/views_after/ears ears textured,clay > /dev/null
  "$B" --background --factory-startup --python $R -- $TRIM $O/views_trim/ears ears textured,clay > /dev/null
  "$B" --background --factory-startup --python Art/Scripts/feasibility_render.py -- $AFTER $O/renders 0 clay > /dev/null
  "$B" --background --factory-startup --python Art/Scripts/feasibility_render.py -- $AFTER $O/renders_textured 0 textured > /dev/null
fi
if [[ $step == all || $step == compare ]]; then "${PY[@]}" Art/Scripts/stage6b_compare.py; fi
