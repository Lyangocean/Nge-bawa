"""Stage 3, initial pass: cleanup and proportion correction on an isolated copy of the TRELLIS.2 candidate.

    uv run --no-project --python 3.12 --with trimesh --with numpy --with scipy --with pillow \
        python Art/Scripts/stage3_cleanup.py

Non-destructive: reads the read-only original Art/Blockout/feasibility/trellis2/trellis2_seed0.glb and
writes only to Art/Blockout/stage3/. Every step is a parameter here, so the pass can be re-run from
the original at any time. Not a production asset: no retopology, rig or Godot integration.

Steps
 1. Weld UV-split vertices (positions only; UVs stay per corner) and drop loose debris.
 2. Label every face (hair, skin, shirt, longyi, footwear, thanaka, eye white, dark facial paint)
    from the texture, plus position rules, then clean the labels on the mesh graph. Labels are a
    study for the later part split; they don't cut the mesh.
 3. Remove the raised eye rings, brows, mouth and thanaka discs with a bi-harmonic fill of the
    front of the face (nose, ears and fringe held fixed); paint the eyes out of the texture copy.
 4. Pull the back of the hair in toward the skull (soft-knee compression).
 5. Proportions: keep the head, shorten the body with a monotone curve through the sheet's
    landmarks (3.2 heads, skull rule), scale arms rigidly about the shoulders, narrow the longyi.
 6. Matte recolour of a copy of the texture toward the sheet's colours.
 7. Scale to the in-game student's height (1.36 m), soles at 0, and export GLB plus a label preview.

Frame: Blender convention inside this script (x = his left, y = back, z = up); glTF on disk.
"""
from __future__ import annotations

import colorsys
import json
import sys
from pathlib import Path

import numpy as np
import scipy.sparse as sp
import trimesh
from PIL import Image
from scipy.sparse.csgraph import connected_components

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / "Art" / "Blockout" / "feasibility" / "trellis2" / "trellis2_seed0.glb"
OUT = ROOT / "Art" / "Blockout" / "stage3"
ANALYSE_ONLY = "--analyse" in sys.argv   # print landmarks and stop; writes stats only

GAME_HEIGHT = 1.36            # in-game student, soles to top of hair (student.glb bounds)
TARGET_HEADS = 3.2            # skull rule, approved
SKULL_FROM_EYES = 2.56        # sheet: (skull top - chin) / (eyes - chin), from section 4 landmarks
# Sheet landmarks below the chin, in skull-head units (section 4 values, scaled to 3.2 heads total).
BELOW_CHIN = {"shoulder": 0.30, "longyi_top": 0.80, "hem": 1.90, "soles": 2.20}
LONGYI_NARROW = 0.93          # front.png longyi is ~7% wider than the sheet relative to the head (measured)
HAIR_BACK_KEEP = 0.5          # share of the hair protrusion behind the ear plane that is kept
ARM_TARGET_HEADS = 0.94       # sheet: shoulder to fingertip, in skull heads
NOSE_KEEP_RADIUS = 0.022      # vertices this close to the nose tip stay as generated
HAIR_BACK_PLANE = 0.03        # y of the ear plane (normalised units); hair behind it is pulled in
DEBRIS_FACES = 200            # loose pieces smaller than this are removed

LABELS = ["skin", "hair", "shirt", "longyi", "footwear", "thanaka", "eye_white", "face_dark", "unknown"]
L = {n: i for i, n in enumerate(LABELS)}
PREVIEW_RGB = {"skin": (226, 160, 120), "hair": (60, 40, 30), "shirt": (240, 236, 222),
               "longyi": (70, 150, 80), "footwear": (40, 50, 90), "thanaka": (243, 223, 162),
               "eye_white": (250, 250, 250), "face_dark": (200, 40, 160), "unknown": (255, 0, 0)}
# Target colours (sRGB), sampled from the approved sheet's front view; shirt is warm off-white
# (sheet front: skin 245-253,180,125; longyi dark 44,81,49 / light 107,140,72; front.png similar)
TARGET = {"skin": (236, 162, 112), "shirt": (246, 240, 228), "longyi_light": (102, 148, 62),
          "longyi_dark": (36, 84, 46), "footwear": (40, 48, 86), "thanaka": (243, 223, 162)}

stats: dict = {}


def log(*a) -> None:
    print(*a, flush=True)


