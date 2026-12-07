# Stage 7A report: skeleton, weights and the Hitched shape (isolated)

**Status:** Stage 7A is complete and waiting for review. Stage 7B has not started.

**Scope and isolation:**
- Everything was written to `Art/Blockout/stage7a/`, `Art/Scripts/stage7a_*.py`, `Tools/stage7a_rig.sh` and a scratch folder.
- Nothing in `Game/`, `Art/Exports/`, `Art/Blender/`, earlier stage folders or the Codex repository was changed (checked at the end; see "Isolation checks").

**Baseline:**
- The 6B baseline is frozen: face identity, Stage 5 head, 15k hair and cowlick, Warm A skin, face overlay and atlas, body proportions, uniform, longyi, knot, sandals and textures.
- `baseline.sha256` (34 files) verified before work started and again at the end.
- The sideburn-trim alternative (`student_stage6b_sideburn_trim.glb`) was not used and is still separate.
- No cosmetic refinement was done.

## Deliverables

| Brief item | File |
|---|---|
| Isolated rigged Blender source | `student_stage7a_rig.blend` (images packed; armature `MyanmarStudent_Armature`, 9 skinned meshes, `Basis`/`Hitched` shape keys) |
| Rigged GLB export | `student_stage7a_rig.glb` (1 skin, 62 joints, morph `Hitched`) |
| Skeleton hierarchy diagram | `skeleton_hierarchy.png`, `skeleton_overlay.png` |
| Bone compatibility report | `compatibility_report.md` (written before the build; post-build measurements appended) |
| Weight distribution visualizations | `weights_categorical.png`, `weights_spine_head.png`, `weights_arm.png`, `weights_legs_longyi.png` |
| Rest-pose comparison against 6B | `rest_pose_compare.png` (textured, clay, wireframe), `viewer_check.png` (three.js) |
| Hitched evidence | `hitched.png` (textured, clay, wireframe; 0 and 1) |
| Geometry, bone and vertex statistics | this report, `stats_rig.json`, `stats_blend.json`, `stats_crosscheck.json` |
| Unresolved technical risks | "Unresolved risks" below |
| Stage 7B test plan (prepared, not run) | `stage7b_test_plan.md` |
| Checksums | `baseline.sha256` (inputs), `outputs.sha256` (this stage) |

**Scripts:**
- `stage7a_capture.py`, `stage7a_rig.py`, `stage7a_build_blend.py`, `stage7a_checks.py`, `stage7a_render.py`, `stage7a_sheets.py`.
- Runner: `bash Tools/stage7a_rig.sh <scratch> [capture|rig|blend|check|render|all]`.

## Method

### Skeleton
- **Base:** the 28 production bones, with the same names, parents, connections and roll vectors.
  - Every bone aligns its roll to −Y (the front), except `root`, `foot.*` and `toe.*`, which align to +Z.
- **Placement:** fitted to landmarks on the 6B template, which is the actual mesh topology:
  - shoulder joint near the top of the arm-hole ring;
  - elbow at the centre of arm ring 4, wrist at ring 10, knuckles at the knuckle ring;
  - hip, knee and ankle from the leg rings; ball of the foot at 68% of the foot length.
- **Symmetry:** landmarks were mirrored from the left side, so asymmetry is 0.0 mm.
- **Added bones (34):**
  - 30 finger bones (`thumb`, `f_index`, `f_middle`, `f_ring`, `f_pinky`, `.01–.03`, both hands), rolled to the hand normal.
  - 4 longyi hem bones (`longyi.F/B/L/R`) under `hips`.
- **Not added:** control or IK bones. All 62 bones deform.

### Weights
- **Designed, not automatic.** No automatic weighting was used.
  - Every weight is a written function of the template's rings and heights.
  - Formulas: `stage7a_rig.py` (`chain_torso`, `arm_chain`, `leg_chain`, `torso_full`, `longyi_w`).
- **Spine and head:** one height function covers the body, head skin, ears, face overlay and hair, so each layer moves with the skin under it.
  - Where the head skin overlaps the body at the neck (30 vertices within 4 mm), the weights differ by at most 0.048.
- **Arms:**
  - Blends run across the template's own joint loops: 3 elbow loops and 3 wrist loops.
  - The clavicle band covers the shoulder top, front and back.
  - A halo around the arm-hole ring connects the torso to the upper arm.
