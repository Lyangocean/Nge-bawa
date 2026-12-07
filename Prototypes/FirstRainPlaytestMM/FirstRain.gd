extends Control

const SPAWN: Vector2 = Vector2(130, 148)
const CLASSMATE: Vector2 = Vector2(309, 190)
const CLASSMATE_HIT: Rect2 = Rect2(283, 164, 52, 52)
const WALK_AREA: Rect2 = Rect2(44, 114, 552, 151)
const ORIGIN: Vector2 = Vector2(403, 215)
const TARGET: Vector2 = Vector2(530, 218)
const RESTART: Rect2 = Rect2(499, 20, 113, 44)
const INK: Color = Color("f3efda")
const GOLD: Color = Color("ffd88d")
const BLUE: Color = Color("ade9ed")
const NONE: int = -2
const MOUSE: int = -1

enum Phase { WALK, READY, SHOT, DONE }
var phase: Phase = Phase.WALK
var player_position: Vector2 = SPAWN
var destination: Vector2 = SPAWN
var too_far: bool = false
var pointer: int = NONE
var angle: float = 0.0
var power: float = 0.75
var marble: Vector2 = ORIGIN
var stop_at: Vector2 = ORIGIN
var shots: int = 0
var score: int = 0
var feedback: String = ""

func _ready() -> void:
	if OS.get_cmdline_user_args().has("--self-test"):
		_run_self_test()

func _process(delta: float) -> void:
	var arrows: Vector2 = Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down")
	if phase == Phase.WALK:
		_walk(delta, arrows)
	elif phase == Phase.READY and pointer == NONE:
		angle = wrapf(angle + arrows.x * 2.2 * delta, -PI, PI)
		power = clampf(power - arrows.y * delta, 0.08, 1.0)
	queue_redraw()

func _physics_process(delta: float) -> void:
	_advance_shot(delta)

func _walk(delta: float, direction: Vector2) -> void:
	var previous: Vector2 = player_position
	if direction != Vector2.ZERO:
		player_position = (player_position + direction * 155.0 * delta).clamp(WALK_AREA.position, WALK_AREA.end)
		destination = player_position
	else:
		player_position = player_position.move_toward(destination, 155.0 * delta)
	if previous != player_position:
		too_far = false

func _in_talk_range() -> bool:
	return player_position.distance_squared_to(CLASSMATE) <= 4096.0

func _try_talk() -> bool:
	if phase != Phase.WALK:
		return false
	too_far = not _in_talk_range()
	if too_far:
		return false
	destination = player_position
	_restart(true)
	return true

func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_R:
			_restart()
		elif event.keycode == KEY_ENTER or event.keycode == KEY_KP_ENTER:
			if phase == Phase.WALK:
				_try_talk()
			else:
				_fire()
	elif event is InputEventScreenTouch:
		_pointer_button(event.index, event.position, event.pressed, event.canceled)
	elif event is InputEventScreenDrag:
		_aim_drag(event.index, event.position)
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		_pointer_button(MOUSE, event.position, event.pressed)
	elif event is InputEventMouseMotion:
		_aim_drag(MOUSE, event.position)

func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		pointer = NONE

func _pointer_button(id: int, point: Vector2, pressed: bool, canceled: bool = false) -> void:
	if canceled:
		if id == pointer:
			pointer = NONE
		return
	if not pressed:
		if id == pointer:
			_aim_drag(id, point)
			pointer = NONE
			if power >= 0.08:
				_fire()
		return
	if phase == Phase.WALK:
		if CLASSMATE_HIT.has_point(point):
			_try_talk()
		elif WALK_AREA.has_point(point):
			destination = point
			too_far = false
	elif RESTART.has_point(point):
		_restart()
	elif phase == Phase.READY and pointer == NONE and point.distance_to(ORIGIN) <= 23.0:
		pointer = id
		_aim_drag(id, point)

