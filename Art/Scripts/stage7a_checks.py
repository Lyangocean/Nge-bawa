"""Stage 7A cross-check: the hand-written rigged GLB against Blender's own glTF export of the .blend source.

    uv run --no-project --python 3.12 --with numpy --with scipy python Art/Scripts/stage7a_checks.py <blender_export.glb>

Compares, by bone name, the joint world matrices (glTF frame) and inverse bind matrices, and by vertex
position the skin weights (as bone-name -> weight maps) and the Hitched morph target. Writes
Art/Blockout/stage7a/stats_crosscheck.json.
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from glb_tools import CT, NC, _split  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "Art" / "Blockout" / "stage7a"
A, B = OUT / "student_stage7a_rig.glb", Path(sys.argv[1])


def load(path: Path) -> dict:
    js, bin_ = _split(path)

    def view(bvi: int, off0: int, count: int, n: int, dt: np.dtype) -> np.ndarray:
        bv = js["bufferViews"][bvi]
        off = bv.get("byteOffset", 0) + off0
        stride = bv.get("byteStride", 0) or n * dt.itemsize
        raw = np.frombuffer(bin_, np.uint8, count=stride * (count - 1) + n * dt.itemsize, offset=off)
        return np.lib.stride_tricks.as_strided(raw, (count, n * dt.itemsize), (stride, 1)).copy().view(dt).reshape(count, n)

    def acc(i: int) -> np.ndarray:
        a = js["accessors"][i]
        n, dt = NC[a["type"]], np.dtype(CT[a["componentType"]])
        out = (view(a["bufferView"], a.get("byteOffset", 0), a["count"], n, dt) if "bufferView" in a
               else np.zeros((a["count"], n), dt))
        if "sparse" in a:                                   # Blender writes morph targets as sparse accessors
            sp = a["sparse"]
            ix = view(sp["indices"]["bufferView"], sp["indices"].get("byteOffset", 0), sp["count"], 1,
                      np.dtype(CT[sp["indices"]["componentType"]])).ravel()
            out = out.copy()
            out[ix] = view(sp["values"]["bufferView"], sp["values"].get("byteOffset", 0), sp["count"], n, dt)
        return out

    def trs(n: dict) -> np.ndarray:
        M = np.eye(4)
        x, y, z, w = n.get("rotation", [0, 0, 0, 1])
        M[:3, :3] = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                              [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                              [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]]) * np.array(n.get("scale", [1, 1, 1]))
        M[:3, 3] = n.get("translation", [0, 0, 0])
        return M

    par = {c: i for i, n in enumerate(js["nodes"]) for c in n.get("children", [])}

    def world(i: int) -> np.ndarray:
        M = trs(js["nodes"][i])
        while i in par:
            i = par[i]
            M = trs(js["nodes"][i]) @ M
        return M

    sk = js["skins"][0]
    jn = [js["nodes"][i]["name"] for i in sk["joints"]]
    ibm = acc(sk["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
    out = {"joints": {n: world(i) for n, i in zip(jn, sk["joints"])}, "ibm": dict(zip(jn, ibm)), "meshes": {}}
    for i, n in enumerate(js["nodes"]):
        if "mesh" not in n:
            continue
        me = js["meshes"][n["mesh"]]
        name = n["name"]
        for p in me["primitives"]:
            pos = acc(p["attributes"]["POSITION"]).astype(float)
            d = out["meshes"].setdefault(name, {"pos": [], "w": [], "t": []})
            d["pos"].append(pos)
            j = acc(p["attributes"]["JOINTS_0"]).astype(int)
            w = acc(p["attributes"]["WEIGHTS_0"]).astype(float)
            d["w"].append([{jn[a]: b for a, b in zip(jr, wr) if b > 0} for jr, wr in zip(j, w)])
            if p.get("targets"):
                d["t"].append(acc(p["targets"][0]["POSITION"]).astype(float))
            else:
                d["t"].append(np.zeros_like(pos))
    for d in out["meshes"].values():
        d["pos"] = np.vstack(d["pos"])
        d["w"] = sum(d["w"], [])
        d["t"] = np.vstack(d["t"])
    return out


a, b = load(A), load(B)
rep: dict = {"joint_names_equal": sorted(a["joints"]) == sorted(b["joints"])}
rep["joint_world_max_difference"] = max(float(np.abs(a["joints"][n] - b["joints"][n]).max()) for n in a["joints"])
rep["inverse_bind_max_difference"] = max(float(np.abs(a["ibm"][n] - b["ibm"][n]).max()) for n in a["ibm"])
mesh = {}
for n, da in a["meshes"].items():
    db = b["meshes"].get(n)
    if db is None:
        mesh[n] = "missing in Blender export"
        continue
    kd = cKDTree(db["pos"])
    dist, ii = kd.query(da["pos"])
    wd = 0.0
    for k, i in enumerate(ii):
        ka, kb = da["w"][k], db["w"][i]
        for bone in set(ka) | set(kb):
            wd = max(wd, abs(ka.get(bone, 0.0) - kb.get(bone, 0.0)))
    mesh[n] = {"position_match_max_m": float(dist.max()), "weight_max_difference": round(wd, 6),
               "morph_max_difference_m": float(np.abs(da["t"] - db["t"][ii]).max())}
rep["meshes"] = mesh
(OUT / "stats_crosscheck.json").write_text(json.dumps(rep, indent=1))
print("STAGE7A_CHECK", json.dumps(rep))
