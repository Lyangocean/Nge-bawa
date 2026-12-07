"""Stage 6B review sheets. Isolated.

    uv run --no-project --python 3.12 --with numpy --with pillow python Art/Scripts/stage6b_compare.py

Before = stage6/student_stage6.glb (provisionally approved Stage 6); after = stage6b/student_stage6b.glb.
Reads the renders made by Tools/stage6b_body.sh render (stage6b/views_before/<preset>, views_after/<preset>,
views_trim/ears, renders_textured; stage6's renders_textured for before). Writes in stage6b:
  compare_full.png        front, side, back, three-quarter: textured, clay, wireframe, before and after
  closeups_waist_knot.png waistband (4 views) and longyi knot (3 views): textured, clay, wire, before and after
  closeups_collar.png     collar front/back/shoulder and the shoulder views
  closeups_flap_cuff.png  front flap, longyi sides, hands (palm width) and the rolled cuff
  closeups_face_feet.png  face, toes and feet
  ears_sideburn.png       ears: Stage 6, 6B, 6B with the sideburn-trim variant
  gameplay_scale.png      ~160 px actual pixels and 3x, before and after
  uv_layout.png           the shared atlas with every UV edge drawn
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
B = ROOT / "Art" / "Blockout"
O = B / "stage6b"
VB, VA, VT = O / "views_before", O / "views_after", O / "views_trim"
BG = (150, 150, 156)
PAD, LABEL = 12, 24


def load(p: Path, h: int) -> Image.Image:
    im = Image.open(p).convert("RGBA")
    return im.resize((max(1, round(im.width * h / im.height)), h), Image.LANCZOS)


def sheet(rows: list, cols: list, out: Path, h: int) -> None:
    """rows: (label, [image paths or None per column])"""
    cells = [[load(p, h) if p is not None and Path(p).exists() else None for p in r[1]] for r in rows]
    widths = [max((c[i].width if c[i] else h) for c in cells) + PAD for i in range(len(cols))]
    W = sum(widths) + PAD
    rh = h + LABEL
    img = Image.new("RGB", (W, LABEL + rh * len(rows)), BG)
    d = ImageDraw.Draw(img)
    x = PAD
    for i, name in enumerate(cols):
        d.text((x + 4, 6), name.upper(), fill=(15, 15, 15))
        x += widths[i]
    for ri, (label, _) in enumerate(rows):
        y0 = LABEL + ri * rh
        d.line((0, y0, W, y0), fill=(110, 110, 116), width=2)
        d.text((8, y0 + 5), label, fill=(15, 15, 15))
        x = PAD
        for i, im in enumerate(cells[ri]):
            if im is not None:
                img.paste(im, (x + (widths[i] - PAD - im.width) // 2, y0 + LABEL - 4), im)
            x += widths[i]
    img.save(out)
    print("wrote", out, img.size)


def ba_rows(groups: list, modes: tuple, ncol: int) -> list:
    """groups: (preset, [view names]); before/after rows per mode."""
    rows = []
    for preset, names in groups:
        pad = names + [None] * (ncol - len(names))
        for mode in modes:
            for tag, root in (("Stage 6", VB), ("6B", VA)):
                rows.append((f"{preset}: {tag}, {mode}", [root / preset / f"{mode}_{n}.png" if n else None for n in pad]))
    return rows


FULL = ["front", "left", "back", "threequarter"]
sheet([(f"{tag} - {mode}", [root / "full" / f"{mode}_{n}.png" for n in FULL])
       for mode in ("textured", "clay", "wire") for tag, root in (("Before (Stage 6)", VB), ("After (6B)", VA))],
      ["front", "side (his left)", "back", "three-quarter"], O / "compare_full.png", 360)

sheet(ba_rows([("waist", ["waist_front", "waist_threequarter", "waist_side", "waist_back"]),
               ("knot", ["knot_front", "knot_side", "knot_low"])], ("textured", "clay", "wire"), 4),
      ["view 1", "view 2", "view 3", "view 4"], O / "closeups_waist_knot.png", 300)
sheet(ba_rows([("collar", ["collar_front", "collar_back", "collar_shoulder"]),
               ("shoulder", ["shoulder_front", "shoulder_side", "shoulder_under"])], ("textured", "clay", "wire"), 3),
      ["view 1", "view 2", "view 3"], O / "closeups_collar.png", 300)
sheet(ba_rows([("flap", ["flap_front", "flap_right"]),
               ("hand", ["hand_front", "hand_out", "hand_in", "hand_back"])], ("textured", "clay", "wire"), 4),
      ["view 1", "view 2", "view 3", "view 4"], O / "closeups_flap_cuff.png", 300)
sheet(ba_rows([("face", ["face_front", "face_threequarter"]), ("toes", ["toes_top", "toes_front"]),
               ("feet", ["feet_front", "feet_side"])], ("textured", "clay"), 2),
      ["view 1", "view 2"], O / "closeups_face_feet.png", 340)

rows = []
for mode in ("textured", "clay"):
    for tag, root in (("Stage 6", VB), ("6B", VA), ("6B sideburn trim (separate GLB)", VT)):
        rows.append((f"ears: {tag}, {mode}", [root / "ears" / f"{mode}_{n}.png" for n in ("ear_side", "ear_back", "ear_front")]))
sheet(rows, ["side", "back", "front"], O / "ears_sideburn.png", 300)

small = []
for d, label in ((B / "stage6" / "renders_textured", "Stage 6"), (O / "renders_textured", "6B")):
    for v in ("small_front", "small_threequarter"):
        small.append((f"{label} {v[6:]}", Image.open(d / f"{v}.png").convert("RGBA")))
w0, h0 = small[0][1].size
k = 3
img = Image.new("RGB", (len(small) * (w0 * k + 12) + 12, h0 * (k + 1) + 90), BG)
dr = ImageDraw.Draw(img)
for i, (label, im) in enumerate(small):
    x = 12 + i * (w0 * k + 12)
    dr.text((x, 6), label, fill=(15, 15, 15))
    img.paste(im, (x + w0, 24), im)
    big = im.resize((w0 * k, h0 * k), Image.NEAREST)
    img.paste(big, (x, h0 + 50), big)
dr.text((12, h0 + 30), "top: actual pixels (character ~160 px tall); below: the same pixels at 3x", fill=(15, 15, 15))
img.save(O / "gameplay_scale.png")
print("wrote", O / "gameplay_scale.png", img.size)

# UV layout: atlas with the polygon edges of every object
atlas = Image.open(O / "student_stage6b_atlas_warm_a.png").convert("RGB")
S = atlas.width
lp = np.load(O / "lowpoly.npz")
uvd = np.load(O / "bake" / "uv.npz")
d = ImageDraw.Draw(atlas)
for name, colr in (("Student_Body", (20, 20, 200)), ("Student_Longyi", (200, 20, 20)), ("Student_FlipFlops", (240, 200, 0))):
    uv = uvd[f"{name}_uv"]
    k0 = 0
    for c in lp[f"{name}_counts"]:
        pts = [(float(u * S), float((1 - v) * S)) for u, v in uv[k0:k0 + c]]
        d.line(pts + [pts[0]], fill=colr, width=1)
        k0 += c
atlas.resize((1024, 1024), Image.LANCZOS).save(O / "uv_layout.png")
print("wrote", O / "uv_layout.png")
