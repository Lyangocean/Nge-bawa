extends Node3D

const TITLE := "ခေါင်းလောင်းမြည်ပြီးတော့"
const GOAL := "မီးလင်းနေတဲ့ တံခါးဝမှာ ခဏရပ်ဖို့ သူငယ်ချင်းနှစ်ယောက်ကို အချက်ပြပါ။"
const OPENING := "ကစားစရာသေတ္တာ သော့ခတ်ထားတယ်။ အခန်းထဲက အလင်းရောင် စင်္ကြံပေါ် ကျနေတယ်။\nသူငယ်ချင်း (ဂျင်): ငါတို့သေတ္တာလေ။ ဆက်သွား။\nသူငယ်ချင်း (လှေ): ငါတို့ကို အချက်အရင်ပြဦး။"
const REPAIR := "အားလုံး တန့်သွားတယ်။ အထဲမှာ ဆရာမက ကျောင်းသားတစ်ယောက်ရဲ့ စာအုပ်ထဲ စုတ်နေတဲ့စာရွက်ကို ပြန့်အောင်ဖိပြီး အဖုံးအပိုတစ်ခု တပ်ပေးတယ်။"
const CHEST_TITLE := "မဖွင့်ရသေးတဲ့ သေတ္တာ"
const CHEST_BODY := "ဂျင်က သော့ခတ်ထားတဲ့ သေတ္တာဆီ လှမ်းထားတဲ့လက်ကို ပြန်ရုပ်လိုက်တယ်။ ဆရာမ မော့ကြည့်တယ်။\nဆရာမ — ဒီသေတ္တာထဲက ကစားစရာတွေ ဘယ်သူတို့ဟာလဲကွဲ့။\nဂျင် — ကြိုးဖွာနေတဲ့ ဂျင်လေးက ကျွန်တော့်ဟာပါ၊ ဆရာမ။ အဘိုးလုပ်ပေးထားတာ။ ကစားပြီးတော့ သေတ္တာထဲ ထည့်ခဲ့တာပါ။"
const CHEST_OPTIONS: Array[String] = ["1 · ညောင်ပင်နားမှာ လုပ်ခဲ့တာ အတူပြောမယ်", "2 · ပူဇော်ပွဲကျမှ သေတ္တာ ပြန်တောင်းမယ်"]
const CHEST_ENDINGS: Array[String] = [
	"မင်း — ညောင်မြစ်နားမှာ ကစားဖို့ စက္ကူလှေလေးနဲ့ အလှည့်မှတ်ခဲ့တာပါ၊ ဆရာမ။\nဂျင် — အလှည့်ကျ ကစားပြီးတော့ စက္ကူလှေလေးကို နှစ်ယောက်လုံး တစ်ပြိုင်နက် လှမ်းယူမိတာပါ။\nဆရာမ — အာစရိယပူဇော်ပွဲကျရင် ကစားစရာတွေ ဘယ်သူ့ဟာလဲ ဆရာမကို ကူခွဲပေးကြဦးနော်။",
	"မင်း — အာစရိယပူဇော်ပွဲကျရင် ဒီသေတ္တာ ပြန်တောင်းလို့ရမလား၊ ဆရာမ။\nဆရာမ — ရတာပေါ့။ ပွဲကျရင် ပြောကြနော်၊ ဆရာမ နားထောင်ပေးမယ်။\nစင်္ကြံဘက် လှည့်လိုက်တော့ ဂျင်က ‘ငါ့အကြောင်း ငါပဲ ပြောမယ်’ လို့ ပြောပြီး ရှေ့ကို နည်းနည်း လှမ်းသွားတယ်။",
]
const FINALE_TITLE := "မီးပုံးရောင်အောက်မှာ"
const FINALE_ROUTES: Array[String] = ["ပူဇော်ပွဲပြီးတော့ ကလေးတွေက ဘယ်ကစားစရာ ဘယ်သူ့ဟာလဲ ဆရာမကို ကူခွဲပေးကြတယ်။", "ပူဇော်ပွဲပြီးတော့ ဂျင်က သူ့ဂျင်ကို အဘိုးလုပ်ပေးထားတာလို့ ဆရာမကို ကိုယ်တိုင် ပြောပြတယ်။"]
const FINALE_HAND := Vector3(0.22, 0.56, 0.12)
const FONT = preload("res://assets/fonts/NotoSansMyanmar-Variable.ttf")
const VERANDA := Vector3(0.0, 0.5, -24.0)
const STEPS := Vector3(0.0, 0.0, -20.0)

