extends Node

signal practice_closed

const TITLES: Array[String] = ["ကျောင်းသင်ပုန်း", "ကျောင်းခေါင်းလောင်း", "စက္ကူလှေ", "", "သူငယ်ချင်း လှေ"]
const BOARD: String = "မိုးတိတ်ရင် သင်ပုန်းညာဘက်မှာ ဆုံမယ်။ စက္ကူလှေ ယူလာခဲ့ဦး။ — လှေ"
const EARLY: String = "ဒီမှာ လှေလွှတ်လို့ရမယ်။ သင်ပုန်းက စာဖတ်ပြီး လှေနဲ့ အရင်စကားပြောဦး။"
const REPLIES: Array[String] = ["လှေ — အေး၊ ငါ့လှေကို ကူထုတ်ပေး။ နှစ်စင်း ယှဉ်လွှတ်ကြမယ်။", "လှေ — ကဲ၊ မင်းလှေ အရင်လွှတ်။ ငါ့လှေ ငါဆွဲထုတ်မယ်။"]
const ENDINGS: Array[String] = ["နှစ်စင်း ယှဉ်မျောသွားတယ်။ လှေက သူ့စက္ကူလှေကို ဆယ်လိုက်တယ်။", "မင်းလှေ ရေထွက်ပေါက်ကို အရင်ရောက်တယ်။ လှေက သူ့လှေကို ဆွဲထုတ်ပြီး ခေါက်ရာကို ဖိလိုက်တယ်။"]
const OFFSETS: Array[Vector3] = [Vector3(0, 0, -2.3), Vector3(2.6, 0, 0.8), Vector3(-2.3, 0, 1.3), Vector3(1.9, 0, -2.0)]
const RANGE: float = 1.35
const TREE_SPOT: int = 4
const TREE_SCENE: int = 7
const CARETAKER_SCENE: int = 8
const LANTERN_SCENE: int = 9
const LanternOpening = preload("res://scripts/lantern_opening.gd")
var _lantern: LanternOpening
var _lantern_button: Button
var _toy_chest_button: Button
var _finale_button: Button
var _lantern_requested: bool = false
var _preview_lantern: bool = false
const CARETAKER_POINT := Vector3(22.0, 0.0, -3.0)
const CARETAKER_TITLE: String = "စကားဆုံးအောင် စောင့်"
const CARETAKER_GOAL: String = "ကျောင်းစောင့်ဦးလေးရဲ့ သစ်သားခုံပုဆီ သွားပြီး စကားပြောပါ။"
const CARETAKER_ENDINGS: Array[String] = ["ဂျင်က သူ့စကားဆုံးအောင် ပြောပြီး အဘိုးရဲ့ဂျင်ကို ပြန်တောင်းတယ်။ ကလေးကြီးက ဂျင်ကို ခုံပေါ် ချပေးလိုက်တယ်။\nဂျင် — ဟော၊ ငါ့ဂျင်ကြိုးကို ကိုင်ကြည့်မလား။", "ညောင်ရိပ်ကို သူတို့သုံးဖို့ မင်းက ပြောလိုက်တော့ ကလေးကြီးက ဂျင်ကို ခုံပေါ် ချပေးလိုက်တယ်။\nဂျင် — ငါ့ဂျင်တော့ ပြန်ရပြီ။ ဒါပေမဲ့ ငါတို့ ထိုင်နေကျနေရာကို နင်ပါ ပေးလိုက်တာပဲ။"]
const TREE_TITLE: String = "ညောင်ရိပ်လုကြပြီ"
const TREE_GOAL: String = "ညောင်ရိပ် ဆိုင်းဘုတ်လေးတွေကို လိုက်သွားပါ။"
const TREE_ENDINGS: Array[String] = ["ဂျင် — ကျောင်းစောင့်ဆီ အတူသွားပေးမယ်ဆိုတော့ ငါ စိတ်နည်းနည်းအေးသွားပြီ။ ကျေးဇူးပါကွာ။", "ဂျင် — အဘိုးက ဒီဂျင်လေးကို သူကိုယ်တိုင် လုပ်ပေးခဲ့တာ။ ငါ ပြောတာ အေးအေးဆေးဆေး နားထောင်ပေးလို့ ကျေးဇူးပါကွာ။"]
const GyinPractice = preload("res://scripts/gyin_practice.gd")
var _gyin: GyinPractice
var _gyin_button: Button
var _gyin_player_mode: Node.ProcessMode
var _gyin_touch: TouchControls
var _gyin_touch_mode: Node.ProcessMode
var _gyin_touch_visible: bool
var _preview_gyin: bool = false
var _preview_banyan: bool = false
var _preview_caretaker: bool = false
var _tree: Node3D
var _tree_requested: bool = false
var _tree_placement_failed: bool = false
var _tree_choice: int = -1
enum TurnMarker { CARRIED, PLACED, HANDED_OVER, RETURNED }
var _turn_marker: TurnMarker = TurnMarker.CARRIED
var _turn_boat: MeshInstance3D
var _turn_preview_choice: int = -1
var _caretaker: Node3D
var _caretaker_choice: int = -1
var _player: CharacterBody3D
var _world_view: SubViewport
var _spawn: Vector3
var _spots: Array[Vector3] = []
var _audio: AudioStreamPlayer
var _rain: AudioStreamPlayer
var _rain_enabled: bool = true
var _rain_button: CheckButton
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

const Checkpoint = preload("res://scripts/first_rain_checkpoint.gd")
const CHECKPOINT_MENU: int = 5
const CHECKPOINT_CONFIRM: int = 6
var _checkpoint: Checkpoint
var _checkpoint_phase: int = Phase.NOTE
var _checkpoint_branch: int = -1
var _checkpoint_ready: bool = false
var _checkpoint_pending: bool = false
var _checkpoint_status: String = ""
var _checkpoint_notice: Label
var _checkpoint_player_mode: Node.ProcessMode
var _checkpoint_touch: TouchControls
var _checkpoint_touch_mode: Node.ProcessMode

const GawLi = preload("res://scripts/embedded_gaw_li.gd")
const BOARD_SIZE := Vector2(640, 360)
var _practice_button: Button
var _cover: ColorRect
var _board: TextureRect
var _back: Button
var _practice_view: SubViewport
var _practice: GawLi
var _parked_mode: Node.ProcessMode
var _touch: TouchControls
var _touch_mode: Node.ProcessMode
var _touch_visible: bool
var _panel_focus: Control
var _return_finger: int = -1

func install(player: CharacterBody3D, world_view: SubViewport) -> void:
	_player = player
	_world_view = world_view
	_spawn = player.global_position
	var args: PackedStringArray = OS.get_cmdline_user_args()
	_directed = "--directed-test" in args and "--verify" not in args and "--screenshot" not in args
	_audio = AudioStreamPlayer.new()
	add_child(_audio)
	_audio.stream = _bell_stream()
	_rain = AudioStreamPlayer.new()
	add_child(_rain)
	_rain.stream = _rain_stream()
	_rain.volume_db = -20.0
	_preview_gyin = "--preview-gyin" in args and not _directed and "--verify" not in args
	_preview_caretaker = (_preview_gyin or "--caretaker-preview" in args or "--preview-turn-marker" in args) and not _directed and "--verify" not in args
	_preview_banyan = _preview_caretaker or ("--banyan-preview" in args and not _directed and "--verify" not in args)
	_preview_lantern = "--preview-lantern" in args and not _directed and "--verify" not in args
	if _preview_lantern:
		_preview_gyin = false
		_preview_caretaker = false
		_preview_banyan = false
	var isolated_run: bool = _directed or _preview_banyan or _preview_lantern or "--verify" in args or "--screenshot" in args or "--test-scene-memory" in args
	_checkpoint = Checkpoint.new(isolated_run)
	var saved: Dictionary = _checkpoint.load_checkpoint()
	_checkpoint_status = _checkpoint.notice
	_make_ui()
	if not saved.is_empty():
		_checkpoint_phase = int(saved["phase"])
		_checkpoint_branch = int(saved["branch"])
		_phase = _checkpoint_phase as Phase
		_branch = _checkpoint_branch
		_volume.set_value_no_signal(float(saved["bell_volume"]))
		_rain_button.set_pressed_no_signal(bool(saved["rain"]))
		_reduce.set_pressed_no_signal(bool(saved["reduced_motion"]))
	else:
		_rain_button.set_pressed_no_signal(true)
	if _preview_lantern:
		_phase = Phase.DONE
		_branch = 0
		_turn_marker = TurnMarker.RETURNED
		_lantern_requested = true
	if _preview_banyan:
		_checkpoint_phase = Phase.DONE
		_checkpoint_branch = 0
		_phase = Phase.DONE
		_branch = 0
	_set_volume(_volume.value)
	_set_rain_enabled(_rain_button.button_pressed)
	_set_reduced_motion(_reduce.button_pressed)
	_checkpoint_ready = true
	if _checkpoint_phase != Phase.NOTE and not isolated_run:
		_checkpoint_pending = true
		_checkpoint_player_mode = _player.process_mode
		_player.process_mode = Node.PROCESS_MODE_DISABLED
		for node: Node in get_parent().get_children():
			if node is TouchControls:
				_checkpoint_touch = node as TouchControls
				_checkpoint_touch_mode = _checkpoint_touch.process_mode
				_checkpoint_touch.process_mode = Node.PROCESS_MODE_DISABLED
				_checkpoint_touch.hide()
				break
		_show(CHECKPOINT_MENU)
	else:
		_refresh_story()
	_bind_orbit_key(&"camera_left", KEY_J)
	_bind_orbit_key(&"camera_right", KEY_L)

