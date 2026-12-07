class_name ToyboxHud
extends CanvasLayer
## Minimal toybox HUD: a wooden-framed paper plaque with a bottle-cap counter, a paper
## tag for the time of day, and a soft controls hint. Every panel is warm paper and
## wood (never a dark rectangle), slightly tilted, and pops when it changes.

const TITLE := "ရွှေသဇင် ကျောင်းသားဘဝ"
const SUBTITLE := "မြန်မာ့ရိုးရာ ကစားနည်းများ · ရွှံ့ခွက်ပေါက် · ကျောင်းကောင်စီ"
const HINT := "WASD / left stick move · Shift / RB sprint · Space / A jump, again in the air: parasol\nQ E R F / right stick look · T time of day · P pixel sunlight"
const TOUCH_HINT := "Left thumb: walk · ခုန် jump, hold it again in the air: parasol\nပြေး sprint · drag the right side to look around"

## Tapped the Pixel Sunlight tag (the game decides what that means and saves it).
signal pixel_toggle_pressed

var cap_label: Label
var cap_plaque: Control
var phase_tag: Control
var phase_label: Label
var pixel_tag: Control
var pixel_label: Label
var hint_label: Label
var hint_plaque: Control


func _ready() -> void:
	layer = 10
	var root := Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(root)

	# Top-left: bottle-cap counter plaque.
	var cap_row := HBoxContainer.new()
	cap_row.add_theme_constant_override("separation", 10)
	var icon := CapIcon.new()
	icon.custom_minimum_size = Vector2(40, 40)
	cap_row.add_child(icon)
	cap_label = _label(str(Scrapbook.count(&"bottle_cap")), 30)
	cap_row.add_child(cap_label)
	cap_plaque = _plaque(cap_row, Palette.WOOD_WARM, -1.5)
	cap_plaque.position = Vector2(20, 18)
	root.add_child(cap_plaque)

	# Top-centre: title card (also the Burmese shaping check).
	var title_box := VBoxContainer.new()
	title_box.add_theme_constant_override("separation", 0)
	var t := _label(TITLE, 24)
	t.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title_box.add_child(t)
	var s := _label(SUBTITLE, 15)
	s.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	s.modulate = Color(1, 1, 1, 0.8)
	title_box.add_child(s)
	var title := _plaque(title_box, Palette.WOOD_WARM, 0.8)
	title.set_anchors_preset(Control.PRESET_CENTER_TOP)
	title.grow_horizontal = Control.GROW_DIRECTION_BOTH
	title.position.y = 14
	root.add_child(title)

	# Top-right: paper tag with the time of day.
	phase_label = _label("Afternoon", 20)
	phase_tag = _plaque(phase_label, Palette.SCARF_TEAL, 2.0)
	phase_tag.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	phase_tag.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	phase_tag.offset_left = -20
	phase_tag.offset_right = -20
	phase_tag.offset_top = 20
	root.add_child(phase_tag)

	# Bottom-left: controls hint on a soft paper strip.
	hint_label = _label(HINT, 15)
	var hint := _plaque(hint_label, Palette.PAPER_EDGE, -0.6, 3)
	hint.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	hint.grow_vertical = Control.GROW_DIRECTION_BEGIN
	hint.offset_left = 20
	hint.offset_top = -18
	hint.offset_bottom = -18
	hint.modulate = Color(1, 1, 1, 0.9)
	root.add_child(hint)
	hint_plaque = hint

	# Under the time tag: tappable paper toggle for Pixel Sunlight (settings, saved).
	pixel_label = _label("Pixel Sunlight: Auto", 16)
	pixel_tag = _plaque(pixel_label, Palette.WOOD_WARM, -1.2, 4)
	pixel_tag.mouse_filter = Control.MOUSE_FILTER_STOP
	pixel_tag.mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	pixel_tag.set_anchors_preset(Control.PRESET_TOP_RIGHT)
	pixel_tag.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	pixel_tag.offset_left = -24
	pixel_tag.offset_right = -24
	pixel_tag.offset_top = 78
	pixel_tag.gui_input.connect(_on_pixel_tag_input)
	root.add_child(pixel_tag)

	Scrapbook.item_collected.connect(_on_item_collected)


func set_phase_name(phase_name: String) -> void:
	phase_label.text = phase_name
	_pop(phase_tag)


## Shows the Pixel Sunlight setting: mode is "auto", "on" or "off"; `active` = what's on screen.
func set_pixel_state(mode: String, active: bool) -> void:
	var shown := ("Auto (%s)" % ("on" if active else "off")) if mode == "auto" else mode.capitalize()
	if pixel_label.text != "Pixel Sunlight: " + shown:
		pixel_label.text = "Pixel Sunlight: " + shown
		_pop(pixel_tag)


## `fade_after` > 0: the strip drifts away after that many seconds (touch layouts need the room).
func set_hint(text: String, fade_after: float = 0.0) -> void:
	hint_label.text = text
	if fade_after > 0.0:
		var tw := create_tween()
		tw.tween_interval(fade_after)
		tw.tween_property(hint_plaque, "modulate:a", 0.0, 1.2).set_trans(Tween.TRANS_SINE)


func _on_pixel_tag_input(event: InputEvent) -> void:
	var click := event as InputEventMouseButton
	if click and click.pressed and click.button_index == MOUSE_BUTTON_LEFT:
		pixel_toggle_pressed.emit()
		pixel_tag.accept_event()


func _on_item_collected(kind: StringName, total: int) -> void:
	if kind == &"bottle_cap":
		cap_label.text = str(total)
		_pop(cap_plaque)


func _pop(c: Control) -> void:
	c.pivot_offset = c.size * 0.5
	Palette.pop(c, Vector2.ONE, 0.8, 1.12, 0.36)


func _label(text: String, size: int) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", Palette.INK_BROWN)
	return l


## Cream paper card inside a chunky wooden (or coloured) frame, tilted a little.
func _plaque(content: Control, frame: Color, tilt_deg: float, border: int = 5) -> PanelContainer:
	var panel := PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Palette.PAPER
	sb.border_color = frame
	sb.set_border_width_all(border)
	sb.set_corner_radius_all(16)
	sb.shadow_color = Color(Palette.SHADOW_LAVENDER, 0.35)
	sb.shadow_size = 6
	sb.shadow_offset = Vector2(0, 4)
	sb.content_margin_left = 16
	sb.content_margin_right = 16
	sb.content_margin_top = 8
	sb.content_margin_bottom = 8
	panel.add_theme_stylebox_override("panel", sb)
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	panel.add_child(content)
	panel.rotation = deg_to_rad(tilt_deg)
	return panel


## A little crimped crown cap drawn in code (red with a shiny highlight).
class CapIcon extends Control:
	func _draw() -> void:
		var c := size * 0.5
		var r := minf(size.x, size.y) * 0.5
		var pts := PackedVector2Array()
		for i: int in 42:
			var a := TAU * i / 42.0
			pts.append(c + Vector2(cos(a), sin(a)) * (r if i % 2 == 0 else r * 0.88))
		draw_colored_polygon(pts, Palette.HERO_RED.darkened(0.15))
		draw_circle(c, r * 0.72, Palette.HERO_RED)
		draw_circle(c + Vector2(-r * 0.25, -r * 0.25), r * 0.2, Color(1, 1, 1, 0.75))
