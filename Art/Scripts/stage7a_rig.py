"""Stage 7A: skeleton, designed skin weights and the Hitched shape for the approved Stage 6B character.
Isolated: reads Art/Blockout/stage6b/ (and the production student.glb, read-only, for the bone conventions)
and writes only Art/Blockout/stage7a/.

    uv run --no-project --python 3.12 --with numpy --with scipy --with trimesh --with embreex \
        --with pymeshlab --with networkx --with rtree --with pillow --with shapely \
        python Art/Scripts/stage7a_rig.py

Needs Art/Blockout/stage7a/landmarks_capture.pkl (stage7a_capture.py): the ring indices of the 6B template.

* Skeleton: the production 28 bones (same names, parents, connections and roll conventions) fitted to the
  6B template's designed joint loops, plus 15 finger bones per hand and 4 longyi hem bones (62 in all).
* Weights: designed, not automatic. Every weight is a function of the vertex's place in the designed
  template (part, ring, height, distance along the limb axis) with linear or smoothstep blends across the
  joint loops; one Laplacian pass smooths the torso/arm/leg junctions. Rigid parts (collar, flip-flops) copy
  the weights of the body surface they sit on. Max 4 influences, normalised.
* Hitched: the longyi below mid-thigh is lifted to just above the knee and gathered (monotone height remap,
  so rows never cross), tightened 10% toward the legs, then pushed out wherever it comes within 3 mm of a leg.
* Output: student_stage7a_rig.glb = the 6B file with its mesh, UV, normal, material and image data byte
  for byte, plus joints, a skin, JOINTS_0/WEIGHTS_0 and the Hitched morph target. rig_data.npz feeds
  stage7a_build_blend.py (the Blender source). stats.json holds the validation numbers.
"""
from __future__ import annotations

import json
import math
import pickle
import struct
import sys
from pathlib import Path

import numpy as np
import trimesh
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage6_body as s  # noqa: E402
from glb_tools import CT, NC, _split, read  # noqa: E402
from stage4d_hair import S1, c_new, chin  # noqa: E402

ROOT = s.ROOT
B6 = ROOT / "Art" / "Blockout" / "stage6b"
OUT = ROOT / "Art" / "Blockout" / "stage7a"
SRC = B6 / "student_stage6b.glb"
PROD = ROOT / "Game" / "assets" / "art" / "student.glb"
OUT_GLB = OUT / "student_stage7a_rig.glb"
HEAD_NODES = ["Student_HeadSkin", "Student_Ear_R", "Student_Ear_L", "Student_FaceOverlay", "Student_Hair"]
NODES = ["Student_Body", "Student_Longyi", "Student_FlipFlops", *HEAD_NODES, "Student_HairTuft"]
MM = 0.001 / S1                      # one game millimetre in normalised units

# ---- frames -------------------------------------------------------------------------------------------
def n2b(P: np.ndarray) -> np.ndarray:
    """normalised template frame (x his left, y back, z up) -> Blender metres (front = -Y, Z up)."""
    P = np.asarray(P, float)
    return S1 * np.stack([P[:, 0], P[:, 1], P[:, 2] - chin + c_new], 1)


def b2g(B: np.ndarray) -> np.ndarray:
    return np.stack([B[:, 0], B[:, 2], -B[:, 1]], 1)


def n2g(P: np.ndarray) -> np.ndarray:
    return b2g(n2b(P))


def g2n(G: np.ndarray) -> np.ndarray:
    G = np.asarray(G, float)
    q = np.stack([G[:, 0], -G[:, 2], G[:, 1]], 1) / S1
    q[:, 2] += chin - c_new
    return q


def unit(v: np.ndarray) -> np.ndarray:
    return v / np.linalg.norm(v, axis=-1, keepdims=True)


def sstep(a: float, b: float, x) -> np.ndarray:
    """smoothstep from a (0) to b (1); a may be larger than b."""
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def lstep(a: float, b: float, x) -> np.ndarray:
    return np.clip((np.asarray(x, float) - a) / (b - a), 0.0, 1.0)


# ---- inputs -------------------------------------------------------------------------------------------
cap = pickle.load(open(OUT / "landmarks_capture.pkl", "rb"))
assert all(cap["identical_to_stage6b"].values())
tp = np.load(B6 / "template.npz")
P, faces, fpart = tp["P"], tp["faces"], tp["fpart"].astype(str)
part = np.array(cap["part"], dtype=str)
assert len(part) == len(P)
assert np.allclose(n2g(P[~np.isnan(P[:, 0])][:50]), s.to_game(P[~np.isnan(P[:, 0])][:50]))
rg = np.load(B6 / "rigid.npz")
lp = np.load(B6 / "lowpoly.npz")
G = read(SRC)
for n in NODES:
    assert len(G[n]) == 1, n
GP = {n: G[n][0]["POSITION"].astype(float) for n in NODES}


def used_of(sel: np.ndarray) -> np.ndarray:
    return np.array(sorted({int(v) for f in faces[sel] for v in f if v >= 0}))


body_used = used_of(fpart != "longyi")
ly_used = used_of(fpart == "longyi")
nb_t, nl_t = len(body_used), len(ly_used)
body_V = np.vstack([P[body_used], rg["collar_V"]])
ly_V = np.vstack([P[ly_used], rg["knot_V"]])
assert np.allclose(s.to_blender(body_V), lp["Student_Body_V"], atol=1e-9)
assert np.allclose(s.to_blender(ly_V), lp["Student_Longyi_V"], atol=1e-9)
stats: dict = {"inputs": {"template_vertices_body": int(nb_t), "collar_vertices": len(rg["collar_V"]),
                          "template_vertices_longyi": int(nl_t), "knot_vertices": len(rg["knot_V"])}}

# template adjacency (all template faces)
adj: dict[int, set] = {}
for f in faces:
    f = [int(v) for v in f if v >= 0]
    for a, b in zip(f, f[1:] + f[:1]):
        adj.setdefault(a, set()).add(b)
        adj.setdefault(b, set()).add(a)


def cen(idx) -> np.ndarray:
    return P[np.asarray(idx, int).ravel()].mean(0)


