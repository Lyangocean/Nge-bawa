"""Phase 1 character blockout: three chibi proportion variants of the Myanmar schoolboy.

Isolated: builds a brand-new scene (factory startup), saves Art/Blockout/phase1/
character_blockout_phase1.blend and renders front / side / back / three-quarter views of each
variant. It never opens or touches the world .blend, the production character, or Game/.

Run (headless):
  blender --background --factory-startup --python Art/Scripts/character_blockout_phase1.py

Modelling method: signed-distance "clay" sculpting. Each part (head, arms, legs, shirt,
longyi, hair, Shan bag, flip-flops, thanaka) is a signed-distance function built from
soft volumes joined with smooth unions (the blend radius is chosen per joint, like
sculpting a fillet), then meshed once with surface nets and every vertex projected back
onto the exact surface. There is no Subdivision Surface modifier and no smoothing pass:
what renders is the shape itself. The meshes are dense blockout clay, not game topology;
retopology for the final character is a later, separate phase.

Neutral greyscale materials only. No textures, rig, animation or facial expressions; the
dark eye ovals are placement guides for judging proportions, not a face.
"""
from __future__ import annotations

import json
import math
import os
import time

import bpy
import numpy as np
from mathutils import Vector

F32 = np.float32
H = 1.20  # total height (soles to top of hair), the same for every variant
HAIR_TOP = 1.03  # top of the hair mass above the chin, in internal head units

VARIANTS = (  # (label, heads tall, torso share of the body below the chin)
    ("A", 3.0, 0.50),
    ("B", 2.7, 0.52),
    ("C", 2.4, 0.54),
)


def project_root() -> str:
    here = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
    for c in (os.environ.get("NGE_BAWA_ROOT", ""), os.path.join(here, "..", "..")):
        if c and os.path.isdir(os.path.join(c, "Art")):
            return os.path.abspath(c)
    raise RuntimeError("Run from the repo (Art/Scripts) or set NGE_BAWA_ROOT")


OUT = os.path.join(project_root(), "Art", "Blockout", "phase1")


# --- signed distance primitives (P is an (N, 3) float32 array) -------------------------

def vec(*a) -> np.ndarray:
    return np.asarray(a, F32)


def norm(v: np.ndarray) -> np.ndarray:
    return v / np.linalg.norm(v)


def length(v: np.ndarray) -> np.ndarray:
    return np.sqrt(np.einsum("ij,ij->i", v, v))


def sd_sphere(P, c, r):
    return length(P - c) - r


def sd_ellipsoid(P, c, radii, R=None):
    q = P - c
    if R is not None:
        q = q @ R  # R's columns are the local axes in world space
    r = np.asarray(radii, F32)
    k0 = length(q / r)
    k1 = length(q / (r * r))
    return k0 * (k0 - 1.0) / np.maximum(k1, 1e-9)


def sd_round_cone(P, a, b, r1, r2):
    """Capsule whose radius goes from r1 at a to r2 at b (exact; after Inigo Quilez)."""
    a = np.asarray(a, F32)
    b = np.asarray(b, F32)
    ba = b - a
    l2 = float(ba @ ba)
    rr = r1 - r2
    a2 = l2 - rr * rr
    il2 = 1.0 / l2
    pa = P - a
    y = pa @ ba
    z = y - l2
    xv = pa * l2 - np.outer(y, ba)
    x2 = np.einsum("ij,ij->i", xv, xv)
    y2 = y * y * l2
    z2 = z * z * l2
    k = math.copysign(1.0, rr) * rr * rr * x2
    d_mid = (np.sqrt(np.maximum(x2 * a2 * il2, 0.0)) + y * rr) * il2 - r1
    d_b = np.sqrt(x2 + z2) * il2 - r2
    d_a = np.sqrt(x2 + y2) * il2 - r1
    return np.where(np.sign(z) * a2 * z2 > k, d_b, np.where(np.sign(y) * a2 * y2 < k, d_a, d_mid))


def sd_round_box(P, c, half, rad, R=None):
    q = P - c
    if R is not None:
        q = q @ R
    q = np.abs(q) - (np.asarray(half, F32) - rad)
    outside = length(np.maximum(q, 0.0))
    inside = np.minimum(np.max(q, axis=1), 0.0)
    return outside + inside - rad


def sd_torus(P, c, major, minor, R=None, squash_y=1.0):
    """Ring around the local Z axis; squash_y > 1 makes it elliptical (wider in X)."""
    q = P - c
    if R is not None:
        q = q @ R
    q = q * vec(1.0, squash_y, 1.0)
    ring = np.sqrt(q[:, 0] ** 2 + q[:, 1] ** 2) - major
    return np.sqrt(ring ** 2 + q[:, 2] ** 2) - minor


