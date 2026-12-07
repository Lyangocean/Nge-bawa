# Schoolboy protagonist: design reference, decisions and plan

Status (2026-12-06): **design approved on paper. AI-first pipeline (option B) approved. Waiting for the team's high-resolution reference images before the image-to-3D feasibility test.** No 3D model is approved yet.

## 1. Reference hierarchy

1. **Primary (provisional):** `Docs/StyleKit/reference_art/myanmar_schoolboy_design_sheet.webp`, supplied by the team. It defines the hairstyle, face, clothing, longyi, Shan bag, footwear and silhouette.
2. **Secondary (overall style only):** `Docs/StyleKit/reference_art/character_design_and_animation.jpg`, the kit hero.
3. **Cultural facts:** `GDD/storyboard_game_blueprint.md` section 5.
4. **Generation inputs (coming):** dedicated high-resolution views from the team. Never upscale the sheet's small turnaround figures as a substitute.

Use the turnaround row for proportions, not the large hero illustration, which is a leaner perspective drawing (see section 4).

**Side view (corrected 2026-12-06):** the side view is **not** mirrored. A figure facing screen-left shows its *left* side, so the bag on the near hip and the pocket on the near chest match the front, back and both three-quarter views (bag on his left hip, strap from his right shoulder, pocket on his left chest). An earlier version of this file wrongly said it was mirrored.

## 2. Approved decisions (2026-12-06)

**Workflow**
- The team is AI-first. AI does modelling, animation, code and technical work. The team does creative direction, reference selection, decisions, testing and visual approval. Manual modelling is not the default; any manual step must be named, justified and sized.
- **Pipeline: option B** (section 8). Free image-to-3D generates the form, then Blender scripts clean, fit, UV, colour and rig it.
- **Budget $0.** No subscriptions, credits or cloud GPU time without explicit approval.
- **Generators:**
  - TRELLIS.2 first.
  - Meshy free tier as a comparison (terms in section 9).
  - Hunyuan3D is an experimental benchmark only until its licence (EU, UK and South Korea excluded) is resolved.
- Uploading the dedicated character reference images to those free services is approved **for feasibility testing only**.
- The feasibility test starts with **one candidate per available generator**. More only when justified.
- No retopology, rigging or animation until the team approves the generated look.
- No more full scripted character rebuilds from primitives. The SDF and surface-nets method in `Art/Scripts/character_blockout_phase1.py` is retired for character art.
- Generated SVG only for technical guides, never as the artistic reference.
- Cloth simulation is experimental: approve its output only after topology, silhouette and deformation checks.

**Design**

| Topic | Decision |
|---|---|
| Proportions | **3.2 heads**, measured chin to top of skull with hair excluded. The 1:3.5 in `StyleKit/02` is overridden. |
| Modelling guide | The turnaround views. |
| Hair | Near-black with subtle warm-brown highlights, not pure black. Cowlick small and naturally curved. |
| Shan bag | 4 tassels, wide woven strap, soft rectangular fabric construction. Multicolour weave. |
| Shirt | Tucked into the longyi. |
| Thanaka | Painted texture with soft edges, in the skin texture, not geometry and not repeated in every face cell. |
| Hands | Slightly oversized, with simplified, recognisable fingers. |
| Flip-flops | Navy, per the sheet. This replaces the earlier "yellow flip-flops" in `GDD/kit_direction_proposal.md`. |
| Sprint | Normal sprinting uses energetic pumping arms. Airplane arms stay as a separate playful movement. |
| Capsule | Keep the existing player capsule at first (height 1.28 m, radius 0.24, `player.gd:96`), but verify visual alignment and collision at integration. |
| Face atlas | 4×4 approved. Keep existing expression mappings or document the migration (section 7). |
| Blockout | The phase 1 variants (`Art/Blockout/phase1/`, A/B/C) are kept for comparison only. |

## 3. Measurement convention