# ---- landmarks (normalised frame) ---------------------------------------------------------------------
TORSO_Z = np.array(s.TORSO_Z)
yc = np.array(cap["torso"]["yc"], float)


def y_at(z: float) -> float:
    return float(np.interp(z, TORSO_Z, yc))


# spine chain heights (normalised). Neck/head follow the measured neck: rows 0.650/0.659 join the head skin.
HS_n = g2n(GP["Student_HeadSkin"])
J = {"hips": 0.400, "spine": 0.495, "chest": 0.560, "neck": 0.636, "head": 0.690}   # chin (front, lowest) 0.717
BAND = {"spine": 0.022, "chest": 0.030, "neck": 0.020, "head": 0.012}
skull_top = float(HS_n[:, 2].max())
front = HS_n[(HS_n[:, 1] < np.percentile(HS_n[:, 1], 10))]
stats["head_measure"] = {"headskin_min_z": round(float(HS_n[:, 2].min()), 4), "skull_top_z": round(skull_top, 4),
                         "front_lowest_z (chin region)": round(float(front[:, 2].min()), 4)}

side_keys = {1.0: "L", -1.0: "R"}
LM: dict = {}
for side, sk in side_keys.items():
    A = cap["arms"][side]
    H = cap["hands"][side]
    hf = cap["hf"][side]
    S_ = cen(A["hole"])
    rings = A["arms"]
    E = cen(rings[4])          # centre of the three elbow loops (ARM_T 0.029 / 0.036 / 0.043)
    Wr = cen(rings[10])        # centre of the three wrist loops (0.085 / 0.093 / 0.100)
    K = cen(H["knuckle"])
    HP = P[np.asarray(A["hole"], int)]
    rh = float(np.linalg.norm(HP - S_, axis=1).mean())
    # shoulder joint: near the top of the arm-hole (sleeve seam) ring, slightly inside it, not at its centre
    z_top, z_bot = float(HP[:, 2].max()), float(HP[:, 2].min())
    S_joint = np.array([S_[0] - side * 0.3 * rh, S_[1], z_top - 0.15 * (z_top - z_bot)])
    LM[sk] = {"S": S_joint, "Sc": S_, "E": E, "W": Wr, "K": K, "hf": hf, "H": H, "A": A, "rh": rh,
              "ring_kd": cKDTree(HP)}
    Lg = cap["legs"]["legs"][side]
    toe = np.array([side * s.TOE[0], s.TOE[1], s.TOE[2]])
    heading = unit((toe - s.leg_axis(0.07, side)) * np.array([1, 1, 0]))
    hc = cen(Lg["foot"][0])
    Lf = float((toe - hc) @ heading)
    ball = hc + heading * 0.68 * Lf
    ball[2] = s.SOLE_Z + 0.008
    tip = hc + heading * 1.0 * Lf
    tip[2] = s.SOLE_Z + 0.006
    LM[sk].update({"HIP": np.array([side * s.HIP[0], s.HIP[1], s.HIP[2]]),
                   "KNEE": np.array([side * s.KNEE[0], s.KNEE[1], s.KNEE[2]]),
                   "ANKLE": np.array([side * s.ANKLE[0], s.ANKLE[1], s.ANKLE[2]]),
                   "hc": hc, "heading": heading, "Lf": Lf, "BALL": ball, "TIP": tip, "Lg": Lg})

# left/right asymmetry of the fitted landmarks, then symmetrise (one skeleton, mirrored poses)
MIR = np.array([-1.0, 1.0, 1.0])
asym = {}
for key in ("S", "Sc", "E", "W", "K", "BALL", "TIP"):
    d = LM["L"][key] - LM["R"][key] * MIR
    asym[key] = round(float(np.linalg.norm(d)) / MM, 2)
    m = 0.5 * (LM["L"][key] + LM["R"][key] * MIR)
    LM["L"][key], LM["R"][key] = m, m * MIR
stats["landmark_asymmetry_mm_before_symmetrising"] = asym
# clavicle head: beside the neck base (the 6B shoulder tops are the shirt's top rows, ~8 cm above the arm hole)
for side, sk in side_keys.items():
    S_ = LM[sk]["S"]
    LM[sk]["C0"] = np.array([side * 0.30 * abs(S_[0]), S_[1], 0.624])

# ---- bones (Blender frame, production conventions) -----------------------------------------------------
FRONT, UP = (0.0, -1.0, 0.0), (0.0, 0.0, 1.0)
bones: list[dict] = []


def add(name: str, head, tail, parent: str | None, connected: bool = False, align=FRONT, frame: str = "n") -> None:
    h = n2b(np.array([head]))[0] if frame == "n" else np.array(head, float)
    t = n2b(np.array([tail]))[0] if frame == "n" else np.array(tail, float)
    if connected:
        ph = next(b for b in bones if b["name"] == parent)
        h = ph["tail"].copy()
    bones.append({"name": name, "head": h, "tail": t, "parent": parent, "connected": connected,
                  "align": np.array(align, float)})


def spine_pt(z: float) -> np.ndarray:
    return np.array([0.0, y_at(min(z, TORSO_Z[-1])), z])


add("root", (0, 0, 0), (0, -0.25, 0), None, align=UP, frame="b")
add("hips", spine_pt(J["hips"]), spine_pt(J["spine"]), "root")
add("spine", spine_pt(J["spine"]), spine_pt(J["chest"]), "hips", True)
add("chest", spine_pt(J["chest"]), spine_pt(J["neck"]), "spine", True)
add("neck", spine_pt(J["neck"]), spine_pt(J["head"]), "chest", True)
hb = spine_pt(J["head"])
add("head", hb, np.array([0.0, hb[1], skull_top]), "neck", True)

# cowlick (a crescent rising from the crown): base = its lowest tenth, tip = the point farthest from the base;
# slice centroids along base -> tip
tuft = g2n(GP["Student_HairTuft"])
base_c = tuft[tuft[:, 2] <= np.percentile(tuft[:, 2], 10)].mean(0)
tip_p = tuft[np.argmax(np.linalg.norm(tuft - base_c, axis=1))]
ax = unit(tip_p - base_c)
u = (tuft - base_c) @ ax
u01 = np.clip((u - u.min()) / (u.max() - u.min()), 0, 1)
sl = [tuft[(u01 >= a) & (u01 <= a + 0.12)].mean(0) for a in (0.0, 0.44, 0.88)]
add("hair_tuft.01", sl[0], sl[1], "head")
add("hair_tuft.02", sl[1], sl[2], "hair_tuft.01", True)