def smin(a, b, k):
    """Smooth union: k is the fillet radius in metres."""
    h = np.clip(0.5 + 0.5 * (b - a) / k, 0.0, 1.0)
    return b * (1.0 - h) + a * h - k * h * (1.0 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def chain(P, pts, radii, k):
    """Round-cone chain through points (a lock of hair, a strap)."""
    d = None
    for i in range(len(pts) - 1):
        seg = sd_round_cone(P, pts[i], pts[i + 1], radii[i], radii[i + 1])
        d = seg if d is None else (np.minimum(d, seg) if k <= 0 else smin(d, seg, k))
    return d


def bezier(p0, p1, p2, n):
    p0, p1, p2 = (np.asarray(p, F32) for p in (p0, p1, p2))
    return [(1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t * t * p2 for t in np.linspace(0.0, 1.0, n)]


def frame(z_axis, hint) -> np.ndarray:
    """Rotation whose columns are (x, y, z) local axes, z along z_axis, x near hint."""
    z = norm(np.asarray(z_axis, F32))
    x = np.asarray(hint, F32)
    x = norm(x - z * float(x @ z))
    y = np.cross(z, x)
    return np.stack([x, y, z], axis=1).astype(F32)


def rot_z(deg) -> np.ndarray:
    a = math.radians(deg)
    return np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]], F32)


def push_out(fn, pts, clearance, iters=12):
    """Moves points that sit inside (or too close to) a surface out to `clearance`."""
    P = np.asarray(pts, F32).reshape(-1, 3).copy()
    e = 1e-3
    for _ in range(iters):
        f = fn(P)
        need = f < clearance
        if not need.any():
            break
        g = np.stack([(fn(P + vec(*d)) - fn(P - vec(*d))) / (2 * e)
                      for d in ((e, 0, 0), (0, e, 0), (0, 0, e))], axis=1)
        g /= np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
        P[need] += g[need] * (clearance - f[need])[:, None]
    return [p for p in P]


def surface_y(fn, x, z, y0=-0.8, y1=0.0, steps=400):
    """Front-most surface point (smallest y) of fn along a ray at (x, z) travelling +Y."""
    ys = np.linspace(y0, y1, steps, dtype=F32)
    P = np.stack([np.full_like(ys, x), ys, np.full_like(ys, z)], axis=1)
    f = fn(P)
    i = int(np.argmax(f < 0.0))
    return float(ys[i])


# --- meshing ---------------------------------------------------------------------------

def eval_grid(fn, lo, n, h):
    xs = lo[0] + np.arange(n[0], dtype=F32) * h
    ys = lo[1] + np.arange(n[1], dtype=F32) * h
    zs = lo[2] + np.arange(n[2], dtype=F32) * h
    out = np.empty(n, F32)
    for i in range(0, n[0], 16):  # slabs keep memory bounded
        X, Y, Z = np.meshgrid(xs[i:i + 16], ys, zs, indexing="ij")
        P = np.stack([X.ravel(), Y.ravel(), Z.ravel()], axis=1)
        out[i:i + 16] = fn(P).reshape(X.shape)
    return out


def find_bounds(fn, lo, hi, h=0.012):
    n = np.ceil((hi - lo) / h).astype(int) + 1
    F = eval_grid(fn, lo, n, h)
    near = np.argwhere(F < 2.5 * h)
    if len(near) == 0:
        raise RuntimeError("part is empty")
    a = lo + near.min(0) * h - 2 * h
    b = lo + near.max(0) * h + 2 * h
    return a.astype(F32), b.astype(F32)


