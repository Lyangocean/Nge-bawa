// Option A "Pixel Sunlight": warm, subtle Bayer dither + colour quantise applied to the
// low-res SubViewportContainer. Kept bright and gentle - never horror banding.
// (Fixed from the kit sample: `vec2i` -> `ivec2`, and it samples the container's own
// TEXTURE instead of the screen so the crisp HUD drawn on top is never touched.)
shader_type canvas_item;

uniform int color_levels : hint_range(8, 64) = 28;
uniform float dither_strength : hint_range(0.0, 1.0) = 0.28;
uniform vec3 warm_grade : source_color = vec3(1.02, 0.99, 0.94);

const mat4 BAYER_4X4 = (1.0 / 16.0) * mat4(
	vec4(0.0, 8.0, 2.0, 10.0),
	vec4(12.0, 4.0, 14.0, 6.0),
	vec4(3.0, 11.0, 1.0, 9.0),
	vec4(15.0, 7.0, 13.0, 5.0)
);

void fragment() {
	vec2 tex_size = vec2(textureSize(TEXTURE, 0));
	ivec2 px = ivec2(UV * tex_size);
	vec4 col = texture(TEXTURE, UV);
	float bayer = (BAYER_4X4[px.x % 4][px.y % 4] - 0.375) * dither_strength;
	col.rgb += bayer / float(color_levels);
	col.rgb = floor(col.rgb * float(color_levels) + 0.5) / float(color_levels);
	col.rgb *= warm_grade;
	COLOR = col;
}
