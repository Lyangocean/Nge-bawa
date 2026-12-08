extends "res://tests/school_block_a_test.gd"

func _run() -> void:
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	root.size = Vector2i(640, 360)
	var main := (load("res://scenes/main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	for i in range(60):
		await physics_frame
	var p := main.get("player") as CharacterBody3D
	var world := main.get("world") as Node3D
	if world.get_node_or_null("SchoolBlockA") == null or not p.is_on_floor():
		_fail("Camera test requires the preview and a grounded student")
		return
	var vp: Viewport = p.get_viewport()
	var cam: Camera3D = vp.get_camera_3d()
	if cam == null:
		_fail("Real gameplay camera was not found")
		return
	var locations := [
		["approach_oblique", Vector3(6.6,0,-10.9), -1.35, true],
		["veranda_middle", Vector3(8.72,0,-10.5), -PI/2.0, true],
		["veranda_north", Vector3(8.72,0,-13.10), -1.9, true],
		["north_west_corner", Vector3(8.72,0,-14.22), PI, false],
		["north_side", Vector3(11.5,0,-14.22), PI, false],
		["north_east_corner", Vector3(14.10,0,-14.22), PI/2.0, false],
		["rear_oblique", Vector3(14.10,0,-10.5), PI/2.0, true],
		["south_east_corner", Vector3(14.10,0,-6.78), 0.0, false],
		["south_side", Vector3(11.5,0,-6.78), 0.0, false],
		["south_west_corner", Vector3(8.72,0,-6.78), -PI/2.0, false],
		["veranda_south", Vector3(8.72,0,-7.90), -1.2, true],
		["veranda_orbit_toward_wall", Vector3(8.72,0,-10.5), PI/2.0, true],
	]
	var blocked: Array[String] = []
	for pose: Array in locations:
		if not await _walk(p, pose[1]):
			_fail("SIDE WALK STOP %s at %s" % [pose[0], p.global_position])
			return
		p.set("_cam_yaw", float(pose[2]))
		for i in range(26):
			await physics_frame
		var from := cam.global_position
		var bounds := vp.get_visible_rect()
		var seen := 0
		for height in [0.06, 0.68, 1.26]:
			var point := p.global_position + Vector3.UP * float(height)
			var q := PhysicsRayQueryParameters3D.create(from, point, p.collision_mask, [p.get_rid()])
			if not cam.is_position_behind(point) and bounds.has_point(cam.unproject_position(point)) and p.get_world_3d().direct_space_state.intersect_ray(q).is_empty():
				seen += 1
		var length := from.distance_to(p.global_position + Vector3.UP * 1.3)
		print("GAME10 CAMERA %s visible_samples=%d/3 cam_distance=%.2f" % [pose[0], seen, length])
		if seen < 3:
			blocked.append(str(pose[0]))
		if pose[3] and DisplayServer.get_name() != "headless":
			await RenderingServer.frame_post_draw
			var img := root.get_texture().get_image()
			if img.get_size() == Vector2i(640,360):
				img.save_png("res://qa_evidence/game10_%s.png" % pose[0])
	print("GAME10 WALK full perimeter and main veranda passed.")
	print("GAME10 CAMERA %s; head/center/feet not all clear: %s" % ["PASS" if blocked.is_empty() else "REVIEW", blocked])
	quit(0 if blocked.is_empty() else 2)
