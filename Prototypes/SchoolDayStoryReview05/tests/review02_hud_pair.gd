extends "res://tests/game22_recess_pair.gd"

func _game22_pair() -> bool:
	if DisplayServer.get_name() == "headless":
		return false
	var start_position := _player.global_position
	var start_language: String = _mode.language
	var initial_mode: bool = _mode.get("_compact_walking_hud")
	paused = true
	var all_ok := true
	for locale: String in ["en","my"]:
		_mode.set_language(locale)
		var before: float = 0.0
		for compact: bool in [false,true]:
			_mode.set("_compact_walking_hud",compact)
			_mode._refresh()
			for i in range(3):
				await process_frame
			await RenderingServer.frame_post_draw
			var style_panel: PanelContainer = _mode.get("_chalkboard_card")
			var p: Label = _mode.get("_prompt")
			var d: Label = _mode.get("_distance")
			var dst := root.get_visible_rect()
			var height := style_panel.get_global_rect().size.y
			var ok := dst.encloses(p.get_global_rect()) and dst.encloses(d.get_global_rect()) and p.get_visible_line_count() == p.get_line_count() and d.get_visible_line_count() == d.get_line_count() and not p.get_global_rect().intersects(d.get_global_rect())
			for b: Button in [_mode._settings,_mode._interact]:
				ok = ok and b.visible and not b.disabled and b.size.y >= 44.0 and dst.encloses(b.get_global_rect())
			if compact:
				ok = ok and before-height >= 15.0
			else:
				before = height
			var img := root.get_texture().get_image()
			var saved := img.get_size() == Vector2i(640,360) and img.save_png("res://qa_evidence/RV02_RECESS_" + locale.to_upper() + ("_COMPACT" if compact else "_BASE") + ".png") == OK
			ok = ok and saved
			all_ok = all_ok and ok
			print("RV02 ",locale," compact=",compact," card_height=",height," labels_and_controls_ok=",ok)
	_mode.set_language(start_language)
	_mode.set("_compact_walking_hud",initial_mode)
	_mode._refresh()
	paused = false
	return all_ok and _player.global_position.is_equal_approx(start_position)
