"""Stage 4C: volume-first hair. Isolated from production; reads the approved stage 4A head, writes Art/Blockout/stage4c/.

Pipeline (run from the repo root; B = Blender 5.3, PY = uv run --no-project --python 3.12 --with numpy
--with scipy --with trimesh --with pymeshlab --with networkx --with rtree --with pillow python):
  1. PY Art/Scripts/stage4c_hair.py prepare      -> front_hi.glb, tuft_hi.glb (4A hair split), back_lo.glb
  2. B -b --factory-startup -P Art/Scripts/stage4c_remesh.py -- front_hi.glb front_vox.glb 0 0.004 0.002
     B -b --factory-startup -P Art/Scripts/stage4c_remesh.py -- tuft_hi.glb tuft_vox.glb 0 0.003 0.0015
  3. PY Art/Scripts/stage4c_hair.py combine      -> hair_lo.glb (front + back), tuft_lo.glb
  4. B ... stage4c_bake.py -- hair_4a.glb hair_lo.glb hair_baked.glb 1024
     B ... stage4c_bake.py -- hair_4a.glb tuft_lo.glb tuft_baked.glb 256
  5. PY Art/Scripts/stage4c_hair.py finalize     -> student_hair_poc.glb, head_only_poc.glb, stats.json
(`Tools/stage4c_hair.sh` runs all of it.)

Front, top and sides keep the approved 4A hair: its TRELLIS shell is cut just behind the ears (the
cut rises over the crown), thickened and voxel-remeshed into one clean solid (stage4c_remesh.py),
then quadric-decimated. The cowlick is cut out of it as its own mesh (Student_HairTuft) for the
hair_tuft.01 -> 02 spring chain.
Back and nape are rebuilt volume-first: one rounded mass (polar grid about the head's back axis,
skull + designed thickness from the sheet's side/back proportions), then sculpted relief: rounded
overlapping lobes in three layers flowing from the crown whorl (combined by max, so each lobe laps
over the one below), a scalloped nape hem under the lobe tips, and a skirt tucked into the head.
Its front edge laps ~1 cm over the front part's cut edge. Colour for both is baked from the 4A hair
texture (stage4c_bake.py). The approved 4A head meshes are copied byte for byte (glb_tools.merge).
Frame: x = his left, y = back, z = up, normalised (original model 1.0 tall).
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import trimesh

sys.path.insert(0, str(Path(__file__).resolve().parent))
from glb_tools import identical, merge, read  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
S3 = ROOT / "Art" / "Blockout" / "stage3"
S4A = ROOT / "Art" / "Blockout" / "stage4a"
OUT = ROOT / "Art" / "Blockout" / "stage4c"
HEAD_NODES = ["Student_Body", "Student_HeadSkin", "Student_Ear_R", "Student_Ear_L", "Student_FaceOverlay"]

# ---- parameters ---------------------------------------------------------------------------
Y_CUT = ((0.90, -0.002), (0.96, 0.03))   # front part: TRELLIS hair with y < cut(z) (just behind the ears, rising over the crown)
OVERLAP = 0.012            # back mass laps this far forward over the cut
TUFT_BOX = ((-0.06, 0.06), (-0.10, -0.035), 0.968)   # cowlick: x range, y range, z above
FRONT_TRIS = 3200
TUFT_TRIS = 260
N_SPOKES, N_RINGS = 56, 18
T_TOP, T_BACK, T_NAPE = 0.030, 0.027, 0.011     # designed thickness of the back mass (normalised)
BASE_FRAC = 0.45           # mass without relief; lobes add the rest
LOBE_EXP = 0.5             # lobe cross-section exponent (lower = rounder lobe with steeper sides)
LAP_MAX = 0.012            # the back mass may rise at most this much above its own surface to lap the front part
WHORL = (165.0, 0.925)     # crown whorl (azimuth deg, skull height), from the sheet's back view
HEM = ((90, 0.80), (100, 0.79), (112, 0.745), (135, 0.716), (160, 0.700), (180, 0.695))  # |azimuth| -> hairline z between lobe tips

c = np.load(S3 / "stage3_cache.npz")
chin, c_new, S1 = (float(c[k]) for k in ("chin", "c_new", "S1"))
st4 = json.loads((S4A / "stats.json").read_text(encoding="utf-8"))
C = np.array(st4["head_centre"])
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
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def smoothstep(e0: float, e1: float, x):
    t = np.clip((np.asarray(x, dtype=np.float64) - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def save_mesh(path: Path, name: str, v_norm: np.ndarray, f: np.ndarray) -> None:
    s = trimesh.Scene()
    s.add_geometry(trimesh.Trimesh(to_game(v_norm), f, process=False), geom_name=name)
    s.export(path)


def topo(v: np.ndarray, f: np.ndarray) -> dict:
    m = trimesh.Trimesh(v, f, process=False)
    ed = np.sort(m.edges, 1)
    _, cnt = np.unique(ed, axis=0, return_counts=True)
    return {"triangles": int(len(f)), "vertices": int(len(v)), "boundary_edges": int((cnt == 1).sum()),
            "non_manifold_edges": int((cnt > 2).sum()), "pieces": int(len(m.split(only_watertight=False)))}


def y_cut(z: np.ndarray) -> np.ndarray:
    return np.interp(z, [Y_CUT[0][0], Y_CUT[1][0]], [Y_CUT[0][1], Y_CUT[1][1]])


def load_4a_hair() -> tuple[np.ndarray, np.ndarray]:
    p = read(S4A / "student_head_poc.glb")["Student_Hair"][0]
    g = p["POSITION"].astype(np.float64)
    f = p["indices"].reshape(-1, 3)
    _, idx, inv = np.unique(np.round(g, 6), axis=0, return_index=True, return_inverse=True)
    return to_norm(g[idx]), inv.ravel()[f]


# ---------------------------------------------------------------------------- prepare
def prepare() -> None:
    merge([(S4A / "student_head_poc.glb", ["Student_Hair"])], OUT / "hair_4a.glb")   # bake source, unchanged
    V, Fh = load_4a_hair()
    cen = V[Fh].mean(1)
    (x0, x1), (y0, y1), zt = TUFT_BOX
    tuft = (cen[:, 0] > x0) & (cen[:, 0] < x1) & (cen[:, 1] > y0) & (cen[:, 1] < y1) & (cen[:, 2] > zt)
    front = (cen[:, 1] < y_cut(cen[:, 2])) & ~tuft
    for name, sel, fn in (("Student_Hair", front, "front_hi.glb"), ("Student_HairTuft", tuft, "tuft_hi.glb")):
        m = trimesh.Trimesh(V, Fh[sel], process=False)
        m.remove_unreferenced_vertices()
        save_mesh(OUT / fn, name, m.vertices, m.faces)
    v, f, info = build_back(V, Fh[front])
    save_mesh(OUT / "back_lo.glb", "Student_Hair", v, f)
    stats = {"split": {"front_hi_faces": int(front.sum()), "tuft_hi_faces": int(tuft.sum()),
                       "dropped_back_faces": int((~front & ~tuft).sum())}, "back": info}
    (OUT / "stats_prepare.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print(json.dumps(stats, indent=1))


def build_back(V: np.ndarray, Ff: np.ndarray) -> tuple[np.ndarray, np.ndarray, dict]:
    skin_p = read(S4A / "student_head_poc.glb")["Student_HeadSkin"][0]
    skin = trimesh.Trimesh(to_norm(skin_p["POSITION"]), skin_p["indices"].reshape(-1, 3), process=False)
    rs_ray = trimesh.ray.ray_triangle.RayMeshIntersector(skin)
    front_m = trimesh.Trimesh(V, Ff, process=False)
    fr_ray = trimesh.ray.ray_triangle.RayMeshIntersector(front_m)

    def R_skull(d: np.ndarray) -> np.ndarray:
        loc, ri, _ = rs_ray.intersects_location(np.repeat(C[None], len(d), 0), d, multiple_hits=False)
        r = np.full(len(d), np.nan)
        r[ri] = np.linalg.norm(loc - C, axis=1)
        return np.where(np.isfinite(r), r, np.nanmedian(r))

    def R_front(d: np.ndarray) -> np.ndarray:
        loc, ri, _ = fr_ray.intersects_location(np.repeat(C[None], len(d), 0), d, multiple_hits=True)
        dist = np.linalg.norm(loc - C, axis=1)
        ok = dist < 0.3
        r = np.full(len(d), -np.inf)
        np.maximum.at(r, ri[ok], dist[ok])
        return r

    def azim(d: np.ndarray) -> np.ndarray:            # 0 front, +90 his left, 180 back
        return np.degrees(np.arctan2(d[:, 0], -d[:, 1]))

    def on_skull(theta_deg: float, z: float) -> np.ndarray:
        t = math.radians(theta_deg)
        pp = np.radians(np.linspace(-85, 89, 300))
        d = np.stack([np.cos(pp) * math.sin(t), -np.cos(pp) * math.cos(t), np.sin(pp)], 1)
        zz = C[2] + R_skull(d) * np.sin(pp)
        p = float(np.interp(z, zz, pp))
        return np.array([math.cos(p) * math.sin(t), -math.cos(p) * math.cos(t), math.sin(p)])

    def thickness(zs: np.ndarray) -> np.ndarray:
        return T_NAPE + (T_BACK - T_NAPE) * smoothstep(0.68, 0.80, zs) + (T_TOP - T_BACK) * smoothstep(0.86, 0.95, zs)

    # lobes: (start dir, mid dir, end dir, half-width, height, layer offset)
    whorl = on_skull(*WHORL)
    lobes = []
    tips0 = ((180, 0.684, 8), (157, 0.690, 10), (-157, 0.690, 6), (134, 0.703, 12), (-134, 0.703, 4),
             (112, 0.724, 12), (-112, 0.724, 2))
    for t, z, sw in tips0:
        lobes.append((whorl, on_skull(t + sw, 0.835), on_skull(t, z), 0.030, 0.024, 0.0))
    for t, z, sw in ((172, 0.775, 10), (-170, 0.775, -2), (143, 0.792, 12), (-141, 0.792, 4), (121, 0.815, 10),
                     (-119, 0.815, 2)):
        lobes.append((whorl, on_skull(t + sw, 0.87), on_skull(t, z), 0.029, 0.022, 0.005))
    for t, z, mt in ((100, 0.885, 125), (-100, 0.885, -128), (135, 0.94, 150), (-140, 0.94, -158)):
        lobes.append((whorl, on_skull(mt, 0.925), on_skull(t, z), 0.027, 0.020, 0.010))
    curves = []
    s = np.linspace(0, 1, 48)
    for a, m, b, w, h, lay in lobes:
        pts = unit(((1 - s) ** 2)[:, None] * a + (2 * s * (1 - s))[:, None] * m + (s ** 2)[:, None] * b)
        curves.append((pts, w, h, lay))

    def relief_info(d: np.ndarray, r_here: np.ndarray) -> dict:
        """Height of the top lobe at each direction (lobes laid over each other by max), plus which
        lobe it is, how far along (s) and across (-1..1) it, and the margin over the next lobe."""
        n = len(d)
        best, second = np.zeros(n), np.zeros(n)
        k_best, s_best, x_best = np.full(n, -1), np.zeros(n), np.zeros(n)
        for li, (pts, w, h, lay) in enumerate(curves):
            ang = np.arccos(np.clip(d @ pts.T, -1, 1))                 # (n, 48)
            k = ang.argmin(1)
            si = s[k]
            dist = ang[np.arange(n), k] * r_here
            tang = pts[np.minimum(k + 1, len(s) - 1)] - pts[np.maximum(k - 1, 0)]
            side = np.sign((np.cross(tang, pts[k]) * d).sum(1))
            width = w * (0.72 + 0.28 * smoothstep(0, 0.3, si)) * np.sqrt(np.clip(1 - (np.clip(si - 0.62, 0, None) / 0.38) ** 2, 0, 1))
            width = np.maximum(width, 1e-4)
            prof = np.clip(1 - (dist / width) ** 2, 0, None) ** LOBE_EXP
            g = 1 - 0.3 * smoothstep(0.7, 1.0, si)
            val = np.where(prof > 0, lay + h * prof * g, 0.0)
            upd = val > best
            second = np.where(upd, best, np.maximum(second, val))
            k_best = np.where(upd, li, k_best)
            s_best = np.where(upd, si, s_best)
            x_best = np.where(upd, side * np.clip(dist / width, 0, 1), x_best)
            best = np.maximum(best, val)
        return {"h": best, "margin": best - second, "lobe": k_best, "s": s_best, "x": x_best}

    def relief(d: np.ndarray, r_here: np.ndarray) -> np.ndarray:
        return relief_info(d, r_here)["h"]

    # scalloped hem: hairline z between lobe tips, lowered to each long lobe's tip
    def hem_z(theta: np.ndarray) -> np.ndarray:
        a = np.abs(theta)
        base = np.interp(a, [h[0] for h in HEM], [h[1] for h in HEM])
        sc = np.zeros_like(base)
        for t, z, _ in tips0:
            dt = np.abs(((theta - t + 180) % 360) - 180)
            depth = float(np.interp(abs(t), [h[0] for h in HEM], [h[1] for h in HEM])) - z + 0.006
            sc = np.maximum(sc, depth * np.clip(1 - dt / 11.0, 0, 1) ** 1.4)
        return base - sc

    ey = np.array([0.0, 1.0, 0.0])
    psi = np.radians(np.arange(N_SPOKES) * 360.0 / N_SPOKES)
    gam_fine = np.radians(np.linspace(0, 150, 301))
    edge = np.zeros(N_SPOKES)
    edge_kind = []
    for j, pj in enumerate(psi):
        side = np.array([math.cos(pj), 0.0, math.sin(pj)])
        d = unit(np.cos(gam_fine)[:, None] * ey + np.sin(gam_fine)[:, None] * side)
        rs = R_skull(d)
        P = C + d * rs[:, None]
        Q = C + d * (rs + thickness(P[:, 2]))[:, None]
        front_hit = Q[:, 1] < y_cut(Q[:, 2]) - OVERLAP
        hem_hit = P[:, 2] < hem_z(azim(d))
        stop = np.where(front_hit | hem_hit)[0]
        i = stop[0] if len(stop) else len(gam_fine) - 1
        edge[j] = gam_fine[max(i - 1, 1)]
        edge_kind.append("hem" if (len(stop) and hem_hit[i] and not front_hit[i]) else "front")
    edge_kind = np.array(edge_kind)
    # smooth the edge a little around the spokes (keeps scallops, removes single-spoke steps)
    edge = 0.5 * edge + 0.25 * (np.roll(edge, 1) + np.roll(edge, -1))

    rings = []
    for i in range(1, N_RINGS + 1):
        gi = edge * (i / N_RINGS)
        rings.append(unit(np.cos(gi)[:, None] * ey + np.sin(gi)[:, None] * np.stack([np.cos(psi), np.zeros_like(psi), np.sin(psi)], 1)))
    D = np.vstack([ey[None]] + rings)                            # centre + rings
    rs = R_skull(D)
    zs = (C + D * rs[:, None])[:, 2]
    T = thickness(zs)
    R = rs + BASE_FRAC * T + relief(D, rs + T)
    # lap over the front part near the front edge: never below its outer surface there
    ring_of = np.r_[0, np.repeat(np.arange(1, N_RINGS + 1), N_SPOKES)]
    spoke_of = np.r_[0, np.tile(np.arange(N_SPOKES), N_RINGS)]
    rf = R_front(D)
    near_front = (edge_kind[spoke_of] == "front") & (ring_of >= N_RINGS - 5) & np.isfinite(rf)
    lap = smoothstep(N_RINGS - 5, N_RINGS - 1, ring_of)
    rf_ok = np.where(np.isfinite(rf), rf, 0.0)
    # lap only where the front part is a little higher (sides); where it is much higher (crown) tuck under it
    lap_to = np.minimum(rf_ok + 0.006, R + LAP_MAX)
    R = np.where(near_front & (rf_ok + 0.006 - R < 0.02), np.maximum(R, (1 - lap) * R + lap * lap_to), R)
    # thin, rounded hem edge
    hem_ring = (edge_kind[spoke_of] == "hem") & (ring_of == N_RINGS)
    R = np.where(hem_ring, rs + 0.55 * (R - rs), R)
    verts = C + D * R[:, None]
    # skirt: one more ring just past the edge, tucked inside the head / front part
    ge = edge + np.radians(1.5)
    Dk = unit(np.cos(ge)[:, None] * ey + np.sin(ge)[:, None] * np.stack([np.cos(psi), np.zeros_like(psi), np.sin(psi)], 1))
    skirt = C + Dk * (R_skull(Dk) - 0.008)[:, None]
    verts = np.vstack([verts, skirt])

    faces = []
    for j in range(N_SPOKES):
        faces.append([0, 1 + j, 1 + (j + 1) % N_SPOKES])
    for i in range(N_RINGS):            # ring i -> ring i+1 (ring N_RINGS -> skirt)
        for j in range(N_SPOKES):
            jn = (j + 1) % N_SPOKES
            a, b = 1 + (i - 1) * N_SPOKES + j, 1 + (i - 1) * N_SPOKES + jn
            if i == 0:
                continue
            c_, d_ = a + N_SPOKES, b + N_SPOKES
            faces += [[a, c_, d_], [a, d_, b]]
    last = 1 + (N_RINGS - 1) * N_SPOKES
    sk0 = 1 + N_RINGS * N_SPOKES
    for j in range(N_SPOKES):
        jn = (j + 1) % N_SPOKES
        faces += [[last + j, sk0 + j, sk0 + jn], [last + j, sk0 + jn, last + jn]]
    faces = np.array(faces)
    hair_back_y = float(verts[:, 1].max())
    m = trimesh.Trimesh(verts, faces, process=False)
    if (m.face_normals * (m.triangles_center - C)).sum(1).mean() < 0:
        faces = faces[:, ::-1]
    paint_back(verts, faces, relief_info)
    info = {"triangles": int(len(faces)), "lobes": len(lobes), "spokes": N_SPOKES, "rings": N_RINGS,
            "hem_spokes": int((edge_kind == "hem").sum()), "back_y_max": round(hair_back_y, 4),
            "nape_z_min": round(float(verts[:-N_SPOKES, 2].min()), 4)}
    return verts, faces, info


def hair_palette() -> dict:
    """Dark, mid and highlight colours of the approved 4A hair texture (sRGB), by luminance percentile."""
    import io
    from PIL import Image
    from glb_tools import _split
    js, bin_ = _split(S4A / "student_head_poc.glb")
    node = next(n for n in js["nodes"] if n.get("name") == "Student_Hair")
    mat = js["materials"][js["meshes"][node["mesh"]]["primitives"][0]["material"]]
    im = js["images"][js["textures"][mat["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"]]
    bv = js["bufferViews"][im["bufferView"]]
    tex = np.asarray(Image.open(io.BytesIO(bin_[bv.get("byteOffset", 0): bv.get("byteOffset", 0) + bv["byteLength"]])).convert("RGB")).astype(float)
    p = read(S4A / "student_head_poc.glb")["Student_Hair"][0]
    uv = p["TEXCOORD_0"]
    px = tex[np.clip((uv[:, 1] * (tex.shape[0] - 1)).astype(int), 0, tex.shape[0] - 1),
             np.clip((uv[:, 0] * (tex.shape[1] - 1)).astype(int), 0, tex.shape[1] - 1)]
    lum = px @ np.array([0.299, 0.587, 0.114])
    out = {}
    for name, (lo_, hi_) in {"dark": (5, 25), "mid": (45, 65), "high": (88, 97)}.items():
        a, b = np.percentile(lum, [lo_, hi_])
        out[name] = px[(lum >= a) & (lum <= b)].mean(0)
    return out


def paint_back(verts: np.ndarray, faces: np.ndarray, relief_info) -> None:
    """Colour source for the back mass bake: the mass subdivided twice, with per-vertex colour that
    follows the lobes (dark creases, warm-brown highlights on the upper crest of each lobe, soft
    streaks along the flow), in the 4A hair texture's own palette."""
    pal = hair_palette()
    v, f = verts, faces
    for _ in range(2):
        v, f = trimesh.remesh.subdivide(v, f)
    d = unit(v - C)
    r = np.linalg.norm(v - C, axis=1)
    info = relief_info(d, r)
    rng = np.random.default_rng(5)
    phase = rng.uniform(0, 2 * np.pi, 64)
    crest = np.clip(1 - np.abs(info["x"]), 0, 1)
    streak = 0.5 + 0.5 * np.sin(info["x"] * np.pi * 2.2 + phase[np.clip(info["lobe"], 0, 63)])
    band = np.exp(-((info["s"] - 0.38) / 0.24) ** 2)
    hi_amt = np.clip(crest ** 0.8 * band * (0.45 + 0.55 * streak), 0, 1) * (info["lobe"] >= 0)
    crease = 1 - smoothstep(0.0, 0.006, info["margin"])
    base = pal["dark"] + (pal["mid"] - pal["dark"]) * (0.35 + 0.4 * crest)[:, None]
    col = base * (1 - hi_amt[:, None] * 0.85) + pal["high"] * (hi_amt[:, None] * 0.85)
    col = col * (1 - 0.45 * crease[:, None]) + pal["dark"] * 0.45 * crease[:, None]
    m = trimesh.Trimesh(to_game(v), f, process=False)
    m.visual = trimesh.visual.ColorVisuals(m, vertex_colors=np.c_[col.clip(0, 255), np.full(len(col), 255)].astype(np.uint8))
    sc = trimesh.Scene()
    sc.add_geometry(m, geom_name="BackPaint")
    sc.export(OUT / "back_paint.glb")
    (OUT / "palette.json").write_text(json.dumps({k: np.round(v_, 1).tolist() for k, v_ in pal.items()}), encoding="utf-8")


