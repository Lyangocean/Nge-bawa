"""Blender (headless): build the isolated Stage 7A rigged source from the approved 6B GLB and rig_data.npz.

    blender --background --factory-startup --python Art/Scripts/stage7a_build_blend.py -- <scratch_dir>

Writes Art/Blockout/stage7a/student_stage7a_rig.blend (images packed) and, for validation only,
<scratch_dir>/blender_export.glb (Blender's own glTF export of the same rig). Prints STAGE7A_BLEND {json}.
Nothing outside Art/Blockout/stage7a/ and the scratch folder is written.
"""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SCR = Path(argv[0]).resolve()
SCR.mkdir(parents=True, exist_ok=True)
ROOT = Path(__file__).resolve().parents[2]
B6 = ROOT / "Art" / "Blockout" / "stage6b"
OUT = ROOT / "Art" / "Blockout" / "stage7a"
D = np.load(OUT / "rig_data.npz")
names = [str(x) for x in D["names"]]
nodes = [str(x) for x in D["node_names"]]
rep: dict = {}

bpy.ops.wm.read_factory_settings(use_empty=True)
try:
    bpy.ops.import_scene.gltf(filepath=str(B6 / "student_stage6b.glb"), merge_vertices=False)
except TypeError:
    bpy.ops.import_scene.gltf(filepath=str(B6 / "student_stage6b.glb"))
scene = bpy.context.scene
objs = {o.name.split(".")[0]: o for o in scene.objects if o.type == "MESH"}
assert set(nodes) <= set(objs), (nodes, list(objs))


def g2b(p: np.ndarray) -> np.ndarray:
    return np.stack([p[:, 0], -p[:, 2], p[:, 1]], 1)


# vertex correspondence (the importer keeps one Blender vertex per glTF vertex; verified, else KD match)
corr: dict = {}
for n in nodes:
    o = objs[n]
    assert np.abs(np.array(o.matrix_world) - np.eye(4)).max() < 1e-9, (n, "imported with an object transform")
    V = np.array([v.co[:] for v in o.data.vertices])
    G = g2b(D[f"{n}_pos"].astype(float))
    if len(V) == len(G) and np.abs(V - G).max() < 1e-6:
        corr[n] = np.arange(len(V))
        rep.setdefault("vertex_order", {})[n] = "identical"
    else:
        from mathutils.kdtree import KDTree
        kd = KDTree(len(G))
        for i, p in enumerate(G):
            kd.insert(Vector(p), i)
        kd.balance()
        idx, dmax = [], 0.0
        for p in V:
            _, i, d = kd.find(Vector(p))
            idx.append(i)
            dmax = max(dmax, d)
        corr[n] = np.array(idx)
        rep.setdefault("vertex_order", {})[n] = f"matched by position, max {dmax:.2e} m"

# armature (production conventions: align_roll per bone)
ad = bpy.data.armatures.new("MyanmarStudent_Armature")
arm = bpy.data.objects.new("MyanmarStudent_Armature", ad)
scene.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
eb = ad.edit_bones
for i, nm in enumerate(names):
    b = eb.new(nm)
    b.head = Vector(D["heads"][i])
    b.tail = Vector(D["tails"][i])
    b.align_roll(Vector(D["aligns"][i]))
for i, nm in enumerate(names):
    p = str(D["parents"][i])
    if p:
        eb[nm].parent = eb[p]
        eb[nm].use_connect = bool(D["connected"][i])
for nm in names:
    eb[nm].use_deform = True
bpy.ops.object.mode_set(mode="OBJECT")

# bone matrices: Blender's against the matrices the GLB was written with (Y along the bone, Z toward align)
dm = 0.0
for i, nm in enumerate(names):
    h, t, a = (np.array(D[k][i], float) for k in ("heads", "tails", "aligns"))
    y = (t - h) / np.linalg.norm(t - h)
    z = a - (a @ y) * y
    z /= np.linalg.norm(z)
    x = np.cross(y, z)
    M = np.array(ad.bones[nm].matrix_local)
    dm = max(dm, float(np.abs(M[:3, 0] - x).max()), float(np.abs(M[:3, 1] - y).max()),
             float(np.abs(M[:3, 2] - z).max()), float(np.abs(M[:3, 3] - h).max()))
rep["bone_matrix_max_difference_vs_glb"] = dm