func _bind_orbit_key(action: StringName, keycode: Key) -> void:
	for event: InputEvent in InputMap.action_get_events(action):
		if event is InputEventKey:
			InputMap.action_erase_event(action, event)
	var binding: InputEventKey = InputEventKey.new()
	binding.physical_keycode = keycode
	InputMap.action_add_event(action, binding)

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
			var slot: int = _spots.size() - 1
			if slot == 1:
				_make_marker(floor_point, 2)
			else:
				_make_story_prop(slot, floor_point)
		var preview_args: PackedStringArray = OS.get_cmdline_user_args()
		if _preview_caretaker and (_preview_gyin or "--preview-turn-marker" in preview_args):
			_turn_preview_choice = 1 if "--yield-banyan" in preview_args else 0
			_phase = Phase.DONE
			_branch = 0
		_place_checkpoint_boats()
		if _turn_preview_choice >= 0:
			_reveal_tree()
			if _tree != null:
				_show(TREE_SCENE)
				_story_action(_turn_preview_choice)
				assert(_body.text == TREE_ENDINGS[_turn_preview_choice])
		elif _preview_caretaker:
			_reveal_tree()
			if _tree != null:
				_player.global_position = _spots[TREE_SPOT] - Vector3.UP * 0.37
				_player.reset_physics_interpolation()
				_show(TREE_SCENE)
				_story_action(0)
		elif _preview_banyan:
			_player.global_position = _spots[2] - Vector3.UP * 0.39 + Vector3.RIGHT * 0.55
			_player.reset_physics_interpolation()
			_show(2)
		if _directed:
			_run_directed()
	if _phase != Phase.DONE:
		_clear_lantern()
		_tree_requested = false
		_tree_placement_failed = false
		_tree_choice = -1
		_turn_marker = TurnMarker.CARRIED
		_turn_boat = null
		_caretaker = null
		_caretaker_choice = -1
		if _tree != null:
			_tree.queue_free()
			_tree = null
			_spots.resize(TREE_SPOT)
	if _tree_requested:
		_tree_requested = false
		_reveal_tree()
	if _tree != null and _tree_choice >= 0 and _caretaker == null:
		var hit: Dictionary = _tree_floor_hit(_player.get_world_3d().direct_space_state, CARETAKER_POINT)
		if not hit.is_empty():
			_make_caretaker(hit["position"])
			if _turn_preview_choice >= 0:
				_show(CARETAKER_SCENE)
				_story_action(_turn_preview_choice)
				assert(_body.text == CARETAKER_ENDINGS[_turn_preview_choice])
				_turn_preview_choice = -1
				_player.global_position = _spots[TREE_SPOT] - Vector3.UP * 0.37
				_player.reset_physics_interpolation()
				if _preview_gyin:
					_player.global_position = _caretaker.global_position + Vector3(0.0, 0.05, 0.72)
					_player.reset_physics_interpolation()
					_show(CARETAKER_SCENE)
					_open_gyin.call_deferred()
				else:
					_show(TREE_SCENE)
	if _turn_marker == TurnMarker.HANDED_OVER and _open == -1:
		_turn_marker = TurnMarker.RETURNED
		_turn_boat.hide()
	if _lantern_requested:
		_lantern_requested = false
		if _phase == Phase.DONE and _turn_marker in [TurnMarker.HANDED_OVER, TurnMarker.RETURNED]:
			_activate_lantern()
	if _tree != null and not _checkpoint_pending:
		if _tree_choice == -1:
			_objective.text = TREE_GOAL
		elif _caretaker_choice == -1:
			_objective.text = CARETAKER_GOAL
		elif _turn_marker == TurnMarker.CARRIED:
			_objective.text = "ညောင်ပင်ဆီ ပြန်သွားပြီး အလှည့်မှတ်ဖို့ စက္ကူလှေ ချထားပါ။"
		elif _turn_marker == TurnMarker.PLACED:
			_objective.text = "စက္ကူလှေကို ရွှေ့ပြီး နောက်တစ်ယောက်ကို အလှည့်ပေးပါ။"
		else:
			_objective.text = "လှေက စက္ကူလှေလေးကို ပြန်သိမ်းထားတယ်။"
	if _lantern != null and _open == -1:
		_objective.text = _lantern.objective()
	var index: int = _near(_player.global_position)
	_action.visible = _open == -1 and index >= 0
	match index:
		LANTERN_SCENE:
			_action.text = "မီးပုံးည  ·  ကြည့်ရန် (E)"
		TREE_SCENE:
			_action.text = TREE_TITLE + "  ·  စကားပြော (E)" if _caretaker_choice == -1 else "ညောင်ရိပ်  ·  စက္ကူလှေ (E)"
		CARETAKER_SCENE:
			_action.text = "ကျောင်းစောင့်ဦးလေး  ·  စကားပြော (E)"
		0, 1, 2, 4:
			_action.text = TITLES[index] + ("  ·  စကားပြော (E)" if index == 4 else "  ·  ကြည့်ရန် (E)")

func _can_enter_lantern() -> bool:
	return _open == TREE_SCENE and _phase == Phase.DONE and _lantern == null and not _lantern_requested and _turn_marker in [TurnMarker.HANDED_OVER, TurnMarker.RETURNED]

func _request_lantern() -> void:
	if _can_enter_lantern():
		_lantern_requested = true
		_lantern_button.hide()

func _activate_lantern() -> void:
	_lantern = LanternOpening.new()
	_lantern.name = "LanternOpening"
	_world_view.add_child(_lantern)
	var world := _world_view.get_node_or_null("SchoolyardWorld") as Node3D
	var storybook := _world_view.get_node_or_null("StorybookEnvironment") as StorybookEnvironment
	_lantern.place(_player, world, storybook, _boat.mesh, _reduce.button_pressed)
	if _preview_lantern:
		_player.global_position = _lantern.preview_position()
		_player.velocity = Vector3.ZERO
		_player.reset_physics_interpolation()
		_show(LANTERN_SCENE)
	elif _open == TREE_SCENE:
		if _lantern.verbal_fallback:
			_show(LANTERN_SCENE)
		else:
			_close()

func _clear_lantern() -> void:
	_lantern_requested = false
	if _lantern == null:
		return
	_lantern.restore_phase()
	_lantern.hide()
	_lantern.queue_free()
	_lantern = null
	if _resume == LANTERN_SCENE:
		_resume = -1
	if _open == LANTERN_SCENE:
		_close()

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
	if _lantern != null and position.distance_squared_to(_lantern.interaction_point) <= RANGE * RANGE:
		return LANTERN_SCENE
	var nearest: int = -1
	var limit: float = RANGE * RANGE
	for i: int in range(mini(_spots.size(), TREE_SPOT)):
		var distance: float = position.distance_squared_to(_spots[i])
		if distance <= limit:
			nearest = i
			limit = distance
	if nearest == -1 and _phase == Phase.DONE and _tree != null and _spots.size() > TREE_SPOT:
		if position.distance_squared_to(_spots[TREE_SPOT]) <= limit:
			return TREE_SCENE
		if _tree_choice >= 0 and _caretaker != null and position.distance_squared_to(_caretaker.global_position + Vector3.UP * 0.45) <= limit:
			return CARETAKER_SCENE
	return 4 if nearest == 3 else nearest

func _dispatch(position: Vector3) -> bool:
	var index: int = _near(position)
	if _open != -1 or index < 0:
		return false
	_show(index)
	return true

func _interact() -> void:
	_dispatch(_player.global_position)

var _tree_finger: int = -1
var _tree_touch_button: Button

func _handle_tree_touch(event: InputEvent) -> bool:
	var buttons: Array[Button] = []
	if _open in [TREE_SCENE, CARETAKER_SCENE, LANTERN_SCENE] or (_open == 2 and _phase == Phase.DONE and _tree == null):
		buttons.assign(_choices)
		buttons.append(_close_button)
		if _lantern_button.visible:
			buttons.append(_lantern_button)
		if _toy_chest_button.visible:
			buttons.append(_toy_chest_button)
		if _finale_button.visible:
			buttons.append(_finale_button)
		if _gyin_button != null and _gyin_button.visible:
			buttons.append(_gyin_button)
	elif _open == -1 and _near(_player.global_position) in [TREE_SCENE, CARETAKER_SCENE, LANTERN_SCENE]:
		buttons.append(_action)
	if event is InputEventMouse and event.device == InputEvent.DEVICE_ID_EMULATION:
		return _tree_finger >= 0 or buttons.any(func(b: Button) -> bool:
			return b.is_visible_in_tree() and b.get_global_rect().has_point(event.position))
	if event.device == InputEvent.DEVICE_ID_EMULATION:
		return false
	if event is InputEventScreenDrag:
		return event.index == _tree_finger
	if not event is InputEventScreenTouch:
		return false
	if event.pressed and _tree_finger == -1:
		for button: Button in buttons:
			if button.is_visible_in_tree() and button.get_global_rect().has_point(event.position):
				_tree_finger = event.index
				_tree_touch_button = button
				return true
	elif not event.pressed and event.index == _tree_finger:
		var button: Button = _tree_touch_button
		_tree_finger = -1
		_tree_touch_button = null
		if not event.canceled and button != null and button in buttons and button.is_visible_in_tree() and button.get_global_rect().has_point(event.position):
			button.pressed.emit()
		return true
	return false


