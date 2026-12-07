"""Blender (headless): turn an open, layered hair shell into a clean closed solid, then simplify it. Isolated.

    blender --background --factory-startup --python Art/Scripts/stage4c_remesh.py -- <in.glb> <out.glb> <target_tris> [thickness_m] [voxel_m]

The TRELLIS hair is an open, multi-layered, noisy shell; decimating it directly crumples clump edges
(2,5k open edges + 558 non-manifold edges eat the budget). Here: solidify the shell (thickness,
centred, because TRELLIS normals are inconsistent), voxel-remesh it into one watertight solid (fuses
the layered sheets into clumps, removes noise below the voxel size), then edge-collapse decimation,
which works well on a clean manifold. Positions are game metres (glTF).
"""
import math
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:]
src, dst, target = argv[0], argv[1], int(argv[2])
thick = float(argv[3]) if len(argv) > 3 else 0.004
voxel = float(argv[4]) if len(argv) > 4 else 0.002

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
obj = next(o for o in bpy.context.scene.objects if o.type == "MESH")
name = obj.name.split(".")[0]
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
if obj.data.has_custom_normals:
    bpy.ops.mesh.customdata_custom_splitnormals_clear()
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.remove_doubles(threshold=1e-6)
bpy.ops.object.mode_set(mode="OBJECT")
sol = obj.modifiers.new("sol", "SOLIDIFY")
sol.thickness = thick
sol.offset = 0.0
sol.use_rim = True
sol.use_even_offset = False      # even offset spikes where TRELLIS normals flip
bpy.ops.object.modifier_apply(modifier=sol.name)
obj.data.remesh_voxel_size = voxel
obj.data.remesh_voxel_adaptivity = 0.0
bpy.ops.object.voxel_remesh()
remeshed = len(obj.data.polygons)
if target <= 0:
    obj.name = name
    bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", use_selection=True, export_normals=False, export_materials="NONE", export_yup=True, export_apply=True)
    print(f"REMESH remeshed_faces={remeshed} (no decimation)")
    raise SystemExit(0)
dec = obj.modifiers.new("dec", "DECIMATE")
dec.decimate_type = "COLLAPSE"
dec.use_collapse_triangulate = True
tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
dec.ratio = min(1.0, target / max(tris, 1))
bpy.ops.object.modifier_apply(modifier=dec.name)
try:
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(55))
except Exception:
    bpy.ops.object.shade_smooth()
obj.name = name
obj.data.name = name
out_tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
print(f"REMESH remeshed_faces={remeshed} out_tris={out_tris} verts={len(obj.data.vertices)}")
bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", use_selection=True, export_normals=True,
                          export_materials="NONE", export_yup=True, export_apply=True)
