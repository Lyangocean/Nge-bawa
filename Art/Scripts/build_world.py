"""Builds the Style-4 Sun-Baked Tactile 3D Feature-Film (Pixar Luca / Stand By Me
Doraemon) Bully-scale (~110m x 92m) 4-district Myanmar High School & Neighborhood
Open World: full 1024px Albedo+Normal+Roughness PBR materials, alpha-cutout leafy
trees & bougainvillea sprigs, true curved colonial brick-trimmed arches, open
louvered classroom interiors, bamboo-and-brick perimeter fence, vintage spoked
bicycles, glass candy jars & hanging snacks, string-lit teashop, crouched Gaw Li
kids, and golden-hour ACES/AgX lighting."""

import math
import os
import random
import bpy
import bmesh
from mathutils import Matrix, Vector

def _find_project_root():
    """Locate the repo root (the folder holding Art/Textures) on any OS.

    Works from the command line (--python), Blender's Text Editor and the
    Blender MCP, where __file__ may be missing or only a text-block name.
    Override with the NGE_BAWA_ROOT environment variable if needed.
    """
    candidates = [os.environ.get("NGE_BAWA_ROOT", "")]
    if "__file__" in globals():
        candidates.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    if bpy.data.filepath:  # e.g. <root>/Art/Blender/myanmar_schoolyard_world.blend
        candidates.append(os.path.join(os.path.dirname(bpy.data.filepath), "..", ".."))
    for c in candidates:
        if c and os.path.isdir(os.path.join(c, "Art", "Textures")):
            return os.path.abspath(c)
    raise RuntimeError("Project root not found: open Art/Blender/myanmar_schoolyard_world.blend or set NGE_BAWA_ROOT")


ROOT = _find_project_root()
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


def make_pbr_tex_mat(
    name,
    stem,
    roughness=0.78,
    metallic=0.0,
    coat=0.0,
    tint=None,
    normal_strength=1.0,
    ao_darken=0.0,
):
    """Creates a full glTF-ready PBR material using Albedo + Normal + Roughness maps."""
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

    albedo_path = os.path.join(TEX_DIR, f"{stem}.png")
    img = bpy.data.images.load(albedo_path, check_existing=True)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.projection = "FLAT"
    tex.extension = "REPEAT"

    base_out = tex.outputs["Color"]
    if tint is not None:
        mix_t = nt.nodes.new("ShaderNodeMix")
        mix_t.data_type = "RGBA"
        mix_t.blend_type = "MULTIPLY"
        mix_t.inputs["Factor"].default_value = 0.45
        nt.links.new(base_out, mix_t.inputs[6])
        mix_t.inputs[7].default_value = (*tint, 1.0)
        base_out = mix_t.outputs[2]

    if ao_darken > 0.01:
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 4
        ao.inputs["Distance"].default_value = 0.55
        nt.links.new(base_out, ao.inputs["Color"])
        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.inputs["Factor"].default_value = ao_darken
        nt.links.new(base_out, mix_ao.inputs[6])
        nt.links.new(ao.outputs["AO"], mix_ao.inputs[7])
        nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])
    else:
        nt.links.new(base_out, bsdf.inputs["Base Color"])

    norm_path = os.path.join(TEX_DIR, f"{stem}_n.png")
    if os.path.exists(norm_path):
        n_img = bpy.data.images.load(norm_path, check_existing=True)
        n_img.colorspace_settings.name = "Non-Color"
        n_tex = nt.nodes.new("ShaderNodeTexImage")
        n_tex.image = n_img
        n_tex.projection = "FLAT"
        n_tex.extension = "REPEAT"
        nmap = nt.nodes.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = normal_strength
        nt.links.new(n_tex.outputs["Color"], nmap.inputs["Color"])
        nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    rough_path = os.path.join(TEX_DIR, f"{stem}_r.png")
    if os.path.exists(rough_path):
        r_img = bpy.data.images.load(rough_path, check_existing=True)
        r_img.colorspace_settings.name = "Non-Color"
        r_tex = nt.nodes.new("ShaderNodeTexImage")
        r_tex.image = r_img
        r_tex.projection = "FLAT"
        r_tex.extension = "REPEAT"
        nt.links.new(r_tex.outputs["Color"], bsdf.inputs["Roughness"])

    mat.diffuse_color = (*tint, 1.0) if tint else (0.82, 0.80, 0.76, 1.0)
    return mat


