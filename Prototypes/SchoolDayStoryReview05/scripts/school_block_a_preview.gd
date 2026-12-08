extends Node3D

const SITE := Vector3(11.5, 0, -10.5)
const TURN := -PI / 2.0

static func site_is_clear(p: CharacterBody3D) -> bool:
	var space := p.get_world_3d().direct_space_state
	for x in [8.05, 8.725, 11.5, 13.15]:
		for z in [-13.42, -10.5, -7.58]:
			var pt := Vector3(x, 0, z)
			var ray := PhysicsRayQueryParameters3D.create(pt + Vector3.UP * 0.65, pt - Vector3.UP * 0.35, p.collision_mask, [p.get_rid()])
			var hit := space.intersect_ray(ray)
			if hit.is_empty() or absf(hit.position.y) > 0.15 or hit.normal.y < 0.9:
				print("BLOCK_A SITE unsupported at ", pt, " hit ", hit)
				return false
	var footprint := BoxShape3D.new()
	footprint.size = Vector3(5.35, 3.2, 6.15)
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = footprint
	query.transform.origin = Vector3(10.78, 1.78, -10.5)
	query.exclude = [p.get_rid()]
	query.collision_mask = p.collision_mask
	var overlap := space.intersect_shape(query, 1)
	if not overlap.is_empty():
		print("BLOCK_A SITE overlap ", overlap)
		return false
	print("BLOCK_A SITE PASS ground and occupancy")
	return true

func _ready() -> void:
	var cream := Color("#e2cda7")
	var timber := Color("#734b37")
	var blue := Color("#627d74")
	var shade := Color("#354948")
	_box("Front wall", Vector3(0, 1.325, 1.63), Vector3(6, 2.65, 0.14), cream, true)
	_box("Rear wall", Vector3(0, 1.325, -1.63), Vector3(6, 2.65, 0.14), cream, true)
	for side in [-1.0, 1.0]:
		_box("Side wall", Vector3(side * 2.93, 1.325, 0), Vector3(0.14, 2.65, 3.16), cream, true)
		var roof := _box("Pitched roof", Vector3(0, 3.035, side * 0.873), Vector3(6.24, 0.09, 1.91), blue)
		roof.rotation.x = side * atan2(0.8, 1.7)
		for j in range(16):
			var rib := _box("Roof seam", Vector3(-2.94 + j * 0.392, 0.059, 0), Vector3(0.025, 0.028, 1.91), shade)
			remove_child(rib)
			roof.add_child(rib)
		_box("Veranda post", Vector3(side * 3.10, 1.105, 3.25), Vector3(0.14, 2.21, 0.14), timber, true)
		_box("Window frame", Vector3(side * 1.72, 1.49, 1.72), Vector3(1.18, 0.91, 0.08), timber)
		_box("Window glass", Vector3(side * 1.72, 1.49, 1.768), Vector3(1.04, 0.77, 0.028), shade)
		_box("Window mullion", Vector3(side * 1.72, 1.49, 1.79), Vector3(0.035, 0.77, 0.025), cream)
	_box("Closed doorway", Vector3(0, 1.05, 1.719), Vector3(0.95, 2.1, 0.035), timber)
	_box("Door panel", Vector3(0, 1.035, 1.742), Vector3(0.83, 2.02, 0.025), shade)
	_box("Door handle", Vector3(0.29, 1.06, 1.758), Vector3(0.11, 0.035, 0.026), cream)
	_box("Veranda roof", Vector3(0, 2.46, 2.525), Vector3(6.2, 0.11, 1.65), blue)
	_box("Veranda floor", Vector3(0, -0.026, 2.525), Vector3(6.06, 0.064, 1.65), Color("#ad9274"))
	_box("Bench seat", Vector3(-1.15, 0.225, 1.95), Vector3(1.50, 0.45, 0.30), timber, true)
	for x in [-1.94, -1.02]:
		_box("Bench leg", Vector3(x, 0.16, 1.93), Vector3(0.1, 0.32, 0.26), timber)
	var pot := MeshInstance3D.new()
	pot.name = "DrinkingWaterPot"
	var form := SphereMesh.new()
	form.radial_segments = 12
	form.rings = 6
	form.radius = 0.185
	form.height = 0.45
	pot.mesh = form
	pot.material_override = _material(Color("#a95d46"))
	pot.position = Vector3(1.5, 0.23, 1.94)
	add_child(pot)
	_box("Pot invisible collider", Vector3(2.62, 0.25, 1.96), Vector3(0.36, 0.50, 0.36), cream, true).hide()
	_box("Pot lid", Vector3(1.5, 0.452, 1.94), Vector3(0.19, 0.028, 0.19), timber)
	# Replace the entire blockout visual, but retain explicit QA collision geometry.
	for placeholder in get_children():
		if placeholder is MeshInstance3D:
			placeholder.hide()
	var asset := preload("res://assets/art/SchoolBlockA_ENV09.glb").instantiate()
	asset.name = "ClaudeFacadeENV09"
	add_child(asset)
	if "--storybook" in OS.get_cmdline_user_args() or "--storybook-refinement" in OS.get_cmdline_user_args():
		print("GAME12 storybook surfaces: ", apply_storybook_preview(asset, "--storybook-refinement" in OS.get_cmdline_user_args()))
	print("GAME10 ART ENV09 scene active")


