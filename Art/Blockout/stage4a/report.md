# Stage 4A: head reconstruction proof of concept (2026-12-07)

**Head only. Not a production asset.** No full-body retopology, expression atlas, rig, animation or Godot integration.

- Script: `Art/Scripts/stage4a_head.py`. It reads the stage 3 cache (`../stage3/stage3_cache.npz`) and writes only to this folder. Every step is a parameter at the top of the script.
- Sheets (made by `Art/Scripts/stage4a_compare.py` from `renders_*`):
  - `compare_head.png`: reference, original TRELLIS.2, stage 3 and the new head. Front, side, back and three-quarter, in clay and textured.
  - `gameplay_scale.png`: the whole character about 160 px tall, at actual pixels and at 3× nearest-neighbour.
- Outputs:
  - `student_head_poc.glb`: stage 3 body with the new head (game scale, 1.36 m).
  - `head_only_poc.glb`
  - `face_atlas_4x4_cell0.png`: 2048 px atlas, only cell 0 filled.
  - `face_cell0_happy.png`
  - `head_skin_texture.png`
  - `stats.json`
- Preservation: the originals still match `../feasibility/originals.sha256`, and the stage 3 outputs still match `../stage3/outputs.sha256`. Both were checked after the final run.

## Method

1. **Template.** A closed quad sphere: a cube with 20×20 quads per side, warped so quads are denser at the centre of each side (the face). It is placed on an ellipsoid fitted to the clean skin.
2. **Wrap.** A ray goes out from the head centre through every template vertex and keeps the outermost hit.
   - Clean skin hits are fitted: nose, cheeks, jaw, chin, forehead.
   - Under the hair, the template becomes a scalp 6 mm (normalised) inside the hair shell.
   - Lower rays that miss the head run smoothly into a neck cylinder that ends inside the collar.
3. **Low-pass face.** Eye rings, brow relief, the mouth, thanaka discs and dark-paint hits are not fitted. They are held weakly to a low-pass radius field: every known radius except the nose, filled harmonically across those areas and then smoothed. This is what removes the relief.
4. **Solve.** One sparse thin-plate least-squares solve on the template's own quad graph.
5. **Ears.** The original TRELLIS ears, selected by position and decimated to 800 faces each.
6. **Hair.** The TRELLIS hair shell cut out by label. A cubic Bernstein lattice (4×4×4) pulls the back and nape forward; the front clumps are untouched. Skin-coloured texels in the hair texture are inpainted from the surrounding hair.
7. **Skin.** One matte skin material (236,162,112) with a cylindrical-UV texture. Thanaka (243,223,162) is painted flat into the texture as soft discs with a light brush grain, at the reference positions. Under the hair, scalp colour is painted where a ray along the surface normal meets hair within 6 cm; small gaps are closed and the hairline edge is smoothed.
8. **Face overlay.** `Student_FaceOverlay` is the template's front quads, raised 0.7 mm (normalised) along the normals. Its UVs map into **cell 0 of a 4×4 atlas** (2048², 512 px cells, cell 0 top-left = HAPPY, per `Docs/character_schoolboy.md` section 7). It uses alpha scissor 0.5, the same as Godot's `face_uv_swap.gdshader`.
   - The artwork is cut from the approved `front.png`: registered on the eye centres, with skin, thanaka, nose shading and fringe keyed out.
   - **None of the generated (TRELLIS) facial texture is used.**

## Acceptance tests

| Requirement | Result |
|---|---|
| Original TRELLIS.2 and stage 3 preserved | Yes, checksums verified |
| Clean low-density head template with suitable topology | Yes: 2,400 quads, closed, manifold, regular quad grid (topology below) |
| Low-pass surface / template wrap | Yes. Clean skin is fitted to 0.16 mm median (game scale). |
| Nose, ears, cheeks, chin, forehead preserved | Yes. The nose is a small fitted bump; the cheeks, chin and forehead follow the original; the ears are the original ears, decimated. |
| Eye rings, brow relief, mouth artefacts and raised thanaka removed | Yes: no relief left in the clay renders |
| Clean skin material, no generated face texture | Yes: one flat matte skin colour, with thanaka painted flat |
| UVs suitable for the expression system | Yes: the overlay UVs fill one 512 px cell of a 4×4 atlas. The other 15 expressions only need artwork in their own cells, plus the existing `frame` uniform once `columns`/`rows` change 3 → 4. |
| One neutral smiling expression | Yes: cell 0 HAPPY (large brown eyes, curved brows, small closed smile), from the approved art |
| Design sheet as the primary face reference | Yes: `front.png`, registered to the model's eyes |
| Scripted lattice for the back hair | Done, 2 of 2 attempts. Head depth 0.307 → 0.244 (stage 3: 0.260). Largest move 6.9 cm (normalised). |
| Hair coverage gaps | Closed. The crown and temple gaps are painted with the scalp colour under the hair. |
| Head renders, four views, clay and textured | `compare_head.png` |
| Comparison with TRELLIS.2, stage 3 and the reference | `compare_head.png` |
| Character at about 160 px | `gameplay_scale.png`. The eyes, smile and thanaka read at actual size. |

## Topology statistics (from `stats.json`)