func _input(event: InputEvent) -> void:
	if _gyin != null and _gyin.visible:
		return
	if _cover != null and _cover.visible:
		_practice_input(event)
		return
	if _player != null and _handle_tree_touch(event):
		get_viewport().set_input_as_handled()
		return
	if _player == null or not event is InputEventKey:
		return
	var key: InputEventKey = event as InputEventKey
	if not key.pressed or key.echo:
		return
	var handled: bool = true
	if key.physical_keycode == KEY_E or key.keycode == KEY_E:
		handled = _dispatch(_player.global_position)
	elif key.physical_keycode == KEY_1 or key.keycode == KEY_1:
		handled = _story_action(0)
	elif key.physical_keycode == KEY_2 or key.keycode == KEY_2:
		handled = _story_action(1)
	elif key.physical_keycode == KEY_3 or key.keycode == KEY_3:
		handled = _continue_to_toy_chest()
	elif key.physical_keycode == KEY_4 or key.keycode == KEY_4:
		handled = _continue_to_finale()
	elif key.keycode == KEY_F1:
		_toggle_settings()
	elif (key.physical_keycode == KEY_C or key.keycode == KEY_C) and not _checkpoint_pending:
		_player.call(&"recenter_camera")
	elif (key.physical_keycode == KEY_H or key.keycode == KEY_H) and not _checkpoint_pending:
		_player.call(&"start_camera_glance")
	elif key.keycode == KEY_ESCAPE:
		if not _checkpoint_pending:
			_player.call(&"cancel_camera_glance")
		if _open != -1:
			_dismiss()
		else:
			handled = false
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
	var model_label: Label = Label.new()
	model_label.text = "ဇာတ်ကောင်မော်ဒယ်အဟောင်း · Old character model"
	model_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	model_label.add_theme_font_size_override("font_size", 13)
	model_label.add_theme_color_override("font_color", Color("e1e9e5"))
	model_label.add_theme_color_override("font_outline_color", Color("243437"))
	model_label.add_theme_constant_override("outline_size", 4)
	root_ui.add_child(model_label)
	model_label.position = Vector2(12, 12)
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
	_volume.step = 0.0
	_volume.value = 0.45
	_volume.custom_minimum_size.y = 36
	_settings.add_child(_volume)
	_volume.value_changed.connect(_set_volume)
	var preview: Button = _button(_settings, "ခေါင်းလောင်းသံ နားထောင်ရန်", _audio.play.bind(0.0))
	preview.alignment = HORIZONTAL_ALIGNMENT_LEFT
	_rain_button = CheckButton.new()
	_rain_button.text = "မိုးသံ"
	_settings.add_child(_rain_button)
	_rain_button.toggled.connect(_set_rain_enabled)
	_reduce = CheckButton.new()
	_reduce.text = "လှုပ်ရှားမှု လျှော့ရန်"
	_reduce.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	_settings.add_child(_reduce)
	_reduce.toggled.connect(_set_reduced_motion)
	_line(_settings, "ကင်မရာ ပြန်တည့်ရန် (C) · ခဏ လှည့်ကြည့်ရန် (H)\nကင်မရာ လှည့်ရန် (J/L, R/F)")
	_checkpoint_notice = _line(content, "")
	_practice_button = _button(content, "ဂေါ်လီ စမ်းပစ်မယ်", _open_practice)
	_choices.append(_button(column, "", _story_action.bind(0)))
	_choices.append(_button(column, "", _story_action.bind(1)))
	_gyin_button = _button(column, "2 · ဂျင် စမ်းလှည့်မယ်", _open_gyin)
	_gyin_button.hide()
	_lantern_button = _button(column, "1 · အခန်း ၃ မီးပုံးည ဆက်မယ်", _request_lantern)
	_lantern_button.hide()
	_toy_chest_button = _button(column, "3 · ကစားစရာသေတ္တာအကြောင်း ဆရာမကို မေးမယ်", _continue_to_toy_chest)
	_finale_button = _button(column, "4 · ပူဇော်ပွဲပြီးတဲ့အထိ ဆက်မယ်", _continue_to_finale)
	_close_button = _button(column, "ပိတ်ရန်", _dismiss)
	_objective = _line(root_ui, "")
	_objective.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	_objective.offset_top = -76
	_objective.offset_bottom = -24
	_objective.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_objective.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_objective.add_theme_font_size_override("font_size", 15)
	_objective.add_theme_color_override("font_outline_color", Color("243437"))
	_objective.add_theme_constant_override("outline_size", 6)
	_refresh_story()
	root_ui.resized.connect(_fit.bind(root_ui))
	_fit(root_ui)
	_panel.hide()
	_make_practice(root_ui)
	_install_gyin()

func _install_gyin() -> void:
	var layer := CanvasLayer.new()
	layer.layer = 45
	add_child(layer)
	_gyin = GyinPractice.new()
	layer.add_child(_gyin)
	_gyin.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_gyin.closed.connect(_close_gyin)

func _open_gyin() -> void:
	if _gyin == null or _gyin.visible or _open != CARETAKER_SCENE or _caretaker_choice < 0:
		return
	_gyin_player_mode = _player.process_mode
	_player.process_mode = Node.PROCESS_MODE_DISABLED
	for child: Node in get_parent().get_children():
		if child is TouchControls:
			_gyin_touch = child as TouchControls
			_gyin_touch_mode = _gyin_touch.process_mode
			_gyin_touch_visible = _gyin_touch.visible
			_gyin_touch.process_mode = Node.PROCESS_MODE_DISABLED
			_gyin_touch.hide()
			break
	_gyin.begin(_reduce.button_pressed)

func _close_gyin() -> void:
	_player.process_mode = _gyin_player_mode
	if is_instance_valid(_gyin_touch):
		_gyin_touch.visible = _gyin_touch_visible
		_gyin_touch.process_mode = _gyin_touch_mode
		_gyin_touch = null
	_close_button.grab_focus()



func _make_practice(root_ui: Control) -> void:
	_cover = ColorRect.new()
	_cover.color = Color("182725")
	root_ui.add_child(_cover)
	_cover.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_board = TextureRect.new()
	_board.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_board.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_cover.add_child(_board)
	_practice_view = SubViewport.new()
	_practice_view.size = Vector2i(BOARD_SIZE)
	_practice_view.disable_3d = true
	_practice_view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	_cover.add_child(_practice_view)
	_practice = GawLi.new()
	_practice_view.add_child(_practice)
	_board.texture = _practice_view.get_texture()
	_back = _button(_cover, "ဇာတ်လမ်းဆီ ပြန်မယ် (Esc)", _close_practice)
	_cover.resized.connect(_fit_practice)
	_cover.hide()
	_cover.process_mode = Node.PROCESS_MODE_DISABLED

func _fit_practice() -> void:
	var width: float = maxf(1.0, _cover.size.x - 16.0)
	var height: float = maxf(1.0, _cover.size.y - 68.0)
	_board.size = BOARD_SIZE * minf(width / BOARD_SIZE.x, height / BOARD_SIZE.y)
	_board.position = Vector2(8, 8) + (Vector2(width, height) - _board.size) * 0.5
	_back.size = Vector2(minf(width, 300.0), 44.0)
	_back.position = Vector2((_cover.size.x - _back.size.x) * 0.5, _cover.size.y - 52.0)

func _open_practice() -> void:
	if _cover.visible or _open != 4 or _phase != Phase.FRIEND:
		return
	_panel_focus = get_viewport().gui_get_focus_owner()
	if is_instance_valid(_panel_focus):
		_panel_focus.release_focus()
	_parked_mode = _player.process_mode
	_player.process_mode = Node.PROCESS_MODE_DISABLED
	for child: Node in get_parent().get_children():
		if child is TouchControls:
			_touch = child as TouchControls
			break
	if is_instance_valid(_touch):
		_touch_mode = _touch.process_mode
		_touch_visible = _touch.visible
		var pad := _touch.pad
		if pad.stick_finger != -1:
			pad._apply_stick(Vector2.ZERO)
		if pad.jump_finger != -1:
			Input.action_release(&"jump")
		if pad.sprint_on:
			pad._set_sprint(false)
		pad.stick_finger = -1
		pad.jump_finger = -1
		pad.stick_knob = Vector2.ZERO
		pad.queue_redraw()
		_touch.process_mode = Node.PROCESS_MODE_DISABLED
		_touch.hide()
	_return_finger = -1
	_practice._restart()
	_cover.process_mode = Node.PROCESS_MODE_INHERIT
	_practice_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	_cover.show()
	_fit_practice()

func _close_practice() -> void:
	if not _cover.visible:
		return
	_cover.hide()
	_cover.process_mode = Node.PROCESS_MODE_DISABLED
	_practice_view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	_practice._restart()
	_player.process_mode = _parked_mode
	if is_instance_valid(_touch):
		_touch.visible = _touch_visible
		_touch.process_mode = _touch_mode
	_touch = null
	if is_instance_valid(_panel_focus) and _panel_focus.is_visible_in_tree():
		_panel_focus.grab_focus()
	_panel_focus = null
	practice_closed.emit()

func _practice_input(event: InputEvent) -> void:
	if event is InputEventKey:
		get_viewport().set_input_as_handled()
		if event.keycode == KEY_ESCAPE or event.physical_keycode == KEY_ESCAPE:
			if event.pressed and not event.echo:
				_close_practice()
		else:
			_practice_view.push_input(event, true)
		return
	if not (event is InputEventMouse or event is InputEventScreenTouch or event is InputEventScreenDrag):
		return
	if event.device == InputEvent.DEVICE_ID_EMULATION:
		get_viewport().set_input_as_handled()
		return
	if event is InputEventScreenTouch:
		var over_back: bool = _back.get_global_rect().has_point(event.position)
		if event.pressed and over_back and _return_finger == -1:
			_return_finger = event.index
		if event.index == _return_finger:
			get_viewport().set_input_as_handled()
			if not event.pressed:
				_return_finger = -1
				if over_back and not event.canceled:
					_close_practice.call_deferred()
			return
	var local_event: InputEvent = _board.make_input_local(event)
	var point: Vector2 = local_event.get("position")
	if Rect2(Vector2.ZERO, _board.size).has_point(point) or _practice.pointer != GawLi.NONE:
		get_viewport().set_input_as_handled()
		var to_board := Transform2D(0.0, BOARD_SIZE / _board.size, 0.0, Vector2.ZERO)
		_practice_view.push_input(local_event.xformed_by(to_board), true)
	elif not event is InputEventMouse:
		get_viewport().set_input_as_handled()