def surface_nets(fn, lo, hi, h):
    """Quad mesh of fn's zero set: one vertex per sign-changing cell, one quad per crossing edge."""
    n = np.ceil((hi - lo) / h).astype(int) + 1
    F = eval_grid(fn, lo, n, h)
    nx, ny, nz = n
    offs = [(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0), (0, 0, 1), (1, 0, 1), (0, 1, 1), (1, 1, 1)]
    cf = [F[dx:nx - 1 + dx, dy:ny - 1 + dy, dz:nz - 1 + dz] for dx, dy, dz in offs]
    ins = [c < 0 for c in cf]
    active = np.logical_or.reduce(ins) & ~np.logical_and.reduce(ins)
    cells = np.argwhere(active)
    m = len(cells)
    acc = np.zeros((m, 3), F32)
    cnt = np.zeros(m, F32)
    edges = [(0, 1), (2, 3), (4, 5), (6, 7), (0, 2), (1, 3), (4, 6), (5, 7), (0, 4), (1, 5), (2, 6), (3, 7)]
    for a, b in edges:
        fa = cf[a][active]
        fb = cf[b][active]
        cross = (fa < 0) != (fb < 0)
        t = np.where(cross, fa / np.where(cross, fa - fb, 1.0), 0.0)
        pa = np.asarray(offs[a], F32)
        pb = np.asarray(offs[b], F32)
        acc[cross] += pa + t[cross, None] * (pb - pa)
        cnt[cross] += 1
    V = lo + (cells + acc / cnt[:, None]) * h
    vid = np.full(active.shape, -1, np.int64)
    vid[active] = np.arange(m)

    quads = []
    # Edge along `axis` between grid points p and p + e_axis; the four cells around it span
    # the other two axes (b, c) chosen so that b x c = axis (CCW seen from +axis).
    for axis, (b, c) in ((0, (1, 2)), (1, (2, 0)), (2, (0, 1))):
        sl0 = [slice(None)] * 3
        sl1 = [slice(None)] * 3
        sl0[axis] = slice(0, -1)
        sl1[axis] = slice(1, None)
        s0 = F[tuple(sl0)] < 0
        s1 = F[tuple(sl1)] < 0
        change = s0 != s1
        # interior edges only (cells on both sides of b and c must exist)
        keep = np.zeros_like(change)
        ks = [slice(None)] * 3
        ks[b] = slice(1, n[b] - 1)
        ks[c] = slice(1, n[c] - 1)
        keep[tuple(ks)] = True
        idx = np.argwhere(change & keep)
        if len(idx) == 0:
            continue
        inside_low = s0[tuple(idx.T)]
        corners = []
        for db, dc in ((-1, -1), (0, -1), (0, 0), (-1, 0)):
            q = idx.copy()
            q[:, b] += db
            q[:, c] += dc
            corners.append(vid[tuple(q.T)])
        Q = np.stack(corners, axis=1)
        Q[~inside_low] = Q[~inside_low][:, ::-1]
        quads.append(Q)
    Q = np.concatenate(quads)
    Q = Q[(Q >= 0).all(1)]

    # Project every vertex onto the exact surface (two Newton steps on the true SDF).
    e = h * 0.25
    for _ in range(2):
        f = fn(V)
        g = np.stack([(fn(V + vec(*d)) - fn(V - vec(*d))) / (2 * e)
                      for d in ((e, 0, 0), (0, e, 0), (0, 0, e))], axis=1)
        g2 = np.maximum(np.einsum("ij,ij->i", g, g), 1e-12)
        step = (f / g2)[:, None] * g
        sl = np.linalg.norm(step, axis=1, keepdims=True)
        V = V - step * np.minimum(1.0, h / np.maximum(sl, 1e-12))
    return V, Q


def make_mesh_object(name, V, Q, mat, coll):
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], Q.tolist())
    me.validate()
    me.shade_smooth()
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    return ob


# --- the character ---------------------------------------------------------------------