| Part | Triangles | Vertices | Boundary edges | Non-manifold edges | Notes |
|---|---|---|---|---|---|
| Head skin (template) | 4,800 (2,400 quads) | 2,402 | 0 | 0 | Closed. Vertex roles: 465 fitted, 602 low-pass, 1,309 scalp, 17 neck, 9 free (nose sides). |
| Face overlay | 1,098 (549 quads) | 602 | 102 | 0 | Open sheet by design (its rim) |
| Ears (both) | 1,599 | 898 | 189 | 0 | Open pieces cut from TRELLIS |
| Hair | 117,181 | 92,936 | 60,909 | 0 | Still the TRELLIS shell. Most boundary edges are UV-seam splits (not welded). |
| Body (stage 3, below the head) | 145,152 | | | | Unchanged, not retopologised (out of scope) |

- Fit error on fitted skin vertices (game scale): 0.16 mm median, 6.9 mm at the 95th percentile. The high tail is at the edge of the nose and paint areas, where fitted vertices meet the low-pass field.
- Thanaka placement against the reference after registration: 8.2 mm and 5.5 mm (left and right cheek).

## Failed operations and how they were resolved

Per the two-attempt rule, each failure was traced to a cause and fixed, never retried with the same smoothing.

1. **First wrap collapsed into a skull-like face.**
   - Cause 1: first hits landed on TRELLIS internal sheets.
   - Cause 2: a neck-cylinder prior was applied to free face vertices.
   - Fix: outermost hit, and the neck prior only on rays that miss the head.
2. **Pleated "paper cup" neck** from extruding the template's open boundary. Fix: closed template with a capped neck prior.
3. **Blocky scalp at the temples** from colouring whole quads. Fix: a ray-based hair coverage test, painted into the texture with a soft edge.
4. **Wrong ear piece** (a temple skin strip was chosen). Fix: selection by height band and sideways extent.
5. **Muzzle-shaped lower face.** It was visible in clay, but the textured renders hid it.
   - Cause: the eyes, mouth and thanaka were left completely free, so the thin-plate solve carried the nose's protrusion outward into a broad dome.
   - Fix: hold those areas to the low-pass radius field (the technique the brief named). The nose is now a small bump.
6. **Stair-stepped painted hairline** in front of the ears. Fix: smooth the per-vertex scalp field before thresholding.
7. **Hair lattice attempt 1** (hard nape pull plus a lift) made a ledge at the nape and exposed the back of the skull. **Attempt 2** (softer pull, no lift) is the current result. The two-attempt limit is reached.
8. Smaller fixes: glTF colour factors needed sRGB → linear conversion (the ears were too pale), and dark spots in the hair came from the stage 3 repaint (the original texture is now used, with local inpainting).

## Remaining defects (honest list)

1. **Nape bar.** In the back view a horizontal strand edge at the nape reads like a hair band. It is the bottom edge of a TRELLIS hair clump. The lattice can't remove it (2 of 2 attempts used).
2. **Back hair is still a slab** in the side view, with a sharp vertical rear plane. It is better than stage 3 but not the sheet's rounded tousled back.
3. **Hair is not retopologised:** 117k triangles, unwelded UV seams. It is far over a mobile budget and needs its own template at retopology.
4. **Ears are separate open pieces** sitting against the skin, not merged into the head topology. Up close the side view shows the ear as a thin rim.
5. **Face artwork resolution.** The cell-0 art is cut from `front.png` at about 1.8× upscaling (a 286×255 px source region to a 512 px cell), so the line work is slightly soft. The fringe also covers part of the brows in the source drawing.
6. **Scalp is painted, not modelled.** Where hair clumps part, the scalp shows as flat dark paint. That is fine at gameplay distance and visible in close-ups.
7. **Neck reads slightly thin** under the large head in the front view (radius taken from the TRELLIS neck × 1.12).
8. Only cell 0 exists. Godot's `face_uv_swap.gdshader` still has 3×3 `columns`/`rows`; switching to 4×4 belongs to the atlas stage.
9. The renders use Blender's neutral studio light (AgX). The final look depends on Godot's toon shading.

## External artwork, if you want a cleaner face than the cut from `front.png`

Easiest for an image tool: **edit `front.png` itself.**
- Same canvas: 1024×1536 PNG, the face in exactly the same place and size.
- Eyes, brows and mouth only, on a **transparent background**. No skin, thanaka, nose, blush, hair or outline of the head.
- The script registers it to the model by the eye centres and cuts the region x 367–653, y 251–506 px (the area the overlay covers) into cell 0.

If you prefer to supply atlas cells directly:
- 2048×2048 PNG with alpha, a 4×4 grid of 512×512 cells, cell 0 top-left = HAPPY, order per `Docs/character_schoolboy.md` section 7.
- Each cell is **non-uniformly stretched** from that 286×255 px region of `front.png`: horizontal ×1.79, vertical ×2.01. In a cell, the eye centres must land where they do in `face_cell0_happy.png`.
- Transparent outside the features. Hard-edged alpha works best (alpha scissor 0.5).

## Recommendation for the next stage

If the head direction is approved: **stage 4B, hair rebuild.** A designed low-poly hair template (clumps as swept strips), wrapped onto the lattice-reshaped TRELLIS hair. It would solve defects 1–3 together, and it is a fundamentally different technique from the lattice. The alternative is a 30–60 min manual hair block-in by a team member in Blender, because the sheet's tousled back is a sculpting judgement automation has not got right in two attempts.

After that, full-body retopology using the same template wrap, then the ears merged into the head topology.
