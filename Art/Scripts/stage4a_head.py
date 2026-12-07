"""Stage 4A: head reconstruction proof of concept (isolated, non-destructive).

    uv run --no-project --python 3.12 --with trimesh --with numpy --with scipy --with pillow \
        --with networkx --with rtree --with fast-simplification python Art/Scripts/stage4a_head.py

Inputs (read only): Art/Blockout/stage3/stage3_cache.npz (the TRELLIS.2 geometry and part labels,
normalised, before any stage 3 face edit), Art/Blockout/stage3/student_stage3.glb (approved body),
its recoloured texture (hair texels), and the approved reference Art/Reference/schoolboy_gen/front.png.
Writes only to Art/Blockout/stage4a/.

Method
 1. Hair: the TRELLIS hair shell is cut out by label and its back is reshaped with a cubic
    free-form lattice (pulled in and lifted at the back and nape, front untouched).
 2. Skin head: a clean quad-sphere template (one quad grid, no poles) is fitted by rays from the
    head centre. Clean skin hits (cheeks, chin, nose, forehead, jaw, neck) are matched; eye rings,
    brows, mouth and thanaka hits are left free, as are the ears. One sparse thin-plate solve on the
    template's own regular graph fills the free areas smoothly. Under the hair the template becomes
    a scalp a few millimetres inside the hair shell; its bottom follows a neck cylinder into the collar.
 3. Ears: the generated ears (which are clean) are cut out and decimated as separate pieces.
 4. Materials: one matte skin texture (cylindrical UVs) with soft painted thanaka and a hair-coloured
    scalp wherever the hair shell covers the head (gaps between clumps closed), so no skin shows
    through the hair.
 5. Face: Student_FaceOverlay, a copy of the front of the template 1 mm off the skin, with UVs in
    cell 0 of a 4x4 atlas. Cell 0 (HAPPY, the base smile) is cut from the approved front.png by
    registering its eyes to the model's eyes; skin, thanaka, nose and fringe are keyed out.
 6. Placed on the stage 3 body (its generated head removed) at the stage 3 position and scale.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import scipy.sparse as sp
import trimesh
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as nd
from scipy.sparse.linalg import spsolve

ROOT = Path(__file__).resolve().parents[2]
S3 = ROOT / "Art" / "Blockout" / "stage3"
REF_FRONT = ROOT / "Art" / "Reference" / "schoolboy_gen" / "front.png"
OUT = ROOT / "Art" / "Blockout" / "stage4a"

# ---- parameters ---------------------------------------------------------------------------
TEMPLATE_N = 20            # quads per cube-face edge of the template
TEMPLATE_WARP = 1.2        # >1 packs quads toward each face centre (denser nose and cheeks)
HAIR_INSET = 0.006         # scalp sits this far inside the hair shell (normalised units)
SCALP_CLOSE = 3            # rings: gaps between hair clumps narrower than ~2x this are closed
NECK_SCALE = 1.12          # the measured neck reads thin under the bigger head
HAIR_PULL = 0.12           # lattice: back of the hair pulled forward
HAIR_LIFT = 0.0            # lattice: nape lifted
EAR_FACES = 800            # decimation target per ear
ATLAS = 2048               # 4x4 atlas, 512 px cells
OFFSET = 0.0007            # overlay offset (normalised; ~1 mm in game)
W_FIT, W_SCALP, W_PRIOR = 10.0, 4.0, 0.3
W_LOWPASS = 2.0            # paint/mouth/thanaka areas held to the low-pass face (not left free)
NOSE_R = 0.022             # nose zone radius around the nose tip (front view, normalised)
LOWPASS_PASSES = 4
HAIRLINE_SMOOTH = 4        # graph-averaging passes on the scalp flag before the texture threshold

SKIN = (236, 162, 112)     # stage 3 skin (sheet-sampled)
THANAKA = (243, 223, 162)  # Palette.THANAKA
LABELS = ["skin", "hair", "shirt", "longyi", "footwear", "thanaka", "eye_white", "face_dark", "unknown"]
L = {n: i for i, n in enumerate(LABELS)}
stats: dict = {}


def log(*a) -> None:
    print(*a, flush=True)


c = np.load(S3 / "stage3_cache.npz")
P0, F, F_split, weld, UV = c["P0"], c["F"], c["F_split"], c["weld"], c["UV"]
lab, keep = c["lab"], c["keep_face"]
chin, eyes, h_skull, c_new, S1 = (float(c[k]) for k in ("chin", "eyes", "head_skull", "c_new", "S1"))
cent = P0[F].mean(1)
OUT.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------- 1. hair shell + lattice
hair_f = keep & (lab == L["hair"]) & (cent[:, 2] > chin - 0.10)
hv = np.unique(F[hair_f])
lo = P0[hv].min(0) - 0.01
hi = P0[hv].max(0) + 0.01


def bern(t: np.ndarray) -> np.ndarray:
    return np.stack([(1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t ** 2 * (1 - t), t ** 3], -1)


D = np.zeros((4, 4, 4, 3))                       # [x, y(front->back), z(bottom->top)]
# lattice attempt 2: the middle of the back (the slab) is pulled in most; the nape strands less,
# because pulling them hard (attempt 1) squashed them into a ledge
for j, k, pull, lift in ((3, 0, 0.45, 1.0), (3, 1, 0.85, 0.5), (3, 2, 0.55, 0.0), (3, 3, 0.15, 0.0),
                         (2, 0, 0.2, 0.6), (2, 1, 0.35, 0.3)):
    D[:, j, k] = (0.0, -HAIR_PULL * pull, HAIR_LIFT * lift)
uvw = (P0[hv] - lo) / (hi - lo)
bx, by, bz = bern(uvw[:, 0]), bern(uvw[:, 1]), bern(uvw[:, 2])
disp = np.einsum("ni,nj,nk,ijkd->nd", bx, by, bz, D)
P_hair = P0.copy()
P_hair[hv] += disp
stats["hair_lattice_max_move"] = round(float(np.linalg.norm(disp, axis=1).max()), 4)
stats["hair_depth_before"] = round(float(np.ptp(P0[hv, 1])), 4)
stats["hair_depth_after"] = round(float(np.ptp(P_hair[hv, 1])), 4)

# ---------------------------------------------------------------------------- 2. template
def quad_sphere(n: int, warp: float) -> tuple[np.ndarray, np.ndarray]:
    verts, quads, index = [], [], {}
    g = np.linspace(-1, 1, n + 1)
    for axis in range(3):
        for sign in (-1, 1):
            ids = np.zeros((n + 1, n + 1), int)
            for a_i, a in enumerate(g):
                for b_i, b in enumerate(g):
                    p = [0.0, 0.0, 0.0]
                    p[axis] = sign
                    p[(axis + 1) % 3] = a
                    p[(axis + 2) % 3] = b
                    key = tuple(np.round(p, 6))
                    if key not in index:
                        index[key] = len(verts)
                        verts.append(p)
                    ids[a_i, b_i] = index[key]
            for a_i in range(n):
                for b_i in range(n):
                    q = [ids[a_i, b_i], ids[a_i + 1, b_i], ids[a_i + 1, b_i + 1], ids[a_i, b_i + 1]]
                    quads.append(q if sign > 0 else q[::-1])
    v = np.array(verts)
    v = np.sign(v) * np.abs(v) ** warp
    v /= np.linalg.norm(v, axis=1, keepdims=True)
    return v, np.array(quads)


dirs, quads = quad_sphere(TEMPLATE_N, TEMPLATE_WARP)
# make sure quads wind outward
qc = dirs[quads].mean(1)
qn = np.cross(dirs[quads[:, 1]] - dirs[quads[:, 0]], dirs[quads[:, 2]] - dirs[quads[:, 0]])
flip = (qn * qc).sum(1) < 0
quads[flip] = quads[flip][:, ::-1]

# ray target: head skin and facial paint of the original, plus the reshaped hair
head_f = keep & (cent[:, 2] > chin - 0.12) & np.isin(lab, [L["skin"], L["eye_white"], L["face_dark"],
                                                          L["thanaka"], L["unknown"]])
tgt_f = head_f | hair_f
tgt = trimesh.Trimesh(P_hair, F[tgt_f], process=False)
tgt_lab = lab[tgt_f]
ray = trimesh.ray.ray_triangle.RayMeshIntersector(tgt)





def cast(C: np.ndarray, d: np.ndarray, cap: np.ndarray | None = None) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Outermost hit per ray within `cap`: the visible surface (the TRELLIS head has internal
    sheets, so the first hit from the centre is often hidden inside)."""
    loc, ri, ti = ray.intersects_location(np.repeat(C[None], len(d), 0), d, multiple_hits=True)
    dist = np.linalg.norm(loc - C, axis=1)
    if cap is not None:
        ok_ = dist < cap[ri]
        loc, ri, ti, dist = loc[ok_], ri[ok_], ti[ok_], dist[ok_]
    r = np.full(len(d), np.inf)
    hit = np.full((len(d), 3), np.nan)
    hl = np.full(len(d), -1)
    order = np.lexsort((dist, ri))
    rr, dd, ll, tt = ri[order], dist[order], loc[order], ti[order]
    last = np.r_[rr[1:] != rr[:-1], True]
    r[rr[last]] = dd[last]
    hit[rr[last]] = ll[last]
    hl[rr[last]] = tgt_lab[tt[last]]
    return r, hit, hl


