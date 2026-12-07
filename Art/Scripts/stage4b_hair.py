"""Stage 4B: low-poly hair rebuilt from designed clumps. Isolated from production.

    uv run --no-project --python 3.12 --with trimesh --with numpy --with scipy --with pillow --with rtree \
        python Art/Scripts/stage4b_hair.py

Reads the approved stage 4A head (Art/Blockout/stage4a/student_head_poc.glb, read only) and the stage 3
cache, and writes Art/Blockout/stage4b/. The TRELLIS hair is used only as a shape reference for the
front; it is not part of the output.

Method
1. Envelope. Around the head centre C, the skull radius R_skull(dir) comes from the 4A head template.
   The outer hair radius is R_skull + thickness. In front (swept fringe, approved) the thickness is
   the TRELLIS hair's, low-passed; at the back it is designed: a smooth shell that is thickest at
   the crown and thins to the nape, so the back is round by construction (the TRELLIS slab is
   ignored there, not shrink-wrapped).
2. Clumps. Each clump is a closed lens-section sweep (6 vertices per ring, 7 rings, pointed tip,
   ~80 triangles). Back and side clumps follow the shell from the crown whorl to the hairline in
   overlapping layers; fringe clumps follow curves read off front.png (registered on the eyes)
   and sit on the TRELLIS front surface. Tips flick outward the way the sheet's do.
3. Cap. A coarse shell under the clumps, inside the hairline, so no scalp shows between clumps.
4. Cowlick. A separate mesh, Student_HairTuft, swept along the hair_tuft.01 -> hair_tuft.02 chain
   axis so the existing spring bones can drive it. The rest of the hair is rigid on the head bone.
5. Colour. One small texture: near-black with warm brown highlight streaks along each clump.
   The scalp paint in a copy of the 4A skin texture is redone to follow the new hair. The 4A face
   atlas copy gets his right brow, mirrored from his left one (the 4A cut lost it under the fringe).
Frame: x = his left, y = back, z = up, normalised (original model 1.0 tall), like stage 3 and 4A.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import scipy.ndimage as nd
import trimesh
from PIL import Image
from scipy.interpolate import RegularGridInterpolator

ROOT = Path(__file__).resolve().parents[2]
S3 = ROOT / "Art" / "Blockout" / "stage3"
S4A = ROOT / "Art" / "Blockout" / "stage4a"
OUT = ROOT / "Art" / "Blockout" / "stage4b"

# ---- parameters ---------------------------------------------------------------------------
RINGS = 8                  # rings per clump (plus the tip apex)
CAP_N = 9                  # cap template resolution (quads per cube-face edge)
CAP_FRAC = 0.70            # cap radius = skull + this fraction of the hair thickness (the round mass)
T_FRONT_MAX = 0.04         # front thickness cap: flicks and swooshes are clumps, not envelope
T_TOP, T_BACK, T_NAPE = 0.030, 0.026, 0.010   # designed shell thickness (normalised units)
SKIN = (236, 162, 112)
HAIR_DARK = (24, 17, 14)   # near-black
HAIR_HI = (104, 64, 40)    # warm brown highlight
stats: dict = {}

c = np.load(S3 / "stage3_cache.npz")
P0, F, lab, keep = c["P0"], c["F"], c["lab"], c["keep_face"]
chin, eyes, c_new, S1 = (float(c[k]) for k in ("chin", "eyes", "c_new", "S1"))
st4 = json.loads((S4A / "stats.json").read_text(encoding="utf-8"))
C = np.array(st4["head_centre"])
OUT.mkdir(parents=True, exist_ok=True)


def to_game(p: np.ndarray) -> np.ndarray:
    q = p.copy()
    q[:, 2] = q[:, 2] - chin + c_new
    q *= S1
    return np.stack([q[:, 0], q[:, 2], -q[:, 1]], 1)


def to_norm(g: np.ndarray) -> np.ndarray:
    g = np.asarray(g, dtype=np.float64)
    return np.stack([g[:, 0] / S1, -g[:, 2] / S1, g[:, 1] / S1 + chin - c_new], 1)


def smoothstep(e0: float, e1: float, x):
    t = np.clip((np.asarray(x, dtype=np.float64) - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def unit(v: np.ndarray) -> np.ndarray:
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


src = trimesh.load(S4A / "student_head_poc.glb")
skin_g = src.geometry["Student_HeadSkin"]
skin = trimesh.Trimesh(to_norm(skin_g.vertices), np.asarray(skin_g.faces), process=False)
hair_f = keep & (lab == 1) & (P0[F].mean(1)[:, 2] > chin - 0.10)
trellis_hair = trimesh.Trimesh(P0, F[hair_f], process=False)
ray_skin = trimesh.ray.ray_triangle.RayMeshIntersector(skin)
ray_hair = trimesh.ray.ray_triangle.RayMeshIntersector(trellis_hair)

# ---------------------------------------------------------------------------- 1. envelope
NT, NP = 181, 91
th = np.radians(np.linspace(-180, 180, NT))
ph = np.radians(np.linspace(-90, 90, NP))
TH, PH = np.meshgrid(th, ph, indexing="ij")


def dir_of(t, p) -> np.ndarray:
    return np.stack([np.cos(p) * np.sin(t), -np.cos(p) * np.cos(t), np.sin(p)], -1)


def ang_of(d: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    return np.arctan2(d[..., 0], -d[..., 1]), np.arcsin(np.clip(d[..., 2], -1, 1))


G = dir_of(TH, PH).reshape(-1, 3)
CACHE = OUT / "envelope_cache.npz"          # ray casts only depend on the read-only inputs
if CACHE.exists():
    ec = np.load(CACHE)
    r_skull, r_tr = ec["r_skull"], ec["r_tr"]
else:
    orig = np.repeat(C[None], len(G), 0)
    loc, ri, _ = ray_skin.intersects_location(orig, G, multiple_hits=False)
    r_skull = np.full(len(G), np.nan)
    r_skull[ri] = np.linalg.norm(loc - C, axis=1)
    r_skull = r_skull.reshape(NT, NP)
    r_skull = np.where(np.isfinite(r_skull), r_skull, np.nanmedian(r_skull))
    loc, ri, _ = ray_hair.intersects_location(orig, G, multiple_hits=True)
    dist = np.linalg.norm(loc - C, axis=1)
    ok = dist < 0.3
    r_tr = np.full(len(G), -np.inf)
    np.maximum.at(r_tr, ri[ok], dist[ok])
    r_tr = r_tr.reshape(NT, NP)
    np.savez_compressed(CACHE, r_skull=r_skull, r_tr=r_tr)
has = np.isfinite(r_tr)
t_tr = np.where(has, r_tr - r_skull, 0.0)
# low-pass the TRELLIS thickness (drops single clumps and the cowlick spike, keeps the mass)
t_tr = nd.median_filter(t_tr, size=7, mode="wrap")
w_ = nd.gaussian_filter(has.astype(float), 3, mode="wrap")
t_tr = nd.gaussian_filter(t_tr * has, 3, mode="wrap") / np.maximum(w_, 1e-3)
t_tr = np.clip(t_tr, 0.008, T_FRONT_MAX)
z_s = C[2] + r_skull * np.sin(PH)
t_des = T_NAPE + (T_BACK - T_NAPE) * smoothstep(0.68, 0.80, z_s) + (T_TOP - T_BACK) * smoothstep(0.86, 0.95, z_s)
dy = dir_of(TH, PH)[..., 1]
w_front = smoothstep(0.2, -0.25, dy)          # 1 in front (TRELLIS shape), 0 at the back (designed)
t_hair = w_front * t_tr + (1 - w_front) * t_des
stats["envelope"] = {"skull_back_y": round(float(C[1] + r_skull[np.argmin(np.abs(th - math.pi)), NP // 2]), 4)}

i_skull = RegularGridInterpolator((th, ph), r_skull)
i_thick = RegularGridInterpolator((th, ph), t_hair)


def R_skull(d: np.ndarray) -> np.ndarray:
    t, p = ang_of(d)
    return i_skull(np.stack([t, p], -1))


def T_hair(d: np.ndarray) -> np.ndarray:
    t, p = ang_of(d)
    return i_thick(np.stack([t, p], -1))


def on_skull(theta_deg: float, z: float) -> np.ndarray:
    """Direction from C to the skull point at azimuth theta (0 front, +90 his left, 180 back) and height z."""
    t = math.radians(((theta_deg + 180) % 360) - 180)
    pp = np.radians(np.linspace(-85, 89, 400))
    d = dir_of(np.full_like(pp, t), pp)
    zz = C[2] + R_skull(d) * np.sin(pp)
    return dir_of(t, float(np.interp(z, zz, pp)))


# ---------------------------------------------------------------------------- 2. front.png registration
ref = np.asarray(Image.open(ROOT / "Art" / "Reference" / "schoolboy_gen" / "front.png").convert("RGBA")).astype(float)
rgb = ref[..., :3]
mx, mn = rgb.max(-1), rgb.min(-1)
box = np.zeros(ref.shape[:2], bool)
box[300:480, 330:700] = True
white = box & (mn > 215) & ((mx - mn) / np.maximum(mx, 1) < 0.1)
img_eyes = []
for lo_, hi_ in ((330, 510), (510, 700)):
    m_ = white.copy()
    m_[:, :lo_] = False
    m_[:, hi_:] = False
    ys, xs = np.where(m_)
    img_eyes.append(((xs.min() + xs.max()) / 2, (ys.min() + ys.max()) / 2))
img_eyes = np.array(img_eyes)
eye_v = np.unique(F[keep & (lab == 6)])
mod_eyes = np.array([P0[eye_v][P0[eye_v, 0] < 0][:, [0, 2]].mean(0), P0[eye_v][P0[eye_v, 0] > 0][:, [0, 2]].mean(0)])
s_px = (img_eyes[1, 0] - img_eyes[0, 0]) / (mod_eyes[1, 0] - mod_eyes[0, 0])
ox = img_eyes[:, 0].mean() - s_px * mod_eyes[:, 0].mean()


def front_point(x: float, z: float, h: float) -> np.ndarray:
    """Model point behind front.png position (x, z): the TRELLIS hair's front surface there, moved
    back by half the clump thickness so the clump's front face lies on it."""
    for rad in (0.0, 0.006, 0.012, 0.02, 0.03):
        offs = [(0.0, 0.0)] if rad == 0 else [(rad * math.cos(a), rad * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)]
        o = np.array([[x + dx, -0.5, z + dz] for dx, dz in offs])
        loc_, ri_, _ = ray_hair.intersects_location(o, np.tile([0.0, 1.0, 0.0], (len(o), 1)), multiple_hits=False)
        if len(loc_):
            return np.array([x, float(loc_[:, 1].min()) + h / 2, z])
    raise ValueError(f"no hair behind {x}, {z}")


