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
from mathutils.bvhtree import BVHTree
from bpy_extras import anim_utils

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

# M2 "bouncy pose-to-pose" clips (style kit doc 02): (action name, last frame) at 24 fps.
# "-loop" suffix = Godot enables looping on import.
M2_ACTIONS = (
    ("Student_JumpStart", 7),
    ("Student_JumpAir-loop", 17),
    ("Student_Land", 9),
    ("Student_HitchStart", 9),
    ("Student_Glide-loop", 25),
)

# Cubic Bezier for the crown cowlick (root hidden inside the hair cap, tip curling back).
HAIR_TUFT_PATH = ((0.0, 0.030, 1.285), (0.0, 0.026, 1.338), (0.0, 0.062, 1.372), (0.0, 0.108, 1.360))

# 2D UV-swap face (style kit doc 02): a thin patch floating over the face, UVs on atlas cell 0
# (Blender v is bottom-up, so the atlas's top-left cell is u 0..1/3, v 2/3..1).
FACE_Z_TOP = 1.19          # atlas cell top edge (under the fringe)
FACE_Z_SPAN = 0.235        # height of one atlas cell on the face
FACE_Z_BOTTOM = 0.975      # patch stops above the chin taper (UVs still follow the full span)
FACE_AZIMUTH = math.radians(40.0)
FACE_OFFSET = 0.005        # metres off the skin (the kit's +0.001 z-fights on phones)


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
    for act_name in ("Student_WalkCycle", "Student_Idle", "Student_WorldWalk") + tuple(a for a, _ in M2_ACTIONS):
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


def make_face_atlas_mat(name):
    """Unlit-looking face atlas preview for Blender (Godot swaps in face_uv_swap.gdshader)."""
    if name in bpy.data.materials:
        bpy.data.materials.remove(bpy.data.materials[name])
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Roughness"].default_value = 0.9
    path = os.path.join(TEX_DIR, "face_atlas.png")
    if os.path.exists(path):
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(path, check_existing=True)
        tex.interpolation = "Closest"
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "DITHERED"
    mat.diffuse_color = (0.23, 0.15, 0.13, 1.0)
    return mat


def set_smooth(obj):
    for p in obj.data.polygons:
        p.use_smooth = True


