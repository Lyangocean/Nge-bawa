extends "res://tests/school_block_a_test.gd"

func _run() -> void:
	var main := (load("res://scenes/main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	for i in range(55):
		await physics_frame
	var p := main.get("player") as CharacterBody3D
	var daily := main.get_node("DailyMode")
	var world := main.get("world") as Node3D
	for item in world.find_children("*","MeshInstance3D",true,false):
		var mesh := item as MeshInstance3D
		if mesh.mesh != null:
			var bounds := mesh.global_transform * mesh.get_aabb()
			if bounds.has_point(Vector3(0.0,1.0,16.8)):
				print("GAME19 CENTER MESH ",mesh.name," ",bounds)
	for x: float in [-1.7,1.7,-4.2,4.2]:
		var start: Vector3 = daily.call("_stand",Vector2(x,17.5))
		if not start.is_finite():
			print("GAME19 INVALID STAGING ",x)
			continue
		p.global_position = start
		p.velocity = Vector3.ZERO
		p.reset_physics_interpolation()
		for n in range(20):
			await physics_frame
		var inbound := await _walk(p,Vector3(x,0,11.8))
		print("GAME19 LANE x=",x," inbound=",inbound," ended ",p.global_position)
		if inbound:
			var outbound := await _walk(p,Vector3(x,0,17.5))
			print("GAME19 LANE x=",x," outbound=",outbound," ended ",p.global_position)
	quit(0)
