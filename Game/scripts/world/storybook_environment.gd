class_name StorybookEnvironment
extends Node3D
## "Endless Golden Afternoon" lighting: AgX tonemap, wide soft glow, sky-matched fog,
## lavender ambient bounce and a warm low sun - plus the gentle time-of-day drift
## (Morning -> Afternoon -> Golden Hour -> Firefly Dusk). No timers, no pressure:
## phases only change when the game (or the T key in the test scene) asks.

enum Phase { MORNING, AFTERNOON, GOLDEN_HOUR, DUSK }

const PHASE_NAMES: PackedStringArray = ["Morning", "Afternoon", "Golden Hour", "Firefly Dusk"]
const BLEND_TIME := 2.4
const CLOUD_DRIFT := 0.004  ## radians per second
const CLOUD_SHADER: Shader = preload("res://shaders/cloud_puff.gdshader")

## Per-phase mood. Sun pitch is negative (degrees below horizontal), yaw in degrees.
const PRESETS: Array[Dictionary] = [
	{ # MORNING - fresh, cooler, high-ish sun
		"sun_color": Color("fff0d2"), "sun_energy": 1.35, "sun_pitch": -40.0, "sun_yaw": 70.0,
		"sky_top": Color("7ec8f2"), "horizon": Color("d6f0ff"), "fog": Color("dcefff"),
		"ambient": Color("9aa6e8"), "ambient_energy": 0.55, "lamps": 0.4, "motes": 0.0,
		"cloud_lit": Color("ffffff"), "cloud_shade": Color("c4cdf2"),
	},
	{ # AFTERNOON - the default "endless golden afternoon"
		"sun_color": Color("ffe0ad"), "sun_energy": 1.55, "sun_pitch": -34.0, "sun_yaw": 35.0,
		"sky_top": Color("6ebdf0"), "horizon": Color("ffe6b8"), "fog": Color("ffe9c6"),
		"ambient": Color("9aa6e8"), "ambient_energy": 0.5, "lamps": 0.5, "motes": 1.0,
		"cloud_lit": Color("fff6e6"), "cloud_shade": Color("bdb8ee"),
	},
	{ # GOLDEN HOUR - long amber shadows, peach horizon
		"sun_color": Color("ffb56b"), "sun_energy": 1.6, "sun_pitch": -16.0, "sun_yaw": 20.0,
		"sky_top": Color("86bfe8"), "horizon": Color("ffd3a8"), "fog": Color("ffd9b0"),
		"ambient": Color("a59ae0"), "ambient_energy": 0.5, "lamps": 1.2, "motes": 1.0,
		"cloud_lit": Color("ffd9a8"), "cloud_shade": Color("b4a2e0"),
	},
	{ # DUSK - periwinkle sky, glowing lanterns, fireflies (never dark or scary)
		"sun_color": Color("ff9e78"), "sun_energy": 0.75, "sun_pitch": -7.0, "sun_yaw": 10.0,
		"sky_top": Color("6470bf"), "horizon": Color("f6ab8c"), "fog": Color("cfa9c9"),
		"ambient": Color("8b97e2"), "ambient_energy": 0.78, "lamps": 3.2, "motes": 2.0,
		"cloud_lit": Color("ffb89c"), "cloud_shade": Color("8c88d0"),
	},
]

signal phase_changed(phase: Phase, phase_name: String)

var phase: Phase = Phase.AFTERNOON
var environment: Environment
var sun: DirectionalLight3D
var sky_material: ProceduralSkyMaterial
## Emissive toon materials to brighten at dusk (filled from ToonMaterials.emissive).
var lamp_materials: Array[ShaderMaterial] = []
## The motes/fireflies follow this node (usually the player).
var follow_target: Node3D

var _motes: CPUParticles3D
var _mote_material: StandardMaterial3D
var _tween: Tween
var _clouds: Node3D
var _cloud_material: ShaderMaterial