var interaction_point := VERANDA
var verbal_fallback := true
var repaired := false
var lantern_inspected := false
var chest_started := false
var chest_choice := -1
var finale_started := false
var top_returned := false
var _finale_top: Node3D
var _inspected := false
var _storybook: StorybookEnvironment
var _previous_phase: StorybookEnvironment.Phase
var _friends: Array[Node3D] = []
var _friend_starts: Array[Vector3] = []
var _book: Node3D
var _torn: Node3D
var _flat: Node3D
var _cover: MeshInstance3D
var _hands: Array[MeshInstance3D] = []
var _pace := 0.0

func place(player: CharacterBody3D, world: Node3D, storybook: StorybookEnvironment, boat: Mesh, reduced_motion: bool) -> void:
	_storybook = storybook
	if is_instance_valid(_storybook):
		_previous_phase = _storybook.phase
		_storybook.set_phase(StorybookEnvironment.Phase.DUSK, reduced_motion)
	var floor_hit := _floor(player, VERANDA)
	if not floor_hit.is_empty():
		interaction_point = floor_hit["position"] + Vector3.UP * 0.45
	var door := world.find_child("MainDoor_FrameTop", true, false) as Node3D if world != null else null
	if door == null or floor_hit.is_empty():
		return
	verbal_fallback = false
	var floor_point: Vector3 = floor_hit["position"]
	var threshold := _group(self, "DoorwayVignette", Vector3(door.global_position.x, floor_point.y, door.global_position.z + 0.92))
	_build_lantern(threshold)
	_build_chest(threshold)
	_build_teacher(threshold)
	var gyin := _person(self, "Gyin", floor_point + Vector3(-0.86, 0, 0.38), Color("bd683f"), Color("513e6c"), 1.05)
	var hlae := _person(self, "Hlae", floor_point + Vector3(0.77, 0, 0.66), Color("bbd9cd"), Color("28584e"), 0.94)
	_friends.assign([gyin, hlae])
	for friend: Node3D in _friends:
		friend.rotation.y = PI
		_friend_starts.append(friend.position)
	_label(gyin, "ဂျင်", Vector3.UP * 1.48)
	_label(hlae, "လှေ", Vector3.UP * 1.34)
	if boat != null:
		var paper := _mesh(hlae, "PaperBoat", boat, Vector3(0.22, 0.68, 0.20), Color("fff2cf"))
		var material := paper.material_override as StandardMaterial3D
		material.cull_mode = BaseMaterial3D.CULL_DISABLED
		material.vertex_color_use_as_albedo = true
	var sign_hit := _floor(player, STEPS + Vector3.LEFT * 0.9)
	if not sign_hit.is_empty():
		var sign_point: Vector3 = sign_hit["position"]
		_box(self, "RoutePost", Vector3(0.07, 0.83, 0.07), sign_point + Vector3.UP * 0.415, Color("76523d"))
		_label(self, "မီးပုံးည · စင်္ကြံဘက်", sign_point + Vector3.UP * 0.96)
	set_process(not reduced_motion)

func _ready() -> void:
	set_process(false)

func _process(delta: float) -> void:
	_pace += delta * 2.5
	for i: int in range(_friends.size()):
		var stride := sin(_pace + i * 1.35)
		var friend := _friends[i]
		friend.position = _friend_starts[i] + Vector3(0, absf(stride) * 0.025, stride * 0.11)
		(friend.get_node("LeftFoot") as Node3D).position.z = stride * 0.07
		(friend.get_node("RightFoot") as Node3D).position.z = -stride * 0.07

func preview_position() -> Vector3:
	return interaction_point + Vector3(0, 0, 0.8)

