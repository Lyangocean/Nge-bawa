# Stage 6: production body and clothing retopology (2026-12-07)

**Isolated, not a production asset.** No rig, weights, animation or Godot integration. Nothing in `Game/`, `Art/Exports/` or `Art/Blender/` changed. Stages 3–5 and the originals are unchanged (checksums re-verified, see the end).

**Result.** The generated 145k-triangle body is replaced by a designed, deformation-ready mesh of **10,975 triangles** for the body and all clothing. It keeps the approved silhouette, uniform and proportions.
- The head, face overlay, ears and the 4D 15k hair are **byte-identical** to the approved files (`glb_tools.identical`).
- Warm A is applied as the provisional skin. The original colour is kept as a second file.
- The neck seam is gone: the colour and the shading now continue from the head onto the body.

## Files

- **Candidates**
  - `student_stage6.glb`: the candidate. Warm A skin, head from `stage5/warmth/warm_a.glb`.
  - `student_stage6_original_colour.glb`: the alternative. Original generated colours, head from `stage5/student_stage5.glb`.
- **Atlases**
  - `student_stage6_atlas_warm_a.png`, `student_stage6_atlas_original.png`
  - `uv_layout.png`: UV edges drawn over the atlas. Blue: body, red: longyi and knot, yellow: flip-flops.
- **Sheets**
  - `compare_full.png`: before and after; front, side, back, three-quarter; textured, clay and wireframe.
  - `joints_topology.png`: shoulder, elbow, wrist and hand, hip and knee; before clay, after clay, after wireframe. The hip and knee rows hide the longyi.
  - `longyi_topology.png`: front, three-quarter, side, back and from below; textured, clay and wireframe.
  - `neck_feet_ears.png`: neck seam, feet and flip-flops, ears; before and after.
  - `gameplay_scale.png`: about 160 px, actual pixels and 3×.
- **Renders:** `views_before/`, `views_after/` (per preset), `renders/` and `renders_textured/` (standard views).
- **Data:** `stats_fit.json`, `stats_bake.json`, `checks.json`, `ears.json`, `template.npz`, `rigid.npz`, `lowpoly.npz`, `bake/uv.npz`, `outputs.sha256`.
- **Scripts:** `Art/Scripts/stage6_body.py fit|bake|checks|ears`, `stage6_bake.py` (Blender UVs and bake), `stage6_render.py`, `stage6_compare.py`. Run everything with `bash Tools/stage6_body.sh all`.

Wireframes rejoin each designed quad: glTF stores triangles, and the renderer pairs them back. The rigid parts are drawn as triangles.

## Method

1. **Designed quad template, wrapped onto the approved surface.**
   - Every template vertex has a core point and is moved along its ray onto the generated mesh. Multi-hit ray cast, outward-facing hits only, with a rule per part (`stage6_body.py` docstring).
   - Misses and outliers are repaired, then radially smoothed.
   - The body is mirror-symmetrised. The largest move is 7.3 mm game, at the sleeves; the measured asymmetry was arms 7.3 mm, torso 6.1 mm, legs 3.4 mm.
   - Winding is oriented outward.
2. **Body (`Student_Body`), one connected, manifold piece.**
   - Torso grid 24 columns × 18 rows, with set-in arm holes.
   - Short sleeves with the rolled cuff step.
   - Arm rings from the cuff to the wrist.
   - Hand: designed from measurements, four fingers and a thumb, two loops at each finger joint, rounded fingertips.
   - Pelvis split at a crotch vertex into two 14-sided legs. The knee band rows are denser.
   - Feet built from measured width and height profiles, with a flat sole and blunt rounded toes.
   - Only boundary: the neck ring, which sits under the head's neck.
   - 0 non-manifold edges. 2,506 of the 2,578 template polygons are quads.
3. **Longyi (`Student_Longyi`).**
   - A 48-column tube, 27 rows plus a rounded hem turn-in and a waistband turn-in, all quads (1,440). Rows are 6 mm apart (normalised) at the waistband and denser around the knee.
   - The waistband top continues straight up under the shirt hem.
   - The shirt ends in a short horizontal lip that tucks into the longyi, so the hem reads as one clean line instead of a sawtooth crossing.
