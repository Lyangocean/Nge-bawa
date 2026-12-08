extends "res://tests/school_block_a_test.gd"

func _run() -> void:
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	root.size = Vector2i(640,360)
	var main := (load("res://scenes/main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	for i in range(60):
		await physics_frame
	var p := main.get("player") as CharacterBody3D
	var sky := main.get("storybook") as StorybookEnvironment
	if sky == null or DisplayServer.get_name() == "headless":
		_fail("Rendered QA required")
		return
	sky.set_phase(StorybookEnvironment.Phase.AFTERNOON, true)
	for target: Vector3 in [Vector3(8.72,0,-10.5),Vector3(8.72,0,-7.88)]:
		if not await _walk(p,target):
			_fail("Pot lane inaccessible at %s" % p.global_position)
			return
	p.set("_cam_yaw", -1.35)
	for i in range(24):
		await physics_frame
	if not await _capture("LANE"):
		_fail("Lane screenshot failed")
		return
	for i in range(65):
		var dz := clampf((-7.88 - p.global_position.z) * 4.0, -0.28, 0.28)
		_drive(p, Vector3(1,0,dz))
		await physics_frame
	_release()
	for i in range(18):
		await physics_frame
	var stop := p.global_position
	var hits: Array[String] = []
	for j in range(p.get_slide_collision_count()):
		var node := p.get_slide_collision(j).get_collider() as Node
		if node != null:
			hits.append(str(node.get_parent().name))
	print("GAME17 CONTACT ",stop, " inward limit at visible pot x=9.36; resting colliders ",hits)
	if stop.x < 8.95 or stop.x > 9.18 or absf(stop.z + 7.88) > 0.17 or not p.is_on_floor():
		_fail("Unexpected contact or floor loss")
		return
	if not await _capture("CONTACT"):
		_fail("Contact screenshot failed")
		return
	for target: Vector3 in [Vector3(8.65,0,-7.88),Vector3(8.65,0,-7.30),Vector3(8.80,0,-7.30),Vector3(8.65,0,-7.88),Vector3(8.65,0,-10.50)]:
		if not await _walk(p,target):
			_fail("Departure stalled at %s toward %s" % [p.global_position,target])
			return
		if absf(target.z + 7.30) < 0.02 and target.x > 8.7:
			if not await _capture("SIDE"):
				_fail("Side screenshot failed")
				return
	print("GAME17 MOVEMENT PASS: stable close approach, side and departure")
	quit(0)

func _capture(label: String) -> bool:
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	return img.get_size() == Vector2i(640,360) and img.save_png("res://qa_evidence/GAME17_" + label + ".png") == OK