def add_lofted_tube(bm, rings, cap_bottom=True, cap_top=True, mat_idx=0):
    # Faces wind outward only when the rings go bottom -> top. A top-down list (the pahso)
    # used to come out inside-out, so the game's back-face culling hid the front of the
    # skirt and the legs showed through. Normalise the order here.
    if rings[0][0] > rings[-1][0]:
        rings = list(reversed(rings))
        cap_bottom, cap_top = cap_top, cap_bottom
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

    # --- Secondary-motion chains for Godot's SpringBoneSimulator3D (M2) ---
    # Shan bag: hangs from the strap end at the right hip; two links so it swings, then settles.
    bag1 = add_bone("bag.01", (0.170, 0.015, 0.660), (0.175, 0.015, 0.520), parent=chest)
    bag2 = add_bone("bag.02", (0.175, 0.015, 0.520), (0.180, 0.015, 0.400), parent=bag1, connected=True)
    # Tassels on the bag's bottom corners (front = -Y).
    for name, ty in (("tassel.F", -0.082), ("tassel.B", 0.112)):
        add_bone(name, (0.185, ty, 0.405), (0.185, ty, 0.350), parent=bag2)
    # Cowlick on the crown: bounces on every landing.
    tuft1 = add_bone("hair_tuft.01", HAIR_TUFT_PATH[0], (0.0, 0.034, 1.335), parent=head)
    add_bone("hair_tuft.02", (0.0, 0.034, 1.335), HAIR_TUFT_PATH[3], parent=tuft1, connected=True)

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
    def bind_mesh(name, bm, weight_fn, tile_m=0.45, keep_uvs=False):
        if not keep_uvs:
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

    # Snapshot the bare skull (only the neck, which sits inside it, is in the bmesh so far) for
    # projecting the face overlay; rays are cast inward from outside so the neck is never hit.
    skull_bvh = BVHTree.FromBMesh(bm_head)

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

    # No modelled eyes, brows or mouth: the face is a 2D UV-swap overlay (Student_FaceOverlay,
    # built after the head) so Godot can swap expressions with one shader uniform.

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

    # === 1b. 2D UV-SWAP FACE OVERLAY (style kit: "EyesMesh/MouthMesh floating off the head") ===
    # A 14x12 grid raycast onto the bare skull and lifted FACE_OFFSET along its normal.
    # Columns sweep +-FACE_AZIMUTH around the -Y front; UVs cover atlas cell 0 only, and
    # Godot's face_uv_swap shader adds (cell * 1/3) to pick the expression.
    bm_face = bmesh.new()
    cols, rows = 14, 12
    grid = []
    for r_i in range(rows + 1):
        z = FACE_Z_TOP - (FACE_Z_TOP - FACE_Z_BOTTOM) * r_i / rows
        row = []
        for c_i in range(cols + 1):
            a = -FACE_AZIMUTH + 2.0 * FACE_AZIMUTH * c_i / cols
            ray = Vector((math.sin(a), -math.cos(a), 0.0))
            loc, nrm, _i, _d = skull_bvh.ray_cast(Vector((0.0, 0.0, z)) + ray * 0.5, -ray)
            if loc is None:  # past the chin taper: reuse the row above
                loc, nrm = grid[-1][c_i][1], grid[-1][c_i][2]
            v = bm_face.verts.new(loc + nrm * FACE_OFFSET)
            uv = (c_i / cols / 3.0, 1.0 - (FACE_Z_TOP - z) / FACE_Z_SPAN / 3.0)
            row.append((v, loc, nrm, uv))
        grid.append(row)
    uv_layer = bm_face.loops.layers.uv.verify()
    for r_i in range(rows):
        for c_i in range(cols):
            quad = (grid[r_i][c_i], grid[r_i + 1][c_i], grid[r_i + 1][c_i + 1], grid[r_i][c_i + 1])
            f = bm_face.faces.new([q[0] for q in quad])  # CCW seen from the front
            f.material_index = idx["face"]
            for loop, q in zip(f.loops, quad):
                loop[uv_layer].uv = q[3]
    bm_face.normal_update()
    bm_face.faces.ensure_lookup_table()
    if bm_face.faces[0].normal.y > 0.0:  # must face -Y (out of the face)
        bmesh.ops.reverse_faces(bm_face, faces=list(bm_face.faces), flip_multires=False)
    bind_mesh("Student_FaceOverlay", bm_face, lambda co: {"head": 1.0}, keep_uvs=True)

    # === 1c. CROWN COWLICK on its own spring chain (hair_tuft.01 -> hair_tuft.02) ===
    def bezier(t):
        p = [Vector(c) for c in HAIR_TUFT_PATH]
        u = 1.0 - t
        return p[0] * u ** 3 + p[1] * 3 * u * u * t + p[2] * 3 * u * t * t + p[3] * t ** 3

    bm_tuft = bmesh.new()
    n_rings, n_segs = 9, 8
    for offset, scale, lean in ((Vector((0.006, 0.0, 0.0)), 1.0, 0.0), (Vector((-0.026, 0.010, -0.008)), 0.72, -0.45)):
        root = Vector(HAIR_TUFT_PATH[0])
        lean_m = Matrix.Rotation(lean, 3, "Y")
        rings = []
        for k in range(n_rings + 1):
            t = k / n_rings
            p = bezier(t)
            tangent = (bezier(min(1.0, t + 0.02)) - bezier(max(0.0, t - 0.02))).normalized()
            side = Vector((1.0, 0.0, 0.0))
            normal = tangent.cross(side).normalized()
            radius = (0.017 * (1.0 - t) ** 0.8 + 0.0015) * scale
            ring = []
            for s in range(n_segs):
                ang = 2.0 * math.pi * s / n_segs
                local = (p - root) * scale + side * math.cos(ang) * radius + normal * math.sin(ang) * radius * 0.6
                ring.append(bm_tuft.verts.new(root + lean_m @ local + offset))
            rings.append(ring)
        for k in range(n_rings):
            for s in range(n_segs):
                s2 = (s + 1) % n_segs
                f = bm_tuft.faces.new((rings[k][s], rings[k][s2], rings[k + 1][s2], rings[k + 1][s]))
                f.material_index = idx["hair"]
        bm_tuft.faces.new(list(reversed(rings[0]))).material_index = idx["hair"]
        bm_tuft.faces.new(rings[-1]).material_index = idx["hair"]
    bm_tuft.normal_update()
    bmesh.ops.recalc_face_normals(bm_tuft, faces=list(bm_tuft.faces))
    tuft_samples = [bezier(i / 40.0) for i in range(41)]

    def tuft_weights(co):
        # Position along the lock (0 = root, 1 = tip) from the nearest sample of the path.
        t = min(range(41), key=lambda i: (Vector((0.0, co.y, co.z)) - Vector((0.0, tuft_samples[i].y, tuft_samples[i].z))).length) / 40.0
        if t < 0.12:
            return {"head": 1.0}
        if t < 0.35:
            w = (t - 0.12) / 0.23
            return {"head": 1.0 - w, "hair_tuft.01": w}
        if t < 0.55:
            w = (t - 0.35) / 0.20
            return {"hair_tuft.01": 1.0 - w, "hair_tuft.02": w}
        return {"hair_tuft.02": 1.0}

    bind_mesh("Student_HairTuft", bm_tuft, tuft_weights)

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

    longyi_obj = bind_mesh("Student_Longyi", bm_longyi, longyi_weights, tile_m=0.42)

    # "Hitched" shape key (ခါးတောင်းကျိုက်): for sprinting the pahso is hitched up to just above
    # the knee and snugged around the legs. Godot blends it in when the airplane sprint starts.
    longyi_obj.shape_key_add(name="Basis", from_mix=False)
    hitched = longyi_obj.shape_key_add(name="Hitched", from_mix=False)
    for i, v in enumerate(longyi_obj.data.vertices):
        co = v.co
        if co.z >= 0.52:
            continue
        k = min(1.0, (0.52 - co.z) / 0.35)
        hitched.data[i].co = Vector((co.x * (1.0 - 0.12 * k), co.y * (1.0 - 0.20 * k), 0.52 - (0.52 - co.z) * 0.42))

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
                p.material_index = idx["tassel"]

    def bag_weights(co):
        if co.x > 0.12 and co.z < 0.396:
            # Tassel tips below the bag's bottom edge swing on their own bones.
            return {"tassel.F" if co.y < 0.015 else "tassel.B": 1.0}
        if co.x > 0.12 and co.z < 0.64:
            # Bag body, flap and the strap's last few cm ride the bag.01 -> bag.02 spring chain.
            if co.z > 0.56:
                t = (0.64 - co.z) / 0.08
                return {"chest": 1.0 - t, "bag.01": t}
            s = max(0.0, min(1.0, (0.56 - co.z) / 0.12))
            return {"bag.01": 1.0 - s, "bag.02": s}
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
    # Breathing + a slow weight shift: hips sway, head tilts against it, arms settle out.
    for f, dz, chest_x, head_x, sway, tilt, arm_out in [
        (1, 0.0, 0.0, 0.0, 0.0, 0.0, 6.0),
        (13, 0.006, -0.02, 0.02, 2.5, -3.0, 9.0),
        (25, 0.002, -0.03, 0.01, 0.0, 0.0, 6.0),
        (37, 0.006, -0.02, 0.02, -2.5, 3.0, 9.0),
        (49, 0.0, 0.0, 0.0, 0.0, 0.0, 6.0),
    ]:
        bones = arm_obj.pose.bones
        bones["hips"].location = (0, dz, 0)
        bones["hips"].keyframe_insert("location", frame=f)
        bones["hips"].rotation_euler = (0, math.radians(sway), 0)
        bones["hips"].keyframe_insert("rotation_euler", frame=f)
        bones["chest"].rotation_euler = (chest_x, 0, 0)
        bones["chest"].keyframe_insert("rotation_euler", frame=f)
        bones["head"].rotation_euler = (head_x, math.radians(tilt), 0)
        bones["head"].keyframe_insert("rotation_euler", frame=f)
        bones["upper_arm.L"].rotation_euler = (0, 0, math.radians(arm_out))  # +Z = outward on L
        bones["upper_arm.L"].keyframe_insert("rotation_euler", frame=f)
        bones["upper_arm.R"].rotation_euler = (0, 0, math.radians(-arm_out))
        bones["upper_arm.R"].keyframe_insert("rotation_euler", frame=f)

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

        # Arm swing x1.35 for the kit's bouncy pose-to-pose read.
        pb["upper_arm.L"].rotation_euler = (r(uaL * 1.35), 0.0, r(-5))
        pb["forearm.L"].rotation_euler = (r(faL), 0.0, 0.0)
        pb["upper_arm.R"].rotation_euler = (r(uaR * 1.35), 0.0, r(5))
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


