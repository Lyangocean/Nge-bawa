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
	await _start()
	if not _check(_mode != null and _mode.route_ready and _mode.day == 1 and _mode.phase == "prepare" and _mode.language == "en", "fresh English Day 1 failed to boot"): return
	for station: String in ["home", "gate", "classroom", "recess"]:
		if not _check(_mode.anchors.has(station) and _mode.markers.has(station), "missing station " + station): return
	var order: Array[String] = ["home", "gate", "classroom", "recess"]
	for index: int in range(3):
		if not _check(_mode._path_clear(_mode.anchors[order[index]], _mode.anchors[order[index + 1]]), "adjacent stations are blocked"): return
	_key(KEY_E)
	if not _check(_mode.phase == "walk", "prepare didn't accept E"): return
	_key(KEY_E)
	if not _check(_mode.phase == "walk", "could reach the gate remotely"): return
	await _tap(_mode._settings)
	await _tap(_mode._myanmar)
	if not _check(_mode.language == "my" and _mode._status.text == (_mode.COPY["my"]["day"] % 1) and _mode._prompt.text == _mode.COPY["my"]["walk"] and _mode.phase == "walk", "touch language selection failed or changed progress"): return
	await _tap(_mode._settings)
	await _at("gate")
	_key(KEY_E)
	if not _check(_mode.phase == "assembly", "school gate failed"): return
	_key(KEY_E)
	_key(KEY_B)
	if not _check(_mode._panel.is_empty(), "chalkboard opened from outside the classroom"): return
	await _at("classroom")
	_key(KEY_B)
	if not _check(_mode._panel == "chalkboard" and _mode.get_prompt() == _mode.COPY["my"]["chalkboard_day_1"] and not _mode._interact.visible, "Day 1 Burmese chalkboard did not open with B"): return
	_mode.set_language("en")
	_mode._toggle_settings()
	await process_frame
	await process_frame
	if not _check(_screen_fit([_mode._settings, _mode._english, _mode._myanmar, _mode._prompt, _mode._second], "day1-en"), "English layout exceeds small viewport"): return
	_mode.set_language("my")
	await process_frame
	await process_frame
	if not _check(_screen_fit([_mode._settings, _mode._english, _mode._myanmar, _mode._prompt, _mode._second], "day1-my"), "Burmese layout exceeds small viewport"): return
	_mode._toggle_settings()
	_mode.set_language("en")
	if not _check(_mode._prompt.text == _mode.COPY["en"]["chalkboard_day_1"] and _mode.phase == "class", "open chalkboard did not localize without progression"): return
	_mode.set_language("my")
	_key(KEY_ESCAPE)
	if not _check(_mode._panel.is_empty() and _mode.phase == "class", "Escape did not close chalkboard safely"): return
	_key(KEY_E)
	if not _check(_mode._panel == "quiz" and _mode._first.text == _mode.COPY["my"]["pencil"], "Burmese classroom choice missing"): return
	await _tap(_mode._second)
	if not _check(_mode.phase == "recess", "wrong quiz choice blocked recess"): return
	await _at("recess")
	_key(KEY_E)
	await _tap(_mode._first)
	if not _check(_mode._panel == "toy", "touch Practice did not open spinning top"): return
	_key(KEY_SPACE)
	if not _check(_mode.day1_spun and _mode._toy_time > 0.0 and _mode._toy.is_visible_in_tree(), "optional top did not actually spin"): return
	await _tap(_mode._second)
	await _tap(_mode._second)
	await _at("home")
	_key(KEY_E)
	_key(KEY_E)
	if not _check(_mode.day == 2 and _mode.phase == "prepare" and _mode.get_prompt() == _mode.COPY["my"]["prepare_second"], "sleep didn't start the changed Day 2"): return
	_main.queue_free()
	for n: int in range(3):
		await process_frame
	await _start()
	if not _check(_mode != null and _mode.route_ready and _mode.day == 2 and _mode.language == "my" and _mode.day1_spun and _mode.phase == "prepare", "day, memory or Burmese was not saved"): return
	await _tap(_mode._settings)
	await _tap(_mode._english)
	await _tap(_mode._settings)
	await _tap(_mode._interact)
	await _at("gate")
	await _tap(_mode._interact)
	await _tap(_mode._interact)
	await _at("classroom")
	for locale: String in ["my", "en"]:
		_mode.set_language(locale)
		await process_frame
		await process_frame
		var term: String = "Outdoor classroom" if locale == "en" else "အပြင်ဘက်စာသင်ခန်း"
		if not _check(_mode._prompt.text.to_lower().contains(term.to_lower()) and _mode._distance.text.begins_with(term) and _screen_fit([_mode._prompt, _mode._distance, _mode._chalkboard_button], "day2-" + locale) and _mode._prompt.get_visible_line_count() == _mode._prompt.get_line_count(), "Day 2 outdoor classroom copy failed: " + locale): return
	print("OUTDOOR_CLASSROOM_DAY2_EN_MY=PASS")
	await _tap(_mode._chalkboard_button)
	if not _check(_mode._panel == "chalkboard" and _mode._prompt.text == _mode.COPY["en"]["chalkboard_day_2"] and _mode.phase == "class", "touch did not open the different Day 2 notice"): return
	await _tap(_mode._second)
	if not _check(_mode._panel.is_empty() and _mode.phase == "class", "touch Back changed progress or failed"): return
	await _tap(_mode._chalkboard_button)
	await _at("gate")
	if not _check(_mode._panel.is_empty() and not _mode._chalkboard_button.visible and _mode.phase == "class", "chalkboard did not dismiss out of range"): return
	await _at("classroom")
	await _tap(_mode._interact)
	if not _check(_mode.get_prompt() != _mode.COPY["en"]["quiz"] and _mode._first.text != _mode.COPY["en"]["pencil"], "Day 2 repeated the Day 1 English quiz"): return
	var day_two_en: String = _mode.get_prompt()
	_mode.set_language("my")
	if not _check(_mode.day == 2 and _mode.phase == "class" and _mode.get_prompt() != day_two_en and _mode.get_prompt() != _mode.COPY["my"]["quiz"] and _mode._first.text != _mode.COPY["my"]["pencil"], "Day 2 classroom variation did not localize live"): return
	_mode.set_language("en")
	await _tap(_mode._first)
	if not _check(_mode.phase == "recess", "the Day 2 classroom choice did not advance"): return
	await _at("recess")
	await _tap(_mode._interact)
	if not _check(_mode.get_prompt() == _mode.COPY["en"]["friend_yes"], "friend did not remember Day 1 in English"): return
	await _tap(_mode._second)
	await _at("home")
	await _tap(_mode._interact)
	if not _check(_mode.phase == "complete" and _mode.day == 2 and not _mode.can_interact() and _mode.language == "en", "Day 2 did not conclude"): return
	print("DAILY_SCHOOL_LIFE=PASS")
	quit(0)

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