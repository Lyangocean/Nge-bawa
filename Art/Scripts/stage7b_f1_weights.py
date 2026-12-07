"""Stage 7B-F1 repair attempt 1: longyi skin weights only (isolated). No geometry, bone, shape-key or driver change.

    uv run --no-project --python 3.12 --with numpy --with scipy --with trimesh --with embreex python \
        Art/Scripts/stage7b_f1_weights.py <pose_dump_dir> explore|write [c_attach_mm] [hitch_mode]

Design (weights only):
  1. Waist and knot (rest height >= Z_WAIST, or the knot): the Stage 7A weights, unchanged (100% hips).
  2. "Attached" cloth: longyi vertices closer than c_attach to the body's hip/leg skin take that skin's weights
     (inverse-distance blend of the nearest body vertices; bones hips, thigh.L/R, shin.L/R), so the cloth moves
     like the skin it covers.
  3. Everything else: harmonic fill (edge-length-weighted Laplacian on the welded longyi mesh) between 1 and 2,
     which spreads the change in weight - and so the stretch - as evenly as the mesh allows.
  4. The 7A hem-bone layout is kept on the hips share of the hem rows (the hem bones are not driven, so at every
     tested pose they move exactly like hips); then at most 4 influences, 0.01 floor, normalised.
The pose dump (stage7b_pose_test.py build, with skinning matrices) lets every pose be evaluated in numpy with linear
blend skinning, identical to Blender to 1e-7 m.
"""
import json
import sys
from pathlib import Path

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spl
import trimesh
from scipy.spatial import cKDTree

DUMP = Path(sys.argv[1])
MODE = sys.argv[2]
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "Art" / "Blockout" / "stage7b_f1"
T = np.load(DUMP / "topology.npz")
RIG = np.load(ROOT / "Art" / "Blockout" / "stage7a" / "rig_data.npz")
BN = [str(x) for x in T["bone_names"]]
RN = [str(x) for x in RIG["names"]]
perm = [RN.index(b) for b in BN]
bi = {b: i for i, b in enumerate(BN)}
NB = len(BN)
WL0 = RIG["Student_Longyi_W"][:, perm].astype(float)      # Stage 7A longyi weights (Blender vertex order)
WB = RIG["Student_Body_W"][:, perm].astype(float)
V0 = T["Student_Longyi_base"]
V1 = np.load(DUMP / "posed" / "L01_h1.npz")["Student_Longyi"]   # Hitched 1 at rest pose
TRL, TRB = T["Student_Longyi_tris"], T["Student_Body_tris"]
BREST = T["Student_Body_rest"]
Z_WAIST = 0.47
LEGB = ["hips", "thigh.L", "thigh.R", "shin.L", "shin.R"]
HEM = ["longyi.F", "longyi.B", "longyi.L", "longyi.R"]


def weld(P: np.ndarray) -> np.ndarray:
    _, inv = np.unique(np.round(P / 1e-6).astype(np.int64), axis=0, return_inverse=True)
    return inv.ravel()


WLD = weld(V0)
NW = WLD.max() + 1


def edges(tris: np.ndarray, wl: np.ndarray) -> np.ndarray:
    e = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
    we = np.sort(wl[e], 1)
    _, k = np.unique(we, axis=0, return_index=True)
    return e[k]


EL = edges(TRL, WLD)
EB = edges(TRB, weld(T["Student_Body_base"]))


def lbs(W: np.ndarray, V: np.ndarray, M: np.ndarray) -> np.ndarray:
    Vh = np.c_[V, np.ones(len(V))]
    X = np.einsum("jab,nb->jna", M[:, :3, :], Vh)
    return np.einsum("nj,jna->na", W, X)


def vertex_area(V: np.ndarray, tris: np.ndarray) -> np.ndarray:
    a = 0.5 * np.linalg.norm(np.cross(V[tris[:, 1]] - V[tris[:, 0]], V[tris[:, 2]] - V[tris[:, 0]]), axis=1)
    A = np.zeros(len(V))
    for k in range(3):
        np.add.at(A, tris[:, k], a / 3)
    return A


AREA_B = vertex_area(BREST, TRB)
AREA_L = vertex_area(V0, TRL)


