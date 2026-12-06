"""Builds a deeply detailed, vibrant, Ghibli-inspired nostalgic 3D Myanmar
school campus & lush green football field with 4D celluloid film grain
compositing (`NostalgicStorybookFilm`) for Blender 5.2+."""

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


def make_ghibli_foliage_mat(name, col_shadow, col_mid, col_lit, noise_scale=4.0):
    """Painterly Ghibli-style ShaderToRGB cel-gradient foliage material:
    rich emerald/teal shadows + luminous chartreuse sunlit highlights."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    diff = nt.nodes.new("ShaderNodeBsdfDiffuse")
    diff.inputs["Color"].default_value = (1.0, 1.0, 1.0, 1.0)
    diff.inputs["Roughness"].default_value = 0.85

    s2r = nt.nodes.new("ShaderNodeShaderToRGB")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.14
    ramp.color_ramp.elements[0].color = (*col_shadow, 1.0)
    el_mid = ramp.color_ramp.elements.new(0.46)
    el_mid.color = (*col_mid, 1.0)
    ramp.color_ramp.elements[-1].position = 0.78
    ramp.color_ramp.elements[-1].color = (*col_lit, 1.0)

    # Subtle painted brush mottling
    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 5.0
    nramp = nt.nodes.new("ShaderNodeValToRGB")
    nramp.color_ramp.elements[0].position = 0.30
    nramp.color_ramp.elements[0].color = (0.86, 0.88, 0.90, 1.0)
    nramp.color_ramp.elements[1].position = 0.72
    nramp.color_ramp.elements[1].color = (1.08, 1.08, 0.98, 1.0)

    mix_paint = nt.nodes.new("ShaderNodeMix")
    mix_paint.data_type = 'RGBA'
    mix_paint.blend_type = 'MULTIPLY'
    mix_paint.inputs["Factor"].default_value = 0.65

    nt.links.new(diff.outputs["BSDF"], s2r.inputs["Shader"])
    nt.links.new(s2r.outputs["Color"], ramp.inputs["Fac"])
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], nramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mix_paint.inputs[6])
    nt.links.new(nramp.outputs["Color"], mix_paint.inputs[7])
    nt.links.new(mix_paint.outputs[2], out.inputs["Surface"])

    mat.diffuse_color = (*col_mid, 1.0)
    return mat


def make_storybook_mat(
    name,
    color_a,
    color_b=None,
    noise_scale=6.0,
    roughness=0.72,
    metallic=0.0,
    coat=0.0,
    bump_strength=0.04,
    emission=None,
    emission_strength=0.0,
    ao_darken=0.28,
):
    """Rich saturated painterly Principled BSDF shader with procedural variation + AO crevices."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    if color_b is None:
        color_b = tuple(max(0.0, c * 0.74) for c in color_a)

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
    noise.inputs["Detail"].default_value = 5.0
    noise.inputs["Roughness"].default_value = 0.65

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
        ao.inputs["Distance"].default_value = 0.55
        nt.links.new(ramp.outputs["Color"], ao.inputs["Color"])

        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = 'RGBA'
        mix_ao.blend_type = 'MULTIPLY'
        mix_ao.inputs["Factor"].default_value = ao_darken
        nt.links.new(ramp.outputs["Color"], mix_ao.inputs[6])
        nt.links.new(ao.outputs["AO"], mix_ao.inputs[7])
        nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])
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


def add_ghibli_cloud_canopy(name, clusters, mat, col, origin=(0, 0, 0)):
    """Builds a lush multi-puff stylized Ghibli foliage canopy with radial spherical normals."""
    bm = bmesh.new()
    ox, oy, oz = origin
    centers = []
    for cx, cy, cz, rad, sc in clusters:
        ret = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rad)
        for v in ret["verts"]:
            v.co.x = v.co.x * sc[0] + cx
            v.co.y = v.co.y * sc[1] + cy
            v.co.z = v.co.z * sc[2] + cz
        centers.append(Vector((cx, cy, cz)))

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = (ox, oy, oz)
    obj.data.materials.append(mat)
    set_smooth(obj, True)

    # Set smooth radial normals pointing outward from canopy center for Ghibli puff shading!
    avg_c = sum(centers, Vector((0, 0, 0))) / max(1, len(centers))
    normals = []
    for poly in obj.data.polygons:
        for li in poly.loop_indices:
            vi = obj.data.loops[li].vertex_index
            vco = obj.data.vertices[vi].co
            n = (vco - avg_c)
            n.z *= 0.85
            if n.length < 1e-4:
                n = Vector((0, 0, 1))
            normals.append(n.normalized())
    obj.data.normals_split_custom_set(normals)

    link_obj(obj, col)
    return obj


def add_window_unit(prefix, loc, rot_z, mats, col, has_flowerbox=True):
    """Detailed Burmese timber window: carved frame, louver slats, reflective glass, open shutters & flowerbox."""
    wx, wy, wz = loc
    rot_m = Matrix.Rotation(rot_z, 3, 'Z')

    def place(dx, dy, dz):
        v = rot_m @ Vector((dx, dy, dz))
        return (wx + v.x, wy + v.y, wz + v.z)

    add_box(f"{prefix}_Frame", (1.46, 0.20, 1.44), place(0, 0, 0), mats["wood_dark"], col, rot=(0, 0, rot_z), bevel=0.012)
    add_box(f"{prefix}_Sill", (1.62, 0.30, 0.08), place(0, -0.06, -0.73), mats["wood_warm"], col, rot=(0, 0, rot_z), bevel=0.01)
    # Recessed dark interior + glossy sky-reflecting glass panes + muntin crossbars
    add_box(f"{prefix}_Interior", (1.24, 0.05, 1.22), place(0, 0.04, 0), mats["interior_dark"], col, rot=(0, 0, rot_z))
    add_box(f"{prefix}_Glass", (1.22, 0.02, 1.18), place(0, 0.0, 0), mats["glass"], col, rot=(0, 0, rot_z))
    for bx in (-0.30, 0.0, 0.30):
        add_cyl(f"{prefix}_BarV_{bx}", 0.015, 1.20, place(bx, -0.02, 0), mats["wood_warm"], col, segs=8)
    add_box(f"{prefix}_BarH", (1.24, 0.03, 0.03), place(0, -0.02, 0.12), mats["wood_warm"], col, rot=(0, 0, rot_z))

    # Open green louvered shutters with horizontal louver ribs
    for side, sgn, s_ang in (("L", -1.0, -45.0), ("R", 1.0, 45.0)):
        add_box(
            f"{prefix}_Shutter_{side}",
            (0.58, 0.05, 1.20),
            place(sgn * 0.80, -0.22, 0),
            mats["school_green"],
            col,
            rot=(0, 0, rot_z + math.radians(s_ang)),
            bevel=0.008,
        )
        for li in (-0.35, -0.12, 0.12, 0.35):
            add_box(
                f"{prefix}_Louver_{side}_{li}",
                (0.46, 0.065, 0.035),
                place(sgn * 0.80, -0.22, li),
                mats["school_green_dark"],
                col,
                rot=(math.radians(20), 0, rot_z + math.radians(s_ang)),
            )

    if has_flowerbox:
        add_box(f"{prefix}_Planter", (1.18, 0.24, 0.20), place(0, -0.15, -0.84), mats["terracotta"], col, rot=(0, 0, rot_z), bevel=0.01)
        for fi, fx_off in enumerate((-0.38, -0.12, 0.14, 0.38)):
            add_sphere(f"{prefix}_Leaf_{fi}", 0.14, place(fx_off, -0.16, -0.68), mats["foliage"], col, scale=(1.1, 0.9, 0.7), subdiv=1)
            fm = mats["bougainvillea"] if fi % 2 == 0 else mats["flower_gold"]
            add_sphere(f"{prefix}_Bloom_{fi}", 0.075, place(fx_off, -0.18, -0.60), fm, col, subdiv=1)


