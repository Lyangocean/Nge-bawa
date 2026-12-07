# Stage 7B-F1 repair attempt 1: longyi skin weights. Result: FAIL

Brief: `C:/dev/Nge-bawa-codex/Docs/Coordination/CLAUDE-STAGE-7B-F1-APPROVED.md` (read-only). I made one attempt and stopped. I did not run attempt 2, Stage 7C, high-stress tests, Godot or production.

## Verdict

Attempt 1 removes almost all of the Hitched 0 leg-through-cloth penetration:
- 30 of 32 H0 configurations went over 2 mm before; 3 do after.
- The total area over 2 mm fell from 7,001 cm² to 104 cm².
- The front and three-quarter holes are gone at gameplay scale.

It still **fails** four of the six acceptance requirements:

1. **Penetration is not zero.**
   - Hitched 0: a residual of 6.5 mm legs-through and 16.7 mm cloth-inside (50.8 cm²) in L08/W4, and 3.8 mm in S_fwd35.
   - Hitched 1 now has **15 configurations over 2 mm**, up to 39.5 mm (L09, 201 cm²). Several are worse than 7A in depth (7A H1 max was 24.0 mm).
2. **Hem stretch target missed.**
   - L06–L09 hem rows reach ×1.43 to ×2.88. Only L07 H0 (×1.17) meets ×1.25.
   - Maximum longyi edge stretch is ×4.61, up from ×2.51 in 7A.
3. **New hem defect.** A thin dark-green strand of hem rim stretches between the legs at the back in every L06–L09 pose, in both Hitched states. It is visible at gameplay scale from behind, where a third-person camera sits.
4. **Low-stress regression in one measurement.**
   - L03 longyi maximum edge stretch went from ×1.12 to ×1.30 (H0) and from ×1.21 to ×1.85 (H1).
   - It is not visible, and L03 penetration improved from 1.0 mm to 0.

The failed candidate is preserved here. The working baseline is still Stage 7A. The 7A files were never modified, so nothing had to be restored; their checksums verify 19/19.

## What was done

1. **Isolated copy.** I copied the Stage 7B pose-test file (which is the 7A rig plus test actions) to `student_stage7b_f1_candidate.blend`. Only that copy was edited.
2. **Checksums before work.** All passed: baseline 34/34, Stage 7A 19/19, Stage 7B 17/17.
3. **Diagnosis of the 7A longyi weights.** See `weights_longyi_before_after.png`, rows marked 7A.
   - The hem rows follow the thigh at most 0.58, and no shin weight exists anywhere.
   - The upper thigh band (rest z 0.38–0.46 m) has only 8–9 mm clearance but carries just 0.11–0.32 thigh weight. The knee therefore leaves the cloth behind as soon as the thigh swings.
   - About 0.3 of the hem weight sits on `longyi.F/B/L/R`. Those bones have no drivers, so in practice they act like more `hips`.
4. **Candidate weights** (`Art/Scripts/stage7b_f1_weights.py write 45 h0 0.50 0.0`):
   - **Waist and knot** (rest z ≥ 0.50 m, plus the knot): 7A weights unchanged. That is 1,244 of 2,207 vertices.
   - **Cloth within 45 mm of the hip or leg skin:** takes that skin's weights. Each vertex uses an inverse-square blend of the 6 nearest same-side body vertices, limited to the bones `hips`, `thigh`, `shin`. Positions come from the Hitched 0 rest pose.
   - **Everything else:** a harmonic fill, using an edge-length-weighted Laplacian on the welded mesh.
   - The 7A hem-bone share is kept on the hips part.
   - Finally I pruned to 4 influences, applied a floor of 0.01, and normalised.
   - Bones used: `hips`, `thigh.L/R`, `shin.L/R`, `longyi.F/B`. `shin.L/R` are new on the longyi. `longyi.L/R` dropped out in pruning.
5. **Applied** (`Art/Scripts/stage7b_f1_apply.py`). Checks are in `apply_checks.json`:
   - weight readback 3e-8;
   - at most 4 influences per vertex;
   - weight sums within 4e-8 of 1;
   - 0 unweighted vertices;
   - **rest-pose deviation 6e-8 m** (float noise);
   - bones, other meshes, longyi geometry, shape keys, UVs and materials unchanged (hash-checked). Only the longyi vertex groups changed.
6. **Tests.**
   - L01–L11, the 7B sweeps, and a new F1 sweep tier: walk cycle W0–W7, knee bends K30_0–K30_60 and K15_30/45, and S_fwd35.
   - Each ran with Hitched 0 and Hitched 1, against both the 7A weights (before) and the candidate (after).
   - Same renderer, same measurement code as 7B.
   - Note that L06 = W0, L07 = W2, L08 = W4 and L09 = K30_60 by construction, so some rows repeat.

## Acceptance matrix

