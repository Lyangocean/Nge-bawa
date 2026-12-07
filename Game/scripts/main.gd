extends Node3D
## Bootstraps the schoolyard test scene in the style kit's "Endless Golden Afternoon" look:
## storybook lighting, toon-converted Blender world, the student, bottle caps and the
## toybox HUD. The 3D world renders inside a SubViewport so "Pixel Sunlight" (Option A)
## can be toggled with P while the HUD stays crisp.
##
## Run with `-- --verify` (headless) to print a pass/fail report and quit, or
## `-- --screenshot out.png [--phase N] [--pixel] [--glide] [--front --face N] [--sky [yaw]] [--sprint]
## [--at X Z YAW] [--touch]` to save a frame.

const ENV_SCENE: PackedScene = preload("res://assets/art/schoolyard_env.glb")
const PLAYER_SCRIPT: Script = preload("res://scripts/player.gd")
const DITHER_SHADER: Shader = preload("res://shaders/pixel_dither_post.gdshader")

## Blender (x, y, z) -> Godot (x, z, -y). Same conversion as the web prototype.
static func from_blender(bx: float, by: float, bz: float = 0.0) -> Vector3:
	return Vector3(bx, bz, -by)

const SPAWN_BLENDER := Vector3(-2.2, 13.8, 0.0) # School quad, matches web prototype
const PIXEL_TARGET_HEIGHT := 360  ## Option A renders the world at ~640x360
const AUTO_PIXEL_FPS := 50.0  ## "auto" switches Pixel Sunlight on below this (low-end phones)

var world: Node3D
var player: CharacterBody3D
var storybook: StorybookEnvironment
var hud: ToyboxHud
var toon: ToonMaterials
var collider_count: int = 0
var caps_placed: int = 0
var grass: GrassTufts
var pixel_mode: bool = false
var touch: TouchControls
## Frames per second measured by the Pixel Sunlight "auto" probe (-1 = not measured).
var auto_pixel_fps: float = -1.0
## `--verify` checks that failed; the run exits 1 if any did (CI-friendly).
var verify_failures: PackedStringArray = []

var _container: SubViewportContainer
var _viewport: SubViewport


func _ready() -> void:
	_build_viewport()
	storybook = StorybookEnvironment.new()
	storybook.name = "StorybookEnvironment"
	_viewport.add_child(storybook)

	world = ENV_SCENE.instantiate()
	world.name = "SchoolyardWorld"
	_viewport.add_child(world)
	toon = ToonMaterials.new()
	toon.apply(world)
	storybook.lamp_materials = toon.emissive
	collider_count = _add_static_colliders(world)

	player = CharacterBody3D.new()
	player.name = "Player"
	player.set_script(PLAYER_SCRIPT)
	_viewport.add_child(player)
	player.global_position = from_blender(SPAWN_BLENDER.x, SPAWN_BLENDER.y, SPAWN_BLENDER.z) + Vector3.UP * 0.5
	player.reset_physics_interpolation()
	storybook.follow_target = player

	hud = ToyboxHud.new()
	add_child(hud)
	storybook.phase_changed.connect(func(_p: StorybookEnvironment.Phase, n: String) -> void: hud.set_phase_name(n))
	hud.pixel_toggle_pressed.connect(toggle_pixel_setting)
	if TouchControls.should_show():
		touch = TouchControls.new()
		add_child(touch)
		hud.set_hint(ToyboxHud.TOUCH_HINT, 12.0)
	# Pixel Sunlight from the save: "on"/"off" as the player chose, "auto" starts off and
	# turns on by itself if a phone can't hold the frame rate (decision 3: low-end default).
	set_pixel_mode(GameSave.pixel_mode() == "on")

	await get_tree().physics_frame
	await get_tree().physics_frame
	grass = GrassTufts.new()
	grass.name = "GrassTufts"
	_viewport.add_child(grass)
	grass.build(world, player.get_world_3d().direct_space_state)
	caps_placed = _scatter_bottle_caps()

	var args := OS.get_cmdline_user_args()
	if GameSave.pixel_mode() == "auto" and (OS.has_feature("mobile") or "--auto-pixel-probe" in args):
		_auto_pixel_probe()
	var shot_idx := args.find("--screenshot")
	if shot_idx != -1 and shot_idx + 1 < args.size():
		await _take_screenshot(args, args[shot_idx + 1])
		return
	if "--verify" in args:
		await _verify()
	var play_idx := args.find("--playtest")
	if play_idx != -1:
		var driver := PlaytestDriver.new()
		driver.main = self
		driver.player = player
		if play_idx + 1 < args.size() and not args[play_idx + 1].begins_with("--"):
			driver.out_dir = args[play_idx + 1]
		add_child(driver)
		driver.run()