Heads = height (soles to top of skull) ÷ head (chin to top of skull), hair excluded. Hair volume adds about 0.1–0.3 head on top and is measured separately.

The phase 1 report measured to the top of the hair mass, so its numbers aren't comparable: Variant B was 2.59 by that rule.

## 4. Measured landmarks (front turnaround view)

These were read from a 3× crop, so each value is ±1–2% of height. Heights are fractions of the soles → hair-top distance.

| Landmark | Sheet front view | Variant B |
|---|---|---|
| Top of hair mass | 1.00 | 1.00 |
| Eyes | 0.78 | ~0.80 |
| Chin | 0.66 | 0.63 |
| Shoulder (sleeve top) | ~0.57 | ~0.58 |
| Longyi top | 0.42 | 0.43 |
| Knot centre | 0.39 | 0.45 (floating on shirt) |
| Fingertips (arms down) | 0.28 | n/a (A-pose) |
| Longyi hem | 0.09 | 0.09 |

| Heads | Hair-top rule | Skull rule (skull top estimated) |
|---|---|---|
| Turnaround | 2.9 | ~3.1–3.2 ✔ |
| Hero illustration | ~3.5 | ~3.8 |

## 5. Sheet issues and how they were resolved

| # | Issue | Resolution |
|---|---|---|
| 1 | The turnaround (~3.1–3.2 heads) and the hero illustration (~3.8) disagree. The guide labels its 4th circle "3.2". | Turnaround, skull rule (approved). |
| 2 | Side view thought to be mirrored. | **Not mirrored.** Verified against the other views (section 1). |
| 3 | 3–5 tassels across views. | 4 (approved). |
| 4 | Cowlick tall in the hero, small elsewhere. | Small, naturally curved (approved). |
| 5 | Expression set lacks Blink, Scared, Starry, Bliss. | 4×4 atlas (approved, section 7). |
| 6 | Run pose pumps arms; the game sprint used airplane arms. | Pumping arms for sprint; airplane arms kept as a separate move (approved). |
| 7 | Hands normal-sized in the sheet. | Slightly oversized, simplified fingers (approved). |
| 8 | The left arm overlaps the bag in most views. | Open. Handle at the animation stage (bag hangs slightly forward or the arm swing narrows). |
| 9 | Thanaka drawn on every expression. | Skin texture (approved). |
| 10 | Hair medium brown. | Near-black with warm highlights (approved). |

## 6. Godot compatibility contract (must survive the remodel)

- **Bones:** `root, hips, spine, chest, neck, head` plus limbs (as in `create_armature`, `build_character_and_walk.py:236`).
- **Attachments:** `hand.R` for the parasol (`player.gd:478`). `head` for `LookAtModifier3D`.
- **Spring chains** (`player.gd:442`): `bag.01→bag.02`, `tassel.F`, `tassel.B`, `hair_tuft.01→02`. The 4 tassels hang on 2 bones, so each bone drives a pair.
- **Face overlay:** a mesh named `Student_FaceOverlay`, skinned to `head`, with UVs covering atlas cell 0.
- **Longyi:** the longyi mesh carries the `Hitched` shape key (`player.gd:138`).
- **Pipeline:** `export_for_unity.py` → glTF → `toon_materials.gd`. `Tools/build_assets.ps1 -SkipBlender` must still pass.
- **Validation:** validate in both Storybook 3D and Pixel Sunlight at integration.

## 7. Face atlas migration (3×3 → 4×4), proposed mapping

`face_uv_swap.gdshader` already has `columns`/`rows` uniforms. Keep the current `Face` enum values 0–8 (`face_expression_controller.gd:10`) so existing code and `--face 0-8` keep working, and append the new faces:

