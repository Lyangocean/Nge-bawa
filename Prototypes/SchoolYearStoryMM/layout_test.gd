extends SceneTree

const MAIN: PackedScene = preload("res://main.tscn")
const TEST_SIZE: Vector2i = Vector2i(400, 300)
const LONG_A: String = "မိုးတိတ်သွားတဲ့အခါ ကျောင်းဝင်းထဲက ညောင်ပင်ကြီးအောက်မှာ သူငယ်ချင်းတွေနဲ့ အတူတူ စကားပြောခဲ့ကြတယ်။"
const LONG_B: String = "ကျောင်းဆင်းတော့ ရေစိုနေတဲ့ လမ်းကလေးအတိုင်း အိမ်ကို ဖြည်းဖြည်းချင်း လမ်းလျှောက်ပြန်ခဲ့ကြတယ်။"
var _failures: PackedStringArray = []

func _initialize() -> void:
	call_deferred("_run")

func _expect(condition: bool, message: String) -> void:
	if not condition:
		_failures.append(message)

func _layout() -> void:
	for i: int in range(4):
		await process_frame

func _fits(control: Control, scroll: ScrollContainer) -> bool:
	var bounds: Rect2 = scroll.get_global_rect()
	var rect: Rect2 = control.get_global_rect()
	var bar: VScrollBar = scroll.get_v_scroll_bar()
	var right: float = bar.get_global_rect().position.x if bar.visible else bounds.end.x
	return rect.position.x >= bounds.position.x - 1.0 and rect.end.x <= right + 1.0

func _shape(font: Font, font_size: int, caption: String) -> Vector2:
	var line: TextLine = TextLine.new()
	if font == null or not font.has_char(0x1019) or not line.add_string(caption, font, font_size, "my"):
		return Vector2.ZERO
	return line.get_size()

func _reachable(scroll: ScrollContainer, button: Button) -> bool:
	if not button.is_visible_in_tree() or button.disabled:
		return false
	scroll.ensure_control_visible(button)
	await _layout()
	var bounds: Rect2 = scroll.get_global_rect()
	var rect: Rect2 = button.get_global_rect()
	return _fits(button, scroll) and rect.position.y >= bounds.position.y - 1.0 and rect.end.y <= bounds.end.y + 1.0

func _finish() -> void:
	for failure: String in _failures:
		printerr(failure)
	var passed: bool = _failures.is_empty()
	print("SCHOOL_YEAR_MM_LAYOUT_TEST=PASS" if passed else "SCHOOL_YEAR_MM_LAYOUT_TEST=FAIL")
	quit(0 if passed else 1)

func _run() -> void:
	root.min_size = Vector2i.ZERO
	root.size = TEST_SIZE
	root.content_scale_mode = Window.CONTENT_SCALE_MODE_DISABLED
	var story: Node = MAIN.instantiate()
	root.add_child(story)
	await _layout()
	var dialogue: Label = story.get("dialogue") as Label
	var next_button: Button = story.get("next_button") as Button
	var choices: Variant = story.get("choice_buttons")
	if dialogue == null or next_button == null or not choices is Array or choices.size() == 0:
		_expect(false, "Story controls are missing")
		_finish()
		return
	var choice: Button = choices[0] as Button
	var panel: PanelContainer = dialogue.get_parent() as PanelContainer
	var scroll: ScrollContainer = null
	if panel != null:
		scroll = panel.get_parent().get_parent() as ScrollContainer
	if scroll == null or choice == null or not bool(story.get("ready_to_play")):
		_expect(false, "The story or scroll layout did not initialize")
		_finish()
		return
	_expect(root.size == TEST_SIZE, "The narrow test viewport did not apply")
	_expect(scroll.horizontal_scroll_mode == ScrollContainer.SCROLL_MODE_DISABLED, "Horizontal scrolling is enabled")
	for caption: String in [LONG_A, LONG_B]:
		dialogue.text = caption
		choice.text = caption
		await _layout()
		var label_size: Vector2 = _shape(dialogue.get_theme_font("font"), dialogue.get_theme_font_size("font_size"), caption)
		var button_size: Vector2 = _shape(choice.get_theme_font("font"), choice.get_theme_font_size("font_size"), caption)
		var style: StyleBox = choice.get_theme_stylebox("normal")
		_expect(label_size.x > dialogue.size.x and dialogue.get_line_count() >= 2, "The long Burmese dialogue did not shape and wrap")
		_expect(_fits(panel, scroll) and _fits(dialogue, scroll) and _fits(choice, scroll), "A long Burmese caption pushes a control outside the scroll width")
		_expect(button_size.x > 0.0 and button_size.x + style.get_minimum_size().x <= choice.size.x + 1.0, "The long Burmese button caption does not fit")
		_expect(scroll.scroll_horizontal == 0 and not scroll.get_h_scroll_bar().visible, "The layout uses horizontal scrolling")
	story.call("render_story")
	await _layout()
	var initial_scene: int = int(story.get("scene_index"))
	var initial_chapter: int = int(story.get("chapter_index"))
	var choice_reachable: bool = await _reachable(scroll, choice)
	_expect(choice_reachable, "The visible choice cannot be reached by scrolling")
	choice.pressed.emit()
	await _layout()
	_expect(bool(story.get("answered")), "The choice button did not answer the scene")
	var next_reachable: bool = await _reachable(scroll, next_button)
	_expect(next_reachable, "The visible next button cannot be reached by scrolling")
	next_button.pressed.emit()
	await _layout()
	var moved: bool = int(story.get("scene_index")) != initial_scene or int(story.get("chapter_index")) != initial_chapter
	_expect(moved and not bool(story.get("answered")), "The next button did not advance the story")
	_finish()
