extends CharacterBody3D
## The student: a bouncy, forgiving movement toy (style kit docs/03 tuning).
##
## Move (WASD / arrows / left stick / touch stick), sprint (Shift / RB; airplane arms above
## airplane_speed), jump (Space / A; coyote time + jump buffer + variable height). Jumping
## again mid-air opens a Pathein paper parasol that floats you down. Zero fall damage, ever.
## Right-drag, touch-drag on the right half, Q/E/R/F or the right stick orbit the camera.
##
## Physics and camera run every physics tick with physics interpolation on, so motion stays
## silky at any frame rate; squash/stretch, lean, face and arm poses are purely visual.

const STUDENT_SCENE: PackedScene = preload("res://assets/art/student.glb")

## The student fell out of the world and was put back on the last safe ground.
signal returned_to_safety

@export_group("Ground")
@export var walk_speed: float = 4.4        ## same as the web prototype
@export var sprint_speed: float = 7.2
@export var airplane_speed: float = 5.8    ## arms go out above this speed
@export var acceleration: float = 22.0
@export var deceleration: float = 26.0
@export var turn_speed: float = 12.0
## Tallest ledge the student walks straight up (stairs, kerbs, the veranda plinth).
@export var step_height: float = 0.34
@export_group("Air")
@export var jump_velocity: float = 5.2
@export var fall_gravity_scale: float = 1.45  ## snappier arcs on the way down
@export var jump_cut: float = 0.5             ## releasing Space early trims the rise
@export var coyote_time: float = 0.14
@export var jump_buffer: float = 0.14
@export var air_control: float = 0.65
@export var glide_gravity_scale: float = 0.18
@export var glide_max_fall: float = 1.5
@export var glide_speed: float = 6.0
@export_group("Camera")
@export var cam_distance: float = 4.8
@export var cam_height: float = 1.3
@export var cam_follow_sharpness: float = 12.0
@export var cam_stick_speed: float = 2.6   ## radians per second at full right-stick tilt

var anim_player: AnimationPlayer
var face: FaceExpressionController
var arms: ProceduralArmsModifier
var cam_pivot: Node3D
var model: Node3D
## Holds the model; carries facing yaw, forward lean, turn bank and squash/stretch.
var visual_root: Node3D
var gliding: bool = false
## Extra input added to the keyboard (used by touch controls and the --verify test).
var forced_input: Vector2 = Vector2.ZERO
var forced_jump: bool = false
var forced_sprint: bool = false
## 0..1 how far the pahso is hitched up (Blender shape key "Hitched"); visual only.
var hitch: float = 0.0
var springs: SpringBoneSimulator3D

var _gravity: float = ProjectSettings.get_setting("physics/3d/default_gravity")
var _cam_yaw: float = PI
var _cam_pitch: float = -0.3
var _orbiting: bool = false
var _coyote_left: float = 0.0
var _buffer_left: float = 0.0
var _jump_was_held: bool = false
var _jumping: bool = false
var _was_on_floor: bool = true
var _fall_speed: float = 0.0
var _idle_time: float = 0.0
var _facing: float = 0.0
var _yaw_rate: float = 0.0
var _squash: float = 1.0
var _squash_vel: float = 0.0
var _parasol: Node3D
## Sits on the hand but is re-aimed every frame so the parasol shaft stays upright.
var _parasol_upright: Node3D
var _dust: CPUParticles3D
var _look_target: Node3D
## Seconds left on a one-shot clip (jump start, landing, pahso hitch) before loops resume.
var _clip_lock: float = 0.0
var _airplane_was_on: bool = false
var _longyi: MeshInstance3D
var _hitch_shape: int = -1
## Visual-only height offset that hides the pop of a step-up; eased back to 0 in _process.
var _step_offset: float = 0.0
## Last spot the student stood on solid, level ground: where a fall out of the world returns to.
var _safe_position: Vector3 = Vector3.ZERO
var _safe_timer: float = 0.0
## Below this height the student has left the world: bring them back, no penalty.
const KILL_Y := -12.0


