# Stage 7A: bone compatibility report (written before the rig was built)

**Scope:**
- Every source listed here was inspected read-only.
- Nothing in `Game/`, `Art/Exports/`, `Art/Blender/` or the Codex repository was changed.

**Baseline:**
- `baseline.sha256` records 34 files: the Stage 5, 6 and 6B outputs, the Stage 5 Warm A head file, and the production `student.glb` and face atlas.
- All 34 verified before work started.
- The 6B template was re-fitted in a scratch folder (`stage7a_capture.py`) and checked to be **identical** to `Art/Blockout/stage6b/template.npz` and `rigid.npz` before its ring indices were used.

## Sources inspected

| Source | What depends on the skeleton |
|---|---|
| `Game/scripts/player.gd` | Finds `Skeleton3D` in the instanced `student.glb`. Adds `ProceduralArmsModifier`, a `LookAtModifier3D` on `head`, a `BoneAttachment3D` on `hand.R` (parasol) and a `SpringBoneSimulator3D` (4 chains). Finds `Student_Longyi` and its blend shape `Hitched`, and the `AnimationPlayer` clips by name. |
| `Game/scripts/player/procedural_arms_modifier.gd` | `upper_arm.L/R` and `forearm.L/R`. Lifts the arms **74° from their rest pose** in skeleton space (Y up, +Z forward) and straightens the elbow toward its rest bend. |
| `Game/scripts/player/face_expression_controller.gd` | A mesh named `Student_FaceOverlay`. It replaces the material with the `face_uv_swap` shader and the game's own `face_atlas.svg` (UVs on cell 0). |
| `Art/Scripts/build_character_and_walk.py` (`create_armature`, longyi, clips) | Bone names, positions and **roll conventions**. The `Hitched` shape key. The procedural, rotation-only pose definitions of all clips (`pose()`, `m2_clip_poses()`, walk and idle). |
| `Art/Scripts/export_for_unity.py` | glTF export: all actions pushed to NLA, so they export as named clips. |
| `Game/assets/art/student.glb` (production, read-only) | 28 joints, 10 skinned meshes, the `Hitched` morph target, and 7 clips (below). |
| `Docs/character_schoolboy.md` section 6 | The contract. |

## Production skeleton (measured from `student.glb`)

- **Hierarchy (28 joints):**
  - `root` → `hips` → `spine` → `chest`
    - `chest` → `neck` → `head` → `hair_tuft.01` → `hair_tuft.02`
    - `chest` → `bag.01` → `bag.02` → `tassel.F`, `tassel.B`
    - `chest` → `shoulder.L/R` → `upper_arm` → `forearm` → `hand`
  - `hips` → `thigh.L/R` → `shin` → `foot` → `toe`
