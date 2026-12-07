extends SceneTree

const FIRST_RAIN: PackedScene = preload("res://FirstRain.tscn")
const MYANMAR: Font = preload("res://NotoSansMyanmar-Variable.ttf")
const ORIGIN := Vector2(403, 215)
const TARGET := Vector2(530, 218)
const PULL := ORIGIN - Vector2(65, 0)
const RESTART := Rect2(499, 20, 113, 44)
const STEP := 1.0 / 60.0
const NO_POINTER := -2
enum { WALK, READY, SHOT }

var game: Control
var failures: int = 0

func _initialize() -> void:
	call_deferred("_run")

func _check(ok: bool, label: String) -> void:
	if not ok:
		failures += 1
		printerr("FAIL " + label)

func _key(code: Key) -> void:
	var event := InputEventKey.new()
	event.keycode = code
	event.pressed = true
	game.call("_input", event)

func _mouse(point: Vector2, pressed: bool) -> void:
	var event := InputEventMouseButton.new()
	event.button_index = MOUSE_BUTTON_LEFT
	event.position = point
	event.pressed = pressed
	game.call("_input", event)

func _touch(id: int, point: Vector2, pressed: bool, canceled: bool = false) -> void:
	var event := InputEventScreenTouch.new()
	event.index = id
	event.position = point
	event.pressed = pressed
	event.canceled = canceled
	game.call("_input", event)

func _drag(id: int, point: Vector2) -> void:
	var event: InputEvent
	if id < 0:
		var motion := InputEventMouseMotion.new()
		motion.position = point
		event = motion
	else:
		var drag := InputEventScreenDrag.new()
		drag.index = id
		drag.position = point
		event = drag
	game.call("_input", event)

func _run() -> void:
	game = FIRST_RAIN.instantiate() as Control
	game.process_mode = Node.PROCESS_MODE_DISABLED
	root.add_child(game)
	game.set_process(false)
	game.set_physics_process(false)
	game.set_process_input(false)

	_key(KEY_R)
	_mouse(RESTART.get_center(), true)
	_key(KEY_ENTER)
	_check(game.get("phase") == WALK and game.get("too_far"), "spawn reset and distant talk stay in WALK")
	_mouse(Vector2(277, 190), true)
	for step in range(120):
		game.call("_walk", STEP, Vector2.ZERO)
	_check(game.get("player_position") == Vector2(277, 190), "walk reaches talk range")
	_key(KEY_R)
	_mouse(RESTART.get_center(), true)
	_check(game.get("phase") == WALK, "reset in range still requires talk")
	_mouse(Vector2(309, 190), true)
	_check(game.get("phase") == READY, "classmate interaction enters practice")

	_touch(0, ORIGIN, true)
	_drag(0, PULL)
	_drag(1, ORIGIN + Vector2(0, 65))
	_touch(1, PULL, false)
	_check(game.get("phase") == READY and game.get("pointer") == 0 and is_zero_approx(float(game.get("angle"))), "wrong finger cannot aim or shoot")
	_touch(0, PULL, false, true)
	game.call("_advance_shot", STEP)
	_check(game.get("phase") == READY and game.get("pointer") == NO_POINTER and game.get("shots") == 0, "touch cancel releases without firing")

	for finger in [false, true]:
		var label: String = "touch" if finger else "mouse"
		if finger:
			_touch(0, ORIGIN, true)
		else:
			_mouse(ORIGIN, true)
		_drag(0 if finger else -1, PULL)
		_check(is_equal_approx(float(game.get("power")), 65.0 / 78.0), label + " drag sets power")
		if finger:
			_touch(0, PULL, false)
		else:
			_mouse(PULL, false)
		_check(game.get("phase") == SHOT, label + " release fires")
		for step in range(120):
			game.call("_advance_shot", STEP)
		_check(game.get("marble") == TARGET and game.get("shots") == 1 and game.get("score") == 1, label + " hits the same target and scores once")
		_key(KEY_ENTER)
		game.call("_advance_shot", STEP)
		_check(game.get("phase") == SHOT and game.get("marble") != ORIGIN, label + " Enter starts a moving shot")
		if finger:
			_mouse(RESTART.get_center(), true)
		else:
			_key(KEY_R)
		game.call("_advance_shot", 1.0)
		_check(game.get("phase") == READY and game.get("marble") == ORIGIN and game.get("stop_at") == ORIGIN and game.get("pointer") == NO_POINTER and game.get("shots") == 0 and game.get("score") == 0 and game.get("feedback") == "", ("restart rectangle" if finger else "R") + " clears moving shot and score")

	_check(MYANMAR.get_string_size("ပြန်စမယ် / R", HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x <= RESTART.end.x - 506.0, "Burmese restart label fits at size 16")
	_check(MYANMAR.get_string_size("နောက်ဆွဲပြီး လွှတ်ပါ။ ဘယ်/ညာနဲ့ ချိန်၊ အပေါ်/အောက်နဲ့ အားညှိ၊ Enter နဲ့ ပစ်ပါ။", HORIZONTAL_ALIGNMENT_LEFT, -1, 15).x <= 584.0, "Burmese gameplay instruction fits at size 15")
	print("GAW_LI_INPUT_QA=PASS" if failures == 0 else "GAW_LI_INPUT_QA=FAIL")
	quit(0 if failures == 0 else 1)