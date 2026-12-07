"""Blender (headless): Stage 7A evidence renders from the rigged source (read-only: the .blend is never saved).

    blender --background --factory-startup --python Art/Scripts/stage7a_render.py -- <out_dir> <job>

job "skeleton": clay body + bones drawn as octahedra (two passes: body, bones; composited by the sheet step).
job "weights":  weight maps read back from the .blend's vertex groups, drawn as vertex colours (Workbench,
                studio light): a categorical map (each bone its colour, blended by weight) and heat maps
                (Blender's blue -> green -> red ramp) for each deforming region.
Views use the game frame (metres, +Y up, the character faces +Z, his left is +X), orthographic, as
stage6_render.py.
"""
import colorsys
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
OUT, JOB = Path(argv[0]).resolve(), argv[1]
OUT.mkdir(parents=True, exist_ok=True)
ROOT = Path(__file__).resolve().parents[2]
import os  # noqa: E402
bpy.ops.wm.open_mainfile(filepath=os.environ.get("S7A_BLEND", str(ROOT / "Art" / "Blockout" / "stage7a" / "student_stage7a_rig.blend")))
scene = bpy.context.scene
arm = bpy.data.objects["MyanmarStudent_Armature"]
names = [b.name for b in arm.data.bones]
meshes = {o.name.split(".")[0]: o for o in scene.objects if o.type == "MESH"}

engines = [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
scene.render.engine = "BLENDER_WORKBENCH"
scene.render.resolution_x = scene.render.resolution_y = 640
scene.render.film_transparent = True
sh = scene.display.shading
sh.light = "STUDIO"
sh.show_cavity = False
sh.show_shadows = False
try:
    scene.view_settings.view_transform = "Standard"
except TypeError:
    pass
cam_d = bpy.data.cameras.new("Cam7")
cam_d.type = "ORTHO"
cam_d.clip_end = 50.0
cam = bpy.data.objects.new("Cam7", cam_d)
scene.collection.objects.link(cam)
scene.camera = cam


def g2b(p) -> Vector:
    return Vector((p[0], -p[2], p[1]))


# (name, yaw deg (0 = front, +90 = his left side), pitch deg, target game xyz, ortho size)
VIEWS = {
    "full": [("front", 0, 0, (0, 0.70, 0), 1.50), ("left", 90, 0, (0, 0.70, 0), 1.50),
             ("back", 180, 0, (0, 0.70, 0), 1.50), ("threequarter", 35, 0, (0, 0.70, 0), 1.50)],
    "torso": [("front", 0, 0, (0, 0.66, 0), 0.62), ("left", 90, 0, (0, 0.66, 0), 0.62), ("back", 180, 0, (0, 0.66, 0), 0.62)],
    "neck": [("front", 0, 0, (0, 0.88, 0.0), 0.36), ("left", 90, 0, (0, 0.88, 0.0), 0.36), ("back", 180, 0, (0, 0.88, 0.0), 0.36)],
    "arm": [("front", 0, 0, (0.20, 0.60, 0), 0.48), ("back", 180, 0, (0.20, 0.60, 0), 0.48), ("under", 40, -40, (0.20, 0.60, 0), 0.48)],
    "hand": [("back_of_hand", 75, 10, (0.31, 0.48, 0.02), 0.20), ("palm", -105, 10, (0.31, 0.48, 0.02), 0.20),
             ("front", 0, 0, (0.31, 0.48, 0.02), 0.20)],
    "legs": [("front", 0, 0, (0, 0.30, 0), 0.72), ("left", 90, 0, (0, 0.30, 0), 0.72), ("back", 180, 0, (0, 0.30, 0), 0.72)],
    "feet": [("feet", 30, 20, (0.10, 0.06, 0.04), 0.34), ("feet_side", 90, 5, (0.10, 0.06, 0.04), 0.34)],
    "longyi": [("front", 0, 0, (0, 0.38, 0), 0.64), ("left", 90, 0, (0, 0.38, 0), 0.64), ("back", 180, 0, (0, 0.38, 0), 0.64)],
    "head": [("left", 90, 10, (0, 1.12, 0), 0.62), ("back", 160, 25, (0, 1.12, 0), 0.62)],
}


def shoot(view: tuple, path: Path) -> None:
    name, yaw, pitch, tgt, size = view
    cam_d.ortho_scale = size
    y, p = math.radians(yaw), math.radians(pitch)
    d = Vector((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)))
    target = g2b(tgt)
    cam.location = target + d * 8.0
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def show(only: list[str] | None = None, hide: tuple = ()) -> None:
    for n, o in meshes.items():
        o.hide_render = (only is not None and n not in only) or n in hide
    arm.hide_render = True


