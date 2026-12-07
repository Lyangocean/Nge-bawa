class_name GrassTufts
extends Node3D
## Wind-swayed grass tufts (style kit "grass cards") on the football turf, the lawns and
## under the banyan. Tufts are tiny geometry fans, not textures, drawn as MultiMesh chunks
## that hide past VISIBLE_DISTANCE so phones only draw the grass near the camera.
## Every tuft is dropped onto real floor with a raycast, so none float or sink.

const GRASS_SHADER: Shader = preload("res://shaders/grass_wind.gdshader")
const FLOWER_SHADER: Shader = preload("res://shaders/flower_wind.gdshader")
## Share of tufts that get a flower beside them (the kit's meadow is speckled with them).
const FLOWER_SHARE := 0.22
## White daisy, buttercup, lilac, peach: the 60-30-10 palette's light accents.
const FLOWER_COLORS: Array[Color] = [
	Color(1.0, 0.98, 0.94), Color(1.0, 0.84, 0.27), Color(0.70, 0.62, 0.95), Color(1.0, 0.72, 0.62),
]
const CHUNK_SIZE := 16.0
const VISIBLE_DISTANCE := 42.0
const BLADES := 5

## Mesh name -> how to scatter on it. "edge" pulls tufts toward the borders (keeps the
## middle of the pitch playable); "ring" scatters around the canopy's centre.
const REGIONS: Dictionary[String, Dictionary] = {
	"Football_GreenTurf": {"count": 700, "edge": 2.5, "inset": 0.3},
	"OpenWorld_NorthLawn": {"count": 900, "edge": 0.0, "inset": 1.0},
	"OpenWorld_WestLawn": {"count": 800, "edge": 0.0, "inset": 1.0},
	"Banyan_CanopySun": {"count": 380, "ring": true},
}

var tuft_count: int = 0
var flower_count: int = 0
var _material: ShaderMaterial
var _flower_material: ShaderMaterial
var _flower_mesh: ArrayMesh


func build(world: Node3D, space: PhysicsDirectSpaceState3D) -> void:
	_material = ShaderMaterial.new()
	_material.shader = GRASS_SHADER
	_material.set_shader_parameter("root_color", Palette.MEADOW_BASE.darkened(0.12))
	_material.set_shader_parameter("tip_color", Palette.MEADOW_SUN)
	_material.set_shader_parameter("shadow_fill", 0.45)
	_flower_material = ShaderMaterial.new()
	_flower_material.shader = FLOWER_SHADER
	_flower_material.set_shader_parameter("stem_color", Palette.MEADOW_BASE.darkened(0.08))
	_flower_material.set_shader_parameter("centre_color", Palette.SUNSHINE_YELLOW)
	_flower_material.set_shader_parameter("shadow_fill", 0.5)
	_flower_mesh = _flower_mesh_build()
	var mesh := _tuft_mesh()
	var rng := RandomNumberGenerator.new()
	rng.seed = 1998
	var chunks: Dictionary[Vector2i, Array] = {}
	for mesh_name: String in REGIONS:
		var target := world.find_child(mesh_name, true, false) as MeshInstance3D
		if target == null:
			continue
		var cfg: Dictionary = REGIONS[mesh_name]
		var box := target.global_transform * target.get_aabb()
		var points: Array[Vector3] = _ring_points(box, cfg, rng, space) if cfg.get("ring", false) \
			else _region_points(box, cfg, rng, space)
		for p: Vector3 in points:
			var key := Vector2i(floori(p.x / CHUNK_SIZE), floori(p.z / CHUNK_SIZE))
			if not chunks.has(key):
				chunks[key] = []
			chunks[key].append(p)
	for key: Vector2i in chunks:
		_add_chunk(chunks[key], mesh, rng)


