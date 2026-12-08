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
	# Rendered mesh bounds only, independent of the camera collision rays.
	var new_roof := AABB()
	var started := false
	var school := w.get_node("SchoolBlockA/ClaudeFacadeENV09")
	for n: Node in school.find_children("*", "MeshInstance3D", true, false):
		var m := n as MeshInstance3D
		if "roof" in str(m.name).to_lower() and m.mesh != null:
			var b: AABB = m.global_transform * m.mesh.get_aabb()
			new_roof = new_roof.merge(b) if started else b
			started = true
			print("GAME11 NEW_ROOF ", m.name, " ", b)
	if started:
		var rank := []
		for n: Node in w.find_children("*", "MeshInstance3D", true, false):
			var m := n as MeshInstance3D
			if not school.is_ancestor_of(m) and not w.get_node("SchoolBlockA").is_ancestor_of(m) and m.mesh != null:
				var b: AABB = m.global_transform * m.mesh.get_aabb()
				var sep := Vector3(maxf(maxf(b.position.x - new_roof.end.x, new_roof.position.x - b.end.x), 0),maxf(maxf(b.position.y - new_roof.end.y, new_roof.position.y - b.end.y),0),maxf(maxf(b.position.z - new_roof.end.z, new_roof.position.z - b.end.z),0))
				if "roof" in str(m.name).to_lower() and sep.length() < 14:
					rank.append([sep.length(), str(m.name), b])
				elif b.intersects(new_roof):
					print("GAME11 NEAR_MESH_AABB ",m.name," ",b)
		rank.sort_custom(func(a, b): return a[0] < b[0])
		for q in rank.slice(0, 12):
			print("GAME11 BACKGROUND_ROOF gap=",q[0]," ",q[1]," ",q[2])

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
					var obstacle := hit.get("collider") as Node
					var why := str(obstacle.get_path()) if is_instance_valid(obstacle) else "framing"
					print("GAME11 BLOCK frame=",n," point=",height," hit=",why," world=",hit.get("position")," arm=",d," screen=",screen)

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