# Shan bag chain (no bag mesh in 6B, risk R2): the production layout on his left hip, rescaled to 6B
ly_n = ly_V
band = ly_n[(ly_n[:, 2] > 0.40) & (ly_n[:, 2] < 0.46)]
xb = float(band[:, 0].max()) / 1.0 + 0.020                            # just outside the waist, his left
k = 1.36 / 1.30
yb = 0.015 / S1
bag_n = lambda x, y, zg: np.array([x, y, zg * k / S1 + chin - c_new])  # noqa: E731  (zg: old game height)
add("bag.01", bag_n(xb, yb, 0.660), bag_n(xb + 0.004, yb, 0.520), "chest")
add("bag.02", bag_n(xb + 0.004, yb, 0.520), bag_n(xb + 0.008, yb, 0.400), "bag.01", True)
for nm, ty in (("tassel.F", -0.082), ("tassel.B", 0.112)):
    add(nm, bag_n(xb + 0.010, ty * k / S1, 0.405), bag_n(xb + 0.010, ty * k / S1, 0.350), "bag.02")

FINGERS = ["thumb", "f_index", "f_middle", "f_ring", "f_pinky"]
F_FRAC = [0.0, *s.FINGER_FRAC, 0.99]                # root ring, 8 stations, tip ring
T_FRAC = [0.0, 0.15, 0.36, 0.52, 0.68, 0.86, 0.94]  # thumb ring on the palm, 5 rings, tip ring
F_JOINT = (0.0, 0.47, 0.71)                         # between the two loops of each designed finger joint
T_JOINT = (0.0, 0.44, 0.77)


def curve_at(C: np.ndarray, fr: list, x: float) -> np.ndarray:
    return np.array([np.interp(x, fr, C[:, i]) for i in range(3)])


finger_info: dict = {}
for side, sk in side_keys.items():
    L = LM[sk]
    n_hand = unit(L["hf"]["n"])
    add(f"shoulder.{sk}", L["C0"], L["S"], "chest")          # clavicle: neck base -> shoulder joint
    add(f"upper_arm.{sk}", L["S"], L["E"], f"shoulder.{sk}", True)
    add(f"forearm.{sk}", L["E"], L["W"], f"upper_arm.{sk}", True)
    add(f"hand.{sk}", L["W"], L["K"], f"forearm.{sk}", True)
    # fingers: ring centroids along each designed finger, joints between the two loops of each bend
    H = L["H"]
    chains = [("thumb", [np.asarray(r, int) for r in H["thumb"]], T_FRAC, T_JOINT)]
    for f, nm in enumerate(FINGERS[1:]):
        chains.append((nm, [np.asarray(r, int) for r in H["fingers"][f]], F_FRAC, F_JOINT))
    for nm, rings_f, fr, jt in chains:
        C = np.array([cen(r) for r in rings_f])      # each hand uses its own fitted rings
        tail = C[-1] + (C[-1] - C[-2]) * 0.6
        heads = [curve_at(C, fr, x) for x in jt]
        if nm == "thumb":                                    # metacarpal head inside the palm, toward the wrist
            axis_p = L["W"] + unit(L["K"] - L["W"]) * ((heads[0] - L["W"]) @ unit(L["K"] - L["W"]))
            heads[0] = 0.6 * heads[0] + 0.4 * axis_p
        pts = heads + [tail]
        # palm side: the designed curl bends the finger toward the palm
        sag = (C[len(C) // 2] - 0.5 * (C[0] + C[-1])) @ n_hand
        finger_info[f"{nm}.{sk}"] = {"palm_is_plus_n": bool(sag > 0), "rings": rings_f, "fr": fr, "jt": jt}
        for q in range(3):
            add(f"{nm}.0{q + 1}.{sk}", pts[q], pts[q + 1], f"hand.{sk}" if q == 0 else f"{nm}.0{q}.{sk}",
                q > 0, align=tuple(n_hand))      # directions: the Blender frame is the normalised frame scaled
for side, sk in side_keys.items():
    L = LM[sk]
    add(f"thigh.{sk}", L["HIP"], L["KNEE"], "hips")
    add(f"shin.{sk}", L["KNEE"], L["ANKLE"], f"thigh.{sk}", True)
    add(f"foot.{sk}", L["ANKLE"], L["BALL"], f"shin.{sk}", True, align=UP)
    add(f"toe.{sk}", L["BALL"], L["TIP"], f"foot.{sk}", True, align=UP)

# longyi hem bones: from the tube at mid-thigh height to the hem, front/back/left/right
LY_AX = np.array([0.0, s.LONGYI_AXIS_Y])
tube = P[ly_used]
HEM_Z, PIV_Z = s.LONGYI_Z[-1], 0.290
HEM_DIRS = {"longyi.F": (0.0, -1.0), "longyi.B": (0.0, 1.0), "longyi.L": (1.0, 0.0), "longyi.R": (-1.0, 0.0)}


def tube_radius(z: float, d) -> float:
    q = tube[np.abs(tube[:, 2] - z) < 0.006]
    v = q[:, :2] - LY_AX
    ang = np.arccos(np.clip(unit(v) @ np.array(d), -1, 1))
    return float(np.linalg.norm(v[ang < math.radians(12)], axis=1).max())


for nm, d in HEM_DIRS.items():
    d = np.array(d)
    h = np.array([*(LY_AX + d * tube_radius(PIV_Z, d) * 0.92), PIV_Z])
    t = np.array([*(LY_AX + d * tube_radius(HEM_Z + 0.004, d) * 0.92), HEM_Z])
    add(nm, h, t, "hips")

NAMES = [b["name"] for b in bones]
IDX = {n: i for i, n in enumerate(NAMES)}
NB = len(NAMES)
assert NB == 62, NB
for keep in ("root", "hips", "spine", "chest", "neck", "head", "hand.R", "bag.01", "bag.02", "tassel.F", "tassel.B",
             "hair_tuft.01", "hair_tuft.02"):
    assert keep in IDX


def bone_matrix(b: dict) -> np.ndarray:
    """Blender's bone matrix_local for head, tail and align_roll(vec): Y along the bone, Z toward vec."""
    y = unit(b["tail"] - b["head"])
    z = b["align"] - (b["align"] @ y) * y
    assert np.linalg.norm(z) > 0.2, (b["name"], "align vector too close to the bone axis")
    z = unit(z)
    x = np.cross(y, z)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2], M[:3, 3] = x, y, z, b["head"]
    return M


C4 = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1]], float)   # Blender -> glTF (Y up)
for b in bones:
    b["M"] = bone_matrix(b)
    b["Wg"] = C4 @ b["M"]                                                         # joint world matrix (glTF)

