// Hue-shifted toon surface for flat-colour props that use a glTF-Transform palette atlas.
shader_type spatial;
render_mode blend_mix, depth_draw_opaque, cull_back;

#define PALETTE_TEXTURE
#include "res://shaders/toon_core.gdshaderinc"
