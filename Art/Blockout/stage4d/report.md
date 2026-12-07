# Stage 4D: surface-preserving hair optimisation (2026-12-07)

**Isolated, not a production asset.** No full-body retopology, rig, animation or Godot integration. Nothing in `Game/`, `Art/Exports/` or `Art/Blender/` changed. Stage 4C is kept unchanged as the fallback gameplay hair (`../stage4c/`, checksums in `../stage4c/outputs.sha256`).

**Result: a meaningful improvement. Chosen candidate: 15k (15,000 hair + 400 cowlick = 15,400 triangles).**
- In clay close-ups it keeps 4A's swept fringe and its crisp, curved locks. Textured, it is hard to tell from 4A.
- The nape bar is covered.
- The back is rounder than 4A's.
- No new holes appear from any of 8 angles.
- The approved head is byte-identical to 4A.
- The original 4A hair texture is reused byte for byte, with no rebake.
- Nothing was rebuilt: every triangle comes from the 4A hair surface.

## Files

- **Sheets**:
  - `compare_hair.png`: reference, 4A, 4C and 4D 15k. Clay and textured; front, side, back, three-quarter.
  - `candidates.png`: 4A, 6k, 10k and 15k. Clay and textured, same four views.
  - `fringe_closeup.png`: fringe and temples at 2×, clay. 4A against the three candidates, front and three-quarter.
  - `gameplay_scale.png`: 4A, 4C and the three 4D candidates at about 160 px, actual pixels and 3×.
  - `holes_culled_full.png`, `holes_6k.png`, `holes_10k.png`, `holes_15k.png`: the hole check (see below). `holes_4a_baseline.png` is 4A rendered the same way, for comparison.
- **Outputs**:
  - `student_hair_15k.glb` (chosen), `student_hair_10k.glb`, `student_hair_6k.glb`
  - `student_hair_displaced_full.glb`: full-resolution 4A hair with the back reshaped, before culling.
  - `student_hair_culled_full.glb`: the same after hidden-sheet removal.
  - `culled.npz`: data for the decimation step.
  - `stats_prepare.json`, `stats_decimate.json`, `outputs.sha256`
- **Renders**:
  - `renders_<tag>/` (clay) and `renders_<tag>_textured/`, where tag is 6k, 10k, 15k or displaced_full.
- **Scripts**:
  - `Art/Scripts/stage4d_hair.py`: prepare (split, displace, cull, hole check) and decimate (decimate, normals, GLB, hole check).
  - `stage4d_decimate_blender.py`: Blender collapse decimation that keeps UVs.
  - `stage4d_holes_render.py`: the 8-angle hole check render.
  - `stage4d_compare.py`: the sheets.
  - `Tools/stage4d_hair.sh`: runs all of it. Use `bash Tools/stage4d_hair.sh all 15k`.
- **Preservation**, checked after the final run:
  - The originals, stage 3, stage 4A and stage 4C all match their checksum files.
  - No file in `Game/`, `Art/Exports/` or `Art/Blender/` is newer than the start of 4B.

## Method

1. **Start from the approved 4A hair**: 117,181 triangles, welded by position, with UVs kept per corner. The cowlick is cut out as its own mesh, `Student_HairTuft` (same box as 4C).

2. **Back reshape by smooth displacement.** Every hair vertex moves along the ray from the head centre by a smooth field. Lock relief, layering and edges move together, and nothing is added. The field has two parts:
   - **Occiput bump.** Up to 14 mm normalised (20 mm in game).
     - Strongest behind the ear, at eye-to-ear-top height.
     - Fades out toward the crown, the temples and the nape (35% remains at the nape).
     - Reason: the reference side view has about as much head behind the ear as in front of it, and 4A had 0.85 of that.
     - The deepest point of the back moves from y 0.090 to 0.101.
   - **Coverage.** The "nape bar" was not hair. It is a ridge on the approved head skin that pokes up to 32 mm (normalised) through the hair (green in `holes_4a_baseline.png`).
     - The head is not touched. Instead, where the skin is outside the hair behind the temples, the hair moves out to cover it by 2 mm.
     - The field is widened and blurred so whole locks move.
     - Two passes. Afterwards, no direction has the skin more than 1 mm outside the hair (worst 0.2 mm).
   - The cowlick does not move (0.0 mm).

3. **Hidden-sheet removal.**
   - Orthographic rays from 600 directions over the whole sphere: 0.85 mm spacing in game, jittered, Embree ray casting.
   - Blockers: the hair, the head skin and the ears. The body is not a blocker, so faces under the hair stay in case a low camera sees them.
   - Faces never hit first are hidden. As a safety margin, visible faces grow by 2 rings.
   - Results:
     - 44,429 of 116,256 faces removed (38%); 71,827 kept.
     - Non-manifold edges drop from 558 to 306.
     - 2,487 faces seen mostly from behind were flipped to face outward. This also fixes 4A's inward-facing faces at the fringe underside (magenta in the 4A baseline hole render).
     - Cowlick: 510 of 925 faces kept.

4. **Decimation to 6k, 10k and 15k with UVs kept.** The original 4A texture is reused unchanged. Smooth normals with a 60° crease keep lock edges crisp.
   - **Attempt 1 failed: pymeshlab's texture-aware quadric decimation.** The result shattered into long slivers.
     - Cause: with boundary preservation it must keep all 6,489 open edges. About 4,000 of those are the cut left by step 3, so the interior collapsed (edges up to 57 mm at 15k). The OBJ hand-off was checked and is faithful.
   - **Attempt 2 worked: Blender's collapse decimator.** It is also quadric-based and keeps UVs, but it weights open edges instead of freezing them.
   - The cowlick uses pymeshlab's texture decimation, 510 → 400 faces, and is clean.

