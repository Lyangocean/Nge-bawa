# Visual audit: current build vs the style-kit references

*Audit date: 2026-12-06. No code was changed for this audit.*

**What was compared**
- **References:** the four kit images in `Docs/StyleKit/reference_art/`:
  - storybook 3D cove
  - character sheet
  - colour and toybox UI
  - Pixel Sunlight
- **Current build:** fresh in-game captures:
  - spawn quad in the afternoon
  - laterite yard at golden hour
  - front face close-up (laugh expression)
  - football turf with flowers
- **Numbers:** measured from `Art/Scripts/build_character_and_walk.py`, the shaders and `toon_materials.gd`.

**Verdict in one line:** the systems are right, but the content isn't. Toon lighting, hue-shifted shadows, the UV-swap face, spring bones and the paper UI all exist and work. The assets they're applied to (the character mesh, the textures, the architecture and the trees) follow a semi-realistic, primitive-built language. The references use a soft, round, hand-painted one. That mismatch is most of why it doesn't look like the references.

Each finding has a **Fix type**:
- **CODE**: solvable in Godot code or shaders.
- **ART**: needs remodelled, retextured or re-rigged assets.
- **BOTH**: needs both.

---

## 1. Character proportions and silhouette
**Reference:**
- About 1 : 2.8–3 head-to-body.
- The head is about a third of the height and wider than the shoulders.
- Short legs (about 30% of height).
- Oversized hands and shoes.
- The silhouette is a "peanut": round head, small body, chunky feet. It reads as one shape from 30 m away.

**Current:**
- About 1 : 3.6.
  - Hips at 0.56 m on a ~1.36 m body, so legs are about 41% of height.
  - Head radius is 0.165 m: narrower than the reference relative to the shoulders.
- Thin capsule arms and legs.
- Hands are small icospheres.
- The flip-flops barely read.
- The silhouette is a straight tube: a small adult rather than a chibi child. From the default camera, the head doesn't dominate and the pose can't be read.

**Fix type: ART.**
- Rebuild the base mesh:
  - head ≈ 0.42–0.45 of total height
  - legs ≈ 0.28
  - hands and feet 1.4–1.6× larger
  - a rounded tummy
  - softer shoulders
- Code can't fix proportion: scaling bones in Godot distorts the rig and the face overlay.