func _ready() -> void:
	# Capsule matches the Unity guide: height 1.28, radius 0.24, centre 0.64.
	var shape := CollisionShape3D.new()
	var capsule := CapsuleShape3D.new()
	capsule.height = 1.28
	capsule.radius = 0.24
	shape.shape = capsule
	shape.position.y = 0.64
	add_child(shape)
	floor_snap_length = 0.35
	floor_max_angle = deg_to_rad(50.0)

	visual_root = Node3D.new()
	visual_root.name = "VisualRoot"
	visual_root.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF  # posed in _process
	add_child(visual_root)
	model = STUDENT_SCENE.instantiate()
	visual_root.add_child(model)

	face = FaceExpressionController.new()
	face.name = "FaceExpressionController"
	add_child(face)
	face.setup(model)
	var toon := ToonMaterials.new()
	toon.apply(model, 0.5)  # characters keep a slightly brighter shadow side

	var skeleton := model.find_child("Skeleton3D", true, false) as Skeleton3D
	if skeleton:
		arms = ProceduralArmsModifier.new()
		arms.name = "ProceduralArms"
		skeleton.add_child(arms)
		_add_head_look(skeleton)
		_parasol = _build_parasol(skeleton)
		_add_spring_bones(skeleton)  # last, so it reacts to the final animated pose

	for n: Node in model.find_children("*", "AnimationPlayer", true, false):
		anim_player = n as AnimationPlayer
		break
	if anim_player:
		for clip: String in ["Student_Idle", "Student_WalkCycle", "Student_JumpAir", "Student_Glide"]:
			if anim_player.has_animation(clip):
				anim_player.get_animation(clip).loop_mode = Animation.LOOP_LINEAR
		_play("Student_Idle", 1.0)

	_longyi = model.find_child("Student_Longyi", true, false) as MeshInstance3D
	if _longyi:
		_hitch_shape = _longyi.find_blend_shape_by_name(&"Hitched")
	_dust = _build_dust()
	add_child(_dust)
	_build_camera()
	_safe_position = global_position


func _build_camera() -> void:
	cam_pivot = Node3D.new()
	cam_pivot.name = "CameraPivot"
	cam_pivot.top_level = true
	cam_pivot.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF  # moved in _process
	add_child(cam_pivot)
	var arm := SpringArm3D.new()
	arm.spring_length = cam_distance
	arm.margin = 0.2
	arm.add_excluded_object(get_rid())
	cam_pivot.add_child(arm)
	var cam := Camera3D.new()
	cam.fov = 55.0
	arm.add_child(cam)
	cam.current = true
	cam_pivot.global_position = global_position + Vector3.UP * cam_height


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.button_index == MOUSE_BUTTON_RIGHT:
		_orbiting = event.pressed
	elif event is InputEventMouseMotion and _orbiting:
		_cam_yaw -= event.relative.x * 0.006
		_cam_pitch = clampf(_cam_pitch - event.relative.y * 0.004, -1.1, 0.35)
	elif event is InputEventScreenDrag:
		_cam_yaw -= event.relative.x * 0.006


