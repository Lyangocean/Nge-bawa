extends "res://tests/school_block_a_test.gd"

func _run() -> void:
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	root.size = Vector2i(640,360)
	var main := (load("res://scenes/main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	for i in range(55):
		await physics_frame
	var p := main.get("player") as CharacterBody3D
	var daily := main.get_node("DailyMode")
	if daily.get("phase") != "prepare" or not p.is_on_floor():
		_fail("Expected a grounded Daily Mode home start")
		return
	var ev := InputEventKey.new()
	ev.keycode = KEY_E
	ev.pressed = true
	Input.parse_input_event(ev)
	await process_frame
	ev = InputEventKey.new()
	ev.keycode = KEY_E
	Input.parse_input_event(ev)
	p.set("_cam_yaw", -PI / 2.0)
	for i in range(22):
		await physics_frame
	if daily.get("phase") != "walk" or not await _capture("WAYPOINT"):
		_fail("Missing normal route waypoint view")
		return
	var side: Vector3 = daily.call("_stand", Vector2(0,20.3))
	if not side.is_finite():
		_fail("No ground at iron gate approach")
		return
	_stage(p,side,0.0)
	for i in range(35):
		await physics_frame
	if not p.is_on_floor() or not await _capture("IRON_GATE"):
		_fail("Missing grounded iron gate view")
		return
	for z: float in [10.8,20.0]:
		if not await _walk(p, Vector3(0,0,z)):
			_fail("Iron gate crossing failed toward %s, reached %s" % [z,p.global_position])
			return
		print("GAME19 IRON CENTER REACHED ",p.global_position)
	for x: float in [-4.2,4.2]:
		var b: Vector3 = daily.call("_stand",Vector2(x,17.4))
		if not b.is_finite():
			_fail("No ground at pier approach")
			return
		_stage(p,b,0.0)
		for i in range(18):
			await physics_frame
		for i in range(90):
			_drive(p,Vector3(0,0,-1))
			await physics_frame
		_release()
		var stop := p.global_position
		print("GAME19 PIER ",x," approach ",b," stop ",stop," grounded ",p.is_on_floor())
		if absf(stop.x-x)>0.18 or not p.is_on_floor() or stop.z<14.66 or stop.z>15.2:
			_fail("Pier did not stop player near its visible face")
			return
		if not await _walk(p,Vector3(x,0,17.4)):
			_fail("Could not back away from pier")
			return
	print("GAME19 PHYSICAL GATE: center pass both ways, adjacent pillars block and release")
	quit(0)

func _stage(p: CharacterBody3D, pos: Vector3, yaw: float) -> void:
	_release()
	p.global_position = pos
	p.velocity = Vector3.ZERO
	p.reset_physics_interpolation()
	p.set("_cam_yaw",yaw)

func _capture(tag: String) -> bool:
	await RenderingServer.frame_post_draw
	var img := root.get_texture().get_image()
	return img.get_size() == Vector2i(640,360) and img.save_png("res://qa_evidence/GAME19_" + tag + ".png") == OK
