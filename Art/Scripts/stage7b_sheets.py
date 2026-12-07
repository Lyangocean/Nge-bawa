"""Stage 7B review sheets (PIL only) from the renders of stage7b_pose_test.py. Writes Art/Blockout/stage7b/*.png.

    uv run --no-project --python 3.12 --with numpy --with pillow python Art/Scripts/stage7b_sheets.py <out_dir> <stage7a_rest_dir>

<stage7a_rest_dir> holds the Stage 7A rest renders (stage6_render.py "full" preset) of student_stage7a_rig.glb.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

SCR, REST7A = Path(sys.argv[1]), Path(sys.argv[2])
R = SCR / "renders"
OUT = Path(__file__).resolve().parents[2] / "Art" / "Blockout" / "stage7b"


def font(sz: int) -> ImageFont.ImageFont:
    for f in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, sz)
        except OSError:
            pass
    return ImageFont.load_default()


F, FB, FT = font(15), font(16), font(22)


def tile(path: Path, cell: int) -> Image.Image:
    im = Image.open(path).convert("RGBA")
    im.thumbnail((cell, cell))
    base = Image.new("RGBA", (cell, cell), (255, 255, 255, 255))
    base.alpha_composite(im, ((cell - im.width) // 2, (cell - im.height) // 2))
    return base.convert("RGB")


def sheet(rows: list, out: Path, title: str, cell: int = 280, note: str = "", lw: int = 250) -> None:
    cols = max(len(r[1]) for r in rows)
    notes = note.split("\n") if note else []
    W, H = lw + cols * cell, 46 + 22 * len(notes) + len(rows) * (cell + 22)
    S = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(S)
    d.text((10, 10), title, fill=(20, 20, 20), font=FT)
    y = 42
    for n in notes:
        d.text((10, y), n, fill=(70, 70, 70), font=F)
        y += 22
    for label, items in rows:
        for k, line in enumerate(label.split("\n")):
            d.text((10, y + cell // 2 - 20 + 20 * k), line, fill=(20, 20, 20), font=FB if k == 0 else F)
        for k, (cap, p) in enumerate(items):
            x = lw + k * cell
            d.text((x + 4, y + 2), cap, fill=(60, 60, 60), font=F)
            if p is not None and Path(p).exists():
                S.paste(tile(p, cell), (x, y + 20))
        y += cell + 22
    S.save(out)


r = lambda n: R / f"{n}.png"  # noqa: E731
LOW = [("L01", "Neutral rest"), ("L02", "Relaxed standing"), ("L03", "Idle weight shift"), ("L04a", "Head turn 35"),
       ("L04b", "Head tilt 15"), ("L04c", "Head nod down 20"), ("L04d", "Head look up 20"), ("L05", "Arm swing"),
       ("L06", "Walk: contact"), ("L07", "Walk: passing"), ("L08", "Walk: opposite contact"), ("L09", "Elbows 60, knee 60"),
       ("L10", "Hand open"), ("L11", "Hand grip")]

# ---- rest-pose comparison against the Stage 7A rest renders --------------------------------------------
diff = {}
rows = []
for mode in ("textured", "clay"):
    a_items, b_items = [], []
    for v7, v in (("front", "front"), ("left", "side"), ("threequarter", "threequarter")):
        A = REST7A / f"{mode}_{v7}.png"
        B = r(f"L01_h0_full_{mode}_{v}")
        a = np.asarray(Image.open(A).convert("RGBA"), dtype=np.int16)
        b = np.asarray(Image.open(B).convert("RGBA"), dtype=np.int16)
        dd = np.abs(a - b).max(-1)
        diff[f"{mode}_{v}"] = {"max": int(dd.max()), "px_over_8": int((dd > 8).sum()), "pixels": int(dd.size)}
        a_items.append((v, A))
        b_items.append((v, B))
    rows += [(f"{mode}: 7A rest", a_items), (f"{mode}: 7B L01", b_items)]
(OUT / "rest_pixel_diff.json").write_text(json.dumps(diff, indent=1))
worst = max(v["px_over_8"] for v in diff.values())
sheet(rows, OUT / "rest_pose_compare.png", "Stage 7B L01 (test file, no pose) against the Stage 7A rest renders", cell=300,
      note=f"Same renderer set-up and views. At most {worst} of 640,000 pixels per view differ by more than 8/255. "
           "Evaluated vertices equal the 6B/7A rest exactly (0.0 m).")

# ---- low-stress contact sheet -----------------------------------------------------------------------------
rows = [(f"{pid}\n{nm}", [("textured front", r(f"{pid}_h0_full_textured_front")), ("textured side", r(f"{pid}_h0_full_textured_side")),
                           ("textured 3/4", r(f"{pid}_h0_full_textured_threequarter")), ("clay 3/4", r(f"{pid}_h0_full_clay_threequarter")),
                           ("clay side", r(f"{pid}_h0_full_clay_side"))]) for pid, nm in LOW]
sheet(rows, OUT / "lowstress_contact.png", "Stage 7B low-stress poses (Hitched 0)", cell=240,
      note="Static deformation test poses, not animation clips. Full figure, orthographic, 800 px renders.")

# ---- normal vs Hitched -----------------------------------------------------------------------------------
rows = []
for pid, nm in [p for p in LOW if p[0] in ("L01", "L03", "L06", "L07", "L08", "L09")]:
    for h in (0, 1):
        rows.append((f"{pid} {nm}\nHitched {h}", [(v, r(f"{pid}_h{h}_longyi_textured_{v}")) for v in ("front", "side", "threequarter", "back", "under")]))
sheet(rows, OUT / "longyi_normal_vs_hitched.png", "Stage 7B longyi: Hitched 0 against Hitched 1 (textured)", cell=230,
      note="Hitched 1 lifts the hem above the knee. Skin showing through the cloth = a leg or hand passing through it.\n"
           "Hitched 1 also shows the thigh skin that is hidden at rest (low-density texture; observation only).")
rows = []
for pid, nm in [p for p in LOW if p[0] in ("L06", "L07", "L09")]:
    for h in (0, 1):
        rows.append((f"{pid} {nm}\nHitched {h} (clay / wire)", [(f"clay {v}", r(f"{pid}_h{h}_longyi_clay_{v}")) for v in ("front", "side", "back")]
                     + [(f"wire {v}", r(f"{pid}_h{h}_longyi_wire_{v}")) for v in ("side", "under")]))
sheet(rows, OUT / "longyi_normal_vs_hitched_clay_wire.png", "Stage 7B longyi: Hitched 0 and 1, clay and wireframe", cell=230)

# ---- close-ups -------------------------------------------------------------------------------------------
sheet([("L02 relaxed\nshoulder.L", [(f"{m} {v}", r(f"L02_h0_shoulder.L_{m}_{v}")) for m in ("clay", "wire") for v in ("front", "under")]),
       ("L05 arm swing\nshoulder.L (fwd 25)", [(f"{m} {v}", r(f"L05_h0_shoulder.L_{m}_{v}")) for m in ("clay", "wire") for v in ("front", "under")]),
       ("L05 arm swing\nshoulder.R (back 20)", [(f"{m} {v}", r(f"L05_h0_shoulder.R_{m}_{v}")) for m in ("clay", "wire") for v in ("side", "under")]),
       ("L02 relaxed\nelbow.L (11)", [(f"{m} {v}", r(f"L02_h0_elbow.L_{m}_{v}")) for m in ("clay", "wire") for v in ("front", "side")]),
       ("L09 elbow.L 60", [(f"{m} {v}", r(f"L09_h0_elbow.L_{m}_{v}")) for m in ("clay", "wire") for v in ("front", "side")])],
      OUT / "closeups_shoulders_elbows.png", "Stage 7B close-ups: shoulders and elbows", cell=260)
sheet([("L06 knee.L (5)\nlongyi hidden", [(f"clay {v}", r(f"L06_h0_knee.L_bare_clay_{v}")) for v in ("front", "side", "threequarter")]),
       ("L07 knee.R (48)\nlongyi hidden", [(f"clay {v}", r(f"L07_h0_knee.R_bare_clay_{v}")) for v in ("front", "side", "threequarter")]),
       ("L09 knee.L (60)\nlongyi hidden", [(f"clay {v}", r(f"L09_h0_knee.L_bare_clay_{v}")) for v in ("front", "side", "threequarter")]),
       ("L09 knee.L (60)\nwith longyi", [(f"textured {v}", r(f"L09_h0_knee.L_textured_{v}")) for v in ("front", "side", "threequarter")]),
       ("L06 ankle.R\n(toes bent 20)", [(f"{m} {v}", r(f"L06_h0_ankle.R_{m}_{v}")) for m, v in (("clay", "front"), ("clay", "side"), ("textured", "front"))]),
       ("L03 hip.L / knee.R", [("hip clay front", r("L03_h0_hip.L_bare_clay_front")), ("knee.R clay side", r("L03_h0_knee.R_bare_clay_side")),
                               ("knee.R textured front", r("L03_h0_knee.R_textured_front"))])],
      OUT / "closeups_knees_ankles.png", "Stage 7B close-ups: knees, hips and ankles", cell=260)
sheet([("L02 relaxed hand", [(f"{m} {v}", r(f"L02_h0_hand.L_{m}_{v}")) for m, v in (("clay", "front"), ("clay", "out"), ("wire", "out"), ("textured", "in"))]),
       ("L10 hand open", [(f"{m} {v}", r(f"L10_h0_hand.L_{m}_{v}")) for m, v in (("clay", "front"), ("clay", "out"), ("wire", "out"), ("textured", "in"))]),
       ("L11 hand grip", [(f"{m} {v}", r(f"L11_h0_hand.L_{m}_{v}")) for m, v in (("clay", "front"), ("clay", "out"), ("clay", "in"), ("wire", "out"))])],
      OUT / "closeups_hands.png", "Stage 7B close-ups: hands (left; the right is the mirror)", cell=260)
sheet([(f"{pid}\n{nm}", [(f"{m} {v}", r(f"{pid}_h0_neck_{m}_{v}")) for m, v in (("textured", "front"), ("clay", "threequarter"), ("clay", "side"), ("clay", "back"))])
       for pid, nm in LOW if pid in ("L01", "L04a", "L04b", "L04c", "L04d")],
      OUT / "closeups_neck_collar.png", "Stage 7B close-ups: neck and collar", cell=260,
      note="The small white collar-stand shards at the neck are already in the rest pose (L01 = 6B/7A baseline); not a deformation result.")

# ---- gameplay scale: native pixels, character about 172 px tall ---------------------------------------
ids = ["L01", "L02", "L03", "L05", "L06", "L07", "L08", "L09", "L10", "L11"]
cw = 200
S = Image.new("RGB", (len(ids) * cw, 4 * 272 + 40), (255, 255, 255))
d = ImageDraw.Draw(S)
d.text((8, 8), "Gameplay scale: native 256 px renders, character about 172 px tall (not resized). Rows: Hitched 0 front, "
               "Hitched 0 three-quarter, Hitched 1 front, Hitched 1 three-quarter.", fill=(20, 20, 20), font=F)
for i, pid in enumerate(ids):
    for j, (h, v) in enumerate(((0, "front"), (0, "threequarter"), (1, "front"), (1, "threequarter"))):
        p = r(f"{pid}_h{h}_game_{v}")
        if not p.exists():
            continue
        im = Image.open(p).convert("RGBA")
        b = Image.new("RGBA", im.size, (236, 238, 240, 255))
        b.alpha_composite(im)
        S.paste(b.crop((28, 0, 228, 256)).convert("RGB"), (i * cw, 40 + j * 272 + 16))
        d.text((i * cw + 4, 40 + j * 272), f"{pid} h{h} {v}", fill=(40, 40, 40), font=F)
S.save(OUT / "gameplay_scale.png")

# ---- failures: front, side and three-quarter ------------------------------------------------------------
rows = []
for pid, h, lab in (("L09", 0, "F1 longyi: L09 knee 60\nHitched 0"), ("L09", 1, "F1 longyi: L09 knee 60\nHitched 1"),
                    ("L06", 0, "F1/F2: L06 walk contact\nHitched 0"), ("L06", 1, "F1/F2: L06 walk contact\nHitched 1"),
                    ("L07", 0, "F1: L07 walk passing\nHitched 0"), ("L08", 0, "F1/F2: L08 opposite contact\nHitched 0")):
    rows.append((lab, [(v, r(f"{pid}_h{h}_full_textured_{v}")) for v in ("front", "side", "threequarter")]
                 + [("longyi back", r(f"{pid}_h{h}_longyi_textured_back")), ("longyi under (clay)", r(f"{pid}_h{h}_longyi_clay_under"))]))
rows.append(("F2 hands in longyi:\nL02 relaxed, Hitched 0", [(v, r(f"L02_h0_full_textured_{v}")) for v in ("front", "side", "threequarter")]
             + [("longyi back", r("L02_h0_longyi_textured_back")), ("longyi 3/4 (clay)", r("L02_h0_longyi_clay_threequarter"))]))
sheet(rows, OUT / "failures.png", "Stage 7B failures: front, side and three-quarter (and the longyi from behind and below)", cell=250)
print("STAGE7B_SHEETS", OUT, diff)
