extends Node
## Daily-life prototype entry point. Main installs this after the world settles.
## Use -- --daily-memory for in-memory saves or -- --daily-sandbox for separate test files.

const FONT: Font = preload("res://assets/fonts/NotoSansMyanmar-Variable.ttf")
const REACH: float = 1.35
const CHALKBOARD_ACTION: StringName = &"daily_read_chalkboard"
const SAVE_PATH: String = "user://nge_bawa_daily_prototype.cfg"
const SETTINGS_PATH: String = "user://nge_bawa_daily_language.cfg"
const STATIONS: Array[String] = ["gate", "classroom", "recess", "home"]
const HOME_ROUTE: Array[String] = ["classroom", "gate", "home"]
const SAMPLES: Array[Vector2] = [Vector2(0.0, -19.0), Vector2(1.4, -15.9), Vector2(3.0, -16.8)]
const PHASE_STATION: Dictionary = {
	"prepare": "home", "walk": "gate", "assembly": "gate", "class": "classroom",
	"recess": "recess", "return_home": "home", "sleep": "home", "complete": "home"
}
const COPY: Dictionary = {
	"en": {
		"story_prompt": "You packed a spare pencil, and recess comes later. What would you like to do for your friend?",
		"story_pencil": "Lend my spare pencil",
		"story_recess": "Sit together at recess",
		"story_memory_pencil": "Your friend wrote with the pencil in class and gave it back with a big smile. Helping felt really nice.",
		"story_memory_recess": "At recess, you sat side by side with your friend and laughed together. You can’t wait for school tomorrow.",
		"day": "Day %d", "settings": "Settings", "language": "Language", "english": "English", "myanmar": "မြန်မာ",
		"interact": "Interact (E)", "distance": "%s · %d m", "blocked": "A clear route could not be found in this schoolyard.",
		"save_error": "Could not save. You can keep playing.",
		"chalkboard_open": "Read chalkboard",
		"chalkboard_day_1": "Chalkboard · Day 1\nHandwriting practice: Write your name on the first line. Leave a space between each word.",
		"chalkboard_day_2": "Chalkboard · Day 2\nBefore recess: Put the worksheets in one pile and leave them on the teacher’s desk.",
		"home": "Home", "gate": "Greeting spot", "classroom": "Outdoor classroom", "recess_spot": "Friends at recess",
		"prepare": "At home, pack your school bag.", "prepare_second": "Put on your shoes. Your bag is ready.",
		"walk": "Walk to the greeting spot.", "assembly": "Join the morning greeting.",
		"class": "Go to the outdoor classroom for a quiz.",
		"recess": "Walk to your friends in the schoolyard.", "return_home": "Follow the stepping stones home.",
		"return_via_class": "Head past the classroom on your way home.", "return_via_gate": "Follow the stones to the greeting spot.",
		"class_second": "Help the teacher in the outdoor classroom.",
		"quiz_second": "The breeze keeps lifting the papers. What can hold them down?", "book": "A book", "paper": "Another sheet of paper",
		"second_right": "The book holds them in place. Thanks! Off to recess.", "second_help": "That one might fly away too. Let’s use a book. Off to recess!",
		"sleep": "You're home. Sleep to start Day 2.", "complete": "Day 2 is done. You're home for the evening.",
		"quiz": "Which one do you write with?", "pencil": "Pencil", "cup": "Cup",
		"quiz_right": "A pencil. Nice work! Time for recess.", "quiz_help": "We write with a pencil. Time for recess!",
		"friend_first": "Want to spin a top with us?", "friend_yes": "You spun a top with us yesterday! Want another go?",
		"friend_no": "We missed you yesterday. Want to try spinning a top today?",
		"practice": "Try the top", "leave": "Head home", "back": "Back", "spin": "Spin", "again": "Spin again",
		"toy_ready": "Set the pull strength, then spin.", "toy_spinning": "The top is spinning.", "toy_weak": "The top wobbled and stopped quickly.", "toy_steady": "The top spun steadily for a long time.", "toy_hard": "The top spun fast, then wobbled."
	},
	"my": {
		"story_prompt": "လွယ်အိတ်ထဲ ခဲတံအပို ထည့်လာတယ်၊ မုန့်စားဆင်းချိန်လည်း ရှိသေးတယ်။ သူငယ်ချင်းအတွက် ဘာလုပ်ပေးမလဲ။",
		"story_pencil": "ခဲတံအပို ငှားပေးမယ်",
		"story_recess": "အတူထိုင်ကြမယ်",
		"story_memory_pencil": "သူငယ်ချင်းက ခဲတံနဲ့ စာရေးပြီး ပြုံးပြုံးလေးနဲ့ ပြန်ပေးခဲ့တယ်။ ကူညီရတာ ပျော်စရာကောင်းတယ်နော်။",
		"story_memory_recess": "မုန့်စားဆင်းချိန်မှာ သူငယ်ချင်းနဲ့ ဘေးချင်းယှဉ်ထိုင်ပြီး အတူရယ်ခဲ့ကြတယ်။ မနက်ဖြန် ကျောင်းသွားဖို့ စောင့်မရတော့ဘူး။",
		"day": "%d ရက်မြောက်", "settings": "ဆက်တင်", "language": "ဘာသာစကား", "english": "English", "myanmar": "မြန်မာ",
		"interact": "လုပ်ဆောင်မယ် (E)", "distance": "%s · %d မီတာ", "blocked": "ဒီကျောင်းဝင်းမှာ သွားလို့ရတဲ့ လမ်းကြောင်း မတွေ့ပါ။",
		"save_error": "သိမ်းလို့မရပါ။ ဆက်ကစားလို့ရပါတယ်။",
		"chalkboard_open": "သင်ပုန်းဖတ်မယ်",
		"chalkboard_day_1": "သင်ပုန်း · ပထမနေ့\nလက်ရေးလေ့ကျင့်ခန်း။ ပထမစာကြောင်းမှာ ကိုယ့်နာမည်ကို ရေးပါ။ စကားလုံးတစ်လုံးနဲ့ တစ်လုံးကြားမှာ နေရာခြားပါ။",
		"chalkboard_day_2": "သင်ပုန်း · ဒုတိယနေ့\nမုန့်စားမဆင်းခင် လေ့ကျင့်ခန်းစာရွက်တွေကို တစ်ထပ်တည်း စုပြီး ဆရာမရဲ့ စားပွဲပေါ်မှာ ထားပါ။",
		"home": "အိမ်", "gate": "နှုတ်ဆက်ရာ", "classroom": "အပြင်ဘက်စာသင်ခန်း", "recess_spot": "မုန့်စားဆင်းချိန်က သူငယ်ချင်းတွေ",
		"prepare": "အိမ်မှာ ကျောင်းလွယ်အိတ် ပြင်ပါ။", "prepare_second": "ဖိနပ်စီးပါ။ လွယ်အိတ် ပြင်ပြီးပြီ။",
		"walk": "နှုတ်ဆက်ရာကို လျှောက်သွားပါ။", "assembly": "မနက်ခင်း နှုတ်ဆက်တာမှာ ပါဝင်ပါ။",
		"class": "မေးခွန်းဖြေဖို့ အပြင်ဘက်စာသင်ခန်းကို သွားပါ။",
		"recess": "ကျောင်းဝင်းထဲက သူငယ်ချင်းတွေဆီ သွားပါ။", "return_home": "ကျောက်တုံးလေးတွေ ချထားတဲ့လမ်းအတိုင်း အိမ်ပြန်ပါ။",
		"return_via_class": "စာသင်ခန်းရှေ့က ဖြတ်ပြီး အိမ်ပြန်ပါ။", "return_via_gate": "ကျောက်တုံးလေးတွေ ချထားတဲ့လမ်းအတိုင်း နှုတ်ဆက်ရာဆီ သွားပါ။",
		"class_second": "အပြင်ဘက်စာသင်ခန်းမှာ ဆရာမကို ကူပေးပါ။",
		"quiz_second": "လေတိုက်လို့ စာရွက်တွေ လန်နေတယ်။ ဘာနဲ့ ဖိထားရင် ကောင်းမလဲ။", "book": "စာအုပ်", "paper": "နောက်ထပ် စာရွက်တစ်ရွက်",
		"second_right": "စာအုပ်နဲ့ ဖိထားတော့ မလန်တော့ဘူး။ ကျေးဇူးနော်။ မုန့်စားဆင်းလို့ ရပြီ။", "second_help": "အဲဒီစာရွက်လည်း လွင့်သွားနိုင်တယ်။ စာအုပ်နဲ့ ဖိထားရအောင်။ မုန့်စားဆင်းလို့ ရပြီ။",
		"sleep": "အိမ်ရောက်ပြီ။ ဒုတိယနေ့ စဖို့ အိပ်ပါ။", "complete": "ဒုတိယနေ့ ပြီးပြီ။ ညနေ အိမ်ပြန်ရောက်ပြီ။",
		"quiz": "ဘယ်ဟာနဲ့ စာရေးလဲ။", "pencil": "ခဲတံ", "cup": "ခွက်",
		"quiz_right": "ခဲတံနဲ့ ရေးတယ်။ တော်တယ်။ မုန့်စားဆင်းချိန် ရောက်ပြီ။", "quiz_help": "ခဲတံနဲ့ စာရေးတယ်။ မုန့်စားဆင်းကြမယ်။",
		"friend_first": "ငါတို့နဲ့ ဂျင်လှည့်မလား။", "friend_yes": "မနေ့က ငါတို့နဲ့ ဂျင်လှည့်ခဲ့တယ်နော်။ ထပ်လှည့်မလား။",
		"friend_no": "မနေ့က အတူမကစားဖြစ်ဘူးနော်။ ဒီနေ့ ဂျင်စမ်းလှည့်မလား။",
		"practice": "ဂျင်စမ်းလှည့်မယ်", "leave": "အိမ်ပြန်မယ်", "back": "ပြန်မယ်", "spin": "လှည့်မယ်", "again": "ထပ်လှည့်မယ်",
		"toy_ready": "ဆွဲအားကို ချိန်ပြီး ဂျင်လှည့်ပါ။", "toy_spinning": "ဂျင် လည်နေတယ်။", "toy_weak": "ဂျင် ယိမ်းပြီး ခဏလေးနဲ့ ရပ်သွားတယ်။", "toy_steady": "ဂျင် မယိမ်းဘဲ ကြာကြာလည်တယ်။", "toy_hard": "ဂျင် အစမှာ မြန်မြန်လည်ပြီး နောက်တော့ ယိမ်းလာတယ်။"
	}
}