func _physics_process(delta: float) -> void:
	# Named actions (keyboard, gamepad and the on-screen touch stick all feed these).
	# get_vector applies a radial deadzone and caps diagonals at length 1.
	var input := Input.get_vector(&"move_left", &"move_right", &"move_forward", &"move_back") + forced_input
	var dir := Vector3(input.x, 0.0, input.y).rotated(Vector3.UP, _cam_yaw)
	if dir.length() > 1.0:
		dir = dir.normalized()
	var on_floor := is_on_floor()
	var jump_held := Input.is_action_pressed(&"jump") or forced_jump
	var jump_pressed := jump_held and not _jump_was_held
	_jump_was_held = jump_held

	# --- forgiving jump timing -----------------------------------------------------
	_coyote_left = coyote_time if on_floor else _coyote_left - delta
	_buffer_left = jump_buffer if jump_pressed else _buffer_left - delta
	if _buffer_left > 0.0 and _coyote_left > 0.0:
		_launch()
	elif jump_pressed and not on_floor and _coyote_left <= 0.0 and not _near_ground():
		_set_gliding(true)  # second press mid-air: open the parasol
	if gliding and (not jump_held or on_floor):
		_set_gliding(false)
	if _jumping and not jump_held and velocity.y > 0.0:
		velocity.y *= jump_cut  # variable jump height
		_jumping = false

	# --- horizontal movement ------------------------------------------------------------
	var sprinting := Input.is_action_pressed(&"sprint") or forced_sprint
	var target_speed := sprint_speed if sprinting else walk_speed
	if gliding:
		target_speed = glide_speed
	var target := dir * target_speed
	var horiz := Vector3(velocity.x, 0.0, velocity.z)
	var rate := acceleration if dir.length() > 0.05 else deceleration
	if not on_floor:
		rate *= air_control
	horiz = horiz.move_toward(target, rate * delta)
	velocity.x = horiz.x
	velocity.z = horiz.z

	# --- gravity: lighter going up, snappier coming down, feather-light under the parasol
	if not on_floor:
		var g := _gravity
		if gliding:
			g *= glide_gravity_scale
		elif velocity.y < 0.0:
			g *= fall_gravity_scale
		velocity.y -= g * delta
		if gliding:
			velocity.y = maxf(velocity.y, -glide_max_fall)
		_fall_speed = maxf(_fall_speed, -velocity.y)
	var was_grounded := on_floor
	var wanted := Vector3(velocity.x, 0.0, velocity.z)
	move_and_slide()
	if was_grounded and is_on_wall() and dir.length() > 0.05 and _try_step_up(wanted, delta):
		velocity.x = wanted.x  # a step isn't a wall: keep the run going
		velocity.z = wanted.z
	_track_safe_ground(delta)

	if is_on_floor() and not _was_on_floor:
		_land(_fall_speed)
	if is_on_floor():
		_fall_speed = 0.0
		_jumping = false
	_was_on_floor = is_on_floor()

	# --- facing + animation ---------------------------------------------------------
	var speed := Vector2(velocity.x, velocity.z).length()
	var prev_facing := _facing
	if dir.length() > 0.05:
		_facing = lerp_angle(_facing, atan2(dir.x, dir.z), 1.0 - exp(-turn_speed * delta))
	_yaw_rate = lerpf(_yaw_rate, wrapf(_facing - prev_facing, -PI, PI) / delta, 1.0 - exp(-10.0 * delta))
	_update_animation(speed, delta)


func _process(delta: float) -> void:
	_step_offset = move_toward(_step_offset, 0.0, delta * 2.2)
	_step_offset *= exp(-14.0 * delta)
	visual_root.position.y = _step_offset
	_update_visual(delta)
	_update_look_target(delta)
	# Camera follows the *interpolated* body so it is smooth above 60 fps too.
	var body_pos := get_global_transform_interpolated().origin
	var want := body_pos + Vector3.UP * cam_height
	cam_pivot.global_position = cam_pivot.global_position.lerp(want, 1.0 - exp(-cam_follow_sharpness * delta))
	var look := Input.get_vector(&"camera_left", &"camera_right", &"camera_up", &"camera_down")
	_cam_yaw -= look.x * cam_stick_speed * delta
	_cam_pitch = clampf(_cam_pitch - look.y * cam_stick_speed * 0.6 * delta, -1.1, 0.35)
	cam_pivot.rotation = Vector3(_cam_pitch, _cam_yaw, 0.0)


func _launch() -> void:
	velocity.y = jump_velocity
	_buffer_left = 0.0
	_coyote_left = 0.0
	_jumping = true
	_kick_squash(1.22)  # stretch up out of the jump
	face.emote(FaceExpressionController.Face.LAUGH, 0.6)
	_play_once("Student_JumpStart")