func _aim_drag(id: int, point: Vector2) -> void:
	if phase == Phase.READY and id == pointer:
		var pull: Vector2 = ORIGIN - point
		power = clampf(pull.length() / 78.0, 0.0, 1.0)
		if pull != Vector2.ZERO:
			angle = pull.angle()

func _fire() -> bool:
	if phase != Phase.READY or pointer != NONE or power < 0.08:
		return false
	marble = ORIGIN
	stop_at = ORIGIN + Vector2.from_angle(angle) * power * 182.0
	stop_at = stop_at.clamp(Vector2(46, 174), Vector2(594, 266))
	phase = Phase.SHOT
	return true

func _advance_shot(delta: float) -> void:
	if phase != Phase.SHOT:
		return
	var next: Vector2 = marble.move_toward(stop_at, 250.0 * delta)
	var hit: bool = Geometry2D.get_closest_point_to_segment(TARGET, marble, next).distance_to(TARGET) <= 13.0
	marble = TARGET if hit else next
	if hit or marble == stop_at:
		shots += 1
		score += int(hit)
		feedback = "ထိတယ်။" if hit else "လွဲသွားတယ်။"
		phase = Phase.DONE if shots == 3 else Phase.READY

func _restart(enter_practice: bool = false) -> void:
	if phase == Phase.WALK and not enter_practice:
		return
	phase = Phase.READY
	pointer = NONE
	angle = 0.0
	power = 0.75
	marble = ORIGIN
	stop_at = ORIGIN
	shots = 0
	score = 0
	feedback = ""

func _label(x: float, y: float, value: String, size: int = 16, color: Color = INK) -> void:
	draw_string(preload("res://NotoSansMyanmar-Variable.ttf"), Vector2(x, y), value, HORIZONTAL_ALIGNMENT_LEFT, -1, size, color)