var day: int = 1
var phase: String = "prepare"
var language: String = "en"
var day1_spun: bool = false
var anchors: Dictionary = {}
var markers: Dictionary = {}
var route_ready: bool = false

var _player: CharacterBody3D
var _light: StorybookEnvironment
var _props: Node3D
var _exclude: Array[RID] = []
var _body_check: CapsuleShape3D = CapsuleShape3D.new()
var _memory: bool = false
var _sandbox: bool = false
var _school_day_story: bool = false
var _day1_story_choice: String = ""
var _write_failed: bool = false
var _settings_failed: bool = false
var _settings_open: bool = false
var _panel: String = ""
var _feedback: String = ""
var _home_step: int = 0
var _hud: VBoxContainer
var _status: Label
var _prompt: Label
var _distance: Label
var _warning: Label
var _settings: Button
var _language_label: Label
var _english: Button
var _myanmar: Button
var _language_row: HBoxContainer
var _interact: Button
var _chalkboard_button: Button
var _chalkboard_card: PanelContainer
var _daily_card_style: StyleBoxFlat
var _daily_header: HBoxContainer
var _compact_layout_active := false
var _original_status_flags: int
var _original_distance_flags: int
var _original_settings_flags: int
var _original_settings_width: float
var _original_status_wrap: TextServer.AutowrapMode
var _original_distance_wrap: TextServer.AutowrapMode
var _compact_walking_hud := "--compact-walking-hud" in OS.get_cmdline_user_args()
var _owns_chalkboard_action: bool = false
var _first: Button
var _second: Button
var _toy: SpinBoard
var _strength: HSlider
var _toy_speed: float = 0.0
var _toy_time: float = 0.0
var _toy_duration: float = 1.0
var _toy_result: String = "toy_steady"
var _toy_played: bool = false
var _spin_audio: AudioStreamPlayer
var _spin_cues: Dictionary = {}
var _spin_fade: Tween
var _spin_pending: AudioStream


