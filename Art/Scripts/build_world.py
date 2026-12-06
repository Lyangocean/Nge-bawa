"""Builds a Bully-scale (~110m x 92m) multi-district Myanmar High School & Neighborhood
Open World in a crisp Hand-Painted Storybook art style with real 2D textures,
CoreText Burmese signage, 2-story arched colonial-Burmese architecture,
full-size green football stadium + red laterite track + bleachers,
shaded Banyan traditional games grove, and outside-the-gate Myanmar town street."""

import os
import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = (
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    if "__file__" in globals()
    else "/Users/luekbrett/.gemini/antigravity/scratch/myanmar-childhood-world"
)
TEX_DIR = os.path.join(ROOT, "Art", "Textures")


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
        bpy.data.images,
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


def assign_box_uvs(bm, tile_m=2.0):
    """Triplanar box-projected UVs on bmesh so every PNG texture exports cleanly to GLB/FBX/Unity."""
    uv_layer = bm.loops.layers.uv.verify()
    for f in bm.faces:
        nx, ny, nz = abs(f.normal.x), abs(f.normal.y), abs(f.normal.z)
        for loop in f.loops:
            co = loop.vert.co
            if nz >= nx and nz >= ny:
                u, v = co.x / tile_m, co.y / tile_m
            elif ny >= nx:
                u, v = co.x / tile_m, co.z / tile_m
            else:
                u, v = co.y / tile_m, co.z / tile_m
            loop[uv_layer].uv = (u + 0.5, v + 0.5)


