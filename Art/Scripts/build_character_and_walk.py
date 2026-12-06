"""Builds a Style-4 Pixar Luca / Stand-By-Me-Doraemon stylized 3D Myanmar schoolboy
character in authentic A-Hpyu-A-Sein uniform: tousled sculpted hair locks, expressive
iris/cornea eyes with eyelids, flush cheek Thanaka, collared button-placket white shirt,
waist-folded emerald checkered Pahso with woven cotton normal/roughness maps, embroidered
Shan shoulder bag with tassels, Y-strap Nyat-Phanat flip-flops, and cyclic walk/idle."""

import math
import os
import bpy
import bmesh
from mathutils import Matrix, Vector
from bpy_extras import anim_utils

ROOT = (
    os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    if "__file__" in globals()
    else "/Users/luekbrett/Documents/nge bawa"
)
TEX_DIR = os.path.join(ROOT, "Art", "Textures")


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


def make_pbr_char_mat(
    name,
    base_color,
    roughness=0.68,
    metallic=0.0,
    coat=0.0,
    subsurface=0.0,
    sheen=0.0,
    tex_stem=None,
    normal_strength=1.0,
):
    """Creates a glTF/Unity-clean Principled BSDF material with optional Albedo+Normal+Roughness maps."""
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name])
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic

    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    if "Subsurface Weight" in bsdf.inputs and subsurface > 0.0:
        bsdf.inputs["Subsurface Weight"].default_value = subsurface
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.025
    if "Sheen Weight" in bsdf.inputs and sheen > 0.0:
        bsdf.inputs["Sheen Weight"].default_value = sheen

    if tex_stem is not None:
        albedo_p = os.path.join(TEX_DIR, f"{tex_stem}.png")
        norm_p = os.path.join(TEX_DIR, f"{tex_stem}_n.png")
        rough_p = os.path.join(TEX_DIR, f"{tex_stem}_r.png")
        if os.path.exists(albedo_p):
            img = bpy.data.images.load(albedo_p, check_existing=True)
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.image = img
            tex.projection = "FLAT"
            tex.extension = "REPEAT"
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if os.path.exists(norm_p):
            n_img = bpy.data.images.load(norm_p, check_existing=True)
            n_img.colorspace_settings.name = "Non-Color"
            n_tex = nt.nodes.new("ShaderNodeTexImage")
            n_tex.image = n_img
            n_tex.projection = "FLAT"
            n_tex.extension = "REPEAT"
            nmap = nt.nodes.new("ShaderNodeNormalMap")
            nmap.inputs["Strength"].default_value = normal_strength
            nt.links.new(n_tex.outputs["Color"], nmap.inputs["Color"])
            nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
        if os.path.exists(rough_p):
            r_img = bpy.data.images.load(rough_p, check_existing=True)
            r_img.colorspace_settings.name = "Non-Color"
            r_tex = nt.nodes.new("ShaderNodeTexImage")
            r_tex.image = r_img
            r_tex.projection = "FLAT"
            r_tex.extension = "REPEAT"
            nt.links.new(r_tex.outputs["Color"], bsdf.inputs["Roughness"])

    mat.diffuse_color = (*base_color, 1.0)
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
    """Pixar-appealing ~1.30m Myanmar schoolboy proportions with soles at Z=0."""
    arm_data = bpy.data.armatures.new("MyanmarStudent_Armature")
    arm_obj = bpy.data.objects.new("MyanmarStudent_Armature", arm_data)
    col.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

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
    spine = add_bone("spine", (0, 0, 0.65), (0, 0, 0.77), parent=hips, connected=True)
    chest = add_bone("chest", (0, 0, 0.77), (0, 0, 0.90), parent=spine, connected=True)
    neck = add_bone("neck", (0, 0, 0.90), (0, 0, 0.95), parent=chest, connected=True)
    head = add_bone("head", (0, 0, 0.95), (0, 0, 1.30), parent=neck, connected=True)

    for side, sx in (("L", 1.0), ("R", -1.0)):
        sh = add_bone(f"shoulder.{side}", (sx * 0.04, 0, 0.86), (sx * 0.145, 0, 0.85), parent=chest)
        ua = add_bone(f"upper_arm.{side}", (sx * 0.145, 0, 0.85), (sx * 0.180, 0.0, 0.68), parent=sh, connected=True)
        fa = add_bone(f"forearm.{side}", (sx * 0.180, 0.0, 0.68), (sx * 0.192, -0.024, 0.52), parent=ua, connected=True)
        add_bone(f"hand.{side}", (sx * 0.192, -0.024, 0.52), (sx * 0.192, -0.024, 0.42), parent=fa, connected=True)

        th = add_bone(f"thigh.{side}", (sx * 0.084, 0.0, 0.56), (sx * 0.084, -0.012, 0.30), parent=hips)
        sn = add_bone(f"shin.{side}", (sx * 0.084, -0.012, 0.30), (sx * 0.084, 0.0, 0.068), parent=th, connected=True)
        ft = add_bone(
            f"foot.{side}", (sx * 0.084, 0.0, 0.068), (sx * 0.084, -0.095, 0.022), parent=sn, connected=True, align_vec=(0, 0, 1)
        )
        add_bone(
            f"toe.{side}", (sx * 0.084, -0.095, 0.022), (sx * 0.084, -0.155, 0.022), parent=ft, connected=True, align_vec=(0, 0, 1)
        )

    bpy.ops.object.mode_set(mode="OBJECT")
    return arm_obj


