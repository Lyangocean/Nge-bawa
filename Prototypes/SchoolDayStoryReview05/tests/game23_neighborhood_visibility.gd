extends SceneTree

const DAILY = preload("res://scripts/daily_mode.gd")
const MOVE: Array[StringName] = [&"move_left", &"move_right", &"move_forward", &"move_back"]
const STATIONS: Array[String] = ["home", "gate", "classroom", "recess"]
const ARRIVAL := 0.40
var _mode: DAILY
var _player: CharacterBody3D
var _links: Array[PackedVector3Array] = []
var _previous: Vector3
var _last_floor_y: float
var _air_time := 0.0
var _dt: float

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	root.size = Vector2i(640, 360)
	var args := OS.get_cmdline_user_args()
	if not _check(args.has("--daily-memory") or OS.get_cmdline_args().has("--daily-memory"), "requires --daily-memory"):
		return
	for action: StringName in MOVE:
		if not _check(InputMap.has_action(action), "missing action %s" % action):
			return
	_release()
	_dt = 1.0 / float(Engine.physics_ticks_per_second)
	var main := (load("res://scenes/main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	for n: int in range(ceili(0.6 / _dt)):
		await physics_frame
	_mode = main.get_node_or_null("DailyMode") as DAILY
	_player = main.get("player") as CharacterBody3D
	if not _check(_mode != null and _player != null and _mode.route_ready and _mode.day == 1 and _mode.phase == "prepare" and _player.is_on_floor(), "Day 1 did not boot at rest"):
		return
	for station: String in STATIONS:
		if not _check(_mode.anchors.has(station) and _mode.markers.has(station), "missing station %s" % station):
			return
	for segment: int in range(STATIONS.size() - 1):
		_links.append(PackedVector3Array())
	_previous = _player.global_position
	_last_floor_y = _previous.y
	if not _check(_mode.can_interact(), "home entry unavailable"):
		return
	_key(KEY_E)
	if not _check(_mode.phase == "walk" and not _mode.can_interact(), "prepare did not unlock the walk or gate is reachable from home"):
		return
	_key(KEY_E)
	if not _check(_mode.phase == "walk", "remote gate interaction advanced the day"):
		return
	if not await _leg(0, true) or not await _entry("walk", "assembly", "", true):
		return
	if not await _entry("assembly", "class", "", false):
		return
	if not await _leg(1, true):
		return
	if not _check(is_equal_approx(_mode._daily_card_style.bg_color.a, 0.72), "approach card opacity did not switch"):
		return
	for locale: String in ["en", "my"]:
		_mode.set_language(locale)
		await process_frame
		await process_frame
		var term: String = "Outdoor classroom" if locale == "en" else "အပြင်ဘက်စာသင်ခန်း"
		if not _check(_mode._prompt.text.to_lower().contains(term.to_lower()) and _mode._distance.text.begins_with(term + " · ") and _mode.markers["classroom"].text == term, "inconsistent outdoor classroom naming: " + locale):
			return
		var viewport_bounds: Rect2 = root.get_visible_rect()
		for label: Label in [_mode._prompt, _mode._distance]:
			if not _check(label.is_visible_in_tree() and viewport_bounds.encloses(label.get_global_rect()) and label.get_visible_line_count() == label.get_line_count(), "classroom text clipped: " + locale):
				return
		if not _check(not _mode._prompt.get_global_rect().intersects(_mode._distance.get_global_rect()) and _mode._chalkboard_button.visible, "outdoor prompt overlaps or board unavailable: " + locale):
			return

	_mode.set_language("en")
	print("OUTDOOR_CLASSROOM_COPY_EN_MY=PASS")
	print("CAMPUS_GATE ", _mode.anchors["gate"], " CLASSROOM_MARKER ", _mode.anchors["classroom"], " RECESS ", _mode.anchors["recess"])
	if not _check(_mode.language == "en", "English was not default"):
		return
	_key(KEY_B)
	await process_frame
	if not _check(_mode._panel == "chalkboard" and _mode._prompt.text == _mode.COPY["en"]["chalkboard_day_1"], "outside classroom chalkboard did not open in English"):
		return
	if not _check(is_equal_approx(_mode._daily_card_style.bg_color.a, 0.94), "notice lost normal contrast"):
		return

	if not await _tap(_mode._settings) or not await _tap(_mode._myanmar):
		return
	if not _check(_mode.language == "my" and _mode._prompt.text == _mode.COPY["my"]["chalkboard_day_1"], "outside classroom chalkboard did not translate"):
		return
	if not await _tap(_mode._english) or not await _tap(_mode._settings) or not await _tap(_mode._second):
		return

	print("CAMPUS_CHALKBOARD_EN_MY=PASS")
	if not await _entry("class", "class", "quiz", false):
		return
	if not await _tap(_mode._first) or not _check(_mode.phase == "recess" and _mode._panel.is_empty(), "quiz did not unlock recess"):
		return
	if not await _leg(2, true):
		return
	var anchor: Vector3 = _mode.anchors["recess"]
	print("GAME21 RECESS ARRIVAL ",_player.global_position," anchor ",anchor)

	for offset: Vector3 in [Vector3(1.0,0,0), Vector3(1.0,0,-0.95), Vector3(0,0,-0.95), Vector3.ZERO]:
		if not await _walk_to(anchor + offset, "recess clearing"):
			return
		print("GAME21 RECESS CLEARING ",_player.global_position)
	if not await _entry("recess", "recess", "friend", true):
		return

	if not await _tap(_mode._first) or not _check(_mode._panel == "toy", "friend did not open the toy"):
		return
	_key(KEY_SPACE)
	if not _check(_mode.day1_spun and _mode._toy_time > 0.0 and _mode._toy.is_visible_in_tree(), "top did not spin"):
		return
	if not await _tap(_mode._second) or not await _tap(_mode._second):
		return
	if not _check(_mode.day == 1 and _mode.phase == "return_home" and _mode._panel.is_empty(), "nighttime return did not start"):
		return
	for leg: int in [2, 1, 0]:
		if not _check(_mode._guide_station() == STATIONS[leg] and _mode.markers[STATIONS[leg]].visible, "wrong return marker before walking to " + STATIONS[leg]):
			return
		if not await _leg(leg, false) or not _check(_mode.phase == "return_home" and _mode.can_interact() == (leg == 0), "unexpected return interaction at %s" % STATIONS[leg]):
			return
		await process_frame
		await process_frame
	await _game23_clear("GAME23_DAILY_HOME_CLEAN")
	if not await _entry("return_home", "sleep", "", false) or not await _entry("sleep", "prepare", "", true):
		return
	if not _check(_mode.day == 2 and _mode.can_interact() and _mode.day1_spun and _mode.get_prompt() == _mode.COPY[_mode.language]["prepare_second"], "Day 2 did not start at home with Day 1 memory"):
		return
	_release()
	print("GAME23 DAILY HOME SLEEP=PASS anchor=",_mode.anchors["home"]," actual=",_player.global_position)
	var inside: Vector3 = _mode.call("_stand",Vector2(1.7,10.8))
	if not _check(inside.is_finite(),"cannot stage inside gate"):
		return
	_player.global_position = inside
	_player.velocity = Vector3.ZERO
	_player.reset_physics_interpolation()
	_player.set("_cam_yaw", PI)
	for n in range(30):
		await physics_frame
	if not _check(_player.is_on_floor(),"inside staging unsupported"):
		return
	_previous = _player.global_position
	_last_floor_y = _previous.y
	_air_time = 0.0
	for point: Vector3 in [Vector3(1.7,0,17.5), Vector3(1.7,0,23.0)]:
		if not await _walk_to(point,"physical neighborhood"):
			return
		print("GAME23 PHYSICAL STEP ",_player.global_position," grounded ",_player.is_on_floor())
	await _game23_clear("GAME23_NEIGHBORHOOD_CLEAN")
	print("GAME23 SCHOOL GATE TO PUBLIC STREET=PASS; no home assignment tested")
	quit(0)

func _leg(index: int, outbound: bool) -> bool:
	var points := _links[index].duplicate()
	if not outbound:
		points.reverse()
	var station := STATIONS[index + int(outbound)]
	points.append(_mode.anchors[station])
	for point: Vector3 in points:
		if not await _walk_to(point, station):
			return false
	return true

func _walk_to(point: Vector3, station: String) -> bool:
	var distance := _offset(point).length()
	var best := distance
	var stalled := 0.0
	var budget := ceili((distance / 2.5 + 1.25) / _dt)
	for tick: int in range(budget):
		var offset := _offset(point)
		if offset.length() <= ARRIVAL:
			_release()
			for n: int in range(ceili(0.22 / _dt)):
				if not await _step():
					return false
			return _check(_offset(point).length() <= 0.65 and _player.is_on_floor(), "missed waypoint toward %s at %s" % [station, point])
		if offset.length() < best - 0.07:
			best = offset.length()
			stalled = 0.0
		stalled += _dt
		if stalled > 0.75:
			break
		var local := offset.normalized().rotated(Vector3.UP, -float(_player.get("_cam_yaw")))
		_release()
		if absf(local.x) > 0.03:
			Input.action_press(MOVE[0] if local.x < 0.0 else MOVE[1], absf(local.x))
		if absf(local.z) > 0.03:
			Input.action_press(MOVE[2] if local.z < 0.0 else MOVE[3], absf(local.z))
		if not await _step():
			return false
	return _check(false, "stalled toward %s at %s; player at %s" % [station, point, _player.global_position])

func _offset(point: Vector3) -> Vector3:
	var offset := point - _player.global_position
	offset.y = 0.0
	return offset

func _step() -> bool:
	await physics_frame
	var position := _player.global_position
	var travel := position.distance_to(_previous)
	_previous = position
	if _player.is_on_floor():
		_last_floor_y = position.y
		_air_time = 0.0
	else:
		_air_time += _dt
	return _check(position.is_finite() and travel <= 0.25 + 9.0 * _dt and position.y >= _last_floor_y - 0.85 and _air_time <= 0.45, "fall or respawn near %s" % position)

func _entry(before: String, after: String, panel: String, touch: bool) -> bool:
	if not _check(_mode.phase == before and _mode.can_interact(), "entry unavailable for %s" % before):
		return false
	if touch:
		if not await _tap(_mode._interact):
			return false
	else:
		_key(KEY_E)
		if not await _step():
			return false
	return _check(_mode.phase == after and _mode._panel == panel, "unexpected transition from %s" % before)

func _key(key: Key) -> void:
	for down: bool in [true, false]:
		var event := InputEventKey.new()
		event.keycode = key
		event.physical_keycode = key
		event.pressed = down
		root.push_input(event, true)

func _tap(button: Button) -> bool:
	await process_frame
	if not _check(button.is_visible_in_tree() and not button.disabled, "required Daily button unavailable"):
		return false
	var point := button.get_global_transform_with_canvas() * (button.size * 0.5)
	for down: bool in [true, false]:
		var event := InputEventScreenTouch.new()
		event.index = 8
		event.position = point
		event.pressed = down
		root.push_input(event, true)
	return await _step()

func _release() -> void:
	for action: StringName in MOVE:
		if InputMap.has_action(action):
			Input.action_release(action)

func _check(ok: bool, reason: String) -> bool:
	if not ok:
		_release()
		push_error("DAILY_WALK=FAIL: " + reason)
		quit(1)
	return ok


func _evidence(name: String) -> void:
	if not "--campus-capture" in OS.get_cmdline_user_args() or DisplayServer.get_name() == "headless":
		return
	await process_frame
	await RenderingServer.frame_post_draw
	var image: Image = root.get_texture().get_image()
	if image != null and not image.is_empty():
		var result := image.save_png("res://qa_evidence/" + name + ".png")
		print("CAMPUS_CAPTURE ", name, " ", result)


func _game23_clear(name: String) -> void:
	var overlay: CanvasLayer
	for child in _mode.get_children():
		if child is CanvasLayer:
			overlay = child
			break
	var touch = _mode.get_parent().get("touch")
	var had_overlay: bool = overlay != null and overlay.visible
	var had_touch: bool = touch != null and touch.visible
	paused = true
	if had_overlay:
		overlay.hide()
	if had_touch:
		touch.hide()
	await _evidence(name)
	if had_overlay:
		overlay.show()
	if had_touch:
		touch.show()
	paused = false
