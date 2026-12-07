"""Stage 6: production body and clothing retopology. Isolated from production.

    uv run --no-project --python 3.12 --with numpy --with scipy --with trimesh --with embreex \
        --with pymeshlab --with networkx --with rtree --with pillow --with shapely \
        python Art/Scripts/stage6_body.py fit

Reads the approved Stage 5 file (stage5/student_stage5.glb: its Student_Body is the generated TRELLIS
body, 145k triangles) and writes Art/Blockout/stage6/. Nothing else is read or written.

fit: builds a designed quad template for the deforming parts and wraps it onto the approved surface.
  * Student_Body: one connected mesh: torso with set-in arm holes, short sleeves with a rolled cuff,
    arms, hands with four simplified fingers and a thumb, pelvis split into two legs, feet. Loops are
    placed on purpose: 3 around each elbow, knee and wrist, 2 around the finger joints, the shoulder
    seam ring, the crotch split. Each template vertex has a core point and an outward direction; it
    is moved along that ray onto the approved surface (multi-hit ray cast, outward-facing hits only,
    with a rule per part: torso = innermost surface, so the collar and longyi stay separate; sleeve =
    outermost; skin = innermost). Parts that do not exist in the generated mesh (legs and pelvis
    under the longyi, hand) are designed from measurements and kept inside the longyi.
  * Student_Longyi: a 48-column tube with a turned-in hem and a tucked waistband, rows dense at the
    waistband folds and the knee band (hitch fold), analytic cylindrical UVs (a tileable check can
    replace the transferred texture later). The knot is a separate rigid shell.
  * Rigid parts (collar, knot, flip-flops) are cut from the generated mesh and decimated.
Frame: normalised (x = his left, y = back, z = up); GLBs are in game metres (stage 4D to_game).
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import trimesh
from trimesh.ray.ray_pyembree import RayMeshIntersector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from glb_tools import _split, read  # noqa: E402
from stage4d_hair import corner_normals, split_vertices, to_game, unit  # noqa: E402
from stage5_head import _img_of, n_game, weld, write_glb  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
SRC5 = ROOT / "Art" / "Blockout" / "stage5" / "student_stage5.glb"
OUT = ROOT / "Art" / "Blockout" / "stage6"
OUT.mkdir(parents=True, exist_ok=True)

# ---- template parameters (normalised units; x1418 = game mm) -------------------------------------
N_TORSO = 24
TORSO_Z = [0.395, 0.412, 0.4445, 0.447, 0.462, 0.479, 0.496, 0.515, 0.534, 0.553, 0.572, 0.588, 0.603, 0.617,
           0.629, 0.640, 0.650, 0.659]
HOLE_ROWS = (6, 10)            # arm hole: rows 0.496 .. 0.572 (armpit .. shoulder top)
HOLE_COLS = (4, 8)             # 60 .. 120 degrees (his left); mirrored for the right
UNDER_LONGYI_ROWS = 3          # rows 0..2 are pelvis under the longyi
HEAD_ROWS = 2                  # last two rows follow the stage 5 neck (seam fix)
N_ARM = 16
N_LEG = 14
N_LONGYI = 48
LONGYI_Z = [0.452, 0.446, 0.440, 0.434, 0.428, 0.422, 0.416, 0.410, 0.404, 0.398, 0.391, 0.384, 0.376, 0.369,
            0.352, 0.333, 0.312, 0.290, 0.268, 0.252, 0.238, 0.222, 0.204, 0.186, 0.171, 0.160, 0.153]
LONGYI_AXIS_Y = -0.012
KNOT_Z = (0.355, 0.455)
WAIST_VISIBLE_Z = 0.4355          # longyi rows above this are under the shirt hem (measured, back and sides)
INSIDE_MARGIN = 0.006           # hidden skin stays at least this far inside the longyi
LEG_Z = [0.372, 0.352, 0.330, 0.308, 0.286, 0.266, 0.252, 0.238, 0.224, 0.206, 0.188, 0.172, 0.158, 0.144,
         0.130, 0.117]
LEG_R = [0.050, 0.049, 0.047, 0.044, 0.041, 0.038, 0.037, 0.0365, 0.036, 0.036, 0.035, 0.034, 0.033, 0.032,
         0.031, 0.030]
HIP, KNEE, ANKLE = (0.056, -0.010, 0.388), (0.063, -0.004, 0.252), (0.071, 0.008, 0.112)


# ---- target -----------------------------------------------------------------------------------------
SKIN, SHIRT, LONGYI_D, LONGYI_L, NAVY = range(5)
CLASS_RGB = np.array([(236, 162, 112), (246, 240, 228), (36, 84, 46), (102, 148, 62), (40, 50, 90)], float)


class Caster:
    def __init__(self, V: np.ndarray, F: np.ndarray, lab: np.ndarray | None = None):
        self.m = trimesh.Trimesh(V, F, process=False)
        self.R = RayMeshIntersector(self.m)
        self.fn = self.m.face_normals
        self.lab = lab if lab is not None else np.zeros(len(F), int)

    def pick(self, O: np.ndarray, D: np.ndarray, rule: str, lo: np.ndarray, hi: np.ndarray,
             rexp: np.ndarray | None = None, exclude: tuple = ()) -> tuple[np.ndarray, np.ndarray]:
        """Distance along each ray to the chosen outward-facing hit in [lo, hi] (nan if none) + its label."""
        out = np.full(len(O), np.nan)
        lab = np.full(len(O), -1)
        if len(O) == 0:
            return out, lab
        loc, ri, ti = self.R.intersects_location(O, D, multiple_hits=True)
        if len(loc) == 0:
            return out, lab
        r = ((loc - O[ri]) * D[ri]).sum(1)
        fd = (self.fn[ti] * D[ri]).sum(1)
        ok = (fd > 0.05) & (r >= lo[ri]) & (r <= hi[ri]) & ~np.isin(self.lab[ti], exclude)
        ri, r, ti = ri[ok], r[ok], ti[ok]
        key = {"inner": r, "outer": -r, "nearest": np.abs(r - (rexp[ri] if rexp is not None else 0))}[rule]
        order = np.lexsort((key, ri))
        ri, r, ti = ri[order], r[order], ti[order]
        first = np.r_[True, ri[1:] != ri[:-1]]
        out[ri[first]] = r[first]
        lab[ri[first]] = self.lab[ti[first]]
        return out, lab


def load_target() -> dict:
    import io

    from PIL import Image
    G = read(SRC5)
    b = G["Student_Body"][0]
    f = b["indices"].reshape(-1, 3)
    V, F = weld(b["POSITION"].astype(np.float64), f)
    UV = b["TEXCOORD_0"].astype(np.float64)[f]
    img = np.asarray(Image.open(io.BytesIO(_img_of(SRC5, "Student_Body"))).convert("RGB")).astype(float)
    uvc = UV.mean(1)
    px = np.clip((uvc[:, 0] % 1) * img.shape[1], 0, img.shape[1] - 1).astype(int)
    py = np.clip((uvc[:, 1] % 1) * img.shape[0], 0, img.shape[0] - 1).astype(int)
    lab = np.argmin(((img[py, px][:, None, :] - CLASS_RGB[None]) ** 2).sum(2), 1)
    h = G["Student_HeadSkin"][0]
    Vh, Fh = weld(h["POSITION"].astype(np.float64), h["indices"].reshape(-1, 3))
    cen = V[F].mean(1)
    foot = (lab == SKIN) & (cen[:, 2] < 0.105) & (np.abs(cen[:, 0]) > 0.02)
    return {"V": V, "F": F, "lab": lab, "body": Caster(V, F, lab), "head": Caster(Vh, Fh), "Vh": Vh, "Fh": Fh,
            "foot": Caster(V, F[foot])}


# ---- template builder -----------------------------------------------------------------------------------
class Template:
    """Vertices with a core point (ray origin) and a fit rule; polygon faces (quads and triangles)."""

    def __init__(self):
        self.P: list = []
        self.P0: list = []
        self.O: list = []
        self.fit: list = []
        self.part: list = []
        self.faces: list = []
        self.fpart: list = []
        self.seams: set = set()

    def v(self, p, core, part: str, fit: dict | None) -> int:
        self.P0.append(np.asarray(p, float).copy())
        self.P.append(np.asarray(p, float))
        self.O.append(np.asarray(core, float))
        self.fit.append(fit)
        self.part.append(part)
        return len(self.P) - 1

    def ring(self, c, e1, e2, n: int, rx, ry, part: str, fit: dict | None, phase: float = 0.0) -> np.ndarray:
        c, e1, e2 = (np.asarray(a, float) for a in (c, e1, e2))
        ph = phase + 2 * math.pi * np.arange(n) / n
        rx = np.broadcast_to(np.asarray(rx, float), (n,))
        ry = np.broadcast_to(np.asarray(ry, float), (n,))
        return np.array([self.v(c + rx[j] * math.cos(ph[j]) * e1 + ry[j] * math.sin(ph[j]) * e2, c, part, fit)
                         for j in range(n)])

    def face(self, idx, part: str) -> None:
        self.faces.append(tuple(int(i) for i in idx))
        self.fpart.append(part)

    def bridge(self, A, B, part: str, closed: bool = True) -> None:
        n = len(A)
        assert n == len(B), (n, len(B))
        for i in range(n if closed else n - 1):
            j = (i + 1) % n
            self.face((A[i], A[j], B[j], B[i]), part)

    def zipper(self, A, B, part: str) -> None:
        """Closed rings of different sizes, both starting at matching index 0: triangles by parameter."""
        na, nb = len(A), len(B)
        i = j = 0
        while i < na or j < nb:
            ta, tb = (i + 1) / na, (j + 1) / nb
            if j >= nb or (i < na and ta <= tb):
                self.face((A[i % na], A[(i + 1) % na], B[j % nb]), part)
                i += 1
            else:
                self.face((A[i % na], B[(j + 1) % nb], B[j % nb]), part)
                j += 1

    def cap(self, R, part: str, centre=None, fit=None) -> int:
        """Close an 8-ring with a centre vertex and four quads (fingertips, toes)."""
        n = len(R)
        P = np.array([self.P[i] for i in R])
        c = P.mean(0) if centre is None else np.asarray(centre, float)
        ci = self.v(c, np.array([self.O[i] for i in R]).mean(0), part, fit)
        for k in range(0, n, 2):
            self.face((R[k], R[(k + 1) % n], R[(k + 2) % n], ci), part)
        return ci

    def seam(self, a: int, b: int) -> None:
        self.seams.add((min(a, b), max(a, b)))

    def seam_path(self, idx) -> None:
        for a, b in zip(idx[:-1], idx[1:]):
            self.seam(a, b)


def align(ref: np.ndarray, ring_pos: np.ndarray) -> tuple[int, int]:
    """(shift, direction) that best matches ring_pos onto ref (both (n,3))."""
    n = len(ref)
    best = (1e9, 0, 1)
    for d in (1, -1):
        for s in range(n):
            idx = (s + d * np.arange(n)) % n
            e = np.linalg.norm(ring_pos[idx] - ref, axis=1).sum()
            if e < best[0]:
                best = (e, s, d)
    return best[1], best[2]


def reorder(ring: np.ndarray, shift: int, d: int) -> np.ndarray:
    n = len(ring)
    return ring[(shift + d * np.arange(n)) % n]


# ---- measurements ------------------------------------------------------------------------------------
def arm_centreline(T: dict, side: float) -> dict:
    """Arm centre line by slicing the generated mesh (left arm measured, mirrored)."""
    m = T["body"].m
    c0 = np.array([0.185, 0.007, 0.446])
    ax = unit(np.array([0.51, -0.077, -0.857]))
    ts = np.arange(-0.085, 0.020, 0.006)
    pts = []
    for t in ts:
        o = c0 + ax * t
        sec = m.section(plane_origin=o, plane_normal=ax)
        best = None
        for ent in sec.discrete:
            p = np.asarray(ent)
            mid = 0.5 * (p.min(0) + p.max(0))
            r = np.linalg.norm(p - mid, axis=1).max()
            d = np.linalg.norm(mid - o)
            if d < 0.03 and (best is None or r < best[0]):
                best = (r, mid)
        pts.append(best[1] if best is not None else o)
    pts = np.array(pts)
    k = np.polyfit(ts, pts, 2)                     # smooth quadratic centre line through the bare arm
    return {"c0": c0, "ax": ax, "k": k}


def arm_point(cl: dict, t: float, side: float) -> np.ndarray:
    p = np.polyval(cl["k"][:, 0], t), np.polyval(cl["k"][:, 1], t), np.polyval(cl["k"][:, 2], t)
    return np.array([side * p[0], p[1], p[2]])


def arm_tangent(cl: dict, t: float, side: float) -> np.ndarray:
    return unit(arm_point(cl, t + 0.002, side) - arm_point(cl, t - 0.002, side))


def hand_frame(T: dict, cl: dict, side: float) -> dict:
    """Measure the generated hand (left, mirrored): wrist, direction, width (thumb) and back normals."""
    V = T["V"]
    wrist = arm_point(cl, 0.014, 1.0)
    a = unit(arm_point(cl, 0.016, 1.0) - arm_point(cl, -0.02, 1.0))
    rel = V - wrist
    s = rel @ a
    lat = rel - s[:, None] * a
    sel = (s > 0.0) & (s < 0.14) & (np.linalg.norm(lat, axis=1) < 0.06) & (V[:, 0] > 0.12)
    H = V[sel]
    hs = (H - wrist) @ a
    tip = H[np.argmax(hs)]
    a = unit(0.5 * a + 0.5 * unit(tip - wrist))     # the hand bends slightly from the forearm line
    rel = H - wrist
    hs = rel @ a
    lat = rel - hs[:, None] * a[None]
    u, sv, vt = np.linalg.svd(lat[(hs > 0.02) & (hs < 0.06)] - lat[(hs > 0.02) & (hs < 0.06)].mean(0), full_matrices=False)
    w = unit(vt[0] - (vt[0] @ a) * a)
    if w[1] > 0:                                     # thumb side = front (-y)
        w = -w
    n = unit(np.cross(w, a))
    if n[0] < 0:
        n = -n
    palm = (hs > 0.02) & (hs < 0.06)
    width = np.ptp(lat[palm] @ w)
    thick = np.ptp(lat[palm] @ n)
    length = hs.max()
    off = lat[palm].mean(0)
    f = {"wrist": wrist + 0.0 * off, "a": a, "w": w, "n": n, "width": float(width), "thick": float(thick),
         "length": float(length), "centre_off": off}
    if side < 0:
        M = np.array([-1.0, 1, 1])
        f = {k: (v * M if isinstance(v, np.ndarray) and k in ("wrist", "centre_off") else v) for k, v in f.items()}
        f["a"], f["w"], f["n"] = f["a"] * M, f["w"] * M, f["n"] * M
    return f


# ---- fitting ------------------------------------------------------------------------------------------
def fit_vertices(tm: Template, T: dict, idx) -> dict:
    """Move each listed vertex along (P - core) onto the surface its fit rule names."""
    idx = [i for i in idx if tm.fit[i] is not None]
    groups: dict = {}
    for i in idx:
        f = tm.fit[i]
        key = (f.get("target", "body"), f.get("rule", "inner"), tuple(f.get("exclude", ())))
        groups.setdefault(key, []).append(i)
    miss = []
    for (target, rule, exclude), ids in groups.items():
        ids = np.array(ids)
        if rule == "closest":
            P = np.array([tm.P[i] for i in ids])
            q, _, _ = trimesh.proximity.closest_point(T[target].m, P)
            for k, i in enumerate(ids):
                tm.P[i] = q[k]
            continue
        O = np.array([tm.O[i] for i in ids])
        P = np.array([tm.P[i] for i in ids])
        D = P - O
        r0 = np.linalg.norm(D, axis=1)
        D = D / np.maximum(r0, 1e-12)[:, None]
        lo = np.array([tm.fit[i].get("lo", 0.4) for i in ids]) * r0
        hi = np.array([tm.fit[i].get("hi", 1.6) for i in ids]) * r0
        r, _ = T[target].pick(O, D, rule, lo, hi, rexp=r0, exclude=exclude)
        off = np.array([tm.fit[i].get("offset", 0.0) for i in ids])
        for k, i in enumerate(ids):
            if np.isnan(r[k]):
                miss.append(int(i))
            else:
                tm.P[i] = O[k] + D[k] * (r[k] + off[k])
    return {"fitted": len(idx) - len(miss), "missed": miss}


def neighbours(tm: Template) -> list[set]:
    nb = [set() for _ in tm.P]
    for f in tm.faces:
        for a, b in zip(f, f[1:] + f[:1]):
            nb[a].add(b)
            nb[b].add(a)
    return nb


def repair(tm: Template, idx, missed, iters: int = 30, outlier: float = 0.3) -> int:
    """Fill misses and replace radial outliers by the neighbours' radial distance (same core logic)."""
    nb = neighbours(tm)
    idx = set(idx)
    bad = set(missed)
    rad = {i: np.linalg.norm(tm.P[i] - tm.O[i]) for i in idx}
    for i in idx:
        ns = [j for j in nb[i] if j in idx and j not in bad]
        if len(ns) >= 3:
            med = np.median([rad[j] for j in ns])
            if abs(rad[i] - med) > outlier * med:
                bad.add(i)
    for _ in range(iters):
        for i in list(bad):
            ns = [j for j in nb[i] if j in idx]
            if not ns:
                continue
            r = np.mean([rad[j] for j in ns])
            d = unit(tm.P[i] - tm.O[i])
            tm.P[i] = tm.O[i] + d * r
            rad[i] = r
    return len(bad)


