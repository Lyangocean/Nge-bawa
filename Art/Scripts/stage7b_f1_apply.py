"""Blender (headless): apply the Stage 7B-F1 attempt-1 longyi weights to the ISOLATED candidate copy only.

    blender --background --factory-startup --python Art/Scripts/stage7b_f1_apply.py

Only the vertex groups of Student_Longyi change. Bones, meshes, other objects' groups, shape keys and materials are
checked unchanged. Writes Art/Blockout/stage7b_f1/apply_checks.json.
"""
import hashlib
import json
from pathlib import Path

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[2]
F1 = ROOT / "Art" / "Blockout" / "stage7b_f1"
BLEND = F1 / "student_stage7b_f1_candidate.blend"
D = np.load(F1 / "longyi_weights_attempt1.npz")
W, BN = D["W"], [str(x) for x in D["bone_names"]]
bpy.ops.wm.open_mainfile(filepath=str(BLEND))
arm = bpy.data.objects["MyanmarStudent_Armature"]
meshes = {o.name.split(".")[0]: o for o in bpy.data.objects if o.type == "MESH"}


def groups_hash(o) -> str:
    h = hashlib.sha256()
    names = [g.name for g in o.vertex_groups]
    for v in o.data.vertices:
        for g in v.groups:
            h.update(f"{v.index}:{names[g.group]}:{g.weight:.7f};".encode())
    return h.hexdigest()


def mesh_hash(o) -> str:
    P = np.empty(len(o.data.vertices) * 3)
    o.data.vertices.foreach_get("co", P)
    h = hashlib.sha256(P.tobytes())
    if o.data.shape_keys:
        for kb in o.data.shape_keys.key_blocks:
            K = np.empty(len(kb.data) * 3)
            kb.data.foreach_get("co", K)
            h.update(K.tobytes())
    return h.hexdigest()


bones_before = [(b.name, tuple(round(x, 9) for m in b.matrix_local for x in m)) for b in arm.data.bones]
before = {n: (groups_hash(o), mesh_hash(o), [m.name for m in o.data.materials]) for n, o in meshes.items()}
ly = meshes["Student_Longyi"]
assert len(ly.data.vertices) == len(W)
for g in list(ly.vertex_groups):
    ly.vertex_groups.remove(g)
for j in np.where(W.max(0) > 0)[0]:
    vg = ly.vertex_groups.new(name=BN[j])
    col = W[:, j]
    for w in np.unique(col[col > 0]):
        vg.add([int(i) for i in np.where(col == w)[0]], float(w), "REPLACE")
after = {n: (groups_hash(o), mesh_hash(o), [m.name for m in o.data.materials]) for n, o in meshes.items()}
bones_after = [(b.name, tuple(round(x, 9) for m in b.matrix_local for x in m)) for b in arm.data.bones]
# read back
R = np.zeros_like(W)
gi = {g.index: BN.index(g.name) for g in ly.vertex_groups}
for v in ly.data.vertices:
    for g in v.groups:
        R[v.index, gi[g.group]] = g.weight
dg = bpy.context.evaluated_depsgraph_get()
ev = ly.evaluated_get(dg)
me = ev.to_mesh()
E = np.empty(len(me.vertices) * 3)
me.vertices.foreach_get("co", E)
ev.to_mesh_clear()
B = np.empty(len(ly.data.vertices) * 3)
ly.data.vertices.foreach_get("co", B)
rep = {"longyi_groups": [g.name for g in ly.vertex_groups], "readback_max_diff": float(np.abs(R - W).max()),
       "max_influences": int((R > 0).sum(1).max()), "sum_error": float(np.abs(R.sum(1) - 1).max()),
       "zero_weight_vertices": int((R.sum(1) == 0).sum()), "rest_pose_max_offset_m": float(np.abs(E - B).max()),
       "bones_unchanged": bones_before == bones_after,
       "other_meshes_unchanged": all(before[n] == after[n] for n in meshes if n != "Student_Longyi"),
       "longyi_geometry_shape_keys_materials_unchanged": before["Student_Longyi"][1:] == after["Student_Longyi"][1:],
       "longyi_groups_changed": before["Student_Longyi"][0] != after["Student_Longyi"][0]}
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(BLEND), compress=True)
(F1 / "apply_checks.json").write_text(json.dumps(rep, indent=1))
print("STAGE7B_F1_APPLY " + json.dumps(rep))
