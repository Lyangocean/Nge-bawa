# Stage 6B: final visual and technical corrections (2026-12-07)

**What this is:** one isolated correction pass on the provisionally approved Stage 6 body and clothing, before rigging.

**What was kept:**
- the head, ears, face overlay geometry and hair are byte-identical to Stage 6;
- the main candidate keeps the approved 15k hair;
- the sideburn trim is a separate file.

**What did not change:**
- No production file changed (`Game/`, `Art/Exports/`, `Art/Blender/`: nothing modified today).
- Every earlier stage's `outputs.sha256` still verifies (stage 3, 4A, 4C, 4D, 5 and 6).
- Nothing is rigged or animated.

## Files

| File | What |
|---|---|
| `student_stage6b.glb` | **The 6B candidate** (Warm A skin). |
| `student_stage6b_original_colour.glb` | The same with the generated skin colour. |
| `student_stage6b_sideburn_trim.glb` | Variant: the candidate with the sideburn tips in front of the ears trimmed (only `Student_Hair` differs). |
| `student_stage6b_atlas_warm_a.png`, `_original.png` | The shared 2048 body and clothing atlas. |
| `viewer_closeups.png`, `viewer_face_distance.png`, `viewer_ears.png` | **Actual GLB viewer screenshots**, Stage 6 against 6B (see "Viewer" below). The raw shots are in `viewer_shots/`. |
| `compare_full.png` | Front, side, back and three-quarter views: textured, clay and wireframe, before and after. |
| `closeups_waist_knot.png` | Waistband (4 views) and knot (3 views): textured, clay and wireframe, before and after. |
| `closeups_collar.png` | Collar front, back and shoulder, plus the shoulder views. |
| `closeups_flap_cuff.png` | Front flap, hands (palm width) and rolled cuff. |
| `closeups_face_feet.png` | Face, toes (longyi hidden) and feet. |
| `ears_sideburn.png` | Ears: Stage 6, 6B, and the 6B sideburn trim. |
| `gameplay_scale.png` | About 160 px tall at actual pixels, and at 3×. |
| `uv_layout.png` | The atlas with every UV edge drawn. |
| `uv_bleed.json`, `uv_bleed_stage6.json` | Padding and mip-bleed check, 6B and Stage 6. |
| `checks.json` | Intersections. |
| `stats_fit.json`, `stats_bake.json`, `stats_post.json`, `collar_meta.json` | Numbers. |
| Scripts | `Art/Scripts/stage6b_body.py` (fit, bake, post, checks), `stage6b_uvcheck.py`, `stage6b_compare.py`, `stage6b_viewer_sheets.py`, plus `stage6_render.py` presets. Run all with `bash Tools/stage6b_body.sh all`. |

- `stage6_body.py` gained hooks whose defaults reproduce Stage 6 exactly (its outputs were not regenerated, and they still verify).
- The `PACK_MARGIN` argument was added to `stage6_bake.py`.

## Viewer (actual GLB viewer screenshots)

**How the shots were taken:**
- The GLBs are rendered by three.js r170 `GLTFLoader` in the local page `viewer_shots/three_viewer.html`.
  - three.js is the engine model-viewer is built on. Only the library is loaded from the jsDelivr CDN; the models are served from this machine.
  - The loader uses the file's own samplers (mipmaps), alpha modes, normals and UVs, with Neutral tone mapping and a room environment.
- model-viewer was used first. It stops rendering while the app window is hidden, so its shots hung. The three.js page renders on demand.

**What the shots show:**
- **The smile** (`viewer_face_distance.png`):
  - At 5 m, Stage 6's smile is three dots. 6B's is a continuous line.
  - At 8 m, Stage 6 has no smile and 6B still shows a faint line.
  - At gameplay scale (12 m, 172 px) neither shows much (see remaining defect 4).
  - Stage 6's hard white eye fringes are also gone.
- **Collar, shoulder, waist, knot, hands, feet** (`viewer_closeups.png`):
  - The skin band under the back of the collar and the skin slivers at the shoulders are gone.
  - The knot has no hole.
  - The band under the shirt hem is check cloth.
