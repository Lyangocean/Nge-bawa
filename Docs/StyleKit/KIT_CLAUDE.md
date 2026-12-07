# CLAUDE.md — Project Taste, Art Bible & Engineering Rules

> **Before writing any code, shader, scene, or asset script, read this file and inspect the 4 images in `reference_art/`.**
> Every technical decision in this project exists to serve one emotional goal: **100% positive, sunlit, carefree childhood nostalgia**.

---

## 1. The North Star ("The Endless Golden Afternoon")

We are building a warm, joyful 3D exploration adventure in **Blender + Godot 4 (4.4 / 4.5+)** inspired by the emotional core of ***A Short Hike***, ***Lil Gator Game***, ***The Legend of Zelda: The Wind Waker***, ***Natsu-Mon: 20th Century Summer Kid***, and ***Dordogne***.

### Emotional Taste Checklist
- **Safe Wonder:** The world feels huge, bright, colorful, and welcoming—like a summer afternoon when you were 9 years old and every hill, creek, and treehouse felt like an epic discovery.
- **Play Over Punishment:** No HP bars, no fall damage, no stamina lockout, no stressful timers. Movement itself is a toy.
- **Tactile & Toybox:** Props, collectibles, and UI feel like real childhood keepsakes—wooden dialogue plaques, taped Polaroid photos, shiny bottle caps, star stickers, and paper airplanes.

### Explicit Anti-Goals (NEVER Do These)
- **NO** PS1 horror, liminal dread, creepy fog, heavy CRT static/VHS glitches, or dark desaturated mud.
- **NO** black or pure neutral-grey shadows (`Color(0, 0, 0)` shading kills warmth). Always hue-shift shadows cool (sky-blue / soft lavender).
- **NO** default dark-mode sci-fi UI panels (`Color(0.1, 0.1, 0.1)` rectangles). All UI must look like warm paper, wood, or stickers.
- **NO** jittery camera/physics framerate caps. Even if character visuals use stylized stepped motion, `CharacterBody3D` movement and camera tracking MUST stay buttery **60+ FPS**.

---

## 2. Visual Reference Art (Inspect First)

Claude should visually inspect these 4 files in `reference_art/` whenever adjusting shaders, lighting, character proportions, or UI:
- `reference_art/option_b_storybook_3d.jpg` — **Default Visual Target ("Vibrant Storybook 3D"):** smooth stylized silhouettes, swirling turquoise cove water foam, painterly grass, golden pollen motes, `AgX` golden-hour bloom.
- `reference_art/option_a_pixel_sunlight.jpg` — **Alternate Mode ("Pixel Sunlight"):** optional `SubViewport` (`480x270` or `640x360`, `Nearest` upscaling) low-res handheld charm with crisp HUD layered on top.
- `reference_art/character_design_and_animation.jpg` — **Hero Proportions & Expression Sheet:** ~1:3.5 head-to-body ratio, red backpack + star keychain + teal scarf + yellow sneakers, `3x3` / `4x4` 2D UV-swap face grid, airplane-arms sprint, jump stretch, landing squash.
- `reference_art/color_theory_and_toybox_ui.jpg` — **Hue Shifting & Toybox UI:** side-by-side Flat vs. Hue-Shifted lighting, 60-30-10 summer color tokens, Polaroid/bottle-cap/sticker/wood UI language.

**Default Target:** Build for **Option B (Vibrant Storybook 3D)** set in a **Sunlit Coastal Treehouse Cove**, while keeping a clean `RetroViewportToggle` option for **Option A (Pixel Sunlight)** as documented in `docs/04_GODOT_SHADERS_AND_BLENDER_PIPELINE.md`.

---

## 3. Non-Negotiable Visual & Color Rules

Follow the **60–30–10 Summer Rule** and **Hue Shifting** across every material, light, and UI element:

| Role | Ratio | Colors / Hex Tokens | Usage |
| :--- | :--- | :--- | :--- |
| **Warm Daylight Foundations** | **60%** | Meadow `#95C474`, Sand Cream `#EFE0B8`, Sky `#7EC8F2`, Wood `#B57C4A` | Terrain, grass, architecture, sky |
| **Golden-Hour Sunlight & Haze** | **30%** | Amber Sun `#F2AE52`, Peach Cloud `#FFD3A8`, Horizon Mist `#FFE6B8` | `DirectionalLight3D`, sky horizon, `Fog` |
| **Luminous Cool Shadows** | *(in shading)* | Lavender Shadow `#9B8FD9`, Periwinkle `#7B8CDE` | Ambient bounce & shader shadow tint |
| **Toybox Hero & Reward Pops** | **10%** | Hero Red `#E8524A`, Scarf Teal `#37A69D`, Sunshine Yellow `#FFD646` | Player, collectibles, NPC focal accents |

- **Lighting (`WorldEnvironment`):** Always use **`AgX` tonemapping** (`Environment.TONE_MAPPER_AGX`), wide soft **`Glow`** (bloom levels 1–4 weighted smoothly, HDR threshold ~`0.85`), and sky-matched **`Fog`** so distant hills soften gently instead of cutting off harshly.
- **Shaders:** Use custom `light()` functions (`DIFFUSE_LIGHT`, `LIGHT_COLOR`, `ATTENUATION`) for cel/painterly surfaces that blend between warm sunlight and cool lavender/sky-blue shadows rather than black.