# ---- design ------------------------------------------------------------------------------------------
def design(c_attach: float, hitch_mode: str = "h0", z_waist: float = Z_WAIST, ramp: float = 0.0, same_side: bool = False) -> np.ndarray:
    legcols = [bi[b] for b in LEGB]
    # body skin of the hips and legs only (no arms, hands, spine region above the waist band)
    wleg = WB[:, legcols].sum(1)
    cand = np.where((wleg > 0.98) & (BREST[:, 2] < z_waist + 0.04))[0]
    kd = cKDTree(BREST[cand])

    side_of = np.sign(BREST[cand, 0])
    kds = {s: (cKDTree(BREST[cand[side_of == s]]), cand[side_of == s]) for s in (-1.0, 1.0)}

    def transfer(P: np.ndarray) -> tuple:
        if same_side:
            Wt = np.zeros((len(P), len(legcols)))
            d0_ = np.zeros(len(P))
            for s, (kd_s, cs) in kds.items():
                m = np.sign(P[:, 0]) == s
                m |= (P[:, 0] == 0) & (s > 0)
                d, k = kd_s.query(P[m], 6)
                w = 1.0 / np.maximum(d, 1e-4) ** 2
                w /= w.sum(1, keepdims=True)
                Wt[m] = np.einsum("nk,nkj->nj", w, WB[cs][k][:, :, legcols])
                d0_[m] = d[:, 0]
            # the other leg's bones never leak in: drop them, renormalise
            for s, other in ((1.0, ("thigh.R", "shin.R")), (-1.0, ("thigh.L", "shin.L"))):
                m = np.sign(P[:, 0]) == s
                for b in other:
                    Wt[m, LEGB.index(b)] = 0.0
            Wt /= np.maximum(Wt.sum(1, keepdims=True), 1e-9)
            return Wt, d0_
        d, k = kd.query(P, 6)
        w = 1.0 / np.maximum(d, 1e-4) ** 2
        w /= w.sum(1, keepdims=True)
        Wt = np.einsum("nk,nkj->nj", w, WB[cand][k][:, :, legcols])
        Wt /= Wt.sum(1, keepdims=True)
        return Wt, d[:, 0]

    T0, d0 = transfer(V0)
    T1, d1 = transfer(V1)
    if hitch_mode == "h0":
        Tw, dist = T0, d0
    elif hitch_mode == "avg":
        Tw, dist = 0.5 * (T0 + T1), np.minimum(d0, d1)
    else:  # "minshin": the shin share is the smaller of the two configurations (cloth lifted above the knee at H1)
        Tw = T0.copy()
        for s in ("L", "R"):
            j = LEGB.index(f"shin.{s}")
            t = LEGB.index(f"thigh.{s}")
            sh = np.minimum(T0[:, j], T1[:, j])
            Tw[:, t] += Tw[:, j] - sh
            Tw[:, j] = sh
        dist = np.minimum(d0, d1)
    knot = (WL0[:, bi["hips"]] > 0.999) & (V0[:, 2] >= Z_WAIST - 0.06) & (np.abs(V0[:, 0]) < 0.08) & (V0[:, 1] < -0.05)
    fixed_old = (V0[:, 2] >= z_waist) | knot
    attached = (~fixed_old) & (dist < c_attach)
    if ramp > 0:   # attached cloth just under the waist rows: blend from hips toward the skin weights
        f = np.clip((z_waist - V0[:, 2]) / ramp, 0, 1)[:, None]
        hipsrow = np.zeros_like(Tw)
        hipsrow[:, 0] = 1.0
        Tw = hipsrow * (1 - f) + Tw * f
    # welded unknowns
    G = np.zeros((NW, len(LEGB)))
    cnt = np.zeros(NW)
    fixw = np.zeros(NW, bool)
    for mask, src in ((fixed_old, WL0[:, legcols] / np.maximum(WL0[:, legcols].sum(1, keepdims=True), 1e-9)), (attached, Tw)):
        idx = np.where(mask)[0]
        np.add.at(G, WLD[idx], src[idx])
        np.add.at(cnt, WLD[idx], 1)
        fixw[WLD[idx]] = True
    G[fixw] /= cnt[fixw][:, None]
    # waist rows keep the old weights exactly: note old weights include tiny thigh shares, handled by fixed_old
    Pw = np.zeros((NW, 3))
    Pw[WLD] = V0
    ew = WLD[EL]
    ln = np.linalg.norm(Pw[ew[:, 0]] - Pw[ew[:, 1]], axis=1)
    k = 1.0 / np.maximum(ln, 1e-5)
    A = sp.coo_matrix((np.r_[k, k], (np.r_[ew[:, 0], ew[:, 1]], np.r_[ew[:, 1], ew[:, 0]])), shape=(NW, NW)).tocsr()
    L = sp.diags(np.asarray(A.sum(1)).ravel()) - A
    free = np.where(~fixw)[0]
    fx = np.where(fixw)[0]
    Lff = L[free][:, free].tocsc()
    Lfx = L[free][:, fx]
    sol = spl.splu(Lff).solve(-(Lfx @ G[fx]))
    G[free] = np.clip(sol, 0, None)
    G /= G.sum(1, keepdims=True)
    W = np.zeros((len(V0), NB))
    W[:, legcols] = G[WLD]
    W[fixed_old] = WL0[fixed_old]
    # keep the 7A hem-bone layout on the hips share of the hem rows (equivalent to hips while undriven)
    hemshare = WL0[:, [bi[h] for h in HEM]].sum(1)
    move = (~fixed_old) & (hemshare > 0)
    hips_now = W[move, bi["hips"]]
    tot = np.minimum(hips_now, hemshare[move])
    frac = WL0[move][:, [bi[h] for h in HEM]] / hemshare[move][:, None]
    W[np.where(move)[0][:, None], np.array([bi[h] for h in HEM])[None]] = tot[:, None] * frac
    W[move, bi["hips"]] = hips_now - tot
    return prune(W)


