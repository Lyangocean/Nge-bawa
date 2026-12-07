# Stage 4C: volume-first hair reconstruction (2026-12-07)

**Isolated, not a production asset.** No full-body retopology, rig, animation or Godot integration. Nothing in `Game/`, `Art/Exports/` or `Art/Blender/` changed.

**Result: does not reach Stage 4A's artistic quality. Stopped per the two-attempt rule and the brief.** Do not replace Stage 4A with this result. An alternative is recommended at the end.

- **Front (simplified 4A hair):** about the best outcome a fully automatic route gave. The front keeps the identity at gameplay scale. Close up and in clay, the sharp swept locks melt into soft, puffy lumps.
- **Back (volume-first mass, attempt 2 of 2):** removes the TRELLIS slab and the nape bar, but it reads as a smooth helmet with faint painted grooves. The overlapping lobes are not visible. In the side view it is a separate dome standing taller and further back than the front hair, with a visible step between the two.
- **Approved head:** byte-identical to 4A (verified).

## Files

- Sheets:
  - `compare_hair.png`: reference, 4A, 4B attempt 2 and 4C. Clay and textured; front, side, back and three-quarter.
  - `gameplay_scale.png`: 4A, 4B and 4C at about 160 px, actual pixels and 3×.
  - `faceting_check.png`: the 4A (left) and 4B (right) close-ups, textured and clay, for the faceting question.
  - `eval/front_simplify_clay.png`: 4A front hair in clay (top) vs the voxel-simplified front at 4,500 and 3,000 triangles.
- Renders:
  - `renders/` (clay) and `renders_textured/`: head and full-body views plus the small gameplay views.
- Outputs:
  - `student_hair_poc.glb`: 4A character with the 4C hair.
  - `head_only_poc.glb`
  - `hair_baked_basecolor.png` (1024 px) and `tuft_baked_basecolor.png` (256 px), extracted from the GLBs. The bake script's PNG save used a relative path that Blender did not write; it now uses an absolute path.
  - `stats.json`
- Intermediates:
  - `hair_4a.glb`, `front_hi.glb`, `tuft_hi.glb`, `front_vox.glb`, `tuft_vox.glb`
  - `back_lo.glb`, `back_paint.glb`, `palette.json`
  - `hair_lo.glb`, `tuft_lo.glb`, `hair_baked.glb`, `tuft_baked.glb`
- `eval/`: the front-simplification evaluation (GLBs and renders).
- Scripts:
  - `Art/Scripts/stage4c_hair.py`: prepare, combine and finalize.
  - `stage4c_remesh.py`: solidify plus voxel remesh.
  - `stage4c_bake.py`: Cycles selected-to-active colour bake.
  - `stage4c_simplify.py`: evaluation only.
  - `glb_tools.py`: byte-exact GLB merge and compare.
  - `stage4c_compare.py`: the sheets.
  - `Tools/stage4c_hair.sh`: runs the whole stage. Use `bash Tools/stage4c_hair.sh all` from the repo root.
- Preservation, checked after the final run:
  - The originals match `../feasibility/originals.sha256`.
  - Stage 3 matches `../stage3/outputs.sha256`.
  - The approved 4A outputs match `../stage4a/outputs.sha256`.
  - The 4B folder was only read.
  - No file in `Game/`, `Art/Exports/` or `Art/Blender/` is newer than the start of 4B.

## Step 1: can the 4A front be simplified instead of rebuilt? (evaluated first, as asked)

The 4A hair is 117,181 triangles of open, multi-layered TRELLIS sheets: 60k UV-seam splits, 2,547 open edges and 558 non-manifold edges after welding.

| Technique | Result |
|---|---|
| Plain edge-collapse decimation (Blender), whole hair, 3k / 6k | Stalls at 7,443 triangles. The open and non-manifold edges eat the budget, and lock edges crumple. Rejected. |
| Quadric decimation with boundary preservation (pymeshlab), front only, 2.5k / 4k | Attempt 1 of front simplification. The layered sheets collapse into mush. Rejected. |
| **Solidify 4 mm + voxel remesh 2 mm, then quadric decimation (pymeshlab), front only, 3k / 4.5k** | Attempt 2. A clean, closed solid. Keeps the swept silhouette and the part line. **Chosen.** |

The cost of the chosen route is visible in `eval/front_simplify_clay.png`. The 4A locks are thin sheets with crisp edges and layered tips. A closed solid at a few thousand triangles cannot keep a sheet thinner than about 4 mm, so the locks fuse into rounded lumps. 4,500 triangles is barely better than 3,000, so the loss comes from the remesh, not the budget.

## Step 2: what was built

1. **Split the 4A hair** (isolated copy):
   - front: in front of a cut surface that rises over the crown (53,328 faces);
   - cowlick: cut out as its own piece (925 faces);
   - the TRELLIS back is dropped (62,928 faces).
2. **Front:** solidify, voxel remesh and quadric decimation to 3,200 triangles. The 4A colour is baked onto it (Cycles selected-to-active, 1024 px).
3. **Back, volume-first:**
   - A polar mass from the head centre (56 × 18 grid), with designed thickness: 11 mm at the nape, 27 mm at the back, 30 mm at the crown.
   - 17 rounded lobes from the whorl in 3 overlapping layers, laid on with max.
   - A scalloped hem with lobe tips, and a capped lap under the front edge.
   - Painted with the 4A hair palette, then baked with the front.
   - Attempt 1 failed three ways: it looked like an egg, had a hump at the crown, and baked dark blotches. Attempt 2 fixed those three, and its result is what is shown.
