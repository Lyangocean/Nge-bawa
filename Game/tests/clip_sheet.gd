extends Node3D
## Frame-by-frame contact sheets of the student's clips, for reviewing poses and timing.
## Run windowed:  godot --path Game res://tests/clip_sheet.tscn -- <out_dir> [frames_per_clip]
## Writes one PNG per clip: side view on the top row, front view below, frames left->right.

const STUDENT: PackedScene = preload("res://assets/art/student.glb")
const CELL := Vector2i(220, 300)

var out_dir: String = "user://clip_sheets"
var frames_per_clip: int = 8


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		out_dir = args[0]
	if args.size() > 1 and args[1].is_valid_int():
		frames_per_clip = int(args[1])
	DirAccess.make_dir_recursive_absolute(out_dir)
	_build_and_run.call_deferred()


func _build_and_run() -> void:
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Palette.SAND_CREAM
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Palette.SHADOW_LAVENDER
	env.environment.ambient_light_energy = 0.6
	add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-50, 35, 0)
	sun.light_color = Palette.SUN_AFTERNOON
	add_child(sun)
	var model: Node3D = STUDENT.instantiate()
	add_child(model)
	ToonMaterials.new().apply(model, 0.5)
	var face := FaceExpressionController.new()
	add_child(face)
	face.setup(model)
	var anim: AnimationPlayer = model.find_children("*", "AnimationPlayer", true, false)[0]
	var cam := Camera3D.new()
	cam.fov = 30.0
	add_child(cam)
	cam.current = true
	for clip: String in anim.get_animation_list():
		var length := anim.get_animation(clip).length
		var row_side: Array[Image] = []
		var row_front: Array[Image] = []
		for f: int in frames_per_clip:
			var t := length * float(f) / float(frames_per_clip)
			anim.play(clip)
			anim.seek(t, true)
			anim.pause()
			for view: int in 2:
				if view == 0:
					cam.position = Vector3(3.6, 0.75, 0.0)  # side: looking along -X at the profile
				else:
					cam.position = Vector3(0.0, 0.75, 3.6)  # front: the student faces +Z
				cam.look_at(Vector3(0, 0.62, 0))
				await get_tree().process_frame
				await get_tree().process_frame
				var img := _cell(get_viewport().get_texture().get_image())
				(row_side if view == 0 else row_front).append(img)
		var sheet := Image.create(CELL.x * frames_per_clip, CELL.y * 2, false, Image.FORMAT_RGBA8)
		for f: int in frames_per_clip:
			sheet.blit_rect(row_side[f], Rect2i(Vector2i.ZERO, CELL), Vector2i(f * CELL.x, 0))
			sheet.blit_rect(row_front[f], Rect2i(Vector2i.ZERO, CELL), Vector2i(f * CELL.x, CELL.y))
		var path := out_dir.path_join(clip + ".png")
		sheet.save_png(path)
		print("CLIPSHEET ", clip, " length=", snappedf(length, 0.01), " -> ", path)
	get_tree().quit()


## Centre crop to the cell's aspect, scaled to the cell, in the sheet's pixel format.
func _cell(img: Image) -> Image:
	img.convert(Image.FORMAT_RGBA8)
	var aspect := float(CELL.x) / float(CELL.y)
	var w := mini(img.get_width(), int(img.get_height() * aspect))
	var h := int(w / aspect)
	var out := img.get_region(Rect2i((img.get_width() - w) / 2, (img.get_height() - h) / 2, w, h))
	out.resize(CELL.x, CELL.y, Image.INTERPOLATE_LANCZOS)
	return out