- **Legs:** hips → thigh → shin → foot → toe by height and position along the foot. The flip-flops use the same leg function.
- **Fingers:** by fraction along each finger ring, with blends across the knuckle loops.
- **Longyi:**
  - The waist and knot are 100% `hips`.
  - Below the crotch, up to 0.8 of the weight moves to the thigh on the same side. Front and back centre split 50/50.
  - The hem rows carry up to 0.3 on the hem bones.
  - No shin weight.
- **Cowlick:** the root, embedded in the hair, is weighted to `head`. The weight runs along the tuft to `hair_tuft.01` and `.02`.
- **Smoothing and limits:**
  - One gentle smoothing pass on the body. It excludes the neck seam and the hands, to keep the joint-loop blends sharp.
  - At most 4 influences, with a 0.01 floor, then normalised.

### Hitched
- **Rebuilt for the 6B longyi**, following the Stage 6 strategy:
  - rows below mid-thigh are lifted in order and gathered into a band just above the knee;
  - the gathered band is tightened by 10% toward the legs;
  - a clearance check pushes any vertex closer than 3 mm to the leg back out.
- **Unchanged:** the longyi vertices themselves, its UVs and its texture. Only the morph target is new.
- **Name:** kept as `Hitched`, because `player.gd` drives the blend shape 0–1 by that name. No alternative was needed.

## Measured results

| Check | Result |
|---|---|
| Mesh data vs 6B | POSITION, NORMAL, TEXCOORD, indices, materials, images and samplers **byte-identical**. The 6B binary chunk is an exact prefix of the 7A one; only JOINTS_0, WEIGHTS_0, skin, inverse binds and the morph were appended. |
| Bind-pose skinning (rest = 6B) | max error 4.0e-8 m |
| Blender rest pose (evaluated with the armature modifier) | max offset 1.2e-7 m |
| Blender `align_roll` matrices vs the GLB | max difference 2.1e-5 |
| Blender's own glTF export vs the hand-written GLB | joints 2.2e-5, inverse binds 2.2e-5, weights 0.0, morph 1.5e-8 m |
| Rigged GLB re-imported into Blender | 1 armature, 62 bones, 9 meshes with an armature modifier, longyi shape keys `Basis`, `Hitched` |
| Weights | max 4 influences per vertex; sum error ≤ 1.2e-7; **0** vertices without weight |
| Left/right weight symmetry (2,759 of 3,237 body vertices have a mirror within 1.5 mm) | max difference 0.061, 99th percentile 0.008 |
| Largest weight change across one edge | 0.60, between the thumb joint loops (by design: each thumb joint is one loop wide). Shoulder top / chest 0.58. All other bones ≤ 0.57. |
| Bones with no vertices | `root` (as in production), `bag.01`, `bag.02`, `tassel.F`, `tassel.B` (no bag mesh, R2) |
| Rest renders vs 6B, Blender Workbench, 12 views | textured and clay max 5/255; wireframe: at most 2 of 640,000 pixels differ by more than 8/255 |
| three.js r170 GLTFLoader | 9 skinned meshes, 62 bones, morph `Hitched`; at most 5 pixels per view differ by more than 8/255 from 6B |
| Hitched | 576 vertices move; hem lifted 154.6 mm to 0.313 m; rows stay in order; minimum leg clearance 9.0 mm at rest and 5.7 mm hitched; 0 vertices needed pushing out |

### Geometry (unchanged from 6B)

| Mesh | Vertices (GPU) | Triangles | Vertex groups | Max influences |
|---|---|---|---|---|
| Student_Body | 4,334 | 6,300 | 50 | 4 |
| Student_Longyi | 2,207 | 3,648 | 7 | 4 |
| Student_FlipFlops | 1,278 | 1,128 | 6 | 2 |
| Student_HeadSkin | 3,555 | 6,726 | 3 | 2 |
| Student_Ear_R / Ear_L | 619 / 633 | 800 / 799 | 1 / 1 | 1 |
| Student_FaceOverlay | 602 | 1,098 | 2 | 2 |
| Student_Hair | 24,863 | 15,000 | 3 | 2 |
| Student_HairTuft | 368 | 400 | 3 | 3 |
| **Total** | **38,459** | **35,899** | | |

### Bones (game frame: Y up; metres)

