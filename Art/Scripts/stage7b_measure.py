"""Stage 7B measurements on the evaluated (posed) meshes dumped by stage7b_pose_test.py build. Read-only.

    uv run --no-project --python 3.12 --with numpy --with scipy --with trimesh --with embreex --with shapely --with rtree \
        python Art/Scripts/stage7b_measure.py <out_dir> <tier>

For every pose and Hitched value (0, 1), against the rest pose at the same Hitched value:
- intersections: mesh edges that cross another mesh's triangles (or the same mesh's non-adjacent triangles),
  counted for body/longyi, body self, longyi self, head skin/body (neck and collar), hair/body, sandals/body;
  each crossing is labelled with the nearest posed bone. "new" = posed count minus the rest count.
- legs through the longyi: body vertices whose segment from their own bone axis crosses the longyi an odd number
  of times (the leg is outside the cloth); depth = distance to the longyi surface. Cloth inside the leg: the same
  test from the longyi side (0 crossings to the axis = inside the body).
- stretch: edge length ratio against rest (longyi, longyi hem rows, body).
- joints: thickness ratio (vertex distance to the posed bone pair over its rest distance; median, 5th percentile)
  and the cross-section area through the joint on the bisector plane (elbow, wrist, knee, ankle, neck).
- joint angles actually reached; waist/knot rigidity (vertices that are 100% hips).
Writes <out_dir>/measure_<tier>.json.
"""
import json
import sys
from pathlib import Path

import numpy as np
import trimesh
from shapely.geometry import Point

OUT, TIER = Path(sys.argv[1]), sys.argv[2]
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "Art" / "Scripts"))
import stage7b_poses as PZ  # noqa: E402

T = np.load(OUT / "topology.npz")
RIG = np.load(ROOT / "Art" / "Blockout" / "stage7a" / "rig_data.npz")
BN = [str(x) for x in T["bone_names"]]
RN = [str(x) for x in RIG["names"]]
perm = [RN.index(b) for b in BN]
MESHES = [str(x) for x in RIG["node_names"]]
W = {n: RIG[f"{n}_W"][:, perm].astype(float) for n in MESHES}
import os  # noqa: E402
if os.environ.get("S7B_LONGYI_W"):          # Stage 7B-F1 candidate: longyi weights in Blender bone order
    _c = np.load(os.environ["S7B_LONGYI_W"])
    assert [str(x) for x in _c["bone_names"]] == BN
    W["Student_Longyi"] = _c["W"].astype(float)
TRI = {n: T[f"{n}_tris"] for n in MESHES}
bi = {b: i for i, b in enumerate(BN)}


def weld(P: np.ndarray) -> np.ndarray:
    _, inv = np.unique(np.round(P / 1e-6).astype(np.int64), axis=0, return_inverse=True)
    return inv.ravel()


WELD = {n: weld(T[f"{n}_base"]) for n in MESHES}


def edges(n: str) -> np.ndarray:
    t = TRI[n]
    e = np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    we = np.sort(WELD[n][e], 1)
    _, k = np.unique(we, axis=0, return_index=True)
    return e[k]


EDG = {n: edges(n) for n in MESHES}


def seg_dist(p: np.ndarray, a: np.ndarray, b: np.ndarray) -> tuple:
    """distance of points p (N,3) to segments a->b (M,3): (N,M) distances and closest points (N,M,3)."""
    ab = b - a
    t = np.clip(((p[:, None, :] - a[None]) * ab[None]).sum(-1) / np.maximum((ab * ab).sum(-1), 1e-12)[None], 0, 1)
    c = a[None] + t[..., None] * ab[None]
    return np.linalg.norm(p[:, None, :] - c, axis=-1), c


def region(pts: np.ndarray, H: np.ndarray, Tl: np.ndarray) -> list:
    if len(pts) == 0:
        return []
    d, _ = seg_dist(pts, H, Tl)
    return [BN[i] for i in d.argmin(1)]