| Cell | Face | Source |
|---|---|---|
| 0 | HAPPY (base face) | sheet "Happy" |
| 1 | CAT_SMILE | existing |
| 2 | BLINK | derived from "Neutral" |
| 3 | LAUGH | sheet "Laughing" |
| 4 | GASP | sheet "Surprised" |
| 5 | WINK | existing |
| 6 | SNEAKY | sheet "Mischievous" |
| 7 | STARRY | existing |
| 8 | BLISS | existing |
| 9 | NEUTRAL | sheet |
| 10 | EXCITED | sheet |
| 11 | THINKING | sheet |
| 12 | SAD | sheet |
| 13 | ANGRY | sheet |
| 14 | SCARED | new |
| 15 | spare | |

The code change (enum entries, `columns = 4`, `rows = 4`) happens at integration, not now.

## 8. Approved pipeline (option B), in order

| Stage | Work | Who |
|---|---|---|
| 1 | **Inputs:** dedicated high-resolution views (section 10). Local background removal only, no upscaling. | Team makes images; AI prepares |
| 2 | **Feasibility test:** one candidate per generator, rendered front, side, back and three-quarter next to the sheet, then evaluated (section 11). **Gate: team approves a look.** | AI; team approves |
| 3 | **Clean and correct:** scale to the capsule, split parts by colour, remove fused pieces, correct proportions to 3.2 heads and the landmarks. | AI |
| 4 | **Retopology:** a designed-topology template wrapped onto bending parts (body, limbs, longyi). Free quad remesh or decimation for rigid parts (hair, bag, knot, flip-flops). Generate `Student_FaceOverlay`. About 6k triangles as an initial target, not a limit. | AI |
| 5 | **UVs and colour:** flat toon colours per part, tileable longyi check and bag weave, thanaka patch, hair highlights. | AI |
| 6 | **Face atlas 4×4:** extracted from the sheet's 9 expressions plus derived cells. | AI; maybe 1–3 h team cleanup in Krita |
| 7 | **Rig:** our skeleton fitted to landmarks, automatic weights plus scripted corrections, spring chains, `Hitched` shape key, test-pose sheet. | AI; maybe 0–2 h weight touch-up |
| 8 | **Animation:** existing clips keep working (same bone names). New pose-to-pose clips one at a time (idle, walk, run, jump; airplane arms separate), each with a frame sheet. | AI; team approves |
| 9 | **Godot:** existing export, tests, Storybook and Pixel Sunlight screenshots, capsule check. | AI; team approves |

## 9. Generator access and terms (checked 2026-12-06)

| Generator | Access from this setup | Terms summary |
|---|---|---|
| **TRELLIS.2** (`microsoft/TRELLIS.2` Space) | **Verified:** the Space's public API answers from Python (`gradio_client`); endpoint `/generate_glb` takes one image and returns a GLB. No generation run yet. | **Model:** MIT. **Space notice:** uploads are cached temporarily and deleted when the session ends; Microsoft says it does not keep user data. **No third-party upload:** images *without* a transparent background are sent to a third-party Space (BRIA RMBG-2.0) for background removal, so we upload transparent PNGs, which it uses directly. **Resize:** inputs are resized to at most 1024 px. **Outputs:** no explicit rights statement for the GLB. **Quota:** ZeroGPU gives 2 GPU-minutes a day anonymously and 5 with a free Hugging Face account, so expect about one or two generations a day. |
| **Hunyuan3D-2mv** (`tencent/Hunyuan3D-2mv` Space) | **Verified:** the API answers; `/shape_generation` takes front, back, left and right images. No generation run yet. | Experimental benchmark only (territory licence). Uses the same ZeroGPU quota. |
| **Meshy** (free web app) | **Not automatable here.** The free plan has no API, the built-in browser can't upload files, and no Chrome extension is connected. A team member uploads and downloads by hand. | Under the free plan, Meshy **owns** outputs and licenses them to you as CC BY 4.0 (commercial use with credit). There are no privacy controls on the free plan. Meshy may use inputs and outputs to train models unless you opt out by emailing support@meshy.ai. Downloads are limited to 10 a month, **untextured Meshy 6 Lite only**. Multi-view is not included. Acceptable as a shape-only comparison if the team accepts these terms; not suitable for final assets on the free plan. |