func restore_phase() -> void:
	if is_instance_valid(_storybook):
		_storybook.set_phase(_previous_phase, true)
	_storybook = null

func objective() -> String:
	if finale_started:
		if top_returned:
			return "ဂျင်က သူ့ဂျင်လေး ပြန်ရပြီ။ စင်္ကြံမှာ မီးပုံးလေးတွေ လင်းနေတယ်။"
		return "စင်္ကြံမှာ အဘိုးလုပ်ပေးထားတဲ့ ဂျင်လေးကို ပြန်ပေးပါ။"
	if chest_started:
		return "ကစားစရာသေတ္တာအကြောင်း စကားကို တံခါးဝမှာ ပြန်ကြည့်လို့ရတယ်။"
	if repaired:
		return "ဆရာမ ပြင်ပေးတဲ့ စာအုပ်ကို တံခါးဝမှာ ကြည့်လို့ရတယ်။"
	if verbal_fallback:
		return GOAL
	return "လှေကားထစ်ကနေ မီးလင်းနေတဲ့ စင်္ကြံပေါ် တက်လာပါ။"

func story_text() -> String:
	if not repaired:
		var text := OPENING + "\n\n" + GOAL
		if verbal_fallback:
			text = "တံခါးဝ မြင်ကွင်းကို စကားနဲ့ ဆက်ပြောမယ်။\n\n" + text
		return text
	var text := REPAIR
	if _inspected:
		text += "\nစာရွက်က ပြန့်သွားပြီ။ အဖုံးစိမ်းလေးက စာရွက်တွေကို ကာပေးထားတယ်။"
	if lantern_inspected:
		text += "\nမီးပုံးအလင်းလေးက စင်္ကြံကြမ်းပြင်ပေါ် နွေးနွေးလေး ကျနေတယ်။"
	return text

func choose(choice: int) -> bool:
	if choice == 0:
		if repaired:
			_inspected = true
		else:
			_signal_friends()
		return true
	if choice == 1 and repaired and not lantern_inspected:
		lantern_inspected = true
		return true
	return false

func begin_chest() -> bool:
	if not repaired or chest_started:
		return false
	chest_started = true
	return true

func chest_text() -> String:
	if chest_choice == -1:
		return CHEST_BODY + "\n\nဆရာမကို ဘယ်လို ဖြေမလဲ။"
	return CHEST_ENDINGS[chest_choice]

func choose_chest(choice: int) -> bool:
	if not chest_started or chest_choice != -1 or choice not in [0, 1]:
		return false
	chest_choice = choice
	if choice == 1 and not _friends.is_empty():
		var gyin: Node3D = _friends[0]
		gyin.rotation.y = PI * 0.5
		gyin.position.x += 0.48
		gyin.reset_physics_interpolation()
	return true

func panel_title() -> String:
	if finale_started:
		return FINALE_TITLE
	return CHEST_TITLE if chest_started else TITLE