def crossings(A: str, PA: np.ndarray, B: str, PB: np.ndarray) -> tuple:
    """edges of mesh A crossing triangles of mesh B (self when A == B, adjacent triangles excluded)."""
    mesh = trimesh.Trimesh(vertices=PB, faces=TRI[B], process=False)
    e = EDG[A]
    o, v = PA[e[:, 0]], PA[e[:, 1]] - PA[e[:, 0]]
    L = np.linalg.norm(v, axis=1)
    ok = L > 1e-9
    e, o, v, L = e[ok], o[ok], v[ok], L[ok]
    loc, ir, it = mesh.ray.intersects_location(o, v / L[:, None], multiple_hits=True)
    if len(ir) == 0:
        return np.zeros(0, int), np.zeros((0, 3))
    dist = np.linalg.norm(loc - o[ir], axis=1)
    keep = (dist > 1e-7) & (dist < L[ir] - 1e-7)
    if A == B:
        wt = WELD[B][TRI[B][it]]
        we = WELD[A][e[ir]]
        inc = (wt[:, :, None] == we[:, None, :]).any((1, 2))
        keep &= ~inc
    ed = np.unique(ir[keep])
    return ed, loc[keep]


PAIRS = [("body_longyi", "Student_Body", "Student_Longyi"), ("longyi_body", "Student_Longyi", "Student_Body"),
         ("body_self", "Student_Body", "Student_Body"), ("longyi_self", "Student_Longyi", "Student_Longyi"),
         ("headskin_body", "Student_HeadSkin", "Student_Body"), ("body_headskin", "Student_Body", "Student_HeadSkin"),
         ("hair_body", "Student_Hair", "Student_Body"), ("flipflops_body", "Student_FlipFlops", "Student_Body"),
         ("body_flipflops", "Student_Body", "Student_FlipFlops")]
LEGB = ["hips", "thigh.L", "thigh.R", "shin.L", "shin.R"]


def through(PB: np.ndarray, PL: np.ndarray, H: np.ndarray, Tl: np.ndarray) -> dict:
    """legs outside the longyi through the cloth, and cloth inside the legs."""
    li = [bi[b] for b in LEGB]
    res = {}
    # body vertices weighted to the hips/legs above the knee band, tested from their own dominant bone's axis
    wb = W["Student_Body"][:, li]
    cand = np.where((wb.sum(1) > 0.9))[0]
    dom = np.array(li)[wb[cand].argmax(1)]
    a, b = H[dom], Tl[dom]
    ab = b - a
    t = np.clip(((PB[cand] - a) * ab).sum(1) / (ab * ab).sum(1), 0, 1)
    c = a + t[:, None] * ab
    lmesh = trimesh.Trimesh(vertices=PL, faces=TRI["Student_Longyi"], process=False)
    v = PB[cand] - c
    L = np.linalg.norm(v, axis=1)
    loc, ir, _ = lmesh.ray.intersects_location(c, v / L[:, None], multiple_hits=True)
    dd = np.linalg.norm(loc - c[ir], axis=1)
    n = np.bincount(ir[dd < L[ir]], minlength=len(cand))
    out = cand[n % 2 == 1]
    res["legs_through_longyi"] = out
    # longyi vertices inside the body: segment from the nearest leg/hips axis
    d, C = seg_dist(PL, H[li], Tl[li])
    k = d.argmin(1)
    c2 = C[np.arange(len(PL)), k]
    v2 = PL - c2
    L2 = np.linalg.norm(v2, axis=1)
    bmesh = trimesh.Trimesh(vertices=PB, faces=TRI["Student_Body"], process=False)
    loc2, ir2, _ = bmesh.ray.intersects_location(c2, v2 / np.maximum(L2, 1e-9)[:, None], multiple_hits=True)
    dd2 = np.linalg.norm(loc2 - c2[ir2], axis=1)
    n2 = np.bincount(ir2[dd2 < L2[ir2]], minlength=len(PL))
    res["longyi_inside_body"] = np.where(n2 == 0)[0]
    return res


