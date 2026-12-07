"""Blender (headless): Stage 7B static deformation tests on an ISOLATED copy of the Stage 7A rig.

    blender --background --factory-startup --python Art/Scripts/stage7b_pose_test.py -- <out_dir> <tier> <job> [ids]

tier: low | high (poses from stage7b_poses.py).  ids: optional comma list to restrict.
job "build":  poses each test, stores it as an action (fake user) in Art/Blockout/stage7b/student_stage7b_posetest.blend,
              and dumps the evaluated (armature + shape key) vertex positions for Hitched 0 and 1 to <out_dir>/posed/.
              The armature's bones, the meshes, weights, shape keys and materials are never edited: only pose data.
              The file is saved at the rest pose with no action assigned.
job "render": opens the test file read-only (never saved) and renders textured / clay / wire evidence:
              full figure (the stage6_render.py set-up: EEVEE, AgX, 3 area lights, 800 px, ortho 1.55),
              close-ups that follow the posed joints, longyi views at Hitched 0 and 1, and gameplay scale
              (character about 172 px tall).
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
OUT, TIER, JOB = Path(argv[0]).resolve(), argv[1], argv[2]
IDS = set(argv[3].split(",")) if len(argv) > 3 and argv[3] else None
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Art" / "Scripts"))
import stage7b_poses as PZ  # noqa: E402

import os  # noqa: E402
TEST = Path(os.environ.get("S7B_BLEND", ROOT / "Art" / "Blockout" / "stage7b" / "student_stage7b_posetest.blend"))
NOSAVE = os.environ.get("S7B_NOSAVE") == "1" or TIER.endswith("sweep")
OUT.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(TEST))
scene = bpy.context.scene
arm = bpy.data.objects["MyanmarStudent_Armature"]
assert np.abs(np.array(arm.matrix_world) - np.eye(4)).max() < 1e-9
meshes = {o.name.split(".")[0]: o for o in scene.objects if o.type == "MESH" and o.find_armature() == arm}
ly = meshes["Student_Longyi"]
POSES = [p for p in PZ.POSES if p["tier"] == TIER and (IDS is None or p["id"] in IDS)]
bones = arm.data.bones


# ---- posing ---------------------------------------------------------------------------------------
def reset() -> None:
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1.0, 0.0, 0.0, 0.0)
        pb.location = (0.0, 0.0, 0.0)
        pb.scale = (1.0, 1.0, 1.0)


def apply(ops: list) -> dict:
    """rest-frame rotations composed per bone, converted to each bone's local pose rotation."""
    reset()
    acc: dict = {}
    for op in ops:
        kind, b = op[0], op[1]
        bn = bones[b]
        R = bn.matrix_local.to_3x3()
        q = acc.get(b, Quaternion())
        cur = (q @ (R @ Vector((0.0, 1.0, 0.0)))).normalized()
        if kind == "rot":
            dq = Quaternion(Vector(op[2]).normalized(), math.radians(op[3]))
        elif kind == "swing":
            ax = cur.cross(Vector(op[2]).normalized())
            if ax.length < 1e-8:
                continue
            dq = Quaternion(ax.normalized(), math.radians(op[3]))
        elif kind == "aim":
            dq = cur.rotation_difference(Vector(op[2]).normalized())
        elif kind == "curl":
            dq = Quaternion((q @ (R @ Vector((1.0, 0.0, 0.0)))).normalized(), math.radians(op[2]))
        elif kind == "spread":
            away = bn.head_local - bones[op[2]].head_local
            away = (away - away.dot(cur) * cur).normalized()
            dq = Quaternion(cur.cross(away).normalized(), math.radians(op[3]))
        else:
            raise ValueError(kind)
        acc[b] = dq @ q
    for b, q in acc.items():
        R = bones[b].matrix_local.to_3x3()
        arm.pose.bones[b].rotation_quaternion = (R.transposed() @ q.to_matrix() @ R).to_quaternion()
    return acc


def set_hitched(v: float) -> None:
    for o in scene.objects:
        if o.type == "MESH" and o.data.shape_keys and "Hitched" in o.data.shape_keys.key_blocks:
            o.data.shape_keys.key_blocks["Hitched"].value = v