# Bones the M2 clips key. Spring chains (bag.*, tassel.*, hair_tuft.*) are never keyed:
# Godot's SpringBoneSimulator3D owns them.
POSE_BONES = (
    "spine", "chest", "head",
    "thigh.L", "shin.L", "foot.L", "thigh.R", "shin.R", "foot.R",
    "upper_arm.L", "forearm.L", "upper_arm.R", "forearm.R",
)


def pose(hips_z=0.0, spine=0.0, chest=0.0, head=0.0, legs=None, arms=None):
    """One key pose in degrees. Conventions (bone roll faces -Y): +X swings a limb or the spine
    forward, shin -X bends the knee, foot +X lifts the toes. Arms take (forward, outward, elbow),
    where outward lifts the arm away from the body sideways on either side.
    legs = ((thigh, shin, foot) for L, (thigh, shin, foot) for R)."""
    legs = legs or ((0, 0, 0), (0, 0, 0))
    arms = arms or ((0, 0, 8), (0, 0, 8))
    out = {"hips_z": hips_z, "spine": (spine, 0, 0), "chest": (chest, 0, 0), "head": (head, 0, 0)}
    for side, (th, sn, ft) in zip(("L", "R"), legs):
        out[f"thigh.{side}"] = (th, 0, 0)
        out[f"shin.{side}"] = (sn, 0, 0)
        out[f"foot.{side}"] = (ft, 0, 0)
    for side, sign, (fwd, outward, elbow) in zip(("L", "R"), (1.0, -1.0), arms):
        out[f"upper_arm.{side}"] = (fwd, 0, sign * outward)  # +Z moves an arm toward +X
        out[f"forearm.{side}"] = (elbow, 0, 0)
    return out


