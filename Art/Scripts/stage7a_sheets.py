"""Stage 7A review sheets (PIL only): hierarchy diagram, skeleton overlays, weight maps, rest-pose and Hitched
comparisons, viewer check. Reads the renders in <scratch_dir>, writes PNGs to Art/Blockout/stage7a/.

    uv run --no-project --python 3.12 --with numpy --with pillow python Art/Scripts/stage7a_sheets.py <scratch_dir> <viewer_shots_dir>
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

SCR, VSH = Path(sys.argv[1]), Path(sys.argv[2])
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "Art" / "Blockout" / "stage7a"
D = np.load(OUT / "rig_data.npz")
names = [str(x) for x in D["names"]]
parents = [str(x) for x in D["parents"]]
PROD28 = {"root", "hips", "spine", "chest", "neck", "head", "hair_tuft.01", "hair_tuft.02", "bag.01", "bag.02",
          "tassel.F", "tassel.B"} | {f"{b}.{s}" for b in ("shoulder", "upper_arm", "forearm", "hand", "thigh", "shin",
                                                            "foot", "toe") for s in "LR"}


def font(sz: int) -> ImageFont.ImageFont:
    for f in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, sz)
        except OSError:
            pass
    return ImageFont.load_default()


F, FB, FT = font(15), font(17), font(22)


def tile(path: Path, cell: int, bg=(255, 255, 255)) -> Image.Image:
    im = Image.open(path).convert("RGBA")
    im.thumbnail((cell, cell))
    base = Image.new("RGBA", (cell, cell), bg + (255,))
    base.alpha_composite(im, ((cell - im.width) // 2, (cell - im.height) // 2))
    return base.convert("RGB")


def sheet(rows: list[tuple[str, list[tuple[str, Path]]]], out: Path, title: str, cell: int = 300, note: str = "") -> None:
    cols = max(len(r[1]) for r in rows)
    lw = 190
    W, H = lw + cols * cell, 50 + (24 if note else 0) + len(rows) * (cell + 24)
    S = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(S)
    d.text((10, 10), title, fill=(20, 20, 20), font=FT)
    y = 46
    if note:
        d.text((10, y), note, fill=(70, 70, 70), font=F)
        y += 24
    for label, items in rows:
        d.text((10, y + cell // 2), label, fill=(20, 20, 20), font=FB)
        for k, (cap, p) in enumerate(items):
            x = lw + k * cell
            d.text((x + 4, y + 2), cap, fill=(60, 60, 60), font=F)
            if p is not None and Path(p).exists():
                S.paste(tile(p, cell), (x, y + 22))
        y += cell + 24
    S.save(out)


# ---- hierarchy diagram --------------------------------------------------------------------------------
def hierarchy() -> None:
    kids: dict = {}
    for n, p in zip(names, parents):
        kids.setdefault(p, []).append(n)
    order: list = []

    def walk(n: str, depth: int) -> None:
        order.append((n, depth))
        for c in kids.get(n, []):
            walk(c, depth + 1)

    for r in kids[""]:
        walk(r, 0)
    # two columns: the body, then the hands' fingers listed under their hand
    rowh, colw = 22, 560
    half = (len(order) + 1) // 2
    S = Image.new("RGB", (2 * colw + 40, 90 + half * rowh + 40), (255, 255, 255))
    d = ImageDraw.Draw(S)
    d.text((14, 10), "Stage 7A skeleton: 62 deform bones (MyanmarStudent_Armature)", fill=(20, 20, 20), font=FT)
    d.text((14, 42), "dark = the 28 production bones (names, parents and roll conventions kept); "
                     "green = added (30 finger, 4 longyi hem)", fill=(70, 70, 70), font=F)
    pos = {}
    for k, (n, dep) in enumerate(order):
        col, row = divmod(k, half)
        x, y = 20 + col * colw + dep * 26, 80 + row * rowh
        pos[n] = (x, y, col)
        kept = n in PROD28
        d.rectangle((x, y + 2, x + 9 + 8 * len(n), y + rowh - 3), fill=(232, 232, 236) if kept else (220, 242, 220),
                    outline=(60, 60, 70) if kept else (60, 140, 60))
        d.text((x + 5, y + 3), n, fill=(20, 20, 20) if kept else (30, 100, 30), font=F)
    for n, p in zip(names, parents):
        if p and pos[p][2] == pos[n][2]:
            px, py, _ = pos[p]
            x, y, _ = pos[n]
            d.line((px + 8, py + rowh - 3, px + 8, y + rowh // 2, x, y + rowh // 2), fill=(150, 150, 160))
        elif p:
            x, y, _ = pos[n]
            d.text((x + 16 + 8 * len(n), y + 3), f"(parent: {p})", fill=(120, 120, 130), font=F)
    S.save(OUT / "skeleton_hierarchy.png")


# ---- skeleton overlays: faded clay body + bones -------------------------------------------------------
def overlays() -> None:
    R = SCR / "r_skeleton"
    groups = [("full", ["front", "left", "back", "threequarter"]), ("hand", ["back_of_hand", "palm", "front"]),
              ("neck", ["front", "left", "back"]), ("feet", ["feet", "feet_side"]), ("longyi", ["front", "left", "back"])]
    tmp = SCR / "overlay"
    tmp.mkdir(exist_ok=True)
    rows = []
    for g, views in groups:
        items = []
        for v in views:
            body = Image.open(R / f"s_body_{g}_{v}.png").convert("RGBA")
            bones = Image.open(R / f"s_bones_{g}_{v}.png").convert("RGBA")
            out = Image.new("RGBA", body.size, (255, 255, 255, 255))
            faded = body.copy()
            faded.putalpha(Image.eval(body.getchannel("A"), lambda a: int(a * 0.45)))
            out.alpha_composite(faded)
            out.alpha_composite(bones)
            p = tmp / f"ov_{g}_{v}.png"
            out.save(p)
            items.append((v, p))
        rows.append((g, items))
    sheet(rows, OUT / "skeleton_overlay.png", "Stage 7A: bones over the Stage 6B body (clay at 45%)", cell=300,
          note="Octahedra from head to tail in the categorical weight colours. Rest pose = the 6B bind pose.")


# ---- weights ------------------------------------------------------------------------------------------
def weights() -> None:
    R = SCR / "r_weights"
    rd = lambda tag, views: [(v, R / f"w_{tag}_{v}.png") for v in views]  # noqa: E731
    sheet([("all bones", rd("categorical", ["front", "left", "back", "threequarter"])),
           ("all, longyi hidden", rd("categorical_nolongyi", ["front", "left", "back", "threequarter"])),
           ("fingers L", rd("fingers_L", ["back_of_hand", "palm", "front"])),
           ("foot / toe L", rd("foot_toe_L", ["feet", "feet_side"])),
           ("cowlick", rd("hair_tuft", ["left", "back"])),
           ("longyi hem bones", rd("longyi_hem", ["front", "left", "back"]))],
          OUT / "weights_categorical.png", "Stage 7A weights: every bone in its own colour, blended by weight",
          note="Mirrored bones share a colour. Fingers: one hue per finger, darker = .01, lighter = .03. "
               "Hem bones: F red, B blue, L green, R yellow over dark grey (= no hem weight).")
    sheet([("hips", rd("hips", ["front", "left", "back"])), ("spine", rd("spine", ["front", "left", "back"])),
           ("chest", rd("chest", ["front", "left", "back"])), ("neck", rd("neck", ["front", "left", "back"])),
           ("head", rd("head", ["front", "left", "back"]))],
          OUT / "weights_spine_head.png", "Stage 7A weights: spine chain and head (blue 0, green 0.5, red 1)",
          note="Head skin, ears, face overlay and hair share one height function, so each layer moves with the skin under it.")
    sheet([("shoulder.L", rd("shoulder_L", ["front", "back", "under"])),
           ("upper_arm.L", rd("upper_arm_L", ["front", "back", "under"])),
           ("forearm.L", rd("forearm_L", ["front", "back", "under"])),
           ("hand.L", rd("hand_L", ["back_of_hand", "palm", "front"]))],
          OUT / "weights_arm.png", "Stage 7A weights: left arm (the right is the mirror; blue 0, green 0.5, red 1)")
    sheet([("thigh.L", rd("thigh_L", ["front", "left", "back"])), ("shin.L", rd("shin_L", ["front", "left", "back"])),
           ("longyi: thigh.L", rd("longyi_thigh_L", ["front", "left", "back"])),
           ("longyi: hips", rd("longyi_hips", ["front", "left", "back"]))],
          OUT / "weights_legs_longyi.png", "Stage 7A weights: legs (longyi hidden) and longyi (blue 0, green 0.5, red 1)",
          note="Longyi: waist and knot 100% hips; below the crotch up to 0.8 toward the same-side thigh; "
               "front/back centre 50/50; no shin weight.")


# ---- rest pose, Hitched, viewer -------------------------------------------------------------------------
def comparisons() -> None:
    A, B = SCR / "rest" / "student_stage6b", SCR / "rest" / "student_stage7a_rig"
    diff = json.loads((SCR / "rest" / "rest_pixel_diff.json").read_text())
    rows = []
    for mode in ("textured", "clay", "wire"):
        for src, lab in ((A, "6B"), (B, "7A rigged")):
            rows.append((f"{mode}: {lab}", [(v, src / f"{mode}_{v}.png") for v in ("front", "left", "back", "threequarter")]))
    worst = max(v["px_over_8"] for v in diff.values())
    sheet(rows, OUT / "rest_pose_compare.png", "Stage 7A rest pose against Stage 6B (same renderer, same views)", cell=260,
          note=f"Pixel difference over all 12 views: at most {worst} of 640,000 pixels differ by more than 8/255 "
               "(wire anti-aliasing). Mesh data is byte-identical.")
    H = SCR / "hitch"
    rows = []
    for mode in ("textured", "clay", "wire"):
        for st in ("rest", "hitched"):
            rows.append((f"{mode}: {'Hitched 0' if st == 'rest' else 'Hitched 1'}",
                         [(v, H / st / f"{mode}_longyi_{v}.png") for v in ("front", "threequarter", "side", "back", "under")]))
    sheet(rows, OUT / "hitched.png", "Stage 7A: the Hitched longyi shape (0 and 1)", cell=240,
          note="Hem lifted 155 mm to 0.313 m (just above the knee); rows below mid-thigh gathered in order; "
               "10% tighter; min leg clearance 5.7 mm.")
    V = VSH
    rows = [("6B (viewer)", [(v, V / f"s7v_b6_{v}.png") for v in ("full_front", "full_left", "full_34", "face")]),
            ("7A rigged (viewer)", [(v, V / f"s7v_rig_{v}.png") for v in ("full_front", "full_left", "full_34", "face")]),
            ("longyi", [("6B front", V / "s7v_b6_longyi_front.png"), ("7A Hitched 1", V / "s7v_hit_longyi_front.png"),
                        ("6B side", V / "s7v_b6_longyi_side.png"), ("7A Hitched 1", V / "s7v_hit_longyi_side.png")])]
    sheet(rows, OUT / "viewer_check.png", "Stage 7A in a glTF viewer (three.js r170 GLTFLoader: skinning and morph targets)",
          cell=300, note="The rigged GLB loads as 9 skinned meshes on a 62-bone skeleton with one morph target. "
                         "Same views as 6B: at most 5 pixels per view differ by more than 8/255.")


hierarchy()
overlays()
weights()
comparisons()
print("STAGE7A_SHEETS", OUT)