# ---------------------------------------------------------------------------- load + weld
scene = trimesh.load(SRC)
g = list(scene.geometry.values())[0]
V_split = np.asarray(g.vertices, dtype=np.float64)
F_split = np.asarray(g.faces, dtype=np.int64)
UV = np.asarray(g.visual.uv, dtype=np.float64)
tex = np.asarray(g.visual.material.baseColorTexture.convert("RGB"), dtype=np.float64) / 255.0
TH, TW = tex.shape[:2]

# glTF (x, y up, z front) -> script frame (x = his left, y = back, z = up)
P_split = np.stack([V_split[:, 0], -V_split[:, 2], V_split[:, 1]], axis=1)
key = np.round(P_split / (np.ptp(P_split, axis=0).max() * 1e-6)).astype(np.int64)
_, first, weld = np.unique(key, axis=0, return_index=True, return_inverse=True)
weld = weld.reshape(-1)
P = P_split[first].copy()
F = weld[F_split]
nondegen = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])


def mesh_stats(Pv: np.ndarray, Fv: np.ndarray) -> dict:
    m = trimesh.Trimesh(Pv, Fv, process=False)
    edges = np.sort(m.edges, axis=1)
    _, counts = np.unique(edges, axis=0, return_counts=True)
    n, lab = comps(len(Pv), Fv)
    used = np.unique(lab[Fv[:, 0]])
    return {"faces": int(len(Fv)), "vertices_welded": int(len(np.unique(Fv))),
            "pieces": int(len(used)), "boundary_edges": int((counts == 1).sum()),
            "non_manifold_edges": int((counts > 2).sum()),
            "zero_area_faces": int((m.area_faces < 1e-12).sum())}


def comps(nv: int, Fv: np.ndarray) -> tuple[int, np.ndarray]:
    e = np.concatenate([Fv[:, [0, 1]], Fv[:, [1, 2]], Fv[:, [2, 0]]])
    A = sp.coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(nv, nv))
    return connected_components(A, directed=False)


stats["before"] = mesh_stats(P, F[nondegen])
log("before", stats["before"])

