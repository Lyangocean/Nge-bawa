extends SceneTree
## Run with --headless --script res://tests/lantern_opening.gd -- --test-scene-memory --touch
## Use --preview-lantern in place of --test-scene-memory to exercise the preview.
const Opening = preload("res://scripts/lantern_opening.gd")
const TREE_SCENE := 7
const LANTERN_SCENE := 9
var _slice: Node
var _player: CharacterBody3D
var _environment: StorybookEnvironment
var _store: RefCounted

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	var preview := "--preview-lantern" in args
	if not _check(preview or "--test-scene-memory" in args, "test requires an isolated checkpoint"):
		return
	var main := (load("res://scenes/main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	for i: int in range(30):
		await physics_frame
	_player = main.get("player") as CharacterBody3D
	_environment = main.get("storybook") as StorybookEnvironment
	for node: Node in main.get_children():
		if node.get_script() is Script and node.get_script().resource_path.ends_with("first_rain_slice.gd"):
			_slice = node
			break
	if not _check(_slice != null and _player != null and _environment != null, "main scene did not install the story"):
		return
	_store = _slice.get("_checkpoint") as RefCounted
	if preview:
		var opening := _slice.get("_lantern") as Opening
		if not _check(opening != null and not opening.verbal_fallback and _slice.get("_open") == LANTERN_SCENE and _player.global_position.distance_to(opening.interaction_point) < 1.35 and _environment.phase == StorybookEnvironment.Phase.DUSK and _store.call("load_checkpoint").is_empty(), "preview did not open by the real doorway with an empty checkpoint"):
			return
	else:
		for touch_entry: bool in [false, true]:
			if not await _natural_entry(touch_entry):
				return
	print("LANTERN_OPENING=PASS")
	quit()

func _natural_entry(touch_entry: bool) -> bool:
	var original_phase := _environment.phase
	_slice.set("_phase", 3)
	_slice.set("_branch", 0)
	if not _check(_slice.call("_write_checkpoint", 3, 0), "could not seed memory checkpoint"):
		return false
	var baseline: Dictionary = _store.call("load_checkpoint")
	var choices: Array = _slice.get("_choices")
	var entry: Button = _slice.get("_lantern_button")
	var action: Button = _slice.get("_action")
	_slice.call("_show", 2)
	_key(KEY_2)
	await _settle()
	var spots: Array = _slice.get("_spots")
	if not _check(spots.size() == 5, "banyan did not open"):
		return false
	_player.global_position = spots[4] - Vector3.UP * 0.425
	_key(KEY_E)
	_key(KEY_1)
	await _settle()
	_key(KEY_ESCAPE)
	var caretaker := _slice.get("_caretaker") as Node3D
	if not _check(caretaker != null, "caretaker did not appear"):
		return false
	_player.global_position = caretaker.global_position + Vector3(0, 0.08, 0.70)
	_key(KEY_E)
	_key(KEY_1)
	_key(KEY_ESCAPE)
	_player.global_position = spots[4] - Vector3.UP * 0.425
	_key(KEY_E)
	_key(KEY_1)
	_key(KEY_1)
	if not _check(_slice.get("_open") == TREE_SCENE and not entry.visible and _slice.get("_lantern") == null, "chapter unlocked before handoff"):
		return false
	_key(KEY_2)
	if touch_entry:
		_key(KEY_ESCAPE)
		await _settle()
		_key(KEY_E)
	if not _check(entry.is_visible_in_tree() and _slice.get("_turn_marker") == (3 if touch_entry else 2), "chapter entry missing after handoff or return"):
		return false
	var pivot := _player.get("cam_pivot") as Node3D
	await _settle()
	var before := _player.global_transform
	var camera_rotation := pivot.rotation
	if touch_entry:
		await _tap(entry)
	else:
		_key(KEY_1)
	if not _check(_slice.get("_lantern_requested") or (touch_entry and _slice.get("_lantern") != null), "entry neither queued nor completed physics placement"):
		return false
	await _settle()
	var opening := _slice.get("_lantern") as Opening
	if not _check(opening != null and not opening.verbal_fallback and _slice.get("_open") == -1 and _environment.phase == StorybookEnvironment.Phase.DUSK, "natural entry did not place the doorway vignette and set dusk"):
		return false
	if not _check(before.origin.distance_to(_player.global_position) < 0.06 and before.basis.is_equal_approx(_player.global_basis) and camera_rotation.is_equal_approx(pivot.rotation), "natural entry changed player pose or camera rotation"):
		return false
	if not _check(_slice.call("_near", Vector3(0, 0, -20)) != LANTERN_SCENE and absf(opening.interaction_point.z + 24.0) < 0.15, "interaction is not on the veranda"):
		return false
	_player.global_position = opening.interaction_point
	await _settle()
	if touch_entry:
		await _tap(action)
	else:
		_key(KEY_E)
	if not _check(_slice.get("_open") == LANTERN_SCENE and choices[0].visible and not choices[1].visible, "doorway panel or signal unavailable"):
		return false
	var gyin := opening.get_node("Gyin") as Node3D
	var hlae := opening.get_node("Hlae") as Node3D
	var gyin_yaw := gyin.rotation.y
	var hlae_yaw := hlae.rotation.y
	var book := opening.get_node("DoorwayVignette/RepairDesk/RepairBook") as Node3D
	var torn := book.get_node("TornPage") as Node3D
	var flat := book.get_node("FlattenedPage") as Node3D
	var cover := book.get_node("SpareGreenCover") as Node3D
	var spare_pose := cover.transform
	if not _check(torn.is_visible_in_tree() and not flat.visible, "torn page missing before repair"):
		return false
	if touch_entry:
		await _tap(choices[0])
	else:
		_key(KEY_1)
	var gyin_stopped := gyin.transform
	var hlae_stopped := hlae.transform
	await _settle()
	if not _check(absf(angle_difference(gyin_yaw, gyin.rotation.y)) > 0.2 and absf(angle_difference(hlae_yaw, hlae.rotation.y)) > 0.2 and gyin.transform == gyin_stopped and hlae.transform == hlae_stopped and not opening.is_processing(), "both friends must turn and stop"):
		return false
	if not _check(not torn.visible and flat.is_visible_in_tree() and cover.transform != spare_pose and _slice.get("_open") == LANTERN_SCENE and _store.call("load_checkpoint") == baseline, "repair did not change the page and cover in place or changed the checkpoint"):
		return false
	_key(KEY_F1)
	_key(KEY_ESCAPE)
	_key(KEY_1)
	if not _check(_slice.get("_open") == LANTERN_SCENE and book.visible and opening.repaired and not opening.lantern_inspected, "settings or inspection lost the ongoing scene"):
		return false
	if touch_entry:
		await _tap(choices[1])
	else:
		_key(KEY_2)
	if not _check(opening.lantern_inspected and book.visible and _slice.get("_open") == LANTERN_SCENE and _store.call("load_checkpoint") == baseline, "optional lantern inspect did not preserve the panel and checkpoint"):
		return false
	if not _check(_slice.call("_restart_checkpoint"), "checkpoint restart failed"):
		return false
	await _settle()
	return _check(_slice.get("_lantern") == null and not is_instance_valid(opening) and _environment.phase == original_phase and _slice.get("_phase") == 0, "restart left Lantern props, phase, or progress behind")

func _settle() -> void:
	for i: int in range(3):
		await physics_frame

func _key(code: Key) -> void:
	for down: bool in [true, false]:
		var event := InputEventKey.new()
		event.keycode = code
		event.physical_keycode = code
		event.pressed = down
		root.push_input(event, true)

func _tap(button: Button) -> void:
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
		push_error("LANTERN_OPENING=FAIL: " + message)
		quit(1)
	return ok