## A touch-panel laptop or a tablet without the "mobile" feature: bring the touch controls
## in on the first real touch, instead of covering a mouse-and-keyboard screen with them.
func _input(event: InputEvent) -> void:
	if touch == null and event is InputEventScreenTouch and DisplayServer.is_touchscreen_available():
		touch = TouchControls.new()
		add_child(touch)
		hud.set_hint(ToyboxHud.TOUCH_HINT, 12.0)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"next_phase"):
		storybook.advance_phase()
	elif event.is_action_pressed(&"toggle_pixel"):
		toggle_pixel_setting()


## The player's explicit choice (P key, gamepad Y or tapping the HUD tag): saved as on/off.
func toggle_pixel_setting() -> void:
	GameSave.set_pixel_mode("off" if pixel_mode else "on")
	set_pixel_mode(not pixel_mode)


## "auto": after the scene settles, measure the real frame rate for 4 s; a phone that
## can't hold AUTO_PIXEL_FPS switches to Pixel Sunlight (about a quarter of the pixels).
func _auto_pixel_probe() -> void:
	await get_tree().create_timer(3.0).timeout
	var frames := Engine.get_frames_drawn()
	var start := Time.get_ticks_usec()
	await get_tree().create_timer(4.0).timeout
	auto_pixel_fps = float(Engine.get_frames_drawn() - frames) / (float(Time.get_ticks_usec() - start) / 1e6)
	if GameSave.pixel_mode() == "auto" and auto_pixel_fps < AUTO_PIXEL_FPS and not pixel_mode:
		set_pixel_mode(true)


## Option A "Pixel Sunlight": low-res nearest-upscaled world + warm dither; HUD unchanged.
func set_pixel_mode(on: bool) -> void:
	pixel_mode = on
	var h := get_viewport().get_visible_rect().size.y
	_container.stretch_shrink = maxi(2, roundi(h / PIXEL_TARGET_HEIGHT)) if on else 1
	_container.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST if on else CanvasItem.TEXTURE_FILTER_LINEAR
	_viewport.msaa_3d = Viewport.MSAA_DISABLED if on else Viewport.MSAA_2X
	if on:
		var mat := ShaderMaterial.new()
		mat.shader = DITHER_SHADER
		_container.material = mat
	else:
		_container.material = null
	if hud:
		hud.set_pixel_state(GameSave.pixel_mode(), on)


func _build_viewport() -> void:
	var layer := CanvasLayer.new()
	layer.name = "WorldLayer"
	layer.layer = -1
	add_child(layer)
	_container = SubViewportContainer.new()
	_container.name = "WorldView"
	_container.stretch = true
	_container.set_anchors_preset(Control.PRESET_FULL_RECT)
	layer.add_child(_container)
	_viewport = SubViewport.new()
	_viewport.name = "World"
	_viewport.msaa_3d = Viewport.MSAA_2X
	_viewport.audio_listener_enable_3d = true
	_viewport.physics_object_picking = false
	_container.add_child(_viewport)


## One StaticBody for the whole world, built for phones:
##  * meshes whose vertices all sit on their AABB corners (most Blender blocks) -> BoxShape3D
##  * stairs, arches, decks, plinths, roofs and anything large -> faces merged into ONE concave shape
##  * small props (bikes, pots, stools) -> one convex hull each
##  * leaves, canopies, NPCs, wires, festoons and anything under 25 cm -> no collider
## Every shape is baked into world space, so no shape carries a scaled transform.
const NO_COLLIDE: PackedStringArray = ["foliage", "canopy", "leaf", "petal", "npc", "wire", "festoon",
	"pennant", "tuft", "pitch_", "kite", "paperboat"]
