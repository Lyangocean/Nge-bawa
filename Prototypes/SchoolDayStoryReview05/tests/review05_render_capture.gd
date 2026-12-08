extends SceneTree

const DAILY = preload("res://scripts/daily_mode.gd")
const SAVE := "user://nge_bawa_daily_prototype_sandbox.cfg"
var _main: Node
var _mode: DAILY
var _player: CharacterBody3D

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var scenario := OS.get_environment("NB_QA_SCENARIO")
	var capture_path := OS.get_environment("NB_QA_CAPTURE_DIR")
	if not _check(capture_path.is_absolute_path() and DirAccess.dir_exists_absolute(capture_path) and DisplayServer.get_name() != "headless", "missing rendered capture folder"): return
	var branch := "story_recess" if scenario == "fresh-choice-2" else "story_pencil"
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	root.size = Vector2i(640, 360)
	if scenario == "old-save":
		var legacy := ConfigFile.new()
		legacy.set_value("progress", "day", 1)
		legacy.set_value("progress", "phase", "assembly")
		legacy.set_value("progress", "day1_spun", false)
		if not _check(legacy.save(SAVE) == OK, "legacy fixture did not save"): return
	await process_frame
	await _start()
	if not _check(_mode != null and _mode.route_ready, "mode not ready"): return
	if scenario != "old-save":
		await _at("home")
		await _tap(_mode._interact)
		await _at("gate")
		await _tap(_mode._interact)
	else:
		await _at("gate")
	if not _check(_mode.day == 1 and _mode.phase == "assembly", "did not reach morning assembly"): return
	await _tap(_mode._interact)
	if not _check(_mode._panel == "story" and not _mode.choose("invalid"), "missing story or invalid choice accepted"): return
	_mode._toggle_settings()
	for locale: String in ["en", "my"]:
		_mode.set_language(locale)
		await process_frame
		await process_frame
		if not _check(_mode._prompt.text == _mode._text("story_prompt") and _fits([_mode._prompt, _mode._first, _mode._second, _mode._english, _mode._myanmar]), "morning won’t fit " + locale): return
	_mode._toggle_settings()
	if not await _capture_pair("morning", capture_path): return
	await _tap(_mode._second if branch == "story_recess" else _mode._first)
	if not _check(_mode.phase == "class" and _stored_branch() == branch, "choice not saved"): return
	await _reload()
	if not _check(_mode.phase == "class" and _mode._panel.is_empty() and _mode._day1_story_choice == branch, "reload lost choice"): return
	await _at("classroom")
	await _tap(_mode._interact)
	await _tap(_mode._second if branch == "story_recess" else _mode._first)
	if not _check(_mode.phase == "recess", "quiz failed to advance"): return
	await _at("recess")
	await _tap(_mode._interact)
	await _tap(_mode._second)
	await _at("home")
	await _tap(_mode._interact)
	if not _check(_mode.phase == "sleep" and not _mode.day1_spun, "return or optional top state incorrect"): return
	_mode._toggle_settings()
	for locale: String in ["en", "my"]:
		_mode.set_language(locale)
		await process_frame
		await process_frame
		if not _check(_correct_memory(branch) and _fits([_mode._prompt, _mode._english, _mode._myanmar]), "evening memory missing or clipped " + locale): return
	_mode._toggle_settings()
	await _reload()
	if not _check(_mode.phase == "sleep" and _mode.language == "my" and _correct_memory(branch), "evening reload lost choice, locale or phase"): return
	if not await _capture_pair("evening", capture_path): return
	await _at("home")
	await _tap(_mode._interact)
	if not _check(_mode.day == 2 and _mode.phase == "prepare" and _stored_branch().is_empty(), "day 2 did not clear the choice"): return
	await _tap(_mode._interact)
	await _at("gate")
	await _tap(_mode._interact)
	await _tap(_mode._interact)
	if not _check(_mode.phase == "class" and _mode._panel.is_empty(), "day 2 reopened day 1 choice"): return
	print("REVIEW05_STORY ", scenario, "=PASS")
	quit(0)

func _stored_branch() -> String:
	var config := ConfigFile.new()
	if config.load(SAVE) != OK:
		return "unreadable"
	return str(config.get_value("progress", "day1_story_choice", ""))

func _correct_memory(branch: String) -> bool:
	var key := "story_memory_pencil" if branch == "story_pencil" else "story_memory_recess"
	return _mode._prompt.text == _mode._text(key) + "\n" + _mode._text("sleep")

func _fits(controls: Array) -> bool:
	var view := root.get_visible_rect()
	if view.size != Vector2(640, 360):
		return false
	for control: Control in controls:
		if not control.is_visible_in_tree() or not view.encloses(control.get_global_rect()):
			return false
		if control is Label:
			if control.get_visible_line_count() != control.get_line_count():
				return false
		elif control is Button:
			var font := control.get_theme_font("font")
			var style := control.get_theme_stylebox("normal")
			if font.get_string_size(control.text, HORIZONTAL_ALIGNMENT_LEFT, -1, control.get_theme_font_size("font_size")).x > control.size.x - style.get_minimum_size().x:
				return false
	return true

func _start() -> void:
	_main = (load("res://scenes/main.tscn") as PackedScene).instantiate()
	root.add_child(_main)
	for n: int in range(24):
		await physics_frame
	_mode = _main.get_node_or_null("DailyMode") as DAILY
	_player = _main.get("player") as CharacterBody3D

func _reload() -> void:
	_main.queue_free()
	for n: int in range(3):
		await process_frame
	await _start()

func _at(station: String) -> void:
	_player.global_position = _mode.anchors[station] + Vector3.UP * 0.18
	_player.velocity = Vector3.ZERO
	_player.reset_physics_interpolation()
	for n: int in range(4):
		await physics_frame

func _tap(button: Button) -> void:
	await process_frame
	var point := button.get_global_transform_with_canvas() * (button.size * 0.5)
	for down: bool in [true, false]:
		var event := InputEventScreenTouch.new()
		event.index = 8
		event.position = point
		event.pressed = down
		root.push_input(event, true)
	await process_frame

func _check(ok: bool, reason: String) -> bool:
	if not ok:
		push_error("REVIEW05_STORY=FAIL: " + reason)
		quit(1)
	return ok

func _capture_pair(label: String, path: String) -> bool:
	for locale: String in ["en", "my"]:
		_mode.set_language(locale)
		for show_settings: bool in [false, true]:
			if _mode._settings_open != show_settings:
				_mode._toggle_settings()
			await process_frame
			await process_frame
			await RenderingServer.frame_post_draw
			if not _check((_mode._panel == "story" and _mode._prompt.text == _mode._text("story_prompt")) if label == "morning" else (_mode.phase == "sleep" and _correct_memory(_mode._day1_story_choice)), "unexpected captured panel: " + label):
				return false
			var controls: Array = [_mode._prompt]
			if label == "morning":
				controls.append_array([_mode._first, _mode._second])
			if show_settings:
				controls.append_array([_mode._english, _mode._myanmar])
			if not _check(_fits(controls), "rendered layout did not fit: " + label + "/" + locale):
				return false
			var img := root.get_texture().get_image()
			if not _check(img != null and img.get_size() == Vector2i(640, 360), "capture dimensions wrong"):
				return false
			var filename := "%s_%s_%s.png" % [label, locale, "settings" if show_settings else "normal"]
			if not _check(img.save_png(path.path_join(filename)) == OK, "could not save " + filename):
				return false
			print("REVIEW05_CAPTURE ", filename)
		_mode._toggle_settings()
	return true
