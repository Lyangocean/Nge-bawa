class_name PlaytestDriver
extends Node
## Scripted play session for finding bugs (`-- --playtest <out_dir>`, windowed so it renders).
## Presses the real named input actions (the same path as the keyboard, gamepad and touch
## controls), walks the student into every landmark, and saves a screenshot and a
## "PLAYTEST ..." log line per scenario. Exits 1 if any scenario's check fails.

var main: Node
var player: CharacterBody3D
var out_dir: String = "user://playtest"
var failures: PackedStringArray = []
var _frame_times: PackedFloat32Array = []


func run() -> void:
	DirAccess.make_dir_recursive_absolute(out_dir)
	await _frames(60)
	await _shot("00_spawn")

	await _scenario_walk()
	await _scenario_camera()
	await _scenario_sprint_turns()
	await _scenario_jump_glide()
	await _scenario_stairs("main_school_steps", Vector3(0.0, 0.3, -18.0), 2.5, 0.35)
	await _scenario_stairs("ext_stair_east", Vector3(16.2, 0.3, -15.6), 4.5, 3.6)
	await _scenario_wall()
	await _scenario_npc()
	await _scenario_high_fall()
	await _scenario_world_edge()
	await _scenario_caps()
	await _scenario_toggles()

	var avg := 0.0
	var worst := 0.0
	for i: int in range(30, _frame_times.size()):  # the first frames are loading, not play
		avg += _frame_times[i]
		worst = maxf(worst, _frame_times[i])
	avg /= maxf(1.0, _frame_times.size() - 30)
	_log("frame_ms avg=%.2f worst=%.2f" % [avg * 1000.0, worst * 1000.0])
	_check(worst < 0.05, "no gameplay frame over 50 ms (worst %.1f ms)" % (worst * 1000.0))
	if failures.is_empty():
		_log("result=PASS")
	else:
		_log("result=FAIL (%d): %s" % [failures.size(), "; ".join(failures)])
	get_tree().quit(1 if not failures.is_empty() else 0)


var _last_line: String = "start"
## Frames to leave out of the timing: saving a PNG stalls the frame it happens on.
var _skip_timing: int = 0

func _process(delta: float) -> void:
	if _skip_timing > 0:
		_skip_timing -= 1
		return
	_frame_times.append(delta)
	if delta > 0.05 and _frame_times.size() > 30:
		print("PLAYTEST hitch %.0f ms after: %s" % [delta * 1000.0, _last_line])


# --- scenarios --------------------------------------------------------------------

func _scenario_walk() -> void:
	var start := player.global_position
	await _hold([&"move_forward"], 2.0)
	var moved := start.distance_to(player.global_position)
	_check(moved > 6.0, "walk 2 s covers > 6 m (got %.2f)" % moved)
	await _shot("01_walk_end")


func _scenario_camera() -> void:
	var yaw0: float = player.get("_cam_yaw")
	await _hold([&"camera_left"], 1.0)
	var turned := absf(wrapf(float(player.get("_cam_yaw")) - yaw0, -PI, PI))
	_check(turned > 1.5, "camera_left turns the camera (%.2f rad)" % turned)
	await _shot("02_camera_turned")
	await _hold([&"camera_right"], 1.0)


func _scenario_sprint_turns() -> void:
	var start := player.global_position
	await _hold([&"move_forward", &"sprint"], 1.2)
	await _shot("03_sprint")
	await _hold([&"move_right", &"sprint"], 0.8)
	await _hold([&"move_back", &"sprint"], 0.8)
	_check(start.distance_to(player.global_position) > 4.0, "sprinting moves the student")


func _scenario_jump_glide() -> void:
	await _frames(20)
	var y0 := player.global_position.y
	Input.action_press(&"jump")
	await _frames(22)
	Input.action_release(&"jump")
	await _frames(3)
	Input.action_press(&"jump")
	Input.action_press(&"move_forward")
	await _frames(30)
	var gliding: bool = player.get("gliding")
	_check(gliding, "second jump press opens the parasol")
	await _shot("04_glide")
	Input.action_release(&"jump")
	Input.action_release(&"move_forward")
	await _frames(90)
	_check(player.is_on_floor(), "lands after the glide")
	_log("jump start_y=%.2f" % y0)


## Walks toward -Z (camera yaw 0) from `at` for `seconds`.
func _scenario_stairs(label: String, at: Vector3, seconds: float, min_rise: float) -> void:
	await _teleport(at, 0.0)
	var y0 := player.global_position.y
	await _hold([&"move_forward"], seconds)
	var rise := player.global_position.y - y0
	_log("%s rise=%.2f pos=%s" % [label, rise, player.global_position.snapped(Vector3.ONE * 0.01)])
	_check(rise >= min_rise, "%s: climbs at least %.2f m (got %.2f)" % [label, min_rise, rise])
	await _shot("05_" + label)