const CONCAVE_HINTS: PackedStringArray = ["stair", "arch", "deck", "plinth", "roof", "bleacher", "bridge",
	"floor", "ground", "lawn", "goal", "portico"]

var collider_stats: Dictionary[StringName, int] = {&"box": 0, &"convex": 0, &"concave_meshes": 0, &"skipped": 0,
	&"classmates": 0}

func _add_static_colliders(root: Node) -> int:
	var body := StaticBody3D.new()
	body.name = "WorldColliders"
	_viewport.add_child(body)
	var concave_faces := PackedVector3Array()
	for node: Node in root.find_children("*", "MeshInstance3D", true, false):
		var mi := node as MeshInstance3D
		if mi.mesh == null:
			continue
		var lname := mi.name.to_lower()
		var xf := mi.global_transform
		var local_box := mi.mesh.get_aabb()
		var world_box := xf * local_box
		var longest := maxf(world_box.size.x, maxf(world_box.size.y, world_box.size.z))
		if longest < 0.25 or _has_any(lname, NO_COLLIDE):
			collider_stats[&"skipped"] += 1
			continue
		if _is_axis_box(mi.mesh, local_box):
			var shape := BoxShape3D.new()
			var scale := xf.basis.get_scale().abs()
			shape.size = (local_box.size * scale).max(Vector3.ONE * 0.02)
			var cs := CollisionShape3D.new()
			cs.shape = shape
			cs.transform = Transform3D(xf.basis.orthonormalized(), xf * local_box.get_center())
			body.add_child(cs)
			collider_stats[&"box"] += 1
		elif longest > 3.0 or _has_any(lname, CONCAVE_HINTS):
			for v: Vector3 in mi.mesh.get_faces():
				concave_faces.append(xf * v)
			collider_stats[&"concave_meshes"] += 1
		else:
			var hull := mi.mesh.create_convex_shape(true, true)
			var pts := PackedVector3Array()
			for p: Vector3 in hull.points:
				pts.append(xf * p)
			var convex := ConvexPolygonShape3D.new()
			convex.points = pts
			var cs := CollisionShape3D.new()
			cs.shape = convex
			body.add_child(cs)
			collider_stats[&"convex"] += 1
	_add_classmate_colliders(root, body)
	_add_world_bounds(body)
	if not concave_faces.is_empty():
		var concave := ConcavePolygonShape3D.new()
		concave.set_faces(concave_faces)
		var cs := CollisionShape3D.new()
		cs.name = "MergedConcave"
		cs.shape = concave
		body.add_child(cs)
	return body.get_child_count()


## Classmates are dozens of tiny parts (head, sleeves, thanaka...), skipped above. Give each
## one a single upright cylinder around all its parts, so the student bumps into friends
## instead of walking through them.
func _add_classmate_colliders(root: Node, body: StaticBody3D) -> void:
	var boxes: Dictionary[String, AABB] = {}
	for node: Node in root.find_children("NPC_*", "MeshInstance3D", true, false):
		var mi := node as MeshInstance3D
		var parts := String(mi.name).split("_")
		if parts.size() < 3:
			continue
		var key := parts[1] if parts[1] != "2F" else parts[1] + parts[2]
		var box := mi.global_transform * mi.mesh.get_aabb()
		boxes[key] = boxes[key].merge(box) if boxes.has(key) else box
	for key: String in boxes:
		var box: AABB = boxes[key]
		var cyl := CylinderShape3D.new()
		cyl.radius = clampf(maxf(box.size.x, box.size.z) * 0.5, 0.18, 0.4)
		cyl.height = maxf(box.size.y, 0.5)
		var cs := CollisionShape3D.new()
		cs.name = "Classmate_" + key
		cs.shape = cyl
		cs.position = box.get_center()
		body.add_child(cs)
		collider_stats[&"classmates"] = collider_stats.get(&"classmates", 0) + 1


