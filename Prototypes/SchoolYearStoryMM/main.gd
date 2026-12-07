extends Control

const CAMPAIGN_PATH = "res://campaign.json"
const PALETTE = [Color("aaddbb"), Color("ffc395"), Color("ffd883"), Color("c1df90"), Color("96dfeb")]
const AFFIRMING_END = "သူငယ်ချင်း (လှေ): ဇွန်လကျရင် ပထမစာမျက်နှာ ငါ့ဆီပို့နော်။ အသံထွက်ဖတ်မယ်။"
const TENTATIVE_END = "သူငယ်ချင်း (လှေ): ဒီတစ်ခါ နင်ဘာဆိုလိုလဲ ငါလိုက်မှန်းမနေတော့ဘူး။ ဇွန်လကျရင် စိတ်ထဲရှိတဲ့အတိုင်း တစ်ကြောင်းလောက် ရေးပို့နော်။"

var chapters: Array = []
var chapter_index: int = 0
var scene_index: int = 0
var memories: int = 0
var answered: bool = false
var ended: bool = false
var ready_to_play: bool = false
var outcome: String = ""
var ending: String = ""
var chapter_line: Label
var title_line: Label
var objective_line: Label
var dialogue: Label
var feedback: Label
var controls: Label
var stripe: ColorRect
var choice_buttons: Array[Button] = []
var next_button: Button

func _ready() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	var testing: bool = args.has("--self-test")
	theme = Theme.new()
	theme.default_font = preload("res://NotoSansMyanmar-Variable.ttf")
	build_ui()
	var json := JSON.new()
	var problem: String = ""
	if not FileAccess.file_exists(CAMPAIGN_PATH):
		problem = "Could not find campaign.json next to project.godot."
	elif json.parse(FileAccess.get_file_as_string(CAMPAIGN_PATH)) != OK:
		problem = "campaign.json could not be parsed at line %d." % json.get_error_line()
	else:
		problem = validate_campaign(json.data)
	if not problem.is_empty():
		show_error(problem)
		if testing:
			finish_test(false)
		elif DisplayServer.get_name() == "headless":
			get_tree().quit(1)
		return
	chapters = json.data
	ready_to_play = true
	if testing:
		finish_test(run_self_test())
		return
	var start: int = 0
	for arg in args:
		if arg.begins_with("--chapter="):
			var chapter_arg: String = arg.trim_prefix("--chapter=")
			if chapter_arg in ["1", "2", "3", "4", "5"]:
				start = chapter_arg.to_int() - 1
	reset_story(start)

func short_text(value: Variant, limit: int) -> bool:
	return typeof(value) == TYPE_STRING and not value.strip_edges().is_empty() and value.length() <= limit

func validate_campaign(data: Variant) -> String:
	if typeof(data) != TYPE_ARRAY or data.size() != 5:
		return "Expected an array of five chapters."
	var scene_count: int = 0
	for i in range(5):
		var chapter: Variant = data[i]
		var expected_id: String = "ch%d" % (i + 1)
		if typeof(chapter) != TYPE_DICTIONARY or chapter.size() != 5:
			return "Invalid chapter object at %s." % expected_id
		if chapter.get("id") != expected_id:
			return "Expected unique chapter ID %s at position %d." % [expected_id, i + 1]
		for key in ["title", "season", "location"]:
			if not short_text(chapter.get(key), 500):
				return "Invalid %s in %s." % [key, expected_id]
		var scenes: Variant = chapter.get("scenes")
		if typeof(scenes) != TYPE_ARRAY or scenes.size() != 3:
			return "Expected three scenes in %s." % expected_id
		var has_choice: bool = false
		for entry in scenes:
			scene_count += 1
			if typeof(entry) != TYPE_DICTIONARY or entry.size() != 4:
				return "Invalid scene object at scene %d." % scene_count
			if not short_text(entry.get("title"), 500) or not short_text(entry.get("body"), 260) or not short_text(entry.get("goal"), 155):
				return "Invalid scene text at scene %d." % scene_count
			var options: Variant = entry.get("options")
			if typeof(options) != TYPE_ARRAY or options.size() < 1 or options.size() > 2:
				return "Invalid options at scene %d." % scene_count
			for option in options:
				if typeof(option) != TYPE_DICTIONARY or option.size() != 3:
					return "Invalid option object at scene %d." % scene_count
				if not short_text(option.get("label"), 64) or not short_text(option.get("result"), 220):
					return "Invalid option text at scene %d." % scene_count
				var delta: Variant = option.get("delta")
				if (typeof(delta) != TYPE_INT and typeof(delta) != TYPE_FLOAT) or (delta != 0 and delta != 1):
					return "Invalid memory value at scene %d." % scene_count
			if options.size() == 2:
				has_choice = has_choice or options[0]["delta"] != options[1]["delta"]
		if not has_choice:
			return "Expected a choice with different memory outcomes in %s." % expected_id
	if scene_count != 15:
		return "Expected 15 scenes."
	return ""

