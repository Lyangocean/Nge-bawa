extends "res://tests/school_block_a_test.gd"

func _run() -> void:
	var main := (load("res://scenes/main.tscn") as PackedScene).instantiate()
	root.add_child(main)
	for i in range(55):
		await physics_frame
	var p := main.get("player") as CharacterBody3D
	var daily := main.get_node("DailyMode")
	var space := p.get_world_3d().direct_space_state
	for x: float in [-1.7,0.0,1.7]:
		for y: float in [0.09,0.28,0.85]:
			var ray := PhysicsRayQueryParameters3D.create(Vector3(x,y,19.5), Vector3(x,y,12.5), p.collision_mask, [p.get_rid()])
			var hit := space.intersect_ray(ray)
			if hit.is_empty():
				print("GAME19 RAY MISS x=",x," y=",y)
			else:
				print("GAME19 RAY HIT x=",x," y=",y," pos=",hit.position," normal=",hit.normal," shape=",hit.shape," parent=",hit.collider.name)
	for ends: Vector2 in [Vector2(20.3,10.8),Vector2(10.8,20.3)]:
		var at: Vector3 = daily.call("_stand",Vector2(0,ends.x))
		if not at.is_finite():
			print("GAME19 STAGING UNAVAILABLE ",ends)
			continue
		p.global_position = at
		p.velocity = Vector3.ZERO
		p.reset_physics_interpolation()
		for i in range(16):
			await physics_frame
		for i in range(200):
			_drive(p,Vector3(0,0,signf(ends.y-ends.x)))
			await physics_frame
			if absf(p.global_position.z-ends.y) < 0.16:
				break
		_release()
		print("GAME19 DIRECTION end=",ends.y," reached=",p.global_position," floor=",p.is_on_floor())
		for j in range(p.get_slide_collision_count()):
			var c := p.get_slide_collision(j)
			print("GAME19 CONTACT ",c.get_position()," normal=",c.get_normal()," shape=",c.get_collider_shape_index()," name=",c.get_collider().name)
	quit(0)