def build_ground_and_football_field(col_ground, col_field, mats):
    """Lush emerald nostalgic Myanmar school football field on the West/Center-Left,
    warm golden-ochre courtyard & stone stepping path on the East!"""
    # Base courtyard earth across full 44m x 36m grounds
    add_box("Schoolyard_EarthBase", (44.0, 36.0, 0.14), (0.0, 0.0, -0.07), mats["dirt"], col_ground)

    # Outer tropical greenery surrounds & front sandy street
    for name, size, loc, m in [
        ("OuterLawn_North", (56.0, 14.0, 0.12), (0.0, 21.0, -0.05), mats["turf_deep"]),
        ("OuterLawn_West", (12.0, 42.0, 0.12), (-24.0, 1.0, -0.05), mats["turf_deep"]),
        ("OuterLawn_East", (12.0, 42.0, 0.12), (24.0, 1.0, -0.05), mats["turf_deep"]),
        ("FrontStreet_South", (56.0, 10.0, 0.12), (0.0, -15.5, -0.05), mats["asphalt"]),
    ]:
        add_box(name, size, loc, m, col_ground)

    # === THE NOSTALGIC GREEN MYANMAR SCHOOL FOOTBALL FIELD (X=-15.5..-1.8, Y=-8.0..+4.2) ===
    fx_c, fy_c = -8.6, -1.9
    fw, fh = 13.6, 12.2
    # Vibrant lush Ghibli-shaded grass pitch (slightly proud at Z=0.004)
    add_box("Football_GreenTurf", (fw, fh, 0.020), (fx_c, fy_c, -0.004), mats["turf_ghibli"], col_field)
    # Subtle mowed grass tone stripes across the pitch
    for si in range(-3, 4, 2):
        add_box(f"Football_Stripe_{si}", (fw - 0.3, 1.45, 0.008), (fx_c, fy_c + si * 1.55, 0.003), mats["turf_light"], col_field)

    # Worn muddy patches inside North & South goalmouths (below chalk line!)
    for gi, gy_pos in (("N", fy_c + 4.8), ("S", fy_c - 4.8)):
        add_cyl(f"Football_GoalMud_{gi}", 1.05, 0.008, (fx_c, gy_pos, 0.004), mats["red_clay"], col_field, segs=22)
    # Glossy rain puddle beside penalty box clear of chalk lines!
    add_cyl("Football_RainPuddle", 0.90, 0.008, (fx_c + 3.8, fy_c + 3.4, 0.008), mats["puddle"], col_field, segs=24)

    # Crisp White Chalk Pitch Markings
    lw = 0.08
    z_line = 0.012
    pitch_w, pitch_h = 11.4, 10.6
    for lname, lsz, lloc in [
        ("Pitch_LineN", (pitch_w, lw, 0.008), (fx_c, fy_c + pitch_h * 0.5, z_line)),
        ("Pitch_LineS", (pitch_w, lw, 0.008), (fx_c, fy_c - pitch_h * 0.5, z_line)),
        ("Pitch_LineW", (lw, pitch_h, 0.008), (fx_c - pitch_w * 0.5, fy_c, z_line)),
        ("Pitch_LineE", (lw, pitch_h, 0.008), (fx_c + pitch_w * 0.5, fy_c, z_line)),
        ("Pitch_Halfway", (pitch_w, lw, 0.008), (fx_c, fy_c, z_line)),
        # Penalty boxes
        ("Pitch_BoxN_Top", (5.2, lw, 0.008), (fx_c, fy_c + pitch_h * 0.5 - 2.1, z_line)),
        ("Pitch_BoxN_L", (lw, 2.1, 0.008), (fx_c - 2.6, fy_c + pitch_h * 0.5 - 1.05, z_line)),
        ("Pitch_BoxN_R", (lw, 2.1, 0.008), (fx_c + 2.6, fy_c + pitch_h * 0.5 - 1.05, z_line)),
        ("Pitch_BoxS_Top", (5.2, lw, 0.008), (fx_c, fy_c - pitch_h * 0.5 + 2.1, z_line)),
        ("Pitch_BoxS_L", (lw, 2.1, 0.008), (fx_c - 2.6, fy_c - pitch_h * 0.5 + 1.05, z_line)),
        ("Pitch_BoxS_R", (lw, 2.1, 0.008), (fx_c + 2.6, fy_c - pitch_h * 0.5 + 1.05, z_line)),
    ]:
        add_box(lname, lsz, lloc, mats["chalk"], col_field)

    # Center kickoff chalk circle
    bm_c = bmesh.new()
    segs = 40
    for i in range(segs):
        a = 2 * math.pi * i / segs
        bm_c.verts.new((1.65 * math.cos(a), 1.65 * math.sin(a), z_line))
        bm_c.verts.new((1.73 * math.cos(a), 1.73 * math.sin(a), z_line))
    bm_c.verts.ensure_lookup_table()
    for i in range(segs):
        j = (i + 1) % segs
        bm_c.faces.new((bm_c.verts[i * 2], bm_c.verts[j * 2], bm_c.verts[j * 2 + 1], bm_c.verts[i * 2 + 1]))
    c_mesh = bpy.data.meshes.new("Pitch_CenterCircle")
    bm_c.to_mesh(c_mesh)
    bm_c.free()
    c_obj = bpy.data.objects.new("Pitch_CenterCircle", c_mesh)
    c_obj.location = (fx_c, fy_c, 0.0)
    c_obj.data.materials.append(mats["chalk"])
    link_obj(c_obj, col_field)

    # Two Detailed Painted Myanmar School Goalposts + Twine Nets (North & South)
    for gname, gy_g, dir_y in (("NorthGoal", fy_c + pitch_h * 0.5, 1.0), ("SouthGoal", fy_c - pitch_h * 0.5, -1.0)):
        gw = 3.2
        gh = 1.75
        gd = 0.85
        # Left, right posts & crossbar
        add_cyl(f"{gname}_PostL", 0.065, gh, (fx_c - gw * 0.5, gy_g, gh * 0.5), mats["chalk"], col_field, segs=12)
        add_cyl(f"{gname}_PostR", 0.065, gh, (fx_c + gw * 0.5, gy_g, gh * 0.5), mats["chalk"], col_field, segs=12)
        add_cyl(f"{gname}_Crossbar", 0.065, gw + 0.14, (fx_c, gy_g, gh), mats["chalk"], col_field, rot=(0, math.radians(90), 0), segs=12)
        # Back ground bar & side braces
        add_cyl(f"{gname}_BackBar", 0.04, gw, (fx_c, gy_g + dir_y * gd, 0.04), mats["school_green"], col_field, rot=(0, math.radians(90), 0), segs=10)
        for sx in (-1.0, 1.0):
            add_cyl(f"{gname}_BackPost_{sx}", 0.04, gd, (fx_c + sx * gw * 0.5, gy_g + dir_y * gd * 0.5, 0.04), mats["school_green"], col_field, rot=(math.radians(90), 0, 0), segs=10)
            add_cyl(f"{gname}_TopBrace_{sx}", 0.04, gd, (fx_c + sx * gw * 0.5, gy_g + dir_y * gd * 0.5, gh), mats["school_green"], col_field, rot=(math.radians(90), 0, 0), segs=10)
            add_cyl(f"{gname}_BackDrop_{sx}", 0.04, gh, (fx_c + sx * gw * 0.5, gy_g + dir_y * gd, gh * 0.5), mats["school_green"], col_field, segs=10)

        # Real 3D woven net grid strands across back & sides
        for nx in range(-5, 6):
            add_cyl(f"{gname}_NetV_{nx}", 0.008, gh, (fx_c + nx * 0.30, gy_g + dir_y * gd, gh * 0.5), mats["rope"], col_field, segs=6)
        for nz in range(1, 5):
            add_cyl(f"{gname}_NetH_{nz}", 0.008, gw, (fx_c, gy_g + dir_y * gd, nz * 0.36), mats["rope"], col_field, rot=(0, math.radians(90), 0), segs=6)
        for side_s in (-1.0, 1.0):
            for nz in range(1, 5):
                add_cyl(f"{gname}_NetSideH_{side_s}_{nz}", 0.008, gd, (fx_c + side_s * gw * 0.5, gy_g + dir_y * gd * 0.5, nz * 0.36), mats["rope"], col_field, rot=(math.radians(90), 0, 0), segs=6)

    # 4 Bright Fluttering Corner Flags
    for ci, (cx_off, cy_off, fmat) in enumerate([
        (-pitch_w * 0.5, -pitch_h * 0.5, mats["house_red"]),
        (pitch_w * 0.5, -pitch_h * 0.5, mats["house_yellow"]),
        (-pitch_w * 0.5, pitch_h * 0.5, mats["house_yellow"]),
        (pitch_w * 0.5, pitch_h * 0.5, mats["house_red"]),
    ]):
        add_cyl(f"CornerPole_{ci}", 0.022, 1.05, (fx_c + cx_off, fy_c + cy_off, 0.52), mats["chalk"], col_field, segs=8)
        add_cone(f"CornerFlag_{ci}", 0.16, 0.01, 0.32, (fx_c + cx_off + 0.16, fy_c + cy_off, 0.94), fmat, col_field, rot=(0, math.radians(90), 0), segs=4, smooth=False)

    # Classic Black-and-White Patterned Football clearly visible on the lush green turf!
    bm_fb = bmesh.new()
    bmesh.ops.create_icosphere(bm_fb, subdivisions=1, radius=0.17)
    fb_mesh = bpy.data.meshes.new("Center_Football")
    bm_fb.to_mesh(fb_mesh)
    bm_fb.free()
    fb_obj = bpy.data.objects.new("Center_Football", fb_mesh)
    fb_obj.location = (fx_c + 1.4, fy_c - 0.3, 0.17)
    fb_obj.data.materials.append(mats["chalk"])
    fb_obj.data.materials.append(mats["tire"])
    for fi, poly in enumerate(fb_obj.data.polygons):
        poly.use_smooth = True
        poly.material_index = 1 if (fi % 3 == 0) else 0
    link_obj(fb_obj, col_field)

    # Sideline Wooden Spectator Bench + Forgotten Kicked-Off Flip-Flops + Water Jug!
    bx_s, by_s = fx_c + 6.4, fy_c - 0.6
    add_box("FieldBench_Seat", (0.48, 2.5, 0.07), (bx_s, by_s, 0.45), mats["wood_warm"], col_field, bevel=0.01)
    add_box("FieldBench_LegN", (0.42, 0.10, 0.44), (bx_s, by_s + 0.95, 0.22), mats["wood_dark"], col_field)
    add_box("FieldBench_LegS", (0.42, 0.10, 0.44), (bx_s, by_s - 0.95, 0.22), mats["wood_dark"], col_field)
    add_cyl("Sideline_WaterJug", 0.13, 0.32, (bx_s, by_s + 0.65, 0.64), mats["house_blue"], col_field, segs=14)
    add_box("Sideline_FlipFlop1", (0.12, 0.24, 0.024), (bx_s - 0.42, by_s - 0.40, 0.014), mats["slate_blue"], col_field, rot=(0, 0, 0.35), bevel=0.007)
    add_box("Sideline_FlipFlop2", (0.12, 0.24, 0.024), (bx_s - 0.56, by_s - 0.55, 0.014), mats["slate_blue"], col_field, rot=(0, 0, -0.25), bevel=0.007)

    # Combined 3D Grass Tuft Mesh around field edges, trees, and walls (renders fast & vibrant!)
    bm_g = bmesh.new()
    rng = random.Random(101)
    tuft_regions = []
    # Around football pitch perimeter & goalposts
    for k in range(85):
        edge = k % 4
        if edge == 0:
            tuft_regions.append((rng.uniform(-15.2, -1.6), rng.uniform(-7.3, -6.2)))
        elif edge == 1:
            tuft_regions.append((rng.uniform(-15.2, -1.6), rng.uniform(4.2, 5.3)))
        elif edge == 2:
            tuft_regions.append((rng.uniform(-15.4, -14.1), rng.uniform(-7.2, 5.2)))
        else:
            tuft_regions.append((rng.uniform(-2.6, -1.6), rng.uniform(-7.0, 4.8)))
    # Along walls, banyan roots, and school plinth edges
    for k in range(55):
        tuft_regions.append((rng.uniform(3.5, 11.0), rng.uniform(-8.5, 3.8)))
    for gx, gy in tuft_regions:
        for b in range(3):
            ox = gx + rng.uniform(-0.22, 0.22)
            oy = gy + rng.uniform(-0.22, 0.22)
            h = rng.uniform(0.16, 0.34)
            tilt_x = rng.uniform(-0.35, 0.35)
            tilt_y = rng.uniform(-0.35, 0.35)
            v0 = bm_g.verts.new((ox - 0.045, oy, 0.0))
            v1 = bm_g.verts.new((ox + 0.045, oy, 0.0))
            v2 = bm_g.verts.new((ox + tilt_x * 0.2, oy + 0.04 + tilt_y * 0.2, h))
            bm_g.faces.new((v0, v1, v2))
    g_mesh = bpy.data.meshes.new("LushGrassBlades")
    bm_g.to_mesh(g_mesh)
    bm_g.free()
    g_obj = bpy.data.objects.new("LushGrassBlades", g_mesh)
    g_obj.data.materials.append(mats["turf_light"])
    link_obj(g_obj, col_field)

    # Courtyard Stepping-Stone Path & Warm Assembly Plaza (Center/East X=-1.2..+3.5)
    add_cyl("Assembly_Plaza", 3.1, 0.015, (0.6, 2.0, 0.004), mats["dirt_light"], col_ground, segs=36, smooth=False)
    for idx, (px, py, rad) in enumerate([
        (-0.5, -8.2, 0.45), (-0.4, -7.0, 0.42), (-0.3, -5.8, 0.44), (-0.2, -4.6, 0.40),
        (-0.1, -3.4, 0.42), (0.0, -2.2, 0.40), (0.1, -1.0, 0.44), (0.2, 0.2, 0.42),
        (0.3, 1.4, 0.44), (0.4, 2.6, 0.42),
    ]):
        add_cyl(f"SteppingStone_{idx}", rad, 0.026, (px, py, 0.012), mats["stone"], col_ground, segs=8, smooth=False)