def evaluated(o) -> np.ndarray:
    dg = bpy.context.evaluated_depsgraph_get()
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    P = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", P)
    ev.to_mesh_clear()
    return P.reshape(-1, 3)


def update() -> None:
    bpy.context.view_layer.update()


REST_SOLE = None


def pose(p: dict) -> float:
    """apply pose p and, if it stands, move the root so the lowest sandal vertex stays at the rest height."""
    global REST_SOLE
    if REST_SOLE is None:
        reset()
        set_hitched(0.0)
        update()
        REST_SOLE = float(evaluated(meshes["Student_FlipFlops"])[:, 2].min())
    apply(p["ops"])
    update()
    dz = 0.0
    if p.get("ground", True):
        dz = REST_SOLE - float(evaluated(meshes["Student_FlipFlops"])[:, 2].min())
        R0 = bones["root"].matrix_local.to_3x3()
        arm.pose.bones["root"].location = R0.transposed() @ Vector((0.0, 0.0, dz))
        update()
    return dz


# ---- build: actions + evaluated positions ---------------------------------------------------------
if JOB == "build":
    PD = OUT / "posed"
    PD.mkdir(exist_ok=True)
    reset()
    set_hitched(0.0)
    update()
    topo = {}
    for n, o in meshes.items():
        o.data.calc_loop_triangles()
        T = np.empty(len(o.data.loop_triangles) * 3, np.int64)
        o.data.loop_triangles.foreach_get("vertices", T)
        topo[f"{n}_tris"] = T.reshape(-1, 3)
        B = np.empty(len(o.data.vertices) * 3)
        o.data.vertices.foreach_get("co", B)
        topo[f"{n}_base"] = B.reshape(-1, 3)
        topo[f"{n}_rest"] = evaluated(o)
    names = [b.name for b in bones]
    topo["bone_names"] = np.array(names)
    topo["rest_heads"] = np.array([b.head_local[:] for b in bones])
    topo["rest_tails"] = np.array([b.tail_local[:] for b in bones])
    if not TIER.endswith("sweep"):
        np.savez_compressed(OUT / "topology.npz", **topo)
    ad = arm.animation_data_create()
    log = {}
    for p in POSES:
        dz = pose(p)
        rec = {"root_dz_m": dz, "name": p["name"]}
        for h in (0.0, 1.0):
            set_hitched(h)
            update()
            D = {n: evaluated(o) for n, o in meshes.items()}
            D["heads"] = np.array([arm.pose.bones[b].head[:] for b in names])
            D["tails"] = np.array([arm.pose.bones[b].tail[:] for b in names])
            D["skin"] = np.array([np.array(arm.pose.bones[b].matrix @ bones[b].matrix_local.inverted()) for b in names])
            np.savez_compressed(PD / f"{p['id']}_h{int(h)}.npz", **D)
        set_hitched(0.0)
        # store the pose as an action (one key at frame 1) so the test file carries every test pose
        if NOSAVE:               # analysis sweeps (and no-save runs) are measured only, never stored
            log[p["id"]] = rec
            continue
        try:
            act = bpy.data.actions.get(f"7B_{p['id']}") or bpy.data.actions.new(f"7B_{p['id']}")
            act.use_fake_user = True
            ad.action = act
            for pb in arm.pose.bones:
                pb.keyframe_insert("rotation_quaternion", frame=1)
            arm.pose.bones["root"].keyframe_insert("location", frame=1)
            ad.action = None
            rec["action"] = act.name
        except Exception as e:  # noqa: BLE001
            rec["action_error"] = str(e)
        log[p["id"]] = rec
    # leave the file at the rest pose, no action assigned; keep the pose definitions inside it
    ad.action = None
    reset()
    set_hitched(0.0)
    update()
    rest_ok = {n: float(np.abs(evaluated(o) - topo[f"{n}_base"]).max()) for n, o in meshes.items()}
    txt = bpy.data.texts.get("stage7b_poses.py") or bpy.data.texts.new("stage7b_poses.py")
    txt.from_string((ROOT / "Art" / "Scripts" / "stage7b_poses.py").read_text(encoding="utf-8"))
    bpy.context.preferences.filepaths.save_version = 0
    if not NOSAVE:
        bpy.ops.wm.save_as_mainfile(filepath=str(TEST), compress=True)
    out = {"tier": TIER, "poses": log, "rest_after_save_max_offset_m": rest_ok,
           "actions_in_file": sorted(a.name for a in bpy.data.actions if a.name.startswith("7B_"))}
    (OUT / f"build_{TIER}.json").write_text(json.dumps(out, indent=1))
    print("STAGE7B_BUILD " + json.dumps(out)[:600])