## Random points inside the mesh's footprint that land on top of it (edge-biased if asked).
func _region_points(box: AABB, cfg: Dictionary, rng: RandomNumberGenerator,
		space: PhysicsDirectSpaceState3D) -> Array[Vector3]:
	var out: Array[Vector3] = []
	var inset: float = cfg.get("inset", 0.5)
	var edge: float = cfg.get("edge", 0.0)
	var top := box.end.y
	var tries := 0
	while out.size() < int(cfg.count) and tries < int(cfg.count) * 6:
		tries += 1
		var x := rng.randf_range(box.position.x + inset, box.end.x - inset)
		var z := rng.randf_range(box.position.z + inset, box.end.z - inset)
		if edge > 0.0:
			var d := minf(minf(x - box.position.x, box.end.x - x), minf(z - box.position.z, box.end.z - z))
			if rng.randf() > 0.18 + 0.82 * exp(-d / edge):
				continue
		var hit := _drop(space, Vector3(x, top + 2.0, z))
		if hit == Vector3.INF or absf(hit.y - top) > 0.35:
			continue  # landed on a bench, a goal frame or a path that sits above the turf
		out.append(hit)
	return out


## Points in a ring under a tree canopy, kept to the lowest floor found there.
func _ring_points(box: AABB, cfg: Dictionary, rng: RandomNumberGenerator,
		space: PhysicsDirectSpaceState3D) -> Array[Vector3]:
	var centre := box.get_center()
	var radius := minf(box.size.x, box.size.z) * 0.5
	var hits: Array[Vector3] = []
	for i: int in int(cfg.count) * 2:
		var a := rng.randf() * TAU
		var r := lerpf(radius * 0.25, radius * 1.05, sqrt(rng.randf()))
		var hit := _drop(space, Vector3(centre.x + cos(a) * r, box.position.y + 1.0, centre.z + sin(a) * r))
		if hit != Vector3.INF:
			hits.append(hit)
	if hits.is_empty():
		return hits
	var ys: Array[float] = []
	for h: Vector3 in hits:
		ys.append(h.y)
	ys.sort()
	var ground: float = ys[int(ys.size() * 0.2)]
	var out: Array[Vector3] = []
	for h: Vector3 in hits:
		if absf(h.y - ground) < 0.2 and out.size() < int(cfg.count):
			out.append(h)
	return out


## Raycast straight down onto upward-facing floor. Returns the hit point, or Vector3.INF on a miss.
func _drop(space: PhysicsDirectSpaceState3D, from: Vector3) -> Vector3:
	var q := PhysicsRayQueryParameters3D.create(from, from + Vector3.DOWN * 12.0)
	var hit := space.intersect_ray(q)
	if hit.is_empty() or (hit.normal as Vector3).y < 0.85:
		return Vector3.INF
	return hit.position


func _add_chunk(points: Array, mesh: ArrayMesh, rng: RandomNumberGenerator) -> void:
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = mesh
	mm.instance_count = points.size()
	var centre := Vector3.ZERO
	for p: Vector3 in points:
		centre += p
	centre /= float(points.size())
	for i: int in points.size():
		var p: Vector3 = points[i]
		var s := rng.randf_range(0.7, 1.35)
		var b := Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3(s, s * rng.randf_range(0.85, 1.2), s))
		mm.set_instance_transform(i, Transform3D(b, p - centre))
		var warm := rng.randf()
		mm.set_instance_color(i, Color(0.92 + warm * 0.12, 0.95 + warm * 0.06, 0.9 + (1.0 - warm) * 0.08))
	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = mm
	mmi.material_override = _material
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mmi.visibility_range_end = VISIBLE_DISTANCE
	mmi.visibility_range_end_margin = 4.0
	add_child(mmi)
	mmi.global_position = centre
	tuft_count += points.size()
	_add_flowers(points, centre, rng)


