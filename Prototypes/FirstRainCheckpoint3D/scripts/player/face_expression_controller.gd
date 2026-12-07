class_name FaceExpressionController
extends Node
## 2D UV-swap face for the student (style kit docs/02 section 2).
##
## The face is a thin patch modelled in Art/Scripts/build_character_and_walk.py
## (`Student_FaceOverlay`, skinned to the head bone, 5 mm off the skin). Its UVs cover
## cell 0 of `face_atlas.svg`; the face_uv_swap shader shifts them to the cell picked by
## the per-instance `frame` uniform, so every classmate can share one material.

enum Face { HAPPY, CAT_SMILE, BLINK, LAUGH, GASP, WINK, SNEAKY, STARRY, BLISS }

const ATLAS: Texture2D = preload("res://assets/art/face_atlas.svg")
const FACE_SHADER: Shader = preload("res://shaders/face_uv_swap.gdshader")
const OVERLAY_NAME := "Student_FaceOverlay"

## Faces whose eyes are open, so an automatic blink makes sense on top of them.
const BLINKABLE: Array[Face] = [Face.HAPPY, Face.LAUGH, Face.GASP, Face.SNEAKY]

var base_face: Face = Face.HAPPY
var face_mesh: MeshInstance3D

var _emote: Face = Face.HAPPY
var _emote_left: float = 0.0
var _blink_in: float = 3.0
var _blink_left: float = 0.0
var _current: int = -1


## Hooks the expression shader onto the model's face overlay. Returns false (and leaves
## the model untouched) if this model has no `Student_FaceOverlay` mesh.
func setup(model: Node3D) -> bool:
	face_mesh = model.find_child(OVERLAY_NAME, true, false) as MeshInstance3D
	if face_mesh == null:
		push_warning("FaceExpressionController: %s not found in the model" % OVERLAY_NAME)
		return false
	face_mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var mat := ShaderMaterial.new()
	mat.shader = FACE_SHADER
	mat.set_shader_parameter("face_atlas", ATLAS)
	face_mesh.material_override = mat
	_show(Face.HAPPY)
	return true


## Mood that holds until changed (e.g. BLISS while gliding, LAUGH while sprinting).
func set_base(face: Face) -> void:
	base_face = face


## Short emote that overrides the base face, e.g. STARRY for 1.2 s after a find.
func emote(face: Face, duration: float) -> void:
	_emote = face
	_emote_left = duration


func current_frame() -> int:
	return _current


func _process(delta: float) -> void:
	if face_mesh == null:
		return
	_emote_left -= delta
	_blink_in -= delta
	_blink_left -= delta
	if _blink_in <= 0.0:
		_blink_left = 0.11
		_blink_in = randf_range(2.4, 4.8)
	var face: Face = _emote if _emote_left > 0.0 else base_face
	if _blink_left > 0.0 and face in BLINKABLE:
		face = Face.BLINK
	_show(face)


func _show(face: Face) -> void:
	if face == _current:
		return
	_current = face
	face_mesh.set_instance_shader_parameter(&"frame", int(face))