def build_detailed_school_campus(col, mats):
    """Bigger, richly detailed Heritage L-shaped Myanmar School Campus."""
    # === 1. MAIN NORTH WING (21.6m wide at Y = +8.6) ===
    bx, by = 1.6, 8.6
    add_box("MainSchool_Plinth", (22.4, 6.4, 0.42), (bx, by, 0.21), mats["brick_red"], col, bevel=0.025)
    add_box("MainSchool_Deck", (22.2, 6.2, 0.10), (bx, by, 0.44), mats["concrete"], col, bevel=0.015)

    for i in range(4):
        add_box(
            f"MainSchool_Step_{i}",
            (4.0 - i * 0.15, 0.36, 0.11),
            (bx - 1.2, by - 3.2 - (3 - i) * 0.32, 0.055 + i * 0.105),
            mats["brick_red"] if i % 2 == 0 else mats["concrete"],
            col,
            bevel=0.01,
        )

    # Walls: warm sun-baked cream + deep Myanmar sage-green lower wall + teak belt rail
    add_box("MainSchool_WallsUpper", (21.2, 4.2, 2.65), (bx, by + 0.75, 2.90), mats["cream_wall"], col)
    add_box("MainSchool_WallsGreen", (21.28, 4.28, 1.22), (bx, by + 0.75, 1.06), mats["school_green"], col)
    add_box("MainSchool_BeltMoulding", (21.34, 4.34, 0.10), (bx, by + 0.75, 1.68), mats["wood_dark"], col)

    # Grand Center Two-Tier Entrance Portico & Clock Tower Gable (centered above steps at bx - 1.2)
    px_c = bx - 1.2
    add_box("Portico_UpperWall", (5.6, 4.6, 1.55), (px_c, by + 0.55, 4.50), mats["cream_wall"], col)
    add_box("Portico_RoofL", (3.5, 5.2, 0.13), (px_c - 1.55, by + 0.35, 5.65), mats["roof_red"], col, rot=(0, math.radians(-24), 0), bevel=0.015)
    add_box("Portico_RoofR", (3.5, 5.2, 0.13), (px_c + 1.55, by + 0.35, 5.65), mats["roof_red"], col, rot=(0, math.radians(24), 0), bevel=0.015)
    add_box("Portico_Ridge", (0.38, 5.3, 0.20), (px_c, by + 0.35, 6.32), mats["gold"], col, bevel=0.02)
    add_box("Portico_GablePanel", (5.4, 0.16, 1.05), (px_c, by - 2.15, 5.10), mats["school_green"], col, bevel=0.02)
    add_cone("Portico_Spire", 0.18, 0.02, 0.85, (px_c, by - 2.20, 6.75), mats["gold"], col, segs=8)
    # Vintage Circular School Clock in Portico Gable!
    add_cyl("Portico_ClockRim", 0.42, 0.10, (px_c, by - 2.25, 5.15), mats["gold"], col, rot=(math.radians(90), 0, 0), segs=24)
    add_cyl("Portico_ClockFace", 0.35, 0.12, (px_c, by - 2.26, 5.15), mats["chalk"], col, rot=(math.radians(90), 0, 0), segs=24)
    add_box("Portico_ClockHandH", (0.04, 0.04, 0.20), (px_c, by - 2.33, 5.22), mats["tire"], col)
    add_box("Portico_ClockHandM", (0.22, 0.04, 0.03), (px_c + 0.09, by - 2.33, 5.15), mats["tire"], col)

    # Veranda Pillars, Brick Bases, Carved Caps & Scalloped Wooden Valence Trim!
    pillar_xs = [bx - 10.4, bx - 7.8, bx - 5.2, bx - 3.4, bx + 1.0, bx + 3.6, bx + 6.4, bx + 9.4]
    for idx, px in enumerate(pillar_xs):
        add_box(f"Veranda_Base_{idx}", (0.38, 0.38, 0.45), (px, by - 2.75, 0.68), mats["brick_red"], col, bevel=0.02)
        add_box(f"Veranda_Post_{idx}", (0.24, 0.24, 3.45), (px, by - 2.75, 2.45), mats["school_green"], col, bevel=0.015)
        add_box(f"Veranda_Cap_{idx}", (0.34, 0.34, 0.12), (px, by - 2.75, 4.12), mats["wood_warm"], col, bevel=0.01)

    add_box("Veranda_Rail_W", (7.4, 0.12, 0.68), (bx - 6.8, by - 2.75, 0.84), mats["wood_dark"], col)
    add_box("Veranda_Rail_E", (8.2, 0.12, 0.68), (bx + 5.2, by - 2.75, 0.84), mats["wood_dark"], col)

    # Exposed Carved Roof Rafter Tails neatly tucked UNDERNEATH the front eaves
    for ri in range(-22, 23):
        rx = bx + ri * 0.48
        add_box(f"EaveRafter_{ri}", (0.08, 0.55, 0.10), (rx, by - 3.00, 3.88), mats["wood_dark"], col, rot=(math.radians(17), 0, 0))

    # Double Teak Doors + 6 Detailed Flower-Box Windows
    add_box("MainDoor_Frame", (2.05, 0.18, 2.65), (px_c, by - 1.38, 1.78), mats["wood_dark"], col, bevel=0.015)
    add_box("MainDoor_LeafL", (0.90, 0.08, 2.50), (px_c - 0.48, by - 1.34, 1.72), mats["school_green"], col)
    add_box("MainDoor_LeafR", (0.90, 0.08, 2.50), (px_c + 0.48, by - 1.34, 1.72), mats["school_green"], col)
    for sgn in (-1, 1):
        add_sphere(f"MainDoor_Handle_{sgn}", 0.045, (px_c + sgn * 0.14, by - 1.42, 1.54), mats["gold"], col)

    for idx, wx in enumerate((bx - 9.0, bx - 6.5, bx - 4.2, bx + 2.2, bx + 4.9, bx + 7.6)):
        add_window_unit(f"MainWin_{idx}", (wx, by - 1.38, 2.35), 0.0, mats, col, has_flowerbox=True)

    # Sloped Main Corrugated Terracotta Roof
    add_box("MainRoof_Front", (23.0, 4.7, 0.13), (bx, by - 1.05, 4.48), mats["roof_red"], col, rot=(math.radians(17), 0, 0), bevel=0.015)
    add_box("MainRoof_Back", (23.0, 4.7, 0.13), (bx, by + 2.85, 4.48), mats["roof_red"], col, rot=(math.radians(-17), 0, 0), bevel=0.015)
    add_box("MainRoof_Ridge", (23.1, 0.38, 0.18), (bx, by + 0.90, 5.18), mats["roof_red_dark"], col, bevel=0.02)
    for k in range(-30, 31):
        rx = bx + k * 0.37
        add_box(f"MainRoof_Rib_{k}", (0.075, 4.65, 0.06), (rx, by - 1.05, 4.54), mats["roof_red_dark"], col, rot=(math.radians(17), 0, 0))

    # Rainwater Gutter & Downspout into Terracotta Rain Barrel
    add_box("MainRoof_Gutter", (22.6, 0.14, 0.10), (bx, by - 3.25, 3.80), mats["iron"], col)
    add_cyl("Rain_Downspout", 0.05, 3.30, (bx + 10.6, by - 3.10, 2.15), mats["iron"], col, segs=10)
    add_cyl("Rain_Barrel", 0.34, 0.72, (bx + 10.6, by - 3.00, 0.78), mats["terracotta"], col, segs=16)

    # Signboard & Festive 5-House Pennants + Bunting
    add_box("School_SignboardFrame", (5.0, 0.12, 0.84), (px_c, by - 2.86, 3.82), mats["school_green"], col, bevel=0.015)
    add_box("School_SignboardFace", (4.7, 0.14, 0.64), (px_c, by - 2.87, 3.82), mats["cream_wall"], col)
    house_mats = [mats["house_orange"], mats["house_yellow"], mats["house_green"], mats["house_red"], mats["house_blue"]]
    for hi, hm in enumerate(house_mats):
        add_cone(f"HousePennant_{hi}", 0.20, 0.01, 0.42, (px_c - 2.0 + hi * 1.0, by - 2.85, 3.22), hm, col, rot=(math.radians(180), 0, 0), segs=4, smooth=False)

    # Veranda Desks, Noticeboard with colorful papers & Hanging Iron Bell (Than Chaung)
    for di, dx in enumerate((bx - 7.8, bx - 5.2, bx + 3.6, bx + 6.2)):
        add_box(f"VerandaDesk_Top_{di}", (1.55, 0.48, 0.06), (dx, by - 2.05, 1.04), mats["wood_warm"], col, bevel=0.01)
        add_box(f"VerandaDesk_LegL_{di}", (0.08, 0.42, 0.58), (dx - 0.64, by - 2.05, 0.74), mats["wood_dark"], col)
        add_box(f"VerandaDesk_LegR_{di}", (0.08, 0.42, 0.58), (dx + 0.64, by - 2.05, 0.74), mats["wood_dark"], col)

    add_box("Veranda_Noticeboard", (1.6, 0.08, 1.05), (bx + 3.6, by - 1.34, 2.38), mats["wood_warm"], col)
    for ni, (nx_off, nz_off, nm) in enumerate([(-0.4, 0.15, mats["chalk"]), (0.05, 0.10, mats["house_yellow"]), (0.42, -0.10, mats["house_blue"]), (-0.2, -0.22, mats["bougainvillea"])]):
        add_box(f"NoticePaper_{ni}", (0.30, 0.02, 0.36), (bx + 3.6 + nx_off, by - 1.39, 2.38 + nz_off), nm, col)

    bell_x, bell_y = bx + 9.4, by - 2.75
    add_box("Bell_Beam", (0.85, 0.10, 0.10), (bell_x + 0.38, bell_y, 3.05), mats["wood_dark"], col)
    add_cyl("Bell_Rope", 0.012, 0.55, (bell_x + 0.68, bell_y, 2.75), mats["rope"], col)
    add_box("Bell_IronRail", (0.11, 0.08, 0.68), (bell_x + 0.68, bell_y, 2.18), mats["iron"], col, bevel=0.01)
    add_cyl("Bell_StrikerCord", 0.008, 0.84, (bell_x + 0.28, bell_y, 2.62), mats["rope"], col, segs=8)
    add_cyl("Bell_Striker", 0.026, 0.32, (bell_x + 0.28, bell_y, 2.14), mats["wood_warm"], col, rot=(0, math.radians(78), 0))

    # === 2. EAST CLASSROOM / LIBRARY WING (L-Shape Extension at X=+13.2, Y=+1.5 facing -X) ===
    ex, ey = 13.4, 1.5
    add_box("EastWing_Plinth", (4.8, 10.6, 0.42), (ex, ey, 0.21), mats["brick_red"], col, bevel=0.02)
    add_box("EastWing_Deck", (4.6, 10.4, 0.10), (ex, ey, 0.44), mats["concrete"], col)
    add_box("EastWing_WallsUpper", (3.2, 10.0, 2.45), (ex + 0.70, ey, 2.80), mats["cream_wall"], col)
    add_box("EastWing_WallsGreen", (3.26, 10.08, 1.18), (ex + 0.70, ey, 1.04), mats["school_green"], col)
    add_box("EastWing_RoofW", (3.4, 10.8, 0.12), (ex - 0.35, ey, 4.30), mats["roof_red"], col, rot=(0, math.radians(-18), 0), bevel=0.015)
    add_box("EastWing_RoofE", (3.4, 10.8, 0.12), (ex + 1.95, ey, 4.30), mats["roof_red"], col, rot=(0, math.radians(18), 0), bevel=0.015)
    add_box("EastWing_Ridge", (0.36, 10.9, 0.16), (ex + 0.80, ey, 4.82), mats["roof_red_dark"], col)
    for idx, wy in enumerate((-2.2, 0.8, 3.8)):
        add_window_unit(f"EastWin_{idx}", (ex - 0.96, ey + wy, 2.30), math.radians(-90), mats, col, has_flowerbox=True)

    # Clay Drinking Water Stand (Yay-Oh-Sin) beside East Wing (X=10.2, Y=2.8)
    yx, yy = 10.2, 2.8
    add_box("WaterStand_PostL", (0.10, 0.10, 1.95), (yx, yy - 0.65, 0.98), mats["wood_dark"], col)
    add_box("WaterStand_PostR", (0.10, 0.10, 1.95), (yx, yy + 0.65, 0.98), mats["wood_dark"], col)
    add_box("WaterStand_Shelf", (0.60, 1.48, 0.08), (yx, yy, 0.82), mats["wood_warm"], col, bevel=0.01)
    add_box("WaterStand_Roof", (0.98, 1.80, 0.09), (yx, yy, 2.02), mats["roof_red"], col, rot=(0, math.radians(-12), 0), bevel=0.01)
    for pi, py in enumerate((-0.34, 0.34)):
        add_sphere(f"ClayWaterPot_{pi}", 0.25, (yx, yy + py, 1.07), mats["terracotta"], col, scale=(1.0, 1.0, 1.08), subdiv=2)
        add_cyl(f"ClayWaterPot_Lid_{pi}", 0.14, 0.04, (yx, yy + py, 1.32), mats["terracotta"], col, segs=14)
        add_cyl(f"WaterDipper_{pi}", 0.06, 0.085, (yx - 0.16, yy + py, 1.38), mats["iron"], col, segs=12)


