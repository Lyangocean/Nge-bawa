"""Stage 6B: final visual and technical corrections to the Stage 6 body and clothing. Isolated: writes only
Art/Blockout/stage6b/. Stage 6 files are not touched; stage6_body.py is reused with its hooks and a few of its
functions replaced here.

    uv run --no-project --python 3.12 --with numpy --with scipy --with trimesh --with embreex --with pymeshlab
        --with networkx --with rtree --with pillow --with shapely python Art/Scripts/stage6b_body.py <mode>

modes:
  fit      template + rigid parts with the 6B changes                 -> stage6b/template.npz, rigid.npz, preview.glb
  bake     UVs, bake, fills, toe lines, GLBs (stage6_body.bake + hooks) -> student_stage6b*.glb, atlases
  post     face overlay (alpha blend, colour bleed under alpha), sideburn-trim variant
  checks   intersections                                               -> checks.json

Changes (root causes in Art/Blockout/stage6b/report.md):
  P1  neck rows: shirt only below the designed collar's edge at their angle, skin elsewhere (Stage 6 painted every
      neck row skin, so a skin band showed under the back of the collar); waistband rows under the shirt hem bake
      from the longyi cloth continued upward, with the generated cloth's torn top edge removed from the bake
      source (no flat strip, no jagged line); dark-lilac sentinel blends replaced (lilac_blends); knot: cube-sphere
      shell + fold-over relaxation (the lat-long poles folded inward = the dark hole); collar: designed quad strip
      shaped from the generated collar (designed_collar; the decimated cut had debris and the remesh, attempt 2,
      came out non-orientable); UV margin 0.004 -> 0.008; face overlay alpha blend (MASK + mipmaps broke the
      smile into dots).
  P2  longyi: rows moved onto the two measured waistband roll edges, two columns straddle the measured front
      flap edge (same topology); sleeve: one extra ring per arm so the rolled cuff's top edge has a step.
  P3  palm width 0.94 -> 0.85 (-9.6%); toe gaps painted on the foot texture; sideburn-trim variant (separate
      GLB, the main candidate keeps the approved hair).
"""
from __future__ import annotations

import io
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np
import trimesh
from trimesh.ray.ray_pyembree import RayMeshIntersector

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage6_body as s  # noqa: E402
from glb_tools import _split, read  # noqa: E402

ROOT = s.ROOT
OUT = ROOT / "Art" / "Blockout" / "stage6b"
OUT.mkdir(parents=True, exist_ok=True)
s.OUT = OUT
s.NAME = "student_stage6b"
s.PALM_W = 0.85
s.PACK_MARGIN = 0.008
s.TUCK_FILL = False
s.SCALE["foot"] = 1.0                       # toe lines need texels (was 0.5)

N = s.N_LONGYI
EPS_ROLL = 0.0020                          # rows 2 mm above and below each measured roll edge (1.1 mm caught only half the step)
FLAP_DELTA = math.radians(1.0)             # columns 1 degree either side of the measured flap edge
FLAP_COLS = (N - 4, N - 3)                 # -30 and -22.5 degrees: the two columns nearest the edge
FLAP_TOP = 0.376                           # the flap edge runs from the hem up to the lower roll
ROLL_ROWS = {"up": (6, 7), "lo": (9, 10)}  # LONGYI_Z rows 4..13 are re-planned per column (see z_plan)
MEASURED: dict = {}


def ldir(th: float) -> np.ndarray:
    return np.array([math.sin(th), -math.cos(th), 0.0])


# ---- longyi measurements -------------------------------------------------------------------------------
def measure_longyi(T: dict) -> dict:
    """Two waistband roll edges per column (z where the outer radius drops going up) and the front flap edge
    angle as a function of z, from the generated longyi."""
    th = 2 * math.pi * np.arange(N) / N
    Z = np.arange(0.362, 0.432, 0.001)
    R = np.full((len(Z), N), np.nan)
    D = np.array([ldir(t) for t in th])
    for i, z in enumerate(Z):
        O = np.tile([0.0, s.LONGYI_AXIS_Y, z], (N, 1))
        R[i], _ = T["body"].pick(O, D, "outer", np.full(N, 0.03), np.full(N, 0.25), exclude=(s.SKIN, s.SHIRT, s.NAVY))
    g = np.diff(R, axis=0)                                  # r(z + 1 mm) - r(z): negative at an edge
    g = np.nan_to_num(g, nan=0.0)
    g = (np.roll(g, 1, 0) + 2 * g + np.roll(g, -1, 0)) / 4
    zc = 0.5 * (Z[1:] + Z[:-1])
    lo, up, ok = np.zeros(N), np.zeros(N), np.zeros(N, bool)
    deg = np.degrees(np.angle(np.exp(1j * th)))
    knot = (deg > -42) & (deg < 18)                         # the knot hides the rolls at the front
    for k in range(N):
        order = np.argsort(g[:, k])
        a = order[0]
        b = next((j for j in order[1:] if abs(zc[j] - zc[a]) >= 0.008), None)
        if b is None or knot[k] or g[a, k] > -0.0012 or g[b, k] > -0.0008:
            continue
        lo[k], up[k] = sorted((zc[a], zc[b]))
        ok[k] = True
    idx = np.where(ok)[0]
    for arr in (lo, up):
        arr[~ok] = np.interp(np.where(~ok)[0], idx, arr[ok], period=N)
        arr[:] = (np.roll(arr, 1) + 2 * arr + np.roll(arr, -1)) / 4
    # flap edge: angle of the largest outward jump between -45 and -12 degrees, per z, then a line in z
    zs = np.arange(0.17, 0.37, 0.01)
    angs = np.radians(np.arange(-45, -12, 0.25))
    Dd = np.array([ldir(a) for a in angs])
    edge = []
    for z in zs:
        O = np.tile([0.0, s.LONGYI_AXIS_Y, z], (len(angs), 1))
        r, _ = T["body"].pick(O, Dd, "outer", np.full(len(angs), 0.03), np.full(len(angs), 0.25),
                              exclude=(s.SKIN, s.SHIRT, s.NAVY))
        dr = np.diff(np.nan_to_num(r, nan=np.nanmedian(r)))
        j = int(np.argmax(dr))
        edge.append((z, 0.5 * (angs[j] + angs[j + 1]), float(dr[j])))
    E = np.array(edge)
    fit_ = np.polyfit(E[:, 0], E[:, 1], 1)
    out = {"lo": lo, "up": up, "edge_ok_columns": int(ok.sum()), "flap_line": fit_,
           "flap_jump_mm": round(float(np.median(E[:, 2])) * 1000, 1),
           "flap_angle_deg": [round(float(np.degrees(np.polyval(fit_, z))), 1) for z in (0.17, 0.27, 0.36)]}
    MEASURED.update(out)
    return out