| Requirement | Result | Measured |
|---|---|---|
| No visible leg-through penetration in tests and sweeps | **FAIL** | **H0:** 3 of 32 configurations over 2 mm (L08/W4 6.5 mm legs-through, 16.7 mm cloth-inside, 50.8 cm²; S_fwd35 3.8 mm, 2.6 cm²). S_back30 has 1.4 mm (under 2 mm). **H1:** 15 of 32 over 2 mm, max 39.5 mm (L09/K30_60, 201 cm²), total 1,155 cm² (7A: 5,088 cm²). Front and three-quarter views look clean at gameplay scale; the H1 intersections sit at the back and inside of the knee. |
| Report depths and areas, including residuals | Done | `matrix.json`, `measurements/`, and the table below. |
| Hem edge stretch ≤ ×1.25 of rest | **FAIL** | L06–L09 hem rows H0 ×2.88 / 1.17 / 2.32 / 1.43, H1 ×2.03 / 1.52 / 2.00 / 2.32 (7A: H0 2.51 / 1.51 / 2.48 / 1.99, H1 1.90 / 1.35 / 1.97 / 1.59). 27 of 32 H0 and 30 of 32 H1 configurations are over ×1.25. Whole-longyi maximum ×4.61. |
| No new waist, knot, hem or silhouette defects | **FAIL** (hem) | Waist and knot: rigid offset 0.000 mm in every pose (pass). Hem: new dark strand between the legs at the back, plus up to +69 new longyi self-crossing edges in stride. Front silhouette unchanged. |
| No visible F1 defects at ~172 px | **FAIL** | Front and three-quarter: H0 holes gone, H1 clean (`gameplay_before_after.png`). Back: the hem strand is visible (`gameplay_back_views.png`). That sheet is made from back close-ups shrunk to gameplay size, because the native game renders have no back view. |
| No regression in passing low-stress tests | **FAIL** (one measurement) | Penetration 0 in all of them, and the renders look the same (`regression_lowstress.png`). L03 longyi maximum edge stretch ×1.12 → ×1.30 (H0) and ×1.21 → ×1.85 (H1); its hem rows stay ×1.05 / ×1.12. |
| Rest deviation 0, weights normalised, at most 4 influences | PASS | 6e-8 m, sum error 4e-8, 4 influences maximum. |

### Penetration and stretch, L06–L09 (before = 7A weights, after = attempt 1)

Penetration is given as legs-through / cloth-inside maximum depth in mm. "Area over 2 mm" is the affected surface over 2 mm deep, in cm².

| Pose | Penetration before | Area over 2 mm before | Penetration after | Area over 2 mm after | Hem stretch before → after | Longyi stretch before → after |
|---|---|---|---|---|---|---|
| L06 H0 | 27.0 / 43.5 | 331.0 | 0 / 0 | 0 | 2.51 → 2.88 | 2.51 → 2.88 |
| L06 H1 | 12.6 / 10.3 | 204.6 | 0 / 0 | 0 | 1.90 → 2.03 | 1.99 → 2.10 |
| L07 H0 | 19.8 / 36.4 | 263.2 | 0 / 0 | 0 | 1.51 → 1.17 | 1.51 → 1.96 |
| L07 H1 | 9.3 / 6.7 | 157.2 | 0 / 23.2 | 125.8 | 1.35 → 1.52 | 1.52 → 3.93 |
| L08 H0 | 27.1 / 43.6 | 348.9 | 6.5 / 16.7 | 50.8 | 2.48 → 2.32 | 2.48 → 2.32 |
| L08 H1 | 12.2 / 10.1 | 223.3 | 0 / 3.0 | 2.5 | 1.97 → 2.00 | 1.97 → 2.57 |
| L09 H0 | 38.1 / 37.0 | 423.0 | 0 / 0 | 0 | 1.99 → 1.43 | 1.99 → 2.15 |
| L09 H1 | 18.0 / 15.0 | 303.0 | 5.9 / 39.5 | 201.0 | 1.59 → 2.32 | 1.72 → 4.61 |

Other H1 residuals over 2 mm (cloth-inside mm / area over 2 mm, cm²):

| Configuration | Residual |
|---|---|
| W1 | 5.8 / 33.2 |
| W5 | 7.2 / 33.1 |
| W6 | 23.6 / 139.7 |
| W7 | 2.4 / 9.6 |
| K30_30, K15_30 | 5.0 / 24.5 |
| K30_45 | 20.7 / 112.0 (legs-through 1.2) |
| K15_45 | 20.7 / 116.8 (legs-through 1.2) |
| S_fwd35 | 3.8 / 2.6 |

The full 82-row matrix, including hip-sweep and low-stress rows, is in `matrix.json`.

## Root causes (why weights alone could not pass)

1. **Hitched 0 and Hitched 1 want opposite weights for the same rows.**
   - The `Hitched` shape key lifts the lower longyi by 155 mm.
   - At H0 the lower rows wrap the shin, so they need shin weight. At H1 those same vertices sit at the knee and lower thigh, where shin weight drags them across the bending knee.
   - One static weight set cannot serve both. Transferring from the H0 positions fixed H0 and broke H1 (15 configurations over 2 mm, up to 39.5 mm).
