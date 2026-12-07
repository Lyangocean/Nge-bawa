extends Control

signal closed

const MYANMAR_FONT = preload("res://assets/fonts/NotoSansMyanmar-Variable.ttf")
const DEFAULT_POWER := 0.45
const SPIN_SECONDS := 2.0
const READY_TEXT := "ကြိုးကို ဆွဲပြီး လွှတ်ပါ"
const COLOR_TEXT := Color("eedbbc")
const COLOR_MUTED := Color("ccb99d")

var _power: float = DEFAULT_POWER
var _attempts: int = 0
var _board: Control
var _art: PracticeBoard
var _hint: Label
var _play: Button
var _back: Button
var _reduced_motion := false
var _spinning := false
var _elapsed := 0.0
var _speed := 0.0
var _pointer := -1
var _target: Control
var _drag_origin := Vector2.ZERO
var _charge_before_drag := DEFAULT_POWER
var _closing := false


class PracticeBoard extends Control:
	var power := 0.45
	var angle := 0.0
	var motion := 0.0
	var pulling := false
	var rope_end := Vector2.ZERO

	func _draw() -> void:
		var bounds := Rect2(Vector2.ZERO, size)
		var rim := StyleBoxFlat.new()
		rim.bg_color = Color("705442")
		rim.border_color = Color("a38763")
		rim.set_border_width_all(1)
		rim.set_corner_radius_all(12)
		draw_style_box(rim, bounds)
		var hub := Vector2(size.x * 0.5, size.y * 0.47)
		var radius := clampf(minf(size.x * 0.13, size.y * 0.29), 16.0, 62.0)
		var yard := minf(size.y * 0.39, radius * 1.52)
		draw_circle(hub, yard, Color("795c47"), true, -1.0, true)
		draw_arc(hub, yard, 0.0, TAU, 64, Color("947759"), 1.0, true)
		for i in range(10):
			var side := -1.0 if i < 5 else 1.0
			var offset := Vector2(yard * 1.3 + float(i % 5) * 12.0, (-2.0 + float(i % 5)) * 8.0)
			var mark := hub + Vector2(side * offset.x, offset.y)
			if mark.x > 10.0 and mark.x < size.x - 18.0:
				draw_line(mark, mark + Vector2(6.0, -1.5), Color("9a7b5d"), 1.0, true)
		if motion > 0.0:
			for i in range(2):
				var start := angle + float(i) * PI
				draw_arc(hub, radius * (1.25 + float(i) * 0.13), start, start + 0.85, 18, Color(0.98, 0.84, 0.62, motion * 0.46), 2.0, true)
		draw_circle(hub + Vector2(2.0, 5.0), radius + 1.0, Color("574034"), true, -1.0, true)
		draw_circle(hub, radius, Color("462f28"), true, -1.0, true)
		draw_circle(hub, radius * 0.94, Color("b87c4b"), true, -1.0, true)
		draw_circle(hub, radius * 0.78, Color("805034"), true, -1.0, true)
		draw_circle(hub, radius * 0.70, Color("cf9b64"), true, -1.0, true)
		draw_arc(hub, radius * 0.53, 0.0, TAU, 48, Color("9c623c"), 1.5, true)
		for i in range(6):
			var direction := Vector2.from_angle(angle + TAU * float(i) / 6.0)
			draw_line(hub + direction * radius * 0.57, hub + direction * radius * 0.67, Color("754830"), 2.0, true)
		var inlay := Vector2.from_angle(angle)
		draw_line(hub + inlay * radius * 0.80, hub + inlay * radius * 0.93, Color("f3cd91"), 3.0, true)
		draw_circle(hub, radius * 0.25, Color("78523b"), true, -1.0, true)
		draw_circle(hub + Vector2(-1.0, -1.0), radius * 0.14, Color("dfb47e"), true, -1.0, true)
		if pulling:
			var end := rope_end.clamp(Vector2(8.0, 8.0), size - Vector2(8.0, 16.0))
			var away := end - hub
			var start := hub + away.normalized() * minf(away.length(), radius * 0.97)
			var bend := start.lerp(end, 0.53) + Vector2(0.0, (1.0 - power) * minf(away.length() * 0.18, 20.0))
			var rope := PackedVector2Array([start, bend, end])
			draw_polyline(rope, Color("463226"), 5.0, true)
			draw_polyline(rope, Color("e4c093"), 2.5, true)
			draw_circle(end, 4.0, Color("ebcba2"), true, -1.0, true)
		var width := minf(size.x * 0.42, 200.0)
		var track := Rect2((size.x - width) * 0.5, size.y - 9.0, width, 3.0)
		draw_rect(track, Color("4f3b31"))
		draw_rect(Rect2(track.position, Vector2(width * power, track.size.y)), Color("e5bb81"))


