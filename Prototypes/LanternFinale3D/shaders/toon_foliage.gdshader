// Hue-shifted toon leaf cards: alpha-scissor cutout (cheaper than blended alpha on phones),
// double-sided, with breezy wind sway.
shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_disabled;

#define CUTOUT
#define WIND
#include "res://shaders/toon_core.gdshaderinc"
