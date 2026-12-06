"""Builds an expanded, color-rich, richly detailed 3D Myanmar school campus
in a warm painterly storybook art style for Blender 5.2+."""

import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix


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
        bpy.data.node_groups,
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


def make_painterly_mat(
    name,
    color_a,
    color_b=None,
    noise_scale=6.0,
    roughness=0.75,
    metallic=0.0,
    coat=0.0,
    bump_strength=0.04,
    emission=None,
    emission_strength=0.0,
    ao_darken=0.22,
):
    """Creates a multi-tone painterly stylized shader using procedural noise + AO crevice shading."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    if color_b is None:
        color_b = tuple(max(0.0, c * 0.78) for c in color_a)

    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 4.5
    noise.inputs["Roughness"].default_value = 0.62

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (*color_b, 1.0)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (*color_a, 1.0)

    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])

    if ao_darken > 0.01:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 8
        ao.inputs["Distance"].default_value = 0.45
        nt.links.new(ramp.outputs["Color"], ao.inputs["Color"])

        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = 'RGBA'
        mix_ao.blend_type = 'MULTIPLY'
        mix_ao.inputs["Factor"].default_value = ao_darken
        nt.links.new(ramp.outputs["Color"], mix_ao.inputs["A"])
        nt.links.new(ao.outputs["AO"], mix_ao.inputs["B"])
        nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
    else:
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])

    if bump_strength > 0.0:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.05
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if emission is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    mat.diffuse_color = (*color_a, 1.0)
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
    if bevel > 0:
        set_smooth(obj, True)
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


def add_sphere(name, radius, loc, mat, col, scale=(1, 1, 1), subdiv=2, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=radius)
    bmesh.ops.scale(bm, vec=scale, verts=bm.verts)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    set_smooth(obj, True)
    link_obj(obj, col)
    return obj


def add_window_unit(prefix, loc, rot_z, mats, col):
    """Builds a detailed teak shuttered Myanmar classroom window with louver slats."""
    wx, wy, wz = loc
    rot_m = Matrix.Rotation(rot_z, 3, 'Z')

    def place(dx, dy, dz):
        v = rot_m @ Vector((dx, dy, dz))
        return (wx + v.x, wy + v.y, wz + v.z)

    # Outer timber frame + windowsill
    add_box(f"{prefix}_Frame", (1.42, 0.18, 1.38), place(0, 0, 0), mats["wood_dark"], col, rot=(0, 0, rot_z), bevel=0.012)
    add_box(f"{prefix}_Sill", (1.56, 0.28, 0.08), place(0, -0.05, -0.69), mats["wood_warm"], col, rot=(0, 0, rot_z), bevel=0.01)
    # Recessed dark classroom interior backing + 2 vertical bars
    add_box(f"{prefix}_Interior", (1.22, 0.06, 1.18), place(0, 0.03, 0), mats["interior_dark"], col, rot=(0, 0, rot_z))
    for bx in (-0.30, 0.0, 0.30):
        add_cyl(f"{prefix}_Bar_{bx}", 0.014, 1.18, place(bx, -0.02, 0), mats["iron"], col, segs=8)
    # Open left & right green louvered shutter leaves
    for side, sgn, s_ang in (("L", -1.0, -42.0), ("R", 1.0, 42.0)):
        add_box(
            f"{prefix}_Shutter_{side}",
            (0.56, 0.055, 1.16),
            place(sgn * 0.78, -0.22, 0),
            mats["school_green"],
            col,
            rot=(0, 0, rot_z + math.radians(s_ang)),
            bevel=0.008,
        )


def build_ground_and_foliage(col, mats):
    # Expansive courtyard earth base (34m x 30m)
    add_box("SchoolyardGround", (34.0, 30.0, 0.12), (0.0, 0.0, -0.06), mats["dirt"], col)

    # Outer lush lawns & warm sandy-asphalt street outside front gate
    for name, size, loc, m in [
        ("GrassBorder_North", (46.0, 12.0, 0.10), (0.0, 17.5, -0.04), mats["grass"]),
        ("GrassBorder_West", (10.0, 34.0, 0.10), (-18.5, 1.0, -0.04), mats["grass"]),
        ("GrassBorder_East", (10.0, 34.0, 0.10), (18.5, 1.0, -0.04), mats["grass"]),
        ("StreetStrip_South", (46.0, 8.0, 0.10), (0.0, -13.8, -0.04), mats["asphalt"]),
    ]:
        add_box(name, size, loc, m, col)

    # Compacted golden-ochre assembly circle & curved stone stepping path from gate
    add_cyl("Assembly_Circle", 3.4, 0.012, (-2.8, 1.8, 0.003), mats["dirt_light"], col, segs=36, smooth=False)
    for idx, (px, py, rad) in enumerate([
        (-1.6, -7.8, 0.44), (-1.4, -6.7, 0.40), (-1.5, -5.6, 0.42), (-1.3, -4.5, 0.38),
        (-1.0, -3.4, 0.40), (-0.6, -2.3, 0.38), (-0.3, -1.2, 0.42), (-0.2, 0.0, 0.40),
        (-0.3, 1.2, 0.44), (-0.4, 2.4, 0.42),
    ]):
        add_cyl(f"SteppingStone_{idx}", rad, 0.024, (px, py, 0.010), mats["stone"], col, segs=8, smooth=False)

    # Colorful grass tufts & wildflowers along walls, trees, and corners
    rng = random.Random(42)
    tuft_spots = [
        (-11.2, 6.0), (-10.8, 2.2), (-10.5, -3.5), (-9.8, -7.8), (-6.2, -8.2),
        (2.4, -8.2), (7.8, -7.8), (11.2, -6.0), (11.0, -2.2), (8.6, 3.6),
        (5.4, 3.8), (-8.5, 4.4), (-11.5, -0.8), (8.2, -4.4),
    ]
    for idx, (gx, gy) in enumerate(tuft_spots):
        for k in range(3):
            ox = gx + rng.uniform(-0.45, 0.45)
            oy = gy + rng.uniform(-0.45, 0.45)
            h = rng.uniform(0.16, 0.30)
            m = mats["grass_bright"] if (idx + k) % 2 == 0 else mats["foliage"]
            add_cone(f"GrassTuft_{idx}_{k}", 0.14, 0.02, h, (ox, oy, h * 0.5), m, col, segs=6, smooth=False)
        if idx % 2 == 0:
            add_sphere(f"Wildflower_{idx}", 0.075, (gx + 0.15, gy - 0.12, 0.22), mats["flower_gold"], col, subdiv=1)


def build_bigger_school_campus(col, mats):
    """L-shaped Heritage Myanmar School Campus with 2-story central gable portico + side library wing."""
    # === 1. MAIN NORTH CLASSROOM WING (20.4m wide at Y = +7.8) ===
    bx, by = -0.8, 7.8
    # Brick-trimmed raised veranda plinth
    add_box("MainSchool_PlinthBase", (21.2, 6.2, 0.38), (bx, by, 0.19), mats["brick_red"], col, bevel=0.02)
    add_box("MainSchool_VerandaDeck", (21.0, 6.0, 0.10), (bx, by, 0.40), mats["concrete"], col, bevel=0.015)

    # Grand central terracotta brick & concrete steps
    for i in range(4):
        add_box(
            f"MainSchool_Step_{i}",
            (3.8 - i * 0.15, 0.36, 0.11),
            (bx, by - 3.1 - (3 - i) * 0.32, 0.055 + i * 0.105),
            mats["brick_red"] if i % 2 == 0 else mats["concrete"],
            col,
            bevel=0.01,
        )

    # Main plaster walls (20m wide x 4.0m deep x 3.6m tall) + classic dark-green lower wainscot
    add_box("MainSchool_WallsUpper", (20.0, 4.0, 2.55), (bx, by + 0.75, 2.80), mats["cream_wall"], col)
    add_box("MainSchool_WallsGreen", (20.08, 4.08, 1.18), (bx, by + 0.75, 1.02), mats["school_green"], col)
    # Dark teak baseboard moulding
    add_box("MainSchool_Moulding", (20.14, 4.14, 0.10), (bx, by + 0.75, 1.62), mats["wood_dark"], col)

    # Center Raised Heritage Entrance Portico (gives a grander two-tier Myanmar school silhouette!)
    add_box("Portico_TowerWall", (5.2, 4.4, 1.45), (bx, by + 0.55, 4.35), mats["cream_wall"], col)
    add_box("Portico_FrontPitchL", (3.2, 4.8, 0.12), (bx - 1.45, by + 0.35, 5.45), mats["roof_red"], col, rot=(0, math.radians(-24), 0), bevel=0.015)
    add_box("Portico_FrontPitchR", (3.2, 4.8, 0.12), (bx + 1.45, by + 0.35, 5.45), mats["roof_red"], col, rot=(0, math.radians(24), 0), bevel=0.015)
    add_box("Portico_Ridge", (0.36, 5.0, 0.18), (bx, by + 0.35, 6.08), mats["roof_gold"], col, bevel=0.02)
    # Decorative carved Myanmar gable fascia & golden finial spire
    add_box("Portico_Pediment", (5.1, 0.16, 0.95), (bx, by - 1.95, 4.95), mats["school_green"], col, bevel=0.02)
    add_cone("Portico_Spire", 0.16, 0.02, 0.75, (bx, by - 2.02, 6.45), mats["gold"], col, segs=8)

    # Veranda wooden columns with stone pedestal bases (9 pillars)
    pillar_xs = [-10.6, -8.0, -5.4, -3.0, 1.4, 3.8, 6.4, 9.0]
    for idx, px in enumerate(pillar_xs):
        add_box(f"Veranda_Base_{idx}", (0.36, 0.36, 0.42), (px, by - 2.65, 0.64), mats["brick_red"], col, bevel=0.02)
        add_box(f"Veranda_Post_{idx}", (0.22, 0.22, 3.35), (px, by - 2.65, 2.35), mats["school_green"], col, bevel=0.015)
        # Decorative upper timber brace
        add_box(f"Veranda_Cap_{idx}", (0.32, 0.32, 0.12), (px, by - 2.65, 3.98), mats["wood_warm"], col, bevel=0.01)

    # Veranda wooden waist railings
    for rname, rx, rw in [
        ("Veranda_Rail_W", -6.8, 7.6),
        ("Veranda_Rail_E", 5.2, 7.6),
    ]:
        add_box(rname, (rw, 0.12, 0.68), (rx, by - 2.65, 0.80), mats["wood_dark"], col, bevel=0.01)

    # Double Wooden School Entrance Doors & 6 Louvered Windows
    add_box("MainDoor_Frame", (1.95, 0.18, 2.55), (bx, by - 1.28, 1.72), mats["wood_dark"], col, bevel=0.015)
    add_box("MainDoor_LeafL", (0.85, 0.08, 2.40), (bx - 0.46, by - 1.24, 1.68), mats["school_green"], col)
    add_box("MainDoor_LeafR", (0.85, 0.08, 2.40), (bx + 0.46, by - 1.24, 1.68), mats["school_green"], col)
    for sgn in (-1, 1):
        add_sphere(f"MainDoor_Knob_{sgn}", 0.045, (bx + sgn * 0.12, by - 1.32, 1.50), mats["gold"], col)

    for idx, wx in enumerate((-9.0, -6.5, -4.0, 2.4, 4.9, 7.4)):
        add_window_unit(f"MainWin_{idx}", (wx, by - 1.28, 2.28), 0.0, mats, col)

    # Sloped Main Corrugated Terracotta Zinc Roof with deep eaves & ribs
    add_box("MainRoof_Front", (21.8, 4.5, 0.12), (bx, by - 1.0, 4.35), mats["roof_red"], col, rot=(math.radians(17), 0, 0), bevel=0.015)
    add_box("MainRoof_Back", (21.8, 4.5, 0.12), (bx, by + 2.8, 4.35), mats["roof_red"], col, rot=(math.radians(-17), 0, 0), bevel=0.015)
    add_box("MainRoof_Ridge", (21.9, 0.36, 0.16), (bx, by + 0.90, 5.02), mats["roof_red_dark"], col, bevel=0.02)
    for k in range(-28, 29):
        rx = bx + k * 0.38
        add_box(f"MainRoof_Rib_{k}", (0.075, 4.45, 0.055), (rx, by - 1.0, 4.41), mats["roof_red_dark"], col, rot=(math.radians(17), 0, 0))

    # Grand School Signboard & 5 Historic House Pennants (Anawrahta, Kyansittha, Bayinnaung, Alaungpaya, Bandula)
    add_box("School_SignboardFrame", (4.8, 0.12, 0.82), (bx, by - 2.75, 3.68), mats["school_green"], col, bevel=0.015)
    add_box("School_SignboardFace", (4.55, 0.14, 0.62), (bx, by - 2.76, 3.68), mats["cream_wall"], col)
    house_mats = [mats["house_orange"], mats["house_yellow"], mats["house_green"], mats["house_red"], mats["house_blue"]]
    for hi, hm in enumerate(house_mats):
        px = bx - 2.0 + hi * 1.0
        add_cone(f"HousePennant_{hi}", 0.18, 0.01, 0.38, (px, by - 2.75, 3.10), hm, col, rot=(math.radians(180), 0, 0), segs=4, smooth=False)

    # Veranda wooden school desks, blackboard & hanging iron bell (Than Chaung)
    for di, dx in enumerate((-7.8, -5.2, 3.8, 6.2)):
        add_box(f"VerandaDesk_Top_{di}", (1.55, 0.48, 0.06), (dx, by - 2.0, 1.02), mats["wood_warm"], col, bevel=0.01)
        add_box(f"VerandaDesk_LegL_{di}", (0.08, 0.42, 0.58), (dx - 0.64, by - 2.0, 0.72), mats["wood_dark"], col)
        add_box(f"VerandaDesk_LegR_{di}", (0.08, 0.42, 0.58), (dx + 0.64, by - 2.0, 0.72), mats["wood_dark"], col)
    # Wall blackboard on right veranda
    add_box("Veranda_BlackboardFrame", (2.2, 0.08, 1.15), (4.6, by - 1.24, 2.35), mats["wood_warm"], col)
    add_box("Veranda_Blackboard", (2.02, 0.10, 0.98), (4.6, by - 1.24, 2.35), mats["interior_dark"], col)

    # Hanging Iron Gong Bell (Than Chaung) at East corner pillar (X=9.0)
    bell_x, bell_y = 9.0, by - 2.65
    add_box("Bell_Beam", (0.85, 0.10, 0.10), (bell_x + 0.38, bell_y, 2.95), mats["wood_dark"], col)
    add_cyl("Bell_Rope", 0.012, 0.55, (bell_x + 0.68, bell_y, 2.65), mats["rope"], col)
    add_box("Bell_IronRail", (0.11, 0.08, 0.66), (bell_x + 0.68, bell_y, 2.08), mats["iron"], col, bevel=0.01)
    add_cyl("Bell_StrikerCord", 0.008, 0.84, (bell_x + 0.28, bell_y, 2.52), mats["rope"], col, segs=8)
    add_cyl("Bell_Striker", 0.026, 0.32, (bell_x + 0.28, bell_y, 2.04), mats["wood_warm"], col, rot=(0, math.radians(78), 0))

    # === 2. EAST CLASSROOM / LIBRARY WING (L-Shape Extension at X=+11.0, Y=+1.5 facing -X) ===
    ex, ey = 11.2, 1.5
    add_box("EastWing_Plinth", (4.6, 9.2, 0.38), (ex, ey, 0.19), mats["brick_red"], col, bevel=0.02)
    add_box("EastWing_Deck", (4.5, 9.0, 0.10), (ex, ey, 0.40), mats["concrete"], col)
    add_box("EastWing_WallsUpper", (3.2, 8.6, 2.35), (ex + 0.65, ey, 2.70), mats["cream_wall"], col)
    add_box("EastWing_WallsGreen", (3.26, 8.66, 1.12), (ex + 0.65, ey, 0.98), mats["school_green"], col)
    add_box("EastWing_RoofW", (3.2, 9.4, 0.12), (ex - 0.35, ey, 4.18), mats["roof_red"], col, rot=(0, math.radians(-18), 0), bevel=0.015)
    add_box("EastWing_RoofE", (3.2, 9.4, 0.12), (ex + 1.85, ey, 4.18), mats["roof_red"], col, rot=(0, math.radians(18), 0), bevel=0.015)
    add_box("EastWing_Ridge", (0.34, 9.5, 0.15), (ex + 0.75, ey, 4.68), mats["roof_red_dark"], col)
    for idx, wy in enumerate((-1.4, 1.5, 4.2)):
        add_window_unit(f"EastWin_{idx}", (ex - 0.98, ey + wy, 2.22), math.radians(-90), mats, col)

    # Traditional Clay Drinking-Water Pot Stand (Yay-Oh-Sin) beside East Wing (X=8.1, Y=2.4)
    yx, yy = 8.1, 2.4
    add_box("WaterStand_PostL", (0.10, 0.10, 1.85), (yx, yy - 0.65, 0.92), mats["wood_dark"], col)
    add_box("WaterStand_PostR", (0.10, 0.10, 1.85), (yx, yy + 0.65, 0.92), mats["wood_dark"], col)
    add_box("WaterStand_Shelf", (0.58, 1.45, 0.08), (yx, yy, 0.78), mats["wood_warm"], col, bevel=0.01)
    add_box("WaterStand_Roof", (0.95, 1.75, 0.08), (yx, yy, 1.92), mats["roof_red"], col, rot=(0, math.radians(-12), 0), bevel=0.01)
    for pi, py in enumerate((-0.34, 0.34)):
        add_sphere(f"ClayWaterPot_{pi}", 0.24, (yx, yy + py, 1.02), mats["terracotta"], col, scale=(1.0, 1.0, 1.08), subdiv=2)
        add_cyl(f"ClayWaterPot_Lid_{pi}", 0.14, 0.04, (yx, yy + py, 1.27), mats["terracotta"], col, segs=14)
        add_cyl(f"WaterDipperCup_{pi}", 0.055, 0.08, (yx - 0.15, yy + py, 1.32), mats["iron"], col, segs=12)


def build_flagpole_and_trees(col_school, col_trees, mats):
    # Stepped Brick-and-Cream Assembly Flagpole at (-2.8, 1.8)
    fx, fy = -2.8, 1.8
    add_cyl("FlagPlinth_1", 1.25, 0.20, (fx, fy, 0.10), mats["brick_red"], col_school, segs=8, smooth=False)
    add_cyl("FlagPlinth_2", 0.92, 0.22, (fx, fy, 0.30), mats["cream_wall"], col_school, segs=8, smooth=False)
    add_cyl("FlagPlinth_3", 0.58, 0.18, (fx, fy, 0.48), mats["school_green"], col_school, segs=8, smooth=False)
    add_cyl("Flagpole_Mast", 0.058, 5.2, (fx, fy, 3.12), mats["cream_wall"], col_school, segs=16)
    add_sphere("Flagpole_Finial", 0.11, (fx, fy, 5.76), mats["gold"], col_school)

    # Waving multicolor school banner
    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=12, y_segments=6, size=0.65)
    for v in bm.verts:
        v.co.x += 0.65
        v.co.y = 0.07 * math.sin(v.co.x * 5.0)
        v.co.z *= 0.65
    mesh = bpy.data.meshes.new("SchoolFlag")
    bm.to_mesh(mesh)
    bm.free()
    flag = bpy.data.objects.new("SchoolFlag", mesh)
    flag.location = (fx, fy, 5.18)
    flag.data.materials.append(mats["house_yellow"])
    set_smooth(flag, True)
    link_obj(flag, col_school)

    # Massive Ancient Banyan Tree (Nyan Pin) shading East-South game area (X=7.2, Y=-1.8)
    tx, ty = 7.2, -1.8
    add_cone("Banyan_Trunk", 1.15, 0.66, 3.1, (tx, ty, 1.55), mats["bark"], col_trees, segs=14)
    # Sculpted spreading surface roots
    for ri in range(5):
        ang = ri * (2 * math.pi / 5) + 0.3
        add_cone(
            f"Banyan_Root_{ri}", 0.28, 0.08, 1.5,
            (tx + math.cos(ang) * 0.95, ty + math.sin(ang) * 0.95, 0.22),
            mats["bark"], col_trees,
            rot=(math.sin(ang) * 1.15, -math.cos(ang) * 1.15, 0),
            segs=8,
        )
    limbs = [
        ((-1.05, -0.55, 3.15), (0.35, -0.58, 0.4), 0.38, 2.5),
        ((1.05, 0.45, 3.25), (-0.30, 0.62, -0.2), 0.36, 2.5),
        ((-0.45, 1.05, 3.25), (-0.62, -0.25, 0.2), 0.32, 2.2),
        ((0.55, -1.05, 3.15), (0.68, 0.30, -0.3), 0.32, 2.2),
    ]
    for i, (off, rot, r, ln) in enumerate(limbs):
        add_cone(f"Banyan_Limb_{i}", r, r * 0.55, ln, (tx + off[0], ty + off[1], off[2]), mats["bark"], col_trees, rot=rot, segs=10)
    for i, (rx, ry, h) in enumerate([(-1.6, -0.9, 3.1), (1.4, 0.8, 3.1), (-0.9, 1.3, 2.9), (1.0, -1.4, 2.8), (-1.9, 0.2, 2.7)]):
        add_cyl(f"Banyan_AerialRoot_{i}", 0.045, h, (tx + rx, ty + ry, h * 0.5), mats["bark"], col_trees, segs=8)

    puffs = [
        ((0.0, 0.0, 4.9), 2.65, (1.22, 1.18, 0.76)),
        ((-1.9, -1.0, 4.2), 1.85, (1.12, 1.05, 0.78)),
        ((1.8, 0.9, 4.35), 1.90, (1.12, 1.08, 0.78)),
        ((-0.8, 1.7, 4.4), 1.75, (1.08, 1.08, 0.75)),
        ((1.0, -1.6, 4.15), 1.70, (1.05, 1.05, 0.75)),
        ((0.1, 0.2, 5.85), 1.75, (1.1, 1.1, 0.76)),
    ]
    for i, (off, rad, sc) in enumerate(puffs):
        m = mats["foliage_sun"] if i % 2 else mats["foliage"]
        add_sphere(f"Banyan_Canopy_{i}", rad, (tx + off[0], ty + off[1], off[2]), m, col_trees, scale=sc, subdiv=2)

    # Golden Padauk Tree framing the West side (X=-11.8, Y=3.5) with golden flower puffs!
    px, py = -11.8, 3.5
    add_cone("Padauk_Trunk", 0.52, 0.30, 3.0, (px, py, 1.5), mats["bark"], col_trees, segs=10)
    for i, (off, rad, m) in enumerate([
        ((0.0, 0.0, 4.0), 2.1, mats["foliage"]),
        ((-1.2, -0.7, 3.4), 1.45, mats["foliage_sun"]),
        ((1.1, 0.6, 3.5), 1.45, mats["foliage"]),
        ((0.3, -0.8, 4.25), 0.78, mats["flower_gold"]),
        ((-0.7, 0.6, 4.10), 0.68, mats["flower_gold"]),
    ]):
        add_sphere(f"Padauk_Canopy_{i}", rad, (px + off[0], py + off[1], off[2]), m, col_trees, scale=(1.1, 1.1, 0.78), subdiv=2)


def build_games_and_bicycle_shed(col_games, col_shed, mats):
    # 1) Gaw Li (Marbles) Chalk Ring, Holes & 12 Glossy Marbles under Banyan shade (X=4.6, Y=-1.6)
    gx, gy = 4.6, -1.6
    bm = bmesh.new()
    segs = 36
    r_major, r_minor = 0.85, 0.022
    for i in range(segs):
        a = 2 * math.pi * i / segs
        bm.verts.new((r_major * math.cos(a), r_major * math.sin(a), 0.008))
        bm.verts.new(((r_major + r_minor * 2) * math.cos(a), (r_major + r_minor * 2) * math.sin(a), 0.008))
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

    for hi, (hx, hy) in enumerate([(-0.28, 0.12), (0.30, -0.18), (0.02, 0.38)]):
        add_cyl(f"GawLi_Hole_{hi}", 0.08, 0.010, (gx + hx, gy + hy, 0.005), mats["mud_dark"], col_games, segs=14)
    m_mats = [mats["marble_blue"], mats["marble_red"], mats["marble_green"], mats["gold"]]
    for mi, (mx, my) in enumerate([
        (-0.20, -0.25), (0.16, 0.08), (-0.06, 0.25), (0.40, 0.20), (-0.45, 0.06),
        (0.06, -0.44), (-0.34, -0.42), (0.28, -0.35), (0.50, -0.05), (-0.12, -0.05),
    ]):
        add_sphere(f"GawLi_Marble_{mi}", 0.040, (gx + mx, gy + my, 0.040), m_mats[mi % 4], col_games, subdiv=2)
    # Tin marble box beside ring
    add_box("GawLi_TinBox", (0.24, 0.18, 0.08), (gx - 0.98, gy + 0.32, 0.04), mats["house_blue"], col_games, rot=(0, 0, 0.4), bevel=0.01)

    # 2) Gyin (Wooden Spinning Tops) + Coiled Rope (X=5.2, Y=-3.3)
    top_x, top_y = 5.2, -3.3
    for ti, (dx, dy, tilt) in enumerate([(0.0, 0.0, 14), (-0.28, 0.15, -20)]):
        add_cone(f"Gyin_Body_{ti}", 0.11, 0.014, 0.15, (top_x + dx, top_y + dy, 0.115), mats["wood_warm"], col_games, rot=(math.radians(tilt), 0, 0), segs=18)
        add_sphere(f"Gyin_Cap_{ti}", 0.11, (top_x + dx, top_y + dy - 0.015, 0.175), mats["house_red"] if ti == 0 else mats["house_blue"], col_games, scale=(1.0, 1.0, 0.42), subdiv=2)
        add_cone(f"Gyin_Tip_{ti}", 0.018, 0.002, 0.045, (top_x + dx, top_y + dy + 0.02, 0.032), mats["iron"], col_games, rot=(math.radians(tilt), 0, 0), segs=12)
    add_cyl("Gyin_RopeCoil", 0.14, 0.018, (top_x + 0.25, top_y + 0.10, 0.010), mats["rope"], col_games, segs=18)

    # 3) Red-Clay Shun Khwet Pauk (Myay-Ni Mud Cup Pop) Arena (X=2.6, Y=-2.8, clear of Mone Zay Tan)
    mx, my = 2.6, -2.8
    add_cyl("ShunPauk_RedClayPad", 1.05, 0.024, (mx, my, 0.012), mats["red_clay"], col_games, segs=32)
    add_cone("ShunPauk_CupIntact", 0.18, 0.11, 0.15, (mx - 0.28, my + 0.16, 0.085), mats["red_clay_wet"], col_games, segs=20)
    add_cone("ShunPauk_CupPopped", 0.19, 0.13, 0.12, (mx + 0.26, my - 0.06, 0.075), mats["red_clay_wet"], col_games, segs=20)
    add_sphere("ShunPauk_ClayLump", 0.13, (mx + 0.02, my + 0.42, 0.10), mats["red_clay"], col_games, scale=(1.2, 0.95, 0.8), subdiv=2)
    # Stone border pebbles around mud pad
    for si in range(10):
        ang = si * (2 * math.pi / 10)
        add_sphere(f"ShunPauk_Stone_{si}", 0.09, (mx + math.cos(ang) * 1.05, my + math.sin(ang) * 1.05, 0.045), mats["stone"], col_games, scale=(1.2, 0.9, 0.65), subdiv=1)

    # 4) Htote See Toe (Chalk Grid) & Dodgeball at West Courtyard (X=-6.8, Y=-2.2)
    hx, hy = -6.8, -2.2
    w, h = 4.4, 5.6
    for lname, lsize, lloc in [
        ("HST_Top", (w, 0.07, 0.012), (hx, hy + h * 0.5, 0.007)),
        ("HST_Bot", (w, 0.07, 0.012), (hx, hy - h * 0.5, 0.007)),
        ("HST_Mid1", (w, 0.07, 0.012), (hx, hy + h * 0.16, 0.007)),
        ("HST_Mid2", (w, 0.07, 0.012), (hx, hy - h * 0.16, 0.007)),
        ("HST_Left", (0.07, h, 0.012), (hx - w * 0.5, hy, 0.007)),
        ("HST_Right", (0.07, h, 0.012), (hx + w * 0.5, hy, 0.007)),
        ("HST_Spine", (0.07, h, 0.012), (hx, hy, 0.007)),
    ]:
        add_box(lname, lsize, lloc, mats["chalk"], col_games)
    add_sphere("Dodgeball_Red", 0.14, (hx + 2.55, hy - 1.2, 0.14), mats["house_red"], col_games, subdiv=2)
    for si, (fx_off, fy_off, rot_z) in enumerate([(-2.45, -2.8, 0.3), (2.45, -2.8, -0.4)]):
        add_box(f"Sideline_FlipFlop_{si}", (0.12, 0.25, 0.025), (hx + fx_off, hy + fy_off, 0.014), mats["slate_blue"], col_games, rot=(0, 0, rot_z), bevel=0.008)

    # 5) West Covered Bicycle Shed (X=-11.2, Y=-3.2) + Two Colorful Bicycles
    shx, shy = -11.4, -3.2
    for py in (-1.8, 1.8):
        add_cyl(f"BikeShed_PostF_{py}", 0.07, 2.1, (shx + 1.1, shy + py, 1.05), mats["wood_dark"], col_shed, segs=10)
        add_cyl(f"BikeShed_PostB_{py}", 0.07, 1.9, (shx - 1.1, shy + py, 0.95), mats["wood_dark"], col_shed, segs=10)
    add_box("BikeShed_Roof", (2.8, 4.3, 0.10), (shx, shy, 2.08), mats["school_green"], col_shed, rot=(0, math.radians(-8), 0), bevel=0.015)

    for bi, (bx, by, bmat) in enumerate([(shx + 0.1, shy - 0.8, mats["slate_blue"]), (shx + 0.1, shy + 0.7, mats["house_red"])]):
        for wi, wy_off in enumerate((-0.48, 0.48)):
            add_cyl(f"ShedBike_{bi}_Wheel_{wi}", 0.30, 0.048, (bx, by + wy_off, 0.30), mats["tire"], col_shed, rot=(0, math.radians(90), 0), segs=20)
            add_cyl(f"ShedBike_{bi}_Rim_{wi}", 0.22, 0.055, (bx, by + wy_off, 0.30), mats["iron"], col_shed, rot=(0, math.radians(90), 0), segs=14)
        add_cyl(f"ShedBike_{bi}_Frame", 0.024, 0.62, (bx, by, 0.58), bmat, col_shed, rot=(math.radians(82), 0, 0), segs=10)
        add_cyl(f"ShedBike_{bi}_Fork", 0.022, 0.58, (bx, by + 0.36, 0.56), bmat, col_shed, rot=(math.radians(18), 0, 0), segs=10)
        add_cyl(f"ShedBike_{bi}_Bar", 0.018, 0.46, (bx, by + 0.28, 0.86), mats["iron"], col_shed, rot=(0, math.radians(90), 0), segs=10)


def build_gate_stall_and_life(col_gate, col_stall, mats):
    # Perimeter Gate & Brick Walls along Y = -9.2 + vibrant Bougainvillea flower clusters!
    gy = -9.2
    for side, px in (("L", -4.2), ("R", 1.2)):
        add_box(f"Gate_Pillar_{side}", (0.68, 0.68, 2.55), (px, gy, 1.28), mats["brick_red"], col_gate, bevel=0.02)
        add_box(f"Gate_Cap_{side}", (0.84, 0.84, 0.22), (px, gy, 2.62), mats["cream_wall"], col_gate, bevel=0.02)
        add_sphere(f"Gate_Finial_{side}", 0.14, (px, gy, 2.82), mats["gold"], col_gate)

    add_box("Wall_West", (9.2, 0.34, 1.25), (-9.2, gy, 0.62), mats["cream_wall"], col_gate)
    add_box("Wall_WestBase", (9.26, 0.38, 0.42), (-9.2, gy, 0.21), mats["brick_red"], col_gate)
    add_box("Wall_East", (11.2, 0.34, 1.25), (7.2, gy, 0.62), mats["cream_wall"], col_gate)
    add_box("Wall_EastBase", (11.26, 0.38, 0.42), (7.2, gy, 0.21), mats["brick_red"], col_gate)

    add_box("Gate_Wing_L", (1.95, 0.09, 1.65), (-4.9, gy + 0.95, 0.85), mats["school_green"], col_gate, rot=(0, 0, math.radians(78)))
    add_box("Gate_Wing_R", (1.95, 0.09, 1.65), (1.9, gy + 0.95, 0.85), mats["school_green"], col_gate, rot=(0, 0, math.radians(-78)))

    # Bougainvillea Magenta Flower Bushes spilling over the perimeter wall
    for bi, (bx, by) in enumerate([(-6.5, gy + 0.2), (-9.5, gy + 0.2), (4.5, gy + 0.2), (8.8, gy + 0.2)]):
        add_sphere(f"Boug_Leaf_{bi}", 0.55, (bx, by, 1.22), mats["foliage"], col_gate, scale=(1.3, 0.8, 0.75), subdiv=2)
        for fi, (ox, oz) in enumerate([(-0.25, 0.2), (0.18, 0.28), (0.0, 0.1)]):
            add_sphere(f"Boug_Flower_{bi}_{fi}", 0.24, (bx + ox, by - 0.08, 1.28 + oz), mats["bougainvillea"], col_gate, subdiv=1)

    # Rich Mone Zay Tan Street Snack Stall inside East Gate (X=5.4, Y=-5.6)
    sx, sy = 5.4, -5.6
    add_box("Stall_TableTop", (2.6, 1.05, 0.08), (sx, sy, 0.78), mats["wood_warm"], col_stall, bevel=0.01)
    add_box("Stall_LowerApron", (2.45, 0.92, 0.52), (sx, sy, 0.48), mats["house_blue"], col_stall, bevel=0.01)
    for px in (-1.22, 1.22):
        for py in (-0.45, 0.45):
            add_cyl(f"Stall_Post_{px}_{py}", 0.036, 2.35, (sx + px, sy + py, 1.18), mats["wood_dark"], col_stall, segs=10)
    # Striped Terracotta & Cream Canopy Roof
    add_box("Stall_CanopyMain", (2.95, 1.70, 0.08), (sx, sy, 2.38), mats["roof_red"], col_stall, rot=(math.radians(-10), 0, 0), bevel=0.015)
    for si in (-0.9, -0.3, 0.3, 0.9):
        add_box(f"Stall_CanopyStripe_{si}", (0.30, 1.72, 0.09), (sx + si, sy, 2.39), mats["cream_wall"], col_stall, rot=(math.radians(-10), 0, 0))

    # Colorful triangular pennant bunting across front of stall
    b_mats = [mats["house_yellow"], mats["bougainvillea"], mats["house_blue"], mats["house_green"], mats["roof_red"]]
    for pi in range(7):
        px = sx - 1.05 + pi * 0.35
        add_cone(f"Stall_Pennant_{pi}", 0.11, 0.005, 0.20, (px, sy - 0.52, 2.15), b_mats[pi % 5], col_stall, rot=(math.radians(180), 0, 0), segs=4, smooth=False)

    # Glowing warm tungsten bulb under canopy + actual point light!
    add_sphere("Stall_GlowBulb", 0.075, (sx, sy - 0.15, 2.15), mats["bulb_glow"], col_stall, subdiv=1)
    bulb_l = bpy.data.lights.new("Stall_WarmLight", type='POINT')
    bulb_l.energy = 85.0
    bulb_l.color = (1.0, 0.72, 0.32)
    bulb_l.shadow_soft_size = 0.25
    bulb_o = bpy.data.objects.new("Stall_WarmLight", bulb_l)
    bulb_o.location = (sx, sy - 0.15, 2.02)
    link_obj(bulb_o, col_stall)

    # Stall Snacks: Mohinga pot, clay jars, glass candy jars, Ah-kyaw tray & Lucky Draw board
    add_cyl("Stall_MohingaPot", 0.26, 0.30, (sx - 0.72, sy + 0.05, 0.96), mats["iron"], col_stall, segs=18)
    add_cyl("Stall_PickleJar1", 0.15, 0.26, (sx - 0.16, sy + 0.14, 0.95), mats["terracotta"], col_stall, segs=14)
    add_cyl("Stall_SnackJar2", 0.13, 0.28, (sx + 0.28, sy - 0.05, 0.96), mats["marble_red"], col_stall, segs=14)
    add_cyl("Stall_SnackJar3", 0.13, 0.28, (sx + 0.65, sy + 0.08, 0.96), mats["gold"], col_stall, segs=14)
    add_cyl("Stall_BambooTray", 0.26, 0.04, (sx + 0.92, sy - 0.12, 0.84), mats["wood_warm"], col_stall, segs=16)
    add_box("Stall_LuckyDrawBoard", (0.50, 0.05, 0.66), (sx - 1.22, sy - 0.48, 1.55), mats["house_yellow"], col_stall, bevel=0.01)

    for si, (stx, sty) in enumerate([(sx - 0.65, sy - 1.1), (sx + 0.48, sy - 1.1)]):
        add_box(f"Stall_StoolTop_{si}", (0.44, 0.28, 0.05), (stx, sty, 0.29), mats["wood_warm"], col_stall, bevel=0.008)
        add_box(f"Stall_StoolLegL_{si}", (0.05, 0.24, 0.27), (stx - 0.17, sty, 0.135), mats["wood_dark"], col_stall)
        add_box(f"Stall_StoolLegR_{si}", (0.05, 0.24, 0.27), (stx + 0.17, sty, 0.135), mats["wood_dark"], col_stall)

    # Cute Sleepy Golden-Brown Schoolyard Puppy (Ah-Nyo) curled near veranda steps (X=2.4, Y=3.6)
    px, py = 2.4, 3.6
    add_sphere("Puppy_Body", 0.19, (px, py, 0.13), mats["puppy_gold"], col_stall, scale=(1.28, 0.96, 0.72), subdiv=2)
    add_sphere("Puppy_Head", 0.125, (px - 0.18, py - 0.05, 0.18), mats["puppy_gold"], col_stall, subdiv=2)
    for es, ey_off in (("L", 0.085), ("R", -0.085)):
        add_sphere(f"Puppy_Ear_{es}", 0.048, (px - 0.19, py - 0.05 + ey_off, 0.22), mats["wood_dark"], col_stall, scale=(0.8, 0.5, 1.45), subdiv=1)
        add_sphere(f"Puppy_Paw_{es}", 0.042, (px - 0.24, py - 0.04 + ey_off * 0.7, 0.04), mats["puppy_gold"], col_stall, scale=(1.5, 0.85, 0.65), subdiv=1)
    add_sphere("Puppy_Tail", 0.04, (px + 0.22, py + 0.06, 0.12), mats["puppy_gold"], col_stall, scale=(1.6, 0.7, 0.7), rot=(0, 0.4, 0.6), subdiv=1)
    add_sphere("Puppy_Nose", 0.026, (px - 0.28, py - 0.05, 0.18), mats["tire"], col_stall, subdiv=1)
    add_box("Puppy_Collar", (0.04, 0.18, 0.17), (px - 0.11, py - 0.03, 0.16), mats["house_red"], col_stall, bevel=0.01)


def setup_cinematic_lighting_and_film_grain(col):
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

    # Vibrant Golden-Hour Myanmar Sky Gradient (Apricot Horizon -> Turquoise -> Rich Azure)
    world = bpy.data.worlds.new("MyanmarGoldenHourSky")
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (1.00, 0.76, 0.48, 1.0)
    el1 = ramp.color_ramp.elements.new(0.12)
    el1.color = (0.76, 0.87, 0.90, 1.0)
    ramp.color_ramp.elements[-1].position = 0.48
    ramp.color_ramp.elements[-1].color = (0.28, 0.56, 0.88, 1.0)
    bg.inputs["Strength"].default_value = 0.95
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    scene.world = world

    try:
        scene.view_settings.view_transform = 'AgX'
        scene.view_settings.look = 'AgX - High Contrast'
    except Exception:
        pass
    scene.view_settings.exposure = 0.12

    # 1. Warm Golden-Hour Late-Afternoon Sun bathing the stepping path, hero & veranda!
    sun_d = bpy.data.lights.new("GoldenHourSun", type='SUN')
    sun_d.energy = 3.6
    sun_d.color = (1.0, 0.83, 0.54)
    sun_d.angle = math.radians(2.5)
    sun_o = bpy.data.objects.new("GoldenHourSun", sun_d)
    sun_o.location = (-12.0, -14.0, 14.0)
    sun_o.rotation_euler = (math.radians(52), math.radians(-18), math.radians(-32))
    link_obj(sun_o, col)

    # 2. Cool Azure Sky Bounce Fill (rich warm-vs-cool storybook color contrast!)
    fill_d = bpy.data.lights.new("CoolSkyBounce", type='AREA')
    fill_d.energy = 115.0
    fill_d.size = 20.0
    fill_d.color = (0.44, 0.75, 1.0)
    fill_o = bpy.data.objects.new("CoolSkyBounce", fill_d)
    fill_o.location = (13.0, -10.0, 9.0)
    fill_o.rotation_euler = (math.radians(65), 0.0, math.radians(45))
    link_obj(fill_o, col)

    # 3. Warm Veranda Interior Lantern Spill (invites eye toward school doorway)
    ver_d = bpy.data.lights.new("VerandaWarmGlow", type='POINT')
    ver_d.energy = 140.0
    ver_d.color = (1.0, 0.72, 0.34)
    ver_d.shadow_soft_size = 0.6
    ver_o = bpy.data.objects.new("VerandaWarmGlow", ver_d)
    ver_o.location = (-0.8, 5.2, 2.7)
    link_obj(ver_o, col)

    # Cinematic Hero Camera capturing entire L-shaped campus, trees, games, stall & walking student
    cam_d = bpy.data.cameras.new("MainCamera")
    cam_d.lens = 21.5
    cam_d.dof.use_dof = True
    cam_d.dof.focus_distance = 10.2
    cam_d.dof.aperture_fstop = 5.6
    cam = bpy.data.objects.new("MainCamera", cam_d)
    cam.location = (-2.2, -9.8, 3.55)
    direction = Vector((0.65, 0.8, 1.55)) - cam.location
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    link_obj(cam, col)
    scene.camera = cam

    # === BLENDER 5.2 COMPOSITOR: WARM STORYBOOK GRADE + HALATION + HEAVY NOSTALGIC FILM GRAIN ===
    scene.use_nodes = True
    ng = bpy.data.node_groups.new("NostalgicStorybookFilm", 'CompositorNodeTree')
    ng.interface.new_socket(name="Image", in_out='OUTPUT', socket_type='NodeSocketColor')
    scene.compositing_node_group = ng

    def sock_in(node, name, stype=None):
        for i in node.inputs:
            if i.name == name and (stype is None or i.type == stype):
                return i
        raise KeyError(f"{node.name} missing input {name}/{stype}")

    def sock_out(node, name, stype=None):
        for o in node.outputs:
            if o.name == name and (stype is None or o.type == stype):
                return o
        raise KeyError(f"{node.name} missing output {name}/{stype}")

    rl = ng.nodes.new("CompositorNodeRLayers")
    out_n = ng.nodes.new("NodeGroupOutput")

    # 1) Warm sunlit halation (Fog Glow)
    glare = ng.nodes.new("CompositorNodeGlare")
    glare.inputs["Type"].default_value = "Fog Glow"
    glare.inputs["Threshold"].default_value = 0.85
    glare.inputs["Strength"].default_value = 0.28
    glare.inputs["Size"].default_value = 0.65

    # 2) Cinematic warm highlights + subtle cool shadows
    cb = ng.nodes.new("CompositorNodeColorBalance")
    sock_in(cb, "Lift", "RGBA").default_value = (0.97, 0.98, 1.04, 1.0)
    sock_in(cb, "Gamma", "RGBA").default_value = (1.04, 1.01, 0.96, 1.0)
    sock_in(cb, "Gain", "RGBA").default_value = (1.10, 1.03, 0.91, 1.0)

    # 3) Soft Vintage Vignette (Ellipse Mask + Gaussian Blur -> Multiply)
    emask = ng.nodes.new("CompositorNodeEllipseMask")
    sz_e = sock_in(emask, "Size", "VECTOR")
    sz_e.default_value = (0.94, 0.88) if len(sz_e.default_value) == 2 else (0.94, 0.88, 0.0)
    blur = ng.nodes.new("CompositorNodeBlur")
    sz_b = sock_in(blur, "Size", "VECTOR")
    sz_b.default_value = (260.0, 260.0) if len(sz_b.default_value) == 2 else (260.0, 260.0, 0.0)
    mix_vig = ng.nodes.new("ShaderNodeMix")
    mix_vig.data_type = 'RGBA'
    mix_vig.blend_type = 'MULTIPLY'
    sock_in(mix_vig, "Factor", "VALUE").default_value = 0.24

    # 4) Fine Rich Nostalgic Film Grain ("so much grainer"!)
    grain_noise = ng.nodes.new("ShaderNodeTexNoise")
    grain_noise.inputs["Scale"].default_value = 820.0
    grain_noise.inputs["Detail"].default_value = 8.0
    grain_noise.inputs["Roughness"].default_value = 0.80

    grain_bw = ng.nodes.new("CompositorNodeRGBToBW")
    grain_ramp = ng.nodes.new("ShaderNodeValToRGB")
    grain_ramp.color_ramp.elements[0].position = 0.25
    grain_ramp.color_ramp.elements[0].color = (0.30, 0.28, 0.25, 1.0)
    grain_ramp.color_ramp.elements[1].position = 0.75
    grain_ramp.color_ramp.elements[1].color = (0.74, 0.70, 0.65, 1.0)

    mix_grain = ng.nodes.new("ShaderNodeMix")
    mix_grain.data_type = 'RGBA'
    mix_grain.blend_type = 'OVERLAY'
    sock_in(mix_grain, "Factor", "VALUE").default_value = 0.30

    # Wire Compositor pipeline cleanly
    ng.links.new(sock_out(rl, "Image", "RGBA"), sock_in(glare, "Image", "RGBA"))
    ng.links.new(sock_out(glare, "Image", "RGBA"), sock_in(cb, "Image", "RGBA"))

    ng.links.new(sock_out(emask, "Mask"), sock_in(blur, "Image", "RGBA"))
    ng.links.new(sock_out(cb, "Image", "RGBA"), sock_in(mix_vig, "A", "RGBA"))
    ng.links.new(sock_out(blur, "Image", "RGBA"), sock_in(mix_vig, "B", "RGBA"))

    ng.links.new(sock_out(grain_noise, "Factor", "VALUE"), grain_ramp.inputs[0])
    ng.links.new(sock_out(mix_vig, "Result", "RGBA"), sock_in(mix_grain, "A", "RGBA"))
    ng.links.new(sock_out(grain_ramp, "Color", "RGBA"), sock_in(mix_grain, "B", "RGBA"))
    ng.links.new(sock_out(mix_grain, "Result", "RGBA"), out_n.inputs[0])

    # Enable live compositor preview in 3D Viewports!
    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.shading.use_compositor = 'ALWAYS'


def build_myanmar_world():
    clear_scene()
    col_light = get_or_create_collection("Lighting_Camera")
    col_ground = get_or_create_collection("World_Ground")
    col_school = get_or_create_collection("World_SchoolBuilding")
    col_trees = get_or_create_collection("World_Trees")
    col_games = get_or_create_collection("World_TraditionalGames")
    col_shed = get_or_create_collection("World_BicycleShed")
    col_gate = get_or_create_collection("World_GateFence")
    col_stall = get_or_create_collection("World_MoneZayTan")

    mats = {
        "dirt": make_painterly_mat("Dirt_Courtyard", (0.64, 0.45, 0.28), (0.50, 0.34, 0.20), noise_scale=3.2, roughness=0.92, bump_strength=0.08),
        "dirt_light": make_painterly_mat("Dirt_Path", (0.72, 0.54, 0.34), (0.58, 0.42, 0.26), noise_scale=4.0, roughness=0.90, bump_strength=0.06),
        "grass": make_painterly_mat("Tropical_Grass", (0.28, 0.56, 0.24), (0.16, 0.38, 0.16), noise_scale=5.0, roughness=0.88, bump_strength=0.08),
        "grass_bright": make_painterly_mat("Tropical_GrassBright", (0.42, 0.68, 0.25), (0.24, 0.48, 0.18), noise_scale=7.0, roughness=0.85),
        "asphalt": make_painterly_mat("Front_Road", (0.36, 0.32, 0.30), (0.25, 0.22, 0.21), noise_scale=4.5, roughness=0.92),
        "concrete": make_painterly_mat("Concrete_Plinth", (0.78, 0.74, 0.66), (0.64, 0.60, 0.52), noise_scale=5.5, roughness=0.88, bump_strength=0.05),
        "stone": make_painterly_mat("Stepping_Stone", (0.66, 0.63, 0.58), (0.50, 0.48, 0.44), noise_scale=7.0, roughness=0.85),
        "brick_red": make_painterly_mat("Brick_Terracotta", (0.74, 0.34, 0.27), (0.54, 0.22, 0.17), noise_scale=8.5, roughness=0.84, bump_strength=0.08),
        "cream_wall": make_painterly_mat("School_CreamWall", (0.95, 0.89, 0.74), (0.84, 0.77, 0.60), noise_scale=3.8, roughness=0.84, bump_strength=0.03),
        "school_green": make_painterly_mat("School_SageGreen", (0.20, 0.47, 0.32), (0.12, 0.34, 0.22), noise_scale=5.0, roughness=0.68, bump_strength=0.03),
        "interior_dark": make_painterly_mat("Interior_Shadow", (0.12, 0.10, 0.10), (0.07, 0.06, 0.07), roughness=0.92, ao_darken=0.0),
        "wood_dark": make_painterly_mat("Teak_Dark", (0.28, 0.16, 0.09), (0.18, 0.10, 0.05), noise_scale=8.0, roughness=0.76, bump_strength=0.06),
        "wood_warm": make_painterly_mat("Teak_Warm", (0.58, 0.36, 0.18), (0.42, 0.24, 0.11), noise_scale=7.5, roughness=0.72, bump_strength=0.05),
        "roof_red": make_painterly_mat("Roof_Terracotta", (0.76, 0.33, 0.26), (0.58, 0.22, 0.17), noise_scale=5.0, roughness=0.58, metallic=0.18),
        "roof_red_dark": make_painterly_mat("Roof_TerracottaDark", (0.56, 0.22, 0.17), (0.40, 0.15, 0.11), noise_scale=6.0, roughness=0.62, metallic=0.18),
        "roof_gold": make_painterly_mat("Roof_MustardTrim", (0.76, 0.56, 0.20), (0.60, 0.42, 0.14), roughness=0.55),
        "bark": make_painterly_mat("Banyan_Bark", (0.36, 0.25, 0.18), (0.22, 0.15, 0.10), noise_scale=8.0, roughness=0.92, bump_strength=0.12),
        "foliage": make_painterly_mat("Foliage_SagePine", (0.22, 0.52, 0.25), (0.12, 0.34, 0.16), noise_scale=4.5, roughness=0.80, bump_strength=0.06),
        "foliage_sun": make_painterly_mat("Foliage_SunChartreuse", (0.42, 0.68, 0.24), (0.22, 0.48, 0.18), noise_scale=5.0, roughness=0.78, bump_strength=0.05),
        "flower_gold": make_painterly_mat("Padauk_Gold", (0.94, 0.74, 0.18), (0.78, 0.54, 0.10), roughness=0.72, ao_darken=0.05),
        "bougainvillea": make_painterly_mat("Bougainvillea_Pink", (0.86, 0.22, 0.48), (0.64, 0.12, 0.34), roughness=0.72, ao_darken=0.08),
        "chalk": make_painterly_mat("Chalk_White", (0.96, 0.94, 0.88), (0.88, 0.84, 0.76), roughness=0.95, ao_darken=0.0),
        "mud_dark": make_painterly_mat("Mud_Dark", (0.34, 0.20, 0.12), (0.24, 0.14, 0.08), roughness=0.88),
        "red_clay": make_painterly_mat("RedClay_MyayNi", (0.72, 0.27, 0.16), (0.54, 0.18, 0.10), noise_scale=6.0, roughness=0.78, bump_strength=0.07),
        "red_clay_wet": make_painterly_mat("RedClay_Wet", (0.60, 0.20, 0.11), (0.44, 0.13, 0.07), noise_scale=8.0, roughness=0.28, coat=0.45),
        "marble_blue": make_painterly_mat("Marble_SlateBlue", (0.24, 0.54, 0.88), (0.14, 0.36, 0.70), roughness=0.10, coat=0.85, ao_darken=0.0),
        "marble_red": make_painterly_mat("Marble_TerracottaRed", (0.86, 0.24, 0.22), (0.64, 0.14, 0.12), roughness=0.12, coat=0.80, ao_darken=0.0),
        "marble_green": make_painterly_mat("Marble_Emerald", (0.18, 0.70, 0.38), (0.10, 0.48, 0.24), roughness=0.10, coat=0.85, ao_darken=0.0),
        "gold": make_painterly_mat("Brass_MustardGold", (0.86, 0.64, 0.20), (0.68, 0.46, 0.12), roughness=0.32, metallic=0.75),
        "iron": make_painterly_mat("Iron_Metal", (0.30, 0.32, 0.36), (0.18, 0.20, 0.24), roughness=0.45, metallic=0.82),
        "rope": make_painterly_mat("Cotton_Rope", (0.88, 0.82, 0.66), (0.74, 0.66, 0.50), roughness=0.92),
        "slate_blue": make_painterly_mat("SlateBlue_Paint", (0.31, 0.49, 0.65), (0.21, 0.35, 0.49), roughness=0.62),
        "terracotta": make_painterly_mat("Clay_Pot", (0.74, 0.37, 0.22), (0.56, 0.25, 0.14), noise_scale=7.0, roughness=0.72),
        "tire": make_painterly_mat("Rubber_Tire", (0.11, 0.10, 0.11), (0.07, 0.06, 0.07), roughness=0.82),
        "puppy_gold": make_painterly_mat("Puppy_Coat", (0.78, 0.52, 0.26), (0.60, 0.38, 0.16), noise_scale=9.0, roughness=0.78),
        "bulb_glow": make_painterly_mat("Tungsten_Bulb", (1.0, 0.88, 0.56), roughness=0.2, emission=(1.0, 0.78, 0.36), emission_strength=8.0, ao_darken=0.0),
        # 5 Historic House Colors
        "house_orange": make_painterly_mat("House_Anawrahta", (0.90, 0.45, 0.16), roughness=0.65),
        "house_yellow": make_painterly_mat("House_Kyansittha", (0.92, 0.72, 0.18), roughness=0.65),
        "house_green": make_painterly_mat("House_Bayinnaung", (0.20, 0.62, 0.34), roughness=0.65),
        "house_red": make_painterly_mat("House_Alaungpaya", (0.82, 0.24, 0.22), roughness=0.65),
        "house_blue": make_painterly_mat("House_Bandula", (0.26, 0.48, 0.76), roughness=0.65),
    }

    setup_cinematic_lighting_and_film_grain(col_light)
    build_ground_and_foliage(col_ground, mats)
    build_bigger_school_campus(col_school, mats)
    build_flagpole_and_trees(col_school, col_trees, mats)
    build_games_and_bicycle_shed(col_games, col_shed, mats)
    build_gate_stall_and_life(col_gate, col_stall, mats)
    print("Expanded colorful Myanmar school campus built successfully!")


if __name__ == "__main__":
    build_myanmar_world()