# ---------------------------------------------------------------------------- 3. clump sweeps
# cross-section (across u, height v in [0, 1] of the clump thickness): a lens, flat underneath
SEC_U = np.array([-1.0, -0.62, 0.0, 0.62, 1.0, 0.0])
SEC_V = np.array([0.30, 0.82, 1.0, 0.82, 0.30, 0.0])
SEC_TEX = np.array([0.0, 0.22, 0.5, 0.78, 1.0, 0.5])


def bezier(ctrl: np.ndarray, s: np.ndarray) -> np.ndarray:
    n = len(ctrl) - 1
    out = np.zeros((len(s), ctrl.shape[1]))
    for k in range(n + 1):
        out += math.comb(n, k) * ((1 - s) ** (n - k) * s ** k)[:, None] * ctrl[k]
    return out


def sweep(centre: np.ndarray, normal: np.ndarray, width: np.ndarray, height: np.ndarray, tip: np.ndarray):
    """Closed lens-section tube: rings along `centre` (bottom of the section), apex at `tip`."""
    tang = np.gradient(centre, axis=0)
    tang = unit(tang)
    nrm = unit(normal - (normal * tang).sum(1, keepdims=True) * tang)
    bin_ = unit(np.cross(tang, nrm))
    V, UVs = [], []
    for i in range(len(centre)):
        for u, v, tu in zip(SEC_U, SEC_V, SEC_TEX):
            V.append(centre[i] + bin_[i] * u * width[i] + nrm[i] * v * height[i])
            UVs.append((tu, i / len(centre)))
    V.append(tip)
    UVs.append((0.5, 1.0))
    k = len(SEC_U)
    Fq = []
    for i in range(len(centre) - 1):
        for j in range(k):
            a, b = i * k + j, i * k + (j + 1) % k
            c_, d_ = a + k, b + k
            Fq += [[a, b, d_], [a, d_, c_]]
    apex = len(V) - 1
    last = (len(centre) - 1) * k
    Fq += [[last + j, last + (j + 1) % k, apex] for j in range(k)]
    Fq += [[0, (j + 1) % k, j] for j in range(1, k - 1)]          # root cap (fan)
    return np.array(V), np.array(Fq), np.array(UVs)


