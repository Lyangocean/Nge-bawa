extends Node
## Zero-stress collection log feeding the Biscuit Tin / Memory Exercise Book.
## Autoloaded as `Scrapbook`. Kinds so far: &"bottle_cap". Planned: marbles, stickers,
## snapshots, snack wrappers (see GDD/kit_direction_proposal.md).
## It remembers *which* placed items were found (by id), so `GameSave` can keep a found
## cap from reappearing next time the game starts.

signal item_collected(kind: StringName, total: int)

var _counts: Dictionary[StringName, int] = {}
var _found: Dictionary[StringName, PackedInt32Array] = {}


## Records a find. `item_id` identifies a placed item (e.g. the cap's index); -1 = unplaced.
func collect(kind: StringName, item_id: int = -1) -> void:
	_counts[kind] = _counts.get(kind, 0) + 1
	if item_id >= 0:
		var ids: PackedInt32Array = _found.get(kind, PackedInt32Array())
		if not ids.has(item_id):
			ids.append(item_id)
		_found[kind] = ids
	item_collected.emit(kind, _counts[kind])


func count(kind: StringName) -> int:
	return _counts.get(kind, 0)


func is_found(kind: StringName, item_id: int) -> bool:
	return _found.has(kind) and _found[kind].has(item_id)


## Plain data for the save file (String keys, int arrays; no live objects).
func to_data() -> Dictionary:
	var counts := {}
	for k: StringName in _counts:
		counts[String(k)] = _counts[k]
	var found := {}
	for k: StringName in _found:
		found[String(k)] = Array(_found[k])
	return {"counts": counts, "found": found}


func from_data(data: Dictionary) -> void:
	_counts.clear()
	_found.clear()
	var counts: Dictionary = data.get("counts", {})
	for k: String in counts:
		_counts[StringName(k)] = maxi(0, int(counts[k]))
	var found: Dictionary = data.get("found", {})
	for k: String in found:
		var ids := PackedInt32Array()
		for v: Variant in (found[k] as Array):
			ids.append(int(v))
		_found[StringName(k)] = ids