def z_plan(M: dict) -> list[np.ndarray]:
    """Per row, per column z. Rows 0-3 and 14+ as Stage 6; rows 4-13 placed around the two roll edges:
    0.434 | 2 rows | up+e, up-e | 1 row | lo+e, lo-e | 3 rows | 0.352."""
    Zr = [np.full(N, z) for z in s.LONGYI_Z]
    top, bot = s.LONGYI_Z[3], s.LONGYI_Z[14]
    up, lo = M["up"], M["lo"]
    a, b, c, d = up + EPS_ROLL, up - EPS_ROLL, lo + EPS_ROLL, lo - EPS_ROLL
    seg = [(top, a, 2, 4), (b, c, 1, 8), (d, bot, 3, 11)]
    Zr[6], Zr[7], Zr[9], Zr[10] = a, b, c, d
    for z0, z1, n, first in seg:
        for q in range(n):
            f = (q + 1) / (n + 1)
            Zr[first + q] = (1 - f) * np.asarray(z0) + f * np.asarray(z1)
    for r in range(len(Zr) - 1):
        assert (Zr[r] > Zr[r + 1] + 0.0005).all(), r
    return Zr


def col_angle(k: int, z: float, M: dict) -> float:
    th = 2 * math.pi * k / N
    if k not in FLAP_COLS or z > FLAP_TOP + 0.012:
        return th
    e = float(np.polyval(M["flap_line"], min(z, FLAP_TOP)))
    target = e - FLAP_DELTA if k == FLAP_COLS[0] else e + FLAP_DELTA
    th = math.atan2(math.sin(th), math.cos(th))
    w = 1.0 if z <= FLAP_TOP else 1.0 - (z - FLAP_TOP) / 0.012
    return th + w * (target - th)


def build_longyi(tm: s.Template, T: dict) -> dict:
    M = measure_longyi(T)
    Zr = z_plan(M)
    rows = []
    for ri in range(len(s.LONGYI_Z)):
        row = []
        for k in range(N):
            z = float(Zr[ri][k])
            core = np.array([0.0, s.LONGYI_AXIS_Y, z])
            row.append(tm.v(core + 0.1 * ldir(col_angle(k, z, M)), core, "longyi", None))
        rows.append(np.array(row))
    dz = np.array([0, 0, 0.001])
    hem_rim = np.array([tm.v(tm.P[rows[-1][k]] - dz, tm.O[rows[-1][k]], "longyi", None) for k in range(N)])
    hem_in = np.array([tm.v(tm.P[rows[-1][k]] - 2 * dz, tm.O[rows[-1][k]], "longyi", None) for k in range(N)])
    top_rim = np.array([tm.v(tm.P[rows[0][k]] + dz, tm.O[rows[0][k]], "longyi", None) for k in range(N)])
    top_in = np.array([tm.v(tm.P[rows[0][k]] + 2 * dz, tm.O[rows[0][k]], "longyi", None) for k in range(N)])
    seq = [top_in, top_rim] + rows + [hem_rim, hem_in]
    for a, b in zip(seq[:-1], seq[1:]):
        tm.bridge(a, b, "longyi")
    return {"rows": rows, "hem_rim": hem_rim, "hem_in": hem_in, "top_rim": top_rim, "top_in": top_in, "seq": seq}


def fit_longyi(tm: s.Template, T: dict, L: dict, torso: dict) -> dict:
    """Stage 6's fit_longyi with per-vertex heights (the rows are no longer flat) and no smoothing across the
    roll-edge rows or the flap-edge columns (that smoothing is what softened them)."""
    stats = {"knot_columns_replaced": 0, "waistband_columns_tucked": 0}
    g = torso["grid"]

    def shirt_r(k: int, z: float) -> float:
        ang = k / N * s.N_TORSO
        k0 = int(math.floor(ang)) % s.N_TORSO
        f = ang - math.floor(ang)
        o = np.array([0.0, s.LONGYI_AXIS_Y, z])
        rs = []
        for row_i in (s.UNDER_LONGYI_ROWS, s.UNDER_LONGYI_ROWS + 1):
            a, b = tm.P[g[row_i, k0]], tm.P[g[row_i, (k0 + 1) % s.N_TORSO]]
            p = (1 - f) * a + f * b
            rs.append((np.linalg.norm((p - o)[:2]), p[2]))
        (r0, z0), (r1_, z1) = rs
        u = float(np.clip((z - z0) / (z1 - z0), 0.0, 1.0))
        return (1 - u) * r0 + u * r1_

    for row in L["rows"]:
        O = np.array([tm.O[i] for i in row])
        D = np.array([s.unit(tm.P[i] - tm.O[i]) for i in row])
        r1, _ = T["body"].pick(O, D, "outer", np.full(len(row), 0.04), np.full(len(row), 0.2),
                               exclude=(s.SKIN, s.SHIRT, s.NAVY))
        good = ~np.isnan(r1)
        r1[~good] = np.interp(np.where(~good)[0], np.where(good)[0], r1[good], period=len(row))
        med = s.envelope(r1)
        psi = np.array([math.atan2(d[0], -d[1]) for d in D])
        front = np.cos(psi) > math.cos(math.radians(55))
        z = O[:, 2]
        knot = (r1 > med + 0.012) & front & (s.KNOT_Z[0] <= z) & (z <= s.KNOT_Z[1])
        r2 = r1.copy()
        r2[knot] = med[knot]
        stats["knot_columns_replaced"] += int(knot.sum())
        for k, i in enumerate(row):
            tm.P[i] = O[k] + D[k] * r2[k]
    ref = next(row for row in L["rows"] if tm.O[row[0]][2] <= s.WAIST_VISIBLE_Z)
    for row in L["rows"]:
        z = tm.O[row[0]][2]
        if z <= s.WAIST_VISIBLE_Z:
            break
        for k, i in enumerate(row):
            o = tm.O[i]
            d = s.unit(tm.P[i] - o)
            r_ref = np.linalg.norm(tm.P[ref[k]] - tm.O[ref[k]])
            r = min(r_ref, shirt_r(k, z) - 0.0015)
            stats["waistband_columns_tucked"] += int(np.linalg.norm(tm.P[i] - o) > r + 1e-4)
            tm.P[i] = o + d * r
    keep_sharp = {ri for v in ROLL_ROWS.values() for ri in v}
    ids = [i for ri, row in enumerate(L["rows"][1:-1], 1) for k, i in enumerate(row)
           if tm.O[i][2] < s.WAIST_VISIBLE_Z and ri not in keep_sharp
           and not (k in FLAP_COLS and tm.O[i][2] < FLAP_TOP + 0.012)]
    s.smooth_radial(tm, ids, lam=0.15, iters=1)
    last, prev = L["rows"][-1], L["rows"][-3]
    for k in range(N):
        o, p = tm.O[last[k]], tm.P[last[k]]
        d = s.unit(p - o)
        r = np.linalg.norm(p - o)
        tm.P[L["hem_rim"][k]] = o + d * (r - 0.0035) + np.array([0, 0, -0.0012])
        tm.O[L["hem_rim"][k]] = o
        pi = tm.P[prev[k]]
        oi = tm.O[prev[k]]
        tm.P[L["hem_in"][k]] = oi + s.unit(pi - oi) * (np.linalg.norm(pi - oi) - 0.006)
        tm.O[L["hem_in"][k]] = oi
    top = L["rows"][0]
    for k in range(N):
        o, p = tm.O[top[k]], tm.P[top[k]]
        d = s.unit(p - o)
        r = np.linalg.norm(p - o)
        tm.P[L["top_rim"][k]] = o + d * (r - 0.0020) + np.array([0, 0, 0.0025])
        tm.P[L["top_in"][k]] = o + d * (r - 0.0060) + np.array([0, 0, -0.0010])
        tm.O[L["top_rim"][k]] = tm.O[L["top_in"][k]] = o
    # measured step sizes after the fit (mm, median over the visible columns)
    def step(ra: int, rb: int) -> float:
        return round(float(np.median([np.linalg.norm(tm.P[L["rows"][rb][k]] - tm.O[L["rows"][rb][k]])
                                      - np.linalg.norm(tm.P[L["rows"][ra][k]] - tm.O[L["rows"][ra][k]])
                                      for k in range(N) if not (-42 < math.degrees(math.atan2(math.sin(2 * math.pi * k / N), math.cos(2 * math.pi * k / N))) < 18)])) * 1000, 1)
    stats["roll_step_mm"] = {"upper": step(ROLL_ROWS["up"][0], ROLL_ROWS["up"][1]), "lower": step(ROLL_ROWS["lo"][0], ROLL_ROWS["lo"][1])}
    fl = [np.linalg.norm(tm.P[L["rows"][r][FLAP_COLS[1]]] - tm.O[L["rows"][r][FLAP_COLS[1]]])
          - np.linalg.norm(tm.P[L["rows"][r][FLAP_COLS[0]]] - tm.O[L["rows"][r][FLAP_COLS[0]]]) for r in range(16, 26)]
    stats["flap_step_mm"] = round(float(np.median(fl)) * 1000, 1)
    stats["measured"] = {k: (v.tolist() if isinstance(v, np.ndarray) else v) for k, v in MEASURED.items()
                         if k in ("edge_ok_columns", "flap_jump_mm", "flap_angle_deg")}
    stats["roll_edge_z_range"] = {"lower": [round(float(MEASURED["lo"].min()), 4), round(float(MEASURED["lo"].max()), 4)],
                                  "upper": [round(float(MEASURED["up"].min()), 4), round(float(MEASURED["up"].max()), 4)]}
    return stats


