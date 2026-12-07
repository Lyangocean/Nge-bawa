"""Blender (headless): weld and simplify a hair GLB while keeping its UVs and texture. Isolated.

    blender --background --factory-startup --python Art/Scripts/stage4c_simplify.py -- <in.glb> <out.glb> <target_tris> [smooth_angle_deg]

The TRELLIS hair is split at every UV seam (60k open edges), so it is first welded by position
(UVs live on face corners in Blender and survive the weld). Then edge-collapse decimation, which
interpolates UVs, so the original painted texture still maps. Normals: smooth by angle, so clump
edges stay crisp and clump faces stay round.
"""
import math
import sys

import bmesh
import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
src, dst, target = argv[0], argv[1], int(argv[2])
angle = float(argv[3]) if len(argv) > 3 else 50.0

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
obj = next(o for o in bpy.context.scene.objects if o.type == "MESH")
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
me = obj.data
before = len(me.polygons)
bm = bmesh.new()
bm.from_mesh(me)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
bm.to_mesh(me)
bm.free()
if me.has_custom_normals:
    me.normals_split_custom_set([(0.0, 0.0, 0.0)] * len(me.loops))   # drop imported custom normals
    bpy.ops.mesh.customdata_custom_splitnormals_clear()
welded_tris = sum(len(p.vertices) - 2 for p in me.polygons)
mod = obj.modifiers.new("dec", "DECIMATE")
mod.decimate_type = "COLLAPSE"
mod.ratio = min(1.0, target / max(welded_tris, 1))
mod.use_collapse_triangulate = True
bpy.ops.object.modifier_apply(modifier=mod.name)
try:
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))
except Exception:   # older API
    bpy.ops.object.shade_smooth()
tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
print(f"SIMPLIFY before={before} welded_tris={welded_tris} after_tris={tris} verts={len(obj.data.vertices)}")
bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", use_selection=True, export_normals=True,
                          export_texcoords=True, export_materials="EXPORT", export_yup=True, export_apply=True)
