# Ready-to-Paste Claude Kickoff Prompt (`VERTICAL_SLICE_PROMPT.md`)

Copy and paste the prompt below into Claude Code inside your Godot 4 project root (after copying `CLAUDE.md`, `docs/`, and `reference_art/` into that project root):

---

```text
Read CLAUDE.md, all files in docs/, and visually inspect all 4 images in reference_art/ before writing any code.

Let's build a playable Godot 4.4+ vertical slice of "The Endless Golden Afternoon" following our exact taste, color theory, animation style, and architecture rules:

1. Project Setup & Palette Autoload:
   - Create `autoloads/palette.gd` with the 60-30-10 color tokens and bouncy UI tween helpers.
   - Configure a `WorldEnvironment` with `AgX` tonemapping, wide warm `Glow` (bloom), sky-tinted horizon `Fog`, and a warm afternoon `DirectionalLight3D` (hue-shifted cool lavender ambient shadow bounce—no grey/black shadows).
   - Support an optional `PixelSunlightToggle` using a `SubViewportContainer` (`Nearest`, `480x270` / `640x360`) + `shaders/pixel_dither_post.gdshader`, defaulting to **Option B (Vibrant Storybook 3D)**.

2. Core Shaders (`shaders/`):
   - `toon_hue_shifted.gdshader` (warm sun highlights + cool lavender shadows + rim light)
   - `water_foam_toon.gdshader` (turquoise cove gradient + shoreline foam + gentle surface ripple)
   - `grass_wind.gdshader` (breezy vertex sway + hue-shifted shading)
   - `face_uv_swap.gdshader` (2D eye/mouth grid shader with integer `frame` uniform)

3. Joyful Player Character (`scenes/player/`):
   - Build `player_controller.gd` (`CharacterBody3D`) with:
     - Bouncy run / sprint (airplane-arms threshold), forgiving coyote time + jump buffer, zero-damage paper-glider double jump + updraft lift, and grassy hill slide.
     - Procedural squash-and-stretch on `VisualRoot` for jump launch, landing squash, and banking into turns.
     - `FaceExpressionController` with natural auto-blinking and emote overrides (`happy`, `gasp`, `starry_eyed`, `glide_grin`).
     - Ready hooks for `AnimationTree` (`AnimationNodeStateMachine`), `SpringBoneSimulator3D` (scarf & keychain), and `LookAtModifier3D` (glancing at nearby collectibles/NPCs), with a clean procedural capsule/toy-kid placeholder mesh + scarf rig if `.glb` models aren't imported yet.

4. Sunlit Coastal Treehouse Cove Hub (`scenes/world/cove_hub.tscn`):
   - Build a small playable golden-hour island cove with a sandy beach, turquoise water plane, wooden bridge, hillside path, treehouse lookout landmark, thermal updraft zone, 10 collectible shiny bottle caps, 3 golden feathers, 1 Polaroid overlook, a musical chalk hopscotch strip, and 1 friendly NPC with a 2-minute lost-kite favor.
   - Add drifting golden pollen/firefly particles and smooth `TimeOfDayController` mood progression.

5. Tactile Toybox UI & Camera (`scenes/ui/`):
   - Minimal HUD (bottle-cap & feather counters with bouncy pop animation).
   - Wooden plaque dialogue box + Polaroid Scrapbook overlay (`Tab` / `B`).
   - Smooth wide-angle third-person follow camera + scenic overlook camera pan (using `PhantomCamera3D` if installed, or a clean priority camera rig fallback with zero errors).

After generating files, list what you built, confirm zero GDScript/shader parse errors, and tell me how to test each mechanic in the cove!
```