## A flower beside some of the tufts, in small same-colour clusters like real meadows.
func _add_flowers(points: Array, centre: Vector3, rng: RandomNumberGenerator) -> void:
	var picks: Array[Transform3D] = []
	var colors: Array[Color] = []
	for p: Vector3 in points:
		if rng.randf() > FLOWER_SHARE:
			continue
		var col: Color = FLOWER_COLORS[int(absf(sin(p.x * 0.31 + p.z * 0.17)) * 997.0) % FLOWER_COLORS.size()]
		var offset := Vector3(rng.randf_range(-0.12, 0.12), 0.0, rng.randf_range(-0.12, 0.12))
		var s := rng.randf_range(0.8, 1.25)
		picks.append(Transform3D(Basis(Vector3.UP, rng.randf() * TAU).scaled(Vector3.ONE * s), p + offset - centre))
		colors.append(col.lerp(Color.WHITE, rng.randf() * 0.15))
	if picks.is_empty():
		return
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_colors = true
	mm.mesh = _flower_mesh
	mm.instance_count = picks.size()
	for i: int in picks.size():
		mm.set_instance_transform(i, picks[i])
		mm.set_instance_color(i, colors[i])
	var mmi := MultiMeshInstance3D.new()
	mmi.multimesh = mm
	mmi.material_override = _flower_material
	mmi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	mmi.visibility_range_end = VISIBLE_DISTANCE
	mmi.visibility_range_end_margin = 4.0
	add_child(mmi)
	mmi.global_position = centre
	flower_count += picks.size()


## One flower: a thin stem, then a 5-petal star facing up with a warm centre. UV.x = 2 marks
## petal vertices for the shader, UV.y = 2 marks the centre.
static func _flower_mesh_build() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_normal(Vector3.UP)
	var h := 0.26
	var top := Vector3(0.0, h, 0.0)
	for side: Vector3 in [Vector3(0.008, 0, 0), Vector3(0, 0, 0.008)]:
		st.set_uv(Vector2(0.0, 0.0)); st.add_vertex(-side)
		st.set_uv(Vector2(1.0, 0.0)); st.add_vertex(side)
		st.set_uv(Vector2(0.5, 1.0)); st.add_vertex(top)
	var petals := 5
	var r := 0.085
	for i: int in petals:
		var a0 := TAU * float(i) / float(petals)
		var tip := Vector3(cos(a0), 0.0, sin(a0)) * r + top + Vector3.UP * 0.03
		var l := Vector3(cos(a0 - 0.5), 0.0, sin(a0 - 0.5)) * r * 0.55 + top
		var rr := Vector3(cos(a0 + 0.5), 0.0, sin(a0 + 0.5)) * r * 0.55 + top
		for v: Vector3 in [top, l, tip, top, tip, rr]:
			st.set_uv(Vector2(2.0, 0.0))
			st.add_vertex(v)
	for i: int in 6:  # warm centre disc, a hair above the petals
		var a := TAU * float(i) / 6.0
		var b := TAU * float(i + 1) / 6.0
		for v: Vector3 in [top, Vector3(cos(a), 0, sin(a)) * 0.026 + top, Vector3(cos(b), 0, sin(b)) * 0.026 + top]:
			st.set_uv(Vector2(2.0, 2.0))
			st.add_vertex(v + Vector3.UP * 0.008)
	return st.commit()


## One tuft: BLADES thin triangles fanned around the root, leaning outward. UV.y = 0 at the
## root and 1 at the tip (the shader uses it for the colour gradient and the wind weight).
static func _tuft_mesh() -> ArrayMesh:
	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	st.set_normal(Vector3.UP)
	for i: int in BLADES:
		var a := TAU * float(i) / float(BLADES) + 0.4 * float(i % 2)
		var out_dir := Vector3(cos(a), 0.0, sin(a))
		var side := Vector3(-out_dir.z, 0.0, out_dir.x) * 0.028
		var root := out_dir * 0.025
		var height := 0.2 + 0.1 * float((i * 7) % 3) / 2.0
		var tip := out_dir * (0.07 + 0.03 * float(i % 2)) + Vector3.UP * height
		st.set_uv(Vector2(0.0, 0.0))
		st.add_vertex(root - side)
		st.set_uv(Vector2(1.0, 0.0))
		st.add_vertex(root + side)
		st.set_uv(Vector2(0.5, 1.0))
		st.add_vertex(tip)
	return st.commit()
