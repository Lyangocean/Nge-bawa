"""Blender (headless): Stage 6 review renders. Isolated.

    blender --background --factory-startup --python Art/Scripts/stage6_render.py -- <model.glb> <out_dir> <preset> [modes] [hide] [quads]

preset: a key of PRESETS (views below). modes: comma list of textured, clay, wire (default all three).
hide: comma list of node-name prefixes not to render (e.g. Student_Longyi to show the legs and hips).
quads: comma list of node-name prefixes whose wireframe is drawn with the triangle pairs rejoined into quads
(glTF can only store triangles; the Stage 6 body and longyi are built as quads).
As stage5_closeup_render.py: every mesh is shaded with the normals it was exported with, the face
overlay is hidden in clay and wire, "wire" = clay with the edges drawn on top. Targets are glTF/game
coordinates (metres, +Y up, the character faces +Z, his left is +X); the model is not rescaled, so
every candidate with the same soles and height frames identically.
"""
import math
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT, PRESET = Path(argv[0]).resolve(), Path(argv[1]).resolve(), argv[2]
MODES = argv[3].split(",") if len(argv) > 3 and argv[3] else ["textured", "clay", "wire"]
HIDE = [h for h in argv[4].split(",") if h] if len(argv) > 4 else []
QUADS = [q for q in argv[5].split(",") if q] if len(argv) > 5 else []   # node prefixes drawn as quads in "wire"

# (name, yaw deg (0 = front, +90 = his left side), pitch deg, target (game x, y, z), ortho size)
FULL = [("front", 0, 0, (0, 0.72, 0), 1.55), ("left", 90, 0, (0, 0.72, 0), 1.55), ("back", 180, 0, (0, 0.72, 0), 1.55),
        ("threequarter", 35, 0, (0, 0.72, 0), 1.55)]
PRESETS = {
    "full": FULL,
    "torso": [("front", 0, 0, (0, 0.72, 0), 0.55), ("threequarter", 35, 0, (0, 0.72, 0), 0.55), ("left", 90, 0, (0, 0.72, 0), 0.55),
              ("back", 180, 0, (0, 0.72, 0), 0.55)],
    "shoulder": [("shoulder_front", 20, 8, (0.17, 0.70, 0.0), 0.28), ("shoulder_side", 90, 15, (0.17, 0.70, 0.0), 0.28),
                 ("shoulder_under", 55, -35, (0.17, 0.66, 0.0), 0.28)],
    "elbow": [("elbow_front", 15, 0, (0.23, 0.62, 0.0), 0.22), ("elbow_back", 165, 0, (0.23, 0.62, 0.0), 0.22)],
    "hand": [("hand_front", 15, 0, (0.31, 0.50, 0.0), 0.20), ("hand_out", 90, 0, (0.31, 0.50, 0.0), 0.20),
             ("hand_in", -70, 0, (0.31, 0.50, 0.0), 0.20), ("hand_back", 170, 0, (0.31, 0.50, 0.0), 0.20)],
    "hip": [("hip_front", 0, 0, (0, 0.45, 0), 0.55), ("hip_side", 90, 0, (0, 0.45, 0), 0.55), ("hip_low", 30, -30, (0, 0.42, 0), 0.55)],
    "knee": [("knee_front", 20, 0, (0.09, 0.28, 0.0), 0.40), ("knee_side", 90, 0, (0.09, 0.28, 0.0), 0.40)],
    "feet": [("feet_front", 25, 15, (0, 0.05, 0.03), 0.40), ("feet_side", 90, 10, (0.1, 0.05, 0.03), 0.40)],
    "longyi": [("longyi_front", 0, 0, (0, 0.38, 0), 0.62), ("longyi_threequarter", 35, 0, (0, 0.38, 0), 0.62),
               ("longyi_side", 90, 0, (0, 0.38, 0), 0.62), ("longyi_back", 180, 0, (0, 0.38, 0), 0.62),
               ("longyi_under", 20, -60, (0, 0.30, 0), 0.62)],
    "neck": [("neck_front", 0, 0, (0, 0.85, 0.02), 0.22), ("neck_threequarter", 35, 0, (0, 0.85, 0.02), 0.22),
             ("neck_low", 20, -25, (0, 0.85, 0.02), 0.22)],
    "ears": [("ear_side", 90, 0, (0.12, 1.0, -0.02), 0.18), ("ear_back", 140, 0, (0.12, 1.0, -0.02), 0.18),
             ("ear_front", 40, 0, (0.12, 1.0, -0.02), 0.18)],
    # Stage 6B close-ups
    "waist": [("waist_front", 0, 5, (0, 0.53, 0), 0.30), ("waist_threequarter", 40, 5, (0, 0.53, 0), 0.30),
              ("waist_side", 90, 5, (0, 0.53, 0), 0.30), ("waist_back", 180, 5, (0, 0.53, 0), 0.30)],
    "knot": [("knot_front", 0, 0, (0, 0.55, 0.08), 0.16), ("knot_side", 80, 0, (0, 0.55, 0.08), 0.16),
             ("knot_low", 30, -35, (0, 0.55, 0.08), 0.16)],
    "collar": [("collar_front", 15, 10, (0, 0.84, 0.0), 0.30), ("collar_back", 180, 20, (0, 0.84, 0.0), 0.30),
               ("collar_shoulder", 70, 25, (0.06, 0.82, 0.0), 0.26)],
    "face": [("face_front", 0, 0, (0, 1.0, 0.1), 0.34), ("face_threequarter", 30, 0, (0, 1.0, 0.1), 0.34)],
    "toes": [("toes_top", 15, 50, (0.1, 0.06, 0.07), 0.16), ("toes_front", 30, 15, (0.1, 0.06, 0.07), 0.16)],
    "flap": [("flap_front", -10, 0, (0, 0.30, 0), 0.40), ("flap_right", -45, 0, (0, 0.30, 0), 0.40)],
}
VIEWS = PRESETS[PRESET]
OUT.mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.import_scene.gltf(filepath=str(SRC))
meshes = [o for o in scene.objects if o.type == "MESH"]
for o in meshes:
    if any(o.name.split(".")[0].startswith(h) for h in HIDE):
        o.hide_render = True
