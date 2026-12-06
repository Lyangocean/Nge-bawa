"""Builds the stylized 3D Myanmar schoolyard world in Blender 5.2+."""

import math
import random
import bpy
import bmesh
from mathutils import Vector, Euler


def clear_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for col in list(bpy.data.collections):
        bpy.data.collections.remove(col)
    for data_col in (
        bpy.data.meshes,
        bpy.data.materials,
        bpy.data.lights,
        bpy.data.cameras,
        bpy.data.armatures,
        bpy.data.actions,
        bpy.data.worlds,
    ):
        for item in list(data_col):
            data_col.remove(item)


def get_or_create_collection(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(col)
    else:
        parent.children.link(col)
    return col


def link_obj(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def make_mat(name, color, roughness=0.75, metallic=0.0, coat=0.0, emission=None, emission_strength=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if emission is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    mat.diffuse_color = (*color, 1.0)
    return mat


def set_smooth(obj, smooth=True):
    for poly in obj.data.polygons:
        poly.use_smooth = smooth


def add_box(name, size, loc, mat, col, rot=(0, 0, 0), bevel=0.0):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect='EDGES')
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    link_obj(obj, col)
    return obj


def add_cyl(name, radius, depth, loc, mat, col, rot=(0, 0, 0), segs=20, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=depth)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    set_smooth(obj, smooth)
    link_obj(obj, col)
    return obj


def add_cone(name, r1, r2, depth, loc, mat, col, rot=(0, 0, 0), segs=20, smooth=True):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    set_smooth(obj, smooth)
    link_obj(obj, col)
    return obj


def add_sphere(name, radius, loc, mat, col, scale=(1, 1, 1), subdiv=2):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.data.materials.append(mat)
    set_smooth(obj, True)
    link_obj(obj, col)
    return obj


def setup_world_and_lighting(col):
    scene = bpy.context.scene
    for eng in ("BLENDER_EEVEE", "CYCLES"):
        try:
            scene.render.engine = eng
            break
        except TypeError:
            pass
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.frame_start = 1
    scene.frame_end = 128
    scene.render.fps = 24

    world = bpy.data.worlds.new("MyanmarAfternoonSky")
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.95, 0.87, 0.72, 1.0)
    el_mid = ramp.color_ramp.elements.new(0.14)
    el_mid.color = (0.62, 0.82, 0.96, 1.0)
    ramp.color_ramp.elements[-1].position = 0.55
    ramp.color_ramp.elements[-1].color = (0.32, 0.60, 0.92, 1.0)
    bg.inputs["Strength"].default_value = 0.95
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    scene.world = world

    # Crisp color management for stylized warm look
    try:
        scene.view_settings.view_transform = 'AgX'
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    scene.view_settings.exposure = 0.0

    # Warm afternoon tropical sun
    sun_data = bpy.data.lights.new("TropicalSun", type='SUN')
    sun_data.energy = 2.8
    sun_data.color = (1.0, 0.93, 0.80)
    sun_data.angle = math.radians(2.0)
    sun_obj = bpy.data.objects.new("TropicalSun", sun_data)
    sun_obj.location = (10.0, -10.0, 15.0)
    sun_obj.rotation_euler = (math.radians(52), math.radians(16), math.radians(36))
    link_obj(sun_obj, col)

    # Gentle cool sky bounce fill
    fill_data = bpy.data.lights.new("SkyBounce", type='AREA')
    fill_data.energy = 40.0
    fill_data.size = 14.0
    fill_data.color = (0.76, 0.88, 1.0)
    fill_obj = bpy.data.objects.new("SkyBounce", fill_data)
    fill_obj.location = (-10.0, -8.0, 7.0)
    fill_obj.rotation_euler = (math.radians(65), 0.0, math.radians(-45))
    link_obj(fill_obj, col)

    # Hero 3/4 courtyard camera inside gate framing school, flag, games, stall, and walking hero
    cam_data = bpy.data.cameras.new("MainCamera")
    cam_data.lens = 24.0
    cam = bpy.data.objects.new("MainCamera", cam_data)
    cam.location = (1.4, -7.8, 3.35)
    direction = Vector((0.35, 0.35, 1.15)) - cam.location
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    link_obj(cam, col)
    scene.camera = cam


def build_ground(col, mats):
    # Flat clean courtyard earth slab inside school grounds
    add_box("SchoolyardGround", (24.0, 21.0, 0.10), (0.0, 0.0, -0.05), mats["dirt"], col)

    # Lush outer grass surrounds & front street strip (non-overlapping outside walls)
    for name, size, loc in [
        ("GrassBorder_North", (36.0, 8.0, 0.08), (0.0, 14.0, -0.02)),
        ("GrassBorder_West", (7.0, 22.0, 0.08), (-14.5, 0.5, -0.02)),
        ("GrassBorder_East", (7.0, 22.0, 0.08), (14.5, 0.5, -0.02)),
        ("StreetStrip_South", (36.0, 6.0, 0.08), (0.0, -11.4, -0.03)),
    ]:
        m = mats["asphalt"] if "Street" in name else mats["grass"]
        add_box(name, size, loc, m, col)

    # Compacted lighter dirt path from gate to flagpole & veranda
    add_cyl("WalkPath_Assembly", 2.8, 0.012, (-1.4, 0.4, 0.002), mats["dirt_light"], col, segs=32, smooth=False)
    add_box("WalkPath_EntryStrip", (2.6, 8.2, 0.01), (-1.1, -4.1, 0.002), mats["dirt_light"], col)


def build_school_building(col, mats):
    # Classic Myanmar Basic Education school wing at Y = +6.5
    bx, by = -2.2, 6.4
    # Concrete plinth / veranda floor
    add_box("School_Plinth", (13.4, 5.2, 0.32), (bx, by, 0.16), mats["concrete"], col, bevel=0.02)
    # 3 concrete entry steps facing courtyard (-Y)
    for i in range(3):
        add_box(f"School_Step_{i}", (2.8, 0.34, 0.10), (bx, by - 2.6 - (2 - i) * 0.30, 0.05 + i * 0.10), mats["concrete"], col)

    # Main cream wall + classic Myanmar dark-green lower wainscot
    add_box("School_Walls_Upper", (12.6, 3.6, 2.25), (bx, by + 0.65, 2.40), mats["cream_wall"], col)
    add_box("School_Walls_GreenTrim", (12.66, 3.66, 1.05), (bx, by + 0.65, 0.84), mats["school_green"], col)

    # Veranda wooden posts (7 columns along front edge)
    for idx, px in enumerate([-8.2, -6.2, -4.2, -0.2, 1.8, 3.8]):
        add_box(f"Veranda_Post_{idx}", (0.18, 0.18, 3.15), (px, by - 2.35, 1.88), mats["school_green"], col, bevel=0.015)

    # Veranda low timber railing (left & right of steps)
    add_box("Veranda_Rail_L", (4.4, 0.12, 0.72), (-6.0, by - 2.35, 0.68), mats["wood_dark"], col)
    add_box("Veranda_Rail_R", (4.0, 0.12, 0.72), (1.8, by - 2.35, 0.68), mats["wood_dark"], col)

    # Main classroom doors & open green louvered shutters with dark interior backing
    add_box("Classroom_Door", (1.25, 0.10, 2.25), (bx, by - 1.15, 1.44), mats["school_green"], col, bevel=0.01)
    add_box("Classroom_Door_Frame", (1.40, 0.14, 2.35), (bx, by - 1.16, 1.48), mats["wood_dark"], col)
    for wx in (-6.6, -4.4, 0.2, 2.4):
        add_box(f"Window_Frame_{wx}", (1.35, 0.16, 1.25), (wx, by - 1.16, 2.00), mats["wood_dark"], col)
        add_box(f"Window_Recess_{wx}", (1.18, 0.06, 1.08), (wx, by - 1.14, 2.00), mats["tire"], col)
        # Left & right open shutter leaves
        add_box(f"Window_ShutterL_{wx}", (0.52, 0.06, 1.08), (wx - 0.72, by - 1.34, 2.00), mats["school_green"], col, rot=(0, 0, math.radians(-38)))
        add_box(f"Window_ShutterR_{wx}", (0.52, 0.06, 1.08), (wx + 0.72, by - 1.34, 2.00), mats["school_green"], col, rot=(0, 0, math.radians(38)))

    # Sloped corrugated zinc roof (front + back pitches + ridge)
    add_box("Roof_FrontPitch", (14.2, 3.4, 0.10), (bx, by - 1.05, 4.02), mats["roof_red"], col, rot=(math.radians(17), 0, 0), bevel=0.01)
    add_box("Roof_BackPitch", (14.2, 3.4, 0.10), (bx, by + 2.15, 4.02), mats["roof_red"], col, rot=(math.radians(-17), 0, 0), bevel=0.01)
    add_box("Roof_RidgeCap", (14.3, 0.34, 0.14), (bx, by + 0.55, 4.54), mats["roof_red"], col, bevel=0.02)
    # Corrugated ribs along front roof for silhouette detail
    for k in range(-18, 19):
        rx = bx + k * 0.37
        add_box(f"RoofRib_{k}", (0.07, 3.35, 0.05), (rx, by - 1.05, 4.07), mats["roof_red_dark"], col, rot=(math.radians(17), 0, 0))

    # Gable triangles (left & right ends)
    for side, gx in (("L", bx - 6.32), ("R", bx + 6.32)):
        add_box(f"Gable_Beam_{side}", (0.18, 3.8, 0.20), (gx, by + 0.65, 3.55), mats["wood_dark"], col)

    # School signboard above veranda entrance
    add_box("School_Signboard", (4.2, 0.10, 0.72), (bx, by - 2.46, 3.32), mats["school_green"], col, bevel=0.015)
    add_box("School_Signboard_Trim", (4.0, 0.12, 0.56), (bx, by - 2.47, 3.32), mats["cream_wall"], col)

    # Veranda wooden school benches & blackboard
    for idx, x_pos in enumerate((-5.6, -4.0, 1.4)):
        add_box(f"SchoolDesk_Top_{idx}", (1.35, 0.45, 0.06), (x_pos, by - 1.75, 0.88), mats["wood_warm"], col, bevel=0.01)
        add_box(f"SchoolDesk_LegL_{idx}", (0.08, 0.40, 0.55), (x_pos - 0.55, by - 1.75, 0.59), mats["wood_dark"], col)
        add_box(f"SchoolDesk_LegR_{idx}", (0.08, 0.40, 0.55), (x_pos + 0.55, by - 1.75, 0.59), mats["wood_dark"], col)

    # Hanging Iron Gong Bell (Than Chaung) at right veranda post (corded striker attached to beam)
    bell_x, bell_y = 3.85, by - 2.45
    add_box("Bell_Arm", (0.75, 0.10, 0.10), (bell_x + 0.35, bell_y, 2.75), mats["wood_dark"], col)
    add_cyl("Bell_Rope", 0.012, 0.55, (bell_x + 0.62, bell_y, 2.45), mats["rope"], col)
    add_box("Bell_IronRail", (0.10, 0.07, 0.62), (bell_x + 0.62, bell_y, 1.92), mats["iron"], col, bevel=0.008)
    add_cyl("Bell_StrikerCord", 0.008, 0.82, (bell_x + 0.25, bell_y, 2.34), mats["rope"], col, segs=8)
    add_cyl("Bell_Striker", 0.025, 0.32, (bell_x + 0.25, bell_y, 1.88), mats["wood_warm"], col, rot=(0, math.radians(78), 0))


def build_flagpole(col, mats):
    fx, fy = -2.2, 0.8
    add_cyl("FlagPlinth_Bottom", 0.95, 0.22, (fx, fy, 0.11), mats["concrete"], col, segs=8, smooth=False)
    add_cyl("FlagPlinth_Top", 0.62, 0.22, (fx, fy, 0.33), mats["cream_wall"], col, segs=8, smooth=False)
    add_cyl("Flagpole_Mast", 0.055, 4.4, (fx, fy, 2.62), mats["cream_wall"], col, segs=16)
    add_sphere("Flagpole_Finial", 0.10, (fx, fy, 4.86), mats["gold"], col)
    # Stylized waving school banner
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=10, y_segments=5, size=0.55)
    for v in bm.verts:
        v.co.x += 0.55
        v.co.y = 0.06 * math.sin(v.co.x * 4.5)
        v.co.z *= 0.62
    mesh = bpy.data.meshes.new("SchoolFlag")
    bm.to_mesh(mesh)
    bm.free()
    flag = bpy.data.objects.new("SchoolFlag", mesh)
    flag.location = (fx, fy, 4.35)
    flag.data.materials.append(mats["flag_yellow"])
    set_smooth(flag, True)
    link_obj(flag, col)