func begin_finale(make_top: Callable) -> bool:
	if chest_choice < 0 or finale_started:
		return false
	finale_started = true
	if verbal_fallback:
		return true
	var chest := get_node("DoorwayVignette/LockedToyChest") as Node3D
	var lid := chest.get_node("ClosedLid") as Node3D
	var hinge := Vector3(0, 0.43, -0.26)
	lid.rotation.x = -1.25
	lid.position = hinge + (lid.position - hinge).rotated(Vector3.RIGHT, lid.rotation.x)
	(chest.get_node("Padlock") as Node3D).hide()
	(chest.get_node("LockShackle") as Node3D).hide()
	(chest.get_node("ChestBody") as Node3D).hide()
	var wood := Color("91583a")
	_box(chest, "Tray", Vector3(0.77, 0.26, 0.48), Vector3.UP * 0.13, wood)
	for x: float in [-0.35, 0.35]:
		_box(chest, "Side", Vector3(0.07, 0.14, 0.48), Vector3(x, 0.33, 0), wood)
	_box(chest, "Back", Vector3(0.63, 0.14, 0.06), Vector3(0, 0.33, -0.21), wood)
	_box(chest, "Front", Vector3(0.63, 0.075, 0.06), Vector3(0, 0.2975, 0.21), wood)
	for part: Node in chest.get_children():
		if String(part.name).begins_with("MetalStrap") or (part is MeshInstance3D and part.position.z == 0.25):
			(part as Node3D).hide()
	_finale_top = make_top.call(chest, "GrandpasWoodenTop", Vector3(0.05, 0.26, 0.11), Color("ad6536")) as Node3D
	var coil := TorusMesh.new()
	coil.inner_radius = 0.026
	coil.outer_radius = 0.037
	_mesh(_finale_top, "WoundString", coil, Vector3(0, 0.092, 0), Color("e1c594"))
	var tail := _box(_finale_top, "LooseString", Vector3(0.012, 0.014, 0.078), Vector3(0.032, 0.083, 0.056), Color("e1c594"))
	tail.rotation.y = 0.35
	for angle: float in [-0.24, 0.0, 0.24]:
		var strand := _box(_finale_top, "FrayedEnd", Vector3(0.004, 0.005, 0.036), Vector3(0.048 + angle * 0.019, 0.083, 0.103), Color("eed7ad"))
		strand.rotation.y = 0.35 + angle
	var lanterns := _group(chest.get_parent() as Node3D, "TributeLanterns", Vector3(0, 0.0, 0.55))
	for x: float in [0.35, 0.91]:
		var shade := _box(lanterns, "PaperShade", Vector3(0.20, 0.26, 0.19), Vector3(x, 1.95, 0), Color("ffcf80"))
		var material := shade.material_override as StandardMaterial3D
		material.emission_enabled = true
		material.emission = Color("ffab53")
		for y: float in [1.81, 2.09]:
			_box(lanterns, "Trim", Vector3(0.23, 0.025, 0.22), Vector3(x, y, 0), Color("613b2a"))
		_box(lanterns, "Hanger", Vector3(0.018, 0.34, 0.018), Vector3(x, 2.26, 0), Color("7f5535"))
	return true

func finale_text() -> String:
	if top_returned:
		return "ဂျင် — ကျေးဇူးနော်။ အဘိုးလုပ်ပေးထားတဲ့ ဂျင်လေး ပြန်ရပြီ။\nဂျင်က ဖွာနေတဲ့ကြိုးကို သေချာပတ်လိုက်တယ်။ သုံးယောက်သား မီးပုံးရောင်အောက်မှာ ခဏရပ်နေကြတယ်။"
	return FINALE_ROUTES[chest_choice] + "\nဆရာမက စင်္ကြံမှာ သေတ္တာအဖုံး ဖွင့်လိုက်တယ်။\nဆရာမ — ရော့၊ အဘိုးလုပ်ပေးထားတဲ့ ကြိုးဖွာဖွာနဲ့ ဂျင်လေး။ ဂျင့်လက်ထဲ ပြန်ထည့်ပေးလိုက်ပါဦး။\nဂျင် — မီးပုံးလေးတွေ အတူကြည့်ကြမလား။"

func return_top() -> bool:
	if not finale_started or top_returned:
		return false
	top_returned = true
	if _finale_top != null:
		_finale_top.reparent(_friends[0], false)
		_finale_top.position = FINALE_HAND
		_finale_top.reset_physics_interpolation()
	return true

func _signal_friends() -> void:
	repaired = true
	set_process(false)
	for friend: Node3D in _friends:
		var direction := interaction_point + Vector3.BACK * 0.75 - friend.global_position
		friend.rotation.y = atan2(direction.x, direction.z)
		friend.position.y = _friend_starts[_friends.find(friend)].y
		(friend.get_node("LeftFoot") as Node3D).position.z = 0.0
		(friend.get_node("RightFoot") as Node3D).position.z = 0.0
	if _book == null:
		return
	_torn.hide()
	_flat.show()
	_cover.position = Vector3(-0.02, -0.012, 0.015)
	_cover.rotation = Vector3.ZERO
	for hand: MeshInstance3D in _hands:
		hand.position.y -= 0.14