func _fit(root_ui: Control) -> void:
	var half: Vector2 = Vector2(minf(248.0, maxf(0.0, root_ui.size.x * 0.5 - 12.0)), minf(160.0, maxf(0.0, root_ui.size.y * 0.5 - 12.0)))
	_panel.offset_left = -half.x
	_panel.offset_right = half.x
	_panel.offset_top = -half.y
	_panel.offset_bottom = half.y
	var action_half: float = minf(165.0, half.x)
	_action.offset_left = -action_half
	_action.offset_right = action_half
	_objective.offset_left = -half.x
	_objective.offset_right = half.x

func _toggle_settings() -> void:
	if _open == 3:
		_dismiss()
	else:
		_resume = _open if _open in [0, 2, 4, CHECKPOINT_MENU, CHECKPOINT_CONFIRM, TREE_SCENE, CARETAKER_SCENE, LANTERN_SCENE] else -1
		_show(3)

func _dismiss() -> void:
	if _open == CHECKPOINT_MENU:
		return
	if _open == CHECKPOINT_CONFIRM:
		_show(CHECKPOINT_MENU)
		return
	var previous: int = _resume if _open == 3 else -1
	_resume = -1
	if previous >= 0:
		_show(previous)
	else:
		_close()

func _show(index: int) -> void:
	_close()
	_open = index
	_action.hide()
	_settings.visible = index == 3
	_body.visible = index != 3
	match index:
		3:
			_title.text = "ချိန်ညှိရန်"
		CHECKPOINT_MENU, CHECKPOINT_CONFIRM:
			_title.text = "ပထမမိုး"
		TREE_SCENE:
			_title.text = TREE_TITLE
		CARETAKER_SCENE:
			_title.text = CARETAKER_TITLE
		LANTERN_SCENE:
			_title.text = _lantern.panel_title()
		_:
			_title.text = TITLES[index]
	if index == 0 and _phase == Phase.NOTE:
		_phase = Phase.FRIEND
	_refresh_story()
	_panel.show()
	_scroll.scroll_vertical = 0
	if index == CHECKPOINT_MENU:
		_choices[0].grab_focus()
	else:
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
	_refresh_checkpoint_notice()

func _refresh_checkpoint_notice() -> void:
	_objective.text = GOALS[_phase]
	if not _checkpoint_status.is_empty():
		_objective.text += "\n" + _checkpoint_status
	_objective.visible = _open == -1 and not _checkpoint_pending
	_checkpoint_notice.text = _checkpoint_status
	_checkpoint_notice.visible = not _checkpoint_status.is_empty() and _open in [3, CHECKPOINT_MENU, CHECKPOINT_CONFIRM]

func _write_checkpoint(phase: int, branch: int) -> bool:
	var written: bool = _checkpoint.save_checkpoint(phase, branch, _rain_enabled, _volume.value, _reduce.button_pressed)
	_checkpoint_status = _checkpoint.notice
	_refresh_checkpoint_notice()
	return written

func _save_settings() -> void:
	if _checkpoint_ready:
		_write_checkpoint(_checkpoint_phase, _checkpoint_branch)

func _restart_checkpoint() -> bool:
	if not _write_checkpoint(Phase.NOTE, -1):
		return false
	_checkpoint_phase = Phase.NOTE
	_checkpoint_branch = -1
	_phase = Phase.NOTE
	_branch = -1
	_clear_lantern()
	_place_checkpoint_boats()
	return true

func _finish_checkpoint_menu() -> void:
	_checkpoint_pending = false
	_player.process_mode = _checkpoint_player_mode
	if is_instance_valid(_checkpoint_touch):
		_checkpoint_touch.process_mode = _checkpoint_touch_mode
		_checkpoint_touch.show()
	_checkpoint_touch = null
	_close()

func _place_checkpoint_boats() -> void:
	if _boat == null or _friend_boat == null:
		return
	if _drift != null:
		_drift.kill()
		_drift = null
	_boat.global_position = _boat_start + (Vector3.RIGHT * 0.85 if _phase == Phase.DONE else Vector3.ZERO)
	_friend_boat.global_position = _friend_boat_start + (Vector3.RIGHT * 0.70 if _phase == Phase.DONE and _branch == 0 else Vector3.ZERO)

func _set_volume(value: float) -> void:
	_audio.volume_db = -80.0 if value <= 0.0 else linear_to_db(value)
	_save_settings()

func _set_reduced_motion(enabled: bool) -> void:
	_player.call(&"set_reduced_camera_motion", enabled)
	if enabled and _fade != null:
		_fade.kill()
		_fade = null
		_panel.modulate.a = 1.0
	_save_settings()

func _set_rain_enabled(enabled: bool) -> void:
	_rain_enabled = enabled
	_rain_button.set_pressed_no_signal(enabled)
	if enabled:
		if not _rain.playing:
			_rain.play()
	else:
		_rain.stop()
	_save_settings()

func _rain_stream() -> AudioStreamWAV:
	var wav: AudioStreamWAV = AudioStreamWAV.new()
	wav.format = AudioStreamWAV.FORMAT_16_BITS
	wav.mix_rate = 22050
	var sample_count: int = wav.mix_rate * 4
	var noise: PackedFloat32Array = PackedFloat32Array()
	noise.resize(sample_count)
	var rng: RandomNumberGenerator = RandomNumberGenerator.new()
	rng.seed = 41823
	for i: int in range(sample_count):
		noise[i] = rng.randf_range(-1.0, 1.0)
	var pcm: PackedByteArray = PackedByteArray()
	pcm.resize(sample_count * 2)
	# Wrap the filter taps so the loop boundary behaves like any other sample.
	for i: int in range(sample_count):
		var textured: float = 0.38 * noise[i] + 0.28 * noise[posmod(i - 1, sample_count)] + 0.18 * noise[posmod(i - 2, sample_count)] + 0.16 * noise[posmod(i - 5, sample_count)]
		var swell: float = 0.85 + 0.15 * cos(TAU * float(i) / float(sample_count))
		pcm.encode_s16(i * 2, roundi(5600.0 * textured * swell))
	wav.data = pcm
	wav.loop_mode = AudioStreamWAV.LOOP_FORWARD
	wav.loop_end = sample_count
	return wav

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
	_directed_key(KEY_F1)
	_volume.value = 0.2
	var volume_works: bool = is_equal_approx(_audio.volume_db, linear_to_db(0.2))
	_rain_button.button_pressed = false
	var muted: bool = not _rain_enabled and not _rain.playing and not _rain_button.button_pressed and _open == 3 and is_equal_approx(_audio.volume_db, linear_to_db(0.2))
	_close()
	var pivot: Node3D = _player.get("cam_pivot") as Node3D
	var facing: float = 0.65
	_player.set("_facing", facing)
	var target_yaw: float = wrapf(facing + PI, -PI, PI)
	_player.call(&"_update_camera_angles", 0.25, Vector2(1.0, -1.0))
	var orbited: Vector3 = pivot.rotation
	_player.call(&"_update_camera_angles", 0.25, Vector2.ZERO)
	var exploration_steady: bool = pivot.rotation.is_equal_approx(orbited)
	_directed_key(KEY_C)
	_player.call(&"_update_camera_angles", 0.05, Vector2.ZERO)
	var yaw_before: float = absf(angle_difference(orbited.y, target_yaw))
	var yaw_during: float = absf(angle_difference(pivot.rotation.y, target_yaw))
	var eased: bool = yaw_during > 0.01 and yaw_during < yaw_before and not is_equal_approx(pivot.rotation.x, orbited.x)
	for i: int in range(90):
		_player.call(&"_update_camera_angles", 1.0 / 60.0, Vector2.ZERO)
	var centered: bool = absf(angle_difference(pivot.rotation.y, target_yaw)) < 0.002 and is_equal_approx(pivot.rotation.x, -0.3)
	var rest: Vector3 = pivot.rotation
	_directed_key(KEY_H)
	_player.call(&"_update_camera_angles", 0.35, Vector2.ZERO)
	var glanced: bool = not pivot.rotation.is_equal_approx(rest)
	_directed_key(KEY_ESCAPE)
	var skipped: bool = pivot.rotation.is_equal_approx(rest)
	_directed_key(KEY_H)
	_player.call(&"_update_camera_angles", 0.35, Vector2.ZERO)
	var glanced_again: bool = not pivot.rotation.is_equal_approx(rest)
	_directed_key(KEY_C)
	var c_skipped: bool = pivot.rotation.is_equal_approx(rest)
	_reduce.button_pressed = true
	_directed_key(KEY_H)
	_player.call(&"_update_camera_angles", 0.35, Vector2.ZERO)
	var bypassed: bool = pivot.rotation.is_equal_approx(rest)
	_player.call(&"_update_camera_angles", 0.25, Vector2(-1.0, 1.0))
	var changed: bool = not pivot.rotation.is_equal_approx(rest)
	_directed_key(KEY_C)
	var instant: bool = changed and pivot.rotation.is_equal_approx(rest)
	var reopened: bool = _dispatch(_spots[0]) and _open == 0 and _fade == null and is_equal_approx(_panel.modulate.a, 1.0)
	var passed: bool = (
		_spots.size() == 4 and unique.size() == 4 and rejected and opened and closed and volume_works and reopened
		and muted and exploration_steady and eased and centered and glanced and skipped and glanced_again and c_skipped and bypassed and instant
	)
	if not passed:
		print("FIRST_RAIN_CHAPTER_SETUP=FAIL")
	var story_passed: bool = await _test_story()
	var banyan_passed: bool = await _test_banyan()
	print("BANYAN_OPENING=PASS" if banyan_passed else "BANYAN_OPENING=FAIL")
	passed = passed and story_passed and banyan_passed
	print("FIRST_RAIN_DIRECTED_TEST=PASS" if passed else "FIRST_RAIN_DIRECTED_TEST=FAIL")
	get_tree().quit(0 if passed else 1)