def build_banyan_and_games(col_trees, col_games, mats):
    # Shaded Banyan Tree (Nyan Pin) at X=6.6, Y=2.4
    tx, ty = 6.6, 2.4
    add_cone("Banyan_Trunk", 0.92, 0.58, 2.8, (tx, ty, 1.4), mats["bark"], col_trees, segs=12)
    # Sweeping main limbs & aerial roots
    limbs = [
        ((-0.9, -0.5, 2.9), (0.35, -0.55, 0.4), 0.34, 2.2),
        ((0.95, 0.4, 3.0), (-0.30, 0.60, -0.2), 0.32, 2.3),
        ((-0.4, 0.95, 3.0), (-0.60, -0.25, 0.2), 0.28, 2.0),
        ((0.5, -0.95, 2.9), (0.65, 0.30, -0.3), 0.28, 2.0),
    ]
    for i, (off, rot, r, ln) in enumerate(limbs):
        add_cone(f"Banyan_Limb_{i}", r, r * 0.55, ln, (tx + off[0], ty + off[1], off[2]), mats["bark"], col_trees, rot=rot, segs=10)
    # Hanging aerial roots (iconic Myanmar banyan tree silhouette)
    for i, (rx, ry, h) in enumerate([(-1.4, -0.8, 2.8), (1.3, 0.7, 2.9), (-0.8, 1.1, 2.7), (0.9, -1.2, 2.6)]):
        add_cyl(f"Banyan_AerialRoot_{i}", 0.045, h, (tx + rx, ty + ry, h * 0.5), mats["bark"], col_trees, segs=8)

    # Layered low-poly lush canopy puffs
    puffs = [
        ((0.0, 0.0, 4.4), 2.35, (1.2, 1.15, 0.78)),
        ((-1.6, -0.9, 3.85), 1.65, (1.1, 1.0, 0.78)),
        ((1.65, 0.8, 4.0), 1.70, (1.1, 1.05, 0.78)),
        ((-0.7, 1.5, 4.05), 1.55, (1.05, 1.05, 0.75)),
        ((0.9, -1.4, 3.8), 1.50, (1.0, 1.0, 0.72)),
        ((0.1, 0.2, 5.25), 1.55, (1.1, 1.1, 0.75)),
    ]
    for i, (off, rad, sc) in enumerate(puffs):
        m = mats["foliage_light"] if i % 2 else mats["foliage"]
        add_sphere(f"Banyan_Canopy_{i}", rad, (tx + off[0], ty + off[1], off[2]), m, col_trees, scale=sc, subdiv=2)

    # Framing mango/shade tree on the West edge (X=-10.2, Y=3.8)
    wtx, wty = -10.2, 3.8
    add_cone("WestTree_Trunk", 0.42, 0.26, 2.6, (wtx, wty, 1.3), mats["bark"], col_trees, segs=10)
    for i, (off, rad) in enumerate([((0, 0, 3.3), 1.6), ((-0.9, -0.5, 2.9), 1.15), ((0.9, 0.4, 3.0), 1.15)]):
        m = mats["foliage_light"] if i % 2 else mats["foliage"]
        add_sphere(f"WestTree_Canopy_{i}", rad, (wtx + off[0], wty + off[1], off[2]), m, col_trees, scale=(1.1, 1.1, 0.8), subdiv=2)

    # 1) Gaw Li (Marbles) Chalk Ring & Glossy Marbles under Banyan shade
    gx, gy = 4.2, 1.2
    # White chalk ring using torus
    bm = bmesh.new()
    segs = 32
    r_major, r_minor = 0.72, 0.018
    for i in range(segs):
        a = 2 * math.pi * i / segs
        v1 = bm.verts.new((r_major * math.cos(a), r_major * math.sin(a), 0.008))
        v2 = bm.verts.new(((r_major + r_minor * 2) * math.cos(a), (r_major + r_minor * 2) * math.sin(a), 0.008))
    bm.verts.ensure_lookup_table()
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((bm.verts[i * 2], bm.verts[j * 2], bm.verts[j * 2 + 1], bm.verts[i * 2 + 1]))
    mesh = bpy.data.meshes.new("GawLi_ChalkRing")
    bm.to_mesh(mesh)
    bm.free()
    ring = bpy.data.objects.new("GawLi_ChalkRing", mesh)
    ring.location = (gx, gy, 0.0)
    ring.data.materials.append(mats["chalk"])
    link_obj(ring, col_games)

    # 3 shallow kyin holes + colorful marbles
    for hi, (hx, hy) in enumerate([(-0.25, 0.1), (0.28, -0.15), (0.0, 0.35)]):
        add_cyl(f"GawLi_Hole_{hi}", 0.07, 0.008, (gx + hx, gy + hy, 0.004), mats["mud_dark"], col_games, segs=14)
    marble_colors = [mats["marble_blue"], mats["marble_red"], mats["marble_green"], mats["gold"], mats["marble_blue"], mats["marble_red"]]
    for mi, (mx, my) in enumerate([(-0.18, -0.22), (0.14, 0.05), (-0.05, 0.25), (0.35, 0.18), (-0.40, 0.05), (0.05, -0.38)]):
        add_sphere(f"GawLi_Marble_{mi}", 0.036, (gx + mx, gy + my, 0.036), marble_colors[mi], col_games, subdiv=2)

    # 2) Gyin (Traditional Wooden Spinning Top) + Coiled String
    top_x, top_y = 5.4, -0.1
    add_cone("Gyin_Body", 0.095, 0.012, 0.13, (top_x, top_y, 0.105), mats["wood_warm"], col_games, rot=(math.radians(15), 0, 0), segs=18)
    add_sphere("Gyin_Crown", 0.095, (top_x, top_y - 0.015, 0.155), mats["wood_dark"], col_games, scale=(1.0, 1.0, 0.45), subdiv=2)
    add_cone("Gyin_IronTip", 0.016, 0.002, 0.04, (top_x, top_y + 0.02, 0.03), mats["iron"], col_games, rot=(math.radians(15), 0, 0), segs=12)
    add_cyl("Gyin_CoiledString", 0.12, 0.015, (top_x + 0.24, top_y + 0.08, 0.01), mats["rope"], col_games, segs=18)

    # 3) Red-Clay Shun Khwet Pauk (Mud Cup Pop) Patch — Myay-Ni red clay!
    mx, my = 4.6, -2.0
    add_cyl("ShunPauk_RedClayPad", 0.85, 0.018, (mx, my, 0.009), mats["red_clay"], col_games, segs=28)
    # Inverted mud cup (unpopped) + popped mud cup with crater + raw red-clay lump
    add_cone("ShunPauk_MudCup_Intact", 0.16, 0.10, 0.13, (mx - 0.22, my + 0.12, 0.075), mats["red_clay_wet"], col_games, segs=18)
    add_cone("ShunPauk_MudCup_Popped", 0.17, 0.12, 0.11, (mx + 0.20, my - 0.05, 0.065), mats["red_clay_wet"], col_games, segs=18)
    add_sphere("ShunPauk_ClayLump", 0.11, (mx + 0.02, my + 0.35, 0.09), mats["red_clay"], col_games, scale=(1.2, 0.9, 0.8), subdiv=2)

    # 4) Htote See Toe (Grid Line Tag) Chalk Court at Front-Left (X=-6.2, Y=-2.2)
    hx, hy = -6.2, -2.2
    w, h = 4.2, 5.4
    # Outer rectangle + 2 inner cross lines + 1 center spine line
    lines = [
        ("HST_Top", (w, 0.06, 0.01), (hx, hy + h * 0.5, 0.006)),
        ("HST_Bot", (w, 0.06, 0.01), (hx, hy - h * 0.5, 0.006)),
        ("HST_Mid1", (w, 0.06, 0.01), (hx, hy + h * 0.16, 0.006)),
        ("HST_Mid2", (w, 0.06, 0.01), (hx, hy - h * 0.16, 0.006)),
        ("HST_Left", (0.06, h, 0.01), (hx - w * 0.5, hy, 0.006)),
        ("HST_Right", (0.06, h, 0.01), (hx + w * 0.5, hy, 0.006)),
        ("HST_Spine", (0.06, h, 0.01), (hx, hy, 0.006)),
    ]
    for lname, lsize, lloc in lines:
        add_box(lname, lsize, lloc, mats["chalk"], col_games)
    # Improvised rubber flip-flops (Hnyat Hpanat) marking sidelines
    for si, (fx_off, fy_off, rot_z) in enumerate([(-2.35, -2.7, 0.3), (2.35, -2.7, -0.4)]):
        add_box(f"Sideline_FlipFlop_{si}", (0.11, 0.24, 0.022), (hx + fx_off, hy + fy_off, 0.012), mats["flipflop_blue"], col_games, rot=(0, 0, rot_z), bevel=0.008)