func _land(impact_speed: float) -> void:
	var t := clampf(impact_speed / 9.0, 0.15, 1.0)
	_kick_squash(1.0 - 0.24 * t)  # squash scaled by impact, rebounds fast
	if impact_speed > 2.5:
		_dust.amount = int(lerpf(6.0, 14.0, t))
		_dust.restart()
		face.emote(FaceExpressionController.Face.CAT_SMILE, 0.45)
		if Vector2(velocity.x, velocity.z).length() < walk_speed * 0.6:
			_play_once("Student_Land", 0.26)  # squash pose; running landings flow straight on


## Called by collectibles: starry eyes and a happy hop of the visuals.
func celebrate() -> void:
	face.emote(FaceExpressionController.Face.STARRY, 1.2)
	_kick_squash(1.12)


func _set_gliding(on: bool) -> void:
	if on == gliding or _parasol == null:
		return
	gliding = on
	_parasol.visible = true
	if on:
		Palette.pop(_parasol, Vector3.ONE, 0.2, 1.12, 0.3)
		if velocity.y < 0.0:
			velocity.y *= 0.35  # catch the fall gently
	else:
		var tw := _parasol.create_tween()
		tw.tween_property(_parasol, "scale", Vector3.ONE * 0.05, 0.16).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_IN)
		tw.tween_callback(func() -> void: _parasol.visible = gliding)


func _update_animation(speed: float, delta: float) -> void:
	var on_floor := is_on_floor()
	_clip_lock -= delta
	var airplane_on := on_floor and speed > airplane_speed
	if airplane_on and not _airplane_was_on and _clip_lock <= 0.0:
		_play_once("Student_HitchStart")  # anticipation: hitch the pahso, then spread the wings
	_airplane_was_on = airplane_on
	if arms:
		var wings := 1.0 if airplane_on and _clip_lock <= 0.0 else 0.0
		arms.airplane = move_toward(arms.airplane, wings, delta * 4.0)
	# The pahso stays hitched while running fast (the yank lands ~0.12 s into HitchStart).
	var hitch_target := 1.0 if speed > walk_speed + 0.5 and _clip_lock < 0.24 else 0.0
	hitch = move_toward(hitch, hitch_target, delta * (4.0 if hitch_target > hitch else 1.8))
	if _hitch_shape != -1:
		_longyi.set_blend_shape_value(_hitch_shape, hitch)

	if not on_floor:
		if gliding:
			_play("Student_Glide", 1.0)  # right hand up on the parasol, feet dangling
		elif _clip_lock <= 0.0:
			_play("Student_JumpAir", 1.0)  # tucked knees, arms out
	elif _clip_lock > 0.0:
		pass  # let the landing / hitch clip finish
	elif speed > 0.3:
		_play("Student_WalkCycle", clampf(speed / walk_speed, 0.6, 1.9))
	else:
		_play("Student_Idle", 1.0)

	_idle_time = _idle_time + delta if (on_floor and speed < 0.3) else 0.0
	if gliding:
		face.set_base(FaceExpressionController.Face.BLISS)
	elif airplane_on:
		face.set_base(FaceExpressionController.Face.LAUGH)
	elif _idle_time > 6.0:
		face.set_base(FaceExpressionController.Face.CAT_SMILE)
	else:
		face.set_base(FaceExpressionController.Face.HAPPY)