# ---- sleeve: one extra ring so the rolled cuff's top edge is a step ---------------------------------------
CUFF_RINGS = (-0.0165, -0.0125)            # metres before the hem: sleeve just above the cuff edge, cuff top
s.SLEEVE_STEPS = (0.30, 0.55) + CUFF_RINGS


def finish_sleeve(tm: s.Template, T: dict, A: dict, cl: dict, hf: dict) -> dict:
    side = A["side"]
    hole, hem = A["hole"], A["hem"]
    HP = np.array([tm.P[i] for i in hole])
    EP = np.array([tm.P[i] for i in hem])
    th, _, _ = s.axis_coords(cl, side, HP, s.T_HEM)
    te, _, _ = s.axis_coords(cl, side, EP, s.T_HEM)

    def polar(P, t):
        out = []
        for p, tt in zip(P, t):
            c = s.arm_point(cl, tt, side)
            _, e1, e2 = s.arm_frame(tt, cl, hf, side)
            q = p - c
            out.append((math.atan2(q @ e2, q @ e1), math.hypot(q @ e1, q @ e2)))
        return np.array(out)

    ph = polar(HP, th)
    pe = polar(EP, te)
    best = (1e9, 0, 1)
    n = len(hole)
    for dr in (1, -1):
        for sh in range(n):
            idx = (sh + dr * np.arange(n)) % n
            e = np.abs(np.angle(np.exp(1j * (ph[idx, 0] - pe[:, 0])))).sum()
            if e < best[0]:
                best = (e, sh, dr)
    idx = (best[1] + best[2] * np.arange(n)) % n
    if A.get("forced_hole") is not None:
        pos = {int(v): k for k, v in enumerate(hole)}
        idx = np.array([pos[int(v)] for v in A["forced_hole"]])
    hole, HP, th, ph = hole[idx], HP[idx], th[idx], ph[idx]
    dphi = np.angle(np.exp(1j * (pe[:, 0] - ph[:, 0])))
    ids, cuff = [], []
    for f, ring in zip(s.SLEEVE_STEPS, A["sleeves"]):
        for j, i in enumerate(ring):
            fj = f if f >= 0 else 1.0 + f / max(te[j] - th[j], 1e-3)
            t = (1 - fj) * th[j] + fj * te[j]
            phi = ph[j, 0] + fj * dphi[j]
            r = (1 - fj) * ph[j, 1] + fj * pe[j, 1]
            c = s.arm_point(cl, t, side)
            _, e1, e2 = s.arm_frame(t, cl, hf, side)
            d = math.cos(phi) * e1 + math.sin(phi) * e2
            tm.O[i] = c
            tm.P[i] = c + d * r
            tm.fit[i] = {"rule": "outer", "lo": 0.7, "hi": 1.3}
            ids.append(i)
            if f < 0:
                cuff.append(i)
    tm.bridge(hole, A["sleeves"][0], A["part"])
    st = s.fit_vertices(tm, T, ids)
    nfix = s.repair(tm, ids, st["missed"], outlier=0.2)
    s.smooth_radial(tm, [i for i in ids if i not in set(cuff)], lam=0.35, iters=2)
    for i_h, i_r in zip(A["hem"], A["rim"]):
        o = tm.O[i_h]
        d = s.unit(tm.P[i_h] - o)
        rh = np.linalg.norm(tm.P[i_h] - o)
        tm.P[i_r] = o + d * (rh - 0.006) + 0.0025 * s.arm_tangent_from(tm, A)
        tm.O[i_r] = o
    A["hole"] = hole
    ra = np.array([np.linalg.norm(tm.P[i] - tm.O[i]) for i in A["sleeves"][-2]])
    rb = np.array([np.linalg.norm(tm.P[i] - tm.O[i]) for i in A["sleeves"][-1]])
    return {"sleeve_missed": len(st["missed"]), "repaired": nfix, "angle_match_rad": round(float(best[0]) / n, 3),
            "cuff_step_mm": {"median": round(float(np.median(rb - ra)) * 1000, 1), "max": round(float((rb - ra).max()) * 1000, 1)}}