# ---------------------------------------------------------------------------- normalise
lo, hi = P.min(0), P.max(0)
S0 = 1.0 / (hi[2] - lo[2])
P = (P - np.array([(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, lo[2]])) * S0

# ---------------------------------------------------------------------------- debris
n_c, vlab = comps(len(P), F)
flab = vlab[F[:, 0]]
sizes = np.bincount(flab, minlength=n_c)
keep_face = nondegen & (sizes[flab] >= DEBRIS_FACES)
pieces = []
for c in np.argsort(-sizes)[:30]:
    if sizes[c] == 0:
        break
    vs = np.unique(F[flab == c])
    b0, b1 = P[vs].min(0), P[vs].max(0)
    pieces.append({"faces": int(sizes[c]), "kept": bool(sizes[c] >= DEBRIS_FACES),
                   "centre": np.round((b0 + b1) / 2, 3).tolist(), "size": np.round(b1 - b0, 3).tolist()})
stats["pieces_top30"] = pieces
stats["debris_removed_faces"] = int((~keep_face & nondegen).sum())
stats["debris_removed_pieces"] = int(((sizes > 0) & (sizes < DEBRIS_FACES)).sum())
log("pieces >= threshold:", [p for p in pieces if p["kept"]])

# ---------------------------------------------------------------------------- labels
def classify(rgb: np.ndarray) -> np.ndarray:
    r, gch, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx, mn = rgb.max(-1), rgb.min(-1)
    v = mx
    s = np.where(mx > 1e-6, (mx - mn) / np.maximum(mx, 1e-6), 0)
    d = np.maximum(mx - mn, 1e-6)
    h = np.where(mx == r, ((gch - b) / d) % 6, np.where(mx == gch, (b - r) / d + 2, (r - gch) / d + 4)) * 60
    out = np.full(rgb.shape[:-1], L["unknown"], dtype=np.int64)
    out[(h > 60) & (h < 180) & (s > 0.2) & (v > 0.08)] = L["longyi"]
    out[(h >= 200) & (h < 300) & (v > 0.55)] = L["shirt"]
    out[(h >= 190) & (h < 300) & (v <= 0.55)] = L["footwear"]
    out[(s < 0.12) & (v > 0.6)] = L["eye_white"]
    out[(h >= 30) & (h < 60) & (s >= 0.12) & (s < 0.5) & (v > 0.7)] = L["thanaka"]
    out[((h < 40) | (h > 340)) & (s >= 0.45) & (v > 0.32)] = L["skin"]
    out[(v <= 0.32) & ((h < 60) | (h > 330) | (s < 0.2))] = L["hair"]
    return out


def sample(uv: np.ndarray) -> np.ndarray:
    x = np.clip(np.round(uv[:, 0] * (TW - 1)), 0, TW - 1).astype(int)
    y = np.clip(np.round((1 - uv[:, 1]) * (TH - 1)), 0, TH - 1).astype(int)
    return tex[y, x]


# majority of 4 samples per face (centroid + three points toward the corners)
uvf = UV[F_split]
votes = []
for wts in ((1 / 3, 1 / 3, 1 / 3), (0.6, 0.2, 0.2), (0.2, 0.6, 0.2), (0.2, 0.2, 0.6)):
    votes.append(classify(sample((uvf * np.array(wts)[None, :, None]).sum(1))))
votes = np.stack(votes, 1)
lab = np.array([np.bincount(r, minlength=len(LABELS)).argmax() for r in votes])

cent = P[F].mean(1)
# position rules: the colour alone can't tell brows from hair, or sclera from a shirt highlight
z_top = P[:, 2].max()
head = cent[:, 2] > 0.66
face_front = head & (cent[:, 1] < -0.02) & (np.abs(cent[:, 0]) < 0.11) & (cent[:, 2] < 0.86)
lab[(lab == L["hair"]) & face_front & (cent[:, 2] < 0.83)] = L["face_dark"]
lab[(lab == L["eye_white"]) & ~face_front] = L["shirt"]
lab[(lab == L["footwear"]) & (cent[:, 2] > 0.08)] = L["hair"]
lab[(lab == L["hair"]) & (cent[:, 2] < 0.08)] = L["footwear"]
lab[(lab == L["thanaka"]) & ~face_front] = L["skin"]
lab[(lab == L["face_dark"]) & ~face_front] = L["hair"]
raw_lab = lab.copy()

# face adjacency on the welded mesh, for label smoothing and island cleanup
tm = trimesh.Trimesh(P, F, process=False)
adj = tm.face_adjacency
nf = len(F)
A = sp.coo_matrix((np.ones(2 * len(adj)), (np.r_[adj[:, 0], adj[:, 1]], np.r_[adj[:, 1], adj[:, 0]])),
                  shape=(nf, nf)).tocsr()


def label_islands(lb: np.ndarray) -> tuple[int, np.ndarray]:
    same = lb[adj[:, 0]] == lb[adj[:, 1]]
    a = adj[same]
    M = sp.coo_matrix((np.ones(len(a)), (a[:, 0], a[:, 1])), shape=(nf, nf))
    return connected_components(M, directed=False)


def smooth_labels(lb: np.ndarray, iters: int) -> np.ndarray:
    onehot = sp.csr_matrix((np.ones(nf), (np.arange(nf), lb)), shape=(nf, len(LABELS)))
    for _ in range(iters):
        cnt = (A @ onehot).toarray() + onehot.toarray() * 1.5
        cnt[:, L["unknown"]] = 0.01          # unknown never wins a vote while any neighbour is known
        lb = cnt.argmax(1)
        onehot = sp.csr_matrix((np.ones(nf), (np.arange(nf), lb)), shape=(nf, len(LABELS)))
    return lb


n_isl_raw, _ = label_islands(np.where(keep_face, raw_lab, -1))
lab = smooth_labels(lab, 3)
# absorb small islands into their surroundings (except deliberate small facial paint)
for _ in range(4):
    n_isl, isl = label_islands(lab)
    isz = np.bincount(isl)
    small = (lab == L["unknown"]) | (isz[isl] < 60) & ~np.isin(lab, [L["eye_white"], L["face_dark"], L["thanaka"]])
    small |= (isz[isl] < 8)
    if not small.any():
        break
    onehot = sp.csr_matrix((np.ones(nf), (np.arange(nf), lab)), shape=(nf, len(LABELS))).toarray()
    onehot[small] = 0
    nb = (A @ onehot)
    nb[:, L["unknown"]] = 0.01
    lab = np.where(small, nb.argmax(1), lab)
lm_chin_guess = 0.665   # measured chin height (normalised); landmarks() runs after this step
# TRELLIS painted a skin-coloured spot on the crown and behind the head: no skin can be there
lab[(lab == L["skin"]) & (cent[:, 2] > lm_chin_guess + 0.06) & (cent[:, 1] > 0.04)] = L["hair"]
lab[(lab == L["skin"]) & (cent[:, 2] > 0.90)] = L["hair"]
n_isl, isl = label_islands(np.where(keep_face, lab, -1))
stats["label_islands_raw"] = int(n_isl_raw)
stats["label_islands_clean"] = int(n_isl)
stats["label_faces"] = {n: int(((lab == i) & keep_face).sum()) for i, n in enumerate(LABELS)}
stats["label_changed_by_cleanup_pct"] = round(100 * float(((lab != raw_lab) & keep_face).mean()), 2)
log("labels", stats["label_faces"], "islands raw/clean", n_isl_raw, n_isl)

# ---------------------------------------------------------------------------- landmarks
def vmask(label_ids: list[int]) -> np.ndarray:
    m = np.zeros(len(P), bool)
    m[np.unique(F[np.isin(lab, label_ids) & keep_face])] = True
    return m


def landmarks(Pv: np.ndarray) -> dict:
    z = Pv[:, 2]
    lm = {"top": float(z.max())}
    eyes = vmask([L["eye_white"]])
    lm["eyes"] = float(np.median(z[eyes]))
    # chin: going up the front centre column, the surface jumps forward from the neck to the chin
    col = np.abs(Pv[:, 0]) < 0.02
    prof = []
    for zc in np.arange(lm["eyes"] - 0.16, lm["eyes"] - 0.03, 0.004):
        sel = col & (np.abs(z - zc) < 0.003)
        if sel.any():
            prof.append((zc, Pv[sel, 1].min()))
    prof = np.array(prof)
    jump = -np.diff(prof[:, 1])
    lm["chin"] = float(prof[np.argmax(jump), 0])
    # skull top (hair excluded) can't be seen, so two estimates from the sheet are averaged:
    # (a) from the eye line, (b) the hair dome sits ~0.1 head above the skull
    hair = vmask([L["hair"]])
    tops = [z[hair & (np.abs(Pv[:, 0] - x) < 0.005)].max() for x in np.arange(-0.08, 0.081, 0.01)
            if (hair & (np.abs(Pv[:, 0] - x) < 0.005)).any()]
    lm["hair_dome_top"] = float(np.median(tops))
    est_a = lm["chin"] + SKULL_FROM_EYES * (lm["eyes"] - lm["chin"])
    est_b = lm["chin"] + (lm["hair_dome_top"] - lm["chin"]) / 1.1
    lm["skull_top_est"] = (est_a + est_b) / 2
    lm["skull_top_spread"] = abs(est_a - est_b)
    lm["head_skull"] = lm["skull_top_est"] - lm["chin"]
    sh = vmask([L["shirt"]]) & (np.abs(Pv[:, 0]) > 0.12)
    lm["shoulder"] = float(z[sh].max())
    ly = vmask([L["longyi"]])
    lm["longyi_top"] = float(np.percentile(z[ly & (Pv[:, 1] > 0.0) & (np.abs(Pv[:, 0]) < 0.08)], 99.5))
    lm["hem"] = float(np.percentile(z[ly], 0.2))
    front_ly = ly & (z > lm["hem"] + 0.1)
    ymin = Pv[front_ly, 1].min()
    lm["knot"] = float(np.median(z[front_ly & (Pv[:, 1] < ymin + 0.015)]))
    lm["heads_skull_rule"] = lm["skull_top_est"] / lm["head_skull"]
    lm["heads_hair_dome_rule"] = lm["hair_dome_top"] / (lm["hair_dome_top"] - lm["chin"])
    hh = hair & (z > lm["chin"])
    lm["head_width_hair"] = float(np.ptp(Pv[hh, 0]))
    above = z > lm["chin"]
    lm["head_depth"] = float(np.ptp(Pv[above, 1]))
    band = ly & (np.abs(z - (lm["hem"] + 0.11)) < 0.01)
    lm["longyi_width_low"] = float(np.ptp(Pv[band, 0]))
    lm["longyi_depth_low"] = float(np.ptp(Pv[band, 1]))
    # below-chin landmarks in skull-head units, the sheet's convention
    h = lm["head_skull"]
    for k in ("shoulder", "longyi_top", "knot", "hem"):
        lm[k + "_heads_below_chin"] = (lm["chin"] - lm[k]) / h
    lm["soles_heads_below_chin"] = lm["chin"] / h
    return {k: round(v, 4) for k, v in lm.items()}


lm0 = landmarks(P)
stats["landmarks_before"] = lm0
log("landmarks before", lm0)
if ANALYSE_ONLY:
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "stats_analyse_only.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
    sys.exit(0)

# ---------------------------------------------------------------------------- 1b. small pieces
# Pieces above the debris threshold are kept unless they are (a) tiny and sealed inside the body
# (rays in all six directions hit the main surface) or (b) a raised paint feature on the face
# (pupil, mouth) that the face overlay will replace.
main_c = int(np.argmax(sizes))
main_faces = keep_face & (flab == main_c)
main_tm = trimesh.Trimesh(P, F[main_faces], process=False)
dirs = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)
removed_pieces = []
for c in np.where((sizes >= DEBRIS_FACES))[0]:
    if c == main_c:
        continue
    fm = keep_face & (flab == c)
    vs = np.unique(F[fm])
    b0, b1 = P[vs].min(0), P[vs].max(0)
    ctr = (b0 + b1) / 2
    hits = main_tm.ray.intersects_any(np.repeat(ctr[None], 6, 0), dirs)
    plab = np.bincount(lab[fm], minlength=len(LABELS)).argmax()
    on_face = (ctr[2] > lm0["chin"] - 0.01) & (ctr[2] < lm0["eyes"] + 0.03) & (ctr[1] < -0.06) & (abs(ctr[0]) < 0.09)
    reason = None
    if hits.all() and (b1 - b0).max() < 0.03:
        reason = "sealed inside the body"
    elif on_face and plab != L["hair"]:
        reason = f"raised facial paint ({LABELS[plab]})"
    if reason:
        keep_face &= ~fm
        removed_pieces.append({"faces": int(fm.sum()), "centre": np.round(ctr, 3).tolist(), "why": reason})