def width_profile(s: np.ndarray, root: float = 0.7) -> np.ndarray:
    """Broad clump: full width from a quarter of the way to 60%, then a rounded (elliptical) end."""
    end = np.sqrt(np.clip(1 - (np.clip(s - 0.6, 0, None) / 0.4) ** 2, 0, 1))
    return (root + (1 - root) * smoothstep(0.0, 0.25, s)) * end + 0.02


def shell_clump(dirs_ctrl: list[np.ndarray], W: float, layer: float = 0.0, flick: float = 0.006,
                curl: tuple[float, float, float] = (0, 0, 0), thick: float = 1.0):
    """Clump lying on the hair shell: path through control directions (spherical Bezier)."""
    s = np.linspace(0, 1, RINGS + 1)
    d = unit(bezier(np.array(dirs_ctrl), s))
    rs, th_ = R_skull(d), T_hair(d) * thick
    g = (0.5 + 0.5 * smoothstep(0.0, 0.25, s)) * (1 - 0.35 * smoothstep(0.6, 1.0, s))
    bottom = rs - 0.004
    top = rs + th_ + layer
    h = (top - bottom) * g
    fl = flick * smoothstep(0.5, 1.0, s) ** 2
    centre = C + d * (bottom + fl)[:, None] + np.array(curl)[None] * (smoothstep(0.55, 1.0, s) ** 2)[:, None]
    # outer, thinner part of the clump rides higher so it overlaps the clumps below it
    centre += d * ((top - bottom) * (1 - g) * 0.3)[:, None]
    w = W * width_profile(s)
    tipp = centre[-1] + d[-1] * h[-1] * 0.4
    return sweep(centre[:-1], d[:-1], w[:-1], h[:-1], tipp)