func _test_banyan() -> bool:
	var outcomes: Array[String] = []
	for choice: int in range(2):
		_close()
		_phase = Phase.NOTE
		await get_tree().physics_frame
		await get_tree().physics_frame
		var gated: bool = _tree == null and _spots.size() == TREE_SPOT
		_phase = Phase.DONE
		_branch = choice
		_write_checkpoint(_phase, _branch)
		var baseline: Dictionary = _checkpoint.load_checkpoint()
		_show(2)
		var transition_button: bool = _choices[1].visible and not _choices[0].visible
		var from: Vector3 = _player.global_position
		var from_yaw: Vector3 = (_player.get("cam_pivot") as Node3D).rotation
		_directed_key(KEY_1)
		var no_skip: bool = not _tree_requested and _open == 2
		if choice == 0:
			_directed_key(KEY_2)
		else:
			await _banyan_tap(_choices[1])
		await get_tree().physics_frame
		await get_tree().physics_frame
		var revealed: bool = _tree != null and _spots.size() == TREE_SPOT + 1 and _open == -1
		if not (gated and transition_button and no_skip and revealed):
			print("BANYAN_TRANSITION_", choice, "=FAIL gated=", gated, " button=", transition_button, " no_skip=", no_skip, " revealed=", revealed)
			return false
		if from.distance_to(_player.global_position) > 0.04 or not from_yaw.is_equal_approx((_player.get("cam_pivot") as Node3D).rotation):
			print("BANYAN_CAMERA_OR_POSITION=FAIL")
			return false
		var spot: Vector3 = _spots[TREE_SPOT]
		_player.global_position = spot - Vector3.UP * 0.425
		await get_tree().physics_frame
		await get_tree().physics_frame
		if choice == 0:
			_directed_key(KEY_E)
		else:
			await _banyan_tap(_action)
		if _open != TREE_SCENE or not _choices[0].visible or not _choices[1].visible:
			print("BANYAN_INTERACTION_", choice, "=FAIL")
			return false
		if choice == 0:
			_directed_key(KEY_1)
		else:
			await _banyan_tap(_choices[1])
		outcomes.append(_body.text)
		_directed_key(KEY_ESCAPE)
		_show(2)
		var no_reset: bool = not _choices[1].visible
		_close()
		_directed_key(KEY_E)
		if not (no_reset and _open == TREE_SCENE and _tree_choice == choice and _body.text == TREE_ENDINGS[choice] and baseline == _checkpoint.load_checkpoint()):
			print("BANYAN_OUTCOME_", choice, "=FAIL")
			return false
		print("BANYAN_OUTCOME_", choice, "=PASS")
	_player.global_position = _spawn
	return outcomes[0] != outcomes[1]

func _banyan_tap(button: Button) -> void:
	await get_tree().process_frame
	var point: Vector2 = button.get_global_transform_with_canvas() * (button.size * 0.5)
	var evt := InputEventScreenTouch.new()
	evt.index = 0
	evt.position = point
	evt.pressed = true
	get_viewport().push_input(evt, true)
	pass
	await get_tree().process_frame
	var end := InputEventScreenTouch.new()
	end.index = 0
	end.position = point
	end.pressed = false
	get_viewport().push_input(end, true)
	pass
	await get_tree().process_frame


func _directed_key(keycode: Key) -> void:
	var event: InputEventKey = InputEventKey.new()
	event.keycode = keycode
	event.pressed = true
	_input(event)

enum Phase { NOTE, FRIEND, BOAT, DONE }
const GOALS: Array[String] = ["သင်ပုန်းက စာဖတ်ပါ", "သင်ပုန်းညာဘက်က လှေနဲ့ စကားပြောပါ", "ရေအိုင်မှာ စက္ကူလှေ လွှတ်ပါ", "ပထမမိုး အခန်း ပြီးပါပြီ။"]
var _phase: Phase = Phase.NOTE
var _branch: int = -1
var _resume: int = -1
var _choices: Array[Button] = []
var _objective: Label
var _boat: MeshInstance3D
var _boat_start: Vector3
var _friend_boat: MeshInstance3D
var _friend_boat_start: Vector3
var _drift: Tween

func _refresh_story() -> void:
	_refresh_checkpoint_notice()
	_practice_button.visible = _open == 4 and _phase == Phase.FRIEND
	_gyin_button.visible = _open == CARETAKER_SCENE and _caretaker_choice >= 0
	_lantern_button.visible = _can_enter_lantern()
	_toy_chest_button.visible = _open == LANTERN_SCENE and _lantern.repaired and not _lantern.chest_started
	_finale_button.visible = _open == LANTERN_SCENE and _lantern.chest_choice >= 0 and not _lantern.finale_started
	_close_button.visible = _open != CHECKPOINT_MENU
	_close_button.text = "မဖျက်တော့ပါ" if _open == CHECKPOINT_CONFIRM else "ပိတ်ရန်"
	_close_button.focus_mode = Control.FOCUS_ALL if _checkpoint_pending else Control.FOCUS_CLICK
	for button: Button in _choices:
		button.hide()
		button.focus_mode = Control.FOCUS_ALL if _checkpoint_pending else Control.FOCUS_CLICK
	match _open:
		CHECKPOINT_MENU:
			_body.text = GOALS[_phase]
			_choices[0].text = "ဆက်ကစားမယ်"
			_choices[1].text = "အစက ပြန်စမယ်"
			_choices[0].show()
			_choices[1].show()
		CHECKPOINT_CONFIRM:
			_body.text = "ဒီအခန်းကို အစက ပြန်စရင် သိမ်းထားတဲ့ တိုးတက်မှု ပျောက်သွားမယ်။"
			_choices[0].text = "အစက ပြန်စမယ်"
			_choices[0].show()
		0:
			_body.text = BOARD
		1:
			_body.text = "ကျောင်းခေါင်းလောင်းသံလေး နားထောင်ကြည့်ပါ။"
		2:
			_body.text = EARLY if _phase < Phase.BOAT else REPLIES[_branch]
			if _phase == Phase.BOAT:
				_choices[0].text = "1 · စက္ကူလှေ လွှတ်မယ်"
				_choices[0].show()
			elif _phase == Phase.DONE:
				_body.text = ENDINGS[_branch] + "\nလှေ — ဒီလှေဦးခေါက်လေး သိမ်းထားမယ်။ သင်္ကြန်ကျမှ ပြန်ထုတ်ကြည့်မယ်။"
				if _tree == null:
					if _tree_placement_failed:
						_body.text += "\nညောင်ပင်နားကို သွားလို့ရမယ့် နေရာ မတွေ့သေးဘူး။ ထပ်စမ်းကြည့်ပါ။"
					_choices[1].text = "2 · ညောင်ရိပ်ဘက် ဆက်မယ်"
					_choices[1].show()
		TREE_SCENE:
			if _tree_choice == -1:
				_body.text = "ညောင်ရိပ်အောက်မှာ ကလေးကြီးတစ်ယောက်က ဂျင့်အဘိုး လုပ်ပေးထားတဲ့ သစ်သားဂျင်ကို ယူသွားတယ်။ လှေက မြေခွက်နီလေးတွေနားမှာ ကျန်ခဲ့တယ်။\nဂျင် — အဲဒါ ငါ့အဘိုး လုပ်ပေးထားတာကွ။ ငါ့ကို ကူညီပါဦး။"
				_choices[0].text = "1 · ကျောင်းစောင့်ဆီ အတူသွားမယ်"
				_choices[1].text = "2 · ခဏနေပြီး ဂျင် ပြောတာ အရင်နားထောင်မယ်"
				_choices[0].show()
				_choices[1].show()
			elif _caretaker_choice == -1:
				_body.text = TREE_ENDINGS[_tree_choice]
			else:
				match _turn_marker:
					TurnMarker.CARRIED:
						_body.text = "လှေ — ဘယ်သူ့အလှည့်လဲ သိရအောင် စက္ကူလှေလေးကို ညောင်မြစ်ပေါ် တင်ထားရအောင်။"
						_choices[0].text = "1 · စက္ကူလှေ ချထားမယ်"
						_choices[0].show()
					TurnMarker.PLACED:
						_body.text = "စက္ကူလှေလေးက ညောင်မြစ်ပေါ်မှာ ရှိနေတယ်။ လှေကို တစ်ဖက် ရွှေ့ပေးလိုက်ရင် နောက်တစ်ယောက် အလှည့်ရမယ်။"
						_choices[1].text = "2 · လှေရွှေ့ပြီး အလှည့်ပေးမယ်"
						_choices[1].show()
					TurnMarker.HANDED_OVER, TurnMarker.RETURNED:
						_body.text = "သူတို့ အေးအေးဆေးဆေး တစ်လှည့်စီ ကစားကြတယ်။ နောက်တော့ စက္ကူလှေကို နှစ်ယောက်လုံး တစ်ပြိုင်နက် လှမ်းယူမိကြတယ်။ ဆရာမက ကစားစရာတွေ ထည့်ဖို့ သေတ္တာတစ်လုံး ထားခဲ့တယ်။ လှေက သူ့စက္ကူလှေလေးကို တိတ်တိတ် ပြန်သိမ်းလိုက်တယ်။\nနောက်တော့ ကျောင်းဆင်းခေါင်းလောင်းသံနဲ့အတူ မီးပုံးထွန်းမယ့်ည ရောက်လာဦးမယ်။"
		CARETAKER_SCENE:
			if _caretaker_choice == -1:
				_body.text = "ဂျင်က မင်းနဲ့အတူ ခုံနားကို ရောက်လာတယ်။ ဦးလေးက သူ့ဂျင်လေးကို ခုံပေါ် တင်လိုက်တယ်။\nဦးလေး — ဘာပြောချင်လို့လဲကွယ်။\nဂျင် — ဒီတစ်ခါ ငါ ပြောလို့ဆုံးအောင် နားထောင်ပေးပါ။"
				_choices[0].text = "1 · ဂျင် ကိုယ်တိုင် ပြန်တောင်းတာကို စောင့်မယ်"
				_choices[1].text = "2 · ဂျင် ပြန်ပေးရင် ညောင်ရိပ်ကို သူတို့သုံးဖို့ ပြောမယ်"
				_choices[0].show()
				_choices[1].show()
			else:
				_body.text = CARETAKER_ENDINGS[_caretaker_choice]
		LANTERN_SCENE:
			if _lantern.finale_started:
				_body.text = _lantern.finale_text()
				if not _lantern.top_returned:
					_choices[0].text = "1 · ဂျင့်လက်ထဲ ပြန်ထည့်ပေးမယ်"
					_choices[0].show()
				_choices[1].text = "2 · မီးပုံးလေးတွေ ခဏကြည့်မယ်"
				_choices[1].show()
				return
			if _lantern.chest_started:
				_body.text = _lantern.chest_text()
				if _lantern.chest_choice == -1:
					for i: int in range(_choices.size()):
						_choices[i].text = LanternOpening.CHEST_OPTIONS[i]
						_choices[i].show()
				return
			_body.text = _lantern.story_text()
			if not _lantern.repaired:
				_choices[0].text = "1 · နှစ်ယောက်လုံးကို ရပ်ဖို့ အချက်ပြမယ်"
				_choices[0].show()
			else:
				_choices[0].text = "1 · ပြင်ပြီးသား စာအုပ်ကို ကြည့်မယ်"
				_choices[0].show()
				if not _lantern.lantern_inspected:
					_choices[1].text = "2 · မီးပုံးလေးကို ကြည့်မယ်"
					_choices[1].show()
		4:
			if _phase == Phase.NOTE:
				_body.text = "လှေ — သင်ပုန်းမှာ စာရေးထားတယ်။ ဖတ်ခဲ့ဦး။"
			elif _phase == Phase.FRIEND:
				_body.text = "လှေ — ကိုယ့်နေရာလို ခပ်တည်တည်နေပေါ့။ ဟော၊ ငါ့လှေ ညပ်နေပြီ။ နောက်တစ်ယောက်စာ နေရာပေးဦး။\nမင်း — ငါ့လှေ အခုမှ ရှေ့ရောက်တာ။"
				_choices[0].text = "1 · အတူ ကူထုတ်မယ်"
				_choices[1].text = "2 · ရေထွက်ပေါက်ထိ ပြိုင်မယ်"
				_choices[0].show()
				_choices[1].show()
			else:
				_body.text = REPLIES[_branch] if _phase == Phase.BOAT else "လှေ — နောက်မိုးရွာရင် ထပ်လွှတ်ကြမယ်။"