def crouch(drop):
    """Leg angles that lower the hips by `drop` metres while keeping the feet planted and flat."""
    theta = math.degrees(math.acos(max(-1.0, 1.0 - drop / 0.492)))  # thigh + shin length
    return (theta, -2.0 * theta, theta)


def m2_clip_poses():
    c20, c33, c16, c23 = crouch(0.03), crouch(0.08), crouch(0.02), crouch(0.04)
    return {
        # Takeoff: a crouch snapping into a joyful arms-up stretch (the jump itself is instant).
        "Student_JumpStart": [
            (1, pose(-0.04, spine=12, head=-6, legs=(c23, c23), arms=((-35, 10, 15), (-35, 10, 15)))),
            # Arms flung up in a "V" (kit pose sheet). Above ~90 deg forward the "outward" angle
            # flips side, so it is negative here: +25 crossed both arms over the face.
            (3, pose(0.02, spine=-6, head=-8, legs=((-6, -4, -28), (-6, -4, -28)), arms=((160, -38, 12), (160, -38, 12)))),
            (7, pose(0.02, spine=-4, head=-4, legs=((10, -20, -22), (-4, -6, -22)), arms=((150, -45, 18), (150, -45, 18)))),
        ],
        # Airborne: knees tucked and pedalling slowly, arms wide like a kid flying.
        "Student_JumpAir-loop": [
            # Arms spread to the sides a little above level (40 deg forward read as zombie arms).
            (1, pose(0.0, spine=-2, head=-6, legs=((38, -62, 10), (12, -28, -10)), arms=((2, 95, 18), (2, 95, 18)))),
            (9, pose(0.01, spine=0, head=-8, legs=((12, -28, -10), (38, -62, 10)), arms=((-6, 86, 26), (-6, 86, 26)))),
            (17, pose(0.0, spine=-2, head=-6, legs=((38, -62, 10), (12, -28, -10)), arms=((2, 95, 18), (2, 95, 18)))),
        ],
        # Landing: contact, deep squash, rebound, settle (kit: "squash on landing").
        "Student_Land": [
            (1, pose(-0.03, spine=10, head=4, legs=(c20, c20), arms=((20, 30, 20), (20, 30, 20)))),
            (3, pose(-0.08, spine=22, head=-8, legs=(c33, c33), arms=((45, 28, 35), (45, 28, 35)))),
            (6, pose(-0.02, spine=6, legs=(c16, c16), arms=((10, 12, 15), (10, 12, 15)))),
            (9, pose()),
        ],
        # Pahso hitch (ခါးတောင်းကျိုက်): reach down, yank the longyi up to the waist, lean into the sprint.
        "Student_HitchStart": [
            (1, pose(0.0, spine=8, arms=((0, 0, 10), (0, 0, 10)))),
            (3, pose(-0.03, spine=20, head=-10, legs=(c20, c20), arms=((18, 8, 20), (18, 8, 20)))),
            (6, pose(0.01, spine=4, head=-4, arms=((-28, 18, 95), (-28, 18, 95)))),
            (9, pose(0.0, spine=12, legs=((25, -30, 0), (-15, -20, 0)), arms=((10, 40, 20), (10, 40, 20)))),
        ],
        # Parasol glide: right hand high on the parasol, left arm out for balance, feet dangling.
        "Student_Glide-loop": [
            (1, pose(0.0, spine=-5, head=-6, legs=((14, -30, -25), (-4, -12, -25)), arms=((10, 55, 25), (12, 165, 10)))),
            (13, pose(0.01, spine=-3, head=-4, legs=((-4, -12, -25), (14, -30, -25)), arms=((4, 62, 20), (16, 160, 12)))),
            (25, pose(0.0, spine=-5, head=-6, legs=((14, -30, -25), (-4, -12, -25)), arms=((10, 55, 25), (12, 165, 10)))),
        ],
    }