class SpinBoard extends Control:
	var angle: float = 0.0
	var drift_x: float = 0.0
	var trail_result: String = ""
	var trail_remaining: float = 0.0
	var trail_wobble_time: float = 0.0

	func clear_trail() -> void:
		trail_result = ""
		trail_remaining = 0.0
		trail_wobble_time = 0.0
		queue_redraw()

	func _draw_trail(hub: Vector2, radius: float) -> void:
		if trail_remaining <= 0.0:
			return
		var ink := Color(0.97, 0.86, 0.69, 0.52 * minf(1.0, trail_remaining / 0.15))
		var x_near: float = radius * 1.20 + 6.0
		var x_far: float = minf(x_near + 54.0, minf(hub.x, size.x - hub.x) - 4.0)
		match trail_result:
			"toy_weak":
				if x_far - x_near < 16.0:
					return
				for index in range(6):
					var t: float = float(index) / 5.0
					draw_circle(hub + Vector2(-lerpf(x_far, x_near, t), 7.0 - 11.0 * sin(t * PI)), lerpf(0.9, 1.6, t), ink, true, -1.0, true)
			"toy_steady":
				var ring: float = minf(radius * 1.22, hub.y - 2.0)
				if ring > radius + 1.0:
					draw_arc(hub, ring, 0.0, TAU, 48, ink, 1.6, true)
			"toy_hard":
				if trail_wobble_time <= 0.0 or x_far - x_near < 24.0:
					return
				ink.a *= minf(1.0, trail_wobble_time / 0.2)
				var points := PackedVector2Array()
				for index in range(49):
					var t: float = float(index) / 48.0
					var spin: float = t * TAU * 2.0
					var cx: float = lerpf(x_near + 8.0, x_far - 8.0, t)
					points.append(hub + Vector2(cx + 7.0 * cos(spin), (6.0 + 4.0 * t) * sin(spin)))
				draw_polyline(points, ink, 1.6, true)

	func _draw() -> void:
		draw_rect(Rect2(Vector2.ZERO, size), Color("705442"))
		var hub: Vector2 = size * 0.5
		var radius: float = minf(size.y * 0.39, size.x * 0.2)
		draw_circle(hub, radius * 1.18, Color("947759"), true, -1.0, true)
		hub.x += drift_x
		_draw_trail(hub, radius)
		draw_circle(hub, radius, Color("462f28"), true, -1.0, true)
		draw_circle(hub, radius * 0.91, Color("b87c4b"), true, -1.0, true)
		draw_circle(hub, radius * 0.65, Color("cf9b64"), true, -1.0, true)
		for index in range(6):
			var direction: Vector2 = Vector2.from_angle(angle + TAU * float(index) / 6.0)
			var ink: Color = Color("f3cd91") if index == 0 else Color("754830")
			draw_line(hub + direction * radius * 0.38, hub + direction * radius * 0.87, ink, 3.0, true)
		draw_circle(hub, radius * 0.19, Color("78523b"), true, -1.0, true)


func setup(player: CharacterBody3D, lighting: StorybookEnvironment) -> void:
	_player = player
	_light = lighting
	_exclude.append(player.get_rid())
	_body_check.radius = 0.42
	_body_check.height = 1.65
	var args: PackedStringArray = OS.get_cmdline_user_args()
	_memory = "--daily-memory" in args
	_sandbox = "--daily-sandbox" in args
	_school_day_story = "--school-day-story" in args
	if _memory and "--daily-spin-audio" in args:
		_setup_spin_audio()
	_load_state()
	_build_ui()
	_props = Node3D.new()
	_props.name = "DailyStations"
	player.get_parent().add_child(_props)
	route_ready = _find_route()
	if route_ready:
		_bind_chalkboard_key()
		_build_stations()
		var initial: Vector3 = anchors[_station()]
		player.global_position = initial + Vector3.UP * 0.2
		player.velocity = Vector3.ZERO
		player.reset_physics_interpolation()
		if phase == "return_home":
			_home_step = 2 # Loaded saves already start at the home anchor.
	_refresh()


func _setup_spin_audio() -> void:
	_spin_cues = {
		"toy_weak": load("res://assets/spin_audio_trial/ENV05_gyin_weak_scrape.wav") as AudioStream,
		"toy_steady": load("res://assets/spin_audio_trial/ENV05_gyin_steady_hum.wav") as AudioStream,
		"toy_hard": load("res://assets/spin_audio_trial/ENV05_gyin_toohard_rattle.wav") as AudioStream,
	}
	_spin_audio = AudioStreamPlayer.new()
	_spin_audio.name = "SpinAudioPreview"
	_spin_audio.max_polyphony = 1
	add_child(_spin_audio)
	if DisplayServer.get_name() != "headless":
		get_window().title = "Nge Bawa - Spin Sound Preview"


func _spin_audio_can_play() -> bool:
	return DisplayServer.get_name() == "headless" or get_window().has_focus()


func _start_spin_audio() -> void:
	if _spin_audio == null or not _spin_audio_can_play():
		return
	var cue := _spin_cues.get(_toy_result) as AudioStream
	if cue == null:
		return
	if _spin_audio.playing and _spin_fade == null:
		_cancel_spin_audio()
	if _spin_fade != null:
		_spin_pending = cue
	else:
		_play_spin_cue(cue)


func _play_spin_cue(cue: AudioStream) -> void:
	_spin_audio.stop()
	_spin_audio.volume_db = 0.0
	_spin_audio.stream = cue
	_spin_audio.play()


