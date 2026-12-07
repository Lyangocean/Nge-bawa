# CLAUDE.md — Nge Bawa (Myanmar Childhood World)

Godot 4.7 (Mobile renderer, Android-first) + Blender 5.2. Budget is $0: free tools and free tiers only. Never buy subscriptions, credits or cloud GPU time without the team's explicit approval. Never use the Blender MCP's paid `generate_*` tools.

## Taste: the style kit, set in a Myanmar schoolyard

The art and animation rules come from the **Childhood Nostalgia style kit** in `Docs/StyleKit/`. Read it before touching shaders, lighting, characters or UI:
- `Docs/StyleKit/KIT_CLAUDE.md`: north star, anti-goals, 60-30-10 palette, animation taste
- `Docs/StyleKit/01..04_*.md`: colour bible, character/animation spec, gameplay tuning, shaders and pipeline
- `Docs/StyleKit/reference_art/*.jpg`: look at these images
- `GDD/kit_direction_proposal.md`: how the kit maps onto this game (setting, hero, systems, roadmap)

**Where this project differs from the kit:**
- **Setting:** the 2005–2015 Myanmar BEHS schoolyard and street from `GDD/`, not the kit's coastal cove. Keep the cultural details exactly as `GDD/storyboard_game_blueprint.md` section 5 gives them.
- **Hero:** the student in the white-and-green uniform, with a Shan bag, thanaka and flip-flops. The kit's red/teal/yellow 10% accents go on props: the Pathein parasol, the bag, bottle caps and stickers.
- **Character reference:** `Docs/StyleKit/reference_art/myanmar_schoolboy_design_sheet.webp` is the primary reference for the hero, and the kit hero sheet is for overall style only. Target about 3.2 heads (chin to top of skull, hair excluded). Model from the turnaround row. Its side view is correct, not mirrored: he faces screen-left, so we see his left side with the bag and pocket. Decisions, contract, plan and acceptance criteria are in `Docs/character_schoolboy.md`. Read it before any character work.
- **Renderer:** Mobile, not Forward+. Everything used so far (AgX, glow, fog, custom `light()`, instance uniforms, SkeletonModifier3D) works in Mobile. Don't add Forward+-only features.

## Engine facts (measured on Godot 4.7; the kit's sample shaders get these wrong)
- Godot multiplies `DIFFUSE_LIGHT` by `ALBEDO` **after** `light()`. Never multiply by `ALBEDO` inside `light()`.
- `LIGHT_COLOR` already includes `energy * PI`, so divide by `PI` for toon bands.
- glTF-Transform palette textures (64×4 px) must be sampled with `filter_nearest` (`shaders/toon_palette.gdshader`).