func build_ui() -> void:
	var edges := MarginContainer.new()
	add_child(edges)
	edges.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	for side in ["left", "right"]:
		edges.add_theme_constant_override("margin_" + side, 40)
	for side in ["top", "bottom"]:
		edges.add_theme_constant_override("margin_" + side, 20)
	var stack := VBoxContainer.new()
	stack.add_theme_constant_override("separation", 7)
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	edges.add_child(scroll)
	scroll.add_child(stack)
	stack.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	stack.size_flags_vertical = Control.SIZE_EXPAND_FILL
	stripe = ColorRect.new()
	stripe.custom_minimum_size.y = 4
	stripe.mouse_filter = Control.MOUSE_FILTER_IGNORE
	stack.add_child(stripe)
	chapter_line = add_line(stack, 16)
	title_line = add_line(stack, 30)
	objective_line = add_line(stack, 18)
	var panel := PanelContainer.new()
	var card := StyleBoxFlat.new()
	card.bg_color = Color("18292d")
	card.set_corner_radius_all(10)
	card.content_margin_left = 18
	card.content_margin_right = 18
	card.content_margin_top = 9
	card.content_margin_bottom = 9
	panel.add_theme_stylebox_override("panel", card)
	stack.add_child(panel)
	dialogue = add_line(panel, 20)
	dialogue.custom_minimum_size.y = 105
	for i in range(2):
		var button: Button = add_button(stack)
		button.pressed.connect(choose.bind(i))
		choice_buttons.append(button)
	feedback = add_line(stack, 17)
	feedback.custom_minimum_size.y = 52
	next_button = add_button(stack)
	next_button.pressed.connect(advance)
	var spacer := Control.new()
	spacer.size_flags_vertical = Control.SIZE_EXPAND_FILL
	spacer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	stack.add_child(spacer)
	controls = add_line(stack, 15)
	controls.text = "ရွေးဖို့ ခလုတ်ကိုနှိပ်ပါ သို့မဟုတ် 1 / 2 ကိုနှိပ်ပါ   ·   ဆက်သွားဖို့ Enter   ·   ပြန်ကစားဖို့ R"

func add_line(parent: Container, font_size: int) -> Label:
	var line := Label.new()
	line.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	line.add_theme_font_size_override("font_size", font_size)
	parent.add_child(line)
	return line

func add_button(parent: Container) -> Button:
	var button := Button.new()
	button.focus_mode = Control.FOCUS_NONE
	button.custom_minimum_size.y = 46
	button.add_theme_font_size_override("font_size", 19)
	parent.add_child(button)
	return button

func show_error(problem: String) -> void:
	push_error(problem)
	chapter_line.text = "ငယ်ဘဝ · မမေ့နိုင်တဲ့ ကျောင်းတစ်နှစ်"
	title_line.text = "ဇာတ်လမ်း ဖွင့်မရပါ"
	dialogue.text = problem
	for button in choice_buttons:
		button.hide()
	next_button.hide()
	controls.hide()

func current_scene() -> Dictionary:
	return chapters[chapter_index]["scenes"][scene_index]

func reset_story(start: int = 0) -> void:
	chapter_index = start
	scene_index = 0
	memories = 0
	answered = false
	ended = false
	outcome = ""
	ending = ""
	render_story()

func choose(index: int) -> bool:
	if not ready_to_play or ended or answered:
		return false
	var options: Array = current_scene()["options"]
	if index < 0 or index >= options.size():
		return false
	var option: Dictionary = options[index]
	answered = true
	outcome = option["result"]
	memories += int(option["delta"])
	render_story()
	return true

func advance() -> bool:
	if not ready_to_play:
		return false
	if ended:
		reset_story()
		return true
	if not answered:
		return false
	outcome = ""
	answered = false
	if chapter_index == chapters.size() - 1 and scene_index == 2:
		ended = true
		ending = AFFIRMING_END if memories >= 3 else TENTATIVE_END
	elif scene_index == 2:
		chapter_index += 1
		scene_index = 0
	else:
		scene_index += 1
	render_story()
	return true

