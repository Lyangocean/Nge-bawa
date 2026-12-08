extends SceneTree

const DAILY = preload("res://scripts/daily_mode.gd")
var _main: Node
var _mode: DAILY
var _player: CharacterBody3D

func _initialize() -> void:
	call_deferred("_run")

func _start() -> void:
	_main = (load("res://scenes/main.tscn") as PackedScene).instantiate()
	root.add_child(_main)
	for n: int in range(24):
		await physics_frame
	_mode = _main.get_node_or_null("DailyMode") as DAILY
	_player = _main.get("player") as CharacterBody3D

func _at(station: String) -> void:
	var position: Vector3 = _mode.anchors[station]
	_player.global_position = position + Vector3.UP * 0.18
	_player.velocity = Vector3.ZERO
	_player.reset_physics_interpolation()
	for n: int in range(4):
		await physics_frame

func _run() -> void:
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	root.size = Vector2i(640, 360)
	await process_frame
	var spun: bool
	for lang: String in ["en", "my"]:
		for spin: bool in [false, true]:
			spun = await _case(lang, spin)
			if not spun:
				return
			_main.queue_free()
			for n: int in range(3):
				await process_frame
	print("RECESS_PRACTICE_EN_MY=PASS")
	quit(0)

func _route() -> void:
	_key(KEY_E)
	await _at("gate")
	_key(KEY_E)
	_key(KEY_E)
	await _at("classroom")
	_key(KEY_E)
	await _tap(_mode._first)
	await _at("recess")
	_key(KEY_E)

func _case(lang: String, spin: bool) -> bool:
	await _start()
	if not _check(_mode != null and _mode.route_ready and _mode.day == 1 and not _mode.day1_spun and _mode.language == "en", "fresh baseline"): return false
	if lang == "my":
		await _tap(_mode._settings)
		await _tap(_mode._myanmar)
		await _tap(_mode._settings)
	var copy: Dictionary = _mode.COPY[lang]
	await _route()
	if not _check(_mode.phase == "recess" and _mode._panel == "friend" and _mode._first.text == copy["practice"] and _mode._second.text == copy["leave"], "friend entry " + lang): return false
	await _tap(_mode._first)
	if not _check(_mode._panel == "toy" and _mode._toy_time == 0.0 and _mode._second.text == copy["back"], "practice entry " + lang): return false
	await _tap(_mode._second)
	if not _check(_mode.phase == "recess" and _mode._panel == "friend" and not _mode.day1_spun and not _mode._toy.is_visible_in_tree(), "pre-spin exit " + lang): return false
	await _tap(_mode._first)
	if not _check(_mode._panel == "toy" and _mode._toy_time == 0.0 and not _mode._toy_played and is_equal_approx(_mode._strength.value, 0.45), "re-entry state " + lang): return false
	if spin:
		_mode._strength.value = 0.8
		_key(KEY_SPACE)
		if not _check(_mode._toy_time > 0.0 and _mode.day1_spun and _mode._first.disabled, "spin start " + lang): return false
		_mode._process(0.70)
		if not _check(_mode._toy.trail_wobble_time > 0.0 and _mode._toy.trail_result == "toy_hard", "active hard trail " + lang): return false
		await _tap(_mode._second)
		if not _check(_mode._panel == "friend" and _mode._toy_time == 0.0 and _mode._toy.trail_result.is_empty() and _mode._toy.trail_remaining == 0.0 and _mode.day1_spun, "during-spin exit " + lang): return false
		await _tap(_mode._first)
		if not _check(_mode._panel == "toy" and not _mode._toy_played and _mode._toy_time == 0.0 and _mode._toy.trail_result.is_empty() and _mode.day1_spun, "post-spin re-entry " + lang): return false
		for data: Array in [[0.30, "toy_weak", 1.2], [0.35, "toy_steady", 2.8], [0.65, "toy_steady", 2.8], [0.70, "toy_hard", 1.65]]:
			_mode._strength.value = data[0]
			_key(KEY_SPACE)
			if not _check(_mode._toy_result == data[1] and is_equal_approx(_mode._toy_time, data[2]) and _mode._first.disabled and not _mode._strength.editable, "spin profile " + lang): return false
			if not _check(_mode._toy.trail_result == data[1] and _mode._toy.trail_wobble_time == 0.0, "fresh trail " + lang): return false
			_mode._process(0.25)
			if not _check((absf(_mode._toy.drift_x) > 1.0) == (data[1] == "toy_weak"), "early wobble profile " + lang): return false
			if not _check(is_equal_approx(_mode._toy.trail_remaining, _mode._toy_time) and (data[1] != "toy_hard" or _mode._toy.trail_wobble_time == 0.0), "trail timer " + lang): return false
			_mode._process(0.45)
			if not _check((absf(_mode._toy.drift_x) > 1.0) == (data[1] != "toy_steady"), "late wobble profile " + lang): return false
			await _spin_evidence(lang + "_" + str(data[0]) + "_motion")
			_mode._process(3.0)
			await _spin_evidence(lang + "_" + str(data[0]) + "_result")
			await process_frame
			await process_frame
			if not _check(_mode.get_prompt() == copy[data[1]] and root.get_visible_rect().encloses(_mode._prompt.get_global_rect()) and not _mode._first.disabled and _mode._strength.editable and _mode._first.text == copy["again"] and is_zero_approx(_mode._toy.drift_x) and _mode._toy.trail_result.is_empty() and _mode._toy.trail_remaining == 0.0 and _mode._toy.trail_wobble_time == 0.0, "readable outcome and replay " + lang): return false
		print("SPIN_PROFILES_PASS ", lang)
	await _tap(_mode._second)
	if not _check(_mode._panel == "friend" and _mode.day1_spun == spin, "exit to friend " + lang): return false
	await _tap(_mode._second)
	if not _check(_mode.phase == "return_home" and _mode._panel.is_empty(), "leave recess " + lang): return false
	await _at("home")
	_key(KEY_E)
	if not _check(_mode.phase == "sleep" and _mode.day == 1, "home step " + lang): return false
	_key(KEY_E)
	if not _check(_mode.phase == "prepare" and _mode.day == 2 and _mode.get_prompt() == copy["prepare_second"], "Day 2 start " + lang): return false
	await _route()
	if not _check(_mode.phase == "recess" and _mode._panel == "friend" and _mode.get_prompt() == copy["friend_yes" if spin else "friend_no"], "Day 2 recess memory " + lang): return false
	print("RECESS_CASE_PASS ", lang, " spin=", spin)
	return true