func _cancel_spin_audio() -> void:
	_spin_pending = null
	if _spin_audio == null or _spin_fade != null or not _spin_audio.playing:
		return
	_spin_fade = create_tween()
	_spin_fade.set_pause_mode(Tween.TWEEN_PAUSE_PROCESS)
	_spin_fade.set_ignore_time_scale(true)
	_spin_fade.tween_property(_spin_audio, "volume_db", -60.0, 0.060)
	_spin_fade.tween_callback(_finish_spin_fade)


func _finish_spin_fade() -> void:
	_spin_audio.stop()
	_spin_fade = null
	var cue := _spin_pending
	_spin_pending = null
	if cue != null and _panel == "toy" and _toy_time > 0.0 and _spin_audio_can_play():
		_play_spin_cue(cue)


func _stop_spin_audio_now() -> void:
	_spin_pending = null
	if _spin_fade != null:
		_spin_fade.kill()
		_spin_fade = null
	if is_instance_valid(_spin_audio):
		_spin_audio.stop()


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_FOCUS_OUT:
		_stop_spin_audio_now()


func _exit_tree() -> void:
	_stop_spin_audio_now()
	if _owns_chalkboard_action:
		InputMap.erase_action(CHALKBOARD_ACTION)
	if is_instance_valid(_props) and not _props.is_queued_for_deletion():
		_props.queue_free()


func _floor(point: Vector2) -> Vector3:
	var top: Vector3 = Vector3(point.x, 3.0, point.y)
	var ray: PhysicsRayQueryParameters3D = PhysicsRayQueryParameters3D.create(top, top - Vector3.UP * 5.0, _player.collision_mask, _exclude)
	var hit: Dictionary = _player.get_world_3d().direct_space_state.intersect_ray(ray)
	if hit.is_empty():
		return Vector3.INF
	var normal: Vector3 = hit["normal"]
	var position: Vector3 = hit["position"]
	if normal.y < 0.85 or absf(position.y) > 1.0:
		return Vector3.INF
	return position


func _footing(point: Vector3) -> bool:
	for direction: Vector2 in [Vector2.LEFT, Vector2.RIGHT, Vector2.UP, Vector2.DOWN]:
		var sample: Vector3 = _floor(Vector2(point.x, point.z) + direction * 0.33)
		if not sample.is_finite() or absf(sample.y - point.y) > 0.13:
			return false
	return true


func _clearance(point: Vector3) -> PhysicsShapeQueryParameters3D:
	var query: PhysicsShapeQueryParameters3D = PhysicsShapeQueryParameters3D.new()
	query.shape = _body_check
	query.transform = Transform3D(Basis.IDENTITY, point + Vector3.UP * 0.96)
	query.collision_mask = _player.collision_mask
	query.exclude = _exclude
	return query


func _stand(point: Vector2) -> Vector3:
	var floor_point: Vector3 = _floor(point)
	if not floor_point.is_finite() or not _footing(floor_point):
		return Vector3.INF
	if not _player.get_world_3d().direct_space_state.intersect_shape(_clearance(floor_point), 1).is_empty():
		return Vector3.INF
	return floor_point


func _path_clear(start: Vector3, finish: Vector3) -> bool:
	var space: PhysicsDirectSpaceState3D = _player.get_world_3d().direct_space_state
	var steps: int = maxi(1, ceili(start.distance_to(finish) / 0.4))
	var previous: Vector3 = start
	for index in range(1, steps + 1):
		var sample: Vector3 = start.lerp(finish, float(index) / float(steps))
		var next: Vector3 = _stand(Vector2(sample.x, sample.z))
		if not next.is_finite() or absf(next.y - previous.y) > 0.14:
			return false
		var query: PhysicsShapeQueryParameters3D = _clearance(previous)
		query.motion = next - previous
		var fractions: PackedFloat32Array = space.cast_motion(query)
		if fractions.is_empty() or fractions[0] < 0.999:
			return false
		previous = next
	return true


func _candidates(center: Vector2) -> Array[Vector3]:
	var found: Array[Vector3] = []
	var first: Vector3 = _stand(center)
	if first.is_finite():
		found.append(first)
	for radius: float in [0.65, 1.25, 2.0, 2.8]:
		for index in range(8):
			var point: Vector3 = _stand(center + Vector2.from_angle(TAU * float(index) / 8.0) * radius)
			if point.is_finite():
				found.append(point)
	return found


func _separate(point: Vector3, used: Array[Vector3]) -> bool:
	for other: Vector3 in used:
		if point.distance_to(other) < 1.7:
			return false
	return true


func _find_route() -> bool:
	var gates: Array[Vector3] = _candidates(SAMPLES[0])
	var rooms: Array[Vector3] = _candidates(SAMPLES[1])
	var greens: Array[Vector3] = _candidates(SAMPLES[2])
	for gate: Vector3 in gates:
		var homes: Array[Vector3] = []
		for offset: Vector2 in [Vector2(-2.7, 0.0), Vector2(2.7, 0.0), Vector2(0.0, -2.7), Vector2(0.0, 2.7)]:
			var point: Vector3 = _stand(Vector2(gate.x, gate.z) + offset)
			if point.is_finite() and _path_clear(gate, point):
				homes.append(point)
		if homes.is_empty():
			continue
		for room: Vector3 in rooms:
			if not _separate(room, [gate]) or not _path_clear(gate, room):
				continue
			for green: Vector3 in greens:
				if not _separate(green, [gate, room]) or not _path_clear(room, green):
					continue
				for home: Vector3 in homes:
					if _separate(home, [room, green]):
						anchors = {"gate": gate, "classroom": room, "recess": green, "home": home}
						return true
	return false


func _box(parent: Node3D, position: Vector3, dimensions: Vector3, color: Color) -> void:
	var visual: MeshInstance3D = MeshInstance3D.new()
	var mesh: BoxMesh = BoxMesh.new()
	mesh.size = dimensions
	var material: StandardMaterial3D = StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 0.9
	visual.mesh = mesh
	visual.material_override = material
	parent.add_child(visual)
	visual.position = position


