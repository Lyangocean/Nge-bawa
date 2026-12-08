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
	var world := main.get("world") as Node3D
	var door := world.find_child("House_1_Door", true, false) as MeshInstance3D
	var facade := world.find_child("House_1_GF", true, false) as MeshInstance3D
	if door == null or facade == null:
		_fail("Missing existing residential meshes")
		return
	var b := door.global_transform * door.get_aabb()
	var center := b.get_center()
	print("GAME24 DOOR ",b," FACADE ",facade.global_transform * facade.get_aabb())
	var start: Vector3 = daily.call("_stand",Vector2(1.7,23.0))
	if not start.is_finite():
		_fail("Street staging unsupported")
		return
	p.global_position = start
	p.velocity = Vector3.ZERO
	p.reset_physics_interpolation()
	p.set("_cam_yaw",PI)
	for i in range(23):
		await physics_frame
	var target := Vector3(center.x,0,center.z-1.65)
	for point: Vector3 in [Vector3(6.8,0,23),Vector3(12.0,0,23),Vector3(center.x,0,23),Vector3(center.x,0,25.2),target]:
		if not await _walk(p,point):
			print("GAME24 WALK BLOCKED going to ",point," at ",p.global_position)
			for j in range(p.get_slide_collision_count()):
				var c := p.get_slide_collision(j)
				print("GAME24 CONTACT ",c.get_position()," ", c.get_collider().name)
			await _capture_pair(main,daily)
			quit(2)
			return
		print("GAME24 WAYPOINT ",p.global_position)
	if not await _capture_pair(main,daily):
		_fail("Capture pair failed")
		return
	print("GAME24 EXTERIOR PASS position=",p.global_position," door=",center," no interaction tested")
	quit(0)

func _capture_pair(main: Node,daily: Node) -> bool:
	var layer: CanvasLayer
	for node in daily.get_children():
		if node is CanvasLayer:
			layer = node
			break
	var touch = main.get("touch")
	var touch_was_visible: bool = touch != null and touch.visible
	paused = true
	await RenderingServer.frame_post_draw
	var normal := root.get_texture().get_image()
	if layer != null:
		layer.hide()
	if touch_was_visible:
		touch.hide()
	await process_frame
	await RenderingServer.frame_post_draw
	var clean := root.get_texture().get_image()
	if layer != null:
		layer.show()
	if touch_was_visible:
		touch.show()
	paused = false
	return normal.get_size() == Vector2i(640,360) and clean.get_size() == Vector2i(640,360) and normal.save_png("res://qa_evidence/GAME24_HOUSE_NORMAL.png") == OK and clean.save_png("res://qa_evidence/GAME24_HOUSE_CLEAN.png") == OK