func _update_visual(delta: float) -> void:
	if _parasol and _parasol.visible:
		# Shaft straight up (tipped a little into the glide), wherever the hand happens to be.
		_parasol_upright.global_basis = Basis(Vector3.UP, _facing) * Basis(Vector3.RIGHT, 0.12)
	# Spring-damper squash/stretch: volume-preserving, bouncy rebound.
	_squash_vel += (-320.0 * (_squash - 1.0) - 16.0 * _squash_vel) * delta
	_squash += _squash_vel * delta
	var side := 1.0 / sqrt(maxf(_squash, 0.2))
	visual_root.scale = Vector3(side, _squash, side)
	# Lean forward with speed, bank into turns.
	var speed := Vector2(velocity.x, velocity.z).length()
	var lean := clampf(speed / sprint_speed, 0.0, 1.0) * 0.16
	if gliding:
		lean = 0.08
	var bank := clampf(-_yaw_rate * 0.045 * clampf(speed / walk_speed, 0.0, 1.5), -0.22, 0.22)
	var k := 1.0 - exp(-10.0 * delta)
	visual_root.rotation = Vector3(
		lerpf(visual_root.rotation.x, lean, k),
		_facing,
		lerpf(visual_root.rotation.z, bank, k))


func _kick_squash(amount: float) -> void:
	_squash = amount
	_squash_vel = 0.0


func _play(clip: String, speed_scale: float) -> void:
	if anim_player == null or not anim_player.has_animation(clip):
		return
	anim_player.speed_scale = speed_scale
	if anim_player.current_animation != clip:
		anim_player.play(clip, 0.2)


## Plays a non-looping clip from the start and holds off the looping clips while it runs
## (or for `hold` seconds if given).
func _play_once(clip: String, hold: float = -1.0) -> void:
	if anim_player == null or not anim_player.has_animation(clip):
		return
	anim_player.speed_scale = 1.0
	anim_player.play(clip, 0.08)
	anim_player.seek(0.0, true)
	_clip_lock = hold if hold > 0.0 else anim_player.get_animation(clip).length - 0.04



# --- head glance ---------------------------------------------------------------------

## Native LookAtModifier3D on the head bone, aimed at a target that drifts toward the
## nearest node in the "interest_points" group (bottle caps, NPCs, marbles...).
func _add_head_look(skeleton: Skeleton3D) -> void:
	if skeleton.find_bone("head") == -1:
		return
	_look_target = Node3D.new()
	_look_target.name = "LookTarget"
	_look_target.top_level = true
	_look_target.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(_look_target)
	var look := LookAtModifier3D.new()
	look.name = "HeadLook"
	look.bone_name = "head"
	look.forward_axis = SkeletonModifier3D.BONE_AXIS_PLUS_Z
	look.primary_rotation_axis = Vector3.AXIS_Y
	look.use_angle_limitation = true
	look.symmetry_limitation = true
	look.primary_limit_angle = deg_to_rad(90.0)    # +-45 deg yaw
	look.secondary_limit_angle = deg_to_rad(50.0)  # +-25 deg pitch
	look.duration = 0.25
	look.transition_type = Tween.TRANS_SINE
	look.influence = 0.85
	skeleton.add_child(look)
	look.target_node = look.get_path_to(_look_target)
	_look_target.global_position = global_position + Vector3(0.0, 1.1, 2.0)


func _update_look_target(delta: float) -> void:
	if _look_target == null:
		return
	var head_pos := global_position + Vector3.UP * 1.1
	var forward := Vector3(sin(_facing), 0.0, cos(_facing))
	var want := head_pos + forward * 3.0
	var best := 6.0
	for n: Node in get_tree().get_nodes_in_group(&"interest_points"):
		var p := (n as Node3D).global_position
		var to := p - head_pos
		var d := to.length()
		if d < best and to.normalized().dot(forward) > 0.0:
			best = d
			want = p
	_look_target.global_position = _look_target.global_position.lerp(want, 1.0 - exp(-6.0 * delta))


# --- secondary motion --------------------------------------------------------------

