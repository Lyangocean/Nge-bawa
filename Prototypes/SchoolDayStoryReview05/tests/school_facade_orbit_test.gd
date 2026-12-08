extends "res://tests/school_block_a_test.gd"

func _run() -> void:
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	root.size = Vector2i(640, 360)
	var main := (load("res://scenes/main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	for i in range(60):
		await physics_frame
	var p := main.get("player") as CharacterBody3D
	var w := main.get("world") as Node3D
	if w.get_node_or_null("SchoolBlockA/ClaudeFacadeENV09") == null or not bool(p.get("facade_qa_camera")):
		_fail("Expected facade and scoped camera are not active")
		return
	if not await _walk(p, Vector3(8.72,0,-10.5)):
		_fail("Could not reach the veranda from the yard")
		return
	var vp := p.get_viewport()
	var cam := vp.get_camera_3d()
	var arm := cam.get_parent() as SpringArm3D
	var failures := 0
	var first := ""
	var nearest := 100.0
	var n := 0
	for action: StringName in [&"camera_right", &"camera_left"]:
		Input.action_press(action)
		for i in range(146):
			await physics_frame
			await process_frame
			n += 1
			var d := arm.get_hit_length()
			nearest = minf(nearest,d)
			for height: float in [0.06, 0.68, 1.26]:
				var target := p.global_position + Vector3.UP * height
				var screen := cam.unproject_position(target)
				var ray := PhysicsRayQueryParameters3D.create(cam.global_position, target, p.collision_mask, [p.get_rid()])
				var hit := p.get_world_3d().direct_space_state.intersect_ray(ray)
				if cam.is_position_behind(target) or not vp.get_visible_rect().has_point(screen) or not hit.is_empty():
					failures += 1
					if first.is_empty():
						first = "frame %d height %.2f screen %s hit length %.2f yaw %.2f collider=%s" % [n,height,screen,d,p.get("_cam_yaw"), hit.get("collider")]
		Input.action_release(action)
	p.set("_cam_yaw", PI/2.0)
	for i in range(30):
		await physics_frame
	if not await _walk(p, Vector3(6.6,0,-10.5)):
		_fail("Could not return to open yard")
		return
	for i in range(38):
		await physics_frame
	print("GAME10 ORBIT frames=",n," arm_min=",nearest," misses=",failures," first=",first," exit_local_pitch=",cam.rotation.x," exit_length=",arm.get_hit_length())
	quit(0 if failures == 0 and nearest < 1.5 and absf(cam.rotation.x) < 0.01 else 2)