skin_v = np.unique(F[keep & (lab == L["skin"]) & (cent[:, 2] > chin) & (cent[:, 2] < eyes + 0.1)])
C = np.array([0.0, float(np.median(P0[skin_v, 1])) + 0.03, chin + 0.5 * h_skull])
ell = None
for _ in range(2):
    r, hit, hl = cast(C, dirs, np.full(len(dirs), 0.35))
    ok = (hl == L["skin"]) & np.isfinite(r) & (hit[:, 2] > chin + 0.01) & (np.abs(hit[:, 0]) < 0.11)
    q = hit[ok] - C
    A = np.c_[q ** 2, q]
    coef, *_ = np.linalg.lstsq(A, np.ones(len(q)), rcond=None)
    cen = -coef[3:] / (2 * coef[:3])
    k = 1 + (coef[3:] ** 2 / (4 * coef[:3])).sum()
    ell = np.sqrt(k / coef[:3])
    C = C + cen
stats["ellipsoid_semi_axes"] = np.round(ell, 4).tolist()
stats["head_centre"] = np.round(C, 4).tolist()
r_ell = 1.0 / np.sqrt(((dirs / ell) ** 2).sum(1))
r, hit, hl = cast(C, dirs, 1.35 * r_ell)

# neck cylinder from the original neck skin just under the chin
neck_v = np.unique(F[keep & (lab == L["skin"]) & (cent[:, 2] < chin - 0.015) & (cent[:, 2] > chin - 0.05)
                     & (np.abs(cent[:, 0]) < 0.08)])