func _build_stations() -> void:
	var home: Vector3 = anchors["home"]
	var gate: Vector3 = anchors["gate"]
	var room: Vector3 = anchors["classroom"]
	var green: Vector3 = anchors["recess"]
	for station: String in STATIONS:
		var root: Node3D = Node3D.new()
		root.name = station.capitalize().replace(" ", "") + "Marker"
		_props.add_child(root)
		root.position = anchors[station]
		var sign: Label3D = Label3D.new()
		sign.name = "Sign"
		sign.font = FONT
		sign.font_size = 37
		sign.outline_size = 9
		sign.pixel_size = 0.0045
		sign.billboard = BaseMaterial3D.BILLBOARD_ENABLED
		sign.position.y = 1.8
		root.add_child(sign)
		_box(root, Vector3(0.0, 0.025, 0.0), Vector3(0.75, 0.05, 0.75), Color("edbb72"))
		markers[station] = sign
	var shell: Node3D = Node3D.new()
	shell.name = "HomeRoom"
	_props.add_child(shell)
	shell.position = home
	shell.rotation.y = atan2(gate.x - home.x, gate.z - home.z)
	_box(shell, Vector3(0.0, 0.025, -0.35), Vector3(1.7, 0.05, 1.35), Color("cc9e75"))
	_box(shell, Vector3(0.0, 0.65, -1.0), Vector3(1.7, 1.3, 0.12), Color("ddb294"))
	_box(shell, Vector3(-0.8, 0.4, -0.55), Vector3(0.12, 0.8, 0.9), Color("ddb294"))
	_box(shell, Vector3(0.42, 0.18, -0.56), Vector3(0.55, 0.31, 0.74), Color("90ada2"))
	var desk: Node3D = Node3D.new()
	desk.name = "OpenClassroomDesk"
	_props.add_child(desk)
	desk.position = room
	desk.rotation.y = atan2(gate.x - room.x, gate.z - room.z)
	_box(desk, Vector3(0.0, 0.4, -0.65), Vector3(0.78, 0.09, 0.43), Color("ae7957"))
	_box(desk, Vector3(0.0, 0.2, -0.65), Vector3(0.6, 0.4, 0.25), Color("795641"))
	_box(desk, Vector3(0.12, 0.46, -0.65), Vector3(0.23, 0.035, 0.2), Color("f1ddac"))
	_box(desk, Vector3(0.0, 0.82, -0.84), Vector3(0.07, 0.76, 0.07), Color("795641"))
	_box(desk, Vector3(0.0, 1.17, -0.82), Vector3(1.08, 0.60, 0.09), Color("ae7957"))
	_box(desk, Vector3(0.0, 1.17, -0.77), Vector3(0.98, 0.50, 0.025), Color("314c40"))
	_box(desk, Vector3(-0.21, 1.25, -0.752), Vector3(0.39, 0.018, 0.012), Color("eee5cd"))
	_box(desk, Vector3(-0.27, 1.15, -0.752), Vector3(0.27, 0.018, 0.012), Color("eee5cd"))
	var friends: Node3D = Node3D.new()
	friends.name = "RecessFriends"
	_props.add_child(friends)
	friends.position = green
	friends.rotation.y = atan2(room.x - green.x, room.z - green.z)
	for side: float in [-1.0, 1.0]:
		var x: float = side * 0.53
		var shirt: Color = Color("70998b") if side < 0.0 else Color("c88773")
		_box(friends, Vector3(x, 0.29, -0.55), Vector3(0.28, 0.55, 0.23), Color("514e63"))
		_box(friends, Vector3(x, 0.64, -0.55), Vector3(0.34, 0.42, 0.27), shirt)
		_box(friends, Vector3(x, 0.98, -0.55), Vector3(0.27, 0.28, 0.24), Color("ba8462"))
		_box(friends, Vector3(x, 1.13, -0.56), Vector3(0.29, 0.1, 0.26), Color("46352f"))
	var path: Array[Vector3] = [home, gate, room, green]
	for segment in range(path.size() - 1):
		var length: float = path[segment].distance_to(path[segment + 1])
		var steps: int = maxi(1, floori(length / 0.6))
		for index in range(1, steps):
			var between: Vector3 = path[segment].lerp(path[segment + 1], float(index) / float(steps))
			var ground: Vector3 = _floor(Vector2(between.x, between.z))
			if ground.is_finite():
				_box(_props, ground + Vector3.UP * 0.018, Vector3(0.23, 0.032, 0.21), Color("d5bd96"))


func _file(path: String) -> String:
	return "user://" + path.get_file().get_basename() + "_sandbox.cfg" if _sandbox else path


func _load_state() -> void:
	if _memory:
		return
	var preferences: ConfigFile = ConfigFile.new()
	if preferences.load(_file(SETTINGS_PATH)) == OK:
		var stored_language: String = str(preferences.get_value("settings", "language", "en"))
		if COPY.has(stored_language):
			language = stored_language
	var progress: ConfigFile = ConfigFile.new()
	if progress.load(_file(SAVE_PATH)) != OK:
		return
	day = clampi(int(progress.get_value("progress", "day", 1)), 1, 2)
	day1_spun = bool(progress.get_value("progress", "day1_spun", false))
	var stored_phase: String = str(progress.get_value("progress", "phase", "prepare"))
	if PHASE_STATION.has(stored_phase) and not (day == 1 and stored_phase == "complete") and not (day == 2 and stored_phase == "sleep"):
		phase = stored_phase
	var stored_story_choice: String = str(progress.get_value("progress", "day1_story_choice", ""))
	if day == 1 and stored_story_choice in ["story_pencil", "story_recess"]:
		_day1_story_choice = stored_story_choice


func _save_progress() -> void:
	if _memory:
		return
	var progress: ConfigFile = ConfigFile.new()
	progress.set_value("progress", "day", day)
	progress.set_value("progress", "phase", phase)
	progress.set_value("progress", "day1_spun", day1_spun)
	if day == 1 and not _day1_story_choice.is_empty():
		progress.set_value("progress", "day1_story_choice", _day1_story_choice)
	_write_failed = progress.save(_file(SAVE_PATH)) != OK


