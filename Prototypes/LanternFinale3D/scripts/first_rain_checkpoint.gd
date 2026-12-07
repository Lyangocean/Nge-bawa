extends RefCounted

const FILE_PATH: String = "user://first_rain_chapter_checkpoint_v1.json"
const VERSION: int = 1
const MAX_BYTES: int = 1024
const INVALID_NOTICE: String = "သိမ်းထားတဲ့အချက်အလက်ကို ဖတ်လို့မရပါ။ အစကနေ ကစားနိုင်ပါတယ်။"
const WRITE_NOTICE: String = "သိမ်းလို့မရပါ။ ထပ်စမ်းနိုင်ပါတယ်။"

var notice: String = ""
var _memory_only: bool
var _memory_text: String = ""
var _file_path: String = FILE_PATH

func _init(memory_only: bool = false) -> void:
	_memory_only = memory_only

func load_checkpoint() -> Dictionary:
	notice = ""
	if _memory_only:
		return {} if _memory_text.is_empty() else _read_text(_memory_text)
	if not FileAccess.file_exists(_file_path):
		return {}
	var file: FileAccess = FileAccess.open(_file_path, FileAccess.READ)
	if file == null:
		notice = INVALID_NOTICE
		return {}
	var length: int = file.get_length()
	if length <= 0 or length > MAX_BYTES:
		notice = INVALID_NOTICE
		return {}
	var bytes: PackedByteArray = file.get_buffer(length)
	file.close()
	if bytes.size() != length:
		notice = INVALID_NOTICE
		return {}
	return _read_text(bytes.get_string_from_utf8())

func _read_text(raw: String) -> Dictionary:
	var data: Dictionary = decode(raw)
	if data.is_empty():
		notice = INVALID_NOTICE
	return data

func save_checkpoint(phase: int, branch: int, rain: bool, bell_volume: float, reduced_motion: bool) -> bool:
	notice = WRITE_NOTICE
	if not _valid_progress(phase, branch) or not is_finite(bell_volume) or bell_volume < 0.0 or bell_volume > 1.0:
		return false
	var raw: String = JSON.stringify({
		"version": VERSION,
		"phase": phase,
		"branch": branch,
		"rain": rain,
		"bell_volume": bell_volume,
		"reduced_motion": reduced_motion,
	})
	if _memory_only:
		_memory_text = raw
	else:
		var destination: String = ProjectSettings.globalize_path(_file_path)
		var temporary: String = destination + ".%d.tmp" % OS.get_process_id()
		var file: FileAccess = FileAccess.open(temporary, FileAccess.WRITE)
		if file == null:
			return false
		file.store_string(raw)
		file.flush()
		var error: Error = file.get_error()
		file.close()
		if error != OK or DirAccess.rename_absolute(temporary, destination) != OK:
			DirAccess.remove_absolute(temporary)
			return false
	notice = ""
	return true

static func decode(raw: String) -> Dictionary:
	if raw.length() > MAX_BYTES:
		return {}
	var parser := JSON.new()
	if parser.parse(raw) != OK:
		return {}
	var parsed: Variant = parser.data
	if not parsed is Dictionary:
		return {}
	var data: Dictionary = parsed
	if data.size() != 6 or not data.has_all(["version", "phase", "branch", "rain", "bell_volume", "reduced_motion"]):
		return {}
	if not _number(data["version"]) or data["version"] != VERSION:
		return {}
	if not _number(data["phase"]) or not _number(data["branch"]) or not _valid_progress(float(data["phase"]), float(data["branch"])):
		return {}
	if not data["rain"] is bool or not data["reduced_motion"] is bool or not _number(data["bell_volume"]):
		return {}
	var volume: float = float(data["bell_volume"])
	if volume < 0.0 or volume > 1.0:
		return {}
	return data

static func _number(value: Variant) -> bool:
	return (value is int or value is float) and is_finite(float(value))

static func _valid_progress(phase: float, branch: float) -> bool:
	# Matches slice.gd Phase ordering. Reading the board alone has no checkpoint.
	return (phase == 0.0 and branch == -1.0) or ((phase == 2.0 or phase == 3.0) and (branch == 0.0 or branch == 1.0))
