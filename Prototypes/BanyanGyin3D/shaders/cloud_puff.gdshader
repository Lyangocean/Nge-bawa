// Storybook cloud puffs: two flat tones (sunny top, lavender belly) with a soft rim.
// Unshaded and fog-free so they stay crisp against the sky at any distance.
// StorybookEnvironment sets the colours and sun direction per time-of-day phase.
shader_type spatial;
render_mode unshaded, fog_disabled, shadows_disabled, cull_back;

uniform vec3 lit_color : source_color = vec3(1.0, 0.97, 0.92);
uniform vec3 shade_color : source_color = vec3(0.76, 0.74, 0.93);
/** World-space direction pointing toward the sun. */
uniform vec3 sun_dir = vec3(0.0, 1.0, 0.0);
uniform float brightness : hint_range(0.5, 2.0) = 1.08;

varying vec3 world_normal;

void vertex() {
	world_normal = normalize(MODEL_NORMAL_MATRIX * NORMAL);
	// Slow "breathing" so the puffs feel soft rather than solid.
	VERTEX += NORMAL * sin(TIME * 0.35 + float(INSTANCE_ID) * 1.7) * 0.025;
}

void fragment() {
	vec3 n = normalize(world_normal);
	float facing = n.y * 0.65 + dot(n, normalize(sun_dir)) * 0.55;
	float band = smoothstep(-0.32, -0.14, facing); // mostly sunlit; only the bellies go lavender
	float rim = pow(1.0 - clamp(dot(NORMAL, VIEW), 0.0, 1.0), 3.0);
	vec3 c = mix(shade_color, lit_color, band) + lit_color * rim * 0.12 * band;
	ALBEDO = c * brightness;
}