def weights_of(o) -> np.ndarray:
    W = np.zeros((len(o.data.vertices), len(names)), np.float32)
    gi = {g.index: names.index(g.name) for g in o.vertex_groups}
    for v in o.data.vertices:
        for g in v.groups:
            W[v.index, gi[g.group]] = g.weight
    return W


def set_colours(o, rgb: np.ndarray) -> None:
    name = "W7"
    if name in o.data.color_attributes:
        o.data.color_attributes.remove(o.data.color_attributes[name])
    a = o.data.color_attributes.new(name, "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.c_[rgb, np.ones(len(rgb))].astype(np.float32).ravel())
    o.data.color_attributes.active_color = a
    try:
        o.data.color_attributes.render_color_index = o.data.color_attributes.find(name)
    except AttributeError:
        pass


def heat(w: np.ndarray) -> np.ndarray:
    """Blender's weight ramp: 0 blue, 0.25 cyan, 0.5 green, 0.75 yellow, 1 red."""
    stops = np.array([[0.0, 0.0, 1.0], [0.0, 1.0, 1.0], [0.0, 1.0, 0.0], [1.0, 1.0, 0.0], [1.0, 0.0, 0.0]])
    x = np.clip(w, 0, 1) * 4
    i = np.minimum(x.astype(int), 3)
    f = (x - i)[:, None]
    c = stops[i] * (1 - f) + stops[i + 1] * f
    return c ** 2.2      # display-referred ramp -> linear colour attribute


def palette() -> dict:
    """one colour per bone; mirrored bones share a hue so symmetry reads at a glance."""
    fixed = {"hips": (0.85, 0.25, 0.25), "spine": (0.95, 0.65, 0.20), "chest": (0.40, 0.75, 0.30), "neck": (0.25, 0.55, 0.90),
             "head": (0.70, 0.45, 0.85), "hair_tuft.01": (0.95, 0.90, 0.30), "hair_tuft.02": (0.30, 0.85, 0.85),
             "shoulder": (0.95, 0.55, 0.70), "upper_arm": (0.30, 0.70, 0.95), "forearm": (0.95, 0.80, 0.25), "hand": (0.55, 0.85, 0.45),
             "thigh": (0.30, 0.65, 0.95), "shin": (0.95, 0.60, 0.25), "foot": (0.55, 0.85, 0.45), "toe": (0.85, 0.35, 0.75),
             "longyi.F": (0.95, 0.40, 0.30), "longyi.B": (0.30, 0.45, 0.95), "longyi.L": (0.35, 0.85, 0.40), "longyi.R": (0.90, 0.80, 0.25)}
    out = {}
    fingers = ["thumb", "f_index", "f_middle", "f_ring", "f_pinky"]
    for nm in names:
        base = nm.rsplit(".", 1)[0] if nm.endswith((".L", ".R")) else nm
        if nm in fixed:
            out[nm] = fixed[nm]
        elif base in fixed:
            out[nm] = fixed[base]
        elif base.split(".")[0] in fingers:
            f, seg = base.split(".")
            h = fingers.index(f) / 5.0
            out[nm] = colorsys.hsv_to_rgb(h, 0.75, (0.55, 0.8, 1.0)[int(seg) - 1])
        else:
            out[nm] = (0.6, 0.6, 0.6)
    return out


if JOB == "weights":
    sh.color_type = "VERTEX"
    W = {n: weights_of(o) for n, o in meshes.items()}
    pal = palette()
    P = np.array([pal[n] for n in names]) ** 2.2
    jobs = [  # (tag, bones summed / "cat", view set, meshes shown (None = all), hidden)
        ("categorical", "cat", "full", None, ("Student_FaceOverlay",)),
        ("categorical_nolongyi", "cat", "full", None, ("Student_FaceOverlay", "Student_Longyi")),
        ("hips", ["hips"], "torso", None, ("Student_FaceOverlay",)),
        ("spine", ["spine"], "torso", None, ("Student_FaceOverlay",)),
        ("chest", ["chest"], "torso", None, ("Student_FaceOverlay",)),
        ("neck", ["neck"], "neck", None, ("Student_FaceOverlay",)),
        ("head", ["head"], "neck", None, ()),
        ("shoulder_L", ["shoulder.L"], "arm", None, ("Student_FaceOverlay",)),
        ("upper_arm_L", ["upper_arm.L"], "arm", None, ("Student_FaceOverlay",)),
        ("forearm_L", ["forearm.L"], "arm", None, ("Student_FaceOverlay",)),
        ("hand_L", ["hand.L"], "hand", None, ()),
        ("fingers_L", "cat", "hand", None, ()),
        ("thigh_L", ["thigh.L"], "legs", None, ("Student_Longyi", "Student_FaceOverlay")),
        ("shin_L", ["shin.L"], "legs", None, ("Student_Longyi", "Student_FaceOverlay")),
        ("foot_toe_L", "cat", "feet", None, ("Student_Longyi",)),
        ("longyi_thigh_L", ["thigh.L"], "longyi", ["Student_Longyi"], ()),
        ("longyi_hips", ["hips"], "longyi", ["Student_Longyi"], ()),
        ("longyi_hem", "cat_hem", "longyi", ["Student_Longyi"], ()),
        ("hair_tuft", "cat", "head", None, ()),
    ]
    if os.environ.get("S7A_WJOBS") == "longyi":   # Stage 7B-F1: longyi weights only
        jobs = [(f"longyi_{b.replace('.', '_')}", [b], "longyi", ["Student_Longyi"], ()) for b in
                ("hips", "thigh.L", "shin.L", "thigh.R", "shin.R")] + [("longyi_cat", "cat", "longyi", ["Student_Longyi"], ()),
                                                                     ("longyi_hem", "cat_hem", "longyi", ["Student_Longyi"], ())]
    done = []
    for tag, bones, vs, only, hide in jobs:
        show(only, hide)
        for n, o in meshes.items():
            if o.hide_render:
                continue
            w = W[n]
            if bones == "cat":
                rgb = w @ P
            elif bones == "cat_hem":
                hem = [names.index(x) for x in ("longyi.F", "longyi.B", "longyi.L", "longyi.R")]
                s_ = w[:, hem].sum(1, keepdims=True)
                rgb = (w[:, hem] @ P[hem]) + (1 - s_) * np.array([0.08, 0.08, 0.10])
            else:
                rgb = heat(w[:, [names.index(b) for b in bones]].sum(1))
            set_colours(o, rgb)
        for v in VIEWS[vs]:
            shoot(v, OUT / f"w_{tag}_{v[0]}.png")
            done.append(f"w_{tag}_{v[0]}.png")
    (OUT / "weights_index.json").write_text(json.dumps({"files": done, "palette": {k: list(v) for k, v in pal.items()}}))

if JOB == "skeleton":
    # pass 1: the clay body (opaque); pass 2: bones only, as octahedra in their chain colours
    sh.color_type = "SINGLE"
    sh.single_color = (0.80, 0.78, 0.76)
    pal = palette()
    mat_bones = []
    import bmesh
    bcol = bpy.data.collections.new("Bones7")
    scene.collection.children.link(bcol)
    for b in arm.data.bones:
        h, t = arm.matrix_world @ b.head_local, arm.matrix_world @ b.tail_local
        L = (t - h).length
        r = max(0.0035, 0.09 * L)
        M = b.matrix_local
        x, z = Vector(M.col[0][:3]), Vector(M.col[2][:3])
        y = (t - h).normalized()
        bm = bmesh.new()
        base = h + y * (0.2 * L)
        vs = [bm.verts.new(h), bm.verts.new(t)] + [bm.verts.new(base + (x * math.cos(a) + z * math.sin(a)) * r)
                                                    for a in (0, math.pi / 2, math.pi, 1.5 * math.pi)]
        for k in range(4):
            a, c = vs[2 + k], vs[2 + (k + 1) % 4]
            bm.faces.new((vs[0], c, a))
            bm.faces.new((vs[1], a, c))
        me = bpy.data.meshes.new("bone_" + b.name)
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new("bone_" + b.name, me)
        ob.color = (*pal[b.name], 1.0)
        bcol.objects.link(ob)
        mat_bones.append(ob)
    for vs in ("full", "hand", "neck", "feet", "longyi"):
        for v in VIEWS[vs]:
            show(None, ("Student_FaceOverlay",))
            sh.color_type = "SINGLE"
            for ob in mat_bones:
                ob.hide_render = True
            shoot(v, OUT / f"s_body_{vs}_{v[0]}.png")
            for o in meshes.values():
                o.hide_render = True
            for ob in mat_bones:
                ob.hide_render = False
            sh.color_type = "OBJECT"
            shoot(v, OUT / f"s_bones_{vs}_{v[0]}.png")
print("STAGE7A_RENDER", JOB, OUT)