def prune(W: np.ndarray, k: int = 4, floor: float = 0.01) -> np.ndarray:
    W = np.where(W < floor, 0.0, W)
    cut = np.argsort(-W, axis=1)[:, k:]
    np.put_along_axis(W, cut, 0.0, axis=1)
    return W / W.sum(1, keepdims=True)


# ---- evaluation ----------------------------------------------------------------------------------------
def through(PB: np.ndarray, PL: np.ndarray, H: np.ndarray, Tl: np.ndarray) -> tuple:
    """as stage7b_measure.through: (body vertices outside the cloth, longyi vertices inside the body)."""
    li = [bi[b] for b in LEGB]
    wb = WB[:, li]
    cand = np.where(wb.sum(1) > 0.9)[0]
    dom = np.array(li)[wb[cand].argmax(1)]
    a, b = H[dom], Tl[dom]
    ab = b - a
    t = np.clip(((PB[cand] - a) * ab).sum(1) / (ab * ab).sum(1), 0, 1)
    c = a + t[:, None] * ab
    lm = trimesh.Trimesh(vertices=PL, faces=TRL, process=False)
    v = PB[cand] - c
    Ln = np.linalg.norm(v, axis=1)
    loc, ir, _ = lm.ray.intersects_location(c, v / Ln[:, None], multiple_hits=True)
    dd = np.linalg.norm(loc - c[ir], axis=1)
    n = np.bincount(ir[dd < Ln[ir]], minlength=len(cand))
    legs = cand[n % 2 == 1]
    ab2 = Tl[li] - H[li]
    p = PL[:, None, :]
    tt = np.clip(((p - H[li][None]) * ab2[None]).sum(-1) / (ab2 * ab2).sum(-1)[None], 0, 1)
    C = H[li][None] + tt[..., None] * ab2[None]
    dist = np.linalg.norm(p - C, axis=-1)
    kk = dist.argmin(1)
    c2 = C[np.arange(len(PL)), kk]
    v2 = PL - c2
    L2 = np.linalg.norm(v2, axis=1)
    bm = trimesh.Trimesh(vertices=PB, faces=TRB, process=False)
    loc2, ir2, _ = bm.ray.intersects_location(c2, v2 / np.maximum(L2, 1e-9)[:, None], multiple_hits=True)
    dd2 = np.linalg.norm(loc2 - c2[ir2], axis=1)
    n2 = np.bincount(ir2[dd2 < L2[ir2]], minlength=len(PL))
    return legs, np.where(n2 == 0)[0]


def sdist(P: np.ndarray, V: np.ndarray, tris: np.ndarray) -> np.ndarray:
    if len(P) == 0:
        return np.zeros(0)
    _, d, _ = trimesh.proximity.closest_point(trimesh.Trimesh(vertices=V, faces=tris, process=False), P)
    return d


REST = {h: np.load(DUMP / "posed" / f"L01_h{h}.npz") for h in (0, 1)}
REST_TH = {h: through(REST[h]["Student_Body"], REST[h]["Student_Longyi"], REST[h]["heads"], REST[h]["tails"]) for h in (0, 1)}
HEMROWS = {h: (lambda z: (z[EL[:, 0]] < z.min() + 0.03) & (z[EL[:, 1]] < z.min() + 0.03))(REST[h]["Student_Longyi"][:, 2]) for h in (0, 1)}
L0LEN = {h: np.linalg.norm(REST[h]["Student_Longyi"][EL[:, 0]] - REST[h]["Student_Longyi"][EL[:, 1]], axis=1) for h in (0, 1)}


