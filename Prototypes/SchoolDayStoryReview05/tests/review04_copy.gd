extends "res://tests/game22_recess_pair.gd"

func _entry(before: String, after: String, panel: String, touch: bool) -> bool:
	if before == "walk" or before == "assembly":
		if not await _capture_copy(before, "gate"):
			return false
	return await super._entry(before, after, panel, touch)

func _game22_pair() -> bool:
	if not await _capture_copy("recess", "recess"):
		return false
	_key(KEY_E)
	await process_frame
	if not await _tap(_mode._second) or not _check(_mode.phase == "return_home", "could not start homeward route"):
		return false
	if not await _capture_copy("return_via_class", "classroom"):
		return false
	if not await _leg(2, false):
		return false
	for i in range(5):
		await physics_frame
	if not _check(_mode._home_step == 1, "classroom was not passed on return"):
		return false
	return await _capture_copy("return_via_gate", "gate")

func _capture_copy(key: String, station: String) -> bool:
	var start: String = _mode.language
	paused = true
	for locale: String in ["en", "my"]:
		_mode.set_language(locale)
		for i in range(3):
			await process_frame
		await RenderingServer.frame_post_draw
		var box: Rect2 = root.get_visible_rect()
		var p: Label = _mode._prompt
		var d: Label = _mode._distance
		var marker: Label3D = _mode.markers[station]
		var term: String = _mode._station_text(station)
		var expected: String = _mode.COPY[locale][key]
		var ok := p.text == expected and d.text.begins_with(term) and marker.text == term
		for label: Label in [p,d]:
			ok = ok and label.is_visible_in_tree() and box.encloses(label.get_global_rect()) and label.get_visible_line_count() == label.get_line_count()
		ok = ok and not p.get_global_rect().intersects(d.get_global_rect())
		var img := root.get_texture().get_image()
		ok = ok and img.get_size() == Vector2i(640,360) and img.save_png("res://qa_evidence/RV04_" + key.to_upper() + "_" + locale.to_upper() + ".png") == OK
		print("RV04_COPY ",key," ",locale," ",ok)
		if not ok:
			return false
	_mode.set_language(start)
	paused = false
	return true