# ---- render -----------------------------------------------------------------------------------------
if JOB == "render":
    RD = OUT / "renders"
    RD.mkdir(exist_ok=True)
    orig = {o.name: list(o.data.materials) for o in meshes.values()}
    clay = bpy.data.materials.new("Clay7B")
    clay.use_nodes = True
    b_ = next(n for n in clay.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b_.inputs["Base Color"].default_value = (0.42, 0.42, 0.42, 1.0)
    b_.inputs["Roughness"].default_value = 0.6
    wire_m = bpy.data.materials.new("Wire7B")
    wire_m.use_nodes = True
    wb = next(n for n in wire_m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    wb.inputs["Base Color"].default_value = (0.02, 0.05, 0.25, 1.0)
    engines = [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    scene.render.engine = next(e for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE") if e in engines)
    try:
        scene.view_settings.view_transform = "AgX"
    except TypeError:
        pass
    scene.render.film_transparent = True
    world = bpy.data.worlds.new("W7B")
    scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.55, 0.55, 0.58, 1.0)
    bg.inputs["Strength"].default_value = 0.45
    lights = bpy.data.objects.new("Lights7B", None)
    scene.collection.objects.link(lights)
    for name, loc, energy, size in (("Key", (-2.6, -3.6, 3.4), 900.0, 2.2), ("Fill", (3.0, -3.0, 1.4), 300.0, 3.0),
                                    ("Rim", (0.6, 3.6, 3.0), 600.0, 1.6)):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy, ld.size = energy, size
        lo_ = bpy.data.objects.new(name, ld)
        lo_.location = loc
        lo_.rotation_euler = (Vector((0, 0, 0.7)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        lo_.parent = lights
        scene.collection.objects.link(lo_)
    cam_d = bpy.data.cameras.new("Cam7B")
    cam_d.type = "ORTHO"
    cam_d.clip_end = 50.0
    cam = bpy.data.objects.new("Cam7B", cam_d)
    scene.collection.objects.link(cam)
    scene.camera = cam
    # wire copies keep the armature modifier and their own copy of the shape keys
    wires = {}
    for n, o in meshes.items():
        if n.startswith(("Student_Hair", "Student_FaceOverlay")):
            continue
        w = o.copy()
        w.data = o.data.copy()
        w.data.materials.clear()
        w.data.materials.append(wire_m)
        mod = w.modifiers.new("wf", "WIREFRAME")
        mod.thickness = 0.0012
        mod.use_replace = True
        mod.use_even_offset = False
        scene.collection.objects.link(w)
        wires[n] = w

    def set_mode(mode: str, hide: tuple = ()) -> None:
        for n, o in meshes.items():
            o.hide_render = n in hide or (mode != "textured" and n == "Student_FaceOverlay")
            o.data.materials.clear()
            for m in (orig[o.name] if mode == "textured" else [clay]):
                o.data.materials.append(m)
            if mode == "textured":
                for m in o.data.materials:
                    if m is not None and hasattr(m, "surface_render_method"):
                        m.surface_render_method = "DITHERED"
        for n, w in wires.items():
            w.hide_render = mode != "wire" or n in hide

    def shoot(path: Path, yaw: float, pitch: float, target: Vector, size: float, res: int) -> None:
        scene.render.resolution_x = scene.render.resolution_y = res
        cam_d.ortho_scale = size
        y, p = math.radians(yaw), math.radians(pitch)
        d = Vector((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)))
        lights.rotation_euler = (0, 0, math.atan2(d.x, -d.y))
        cam.location = target + d * 8.0
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(path)
        bpy.ops.render.render(write_still=True)

    FULL = [("front", 0, 0), ("side", 90, 0), ("threequarter", 35, 0)]
    FULL_T = Vector((0.0, 0.0, 0.72))

    def zone(z: str) -> tuple:
        """(target, size, views, bare) for a close-up following the posed joint; s = +1 left, -1 right."""
        part, s_ = (z.split(".") + ["L"])[:2]
        s = 1.0 if s_ == "L" else -1.0
        pb = arm.pose.bones
        if part == "shoulder":
            return pb[f"upper_arm.{s_}"].head, 0.30, [("front", 15 * s, 8), ("side", 90 * s, 15), ("under", 55 * s, -35)], False
        if part == "elbow":
            return pb[f"forearm.{s_}"].head, 0.24, [("front", 10 * s, 5), ("side", 90 * s, 0), ("back", 165 * s, 0)], False
        if part == "hand":
            h = pb[f"hand.{s_}"]
            return h.head.lerp(h.tail, 0.6), 0.20, [("front", 15 * s, 0), ("out", 90 * s, 0), ("in", -60 * s, 10)], False
        if part == "knee":
            return pb[f"shin.{s_}"].head, 0.42, [("front", 20 * s, 0), ("side", 90 * s, 0), ("threequarter", 45 * s, 10)], True
        if part == "hip":
            return pb[f"thigh.{s_}"].head, 0.46, [("front", 20 * s, 0), ("side", 90 * s, 0), ("threequarter", 45 * s, 10)], True
        if part == "ankle":
            return pb[f"foot.{s_}"].head, 0.28, [("front", 30 * s, 15), ("side", 90 * s, 5)], False
        if part == "neck":
            return pb["neck"].head + Vector((0, 0, 0.02)), 0.32, [("front", 0, 10), ("threequarter", 35, 5), ("side", 90, 5),
                                                                  ("back", 180, 20)], False
        raise ValueError(z)

    index = {}
    for p in POSES:
        pid = p["id"]
        pose(p)
        files = []
        for h in ((0.0, 1.0) if p["legs"] else (0.0,)):
            set_hitched(h)
            update()
            tag = f"h{int(h)}"
            for mode in (("textured",) if os.environ.get("S7B_LIGHT") == "1" else ("textured", "clay")):
                set_mode(mode)
                for v, yaw, pitch in FULL:
                    f = RD / f"{pid}_{tag}_full_{mode}_{v}.png"
                    shoot(f, yaw, pitch, FULL_T, 1.55, 800)
                    files.append(f.name)
            set_mode("textured")
            for v, yaw in (("front", 0), ("threequarter", 35)):
                f = RD / f"{pid}_{tag}_game_{v}.png"
                shoot(f, yaw, 0, FULL_T, 1.36 * 256 / 172, 256)
                files.append(f.name)
            if p["legs"] and os.environ.get("S7B_LIGHT") != "1":
                lt = (arm.pose.bones["hips"].head + Vector((0, 0, -0.13)))
                for mode in ("textured", "clay", "wire"):
                    set_mode(mode)
                    for v, yaw, pitch in (("front", 0, 0), ("side", 90, 0), ("threequarter", 35, 0), ("back", 180, 0), ("under", 20, -55)):
                        f = RD / f"{pid}_{tag}_longyi_{mode}_{v}.png"
                        shoot(f, yaw, pitch, lt, 0.70, 600)
                        files.append(f.name)
        set_hitched(0.0)
        update()
        for z in p["focus"]:
            tgt, size, views, bare = zone(z)
            tgt = tgt.copy()
            for mode, hide in (("clay", ()), ("wire", ()), ("textured", ())) + ((("clay", ("Student_Longyi",)),) if bare else ()):
                set_mode(mode, hide)
                for v, yaw, pitch in views:
                    f = RD / f"{pid}_h0_{z}{'_bare' if hide else ''}_{mode}_{v}.png"
                    shoot(f, yaw, pitch, tgt, size, 520)
                    files.append(f.name)
        index[pid] = files
        print("STAGE7B_RENDERED", pid, len(files), flush=True)
    (OUT / f"render_index_{TIER}.json").write_text(json.dumps(index, indent=1))
    print("STAGE7B_RENDER done", sum(len(v) for v in index.values()))