def vertex_area(n: str) -> np.ndarray:
    V, tr = T[f"{n}_base"], TRI[n]
    a = 0.5 * np.linalg.norm(np.cross(V[tr[:, 1]] - V[tr[:, 0]], V[tr[:, 2]] - V[tr[:, 0]]), axis=1)
    A = np.zeros(len(V))
    for k in range(3):
        np.add.at(A, tr[:, k], a / 3)
    return A


VAREA = {n: vertex_area(n) for n in ("Student_Body", "Student_Longyi")}


def surface_dist(P: np.ndarray, mesh_P: np.ndarray, tris: np.ndarray) -> np.ndarray:
    if len(P) == 0:
        return np.zeros(0)
    m = trimesh.Trimesh(vertices=mesh_P, faces=tris, process=False)
    _, d, _ = trimesh.proximity.closest_point(m, P)
    return d


JOINTS = [("neck", "chest", "neck", True), ("shoulder.L", "shoulder.L", "upper_arm.L", False),
          ("shoulder.R", "shoulder.R", "upper_arm.R", False), ("elbow.L", "upper_arm.L", "forearm.L", True),
          ("elbow.R", "upper_arm.R", "forearm.R", True), ("wrist.L", "forearm.L", "hand.L", True),
          ("wrist.R", "forearm.R", "hand.R", True), ("hip.L", "hips", "thigh.L", False), ("hip.R", "hips", "thigh.R", False),
          ("knee.L", "thigh.L", "shin.L", True), ("knee.R", "thigh.R", "shin.R", True), ("ankle.L", "shin.L", "foot.L", True),
          ("ankle.R", "shin.R", "foot.R", True)]


def joint_point(child: str, H: np.ndarray) -> np.ndarray:
    return H[bi[child]]


def band(parent: str, child: str, rest_H: np.ndarray) -> np.ndarray:
    w = W["Student_Body"]
    P = T["Student_Body_rest"]
    J = rest_H[bi[child]]
    near = np.linalg.norm(P - J, axis=1) < 0.05
    return np.where(near & (w[:, bi[parent]] + w[:, bi[child]] > 0.5))[0]


def thickness(idx: np.ndarray, P: np.ndarray, H: np.ndarray, Tl: np.ndarray, parent: str, child: str) -> np.ndarray:
    a = np.array([H[bi[parent]], H[bi[child]]])
    b = np.array([Tl[bi[parent]], Tl[bi[child]]])
    d, _ = seg_dist(P[idx], a, b)
    return d.min(1)


BODY_W = weld(T["Student_Body_base"])


def section_area(P: np.ndarray, H: np.ndarray, Tl: np.ndarray, parent: str, child: str) -> float:
    """area of the body cross-section on the bisector plane through the joint (smallest loop around the joint)."""
    _, first = np.unique(BODY_W, return_index=True)
    V = P[first]
    remap = np.searchsorted(np.unique(BODY_W), BODY_W)
    F = remap[TRI["Student_Body"]]
    m = trimesh.Trimesh(vertices=V, faces=F, process=False)
    J = H[bi[child]]
    d1 = Tl[bi[parent]] - H[bi[parent]]
    d2 = Tl[bi[child]] - H[bi[child]]
    nrm = d1 / np.linalg.norm(d1) + d2 / np.linalg.norm(d2)
    nrm /= np.linalg.norm(nrm)
    sec = m.section(plane_origin=J, plane_normal=nrm)
    if sec is None:
        return float("nan")
    M = trimesh.geometry.plane_transform(J, nrm)
    pl, _ = sec.to_planar(to_2D=M, check=False)
    best = None
    for poly in pl.polygons_full:
        if poly.contains(Point(0, 0)) and (best is None or poly.area < best.area):
            best = poly
    if best is None:
        polys = pl.polygons_full
        if not polys:
            return float("nan")
        best = min(polys, key=lambda q: q.distance(Point(0, 0)))
    return float(best.area)


def angle(u: np.ndarray, v: np.ndarray) -> float:
    return float(np.degrees(np.arccos(np.clip(u @ v / np.linalg.norm(u) / np.linalg.norm(v), -1, 1))))


rest_cache: dict = {}


