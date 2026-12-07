# Nge Bawa × Childhood Nostalgia Kit: Direction Proposal (v0.5)

> **In short:** the kit's "Sun-Bleached Storybook" look and its bouncy animation now run on our real Myanmar schoolyard in Godot (renders in `Art/Renders/StorybookPass/`). This proposal rebuilds the whole game around one idea, **"After the Bell"**: the golden free hours between the iron school bell and dinner. It lists ten ideas, three decisions for you, and a four-step roadmap.

---

## 1. What is already built (2026-12-06)

| Area | What runs now | Where |
|---|---|---|
| Lighting | AgX tonemap, wide soft glow, sky-matched fog, lavender ambient, warm low sun | `scripts/world/storybook_environment.gd` |
| Time of day | Morning, Afternoon, Golden Hour, Firefly Dusk, blended smoothly (key **T**). Pollen motes by day turn into fireflies at dusk, and lanterns brighten | same |
| Toon materials | All 30 Blender materials are converted to hue-shifted toon shading when the game loads (lavender shadows, honey highlights, golden rim). Leaf cards are cutout and sway in the wind | `shaders/toon_*.gdshader`, `scripts/world/toon_materials.gd` |
| Pixel Sunlight | Option A: world renders at about 640×360 with Nearest scaling and a warm Bayer dither, while the HUD stays crisp (key **P**) | `scripts/main.gd`, `shaders/pixel_dither_post.gdshader` |
| Face | 3×3 UV-swap expression sheet on a face patch modelled in Blender (`Student_FaceOverlay`). It auto-blinks and emotes: laugh on jump, starry on finds, bliss while gliding | `assets/art/face_atlas.svg`, `scripts/player/face_expression_controller.gd` |
| Bouncy clips (M2) | Blender pose-to-pose clips: jump start, tucked air loop, landing squash, pahso hitch before the airplane sprint (with a `Hitched` longyi shape key), and the parasol glide | `Art/Scripts/build_character_and_walk.py`, `scripts/player.gd` |
| Spring bones (M2) | `SpringBoneSimulator3D` swings the red Shan bag, flicks its yellow tassels and bounces a crown cowlick | `scripts/player.gd` |
| Sky & grass (M2) | Drifting storybook cloud ring tinted per phase; 2,780 wind-swayed grass tufts on the pitch, lawns and banyan grove | `scripts/world/storybook_environment.gd`, `scripts/world/grass_tufts.gd` |
| Phone colliders (M2) | One StaticBody: 650 boxes, 720 convex hulls and one merged concave shape (was 1,759 trimesh bodies) | `scripts/main.gd` |
| Movement toy | Accel/decel, coyote time and jump buffer, variable jump, airplane-arms sprint, **Pathein parasol glide** on a second press, squash/stretch, turn lean, landing dust, head glance at nearby treasures (`LookAtModifier3D`) | `scripts/player.gd`, `scripts/player/procedural_arms_modifier.gd` |
| Collect loop | 8 spinning bottle caps with sparkle, counted by `Scrapbook` and shown on the HUD with a juicy pop | `scripts/world/bottle_cap.gd`, `autoloads/scrapbook.gd` |
| Toybox HUD | Cream paper in wooden frames with lavender shadows and slight tilts. Burmese title (HarfBuzz shaping verified) | `scripts/ui/toybox_hud.gd` |

Headless `--verify`: lands, walks 4.0 m in 1 s, jumps 1.33 m, parasol caps the fall at 0.32 m/s, picks up a cap, AgX on, Burmese glyphs present, no script or shader errors.

**Kit corrections found while building** (now written into `CLAUDE.md`): Godot 4 multiplies `DIFFUSE_LIGHT` by albedo after `light()`, and `LIGHT_COLOR` already includes ×π, so the kit's sample shaders double-darken. The kit's dither shader also used an invalid `vec2i` type. We stay on the **Mobile** renderer (Android-first) rather than the kit's Forward+.

---

## 2. The new whole-game idea: "After the Bell"

The kit's north star is *"the endless golden afternoon"*. Ours is the specific afternoon every Myanmar kid remembers: **the iron rail bell (`သံချောင်း`) rings, and the hours until dinner belong to you.**