4. **Rigid parts** (no bending; they follow one or two bones).
   - **Collar:** cut from the generated mesh where the shirt stands more than 2.2 mm off the new torso. Border relaxed (this removed the cut's sawtooth), then decimated to 1,099 triangles. Part of `Student_Body`.
   - **Knot:** a designed closed lat-long shell (14 × 28) shrink-wrapped from its centre onto the generated knot. It keeps the two lobes. Its back sinks 4 mm into the tube. 784 triangles, part of `Student_Longyi`.
   - **Flip-flops (`Student_FlipFlops`):** designed from measurements of the generated ones. A bevelled sole slab traced from the measured outline, and a thong strap: two branches from the sole edges, over the foot, to the toe post, snapped to the measured strap and lifted onto the new foot. Mirrored. 1,128 triangles, 0 open edges.
   - The direct cut and decimation of the generated flip-flops was tried first and rejected: 38 shards and floating strap fragments.
5. **UVs and texture**
   - Blender (`stage6_bake.py`):
     - Seams marked from the template.
     - Angle-based unwrap. Smart projection for the rigid parts.
     - Texel density evened out, then each island scaled by its role.
     - Every object packed into **one shared 2048 atlas, one material**.
   - Cycles diffuse-colour bake from the generated textured body.
     - The source is split by texture class: the longyi bakes only from longyi cloth, so it never picks up shirt white or hand skin, and the body never picks up longyi green.
     - Texels no ray reached are left in a sentinel colour and filled from their nearest baked neighbour. Cycles also blends that colour into a few island-edge texels; a final pass replaces every magenta-hued texel with its nearest clean one, and the bake fails if any remain.
   - **Flat fills**
     - **Skin:** every skin face (hands, arms, neck rows, shins, feet, hidden legs and pelvis), chosen by the nearest class of the generated surface.
     - **Navy:** the flip-flops.
     - **White:** the hem lip.
     - **Longyi green (70,117,54, the median waistband colour):** the longyi rows above 0.4355 that tuck under the shirt hem. The generated longyi has no cloth there (it is hidden under the shirt), so a bake shows shirt white and sentinel pink in the thin visible gap.
   - **Warm A**
     - In the candidate, skin is filled with the approved head base colour (236,162,112), then the atlas goes through the same Warm A shift as the head (`stage5_head.warmth` formula). Hands, arms, neck and feet now match the face exactly.
     - Before, the generated body skin was lighter than the head: (255,186,129).
     - The original-colour file keeps the generated body's own skin, and has no shift.

## Statistics

| Node | Triangles before | Triangles after | GPU vertices before | GPU vertices after | Polygons (quads) |
|---|---|---|---|---|---|
| Student_Body (body, hands, feet, collar) | 145,152 (one mesh, all clothing) | 6,183 | 114,909 | 5,012 | 3,677 (2,506) |
| Student_Longyi (tube + knot) | in the body | 3,664 | in the body | 2,303 | 2,224 (1,440) |
| Student_FlipFlops | in the body | 1,128 | in the body | 1,278 | 1,128 triangles |
| **Body and clothing** | **145,152** | **10,975** (−92%) | **114,909** | **8,593** (−93%) | |
| Head, overlay, ears, hair + tuft (unchanged) | 24,823 | 24,823 | 30,640 | 30,640 | |
| **Whole character** | **169,975** | **35,798** (−79%) | **145,549** | **39,233** (−73%) | |

- **Budget:** 10,975 triangles for body and clothing, inside the 8,000–15,000 provisional range. The hair (15,400) is now the largest part of the character.
- **Materials:** body and clothing use 1 material with one 2048 atlas; before, the body also had 1. The whole file has 6 materials and 4 images, as before. File size 9.5 MB (was 17.8 MB).
- **UV efficiency:** 72.9% of the atlas is covered by islands. 58.9% holds baked detail; the rest is the flat-filled skin, hidden, navy and tucked-waist islands, kept small on purpose. 0.83% of the covered texels were missed by the bake rays and filled from their neighbours.
- **Texel density**

  | Area | Density (px per game metre) |
  |---|---|
  | Shirt, longyi and other visible baked cloth | 1,830 |
  | Flat skin | 915 |
  | Hands | 1,100 |
  | Hidden pelvis and legs | 460 |
  | Flip-flops | 550 |
  | Head (4A texture, 1024) | 1,662 |

  - The kit wants the head at about 2× body density. A **1024 atlas** would give the cloth 915 px/m, about 1:1.8 with the head, and use a quarter of the memory. Recommended for mobile at integration; the 2048 file is kept for review.

## Intersections (`checks.json`, edges of one part through the other's surface)

| Pair | Count | Where | Visible? |
|---|---|---|---|
| Arms and hands × longyi | 0 | | No |
| Legs and feet below the hem × longyi | 0 | | No |
| Torso above the hem × longyi | 41 | The designed hem lip tucking into the longyi | No (under the shirt edge) |
| Feet × flip-flops | 283 | Strap and post contact on the foot, toe post between the toes | No: straps sit on the foot by design |
| Head skin × body | 189 | The body's top two rows hug the head's neck 0.3 mm outside it | No: same colour and same normals, so no seam or z-fighting shows in any view |
| Hair × body | 181 | Hair roots at the nape over those neck rows, and nape locks under the collar | No (was 70 hair × shirt in Stage 5, same place) |

- Hidden skin stays inside the longyi with a 6 mm margin: 7 pelvis and 43 leg vertices were clamped.

## Neck seam

Resolved in colour and in shading:
- The body's top two rows follow the Stage 5 neck.
- Every body vertex within 8 mm of the head skin blends its normal to the head's smooth normal. 171 GPU vertices; full blend within 1.5 mm.
- The skin now has the head's colour.

`neck_feet_ears.png` shows the continuous neck from three angles.

## Ears (evaluated, not applied)

- An isolated flare was tested: the outer ear pushed outward, root fixed, by up to 2.5 mm game.
- Hair crossings fall only 717 → 675, and the renders at 0 and 2.5 mm are visually identical.
- The visible dark spike is a sideburn lock tip coming out in front of the ear's top, not through the ear, so moving the ear cannot hide it. **The ears are left byte-identical.**
- The real fix is a local trim of that one lock tip on each side (a few vertices of the frozen hair). That needs approval because the hair is locked.

## Longyi topology and proposed deformation strategy (for the rigging stage)

- **Rows (game height):**
  - waist 0.583 m (rim), then every 8–9 mm down to 0.465 (waistband and knot zone)
  - then 0.441, 0.414, 0.384, 0.353 (hip to thigh)
  - the knee band 0.322 / 0.299 / 0.279 / 0.257
  - then 0.231 … 0.159 (hem), rounded hem turn-in
- **Columns:** 48, evenly spaced. The back centre column is the UV seam, so the check pattern is continuous across the front.
- **Skinning:** waist rows 100% `hips`. Below the crotch (about 0.47 m), each column blends from `hips` toward the thigh on its side; the front and back centre columns split 50/50 between both thighs. No `shin` weight on the tube, so it never wraps a bent knee.
- **Walking and running:** add 4 hem bones (front, back, left, right) under `hips`, each driven toward the average swing of the nearer thigh by a `SpringBoneSimulator3D` chain or a small script. The tube then opens around a striding leg instead of letting the leg pass through it. Acceptance test: the walk and run extremes on the test-pose sheet with no leg through the cloth.
- **Jumping:** the same hem bones with spring damping give a little flutter on take-off and landing (visual only).
- **Sitting:** the thigh weights carry the front panel forward over the knees; the back rows stay on `hips`. Check the 90° knee pose.
- **`Hitched` shape key:** rows below the knee band (0.257 m and lower) move up to just above the knee (≈0.31–0.33 m) and tighten 8–12% toward the legs. Rows 0.299/0.279 take the gathered fold, which is why the knee band is denser. The hem turn-in rows move with the hem. The knot and the waist do not move.
- **Knot:** rigid, 100% `hips`.

## Gameplay and rig compatibility

- **Node names:**
  - `Student_Body`, `Student_Longyi`, `Student_FlipFlops`, plus the unchanged head nodes.
  - `Student_FaceOverlay` is unchanged: same UVs, indices and clearance. The 4×4 expression atlas and the `frame` uniform still apply.
  - The longyi is its own mesh, so the `Hitched` shape key can live on it as the contract requires.
- **Frame:** the same game frame and scale as Stage 5. Soles at y = 0, height unchanged, so the capsule fit is unchanged.
- **Bones:** the contract (root, hips, spine, chest, neck, head, limbs, `hand.R` parasol, `bag.01/02`, `tassel.F/B`, `hair_tuft.01/02`) is unaffected. Edge loops sit at the shoulder ring, at the elbow band (several rings across the joint), at the wrist ring, at the finger joints (2 each), at the hip split and at the knee band. Bones will be fitted to this mesh in the rigging stage, as planned.
- **Not done in this stage:** rig, weights, shape keys, animation and Godot import. These wait for approval.

## Remaining defects and risks

1. **The longyi front fold panel is softened.** The original has an overlapping front flap with a crisp edge from the knot down to just above the hem. The tube follows its outer surface, but with 48 even columns the edge becomes a soft ramp. Its line survives mostly in the baked texture. At 160 px the difference is small but visible as a less "worn" longyi.
   - **Proposed fix (one attempt, needs approval):** aim two columns per row to straddle the measured panel edge, and two rows at the panel's bottom edge. This gives a crisp designed step that also deforms cleanly.
2. **The waistband rolls are flattened.** The original's two rolled bands under the knot are mostly lost in clay; the texture keeps their colour bands.
   - Proposed with item 1: support rows at the measured roll creases.
3. **The rolled sleeve cuff is softer** than the original's crisp band (shoulder rows). It could take one extra support ring.
4. **The hands are a little fuller** than the generated ones (wider palm, slightly spread fingers). They read as stylised mitt hands at 160 px. They are designed, so they can be slimmed in one parameter (`build_hand` palm width 0.94 → about 0.85) if the team prefers.
5. **The toes are not separated.** The generated feet had sculpted toes. The new feet are clean rounded forms with a blunt toe end, chosen after two failed fitted attempts (blocky, then wedge-shaped).
   - At 160 px the flip-flop and foot read correctly.
   - In close-up, the toes could come back as texture lines in the atlas (cheap) or as 4 shallow toe lobes in the designed foot (geometry). Team's choice.
6. **Hair lock tips at the ears** remain (see Ears). A trim needs approval.
7. **Collar:** a decimated rigid cut. It is clean at gameplay scale, but in close-up it has irregular triangles, 13 small pieces and 20 non-manifold edges. It is rigid and only follows `chest` and `neck`, so this does not affect deformation. A designed collar band can replace it if the close-up camera needs it.
8. **Skin is flat colour.** The generated body's faint skin shading (knuckle and ankle hints) is replaced by the flat fill. That is consistent with the toon shaders, which do the shading in Godot.
9. **Deformation is not yet proven.** Loops are placed for bending, but only the rigging stage's test-pose sheet will confirm it (elbow 120°, knee 90°, walk and run extremes, `Hitched` 1.0).
10. **The tucked waist rows are plain green.** The thin strip visible between the shirt hem and the waistband has no check pattern. It reads as the waistband edge at every review distance; a hand-painted or copied check strip could be added later.
11. **Atlas size.** 2048 is more than the kit's head-to-body ratio needs; use 1024 on mobile (see Statistics).

## Ready for the next stage?

The body and clothing are clean, light and in one material. The neck seam is gone, and silhouette, uniform and proportions are kept.
- Items 1–2 (longyi panel edge and rolls) are the main fidelity gap. I recommend one approved attempt at them before rigging.
- Rigging and animation have not been started.