def build_flagpole_and_ghibli_trees(col_school, col_trees, mats):
    # Stepped Flagpole Plaza offset cleanly to (-1.6, 2.5) so School Portico & Hero stay unobstructed!
    fx, fy = -1.6, 2.5
    add_cyl("FlagPlinth_1", 1.25, 0.20, (fx, fy, 0.10), mats["brick_red"], col_school, segs=8, smooth=False)
    add_cyl("FlagPlinth_2", 0.92, 0.22, (fx, fy, 0.30), mats["cream_wall"], col_school, segs=8, smooth=False)
    add_cyl("FlagPlinth_3", 0.58, 0.18, (fx, fy, 0.48), mats["school_green"], col_school, segs=8, smooth=False)
    add_cyl("Flagpole_Mast", 0.058, 5.2, (fx, fy, 3.12), mats["cream_wall"], col_school, segs=16)
    add_sphere("Flagpole_Finial", 0.11, (fx, fy, 5.76), mats["gold"], col_school)

    bm = bmesh.new()
    bmesh.ops.create_grid(bm, x_segments=12, y_segments=6, size=0.68)
    for v in bm.verts:
        v.co.x += 0.68
        v.co.y = 0.08 * math.sin(v.co.x * 5.0)
        v.co.z *= 0.64
    mesh = bpy.data.meshes.new("SchoolFlag")
    bm.to_mesh(mesh)
    bm.free()
    flag = bpy.data.objects.new("SchoolFlag", mesh)
    flag.location = (fx, fy, 5.18)
    flag.data.materials.append(mats["house_yellow"])
    set_smooth(flag, True)
    link_obj(flag, col_school)

    # === 1. ANCIENT GHIBLI BANYAN TREE (X=+9.0, Y=-0.4) with Tire Swing! ===
    tx, ty = 9.0, -0.4
    add_cone("Banyan_Trunk", 1.25, 0.68, 3.2, (tx, ty, 1.6), mats["bark"], col_trees, segs=14)
    for ri in range(6):
        ang = ri * (2 * math.pi / 6) + 0.2
        add_cone(
            f"Banyan_Root_{ri}", 0.30, 0.08, 1.6,
            (tx + math.cos(ang) * 1.05, ty + math.sin(ang) * 1.05, 0.24),
            mats["bark"], col_trees,
            rot=(math.sin(ang) * 1.15, -math.cos(ang) * 1.15, 0),
            segs=8,
        )
    limbs = [
        ((-1.2, -0.5, 3.2), (0.35, -0.60, 0.4), 0.38, 2.8),
        ((1.1, 0.5, 3.3), (-0.30, 0.62, -0.2), 0.36, 2.5),
        ((-0.5, 1.1, 3.3), (-0.62, -0.25, 0.2), 0.32, 2.3),
        ((0.6, -1.1, 3.2), (0.68, 0.30, -0.3), 0.32, 2.3),
    ]
    for i, (off, rot, r, ln) in enumerate(limbs):
        add_cone(f"Banyan_Limb_{i}", r, r * 0.55, ln, (tx + off[0], ty + off[1], off[2]), mats["bark"], col_trees, rot=rot, segs=10)
    for i, (rx, ry, h) in enumerate([(-1.7, -0.9, 3.2), (1.4, 0.8, 3.1), (-1.0, 1.3, 3.0), (1.0, -1.4, 2.9)]):
        add_cyl(f"Banyan_AerialRoot_{i}", 0.045, h, (tx + rx, ty + ry, h * 0.5), mats["bark"], col_trees, segs=8)

    # Multi-puff Cloud Canopy using layered deep-emerald base + sunlit-chartreuse upper Ghibli puffs!
    rng = random.Random(77)
    banyan_low = []
    banyan_top = []
    for k in range(36):
        ang = rng.uniform(0, 2 * math.pi)
        dist = rng.uniform(0.0, 2.85)
        cz = rng.uniform(3.9, 6.4) - dist * 0.28
        rad = rng.uniform(0.70, 1.30)
        item = (math.cos(ang) * dist, math.sin(ang) * dist, cz, rad, (1.15, 1.15, 0.85))
        if cz > 5.0 or (math.cos(ang) < 0.0 and cz > 4.4):
            banyan_top.append(item)
        else:
            banyan_low.append(item)
    add_ghibli_cloud_canopy("Banyan_CanopyShade", banyan_low, mats["foliage"], col_trees, origin=(tx, ty, 0.0))
    add_ghibli_cloud_canopy("Banyan_CanopySun", banyan_top, mats["foliage_ghibli"], col_trees, origin=(tx, ty, 0.0))

    # Hanging Tire Swing from Banyan West Limb (X=7.2, Y=-1.2)!
    swx, swy = tx - 2.0, ty - 0.8
    add_cyl("Swing_Rope", 0.022, 2.3, (swx, swy, 2.15), mats["rope"], col_trees, segs=8)
    add_cyl("Swing_Tire", 0.34, 0.18, (swx, swy, 0.90), mats["tire"], col_trees, rot=(0, math.radians(90), 0), segs=18)
    add_cyl("Swing_TireHole", 0.16, 0.20, (swx, swy, 0.90), mats["bark"], col_trees, rot=(0, math.radians(90), 0), segs=12)

    # === 2. GOLDEN FLOWERING PADAUK TREE WITH CAUGHT KITE (North-West of Football Field: X=-15.8, Y=5.8) ===
    px, py = -15.8, 5.8
    add_cone("Padauk_Trunk", 0.62, 0.34, 3.4, (px, py, 1.7), mats["bark"], col_trees, segs=12)
    padauk_puffs = []
    for k in range(24):
        ang = rng.uniform(0, 2 * math.pi)
        dist = rng.uniform(0.0, 2.0)
        padauk_puffs.append((math.cos(ang) * dist, math.sin(ang) * dist, rng.uniform(3.6, 5.4), rng.uniform(0.65, 1.15), (1.1, 1.1, 0.85)))
    add_ghibli_cloud_canopy("Padauk_GhibliCanopy", padauk_puffs, mats["foliage_ghibli"], col_trees, origin=(px, py, 0.0))
    # Golden Padauk flower clusters bursting out across canopy!
    for fi, (fx_o, fy_o, fz_o) in enumerate([(-0.8, -1.0, 4.3), (0.9, -0.7, 4.7), (0.2, 0.8, 5.1), (-1.1, 0.4, 4.4), (1.2, 0.2, 4.1)]):
        add_sphere(f"Padauk_Blossom_{fi}", 0.58, (px + fx_o, py + fy_o, fz_o), mats["flower_gold"], col_trees, scale=(1.2, 1.1, 0.8), subdiv=2)
    # Caught Colorful Diamond Kite + Ribbon Tail high on Padauk edge!
    add_box("CaughtKite_Body", (0.55, 0.55, 0.04), (px + 1.5, py - 1.4, 4.3), mats["bougainvillea"], col_trees, rot=(0.4, 0.3, math.radians(45)))
    add_box("CaughtKite_Tail", (0.08, 0.85, 0.03), (px + 1.7, py - 1.6, 3.7), mats["house_yellow"], col_trees, rot=(0.5, 0.2, 0.4))

    # === 3. TALL TROPICAL COCONUT PALMS BEHIND THE SCHOOL SKYLINE! ===
    for pi, (cx, cy, h, lean_x) in enumerate([
        (-13.8, 12.2, 8.2, 0.14), (-6.4, 13.0, 9.0, -0.10), (11.5, 12.6, 8.6, 0.12), (16.5, -5.0, 7.6, -0.15)
    ]):
        add_cone(f"Palm_Trunk_{pi}", 0.28, 0.15, h, (cx, cy, h * 0.5), mats["bark"], col_trees, rot=(0, lean_x, 0), segs=10)
        top_x = cx + math.sin(lean_x) * h * 0.48
        top_z = h * 0.98
        for fi in range(7):
            ang = fi * (2 * math.pi / 7)
            add_cone(
                f"Palm_Frond_{pi}_{fi}", 0.52, 0.06, 2.8,
                (top_x + math.cos(ang) * 1.1, cy + math.sin(ang) * 1.1, top_z - 0.15),
                mats["foliage_ghibli"], col_trees,
                rot=(math.sin(ang) * 1.25, -math.cos(ang) * 1.25, ang),
                segs=6,
            )