func _material(tint: Color) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = tint
	m.roughness = 0.92
	return m

func _box(label: String, position_local: Vector3, extent: Vector3, tint: Color, solid: bool = false) -> MeshInstance3D:
	var panel := MeshInstance3D.new()
	panel.name = label
	var box := BoxMesh.new()
	box.size = extent
	panel.mesh = box
	panel.material_override = _material(tint)
	panel.position = position_local
	add_child(panel)
	if solid:
		var body := StaticBody3D.new()
		var col := CollisionShape3D.new()
		var shape := BoxShape3D.new()
		shape.size = extent
		col.shape = shape
		body.add_child(col)
		panel.add_child(body)
	return panel

# Only used by this isolated QA copy; never changes the imported resource.
func apply_storybook_preview(asset: Node, refinement: bool = false) -> int:
	var changed := 0
	for child in asset.find_children("*", "MeshInstance3D", true, false):
		var mi := child as MeshInstance3D
		for i in range(mi.mesh.get_surface_count()):
			var base := mi.get_active_material(i) as BaseMaterial3D
			if base == null:
				continue
			var key := str(mi.name) + "/" + base.resource_name
			var swatches := {
				"Shell_ClassroomBay/MAT_PlasterCream": "#80a7a2",
				"Shell_ClassroomBay/MAT_PaintMutedGreenLight": "#b68b57",
				"Shell_PlinthBand/MAT_PlasterBase": "#4e7771",
				"Shell_PlinthBand/MAT_PaintDustyBlueGreen": "#4e7771",
				"Door_Recess_Frame/MAT_PaintMutedGreen": "#b28a58",
				"Window_Band_Segmented/MAT_PaintMutedGreen": "#b9915e",
				"Window_Band_Segmented/MAT_TimberDark": "#98744e",
				"Veranda_Posts_OutsideWidth/MAT_Timber": "#ac8255",
				"Veranda_FrontBeam/MAT_TimberDark": "#a17a52",
			}
			if swatches.has(key):
				var finish := base.duplicate() as BaseMaterial3D
				var refinements := {"#80a7a2":"#7bb198", "#b68b57":"#c19559", "#4e7771":"#4b846b", "#b28a58":"#bd935a", "#b9915e":"#c49a60", "#98744e":"#a47d50", "#ac8255":"#b88b57", "#a17a52":"#ad8354"}
				var hex: String = swatches[key]
				finish.albedo_color = Color(refinements.get(hex, hex) if refinement else hex)
				mi.set_surface_override_material(i, finish)
				changed += 1
	return changed
