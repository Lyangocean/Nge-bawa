"""Small GLB tools (no dependencies beyond numpy): read mesh data and merge named mesh nodes from
several GLB files into one, copying their buffers byte for byte (so approved meshes stay identical:
no re-triangulation, no recomputed or added normals, same textures).

    from glb_tools import read, merge
    merge([(src_a, ["Student_Body", "Student_HeadSkin"]), (src_b, ["Student_Hair"])], out_path)
"""
from __future__ import annotations

import json
import struct
from pathlib import Path

import numpy as np

CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def _split(path: Path) -> tuple[dict, bytes]:
    b = Path(path).read_bytes()
    assert b[:4] == b"glTF", path
    jl = struct.unpack_from("<I", b, 12)[0]
    js = json.loads(b[20:20 + jl])
    bin_ = b[20 + jl + 8:] if len(b) > 20 + jl else b""
    return js, bin_


def read(path: Path) -> dict:
    """{node name: [primitive dict of attribute arrays, 'indices', 'material']}"""
    js, bin_ = _split(path)

    def acc(i: int) -> np.ndarray:
        a = js["accessors"][i]
        bv = js["bufferViews"][a["bufferView"]]
        n, dt = NC[a["type"]], np.dtype(CT[a["componentType"]])
        off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        stride = bv.get("byteStride", 0) or n * dt.itemsize
        raw = np.frombuffer(bin_, np.uint8, count=stride * (a["count"] - 1) + n * dt.itemsize, offset=off)
        out = np.lib.stride_tricks.as_strided(raw, (a["count"], n * dt.itemsize), (stride, 1)).copy().view(dt)
        return out.reshape(a["count"], n) if n > 1 else out.ravel()

    out = {}
    for node in js.get("nodes", []):
        if "mesh" in node:
            prims = []
            for p in js["meshes"][node["mesh"]]["primitives"]:
                d = {k: acc(v) for k, v in p["attributes"].items()}
                if "indices" in p:
                    d["indices"] = acc(p["indices"])
                d["material"] = p.get("material")
                prims.append(d)
            out[node.get("name")] = prims
    return out


