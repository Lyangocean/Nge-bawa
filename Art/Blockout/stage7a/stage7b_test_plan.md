# Stage 7B test plan: deformation validation (prepared, not run)

**Status:** prepared during Stage 7A. **Not run.** Stage 7B starts only after Stage 7A is approved.

**Input:**
- `Art/Blockout/stage7a/student_stage7a_rig.blend` and `student_stage7a_rig.glb`, frozen by `outputs.sha256`.
- 7B works on copies in `Art/Blockout/stage7b/`. The 7A files stay unchanged.

**Fixes allowed (from the brief):** topology, weights, corrective shapes or rig adjustments. The character is not redesigned. Face, head, hair, proportions, clothing and textures stay frozen.

## 1. Pose library

Each pose is a script-defined pose (`stage7b_poses.py`): rotations only, on the deform bones, in the production roll convention (+X swings forward). Each pose is stored as an action in the 7B test file only.

| # | Pose | Main rotations (left side; the right side mirrors or alternates) |
|---|---|---|
| P01 | Neutral (rest) | none; must match 7A to 1e-6 m |
| P02 | Walking stride | thigh ±25°, knee 15° / 35°, foot ±10°, arm swing ±20°, hips twist 5° |
| P03 | Exaggerated running stride | thigh +55° / −35°, knee 100° on the back leg, arm swing ±60°, elbow 90°, torso lean 10° |
| P04 | Arms raised forward | upper arm 90° forward, then 160° |
| P05 | Arms raised sideways | upper arm to horizontal (about 40° from rest), then fully up |
| P06 | Elbow 90° | forearm 90°, palm in |
| P07 | Elbow 120° | forearm 120° |
| P08 | Knee 90° | thigh 90° forward, shin 90° |
| P09 | Knee 120° | thigh 90°, shin 120° |
| P10 | Deep crouch | thigh 110°, shin 130°, foot 30°, spine forward 20° |
| P11 | Jump anticipation | crouch at about 60%, arms back 40°, chest forward 15° |
| P12 | Jump landing | knees 70°, hips back, arms forward and out |
| P13 | Head rotation and tilt | head yaw ±70°, pitch ±35°, roll ±25°; neck takes 40% of each |
| P14 | Hand open | fingers spread, −10° extension |
| P15 | Hand closed | fingers 90° / 100° / 70° per joint, thumb across |
| P16 | Hand grip | parasol-handle grip around a 25 mm cylinder |
| P17 | Hip and torso rotation | hips ±30° yaw, spine and chest counter-twist ±20° each, side bend ±20° |

Each pose is run twice: longyi at **Hitched 0** and **Hitched 1**.

## 2. Evidence for each pose

- **Renders:** textured, clay, wireframe and weight paint (the bones that move), from front, side, back and three-quarter. Close-ups where the inspection list needs them.
- **Renderer and views:** the same Workbench setup as 7A. No hiding with camera angles or lighting: each joint is shown from the side where its defects are most likely.
- **Godot:** the Godot check is 7C, not 7B.

## 3. Inspection areas and measured pass criteria

| Area | Inspect | Pass criteria |
|---|---|---|
| Shoulders | P03–P05, P17 | No collapse at the shoulder top or armpit: the volume of a local slice keeps at least 85% of its rest value. No chest-to-arm intersection. No sharp crease. |
| Elbows | P06, P07, P03 | Volume kept at 90° (≥ 85% of the local slice); the inner fold doesn't self-intersect, or only by ≤ 2 mm at 120°. |
| Wrists | P14–P16 | No candy-wrapper twist: the wrist ring stays at least 80% of its rest area. |
| Fingers | P14–P16 | Joints bend at the joint loops; no finger intersects another; the thumb pad meets the grip cylinder. |
| Hips | P02, P03, P10, P17 | No pelvic collapse; the thigh–hip crease stays inside the longyi; no thigh poking through the waist. |
| Knees | P08–P10 | Volume kept; the kneecap stays round; ≤ 2 mm self-intersection at 120°. |
| Ankles and feet | P02, P03, P10 | The flip-flop strap follows the foot; the sole stays under the foot (gap ≤ 3 mm). |
| Neck and collar | P13 | No neck thinning below 85% of the ring area; collar not torn from the shirt; no gap between the head-skin overlap and the body (≤ 1 mm). |
| Head layers | P13 | Hair, ears and face overlay move rigidly with the head skin; overlay offset unchanged (no z-fighting distance change > 0.2 mm). |
| Longyi (Hitched 0 and 1) | P02, P03, P08–P12, P17 | **No leg penetration** (signed distance from leg vertices to the longyi ≥ 0, measured and reported per pose). **No excessive stretching:** edge length ≤ 140% of rest. **No detached geometry:** the knot and waist stay on the hips (offset ≤ 1 mm). |

**How each criterion is measured:**
- **Penetration:** BVH ray parity / signed distance between the evaluated meshes (scipy or trimesh).
- **Stretching:** edge-length ratio against rest, per edge.
- **Volume:** cross-section slices at the joint.

Numbers are reported per pose, with the worst vertex highlighted in a render.

## 4. Order of work and fixes

1. Run all poses; record the measurements and evidence sheets first, then fix.
2. Fix weights before adding corrective shapes, and corrective shapes before rig changes. Topology changes need an explanation, because geometry is frozen by default.
3. Expected first fixes (from the 7A risk list):
   - the longyi under the running stride and crouch (R6): more thigh and shin weight, or the hem bones, or a corrective shape driven by the thigh angle;
   - thumb creasing (R12);
   - the collar back with head tilt (R9).
4. **Two-attempt rule:** after two failed attempts with the same technique on the same joint, stop and propose a different technique.
5. **Any change to geometry, UVs, textures or bone names is reported.** Weight changes are listed in a diff.

## 5. 7B deliverables (for the 7B review)

- Pose sheets for each area: textured, clay, wireframe and weight paint; Hitched 0 and 1 for the longyi.
- A measurement table: pose × area → pass/fail with the number.
- The list of fixes, with before/after.
- The updated rig in `Art/Blockout/stage7b/`, with checksums.
- The remaining risks for 7C (Godot).