4. **Cowlick:** solidify, voxel remesh and decimation to 260 triangles. It stays a separate node, `Student_HairTuft`, for the spring-bone chain.
   - Chain points in game metres:
     - head (0.0611, 1.3135, 0.0766)
     - mid (0.0181, 1.3204, 0.1232)
     - tail (−0.0528, 1.3463, 0.1240)

## Topology

| | Triangles | Vertices | Pieces | Open edges | Non-manifold edges |
|---|---|---|---|---|---|
| 4A hair (TRELLIS) | 117,181 | | | 2,547 (welded) | 558 |
| 4B hair + cowlick | 2,926 + 94 | | | | |
| 4C front (before bake) | 3,200 | 1,591 | 29 | 0 | 29 |
| 4C back mass | 2,072 | 1,065 | 1 | 56 (tucked skirt rim) | 0 |
| 4C cowlick | 260 | 134 | 4 | 0 | 2 |
| **4C exported hair + cowlick** | **5,248 + 258 = 5,506** | 5,378 + 322 (split at UV seams) | | | |

- **Justification for 5,506:** the front needed about 3k triangles before its silhouette stopped breaking. That brings the total inside the 3,000–6,000 allowance.
- The count is not the problem. Going to 4,500 on the front did not bring the 4A appeal back (see step 1).
- `stats.json` lists the exported counts unwelded (632 "pieces" are UV islands). The geometry figures above come from before the bake.
- **Topology defects:**
  - The front is 29 small fused pieces with 29 non-manifold edges.
  - The front and back are two overlapping shells, not one connected surface.

## Faceting check (face, cheeks, neck)

**The faceting is in the approved 4A head itself. This stage did not introduce it.**
- Student_Body, Student_HeadSkin, Student_Ear_R/L and Student_FaceOverlay are copied byte for byte from the 4A GLB (`glb_tools.merge`), and `glb_tools.identical` confirms all five match. The skin geometry, normals, UVs, overlay and textures are exactly 4A's.
- Where it comes from (`faceting_check.png`):
  - The jaw silhouette is polygonal because the 2,400-quad template is coarse along the jaw and neck.
  - The 4A GLB has smooth normals only on HeadSkin. Body, ears and FaceOverlay have **no NORMAL attribute**, so viewers shade them flat.
  - 4B was checked too: its HeadSkin normals match 4A to 6e-8.
- **Recommended for the head refinement stage** (alongside the thin neck and soft chin notes): add rows to the head template along the jaw and neck, or subdivide it once, and export normals on the ears, body and overlay. Not done now, to keep the approved head unchanged.

## Remaining defects (why this is not approvable)

1. **Back:**
   - It reads as a smooth helmet. The lobes are too shallow for the 4A-palette paint and soft lighting to show.
   - It does not match the sheet's back view, which has a whorl and distinct swept clumps.
2. **Side view:**
   - The back dome stands taller and further back than the front hair, with a visible step at the crown.
   - The silhouette is too deep from front to back.
3. **Front-to-back seam:**
   - Thin, ragged fragments of the cut front hair stick out over the back mass at the temples and behind the ears.
   - Two different surface characters meet there: noisy TRELLIS-derived front against a smooth procedural back.
4. **Front:**
   - The locks are softer and puffier than 4A, especially in clay.
   - The fringe tips are rounded off.
   - The brows are less exposed than in 4A.
5. **Colour:**
   - The baked front is close to 4A.
   - The back paint is lighter and more uniform than the front.
   - The 4A palette is very dark (darkest 12.7 / 6.7 / 5.5 in 0–255 sRGB), so warm highlights read weakly.
6. **At gameplay scale (160 px):** the front is close to 4A, but the head reads rounder and back-heavy in three-quarter view.

## Recommendation

Two automatic hair techniques have each had two attempts: clump template (4B) and remesh plus procedural back (4C). Neither matches what TRELLIS gave 4A for free.

What the two failures have in common:
- The appeal of the 4A hair is in its thin, crisp, layered locks.
- Both routes replace those locks with closed volumes.

**Recommended: keep the 4A hair surface and reshape it rather than rebuild it.**

1. **Keep the 4A hair (117k triangles) as the look master and as the close-up level of detail.** Reduce it only as far as the look survives.
2. **Low-poly game hair, one continuous surface, with no front/back seam:**
   - Cull the hidden inner sheets of the 4A hair with a visibility test from many directions. Those sheets caused the non-manifold edges and swallowed the decimation budget.
   - Then run texture-preserving quadric decimation on the remaining outer shell. pymeshlab's version keeps UVs, so the original 4A texture maps directly and no bake is needed.
   - This is a different technique from both failed ones. It is untested here.
3. **Back:**
   - Deform the 4A back with a smooth scripted displacement field, measured against the sheet's back and side views: pull the slab in, round it, and tuck the nape bar up under the clumps.
   - 4A's lattice already did a coarse version of this, and it kept the surface detail.
   - Nothing would be generated from scratch.
4. **Fallback if (2) also loses the look:** one named manual step.
   - A team member retopologises the 4A hair in Blender, using snapping and shrinkwrap.
   - **Estimate:** about 3–5 hours for about 4–6k triangles, plus about 1 hour of sculpt-grab on the back.
   - **Why it can't be automated:** deciding which lock edges carry the appeal is an artistic judgement that two automatic techniques have now failed to make.

Waiting for a decision before any further hair work.