func _ready() -> void:
	environment = Environment.new()
	environment.background_mode = Environment.BG_SKY
	sky_material = ProceduralSkyMaterial.new()
	sky_material.sky_curve = 0.22
	sky_material.ground_bottom_color = Color("b9a98c")
	sky_material.sun_angle_max = 18.0
	sky_material.sun_curve = 0.08
	var sky := Sky.new()
	sky.sky_material = sky_material
	sky.radiance_size = Sky.RADIANCE_SIZE_64  # cheap on phones; reflections are subtle anyway
	environment.sky = sky

	# Lavender ambient bounce: unlit backsides stay colourful, never grey.
	environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	environment.reflected_light_source = Environment.REFLECTION_SOURCE_SKY

	environment.tonemap_mode = Environment.TONE_MAPPER_AGX
	environment.tonemap_exposure = 1.0
	environment.adjustment_enabled = true
	environment.adjustment_saturation = 1.06  # AgX desaturates highlights; win a little colour back
	environment.adjustment_contrast = 1.02

	# Wide, hazy storybook glow (levels 2-4 favoured).
	environment.glow_enabled = true
	environment.glow_normalized = true
	var levels: Array[float] = [0.25, 0.7, 1.0, 0.8, 0.0, 0.0, 0.0]
	for i: int in levels.size():
		environment.set_glow_level(i, levels[i])
	environment.glow_intensity = 0.65
	environment.glow_strength = 0.85
	environment.glow_bloom = 0.04
	environment.glow_hdr_threshold = 0.85
	environment.glow_blend_mode = Environment.GLOW_BLEND_MODE_SOFTLIGHT

	# Sky-matched distance fog: far buildings dissolve into sunny air instead of cutting off.
	environment.fog_enabled = true
	environment.fog_mode = Environment.FOG_MODE_DEPTH
	environment.fog_depth_begin = 30.0
	environment.fog_depth_end = 150.0
	environment.fog_depth_curve = 1.4
	environment.fog_density = 0.6
	environment.fog_sky_affect = 0.0
	environment.fog_sun_scatter = 0.18

	var we := WorldEnvironment.new()
	we.environment = environment
	add_child(we)

	sun = DirectionalLight3D.new()
	sun.name = "Sun"
	sun.shadow_enabled = true
	sun.shadow_blur = 1.6
	sun.light_angular_distance = 1.2
	sun.directional_shadow_mode = DirectionalLight3D.SHADOW_PARALLEL_2_SPLITS
	sun.directional_shadow_max_distance = 55.0
	add_child(sun)

	_build_motes()
	_build_clouds()
	_apply(PRESETS[phase], 1.0)


func _process(delta: float) -> void:
	if follow_target and _motes:
		_motes.global_position = follow_target.global_position + Vector3.UP * 1.2
	if _clouds:
		# The cloud ring rides with the player (it's sky, not scenery) and drifts slowly.
		if follow_target:
			var p := follow_target.global_position
			_clouds.global_position = Vector3(p.x, 0.0, p.z)
		_clouds.rotate_y(delta * CLOUD_DRIFT)


## Steps to the next mood phase with a smooth blend (wraps Dusk -> Morning).
func advance_phase() -> void:
	set_phase(((phase + 1) % PRESETS.size()) as Phase)


func set_phase(p: Phase, instant: bool = false) -> void:
	var from := _snapshot()
	phase = p
	var to: Dictionary = PRESETS[p]
	if _tween:
		_tween.kill()
	if instant:
		_apply(to, 1.0)
	else:
		_tween = create_tween()
		_tween.tween_method(func(t: float) -> void: _apply(_lerp_preset(from, to, t), 1.0),
			0.0, 1.0, BLEND_TIME).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_IN_OUT)
	phase_changed.emit(p, PHASE_NAMES[p])


func _snapshot() -> Dictionary:
	return {
		"sun_color": sun.light_color, "sun_energy": sun.light_energy,
		"sun_pitch": sun.rotation_degrees.x, "sun_yaw": sun.rotation_degrees.y,
		"sky_top": sky_material.sky_top_color, "horizon": sky_material.sky_horizon_color,
		"fog": environment.fog_light_color, "ambient": environment.ambient_light_color,
		"ambient_energy": environment.ambient_light_energy,
		"lamps": get_meta(&"lamps", 1.0), "motes": get_meta(&"motes", 1.0),
		"cloud_lit": _cloud_material.get_shader_parameter("lit_color"),
		"cloud_shade": _cloud_material.get_shader_parameter("shade_color"),
	}


static func _lerp_preset(a: Dictionary, b: Dictionary, t: float) -> Dictionary:
	var out := {}
	for key: String in b:
		var av: Variant = a[key]
		var bv: Variant = b[key]
		if av is Color:
			out[key] = (av as Color).lerp(bv as Color, t)
		else:
			out[key] = lerpf(float(av), float(bv), t)
	return out


func _apply(p: Dictionary, _w: float) -> void:
	sun.light_color = p.sun_color
	sun.light_energy = p.sun_energy
	sun.rotation_degrees = Vector3(p.sun_pitch, p.sun_yaw, 0.0)
	sky_material.sky_top_color = p.sky_top
	sky_material.sky_horizon_color = p.horizon
	sky_material.ground_horizon_color = p.horizon
	sky_material.sun_angle_max = 18.0
	environment.fog_light_color = p.fog
	environment.ambient_light_color = p.ambient
	environment.ambient_light_energy = p.ambient_energy
	set_meta(&"lamps", p.lamps)
	set_meta(&"motes", p.motes)
	if _cloud_material:
		_cloud_material.set_shader_parameter("lit_color", p.cloud_lit)
		_cloud_material.set_shader_parameter("shade_color", p.cloud_shade)
		_cloud_material.set_shader_parameter("sun_dir", sun.global_basis.z if sun.is_inside_tree() else sun.basis.z)
	for mat: ShaderMaterial in lamp_materials:
		var base: float = mat.get_meta(&"base_emission", 1.0)
		mat.set_shader_parameter("emission_energy", base * float(p.lamps))
	if _mote_material:
		var dusk: float = clampf(float(p.motes) - 1.0, 0.0, 1.0)
		_mote_material.albedo_color = Color(Palette.SUNSHINE_YELLOW, lerpf(0.55, 1.0, dusk))
		_mote_material.emission_energy_multiplier = lerpf(0.6, 4.0, dusk)
		_motes.emitting = float(p.motes) > 0.05


