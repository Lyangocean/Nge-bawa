# Myanmar Childhood World (3D Storyboard Game)

A **100% single-player, offline-first 3D Storyboard Adventure Game** set in a nostalgic Myanmar schoolyard (`2005–2015` era), pairing a stylized 3D campus and walking student character with playable illustrated comic-panel story beats and traditional Myanmar childhood games.

---

## Project Structure

- `GDD/storyboard_game_blueprint.md` — Full single-player storyboard design, 5-chapter school-year arc, side-quest & neighborhood activity catalog, cultural verification reference, and production checklist.
- `GDD/art_style_and_open_world_study.md` — Deep-dive art-style research (`Crisp Painterly Ghibli × Bully Open-World`), grain calibration, and Myanmar colonial-school/town localization study.
- `PlayablePrototype/` — 100% offline playable 3D WebGL game built directly from `Art/Exports/*.glb` (`index.html`, `game.js`, `style.css`, vendored Three.js, `run_game.sh`). Walk/sprint across the 4 districts, climb to the 2nd-floor veranda, kick the football into goals, ring the iron school bell, play *Gaw Li* / *Shun Khwet Pauk*, buy snacks at *Mone Zay Tan*, and visit the teashop & comic stall!
- `Art/Blender/myanmar_schoolyard_world.blend` — Live Blender 5.2+ scene featuring the *Bully*-scale `110m × 92m` 4-district Myanmar open world (2-story BEHS school + clock tower + staircases, green `22m × 29m` football stadium + brick grandstand, Banyan traditional games grove, brick perimeter gatehouse, *Mone Zay Tan*, teashop `ရွှေသဇင် လက်ဖက်ရည်ဆိုင်`, comic rental `မိုးသောက်ပန်း`, neighborhood shophouses, stone creek bridge, and rigged walking student character).
- `Art/Scripts/render_burmese_signs.swift` & `Art/Scripts/generate_textures.py` — CoreText Unicode Burmese sign renderer and 3×3 periodic seamless painterly PNG texture generator.
- `Art/Scripts/build_world.py` — Procedural Blender builder script for the 4-district schoolyard & town open world.
- `Art/Scripts/build_character_and_walk.py` — Procedural Blender script that models, deterministically weights, rigs, and animates the Myanmar student (`အဖြူအစိမ်း`, *thanaka* cheek patches, woven Shan bag, rubber flip-flops) with a cyclic 32-frame walk (`Student_WalkCycle`), idle pose (`Student_Idle`), and courtyard stroll.
- `Art/Scripts/export_for_unity.py` — Headless Blender script that exports clean Unity/WebGL-ready `.glb` and `.fbx` files with emerald Principled BSDF foliage conversion and `(0,0,0)` in-place character rig.
- `Art/Exports/` — Ready-to-import `myanmar_schoolyard_env.{glb,fbx}` and `myanmar_student_walk.{glb,fbx}`.
- `Art/Renders/` — Multi-district preview renders (`01_school_quad_hero.png` through `04_town_teashop_comic.png`).
- `Unity/Scripts/ThirdPersonStudentWalker.cs` — Mobile joystick + keyboard `CharacterController` movement script.
- `Unity/README_UNITY_SETUP.md` — Unity 6 import guide, HarfBuzz Burmese script rendering setup (`မြန်မာစာ`), and Android/Play Store checks.

---

## Play Immediately in Your Browser (Zero Dependencies)

Run the offline launcher script from the repository root:

```bash
./PlayablePrototype/run_game.sh
```

Or serve statically with Python and open `http://127.0.0.1:8420/PlayablePrototype/`:

```bash
python3 -m http.server 8420 --bind 127.0.0.1
```

---

## Preview or Rebuild in Blender

1. Open `Art/Blender/myanmar_schoolyard_world.blend` in **Blender 5.2+**.
2. Press **Spacebar** in the 3D Viewport to watch the student walk across the courtyard.
3. To regenerate exports for Unity after editing scripts:

```bash
/Applications/Blender.app/Contents/MacOS/Blender --background \
  Art/Blender/myanmar_schoolyard_world.blend \
  --python Art/Scripts/export_for_unity.py
```

---

## Upload to GitHub

This repository is pre-configured with `.gitignore` and an initial commit. Create an empty repository on GitHub (without README/.gitignore), then run:

```bash
git branch -M main
git remote add origin https://github.com/<your-username>/myanmar-childhood-world.git
git push -u origin main
```