neck_c = P0[neck_v, :2].mean(0)
neck_r = float(np.median(np.linalg.norm(P0[neck_v, :2] - neck_c, axis=1)))
stats["neck_radius"] = round(neck_r, 4)

nose_cand = (np.abs(P0[:, 0]) < 0.02) & (P0[:, 2] > chin) & (P0[:, 2] < eyes)
nose_tip = P0[nose_cand][np.argmin(P0[nose_cand, 1])]

T = C + dirs * r_ell[:, None]
w = np.full(len(dirs), W_PRIOR)
kind = np.array(["prior"] * len(dirs), dtype=object)
near = np.isfinite(r) & (r < 1.35 * r_ell)
is_skin = near & (hl == L["skin"])
mouth = is_skin & (np.abs(hit[:, 0]) < 0.05) & (hit[:, 2] > chin + 0.008) & (hit[:, 2] < nose_tip[2] - 0.012) & (hit[:, 1] < C[1] - 0.05)
ear_zone = near & (np.abs(hit[:, 0]) > 0.105) & (hit[:, 2] > chin) & (hit[:, 2] < eyes + 0.07)
face_zone = near & (np.abs(hit[:, 0]) < 0.10) & (hit[:, 1] < C[1] - 0.04) & (hit[:, 2] > chin) & (hit[:, 2] < eyes + 0.05)
# dark paint on the face (eye outlines) was partly labelled hair: inside the face it counts as paint
feature = near & (np.isin(hl, [L["eye_white"], L["face_dark"], L["thanaka"], L["unknown"]])
                  | (face_zone & (hl == L["hair"])))
fit = is_skin & ~mouth & ~ear_zone
T[fit] = hit[fit]
w[fit] = W_FIT
kind[fit] = "fit"
hair_hit = near & (hl == L["hair"]) & ~face_zone
scalp_r = np.minimum(r_ell, r - HAIR_INSET)
T[hair_hit] = C + dirs[hair_hit] * scalp_r[hair_hit, None]
w[hair_hit] = W_SCALP
kind[hair_hit] = "scalp"
# gaps between hair clumps: no hair hit but above the hairline at the back/top -> scalp at the ellipsoid
gap = ~near & (dirs[:, 2] > -0.2)
kind[gap] = "scalp_gap"
free = feature | mouth | ear_zone
# grow the free set by one ring so raised rims around the paint are released too
quad_edges = np.concatenate([quads[:, [0, 1]], quads[:, [1, 2]], quads[:, [2, 3]], quads[:, [3, 0]]])
nvt = len(dirs)
Aq = sp.coo_matrix((np.ones(2 * len(quad_edges)), (np.r_[quad_edges[:, 0], quad_edges[:, 1]],
                                                   np.r_[quad_edges[:, 1], quad_edges[:, 0]])), shape=(nvt, nvt)).tocsr()
Aq.data[:] = 1
free = free | ((Aq @ free.astype(float)) > 0) & (kind != "scalp")
w[free] = 0.0
kind[free] = "free"
# steep downward directions: neck cylinder as a soft prior
down = dirs[:, 2] < -0.35
dxy = np.linalg.norm(dirs[:, :2], axis=1)
z_bottom = chin - 0.045             # inside the shirt collar
t_cyl = neck_r * NECK_SCALE / np.maximum(dxy, 1e-3)
t_plane = (C[2] - z_bottom) / np.maximum(-dirs[:, 2], 1e-3)
# missed lower rays blend from the skull ellipsoid (level) to the neck (steeply down), so the back
# of the head rounds smoothly into the nape instead of stepping
sblend = np.clip((0.05 - dirs[:, 2]) / 0.55, 0, 1)
sblend = sblend * sblend * (3 - 2 * sblend)
t_neck = np.minimum(t_cyl, t_plane)
cyl = C + dirs * ((1 - sblend) * np.minimum(r_ell, t_neck) + sblend * t_neck)[:, None]
use_cyl = (dirs[:, 2] < 0.05) & ~near   # lower rays that miss the head run down to the neck
T[use_cyl] = cyl[use_cyl]
w[use_cyl] = np.maximum(w[use_cyl], 1.0)
kind[use_cyl & (kind == "prior")] = "neck"

