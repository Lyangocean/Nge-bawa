# Stage 5: final head refinement and production preparation (2026-12-07)

**Isolated, not a production asset.** No full-body retopology, rig, animation or Godot integration. Nothing in `Game/`, `Art/Exports/` or `Art/Blender/` changed. Stage 4A (artistic master), 4C (fallback), 4D 15k (official hair) and 4D 10k (possible LOD) are unchanged. Their checksum files all still match (checked after the final run).

**Result.** The face is not redesigned. The eyes, brows, smile, nose, hairstyle and proportions are the same as before.
- The faceted neck and jaw are remeshed and smooth.
- The chin is 2.8 mm rounder.
- The neck is 15% fuller.
- The ears, body and overlay now export smooth normals, so they no longer shade flat.
- The face overlay keeps its UVs and triangles, so the expression atlas still works.
- The 4D 15k hair is byte-identical to the approved file.

The skin colour is **not** changed. Three options are shown for the team to choose from.

## Files

- **Sheets**
  - `compare_head.png`: reference, before (4A head + 4D 15k hair) and after. Clay and textured; front, side, back, three-quarter.
  - `closeups_compare.png`: face, jaw and neck close-ups before and after, in four views. Textured, clay and wireframe. Each mesh is shaded with the normals it exports, as Godot will shade it.
  - `gameplay_scale.png`: before and after at about 160 px, actual pixels and 3×.
  - `skin_warmth_options.png`: reference against the current skin, Warm A and Warm B. Close-up and gameplay scale.
  - `intersections_check.png`: the collar, neck and ear areas from 8 angles.
- **Output**
  - `student_stage5.glb`: the refined character.
  - `stats.json`: all the numbers below.
  - `warmth/`: preview GLBs for the three skin options, with their renders and `warmth.json`.
  - `outputs.sha256`
- **Renders**
  - `renders/` and `renders_textured/`: the standard four views and the small views.
  - `closeups_before/` and `closeups_after/`
- **Scripts**
  - `Art/Scripts/stage5_head.py build|warmth`: the refinement, the checks and the warmth previews.
  - `stage5_closeup_render.py`: close-ups with the exported normals.
  - `stage5_compare.py`: the sheets.

## Method (one attempt for each part; the two-attempt rule was not reached)

1. **Head skin.** Only a band from the jaw to the neck is changed: up to 28 mm (normalised) above the chin, and up to 65 mm toward the back. The painted smile starts 43 mm above the chin, so the band stays clear of it.
   - 4,161 of the 4,800 approved triangles are kept exactly, with the same positions and UVs.
   - The band is isotropically remeshed to 6 mm edges (selection only, reprojected onto the approved surface). Before, the neck was 46 slivers with edges of about 5 cm.
   - Taubin smoothing in the band, with its border fixed, rounds the polygonal jaw silhouette without shrinking it.
   - **Chin:** weighted Laplacian smoothing around the chin point. The tip moves 2.78 mm in game.
   - **Neck:** the radius grows 15% about the measured neck axis (31.1 → 35.7 mm in game) and fades out under the jaw. A ray clamp keeps it inside the shirt: 23 vertices were held back.
   - New UVs come from 4A's own cylindrical mapping, evaluated on the approved surface, so the approved skin texture maps as before. The UV mismatch at the band border is 0.05 px at 1024.
   - The skin stays watertight, in one piece, with 0 non-manifold edges.
2. **Face overlay.** Indices and UVs are identical to 4A. Every vertex sits 0.7 mm (normalised) above the refined skin along the smooth normal, and is lifted further wherever the clearance is lower. Smooth normals are added.
3. **Ears.** Light Taubin smoothing, with moves capped at 1 mm in game. Smooth normals with a 55° crease. Before, the ears had no normals and rendered faceted.
4. **Body.** Geometry and UVs are unchanged. Smooth normals with a 60° crease are added; before, it had none.
5. **Hair and cowlick.** Copied byte for byte from 4D 15k. All 4A textures are copied unchanged.

## Topology and export