def merge(sources: list[tuple[Path, list[str]]], out_path: Path) -> None:
    """Copy the named mesh nodes (with their meshes, accessors, materials, textures, images and
    samplers) from each source into one new GLB. Node transforms are kept; nodes must be roots."""
    oj: dict = {"asset": {"version": "2.0", "generator": "glb_tools.merge"}, "scene": 0, "scenes": [{"nodes": []}],
                "nodes": [], "meshes": [], "accessors": [], "bufferViews": [], "materials": [], "textures": [],
                "images": [], "samplers": [], "buffers": []}
    chunks: list[bytes] = []
    size = 0

    for src, names in sources:
        js, bin_ = _split(src)
        maps = {k: {} for k in ("bufferViews", "accessors", "materials", "textures", "images", "samplers", "meshes")}
        parents = {c for n in js.get("nodes", []) for c in n.get("children", [])}

        def copy_bv(i: int) -> int:
            nonlocal size
            if i in maps["bufferViews"]:
                return maps["bufferViews"][i]
            bv = dict(js["bufferViews"][i])
            data = bin_[bv.get("byteOffset", 0): bv.get("byteOffset", 0) + bv["byteLength"]]
            pad = (-size) % 4
            chunks.append(b"\0" * pad)
            size += pad
            bv["byteOffset"] = size
            bv["buffer"] = 0
            chunks.append(data)
            size += len(data)
            oj["bufferViews"].append(bv)
            maps["bufferViews"][i] = len(oj["bufferViews"]) - 1
            return maps["bufferViews"][i]

        def copy_acc(i: int) -> int:
            if i not in maps["accessors"]:
                a = dict(js["accessors"][i])
                a["bufferView"] = copy_bv(a["bufferView"])
                oj["accessors"].append(a)
                maps["accessors"][i] = len(oj["accessors"]) - 1
            return maps["accessors"][i]

        def copy_simple(kind: str, i: int, fix) -> int:
            if i not in maps[kind]:
                item = fix(dict(js[kind][i]))
                oj[kind].append(item)
                maps[kind][i] = len(oj[kind]) - 1
            return maps[kind][i]

        def fix_image(im: dict) -> dict:
            if "bufferView" in im:
                im["bufferView"] = copy_bv(im["bufferView"])
            return im

        def fix_tex(t: dict) -> dict:
            if "source" in t:
                t["source"] = copy_simple("images", t["source"], fix_image)
            if "sampler" in t:
                t["sampler"] = copy_simple("samplers", t["sampler"], lambda s: s)
            return t

        def fix_texinfo(ti: dict) -> dict:
            ti = dict(ti)
            ti["index"] = copy_simple("textures", ti["index"], fix_tex)
            return ti

        def fix_mat(m: dict) -> dict:
            m = json.loads(json.dumps(m))
            pbr = m.get("pbrMetallicRoughness", {})
            for k in ("baseColorTexture", "metallicRoughnessTexture"):
                if k in pbr:
                    pbr[k] = fix_texinfo(pbr[k])
            for k in ("normalTexture", "occlusionTexture", "emissiveTexture"):
                if k in m:
                    m[k] = fix_texinfo(m[k])
            return m

        def fix_mesh(me: dict) -> dict:
            me = json.loads(json.dumps(me))
            for p in me["primitives"]:
                p["attributes"] = {k: copy_acc(v) for k, v in p["attributes"].items()}
                if "indices" in p:
                    p["indices"] = copy_acc(p["indices"])
                if "material" in p:
                    p["material"] = copy_simple("materials", p["material"], fix_mat)
            return me

        found = set()
        for ni, node in enumerate(js.get("nodes", [])):
            if node.get("name") in names and "mesh" in node:
                assert ni not in parents, f"{node.get('name')} is a child node; only root nodes are supported"
                nn = {k: v for k, v in node.items() if k not in ("children",)}
                nn["mesh"] = copy_simple("meshes", node["mesh"], fix_mesh)
                oj["nodes"].append(nn)
                oj["scenes"][0]["nodes"].append(len(oj["nodes"]) - 1)
                found.add(node["name"])
        missing = set(names) - found
        assert not missing, f"{src}: missing nodes {missing}"
        if js.get("extensionsUsed"):
            oj.setdefault("extensionsUsed", [])
            oj["extensionsUsed"] = sorted(set(oj["extensionsUsed"]) | set(js["extensionsUsed"]))

    for k in [k for k, v in oj.items() if isinstance(v, list) and not v]:
        del oj[k]
    bin_all = b"".join(chunks)
    bin_all += b"\0" * ((-len(bin_all)) % 4)
    oj["buffers"] = [{"byteLength": len(bin_all)}]
    jb = json.dumps(oj, separators=(",", ":")).encode()
    jb += b" " * ((-len(jb)) % 4)
    total = 12 + 8 + len(jb) + 8 + len(bin_all)
    with open(out_path, "wb") as f:
        f.write(struct.pack("<4sII", b"glTF", 2, total))
        f.write(struct.pack("<I4s", len(jb), b"JSON"))
        f.write(jb)
        f.write(struct.pack("<I4s", len(bin_all), b"BIN\0"))
        f.write(bin_all)


def identical(path_a: Path, path_b: Path, names: list[str]) -> dict:
    """Byte-level comparison of the named meshes' data and their base-colour images."""
    ja, ba = _split(path_a)
    jb, bb = _split(path_b)

    def blobs(js: dict, bin_: bytes, name: str) -> list[bytes]:
        node = next(n for n in js["nodes"] if n.get("name") == name)
        out = []

        def bv_bytes(i: int) -> bytes:
            bv = js["bufferViews"][i]
            return bin_[bv.get("byteOffset", 0): bv.get("byteOffset", 0) + bv["byteLength"]]

        for p in js["meshes"][node["mesh"]]["primitives"]:
            for k in sorted(p["attributes"]) + (["indices"] if "indices" in p else []):
                a = js["accessors"][p["attributes"][k] if k != "indices" else p["indices"]]
                out.append(k.encode() + json.dumps({x: a[x] for x in ("count", "type", "componentType")}).encode()
                           + bv_bytes(a["bufferView"]))
            if "material" in p:
                m = js["materials"][p["material"]]
                t = m.get("pbrMetallicRoughness", {}).get("baseColorTexture")
                if t is not None:
                    im = js["images"][js["textures"][t["index"]]["source"]]
                    out.append(b"image" + bv_bytes(im["bufferView"]))
                out.append(json.dumps({k: v for k, v in m.items() if k != "pbrMetallicRoughness"}, sort_keys=True).encode())
        return out

    return {n: blobs(ja, ba, n) == blobs(jb, bb, n) for n in names}
