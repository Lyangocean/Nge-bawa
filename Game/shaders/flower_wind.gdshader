// Little meadow flowers among the grass tufts (kit reference_art: white daisies, buttercups,
// lilac and peach blossoms). Same wind as grass_wind so they sway together. Stem vertices
// have UV.x <= 1 (green gradient by UV.y); petal vertices have UV.x = 2 and take the
// per-instance COLOR, with a warm centre where UV.y > 1.5.
shader_type spatial;
render_mode cull_disabled;

#define TOON_CUSTOM_SURFACE
#include "res://shaders/toon_core.gdshaderinc"

uniform vec3 stem_color : source_color = vec3(0.45, 0.66, 0.36);
uniform vec3 centre_color : source_color = vec3(1.0, 0.82, 0.30);
uniform float sway : hint_range(0.0, 0.3) = 0.07;
uniform float sway_speed = 1.8;

varying float petal;
varying float centre;

void vertex() {
	vec3 wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	float h = clamp(VERTEX.y / 0.3, 0.0, 1.0);
	float w = h * h;
	float gust = sin(wp.x * 0.8 + wp.z * 0.6 + TIME * sway_speed)
			+ 0.5 * sin(wp.x * 2.1 - wp.z * 1.3 + TIME * sway_speed * 1.7);
	VERTEX.x += gust * sway * w;
	VERTEX.z += cos(wp.z * 0.7 + wp.x * 0.4 + TIME * sway_speed * 0.9) * sway * 0.5 * w;
	petal = UV.x > 1.5 ? 1.0 : 0.0;
	centre = UV.y > 1.5 ? 1.0 : 0.0;
	NORMAL = vec3(0.0, 1.0, 0.0);
}

void fragment() {
	vec3 stem = stem_color * mix(0.85, 1.05, UV.y);
	vec3 bloom = mix(COLOR.rgb, centre_color, centre);
	ALBEDO = mix(stem, bloom, petal);
	ROUGHNESS = 1.0;
	SPECULAR = 0.0;
}