def make_tex_mat(name, filename, roughness=0.78, metallic=0.0, coat=0.0, tint=None, ao_darken=0.22):
    """Creates a clean UV-mapped Principled BSDF material backed by a crisp 2D PNG texture."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat

    img_path = os.path.join(TEX_DIR, filename)
    img = bpy.data.images.load(img_path, check_existing=True)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.projection = 'FLAT'
    tex.extension = 'REPEAT'

    base_out = tex.outputs["Color"]
    if tint is not None:
        mix_t = nt.nodes.new("ShaderNodeMix")
        mix_t.data_type = 'RGBA'
        mix_t.blend_type = 'MULTIPLY'
        mix_t.inputs["Factor"].default_value = 0.65
        nt.links.new(base_out, mix_t.inputs[6])
        mix_t.inputs[7].default_value = (*tint, 1.0)
        base_out = mix_t.outputs[2]

    if ao_darken > 0.01:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 6
        ao.inputs["Distance"].default_value = 0.65
        nt.links.new(base_out, ao.inputs["Color"])
        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = 'RGBA'
        mix_ao.blend_type = 'MULTIPLY'
        mix_ao.inputs["Factor"].default_value = ao_darken
        nt.links.new(base_out, mix_ao.inputs[6])
        nt.links.new(ao.outputs["AO"], mix_ao.inputs[7])
        nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])
    else:
        nt.links.new(base_out, bsdf.inputs["Base Color"])

    mat.diffuse_color = (*tint, 1.0) if tint else (0.8, 0.8, 0.8, 1.0)
    return mat


def make_clean_mat(name, color, roughness=0.72, metallic=0.0, coat=0.0, emission=None, emission_strength=0.0):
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


def make_ghibli_foliage_mat(name, col_shadow, col_mid, col_lit):
    """Crisp painterly foliage shading (rich deep teal-emerald shadow + sunlit chartreuse highlights)."""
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
    el_m = ramp.color_ramp.elements.new(0.46)
    el_m.color = (*col_mid, 1.0)
    ramp.color_ramp.elements[-1].position = 0.78
    ramp.color_ramp.elements[-1].color = (*col_lit, 1.0)
    nt.links.new(diff.outputs["BSDF"], s2r.inputs["Shader"])
    nt.links.new(s2r.outputs["Color"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], out.inputs["Surface"])
    mat.diffuse_color = (*col_mid, 1.0)
    return mat


def set_smooth(obj, smooth=True):
    for poly in obj.data.polygons:
        poly.use_smooth = smooth


def add_box(name, size, loc, mat, col, rot=(0, 0, 0), bevel=0.0, tile_m=2.2):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect='EDGES')
    assign_box_uvs(bm, tile_m=tile_m)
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


def add_sign_panel(name, width, height, loc, rot, mat, col, frame_mat=None):
    """Creates a clean UV-mapped [0..1] display signboard facing local -Y."""
    bm = bmesh.new()
    hw, hh = width * 0.5, height * 0.5
    v0 = bm.verts.new((-hw, 0.0, -hh))
    v1 = bm.verts.new((hw, 0.0, -hh))
    v2 = bm.verts.new((hw, 0.0, hh))
    v3 = bm.verts.new((-hw, 0.0, hh))
    f = bm.faces.new((v0, v1, v2, v3))
    uv_layer = bm.loops.layers.uv.verify()
    uvs = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
    for loop, uv in zip(f.loops, uvs):
        loop[uv_layer].uv = uv
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    link_obj(obj, col)
    if frame_mat is not None:
        rm = Matrix.Rotation(rot[2], 3, 'Z')
        off = rm @ Vector((0, 0.04, 0))
        add_box(f"{name}_Backing", (width + 0.14, 0.07, height + 0.14), (loc[0] + off.x, loc[1] + off.y, loc[2] + off.z), frame_mat, col, rot=rot, bevel=0.01)
    return obj


def add_cyl(name, radius, depth, loc, mat, col, rot=(0, 0, 0), segs=20, smooth=True, tile_m=2.0):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=depth)
    assign_box_uvs(bm, tile_m=tile_m)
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


def add_cone(name, r1, r2, depth, loc, mat, col, rot=(0, 0, 0), segs=20, smooth=True, tile_m=2.0):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=depth)
    assign_box_uvs(bm, tile_m=tile_m)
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
    assign_box_uvs(bm, tile_m=1.5)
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
    bm = bmesh.new()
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
    obj.location = origin
    obj.data.materials.append(mat)
    set_smooth(obj, True)
    avg_c = sum(centers, Vector((0, 0, 0))) / max(1, len(centers))
    normals = []
    for poly in obj.data.polygons:
        for li in poly.loop_indices:
            vi = obj.data.loops[li].vertex_index
            n = obj.data.vertices[vi].co - avg_c
            n.z *= 0.85
            if n.length < 1e-4:
                n = Vector((0, 0, 1))
            normals.append(n.normalized())
    obj.data.normals_split_custom_set(normals)
    link_obj(obj, col)
    return obj


def add_window_unit(prefix, loc, rot_z, mats, col, has_flowerbox=True):
    wx, wy, wz = loc
    rot_m = Matrix.Rotation(rot_z, 3, 'Z')

    def place(dx, dy, dz):
        v = rot_m @ Vector((dx, dy, dz))
        return (wx + v.x, wy + v.y, wz + v.z)

    add_box(f"{prefix}_Frame", (1.42, 0.20, 1.48), place(0, 0, 0), mats["wood_dark"], col, rot=(0, 0, rot_z), bevel=0.012)
    add_box(f"{prefix}_Sill", (1.58, 0.28, 0.08), place(0, -0.06, -0.74), mats["wood_warm"], col, rot=(0, 0, rot_z), bevel=0.01)
    add_box(f"{prefix}_Glass", (1.22, 0.04, 1.24), place(0, 0.02, 0), mats["glass"], col, rot=(0, 0, rot_z))
    for bx in (-0.28, 0.0, 0.28):
        add_cyl(f"{prefix}_BarV_{bx}", 0.015, 1.24, place(bx, -0.02, 0), mats["wood_warm"], col, segs=8)
    add_box(f"{prefix}_BarH", (1.22, 0.03, 0.03), place(0, -0.02, 0.14), mats["wood_warm"], col, rot=(0, 0, rot_z))

    for side, sgn, s_ang in (("L", -1.0, -48.0), ("R", 1.0, 48.0)):
        add_box(
            f"{prefix}_Shutter_{side}",
            (0.56, 0.05, 1.22),
            place(sgn * 0.78, -0.22, 0),
            mats["school_green"],
            col,
            rot=(0, 0, rot_z + math.radians(s_ang)),
            bevel=0.008,
        )
    if has_flowerbox:
        add_box(f"{prefix}_Planter", (1.16, 0.24, 0.20), place(0, -0.15, -0.84), mats["brick"], col, rot=(0, 0, rot_z), bevel=0.01)
        for fi, fx_off in enumerate((-0.36, -0.12, 0.14, 0.36)):
            add_sphere(f"{prefix}_Leaf_{fi}", 0.13, place(fx_off, -0.16, -0.68), mats["foliage_mid"], col, scale=(1.1, 0.9, 0.7), subdiv=1)
            fm = mats["bougainvillea"] if fi % 2 == 0 else mats["flower_gold"]
            add_sphere(f"{prefix}_Bloom_{fi}", 0.072, place(fx_off, -0.18, -0.60), fm, col, subdiv=1)


def add_colonial_arch_pillar(prefix, loc, width, height, mats, col, rot_z=0.0):
    """Builds a colonial brick-and-cream colonnade pillar with arch spandrels."""
    px, py, pz = loc
    add_box(f"{prefix}_Base", (0.58, 0.58, 0.55), (px, py, pz + 0.28), mats["brick"], col, bevel=0.02)
    add_box(f"{prefix}_Shaft", (0.44, 0.44, height - 0.85), (px, py, pz + 0.55 + (height - 0.85) * 0.5), mats["plaster"], col, bevel=0.015)
    add_box(f"{prefix}_Cap", (0.58, 0.58, 0.24), (px, py, pz + height - 0.18), mats["plaster"], col, bevel=0.015)


# ==============================================================================
# DISTRICT 1: GRAND 2-STORY HERITAGE MYANMAR BEHS QUADRANGLE
# ==============================================================================
def build_district_1_heritage_school(col, mats):
    # Main 2-Story Academic Wing at (0, 27.5), facing -Y into the central quad!
    bx, by = 0.0, 27.5
    w_main = 38.0
    # Brick plinth & wide concrete/cobble ground veranda (40m x 12m)
    add_box("MainSchool_Plinth", (w_main + 2.4, 12.0, 0.48), (bx, by, 0.24), mats["brick"], col, bevel=0.025, tile_m=2.0)
    add_box("MainSchool_VerandaFloor", (w_main + 2.0, 11.6, 0.10), (bx, by, 0.48), mats["cobble"], col, tile_m=2.5)

    # Grand wide colonial entrance steps (6.4m wide)
    for i in range(4):
        add_box(
            f"MainSchool_Step_{i}",
            (6.6 - i * 0.20, 0.42, 0.12),
            (bx, by - 6.1 - (3 - i) * 0.36, 0.06 + i * 0.12),
            mats["brick"] if i % 2 == 0 else mats["cobble"],
            col,
            bevel=0.01,
        )

    # Ground-Floor Main Classroom Mass (36m x 6.4m x 3.5m)
    add_box("Main_GF_WallUpper", (w_main - 1.6, 6.4, 2.35), (bx, by + 1.5, 2.85), mats["plaster"], col, tile_m=3.0)
    add_box("Main_GF_WallGreen", (w_main - 1.5, 6.5, 1.25), (bx, by + 1.5, 1.12), mats["school_green"], col, tile_m=2.5)

    # Second-Floor Main Classroom Mass + Wraparound 2nd-Story Timber Veranda Balcony!
    add_box("Main_2F_Deck", (w_main + 1.6, 11.4, 0.22), (bx, by, 4.08), mats["plaster"], col, bevel=0.02, tile_m=3.0)
    add_box("Main_2F_WallUpper", (w_main - 1.6, 6.4, 2.25), (bx, by + 1.5, 6.45), mats["plaster"], col, tile_m=3.0)
    add_box("Main_2F_WallGreen", (w_main - 1.5, 6.5, 1.15), (bx, by + 1.5, 4.78), mats["school_green"], col, tile_m=2.5)

    # Ground-Floor Arched Brick-and-Cream Colonnade Pillars (11 bays across 38m front!)
    bay_xs = [-18.0 + k * 3.6 for k in range(11)]
    for idx, px in enumerate(bay_xs):
        add_colonial_arch_pillar(f"GF_Pillar_{idx}", (px, by - 5.2, 0.48), 0.50, 3.52, mats, col)
        # Upper colonnade green teak column supporting roof
        add_box(f"2F_Post_{idx}", (0.24, 0.24, 3.35), (px, by - 5.2, 5.85), mats["school_green"], col, bevel=0.015)
        add_box(f"2F_PostCap_{idx}", (0.34, 0.34, 0.14), (px, by - 5.2, 7.50), mats["wood_warm"], col)

    # Colonial Arched Spandrels between Ground-Floor Pillars + 2nd Floor Timber Balustrades
    for idx in range(len(bay_xs) - 1):
        mx = (bay_xs[idx] + bay_xs[idx + 1]) * 0.5
        if abs(mx) > 2.0:  # Keep center entrance tall!
            add_box(f"GF_ArchHeader_{idx}", (3.2, 0.36, 0.55), (mx, by - 5.2, 3.72), mats["plaster"], col, bevel=0.02)
            # Decorative arch corner brackets
            for sgn in (-1, 1):
                add_box(f"GF_ArchHaunch_{idx}_{sgn}", (0.65, 0.34, 0.55), (mx + sgn * 1.25, by - 5.2, 3.45), mats["plaster"], col, rot=(0, sgn * math.radians(38), 0))
        # 2F Teak Balcony Handrail + Balusters (gap at exterior stairs)
        if abs(mx) < 13.0:
            add_box(f"2F_RailTop_{idx}", (3.4, 0.14, 0.10), (mx, by - 5.2, 5.05), mats["wood_dark"], col)
            add_box(f"2F_RailBot_{idx}", (3.4, 0.12, 0.10), (mx, by - 5.2, 4.30), mats["wood_dark"], col)
            for bi in range(-4, 5):
                add_box(f"2F_Baluster_{idx}_{bi}", (0.07, 0.07, 0.72), (mx + bi * 0.36, by - 5.2, 4.68), mats["wood_warm"], col)

    # Two Exterior Climbable Staircases (West X=-16.2 and East X=+16.2) linking GF to 2F Balcony!
    for side, sx in (("W", -16.2), ("E", 16.2)):
        n_steps = 14
        for si in range(n_steps):
            t = si / (n_steps - 1)
            add_box(
                f"ExtStair_{side}_{si}",
                (2.2, 0.42, 0.16),
                (sx, by - 6.6 - (n_steps - 1 - si) * 0.30, 0.56 + si * 0.255),
                mats["cobble"] if si % 2 else mats["brick"],
                col,
                bevel=0.01,
            )
        # Flush landing slab bridging top stair step smoothly onto Main_2F_Deck!
        add_box(f"ExtStair_Landing_{side}", (2.4, 1.35, 0.22), (sx, by - 6.05, 4.08), mats["cobble"], col, bevel=0.015)
        # Sloped Stair Handrails
        for hs in (-1.05, 1.05):
            add_box(
                f"ExtStairRail_{side}_{hs}",
                (0.08, 4.8, 0.10),
                (sx + hs, by - 8.5, 2.75),
                mats["wood_dark"],
                col,
                rot=(math.radians(-40), 0, 0),
            )

    # Corrugated Terracotta Roof over 2nd Floor + Exposed Teak Rafters underneath
    add_box("MainRoof_Front", (w_main + 3.4, 6.8, 0.15), (bx, by - 1.6, 8.25), mats["zinc_roof"], col, rot=(math.radians(17), 0, 0), bevel=0.02, tile_m=2.0)
    add_box("MainRoof_Back", (w_main + 3.4, 6.8, 0.15), (bx, by + 3.8, 8.25), mats["zinc_roof"], col, rot=(math.radians(-17), 0, 0), bevel=0.02, tile_m=2.0)
    add_box("MainRoof_Ridge", (w_main + 3.6, 0.42, 0.22), (bx, by + 1.1, 9.25), mats["roof_dark"], col, bevel=0.02)
    for ri in range(-36, 37, 2):
        add_box(f"MainEaveRafter_{ri}", (0.10, 0.65, 0.12), (bx + ri * 0.52, by - 5.2, 7.22), mats["wood_dark"], col, rot=(math.radians(17), 0, 0))

    # Central Burmese 3-Tier Pyatthat Portico Tower (`မုခ်ဦး`) rising to Z=12.4m!
    add_box("Portico_TowerBase", (7.4, 7.0, 2.1), (bx, by - 0.5, 8.8), mats["plaster"], col, tile_m=2.5)
    add_box("Portico_Tier1L", (4.5, 7.6, 0.16), (bx - 2.0, by - 0.5, 9.95), mats["zinc_roof"], col, rot=(0, math.radians(-24), 0), tile_m=2.0)
    add_box("Portico_Tier1R", (4.5, 7.6, 0.16), (bx + 2.0, by - 0.5, 9.95), mats["zinc_roof"], col, rot=(0, math.radians(24), 0), tile_m=2.0)
    add_box("Portico_Tier2Base", (4.2, 4.4, 1.3), (bx, by - 0.5, 10.75), mats["school_green"], col)
    add_box("Portico_Tier2L", (2.8, 5.0, 0.14), (bx - 1.2, by - 0.5, 11.65), mats["zinc_roof"], col, rot=(0, math.radians(-26), 0), tile_m=2.0)
    add_box("Portico_Tier2R", (2.8, 5.0, 0.14), (bx + 1.2, by - 0.5, 11.65), mats["zinc_roof"], col, rot=(0, math.radians(26), 0), tile_m=2.0)
    add_cone("Portico_GoldSpire", 0.28, 0.02, 1.35, (bx, by - 0.5, 12.8), mats["gold"], col, segs=8)

    # Grand Circular Clock + UV-Mapped Burmese School Signboard (`အ.ထ.က (၁) ရွှေသဇင်`) + 5 House Banners!
    add_cyl("Portico_ClockRim", 0.55, 0.12, (bx, by - 4.02, 8.85), mats["gold"], col, rot=(math.radians(90), 0, 0), segs=24)
    add_cyl("Portico_ClockFace", 0.46, 0.14, (bx, by - 4.04, 8.85), mats["chalk"], col, rot=(math.radians(90), 0, 0), segs=24)
    add_box("Portico_ClockHandH", (0.05, 0.05, 0.25), (bx, by - 4.12, 8.95), mats["tire"], col)
    add_box("Portico_ClockHandM", (0.28, 0.05, 0.04), (bx + 0.12, by - 4.12, 8.85), mats["tire"], col)

    add_sign_panel("School_MainSignboard", 6.2, 1.45, (bx, by - 5.38, 6.25), (0, 0, 0), mats["sign_school"], col, frame_mat=mats["wood_dark"])

    house_mats = [mats["house_orange"], mats["house_yellow"], mats["house_green"], mats["house_red"], mats["house_blue"]]
    for hi, hm in enumerate(house_mats):
        add_cone(f"MainHousePennant_{hi}", 0.26, 0.01, 0.55, (bx - 2.4 + hi * 1.2, by - 5.32, 3.85), hm, col, rot=(math.radians(180), 0, 0), segs=4, smooth=False)

    # Main Entrance Doors + Classroom Doors + Windows across Both Floors!
    add_box("MainDoor_Frame", (2.8, 0.22, 3.0), (bx, by - 1.72, 1.98), mats["wood_dark"], col)
    add_box("MainDoor_L", (1.25, 0.10, 2.85), (bx - 0.65, by - 1.68, 1.92), mats["school_green"], col)
    add_box("MainDoor_R", (1.25, 0.10, 2.85), (bx + 0.65, by - 1.68, 1.92), mats["school_green"], col)

    for wx in (-14.5, -11.2, -7.8, -4.4, 4.4, 7.8, 11.2, 14.5):
        add_window_unit(f"GF_Win_{wx}", (wx, by - 1.72, 2.35), 0.0, mats, col, has_flowerbox=True)
    for wx in (-14.5, -11.2, -7.8, -4.4, 0.0, 4.4, 7.8, 11.2, 14.5):
        add_window_unit(f"2F_Win_{wx}", (wx, by - 1.72, 5.95), 0.0, mats, col, has_flowerbox=(abs(wx) > 1.0))

    # Veranda Chalkboard (`sign_chalkboard.png`) + Wooden Desks + Hanging Iron Bell (`သံချောင်း`)
    add_sign_panel("Veranda_Chalkboard", 2.8, 1.05, (bx + 5.8, by - 1.60, 2.35), (0, 0, 0), mats["sign_chalkboard"], col, frame_mat=mats["wood_warm"])
    for di, dx in enumerate((-12.5, -9.2, -5.8, 9.2, 12.5)):
        add_box(f"VerandaDesk_Top_{di}", (1.65, 0.50, 0.06), (dx, by - 2.6, 1.06), mats["wood_warm"], col, bevel=0.01)
        add_box(f"VerandaDesk_LegL_{di}", (0.08, 0.44, 0.56), (dx - 0.68, by - 2.6, 0.76), mats["wood_dark"], col)
        add_box(f"VerandaDesk_LegR_{di}", (0.08, 0.44, 0.56), (dx + 0.68, by - 2.6, 0.76), mats["wood_dark"], col)

    bell_x, bell_y = bx + 3.6, by - 5.2
    add_box("Bell_Beam", (0.95, 0.12, 0.12), (bell_x + 0.42, bell_y, 3.25), mats["wood_dark"], col)
    add_cyl("Bell_Rope", 0.014, 0.60, (bell_x + 0.75, bell_y, 2.92), mats["rope"], col)
    add_box("Bell_IronRail", (0.12, 0.08, 0.72), (bell_x + 0.75, bell_y, 2.30), mats["iron"], col, bevel=0.01)
    add_cyl("Bell_StrikerCord", 0.009, 0.85, (bell_x + 0.34, bell_y, 2.75), mats["rope"], col, segs=8)
    add_cyl("Bell_Striker", 0.028, 0.34, (bell_x + 0.34, bell_y, 2.25), mats["wood_warm"], col, rot=(0, math.radians(78), 0))

    # === EAST LIBRARY & SCIENCE ANNEX WING (X=+21.5, Y=+12.0, facing -X into Quad) ===
    for side, wx_c, wy_c, rot_z in (("EastWing", 22.5, 11.5, math.radians(-90)), ("WestAnnex", -19.5, 12.5, math.radians(90))):
        add_box(f"{side}_Plinth", (6.8, 16.0, 0.48), (wx_c, wy_c, 0.24), mats["brick"], col, bevel=0.02, tile_m=2.0)
        add_box(f"{side}_Deck", (6.5, 15.6, 0.10), (wx_c, wy_c, 0.48), mats["cobble"], col, tile_m=2.5)
        sgn = -1.0 if side == "EastWing" else 1.0
        add_box(f"{side}_WallUp", (4.0, 15.0, 2.35), (wx_c - sgn * 1.1, wy_c, 2.85), mats["plaster"], col, tile_m=3.0)
        add_box(f"{side}_WallGrn", (4.1, 15.1, 1.25), (wx_c - sgn * 1.1, wy_c, 1.12), mats["school_green"], col, tile_m=2.5)
        add_box(f"{side}_RoofA", (4.2, 16.4, 0.14), (wx_c + sgn * 1.1, wy_c, 4.55), mats["zinc_roof"], col, rot=(0, -sgn * math.radians(18), 0), tile_m=2.0)
        add_box(f"{side}_RoofB", (4.2, 16.4, 0.14), (wx_c - sgn * 2.2, wy_c, 4.55), mats["zinc_roof"], col, rot=(0, sgn * math.radians(18), 0), tile_m=2.0)
        add_box(f"{side}_Ridge", (0.38, 16.5, 0.18), (wx_c - sgn * 0.55, wy_c, 5.15), mats["roof_dark"], col)
        for p_y in (-6.8, -3.4, 0.0, 3.4, 6.8):
            add_colonial_arch_pillar(f"{side}_Pillar_{p_y}", (wx_c + sgn * 2.6, wy_c + p_y, 0.48), 0.46, 3.52, mats, col)
        for w_y in (-4.8, -1.6, 1.6, 4.8):
            add_window_unit(f"{side}_Win_{w_y}", (wx_c + sgn * 0.96, wy_c + w_y, 2.35), rot_z, mats, col, has_flowerbox=True)

    # Central Quadrangle Assembly Monument & Flagpole at (0, 11.5)
    fx, fy = 0.0, 11.5
    add_cyl("Quad_PlazaPad", 4.6, 0.02, (fx, fy, 0.01), mats["cobble"], col, segs=36, smooth=False, tile_m=2.5)
    add_cyl("FlagPlinth_1", 1.55, 0.24, (fx, fy, 0.12), mats["brick"], col, segs=8, smooth=False)
    add_cyl("FlagPlinth_2", 1.12, 0.24, (fx, fy, 0.36), mats["plaster"], col, segs=8, smooth=False)
    add_cyl("FlagPlinth_3", 0.72, 0.20, (fx, fy, 0.58), mats["school_green"], col, segs=8, smooth=False)
    add_cyl("Flagpole_Mast", 0.065, 6.4, (fx, fy, 3.82), mats["chalk"], col, segs=16)
    add_sphere("Flagpole_Finial", 0.13, (fx, fy, 7.06), mats["gold"], col)
    bm_f = bmesh.new()
    bmesh.ops.create_grid(bm_f, x_segments=12, y_segments=6, size=0.82)
    for v in bm_f.verts:
        v.co.x += 0.82
        v.co.y = 0.09 * math.sin(v.co.x * 5.0)
        v.co.z *= 0.62
    f_mesh = bpy.data.meshes.new("SchoolFlag")
    bm_f.to_mesh(f_mesh)
    bm_f.free()
    flag = bpy.data.objects.new("SchoolFlag", f_mesh)
    flag.location = (fx, fy, 6.42)
    flag.data.materials.append(mats["house_yellow"])
    set_smooth(flag, True)
    link_obj(flag, col)

    # Clay Drinking Water Shelter (`ရေအိုးစင်`) inside Quad East (X=+16.2, Y=+16.5)
    yx, yy = 16.2, 16.5
    add_box("WaterStand_PostL", (0.12, 0.12, 2.05), (yx, yy - 0.75, 1.02), mats["wood_dark"], col)
    add_box("WaterStand_PostR", (0.12, 0.12, 2.05), (yx, yy + 0.75, 1.02), mats["wood_dark"], col)
    add_box("WaterStand_Shelf", (0.65, 1.65, 0.08), (yx, yy, 0.85), mats["wood_warm"], col)
    add_box("WaterStand_Roof", (1.15, 1.95, 0.10), (yx, yy, 2.12), mats["zinc_roof"], col, rot=(0, math.radians(-14), 0))
    for pi, py in enumerate((-0.40, 0.40)):
        add_sphere(f"ClayWaterPot_{pi}", 0.27, (yx, yy + py, 1.12), mats["terracotta"], col, scale=(1.0, 1.0, 1.08), subdiv=2)
        add_cyl(f"ClayWaterPot_Lid_{pi}", 0.15, 0.04, (yx, yy + py, 1.39), mats["terracotta"], col, segs=14)
        add_cyl(f"WaterDipper_{pi}", 0.06, 0.09, (yx - 0.18, yy + py, 1.44), mats["iron"], col, segs=12)

    # Covered Bicycle Shed (X=-13.8, Y=+15.0) with 3 Colorful Vintage Bicycles!
    shx, shy = -13.8, 15.0
    for py in (-2.4, 2.4):
        add_cyl(f"BikeShed_PF_{py}", 0.08, 2.2, (shx + 1.2, shy + py, 1.1), mats["wood_dark"], col, segs=10)
        add_cyl(f"BikeShed_PB_{py}", 0.08, 2.0, (shx - 1.2, shy + py, 1.0), mats["wood_dark"], col, segs=10)
    add_box("BikeShed_Roof", (3.0, 5.4, 0.10), (shx, shy, 2.18), mats["school_green"], col, rot=(0, math.radians(-8), 0))
    for bi, (by_o, bmat) in enumerate([(-1.5, mats["slate_blue"]), (0.0, mats["house_red"]), (1.5, mats["house_yellow"])]):
        bx_p, by_p = shx + 0.1, shy + by_o
        for wi, wy_o in enumerate((-0.48, 0.48)):
            add_cyl(f"ShedBike_{bi}_W_{wi}", 0.30, 0.05, (bx_p, by_p + wy_o, 0.30), mats["tire"], col, rot=(0, math.radians(90), 0), segs=18)
            add_cyl(f"ShedBike_{bi}_R_{wi}", 0.22, 0.06, (bx_p, by_p + wy_o, 0.30), mats["iron"], col, rot=(0, math.radians(90), 0), segs=12)
        add_cyl(f"ShedBike_{bi}_F", 0.024, 0.62, (bx_p, by_p, 0.58), bmat, col, rot=(math.radians(82), 0, 0), segs=10)
        add_cyl(f"ShedBike_{bi}_Fk", 0.022, 0.58, (bx_p, by_p + 0.36, 0.56), bmat, col, rot=(math.radians(18), 0, 0), segs=10)
        add_cyl(f"ShedBike_{bi}_Hb", 0.018, 0.46, (bx_p, by_p + 0.28, 0.86), mats["iron"], col, rot=(0, math.radians(90), 0), segs=10)


# ==============================================================================
# DISTRICT 2: FULL-SIZE GREEN SCHOOL FOOTBALL STADIUM, TRACK & BLEACHERS
# ==============================================================================
def build_district_2_football_stadium(col, mats):
    # Centered at (-34.5, 4.2): huge 36m x 42m Sports Complex clear of South wall!
    cx, cy = -34.5, 4.2
    # Outer Red Laterite Running Track oval (34m x 40m)
    add_box("Stadium_RedTrackBase", (33.5, 40.5, 0.02), (cx, cy, -0.002), mats["laterite_track"], col, bevel=0.0, tile_m=3.0)
    # Lush Emerald Football Grass Pitch inside track (26.5m x 33.0m)
    pw, ph = 26.5, 33.0
    add_box("Football_GreenTurf", (pw, ph, 0.024), (cx, cy, 0.002), mats["emerald_turf"], col, tile_m=4.0)

    # White Running Track Lane Borders + Crisp Football Pitch Markings!
    z_l = 0.016
    lw = 0.12
    pitch_w, pitch_h = 22.0, 29.0
    for lname, lsz, lloc in [
        ("Pitch_TouchN", (pitch_w, lw, 0.01), (cx, cy + pitch_h * 0.5, z_l)),
        ("Pitch_TouchS", (pitch_w, lw, 0.01), (cx, cy - pitch_h * 0.5, z_l)),
        ("Pitch_TouchW", (lw, pitch_h, 0.01), (cx - pitch_w * 0.5, cy, z_l)),
        ("Pitch_TouchE", (lw, pitch_h, 0.01), (cx + pitch_w * 0.5, cy, z_l)),
        ("Pitch_Halfway", (pitch_w, lw, 0.01), (cx, cy, z_l)),
        # Penalty Boxes (North & South)
        ("Pitch_PenN_Top", (10.5, lw, 0.01), (cx, cy + pitch_h * 0.5 - 4.2, z_l)),
        ("Pitch_PenN_L", (lw, 4.2, 0.01), (cx - 5.25, cy + pitch_h * 0.5 - 2.1, z_l)),
        ("Pitch_PenN_R", (lw, 4.2, 0.01), (cx + 5.25, cy + pitch_h * 0.5 - 2.1, z_l)),
        ("Pitch_PenS_Top", (10.5, lw, 0.01), (cx, cy - pitch_h * 0.5 + 4.2, z_l)),
        ("Pitch_PenS_L", (lw, 4.2, 0.01), (cx - 5.25, cy - pitch_h * 0.5 + 2.1, z_l)),
        ("Pitch_PenS_R", (lw, 4.2, 0.01), (cx + 5.25, cy - pitch_h * 0.5 + 2.1, z_l)),
        # 6-yard goal boxes
        ("Pitch_SixN_Top", (5.6, lw, 0.01), (cx, cy + pitch_h * 0.5 - 1.6, z_l)),
        ("Pitch_SixN_L", (lw, 1.6, 0.01), (cx - 2.8, cy + pitch_h * 0.5 - 0.8, z_l)),
        ("Pitch_SixN_R", (lw, 1.6, 0.01), (cx + 2.8, cy + pitch_h * 0.5 - 0.8, z_l)),
        ("Pitch_SixS_Top", (5.6, lw, 0.01), (cx, cy - pitch_h * 0.5 + 1.6, z_l)),
        ("Pitch_SixS_L", (lw, 1.6, 0.01), (cx - 2.8, cy - pitch_h * 0.5 + 0.8, z_l)),
        ("Pitch_SixS_R", (lw, 1.6, 0.01), (cx + 2.8, cy - pitch_h * 0.5 + 0.8, z_l)),
    ]:
        add_box(lname, lsz, lloc, mats["chalk"], col)

    # Center Circle
    bm_c = bmesh.new()
    segs = 48
    for i in range(segs):
        a = 2 * math.pi * i / segs
        bm_c.verts.new((3.1 * math.cos(a), 3.1 * math.sin(a), z_l))
        bm_c.verts.new((3.22 * math.cos(a), 3.22 * math.sin(a), z_l))
    bm_c.verts.ensure_lookup_table()
    for i in range(segs):
        j = (i + 1) % segs
        bm_c.faces.new((bm_c.verts[i * 2], bm_c.verts[j * 2], bm_c.verts[j * 2 + 1], bm_c.verts[i * 2 + 1]))
    c_mesh = bpy.data.meshes.new("Stadium_CenterCircle")
    bm_c.to_mesh(c_mesh)
    bm_c.free()
    c_obj = bpy.data.objects.new("Stadium_CenterCircle", c_mesh)
    c_obj.location = (cx, cy, 0.0)
    c_obj.data.materials.append(mats["chalk"])
    link_obj(c_obj, col)

    # Worn Goalmouth Dirt + Corner Monsoon Drain Puddle (outside turf) + Classic Football
    for gi, gy_p in (("N", cy + pitch_h * 0.5 - 0.8), ("S", cy - pitch_h * 0.5 + 0.8)):
        add_cyl(f"Stadium_GoalMud_{gi}", 1.5, 0.008, (cx, gy_p, 0.008), mats["laterite_track"], col, segs=22)
    add_cyl("Stadium_CornerMud", 1.15, 0.006, (cx - pitch_w * 0.5 - 1.2, cy - pitch_h * 0.5 - 1.4, 0.006), mats["mud_dark"], col, segs=20)
    add_cyl("Stadium_Puddle", 0.78, 0.008, (cx - pitch_w * 0.5 - 1.2, cy - pitch_h * 0.5 - 1.4, 0.009), mats["puddle"], col, segs=20)

    bm_fb = bmesh.new()
    bmesh.ops.create_icosphere(bm_fb, subdivisions=1, radius=0.20)
    fb_mesh = bpy.data.meshes.new("Stadium_Football")
    bm_fb.to_mesh(fb_mesh)
    bm_fb.free()
    fb = bpy.data.objects.new("Stadium_Football", fb_mesh)
    fb.location = (cx + 0.5, cy - 0.2, 0.20)
    fb.data.materials.append(mats["chalk"])
    fb.data.materials.append(mats["tire"])
    for fi, poly in enumerate(fb.data.polygons):
        poly.use_smooth = True
        poly.material_index = 1 if (fi % 3 == 0) else 0
    link_obj(fb, col)

    # Full-Size Painted White & Green Goalposts + Twine Nets (North & South)
    for gname, gy_g, dir_y in (("NorthGoal", cy + pitch_h * 0.5, 1.0), ("SouthGoal", cy - pitch_h * 0.5, -1.0)):
        gw, gh, gd = 4.6, 2.2, 1.15
        add_cyl(f"{gname}_PostL", 0.08, gh, (cx - gw * 0.5, gy_g, gh * 0.5), mats["chalk"], col, segs=12)
        add_cyl(f"{gname}_PostR", 0.08, gh, (cx + gw * 0.5, gy_g, gh * 0.5), mats["chalk"], col, segs=12)
        add_cyl(f"{gname}_Crossbar", 0.08, gw + 0.16, (cx, gy_g, gh), mats["chalk"], col, rot=(0, math.radians(90), 0), segs=12)
        add_cyl(f"{gname}_BackBar", 0.045, gw, (cx, gy_g + dir_y * gd, 0.045), mats["school_green"], col, rot=(0, math.radians(90), 0), segs=10)
        for sx in (-1.0, 1.0):
            add_cyl(f"{gname}_BackFoot_{sx}", 0.045, gd, (cx + sx * gw * 0.5, gy_g + dir_y * gd * 0.5, 0.045), mats["school_green"], col, rot=(math.radians(90), 0, 0), segs=10)
            add_cyl(f"{gname}_BackTop_{sx}", 0.045, gd, (cx + sx * gw * 0.5, gy_g + dir_y * gd * 0.5, gh), mats["school_green"], col, rot=(math.radians(90), 0, 0), segs=10)
            add_cyl(f"{gname}_BackDrop_{sx}", 0.045, gh, (cx + sx * gw * 0.5, gy_g + dir_y * gd, gh * 0.5), mats["school_green"], col, segs=10)
        for nx in range(-7, 8):
            add_cyl(f"{gname}_NetV_{nx}", 0.009, gh, (cx + nx * 0.30, gy_g + dir_y * gd, gh * 0.5), mats["rope"], col, segs=6)
        for nz in range(1, 6):
            add_cyl(f"{gname}_NetH_{nz}", 0.009, gw, (cx, gy_g + dir_y * gd, nz * 0.38), mats["rope"], col, rot=(0, math.radians(90), 0), segs=6)

    # 4 Tall Corner Flags
    for ci, (cx_o, cy_o, fm) in enumerate([
        (-pitch_w * 0.5, -pitch_h * 0.5, mats["house_red"]),
        (pitch_w * 0.5, -pitch_h * 0.5, mats["house_yellow"]),
        (-pitch_w * 0.5, pitch_h * 0.5, mats["house_yellow"]),
        (pitch_w * 0.5, pitch_h * 0.5, mats["house_red"]),
    ]):
        add_cyl(f"CornerPole_{ci}", 0.028, 1.35, (cx + cx_o, cy + cy_o, 0.67), mats["chalk"], col, segs=8)
        add_cone(f"CornerFlag_{ci}", 0.22, 0.01, 0.42, (cx + cx_o + 0.21, cy + cy_o, 1.20), fm, col, rot=(0, math.radians(90), 0), segs=4, smooth=False)

    # Covered Brick & Teak Spectator Grandstand / Bleachers along West edge (X=-53.0)
    bl_x = cx - 18.8
    add_box("Bleacher_Roof", (4.4, 22.0, 0.14), (bl_x - 0.5, cy, 4.4), mats["zinc_roof"], col, rot=(0, math.radians(12), 0), tile_m=2.0)
    for pi in (-10.0, -5.0, 0.0, 5.0, 10.0):
        add_box(f"Bleacher_Post_{pi}", (0.20, 0.20, 4.3), (bl_x - 2.2, cy + pi, 2.15), mats["wood_dark"], col)
        add_box(f"Bleacher_FrontPost_{pi}", (0.16, 0.16, 3.8), (bl_x + 1.2, cy + pi, 1.90), mats["school_green"], col)
    for ti in range(4):
        add_box(f"Bleacher_Tier_{ti}", (0.85, 21.0, 0.36 + ti * 0.36), (bl_x + 0.9 - ti * 0.85, cy, (0.36 + ti * 0.36) * 0.5), mats["brick"] if ti % 2 == 0 else mats["wood_warm"], col, bevel=0.01)

    # Touchline Team Bench + Water Cooler + Kicked-Off Sandals on East side of track (X=-19.8)
    sb_x = cx + 15.2
    add_box("Stadium_BenchSeat", (0.55, 3.2, 0.08), (sb_x, cy - 2.0, 0.48), mats["wood_warm"], col, bevel=0.01)
    for ly in (-1.2, 1.2):
        add_box(f"Stadium_BenchLeg_{ly}", (0.48, 0.12, 0.46), (sb_x, cy - 2.0 + ly, 0.23), mats["wood_dark"], col)
    add_cyl("Stadium_WaterCooler", 0.16, 0.40, (sb_x, cy - 0.9, 0.72), mats["house_blue"], col, segs=14)
    add_box("Stadium_FlipFlop1", (0.12, 0.25, 0.025), (sb_x - 0.5, cy - 2.6, 0.014), mats["slate_blue"], col, rot=(0, 0, 0.3))
    add_box("Stadium_FlipFlop2", (0.12, 0.25, 0.025), (sb_x - 0.65, cy - 2.8, 0.014), mats["slate_blue"], col, rot=(0, 0, -0.2))


# ==============================================================================
# DISTRICT 3: BANYAN PLAY GROVE & TRADITIONAL MYANMAR GAMES PARK
# ==============================================================================
def build_district_3_banyan_games_grove(col_trees, col_games, mats):
    # Giant Ancient Banyan Tree at (X=+31.0, Y=-1.0)
    tx, ty = 31.0, -1.0
    add_cone("Banyan_Trunk", 1.55, 0.82, 3.8, (tx, ty, 1.9), mats["bark"], col_trees, segs=16)
    for ri in range(6):
        ang = ri * (2 * math.pi / 6) + 0.2
        add_cone(
            f"Banyan_Root_{ri}", 0.34, 0.10, 1.9,
            (tx + math.cos(ang) * 1.35, ty + math.sin(ang) * 1.35, 0.28),
            mats["bark"], col_trees,
            rot=(math.sin(ang) * 1.15, -math.cos(ang) * 1.15, 0),
            segs=8,
        )
    limbs = [
        ((-1.5, -0.6, 3.7), (0.35, -0.60, 0.4), 0.44, 3.4),
        ((1.4, 0.6, 3.8), (-0.30, 0.62, -0.2), 0.42, 3.2),
        ((-0.6, 1.4, 3.8), (-0.62, -0.25, 0.2), 0.38, 3.0),
        ((0.7, -1.4, 3.7), (0.68, 0.30, -0.3), 0.38, 3.0),
    ]
    for i, (off, rot, r, ln) in enumerate(limbs):
        add_cone(f"Banyan_Limb_{i}", r, r * 0.55, ln, (tx + off[0], ty + off[1], off[2]), mats["bark"], col_trees, rot=rot, segs=10)
    for i, (rx, ry, h) in enumerate([(-2.2, -1.1, 3.7), (1.9, 1.0, 3.6), (-1.2, 1.7, 3.5), (1.2, -1.8, 3.4)]):
        add_cyl(f"Banyan_AerialRoot_{i}", 0.055, h, (tx + rx, ty + ry, h * 0.5), mats["bark"], col_trees, segs=8)

    rng = random.Random(77)
    banyan_low, banyan_top = [], []
    for k in range(42):
        ang = rng.uniform(0, 2 * math.pi)
        dist = rng.uniform(0.0, 3.6)
        cz = rng.uniform(4.5, 7.6) - dist * 0.28
        rad = rng.uniform(0.85, 1.65)
        item = (math.cos(ang) * dist, math.sin(ang) * dist, cz, rad, (1.15, 1.15, 0.85))
        if cz > 5.8 or (math.cos(ang) < 0.0 and cz > 5.2):
            banyan_top.append(item)
        else:
            banyan_low.append(item)
    add_ghibli_cloud_canopy("Banyan_CanopyShade", banyan_low, mats["foliage_mid"], col_trees, origin=(tx, ty, 0.0))
    add_ghibli_cloud_canopy("Banyan_CanopySun", banyan_top, mats["foliage_lit"], col_trees, origin=(tx, ty, 0.0))

    # Hanging Tire Swing from West Limb
    swx, swy = tx - 2.6, ty - 1.0
    add_cyl("Swing_Rope", 0.025, 2.7, (swx, swy, 2.45), mats["rope"], col_trees, segs=8)
    add_cyl("Swing_Tire", 0.36, 0.20, (swx, swy, 0.98), mats["tire"], col_trees, rot=(0, math.radians(90), 0), segs=18)

    # 1) Full Htote See Toe (`ထုပ်စည်းတိုး`) Court at (X=16.5, Y=-3.0)
    hx, hy = 16.5, -3.0
    w, h = 5.4, 7.2
    for lname, lsz, lloc in [
        ("HST_Top", (w, 0.08, 0.012), (hx, hy + h * 0.5, 0.008)),
        ("HST_Bot", (w, 0.08, 0.012), (hx, hy - h * 0.5, 0.008)),
        ("HST_Mid1", (w, 0.08, 0.012), (hx, hy + h * 0.16, 0.008)),
        ("HST_Mid2", (w, 0.08, 0.012), (hx, hy - h * 0.16, 0.008)),
        ("HST_Left", (0.08, h, 0.012), (hx - w * 0.5, hy, 0.008)),
        ("HST_Right", (0.08, h, 0.012), (hx + w * 0.5, hy, 0.008)),
        ("HST_Spine", (0.08, h, 0.012), (hx, hy, 0.008)),
    ]:
        add_box(lname, lsz, lloc, mats["chalk"], col_games)
    add_sphere("Dodgeball_Red", 0.15, (hx - 3.2, hy - 2.0, 0.15), mats["house_red"], col_games, subdiv=2)

    # 2) Gaw Li (`ဂေါ်လီ`) Marbles Ring at (X=25.5, Y=-2.5)
    gx, gy = 25.5, -2.5
    bm = bmesh.new()
    segs = 36
    for i in range(segs):
        a = 2 * math.pi * i / segs
        bm.verts.new((0.95 * math.cos(a), 0.95 * math.sin(a), 0.010))
        bm.verts.new((1.00 * math.cos(a), 1.00 * math.sin(a), 0.010))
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
    for hi, (hx_o, hy_o) in enumerate([(-0.30, 0.12), (0.32, -0.18), (0.02, 0.42)]):
        add_cyl(f"GawLi_Hole_{hi}", 0.09, 0.010, (gx + hx_o, gy + hy_o, 0.005), mats["mud_dark"], col_games, segs=14)
    m_mats = [mats["marble_blue"], mats["marble_red"], mats["marble_green"], mats["gold"]]
    for mi, (mx, my) in enumerate([(-0.22, -0.28), (0.18, 0.08), (-0.06, 0.26), (0.42, 0.20), (-0.48, 0.06), (0.08, -0.46)]):
        add_sphere(f"GawLi_Marble_{mi}", 0.045, (gx + mx, gy + my, 0.045), m_mats[mi % 4], col_games, subdiv=2)

    # 3) Gyin (`ဂျင်`) Spinning Tops at (X=28.0, Y=-5.8)
    top_x, top_y = 28.0, -5.8
    for ti, (dx, dy, tilt) in enumerate([(0.0, 0.0, 14), (-0.30, 0.16, -18)]):
        add_cone(f"Gyin_Body_{ti}", 0.12, 0.015, 0.16, (top_x + dx, top_y + dy, 0.12), mats["wood_warm"], col_games, rot=(math.radians(tilt), 0, 0), segs=18)
        add_sphere(f"Gyin_Cap_{ti}", 0.12, (top_x + dx, top_y + dy - 0.015, 0.185), mats["house_red"] if ti == 0 else mats["house_blue"], col_games, scale=(1.0, 1.0, 0.42), subdiv=2)
        add_cone(f"Gyin_Tip_{ti}", 0.02, 0.002, 0.05, (top_x + dx, top_y + dy + 0.02, 0.032), mats["iron"], col_games, rot=(math.radians(tilt), 0, 0), segs=12)
    add_cyl("Gyin_RopeCoil", 0.15, 0.02, (top_x + 0.28, top_y + 0.10, 0.012), mats["rope"], col_games, segs=18)

    # 4) Red-Clay Shun Khwet Pauk (`ရွှံ့ခွက်ပေါက်`) Pit at (X=22.5, Y=-7.5)
    mx, my = 22.5, -7.5
    add_cyl("ShunPauk_RedClayPad", 1.25, 0.026, (mx, my, 0.013), mats["laterite_track"], col_games, segs=32)
    add_cone("ShunPauk_CupIntact", 0.19, 0.12, 0.16, (mx - 0.30, my + 0.18, 0.09), mats["red_clay_wet"], col_games, segs=20)
    add_cone("ShunPauk_CupPopped", 0.20, 0.14, 0.13, (mx + 0.28, my - 0.08, 0.08), mats["red_clay_wet"], col_games, segs=20)
    add_sphere("ShunPauk_ClayLump", 0.14, (mx + 0.04, my + 0.45, 0.11), mats["laterite_track"], col_games, scale=(1.2, 0.95, 0.8), subdiv=2)
    for si in range(12):
        ang = si * (2 * math.pi / 12)
        add_sphere(f"ShunPauk_Stone_{si}", 0.095, (mx + math.cos(ang) * 1.25, my + math.sin(ang) * 1.25, 0.048), mats["cobble"], col_games, scale=(1.2, 0.9, 0.65), subdiv=1)

    # 5) Wooden Seesaw & Golden Padauk Tree with Caught Kite (North-West Corner + Skyline Palms)
    add_cone("Seesaw_Pivot", 0.24, 0.14, 0.62, (35.5, -5.5, 0.31), mats["brick"], col_games, segs=8, smooth=False)
    add_box("Seesaw_Plank", (0.38, 3.4, 0.09), (35.5, -5.5, 0.65), mats["house_yellow"], col_games, rot=(math.radians(14), 0, 0), bevel=0.01)

    px, py = -20.5, 24.5
    add_cone("Padauk_Trunk", 0.72, 0.38, 3.8, (px, py, 1.9), mats["bark"], col_trees, segs=12)
    pad_puffs = [(math.cos(rng.uniform(0, 6.28)) * rng.uniform(0, 2.4), math.sin(rng.uniform(0, 6.28)) * rng.uniform(0, 2.4), rng.uniform(4.0, 6.2), rng.uniform(0.75, 1.3), (1.1, 1.1, 0.85)) for _ in range(24)]
    add_ghibli_cloud_canopy("Padauk_Canopy", pad_puffs, mats["foliage_lit"], col_trees, origin=(px, py, 0.0))
    for fi, (fx_o, fy_o, fz_o) in enumerate([(-0.9, -1.1, 4.8), (1.0, -0.8, 5.2), (0.2, 0.9, 5.6), (-1.2, 0.5, 4.9)]):
        add_sphere(f"Padauk_Blossom_{fi}", 0.65, (px + fx_o, py + fy_o, fz_o), mats["flower_gold"], col_trees, scale=(1.2, 1.1, 0.8), subdiv=2)
    add_box("CaughtKite_Body", (0.65, 0.65, 0.04), (px + 1.6, py - 1.5, 4.9), mats["bougainvillea"], col_trees, rot=(0.4, 0.3, math.radians(45)))

    # Tall Coconut Palms framing the School & Town Skyline
    for pi, (cx_p, cy_p, h, lean) in enumerate([
        (-24.0, 35.0, 9.8, 0.14), (-11.0, 37.5, 10.6, -0.10), (14.0, 36.5, 10.2, 0.12),
        (34.0, 18.0, 9.2, -0.12), (-46.0, -10.0, 9.0, 0.14), (26.0, -24.0, 8.8, -0.10),
    ]):
        add_cone(f"Palm_Trunk_{pi}", 0.32, 0.16, h, (cx_p, cy_p, h * 0.5), mats["bark"], col_trees, rot=(0, lean, 0), segs=10)
        tx_top = cx_p + math.sin(lean) * h * 0.48
        tz_top = h * 0.98
        for fi in range(7):
            ang = fi * (2 * math.pi / 7)
            add_cone(
                f"Palm_Frond_{pi}_{fi}", 0.58, 0.06, 3.2,
                (tx_top + math.cos(ang) * 1.25, cy_p + math.sin(ang) * 1.25, tz_top - 0.15),
                mats["foliage_lit"], col_trees,
                rot=(math.sin(ang) * 1.25, -math.cos(ang) * 1.25, ang),
                segs=6,
            )


# ==============================================================================
# DISTRICT 4: OUTSIDE THE GATES — MYANMAR TOWN STREET, TEASHOP & COMIC RENTAL
# ==============================================================================
def build_district_4_town_street(col_gate, col_town, mats):
    # Grand School Entrance Gatehouse & Perimeter Brick Wall at Y = -14.0
    gy = -14.0
    for side, px in (("L", -4.2), ("R", 4.2)):
        add_box(f"Gate_Pillar_{side}", (1.1, 1.1, 4.2), (px, gy, 2.1), mats["brick"], col_gate, bevel=0.03)
        add_box(f"Gate_Cap_{side}", (1.35, 1.35, 0.32), (px, gy, 4.32), mats["plaster"], col_gate, bevel=0.02)
        add_sphere(f"Gate_Lantern_{side}", 0.22, (px, gy, 4.68), mats["bulb_glow"], col_gate, subdiv=1)

    # Brick-and-cream perimeter fence enclosing the Campus from the Town Road
    add_box("CampusWall_West", (44.0, 0.45, 1.85), (-26.8, gy, 0.92), mats["plaster"], col_gate, tile_m=3.0)
    add_box("CampusWall_WestBase", (44.1, 0.50, 0.65), (-26.8, gy, 0.32), mats["brick"], col_gate, tile_m=2.0)
    add_box("CampusWall_East", (36.0, 0.45, 1.85), (22.8, gy, 0.92), mats["plaster"], col_gate, tile_m=3.0)
    add_box("CampusWall_EastBase", (36.1, 0.50, 0.65), (22.8, gy, 0.32), mats["brick"], col_gate, tile_m=2.0)

    add_box("Gate_Wing_L", (3.6, 0.12, 2.2), (-5.8, gy + 1.5, 1.12), mats["school_green"], col_gate, rot=(0, 0, math.radians(72)))
    add_box("Gate_Wing_R", (3.6, 0.12, 2.2), (5.8, gy + 1.5, 1.12), mats["school_green"], col_gate, rot=(0, 0, math.radians(-72)))

    for bi, (bx, by) in enumerate([(-12.0, gy + 0.3), (-24.0, gy + 0.3), (12.0, gy + 0.3), (26.0, gy + 0.3)]):
        add_sphere(f"WallBoug_Leaf_{bi}", 0.72, (bx, by, 1.85), mats["foliage_mid"], col_gate, scale=(1.5, 0.8, 0.75), subdiv=2)
        for fi, (ox, oz) in enumerate([(-0.35, 0.25), (0.25, 0.32), (0.0, 0.12)]):
            add_sphere(f"WallBoug_Fl_{bi}_{fi}", 0.32, (bx + ox, by - 0.1, 1.92 + oz), mats["bougainvillea"], col_gate, subdiv=1)

    # Paved Town Road (`Y=-20.5`) + Stone Sidewalks + Walkway linking School Gate to Town!
    add_box("TownRoad_Asphalt", (104.0, 8.2, 0.04), (0.0, -21.0, 0.005), mats["road_asphalt"], col_town, tile_m=4.0)
    add_box("TownSidewalk_N", (98.0, 2.8, 0.08), (-2.0, -15.6, 0.03), mats["cobble"], col_town, tile_m=2.5)
    add_box("TownSidewalk_S", (98.0, 3.2, 0.08), (-2.0, -26.5, 0.03), mats["cobble"], col_town, tile_m=2.5)

    # === 1. MONE ZAY TAN FOOD STALLS BY GATE (X=+8.5, Y=-11.8) ===
    for si, (sx, sy) in enumerate([(8.8, -11.5), (12.8, -11.5)]):
        add_box(f"MZT_Table_{si}", (2.8, 1.15, 0.09), (sx, sy, 0.82), mats["wood_warm"], col_town, bevel=0.01)
        add_box(f"MZT_Apron_{si}", (2.6, 0.98, 0.56), (sx, sy, 0.50), mats["house_blue"] if si == 0 else mats["house_orange"], col_town)
        for px in (-1.28, 1.28):
            for py in (-0.48, 0.48):
                add_cyl(f"MZT_Post_{si}_{px}_{py}", 0.04, 2.45, (sx + px, sy + py, 1.22), mats["wood_dark"], col_town, segs=10)
        add_box(f"MZT_Canopy_{si}", (3.2, 1.85, 0.08), (sx, sy, 2.48), mats["zinc_roof"], col_town, rot=(math.radians(-10), 0, 0), tile_m=1.5)
        add_sphere(f"MZT_Bulb_{si}", 0.09, (sx, sy - 0.15, 2.22), mats["bulb_glow"], col_town, subdiv=1)
        add_cyl(f"MZT_Pot_{si}", 0.28, 0.32, (sx - 0.72, sy, 1.00), mats["iron"], col_town, segs=16)
        add_cyl(f"MZT_Jar1_{si}", 0.15, 0.28, (sx + 0.15, sy + 0.08, 0.99), mats["terracotta"], col_town, segs=14)
        add_cyl(f"MZT_Jar2_{si}", 0.14, 0.28, (sx + 0.68, sy - 0.05, 0.99), mats["marble_red"], col_town, segs=14)
        for sti, stx in enumerate((-0.7, 0.5)):
            add_box(f"MZT_Stool_{si}_{sti}", (0.45, 0.30, 0.32), (sx + stx, sy - 1.15, 0.16), mats["wood_warm"], col_town)

    # === 2. TRADITIONAL `ပျဉ်ထောင်အိမ်` STREET TEASHOP (`ရွှေသဇင် လက်ဖက်ရည်ဆိုင်`) at (X=-9.0, Y=-31.5) FACING +Y ROAD ===
    tx, ty = -9.0, -31.5
    add_box("Teashop_Plinth", (10.5, 7.2, 0.24), (tx, ty, 0.12), mats["cobble"], col_town, tile_m=2.5)
    # Back & Side timber walls leaving North (+Y) storefront open!
    add_box("Teashop_BackWall", (9.8, 0.28, 3.6), (tx, ty - 2.9, 2.04), mats["teak_planks"], col_town, tile_m=2.5)
    add_box("Teashop_SideW", (0.28, 6.2, 3.6), (tx - 4.8, ty + 0.1, 2.04), mats["teak_planks"], col_town, tile_m=2.5)
    add_box("Teashop_SideE", (0.28, 6.2, 3.6), (tx + 4.8, ty + 0.1, 2.04), mats["teak_planks"], col_town, tile_m=2.5)
    add_box("Teashop_InteriorDark", (9.4, 0.2, 3.4), (tx, ty - 2.6, 1.94), mats["wood_dark"], col_town)
    add_box("Teashop_2F_Wall", (9.8, 6.2, 2.8), (tx, ty + 0.1, 5.2), mats["plaster"], col_town, tile_m=3.0)
    add_window_unit("Teashop_2F_WinL", (tx - 2.4, ty + 3.22, 5.1), math.radians(180), mats, col_town, has_flowerbox=True)
    add_window_unit("Teashop_2F_WinR", (tx + 2.4, ty + 3.22, 5.1), math.radians(180), mats, col_town, has_flowerbox=True)
    # Proper A-frame Gabled Roof (North pitch -18°, South pitch +18°) + Ridge!
    add_box("Teashop_RoofN", (11.2, 4.4, 0.14), (tx, ty + 2.0, 7.1), mats["zinc_roof"], col_town, rot=(math.radians(-18), 0, 0), tile_m=2.0)
    add_box("Teashop_RoofS", (11.2, 4.4, 0.14), (tx, ty - 1.8, 7.1), mats["zinc_roof"], col_town, rot=(math.radians(18), 0, 0), tile_m=2.0)
    add_box("Teashop_Ridge", (11.3, 0.34, 0.18), (tx, ty + 0.1, 7.78), mats["roof_dark"], col_town)

    # Street-side veranda zinc awning extending North (+Y) over sidewalk!
    add_box("Teashop_Awning", (10.6, 3.4, 0.10), (tx, ty + 4.5, 3.25), mats["zinc_roof"], col_town, rot=(math.radians(-12), 0, 0), tile_m=1.8)
    for apx in (-4.8, -1.6, 1.6, 4.8):
        add_cyl(f"Teashop_Post_{apx}", 0.08, 2.95, (tx + apx, ty + 5.8, 1.52), mats["wood_dark"], col_town, segs=10)
    # Burmese Teashop Signboard facing North (+Y toward road)
    add_sign_panel("Sign_Teashop", 5.8, 1.45, (tx, ty + 5.95, 3.85), (0, 0, math.radians(180)), mats["sign_teashop"], col_town, frame_mat=mats["wood_dark"])
    # Open Tea Brewing Counter + Stacked Milk Cans + Aluminum Kettle + 4 Low Tea Table Sets!
    add_box("Teashop_Counter", (3.8, 0.90, 0.95), (tx - 2.4, ty + 2.6, 0.72), mats["wood_warm"], col_town, bevel=0.01)
    add_cyl("Teashop_Kettle", 0.22, 0.34, (tx - 3.2, ty + 2.6, 1.38), mats["iron"], col_town, segs=14)
    for ci in range(4):
        add_cyl(f"Teashop_MilkCan_{ci}", 0.07, 0.14, (tx - 1.8 + ci * 0.16, ty + 2.6, 1.28), mats["chalk"], col_town, segs=12)
    add_sphere("Teashop_Lamp", 0.10, (tx, ty + 4.4, 2.85), mats["bulb_glow"], col_town, subdiv=1)
    for ti, (tbx, tby) in enumerate([(tx + 0.6, ty + 3.6), (tx + 3.2, ty + 3.6), (tx + 0.6, ty + 5.1), (tx + 3.2, ty + 5.1)]):
        add_box(f"TeaTable_{ti}", (0.85, 0.85, 0.05), (tbx, tby, 0.52), mats["wood_warm"], col_town)
        add_cyl(f"TeaTableLeg_{ti}", 0.06, 0.48, (tbx, tby, 0.26), mats["wood_dark"], col_town, segs=8)
        for sx_o, sy_o in ((-0.55, 0), (0.55, 0), (0, -0.55), (0, 0.55)):
            add_box(f"TeaStool_{ti}_{sx_o}_{sy_o}", (0.28, 0.28, 0.32), (tbx + sx_o, tby + sy_o, 0.18), mats["house_red"] if ti % 2 == 0 else mats["house_blue"], col_town)

    # === 3. NEIGHBORHOOD COMIC RENTAL SHOP (`မိုးသောက်ပန်း စာအုပ်အငှားဆိုင်`) at (X=+5.5, Y=-31.5) FACING +Y ROAD ===
    cx_s, cy_s = 5.5, -31.5
    add_box("ComicShop_Plinth", (8.8, 7.0, 0.24), (cx_s, cy_s, 0.12), mats["cobble"], col_town, tile_m=2.5)
    add_box("ComicShop_BackWall", (8.2, 0.28, 3.6), (cx_s, cy_s - 2.9, 2.04), mats["teak_planks"], col_town, tile_m=2.5)
    add_box("ComicShop_SideW", (0.28, 6.0, 3.6), (cx_s - 4.0, cy_s + 0.1, 2.04), mats["teak_planks"], col_town, tile_m=2.5)
    add_box("ComicShop_SideE", (0.28, 6.0, 3.6), (cx_s + 4.0, cy_s + 0.1, 2.04), mats["teak_planks"], col_town, tile_m=2.5)
    # Proper A-frame Roof + Ridge
    add_box("ComicShop_RoofN", (9.4, 4.2, 0.14), (cx_s, cy_s + 1.9, 4.45), mats["zinc_roof"], col_town, rot=(math.radians(-16), 0, 0), tile_m=2.0)
    add_box("ComicShop_RoofS", (9.4, 4.2, 0.14), (cx_s, cy_s - 1.7, 4.45), mats["zinc_roof"], col_town, rot=(math.radians(16), 0, 0), tile_m=2.0)
    add_box("ComicShop_Ridge", (9.5, 0.32, 0.16), (cx_s, cy_s + 0.1, 5.05), mats["roof_dark"], col_town)
    add_box("ComicShop_Awning", (8.6, 2.8, 0.08), (cx_s, cy_s + 4.0, 3.05), mats["house_blue"], col_town, rot=(math.radians(-14), 0, 0))
    add_sign_panel("Sign_ComicShop", 5.8, 1.45, (cx_s, cy_s + 5.2, 3.65), (0, 0, math.radians(180)), mats["sign_comicshop"], col_town, frame_mat=mats["wood_dark"])
    # Open Bookcase Panels facing +Y Street packed with colorful comic spines!
    for ki, kx in enumerate((-2.2, 0.0, 2.2)):
        add_sign_panel(f"ComicShelf_{ki}", 1.9, 2.2, (cx_s + kx, cy_s + 2.2, 1.45), (0, 0, math.radians(180)), mats["comic_shelf"], col_town, frame_mat=mats["wood_dark"])
    add_box("ComicShop_LedgerDesk", (1.8, 0.70, 0.85), (cx_s - 2.6, cy_s + 3.6, 0.62), mats["wood_warm"], col_town)

    # === 4. TWO-STORY WOODEN NEIGHBORHOOD HOUSES (`ပျဉ်ထောင်အိမ်`) FACING +Y ROAD ===
    for hi, (hx, hy, hm_top) in enumerate([(-23.0, -32.0, mats["school_green"]), (18.5, -32.0, mats["plaster"]), (31.0, -32.0, mats["house_yellow"])]):
        add_box(f"House_{hi}_Plinth", (8.4, 6.8, 0.35), (hx, hy, 0.18), mats["brick"], col_town)
        add_box(f"House_{hi}_GF", (7.8, 6.0, 3.2), (hx, hy, 1.95), mats["teak_planks"], col_town, tile_m=2.5)
        add_box(f"House_{hi}_2F", (8.2, 6.4, 2.8), (hx, hy, 4.95), hm_top, col_town, tile_m=3.0)
        add_box(f"House_{hi}_RoofN", (9.2, 4.2, 0.14), (hx, hy + 1.8, 6.8), mats["zinc_roof"], col_town, rot=(math.radians(-18), 0, 0), tile_m=2.0)
        add_box(f"House_{hi}_RoofS", (9.2, 4.2, 0.14), (hx, hy - 1.8, 6.8), mats["zinc_roof"], col_town, rot=(math.radians(18), 0, 0), tile_m=2.0)
        add_box(f"House_{hi}_Ridge", (9.3, 0.32, 0.16), (hx, hy, 7.45), mats["roof_dark"], col_town)
        add_box(f"House_{hi}_Door", (1.15, 0.10, 2.15), (hx, hy + 3.02, 1.42), mats["school_green"], col_town)
        add_window_unit(f"House_{hi}_WinGF", (hx - 2.1, hy + 3.04, 2.0), math.radians(180), mats, col_town, has_flowerbox=True)
        add_window_unit(f"House_{hi}_Win2F", (hx, hy + 3.24, 4.8), math.radians(180), mats, col_town, has_flowerbox=True)

    # === 5. SHIMMERING CREEK, STONE BRIDGE & PAPER BOATS (East Edge X=+41.5) ===
    add_box("Town_CreekWater", (6.8, 86.0, 0.04), (43.5, 0.0, -0.04), mats["puddle"], col_town)
    add_box("Town_StoneBridge", (8.6, 8.8, 0.45), (43.5, -21.0, 0.25), mats["cobble"], col_town, bevel=0.05, tile_m=2.0)
    for bside in (-4.1, 4.1):
        add_box(f"Bridge_Parapet_{bside}", (8.6, 0.35, 0.95), (43.5, -21.0 + bside, 0.85), mats["brick"], col_town, tile_m=2.0)
    # 3 Paper Boats (`စက္ကူလှေ`) floating on creek!
    for pbi, pby in enumerate((-15.0, -18.5, -25.0)):
        add_cone(f"PaperBoat_{pbi}", 0.28, 0.05, 0.22, (42.8 + (pbi % 2) * 1.1, pby, 0.08), mats["chalk"], col_town, rot=(math.radians(180), 0, 0.3 * pbi), segs=4, smooth=False)

    # === 6. WOODEN UTILITY POLES & OVERHEAD WIRES ALONG TOWN STREET ===
    pole_xs = [-42.0, -28.0, -14.0, 0.0, 14.0, 28.0, 38.0]
    for p_i, ux in enumerate(pole_xs):
        add_cyl(f"UtilPole_{p_i}", 0.12, 6.8, (ux, -16.8, 3.4), mats["wood_dark"], col_town, segs=8)
        add_box(f"UtilArm_{p_i}", (0.12, 1.1, 0.12), (ux, -16.8, 6.4), mats["wood_warm"], col_town)
    for p_i in range(len(pole_xs) - 1):
        x0, x1 = pole_xs[p_i], pole_xs[p_i + 1]
        for wy_o in (-0.38, 0.38):
            add_cyl(f"PowerWire_{p_i}_{wy_o}", 0.016, x1 - x0, ((x0 + x1) * 0.5, -16.8 + wy_o, 6.32), mats["tire"], col_town, rot=(0, math.radians(90), 0), segs=6)


# ==============================================================================
# ATMOSPHERE, FLOATING PETALS & SCHOOLMATES ACROSS ALL 4 DISTRICTS
# ==============================================================================
def build_npcs_and_atmosphere(col_atmos, mats):
    rng = random.Random(2026)
    for i in range(28):
        mx = rng.uniform(-38.0, 32.0)
        my = rng.uniform(-24.0, 18.0)
        mz = rng.uniform(1.4, 4.2)
        add_box(f"PadaukPetal_{i}", (0.05, 0.03, 0.008), (mx, my, mz), mats["flower_gold"], col_atmos, rot=(rng.uniform(0, 3), rng.uniform(0, 3), rng.uniform(0, 3)))

    def add_student_npc(name, pos, yaw_deg, shirt_mat, longyi_mat, cap_mat=None):
        x, y, z = pos
        rm = Matrix.Rotation(math.radians(yaw_deg), 3, 'Z')
        def p(dx, dy, dz):
            v = rm @ Vector((dx, dy, dz))
            return (x + v.x, y + v.y, z + v.z)
        for sgn in (-1, 1):
            add_cyl(f"{name}_Leg_{sgn}", 0.038, 0.34, p(sgn * 0.08, 0, 0.17), mats["skin_npc"], col_atmos, segs=10)
            add_box(f"{name}_Shoe_{sgn}", (0.085, 0.18, 0.026), p(sgn * 0.08, -0.04, 0.014), mats["slate_blue"], col_atmos, rot=(0, 0, math.radians(yaw_deg)), bevel=0.006)
        add_cone(f"{name}_Longyi", 0.175, 0.145, 0.40, p(0, 0, 0.43), longyi_mat, col_atmos, segs=18)
        add_cyl(f"{name}_Shirt", 0.14, 0.31, p(0, 0, 0.74), shirt_mat, col_atmos, segs=16)
        for sgn in (-1, 1):
            add_cyl(f"{name}_Arm_{sgn}", 0.036, 0.30, p(sgn * 0.175, -0.04, 0.70), mats["skin_npc"], col_atmos, rot=(math.radians(18), math.radians(sgn * 14), math.radians(yaw_deg)), segs=10)
        add_sphere(f"{name}_Head", 0.16, p(0, 0, 1.06), mats["skin_npc"], col_atmos, subdiv=2)
        add_sphere(f"{name}_Hair", 0.166, p(0, 0.01, 1.10), mats["tire"], col_atmos, scale=(1.04, 1.02, 0.92), subdiv=2)
        if cap_mat is not None:
            add_sphere(f"{name}_Cap", 0.174, p(0, -0.01, 1.14), cap_mat, col_atmos, scale=(1.05, 1.12, 0.65), subdiv=2)

    # NPCs bringing all 4 districts to life!
    add_student_npc("NPC_QuadStudent1", (-3.4, 13.0, 0.0), -30.0, mats["chalk"], mats["pahso_plaid"])
    add_student_npc("NPC_2F_BalconyKid", (-6.2, 22.8, 4.20), 10.0, mats["chalk"], mats["school_green"])
    add_student_npc("NPC_FootballStriker", (-33.0, 4.0, 0.0), -90.0, mats["house_yellow"], mats["school_green"], cap_mat=mats["house_blue"])
    add_student_npc("NPC_FootballKeeper", (-34.5, 17.8, 0.0), 180.0, mats["house_red"], mats["school_green"])
    add_student_npc("NPC_MarblesPlayer", (26.5, -1.8, 0.0), -125.0, mats["chalk"], mats["pahso_plaid"])
    add_student_npc("NPC_TeashopPatron", (-8.0, -26.8, 0.24), 175.0, mats["house_orange"], mats["pahso_plaid"])
    add_student_npc("NPC_ComicReader", (5.5, -27.2, 0.24), 175.0, mats["chalk"], mats["school_green"], cap_mat=mats["house_red"])

    # Sleepy Schoolyard Puppy beside Main School Steps
    px, py = 4.2, 20.8
    add_sphere("Puppy_Body", 0.20, (px, py, 0.14), mats["puppy_gold"], col_atmos, scale=(1.28, 0.96, 0.72), subdiv=2)
    add_sphere("Puppy_Head", 0.13, (px - 0.18, py - 0.05, 0.19), mats["puppy_gold"], col_atmos, subdiv=2)
    for es, ey_o in (("L", 0.09), ("R", -0.09)):
        add_sphere(f"Puppy_Ear_{es}", 0.05, (px - 0.19, py - 0.05 + ey_o, 0.23), mats["wood_dark"], col_atmos, scale=(0.8, 0.5, 1.45), subdiv=1)


# ==============================================================================
# CRISP, CLEAR GOLDEN-HOUR LIGHTING & CLEAN COMPOSITOR (ZERO MUDDY GRAIN!)
# ==============================================================================
def setup_clean_storybook_lighting_and_cameras(col):
    scene = bpy.context.scene
    for eng in ("BLENDER_EEVEE", "CYCLES"):
        try:
            scene.render.engine = eng
            break
        except TypeError:
            pass
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.frame_start = 1
    scene.frame_end = 128
    scene.render.fps = 24

    world = bpy.data.worlds.new("MyanmarCrispGoldenSky")
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (1.00, 0.80, 0.52, 1.0)
    el1 = ramp.color_ramp.elements.new(0.12)
    el1.color = (0.64, 0.85, 0.94, 1.0)
    ramp.color_ramp.elements[-1].position = 0.45
    ramp.color_ramp.elements[-1].color = (0.20, 0.52, 0.92, 1.0)
    bg.inputs["Strength"].default_value = 0.92
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    scene.world = world

    try:
        scene.view_settings.view_transform = 'AgX'
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass
    scene.view_settings.exposure = 0.0

    # 1. Warm Golden-Hour Sun casting crisp long afternoon shadows
    sun_d = bpy.data.lights.new("GoldenHourSun", type='SUN')
    sun_d.energy = 3.6
    sun_d.color = (1.0, 0.85, 0.58)
    sun_d.angle = math.radians(1.8)
    sun_o = bpy.data.objects.new("GoldenHourSun", sun_d)
    sun_o.location = (-20.0, -20.0, 20.0)
    sun_o.rotation_euler = (math.radians(52), math.radians(-16), math.radians(-36))
    link_obj(sun_o, col)

    # 2. Cool Sky-Blue Fill Bounce
    fill_d = bpy.data.lights.new("SkyBlueFill", type='AREA')
    fill_d.energy = 140.0
    fill_d.size = 45.0
    fill_d.color = (0.46, 0.76, 1.0)
    fill_o = bpy.data.objects.new("SkyBlueFill", fill_d)
    fill_o.location = (20.0, -15.0, 18.0)
    fill_o.rotation_euler = (math.radians(60), 0.0, math.radians(40))
    link_obj(fill_o, col)

    # Helper to spawn cleanly aimed cameras across all 4 districts!
    def add_cam(name, loc, target, lens=24.0):
        cd = bpy.data.cameras.new(name)
        cd.lens = lens
        cd.clip_end = 250.0
        co = bpy.data.objects.new(name, cd)
        co.location = loc
        direction = Vector(target) - Vector(loc)
        co.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
        link_obj(co, col)
        return co

    # Main Hero Camera framing the 2-Story School Quad, Green Stadium edge & walking Hero!
    main_cam = add_cam("MainCamera", (-12.5, -16.5, 7.2), (-2.0, 12.5, 2.2), lens=21.0)
    add_cam("Cam_AerialCampus", (-28.0, -48.0, 34.0), (-2.0, 2.0, 1.0), lens=24.0)
    add_cam("Cam_FootballStadium", (-21.0, -14.0, 6.2), (-36.0, 5.0, 0.8), lens=22.0)
    add_cam("Cam_TownTeashop", (-13.5, -17.5, 3.3), (-2.0, -29.5, 2.2), lens=21.0)
    scene.camera = main_cam

    # === RAZOR-SHARP COMPOSITOR (`NostalgicStorybookFilm`): Warm Glow + Subtle 0.045 Film Warmth ===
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

    glare = ng.nodes.new("CompositorNodeGlare")
    glare.inputs["Type"].default_value = "Fog Glow"
    glare.inputs["Threshold"].default_value = 0.95
    glare.inputs["Strength"].default_value = 0.16
    glare.inputs["Size"].default_value = 0.55

    cb = ng.nodes.new("CompositorNodeColorBalance")
    sock_in(cb, "Lift", "RGBA").default_value = (0.98, 0.99, 1.02, 1.0)
    sock_in(cb, "Gamma", "RGBA").default_value = (1.02, 1.00, 0.97, 1.0)
    sock_in(cb, "Gain", "RGBA").default_value = (1.06, 1.01, 0.93, 1.0)

    # ULTRA-SUBTLE clean film grain (0.045 instead of 0.45!) so every detail stays crystal sharp!
    grain_noise = ng.nodes.new("ShaderNodeTexNoise")
    grain_noise.noise_dimensions = '4D'
    grain_noise.inputs["Scale"].default_value = 460.0
    grain_noise.inputs["Detail"].default_value = 4.0
    drv = grain_noise.inputs["W"].driver_add("default_value").driver
    drv.expression = "frame * 0.37"

    grain_ramp = ng.nodes.new("ShaderNodeValToRGB")
    grain_ramp.color_ramp.elements[0].position = 0.46
    grain_ramp.color_ramp.elements[0].color = (0.35, 0.33, 0.30, 1.0)
    grain_ramp.color_ramp.elements[1].position = 0.54
    grain_ramp.color_ramp.elements[1].color = (0.68, 0.65, 0.60, 1.0)

    mix_grain = ng.nodes.new("ShaderNodeMix")
    mix_grain.data_type = 'RGBA'
    mix_grain.blend_type = 'SOFT_LIGHT'
    mix_grain.clamp_result = True
    sock_in(mix_grain, "Factor", "VALUE").default_value = 0.06

    ng.links.new(sock_out(rl, "Image", "RGBA"), sock_in(glare, "Image", "RGBA"))
    ng.links.new(sock_out(glare, "Image", "RGBA"), sock_in(cb, "Image", "RGBA"))
    ng.links.new(sock_out(grain_noise, "Factor", "VALUE"), grain_ramp.inputs[0])
    ng.links.new(sock_out(cb, "Image", "RGBA"), sock_in(mix_grain, "A", "RGBA"))
    ng.links.new(sock_out(grain_ramp, "Color", "RGBA"), sock_in(mix_grain, "B", "RGBA"))
    ng.links.new(sock_out(mix_grain, "Result", "RGBA"), out_n.inputs[0])

    for area in bpy.context.screen.areas:
        if area.type == 'VIEW_3D':
            area.spaces.active.shading.use_compositor = 'ALWAYS'


def build_base_terrain(col, mats):
    # Vast 120m x 100m Playable Open World Ground
    add_box("OpenWorld_GroundEarth", (120.0, 100.0, 0.20), (-2.0, 2.0, -0.10), mats["courtyard_earth"], col, tile_m=4.0)
    # Lush outer lawns framing North, West & East edges
    add_box("OpenWorld_NorthLawn", (130.0, 22.0, 0.14), (-2.0, 46.0, -0.04), mats["emerald_turf"], col, tile_m=4.5)
    add_box("OpenWorld_WestLawn", (22.0, 110.0, 0.14), (-62.0, 2.0, -0.04), mats["emerald_turf"], col, tile_m=4.5)
    # Cobble connecting paths linking Quad -> Gate -> Town, Quad -> Stadium, Quad -> Banyan Grove!
    add_box("Path_GateToQuad", (5.4, 24.0, 0.02), (0.0, -2.0, 0.008), mats["cobble"], col, tile_m=2.5)
    add_box("Path_QuadToStadium", (16.0, 4.2, 0.02), (-10.0, 8.0, 0.008), mats["cobble"], col, tile_m=2.5)
    add_box("Path_QuadToBanyan", (14.0, 3.8, 0.02), (16.0, 2.0, 0.008), mats["cobble"], col, tile_m=2.5)


def build_myanmar_world():
    clear_scene()
    col_light = get_or_create_collection("Lighting_Camera")
    col_ground = get_or_create_collection("World_Ground")
    col_school = get_or_create_collection("World_District1_School")
    col_field = get_or_create_collection("World_District2_FootballStadium")
    col_trees = get_or_create_collection("World_Trees")
    col_games = get_or_create_collection("World_District3_BanyanGrove")
    col_gate = get_or_create_collection("World_GateFence")
    col_town = get_or_create_collection("World_District4_TownStreet")
    col_atmos = get_or_create_collection("World_NPCsAndAtmosphere")

    mats = {
        # Crisp Painted 2D Texture Materials
        "brick": make_tex_mat("Tex_BrickColonial", "brick_colonial.png", roughness=0.84),
        "plaster": make_tex_mat("Tex_PlasterCream", "plaster_cream.png", roughness=0.82),
        "teak_planks": make_tex_mat("Tex_TeakPlanks", "teak_planks.png", roughness=0.76),
        "zinc_roof": make_tex_mat("Tex_CorrugatedZinc", "corrugated_zinc.png", roughness=0.56, metallic=0.16),
        "emerald_turf": make_tex_mat("Tex_EmeraldTurf", "emerald_turf.png", roughness=0.88),
        "laterite_track": make_tex_mat("Tex_LateriteTrack", "laterite_track.png", roughness=0.86),
        "courtyard_earth": make_tex_mat("Tex_CourtyardEarth", "courtyard_earth.png", roughness=0.90),
        "road_asphalt": make_tex_mat("Tex_RoadAsphalt", "road_asphalt.png", roughness=0.90),
        "cobble": make_tex_mat("Tex_CobbleWalkway", "cobble_walkway.png", roughness=0.84),
        "pahso_plaid": make_tex_mat("Tex_PahsoPlaid", "pahso_plaid.png", roughness=0.80, ao_darken=0.1),
        "comic_shelf": make_tex_mat("Tex_ComicShelf", "comic_shelf.png", roughness=0.72, ao_darken=0.1),
        "sign_school": make_tex_mat("Sign_School", "sign_school.png", roughness=0.55, ao_darken=0.0),
        "sign_teashop": make_tex_mat("Sign_Teashop", "sign_teashop.png", roughness=0.55, ao_darken=0.0),
        "sign_comicshop": make_tex_mat("Sign_ComicShop", "sign_comicshop.png", roughness=0.55, ao_darken=0.0),
        "sign_chalkboard": make_tex_mat("Sign_Chalkboard", "sign_chalkboard.png", roughness=0.85, ao_darken=0.0),

        # Ghibli Foliage & Clean Storybook Accents
        "foliage_mid": make_ghibli_foliage_mat("Foliage_EmeraldShade", (0.06, 0.25, 0.14), (0.16, 0.50, 0.20), (0.38, 0.68, 0.20)),
        "foliage_lit": make_ghibli_foliage_mat("Foliage_SunlitCanopy", (0.08, 0.30, 0.15), (0.22, 0.58, 0.22), (0.50, 0.78, 0.20)),
        "school_green": make_clean_mat("School_SageGreen", (0.14, 0.43, 0.26), roughness=0.66),
        "wood_dark": make_clean_mat("Teak_Dark", (0.24, 0.13, 0.07), roughness=0.76),
        "wood_warm": make_clean_mat("Teak_Warm", (0.56, 0.33, 0.15), roughness=0.72),
        "roof_dark": make_clean_mat("Roof_DarkCap", (0.48, 0.16, 0.12), roughness=0.60, metallic=0.18),
        "bark": make_clean_mat("Banyan_Bark", (0.33, 0.22, 0.14), roughness=0.92),
        "chalk": make_clean_mat("Chalk_White", (0.97, 0.95, 0.90), roughness=0.94),
        "mud_dark": make_clean_mat("Mud_Dark", (0.30, 0.18, 0.10), roughness=0.88),
        "red_clay_wet": make_clean_mat("RedClay_Wet", (0.58, 0.18, 0.09), roughness=0.26, coat=0.45),
        "terracotta": make_clean_mat("Clay_Pot", (0.74, 0.34, 0.19), roughness=0.70),
        "puddle": make_clean_mat("Stream_Puddle", (0.20, 0.34, 0.44), roughness=0.04, coat=1.0),
        "glass": make_clean_mat("Window_Glass", (0.14, 0.30, 0.42), roughness=0.06, coat=0.92),
        "gold": make_clean_mat("Brass_Gold", (0.88, 0.64, 0.16), roughness=0.28, metallic=0.80),
        "iron": make_clean_mat("Iron_Metal", (0.26, 0.29, 0.34), roughness=0.42, metallic=0.85),
        "rope": make_clean_mat("Cotton_Rope", (0.90, 0.84, 0.68), roughness=0.92),
        "slate_blue": make_clean_mat("Slate_Blue", (0.24, 0.48, 0.70), roughness=0.58),
        "tire": make_clean_mat("Rubber_Tire", (0.09, 0.09, 0.10), roughness=0.82),
        "flower_gold": make_clean_mat("Padauk_Gold", (0.96, 0.74, 0.14), roughness=0.65),
        "bougainvillea": make_clean_mat("Bougainvillea_Pink", (0.90, 0.18, 0.48), roughness=0.65),
        "marble_blue": make_clean_mat("Marble_Blue", (0.18, 0.54, 0.92), roughness=0.08, coat=0.9),
        "marble_red": make_clean_mat("Marble_Red", (0.90, 0.22, 0.20), roughness=0.10, coat=0.85),
        "marble_green": make_clean_mat("Marble_Green", (0.14, 0.74, 0.36), roughness=0.08, coat=0.9),
        "bulb_glow": make_clean_mat("Tungsten_Bulb", (1.0, 0.88, 0.56), roughness=0.2, emission=(1.0, 0.78, 0.34), emission_strength=6.0),
        "puppy_gold": make_clean_mat("Puppy_Gold", (0.80, 0.50, 0.22), roughness=0.76),
        "skin_npc": make_clean_mat("NPC_Skin", (0.86, 0.62, 0.45), roughness=0.62),
        "house_orange": make_clean_mat("House_Anawrahta", (0.94, 0.44, 0.14), roughness=0.62),
        "house_yellow": make_clean_mat("House_Kyansittha", (0.96, 0.74, 0.16), roughness=0.62),
        "house_green": make_clean_mat("House_Bayinnaung", (0.16, 0.64, 0.32), roughness=0.62),
        "house_red": make_clean_mat("House_Alaungpaya", (0.86, 0.22, 0.20), roughness=0.62),
        "house_blue": make_clean_mat("House_Bandula", (0.22, 0.48, 0.80), roughness=0.62),
    }

    setup_clean_storybook_lighting_and_cameras(col_light)
    build_base_terrain(col_ground, mats)
    build_district_1_heritage_school(col_school, mats)
    build_district_2_football_stadium(col_field, mats)
    build_district_3_banyan_games_grove(col_trees, col_games, mats)
    build_district_4_town_street(col_gate, col_town, mats)
    build_npcs_and_atmosphere(col_atmos, mats)
    print("Bully-scale 110m x 92m Myanmar school, football stadium & town built cleanly!")


if __name__ == "__main__":
    build_myanmar_world()
