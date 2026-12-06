"""Builds a stylized 3D Myanmar student character (A-Hpyu-A-Sein + Thanaka + Shan Bag),
rigs it cleanly with deterministic vertex weights, and animates a cyclic walk + courtyard stroll."""

import math
import bpy
import bmesh
from mathutils import Vector, Matrix
from bpy_extras import anim_utils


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


def make_mat(name, color, roughness=0.75, metallic=0.0, coat=0.0):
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
    mat.diffuse_color = (*color, 1.0)
    return mat


def set_smooth(obj):
    for p in obj.data.polygons:
        p.use_smooth = True


def add_lofted_tube(bm, rings, cap_bottom=True, cap_top=True, mat_idx=0):
    """rings: list of (z, rx, ry, cx, cy, n_segs). All rings must share n_segs."""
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
    """Creates a vertical/angled tapered limb tube between p_top and p_bot."""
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
    return [vert for rv in ring_verts for vert in rv]


def create_armature(col):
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
    hips = add_bone("hips", (0, 0, 0.72), (0, 0, 0.81), parent=root)
    spine = add_bone("spine", (0, 0, 0.81), (0, 0, 0.94), parent=hips, connected=True)
    chest = add_bone("chest", (0, 0, 0.94), (0, 0, 1.09), parent=spine, connected=True)
    neck = add_bone("neck", (0, 0, 1.09), (0, 0, 1.15), parent=chest, connected=True)
    head = add_bone("head", (0, 0, 1.15), (0, 0, 1.38), parent=neck, connected=True)

    # Facing -Y => Left is +X, Right is -X
    for side, sx in (("L", 1.0), ("R", -1.0)):
        sh = add_bone(f"shoulder.{side}", (sx * 0.04, 0, 1.04), (sx * 0.145, 0, 1.03), parent=chest)
        ua = add_bone(f"upper_arm.{side}", (sx * 0.145, 0, 1.03), (sx * 0.18, 0.0, 0.85), parent=sh, connected=True)
        fa = add_bone(f"forearm.{side}", (sx * 0.18, 0.0, 0.85), (sx * 0.19, -0.02, 0.67), parent=ua, connected=True)
        add_bone(f"hand.{side}", (sx * 0.19, -0.02, 0.67), (sx * 0.19, -0.02, 0.56), parent=fa, connected=True)

        th = add_bone(f"thigh.{side}", (sx * 0.082, 0.0, 0.72), (sx * 0.082, -0.012, 0.39), parent=hips)
        sn = add_bone(f"shin.{side}", (sx * 0.082, -0.012, 0.39), (sx * 0.082, 0.0, 0.065), parent=th, connected=True)
        ft = add_bone(f"foot.{side}", (sx * 0.082, 0.0, 0.065), (sx * 0.082, -0.095, 0.02), parent=sn, connected=True, align_vec=(0, 0, 1))
        add_bone(f"toe.{side}", (sx * 0.082, -0.095, 0.02), (sx * 0.082, -0.155, 0.02), parent=ft, connected=True, align_vec=(0, 0, 1))

    bpy.ops.object.mode_set(mode='OBJECT')
    return arm_obj


