# 01 — Art & Color Bible ("Sun-Bleached Storybook + Toybox Pop")

> Visual references: `reference_art/color_theory_and_toybox_ui.jpg`, `reference_art/option_b_storybook_3d.jpg`, and `reference_art/option_a_pixel_sunlight.jpg`.

---

## 1. The Core Color Rule: Hue Shifting (Never Shade with Black/White)

Shading a base color by multiplying black or overlaying 30% black/white creates lifeless grey ramps and kills the warmth of childhood sunlight. Following **Brandon James Greer's** daylight hue-shifting rule, always shift all three HSB channels together:

- **Highlights (Moving Toward Sunlit Warmth):**
  - Shift **Hue** toward **Warm Yellow** (e.g., Red → Coral/Orange → Honey Yellow; Grass Green → Chartreuse/Sunlight Yellow; Teal → Seafoam).
  - **Increase Brightness**, and **slightly decrease Saturation** at peak bloom highlights so surfaces glow softly rather than turning neon.
- **Shadows (Moving Toward Cool Sky Bounce):**
  - Shift **Hue** toward **Cool Sky-Blue / Periwinkle / Soft Lavender** (complementary to warm sun).
  - **Decrease Brightness**, and **keep or slightly increase Saturation** so shadows look rich, luminous, and dreamy—never muddy grey or pitch black.

---

## 2. The 60–30–10 Summer Color Tokens

Use a centralized palette resource or autoload (`Palette.gd`) so UI, shaders, lighting, and props stay 100% cohesive:

| Group | Token Name | Hex | Linear/Usage Notes |
| :--- | :--- | :--- | :--- |
| **60% Foundations** | `MEADOW_BASE` | `#95C474` | Primary sunlit grass |
| **60% Foundations** | `MEADOW_SUN` | `#CBE07E` | Warm wind-swept grass tips |
| **60% Foundations** | `SAND_CREAM` | `#EFE0B8` | Dirt paths, sandy coves, notebook paper |
| **60% Foundations** | `SKY_ZENITH` | `#6EBDF0` | Crisp daytime sky dome |
| **60% Foundations** | `WOOD_WARM` | `#B57C4A` | Bridges, docks, treehouse planks |
| **30% Golden Hour** | `SUN_AMBER` | `#F2AE52` | Primary `DirectionalLight3D` tint (afternoon) |
| **30% Golden Hour** | `PEACH_HAZE` | `#FFD3A8` | Horizon clouds & dusk transition |
| **30% Golden Hour** | `SHADOW_LAVENDER` | `#8E84D6` | Shader shadow tint & ambient sky bounce |
| **30% Golden Hour** | `WATER_SHALLOW` | `#4EE0D6` | Turquoise cove shallows |
| **30% Golden Hour** | `WATER_DEEP` | `#1C79AD` | Deeper ocean gradient |
| **10% Toybox Accents** | `HERO_RED` | `#E8524A` | Backpack, mailbox, buoy pops |
| **10% Toybox Accents** | `SCARF_TEAL` | `#37A69D` | Flowing hero scarf, awnings |
| **10% Toybox Accents** | `SUNSHINE_YELLOW` | `#FFD646` | Sneakers, star stickers, collectible shine |

---

## 3. Lighting & `WorldEnvironment` Recipe (Godot 4.4+)

### Sun (`DirectionalLight3D`)
- **Angle:** Low-to-mid afternoon sun (`rotation_degrees.x` around `-28°` to `-38°`) so trees, bridges, and the hero cast long, warm, readable shadows across paths.
- **Color:** Warm honey-amber (`#FFE0AD` afternoon → `#FFB56B` golden hour).
- **Energy:** `1.35` to `1.8` (paired with `AgX` tonemapping so bright highlights stay golden without clipping to harsh white/magenta).
- **Shadow Blur / Softness:** Soft directional shadows; avoid razor-sharp sterile shadow edges.

