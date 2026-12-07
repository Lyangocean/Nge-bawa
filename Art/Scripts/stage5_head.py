"""Stage 5: final head refinement and production preparation. Isolated from production; reads the
approved stage 4A head and the approved stage 4D 15k hair, writes Art/Blockout/stage5/.

    uv run --no-project --python 3.12 --with numpy --with scipy --with trimesh --with embreex \
        --with pymeshlab --with networkx --with pillow python Art/Scripts/stage5_head.py [build|warmth]

build:
  1. Head skin (Student_HeadSkin). The face front, cranium and everything above the jaw are kept
     triangle for triangle (same positions, same UVs). Only the jaw/chin/neck band is refined:
     - isotropic remesh of the band to REMESH_LEN (pymeshlab, selection only, reprojected onto the
       approved surface; the rest of the mesh is untouched and the head stays watertight);
       the neck was 46 slivers with ~5 cm edges, the jaw corners showed in silhouette;
     - Taubin smoothing of the band (no shrinkage) rounds the polygonal jaw silhouette;
     - chin softened: weighted Laplacian smoothing around the chin point;
     - neck fuller: radial gain NECK_GAIN about the measured neck axis, fading out under the jaw;
     - UVs of new vertices from 4A's own cylindrical mapping (evaluated on the approved surface), so
       the approved skin texture maps exactly as before; smooth normals over the whole skin.
  2. Face overlay: topology, triangles and UVs unchanged (expression atlas compatible); each vertex
     is re-seated OFFSET above the refined skin along its smooth normal; normals added.
  3. Ears: light Taubin smoothing (base ring fixed), smooth normals with a crease angle.
  4. Body: geometry and UVs unchanged; smooth normals with a crease angle added (it had none).
  5. Hair and cowlick: copied byte for byte from stage 4D 15k.
  6. Checks: overlay clearance, ear-to-head gaps, intersections between skin, ears, hair, overlay
     and the shirt (collar), before and after.
warmth: preview GLBs with the skin moved toward the reference colour (nothing is committed).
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
import scipy.sparse as sp
import trimesh
from PIL import Image
from trimesh.ray.ray_pyembree import RayMeshIntersector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from glb_tools import _split, identical, merge, read  # noqa: E402
from stage4d_hair import C, chin, corner_normals, smoothstep, split_vertices, to_game, to_norm, topo, unit  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SRC_HEAD = ROOT / "Art" / "Blockout" / "stage4a" / "student_head_poc.glb"
SRC_HAIR = ROOT / "Art" / "Blockout" / "stage4d" / "student_hair_15k.glb"
OUT = ROOT / "Art" / "Blockout" / "stage5"
REF_FRONT = ROOT / "Art" / "Reference" / "schoolboy_gen" / "front.png"
HEAD_NEW = ["Student_Body", "Student_HeadSkin", "Student_Ear_R", "Student_Ear_L", "Student_FaceOverlay"]
HAIR_NODES = ["Student_Hair", "Student_HairTuft"]

# ---- parameters (normalised units; x1.418 = game metres) -------------------------------------
BAND_Z = 0.028             # band = faces below chin + BAND_Z (the painted smile starts at chin + 0.043) ...
BAND_SIDE_Z = 0.065        # ... plus side/under-facing jaw faces below chin + BAND_SIDE_Z
BAND_SIDE_NY = -0.5        # (face normal y above this = not facing the front)
REMESH_LEN = 0.006         # target edge length in the band (face front template edges are ~0.009)
TAUBIN = (0.5, -0.53, 8)   # lambda, mu, iterations
CHIN_R, CHIN_W, CHIN_ITERS = 0.02, 0.35, 5
NECK_GAIN = 0.15           # neck radius +15 %
NECK_FADE_Z = (0.004, -0.022)   # relative to chin: gain 0 at the top value, full at the bottom value
NECK_R_FADE = (1.15, 1.45)      # times the neck radius: only the neck itself grows, not the jaw underside
EAR_TAUBIN = (0.5, -0.53, 4)
EAR_MAX_MOVE = 0.0007     # ~1 mm in game: smoothing only removes decimation noise
EAR_CREASE, BODY_CREASE = 55.0, 60.0
OFFSET = 0.0007            # overlay height above the skin (as stage 4A)
OVERLAY_MIN = 0.00035     # no overlay sample may sit closer than this to the skin (~0.5 mm in game)
WARMTH = {"current": None, "warm_a": (244, 172, 122), "warm_b": (248, 184, 136)}   # skin base colour previews
SKIN_4A = (236, 162, 112)

OUT.mkdir(parents=True, exist_ok=True)


# ---- helpers ---------------------------------------------------------------------------------------
def weld(g: np.ndarray, f: np.ndarray, dec: int = 6) -> tuple[np.ndarray, np.ndarray]:
    _, idx, inv = np.unique(np.round(g, dec), axis=0, return_index=True, return_inverse=True)
    return to_norm(g[idx]), inv.ravel()[f]


def adjacency(F: np.ndarray, n: int) -> sp.csr_matrix:
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    A = sp.coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr()
    A.data[:] = 1.0
    return A


def taubin(V: np.ndarray, F: np.ndarray, movable: np.ndarray, lam: float, mu: float, iters: int) -> np.ndarray:
    A = adjacency(F, len(V))
    deg = np.maximum(np.asarray(A.sum(1)).ravel(), 1)
    V = V.copy()
    for _ in range(iters):
        for k in (lam, mu):
            d = (A @ V) / deg[:, None] - V
            V[movable] += k * d[movable]
    return V


def face_keys(V: np.ndarray, F: np.ndarray) -> np.ndarray:
    k = np.round(V[F], 7)                                  # (m,3,3)
    order = np.lexsort((k[:, :, 2], k[:, :, 1], k[:, :, 0]), axis=1)
    return np.take_along_axis(k, order[:, :, None], 1).reshape(len(F), 9)


def cyl_uv_factory(zmin: float, zmax: float):
    def cyl(p: np.ndarray) -> np.ndarray:     # stage 4A's mapping, glTF V convention
        ang = np.arctan2(p[:, 0] - C[0], -(p[:, 1] - C[1]))
        return np.stack([0.5 + ang / (2 * math.pi), 1.0 - (p[:, 2] - zmin) / (zmax - zmin)], 1)
    return cyl


def seg_cross(A: trimesh.Trimesh, B: trimesh.Trimesh) -> np.ndarray:
    """Points where edges of A pass through the surface of B."""
    e = np.unique(np.sort(A.edges, 1), axis=0)
    o, d = A.vertices[e[:, 0]], A.vertices[e[:, 1]] - A.vertices[e[:, 0]]
    ln = np.linalg.norm(d, axis=1)
    ok = ln > 1e-9
    loc, ri, _ = RayMeshIntersector(B).intersects_location(o[ok], d[ok] / ln[ok, None], multiple_hits=False)
    hit = np.linalg.norm(loc - o[ok][ri], axis=1) < ln[ok][ri] - 1e-7
    return loc[hit]


def describe(pts: np.ndarray) -> dict:
    if len(pts) == 0:
        return {"crossings": 0}
    return {"crossings": int(len(pts)), "z_range_norm": [round(float(pts[:, 2].min()), 3), round(float(pts[:, 2].max()), 3)],
            "front_share": round(float((pts[:, 1] < C[1] - 0.03).mean()), 2)}


# ---- GLB writer with materials copied from the 4A file ------------------------------------------------
def material_copy(js: dict, bin_: bytes, mi: int) -> tuple[dict, bytes | None]:
    m = json.loads(json.dumps(js["materials"][mi]))
    t = m.get("pbrMetallicRoughness", {}).get("baseColorTexture")
    if t is None:
        return m, None
    im = js["images"][js["textures"][t["index"]]["source"]]
    bv = js["bufferViews"][im["bufferView"]]
    return m, bin_[bv.get("byteOffset", 0): bv.get("byteOffset", 0) + bv["byteLength"]]


def write_glb(path: Path, prims: list[dict]) -> None:
    """prims: {name, POSITION, NORMAL, [TEXCOORD_0], indices, material (dict), image (bytes|None)} in game frame."""
    js: dict = {"asset": {"version": "2.0", "generator": "stage5_head"}, "scene": 0, "scenes": [{"nodes": []}],
                "nodes": [], "meshes": [], "accessors": [], "bufferViews": [], "materials": [], "textures": [],
                "images": [], "buffers": []}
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

    for p in prims:
        m = json.loads(json.dumps(p["material"]))
        if p["image"] is not None:
            js["images"].append({"bufferView": add(p["image"]), "mimeType": "image/png"})
            js["textures"].append({"source": len(js["images"]) - 1})
            m["pbrMetallicRoughness"]["baseColorTexture"] = {"index": len(js["textures"]) - 1}
        js["materials"].append(m)
        attrs = {"POSITION": acc(p["POSITION"].astype(np.float32), "VEC3", 5126, 34962, True),
                 "NORMAL": acc(p["NORMAL"].astype(np.float32), "VEC3", 5126, 34962)}
        if p.get("TEXCOORD_0") is not None:
            attrs["TEXCOORD_0"] = acc(p["TEXCOORD_0"].astype(np.float32), "VEC2", 5126, 34962)
        ind = acc(p["indices"].astype(np.uint32).ravel(), "SCALAR", 5125, 34963)
        js["meshes"].append({"name": p["name"], "primitives": [{"attributes": attrs, "indices": ind,
                                                                "material": len(js["materials"]) - 1}]})
        js["nodes"].append({"name": p["name"], "mesh": len(js["meshes"]) - 1})
        js["scenes"][0]["nodes"].append(len(js["nodes"]) - 1)
    for k in [k for k, v in js.items() if isinstance(v, list) and not v]:
        del js[k]
    blob.extend(b"\0" * ((-len(blob)) % 4))
    js["buffers"] = [{"byteLength": len(blob)}]
    jb = json.dumps(js, separators=(",", ":")).encode()
    jb += b" " * ((-len(jb)) % 4)
    with open(path, "wb") as fh:
        fh.write(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(jb) + 8 + len(blob)))
        fh.write(struct.pack("<I4s", len(jb), b"JSON"))
        fh.write(jb)
        fh.write(struct.pack("<I4s", len(blob), b"BIN\0"))
        fh.write(bytes(blob))


def n_game(n: np.ndarray) -> np.ndarray:
    return np.stack([n[:, 0], n[:, 2], -n[:, 1]], 1)


# ---- 1. head skin -----------------------------------------------------------------------------------
def refine_skin(stats: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, dict]:
    p = read(SRC_HEAD)["Student_HeadSkin"][0]
    f = p["indices"].reshape(-1, 3)
    V0, F0 = weld(p["POSITION"].astype(np.float64), f)
    UV0 = p["TEXCOORD_0"].astype(np.float64)[f]
    zmin, zmax = V0[:, 2].min(), V0[:, 2].max()
    cyl = cyl_uv_factory(zmin, zmax)
    fn0 = unit(np.cross(V0[F0[:, 1]] - V0[F0[:, 0]], V0[F0[:, 2]] - V0[F0[:, 0]]))
    cz = V0[F0].mean(1)[:, 2]
    band = (cz < chin + BAND_Z) | ((cz < chin + BAND_SIDE_Z) & (fn0[:, 1] > BAND_SIDE_NY))
    stats["skin_before"] = topo(V0, F0)
    stats["band_faces_before"] = int(band.sum())

    ms = pymeshlab.MeshSet()
    ms.add_mesh(pymeshlab.Mesh(vertex_matrix=V0, face_matrix=F0.astype(np.int32), f_scalar_array=band.astype(float)))
    ms.compute_selection_by_condition_per_face(condselect="fq > 0.5")
    ms.meshing_isotropic_explicit_remeshing(iterations=10, targetlen=pymeshlab.PureValue(REMESH_LEN), selectedonly=True,
                                            featuredeg=60, reprojectflag=True)
    m = ms.current_mesh()
    V1, F1 = m.vertex_matrix().copy(), m.face_matrix().astype(np.int64)
    used = np.unique(F1)
    rm = np.full(len(V1), -1)
    rm[used] = np.arange(len(used))
    V1, F1 = V1[used], rm[F1]

    # which faces are the approved ones (kept exactly) -> their UVs; new faces -> 4A's mapping
    k0 = {tuple(r): i for i, r in enumerate(face_keys(V0, F0[~band]))}
    kept_idx = np.where(~band)[0]
    k1 = face_keys(V1, F1)
    kept = np.array([tuple(r) in k0 for r in k1])
    assert kept.sum() == (~band).sum(), (kept.sum(), (~band).sum())
    fixed = np.zeros(len(V1), bool)
    fixed[F1[kept].ravel()] = True
    UV1 = np.zeros((len(F1), 3, 2))
    # kept faces: copy the approved corner UVs, matched corner by corner by position
    for i in np.where(kept)[0]:
        j = kept_idx[k0[tuple(k1[i])]]
        for c_ in range(3):
            d = np.linalg.norm(V0[F0[j]] - V1[F1[i, c_]], axis=1)
            UV1[i, c_] = UV0[j, int(np.argmin(d))]
    new = ~kept
    UV1[new] = cyl(V1[F1[new].ravel()]).reshape(-1, 3, 2)       # on the approved surface (before smoothing)
    seam = np.ptp(UV1[new][:, :, 0], axis=1) > 0.5
    un = UV1[new]
    un[seam, :, 0] = np.where(un[seam, :, 0] < 0.5, un[seam, :, 0] + 1.0, un[seam, :, 0])
    UV1[new] = un
    # continuity check where new faces meet kept ones (same vertex, kept UV vs mapping)
    bverts = np.intersect1d(F1[kept].ravel(), F1[new].ravel())
    cu = cyl(V1[bverts])
    kept_uv = {}
    for i in np.where(kept)[0]:
        for c_ in range(3):
            kept_uv.setdefault(int(F1[i, c_]), UV1[i, c_])
    du = np.array([np.abs(((kept_uv[v][0] - cu[k][0] + 0.5) % 1.0) - 0.5) for k, v in enumerate(bverts)])
    stats["uv_seam_mismatch_at_band_border_px_1024"] = round(float(du.max() * 1024), 2) if len(du) else 0.0

    movable = ~fixed
    Vs = taubin(V1, F1, movable, *TAUBIN)
    # chin
    front = (np.abs(V1[:, 0]) < 0.012) & (V1[:, 1] < C[1] - 0.04)
    chin_pt = V1[front][np.argmin(V1[front, 2])]
    wc = CHIN_W * np.exp(-(np.linalg.norm(Vs - chin_pt, axis=1) / CHIN_R) ** 2) * movable
    A = adjacency(F1, len(V1))
    deg = np.asarray(A.sum(1)).ravel()
    for _ in range(CHIN_ITERS):
        Vs = Vs + wc[:, None] * ((A @ Vs) / deg[:, None] - Vs)
    # neck
    ring = (V1[:, 2] < chin - 0.015) & (V1[:, 2] > chin - 0.035)
    axis = Vs[ring, :2].mean(0)
    r_n = float(np.median(np.linalg.norm(Vs[ring, :2] - axis, axis=1)))
    rad = np.linalg.norm(Vs[:, :2] - axis, axis=1)
    wz = 1 - smoothstep(chin + NECK_FADE_Z[1], chin + NECK_FADE_Z[0], Vs[:, 2])
    wr = 1 - smoothstep(NECK_R_FADE[0] * r_n, NECK_R_FADE[1] * r_n, rad)
    gain = NECK_GAIN * wz * wr * movable
    # never push the neck out through the shirt: limit each move to the free distance to the body
    g_ = read(SRC_HEAD)["Student_Body"][0]
    Vb, Fb = weld(g_["POSITION"].astype(np.float64), g_["indices"].reshape(-1, 3))
    tgt = Vs.copy()
    tgt[:, :2] = axis + (Vs[:, :2] - axis) * (1 + gain)[:, None]
    mv = tgt - Vs
    ln = np.linalg.norm(mv, axis=1)
    act = ln > 1e-7
    loc, ri, _ = RayMeshIntersector(trimesh.Trimesh(Vb, Fb, process=False)).intersects_location(
        Vs[act], mv[act] / ln[act, None], multiple_hits=False)
    free = np.full(act.sum(), np.inf)
    free[ri] = np.linalg.norm(loc - Vs[act][ri], axis=1)
    lim = np.minimum(ln[act], np.maximum(free - 0.0005, 0.0))
    clamped = int((lim < ln[act] - 1e-6).sum())
    Vs[act] = Vs[act] + mv[act] / ln[act, None] * lim[:, None]
    stats["neck_vertices_held_inside_shirt"] = clamped
    move = np.linalg.norm(Vs - V1, axis=1)
    stats["band"] = {"faces_after": int(new.sum()), "chin_point": np.round(chin_pt, 4).tolist(),
                     "neck_radius_before_game_mm": round(r_n * 1.41814 * 1000, 1),
                     "neck_radius_after_game_mm": round(r_n * (1 + NECK_GAIN) * 1.41814 * 1000, 1),
                     "max_move_game_mm": round(float(move.max()) * 1.41814 * 1000, 2),
                     "chin_tip_move_game_mm": round(float(np.linalg.norm(Vs - V1, axis=1)[np.argmin(np.linalg.norm(V1 - chin_pt, axis=1))]) * 1418.14, 2),
                     "approved_faces_unchanged": int(kept.sum())}
    stats["skin_after"] = topo(Vs, F1)
    Nw = corner_normals(Vs, F1, 179.0)
    return Vs, F1, UV1, Nw, {"V0": V0, "F0": F0}


# ---- 2. overlay ---------------------------------------------------------------------------------------
def reseat_overlay(Vs: np.ndarray, Fs: np.ndarray, Nw: np.ndarray, stats: dict) -> dict:
    p = read(SRC_HEAD)["Student_FaceOverlay"][0]
    Vo = to_norm(p["POSITION"].astype(np.float64))
    skin = trimesh.Trimesh(Vs, Fs, process=False)
    vn = np.zeros((len(Vs), 3))
    np.add.at(vn, Fs.ravel(), Nw.reshape(-1, 3))
    vn = unit(vn)
    foot, _, tri = trimesh.proximity.closest_point(skin, Vo)
    bary = trimesh.triangles.points_to_barycentric(skin.triangles[tri], foot)
    n = unit((vn[Fs[tri]] * bary[:, :, None]).sum(1))
    Vn = foot + n * OFFSET
    Fo = p["indices"].reshape(-1, 3)
    for _ in range(4):                       # lift triangles whose interior dips toward the skin
        tri = Vn[Fo]
        pts = np.concatenate([tri.mean(1), (tri + np.roll(tri, 1, 1)).reshape(-1, 3) / 2])
        owner = np.concatenate([np.arange(len(Fo)), np.repeat(np.arange(len(Fo)), 3)])
        f2, d2, t2 = trimesh.proximity.closest_point(skin, pts)
        h = d2 * np.sign(((pts - f2) * skin.face_normals[t2]).sum(1))
        need = np.maximum(OVERLAY_MIN - h, 0.0)
        if need.max() <= 0:
            break
        lift = np.zeros(len(Vn))
        np.maximum.at(lift, Fo[owner].ravel(), np.repeat(need, 3))
        Vn = Vn + n * lift[:, None]
    stats["overlay_vertex_move_game_mm_max"] = round(float(np.linalg.norm(Vn - Vo, axis=1).max()) * 1418.14, 3)
    return {"POSITION": Vn, "NORMAL": n, "TEXCOORD_0": p["TEXCOORD_0"], "indices": p["indices"]}


def overlay_clearance(Vo: np.ndarray, Fo: np.ndarray, skin: trimesh.Trimesh) -> dict:
    """Signed height of overlay sample points (corners, edge midpoints, centroids) above the skin."""
    tri = Vo[Fo]
    pts = np.concatenate([tri.reshape(-1, 3), (tri + np.roll(tri, 1, 1)).reshape(-1, 3) / 2, tri.mean(1)])
    foot, dist, ti = trimesh.proximity.closest_point(skin, pts)
    sign = np.sign(((pts - foot) * skin.face_normals[ti]).sum(1))
    h = dist * sign * 1418.14
    return {"min_mm": round(float(h.min()), 3), "p1_mm": round(float(np.percentile(h, 1)), 3),
            "median_mm": round(float(np.median(h)), 3), "max_mm": round(float(h.max()), 3),
            "points_below_0.3mm": int((h < 0.3).sum()), "samples": int(len(h))}


# ---- 3. ears ------------------------------------------------------------------------------------------
def ears(stats: dict) -> list[dict]:
    out = []
    G = read(SRC_HEAD)
    for name in ("Student_Ear_R", "Student_Ear_L"):
        p = G[name][0]
        V, F = weld(p["POSITION"].astype(np.float64), p["indices"].reshape(-1, 3))
        m = trimesh.Trimesh(V, F, process=False)
        ed = np.sort(m.edges, 1)
        u, cnt = np.unique(ed, axis=0, return_counts=True)
        border = np.zeros(len(V), bool)
        border[u[cnt == 1].ravel()] = True
        Vt = taubin(V, F, ~border, *EAR_TAUBIN)
        mv = Vt - V
        ln = np.linalg.norm(mv, axis=1, keepdims=True)
        Vt = V + mv * np.minimum(1.0, EAR_MAX_MOVE / np.maximum(ln, 1e-12))
        Nw = corner_normals(Vt, F, EAR_CREASE)
        pos, nrm, _, tri = split_vertices(Vt, F, np.zeros((len(F), 3, 2)), Nw)
        stats.setdefault("ears", {})[name] = {"before": topo(V, F), "max_smooth_move_game_mm": round(float(np.linalg.norm(Vt - V, axis=1).max()) * 1418.14, 2),
                                              "export_vertices": int(len(pos))}
        out.append({"name": name, "POSITION": to_game(pos), "NORMAL": n_game(nrm), "indices": tri, "V": Vt, "V_orig": V, "F": F, "border": border})
    return out


# ---- 4. body normals ---------------------------------------------------------------------------------
def body(stats: dict) -> dict:
    p = read(SRC_HEAD)["Student_Body"][0]
    f = p["indices"].reshape(-1, 3)
    V, F = weld(p["POSITION"].astype(np.float64), f)
    UVw = p["TEXCOORD_0"].astype(np.float64)[f]
    Nw = corner_normals(V, F, BODY_CREASE)
    pos, nrm, uv, tri = split_vertices(V, F, UVw, Nw)
    stats["body"] = {"triangles": int(len(F)), "vertices_before": int(len(p["POSITION"])), "vertices_after": int(len(pos)),
                     "geometry_changed": False}
    return {"POSITION": to_game(pos), "NORMAL": n_game(nrm), "TEXCOORD_0": uv, "indices": tri, "V": V, "F": F}


# ---- intersections -----------------------------------------------------------------------------------
def meshes_from(path: Path) -> dict:
    G = read(path)
    out = {}
    for k, v in G.items():
        q = v[0]
        Vk, Fk = weld(q["POSITION"].astype(np.float64), q["indices"].reshape(-1, 3))
        out[k] = trimesh.Trimesh(Vk, Fk, process=False)
    return out


def intersections(path: Path) -> dict:
    M = meshes_from(path)
    hair = trimesh.util.concatenate([M["Student_Hair"], M["Student_HairTuft"]])
    ears_m = trimesh.util.concatenate([M["Student_Ear_R"], M["Student_Ear_L"]])
    pairs = {"neck_skin_x_shirt": (M["Student_HeadSkin"], M["Student_Body"]),
             "hair_x_shirt": (hair, M["Student_Body"]),
             "ears_x_hair": (ears_m, hair),
             "overlay_x_hair": (M["Student_FaceOverlay"], hair),
             "ears_x_skin (ear roots, expected)": (ears_m, M["Student_HeadSkin"]),
             "hair_x_skin (hair roots in the scalp, expected)": (hair, M["Student_HeadSkin"])}
    return {k: describe(seg_cross(a, b)) for k, (a, b) in pairs.items()}


def ear_gaps(ear_list: list[dict], skin: trimesh.Trimesh) -> dict:
    out = {}
    for e in ear_list:
        bv = e["V"][e["border"]]
        foot, dist, ti = trimesh.proximity.closest_point(skin, bv)
        sign = np.sign(((bv - foot) * skin.face_normals[ti]).sum(1))
        h = dist * sign * 1418.14
        out[e["name"]] = {"base_ring_vertices": int(len(bv)), "outside_skin_max_mm": round(float(h.max()), 2),
                          "outside_over_0.5mm": int((h > 0.5).sum())}
    return out


# ---- build -------------------------------------------------------------------------------------------
def build() -> None:
    stats: dict = {}
    js, bin_ = _split(SRC_HEAD)
    mats = {n["name"]: material_copy(js, bin_, js["meshes"][n["mesh"]]["primitives"][0]["material"]) for n in js["nodes"]}
    Vs, Fs, UVs, Nw, orig = refine_skin(stats)
    pos, nrm, uv, tri = split_vertices(Vs, Fs, UVs, Nw)
    stats["skin_export_vertices"] = int(len(pos))
    skin_prim = {"name": "Student_HeadSkin", "POSITION": to_game(pos), "NORMAL": n_game(nrm), "TEXCOORD_0": uv, "indices": tri}
    ov = reseat_overlay(Vs, Fs, Nw, stats)
    skin_new = trimesh.Trimesh(Vs, Fs, process=False)
    skin_old = trimesh.Trimesh(orig["V0"], orig["F0"], process=False)
    po = read(SRC_HEAD)["Student_FaceOverlay"][0]
    Fo = po["indices"].reshape(-1, 3)
    stats["overlay_clearance_before"] = overlay_clearance(to_norm(po["POSITION"].astype(np.float64)), Fo, skin_old)
    stats["overlay_clearance_after"] = overlay_clearance(ov["POSITION"], Fo, skin_new)
    ov_prim = {"name": "Student_FaceOverlay", "POSITION": to_game(ov["POSITION"]), "NORMAL": n_game(ov["NORMAL"]),
               "TEXCOORD_0": ov["TEXCOORD_0"], "indices": ov["indices"]}
    ear_list = ears(stats)
    stats["ear_base_gap_before"] = ear_gaps([dict(e, V=e["V_orig"]) for e in ear_list], skin_old)
    stats["ear_base_gap_after"] = ear_gaps(ear_list, skin_new)
    bd = body(stats)
    prims = []
    for p in ({"name": "Student_Body", **{k: bd[k] for k in ("POSITION", "NORMAL", "TEXCOORD_0", "indices")}},
              skin_prim, *[{k: e[k] for k in ("name", "POSITION", "NORMAL", "indices")} for e in ear_list], ov_prim):
        m, img = mats[p["name"]]
        prims.append({**p, "material": m, "image": img})
    tmp = OUT / "_head_nodes.glb"
    write_glb(tmp, prims)
    out = OUT / "student_stage5.glb"
    merge([(tmp, HEAD_NEW), (SRC_HAIR, HAIR_NODES)], out)
    tmp.unlink()
    stats["hair_byte_identical_to_4d_15k"] = identical(SRC_HAIR, out, HAIR_NODES)
    o2 = read(out)["Student_FaceOverlay"][0]
    stats["overlay_uv_identical"] = bool(np.array_equal(o2["TEXCOORD_0"], po["TEXCOORD_0"]))
    stats["overlay_indices_identical"] = bool(np.array_equal(o2["indices"], po["indices"]))
    stats["textures_identical_to_4a"] = {n: (mats[n][1] is None) or (_img_of(out, n) == mats[n][1]) for n in HEAD_NEW}
    stats["intersections_before"] = intersections(SRC_HAIR)
    stats["intersections_after"] = intersections(out)
    tris = {k: len(v[0]["indices"]) // 3 for k, v in read(out).items()}
    verts = {k: len(v[0]["POSITION"]) for k, v in read(out).items()}
    tris_b = {k: len(v[0]["indices"]) // 3 for k, v in read(SRC_HAIR).items()}
    verts_b = {k: len(v[0]["POSITION"]) for k, v in read(SRC_HAIR).items()}
    stats["export"] = {"triangles_before": tris_b, "triangles_after": tris, "vertices_before": verts_b, "vertices_after": verts,
                       "total_triangles_before": int(sum(tris_b.values())), "total_triangles_after": int(sum(tris.values()))}
    (OUT / "stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print(json.dumps(stats, indent=1))


def _img_of(path: Path, node: str) -> bytes | None:
    js, bin_ = _split(path)
    n = next(x for x in js["nodes"] if x.get("name") == node)
    return material_copy(js, bin_, js["meshes"][n["mesh"]]["primitives"][0]["material"])[1]


# ---- warmth previews (not committed) ------------------------------------------------------------------
def warmth() -> None:
    src = OUT / "student_stage5.glb"
    d = OUT / "warmth"
    d.mkdir(exist_ok=True)
    js, bin_ = _split(src)
    base_img = Image.open(__import__("io").BytesIO(_img_of(src, "Student_HeadSkin"))).convert("RGB")
    px = np.asarray(base_img).astype(np.float64)
    ref = np.asarray(Image.open(REF_FRONT).convert("RGB")).astype(np.float64)
    forehead = ref[295:318, 480:560].reshape(-1, 3)
    info = {"reference_forehead_rgb": np.round(np.median(forehead, 0)).tolist(), "skin_4a_rgb": list(SKIN_4A)}
    for tag, rgb in WARMTH.items():
        if rgb is None:
            (d / f"{tag}.glb").write_bytes(src.read_bytes())
            continue
        w = np.clip(1 - np.abs(px - np.array(SKIN_4A)).max(-1) / 60.0, 0, 1)[..., None]
        newp = np.clip(px + (np.array(rgb) - np.array(SKIN_4A)) * w, 0, 255).round().astype(np.uint8)
        buf = __import__("io").BytesIO()
        Image.fromarray(newp).save(buf, "PNG")
        lin = [((c / 255) ** 2.2) for c in rgb]
        _rewrite(src, d / f"{tag}.glb", buf.getvalue(), lin)
        info[tag] = list(rgb)
    (d / "warmth.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
    print(json.dumps(info))


def _rewrite(src: Path, dst: Path, skin_png: bytes, ear_lin: list[float]) -> None:
    """Copy src with the skin texture replaced and the ear colour changed (preview only)."""
    js, bin_ = _split(src)
    n = next(x for x in js["nodes"] if x.get("name") == "Student_HeadSkin")
    m = js["materials"][js["meshes"][n["mesh"]]["primitives"][0]["material"]]
    im = js["images"][js["textures"][m["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]]
    bv = js["bufferViews"][im["bufferView"]]
    pad = b"\0" * ((-len(bin_)) % 4)
    new_off = len(bin_) + len(pad)
    js["bufferViews"].append({"buffer": 0, "byteOffset": new_off, "byteLength": len(skin_png)})
    im["bufferView"] = len(js["bufferViews"]) - 1
    blob = bin_ + pad + skin_png
    blob += b"\0" * ((-len(blob)) % 4)
    for x in js["nodes"]:
        if x.get("name") in ("Student_Ear_R", "Student_Ear_L"):
            em = js["materials"][js["meshes"][x["mesh"]]["primitives"][0]["material"]]
            em["pbrMetallicRoughness"]["baseColorFactor"] = [*ear_lin, 1.0]
    js["buffers"] = [{"byteLength": len(blob)}]
    jb = json.dumps(js, separators=(",", ":")).encode()
    jb += b" " * ((-len(jb)) % 4)
    with open(dst, "wb") as fh:
        fh.write(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(jb) + 8 + len(blob)))
        fh.write(struct.pack("<I4s", len(jb), b"JSON"))
        fh.write(jb)
        fh.write(struct.pack("<I4s", len(blob), b"BIN\0"))
        fh.write(blob)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "build"
    if mode == "build":
        build()
    elif mode == "warmth":
        warmth()
