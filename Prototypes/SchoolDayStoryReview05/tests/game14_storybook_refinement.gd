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
	var world := main.get("world") as Node3D
	var block := world.get_node("SchoolBlockA")
	var asset := block.get_node("ClaudeFacadeENV09")
	await RenderingServer.frame_post_draw
	var old_count: int = block.apply_storybook_preview(asset)
	if old_count != 9:
		_fail("Original material count mismatch")
		return
	await process_frame
	await RenderingServer.frame_post_draw
	var original := root.get_texture().get_image()
	if original.get_size() != Vector2i(640,360) or original.save_png("res://qa_evidence/GAME14_FIRST.png") != OK:
		_fail("Baseline capture failed")
		return
	var count: int = block.apply_storybook_preview(asset, true)
	if count != 9:
		_fail("Not enough recognized material surfaces: %s" % count)
		return
	await process_frame
	await RenderingServer.frame_post_draw
	var variant := root.get_texture().get_image()
	if variant.get_size() != Vector2i(640,360) or variant.save_png("res://qa_evidence/GAME14_REFINEMENT.png") != OK:
		_fail("Candidate capture failed")
		return
	print("GAME14 CAPTURE PASS; changed surfaces: ", count)
	quit(0)