## Where things live (Game/)
- `autoloads/palette.gd` (`Palette`): every colour token plus the `pop()` tween. Don't hard-code colours anywhere else.
- `autoloads/scrapbook.gd` (`Scrapbook`): collection counts and the `item_collected` signal.
- `shaders/toon_core.gdshaderinc`: hue-shifted toon lighting, shared by `toon_textured`, `toon_palette`, `toon_foliage` and `grass_wind` (which defines `TOON_CUSTOM_SURFACE` to write its own vertex/fragment). `cloud_puff` is the unshaded sky-cloud shader.
- `scripts/world/toon_materials.gd`: converts Blender PBR materials to toon when the game loads (the Blender pipeline stays untouched).
- `scripts/world/storybook_environment.gd`: WorldEnvironment, sun and time-of-day phases, pollen and fireflies, and the drifting cloud ring (per-phase cloud colours).
- `scripts/world/grass_tufts.gd`: raycast-placed grass MultiMesh chunks (hidden past 42 m). `main.gd` builds one StaticBody of box, convex and merged-concave shapes for the world, never per-mesh trimesh.
- `scripts/player.gd`: movement toy, clip state (JumpStart, JumpAir, Glide, Land, HitchStart), the `Hitched` longyi blend shape and the SpringBoneSimulator3D chains (bag, tassels, cowlick). `scripts/player/` holds the face controller and the airplane-arms modifier.
- `Art/Scripts/build_character_and_walk.py` is the source of truth for the **current in-game** student until the remodel lands. It is being replaced; see `Docs/character_schoolboy.md`. It holds: the face overlay mesh (atlas cell 0 UVs), spring bones, the `Hitched` shape key and all clips. New clips must also be listed in `export_for_unity.py`. Clips ending in `-loop` loop in Godot, which strips the suffix.
- `scripts/ui/toybox_hud.gd`: paper-and-wood HUD, including the tappable Pixel Sunlight tag. `scripts/ui/touch_controls.gd` (`TouchControls`): floating thumbstick plus bottle-cap jump/sprint buttons, shown on touchscreens or with `--touch`.
- `autoloads/game_save.gd` (`GameSave`): settings (Pixel Sunlight "auto"/"on"/"off") and the found-item log, saved after every find or settings change. File I/O is in `scripts/save_file.gd` (`SaveFile`: versioned JSON, atomic write with `.bak`, migrations). `--verify`/`--screenshot` use a throwaway save.
- `tests/test_runner.gd`: headless unit tests (save round trip and `.bak` fallback, scrapbook data, every action bound on keyboard and gamepad with no clashes, the stick maths). Run: `godot --headless --path Game -s res://tests/test_runner.gd`. It exits 1 on failure; `-- --break` proves that.
- `.claude/skills/`: 26 Godot and game-design skills from gamedev-skills/awesome-gamedev-agent-skills (MIT, see `Docs/ThirdParty/`). Use `input-systems`, `save-systems`, `godot-gdscript-headless-testing`, `game-feel`, `godot-shaders` and the rest when working in those areas.

## Input
Read input through named actions only (`project.godot` `[input]`), never raw keys: `move_left/right/forward/back`, `jump`, `sprint`, `camera_left/right/up/down`, `next_phase`, `toggle_pixel`. Every action needs a keyboard and a gamepad binding (the tests check this). Touch presses the same actions through `Input.action_press`.

## Workflow rules (team-approved)
- Understand → analyse → plan → **wait for approval** → implement in scope → verify → report. Don't advance a major phase without approval.
- For visual work, render and inspect before claiming anything. Compare against the reference, not against the last version. Say plainly when something is unverified or unfinished.
- After two failed attempts with the same technique, stop and propose a different one. Don't tweak the same method a third time.
- The team is AI-first: AI does modelling, animation, code and technical work; the team does creative direction, references, decisions, testing and approval. Character pipeline (approved option B): free image-to-3D generates the form (TRELLIS.2 first, Meshy free as comparison, Hunyuan3D only as an experimental benchmark), then Blender scripts clean it, fit a designed-topology template, UV it, colour it and rig it to our skeleton. Retopology, rigging and animation wait until the team approves the generated look. Name any manual step, why automation can't do it, and how long it takes.
- The SDF/primitive blockout method is retired for character art. Cloth simulation is experimental.
- Generated SVG is for technical guides only, never the artistic reference.
- Don't use lighting, shaders or mesh density to hide weak assets. Avoid unnecessary full rebuilds and repeated near-identical renders.

## Rules
- Strict typed GDScript (`-> void`, typed vars, typed arrays and dictionaries).
- Physics and camera stay smooth at 60+ fps (physics interpolation is on). Squash/stretch, lean and poses are visual only.
- No fall damage, no HP, no stress timers. Shadows are lavender, never black. UI is paper and wood, never dark panels.
- After changes, run `Tools/build_assets.ps1 -SkipBlender` (import, unit tests, verify), or headless `-- --verify` (exits 1 and prints `result=FAIL` if a check fails). To look at the game: `-- --screenshot out.png [--phase 0-3] [--pixel] [--glide] [--sprint] [--sky [yaw]] [--front --face 0-8] [--touch]`.