def point_clump(pts: list[np.ndarray], W: float, H: float, root: float = 0.7):
    """Clump along a 3D Bezier (fringe, cowlick): points are the middle of the section."""
    s = np.linspace(0, 1, RINGS + 1)
    p = bezier(np.array(pts), s)
    d = unit(p - C)
    # never dig under the skull: keep the section's middle at least 0.4 H above it
    r = np.linalg.norm(p - C, axis=1)
    p = C + d * np.maximum(r, R_skull(d) + 0.4 * H)[:, None]
    g = (0.5 + 0.5 * smoothstep(0.0, 0.25, s)) * (1 - 0.35 * smoothstep(0.6, 1.0, s))
    h = H * g
    nrm = d
    centre = p - nrm * (h / 2)[:, None]
    w = W * width_profile(s, root)
    return sweep(centre[:-1], nrm[:-1], w[:-1], h[:-1], p[-1])


clumps: list[tuple[str, tuple]] = []
whorl = on_skull(165, 0.925)
# back, layer 0: long clumps from the whorl to the hairline (nape tips at about chin height)
for name, t_tip, z_tip, swirl, W in (("back_c", 180, 0.684, 8, 0.072), ("back_l1", 157, 0.69, 10, 0.070),
                                     ("back_r1", -157, 0.69, 6, 0.070), ("back_l2", 134, 0.703, 12, 0.068),
                                     ("back_r2", -134, 0.703, 4, 0.068), ("back_l3", 112, 0.724, 12, 0.062),
                                     ("back_r3", -112, 0.724, 2, 0.062)):
    mid = on_skull(t_tip + swirl, 0.835)
    clumps.append((name, shell_clump([whorl, mid, on_skull(t_tip, z_tip)], W, 0.0, flick=0.003)))
# back, layer 1: shorter clumps on top, overlapping like shingles (the sheet's "heart" pair in the middle)
for name, t_tip, z_tip, swirl, W in (("mid_heart_l", 172, 0.775, 10, 0.070), ("mid_heart_r", -170, 0.775, -2, 0.070),
                                     ("mid_l", 142, 0.79, 12, 0.066), ("mid_r", -140, 0.79, 4, 0.066),
                                     ("mid_l2", 120, 0.815, 10, 0.060), ("mid_r2", -118, 0.815, 2, 0.060)):
    mid = on_skull(t_tip + swirl, 0.87)
    clumps.append((name, shell_clump([whorl, mid, on_skull(t_tip, z_tip)], W, 0.006, flick=0.005)))