stats["removed_pieces"] = removed_pieces
log("removed pieces", removed_pieces)

P0_cache = P.copy()   # normalised, debris removed, before any reshaping (used by stage 4A)

# ---------------------------------------------------------------------------- vertex graph
Fk = F[keep_face]
e = np.concatenate([Fk[:, [0, 1]], Fk[:, [1, 2]], Fk[:, [2, 0]]])
e = np.unique(np.sort(e, 1), axis=0)
nv = len(P)
Adj = sp.coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(nv, nv)).tocsr()
deg = np.asarray(Adj.sum(1)).ravel()
deg[deg == 0] = 1
Wn = sp.diags(1.0 / deg) @ Adj          # uniform neighbour average


def diffuse(w: np.ndarray, iters: int) -> np.ndarray:
    for _ in range(iters):
        w = 0.5 * w + 0.5 * (Wn @ w)
    return w


def vlabel_mask(names: list[str]) -> np.ndarray:
    m = np.zeros(nv)
    m[np.unique(Fk[np.isin(lab[keep_face], [L[n] for n in names])])] = 1.0
    return m


z = P[:, 2]
chin, eyes, h = lm0["chin"], lm0["eyes"], lm0["head_skull"]

# ---------------------------------------------------------------------------- 3. face relief
nose_tip_z = z[(np.abs(P[:, 0]) < 0.02) & (z > chin) & (z < eyes)][np.argmin(P[(np.abs(P[:, 0]) < 0.02) & (z > chin) & (z < eyes), 1])]
nose = P[(np.abs(P[:, 0]) < 0.02) & (np.abs(z - nose_tip_z) < 0.002)][np.argmin(P[(np.abs(P[:, 0]) < 0.02) & (np.abs(z - nose_tip_z) < 0.002), 1])]
# Attempt 1 (masked Taubin smoothing, 80 passes) left the eye rings and thanaka discs standing, so
# it was replaced by attempt 2: a bi-harmonic fill. Face vertices are solved so the bi-Laplacian is
# zero, with everything outside (fringe, ears, jaw edge, nose) held fixed: the result is the
# smoothest surface that meets the surrounding face, with no relief left inside.
# hair is pinned only where it is real hair (fringe above the brows, side locks); dark paint on the
# face that the labeller called hair stays free. Only front-facing vertices move, so the jaw
# underside and the neck keep their shape.
hair_v = (vlabel_mask(["hair"]) > 0) & ((z > eyes + 0.035) | (np.abs(P[:, 0]) > 0.085))
# (a front-facing normal test was tried and dropped: TRELLIS's normals are inconsistent, so it pinned
# scattered vertices and left dents.) The jaw underside is excluded by height instead.
region = (np.abs(P[:, 0]) < 0.105) & (P[:, 1] < -0.035) & (z > chin + 0.004) & (z < eyes + 0.065) & ~hair_v
# close pinholes: a vertex whose neighbours are mostly in the region joins it
for _ in range(3):
    region |= ((Wn @ region.astype(float)) > 0.6) & ~hair_v & (z > chin + 0.004)
