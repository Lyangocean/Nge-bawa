# 04 — Godot 4 Shaders, Rendering Modes & Blender Automation Pipeline

> Every shader below is written in **Godot 4.x `.gdshader`** syntax with verified built-ins (`hint_screen_texture`, `hint_depth_texture`, `DIFFUSE_LIGHT`, `LIGHT_COLOR`, `ATTENUATION`).

---

## 1. Shader 1: Hue-Shifted Stylized Toon Surface (`shaders/toon_hue_shifted.gdshader`)

Replaces default PBR grey/black falloff with **warm sunlight highlights** and **luminous lavender/sky-blue shadows** (matching `reference_art/color_theory_and_toybox_ui.jpg`):

```gdshader
shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back;

group_uniforms Surface;
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap;
uniform vec4 albedo_tint : source_color = vec4(1.0);
uniform float roughness_val : hint_range(0.0, 1.0) = 0.85;

group_uniforms Hue_Shifted_Toon;
uniform vec3 shadow_tint : source_color = vec3(0.56, 0.52, 0.84);   // Cool lavender-periwinkle
uniform vec3 highlight_tint : source_color = vec3(1.0, 0.96, 0.82); // Warm honey sun
uniform float shadow_threshold : hint_range(-0.5, 0.8) = 0.12;
uniform float shadow_softness : hint_range(0.005, 0.3) = 0.08;
uniform float rim_strength : hint_range(0.0, 1.0) = 0.25;
uniform vec3 rim_color : source_color = vec3(1.0, 0.92, 0.72);

void fragment() {
	vec4 tex = texture(albedo_tex, UV) * albedo_tint;
	ALBEDO = tex.rgb;
	ROUGHNESS = roughness_val;
}

void light() {
	float ndotl = dot(NORMAL, LIGHT);
	float lit_band = smoothstep(
		shadow_threshold - shadow_softness,
		shadow_threshold + shadow_softness,
		ndotl
	) * ATTENUATION;

	// Blend between cool hue-shifted shadow and warm sunlit highlight
	vec3 shifted_light = mix(shadow_tint * 0.65, highlight_tint * LIGHT_COLOR, lit_band);

	// Soft golden rim light on lit edges
	float fresnel = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	float rim = fresnel * lit_band * rim_strength;

	DIFFUSE_LIGHT += ALBEDO * shifted_light + (rim_color * rim * LIGHT_COLOR);
}
```

> **Option A Switch Tip:** When switching to **Pixel Sunlight**, change `filter_linear_mipmap` to `filter_nearest` on textures (or set `Nearest` on material textures) for crisp handheld pixel edges!

---

## 2. Shader 2: 2D UV-Swap Face Sheet (`shaders/face_uv_swap.gdshader`)

Drives `EyesMesh` / `MouthMesh` floating `+0.001` off the head mesh:

```gdshader
shader_type spatial;
render_mode unshaded, cull_back, depth_draw_opaque;

uniform sampler2D face_atlas : source_color, filter_nearest, hint_default_transparent;
uniform int columns = 3;
uniform int rows = 3;
instance uniform int frame = 0;
uniform float normal_extrusion : hint_range(0.0, 0.01) = 0.001;

void vertex() {
	vec2 tile_size = vec2(1.0 / float(columns), 1.0 / float(rows));
	vec2 offset = vec2(float(frame % columns), float(frame / columns));
	UV = (UV + offset) * tile_size;
	VERTEX += NORMAL * normal_extrusion;
}

void fragment() {
	vec4 col = texture(face_atlas, UV);
	ALBEDO = col.rgb;
	ALPHA = col.a;
	ALPHA_SCISSOR_THRESHOLD = 0.5;
}
```

---

## 3. Shader 3: Cozy Cove Water with Shoreline Foam (`shaders/water_foam_toon.gdshader`)

Produces sparkling turquoise water with stylized *Wind Waker* shoreline foam and gentle surface ripples:

```gdshader
shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back;

group_uniforms Water_Colors;
uniform vec3 shallow_color : source_color = vec3(0.30, 0.88, 0.84);
uniform vec3 deep_color : source_color = vec3(0.11, 0.47, 0.68);
uniform float color_depth : hint_range(0.2, 12.0) = 3.2;

group_uniforms Foam;
uniform vec3 foam_color : source_color = vec3(0.98, 0.99, 1.0);
uniform sampler2D foam_noise_tex : hint_default_white;
uniform float foam_scale = 8.0;
uniform float shoreline_width : hint_range(0.05, 1.5) = 0.42;
uniform float noise_cutoff : hint_range(0.0, 1.0) = 0.62;

uniform sampler2D DEPTH_TEXTURE : hint_depth_texture, repeat_disable, filter_nearest;

void vertex() {
	VERTEX.y += sin(VERTEX.x * 1.4 + TIME * 1.8) * 0.035 + cos(VERTEX.z * 1.1 + TIME * 1.5) * 0.035;
}

void fragment() {
	float raw_depth = texture(DEPTH_TEXTURE, SCREEN_UV).r;
	vec3 ndc = vec3(SCREEN_UV * 2.0 - 1.0, raw_depth);
	vec4 view_pos = INV_PROJECTION_MATRIX * vec4(ndc, 1.0);
	view_pos.xyz /= view_pos.w;

	// In Godot view space, forward is -Z: (-view_pos.z) - (-VERTEX.z) = (-view_pos.z) + VERTEX.z
	float water_depth = max(0.0, -view_pos.z + VERTEX.z);
	float depth_t = clamp(water_depth / color_depth, 0.0, 1.0);
	vec3 water_col = mix(shallow_color, deep_color, depth_t);

	vec2 uv_a = UV * foam_scale + vec2(TIME * 0.025, TIME * 0.015);
	vec2 uv_b = UV * (foam_scale * 0.7) - vec2(TIME * 0.02, -TIME * 0.018);
	float foam_pattern = 0.5 * (texture(foam_noise_tex, uv_a).r + texture(foam_noise_tex, uv_b).r);

	float shore_band = 1.0 - smoothstep(shoreline_width * 0.4, shoreline_width, water_depth);
	float surface_foam = step(noise_cutoff, foam_pattern);
	float total_foam = clamp(max(shore_band, surface_foam * 0.85), 0.0, 1.0);

	ALBEDO = mix(water_col, foam_color, total_foam);
	ROUGHNESS = 0.15;
}

void light() {
	float ndotl = smoothstep(0.05, 0.25, dot(NORMAL, LIGHT)) * ATTENUATION;
	vec3 shadow_col = vec3(0.55, 0.72, 0.92);
	DIFFUSE_LIGHT += ALBEDO * mix(shadow_col, LIGHT_COLOR, ndotl);
}
```

---

## 4. Shader 4: Wind-Swaying Grass Blades (`shaders/grass_wind.gdshader`)

```gdshader
shader_type spatial;
render_mode cull_disabled;

uniform vec3 base_color : source_color = vec3(0.45, 0.70, 0.36);
uniform vec3 tip_color : source_color = vec3(0.80, 0.88, 0.49);
uniform float wind_speed = 2.0;
uniform float wind_strength = 0.16;

varying float height_factor;

void vertex() {
	height_factor = clamp(1.0 - UV.y, 0.0, 1.0);
	vec3 world_pos = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float wave = sin(world_pos.x * 0.7 + world_pos.z * 0.5 + TIME * wind_speed);
	VERTEX.x += wave * wind_strength * height_factor * height_factor;
	VERTEX.z += cos(world_pos.z * 0.6 + TIME * wind_speed * 0.8) * (wind_strength * 0.5) * height_factor;
}

void fragment() {
	ALBEDO = mix(base_color, tip_color, height_factor);
	ROUGHNESS = 0.9;
}

void light() {
	float ndotl = smoothstep(-0.1, 0.35, dot(NORMAL, LIGHT)) * ATTENUATION;
	vec3 cool_shadow = vec3(0.56, 0.55, 0.82);
	DIFFUSE_LIGHT += ALBEDO * mix(cool_shadow * 0.65, LIGHT_COLOR, ndotl);
}
```

---

## 5. Option A Toggle: "Pixel Sunlight" `SubViewport` + Warm Bayer Dither