# side flicks at ear-top level, curling out (the sheet's back and side views)
for name, sg in (("flick_l", 1), ("flick_r", -1)):
    clumps.append((name, shell_clump([on_skull(sg * 135, 0.92), on_skull(sg * 112, 0.88), on_skull(sg * 100, 0.83)],
                                     0.050, 0.008, flick=0.016, curl=(sg * 0.006, 0.0, 0.012))))
# crown sides: from the whorl over the top toward the temples (under the fringe clumps)
for name, sg in (("crown_l", 1), ("crown_r", -1)):
    clumps.append((name, shell_clump([whorl, on_skull(sg * 100, 0.93), on_skull(sg * 72, 0.86)], 0.075, 0.0, flick=0.003)))
clumps.append(("crown_top", shell_clump([whorl, on_skull(60, 0.95), on_skull(10, 0.915)], 0.080, 0.0, flick=0.0)))

# fringe: curves read off front.png (model x, z), sitting on the TRELLIS front surface. The middle
# lock now ends at z 0.85, above the brow (it hung to 0.83 over his right brow in the sheet).
top_root = lambda t: C + on_skull(t, 0.948) * (R_skull(on_skull(t, 0.948)) + 0.02)  # noqa: E731
for name, root_t, mid_xz, tip_xz, W, H, curl in (
        ("fringe_swoosh_r", -20, (-0.115, 0.925), (-0.180, 0.885), 0.066, 0.032, (0.0, 0.0, 0.016)),
        ("fringe_mid", 5, (-0.012, 0.915), (-0.045, 0.852), 0.060, 0.032, (0, 0, 0)),
        ("fringe_front_l", 30, (0.045, 0.925), (0.035, 0.868), 0.056, 0.030, (0, 0, 0)),
        ("fringe_swoosh_l", 45, (0.12, 0.905), (0.175, 0.846), 0.064, 0.032, (0.0, 0.0, 0.010)),
        ("temple_l", 60, (0.135, 0.865), (0.155, 0.797), 0.050, 0.028, (0, 0, 0)),
        ("temple_r", -55, (-0.145, 0.865), (-0.168, 0.802), 0.050, 0.028, (0, 0, 0)),
        ("top_flick_r", -10, (-0.07, 0.972), (-0.120, 0.958), 0.050, 0.026, (0.0, 0.0, 0.006))):
    mid = front_point(*mid_xz, H)
    tip = front_point(*tip_xz, H) + np.array(curl)
    clumps.append((name, point_clump([top_root(root_t), mid, tip], W, H)))
# sideburns in front of the ears (ears stay clear)
for name, sg in (("sideburn_l", 1), ("sideburn_r", -1)):
    a = C + on_skull(sg * 68, 0.875) * (R_skull(on_skull(sg * 68, 0.875)) + 0.012)
    b = C + on_skull(sg * 74, 0.81) * (R_skull(on_skull(sg * 74, 0.81)) + 0.010)
    e = C + on_skull(sg * 75, 0.758) * (R_skull(on_skull(sg * 75, 0.758)) + 0.006)
    clumps.append((name, point_clump([a, b, e], 0.036, 0.016)))

# ---------------------------------------------------------------------------- 4. cap
def quad_sphere(n: int) -> tuple[np.ndarray, np.ndarray]:
    verts, quads, index = [], [], {}
    g = np.linspace(-1, 1, n + 1)
    for axis in range(3):
        for sign in (-1, 1):
            ids = np.zeros((n + 1, n + 1), int)
            for a_i, a in enumerate(g):
                for b_i, b in enumerate(g):
                    p = [0.0, 0.0, 0.0]
                    p[axis], p[(axis + 1) % 3], p[(axis + 2) % 3] = sign, a, b
                    key = tuple(np.round(p, 6))
                    if key not in index:
                        index[key] = len(verts)
                        verts.append(p)
                    ids[a_i, b_i] = index[key]
            for a_i in range(n):
                for b_i in range(n):
                    q = [ids[a_i, b_i], ids[a_i + 1, b_i], ids[a_i + 1, b_i + 1], ids[a_i, b_i + 1]]
                    quads.append(q if sign > 0 else q[::-1])
    return unit(np.array(verts, dtype=float)), np.array(quads)


def hairline_z(theta_deg: np.ndarray) -> np.ndarray:
    """Skull height of the hairline by azimuth (|theta|: 0 front .. 180 back), from the sheet."""
    a = np.abs(theta_deg)
    return np.interp(a, [0, 40, 62, 80, 95, 112, 140, 180], [0.885, 0.87, 0.86, 0.85, 0.815, 0.76, 0.72, 0.70])