func _floor(player: CharacterBody3D, point: Vector3) -> Dictionary:
	var query := PhysicsRayQueryParameters3D.create(point + Vector3.UP * 0.9, point + Vector3.DOWN * 1.25, player.collision_mask, [player.get_rid()])
	var hit := player.get_world_3d().direct_space_state.intersect_ray(query)
	if hit.is_empty():
		return {}
	var normal: Vector3 = hit["normal"]
	var found: Vector3 = hit["position"]
	if normal.y < 0.85 or absf(found.y - point.y) > 0.65:
		return {}
	return hit

func _build_lantern(parent: Node3D) -> void:
	var lantern := _group(parent, "VerandaLantern", Vector3(-0.80, 1.87, 0.05))
	var shade := _box(lantern, "GlowingPaper", Vector3(0.32, 0.42, 0.30), Vector3.ZERO, Color("ffd282"))
	var material := shade.material_override as StandardMaterial3D
	material.emission_enabled = true
	material.emission = Color("ff9f3e")
	material.emission_energy_multiplier = 1.7
	for y: float in [-0.23, 0.23]:
		_box(lantern, "WoodTrim", Vector3(0.38, 0.045, 0.35), Vector3(0, y, 0), Color("613b2a"))
	_box(lantern, "Hanger", Vector3(0.026, 0.50, 0.026), Vector3.UP * 0.48, Color("7f5535"))
	var lamp := OmniLight3D.new()
	lamp.name = "WarmPool"
	lamp.light_color = Color("ffc480")
	lamp.light_energy = 2.1
	lamp.omni_range = 4.1
	lamp.omni_attenuation = 1.5
	lantern.add_child(lamp)
	lamp.position = Vector3(0.25, -0.14, 0.32)

func _build_chest(parent: Node3D) -> void:
	var chest := _group(parent, "LockedToyChest", Vector3(-0.92, 0, 0.40))
	_box(chest, "ChestBody", Vector3(0.77, 0.40, 0.48), Vector3.UP * 0.20, Color("91583a"))
	_box(chest, "ClosedLid", Vector3(0.81, 0.10, 0.52), Vector3.UP * 0.43, Color("b47b4b"))
	for x: float in [-0.24, 0.24]:
		_box(chest, "MetalStrap", Vector3(0.055, 0.39, 0.022), Vector3(x, 0.24, 0.25), Color("584839"))
	var shackle := TorusMesh.new()
	shackle.inner_radius = 0.030
	shackle.outer_radius = 0.063
	_mesh(chest, "LockShackle", shackle, Vector3(0, 0.36, 0.285), Color("eac47a")).rotation.x = PI * 0.5
	_box(chest, "Padlock", Vector3(0.115, 0.087, 0.045), Vector3(0, 0.30, 0.285), Color("eac47a"))