def smooth_radial(tm: Template, idx, lam: float = 0.3, iters: int = 1) -> None:
    nb = neighbours(tm)
    idx = list(idx)
    S = set(idx)
    for _ in range(iters):
        rad = {i: np.linalg.norm(tm.P[i] - tm.O[i]) for i in idx}
        for i in idx:
            ns = [j for j in nb[i] if j in S]
            if len(ns) < 3:
                continue
            r = (1 - lam) * rad[i] + lam * np.mean([rad[j] for j in ns])
            tm.P[i] = tm.O[i] + unit(tm.P[i] - tm.O[i]) * r


def clamp_inside(tm: Template, T: dict, idx, longyi_caster: Caster, margin: float) -> int:
    """Keep hidden skin inside the longyi: cast from the core outward, stay `margin` inside the first hit."""
    idx = np.array(list(idx))
    O = np.array([tm.O[i] for i in idx])
    P = np.array([tm.P[i] for i in idx])
    D = P - O
    r0 = np.linalg.norm(D, axis=1)
    D /= r0[:, None]
    loc, ri, ti = longyi_caster.R.intersects_location(O, D, multiple_hits=False)
    n = 0
    for k, p in zip(ri, loc):
        rl = np.linalg.norm(p - O[k])
        if r0[k] > rl - margin:
            tm.P[idx[k]] = O[k] + D[k] * max(rl - margin, 0.3 * r0[k])
            n += 1
    return n


# ---- parts -------------------------------------------------------------------------------------------
def torso_dir(k: int) -> np.ndarray:
    th = 2 * math.pi * k / N_TORSO
    return np.array([math.sin(th), -math.cos(th), 0.0])


def row_centres(T: dict) -> list[float]:
    """Torso centre y per row: midpoint of the front and back surfaces (innermost outward hits)."""
    out = []
    for ri, z in enumerate(TORSO_Z):
        cast = T["head"] if ri >= len(TORSO_Z) - HEAD_ROWS else T["body"]
        O = np.array([[0, -0.01, z], [0, -0.01, z]])
        D = np.array([[0, -1.0, 0], [0, 1.0, 0]])
        r, _ = cast.pick(O, D, "inner", np.full(2, 0.012), np.full(2, 0.2))
        out.append(-0.01 + 0.5 * (r[1] - r[0]) if not np.isnan(r).any() else -0.01)
    shirt = out[UNDER_LONGYI_ROWS + 1]
    return [shirt if i <= UNDER_LONGYI_ROWS else y for i, y in enumerate(out)]


def build_torso(tm: Template, T: dict) -> dict:
    yc = row_centres(T)
    nz = len(TORSO_Z)
    holes = {1: (HOLE_COLS[0], HOLE_COLS[1]), -1: (N_TORSO - HOLE_COLS[1], N_TORSO - HOLE_COLS[0])}

    def interior(r: int, k: int) -> bool:
        return HOLE_ROWS[0] < r < HOLE_ROWS[1] and any(c0 < k < c1 for c0, c1 in holes.values())

    def hole_face(r: int, k: int) -> bool:
        return HOLE_ROWS[0] <= r < HOLE_ROWS[1] and any(c0 <= k < c1 for c0, c1 in holes.values())

    grid = np.full((nz, N_TORSO), -1)
    for r, z in enumerate(TORSO_Z):
        core = np.array([0.0, yc[r], z])
        if r < UNDER_LONGYI_ROWS:
            fit = {"rule": "inner", "lo": 0.3, "hi": 2.2, "offset": -INSIDE_MARGIN * 2}
        elif r >= nz - HEAD_ROWS:
            fit = {"target": "head", "rule": "outer", "lo": 0.3, "hi": 2.5, "offset": 0.0003}
        else:
            fit = {"rule": "inner", "lo": 0.25, "hi": 2.6}
        for k in range(N_TORSO):
            if interior(r, k):
                continue
            d = torso_dir(k)
            rr = 0.05 if r >= nz - HEAD_ROWS - 2 else 0.075
            grid[r, k] = tm.v(core + d * rr, core, "torso", fit)
    for r in range(nz - 1):
        for k in range(N_TORSO):
            if hole_face(r, k):
                continue
            k1 = (k + 1) % N_TORSO
            tm.face((grid[r, k], grid[r, k1], grid[r + 1, k1], grid[r + 1, k]), "torso")
    rings = {}
    for side, (c0, c1) in holes.items():
        r0, r1 = HOLE_ROWS
        path = [(r0, k) for k in range(c0, c1 + 1)] + [(r, c1) for r in range(r0 + 1, r1 + 1)] + \
               [(r1, k) for k in range(c1 - 1, c0 - 1, -1)] + [(r, c0) for r in range(r1 - 1, r0, -1)]
        rings[side] = np.array([grid[r, k] for r, k in path])
        tm.seam_path(list(rings[side]) + [rings[side][0]])
    back = N_TORSO // 2
    tm.seam_path([grid[r, back] for r in range(nz)])
    return {"grid": grid, "yc": yc, "holes": rings}


def build_longyi(tm: Template, T: dict) -> dict:
    """48-column tube; outer rows fitted later (fit_longyi). Hem turn-in and waistband tuck are designed."""
    rows = []
    for z in LONGYI_Z:
        core = np.array([0.0, LONGYI_AXIS_Y, z])
        rows.append(np.array([tm.v(core + 0.1 * longyi_dir(k), core, "longyi", None) for k in range(N_LONGYI)]))
    dz = np.array([0, 0, 0.001])
    hem_rim = np.array([tm.v(tm.P[rows[-1][k]] - dz, tm.O[rows[-1][k]], "longyi", None) for k in range(N_LONGYI)])
    hem_in = np.array([tm.v(tm.P[rows[-1][k]] - 2 * dz, tm.O[rows[-1][k]], "longyi", None) for k in range(N_LONGYI)])
    top_rim = np.array([tm.v(tm.P[rows[0][k]] + dz, tm.O[rows[0][k]], "longyi", None) for k in range(N_LONGYI)])
    top_in = np.array([tm.v(tm.P[rows[0][k]] + 2 * dz, tm.O[rows[0][k]], "longyi", None) for k in range(N_LONGYI)])
    seq = [top_in, top_rim] + rows + [hem_rim, hem_in]
    for a, b in zip(seq[:-1], seq[1:]):
        tm.bridge(a, b, "longyi")
    return {"rows": rows, "hem_rim": hem_rim, "hem_in": hem_in, "top_rim": top_rim, "top_in": top_in, "seq": seq}


def longyi_dir(k: int) -> np.ndarray:
    th = 2 * math.pi * k / N_LONGYI
    return np.array([math.sin(th), -math.cos(th), 0.0])


def envelope(r: np.ndarray, order: int = 3) -> np.ndarray:
    """Smooth closed curve r(angle) through a row (low-order Fourier fit, outward outliers down-weighted)."""
    n = len(r)
    ps = 2 * math.pi * np.arange(n) / n
    A = np.stack([np.ones(n)] + [f(k * ps) for k in range(1, order + 1) for f in (np.cos, np.sin)], 1)
    w = np.ones(n)
    for _ in range(8):
        coef = np.linalg.lstsq(A * w[:, None], r * w, rcond=None)[0]
        res = r - A @ coef
        w = np.where(res > 0.003, (0.003 / np.maximum(res, 1e-9)) ** 2, 1.0)
    return A @ coef


def fit_longyi(tm: Template, T: dict, L: dict, torso: dict) -> dict:
    """Outer rows: outermost surface, then a robust re-pick (circular median per row) so the knot and the
    fold panel's outer edge do not pull the tube; designed hem turn-in and waistband tuck."""
    stats = {"knot_columns_replaced": 0, "waistband_columns_tucked": 0}
    g = torso["grid"]

    def shirt_r(k: int, z: float) -> float:
        """Radius of the fitted shirt about the longyi axis, at longyi column k (hem rows 3-4 of the torso)."""
        ang = k / N_LONGYI * N_TORSO
        k0 = int(math.floor(ang)) % N_TORSO
        f = ang - math.floor(ang)
        o = np.array([0.0, LONGYI_AXIS_Y, z])
        rs = []
        for row_i in (UNDER_LONGYI_ROWS, UNDER_LONGYI_ROWS + 1):
            a, b = tm.P[g[row_i, k0]], tm.P[g[row_i, (k0 + 1) % N_TORSO]]
            p = (1 - f) * a + f * b
            rs.append((np.linalg.norm((p - o)[:2]), p[2]))
        (r0, z0), (r1_, z1) = rs
        u = float(np.clip((z - z0) / (z1 - z0), 0.0, 1.0))
        return (1 - u) * r0 + u * r1_

    for row in L["rows"]:
        O = np.array([tm.O[i] for i in row])
        D = np.array([unit(tm.P[i] - tm.O[i]) for i in row])
        r1, _ = T["body"].pick(O, D, "outer", np.full(len(row), 0.04), np.full(len(row), 0.2),
                               exclude=(SKIN, SHIRT, NAVY))     # not the hands hanging beside it
        good = ~np.isnan(r1)
        r1[~good] = np.interp(np.where(~good)[0], np.where(good)[0], r1[good], period=len(row))
        med = envelope(r1)
        psi = 2 * math.pi * np.arange(len(row)) / len(row)
        front = np.cos(psi) > math.cos(math.radians(55))
        z = O[0, 2]
        # only the knot is removed (it stands 1-4 cm out, in front, at the waist); waistband rolls and the
        # front fold panel (5-10 mm) are kept
        knot = (r1 > med + 0.012) & front & (KNOT_Z[0] <= z <= KNOT_Z[1])
        r2 = r1.copy()
        r2[knot] = med[knot]                          # under the knot: the smooth tube (the knot is its own shell)
        stats["knot_columns_replaced"] += int(knot.sum())
        for k, i in enumerate(row):
            tm.P[i] = O[k] + D[k] * r2[k]
    # waistband top: under the shirt hem everywhere (the generated mesh has no longyi there, only shirt), so
    # the band continues straight up from its first fully visible row and stays 1.5 mm inside the shirt
    ref = next(row for row in L["rows"] if tm.O[row[0]][2] <= WAIST_VISIBLE_Z)
    for row in L["rows"]:
        z = tm.O[row[0]][2]
        if z <= WAIST_VISIBLE_Z:
            break
        for k, i in enumerate(row):
            o = tm.O[i]
            d = unit(tm.P[i] - o)
            r_ref = np.linalg.norm(tm.P[ref[k]] - tm.O[ref[k]])
            r = min(r_ref, shirt_r(k, z) - 0.0015)
            stats["waistband_columns_tucked"] += int(np.linalg.norm(tm.P[i] - o) > r + 1e-4)
            tm.P[i] = o + d * r
    smooth_radial(tm, [i for row in L["rows"][1:-1] for i in row if tm.O[i][2] < WAIST_VISIBLE_Z], lam=0.15, iters=1)
    # hem turn-in: rim 3.5 mm in from the hem edge, then 13 mm back up inside the tube
    last, prev = L["rows"][-1], L["rows"][-3]
    for k in range(N_LONGYI):
        o, p = tm.O[last[k]], tm.P[last[k]]
        d = unit(p - o)
        r = np.linalg.norm(p - o)
        tm.P[L["hem_rim"][k]] = o + d * (r - 0.0035) + np.array([0, 0, -0.0012])
        tm.O[L["hem_rim"][k]] = o
        pi = tm.P[prev[k]]
        oi = tm.O[prev[k]]
        tm.P[L["hem_in"][k]] = oi + unit(pi - oi) * (np.linalg.norm(pi - oi) - 0.006)
        tm.O[L["hem_in"][k]] = oi
    # waistband top edge (hidden under the shirt hem): rounded rim, then a 6 mm turn-in
    top = L["rows"][0]
    for k in range(N_LONGYI):
        o, p = tm.O[top[k]], tm.P[top[k]]
        d = unit(p - o)
        r = np.linalg.norm(p - o)
        tm.P[L["top_rim"][k]] = o + d * (r - 0.0020) + np.array([0, 0, 0.0025])
        tm.P[L["top_in"][k]] = o + d * (r - 0.0060) + np.array([0, 0, -0.0010])
        tm.O[L["top_rim"][k]] = tm.O[L["top_in"][k]] = o
    return stats