func _continue_to_toy_chest() -> bool:
	if _open != LANTERN_SCENE or not _lantern.begin_chest():
		return false
	_show(LANTERN_SCENE)
	return true

func _continue_to_finale() -> bool:
	if _open != LANTERN_SCENE or not _lantern.begin_finale(_make_wooden_top):
		return false
	_show(LANTERN_SCENE)
	return true

func _story_action(choice: int) -> bool:
	if choice == 0 and _can_enter_lantern():
		_request_lantern()
		return true
	if _open == LANTERN_SCENE:
		if _lantern.finale_started and choice == 1:
			_close()
			return true
		var chosen: bool
		if _lantern.finale_started:
			chosen = choice == 0 and _lantern.return_top()
		elif _lantern.chest_started:
			chosen = _lantern.choose_chest(choice)
		else:
			chosen = _lantern.choose(choice)
		if not chosen:
			return false
		_refresh_story()
		_scroll.scroll_vertical = 0
		_close_button.grab_focus()
		return true
	if _open == CARETAKER_SCENE and _caretaker_choice >= 0 and choice == 1:
		_open_gyin()
		return true
	if _open == CHECKPOINT_MENU:
		if choice == 0:
			_finish_checkpoint_menu()
		elif choice == 1 and _checkpoint_phase != Phase.NOTE:
			_show(CHECKPOINT_CONFIRM)
		elif choice == 1 and _restart_checkpoint():
			_finish_checkpoint_menu()
		return true
	if _open == CHECKPOINT_CONFIRM and choice == 0:
		if _restart_checkpoint():
			_finish_checkpoint_menu()
		return true
	if _open == 2 and _phase == Phase.DONE and _tree == null and choice == 1:
		_tree_requested = true
		return true
	if _open == TREE_SCENE and _tree_choice == -1 and choice in [0, 1]:
		_tree_choice = choice
		_refresh_story()
		_scroll.scroll_vertical = 0
		_close_button.grab_focus()
		return true
	if _open == TREE_SCENE and _caretaker_choice >= 0:
		if _turn_marker == TurnMarker.CARRIED and choice == 0:
			_place_turn_marker()
			_turn_marker = TurnMarker.PLACED
		elif _turn_marker == TurnMarker.PLACED and choice == 1:
			_turn_boat.position.x += 0.46
			_turn_marker = TurnMarker.HANDED_OVER
		else:
			return false
		_refresh_story()
		_scroll.scroll_vertical = 0
		_close_button.grab_focus()
		return true
	if _open == CARETAKER_SCENE and _caretaker != null and _caretaker_choice == -1 and choice in [0, 1]:
		_caretaker_choice = choice
		(_caretaker.get_node("ReturnedWoodenTop") as Node3D).show()
		_refresh_story()
		_scroll.scroll_vertical = 0
		_close_button.grab_focus()
		return true
	if _open == 4 and _phase == Phase.FRIEND and choice in [0, 1]:
		_branch = choice
		_phase = Phase.BOAT
	elif _open == 2 and _phase == Phase.BOAT and choice == 0:
		_phase = Phase.DONE
		var reduced: bool = _reduce.button_pressed
		var target: Vector3 = _boat_start + Vector3.RIGHT * 0.85
		var friend_target: Vector3 = _friend_boat_start + Vector3.RIGHT * 0.70
		if reduced:
			_place_checkpoint_boats()
		else:
			_drift = create_tween().set_parallel()
			_drift.tween_property(_boat, "global_position", target, 1.25)
			if _branch == 0:
				_drift.tween_property(_friend_boat, "global_position", friend_target, 1.25)
	else:
		return false
	_checkpoint_phase = _phase
	_checkpoint_branch = _branch
	_write_checkpoint(_checkpoint_phase, _checkpoint_branch)
	_refresh_story()
	_scroll.scroll_vertical = 0
	_close_button.grab_focus()
	return true

func _reveal_tree() -> void:
	var world: Node3D = _world_view.get_node_or_null("SchoolyardWorld") as Node3D
	var trunk: Node3D = world.find_child("Banyan_Trunk", true, false) as Node3D if world != null else null
	if trunk != null:
		var space: PhysicsDirectSpaceState3D = _player.get_world_3d().direct_space_state
		var point: Vector3 = trunk.global_position + Vector3(-3.3, -2.0, 0.8)
		var hit: Dictionary = _tree_floor_hit(space, point)
		if not hit.is_empty():
			var floor_point: Vector3 = hit["position"]
			_make_tree(floor_point)
			_make_banyan_route_signs(space)
			_spots.append(floor_point + Vector3.UP * 0.45)
			_tree_placement_failed = false
			if _open == 2:
				_close()
			return
	_tree_placement_failed = true
	_refresh_story()

func _make_banyan_route_signs(space: PhysicsDirectSpaceState3D) -> void:
	for point: Vector3 in [Vector3(-0.65, 0, -9.65), Vector3(9, 0, -9.65), Vector3(18.55, 0, -5.0), Vector3(25, 0, -3.65)]:
		var hit: Dictionary = _tree_floor_hit(space, point)
		if hit.is_empty():
			continue
		var marker := Node3D.new()
		_tree.add_child(marker)
		marker.global_position = hit["position"]
		_box(marker, Vector3(0.055, 0.84, 0.055), Vector3.UP * 0.42, Color("82654d"))
		var signpost := Label3D.new()
		signpost.text = "ညောင်ရိပ်"
		signpost.font = preload("res://assets/fonts/NotoSansMyanmar-Variable.ttf")
		signpost.font_size = 36
		signpost.pixel_size = 0.0065
		signpost.modulate = Color("fff2bf")
		signpost.outline_modulate = Color("344d32")
		signpost.outline_size = 10
		signpost.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		marker.add_child(signpost)
		signpost.position.y = 0.95


func _tree_floor_hit(space: PhysicsDirectSpaceState3D, point: Vector3) -> Dictionary:
	var query := PhysicsRayQueryParameters3D.create(point + Vector3.UP * 1.5, point + Vector3.DOWN, _player.collision_mask, [_player.get_rid()])
	var hit := space.intersect_ray(query)
	if hit.is_empty() or (hit["normal"] as Vector3).y < 0.85:
		return {}
	return hit

func _make_tree(floor_point: Vector3) -> void:
	_tree = Node3D.new()
	_tree.name = "BanyanStoryProps"
	_world_view.add_child(_tree)
	_tree.global_position = floor_point
	# Static stand-in for ဂျင်; no changes to the playable character.
	_box(_tree, Vector3(0.35, 0.34, 0.22), Vector3(0.55, 0.73, 0.25), Color("f2ead6"))
	_box(_tree, Vector3(0.29, 0.42, 0.22), Vector3(0.55, 0.33, 0.25), Color("286445"))
	_box(_tree, Vector3(0.23, 0.24, 0.22), Vector3(0.55, 1.02, 0.25), Color("b98160"))
	_box(_tree, Vector3(0.24, 0.085, 0.23), Vector3(0.55, 1.12, 0.25), Color("322a27"))
	var signpost := Label3D.new()
	signpost.text = "ညောင်ရိပ်"
	signpost.font = preload("res://assets/fonts/NotoSansMyanmar-Variable.ttf")
	signpost.font_size = 42
	signpost.pixel_size = 0.008
	signpost.modulate = Color("ffedb3")
	signpost.outline_size = 8
	signpost.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_tree.add_child(signpost)
	signpost.position = Vector3(0.0, 1.75, 0.0)
	var clay := TorusMesh.new()
	clay.inner_radius = 0.052
	clay.outer_radius = 0.100
	clay.rings = 12
	clay.ring_segments = 8
	var base := CylinderMesh.new()
	base.top_radius = 0.067
	base.bottom_radius = 0.055
	base.height = 0.03
	for x: float in [0.14, 0.38]:
		_mesh(_tree, base, Vector3(x, 0.016, 0.66), Color("784132"))
		_mesh(_tree, clay, Vector3(x, 0.035, 0.66), Color("a45b43"))
	var coil := TorusMesh.new()
	coil.inner_radius = 0.07
	coil.outer_radius = 0.11
	coil.rings = 12
	coil.ring_segments = 8
	_mesh(_tree, coil, Vector3(-0.16, 0.026, 0.58), Color("d7aa68"))