## Hole check (missing surfaces after removal)

| | Rays that hit hair | Rays that now go deeper than 2.8 mm or reach skin | Share |
|---|---|---|---|
| Hidden-sheet removal (culled vs. displaced full) | 65,657,827 | 86 | **0.0001%** |
| 15k vs. culled full | 65,657,828 | 868,710 | 1.3% |
| 10k vs. culled full | | 3,924,377 | 6.0% |
| 6k vs. culled full | | 21,404,514 | 32.6% |

- Method: 200 new directions on a 0.57 mm grid in game units.
- The decimation rows measure surface shift as well as holes: a lock surface that moved more than 2.8 mm counts.
- 8-angle renders (`holes_*.png`): front, back, both sides, both back three-quarters, above, below-front. Hair is grey, head skin green, and hair seen from behind magenta.
  - **Culled full and 15k:** no new green or background showing through compared with 4A.
    - The green between the crown locks in the "above" view is the same scalp gap 4A has; it is painted dark in the 4A skin texture.
    - The green nape bar is gone.
    - Only specks of magenta remain.
  - **10k:** a few magenta specks.
  - **6k:** many magenta patches, where decimation folded triangles over.

## Candidates and choice

| | Hair tris | + cowlick | Total | Export vertices (split at UV seams) | Pieces | Open edges | Non-manifold edges | Close-up (clay) | Gameplay scale |
|---|---|---|---|---|---|---|---|---|---|
| 4A | 117,181 | (incl.) | 117,181 | 92,936 | 9 | 2,547 | 558 | reference | reference |
| 4C (fallback) | 5,248 | 258 | 5,506 | 5,700 | | | | soft lumps, helmet back | close |
| 4D 6k | 6,000 | 400 | 6,400 | 13,395 | 40 | 1,982 | 306 | shards, faceted tips, folded triangles | close |
| 4D 10k | 9,999 | 400 | 10,399 | 18,960 | 31 | 3,805 | 306 | close, but a few lock tips turn into angular paddles (the lock right of the cowlick, lower temples) | same as 4A |
| **4D 15k** | **15,000** | **400** | **15,400** | **25,231** | 29 | 5,070 | 306 | **swept fringe and crisp curved locks kept, nearly identical to 4A** | same as 4A |

- **Why 15k:** it is the lowest candidate that keeps 4A's close-up appeal. 10k loses lock-tip crispness close up. 6k fails.
- At gameplay scale (about 160 px) all three read like 4A. So 10k (or 6k) would make a good **distance LOD** later, with 15k as the hero and close-up mesh.
- **Cost:** 15,400 triangles and about 25k GPU vertices for one hero character on mobile. That is acceptable for the playable prototype.
  - The vertex count is high because the TRELLIS texture atlas has many small UV islands.
  - A later re-UV plus bake onto the 15k mesh would roughly halve the vertices without changing the shape. Not done now, to keep the original texture.

## Approved head

- In all five 4D GLBs, Student_Body, Student_HeadSkin, Student_Ear_R/L and Student_FaceOverlay are byte-identical to 4A (`glb_tools.identical`).
- The faceting note from 4C still applies to the head: the coarse jaw and neck rows, and the missing normals on the ears, body and overlay. These are for the head refinement stage.

## Cowlick spring chain (game metres)

- `hair_tuft.01_head` (0.0386, 1.3092, 0.0640)
- `hair_tuft.01_tail` = `hair_tuft.02_head` (0.0272, 1.3451, 0.1124)
- `hair_tuft.02_tail` (−0.0612, 1.3422, 0.1277)

## Remaining defects (15k)

1. **Back depth.** The back is rounder and fuller than 4A's, but in the side view it is still a fairly upright wall compared with the reference's large rounded back. The bump was kept moderate to avoid 4C's "dome" look. It can be raised (one parameter, `OCC_AMP`) if the team wants more.
2. **Vertical groove in the centre back.** 4A's groove remains (it reads as a parting between clumps).
3. **Lock tips.** A couple of small lock tips are slightly more angular than 4A's, notably the small lock right of the cowlick.
4. **Back faces.**
   - The hair material is set to double-sided, so the few remaining back-facing specks and the thin lock tips seen from both sides (3,617 faces) render correctly in Godot.
   - The cost is a little more overdraw. Single-sided would need a cleanup pass.
5. **Topology.**
   - 29 pieces and 306 non-manifold edges, inherited from the TRELLIS layering.
   - 5,070 open edges at lock borders and at the hidden-sheet cut.
   - This is fine for rendering and skinning to head bones. It is not a clean, deformation-ready topology, which this hair doesn't need, because it moves rigidly with the head.
6. **Colour.** The original 4A texture is unchanged. Its warm highlights are as dark as 4A's (an existing trait, not a change).

## Recommendation

- Use **4D 15k** as the prototype's gameplay hair.
- Keep **4D 10k** as a possible distance LOD.
- Keep **4C** as the fallback.
- Hair development stops here, as instructed. The next step would be the playable-character stages (body retopology, rig, animation, Godot integration), once approved.