deg = np.asarray(Aq.sum(1)).ravel()
Lap = sp.identity(nvt) - sp.diags(1 / deg) @ Aq

# Low-pass face surface. Left completely free, the paint, mouth and thanaka areas let the thin-plate
# solve carry the nose's protrusion outward into a muzzle. Instead they are held (weakly) to a
# radius field: every known radius except the nose, filled harmonically across the holes (no
# overshoot by the maximum principle) and then smoothed. The nose stays a small fitted bump on it.
nose_zone = near & (np.linalg.norm((hit - nose_tip)[:, [0, 2]], axis=1) < NOSE_R) & (hit[:, 1] < C[1] - 0.04)
rad = np.linalg.norm(T - C, axis=1)
unk = free | nose_zone
kn = ~unk
Luu = Lap[unk][:, unk].tocsc()
rad[unk] = spsolve(Luu, -(Lap[unk][:, kn] @ rad[kn]))
for _ in range(LOWPASS_PASSES):
    rad[unk] = 0.5 * rad[unk] + 0.5 * ((Aq @ rad) / deg)[unk]
lp_free = free & ~nose_zone
T[lp_free] = C + dirs[lp_free] * rad[lp_free, None]
w[lp_free] = W_LOWPASS
kind[lp_free] = "lowpass"
stats["nose_zone_vertices"] = int(nose_zone.sum())
Wd = sp.diags(w)
M = (Lap.T @ Lap + Wd).tocsc()
X = np.stack([spsolve(M, Wd @ T[:, a]) for a in range(3)], 1)
stats["template_vertex_roles"] = {k_: int((kind == k_).sum()) for k_ in np.unique(kind)}
fit_err = np.linalg.norm(X[fit] - hit[fit], axis=1)
stats["fit_error_mm_game_p50_p95"] = [round(float(np.percentile(fit_err, p)) * S1 * 1000, 2) for p in (50, 95)]

# closed template: the bottom follows the neck down into the collar
kind_v = kind
tris = np.vstack([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])
head_tm = trimesh.Trimesh(X, tris, process=False)
vn = head_tm.vertex_normals
if (vn * (X - C)).sum(1).mean() < 0:
    quads = quads[:, ::-1]
    tris = np.vstack([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])
    head_tm = trimesh.Trimesh(X, tris, process=False)
    vn = head_tm.vertex_normals

# ---------------------------------------------------------------------------- 3. ears
ear_f = keep & (lab == L["skin"]) & (np.abs(cent[:, 0]) > 0.09) & (cent[:, 2] > chin) & (cent[:, 2] < eyes + 0.08) \
    & (np.abs(cent[:, 1] - C[1]) < 0.08)
q_ = (cent - C) / ell
ear_f &= np.linalg.norm(q_, axis=1) > 1.02
ef = F[ear_f]
et = trimesh.Trimesh(P0, ef, process=False)
parts = et.split(only_watertight=False) if len(ef) else []
parts = sorted(parts, key=lambda m: -len(m.faces))
ears = []
for side in (-1, 1):
    # the ear: pieces between chin and eye height that stand out sideways (not temple skin strips)
    cand = [m for m in parts if np.sign(m.centroid[0]) == side and len(m.faces) > 100
            and chin + 0.04 < m.centroid[2] < eyes and np.ptp(m.vertices[:, 0]) > 0.03]
    if cand:
        m = trimesh.util.concatenate(cand)
        m.remove_unreferenced_vertices()
        if len(m.faces) > EAR_FACES:
            m = m.simplify_quadric_decimation(face_count=EAR_FACES)
        ears.append(m)
stats["ears"] = [{"side": "right" if m.centroid[0] < 0 else "left", "faces": int(len(m.faces))} for m in ears]

# ---------------------------------------------------------------------------- 4. skin + scalp
# Scalp = where the hair shell actually lies over the skin: a ray along each template normal that
# meets the hair within a few centimetres. Small gaps between clumps are closed (dilate then
# erode on the template graph), so they show hair colour; the hairline itself stays where the
# hair ends. Painted into the skin texture with a soft edge, not by quads.
hair_only = trimesh.Trimesh(P_hair, F[hair_f], process=False)
hray = trimesh.ray.ray_triangle.RayMeshIntersector(hair_only)
hloc, hri, _ = hray.intersects_location(X + vn * 0.001, vn, multiple_hits=False)
covered = np.zeros(len(X), bool)
covered[hri[np.linalg.norm(hloc - X[hri], axis=1) < 0.06]] = True
nbr = (Aq @ np.ones(len(X))).astype(float)


def grow(m: np.ndarray, k: int) -> np.ndarray:
    for _ in range(k):
        m = m | ((Aq @ m.astype(float)) > 0)
    return m


def shrink(m: np.ndarray, k: int) -> np.ndarray:
    for _ in range(k):
        m = m & ((Aq @ m.astype(float)) >= nbr)
    return m


