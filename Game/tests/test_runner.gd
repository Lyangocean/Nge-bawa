extends SceneTree
## Headless unit tests (`godot-gdscript-headless-testing` skill). Run from Game/:
##   godot --headless -s res://tests/test_runner.gd
## Exits 0 when every check passes, 1 otherwise, so a script or CI can trust the exit code.
## `-- --break` adds one check that must fail, to prove a failure really turns the run red.

const ScrapbookScript := preload("res://autoloads/scrapbook.gd")
const TEST_PATH := "user://test_save.json"

## Every gameplay action must work on both a keyboard and a gamepad.
const ACTIONS: Array[StringName] = [
	&"move_left", &"move_right", &"move_forward", &"move_back", &"jump", &"sprint",
	&"camera_left", &"camera_right", &"camera_up", &"camera_down", &"next_phase", &"toggle_pixel",
]

var passed: int = 0
var failed: int = 0


func _initialize() -> void:
	for test: Callable in [_test_save_round_trip, _test_backup_fallback, _test_newer_and_garbage_saves,
			_test_scrapbook_data, _test_input_bindings, _test_stick_vector]:
		# A script error aborts a test function without failing anything, so every test
		# returns true on its last line: no true back = it crashed = a failure.
		_expect(test.call() == true, "%s ran to the end (no script error)" % test.get_method())
	if "--break" in OS.get_cmdline_user_args():
		_expect(false, "deliberate failure (--break)")
	_clean(TEST_PATH)
	print("TESTS passed=%d failed=%d" % [passed, failed])
	quit(1 if failed > 0 else 0)


func _expect(ok: bool, what: String) -> void:
	if ok:
		passed += 1
	else:
		failed += 1
		printerr("FAIL: ", what)


func _clean(path: String) -> void:
	for p: String in [path, path + ".bak", path + ".tmp"]:
		if FileAccess.file_exists(p):
			DirAccess.remove_absolute(p)


func _test_save_round_trip() -> bool:
	_clean(TEST_PATH)
	var data := {"version": 1, "settings": {"pixel_mode": "on"},
		"scrapbook": {"counts": {"bottle_cap": 3}, "found": {"bottle_cap": [0, 4, 7]}}}
	_expect(SaveFile.write_atomic(TEST_PATH, data) == OK, "save_atomic writes the file")
	_expect(not FileAccess.file_exists(TEST_PATH + ".tmp"), "no temp file left behind")
	var back := SaveFile.read(TEST_PATH)
	_expect(typeof(back.get("version")) == TYPE_INT and back["version"] == 1, "version loads back as int 1")
	_expect(back.get("settings", {}).get("pixel_mode") == "on", "settings survive the round trip")
	_expect(SaveFile.write_atomic(TEST_PATH, data) == OK, "second save works")
	_expect(FileAccess.file_exists(TEST_PATH + ".bak"), "second save keeps the previous one as .bak")
	return true


func _test_backup_fallback() -> bool:
	# A phone killed mid-write can leave the main file broken: the .bak must still load.
	var f := FileAccess.open(TEST_PATH, FileAccess.WRITE)
	f.store_string("{\"version\": 1, \"scrap")
	f.close()
	var back := SaveFile.read(TEST_PATH)
	_expect(not back.is_empty(), "corrupt main save falls back to .bak")
	_expect(back.get("settings", {}).get("pixel_mode") == "on", ".bak holds the right data")
	return true


func _test_newer_and_garbage_saves() -> bool:
	_clean(TEST_PATH)
	_expect(SaveFile.read(TEST_PATH).is_empty(), "no save -> empty (fresh start)")
	var f := FileAccess.open(TEST_PATH, FileAccess.WRITE)
	f.store_string("[1, 2, 3]")
	f.close()
	_expect(SaveFile.read(TEST_PATH).is_empty(), "JSON that isn't a save is ignored")
	_clean(TEST_PATH)
	SaveFile.write_atomic(TEST_PATH, {"version": 99})
	var newer := SaveFile.read(TEST_PATH)
	_expect(int(newer.get("version", 0)) > SaveFile.VERSION, "newer save is detected as newer")
	var old := SaveFile.migrate({"version": 1})
	_expect(int(old["version"]) == SaveFile.VERSION, "migrate brings old saves to the current version")
	return true


func _test_scrapbook_data() -> bool:
	var a: Node = ScrapbookScript.new()
	a.collect(&"bottle_cap", 2)
	a.collect(&"bottle_cap", 5)
	a.collect(&"sticker")
	var json := JSON.stringify(a.to_data())  # through real JSON, like the save file
	var b: Node = ScrapbookScript.new()
	b.from_data(JSON.parse_string(json))
	_expect(b.count(&"bottle_cap") == 2 and b.count(&"sticker") == 1, "scrapbook counts survive JSON")
	_expect(b.is_found(&"bottle_cap", 5) and not b.is_found(&"bottle_cap", 3), "found cap ids survive JSON")
	b.from_data({"counts": {"bottle_cap": -4}})
	_expect(b.count(&"bottle_cap") == 0, "negative counts are clamped")
	a.free()
	b.free()
	return true


func _test_input_bindings() -> bool:
	var seen: Dictionary[String, StringName] = {}
	for action: StringName in ACTIONS:
		_expect(InputMap.has_action(action), "action %s exists" % action)
		if not InputMap.has_action(action):
			continue
		var has_key := false
		var has_pad := false
		for e: InputEvent in InputMap.action_get_events(action):
			var sig := ""
			if e is InputEventKey:
				has_key = true
				sig = "key:%d" % (e as InputEventKey).physical_keycode
			elif e is InputEventJoypadButton:
				has_pad = true
				sig = "btn:%d" % (e as InputEventJoypadButton).button_index
			elif e is InputEventJoypadMotion:
				has_pad = true
				var m := e as InputEventJoypadMotion
				sig = "axis:%d:%d" % [m.axis, signi(roundi(m.axis_value))]
			if sig != "":
				_expect(not seen.has(sig), "%s on %s is also bound to %s" % [sig, action, seen.get(sig, &"")])
				seen[sig] = action
		_expect(has_key, "%s has a keyboard binding" % action)
		_expect(has_pad, "%s has a gamepad binding" % action)
	return true


func _test_stick_vector() -> bool:
	_expect(TouchControls.stick_vector(Vector2(500, 0), 84.0).is_equal_approx(Vector2.RIGHT), "stick clamps to 1")
	_expect(TouchControls.stick_vector(Vector2(42, 0), 84.0).is_equal_approx(Vector2(0.5, 0)), "half way = 0.5")
	_expect(TouchControls.stick_vector(Vector2(10, 10), 0.0) == Vector2.ZERO, "zero radius is safe")
	return true