# ---- knot: cube-sphere shell (no poles) -------------------------------------------------------------------
KNOT_CUBE = 8


def cube_sphere(n: int) -> tuple[np.ndarray, np.ndarray]:
    """Unit directions and outward quads of a cube-sphere (equal-angle grid on each face)."""
    key: dict = {}
    P: list = []
    Q: list = []
    g = np.tan(np.linspace(-1, 1, n + 1) * math.pi / 4)
    for ax in range(3):
        for sg in (1.0, -1.0):
            b, c = [a for a in range(3) if a != ax]
            ids = np.zeros((n + 1, n + 1), int)
            for i in range(n + 1):
                for j in range(n + 1):
                    p = np.zeros(3)
                    p[ax], p[b], p[c] = sg, g[i], g[j]
                    p /= np.linalg.norm(p)
                    k = tuple(np.round(p, 6))
                    if k not in key:
                        key[k] = len(P)
                        P.append(p)
                    ids[i, j] = key[k]
            for i in range(n):
                for j in range(n):
                    q = [ids[i, j], ids[i + 1, j], ids[i + 1, j + 1], ids[i, j + 1]]
                    P_ = np.array([P[x] for x in q])
                    if np.cross(P_[1] - P_[0], P_[2] - P_[0]) @ P_.mean(0) < 0:
                        q = q[::-1]
                    Q.append(q)
    return np.array(P), np.array(Q)


def wrap_knot(V: np.ndarray, Fk: np.ndarray, ly_m: trimesh.Trimesh) -> dict:
    """Stage 6's knot wrap on a cube-sphere (Stage 6's lat-long poles folded inward), then relaxation of any
    face that still turns inward."""
    pts = V[np.unique(Fk)]
    c = 0.5 * (pts.min(0) + pts.max(0))
    D, Q = cube_sphere(KNOT_CUBE)
    n = len(D)
    O = np.repeat(c[None], n, 0)
    kc = s.Caster(V, Fk)
    r, _ = kc.pick(O, D, "outer", np.zeros(n), np.full(n, 0.08))
    miss = np.isnan(r)
    loc, ri, _ = RayMeshIntersector(ly_m).intersects_location(O[miss], D[miss], multiple_hits=False)
    rm = np.full(miss.sum(), np.nan)
    rm[ri] = np.linalg.norm(loc - O[miss][ri], axis=1) + 0.004
    r[miss] = rm
    r[np.isnan(r)] = np.nanmedian(r)
    F = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]])
    nb = [set() for _ in range(n)]
    for q in Q:
        for a_, b_ in zip(q, np.roll(q, -1)):
            nb[a_].add(b_)
            nb[b_].add(a_)
    nb = [np.array(sorted(x)) for x in nb]
    r = 0.75 * r + 0.25 * np.array([r[q].mean() for q in nb])
    soft = miss.copy()
    for q in np.where(miss)[0]:
        soft[nb[q]] = True
    for _ in range(8):
        r[soft] = 0.4 * r[soft] + 0.6 * np.array([r[nb[q]].mean() for q in np.where(soft)[0]])

    def inward(r_: np.ndarray) -> np.ndarray:
        P_ = c + D * r_[:, None]
        t = P_[F]
        fn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        return (fn * D[F].mean(1)).sum(1) <= 0
    bad0 = int(inward(r).sum())
    it = 0
    while inward(r).any() and it < 40:
        vs = np.unique(F[inward(r)])
        vs = np.unique(np.concatenate([vs] + [nb[v] for v in vs]))
        r[vs] = 0.5 * r[vs] + 0.5 * np.array([r[nb[v]].mean() for v in vs])
        it += 1
    P = c + D * r[:, None]
    m = trimesh.Trimesh(P, F, process=False)
    if m.volume < 0:
        F = F[:, ::-1]
    return {"V": P, "F": F, "faces_before": int(len(Fk)), "missed_dirs": int(miss.sum()),
            "inward_faces_before_relax": bad0, "inward_faces_after": int(inward(r).sum()), "relax_iterations": it}


# ---- collar: debris out, non-manifold edges repaired, isotropic remesh ------------------------------------
def repair_collar(V: np.ndarray, F: np.ndarray, target: int) -> dict:
    import pymeshlab
    used = np.unique(F)
    remap = -np.ones(len(V), int)
    remap[used] = np.arange(len(used))
    ms = pymeshlab.MeshSet()
    ms.add_mesh(pymeshlab.Mesh(V[used], remap[F]))
    n0 = ms.current_mesh().face_number()
    ms.meshing_remove_duplicate_vertices()
    ms.meshing_remove_duplicate_faces()
    ms.meshing_remove_connected_component_by_face_number(mincomponentsize=60)
    ms.meshing_repair_non_manifold_edges()
    ms.meshing_repair_non_manifold_vertices()
    ms.meshing_remove_connected_component_by_face_number(mincomponentsize=60)
    m = ms.current_mesh()
    base = (m.vertex_matrix().copy(), m.face_matrix().copy())
    area = trimesh.Trimesh(*base, process=False).area
    L = math.sqrt(4 * area / target / math.sqrt(3))
    for _ in range(4):                       # the remesher overshoots the count: scale the edge length to the target
        ms = pymeshlab.MeshSet()
        ms.add_mesh(pymeshlab.Mesh(*base))
        ms.meshing_isotropic_explicit_remeshing(iterations=8, targetlen=pymeshlab.PureValue(L), featuredeg=35.0,
                                                checksurfdist=True, maxsurfdist=pymeshlab.PureValue(0.0012))
        ms.meshing_remove_connected_component_by_face_number(mincomponentsize=60)
        m = ms.current_mesh()
        nf = m.face_number()
        if abs(nf - target) < 0.12 * target:
            break
        L *= math.sqrt(nf / target)
    return {"V": m.vertex_matrix().copy(), "F": m.face_matrix().copy(), "faces_before": int(n0), "edge_len": L}


# ---- designed collar (attempt 3: replaces the remeshed generated collar) ---------------------------------
COLLAR_FRONT_SPAN = 70.0                   # degrees from the front centre on each side with dense columns (the points)
COLLAR_FRONT_STEP = 3.0                    # their spacing, degrees
COLLAR_BACK_COLS = 16                      # columns around the back
COLLAR_FALL = 5                            # fall rows (outer face, edge to the fold)
COLLAR_T = 0.0022                          # normalised cloth thickness (~3 mm in game)
COLLAR_OFF = 0.0004                        # the fall sits this far outside the generated surface (bake rays start outside)
COLLAR_META: dict = {}