def build_student_meshes(col, arm_obj, mats):
    """Builds clean stylized modular mesh parts bound deterministically to arm_obj."""
    def bind_mesh(name, bm, weight_fn):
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

        # Pre-create vertex groups for bones present in armature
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

    # 1. Head, Neck, Hair, Face, Eyes & Thanaka Cheek Circles
    bm_head = bmesh.new()
    # Neck
    add_capsule_limb(bm_head, (0, 0, 1.18), (0, 0, 1.07), 0.052, 0.058, rings_count=4, segs=14, mat_idx=idx["skin"])
    # Stylized rounded head
    ret = bmesh.ops.create_uvsphere(bm_head, u_segments=24, v_segments=16, radius=0.128)
    for v in ret["verts"]:
        v.co.x *= 1.02
        v.co.y *= 0.98
        v.co.z = v.co.z * 1.06 + 1.275
        if v.co.z < 1.24:
            # Gentle jaw taper
            t = (1.24 - v.co.z) / 0.10
            v.co.x *= max(0.76, 1.0 - 0.18 * t)
            v.co.y *= max(0.78, 1.0 - 0.14 * t)
        for p in v.link_faces:
            p.material_index = idx["skin"]

    # Ears
    for sx in (1.0, -1.0):
        e = bmesh.ops.create_icosphere(bm_head, subdivisions=2, radius=0.025)
        for v in e["verts"]:
            v.co.x = v.co.x * 0.55 + sx * 0.128
            v.co.y = v.co.y * 0.85 + 0.008
            v.co.z = v.co.z * 1.15 + 1.265
            for p in v.link_faces:
                p.material_index = idx["skin"]

    # Cute nose
    n_ret = bmesh.ops.create_icosphere(bm_head, subdivisions=2, radius=0.017)
    for v in n_ret["verts"]:
        v.co.y = v.co.y * 0.9 - 0.127
        v.co.z += 1.255
        for p in v.link_faces:
            p.material_index = idx["skin"]

    # Eyes (white sclera + dark glossy pupil + eyebrows)
    for sx in (1.0, -1.0):
        ew = bmesh.ops.create_icosphere(bm_head, subdivisions=2, radius=0.020)
        for v in ew["verts"]:
            v.co.x = v.co.x * 0.95 + sx * 0.044
            v.co.y = v.co.y * 0.55 - 0.114
            v.co.z = v.co.z * 1.15 + 1.280
            for p in v.link_faces:
                p.material_index = idx["eye_white"]
        ep = bmesh.ops.create_icosphere(bm_head, subdivisions=2, radius=0.013)
        for v in ep["verts"]:
            v.co.x += sx * 0.044
            v.co.y = v.co.y * 0.55 - 0.122
            v.co.z = v.co.z * 1.15 + 1.280
            for p in v.link_faces:
                p.material_index = idx["eye_dark"]
        # Eyebrow bar
        eb = bmesh.ops.create_cube(bm_head, size=1.0)
        bmesh.ops.scale(bm_head, vec=(0.036, 0.012, 0.008), verts=eb["verts"])
        for v in eb["verts"]:
            v.co.x += sx * 0.044
            v.co.y -= 0.122
            v.co.z += 1.312
            for p in v.link_faces:
                p.material_index = idx["hair"]

    # Smile curve (small friendly crescent)
    sm = bmesh.ops.create_cube(bm_head, size=1.0)
    bmesh.ops.scale(bm_head, vec=(0.042, 0.012, 0.009), verts=sm["verts"])
    for v in sm["verts"]:
        v.co.y -= 0.118
        v.co.z += 1.216 + (v.co.x * v.co.x) * 3.5
        for p in v.link_faces:
            p.material_index = idx["mouth"]

    # Iconic Myanmar circular Thanaka cheek patches (Pa-Gwet)
    for sx in (1.0, -1.0):
        th_ret = bmesh.ops.create_cone(bm_head, cap_ends=True, cap_tris=False, segments=16, radius1=0.026, radius2=0.026, depth=0.006)
        rot_m = Matrix.Rotation(math.radians(90), 4, 'X') @ Matrix.Rotation(math.radians(-sx * 32), 4, 'Z')
        for v in th_ret["verts"]:
            v.co = rot_m @ v.co
            v.co += Vector((sx * 0.068, -0.105, 1.242))
            for p in v.link_faces:
                p.material_index = idx["thanaka"]

    # Sculpted dark Myanmar schoolboy hair cap + soft fringe locks
    hc = bmesh.ops.create_uvsphere(bm_head, u_segments=22, v_segments=12, radius=0.136)
    for v in hc["verts"]:
        v.co.x *= 1.04
        v.co.y = v.co.y * 1.04 + 0.010
        v.co.z = v.co.z * 1.05 + 1.292
        if v.co.z < 1.27 and v.co.y < -0.02:
            # Push lower front sphere behind forehead to expose face
            v.co.y += 0.08
            v.co.z += 0.04
        for p in v.link_faces:
            p.material_index = idx["hair"]

    for fx_off, fz_off, f_sx, f_sz in [(-0.045, 1.335, 0.068, 0.028), (0.0, 1.340, 0.078, 0.028), (0.048, 1.334, 0.066, 0.027)]:
        fl = bmesh.ops.create_uvsphere(bm_head, u_segments=14, v_segments=10, radius=1.0)
        for v in fl["verts"]:
            v.co.x = v.co.x * f_sx + fx_off
            v.co.y = v.co.y * 0.042 - 0.086
            v.co.z = v.co.z * f_sz + fz_off
            for p in v.link_faces:
                p.material_index = idx["hair"]

    def head_weights(co):
        if co.z < 1.13:
            t = max(0.0, min(1.0, (co.z - 1.07) / 0.06))
            return {"chest": 1.0 - t, "neck": t}
        if co.z < 1.18:
            t = (co.z - 1.13) / 0.05
            return {"neck": 1.0 - t, "head": t}
        return {"head": 1.0}

    bind_mesh("Student_Head", bm_head, head_weights)

    # 2. White School Shirt Torso + Collar + Pocket (A-Hpyu)
    bm_shirt = bmesh.new()
    shirt_rings = [
        (0.71, 0.122, 0.086, 0, 0, 18),
        (0.77, 0.120, 0.084, 0, 0, 18),
        (0.84, 0.126, 0.088, 0, 0, 18),
        (0.92, 0.138, 0.092, 0, 0, 18),
        (1.00, 0.148, 0.094, 0, 0, 18),
        (1.06, 0.132, 0.084, 0, 0, 18),
        (1.10, 0.068, 0.064, 0, 0, 18),
    ]
    add_lofted_tube(bm_shirt, shirt_rings, cap_bottom=True, cap_top=True, mat_idx=idx["shirt"])
    # Shirt collar ring
    collar_rings = [
        (1.08, 0.072, 0.068, 0, 0, 16),
        (1.12, 0.078, 0.072, 0, -0.004, 16),
    ]
    add_lofted_tube(bm_shirt, collar_rings, cap_bottom=True, cap_top=True, mat_idx=idx["shirt"])
    # Left chest pocket
    pk = bmesh.ops.create_cube(bm_shirt, size=1.0)
    bmesh.ops.scale(bm_shirt, vec=(0.052, 0.015, 0.058), verts=pk["verts"])
    for v in pk["verts"]:
        v.co += Vector((0.065, -0.088, 0.985))
        for p in v.link_faces:
            p.material_index = idx["shirt_pocket"]

    def torso_weights(co):
        if co.z < 0.80:
            t = max(0.0, min(1.0, (co.z - 0.72) / 0.08))
            return {"hips": 1.0 - t, "spine": t}
        if co.z < 0.94:
            t = (co.z - 0.80) / 0.14
            return {"spine": 1.0 - t, "chest": t}
        if co.z > 1.08:
            t = min(1.0, (co.z - 1.08) / 0.04)
            return {"chest": 1.0 - 0.5 * t, "neck": 0.5 * t}
        return {"chest": 1.0}

    bind_mesh("Student_Shirt", bm_shirt, torso_weights)

    # 3. Green Longyi / Pahso (A-Sein) with ample stride room & waist pleat
    bm_longyi = bmesh.new()
    longyi_rings = []
    n_lrings = 16
    for k in range(n_lrings):
        t = k / (n_lrings - 1)
        z = 0.76 - t * 0.45  # 0.76 down to 0.31 (mid-shin!)
        rx = 0.136 + 0.038 * (t ** 0.80)
        ry = 0.110 + 0.085 * (t ** 0.72)  # generous front-back depth prevents thigh clip
        longyi_rings.append((z, rx, ry, 0.0, -0.006 * t, 28))
    add_lofted_tube(bm_longyi, longyi_rings, cap_bottom=True, cap_top=True, mat_idx=idx["longyi"])
    # Waist wrap overlap fold band (Khar Pone Sa)
    fold_rings = [
        (0.67, 0.140, 0.112, 0, 0, 24),
        (0.765, 0.140, 0.112, 0, 0, 24),
    ]
    add_lofted_tube(bm_longyi, fold_rings, cap_bottom=True, cap_top=True, mat_idx=idx["longyi_dark"])

    def longyi_weights(co):
        if co.z >= 0.68:
            return {"hips": 1.0}
        t = max(0.0, min(1.0, (0.68 - co.z) / 0.37))
        # Saturate side selection near +/-0.055 so outer skirt tracks its leg cleanly
        side_l = max(0.0, min(1.0, 0.5 + co.x / 0.055))
        side_r = 1.0 - side_l
        hip_w = max(0.03, 1.0 - 1.15 * t)
        leg_w = 1.0 - hip_w
        return {"hips": hip_w, "thigh.L": leg_w * side_l, "thigh.R": leg_w * side_r}

    bind_mesh("Student_Longyi", bm_longyi, longyi_weights)

    # 4. Arms & Hands (Left & Right)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        bm_arm = bmesh.new()
        # Rounded shoulder cap bridging torso and sleeve cleanly
        sc = bmesh.ops.create_icosphere(bm_arm, subdivisions=2, radius=0.044)
        for v in sc["verts"]:
            v.co.x += sx * 0.132
            v.co.z += 1.022
            for p in v.link_faces:
                p.material_index = idx["shirt"]
        # Short white shirt sleeve (shoulder -> mid upper arm)
        add_capsule_limb(bm_arm, (sx * 0.136, 0, 1.022), (sx * 0.168, 0, 0.90), 0.045, 0.042, rings_count=5, segs=14, mat_idx=idx["shirt"])
        # Bare upper arm below sleeve -> elbow
        add_capsule_limb(bm_arm, (sx * 0.165, 0, 0.92), (sx * 0.18, 0, 0.85), 0.035, 0.033, rings_count=4, segs=12, mat_idx=idx["skin"])
        # Forearm
        add_capsule_limb(bm_arm, (sx * 0.18, 0, 0.85), (sx * 0.19, -0.02, 0.67), 0.032, 0.026, rings_count=6, segs=12, mat_idx=idx["skin"])
        # Stylized hand
        hd = bmesh.ops.create_icosphere(bm_arm, subdivisions=2, radius=0.033)
        for v in hd["verts"]:
            v.co.x = v.co.x * 0.68 + sx * 0.19
            v.co.y = v.co.y * 0.88 - 0.022
            v.co.z = v.co.z * 1.35 + 0.625
            for p in v.link_faces:
                p.material_index = idx["skin"]

        def arm_weights(co, s=side):
            if co.z > 1.01:
                return {"chest": 0.45, f"shoulder.{s}": 0.35, f"upper_arm.{s}": 0.20}
            if co.z > 0.97:
                t = max(0.0, min(1.0, (1.01 - co.z) / 0.04))
                return {f"shoulder.{s}": 1.0 - t, f"upper_arm.{s}": t}
            if co.z > 0.87:
                return {f"upper_arm.{s}": 1.0}
            if co.z > 0.82:
                t = (0.87 - co.z) / 0.05
                return {f"upper_arm.{s}": 1.0 - t, f"forearm.{s}": t}
            if co.z > 0.68:
                return {f"forearm.{s}": 1.0}
            if co.z > 0.65:
                t = (0.68 - co.z) / 0.03
                return {f"forearm.{s}": 1.0 - t, f"hand.{s}": t}
            return {f"hand.{s}": 1.0}

        bind_mesh(f"Student_Arm_{side}", bm_arm, arm_weights)

    # 5. Legs, Feet & Rubber Flip-Flops (Hnyat Hpanat)
    for side, sx in (("L", 1.0), ("R", -1.0)):
        bm_leg = bmesh.new()
        add_capsule_limb(bm_leg, (sx * 0.082, 0.0, 0.70), (sx * 0.082, -0.012, 0.39), 0.042, 0.036, rings_count=8, segs=12, mat_idx=idx["skin"])
        add_capsule_limb(bm_leg, (sx * 0.082, -0.012, 0.39), (sx * 0.082, 0.0, 0.065), 0.037, 0.028, rings_count=8, segs=12, mat_idx=idx["skin"])
        # Stylized bare foot inside flip-flop
        ft = bmesh.ops.create_icosphere(bm_leg, subdivisions=2, radius=0.042)
        for v in ft["verts"]:
            v.co.x = v.co.x * 0.85 + sx * 0.082
            v.co.y = v.co.y * 1.95 - 0.065
            v.co.z = v.co.z * 0.62 + 0.044
            for p in v.link_faces:
                p.material_index = idx["skin"]
        # Flip-flop rubber sole resting cleanly at Z = 0.000
        sl = bmesh.ops.create_cube(bm_leg, size=1.0)
        bmesh.ops.scale(bm_leg, vec=(0.082, 0.190, 0.020), verts=sl["verts"])
        for v in sl["verts"]:
            v.co += Vector((sx * 0.082, -0.068, 0.010))
            for p in v.link_faces:
                p.material_index = idx["flipflop"]
        bmesh.ops.bevel(bm_leg, geom=[e for e in bm_leg.edges if all(vv in sl["verts"] for vv in e.verts)], offset=0.006, segments=2, affect='EDGES')
        # Flip-flop Y-strap
        for st_off in (-0.022, 0.022):
            st = bmesh.ops.create_cube(bm_leg, size=1.0)
            bmesh.ops.scale(bm_leg, vec=(0.012, 0.075, 0.010), verts=st["verts"])
            for v in st["verts"]:
                v.co.x += sx * 0.082 + st_off * (1.0 - (v.co.y < 0) * 0.7)
                v.co.y -= 0.085
                v.co.z += 0.056
                for p in v.link_faces:
                    p.material_index = idx["flipflop"]

        def leg_weights(co, s=side):
            if co.z > 0.43:
                return {f"thigh.{s}": 1.0}
            if co.z > 0.35:
                t = (0.43 - co.z) / 0.08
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

    # 6. Woven Shan Shoulder Bag (Shan Lwel Eik) slung smoothly over Right shoulder -> Left hip
    bm_bag = bmesh.new()
    # Continuous closed crossbody strap tube hovering cleanly 1.5cm outside shirt surface
    loop_pts = []
    # Front descent from right shoulder (-0.098, -0.104, 1.075) to left hip (+0.168, -0.060, 0.69)
    for k in range(11):
        t = k / 10.0
        x = -0.098 + t * 0.266
        z = 1.075 - t * 0.385
        # Shirt ry reaches ~0.094 at mid-chest; keep strap cleanly outside at -0.110
        y = -0.106 - 0.012 * math.sin(math.pi * t) + 0.048 * (t ** 1.5)
        loop_pts.append((x, y, z))
    # Back ascent from left hip (+0.168, +0.062, 0.69) back up to right shoulder (-0.098, +0.104, 1.075)
    for k in range(11):
        t = k / 10.0
        x = 0.168 - t * 0.266
        z = 0.690 + t * 0.385
        y = 0.062 + 0.012 * math.sin(math.pi * t) + 0.042 * (t ** 0.7)
        loop_pts.append((x, y, z))
    # Top shoulder bridge arc
    loop_pts.append((-0.098, 0.0, 1.102))

    # Build 4-sided volumetric strap loop so it never looks paper-thin or clips
    n_lp = len(loop_pts)
    rings = []
    for x, y, z in loop_pts:
        off_y = 0.004 if y < 0 else -0.004
        v0 = bm_bag.verts.new((x - 0.015, y - off_y, z + 0.005))
        v1 = bm_bag.verts.new((x + 0.015, y - off_y, z - 0.005))
        v2 = bm_bag.verts.new((x + 0.015, y + off_y, z - 0.005))
        v3 = bm_bag.verts.new((x - 0.015, y + off_y, z + 0.005))
        rings.append((v0, v1, v2, v3))
    for i in range(n_lp):
        j = (i + 1) % n_lp
        r0, r1 = rings[i], rings[j]
        for s in range(4):
            s_next = (s + 1) % 4
            f = bm_bag.faces.new((r0[s], r0[s_next], r1[s_next], r1[s]))
            f.material_index = idx["shan_bag"]

    # Pouch at left hip (+X = +0.168)
    pb_ret = bmesh.ops.create_cube(bm_bag, size=1.0)
    bmesh.ops.scale(bm_bag, vec=(0.068, 0.165, 0.175), verts=pb_ret["verts"])
    for v in pb_ret["verts"]:
        v.co += Vector((0.168, 0.01, 0.635))
        for p in v.link_faces:
            p.material_index = idx["shan_bag"]
    bmesh.ops.bevel(bm_bag, geom=[e for e in bm_bag.edges if all(vv in pb_ret["verts"] for vv in e.verts)], offset=0.010, segments=2, affect='EDGES')

    # Traditional woven cream accent band across pouch
    bd_ret = bmesh.ops.create_cube(bm_bag, size=1.0)
    bmesh.ops.scale(bm_bag, vec=(0.072, 0.168, 0.036), verts=bd_ret["verts"])
    for v in bd_ret["verts"]:
        v.co += Vector((0.168, 0.01, 0.615))
        for p in v.link_faces:
            p.material_index = idx["shan_stripe"]

    def bag_weights(co):
        if co.z > 0.90:
            return {"chest": 1.0}
        t = max(0.0, min(1.0, (0.90 - co.z) / 0.25))
        return {"chest": 1.0 - 0.65 * t, "spine": 0.65 * t}

    bind_mesh("Student_ShanBag", bm_bag, bag_weights)