- **Ears** (`viewer_ears.png`): Stage 6, 6B, and the trim variant.

## Root causes and fixes (Priority 1)

| Defect | Root cause (measured) | Fix |
|---|---|---|
| **Broken, dotted smile** in the GLB viewer | The overlay material is `MASK` with cutoff 0.5 and a mipmapped sampler. The smile line is about 10 px thick in the 2048 atlas. From mip 3 down its alpha averages below 0.5, so it breaks into dots and then disappears. Transparent texels held black RGB, which gave dark and white eye fringes. Ruled out: depth (overlay offset 0.9–1.5 mm), normals and UVs (cell 0 UVs are 7 px inside the cell). | `Char_FaceAtlas` set to `BLEND` (no cutoff). The RGB of every transparent texel takes its nearest visible colour (alpha unchanged), so the mips average line colour, not black. **Expression atlas compatibility is preserved:** same image size, cells, UVs and alpha. |
| **Purple, grey and white waistband artifacts** | (a) Stage 6 painted the rows under the shirt hem a flat green fill. (b) Bake texels anti-aliased against the magenta "missed" marker. The bright ones were already removed in Stage 6; dark ones over the green cloth come out dark lilac (about 94,61,96). (c) The generated longyi ends raggedly under its own, lower, shirt hem; once 6B continued the cloth upward, its torn edge produced a jagged dark line. UV bleeding was **not** the cause: Stage 6 had 0% bled texels at mips 1–3. | The rows under the hem bake from the longyi cloth band copied upward, and the torn originals are removed from the bake source (the knot excepted). Any texel whose red and blue both exceed green is replaced by its nearest clean texel: no colour of this character has that hue. 10,744 texels, mostly the hidden knot underside. |
| **Skin near the collar and shoulder** | Stage 6 tagged every neck row of the torso as skin. At the back and sides those rows are the shirt under the collar, or visible between the shirt and the collar. Probe: of the neck faces at the back, rays from 8 mm outside hit 13 misses, 4 shirt and 3 skin. Not mip bleed: verified with mipmaps off. | A neck row is shirt where it lies below the collar's top line at its angle around the neck. It stays skin above the collar and in the open front V (25° each side of centre). **Two attempts:** (1) taking the label of the generated surface put white patches on the throat; (2) the collar-geometry rule, first with the collar's lower edge as the line (which left a skin sliver beside the collar at each shoulder), then with its top line. |
| **Irregular collar** | Stage 6 decimated a cut of the generated collar: 59 debris fragments, 21% of triangles under 10°, 20 non-manifold edges. | **Replaced by a small designed collar**, after two failed repairs (below). |
| **Dark artifact on the knot** | The latitude-longitude knot shell had 56 faces folded inward at its side poles. Viewers cull them as back faces, so you see a hole. | Cube-sphere shell (8×8 per side) with a fold-over relaxation: 768 triangles, 0 inward faces. |
| **UV padding and bleeding** | Margin 0.004 left gaps as small as 2 px. Island-texel bleed: 0.03% at mip 4 and 1.71% at mip 5. | Margin 0.008, and the collar is now one island instead of about 250. Results below. |

### Collar attempts

1. **Stage 6 decimated cut:** debris, slivers, non-manifold edges.
2. **6B repair and isotropic remesh (pymeshlab):**
   - Clean-looking, but the surface came out **non-orientable**: 79 non-manifold vertices, and winding still inconsistent after splitting them and re-orienting.
   - So the UV unwrap shattered it: 3,169 GPU vertices for 1,132 mesh vertices, adding about 2,100 GPU vertices to the body.
   - It is also a culling risk in a real renderer.
3. **Designed strip (`designed_collar`, accepted):**
   - One orientable quad strip shaped from the generated collar. For every angle around the neck, the outermost generated surface gives the fall.
   - Its profile: a fold turning inward, a short stand inside, and one underside row for edge thickness.
   - Its lower edge is a set of straight cuts through measured control points (`collar_meta.json`):
     - the band at the back (z 0.644);
     - the two points (58° and 300°, z 0.606 and 0.608);
     - the notches (43° and 316°);
     - the front centre.
   - Two earlier edge versions were rejected. Smoothed uniform columns rounded the points off, and the raw per-angle edge was jagged.
   - Result: 576 quads (1,152 triangles; Stage 6 collar 1,099), winding consistent, one UV island.

