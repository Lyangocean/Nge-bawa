// 2D UV-swap face sheet (Wind Waker / PS2 style) for the face overlay mesh.
// `frame` picks a cell of the expression atlas; it is a per-instance uniform so every
// student can share this material and still pull their own face.
shader_type spatial;
render_mode unshaded, cull_back, depth_draw_opaque;

uniform sampler2D face_atlas : source_color, filter_linear_mipmap, hint_default_transparent;
uniform int columns = 3;
uniform int rows = 3;
instance uniform int frame = 0;
/** Pushes the overlay just off the head skin so it never z-fights. */
uniform float normal_extrusion : hint_range(0.0, 0.01) = 0.001;
/** Unshaded faces read too bright in shadow; keep them a touch warm-dim. */
uniform vec3 tint : source_color = vec3(0.96, 0.94, 0.92);

void vertex() {
	vec2 tile = vec2(1.0 / float(columns), 1.0 / float(rows));
	vec2 cell = vec2(float(frame % columns), float(frame / columns));
	UV += cell * tile;  // the mesh UVs already cover cell 0 (0..1/3)
	VERTEX += NORMAL * normal_extrusion;
}

void fragment() {
	vec4 col = texture(face_atlas, UV);
	ALBEDO = col.rgb * tint;
	ALPHA = col.a;
	ALPHA_SCISSOR_THRESHOLD = 0.5;
}