def animate_walk_cycle(arm_obj):
    """Creates cyclic in-place Student_WalkCycle action (frames 1..33, repeating 1..129)
    plus world-space stroll across the schoolyard on the Armature object."""
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode='POSE')

    for pb in arm_obj.pose.bones:
        pb.rotation_mode = 'XYZ'
        pb.location = (0, 0, 0)
        pb.rotation_euler = (0, 0, 0)

    # Build idle action first (gentle standing breath pose)
    idle_act = bpy.data.actions.new("Student_Idle")
    idle_act.use_fake_user = True
    arm_obj.animation_data_create()
    arm_obj.animation_data.action = idle_act
    for f, dz, chest_x in [(1, 0.0, 0.0), (25, 0.006, -0.02), (49, 0.0, 0.0)]:
        arm_obj.pose.bones["hips"].location = (0, dz, 0)
        arm_obj.pose.bones["hips"].keyframe_insert("location", frame=f)
        arm_obj.pose.bones["chest"].rotation_euler = (chest_x, 0, 0)
        arm_obj.pose.bones["chest"].keyframe_insert("rotation_euler", frame=f)

    # Now build crisp 32-frame cyclic WalkCycle action (frames 1..33)
    walk_act = bpy.data.actions.new("Student_WalkCycle")
    walk_act.use_fake_user = True
    arm_obj.animation_data.action = walk_act

    # Poses in degrees (except hip_z in meters). Note hips local +Y is world +Z!
    # frame: (hip_z, hip_twist_y, spine_x, chest_twist_y, head_x,
    #         thL, snL, ftL, thR, snR, ftR, uaL, faL, uaR, faR)
    keyframes = {
        1:  (-0.016,  5,  5, -5, -4,   28,  -4,  18,  -22, -18, -22,  -20, 12,   22, 26),
        5:  (-0.032,  4,  6, -4, -3,   14, -18,   0,  -18, -38, -14,  -22, 10,   24, 28),
        9:  ( 0.016,  0,  4,  0, -2,   -2,  -4,   0,   12, -48, -12,    0, 16,    0, 18),
        13: ( 0.024, -4,  4,  4, -3,  -15,  -6, -10,   26, -10,  10,   16, 22,  -14, 14),
        17: (-0.016, -5,  5,  5, -4,  -22, -18, -22,   28,  -4,  18,   22, 26,  -20, 12),
        21: (-0.032, -4,  6,  4, -3,  -18, -38, -14,   14, -18,   0,   24, 28,  -22, 10),
        25: ( 0.016,  0,  4,  0, -2,   12, -48, -12,   -2,  -4,   0,    0, 18,    0, 16),
        29: ( 0.024,  4,  4, -4, -3,   26, -10,  10,  -15,  -6, -10,  -14, 14,   16, 22),
        33: (-0.016,  5,  5, -5, -4,   28,  -4,  18,  -22, -18, -22,  -20, 12,   22, 26),
    }

    pb = arm_obj.pose.bones
    r = math.radians
    for f, vals in keyframes.items():
        (hz, hty, sx, cty, hx, thL, snL, ftL, thR, snR, ftR, uaL, faL, uaR, faR) = vals

        # hips local Y = world +Z up/down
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

        pb["upper_arm.L"].rotation_euler = (r(uaL), 0.0, r(-4))
        pb["forearm.L"].rotation_euler = (r(faL), 0.0, 0.0)
        pb["upper_arm.R"].rotation_euler = (r(uaR), 0.0, r(4))
        pb["forearm.R"].rotation_euler = (r(faR), 0.0, 0.0)

        pb["hips"].keyframe_insert("location", frame=f)
        for bname in (
            "hips", "spine", "chest", "head",
            "thigh.L", "shin.L", "foot.L",
            "thigh.R", "shin.R", "foot.R",
            "upper_arm.L", "forearm.L", "upper_arm.R", "forearm.R",
        ):
            pb[bname].keyframe_insert("rotation_euler", frame=f)

    # Make every bone curve cycle seamlessly across frames 1..128 in Blender 5.2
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

    # Object-level world stroll across the sunny courtyard (frames 1..129, 3.22m = 4 * 0.805m)
    # Character faces local -Y; travel direction is (-0.9, 1.4, 0) -> (0.7, -1.4, 0)
    start_pos = Vector((-0.9, 1.4, 0.0))
    end_pos = Vector((0.7, -1.4, 0.0))
    travel = end_pos - start_pos
    yaw = math.atan2(travel.x, -travel.y)  # align local -Y toward travel vector
    arm_obj.rotation_euler = (0.0, 0.0, yaw)

    # Put bone cycle in NLA track so object-level path motion doesn't clash with bone action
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
    bpy.context.scene.frame_set(45)


