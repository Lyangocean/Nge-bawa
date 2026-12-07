"""Stage 4D: surface-preserving hair optimisation. Isolated from production; reads the approved
stage 4A head, writes Art/Blockout/stage4d/.

    uv run --no-project --python 3.12 --with numpy --with scipy --with trimesh --with embreex \
        --with pymeshlab --with pillow python Art/Scripts/stage4d_hair.py [prepare|decimate|all]

Nothing is rebuilt: every output triangle comes from the approved 4A TRELLIS hair surface, and the
original 4A hair texture is reused byte for byte (UVs are carried through the decimation).
  1. Weld the 4A hair by position (UVs stay per corner), cut the cowlick out as its own mesh
     (Student_HairTuft, same box as stage 4C).
  2. Back reshape by smooth displacement along the ray from the head centre:
     - occiput: a broad, smooth bump that rounds the flat vertical back toward the sheet's side
       view (more volume behind the ear, fading out toward the crown and the temples);
     - cover: wherever the approved head skin pokes through the back hair (the ridge at the nape,
       the "nape bar"), the hair is moved out to cover it by 2 mm, with the field widened and
       blurred so the locks move as a whole. The head itself is not touched.
     The field is smooth, so the lock relief, layering and edges are kept; nothing is added.
  3. Hidden-sheet removal: orthographic rays from N_DIRS directions over the whole sphere (dense
     grid, jittered), occluded by the displaced hair, the head skin and the ears. Faces never hit
     first are hidden; visible faces grow by DILATE rings (safety). Faces seen mostly from their
     back side are flipped so the seen side is the front.
  4. Hole check: CHECK_DIRS new directions on a finer grid compare the first hit of the full and
     the culled hair. A "hole" is a ray that hit hair before and now goes >2 mm deeper or to skin.
  5. UV-preserving quadric decimation (pymeshlab, with texture) to each target in TARGETS, cowlick
     to TUFT_TRIS. Normals: smooth with a crease angle so lock edges stay crisp.
  6. Each candidate = the 4A head nodes copied byte for byte + the new hair nodes.
Frame: x = his left, y = back, z = up, normalised (original model 1.0 tall); GLBs are in game metres.
"""
from __future__ import annotations

import json
import math
import struct
import sys
from pathlib import Path

import numpy as np
import pymeshlab
import trimesh
from scipy import ndimage
from scipy.interpolate import RegularGridInterpolator
from trimesh.ray.ray_pyembree import RayMeshIntersector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from glb_tools import _split, identical, merge, read  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
S3 = ROOT / "Art" / "Blockout" / "stage3"
S4A = ROOT / "Art" / "Blockout" / "stage4a"
OUT = ROOT / "Art" / "Blockout" / "stage4d"
SRC = S4A / "student_head_poc.glb"
HEAD_NODES = ["Student_Body", "Student_HeadSkin", "Student_Ear_R", "Student_Ear_L", "Student_FaceOverlay"]

# ---- parameters ---------------------------------------------------------------------------
TUFT_BOX = ((-0.06, 0.06), (-0.10, -0.035), 0.968)   # cowlick: x range, y range, z above (as stage 4C)
OCC_AMP = 0.014            # occiput bump peak (normalised; x1.418 in game metres)
OCC_AZ = (95.0, 145.0)     # |azimuth| ramp of the bump (0 = front, 180 = back)
OCC_UP = (15.0, 60.0)      # elevation where the bump fades out toward the crown
OCC_DOWN = (-55.0, -20.0, 0.35)   # below: fades to this fraction at the nape
COVER_MARGIN = 0.002       # hair must sit this far outside the skin
COVER_MIN_AZ = 70.0        # only behind the temples (the forehead and face are meant to show)
N_DIRS, GRID, DILATE = 600, 0.0006, 2
CHECK_DIRS, CHECK_GRID, HOLE_DEPTH = 200, 0.0004, 0.002
TARGETS = (6000, 10000, 15000)
TUFT_TRIS = 400
CREASE_DEG = 60.0