func _place_turn_marker() -> void:
	var root := Node3D.new()
	root.name = "TurnMarkerRoot"
	_tree.add_child(root)
	root.global_position = _spots[TREE_SPOT] - Vector3.UP * 0.45
	var toward_player: Vector3 = _player.global_position - root.global_position
	toward_player.y = 0.0
	if toward_player.length_squared() > 0.001:
		root.rotation.y = atan2(toward_player.x, toward_player.z)
	_box(root, Vector3(1.02, 0.20, 0.32), Vector3(0.0, 0.10, -0.55), Color("705039"))
	_turn_boat = _mesh(root, _boat.mesh, Vector3(-0.23, 0.136, -0.55), Color("fff4d6"))
	_turn_boat.name = "BanyanPaperBoat"
	_turn_boat.material_override.cull_mode = BaseMaterial3D.CULL_DISABLED
	_turn_boat.material_override.vertex_color_use_as_albedo = true

func _make_caretaker(floor_point: Vector3) -> void:
	_caretaker = Node3D.new()
	_caretaker.name = "CaretakerStool"
	_tree.add_child(_caretaker)
	_caretaker.global_position = floor_point
	_box(_caretaker, Vector3(0.72, 0.09, 0.44), Vector3(0.0, 0.32, 0.0), Color("99663e"))
	for x: float in [-0.26, 0.26]:
		for z: float in [-0.14, 0.14]:
			_box(_caretaker, Vector3(0.09, 0.29, 0.09), Vector3(x, 0.145, z), Color("68472f"))
	_box(_caretaker, Vector3(0.35, 0.44, 0.27), Vector3(0.0, 0.24, -0.48), Color("54494d"))
	_box(_caretaker, Vector3(0.41, 0.49, 0.29), Vector3(0.0, 0.68, -0.48), Color("a99a69"))
	_box(_caretaker, Vector3(0.25, 0.27, 0.23), Vector3(0.0, 1.05, -0.48), Color("a96f4b"))
	_box(_caretaker, Vector3(0.26, 0.08, 0.24), Vector3(0.0, 1.18, -0.48), Color("5e5850"))
	_make_wooden_top(_caretaker, "PracticeTop", Vector3(-0.21, 0.365, 0.0), Color("547569"))
	_make_wooden_top(_caretaker, "ReturnedWoodenTop", Vector3(0.14, 0.365, 0.04), Color("ad6536")).hide()
	var signpost := Label3D.new()
	signpost.text = "ကျောင်းစောင့်ဦးလေး"
	signpost.font = preload("res://assets/fonts/NotoSansMyanmar-Variable.ttf")
	signpost.font_size = 42
	signpost.pixel_size = 0.008
	signpost.modulate = Color("ffedb3")
	signpost.outline_size = 8
	signpost.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_caretaker.add_child(signpost)
	signpost.position = Vector3(0.0, 1.65, 0.0)


func _make_wooden_top(parent: Node3D, prop_name: String, at: Vector3, tint: Color) -> Node3D:
	var top := Node3D.new()
	top.name = prop_name
	parent.add_child(top)
	top.position = at
	var shape := CylinderMesh.new()
	shape.top_radius = 0.085
	shape.bottom_radius = 0.014
	shape.height = 0.10
	_mesh(top, shape, Vector3.UP * 0.05, tint)
	_box(top, Vector3(0.035, 0.048, 0.035), Vector3.UP * 0.12, Color("6c422d"))
	return top


func _make_story_prop(slot: int, floor_point: Vector3) -> void:
	var prop: Node3D = Node3D.new()
	_world_view.add_child(prop)
	prop.global_position = floor_point
	match slot:
		0:
			_box(prop, Vector3(1.15, 0.64, 0.09), Vector3.UP * 0.88, Color("244838"))
			for x: float in [-0.46, 0.46]:
				_box(prop, Vector3(0.07, 0.6, 0.07), Vector3(x, 0.30, 0), Color("695744"))
			var chalk: Label3D = Label3D.new()
			chalk.font = preload("res://assets/fonts/NotoSansMyanmar-Variable.ttf")
			chalk.text = "ဇွန်လ\nမိုးတိတ်ရင် ဆုံမယ်။"
			chalk.font_size = 28
			chalk.outline_size = 0
			chalk.pixel_size = 0.0024
			chalk.modulate = Color("f2eddd")
			prop.add_child(chalk)
			chalk.position = Vector3(0, 0.91, -0.049)
			chalk.rotate_y(PI)
			var reverse: Label3D = chalk.duplicate() as Label3D
			prop.add_child(reverse)
			reverse.position.z = 0.049
			reverse.rotation.y = 0.0
		2:
			var water: CylinderMesh = CylinderMesh.new()
			water.top_radius = 0.86
			water.bottom_radius = 0.86
			water.height = 0.018
			water.radial_segments = 20
			_mesh(prop, water, Vector3.UP * 0.025, Color("548c9f")).scale.z = 0.57
			var paper: SurfaceTool = SurfaceTool.new()
			paper.begin(Mesh.PRIMITIVE_TRIANGLES)
			var bow := Vector3(0.22, 0.09, 0)
			var stern := Vector3(-0.22, 0.07, 0)
			var fold := Vector3(0, 0.14, 0)
			for side: float in [-1.0, 1.0]:
				var rim := Vector3(0, 0.064, side * 0.105)
				paper.set_color(Color("f8eed5") if side > 0 else Color("c9bfa9"))
				for vertex: Vector3 in [bow, rim, fold, fold, rim, stern]:
					paper.add_vertex(vertex)
			paper.generate_normals()
			_boat = _mesh(prop, paper.commit(), Vector3(-0.42, 0.036, 0), Color.WHITE)
			_boat.material_override.cull_mode = BaseMaterial3D.CULL_DISABLED
			_boat.material_override.vertex_color_use_as_albedo = true
			_boat_start = _boat.global_position
			_friend_boat = _mesh(prop, _boat.mesh, Vector3(-0.34, 0.04, 0.28), Color("f8dea7"))
			_friend_boat.material_override.cull_mode = BaseMaterial3D.CULL_DISABLED
			_friend_boat_start = _friend_boat.global_position
		3:
			_box(prop, Vector3(0.36, 0.34, 0.21), Vector3.UP * 0.73, Color("f2eee3"))
			_box(prop, Vector3(0.29, 0.40, 0.21), Vector3.UP * 0.37, Color("286445"))
			_box(prop, Vector3(0.23, 0.23, 0.22), Vector3.UP * 1.02, Color("b98160"))
			_box(prop, Vector3(0.24, 0.085, 0.23), Vector3.UP * 1.12, Color("322a27"))
			for x: float in [-0.12, 0.12]:
				_box(prop, Vector3(0.08, 0.28, 0.10), Vector3(x * 1.8, 0.72, 0.02), Color("b98160"))
				_box(prop, Vector3(0.10, 0.17, 0.13), Vector3(x * 0.65, 0.085, 0.02), Color("634739"))
			var name_tag: Label3D = Label3D.new()
			name_tag.font = preload("res://assets/fonts/NotoSansMyanmar-Variable.ttf")
			name_tag.text = "လှေ"
			name_tag.billboard = BaseMaterial3D.BILLBOARD_ENABLED
			name_tag.pixel_size = 0.004
			prop.add_child(name_tag)
			name_tag.position.y = 1.34

func _box(parent: Node3D, dimensions: Vector3, at: Vector3, tint: Color) -> void:
	var box: BoxMesh = BoxMesh.new()
	box.size = dimensions
	_mesh(parent, box, at, tint)

func _mesh(parent: Node3D, geometry: Mesh, at: Vector3, tint: Color) -> MeshInstance3D:
	var instance: MeshInstance3D = MeshInstance3D.new()
	var material: StandardMaterial3D = StandardMaterial3D.new()
	material.albedo_color = tint
	instance.mesh = geometry
	instance.material_override = material
	parent.add_child(instance)
	instance.position = at
	return instance