def build_games_seesaw_shed_and_stall(col_games, col_shed, col_gate, col_stall, mats):
    # 1) Wooden Seesaw & Tire Row beside South-West Football Edge (X=-15.4, Y=-4.0)
    sw_x, sw_y = -15.4, -4.0
    add_cone("Seesaw_Pivot", 0.22, 0.12, 0.58, (sw_x, sw_y, 0.29), mats["brick_red"], col_games, segs=8, smooth=False)
    add_box("Seesaw_Plank", (0.36, 3.2, 0.08), (sw_x, sw_y, 0.62), mats["house_yellow"], col_games, rot=(math.radians(14), 0, 0), bevel=0.01)
    for hi, hy_off in enumerate((-1.2, 1.2)):
        add_cyl(f"Seesaw_Handle_{hi}", 0.025, 0.28, (sw_x, sw_y + hy_off, 0.72 + (-0.30 if hi == 0 else 0.30)), mats["house_blue"], col_games, segs=8)

    # 2) Gaw Li (Marbles) Chalk Ring, Holes & Glossy Marbles (X=5.2, Y=-0.4)
    gx, gy = 5.2, -0.4
    bm = bmesh.new()
    segs = 36
    r_major, r_minor = 0.88, 0.024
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
        add_sphere(f"GawLi_Marble_{mi}", 0.042, (gx + mx, gy + my, 0.042), m_mats[mi % 4], col_games, subdiv=2)
    add_box("GawLi_TinBox", (0.24, 0.18, 0.08), (gx - 0.98, gy + 0.32, 0.04), mats["house_blue"], col_games, rot=(0, 0, 0.4), bevel=0.01)

    # 3) Gyin (Wooden Spinning Tops) + Coiled Rope (X=6.4, Y=-2.5)
    top_x, top_y = 6.4, -2.5
    for ti, (dx, dy, tilt) in enumerate([(0.0, 0.0, 14), (-0.28, 0.15, -20)]):
        add_cone(f"Gyin_Body_{ti}", 0.11, 0.014, 0.15, (top_x + dx, top_y + dy, 0.115), mats["wood_warm"], col_games, rot=(math.radians(tilt), 0, 0), segs=18)
        add_sphere(f"Gyin_Cap_{ti}", 0.11, (top_x + dx, top_y + dy - 0.015, 0.175), mats["house_red"] if ti == 0 else mats["house_blue"], col_games, scale=(1.0, 1.0, 0.42), subdiv=2)
        add_cone(f"Gyin_Tip_{ti}", 0.018, 0.002, 0.045, (top_x + dx, top_y + dy + 0.02, 0.032), mats["iron"], col_games, rot=(math.radians(tilt), 0, 0), segs=12)
    add_cyl("Gyin_RopeCoil", 0.14, 0.018, (top_x + 0.25, top_y + 0.10, 0.010), mats["rope"], col_games, segs=18)

    # 4) Red-Clay Shun Khwet Pauk (Myay-Ni Mud Cup Pop) Arena (X=3.2, Y=-2.8)
    mx, my = 3.2, -2.8
    add_cyl("ShunPauk_RedClayPad", 1.05, 0.024, (mx, my, 0.012), mats["red_clay"], col_games, segs=32)
    add_cone("ShunPauk_CupIntact", 0.18, 0.11, 0.15, (mx - 0.28, my + 0.16, 0.085), mats["red_clay_wet"], col_games, segs=20)
    add_cone("ShunPauk_CupPopped", 0.19, 0.13, 0.12, (mx + 0.26, my - 0.06, 0.075), mats["red_clay_wet"], col_games, segs=20)
    add_sphere("ShunPauk_ClayLump", 0.13, (mx + 0.02, my + 0.42, 0.10), mats["red_clay"], col_games, scale=(1.2, 0.95, 0.8), subdiv=2)
    for si in range(10):
        ang = si * (2 * math.pi / 10)
        add_sphere(f"ShunPauk_Stone_{si}", 0.09, (mx + math.cos(ang) * 1.05, my + math.sin(ang) * 1.05, 0.045), mats["stone"], col_games, scale=(1.2, 0.9, 0.65), subdiv=1)

    # 5) East Covered Bicycle Shed (X=11.4, Y=-4.8) + Two Colorful Bicycles
    shx, shy = 11.4, -4.8
    for py in (-1.8, 1.8):
        add_cyl(f"BikeShed_PostF_{py}", 0.07, 2.1, (shx - 1.1, shy + py, 1.05), mats["wood_dark"], col_shed, segs=10)
        add_cyl(f"BikeShed_PostB_{py}", 0.07, 1.9, (shx + 1.1, shy + py, 0.95), mats["wood_dark"], col_shed, segs=10)
    add_box("BikeShed_Roof", (2.8, 4.3, 0.10), (shx, shy, 2.08), mats["school_green"], col_shed, rot=(0, math.radians(8), 0), bevel=0.015)

    for bi, (bx, by, bmat) in enumerate([(shx - 0.1, shy - 0.8, mats["slate_blue"]), (shx - 0.1, shy + 0.7, mats["house_red"])]):
        for wi, wy_off in enumerate((-0.48, 0.48)):
            add_cyl(f"ShedBike_{bi}_Wheel_{wi}", 0.30, 0.048, (bx, by + wy_off, 0.30), mats["tire"], col_shed, rot=(0, math.radians(90), 0), segs=20)
            add_cyl(f"ShedBike_{bi}_Rim_{wi}", 0.22, 0.055, (bx, by + wy_off, 0.30), mats["iron"], col_shed, rot=(0, math.radians(90), 0), segs=14)
        add_cyl(f"ShedBike_{bi}_Frame", 0.024, 0.62, (bx, by, 0.58), bmat, col_shed, rot=(math.radians(82), 0, 0), segs=10)
        add_cyl(f"ShedBike_{bi}_Fork", 0.022, 0.58, (bx, by + 0.36, 0.56), bmat, col_shed, rot=(math.radians(18), 0, 0), segs=10)
        add_cyl(f"ShedBike_{bi}_Bar", 0.018, 0.46, (bx, by + 0.28, 0.86), mats["iron"], col_shed, rot=(0, math.radians(90), 0), segs=10)

    # 6) Perimeter Gate, Brick Walls & Bougainvillea Flower Bushes (Y=-10.8, clear of camera!)
    gy = -10.8
    for side, px in (("L", -2.8), ("R", 2.6)):
        add_box(f"Gate_Pillar_{side}", (0.70, 0.70, 2.65), (px, gy, 1.32), mats["brick_red"], col_gate, bevel=0.02)
        add_box(f"Gate_Cap_{side}", (0.86, 0.86, 0.22), (px, gy, 2.72), mats["cream_wall"], col_gate, bevel=0.02)
        add_sphere(f"Gate_Finial_{side}", 0.14, (px, gy, 2.92), mats["gold"], col_gate)

    add_box("Wall_West", (13.6, 0.34, 1.25), (-9.8, gy, 0.62), mats["cream_wall"], col_gate)
    add_box("Wall_WestBase", (13.66, 0.38, 0.42), (-9.8, gy, 0.21), mats["brick_red"], col_gate)
    add_box("Wall_East", (11.2, 0.34, 1.25), (8.4, gy, 0.62), mats["cream_wall"], col_gate)
    add_box("Wall_EastBase", (11.26, 0.38, 0.42), (8.4, gy, 0.21), mats["brick_red"], col_gate)
    add_box("Gate_Wing_L", (1.95, 0.09, 1.65), (-3.5, gy + 0.95, 0.85), mats["school_green"], col_gate, rot=(0, 0, math.radians(78)))
    add_box("Gate_Wing_R", (1.95, 0.09, 1.65), (3.3, gy + 0.95, 0.85), mats["school_green"], col_gate, rot=(0, 0, math.radians(-78)))

    for bi, (bx, by) in enumerate([(-6.5, gy + 0.2), (-11.5, gy + 0.2), (5.5, gy + 0.2), (10.2, gy + 0.2)]):
        add_sphere(f"Boug_Leaf_{bi}", 0.58, (bx, by, 1.24), mats["foliage_ghibli"], col_gate, scale=(1.35, 0.8, 0.78), subdiv=2)
        for fi, (ox, oz) in enumerate([(-0.28, 0.22), (0.20, 0.30), (0.0, 0.10)]):
            add_sphere(f"Boug_Flower_{bi}_{fi}", 0.26, (bx + ox, by - 0.08, 1.30 + oz), mats["bougainvillea"], col_gate, subdiv=1)

    # 7) Vibrant Mone Zay Tan Street Snack Stall (X=4.6, Y=-6.0)
    sx, sy = 4.6, -6.0
    add_box("Stall_TableTop", (2.6, 1.05, 0.08), (sx, sy, 0.78), mats["wood_warm"], col_stall, bevel=0.01)
    add_box("Stall_LowerApron", (2.45, 0.92, 0.52), (sx, sy, 0.48), mats["house_blue"], col_stall, bevel=0.01)
    for px in (-1.22, 1.22):
        for py in (-0.45, 0.45):
            add_cyl(f"Stall_Post_{px}_{py}", 0.036, 2.35, (sx + px, sy + py, 1.18), mats["wood_dark"], col_stall, segs=10)
    add_box("Stall_CanopyMain", (2.95, 1.70, 0.08), (sx, sy, 2.38), mats["roof_red"], col_stall, rot=(math.radians(-10), 0, 0), bevel=0.015)
    for si in (-0.9, -0.3, 0.3, 0.9):
        add_box(f"Stall_CanopyStripe_{si}", (0.30, 1.72, 0.09), (sx + si, sy, 2.39), mats["cream_wall"], col_stall, rot=(math.radians(-10), 0, 0))

    b_mats = [mats["house_yellow"], mats["bougainvillea"], mats["house_blue"], mats["house_green"], mats["roof_red"]]
    for pi in range(7):
        add_cone(f"Stall_Pennant_{pi}", 0.11, 0.005, 0.20, (sx - 1.05 + pi * 0.35, sy - 0.52, 2.15), b_mats[pi % 5], col_stall, rot=(math.radians(180), 0, 0), segs=4, smooth=False)

    add_sphere("Stall_GlowBulb", 0.08, (sx, sy - 0.15, 2.15), mats["bulb_glow"], col_stall, subdiv=1)
    bulb_l = bpy.data.lights.new("Stall_WarmLight", type='POINT')
    bulb_l.energy = 110.0
    bulb_l.color = (1.0, 0.72, 0.30)
    bulb_l.shadow_soft_size = 0.25
    bulb_o = bpy.data.objects.new("Stall_WarmLight", bulb_l)
    bulb_o.location = (sx, sy - 0.15, 2.02)
    link_obj(bulb_o, col_stall)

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

    # Sleepy Schoolyard Puppy curled near Veranda Steps (X=3.2, Y=4.4)
    px, py = 3.2, 4.4
    add_sphere("Puppy_Body", 0.19, (px, py, 0.13), mats["puppy_gold"], col_stall, scale=(1.28, 0.96, 0.72), subdiv=2)
    add_sphere("Puppy_Head", 0.125, (px - 0.18, py - 0.05, 0.18), mats["puppy_gold"], col_stall, subdiv=2)
    for es, ey_off in (("L", 0.085), ("R", -0.085)):
        add_sphere(f"Puppy_Ear_{es}", 0.048, (px - 0.19, py - 0.05 + ey_off, 0.22), mats["wood_dark"], col_stall, scale=(0.8, 0.5, 1.45), subdiv=1)
        add_sphere(f"Puppy_Paw_{es}", 0.042, (px - 0.24, py - 0.04 + ey_off * 0.7, 0.04), mats["puppy_gold"], col_stall, scale=(1.5, 0.85, 0.65), subdiv=1)
    add_sphere("Puppy_Tail", 0.04, (px + 0.22, py + 0.06, 0.12), mats["puppy_gold"], col_stall, scale=(1.6, 0.7, 0.7), rot=(0, 0.4, 0.6), subdiv=1)
    add_sphere("Puppy_Nose", 0.026, (px - 0.28, py - 0.05, 0.18), mats["tire"], col_stall, subdiv=1)
    add_box("Puppy_Collar", (0.04, 0.18, 0.17), (px - 0.11, py - 0.03, 0.16), mats["house_red"], col_stall, bevel=0.01)