dn = np.linalg.norm(P - nose, axis=1)
free = region & (dn > NOSE_KEEP_RADIUS)
# keep the face patches (eyes, cheeks, mouth may be separate patches around the pinned nose);
# drop stray specks of a few vertices
sub = Adj[free][:, free]
nc, cl = connected_components(sub, directed=False)
fi = np.where(free)[0]
csz = np.bincount(cl)
free[:] = False
free[fi[csz[cl] >= 40]] = True
stats["face_patches"] = int((csz >= 40).sum())
Lap = sp.identity(nv, format="csr") - Wn
L2 = (Lap @ Lap).tocsr()
U, K = np.where(free)[0], np.where(~free)[0]
from scipy.sparse.linalg import spsolve
Pf = P.copy()
A_uu = L2[U][:, U].tocsc()
rhs = -(L2[U][:, K] @ P[K])
for ax in range(3):
    Pf[U, ax] = spsolve(A_uu, rhs[:, ax])
face_move = np.linalg.norm(Pf - P, axis=1)
stats["face_faired_vertices"] = int(len(U))
stats["face_relief_removed_mm_at_game_scale_p99"] = round(float(np.percentile(face_move[U], 99)) * GAME_HEIGHT * 1000, 2)
P = Pf

# ---------------------------------------------------------------------------- 4. hair back
y0 = HAIR_BACK_PLANE
hairish = np.clip(diffuse(vlabel_mask(["hair"]), 3) * 1.5, 0, 1)
zr = np.clip((z - (chin - 0.06)) / 0.08, 0, 1)
d = P[:, 1] - y0
k0 = 0.03
d_new = np.where(d > 0, d * HAIR_BACK_KEEP + (1 - HAIR_BACK_KEEP) * k0 * np.tanh(d / k0), d)
wb = hairish * zr
P[:, 1] = P[:, 1] + wb * (d_new - d)
stats["hair_back_depth_before"] = round(float(lm0["head_depth"]), 4)