When the player/developer toggles **Option A (`Pixel Sunlight`)**:
1. Place the 3D world (`Node3D` hub, `Camera3D`, lights) inside:
   - `SubViewportContainer` (`stretch = true`, `texture_filter = TEXTURE_FILTER_NEAREST`)
   - Child `SubViewport` (`size = Vector2i(480, 270)` or `Vector2i(640, 360)`, `snap_2d_transforms_to_pixel = false`)
2. Keep HUD, Scrapbook, and Wooden Dialogue UI **outside** the `SubViewport` so text stays razor-sharp.
3. Optional warm `ShaderMaterial` (`shaders/pixel_dither_post.gdshader`) attached to `SubViewportContainer` (kept bright and subtle—never dark horror banding!):

```gdshader
shader_type canvas_item;

uniform sampler2D screen_texture : hint_screen_texture, filter_nearest;
uniform int color_levels : hint_range(8, 64) = 28;
uniform float dither_strength : hint_range(0.0, 1.0) = 0.28;
uniform vec3 warm_grade : source_color = vec3(1.02, 0.99, 0.94);

const mat4 bayer_4x4 = (1.0 / 16.0) * mat4(
	vec4(0.0,  8.0,  2.0, 10.0),
	vec4(12.0, 4.0, 14.0,  6.0),
	vec4(3.0, 11.0,  1.0,  9.0),
	vec4(15.0, 7.0, 13.0,  5.0)
);

void fragment() {
	vec2i px = ivec2(FRAGCOORD.xy);
	vec4 col = texture(screen_texture, SCREEN_UV);
	float bayer = (bayer_4x4[px.x % 4][px.y % 4] - 0.375) * dither_strength;
	col.rgb += bayer / float(color_levels);
	col.rgb = floor(col.rgb * float(color_levels) + 0.5) / float(color_levels);
	col.rgb *= warm_grade;
	COLOR = col;
}
```

---

## 6. Blender Automation & Export Helper (`blender/scripts/export_godot_glb.py`)

Claude can use or generate Blender Python (`bpy`) validation scripts following these exact rules before exporting `.glb` files:

```python
# Run inside Blender headless or Text Editor:
# blender --background character.blend --python export_godot_glb.py -- --mode character --out ../assets/models/hero/hero.glb
import argparse
import sys
import bpy


def apply_object_transforms(objs) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objs:
        obj.select_set(True)
    if objs:
        bpy.context.view_layer.objects.active = objs[0]
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)


def validate_actions_loop_suffix() -> None:
    expected_loops = ("idle", "walk", "run", "glide", "slide", "swim")
    for action in bpy.data.actions:
        lower = action.name.lower()
        if any(tag in lower for tag in expected_loops) and not (
            lower.endswith("-loop") or lower.endswith("-cycle")
        ):
            print(f"[WARN] Looping action missing -loop suffix: {action.name}")


def export_glb(mode: str, out_path: str, apply_transforms: bool = False) -> None:
    validate_actions_loop_suffix()
    if apply_transforms:
        meshes_and_rigs = [o for o in bpy.data.objects if o.type in {"MESH", "ARMATURE"}]
        apply_object_transforms(meshes_and_rigs)

    export_kwargs = dict(
        filepath=out_path,
        export_format="GLB",
        export_yup=True,
        export_apply=False,
        export_def_bones=True,
        export_rest_position_armature=(mode == "character"),
        # Use "PLACEHOLDER" to preserve named material slots in Godot without exporting Blender shader trees
        export_materials="PLACEHOLDER" if mode == "character" else "NONE",
        export_animations=(mode == "animation"),
        export_nla_strips=(mode == "animation"),
        use_renderable=True,
    )
    bpy.ops.export_scene.gltf(**export_kwargs)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["character", "animation"], required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--apply-transforms", action="store_true")
    args = parser.parse_args(argv)
    export_glb(args.mode, args.out, args.apply_transforms)
```

### Quick Pre-Export Checklist
1. Check UV stretch (`Angle`) on head/face; confirm head has **2x texel density**.
2. Confirm all IK/pole/control bones have `use_deform = False`.
3. Confirm looping Actions end with `-loop` (e.g., `idle-loop`, `run-loop`, `glide-loop`).
4. Hide helper objects from camera renderability (`hide_render = True`) so `use_renderable=True` exports only game meshes/armature.
