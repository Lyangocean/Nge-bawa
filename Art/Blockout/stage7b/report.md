# Stage 7B report: deformation tests (isolated, test-only)

**Status:** **stopped after the low-stress tier**, as the brief requires when low-stress tests show significant deformation failures. The higher-stress poses are defined (`stage7b_poses.py`, tier `high`) but were **not run**. Waiting for review. Nothing was corrected.

**Scope:**
- Test file: an isolated copy of the 7A rig, `student_stage7b_posetest.blend`.
- Only pose data was used. Each test pose is stored as an action (`7B_L01` … `7B_L11`, fake user), and the file is saved at rest with no action assigned.
- **Unchanged:** the armature, meshes, weights, shape keys, materials, UVs and textures.
- **Not touched:** the 7A outputs, production (`Game/`, `Art/Exports/`, `Art/Blender/`) and the Codex repo.
- **Not done:** no bag, no cosmetic changes, no integration, no push or commit.

## Deliverables

| Brief item | File |
|---|---|
| Isolated Stage 7B test Blender file | `student_stage7b_posetest.blend` (14 pose actions and the pose definitions as a text block) |
| Reproducible pose-test script and pose definitions | `Art/Scripts/stage7b_poses.py` (definitions), `stage7b_pose_test.py` (Blender: build, render), `stage7b_measure.py`, `stage7b_sheets.py`; runner `bash Tools/stage7b_pose_test.sh <scratch> low all <7A rest renders>` |
| Rest-pose comparison | `rest_pose_compare.png`, `rest_pixel_diff.json` |
| Low-stress pose contact sheet | `lowstress_contact.png` |
| Higher-stress pose contact sheet | **Not produced: escalation stopped** (see "Escalation decision") |
| Normal and Hitched longyi comparisons | `longyi_normal_vs_hitched.png` (textured), `longyi_normal_vs_hitched_clay_wire.png` |
| Close-ups | `closeups_shoulders_elbows.png`, `closeups_knees_ankles.png`, `closeups_hands.png`, `closeups_neck_collar.png` |
| Gameplay-scale renders (~172 px) | `gameplay_scale.png` (native 256 px renders, not resized) |
| Failure images (front, side, three-quarter) | `failures.png` |
| Pass/fail matrix | below |
| Measurements | `measurements/measure_low.json`, `measure_sweep.json`, `build_low.json`, `render_index_low.json` |
| Baseline checksum verification | below; `outputs.sha256` |

## Method

**Poses.**
- Script-defined static poses, rotation only (`stage7b_poses.py`). Rotations are written in the rest frame and carried by the parent bone.
- Standing poses move the `root` so the lowest sandal vertex stays at the rest floor height.
- Every pose was evaluated with the armature modifier and the shape key at **Hitched 0 and Hitched 1**.

**Measurements** (`stage7b_measure.py`, compared against the rest pose at the same Hitched value):
- **Intersections:** mesh edges crossing another mesh's triangles, or the same mesh's non-adjacent triangles. Each crossing is labelled by the nearest bone.
  - The rest pose already has crossings from the 6B layering: shirt over waistband 53/104 edges, collar and sleeves 65 body-self, head-skin overlap 102/68.
  - So only **new** crossings count.
- **Legs through the longyi:** body vertices whose segment from their own bone axis crosses the cloth. Depth is the distance to the cloth.
- **Cloth inside the body:** longyi vertices with no body crossing between them and the leg axis.
- **Stretch:** edge-length ratio.
- **Joints:**
  - thickness ratio (distance to the posed bone pair; median and 5th percentile);
  - cross-section area on the bisector plane (elbow, wrist, knee, ankle, neck);
  - the joint angles actually reached.
- **Waist and knot:** the rigidity of vertices that are 100% `hips`.

**Renders:**
- Same EEVEE, AgX and three-light set-up as `stage6_render.py`.
- Full figure in textured and clay. Close-ups follow the posed joint in clay, wire and textured; the knee and hip also with the longyi hidden.
- Longyi views at Hitched 0 and 1. Gameplay scale: 256 px with the character about 172 px tall.
- Every pose was inspected by eye as well as measured.

## Rest-pose comparison