# ---------------------------------------------------------------------------- 5. proportions
def pchip(xk: np.ndarray, yk: np.ndarray, x: np.ndarray) -> np.ndarray:
    hk = np.diff(xk)
    dk = np.diff(yk) / hk
    m = np.zeros_like(xk)
    for i in range(1, len(xk) - 1):
        if dk[i - 1] * dk[i] > 0:
            w1, w2 = 2 * hk[i] + hk[i - 1], hk[i] + 2 * hk[i - 1]
            m[i] = (w1 + w2) / (w1 / dk[i - 1] + w2 / dk[i])
    m[0], m[-1] = dk[0], dk[-1]
    i = np.clip(np.searchsorted(xk, x) - 1, 0, len(xk) - 2)
    t = (x - xk[i]) / hk[i]
    h00, h10, h01, h11 = 2 * t**3 - 3 * t**2 + 1, t**3 - 2 * t**2 + t, -2 * t**3 + 3 * t**2, t**3 - t**2
    return h00 * yk[i] + h10 * hk[i] * m[i] + h01 * yk[i + 1] + h11 * hk[i] * m[i + 1]


c_new = BELOW_CHIN["soles"] * h
FOOT = 0.045
xk = np.array([0.0, FOOT, lm0["hem"], lm0["longyi_top"], chin, chin + 0.05, 1.2])
yk = np.array([0.0, FOOT, c_new - BELOW_CHIN["hem"] * h, c_new - BELOW_CHIN["longyi_top"] * h,
               c_new, c_new + 0.05, 1.2 - chin + c_new])
stats["z_keypoints"] = {"from": np.round(xk, 4).tolist(), "to": np.round(yk, 4).tolist()}
Z = pchip(xk, yk, z)
P_t = P.copy()
P_t[:, 2] = Z