func set_language(code: String) -> void:
	if not COPY.has(code):
		return
	language = code
	if not _memory:
		var preferences: ConfigFile = ConfigFile.new()
		preferences.set_value("settings", "language", language)
		_settings_failed = preferences.save(_file(SETTINGS_PATH)) != OK
	_refresh()


func _text(id: String) -> String:
	var locale: Dictionary = COPY[language]
	return str(locale.get(id, ""))


func _station() -> String:
	return str(PHASE_STATION[phase])


func _station_text(station: String) -> String:
	return _text("recess_spot" if station == "recess" else station)


func get_prompt() -> String:
	if not route_ready:
		return _text("blocked")
	match _panel:
		"story":
			return _text("story_prompt")
		"chalkboard":
			return _text("chalkboard_day_2" if day == 2 else "chalkboard_day_1")
		"quiz":
			return _text("quiz_second" if day == 2 else "quiz")
		"friend":
			if day == 1:
				return _text("friend_first")
			return _text("friend_yes" if day1_spun else "friend_no")
		"toy":
			if _toy_time > 0.0:
				return _text("toy_spinning")
			return _text(_toy_result if _toy_played else "toy_ready")
	if phase == "prepare" and day == 2:
		return _text("prepare_second")
	if phase == "class" and day == 2:
		return _text("class_second")
	if phase == "return_home" and _home_step < 2:
		return _text("return_via_class" if _home_step == 0 else "return_via_gate")
	if _school_day_story and day == 1 and phase == "sleep" and not _day1_story_choice.is_empty():
		var memory_key: String = "story_memory_pencil" if _day1_story_choice == "story_pencil" else "story_memory_recess"
		return _text(memory_key) + "\n" + _text("sleep")
	return _text(phase)


func _guide_station() -> String:
	return HOME_ROUTE[_home_step] if phase == "return_home" else _station()


func _near_return_station(station: String, radius: float) -> bool:
	var target: Vector3 = anchors[station]
	var offset: Vector3 = _player.global_position - target
	return absf(offset.y) < 1.1 and Vector2(offset.x, offset.z).length() <= radius


func _update_return_guide() -> bool:
	if phase != "return_home" or _home_step == 2:
		return false
	var next_step: int = _home_step
	if _near_return_station("gate", 1.55) or _near_return_station("home", REACH):
		next_step = 2
	elif _home_step == 0 and _near_return_station("classroom", 1.55):
		next_step = 1
	if next_step == _home_step:
		return false
	_home_step = next_step
	return true


func can_interact() -> bool:
	return route_ready and phase != "complete" and _panel.is_empty() and _at_station()


func _at_station() -> bool:
	var target: Vector3 = anchors[_station()]
	var offset: Vector3 = _player.global_position - target
	return absf(offset.y) < 1.1 and Vector2(offset.x, offset.z).length() <= REACH


func interact() -> bool:
	if not can_interact():
		return false
	match phase:
		"prepare":
			_advance("walk")
		"walk":
			_advance("assembly")
		"assembly":
			if _school_day_story and day == 1 and _day1_story_choice.is_empty():
				_panel = "story"
			else:
				_advance("class")
		"class":
			_panel = "quiz"
		"recess":
			_feedback = ""
			_panel = "friend"
		"return_home":
			_advance("sleep" if day == 1 else "complete")
		"sleep":
			day = 2
			_day1_story_choice = ""
			_advance("prepare")
	_refresh()
	return true


func choose(choice: String) -> bool:
	match _panel:
		"story":
			if choice not in ["story_pencil", "story_recess"]:
				return false
			_day1_story_choice = choice
			_advance("class")
		"chalkboard":
			if choice != "back":
				return false
			_panel = ""
		"quiz":
			if choice != "pencil" and choice != "cup":
				return false
			if day == 2:
				_advance("recess", "second_right" if choice == "pencil" else "second_help")
			else:
				_advance("recess", "quiz_right" if choice == "pencil" else "quiz_help")
		"friend":
			if choice == "practice":
				_panel = "toy"
				_toy_time = 0.0
				_toy_played = false
				_toy.angle = 0.0
				_toy.drift_x = 0.0
				_toy.clear_trail()
				_strength.value = 0.45
			elif choice == "leave":
				_advance("return_home")
			else:
				return false
		"toy":
			if choice == "back":
				_toy_time = 0.0
				_toy.drift_x = 0.0
				_toy.clear_trail()
				_cancel_spin_audio()
				_panel = "friend"
			elif choice == "spin" and _toy_time <= 0.0:
				var pull: float = _strength.value
				if pull < 0.325:
					_toy_result = "toy_weak"
					_toy_duration = 1.2
					_toy_speed = 12.0
				elif pull < 0.675:
					_toy_result = "toy_steady"
					_toy_duration = 2.8
					_toy_speed = 20.0
				else:
					_toy_result = "toy_hard"
					_toy_duration = 1.65
					_toy_speed = 29.0
				_toy_time = _toy_duration
				_toy.angle = 0.0
				_toy.drift_x = 0.0
				_toy.trail_result = _toy_result
				_toy.trail_remaining = _toy_time
				_toy.trail_wobble_time = 0.0
				_toy.queue_redraw()
				_toy_played = true
				_start_spin_audio()
				if day == 1 and not day1_spun:
					day1_spun = true
					_save_progress()
			else:
				return false
		_:
			return false
	_refresh()
	return true


func _advance(next: String, feedback: String = "") -> void:
	phase = next
	if next == "return_home":
		_home_step = 0
	_feedback = feedback
	_panel = ""
	_save_progress()


func _bind_chalkboard_key() -> void:
	if InputMap.has_action(CHALKBOARD_ACTION):
		return
	for action: StringName in InputMap.get_actions():
		for binding: InputEvent in InputMap.action_get_events(action):
			if binding is InputEventKey and (binding.keycode == KEY_B or binding.physical_keycode == KEY_B or binding.key_label == KEY_B):
				return
	var binding: InputEventKey = InputEventKey.new()
	binding.keycode = KEY_B
	InputMap.add_action(CHALKBOARD_ACTION)
	InputMap.action_add_event(CHALKBOARD_ACTION, binding)
	_owns_chalkboard_action = true