def collar_edge(cols: np.ndarray, zb: np.ndarray) -> np.ndarray:
    """The collar's lower edge as straight cuts through measured control points (the raw per-angle edge is
    noisy at the points): front centre, the notch (highest edge point 25-50 degrees out), the point (lowest
    edge point 45-80 degrees out), and the band height at the back (median, 95-265 degrees). Per side."""
    back = float(np.median(zb[(cols > 95) & (cols < 265)]))
    ctrl = [(cols[0], zb[0])]
    for lo, hi, pick in ((25, 50, np.argmax), (45, 80, np.argmin)):
        m = np.where((cols >= lo) & (cols <= hi))[0]
        k = m[pick(zb[m])]
        ctrl.append((cols[k], zb[k]))
    ctrl += [(95.0, back), (265.0, back)]
    right = []
    for lo, hi, pick in ((280, 315, np.argmin), (310, 335, np.argmax)):
        m = np.where((cols >= lo) & (cols <= hi))[0]
        k = m[pick(zb[m])]
        right.append((cols[k], zb[k]))
    ctrl += right + [(cols[-1], zb[-1])]
    a, z = np.array(ctrl).T
    COLLAR_META["edge_control_points"] = [(round(float(x), 1), round(float(y), 4)) for x, y in ctrl]
    return np.interp(cols, a, z)


def designed_collar(V: np.ndarray, F: np.ndarray, body_m: trimesh.Trimesh) -> dict:
    """A quad strip shaped from the generated collar: for every angle around the neck axis, the outermost
    generated surface gives the fall (edge to fold); the fold turns inward and a short stand drops inside it;
    one underside row gives the fall edge its thickness. One orientable strip (disk topology), so it unwraps
    as one UV island along its length and deforms predictably. Stored as triangles (quads split on one
    diagonal; the review wireframe rejoins them)."""
    tgt = trimesh.Trimesh(V, F, process=False)
    R = RayMeshIntersector(tgt)
    P = tgt.vertices[np.unique(F)]
    A = np.c_[2 * P[:, 0], 2 * P[:, 1], np.ones(len(P))]
    cx, cy, _ = np.linalg.lstsq(A, (P[:, :2] ** 2).sum(1), rcond=None)[0]       # neck axis (circle fit)
    th = np.radians(np.arange(0.0, 360.0, 1.0))
    zs = np.arange(P[:, 2].min() - 0.002, P[:, 2].max() + 0.002, 0.0005)
    ti, zi = np.meshgrid(np.arange(len(th)), np.arange(len(zs)), indexing="ij")
    org = np.c_[np.full(ti.size, cx), np.full(ti.size, cy), zs[zi.ravel()]]
    D = np.c_[np.sin(th), -np.cos(th), np.zeros_like(th)][ti.ravel()]
    loc, ri, _ = R.intersects_location(org, D, multiple_hits=True)
    rad = np.full(ti.size, np.nan)
    np.fmax.at(rad, ri, np.einsum("ij,ij->i", loc - org[ri], D[ri]))               # outermost hit per ray
    rad = rad.reshape(ti.shape)
    cover = (~np.isnan(rad)).sum(1) >= 6                                            # >= 3 mm of collar at this angle
    cnt = (~np.isnan(rad)).sum(1)
    print("collar coverage (samples of 0.5 mm) by angle", {a: int(cnt[a % 360]) for a in range(-60, 61, 5)},
          "axis", round(float(cx), 4), round(float(cy), 4), "z range", round(float(zs[0]), 3), round(float(zs[-1]), 3))
    # the front opening: the uncovered run that contains the front (0 degrees); the strip spans the rest
    run = np.where(~cover)[0]
    lo_, hi_ = 0, 0
    while not cover[(lo_ - 1) % 360] and lo_ > -180:
        lo_ -= 1
    while not cover[(hi_ + 1) % 360] and hi_ < 180:
        hi_ += 1
    a0, a1 = hi_ + 1, 360 + lo_ - 1                                                 # degrees, his left tip -> right tip
    # columns: dense where the collar points are (front 70 degrees each side), sparse around the back
    f0, f1 = a0 + COLLAR_FRONT_SPAN, a1 - COLLAR_FRONT_SPAN
    cols = np.r_[np.arange(a0, f0, COLLAR_FRONT_STEP), np.linspace(f0, f1, COLLAR_BACK_COLS + 1),
                 np.arange(f1, a1, COLLAR_FRONT_STEP)[1:], a1]
    zt, zb, rt, rb, fall_r = [], [], [], [], []
    fz = np.linspace(0, 1, COLLAR_FALL + 1)
    for a in cols:
        k = int(round(a)) % 360
        ks = [(k + d) % 360 for d in (-1, 0, 1)]
        rr = np.nanmax(rad[ks], 0)
        ok = ~np.isnan(rr)
        z_ok = zs[ok]
        top, bot = z_ok.max(), z_ok.min()
        zt.append(top)
        zb.append(bot)
        zk = bot + (top - 0.6 * COLLAR_T - bot) * fz                                 # fall rows, edge -> fold
        fall_r.append(np.interp(zk, z_ok, rr[ok]))
    zt, zb, fall_r = np.array(zt), np.array(zb), np.array(fall_r)

    def smooth(x: np.ndarray, it: int = 3) -> np.ndarray:
        x = x.copy()
        for _ in range(it):
            x[1:-1] = 0.25 * x[:-2] + 0.5 * x[1:-1] + 0.25 * x[2:]
        return x
    zt = smooth(zt, 1)
    zb_s = collar_edge(cols, zb)
    fall_r = np.stack([smooth(fall_r[:, j], 1) for j in range(fall_r.shape[1])], 1) + COLLAR_OFF
    rows = []
    for c, a in enumerate(cols):
        t = math.radians(a)
        d = np.array([math.sin(t), -math.cos(t), 0.0])
        top, bot = zt[c], zb_s[c]
        zk = bot + (top - 0.6 * COLLAR_T - bot) * fz
        rk = fall_r[c]
        h_st = float(np.clip(0.45 * (top - bot), 0.004, 0.012))
        r_ap = rk[-1] - 0.6 * COLLAR_T
        r_st = rk[-1] - 1.3 * COLLAR_T
        prof = [(rk[0] - COLLAR_T, bot + COLLAR_T)] + list(zip(rk, zk)) +                [(r_ap, top), (r_st, top - 0.6 * COLLAR_T), (r_st, top - h_st)]
        rows.append([np.array([cx, cy, 0.0]) + r * d + np.array([0, 0, z]) for r, z in prof])
    G = np.array(rows)                                                              # (cols, rows, 3)
    nc, nr = G.shape[:2]
    # keep the fall clear of the torso (1 mm): each column moves out along its radial direction as a whole
    fall = G[:, 1:COLLAR_FALL + 2].reshape(-1, 3)
    push = np.clip(0.001 - s.signed_dist(body_m, fall), 0, None).reshape(nc, -1).max(1)
    for c, a in enumerate(cols):
        t = math.radians(a)
        G[c] += np.array([math.sin(t), -math.cos(t), 0.0]) * push[c]
    Vc = G.reshape(-1, 3)
    idx = np.arange(nc * nr).reshape(nc, nr)
    quads = np.array([[idx[i, j], idx[i + 1, j], idx[i + 1, j + 1], idx[i, j + 1]]
                      for i in range(nc - 1) for j in range(nr - 1)])
    # outward normals on the fall
    q = quads[(np.arange(len(quads)) % (nr - 1)) == COLLAR_FALL // 2]
    n = np.cross(Vc[q[:, 1]] - Vc[q[:, 0]], Vc[q[:, 3]] - Vc[q[:, 0]])
    out_dir = Vc[q].mean(1) - np.c_[np.full(len(q), cx), np.full(len(q), cy), Vc[q].mean(1)[:, 2]]
    if (np.einsum("ij,ij->i", n, out_dir) < 0).mean() > 0.5:
        quads = quads[:, ::-1]
    Fc = np.concatenate([quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]])
    Fc = Fc.reshape(2, -1, 3).transpose(1, 0, 2).reshape(-1, 3)                     # keep each quad's pair adjacent
    COLLAR_META.update({"axis": (float(cx), float(cy)), "cols_deg": cols.tolist(), "z_edge": zb_s.tolist(),
                        "z_top": zt.tolist()})
    (OUT / "collar_meta.json").write_text(json.dumps(COLLAR_META, indent=1), encoding="utf-8")
    m = trimesh.Trimesh(Vc, Fc, process=False)
    return {"V": Vc, "F": Fc, "faces_before": int(len(F)), "quads": int(len(quads)), "winding_consistent": bool(m.is_winding_consistent),
            "front_opening_deg": [int(lo_), int(hi_)], "push_mm_max_game": round(float(push.max()) * 1000 * s.S1_GAME, 2)}


