extends Node
## Save file for the Biscuit Tin and player settings (`save-systems` skill).
## Autoloaded as `GameSave`, after `Scrapbook`.
##
## * Plain versioned JSON in user://, written atomically (temp file, previous save kept as
##   .bak, then rename). Loading falls back to the .bak, refuses saves from newer builds and
##   migrates older ones step by step. The file work itself is in `SaveFile`
##   (scripts/save_file.gd), which has no autoload dependencies so the tests can use it.
## * Saves right after every find and every settings change (both are rare), so there is no
##   "remember to save" and nothing to lose on a phone's sudden app kill.
## * `--verify` / `--screenshot` runs and the tests use a throwaway path, so they never touch
##   the player's real save.

signal settings_changed

const SAVE_VERSION := SaveFile.VERSION
const DEFAULT_PATH := "user://nge_bawa_save.json"

## Pixel Sunlight: "auto" turns it on by itself on a slow phone; "on"/"off" is the player's pick.
const PIXEL_MODES: PackedStringArray = ["auto", "on", "off"]

var save_path: String = DEFAULT_PATH
var settings: Dictionary = {"pixel_mode": "auto"}
## Message for the player when the last load or save failed ("" = all good).
var last_problem: String = ""


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	if "--verify" in args or "--screenshot" in args or "--playtest" in args:
		use_path("user://verify_save.json", true)
	else:
		load_game()
	Scrapbook.item_collected.connect(func(_k: StringName, _t: int) -> void: save_game())


## Points the save at another file (tests, verify runs). `fresh` deletes what is there.
func use_path(path: String, fresh: bool) -> void:
	save_path = path
	if fresh:
		for p: String in [path, path + ".bak", path + ".tmp"]:
			if FileAccess.file_exists(p):
				DirAccess.remove_absolute(p)
	load_game()


func pixel_mode() -> String:
	return settings.get("pixel_mode", "auto")


func set_pixel_mode(mode: String) -> void:
	if mode not in PIXEL_MODES or mode == pixel_mode():
		return
	settings["pixel_mode"] = mode
	settings_changed.emit()
	save_game()


func capture_state() -> Dictionary:
	return {"version": SAVE_VERSION, "scrapbook": Scrapbook.to_data(), "settings": settings.duplicate()}


func apply_state(data: Dictionary) -> void:
	Scrapbook.from_data(data.get("scrapbook", {}))
	var s: Dictionary = data.get("settings", {})
	var mode := String(s.get("pixel_mode", "auto"))
	settings["pixel_mode"] = mode if mode in PIXEL_MODES else "auto"


func save_game() -> Error:
	var err := SaveFile.write_atomic(save_path, capture_state())
	last_problem = "" if err == OK else "Couldn't save the Biscuit Tin (error %d)." % err
	if err != OK:
		push_warning(last_problem)
	return err


## Loads the save (or its backup) into Scrapbook and settings. Returns false if there was
## nothing usable, which on a first run is normal.
func load_game() -> bool:
	var data := SaveFile.read(save_path)
	if data.is_empty():
		apply_state({})
		return false
	if int(data["version"]) > SAVE_VERSION:
		last_problem = "This save comes from a newer version of the game; starting a fresh tin."
		push_warning(last_problem)
		apply_state({})
		return false
	apply_state(SaveFile.migrate(data))
	return true