**L01** (test file, no pose):
- Evaluated vertices equal the 7A/6B rest exactly: **0.0 m** on all 9 meshes.
- Renders match the 7A rest renders: **0 pixels** over 8/255 in 6 views; max difference 5/255.

**Baseline checksums:**
- `Art/Blockout/stage7a/baseline.sha256`: **34/34 OK** before and after.
- `Art/Blockout/stage7a/outputs.sha256`: **19/19 OK** before and after.
- The earlier stages' `outputs.sha256` files all verify.

## Pass/fail matrix (low-stress tier)

Legend:
- **P** = pass.
- **m** = minor: measured, but not visible at gameplay scale.
- **F** = fail: visible, or beyond the criteria.
- **—** = not stressed by this pose.

Numbers are the worst of left and right.

| Pose | Neck / collar | Shoulders | Elbows | Wrists / hands | Hips | Knees | Ankles / feet | Longyi H0 | Longyi H1 | Arms vs longyi | Result |
|---|---|---|---|---|---|---|---|---|---|---|---|
| L01 neutral rest | P | P | P | P | P | P | P | P | P | P | **Pass** |
| L02 relaxed standing (arms 19°) | — | m¹ | P | P | — | — | — | P | P | **F** (wrists sink into the longyi sides, visible from behind) | **Fail (F2)** |
| L03 idle weight shift | P | m¹ | P | P | P | P (14°) | P | m (3 vertices, 1.0 mm) | m (4 vertices, 1.0 mm) | F (as L02) | **Fail (F2)** |
| L04a head turn 35° | m (8 new head/collar crossings, not visible) | — | — | — | — | — | — | P | P | F (as L02) | **Pass** for the neck |
| L04b head tilt 15° | P | — | — | — | — | — | — | P | P | F (as L02) | **Pass** for the neck |
| L04c nod down 20° | P (neck area 1.02) | — | — | — | — | — | — | P | P | F (as L02) | **Pass** for the neck |
| L04d look up 20° | P (area 0.98) | — | — | — | — | — | — | P | P | F (as L02) | **Pass** for the neck |
| L05 arm swing (25 / 20) | — | P (thickness p5 0.96) | P | P | — | — | — | P | P | m (the swinging hand brushes the longyi) | **Minor** |
| L06 walk contact | — | P | P | P | P | P | m (toe bend: 18 new sandal/foot crossings) | **F**: legs through 27 mm, cloth inside 44 mm, hem ×2.51 | **F**: 12.6 mm, 10 mm, ×1.99 | **F** (visible from the front) | **Fail (F1, F2)** |
| L07 walk passing (knee 48°) | — | P | P | P | P | P (area 0.96) | P | **F**: 20 mm, 36 mm; hem strip drags behind | **F**: 9.3 mm, 6.7 mm | m | **Fail (F1)** |
| L08 opposite contact | — | P | P | P | P | P | m | **F** (as L06, mirrored: 27 mm, 44 mm, ×2.48) | **F**: 12.2 mm | **F** | **Fail (F1, F2)** |
| L09 elbows 60°, knee 60° | — | P | P (area 1.02; inner-fold thickness p5 0.74) | P | P | P (area 0.98; p5 0.73 at the inner crease) | P | **F**: a hole 38 mm deep, visible at 172 px | **F**: 18 mm, still visible | m | **Fail (F1)** |
| L10 hand open | — | — | — | P | — | — | — | P | P | F (as L02) | **Pass** for the hand |
| L11 hand grip | — | — | P | m² (knuckle strip) | — | — | — | P | P | m | **Pass** for the hand (minor) |

**Waist and knot:** the 100%-`hips` vertices follow the hips to within 0.0001 mm in every pose. **Pass.**

**Wrists:** the cross-section and thickness stayed at 0.98–1.00 in every pose. Wrist flexion and twist are **not** in the low-stress list and were **not tested**.

**Notes:**
1. ¹ About 100 new body self-crossing edges at the armpit whenever the arms come down from the 49° A-pose. They sit under the sleeve; no render shows them, but I did not render the inside of the armpit.
2. ² A 0.9 mm edge strip on the back of each finger's middle knuckle stretches up to ×14.3 (to about 13 mm) at full grip, because one joint loop carries the whole back-of-knuckle arc. The skin is plain, so it reads as a crisp knuckle. Not visible at 172 px.