def build_parts(heads: float, torso_share: float):
    """Signed-distance functions for one proportion variant. Returns {part: (fn, cell size)}."""
    U = H / (heads * HAIR_TOP)  # internal unit; chin -> top of hair mass = HAIR_TOP * U
    zc = H - HAIR_TOP * U       # chin height
    T = zc * torso_share    # chin -> crotch
    L = zc - T              # crotch -> soles
    z_sh = zc - 0.10 * T    # shoulder joints
    hl = 0.46 * (0.5 * U + 0.5 * T)   # hand length: big mitten hands
    FL = 0.52 * (0.5 * U + 0.5 * T)   # foot length: big chunky feet
    ts = 0.06 * FL          # flip-flop sole thickness
    fh = 0.27 * FL          # foot height
    z_hem = ts + fh + 0.045  # longyi hem: ankles and feet show below
    z_top = L + 0.40 * T     # longyi waist

    def u(x, y, z):  # head-local units -> world
        return vec(x * U, y * U, zc + z * U)

    # Head: big round cranium, wide soft cheeks, a small soft chin, button nose, ears.
    def head(P):
        d = sd_ellipsoid(P, u(0, 0.02, 0.52), (0.47 * U, 0.45 * U, 0.43 * U))
        d = smin(d, sd_ellipsoid(P, u(0, -0.05, 0.30), (0.42 * U, 0.36 * U, 0.30 * U)), 0.10 * U)
        for s in (-1, 1):
            d = smin(d, sd_sphere(P, u(s * 0.21, -0.20, 0.27), 0.16 * U), 0.08 * U)
        d = smin(d, sd_sphere(P, u(0, -0.12, 0.10), 0.10 * U), 0.08 * U)
        d = smin(d, sd_ellipsoid(P, u(0, -0.425, 0.30), (0.045 * U, 0.032 * U, 0.032 * U)), 0.02 * U)
        for s in (-1, 1):
            ear = sd_ellipsoid(P, u(s * 0.455, 0.04, 0.40), (0.05 * U, 0.085 * U, 0.11 * U))
            ear = smax(ear, -sd_sphere(P, u(s * 0.52, 0.03, 0.40), 0.06 * U), 0.01 * U)  # soft cup
            d = smin(d, ear, 0.035 * U)
        return d

    def neck(P):
        return sd_round_cone(P, vec(0, 0.02 * T, z_sh - 0.04 * T), u(0, 0.06, 0.12), 0.12 * T, 0.11 * T)

    def head_and_neck(P):
        return smin(head(P), neck(P), 0.06 * U)

    # Torso is only ever seen through the shirt, so the shirt *is* the torso volume.
    def torso(P):
        d = sd_ellipsoid(P, vec(0, 0.01 * T, zc - 0.28 * T), (0.44 * T, 0.33 * T, 0.34 * T))
        d = smin(d, sd_ellipsoid(P, vec(0, -0.03 * T, L + 0.36 * T), (0.47 * T, 0.40 * T, 0.40 * T)), 0.18 * T)
        for s in (-1, 1):
            d = smin(d, sd_sphere(P, vec(s * 0.36 * T, 0.01 * T, z_sh), 0.16 * T), 0.10 * T)
        return d

    arms = {}
    for side, s in (("L", 1.0), ("R", -1.0)):
        S = vec(s * 0.40 * T, 0.01 * T, z_sh - 0.02 * T)
        d1 = norm(vec(s * math.sin(math.radians(32)), -0.05, -math.cos(math.radians(32))))
        E = S + d1 * 0.42 * T
        d2 = norm(vec(s * math.sin(math.radians(22)), -0.24, -math.cos(math.radians(22))))
        W = E + d2 * 0.38 * T
        R = frame(d2, vec(-s, 0, 0))  # local x = palm normal (toward the thigh)
        if R[1, 1] > 0:  # keep local y pointing forward (-Y) so the thumb sits in front
            R[:, 1] *= -1  # (a mirrored frame is fine: it only orients symmetric volumes)
        nx, wy, az = R[:, 0], R[:, 1], R[:, 2]
        arms[side] = dict(S=S, d1=d1, E=E, W=W, R=R, nx=nx, wy=wy, az=az)

    def arm(P, a):
        d = sd_round_cone(P, a["S"], a["E"], 0.12 * T, 0.10 * T)
        d = smin(d, sd_round_cone(P, a["E"], a["W"], 0.10 * T, 0.088 * T), 0.03 * T)
        W, R, nx, wy, az = a["W"], a["R"], a["nx"], a["wy"], a["az"]
        palm = sd_ellipsoid(P, W + az * 0.30 * hl, (0.19 * hl, 0.30 * hl, 0.30 * hl), R)
        mitt = sd_ellipsoid(P, W + az * 0.66 * hl + nx * 0.03 * hl, (0.165 * hl, 0.29 * hl, 0.28 * hl), R)
        thumb = sd_round_cone(P, W + az * 0.22 * hl + wy * 0.20 * hl + nx * 0.05 * hl,
                              W + az * 0.50 * hl + wy * 0.32 * hl + nx * 0.13 * hl, 0.085 * hl, 0.07 * hl)
        hand = smin(smin(palm, mitt, 0.09 * hl), thumb, 0.05 * hl)
        return smin(d, hand, 0.05 * hl)

    # Shirt: torso, puffed short sleeves with a rolled hem, collar, placket, pocket, buttons.
    def shirt_body(P):
        d = torso(P)
        for side in ("L", "R"):
            a = arms[side]
            end = a["S"] + a["d1"] * 0.20 * T
            sleeve = sd_round_cone(P, a["S"] - a["d1"] * 0.02, end, 0.155 * T, 0.138 * T)
            cuff = sd_torus(P, end, 0.13 * T, 0.024 * T, frame(a["d1"], vec(1, 0, 0)))
            d = smin(d, smin(sleeve, cuff, 0.02 * T), 0.07 * T)
        return d

    collar_y = surface_y(shirt_body, 0.0, zc - 0.10 * T)
    pocket_z = zc - 0.40 * T
    button_pts = [(0.0, surface_y(shirt_body, 0.0, z), z) for z in
                  (zc - 0.22 * T, zc - 0.40 * T, zc - 0.58 * T)]

    def shirt(P):
        d = shirt_body(P)
        d = smin(d, sd_torus(P, vec(0, 0.02 * T, zc - 0.02 * T), 0.15 * T, 0.03 * T), 0.02 * T)
        for s in (-1, 1):
            R = frame(vec(s * 0.35, -0.55, 1.0), vec(s, 0, 0))
            flap = sd_round_box(P, vec(s * 0.075 * T, collar_y - 0.012 * T, zc - 0.09 * T),
                                (0.07 * T, 0.055 * T, 0.012 * T), 0.008 * T, R)
            d = smin(d, flap, 0.012 * T)
        shell = np.abs(shirt_body(P) - 0.004) - 0.004  # a layer lying on the shirt
        placket = smax(shell, np.maximum(np.abs(P[:, 0]) - 0.03 * T,
                                         np.maximum(P[:, 2] - (zc - 0.08 * T), (L + 0.42 * T) - P[:, 2])), 0.003)
        placket = smax(placket, P[:, 1], 0.003)  # front only
        pocket = smax(shell, sd_round_box(P, vec(0.20 * T, -0.5, pocket_z), (0.075 * T, 0.6, 0.08 * T), 0.02 * T), 0.003)
        pocket = smax(pocket, P[:, 1], 0.003)
        d = smin(d, smin(placket, pocket, 0.002), 0.003)
        for (bx, by, bz) in button_pts:
            d = smin(d, sd_ellipsoid(P, vec(bx, by - 0.006, bz), (0.018 * T, 0.008, 0.018 * T)), 0.004)
        return d

    # Longyi (pahso): soft A-line tube from the waist to the ankles, rolled waistband,
    # the big front knot with its tucked tail, and the front fold falling from the knot.
    span = z_top - z_hem

    def longyi(P):
        z = P[:, 2]
        t = np.clip((z_top - z) / span, 0.0, 1.0)
        swell = np.sin(np.pi * 0.5 * np.minimum(t / 0.6, 1.0))
        taper = np.maximum(t - 0.35, 0.0) / 0.65
        rx = 0.445 * T + 0.085 * T * swell - 0.06 * T * taper
        ry = 0.385 * T + 0.075 * T * swell - 0.05 * T * taper
        x = P[:, 0]
        y = P[:, 1] + 0.02 * T
        theta = np.arctan2(y, x)
        folds = 0.012 * T * t ** 1.2 * np.cos(7.0 * theta + 0.5)
        front_fold = 0.03 * T * t * np.exp(-((theta + np.pi / 2) / 0.28) ** 2)
        q = np.sqrt((x / rx) ** 2 + (y / ry) ** 2)
        side = (q - 1.0) * np.minimum(rx, ry) - folds - front_fold
        cap = np.maximum(z - z_top, z_hem - z)
        d = smax(side, cap, 0.025)
        band = sd_torus(P, vec(0, -0.02 * T, z_top - 0.01 * T), 0.44 * T, 0.025 * T, squash_y=0.445 / 0.385)
        d = smin(d, band, 0.015 * T)
        front = -(0.385 * T) - 0.04 * T
        knot = sd_round_cone(P, vec(-0.075 * T, front, z_top - 0.035 * T), vec(0.07 * T, front, z_top - 0.055 * T),
                             0.05 * T, 0.042 * T)
        tail = sd_ellipsoid(P, vec(0.02 * T, front + 0.01 * T, z_top - 0.15 * T), (0.05 * T, 0.025 * T, 0.085 * T))
        return smin(d, smin(knot, tail, 0.03 * T), 0.025 * T)

    # Lower legs and big rounded feet, standing on chunky flip-flop soles (toes out 7 deg).
    legs = {}
    for side, s in (("L", 1.0), ("R", -1.0)):
        x = s * 0.20 * T
        Rf = rot_z(s * 7.0)  # yaw the foot outward
        o = vec(x, 0.0, 0.0)

        def fp(lx, ly, lz, Rf=Rf, o=o):
            return o + Rf @ vec(lx, ly, lz)

        legs[side] = dict(x=x, s=s, R=Rf, fp=fp)

    def foot(P, g):
        fp, R = g["fp"], g["R"]
        heel = sd_ellipsoid(P, fp(0, 0.20 * FL, ts + 0.45 * fh), (0.20 * FL, 0.22 * FL, 0.48 * fh), R)
        toe = sd_ellipsoid(P, fp(0, -0.18 * FL, ts + 0.45 * fh), (0.24 * FL, 0.34 * FL, 0.52 * fh), R)
        d = smin(heel, toe, 0.10 * FL)
        return smax(d, ts - 0.002 - P[:, 2], 0.01)  # flat sole contact

    def leg(P, g):
        ankle = g["fp"](0, 0.12 * FL, ts + 0.9 * fh)
        shin = sd_round_cone(P, vec(g["x"], 0.0, z_hem + 0.10), ankle, 0.085 * T, 0.075 * T)
        return smin(shin, foot(P, g), 0.06 * FL)

    def sole(P, g):
        q = (P - g["fp"](0, 0, 0)) @ g["R"]
        rx = 0.25 * FL + 0.035 * FL * np.clip(-q[:, 1] / (0.5 * FL), -1, 1)
        ry = 0.55 * FL
        e = np.sqrt((q[:, 0] / rx) ** 2 + ((q[:, 1] + 0.05 * FL) / ry) ** 2)
        side = (e - 1.0) * np.minimum(rx, ry)
        return smax(side, np.maximum(q[:, 2] - ts, -q[:, 2]), 0.45 * ts)

    straps = {}
    for side, g in legs.items():
        fp = g["fp"]
        inner = -g["s"]
        post = fp(inner * 0.07 * FL, -0.36 * FL, ts)
        sides = []
        for k in (-1, 1):
            anchor = fp(k * 0.27 * FL, 0.0, ts + 0.01 * FL)
            mid = fp(k * 0.16 * FL + inner * 0.03 * FL, -0.20 * FL, ts + 1.3 * fh)
            pts = bezier(post + vec(0, 0, 0.35 * fh), mid, anchor, 16)
            pts = push_out(lambda Q, g=g: foot(Q, g), pts, 0.035 * FL + 0.002)
            sides.append(pts)
        straps[side] = (post, sides)

    def flipflop(P, g, side):
        d = sole(P, g)
        post, sides = straps[side]
        r = 0.035 * FL
        d = smin(d, sd_round_cone(P, post, post + vec(0, 0, 0.38 * fh), 0.03 * FL, 0.032 * FL), 0.01 * FL)
        for pts in sides:
            d = smin(d, chain(P, pts, [r] * len(pts), 0), 0.01 * FL)
        return d

    # Hair: a thick cap shaped to the skull, cut back at the face and ears, plus clumped
    # locks with pointed tips (fringe, side locks, nape, a crown cowlick and a few tousled
    # top clumps) joined with small fillets so the notches between locks stay readable.
    centre = u(0, 0.02, 0.52)

    def lock(P, p0, p1, p2, r0, r2, flat=0.5):
        """A clump of hair: wide at the root, pointed at the tip, flattened against the head."""
        pts = bezier(u(*p0), u(*p1), u(*p2), 14)
        ts_ = np.linspace(0.0, 1.0, 14)
        radii = list(r2 * U + (r0 - r2) * U * (1.0 - ts_) ** 0.75)
        mid = pts[7]
        n = norm(mid - centre)
        q = P + ((P - mid) @ n)[:, None] * n * (1.0 / flat - 1.0)
        return chain(q, pts, radii, 0) * flat

    LOCKS = [
        # fringe: broad clumps swept toward his right, tips well above the eyes
        ((0.15, -0.30, 0.92), (-0.05, -0.47, 0.83), (-0.24, -0.50, 0.68), 0.13, 0.02),
        ((0.30, -0.25, 0.87), (0.22, -0.46, 0.79), (0.10, -0.50, 0.66), 0.12, 0.02),
        ((-0.10, -0.28, 0.92), (-0.30, -0.43, 0.81), (-0.42, -0.42, 0.66), 0.12, 0.02),
        ((0.40, -0.18, 0.81), (0.43, -0.37, 0.70), (0.36, -0.45, 0.60), 0.09, 0.02),
        # sides: flicking forward in front of the ears
        ((0.42, -0.05, 0.78), (0.52, -0.12, 0.62), (0.46, -0.24, 0.48), 0.10, 0.02),
        ((-0.42, -0.05, 0.78), (-0.52, -0.12, 0.62), (-0.46, -0.24, 0.48), 0.10, 0.02),
        # crown: lying back, two flicking out at the sides
        ((0.0, -0.10, 0.96), (0.10, 0.20, 0.96), (0.22, 0.44, 0.82), 0.13, 0.025),
        ((-0.05, -0.05, 0.96), (-0.22, 0.22, 0.95), (-0.38, 0.40, 0.78), 0.12, 0.025),
        ((0.20, -0.05, 0.93), (0.42, 0.12, 0.90), (0.56, 0.22, 0.72), 0.10, 0.02),
        ((-0.20, -0.05, 0.93), (-0.42, 0.12, 0.90), (-0.56, 0.24, 0.70), 0.10, 0.02),
        # nape: short clumps flicking out over the hem of the hair
        ((0.0, 0.40, 0.62), (0.0, 0.53, 0.42), (0.04, 0.51, 0.24), 0.12, 0.02),
        ((0.26, 0.36, 0.62), (0.33, 0.47, 0.42), (0.37, 0.42, 0.26), 0.11, 0.02),
        ((-0.26, 0.36, 0.62), (-0.33, 0.47, 0.42), (-0.37, 0.42, 0.26), 0.11, 0.02),
    ]
    COWLICK = ((0.02, 0.05, 0.94), (0.0, 0.08, 1.13), (0.10, 0.20, 1.12), 0.06, 0.012)

    def hair(P):
        cap = sd_ellipsoid(P, u(0, 0.035, 0.515), (0.505 * U, 0.49 * U, 0.455 * U))
        face_cut = sd_ellipsoid(P, u(0, -0.60, 0.32), (0.60 * U, 0.56 * U, 0.40 * U))
        # nape line: higher at the front of the ears, lower at the back of the neck
        nape_cut = P[:, 2] - (zc + (0.30 - 0.25 * (P[:, 1] / U)) * U)
        cut = smin(face_cut, nape_cut, 0.06 * U)
        for s in (-1, 1):
            cut = smin(cut, sd_sphere(P, u(s * 0.47, 0.05, 0.38), 0.14 * U), 0.04 * U)
        d = smax(cap, -cut, 0.05 * U)
        for p0, p1, p2, r0, r2 in LOCKS:
            d = smin(d, lock(P, p0, p1, p2, r0, r2), 0.015 * U)
        p0, p1, p2, r0, r2 = COWLICK
        return smin(d, lock(P, p0, p1, p2, r0, r2, flat=0.7), 0.01 * U)

    # Thanaka: a thin paste layer lying on each cheek; eye ovals are placement guides only.
    def skin_layer(P, centre, radii):
        shell = np.abs(head(P) - 0.0022) - 0.0012
        return smax(shell, sd_ellipsoid(P, centre, radii), 0.001)

    def thanaka(P):
        return np.minimum(*(skin_layer(P, u(s * 0.22, -0.40, 0.27), (0.085 * U, 0.3 * U, 0.07 * U)) for s in (-1, 1)))

    def eye_guides(P):
        return np.minimum(*(skin_layer(P, u(s * 0.165, -0.45, 0.42), (0.062 * U, 0.3 * U, 0.092 * U)) for s in (-1, 1)))

    # Shan bag on the left hip, strap over the right shoulder, tasselled fringe.
    Rb = rot_z(-20.0)  # broad face turned a little toward the front
    bag_c = vec(0.60 * T, -0.06 * T, L + 0.16 * T)
    bw, bh, bt = 0.29 * T, 0.31 * T, 0.05 * T

    def bag_body(P):
        d = sd_round_box(P, bag_c, (bt, bw, bh), 0.03 * T, Rb)
        return smin(d, sd_ellipsoid(P, bag_c, (bt * 1.7, bw * 0.85, bh * 0.85), Rb), 0.03 * T)

    tassel_tops = [bag_c + Rb @ vec(0, yy, -bh + 0.01 * T) for yy in np.linspace(-0.7 * bw, 0.7 * bw, 5)]
    strap_r = 0.02 * T
    shoulder_top = vec(-0.30 * T, 0.0, z_sh + 0.14 * T)
    front_corner = bag_c + Rb @ vec(0, -0.85 * bw, 0.9 * bh)
    back_corner = bag_c + Rb @ vec(0, 0.85 * bw, 0.9 * bh)
    strap_pts = (bezier(front_corner, vec(0.05 * T, -0.42 * T, zc - 0.38 * T), shoulder_top, 26)
                 + bezier(shoulder_top, vec(0.05 * T, 0.42 * T, zc - 0.38 * T), back_corner, 26)[1:])
    strap_pts = push_out(shirt_body, strap_pts, strap_r + 0.002)

    def bag(P):
        d = bag_body(P)
        for tp in tassel_tops:
            d = smin(d, sd_round_cone(P, tp, tp + vec(0, 0, -0.10 * T), 0.026 * T, 0.02 * T), 0.008)
        return smin(d, chain(P, strap_pts, [strap_r] * len(strap_pts), 0), 0.01 * T)

    parts = {
        "Head": (head_and_neck, "skin", 0.003),
        "Arm_L": (lambda P: arm(P, arms["L"]), "skin", 0.003),
        "Arm_R": (lambda P: arm(P, arms["R"]), "skin", 0.003),
        "Leg_L": (lambda P: leg(P, legs["L"]), "skin", 0.003),
        "Leg_R": (lambda P: leg(P, legs["R"]), "skin", 0.003),
        "Shirt": (shirt, "shirt", 0.0035),
        "Longyi": (longyi, "longyi", 0.0035),
        "Hair": (hair, "hair", 0.003),
        "ShanBag": (bag, "bag", 0.0025),
        "FlipFlop_L": (lambda P: flipflop(P, legs["L"], "L"), "sandal", 0.002),
        "FlipFlop_R": (lambda P: flipflop(P, legs["R"], "R"), "sandal", 0.002),
        "Thanaka": (thanaka, "thanaka", 0.0009),
        "EyeGuides": (eye_guides, "eyeguide", 0.0009),
    }
    dims = dict(U=U, zc=zc, T=T, L=L, hand_len=hl, foot_len=FL, z_hem=z_hem, z_waist=z_top)
    return parts, dims


