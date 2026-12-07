class_name SaveFile
extends RefCounted
## Versioned JSON save files, written atomically (`save-systems` skill). Pure file work with
## no autoloads, so `GameSave` and the headless tests share exactly the same code.

const VERSION := 1


## Older save shapes -> current, one version at a time. Keep every step forever.
static func migrate(data: Dictionary) -> Dictionary:
	var v := int(data.get("version", 1))
	while v < VERSION:
		# (no migrations yet: version 1 is the first shipped shape)
		v += 1
		data["version"] = v
	return data


static func write_atomic(path: String, data: Dictionary) -> Error:
	var tmp := path + ".tmp"
	var f := FileAccess.open(tmp, FileAccess.WRITE)
	if f == null:
		return FileAccess.get_open_error()
	if not f.store_string(JSON.stringify(data, "\t")):
		f.close()
		return ERR_FILE_CANT_WRITE
	f.close()
	if FileAccess.file_exists(path):
		if FileAccess.file_exists(path + ".bak"):
			DirAccess.remove_absolute(path + ".bak")
		DirAccess.rename_absolute(path, path + ".bak")
	return DirAccess.rename_absolute(tmp, path)


## The save, else its .bak, else {} (empty = nothing loadable). "version" comes back as int.
static func read(path: String) -> Dictionary:
	for p: String in [path, path + ".bak"]:
		if not FileAccess.file_exists(p):
			continue
		var json := JSON.new()  # instance parse: a broken file is expected here, not an engine error
		if json.parse(FileAccess.get_file_as_string(p)) != OK:
			continue
		var parsed: Variant = json.data
		if parsed is Dictionary and (parsed as Dictionary).has("version"):
			var data := parsed as Dictionary
			data["version"] = int(data["version"])  # JSON numbers load as float
			return data
	return {}