## Escalation decision

The low-stress tests show a significant failure: **F1** breaks the longyi in every walk-relevant pose, visibly at gameplay scale, at both Hitched values. Following the brief ("If the low-stress tests reveal significant deformation failures, stop escalation and document the failures"), **the higher-stress tier was not run.** Those poses (wide stride, running, raised knees, crouches, arms raised, flexion at 90° and 120°, torso rotation, jump) would only add more of F1 until it is fixed.

Measurement-only sweeps (not stored in the test file) were run to find the limits for the proposed corrections. Values are max penetration depth in mm.

| Left thigh | Forward (knee 5°), H0 | Forward, H1 | Back (knee 15°), H0 | Back, H1 |
|---|---|---|---|---|
| 5° | 0 | 0 | **3.6** (cloth inside 12.8) | 0 |
| 10° | 0 | 0 | **12.9** | 0 |
| 15° | 3.2 | 3.2 | 16.4 | 2.6 |
| 20° | 7.9 | 7.9 | 23.4 | 6.4 |
| 25° | 12.6 | 12.6 | 40.9 | 10.3 |
| 30° | 18.0 | 18.0 | 39.8 | 14.3 |

| Relaxed arm, angle from vertical | 15° | 19° | 23° | 27° | 31° | 35° |
|---|---|---|---|---|---|---|
| Hand/forearm × longyi crossings | 288 | 137 | 63 | 41 | 21 | 10 |

## Failures

### F1. Legs pass through the longyi (blocker)
- **Poses:** L06 and L08 walk contact (thigh +25° / −18°, knee 5° / 18°), L07 passing (swing knee 48°), L09 knee 60° (thigh 30°). Measured angles are in `measure_low.json` → `joints` and `angles`.
- **Hitched:** fails at both. H1 halves the depth but does not remove it (L06 12.6 mm, L09 18 mm).
- **Mesh and bones:** `Student_Longyi` against `Student_Body`, at `thigh.L/R` and `shin.L/R`.
  - Front panel: the forward thigh and knee come through it.
  - Back panel: the back shin and calf come through it.
  - Hem: stretched up to ×2.51 between the legs. In L07 a strip of hem drags behind the swinging leg.
- **Images:** `failures.png` rows 1–6 (front, side, three-quarter, back, under) and `longyi_normal_vs_hitched*.png`.
- **Visible at gameplay scale:** **yes.** Skin-coloured holes in the green longyi in L06, L08 and L09 at 172 px (`gameplay_scale.png`), at H0 and H1. L07 is less visible.
- **Likely root cause** (7A design, confirmed by the sweep):
  - The longyi follows the same-side thigh at most 0.8, so the cloth lags the leg.
  - It has no shin weight, so the calf pushes through the back as soon as the knee bends behind the body (5° back is already 3.6 mm).
  - Front and back centre are split 50/50 between the legs, so a single tube cannot stay outside two diverging legs.
  - The four hem bones exist but are not driven by anything.
  - Hitched lifts the hem but keeps the same weights.
- **Severity:** **Blocker.** A natural walk needs about ±20–25° of thigh swing; the longyi survives about +10° forward and 0° back at H0.
- **Proposed minimal correction** (not executed; needs approval; the two-attempt rule applies):
  1. **Longyi weight revision only:** no geometry, UV or texture change. Give the panel over each thigh 1.0 of that thigh, add a shin share behind the calf above the hem, and narrow the front/back centre blend.
  2. **Drive the existing hem bones** (`longyi.F/B/L/R`) from the thigh angles: front out with the forward thigh, back out with the backward one. No new bones; for the test, a driver in the test file only.
  3. Only if 1 and 2 fail twice: **corrective shape keys** on the longyi driven by thigh flex and extension (±20°). This adds blend shapes, an interface addition.

  In every case: re-run the same L06–L09 tests and the sweep. Target: 0 legs through the cloth for thigh ±25° at H0 and ±35° at H1.