2. **Stride shear.**
   - In a walking stride the legs separate by up to about 0.3 m at the hem.
   - Cloth bound to the legs must then stretch across the gap. Cloth bound to the hips lets the knee through.
   - With linear skinning and fixed weights, my estimate of the lower bound for L06-class strides is about ×1.4–1.6. This is an estimate from the attempt-1 exploration, not a proof. ×1.25 looks out of reach for any static weight set.
3. **Left/right blend at the back centre (the strand).**
   - The harmonic fill blends left-leg and right-leg weights across the back-centre panel and the hem rim.
   - A 3–4% share of the opposite leg, multiplied by about 0.3 m of leg separation, moves a vertex 9–12 mm the wrong way.
   - When the legs diverge, the rim between them pulls into a taut band (edges up to ×4.6). That band is the dark strand.
4. **Hard boundary at the waist (z 0.50 m).** The hips weight drops from 1 to about 0 in a few rows (`weights_longyi_before_after.png`, hips row). The stretch in the band just below the waist, including the L03 regression, comes from that.

## Would an isolated existing-hem-driver adjustment justify attempt 2?

**Yes, as a test, with a limited expectation.**

The four hem bones `longyi.F/B/L/R` already exist and already carry about 0.3 of the hem weight in 7A, but **nothing drives them**. Attempt 2 would keep the 7A weights and add drivers in the test file only. No new bones, shapes or weight edits. The drivers would:
- swing `longyi.F` forward with the forward thigh and `longyi.B` back with the backward thigh, and `.L/.R` outward with leg abduction;
- scale with the `Hitched` value.

This addresses causes 1 and 2 directly:
- the panel moves away from the knee as one piece instead of stretching between the legs;
- it can behave differently at H0 and H1.

Cause 3 doesn't arise, because no leg weights are blended across the back.

Limits and risks:
- **Small lever.** At 0.3 weight, a driven bone moves the hem by only 30% of its rotation. Clearing 27–43 mm at about 0.35 m from the waist needs roughly 20–25° of hem-bone rotation. That is reasonable, but untested.
- **Stretch moves to the side seams.** Panel swing pushes stretch into the side columns. Whether ×1.25 can be reached is unmeasured. It may still be out of reach at L06/L08 stride, and the team may want to decide whether ×1.25 is realistic for full-stride poses.
- **Drivers don't export.** Blender drivers are not carried into the glTF. A passing driver rule would later have to be rebuilt in Godot, either as a small `SkeletonModifier3D` like the airplane-arms modifier, or baked into clips. That is Stage 7C work, but it affects whether the fix is worth pursuing.

## Files

- `student_stage7b_f1_candidate.blend`: **failed candidate**, kept for diagnosis. It is the 7B test rig with the attempt-1 longyi weights. Not for use.
- `longyi_weights_attempt1.npz`: candidate and 7A weight arrays, plus bone names.
- `weights_attempt1_numpy_eval.json`: parameters and numpy pre-check.
- `apply_checks.json`: integrity checks after applying the weights.
- Sheets:

  | File | Contents |
  |---|---|
  | `before_after_tests.png` | L06–L09 front, side, three-quarter, longyi back and under |
  | `longyi_before_after.png` | longyi close views |
  | `sweeps_before_after_h0.png`, `sweeps_before_after_h1.png` | intermediate sweeps |
  | `gameplay_before_after.png` | native gameplay-scale renders |
  | `gameplay_back_views.png` | back views at gameplay size |
  | `hem_strand_closeups.png` | the new hem defect |
  | `weights_longyi_before_after.png` | weight maps |
  | `regression_lowstress.png` | low-stress regression check |

- `matrix.json`: before and after per pose and Hitched state.
- `measurements/stage7a_weights/`, `measurements/attempt1/`: raw measurement and build output.
- `outputs.sha256`: checksums of this folder.

Scripts:
- New: `Art/Scripts/stage7b_f1_weights.py`, `stage7b_f1_apply.py`, `stage7b_f1_sheets.py`.
- Extended, with defaults unchanged so 7A and 7B outputs still reproduce:
  - `stage7b_poses.py`: F1 sweep tier;
  - `stage7b_pose_test.py`: `S7B_BLEND`, `S7B_NOSAVE`, `S7B_LIGHT`;
  - `stage7b_measure.py`: `S7B_LONGYI_W`, area measures;
  - `stage7a_render.py`: `S7A_BLEND`, `S7A_WJOBS=longyi`.

## Integrity

- After the attempt: baseline 34/34, Stage 7A 19/19, Stage 7B 17/17 (including the 7B pose-test blend), and stage 4c, 4d, 5, 6 and 6B checksums all verify.
- Production (`Game/`, `Art/Exports/`, `Art/Blender/`, `Art/Textures/`): no file is newer than the 7A baseline, and git lists the same modified production files as at the start of this session. The dirty world blend was not saved.
- The Codex repo was only read. Files changed there since the brief are Codex's own BanyanGyin3D prototype work.
- No paid tools used, nothing committed or pushed. Codex playtests keep the clearly labelled old student.

## Not addressed (as instructed)

- F2 (hands into the longyi), knuckle stretch, armpit, toe/sandal and jaw/collar defects.
- High-stress tier, Stage 7C, Godot, clips, production.