- **Armature object:** `MyanmarStudent_Armature`. The meshes are skinned children.
- **Roll conventions** (from `create_armature`):
  - Every bone is built with its roll aligned to −Y in Blender (the character's front), except `root`, `foot.*` and `toe.*`, which align to +Z (up).
  - So for vertical bones the local +Z axis faces forward. That is what `LookAtModifier3D` expects (`forward_axis = +Z` on `head`).
  - The clip poses rely on it: "+X swings a limb or the spine forward, shin −X bends the knee, foot +X lifts the toes, upper-arm +Z moves an arm toward +X".

## Interface table

| Interface | Used by | Requirement | Stage 7A plan |
|---|---|---|---|
| `root, hips, spine, chest, neck, head` | Clips, LookAt | Same names, same roll convention; `head` local +Z forward | **Kept.** Positions refitted to the 6B body, built with the same `align_roll` vectors. |
| `shoulder.L/R, upper_arm.L/R, forearm.L/R, hand.L/R` | Clips, `ProceduralArmsModifier`, parasol | Same names and rolls | **Kept.** Fitted to the 6B shoulder, elbow-band and wrist rings. See risk R1. |
| `hand.R` | Parasol `BoneAttachment3D` | The bone exists. Its orientation sets the attachment frame, and `ParasolUpright` keeps +Y up. | **Kept.** Orientation follows the 6B hand axis (risk R4). |
| `thigh, shin, foot, toe` (.L/.R) | Clips | Same names and rolls (foot and toe roll to +Z) | **Kept.** Fitted to the 6B hip, knee band, ankle rings and the ball of the foot. |
| `bag.01 → bag.02`, `tassel.F`, `tassel.B` | `SpringBoneSimulator3D` (end direction +Y) | The bones exist under `chest` | **Kept, placed on his left hip as the design sheet shows. No mesh is weighted to them: the Stage 6B character has no Shan bag** (risk R2). |
| `hair_tuft.01 → hair_tuft.02` | Spring chain (cowlick) | The bones exist under `head` | **Kept.** Fitted along the 6B cowlick (`Student_HairTuft`), which is weighted to them. |
| `Student_FaceOverlay` | Face controller | Mesh name, cell-0 UVs, skinned to `head` | **Kept unchanged.** 100% `head`. |
| `Student_Longyi` + morph `Hitched` | `player.gd` (0–1 while sprinting) | Mesh name and morph name | **Kept.** `Hitched` is rebuilt for the 6B tube, following the Stage 6 strategy (hem up to just above the knee, gathered at the knee band, tightened toward the legs). The vertices themselves are unchanged. |
| Clips `Student_Idle`, `Student_WalkCycle`, `Student_JumpStart`, `Student_JumpAir-loop`, `Student_Land`, `Student_HitchStart`, `Student_Glide-loop` | `player.gd` | Clip names | **Not in 7A** (animation). See risk R3: they must be re-baked. |
| Capsule (height 1.28, radius 0.24, centre 0.64) | `player.gd` | Fits the character | The 6B character is 1.36 m including the hair (the old one was 1.30). The body fits; the hair top is 8 cm above the capsule, which is only for physics. Noted, no change. |
| Materials | `toon_materials.gd` | PBR in, toon out | Unchanged from 6B. |

## Additions (non-breaking)

- **Fingers, 15 per hand** (30 bones):
  - `thumb.01–03.L/R`, `f_index.01–03.L/R`, `f_middle.01–03.L/R`, `f_ring.01–03.L/R`, `f_pinky.01–03.L/R`.
  - Placed on the designed finger rings: `.01` starts at the knuckle root, `.02` at 47% and `.03` at 71% of the finger length, where the template keeps its joint loops. (The plan before the build also listed a 20% point; it is not a joint. Corrected after the build.)
  - Children of `hand`, so the parasol grip and open/close poses can be authored.
  - Existing clips don't key them, so they stay at rest.
- **Longyi hem, 4 bones:** `longyi.F`, `longyi.B`, `longyi.L`, `longyi.R` under `hips`.
  - From the Stage 6 strategy: the lower tube blends partly onto them, so a script or spring can open the hem around a striding leg.
  - At rest they change nothing.
- **Total: 62 bones** (28 kept + 34 added). All deform bones; no control or IK bones are exported.

## Risks found during inspection

- **R1. Airplane arms.**
  - `ProceduralArmsModifier` lifts each arm 74° *from rest*. The old rest arms hung about 12° from the body; the 6B bind pose is an A-pose (estimated about 40° before the build; **measured 49.4° from vertical** after it, against 11.6° in production).
  - Unchanged, the airplane pose would raise the arms well above horizontal.
  - **Fix at integration (one constant, production code, not changed now):** measure the lift from the vertical, or set the lift to about 36° for this rest pose (corrected from 46° after measuring).
- **R2. Shan bag.**
  - The bag bones exist and the spring chain will run, but there is no bag mesh. The 6B character has none: the bag was a separate asset in the plan, and design-sheet item 8 left the "left arm overlaps the bag" question open.
  - Creating the bag needs approval. It is not cosmetic refinement of 6B.
- **R3. Clips must be re-baked.**
  - The production clips key translation, rotation and scale on every bone, so they carry the old bone lengths and offsets.
  - Played on the new skeleton they would pull the joints back to the old proportions.
  - Their sources are rotation-only and procedural, and the new rig keeps the roll conventions, so they can be regenerated on it in the animation stage. 7A checks the conventions numerically (`stats.json` → `roll_convention`).
- **R4. Parasol offset.**
  - The parasol transform was tuned for the old hand bone.
  - The new `hand.R` follows the 6B hand axis, so the parasol grip needs a check in Stage 7C.
- **R5. Face overlay material.**
  - In-game the face uses the `face_uv_swap` shader and the game's atlas, not the GLB's material.
  - The 6B alpha-blend fix lives in the GLB, so the shader's transparency must be checked in Stage 7C, as the 7A brief says.

## Measured after the build (added at the 7A review)

Measured in `stats_rig.json` → `roll_convention_vs_production`: the angle between each new bone's local axes and the same bone in production `student.glb`.

| Bones | Y axis (along the bone) | Z axis (roll) | Why |
|---|---|---|---|
| `root`, `hips`, `head`, `bag.*`, `tassel.*` | 0–1.1° | 0–1.1° | Same layout. |
| `spine` / `chest` | 4.4° / 11.7° | 4.4° / 11.7° | They follow the 6B back curve. |
| `neck` | 24.3° | 24.3° | The 6B neck leans forward. |
| `shoulder.L/R` | **48.1°** | 0.0° | The bone now runs from the neck base to the shoulder joint, so the clavicle weight reaches the shoulder top. |
| `upper_arm`, `forearm`, `hand` | 37–38° | 5–9° | 6B is an A-pose (production arms hung near the body). |
| `thigh`, `shin` | 4–6° | 2–5° | |
| `foot`, `toe` | 34–35° | 3–16° | 6B feet turn outward. |
| `hair_tuft.01` / `.02` | 72.8° / 107.7° | 18.7° / 75.3° | They follow the 6B cowlick shape. |

**Result:**
- The roll **convention** is kept: every bone uses the production `align_roll` vector.
- Every Z axis is within about 16° of production, except the cowlick.
- The Y differences come from the new body's proportions and rest pose, not from a changed convention.
- What this means for the clips: rotation-only sources keep their meaning (+X swings forward, and so on), but each clip has to be re-baked on this skeleton (R3). Bones whose Y changed a lot (`neck`, `shoulder`, the arms and feet) need a visual check in 7B/animation.
- Finger joints (the plan above had 20/47/71%): `.01` at the knuckle root, `.02` at 47%, `.03` at 71%.