def build_floating_petals_and_npcs(col_atmos, mats):
    """Adds warm golden Padauk petals floating in open sunlit air + colorful butterflies
    + two friendly static schoolmates watching the football field & marble ring!"""
    rng = random.Random(2026)
    for i in range(24):
        mx = rng.uniform(-11.5, 7.5)
        my = rng.uniform(-5.5, 2.2)
        mz = rng.uniform(1.1, 3.2)
        add_box(f"GoldenPetal_{i}", (0.045, 0.028, 0.008), (mx, my, mz), mats["flower_gold"], col_atmos, rot=(rng.uniform(0, 3), rng.uniform(0, 3), rng.uniform(0, 3)))

    # Two colorful butterflies fluttering over the Bougainvillea & football grass
    for bi, (bx, by, bz) in enumerate([(-6.0, -7.2, 1.4), (5.8, -5.2, 1.8), (-11.2, 2.2, 1.3)]):
        add_box(f"Butterfly_L_{bi}", (0.09, 0.06, 0.008), (bx - 0.045, by, bz), mats["house_yellow"], col_atmos, rot=(0.2, 0.45, 0))
        add_box(f"Butterfly_R_{bi}", (0.09, 0.06, 0.008), (bx + 0.045, by, bz), mats["house_yellow"], col_atmos, rot=(0.2, -0.45, 0))

    # Static Schoolmate Friends (so the schoolyard feels alive & playful!)
    def add_static_friend(name, pos, yaw_deg, shirt_mat, longyi_mat, cap_mat=None):
        x, y, z = pos
        rm = Matrix.Rotation(math.radians(yaw_deg), 3, 'Z')
        def p(dx, dy, dz):
            v = rm @ Vector((dx, dy, dz))
            return (x + v.x, y + v.y, z + v.z)
        # Feet + legs + checkered/colored longyi + white shirt + head + hair
        for sgn in (-1, 1):
            add_cyl(f"{name}_Leg_{sgn}", 0.036, 0.34, p(sgn * 0.08, 0, 0.17), mats["skin_npc"], col_atmos, segs=10)
            add_box(f"{name}_Shoe_{sgn}", (0.08, 0.17, 0.025), p(sgn * 0.08, -0.04, 0.014), mats["slate_blue"], col_atmos, rot=(0, 0, math.radians(yaw_deg)), bevel=0.006)
        add_cone(f"{name}_Longyi", 0.17, 0.14, 0.38, p(0, 0, 0.42), longyi_mat, col_atmos, segs=18)
        add_cyl(f"{name}_Shirt", 0.135, 0.30, p(0, 0, 0.72), shirt_mat, col_atmos, segs=16)
        for sgn in (-1, 1):
            add_cyl(f"{name}_Arm_{sgn}", 0.034, 0.30, p(sgn * 0.17, -0.04, 0.68), mats["skin_npc"], col_atmos, rot=(math.radians(20), math.radians(sgn * 14), math.radians(yaw_deg)), segs=10)
        add_sphere(f"{name}_Head", 0.155, p(0, 0, 1.04), mats["skin_npc"], col_atmos, subdiv=2)
        add_sphere(f"{name}_Hair", 0.162, p(0, 0.01, 1.08), mats["tire"], col_atmos, scale=(1.04, 1.02, 0.92), subdiv=2)
        if cap_mat is not None:
            add_sphere(f"{name}_Cap", 0.170, p(0, -0.01, 1.12), cap_mat, col_atmos, scale=(1.05, 1.12, 0.65), subdiv=2)

    # Friend 1: Watching from the football sideline bench in Kyansittha Yellow shirt!
    add_static_friend("Friend_FootballFan", (-1.8, -2.5, 0.0), 95.0, mats["house_yellow"], mats["school_green"], cap_mat=mats["house_blue"])
    # Friend 2: Standing near Gaw Li marbles ring under Banyan Tree in White school uniform!
    add_static_friend("Friend_MarblesKid", (6.2, 0.4, 0.0), -110.0, mats["cream_wall"], mats["school_green"])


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

    # Vibrant Golden-Hour Sky Gradient (Rich Apricot -> Soft Turquoise -> Deep Summer Azure)
    world = bpy.data.worlds.new("MyanmarGhibliGoldenSky")
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (1.00, 0.72, 0.40, 1.0)
    el1 = ramp.color_ramp.elements.new(0.11)
    el1.color = (0.64, 0.85, 0.92, 1.0)
    ramp.color_ramp.elements[-1].position = 0.44
    ramp.color_ramp.elements[-1].color = (0.18, 0.48, 0.88, 1.0)
    bg.inputs["Strength"].default_value = 0.90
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
    scene.view_settings.exposure = -0.05

    # 1. Warm Golden-Amber Late-Afternoon Sun (casts vivid dappled shadows across green turf & courtyard!)
    sun_d = bpy.data.lights.new("GoldenHourSun", type='SUN')
    sun_d.energy = 3.8
    sun_d.color = (1.0, 0.78, 0.46)
    sun_d.angle = math.radians(2.2)
    sun_o = bpy.data.objects.new("GoldenHourSun", sun_d)
    sun_o.location = (-14.0, -14.0, 13.0)
    sun_o.rotation_euler = (math.radians(56), math.radians(-16), math.radians(-38))
    link_obj(sun_o, col)

    # 2. Cool Cobalt-Sky Bounce Fill (painterly cool shadows vs warm sunlit highlights!)
    fill_d = bpy.data.lights.new("CoolCobaltBounce", type='AREA')
    fill_d.energy = 90.0
    fill_d.size = 22.0
    fill_d.color = (0.34, 0.68, 1.0)
    fill_o = bpy.data.objects.new("CoolCobaltBounce", fill_d)
    fill_o.location = (14.0, -11.0, 10.0)
    fill_o.rotation_euler = (math.radians(65), 0.0, math.radians(45))
    link_obj(fill_o, col)

    # 3. Warm Veranda Interior Lantern Spill
    ver_d = bpy.data.lights.new("VerandaWarmGlow", type='POINT')
    ver_d.energy = 160.0
    ver_d.color = (1.0, 0.70, 0.30)
    ver_d.shadow_soft_size = 0.6
    ver_o = bpy.data.objects.new("VerandaWarmGlow", ver_d)
    ver_o.location = (0.4, 5.4, 2.8)
    link_obj(ver_o, col)

    # Hero Composition Camera framing BOTH the Lush Green Football Field AND the Heritage School & Courtyard!
    cam_d = bpy.data.cameras.new("MainCamera")
    cam_d.lens = 21.0
    cam_d.dof.use_dof = True
    cam_d.dof.focus_distance = 10.6
    cam_d.dof.aperture_fstop = 6.3
    cam = bpy.data.objects.new("MainCamera", cam_d)
    cam.location = (-5.8, -9.4, 3.65)
    direction = Vector((0.35, 1.0, 1.45)) - cam.location
    cam.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    link_obj(cam, col)
    scene.camera = cam

    # === BLENDER 5.2 COMPOSITOR (`NostalgicStorybookFilm`):
    #     Warm Glow + Vivid Nostalgic Color Grade + Lens Dispersion + Vignette + Animated 4D Film Grain ===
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
    glare.inputs["Strength"].default_value = 0.30
    glare.inputs["Size"].default_value = 0.65

    # 2) Subtle Vintage Lens Chromatic Dispersion (old nostalgic film camera lens!)
    lens = ng.nodes.new("CompositorNodeLensdist")
    lens.inputs["Distortion"].default_value = -0.015
    lens.inputs["Dispersion"].default_value = 0.008
    lens.inputs["Fit"].default_value = True

    # 3) Rich Warm Golden Highlights + Deep Nostalgic Shadows
    cb = ng.nodes.new("CompositorNodeColorBalance")
    sock_in(cb, "Lift", "RGBA").default_value = (0.96, 0.98, 1.04, 1.0)
    sock_in(cb, "Gamma", "RGBA").default_value = (1.03, 1.01, 0.96, 1.0)
    sock_in(cb, "Gain", "RGBA").default_value = (1.10, 1.02, 0.88, 1.0)

    # 4) Soft Cinematic Vignette
    emask = ng.nodes.new("CompositorNodeEllipseMask")
    sz_e = sock_in(emask, "Size", "VECTOR")
    sz_e.default_value = (0.92, 0.86) if len(sz_e.default_value) == 2 else (0.92, 0.86, 0.0)
    blur = ng.nodes.new("CompositorNodeBlur")
    sz_b = sock_in(blur, "Size", "VECTOR")
    sz_b.default_value = (280.0, 280.0) if len(sz_b.default_value) == 2 else (280.0, 280.0, 0.0)
    mix_vig = ng.nodes.new("ShaderNodeMix")
    mix_vig.data_type = 'RGBA'
    mix_vig.blend_type = 'MULTIPLY'
    sock_in(mix_vig, "Factor", "VALUE").default_value = 0.25

    # 5) Genuine Animated 4D Celluloid Film Grain (fine nostalgic 35mm texture without muddying detail)
    grain_noise = ng.nodes.new("ShaderNodeTexNoise")
    grain_noise.noise_dimensions = '4D'
    grain_noise.inputs["Scale"].default_value = 480.0
    grain_noise.inputs["Detail"].default_value = 6.0
    grain_noise.inputs["Roughness"].default_value = 0.78
    # Animate W per frame so film grain breathes organically!
    drv = grain_noise.inputs["W"].driver_add("default_value").driver
    drv.expression = "frame * 0.37"

    grain_ramp = ng.nodes.new("ShaderNodeValToRGB")
    grain_ramp.color_ramp.elements[0].position = 0.455
    grain_ramp.color_ramp.elements[0].color = (0.12, 0.10, 0.09, 1.0)
    grain_ramp.color_ramp.elements[1].position = 0.545
    grain_ramp.color_ramp.elements[1].color = (0.92, 0.88, 0.82, 1.0)

    mix_grain = ng.nodes.new("ShaderNodeMix")
    mix_grain.data_type = 'RGBA'
    mix_grain.blend_type = 'SOFT_LIGHT'
    mix_grain.clamp_result = True
    sock_in(mix_grain, "Factor", "VALUE").default_value = 0.30

    ng.links.new(sock_out(rl, "Image", "RGBA"), sock_in(glare, "Image", "RGBA"))
    ng.links.new(sock_out(glare, "Image", "RGBA"), sock_in(lens, "Image", "RGBA"))
    ng.links.new(sock_out(lens, "Image", "RGBA"), sock_in(cb, "Image", "RGBA"))

    ng.links.new(sock_out(emask, "Mask"), sock_in(blur, "Image", "RGBA"))
    ng.links.new(sock_out(cb, "Image", "RGBA"), sock_in(mix_vig, "A", "RGBA"))
    ng.links.new(sock_out(blur, "Image", "RGBA"), sock_in(mix_vig, "B", "RGBA"))

    ng.links.new(sock_out(grain_noise, "Factor", "VALUE"), grain_ramp.inputs[0])
    ng.links.new(sock_out(mix_vig, "Result", "RGBA"), sock_in(mix_grain, "A", "RGBA"))
    ng.links.new(sock_out(grain_ramp, "Color", "RGBA"), sock_in(mix_grain, "B", "RGBA"))
    ng.links.new(sock_out(mix_grain, "Result", "RGBA"), out_n.inputs[0])

    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.shading.use_compositor = 'ALWAYS'


