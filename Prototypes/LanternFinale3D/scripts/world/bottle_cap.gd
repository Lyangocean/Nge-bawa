class_name BottleCap
extends Area3D
## A shiny flattened bottle cap for the Biscuit Tin. Spins and bobs, glints in the sun,
## and pops with sparkles when the student runs through it. Joins "interest_points" so
## the student glances at it when it's near.

@export var color: Color = Palette.HERO_RED
## Which placed cap this is, so a found cap stays found across sessions (-1 = not tracked).
@export var cap_id: int = -1

var _body: Node3D
var _time: float = randf() * TAU
var _taken: bool = false


func _ready() -> void:
	add_to_group(&"interest_points")
	monitoring = true
	var shape := CollisionShape3D.new()
	var sphere := SphereShape3D.new()
	sphere.radius = 0.45
	shape.shape = sphere
	shape.position.y = 0.4
	add_child(shape)

	_body = Node3D.new()
	_body.position.y = 0.45
	_body.rotation.x = PI * 0.5  # stands on edge and spins like a coin
	add_child(_body)
	var rim := MeshInstance3D.new()
	var rim_mesh := CylinderMesh.new()
	rim_mesh.top_radius = 0.17
	rim_mesh.bottom_radius = 0.19
	rim_mesh.height = 0.06
	rim_mesh.radial_segments = 21  # 21 crimps, like a real crown cap
	rim_mesh.rings = 1
	rim.mesh = rim_mesh
	rim.material_override = ToonMaterials.flat(color, 0.35)
	_body.add_child(rim)
	var face := MeshInstance3D.new()
	var face_mesh := CylinderMesh.new()
	face_mesh.top_radius = 0.135
	face_mesh.bottom_radius = 0.135
	face_mesh.height = 0.012
	face.mesh = face_mesh
	face.position.y = 0.032
	face.material_override = ToonMaterials.flat(color.lightened(0.35), 0.5)
	_body.add_child(face)
	body_entered.connect(_on_body_entered)


func _process(delta: float) -> void:
	if _taken:
		return
	_time += delta
	rotation.y += delta * 2.2
	_body.position.y = 0.45 + sin(_time * 2.4) * 0.06


func _on_body_entered(body: Node3D) -> void:
	if _taken or not body.has_method(&"celebrate"):
		return
	_taken = true
	remove_from_group(&"interest_points")
	Scrapbook.collect(&"bottle_cap", cap_id)
	body.call(&"celebrate")
	_sparkle()
	var tw := create_tween()
	tw.tween_property(_body, "scale", Vector3.ONE * 1.6, 0.12).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.parallel().tween_property(_body, "position:y", 1.2, 0.3).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	tw.tween_property(_body, "scale", Vector3.ONE * 0.01, 0.18).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
	tw.tween_interval(0.6)
	tw.tween_callback(queue_free)


func _sparkle() -> void:
	var p := CPUParticles3D.new()
	p.one_shot = true
	p.explosiveness = 1.0
	p.amount = 12
	p.lifetime = 0.6
	p.direction = Vector3.UP
	p.spread = 180.0
	p.initial_velocity_min = 1.5
	p.initial_velocity_max = 3.0
	p.gravity = Vector3(0.0, -2.0, 0.0)
	p.position.y = 0.6
	var quad := QuadMesh.new()
	quad.size = Vector2(0.09, 0.09)
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	mat.albedo_color = Palette.SUNSHINE_YELLOW
	mat.albedo_texture = StorybookEnvironment._soft_dot_texture()
	mat.emission_enabled = true
	mat.emission = Palette.SUNSHINE_YELLOW
	mat.emission_energy_multiplier = 2.0
	quad.material = mat
	p.mesh = quad
	add_child(p)
	p.emitting = true