covered = shrink(grow(covered, SCALP_CLOSE), SCALP_CLOSE)
face_front_v = (X[:, 1] < C[1] - 0.05) & (np.abs(X[:, 0]) < 0.085) & (X[:, 2] < eyes + 0.06)
ear_root_v = (np.abs(X[:, 0]) > 0.09) & (X[:, 2] < eyes + 0.005) & (np.abs(X[:, 1] - C[1]) < 0.045)
low_v = X[:, 2] < chin + 0.02
scalp_v = covered & ~face_front_v & ~ear_root_v & ~low_v
stats["template_quads"] = int(len(quads))
stats["scalp_vertices"] = int(scalp_v.sum())

hair_tex = np.asarray(Image.open(S3 / "student_stage3_basecolor.png").convert("RGB"), dtype=np.float64)
TH, TW = hair_tex.shape[:2]
huv = UV[F_split[hair_f]].mean(1)
hpx = hair_tex[np.clip(((1 - huv[:, 1]) * (TH - 1)).astype(int), 0, TH - 1), np.clip((huv[:, 0] * (TW - 1)).astype(int), 0, TW - 1)]
hair_rgb = np.median(hpx, 0)
scalp_rgb = tuple(int(v * 0.85) for v in hair_rgb)
stats["scalp_rgb"] = scalp_rgb

# cylindrical UVs for the skin; thanaka painted from the reference positions (see step 5 registration)
zmin, zmax = X[:, 2].min(), X[:, 2].max()


def cyl_uv(p: np.ndarray) -> np.ndarray:
    ang = np.arctan2(p[:, 0] - C[0], -(p[:, 1] - C[1]))
    return np.stack([0.5 + ang / (2 * math.pi), (p[:, 2] - zmin) / (zmax - zmin)], 1)