# longyi narrowing (not the arms), full below the waistband, none at its top
ly_axis_y = float(np.median(P[vlabel_mask(["longyi"]) > 0, 1]))
nw = np.clip((lm0["longyi_top"] - 0.02 - z) / 0.08, 0, 1) * (z > FOOT + 0.02)
arm = (vlabel_mask(["skin", "shirt"]) > 0) & (np.abs(P[:, 0]) > 0.125) & (z > lm0["hem"] + 0.04) & (z < lm0["shoulder"] + 0.03)
armw = np.clip(diffuse(arm.astype(float), 6) * 1.6, 0, 1)
armw[z > lm0["shoulder"] + 0.05] = 0
sn = 1 - (1 - LONGYI_NARROW) * nw * (1 - armw)
P_t[:, 0] *= sn
P_t[:, 1] = ly_axis_y + (P[:, 1] - ly_axis_y) * sn

# arms: rigid uniform scale about the shoulder joint, which itself follows the torso curve
tip_len = []
for sgn in (-1, 1):
    side = (np.sign(P[:, 0]) == sgn) & (armw > 0.5)
    piv = np.array([sgn * 0.12, float(np.median(P[side, 1])), lm0["shoulder"] - 0.03])
    tip_len.append(np.linalg.norm(P[side] - piv, axis=1).max())
arm_len = float(np.mean(tip_len))
arm_scale = float(np.clip(ARM_TARGET_HEADS * h / arm_len, 0.85, 1.05))
stats["arm_length_heads_before"] = round(arm_len / h, 3)
stats["arm_scale"] = round(arm_scale, 3)
P_a = P.copy()
for sgn in (-1, 1):
    side = np.sign(P[:, 0]) == sgn
    piv = np.array([sgn * 0.12, float(np.median(P[side & (armw > 0.5), 1])), lm0["shoulder"] - 0.03])
    piv_new = piv.copy()
    piv_new[2] = pchip(xk, yk, np.array([piv[2]]))[0]
    P_a[side] = piv_new + arm_scale * (P[side] - piv)
P = (1 - armw[:, None]) * P_t + armw[:, None] * P_a

lm1 = landmarks(P)
stats["landmarks_after_normalised_units"] = lm1
log("landmarks after", lm1)

# ---------------------------------------------------------------------------- 6. texture
def raster_labels() -> np.ndarray:
    from PIL import ImageDraw
    img = Image.new("L", (TW, TH), 255)
    dr = ImageDraw.Draw(img)
    uvp = np.stack([UV[:, 0] * (TW - 1), (1 - UV[:, 1]) * (TH - 1)], 1)
    for fi in np.where(keep_face)[0]:
        tri = uvp[F_split[fi]]
        dr.polygon([tuple(t) for t in tri], fill=int(lab[fi]))
    a = np.asarray(img).astype(np.int64)
    from scipy.ndimage import distance_transform_edt
    idx = distance_transform_edt(a == 255, return_distances=False, return_indices=True)
    return a[idx[0], idx[1]]


tl = raster_labels()
tc = classify(tex)
lum = tex @ np.array([0.2126, 0.7152, 0.0722])
new = tex.copy()


def shade(target: tuple, mask: np.ndarray, keep: float) -> None:
    t = np.array(target, float) / 255.0
    ref = np.median(lum[mask]) if mask.any() else 1.0
    f = np.clip((lum[mask] / max(ref, 1e-3)) ** keep, 0.7, 1.15)
    new[mask] = np.clip(t[None] * f[:, None], 0, 1)