func _ready() -> void:
	hide()
	set_process(false)
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	var palette := Theme.new()
	palette.default_font = MYANMAR_FONT
	palette.default_font_size = 16
	palette.set_color("font_color", "Label", COLOR_TEXT)
	for state in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color"]:
		palette.set_color(state, "Button", COLOR_TEXT)
	palette.set_color("font_disabled_color", "Button", COLOR_MUTED)
	palette.set_stylebox("normal", "Button", _button_style(Color("684f3f")))
	palette.set_stylebox("hover", "Button", _button_style(Color("796049")))
	palette.set_stylebox("pressed", "Button", _button_style(Color("896748")))
	palette.set_stylebox("disabled", "Button", _button_style(Color("514238")))
	theme = palette

	var backdrop := ColorRect.new()
	backdrop.color = Color("392d28")
	backdrop.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(backdrop)
	backdrop.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var margin := MarginContainer.new()
	add_child(margin)
	margin.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	for edge in ["left", "right", "top", "bottom"]:
		margin.add_theme_constant_override("margin_" + edge, 10)
	var stack := VBoxContainer.new()
	stack.add_theme_constant_override("separation", 4)
	margin.add_child(stack)
	var title := Label.new()
	title.text = "ဂျင် စမ်းလှည့်မယ်"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size", 21)
	stack.add_child(title)
	_hint = Label.new()
	_hint.text = READY_TEXT
	_hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_hint.add_theme_color_override("font_color", COLOR_MUTED)
	stack.add_child(_hint)
	_art = PracticeBoard.new()
	_board = _art
	_board.custom_minimum_size.y = 92.0
	_board.size_flags_vertical = Control.SIZE_EXPAND_FILL
	stack.add_child(_board)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 6)
	stack.add_child(row)
	_play = _add_button(row, "လှည့်မယ်", _spin)
	_back = _add_button(row, "ကျောင်းဝင်းဆီ ပြန်မယ်", _close)


func _button_style(fill: Color) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = fill
	style.border_color = Color("9c7b59")
	style.set_border_width_all(1)
	style.set_corner_radius_all(8)
	style.content_margin_left = 8.0
	style.content_margin_right = 8.0
	return style


func _add_button(parent: Control, caption: String, action: Callable) -> Button:
	var button := Button.new()
	button.text = caption
	button.focus_mode = Control.FOCUS_NONE
	button.custom_minimum_size = Vector2(44.0, 44.0)
	button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	button.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	parent.add_child(button)
	button.pressed.connect(action)
	return button


func begin(reduced_motion: bool) -> void:
	_reduced_motion = reduced_motion
	_closing = false
	_cancel_pointer()
	_power = DEFAULT_POWER
	_attempts = 0
	_spinning = false
	_elapsed = 0.0
	_art.angle = 0.0
	_art.motion = 0.0
	_hint.text = READY_TEXT
	_play.text = "လှည့်မယ်"
	_play.disabled = false
	_refresh_board()
	set_process(false)
	show()


func _close() -> void:
	if not is_visible_in_tree() or _closing:
		return
	_closing = true
	_finish_close.call_deferred()


func _finish_close() -> void:
	if not _closing:
		return
	_cancel_pointer()
	_spinning = false
	set_process(false)
	hide()
	_closing = false
	closed.emit()


func _spin() -> void:
	if _spinning or _closing or not is_visible_in_tree():
		return
	_attempts += 1
	if _reduced_motion:
		_show_result()
		return
	_spinning = true
	_elapsed = 0.0
	_speed = lerpf(11.0, 29.0, _power)
	_art.motion = lerpf(0.40, 1.0, _power)
	_art.queue_redraw()
	_play.disabled = true
	_hint.text = "ဂျင် လည်နေတယ်"
	set_process(true)


