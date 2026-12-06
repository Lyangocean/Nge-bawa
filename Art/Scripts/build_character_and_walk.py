"""Builds a chunky, painterly storybook-style 3D Myanmar schoolboy character
inspired by the uploaded concept sheet palette & proportions, with authentic
Myanmar A-Hpyu-A-Sein uniform, checkered Pahso, Thanaka, woven Shan satchel,
exploratory cap + brush, deterministic weights, and lively walk animation."""

import os
import math
import bpy
import bmesh
from mathutils import Vector, Matrix
from bpy_extras import anim_utils

ROOT = (
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    if "__file__" in globals()
    else "/Users/luekbrett/Documents/nge bawa"
)
TEX_DIR = os.path.join(ROOT, "Art", "Textures")


def make_tex_cloth_mat(name, filename, roughness=0.80):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*color_a, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    img = bpy.data.images.load(os.path.join(TEX_DIR, filename), check_existing=True)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.projection = 'FLAT'
    tex.extension = 'REPEAT'
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    mat.diffuse_color = (0.25, 0.45, 0.30, 1.0)
    return mat


def get_or_create_collection(name):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def remove_existing_character():
    if "Character_Student" in bpy.data.collections:
        col = bpy.data.collections["Character_Student"]
        for obj in list(col.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.collections.remove(col)
    for act_name in ("Student_WalkCycle", "Student_Idle", "Student_WorldWalk"):
        if act_name in bpy.data.actions:
            bpy.data.actions.remove(bpy.data.actions[act_name])


def make_painterly_mat(name, color_a, color_b=None, noise_scale=10.0, roughness=0.72, coat=0.0, subsurface=0.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    if color_b is None:
        color_b = tuple(max(0.0, c * 0.78) for c in color_a)
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*color_a, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Subsurface Weight" in bsdf.inputs and subsurface > 0:
        bsdf.inputs["Subsurface Weight"].default_value = subsurface
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.02

    tc = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 4.0
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = (*color_b, 1.0)
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = (*color_a, 1.0)
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    mat.diffuse_color = (*color_a, 1.0)
    return mat


def make_plaid_mat(name, col_main, col_stripe, col_accent, scale=22.0, roughness=0.80):
    """Creates an authentic Burmese checkered woven cloth shader (Pahso / Shan strap)."""
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*color_a, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness

    tc = nt.nodes.new("ShaderNodeTexCoord")
    wx = nt.nodes.new("ShaderNodeTexWave")
    wx.wave_type = 'BANDS'
    wx.bands_direction = 'X'
    wx.inputs["Scale"].default_value = scale
    wy = nt.nodes.new("ShaderNodeTexWave")
    wy.wave_type = 'BANDS'
    wy.bands_direction = 'Z'
    wy.inputs["Scale"].default_value = scale

    add_n = nt.nodes.new("ShaderNodeMath")
    add_n.operation = 'MULTIPLY_ADD'
    add_n.inputs[1].default_value = 0.5
    nt.links.new(tc.outputs["Object"], wx.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], wy.inputs["Vector"])
    nt.links.new(wx.outputs["Fac"], add_n.inputs[0])
    nt.links.new(wy.outputs["Fac"], add_n.inputs[2])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.30
    ramp.color_ramp.elements[0].color = (*col_main, 1.0)
    mid = ramp.color_ramp.elements.new(0.68)
    mid.color = (*col_stripe, 1.0)
    ramp.color_ramp.elements[-1].position = 0.92
    ramp.color_ramp.elements[-1].color = (*col_accent, 1.0)

    nt.links.new(add_n.outputs["Value"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    mat.diffuse_color = (*col_main, 1.0)
    return mat


def set_smooth(obj):
    for p in obj.data.polygons:
        p.use_smooth = True


def add_lofted_tube(bm, rings, cap_bottom=True, cap_top=True, mat_idx=0):
    ring_verts = []
    n_segs = rings[0][5]
    for (z, rx, ry, cx, cy, segs) in rings:
        verts = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            v = bm.verts.new((cx + rx * math.cos(a), cy + ry * math.sin(a), z))
            verts.append(v)
        ring_verts.append(verts)

    for r in range(len(ring_verts) - 1):
        r0, r1 = ring_verts[r], ring_verts[r + 1]
        for i in range(n_segs):
            j = (i + 1) % n_segs
            f = bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
            f.material_index = mat_idx

    if cap_bottom:
        f = bm.faces.new(list(reversed(ring_verts[0])))
        f.material_index = mat_idx
    if cap_top:
        f = bm.faces.new(ring_verts[-1])
        f.material_index = mat_idx
    return ring_verts


def add_capsule_limb(bm, p_top, p_bot, r_top, r_bot, rings_count=8, segs=14, mat_idx=0):
    p0 = Vector(p_top)
    p1 = Vector(p_bot)
    axis = (p1 - p0).normalized()
    up_ref = Vector((0, -1, 0)) if abs(axis.y) < 0.9 else Vector((1, 0, 0))
    u = axis.cross(up_ref).normalized()
    v = axis.cross(u).normalized()

    ring_verts = []
    for k in range(rings_count + 1):
        t = k / rings_count
        c = p0.lerp(p1, t)
        r = r_top * (1.0 - t) + r_bot * t
        verts = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            pos = c + (u * math.cos(a) + v * math.sin(a)) * r
            verts.append(bm.verts.new(pos))
        ring_verts.append(verts)

    for k in range(rings_count):
        r0, r1 = ring_verts[k], ring_verts[k + 1]
        for i in range(segs):
            j = (i + 1) % segs
            f = bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
            f.material_index = mat_idx

    f_top = bm.faces.new(ring_verts[0])
    f_top.material_index = mat_idx
    f_bot = bm.faces.new(list(reversed(ring_verts[-1])))
    f_bot.material_index = mat_idx


def create_armature(col):
    """Chunky 3.4-head storybook proportions (~1.26m tall, soles at Z=0)."""
    arm_data = bpy.data.armatures.new("MyanmarStudent_Armature")
    arm_obj = bpy.data.objects.new("MyanmarStudent_Armature", arm_data)
    col.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='EDIT')

    eb = arm_data.edit_bones

    def add_bone(name, head, tail, parent=None, connected=False, align_vec=(0, -1, 0)):
        b = eb.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        b.align_roll(Vector(align_vec))
        if parent is not None:
            b.parent = parent
            b.use_connect = connected
        return b

    root = add_bone("root", (0, 0, 0.0), (0, -0.25, 0.0), align_vec=(0, 0, 1))
    hips = add_bone("hips", (0, 0, 0.56), (0, 0, 0.65), parent=root)
    spine = add_bone("spine", (0, 0, 0.65), (0, 0, 0.76), parent=hips, connected=True)
    chest = add_bone("chest", (0, 0, 0.76), (0, 0, 0.88), parent=spine, connected=True)
    neck = add_bone("neck", (0, 0, 0.88), (0, 0, 0.93), parent=chest, connected=True)
    head = add_bone("head", (0, 0, 0.93), (0, 0, 1.26), parent=neck, connected=True)

    for side, sx in (("L", 1.0), ("R", -1.0)):
        sh = add_bone(f"shoulder.{side}", (sx * 0.04, 0, 0.84), (sx * 0.145, 0, 0.83), parent=chest)
        ua = add_bone(f"upper_arm.{side}", (sx * 0.145, 0, 0.83), (sx * 0.185, 0.0, 0.67), parent=sh, connected=True)
        fa = add_bone(f"forearm.{side}", (sx * 0.185, 0.0, 0.67), (sx * 0.195, -0.025, 0.52), parent=ua, connected=True)
        add_bone(f"hand.{side}", (sx * 0.195, -0.025, 0.52), (sx * 0.195, -0.025, 0.42), parent=fa, connected=True)

        th = add_bone(f"thigh.{side}", (sx * 0.088, 0.0, 0.56), (sx * 0.088, -0.012, 0.30), parent=hips)
        sn = add_bone(f"shin.{side}", (sx * 0.088, -0.012, 0.30), (sx * 0.088, 0.0, 0.065), parent=th, connected=True)
        ft = add_bone(f"foot.{side}", (sx * 0.088, 0.0, 0.065), (sx * 0.088, -0.095, 0.02), parent=sn, connected=True, align_vec=(0, 0, 1))
        add_bone(f"toe.{side}", (sx * 0.088, -0.095, 0.02), (sx * 0.088, -0.155, 0.02), parent=ft, connected=True, align_vec=(0, 0, 1))

    bpy.ops.object.mode_set(mode='OBJECT')
    return arm_obj


def bind_box_uvs(bm, tile_m=0.6):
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


def build_student_meshes(col, arm_obj, mats):
    def bind_mesh(name, bm, weight_fn):
        bind_box_uvs(bm, tile_m=0.55)
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        col.objects.link(obj)
        for m in mats["list"]:
            obj.data.materials.append(m)
        set_smooth(obj)
        obj.parent = arm_obj
        mod = obj.modifiers.new("Armature", 'ARMATURE')
        mod.object = arm_obj

        vgroups = {b.name: obj.vertex_groups.new(name=b.name) for b in arm_obj.data.bones}
        for v in obj.data.vertices:
            weights = weight_fn(v.co)
            total = sum(weights.values())
            if total > 0:
                for bname, w in weights.items():
                    if w > 0.001 and bname in vgroups:
                        vgroups[bname].add([v.index], w / total, 'REPLACE')
        return obj

    idx = mats["idx"]

    # === 1. BIG EXPRESSIVE HEAD + ROSY CHEEKS + THANAKA + PLASTER + TERRACOTTA CAP + BRUSH ===
    bm_head = bmesh.new()
    add_capsule_limb(bm_head, (0, 0, 0.96), (0, 0, 0.87), 0.056, 0.062, rings_count=4, segs=14, mat_idx=idx["skin"])

    # Chubby stylized head sphere (big expressive silhouette!)
    hd = bmesh.ops.create_uvsphere(bm_head, u_segments=28, v_segments=18, radius=0.172)
    for v in hd["verts"]:
        v.co.x *= 1.04
        v.co.y *= 0.98
        v.co.z = v.co.z * 0.96 + 1.078
        if v.co.z < 1.04:
            t = (1.04 - v.co.z) / 0.14
            v.co.x *= max(0.84, 1.0 - 0.10 * t)
        for p in v.link_faces:
            p.material_index = idx["skin"]

    # Big cute ears + rosy ear tint
    for sx in (1.0, -1.0):
        er = bmesh.ops.create_icosphere(bm_head, subdivisions=2, radius=0.036)
        for v in er["verts"]:
            v.co.x = v.co.x * 0.55 + sx * 0.176
            v.co.y = v.co.y * 0.85 + 0.006
            v.co.z = v.co.z * 1.15 + 1.055
            for p in v.link_faces:
                p.material_index = idx["blush"]

    # Button nose with subtle warm blush
    ns = bmesh.ops.create_icosphere(bm_head, subdivisions=2, radius=0.025)
    for v in ns["verts"]:
        v.co.x *= 1.1
        v.co.y = v.co.y * 0.85 - 0.172
        v.co.z += 1.048
        for p in v.link_faces:
            p.material_index = idx["blush"]

    # Big bright expressive eyes + catchlights + thick curved eyebrows
    for sx in (1.0, -1.0):
        ew = bmesh.ops.create_icosphere(bm_head, subdivisions=2, radius=0.028)
        for v in ew["verts"]:
            v.co.x = v.co.x * 0.92 + sx * 0.062
            v.co.y = v.co.y * 0.52 - 0.156
            v.co.z = v.co.z * 1.15 + 1.075
            for p in v.link_faces:
                p.material_index = idx["eye_white"]
        ep = bmesh.ops.create_icosphere(bm_head, subdivisions=2, radius=0.020)
        for v in ep["verts"]:
            v.co.x += sx * 0.061
            v.co.y = v.co.y * 0.50 - 0.165
            v.co.z = v.co.z * 1.15 + 1.075
            for p in v.link_faces:
                p.material_index = idx["eye_dark"]
        # Sparkly white anime/storybook eye glint
        eg = bmesh.ops.create_icosphere(bm_head, subdivisions=1, radius=0.007)
        for v in eg["verts"]:
            v.co += Vector((sx * 0.061 + 0.008, -0.174, 1.084))
            for p in v.link_faces:
                p.material_index = idx["eye_white"]
        # Expressive curved thick brow
        eb = bmesh.ops.create_cube(bm_head, size=1.0)
        bmesh.ops.scale(bm_head, vec=(0.052, 0.014, 0.016), verts=eb["verts"])
        for v in eb["verts"]:
            v.co.x += sx * 0.062
            v.co.y -= 0.158
            v.co.z += 1.118 - (v.co.x - sx * 0.062) ** 2 * 6.0
            for p in v.link_faces:
                p.material_index = idx["hair"]

    # Cheerful wide grin mouth + recessed upper smile highlight
    mo = bmesh.ops.create_icosphere(bm_head, subdivisions=2, radius=0.044)
    for v in mo["verts"]:
        v.co.x *= 1.12
        v.co.y = v.co.y * 0.25 - 0.158
        v.co.z = v.co.z * 0.42 + 0.996 + (v.co.x ** 2) * 3.0
        for p in v.link_faces:
            p.material_index = idx["mouth"]
    mt = bmesh.ops.create_icosphere(bm_head, subdivisions=2, radius=0.032)
    for v in mt["verts"]:
        v.co.x *= 1.15
        v.co.y = v.co.y * 0.20 - 0.163
        v.co.z = v.co.z * 0.22 + 1.003 + (v.co.x ** 2) * 2.5
        for p in v.link_faces:
            p.material_index = idx["eye_white"]

    # Warm Rosy Cheeks + Iconic Circular Myanmar Thanaka Patches + Cheek Smudge + Forehead Plaster
    for sx in (1.0, -1.0):
        bl = bmesh.ops.create_cone(bm_head, cap_ends=True, cap_tris=False, segments=16, radius1=0.036, radius2=0.036, depth=0.005)
        rot_m = Matrix.Rotation(math.radians(90), 4, 'X') @ Matrix.Rotation(math.radians(-sx * 36), 4, 'Z')
        for v in bl["verts"]:
            v.co = rot_m @ v.co + Vector((sx * 0.095, -0.132, 1.030))
            for p in v.link_faces:
                p.material_index = idx["blush"]
        th = bmesh.ops.create_cone(bm_head, cap_ends=True, cap_tris=False, segments=16, radius1=0.026, radius2=0.026, depth=0.006)
        for v in th["verts"]:
            v.co = rot_m @ v.co + Vector((sx * 0.092, -0.134, 1.036))
            for p in v.link_faces:
                p.material_index = idx["thanaka"]

    # Plaster tape visible on right cheek/temple
    pl = bmesh.ops.create_cube(bm_head, size=1.0)
    bmesh.ops.scale(bm_head, vec=(0.042, 0.008, 0.017), verts=pl["verts"])
    for v in pl["verts"]:
        v.co = Matrix.Rotation(math.radians(22), 3, 'Z') @ v.co + Vector((-0.092, -0.132, 1.092))
        for p in v.link_faces:
            p.material_index = idx["plaster"]

    # Hair cap tucked cleanly inside the terracotta cap so no black horizontal bar crosses forehead
    hb = bmesh.ops.create_uvsphere(bm_head, u_segments=22, v_segments=12, radius=0.175)
    for v in hb["verts"]:
        v.co.x *= 1.05
        v.co.y = v.co.y * 1.04 + 0.018
        v.co.z = v.co.z * 0.96 + 1.115
        if v.co.y < -0.02 and v.co.z < 1.148:
            v.co.y += 0.09
            v.co.z = max(v.co.z, 1.148)
        for p in v.link_faces:
            p.material_index = idx["hair"]

    # Playful spiky hair tufts sweeping cleanly out from under the cap brim!
    for tx, ty, tz, rx, ry, rz, rad, ln in [
        (-0.020, -0.170, 1.132, -1.15, 0.0, 0.25, 0.038, 0.090),
        (0.032, -0.165, 1.130, -1.18, 0.15, -0.25, 0.032, 0.080),
        (0.155, -0.045, 1.095, 0.1, 0.50, 0.35, 0.028, 0.070),
        (-0.155, -0.045, 1.095, 0.1, -0.50, -0.35, 0.028, 0.070),
    ]:
        tk = bmesh.ops.create_cone(bm_head, cap_ends=True, cap_tris=False, segments=10, radius1=rad, radius2=0.004, depth=ln)
        rm = Matrix.Rotation(rz, 3, 'Z') @ Matrix.Rotation(ry, 3, 'Y') @ Matrix.Rotation(rx, 3, 'X')
        for v in tk["verts"]:
            v.co = rm @ v.co + Vector((tx, ty, tz))
            for p in v.link_faces:
                p.material_index = idx["hair"]

    # Terracotta-Red Explorer Cap sitting snugly over hairline + Mustard Clip + Slate-Blue Paintbrush
    cap = bmesh.ops.create_uvsphere(bm_head, u_segments=24, v_segments=12, radius=0.184)
    for v in cap["verts"]:
        if v.co.z < -0.02:
            v.co.z = -0.02
        v.co.x *= 1.06
        v.co.y = v.co.y * 1.06 + 0.015
        v.co.z = v.co.z * 0.78 + 1.152
        for p in v.link_faces:
            p.material_index = idx["cap_red"]
    brim = bmesh.ops.create_cone(bm_head, cap_ends=True, cap_tris=False, segments=20, radius1=0.205, radius2=0.185, depth=0.026)
    for v in brim["verts"]:
        v.co.x *= 1.04
        v.co.y = v.co.y * 1.12 - 0.025
        v.co.z += 1.139
        for p in v.link_faces:
            p.material_index = idx["cap_red"]
    # Side paintbrush/crayon tucked behind cap strap on Left (+X) side!
    br_h = bmesh.ops.create_cone(bm_head, cap_ends=True, cap_tris=False, segments=10, radius1=0.015, radius2=0.011, depth=0.16)
    br_m = Matrix.Rotation(math.radians(-18), 3, 'Y') @ Matrix.Rotation(math.radians(12), 3, 'X')
    for v in br_h["verts"]:
        v.co = br_m @ v.co + Vector((0.182, -0.03, 1.224))
        for p in v.link_faces:
            p.material_index = idx["mustard"]
    br_tip = bmesh.ops.create_cube(bm_head, size=1.0)
    bmesh.ops.scale(bm_head, vec=(0.042, 0.022, 0.068), verts=br_tip["verts"])
    for v in br_tip["verts"]:
        v.co = br_m @ v.co + Vector((0.198, -0.04, 1.309))
        for p in v.link_faces:
            p.material_index = idx["slate_blue"]
    # Gold cap clip holding brush
    clip = bmesh.ops.create_cube(bm_head, size=1.0)
    bmesh.ops.scale(bm_head, vec=(0.026, 0.056, 0.026), verts=clip["verts"])
    for v in clip["verts"]:
        v.co += Vector((0.185, -0.028, 1.199))
        for p in v.link_faces:
            p.material_index = idx["mustard"]

    def head_weights(co):
        if co.z < 0.90:
            t = max(0.0, min(1.0, (co.z - 0.86) / 0.04))
            return {"chest": 1.0 - t, "neck": t}
        if co.z < 0.95:
            t = (co.z - 0.90) / 0.05
            return {"neck": 1.0 - t, "head": t}
        return {"head": 1.0}

    bind_mesh("Student_Head", bm_head, head_weights)

    # === 2. CRISP MYANMAR WHITE SCHOOL SHIRT TORSO + COLLAR + MUSTARD BADGE ===
    bm_shirt = bmesh.new()
    shirt_rings = [
        (0.55, 0.132, 0.095, 0, 0, 20),
        (0.62, 0.134, 0.096, 0, 0, 20),
        (0.70, 0.140, 0.098, 0, 0, 20),
        (0.78, 0.150, 0.102, 0, 0, 20),
        (0.84, 0.140, 0.094, 0, 0, 20),
        (0.89, 0.072, 0.068, 0, 0, 20),
    ]
    add_lofted_tube(bm_shirt, shirt_rings, cap_bottom=True, cap_top=True, mat_idx=idx["shirt"])
    collar_rings = [
        (0.87, 0.076, 0.072, 0, 0, 18),
        (0.91, 0.084, 0.078, 0, -0.005, 18),
    ]
    add_lofted_tube(bm_shirt, collar_rings, cap_bottom=True, cap_top=True, mat_idx=idx["shirt"])
    # Mustard school name tag / badge on chest pocket
    bd = bmesh.ops.create_cube(bm_shirt, size=1.0)
    bmesh.ops.scale(bm_shirt, vec=(0.044, 0.016, 0.022), verts=bd["verts"])
    for v in bd["verts"]:
        v.co += Vector((0.068, -0.098, 0.785))
        for p in v.link_faces:
            p.material_index = idx["mustard"]

    def torso_weights(co):
        if co.z < 0.65:
            t = max(0.0, min(1.0, (co.z - 0.56) / 0.09))
            return {"hips": 1.0 - t, "spine": t}
        if co.z < 0.76:
            t = (co.z - 0.65) / 0.11
            return {"spine": 1.0 - t, "chest": t}
        if co.z > 0.87:
            t = min(1.0, (co.z - 0.87) / 0.04)
            return {"chest": 1.0 - 0.5 * t, "neck": 0.5 * t}
        return {"chest": 1.0}

    bind_mesh("Student_Shirt", bm_shirt, torso_weights)

    # === 3. CHECKERED SAGE-EMERALD MYANMAR LONGYI / PAHSO (Generous Stride Clearance) ===
    bm_longyi = bmesh.new()
    longyi_rings = []
    n_lrings = 16
    for k in range(n_lrings):
        t = k / (n_lrings - 1)
        z = 0.60 - t * 0.36  # 0.60 down to 0.24
        rx = 0.144 + 0.044 * (t ** 0.78)
        ry = 0.118 + 0.088 * (t ** 0.70)
        longyi_rings.append((z, rx, ry, 0.0, -0.005 * t, 28))
    add_lofted_tube(bm_longyi, longyi_rings, cap_bottom=True, cap_top=True, mat_idx=idx["longyi"])
    fold_rings = [
        (0.52, 0.150, 0.122, 0, 0, 24),
        (0.605, 0.148, 0.120, 0, 0, 24),
    ]
    add_lofted_tube(bm_longyi, fold_rings, cap_bottom=True, cap_top=True, mat_idx=idx["longyi_band"])

    def longyi_weights(co):
        if co.z >= 0.53:
            return {"hips": 1.0}
        t = max(0.0, min(1.0, (0.53 - co.z) / 0.29))
        side_l = max(0.0, min(1.0, 0.5 + co.x / 0.055))
        side_r = 1.0 - side_l
        hip_w = max(0.03, 1.0 - 1.15 * t)
        leg_w = 1.0 - hip_w
        return {"hips": hip_w, "thigh.L": leg_w * side_l, "thigh.R": leg_w * side_r}

    bind_mesh("Student_Longyi", bm_longyi, longyi_weights)

    # === 4. CHUNKY ARMS & ROUNDED HANDS ===
    for side, sx in (("L", 1.0), ("R", -1.0)):
        bm_arm = bmesh.new()
        sc = bmesh.ops.create_icosphere(bm_arm, subdivisions=2, radius=0.048)
        for v in sc["verts"]:
            v.co.x += sx * 0.134
            v.co.z += 0.822
            for p in v.link_faces:
                p.material_index = idx["shirt"]
        add_capsule_limb(bm_arm, (sx * 0.138, 0, 0.822), (sx * 0.172, 0, 0.72), 0.048, 0.045, rings_count=5, segs=14, mat_idx=idx["shirt"])
        add_capsule_limb(bm_arm, (sx * 0.170, 0, 0.73), (sx * 0.185, 0, 0.67), 0.038, 0.036, rings_count=4, segs=12, mat_idx=idx["skin"])
        add_capsule_limb(bm_arm, (sx * 0.185, 0, 0.67), (sx * 0.195, -0.025, 0.52), 0.036, 0.031, rings_count=6, segs=12, mat_idx=idx["skin"])
        hd_m = bmesh.ops.create_icosphere(bm_arm, subdivisions=2, radius=0.038)
        for v in hd_m["verts"]:
            v.co.x = v.co.x * 0.72 + sx * 0.195
            v.co.y = v.co.y * 0.92 - 0.025
            v.co.z = v.co.z * 1.25 + 0.475
            for p in v.link_faces:
                p.material_index = idx["skin"]

        def arm_weights(co, s=side):
            if co.z > 0.81:
                return {"chest": 0.45, f"shoulder.{s}": 0.35, f"upper_arm.{s}": 0.20}
            if co.z > 0.77:
                t = max(0.0, min(1.0, (0.81 - co.z) / 0.04))
                return {f"shoulder.{s}": 1.0 - t, f"upper_arm.{s}": t}
            if co.z > 0.69:
                return {f"upper_arm.{s}": 1.0}
            if co.z > 0.65:
                t = (0.69 - co.z) / 0.04
                return {f"upper_arm.{s}": 1.0 - t, f"forearm.{s}": t}
            if co.z > 0.53:
                return {f"forearm.{s}": 1.0}
            if co.z > 0.50:
                t = (0.53 - co.z) / 0.03
                return {f"forearm.{s}": 1.0 - t, f"hand.{s}": t}
            return {f"hand.{s}": 1.0}

        bind_mesh(f"Student_Arm_{side}", bm_arm, arm_weights)

    # === 5. CHUNKY LEGS, FEET & SLATE-BLUE FLIP-FLOPS (Hnyat Hpanat) ===
    for side, sx in (("L", 1.0), ("R", -1.0)):
        bm_leg = bmesh.new()
        add_capsule_limb(bm_leg, (sx * 0.088, 0.0, 0.54), (sx * 0.088, -0.012, 0.30), 0.044, 0.039, rings_count=8, segs=12, mat_idx=idx["skin"])
        add_capsule_limb(bm_leg, (sx * 0.088, -0.012, 0.30), (sx * 0.088, 0.0, 0.065), 0.042, 0.032, rings_count=8, segs=12, mat_idx=idx["skin"])
        ft = bmesh.ops.create_icosphere(bm_leg, subdivisions=2, radius=0.048)
        for v in ft["verts"]:
            v.co.x = v.co.x * 0.90 + sx * 0.088
            v.co.y = v.co.y * 1.90 - 0.068
            v.co.z = v.co.z * 0.62 + 0.046
            for p in v.link_faces:
                p.material_index = idx["skin"]
        sl = bmesh.ops.create_cube(bm_leg, size=1.0)
        bmesh.ops.scale(bm_leg, vec=(0.094, 0.200, 0.024), verts=sl["verts"])
        for v in sl["verts"]:
            v.co += Vector((sx * 0.088, -0.070, 0.012))
            for p in v.link_faces:
                p.material_index = idx["slate_blue"]
        bmesh.ops.bevel(bm_leg, geom=[e for e in bm_leg.edges if all(vv in sl["verts"] for vv in e.verts)], offset=0.007, segments=2, affect='EDGES')
        for st_off in (-0.024, 0.024):
            st = bmesh.ops.create_cube(bm_leg, size=1.0)
            bmesh.ops.scale(bm_leg, vec=(0.014, 0.078, 0.011), verts=st["verts"])
            for v in st["verts"]:
                v.co.x += sx * 0.088 + st_off * (1.0 - (v.co.y < 0) * 0.7)
                v.co.y -= 0.088
                v.co.z += 0.060
                for p in v.link_faces:
                    p.material_index = idx["cap_red"]

        def leg_weights(co, s=side):
            if co.z > 0.34:
                return {f"thigh.{s}": 1.0}
            if co.z > 0.27:
                t = (0.34 - co.z) / 0.07
                return {f"thigh.{s}": 1.0 - t, f"shin.{s}": t}
            if co.z > 0.085:
                return {f"shin.{s}": 1.0}
            if co.z > 0.055:
                t = (0.085 - co.z) / 0.03
                return {f"shin.{s}": 1.0 - t, f"foot.{s}": t}
            if co.y < -0.10:
                return {f"foot.{s}": 0.65, f"toe.{s}": 0.35}
            return {f"foot.{s}": 1.0}

        bind_mesh(f"Student_Leg_{side}", bm_leg, leg_weights)

    # === 6. CHUNKY STORYBOOK WOVEN SATCHEL / SHAN BAG (Inspired Directly by Concept Sheet!) ===
    bm_bag = bmesh.new()
    loop_pts = []
    for k in range(11):
        t = k / 10.0
        x = -0.100 + t * 0.275
        z = 0.865 - t * 0.320
        y = -0.114 - 0.014 * math.sin(math.pi * t) + 0.052 * (t ** 1.5)
        loop_pts.append((x, y, z))
    for k in range(11):
        t = k / 10.0
        x = 0.175 - t * 0.275
        z = 0.545 + t * 0.320
        y = 0.066 + 0.014 * math.sin(math.pi * t) + 0.046 * (t ** 0.7)
        loop_pts.append((x, y, z))
    loop_pts.append((-0.100, 0.0, 0.895))

    n_lp = len(loop_pts)
    rings = []
    for x, y, z in loop_pts:
        off_y = 0.005 if y < 0 else -0.005
        v0 = bm_bag.verts.new((x - 0.022, y - off_y, z + 0.006))
        v1 = bm_bag.verts.new((x + 0.022, y - off_y, z - 0.006))
        v2 = bm_bag.verts.new((x + 0.022, y + off_y, z - 0.006))
        v3 = bm_bag.verts.new((x - 0.022, y + off_y, z + 0.006))
        rings.append((v0, v1, v2, v3))
    for i in range(n_lp):
        j = (i + 1) % n_lp
        r0, r1 = rings[i], rings[j]
        for s in range(4):
            s_next = (s + 1) % 4
            f = bm_bag.faces.new((r0[s], r0[s_next], r1[s_next], r1[s]))
            f.material_index = idx["strap_plaid"]

    # Satchel knot & cloth tails on left hip strap join
    kn = bmesh.ops.create_icosphere(bm_bag, subdivisions=2, radius=0.028)
    for v in kn["verts"]:
        v.co += Vector((0.155, -0.065, 0.575))
        for p in v.link_faces:
            p.material_index = idx["strap_plaid"]

    # Chunky sage-green satchel body + terracotta top flap + mustard clasp + rolled mat underneath!
    pb = bmesh.ops.create_cube(bm_bag, size=1.0)
    bmesh.ops.scale(bm_bag, vec=(0.092, 0.210, 0.195), verts=pb["verts"])
    for v in pb["verts"]:
        v.co += Vector((0.185, 0.015, 0.490))
        for p in v.link_faces:
            p.material_index = idx["bag_sage"]
    bmesh.ops.bevel(bm_bag, geom=[e for e in bm_bag.edges if all(vv in pb["verts"] for vv in e.verts)], offset=0.016, segments=2, affect='EDGES')

    # Terracotta pocket patch on outer satchel face
    fl = bmesh.ops.create_cube(bm_bag, size=1.0)
    bmesh.ops.scale(bm_bag, vec=(0.024, 0.120, 0.064), verts=fl["verts"])
    for v in fl["verts"]:
        v.co += Vector((0.235, 0.015, 0.520))
        for p in v.link_faces:
            p.material_index = idx["cap_red"]
    # Brass button clasp
    cl = bmesh.ops.create_icosphere(bm_bag, subdivisions=1, radius=0.014)
    for v in cl["verts"]:
        v.co += Vector((0.248, 0.015, 0.505))
        for p in v.link_faces:
            p.material_index = idx["mustard"]
    # Rolled scroll/mat slung underneath with two red straps (matching reference sheet!)
    rm_cyl = bmesh.ops.create_cone(bm_bag, cap_ends=True, cap_tris=False, segments=14, radius1=0.032, radius2=0.032, depth=0.215)
    for v in rm_cyl["verts"]:
        v.co = Matrix.Rotation(math.radians(90), 3, 'X') @ v.co + Vector((0.190, 0.015, 0.372))
        for p in v.link_faces:
            p.material_index = idx["plaster"]
    for sy_off in (-0.055, 0.055):
        rs = bmesh.ops.create_cone(bm_bag, cap_ends=True, cap_tris=False, segments=12, radius1=0.036, radius2=0.036, depth=0.022)
        for v in rs["verts"]:
            v.co = Matrix.Rotation(math.radians(90), 3, 'X') @ v.co + Vector((0.190, 0.015 + sy_off, 0.372))
            for p in v.link_faces:
                p.material_index = idx["cap_red"]

    def bag_weights(co):
        if co.z > 0.72:
            return {"chest": 1.0}
        t = max(0.0, min(1.0, (0.72 - co.z) / 0.25))
        return {"chest": 1.0 - 0.65 * t, "spine": 0.65 * t}

    bind_mesh("Student_ShanBag", bm_bag, bag_weights)


def animate_walk_cycle(arm_obj):
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')

    for pb in arm_obj.pose.bones:
        pb.rotation_mode = 'XYZ'
        pb.location = (0, 0, 0)
        pb.rotation_euler = (0, 0, 0)

    idle_act = bpy.data.actions.new("Student_Idle")
    idle_act.use_fake_user = True
    arm_obj.animation_data_create()
    arm_obj.animation_data.action = idle_act
    for f, dz, chest_x in [(1, 0.0, 0.0), (25, 0.006, -0.025), (49, 0.0, 0.0)]:
        arm_obj.pose.bones["hips"].location = (0, dz, 0)
        arm_obj.pose.bones["hips"].keyframe_insert("location", frame=f)
        arm_obj.pose.bones["chest"].rotation_euler = (chest_x, 0, 0)
        arm_obj.pose.bones["chest"].keyframe_insert("rotation_euler", frame=f)

    walk_act = bpy.data.actions.new("Student_WalkCycle")
    walk_act.use_fake_user = True
    arm_obj.animation_data.action = walk_act

    keyframes = {
        1:  (-0.014,  6,  5, -6, -4,   28,  -4,  18,  -22, -18, -22,  -22, 14,   24, 28),
        5:  (-0.028,  4,  6, -4, -3,   14, -18,   0,  -18, -38, -14,  -24, 12,   26, 30),
        9:  ( 0.016,  0,  4,  0, -2,   -2,  -4,   0,   12, -48, -12,    0, 18,    0, 20),
        13: ( 0.022, -4,  4,  4, -3,  -15,  -6, -10,   26, -10,  10,   18, 24,  -16, 14),
        17: (-0.014, -6,  5,  6, -4,  -22, -18, -22,   28,  -4,  18,   24, 28,  -22, 14),
        21: (-0.028, -4,  6,  4, -3,  -18, -38, -14,   14, -18,   0,   26, 30,  -24, 12),
        25: ( 0.016,  0,  4,  0, -2,   12, -48, -12,   -2,  -4,   0,    0, 20,    0, 18),
        29: ( 0.022,  4,  4, -4, -3,   26, -10,  10,  -15,  -6, -10,  -16, 14,   18, 24),
        33: (-0.014,  6,  5, -6, -4,   28,  -4,  18,  -22, -18, -22,  -22, 14,   24, 28),
    }

    pb = arm_obj.pose.bones
    r = math.radians
    for f, vals in keyframes.items():
        (hz, hty, sx, cty, hx, thL, snL, ftL, thR, snR, ftR, uaL, faL, uaR, faR) = vals
        pb["hips"].location = (0.0, hz, 0.0)
        pb["hips"].rotation_euler = (0.0, r(hty), 0.0)
        pb["spine"].rotation_euler = (r(sx), 0.0, 0.0)
        pb["chest"].rotation_euler = (0.0, r(cty), 0.0)
        pb["head"].rotation_euler = (r(hx), 0.0, 0.0)

        pb["thigh.L"].rotation_euler = (r(thL), 0.0, 0.0)
        pb["shin.L"].rotation_euler = (r(snL), 0.0, 0.0)
        pb["foot.L"].rotation_euler = (r(ftL), 0.0, 0.0)

        pb["thigh.R"].rotation_euler = (r(thR), 0.0, 0.0)
        pb["shin.R"].rotation_euler = (r(snR), 0.0, 0.0)
        pb["foot.R"].rotation_euler = (r(ftR), 0.0, 0.0)

        pb["upper_arm.L"].rotation_euler = (r(uaL), 0.0, r(-5))
        pb["forearm.L"].rotation_euler = (r(faL), 0.0, 0.0)
        pb["upper_arm.R"].rotation_euler = (r(uaR), 0.0, r(5))
        pb["forearm.R"].rotation_euler = (r(faR), 0.0, 0.0)

        pb["hips"].keyframe_insert("location", frame=f)
        for bname in (
            "hips", "spine", "chest", "head",
            "thigh.L", "shin.L", "foot.L",
            "thigh.R", "shin.R", "foot.R",
            "upper_arm.L", "forearm.L", "upper_arm.R", "forearm.R",
        ):
            pb[bname].keyframe_insert("rotation_euler", frame=f)

    slot = arm_obj.animation_data.action_slot
    cb = anim_utils.action_get_channelbag_for_slot(walk_act, slot)
    if cb is not None:
        for fc in cb.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'BEZIER'
                kp.handle_left_type = 'AUTO_CLAMPED'
                kp.handle_right_type = 'AUTO_CLAMPED'
            fc.modifiers.new(type='CYCLES')

    bpy.ops.object.mode_set(mode='OBJECT')

    # Walk down the central cobble path in front of the 2-Story School Quad toward the Flagpole Plaza
    start_pos = Vector((-2.4, 17.5, 0.0))
    end_pos = Vector((-3.6, 14.8, 0.0))
    travel = end_pos - start_pos
    yaw = math.atan2(travel.x, -travel.y)
    arm_obj.rotation_euler = (0.0, 0.0, yaw)

    track = arm_obj.animation_data.nla_tracks.new()
    track.name = "WalkLoop"
    strip = track.strips.new("Student_WalkCycle", 1, walk_act)
    strip.repeat = 4.0
    arm_obj.animation_data.action = None

    path_act = bpy.data.actions.new("Student_WorldWalk")
    arm_obj.animation_data.action = path_act
    arm_obj.location = start_pos
    arm_obj.keyframe_insert("location", frame=1)
    arm_obj.location = end_pos
    arm_obj.keyframe_insert("location", frame=129)

    p_slot = arm_obj.animation_data.action_slot
    pcb = anim_utils.action_get_channelbag_for_slot(path_act, p_slot)
    if pcb is not None:
        for fc in pcb.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'

    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = 128
    bpy.context.scene.frame_set(56)


def build_character_and_walk():
    remove_existing_character()
    col = get_or_create_collection("Character_Student")

    mat_list = [
        make_painterly_mat("Char_Skin", (0.89, 0.65, 0.49), (0.78, 0.52, 0.37), noise_scale=8.0, roughness=0.58, subsurface=0.22),
        make_painterly_mat("Char_RosyBlush", (0.89, 0.51, 0.43), (0.80, 0.42, 0.35), roughness=0.65, subsurface=0.18),
        make_painterly_mat("Char_Thanaka", (0.97, 0.90, 0.56), (0.88, 0.78, 0.44), roughness=0.72),
        make_painterly_mat("Char_PlasterTape", (0.94, 0.87, 0.73), (0.84, 0.76, 0.62), roughness=0.80),
        make_painterly_mat("Char_Hair", (0.09, 0.07, 0.06), (0.04, 0.03, 0.03), roughness=0.72),
        make_painterly_mat("Char_EyeWhite", (0.99, 0.99, 0.98), (0.94, 0.94, 0.94), roughness=0.25),
        make_painterly_mat("Char_EyeDark", (0.05, 0.04, 0.04), (0.02, 0.02, 0.02), roughness=0.12, coat=0.95),
        make_painterly_mat("Char_Mouth", (0.56, 0.22, 0.19), (0.42, 0.14, 0.12), roughness=0.55),
        make_painterly_mat("Char_ShirtWhite", (0.98, 0.96, 0.91), (0.89, 0.85, 0.78), noise_scale=7.0, roughness=0.78),
        make_tex_cloth_mat("Char_LongyiPlaid", "pahso_plaid.png", roughness=0.80),
        make_painterly_mat("Char_LongyiBand", (0.09, 0.29, 0.18), (0.06, 0.20, 0.12), roughness=0.82),
        make_painterly_mat("Char_CapTerracotta", (0.82, 0.30, 0.24), (0.62, 0.20, 0.16), noise_scale=9.0, roughness=0.66),
        make_painterly_mat("Char_SlateBlue", (0.24, 0.48, 0.72), (0.16, 0.34, 0.54), roughness=0.55),
        make_painterly_mat("Char_MustardGold", (0.82, 0.60, 0.16), (0.62, 0.42, 0.10), roughness=0.52),
        make_painterly_mat("Char_BagSage", (0.30, 0.50, 0.38), (0.20, 0.36, 0.27), noise_scale=10.0, roughness=0.80),
        make_tex_cloth_mat("Char_StrapPlaid", "shan_weave.png", roughness=0.84),
    ]
    idx = {
        "skin": 0, "blush": 1, "thanaka": 2, "plaster": 3, "hair": 4,
        "eye_white": 5, "eye_dark": 6, "mouth": 7, "shirt": 8,
        "longyi": 9, "longyi_band": 10, "cap_red": 11, "slate_blue": 12,
        "mustard": 13, "bag_sage": 14, "strap_plaid": 15,
    }
    mats = {"list": mat_list, "idx": idx}

    arm_obj = create_armature(col)
    build_student_meshes(col, arm_obj, mats)
    animate_walk_cycle(arm_obj)
    print("Chunky storybook Myanmar student character and walk cycle built successfully!")


if __name__ == "__main__":
    build_character_and_walk()