## 2. Facial design and UV-swap expressions
**Reference:**
- Large vertically-oval eyes set low on the face (below the head's equator) and close together.
- Big white highlights.
- Thick, short brows.
- Tiny nose.
- Wide mouth shapes.
- Nine cells with very clear silhouettes: ^ ^, o, > <, star eyes.

**Current:**
- The UV-swap system works: 9 cells, emotes, blink, overlay mesh.
- The new eyes are warmer, but:
  - The eyes sit around mid-head and far apart, so the face reads "small features on a big ball".
  - At gameplay distance (4.8 m, 55° FOV) the face is about 15 px tall, so expressions can't be read.
  - Thanaka cheek patches are tiny.
  - The face overlay is a sphere segment, so features bend away at the edges.

**Fix type: BOTH.**
- **ART:**
  - Redraw the atlas so features are about 1.5× larger and lower.
  - Make the expression shapes bolder.
  - Use thanaka as a clear pale-gold circle on each cheek. That's cultural identity, so make it visible.
- **CODE:** bring the camera closer and lower (section 10) so the face gets screen space, and briefly zoom in on emotes (cap pickup).

## 3. Hair geometry
**Reference:** a few large clumped locks with clear notches in the silhouette, one bold cowlick, and two-tone colour (base plus a lighter highlight band), so the hair has form.

**Current:**
- A UV-sphere cap plus about a dozen small icosphere lumps in near-black.
- Under toon light it reads as a dark helmet with bumps: no clumps, no highlight band, no readable shape.
- The black hair is culturally correct, but it renders as a void.

**Fix type: BOTH.**
- **ART:** model 6–9 large swept locks (bangs, side locks, crown swirl) as clean low-poly shapes, keeping the cowlick on its spring chain.
- **CODE / shader:**
  - Change the hair base from black to warm dark brown (#3a2a26).
  - Add a stylised "angel-ring" highlight band in the shader (view-dependent band on the head's up axis).
  - Use a cool violet rim.

## 4. Clothing geometry and materials
**Reference:** soft chunky garments: a thick rolled hem, puffed sleeves, simple 2–3 colour blocks, and no high-frequency texture.

**Current:**
- **Shirt:** a white cylinder. The collar and pocket are almost invisible. There are no sleeve volumes. It reads flat grey-white in shadow.
- **Longyi/pahso:** a straight tube with a fine plaid texture. At distance the plaid aliases into a checkerboard (moiré visible in every capture). The waist knot (a cultural signature) is a small sphere.
- **Shan bag:** a nice pattern, but the strap is a thin line and the bag body is small.

**Fix type: BOTH.**
- **ART:**
  - A-line longyi with a visible flare and a big tucked knot.
  - Puffed short sleeves.
  - A thicker collar.
  - A bigger, squarer Shan bag with a fringe.
  - Thick rubber flip-flop soles with a coloured strap. Use the 10% accent red or teal here.
- **CODE:**
  - Hand-paint the plaid at about 3× the current check size.
  - Sample it with mipmaps and a bias so it doesn't shimmer.
  - Turn off normal maps on cloth.

## 5. Rigging and animation approach
**Reference:** pose-to-pose bounce: anticipation squat, stretched airborne pose, arms-up "yay", airplane run with a strong forward lean, landing squash.

**Current:**
- The architecture is correct and in place:
  - keyed pose-to-pose clips (Idle, Walk, JumpStart, JumpAir, Glide, Land, HitchStart)
  - procedural squash/stretch
  - lean and turn bank
  - airplane-arms modifier
  - spring bones on the bag, tassels and cowlick
  - head look-at
- Weaknesses:
  - The poses are typed as numbers in a script, so arcs, overlap and silhouette weren't judged visually.
  - There's no dedicated run clip: the walk plays up to 1.9× speed, so the sprint looks like a fast walk.
  - No turn anticipation and no idle variations.
  - Long thin limbs make every pose read weaker than the same pose on chibi proportions.

**Fix type: BOTH.**
- **ART:**
  - Re-rig the new mesh with Rigify, exporting deform bones only.
  - Key the clips by eye in Blender: run, two idle fidgets, a cap-collect hop, a landing recovery.
- **CODE:**
  - Keep the procedural layers.
  - Add a run/walk blend by speed (AnimationTree BlendSpace1D).
  - Add a little vertical bob tied to foot contacts.

## 6. Environment geometry
**Reference:** soft rounded forms with bevelled edges, gentle rolling ground, chunky "cotton-ball" tree canopies, a clear hero landmark framed by the path, and props grouped into lived-in clusters.

**Current:**
- The cultural content is right:
  - arcaded two-storey colonial school
  - teak balconies
  - zinc and tile roofs
  - bell
  - flag plinth
  - snack cart
  - tea shop
  - comic shop
  - gaw li ring
  - banyan tree
- The geometry language isn't:
  - Hard-edged boxes at realistic scale.
  - A single flat ground plane.
  - Large empty laterite areas (the spawn and golden-hour shots are about 60% bare orange ground).
  - A thin grey placeholder flagpole.
  - Trees built from many small leaf cards, which read as realistic or messy rather than round and chunky.
  - Nothing composes the view toward a landmark.

**Fix type: ART** (Blender world script).
- Bevel every architectural edge (2–4 cm) and exaggerate key shapes: chunkier pillars, rounder arches, thicker roof eaves.
- Use sculpted ground with gentle mounds and worn dirt paths instead of flat fills.
- Replace leaf-card trees with clustered-sphere canopies.
- Fill the empty yard:
  - planters
  - benches
  - a tamarind tree island
  - a puddle
  - chalk hopscotch near spawn
  - bicycles
  - kites
- Frame the main school and the golden spire from the spawn path.

## 7. Texture quality
**Reference:** hand-painted, low-frequency colour: big gradients, a few accent strokes (a handful of painted bricks, grass tufts), no micro-detail, consistent texel density.

**Current:**
- Procedural/photo-style PBR tiles (brick, cobble, plaster, laterite, turf, zinc), each with normal and roughness maps.
- They're high-frequency.
- Visible grid repetition (the cobble walkway in every shot).
- Brick reads as realistic masonry.
- Texel density varies between assets.
- Normal maps add realistic micro-shading that fights the flat toon bands.
- This is the single biggest "not stylised" signal in the captures.

**Fix type: ART first, CODE as a stop-gap.**
- **ART:** a new hand-painted texture set (256–512 px, colour only, painted edge wear) with one texel-density rule.
- **CODE stop-gap:**
  - Drop all normal and roughness maps on toon surfaces.
  - Add a mip bias or a low-pass in `toon_core` so tiles read as soft colour.
  - Break up repetition with world-space colour noise.
  - Scale cobbles up 2×.

## 8. Lighting and shadows
**Reference:** high-key lighting:
- bright warm key light
- shadows lifted and cool (sky-blue / lavender)
- soft shadow edges
- strong sky bounce
- glow on highlights

**Current:**
- The setup is right: AgX, soft glow, fog, a lavender `shadow_tint`, rim light, 4 phases.
- The values are mid-key:
  - Shadow-side walls read lilac-grey and muddy.
  - Cast shadows are hard and dark. The fence and power-line shadows at golden hour become high-contrast stripes that dominate the frame.
  - The sky is beige-grey with almost no blue, so the 60% "sky" role is missing entirely.

**Fix type: CODE.**
- Raise `shadow_fill` (0.38 → about 0.55) and ambient energy.
- Turn the shadow tint bluer for buildings.
- Raise `shadow_softness` and the sun's angular size.
- Cap shadow darkness on the ground.
- Stop thin props (wires, fence slats) from casting shadows.
- Rebuild the sky gradient: saturated #7EC8F2 zenith to peach horizon, with bigger, brighter cloud puffs.

## 9. Colour harmony (60-30-10)
**Reference:**
- 60%: meadow green, sand cream, sky blue.
- 30%: amber, peach and mist light.
- 10%: red, teal and yellow accents on the hero and collectibles.

**Current:**
- Laterite orange ground and pink-orange brick together take about 50–60% of the frame.
- Grey plaster about 15%.
- Green under 10%, and none at spawn.
- No blue sky.
- The 10% accents appear only on bottle caps and the HUD.
- The student himself is white, green and black, with no accent colour.

**Fix type: CODE + ART.**
- **CODE:**
  - Pull the laterite toward sand cream (`MIXES`).
  - Tint the plaster warm cream instead of grey.
  - Bring back the blue sky.
  - Add grass and flower beds around the quad.
- **ART:** give the hero one 10% accent (red Shan-bag body, teal flip-flop straps, yellow parasol trim) and plant real green areas in the layout.

## 10. Camera perspective
**Reference:**
- Low, close third-person.
- The hero is large: about 30–40% of frame height, placed on a third.
- The horizon is low.
- Sky fills about 40% of the frame.
- A landmark sits in the distance along the path.

**Current:**
- Distance 4.8 m, height 1.3 m, pitch −0.3 rad, FOV 55°.
- The student is about 20% of frame height and centred.
- The horizon sits high, so most of the frame is flat ground.
- The face is unreadable.
- No look-ahead or framing logic.

**Fix type: CODE.**
- Distance about 3.6 m, a lower pitch (−0.12) with the pivot at about 1.1 m, and FOV around 60°.
- A slight lateral offset (hero on the left/right third).
- Gentle look-ahead in the movement direction.
- Optional auto-recentre.
- This one change alone moves the screenshots a long way toward the references.

## 11. Shader implementation
**Present and correct:**
- hue-shifted toon `light()` (respecting the measured engine facts)
- rim
- foliage, grass and flower wind
- cloud puffs
- Pixel Sunlight dither post

**Missing compared with the references:**
- No outline. A thin warm-dark inverted-hull outline on characters and props is what gives the "drawn" look in the character sheet and the Pixel Sunlight image.
- No painterly ground variation: large colour patches and path wear.
- No water shader in the playable area (the creek is flat).
- No soft contact/AO under props.
- No hair highlight.
- Normal maps are still fed into toon surfaces.

**Fix type: CODE:**
- outline pass
- hair band
- world-noise colour variation
- stylised creek water with foam lines
- blob contact shadows under characters
- normal maps disabled on toon surfaces

## 12. UI design
**Reference:** small icon-led counters (feather, cap) with chunky numbers, a polaroid frame, a carved wooden plaque with ornament, star stickers, and very little text on screen.

**Current:**
- The direction is right: paper and wood, tilted, lavender shadow, pops.
- Problems:
  - The large title plaque stays at the top centre for the whole game and covers sky and landmarks.
  - A two-line keyboard hint strip is always on screen.
  - "Pixel Sunlight: Auto (off)" is a settings readout shown as HUD.
  - Plain rounded rectangles, not carved wood shapes.
  - No icons except the cap.
  - There's no menu yet: no pause, settings or Biscuit Tin screen.

**Fix type: CODE (plus a little ART for icons).**
- Show the title only on the title screen.
- Hints that fade after first use.
- Move settings into the pause menu.
- Carved plaque outlines (9-patch).
- Icon counters.
- Biscuit Tin screen with polaroid and sticker styling.

## 13. Overall artistic cohesion
Each element uses a different level of fidelity:
- semi-realistic PBR masonry
- primitive-built character
- realistic leaf-card trees
- correct toon lighting
- stylised paper UI

The references are cohesive because everything follows one rule: round, chunky shapes painted with low-frequency colour under soft warm light.

**The cohesion rule to adopt:**
- Every surface gets flat painted colour, no micro-detail.
- Every edge gets a bevel or a rounded silhouette.
- Every object is about 20–30% chunkier than real life.
- Accents come only from the 10% palette, and only on things the player should notice.

---

## Summary: what code can fix and what needs new assets

| Area | Code / shader can fix | Needs modelling / texturing / rigging |
|---|---|---|
| Proportions and silhouette | – | **Yes**: new chibi base mesh |
| Face | Camera closeness, emote zoom | **Yes**: redraw the atlas larger and lower, bolder shapes |
| Hair | Brown base, highlight band, rim | **Yes**: clumped lock geometry |
| Clothing | Larger plaid scale, anti-shimmer, no normal maps | **Yes**: A-line longyi, knot, sleeves, bag, flip-flops |
| Rig / animation | Run/walk blend, bob, keep procedural layers | **Yes**: Rigify re-rig, hand-keyed run, idles, hop |
| Environment geometry | Grass and flower beds, prop scatter | **Yes**: bevels, terrain mounds, sphere-cluster trees, set dressing |
| Textures | Drop normal maps, low-pass, colour noise | **Yes**: hand-painted set, one texel density |
| Lighting and shadows | **All of it** (fill, softness, sky, shadow casters) | – |
| Colour harmony | Re-tint ground and plaster, blue sky, greenery | Hero accent colours in the mesh materials |
| Camera | **All of it** | – |
| Shaders | Outline, hair band, water, contact shadows | – |
| UI | Layout, menus, fading hints, carved plaques | A few icon drawings |
| Cohesion | About 40%: lighting, camera, colour, shaders | About 60%: character, textures, environment shapes |

### Suggested order
1. **Code-only quick wins (largest visible change per hour):**
   - camera framing
   - blue sky and high-key lighting
   - softer, lighter shadows
   - drop normal maps and low-pass textures
   - re-tint ground and plaster
   - outline shader
   - HUD clean-up
2. **Hero remodel in Blender:**
   - chibi proportions
   - clumped hair
   - A-line longyi with knot
   - bigger hands and flip-flops
   - Rigify re-rig
   - hand-keyed clips
   - redrawn face atlas
   - classmates reuse the same base
3. **Environment restyle:**
   - hand-painted texture set
   - bevelled architecture
   - terrain mounds and paths
   - sphere-cluster trees
   - set dressing for the empty yard
4. **Polish:** creek water, contact shadows, icon UI, Biscuit Tin screen.

### Limits to be honest about
- The project builds every asset from Blender Python scripts. That can reach clean, stylised, readable shapes, and steps 2–3 can be done that way.
- A hand-sculpted hero by a character artist will still beat a scripted one on appeal (cheek volume, hair flow, hand shapes).
- If the budget allows only one hand-made asset, make it the student.