## Invisible fences just inside the edge of the ground, so nobody walks off the world.
## (The player also has a safety net: anything below KILL_Y is put back on safe ground.)
const WORLD_BOUNDS := Rect2(-72.0, -56.0, 129.5, 103.5)  # x -72..57.5, z -56..47.5

func _add_world_bounds(body: StaticBody3D) -> void:
	var r := WORLD_BOUNDS
	var h := 30.0
	var walls: Array[Array] = [
		[Vector3(r.position.x - 0.5, h * 0.5, r.get_center().y), Vector3(1.0, h, r.size.y + 2.0)],
		[Vector3(r.end.x + 0.5, h * 0.5, r.get_center().y), Vector3(1.0, h, r.size.y + 2.0)],
		[Vector3(r.get_center().x, h * 0.5, r.position.y - 0.5), Vector3(r.size.x + 2.0, h, 1.0)],
		[Vector3(r.get_center().x, h * 0.5, r.end.y + 0.5), Vector3(r.size.x + 2.0, h, 1.0)],
	]
	for w: Array in walls:
		var box := BoxShape3D.new()
		box.size = w[1]
		var cs := CollisionShape3D.new()
		cs.name = "WorldBound"
		cs.shape = box
		cs.position = w[0]
		body.add_child(cs)


## True when every vertex sits on a corner of the mesh's own AABB (an unrotated block).
static func _is_axis_box(mesh: Mesh, box: AABB) -> bool:
	var eps := 0.002
	for s: int in mesh.get_surface_count():
		var verts := mesh.surface_get_arrays(s)[Mesh.ARRAY_VERTEX] as PackedVector3Array
		if verts.size() > 24:
			return false
		for v: Vector3 in verts:
			var rel := v - box.position
			for a: int in 3:
				if absf(rel[a]) > eps and absf(rel[a] - box.size[a]) > eps:
					return false
	return true


## A loose trail of bottle caps leading away from the spawn, each dropped onto the
## real floor with a raycast (skipped if the floor isn't near spawn height).
func _scatter_bottle_caps() -> int:
	var space := player.get_world_3d().direct_space_state
	var origin := player.global_position
	var placed := 0
	var offsets: Array[Vector2] = [
		Vector2(0.0, 3.0), Vector2(1.2, 5.0), Vector2(-0.8, 7.0), Vector2(0.6, 9.0),
		Vector2(3.5, 4.0), Vector2(-3.5, 4.5), Vector2(5.0, 7.5), Vector2(-5.5, 8.0),
	]
	for i: int in offsets.size():
		if Scrapbook.is_found(&"bottle_cap", i):
			continue  # already in the Biscuit Tin from an earlier visit
		var o := offsets[i]
		var from := origin + Vector3(o.x, 3.0, o.y)
		var query := PhysicsRayQueryParameters3D.create(from, from + Vector3.DOWN * 8.0)
		query.exclude = [player.get_rid()]
		var hit := space.intersect_ray(query)
		if hit.is_empty() or absf((hit.position as Vector3).y - origin.y) > 1.5:
			continue
		var cap := BottleCap.new()
		cap.name = "BottleCap%d" % i
		cap.color = Palette.CAP_COLORS[i % Palette.CAP_COLORS.size()]
		cap.cap_id = i
		_viewport.add_child(cap)
		cap.global_position = hit.position
		placed += 1
	return placed