def evaluate(W: np.ndarray, pid: str, h: int) -> dict:
    D = np.load(DUMP / "posed" / f"{pid}_h{h}.npz")
    Vr = V0 if h == 0 else V1
    PL = lbs(W, Vr, D["skin"])
    PB = D["Student_Body"]
    legs, inside = through(PB, PL, D["heads"], D["tails"])
    legs = np.setdiff1d(legs, REST_TH[h][0])
    inside = np.setdiff1d(inside, REST_TH[h][1])
    dl = sdist(PB[legs], PL, TRL)
    dc = sdist(PL[inside], PB, TRB)
    r = np.linalg.norm(PL[EL[:, 0]] - PL[EL[:, 1]], axis=1) / np.maximum(L0LEN[h], 1e-9)
    return {"legs_n": int(len(legs)), "legs_mm": float(dl.max() * 1e3) if len(dl) else 0.0,
            "legs_cm2": float(AREA_B[legs].sum() * 1e4), "legs_over2": int((dl > 0.002).sum()),
            "in_n": int(len(inside)), "in_mm": float(dc.max() * 1e3) if len(dc) else 0.0,
            "in_cm2": float(AREA_L[inside].sum() * 1e4), "in_over2": int((dc > 0.002).sum()),
            "hem": float(r[HEMROWS[h]].max()), "ly": float(r.max()), "ly_min": float(r.min())}


SETS = {"tests": ["L06", "L07", "L08", "L09"],
        "walk": [f"W{k}" for k in range(8)],
        "knee": ["K30_0", "K30_15", "K30_30", "K30_45", "K30_60", "K15_30", "K15_45"],
        "fwd": [f"S_fwd{d}" for d in (5, 10, 15, 20, 25, 30, 35)],
        "back": [f"S_back{d}" for d in (5, 10, 15, 20, 25, 30)],
        "low": ["L01", "L02", "L03", "L04a", "L04b", "L04c", "L04d", "L05", "L10", "L11"]}


def table(W: np.ndarray, sets: list) -> dict:
    out = {}
    for s in sets:
        for pid in SETS[s]:
            for h in (0, 1):
                out[f"{pid}_h{h}"] = evaluate(W, pid, h)
    return out


def summary(res: dict) -> str:
    worst = lambda k: max(v[k] for v in res.values())  # noqa: E731
    return (f"legs max {worst('legs_mm'):5.1f}mm (>2mm verts {sum(v['legs_over2'] for v in res.values())}) "
            f"cloth-in max {worst('in_mm'):5.1f}mm (>2mm {sum(v['in_over2'] for v in res.values())}) "
            f"hem max x{worst('hem'):.2f} longyi max x{worst('ly'):.2f}")


if MODE == "explore":
    res0 = table(WL0, ["tests", "walk", "knee", "fwd", "back"])
    print("7A baseline :", summary(res0))
    for zw, rp in ((0.47, 0.0), (0.50, 0.0), (0.50, 0.04)):
        for c in (0.035, 0.045, 0.060):
            for hm in ("h0", "avg"):
                W = design(c, hm, zw, rp, True)
                res = table(W, ["tests", "walk", "knee", "fwd", "back"])
                print(f"waist {zw:.2f} ramp {rp:.2f} c={c * 1000:3.0f}mm {hm:4s} same-side:", summary(res), flush=True)

if MODE == "write":
    c = float(sys.argv[3]) / 1000.0
    hm = sys.argv[4]
    zw, rp = float(sys.argv[5]), float(sys.argv[6])
    W = design(c, hm, zw, rp, True)
    res = table(W, list(SETS))
    res0 = table(WL0, list(SETS))
    nz = (W > 0).sum(1)
    info = {"c_attach_m": c, "hitch_mode": hm, "z_waist_m": zw, "ramp_m": rp, "same_side": True, "max_influences": int(nz.max()), "sum_error": float(np.abs(W.sum(1) - 1).max()),
            "zero_weight_vertices": int((W.sum(1) == 0).sum()),
            "unchanged_vertices_waist_knot": int((np.abs(W - WL0).max(1) < 1e-12).sum()), "vertices": int(len(W)),
            "bones_used": sorted({BN[j] for j in np.where(W.max(0) > 0)[0]})}
    np.savez_compressed(OUT / "longyi_weights_attempt1.npz", W=W, W7A=WL0, bone_names=np.array(BN))
    (OUT / "weights_attempt1_numpy_eval.json").write_text(json.dumps({"info": info, "candidate": res, "stage7a": res0}, indent=1))
    print("WRITE", json.dumps(info))
    f1 = {f"{pid}_h{h}" for s in ("tests", "walk", "knee", "fwd", "back") for pid in SETS[s] for h in (0, 1)}
    print("7A        :", summary({k: v for k, v in res0.items() if k in f1}))
    print("candidate :", summary({k: v for k, v in res.items() if k in f1}))