# ---- weights ------------------------------------------------------------------------------------------
def chain_torso(Q: np.ndarray) -> np.ndarray:
    """hips / spine / chest / neck / head by height (z only): identical on the body neck rows and the head skin."""
    z = Q[:, 2]
    W = np.zeros((len(Q), NB))
    s_ = {k: sstep(J[k] - BAND[k], J[k] + BAND[k], z) for k in BAND}
    W[:, IDX["hips"]] = 1 - s_["spine"]
    W[:, IDX["spine"]] = s_["spine"] - s_["chest"]
    W[:, IDX["chest"]] = s_["chest"] - s_["neck"]
    W[:, IDX["neck"]] = s_["neck"] - s_["head"]
    W[:, IDX["head"]] = s_["head"]
    return W


def arm_chain(Q: np.ndarray, sk: str) -> np.ndarray:
    L = LM[sk]
    W = np.zeros((len(Q), NB))
    a1 = (Q - L["S"]) @ unit(L["E"] - L["S"])
    a2 = (Q - L["E"]) @ unit(L["W"] - L["E"])
    a3 = (Q - L["W"]) @ unit(L["K"] - L["W"])
    ua = sstep(-0.035, 0.020, a1)        # the top of the arm hole keeps about a third on the upper arm
    fa = sstep(-0.011, 0.011, a2)        # spans the three elbow loops
    hd = sstep(-0.009, 0.009, a3)        # spans the three wrist loops
    W[:, IDX[f"shoulder.{sk}"]] = (1 - ua) * (1 - fa) * (1 - hd)
    W[:, IDX[f"upper_arm.{sk}"]] = ua * (1 - fa) * (1 - hd)
    W[:, IDX[f"forearm.{sk}"]] = fa * (1 - hd)
    W[:, IDX[f"hand.{sk}"]] = hd
    return W


def leg_chain(Q: np.ndarray, sk: str) -> np.ndarray:
    L = LM[sk]
    z = Q[:, 2]
    W = np.zeros((len(Q), NB))
    hp = sstep(0.345, 0.400, z)          # hips share (the hidden upper thigh)
    sh = lstep(0.266, 0.238, z)          # the three knee loops (LEG_Z 0.266 / 0.252 / 0.238)
    ft = lstep(0.130, 0.097, z)          # ankle: last leg ring to the first heel ring
    sa = ((Q - L["hc"]) @ L["heading"]) / L["Lf"]
    tw = lstep(0.60, 0.76, sa) * (z < 0.105)
    W[:, IDX["hips"]] = hp
    W[:, IDX[f"thigh.{sk}"]] = (1 - hp) * (1 - sh)
    W[:, IDX[f"shin.{sk}"]] = (1 - hp) * sh * (1 - ft)
    W[:, IDX[f"foot.{sk}"]] = (1 - hp) * sh * ft * (1 - tw)
    W[:, IDX[f"toe.{sk}"]] = (1 - hp) * sh * ft * tw
    return W


def torso_full(Q: np.ndarray) -> np.ndarray:
    """Torso and pelvis: the spine chain, the hip split into the thighs below the pelvis, the shoulders."""
    W = chain_torso(Q)
    z, x = Q[:, 2], Q[:, 0]
    th = (1 - sstep(0.345, 0.400, z)) * W[:, IDX["hips"]]
    sL = sstep(-0.012, 0.012, x)
    W[:, IDX["hips"]] -= th
    W[:, IDX["thigh.L"]] += th * sL
    W[:, IDX["thigh.R"]] += th * (1 - sL)
    neck_fade = 1 - sstep(J["neck"] - 0.040, J["neck"] - 0.020, z)
    for side, sk in side_keys.items():
        L = LM[sk]
        S_, rh = L["S"], L["rh"]
        # clavicle band: the top of the shoulder along the shoulder bone, above the arm hole
        c0 = L["C0"]
        seg = S_ - c0
        tt = np.clip(((Q - c0) @ seg) / (seg @ seg), 0, 1)
        dv = Q - (c0 + tt[:, None] * seg)
        dc = np.linalg.norm(dv * np.array([1.0, 0.6, 1.0]), axis=1)     # front and back of the shoulder top alike
        # the shoulder top around the clavicle, above the arm hole, faded out toward the neck
        m_cl = (1 - sstep(0.025, 0.060, dc)) * sstep(S_[2] - 0.010, S_[2] + 0.020, z) * sstep(0.030, 0.065, side * x)
        oh = np.zeros_like(W)
        oh[:, IDX[f"shoulder.{sk}"]] = 1
        W = W * (1 - m_cl)[:, None] + oh * m_cl[:, None]
        # the arm-hole (sleeve seam) ring itself follows the arm chain; the torso fades back to the spine chain
        # within 0.025 (3.5 cm) of the ring. The 6B hole is large (60 deg of the torso each side), so the
        # distance is to the ring, not to its centre.
        d_ring, _ = L["ring_kd"].query(Q)
        m = (1 - sstep(0.0, 0.025, d_ring)) * neck_fade * (side * x > 0)
        W = W * (1 - m)[:, None] + arm_chain(Q, sk) * m[:, None]
    return W