func _take_screenshot(args: PackedStringArray, out_path: String) -> void:
	var at_idx := args.find("--at")  # --at X Z YAW: stand somewhere else, camera yaw in radians
	if at_idx != -1 and at_idx + 3 < args.size():
		player.global_position = Vector3(float(args[at_idx + 1]), 3.0, float(args[at_idx + 2]))
		player.reset_physics_interpolation()
		player.set("_cam_yaw", float(args[at_idx + 3]))
	var phase_idx := args.find("--phase")
	if phase_idx != -1 and phase_idx + 1 < args.size():
		storybook.set_phase(int(args[phase_idx + 1]) as StorybookEnvironment.Phase, true)
	if "--pixel" in args:
		set_pixel_mode(true)
	if "--sky" in args:
		player.set("_cam_pitch", 0.3)  # look up over the rooftops at the clouds
		player.set("_cam_yaw", float(args[args.find("--sky") + 1]) if args.find("--sky") + 1 < args.size() and args[args.find("--sky") + 1].is_valid_float() else PI)
	if "--front" in args:
		player.set("_cam_yaw", 0.0)  # camera in front, looking at the student's face
		player.set("_cam_pitch", -0.12)
		player.cam_distance = 2.2
		(player.cam_pivot.get_child(0) as SpringArm3D).spring_length = 2.2
	for i: int in 60: # land, and let shadows, sky, glow and animation settle (real time)
		await get_tree().physics_frame
	var face_idx := args.find("--face")
	if face_idx != -1 and face_idx + 1 < args.size():
		player.face.emote(int(args[face_idx + 1]) as FaceExpressionController.Face, 99.0)
	if "--sprint" in args:  # mid airplane-sprint: hitched pahso, wings out
		player.forced_sprint = true
		player.forced_input = Vector2(0, 1)
		for i: int in 34:
			await get_tree().physics_frame
	if "--glide" in args:
		player.forced_input = Vector2(0, -1)
		player.forced_jump = true
		for i: int in 34: # past the top of the jump
			await get_tree().physics_frame
		player.forced_jump = false
		for i: int in 2:
			await get_tree().physics_frame
		player.forced_jump = true  # second press mid-air: parasol
		for i: int in 40:
			await get_tree().physics_frame
	for i: int in 4:
		await get_tree().process_frame
	get_viewport().get_texture().get_image().save_png(out_path)
	print("SCREENSHOT saved ", out_path)
	get_tree().quit()


func _verify() -> void:
	for i: int in 60: # let the student land on the courtyard floor
		await get_tree().physics_frame
	var start := player.global_position
	print("VERIFY landed_on_floor=", player.is_on_floor(), " y=", snappedf(start.y, 0.01))
	_check(player.is_on_floor(), "student lands on the courtyard floor")
	player.forced_input = Vector2(0, -1) # walk forward for 1 second
	for i: int in 60:
		await get_tree().physics_frame
	var anim: AnimationPlayer = player.get("anim_player")
	print("VERIFY walked_m=", snappedf(start.distance_to(player.global_position), 0.01),
		" anim_while_walking=", anim.current_animation if anim else "none")
	_check(start.distance_to(player.global_position) > 2.0, "walking 1 s covers more than 2 m")
	player.forced_input = Vector2.ZERO
	for i: int in 30:
		await get_tree().physics_frame

	# Jump, then press again mid-air to open the parasol, and measure the fall.
	var seen: Dictionary[String, bool] = {}
	var ground_y := player.global_position.y
	player.forced_jump = true
	var peak := ground_y
	for i: int in 24:
		await get_tree().physics_frame
		peak = maxf(peak, player.global_position.y)
		seen[anim.current_animation] = true
	player.forced_jump = false
	await get_tree().physics_frame
	player.forced_jump = true
	var glide_fall := 0.0
	for i: int in 30:
		await get_tree().physics_frame
		glide_fall = maxf(glide_fall, -player.velocity.y)
		seen[anim.current_animation] = true
	print("VERIFY jump_height_m=", snappedf(peak - ground_y, 0.01), " gliding=", player.get("gliding"),
		" glide_max_fall=", snappedf(glide_fall, 0.01))
	_check(peak - ground_y > 0.8, "jump rises more than 0.8 m")
	_check(glide_fall < 2.0, "the parasol slows the fall below 2 m/s")
	player.forced_jump = false
	for i: int in 90:
		await get_tree().physics_frame
		seen[anim.current_animation] = true
	print("VERIFY back_on_floor=", player.is_on_floor())
	_check(player.is_on_floor(), "back on the floor after the glide")

	# Sprint back toward the spawn: pahso hitch clip, hitched shape key, airplane arms.
	player.forced_sprint = true
	player.forced_input = Vector2(0, 1)
	var max_hitch := 0.0
	for i: int in 70:
		await get_tree().physics_frame
		seen[anim.current_animation] = true
		max_hitch = maxf(max_hitch, player.get("hitch"))
	var arms_weight: float = player.arms.airplane if player.arms else 0.0
	player.forced_sprint = false
	player.forced_input = Vector2.ZERO
	for i: int in 60:
		await get_tree().physics_frame
	var springs: SpringBoneSimulator3D = player.get("springs")
	print("VERIFY sprint_hitch_max=", snappedf(max_hitch, 0.01), " hitch_after_stop=", snappedf(player.get("hitch"), 0.01),
		" airplane_arms=", snappedf(arms_weight, 0.01))
	print("VERIFY clips_played=", ", ".join(PackedStringArray(seen.keys())))
	print("VERIFY spring_chains=", springs.setting_count if springs else 0)
	_check(max_hitch > 0.9 and float(player.get("hitch")) < 0.1, "sprinting hitches the longyi, stopping lets it down")
	_check(seen.size() >= 5, "at least 5 different clips play")
	_check(springs != null and springs.setting_count >= 4, "4 spring-bone chains")
	_print_verification()
	_check(caps_placed > 0 and Scrapbook.count(&"bottle_cap") > 0, "bottle caps placed and one collected")
	_check(grass.tuft_count > 0, "grass tufts placed")
	_check(InputMap.has_action(&"jump") and InputMap.has_action(&"toggle_pixel"), "named input actions loaded")
	if verify_failures.is_empty():
		print("VERIFY result=PASS")
	else:
		print("VERIFY result=FAIL (", verify_failures.size(), "): ", "; ".join(verify_failures))
	get_tree().quit(1 if not verify_failures.is_empty() else 0)