def bind_box_uvs(bm, tile_m=0.52):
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
    def bind_mesh(name, bm, weight_fn, tile_m=0.45):
        bind_box_uvs(bm, tile_m=tile_m)
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        obj = bpy.data.objects.new(name, mesh)
        col.objects.link(obj)
        for m in mats["list"]:
            obj.data.materials.append(m)
        set_smooth(obj)
        obj.parent = arm_obj
        mod = obj.modifiers.new("Armature", "ARMATURE")
        mod.object = arm_obj

        vgroups = {b.name: obj.vertex_groups.new(name=b.name) for b in arm_obj.data.bones}
        for v in obj.data.vertices:
            weights = weight_fn(v.co)
            total = sum(weights.values())
            if total > 0:
                for bname, w in weights.items():
                    if w > 0.001 and bname in vgroups:
                        vgroups[bname].add([v.index], w / total, "REPLACE")
        return obj

    idx = mats["idx"]

    # === 1. PIXAR-STYLIZED EXPRESSIVE HEAD + TOUSLED HAIR + THANAKA + IRIS/CORNEA EYES ===
    bm_head = bmesh.new()
    # Neck cylinder
    add_capsule_limb(bm_head, (0, 0.005, 0.99), (0, 0.0, 0.89), 0.052, 0.058, rings_count=5, segs=16, mat_idx=idx["skin"])

    # Sculpted Pixar head: rounded cheeks, subtle forehead & softly tapered chin
    hd = bmesh.ops.create_uvsphere(bm_head, u_segments=32, v_segments=22, radius=0.165)
    for v in hd["verts"]:
        vx, vy, vz = v.co.x, v.co.y, v.co.z
        # Soft tapered chin & fuller cheeks
        cheek_boost = 1.0 + 0.08 * math.exp(-((vz + 0.03) ** 2) / 0.005)
        jaw_taper = 1.0 - max(0.0, -vz - 0.02) * 1.15
        v.co.x = vx * 1.03 * cheek_boost * max(0.76, jaw_taper)
        v.co.y = vy * 0.98
        # Gentle nose bridge bulge & eye-socket indentation
        if vy < -0.09 and -0.02 < vz < 0.04 and 0.028 < abs(vx) < 0.092:
            v.co.y += 0.012
        v.co.z = vz * 1.02 + 1.115
        for p in v.link_faces:
            p.material_index = idx["skin"]

    # Sculpted ears with warm inner ear recess
    for sx in (1.0, -1.0):
        er = bmesh.ops.create_icosphere(bm_head, subdivisions=2, radius=0.032)
        for v in er["verts"]:
            v.co.x = v.co.x * 0.45 + sx * 0.165
            v.co.y = v.co.y * 0.78 + 0.014
            v.co.z = v.co.z * 1.24 + 1.095
            for p in v.link_faces:
                p.material_index = idx["skin"]
        ei = bmesh.ops.create_icosphere(bm_head, subdivisions=1, radius=0.019)
        for v in ei["verts"]:
            v.co.x = v.co.x * 0.32 + sx * 0.169
            v.co.y = v.co.y * 0.58 + 0.010
            v.co.z = v.co.z * 0.98 + 1.094
            for p in v.link_faces:
                p.material_index = idx["blush"]

    # Soft Pixar button nose with warm subtle tip
    ns = bmesh.ops.create_icosphere(bm_head, subdivisions=2, radius=0.024)
    for v in ns["verts"]:
        v.co.x *= 1.06
        v.co.y = v.co.y * 0.88 - 0.158
        v.co.z = v.co.z * 0.85 + 1.084
        for p in v.link_faces:
            p.material_index = idx["blush"]

    # Warm expressive 4-layer Pixar eyes (sclera + chestnut iris + glossy dark pupil + catchlight + eyelid rim)
    for sx in (1.0, -1.0):
        ex = sx * 0.058
        ey = -0.145
        ez = 1.112
        # Sclera
        ew = bmesh.ops.create_icosphere(bm_head, subdivisions=2, radius=0.026)
        for v in ew["verts"]:
            v.co.x = v.co.x * 0.95 + ex
            v.co.y = v.co.y * 0.52 + ey
            v.co.z = v.co.z * 1.12 + ez
            for p in v.link_faces:
                p.material_index = idx["eye_white"]
        # Warm brown iris
        ir = bmesh.ops.create_icosphere(bm_head, subdivisions=2, radius=0.0195)
        for v in ir["verts"]:
            v.co.x = v.co.x * 0.94 + ex * 0.98
            v.co.y = v.co.y * 0.45 + (ey - 0.008)
            v.co.z = v.co.z * 1.10 + ez
            for p in v.link_faces:
                p.material_index = idx["iris"]
        # Glossy dark pupil
        ep = bmesh.ops.create_icosphere(bm_head, subdivisions=2, radius=0.0125)
        for v in ep["verts"]:
            v.co.x += ex * 0.97
            v.co.y = v.co.y * 0.40 + (ey - 0.012)
            v.co.z = v.co.z * 1.08 + ez
            for p in v.link_faces:
                p.material_index = idx["eye_dark"]
        # Sparkle catchlight dot
        eg = bmesh.ops.create_icosphere(bm_head, subdivisions=1, radius=0.0048)
        for v in eg["verts"]:
            v.co += Vector((ex + 0.006, ey - 0.016, ez + 0.007))
            for p in v.link_faces:
                p.material_index = idx["eye_white"]
        # Upper lash/eyelid crease arc
        elid = bmesh.ops.create_cube(bm_head, size=1.0)
        bmesh.ops.scale(bm_head, vec=(0.048, 0.016, 0.009), verts=elid["verts"])
        for v in elid["verts"]:
            lx = v.co.x
            v.co.x += ex
            v.co.y += ey - 0.008
            v.co.z += ez + 0.025 - (lx ** 2) * 18.0
            for p in v.link_faces:
                p.material_index = idx["hair"]
        # Expressive curved Pixar eyebrow
        eb = bmesh.ops.create_cube(bm_head, size=1.0)
        bmesh.ops.scale(bm_head, vec=(0.048, 0.015, 0.011), verts=eb["verts"])
        for v in eb["verts"]:
            bx_l = v.co.x
            v.co.x += ex
            v.co.y += ey - 0.007
            v.co.z += ez + 0.044 - (bx_l ** 2) * 8.0 + sx * bx_l * 0.08
            for p in v.link_faces:
                p.material_index = idx["hair"]
        bmesh.ops.bevel(bm_head, geom=[e for e in bm_head.edges if all(vv in eb["verts"] for vv in e.verts)], offset=0.003, segments=1, affect="EDGES")

    # Gentle warm closed smile line (warm approachable expression)
    for mi in range(7):
        t = (mi - 3) / 3.0
        sm = bmesh.ops.create_icosphere(bm_head, subdivisions=1, radius=0.0062)
        for v in sm["verts"]:
            v.co.x = v.co.x * 1.4 + t * 0.028
            v.co.y = v.co.y * 0.6 - 0.153 + (t * t) * 0.010
            v.co.z = v.co.z * 0.8 + 1.036 + (t * t) * 0.007
            for p in v.link_faces:
                p.material_index = idx["mouth"]

    # Flush curved rectangular Myanmar Thanaka patches on cheeks (matching Style 4!)
    for sx in (1.0, -1.0):
        # Soft rosy warmth underneath
        bl = bmesh.ops.create_icosphere(bm_head, subdivisions=2, radius=0.032)
        for v in bl["verts"]:
            v.co.x = v.co.x * 0.90 + sx * 0.094
            v.co.y = v.co.y * 0.35 - 0.130
            v.co.z = v.co.z * 0.72 + 1.066
            for p in v.link_faces:
                p.material_index = idx["blush"]
        # Textured curved square thanaka paste patch
        th_g = bmesh.ops.create_grid(bm_head, x_segments=4, y_segments=4, size=0.022)
        for v in th_g["verts"]:
            lx, ly = v.co.x, v.co.y
            ang = -sx * 0.56
            px = sx * 0.094 + lx * math.cos(ang)
            py = -0.125 - abs(lx) * 0.45 + sx * lx * math.sin(ang) * 0.85
            pz = 1.072 + ly * 0.90
            # Project gently onto cheek sphere outward by 2mm
            ctr = Vector((0, 0.0, 1.10))
            d = (Vector((px, py, pz)) - ctr).normalized()
            v.co = ctr + d * 0.166
            for p in v.link_faces:
                p.material_index = idx["thanaka"]

    # Sculpted Tousled Multi-Lock Black Hair (Pixar Luca style — zero ugly helmet cap!)
    hc = bmesh.ops.create_uvsphere(bm_head, u_segments=26, v_segments=16, radius=0.172)
    for v in hc["verts"]:
        v.co.x *= 1.04
        v.co.y = v.co.y * 1.03 + 0.018
        v.co.z = v.co.z * 0.98 + 1.132
        # Recess front hairline naturally above brow
        if v.co.y < -0.05 and v.co.z < 1.175:
            v.co.y += 0.075
            v.co.z = max(v.co.z, 1.175)
        for p in v.link_faces:
            p.material_index = idx["hair"]

    # Layered tousled hair tufts (swept bangs & side-locks — clean Pixar silhouette, no floating top buns!)
    tufts = [
        # Forehead swept fringe locks
        (-0.072, -0.140, 1.190, -0.92, -0.18, 0.45, (0.042, 0.032, 0.062)),
        (-0.024, -0.152, 1.196, -1.02, 0.05, 0.18, (0.046, 0.034, 0.068)),
        (0.028, -0.150, 1.194, -1.00, -0.08, -0.22, (0.044, 0.032, 0.064)),
        (0.078, -0.135, 1.184, -0.88, 0.22, -0.48, (0.040, 0.030, 0.058)),
        # Gentle textured crown hair flow blended smoothly into skull cap
        (-0.035, 0.01, 1.248, -0.15, -0.20, 0.15, (0.095, 0.105, 0.052)),
        (0.042, 0.02, 1.246, 0.10, 0.22, -0.15, (0.092, 0.102, 0.052)),
        (0.004, 0.06, 1.242, 0.35, 0.0, 0.0, (0.105, 0.095, 0.052)),
        # Sideburns & ear-framing wisps
        (0.146, -0.055, 1.138, 0.12, 0.48, 0.35, (0.024, 0.028, 0.054)),
        (-0.146, -0.055, 1.138, 0.12, -0.48, -0.35, (0.024, 0.028, 0.054)),
        (0.142, 0.055, 1.125, 0.25, 0.42, -0.25, (0.046, 0.048, 0.058)),
        (-0.142, 0.055, 1.125, 0.25, -0.42, 0.25, (0.046, 0.048, 0.058)),
        # Nape back locks
        (0.0, 0.142, 1.075, 0.72, 0.0, 0.0, (0.088, 0.052, 0.062)),
    ]
    for tx, ty, tz, rx, ry, rz, sc in tufts:
        tk = bmesh.ops.create_icosphere(bm_head, subdivisions=2, radius=1.0)
        rm = Matrix.Rotation(rz, 3, "Z") @ Matrix.Rotation(ry, 3, "Y") @ Matrix.Rotation(rx, 3, "X")
        for v in tk["verts"]:
            local = Vector((v.co.x * sc[0], v.co.y * sc[1], v.co.z * sc[2]))
            # Taper bottom end slightly like a real hair lock
            if v.co.z < 0:
                local.x *= 0.65
                local.y *= 0.65
            v.co = rm @ local + Vector((tx, ty, tz))
            for p in v.link_faces:
                p.material_index = idx["hair"]

    def head_weights(co):
        if co.z < 0.92:
            t = max(0.0, min(1.0, (co.z - 0.88) / 0.04))
            return {"chest": 1.0 - t, "neck": t}
        if co.z < 0.97:
            t = (co.z - 0.92) / 0.05
            return {"neck": 1.0 - t, "head": t}
        return {"head": 1.0}

    bind_mesh("Student_Head", bm_head, head_weights)

    # === 2. CRISP TAILORED WHITE SCHOOL SHIRT (COLLAR, PLACKET, BUTTONS & POCKET) ===
    bm_shirt = bmesh.new()
    shirt_rings = [
        (0.55, 0.126, 0.090, 0, 0, 24),
        (0.62, 0.130, 0.092, 0, 0, 24),
        (0.70, 0.136, 0.096, 0, 0, 24),
        (0.79, 0.148, 0.102, 0, 0, 24),
        (0.86, 0.140, 0.092, 0, 0, 24),
        (0.91, 0.068, 0.064, 0, 0, 24),
    ]
    add_lofted_tube(bm_shirt, shirt_rings, cap_bottom=True, cap_top=True, mat_idx=idx["shirt"])

    # Folded shirt collar
    for sgn in (-1.0, 1.0):
        cw = bmesh.ops.create_cube(bm_shirt, size=1.0)
        bmesh.ops.scale(bm_shirt, vec=(0.062, 0.088, 0.028), verts=cw["verts"])
        rm_c = Matrix.Rotation(math.radians(sgn * 18), 3, "Z") @ Matrix.Rotation(math.radians(-22), 3, "X") @ Matrix.Rotation(math.radians(sgn * -24), 3, "Y")
        for v in cw["verts"]:
            v.co = rm_c @ v.co + Vector((sgn * 0.044, -0.025, 0.908))
            for p in v.link_faces:
                p.material_index = idx["shirt"]
        bmesh.ops.bevel(bm_shirt, geom=[e for e in bm_shirt.edges if all(vv in cw["verts"] for vv in e.verts)], offset=0.005, segments=1, affect="EDGES")

    # Front shirt button placket & 4 tiny pearl buttons
    plk = bmesh.ops.create_cube(bm_shirt, size=1.0)
    bmesh.ops.scale(bm_shirt, vec=(0.022, 0.012, 0.28), verts=plk["verts"])
    for v in plk["verts"]:
        v.co += Vector((0.0, -0.097, 0.725))
        for p in v.link_faces:
            p.material_index = idx["shirt_trim"]
    for bz in (0.63, 0.70, 0.77, 0.84):
        bt = bmesh.ops.create_icosphere(bm_shirt, subdivisions=1, radius=0.0065)
        for v in bt["verts"]:
            v.co.y = v.co.y * 0.4 - 0.104
            v.co.z += bz
            for p in v.link_faces:
                p.material_index = idx["shirt_trim"]

    # Left chest pocket + subtle gold school pin
    pk = bmesh.ops.create_cube(bm_shirt, size=1.0)
    bmesh.ops.scale(bm_shirt, vec=(0.052, 0.010, 0.058), verts=pk["verts"])
    for v in pk["verts"]:
        v.co += Vector((0.068, -0.097, 0.785))
        for p in v.link_faces:
            p.material_index = idx["shirt_trim"]
    bmesh.ops.bevel(bm_shirt, geom=[e for e in bm_shirt.edges if all(vv in pk["verts"] for vv in e.verts)], offset=0.003, segments=1, affect="EDGES")

    def torso_weights(co):
        if co.z < 0.65:
            t = max(0.0, min(1.0, (co.z - 0.56) / 0.09))
            return {"hips": 1.0 - t, "spine": t}
        if co.z < 0.77:
            t = (co.z - 0.65) / 0.12
            return {"spine": 1.0 - t, "chest": t}
        if co.z > 0.89:
            t = min(1.0, (co.z - 0.89) / 0.04)
            return {"chest": 1.0 - 0.5 * t, "neck": 0.5 * t}
        return {"chest": 1.0}

    bind_mesh("Student_Shirt", bm_shirt, torso_weights)

    # === 3. EMERALD CHECKERED MYANMAR PAHSO (WITH REAL WAIST KNOT & CENTER PLEAT!) ===
    bm_longyi = bmesh.new()
    longyi_rings = []
    n_lrings = 20
    for k in range(n_lrings):
        t = k / (n_lrings - 1)
        z = 0.585 - t * 0.415  # 0.585 down to 0.17 (authentic calf/ankle Pahso length!)
        rx = 0.136 + 0.044 * (t ** 0.75)
        ry = 0.106 + 0.092 * (t ** 0.68)
        # Subtle vertical fabric drape ripple
        longyi_rings.append((z, rx, ry, 0.0, -0.006 * t, 32))
    add_lofted_tube(bm_longyi, longyi_rings, cap_bottom=True, cap_top=True, mat_idx=idx["longyi"])

    # Rolled waist tuck band + front traditional Pahso twist knot
    fold_rings = [
        (0.515, 0.144, 0.114, 0, 0, 28),
        (0.592, 0.142, 0.112, 0, 0, 28),
    ]
    add_lofted_tube(bm_longyi, fold_rings, cap_bottom=True, cap_top=True, mat_idx=idx["longyi"])

    knot = bmesh.ops.create_icosphere(bm_longyi, subdivisions=2, radius=0.044)
    for v in knot["verts"]:
        v.co.x = v.co.x * 1.15
        v.co.y = v.co.y * 0.58 - 0.108
        v.co.z = v.co.z * 0.82 + 0.556
        for p in v.link_faces:
            p.material_index = idx["longyi"]

    # Center vertical front overlap pleat flap
    pleat = bmesh.ops.create_cube(bm_longyi, size=1.0)
    bmesh.ops.scale(bm_longyi, vec=(0.062, 0.022, 0.36), verts=pleat["verts"])
    for v in pleat["verts"]:
        t_z = max(0.0, (0.56 - (v.co.z + 0.37)) / 0.36)
        v.co.y -= 0.114 + t_z * 0.072
        v.co.z += 0.370
        for p in v.link_faces:
            p.material_index = idx["longyi"]
    bmesh.ops.bevel(bm_longyi, geom=[e for e in bm_longyi.edges if all(vv in pleat["verts"] for vv in e.verts)], offset=0.006, segments=1, affect="EDGES")

    def longyi_weights(co):
        if co.z >= 0.52:
            return {"hips": 1.0}
        t = max(0.0, min(1.0, (0.52 - co.z) / 0.35))
        side_l = max(0.0, min(1.0, 0.5 + co.x / 0.055))
        side_r = 1.0 - side_l
        hip_w = max(0.04, 1.0 - 1.10 * t)
        leg_w = 1.0 - hip_w
        return {"hips": hip_w, "thigh.L": leg_w * side_l, "thigh.R": leg_w * side_r}

    bind_mesh("Student_Longyi", bm_longyi, longyi_weights, tile_m=0.42)

    # === 4. TAILORED SHORT-SLEEVE ARMS + SCULPTED HANDS ===
    for side, sx in (("L", 1.0), ("R", -1.0)):
        bm_arm = bmesh.new()
        # Shoulder cap + rolled white short sleeve
        sc = bmesh.ops.create_icosphere(bm_arm, subdivisions=2, radius=0.045)
        for v in sc["verts"]:
            v.co.x += sx * 0.136
            v.co.z += 0.845
            for p in v.link_faces:
                p.material_index = idx["shirt"]
        add_capsule_limb(bm_arm, (sx * 0.138, 0, 0.845), (sx * 0.170, 0, 0.728), 0.044, 0.049, rings_count=6, segs=16, mat_idx=idx["shirt"])
        # Rolled cuff ring
        cuff = bmesh.ops.create_cone(bm_arm, cap_ends=True, cap_tris=False, segments=16, radius1=0.052, radius2=0.050, depth=0.022)
        for v in cuff["verts"]:
            v.co = Matrix.Rotation(math.radians(sx * -12), 3, "Y") @ v.co + Vector((sx * 0.168, 0.0, 0.732))
            for p in v.link_faces:
                p.material_index = idx["shirt_trim"]

        # Skin upper arm + forearm
        add_capsule_limb(bm_arm, (sx * 0.166, 0, 0.742), (sx * 0.180, 0, 0.68), 0.036, 0.034, rings_count=4, segs=14, mat_idx=idx["skin"])
        add_capsule_limb(bm_arm, (sx * 0.180, 0, 0.68), (sx * 0.192, -0.024, 0.52), 0.034, 0.028, rings_count=6, segs=14, mat_idx=idx["skin"])

        # Sculpted palm + thumb + grouped finger silhouette
        palm = bmesh.ops.create_icosphere(bm_arm, subdivisions=2, radius=0.031)
        for v in palm["verts"]:
            v.co.x = v.co.x * 0.65 + sx * 0.192
            v.co.y = v.co.y * 0.90 - 0.024
            v.co.z = v.co.z * 1.15 + 0.486
            for p in v.link_faces:
                p.material_index = idx["skin"]
        fingers = bmesh.ops.create_icosphere(bm_arm, subdivisions=2, radius=0.025)
        for v in fingers["verts"]:
            v.co.x = v.co.x * 0.55 + sx * 0.190
            v.co.y = v.co.y * 0.78 - 0.028
            v.co.z = v.co.z * 1.32 + 0.448
            for p in v.link_faces:
                p.material_index = idx["skin"]
        thumb = bmesh.ops.create_icosphere(bm_arm, subdivisions=1, radius=0.013)
        for v in thumb["verts"]:
            v.co.x = v.co.x * 0.75 + sx * 0.175
            v.co.y = v.co.y * 0.90 - 0.048
            v.co.z = v.co.z * 1.35 + 0.478
            for p in v.link_faces:
                p.material_index = idx["skin"]

        def arm_weights(co, s=side):
            if co.z > 0.83:
                return {"chest": 0.42, f"shoulder.{s}": 0.38, f"upper_arm.{s}": 0.20}
            if co.z > 0.79:
                t = max(0.0, min(1.0, (0.83 - co.z) / 0.04))
                return {f"shoulder.{s}": 1.0 - t, f"upper_arm.{s}": t}
            if co.z > 0.70:
                return {f"upper_arm.{s}": 1.0}
            if co.z > 0.66:
                t = (0.70 - co.z) / 0.04
                return {f"upper_arm.{s}": 1.0 - t, f"forearm.{s}": t}
            if co.z > 0.535:
                return {f"forearm.{s}": 1.0}
            if co.z > 0.505:
                t = (0.535 - co.z) / 0.03
                return {f"forearm.{s}": 1.0 - t, f"hand.{s}": t}
            return {f"hand.{s}": 1.0}

        bind_mesh(f"Student_Arm_{side}", bm_arm, arm_weights)

    # === 5. LEGS, SCULPTED FEET & RUBBER Y-STRAP FLIP-FLOPS (NYAT-PHANAT) ===
    for side, sx in (("L", 1.0), ("R", -1.0)):
        bm_leg = bmesh.new()
        add_capsule_limb(bm_leg, (sx * 0.084, 0.0, 0.54), (sx * 0.084, -0.012, 0.30), 0.042, 0.037, rings_count=8, segs=12, mat_idx=idx["skin"])
        add_capsule_limb(bm_leg, (sx * 0.084, -0.012, 0.30), (sx * 0.084, 0.0, 0.068), 0.040, 0.030, rings_count=8, segs=12, mat_idx=idx["skin"])

        # Foot body + sculpted toe box
        ft = bmesh.ops.create_icosphere(bm_leg, subdivisions=2, radius=0.044)
        for v in ft["verts"]:
            v.co.x = v.co.x * 0.88 + sx * 0.084
            v.co.y = v.co.y * 1.88 - 0.066
            v.co.z = v.co.z * 0.58 + 0.044
            for p in v.link_faces:
                p.material_index = idx["skin"]

        # Beveled rubber sandal sole resting cleanly at Z=0
        sl = bmesh.ops.create_cube(bm_leg, size=1.0)
        bmesh.ops.scale(bm_leg, vec=(0.092, 0.202, 0.022), verts=sl["verts"])
        for v in sl["verts"]:
            v.co += Vector((sx * 0.084, -0.068, 0.011))
            for p in v.link_faces:
                p.material_index = idx["sandal_sole"]
        bmesh.ops.bevel(bm_leg, geom=[e for e in bm_leg.edges if all(vv in sl["verts"] for vv in e.verts)], offset=0.006, segments=2, affect="EDGES")

        # Y-strap meeting cleanly at the front toe-gap
        for st_off in (-0.026, 0.026):
            st = bmesh.ops.create_cube(bm_leg, size=1.0)
            bmesh.ops.scale(bm_leg, vec=(0.012, 0.082, 0.010), verts=st["verts"])
            for v in st["verts"]:
                t_front = max(0.0, min(1.0, (-v.co.y + 0.041) / 0.082))
                v.co.x = v.co.x + sx * 0.084 + st_off * (1.0 - t_front * 0.85)
                v.co.y -= 0.086
                v.co.z += 0.056 - t_front * 0.018
                for p in v.link_faces:
                    p.material_index = idx["sandal_strap"]

        def leg_weights(co, s=side):
            if co.z > 0.34:
                return {f"thigh.{s}": 1.0}
            if co.z > 0.27:
                t = (0.34 - co.z) / 0.07
                return {f"thigh.{s}": 1.0 - t, f"shin.{s}": t}
            if co.z > 0.088:
                return {f"shin.{s}": 1.0}
            if co.z > 0.056:
                t = (0.088 - co.z) / 0.032
                return {f"shin.{s}": 1.0 - t, f"foot.{s}": t}
            if co.y < -0.10:
                return {f"foot.{s}": 0.65, f"toe.{s}": 0.35}
            return {f"foot.{s}": 1.0}

        bind_mesh(f"Student_Leg_{side}", bm_leg, leg_weights)

    # === 6. EMBROIDERED WOVEN SHAN SHOULDER SATCHEL WITH TASSELS ===
    bm_bag = bmesh.new()
    loop_pts = []
    for k in range(12):
        t = k / 11.0
        x = -0.095 + t * 0.265
        z = 0.895 - t * 0.320
        y = -0.106 - 0.014 * math.sin(math.pi * t) + 0.048 * (t ** 1.5)
        loop_pts.append((x, y, z))
    for k in range(12):
        t = k / 11.0
        x = 0.170 - t * 0.265
        z = 0.575 + t * 0.320
        y = 0.068 + 0.014 * math.sin(math.pi * t) + 0.044 * (t ** 0.7)
        loop_pts.append((x, y, z))
    loop_pts.append((-0.095, 0.0, 0.915))

    n_lp = len(loop_pts)
    rings = []
    for x, y, z in loop_pts:
        off_y = 0.005 if y < 0 else -0.005
        v0 = bm_bag.verts.new((x - 0.020, y - off_y, z + 0.005))
        v1 = bm_bag.verts.new((x + 0.020, y - off_y, z - 0.005))
        v2 = bm_bag.verts.new((x + 0.020, y + off_y, z - 0.005))
        v3 = bm_bag.verts.new((x - 0.020, y + off_y, z + 0.005))
        rings.append((v0, v1, v2, v3))
    for i in range(n_lp):
        j = (i + 1) % n_lp
        r0, r1 = rings[i], rings[j]
        for s in range(4):
            s_next = (s + 1) % 4
            f = bm_bag.faces.new((r0[s], r0[s_next], r1[s_next], r1[s]))
            f.material_index = idx["shan_bag"]

    # Main woven Shan satchel body + fold-over top flap + braided corner tassels
    pb = bmesh.ops.create_cube(bm_bag, size=1.0)
    bmesh.ops.scale(bm_bag, vec=(0.076, 0.195, 0.215), verts=pb["verts"])
    for v in pb["verts"]:
        v.co += Vector((0.175, 0.015, 0.505))
        for p in v.link_faces:
            p.material_index = idx["shan_bag"]
    bmesh.ops.bevel(bm_bag, geom=[e for e in bm_bag.edges if all(vv in pb["verts"] for vv in e.verts)], offset=0.014, segments=2, affect="EDGES")

    # Folded embroidered top flap
    fl = bmesh.ops.create_cube(bm_bag, size=1.0)
    bmesh.ops.scale(bm_bag, vec=(0.022, 0.198, 0.088), verts=fl["verts"])
    for v in fl["verts"]:
        v.co += Vector((0.212, 0.015, 0.562))
        for p in v.link_faces:
            p.material_index = idx["shan_bag"]
    bmesh.ops.bevel(bm_bag, geom=[e for e in bm_bag.edges if all(vv in fl["verts"] for vv in e.verts)], offset=0.006, segments=2, affect="EDGES")

    # Cute corner tassels hanging on front & back bag edges
    for ty_o in (-0.082, 0.112):
        ts = bmesh.ops.create_cone(bm_bag, cap_ends=True, cap_tris=False, segments=10, radius1=0.015, radius2=0.006, depth=0.058)
        for v in ts["verts"]:
            v.co += Vector((0.185, ty_o, 0.382))
            for p in v.link_faces:
                p.material_index = idx["crimson"]

    def bag_weights(co):
        if co.z > 0.74:
            return {"chest": 1.0}
        t = max(0.0, min(1.0, (0.74 - co.z) / 0.26))
        return {"chest": 1.0 - 0.65 * t, "spine": 0.65 * t}

    bind_mesh("Student_ShanBag", bm_bag, bag_weights, tile_m=0.35)


