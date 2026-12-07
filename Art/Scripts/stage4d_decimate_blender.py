"""Blender (headless): UV-preserving collapse (quadric) decimation of one hair node. Isolated.

    blender --background --factory-startup --python Art/Scripts/stage4d_decimate_blender.py -- <in.glb> <node> <out.glb> <target_tris>

Imports the GLB, keeps only <node>, welds it by position (UVs live on face corners in Blender and
survive the weld, so UV seams stay seams), applies the Collapse decimator (triangulated) to the
target count, and exports positions + UVs (no materials, no normals: stage4d_hair.py makes the
normals and writes the final GLB with the original 4A texture). Blender weights open edges instead
of freezing them, which matters here because hidden-sheet removal cut ~4,000 new open edges.
"""
import sys

import bmesh
import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
src, node, dst, target = argv[0], argv[1], argv[2], int(argv[3])
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
obj = next(o for o in bpy.context.scene.objects if o.type == "MESH" and o.name.split(".")[0] == node)
for o in list(bpy.context.scene.objects):
    if o is not obj:
        bpy.data.objects.remove(o, do_unlink=True)
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
me = obj.data
bm = bmesh.new()
bm.from_mesh(me)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
bm.to_mesh(me)
bm.free()
tris = sum(len(p.vertices) - 2 for p in me.polygons)
mod = obj.modifiers.new("dec", "DECIMATE")
mod.decimate_type = "COLLAPSE"
mod.use_collapse_triangulate = True
mod.ratio = min(1.0, target / max(tris, 1))
bpy.ops.object.modifier_apply(modifier=mod.name)
out_tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
obj.name = node
obj.data.name = node
print(f"DECIMATED {node} welded_tris={tris} target={target} out_tris={out_tris}")
bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", use_selection=True, export_normals=False,
                          export_texcoords=True, export_materials="NONE", export_yup=True, export_apply=True)
