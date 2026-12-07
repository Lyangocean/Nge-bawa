extends SceneTree
## Run with --headless --script res://tests/lantern_toy_chest.gd -- --preview-lantern --touch

const Opening = preload("res://scripts/lantern_opening.gd")

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	if not _check("--preview-lantern" in OS.get_cmdline_user_args(), "test requires the isolated lantern preview"):
		return
	for choice: int in range(2):
		if not await _play(choice):
			return
	print("LANTERN_TOY_CHEST=PASS")
	quit()

func _play(choice: int) -> bool:
	var main := (load("res://scenes/main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	for i: int in range(30):
		await physics_frame
	var slice: Node
	for node: Node in main.get_children():
		if node.get_script() is Script and node.get_script().resource_path.ends_with("first_rain_slice.gd"):
			slice = node
			break
	if not _check(slice != null, "main scene did not install the story"):
		return false
	var opening := slice.get("_lantern") as Opening
	var title: Label = slice.get("_title")
	var body: Label = slice.get("_body")
	var advance: Button = slice.get("_toy_chest_button")
	var choices: Array = slice.get("_choices")
	var store: RefCounted = slice.get("_checkpoint")
	if not _check(opening != null and not opening.verbal_fallback and title.text == Opening.TITLE and not opening.repaired, "preview must begin at the unrepaired book by the real doorway"):
		return false
	if choice == 1:
		_key(KEY_F1)
		var reduce: CheckButton = slice.get("_reduce")
		reduce.button_pressed = true
		_key(KEY_ESCAPE)
	if not _check(slice.call("_write_checkpoint", 3, choice), "could not seed the memory checkpoint"):
		return false
	var baseline: Dictionary = store.call("load_checkpoint")
	var chest := opening.get_node("DoorwayVignette/LockedToyChest") as Node3D
	var lid := chest.get_node("ClosedLid") as MeshInstance3D
	var lock := chest.get_node("Padlock") as MeshInstance3D
	var lid_pose := lid.global_transform
	var lock_pose := lock.global_transform
	var chest_parts := chest.get_child_count()
	var gyin := opening.get_node("Gyin") as Node3D
	var hlae := opening.get_node("Hlae") as Node3D
	_key(KEY_3)
	_key(KEY_2)
	if not _check(title.text == Opening.TITLE and not advance.is_visible_in_tree() and not opening.chest_started and not opening.lantern_inspected, "input skipped the repair prerequisite"):
		return false
	_key(KEY_1)
	if not _check(opening.repaired and advance.is_visible_in_tree() and choices[0].is_visible_in_tree() and choices[1].is_visible_in_tree(), "repair must expose both inspections and the separate continuation"):
		return false
	if choice == 0:
		var repair_text := body.text
		_key(KEY_1)
		if not _check(body.text != repair_text and title.text == Opening.TITLE and not opening.chest_started, "key 1 did not inspect the repaired book"):
			return false
		await _tap(choices[1])
		if not _check(opening.lantern_inspected and title.text == Opening.TITLE, "touch did not inspect the optional lantern"):
			return false
		_key(KEY_3)
	else:
		await _tap(advance)
	if not _check(opening.chest_started and opening.chest_choice == -1 and title.text == Opening.CHEST_TITLE and not advance.is_visible_in_tree() and choices[0].is_visible_in_tree() and choices[1].is_visible_in_tree() and "ကြိုးဖွာနေတဲ့ ဂျင်လေး" in body.text and "အဘိုးလုပ်ပေးထားတာ" in body.text, "continuation must open the toy chest conversation before any choice"):
		return false
	_key(KEY_F1)
	_key(KEY_1)
	_key(KEY_ESCAPE)
	if not _check(title.text == Opening.CHEST_TITLE and opening.chest_choice == -1 and choices[1].is_visible_in_tree(), "settings did not resume the pending chest choice"):
		return false
	var gyin_start := gyin.position
	var hlae_start := hlae.position
	if choice == 0:
		_key(KEY_1)
	else:
		await _tap(choices[1])
	var gyin_result := gyin.position
	var expected := gyin_start + (Vector3.RIGHT * 0.48 if choice == 1 else Vector3.ZERO)
	if not _check(opening.chest_choice == choice and body.text == Opening.CHEST_ENDINGS[choice] and gyin_result.is_equal_approx(expected) and hlae.position == hlae_start, "wrong result or friend movement"):
		return false
	var result := body.text
	_key(KEY_ESCAPE)
	await physics_frame
	_key(KEY_E)
	_key(KEY_3)
	_key(KEY_1)
	_key(KEY_2)
	if not _check(title.text == Opening.CHEST_TITLE and opening.chest_choice == choice and body.text == result and not choices[0].is_visible_in_tree() and not choices[1].is_visible_in_tree() and gyin.position == gyin_result, "reentry reset or replayed the choice"):
		return false
	if not _check(lid.is_visible_in_tree() and lock.is_visible_in_tree() and lid.global_transform == lid_pose and lock.global_transform == lock_pose and chest.get_child_count() == chest_parts, "chest must remain visibly locked and closed"):
		return false
	if not _check(store.call("load_checkpoint") == baseline, "toy chest conversation changed the checkpoint"):
		return false
	main.queue_free()
	await process_frame
	return true

func _key(code: Key) -> void:
	for down: bool in [true, false]:
		var event := InputEventKey.new()
		event.physical_keycode = code
		if code in [KEY_F1, KEY_ESCAPE]:
			event.keycode = code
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
	await process_frame

func _check(ok: bool, message: String) -> bool:
	if not ok:
		push_error("LANTERN_TOY_CHEST=FAIL: " + message)
		quit(1)
	return ok
