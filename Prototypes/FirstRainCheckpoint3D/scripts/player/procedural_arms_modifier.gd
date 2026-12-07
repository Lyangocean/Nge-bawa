class_name ProceduralArmsModifier
extends SkeletonModifier3D
## Layers the joyful "airplane-arms run" over whatever animation is playing (style kit
## docs/02 section 3): both arms straight out and swept slightly back, with a little flap.
## `airplane` (0..1) is blended smoothly by the player script; physics never waits on it.
## (The parasol arm pose lives in the Blender clip Student_Glide-loop since M2.)
## Works in skeleton space on the student rig (Y up, +Z forward).

@export_range(0.0, 1.0) var airplane: float = 0.0

const LIFT_DEG := 74.0        ## how far the arms rise from hanging (90 = horizontal)
const SWEEP_BACK_DEG := 16.0
const FLAP_DEG := 7.0
const FLAP_HZ := 1.6

var _time: float = 0.0


func _process_modification_with_delta(delta: float) -> void:
	var sk := get_skeleton()
	if sk == null or airplane <= 0.001:
		return
	_time += delta
	var flap := sin(_time * TAU * FLAP_HZ) * deg_to_rad(FLAP_DEG)
	_pose_arm(sk, "upper_arm.L", "forearm.L", 1.0, flap)
	_pose_arm(sk, "upper_arm.R", "forearm.R", -1.0, -flap)


## side = +1 for the left arm (+X), -1 for the right arm.
func _pose_arm(sk: Skeleton3D, upper_name: String, fore_name: String, side: float, flap: float) -> void:
	var upper := sk.find_bone(upper_name)
	var fore := sk.find_bone(fore_name)
	if upper == -1 or fore == -1:
		return
	# Target: the rest pose rotated out to the side (about skeleton Z) and back (about Y).
	var rest_global: Basis = sk.get_bone_global_rest(upper).basis
	var target: Basis = Basis(Vector3.UP, side * deg_to_rad(SWEEP_BACK_DEG)) \
		* Basis(Vector3.BACK, side * (deg_to_rad(LIFT_DEG) + flap)) * rest_global
	var current: Basis = sk.get_bone_global_pose(upper).basis
	var blended: Basis = current.orthonormalized().slerp(target.orthonormalized(), airplane)
	var parent_global: Basis = sk.get_bone_global_pose(sk.get_bone_parent(upper)).basis
	sk.set_bone_pose_rotation(upper, (parent_global.inverse() * blended).get_rotation_quaternion())
	# Straighten the elbow towards its rest bend so the "wings" read as wings.
	var fore_rest: Quaternion = sk.get_bone_rest(fore).basis.get_rotation_quaternion()
	sk.set_bone_pose_rotation(fore, sk.get_bone_pose_rotation(fore).slerp(fore_rest, airplane * 0.85))