def animate_walk_cycle(arm_obj):
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="POSE")

    for pb in arm_obj.pose.bones:
        pb.rotation_mode = "XYZ"
        pb.location = (0, 0, 0)
        pb.rotation_euler = (0, 0, 0)

    idle_act = bpy.data.actions.new("Student_Idle")
    idle_act.use_fake_user = True
    arm_obj.animation_data_create()
    arm_obj.animation_data.action = idle_act
    for f, dz, chest_x, head_x in [(1, 0.0, 0.0, 0.0), (25, 0.005, -0.022, 0.015), (49, 0.0, 0.0, 0.0)]:
        arm_obj.pose.bones["hips"].location = (0, dz, 0)
        arm_obj.pose.bones["hips"].keyframe_insert("location", frame=f)
        arm_obj.pose.bones["chest"].rotation_euler = (chest_x, 0, 0)
        arm_obj.pose.bones["chest"].keyframe_insert("rotation_euler", frame=f)
        arm_obj.pose.bones["head"].rotation_euler = (head_x, 0, 0)
        arm_obj.pose.bones["head"].keyframe_insert("rotation_euler", frame=f)

    walk_act = bpy.data.actions.new("Student_WalkCycle")
    walk_act.use_fake_user = True
    arm_obj.animation_data.action = walk_act

    keyframes = {
        1: (-0.012, 5, 4, -5, -3, 26, -4, 16, -20, -16, -20, -20, 14, 22, 26),
        5: (-0.024, 3, 5, -3, -2, 14, -16, 0, -16, -34, -12, -22, 12, 24, 28),
        9: (0.014, 0, 3, 0, -1, -2, -4, 0, 12, -42, -10, 0, 16, 0, 18),
        13: (0.020, -3, 3, 3, -2, -14, -6, -8, 24, -10, 8, 16, 22, -14, 14),
        17: (-0.012, -5, 4, 5, -3, -20, -16, -20, 26, -4, 16, 22, 26, -20, 14),
        21: (-0.024, -3, 5, 3, -2, -16, -34, -12, 14, -16, 0, 24, 28, -22, 12),
        25: (0.014, 0, 3, 0, -1, 12, -42, -10, -2, -4, 0, 0, 18, 0, 16),
        29: (0.020, 3, 3, -3, -2, 24, -10, 8, -14, -6, -8, -14, 14, 16, 22),
        33: (-0.012, 5, 4, -5, -3, 26, -4, 16, -20, -16, -20, -20, 14, 22, 26),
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
                kp.interpolation = "BEZIER"
                kp.handle_left_type = "AUTO_CLAMPED"
                kp.handle_right_type = "AUTO_CLAMPED"
            fc.modifiers.new(type="CYCLES")

    bpy.ops.object.mode_set(mode="OBJECT")

    # Stage hero along the central cobble walkway looking cheerfully toward the quad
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
                kp.interpolation = "LINEAR"

    bpy.context.scene.frame_start = 1
    bpy.context.scene.frame_end = 128
    bpy.context.scene.frame_set(56)


def build_character_and_walk():
    remove_existing_character()
    col = get_or_create_collection("Character_Student")

    mat_list = [
        make_pbr_char_mat("Char_Skin", (0.46, 0.25, 0.14), roughness=0.52, subsurface=0.04),
        make_pbr_char_mat("Char_RosyBlush", (0.54, 0.22, 0.14), roughness=0.58, subsurface=0.04),
        make_pbr_char_mat("Char_Thanaka", (0.84, 0.68, 0.28), roughness=0.84),
        make_pbr_char_mat("Char_Hair", (0.025, 0.020, 0.018), roughness=0.55, coat=0.18),
        make_pbr_char_mat("Char_EyeWhite", (0.99, 0.99, 0.98), roughness=0.18),
        make_pbr_char_mat("Char_Iris", (0.24, 0.13, 0.07), roughness=0.16, coat=0.80),
        make_pbr_char_mat("Char_EyeDark", (0.03, 0.02, 0.02), roughness=0.06, coat=1.0),
        make_pbr_char_mat("Char_Mouth", (0.48, 0.19, 0.16), roughness=0.52),
        make_pbr_char_mat("Char_ShirtWhite", (0.97, 0.96, 0.92), roughness=0.78, sheen=0.20),
        make_pbr_char_mat("Char_ShirtTrim", (0.91, 0.90, 0.86), roughness=0.76, sheen=0.18),
        make_pbr_char_mat("Char_LongyiPlaid", (0.12, 0.38, 0.22), roughness=0.82, sheen=0.25, tex_stem="pahso_plaid", normal_strength=0.9),
        make_pbr_char_mat("Char_ShanBag", (0.58, 0.18, 0.15), roughness=0.84, sheen=0.25, tex_stem="shan_weave", normal_strength=1.1),
        make_pbr_char_mat("Char_CrimsonTassel", (0.72, 0.18, 0.14), roughness=0.84),
        make_pbr_char_mat("Char_SandalSole", (0.20, 0.14, 0.10), roughness=0.72),
        make_pbr_char_mat("Char_SandalStrap", (0.12, 0.32, 0.22), roughness=0.66),
    ]
    idx = {
        "skin": 0, "blush": 1, "thanaka": 2, "hair": 3,
        "eye_white": 4, "iris": 5, "eye_dark": 6, "mouth": 7,
        "shirt": 8, "shirt_trim": 9, "longyi": 10,
        "shan_bag": 11, "crimson": 12, "sandal_sole": 13, "sandal_strap": 14,
    }
    mats = {"list": mat_list, "idx": idx}

    arm_obj = create_armature(col)
    build_student_meshes(col, arm_obj, mats)
    animate_walk_cycle(arm_obj)
    print("Style-4 Pixar Myanmar student character and walk cycle built successfully!")


if __name__ == "__main__":
    build_character_and_walk()