cd, cq = quad_sphere(CAP_N)
qn = np.cross(cd[cq[:, 1]] - cd[cq[:, 0]], cd[cq[:, 2]] - cd[cq[:, 0]])
flip = (qn * cd[cq].mean(1)).sum(1) < 0
cq[flip] = cq[flip][:, ::-1]
c_t, _ = ang_of(cd)
c_r = R_skull(cd)
c_z = C[2] + c_r * cd[:, 2]
inside = c_z > hairline_z(np.degrees(c_t)) + 0.02
cq = cq[inside[cq].all(1)]
used = np.unique(cq)
remap = -np.ones(len(cd), int)
remap[used] = np.arange(len(used))
cap_v = C + cd[used] * (c_r[used] + CAP_FRAC * T_hair(cd[used]))[:, None]
cap_f = np.vstack([remap[cq][:, [0, 1, 2]], remap[cq][:, [0, 2, 3]]])

# ---------------------------------------------------------------------------- 5. texture
TEX = 256
uu, vv = np.meshgrid(np.linspace(0, 1, TEX), np.linspace(0, 1, TEX))   # vv: along the clump (root 0)
rng = np.random.default_rng(11)
streak = nd.gaussian_filter(rng.normal(0, 1, TEX), 6)
streak = (streak - streak.min()) / (np.ptp(streak) + 1e-9)
across = np.exp(-((uu - 0.5) / 0.32) ** 2) * (0.55 + 0.45 * streak[None, :])
along = np.exp(-((vv - 0.42) / 0.2) ** 2)
hi = np.clip(across * along * 0.62, 0, 1)
tex = np.array(HAIR_DARK)[None, None] * (1 - hi[..., None]) + np.array(HAIR_HI)[None, None] * hi[..., None]
tex[:6, :] = HAIR_DARK                                   # v ~ 0 strip (cap uses it): plain dark
hair_tex = Image.fromarray(np.flipud(tex).round().clip(0, 255).astype(np.uint8))   # glTF v=0 is the bottom row
hair_tex.save(OUT / "hair_texture.png")

# ---------------------------------------------------------------------------- 6. assemble
def pbr(name: str, tex_img: Image.Image) -> trimesh.visual.material.PBRMaterial:
    return trimesh.visual.material.PBRMaterial(name=name, baseColorTexture=tex_img, metallicFactor=0.0,
                                               roughnessFactor=0.75)


def topo(m: trimesh.Trimesh) -> dict:
    ed = np.sort(m.edges, 1)
    _, cnt = np.unique(ed, axis=0, return_counts=True)
    return {"triangles": int(len(m.faces)), "vertices": int(len(m.vertices)),
            "boundary_edges": int((cnt == 1).sum()), "non_manifold_edges": int((cnt > 2).sum())}


parts_v, parts_f, parts_uv, parts_n = [], [], [], []
per_clump = {}
off = 0
for name, (V, Fc, UVc) in clumps:
    m = trimesh.Trimesh(V, Fc, process=False)
    if m.volume < 0:
        Fc = Fc[:, ::-1]
        m = trimesh.Trimesh(V, Fc, process=False)
    per_clump[name] = {**topo(m), "watertight": bool(m.is_watertight)}
    parts_v.append(V)
    parts_f.append(Fc + off)
    parts_uv.append(UVc)
    parts_n.append(m.vertex_normals)
    off += len(V)
capm = trimesh.Trimesh(cap_v, cap_f, process=False)
if (capm.face_normals * (capm.triangles_center - C)).sum(1).mean() < 0:
    cap_f = cap_f[:, ::-1]
    capm = trimesh.Trimesh(cap_v, cap_f, process=False)
parts_v.append(cap_v)
parts_f.append(cap_f + off)
parts_uv.append(np.tile([0.5, 0.005], (len(cap_v), 1)))
parts_n.append(capm.vertex_normals)
hv_ = np.vstack(parts_v)
hn_ = np.vstack(parts_n)
hair_mesh = trimesh.Trimesh(to_game(hv_), np.vstack(parts_f),
                            vertex_normals=np.stack([hn_[:, 0], hn_[:, 2], -hn_[:, 1]], 1),
                            visual=trimesh.visual.TextureVisuals(uv=np.vstack(parts_uv), material=pbr("Char_Hair", hair_tex)),
                            process=False)

