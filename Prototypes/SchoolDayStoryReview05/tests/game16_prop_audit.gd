extends "res://tests/school_block_a_test.gd"

func _run() -> void:
	var main := (load("res://scenes/main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	for i in range(60):
		await physics_frame
	var p := main.get("player") as CharacterBody3D
	var block := (main.get("world") as Node3D).get_node_or_null("SchoolBlockA")
	if block == null or not p.is_on_floor():
		_fail("Missing classroom or floor")
		return
	var asset := block.get_node("ClaudeFacadeENV09")
	for stem: String in ["Prop_Bench_Wooden", "Prop_WaterPot_ReOh"]:
		var obj := asset.find_child(stem, true, false)
		if obj == null:
			_fail("Missing prop " + stem)
			return
		var meshes: Array[Node] = obj.find_children("*", "MeshInstance3D", true, false)
		if obj is MeshInstance3D:
			meshes.push_front(obj)
		if meshes.is_empty():
			_fail("Missing visual mesh " + stem)
			return
		var b: AABB
		for j in range(meshes.size()):
			var m := meshes[j] as MeshInstance3D
			var wb := m.global_transform * m.get_aabb()
			b = wb if j == 0 else b.merge(wb)
		print("GAME16 VIS ", stem, " bounds ", b)
		for n in [0.2, 0.5, 0.8]:
			_probe(p, Vector3(b.position.x - 0.35, b.position.y + b.size.y * 0.55, b.position.z + b.size.z * n), b.end.x + 0.09)
	for n in block.get_children():
		if not ("Bench" in str(n.name) or "Pot" in str(n.name)):
			continue
		for c in n.find_children("*", "CollisionShape3D", true, false):
			var cs := c as CollisionShape3D
			var s := cs.shape as BoxShape3D
			print("GAME16 COLLIDER ", n.name, " center ", cs.global_position, " bounds ", cs.global_transform * AABB(-s.size * 0.5, s.size))
			_probe(p, cs.global_position - Vector3(0.7, 0, 0), cs.global_position.x + 0.1)
	for target: Vector3 in [Vector3(8.72,0,-10.5),Vector3(8.72,0,-13.20),Vector3(8.72,0,-7.80),Vector3(8.72,0,-10.5),Vector3(6.6,0,-10.5),Vector3(8.72,0,-10.5)]:
		if not await _walk(p, target):
			_fail("Route stalls toward %s at %s" % [target, p.global_position])
			return
		print("GAME16 WALK ", target, " reached ", p.global_position)
	for i in range(85):
		_drive(p, Vector3(1,0,0))
		await physics_frame
	_release()
	if p.global_position.x > 9.61 or p.global_position.x < 9.30 or not p.is_on_floor():
		_fail("Closed doorway invalid at %s" % p.global_position)
		return
	print("GAME16 ROUTE PASS, closed door stops at ", p.global_position)
	quit(0)

func _probe(p: CharacterBody3D, a: Vector3, x_end: float) -> void:
	var ray := PhysicsRayQueryParameters3D.create(a, Vector3(x_end,a.y,a.z), p.collision_mask, [p.get_rid()])
	var hit := p.get_world_3d().direct_space_state.intersect_ray(ray)
	if hit.is_empty():
		print("GAME16 RAY ", a, " to x=", x_end, " MISS")
	else:
		var collider := hit.collider as Node
		print("GAME16 RAY ", a, " to x=", x_end, " HIT ", collider.get_parent().name, " at ", hit.position)