## Golden pollen motes by day; the same system becomes fireflies at dusk.
func _build_motes() -> void:
	_motes = CPUParticles3D.new()
	_motes.name = "PollenAndFireflies"
	_motes.amount = 36
	_motes.lifetime = 5.0
	_motes.preprocess = 5.0
	_motes.local_coords = false
	_motes.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	_motes.emission_box_extents = Vector3(9.0, 1.6, 9.0)
	_motes.gravity = Vector3(0.0, 0.05, 0.0)
	_motes.direction = Vector3(0.3, 0.4, 0.1)
	_motes.spread = 180.0
	_motes.initial_velocity_min = 0.05
	_motes.initial_velocity_max = 0.25
	_motes.scale_amount_min = 0.6
	_motes.scale_amount_max = 1.3
	var fade := Curve.new()
	fade.add_point(Vector2(0.0, 0.0))
	fade.add_point(Vector2(0.2, 1.0))
	fade.add_point(Vector2(0.8, 1.0))
	fade.add_point(Vector2(1.0, 0.0))
	_motes.scale_amount_curve = fade
	var quad := QuadMesh.new()
	quad.size = Vector2(0.08, 0.08)
	_mote_material = StandardMaterial3D.new()
	_mote_material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_mote_material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_mote_material.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	_mote_material.emission_enabled = true
	_mote_material.emission = Palette.SUNSHINE_YELLOW
	_mote_material.albedo_texture = _soft_dot_texture()
	quad.material = _mote_material
	_motes.mesh = quad
	add_child(_motes)


static func _soft_dot_texture() -> Texture2D:
	var g := Gradient.new()
	g.set_color(0, Color(1, 1, 1, 1))
	g.set_color(1, Color(1, 1, 1, 0))
	var tex := GradientTexture2D.new()
	tex.gradient = g
	tex.fill = GradientTexture2D.FILL_RADIAL
	tex.fill_from = Vector2(0.5, 0.5)
	tex.fill_to = Vector2(0.5, 0.0)
	tex.width = 32
	tex.height = 32
	return tex


## A ring of chunky storybook cumulus far out over the town: each cloud is a cluster of
## flattened spheres in one MultiMesh (one draw call). Seeded, so every run looks the same.
func _build_clouds() -> void:
	_clouds = Node3D.new()
	_clouds.name = "CloudRing"
	add_child(_clouds)
	_cloud_material = ShaderMaterial.new()
	_cloud_material.shader = CLOUD_SHADER
	var puff := SphereMesh.new()
	puff.radius = 1.0
	puff.height = 2.0
	puff.radial_segments = 14
	puff.rings = 7
	puff.material = _cloud_material

	var rng := RandomNumberGenerator.new()
	rng.seed = 20051
	var xforms: Array[Transform3D] = []
	var clusters := 15
	for c: int in clusters:
		var ang := TAU * (float(c) + rng.randf_range(-0.3, 0.3)) / float(clusters)
		var dist := rng.randf_range(115.0, 165.0)
		var center := Vector3(cos(ang) * dist, rng.randf_range(38.0, 62.0), sin(ang) * dist)
		var tangent := Vector3(-sin(ang), 0.0, cos(ang))
		var size := rng.randf_range(7.0, 12.0)
		var puffs := rng.randi_range(4, 7)
		for i: int in puffs:
			var along := (float(i) / float(puffs - 1) - 0.5) * size * 2.6
			var middle := 1.0 - absf(float(i) / float(puffs - 1) - 0.5) * 1.1  # tallest in the middle
			var r := size * rng.randf_range(0.55, 0.8) * middle
			var pos := center + tangent * along + Vector3(0.0, r * 0.35, 0.0) \
				+ Vector3(cos(ang), 0.0, sin(ang)) * rng.randf_range(-2.0, 2.0)
			var b := Basis.from_scale(Vector3(r * 1.15, r * 0.72, r))
			xforms.append(Transform3D(b, pos))
		# a long flat base so the cluster sits on an even belly
		xforms.append(Transform3D(Basis(Vector3.UP, ang + PI * 0.5).scaled(Vector3(size * 1.7, size * 0.32, size * 0.8)),
			center + Vector3(0.0, -size * 0.12, 0.0)))

	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.mesh = puff
	mm.instance_count = xforms.size()
	for i: int in xforms.size():
		mm.set_instance_transform(i, xforms[i])
	var mmi := MultiMeshInstance3D.new()
	mmi.name = "Clouds"
	mmi.multimesh = mm
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mmi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_clouds.add_child(mmi)
