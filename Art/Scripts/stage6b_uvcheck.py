"""UV padding and mip-level texture bleeding check for a Stage 6 style atlas. Isolated, read-only.

    uv run --no-project --python 3.12 --with numpy --with scipy --with pillow python Art/Scripts/stage6b_uvcheck.py <stage_dir> [atlas.png]

Reads <stage_dir>/lowpoly.npz, <stage_dir>/bake/uv.npz and the atlas (default student_stage6*_atlas_warm_a.png).
Islands = polygons connected through shared UV corners. For each mip level 1..5 (box filter, as GPUs build
mips), every island's texels are compared with a "clean" mip in which everything outside that island is
filled with the island's own nearest colour: the difference is colour that bled in from other islands.
Prints and writes <stage_dir>/uv_bleed.json: per level, the share of island texels changed by more than
12/255 and the worst islands; plus island gaps (minimum distance between different islands, in pixels).
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

D = Path(sys.argv[1])
lp = np.load(D / "lowpoly.npz")
uvd = np.load(D / "bake" / "uv.npz")
atlas_p = Path(sys.argv[2]) if len(sys.argv) > 2 else next(D.glob("student_stage6*_atlas_warm_a.png"))
A = np.asarray(Image.open(atlas_p).convert("RGB")).astype(np.float32)
S = A.shape[0]


def islands_of(name: str) -> tuple[list, np.ndarray]:
    """Polygons (as UV point lists) and their island id (union-find over shared UV corners)."""
    uv = uvd[f"{name}_uv"]
    counts = lp[f"{name}_counts"]
    key = np.round(uv * 1e5).astype(np.int64)
    key = key[:, 0] * 1_000_003 + key[:, 1]
    starts = np.r_[0, np.cumsum(counts)]
    par = list(range(len(counts)))

    def find(a: int) -> int:
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    owner: dict = {}
    for f in range(len(counts)):
        for k in key[starts[f]:starts[f + 1]]:
            if k in owner:
                ra, rb = find(owner[k]), find(f)
                if ra != rb:
                    par[ra] = rb
            else:
                owner[k] = f
    return [uv[starts[f]:starts[f + 1]] for f in range(len(counts))], np.array([find(f) for f in range(len(counts))])


img = Image.new("I", (S, S), 0)
dr = ImageDraw.Draw(img)
nid = 0
names = [str(n) for n in lp["names"]]
info = {}
for n in names:
    polys, isl = islands_of(n)
    uniq = {v: k for k, v in enumerate(sorted(set(isl.tolist())))}
    for p, i in zip(polys, isl):
        dr.polygon([(float(u * S), float((1 - v) * S)) for u, v in p], fill=int(nid + uniq[i] + 1))
    info[n] = len(uniq)
    nid += len(uniq)
ID = np.asarray(img, np.int32)
cov = ID > 0
# island gaps: for each island, distance from its texels to the nearest texel of another island
gaps = []
for i in range(1, nid + 1):
    m = ID == i
    if m.sum() < 4:
        continue
    sl = ndimage.find_objects(m.astype(np.int8))[0]
    pad = 40
    y0, y1 = max(sl[0].start - pad, 0), min(sl[0].stop + pad, S)
    x0, x1 = max(sl[1].start - pad, 0), min(sl[1].stop + pad, S)
    sub_id = ID[y0:y1, x0:x1]
    other = (sub_id > 0) & (sub_id != i)
    if not other.any():
        continue
    dist = ndimage.distance_transform_edt(~other)
    gaps.append(float(dist[sub_id == i].min()))


def box(a: np.ndarray, L: int) -> np.ndarray:
    k = 2 ** L
    h, w = a.shape[0] // k, a.shape[1] // k
    return a[:h * k, :w * k].reshape(h, k, w, k, -1).mean((1, 3))


res = {"atlas": atlas_p.name, "islands": info, "island_count": nid,
       "gap_px": {"min": round(min(gaps), 1), "p10": round(float(np.percentile(gaps, 10)), 1),
                  "median": round(float(np.median(gaps)), 1)}, "levels": {}}
areas = np.bincount(ID.ravel(), minlength=nid + 1)
for L in range(1, 6):
    k = 2 ** L
    mip = box(A, L)
    idL = box((ID[..., None] > 0).astype(np.float32), L)[..., 0]
    changed_tex = 0
    total_tex = 0
    worst = []
    for i in range(1, nid + 1):
        m = ID == i
        if areas[i] < k * k:            # island smaller than one texel at this level: it is gone anyway
            continue
        sl = ndimage.find_objects(m.astype(np.int8))[0]
        pad = 2 * k
        y0, y1 = max((sl[0].start - pad) // k * k, 0), min(((sl[0].stop + pad) // k + 1) * k, S)
        x0, x1 = max((sl[1].start - pad) // k * k, 0), min(((sl[1].stop + pad) // k + 1) * k, S)
        sub = A[y0:y1, x0:x1]
        sm = m[y0:y1, x0:x1]
        _, (iy, ix) = ndimage.distance_transform_edt(~sm, return_indices=True)
        clean = sub[iy, ix]
        hh, ww = (sub.shape[0] // k) * k, (sub.shape[1] // k) * k
        mc = box(clean[:hh, :ww], L)
        ma = box(sub[:hh, :ww], L)
        own = box(sm[:hh, :ww, None].astype(np.float32), L)[..., 0] >= 0.5      # texels mostly this island's
        if not own.any():
            continue
        diff = np.abs(ma - mc).max(-1)[own]
        bad = diff > 12
        changed_tex += int(bad.sum())
        total_tex += int(own.sum())
        if bad.mean() > 0.05:
            worst.append((round(float(bad.mean()) * 100, 1), int(i), int(own.sum()), round(float(diff.max()), 1)))
    worst.sort(reverse=True)
    res["levels"][f"mip{L} ({S // k} px)"] = {"island_texels_bled_pct": round(100.0 * changed_tex / max(total_tex, 1), 2),
                                                "islands_over_5pct_bled": len(worst), "worst (pct, id, texels, max diff)": worst[:6]}
(D / "uv_bleed.json").write_text(json.dumps(res, indent=1), encoding="utf-8")
print(json.dumps(res, indent=1))
