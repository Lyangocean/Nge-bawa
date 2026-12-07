# Stage 4B: hair reconstruction by clump template (2026-12-07)

**Isolated, not a production asset.** No full-body retopology, expression atlas, rig, animation or Godot integration.

**Result: partial.**
- The back now meets the brief: rounded, overlapping clumps, no slab, no nape bar, no scalp gaps.
- The front and top do not: they read as flat, spiky paddles instead of the sheet's rounded swept mass.
- That is two attempts with this technique, so per the two-attempt rule I stopped. A different technique for the front is proposed at the end.

## Files

- Script: `Art/Scripts/stage4b_hair.py`. It reads the approved 4A head (`../stage4a/student_head_poc.glb`, read only) and the stage 3 cache, and writes only to this folder. The TRELLIS hair is used only as a shape reference for the front; none of its geometry is in the output.
- Sheets (made by `Art/Scripts/stage4b_compare.py`):
  - `compare_hair.png`: reference, 4A and 4B. Front, side, back and three-quarter, in clay and textured.
  - `gameplay_scale.png`: about 160 px, actual pixels and 3×.
  - `attempt1_heads.png`: the failed first attempt, kept for the record.
- Outputs:
  - `student_hair_poc.glb` (the 4A character with the new hair)
  - `head_only_poc.glb`
  - `hair_texture.png` (256 px)
  - `head_skin_texture.png`: copy of the 4A skin texture with the scalp paint redone for the new hair.
  - `face_atlas_4x4_cell0.png` and `face_cell0_happy.png`: copies with his right brow added.
  - `stats.json`
  - `envelope_cache.npz` (ray-cast cache).
- Preservation, checked after the final run: the originals match `../feasibility/originals.sha256`, stage 3 matches `../stage3/outputs.sha256`, and the approved 4A outputs match `../stage4a/outputs.sha256` (new in this stage).

## Method

1. **Envelope.** Measured around the 4A head centre on a 2° grid of directions.
   - Skull radius comes from the 4A head template.
   - Hair thickness at the **back** is designed: a smooth shell, 0.030 at the crown, 0.026 mid-back, thinning to 0.010 at the nape (normalised). The back is therefore round by construction; the TRELLIS slab is ignored there, not shrink-wrapped.
   - In **front**, the thickness is the TRELLIS hair's, low-passed (median and Gaussian) and capped at 0.04.