# arm stations along the measured centre line (t = position on the measured arm axis, normalised)
T_HEM = -0.087                    # sleeve hem (rolled cuff edge) on top of the arm
ARM_T = [0.004, 0.012, 0.021, 0.029, 0.036, 0.043, 0.052, 0.063, 0.074, 0.085, 0.093, 0.100]   # after the hem
ARM_R = [0.029, 0.029, 0.0285, 0.028, 0.0275, 0.027, 0.026, 0.025, 0.024, 0.023, 0.022, 0.0215]
SLEEVE_STEPS = (0.30, 0.55, 0.78)  # sleeve rings between the shoulder seam and the hem


def arm_frame(t: float, cl: dict, hf: dict, side: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    tan = arm_tangent(cl, t, side)
    e1 = unit(hf["w"] - (hf["w"] @ tan) * tan)
    e2 = np.cross(tan, e1)
    if e2 @ hf["n"] < 0:
        e2 = -e2
    return tan, e1, e2


def build_arm(tm: Template, T: dict, cl: dict, hf: dict, side: float, hole: np.ndarray) -> dict:
    part = "arm_L" if side > 0 else "arm_R"
    # hem ring: perpendicular to the arm, slightly lower on the underside (toward the body)
    c = arm_point(cl, T_HEM, side)
    tan, e1, e2 = arm_frame(T_HEM, cl, hf, side)
    body_dir = unit(np.array([-side, 0, -0.3]) - (np.array([-side, 0, -0.3]) @ tan) * tan)
    hem = []
    for j in range(N_ARM):
        ph = 2 * math.pi * j / N_ARM
        d = math.cos(ph) * e1 + math.sin(ph) * e2
        dt = 0.009 * max(0.0, d @ body_dir)
        cj = arm_point(cl, T_HEM + dt, side)
        hem.append(tm.v(cj + d * 0.04, cj, part, {"rule": "outer", "lo": 0.55, "hi": 1.35}))
    hem = np.array(hem)
    rim = np.array([tm.v(tm.P[i] + 0.002 * tan, tm.O[i], part, None) for i in hem])   # distinct design positions
    arms = []
    for t, r in zip(ARM_T, ARM_R):
        cc = arm_point(cl, T_HEM + t, side)
        _, a1, a2 = arm_frame(T_HEM + t, cl, hf, side)
        arms.append(tm.ring(cc, a1, a2, N_ARM, r, r, part, {"rule": "inner", "lo": 0.45, "hi": 1.5,
                                                             "exclude": (SHIRT, LONGYI_D, LONGYI_L)}))
    sleeves = [np.array([tm.v(tm.P[i] - 0.01 * (q + 1) * tan, tm.O[i], part, None) for i in hem])
               for q in range(len(SLEEVE_STEPS))]
    seq = [None] + sleeves + [hem, rim] + arms
    for a, b in zip(seq[1:-1], seq[2:]):
        tm.bridge(a, b, part)
    tm.seam_path(list(rim) + [rim[0]])
    tm.seam_path(list(arms[-1]) + [arms[-1][0]])
    under = 3 * N_ARM // 4                              # -e2 = palm side = toward the body
    tm.seam_path([s[under] for s in sleeves] + [hem[under], rim[under]])
    tm.seam_path([rim[under]] + [a[under] for a in arms])
    return {"hole": hole, "sleeves": sleeves, "hem": hem, "rim": rim, "arms": arms, "part": part, "side": side}


def axis_coords(cl: dict, side: float, P: np.ndarray, t_ref: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(t, angle, radius) of points about the arm axis (t = closest station on the centre line)."""
    ts = np.linspace(-0.2, 0.05, 251)
    C = np.array([arm_point(cl, t, side) for t in ts])
    d = np.linalg.norm(P[:, None, :] - C[None], axis=2)
    # closest point on the centre line, measured perpendicular to the local tangent
    t = np.empty(len(P))
    for k, p in enumerate(P):
        tt = ts[np.argmin(d[k])]
        for _ in range(3):
            tan = arm_tangent(cl, tt, side)
            tt = tt + (p - arm_point(cl, tt, side)) @ tan
        t[k] = tt
    return t, None, None


def finish_sleeve(tm: Template, T: dict, A: dict, cl: dict, hf: dict) -> dict:
    """After the torso and the hem are fitted: match the shoulder-seam ring to the hem ring by angle
    about the arm axis, then build the sleeve rings by interpolating (station, angle, radius) between the
    two and fitting each vertex to the sleeve's outer surface along its own radial ray."""
    side = A["side"]
    hole, hem = A["hole"], A["hem"]
    HP = np.array([tm.P[i] for i in hole])
    EP = np.array([tm.P[i] for i in hem])
    th, _, _ = axis_coords(cl, side, HP, T_HEM)
    te, _, _ = axis_coords(cl, side, EP, T_HEM)

    def polar(P, t):
        out = []
        for p, tt in zip(P, t):
            c = arm_point(cl, tt, side)
            _, e1, e2 = arm_frame(tt, cl, hf, side)
            q = p - c
            out.append((math.atan2(q @ e2, q @ e1), math.hypot(q @ e1, q @ e2)))
        return np.array(out)

    ph = polar(HP, th)
    pe = polar(EP, te)
    # cyclic shift/direction of the hole ring that best matches the hem ring's angles
    best = (1e9, 0, 1)
    n = len(hole)
    for dr in (1, -1):
        for sh in range(n):
            idx = (sh + dr * np.arange(n)) % n
            e = np.abs(np.angle(np.exp(1j * (ph[idx, 0] - pe[:, 0])))).sum()
            if e < best[0]:
                best = (e, sh, dr)
    idx = (best[1] + best[2] * np.arange(n)) % n
    if A.get("forced_hole") is not None:          # right arm: the mirror of the left arm's matching
        pos = {int(v): k for k, v in enumerate(hole)}
        idx = np.array([pos[int(v)] for v in A["forced_hole"]])
    hole, HP, th, ph = hole[idx], HP[idx], th[idx], ph[idx]
    dphi = np.angle(np.exp(1j * (pe[:, 0] - ph[:, 0])))
    ids = []
    for f, ring in zip(SLEEVE_STEPS, A["sleeves"]):
        for j, i in enumerate(ring):
            t = (1 - f) * th[j] + f * te[j]
            phi = ph[j, 0] + f * dphi[j]
            r = (1 - f) * ph[j, 1] + f * pe[j, 1]
            c = arm_point(cl, t, side)
            _, e1, e2 = arm_frame(t, cl, hf, side)
            d = math.cos(phi) * e1 + math.sin(phi) * e2
            tm.O[i] = c
            tm.P[i] = c + d * r
            tm.fit[i] = {"rule": "outer", "lo": 0.7, "hi": 1.3}
            ids.append(i)
    tm.bridge(hole, A["sleeves"][0], A["part"])
    st = fit_vertices(tm, T, ids)
    nfix = repair(tm, ids, st["missed"], outlier=0.2)
    smooth_radial(tm, ids, lam=0.35, iters=2)
    for i_h, i_r in zip(A["hem"], A["rim"]):
        o = tm.O[i_h]
        d = unit(tm.P[i_h] - o)
        rh = np.linalg.norm(tm.P[i_h] - o)
        tm.P[i_r] = o + d * (rh - 0.006) + 0.0025 * arm_tangent_from(tm, A)
        tm.O[i_r] = o
    A["hole"] = hole
    return {"sleeve_missed": len(st["missed"]), "repaired": nfix, "angle_match_rad": round(float(best[0]) / n, 3)}


def arm_tangent_from(tm: Template, A: dict) -> np.ndarray:
    return unit(np.array([tm.O[i] for i in A["arms"][1]]).mean(0) - np.array([tm.O[i] for i in A["hem"]]).mean(0))


# ---- hand: designed (four simplified fingers + thumb), sized from the generated hand -------------------
PALM_S = (0.010, 0.022, 0.034)    # palm rings after the wrist ring (along the hand)
KNUCKLE_S = 0.050
FINGER_FRAC = (0.08, 0.30, 0.42, 0.52, 0.66, 0.76, 0.88, 0.95)
PALM_W = 0.94                    # palm width / measured hand width (stage6b tests 0.85)
FINGER_LEN = (0.93, 1.0, 0.94, 0.78)        # index, middle, ring, little (x middle length)
FINGER_SPREAD = (5.0, 1.5, -2.0, -6.0)       # degrees, toward the thumb positive
CURL = ((0.20, 9.0), (0.47, 15.0), (0.71, 10.0))   # (fraction, degrees) bends toward the palm


def rot(v: np.ndarray, axis: np.ndarray, deg: float) -> np.ndarray:
    axis = unit(axis)
    a = math.radians(deg)
    return v * math.cos(a) + np.cross(axis, v) * math.sin(a) + axis * (axis @ v) * (1 - math.cos(a))


def build_hand(tm: Template, hf: dict, wrist: np.ndarray, side: float, stats: dict) -> dict:
    part = "hand_L" if side > 0 else "hand_R"
    a, w, n = hf["a"], hf["w"], hf["n"]
    W = np.array([tm.O[i] for i in wrist]).mean(0)
    pw, pt = 0.5 * hf["width"] * PALM_W, 0.5 * hf["thick"] * 0.80
    fing_len = max(0.04, hf["length"] - KNUCKLE_S - 0.004) * 0.86

    def palm_ring(s: float, wf: float, tf: float) -> np.ndarray:
        c = W + a * s
        idx = []
        for j in range(N_ARM):
            ph = 2 * math.pi * j / N_ARM
            cx, cy = math.cos(ph), math.sin(ph)
            x = math.copysign(abs(cx) ** 0.7, cx) * pw * wf
            y = math.copysign(abs(cy) ** 0.8, cy) * pt * tf
            idx.append(tm.v(c + x * w + y * n, c, part, None))
        return np.array(idx)

    p1 = palm_ring(PALM_S[0], 0.80, 0.95)
    p2 = palm_ring(PALM_S[1], 0.95, 1.0)
    p3 = palm_ring(PALM_S[2], 1.0, 0.98)
    # thumb hole around p2[15] (palm side next to the thumb edge)
    tm.bridge(wrist, p1, part)
    for A_, B_ in ((p1, p2), (p2, p3)):
        for i in range(N_ARM):
            j = (i + 1) % N_ARM
            if i in (14, 15):
                continue
            tm.face((A_[i], A_[j], B_[j], B_[i]), part)
    thumb_ring = np.array([p1[14], p1[15], p1[0], p2[0], p3[0], p3[15], p3[14], p2[14]])
    tm.P[p2[15]] = tm.P[p2[15]] * 0 + np.nan        # removed vertex (dropped at export)
    # knuckle ring (20) and finger roots
    K = W + a * KNUCKLE_S
    fw = 2 * pw / 4
    top = [tm.v(K + w * (pw - 0.5 * fw * q) + n * pt * (0.80 if q in (0, 8) else 0.92), K, part, None) for q in range(9)]
    bot = [tm.v(K + w * (pw - 0.5 * fw * q) - n * pt * (0.80 if q in (0, 8) else 0.92), K, part, None) for q in range(9)]
    s_t = tm.v(K + w * pw * 1.04, K, part, None)
    s_p = tm.v(K - w * pw * 1.04, K, part, None)
    knuckle = np.array([s_t] + top + [s_p] + bot[::-1])
    tm.zipper(p3, knuckle, part)
    webs = [s_t] + [tm.v(K + w * (pw - fw * f) + a * 0.007, K, part, None) for f in (1, 2, 3)] + [s_p]
    fingers = []
    for f in range(4):
        root = np.array([top[2 * f], top[2 * f + 1], top[2 * f + 2], webs[f + 1], bot[2 * f + 2], bot[2 * f + 1],
                         bot[2 * f], webs[f]])
        L = fing_len * FINGER_LEN[f]
        base = K + w * (pw - fw * (f + 0.5))
        d = rot(a, n, FINGER_SPREAD[f] * (1 if (np.cross(n, a) @ w) > 0 else -1))
        rings = [root]
        pos, dirn, travelled = base.copy(), d.copy(), 0.0
        rw, rt = 0.5 * fw * 1.0, pt * 0.88
        for q, fr in enumerate(FINGER_FRAC):
            for cf, deg in CURL:
                if travelled < cf <= fr:
                    dirn = rot(dirn, np.cross(dirn, n), -deg)
            pos = pos + dirn * L * (fr - travelled)
            travelled = fr
            e1 = unit(w - (w @ dirn) * dirn)
            e2 = np.cross(dirn, e1)
            if e2 @ n < 0:
                e2 = -e2
            taper = (1.0 - 0.12 * fr) * (0.90 if fr > 0.92 else 1.0)
            rings.append(tm.ring(pos, e1, e2, 8, rw * taper, rt * taper, part, None, phase=math.pi / 4))
        # rounded fingertip: one smaller ring past the last, then the cap (a dome, not a point)
        rings.append(tm.ring(pos + dirn * rw * 0.42, e1, e2, 8, rw * taper * 0.62, rt * taper * 0.62, part, None,
                             phase=math.pi / 4))
        for A_, B_ in zip(rings[:-1], rings[1:]):
            tm.bridge(A_, B_, part)
        tip = pos + dirn * rw * 0.62
        tm.cap(rings[-1], part, centre=tip)
        tm.seam_path([r[5] for r in rings])
        fingers.append(rings)
    # thumb
    TP = np.array([tm.P[i] for i in thumb_ring])
    tc = TP.mean(0)
    td = unit(a * 0.55 + w * 0.65 - n * 0.55)
    trings = [thumb_ring]
    pos = tc.copy()
    tl = 0.05
    for q, fr in enumerate((0.15, 0.36, 0.52, 0.68, 0.86)):
        dd = rot(td, np.cross(td, n), -12.0 * (fr > 0.5))
        pos = tc + dd * tl * fr
        e1 = unit(np.cross(n, dd))
        e2 = np.cross(dd, e1)
        rr = 0.0105 * (1.0 - 0.18 * fr)
        ring = tm.ring(pos, e1, e2, 8, rr, rr * 0.92, part, None)
        sh, dr = align(unit(np.array([tm.P[i] for i in trings[-1]]) - np.array([tm.P[i] for i in trings[-1]]).mean(0)),
                       unit(np.array([tm.P[i] for i in ring]) - pos))
        ring = reorder(ring, sh, dr)
        trings.append(ring)
    for A_, B_ in zip(trings[:-1], trings[1:]):
        tm.bridge(A_, B_, part)
    e1 = unit(np.cross(n, dd))
    e2 = np.cross(dd, e1)
    rr = 0.0105 * (1.0 - 0.18 * 0.86) * 0.62
    ring = tm.ring(pos + dd * tl * 0.08, e1, e2, 8, rr, rr * 0.92, part, None)
    sh, dr = align(unit(np.array([tm.P[i] for i in trings[-1]]) - np.array([tm.P[i] for i in trings[-1]]).mean(0)),
                   unit(np.array([tm.P[i] for i in ring]) - (pos + dd * tl * 0.08)))
    ring = reorder(ring, sh, dr)
    tm.bridge(trings[-1], ring, part)
    trings.append(ring)
    tm.cap(trings[-1], part, centre=pos + dd * tl * 0.13)
    stats[part] = {"palm_width": round(2 * pw, 4), "palm_thickness": round(2 * pt, 4), "finger_length_middle": round(fing_len, 4)}
    return {"knuckle": knuckle, "fingers": fingers, "thumb": trings, "part": part}


# ---- legs and feet ------------------------------------------------------------------------------------
FOOT_RING_Z = (0.097, 0.084, 0.072, 0.0615)    # ankle/heel rings below the leg; the foot leaves their front
SOLE_Z = 0.0615                                 # top of the flip-flop sole (measured)
TOE = (0.147, -0.104, 0.069)                    # left toe tip (measured: the feet turn out ~34 deg)
FOOT_S = (0.16, 0.34, 0.52, 0.68, 0.80, 0.89, 0.95)   # foot rings along the ankle-to-toe line (fractions)
FOOT_W = (0.036, 0.040, 0.044, 0.045, 0.044, 0.040, 0.031)
FOOT_H = (0.024, 0.020, 0.016, 0.013, 0.012, 0.011, 0.009)


def leg_axis(z: float, side: float) -> np.ndarray:
    pts = np.array([HIP, KNEE, ANKLE])
    zz = pts[:, 2][::-1]
    x = np.interp(z, zz, pts[:, 0][::-1])
    y = np.interp(z, zz, pts[:, 1][::-1])
    return np.array([side * x, y, z])


def build_legs(tm: Template, T: dict, torso: dict) -> dict:
    g = torso["grid"]
    row0 = g[0]
    yc0 = torso["yc"][0]
    crotch = tm.v(np.array([0.0, yc0 + 0.004, TORSO_Z[0] - 0.012]), np.array([0.0, yc0, TORSO_Z[0] + 0.02]), "pelvis", None)
    half = N_TORSO // 2
    out = {}
    for side in (1.0, -1.0):
        part = "leg_L" if side > 0 else "leg_R"
        if side > 0:
            first = np.array(list(row0[0:half + 1]) + [crotch])
        else:
            first = np.array(list(row0[half:]) + [row0[0], crotch])
        rings = [first]
        for z, r in zip(LEG_Z, LEG_R):
            c = leg_axis(z, side)
            if z > 0.19:
                fit = None
            else:
                fit = {"rule": "inner", "lo": 0.5, "hi": 1.7, "exclude": (SHIRT, LONGYI_D, LONGYI_L, NAVY)}
            ring = tm.ring(c, np.array([side, 0, 0]), np.array([0, -1.0, 0]), N_LEG, r, r * 0.95, part, fit)
            prev = np.array([tm.P[i] for i in rings[-1]])
            sh, dr = align(unit(prev - prev.mean(0)), unit(np.array([tm.P[i] for i in ring]) - c))
            rings.append(reorder(ring, sh, dr))
        # ankle and heel rings, then the foot leaves the front of the lower three
        for q, z in enumerate(FOOT_RING_Z):
            c = leg_axis(z, side) + np.array([0, 0.008 + 0.004 * q, 0])
            fit = None if z <= SOLE_Z else {"target": "foot", "rule": "closest"}
            ring = tm.ring(c, np.array([side, 0, 0]), np.array([0, -1.0, 0]), N_LEG, 0.030 + 0.002 * q,
                           0.034 + 0.003 * q, part, fit)
            prev = np.array([tm.P[i] for i in rings[-1]])
            sh, dr = align(unit(prev - prev.mean(0)), unit(np.array([tm.P[i] for i in ring]) - c))
            rings.append(reorder(ring, sh, dr))
        for A_, B_ in zip(rings[:-3], rings[1:-2]):
            tm.bridge(A_, B_, part)
        # front columns: the 5 vertices most toward the toe on the last three rings
        r1, r2, r3 = rings[-3], rings[-2], rings[-1]
        toe = np.array([side * TOE[0], TOE[1], TOE[2]])
        heading = unit((toe - leg_axis(0.07, side)) * np.array([1, 1, 0]))
        P3 = np.array([tm.P[i] for i in r3])
        jc = int(np.argmax(unit(P3 - P3.mean(0)) @ heading))
        cols = [(jc + q) % N_LEG for q in range(-2, 3)]          # 5 vertices = 4 faces wide
        hole_faces = {(c0, c1) for c0, c1 in zip(cols[:-1], cols[1:])}
        for A_, B_ in ((r1, r2), (r2, r3)):
            for i in range(N_LEG):
                j = (i + 1) % N_LEG
                if (i, j) in hole_faces:
                    continue
                tm.face((A_[i], A_[j], B_[j], B_[i]), part)
        foot_hole = np.array([r1[c] for c in cols] + [r2[cols[-1]]] + [r3[c] for c in cols[::-1]] + [r2[cols[0]]])
        tm.P[r2[cols[2]]] = tm.P[r2[cols[2]]] * np.nan                # interior vertex removed
        heel_c = np.array([tm.P[i] for i in r3]).mean(0)
        heel_c[2] = SOLE_Z
        tm.cap(r3, part, centre=heel_c)
        # foot tube (12) toward the toes: designed rings (flat sole, rounded top) sized per station from the
        # generated foot skin's measured width and height; blunt rounded toe end (the fitted wedge is retired)
        hc = np.array([tm.P[i] for i in foot_hole]).mean(0)
        e1 = unit(np.cross(heading, [0, 0, 1.0]))
        if e1 @ np.array([side, 0, 0]) < 0:
            e1 = -e1                                       # e1 = outward (lateral) side of this foot
        fc = T["foot"].m.triangles_center
        fc = fc[np.sign(fc[:, 0]) == side]
        fs = (fc - hc) @ heading
        ft = (fc - hc) @ e1
        L = float((toe - hc) @ heading)
        foot = [foot_hole]
        prof = []
        for fr in FOOT_S:
            m = np.abs(fs - fr * L) < 0.008
            t_lo, t_hi = np.percentile(ft[m], 4), np.percentile(ft[m], 96)
            prof.append([0.5 * (t_lo + t_hi), 0.5 * (t_hi - t_lo), np.percentile(fc[m, 2], 96) - SOLE_Z])
        prof = np.array(prof)
        for k in range(1, len(prof) - 1):                 # light smoothing along the foot
            prof[k] = 0.25 * prof[k - 1] + 0.5 * prof[k] + 0.25 * prof[k + 1]
        stations = [(fr, *pf) for fr, pf in zip(FOOT_S, prof)]
        fr_l, tc_l, w_l, h_l = stations[-1]
        for fr2, k in ((0.975, 0.80), (0.996, 0.50)):       # blunt toe: the tip narrows in plan, like toes
            stations.append((fr2, tc_l, w_l * k, h_l * (0.55 + 0.45 * k)))
        for fr, tcen, wdt, hgt in stations:
            c = hc + heading * (fr * L) + e1 * tcen
            c[2] = SOLE_Z
            ring = tm.ring(c, e1, np.array([0, 0, 1.0]), 12, wdt, hgt, part, None)
            for j, i in enumerate(ring):
                ph = 2 * math.pi * j / 12
                cx, sy = math.cos(ph), math.sin(ph)
                x = math.copysign(abs(cx) ** 0.6, cx) * wdt
                zz = hgt * max(0.0, 0.45 + 0.55 * math.copysign(abs(sy) ** 0.8, sy))
                p_ = c + e1 * x + np.array([0, 0, zz])
                tm.P[i] = p_.copy()
                tm.P0[i] = p_.copy()
            prev = np.array([tm.P[i] for i in foot[-1]])
            sh, dr = align(unit(prev - prev.mean(0)), unit(np.array([tm.P[i] for i in ring]) - c))
            foot.append(reorder(ring, sh, dr))
        for A_, B_ in zip(foot[:-1], foot[1:]):
            tm.bridge(A_, B_, part)
        tip = np.array([tm.P[i] for i in foot[-1]]).mean(0) + heading * 0.003
        tm.cap(foot[-1], part, centre=tip)
        tm.seam_path(list(first) + [first[0]])
        tm.seam_path([r[int(np.argmin([tm.P[i][0] * side for i in r]))] for r in rings[1:-3]])
        tm.seam_path(list(foot_hole) + [foot_hole[0]])
        out[side] = {"rings": rings, "foot": foot, "part": part, "first": first, "foot_profile": np.round(prof, 4).tolist()}
    return {"legs": out, "crotch": crotch}


# ---- topology utilities ---------------------------------------------------------------------------------
def orient(tm: Template, faces: list[int]) -> int:
    """Consistent winding by propagation over shared edges, then each component turned outward by
    the majority of faces whose normal points away from their vertices' cores."""
    from collections import deque
    edge_faces: dict = {}
    for fi in faces:
        f = tm.faces[fi]
        for a, b in zip(f, f[1:] + f[:1]):
            edge_faces.setdefault((min(a, b), max(a, b)), []).append(fi)
    seen: dict = {}
    flips = 0
    for seed in faces:
        if seed in seen:
            continue
        comp = [seed]
        seen[seed] = False
        q = deque([seed])
        while q:
            fi = q.popleft()
            f = tm.faces[fi][::-1] if seen[fi] else tm.faces[fi]
            for a, b in zip(f, f[1:] + f[:1]):
                for gj in edge_faces[(min(a, b), max(a, b))]:
                    if gj == fi or gj in seen:
                        continue
                    g = tm.faces[gj]
                    same = any((g[k], g[(k + 1) % len(g)]) == (a, b) for k in range(len(g)))
                    seen[gj] = same            # same direction on a shared edge -> flip g
                    comp.append(gj)
                    q.append(gj)
        score = 0.0
        for fi in comp:
            f = tm.faces[fi][::-1] if seen[fi] else tm.faces[fi]
            P = np.array([tm.P[i] for i in f])
            if np.isnan(P).any():
                continue
            nrm = np.cross(P[1] - P[0], P[2] - P[0]) + (np.cross(P[2] - P[0], P[3] - P[0]) if len(f) == 4 else 0)
            out = P.mean(0) - np.array([tm.O[i] for i in f]).mean(0)
            score += np.sign(nrm @ out)
        flip_all = score < 0
        for fi in comp:
            if seen[fi] != flip_all:
                tm.faces[fi] = tm.faces[fi][::-1]
                flips += 1
    return flips


def triangulate(tm: Template, faces: list[int]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Polygons -> triangles (quads split on the shorter diagonal). Returns (V, F, used old ids)."""
    tris = []
    for fi in faces:
        f = tm.faces[fi]
        if len(f) == 3:
            tris.append(f)
        else:
            a, b, c, d = f
            if np.linalg.norm(tm.P[a] - tm.P[c]) <= np.linalg.norm(tm.P[b] - tm.P[d]):
                tris += [(a, b, c), (a, c, d)]
            else:
                tris += [(a, b, d), (b, c, d)]
    tris = np.array(tris)
    used = np.unique(tris)
    remap = -np.ones(len(tm.P), int)
    remap[used] = np.arange(len(used))
    return np.array([tm.P[i] for i in used]), remap[tris], used


def mirror_map(tm: Template, ids: list[int]) -> dict:
    from scipy.spatial import cKDTree
    ids = np.array(ids)
    P0 = np.array([tm.P0[i] for i in ids])
    tree = cKDTree(P0)
    d, j = tree.query(P0 * np.array([-1.0, 1, 1]))
    return {int(ids[k]): int(ids[j[k]]) for k in range(len(ids)) if d[k] < 1e-7}


def symmetrize(tm: Template, mm: dict) -> float:
    M = np.array([-1.0, 1, 1])
    newP = {}
    for i, j in mm.items():
        newP[i] = 0.5 * (tm.P[i] + tm.P[j] * M)
    dev = max(np.linalg.norm(tm.P[i] - p) for i, p in newP.items())
    for i, p in newP.items():
        tm.P[i] = p
    return float(dev)


def topo_stats(V: np.ndarray, F: np.ndarray) -> dict:
    m = trimesh.Trimesh(V, F, process=False)
    e = np.sort(m.edges, 1)
    _, cnt = np.unique(e, axis=0, return_counts=True)
    return {"triangles": int(len(F)), "vertices": int(len(V)), "boundary_edges": int((cnt == 1).sum()),
            "non_manifold_edges": int((cnt > 2).sum()),
            "pieces": int(len(trimesh.graph.connected_components(m.face_adjacency, min_len=1)))}


# ---- neck seam: the body's normals take the head's where the two surfaces meet ----------------------------
NECK_BLEND = (0.0015, 0.008)      # body vertices within 1.5 mm of the head skin take its normal; fades out by 8 mm


def match_head_normals(V: np.ndarray, F: np.ndarray, Nw: np.ndarray, Vh: np.ndarray, Fh: np.ndarray) -> tuple[np.ndarray, int]:
    """Blend each body corner normal toward the head skin's smooth normal at the closest head point, so the
    neck (head mesh) and the collar opening (body mesh) shade as one surface."""
    hm = trimesh.Trimesh(Vh, Fh, process=False)
    vn = hm.vertex_normals
    q, d, ti = trimesh.proximity.closest_point(hm, V)
    near = d < NECK_BLEND[1]
    bc = trimesh.triangles.points_to_barycentric(hm.triangles[ti[near]], q[near])
    nh = np.zeros_like(V)
    nh[near] = (vn[Fh[ti[near]]] * bc[:, :, None]).sum(1)
    w = np.clip((NECK_BLEND[1] - d) / (NECK_BLEND[1] - NECK_BLEND[0]), 0.0, 1.0)
    w = w * w * (3 - 2 * w)
    Wc = w[F][:, :, None]
    N = (1 - Wc) * Nw + Wc * nh[F]
    N /= np.linalg.norm(N, axis=2, keepdims=True)
    return N, int(near.sum())


# ---- rigid parts cut from the generated mesh ---------------------------------------------------------------
RIGID_TARGETS = {"collar": 1100, "knot": 600, "flipflop": 700}


def signed_dist(m: trimesh.Trimesh, pts: np.ndarray) -> np.ndarray:
    q, d, ti = trimesh.proximity.closest_point(m, pts)
    return d * np.sign(((pts - q) * m.face_normals[ti]).sum(1))


def cut_rigid(T: dict, tm: Template) -> dict:
    """Collar, knot and flip-flops: faces of the generated mesh that stand off the new body/longyi surface."""
    V, F, lab = T["V"], T["F"], T["lab"]
    cen = V[F].mean(1)
    bV, bF, _ = triangulate(tm, [fi for fi, p in enumerate(tm.fpart) if p == "torso"])
    lV, lF, _ = triangulate(tm, [fi for fi, p in enumerate(tm.fpart) if p == "longyi"])
    body_m, ly_m = trimesh.Trimesh(bV, bF, process=False), trimesh.Trimesh(lV, lF, process=False)
    adj = trimesh.Trimesh(V, F, process=False).face_adjacency
    out = {}

    def components(sel: np.ndarray, min_faces: int) -> np.ndarray:
        ids = np.where(sel)[0]
        pos = -np.ones(len(F), int)
        pos[ids] = np.arange(len(ids))
        e = adj[sel[adj[:, 0]] & sel[adj[:, 1]]]
        g = trimesh.graph.connected_components(pos[e], nodes=np.arange(len(ids)), min_len=1)
        keep = np.zeros(len(F), bool)
        for c in g:
            if len(c) >= min_faces:
                keep[ids[np.asarray(c)]] = True
        return keep

    # collar: shirt faces near the neck that stand off the torso surface (lapels, fall, stand)
    cand = (lab == SHIRT) & (cen[:, 2] > 0.585)
    sd = np.full(len(F), -1.0)
    sd[cand] = signed_dist(body_m, cen[cand])
    collar = components(cand & ((sd > 0.0022) | (cen[:, 2] > TORSO_Z[-1] - 0.004)), 400)
    # knot: longyi faces at the front of the waist that stand off the longyi tube
    cand = np.isin(lab, (LONGYI_D, LONGYI_L)) & (cen[:, 2] > KNOT_Z[0] - 0.02) & (cen[:, 2] < KNOT_Z[1] + 0.01) & (cen[:, 1] < -0.05)
    sd = np.full(len(F), -1.0)
    sd[cand] = signed_dist(ly_m, cen[cand])
    knot = components(cand & (sd > 0.005), 300)
    flip = (lab == NAVY) & (cen[:, 2] < 0.105)
    out["collar"] = decimate_piece(smooth_boundary(V, F[collar], iters=12), F[collar], RIGID_TARGETS["collar"])
    sV, sF, _ = triangulate(tm, [fi for fi, p in enumerate(tm.fpart) if p.startswith("leg")])
    out["flipflop"] = build_flipflops(cen[flip], int(flip.sum()), trimesh.Trimesh(sV, sF, process=False))
    out["knot"] = wrap_knot(V, F[knot], ly_m)
    return out


# flip-flops (designed from measurements of the generated ones: a bevelled sole slab and a thong strap)
FF_HEEL = (0.046, 0.049)               # left heel (normalised x, y); the toe tip is TOE
FF_SOLE_Z = (0.0410, SOLE_Z - 0.0004)  # bottom (measured), top: just under the foot's flat sole
FF_STATIONS = 18                       # outline stations along the foot (each side)
FF_STRAP_W, FF_STRAP_T = 0.0150, 0.0048


def build_flipflops(pts: np.ndarray, n_src: int, skin: trimesh.Trimesh) -> dict:
    """Left flip-flop from the measured navy surface points (face centres), mirrored for the right foot."""
    pts = pts[pts[:, 0] > 0]
    heel = np.array(FF_HEEL)
    h = np.array(TOE[:2]) - heel
    h /= np.linalg.norm(h)
    side = np.array([-h[1], h[0]])                    # +: outer (lateral) side of the left foot
    s = (pts[:, :2] - heel) @ h
    t = (pts[:, :2] - heel) @ side
    z = pts[:, 2]
    sole = z < FF_SOLE_Z[1]
    s0, s1 = np.percentile(s[sole], 0.3), np.percentile(s[sole], 99.7)
    # outline: lateral and medial extremes per station, rounded ends from the stations themselves
    st = np.linspace(s0 + 0.004, s1 - 0.004, FF_STATIONS)
    tl, tm_ = [], []
    for x in st:
        m = sole & (np.abs(s - x) < 0.006)
        tl.append(np.percentile(t[m], 98.5))
        tm_.append(np.percentile(t[m], 1.5))
    tl = np.convolve(np.pad(tl, 1, mode="edge"), [0.25, 0.5, 0.25], "valid")
    tm_ = np.convolve(np.pad(tm_, 1, mode="edge"), [0.25, 0.5, 0.25], "valid")
    ring2 = [(x, y) for x, y in zip(st, tl)]
    mid_toe, half_toe = 0.5 * (tl[-1] + tm_[-1]), 0.5 * (tl[-1] - tm_[-1])
    ring2 += [(st[-1] + (s1 - st[-1]) * math.sin(a), mid_toe + half_toe * math.cos(a)) for a in np.linspace(0, math.pi, 7)[1:-1]]
    ring2 += [(x, y) for x, y in zip(st[::-1], tm_[::-1])]
    mid_h, half_h = 0.5 * (tl[0] + tm_[0]), 0.5 * (tl[0] - tm_[0])
    ring2 += [(st[0] - (st[0] - s0) * math.sin(a), mid_h - half_h * math.cos(a)) for a in np.linspace(0, math.pi, 7)[1:-1]]
    ring2 = np.array(ring2)
    n = len(ring2)
    c2 = ring2.mean(0)
    to3 = lambda q, zz: np.array([*(heel + h * q[0] + side * q[1]), zz])  # noqa: E731
    bev = 0.0022
    levels = [(FF_SOLE_Z[0], -bev), (FF_SOLE_Z[0] + bev, 0.0), (FF_SOLE_Z[1] - bev, 0.0), (FF_SOLE_Z[1], -bev)]
    V, F = [], []
    rings = []
    for zz, inset in levels:
        idx = []
        for q in ring2:
            dq = q - c2
            q2 = q + inset * dq / (np.linalg.norm(dq) + 1e-9)
            idx.append(len(V))
            V.append(to3(q2, zz))
        rings.append(idx)
    for a, b in zip(rings[:-1], rings[1:]):
        for i in range(n):
            j = (i + 1) % n
            F += [(a[i], a[j], b[j]), (a[i], b[j], b[i])]
    cb, ct = len(V), len(V) + 1
    V += [to3(c2, FF_SOLE_Z[0]), to3(c2, FF_SOLE_Z[1])]
    for i in range(n):
        j = (i + 1) % n
        F += [(cb, rings[0][j], rings[0][i]), (ct, rings[-1][i], rings[-1][j])]
    # thong strap: two branches from the sole edges over the foot to the toe post, snapped to the measured strap
    sp = pts[z > 0.066]
    ss, tt = (sp[:, :2] - heel) @ h, (sp[:, :2] - heel) @ side
    post_lo = sp[(ss > np.percentile(ss, 93)) & (sp[:, 2] < 0.078)].mean(0)
    front = ss > np.percentile(ss, 70)                 # where the two branches meet above the toe post
    top = sp[front & (sp[:, 2] > np.percentile(sp[front, 2], 70))].mean(0)
    post_lo[2] = FF_SOLE_Z[1]
    from scipy.spatial import cKDTree
    kd = cKDTree(sp)

    def branch(sign: float) -> np.ndarray:
        m = (np.sign(tt - ((top[:2] - heel) @ side)) == sign) & (sp[:, 2] < 0.074)
        a = sp[m][np.argsort(ss[m])[:max(3, m.sum() // 6)]].mean(0)
        a[2] = FF_SOLE_Z[1] - 0.001
        ctrl = 0.5 * (a + top) + np.array([0, 0, 0.012])
        u = np.linspace(0, 1, 11)[:, None]
        path = (1 - u) ** 2 * a + 2 * u * (1 - u) * ctrl + u ** 2 * top
        for _ in range(3):
            near = sp[kd.query(path[1:-1], k=12)[1]].mean(1)
            path[1:-1] = 0.5 * path[1:-1] + 0.5 * near
            path[1:-1] = 0.5 * path[1:-1] + 0.25 * (path[:-2] + path[2:])
        return lift(path)

    def lift(path: np.ndarray) -> np.ndarray:
        """The strap lies on the new foot: points under its skin move out along the skin normal."""
        for _ in range(3):
            q, _d, ti = trimesh.proximity.closest_point(skin, path)
            nrm = skin.face_normals[ti]
            sd = ((path - q) * nrm).sum(1)
            move = (sd < 0.0008) & (path[:, 2] > FF_SOLE_Z[1] + 0.002)
            path[move] = q[move] + nrm[move] * 0.0008
            path[1:-1] = 0.6 * path[1:-1] + 0.2 * (path[:-2] + path[2:])
        return path

    def ribbon(path: np.ndarray, w: float, th: float) -> None:
        idx = []
        for k, p in enumerate(path):
            tg = unit(path[min(k + 1, len(path) - 1)] - path[max(k - 1, 0)])
            axis = np.array([*(heel + h * ((p[:2] - heel) @ h)), 0.060])
            nrm = unit((p - axis) - ((p - axis) @ tg) * tg)
            bi = np.cross(tg, nrm)
            ring = []
            for a_, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                ring.append(len(V))
                V.append(p + bi * a_ * 0.5 * w + nrm * (b_ * 0.5 * th + 0.5 * th))
            idx.append(ring)
        for a, b in zip(idx[:-1], idx[1:]):
            for i in range(4):
                j = (i + 1) % 4
                F.extend([(a[i], b[i], b[j]), (a[i], b[j], a[j])])
        for ring, flip in ((idx[0], True), (idx[-1], False)):
            q = [(ring[0], ring[1], ring[2]), (ring[0], ring[2], ring[3])]
            F.extend([f[::-1] for f in q] if flip else q)

    ribbon(branch(1.0), FF_STRAP_W, FF_STRAP_T)
    ribbon(branch(-1.0), FF_STRAP_W, FF_STRAP_T)
    post = lift(np.array([top + (post_lo - top) * u for u in np.linspace(0, 1, 4)]))
    ribbon(post, FF_STRAP_W * 0.8, FF_STRAP_T * 1.6)
    V = np.array(V)
    F = np.array(F)
    # outward winding per closed piece by signed volume is unreliable on open ribbons: orient each face away
    # from its piece centre instead
    m = trimesh.Trimesh(V, F, process=False)
    trimesh.repair.fix_normals(m, multibody=True)
    V, F = m.vertices.copy(), m.faces.copy()
    Vr = V * np.array([-1.0, 1, 1])
    return {"V": np.vstack([V, Vr]), "F": np.vstack([F, F[:, ::-1] + len(V)]), "faces_before": n_src}


KNOT_LAT, KNOT_LON = 14, 28


def wrap_knot(V: np.ndarray, Fk: np.ndarray, ly_m: trimesh.Trimesh) -> dict:
    """A designed closed shell (lat-long sphere, poles to the sides) shrink-wrapped from the knot's centre onto
    the generated knot surface; directions that miss it (toward the body) end 4 mm inside the longyi tube."""
    pts = V[np.unique(Fk)]
    c = 0.5 * (pts.min(0) + pts.max(0))
    th = np.linspace(0, math.pi, KNOT_LAT + 2)[1:-1]
    ph = np.linspace(0, 2 * math.pi, KNOT_LON, endpoint=False)
    # pole axis = x (his left-right), so the poles sit at the knot's sides
    D = np.array([[math.cos(t), math.sin(t) * math.cos(p), math.sin(t) * math.sin(p)] for t in th for p in ph]
                 + [[1.0, 0, 0], [-1.0, 0, 0]])
    n = len(D)
    O = np.repeat(c[None], n, 0)
    kc = Caster(V, Fk)
    r, _ = kc.pick(O, D, "outer", np.zeros(n), np.full(n, 0.08))
    miss = np.isnan(r)
    loc, ri, _ = RayMeshIntersector(ly_m).intersects_location(O[miss], D[miss], multiple_hits=False)
    rm = np.full(miss.sum(), np.nan)
    rm[ri] = np.linalg.norm(loc - O[miss][ri], axis=1) + 0.004
    r[miss] = rm
    r[np.isnan(r)] = np.nanmedian(r)
    # faces: quads between rings, fans to the poles
    F = []
    ring = lambda i: i * KNOT_LON + np.arange(KNOT_LON)  # noqa: E731
    for i in range(KNOT_LAT - 1):
        a, b = ring(i), ring(i + 1)
        for j in range(KNOT_LON):
            j2 = (j + 1) % KNOT_LON
            F += [(a[j], b[j], b[j2]), (a[j], b[j2], a[j2])]
    pa, pb = n - 2, n - 1
    a, b = ring(0), ring(KNOT_LAT - 1)
    for j in range(KNOT_LON):
        j2 = (j + 1) % KNOT_LON
        F += [(pa, a[j2], a[j]), (pb, b[j], b[j2])]
    F = np.array(F)
    nb = [[] for _ in range(n)]
    for f in F:
        for x in range(3):
            nb[f[x]] += [f[(x + 1) % 3], f[(x + 2) % 3]]
    nb = [np.unique(q) for q in nb]
    for _ in range(1):                                   # light smoothing of the radius (keeps the two lobes)
        r = 0.75 * r + 0.25 * np.array([r[q].mean() for q in nb])
    # where the rays missed the knot (its back, against the tube) relax harder: no teeth at the side poles
    soft = miss.copy()
    for q in np.where(miss)[0]:
        soft[nb[q]] = True
    for _ in range(8):
        r[soft] = 0.4 * r[soft] + 0.6 * np.array([r[nb[q]].mean() for q in np.where(soft)[0]])
    P = c + D * r[:, None]
    m = trimesh.Trimesh(P, F, process=False)
    if m.volume < 0:
        F = F[:, ::-1]
    return {"V": P, "F": F, "faces_before": int(len(Fk)), "missed_dirs": int(miss.sum())}


def smooth_boundary(V: np.ndarray, F: np.ndarray, iters: int = 10, lam: float = 0.5) -> np.ndarray:
    """Relax the open border of a cut piece along itself (removes the sawtooth a face-level cut leaves)."""
    e = np.sort(np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), 1)
    u, cnt = np.unique(e, axis=0, return_counts=True)
    b = u[cnt == 1]
    nb: dict = {}
    for a_, b_ in b:
        nb.setdefault(a_, []).append(b_)
        nb.setdefault(b_, []).append(a_)
    keys = np.array([k for k, v in nb.items() if len(v) == 2])
    pairs = np.array([nb[k] for k in keys])
    V = V.copy()
    for _ in range(iters):
        V[keys] = (1 - lam) * V[keys] + lam * 0.5 * (V[pairs[:, 0]] + V[pairs[:, 1]])
    return V


def decimate_piece(V: np.ndarray, F: np.ndarray, target: int) -> dict:
    import pymeshlab
    used = np.unique(F)
    remap = -np.ones(len(V), int)
    remap[used] = np.arange(len(used))
    ms = pymeshlab.MeshSet()
    ms.add_mesh(pymeshlab.Mesh(V[used], remap[F]))
    n0 = ms.current_mesh().face_number()
    ms.meshing_remove_duplicate_vertices()
    ms.meshing_decimation_quadric_edge_collapse(targetfacenum=int(target), preservenormal=True, preserveboundary=True,
                                                boundaryweight=2.0, planarquadric=True, qualitythr=0.4, autoclean=True)
    m = ms.current_mesh()
    return {"V": m.vertex_matrix().copy(), "F": m.face_matrix().copy(), "faces_before": int(n0)}


# ---- main --------------------------------------------------------------------------------------------
def longyi_caster(tm: Template, L: dict) -> Caster:
    ids = [fi for fi, p in enumerate(tm.fpart) if p == "longyi"]
    V, F, _ = triangulate(tm, ids)
    return Caster(V, F)


def preview_material(name: str, rgb) -> dict:
    return {"name": name, "pbrMetallicRoughness": {"baseColorFactor": [(c / 255) ** 2.2 for c in rgb] + [1.0],
                                                   "metallicFactor": 0.0, "roughnessFactor": 0.9}, "doubleSided": True}


def fit() -> None:
    stats: dict = {}
    T = load_target()
    tm = Template()
    torso = build_torso(tm, T)
    L = build_longyi(tm, T)
    tor_ids = sorted({i for f, p in zip(tm.faces, tm.fpart) if p == "torso" for i in f})
    st = fit_vertices(tm, T, tor_ids)
    stats["torso_fit"] = {"fitted": st["fitted"], "missed": len(st["missed"]),
                          "repaired": repair(tm, tor_ids, st["missed"], outlier=0.3)}
    stats["longyi_fit"] = fit_longyi(tm, T, L, torso)
    LC = longyi_caster(tm, L)
    hidden = [i for r in range(UNDER_LONGYI_ROWS) for i in torso["grid"][r] if i >= 0]
    stats["pelvis_clamped"] = clamp_inside(tm, T, hidden, LC, INSIDE_MARGIN)
    cl = arm_centreline(T, 1.0)
    arms, hands = {}, {}
    for side in (1.0, -1.0):
        hf = hand_frame(T, cl, side)
        A = build_arm(tm, T, cl, hf, side, torso["holes"][side])
        if side < 0:
            g = torso["grid"]
            rk = {int(g[r, k]): (r, k) for r in range(g.shape[0]) for k in range(g.shape[1]) if g[r, k] >= 0}
            A["forced_hole"] = np.array([g[rk[int(v)][0], (N_TORSO - rk[int(v)][1]) % N_TORSO] for v in arms[1.0]["hole"]])
        st = fit_vertices(tm, T, list(A["hem"]) + [i for r in A["arms"] for i in r])
        stats[f"{A['part']}_fit"] = {"missed": len(st["missed"])}
        stats[f"{A['part']}_fit"]["repaired"] = repair(tm, list(A["hem"]) + [i for r in A["arms"] for i in r],
                                                       st["missed"], outlier=0.25)
        stats[f"{A['part']}_sleeve"] = finish_sleeve(tm, T, A, cl, hf)
        arms[side] = A
        hands[side] = build_hand(tm, hf, A["arms"][-1], side, stats)
    legs = build_legs(tm, T, torso)
    stats["foot_profile_L (centre, half width, height)"] = legs["legs"][1.0]["foot_profile"]
    leg_ids = sorted({i for f, p in zip(tm.faces, tm.fpart) if p.startswith("leg") for i in f
                      if not np.isnan(tm.P[i]).any()})
    st = fit_vertices(tm, T, leg_ids)
    stats["legs_fit"] = {"missed": len(st["missed"]), "repaired": repair(tm, [i for i in leg_ids if tm.fit[i]],
                                                                        st["missed"], outlier=0.3)}
    foot_ids = [i for i in leg_ids if tm.fit[i] is not None and tm.fit[i].get("rule") == "closest"]
    nb = neighbours(tm)
    for _ in range(4):
        newp = {i: 0.5 * tm.P[i] + 0.5 * np.mean([tm.P[j] for j in nb[i]], 0) for i in foot_ids}
        for i, p in newp.items():
            tm.P[i] = p
        fit_vertices(tm, T, foot_ids)
    hidden_leg = [i for i in leg_ids if tm.P[i][2] > 0.15]
    stats["legs_clamped"] = clamp_inside(tm, T, hidden_leg, LC, INSIDE_MARGIN)
    body_faces = [fi for fi, p in enumerate(tm.fpart) if p != "longyi"]
    body_ids = sorted({i for fi in body_faces for i in tm.faces[fi]})
    mm = mirror_map(tm, body_ids)
    stats["mirror_pairs"] = len(mm)
    M_ = np.array([-1.0, 1, 1])
    devs = sorted(((float(np.linalg.norm(tm.P[i] - tm.P[j] * M_)) * 1418.14 / 2, tm.part[i]) for i, j in mm.items()), reverse=True)
    worst: dict = {}
    for dv, pt in devs:
        worst[pt] = max(worst.get(pt, 0.0), round(dv, 1))
    stats["asymmetry_by_part_mm"] = worst
    stats["symmetrize_max_move_mm"] = round(symmetrize(tm, mm) * 1418.14, 2)
    stats["flipped_faces"] = orient(tm, list(range(len(tm.faces))))
    quads = sum(len(f) == 4 for f in tm.faces)
    stats["polygons"] = {"quads": quads, "triangles": len(tm.faces) - quads}
    rigid = cut_rigid(T, tm)
    for k, v in rigid.items():
        stats[f"rigid_{k}"] = {"faces_cut": v["faces_before"], **topo_stats(v["V"], v["F"])}
    np.savez(OUT / "rigid.npz", **{f"{k}_{a}": v[a] for k, v in rigid.items() for a in ("V", "F")})
    np.savez(OUT / "template.npz", P=np.array(tm.P), O=np.array(tm.O), P0=np.array(tm.P0),
             faces=np.array([list(f) + [-1] * (4 - len(f)) for f in tm.faces]), fpart=np.array(tm.fpart),
             seams=np.array(sorted(tm.seams)))
    prims = []
    for name, sel, rgb in (("Student_Body", lambda p: p != "longyi", (236, 170, 125)),
                           ("Student_Longyi", lambda p: p == "longyi", (90, 140, 70))):
        ids = [fi for fi, p in enumerate(tm.fpart) if sel(p)]
        V, F, _ = triangulate(tm, ids)
        stats[name] = topo_stats(V, F)
        Nw = corner_normals(V, F, 89.0)   # one smooth surface; hems carry their own edge loops
        if name == "Student_Body":
            Nw, stats["neck_normals_matched_vertices"] = match_head_normals(V, F, Nw, T["Vh"], T["Fh"])
        pos, nrm, _, tri = split_vertices(V, F, np.zeros((len(F), 3, 2)), Nw)
        prims.append({"name": name, "POSITION": to_game(pos), "NORMAL": n_game(nrm), "indices": tri,
                      "material": preview_material(name, rgb), "image": None})
    for k, rgb in (("collar", (246, 240, 228)), ("knot", (90, 140, 70)), ("flipflop", (40, 50, 90))):
        V, F = rigid[k]["V"], rigid[k]["F"]
        Nw = corner_normals(V, F, 50.0)
        pos, nrm, _, tri = split_vertices(V, F, np.zeros((len(F), 3, 2)), Nw)
        prims.append({"name": f"Student_{k.capitalize()}", "POSITION": to_game(pos), "NORMAL": n_game(nrm), "indices": tri,
                      "material": preview_material(k, rgb), "image": None})
    write_glb(OUT / "preview_parts.glb", prims)
    from glb_tools import merge
    merge([(OUT / "preview_parts.glb", ["Student_Body", "Student_Longyi", "Student_Collar", "Student_Knot", "Student_Flipflop"]),
           (ROOT / "Art" / "Blockout" / "stage5" / "warmth" / "warm_a.glb",
            ["Student_HeadSkin", "Student_Ear_R", "Student_Ear_L", "Student_FaceOverlay", "Student_Hair", "Student_HairTuft"])],
          OUT / "preview.glb")
    (OUT / "stats_fit.json").write_text(json.dumps(stats, indent=2, default=float), encoding="utf-8")
    print(json.dumps(stats, indent=1, default=float))


# ---- bake: UVs, colour transfer, fills, Warm A, final GLBs ------------------------------------------------
BLENDER = Path("C:/Program Files/Blender Foundation/Blender 5.3/blender.exe")
ATLAS_PX = 2048
WARM_A = (244, 172, 122)
SKIN_4A = (236, 162, 112)
HEAD_NODES = ["Student_HeadSkin", "Student_Ear_R", "Student_Ear_L", "Student_FaceOverlay", "Student_Hair", "Student_HairTuft"]
HEM_Z = LONGYI_Z[-1]
# island size per tag (texel density relative to the baked, visible surface)
SCALE = {"bake": 1.0, "shirt": 1.0, "tuck": 0.25, "skin": 0.5, "hand": 0.6, "foot": 0.5, "hidden": 0.25, "navy": 0.3}
SKIN_TAGS = ("skin", "hand", "foot", "hidden")
# hooks (defaults = Stage 6 exactly; stage6b_body.py changes them)
NAME = "student_stage6"          # output file prefix
PACK_MARGIN = 0.004              # UV island margin passed to stage6_bake.py
TUCK_FILL = True                 # longyi rows under the shirt hem: flat waistband green ("tuck")
NECK_SKIN_RULE = "rows"          # "rows": every neck row is skin; "visible": only where the generated outer layer is skin
NECK_TAG_HOOK = None            # callable(polygon vertices) -> tag; overrides NECK_SKIN_RULE when set
SRC_LONGYI_EXTRA = None          # f(pos, nrm, uv, tri) -> same, extra triangles for the longyi bake source
ATLAS_HOOK = None                # f(atlas float HxWx3, ctx dict) -> atlas, after the flat fills (before margins, Warm A)


def to_blender(Pn: np.ndarray) -> np.ndarray:
    g = to_game(Pn)
    return np.stack([g[:, 0], -g[:, 2], g[:, 1]], 1)


def lowpoly_objects(T: dict) -> dict:
    """The three exported objects from the fitted template and the rigid parts (normalised frame).
    Each: V, polys (list of vertex lists), tag per polygon, smart flag per polygon, seams, crease."""
    tp = np.load(OUT / "template.npz")
    rg = np.load(OUT / "rigid.npz")
    P, faces, fpart = tp["P"], tp["faces"], tp["fpart"]
    seams = {tuple(x) for x in tp["seams"].tolist()}

    def compact(poly_ids: list, extra: list) -> dict:
        polys = [[int(v) for v in faces[i] if v >= 0] for i in poly_ids]
        used = sorted({v for f in polys for v in f})
        remap = {v: k for k, v in enumerate(used)}
        V = P[used]
        polys = [[remap[v] for v in f] for f in polys]
        sm = [(remap[a], remap[b]) for a, b in seams if a in remap and b in remap]
        parts = [str(fpart[i]) for i in poly_ids]
        smart = [0] * len(polys)
        for name, (Vr, Fr) in extra:
            off = len(V)
            V = np.vstack([V, Vr])
            polys += [[int(a) + off for a in f] for f in Fr]
            parts += [name] * len(Fr)
            smart += [1] * len(Fr)
        assert not np.isnan(V).any()
        return {"V": V, "polys": polys, "part": parts, "smart": smart, "seams": sm}

    ids = np.arange(len(faces))
    body = compact([i for i in ids if fpart[i] != "longyi"], [("collar", (rg["collar_V"], rg["collar_F"]))])
    ly = compact([i for i in ids if fpart[i] == "longyi"], [("knot", (rg["knot_V"], rg["knot_F"]))])
    ff = {"V": rg["flipflop_V"], "polys": rg["flipflop_F"].tolist(), "part": ["flipflop"] * len(rg["flipflop_F"]),
          "smart": [1] * len(rg["flipflop_F"]), "seams": []}
    # longyi: one seam down the back centre column (x = 0, behind)
    Vl = ly["V"]
    back = set(np.where((np.abs(Vl[:, 0]) < 1e-6) & (Vl[:, 1] > 0))[0].tolist())
    for f in ly["polys"]:
        for a, b in zip(f, f[1:] + f[:1]):
            if a in back and b in back:
                ly["seams"].append((a, b))
    # nearest class of the generated surface (longyi cloth excluded) at every body vertex
    keep = ~np.isin(T["lab"], (LONGYI_D, LONGYI_L))
    src = trimesh.Trimesh(T["V"], T["F"][keep], process=False)
    _, _, ti = trimesh.proximity.closest_point(src, body["V"])
    vlab = T["lab"][keep][ti]
    neck_z = TORSO_Z[-HEAD_ROWS - 1] - 0.001
    vis_R = RayMeshIntersector(src) if NECK_SKIN_RULE == "visible" else None

    def neck_tag(p: np.ndarray) -> str:
        """Stage 6: skin. "visible": the label of the generated surface a ray from 8 mm outside meets first; at
        the back and sides that is the shirt's collar base (or nothing: the generated neck was removed there)."""
        if NECK_TAG_HOOK is not None:
            return NECK_TAG_HOOK(p)
        if vis_R is None:
            return "skin"
        c = p.mean(0)
        nrm = unit(np.cross(p[1] - p[0], p[2] - p[0]))
        _, _, ti = vis_R.intersects_location([c + nrm * 0.008], [-nrm], multiple_hits=False)
        if len(ti):
            return "skin" if T["lab"][keep][ti[0]] == SKIN else "shirt"
        return "skin" if c[1] < 0 else "shirt"

    for ob in (body, ly, ff):
        tags = []
        for f, prt in zip(ob["polys"], ob["part"]):
            zc = ob["V"][f][:, 2].mean()
            skin_vote = ob is body and prt != "collar" and np.mean(vlab[f] == SKIN) > 0.5
            if prt == "flipflop":
                tags.append("navy")
            elif prt.startswith("hand"):
                tags.append("hand")
            elif TUCK_FILL and prt == "longyi" and zc > WAIST_VISIBLE_Z:
                tags.append("tuck")                       # rows under the shirt hem: the generated longyi has no cloth there
            elif prt == "pelvis" or (prt.startswith("leg") and zc > HEM_Z + 0.004) or (prt == "torso" and zc < TORSO_Z[2] - 0.001):
                tags.append("hidden")
            elif prt.startswith("leg") and zc < 0.100:
                tags.append("foot")
            elif prt == "torso" and TORSO_Z[2] - 0.001 < zc < TORSO_Z[3] + 0.001:
                tags.append("shirt")                      # the hem lip under the shirt edge
            elif prt == "torso" and zc > neck_z:
                tags.append(neck_tag(ob["V"][f]))         # neck rows on the head
            elif skin_vote:
                tags.append("skin")                       # arms, shins, collar-opening skin
            else:
                tags.append("bake")
        ob["tag"] = tags
        # extra seams where the island scale or the unwrap method changes
        ef: dict = {}
        for fi, f in enumerate(ob["polys"]):
            for a, b in zip(f, f[1:] + f[:1]):
                ef.setdefault((min(a, b), max(a, b)), []).append(fi)
        have = {tuple(sorted(e)) for e in ob["seams"]}
        for e, fs in ef.items():
            if len(fs) == 2 and (ob["tag"][fs[0]] != ob["tag"][fs[1]] or ob["smart"][fs[0]] != ob["smart"][fs[1]]):
                have.add(e)
        ob["seams"] = sorted(have)
    return {"Student_Body": body, "Student_Longyi": ly, "Student_FlipFlops": ff}


def fan(polys: list) -> tuple[np.ndarray, np.ndarray]:
    """Triangles (fan per polygon) and, for each, the loop index of each corner."""
    tris, lidx = [], []
    k = 0
    for f in polys:
        for i in range(1, len(f) - 1):
            tris.append((f[0], f[i], f[i + 1]))
            lidx.append((k, k + i, k + i + 1))
        k += len(f)
    return np.array(tris), np.array(lidx)


def recolour(px: np.ndarray, rgb) -> np.ndarray:
    """stage5_head.warmth's skin recolour (only texels near the 4A skin colour move)."""
    w = np.clip(1 - np.abs(px - np.array(SKIN_4A)).max(-1) / 60.0, 0, 1)[..., None]
    return np.clip(px + (np.array(rgb) - np.array(SKIN_4A)) * w, 0, 255).round().astype(np.uint8)


def bake() -> None:
    import io
    import subprocess

    from PIL import Image, ImageDraw
    stats: dict = {}
    T = load_target()
    obs = lowpoly_objects(T)
    stats["face_tags"] = {n: {t: ob["tag"].count(t) for t in sorted(set(ob["tag"]))} for n, ob in obs.items()}
    names = list(obs)
    npz = {"names": np.array(names)}
    for n, ob in obs.items():
        npz[f"{n}_V"] = to_blender(ob["V"])
        npz[f"{n}_counts"] = np.array([len(f) for f in ob["polys"]])
        npz[f"{n}_loops"] = np.array([v for f in ob["polys"] for v in f])
        npz[f"{n}_seams"] = np.array(ob["seams"], int).reshape(-1, 2)
        npz[f"{n}_smart"] = np.array(ob["smart"])
        npz[f"{n}_scale"] = np.array([SCALE[t] for t in ob["tag"]])
        npz[f"{n}_bake"] = np.array(int(n != "Student_FlipFlops"))
    np.savez(OUT / "lowpoly.npz", **npz)
    work = OUT / "bake"
    work.mkdir(exist_ok=True)
    # bake sources: the generated body split by its texture class, so the longyi only sees longyi cloth (not
    # the shirt above it or the hands beside it) and the body never picks up longyi green
    from stage5_head import material_copy
    js, bin_ = _split(SRC5)
    node = next(n for n in js["nodes"] if n.get("name") == "Student_Body")
    mat0, png0 = material_copy(js, bin_, js["meshes"][node["mesh"]]["primitives"][0]["material"])
    bsrc = read(SRC5)["Student_Body"][0]
    tri = bsrc["indices"].reshape(-1, 3)
    T0 = T
    for tag, sel in (("body", ~np.isin(T0["lab"], (LONGYI_D, LONGYI_L))), ("longyi", np.isin(T0["lab"], (LONGYI_D, LONGYI_L)))):
        sp, sn, su, st = bsrc["POSITION"], bsrc["NORMAL"], bsrc["TEXCOORD_0"], tri[sel]
        if tag == "longyi" and SRC_LONGYI_EXTRA is not None:
            sp, sn, su, st = SRC_LONGYI_EXTRA(sp, sn, su, st)
        write_glb(work / f"src_{tag}.glb", [{"name": "Student_Body", "POSITION": sp, "NORMAL": sn,
                                             "TEXCOORD_0": su, "indices": st, "material": mat0, "image": png0}])
    r = subprocess.run([str(BLENDER), "--background", "--factory-startup", "--python",
                        str(ROOT / "Art" / "Scripts" / "stage6_bake.py"), "--", str(OUT / "lowpoly.npz"),
                        str(work / "src_body.glb"), str(work / "src_longyi.glb"), str(work), str(ATLAS_PX), str(PACK_MARGIN)],
                       capture_output=True, text=True)
    if "STAGE6_BAKE" not in r.stdout:
        print(r.stdout[-4000:], r.stderr[-4000:])
        raise SystemExit("bake failed")
    uvd = np.load(work / "uv.npz")
    atlas = np.asarray(Image.open(work / "bake_raw.png").convert("RGB")).astype(float)
    # fill colours measured on the generated texture
    G = read(SRC5)
    b = G["Student_Body"][0]
    f = b["indices"].reshape(-1, 3)
    Vt, Ft = weld(b["POSITION"].astype(np.float64), f)
    UVt = b["TEXCOORD_0"].astype(np.float64)[f].mean(1)
    tex = np.asarray(Image.open(io.BytesIO(_img_of(SRC5, "Student_Body"))).convert("RGB")).astype(float)
    col = tex[np.clip((UVt[:, 1] % 1) * tex.shape[0], 0, tex.shape[0] - 1).astype(int),
              np.clip((UVt[:, 0] % 1) * tex.shape[1], 0, tex.shape[1] - 1).astype(int)]
    lab = np.argmin(((col[:, None, :] - CLASS_RGB[None]) ** 2).sum(2), 1)
    cen = Vt[Ft].mean(1)
    forearm = (lab == SKIN) & (np.abs(cen[:, 0]) > 0.16) & (cen[:, 2] > 0.40) & (cen[:, 2] < 0.50)
    body_skin = np.median(col[forearm], 0)
    navy = np.median(col[lab == NAVY], 0)
    shirt = np.median(col[(lab == SHIRT) & (cen[:, 2] > 0.47) & (cen[:, 2] < 0.55) & (cen[:, 1] < -0.04)], 0)
    tuck = np.median(col[np.isin(lab, (LONGYI_D, LONGYI_L)) & (cen[:, 2] > 0.40) & (cen[:, 2] < 0.43)], 0)   # waistband
    # warm_a: every skin part takes the approved head skin (4A base, then the Warm A shift), so the hands, arms,
    # neck and feet match the face; original: the generated body's own skin, no shift
    variants = {"warm_a": {"skin": np.array(SKIN_4A, float), "navy": navy, "shirt": shirt, "tuck": tuck},
                "original": {"skin": body_skin, "navy": navy, "shirt": shirt, "tuck": tuck}}
    stats["fill_rgb"] = {v: {k: np.round(c).tolist() for k, c in f.items()} for v, f in variants.items()}
    stats["generated_body_skin_rgb"] = np.round(body_skin).tolist()
    H = W_ = ATLAS_PX
    cover = Image.new("L", (W_, H), 0)
    masks = {k: Image.new("L", (W_, H), 0) for k in ("skin", "navy", "shirt", "tuck")}
    dc = ImageDraw.Draw(cover)
    dm = {k: ImageDraw.Draw(m) for k, m in masks.items()}
    tri_uv = {}
    for n, ob in obs.items():
        uv = uvd[f"{n}_uv"]
        tris, lidx = fan(ob["polys"])
        tag_t = np.repeat(np.array(ob["tag"]), [len(p) - 2 for p in ob["polys"]])
        tri_uv[n] = (tris, uv[lidx])
        for t_uv, tg in zip(uv[lidx], tag_t):
            pts = [(float(u * W_), float((1 - v) * H)) for u, v in t_uv]
            dc.polygon(pts, fill=255, outline=255)
            key = "skin" if tg in SKIN_TAGS else tg
            if key in dm:
                dm[key].polygon(pts, fill=255, outline=255)
    from scipy import ndimage
    cov = np.asarray(cover) > 0
    fmask = {k: np.asarray(m) > 0 for k, m in masks.items()}
    filled = np.zeros_like(cov)
    for m in fmask.values():
        filled |= m
    # texels the bake rays missed (left magenta, the sentinel stage6_bake.py fills first) take the nearest baked colour
    R_, G_, B_ = atlas[..., 0], atlas[..., 1], atlas[..., 2]
    magenta = (R_ > 120) & (B_ > 120) & (G_ < np.minimum(R_, B_) - 60) & (np.abs(R_ - B_) < 50)   # no palette colour is
    miss = cov & ~filled & ((atlas.max(-1) < 10) | magenta)
    stats["bake_missed_texels_pct"] = round(100.0 * miss.sum() / max(cov.sum(), 1), 2)
    if miss.any():
        _, (iy, ix) = ndimage.distance_transform_edt(miss | ~cov | filled, return_indices=True)   # baked texels only
        atlas[miss] = atlas[iy[miss], ix[miss]]
    stats["uv_coverage_pct"] = round(100.0 * cov.mean(), 1)
    stats["uv_coverage_baked_detail_pct"] = round(100.0 * (cov & ~filled).mean(), 1)

    def finish(fills: dict) -> np.ndarray:
        a = atlas.copy()
        for k, m in fmask.items():
            a[m] = fills[k]
        if ATLAS_HOOK is not None:
            a = ATLAS_HOOK(a, {"obs": obs, "uvd": uvd, "cov": cov, "fmask": fmask, "fills": fills, "px": ATLAS_PX})
        known = cov.copy()
        for _ in range(8):                               # 8 px averaged margin, then every empty texel takes the nearest
            grown = ndimage.binary_dilation(known) & ~known
            if not grown.any():
                break
            acc = np.zeros_like(a)
            cnt = np.zeros(known.shape)
            for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
                sh = np.roll(np.roll(known, dy, 0), dx, 1)
                acc += np.roll(np.roll(a, dy, 0), dx, 1) * sh[..., None]
                cnt += sh
            a[grown] = acc[grown] / np.maximum(cnt[grown], 1)[:, None]
            known |= grown
        _, (iy, ix) = ndimage.distance_transform_edt(~known, return_indices=True)   # island colour (mip-maps)
        a[~known] = a[iy[~known], ix[~known]]
        # Cycles anti-aliases partial hits at island edges against the magenta sentinel, so a few texels are
        # sentinel blends (e.g. 218,50,180) that the strict test above misses; the margin then spreads them.
        # Replace every magenta-hued texel with its nearest clean one. The palette has no magenta.
        R, G, B = a[..., 0], a[..., 1], a[..., 2]
        bad = (R > 100) & (B > 100) & (G < np.minimum(R, B) - 40)
        if bad.any():
            _, (iy, ix) = ndimage.distance_transform_edt(bad, return_indices=True)
            a[bad] = a[iy[bad], ix[bad]]
        print("sentinel blends replaced", int(bad.sum()))
        return a.round().clip(0, 255).astype(np.uint8)

    original = finish(variants["original"])
    warm = recolour(finish(variants["warm_a"]).astype(float), WARM_A)
    for img_arr in (original, warm):
        q = img_arr.astype(int)
        assert not ((q[..., 0] > 100) & (q[..., 2] > 100) & (q[..., 1] < np.minimum(q[..., 0], q[..., 2]) - 40)).any()
    Image.fromarray(original).save(OUT / f"{NAME}_atlas_original.png")
    Image.fromarray(warm).save(OUT / f"{NAME}_atlas_warm_a.png")
    # meshes: corner normals, neck match, split, GLB
    crease = {"Student_Body": 89.0, "Student_Longyi": 89.0, "Student_FlipFlops": 50.0}
    rigid_crease = {"collar": 60.0, "knot": 89.0}
    for tag, img_arr, head_src in (("warm_a", warm, ROOT / "Art" / "Blockout" / "stage5" / "warmth" / "warm_a.glb"),
                                   ("original", original, SRC5)):
        buf = io.BytesIO()
        Image.fromarray(img_arr).save(buf, "PNG", optimize=True)
        prims = []
        for n, ob in obs.items():
            tris, uvw = tri_uv[n]
            Vn = ob["V"]
            Nw = corner_normals(Vn, tris, crease[n])
            part_t = np.repeat(np.array(ob["part"]), [len(p) - 2 for p in ob["polys"]])
            for rp, ang in rigid_crease.items():
                sel = part_t == rp
                if sel.any():
                    Nw[sel] = corner_normals(Vn, tris[sel], ang)
            if n == "Student_Body":
                Nw, k = match_head_normals(Vn, tris, Nw, T["Vh"], T["Fh"])
                stats["neck_normals_matched_vertices"] = k
            uv_gl = uvw.copy()
            uv_gl[..., 1] = 1.0 - uv_gl[..., 1]
            pos, nrm, uvo, tri = split_vertices(Vn, tris, uv_gl, Nw)
            prims.append({"name": n, "POSITION": to_game(pos), "NORMAL": n_game(nrm), "TEXCOORD_0": uvo, "indices": tri})
            if tag == "warm_a":
                stats[n] = {"polygons": len(ob["polys"]), "quads": sum(len(p) == 4 for p in ob["polys"]),
                            "triangles": int(len(tris)), "gpu_vertices": int(len(pos)), "mesh_vertices": int(len(Vn)),
                            "parts": sorted(set(ob["part"]))}
        mat = {"name": "Student_Body_Atlas", "pbrMetallicRoughness": {"metallicFactor": 0.0, "roughnessFactor": 0.85}}
        tmp = OUT / f"_body_{tag}.glb"
        write_shared(tmp, prims, mat, buf.getvalue())
        from glb_tools import merge
        out = OUT / (f"{NAME}.glb" if tag == "warm_a" else f"{NAME}_original_colour.glb")
        merge([(tmp, names), (head_src, HEAD_NODES)], out)
        tmp.unlink()
    stats["material_count_body_and_clothing"] = 1
    stats["atlas_px"] = ATLAS_PX
    (OUT / "stats_bake.json").write_text(json.dumps(stats, indent=2, default=float), encoding="utf-8")
    print(json.dumps(stats, indent=1, default=float))


# ---- ears: minimal isolated flare so the sideburn lock tips stop crossing the ear tops ---------------------
EAR_FLARE_MM = (0.0, 0.5, 1.0, 1.5, 2.0, 2.5)
EAR_REACH = 0.012                 # game m: vertices this far from the head skin move fully; the root stays


def ear_flare(head_glb: Path, delta: float) -> dict:
    """Ear vertex positions (game frame) pushed outward (+-x) by delta x a weight that grows from 0 at the
    head skin to 1 at EAR_REACH from it; the ear root (inside the head) does not move."""
    G = read(head_glb)
    hs = G["Student_HeadSkin"][0]
    head = trimesh.Trimesh(hs["POSITION"].astype(np.float64), hs["indices"].reshape(-1, 3), process=False)
    out = {}
    for name in ("Student_Ear_L", "Student_Ear_R"):
        P = G[name][0]["POSITION"].astype(np.float64)
        _, dist, _ = trimesh.proximity.closest_point(head, P)
        inside = head.ray.contains_points(P) if head.is_watertight else np.zeros(len(P), bool)
        w = np.where(inside, 0.0, np.clip(dist / EAR_REACH, 0, 1))
        w = w * w * (3 - 2 * w)
        side = 1.0 if P[:, 0].mean() > 0 else -1.0
        Q = P.copy()
        Q[:, 0] += side * delta * w
        out[name] = Q
    return out


def ears() -> None:
    from stage5_head import seg_cross
    src = ROOT / "Art" / "Blockout" / "stage5" / "warmth" / "warm_a.glb"
    G = read(src)
    hair = trimesh.util.concatenate([trimesh.Trimesh(G[n][0]["POSITION"].astype(np.float64), G[n][0]["indices"].reshape(-1, 3),
                                                     process=False) for n in ("Student_Hair", "Student_HairTuft")])
    res = []
    for mm in EAR_FLARE_MM:
        Q = ear_flare(src, mm / 1000.0)
        n = 0
        for name, P in Q.items():
            em = trimesh.Trimesh(P, G[name][0]["indices"].reshape(-1, 3), process=False)
            n += len(seg_cross(hair, em)) + len(seg_cross(em, hair))
        moved = max(float(np.abs(Q[k] - G[k][0]["POSITION"]).max()) for k in Q)
        res.append({"flare_mm": mm, "ear_hair_crossings": n, "max_vertex_move_mm": round(moved * 1000, 2)})
        print(res[-1])
    (OUT / "ears.json").write_text(json.dumps(res, indent=2), encoding="utf-8")


def patch_positions(src: Path, new_pos: dict, out: Path) -> None:
    """Copy a GLB, replacing only the POSITION data (same count, float32) of the named nodes."""
    import struct
    js, bin_ = _split(src)
    b = bytearray(bin_)
    for node in js["nodes"]:
        if node.get("name") in new_pos and "mesh" in node:
            prim = js["meshes"][node["mesh"]]["primitives"][0]
            a = js["accessors"][prim["attributes"]["POSITION"]]
            bv = js["bufferViews"][a["bufferView"]]
            arr = new_pos[node["name"]].astype(np.float32)
            assert len(arr) == a["count"] and not bv.get("byteStride")
            off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
            b[off:off + arr.nbytes] = arr.tobytes()
            a["min"], a["max"] = arr.min(0).tolist(), arr.max(0).tolist()
    jb = json.dumps(js, separators=(",", ":")).encode()
    jb += b" " * ((-len(jb)) % 4)
    with open(out, "wb") as fh:
        fh.write(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(jb) + 8 + len(b)))
        fh.write(struct.pack("<I4s", len(jb), b"JSON"))
        fh.write(jb)
        fh.write(struct.pack("<I4s", len(b), b"BIN\0"))
        fh.write(bytes(b))


def checks() -> None:
    """Intersections in the final GLB (edges of one part through the surface of another), by pair."""
    from stage5_head import seg_cross
    G = read(OUT / f"{NAME}.glb")

    def mesh(name: str, sel=None) -> trimesh.Trimesh:
        p = G[name][0]
        F = p["indices"].reshape(-1, 3)
        V = p["POSITION"].astype(np.float64)
        if sel is not None:
            F = F[sel(V[F].mean(1))]
        return trimesh.Trimesh(V, F, process=False)

    yhem = (HEM_Z - 0.041) * S1_GAME
    ylip = (TORSO_Z[3] + 0.002 - 0.041) * S1_GAME
    body_vis = mesh("Student_Body", lambda c: c[:, 1] < yhem)                      # below the longyi hem
    arms = mesh("Student_Body", lambda c: np.abs(c[:, 0]) > 0.16)                  # arms and hands
    torso_up = mesh("Student_Body", lambda c: (c[:, 1] > ylip) & (np.abs(c[:, 0]) < 0.16))
    ly = mesh("Student_Longyi")
    hair = trimesh.util.concatenate([mesh("Student_Hair"), mesh("Student_HairTuft")])
    head = mesh("Student_HeadSkin")
    ff = mesh("Student_FlipFlops")
    out = {}
    for label, a, b in (("arms_hands x longyi", arms, ly), ("legs_feet_below_hem x longyi", body_vis, ly),
                        ("torso_above_hem x longyi", torso_up, ly), ("feet x flipflops", body_vis, ff),
                        ("hair x body", hair, mesh("Student_Body")), ("head_skin x body", head, mesh("Student_Body"))):
        n = len(seg_cross(a, b)) + len(seg_cross(b, a))
        out[label] = n
        print(label, n)
    (OUT / "checks.json").write_text(json.dumps(out, indent=2), encoding="utf-8")


S1_GAME = 1.41814


def write_shared(path: Path, prims: list[dict], material: dict, png: bytes) -> None:
    """Like stage5_head.write_glb, but every primitive uses one material and one embedded atlas."""
    import struct
    js: dict = {"asset": {"version": "2.0", "generator": "stage6_body"}, "scene": 0, "scenes": [{"nodes": []}],
                "nodes": [], "meshes": [], "accessors": [], "bufferViews": [], "materials": [], "textures": [],
                "images": [], "samplers": [], "buffers": []}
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

    js["images"].append({"bufferView": add(png), "mimeType": "image/png", "name": "student_body_atlas"})
    js["samplers"].append({"magFilter": 9729, "minFilter": 9987})
    js["textures"].append({"source": 0, "sampler": 0})
    m = json.loads(json.dumps(material))
    m["pbrMetallicRoughness"]["baseColorTexture"] = {"index": 0}
    js["materials"].append(m)
    for p in prims:
        attrs = {"POSITION": acc(p["POSITION"].astype(np.float32), "VEC3", 5126, 34962, True),
                 "NORMAL": acc(p["NORMAL"].astype(np.float32), "VEC3", 5126, 34962),
                 "TEXCOORD_0": acc(p["TEXCOORD_0"].astype(np.float32), "VEC2", 5126, 34962)}
        ind = acc(p["indices"].astype(np.uint32).ravel(), "SCALAR", 5125, 34963)
        js["meshes"].append({"name": p["name"], "primitives": [{"attributes": attrs, "indices": ind, "material": 0}]})
        js["nodes"].append({"name": p["name"], "mesh": len(js["meshes"]) - 1})
        js["scenes"][0]["nodes"].append(len(js["nodes"]) - 1)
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


if __name__ == "__main__":
    {"fit": fit, "bake": bake, "ears": ears, "checks": checks}[sys.argv[1] if len(sys.argv) > 1 else "fit"]()