func _process(delta: float) -> void:
	var next_elapsed := minf(_elapsed + delta, SPIN_SECONDS)
	var before := 1.0 - _elapsed / SPIN_SECONDS
	var after := 1.0 - next_elapsed / SPIN_SECONDS
	_art.angle = fposmod(_art.angle + _speed * (before + after) * 0.5 * (next_elapsed - _elapsed), TAU)
	_art.motion = after * lerpf(0.40, 1.0, _power)
	_elapsed = next_elapsed
	_art.queue_redraw()
	if _elapsed >= SPIN_SECONDS:
		_show_result()


func _show_result() -> void:
	_spinning = false
	_art.motion = 0.0
	_art.queue_redraw()
	set_process(false)
	_hint.text = "ဂျင် လှည့်ပြီးပြီ"
	_play.text = "ထပ်စမ်းမယ်"
	_play.disabled = false


func _input(event: InputEvent) -> void:
	if not is_visible_in_tree():
		return
	get_viewport().set_input_as_handled()
	if _closing or event.device == InputEvent.DEVICE_ID_EMULATION:
		return
	if event is InputEventScreenTouch:
		if event.canceled:
			if event.index == _pointer:
				_cancel_pointer()
		elif event.pressed:
			_press_pointer(event.index, event.position)
		else:
			_release_pointer(event.index, event.position)
	elif event is InputEventScreenDrag:
		_move_pointer(event.index, event.position)
	elif event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_LEFT:
		if event.canceled:
			if _pointer == -2:
				_cancel_pointer()
		elif event.pressed:
			_press_pointer(-2, event.position)
		else:
			_release_pointer(-2, event.position)
	elif event is InputEventMouseMotion:
		_move_pointer(-2, event.position)
	elif event is InputEventKey and event.pressed:
		var key: Key = event.keycode if event.keycode != KEY_NONE else event.physical_keycode
		if key == KEY_ESCAPE and not event.echo:
			_close()
		elif not _spinning and _pointer == -1:
			if key == KEY_LEFT or key == KEY_RIGHT:
				_power = clampf(_power + (0.05 if key == KEY_RIGHT else -0.05), 0.0, 1.0)
				_hint.text = READY_TEXT
				_refresh_board()
			elif key == KEY_SPACE and not event.echo:
				_spin()


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT or what == NOTIFICATION_WM_WINDOW_FOCUS_OUT:
		if _pointer != -1:
			_cancel_pointer()


func _local_point(control: Control, point: Vector2) -> Vector2:
	return control.get_global_transform_with_canvas().affine_inverse() * point


func _inside(control: Control, point: Vector2) -> bool:
	return Rect2(Vector2.ZERO, control.size).has_point(_local_point(control, point))


func _press_pointer(id: int, point: Vector2) -> void:
	if _pointer != -1:
		return
	if _inside(_back, point):
		_target = _back
	elif not _spinning and _inside(_play, point):
		_target = _play
	elif not _spinning and _inside(_board, point):
		_target = _board
		_drag_origin = _local_point(_board, point)
		_charge_before_drag = _power
		_art.pulling = true
		_art.rope_end = _drag_origin
		_art.queue_redraw()
	else:
		return
	_pointer = id
	if _target is Button:
		(_target as Button).set_pressed_no_signal(true)


func _move_pointer(id: int, point: Vector2) -> void:
	if id != _pointer:
		return
	if _target is Button:
		(_target as Button).set_pressed_no_signal(_inside(_target, point))
	elif _target == _board:
		var local := _local_point(_board, point)
		var pull := maxf(0.0, local.distance_to(_drag_origin) - 6.0)
		var reach := clampf(minf(_board.size.x * 0.32, _board.size.y * 0.85), 64.0, 180.0)
		_power = lerpf(_charge_before_drag, 1.0, clampf(pull / reach, 0.0, 1.0))
		_art.rope_end = local
		_refresh_board()


func _release_pointer(id: int, point: Vector2) -> void:
	if id != _pointer:
		return
	var target := _target
	if target == _board:
		_move_pointer(id, point)
	_clear_pointer()
	if target == _board or (target == _play and _inside(_play, point)):
		_spin()
	elif target == _back and _inside(_back, point):
		_close()


func _cancel_pointer() -> void:
	if _target == _board and _pointer != -1:
		_power = _charge_before_drag
	_clear_pointer()


func _clear_pointer() -> void:
	if _target is Button:
		(_target as Button).set_pressed_no_signal(false)
	_pointer = -1
	_target = null
	_art.pulling = false
	_refresh_board()


func _refresh_board() -> void:
	_art.power = _power
	_art.queue_redraw()