def make_alpha_card_mat(name, filename, tint=None, roughness=0.62, subsurface=0.22):
    """Creates a crisp Alpha-Clip Principled BSDF cutout material (EEVEE + glTF MASK)."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    mat.blend_method = "CLIP"
    if hasattr(mat, "alpha_threshold"):
        mat.alpha_threshold = 0.45
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = roughness
    if "Subsurface Weight" in bsdf.inputs and subsurface > 0.0:
        bsdf.inputs["Subsurface Weight"].default_value = subsurface
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.04

    img = bpy.data.images.load(os.path.join(TEX_DIR, filename), check_existing=True)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.projection = "FLAT"
    tex.extension = "EXTEND"

    col_out = tex.outputs["Color"]
    if tint is not None:
        mix_t = nt.nodes.new("ShaderNodeMix")
        mix_t.data_type = "RGBA"
        mix_t.blend_type = "MULTIPLY"
        mix_t.inputs["Factor"].default_value = 0.35
        nt.links.new(col_out, mix_t.inputs[6])
        mix_t.inputs[7].default_value = (*tint, 1.0)
        col_out = mix_t.outputs[2]

    nt.links.new(col_out, bsdf.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    mat.diffuse_color = (*tint, 1.0) if tint else (0.28, 0.56, 0.24, 1.0)
    return mat


def make_clean_mat(
    name,
    color,
    roughness=0.68,
    metallic=0.0,
    coat=0.0,
    subsurface=0.0,
    alpha=1.0,
    emission=None,
    emission_strength=0.0,
):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if alpha < 0.99:
        mat.blend_method = "BLEND"
        bsdf.inputs["Alpha"].default_value = alpha
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Subsurface Weight" in bsdf.inputs and subsurface > 0.0:
        bsdf.inputs["Subsurface Weight"].default_value = subsurface
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.008
    if emission is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    mat.diffuse_color = (*color, alpha)
    return mat


def set_smooth(obj, smooth=True):
    for poly in obj.data.polygons:
        poly.use_smooth = smooth


def add_box(name, size, loc, mat, col, rot=(0, 0, 0), bevel=0.0, tile_m=2.2):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=2, affect="EDGES")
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
    bm = bmesh.new()
    hw, hh = width * 0.5, height * 0.5
    v0 = bm.verts.new((-hw, 0.0, -hh))
    v1 = bm.verts.new((hw, 0.0, -hh))
    v2 = bm.verts.new((hw, 0.0, hh))
    v3 = bm.verts.new((-hw, 0.0, hh))
    f = bm.faces.new((v0, v1, v2, v3))
    uv_layer = bm.loops.layers.uv.verify()
    for loop, uv in zip(f.loops, [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]):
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
        rm = Matrix.Rotation(rot[2], 3, "Z")
        off = rm @ Vector((0, 0.04, 0))
        add_box(
            f"{name}_Backing",
            (width + 0.14, 0.07, height + 0.14),
            (loc[0] + off.x, loc[1] + off.y, loc[2] + off.z),
            frame_mat,
            col,
            rot=rot,
            bevel=0.012,
        )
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
    assign_box_uvs(bm, tile_m=1.4)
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


def add_curved_arch_spandrel(name, span_w, arch_r, depth, top_h, loc, rot_z, mat_plaster, mat_brick, col):
    """Builds a real curved colonial archway spandrel + red-brick voussoir ring."""
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()
    segs = 14
    hw = span_w * 0.5
    hd = depth * 0.5

    # Spandrel (material 0 = plaster) + curved brick rim (material 1 = brick)
    pts_top = []
    pts_arc = []
    pts_trim = []
    for i in range(segs + 1):
        t = i / segs
        ang = math.pi * (1.0 - t)  # pi -> 0
        ax = arch_r * math.cos(ang)
        az = arch_r * math.sin(ang)
        tx = -hw + t * span_w
        pts_top.append((tx, top_h))
        pts_arc.append((ax, az))
        pts_trim.append(((arch_r - 0.14) * math.cos(ang), (arch_r - 0.14) * math.sin(ang)))

    # Plaster spandrel extrusion
    front_top = [bm.verts.new((x, -hd, z)) for (x, z) in pts_top]
    back_top = [bm.verts.new((x, hd, z)) for (x, z) in pts_top]
    front_arc = [bm.verts.new((x, -hd, z)) for (x, z) in pts_arc]
    back_arc = [bm.verts.new((x, hd, z)) for (x, z) in pts_arc]
    for i in range(segs):
        for fverts, midx in [
            ((front_arc[i], front_arc[i + 1], front_top[i + 1], front_top[i]), 0),
            ((back_top[i], back_top[i + 1], back_arc[i + 1], back_arc[i]), 0),
            ((front_top[i], front_top[i + 1], back_top[i + 1], back_top[i]), 0),
            ((back_arc[i], back_arc[i + 1], front_arc[i + 1], front_arc[i]), 1),
        ]:
            f = bm.faces.new(fverts)
            f.material_index = midx

    # Brick voussoir border ring proud by 3cm on front/back
    hd_b = hd + 0.03
    fb_out = [bm.verts.new((x, -hd_b, z)) for (x, z) in pts_arc]
    fb_in = [bm.verts.new((x, -hd_b, z)) for (x, z) in pts_trim]
    bb_out = [bm.verts.new((x, hd_b, z)) for (x, z) in pts_arc]
    bb_in = [bm.verts.new((x, hd_b, z)) for (x, z) in pts_trim]
    for i in range(segs):
        for fverts in [
            (fb_in[i], fb_in[i + 1], fb_out[i + 1], fb_out[i]),
            (bb_out[i], bb_out[i + 1], bb_in[i + 1], bb_in[i]),
            (bb_in[i], bb_in[i + 1], fb_in[i + 1], fb_in[i]),
        ]:
            f = bm.faces.new(fverts)
            f.material_index = 1

    assign_box_uvs(bm, tile_m=2.0)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = (0.0, 0.0, rot_z)
    obj.data.materials.append(mat_plaster)
    obj.data.materials.append(mat_brick)
    set_smooth(obj, True)
    link_obj(obj, col)
    return obj


def add_leaf_sprig_canopy(name, clusters, leaf_mat, col, origin=(0, 0, 0), seed=42):
    """Builds a lush, sunlit Pixar 3D canopy from crossed double-curved RGBA leaf-sprig cards."""
    rng = random.Random(seed)
    bm = bmesh.new()
    uv_layer = bm.loops.layers.uv.verify()

    for cx, cy, cz, rad, sc in clusters:
        n_cards = 3
        for ci in range(n_cards):
            yaw = rng.uniform(0, math.pi)
            pitch = rng.uniform(-0.45, 0.45)
            roll = rng.uniform(-0.35, 0.35)
            rm = Matrix.Rotation(yaw, 3, "Z") @ Matrix.Rotation(pitch, 3, "X") @ Matrix.Rotation(roll, 3, "Y")
            w = rad * sc[0] * rng.uniform(0.95, 1.25)
            h = rad * sc[2] * rng.uniform(0.95, 1.25)
            # Slightly cupped 3x2 grid card so light catches organic curvature
            pts = [
                (-w, 0.08 * w, -h, 0.0, 0.0),
                (0.0, -0.10 * w, -h, 0.5, 0.0),
                (w, 0.08 * w, -h, 1.0, 0.0),
                (-w, 0.04 * w, h, 0.0, 1.0),
                (0.0, -0.12 * w, h, 0.5, 1.0),
                (w, 0.04 * w, h, 1.0, 1.0),
            ]
            verts = []
            for lx, ly, lz, u, v in pts:
                p = rm @ Vector((lx, ly, lz)) + Vector((cx, cy, cz))
                verts.append((bm.verts.new(p), (u, v)))
            for i0, i1, i2, i3 in ((0, 1, 4, 3), (1, 2, 5, 4)):
                f = bm.faces.new((verts[i0][0], verts[i1][0], verts[i2][0], verts[i3][0]))
                for loop, idx_v in zip(f.loops, (i0, i1, i2, i3)):
                    loop[uv_layer].uv = verts[idx_v][1]

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = origin
    obj.data.materials.append(leaf_mat)
    set_smooth(obj, True)
    link_obj(obj, col)
    return obj


def add_vintage_bicycle(prefix, loc, yaw_deg, frame_mat, mats, col, lean_deg=9.0):
    """Builds a charming spoked steel bicycle (frames, handlebars, leather saddle, carrier rack)."""
    bx, by, bz = loc
    rm = Matrix.Rotation(math.radians(yaw_deg), 3, "Z") @ Matrix.Rotation(math.radians(lean_deg), 3, "X")

    def place(dx, dy, dz):
        v = rm @ Vector((dx, dy, dz))
        return (bx + v.x, by + v.y, bz + v.z)

    bm = bmesh.new()
    # Materials: 0 = frame_mat, 1 = tire, 2 = iron, 3 = wood_dark (saddle)
    # Build wheels with rim rings + 6 thin spokes
    for wy in (-0.48, 0.48):
        segs = 20
        r_out, r_in = 0.30, 0.27
        ring_verts = []
        for s in range(segs):
            a = 2 * math.pi * s / segs
            v0 = bm.verts.new((0.022, wy + r_out * math.cos(a), 0.30 + r_out * math.sin(a)))
            v1 = bm.verts.new((-0.022, wy + r_out * math.cos(a), 0.30 + r_out * math.sin(a)))
            v2 = bm.verts.new((-0.018, wy + r_in * math.cos(a), 0.30 + r_in * math.sin(a)))
            v3 = bm.verts.new((0.018, wy + r_in * math.cos(a), 0.30 + r_in * math.sin(a)))
            ring_verts.append((v0, v1, v2, v3))
        for s in range(segs):
            sn = (s + 1) % segs
            for k in range(4):
                kn = (k + 1) % 4
                f = bm.faces.new((ring_verts[s][k], ring_verts[sn][k], ring_verts[sn][kn], ring_verts[s][kn]))
                f.material_index = 1 if k in (0, 3) else 2
        # 6 wire spokes
        for si in range(6):
            ang = si * math.pi / 3.0
            sp = bmesh.ops.create_cube(bm, size=1.0)
            bmesh.ops.scale(bm, vec=(0.008, 0.52, 0.008), verts=sp["verts"])
            srm = Matrix.Rotation(ang, 3, "X")
            for v in sp["verts"]:
                v.co = srm @ v.co + Vector((0, wy, 0.30))
                for p in v.link_faces:
                    p.material_index = 2

    # Diamond frame tubes + fork + handlebar + saddle
    tubes = [
        ((0, -0.48, 0.30), (0, -0.10, 0.64), 0.016, 0),  # rear stay
        ((0, -0.48, 0.30), (0, -0.02, 0.32), 0.015, 0),  # chain stay
        ((0, -0.02, 0.32), (0, -0.12, 0.68), 0.018, 0),  # seat tube
        ((0, -0.02, 0.32), (0, 0.36, 0.64), 0.020, 0),   # down tube
        ((0, -0.10, 0.64), (0, 0.36, 0.68), 0.018, 0),   # top tube
        ((0, 0.48, 0.30), (0, 0.34, 0.78), 0.018, 0),    # fork + stem
        ((-0.24, 0.34, 0.80), (0.24, 0.34, 0.80), 0.014, 2),  # handlebars
        ((0, -0.56, 0.60), (0, -0.22, 0.60), 0.014, 2),  # rear rack
    ]
    for p0, p1, r, midx in tubes:
        v0, v1 = Vector(p0), Vector(p1)
        mid = (v0 + v1) * 0.5
        d = v1 - v0
        ln = d.length
        quat = d.normalized().to_track_quat("Z", "Y")
        c = bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=8, radius1=r, radius2=r, depth=ln)
        for v in c["verts"]:
            v.co = quat.to_matrix() @ v.co + mid
            for p in v.link_faces:
                p.material_index = midx

    # Saddle
    sd = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.065)
    for v in sd["verts"]:
        v.co.x *= 0.82
        v.co.y = v.co.y * 1.45 - 0.13
        v.co.z = v.co.z * 0.36 + 0.72
        for p in v.link_faces:
            p.material_index = 3

    for v in bm.verts:
        v.co = rm @ v.co + Vector((bx, by, bz))

    assign_box_uvs(bm, tile_m=0.8)
    mesh = bpy.data.meshes.new(prefix)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(prefix, mesh)
    obj.data.materials.append(frame_mat)
    obj.data.materials.append(mats["tire"])
    obj.data.materials.append(mats["iron"])
    obj.data.materials.append(mats["wood_dark"])
    set_smooth(obj, True)
    link_obj(obj, col)
    return obj


def add_festoon_lights(prefix, p0, p1, sag, n_bulbs, mats, col):
    """Builds a catenary string-light wire with glowing warm tungsten bulbs."""
    bm = bmesh.new()
    v_start, v_end = Vector(p0), Vector(p1)
    segs = n_bulbs * 2
    pts = []
    for i in range(segs + 1):
        t = i / segs
        p = v_start.lerp(v_end, t)
        p.z -= sag * 4.0 * t * (1.0 - t)
        pts.append(p)
    for i in range(segs):
        a, b = pts[i], pts[i + 1]
        d = b - a
        quat = d.normalized().to_track_quat("Z", "Y")
        c = bmesh.ops.create_cone(bm, cap_ends=False, segments=6, radius1=0.010, radius2=0.010, depth=d.length)
        mid = (a + b) * 0.5
        for v in c["verts"]:
            v.co = quat.to_matrix() @ v.co + mid
            for p in v.link_faces:
                p.material_index = 0
    for bi in range(1, n_bulbs):
        t = bi / n_bulbs
        bp = v_start.lerp(v_end, t)
        bp.z -= sag * 4.0 * t * (1.0 - t) + 0.06
        gb = bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.045)
        for v in gb["verts"]:
            v.co += bp
            for p in v.link_faces:
                p.material_index = 1

    mesh = bpy.data.meshes.new(prefix)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(prefix, mesh)
    obj.data.materials.append(mats["tire"])
    obj.data.materials.append(mats["bulb_glow"])
    set_smooth(obj, True)
    link_obj(obj, col)
    return obj


def add_window_unit(prefix, loc, rot_z, mats, col, has_flowerbox=True, open_interior=False):
    wx, wy, wz = loc
    rot_m = Matrix.Rotation(rot_z, 3, "Z")

    def place(dx, dy, dz):
        v = rot_m @ Vector((dx, dy, dz))
        return (wx + v.x, wy + v.y, wz + v.z)

    # Outer 4-piece timber window frame so the window interior is truly recessed & unblocked!
    add_box(f"{prefix}_FrameT", (1.46, 0.24, 0.12), place(0, 0, 0.71), mats["wood_dark"], col, rot=(0, 0, rot_z), bevel=0.01)
    add_box(f"{prefix}_FrameL", (0.12, 0.24, 1.48), place(-0.67, 0, 0), mats["wood_dark"], col, rot=(0, 0, rot_z), bevel=0.01)
    add_box(f"{prefix}_FrameR", (0.12, 0.24, 1.48), place(0.67, 0, 0), mats["wood_dark"], col, rot=(0, 0, rot_z), bevel=0.01)
    add_box(f"{prefix}_Sill", (1.64, 0.32, 0.09), place(0, -0.07, -0.76), mats["wood_warm"], col, rot=(0, 0, rot_z), bevel=0.012)
    # Glossy window glass or recessed dark classroom bay with miniature furniture!
    if open_interior:
        add_box(f"{prefix}_Recess", (1.22, 0.06, 1.28), place(0, 0.06, 0), mats["interior_dark"], col, rot=(0, 0, rot_z))
        add_box(f"{prefix}_DeskInside", (0.86, 0.18, 0.07), place(0, -0.01, -0.44), mats["wood_warm"], col, rot=(0, 0, rot_z))
        add_box(f"{prefix}_ChalkInside", (0.72, 0.03, 0.42), place(0, 0.02, 0.16), mats["school_green"], col, rot=(0, 0, rot_z))
    else:
        add_box(f"{prefix}_Pane", (1.22, 0.04, 1.28), place(0, 0.02, 0), mats["glass"], col, rot=(0, 0, rot_z))
        add_box(f"{prefix}_CurtainL", (0.30, 0.03, 1.18), place(-0.44, -0.01, 0), mats["plaster"], col, rot=(0, 0, rot_z))

    for bx in (-0.30, 0.0, 0.30):
        add_cyl(f"{prefix}_BarV_{bx}", 0.024, 1.28, place(bx, -0.04, 0), mats["wood_warm"], col, segs=8)
    add_box(f"{prefix}_BarH", (1.22, 0.045, 0.05), place(0, -0.04, 0.16), mats["wood_warm"], col, rot=(0, 0, rot_z))

    # Detailed louvered shutters with horizontal slats
    for side, sgn, s_ang in (("L", -1.0, -58.0), ("R", 1.0, 58.0)):
        add_box(
            f"{prefix}_Shutter_{side}",
            (0.56, 0.055, 1.26),
            place(sgn * 0.80, -0.25, 0),
            mats["school_green"],
            col,
            rot=(0, 0, rot_z + math.radians(s_ang)),
            bevel=0.008,
        )
        # Louver slat ribs along shutter face
        s_rm = Matrix.Rotation(rot_z + math.radians(s_ang), 3, "Z")
        for li in (-0.42, -0.21, 0.0, 0.21, 0.42):
            off = s_rm @ Vector((0, -0.032, li))
            base_p = place(sgn * 0.80, -0.25, 0)
            add_box(
                f"{prefix}_Louver_{side}_{li}",
                (0.42, 0.018, 0.04),
                (base_p[0] + off.x, base_p[1] + off.y, base_p[2] + off.z),
                mats["wood_dark"],
                col,
                rot=(0, 0, rot_z + math.radians(s_ang)),
            )
    if has_flowerbox:
        add_box(f"{prefix}_Planter", (1.18, 0.26, 0.22), place(0, -0.16, -0.86), mats["brick"], col, rot=(0, 0, rot_z), bevel=0.015)
        add_leaf_sprig_canopy(
            f"{prefix}_BougSprig",
            [(-0.28, 0, 0, 0.22, (1.1, 1.0, 0.9)), (0.05, 0, 0.05, 0.24, (1.1, 1.0, 0.9)), (0.30, 0, 0, 0.21, (1.1, 1.0, 0.9))],
            mats["bougainvillea_card"],
            col,
            origin=place(0, -0.18, -0.62),
            seed=int(abs(wx * 13 + wy * 7)) % 500,
        )


def add_colonial_arch_pillar(prefix, loc, height, mats, col):
    px, py, pz = loc
    add_box(f"{prefix}_Base", (0.64, 0.64, 0.56), (px, py, pz + 0.28), mats["brick"], col, bevel=0.025, tile_m=1.6)
    add_box(f"{prefix}_BaseTrim", (0.68, 0.68, 0.08), (px, py, pz + 0.58), mats["plaster"], col, bevel=0.015)
    add_box(f"{prefix}_Shaft", (0.46, 0.46, height - 0.90), (px, py, pz + 0.60 + (height - 0.90) * 0.5), mats["plaster"], col, bevel=0.018, tile_m=2.0)
    add_box(f"{prefix}_Cap", (0.62, 0.62, 0.24), (px, py, pz + height - 0.16), mats["plaster"], col, bevel=0.018)


# ==============================================================================
# DISTRICT 1: GRAND 2-STORY HERITAGE MYANMAR BEHS QUADRANGLE
# ==============================================================================
def build_district_1_heritage_school(col, mats):
    bx, by = 0.0, 27.5
    w_main = 38.0

    # Brick plinth & wide sculpted cobble veranda floor
    add_box("MainSchool_Plinth", (w_main + 2.4, 12.0, 0.48), (bx, by, 0.24), mats["brick"], col, bevel=0.025, tile_m=1.8)
    add_box("MainSchool_VerandaFloor", (w_main + 2.0, 11.6, 0.10), (bx, by, 0.48), mats["cobble"], col, tile_m=2.2)

    # Grand entrance stone steps
    for i in range(4):
        add_box(
            f"MainSchool_Step_{i}",
            (6.8 - i * 0.20, 0.44, 0.12),
            (bx, by - 6.1 - (3 - i) * 0.38, 0.06 + i * 0.12),
            mats["brick"] if i % 2 == 0 else mats["cobble"],
            col,
            bevel=0.015,
            tile_m=2.0,
        )

    # Ground-Floor & 2nd-Floor Classroom Walls + Molded Cornices + Weathered Brick Reveals!
    add_box("Main_GF_WallUpper", (w_main - 1.6, 6.4, 2.35), (bx, by + 1.5, 2.85), mats["plaster"], col, tile_m=3.2)
    add_box("Main_GF_WallGreen", (w_main - 1.5, 6.5, 1.25), (bx, by + 1.5, 1.12), mats["school_green"], col, tile_m=2.5)
    add_box("Main_2F_Deck", (w_main + 1.6, 11.4, 0.22), (bx, by, 4.08), mats["plaster"], col, bevel=0.025, tile_m=2.8)
    add_box("Main_2F_Cornice", (w_main + 1.8, 11.6, 0.12), (bx, by, 4.18), mats["wood_warm"], col, bevel=0.015)
    add_box("Main_2F_WallUpper", (w_main - 1.6, 6.4, 2.25), (bx, by + 1.5, 6.45), mats["plaster"], col, tile_m=3.2)
    add_box("Main_2F_WallGreen", (w_main - 1.5, 6.5, 1.15), (bx, by + 1.5, 4.78), mats["school_green"], col, tile_m=2.5)

    # Stepped corner brick quoins along left & right facade corners (authentic colonial masonry!)
    for qx in (-18.05, 18.05):
        for qi, qz in enumerate((1.95, 2.55, 3.15, 5.45, 6.05, 6.65)):
            qw = 0.72 if qi % 2 == 0 else 0.44
            add_box(f"Main_Quoin_{qx}_{qi}", (qw, 0.06, 0.34), (qx, by - 1.71, qz), mats["brick"], col, bevel=0.008, tile_m=1.4)

    # Ground-Floor Curved Colonial Arch Colonnade (11 bays across 38m front)
    bay_xs = [-18.0 + k * 3.6 for k in range(11)]
    for idx, px in enumerate(bay_xs):
        add_colonial_arch_pillar(f"GF_Pillar_{idx}", (px, by - 5.2, 0.48), 3.52, mats, col)
        add_box(f"2F_Post_{idx}", (0.24, 0.24, 3.35), (px, by - 5.2, 5.85), mats["wood_dark"], col, bevel=0.018)
        add_box(f"2F_PostCap_{idx}", (0.38, 0.38, 0.16), (px, by - 5.2, 7.50), mats["wood_warm"], col, bevel=0.012)

    for idx in range(len(bay_xs) - 1):
        mx = (bay_xs[idx] + bay_xs[idx + 1]) * 0.5
        if abs(mx) > 2.0:
            add_curved_arch_spandrel(
                f"GF_Arch_{idx}", 3.16, 1.54, 0.38, 1.54, (mx, by - 5.2, 2.48), 0.0, mats["plaster"], mats["brick"], col
            )
        # 2F Teak Balcony Handrails & Turned Balusters
        if abs(mx) < 13.0:
            add_box(f"2F_RailTop_{idx}", (3.4, 0.14, 0.10), (mx, by - 5.2, 5.05), mats["wood_dark"], col, bevel=0.012)
            add_box(f"2F_RailBot_{idx}", (3.4, 0.12, 0.10), (mx, by - 5.2, 4.30), mats["wood_dark"], col, bevel=0.012)
            for bi in range(-4, 5):
                add_cyl(f"2F_Baluster_{idx}_{bi}", 0.036, 0.72, (mx + bi * 0.36, by - 5.2, 4.68), mats["wood_warm"], col, segs=8)

    # Two Exterior Climbable Staircases (West & East) with Solid Stepped Masonry Support!
    for side, sx in (("W", -16.2), ("E", 16.2)):
        n_steps = 14
        for si in range(n_steps):
            step_z = 0.14 + si * 0.30  # first tread at ankle height, 30 cm rises up to the landing
            step_y = by - 6.6 - (n_steps - 1 - si) * 0.30
            add_box(
                f"ExtStair_{side}_{si}",
                (2.2, 0.42, 0.16),
                (sx, step_y, step_z),
                mats["cobble"] if si % 2 else mats["brick"],
                col,
                bevel=0.014,
                tile_m=1.8,
            )
            if si >= 1:
                add_box(
                    f"ExtStair_Sup_{side}_{si}",
                    (2.04, 0.30, step_z - 0.12),
                    (sx, step_y, (step_z - 0.12) * 0.5),
                    mats["plaster"] if si % 3 else mats["brick"],
                    col,
                    tile_m=2.0,
                )
        add_box(f"ExtStair_Landing_{side}", (2.4, 1.35, 0.22), (sx, by - 6.05, 4.08), mats["cobble"], col, bevel=0.018)
        for hs in (-1.05, 1.05):
            add_box(f"ExtStairRail_{side}_{hs}", (0.09, 4.8, 0.11), (sx + hs, by - 8.5, 2.75), mats["wood_dark"], col, rot=(math.radians(-40), 0, 0), bevel=0.01)

    # Corrugated Terracotta Roof cleanly overhanging 2F veranda + Fascia + Rain Gutter & Downspouts!
    add_box("MainRoof_Front", (w_main + 3.6, 7.6, 0.15), (bx, by - 2.0, 8.18), mats["zinc_roof"], col, rot=(math.radians(17), 0, 0), bevel=0.02, tile_m=2.0)
    add_box("MainRoof_Back", (w_main + 3.6, 6.8, 0.15), (bx, by + 3.8, 8.25), mats["zinc_roof"], col, rot=(math.radians(-17), 0, 0), bevel=0.02, tile_m=2.0)
    add_box("MainRoof_Ridge", (w_main + 3.8, 0.46, 0.24), (bx, by + 1.1, 9.25), mats["roof_dark"], col, bevel=0.02)
    add_box("MainRoof_Fascia", (w_main + 3.6, 0.10, 0.18), (bx, by - 5.62, 7.06), mats["wood_dark"], col)
    add_cyl("MainRoof_Gutter", 0.075, w_main + 3.6, (bx, by - 5.72, 6.98), mats["iron"], col, rot=(0, math.radians(90), 0), segs=10)
    for dpx in (-18.2, 18.2):
        add_cyl(f"MainRoof_Downspout_{dpx}", 0.055, 6.6, (dpx, by - 5.56, 3.68), mats["iron"], col, segs=10)
    for ri in range(-36, 37, 2):
        add_box(f"MainEaveRafter_{ri}", (0.10, 0.72, 0.12), (bx + ri * 0.52, by - 5.36, 7.18), mats["wood_dark"], col, rot=(math.radians(17), 0, 0))

    # Central Burmese 3-Tier Pyatthat Portico Tower
    add_box("Portico_TowerBase", (7.4, 7.0, 2.1), (bx, by - 0.5, 8.8), mats["plaster"], col, tile_m=2.5)
    add_box("Portico_Tier1L", (4.5, 7.6, 0.16), (bx - 2.0, by - 0.5, 9.95), mats["zinc_roof"], col, rot=(0, math.radians(-24), 0), tile_m=2.0)
    add_box("Portico_Tier1R", (4.5, 7.6, 0.16), (bx + 2.0, by - 0.5, 9.95), mats["zinc_roof"], col, rot=(0, math.radians(24), 0), tile_m=2.0)
    add_box("Portico_Tier2Base", (4.2, 4.4, 1.3), (bx, by - 0.5, 10.75), mats["school_green"], col)
    add_box("Portico_Tier2L", (2.8, 5.0, 0.14), (bx - 1.2, by - 0.5, 11.65), mats["zinc_roof"], col, rot=(0, math.radians(-26), 0), tile_m=2.0)
    add_box("Portico_Tier2R", (2.8, 5.0, 0.14), (bx + 1.2, by - 0.5, 11.65), mats["zinc_roof"], col, rot=(0, math.radians(26), 0), tile_m=2.0)
    add_cone("Portico_GoldSpire", 0.28, 0.02, 1.35, (bx, by - 0.5, 12.8), mats["gold"], col, segs=12)

    add_cyl("Portico_ClockRim", 0.55, 0.12, (bx, by - 4.02, 8.85), mats["gold"], col, rot=(math.radians(90), 0, 0), segs=24)
    add_cyl("Portico_ClockFace", 0.46, 0.14, (bx, by - 4.04, 8.85), mats["chalk"], col, rot=(math.radians(90), 0, 0), segs=24)
    add_box("Portico_ClockHandH", (0.05, 0.05, 0.25), (bx, by - 4.12, 8.95), mats["tire"], col)
    add_box("Portico_ClockHandM", (0.28, 0.05, 0.04), (bx + 0.12, by - 4.12, 8.85), mats["tire"], col)

    add_sign_panel("School_MainSignboard", 6.2, 1.45, (bx, by - 5.38, 6.25), (0, 0, 0), mats["sign_school"], col, frame_mat=mats["wood_dark"])

    house_mats = [mats["house_orange"], mats["house_yellow"], mats["house_green"], mats["house_red"], mats["house_blue"]]
    for hi, hm in enumerate(house_mats):
        add_cone(f"MainHousePennant_{hi}", 0.26, 0.01, 0.55, (bx - 2.4 + hi * 1.2, by - 5.32, 3.85), hm, col, rot=(math.radians(180), 0, 0), segs=4, smooth=False)

    # Open Main Entrance Double Doors with true 3-piece jamb frame revealing shaded hallway + table!
    add_box("MainDoor_FrameL", (0.20, 0.28, 3.0), (bx - 1.40, by - 1.82, 1.98), mats["wood_dark"], col, bevel=0.015)
    add_box("MainDoor_FrameR", (0.20, 0.28, 3.0), (bx + 1.40, by - 1.82, 1.98), mats["wood_dark"], col, bevel=0.015)
    add_box("MainDoor_FrameTop", (3.0, 0.28, 0.22), (bx, by - 1.82, 3.38), mats["wood_dark"], col, bevel=0.015)
    add_box("MainDoor_Interior", (2.6, 0.08, 2.8), (bx, by - 1.76, 1.92), mats["interior_dark"], col)
    add_box("MainDoor_InnerTable", (1.6, 0.22, 0.72), (bx, by - 1.84, 0.84), mats["wood_warm"], col, bevel=0.01)
    add_box("MainDoor_Transom", (2.6, 0.06, 0.42), (bx, by - 1.82, 3.08), mats["glass"], col)
    add_box("MainDoor_L", (1.25, 0.10, 2.55), (bx - 1.65, by - 2.32, 1.76), mats["wood_warm"], col, rot=(0, 0, math.radians(-68)), bevel=0.01)
    add_box("MainDoor_R", (1.25, 0.10, 2.55), (bx + 1.65, by - 2.32, 1.76), mats["wood_warm"], col, rot=(0, 0, math.radians(68)), bevel=0.01)

    for wx in (-14.5, -11.2, -7.8, -4.4, 4.4, 7.8, 11.2, 14.5):
        add_window_unit(f"GF_Win_{wx}", (wx, by - 1.80, 2.35), 0.0, mats, col, has_flowerbox=True, open_interior=(abs(wx) < 9.0))
    for wx in (-14.5, -11.2, -7.8, -4.4, 0.0, 4.4, 7.8, 11.2, 14.5):
        add_window_unit(f"2F_Win_{wx}", (wx, by - 1.80, 5.95), 0.0, mats, col, has_flowerbox=(abs(wx) > 1.0), open_interior=(abs(wx) < 5.0))

    # Veranda Chalkboard + Wooden Desks + Hanging Iron Bell (`သံချောင်း`)
    add_sign_panel("Veranda_Chalkboard", 2.8, 1.05, (bx + 5.8, by - 1.60, 2.35), (0, 0, 0), mats["sign_chalkboard"], col, frame_mat=mats["wood_warm"])
    for di, dx in enumerate((-12.5, -9.2, -5.8, 9.2, 12.5)):
        add_box(f"VerandaDesk_Top_{di}", (1.65, 0.50, 0.06), (dx, by - 2.6, 1.06), mats["wood_warm"], col, bevel=0.012)
        add_box(f"VerandaDesk_LegL_{di}", (0.08, 0.44, 0.56), (dx - 0.68, by - 2.6, 0.76), mats["wood_dark"], col)
        add_box(f"VerandaDesk_LegR_{di}", (0.08, 0.44, 0.56), (dx + 0.68, by - 2.6, 0.76), mats["wood_dark"], col)

    bell_x, bell_y = bx + 3.6, by - 5.2
    add_box("Bell_Beam", (0.95, 0.12, 0.12), (bell_x + 0.42, bell_y, 3.25), mats["wood_dark"], col, bevel=0.01)
    add_cyl("Bell_Rope", 0.014, 0.60, (bell_x + 0.75, bell_y, 2.92), mats["rope"], col)
    add_box("Bell_IronRail", (0.14, 0.09, 0.74), (bell_x + 0.75, bell_y, 2.30), mats["iron"], col, bevel=0.014)
    add_cyl("Bell_StrikerCord", 0.009, 0.85, (bell_x + 0.34, bell_y, 2.75), mats["rope"], col, segs=8)
    add_cyl("Bell_Striker", 0.028, 0.34, (bell_x + 0.34, bell_y, 2.25), mats["wood_warm"], col, rot=(0, math.radians(78), 0))

    # === EAST & WEST CLASSROOM ANNEX WINGS WITH CURVED COLONIAL ARCHES ===
    for side, wx_c, wy_c, rot_z in (("EastWing", 22.5, 11.5, math.radians(-90)), ("WestAnnex", -19.5, 12.5, math.radians(90))):
        add_box(f"{side}_Plinth", (6.8, 16.0, 0.48), (wx_c, wy_c, 0.24), mats["brick"], col, bevel=0.025, tile_m=1.8)
        add_box(f"{side}_Deck", (6.5, 15.6, 0.10), (wx_c, wy_c, 0.48), mats["cobble"], col, tile_m=2.2)
        sgn = -1.0 if side == "EastWing" else 1.0
        add_box(f"{side}_WallUp", (4.0, 15.0, 2.35), (wx_c - sgn * 1.1, wy_c, 2.85), mats["plaster"], col, tile_m=3.0)
        add_box(f"{side}_WallGrn", (4.1, 15.1, 1.25), (wx_c - sgn * 1.1, wy_c, 1.12), mats["school_green"], col, tile_m=2.5)
        add_box(f"{side}_RoofA", (4.2, 16.4, 0.14), (wx_c + sgn * 1.1, wy_c, 4.55), mats["zinc_roof"], col, rot=(0, -sgn * math.radians(18), 0), tile_m=2.0)
        add_box(f"{side}_RoofB", (4.2, 16.4, 0.14), (wx_c - sgn * 2.2, wy_c, 4.55), mats["zinc_roof"], col, rot=(0, sgn * math.radians(18), 0), tile_m=2.0)
        add_box(f"{side}_Ridge", (0.38, 16.5, 0.20), (wx_c - sgn * 0.55, wy_c, 5.15), mats["roof_dark"], col, bevel=0.015)
        p_ys = [-6.8, -3.4, 0.0, 3.4, 6.8]
        for p_y in p_ys:
            add_colonial_arch_pillar(f"{side}_Pillar_{p_y}", (wx_c + sgn * 2.6, wy_c + p_y, 0.48), 3.52, mats, col)
        for i in range(len(p_ys) - 1):
            my_a = wy_c + (p_ys[i] + p_ys[i + 1]) * 0.5
            add_curved_arch_spandrel(
                f"{side}_Arch_{i}", 3.0, 1.46, 0.36, 1.52, (wx_c + sgn * 2.6, my_a, 2.48), math.radians(90), mats["plaster"], mats["brick"], col
            )
        for w_y in (-4.8, -1.6, 1.6, 4.8):
            add_window_unit(f"{side}_Win_{w_y}", (wx_c + sgn * 1.02, wy_c + w_y, 2.35), rot_z, mats, col, has_flowerbox=True, open_interior=True)

    # Central Quadrangle Assembly Monument & Flagpole
    fx, fy = 0.0, 11.5
    add_cyl("Quad_PlazaPad", 4.6, 0.02, (fx, fy, 0.01), mats["cobble"], col, segs=36, smooth=False, tile_m=2.2)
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

    # Clay Drinking Water Shelter (`ရေအိုးစင်`) with Turned Pottery Amphorae & Moss Base
    yx, yy = 13.6, 16.5  # west of the east staircase (was 16.2: it blocked the bottom step)
    add_box("WaterStand_Base", (1.2, 2.1, 0.08), (yx, yy, 0.04), mats["cobble"], col, bevel=0.01)
    add_box("WaterStand_PostL", (0.12, 0.12, 2.05), (yx, yy - 0.75, 1.02), mats["wood_dark"], col)
    add_box("WaterStand_PostR", (0.12, 0.12, 2.05), (yx, yy + 0.75, 1.02), mats["wood_dark"], col)
    add_box("WaterStand_Shelf", (0.68, 1.70, 0.09), (yx, yy, 0.85), mats["wood_warm"], col, bevel=0.01)
    add_box("WaterStand_Roof", (1.20, 2.00, 0.10), (yx, yy, 2.12), mats["zinc_roof"], col, rot=(0, math.radians(-14), 0), tile_m=1.5)
    for pi, py in enumerate((-0.42, 0.42)):
        add_sphere(f"ClayWaterPot_{pi}", 0.28, (yx, yy + py, 1.14), mats["terracotta"], col, scale=(1.0, 1.0, 1.12), subdiv=2)
        add_cyl(f"ClayWaterPot_Neck_{pi}", 0.14, 0.10, (yx, yy + py, 1.40), mats["terracotta"], col, segs=16)
        add_cyl(f"ClayWaterPot_Lid_{pi}", 0.16, 0.035, (yx, yy + py, 1.46), mats["wood_warm"], col, segs=16)
        add_cyl(f"WaterDipper_{pi}", 0.065, 0.09, (yx - 0.18, yy + py, 1.50), mats["iron"], col, segs=12)

    # Covered Bicycle Shed with Detailed Spoked Vintage Bicycles
    shx, shy = -13.8, 15.0
    for py in (-2.4, 2.4):
        add_cyl(f"BikeShed_PF_{py}", 0.08, 2.2, (shx + 1.2, shy + py, 1.1), mats["wood_dark"], col, segs=10)
        add_cyl(f"BikeShed_PB_{py}", 0.08, 2.0, (shx - 1.2, shy + py, 1.0), mats["wood_dark"], col, segs=10)
    add_box("BikeShed_Roof", (3.0, 5.4, 0.10), (shx, shy, 2.18), mats["zinc_roof"], col, rot=(0, math.radians(-8), 0), tile_m=1.8)
    for bi, (by_o, bmat) in enumerate([(-1.5, mats["slate_blue"]), (0.0, mats["house_red"]), (1.5, mats["house_green"])]):
        add_vintage_bicycle(f"ShedBike_{bi}", (shx + 0.1, shy + by_o, 0.0), 90.0 + (bi - 1) * 6.0, bmat, mats, col, lean_deg=7.0)

    # Extra parked bicycle leaning against the East bamboo fence near the school gate!
    add_vintage_bicycle("GateBike_Parked", (7.8, -13.2, 0.0), 15.0, mats["school_green"], mats, col, lean_deg=-11.0)


# ==============================================================================
# DISTRICT 2: FULL-SIZE GREEN SCHOOL FOOTBALL STADIUM, TRACK & BLEACHERS
# ==============================================================================
def build_district_2_football_stadium(col, mats):
    cx, cy = -34.5, 4.2
    add_box("Stadium_RedTrackBase", (33.5, 40.5, 0.02), (cx, cy, -0.002), mats["laterite_track"], col, tile_m=3.0)
    pw, ph = 26.5, 33.0
    add_box("Football_GreenTurf", (pw, ph, 0.024), (cx, cy, 0.002), mats["emerald_turf"], col, tile_m=4.5)

    z_l = 0.016
    lw = 0.12
    pitch_w, pitch_h = 22.0, 29.0
    for lname, lsz, lloc in [
        ("Pitch_TouchN", (pitch_w, lw, 0.01), (cx, cy + pitch_h * 0.5, z_l)),
        ("Pitch_TouchS", (pitch_w, lw, 0.01), (cx, cy - pitch_h * 0.5, z_l)),
        ("Pitch_TouchW", (lw, pitch_h, 0.01), (cx - pitch_w * 0.5, cy, z_l)),
        ("Pitch_TouchE", (lw, pitch_h, 0.01), (cx + pitch_w * 0.5, cy, z_l)),
        ("Pitch_Halfway", (pitch_w, lw, 0.01), (cx, cy, z_l)),
        ("Pitch_PenN_Top", (10.5, lw, 0.01), (cx, cy + pitch_h * 0.5 - 4.2, z_l)),
        ("Pitch_PenN_L", (lw, 4.2, 0.01), (cx - 5.25, cy + pitch_h * 0.5 - 2.1, z_l)),
        ("Pitch_PenN_R", (lw, 4.2, 0.01), (cx + 5.25, cy + pitch_h * 0.5 - 2.1, z_l)),
        ("Pitch_PenS_Top", (10.5, lw, 0.01), (cx, cy - pitch_h * 0.5 + 4.2, z_l)),
        ("Pitch_PenS_L", (lw, 4.2, 0.01), (cx - 5.25, cy - pitch_h * 0.5 + 2.1, z_l)),
        ("Pitch_PenS_R", (lw, 4.2, 0.01), (cx + 5.25, cy - pitch_h * 0.5 + 2.1, z_l)),
        ("Pitch_SixN_Top", (5.6, lw, 0.01), (cx, cy + pitch_h * 0.5 - 1.6, z_l)),
        ("Pitch_SixN_L", (lw, 1.6, 0.01), (cx - 2.8, cy + pitch_h * 0.5 - 0.8, z_l)),
        ("Pitch_SixN_R", (lw, 1.6, 0.01), (cx + 2.8, cy + pitch_h * 0.5 - 0.8, z_l)),
        ("Pitch_SixS_Top", (5.6, lw, 0.01), (cx, cy - pitch_h * 0.5 + 1.6, z_l)),
        ("Pitch_SixS_L", (lw, 1.6, 0.01), (cx - 2.8, cy - pitch_h * 0.5 + 0.8, z_l)),
        ("Pitch_SixS_R", (lw, 1.6, 0.01), (cx + 2.8, cy - pitch_h * 0.5 + 0.8, z_l)),
    ]:
        add_box(lname, lsz, lloc, mats["chalk"], col)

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

    for gi, gy_p in (("N", cy + pitch_h * 0.5 - 0.8), ("S", cy - pitch_h * 0.5 + 0.8)):
        add_cyl(f"Stadium_GoalMud_{gi}", 1.5, 0.008, (cx, gy_p, 0.008), mats["laterite_track"], col, segs=22)
    add_cyl("Stadium_CornerMud", 1.15, 0.006, (cx - pitch_w * 0.5 - 1.2, cy - pitch_h * 0.5 - 1.4, 0.006), mats["mud_dark"], col, segs=20)
    add_cyl("Stadium_Puddle", 0.78, 0.008, (cx - pitch_w * 0.5 - 1.2, cy - pitch_h * 0.5 - 1.4, 0.009), mats["puddle"], col, segs=20)

    bm_fb = bmesh.new()
    bmesh.ops.create_icosphere(bm_fb, subdivisions=2, radius=0.20)
    fb_mesh = bpy.data.meshes.new("Stadium_Football")
    bm_fb.to_mesh(fb_mesh)
    bm_fb.free()
    fb = bpy.data.objects.new("Stadium_Football", fb_mesh)
    fb.location = (cx + 0.5, cy - 0.2, 0.20)
    fb.data.materials.append(mats["chalk"])
    fb.data.materials.append(mats["tire"])
    for fi, poly in enumerate(fb.data.polygons):
        poly.use_smooth = True
        poly.material_index = 1 if (fi % 4 == 0) else 0
    link_obj(fb, col)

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

    for ci, (cx_o, cy_o, fm) in enumerate([
        (-pitch_w * 0.5, -pitch_h * 0.5, mats["house_red"]),
        (pitch_w * 0.5, -pitch_h * 0.5, mats["house_yellow"]),
        (-pitch_w * 0.5, pitch_h * 0.5, mats["house_yellow"]),
        (pitch_w * 0.5, pitch_h * 0.5, mats["house_red"]),
    ]):
        add_cyl(f"CornerPole_{ci}", 0.028, 1.35, (cx + cx_o, cy + cy_o, 0.67), mats["chalk"], col, segs=8)
        add_cone(f"CornerFlag_{ci}", 0.22, 0.01, 0.42, (cx + cx_o + 0.21, cy + cy_o, 1.20), fm, col, rot=(0, math.radians(90), 0), segs=4, smooth=False)

    bl_x = cx - 18.8
    add_box("Bleacher_Roof", (4.4, 22.0, 0.14), (bl_x - 0.5, cy, 4.4), mats["zinc_roof"], col, rot=(0, math.radians(12), 0), tile_m=2.0)
    for pi in (-10.0, -5.0, 0.0, 5.0, 10.0):
        add_box(f"Bleacher_Post_{pi}", (0.20, 0.20, 4.3), (bl_x - 2.2, cy + pi, 2.15), mats["wood_dark"], col)
        add_box(f"Bleacher_FrontPost_{pi}", (0.16, 0.16, 3.8), (bl_x + 1.2, cy + pi, 1.90), mats["school_green"], col)
    for ti in range(4):
        add_box(f"Bleacher_Tier_{ti}", (0.85, 21.0, 0.36 + ti * 0.36), (bl_x + 0.9 - ti * 0.85, cy, (0.36 + ti * 0.36) * 0.5), mats["brick"] if ti % 2 == 0 else mats["wood_warm"], col, bevel=0.015)

    sb_x = cx + 15.2
    add_box("Stadium_BenchSeat", (0.55, 3.2, 0.08), (sb_x, cy - 2.0, 0.48), mats["wood_warm"], col, bevel=0.014)
    for ly in (-1.2, 1.2):
        add_box(f"Stadium_BenchLeg_{ly}", (0.48, 0.12, 0.46), (sb_x, cy - 2.0 + ly, 0.23), mats["wood_dark"], col)
    add_cyl("Stadium_WaterCooler", 0.16, 0.40, (sb_x, cy - 0.9, 0.72), mats["house_blue"], col, segs=14)
    add_box("Stadium_FlipFlop1", (0.12, 0.25, 0.025), (sb_x - 0.5, cy - 2.6, 0.014), mats["slate_blue"], col, rot=(0, 0, 0.3))
    add_box("Stadium_FlipFlop2", (0.12, 0.25, 0.025), (sb_x - 0.65, cy - 2.8, 0.014), mats["slate_blue"], col, rot=(0, 0, -0.2))


# ==============================================================================
# DISTRICT 3: BANYAN PLAY GROVE (ORGANIC LEAFY CANOPY + TRADITIONAL GAMES)
# ==============================================================================
def build_district_3_banyan_games_grove(col_trees, col_games, mats):
    tx, ty = 31.0, -1.0
    add_cone("Banyan_Trunk", 1.50, 0.86, 4.0, (tx, ty, 2.0), mats["bark"], col_trees, segs=16, tile_m=1.8)
    for ri in range(8):
        ang = ri * (2 * math.pi / 8) + 0.15
        add_cone(
            f"Banyan_Root_{ri}", 0.36, 0.10, 2.1,
            (tx + math.cos(ang) * 1.45, ty + math.sin(ang) * 1.45, 0.30),
            mats["bark"], col_trees,
            rot=(math.sin(ang) * 1.15, -math.cos(ang) * 1.15, 0),
            segs=10, tile_m=1.4,
        )
    limbs = [
        ((-1.5, -0.6, 3.65), (0.35, -0.66, 0.4), 0.44, 2.8),
        ((1.4, 0.6, 3.70), (-0.30, 0.68, -0.2), 0.42, 2.6),
        ((-0.6, 1.3, 3.70), (-0.66, -0.25, 0.2), 0.38, 2.5),
        ((0.7, -1.3, 3.65), (0.72, 0.30, -0.3), 0.38, 2.5),
        ((-2.3, 0.5, 4.10), (-0.25, -0.78, 0.2), 0.26, 2.2),
    ]
    for i, (off, rot, r, ln) in enumerate(limbs):
        add_cone(f"Banyan_Limb_{i}", r, r * 0.48, ln, (tx + off[0], ty + off[1], off[2]), mats["bark"], col_trees, rot=rot, segs=10, tile_m=1.5)
    for i, (rx, ry, h) in enumerate([(-2.4, -1.2, 3.8), (2.0, 1.1, 3.7), (-1.4, 1.9, 3.6), (1.3, -1.9, 3.5), (-3.1, 0.5, 4.1)]):
        add_cyl(f"Banyan_AerialRoot_{i}", 0.045, h, (tx + rx, ty + ry, h * 0.5), mats["bark"], col_trees, segs=8, tile_m=1.2)

    rng = random.Random(77)
    banyan_low, banyan_top = [], []
    for k in range(56):
        ang = rng.uniform(0, 2 * math.pi)
        dist = rng.uniform(0.2, 4.1)
        cz = rng.uniform(4.4, 7.6) - dist * 0.24
        rad = rng.uniform(0.95, 1.55)
        item = (math.cos(ang) * dist, math.sin(ang) * dist, cz, rad, (1.15, 1.15, 0.90))
        if cz > 5.7 or (math.cos(ang) < 0.0 and cz > 5.1):
            banyan_top.append(item)
        else:
            banyan_low.append(item)
    add_leaf_sprig_canopy("Banyan_CanopyShade", banyan_low, mats["leaf_shade"], col_trees, origin=(tx, ty, 0.0), seed=101)
    add_leaf_sprig_canopy("Banyan_CanopySun", banyan_top, mats["leaf_sun"], col_trees, origin=(tx, ty, 0.0), seed=202)

    # Hanging Hollow Rubber Tire Swing from West Limb
    swx, swy = tx - 2.6, ty - 1.0
    add_cyl("Swing_Rope", 0.024, 2.85, (swx, swy, 2.52), mats["rope"], col_trees, segs=8)
    bm_tire = bmesh.new()
    maj_r, min_r = 0.28, 0.095
    n_maj, n_min = 22, 10
    ring_vs = []
    for i in range(n_maj):
        u = 2 * math.pi * i / n_maj
        cy_t, cz_t = maj_r * math.cos(u), maj_r * math.sin(u)
        vs = []
        for j in range(n_min):
            v = 2 * math.pi * j / n_min
            rad_xy = maj_r + min_r * math.cos(v)
            vs.append(bm_tire.verts.new((min_r * math.sin(v), rad_xy * math.cos(u), 0.96 + rad_xy * math.sin(u))))
        ring_vs.append(vs)
    for i in range(n_maj):
        in_ = (i + 1) % n_maj
        for j in range(n_min):
            jn = (j + 1) % n_min
            bm_tire.faces.new((ring_vs[i][j], ring_vs[in_][j], ring_vs[in_][jn], ring_vs[i][jn]))
    t_mesh = bpy.data.meshes.new("Swing_Tire")
    bm_tire.to_mesh(t_mesh)
    bm_tire.free()
    t_obj = bpy.data.objects.new("Swing_Tire", t_mesh)
    t_obj.location = (swx, swy, 0.0)
    t_obj.data.materials.append(mats["tire"])
    set_smooth(t_obj, True)
    link_obj(t_obj, col_trees)

    # 1) Full Htote See Toe Court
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

    # 2) Gaw Li Marbles Ring + Glossy Glass Swirled Marbles
    gx, gy = 25.5, -2.5
    add_cyl("GawLi_PlayDirtPad", 1.65, 0.014, (gx, gy, 0.005), mats["courtyard_earth"], col_games, segs=32)
    bm = bmesh.new()
    segs = 36
    for i in range(segs):
        a = 2 * math.pi * i / segs
        bm.verts.new((0.95 * math.cos(a), 0.95 * math.sin(a), 0.013))
        bm.verts.new((1.00 * math.cos(a), 1.00 * math.sin(a), 0.013))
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
        add_cyl(f"GawLi_Hole_{hi}", 0.09, 0.010, (gx + hx_o, gy + hy_o, 0.007), mats["mud_dark"], col_games, segs=14)
    m_mats = [mats["marble_blue"], mats["marble_red"], mats["marble_green"], mats["gold"]]
    for mi, (mx, my) in enumerate([(-0.22, -0.28), (0.18, 0.08), (-0.06, 0.26), (0.42, 0.20), (-0.48, 0.06), (0.08, -0.46), (-0.15, -0.05), (0.28, -0.25)]):
        add_sphere(f"GawLi_Marble_{mi}", 0.048, (gx + mx, gy + my, 0.048), m_mats[mi % 4], col_games, subdiv=2)

    # 3) Gyin Spinning Tops resting naturally on earth
    top_x, top_y = 28.0, -5.8
    for ti, (dx, dy, tilt) in enumerate([(0.0, 0.0, 58), (-0.30, 0.16, -62)]):
        add_cone(f"Gyin_Body_{ti}", 0.10, 0.015, 0.14, (top_x + dx, top_y + dy, 0.085), mats["wood_warm"], col_games, rot=(math.radians(tilt), 0, 0), segs=18)
        add_sphere(f"Gyin_Cap_{ti}", 0.095, (top_x + dx, top_y + dy - 0.03, 0.10), mats["house_red"] if ti == 0 else mats["house_blue"], col_games, scale=(1.0, 1.0, 0.45), subdiv=2)
    add_cyl("Gyin_RopeCoil", 0.14, 0.02, (top_x + 0.28, top_y + 0.10, 0.012), mats["rope"], col_games, segs=18)

    # 4) Red-Clay Shun Khwet Pauk Pit
    mx, my = 22.5, -7.5
    add_cyl("ShunPauk_RedClayPad", 1.25, 0.026, (mx, my, 0.013), mats["laterite_track"], col_games, segs=32)
    add_cone("ShunPauk_CupIntact", 0.19, 0.12, 0.16, (mx - 0.30, my + 0.18, 0.09), mats["red_clay_wet"], col_games, segs=20)
    add_cone("ShunPauk_CupPopped", 0.20, 0.14, 0.13, (mx + 0.28, my - 0.08, 0.08), mats["red_clay_wet"], col_games, segs=20)
    add_sphere("ShunPauk_ClayLump", 0.14, (mx + 0.04, my + 0.45, 0.11), mats["laterite_track"], col_games, scale=(1.2, 0.95, 0.8), subdiv=2)
    for si in range(12):
        ang = si * (2 * math.pi / 12)
        add_sphere(f"ShunPauk_Stone_{si}", 0.095, (mx + math.cos(ang) * 1.25, my + math.sin(ang) * 1.25, 0.048), mats["cobble"], col_games, scale=(1.2, 0.9, 0.65), subdiv=1)

    # 5) Wooden Seesaw & Golden Padauk Tree with Leafy Sprig Canopy
    add_cone("Seesaw_Pivot", 0.24, 0.14, 0.62, (35.5, -5.5, 0.31), mats["brick"], col_games, segs=8, smooth=False)
    add_box("Seesaw_Plank", (0.38, 3.4, 0.09), (35.5, -5.5, 0.65), mats["house_yellow"], col_games, rot=(math.radians(14), 0, 0), bevel=0.012)

    px, py = -20.5, 24.5
    add_cone("Padauk_Trunk", 0.72, 0.38, 3.8, (px, py, 1.9), mats["bark"], col_trees, segs=12)
    pad_puffs = [(math.cos(rng.uniform(0, 6.28)) * rng.uniform(0.2, 2.6), math.sin(rng.uniform(0, 6.28)) * rng.uniform(0.2, 2.6), rng.uniform(3.9, 6.0), rng.uniform(0.85, 1.35), (1.1, 1.1, 0.85)) for _ in range(30)]
    add_leaf_sprig_canopy("Padauk_Canopy", pad_puffs, mats["leaf_sun"], col_trees, origin=(px, py, 0.0), seed=303)
    for fi, (fx_o, fy_o, fz_o) in enumerate([(-0.9, -1.1, 4.8), (1.0, -0.8, 5.2), (0.2, 0.9, 5.6), (-1.2, 0.5, 4.9)]):
        add_sphere(f"Padauk_Blossom_{fi}", 0.38, (px + fx_o, py + fy_o, fz_o), mats["flower_gold"], col_trees, scale=(1.2, 1.1, 0.8), subdiv=1)
    add_box("CaughtKite_Body", (0.65, 0.65, 0.04), (px + 1.6, py - 1.5, 4.9), mats["bougainvillea"], col_trees, rot=(0.4, 0.3, math.radians(45)))

    # Tall Coconut Palms with Arched Feathery Leaf Fronds
    for pi, (cx_p, cy_p, h, lean) in enumerate([
        (-24.0, 35.0, 9.8, 0.14), (-11.0, 37.5, 10.6, -0.10), (14.0, 36.5, 10.2, 0.12),
        (34.0, 18.0, 9.2, -0.12), (-46.0, -10.0, 9.0, 0.14), (26.0, -24.0, 8.8, -0.10),
    ]):
        add_cone(f"Palm_Trunk_{pi}", 0.32, 0.16, h, (cx_p, cy_p, h * 0.5), mats["bark"], col_trees, rot=(0, lean, 0), segs=10)
        tx_top = cx_p + math.sin(lean) * h * 0.48
        tz_top = h * 0.98
        palm_clusters = []
        for fi in range(8):
            ang = fi * (2 * math.pi / 8)
            for seg_d in (0.9, 2.0):
                palm_clusters.append((math.cos(ang) * seg_d, math.sin(ang) * seg_d, tz_top - seg_d * 0.28, 0.95, (1.2, 1.0, 0.72)))
        add_leaf_sprig_canopy(f"Palm_Crown_{pi}", palm_clusters, mats["leaf_sun"], col_trees, origin=(tx_top, cy_p, 0.0), seed=400 + pi)

    # Distant Tropical Treeline Framing the Horizon (Eliminates bare flat horizon!)
    horizon_spots = [
        (-54, 42), (-40, 46), (-26, 48), (-10, 49), (8, 49), (24, 48), (39, 44), (50, 34),
        (52, 18), (52, 2), (52, -14), (-58, 28), (-58, 12), (-58, -8), (-56, -24),
    ]
    for hi, (hx_t, hy_t) in enumerate(horizon_spots):
        h_tr = rng.uniform(3.2, 5.2)
        add_cone(f"HorizonTrunk_{hi}", 0.45, 0.22, h_tr, (hx_t, hy_t, h_tr * 0.5), mats["bark"], col_trees, segs=8)
        cl = [(rng.uniform(-1.8, 1.8), rng.uniform(-1.8, 1.8), h_tr + rng.uniform(0.4, 2.2), rng.uniform(1.4, 2.2), (1.2, 1.2, 0.9)) for _ in range(9)]
        add_leaf_sprig_canopy(f"HorizonCanopy_{hi}", cl, mats["leaf_shade"] if hi % 2 else mats["leaf_sun"], col_trees, origin=(hx_t, hy_t, 0.0), seed=700 + hi)


# ==============================================================================
# DISTRICT 4: GATE, BAMBOO FENCE, MONE ZAY TAN, TEASHOP & COMIC STREET
# ==============================================================================
def build_district_4_town_street(col_gate, col_town, mats):
    gy = -14.0
    # Ornate Brick Entrance Gate Pillars & Lanterns
    for side, px in (("L", -4.2), ("R", 4.2)):
        add_box(f"Gate_Pillar_{side}", (1.15, 1.15, 4.2), (px, gy, 2.1), mats["brick"], col_gate, bevel=0.035, tile_m=1.6)
        add_box(f"Gate_Cap_{side}", (1.42, 1.42, 0.32), (px, gy, 4.32), mats["plaster"], col_gate, bevel=0.025)
        add_sphere(f"Gate_Lantern_{side}", 0.22, (px, gy, 4.68), mats["bulb_glow"], col_gate, subdiv=1)

    # Bamboo-and-Brick Perimeter Fence (Style 4 iconic bamboo & brick craftsmanship!)
    # Keep invisible/collision-aligned base curb + bamboo fence spans + periodic brick piers!
    add_box("CampusWall_WestBase", (44.0, 0.50, 0.52), (-26.8, gy, 0.26), mats["brick"], col_gate, tile_m=1.8)
    add_box("CampusWall_WestBamboo", (44.0, 0.24, 1.50), (-26.8, gy, 1.25), mats["bamboo"], col_gate, tile_m=2.0)
    add_box("CampusWall_WestTopRail", (44.0, 0.30, 0.10), (-26.8, gy, 2.02), mats["wood_dark"], col_gate)

    add_box("CampusWall_EastBase", (36.0, 0.50, 0.52), (22.8, gy, 0.26), mats["brick"], col_gate, tile_m=1.8)
    add_box("CampusWall_EastBamboo", (36.0, 0.24, 1.50), (22.8, gy, 1.25), mats["bamboo"], col_gate, tile_m=2.0)
    add_box("CampusWall_EastTopRail", (36.0, 0.30, 0.10), (22.8, gy, 2.02), mats["wood_dark"], col_gate)

    for bpx in (-42.0, -34.0, -26.0, -18.0, -10.0, 10.0, 18.0, 26.0, 34.0):
        add_box(f"FencePier_{bpx}", (0.62, 0.62, 2.25), (bpx, gy, 1.12), mats["brick"], col_gate, bevel=0.02, tile_m=1.6)

    # Open Wrought-Iron Vertical Bar Swing Gates
    for side, gx_w, ang_deg in (("L", -5.8, 72.0), ("R", 5.8, -72.0)):
        add_box(f"Gate_FrameTop_{side}", (3.6, 0.10, 0.10), (gx_w, gy + 1.5, 2.12), mats["iron"], col_gate, rot=(0, 0, math.radians(ang_deg)))
        add_box(f"Gate_FrameBot_{side}", (3.6, 0.10, 0.10), (gx_w, gy + 1.5, 0.22), mats["iron"], col_gate, rot=(0, 0, math.radians(ang_deg)))
        rm_g = Matrix.Rotation(math.radians(ang_deg), 3, "Z")
        for bi in range(-5, 6):
            p_bar = rm_g @ Vector((bi * 0.32, 0, 0)) + Vector((gx_w, gy + 1.5, 1.17))
            add_cyl(f"Gate_Bar_{side}_{bi}", 0.022, 1.88, p_bar, mats["iron"], col_gate, segs=6)

    # Bougainvillea Leafy Sprig Bushes spilling over the perimeter fence!
    for bi, (bx_b, by_b) in enumerate([(-12.0, gy + 0.3), (-24.0, gy + 0.3), (12.0, gy + 0.3), (26.0, gy + 0.3)]):
        add_leaf_sprig_canopy(
            f"WallBoug_{bi}",
            [(-0.45, 0, 0, 0.58, (1.1, 1.0, 0.8)), (0.0, -0.1, 0.2, 0.64, (1.1, 1.0, 0.8)), (0.45, 0, 0, 0.56, (1.1, 1.0, 0.8))],
            mats["bougainvillea_card"],
            col_gate,
            origin=(bx_b, by_b, 1.85),
            seed=500 + bi,
        )

    # Paved Town Road + Sculpted Cobble Sidewalks
    add_box("TownRoad_Asphalt", (104.0, 8.2, 0.04), (0.0, -21.0, 0.005), mats["road_asphalt"], col_town, tile_m=4.0)
    add_box("TownSidewalk_N", (98.0, 2.8, 0.08), (-2.0, -15.6, 0.03), mats["cobble"], col_town, tile_m=2.2)
    add_box("TownSidewalk_S", (98.0, 3.2, 0.08), (-2.0, -26.5, 0.03), mats["cobble"], col_town, tile_m=2.2)

    # === 1. DETAILED MONE ZAY TAN SNACK STALLS WITH WHEELS, CANDY JARS & HANGING SNACKS ===
    for si, (sx, sy) in enumerate([(8.8, -11.5), (12.8, -11.5)]):
        add_box(f"MZT_Table_{si}", (2.8, 1.15, 0.09), (sx, sy, 0.82), mats["wood_warm"], col_town, bevel=0.012)
        add_box(f"MZT_Apron_{si}", (2.6, 0.98, 0.56), (sx, sy, 0.50), mats["house_blue"] if si == 0 else mats["house_orange"], col_town, bevel=0.01)
        # Cart wheels on ends
        for wx_o in (-1.35, 1.35):
            add_cyl(f"MZT_Wheel_{si}_{wx_o}", 0.28, 0.06, (sx + wx_o, sy - 0.25, 0.28), mats["wood_dark"], col_town, rot=(0, math.radians(90), 0), segs=16)
        for px in (-1.28, 1.28):
            for py in (-0.48, 0.48):
                add_cyl(f"MZT_Post_{si}_{px}_{py}", 0.04, 2.45, (sx + px, sy + py, 1.22), mats["wood_dark"], col_town, segs=10)
        add_box(f"MZT_Canopy_{si}", (3.2, 1.85, 0.08), (sx, sy, 2.48), mats["zinc_roof"], col_town, rot=(math.radians(-10), 0, 0), tile_m=1.5)
        add_sphere(f"MZT_Bulb_{si}", 0.09, (sx, sy - 0.15, 2.22), mats["bulb_glow"], col_town, subdiv=1)
        add_cyl(f"MZT_Pot_{si}", 0.28, 0.32, (sx - 0.72, sy, 1.00), mats["iron"], col_town, segs=16)
        # Glass Candy Jars with colorful sweets inside!
        for ji, (jx_o, j_mat) in enumerate([(-0.12, mats["marble_red"]), (0.32, mats["flower_gold"]), (0.76, mats["marble_green"])]):
            add_cyl(f"MZT_JarGlass_{si}_{ji}", 0.14, 0.30, (sx + jx_o, sy - 0.05, 1.02), mats["glass_clear"], col_town, segs=16)
            add_cyl(f"MZT_JarCap_{si}_{ji}", 0.12, 0.04, (sx + jx_o, sy - 0.05, 1.18), mats["house_red"], col_town, segs=14)
            for ci in range(4):
                add_sphere(f"MZT_Candy_{si}_{ji}_{ci}", 0.045, (sx + jx_o + (ci % 2 - 0.5) * 0.06, sy - 0.05, 0.92 + ci * 0.04), j_mat, col_town, subdiv=1)
        # Hanging colorful snack sachets curtain!
        add_sign_panel(f"MZT_SnackHang_{si}", 1.4, 0.85, (sx + 0.3, sy - 0.58, 1.92), (0, 0, 0), mats["snack_sachets"], col_town)
        for sti, stx in enumerate((-0.7, 0.5)):
            add_box(f"MZT_Stool_{si}_{sti}", (0.45, 0.30, 0.32), (sx + stx, sy - 1.15, 0.16), mats["wood_warm"], col_town, bevel=0.01)

    # Burmese `မုန့်ဈေးတန်း` signboard on Stall 0!
    add_sign_panel("Sign_MoneZay", 2.5, 0.62, (8.8, -12.15, 0.54), (0, 0, 0), mats["sign_monezay"], col_town, frame_mat=mats["wood_dark"])

    # === 2. TRADITIONAL `ပျဉ်ထောင်အိမ်` STREET TEASHOP WITH FESTOON STRING LIGHTS ===
    tx, ty = -9.0, -31.5
    add_box("Teashop_Plinth", (10.5, 7.2, 0.24), (tx, ty, 0.12), mats["cobble"], col_town, tile_m=2.2)
    add_box("Teashop_BackWall", (9.8, 0.28, 3.6), (tx, ty - 2.9, 2.04), mats["teak_planks"], col_town, tile_m=2.2)
    add_box("Teashop_SideW", (0.28, 6.2, 3.6), (tx - 4.8, ty + 0.1, 2.04), mats["teak_planks"], col_town, tile_m=2.2)
    add_box("Teashop_SideE", (0.28, 6.2, 3.6), (tx + 4.8, ty + 0.1, 2.04), mats["teak_planks"], col_town, tile_m=2.2)
    add_box("Teashop_InteriorDark", (9.4, 0.2, 3.4), (tx, ty - 2.6, 1.94), mats["wood_dark"], col_town)
    add_box("Teashop_2F_Wall", (9.8, 6.2, 2.8), (tx, ty + 0.1, 5.2), mats["plaster"], col_town, tile_m=3.0)
    add_window_unit("Teashop_2F_WinL", (tx - 2.4, ty + 3.22, 5.1), math.radians(180), mats, col_town, has_flowerbox=True)
    add_window_unit("Teashop_2F_WinR", (tx + 2.4, ty + 3.22, 5.1), math.radians(180), mats, col_town, has_flowerbox=True)
    add_box("Teashop_RoofN", (11.2, 4.4, 0.14), (tx, ty + 2.0, 7.1), mats["zinc_roof"], col_town, rot=(math.radians(-18), 0, 0), tile_m=2.0)
    add_box("Teashop_RoofS", (11.2, 4.4, 0.14), (tx, ty - 1.8, 7.1), mats["zinc_roof"], col_town, rot=(math.radians(18), 0, 0), tile_m=2.0)
    add_box("Teashop_Ridge", (11.3, 0.34, 0.18), (tx, ty + 0.1, 7.78), mats["roof_dark"], col_town)

    add_box("Teashop_Awning", (10.6, 3.4, 0.10), (tx, ty + 4.5, 3.25), mats["zinc_roof"], col_town, rot=(math.radians(-12), 0, 0), tile_m=1.8)
    for apx in (-4.8, -1.6, 1.6, 4.8):
        add_cyl(f"Teashop_Post_{apx}", 0.08, 2.95, (tx + apx, ty + 5.8, 1.52), mats["wood_dark"], col_town, segs=10)
    add_sign_panel("Sign_Teashop", 5.8, 1.45, (tx, ty + 5.95, 3.85), (0, 0, math.radians(180)), mats["sign_teashop"], col_town, frame_mat=mats["wood_dark"])

    # Warm Festoon String Lights Draped Across Teashop Front & Inside!
    add_festoon_lights("Teashop_FestoonFront", (tx - 4.8, ty + 5.75, 2.92), (tx + 4.8, ty + 5.75, 2.92), 0.35, 9, mats, col_town)
    add_festoon_lights("Teashop_FestoonInner", (tx - 4.6, ty + 3.4, 3.05), (tx + 4.6, ty + 3.4, 3.05), 0.28, 7, mats, col_town)

    # Tea Brewing Counter + Teak Interior Wall Shelves + Pastry Glass Cabinet + Glowing Stove!
    add_box("Teashop_InteriorPanel", (9.4, 0.12, 3.4), (tx, ty - 2.6, 1.94), mats["teak_planks"], col_town, tile_m=2.2)
    for sy_s in (1.35, 2.15):
        add_box(f"Teashop_WallShelf_{sy_s}", (4.2, 0.36, 0.06), (tx - 2.2, ty - 2.4, sy_s), mats["wood_warm"], col_town)
        for ji in range(5):
            add_cyl(f"Teashop_ShelfCan_{sy_s}_{ji}", 0.09, 0.20, (tx - 3.6 + ji * 0.65, ty - 2.4, sy_s + 0.14), mats["house_red"] if ji % 2 else mats["gold"], col_town, segs=10)

    add_box("Teashop_Counter", (4.0, 0.94, 0.94), (tx - 2.4, ty + 2.6, 0.71), mats["teak_planks"], col_town, bevel=0.015, tile_m=1.6)
    add_box("Teashop_CounterTop", (4.12, 1.02, 0.06), (tx - 2.4, ty + 2.6, 1.20), mats["wood_warm"], col_town, bevel=0.012)
    add_box("Teashop_PastryCase", (1.15, 0.62, 0.44), (tx - 1.1, ty + 2.6, 1.45), mats["glass_clear"], col_town, bevel=0.01)
    for si in range(3):
        add_cone(f"Teashop_Samosa_{si}", 0.07, 0.01, 0.09, (tx - 1.35 + si * 0.25, ty + 2.6, 1.30), mats["flower_gold"], col_town, segs=4)
    add_cyl("Teashop_Stove", 0.24, 0.20, (tx - 3.3, ty + 2.6, 1.32), mats["iron"], col_town, segs=14)
    add_sphere("Teashop_EmberGlow", 0.14, (tx - 3.3, ty + 2.6, 1.34), mats["bulb_glow"], col_town, scale=(1.0, 1.0, 0.5), subdiv=1)
    add_cyl("Teashop_Kettle", 0.21, 0.32, (tx - 3.3, ty + 2.6, 1.56), mats["iron"], col_town, segs=14)
    for ci in range(4):
        add_cyl(f"Teashop_MilkCan_{ci}", 0.07, 0.14, (tx - 2.3 + ci * 0.16, ty + 2.6, 1.30), mats["chalk"], col_town, segs=12)
    add_sphere("Teashop_Lamp", 0.10, (tx, ty + 4.4, 2.85), mats["bulb_glow"], col_town, subdiv=1)
    for ti, (tbx, tby) in enumerate([(tx + 0.6, ty + 3.6), (tx + 3.2, ty + 3.6), (tx + 0.6, ty + 5.1), (tx + 3.2, ty + 5.1)]):
        add_box(f"TeaTable_{ti}", (0.85, 0.85, 0.05), (tbx, tby, 0.52), mats["wood_warm"], col_town, bevel=0.01)
        add_cyl(f"TeaTableLeg_{ti}", 0.06, 0.48, (tbx, tby, 0.26), mats["wood_dark"], col_town, segs=8)
        for ci, (cx_c, cy_c) in enumerate(((-0.18, -0.14), (0.16, 0.15))):
            add_cyl(f"TeaCup_{ti}_{ci}", 0.042, 0.055, (tbx + cx_c, tby + cy_c, 0.58), mats["chalk"], col_town, segs=10)
        for sx_o, sy_o in ((-0.55, 0), (0.55, 0), (0, -0.55), (0, 0.55)):
            add_box(f"TeaStool_{ti}_{sx_o}_{sy_o}", (0.28, 0.28, 0.32), (tbx + sx_o, tby + sy_o, 0.18), mats["house_red"] if ti % 2 == 0 else mats["house_blue"], col_town, bevel=0.015)

    # === 3. COMIC RENTAL SHOP (`မိုးသောက်ပန်း`) ===
    cx_s, cy_s = 5.5, -31.5
    add_box("ComicShop_Plinth", (8.8, 7.0, 0.24), (cx_s, cy_s, 0.12), mats["cobble"], col_town, tile_m=2.2)
    add_box("ComicShop_BackWall", (8.2, 0.28, 3.6), (cx_s, cy_s - 2.9, 2.04), mats["teak_planks"], col_town, tile_m=2.2)
    add_box("ComicShop_SideW", (0.28, 6.0, 3.6), (cx_s - 4.0, cy_s + 0.1, 2.04), mats["teak_planks"], col_town, tile_m=2.2)
    add_box("ComicShop_SideE", (0.28, 6.0, 3.6), (cx_s + 4.0, cy_s + 0.1, 2.04), mats["teak_planks"], col_town, tile_m=2.2)
    add_box("ComicShop_RoofN", (9.4, 4.2, 0.14), (cx_s, cy_s + 1.9, 4.45), mats["zinc_roof"], col_town, rot=(math.radians(-16), 0, 0), tile_m=2.0)
    add_box("ComicShop_RoofS", (9.4, 4.2, 0.14), (cx_s, cy_s - 1.7, 4.45), mats["zinc_roof"], col_town, rot=(math.radians(16), 0, 0), tile_m=2.0)
    add_box("ComicShop_Ridge", (9.5, 0.32, 0.16), (cx_s, cy_s + 0.1, 5.05), mats["roof_dark"], col_town)
    add_box("ComicShop_Awning", (8.6, 2.8, 0.08), (cx_s, cy_s + 4.0, 3.05), mats["house_blue"], col_town, rot=(math.radians(-14), 0, 0))
    add_sign_panel("Sign_ComicShop", 5.8, 1.45, (cx_s, cy_s + 5.2, 3.65), (0, 0, math.radians(180)), mats["sign_comicshop"], col_town, frame_mat=mats["wood_dark"])
    add_festoon_lights("ComicShop_Festoon", (cx_s - 4.0, cy_s + 5.1, 2.82), (cx_s + 4.0, cy_s + 5.1, 2.82), 0.25, 6, mats, col_town)
    for ki, kx in enumerate((-2.2, 0.0, 2.2)):
        add_sign_panel(f"ComicShelf_{ki}", 1.9, 2.2, (cx_s + kx, cy_s + 2.2, 1.45), (0, 0, math.radians(180)), mats["comic_shelf"], col_town, frame_mat=mats["wood_dark"])
    add_box("ComicShop_LedgerDesk", (1.8, 0.70, 0.85), (cx_s - 2.6, cy_s + 3.6, 0.62), mats["wood_warm"], col_town, bevel=0.012)

    # === 4. NEIGHBORHOOD WOODEN HOUSES ===
    for hi, (hx, hy, hm_top) in enumerate([(-23.0, -32.0, mats["school_green"]), (18.5, -32.0, mats["plaster"]), (31.0, -32.0, mats["house_yellow"])]):
        add_box(f"House_{hi}_Plinth", (8.4, 6.8, 0.35), (hx, hy, 0.18), mats["brick"], col_town, tile_m=1.8)
        add_box(f"House_{hi}_GF", (7.8, 6.0, 3.2), (hx, hy, 1.95), mats["teak_planks"], col_town, tile_m=2.2)
        add_box(f"House_{hi}_2F", (8.2, 6.4, 2.8), (hx, hy, 4.95), hm_top, col_town, tile_m=3.0)
        add_box(f"House_{hi}_RoofN", (9.2, 4.2, 0.14), (hx, hy + 1.8, 6.8), mats["zinc_roof"], col_town, rot=(math.radians(-18), 0, 0), tile_m=2.0)
        add_box(f"House_{hi}_RoofS", (9.2, 4.2, 0.14), (hx, hy - 1.8, 6.8), mats["zinc_roof"], col_town, rot=(math.radians(18), 0, 0), tile_m=2.0)
        add_box(f"House_{hi}_Ridge", (9.3, 0.32, 0.16), (hx, hy, 7.45), mats["roof_dark"], col_town)
        add_box(f"House_{hi}_Door", (1.15, 0.10, 2.15), (hx, hy + 3.02, 1.42), mats["school_green"], col_town)
        add_window_unit(f"House_{hi}_WinGF", (hx - 2.1, hy + 3.04, 2.0), math.radians(180), mats, col_town, has_flowerbox=True)
        add_window_unit(f"House_{hi}_Win2F", (hx, hy + 3.24, 4.8), math.radians(180), mats, col_town, has_flowerbox=True)

    # === 5. SHIMMERING CREEK, STONE BRIDGE & PAPER BOATS ===
    add_box("Town_CreekWater", (6.8, 86.0, 0.04), (43.5, 0.0, -0.04), mats["puddle"], col_town)
    add_box("Town_StoneBridge", (8.6, 8.8, 0.45), (43.5, -21.0, 0.25), mats["cobble"], col_town, bevel=0.05, tile_m=2.0)
    for bside in (-4.1, 4.1):
        add_box(f"Bridge_Parapet_{bside}", (8.6, 0.35, 0.95), (43.5, -21.0 + bside, 0.85), mats["brick"], col_town, tile_m=1.8)
    for pbi, pby in enumerate((-15.0, -18.5, -25.0)):
        add_cone(f"PaperBoat_{pbi}", 0.28, 0.05, 0.22, (42.8 + (pbi % 2) * 1.1, pby, 0.08), mats["chalk"], col_town, rot=(math.radians(180), 0, 0.3 * pbi), segs=4, smooth=False)

    # === 6. WOODEN UTILITY POLES & SAGGING OVERHEAD CATENARY WIRES ===
    pole_xs = [-42.0, -28.0, -14.0, 0.0, 14.0, 28.0, 38.0]
    for p_i, ux in enumerate(pole_xs):
        add_cyl(f"UtilPole_{p_i}", 0.12, 6.8, (ux, -16.8, 3.4), mats["wood_dark"], col_town, segs=8)
        add_box(f"UtilArm_{p_i}", (0.12, 1.1, 0.12), (ux, -16.8, 6.4), mats["wood_warm"], col_town)
    for p_i in range(len(pole_xs) - 1):
        x0, x1 = pole_xs[p_i], pole_xs[p_i + 1]
        for wy_o in (-0.38, 0.38):
            add_cyl(f"PowerWire_{p_i}_{wy_o}", 0.015, x1 - x0, ((x0 + x1) * 0.5, -16.8 + wy_o, 6.32), mats["tire"], col_town, rot=(0, math.radians(90), 0), segs=6)


# ==============================================================================
# PIXAR-STYLIZED SCHOOLMATES, CROUCHED MARBLE PLAYERS & ATMOSPHERE
# ==============================================================================
def build_npcs_and_atmosphere(col_atmos, mats):
    rng = random.Random(2026)
    for i in range(36):
        mx = rng.uniform(-38.0, 32.0)
        my = rng.uniform(-24.0, 18.0)
        mz = rng.uniform(1.4, 4.2)
        add_box(f"PadaukPetal_{i}", (0.05, 0.03, 0.008), (mx, my, mz), mats["flower_gold"], col_atmos, rot=(rng.uniform(0, 3), rng.uniform(0, 3), rng.uniform(0, 3)))

    # Grass Tufts & Fallen Leaves along Plinth Edges, Banyan Roots & Fence Bases
    tuft_locs = [
        (-18.8, 21.6), (-11.5, 21.6), (-4.6, 21.6), (4.6, 21.6), (12.2, 21.6), (18.8, 21.6),
        (19.6, 14.5), (19.6, 8.2), (-16.8, 16.5), (-16.8, 9.5),
        (28.5, 0.5), (32.8, 1.2), (33.5, -2.5), (27.8, -3.4),
        (-16.0, -13.4), (-8.5, -13.4), (7.0, -13.4), (16.0, -13.4), (24.0, -13.4),
    ]
    tuft_clusters = [(gx_t, gy_t, 0.20, 0.38, (1.1, 1.0, 0.72)) for gx_t, gy_t in tuft_locs]
    add_leaf_sprig_canopy("Campus_EdgeGrassTufts", tuft_clusters, mats["leaf_shade"], col_atmos, origin=(0, 0, 0), seed=808)

    for li in range(32):
        lx = rng.uniform(22.0, 36.0)
        ly = rng.uniform(-8.0, 4.0)
        add_box(f"FallenLeaf_{li}", (0.09, 0.05, 0.01), (lx, ly, 0.006), mats["wood_warm"] if li % 2 else mats["flower_gold"], col_atmos, rot=(0, 0, rng.uniform(0, 6.28)))

    def add_pixar_student_npc(name, pos, yaw_deg, shirt_mat, longyi_mat, cap_mat=None, crouched=False):
        x, y, z = pos
        rm = Matrix.Rotation(math.radians(yaw_deg), 3, "Z")

        def p(dx, dy, dz):
            v = rm @ Vector((dx, dy, dz))
            return (x + v.x, y + v.y, z + v.z)

        z_head = 0.74 if crouched else 1.08

        if crouched:
            # Crouched marble-player posture with bent knees & arms reaching toward marbles!
            add_cone(f"{name}_Longyi", 0.17, 0.13, 0.24, p(0, 0.06, 0.18), longyi_mat, col_atmos, rot=(math.radians(18), 0, math.radians(yaw_deg)), segs=18)
            for sgn in (-1, 1):
                add_sphere(f"{name}_Knee_{sgn}", 0.068, p(sgn * 0.10, -0.09, 0.20), longyi_mat, col_atmos, scale=(0.95, 1.35, 1.0), subdiv=1)
                add_cyl(f"{name}_Shin_{sgn}", 0.032, 0.18, p(sgn * 0.10, -0.05, 0.10), mats["skin_npc"], col_atmos, rot=(math.radians(-18), 0, math.radians(yaw_deg)), segs=10)
                add_box(f"{name}_Shoe_{sgn}", (0.085, 0.18, 0.024), p(sgn * 0.10, -0.04, 0.014), mats["slate_blue"], col_atmos, rot=(0, 0, math.radians(yaw_deg)), bevel=0.006)
                add_cyl(f"{name}_Arm_{sgn}", 0.032, 0.27, p(sgn * 0.13, -0.14, 0.34), mats["skin_npc"], col_atmos, rot=(math.radians(48), math.radians(sgn * 10), math.radians(yaw_deg)), segs=10)
            add_cyl(f"{name}_Shirt", 0.132, 0.29, p(0, -0.03, 0.45), shirt_mat, col_atmos, rot=(math.radians(28), 0, math.radians(yaw_deg)), segs=16)
        else:
            for sgn in (-1, 1):
                add_cyl(f"{name}_Leg_{sgn}", 0.036, 0.34, p(sgn * 0.08, 0, 0.17), mats["skin_npc"], col_atmos, segs=10)
                add_box(f"{name}_Shoe_{sgn}", (0.085, 0.18, 0.024), p(sgn * 0.08, -0.04, 0.014), mats["slate_blue"], col_atmos, rot=(0, 0, math.radians(yaw_deg)), bevel=0.006)
            add_cone(f"{name}_Longyi", 0.168, 0.136, 0.41, p(0, 0, 0.42), longyi_mat, col_atmos, segs=18)
            add_cyl(f"{name}_Shirt", 0.132, 0.32, p(0, 0, 0.74), shirt_mat, col_atmos, segs=16)
            add_cyl(f"{name}_Collar", 0.072, 0.045, p(0, 0, 0.90), shirt_mat, col_atmos, segs=14)
            for sgn in (-1, 1):
                add_sphere(f"{name}_Sleeve_{sgn}", 0.046, p(sgn * 0.136, 0, 0.83), shirt_mat, col_atmos, scale=(1.0, 1.0, 1.3), subdiv=1)
                add_cyl(f"{name}_Arm_{sgn}", 0.032, 0.28, p(sgn * 0.165, -0.03, 0.65), mats["skin_npc"], col_atmos, rot=(math.radians(16), math.radians(sgn * 10), math.radians(yaw_deg)), segs=10)
                add_sphere(f"{name}_Hand_{sgn}", 0.032, p(sgn * 0.185, -0.065, 0.50), mats["skin_npc"], col_atmos, scale=(0.8, 0.9, 1.1), subdiv=1)

        # Pixar head + ears + refined eyes + subtle flush thanaka + tousled hair!
        hy_off = -0.11 if crouched else 0.0
        add_sphere(f"{name}_Head", 0.155, p(0, hy_off, z_head), mats["skin_npc"], col_atmos, scale=(1.02, 0.98, 1.04), subdiv=2)
        for sgn in (-1, 1):
            add_sphere(f"{name}_Ear_{sgn}", 0.028, p(sgn * 0.155, hy_off + 0.01, z_head - 0.01), mats["skin_npc"], col_atmos, scale=(0.45, 0.8, 1.2), subdiv=1)
            add_sphere(f"{name}_EyeW_{sgn}", 0.018, p(sgn * 0.052, hy_off - 0.140, z_head + 0.010), mats["chalk"], col_atmos, scale=(1.0, 0.42, 1.08), subdiv=1)
            add_sphere(f"{name}_EyeD_{sgn}", 0.012, p(sgn * 0.051, hy_off - 0.145, z_head + 0.010), mats["tire"], col_atmos, scale=(1.0, 0.40, 1.08), subdiv=1)
            add_sphere(f"{name}_Thanaka_{sgn}", 0.028, p(sgn * 0.088, hy_off - 0.118, z_head - 0.034), mats["thanaka_npc"], col_atmos, scale=(1.0, 0.25, 0.85), subdiv=1, rot=(0, 0, math.radians(yaw_deg - sgn * 32)))
        add_sphere(f"{name}_Hair", 0.160, p(0, hy_off + 0.022, z_head + 0.032), mats["hair_npc"], col_atmos, scale=(1.04, 1.02, 0.95), subdiv=2)
        for bx_o, bz_o in ((-0.04, 0.10), (0.02, 0.11), (0.06, 0.09)):
            add_sphere(f"{name}_Bangs_{bx_o}", 0.048, p(bx_o, hy_off - 0.118, z_head + bz_o), mats["hair_npc"], col_atmos, scale=(1.1, 0.75, 0.8), subdiv=1)
        if cap_mat is not None:
            add_sphere(f"{name}_Cap", 0.168, p(0, hy_off - 0.01, z_head + 0.072), cap_mat, col_atmos, scale=(1.05, 1.12, 0.60), subdiv=2)

    add_pixar_student_npc("NPC_QuadStudent1", (-3.4, 13.0, 0.0), -30.0, mats["chalk"], mats["pahso_plaid"])
    add_pixar_student_npc("NPC_2F_BalconyKid", (-6.2, 22.8, 4.20), 10.0, mats["chalk"], mats["school_green"])
    add_pixar_student_npc("NPC_FootballStriker", (-33.0, 4.0, 0.0), -90.0, mats["house_yellow"], mats["school_green"], cap_mat=mats["house_blue"])
    add_pixar_student_npc("NPC_FootballKeeper", (-34.5, 17.8, 0.0), 180.0, mats["house_red"], mats["school_green"])
    # Three crouched friends shooting Gaw Li marbles under the Banyan shade (just like Style 4 concept!)
    add_pixar_student_npc("NPC_MarblesPlayer1", (26.6, -2.0, 0.0), -115.0, mats["chalk"], mats["pahso_plaid"], crouched=True)
    add_pixar_student_npc("NPC_MarblesPlayer2", (24.4, -2.1, 0.0), 110.0, mats["chalk"], mats["school_green"], crouched=True)
    add_pixar_student_npc("NPC_MarblesPlayer3", (25.5, -1.2, 0.0), 180.0, mats["chalk"], mats["pahso_plaid"], crouched=True)
    add_pixar_student_npc("NPC_TeashopPatron", (-8.0, -26.8, 0.24), 175.0, mats["house_orange"], mats["pahso_plaid"])
    add_pixar_student_npc("NPC_ComicReader", (5.5, -27.2, 0.24), 175.0, mats["chalk"], mats["school_green"], cap_mat=mats["house_red"])

    # Sleepy Schoolyard Puppy beside Main School Steps
    px, py = 4.2, 20.8
    add_sphere("Puppy_Body", 0.20, (px, py, 0.14), mats["puppy_gold"], col_atmos, scale=(1.28, 0.96, 0.72), subdiv=2)
    add_sphere("Puppy_Head", 0.13, (px - 0.18, py - 0.05, 0.19), mats["puppy_gold"], col_atmos, subdiv=2)
    add_sphere("Puppy_Nose", 0.032, (px - 0.30, py - 0.06, 0.18), mats["tire"], col_atmos, subdiv=1)
    for es, ey_o in (("L", 0.09), ("R", -0.09)):
        add_sphere(f"Puppy_Ear_{es}", 0.05, (px - 0.19, py - 0.05 + ey_o, 0.23), mats["wood_dark"], col_atmos, scale=(0.8, 0.5, 1.45), subdiv=1)


# ==============================================================================
# STYLE 4 PIXAR CINEMA GOLDEN-HOUR LIGHTING & CLEAN COMPOSITOR
# ==============================================================================
def setup_style4_lighting_and_cameras(col):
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

    world = bpy.data.worlds.new("MyanmarPixarGoldenSky")
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (1.00, 0.84, 0.60, 1.0)
    el1 = ramp.color_ramp.elements.new(0.14)
    el1.color = (0.72, 0.89, 0.96, 1.0)
    ramp.color_ramp.elements[-1].position = 0.48
    ramp.color_ramp.elements[-1].color = (0.28, 0.60, 0.94, 1.0)

    # Soft sunlit cumulus clouds above horizon
    c_noise = nt.nodes.new("ShaderNodeTexNoise")
    c_noise.inputs["Scale"].default_value = 3.2
    c_noise.inputs["Detail"].default_value = 4.0
    c_ramp = nt.nodes.new("ShaderNodeValToRGB")
    c_ramp.color_ramp.elements[0].position = 0.56
    c_ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    c_ramp.color_ramp.elements[1].position = 0.78
    c_ramp.color_ramp.elements[1].color = (0.65, 0.65, 0.65, 1.0)
    mix_c = nt.nodes.new("ShaderNodeMix")
    mix_c.data_type = "RGBA"
    mix_c.inputs[7].default_value = (1.0, 0.94, 0.84, 1.0)

    bg.inputs["Strength"].default_value = 0.95
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(tc.outputs["Generated"], c_noise.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(c_noise.outputs["Fac"], c_ramp.inputs["Fac"])
    nt.links.new(c_ramp.outputs["Color"], mix_c.inputs["Factor"])
    nt.links.new(ramp.outputs["Color"], mix_c.inputs[6])
    nt.links.new(mix_c.outputs[2], bg.inputs["Color"])
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    scene.world = world

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.05

    # 1. Warm Sun-Baked Late-Afternoon Key Sun (~24 deg elevation for dramatic shadows!)
    sun_d = bpy.data.lights.new("GoldenHourSun", type="SUN")
    sun_d.energy = 4.4
    sun_d.color = (1.0, 0.83, 0.56)
    sun_d.angle = math.radians(2.2)
    sun_o = bpy.data.objects.new("GoldenHourSun", sun_d)
    sun_o.location = (-20.0, -20.0, 20.0)
    sun_o.rotation_euler = (math.radians(65), math.radians(-14), math.radians(-42))
    link_obj(sun_o, col)

    # 2. Cool Sky Fill Bounce
    fill_d = bpy.data.lights.new("SkyBlueFill", type="AREA")
    fill_d.energy = 180.0
    fill_d.size = 45.0
    fill_d.color = (0.58, 0.82, 1.0)
    fill_o = bpy.data.objects.new("SkyBlueFill", fill_d)
    fill_o.location = (20.0, -15.0, 18.0)
    fill_o.rotation_euler = (math.radians(60), 0.0, math.radians(40))
    link_obj(fill_o, col)

    # 3. Warm Practical Lights inside Teashop, Comic Shop, Snack Stall & Classrooms
    for lname, lpos, energy, rad in [
        ("Light_TeashopWarm", (-9.0, -27.2, 2.7), 68.0, 1.2),
        ("Light_ComicShopWarm", (5.5, -27.8, 2.6), 48.0, 1.0),
        ("Light_MoneZayWarm", (10.5, -11.5, 2.1), 30.0, 0.7),
        ("Light_HallwayWarm", (0.0, 26.2, 2.5), 42.0, 1.0),
    ]:
        pl = bpy.data.lights.new(lname, type="POINT")
        pl.energy = energy
        pl.color = (1.0, 0.76, 0.40)
        pl.shadow_soft_size = rad
        po = bpy.data.objects.new(lname, pl)
        po.location = lpos
        link_obj(po, col)

    def add_cam(name, loc, target, lens=24.0, fstop=5.6):
        cd = bpy.data.cameras.new(name)
        cd.lens = lens
        cd.clip_end = 250.0
        cd.dof.use_dof = True
        cd.dof.focus_distance = (Vector(target) - Vector(loc)).length
        cd.dof.aperture_fstop = fstop
        co = bpy.data.objects.new(name, cd)
        co.location = loc
        direction = Vector(target) - Vector(loc)
        co.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        link_obj(co, col)
        return co

    # Hero Camera framing the walking Pixar student, colonial arches, banyan grove & gate!
    main_cam = add_cam("MainCamera", (0.4, 11.4, 1.85), (-2.8, 17.6, 1.25), lens=32.0, fstop=4.5)
    add_cam("Cam_SchoolQuadHero", (-12.5, -16.5, 7.2), (-2.0, 12.5, 2.2), lens=21.0, fstop=8.0)
    add_cam("Cam_AerialCampus", (-28.0, -48.0, 34.0), (-2.0, 2.0, 1.0), lens=24.0, fstop=11.0)
    add_cam("Cam_FootballStadium", (-21.0, -14.0, 6.2), (-36.0, 5.0, 0.8), lens=22.0, fstop=8.0)
    add_cam("Cam_TownTeashop", (-13.5, -17.5, 3.3), (-2.0, -29.5, 2.2), lens=21.0, fstop=6.3)
    scene.camera = main_cam

    # Clean Style-4 Pixar Compositor: Warm Golden Halation Glow + Crisp Color Balance (NO muddy grain!)
    scene.use_nodes = True
    ng = bpy.data.node_groups.new("Style4PixarCinema", "CompositorNodeTree")
    ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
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
    glare.inputs["Threshold"].default_value = 0.92
    glare.inputs["Strength"].default_value = 0.14
    glare.inputs["Size"].default_value = 0.50

    cb = ng.nodes.new("CompositorNodeColorBalance")
    sock_in(cb, "Lift", "RGBA").default_value = (0.99, 0.99, 1.01, 1.0)
    sock_in(cb, "Gamma", "RGBA").default_value = (1.02, 1.00, 0.97, 1.0)
    sock_in(cb, "Gain", "RGBA").default_value = (1.06, 1.02, 0.94, 1.0)

    ng.links.new(sock_out(rl, "Image", "RGBA"), sock_in(glare, "Image", "RGBA"))
    ng.links.new(sock_out(glare, "Image", "RGBA"), sock_in(cb, "Image", "RGBA"))
    ng.links.new(sock_out(cb, "Image", "RGBA"), out_n.inputs[0])

    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.shading.use_compositor = "ALWAYS"


def build_base_terrain(col, mats):
    add_box("OpenWorld_GroundEarth", (120.0, 100.0, 0.20), (-2.0, 2.0, -0.10), mats["courtyard_earth"], col, tile_m=4.0)
    add_box("OpenWorld_NorthLawn", (130.0, 22.0, 0.14), (-2.0, 46.0, -0.04), mats["emerald_turf"], col, tile_m=4.5)
    add_box("OpenWorld_WestLawn", (22.0, 110.0, 0.14), (-62.0, 2.0, -0.04), mats["emerald_turf"], col, tile_m=4.5)
    add_box("Path_GateToQuad", (5.4, 24.0, 0.02), (0.0, -2.0, 0.008), mats["cobble"], col, tile_m=2.2)
    add_box("Path_QuadToStadium", (16.0, 4.2, 0.02), (-10.0, 8.0, 0.008), mats["cobble"], col, tile_m=2.2)
    add_box("Path_QuadToBanyan", (14.0, 3.8, 0.02), (16.0, 2.0, 0.008), mats["cobble"], col, tile_m=2.2)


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
        # Full 1024px Tactile PBR Materials (Albedo + Normal + Roughness)
        "brick": make_pbr_tex_mat("Tex_BrickColonial", "brick_colonial", roughness=0.84, normal_strength=1.25),
        "plaster": make_pbr_tex_mat("Tex_PlasterCream", "plaster_cream", roughness=0.82, normal_strength=1.0),
        "teak_planks": make_pbr_tex_mat("Tex_TeakPlanks", "teak_planks", roughness=0.68, normal_strength=1.15),
        "zinc_roof": make_pbr_tex_mat("Tex_CorrugatedZinc", "corrugated_zinc", roughness=0.58, metallic=0.14, normal_strength=1.35),
        "emerald_turf": make_pbr_tex_mat("Tex_EmeraldTurf", "emerald_turf", roughness=0.86, normal_strength=0.9),
        "laterite_track": make_pbr_tex_mat("Tex_LateriteTrack", "laterite_track", roughness=0.86, normal_strength=1.0),
        "courtyard_earth": make_pbr_tex_mat("Tex_CourtyardEarth", "courtyard_earth", roughness=0.88, normal_strength=1.05),
        "road_asphalt": make_pbr_tex_mat("Tex_RoadAsphalt", "road_asphalt", roughness=0.86, normal_strength=0.95),
        "cobble": make_pbr_tex_mat("Tex_CobbleWalkway", "cobble_walkway", roughness=0.82, normal_strength=1.35),
        "bamboo": make_pbr_tex_mat("Tex_BambooFence", "bamboo_fence", roughness=0.70, normal_strength=1.25),
        "bark": make_pbr_tex_mat("Tex_BarkBanyan", "bark_banyan", roughness=0.88, normal_strength=1.40),
        "pahso_plaid": make_pbr_tex_mat("Tex_PahsoPlaid", "pahso_plaid", roughness=0.82, normal_strength=0.85),
        "comic_shelf": make_pbr_tex_mat("Tex_ComicShelf", "comic_shelf", roughness=0.70),
        "sign_school": make_pbr_tex_mat("Sign_School", "sign_school", roughness=0.55),
        "sign_teashop": make_pbr_tex_mat("Sign_Teashop", "sign_teashop", roughness=0.55),
        "sign_comicshop": make_pbr_tex_mat("Sign_ComicShop", "sign_comicshop", roughness=0.55),
        "sign_chalkboard": make_pbr_tex_mat("Sign_Chalkboard", "sign_chalkboard", roughness=0.85),
        "sign_monezay": make_pbr_tex_mat("Sign_MoneZay", "sign_monezay", roughness=0.60),

        # Alpha-Cutout Organic Foliage & Snack Sachets
        "leaf_shade": make_alpha_card_mat("Foliage_LeafShade", "foliage_leaf_sprig.png", tint=(0.56, 0.78, 0.56), roughness=0.66, subsurface=0.25),
        "leaf_sun": make_alpha_card_mat("Foliage_LeafSun", "foliage_leaf_sprig.png", tint=(1.0, 1.0, 0.88), roughness=0.56, subsurface=0.35),
        "bougainvillea_card": make_alpha_card_mat("Foliage_Bougainvillea", "bougainvillea_sprig.png", roughness=0.60, subsurface=0.28),
        "snack_sachets": make_alpha_card_mat("MZT_SnackSachets", "snack_sachets.png", roughness=0.45, subsurface=0.0),

        # Clean Tactile Accent Materials
        "school_green": make_clean_mat("School_SageGreen", (0.14, 0.43, 0.26), roughness=0.66),
        "wood_dark": make_clean_mat("Teak_Dark", (0.24, 0.13, 0.07), roughness=0.72),
        "wood_warm": make_clean_mat("Teak_Warm", (0.56, 0.33, 0.15), roughness=0.68),
        "interior_dark": make_clean_mat("Classroom_Interior", (0.022, 0.020, 0.024), roughness=0.95),
        "roof_dark": make_clean_mat("Roof_DarkCap", (0.48, 0.16, 0.12), roughness=0.58, metallic=0.18),
        "chalk": make_clean_mat("Chalk_White", (0.97, 0.95, 0.90), roughness=0.92),
        "mud_dark": make_clean_mat("Mud_Dark", (0.30, 0.18, 0.10), roughness=0.88),
        "red_clay_wet": make_clean_mat("RedClay_Wet", (0.58, 0.18, 0.09), roughness=0.26, coat=0.45),
        "terracotta": make_clean_mat("Clay_Pot", (0.74, 0.34, 0.19), roughness=0.72),
        "puddle": make_clean_mat("Stream_Puddle", (0.18, 0.32, 0.42), roughness=0.04, coat=1.0),
        "glass": make_clean_mat("Window_Glass", (0.07, 0.18, 0.28), roughness=0.04, metallic=0.22, coat=1.0),
        "glass_clear": make_clean_mat("CandyJar_Glass", (0.85, 0.94, 0.98), roughness=0.06, coat=1.0, alpha=0.34),
        "gold": make_clean_mat("Brass_Gold", (0.88, 0.64, 0.16), roughness=0.28, metallic=0.80),
        "iron": make_clean_mat("Iron_Metal", (0.24, 0.27, 0.31), roughness=0.40, metallic=0.85),
        "rope": make_clean_mat("Cotton_Rope", (0.90, 0.84, 0.68), roughness=0.92),
        "slate_blue": make_clean_mat("Slate_Blue", (0.24, 0.48, 0.70), roughness=0.58),
        "tire": make_clean_mat("Rubber_Tire", (0.08, 0.08, 0.09), roughness=0.78),
        "flower_gold": make_clean_mat("Padauk_Gold", (0.96, 0.74, 0.14), roughness=0.65),
        "bougainvillea": make_clean_mat("Bougainvillea_Pink", (0.90, 0.18, 0.48), roughness=0.65),
        "marble_blue": make_clean_mat("Marble_Blue", (0.18, 0.54, 0.92), roughness=0.06, coat=1.0),
        "marble_red": make_clean_mat("Marble_Red", (0.90, 0.22, 0.20), roughness=0.08, coat=0.95),
        "marble_green": make_clean_mat("Marble_Green", (0.14, 0.74, 0.36), roughness=0.06, coat=1.0),
        "bulb_glow": make_clean_mat("Tungsten_Bulb", (1.0, 0.88, 0.56), roughness=0.2, emission=(1.0, 0.76, 0.32), emission_strength=8.0),
        "puppy_gold": make_clean_mat("Puppy_Gold", (0.80, 0.50, 0.22), roughness=0.76),
        "skin_npc": make_clean_mat("NPC_Skin", (0.46, 0.25, 0.14), roughness=0.52, subsurface=0.04),
        "hair_npc": make_clean_mat("NPC_Hair", (0.025, 0.020, 0.018), roughness=0.55, coat=0.16),
        "thanaka_npc": make_clean_mat("NPC_Thanaka", (0.84, 0.68, 0.28), roughness=0.84),
        "house_orange": make_clean_mat("House_Anawrahta", (0.94, 0.44, 0.14), roughness=0.62),
        "house_yellow": make_clean_mat("House_Kyansittha", (0.96, 0.74, 0.16), roughness=0.62),
        "house_green": make_clean_mat("House_Bayinnaung", (0.16, 0.64, 0.32), roughness=0.62),
        "house_red": make_clean_mat("House_Alaungpaya", (0.86, 0.22, 0.20), roughness=0.62),
        "house_blue": make_clean_mat("House_Bandula", (0.22, 0.48, 0.80), roughness=0.62),
    }

    setup_style4_lighting_and_cameras(col_light)
    build_base_terrain(col_ground, mats)
    build_district_1_heritage_school(col_school, mats)
    build_district_2_football_stadium(col_field, mats)
    build_district_3_banyan_games_grove(col_trees, col_games, mats)
    build_district_4_town_street(col_gate, col_town, mats)
    build_npcs_and_atmosphere(col_atmos, mats)
    print("Style-4 Sun-Baked Tactile 3D Myanmar open world built successfully!")


if __name__ == "__main__":
    build_myanmar_world()