skin_m = (tl == L["skin"]) & (tc == L["skin"])
skin_m |= np.isin(tl, [L["eye_white"], L["face_dark"], L["thanaka"]]) & (tc == L["skin"])
shade(TARGET["skin"], skin_m, 0.5)
shade(TARGET["shirt"], (tl == L["shirt"]) & (lum > 0.25), 0.6)
shade(TARGET["footwear"], (tl == L["footwear"]) & (tc != L["skin"]), 0.5)
shade(TARGET["thanaka"], (tc == L["thanaka"]) & np.isin(tl, [L["skin"], L["thanaka"]]), 0.3)
hair_fill = np.median(tex[(tl == L["hair"]) & (tc == L["hair"])], axis=0)
crown = (tl == L["hair"]) & (tc == L["skin"]) & (lum > 0.3)
new[crown] = hair_fill * np.clip(lum[crown] / max(np.median(lum[crown]), 1e-3), 0.8, 1.2)[:, None] if crown.any() else new[crown]
stats["hair_texels_repainted_from_skin"] = int(crown.sum())
ew = (tl == L["eye_white"]) | ((tc == L["eye_white"]) & np.isin(tl, [L["skin"], L["face_dark"]]))
new[ew] = np.array([250, 248, 242]) / 255.0
lm_ = tl == L["longyi"]
lo_, hi_ = np.percentile(lum[lm_], [12, 88])
t = np.clip((lum[lm_] - lo_) / (hi_ - lo_), 0, 1)
t = t * t * (3 - 2 * t)
dk, lt = np.array(TARGET["longyi_dark"]) / 255.0, np.array(TARGET["longyi_light"]) / 255.0
new[lm_] = dk[None] + (lt - dk)[None] * t[:, None]
# face: TRELLIS's painted eyes, brows and mouth are painted out to plain skin, because the
# 4x4 face atlas overlay supplies them in game. Thanaka stays as a soft painted texture.
face_faces = keep_face & face_front & np.isin(lab, [L["skin"], L["eye_white"], L["face_dark"]])
fl = np.full(nf, 255, np.int64)
fl[face_faces] = 1
from PIL import ImageDraw
_img = Image.new("L", (TW, TH), 0)
_dr = ImageDraw.Draw(_img)
_uvp = np.stack([UV[:, 0] * (TW - 1), (1 - UV[:, 1]) * (TH - 1)], 1)
for fi_ in np.where(face_faces)[0]:
    _dr.polygon([tuple(t) for t in _uvp[F_split[fi_]]], fill=1)
from scipy.ndimage import binary_dilation
face_tex = binary_dilation(np.asarray(_img) > 0, iterations=2) & (tc != L["thanaka"])
new[face_tex] = np.array(TARGET["skin"]) / 255.0
tex_img = Image.fromarray((new * 255).round().astype(np.uint8), "RGB")

# ---------------------------------------------------------------------------- 7. export
S1 = GAME_HEIGHT / P[:, 2].max()
P_game = P * S1
OUT.mkdir(parents=True, exist_ok=True)
P_out_split = P_game[weld]
V_out = np.stack([P_out_split[:, 0], P_out_split[:, 2], -P_out_split[:, 1]], 1)
Fs = F_split[keep_face]
used = np.unique(Fs)
remap = -np.ones(len(V_out), np.int64)
remap[used] = np.arange(len(used))
mat = trimesh.visual.material.PBRMaterial(name="Student_Stage3", baseColorTexture=tex_img,
                                          metallicFactor=0.0, roughnessFactor=0.9)
out_mesh = trimesh.Trimesh(V_out[used], remap[Fs], visual=trimesh.visual.TextureVisuals(uv=UV[used], material=mat),
                           process=False)
out_mesh.export(OUT / "student_stage3.glb")
tex_img.save(OUT / "student_stage3_basecolor.png")

prev = trimesh.Scene()
for i, n in enumerate(LABELS):
    fm = keep_face & (lab == i)
    if not fm.any():
        continue
    fs = F_split[fm]
    u = np.unique(fs)
    rm = -np.ones(len(V_out), np.int64)
    rm[u] = np.arange(len(u))
    pm = trimesh.visual.material.PBRMaterial(name=n, baseColorFactor=list(PREVIEW_RGB[n]) + [255],
                                             metallicFactor=0.0, roughnessFactor=0.9)
    prev.add_geometry(trimesh.Trimesh(V_out[u], rm[fs], visual=trimesh.visual.TextureVisuals(material=pm),
                                      process=False), geom_name=n)
prev.export(OUT / "student_stage3_labels.glb")

stats["after"] = mesh_stats(P_game, F[keep_face])
stats["game_height_m"] = GAME_HEIGHT
stats["params"] = {"NOSE_KEEP_RADIUS": NOSE_KEEP_RADIUS, "HAIR_BACK_KEEP": HAIR_BACK_KEEP,
                   "HAIR_BACK_PLANE": HAIR_BACK_PLANE, "LONGYI_NARROW": LONGYI_NARROW,
                   "ARM_TARGET_HEADS": ARM_TARGET_HEADS, "DEBRIS_FACES": DEBRIS_FACES}
(OUT / "stats.json").write_text(json.dumps(stats, indent=2), encoding="utf-8")
# hand-over for stage 4A (head proof of concept): source geometry, labels and the placement used here
np.savez_compressed(OUT / "stage3_cache.npz", P0=P0_cache, F=F, F_split=F_split, weld=weld, UV=UV,
                    lab=lab, keep_face=keep_face, chin=chin, eyes=eyes, head_skull=h, c_new=c_new, S1=S1)
log("after", stats["after"])
log("wrote", OUT)