- **Animation note (no change now):** even after the fix, a short longyi stride (thigh about ±15–20°) is culturally plausible for a walk. Running would use Hitched.

### F2. Hands and forearms pass into the longyi and hips when the arms hang naturally (major)
- **Poses:** L02 relaxed standing (upper arm 19° from vertical, elbow 11°). The same arms are in L03, L04, L10 and L11, and the swing poses L05–L08.
- **Hitched:** independent of it (the crossings are at hip height).
- **Mesh and bones:** `Student_Body` forearm, hand and fingers against `Student_Longyi` (58–90 crossing locations), plus the body's hip at `bag.01` / `hips`.
- **Images:**
  - the `failures.png` last row: the back view shows both wrists sunk into the longyi sides;
  - the L06 row: the front view shows a skin patch where the back-swinging hand goes through the cloth.
- **Visible at gameplay scale:** at rest pose, slightly (the wrists look cut off from behind). In walk contact, yes (a skin patch on the longyi front).
- **Likely root cause:**
  - The 6B longyi is wide at the hips and the arms are short, so a hand hanging closer than about 27–30° from vertical meets the cloth (sweep above).
  - Production idle used 11.6°, so the old clips would make this worse (7A risk R1/R3).
  - Nothing deforms the cloth away from the hand.
- **Severity:** **Major.** Visible in idle from behind and during walk arm swing. Not a rig defect; a geometry and pose-range conflict.
- **Proposed minimal correction** (not executed; needs approval):
  1. **Pose rule for animation:** relaxed arms about 27–30° from vertical (41 → 21 crossings), and arm swing kept outward of the hip. No asset change. Check the look with the team, because 30° reads slightly "puffed out".
  2. If the team wants arms closer: a small **inward-only clearance** on the longyi's hip sides as a corrective shape driven by the upper-arm angle.

  Narrowing the longyi silhouette itself would be a design change and is **not** proposed.

### F3. Minor findings (measured, not visible at gameplay scale)
1. **Armpit self-crossing** (about 100 edges) when the arms come down from the A-pose. Hidden under the sleeve. Re-check in the high-stress arm poses after F1 and F2.
2. **Knuckle strip stretch** at full grip (×14 on a 0.9 mm edge). Option: widen the finger joint blend by one loop (weights only). Low priority.
3. **Toe bend into the sandal:** 18 new crossing edges in L06 (toe 20°). The sandal sole follows the foot but not the toe. Option: give the sandal's front strap and sole tip a toe share. Low priority.
4. **Head turn 35°:** 8 new head-skin/collar crossings (jaw edge over the collar). Not visible in the close-ups. Re-check in the high-stress head pose.
5. **Inner-fold thickness** at a 60° elbow and knee: p5 0.73–0.74, while the cross-section area stays at 0.98–1.02. That is normal crease compression with no volume collapse. Re-check at 90° and 120°.

### Observations (no action; cosmetic changes not approved)
- **Thigh skin at Hitched = 1:** when the hem lifts, the thigh and knee skin is visible (L06, L07, L09 at H1). At 172 px it reads as plain skin; the low texture density shows only in close-ups. Observation only.
- **Collar shards:** small white collar-stand shards at the neck are already in the rest pose (`closeups_neck_collar.png` row L01). They come from the 6B baseline, not from deformation.

## What was not tested (and why)
- **The higher-stress tier:** wide stride, running stride, raised knees, moderate and deep crouch, arms raised forward, sideways and overhead, elbow and knee at 90° and 120°, torso twist and side bend, jump anticipation, landing and tuck, head down and tilt combined, full fist. **Stopped by the escalation rule.**
- **Wrist flexion and twist:** not in the low-stress list.
- **Anything in Godot (7C).** Not done.

## Deferred work (recorded, not executed)
- Re-baking the existing position-keyed clips for the new rest axes and bone lengths (7A R3).
- Godot skeleton import validation.
- Face atlas and alpha BLEND validation.
- Gameplay-scale smile readability.
- Parasol grip validation (7A R4).
- Cowlick and other spring behaviour.
- Production animation.
- A playable character demo.
- Replacing the production character.

Codex playtests continue with the clearly labelled old student character. Nothing in production changed.