def longyi_w(Q: np.ndarray, knot: np.ndarray) -> np.ndarray:
    W = np.zeros((len(Q), NB))
    z = Q[:, 2]
    v = Q[:, :2] - LY_AX
    r = np.linalg.norm(v, axis=1)
    g = 0.8 * lstep(0.372, 0.222, z)                     # below the crotch: toward the same-side thigh
    sL = sstep(-0.35, 0.35, v[:, 0] / np.maximum(r, 1e-6))
    hm = 0.3 * lstep(PIV_Z, HEM_Z, z)                      # hem bones: partial, growing to the hem
    W[:, IDX["hips"]] = (1 - g) * (1 - hm)
    W[:, IDX["thigh.L"]] = g * sL * (1 - hm)
    W[:, IDX["thigh.R"]] = g * (1 - sL) * (1 - hm)
    un = v / np.maximum(r, 1e-9)[:, None]
    for nm, d in HEM_DIRS.items():
        W[:, IDX[nm]] = hm * np.clip(un @ np.array(d), 0, None) ** 2
    W[knot] = 0
    W[knot, IDX["hips"]] = 1
    return W


def prune(W: np.ndarray, k: int = 4, floor: float = 0.01) -> np.ndarray:
    W = np.where(W < floor, 0.0, W)
    if k < W.shape[1]:
        cut = np.argsort(-W, axis=1)[:, k:]
        np.put_along_axis(W, cut, 0.0, axis=1)
    return W / W.sum(1, keepdims=True)


# body template vertices
Wt = np.zeros((len(P), NB))
done = np.zeros(len(P), bool)
bt = body_used
Q = P[bt]
pt = part[bt]
Wt[bt] = torso_full(Q)
for side, sk in side_keys.items():
    m = (pt == f"arm_{sk}") | (pt == f"hand_{sk}")
    Wt[bt[m]] = arm_chain(Q[m], sk)
    m = pt == f"leg_{sk}"
    Wt[bt[m]] = leg_chain(Q[m], sk)

# fingers: weights by ring fraction (two loops per joint: linear blend between them)
ring_member = np.zeros(len(P), bool)
bt_set = set(bt.tolist())
for side, sk in side_keys.items():
    acc: dict[int, list] = {}
    for nm in FINGERS:
        fi = finger_info[f"{nm}.{sk}"]
        b1, b2, b3 = (IDX[f"{nm}.0{q}.{sk}"] for q in (1, 2, 3))
        for r, frv in zip(fi["rings"], fi["fr"]):
            # the two loops of each joint carry about 25/75 and 75/25 (the ring before and after: 0/100)
            if nm == "thumb":
                c1 = 0.5 + 0.5 * lstep(0.0, 0.15, frv)
                w2, w3 = lstep(0.30, 0.58, frv), lstep(0.62, 0.92, frv)
            else:
                c1 = float(np.clip(0.35 + 0.65 * frv / 0.30, 0, 1))    # knuckle bend over the first two rings
                w2, w3 = lstep(0.36, 0.58, frv), lstep(0.60, 0.82, frv)
            row = np.zeros(NB)
            row[IDX[f"hand.{sk}"]] = 1 - c1
            row[b1] = c1 * (1 - w2)
            row[b2] = c1 * w2 * (1 - w3)
            row[b3] = c1 * w3
            for vi in np.asarray(r, int):
                acc.setdefault(int(vi), []).append(row)
    for vi, rows in acc.items():
        if vi in bt_set:
            Wt[vi] = np.mean(rows, 0)
            ring_member[vi] = True
    # fingertip / thumb-tip cap centres: every neighbour is a ring vertex -> their mean
    hand_vs = bt[pt == f"hand_{sk}"]
    for vi in hand_vs:
        if not ring_member[vi] and adj.get(int(vi)) and all(ring_member[n] for n in adj[int(vi)]):
            Wt[vi] = np.mean([Wt[n] for n in adj[int(vi)]], 0)
            ring_member[vi] = True

# one Laplacian pass on the torso / arm / leg junctions (not the neck rows: they must equal the head skin,
# not the hands: their joint loops are exact)
smooth_ok = np.zeros(len(P), bool)
near_head, _ = cKDTree(HS_n).query(Q)
smooth_ok[bt] = (near_head > 6 * MM) & ~np.char.startswith(pt, "hand")
for _ in range(2):
    Wn = Wt.copy()
    for vi in np.where(smooth_ok)[0]:
        nb = [n for n in adj.get(int(vi), ()) if not np.isnan(P[n, 0])]
        if nb:
            Wn[vi] = 0.5 * Wt[vi] + 0.5 * np.mean(Wt[nb], 0)
    Wt = Wn

W_body_lp = np.zeros((len(body_V), NB))
W_body_lp[:nb_t] = Wt[bt]
# collar: the torso function at the collar's own position (the shirt under it uses the same function), so
# the points lying on the chest follow the chest and the stand around the neck follows the neck
W_body_lp[nb_t:] = torso_full(rg["collar_V"])
W_body_lp = prune(W_body_lp)

knot_mask = np.r_[np.zeros(nl_t, bool), np.ones(len(rg["knot_V"]), bool)]
W_ly_lp = prune(longyi_w(ly_V, knot_mask))


def to_glb(name: str, V_lp_n: np.ndarray, W_lp: np.ndarray) -> tuple[np.ndarray, float]:
    kd = cKDTree(n2g(V_lp_n))
    d, i = kd.query(GP[name])
    return W_lp[i], float(d.max())


WG: dict[str, np.ndarray] = {}
match: dict = {}
WG["Student_Body"], match["Student_Body"] = to_glb("Student_Body", body_V, W_body_lp)
WG["Student_Longyi"], match["Student_Longyi"] = to_glb("Student_Longyi", ly_V, W_ly_lp)
# flip-flops: the same foot / toe function as the foot skin (sole, straps), by side
FFn = g2n(GP["Student_FlipFlops"])
Wff = np.zeros((len(FFn), NB))
for side, sk in side_keys.items():
    m = np.sign(FFn[:, 0]) == side
    Wff[m] = leg_chain(FFn[m], sk)
WG["Student_FlipFlops"] = prune(Wff)
# everything on the head (skin, ears, face overlay, hair) uses one height-only chain, so each layer moves
# with the skin under it (the overlay reaches the jaw at 0.674, the nape hair 0.644; the head skin 0.620)
for n in HEAD_NODES:
    WG[n] = prune(chain_torso(g2n(GP[n])))
