extends SceneTree
const Store = preload("res://scripts/first_rain_checkpoint.gd")

func _initialize() -> void:
	var args: PackedStringArray = OS.get_cmdline_user_args()
	if args.size() != 2 or not args[1].is_valid_int() or args[1].length() > 16 or int(args[1]) < 0:
		quit(2)
		return
	var store: Store = Store.new()
	store._file_path = "user://qa_checkpoint_" + args[1] + ".json"
	var file: String = store._file_path
	var ok: bool = false
	match args[0]:
		"write":
			ok = store.load_checkpoint().is_empty() and store.save_checkpoint(2, 0, true, 0.2, true) and store.save_checkpoint(3, 1, false, 0.35, true)
		"read":
			var data: Dictionary = store.load_checkpoint()
			ok = data.get("phase") == 3 and data.get("branch") == 1 and data.get("rain") == false and data.get("reduced_motion") == true and is_equal_approx(float(data.get("bell_volume", -1)), 0.35)
			var invalid: FileAccess = FileAccess.open(file, FileAccess.WRITE)
			if invalid == null:
				quit(2)
				return
			invalid.store_string("{not a save")
			invalid.close()
		"recover":
			ok = store.load_checkpoint().is_empty() and not store.notice.is_empty()
			ok = store.save_checkpoint(0, -1, true, 0.5, false) and ok
			ok = store.load_checkpoint().get("phase") == 0 and ok
			ok = DirAccess.remove_absolute(ProjectSettings.globalize_path(file)) == OK and ok
	print("FIRST_RAIN_DISK_%s=%s" % [args[0].to_upper(), "PASS" if ok else "FAIL"])
	quit(0 if ok else 1)