func _test_story() -> bool:
	var checks: Dictionary = {}
	var empty_store: Checkpoint = Checkpoint.new(true)
	checks["CHECKPOINT_MISSING"] = empty_store.load_checkpoint().is_empty() and empty_store.notice.is_empty()
	checks["CHECKPOINT_INVALID"] = Checkpoint.decode("{broken").is_empty() and Checkpoint.decode(JSON.stringify({"version": 2, "phase": 2, "branch": 1, "rain": true, "bell_volume": 0.45, "reduced_motion": false})).is_empty() and Checkpoint.decode(JSON.stringify({"version": 1, "phase": 2, "branch": -1, "rain": true, "bell_volume": 0.45, "reduced_motion": false})).is_empty()
	var replies: Array[String] = []
	var endings: Array[String] = []
	for branch: int in range(2):
		_close()
		_phase = Phase.NOTE
		_branch = -1
		_boat.global_position = _boat_start
		_friend_boat.global_position = _friend_boat_start
		_drift = null
		_audio.stop()
		_reduce.button_pressed = branch == 0
		var early: bool = _dispatch(_spots[2]) and _body.text == EARLY and not _choices[0].visible
		_directed_key(KEY_1)
		checks["EARLY_HINT_%d" % branch] = early and _phase == Phase.NOTE
		_close()
		var gated: bool = _dispatch(_spots[3]) and _open == 4 and not _choices[0].visible
		_close()
		var ordered: bool = _dispatch(_spots[0]) and _phase == Phase.FRIEND
		_close()
		ordered = _dispatch(_spots[3]) and _choices[0].visible and _choices[1].visible and ordered
		_directed_key(KEY_F1)
		_directed_key(KEY_1)
		var interrupted: bool = _open == 3 and _phase == Phase.FRIEND
		_directed_key(KEY_F1)
		checks["SETTINGS_RESUME_%d" % branch] = interrupted and _open == 4 and _choices[1].visible
		var practice_checks: Dictionary = await _test_practice(branch == 1)
		for check: String in practice_checks:
			checks["%s_%d" % [check, branch]] = practice_checks[check]
		if branch == 0:
			_directed_key(KEY_1)
		else:
			_choices[1].pressed.emit()
		replies.append(_body.text)
		var chosen: Dictionary = _checkpoint.load_checkpoint()
		checks["CHECKPOINT_CHOSEN_%d" % branch] = chosen.get("phase") == Phase.BOAT and chosen.get("branch") == branch
		checks["BRANCH_%d" % branch] = _branch == branch and _phase == Phase.BOAT and _body.text == REPLIES[branch]
		_close()
		ordered = _dispatch(_spots[2]) and _phase == Phase.BOAT and ordered
		_directed_key(KEY_F1)
		_directed_key(KEY_ESCAPE)
		checks["LAUNCH_RESUME_%d" % branch] = _open == 2 and _phase == Phase.BOAT and _choices[0].visible
		if branch == 0:
			_directed_key(KEY_1)
		else:
			_choices[0].pressed.emit()
		endings.append(_body.text)
		var drift: Tween = _drift
		_directed_key(KEY_1)
		checks["ORDER_%d" % branch] = gated and ordered and _phase == Phase.DONE and drift == _drift and not _choices[0].visible
		checks["BELL_OPTIONAL_%d" % branch] = _phase == Phase.DONE and not _audio.playing
		if drift != null and drift.is_running():
			await drift.finished
		if branch == 0:
			checks["REDUCED_MOTION"] = _phase == Phase.DONE and drift == null and _boat.global_position.is_equal_approx(_boat_start + Vector3.RIGHT * 0.85) and _friend_boat.global_position.is_equal_approx(_friend_boat_start + Vector3.RIGHT * 0.70)
		else:
			checks["RACE_BOAT"] = drift != null and _boat.global_position.is_equal_approx(_boat_start + Vector3.RIGHT * 0.85) and _friend_boat.global_position.is_equal_approx(_friend_boat_start)
		var launched: Dictionary = _checkpoint.load_checkpoint()
		var reopened: bool = launched.get("phase") == Phase.DONE and launched.get("branch") == branch
		_boat.global_position = _boat_start
		_friend_boat.global_position = _friend_boat_start
		_place_checkpoint_boats()
		var expected_friend: Vector3 = _friend_boat_start + (Vector3.RIGHT * 0.70 if branch == 0 else Vector3.ZERO)
		checks["CHECKPOINT_LAUNCHED_%d" % branch] = reopened and _boat.global_position.is_equal_approx(_boat_start + Vector3.RIGHT * 0.85) and _friend_boat.global_position.is_equal_approx(expected_friend)
	_reduce.button_pressed = true
	var before_restart: Dictionary = _checkpoint.load_checkpoint()
	_checkpoint_pending = true
	_checkpoint_player_mode = _player.process_mode
	_show(CHECKPOINT_MENU)
	var can_continue: bool = _choices[0].visible and _choices[1].visible and _title.text == "ပထမမိုး"
	_story_action(1)
	var offered_confirmation: bool = _open == CHECKPOINT_CONFIRM and _choices[0].visible and not _choices[1].visible
	_dismiss()
	checks["CHECKPOINT_CONTINUE_MENU"] = can_continue and offered_confirmation and _open == CHECKPOINT_MENU and _checkpoint.load_checkpoint() == before_restart
	_story_action(0)
	checks["CHECKPOINT_CONTINUE"] = _open == -1 and not _checkpoint_pending and _phase == Phase.DONE and _branch == 1
	var restarted: bool = _restart_checkpoint()
	var after_restart: Dictionary = _checkpoint.load_checkpoint()
	checks["CHECKPOINT_RESTART"] = restarted and after_restart.get("phase") == Phase.NOTE and after_restart.get("branch") == -1 and after_restart.get("rain") == false and after_restart.get("reduced_motion") == true and is_equal_approx(float(after_restart.get("bell_volume", -1.0)), 0.2) and before_restart.get("rain") == after_restart.get("rain") and before_restart.get("bell_volume") == after_restart.get("bell_volume") and before_restart.get("reduced_motion") == after_restart.get("reduced_motion")
	checks["DISTINCT_TEXT"] = replies[0] != replies[1] and endings[0] != endings[1]
	_phase = Phase.FRIEND
	_show(4)
	var sample: Control = Control.new()
	sample.size = Vector2(480, 270)
	_fit(sample)
	await get_tree().process_frame
	checks["SMALL_LAYOUT"] = _panel.size.x <= 456.0 and _panel.size.y <= 246.0 and _scroll.size.y > 0.0 and _choices[0].size.y >= 44.0 and _choices[1].size.y >= 44.0
	sample.free()
	_fit(_panel.get_parent() as Control)
	var passed: bool = true
	for check: String in checks:
		if checks[check] and check.begins_with("CHECKPOINT_"):
			print("FIRST_RAIN_%s=PASS" % check)
		if not checks[check]:
			print("FIRST_RAIN_%s=FAIL" % check)
			passed = false
	return passed

func _practice_test_key(code: Key) -> void:
	for down: bool in [true, false]:
		var key := InputEventKey.new()
		key.keycode = code
		key.physical_keycode = code
		key.pressed = down
		get_viewport().push_input(key, true)

func _practice_test_touch(id: int, at: Vector2, down: bool, device: int = 0) -> void:
	var event := InputEventScreenTouch.new()
	event.index = id
	event.position = _practice_test_point(at)
	event.pressed = down
	event.device = device
	get_viewport().push_input(event, true)

func _practice_test_point(at: Vector2) -> Vector2:
	return _board.get_global_transform_with_canvas() * (at * _board.size / BOARD_SIZE)

func _test_practice(play: bool) -> Dictionary:
	var checks: Dictionary = {}
	var pose: Transform3D = _player.global_transform
	var camera: Camera3D = _world_view.get_camera_3d()
	var view_pose: Transform3D = camera.global_transform
	var mode: Node.ProcessMode = _player.process_mode
	var panel_text: String = _body.text
	var resume: int = _resume
	var branch: int = _branch
	var instant: Array[bool] = []
	practice_closed.connect(func() -> void: instant.append(_player.global_transform == pose and camera.global_transform == view_pose), CONNECT_ONE_SHOT)
	checks["PRACTICE_OFFER"] = _practice_button.is_visible_in_tree()
	_practice_button.pressed.emit()
	checks["PRACTICE_READY"] = _cover.visible and _back.is_visible_in_tree() and _practice.phase == GawLi.Phase.READY and _practice.shots == 0
	checks["PRACTICE_PARKED"] = not _player.can_process() and (_touch == null or (not _touch.visible and not _touch.pad.can_process()))
	if play:
		_practice_test_key(KEY_ENTER)
		checks["PRACTICE_KEYBOARD"] = _practice.phase == GawLi.Phase.SHOT
		_practice_test_key(KEY_R)
		checks["PRACTICE_RETRY"] = _practice.phase == GawLi.Phase.READY and _practice.shots == 0
		var origin: Vector2 = GawLi.ORIGIN
		var pulled: Vector2 = origin - Vector2(65, 0)
		_practice_test_touch(4, origin, true)
		_practice_test_touch(5, origin, true)
		_practice_test_touch(5, pulled, false)
		_practice_test_touch(4, pulled, false, InputEvent.DEVICE_ID_EMULATION)
		checks["PRACTICE_POINTER_OWNER"] = _practice.pointer == 4 and _practice.phase == GawLi.Phase.READY
		var drag := InputEventScreenDrag.new()
		drag.index = 4
		drag.position = _practice_test_point(pulled)
		get_viewport().push_input(drag, true)
		checks["PRACTICE_DRAG"] = is_equal_approx(_practice.power, 65.0 / 78.0)
		_practice_test_touch(4, pulled, false)
		_practice_test_touch(4, pulled, false)
		for step: int in range(60):
			_practice._advance_shot(1.0 / 60.0)
		_practice_test_key(KEY_ENTER)
		checks["PRACTICE_RESULT"] = _practice.phase == GawLi.Phase.DONE and _practice.shots == 1 and _practice.score == 1
		_practice_test_key(KEY_C)
		_practice_test_key(KEY_H)
		await get_tree().physics_frame
		await get_tree().physics_frame
		checks["PRACTICE_CAMERA"] = _player.global_transform == pose and camera.global_transform == view_pose
		var back_center: Vector2 = _back.get_global_rect().get_center()
		for down: bool in [true, false]:
			var touch_back := InputEventScreenTouch.new()
			touch_back.index = 8
			touch_back.position = back_center
			touch_back.pressed = down
			get_viewport().push_input(touch_back, true)
		await get_tree().process_frame
		checks["PRACTICE_TOUCH_BACK"] = not _cover.visible
	else:
		_practice_test_key(KEY_ESCAPE)
	checks["PRACTICE_RETURN"] = not _cover.visible and _player.process_mode == mode and instant == [true] and _open == 4 and _resume == resume and _branch == branch and _phase == Phase.FRIEND and _panel.visible and _body.text == panel_text and _choices[0].visible and _choices[1].visible
	return checks