# cowlick: separate mesh on the hair_tuft chain. Root buried in the crown clumps, rising and curling
# forward toward his right (sheet front and side views), small.
cw_root = C + on_skull(175, 0.948) * (R_skull(on_skull(175, 0.948)) + 0.016)
cw_pts = [cw_root, cw_root + np.array([0.004, -0.004, 0.040]), cw_root + np.array([-0.030, -0.030, 0.062]),
          cw_root + np.array([-0.062, -0.050, 0.052])]
cV, cF, cUV = point_clump(cw_pts, 0.024, 0.016, root=0.8)
cm = trimesh.Trimesh(cV, cF, process=False)
if cm.volume < 0:
    cF = cF[:, ::-1]
    cm = trimesh.Trimesh(cV, cF, process=False)
tuft_mesh = trimesh.Trimesh(to_game(cV), cF, vertex_normals=np.stack([cm.vertex_normals[:, 0], cm.vertex_normals[:, 2], -cm.vertex_normals[:, 1]], 1),
                            visual=trimesh.visual.TextureVisuals(uv=cUV, material=pbr("Char_Hair", hair_tex)), process=False)
chain = bezier(np.array(cw_pts), np.array([0.0, 0.5, 1.0]))
stats["cowlick_chain_game_m"] = {"hair_tuft.01_head": np.round(to_game(chain[:1])[0], 4).tolist(),
                                 "hair_tuft.01_tail = hair_tuft.02_head": np.round(to_game(chain[1:2])[0], 4).tolist(),
                                 "hair_tuft.02_tail": np.round(to_game(chain[2:3])[0], 4).tolist()}

# skin texture copy: scalp paint redone for the new hair
skin_img = np.asarray(skin_g.visual.material.baseColorTexture.convert("RGB")).astype(np.float64)
old_scalp = np.array(st4["scalp_rgb"], dtype=float)
sk_col = np.array(SKIN, dtype=float)
a_old = np.clip(((skin_img - sk_col) @ (old_scalp - sk_col)) / ((old_scalp - sk_col) @ (old_scalp - sk_col)), 0, 1)
clean = skin_img.copy()
clean[a_old > 0.02] = sk_col                        # thanaka sits far below any hair
# coverage per skin vertex: a ray along the normal meets the new hair (or cap) within 5 cm
all_hair = trimesh.Trimesh(hv_, np.vstack(parts_f), process=False)
hray = trimesh.ray.ray_triangle.RayMeshIntersector(all_hair)
sv_ = skin.vertices
weld_key = np.round(sv_, 6)
_, wid, winv = np.unique(weld_key, axis=0, return_index=True, return_inverse=True)
winv = winv.ravel()
wpos = sv_[wid]
wn = np.zeros_like(wpos)
np.add.at(wn, winv, skin.vertex_normals)
wn = unit(wn)
hl_, hr_, _ = hray.intersects_location(wpos + wn * 0.001, wn, multiple_hits=False)
cov_w = np.zeros(len(wpos))
cov_w[hr_[np.linalg.norm(hl_ - wpos[hr_], axis=1) < 0.05]] = 1.0
wt, _ = ang_of(unit(wpos - C))
front_face = (wpos[:, 1] < C[1] - 0.05) & (np.abs(wpos[:, 0]) < 0.085) & (wpos[:, 2] < 0.86)
cov_w[front_face | (wpos[:, 2] < hairline_z(np.degrees(wt)) - 0.03)] = 0.0
# smooth on the welded graph so the painted edge is a curve, not quad steps
we = np.unique(np.sort(np.vstack([winv[skin.faces][:, [0, 1]], winv[skin.faces][:, [1, 2]], winv[skin.faces][:, [2, 0]]]), 1), axis=0)
nb = np.zeros(len(wpos))
np.add.at(nb, we[:, 0], 1)
np.add.at(nb, we[:, 1], 1)
for _ in range(4):
    acc = np.zeros(len(wpos))
    np.add.at(acc, we[:, 0], cov_w[we[:, 1]])
    np.add.at(acc, we[:, 1], cov_w[we[:, 0]])
    cov_w = 0.5 * cov_w + 0.5 * acc / np.maximum(nb, 1)
