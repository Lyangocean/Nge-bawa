extends "res://tests/school_block_a_test.gd"

func _run() -> void:
	var main := (load("res://scenes/main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	for i in range(55):
		await physics_frame
	var p := main.get("player") as CharacterBody3D
	var daily := main.get_node("DailyMode")
	var anchors: Dictionary = daily.get("anchors")
	if not anchors.has("classroom"):
		_fail("Daily classroom anchor not found")
		return
	p.global_position = anchors["classroom"]
	p.velocity = Vector3.ZERO
	p.reset_physics_interpolation()
	for i in range(25):
		await physics_frame
	if not p.is_on_floor():
		_fail("Unsupported classroom start")
		return
	print("GAME25 CLASSROOM START ",p.global_position)
	var route: Array[Vector3] = [Vector3(3.9,0,-14.0),Vector3(3.9,0,-8.3),Vector3(3.9,0,-2.4),Vector3(3.2,0,3.4),Vector3(1.7,0,8.8),Vector3(1.7,0,14.6),Vector3(1.7,0,20.3),Vector3(1.7,0,23.0),Vector3(6.8,0,23.0),Vector3(12.0,0,23.0),Vector3(18.5,0,23.0),Vector3(18.5,0,25.2),Vector3(18.5,0,27.33)]
	for target: Vector3 in route:
		if not await _walk(p,target):
			for j in range(p.get_slide_collision_count()):
				var c := p.get_slide_collision(j)
				print("GAME25 CONTACT ",c.get_position()," normal ",c.get_normal()," object ",c.get_collider().name)
			_fail("GAME25 blocked from %s to %s" % [p.global_position,target])
			return
		print("GAME25 REACHED ",p.global_position)
	print("GAME25 CLASSROOM TO EXISTING HOUSE EXTERIOR=PASS; physical only")
	quit(0)