func _draw() -> void:
	draw_rect(Rect2(0, 0, 640, 360), Color("182725"))
	draw_rect(Rect2(28, 74, 584, 205), Color("435b50"))
	draw_rect(Rect2(28, 74, 584, 91), Color("615a49"))
	draw_line(Vector2(28, 165), Vector2(612, 165), Color("a7a18a"), 2.0)
	for index in range(24):
		var start: Vector2 = Vector2(42 + index * 24, 177 + (index * 37) % 84)
		draw_line(start, start + Vector2(-5, 9), Color("748b80"), 1.0, true)
	draw_rect(Rect2(514, 200, 12, 35), Color("554333"))
	draw_circle(Vector2(520, 191), 28.0, Color("324e3a"))
	draw_circle(Vector2(540, 186), 18.0, Color("324e3a"))
	_label(48, 101, "ကျောင်းစင်္ကြံ")
	_label(48, 257, "မိုးစိုနေတဲ့ ကျောင်းဝင်း")
	_label(488, 257, "ညောင်ပင်")
	_label(28, 39, "ပထမဆုံးမိုး", 26)
	if phase == Phase.WALK:
		_label(28, 60, "ဇွန်လ · ကျောင်းသစ်မှာ ပထမဆုံးနေ့", 15)
		if _in_talk_range():
			draw_circle(CLASSMATE, 19.0, GOLD, false, 2.0, true)
		draw_circle(CLASSMATE, 10.0, GOLD)
		_label(271, 160, "အတန်းဖော်")
		if player_position != destination:
			draw_circle(destination, 5.0, INK, false, 1.0, true)
		draw_circle(player_position, 9.0, BLUE)
		_label(player_position.x - 12, player_position.y - 15, "မင်း", 14)
		_label(28, 309, "အတန်းဖော်နဲ့ စကားပြောပါ။" if _in_talk_range() else ("စကားပြောဖို့ နားကိုကပ်ပါ။" if too_far else "အတန်းဖော်ဆီ သွားပါ။"), 22, GOLD)
		_label(28, 334, "အတန်းဖော်ကို နှိပ်ပါ၊ ဒါမှမဟုတ် Enter နှိပ်ပါ။" if _in_talk_range() else "မြေပြင်ကို နှိပ်ပါ၊ ဒါမှမဟုတ် မြားခလုတ်တွေ သုံးပါ။")
		return
	_label(28, 60, "ဂေါ်လီ · ညောင်ပင်အောက်မှာ သုံးချက် လေ့ကျင့်မယ်")
	draw_rect(RESTART, Color("354c46"))
	_label(506, 48, "ပြန်စမယ် / R")
	_label(48, 138, "ရမှတ် %d/3     ပစ်ပြီး %d/3" % [score, shots], 20, GOLD)
	draw_circle(TARGET, 10.0, GOLD)
	if phase == Phase.READY:
		var tip: Vector2 = (ORIGIN + Vector2.from_angle(angle) * power * 182.0).clamp(Vector2(46, 174), Vector2(594, 266))
		draw_line(ORIGIN, tip, BLUE, 2.0, true)
		draw_circle(tip, 3.0, BLUE)
		_label(48, 159, "အား %d%%" % roundi(power * 100.0), 14)
	draw_circle(ORIGIN if phase == Phase.READY else marble, 7.0, BLUE)
	if phase == Phase.DONE:
		_label(28, 309, "%s ပြီးပြီ။ သုံးချက်မှာ %d ချက် ထိတယ်။" % [feedback, score], 20, GOLD)
		_label(28, 334, "အတန်းဖော်: မနက်ဖြန် မုန့်စားဆင်းရင် ငါတို့နားလာထိုင်နော်။")
	else:
		var prompt: String = "အတန်းဖော်: သုံးချက်လောက် စမ်းပစ်မလား။" if feedback.is_empty() else feedback + " နောက်တစ်ချက် စမ်းပစ်ကြည့်။"
		_label(28, 309, "ဂေါ်လီလုံး လိမ့်နေတယ်…" if phase == Phase.SHOT else prompt, 20, GOLD)
		_label(28, 334, "နောက်ဆွဲပြီး လွှတ်ပါ။ ဘယ်/ညာနဲ့ ချိန်၊ အပေါ်/အောက်နဲ့ အားညှိ၊ Enter နဲ့ ပစ်ပါ။", 15)

func _run_self_test() -> void:
	var passed: bool = not _try_talk() and too_far and phase == Phase.WALK
	_pointer_button(MOUSE, CLASSMATE + Vector2(-32, 0), true)
	for step in range(120):
		_walk(1.0 / 60.0, Vector2.ZERO)
	passed = _in_talk_range() and not too_far and passed
	_restart()
	passed = phase == Phase.WALK and passed
	_pointer_button(MOUSE, CLASSMATE, true)
	passed = phase == Phase.READY and not _try_talk() and passed
	for attempt in range(3):
		_pointer_button(0, ORIGIN, true)
		passed = not _fire() and passed
		_pointer_button(0, ORIGIN + (Vector2(0, 65) if attempt == 1 else Vector2(-65, 0)), false)
		passed = phase == Phase.SHOT and shots == attempt and not _fire() and passed
		for step in range(120):
			_advance_shot(1.0 / 60.0)
		passed = shots == attempt + 1 and score == [1, 1, 2][attempt] and passed
		passed = phase == (Phase.DONE if attempt == 2 else Phase.READY) and passed
	passed = not _fire() and passed
	_pointer_button(0, RESTART.get_center(), true)
	_pointer_button(0, ORIGIN, false)
	passed = phase == Phase.READY and shots == 0 and score == 0 and marble == ORIGIN and pointer == NONE and feedback.is_empty() and passed
	print("FIRST_RAIN_N2_TEST=PASS" if passed else "FIRST_RAIN_N2_TEST=FAIL")
	get_tree().quit(0 if passed else 1)