meshes = [o for o in meshes if not o.hide_render]


def g2b(p) -> Vector:  # glTF (x, y up, z front) -> Blender (x, -z, y); front = -Y
    return Vector((p[0], -p[2], p[1]))


orig = {o.name: list(o.data.materials) for o in meshes}
clay = bpy.data.materials.new("Clay")
clay.use_nodes = True
b = next(n for n in clay.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
b.inputs["Base Color"].default_value = (0.42, 0.42, 0.42, 1.0)
b.inputs["Roughness"].default_value = 0.6
clay.use_backface_culling = False
wire_m = bpy.data.materials.new("Wire")
wire_m.use_nodes = True
wb = next(n for n in wire_m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
wb.inputs["Base Color"].default_value = (0.02, 0.05, 0.25, 1.0)

engines = [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
scene.render.engine = next(e for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE") if e in engines)
try:
    scene.view_settings.view_transform = "AgX"
except TypeError:
    pass
scene.render.resolution_x = scene.render.resolution_y = 800
scene.render.film_transparent = True
world = bpy.data.worlds.new("W")
scene.world = world
world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs["Color"].default_value = (0.55, 0.55, 0.58, 1.0)
bg.inputs["Strength"].default_value = 0.45
lights = bpy.data.objects.new("Lights", None)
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
cam_d = bpy.data.cameras.new("Cam")
cam_d.type = "ORTHO"
cam_d.clip_end = 50.0
cam = bpy.data.objects.new("Cam", cam_d)
scene.collection.objects.link(cam)
scene.camera = cam
wires = []
for mode in MODES:
    for w in wires:
        bpy.data.objects.remove(w, do_unlink=True)
    wires = []
    for o in meshes:
        o.hide_render = mode != "textured" and o.name.split(".")[0] == "Student_FaceOverlay"
        o.data.materials.clear()
        for m in (orig[o.name] if mode == "textured" else [clay]):
            o.data.materials.append(m)
        if mode == "textured":
            for m in o.data.materials:
                if m is not None and hasattr(m, "surface_render_method"):
                    m.surface_render_method = "DITHERED"
        if mode == "wire" and not o.name.startswith(("Student_Hair", "Student_FaceOverlay")):
            w = o.copy()
            w.data = o.data.copy()
            w.data.materials.clear()
            w.data.materials.append(wire_m)
            if any(o.name.startswith(q) for q in QUADS):
                # glTF stores triangles: rejoin each designed quad (split on its diagonal at export)
                bm = bmesh.new()
                bm.from_mesh(w.data)
                bmesh.ops.join_triangles(bm, faces=bm.faces[:], angle_face_threshold=math.radians(40),
                                         angle_shape_threshold=math.radians(40))
                bm.to_mesh(w.data)
                bm.free()
            mod = w.modifiers.new("wf", "WIREFRAME")
            mod.thickness = 0.0012
            mod.use_replace = True
            mod.use_even_offset = False
            scene.collection.objects.link(w)
            wires.append(w)
    for name, yaw, pitch, tgt, size in VIEWS:
        cam_d.ortho_scale = size
        y, p = math.radians(yaw), math.radians(pitch)
        d = Vector((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)))
        lights.rotation_euler = (0, 0, math.atan2(d.x, -d.y))
        target = g2b(tgt)
        cam.location = target + d * 8.0
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(OUT / f"{mode}_{name}.png")
        bpy.ops.render.render(write_still=True)
print("STAGE6_RENDER", OUT)