# --- scene, materials, rendering -------------------------------------------------------

GREYS = {  # neutral greyscale clay (linear); hair darkest so its silhouette reads
    "skin": 0.30, "shirt": 0.55, "longyi": 0.14, "hair": 0.045, "bag": 0.10,
    "sandal": 0.07, "thanaka": 0.62, "eyeguide": 0.015, "floor": 0.42,
}


def clay(name, g):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (g, g, g, 1.0)
    b.inputs["Roughness"].default_value = 0.6
    m.diffuse_color = (g, g, g, 1.0)
    return m


def set_engine(scene):
    for eng in ("BLENDER_EEVEE_NEXT", "BLENDER_EEVEE", "BLENDER_WORKBENCH"):
        try:
            scene.render.engine = eng
            return eng
        except TypeError:
            continue
    return scene.render.engine


def setup_stage():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    engine = set_engine(scene)
    scene.render.resolution_x = 880
    scene.render.resolution_y = 1040
    scene.render.film_transparent = False
    world = bpy.data.worlds.new("Neutral")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.55, 0.55, 0.55, 1.0)
    bg.inputs["Strength"].default_value = 0.45
    scene.world = world
    try:
        scene.view_settings.view_transform = "AgX"
    except TypeError:
        pass

    floor_me = bpy.data.meshes.new("Floor")
    floor_me.from_pydata([(-4, -4, 0), (4, -4, 0), (4, 4, 0), (-4, 4, 0)], [], [(0, 1, 2, 3)])
    floor = bpy.data.objects.new("Floor", floor_me)
    floor_me.materials.append(clay("Clay_Floor", GREYS["floor"]))
    scene.collection.objects.link(floor)

    cam_data = bpy.data.cameras.new("OrthoCam")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 1.42
    cam = bpy.data.objects.new("OrthoCam", cam_data)
    cam.location = (0.0, -6.0, H * 0.5 + 0.03)
    cam.rotation_euler = (math.radians(90), 0, 0)
    scene.collection.objects.link(cam)
    scene.camera = cam

    # Fixed three-point rig: the character turns, the camera and lights never move, so every
    # view is lit and framed identically.
    for name, loc, energy, size in (("Key", (-2.6, -3.6, 3.4), 520.0, 2.2),
                                    ("Fill", (3.0, -3.0, 1.4), 170.0, 3.0),
                                    ("Rim", (0.6, 3.6, 3.0), 380.0, 1.6)):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy = energy
        ld.size = size
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        direction = Vector((0, 0, 0.6)) - Vector(loc)
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lo)
    return scene, engine