def animate_m2_clips(arm_obj):
    """Authors the M2 pose-to-pose clips as standalone actions (exported as their own glTF clips)."""
    prev = arm_obj.animation_data.action
    prev_loc, prev_rot = arm_obj.location.copy(), arm_obj.rotation_euler.copy()
    pb = arm_obj.pose.bones
    clips = m2_clip_poses()
    for name, _last in M2_ACTIONS:
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        arm_obj.animation_data.action = act
        for frame, p in clips[name]:
            pb["hips"].rotation_mode = "XYZ"
            pb["hips"].location = (0.0, p["hips_z"], 0.0)
            pb["hips"].rotation_euler = (0.0, 0.0, 0.0)
            pb["hips"].keyframe_insert("location", frame=frame)
            pb["hips"].keyframe_insert("rotation_euler", frame=frame)
            for b in POSE_BONES:
                pb[b].rotation_mode = "XYZ"
                pb[b].rotation_euler = tuple(math.radians(a) for a in p[b])
                pb[b].keyframe_insert("rotation_euler", frame=frame)
        cb = anim_utils.action_get_channelbag_for_slot(act, arm_obj.animation_data.action_slot)
        if cb is not None:
            for fc in cb.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "BEZIER"
                    kp.handle_left_type = "AUTO_CLAMPED"
                    kp.handle_right_type = "AUTO_CLAMPED"
    for b in pb:  # leave the rig in its rest pose
        b.location = (0, 0, 0)
        b.rotation_euler = (0, 0, 0)
    arm_obj.animation_data.action = prev
    arm_obj.location, arm_obj.rotation_euler = prev_loc, prev_rot


def build_character_and_walk():
    remove_existing_character()
    col = get_or_create_collection("Character_Student")

    # Linear-light Base Colors. Accents follow the kit's 10% pops on the hero's props:
    # hero-red Shan bag, sunshine-yellow flip-flops and tassels, scarf-teal straps.
    mat_list = [
        make_pbr_char_mat("Char_Skin", (0.46, 0.25, 0.14), roughness=0.52, subsurface=0.04),
        make_pbr_char_mat("Char_RosyBlush", (0.54, 0.22, 0.14), roughness=0.58, subsurface=0.04),
        make_pbr_char_mat("Char_Thanaka", (0.84, 0.68, 0.28), roughness=0.84),
        make_pbr_char_mat("Char_Hair", (0.025, 0.020, 0.018), roughness=0.55, coat=0.18),
        make_face_atlas_mat("Char_FaceAtlas"),
        make_pbr_char_mat("Char_ShirtWhite", (0.97, 0.96, 0.92), roughness=0.78, sheen=0.20),
        make_pbr_char_mat("Char_ShirtTrim", (0.91, 0.90, 0.86), roughness=0.76, sheen=0.18),
        make_pbr_char_mat("Char_LongyiPlaid", (0.12, 0.38, 0.22), roughness=0.82, sheen=0.25, tex_stem="pahso_plaid", normal_strength=0.9),
        make_pbr_char_mat("Char_ShanBag", (0.80, 0.09, 0.07), roughness=0.84, sheen=0.25, tex_stem="shan_weave", normal_strength=1.1),
        make_pbr_char_mat("Char_YellowTassel", (1.0, 0.672, 0.061), roughness=0.84),   # #FFD646
        make_pbr_char_mat("Char_SandalSole", (1.0, 0.672, 0.061), roughness=0.72),     # #FFD646
        make_pbr_char_mat("Char_SandalStrap", (0.038, 0.381, 0.337), roughness=0.66),  # #37A69D
    ]
    idx = {
        "skin": 0, "blush": 1, "thanaka": 2, "hair": 3, "face": 4,
        "shirt": 5, "shirt_trim": 6, "longyi": 7,
        "shan_bag": 8, "tassel": 9, "sandal_sole": 10, "sandal_strap": 11,
    }
    mats = {"list": mat_list, "idx": idx}

    arm_obj = create_armature(col)
    build_student_meshes(col, arm_obj, mats)
    animate_walk_cycle(arm_obj)
    animate_m2_clips(arm_obj)
    print("Style-4 Pixar Myanmar student character and walk cycle built successfully!")


if __name__ == "__main__":
    build_character_and_walk()
