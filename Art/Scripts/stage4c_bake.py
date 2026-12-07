"""Blender (headless): UV-unwrap a low-poly hair mesh and bake the high-res hair's colour onto it. Isolated.

    blender --background --factory-startup --python Art/Scripts/stage4c_bake.py -- <hi.glb> <lo.glb> <out.glb> <tex_px> [smooth_angle_deg] [hi2.glb ...]

hi.glb: textured source hair (the approved 4A TRELLIS hair), optionally further textured sources.
lo.glb: the optimised hair geometry (any UVs are replaced). Writes out.glb (one material with the
baked texture) and <out>_basecolor.png. Cycles "selected to active" diffuse-colour bake: every lo
texel takes the colour of the nearest hi surface along its normal (cage extrusion + max distance).
"""
import math
import sys
from pathlib import Path

import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
hi_path, lo_path, out_path, px = argv[0], argv[1], argv[2], int(argv[3])
angle = float(argv[4]) if len(argv) > 4 else 50.0
extra_hi = argv[5:]

bpy.ops.wm.read_factory_settings(use_empty=True)


def load(path: str) -> list:
    before = set(bpy.context.scene.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.context.scene.objects if o not in before and o.type == "MESH"]


hi_objs = load(hi_path)
for p in extra_hi:
    hi_objs += load(p)
for o in hi_objs:
    # vertex-coloured sources (painted, no image): make their material read the colour attribute
    has_img = any(n.type == "TEX_IMAGE" for m in o.data.materials if m and m.use_nodes for n in m.node_tree.nodes)
    if o.data.color_attributes and not has_img:
        vm = bpy.data.materials.new(o.name + "_vcol")
        vm.use_nodes = True
        vb = next(n for n in vm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        ca = vm.node_tree.nodes.new("ShaderNodeVertexColor")
        ca.layer_name = o.data.color_attributes[0].name
        vm.node_tree.links.new(ca.outputs["Color"], vb.inputs["Base Color"])
        o.data.materials.clear()
        o.data.materials.append(vm)
lo = load(lo_path)[0]
lo_name = lo.name.split(".")[0]          # Blender adds .001 when hi has the same node name

bpy.ops.object.select_all(action="DESELECT")
bpy.context.view_layer.objects.active = lo
lo.select_set(True)
if lo.data.has_custom_normals:
    bpy.ops.mesh.customdata_custom_splitnormals_clear()
try:
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))
except Exception:
    bpy.ops.object.shade_smooth()
while lo.data.uv_layers:
    lo.data.uv_layers.remove(lo.data.uv_layers[0])
lo.data.uv_layers.new(name="UVMap")
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.006, area_weight=0.0, scale_to_bounds=False)
bpy.ops.object.mode_set(mode="OBJECT")

img = bpy.data.images.new("hair_baked", px, px, alpha=False)
img.colorspace_settings.name = "sRGB"
mat = bpy.data.materials.new("Char_Hair")
mat.use_nodes = True
nt = mat.node_tree
bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = img
nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.75
bsdf.inputs["Metallic"].default_value = 0.0
lo.data.materials.clear()
lo.data.materials.append(mat)
nt.nodes.active = tex

scene = bpy.context.scene
try:
    scene.render.engine = "CYCLES"
except TypeError as e:
    raise SystemExit(f"no cycles: {e}")
scene.cycles.device = "CPU"
scene.cycles.samples = 4
bk = scene.render.bake
bk.use_selected_to_active = True
bk.cage_extrusion = 0.03          # metres (game scale): lo may sit up to 3 cm inside or outside hi
bk.max_ray_distance = 0.06
bk.margin = 6
bpy.ops.object.select_all(action="DESELECT")
for o in hi_objs:
    o.select_set(True)
lo.select_set(True)
bpy.context.view_layer.objects.active = lo
bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"})
png = str(Path(out_path).resolve().with_name(   # absolute: a relative path was not written next to out.glb
Path(out_path).stem + "_basecolor.png"))
img.filepath_raw = png
img.file_format = "PNG"
img.save()
print("BAKED", png, "tris", sum(len(p.vertices) - 2 for p in lo.data.polygons), "verts", len(lo.data.vertices))

bpy.ops.object.select_all(action="DESELECT")
lo.select_set(True)
for o in hi_objs:
    bpy.data.objects.remove(o, do_unlink=True)
lo.name = lo_name
lo.data.name = lo_name
bpy.ops.export_scene.gltf(filepath=out_path, export_format="GLB", use_selection=True, export_normals=True,
                          export_texcoords=True, export_materials="EXPORT", export_yup=True, export_apply=True)
