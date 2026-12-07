// Shared hue-shifted toon lighting ("Sun-Bleached Storybook", style kit docs 01 + 04).
// Included by toon_textured / toon_palette / toon_foliage with different #defines.
//
// Two engine facts measured on Godot 4.7 (the kit's sample shader gets both wrong):
//  * Godot 4 multiplies DIFFUSE_LIGHT by ALBEDO *after* light() runs, so light()
//    must not multiply by ALBEDO again (that squares the colour and muddies it).
//  * LIGHT_COLOR already contains energy * PI, so it is divided by PI here.

#ifdef PALETTE_TEXTURE
// glTF-Transform palette atlases (64x4 px of flat colours) must be sampled Nearest.
uniform sampler2D albedo_tex : source_color, filter_nearest, repeat_enable;
#else
uniform sampler2D albedo_tex : source_color, filter_linear_mipmap_anisotropic, repeat_enable;
uniform sampler2D normal_tex : hint_normal, filter_linear_mipmap, repeat_enable;
uniform float normal_strength : hint_range(0.0, 2.0) = 0.55;
#endif
uniform vec4 albedo_tint : source_color = vec4(1.0);
/** Art-direction colour pull: rgb = target, a = amount (0 = texture as authored). Unlike the
    tint (multiply, can only darken) this can move a hue, e.g. orange laterite toward sand. */
uniform vec4 albedo_mix = vec4(1.0, 1.0, 1.0, 0.0);
uniform vec3 uv_scale = vec3(1.0);
uniform vec3 uv_offset = vec3(0.0);
uniform vec3 emission_color : source_color = vec3(0.0);
uniform float emission_energy = 0.0;

group_uniforms Hue_Shifted_Toon;
/** Cool lavender/periwinkle the shadow side shifts toward (never black). */
uniform vec3 shadow_tint : source_color = vec3(0.64, 0.62, 0.90);
/** How much of the sun's strength survives into the shadow band. */
uniform float shadow_fill : hint_range(0.0, 1.0) = 0.38;
/** Warm honey highlight the lit side shifts toward. */
uniform vec3 highlight_tint : source_color = vec3(1.0, 0.95, 0.84);
uniform float shadow_threshold : hint_range(-0.5, 0.8) = 0.02;
uniform float shadow_softness : hint_range(0.005, 0.5) = 0.14;
uniform float rim_strength : hint_range(0.0, 1.0) = 0.20;
uniform vec3 rim_color : source_color = vec3(1.0, 0.88, 0.66);
group_uniforms;

#ifdef WIND
group_uniforms Wind;
uniform float wind_strength : hint_range(0.0, 0.3) = 0.0;
uniform float wind_speed = 1.6;
group_uniforms;
#endif

#ifndef TOON_CUSTOM_SURFACE
// Shaders that define TOON_CUSTOM_SURFACE (e.g. grass_wind) write their own vertex()/fragment()
// and only borrow the uniforms and the hue-shifted light() below.
void vertex() {
	UV = UV * uv_scale.xy + uv_offset.xy;
#ifdef WIND
	// Breezy canopy sway, phased by world position so neighbouring trees don't move in lockstep.
	vec3 wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float sway = sin(wp.x * 0.7 + wp.z * 0.5 + TIME * wind_speed)
			+ 0.4 * sin(wp.x * 2.3 - wp.y * 1.1 + TIME * wind_speed * 1.9);
	VERTEX.x += sway * wind_strength;
	VERTEX.z += cos(wp.z * 0.6 + wp.y * 0.8 + TIME * wind_speed * 0.8) * wind_strength * 0.5;
#endif
}

void fragment() {
	vec4 tex = texture(albedo_tex, UV) * albedo_tint;
	ALBEDO = mix(tex.rgb, albedo_mix.rgb, albedo_mix.a);
#ifdef CUTOUT
	ALPHA = tex.a;
	ALPHA_SCISSOR_THRESHOLD = 0.5;
#endif
#ifndef PALETTE_TEXTURE
	NORMAL_MAP = texture(normal_tex, UV).rgb;
	NORMAL_MAP_DEPTH = normal_strength;
#endif
	ROUGHNESS = 1.0;
	SPECULAR = 0.12;
	EMISSION = emission_color * emission_energy;
}

#endif

void light() {
	vec3 light_col = LIGHT_COLOR / PI;
	float ndotl = dot(NORMAL, LIGHT);
	float band = smoothstep(shadow_threshold - shadow_softness, shadow_threshold + shadow_softness, ndotl);
	float lit = band * ATTENUATION;
	vec3 warm = highlight_tint * light_col;
	if (LIGHT_IS_DIRECTIONAL) {
		// Luminous cool shadow, scaled by sun strength so dusk shadows deepen gently.
		float sun_strength = dot(light_col, vec3(0.299, 0.587, 0.114));
		vec3 cool = shadow_tint * shadow_fill * sun_strength;
		DIFFUSE_LIGHT += mix(cool, warm, lit);
		// Soft golden rim on lit edges.
		float fresnel = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
		DIFFUSE_LIGHT += rim_color * fresnel * lit * rim_strength * light_col;
	} else {
		// Lanterns / festoon bulbs: warm toon pools with no shadow fill.
		DIFFUSE_LIGHT += warm * lit;
	}
}
