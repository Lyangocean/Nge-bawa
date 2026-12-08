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
	var args := OS.get_cmdline_user_args()
	var enabled: bool = "--daily-memory" in args and "--daily-spin-audio" in args
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	root.size = Vector2i(640, 360)
	await _start()
	if not _check(_mode != null and _mode.route_ready and _mode.language == "en", "boot"): return
	_key(KEY_E)
	await _at("gate")
	_key(KEY_E)
	_key(KEY_E)
	await _at("classroom")
	_key(KEY_E)
	await _tap(_mode._first)
	await _at("recess")
	_key(KEY_E)
	await _tap(_mode._first)
	if not _check(_mode._panel == "toy", "practice entry"): return
	if not enabled:
		_key(KEY_SPACE)
		if not _check(_mode._spin_audio == null and _mode._spin_cues.is_empty() and _mode._toy_time > 0.0, "silent-by-default"): return
		print("SPIN_AUDIO_DEFAULT_SILENT=PASS")
		quit(0)
		return
	var player: AudioStreamPlayer = _mode._spin_audio
	if not _check(player != null and player.max_polyphony == 1 and not player.playing, "single player initially silent"): return
	for trial: Array in [[0.2, "weak", 1.2], [0.45, "steady", 2.8], [0.85, "toohard", 1.65]]:
		_mode._strength.value = trial[0]
		_key(KEY_SPACE)
		var cue: AudioStreamWAV = player.stream as AudioStreamWAV
		if not _check(cue != null and cue.resource_path.contains(trial[1]) and is_equal_approx(cue.get_length(), trial[2]) and cue.loop_mode == AudioStreamWAV.LOOP_DISABLED and player.playing and not _mode.choose("spin"), "cue mapped once " + str(trial[1])): return
		var begin: int = Time.get_ticks_msec()
		if not _check(_mode.choose("back"), "Back rejected"): return
		while player.playing and Time.get_ticks_msec() - begin < 105:
			await process_frame
		var stop_ms: int = Time.get_ticks_msec() - begin
		if not _check(not player.playing and stop_ms <= 100, "Back fade deadline " + str(stop_ms)): return
		print("SPIN_AUDIO_CUE_PASS ", trial[1], " duration=", cue.get_length(), " back_ms=", stop_ms)
		if not _check(_mode.choose("practice"), "re-entry rejected"): return
	_mode._strength.value = 0.85
	_key(KEY_SPACE)
	var old: AudioStream = player.stream
	if not _check(_mode.choose("back") and _mode.choose("practice"), "fast replay entry"): return
	_mode._strength.value = 0.45
	_key(KEY_SPACE)
	if not _check(player.stream == old and _mode._spin_pending != null, "replay should wait for old cue"): return
	await create_timer(0.10, true, false, true).timeout
	if not _check(player.playing and player.stream.resource_path.contains("steady") and _mode._spin_pending == null, "second cue starts once after fade"): return
	if not _check(_mode.choose("back") and _mode.choose("practice") and _mode.choose("spin") and _mode.choose("back"), "fast twice-back flow"): return
	await create_timer(0.10, true, false, true).timeout
	if not _check(not player.playing and _mode._spin_pending == null, "second Back clears queued cue"): return
	print("SPIN_AUDIO_REPLAY_NO_OVERLAP=PASS")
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