extends Control

const SPAWN: Vector2 = Vector2(130, 148)
const CLASSMATE: Vector2 = Vector2(309, 190)
const CLASSMATE_HIT: Rect2 = Rect2(283, 164, 52, 52)
const WALK_AREA: Rect2 = Rect2(44, 114, 552, 151)
const TALK_RADIUS: float = 64.0
const WALK_SPEED: float = 155.0
const INK: Color = Color("f3efda")
const MUTED: Color = Color("c0cfca")
const GOLD: Color = Color("ffd88d")

var player_position: Vector2 = SPAWN
var destination: Vector2 = SPAWN
var completed: bool = false
var too_far: bool = false


func _ready() -> void:
	if OS.get_cmdline_user_args().has("--self-test"):
		_run_self_test()


func _process(delta: float) -> void:
	if completed:
		return
	var direction: Vector2 = Input.get_vector("ui_left", "ui_right", "ui_up", "ui_down")
	var previous_position: Vector2 = player_position
	if direction != Vector2.ZERO:
		player_position = (player_position + direction * WALK_SPEED * delta).clamp(WALK_AREA.position, WALK_AREA.end)
		destination = player_position
	else:
		player_position = player_position.move_toward(destination, WALK_SPEED * delta)
	if player_position != previous_position:
		too_far = false
		queue_redraw()


func _gui_input(event: InputEvent) -> void:
	if event is InputEventScreenTouch:
		var touch: InputEventScreenTouch = event as InputEventScreenTouch
		if touch.pressed:
			_handle_pointer(touch.position)
			accept_event()
	elif event is InputEventMouseButton:
		var mouse: InputEventMouseButton = event as InputEventMouseButton
		if mouse.pressed and mouse.button_index == MOUSE_BUTTON_LEFT:
			_handle_pointer(mouse.position)
			accept_event()


func _unhandled_key_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_accept") and not event.is_echo():
		_try_talk()
		get_viewport().set_input_as_handled()


func _handle_pointer(point: Vector2) -> void:
	if completed:
		return
	if CLASSMATE_HIT.has_point(point):
		_try_talk()
	elif WALK_AREA.has_point(point):
		destination = point
		too_far = false
		queue_redraw()


func _in_talk_range() -> bool:
	return player_position.distance_squared_to(CLASSMATE) <= TALK_RADIUS * TALK_RADIUS


func _try_talk() -> bool:
	if completed:
		return false
	if not _in_talk_range():
		too_far = true
		queue_redraw()
		return false
	completed = true
	too_far = false
	destination = player_position
	queue_redraw()
	return true


func _draw() -> void:
	var font: Font = ThemeDB.fallback_font
	draw_rect(Rect2(0, 0, 640, 360), Color("182725"))
	draw_rect(Rect2(28, 74, 584, 205), Color("435b50"))
	draw_rect(Rect2(28, 74, 584, 91), Color("615a49"))
	draw_line(Vector2(28, 165), Vector2(612, 165), Color("a7a18a"), 2.0)
	for index in range(24):
		var start: Vector2 = Vector2(42.0 + index * 24.0, 177.0 + float((index * 37) % 84))
		draw_line(start, start + Vector2(-5, 9), Color("748b80"), 1.0, true)
	draw_set_transform(Vector2(204, 239), 0.0, Vector2(2.8, 0.55))
	draw_circle(Vector2.ZERO, 14.0, Color("647f7e"))
	draw_set_transform(Vector2.ZERO)
	draw_set_transform(Vector2(423, 213), 0.0, Vector2(2.0, 0.5))
	draw_circle(Vector2.ZERO, 12.0, Color("647f7e"))
	draw_set_transform(Vector2.ZERO)
	draw_rect(Rect2(514, 200, 12, 35), Color("554333"))
	draw_circle(Vector2(520, 191), 28.0, Color("324e3a"))
	draw_circle(Vector2(540, 186), 18.0, Color("324e3a"))
	draw_string(font, Vector2(48, 101), "School veranda", HORIZONTAL_ALIGNMENT_LEFT, -1, 17, INK)
	draw_string(font, Vector2(48, 257), "Wet courtyard", HORIZONTAL_ALIGNMENT_LEFT, -1, 16, INK)
	draw_string(font, Vector2(488, 257), "Banyan", HORIZONTAL_ALIGNMENT_LEFT, -1, 16, INK)
	if not completed and _in_talk_range():
		draw_arc(CLASSMATE, 19.0, 0.0, TAU, 32, GOLD, 2.0, true)
	draw_circle(CLASSMATE, 10.0, GOLD)
	draw_string(font, CLASSMATE + Vector2(-38, -25), "Classmate", HORIZONTAL_ALIGNMENT_LEFT, -1, 16, INK)
	if not completed and player_position != destination:
		draw_arc(destination, 5.0, 0.0, TAU, 20, INK, 1.0, true)
	draw_circle(player_position, 10.0, Color("1b3534"))
	draw_circle(player_position, 7.0, Color("ade9ed"))
	draw_string(font, player_position + Vector2(-12, -15), "You", HORIZONTAL_ALIGNMENT_LEFT, -1, 14, INK)
	draw_string(font, Vector2(28, 39), "First Rain", HORIZONTAL_ALIGNMENT_LEFT, -1, 26, INK)
	draw_string(font, Vector2(28, 60), "June · First day at a new school", HORIZONTAL_ALIGNMENT_LEFT, -1, 15, MUTED)
	_draw_prompt(font)


func _draw_prompt(font: Font) -> void:
	var headline: String = "Walk over to the classmate."
	var detail: String = "Tap the ground to walk, or use the arrow keys."
	if completed:
		headline = "Gaw Li is next, under the banyan."
		detail = "Invitation accepted · End of opening"
	elif _in_talk_range():
		headline = "Talk to the classmate."
		detail = "Tap the classmate or press Enter."
	elif too_far:
		headline = "Move closer to talk."
		detail = "Tap the ground beside the classmate, or use the arrow keys."
	draw_string(font, Vector2(28, 309), headline, HORIZONTAL_ALIGNMENT_LEFT, -1, 22, GOLD)
	draw_string(font, Vector2(28, 334), detail, HORIZONTAL_ALIGNMENT_LEFT, -1, 16, INK)


func _run_self_test() -> void:
	var initial_ok: bool = (
		not completed and not too_far and player_position == SPAWN
		and destination == SPAWN and not _in_talk_range()
	)
	var rejected: bool = not _try_talk()
	var rejection_ok: bool = (
		rejected and not completed and too_far
		and player_position == SPAWN and destination == SPAWN
	)
	player_position = CLASSMATE + Vector2(-32, 0)
	var accepted_position: Vector2 = player_position
	var accepted: bool = _try_talk()
	var acceptance_ok: bool = (
		accepted and completed and not too_far
		and player_position == accepted_position and destination == accepted_position
	)
	var repeated: bool = _try_talk()
	var idempotence_ok: bool = (
		not repeated and completed and not too_far
		and player_position == accepted_position and destination == accepted_position
	)
	var passed: bool = initial_ok and rejection_ok and acceptance_ok and idempotence_ok
	print("FIRST_RAIN_TEST=PASS" if passed else "FIRST_RAIN_TEST=FAIL")
	get_tree().quit(0 if passed else 1)
