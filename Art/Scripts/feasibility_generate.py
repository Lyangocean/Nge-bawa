"""Character feasibility test: one image-to-3D candidate from a free Hugging Face Space.

Isolated from production: inputs come from Art/Reference/schoolboy_gen/, outputs go to
Art/Blockout/feasibility/<generator>/. Uses free ZeroGPU quota only (2 GPU-min/day anonymous).

    uv run --no-project --python 3.12 --with gradio_client python Art/Scripts/feasibility_generate.py hunyuan2mv
    uv run --no-project --python 3.12 --with gradio_client python Art/Scripts/feasibility_generate.py trellis2

Uploads RGBA PNGs with transparent backgrounds, so neither Space runs third-party background removal.

Hunyuan3D-2mv view convention (checked 2026-12-07 in hy3dgen/shapegen/preprocessors.py,
"view order: front, front clockwise 90, back, front clockwise 270", and the Space's example
images): "left" = the figure turned so it faces screen-left, i.e. its own left side, like our left.png.
"""

import json
import shutil
import sys
import time
from pathlib import Path

from gradio_client import Client, handle_file

ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / "Art" / "Reference" / "schoolboy_gen"
OUT = ROOT / "Art" / "Blockout" / "feasibility"


def run_hunyuan2mv() -> Path:
    views = REF / "from_sheet"
    client = Client("tencent/Hunyuan3D-2mv")
    params = {
        "caption": None,
        "image": None,
        "mv_image_front": handle_file(str(views / "front.png")),
        "mv_image_back": handle_file(str(views / "back.png")),
        "mv_image_left": handle_file(str(views / "left.png")),
        "mv_image_right": handle_file(str(views / "right.png")),
        "steps": 50,
        "guidance_scale": 7.5,
        "seed": 1234,
        "octree_resolution": 384,
        "check_box_rembg": False,
        "num_chunks": 200000,
        "randomize_seed": False,
    }
    t0 = time.time()
    result = client.predict(**params, api_name="/shape_generation")
    elapsed = time.time() - t0
    file_out = result[0]
    path = file_out["value"] if isinstance(file_out, dict) else file_out
    dest_dir = OUT / "hunyuan2mv"
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / ("hunyuan2mv_seed1234" + Path(path).suffix)
    shutil.copy(path, dest)
    meta = {k: v for k, v in params.items() if not k.startswith("mv_image")}
    meta.update({"space": "tencent/Hunyuan3D-2mv", "inputs": "from_sheet front/back/left/right",
                 "elapsed_s": round(elapsed, 1), "stats": result[2] if len(result) > 2 else None})
    (dest_dir / "generation.json").write_text(json.dumps(meta, indent=2, default=str), encoding="utf-8")
    return dest


def run_trellis2() -> Path:
    """TRELLIS.2 through the community mirror cpuai/TRELLIS-2 (MIT; Microsoft's earlier demo code).

    The official microsoft/TRELLIS.2 Space asks ZeroGPU for 360 s per job, which free users can't
    get (2026-12-07), so the approved feasibility test uses this mirror. It splits the work into
    two 120 s GPU steps. Only front.png is uploaded. It has a transparent background, so the Space
    skips its third-party background removal. Anonymous by default. If the user has run
    `hf auth login` on this machine, gradio_client uses that token. No token is ever stored here.
    """
    client = Client("cpuai/TRELLIS-2")
    params = {"seed": 0, "resolution": "1024", "decimation_target": 300000, "texture_size": 2048}
    dest_dir = OUT / "trellis2"
    dest_dir.mkdir(parents=True, exist_ok=True)
    log = {"space": "cpuai/TRELLIS-2", "inputs": "Art/Reference/schoolboy_gen/front.png", **params}
    t0 = time.time()
    client.predict(api_name="/start_session")
    prompt = client.predict(handle_file(str(REF / "front.png")), api_name="/preprocess_image")
    client.predict(handle_file(prompt), seed=params["seed"], resolution=params["resolution"],
                   api_name="/image_to_3d")
    log["image_to_3d_s"] = round(time.time() - t0, 1)
    glb_path, _ = client.predict(decimation_target=params["decimation_target"],
                                 texture_size=params["texture_size"], api_name="/extract_glb")
    log["total_s"] = round(time.time() - t0, 1)
    dest = dest_dir / "trellis2_seed0.glb"
    shutil.copy(glb_path, dest)
    (dest_dir / "generation.json").write_text(json.dumps(log, indent=2), encoding="utf-8")
    return dest


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else ""
    runners = {"hunyuan2mv": run_hunyuan2mv, "trellis2": run_trellis2}
    if which not in runners:
        sys.exit(f"usage: feasibility_generate.py {'|'.join(runners)}")
    print("saved", runners[which]())