def cut_rigid(T: dict, tm: s.Template) -> dict:
    """Stage 6's cut_rigid with the designed collar strip (designed_collar) instead of the decimated cut."""
    V, F, lab = T["V"], T["F"], T["lab"]
    cen = V[F].mean(1)
    bV, bF, _ = s.triangulate(tm, [fi for fi, p in enumerate(tm.fpart) if p == "torso"])
    lV, lF, _ = s.triangulate(tm, [fi for fi, p in enumerate(tm.fpart) if p == "longyi"])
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

    cand = (lab == s.SHIRT) & (cen[:, 2] > 0.585)
    sd = np.full(len(F), -1.0)
    sd[cand] = s.signed_dist(body_m, cen[cand])
    collar = components(cand & ((sd > 0.0022) | (cen[:, 2] > s.TORSO_Z[-1] - 0.004)), 400)
    cand = np.isin(lab, (s.LONGYI_D, s.LONGYI_L)) & (cen[:, 2] > s.KNOT_Z[0] - 0.02) & (cen[:, 2] < s.KNOT_Z[1] + 0.01) & (cen[:, 1] < -0.05)
    sd = np.full(len(F), -1.0)
    sd[cand] = s.signed_dist(ly_m, cen[cand])
    knot = components(cand & (sd > 0.005), 300)
    flip = (lab == s.NAVY) & (cen[:, 2] < 0.105)
    out["collar"] = designed_collar(V, F[collar], body_m)   # attempt 3; repair_collar (attempt 2) was non-orientable
    print("designed collar", {k: v for k, v in out["collar"].items() if k not in ("V", "F")})
    sV, sF, _ = s.triangulate(tm, [fi for fi, p in enumerate(tm.fpart) if p.startswith("leg")])
    out["flipflop"] = s.build_flipflops(cen[flip], int(flip.sum()), trimesh.Trimesh(sV, sF, process=False))
    out["knot"] = wrap_knot(V, F[knot], ly_m)
    return out


s.build_longyi = build_longyi
s.fit_longyi = fit_longyi
s.finish_sleeve = finish_sleeve
s.wrap_knot = wrap_knot
s.cut_rigid = cut_rigid


# ---- bake hooks ------------------------------------------------------------------------------------------
TUCK_BAND = (0.4155, s.WAIST_VISIBLE_Z)    # the visible band just under the hem, continued upward


def longyi_extra(pos: np.ndarray, nrm: np.ndarray, uv: np.ndarray, tri: np.ndarray) -> tuple:
    """The rows under the shirt hem have no generated cloth to bake from: copy the band just below the hem
    upward twice (the cloth, not the knot), so the bake continues the check pattern under the hem."""
    S = s.S1_GAME
    y0, y1 = ((np.array(TUCK_BAND) - 0.041) * S)
    c = pos[tri].mean(1)
    band = (c[:, 1] > y0) & (c[:, 1] < y1) & ~((np.abs(c[:, 0]) < 0.07 * S) & (c[:, 2] > 0.05 * S))
    sel = np.unique(tri[band])
    remap = -np.ones(len(pos), int)
    # the generated cloth above the band ends raggedly under its own (lower) shirt hem; left in, its torn top
    # edge wins some bake rays over the copies (the jagged dark line at the back): drop it, except the knot
    knot_zone = (np.abs(c[:, 0]) < 0.07 * S) & (c[:, 2] > 0.05 * S)
    P, Nn, U, Tn = [pos], [nrm], [uv], [tri[~((c[:, 1] > y1) & ~knot_zone)]]
    off = len(pos)
    for k in (1, 2):
        remap[sel] = off + np.arange(len(sel))
        q = pos[sel].copy()
        q[:, 1] += k * (y1 - y0)
        P.append(q)
        Nn.append(nrm[sel])
        U.append(uv[sel])
        Tn.append(remap[tri[band]])
        off += len(sel)
    return np.concatenate(P).astype(np.float32), np.concatenate(Nn).astype(np.float32), \
        np.concatenate(U).astype(np.float32), np.concatenate(Tn).astype(np.uint32)


TOE_GAPS = (0.33, 0.53, 0.70, 0.85)        # toe gaps, fractions of the toe-end width from the inner edge
TOE_LEN = 0.017                            # normalised: how far back from the tip the gap lines reach
TOE_DARK = 0.80