SKT = clean.shape[0]
cov = np.zeros((SKT, SKT))
cnt_ = np.zeros((SKT, SKT))
uv_s = np.asarray(skin_g.visual.uv)
for f_ in skin.faces:
    vals = cov_w[winv[f_]]
    if vals.max() < 0.05:
        continue
    pxy = np.stack([uv_s[f_, 0] * SKT, (1 - uv_s[f_, 1]) * SKT], 1)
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
new_skin = clean * (1 - hair_a[..., None]) + np.array(HAIR_DARK)[None, None] * hair_a[..., None]
skin_tex = Image.fromarray(new_skin.round().clip(0, 255).astype(np.uint8))
skin_tex.save(OUT / "head_skin_texture.png")
stats["scalp_paint_px"] = int((hair_a > 0.5).sum())

# face atlas copy: his right brow mirrored from his left one about the face centre (model x = 0)
ov_g = src.geometry["Student_FaceOverlay"]
atlas = np.asarray(ov_g.visual.material.baseColorTexture.convert("RGBA")).copy()
rect = st4["overlay_source_rect_px"]
cx_cell = (ox - rect[0]) / (rect[2] - rect[0]) * 512
cell = atlas[:512, :512].astype(np.float64)
a_ = cell[..., 3]
brow_rows = slice(0, 120)
right_half = np.zeros_like(a_, dtype=bool)
right_half[brow_rows, int(round(cx_cell)) + 20:] = True
brow = right_half & (a_ > 8) & (cell[..., :3].max(-1) < 120)
lbl, n_ = nd.label(brow)
if n_:
    sizes = nd.sum(brow, lbl, range(1, n_ + 1))
    brow = lbl == (1 + int(np.argmax(sizes)))
    brow = nd.binary_dilation(brow, iterations=2) & (a_ > 8)
    ys, xs = np.where(brow)
    xm = np.round(2 * cx_cell - xs).astype(int)
    okm = (xm >= 0) & (xm < 512)
    tgt = cell[ys[okm], xm[okm]]
    srcp = cell[ys[okm], xs[okm]]
    take = srcp[:, 3] > tgt[:, 3]
    cell[ys[okm][take], xm[okm][take]] = srcp[take]
    stats["brow_mirrored_px"] = int(take.sum())
atlas[:512, :512] = cell.round().clip(0, 255).astype(np.uint8)
atlas_img = Image.fromarray(atlas, "RGBA")
atlas_img.save(OUT / "face_atlas_4x4_cell0.png")
atlas_img.crop((0, 0, 512, 512)).save(OUT / "face_cell0_happy.png")

scene = trimesh.Scene()
for n_, g_ in src.geometry.items():
    if n_ == "Student_Hair":
        continue
    g_ = trimesh.Trimesh(np.asarray(g_.vertices), np.asarray(g_.faces), vertex_normals=np.asarray(g_.vertex_normals),
                         visual=g_.visual.copy(), process=False)
    if n_ == "Student_HeadSkin":
        g_.visual.material.baseColorTexture = skin_tex
    if n_ == "Student_FaceOverlay":
        g_.visual.material.baseColorTexture = atlas_img
    scene.add_geometry(g_, geom_name=n_)
scene.add_geometry(hair_mesh, geom_name="Student_Hair")
scene.add_geometry(tuft_mesh, geom_name="Student_HairTuft")
scene.export(OUT / "student_hair_poc.glb")
head_scene = trimesh.Scene()
for n_ in scene.geometry:
    if n_ != "Student_Body":
        head_scene.add_geometry(scene.geometry[n_], geom_name=n_)
head_scene.export(OUT / "head_only_poc.glb")

# ---------------------------------------------------------------------------- stats
clump_tris = sum(v["triangles"] for v in per_clump.values())
stats["hair"] = {**topo(hair_mesh), "clumps": len(clumps), "clump_triangles": clump_tris,
                 "cap_triangles": int(len(cap_f)), "all_clumps_watertight": all(v["watertight"] for v in per_clump.values())}
stats["cap"] = topo(capm)
stats["cowlick"] = {**topo(tuft_mesh), "watertight": bool(cm.is_watertight)}
stats["hair_plus_cowlick_triangles"] = int(len(hair_mesh.faces) + len(tuft_mesh.faces))
stats["stage4a_hair_triangles"] = st4["hair"]["triangles"]
hn = to_norm(hair_mesh.vertices)
stats["hair_extent_norm"] = {"min": np.round(hn.min(0), 4).tolist(), "max": np.round(hn.max(0), 4).tolist()}
stats["per_clump"] = per_clump
(OUT / "stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
print(json.dumps({k: v for k, v in stats.items() if k != "per_clump"}, indent=1))
