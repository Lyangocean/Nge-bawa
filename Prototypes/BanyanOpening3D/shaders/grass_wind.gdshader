// Wind-swayed grass tufts (style kit "grass_wind", rebuilt on our hue-shifted toon light()).
// Blades are plain geometry (no texture): UV.y runs 0 at the root to 1 at the tip, and the
// normal points straight up so the tufts shade exactly like the lawn they grow from.
shader_type spatial;
render_mode cull_disabled;

#define TOON_CUSTOM_SURFACE
#include "res://shaders/toon_core.gdshaderinc"

uniform vec3 root_color : source_color = vec3(0.45, 0.66, 0.36);
uniform vec3 tip_color : source_color = vec3(0.80, 0.88, 0.49);
uniform float sway : hint_range(0.0, 0.3) = 0.07;
uniform float sway_speed = 1.8;

void vertex() {
	vec3 wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float w = UV.y * UV.y; // roots stay planted, tips move most
	float gust = sin(wp.x * 0.8 + wp.z * 0.6 + TIME * sway_speed)
			+ 0.5 * sin(wp.x * 2.1 - wp.z * 1.3 + TIME * sway_speed * 1.7);
	VERTEX.x += gust * sway * w;
	VERTEX.z += cos(wp.z * 0.7 + wp.x * 0.4 + TIME * sway_speed * 0.9) * sway * 0.5 * w;
	NORMAL = vec3(0.0, 1.0, 0.0); // instances only yaw, so model up == world up
}

void fragment() {
	// COLOR carries a small per-tuft tint from the MultiMesh for variety.
	ALBEDO = mix(root_color, tip_color, smoothstep(0.0, 1.0, UV.y)) * COLOR.rgb;
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