# ---------------------------------------------------------------------------- combine
def decimate(path: Path, target: int, keep_min: int = 300) -> tuple[np.ndarray, np.ndarray]:
    import pymeshlab
    p = next(iter(read(path).values()))[0]
    m0 = trimesh.Trimesh(to_norm(p["POSITION"]), p["indices"].reshape(-1, 3), process=True)
    m0 = trimesh.util.concatenate([b for b in m0.split(only_watertight=False) if len(b.faces) > keep_min])
    ms = pymeshlab.MeshSet()
    ms.add_mesh(pymeshlab.Mesh(m0.vertices, m0.faces))
    ms.meshing_decimation_quadric_edge_collapse(targetfacenum=target, qualitythr=0.5, preservenormal=True,
                                                optimalplacement=True, planarquadric=True, planarweight=0.001,
                                                autoclean=True)
    m = ms.current_mesh()
    return m.vertex_matrix(), m.face_matrix()


def combine() -> None:
    fv, ff = decimate(OUT / "front_vox.glb", FRONT_TRIS)
    tv, tf = decimate(OUT / "tuft_vox.glb", TUFT_TRIS, keep_min=50)
    bp = read(OUT / "back_lo.glb")["Student_Hair"][0]
    bv, bf = to_norm(bp["POSITION"]), bp["indices"].reshape(-1, 3)
    hv = np.vstack([fv, bv])
    hf = np.vstack([ff, bf + len(fv)])
    save_mesh(OUT / "hair_lo.glb", "Student_Hair", hv, hf)
    save_mesh(OUT / "tuft_lo.glb", "Student_HairTuft", tv, tf)
    stats = json.loads((OUT / "stats_prepare.json").read_text(encoding="utf-8"))
    stats["front"] = topo(fv, ff)
    stats["back_mass"] = topo(bv, bf)
    stats["cowlick"] = topo(tv, tf)
    # spring chain along the cowlick: root = lowest point, tip = farthest from it
    root = tv[np.argmin(tv[:, 2])]
    tip = tv[np.argmax(np.linalg.norm(tv - root, axis=1))]
    mid_i = np.argmin(np.abs(np.linalg.norm(tv - root, axis=1) - 0.5 * np.linalg.norm(tip - root)))
    stats["cowlick_chain_game_m"] = {"hair_tuft.01_head": np.round(to_game(root[None])[0], 4).tolist(),
                                     "hair_tuft.01_tail = hair_tuft.02_head": np.round(to_game(tv[mid_i][None])[0], 4).tolist(),
                                     "hair_tuft.02_tail": np.round(to_game(tip[None])[0], 4).tolist()}
    (OUT / "stats_combine.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print(json.dumps(stats, indent=1))


# ---------------------------------------------------------------------------- finalize
def finalize() -> None:
    src = S4A / "student_head_poc.glb"
    merge([(src, HEAD_NODES), (OUT / "hair_baked.glb", ["Student_Hair"]), (OUT / "tuft_baked.glb", ["Student_HairTuft"])],
          OUT / "student_hair_poc.glb")
    merge([(src, HEAD_NODES[1:]), (OUT / "hair_baked.glb", ["Student_Hair"]), (OUT / "tuft_baked.glb", ["Student_HairTuft"])],
          OUT / "head_only_poc.glb")
    stats = json.loads((OUT / "stats_combine.json").read_text(encoding="utf-8"))
    stats["approved_head_byte_identical_to_4a"] = identical(src, OUT / "student_hair_poc.glb", HEAD_NODES)
    out = read(OUT / "student_hair_poc.glb")
    for n in ("Student_Hair", "Student_HairTuft"):
        p = out[n][0]
        stats[f"final_{n}"] = topo(p["POSITION"], p["indices"].reshape(-1, 3))
    stats["final_hair_plus_cowlick_triangles"] = stats["final_Student_Hair"]["triangles"] + stats["final_Student_HairTuft"]["triangles"]
    stats["stage4a_hair_triangles"] = st4["hair"]["triangles"]
    stats["stage4b_hair_plus_cowlick_triangles"] = 3020
    (OUT / "stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    print(json.dumps(stats, indent=1))


if __name__ == "__main__":
    {"prepare": prepare, "combine": combine, "finalize": finalize}[sys.argv[1]]()
