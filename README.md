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

On Windows (no Python needed), run from the repo root, then open `http://127.0.0.1:8420/PlayablePrototype/`:

```powershell
npx http-server -p 8420 -a 127.0.0.1 -c-1
```

Or serve statically with Python and open `http://127.0.0.1:8420/PlayablePrototype/`:

```bash
python3 -m http.server 8420 --bind 127.0.0.1
```

---

## Godot Game Project (`Game/`)

The real game lives in `Game/` (**Godot 4.7**, Mobile renderer, Android-first).

- `scenes/main.tscn` + `scripts/main.gd`: loads the schoolyard world, warm sun, the walking student and a Burmese text line.
- `scripts/player.gd`: the movement toy: walk, airplane-arms sprint, forgiving jump, Pathein-parasol glide (Space again mid-air), squash/stretch, UV-swap face and head glance.
- Storybook look from the style kit (`Docs/StyleKit/`, rules in `CLAUDE.md`): AgX, hue-shifted toon shaders, time of day (**T**), Pixel Sunlight mode (**P**), bottle caps and a paper-and-wood HUD. Direction and roadmap: `GDD/kit_direction_proposal.md`.
- `assets/art/*.glb`: phone-sized copies of the Blender exports (≈2.7 MB instead of 20 MB).
- `assets/fonts/NotoSansMyanmar-Variable.ttf`: Myanmar Unicode font (OFL). Godot shapes Burmese with HarfBuzz out of the box.

Open it with Godot 4.7 → **Import** → `Game/project.godot`, then press **F5**.

---

## Art Pipeline: Blender → Godot (one command, Windows)

After changing anything in Blender, run from the repo root:

```powershell
powershell -ExecutionPolicy Bypass -File Tools\build_assets.ps1
```

It (1) exports the `.blend` with Blender 5.2 LTS, (2) compresses the GLBs with glTF-Transform (WebP textures, ≤1024 px; GPU-instancing/merging stay **off** because Godot can't draw `EXT_mesh_gpu_instancing` and gameplay code finds objects by their Blender names), (3) re-imports in Godot and (4) runs an automatic check (player lands, walks 4.4 m/s, walk animation plays, Burmese glyphs present). `-SkipBlender` reuses existing exports.

Build scripts locate the project from the open `.blend`, so they also work from Blender's Text Editor and the Blender MCP (`NGE_BAWA_ROOT` overrides).

### Android test build

```powershell
& "$env:LOCALAPPDATA\Microsoft\WinGet\Packages\GodotEngine.GodotEngine_Microsoft.Winget.Source_8wekyb3d8bbwe\Godot_v4.7.2-stable_win64_console.exe" --headless --path Game --export-debug Android Builds\Android\nge_bawa_debug.apk
```

`Builds/` is git-ignored. The debug build is signed with Godot's debug key; a Play Store release needs its own release keystore (never commit it).

---

## Workstation Setup (Windows, as installed)

| Tool | Version | Where |
|---|---|---|
| Blender (project version) | 5.2.5 LTS, portable | `C:\Tools\blender-5.2.5-windows-x64\` |
| Blender (also present) | 5.3.0 | `C:\Program Files\Blender Foundation\Blender 5.3\` |
| Godot | 4.7.2 + export templates | winget package folder |
| glTF-Transform CLI | 4.5.1 | `npm install -g @gltf-transform/cli` |
| uv (runs Blender MCP) | via winget | Python 3.12 managed by uv |
| JDK | Temurin 17 | `C:\Program Files\Eclipse Adoptium\` (`JAVA_HOME`) |
| Android SDK | platform-tools, build-tools 35.0.1, platform 35, NDK r28b, CMake 3.10.2 | `%LOCALAPPDATA%\Android\Sdk` (`ANDROID_HOME`) |
| GitHub CLI | via winget | `gh auth login` to sign in |

### MCP servers (Claude Code, user scope in `~/.claude.json`)

- **blender**: `uvx --python 3.12 mcp-for-blender` → Blender add-on *MCP for Blender* on `localhost:9876` (auto-starts when Blender opens; sidebar **N → MCP for Blender**). Poly Haven (free, CC0) is on. Paid AI generators (Hyper3D, Hunyuan3D, Tripo, Meshy) are off by design: models are built in Blender. If a free Sketchfab token is ever added, it goes in **Edit → Preferences → Add-ons → MCP for Blender** (stored in your Blender profile, never in the repo).
- **godot**: `npx @coding-solo/godot-mcp@0.1.1` with `GODOT_PATH` set to the Godot console exe. Launch/run the project, read debug output, create scenes and nodes.

> Java tip: if an Android/Java tool fails with *"Unable to establish loopback connection"*, set `JAVA_TOOL_OPTIONS=-Djdk.net.unixdomain.tmpdir=C:\Tools\jtmp`.

---

## Upload to GitHub

The repo is initialised on `main` (`.gitattributes` keeps scripts LF and marks `.blend/.glb/.png` binary). After `gh auth login`:

```powershell
gh repo create myanmar-childhood-world --private --source . --push
```
