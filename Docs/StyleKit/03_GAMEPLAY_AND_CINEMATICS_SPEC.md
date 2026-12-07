# 03 — Gameplay, Cinematics & Sound Spec ("Safe Wonder")

> Visual references: `reference_art/option_b_storybook_3d.jpg` and `reference_art/color_theory_and_toybox_ui.jpg`.

---

## 1. Core Design Pillars

1. **Curiosity Is the Compass:** No dense quest markers or minimap clutter. Use **visual landmarks** (a colorful treehouse on a hill, flags fluttering across a bridge, rising campfire/chimney smoke, shimmering cove water) to pull players naturally through the space—just like *A Short Hike*.
2. **Zero-Stress Affordance:** Falling off a cliff triggers a joyful glider catch or harmless splash back to shore; running out of "glide lift" smoothly lands you with a soft squash bounce. Nothing punishes exploration.
3. **Make-Believe & Tactile Toys:** Mundane childhood props (cardboard targets, sticks, paper planes, chalk hopscotch, wind chimes) should react playfully when bumped, swung at, or stepped on.

---

## 2. Movement Toy Tuning (`player_controller.gd`)

Movement must feel joyful even inside an empty test meadow:

- **Ground Locomotion:**
  - `walk_speed`: `3.8 m/s` | `sprint_speed`: `7.2 m/s` (airplane-arms run triggers above `~5.8 m/s`)
  - Responsive acceleration (`22.0`) & crisp deceleration (`26.0`) with subtle **visual tilt into turns** (`VisualRoot.rotation.z` / `x` damped via `lerp_angle`).
- **Forgiving Platforming:**
  - `coyote_time`: `0.14s` (can still jump briefly after stepping off a ledge)
  - `jump_buffer`: `0.14s` (pressing jump slightly before touching ground triggers immediately on landing)
  - Variable jump height (releasing jump early gently trims upward velocity).
- **Double-Jump / Glider (`GliderState`):**
  - Pressing Jump again mid-air unfurls a colorful paper glider / leaf umbrella (`gravity_scale` drops softly to `~0.18` with smooth forward glide momentum `~8.0 m/s`).
  - **Updraft Zones (`Area3D`):** Thermal breezes near cliffs, waterfalls, or warm vents lift the player smoothly upward with swirling leaf/wind ribbons.
- **Grassy Hill Slide:**
  - Holding Slide/Crouch while moving downhill switches to a joyful slide with grass-blade particles and momentum boost.
- **Procedural Squash & Stretch (`VisualRoot`):**
  - On jump launch: quick scale pulse `Vector3(0.84, 1.22, 0.84)` returning via spring/tween to `Vector3.ONE`.
  - On landing: quick squash `Vector3(1.20, 0.78, 1.20)` scaled by impact speed.

---

## 3. Childhood Scrapbook & Micro-Activities Loop

For a tight, playable vertical slice in the **Sunlit Coastal Treehouse Cove**:

1. **Collectibles (Tactile & Sparkly):**
   - **Shiny Bottle Caps (`14–20` scattered):** Placed along wooden bridges, rooftops, rocks, and swimming coves; emit a gentle warm sparkle + bright metallic clink on pickup.
   - **Golden Feathers / Paper Stars (`5–8`):** Positioned on slightly elevated climbs/glides to reward vertical curiosity.
   - **Polaroid Photo Spots (`3–5` scenic overlooks):** Interacting frames a cute Polaroid snapshot of the scene and pastes it into the **Scrapbook UI** (`Tab` / `B`).
2. **2-Minute Neighbor Favors (NPC Micro-Stories):**
   - *Example 1 — Lost Kite on Lookout Hill:* A friend near the pier lost their kite string; glide from the cliff ridge to fetch it and earn a shiny star sticker.
   - *Example 2 — Boat Race / Bottle-Cap Trade:* Ring 3 wooden wind chimes or skip 3 stones across the cove.
3. **Interactive World Toys (Micro-Juice):**
   - Chalk hopscotch pads that chime musical notes (`C-D-E-F-G`) as you hop across each square!
   - Cardboard cutout "bandits" or pinwheels that wobble/spin dramatically when tapped.
   - Bench / Dock Sit spots: sitting lets the camera slowly pull back to frame the ocean horizon while acoustic music softens.

---

## 4. Gentle Time-of-Day Drift (`time_of_day_controller.gd`)

Rather than a stressful countdown clock, allow a soft, optional mood cycle (e.g., **Morning → Sunlit Afternoon → Golden Hour → Firefly Twilight**, plus a slow scenic pause or bench rest to watch it):
- Smoothly interpolates `DirectionalLight3D` angle & color, `WorldEnvironment` sky/horizon colors, and `Fog` tint.
- At **Golden Hour / Dusk**, softly fades in warm lantern point lights on the wooden bridge & treehouse plus **glowing firefly particles** (`GPUParticles3D`) drifting over tall grass.

---

## 5. Camera & Micro-Cutscene Architecture (`PhantomCamera3D`)

- **Install / Use `PhantomCamera` addon** (or lightweight priority camera director if keeping zero-addon baseline, though `PhantomCamera` is strongly preferred):
  - `PCam_PlayerFollow`: `ThirdPerson` follow with smooth damping (`follow_damping = true`), slightly elevated look-ahead framing so distant landmarks sit comfortably in the upper third of the frame.
  - `PCam_Lookout_Cutscene` / `PCam_Treehouse_Reveal`: Placed around scenic viewpoints or NPC benches with gentle ease-in/out transitions (`Tween` cubic/sine, ~`1.2s–1.8s`).
- **Cutscene Flow:**
  1. Player enters `Area3D` / interacts -> softly pause player input (keep idle animation + spring bones alive!).
  2. `AnimationPlayer` keyframes `PCam_Cutscene.priority = 20` (overriding `PCam_PlayerFollow` priority `10`), optionally nudges `Camera3D` shallow DoF blur on foreground grass/leaves (inspired by DUMBDAYS!'s framing tip).
  3. Trigger cheerful wooden dialogue plaque or Polaroid snapshot -> restore `priority = 0` and return player control cleanly.

---

## 6. Audio & Sonic Warmth Guidelines

- **Music Stem Style:** Warm acoustic fingerpicked guitar, soft marimba/kalimba plucks, mellow Rhodes/electric piano pads using **major-7th / major-9th** voicings; bright yet calm (think *Animal Crossing*, *A Short Hike*, *Natsu-Mon*).
- **Foley & UI Audio:**
  - Vary pitch slightly (`randf_range(0.92, 1.08)`) on footsteps (wood bridge clack vs. soft grass brush vs. shallow water splash) and UI pops so nothing sounds robotic.
  - Chalk hopscotch or sticker placement plays ascending pentatonic marimba notes!
  - Background layer: soft stereo ocean waves + warm summer breeze + occasional distant gull or cicada swell.