def load(pid: str, h: int) -> dict:
    return dict(np.load(OUT / "posed" / f"{pid}_h{h}.npz"))


def measure(pid: str, h: int) -> dict:
    D = load(pid, h)
    R = rest_cache.setdefault(h, load("L01", h)) if (OUT / "posed" / f"L01_h{h}.npz").exists() else None
    H, Tl = D["heads"], D["tails"]
    out: dict = {}
    if pid == "L01":
        out["rest_identity_max_m"] = {n: float(np.abs(D[n] - (T[f"{n}_rest"] if h == 0 else D[n])).max()) for n in MESHES}
    # intersections
    inter = {}
    for key, A, B in PAIRS:
        ed, loc = crossings(A, D[A], B, D[B])
        ed0, _ = crossings(A, R[A], B, R[B])
        regs = region(loc, H, Tl)
        by: dict = {}
        for r in regs:
            by[r] = by.get(r, 0) + 1
        inter[key] = {"edges": int(len(ed)), "rest_edges": int(len(ed0)), "new": int(len(ed) - len(ed0)),
                      "hits_by_bone": dict(sorted(by.items(), key=lambda x: -x[1])[:8]),
                      "new_edges_list": int(len(set(ed.tolist()) - set(ed0.tolist())))}
    out["intersections"] = inter
    # legs through the longyi / cloth inside the body
    th = through(D["Student_Body"], D["Student_Longyi"], H, Tl)
    th0 = through(R["Student_Body"], R["Student_Longyi"], R["heads"], R["tails"])
    newL = np.setdiff1d(th["legs_through_longyi"], th0["legs_through_longyi"])
    newC = np.setdiff1d(th["longyi_inside_body"], th0["longyi_inside_body"])
    dL = surface_dist(D["Student_Body"][newL], D["Student_Longyi"], TRI["Student_Longyi"])
    dC = surface_dist(D["Student_Longyi"][newC], D["Student_Body"], TRI["Student_Body"])
    out["longyi_penetration"] = {
        "legs_through_cloth_new_vertices": int(len(newL)), "legs_through_cloth_max_depth_mm": float(dL.max() * 1000) if len(dL) else 0.0,
        "legs_through_cloth_over_2mm": int((dL > 0.002).sum()),
        "legs_through_regions": dict(zip(*np.unique(region(D["Student_Body"][newL], H, Tl), return_counts=True))) if len(newL) else {},
        "cloth_inside_body_new_vertices": int(len(newC)), "cloth_inside_body_max_depth_mm": float(dC.max() * 1000) if len(dC) else 0.0,
        "cloth_inside_body_over_2mm": int((dC > 0.002).sum()),
        "legs_through_area_cm2": float(VAREA["Student_Body"][newL].sum() * 1e4),
        "legs_through_over_2mm_area_cm2": float(VAREA["Student_Body"][newL[dL > 0.002]].sum() * 1e4) if len(newL) else 0.0,
        "cloth_inside_area_cm2": float(VAREA["Student_Longyi"][newC].sum() * 1e4),
        "cloth_inside_over_2mm_area_cm2": float(VAREA["Student_Longyi"][newC[dC > 0.002]].sum() * 1e4) if len(newC) else 0.0,
        "rest_baseline": {"legs_through": int(len(th0["legs_through_longyi"])), "cloth_inside": int(len(th0["longyi_inside_body"]))}}
    out["longyi_penetration"]["legs_through_regions"] = {k: int(v) for k, v in out["longyi_penetration"]["legs_through_regions"].items()}
    # stretch
    st = {}
    for n in ("Student_Longyi", "Student_Body", "Student_FlipFlops"):
        e = EDG[n]
        l0 = np.linalg.norm(R[n][e[:, 0]] - R[n][e[:, 1]], axis=1)
        l1 = np.linalg.norm(D[n][e[:, 0]] - D[n][e[:, 1]], axis=1)
        r = l1 / np.maximum(l0, 1e-9)
        mid = (D[n][e[:, 0]] + D[n][e[:, 1]]) / 2
        worst = np.argsort(-np.abs(np.log(r)))[:1]
        st[n] = {"max": float(r.max()), "min": float(r.min()), "p995": float(np.quantile(r, 0.995)),
                 "over_1_4": int((r > 1.4).sum()), "under_0_6": int((r < 0.6).sum()),
                 "worst_at_bone": region(mid[worst], H, Tl)[0]}
        if n == "Student_Longyi":
            z0 = R[n][:, 2]
            hem = (z0[e[:, 0]] < z0.min() + 0.03) & (z0[e[:, 1]] < z0.min() + 0.03)
            st["longyi_hem_rows"] = {"max": float(r[hem].max()), "min": float(r[hem].min())}
    out["stretch"] = st
    # waist / knot rigidity: vertices that are 100% hips follow the hips exactly
    hipsonly = np.where(W["Student_Longyi"][:, bi["hips"]] > 0.999)[0]

    def frame(Hh, Tt):
        """orthonormal frame carried by the hips: its head, tail and the left hip joint (all rigid with the hips)."""
        o = Hh[bi["hips"]]
        y = Tt[bi["hips"]] - o
        y /= np.linalg.norm(y)
        x = Hh[bi["thigh.L"]] - o
        x -= (x @ y) * y
        x /= np.linalg.norm(x)
        return np.stack([x, y, np.cross(x, y)], 1), o

    M0, o0 = frame(R["heads"], R["tails"])
    M1, o1 = frame(H, Tl)
    pred = (R["Student_Longyi"][hipsonly] - o0) @ M0 @ M1.T + o1
    out["waist_knot_rigid_offset_mm"] = float(np.abs(pred - D["Student_Longyi"][hipsonly]).max() * 1000)
    out["waist_knot_vertices"] = int(len(hipsonly))
    # joints
    J = {}
    for name, par, ch, do_sec in JOINTS:
        idx = band(par, ch, R["heads"])
        t0 = thickness(idx, R["Student_Body"], R["heads"], R["tails"], par, ch)
        t1 = thickness(idx, D["Student_Body"], H, Tl, par, ch)
        tr = t1 / np.maximum(t0, 1e-6)
        rp = R["tails"][bi[par]] - R["heads"][bi[par]]
        rc = R["tails"][bi[ch]] - R["heads"][bi[ch]]
        pp = Tl[bi[par]] - H[bi[par]]
        pc = Tl[bi[ch]] - H[bi[ch]]
        rec = {"flex_deg": round(angle(pp, pc) - angle(rp, rc), 1), "band_vertices": int(len(idx)),
               "thickness_median": float(np.median(tr)), "thickness_p5": float(np.quantile(tr, 0.05)),
               "thickness_p95": float(np.quantile(tr, 0.95))}
        if do_sec:
            a0 = section_area(R["Student_Body"], R["heads"], R["tails"], par, ch)
            a1 = section_area(D["Student_Body"], H, Tl, par, ch)
            rec["section_area_ratio"] = float(a1 / a0) if a0 and a0 == a0 else float("nan")
            rec["section_area_rest_cm2"] = float(a0 * 1e4)
        J[name] = rec
    out["joints"] = J
    down = np.array([0, 0, -1.0])
    out["angles"] = {f"upper_arm.{s}_from_vertical": round(angle(Tl[bi[f"upper_arm.{s}"]] - H[bi[f"upper_arm.{s}"]], down), 1) for s in "LR"}
    out["angles"].update({f"thigh.{s}_from_vertical": round(angle(Tl[bi[f"thigh.{s}"]] - H[bi[f"thigh.{s}"]], down), 1) for s in "LR"})
    return out


res = {}
for p in PZ.POSES:
    if p["tier"] != TIER:
        continue
    for h in (0, 1):
        if (OUT / "posed" / f"{p['id']}_h{h}.npz").exists():
            res[f"{p['id']}_h{h}"] = measure(p["id"], h)
            print(p["id"], h, "done", flush=True)
(OUT / f"measure_{TIER}.json").write_text(json.dumps(res, indent=1, default=float))
print("STAGE7B_MEASURE", len(res))
