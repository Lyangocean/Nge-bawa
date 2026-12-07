extends Node

const TITLES: Array[String] = ["ကျောင်းသင်ပုန်း", "ကျောင်းခေါင်းလောင်း", "စက္ကူလှေ"]
const BOARD: String = "ရက်စွဲ — ဇွန်လ\nဒီနေ့ — ပထမဆုံးမိုး\nမိုးတိတ်ရင် ညောင်ပင်အောက်မှာ ဆုံမယ်။"
const BOAT: String = "မိုးရေစီးထဲ လွှတ်လိုက်တဲ့ စက္ကူလှေကို အတူကြည့်ခဲ့ကြတယ်။\nလှေက ကွေ့ပျောက်သွားတော့ တစ်ယောက်မျက်နှာ တစ်ယောက်ကြည့်ပြီး ရယ်မိကြတယ်။"
const OFFSETS: Array[Vector3] = [Vector3(0, 0, -2.3), Vector3(2.6, 0, 0.8), Vector3(-2.3, 0, 1.3)]
const RANGE: float = 1.35
var _player: CharacterBody3D
var _world_view: SubViewport
var _spawn: Vector3
var _spots: Array[Vector3] = []
var _audio: AudioStreamPlayer
var _action: Button
var _panel: PanelContainer
var _scroll: ScrollContainer
var _title: Label
var _body: Label
var _settings: VBoxContainer
var _volume: HSlider
var _reduce: CheckButton
var _close_button: Button
var _fade: Tween
var _open: int = -1
var _directed: bool = false

func install(player: CharacterBody3D, world_view: SubViewport) -> void:
	_player = player
	_world_view = world_view
	_spawn = player.global_position
	var args: PackedStringArray = OS.get_cmdline_user_args()
	_directed = "--directed-test" in args and "--verify" not in args and "--screenshot" not in args
	_audio = AudioStreamPlayer.new()
	add_child(_audio)
	_audio.stream = _bell_stream()
	_make_ui()
	_set_volume(_volume.value)

func _physics_process(_delta: float) -> void:
	if _player == null:
		return
	if _spots.is_empty():
		for offset: Vector3 in OFFSETS:
			var point: Vector3 = _spawn + offset
			var ray: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(point + Vector3.UP * 0.65, point + Vector3.DOWN * 2.0, _player.collision_mask, [_player.get_rid()])
			var hit: Dictionary = _player.get_world_3d().direct_space_state.intersect_ray(ray)
			var floor_point: Vector3 = hit.get("position", point - Vector3.UP * 0.5)
			_spots.append(floor_point + Vector3.UP * 0.45)
			_make_marker(floor_point, _spots.size())
		if _directed:
			_run_directed()
	var index: int = _near(_player.global_position)
	_action.visible = _open == -1 and index >= 0
	if index >= 0:
		_action.text = TITLES[index] + "  ·  ကြည့်ရန် (E)"

func _make_marker(floor_point: Vector3, number: int) -> void:
	var marker: Label3D = Label3D.new()
	marker.text = str(number)
	marker.font_size = 56
	marker.outline_size = 10
	marker.modulate = Color("ffe7a1")
	marker.pixel_size = 0.005
	marker.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_world_view.add_child(marker)
	marker.global_position = floor_point + Vector3.UP * 0.8

func _near(position: Vector3) -> int:
	var nearest: int = -1
	var limit: float = RANGE * RANGE
	for i: int in range(_spots.size()):
		var distance: float = position.distance_squared_to(_spots[i])
		if distance <= limit:
			nearest = i
			limit = distance
	return nearest

func _dispatch(position: Vector3) -> bool:
	var index: int = _near(position)
	if _open != -1 or index < 0:
		return false
	_show(index)
	return true

func _interact() -> void:
	_dispatch(_player.global_position)

func _input(event: InputEvent) -> void:
	if _player == null or not event is InputEventKey:
		return
	var key: InputEventKey = event as InputEventKey
	if not key.pressed or key.echo:
		return
	var handled: bool = true
	if key.physical_keycode == KEY_E or key.keycode == KEY_E:
		handled = _dispatch(_player.global_position)
	elif key.keycode == KEY_F1:
		_toggle_settings()
	elif key.keycode == KEY_ESCAPE and _open != -1:
		_close()
	else:
		handled = false
	if handled:
		get_viewport().set_input_as_handled()

func _button(parent: Control, caption: String, callback: Callable) -> Button:
	var button: Button = Button.new()
	button.text = caption
	button.focus_mode = Control.FOCUS_CLICK
	button.custom_minimum_size.y = 44
	button.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	parent.add_child(button)
	button.pressed.connect(callback)
	return button

func _line(parent: Control, caption: String) -> Label:
	var label: Label = Label.new()
	label.text = caption
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	parent.add_child(label)
	return label