def toe_lines(a: np.ndarray, ctx: dict) -> np.ndarray:
    """Paint four soft toe-gap lines on the foot texels (texture only: the feet are not rebuilt)."""
    from PIL import Image, ImageDraw
    ob = ctx["obs"]["Student_Body"]
    uv = ctx["uvd"]["Student_Body_uv"]
    px = ctx["px"]
    starts = np.r_[0, np.cumsum([len(p) for p in ob["polys"]])]
    feet = [fi for fi, t in enumerate(ob["tag"]) if t == "foot"]
    idimg = Image.new("I", (px, px), 0)
    dr = ImageDraw.Draw(idimg)
    tris = []
    for fi in feet:
        f = ob["polys"][fi]
        for i in range(1, len(f) - 1):
            tris.append((f[0], f[i], f[i + 1], starts[fi], starts[fi] + i, starts[fi] + i + 1))
            pts = [(float(uv[l][0] * px), float((1 - uv[l][1]) * px)) for l in tris[-1][3:]]
            dr.polygon(pts, fill=len(tris))
    ID = np.asarray(idimg, np.int64)
    ys, xs = np.nonzero(ID)
    t = np.array(tris)[ID[ys, xs] - 1]
    U = np.stack([uv[t[:, 3]], uv[t[:, 4]], uv[t[:, 5]]], 1) * np.array([px, -px]) + np.array([0, px])
    p = np.stack([xs + 0.5, ys + 0.5], 1)
    v0, v1, v2 = U[:, 1] - U[:, 0], U[:, 2] - U[:, 0], p - U[:, 0]
    den = v0[:, 0] * v1[:, 1] - v1[:, 0] * v0[:, 1]
    den[np.abs(den) < 1e-12] = 1e-12
    b1 = (v2[:, 0] * v1[:, 1] - v1[:, 0] * v2[:, 1]) / den
    b2 = (v0[:, 0] * v2[:, 1] - v2[:, 0] * v0[:, 1]) / den
    b0 = 1 - b1 - b2
    V = ob["V"]
    X = b0[:, None] * V[t[:, 0]] + b1[:, None] * V[t[:, 1]] + b2[:, None] * V[t[:, 2]]
    fn = np.cross(V[t[:, 1]] - V[t[:, 0]], V[t[:, 2]] - V[t[:, 0]])
    fn /= np.linalg.norm(fn, axis=1, keepdims=True) + 1e-12
    shade = np.ones(len(X))
    for side in (1.0, -1.0):
        toe = np.array(s.TOE) * np.array([side, 1, 1])
        ank = np.array(s.ANKLE) * np.array([side, 1, 1])
        ax = toe - ank
        ax[2] = 0
        ax /= np.linalg.norm(ax)
        med = np.array([-ax[1], ax[0], 0.0])
        if med[0] * side > 0:
            med = -med
        sel = (X[:, 0] * side > 0) & (fn[:, 2] > -0.3)
        q = X - toe
        sa = q @ ax                                       # 0 at the tip, negative behind it
        wa = q @ med                                      # positive toward the inner edge
        tip = sel & (sa > -0.010)
        w_in, w_out = np.percentile(wa[tip], 97), np.percentile(wa[tip], 3)
        for g in TOE_GAPS:
            w = w_in + g * (w_out - w_in)
            d = np.abs(wa - w)
            along = np.clip((sa + TOE_LEN) / (TOE_LEN * 0.5), 0, 1)       # fades out toward the back
            line = np.exp(-(d / 0.0011) ** 2) * along * sel
            shade = np.minimum(shade, 1 - (1 - TOE_DARK) * line)
    a = a.copy()
    a[ys, xs] = a[ys, xs] * shade[:, None]
    return a


LILAC: list = []


def lilac_blends(a: np.ndarray, ctx: dict) -> np.ndarray:
    """Bake texels anti-aliased against the magenta miss sentinel over dark cloth come out dark lilac (e.g.
    94,61,96): too dark for stage6_body's magenta test. Red and blue both above green is no colour of this
    character (skin: R > G > B; shirt: grey; cloth: green; navy: B > G > R): take the nearest clean texel."""
    from scipy import ndimage
    cov = ctx["cov"]
    R, G, B = a[..., 0], a[..., 1], a[..., 2]
    bad = cov & (R - G > 10) & (B - G > 10)
    for m in ctx["fmask"].values():
        bad &= ~m
    if bad.any():
        _, (iy, ix) = ndimage.distance_transform_edt(bad | ~cov, return_indices=True)
        a[bad] = a[iy[bad], ix[bad]]
    LILAC.append(int(bad.sum()))
    print("lilac sentinel blends replaced", int(bad.sum()))
    return a


def atlas_hook(a: np.ndarray, ctx: dict) -> np.ndarray:
    return toe_lines(lilac_blends(a, ctx), ctx)


def neck_tag(p: np.ndarray) -> str:
    """Neck rows (attempt 2, collar geometry): shirt where the row lies below the designed collar's top line at
    its angle around the neck (under or behind the collar, or the band between the shirt and the collar), skin
    above the collar and in the front V (25 degrees each side of the centre). Attempt 1 (the generated
    surface's label) painted shirt on the throat; the collar's lower edge as the threshold left a skin sliver
    beside the collar at the shoulders."""
    if not NECK_META:
        NECK_META.update(json.loads((OUT / "collar_meta.json").read_text(encoding="utf-8")))
    meta = NECK_META
    cx, cy = meta["axis"]
    c = p.mean(0)
    a = math.degrees(math.atan2(c[0] - cx, -(c[1] - cy))) % 360
    cols = np.array(meta["cols_deg"])
    if NECK_V_HALF <= a <= 360 - NECK_V_HALF and cols[0] <= a <= cols[-1]:
        return "shirt" if c[2] < np.interp(a, cols, meta["z_top"]) else "skin"
    return "skin"


NECK_META: dict = {}
NECK_V_HALF = 25.0                         # degrees each side of the front centre: the open-collar skin V
_lowpoly_objects = s.lowpoly_objects


def lowpoly_objects(T: dict) -> dict:
    """Stage 6's, with the designed collar unwrapped along its length (one island) instead of smart-projected."""
    obs = _lowpoly_objects(T)
    b = obs["Student_Body"]
    b["smart"] = [0 if prt == "collar" else sm for prt, sm in zip(b["part"], b["smart"])]
    return obs


s.SRC_LONGYI_EXTRA = longyi_extra
s.ATLAS_HOOK = atlas_hook
s.NECK_TAG_HOOK = neck_tag
s.lowpoly_objects = lowpoly_objects


# ---- post: face overlay and the sideburn-trim variant -------------------------------------------------------
def write_glb_raw(path: Path, js: dict, b: bytes) -> None:
    jb = json.dumps(js, separators=(",", ":")).encode()
    jb += b" " * ((-len(jb)) % 4)
    b = b + b"\0" * ((-len(b)) % 4)
    js["buffers"][0]["byteLength"] = len(b)
    jb = json.dumps(js, separators=(",", ":")).encode()
    jb += b" " * ((-len(jb)) % 4)
    with open(path, "wb") as fh:
        fh.write(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(jb) + 8 + len(b)))
        fh.write(struct.pack("<I4s", len(jb), b"JSON"))
        fh.write(jb)
        fh.write(struct.pack("<I4s", len(b), b"BIN\x00"))
        fh.write(b)