stats["head_layers_min_z"] = {n: round(float(g2n(GP[n])[:, 2].min()), 4) for n in HEAD_NODES}
# cowlick: head at the root, then the two tuft bones, blended at the middle
W = np.zeros((len(tuft), NB))
zt = tuft[:, 2]
hd_ = np.maximum(1 - lstep(0.0, 0.22, u01), 1 - lstep(zt.min(), zt.min() + 10 * MM, zt))   # root in the hair
w2_ = lstep(0.38, 0.58, u01)
W[:, IDX["head"]] = hd_
W[:, IDX["hair_tuft.01"]] = (1 - hd_) * (1 - w2_)
W[:, IDX["hair_tuft.02"]] = (1 - hd_) * w2_
WG["Student_HairTuft"] = prune(W)
stats["glb_match_max_distance_m"] = {k: round(v, 9) for k, v in match.items()}

# ---- Hitched ------------------------------------------------------------------------------------------
ZK = [HEM_Z, 0.222, 0.238, 0.252, 0.268, 0.290, 0.312]
ZT = [0.262, 0.280, 0.285, 0.290, 0.296, 0.304, 0.312]
CLEAR = 3.0 * MM
legs_f = [[int(v) for v in f if v >= 0] for f, fp in zip(faces, fpart) if fp in ("leg_L", "leg_R", "pelvis")]
tris = [(f[0], f[i], f[i + 1]) for f in legs_f for i in range(1, len(f) - 1)]
legs_mesh = trimesh.Trimesh(np.nan_to_num(P), np.array(tris), process=False)
NSIGN = 1.0


