extends "res://tests/school_block_a_test.gd"

func _run() -> void:
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	root.size = Vector2i(640, 360)
	var main := (load("res://scenes/main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	for i in range(60):
		await physics_frame
	var p := main.get("player") as CharacterBody3D
	if not await _walk(p, Vector3(6.6,0,-10.9)):
		_fail("Approach not reached")
		return
	p.set("_cam_yaw", -1.35)
	for i in range(26):
		await physics_frame
	var sky := main.get("storybook") as StorybookEnvironment
	var cam := p.get_viewport().get_camera_3d()
	if sky == null or cam == null or not sky.sun.shadow_enabled:
		_fail("Missing normal shade state")
		return
	if main.get("world").get_node_or_null("SchoolBlockA/ClaudeFacadeENV09") == null:
		_fail("Classroom unavailable")
		return
	sky.set_phase(StorybookEnvironment.Phase.AFTERNOON, true)
	paused = true
	await process_frame
	await RenderingServer.frame_post_draw
	var cam_start := cam.global_transform
	var normal := root.get_texture().get_image()
	var old_shadow := sky.sun.shadow_enabled
	sky.sun.shadow_enabled = false
	await process_frame
	await RenderingServer.frame_post_draw
	var open := root.get_texture().get_image()
	sky.sun.shadow_enabled = old_shadow
	await process_frame
	await RenderingServer.frame_post_draw
	var restored := root.get_texture().get_image()
	if cam.global_transform != cam_start or not sky.sun.shadow_enabled:
		_fail("Camera moved or shadow restore failed")
		return
	if normal.get_size() != Vector2i(640,360) or open.get_size() != Vector2i(640,360):
		_fail("Capture resolution mismatch")
		return
	if normal.save_png("res://qa_evidence/GAME15_NORMAL_SHADE.png") != OK or open.save_png("res://qa_evidence/GAME15_SUN_SHADOW_OFF.png") != OK or restored.save_png("res://qa_evidence/GAME15_RESTORED.png") != OK:
		_fail("Capture save failed")
		return
	print("GAME15 PASS: pair captured; camera fixed and original shadow setting restored before exit")
	quit(0)