def build_gate_and_mone_zay_tan(col_gate, col_stall, mats):
    # Perimeter Gate & Bamboo Fence along Y = -8.2
    gy = -8.2
    add_box("Gate_Pillar_L", (0.55, 0.55, 2.2), (-3.2, gy, 1.1), mats["cream_wall"], col_gate, bevel=0.02)
    add_box("Gate_Pillar_Cap_L", (0.68, 0.68, 0.18), (-3.2, gy, 2.25), mats["school_green"], col_gate, bevel=0.02)
    add_box("Gate_Pillar_R", (0.55, 0.55, 2.2), (1.0, gy, 1.1), mats["cream_wall"], col_gate, bevel=0.02)
    add_box("Gate_Pillar_Cap_R", (0.68, 0.68, 0.18), (1.0, gy, 2.25), mats["school_green"], col_gate, bevel=0.02)

    # Low green/cream school wall segments
    add_box("Wall_West", (7.4, 0.28, 1.15), (-7.2, gy, 0.58), mats["cream_wall"], col_gate)
    add_box("Wall_West_Trim", (7.44, 0.30, 0.35), (-7.2, gy, 0.18), mats["school_green"], col_gate)
    add_box("Wall_East", (8.8, 0.28, 1.15), (5.7, gy, 0.58), mats["cream_wall"], col_gate)
    add_box("Wall_East_Trim", (8.84, 0.30, 0.35), (5.7, gy, 0.18), mats["school_green"], col_gate)

    # Open green iron gate wings
    add_box("Gate_Wing_L", (1.65, 0.08, 1.45), (-3.85, gy + 0.85, 0.75), mats["school_green"], col_gate, rot=(0, 0, math.radians(78)))
    add_box("Gate_Wing_R", (1.65, 0.08, 1.45), (1.65, gy + 0.85, 0.75), mats["school_green"], col_gate, rot=(0, 0, math.radians(-78)))

    # Mone Zay Tan (School Snack Stall) inside right gate corner (X=4.6, Y=-4.8)
    sx, sy = 4.6, -4.8
    # Wooden counter table
    add_box("Stall_TableTop", (2.4, 0.95, 0.08), (sx, sy, 0.78), mats["wood_warm"], col_stall, bevel=0.01)
    for lx in (-1.05, 1.05):
        for ly in (-0.38, 0.38):
            add_cyl(f"Stall_Leg_{lx}_{ly}", 0.045, 0.76, (sx + lx, sy + ly, 0.38), mats["wood_dark"], col_stall, segs=10)
    # Canopy poles & bright tarp roof
    for px in (-1.12, 1.12):
        for py in (-0.42, 0.42):
            add_cyl(f"Stall_CanopyPost_{px}_{py}", 0.032, 1.55, (sx + px, sy + py, 1.55), mats["wood_dark"], col_stall, segs=10)
    add_box("Stall_Canopy", (2.75, 1.55, 0.06), (sx, sy, 2.34), mats["canopy_blue"], col_stall, rot=(math.radians(-10), 0, 0), bevel=0.015)

    # Mohinga pot, clay pickle jars & glass candy jars on stall
    add_cyl("Stall_MohingaPot", 0.24, 0.28, (sx - 0.65, sy, 0.96), mats["iron"], col_stall, segs=18)
    add_cyl("Stall_PickleJar1", 0.14, 0.24, (sx - 0.12, sy + 0.10, 0.94), mats["terracotta"], col_stall, segs=14)
    add_cyl("Stall_SnackJar2", 0.13, 0.26, (sx + 0.32, sy - 0.05, 0.95), mats["marble_red"], col_stall, segs=14)
    add_cyl("Stall_SnackJar3", 0.13, 0.26, (sx + 0.68, sy + 0.08, 0.95), mats["gold"], col_stall, segs=14)
    # Lucky Draw prize board (Kan San Mae) hanging on front canopy post
    add_box("Stall_LuckyDrawBoard", (0.48, 0.05, 0.64), (sx - 1.12, sy - 0.48, 1.55), mats["flag_yellow"], col_stall, bevel=0.01)

    # Two low wooden stools (Khway Chay Khone)
    for si, (stx, sty) in enumerate([(sx - 0.6, sy - 1.05), (sx + 0.45, sy - 1.05)]):
        add_box(f"Stall_StoolTop_{si}", (0.42, 0.26, 0.045), (stx, sty, 0.28), mats["wood_warm"], col_stall)
        add_box(f"Stall_StoolLegL_{si}", (0.045, 0.24, 0.27), (stx - 0.16, sty, 0.135), mats["wood_dark"], col_stall)
        add_box(f"Stall_StoolLegR_{si}", (0.045, 0.24, 0.27), (stx + 0.16, sty, 0.135), mats["wood_dark"], col_stall)

    # Vintage student bicycle parked beside the wall (X=2.4, Y=-7.4)
    bx, by = 2.4, -7.2
    for wi, wx_off in enumerate((-0.48, 0.48)):
        # Wheel rim built with torus-like cylinder ring
        add_cyl(f"Bike_Wheel_{wi}", 0.30, 0.045, (bx + wx_off, by, 0.30), mats["tire"], col_stall, rot=(math.radians(90), 0, 0), segs=22)
        add_cyl(f"Bike_Hub_{wi}", 0.22, 0.055, (bx + wx_off, by, 0.30), mats["iron"], col_stall, rot=(math.radians(90), 0, 0), segs=14)
    add_cyl("Bike_Frame_Top", 0.022, 0.62, (bx, by, 0.58), mats["school_green"], col_stall, rot=(0, math.radians(82), 0), segs=10)
    add_cyl("Bike_SeatPost", 0.022, 0.46, (bx - 0.20, by, 0.54), mats["school_green"], col_stall, rot=(0, math.radians(-18), 0), segs=10)
    add_box("Bike_Seat", (0.18, 0.11, 0.05), (bx - 0.26, by, 0.78), mats["tire"], col_stall, bevel=0.01)
    add_cyl("Bike_Fork", 0.022, 0.58, (bx + 0.36, by, 0.56), mats["school_green"], col_stall, rot=(0, math.radians(18), 0), segs=10)
    add_cyl("Bike_Handlebar", 0.016, 0.44, (bx + 0.28, by, 0.86), mats["iron"], col_stall, rot=(math.radians(90), 0, 0), segs=10)