def clearance(X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """signed distance to the hidden legs and pelvis (positive outside) and the outward normal there."""
    c, _, ti = trimesh.proximity.closest_point(legs_mesh, X)
    nrm = legs_mesh.face_normals[ti] * NSIGN
    return ((X - c) * nrm).sum(1), nrm


_c, _ = clearance(ly_V[:nl_t])
if np.median(_c) < 0:                    # template winding inward here: flip so outside is positive
    NSIGN = -1.0


X0 = ly_V.copy()
Xh = ly_V.copy()
tube_i = np.arange(nl_t)
z = X0[tube_i, 2]
zn = np.where(z >= HEM_Z, np.interp(z, ZK, ZT), ZT[0] + (z - HEM_Z))
zn = np.where(z >= ZK[-1], z, zn)
v = X0[tube_i, :2] - LY_AX
kfac = 1 - 0.10 * lstep(ZK[-1], 0.222, z)
Xh[tube_i, :2] = LY_AX + v * kfac[:, None]
Xh[tube_i, 2] = zn
moved = np.abs(Xh - X0).max(1) > 1e-9
cl0, _ = clearance(X0[moved])
pushes = 0
for _ in range(6):
    cl, nrm = clearance(Xh[moved])
    bad = cl < CLEAR
    if not bad.any():
        break
    idx = np.where(moved)[0][bad]
    Xh[idx] += nrm[bad] * (CLEAR - cl[bad] + 0.2 * MM)[:, None]
    pushes += int(bad.sum())
cl1, _ = clearance(Xh[moved])
stats["hitched"] = {"vertices_moved": int(moved.sum()), "hem_lift_mm": round((ZT[0] - HEM_Z) / MM, 1),
                    "hem_height_game_m": round(float(n2g(np.array([[0, 0, ZT[0]]]))[0, 1]), 3),
                    "rest_min_leg_clearance_mm": round(float(cl0.min()) / MM, 2),
                    "hitched_min_leg_clearance_mm": round(float(cl1.min()) / MM, 2),
                    "vertices_pushed_out (sum over passes)": pushes,
                    "row_order_monotone": bool(np.all(np.diff(ZT) > 0))}
dG = n2g(Xh) - n2g(X0)
kd = cKDTree(n2g(ly_V))
_, i_ly = kd.query(GP["Student_Longyi"])
HITCH_D = dG[i_ly].astype(np.float32)

# ---- validation ---------------------------------------------------------------------------------------
def to_sparse(W: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    j = np.argsort(-W, axis=1)[:, :4]
    w = np.take_along_axis(W, j, 1)
    j = np.where(w > 0, j, 0)
    return j.astype(np.uint8), w.astype(np.float32)


SP = {n: to_sparse(WG[n]) for n in NODES}
val = {}
for n in NODES:
    j, w = SP[n]
    val[n] = {"vertices": int(len(w)), "max_influences": int((w > 0).sum(1).max()),
              "mean_influences": round(float((w > 0).sum(1).mean()), 2),
              "max_sum_error": float(np.abs(w.sum(1) - 1).max()),
              "zero_weight_vertices": int((w.sum(1) <= 0).sum())}
stats["weights_per_node"] = val
per_bone = {nm: int(sum(int((WG[n][:, IDX[nm]] > 0).sum()) for n in NODES)) for nm in NAMES}
stats["vertices_per_bone"] = per_bone
stats["bones_without_vertices"] = [nm for nm, c in per_bone.items() if c == 0]

# symmetry on the body template: mirror vertex with L/R bone names swapped
swap = np.array([IDX[n.replace(".L", ".#").replace(".R", ".L").replace(".#", ".R")] for n in NAMES])
swap_ly = swap.copy()
kd = cKDTree(body_V * MIR)
dm, im = kd.query(body_V)
ok = dm < 1.5 * MM
sym = np.abs(W_body_lp[ok] - W_body_lp[im[ok]][:, swap]).max(1)
stats["symmetry_body"] = {"vertices_with_mirror_within_1.5mm": int(ok.sum()), "of": len(body_V),
                          "max_weight_difference": round(float(sym.max()), 4),
                          "p99_weight_difference": round(float(np.percentile(sym, 99)), 4)}
# smoothness: the largest weight jump across one template edge, per bone (body)
lpi = {int(v): k for k, v in enumerate(bt)}
ring_member_ids = set(np.where(ring_member)[0].tolist())
jump = np.zeros(NB)
where = [""] * NB
for a, nbs in adj.items():
    if a not in lpi:
        continue
    for b_ in nbs:
        if b_ in lpi and b_ > a:
            dd = np.abs(W_body_lp[lpi[a]] - W_body_lp[lpi[b_]])
            for q in np.where(dd > jump)[0]:
                jump[q] = dd[q]
                where[q] = f"{part[a]}/{part[b_]} z={P[a, 2]:.3f} v{a}-v{b_} ring{a in ring_member_ids}/{b_ in ring_member_ids}"
stats["max_edge_weight_jump_body"] = {NAMES[q]: [round(float(jump[q]), 3), where[q]] for q in np.argsort(-jump)[:15]}
# neck overlap: the head skin runs down inside the shirt neck (to z 0.620), so it is not a vertex seam;
# every head-skin vertex near a body vertex (4 mm) must carry the same weights as that body vertex
kd = cKDTree(n2g(body_V[:nb_t]))
dd, ii = kd.query(GP["Student_HeadSkin"])
close = dd < 0.004
seam = np.abs(WG["Student_HeadSkin"][close] - W_body_lp[ii[close]]).max(1)
stats["neck_overlap"] = {"head_skin_vertices_within_4mm_of_body": int(close.sum()),
                         "max_weight_difference": round(float(seam.max()), 4) if close.any() else None,
                         "p95_weight_difference": round(float(np.percentile(seam, 95)), 4) if close.any() else None}

# production conventions: the same bone axes (angle between local Z axes and between local Y axes)
pj, pb = _split(PROD)


def trs(n: dict) -> np.ndarray:
    if "matrix" in n:
        return np.array(n["matrix"], float).reshape(4, 4).T
    M = np.eye(4)
    x, y, z_, w = n.get("rotation", [0, 0, 0, 1])
    R = np.array([[1 - 2 * (y * y + z_ * z_), 2 * (x * y - z_ * w), 2 * (x * z_ + y * w)],
                  [2 * (x * y + z_ * w), 1 - 2 * (x * x + z_ * z_), 2 * (y * z_ - x * w)],
                  [2 * (x * z_ - y * w), 2 * (y * z_ + x * w), 1 - 2 * (x * x + y * y)]])
    M[:3, :3] = R * np.array(n.get("scale", [1, 1, 1]))
    M[:3, 3] = n.get("translation", [0, 0, 0])
    return M


par = {c: i for i, n in enumerate(pj["nodes"]) for c in n.get("children", [])}


def world(i: int) -> np.ndarray:
    M = trs(pj["nodes"][i])
    while i in par:
        i = par[i]
        M = trs(pj["nodes"][i]) @ M
    return M


prod_j = {pj["nodes"][i]["name"]: world(i) for i in pj["skins"][0]["joints"]}
roll = {}
for nm, Mp in prod_j.items():
    if nm not in IDX:
        roll[nm] = "MISSING"
        continue
    Mn = bones[IDX[nm]]["Wg"]
    ang = lambda a, b: round(math.degrees(math.acos(np.clip(unit(a) @ unit(b), -1, 1))), 1)  # noqa: E731
    roll[nm] = {"Y_axis_deg": ang(Mp[:3, 1], Mn[:3, 1]), "Z_axis_deg": ang(Mp[:3, 2], Mn[:3, 2]),
                "Z_new": np.round(Mn[:3, 2], 3).tolist(), "Z_prod": np.round(unit(Mp[:3, 2]), 3).tolist()}
stats["roll_convention_vs_production"] = roll
stats["production_structure"] = {
    "scene_roots": [pj["nodes"][i].get("name") for i in pj["scenes"][0]["nodes"]],
    "skin_keys": sorted(pj["skins"][0].keys()),
    "skeleton": pj["nodes"][pj["skins"][0]["skeleton"]]["name"] if "skeleton" in pj["skins"][0] else None,
    "mesh_node_parents": {n.get("name"): pj["nodes"][par[i]].get("name") if i in par else None
                          for i, n in enumerate(pj["nodes"]) if "mesh" in n}}

# ---- write the rigged GLB (6B bytes kept; joints, skin, JOINTS_0/WEIGHTS_0 and the morph target added) ------
js, bin_ = _split(SRC)
buf = bytearray(bin_)


def add_view(data: bytes, target: int | None = None) -> int:
    buf.extend(b"\0" * ((-len(buf)) % 4))
    bv = {"buffer": 0, "byteOffset": len(buf), "byteLength": len(data)}
    if target is not None:
        bv["target"] = target
    buf.extend(data)
    js["bufferViews"].append(bv)
    return len(js["bufferViews"]) - 1


def add_acc(arr: np.ndarray, ctype: int, typ: str, minmax: bool = False, target: int | None = None) -> int:
    arr = np.ascontiguousarray(arr.astype(CT[ctype]))
    a = {"bufferView": add_view(arr.tobytes(), target), "componentType": ctype, "count": int(len(arr)), "type": typ}
    if minmax:
        a["min"] = arr.reshape(len(arr), -1).min(0).tolist()
        a["max"] = arr.reshape(len(arr), -1).max(0).tolist()
    js["accessors"].append(a)
    return len(js["accessors"]) - 1


node_of = {n.get("name"): i for i, n in enumerate(js["nodes"])}
for nm in NODES:
    nd = js["nodes"][node_of[nm]]
    assert not any(k in nd for k in ("translation", "rotation", "scale", "matrix", "children")), nm
# joints
base = len(js["nodes"])
arm_i = base
js["nodes"].append({"name": "MyanmarStudent_Armature", "children": []})
for k, b in enumerate(bones):
    Wl = b["Wg"] if b["parent"] is None else np.linalg.inv(bones[IDX[b["parent"]]]["Wg"]) @ b["Wg"]
    R = Wl[:3, :3]
    tr = 1 + R[0, 0] + R[1, 1] + R[2, 2]
    # quaternion (x, y, z, w) from an orthonormal matrix
    if tr > 1e-6:
        w = math.sqrt(tr) / 2
        q = [(R[2, 1] - R[1, 2]) / (4 * w), (R[0, 2] - R[2, 0]) / (4 * w), (R[1, 0] - R[0, 1]) / (4 * w), w]
    else:
        i = int(np.argmax(np.diag(R)))
        j_, k_ = (i + 1) % 3, (i + 2) % 3
        r = math.sqrt(1 + R[i, i] - R[j_, j_] - R[k_, k_])
        q = [0.0, 0.0, 0.0, 0.0]
        q[i] = r / 2
        q[j_] = (R[j_, i] + R[i, j_]) / (2 * r)
        q[k_] = (R[k_, i] + R[i, k_]) / (2 * r)
        q[3] = (R[k_, j_] - R[j_, k_]) / (2 * r)
    q = list(np.array(q) / np.linalg.norm(q))
    js["nodes"].append({"name": b["name"], "translation": Wl[:3, 3].tolist(), "rotation": q})
for k, b in enumerate(bones):
    if b["parent"] is None:
        js["nodes"][arm_i]["children"].append(base + 1 + k)
    else:
        js["nodes"][base + 1 + IDX[b["parent"]]].setdefault("children", []).append(base + 1 + k)
ibm = np.array([np.linalg.inv(b["Wg"]).T.ravel() for b in bones], np.float32)   # column-major
skin = {"inverseBindMatrices": add_acc(ibm, 5126, "MAT4"), "joints": [base + 1 + k for k in range(NB)],
        "name": "MyanmarStudent_Armature"}
js.setdefault("skins", []).append(skin)
for nm in NODES:
    ni = node_of[nm]
    j, w = SP[nm]
    pr = js["meshes"][js["nodes"][ni]["mesh"]]["primitives"][0]
    pr["attributes"]["JOINTS_0"] = add_acc(j, 5121, "VEC4", target=34962)
    pr["attributes"]["WEIGHTS_0"] = add_acc(w, 5126, "VEC4", target=34962)
    js["nodes"][ni]["skin"] = 0
    js["nodes"][arm_i]["children"].append(ni)
me = js["meshes"][js["nodes"][node_of["Student_Longyi"]]["mesh"]]
me["primitives"][0]["targets"] = [{"POSITION": add_acc(HITCH_D, 5126, "VEC3", minmax=True, target=34962)}]
me["weights"] = [0.0]
me.setdefault("extras", {})["targetNames"] = ["Hitched"]
js["scenes"][0]["nodes"] = [arm_i]
js["asset"]["generator"] = "stage7a_rig.py (Stage 6B meshes byte for byte + designed skeleton and weights)"
js["buffers"] = [{"byteLength": len(buf)}]
jb = json.dumps(js, separators=(",", ":")).encode()
jb += b" " * ((-len(jb)) % 4)
buf.extend(b"\0" * ((-len(buf)) % 4))
js["buffers"][0]["byteLength"] = len(buf)
jb = json.dumps(js, separators=(",", ":")).encode()
jb += b" " * ((-len(jb)) % 4)
with open(OUT_GLB, "wb") as fh:
    fh.write(struct.pack("<4sII", b"glTF", 2, 12 + 8 + len(jb) + 8 + len(buf)))
    fh.write(struct.pack("<I4s", len(jb), b"JSON"))
    fh.write(jb)
    fh.write(struct.pack("<I4s", len(buf), b"BIN\x00"))
    fh.write(bytes(buf))

# re-read and compare with 6B: every original attribute, index buffer, material and image unchanged
R7, R6 = read(OUT_GLB), read(SRC)
same = {}
for nm in NODES:
    a, b = R7[nm][0], R6[nm][0]
    same[nm] = all(np.array_equal(a[k], b[k]) for k in b if k != "material") and a["material"] == b["material"]
j7, _ = _split(OUT_GLB)
same["materials_json"] = j7["materials"] == _split(SRC)[0]["materials"]
same["images_textures_samplers_json"] = all(j7[k] == _split(SRC)[0].get(k) for k in ("images", "textures", "samplers"))
src_bin = _split(SRC)[1]
same["original_binary_prefix"] = bytes(_split(OUT_GLB)[1][:len(src_bin)]) == src_bin
stats["rest_identity_vs_6b"] = same
# skinning at the bind pose reproduces the rest positions exactly (world @ inverse bind = identity)
err = 0.0
for nm in NODES:
    j, w = SP[nm]
    Vt = np.c_[GP[nm], np.ones(len(GP[nm]))]
    acc_ = np.zeros_like(Vt)
    for q in range(4):
        Mj = np.array([bones[x]["Wg"] for x in j[:, q]]) @ np.array([np.linalg.inv(bones[x]["Wg"]) for x in j[:, q]])
        acc_ += w[:, q, None] * np.einsum("nij,nj->ni", Mj, Vt)
    err = max(err, float(np.abs(acc_[:, :3] - GP[nm]).max()))
stats["bind_pose_skinning_max_error_m"] = err
stats["bones"] = {b["name"]: {"parent": b["parent"], "connected": b["connected"],
                              "head_game": np.round(b2g(b["head"][None])[0], 4).tolist(),
                              "tail_game": np.round(b2g(b["tail"][None])[0], 4).tolist(),
                              "length_m": round(float(np.linalg.norm(b["tail"] - b["head"])), 4),
                              "align": b["align"].round(3).tolist()} for b in bones}
stats["finger_curl"] = {k: ("palm toward +n: curl = +X rotation" if v["palm_is_plus_n"] else
                            "palm toward -n: curl = -X rotation") for k, v in finger_info.items()}

np.savez(OUT / "rig_data.npz", names=np.array(NAMES),
         heads=np.array([b["head"] for b in bones]), tails=np.array([b["tail"] for b in bones]),
         aligns=np.array([b["align"] for b in bones]),
         parents=np.array([b["parent"] or "" for b in bones]), connected=np.array([b["connected"] for b in bones]),
         node_names=np.array(NODES), hitch_game=HITCH_D,
         **{f"{n}_pos": GP[n] for n in NODES}, **{f"{n}_W": WG[n].astype(np.float32) for n in NODES})
(OUT / "stats_rig.json").write_text(json.dumps(stats, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))
print("STAGE7A_RIG bones", NB, "same", same, "bind err", err)
print(json.dumps({k: stats[k] for k in ("glb_match_max_distance_m", "hitched", "symmetry_body", "neck_overlap",
                                         "head_layers_min_z", "bones_without_vertices", "weights_per_node",
                                         "landmark_asymmetry_mm_before_symmetrising", "head_measure")}, indent=1))