def build_character_and_walk():
    remove_existing_character()
    col = get_or_create_collection("Character_Student")

    mat_list = [
        make_mat("Char_Skin", (0.82, 0.59, 0.42), roughness=0.62),
        make_mat("Char_Thanaka", (0.96, 0.89, 0.56), roughness=0.72),
        make_mat("Char_Hair", (0.07, 0.05, 0.04), roughness=0.78),
        make_mat("Char_EyeWhite", (0.98, 0.98, 0.98), roughness=0.35),
        make_mat("Char_EyeDark", (0.04, 0.03, 0.03), roughness=0.15, coat=0.9),
        make_mat("Char_Mouth", (0.48, 0.19, 0.16), roughness=0.60),
        make_mat("Char_ShirtWhite", (0.95, 0.95, 0.94), roughness=0.80),
        make_mat("Char_ShirtPocket", (0.89, 0.89, 0.88), roughness=0.82),
        make_mat("Char_LongyiGreen", (0.08, 0.34, 0.17), roughness=0.78),
        make_mat("Char_LongyiDark", (0.05, 0.24, 0.12), roughness=0.80),
        make_mat("Char_FlipFlop", (0.14, 0.52, 0.82), roughness=0.70),
        make_mat("Char_ShanBagRed", (0.74, 0.16, 0.14), roughness=0.85),
        make_mat("Char_ShanBagStripe", (0.93, 0.84, 0.62), roughness=0.82),
    ]
    idx = {
        "skin": 0, "thanaka": 1, "hair": 2, "eye_white": 3, "eye_dark": 4,
        "mouth": 5, "shirt": 6, "shirt_pocket": 7, "longyi": 8, "longyi_dark": 9,
        "flipflop": 10, "shan_bag": 11, "shan_stripe": 12,
    }
    mats = {"list": mat_list, "idx": idx}

    arm_obj = create_armature(col)
    build_student_meshes(col, arm_obj, mats)
    animate_walk_cycle(arm_obj)
    print("Rigged Myanmar student character and walk cycle built successfully!")


if __name__ == "__main__":
    build_character_and_walk()