func render_story() -> void:
	var tint: Color = PALETTE[chapter_index]
	stripe.color = tint
	chapter_line.add_theme_color_override("font_color", tint)
	objective_line.add_theme_color_override("font_color", tint)
	feedback.add_theme_color_override("font_color", tint)
	if ended:
		chapter_line.text = "ငယ်ဘဝ · ဧပြီ · သင်္ကြန်"
		title_line.text = "ပထမစာမျက်နှာမှာ ပြန်တွေ့မယ်"
		objective_line.text = "အတူရှိခဲ့တဲ့ အမှတ်တရတွေ · %d / 5" % memories
		dialogue.text = "လှေဦးခေါက်နေတဲ့ လှေက မင်းရဲ့ မစိုသေးတဲ့ အိတ်ကပ်ထဲ ရောက်သွားတယ်။ လှေသူငယ်ချင်းက စာရွက်ကို ဒူးပေါ်တင်ပြီး ပြန့်အောင် သပ်လိုက်တယ်။\n%s" % ending
		feedback.text = "လမ်းအဆုံးကနေ မင်း လက်လှမ်းပြတယ်။ ဒီတစ်ခါတော့ တစ်ယောက်က လက်ပြန်လှမ်းပြတဲ့အထိ တစ်ယောက်က စောင့်နေကြတယ်။"
		for button in choice_buttons:
			button.hide()
		next_button.text = "ဇွန်လကနေ ပြန်ကစားမယ်"
		next_button.disabled = false
		next_button.show()
		return
	var chapter: Dictionary = chapters[chapter_index]
	var entry: Dictionary = current_scene()
	chapter_line.text = "%02d / 05  ·  %s  ·  %s  ·  %s" % [chapter_index + 1, chapter["title"], chapter["season"], chapter["location"]]
	title_line.text = "%s  ·  %d / 3" % [entry["title"], scene_index + 1]
	objective_line.text = "လုပ်ရမှာ · %s" % entry["goal"]
	dialogue.text = entry["body"]
	feedback.text = "အတူရှိခဲ့တဲ့ အမှတ်တရတွေ · %d / 5" % memories
	if answered:
		feedback.text = "%s\nအတူရှိခဲ့တဲ့ အမှတ်တရတွေ · %d / 5" % [outcome, memories]
	var options: Array = entry["options"]
	for i in range(choice_buttons.size()):
		var button: Button = choice_buttons[i]
		button.visible = i < options.size()
		button.disabled = answered
		if button.visible:
			button.text = "%d   %s" % [i + 1, options[i]["label"]]
	next_button.visible = answered
	next_button.disabled = not answered
	if scene_index < 2:
		next_button.text = "နောက်ဇာတ်ကွက် · %s" % chapter["scenes"][scene_index + 1]["title"]
	elif chapter_index < chapters.size() - 1:
		next_button.text = "နောက်အခန်း · %s" % chapters[chapter_index + 1]["season"]
	else:
		next_button.text = "နှုတ်ဆက်စကား ဖတ်မယ်"

func _input(event: InputEvent) -> void:
	if not ready_to_play or not event is InputEventKey:
		return
	var key := event as InputEventKey
	if not key.pressed:
		return
	match key.keycode:
		KEY_1, KEY_KP_1, KEY_2, KEY_KP_2, KEY_ENTER, KEY_KP_ENTER, KEY_R:
			get_viewport().set_input_as_handled()
			if key.echo:
				return
			match key.keycode:
				KEY_1, KEY_KP_1:
					choose(0)
				KEY_2, KEY_KP_2:
					choose(1)
				KEY_ENTER, KEY_KP_ENTER:
					advance()
				KEY_R:
					reset_story()

func run_self_test() -> bool:
	reset_story()
	if not validate_campaign([]).is_empty() and validate_campaign(chapters).is_empty():
		if not test_route(true) or ending != AFFIRMING_END or memories != 5:
			return false
		if not advance() or ended or answered or chapter_index != 0 or scene_index != 0 or memories != 0 or not ending.is_empty():
			return false
		return test_route(false) and ending == TENTATIVE_END and memories == 0
	return false

func test_route(prefer_memory: bool) -> bool:
	var expected_memories: int = 0
	for c in range(5):
		for s in range(3):
			if chapter_index != c or scene_index != s or ended or answered or advance():
				return false
			var options: Array = current_scene()["options"]
			if choose(-1) or choose(options.size()):
				return false
			var selection: int = 0
			if options.size() == 2 and (int(options[1]["delta"]) > int(options[0]["delta"])) == prefer_memory:
				selection = 1
			expected_memories += int(options[selection]["delta"])
			if not choose(selection) or not answered or outcome != options[selection]["result"]:
				return false
			if choose(selection) or choose(1 - selection) or memories != expected_memories or outcome != options[selection]["result"]:
				return false
			if not advance():
				return false
	return ended and not choose(0)

func finish_test(passed: bool) -> void:
	print("SCHOOL_YEAR_STORY_TEST=%s" % ("PASS" if passed else "FAIL"))
	get_tree().quit(0 if passed else 1)