2. **Clumps.** Each clump is a closed lens-section sweep: 6 vertices per ring, 8 rings and a pointed tip, 94 triangles.
   - **Back, two overlapping layers:** 7 long clumps from a crown whorl to the hairline (nape tips at chin height, as in the sheet's side view), and 6 shorter shingles on top, including the sheet's central "heart" pair.
   - **Elsewhere:** 2 side flicks at ear-top level, 3 crown clumps, 7 fringe and temple clumps on curves read off `front.png` (registered on the eyes) and placed on the TRELLIS front surface, and 2 sideburns in front of the ears.
3. **Cap.** A coarse shell under the clumps, inside a hairline taken from the sheet, at 70% of the hair thickness, so no scalp shows between clumps.
4. **Cowlick.** A separate mesh, `Student_HairTuft`, for the existing `hair_tuft.01 → hair_tuft.02` spring chain (see Compatibility).
5. **Colour.** Near-black (24,17,14) with soft warm-brown highlight streaks (104,64,40) along each clump.
6. **Scalp paint** in the skin texture copy is redone to follow the new hair.
7. **Brows.** His right brow was missing from the 4A face art (the cut from `front.png` lost it under the fringe). It is now mirrored from his left brow about the face centre, in the 4B copy of the atlas only. The middle fringe lock now ends at z 0.852, above the brow; in the sheet it hung to 0.828, over the brow.

## Acceptance

| Requirement | Result |
|---|---|
| Swept front preserved | **Not met.** The fringe is there in plan, but its clumps read as flat paddles fanning out from the crown, not the sheet's rounded, curling mass. |
| Back rebuilt with rounded, overlapping, flowing clumps | **Met.** Broad clumps flow from the whorl in two overlapping layers. |
| Slab rear silhouette removed | **Met.** The side view's back is a round arc. The back of the hair is now at y 0.109 (normalised), about 3 cm behind the skull. The sheet's proportion (as far behind the ear as the nose is in front) gives about 0.10. 4A's lattice-reshaped TRELLIS hair reached 0.090, with a flat vertical plane. |
| Horizontal nape bar removed | **Met.** Nape tips end in soft points at about chin height. |
| No visible scalp gaps | **Met.** Cap and clumps cover the scalp; the scalp paint follows the new hair. |
| Small curved cowlick | **Met.** One curved cowlick, its own mesh |
| Near-black with warm highlights | **Met,** but subtle: at gameplay scale the hair reads almost black and flat |
| Eyebrow visibility | **Improved.** Both brows are clearly visible, also at 160 px. |
| No helmet, no excessive spikes, no disconnected primitives, no repetitive strands | **Not met** at the front and top: the paddles read as spikes. The back has no helmet look and no repeated strands. |
| Low-poly, clean topology | **Met.** See below. |
| Bone compatibility | **Met.** See below. |

## Topology, before and after

| | Stage 4A hair (TRELLIS shell) | Stage 4B hair |
|---|---|---|
| Triangles | 117,181 | **2,926** (27 clumps × 94 = 2,538, plus cap 388), and the cowlick **94** = **3,020 total** |
| Vertices | 92,936 | 1,544 + 49 |
| Separate pieces | one open shell | 27 clumps + cap + cowlick |
| Boundary edges | 60,909 | 52 (only the cap rim; every clump and the cowlick is closed) |
| Non-manifold edges | 0 | 0 |
| Material | TRELLIS 2048 px texture | one 256 px texture |

The total is 0.7% over the 3,000-triangle working budget. The budget is easily kept: the cap can drop to about 250 triangles, or clumps to 7 rings. Clumps overlap and intersect each other by design, as game hair usually does; that is not a defect in a rigid hair mesh.

## Compatibility with the hair bones

- The only hair animation bones are the cowlick's spring chain `hair_tuft.01 → hair_tuft.02` (`player.gd`, `build_character_and_walk.py`). The rest of the hair is rigid on `head`.
- `Student_HairTuft` is a separate mesh swept root to tip along that chain. Chain points for the future rig, game metres (glTF, +Y up):

| Point | Position |
|---|---|
| `hair_tuft.01` head | (0.000, 1.300, 0.024) |
| `hair_tuft.01` tail = `hair_tuft.02` head | (-0.025, 1.363, 0.051) |
| `hair_tuft.02` tail | (-0.088, 1.374, 0.095) |

- `Student_Hair` would weight 100% to `head`. Weighting is part of rigging, so it is not done.

## Failed operations

1. **Attempt 1** (`attempt1_heads.png`): narrow clumps that tapered from halfway, a low cap and strong tip flicks.
   - Result: leaf-like spikes everywhere and a pine-cone back.
   - A re-export bug also flat-shaded the face, because the 4A meshes' smooth normals were dropped. It is fixed: normals are carried through.
2. **Attempt 2** (current): broad clumps with rounded ends, a fuller cap, small flicks and no extra wisp.
   - Fixed the back.
   - The front and top still fail. The cause is structural, not a parameter: the sheet's hair is a wide mass at temple height (about 7 cm, normalised, beyond the skull on each side). I capped the front envelope to 4 cm and tried to reach the width with long single clumps aimed outward from the crown. In this construction those become flat plates.
   - Further tuning of the same method would be a third attempt, so I stopped.

## Remaining defects

1. Front and top silhouette: flat paddles and spikes, and the fringe has lost the sheet's rounded volume. This is the main defect.
2. The side view's top looks layered like stacked plates; the sheet's top is one round mass with soft clump grooves.
3. The hair reads darker and flatter than 4A at gameplay scale. The highlight streaks are subtle under the studio light; Godot's toon shading will change this.
4. Cap rim: 52 open edges, hidden under the clumps.
5. The mirrored brow is an exact mirror (the sheet's brows are near mirror images). Dedicated face art will replace it.
6. Recorded for the final head refinement, not changed now (as you asked): the neck is slightly thin and the chin could be softer.

## Proposed different technique for the front and top (needs your approval)

**Mass first, then clump relief.**
- Build the whole hair mass as one designed low-poly template (a quad sphere, as for the 4A head) wrapped onto a target hair volume:
  - front, top and sides: the TRELLIS hair envelope, low-passed **without** the width cap, so the approved swept fringe and its wide temple volume come through;
  - back: attempt 2's designed round shell.
- Clump definition then comes from the template itself: shallow grooves along designed flow lines from the whorl, plus short attached lobes only where the sheet has free tips (fringe curls, temple swooshes, nape scallops).
- This wraps a volume (which worked for the 4A head) instead of assembling the silhouette from separate clumps, so the round mass and the swept front come by construction and paddles cannot form.
- Expected about 1,000 triangles for the mass and 1,000–1,500 for the lobes, within budget.
- Attempt 2's back clumps can be reused as the back relief if the volume method's back is weaker.

Fallback, as before: a team member blocks in the front hair masses manually (about 30–45 min), and the scripts do the rest.
