"""Blender (headless): hole check renders for a hair candidate. Isolated.

    blender --background --factory-startup --python Art/Scripts/stage4d_holes_render.py -- <model.glb> <out.png>

Hair = grey clay, head skin and ears = bright green, body = white, and any hair face seen from its
back side = magenta. A hole in the hair shows as green (skin seen through it) or as background.
Eight head views (front, back, both sides, both back three-quarters, from above, from below-front)
are tiled into one image. Same scale and framing as feasibility_render.py (model 1 m tall).
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = Path(argv[0]).resolve(), Path(argv[1]).resolve()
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


def mat(name: str, rgb, back_rgb=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.6
    if back_rgb is None:
        bsdf.inputs["Base Color"].default_value = (*rgb, 1.0)
        return m
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (*rgb, 1.0)
    mix.inputs["B"].default_value = (*back_rgb, 1.0)
    nt.links.new(geo.outputs["Backfacing"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    return m


hair_m = mat("HairClay", (0.42, 0.42, 0.42), (0.9, 0.0, 0.7))
skin_m = mat("SkinGreen", (0.05, 0.8, 0.05))
body_m = mat("Body", (0.8, 0.8, 0.8))
for o in meshes:
    o.data.materials.clear()
    n = o.name.split(".")[0]
    o.data.materials.append(hair_m if "Hair" in n else skin_m if n in ("Student_HeadSkin", "Student_Ear_R", "Student_Ear_L") else body_m)
    for p in o.data.polygons:
        p.use_smooth = True
    if n == "Student_FaceOverlay":
        o.hide_render = True

engines = [i.identifier for i in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
scene.render.engine = next(e for e in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE") if e in engines)
try:
    scene.view_settings.view_transform = "Standard"
except TypeError:
    pass
scene.render.resolution_x = scene.render.resolution_y = 520
scene.render.film_transparent = False
world = bpy.data.worlds.new("W")
scene.world = world
world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs["Color"].default_value = (0.15, 0.25, 0.6, 1.0)
bg.inputs["Strength"].default_value = 1.0
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 2.5
scene.collection.objects.link(sun)
cam_d = bpy.data.cameras.new("Cam")
cam_d.type = "ORTHO"
cam_d.ortho_scale = 0.42
cam = bpy.data.objects.new("Cam", cam_d)
scene.collection.objects.link(cam)
scene.camera = cam
target = Vector((0, 0, 0.80))
VIEWS = [("front", 0, 0), ("left", 90, 0), ("back", 180, 0), ("right", -90, 0),
         ("back_3q_left", 135, 15), ("back_3q_right", -135, 15), ("above", 160, 70), ("below_front", 20, -35)]
tiles = []
for name, yaw, pitch in VIEWS:
    y, p = math.radians(yaw), math.radians(pitch)
    d = Vector((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)))
    cam.location = target + d * 6.0
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    sun.rotation_euler = (-d + Vector((0.2, 0.1, 0.4))).to_track_quat("-Z", "Y").to_euler()
    fp = OUT.with_name(OUT.stem + f"_{name}.png")
    scene.render.filepath = str(fp)
    bpy.ops.render.render(write_still=True)
    tiles.append(fp)
# tile 4 x 2 with Blender's image API (no PIL in Blender)
W = H = 520
sheet = bpy.data.images.new("sheet", W * 4, H * 2, alpha=False)
import numpy as np  # noqa: E402  (bundled with Blender)
buf = np.zeros((H * 2, W * 4, 4), np.float32)
for i, fp in enumerate(tiles):
    im = bpy.data.images.load(str(fp))
    px = np.array(im.pixels[:], np.float32).reshape(H, W, 4)
    r, cidx = 1 - i // 4, i % 4                   # Blender images are bottom-up
    buf[r * H:(r + 1) * H, cidx * W:(cidx + 1) * W] = px
    fp.unlink()
sheet.pixels = buf.ravel()
sheet.filepath_raw = str(OUT)
sheet.file_format = "PNG"
sheet.save()
print("HOLES", OUT)
