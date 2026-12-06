# Myanmar Childhood World (3D Storyboard Game)

A **100% single-player, offline-first 3D Storyboard Adventure Game** set in a nostalgic Myanmar schoolyard (`2005–2015` era), pairing a stylized 3D campus and walking student character with playable illustrated comic-panel story beats and traditional Myanmar childhood games.

---

## Project Structure

- `GDD/storyboard_game_blueprint.md` — Full single-player storyboard design, 5-chapter school-year arc, side-quest & neighborhood activity catalog, cultural verification reference, and production checklist.
- `Art/Blender/myanmar_schoolyard_world.blend` — Live Blender 5.2+ scene featuring the Myanmar Basic Education school building (`အဖြူအစိမ်း` / green & cream walls, corrugated zinc roof, hanging iron bell `သံချောင်း`), morning flagpole, shaded Banyan tree (`ညောင်ပင်`), *Gaw Li* marbles circle, *Gyin* top, Red-Clay *Shun Khwet Pauk* mud-pop patch (`မြေနီ`), *Htote See Toe* chalk grid court, *Mone Zay Tan* snack stall, and the rigged walking student character.
- `Art/Scripts/build_world.py` — Procedural Blender builder script for the 3D schoolyard world.
- `Art/Scripts/build_character_and_walk.py` — Procedural Blender script that models, deterministically weights, rigs, and animates the Myanmar student (`အဖြူအစိမ်း`, *thanaka* cheek patches, woven Shan bag, rubber flip-flops) with a cyclic 32-frame walk (`Student_WalkCycle`), idle pose (`Student_Idle`), and courtyard stroll.
- `Art/Scripts/export_for_unity.py` — Headless Blender script that exports clean Unity-ready `.glb` and `.fbx` files with the character reset to `(0,0,0)` in-place.
- `Art/Exports/` — Ready-to-import `myanmar_schoolyard_env.{glb,fbx}` and `myanmar_student_walk.{glb,fbx}`.
- `Unity/Scripts/ThirdPersonStudentWalker.cs` — Mobile joystick + keyboard `CharacterController` movement script.
- `Unity/README_UNITY_SETUP.md` — Unity 6 import guide, HarfBuzz Burmese script rendering setup (`မြန်မာစာ`), and Android/Play Store checks.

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
