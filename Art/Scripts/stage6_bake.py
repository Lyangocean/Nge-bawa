"""Blender (headless): Stage 6 UVs and colour bake. Isolated; called by stage6_body.py bake.

    blender --background --factory-startup --python Art/Scripts/stage6_bake.py -- <lowpoly.npz> <src_body.glb> <src_longyi.glb> <out_dir> <px>

lowpoly.npz (written by stage6_body.py, Blender frame, metres): for each object name in `names`
  <name>_V (n,3), <name>_counts (polygon sizes), <name>_loops (flat vertex indices), <name>_seams (k,2),
  <name>_smart (per polygon: 1 = smart UV project, 0 = unwrap along the marked seams),
  <name>_scale (per polygon: island size relative to the others; flat-filled and hidden parts get less),
  <name>_bake (scalar: 1 = bake colour from the source).
1. Builds the meshes (quads kept), marks the seams, unwraps (angle based) or smart-projects, evens the texel
   density, scales the islands by their tag and packs every object's islands into one shared atlas.
2. Cycles "selected to active" diffuse-colour bake from the generated textured body (student_stage5.glb
   Student_Body, split by texture class: the longyi bakes from the longyi cloth only, the body from the rest). Small margin only; stage6_body.py fills, dilates and recolours.
Writes <out_dir>/bake_raw.png and <out_dir>/uv.npz (<name>_uv: per loop, Blender UV convention).
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
NPZ, SRC_BODY, SRC_LONGYI, OUT, PX = Path(argv[0]), Path(argv[1]), Path(argv[2]), Path(argv[3]), int(argv[4])
PACK_MARGIN = float(argv[5]) if len(argv) > 5 else 0.004   # stage6b passes a wider margin (mip bleeding)
d = np.load(NPZ)
names = [str(n) for n in d["names"]]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def load_source(path: Path, tag: str):
    before = set(scene.objects)
    bpy.ops.import_scene.gltf(filepath=str(path))
    found = None
    for o in [o for o in scene.objects if o not in before]:
        if o.type == "MESH" and found is None:
            found = o
            o.name = f"SRC_{tag}"
        else:
            bpy.data.objects.remove(o, do_unlink=True)
    assert found is not None, path
    return found


sources = {"body": load_source(SRC_BODY, "body"), "longyi": load_source(SRC_LONGYI, "longyi")}

img = bpy.data.images.new("student_body_atlas", PX, PX, alpha=False)
img.colorspace_settings.name = "sRGB"
mat = bpy.data.materials.new("Student_Body_Atlas")
mat.use_nodes = True
nt = mat.node_tree
bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = img
nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
nt.nodes.active = tex

objs = {}
for name in names:
    V = d[f"{name}_V"]
    counts = d[f"{name}_counts"]
    loops = d[f"{name}_loops"]
    starts = np.concatenate([[0], np.cumsum(counts)[:-1]])
    faces = [loops[s:s + c].tolist() for s, c in zip(starts, counts)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], faces)
    me.update()
    assert len(me.polygons) == len(faces), f"{name}: {len(me.polygons)} polygons from {len(faces)} faces"
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    me.materials.append(mat)
    me.uv_layers.new(name="UVMap")
    seams = {tuple(sorted(p)) for p in d[f"{name}_seams"].tolist()}
    bm = bmesh.new()
    bm.from_mesh(me)
    for e in bm.edges:
        e.seam = tuple(sorted((e.verts[0].index, e.verts[1].index))) in seams
    bm.to_mesh(me)
    bm.free()
    objs[name] = ob


def edit(obs: list, active) -> None:
    bpy.ops.object.mode_set(mode="OBJECT") if bpy.context.mode != "OBJECT" else None
    bpy.ops.object.select_all(action="DESELECT")
    for o in obs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = active
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_mode(type="FACE")


for name, ob in objs.items():
    smart = d[f"{name}_smart"]
    edit([ob], ob)
    for method in (0, 1):
        sel = smart == method
        if not sel.any():
            continue
        bm = bmesh.from_edit_mesh(ob.data)
        bm.faces.ensure_lookup_table()
        for f in bm.faces:
            f.select_set(False)
        for f in bm.faces:
            if sel[f.index]:
                f.select_set(True)
        bmesh.update_edit_mesh(ob.data)
        if method == 0:
            bpy.ops.uv.unwrap(method="ANGLE_BASED", margin=0.002)
        else:
            bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0.002, area_weight=0.0,
                                     scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")

# even texel density over every object, then the per-part island scale, then one shared pack
edit(list(objs.values()), objs[names[0]])
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.select_all(action="SELECT")
bpy.ops.uv.average_islands_scale()
bpy.ops.object.mode_set(mode="OBJECT")
for name, ob in objs.items():
    k = d[f"{name}_scale"]
    uv = ob.data.uv_layers.active.data
    for p in ob.data.polygons:
        if abs(k[p.index] - 1.0) > 1e-6:
            for li in p.loop_indices:
                uv[li].uv = uv[li].uv * float(k[p.index])
edit(list(objs.values()), objs[names[0]])
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.select_all(action="SELECT")
bpy.ops.uv.pack_islands(rotate=True, margin=PACK_MARGIN)
bpy.ops.object.mode_set(mode="OBJECT")

# bake
try:
    scene.render.engine = "CYCLES"
except TypeError as e:
    raise SystemExit(f"no cycles: {e}")
scene.cycles.device = "CPU"
scene.cycles.samples = 4
bk = scene.render.bake
bk.use_selected_to_active = True
bk.cage_extrusion = 0.02          # metres (game scale)
bk.max_ray_distance = 0.05
bk.margin = 2
# sentinel: texels no bake ray reaches stay magenta, so stage6_body.py can find and fill exactly those
img.pixels.foreach_set(np.tile(np.array([1.0, 0.0, 1.0, 1.0], np.float32), PX * PX))
first = True
for name, ob in objs.items():
    if not int(d[f"{name}_bake"]):
        continue
    bpy.ops.object.select_all(action="DESELECT")
    src = sources["longyi" if name == "Student_Longyi" else "body"]
    src.select_set(True)
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"}, use_clear=False)
    first = False
OUT.mkdir(parents=True, exist_ok=True)
img.filepath_raw = str((OUT / "bake_raw.png").resolve())
img.file_format = "PNG"
img.save()
out = {}
for name, ob in objs.items():
    uv = np.zeros(len(ob.data.loops) * 2)
    ob.data.uv_layers.active.data.foreach_get("uv", uv)
    out[f"{name}_uv"] = uv.reshape(-1, 2)
    lv = np.zeros(len(ob.data.loops), int)
    ob.data.loops.foreach_get("vertex_index", lv)
    out[f"{name}_loopvert"] = lv
np.savez(OUT / "uv.npz", **out)
print("STAGE6_BAKE", OUT, {n: len(o.data.polygons) for n, o in objs.items()})
