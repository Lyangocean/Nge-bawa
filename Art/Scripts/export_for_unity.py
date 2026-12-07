"""Headless Blender export script for game-ready GLB (Godot/web) and FBX (Unity) files.

Usually run through the full pipeline (export -> compress -> Godot import -> check):
  powershell -ExecutionPolicy Bypass -File Tools\\build_assets.ps1

Or on its own (Windows):
  C:\\Tools\\blender-5.2.5-windows-x64\\blender.exe --background ^
    Art\\Blender\\myanmar_schoolyard_world.blend --python Art\\Scripts\\export_for_unity.py
macOS:
  /Applications/Blender.app/Contents/MacOS/Blender --background \\
    Art/Blender/myanmar_schoolyard_world.blend --python Art/Scripts/export_for_unity.py
"""

import os
import bpy

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
EXPORTS_DIR = os.path.join(ROOT, "Art", "Exports")
os.makedirs(EXPORTS_DIR, exist_ok=True)


def select_collections(prefixes):
    bpy.ops.object.select_all(action='DESELECT')
    for col in bpy.data.collections:
        if any(col.name.startswith(p) for p in prefixes):
            for obj in col.objects:
                obj.select_set(True)


def prepare_foliage_for_export():
    """Only convert legacy EEVEE ShaderToRGB foliage mats; preserve Principled RGBA leaf cards."""
    for mat in bpy.data.materials:
        if mat.name.startswith("Foliage_") and mat.node_tree:
            nt = mat.node_tree
            if any(n.type == "BSDF_PRINCIPLED" for n in nt.nodes):
                continue
            if not any(n.type == "SHADERTORGB" for n in nt.nodes):
                continue
            col_val = tuple(mat.diffuse_color[:3])
            nt.nodes.clear()
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
            bsdf.inputs["Base Color"].default_value = (*col_val, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.84
            nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])


def prepare_character_materials_for_export():
    """Convert procedural Noise->ColorRamp Char_* mats to clean Principled BSDF Base Color for glTF/FBX."""
    for mat in bpy.data.materials:
        if not mat.name.startswith("Char_") or not mat.node_tree:
            continue
        nt = mat.node_tree
        if any(n.type == 'TEX_IMAGE' for n in nt.nodes):
            continue
        bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        if bsdf is None:
            continue
        base_in = bsdf.inputs.get("Base Color")
        if base_in is not None:
            for link in list(base_in.links):
                nt.links.remove(link)
            base_in.default_value = tuple(mat.diffuse_color)


def export_environment():
    prepare_foliage_for_export()
    select_collections(("World_",))
    glb_path = os.path.join(EXPORTS_DIR, "myanmar_schoolyard_env.glb")
    fbx_path = os.path.join(EXPORTS_DIR, "myanmar_schoolyard_env.fbx")

    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        use_selection=True,
        export_format='GLB',
        export_animations=False,
    )
    bpy.ops.export_scene.fbx(
        filepath=fbx_path,
        use_selection=True,
        apply_scale_options='FBX_SCALE_ALL',
        bake_anim=False,
    )
    print("Exported environment:", glb_path, fbx_path)


def export_character():
    prepare_character_materials_for_export()
    arm_obj = bpy.data.objects.get("MyanmarStudent_Armature")
    if arm_obj is None:
        raise RuntimeError("MyanmarStudent_Armature not found in blend file.")

    # Reset object-space courtyard walk so Unity receives a clean (0,0,0) in-place rig
    if arm_obj.animation_data:
        arm_obj.animation_data.action = None
        for tr in list(arm_obj.animation_data.nla_tracks):
            arm_obj.animation_data.nla_tracks.remove(tr)
    arm_obj.location = (0.0, 0.0, 0.0)
    arm_obj.rotation_euler = (0.0, 0.0, 0.0)

    # Remove world-stroll action before exporting so only in-place clips export
    if "Student_WorldWalk" in bpy.data.actions:
        bpy.data.actions.remove(bpy.data.actions["Student_WorldWalk"])

    walk_act = bpy.data.actions.get("Student_WalkCycle")
    idle_act = bpy.data.actions.get("Student_Idle")

    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = 33

    # Put WalkCycle and Idle cleanly into NLA tracks for glTF/FBX multi-clip export
    if arm_obj.animation_data is None:
        arm_obj.animation_data_create()
    clips = [("Walk", walk_act, 33), ("Idle", idle_act, 49)]
    # M2 clips: track name = action name, so Godot sees e.g. "Student_Glide-loop" (and loops it).
    for m2_name, m2_end in (("Student_JumpStart", 7), ("Student_JumpAir-loop", 17), ("Student_Land", 9),
                           ("Student_HitchStart", 9), ("Student_Glide-loop", 25)):
        clips.append((m2_name, bpy.data.actions.get(m2_name), m2_end))
    for name, act, end_f in clips:
        if act is not None:
            tr = arm_obj.animation_data.nla_tracks.new()
            tr.name = name
            st = tr.strips.new(act.name, 1, act)
            st.action_frame_start = 1
            st.action_frame_end = end_f
            if hasattr(st, "action_slot") and len(act.slots) > 0:
                st.action_slot = act.slots[0]

    arm_obj.animation_data.action = None

    select_collections(("Character_Student",))
    bpy.context.view_layer.objects.active = arm_obj

    glb_path = os.path.join(EXPORTS_DIR, "myanmar_student_walk.glb")
    fbx_path = os.path.join(EXPORTS_DIR, "myanmar_student_walk.fbx")

    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        use_selection=True,
        export_format='GLB',
        export_animations=True,
        export_nla_strips=True,
    )
    bpy.ops.export_scene.fbx(
        filepath=fbx_path,
        use_selection=True,
        apply_scale_options='FBX_SCALE_ALL',
        add_leaf_bones=False,
        bake_anim=True,
        bake_anim_use_all_actions=True,
        bake_anim_use_nla_strips=True,
    )
    print("Exported character:", glb_path, fbx_path)


if __name__ == "__main__":
    export_environment()
    export_character()
