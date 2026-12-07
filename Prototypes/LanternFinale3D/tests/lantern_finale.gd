extends SceneTree
## Run with --headless --script res://tests/lantern_finale.gd -- --preview-lantern --touch

const Opening = preload("res://scripts/lantern_opening.gd")

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	if not _check("--preview-lantern" in OS.get_cmdline_user_args(), "requires the memory-only lantern preview"):
		return
	for route: int in range(2):
		if not await _play(route):
			return
	print("LANTERN_FINALE=PASS")
	quit()

func _play(route: int) -> bool:
	var main := (load("res://scenes/main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	for startup_frame: int in range(30):
		await physics_frame
	var slice: Node
	for node: Node in main.get_children():
		if node.get_script() is Script and node.get_script().resource_path.ends_with("first_rain_slice.gd"):
			slice = node
			break
	if not _check(slice != null, "main did not install the story slice"):
		return false
	var opening := slice.get("_lantern") as Opening
	var title: Label = slice.get("_title")
	var body: Label = slice.get("_body")
	var finale: Button = slice.get("_finale_button")
	var chest_button: Button = slice.get("_toy_chest_button")
	var choices: Array = slice.get("_choices")
	var store: RefCounted = slice.get("_checkpoint")
	var player: CharacterBody3D = slice.get("_player")
	if not _check(opening != null and not opening.verbal_fallback and title.text == Opening.TITLE, "expected the real veranda preview"):
		return false
	_key(KEY_F1)
	var reduce: CheckButton = slice.get("_reduce")
	reduce.button_pressed = route == 0
	_key(KEY_ESCAPE)
	if not _check(slice.call("_write_checkpoint", 3, route), "could not seed the earlier memory save"):
		return false
	var baseline: Dictionary = store.call("load_checkpoint")
	var chest := opening.get_node("DoorwayVignette/LockedToyChest") as Node3D
	var lid := chest.get_node("ClosedLid") as Node3D
	var lock := chest.get_node("Padlock") as Node3D
	var closed := lid.transform
	var gyin := opening.get_node("Gyin") as Node3D
	_key(KEY_4)
	_key(KEY_1)
	_key(KEY_4)
	_key(KEY_3)
	_key(KEY_4)
	if not _check(opening.chest_started and opening.chest_choice == -1 and not finale.visible and not opening.finale_started and not opening.top_returned and lid.transform == closed and lock.visible, "finale opened before a chest result"):
		return false
	_key(KEY_1 if route == 0 else KEY_2)
	var result_pose := gyin.transform
	_key(KEY_3)
	_key(KEY_1)
	_key(KEY_2)
	if not _check(title.text == Opening.CHEST_TITLE and body.text == Opening.CHEST_ENDINGS[route] and finale.is_visible_in_tree() and not chest_button.visible and lid.transform == closed and lock.visible and not chest.has_node("GrandpasWoodenTop") and gyin.transform == result_pose, "chest result replayed or revealed the top early"):
		return false
	var player_pose := player.global_transform
	var camera := player.get_viewport().get_camera_3d()
	var camera_pose := camera.global_transform
	if route == 0:
		_key(KEY_4)
	else:
		await _tap(finale)
	var top := chest.get_node_or_null("GrandpasWoodenTop") as Node3D
	if not _check(title.text == Opening.FINALE_TITLE and Opening.FINALE_ROUTES[route] in body.text and not finale.visible and not chest_button.visible and lid.transform != closed and not lock.visible and top != null and top.is_visible_in_tree() and top.has_node("FrayedEnd") and not opening.top_returned, "finale did not open the chest and show the route-specific handoff"):
		return false
	if route == 0 and not _check(player.global_transform == player_pose and camera.global_transform == camera_pose, "continuing moved the player or the camera"):
		return false
	var storage := top.global_position
	_key(KEY_F1)
	_key(KEY_1)
	_key(KEY_4)
	_key(KEY_ESCAPE)
	if not _check(title.text == Opening.FINALE_TITLE and choices[0].is_visible_in_tree() and top.get_parent() == chest and top.global_position == storage and not opening.top_returned, "settings failed to resume the pending handoff"):
		return false
	_key(KEY_2)
	_key(KEY_1)
	if not _check(slice.get("_open") == -1 and top.get_parent() == chest and not opening.top_returned, "pausing performed the handoff"):
		return false
	_key(KEY_E)
	if route == 0:
		_key(KEY_1)
	else:
		await _tap(choices[0])
	if not _check(opening.top_returned and top.get_parent() == gyin and top.position.is_equal_approx(Opening.FINALE_HAND) and not top.global_position.is_equal_approx(storage) and top.is_visible_in_tree() and not choices[0].visible, "the visible top did not move from storage to Gyin's hand"):
		return false
	var ending := body.text
	_key(KEY_1)
	_key(KEY_3)
	_key(KEY_4)
	_key(KEY_ESCAPE)
	_key(KEY_E)
	var moved := gyin.position + Vector3.RIGHT * 0.1
	gyin.position = moved
	if not _check(top.global_position.is_equal_approx(gyin.to_global(Opening.FINALE_HAND)) and title.text == Opening.FINALE_TITLE and body.text == ending and opening.chest_choice == route and not choices[0].visible and not finale.visible and store.call("load_checkpoint") == baseline, "handoff replayed, lost its hand offset, or changed the earlier save"):
		return false
	main.queue_free()
	await process_frame
	return true

func _key(code: Key) -> void:
	for down: bool in [true, false]:
		var event := InputEventKey.new()
		event.keycode = code
		event.physical_keycode = code
		event.pressed = down
		root.push_input(event, true)

func _tap(button: Button) -> void:
	await process_frame
	var point := button.get_global_transform_with_canvas() * (button.size * 0.5)
	for down: bool in [true, false]:
		var event := InputEventScreenTouch.new()
		event.index = 9
		event.position = point
		event.pressed = down
		root.push_input(event, true)

func _check(ok: bool, message: String) -> bool:
	if not ok:
		push_error("LANTERN_FINALE=FAIL: " + message)
		quit(1)
	return ok