func _near_chalkboard() -> bool:
	return route_ready and phase in ["class", "recess"] and _near_return_station("classroom", REACH)


func _open_chalkboard() -> void:
	if _panel.is_empty() and _near_chalkboard():
		_panel = "chalkboard"
		_refresh()


## The raw movement overlay runs before GUI. Give visible controls first claim
## on a new finger without interrupting any movement finger already in use.
func owns_hud_touch(viewport_position: Vector2) -> bool:
	if not route_ready:
		return false
	for control: Control in [_settings, _english, _myanmar, _interact, _chalkboard_button, _first, _second, _strength]:
		if control != null and control.is_visible_in_tree():
			var local_point: Vector2 = control.get_global_transform_with_canvas().affine_inverse() * viewport_position
			if Rect2(Vector2.ZERO, control.size).has_point(local_point):
				return true
	return false


func _input(event: InputEvent) -> void:
	if _panel == "chalkboard" and event.is_action_pressed(&"ui_cancel"):
		get_viewport().set_input_as_handled()
		choose("back")
		return
	if _owns_chalkboard_action and _panel.is_empty() and event.is_action_pressed(CHALKBOARD_ACTION) and _near_chalkboard():
		get_viewport().set_input_as_handled()
		_open_chalkboard()
		return
	if event is InputEventKey and event.pressed and not event.echo:
		var key: Key = event.physical_keycode if event.physical_keycode != KEY_NONE else event.keycode
		if key == KEY_E:
			get_viewport().set_input_as_handled()
			interact()
		elif key == KEY_SPACE and _panel == "toy":
			get_viewport().set_input_as_handled()
			choose("spin")


func _process(delta: float) -> void:
	if not route_ready:
		return
	if _update_return_guide():
		_refresh()
	if not _panel.is_empty() and not (_near_chalkboard() if _panel == "chalkboard" else _at_station()):
		if _panel == "toy":
			_toy.drift_x = 0.0
			_toy.clear_trail()
			_cancel_spin_audio()
		_panel = ""
		_toy_time = 0.0
		_refresh()
	if _toy_time > 0.0:
		var step: float = minf(delta, _toy_time)
		_toy.angle = fposmod(_toy.angle + _toy_speed * step * (_toy_time - step * 0.5) / _toy_duration, TAU)
		_toy_time = maxf(0.0, _toy_time - step)
		var elapsed: float = _toy_duration - _toy_time
		var amplitude: float = 6.0 if _toy_result == "toy_weak" else (8.0 if _toy_result == "toy_hard" else 0.0)
		var wobble_time: float = maxf(0.0, elapsed - (0.45 if _toy_result == "toy_hard" else 0.0))
		var ramp: float = minf(1.0, wobble_time / 0.2) * minf(1.0, _toy_time / 0.15)
		_toy.drift_x = amplitude * ramp * sin(TAU * 3.0 * wobble_time)
		if _toy_time == 0.0:
			_toy.clear_trail()
			_refresh()
		else:
			_toy.trail_remaining = _toy_time
			_toy.trail_wobble_time = wobble_time
			_toy.queue_redraw()
	_update_proximity()


func _build_ui() -> void:
	var layer: CanvasLayer = CanvasLayer.new()
	layer.layer = 20
	add_child(layer)
	var outer: MarginContainer = MarginContainer.new()
	outer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(outer)
	outer.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	for edge: String in ["left", "right", "top"]:
		outer.add_theme_constant_override("margin_" + edge, 8)
	var card: PanelContainer = PanelContainer.new()
	_chalkboard_card = card
	card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var style: StyleBoxFlat = StyleBoxFlat.new()
	style.bg_color = Color(0.12, 0.10, 0.085, 0.94)
	style.set_corner_radius_all(10)
	style.content_margin_left = 9.0
	style.content_margin_right = 9.0
	style.content_margin_top = 5.0
	style.content_margin_bottom = 7.0
	_daily_card_style = style
	card.add_theme_stylebox_override("panel", style)
	outer.add_child(card)
	var palette: Theme = Theme.new()
	palette.default_font = FONT
	palette.default_font_size = 14
	card.theme = palette
	_hud = VBoxContainer.new()
	_hud.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hud.add_theme_constant_override("separation", 3)
	card.add_child(_hud)
	var header: HBoxContainer = HBoxContainer.new()
	_daily_header = header
	_hud.add_child(header)
	_status = _label(header)
	_status.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_settings = _button(header)
	_settings.pressed.connect(_toggle_settings)
	_language_row = HBoxContainer.new()
	_hud.add_child(_language_row)
	_language_label = _label(_language_row)
	_language_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_english = _button(_language_row)
	_english.pressed.connect(set_language.bind("en"))
	_myanmar = _button(_language_row)
	_myanmar.pressed.connect(set_language.bind("my"))
	_prompt = _label(_hud)
	_distance = _label(_hud)
	_original_status_flags = _status.size_flags_horizontal
	_original_distance_flags = _distance.size_flags_horizontal
	_original_settings_flags = _settings.size_flags_horizontal
	_original_settings_width = _settings.custom_minimum_size.x
	_original_status_wrap = _status.autowrap_mode
	_original_distance_wrap = _distance.autowrap_mode
	_warning = _label(_hud)
	_toy = SpinBoard.new()
	_toy.custom_minimum_size.y = 74.0
	_toy.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hud.add_child(_toy)
	_strength = HSlider.new()
	_strength.min_value = 0.0
	_strength.max_value = 1.0
	_strength.step = 0.05
	_strength.value = 0.45
	_strength.custom_minimum_size.y = 30.0
	_hud.add_child(_strength)
	var actions: HBoxContainer = HBoxContainer.new()
	_hud.add_child(actions)
	_interact = _button(actions)
	_interact.pressed.connect(interact)
	_chalkboard_button = _button(actions)
	_chalkboard_button.pressed.connect(_open_chalkboard)
	_first = _button(actions)
	_first.pressed.connect(_primary)
	_second = _button(actions)
	_second.pressed.connect(_secondary)