## Clothing fidelity (Priority 2)

| Item | Result | Measured on the generated mesh |
|---|---|---|
| **Front longyi flap** | Two columns straddle the measured flap edge, 1° either side, from the hem to the lower roll. Same topology. Step 16.2 mm. | Edge at −25° (low) to −28.7° (high), jump 14.8 mm |
| **Two waistband rolls** | Rows placed 2 mm above and below each measured roll edge, per column. Steps 3.6 mm (upper) and 3.1 mm (lower). | 4–5 mm per roll |
| **Rolled sleeve cuff** | One extra ring per arm, 16.5 and 12.5 mm before the hem, with the cuff rings kept out of smoothing. Step median 1.4 / 1.6 mm (max 5.3 / 14.2). | About 4 mm at the cuff's top edge |
| Longyi silhouette | Unchanged: bounds within 0.8 mm of Stage 6. The tube is still 48 columns. | |

- **Rolls:** two attempts (1.1 mm, then 2 mm row offsets). They read as two rolls but are softer than the generated ones. A third offset tweak is not worth it.
  - The next technique would be a designed fold profile with an undercut row, or a small normal map.
  - That is cheap to do during Stage 7 if the rolls must be stronger once deformation is in.
- **Cuff:** softer than measured, but visible as a rolled edge in the shoulder and hand views.

## Minor refinements (Priority 3)

- **Palm width:** 0.0877 → 0.0793 normalised (**−9.6%**).
  - The fingers, their loops and the joint rings are untouched; the knuckle row and the wrist follow.
  - Visible in the hand views.
- **Toes:** four soft toe-gap lines painted on the foot texture. No geometry change, and the feet are not rebuilt.
  - Foot texel scale raised from 0.5 to 1.0 so the lines have texels.
  - Visible from the front; subtle at gameplay scale.