# ---------------------------------------------------------------------------- 5. face registration
ref = np.asarray(Image.open(REF_FRONT).convert("RGBA")).astype(np.float64)
rgb = ref[..., :3]
mx, mn = rgb.max(-1), rgb.min(-1)
sat = (mx - mn) / np.maximum(mx, 1)
box = np.zeros(ref.shape[:2], bool)
box[300:480, 330:700] = True
white = box & (mn > 215) & (sat < 0.1)
lbl, n_ = nd.label(white)
img_eyes = []
for side_lo, side_hi in ((330, 510), (510, 700)):
    m_ = white.copy()
    m_[:, :side_lo] = False
    m_[:, side_hi:] = False
    ys, xs = np.where(m_)
    img_eyes.append(((xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2))
img_eyes = np.array(img_eyes)
eye_v = np.unique(F[keep & (lab == L["eye_white"])])
mod_eyes = np.array([P0[eye_v][P0[eye_v, 0] < 0][:, [0, 2]].mean(0), P0[eye_v][P0[eye_v, 0] > 0][:, [0, 2]].mean(0)])
s_px = (img_eyes[1, 0] - img_eyes[0, 0]) / (mod_eyes[1, 0] - mod_eyes[0, 0])
ox = img_eyes[:, 0].mean() - s_px * mod_eyes[:, 0].mean()
oy = img_eyes[:, 1].mean() + s_px * mod_eyes[:, 1].mean()


def to_img(x: np.ndarray, z: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    return ox + s_px * x, oy - s_px * z


def to_model(px: np.ndarray, py: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    return (px - ox) / s_px, (oy - py) / s_px


# check: thanaka blobs in the image vs the model's thanaka labels
th_img = box & (np.abs(rgb - np.array([240, 220, 170])).max(-1) < 25)
lbl, n_ = nd.label(th_img)
sizes = nd.sum(th_img, lbl, range(1, n_ + 1))
blobs = []
for i in np.argsort(-sizes)[:2]:
    ys, xs = np.where(lbl == i + 1)
    blobs.append((xs.mean(), ys.mean(), (xs.max() - xs.min() + ys.max() - ys.min()) / 4))
th_v = np.unique(F[keep & (lab == L["thanaka"])])
reg_check = []
for bx_, by_, br_ in blobs:
    mx_, mz_ = to_model(np.array([bx_]), np.array([by_]))
    side_pts = P0[th_v][np.sign(P0[th_v, 0]) == np.sign(mx_[0])]
    reg_check.append(round(float(np.hypot(side_pts[:, 0].mean() - mx_[0], side_pts[:, 2].mean() - mz_[0])) * S1 * 1000, 1))
stats["registration_px_per_unit"] = round(float(s_px), 1)
stats["registration_thanaka_error_mm_game"] = reg_check

# skin texture with thanaka discs
SKT = 1024
skin_img = Image.new("RGB", (SKT, SKT), SKIN)
sk = np.asarray(skin_img).astype(np.float64)
yy, xx = np.mgrid[0:SKT, 0:SKT]
rng = np.random.default_rng(7)
for bx_, by_, br_ in blobs:
    mx_, mz_ = to_model(np.array([bx_]), np.array([by_]))
    front = (np.abs(X[:, 0] - mx_[0]) < 0.02) & (np.abs(X[:, 2] - mz_[0]) < 0.02) & (X[:, 1] < C[1])
    p_ = X[front][np.argmin(X[front, 1])].copy()
    p_[0], p_[2] = mx_[0], mz_[0]
    uv0 = cyl_uv(p_[None])[0]
    rad_m = br_ / s_px * 1.05
    horiz = np.hypot(p_[0] - C[0], p_[1] - C[1])
    ru = rad_m / (2 * math.pi * horiz) * SKT
    rv = rad_m / (zmax - zmin) * SKT
    cx_, cy_ = uv0[0] * SKT, (1 - uv0[1]) * SKT
    d_ = np.sqrt(((xx - cx_) / ru) ** 2 + ((yy - cy_) / rv) ** 2)
    noise = nd.gaussian_filter(rng.normal(0, 1, (SKT, SKT)), (1.2, 6)) * 0.6
    a_ = np.clip((1.0 - d_) / 0.35, 0, 1)
    a_ = a_ * a_ * (3 - 2 * a_) * np.clip(0.82 + 0.12 * noise, 0, 1)
    sk = sk * (1 - a_[..., None]) + np.array(THANAKA)[None, None] * a_[..., None]
skin_img = Image.fromarray(sk.round().astype(np.uint8))

# face overlay geometry: front of the template, off the skin by OFFSET
fq = (vn[quads][:, :, 1] < -0.3).all(1) & (np.abs(X[quads][:, :, 0]) < 0.10).all(1) \
    & (X[quads][:, :, 2] > chin + 0.004).all(1) & (X[quads][:, :, 2] < eyes + 0.075).all(1)
oq = quads[fq]
ov_used = np.unique(oq)
orm = -np.ones(len(X), int)
orm[ov_used] = np.arange(len(ov_used))
OV = X[ov_used] + vn[ov_used] * OFFSET
oq = orm[oq]
px, py = to_img(OV[:, 0], OV[:, 2])
x0, x1, y0, y1 = px.min() - 4, px.max() + 4, py.min() - 4, py.max() + 4
CELL = ATLAS // 4
ov_uv = np.stack([(px - x0) / (x1 - x0) * 0.25, 1.0 - (py - y0) / (y1 - y0) * 0.25], 1)
stats["overlay_quads"] = int(len(oq))
stats["overlay_source_rect_px"] = [round(x0), round(y0), round(x1), round(y1)]

# cell 0 artwork: the approved front.png face with skin, thanaka, nose and fringe keyed out
crop = Image.open(REF_FRONT).convert("RGB").crop((int(x0), int(y0), int(math.ceil(x1)), int(math.ceil(y1))))
crop = crop.resize((CELL, CELL), Image.LANCZOS)
cr = np.asarray(crop).astype(np.float64)
cmx, cmn = cr.max(-1), cr.min(-1)
csat = (cmx - cmn) / np.maximum(cmx, 1)
skin_like = (cr[..., 0] > 200) & (cr[..., 1] > 140) & (cr[..., 1] < 215) & (cr[..., 2] > 90) & (cr[..., 2] < 180) & (csat > 0.2)
ws = nd.gaussian_filter(skin_like.astype(float), 12)
skin_local = np.stack([nd.gaussian_filter(cr[..., i] * skin_like, 12) for i in range(3)], -1) / np.maximum(ws[..., None], 1e-3)
dist = np.linalg.norm(cr - skin_local, axis=-1)
dark = cmx < 120
alpha = np.clip((dist - 38) / 30, 0, 1)
alpha = np.maximum(alpha, dark.astype(float))
than = (np.abs(cr - np.array([240, 220, 170])).max(-1) < 32)
than = nd.binary_dilation(than, iterations=3)
alpha[than & ~dark] = 0
# nose: keep the 3D nose, drop its painted shading
npx, npy = to_img(np.array([nose_tip[0]]), np.array([nose_tip[2]]))
ncx, ncy = (npx[0] - x0) / (x1 - x0) * CELL, (npy[0] - y0) / (y1 - y0) * CELL
nyy, nxx = np.mgrid[0:CELL, 0:CELL]
alpha[((nxx - ncx) / 40) ** 2 + ((nyy - ncy) / 36) ** 2 < 1] = 0
# fringe: dark regions touching the top edge are hair, which is 3D already
feat = alpha > 0.5
lb2, n2 = nd.label(feat)
top_ids = set(np.unique(lb2[:6][lb2[:6] > 0]).tolist()) | set(np.unique(lb2[:, :4][lb2[:, :4] > 0]).tolist()) \
    | set(np.unique(lb2[:, -4:][lb2[:, -4:] > 0]).tolist())
for t_ in top_ids:
    alpha[lb2 == t_] = 0
# drop specks
lb2, n2 = nd.label(alpha > 0.5)
if n2:
    sz2 = nd.sum(alpha > 0.5, lb2, range(1, n2 + 1))
    for i in np.where(sz2 < 60)[0]:
        alpha[lb2 == i + 1] = 0
alpha = nd.gaussian_filter(alpha, 0.7)
cell = np.dstack([cr, alpha * 255]).round().clip(0, 255).astype(np.uint8)
atlas = Image.new("RGBA", (ATLAS, ATLAS), (0, 0, 0, 0))
cell_img = Image.fromarray(cell, "RGBA")
# bleed colour into transparent texels so filtering never pulls in black
atlas.paste(cell_img, (0, 0))
atlas.save(OUT / "face_atlas_4x4_cell0.png")
cell_img.save(OUT / "face_cell0_happy.png")

# ---------------------------------------------------------------------------- 6. assemble + export
def to_game(p: np.ndarray) -> np.ndarray:
    q = p.copy()
    q[:, 2] = q[:, 2] - chin + c_new
    q *= S1
    return np.stack([q[:, 0], q[:, 2], -q[:, 1]], 1)


def pbr(name: str, rgb_=None, tex=None, alpha_mask=False) -> trimesh.visual.material.PBRMaterial:
    kw = dict(name=name, metallicFactor=0.0, roughnessFactor=0.9)
    if tex is not None:
        kw["baseColorTexture"] = tex
    if rgb_ is not None:   # glTF colour factors are linear; our tokens are sRGB
        kw["baseColorFactor"] = [round(((v / 255) ** 2.2) * 255) for v in rgb_] + [255]
    if alpha_mask:
        kw["alphaMode"] = "MASK"
        kw["alphaCutoff"] = 0.5
    return trimesh.visual.material.PBRMaterial(**kw)


def hair_texture() -> Image.Image:
    """Original TRELLIS texture; texels on hair faces that are skin-coloured (TRELLIS's crown and
    nape spots) are replaced by the hair colour around them (normalised convolution), not a flat fill."""
    src = trimesh.load(ROOT / "Art" / "Blockout" / "feasibility" / "trellis2" / "trellis2_seed0.glb")
    t = np.asarray(list(src.geometry.values())[0].visual.material.baseColorTexture.convert("RGB")).astype(np.float64)
    img = Image.new("L", (t.shape[1], t.shape[0]), 0)
    dr = ImageDraw.Draw(img)
    uvp = np.stack([UV[:, 0] * (t.shape[1] - 1), (1 - UV[:, 1]) * (t.shape[0] - 1)], 1)
    for tri in F_split[hair_f]:
        dr.polygon([tuple(v) for v in uvp[tri]], fill=1)
    on_hair = nd.binary_dilation(np.asarray(img) > 0, iterations=2)
    mx_, mn_ = t.max(-1), t.min(-1)
    warm_bright = (mx_ > 110) & ((mx_ - mn_) / np.maximum(mx_, 1) > 0.4)
    bad = on_hair & warm_bright
    good = on_hair & ~bad & (mx_ < 110)
    wgt = nd.gaussian_filter(good.astype(float), 8)
    fill = np.stack([nd.gaussian_filter(t[..., i] * good, 8) for i in range(3)], -1) / np.maximum(wgt[..., None], 1e-4)
    t[bad] = fill[bad]
    stats["hair_texels_inpainted"] = int(bad.sum())
    return Image.fromarray(t.clip(0, 255).round().astype(np.uint8))


scene = trimesh.Scene()
# body: stage 3 mesh without its generated head
body = trimesh.load(S3 / "student_stage3.glb", force="mesh", process=False)
lab_out = lab[keep]
bc = body.triangles_center
z_norm = bc[:, 1] / S1
drop = np.isin(lab_out, [L["hair"], L["eye_white"], L["face_dark"], L["thanaka"]]) | \
    (np.isin(lab_out, [L["skin"], L["unknown"]]) & (z_norm > c_new - 0.012))
body.update_faces(~drop)
body.remove_unreferenced_vertices()
scene.add_geometry(body, geom_name="Student_Body")
stats["body_faces"] = int(len(body.faces))

# head skin: unshared corners so the cylindrical seam can wrap; smooth normals from the welded head
sk_t = tris
corners = sk_t.reshape(-1)
cuv = cyl_uv(X[corners]).reshape(-1, 3, 2)
wrap = (cuv[:, :, 0].max(1) - cuv[:, :, 0].min(1)) > 0.5
cuv[wrap] = np.where(cuv[wrap][..., :1] < 0.5, cuv[wrap] + np.array([1.0, 0.0]), cuv[wrap])
# rasterise the per-vertex scalp flag into texture space (barycentric), then soften the edge
cov = np.zeros((SKT, SKT))
cnt_ = np.zeros((SKT, SKT))
# the 0/1 flag sits on a ~1 cm quad grid, so its 0.5 contour stair-steps; a few graph-averaging
# passes turn it into a smooth field whose 0.5 contour is a smooth curve near the same hairline
s_field = scalp_v.astype(float)
for _ in range(HAIRLINE_SMOOTH):
    s_field = 0.5 * s_field + 0.5 * (Aq @ s_field) / deg
sv = s_field[corners].reshape(-1, 3)
for tri_uv, vals in zip(cuv, sv):
    pxy = np.stack([tri_uv[:, 0] * SKT, (1 - tri_uv[:, 1]) * SKT], 1)
    x0_, y0_ = np.floor(pxy.min(0)).astype(int) - 1
    x1_, y1_ = np.ceil(pxy.max(0)).astype(int) + 1
    gx, gy = np.meshgrid(np.arange(x0_, x1_ + 1) + 0.5, np.arange(y0_, y1_ + 1) + 0.5)
    (ax_, ay_), (bx_, by_), (cx2, cy2) = pxy
    den = (by_ - cy2) * (ax_ - cx2) + (cx2 - bx_) * (ay_ - cy2)
    if abs(den) < 1e-9:
        continue
    l1 = ((by_ - cy2) * (gx - cx2) + (cx2 - bx_) * (gy - cy2)) / den
    l2 = ((cy2 - ay_) * (gx - cx2) + (ax_ - cx2) * (gy - cy2)) / den
    l3 = 1 - l1 - l2
    ins = (l1 >= -0.02) & (l2 >= -0.02) & (l3 >= -0.02)
    val = l1 * vals[0] + l2 * vals[1] + l3 * vals[2]
    xi = (gx[ins] - 0.5).astype(int) % SKT
    yi = np.clip((gy[ins] - 0.5).astype(int), 0, SKT - 1)
    np.add.at(cov, (yi, xi), val[ins])
    np.add.at(cnt_, (yi, xi), 1)
cov = np.where(cnt_ > 0, cov / np.maximum(cnt_, 1), 0)
hair_a = nd.gaussian_filter((cov > 0.5).astype(float), 2.0)
sk_arr = np.asarray(skin_img).astype(np.float64)
sk_arr = sk_arr * (1 - hair_a[..., None]) + np.array(scalp_rgb)[None, None] * hair_a[..., None]
head_tex = Image.fromarray(sk_arr.round().astype(np.uint8))
head_tex.save(OUT / "head_skin_texture.png")
skin_mesh = trimesh.Trimesh(to_game(X[corners]), np.arange(len(corners)).reshape(-1, 3),
                            vertex_normals=np.stack([vn[corners][:, 0], vn[corners][:, 2], -vn[corners][:, 1]], 1),
                            visual=trimesh.visual.TextureVisuals(uv=cuv.reshape(-1, 2), material=pbr("Char_Skin", tex=head_tex)),
                            process=False)
scene.add_geometry(skin_mesh, geom_name="Student_HeadSkin")
for i, m in enumerate(ears):
    em = trimesh.Trimesh(to_game(np.asarray(m.vertices)), np.asarray(m.faces),
                         visual=trimesh.visual.TextureVisuals(material=pbr("Char_Skin_Ear", rgb_=SKIN)), process=False)
    scene.add_geometry(em, geom_name=f"Student_Ear_{'R' if m.centroid[0] < 0 else 'L'}")
# hair: reshaped TRELLIS shell with the stage 3 texture
hs = F_split[hair_f]
hu = np.unique(hs)
hrm = -np.ones(len(weld), int)
hrm[hu] = np.arange(len(hu))
hair_mesh = trimesh.Trimesh(to_game(P_hair[weld[hu]]), hrm[hs],
                            visual=trimesh.visual.TextureVisuals(uv=UV[hu], material=pbr("Char_Hair", tex=hair_texture())),
                            process=False)
scene.add_geometry(hair_mesh, geom_name="Student_Hair")
ot = np.vstack([oq[:, [0, 1, 2]], oq[:, [0, 2, 3]]])
ov_mesh = trimesh.Trimesh(to_game(OV), ot, visual=trimesh.visual.TextureVisuals(uv=ov_uv, material=pbr("Char_FaceAtlas", tex=atlas, alpha_mask=True)),
                          process=False)
scene.add_geometry(ov_mesh, geom_name="Student_FaceOverlay")
scene.export(OUT / "student_head_poc.glb")

# head-only export (for inspection in Blender)
head_scene = trimesh.Scene()
for n_ in ("Student_HeadSkin", "Student_Hair", "Student_FaceOverlay") + tuple(k_ for k_ in scene.geometry if k_.startswith("Student_Ear")):
    head_scene.add_geometry(scene.geometry[n_], geom_name=n_)
head_scene.export(OUT / "head_only_poc.glb")

# ---------------------------------------------------------------------------- stats
def topo(m: trimesh.Trimesh) -> dict:
    ed = np.sort(m.edges, 1)
    _, cnt = np.unique(ed, axis=0, return_counts=True)
    return {"triangles": int(len(m.faces)), "vertices": int(len(m.vertices)),
            "boundary_edges": int((cnt == 1).sum()), "non_manifold_edges": int((cnt > 2).sum())}


welded_head = trimesh.Trimesh(X, tris, process=False)
stats["head_skin_welded"] = {**topo(welded_head), "quads": int(len(quads)),
                                       "closed": bool(welded_head.is_watertight)}
stats["ears_total"] = topo(trimesh.util.concatenate(ears)) if ears else None
stats["hair"] = topo(hair_mesh)
stats["overlay"] = {**topo(ov_mesh), "quads": int(len(oq))}
stats["placement"] = {"chin": chin, "c_new": c_new, "S1": S1}
(OUT / "stats.json").write_text(json.dumps(stats, indent=2, default=str), encoding="utf-8")
log(json.dumps(stats, indent=1, default=str))
