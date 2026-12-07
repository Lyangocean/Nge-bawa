class_name ToonMaterials
extends RefCounted
## Swaps the PBR materials that come out of Blender for the hue-shifted toon shaders,
## keeping every texture, tint, UV transform and emission. Runs at load time so the
## Blender pipeline stays untouched; shared source materials are converted only once.

const TEXTURED: Shader = preload("res://shaders/toon_textured.gdshader")
const PALETTE: Shader = preload("res://shaders/toon_palette.gdshader")
const FOLIAGE: Shader = preload("res://shaders/toon_foliage.gdshader")

## Materials whose name starts with one of these become cutout leaf cards.
const CUTOUT_PREFIXES: PackedStringArray = ["Foliage_", "MZT_SnackSachets"]
const WIND_PREFIX := "Foliage_"
## Art-direction nudges on top of the Blender textures (multiplied into albedo).
const TINTS: Dictionary[String, Color] = {
	"Tex_EmeraldTurf": Color(1.0, 1.0, 0.86),
}
## Colour pulls (rgb target, a = amount): measured against the kit's reference_art, the
## courtyard came out burnt orange (#c36c28) where the kit's sunlit dirt is warm sand
## (#f0c277). Pull the earth most of the way to sand so it still reads as dusty laterite,
## the running track a little less (it should stay the red-earth track).
const MIXES: Dictionary[String, Color] = {
	"Tex_CourtyardEarth": Color(0.93, 0.76, 0.52, 0.55),
	"Tex_LateriteTrack": Color(0.88, 0.58, 0.42, 0.35),
	"Tex_EmeraldTurf": Color(0.62, 0.80, 0.42, 0.25),
}

var converted: int = 0
var skipped: int = 0
## Emissive toon materials (lanterns, festoon bulbs) so time of day can brighten them.
var emissive: Array[ShaderMaterial] = []
var _cache: Dictionary[Material, Material] = {}


## A toon material for procedural props (bottle caps, parasol) from one palette colour.
static func flat(color: Color, emission_energy: float = 0.0, shadow_fill: float = 0.45) -> ShaderMaterial:
	var img := Image.create(1, 1, false, Image.FORMAT_RGBA8)
	img.fill(color)
	var sm := ShaderMaterial.new()
	sm.shader = PALETTE
	sm.set_shader_parameter("albedo_tex", ImageTexture.create_from_image(img))
	sm.set_shader_parameter("shadow_fill", shadow_fill)
	if emission_energy > 0.0:
		sm.set_shader_parameter("emission_color", color)
		sm.set_shader_parameter("emission_energy", emission_energy)
	return sm


## Converts every MeshInstance3D under `root`. `shadow_fill` lets characters keep a
## slightly brighter shadow side than buildings.
func apply(root: Node, shadow_fill: float = -1.0) -> void:
	for node: Node in root.find_children("*", "MeshInstance3D", true, false):
		var mi := node as MeshInstance3D
		if mi.mesh == null:
			continue
		for i: int in mi.mesh.get_surface_count():
			var src: Material = mi.get_active_material(i)
			var dst: Material = _convert(src, shadow_fill)
			if dst != src:
				mi.set_surface_override_material(i, dst)


func _convert(src: Material, shadow_fill: float) -> Material:
	if src == null:
		return src
	if _cache.has(src):
		return _cache[src]
	var bm := src as BaseMaterial3D
	if bm == null or bm.albedo_texture == null:
		_cache[src] = src
		skipped += 1
		return src

	var name := String(bm.resource_name)
	var cutout := false
	for prefix: String in CUTOUT_PREFIXES:
		cutout = cutout or name.begins_with(prefix)
	if bm.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED and not cutout:
		_cache[src] = src  # real glass (candy jars) keeps its blended PBR material
		skipped += 1
		return src

	var nearest: bool = bm.texture_filter in [
		BaseMaterial3D.TEXTURE_FILTER_NEAREST,
		BaseMaterial3D.TEXTURE_FILTER_NEAREST_WITH_MIPMAPS,
		BaseMaterial3D.TEXTURE_FILTER_NEAREST_WITH_MIPMAPS_ANISOTROPIC]

	var sm := ShaderMaterial.new()
	sm.resource_name = name + "_Toon"
	if cutout:
		sm.shader = FOLIAGE
		sm.set_shader_parameter("wind_strength", 0.035 if name.begins_with(WIND_PREFIX) else 0.0)
	elif nearest:
		sm.shader = PALETTE
	else:
		sm.shader = TEXTURED
	sm.set_shader_parameter("albedo_tex", bm.albedo_texture)
	sm.set_shader_parameter("albedo_tint", bm.albedo_color * TINTS.get(name, Color.WHITE))
	if MIXES.has(name):
		sm.set_shader_parameter("albedo_mix", MIXES[name])
	sm.set_shader_parameter("uv_scale", bm.uv1_scale)
	sm.set_shader_parameter("uv_offset", bm.uv1_offset)
	if sm.shader != PALETTE and bm.normal_enabled and bm.normal_texture:
		sm.set_shader_parameter("normal_tex", bm.normal_texture)
		sm.set_shader_parameter("normal_strength", bm.normal_scale * 0.55)
	if bm.emission_enabled:
		sm.set_shader_parameter("emission_color", bm.emission)
		sm.set_shader_parameter("emission_energy", bm.emission_energy_multiplier)
		sm.set_meta(&"base_emission", bm.emission_energy_multiplier)
		emissive.append(sm)
	if shadow_fill >= 0.0:
		sm.set_shader_parameter("shadow_fill", shadow_fill)
	_cache[src] = sm
	converted += 1
	return sm
