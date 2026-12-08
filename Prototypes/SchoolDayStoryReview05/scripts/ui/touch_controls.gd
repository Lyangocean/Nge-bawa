class_name TouchControls
extends CanvasLayer
## Android-first on-screen controls in the toybox style (paper, wood and bottle caps; never
## a dark panel). They press the same named actions as the keyboard and gamepad
## (`input-systems` skill), so the player script doesn't know which device is in use.
##
## * Left side: a floating thumbstick (paper disc + wooden knob) that appears under the thumb.
## * Right side: a big sunshine-yellow cap = jump (ခုန်; hold it again in the air for the
##   parasol) and a teal cap = sprint toggle (ပြေး), which switches itself off when the thumb
##   leaves the stick. Toggle instead of hold, so nobody needs a two-thumb chord.
## * Any other drag on the right half is left unhandled, so the player orbits the camera.
## Shown on touchscreens, or anywhere with `--touch` (screenshots, desktop testing).

const STICK_RADIUS := 84.0
const JUMP_RADIUS := 62.0
const SPRINT_RADIUS := 46.0
const STICK_ZONE := 0.45  ## left share of the screen that starts the thumbstick

var pad: TouchPad


func _ready() -> void:
	layer = 9  # under the HUD plaques (10), over the world
	pad = TouchPad.new()
	pad.set_anchors_preset(Control.PRESET_FULL_RECT)
	pad.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(pad)


static func should_show() -> bool:
	return DisplayServer.is_touchscreen_available() or "--touch" in OS.get_cmdline_user_args()


## Thumb offset -> stick vector, clamped to length 1. The radial deadzone is left to
## Input.get_vector() (0.2 on every move action), so it is applied exactly once.
static func stick_vector(offset: Vector2, radius: float) -> Vector2:
	if radius <= 0.0:
		return Vector2.ZERO
	return (offset / radius).limit_length(1.0)


class TouchPad extends Control:
	var stick_finger: int = -1
	var jump_finger: int = -1
	var sprint_on: bool = false
	var stick_origin: Vector2 = Vector2.ZERO
	var stick_knob: Vector2 = Vector2.ZERO
	var touch_belongs_to_hud: Callable

	func _input(event: InputEvent) -> void:
		var touch := event as InputEventScreenTouch
		var drag := event as InputEventScreenDrag
		if touch:
			var pos := _local(touch.position)
			if touch.pressed:
				if touch_belongs_to_hud.is_valid() and touch_belongs_to_hud.call(touch.position):
					return  # Let GUI controls handle this new touch.
				if pos.distance_to(_jump_center()) <= JUMP_RADIUS * 1.15:
					jump_finger = touch.index
					Input.action_press(&"jump")
				elif pos.distance_to(_sprint_center()) <= SPRINT_RADIUS * 1.2:
					_set_sprint(not sprint_on)
				elif stick_finger == -1 and pos.x < size.x * STICK_ZONE and pos.y > size.y * 0.3:
					stick_finger = touch.index
					stick_origin = pos
					stick_knob = Vector2.ZERO
				else:
					return  # not ours: the camera orbit can have it
			else:
				if touch.index == jump_finger:
					jump_finger = -1
					Input.action_release(&"jump")
				elif touch.index == stick_finger:
					stick_finger = -1
					stick_knob = Vector2.ZERO
					_apply_stick(Vector2.ZERO)
					_set_sprint(false)
				else:
					return
			get_viewport().set_input_as_handled()
			queue_redraw()
		elif drag and drag.index == stick_finger:
			var offset := _local(drag.position) - stick_origin
			stick_knob = offset.limit_length(STICK_RADIUS)
			_apply_stick(TouchControls.stick_vector(offset, STICK_RADIUS))
			get_viewport().set_input_as_handled()
			queue_redraw()

	func _local(p: Vector2) -> Vector2:
		return get_global_transform_with_canvas().affine_inverse() * p

	func _jump_center() -> Vector2:
		return Vector2(size.x - 130.0, size.y - 140.0)

	func _sprint_center() -> Vector2:
		return Vector2(size.x - 262.0, size.y - 84.0)

	func _stick_home() -> Vector2:
		return Vector2(160.0, size.y - 215.0)  # clear of the hint strip while it is showing

	func _apply_stick(v: Vector2) -> void:
		_press(&"move_left", maxf(0.0, -v.x))
		_press(&"move_right", maxf(0.0, v.x))
		_press(&"move_forward", maxf(0.0, -v.y))
		_press(&"move_back", maxf(0.0, v.y))

	func _press(action: StringName, strength: float) -> void:
		if strength > 0.001:
			Input.action_press(action, strength)
		else:
			Input.action_release(action)

	func _set_sprint(on: bool) -> void:
		sprint_on = on
		if on:
			Input.action_press(&"sprint")
		else:
			Input.action_release(&"sprint")
		queue_redraw()

	func _draw() -> void:
		var font := get_theme_default_font()
		# Thumbstick: paper disc in a wooden ring, with a wooden knob.
		var base := stick_origin if stick_finger != -1 else _stick_home()
		var alpha := 0.95 if stick_finger != -1 else 0.6
		draw_circle(base + Vector2(0, 5), STICK_RADIUS + 6.0, Color(Palette.SHADOW_LAVENDER, 0.3 * alpha))
		draw_circle(base, STICK_RADIUS + 6.0, Color(Palette.WOOD_WARM, alpha))
		draw_circle(base, STICK_RADIUS, Color(Palette.PAPER, alpha * 0.9))
		for i: int in 4:  # four soft direction ticks
			var d := Vector2.RIGHT.rotated(TAU * i / 4.0)
			draw_circle(base + d * (STICK_RADIUS - 16.0), 5.0, Color(Palette.PAPER_EDGE, alpha))
		var knob := base + stick_knob
		draw_circle(knob + Vector2(0, 4), 36.0, Color(Palette.SHADOW_LAVENDER, 0.35 * alpha))
		draw_circle(knob, 36.0, Color(Palette.WOOD_DARK, alpha))
		draw_circle(knob, 30.0, Color(Palette.WOOD_WARM, alpha))
		draw_circle(knob + Vector2(-9, -10), 8.0, Color(1, 1, 1, 0.35 * alpha))
		# Bottle-cap buttons.
		_cap(_jump_center(), JUMP_RADIUS, Palette.SUNSHINE_YELLOW, "ခုန်", font, jump_finger != -1)
		_cap(_sprint_center(), SPRINT_RADIUS, Palette.SCARF_TEAL, "ပြေး", font, sprint_on)

	## A crimped crown cap with a Burmese label; pressed/lit caps sit lower and glow.
	func _cap(c: Vector2, r: float, col: Color, text: String, font: Font, lit: bool) -> void:
		var sink := Vector2(0, 3) if lit else Vector2.ZERO
		draw_circle(c + Vector2(0, 6), r, Color(Palette.SHADOW_LAVENDER, 0.35))
		var pts := PackedVector2Array()
		for i: int in 42:
			var a := TAU * i / 42.0
			pts.append(c + sink + Vector2(cos(a), sin(a)) * (r if i % 2 == 0 else r * 0.9))
		var body := col.lightened(0.15) if lit else col
		draw_colored_polygon(pts, body.darkened(0.18))
		draw_circle(c + sink, r * 0.76, body)
		draw_circle(c + sink + Vector2(-r * 0.3, -r * 0.32), r * 0.16, Color(1, 1, 1, 0.55))
		var fs := int(r * 0.52)
		var w := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
		draw_string(font, c + sink + Vector2(-w * 0.5, fs * 0.38), text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs,
			Palette.INK_BROWN)
