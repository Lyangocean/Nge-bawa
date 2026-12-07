"""Stage 7A step 1: re-run the (deterministic) Stage 6B template fit in a scratch folder and capture the ring
indices the builders know but do not save (arm rings, wrist, palm, knuckles, finger and thumb rings, leg rings,
torso grid). Read-only for every stage folder: all fit outputs go to <scratch>; the script then checks that
the scratch template and rigid parts are identical to Art/Blockout/stage6b/ (so the captured indices are valid
for the approved 6B mesh) and writes Art/Blockout/stage7a/landmarks_capture.pkl.

    uv run --no-project --python 3.12 --with numpy --with scipy --with trimesh --with embreex --with pymeshlab
        --with networkx --with rtree --with pillow --with shapely python Art/Scripts/stage7a_capture.py <scratch_dir>
"""
import pickle
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
scr = Path(sys.argv[1]).resolve()
sys.argv = sys.argv[:1]
import stage6b_body as b  # noqa: E402

s = b.s
ROOT = s.ROOT
B6 = ROOT / "Art" / "Blockout" / "stage6b"
OUT7 = ROOT / "Art" / "Blockout" / "stage7a"
OUT7.mkdir(parents=True, exist_ok=True)
scr.mkdir(parents=True, exist_ok=True)
assert scr != B6
s.OUT = scr
b.OUT = scr          # designed_collar writes collar_meta.json through stage6b_body.OUT
cap: dict = {"arms": {}, "hands": {}, "hf": {}}
_ba, _bh, _bl, _bt, _cr = s.build_arm, s.build_hand, s.build_legs, s.build_torso, s.cut_rigid


def ba(tm, T, cl, hf, side, hole):
    A = _ba(tm, T, cl, hf, side, hole)
    cap["arms"][side] = A
    cap["hf"][side] = hf
    return A


def bh(tm, hf, wrist, side, stats):
    H = _bh(tm, hf, wrist, side, stats)
    cap["hands"][side] = H
    return H


def bl(tm, T, torso):
    L = _bl(tm, T, torso)
    cap["legs"] = L
    return L


def bt(tm, T):
    t = _bt(tm, T)
    cap["torso"] = t
    return t


def cr(T, tm):
    cap["P"] = np.array(tm.P, dtype=float)
    cap["part"] = list(tm.part)
    return _cr(T, tm)


s.build_arm, s.build_hand, s.build_legs, s.build_torso, s.cut_rigid = ba, bh, bl, bt, cr
s.fit()
a, a6 = np.load(scr / "template.npz"), np.load(B6 / "template.npz")
r, r6 = np.load(scr / "rigid.npz"), np.load(B6 / "rigid.npz")
same = {"template_P": bool(np.array_equal(a["P"], a6["P"], equal_nan=True)),
        "template_faces": bool(np.array_equal(a["faces"], a6["faces"])),
        "rigid": all(np.array_equal(r[k], r6[k]) for k in r6.files)}
print("identical to stage6b:", same)
assert all(same.values()), "the scratch fit differs from Stage 6B: captured indices would not match"


def clean(x):
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items() if not callable(v)}
    if isinstance(x, (list, tuple)):
        return [clean(v) for v in x]
    if isinstance(x, np.ndarray):
        return x.copy()
    return x if isinstance(x, (int, float, str, bool, np.integer, np.floating, type(None))) else None


cap["identical_to_stage6b"] = same
with open(OUT7 / "landmarks_capture.pkl", "wb") as fh:
    pickle.dump(clean(cap), fh)
print("hand keys", list(cap["hands"][1.0]), "arm rings", len(cap["arms"][1.0]["arms"]),
      "leg keys", list(cap["legs"]["legs"][1.0]))
