# 02 — Character Design, Rigging & Animation Spec

> Visual reference: `reference_art/character_design_and_animation.jpg`.

---

## 1. Hero Character Design & Proportions

- **Project override (2026-12-06):** Nge Bawa targets about **3.2 heads** (chin to top of skull, hair excluded), following `reference_art/myanmar_schoolboy_design_sheet.webp`. See `Docs/character_schoolboy.md`. The kit's original text follows.
- **Proportions:** Classic nostalgic Nintendo / GameCube toybox appeal at roughly **1:3.5 head-to-body ratio**—oversized expressive head, rounded silhouette, sturdy legs, slightly chunky hands and sneakers so poses read crisply at distance or in low-res viewports.
- **Iconic Silhouette Props (Built for Secondary Motion):**
  - **Flowing Teal Scarf** (`SCARF_TEAL` `#37A69D`): 3–5 bone chain trailing behind jumps, glides, and ocean breeze.
  - **Red Backpack + Dangling Star Keychain** (`HERO_RED` `#E8524A` + `SUNSHINE_YELLOW` `#FFD646`): Instant focal contrast against green grass and blue sea; keychain dangles via spring bones.
  - **Floppy Straw/Sun Hat or Messy Hair Tufts:** Optional toggleable hat collectible!
- **Topology & Budget:**
  - *Option B (Vibrant Storybook 3D):* ~**2,500–5,500 triangles** total. Clean edge loops on limbs/knees/elbows, simplified 4-to-8-vertex mitten/stylized hands (like Thomas Potter's PS2 topology), clothing duplicated cleanly from body (`Shift+D`, `P`, `Alt+S`).
  - *Option A (Pixel Sunlight):* ~**500–1,500 triangles** with clean simplified limbs.

---

## 2. 2D UV-Swap Facial Expressions (No Heavy Face Rig)

Instead of complex facial bones or dozens of shape keys, replicate the expressive *Wind Waker* / PS2 UV-swap technique:

1. **Blender Geometry Setup:**
   - Duplicate the front face area where eyes/mouth sit (`Shift+D` -> `P` separate) into `EyesMesh` and `MouthMesh` (or combined `FaceOverlayMesh`), and nudge vertices **`+0.001` along vertex normals** so there is zero z-fighting with the head skin.
   - Use a **`3x3` or `4x4` transparent PNG atlas** (e.g., `face_atlas.png` with `Filter = Nearest` for crisp cartoon linework).
   - Unwrap `FaceOverlayMesh` UVs cleanly onto **Cell 0** (top-left `(0.0, 0.0)` to `(1.0/cols, 1.0/rows)`).
2. **Recommended `3x3` Expression Atlas Slots (0–8):**
   - `0`: Happy neutral smile
   - `1`: Cozy `^_^` cat-smile
   - `2`: Peaceful blink (eyes closed)
   - `3`: Big open laugh `:D`
   - `4`: Surprised / amazed `:O`
   - `5`: Playful wink `;D`
   - `6`: Determined / sneaky squint
   - `7`: Starry-eyed awe `★_★` (for finding rare treasures!)
   - `8`: Blissful big grin (gliding / sliding)
3. **Godot Runtime Control (`face_expression_controller.gd`):**
   - Automatic natural **blink timer** (`randf_range(2.4, 4.8)` seconds -> flashes frame `2` for `0.11s`, only when not overridden by an emote).
   - Automatic emote triggers: `Jump` -> `3` or `4`, `Glide` -> `8`, `Collect` -> `7` for `1.2s`, `Talk` -> alternates `0` & `3`.

---

## 3. The "Bouncy + Responsive" Animation Style

### Keyframe Principles (Blender)
- **Pose-to-Pose Silhouette First:** Every action needs unmistakable readability from behind and from a 3/4 camera angle.
- **Exaggerated Anticipation & Squash-and-Stretch:**
  - **Idle (`idle-loop`):** Gentle chest breath, subtle weight shift, playful toe tap after ~6 seconds (`idle_fidget-loop`).
  - **Walk / Jog (`walk-loop`, `run-loop`):** Peppy bounce in the pelvis (`Z` in Blender / `Y` in Godot); faster sprint transitions into **airplane-arms run** (arms wide out, body leaning happily forward!).
  - **Jump (`jump_start`, `jump_air-loop`, `land_squash`):** Quick `3–4` frame crouch anticipation, stretched upward leap pose, joyful cycling kicks mid-air, pronounced landing squash that rebounds fast so movement never feels sluggish.
  - **Glide (`glide-loop`):** Both hands gripping umbrella/glider overhead, legs tucked/swinging cheerfully.
  - **Hill Slide (`slide-loop`):** Seated/surfing pose with one hand trailing and happy grin.
  - **Interact / Wave (`wave`, `pickup`):** Cheerful full-body hop + two-hand hold-up pose (classic *Zelda* discovery lift!).

### Decoupled Timing Rule (Crucial!)
- **Physics & Camera ALWAYS run at 60+ FPS** (`CharacterBody3D` velocity, turning, coyote time, jump buffering).
- If you want a tactile storybook/handheld feel, you may optionally step **only the visual skeleton/animation evaluation** (e.g., `18–24 fps` pose stepping) while keeping root motion and camera rotation silky smooth—never cap `Engine.max_fps`.

---

## 4. Blender Rigging & Godot 4 Export Pipeline

Follow **CoderNunk's** and **Stark Crafts'** game-ready standards so re-exports never break Godot scenes:

1. **Rig Structure:**
   - Either use **Rigify + Expy Kit** (`Limb Segments = 1` on upper arms/thighs so no split twist bones break game retargeting, then *Rigify Game Friendly* to nest all deform bones under a single `root` bone) OR build a clean custom deform skeleton with non-deforming **IK/FK** control bones.
   - **Rule:** Mark ALL IK targets, pole vectors, and UI widgets with **`Deform = OFF`**.
   - Ensure `Ctrl + A` **Apply All Transforms** on mesh + armature (`+Y` up after glTF export, character facing `-Y` in Blender so Godot faces `-Z` or consistent forward vector).
2. **Two-File Separation:**
   - `blender/character.blend`: Model + clean Deform Rig (`Use Rest Position` enabled on export, **no materials exported**—build stylized shaders in Godot, **no animations**). Export via preset `character` -> `assets/models/hero/hero.glb`.
   - `blender/animations.blend`: Linked Armature (`Library Override -> Make -> Selected & Content`). Author all actions here with **`-loop`** or **`-cycle`** suffixes (`idle-loop`, `run-loop`, `glide-loop`, `slide-loop`). Export Armature-only Actions -> `assets/animations/hero_anims.glb` imported in Godot as **`AnimationLibrary`**.

---

## 5. Godot 4.4 / 4.5 Scene & Procedural Polish

Build `scenes/player/player.tscn` around this node hierarchy:

```text
Player (CharacterBody3D) [player_controller.gd]
├── CollisionShape3D (CapsuleShape3D)
├── VisualRoot (Node3D)               # Applies procedural lean/squash-stretch scale independently of collider
│   ├── HeroModel (instanced hero.glb)
│   │   └── Skeleton3D
│   │       ├── SpringBoneSimulator3D   # Chain 1: Scarf_01..04 | Chain 2: Keychain_01..02 | Chain 3: Hair/Hat
│   │       └── LookAtModifier3D        # Neck/Head bone softly tracks nearest InterestPoint / NPC / Collectible
│   ├── GliderProp (Node3D, hidden unless gliding)
│   └── AnimationPlayer                 # Loads hero_anims.glb AnimationLibrary + face_expressions track
├── AnimationTree                       # Root: AnimationNodeStateMachine (Locomotion BlendSpace1D/2D <-> Jump/Glide/Slide)
├── FaceExpressionController (Node)     # Auto-blink + emote priority override
└── FootstepDustParticles (GPUParticles3D)
```

- **`SpringBoneSimulator3D` Tuning:** Keep stiffness moderate (`0.25–0.45`), drag/damping high enough (`0.4–0.6`) so the scarf and keychain bounce cheerfully without jittering wildly, and add a `SpringBoneCollisionSphere3D` inside the torso/backpack so the scarf drapes cleanly over the backpack instead of clipping inside it!
- **`LookAtModifier3D` Tuning:** Clamp max yaw (`±45°`) and pitch (`±25°`) with smooth interpolation duration (`0.25s`) so head glances feel gentle and natural.