func _label(parent: Control) -> Label:
	var label: Label = Label.new()
	label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.add_theme_color_override("font_color", Color("fff1d8"))
	parent.add_child(label)
	return label


func _button(parent: Control) -> Button:
	var button: Button = Button.new()
	button.custom_minimum_size = Vector2(44.0, 44.0)
	button.text_overrun_behavior = TextServer.OVERRUN_TRIM_ELLIPSIS
	button.focus_mode = Control.FOCUS_NONE
	button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	parent.add_child(button)
	return button


func _toggle_settings() -> void:
	_settings_open = not _settings_open
	_refresh()


func _primary() -> void:
	match _panel:
		"story": choose("story_pencil")
		"quiz": choose("pencil")
		"friend": choose("practice")
		"toy": choose("spin")


func _secondary() -> void:
	match _panel:
		"story": choose("story_recess")
		"quiz": choose("cup")
		"friend": choose("leave")
		"toy", "chalkboard": choose("back")


func _refresh() -> void:
	if not is_instance_valid(_hud):
		return
	_status.text = _text("day") % day
	_settings.text = _text("settings")
	_language_row.visible = _settings_open
	_language_label.text = _text("language")
	_english.text = _text("english")
	_myanmar.text = _text("myanmar")
	_english.disabled = language == "en" and not _settings_failed
	_myanmar.disabled = language == "my" and not _settings_failed
	_interact.text = _text("interact")
	_chalkboard_button.text = _text("chalkboard_open") + (" (B)" if _owns_chalkboard_action else "")
	_chalkboard_card.mouse_filter = Control.MOUSE_FILTER_STOP if _panel == "chalkboard" else Control.MOUSE_FILTER_IGNORE
	_prompt.text = get_prompt()
	_warning.text = _text("save_error") if _write_failed or _settings_failed else _text(_feedback)
	_warning.visible = not _warning.text.is_empty()
	_first.visible = not _panel.is_empty() and _panel != "chalkboard"
	_second.visible = not _panel.is_empty()
	_first.disabled = _panel == "toy" and _toy_time > 0.0
	_toy.visible = _panel == "toy"
	_strength.visible = _toy.visible
	_strength.editable = _toy_time <= 0.0
	_strength.tooltip_text = _text("toy_ready")
	match _panel:
		"story":
			_first.text = _text("story_pencil")
			_second.text = _text("story_recess")
		"quiz":
			_first.text = _text("book" if day == 2 else "pencil")
			_second.text = _text("paper" if day == 2 else "cup")
		"friend":
			_first.text = _text("practice")
			_second.text = _text("leave")
		"toy":
			_first.text = _text("again" if _toy_played else "spin")
			_second.text = _text("back")
		"chalkboard":
			_second.text = _text("back")
	for station: String in STATIONS:
		if markers.has(station):
			var marker: Label3D = markers[station]
			marker.text = _station_text(station)
			marker.visible = phase != "complete" and station == _guide_station()
	if phase in ["return_home", "sleep", "complete"]:
		_light.set_phase(StorybookEnvironment.Phase.GOLDEN_HOUR, true)
	elif phase == "recess":
		_light.set_phase(StorybookEnvironment.Phase.AFTERNOON, true)
	else:
		_light.set_phase(StorybookEnvironment.Phase.MORNING, true)
	_update_proximity()


func _layout_walking_card(compact: bool) -> void:
	if _compact_layout_active == compact:
		return
	_compact_layout_active = compact
	var parent: Control = _daily_header if compact else _hud
	_distance.reparent(parent)
	parent.move_child(_distance, 1 if compact else _prompt.get_index() + 1)
	_status.autowrap_mode = TextServer.AUTOWRAP_OFF if compact else _original_status_wrap
	_distance.autowrap_mode = TextServer.AUTOWRAP_OFF if compact else _original_distance_wrap
	_status.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN if compact else _original_status_flags
	_distance.size_flags_horizontal = Control.SIZE_EXPAND_FILL if compact else _original_distance_flags
	_settings.size_flags_horizontal = Control.SIZE_SHRINK_END if compact else _original_settings_flags
	_settings.custom_minimum_size.x = 110.0 if compact else _original_settings_width

func _header_text_fits() -> bool:
	var measured := 40.0 + 110.0
	for label: Label in [_status, _distance]:
		var font := label.get_theme_font("font")
		measured += font.get_string_size(label.text, HORIZONTAL_ALIGNMENT_LEFT, -1, label.get_theme_font_size("font_size")).x
	return measured <= get_viewport().get_visible_rect().size.x

func _update_proximity() -> void:
	_chalkboard_button.visible = _panel.is_empty() and _near_chalkboard()
	# Keep controls fixed; reveal more of the outdoor prop while approaching it.
	var board_approach := _chalkboard_button.visible and not _settings_open and get_viewport().get_visible_rect().size.y <= 420.0
	var card_alpha := 0.72 if board_approach else 0.94
	if not is_equal_approx(_daily_card_style.bg_color.a, card_alpha):
		var tint := _daily_card_style.bg_color
		tint.a = card_alpha
		_daily_card_style.bg_color = tint
	_distance.visible = route_ready and phase != "complete" and _panel.is_empty()
	if _distance.visible:
		var guide: String = _guide_station()
		var target: Vector3 = anchors[guide]
		var offset: Vector3 = _player.global_position - target
		_distance.text = _text("distance") % [_station_text(guide), ceili(Vector2(offset.x, offset.z).length())]
	var compact := _compact_walking_hud and get_viewport().get_visible_rect().size.x >= 500.0 and _distance.visible and _header_text_fits() and _panel.is_empty() and not _settings_open and phase in ["walk", "class", "recess", "return_home"]
	_layout_walking_card(compact)
	if _compact_walking_hud:
		_warning.visible = not _warning.text.is_empty() and (not compact or _write_failed or _settings_failed)
	_interact.visible = _panel.is_empty() and (not compact or can_interact())
	_interact.disabled = not can_interact()