func _key(key: Key) -> void:
	for down: bool in [true, false]:
		var event := InputEventKey.new()
		event.keycode = key
		event.physical_keycode = key
		event.pressed = down
		root.push_input(event, true)

func _tap(button: Button) -> void:
	print("QA_TAP ", _mode.phase, " ", _mode._panel, " ", button.text, " ", button.get_global_rect())
	await process_frame
	var point: Vector2 = button.get_global_transform_with_canvas() * (button.size * 0.5)
	for down: bool in [true, false]:
		var event := InputEventScreenTouch.new()
		event.index = 8
		event.position = point
		event.pressed = down
		root.push_input(event, true)
	await process_frame

func _check(ok: bool, reason: String) -> bool:
	if not ok:
		push_error("DAILY_SCHOOL_LIFE=FAIL: " + reason)
		quit(1)
	return ok


func _screen_fit(controls: Array, locale: String) -> bool:
	var view: Rect2 = root.get_visible_rect()
	print("SMALL_VIEW ", locale, " ", view.size)
	if view.size.x != 640.0 or view.size.y != 360.0:
		return false
	var all_fit: bool = true
	for control: Control in controls:
		var area: Rect2 = control.get_global_rect()
		print("SMALL_CONTROL ", locale, " ", control.text.to_utf8_buffer().size(), " ", area)
		all_fit = all_fit and control.is_visible_in_tree() and area.size.x > 0.0 and area.size.y > 0.0 and view.encloses(area)
	return all_fit
func _spin_evidence(name: String) -> void:
	await process_frame
	await RenderingServer.frame_post_draw
	var image: Image = root.get_texture().get_image()
	if image != null and not image.is_empty():
		print("SPIN_CAPTURE ", name, " ", image.save_png("res://qa_evidence/" + name + ".png"))