- **Sideburn trim** (separate file `student_stage6b_sideburn_trim.glb`):
  - Hair vertices that lie in front of an ear's outline (a ray toward the head meets the ear) collapse onto the nearest kept hair vertex along the hair surface.
  - That ends each lock where it meets the ear, rather than moving it.
  - 116 vertices (99 left, 17 right); the furthest moves 23.4 mm (the lock tip's length).
  - The hairstyle silhouette is unchanged. The main candidate keeps the approved hair.

## Statistics

| Node | Triangles, Stage 6 | Triangles, 6B | GPU vertices, Stage 6 | GPU vertices, 6B | Polygons (quads), 6B |
|---|---|---|---|---|---|
| Student_Body (body, hands, feet, collar) | 6,183 | 6,300 | 5,012 | **4,334** | 3,762 (2,538) |
| Student_Longyi (tube + knot) | 3,664 | 3,648 | 2,303 | 2,207 | 2,208 (1,440) |
| Student_FlipFlops | 1,128 | 1,128 | 1,278 | 1,278 | 1,128 triangles |
| **Body and clothing** | **10,975** | **11,076** | **8,593** | **7,819** | |
| Head, overlay, ears, hair + tuft (unchanged) | 24,823 | 24,823 | 30,640 | 30,640 | |
| **Whole character** | **35,798** | **35,899** | **39,233** | **38,459** | |

- **Triangles:** +101 (the collar strip +53; the cuff rings).
- **GPU vertices:** −774. The collar is one island instead of about 250, and the knot is a cube-sphere.
- **Materials:**
  - Unchanged: body and clothing share one material and one 2048 atlas, and the file has 6 materials and 4 images.
  - `Char_FaceAtlas` is now alpha `BLEND`.
  - File size 9.4 MB (Stage 6: 9.5 MB).
- **UV:**
  - 67.2% of the atlas is covered (Stage 6: 72.9%), because the margin doubled.
  - Estimated texel density is about 4% lower: the square root of the coverage ratio.
  - 1.12% of covered texels were missed by the bake rays and filled from their neighbours.

## UV padding and bleeding (`stage6b_uvcheck.py`)

**Method:**
- Each island's texels at mips 1–5 are compared with a clean mip in which everything outside the island is the island's own colour.
- A texel counts as bled if it differs by more than 12/255.

| | Stage 6 | 6B |
|---|---|---|
| Islands | 401 (body 278) | **138** (body 26) |
| Gap between islands, min / p10 / median | 2.0 / 11.2 / 13.0 px | **15.8 / 16.8 / 18.3 px** |
| Bled island texels, mip 1 (1024) to mip 4 (128) | 0 / 0 / 0 / 0.03% | 0 / 0 / 0 / 0% |
| Bled island texels, mip 5 (64 px) | 1.71% | **0.44%** (1 island over 5%) |

**Face atlas (`stats_post.json`):**
- Drawn features (alpha ≥ 128) stay 15 px or more inside cell 0's borders.
- A faint full-cell skin haze (alpha up to 106) reaches the border. That is the design, and it is harmless here because only cell 0 is filled.
- With all 16 expression cells filled in the game atlas, mips below 32 px per cell would mix neighbouring cells' haze. That is invisible at that size.

## Intersections (`checks.json`)

| Pair | Stage 6 | 6B |
|---|---|---|
| Arms and hands × longyi | 0 | 0 |
| Legs and feet below the hem × longyi | 0 | 0 |
| Torso above the hem × longyi (the tuck, intended) | 41 | 28 |
| Feet × flip-flops (straps over the feet, intended) | 283 | 283 |
| Hair × body | 181 | 126 |
| Head skin × body (the neck overlap, intended) | 189 | 179 |

## Gameplay and rig compatibility

- **Size and pose match Stage 6:** height 1.36 m, soles at 0, the same A-pose, and bounds within 1.5 mm. The narrower palm accounts for that 1.5 mm.
- **Parts:** the same node names and the same parts, so the skeleton contract in `Docs/character_schoolboy.md` is unaffected.
- **The new collar:** one strip whose columns run around the neck. Its rows run from the edge, over the fold, to the stand, and it weights naturally to the neck, chest and shoulders.

## Remaining defects and limitations

1. **Waistband, back:**
   - In close-ups, a faint jagged dark fringe remains just under the back of the shirt hem: the generated cloth's own shading copied with the band.
   - Two attempts were made, so it is reported rather than tweaked again. It is not visible at gameplay scale.
2. **Rolls and cuff are softer than the generated mesh:**
   - Rolls are 3.1–3.6 mm against 4–5 mm; the cuff median is 1.4–1.6 mm against about 4 mm.
   - Proposal above (designed fold profile or normal map) if needed after deformation tests.
3. **Collar front centre:** under the chin, where the strip's two ends meet, the wireframe crumples slightly, and a narrow white sliver shows beside the throat in the close front view. Not visible at gameplay scale.
4. **The smile is too thin to read at gameplay distance:**
   - The render defect (dots) is fixed. But the line, about 10 px in a 512 px cell, averages away below about 250 px character height.
   - The face design is locked, so this is a team decision. Options: a thicker smile line in the atlas, or a distance cell with a bolder line.
5. **Godot:**
   - The production face shader must use alpha blend, or alpha-to-coverage / alpha antialiasing, when the new character is integrated. A plain alpha cutoff with mipmaps brings the dots back.
   - Nothing in `Game/` was changed.
6. **Sideburn trim variant:** in the three-quarter front view, a dark lock still shows in the ear's hollow. It is deeper hair, not a tip in front of the ear outline, so the trim leaves it.
7. **Neck colour rule:** it uses the designed collar's angles, so a future collar change must regenerate `collar_meta.json`. That happens automatically: the fit step writes it.
8. **Lilac filter:** it replaces any texel with red and blue both above green. It changed 10,744 texels, almost all on the knot's hidden underside, and none in a visible palette colour.

## Ready for Stage 7?

All Priority 1 defects found in this pass are fixed and verified in the GLB viewer. Priority 2 and 3 items are applied, with the limits above.

Static character refinement stops here, as requested. **Stage 7 has not started:** skeleton fitting, weights, corrective deformation, longyi movement and pose validation.