# vertex groups, armature modifier, parenting
for n in nodes:
    o = objs[n]
    W = D[f"{n}_W"][corr[n]]
    for j in np.where(W.max(0) > 0)[0]:
        vg = o.vertex_groups.new(name=names[j])
        col = W[:, j]
        for w in np.unique(col[col > 0]):
            vg.add([int(v) for v in np.where(col == w)[0]], float(w), "REPLACE")
    mod = o.modifiers.new("Armature", "ARMATURE")
    mod.object = arm
    o.parent = arm
    o.matrix_parent_inverse = arm.matrix_world.inverted()

# Hitched shape key on the longyi
ly = objs["Student_Longyi"]
ly.shape_key_add(name="Basis", from_mix=False)
sk = ly.shape_key_add(name="Hitched", from_mix=False)
dl = g2b(D["hitch_game"].astype(float))[corr["Student_Longyi"]]
for i, v in enumerate(ly.data.vertices):
    sk.data[i].co = v.co + Vector(dl[i])
sk.value = 0.0

# checks: normalised groups; evaluated mesh at the rest pose equals the 6B positions
wsum_err, maxinf = 0.0, 0
for n in nodes:
    o = objs[n]
    for v in o.data.vertices:
        ws = [g.weight for g in v.groups if g.weight > 0]
        wsum_err = max(wsum_err, abs(sum(ws) - 1.0))
        maxinf = max(maxinf, len(ws))
rep["groups_max_sum_error"] = wsum_err
rep["groups_max_influences"] = maxinf
dg = bpy.context.evaluated_depsgraph_get()
rest = {}
for n in nodes:
    o = objs[n]
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    E = np.array([v.co[:] for v in me.vertices])
    B = np.array([v.co[:] for v in o.data.vertices])
    rest[n] = float(np.abs(E - B).max())
    ev.to_mesh_clear()
rep["rest_pose_evaluated_max_offset_m"] = rest
sk.value = 1.0
dg.update()
ev = ly.evaluated_get(dg)
me = ev.to_mesh()
E = np.array([v.co[:] for v in me.vertices])
B = np.array([v.co[:] for v in ly.data.vertices])
rep["hitched_evaluated_max_offset_m"] = float(np.linalg.norm(E - B, axis=1).max())
ev.to_mesh_clear()
sk.value = 0.0
rep["bones"] = len(ad.bones)
rep["objects"] = {n: {"vertices": len(objs[n].data.vertices), "groups": len(objs[n].vertex_groups)} for n in nodes}

# save the isolated source (images packed so the file stands alone)
try:
    bpy.ops.file.pack_all()
except RuntimeError as e:
    rep["pack_all"] = str(e)
blend = OUT / "student_stage7a_rig.blend"
bpy.context.preferences.filepaths.save_version = 0      # no .blend1 backup next to the deliverable
bpy.ops.wm.save_as_mainfile(filepath=str(blend), compress=True)
rep["blend"] = str(blend.relative_to(ROOT))

# Blender's own export of the same rig, for comparison with the hand-written GLB (validation only)
kw = dict(filepath=str(SCR / "blender_export.glb"), export_format="GLB", export_skins=True, export_morph=True,
          export_animations=False, export_def_bones=True, export_yup=True, export_apply=False)
try:
    bpy.ops.export_scene.gltf(**kw)
except TypeError:
    kw.pop("export_def_bones")
    bpy.ops.export_scene.gltf(**kw)
rep["blender_export"] = str(SCR / "blender_export.glb")

# the hand-written GLB imports into Blender with its skeleton, groups and shape key
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(OUT / "student_stage7a_rig.glb"))
arms = [o for o in bpy.context.scene.objects if o.type == "ARMATURE"]
ms = [o for o in bpy.context.scene.objects if o.type == "MESH"]
lyi = next(o for o in ms if o.name.startswith("Student_Longyi"))
rep["reimport_rig_glb"] = {"armatures": len(arms), "bones": len(arms[0].data.bones) if arms else 0,
                           "meshes": len(ms), "meshes_with_armature_modifier":
                               sum(any(m.type == "ARMATURE" for m in o.modifiers) for o in ms),
                           "longyi_shape_keys": [k.name for k in lyi.data.shape_keys.key_blocks] if lyi.data.shape_keys else []}
rep["blender_export"] = "scratch (validation only)"
(OUT / "stats_blend.json").write_text(json.dumps(rep, indent=1))
print("STAGE7A_BLEND " + json.dumps(rep))