func _build_teacher(parent: Node3D) -> void:
	var teacher := _person(parent, "Teacher", Vector3(0.39, 0, -0.32), Color("e4c5a0"), Color("6d4863"), 1.30)
	_box(teacher, "HairBun", Vector3(0.14, 0.13, 0.14), Vector3(0, 1.42, -0.14), Color("35282e"))
	_label(teacher, "ဆရာမ", Vector3.UP * 1.82)
	var desk := _group(parent, "RepairDesk", Vector3(0.38, 0, 0.11))
	_box(desk, "Tabletop", Vector3(0.95, 0.085, 0.52), Vector3.UP * 0.81, Color("ad754f"))
	for x: float in [-0.36, 0.36]:
		for z: float in [-0.18, 0.18]:
			_box(desk, "Leg", Vector3(0.075, 0.78, 0.075), Vector3(x, 0.39, z), Color("774d3d"))
	for i: int in range(2):
		var stack := _group(desk, "SchoolBook", Vector3(0.30, 0.87 + i * 0.075, -0.06))
		_box(stack, "PageEdges", Vector3(0.24, 0.057, 0.20), Vector3.ZERO, Color("ead7b2"))
		_box(stack, "Binding", Vector3(0.26, 0.022, 0.22), Vector3.UP * 0.036, Color("9c5057") if i == 0 else Color("4e7290"))
	_book = _group(desk, "RepairBook", Vector3(-0.14, 0.91, 0.10))
	_book.rotation.x = 0.28
	_box(_book, "LeftPage", Vector3(0.20, 0.034, 0.30), Vector3(-0.10, 0, 0), Color("fff1d4"))
	_torn = _group(_book, "TornPage", Vector3.ZERO)
	var curl := _box(_torn, "LiftedPaper", Vector3(0.17, 0.022, 0.25), Vector3(0.082, 0.077, -0.02), Color("fff1d4"))
	curl.rotation.z = 0.65
	var scrap := _box(_torn, "LooseCorner", Vector3(0.095, 0.019, 0.089), Vector3(0.16, 0.026, 0.128), Color("ffe2b2"))
	scrap.rotation.y = 0.40
	_flat = _group(_book, "FlattenedPage", Vector3.ZERO)
	_box(_flat, "MendedPaper", Vector3(0.20, 0.034, 0.30), Vector3(0.10, 0, 0), Color("fff1d4"))
	for z: float in [-0.076, -0.022, 0.032]:
		_box(_flat, "Ink", Vector3(0.105, 0.004, 0.009), Vector3(0.10, 0.019, z), Color("806c5d"))
	_flat.hide()
	_cover = _box(_book, "SpareGreenCover", Vector3(0.43, 0.028, 0.33), Vector3(-0.26, 0.047, -0.12), Color("347c69"))
	_cover.rotation.y = -0.38
	_cover.position.y = -0.045
	for x: float in [-0.28, 0.01]:
		_hands.append(_box(desk, "TeacherHand", Vector3(0.09, 0.09, 0.15), Vector3(x, 1.13, -0.02), Color("b47d60")))

func _person(parent: Node3D, label: String, at: Vector3, shirt: Color, longyi: Color, height_scale: float) -> Node3D:
	var person := _group(parent, label, at)
	person.scale = Vector3.ONE * height_scale
	var skin := Color("b98263")
	_box(person, "Longyi", Vector3(0.32, 0.44, 0.26), Vector3.UP * 0.31, longyi)
	_box(person, "Shirt", Vector3(0.39, 0.36, 0.27), Vector3.UP * 0.70, shirt)
	_box(person, "Face", Vector3(0.27, 0.28, 0.25), Vector3.UP * 1.01, skin)
	_box(person, "Hair", Vector3(0.29, 0.09, 0.27), Vector3.UP * 1.15, Color("35282e"))
	for side: float in [-1.0, 1.0]:
		_box(person, "Arm", Vector3(0.085, 0.29, 0.10), Vector3(side * 0.22, 0.65, 0.025), skin)
		_box(person, "LeftFoot" if side < 0.0 else "RightFoot", Vector3(0.11, 0.12, 0.18), Vector3(side * 0.09, 0.06, 0.0), Color("574336"))
		_box(person, "Eye", Vector3(0.031, 0.037, 0.009), Vector3(side * 0.064, 1.03, 0.129), Color("3e2c2a"))
	return person

func _label(parent: Node3D, text: String, at: Vector3) -> void:
	var label := Label3D.new()
	label.text = text
	label.font = FONT
	label.font_size = 36
	label.pixel_size = 0.006
	label.modulate = Color("ffe5ad")
	label.outline_modulate = Color("473735")
	label.outline_size = 9
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	parent.add_child(label)
	label.position = at

func _group(parent: Node3D, label: String, at: Vector3) -> Node3D:
	var node := Node3D.new()
	node.name = label
	parent.add_child(node)
	node.position = at
	return node

func _box(parent: Node3D, label: String, size: Vector3, at: Vector3, tint: Color) -> MeshInstance3D:
	var box := BoxMesh.new()
	box.size = size
	return _mesh(parent, label, box, at, tint)

func _mesh(parent: Node3D, label: String, geometry: Mesh, at: Vector3, tint: Color) -> MeshInstance3D:
	var instance := MeshInstance3D.new()
	instance.name = label
	instance.mesh = geometry
	var material := StandardMaterial3D.new()
	material.albedo_color = tint
	instance.material_override = material
	parent.add_child(instance, true)
	instance.position = at
	return instance