func _make_ui() -> void:
	var layer: CanvasLayer = CanvasLayer.new()
	layer.layer = 30
	add_child(layer)
	var root_ui: Control = Control.new()
	root_ui.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(root_ui)
	root_ui.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var theme: Theme = Theme.new()
	theme.default_font = preload("res://assets/fonts/NotoSansMyanmar-Variable.ttf")
	theme.default_font_size = 18
	root_ui.theme = theme
	var settings_button: Button = _button(root_ui, "ချိန်ညှိရန်", _toggle_settings)
	settings_button.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	settings_button.offset_left = -145
	settings_button.offset_right = -12
	settings_button.offset_top = 12
	_action = _button(root_ui, "ကြည့်ရန် (E)", _interact)
	_action.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	_action.offset_top = -122
	_action.offset_bottom = -78
	_action.hide()
	_panel = PanelContainer.new()
	root_ui.add_child(_panel)
	_panel.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	var card: StyleBoxFlat = StyleBoxFlat.new()
	card.bg_color = Color("1d3136")
	card.set_corner_radius_all(14)
	for side: Side in [SIDE_LEFT, SIDE_TOP, SIDE_RIGHT, SIDE_BOTTOM]:
		card.set_content_margin(side, 16)
	_panel.add_theme_stylebox_override("panel", card)
	var column: VBoxContainer = VBoxContainer.new()
	_panel.add_child(column)
	_title = _line(column, "")
	_title.add_theme_font_size_override("font_size", 23)
	_scroll = ScrollContainer.new()
	_scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	column.add_child(_scroll)
	var content: VBoxContainer = VBoxContainer.new()
	content.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_scroll.add_child(content)
	_body = _line(content, "")
	_settings = VBoxContainer.new()
	content.add_child(_settings)
	_line(_settings, "ခေါင်းလောင်းသံ အတိုးအကျယ်")
	_volume = HSlider.new()
	_volume.max_value = 1.0
	_volume.step = 0.05
	_volume.value = 0.45
	_volume.custom_minimum_size.y = 36
	_settings.add_child(_volume)
	_volume.value_changed.connect(_set_volume)
	var preview: Button = _button(_settings, "ခေါင်းလောင်းသံ နားထောင်ရန်", _audio.play.bind(0.0))
	preview.alignment = HORIZONTAL_ALIGNMENT_LEFT
	_reduce = CheckButton.new()
	_reduce.text = "သင်ပုန်း ဖြည်းဖြည်းပေါ်လာမှု ပိတ်ရန်"
	_reduce.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	_settings.add_child(_reduce)
	_close_button = _button(column, "ပိတ်ရန်", _close)
	root_ui.resized.connect(_fit.bind(root_ui))
	_fit(root_ui)
	_panel.hide()

func _fit(root_ui: Control) -> void:
	var half: Vector2 = Vector2(minf(248.0, maxf(0.0, root_ui.size.x * 0.5 - 12.0)), minf(160.0, maxf(0.0, root_ui.size.y * 0.5 - 12.0)))
	_panel.offset_left = -half.x
	_panel.offset_right = half.x
	_panel.offset_top = -half.y
	_panel.offset_bottom = half.y
	var action_half: float = minf(165.0, half.x)
	_action.offset_left = -action_half
	_action.offset_right = action_half

func _toggle_settings() -> void:
	if _open == 3:
		_close()
	else:
		_show(3)

func _show(index: int) -> void:
	_close()
	_open = index
	_action.hide()
	_settings.visible = index == 3
	_body.visible = index != 3
	_title.text = "ချိန်ညှိရန်" if index == 3 else TITLES[index]
	_body.text = BOARD if index == 0 else (BOAT if index == 2 else "ကျောင်းခေါင်းလောင်းသံလေး နားထောင်ကြည့်ပါ။")
	_panel.show()
	_scroll.scroll_vertical = 0
	_close_button.grab_focus()
	if index == 0 and not _reduce.button_pressed:
		_panel.modulate.a = 0.65
		_fade = create_tween()
		_fade.tween_property(_panel, "modulate:a", 1.0, 0.22)
	if index == 1:
		_audio.play()

func _close() -> void:
	if _fade != null:
		_fade.kill()
		_fade = null
	_panel.modulate.a = 1.0
	_panel.hide()
	_open = -1

func _set_volume(value: float) -> void:
	_audio.volume_db = -80.0 if value <= 0.0 else linear_to_db(value)

func _bell_stream() -> AudioStreamWAV:
	var wav: AudioStreamWAV = AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = 22050
	var pcm: PackedByteArray = PackedByteArray()
	var note_samples: int = 5292
	pcm.resize(note_samples * 4)
	for i: int in range(note_samples * 2):
		var frequency: float = 523.25 if i < note_samples else 659.25
		var t: float = float(i % note_samples) / float(wav.mix_rate)
		var envelope: float = minf(t / 0.012, 1.0) * minf((0.24 - t) / 0.045, 1.0) * exp(-9.0 * t)
		var phase: float = TAU * frequency * t
		pcm.encode_s16(i * 2, roundi(7800.0 * envelope * (sin(phase) + 0.15 * sin(phase * 2.01))))
	wav.data = pcm
	return wav

func _run_directed() -> void:
	var unique: Dictionary = {}
	for spot: Vector3 in _spots:
		unique[spot] = true
	var rejected: bool = not _dispatch(_spawn)
	var opened: bool = _dispatch(_spots[0]) and _open == 0 and _body.text == BOARD and _fade != null
	_close()
	var closed: bool = _open == -1 and not _panel.visible
	_show(3)
	_volume.value = 0.2
	var volume_works: bool = is_equal_approx(_audio.volume_db, linear_to_db(0.2))
	_reduce.button_pressed = true
	_close()
	var reopened: bool = _dispatch(_spots[0]) and _open == 0 and _fade == null and is_equal_approx(_panel.modulate.a, 1.0)
	var passed: bool = _spots.size() == 3 and unique.size() == 3 and rejected and opened and closed and volume_works and reopened
	print("FIRST_RAIN_DIRECTED_TEST=PASS" if passed else "FIRST_RAIN_DIRECTED_TEST=FAIL")
	get_tree().quit(0 if passed else 1)