def build_myanmar_world():
    clear_scene()
    col_light = get_or_create_collection("Lighting_Camera")
    col_ground = get_or_create_collection("World_Ground")
    col_field = get_or_create_collection("World_FootballField")
    col_school = get_or_create_collection("World_SchoolBuilding")
    col_trees = get_or_create_collection("World_Trees")
    col_games = get_or_create_collection("World_TraditionalGames")
    col_shed = get_or_create_collection("World_BicycleShed")
    col_gate = get_or_create_collection("World_GateFence")
    col_stall = get_or_create_collection("World_MoneZayTan")
    col_atmos = get_or_create_collection("World_AtmosphereAndNPCs")

    mats = {
        "dirt": make_storybook_mat("Dirt_Courtyard", (0.64, 0.44, 0.25), (0.48, 0.31, 0.16), noise_scale=3.2, roughness=0.92, bump_strength=0.08),
        "dirt_light": make_storybook_mat("Dirt_Path", (0.74, 0.54, 0.32), (0.56, 0.39, 0.22), noise_scale=4.0, roughness=0.90, bump_strength=0.06),
        "turf_ghibli": make_ghibli_foliage_mat("Football_GhibliTurf", (0.08, 0.28, 0.14), (0.16, 0.52, 0.19), (0.40, 0.72, 0.20), noise_scale=2.5),
        "turf_light": make_ghibli_foliage_mat("Football_TurfBright", (0.10, 0.34, 0.15), (0.22, 0.60, 0.21), (0.50, 0.78, 0.22), noise_scale=4.0),
        "turf_deep": make_ghibli_foliage_mat("OuterLawn_Ghibli", (0.06, 0.22, 0.12), (0.13, 0.42, 0.17), (0.30, 0.58, 0.19), noise_scale=3.0),
        "foliage_ghibli": make_ghibli_foliage_mat("Canopy_GhibliLeaves", (0.05, 0.22, 0.15), (0.16, 0.54, 0.22), (0.50, 0.78, 0.18), noise_scale=3.8),
        "foliage": make_ghibli_foliage_mat("Bush_Ghibli", (0.07, 0.26, 0.16), (0.18, 0.52, 0.22), (0.42, 0.70, 0.20), noise_scale=5.0),
        "puddle": make_storybook_mat("Rain_Puddle", (0.24, 0.28, 0.32), (0.16, 0.20, 0.24), roughness=0.03, coat=1.0, bump_strength=0.01, ao_darken=0.0),
        "glass": make_storybook_mat("Window_Glass", (0.16, 0.32, 0.44), (0.09, 0.20, 0.30), roughness=0.06, coat=0.9, bump_strength=0.0, ao_darken=0.0),
        "asphalt": make_storybook_mat("Front_Road", (0.34, 0.29, 0.27), (0.23, 0.19, 0.18), noise_scale=4.5, roughness=0.92),
        "concrete": make_storybook_mat("Concrete_Plinth", (0.78, 0.73, 0.64), (0.62, 0.57, 0.49), noise_scale=5.5, roughness=0.88, bump_strength=0.05),
        "stone": make_storybook_mat("Stepping_Stone", (0.68, 0.63, 0.56), (0.50, 0.46, 0.41), noise_scale=7.0, roughness=0.85),
        "brick_red": make_storybook_mat("Brick_Terracotta", (0.76, 0.31, 0.24), (0.54, 0.19, 0.14), noise_scale=8.5, roughness=0.84, bump_strength=0.08),
        "cream_wall": make_storybook_mat("School_CreamWall", (0.96, 0.89, 0.72), (0.84, 0.75, 0.56), noise_scale=3.8, roughness=0.84, bump_strength=0.03),
        "school_green": make_storybook_mat("School_SageGreen", (0.16, 0.47, 0.29), (0.09, 0.32, 0.19), noise_scale=5.0, roughness=0.68, bump_strength=0.03),
        "school_green_dark": make_storybook_mat("School_SageDark", (0.10, 0.34, 0.20), (0.06, 0.22, 0.13), roughness=0.72),
        "interior_dark": make_storybook_mat("Interior_Shadow", (0.09, 0.08, 0.09), (0.05, 0.04, 0.05), roughness=0.92, ao_darken=0.0),
        "wood_dark": make_storybook_mat("Teak_Dark", (0.28, 0.15, 0.08), (0.16, 0.09, 0.04), noise_scale=8.0, roughness=0.76, bump_strength=0.06),
        "wood_warm": make_storybook_mat("Teak_Warm", (0.60, 0.35, 0.16), (0.42, 0.23, 0.09), noise_scale=7.5, roughness=0.72, bump_strength=0.05),
        "roof_red": make_storybook_mat("Roof_Terracotta", (0.78, 0.29, 0.22), (0.56, 0.18, 0.13), noise_scale=5.0, roughness=0.56, metallic=0.16),
        "roof_red_dark": make_storybook_mat("Roof_TerracottaDark", (0.54, 0.19, 0.14), (0.38, 0.12, 0.09), noise_scale=6.0, roughness=0.62, metallic=0.16),
        "bark": make_storybook_mat("Banyan_Bark", (0.35, 0.23, 0.15), (0.20, 0.13, 0.08), noise_scale=8.0, roughness=0.92, bump_strength=0.12),
        "flower_gold": make_storybook_mat("Padauk_Gold", (0.98, 0.74, 0.14), (0.80, 0.52, 0.08), roughness=0.68, ao_darken=0.05),
        "bougainvillea": make_storybook_mat("Bougainvillea_Pink", (0.90, 0.18, 0.48), (0.66, 0.10, 0.32), roughness=0.68, ao_darken=0.08),
        "chalk": make_storybook_mat("Chalk_White", (0.98, 0.96, 0.90), (0.88, 0.85, 0.78), roughness=0.94, ao_darken=0.0),
        "mud_dark": make_storybook_mat("Mud_Dark", (0.34, 0.19, 0.11), (0.22, 0.12, 0.07), roughness=0.88),
        "red_clay": make_storybook_mat("RedClay_MyayNi", (0.74, 0.25, 0.14), (0.54, 0.16, 0.09), noise_scale=6.0, roughness=0.78, bump_strength=0.07),
        "red_clay_wet": make_storybook_mat("RedClay_Wet", (0.62, 0.18, 0.09), (0.44, 0.12, 0.06), noise_scale=8.0, roughness=0.25, coat=0.50),
        "marble_blue": make_storybook_mat("Marble_SlateBlue", (0.20, 0.54, 0.92), (0.12, 0.34, 0.72), roughness=0.08, coat=0.90, ao_darken=0.0),
        "marble_red": make_storybook_mat("Marble_TerracottaRed", (0.90, 0.22, 0.20), (0.66, 0.12, 0.10), roughness=0.10, coat=0.85, ao_darken=0.0),
        "marble_green": make_storybook_mat("Marble_Emerald", (0.14, 0.74, 0.36), (0.08, 0.50, 0.22), roughness=0.08, coat=0.90, ao_darken=0.0),
        "gold": make_storybook_mat("Brass_MustardGold", (0.88, 0.64, 0.16), (0.68, 0.44, 0.10), roughness=0.30, metallic=0.75),
        "iron": make_storybook_mat("Iron_Metal", (0.28, 0.30, 0.35), (0.16, 0.18, 0.22), roughness=0.45, metallic=0.82),
        "rope": make_storybook_mat("Cotton_Rope", (0.90, 0.83, 0.66), (0.74, 0.66, 0.50), roughness=0.92),
        "slate_blue": make_storybook_mat("SlateBlue_Paint", (0.26, 0.48, 0.68), (0.18, 0.34, 0.52), roughness=0.60),
        "terracotta": make_storybook_mat("Clay_Pot", (0.76, 0.35, 0.20), (0.56, 0.23, 0.12), noise_scale=7.0, roughness=0.70),
        "tire": make_storybook_mat("Rubber_Tire", (0.10, 0.09, 0.10), (0.06, 0.05, 0.06), roughness=0.82),
        "puppy_gold": make_storybook_mat("Puppy_Coat", (0.82, 0.52, 0.24), (0.62, 0.36, 0.14), noise_scale=9.0, roughness=0.76),
        "skin_npc": make_storybook_mat("NPC_Skin", (0.88, 0.64, 0.46), (0.76, 0.50, 0.34), roughness=0.62),
        "bulb_glow": make_storybook_mat("Tungsten_Bulb", (1.0, 0.88, 0.56), roughness=0.2, emission=(1.0, 0.78, 0.34), emission_strength=9.0, ao_darken=0.0),
        "mote_glow": make_storybook_mat("Sun_DustMote", (1.0, 0.90, 0.55), roughness=0.3, emission=(1.0, 0.84, 0.42), emission_strength=3.2, ao_darken=0.0),
        "house_orange": make_storybook_mat("House_Anawrahta", (0.94, 0.44, 0.14), roughness=0.62),
        "house_yellow": make_storybook_mat("House_Kyansittha", (0.96, 0.74, 0.16), roughness=0.62),
        "house_green": make_storybook_mat("House_Bayinnaung", (0.16, 0.64, 0.32), roughness=0.62),
        "house_red": make_storybook_mat("House_Alaungpaya", (0.86, 0.22, 0.20), roughness=0.62),
        "house_blue": make_storybook_mat("House_Bandula", (0.22, 0.48, 0.80), roughness=0.62),
    }

    setup_cinematic_lighting_and_film_grain(col_light)
    build_ground_and_football_field(col_ground, col_field, mats)
    build_detailed_school_campus(col_school, mats)
    build_flagpole_and_ghibli_trees(col_school, col_trees, mats)
    build_games_seesaw_shed_and_stall(col_games, col_shed, col_gate, col_stall, mats)
    build_floating_petals_and_npcs(col_atmos, mats)
    print("Ghibli-style Myanmar school campus & green football field built successfully!")


if __name__ == "__main__":
    build_myanmar_world()