- Every in-game day follows the four light phases already built. **Morning** is a storyboard beat (assembly, thanaka, class). **Afternoon** is recess and free roam. **Golden Hour** is after-school errands, games and rivals. **Firefly Dusk** is power-cut nights, hand shadows and the Biscuit Tin.
- **No clock pressure.** The day only moves on when you choose to walk home (the kit's "no stressful timers"). The sun drifts as you complete beats, not as seconds pass.
- **Seasons repaint the same campus** (cheap content for a two-person team). June monsoon: cozy sunshowers and rainbows, never gloom. October Thadingyut: lantern dusk. December Sports Day: crisp morning. April Thingyan: blazing gold and water. Each is a preset layer on `StorybookEnvironment`.

---

## 3. Ten ideas

### World & look
1. **A golden stupa on the horizon as the compass.** The kit says curiosity is the compass, with no minimap. A distant gold pagoda spire that glints at golden hour, the school clock tower, the banyan and a water tower give four landmarks that pull players across the map. *Cost: S (Blender silhouettes + fog).*
2. **Painterly sky and grass cards.** The renders show our sky is still a flat gradient. Add stylised cloud billboards and wind-swayed grass tufts on the football field and the banyan grove, using the kit's `grass_wind` shader with our toon lighting. *Cost: M.*
3. **Pixel Sunlight does two jobs.** It is an art mode, and it is also the **low-end Android performance mode**: it shades about a quarter of the pixels at 720p and far fewer on 1080p phones. It can also be the look of "memory" flashbacks. *Cost: S (already built; add a settings toggle).*

### Hero & movement
4. **The Pathein parasol is the glider.** It is built: Grandma's oiled-paper parasol replaces the kit's paper glider. Painted parasol designs become collectible cosmetics, and updrafts come from monsoon gusts and festival fire-balloon heat. Falling off the 2nd-floor veranda pops it open automatically. Zero fall damage. *Cost: S–M.*
5. **Pahso hitch sprint (`ခါးတောင်းကျိုက်`).** The sprint start plays a quick hitch-up of the longyi, then the airplane arms. It is culturally exact, reads instantly, and is the kit's anticipation-before-action rule. Needs one Blender action, `hitch_start`. *Cost: M.*
6. **One rig, a whole class.** Every classmate shares the face shader (`instance uniform frame`) with their own atlas. Uniform colours, house badges, htamein or pahso and hair variants build the 8–10 playground rivals and friends from one Blender rig. The same atlas draws faces in the 2D storyboard comic panels, so faces match between 3D and comics. *Cost: M.*

### Collect & remember
7. **The Biscuit Tin is the kit's Scrapbook.** Flattened bottle caps (done), Gaw Li marbles, star stickers from the *Shwe Thway* comic, snack wrappers, comic-rental stubs, festival badges. Each lands in the tin with a metallic clink and the kit's juicy pop. *Cost: M.*
8. **"Comic panel" snapshots replace Polaroids.** At scenic spots the camera frames a shot and the game renders it as a storyboard comic panel with a Burmese speech bubble. It is pasted into the Memory Exercise Book (`အမှတ်တရ ဗလာစာအုပ်`), which joins the kit's Polaroid loop to our storyboard pillar. *Cost: M–L.*
9. **Playable world toys.** A chalk *Htote See Toe* grid that plays rising notes as you hop it. The iron bell you can ring. The banyan tire swing. An ice-pop vendor's bicycle bell. Thadingyut lanterns that bob when bumped. Each is a 10-second delight, not a quest. *Cost: S each.*

### Sound
10. **The kit's marimba is the *pattala*.** The kit asks for acoustic guitar, marimba and major-7th warmth. Myanmar already has the perfect match: the *pattala* (bamboo xylophone) and the *saung* harp over soft acoustic guitar. UI pops and chalk-grid notes play pattala plucks with `Palette.pitch_jitter()`. Add rain on zinc roofs and the iron bell. *Cost: M (free instrument samples / own recordings).*

---

## 4. Decisions for you

1. **Hero accent colours (decided: red bag, yellow flip-flops and tassels, teal straps).** The kit's hero wears red, teal and yellow. I kept the authentic white-and-green uniform and put the pops on props: vermilion parasol, red caps, yellow star stickers. *Recommendation:* also make the Shan bag red-dominant and the flip-flops sunshine yellow, so the hero reads at a distance like the kit's sheet. *Superseded 2026-12-06:* the team's schoolboy design sheet (`Docs/StyleKit/reference_art/myanmar_schoolboy_design_sheet.webp`) sets a multicolour woven bag with a patterned strap, four tassels and navy flip-flops. See `Docs/character_schoolboy.md`.
2. **Glider prop (decided: parasol).** Pathein parasol (built), paper kite, or a longyi "parachute". *Recommendation:* the parasol. It is unique to Myanmar and calm, and it reads well.
3. **Pixel Sunlight's role (decided: low-end default + settings toggle).** It could be a settings toggle only, the low-end default, or the flashback look as well. *Recommendation:* make it the low-end default plus a settings toggle, and decide about flashbacks after the Chapter 1 slice.

---

## 5. Roadmap

- **M1 — Storybook pass (done):** everything in section 1.
- **M2 — Blender pass (done 2026-12-06):** model `FaceOverlayMesh` in `build_character_and_walk.py` (replacing the runtime patch). Add spring-bone chains for the Shan bag strap and tassels and a hair tuft (`SpringBoneSimulator3D`). Author `jump_start`, `jump_air-loop`, `land_squash`, `hitch_start` and `glide-loop` with the `-loop` suffix rule. Use convex/box colliders in place of the 1,759 trimesh colliders. Add sky clouds and grass cards.
- **M3 — Chapter 1 vertical slice:** *Gaw Li* under the banyan with kit-style juice, the Biscuit Tin UI, one 2-minute favour (the teashop uncle's lost kite string), one comic-panel snapshot spot, and touch controls.
- **M4 — Phone pass:** Pixel/low mode on real 3–4 GB Android devices, collider simplification, glow/fog cost check, 60 fps target with physics interpolation.