### `WorldEnvironment` (`Environment` Resource)
- **Tonemap:** `Environment.TONE_MAPPER_AGX` (`exposure` ~`1.0`, `white` ~`1.0`–`1.2`).
- **Sky:** Procedural or custom gradient sky (`SKY_ZENITH` top → `PEACH_HAZE` / `#FFF0CC` horizon) with soft stylized clouds.
- **Ambient Light:** `AMBIENT_SOURCE_COLOR` using soft periwinkle-lavender (`#9AA6E8`, energy `0.45`–`0.65`) so unlit backsides stay colorful and inviting.
- **Glow (Bloom):**
  - `glow_enabled = true`
  - Enable broad soft spread across levels `1` through `4` (favoring levels `2–4` for a hazy storybook halo rather than tight sci-fi neon).
  - `glow_hdr_threshold = 0.85`, `glow_intensity = 0.65`, `glow_strength = 0.85`, `glow_blend_mode = GLOW_BLEND_MODE_SOFTLIGHT` (or `SCREEN` lightly tuned).
- **Distance Fog:**
  - Enable gentle `fog_enabled = true` tinted to match the warm horizon (`#FFE9C6` or `#CFEFFF` at noon), beginning comfortably past mid-ground (`fog_depth_begin = 35.0`, `fog_depth_end = 160.0`) so distant islands and mountains dissolve into sunny atmosphere.

---

## 4. Blender Texture Painting Rules (Anti-Airbrush Craft)

Following **SouthernShotty** and **Thomas Potter**:
1. **Kill the Soft Airbrush Look:** Duplicate `Paint Hard`, flatten its `Falloff` curve, and assign a procedural `Clouds` + clamped `ColorRamp` (or paper/canvas grunge map) into **Texture Mask** with `Random` angle mapping. This gives wood, fabric, grass, and hats organic hand-painted tactility.
2. **Use Ucupaint Layer Stacks:** Organize textures in Blender with **Ucupaint**:
   - Layer 1: Flat 60/30/10 base color.
   - Layer 2: `Multiply` hue-shifted cool shadow gradient / subtle AO grounding (especially under collars, hat brims, shoes).
   - Layer 3: Warm top-down highlight brush pass.
   - Layer 4: Crisp decals (stitches, patches, wood grain, flower petals), baked down cleanly to albedo (and optional subtle painted normal map).
3. **Texel Density & Filtering:**
   - For **Option B (Vibrant Storybook 3D):** `512x512` textures (`1024x1024` max for hero/treehouse atlas), give the hero head/face **2x texel density** over the body (`UniV` addon), preview in Blender with Viewport Shading set to `Flat` + `Texture` so colors carry the image before lighting.
   - For **Option A (Pixel Sunlight):** `128x128` or `256x256` textures with **Nearest / Closest** interpolation in both Blender Image Editor and Godot Import settings (disable Mipmaps if wanting sharp pixels).

---

## 5. Tactile Toybox & Scrapbook UI Rules

- **Materiality Over Flat Rectangles:** Every UI panel should resemble paper, wood, Polaroid prints, enamel pins, or painted cardboard:
  - **Dialogue Box:** Rounded warm cream paper card inside a thick `WOOD_WARM` (`#B57C4A`) bezel with subtle inner highlight and leaf/acorn corner ornament.
  - **Scrapbook / Inventory:** Cream notebook grid (`#FFF9EB`) with masking-tape strips, Polaroid snapshot frames (with slight `±2°` playful tilt), metallic bottle-cap counters, and puffy star stickers.
- **UI Motion ("Juicy Pop"):**
  - Animate popups with `Tween.TRANS_BACK` + `Tween.EASE_OUT` scale overshoot (`0.8 -> 1.06 -> 1.0`).
  - Keep HUD ultra-minimal during exploration (small top-left bottle-cap/feather counter + optional top-right Polaroid icon); hide counters smoothly when idle or in cutscenes.