c = np.load(S3 / "stage3_cache.npz")
chin, c_new, S1 = (float(c[k]) for k in ("chin", "c_new", "S1"))
C = np.array(json.loads((S4A / "stats.json").read_text(encoding="utf-8"))["head_centre"])
OUT.mkdir(parents=True, exist_ok=True)


def to_game(p: np.ndarray) -> np.ndarray:
    q = np.asarray(p, dtype=np.float64).copy()
    q[:, 2] = q[:, 2] - chin + c_new
    q *= S1
    return np.stack([q[:, 0], q[:, 2], -q[:, 1]], 1)


def to_norm(g: np.ndarray) -> np.ndarray:
    g = np.asarray(g, dtype=np.float64)
    return np.stack([g[:, 0] / S1, -g[:, 2] / S1, g[:, 1] / S1 + chin - c_new], 1)


def unit(v: np.ndarray) -> np.ndarray:
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


def smoothstep(e0: float, e1: float, x):
    t = np.clip((np.asarray(x, dtype=np.float64) - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def topo(v: np.ndarray, f: np.ndarray) -> dict:
    m = trimesh.Trimesh(v, f, process=False)
    ed = np.sort(m.edges, 1)
    _, cnt = np.unique(ed, axis=0, return_counts=True)
    return {"triangles": int(len(f)), "vertices": int(len(np.unique(f))), "boundary_edges": int((cnt == 1).sum()),
            "non_manifold_edges": int((cnt > 2).sum()), "pieces": int(len(m.split(only_watertight=False)))}


def head_meshes() -> dict:
    g = read(SRC)
    return {k: trimesh.Trimesh(to_norm(g[k][0]["POSITION"]), g[k][0]["indices"].reshape(-1, 3), process=False)
            for k in ("Student_HeadSkin", "Student_Ear_R", "Student_Ear_L")}


def hair_image_bytes() -> bytes:
    js, bin_ = _split(SRC)
    node = next(n for n in js["nodes"] if n.get("name") == "Student_Hair")
    mat = js["materials"][js["meshes"][node["mesh"]]["primitives"][0]["material"]]
    im = js["images"][js["textures"][mat["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]]
    bv = js["bufferViews"][im["bufferView"]]
    return bin_[bv.get("byteOffset", 0): bv.get("byteOffset", 0) + bv["byteLength"]]


# ---- GLB writer (hair nodes only; the head is merged in byte for byte by glb_tools.merge) -----
def write_glb(path: Path, prims: list[tuple[str, np.ndarray, np.ndarray, np.ndarray, np.ndarray]], png: bytes) -> None:
    """prims: (node name, positions game (n,3), normals game (n,3), uv glTF (n,2), triangles (m,3))."""
    js: dict = {"asset": {"version": "2.0", "generator": "stage4d_hair"}, "scene": 0, "scenes": [{"nodes": []}],
                "nodes": [], "meshes": [], "accessors": [], "bufferViews": [],
                "materials": [{"name": "Char_Hair", "pbrMetallicRoughness": {"baseColorTexture": {"index": 0},
                               "roughnessFactor": 0.9, "metallicFactor": 0.0}, "doubleSided": True}],
                "textures": [{"source": 0}], "images": [], "buffers": []}
    blob = bytearray()

    def add(data: bytes, target: int | None = None) -> int:
        blob.extend(b"\0" * ((-len(blob)) % 4))
        bv = {"buffer": 0, "byteOffset": len(blob), "byteLength": len(data)}
        if target:
            bv["target"] = target
        blob.extend(data)
        js["bufferViews"].append(bv)
        return len(js["bufferViews"]) - 1

    def acc(arr: np.ndarray, typ: str, ctype: int, target: int, minmax: bool = False) -> int:
        a = {"bufferView": add(arr.tobytes(), target), "componentType": ctype, "count": int(len(arr)), "type": typ}
        if minmax:
            a["min"], a["max"] = arr.min(0).tolist(), arr.max(0).tolist()
        js["accessors"].append(a)
        return len(js["accessors"]) - 1

    js["images"].append({"bufferView": add(png), "mimeType": "image/png"})
    for name, pos, nrm, uv, tri in prims:
        attrs = {"POSITION": acc(pos.astype(np.float32), "VEC3", 5126, 34962, True),
                 "NORMAL": acc(nrm.astype(np.float32), "VEC3", 5126, 34962),
                 "TEXCOORD_0": acc(uv.astype(np.float32), "VEC2", 5126, 34962)}
        ind = acc(tri.astype(np.uint32).ravel(), "SCALAR", 5125, 34963)
        js["meshes"].append({"name": name, "primitives": [{"attributes": attrs, "indices": ind, "material": 0}]})
        js["nodes"].append({"name": name, "mesh": len(js["meshes"]) - 1})
        js["scenes"][0]["nodes"].append(len(js["nodes"]) - 1)
    blob.extend(b"\0" * ((-len(blob)) % 4))
    js["buffers"] = [{"byteLength": len(blob)}]
    jb = json.dumps(js, separators=(",", ":")).encode()
    jb += b" " * ((-len(jb)) % 4)
    with open(path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(jb) + 8 + len(blob)))
        f.write(struct.pack("<I4s", len(jb), b"JSON"))
        f.write(jb)
        f.write(struct.pack("<I4s", len(blob), b"BIN\0"))
        f.write(bytes(blob))


def corner_normals(V: np.ndarray, F: np.ndarray, crease_deg: float) -> np.ndarray:
    """(m,3,3) per-corner normals: area-weighted average of the faces around the vertex whose normal
    is within crease_deg of this face's normal (smooth locks, crisp lock edges)."""
    fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    fa = np.linalg.norm(fn, axis=1)
    fu = fn / np.maximum(fa, 1e-20)[:, None]
    cosc = math.cos(math.radians(crease_deg))
    order = np.argsort(F.ravel(), kind="stable")
    verts = F.ravel()[order]
    starts = np.searchsorted(verts, np.arange(len(V)))
    ends = np.searchsorted(verts, np.arange(len(V)), side="right")
    out = np.zeros((len(F), 3, 3))
    for v in np.unique(F):
        cs = order[starts[v]:ends[v]]            # corner ids around v
        fs = cs // 3
        dots = fu[fs] @ fu[fs].T                 # face-face similarity
        w = (dots > cosc) * fa[fs][None, :]
        n = unit(w @ fu[fs])
        out[fs, cs % 3] = n
    return out


def split_vertices(V: np.ndarray, F: np.ndarray, UVw: np.ndarray, Nw: np.ndarray):
    """Welded mesh + per-corner uv/normal -> glTF arrays (vertices split only where uv or normal differ)."""
    key = np.concatenate([F.reshape(-1, 1).astype(np.float64), np.round(UVw.reshape(-1, 2), 6),
                          np.round(Nw.reshape(-1, 3), 4)], 1)
    uk, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    pos = V[F.ravel()[first]]
    return pos, Nw.reshape(-1, 3)[first], UVw.reshape(-1, 2)[first], inv.ravel().reshape(-1, 3)


# ---- load and split -------------------------------------------------------------------------------
def load_4a_hair():
    p = read(SRC)["Student_Hair"][0]
    g = p["POSITION"].astype(np.float64)
    f = p["indices"].reshape(-1, 3)
    _, idx, inv = np.unique(np.round(g, 6), axis=0, return_index=True, return_inverse=True)
    V = to_norm(g[idx])
    F = inv.ravel()[f]
    UVw = p["TEXCOORD_0"].astype(np.float64)[f]       # (m,3,2) glTF convention, per corner
    return V, F, UVw


def sph(d: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    az = np.degrees(np.arctan2(d[:, 0], -d[:, 1]))        # 0 front, +90 his left, 180 back
    el = np.degrees(np.arcsin(np.clip(d[:, 2], -1, 1)))
    return az, el


def occ_field(az: np.ndarray, el: np.ndarray) -> np.ndarray:
    lo, hi, frac = OCC_DOWN
    return (OCC_AMP * smoothstep(*OCC_AZ, np.abs(az)) * (1 - smoothstep(*OCC_UP, el))
            * (frac + (1 - frac) * smoothstep(lo, hi, el)))


def outer_radius(mesh: trimesh.Trimesh, d: np.ndarray) -> np.ndarray:
    """Largest distance from C at which the ray C + t d meets the mesh (nan if never)."""
    loc, ri, _ = RayMeshIntersector(mesh).intersects_location(np.repeat(C[None], len(d), 0), d, multiple_hits=True)
    dist = np.linalg.norm(loc - C, axis=1)
    r = np.full(len(d), -np.inf)
    ok = dist < 0.35
    np.maximum.at(r, ri[ok], dist[ok])
    return np.where(np.isfinite(r), r, np.nan)


def displace(V: np.ndarray, F: np.ndarray, skin: trimesh.Trimesh) -> tuple[np.ndarray, dict]:
    dv = unit(V - C)
    rv = np.linalg.norm(V - C, axis=1)
    az_v, el_v = sph(dv)
    d1 = occ_field(az_v, el_v)
    # coverage field on a 1-degree grid
    AZ = np.arange(-180.0, 180.0, 1.0)
    EL = np.arange(-80.0, 81.0, 1.0)
    A, E = np.meshgrid(AZ, EL)
    a, e = np.radians(A.ravel()), np.radians(E.ravel())
    dg = np.stack([np.cos(e) * np.sin(a), -np.cos(e) * np.cos(a), np.sin(e)], 1)
    skin_r = outer_radius(skin, dg)
    info = {}
    field = np.zeros(A.shape)
    Vd = V.copy()
    for it in range(2):                          # second pass catches what the first smoothing missed
        Vd = C + dv * (rv + d1 + ndimage_interp(field, AZ, EL, az_v, el_v))[:, None]
        hair_r = outer_radius(trimesh.Trimesh(Vd, F, process=False), dg)
        deficit = np.where(np.isfinite(hair_r) & np.isfinite(skin_r) & (np.abs(A.ravel()) > COVER_MIN_AZ),
                           np.maximum(0.0, skin_r + COVER_MARGIN - hair_r), 0.0).reshape(A.shape)
        info[f"cover_pass{it + 1}_max_deficit"] = round(float(deficit.max()), 4)
        info[f"cover_pass{it + 1}_directions_short"] = int((deficit > 1e-4).sum())
        grown = ndimage.maximum_filter(deficit, size=(9, 11), mode=("nearest", "wrap"))
        field = field + ndimage.gaussian_filter(grown, sigma=(3, 3.5), mode=("nearest", "wrap")) * 1.15
    Vd = C + dv * (rv + d1 + ndimage_interp(field, AZ, EL, az_v, el_v))[:, None]
    hair_r = outer_radius(trimesh.Trimesh(Vd, F, process=False), dg)
    deficit = np.where(np.isfinite(hair_r) & np.isfinite(skin_r) & (np.abs(A.ravel()) > COVER_MIN_AZ),
                       np.maximum(0.0, skin_r + COVER_MARGIN - hair_r), 0.0)
    info["cover_after_max_deficit"] = round(float(deficit.max()), 4)
    info["cover_after_directions_short_over_1mm"] = int((deficit > 0.001).sum())
    tot = d1 + ndimage_interp(field, AZ, EL, az_v, el_v)
    info["occiput_max"] = round(float(d1.max()), 4)
    info["cover_field_max"] = round(float(field.max()), 4)
    info["displacement_max"] = round(float(tot.max()), 4)
    info["vertices_moved_over_1mm"] = int((tot > 0.001).sum())
    info["back_y_max_before"] = round(float(V[:, 1].max()), 4)
    info["back_y_max_after"] = round(float(Vd[:, 1].max()), 4)
    return Vd, info


def ndimage_interp(field: np.ndarray, AZ: np.ndarray, EL: np.ndarray, az: np.ndarray, el: np.ndarray) -> np.ndarray:
    fw = np.concatenate([field, field[:, :1]], 1)          # close the azimuth wrap
    it = RegularGridInterpolator((EL, np.append(AZ, 180.0)), fw, bounds_error=False, fill_value=None)
    return it(np.stack([np.clip(el, EL[0], EL[-1]), np.clip(az, -180, 180)], 1))


# ---- visibility -----------------------------------------------------------------------------------
def fib_dirs(n: int, offset: float) -> np.ndarray:
    i = np.arange(n) + 0.5
    z = 1 - 2 * i / n
    th = math.pi * (1 + 5 ** 0.5) * i + offset
    r = np.sqrt(1 - z * z)
    return np.stack([r * np.cos(th), r * np.sin(th), z], 1)


def cast(scene: trimesh.Trimesh, dirs: np.ndarray, grid: float, centre: np.ndarray, radius: float, seed: int):
    """Yields (direction, first-hit triangle per ray, hit distance per ray) for orthographic grids."""
    rng = np.random.default_rng(seed)
    rmi = RayMeshIntersector(scene)
    s = np.arange(-radius, radius, grid)
    U, W = np.meshgrid(s, s)
    U, W = U.ravel(), W.ravel()
    for d in dirs:
        a = np.array([1.0, 0, 0]) if abs(d[0]) < 0.9 else np.array([0, 1.0, 0])
        u = unit(np.cross(d, a))
        w = np.cross(d, u)
        j = rng.uniform(-0.5, 0.5, 2) * grid
        o = centre + (U + j[0])[:, None] * u + (W + j[1])[:, None] * w - d * 1.0
        dd = np.repeat(d[None], len(o), 0)
        loc, ri, ti = rmi.intersects_location(o, dd, multiple_hits=False)
        tri = np.full(len(o), -1)
        dist = np.full(len(o), np.inf)
        tri[ri] = ti
        dist[ri] = np.linalg.norm(loc - o[ri], axis=1)
        yield d, tri, dist


def build_scene(parts: list[trimesh.Trimesh]) -> tuple[trimesh.Trimesh, np.ndarray, np.ndarray]:
    sc = trimesh.util.concatenate(parts)
    owner = np.concatenate([np.full(len(p.faces), i) for i, p in enumerate(parts)])
    local = np.concatenate([np.arange(len(p.faces)) for p in parts])
    return sc, owner, local


def grow(F: np.ndarray, keep: np.ndarray, rings: int) -> np.ndarray:
    keep = keep.copy()
    for _ in range(rings):
        vm = np.zeros(F.max() + 1, bool)
        vm[F[keep].ravel()] = True
        keep = vm[F].any(1)
    return keep


# ---- stages -----------------------------------------------------------------------------------------
def prepare() -> None:
    V, F, UVw = load_4a_hair()
    head = head_meshes()
    stats: dict = {"stage4a_hair": topo(V, F)}
    cen = V[F].mean(1)
    (x0, x1), (y0, y1), zt = TUFT_BOX
    tuft = (cen[:, 0] > x0) & (cen[:, 0] < x1) & (cen[:, 1] > y0) & (cen[:, 1] < y1) & (cen[:, 2] > zt)
    Vd, dinfo = displace(V, F, head["Student_HeadSkin"])
    stats["displacement"] = dinfo
    tuft_moved = float(np.linalg.norm(Vd[np.unique(F[tuft])] - V[np.unique(F[tuft])], axis=1).max())
    stats["displacement"]["cowlick_max_move"] = round(tuft_moved, 5)

    parts = {"hair": (F[~tuft], UVw[~tuft]), "tuft": (F[tuft], UVw[tuft])}
    meshes = [trimesh.Trimesh(Vd, parts["hair"][0], process=False), trimesh.Trimesh(Vd, parts["tuft"][0], process=False),
              head["Student_HeadSkin"], head["Student_Ear_R"], head["Student_Ear_L"]]
    sc, owner, local = build_scene(meshes)
    centre = Vd.mean(0)
    radius = float(np.linalg.norm(Vd - centre, axis=1).max()) + 0.01
    seen = [np.zeros(len(meshes[i].faces), int) for i in (0, 1)]
    front = [np.zeros(len(meshes[i].faces), int) for i in (0, 1)]
    fnorm = sc.face_normals
    for d, tri, _ in cast(sc, fib_dirs(N_DIRS, 0.0), GRID, centre, radius, seed=1):
        hit = tri[tri >= 0]
        for k in (0, 1):
            h = hit[owner[hit] == k]
            np.add.at(seen[k], local[h], 1)
            np.add.at(front[k], local[h], (fnorm[h] @ d < 0).astype(int))
    out = {}
    for k, name in ((0, "hair"), (1, "tuft")):
        Fk, UVk = parts[name]
        vis = seen[k] > 0
        keep = grow(Fk, vis, DILATE)
        flip = keep & (seen[k] > 0) & (front[k] * 2 < seen[k])
        Fk2 = Fk.copy()
        Fk2[flip] = Fk2[flip][:, ::-1]
        UVk2 = UVk.copy()
        UVk2[flip] = UVk2[flip][:, ::-1]
        out[name] = (Fk2[keep], UVk2[keep])
        stats[f"cull_{name}"] = {"faces_before": int(len(Fk)), "seen": int(vis.sum()), "kept_after_dilation": int(keep.sum()),
                                 "removed_hidden": int((~keep).sum()), "flipped_to_face_out": int(flip.sum()),
                                 "seen_from_both_sides": int((keep & (front[k] > 0) & (front[k] < seen[k])).sum())}
    np.savez_compressed(OUT / "culled.npz", V=V, Vd=Vd, F_hair=out["hair"][0], UV_hair=out["hair"][1],
                        F_tuft=out["tuft"][0], UV_tuft=out["tuft"][1], F_full_hair=parts["hair"][0], F_full_tuft=parts["tuft"][0],
                        UV_full_hair=parts["hair"][1], UV_full_tuft=parts["tuft"][1])
    stats["culled_hair"] = topo(Vd, out["hair"][0])
    stats["culled_tuft"] = topo(Vd, out["tuft"][0])
    stats["hole_check_cull"] = hole_check([trimesh.Trimesh(Vd, F[~tuft], process=False), trimesh.Trimesh(Vd, F[tuft], process=False)],
                                          [trimesh.Trimesh(Vd, out["hair"][0], process=False), trimesh.Trimesh(Vd, out["tuft"][0], process=False)],
                                          head)
    # full-res (displaced, uncut) GLBs for review renders
    export_candidate("displaced_full", Vd, (parts["hair"][0], parts["hair"][1]), (parts["tuft"][0], parts["tuft"][1]), stats, smooth=False)
    export_candidate("culled_full", Vd, out["hair"], out["tuft"], stats, smooth=False)
    (OUT / "stats_prepare.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print(json.dumps(stats, indent=1))


def hole_check(ref_parts: list[trimesh.Trimesh], test_parts: list[trimesh.Trimesh], head: dict) -> dict:
    """Same rays through reference hair and test hair (plus the head). A hole is a ray whose first hit
    was hair in the reference and is now head, nothing, or hair more than HOLE_DEPTH deeper."""
    hm = [head["Student_HeadSkin"], head["Student_Ear_R"], head["Student_Ear_L"]]
    sa, oa, _ = build_scene(ref_parts + hm)
    sb, ob, _ = build_scene(test_parts + hm)
    allv = np.concatenate([p.vertices for p in ref_parts])
    centre = allv.mean(0)
    radius = float(np.linalg.norm(allv - centre, axis=1).max()) + 0.01
    nh = len(ref_parts)
    tot_hair, holes, worst = 0, 0, 0
    pts = []
    ga = cast(sa, fib_dirs(CHECK_DIRS, 0.77), CHECK_GRID, centre, radius, seed=7)
    gb = cast(sb, fib_dirs(CHECK_DIRS, 0.77), CHECK_GRID, centre, radius, seed=7)
    for (d, ta, da), (_, tb, db) in zip(ga, gb):
        ha = (ta >= 0) & (oa[np.maximum(ta, 0)] < nh)
        hb = (tb >= 0) & (ob[np.maximum(tb, 0)] < nh)
        bad = ha & (~hb | (db > da + HOLE_DEPTH))
        tot_hair += int(ha.sum())
        holes += int(bad.sum())
        worst = max(worst, int(bad.sum()))
        if bad.any():
            pts.append(np.repeat(d[None], int(bad.sum()), 0))
    return {"rays_on_hair": tot_hair, "hole_rays": holes, "hole_fraction": round(holes / max(tot_hair, 1), 6),
            "worst_direction_hole_rays": worst, "ray_spacing_game_mm": round(CHECK_GRID * S1 * 1000, 2), "directions": CHECK_DIRS}


def decimate_tex(V: np.ndarray, F: np.ndarray, UVw: np.ndarray, target: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    # pymeshlab's texture-aware filter needs a texture bound to every face, which only its OBJ/MTL
    # importer sets up; so go through a temporary OBJ (wedge UVs written per corner, V flipped to OBJ's convention)
    used, inv = np.unique(F, return_inverse=True)
    Fi = inv.reshape(-1, 3)
    tex = OUT / "_hair_texture_4a.png"
    if not tex.exists():
        tex.write_bytes(hair_image_bytes())
    obj, mtl = OUT / "_dec_in.obj", OUT / "_dec_in.mtl"
    mtl.write_text(f"newmtl hair\nmap_Kd {tex.name}\n", encoding="utf-8")
    uv = UVw.reshape(-1, 2)
    with open(obj, "w", encoding="utf-8") as fh:
        fh.write(f"mtllib {mtl.name}\nusemtl hair\n")
        fh.write("".join(f"v {a:.7f} {b:.7f} {c:.7f}\n" for a, b, c in V[used]))
        fh.write("".join(f"vt {a:.7f} {1.0 - b:.7f}\n" for a, b in uv))
        fh.write("".join(f"f {a + 1}/{3 * i + 1} {b + 1}/{3 * i + 2} {c + 1}/{3 * i + 3}\n" for i, (a, b, c) in enumerate(Fi)))
    ms = pymeshlab.MeshSet()
    ms.load_new_mesh(str(obj))
    obj.unlink()
    mtl.unlink()
    ms.meshing_decimation_quadric_edge_collapse_with_texture(targetfacenum=int(target), qualitythr=0.5, extratcoordw=1.0,
                                                             preserveboundary=True, boundaryweight=1.0, optimalplacement=True,
                                                             preservenormal=True, planarquadric=False)
    m = ms.current_mesh()
    Vo, Fo, Wo = m.vertex_matrix(), m.face_matrix(), m.wedge_tex_coord_matrix().reshape(-1, 3, 2).copy()
    Wo[..., 1] = 1.0 - Wo[..., 1]                  # back to glTF's V convention
    keep = np.unique(Fo)
    remap = np.full(len(Vo), -1)
    remap[keep] = np.arange(len(keep))
    return Vo[keep], remap[Fo], Wo


def export_candidate(tag: str, V: np.ndarray, hair: tuple, tuft: tuple, stats: dict, smooth: bool = True) -> Path:
    prims = []
    for name, (Fk, UVk) in (("Student_Hair", hair), ("Student_HairTuft", tuft)):
        used, inv = np.unique(Fk, return_inverse=True)
        Vk, Fk = V[used], inv.reshape(-1, 3)
        Nw = corner_normals(Vk, Fk, CREASE_DEG if smooth else 0.5)
        pos, nrm, uv, tri = split_vertices(Vk, Fk, UVk, Nw)
        prims.append((name, to_game(pos), np.stack([nrm[:, 0], nrm[:, 2], -nrm[:, 1]], 1), uv, tri))
    hair_glb = OUT / f"_{tag}_hair.glb"
    write_glb(hair_glb, prims, hair_image_bytes())
    out = OUT / f"student_hair_{tag}.glb"
    merge([(SRC, HEAD_NODES), (hair_glb, ["Student_Hair", "Student_HairTuft"])], out)
    hair_glb.unlink()
    same = identical(SRC, out, HEAD_NODES)
    assert all(same.values()), same
    stats.setdefault("head_byte_identical_to_4a", {})[tag] = same
    return out


BLENDER = Path(r"C:/Program Files/Blender Foundation/Blender 5.3/blender.exe")


def decimate_blender(target: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Hair decimation, attempt 2: Blender's collapse (quadric) decimator, which carries UVs and weights
    open edges instead of freezing them (pymeshlab's texture-aware filter, attempt 1, had to keep all
    6,489 open edges, so the interior collapsed into long slivers)."""
    import subprocess
    tmp = OUT / f"_dec_{target}.glb"
    r = subprocess.run([str(BLENDER), "--background", "--factory-startup", "--python",
                        str(Path(__file__).resolve().parent / "stage4d_decimate_blender.py"), "--",
                        str(OUT / "student_hair_culled_full.glb"), "Student_Hair", str(tmp), str(target)],
                       capture_output=True, text=True)
    for line in r.stdout.splitlines():
        if line.startswith("DECIMATED"):
            print(line)
    p = read(tmp)["Student_Hair"][0]
    tmp.unlink()
    g = p["POSITION"].astype(np.float64)
    f = p["indices"].reshape(-1, 3)
    _, idx, inv = np.unique(np.round(g, 7), axis=0, return_index=True, return_inverse=True)
    return to_norm(g[idx]), inv.ravel()[f], p["TEXCOORD_0"].astype(np.float64)[f]


def decimate_all() -> None:
    z = np.load(OUT / "culled.npz")
    Vd = z["Vd"]
    head = head_meshes()
    stats: dict = {}
    tv, tf, tw = decimate_tex(Vd, z["F_tuft"], z["UV_tuft"], TUFT_TRIS)
    hi_parts = [trimesh.Trimesh(Vd, z["F_hair"], process=False), trimesh.Trimesh(Vd, z["F_tuft"], process=False)]
    root = tv[np.argmin(tv[:, 2])]
    tip = tv[np.argmax(np.linalg.norm(tv - root, axis=1))]
    mid_i = np.argmin(np.abs(np.linalg.norm(tv - root, axis=1) - 0.5 * np.linalg.norm(tip - root)))
    stats["cowlick_chain_game_m"] = {"hair_tuft.01_head": np.round(to_game(root[None])[0], 4).tolist(),
                                     "hair_tuft.01_tail = hair_tuft.02_head": np.round(to_game(tv[mid_i][None])[0], 4).tolist(),
                                     "hair_tuft.02_tail": np.round(to_game(tip[None])[0], 4).tolist()}
    stats["cowlick"] = topo(tv, tf)
    for target in TARGETS:
        hv, hf, hw = decimate_blender(target)
        # put hair and cowlick in one vertex array for export
        V = np.concatenate([hv, tv])
        tag = f"{target // 1000}k"
        export_candidate(tag, V, (hf, hw), (tf + len(hv), tw), stats)
        stats[tag] = {"hair": topo(hv, hf), "hair_plus_cowlick_triangles": int(len(hf) + len(tf)),
                      "hole_check_vs_culled_hi": hole_check(hi_parts, [trimesh.Trimesh(hv, hf, process=False),
                                                                        trimesh.Trimesh(tv, tf, process=False)], head)}
        print(tag, json.dumps(stats[tag]))
    (OUT / "stats_decimate.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    (OUT / "_hair_texture_4a.png").unlink(missing_ok=True)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    if mode in ("prepare", "all"):
        prepare()
    if mode in ("decimate", "all"):
        decimate_all()