## Native SpringBoneSimulator3D on the chains modelled in Blender (M2): the Shan bag swings
## from the hip, its two tassels flick, and the crown cowlick bounces on every landing.
## Simulated in world space, so running, turning and the squash all feed the springs.
const SPRING_CHAINS: Array[Dictionary] = [
	{"root": "bag.01", "end": "bag.02", "length": 0.12, "radius": 0.045, "stiffness": 0.7, "drag": 0.45, "gravity": 0.6},
	{"root": "tassel.F", "end": "tassel.F", "length": 0.055, "radius": 0.012, "stiffness": 0.35, "drag": 0.25, "gravity": 1.0},
	{"root": "tassel.B", "end": "tassel.B", "length": 0.055, "radius": 0.012, "stiffness": 0.35, "drag": 0.25, "gravity": 1.0},
	{"root": "hair_tuft.01", "end": "hair_tuft.02", "length": 0.08, "radius": 0.01, "stiffness": 1.6, "drag": 0.3, "gravity": 0.0},
]

func _add_spring_bones(skeleton: Skeleton3D) -> void:
	var chains: Array[Dictionary] = []
	for c: Dictionary in SPRING_CHAINS:
		if skeleton.find_bone(c.root) != -1 and skeleton.find_bone(c.end) != -1:
			chains.append(c)
	if chains.is_empty():
		return
	springs = SpringBoneSimulator3D.new()
	springs.name = "SpringBones"
	skeleton.add_child(springs)
	springs.setting_count = chains.size()
	for i: int in chains.size():
		var c: Dictionary = chains[i]
		springs.set_root_bone_name(i, c.root)
		springs.set_end_bone_name(i, c.end)
		springs.set_extend_end_bone(i, true)
		springs.set_end_bone_direction(i, SkeletonModifier3D.BONE_DIRECTION_PLUS_Y)
		springs.set_end_bone_length(i, c.length)
		springs.set_radius(i, c.radius)
		springs.set_stiffness(i, c.stiffness)
		springs.set_drag(i, c.drag)
		springs.set_gravity(i, c.gravity)
		springs.set_gravity_direction(i, Vector3.DOWN)


# --- props & effects ---------------------------------------------------------------

## Pathein paper parasol (a Myanmar classic) held in the right hand while gliding.
func _build_parasol(skeleton: Skeleton3D) -> Node3D:
	if skeleton.find_bone("hand.R") == -1:
		return null
	var attach := BoneAttachment3D.new()
	attach.name = "ParasolAttachment"
	attach.bone_name = "hand.R"
	skeleton.add_child(attach)
	var root := Node3D.new()
	root.name = "PatheinParasol"
	_parasol_upright = Node3D.new()
	_parasol_upright.name = "ParasolUpright"
	attach.add_child(_parasol_upright)
	_parasol_upright.add_child(root)
	# Built along +Y; ParasolUpright keeps +Y pointing at the sky whatever the arm does.
	var shaft := MeshInstance3D.new()
	var shaft_mesh := CylinderMesh.new()
	shaft_mesh.top_radius = 0.012
	shaft_mesh.bottom_radius = 0.012
	shaft_mesh.height = 0.62
	shaft.mesh = shaft_mesh
	shaft.position.y = 0.26
	shaft.material_override = ToonMaterials.flat(Palette.WOOD_WARM)
	root.add_child(shaft)
	var canopy := MeshInstance3D.new()
	var canopy_mesh := CylinderMesh.new()
	canopy_mesh.top_radius = 0.03
	canopy_mesh.bottom_radius = 0.52
	canopy_mesh.height = 0.2
	canopy_mesh.radial_segments = 12  # faceted like oiled-paper panels
	canopy_mesh.cap_bottom = false
	canopy.mesh = canopy_mesh
	canopy.position.y = 0.5
	var paper := ToonMaterials.flat(Palette.PARASOL_VERMILION, 0.0, 0.55)
	canopy.material_override = paper
	root.add_child(canopy)
	var underside := MeshInstance3D.new()
	underside.mesh = canopy_mesh
	underside.position.y = 0.5
	underside.scale = Vector3(0.97, 0.9, 0.97)
	underside.material_override = ToonMaterials.flat(Palette.SUNSHINE_YELLOW, 0.0, 0.6)
	root.add_child(underside)
	var finial := MeshInstance3D.new()
	var finial_mesh := SphereMesh.new()
	finial_mesh.radius = 0.035
	finial_mesh.height = 0.07
	finial.mesh = finial_mesh
	finial.position.y = 0.62
	finial.material_override = ToonMaterials.flat(Palette.SUNSHINE_YELLOW, 0.4)
	root.add_child(finial)
	root.visible = false
	root.scale = Vector3.ONE * 0.05
	return root


