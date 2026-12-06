# Unity 6 Integration & Verification Guide

Use this checklist when opening the Blender exports inside Unity 6.

## 1. Importing the 3D World & Walking Character
1. Copy `Art/Exports/myanmar_schoolyard_env.fbx` (or `.glb` via glTFast) into `Assets/Art/Environment/`.
   - In the FBX **Model** tab: check **Generate Colliders** (or add box colliders for the school building, veranda steps, flagpole base, banyan trunk, and perimeter fence).
2. Copy `Art/Exports/myanmar_student_walk.fbx` into `Assets/Art/Character/`.
   - **Rig Tab:** Set Animation Type to **Generic** (or **Humanoid** if remapping onto other characters later — Generic plays `Student_WalkCycle` and `Student_Idle` out of the box with zero retargeting distortion).
   - **Animation Tab:** Ensure **Loop Time** is checked on `Student_WalkCycle` (`frames 1–33`) and `Student_Idle`.
3. Attach `CharacterController` (`Height = 1.28`, `Radius = 0.24`, `Center = (0, 0.64, 0)`) and `Unity/Scripts/ThirdPersonStudentWalker.cs` onto the character root.
4. Create an Animator Controller with a float parameter `Speed` blending between `Student_Idle` (`Speed < 0.1`) and `Student_WalkCycle` (`Speed >= 0.1`).

## 2. Mandatory Burmese Unicode (`မြန်မာစာ`) UI Verification (Week 1 Check)
- Standard TextMeshPro does **not** perform OpenType shaping for Burmese consonants, stacked subjoined letters, or vowel reordering.
- Use **Unity 6 UI Toolkit + Advanced Text Generator (ATG)** (backed natively by HarfBuzz + ICU + FreeType):
  1. `Edit > Project Settings > UI Toolkit` → check **Enable Advanced Text Generator**.
  2. Import a dynamic `.ttf`/`.otf` Unicode font (**Noto Sans Myanmar** or **Pyidaungsu**).
  3. Set `-unity-text-generator: advanced;` in your USS or `Text Generator Type = Advanced` in UI Builder.
  4. Test actual stacked Burmese strings (e.g. `မြန်မာ့ရိုးရာ ကစားနည်းများ`, `ရွှံ့ခွက်ပေါက်`, `ကျောင်းကောင်စီ`) on a real mid-range Android phone (3–4 GB RAM) before authoring chapters.
  5. Store all text strictly in **Myanmar Unicode** (never legacy Zawgyi).

## 3. Target Android & Offline Compliance Checklist
- **Minimum/Target:** Android 11+ (3–4 GB RAM test device), APK/AAB size kept lean (`~150–250 MB`).
- **Offline Storage:** Local JSON save slots in `Application.persistentDataPath` (zero backend server required).
- **Store KYC Alignment:** Ensure the Google Play Developer account's legal owner ID, Payments Profile country, and bank account match one supported jurisdiction cleanly to avoid automated verification suspensions.

## 4. Matching the Style-4 Pixar Tactile Feature-Film Look in Unity (URP)
To preserve the warm golden-hour Blender Style-4 look inside the playable mobile game:
- **Lighting:** Use a single warm Directional Sun (`#FFDCA0`, ~24° elevation for rich long shadows) + cool sky-warm ground Hemisphere ambient + `ACES` Tonemapping.
- **Materials & Foliage:** Ensure `Foliage_Leaf*` and `Foliage_Bougainvillea` use **Alpha Clipping (`0.45`, Double-Sided)** with `BaseColor + Normal + Roughness` maps preserved, and `CandyJar_Glass` uses `Transparent` (`Alpha ~0.34`).
- **URP Post-Processing Volume:**
  - **Color Adjustments / Split Toning:** Warm golden highlights (`#FFE0AD`), subtle cool shadows (`#7A9EC2`), Saturation `+10`.
  - **Bloom:** Threshold `0.9`, Intensity `0.22`, Scatter `0.60` (soft sunlit & festoon bulb halation).
  - **Vignette:** Intensity `0.20`, Smoothness `0.45` (zero heavy screen grain).
