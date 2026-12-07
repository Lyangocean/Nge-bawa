extends SceneTree
## Run from the preview with --headless --script res://tests/caretaker_scene.gd -- --test-scene-memory --touch
var _main: Node3D
var _slice: Node
var _player: CharacterBody3D
var _baseline: Dictionary
var _results: Array[String] = []

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	_main = load("res://scenes/main.tscn").instantiate() as Node3D
	root.add_child(_main)
	for _i: int in range(30):
		await physics_frame
	_player = _main.get("player")
	for node: Node in _main.get_children():
		if node.get_script() is Script and node.get_script().resource_path.ends_with("first_rain_slice.gd"):
			_slice = node
	if _slice == null:
		_fail("missing slice")
		return
	if "--caretaker-preview" in OS.get_cmdline_user_args():
		var saved: RefCounted = _slice.get("_checkpoint")
		if _slice.get("_open") != 7 or _slice.get("_tree_choice") != 0 or _slice.get("_caretaker") == null or not saved.call("load_checkpoint").is_empty():
			_fail("preview did not open on the recorded banyan choice without a save")
			return
		print("CARETAKER_PREVIEW_START=PASS")
		quit()
		return

	if "--preview-turn-marker" in OS.get_cmdline_user_args():
		var saved: RefCounted = _slice.get("_checkpoint")
		var expected: int = 1 if "--yield-banyan" in OS.get_cmdline_user_args() else 0
		if _slice.get("_open") != 7 or _slice.get("_caretaker_choice") != expected or _slice.get("_turn_marker") != 0 or not saved.call("load_checkpoint").is_empty():
			_fail("finale quick start not ready in memory")
			return
		print("BOAT_FINALE_QUICK_START=PASS")
		quit()
		return

	for branch: int in range(2):
		if not await _one_branch(branch):
			return
	if _results[0] == _results[1]:
		_fail("identical choices")
		return
	print("BOAT_FINALE=PASS")
	quit()

func _one_branch(branch: int) -> bool:
	_slice.call("_close")
	_slice.set("_phase", 0)
	await physics_frame
	await physics_frame
	var stop := Vector3(22.0, 0.03, -3.0)
	if int(_slice.call("_near", stop)) == 8:
		return _fail("unlocked before Chapter 1")
	_slice.set("_phase", 3)
	_slice.set("_branch", branch)
	_slice.call("_write_checkpoint", 3, branch)
	var store: RefCounted = _slice.get("_checkpoint")
	_baseline = store.call("load_checkpoint")
	_slice.call("_show", 2)
	_slice.call("_directed_key", KEY_2)
	await physics_frame
	await physics_frame
	var spots: Array = _slice.get("_spots")
	if spots.size() != 5 or int(_slice.call("_near", stop)) == 8:
		return _fail("missing tree or premature caretaker")
	_player.global_position = spots[4] - Vector3.UP * 0.425
	_slice.call("_directed_key", KEY_E)
	_slice.call("_directed_key", KEY_1 if branch == 0 else KEY_2)
	await physics_frame
	await physics_frame
	_slice.call("_directed_key", KEY_ESCAPE)
	var before: Vector3 = _player.global_position
	if before.distance_to(spots[4]) > 1.1:
		return _fail("choice moved the player")
	_player.global_position = stop
	await physics_frame
	await physics_frame
	var button: Button = _slice.get("_action")
	if not button.visible or int(_slice.call("_near", stop)) != 8:
		return _fail("no bench prompt")
	if branch == 0:
		_slice.call("_directed_key", KEY_E)
	else:
		await _slice.call("_banyan_tap", button)
	var choices: Array = _slice.get("_choices")
	if _slice.get("_open") != 8 or not choices[0].visible or not choices[1].visible:
		return _fail("choices unavailable")
	var bench: Node3D = _slice.get("_caretaker")
	var returned: Node3D = bench.get_node("ReturnedWoodenTop") as Node3D
	if returned.visible or _slice.get("_tree").has_node("BanyanWoodenTop"):
		return _fail("heirloom visible before return")
	_slice.call("_directed_key", KEY_F1)
	_slice.call("_directed_key", KEY_1)
	if _slice.get("_open") != 3:
		return _fail("settings did not open")
	_slice.call("_directed_key", KEY_F1)
	if _slice.get("_open") != 8 or not choices[0].visible or not choices[1].visible:
		return _fail("dialogue lost on settings round-trip")
	if branch == 0:
		_slice.call("_directed_key", KEY_1)
	else:
		await _slice.call("_banyan_tap", choices[1])
	var body: Label = _slice.get("_body")
	_results.append(body.text)
	if choices[0].visible or choices[1].visible or body.text.is_empty() or not returned.visible:
		return _fail("choice leaves dialogue incomplete")
	_slice.call("_directed_key", KEY_ESCAPE)
	_slice.call("_directed_key", KEY_E)
	if _slice.get("_open") != 8 or body.text != _results[branch] or _baseline != store.call("load_checkpoint"):
		return _fail("choice did not persist for visit or changed Chapter 1 save")
	_slice.call("_directed_key", KEY_ESCAPE)
	_player.global_position = spots[4] - Vector3.UP * 0.425
	await physics_frame
	await physics_frame
	if branch == 0:
		_slice.call("_directed_key", KEY_E)
	else:
		await _slice.call("_banyan_tap", button)
	if _slice.get("_open") != 7 or not choices[0].visible or choices[1].visible or _slice.get("_turn_boat") != null:
		return _fail("finale not ready after recovery")
	_slice.call("_directed_key", KEY_2)
	if _slice.get("_turn_boat") != null:
		return _fail("second action incorrectly skipped the first")
	if branch == 0:
		_slice.call("_directed_key", KEY_1)
	else:
		await _slice.call("_banyan_tap", choices[0])
	var marker: MeshInstance3D = _slice.get("_turn_boat")
	if marker == null or not marker.visible or not choices[1].visible or choices[0].visible:
		return _fail("boat placement is not visible or staged")
	var where: Vector3 = marker.global_position
	_slice.call("_directed_key", KEY_ESCAPE)
	_slice.call("_directed_key", KEY_E)
	if not choices[1].visible or not where.is_equal_approx(marker.global_position):
		return _fail("placement not retained on revisit")
	if branch == 0:
		_slice.call("_directed_key", KEY_2)
	else:
		await _slice.call("_banyan_tap", choices[1])
	var end: String = body.text
	if where.distance_to(marker.global_position) < 0.4 or not marker.visible or choices[0].visible or choices[1].visible:
		return _fail("turn hand-off missing")
	_slice.call("_directed_key", KEY_ESCAPE)
	await physics_frame
	await physics_frame
	_slice.call("_directed_key", KEY_E)
	if marker.visible or body.text != end or _baseline != store.call("load_checkpoint"):
		return _fail("ending did not persist or touched Chapter 1 save")
	print("BOAT_FINALE_BRANCH_", branch, "=PASS")

	print("CARETAKER_BRANCH_", branch, "=PASS")
	return true

func _fail(reason: String) -> bool:
	print("CARETAKER_SCENE=FAIL: ", reason)
	quit(1)
	return false