## 10. Reference images the team will supply

**Status 2026-12-07:**
- The team supplied `Art/Reference/schoolboy_gen/reference_sheet_v2.webp`, a 1536×1024 sheet that already has a transparent background.
- The views are extracted at original pixels (no upscaling) in `Art/Reference/schoolboy_gen/from_sheet/`.
- Body views are about 490 px tall, with clean edges and views consistent with each other.
- Enough for Hunyuan3D-2mv (512 px canvas) and for TRELLIS.2's 512 stage.
- TRELLIS.2's 1024 stage would get a ~2× internally upscaled input, so a standalone high-resolution `front.png` is requested first.
- Meshy is skipped for now.

**Feasibility test log**
- **Hunyuan3D-2mv benchmark (2026-12-07):** one candidate, shape only. Evaluation in `Art/Blockout/feasibility/hunyuan2mv/evaluation.md`.
- **TRELLIS.2:** `front.png` received 2026-12-07: 1024×1536 PNG, transparent background, figure 782×1484 px.
  - **Blocked at $0.** The official `microsoft/TRELLIS.2` Space asks ZeroGPU for 360 s per job. That is over the free per-task limit; its error says only Hugging Face PRO (paid) allows it. Nothing was uploaded.
  - Free alternative: the community mirror `cpuai/TRELLIS-2` (MIT, an earlier copy of Microsoft's demo split into two 120 s steps). It's run by an unknown individual. **Approved 2026-12-07** for a limited test: anonymous first, only `front.png` uploaded, $0.
  - **Anonymous attempt (2026-12-07): blocked by quota before any GPU work.** `front.png` was uploaded and preprocessed, then image_to_3d asked for 180 s (120 s × ZeroGPU size factor) against 166 s of anonymous quota left: *"Authenticate with a Hugging Face token for more quota."* Each of the two steps asks for 180 s, so anonymous use can never finish a job. A free Hugging Face account (5 min/day) is needed. Not retried.
  - **Run with the team's free Hugging Face account (2026-12-07): succeeded first try**, 85.7 s, $0. Textured GLB (298k faces, 2048 px texture). Evaluation in `Art/Blockout/feasibility/trellis2/evaluation.md`; three-way sheet in `Art/Blockout/feasibility/compare_3way.png`. Both original GLBs are read-only with checksums in `Art/Blockout/feasibility/originals.sha256`.
- **TRELLIS.2 approved as the foundation (2026-12-07), not as the final character.** Stage 3 initial pass done on an isolated copy: `Art/Blockout/stage3/report.md` (proportions 3.34 → 3.27 heads, longyi corrected, debris removed, matte recolour, part-label study). Open problems: face surface dents after relief removal (two techniques tried, now deferred to the retopology wrap), hair back still slab-like.
- **Stage 3 partly approved (2026-12-07):** proportions, arms, longyi, shirt and longyi colours, matte materials and the non-destructive workflow are approved. The face geometry, face texture and back hair are not.
- **Stage 4A head proof of concept (2026-12-07):** `Art/Blockout/stage4a/report.md`. A closed 2,400-quad template is wrapped onto the head over a low-pass face. It keeps the TRELLIS nose and ears, adds a cell-0 smile overlay cut from `front.png`, reshapes the back hair with lattice attempt 2 of 2, and paints the scalp into the skin texture. **Approved as a proof of concept (2026-12-07)**, not as final production. Recorded for the final head refinement: the neck is slightly thin and the chin could be softer.
- **Stage 4B hair by clump template (2026-12-07): partial.** `Art/Blockout/stage4b/report.md`.
  - Hair: 3,020 triangles (was 117k). The back is round and layered with no nape bar or scalp gaps, and both brows are visible.
  - The front and top read as flat paddles after 2 attempts, so I stopped per the two-attempt rule.
  - Proposed: wrap a template onto the whole hair mass first, then add clump relief. Awaiting a decision.
  - **Reviewed 2026-12-07:** technically successful but artistically rejected. Do not replace 4A with it.
- **Stage 4C volume-first hair (2026-12-07): stopped, does not reach 4A quality.** `Art/Blockout/stage4c/report.md`.
  - The 4A front hair was simplified (solidify, voxel remesh, quadric decimation, 4A colour baked on) instead of rebuilt. The back was built as a volume-first mass with lobes, in 2 attempts. The cowlick stays separate. Total: 5,506 triangles.
  - The head is byte-identical to 4A. The close-up faceting is in the approved 4A head (coarse jaw and neck rows; no normals exported on the ears, body or overlay). Logged for the head refinement stage.
  - Failures:
    - The back reads as a helmet and stands above the front in side view.
    - The simplified locks lose 4A's crisp sheet edges.
  - Recommended: keep the 4A hair surface. Cull its hidden inner sheets, decimate with UVs kept, and reshape the back by deformation. Fallback: manual retopology of the 4A hair, about 3–5 hours. Awaiting a decision.
  - **Reviewed 2026-12-07:** visually acceptable at gameplay scale and better than 4B. **Kept as the fallback gameplay hair.**
- **Stage 4D surface-preserving hair (2026-12-07): the final hair experiment for the prototype.** `Art/Blockout/stage4d/report.md`.
  - The 4A hair is reshaped at the back by a smooth radial displacement: a rounder occiput, and the hair moved out to cover the head-skin ridge that was the "nape bar". The head is not touched.
  - Hidden sheets are removed by visibility from 600 directions (38% of faces; 86 see-through rays in 65.7M).
  - Decimated with UVs kept: Blender collapse. pymeshlab's texture-aware filter, attempt 1, shattered. The original 4A texture is reused byte for byte.
  - Candidates: 6k (fails close up), 10k (slightly angular lock tips), **15k chosen (15,400 tris incl. cowlick, close to 4A)**. The head is byte-identical to 4A.
  - **Approved 2026-12-07:**
    - 4D 15k is the official prototype hair.
    - 4D 10k is kept as a possible distance LOD.
    - 4C stays the emergency fallback.
    - 6k is rejected for current use.
    - 4A stays the original artistic master.
    - **Hair development is closed** unless Godot performance measurements or animation tests show a necessary technical fix.
- **Stage 5 final head refinement (2026-12-07):** `Art/Blockout/stage5/report.md`.
  - Only the jaw-to-neck band of the 4A skin is remeshed and smoothed; 4,161 of 4,800 approved triangles are kept exactly.
  - The chin is 2.8 mm softer and the neck 15% fuller.
  - Smooth normals are now exported on the ears, body and face overlay, which had none.
  - The overlay keeps its UVs and indices, with at least 0.5 mm clearance.
  - The hair is byte-identical to 4D 15k.
  - Total: 169,975 triangles (+1.1%).
  - The skin colour is not changed: three warmth options are shown for the team to choose.
  - Remaining: hair lock tips poke through the tops of the ears (also in 4A and 4D), and a faint neck seam where the head meets the body mesh.
  - **Visually approved (2026-12-07).**
    - **Warm A (244,172,122) is the provisional skin colour.** The original colour is kept as an alternative. Final colour approval waits for Godot lighting tests.
    - The character identity, face, proportions, hairstyle and expression system are locked.
- **Stage 6 body and clothing retopology (2026-12-07):** `Art/Blockout/stage6/report.md`.
  - A designed quad template is wrapped onto the generated body:
    - `Student_Body`: one manifold piece, arms, designed hands and feet, legs under the longyi.
    - `Student_Longyi`: a 48-column tube with a hem and waistband turn-in.
    - Rigid collar (cut), knot (wrapped shell) and designed flip-flops.
  - **10,975 triangles** for body and clothing (was 145,152); 35,798 for the whole character. 8,593 GPU vertices.
  - One material with a shared 2048 atlas, baked from the generated texture. Skin is filled with Warm A so it matches the head. An original-colour file is kept.
  - The neck seam is resolved: the head's normals and colour continue onto the body.
  - Ear flare tested and not applied: it doesn't hide the lock tip.
  - Head, overlay, ears and hair are byte-identical.
  - Open items: the longyi front panel edge and waistband rolls are softened, toes are simplified, and the cuff is softer.
  - Awaiting visual approval. Rigging has not started.
- **Stage 6 scripts:** `Art/Scripts/stage6_body.py fit|bake|checks|ears`, `stage6_bake.py` (Blender UVs and bake), `stage6_render.py` (close-ups with a quad wireframe option) and `stage6_compare.py`. Run all with `bash Tools/stage6_body.sh all`.
- **Stage 6B final corrections (2026-12-07):** `Art/Blockout/stage6b/report.md`. Stage 6 was provisionally approved; this was one isolated correction pass.
  - **Fixed:**
    - The dotted smile: the face overlay was `MASK` with mipmaps. It is now `BLEND`, with colour bled under transparent texels. Atlas compatibility is kept.
    - The waistband artifacts: the cloth is continued under the hem, and the dark-lilac sentinel blends are removed.
    - The skin under the collar and at the shoulders: a neck colour rule from the collar geometry.
    - The knot hole: a cube-sphere shell.
    - UV margin doubled: mip-5 bleed 1.71% → 0.44%.
  - **Collar replaced** by a designed quad strip shaped from the generated collar (1,152 triangles, one UV island). The decimated cut and a remesh had both failed: the remesh was non-orientable.
  - **Clothing:** longyi front-flap edge and two waistband rolls restored on the same topology (rolls softer than generated); one extra cuff ring per arm.
  - **Minor:** palm −9.6%; toe lines painted on the texture; the sideburn trim is a separate GLB (`student_stage6b_sideburn_trim.glb`).
  - **11,076 triangles** and **7,819 GPU vertices** for body and clothing (Stage 6: 10,975 and 8,593). Head and hair are byte-identical.
  - **Godot note:** the face shader needs alpha blend or alpha-to-coverage at integration; a cutoff with mipmaps brings the dots back.
  - Static refinement stops here. **Stage 7 (skeleton fitting, weights, deformation) awaits approval.**
  - Scripts: `Art/Scripts/stage6b_body.py fit|bake|post|checks`, `stage6b_uvcheck.py`, `stage6b_compare.py`, `stage6b_viewer_sheets.py`. Run all with `bash Tools/stage6b_body.sh all`.
- **Stage 7A skeleton, weights and Hitched (2026-12-07): waiting for review.** `Art/Blockout/stage7a/report.md`, compatibility report `compatibility_report.md`, 7B plan `stage7b_test_plan.md` (not run).
  - 62 deform bones: the 28 production bones (names, parents and roll convention kept), 30 finger bones and 4 longyi hem bones.
  - Weights are designed functions of the template's rings and heights, not automatic. At most 4 influences, normalised, none empty.
  - `Hitched` rebuilt for the 6B longyi: the hem rises 155 mm to just above the knee, with at least 5.7 mm leg clearance.
  - The 6B mesh, UVs and textures are byte-identical; the rest pose matches 6B to 4e-8 m.
  - Main risks: arm lift for the airplane pose (the rest arm is now 49° from vertical, was 12°), clips must be re-baked, no bag mesh, longyi under stride (tested in 7B).
  - Scripts: `Art/Scripts/stage7a_capture.py`, `stage7a_rig.py`, `stage7a_build_blend.py`, `stage7a_checks.py`, `stage7a_render.py`, `stage7a_sheets.py`. Run all with `bash Tools/stage7a_rig.sh <scratch> all`.
- **Stage 7B deformation tests (2026-12-07): stopped after the low-stress tier, waiting for review.** `Art/Blockout/stage7b/report.md`. Test-only; nothing corrected.
  - Pass: rest (exact), head turns and tilts, elbows and knees at 60° (cross-section 0.98–1.02), hand open and grip, waist and knot.
  - **Blocker F1:** the legs pass through the longyi in every walk pose, visible at 172 px at Hitched 0 and 1. The longyi survives about +10° thigh forward and 0° back.
  - **Major F2:** relaxed hands (under about 27° from vertical) sink into the wide longyi.
  - Proposed corrections (weights, driven hem bones, then corrective shapes) need approval.
  - Scripts: `Art/Scripts/stage7b_poses.py`, `stage7b_pose_test.py`, `stage7b_measure.py`, `stage7b_sheets.py`; runner `bash Tools/stage7b_pose_test.sh`.
- **Stage 7B-F1 repair attempt 1, longyi weights only (2026-12-07): FAIL, stopped for review.** `Art/Blockout/stage7b_f1/report.md`. The working rig is still 7A; the failed candidate is kept for diagnosis only.
  - Hitched 0 is mostly fixed: 3 of 32 test configurations over 2 mm (was 30), with a 6.5/16.7 mm residual in L08.
  - Hitched 1 is worse: 15 configurations over 2 mm, up to 39.5 mm.
  - Hem stretch reaches ×1.4–2.9 against the ×1.25 target.
  - New defect: a hem-rim strand between the legs, visible from behind.
  - Root causes: Hitched 0 and 1 need opposite weights for the same rows, and stride shear defeats static weights.
  - Next step proposed, not approved: attempt 2, driving the existing undriven hem bones.
  - Scripts: `Art/Scripts/stage7b_f1_weights.py`, `stage7b_f1_apply.py`, `stage7b_f1_sheets.py`.
- **Scripts (isolated from production):**
  - `Art/Scripts/stage3_cleanup.py` (stage 3 pass, re-runs from the original) and `stage3_compare.py` (before/after sheets).
  - `Art/Scripts/stage4a_head.py` (head proof of concept, reads the stage 3 cache) and `stage4a_compare.py` (head and gameplay-scale sheets).
  - `Art/Scripts/stage4b_hair.py` (clump hair, reads the 4A head) and `stage4b_compare.py`.
  - `Art/Scripts/stage4c_hair.py`, `stage4c_remesh.py`, `stage4c_bake.py`, `stage4c_simplify.py` (evaluation only), `glb_tools.py` (byte-exact GLB merge) and `stage4c_compare.py`. Run all with `bash Tools/stage4c_hair.sh all`.
  - `Art/Scripts/stage4d_hair.py`, `stage4d_decimate_blender.py`, `stage4d_holes_render.py` and `stage4d_compare.py`. Run all with `bash Tools/stage4d_hair.sh all 15k`.
  - `Art/Scripts/stage5_head.py build|warmth` (head refinement, checks, warmth previews), `stage5_closeup_render.py` (close-ups with the exported normals) and `stage5_compare.py` (sheets).
  - `Art/Scripts/feasibility_generate.py` calls the free Spaces.
  - `feasibility_render.py` makes the four fixed views (`clay` or `textured` mode).
  - `feasibility_compare.py` builds the reference-over-render sheet; `feasibility_compare3.py` builds the reference / Hunyuan / TRELLIS sheet.

Put standalone images in `Art/Reference/schoolboy_gen/`, using these file names.

**Needed for generation**

| File | Content |
|---|---|
| `front.png` | Full body, facing the camera, **A-pose**: arms about 30–45° away from the body, open hands with fingers slightly apart, feet slightly apart under the hem. Calm closed-mouth smile. **No bag.** This is the TRELLIS.2 input, so it matters most. |
| `back.png` | Same pose and scale, from behind. |
| `left.png` | Same pose, his left side, facing screen-left. |
| `right.png` | Same pose, his right side, facing screen-right. |
| `bag_front.png`, `bag_side.png` | The Shan bag alone: 4 tassels, wide woven strap hanging naturally. |

**Needed for review and the face atlas**

| File | Content |
|---|---|
| `head_front.png`, `head_side.png` | Head close-ups: hair clumps, cowlick, eyes, brows, thanaka. |
| `with_bag_front.png` | The finished look with the bag, for comparison only. |

**Format for every image**
- PNG, 1024–2048 px on the long side.
- **Transparent background** preferred. Otherwise flat plain white or light grey.
- No ground shadow, text, guide lines or other figures.
- The whole figure in frame with a small margin.
- Straight-on, near-orthographic camera at chest height (no wide-angle perspective).
- Soft, even light with minimal cast shadows, because generators bake shadows into the texture.

**Consistency across all views**
- the same character: hair clumps, knot position, check-pattern scale, proportions (3.2 heads)
- near-black hair with warm highlights
- white shirt tucked in
- green check longyi with the knot slightly to his right
- navy flip-flops
- soft thanaka patches

## 11. Acceptance criteria (adjusted and approved 2026-12-06)

Numbers are diagnostics and initial targets. Silhouette, deformation quality and artistic appeal come first, and human approval is the final gate. Don't sacrifice visual quality to satisfy a number.

1. **Proportion:** 3.1–3.3 heads (skull rule). Landmarks within about ±0.03 of height.
2. **Silhouette:** overlap (IoU) with masks traced from the turnaround. About 0.85 front and back, 0.80 side and three-quarter. A diagnostic, not a pass/fail.
3. **Budget:** about 6,000 triangles and about 4 materials as an initial optimisation target, not an absolute limit.
4. **Hygiene:** manifold parts, consistent normals, applied transforms, no visible intersections in the five sheet views.
5. **UVs:** clean longyi checks. Natural distortion around folds is allowed. No seam across the face. Head texel density about 2× body.
6. **Deformation:** test-pose sheet (arms up/forward, elbow 120°, knee 90°, walk and run extremes, land crouch, `Hitched` 1.0). No collapsing elbows or knees, no legs through the longyi, no arm through the bag in idle or walk.
7. **Compatibility:** `build_assets.ps1 -SkipBlender` passes. The face overlay, spring chains and `Hitched` are found with no warnings. The capsule fits.
8. **Readability:** reads at 160 px tall, and in both Storybook 3D and Pixel Sunlight.
9. **Appeal:** a side-by-side sheet (render vs. reference) per view, signed off by both team members.

**Feasibility-test evaluation (stage 2), per candidate:**
- visual fidelity to the sheet
- silhouette
- facial appeal
- hair quality
- clothing authenticity (shirt tuck, longyi knot and folds, Shan bag, flip-flops)
- mesh defects (fused parts, holes, noise)
- potential game readiness

Never select on polygon count or technical convenience.

## 12. Lessons learned

- Designing without a character-specific reference produced invented hair, longyi and bag designs. **Get the reference first.**
- SDF + surface nets gave soft heads and bodies but failed twice on hair and cloth. Two failures with one technique means changing technique, not a third tweak.
- 14-minute scripted builds are too slow for look development.
- Fix the measurement convention before quoting head counts.
- **Check left/right conventions with geometry before calling a view mirrored.** A figure facing screen-left shows its left side.
- Grey-clay renders hide colour problems. Lighting must never hide weak geometry.
- Read each service's terms before uploading, and confirm what the tools can actually reach before promising it.
- Stylised hair's appeal lives in thin, crisp, layered lock edges. Any route that turns them into closed volumes (clump templates, voxel remesh) loses it, whatever the triangle budget. Keep the good surface and reduce or deform it; don't rebuild it.