---

## 4. Character & Animation Taste

- **Proportions & Silhouette:** Chunky, huggable ~1:3.5 head-to-body ratio. Give the head/face **2x texel density** over the body in Blender.
- **2D UV-Swap Expressions (No Complex Facial Rigs):**
  - Separate `EyesMesh` / `MouthMesh` floating `+0.001` along vertex normals off the head.
  - Drive expression cells (`happy`, `blink`, `gasp`, `excited`, `wink`) via an integer `frame` uniform in an unshaded spatial shader keyed inside `AnimationPlayer`.
- **Bouncy Pose-to-Pose Style:**
  - Exaggerate anticipation before leaps, vertical stretch mid-jump, joyful **airplane-arms sprint**, and squash on landing.
  - Layer Godot 4.4/4.5 native **`SpringBoneSimulator3D`** onto the teal scarf, hair tufts, and backpack star keychain.
  - Layer **`LookAtModifier3D`** onto the neck/head so the hero naturally glances toward collectibles, butterflies, and friendly NPCs.
- **Blender Rigging & Export Rules:**
  - Separate `character.blend` (mesh + deform skeleton, `Use Rest Position`, rebuild shaders in Godot) from `animations.blend` (linked + Library Override armature exporting `Actions` into a Godot `AnimationLibrary`).
  - Keep control/IK bones marked **non-deform**, keep `Limb Segments = 1` on limbs (e.g., Rigify + Expy Kit *Rigify Game Friendly*), and export **Deformation Bones Only** as `.glb` (`+Y Up`).
  - Suffix looping actions with `-loop` or `-cycle` in Blender so Godot enables looping automatically on reimport.

---

## 5. Gameplay, Camera & Audio Architecture

- **Movement Toy (`CharacterBody3D`):**
  1. **Bouncy Run / Airplane Sprint** with squash/stretch tilt on turns.
  2. **Forgiving Jump + Double-Jump / Glide** (paper glider / umbrella / cape) with updrafts and zero fall damage.
  3. **Hill Slide / Tuck Roll** down grassy slopes with leaf/dust puffs.
- **Progression Loop:** Zero-stress **Childhood Scrapbook** (bottle caps, golden feathers, Polaroid snapshots, star stickers) + short 2-minute neighbor/animal favors + gentle Morning → Afternoon → Golden Hour → Firefly Dusk ambience.
- **Camera (`PhantomCamera3D`):** Wide, slightly elevated third-person framing that naturally keeps major landmarks (treehouse, lighthouse, bridges) in view. Cutscenes keyframe `PhantomCamera3D.priority` in `AnimationPlayer` for smooth storybook pans with soft DoF.
- **Audio:** Acoustic guitar, marimba, mellow electric piano, major-7th/9th warmth, ocean breeze, grass rustle, wooden footstep taps, and bouncy UI pops.

---

## 6. GDScript & Repo Conventions

- **Engine Target:** Godot **4.4+** (Forward+ renderer by default for `AgX`, `SpringBoneSimulator3D`, `LookAtModifier3D`, and `CompositorEffect`; keep shaders clean and commented).
- **Strict Typing Everywhere:** Use typed GDScript (`var speed: float = 6.5`, `@onready var ...`, typed signals, explicit return types `-> void`).
- **Scene Organization:**
  - `scenes/player/` (`player.tscn`, `player_controller.gd`, `face_expression_controller.gd`)
  - `scenes/world/` (`cove_hub.tscn`, `time_of_day_controller.gd`, `collectibles/`)
  - `scenes/ui/` (`scrapbook_ui.tscn`, `wooden_dialogue_box.tscn`, `hud.tscn`)
  - `shaders/` (`toon_hue_shifted.gdshader`, `water_foam_toon.gdshader`, `grass_wind.gdshader`, `face_uv_swap.gdshader`, `pixel_dither_post.gdshader`)
  - `blender/` (`character.blend`, `animations.blend`, `scripts/export_godot_glb.py`)
- **Reuse Shared Helpers:** Never duplicate tween bounce logic, palette constants, or audio play helpers—put shared palette/UI juice in `autoloads/` or `scripts/utils/`.

---

## 7. Deep-Dive Reference Docs

Read the relevant spec before implementing each subsystem:
- `docs/01_ART_AND_COLOR_BIBLE.md` — Hue shifting math, palette tokens, `WorldEnvironment` setup, `Ucupaint` painterly workflow, Toybox UI styling.
- `docs/02_CHARACTER_AND_ANIMATION_SPEC.md` — Hero proportions, Blender rigging/export pipeline, 2D UV-swap face sheet, `AnimationTree`, `SpringBoneSimulator3D`, `LookAtModifier3D`.
- `docs/03_GAMEPLAY_AND_CINEMATICS_SPEC.md` — Movement feel tuning values, Scrapbook loop, neighbor favors, time-of-day drift, `PhantomCamera3D` cutscenes, sound design.
- `docs/04_GODOT_SHADERS_AND_BLENDER_PIPELINE.md` — Production `.gdshader` implementations, `SubViewport` Pixel Sunlight toggle, and Blender `bpy` validation/export helper.
- `VERTICAL_SLICE_PROMPT.md` — Ready-to-run prompt to scaffold and build the playable vertical slice in one cohesive sequence.
