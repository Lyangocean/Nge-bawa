extends SceneTree

const CAPTURE := "res://qa_evidence/school_block_a_640x360.png"
const MOVE: Array[StringName] = [&"move_left", &"move_right", &"move_forward", &"move_back"]

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	root.size = Vector2i(640, 360)
	var main := (load("res://scenes/main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	for i in range(60):
		await physics_frame
	var p := main.get("player") as CharacterBody3D
	var world := main.get("world") as Node3D
	if world.get_node_or_null("SchoolBlockA") == null or not p.is_on_floor() or absf(p.global_position.x - 6.6) > 0.2:
		_fail("School block or preview spawn unavailable at %s" % p.global_position)
		return
	if DisplayServer.get_name() != "headless":
		await RenderingServer.frame_post_draw
		var img := root.get_texture().get_image()
		if img.get_size() != Vector2i(640,360) or img.save_png(CAPTURE) != OK:
			_fail("Failed to capture 640x360")
			return
		print("BLOCK_A CAPTURE ", img.get_size())
	for target: Vector3 in [Vector3(8.72, 0, -10.5), Vector3(8.72,0,-13.20), Vector3(8.72,0,-7.80), Vector3(8.72,0,-10.5)]:
		if not await _walk(p, target):
			_fail("Walking stalled at %s approaching %s" % [p.global_position, target])
			return
	for i in range(85):
		_drive(p, Vector3(1,0,0))
		await physics_frame
	_release()
	if p.global_position.x > 9.61 or p.global_position.x < 9.30 or not p.is_on_floor():
		_fail("Closed doorway did not stop the player at wall: %s" % p.global_position)
		return
	print("BLOCK_A PLAYABLE PASS: approach, both ways on veranda, closed door; stopped at ", p.global_position)
	quit(0)

func _walk(p: CharacterBody3D, target: Vector3) -> bool:
	for i in range(225):
		var delta := (target - p.global_position) * Vector3(1,0,1)
		if delta.length() < 0.17:
			_release()
			return p.is_on_floor()
		_drive(p, delta.normalized() * minf(delta.length() * 2.5, 1.0))
		await physics_frame
		if not p.global_position.is_finite() or absf(p.global_position.y) > 0.26:
			return false
	return false

func _drive(p: CharacterBody3D, dir: Vector3) -> void:
	var local := dir.rotated(Vector3.UP, -float(p.get("_cam_yaw")))
	_release()
	if absf(local.x) > 0.03:
		Input.action_press(MOVE[0] if local.x < 0 else MOVE[1], absf(local.x))
	if absf(local.z) > 0.03:
		Input.action_press(MOVE[2] if local.z < 0 else MOVE[3], absf(local.z))

func _release() -> void:
	for a: StringName in MOVE:
		Input.action_release(a)

func _fail(message: String) -> void:
	_release()
	printerr("BLOCK_A PLAYABLE FAIL: ", message)
	quit(1)
