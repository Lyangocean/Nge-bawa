"""Blender (headless): face/jaw/neck close-ups that show the mesh's own shading. Isolated.

    blender --background --factory-startup --python Art/Scripts/stage5_closeup_render.py -- <model.glb> <out_dir> [modes]

modes: comma list of textured, clay, wire (default all three).
Unlike feasibility_render.py's clay mode, nothing is forced smooth: each mesh is shaded with the
normals it was exported with (a mesh without NORMAL imports flat, as Godot also shades it), so
faceting shows exactly as it will in game. "wire" = clay with the edges drawn on top.
Views: front, three-quarter, side (his left), and low three-quarter looking up at the jaw and neck.
Framing as feasibility_render.py (model scaled to 1 m tall, centred), zoomed on the face and neck.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = Path(argv[0]).resolve(), Path(argv[1]).resolve()
MODES = argv[2].split(",") if len(argv) > 2 else ["textured", "clay", "wire"]
OUT.mkdir(parents=True, exist_ok=True)
scene = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.import_scene.gltf(filepath=str(SRC))
meshes = [o for o in scene.objects if o.type == "MESH"]
root = bpy.data.objects.new("Root", None)
scene.collection.objects.link(root)
for o in scene.objects:
    if o.parent is None and o is not root:
        o.parent = root
bpy.context.view_layer.update()
pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
s = 1.0 / (hi.z - lo.z)
root.scale = (s, s, s)
c = (lo + hi) * 0.5
root.location = (-c.x * s, -c.y * s, -lo.z * s)
bpy.context.view_layer.update()

orig = {o.name: list(o.data.materials) for o in meshes}
clay = bpy.data.materials.new("Clay")
clay.use_nodes = True
b = next(n for n in clay.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
b.inputs["Base Color"].default_value = (0.42, 0.42, 0.42, 1.0)
b.inputs["Roughness"].default_value = 0.6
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
scene.render.resolution_x = scene.render.resolution_y = 700
scene.render.film_transparent = True
world = bpy.data.worlds.new("W")
scene.world = world
world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs["Color"].default_value = (0.55, 0.55, 0.58, 1.0)
bg.inputs["Strength"].default_value = 0.45
lights = bpy.data.objects.new("Lights", None)
scene.collection.objects.link(lights)
for name, loc, energy, size in (("Key", (-2.6, -3.6, 3.4), 520.0, 2.2), ("Fill", (3.0, -3.0, 1.4), 170.0, 3.0),
                                ("Rim", (0.6, 3.6, 3.0), 380.0, 1.6)):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy, ld.size = energy, size
    lo_ = bpy.data.objects.new(name, ld)
    lo_.location = loc
    lo_.rotation_euler = (Vector((0, 0, 0.5)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo_.parent = lights
    scene.collection.objects.link(lo_)
cam_d = bpy.data.cameras.new("Cam")
cam_d.type = "ORTHO"
cam_d.ortho_scale = 0.27
cam = bpy.data.objects.new("Cam", cam_d)
scene.collection.objects.link(cam)
scene.camera = cam
target = Vector((0, 0, 0.75))
VIEWS = [("front", 0, 0), ("threequarter", 35, 0), ("left", 90, 0), ("jaw_low", 35, -22)]
wires = []
for mode in MODES:
    for w in wires:
        bpy.data.objects.remove(w, do_unlink=True)
    wires = []
    for o in meshes:
        # clay/wire show the skin itself; the overlay (alpha-masked paint 1 mm off the skin) is hidden
        o.hide_render = mode != "textured" and o.name.split(".")[0] == "Student_FaceOverlay"
        o.data.materials.clear()
        for m in (orig[o.name] if mode == "textured" else [clay]):
            o.data.materials.append(m)
        if mode == "textured":
            for m in o.data.materials:
                if m is not None and hasattr(m, "surface_render_method"):
                    m.surface_render_method = "DITHERED"
        if mode == "wire" and o.name.split(".")[0] in ("Student_HeadSkin", "Student_Ear_R", "Student_Ear_L", "Student_Body"):
            w = o.copy()
            w.data = o.data.copy()
            w.data.materials.clear()
            w.data.materials.append(wire_m)
            mod = w.modifiers.new("wf", "WIREFRAME")
            mod.thickness = 0.0009 / s
            mod.use_replace = True
            scene.collection.objects.link(w)
            wires.append(w)
    for name, yaw, pitch in VIEWS:
        y, p = math.radians(yaw), math.radians(pitch)
        d = Vector((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)))
        lights.rotation_euler = (0, 0, math.atan2(d.x, -d.y))
        cam.location = target + d * 6.0
        cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = str(OUT / f"{mode}_{name}.png")
        bpy.ops.render.render(write_still=True)
print("CLOSEUPS", OUT)