| Bone | Head height | Length |
|---|---|---|
| hips | 0.509 | 0.135 |
| spine | 0.644 | 0.092 |
| chest | 0.736 | 0.110 |
| neck | 0.844 | 0.084 |
| head | 0.920 | 0.373 (to the skull top) |
| shoulder.L | 0.827 (x 0.029) | 0.112 |
| upper_arm.L | 0.737 (x 0.095) | 0.163 |
| forearm.L | 0.631 | 0.083 |
| hand.L | 0.570 | 0.081 |
| thigh.L | 0.492 | 0.193 |
| shin.L | 0.299 | 0.200 |
| foot.L | 0.101 | 0.152 |
| toe.L | 0.040 | 0.053 |
| hair_tuft.01 / .02 | (on the cowlick) | 0.061 / 0.065 |

62 bones: 28 production and 34 added.

## Interface changes

- **Geometry, UVs, textures, materials:** no changes (byte-identical).
- **Added to the GLB:**
  - `JOINTS_0` and `WEIGHTS_0` on every mesh;
  - one skin with 62 joints and inverse bind matrices;
  - the `Hitched` morph target on `Student_Longyi`.
- **Node structure:** the same as production. The scene root `MyanmarStudent_Armature` has the `root` joint and the meshes as children, and the morph name is in `extras.targetNames`.
- **Bone names:** all 28 production names are kept. 34 are added.
- **Bone axes:** the roll convention is kept, but the axes differ where the new body differs. Neck 24°, shoulder 48° (Y only), arms about 37° (A-pose), feet about 35° (turned out), cowlick. Table: `compatibility_report.md`. This is why the clips must be re-baked (R3).
- **Rest pose:** the 6B A-pose. Production hung the arms close to the body (R1).

## Measured vs assumed

**Measured:** everything in the tables above, the pixel comparisons, the Blender and three.js loads, and the clearance at rest and fully hitched.

**Assumed (not yet tested; that is Stage 7B and 7C):**
- That the designed weights bend cleanly at elbows, knees, shoulders, hips, wrists and fingers. **No pose other than rest and Hitched has been rendered.**
- That the longyi stays clear of the legs during a stride (only the static rest and hitched shapes were measured).
- That Godot imports the GLB the same way three.js and Blender do (bone names, skin, the morph, materials). Not checked; Godot was not run.
- The spring-bone behaviour of the cowlick and hem bones.

## Unresolved risks

1. **R1. Airplane arms.** `ProceduralArmsModifier` lifts the arms 74° from rest. Measured: the production upper arm hangs 11.6° from vertical (so 74° gives about 86°, near horizontal); the 7A upper arm hangs 49.4° from vertical, so the same 74° would reach about 123°. The fix is one constant in production code (a lift of about 36°, or measure the lift from vertical), at integration, not now.
2. **R2. No Shan bag mesh.** The bag and tassel bones exist and carry no weight. Making a bag needs approval.
3. **R3. Clips must be re-baked.** The production clips key the old bone offsets, and the bone axes differ as listed above. Clips can't be reused as they are.
4. **R4. Parasol offset on `hand.R`.** The new hand axis is different; check in 7C.
5. **R5. Face overlay transparency in Godot.** The game replaces the GLB material with `face_uv_swap`; check alpha, sorting and z-fighting in 7C.
6. **R6. Longyi under stride.** Thigh weight is at most 0.8, with no shin weight, so a long stride or a deep crouch may push the knee through the cloth. This is the main thing 7B tests. Fix with weights, the hem bones or a corrective shape, not by changing the design.
7. **R7. Hidden legs show under Hitched.** When the hem lifts, the thighs that were always hidden show the body's low-density skin texture (it was never painted for view). Visible in `hitched.png`. Fixing it needs texture or UV work and approval, which the 7A brief rules out.
8. **R8. Hitched normals.** The morph has position deltas only, no normal deltas. The gathered band may shade slightly wrong at weight 1. Check in 7C under the toon shader.
9. **R9. Collar back.** The back of the collar follows `neck` more than `chest`. Check with head tilts in 7B.
10. **R10. Cowlick axes** differ from production (73° / 108°). The spring chain should still work, but its rest direction is new. Check in 7C.
11. **R11. Short forearms** (0.083 m vs a 0.163 m upper arm). This comes from 6B and is frozen. Elbow poses at 120° may look crowded; that is a 7B observation, not a fix in 7A.
12. **R12. Thumb joints are one loop wide.** The weight steps by 0.6 between loops. Curl may crease; test hand close and grip in 7B.

## Isolation checks (end of stage)

- `sha256sum -c Art/Blockout/stage7a/baseline.sha256`: see the handoff message.
- The earlier stages' `outputs.sha256` files verify.
- `git status` for `Game/`, `Art/Exports/` and `Art/Blender/` matches the session start.
- The Codex repository was not written.