func _scenario_wall() -> void:
	# Main school front wall is behind the veranda at z ~ -24; push into it for 2 s.
	await _teleport(Vector3(-8.0, 0.6, -18.0), 0.0)
	var samples: PackedFloat32Array = []
	Input.action_press(&"move_forward")
	for i: int in 120:
		await get_tree().physics_frame
		samples.append(player.global_position.z)
	Input.action_release(&"move_forward")
	var jitter := 0.0
	for i: int in range(100, 120):
		jitter = maxf(jitter, absf(samples[i] - samples[i - 1]))
	_log("wall push z_end=%.2f jitter=%.4f anim=%s" % [samples[119], jitter, _anim()])
	_check(jitter < 0.01, "pushing into a wall doesn't jitter (%.4f)" % jitter)
	await _shot("06_wall")


func _scenario_npc() -> void:
	await _teleport(Vector3(-3.4, 0.3, -10.0), 0.0)
	var d := 99.0
	Input.action_press(&"move_forward")
	for i: int in 90:
		await get_tree().physics_frame
		d = minf(d, Vector2(player.global_position.x + 3.4, player.global_position.z + 13.0).length())
	Input.action_release(&"move_forward")
	_log("npc closest=%.2f pos=%s" % [d, player.global_position.snapped(Vector3.ONE * 0.01)])
	_check(d > 0.3, "the student doesn't walk through a classmate (dist %.2f)" % d)
	await _shot("07_npc")


func _scenario_high_fall() -> void:
	await _teleport(Vector3(-2.0, 14.0, -8.0), 0.0)
	var fell_ok := false
	for i: int in 240:
		await get_tree().physics_frame
		if player.is_on_floor():
			fell_ok = true
			break
	_check(fell_ok, "a long fall lands on the ground")
	await _frames(4)
	await _shot("08_after_high_fall")


func _scenario_world_edge() -> void:
	# Walk out of the far east side of the map and see what happens.
	await _teleport(Vector3(55.0, 1.0, 0.0), -PI * 0.5)
	await _hold([&"move_forward"], 4.0)
	var p := player.global_position
	_log("world edge pos=%s on_floor=%s" % [p.snapped(Vector3.ONE * 0.01), player.is_on_floor()])
	_check(p.y > -5.0, "the student can't fall out of the world (y %.2f)" % p.y)
	await _shot("09_world_edge")


func _scenario_caps() -> void:
	var caps := get_tree().get_nodes_in_group(&"interest_points").filter(func(n: Node) -> bool: return n is BottleCap)
	var before := Scrapbook.count(&"bottle_cap")
	for c: Node in caps:
		await _teleport((c as Node3D).global_position + Vector3(0, 0.2, 1.2), 0.0)
		await _hold([&"move_forward"], 0.6)
	await _frames(30)
	var got := Scrapbook.count(&"bottle_cap") - before
	_log("caps available=%d collected=%d" % [caps.size(), got])
	for c: Variant in caps:
		if is_instance_valid(c) and not bool((c as Node).get("_taken")):
			_log("cap left behind: %s at %s" % [(c as Node).name, (c as Node3D).global_position.snapped(Vector3.ONE * 0.01)])
	_check(got == caps.size(), "every bottle cap can be collected (%d/%d)" % [got, caps.size()])
	await _shot("10_caps_done")


func _scenario_toggles() -> void:
	await _tap(&"next_phase")
	await _frames(150)
	await _shot("11_next_phase")
	await _tap(&"toggle_pixel")
	await _frames(10)
	_check(bool(main.get("pixel_mode")), "P turns Pixel Sunlight on")
	await _shot("12_pixel")
	await _tap(&"toggle_pixel")
	await _frames(5)


# --- helpers ----------------------------------------------------------------------

func _teleport(pos: Vector3, cam_yaw: float) -> void:
	_skip_timing = 3  # new area: streaming in grass chunks and shadows isn't gameplay
	player.global_position = pos
	player.velocity = Vector3.ZERO
	player.reset_physics_interpolation()
	player.set("_cam_yaw", cam_yaw)
	await _frames(40)


func _hold(actions: Array[StringName], seconds: float) -> void:
	for a: StringName in actions:
		Input.action_press(a)
	await get_tree().create_timer(seconds, true, true).timeout
	for a: StringName in actions:
		Input.action_release(a)


func _tap(action: StringName) -> void:
	var ev := InputEventAction.new()
	ev.action = action
	ev.pressed = true
	Input.parse_input_event(ev)
	await _frames(2)
	var up := InputEventAction.new()
	up.action = action
	up.pressed = false
	Input.parse_input_event(up)
	await _frames(2)


func _frames(n: int) -> void:
	for i: int in n:
		await get_tree().physics_frame


func _shot(shot_name: String) -> void:
	await get_tree().process_frame
	await get_tree().process_frame
	var path := out_dir.path_join(shot_name + ".png")
	get_viewport().get_texture().get_image().save_png(path)
	_skip_timing = 3


func _anim() -> String:
	var ap: AnimationPlayer = player.get("anim_player")
	return ap.current_animation if ap else "none"


func _check(ok: bool, what: String) -> void:
	_log(("ok   " if ok else "FAIL ") + what)
	if not ok:
		failures.append(what)


func _log(text: String) -> void:
	_last_line = text
	print("PLAYTEST ", text)