| Node | Triangles before | Triangles after | GPU vertices before | GPU vertices after | Normals before | Normals after |
|---|---|---|---|---|---|---|
| Student_HeadSkin | 4,800 | 6,726 | 14,400 (unindexed) | 3,555 | smooth | smooth |
| Student_FaceOverlay | 1,098 | 1,098 | 602 | 602 | none (flat) | smooth |
| Student_Ear_R / L | 800 / 799 | 800 / 799 | 449 / 449 | 619 / 633 | none (flat) | smooth, 55° crease |
| Student_Body | 145,152 | 145,152 | 100,501 | 114,909 | none (flat) | smooth, 60° crease |
| Student_Hair + HairTuft | 15,000 + 400 | identical | 24,863 + 368 | identical | 4D | 4D |
| **Total** | **168,049** | **169,975** (+1.1%) | **141,632** | **145,549** (+2.8%) | | |

- The skin gains 1,926 triangles, all in the band, where the old neck was too coarse to shade smoothly.
- The skin has 75% fewer GPU vertices, because it is now indexed.
- The body gains about 14k vertices: splits at the 60° crease and at its existing UV seams. The body is still the untouched TRELLIS mesh. Full-body retopology will replace it.

## Facial overlay compatibility

- UVs and triangle indices are identical to 4A, so the 4×4 expression atlas and the `frame` uniform still apply unchanged.
- **Clearance above the skin**, from 7,686 samples (game mm):
  - Before: min 0.77, median 0.99.
  - After: min 0.50, 1st percentile 0.87, median 0.99, max 1.97.
  - No sample is below 0.3 mm. A 0.5 mm minimum gives no z-fighting risk.
- The largest overlay move is 2.78 mm, at the chin. The painted smile, eyes and brows are where they were (see the textured close-ups).
- **Clipping:** the skin never covers the overlay. The only crossings are the 14 where fringe locks pass in front of the brows. They are unchanged from 4A and 4D, and look correct: hair over brows.

## Hair compatibility

- `Student_Hair` and `Student_HairTuft` are byte-identical to 4D 15k (`glb_tools.identical`).
- Hair against the refined skin: 1,348 root crossings into the scalp (1,354 before). These are expected, because the hair is rooted in the head. No skin pokes out through the hair in any view.

## Intersections (ray tests along every edge, before → after)

| Pair | Before | After | Where | Visible? |
|---|---|---|---|---|
| Neck skin × shirt | 23 | 82 | collar band only, none at the front | No. The finer neck mesh has more edges, so it counts more crossings of the same tuck under the collar. No skin pokes through from 8 angles. |
| Hair × shirt | 70 | 70 | nape, under the collar | No |
| Ears × hair | 351 | 332 | sideburn lock tips through the tops of the ears | **Yes, slightly** (see defect 1) |
| Overlay × hair | 14 | 14 | fringe in front of the brows | Correct as drawn |
| Ears × skin (ear roots) | 88 | 88 | expected | No |

## Skin warmth (evaluated, not committed)

- The current skin albedo (236,162,112) renders tan and slightly darker than the reference.
- **Warm A** (244,172,122) is a small step toward the reference.
- **Warm B** (248,184,136) is closest to the reference's lit cheek and forehead.
- At gameplay scale the difference is subtle. The reference is a lit painting, so its colour is not directly an albedo. In game the toon lighting and AgX shift it again.
- Recommendation: Warm B, or Warm A if the team prefers to keep more tan. It is a one-line change in `stage5_head.py` (`WARMTH`), applied to the skin texture and the ear colour together. Nothing is applied until the team chooses.

## Remaining technical defects

1. **Hair lock tips through the ears.** Small dark spikes show at the top of each ear in side and three-quarter views. This is present in 4A and 4D too. Hair is frozen, so it is reported only. Proposed fix, needs approval: move each ear outward about 1–2 mm, or trim the lock tips locally. Either change is small and isolated.
2. **Jaw angle.** The jaw corner under each ear is still a defined corner in the low three-quarter view. It is the head's shape, kept on purpose to avoid redesigning the face, and is softer than before.
3. **Neck seam line.** A faint vertical shading line shows at the neck front, where the head-skin neck meets the body's chest skin. These are two separate meshes with different normals. It will go away when the head and body are joined in full-body retopology.
4. **Body vertex count.** About 115k GPU vertices for the body. This is temporary until body retopology.
5. **Ear shape.** The ears are smoothed but keep TRELLIS's simple shell form. Each ear is two pieces with an open base ring, which the head hides. That is acceptable for the prototype; the topology could be redone in retopology.

## Ready for the next stage?

Yes. The head (skin, overlay and ears) is clean enough to carry into full-body retopology and rigging. Its neck ring is the seam the body retopology should join. Body retopology, rigging and animation have not been started and await approval.
