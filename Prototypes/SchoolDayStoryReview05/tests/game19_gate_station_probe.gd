extends SceneTree

func _initialize() -> void:
	call_deferred("_run")

func _run() -> void:
	var main := (load("res://scenes/main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	for i in range(45):
		await physics_frame
	var world := main.get("world") as Node3D
	var daily := main.get_node("DailyMode")
	var anchors: Dictionary = daily.get("anchors")
	print("GAME19 STATIONS ", anchors)
	for key in ["Gate_Pillar_L", "Gate_Pillar_R", "Gate_Bar_L_0", "Gate_Bar_R_0", "Path_GateToQuad"]:
		var part := world.find_child(key, true, false) as MeshInstance3D
		if part == null:
			printerr("GAME19 MISSING ", key)
			quit(1)
			return
		print("GAME19 MESH ", key, ": ", part.global_transform * part.get_aabb())
	quit(0)