func _check(ok: bool, what: String) -> void:
	if not ok:
		verify_failures.append(what)
		push_error("VERIFY FAILED: " + what)


func _print_verification() -> void:
	var meshes := world.find_children("*", "MeshInstance3D", true, false).size()
	var anim: AnimationPlayer = player.get("anim_player")
	var anims: PackedStringArray = anim.get_animation_list() if anim else PackedStringArray()
	var face: FaceExpressionController = player.get("face")
	print("VERIFY engine=", Engine.get_version_info().string)
	print("VERIFY world_meshes=", meshes, " collision_shapes=", collider_count, " ", collider_stats)
	print("VERIFY toon_materials=", toon.converted, " kept_pbr=", toon.skipped, " lamps=", toon.emissive.size())
	print("VERIFY grass_tufts=", grass.tuft_count, " flowers=", grass.flower_count, " grass_chunks=", grass.get_child_count(),
		" clouds=", storybook.get_node("CloudRing/Clouds") != null)
	print("VERIFY face_overlay=", face.face_mesh != null, " overlay_mesh=", face.face_mesh.name if face.face_mesh else "none",
		" frame=", face.current_frame())
	print("VERIFY bottle_caps=", caps_placed, " collected=", Scrapbook.count(&"bottle_cap"), " tonemap_agx=",
		storybook.environment.tonemap_mode == Environment.TONE_MAPPER_AGX)
	print("VERIFY player_pos=", player.global_position, " on_floor=", player.is_on_floor())
	print("VERIFY animations=", ", ".join(anims))
	var font: Font = load("res://assets/fonts/NotoSansMyanmar-Variable.ttf")
	print("VERIFY burmese_font_has_glyphs=", font.has_char("မ".unicode_at(0)) and font.has_char("ျ".unicode_at(0)))
	var ts := TextServerManager.get_primary_interface()
	print("VERIFY text_server=", ts.get_name(), " complex_shaping=", ts.has_feature(TextServer.FEATURE_SHAPING))


static func _has_any(text: String, needles: PackedStringArray) -> bool:
	for n: String in needles:
		if text.contains(n):
			return true
	return false
