"""Render an image-to-3D candidate from four fixed views for side-by-side review.

Isolated from production. Run headless:
    blender --background --factory-startup --python Art/Scripts/feasibility_render.py -- <model.glb> <out_dir> [yaw_deg]

The model is scaled to 1.0 m tall, soles on z=0, and centred. The character must face -Y (Blender
front); pass yaw_deg to turn it if the generator used another forward axis. Views match the
reference sheet: front, left (his left side, facing screen-left), back, and a three-quarter view
turned toward screen-left. Neutral clay material, AgX, fixed three-point lights and fixed
orthographic framing, so every candidate is rendered identically.
"""

import math
import sys
from pathlib import Path

import bpy
from mathutils import Euler, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = Path(argv[0]).resolve(), Path(argv[1]).resolve()
YAW = float(argv[2]) if len(argv) > 2 else 0.0
MODE = argv[3] if len(argv) > 3 else "clay"  # "clay" (neutral grey) or "textured" (generator's own materials)
OUT.mkdir(parents=True, exist_ok=True)

VIEWS = {  # camera direction from the character (character faces -Y, his left is +X)
    "front": Vector((0.0, -1.0, 0.0)),
    "left": Vector((1.0, 0.0, 0.0)),
    "back": Vector((0.0, 1.0, 0.0)),
    "threequarter": Vector((math.sin(math.radians(35)), -math.cos(math.radians(35)), 0.0)),
}

scene = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o, do_unlink=True)

bpy.ops.import_scene.gltf(filepath=str(SRC))
meshes = [o for o in scene.objects if o.type == "MESH"]
root = bpy.data.objects.new("CandidateRoot", None)
scene.collection.objects.link(root)
for o in scene.objects:
    if o.parent is None and o is not root:
        o.parent = root
root.rotation_euler = Euler((0, 0, math.radians(YAW)))
bpy.context.view_layer.update()

pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
s = 1.0 / (hi.z - lo.z)
root.scale = (s, s, s)
centre = (lo + hi) * 0.5
root.location = (-centre.x * s, -centre.y * s, -lo.z * s)
bpy.context.view_layer.update()

clay = bpy.data.materials.new("Clay")
clay.use_nodes = True
bsdf = next(n for n in clay.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
bsdf.inputs["Base Color"].default_value = (0.42, 0.42, 0.42, 1.0)
bsdf.inputs["Roughness"].default_value = 0.6
for o in meshes:
    if MODE == "textured":
        for m in o.data.materials:  # render the generator's own texture, opaque
            if m is not None and hasattr(m, "surface_render_method"):
                m.surface_render_method = "DITHERED"
        continue
    o.data.materials.clear()
    o.data.materials.append(clay)
    for p in o.data.polygons:
        p.use_smooth = True

engines = [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
scene.render.engine = next(e for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE") if e in engines)
try:
    scene.view_settings.view_transform = "AgX"
except TypeError:
    pass
scene.view_settings.exposure = -1.3 if MODE == "clay" else -1.0  # keep light clay and white cloth out of clipping
scene.render.resolution_x, scene.render.resolution_y = 700, 1000
scene.render.film_transparent = True  # alpha for clean side-by-side sheets
world = bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs["Color"].default_value = (0.55, 0.55, 0.58, 1.0)
bg.inputs["Strength"].default_value = 0.45

lights = bpy.data.objects.new("Lights", None)
scene.collection.objects.link(lights)
for name, loc, energy, size in (("Key", (-2.6, -3.6, 3.4), 520.0, 2.2),
                                ("Fill", (3.0, -3.0, 1.4), 170.0, 3.0),
                                ("Rim", (0.6, 3.6, 3.0), 380.0, 1.6)):
    ld = bpy.data.lights.new(name, "AREA")
    ld.energy, ld.size = energy, size
    lo_ = bpy.data.objects.new(name, ld)
    lo_.location = loc
    lo_.rotation_euler = (Vector((0, 0, 0.5)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    lo_.parent = lights
    scene.collection.objects.link(lo_)

cam_data = bpy.data.cameras.new("Cam")
cam_data.type = "ORTHO"
cam_data.ortho_scale = 1.15
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
target = Vector((0, 0, 0.5))
for name, d in VIEWS.items():
    # turn the lights with the camera so each view is lit the same way
    lights.rotation_euler = (0, 0, math.atan2(d.x, -d.y))
    cam.location = target + d * 6.0
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(OUT / f"{name}.png")
    bpy.ops.render.render(write_still=True)

# head close-ups for the face relief check (model is 1 m tall, so the head sits around z 0.8)
cam_data.ortho_scale = 0.42
scene.render.resolution_x, scene.render.resolution_y = 800, 800
head_target = Vector((0, 0, 0.80))
for name in ("front", "threequarter", "left", "back"):
    d = VIEWS[name]
    lights.rotation_euler = (0, 0, math.atan2(d.x, -d.y))
    cam.location = head_target + d * 6.0
    cam.rotation_euler = (head_target - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(OUT / f"head_{name}.png")
    bpy.ops.render.render(write_still=True)
# gameplay scale: the whole character about 160 px tall (1 m model, ortho 1.15 -> 184 px frame)
cam_data.ortho_scale = 1.15
scene.render.resolution_x, scene.render.resolution_y = 130, 184
for name in ("front", "threequarter"):
    d = VIEWS[name]
    lights.rotation_euler = (0, 0, math.atan2(d.x, -d.y))
    cam.location = target + d * 6.0
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(OUT / f"small_{name}.png")
    bpy.ops.render.render(write_still=True)
print("RENDERED", OUT)