def main():
    os.makedirs(os.path.join(OUT, "renders"), exist_ok=True)
    scene, engine = setup_stage()
    mats = {k: clay(f"Clay_{k}", g) for k, g in GREYS.items() if k != "floor"}
    report = {"engine": engine, "height_m": H, "camera": {"ortho_scale": 1.42, "res": [880, 1040],
                                                         "center_z": H * 0.5 + 0.03}, "variants": {}}
    lo_all, hi_all = vec(-0.8, -0.6, -0.02), vec(0.8, 0.6, H + 0.2)
    roots = {}
    for label, heads, tshare in VARIANTS:
        t0 = time.time()
        coll = bpy.data.collections.new(f"Variant_{label}_{heads:g}heads")
        scene.collection.children.link(coll)
        root = bpy.data.objects.new(f"Variant_{label}_Root", None)
        coll.objects.link(root)
        parts, dims = build_parts(heads, tshare)
        stats = {}
        for pname, (fn, mkey, h) in parts.items():
            a, b = find_bounds(fn, lo_all, hi_all)
            V, Q = surface_nets(fn, a, b, h)
            ob = make_mesh_object(f"{label}_{pname}", V, Q, mats[mkey], coll)
            ob.parent = root
            stats[pname] = {"verts": int(len(V)), "quads": int(len(Q))}
        # Measure the result (not the inputs): top of hair, chin, total height.
        hv = np.array([v.co[:] for v in bpy.data.objects[f"{label}_Hair"].data.vertices], F32)
        U, zc = dims["U"], dims["zc"]  # internal unit; the cowlick sits above HAIR_TOP
        cowlick = (hv[:, 2] > zc + 1.0 * U) & (np.abs(hv[:, 0]) < 0.2 * U) & (hv[:, 1] > -0.08 * U)
        top = float(hv[~cowlick, 2].max())       # top of the hair mass (the cowlick is extra)
        top_cowlick = float(hv[:, 2].max())
        measured_u = top - zc
        report["variants"][label] = {
            "heads_target": heads, "top_of_hair_m": round(top, 4), "top_of_cowlick_m": round(top_cowlick, 4), "chin_m": round(dims["zc"], 4),
            "head_unit_m": round(measured_u, 4), "heads_measured": round(top / measured_u, 3),
            "dims_m": {k: round(v, 4) for k, v in dims.items()}, "parts": stats,
            "build_s": round(time.time() - t0, 1),
        }
        roots[label] = (root, coll)
        print(f"VARIANT {label}: {heads} heads target, measured {top / measured_u:.2f}, built in {time.time() - t0:.1f}s")

    # Renders: one variant visible at a time, turned in front of the fixed camera.
    views = (("front", 0.0), ("side", -90.0), ("back", 180.0), ("threequarter", -35.0))
    for label, (root, coll) in roots.items():
        for other, (_r, c) in roots.items():
            c.hide_render = other != label
        for vname, yaw in views:
            root.rotation_euler = (0.0, 0.0, math.radians(yaw))
            scene.render.filepath = os.path.join(OUT, "renders", f"variant_{label}_{vname}.png")
            bpy.ops.render.render(write_still=True)
            print("RENDER", scene.render.filepath)
        root.rotation_euler = (0.0, 0.0, 0.0)
    # Leave the file with all three standing side by side for review in Blender.
    for i, (label, (root, coll)) in enumerate(roots.items()):
        coll.hide_render = False
        root.location.x = (i - 1) * 0.95
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "character_blockout_phase1.blend"))
    with open(os.path.join(OUT, "blockout_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
    print("SAVED", OUT)


if __name__ == "__main__":
    main()