def bleed_rgb(png: bytes) -> tuple[bytes, dict]:
    """Colour of every fully transparent texel = its nearest visible texel's colour (alpha unchanged), so the
    mip levels average line colour, not black, at the edges. Visible texels are not changed."""
    from PIL import Image
    from scipy import ndimage
    im = np.asarray(Image.open(io.BytesIO(png)).convert("RGBA")).copy()
    vis = im[..., 3] > 0
    _, (iy, ix) = ndimage.distance_transform_edt(~vis, return_indices=True)
    im[~vis, :3] = im[iy[~vis], ix[~vis], :3]
    buf = io.BytesIO()
    Image.fromarray(im).save(buf, "PNG", optimize=True)
    # cell padding: distance from each 512 px cell border to the nearest texel of a drawn feature (alpha >= 128).
    # Every cell also carries a faint full-cell haze (alpha <= ~60, the cheek/skin tint), which reaches the border.
    S = im.shape[0] // 4
    pad, haze = [], []
    for cy in range(4):
        for cx in range(4):
            cell = im[cy * S:(cy + 1) * S, cx * S:(cx + 1) * S, 3]
            c = cell >= 128
            if c.any():
                ys, xs = np.nonzero(c)
                pad.append(int(min(ys.min(), xs.min(), S - 1 - ys.max(), S - 1 - xs.max())))
                edge = np.r_[cell[:8].ravel(), cell[-8:].ravel(), cell[:, :8].ravel(), cell[:, -8:].ravel()]
                haze.append(int(edge.max()))
    return buf.getvalue(), {"cells_used": len(pad), "min_feature_padding_px": min(pad),
                            "median_feature_padding_px": int(np.median(pad)), "max_alpha_within_8px_of_cell_border": max(haze)}


def replace_image(js: dict, b: bytes, img_index: int, png: bytes) -> bytes:
    """Append the new PNG at the end of the buffer and point the image's bufferView at it."""
    b = bytearray(b)
    b.extend(b"\0" * ((-len(b)) % 4))
    off = len(b)
    b.extend(png)
    js["bufferViews"].append({"buffer": 0, "byteOffset": off, "byteLength": len(png)})
    js["images"][img_index]["bufferView"] = len(js["bufferViews"]) - 1
    return bytes(b)


def face_overlay(path: Path) -> dict:
    js, b = _split(path)
    mi = next(i for i, m in enumerate(js["materials"]) if m.get("name") == "Char_FaceAtlas")
    m = js["materials"][mi]
    m["alphaMode"] = "BLEND"
    m.pop("alphaCutoff", None)
    ti = m["pbrMetallicRoughness"]["baseColorTexture"]["index"]
    ii = js["textures"][ti]["source"]
    bv = js["bufferViews"][js["images"][ii]["bufferView"]]
    png = b[bv.get("byteOffset", 0):bv.get("byteOffset", 0) + bv["byteLength"]]
    new, info = bleed_rgb(png)
    b = replace_image(js, b, ii, new)
    write_glb_raw(path, js, b)
    return info


EAR_TRIM_PAD = 0.0008                       # game m


def sideburn_trim(src: Path, out: Path) -> dict:
    """Separate version. Hair vertices that lie in front of an ear (between the ear and a side view, inside the
    ear's outline) are the sideburn tips crossing it: each takes the position of the nearest hair vertex, along
    the hair surface, that is not in front of the ear - the lock ends where it meets the ear (a trim, not a
    move). Everything else is byte-identical."""
    G = read(src)
    h = G["Student_Hair"][0]
    V = h["POSITION"].astype(np.float64)
    F = h["indices"].reshape(-1, 3)
    key = np.round(V * 1e6).astype(np.int64)
    _, weld = np.unique(key, axis=0, return_inverse=True)
    weld = weld.ravel()
    nW = weld.max() + 1
    Wp = np.zeros((nW, 3))
    Wp[weld] = V
    edges = np.unique(np.sort(np.concatenate([weld[F[:, [0, 1]]], weld[F[:, [1, 2]]], weld[F[:, [2, 0]]]]), 1), axis=0)
    bad = np.zeros(nW, bool)
    info = {}
    for name, side in (("Student_Ear_L", 1.0), ("Student_Ear_R", -1.0)):
        e = G[name][0]
        E = trimesh.Trimesh(e["POSITION"].astype(np.float64), e["indices"].reshape(-1, 3), process=False)
        R = RayMeshIntersector(E)
        lo, hi = E.bounds
        near = np.all((Wp > lo - 0.004) & (Wp < hi + 0.004), axis=1)
        idx = np.where(near)[0]
        # in front of the ear: a ray from the vertex toward the head centre (-side x) meets the ear
        D = np.tile([-side, 0.0, 0.0], (len(idx), 1))
        hit = R.intersects_any(Wp[idx] + np.array([side * EAR_TRIM_PAD, 0, 0]), D)
        b_ = idx[hit]
        bad[b_] = True
        info[name] = int(len(b_))
    # nearest kept vertex along the hair surface (multi-source BFS over the welded edges)
    import scipy.sparse as sp
    from scipy.sparse.csgraph import dijkstra
    w = np.linalg.norm(Wp[edges[:, 0]] - Wp[edges[:, 1]], axis=1)
    Gm = sp.coo_matrix((np.r_[w, w], (np.r_[edges[:, 0], edges[:, 1]], np.r_[edges[:, 1], edges[:, 0]])), shape=(nW, nW)).tocsr()
    badi = np.where(bad)[0]
    src_nodes = np.unique(np.concatenate([edges[bad[edges[:, 0]] & ~bad[edges[:, 1]], 1],
                                          edges[bad[edges[:, 1]] & ~bad[edges[:, 0]], 0]]))
    new = Wp.copy()
    if len(src_nodes) and len(badi):
        dist, pred, srcs = dijkstra(Gm, indices=src_nodes, min_only=True, return_predecessors=True)
        for v in badi:
            if np.isfinite(dist[v]):
                new[v] = Wp[srcs[v]]
    moved = np.linalg.norm(new - Wp, axis=1)
    info["vertices_trimmed"] = int(bad.sum())
    info["max_trim_mm"] = round(float(moved.max()) * 1000, 1)
    s.patch_positions(src, {"Student_Hair": new[weld].astype(np.float32)}, out)
    return info


def post() -> None:
    res = {}
    for f in (f"{s.NAME}.glb", f"{s.NAME}_original_colour.glb"):
        res[f] = face_overlay(OUT / f)
    res["sideburn_trim"] = sideburn_trim(OUT / f"{s.NAME}.glb", OUT / f"{s.NAME}_sideburn_trim.glb")
    (OUT / "stats_post.json").write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "fit"
    {"fit": s.fit, "bake": s.bake, "post": post, "checks": s.checks}[mode]()