## Soft sand-cream puffs kicked up by a landing.
func _build_dust() -> CPUParticles3D:
	var p := CPUParticles3D.new()
	p.name = "LandingDust"
	p.emitting = false
	p.one_shot = true
	p.explosiveness = 0.95
	p.amount = 10
	p.lifetime = 0.55
	p.local_coords = false
	p.direction = Vector3(0.0, 0.25, 0.0)
	p.spread = 90.0
	p.flatness = 0.85
	p.initial_velocity_min = 1.2
	p.initial_velocity_max = 2.4
	p.gravity = Vector3(0.0, 0.6, 0.0)
	p.damping_min = 3.0
	p.damping_max = 5.0
	p.scale_amount_min = 0.7
	p.scale_amount_max = 1.2
	var fade := Curve.new()
	fade.add_point(Vector2(0.0, 0.6))
	fade.add_point(Vector2(0.3, 1.0))
	fade.add_point(Vector2(1.0, 0.0))
	p.scale_amount_curve = fade
	var quad := QuadMesh.new()
	quad.size = Vector2(0.22, 0.22)
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	mat.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	mat.albedo_color = Color(Palette.SAND_CREAM, 0.85)
	mat.albedo_texture = StorybookEnvironment._soft_dot_texture()
	quad.material = mat
	p.mesh = quad
	p.position.y = 0.05
	return p


## Stair stepping (`physics-tuning` / `platformer` skills): when a grounded move is blocked,
## try the same move from `step_height` higher and drop back onto whatever is there. Only a
## near-level top counts, so walls never get climbed. The model is offset down by the rise
## and eased back up, so the student glides up stairs instead of popping.
func _try_step_up(motion: Vector3, delta: float) -> bool:
	if motion.length() < 0.1:
		return false
	var xf := global_transform
	var up := Vector3.UP * step_height
	if test_move(xf, up):
		return false  # ceiling
	xf.origin += up
	var forward := motion.normalized() * maxf(0.14, motion.length() * delta)
	if test_move(xf, forward):
		return false  # a real wall, not a step
	xf.origin += forward
	var hit := KinematicCollision3D.new()
	if not test_move(xf, Vector3.DOWN * (step_height + 0.06), hit):
		return false
	if hit.get_normal().y < cos(floor_max_angle):
		return false
	xf.origin += hit.get_travel()
	var rise := xf.origin.y - global_position.y
	if rise < 0.02 or rise > step_height + 0.01:
		return false
	global_position = xf.origin
	_step_offset -= rise
	apply_floor_snap()
	return true


## Remembers solid ground every half second; a fall below KILL_Y returns the student there.
func _track_safe_ground(delta: float) -> void:
	if global_position.y < KILL_Y:
		global_position = _safe_position + Vector3.UP * 0.6
		velocity = Vector3.ZERO
		reset_physics_interpolation()
		_set_gliding(false)
		_kick_squash(0.8)
		face.emote(FaceExpressionController.Face.GASP, 0.8)
		returned_to_safety.emit()
		return
	_safe_timer -= delta
	if _safe_timer <= 0.0 and is_on_floor() and get_floor_normal().y > 0.95:
		_safe_timer = 0.5
		_safe_position = global_position


## True when the ground is within half a metre below: a jump pressed now is a buffered
## jump for the landing, not a request for the parasol.
func _near_ground() -> bool:
	return test_move(global_transform, Vector3.DOWN * 0.5)
