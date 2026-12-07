extends SceneTree
func _initialize() -> void:
	call_deferred("_probe")
func _probe() -> void:
	var main := load("res://scenes/main.tscn").instantiate() as Node3D
	root.add_child(main)
	for _i: int in range(20):
		await physics_frame
	var player: CharacterBody3D = main.get("player")
	var space: PhysicsDirectSpaceState3D = player.get_world_3d().direct_space_state
	var start := Vector2i(-4, -12)
	var dest := Vector2i(28, 2)
	var queue: Array[Vector2i] = [start]
	var parents: Dictionary = {start: start}
	for i: int in range(2000):
		if i >= queue.size() or parents.has(dest):
			break
		var pos: Vector2i = queue[i]
		for dir: Vector2i in [Vector2i.RIGHT, Vector2i.DOWN, Vector2i.UP, Vector2i.LEFT]:
			var next: Vector2i = pos + dir
			if parents.has(next) or next.x < -6 or next.x > 32 or next.y < -16 or next.y > 12:
				continue
			var p := Vector3(pos.x, 0.105, pos.y)
			var p2 := Vector3(next.x, 0.105, next.y)
			var ray := PhysicsRayQueryParameters3D.create(p2 + Vector3.UP * 0.1, p2 - Vector3.UP * 0.3, player.collision_mask, [player.get_rid()])
			var hit := space.intersect_ray(ray)
			if hit.is_empty() or (hit["normal"] as Vector3).y < 0.8:
				continue
			if player.test_move(Transform3D(Basis.IDENTITY, p), p2 - p):
				continue
			parents[next] = pos
			queue.append(next)
	if not parents.has(dest):
		print("BANYAN_WALKABLE_ROUTE=FAIL")
		quit(1)
		return
	var path: Array[Vector2i] = [dest]
	var iter: Vector2i = dest
	while iter != start:
		iter = parents[iter]
		path.append(iter)
	path.reverse()
	print("BANYAN_WALKABLE_ROUTE=PASS steps=",path.size()-1," path=",path)
	quit()
