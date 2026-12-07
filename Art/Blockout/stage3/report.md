# Stage 3, initial cleanup and proportion pass (2026-12-07)

**Not a production asset.** Isolated copy for visual approval. No retopology, rig, animation or Godot integration.

- Script: `Art/Scripts/stage3_cleanup.py` reads the read-only original `Art/Blockout/feasibility/trellis2/trellis2_seed0.glb` and writes only here. Every step is a parameter at the top, and the whole pass re-runs from the original in ~15 s.
- Sheets: `compare_body.png` (reference, before and after, clay and textured, 4 views), `compare_head.png` (head close-ups), `labels.png` (part-label study). Made by `Art/Scripts/stage3_compare.py` from `renders_*`.
- Outputs: `student_stage3.glb` (1.36 m, soles at 0, faces +Z in glTF like the in-game student), `student_stage3_basecolor.png` (recoloured texture copy), `student_stage3_labels.glb`, `stats.json`.
- The original GLBs still match `../feasibility/originals.sha256`.

## What was done

| Request | Result |
|---|---|
| 3.2 heads (skull rule) | The mapping targets 3.2. Re-measured afterwards: **3.27** (was 3.34). The skull top can't be seen under the hair, so it's the average of two estimates that are 0.02 apart; ±0.1 head is the measuring noise. Hair-dome rule: 3.08 → 2.99 (sheet 2.9). |
| Shorter, rounder, younger | Head kept, body below the chin shortened with a smooth monotone curve through the sheet's landmarks; widths kept, so the body reads rounder. Arms scaled rigidly about the shoulders (×0.91, 1.03 → 0.94 heads, the sheet's arm length). |
| Longyi length, width, silhouette | Waistband lowered (0.67 → 0.83 heads below the chin; sheet 0.80), hem raised so more shin shows (2.00 → 1.96; sheet 1.90), lower longyi narrowed ×0.93 (front.png's longyi is ~7% wider than the sheet relative to the head). Knot, fold panel and check pattern kept. |
| Hair back | Depth behind the ear plane compressed (soft knee): head depth 0.307 → 0.260. Front clumps and cowlick untouched. **Only partly solved**, see problems. |
| Eye rings and thanaka relief | Removed by a bi-harmonic fill of the face front (nose, ears and fringe held fixed). **Surface not clean yet**, see problems. |
| Smooth face for expressive textures | Painted eyes, brows and mouth removed from the texture copy, so the 4×4 atlas overlay supplies them. Thanaka kept as a painted texture. |
| Skin, shirt, longyi colours | Recoloured from colours sampled on the sheet: skin 236,162,112; shirt warm off-white 246,240,228; longyi two-tone check 36,84,46 / 102,148,62, driven by the original texture's luminance so the pattern and folds survive; flip-flops navy. Metallic set to 0 and roughness to 0.9 (matte). |
| Preserve details | Collar, cuffs, pocket, placket, buttons, knot and flip-flop straps are untouched geometry (outside every edit mask). |
| Debris | 11 tiny pieces (156 faces) plus 5 sealed internal floaters and the separate raised mouth (1,666 faces) removed. 22 → 5 pieces. |

## Mesh statistics (welded; the original's 555 "pieces" earlier were UV-seam splits)

| | Before | After |
|---|---|---|
| Faces | 297,836 | 296,014 |
| Vertices (welded) | 146,295 | 145,417 |
| Separate pieces | 22 | 5 (body, right flip-flop, two left flip-flop parts, right ear) |
| Non-manifold edges | 1,908 | 1,828 |
| Boundary edges | 0 | 0 |
| Material | PBR, spurious metalness (mean 0.24), lavender shirt, orange skin | one matte material, recoloured 2048 px texture |

## Part separation study (labels only; the mesh is not cut yet)

- Method: each face samples the texture at 4 points (majority vote), then position rules (dark paint on the face isn't hair; no skin on the crown or nape; nothing dark above the feet is footwear), then graph smoothing and absorption of islands under 60 faces.
- Result: 2,447 label islands → 664; 6.8% of faces relabelled by the cleanup. Hair, shirt, longyi and footwear boundaries follow the garment edges well in `labels.png`.
- **Not clean enough to cut on as-is**, as expected:
  - boundaries are jagged at triangle level;
  - 2,808 faces stay "unknown";
  - TRELLIS painted skin colour onto hair in places (crown and nape fixed by rule);
  - fused regions (hair touching the face, arms touching the shirt) have no real geometric boundary.
- Recommendation: use the labels as seeds only, and make the real split at retopology, where each part gets its own designed template.

## Failed operations and remaining problems

1. **Face smoothing, attempt 1 failed:** masked Taubin smoothing (80 passes) left the eye rings and thanaka discs standing and made the lips lumpy.
2. **Face, attempt 2 partly works:** a bi-harmonic fill removed the rings and discs, but the face surface is dented, with faint eye-ring ghosts. The cause is the TRELLIS mesh itself: inconsistent normals, 1,828 non-manifold edges and irregular triangles. Mask fixes reduced the dents but did not remove them. Per the two-attempt rule I stopped tuning. **Proposed different technique:** don't repair the face on the dense mesh. At retopology, the head template's face is shrink-wrapped onto a low-pass copy of the head, which smooths the face by construction, and the nose and ears are projected from the original.
3. **Hair back** is shallower but still a slab with a gap behind the ears, which TRELLIS invented from a single front view. Further depth compression would flatten it unnaturally. Options: (a) reshape the back with a scripted lattice against the sheet's side and back views; (b) a 30–60 min manual sculpt pass by a team member, because judging a pleasing hair silhouette from three drawings is an artistic call automation does poorly here.
4. **Colours** are sampled from the sheet but read paler under this neutral studio light (AgX). Final judgement belongs in Godot's toon shading, where these become flat palette materials anyway.
5. Small texture artefacts: a dark brow remnant under the fringe, and a dark spot on one front hair clump from the crown repaint.
6. The right ear is a separate closed piece (kept). The flip-flops are separate pieces (good for the later split).

## Recommendation for the next stage

Approve the proportions, longyi and colours direction, then go to **stage 4, retopology by template wrap**, which also solves problems 2 and 5. Hair back (problem 3) is fixed before or during the wrap, by option (a) or (b) above.