def build_myanmar_world():
    clear_scene()
    col_light = get_or_create_collection("Lighting_Camera")
    col_ground = get_or_create_collection("World_Ground")
    col_school = get_or_create_collection("World_SchoolBuilding")
    col_trees = get_or_create_collection("World_Trees")
    col_games = get_or_create_collection("World_TraditionalGames")
    col_gate = get_or_create_collection("World_GateFence")
    col_stall = get_or_create_collection("World_MoneZayTan")

    mats = {
        "dirt": make_mat("Dirt_Courtyard", (0.58, 0.42, 0.27), roughness=0.92),
        "dirt_light": make_mat("Dirt_Path", (0.64, 0.48, 0.32), roughness=0.90),
        "grass": make_mat("Tropical_Grass", (0.22, 0.47, 0.18), roughness=0.88),
        "asphalt": make_mat("Front_Road", (0.28, 0.27, 0.26), roughness=0.90),
        "concrete": make_mat("Concrete_Plinth", (0.72, 0.70, 0.65), roughness=0.88),
        "cream_wall": make_mat("School_CreamWall", (0.93, 0.89, 0.76), roughness=0.82),
        "school_green": make_mat("School_GreenTrim", (0.10, 0.36, 0.19), roughness=0.65),
        "wood_dark": make_mat("Teak_Dark", (0.24, 0.14, 0.08), roughness=0.78),
        "wood_warm": make_mat("Wood_Warm", (0.52, 0.33, 0.17), roughness=0.72),
        "roof_red": make_mat("ZincRoof_RustRed", (0.58, 0.20, 0.14), roughness=0.55, metallic=0.25),
        "roof_red_dark": make_mat("ZincRoof_Rib", (0.44, 0.14, 0.10), roughness=0.60, metallic=0.25),
        "bark": make_mat("Banyan_Bark", (0.31, 0.23, 0.17), roughness=0.90),
        "foliage": make_mat("Banyan_LeafDark", (0.14, 0.39, 0.16), roughness=0.80),
        "foliage_light": make_mat("Banyan_LeafSun", (0.23, 0.52, 0.20), roughness=0.78),
        "chalk": make_mat("Chalk_White", (0.95, 0.94, 0.90), roughness=0.95),
        "mud_dark": make_mat("Mud_Dark", (0.32, 0.20, 0.12), roughness=0.85),
        "red_clay": make_mat("RedClay_MyayNi", (0.64, 0.22, 0.12), roughness=0.78),
        "red_clay_wet": make_mat("RedClay_Wet", (0.52, 0.16, 0.08), roughness=0.32, coat=0.35),
        "marble_blue": make_mat("Marble_Blue", (0.12, 0.48, 0.90), roughness=0.12, coat=0.8),
        "marble_red": make_mat("Marble_Red", (0.85, 0.18, 0.18), roughness=0.15, coat=0.7),
        "marble_green": make_mat("Marble_Green", (0.12, 0.72, 0.34), roughness=0.12, coat=0.8),
        "gold": make_mat("Brass_Gold", (0.90, 0.70, 0.20), roughness=0.30, metallic=0.85),
        "iron": make_mat("Iron_Metal", (0.28, 0.30, 0.33), roughness=0.45, metallic=0.82),
        "rope": make_mat("Cotton_Rope", (0.86, 0.81, 0.68), roughness=0.92),
        "flag_yellow": make_mat("School_Banner", (0.94, 0.74, 0.16), roughness=0.75),
        "canopy_blue": make_mat("Stall_CanopyBlue", (0.14, 0.42, 0.74), roughness=0.82),
        "terracotta": make_mat("Clay_Jar", (0.66, 0.34, 0.20), roughness=0.72),
        "flipflop_blue": make_mat("FlipFlop_Blue", (0.15, 0.56, 0.85), roughness=0.65),
        "tire": make_mat("Rubber_Tire", (0.09, 0.09, 0.10), roughness=0.80),
    }

    setup_world_and_lighting(col_light)
    build_ground(col_ground, mats)
    build_school_building(col_school, mats)
    build_flagpole(col_school, mats)
    build_banyan_and_games(col_trees, col_games, mats)
    build_gate_and_mone_zay_tan(col_gate, col_stall, mats)
    print("Myanmar schoolyard world built successfully!")


if __name__ == "__main__":
    build_myanmar_world()
