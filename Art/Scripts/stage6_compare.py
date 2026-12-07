"""Stage 6 review sheets. Isolated.

    uv run --no-project --python 3.12 --with numpy --with pillow python Art/Scripts/stage6_compare.py

Before = stage5/student_stage5.glb (approved Stage 5: generated TRELLIS body); after = stage6/student_stage6.glb.
Reads the renders made by stage6_render.py (stage6/views_before/<preset>, stage6/views_after/<preset>) and
feasibility_render.py (stage6/renders, stage6/renders_textured; stage5's for before). Writes in stage6:
  compare_full.png       front, side, back, three-quarter: textured, clay, wireframe, before and after
  joints_topology.png    shoulder, elbow, wrist/hand, hip and knee close-ups (clay and wireframe; the hip and
                         knee rows hide the longyi)
  longyi_topology.png    longyi, knot and waistband views, before and after (textured, clay, wireframe)
  neck_feet_ears.png     neck seam, flip-flops and feet, ears: before and after
  gameplay_scale.png     ~160 px actual pixels and 3x, before and after
  uv_layout.png          the shared atlas with every UV edge drawn
"""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
B = ROOT / "Art" / "Blockout"
O = B / "stage6"
VB, VA = O / "views_before", O / "views_after"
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


def views(root: Path, preset: str, mode: str, names: list) -> list:
    return [root / preset / f"{mode}_{n}.png" for n in names]


FULL = ["front", "left", "back", "threequarter"]
sheet([(f"{tag} - {mode}", views(root, "full", mode, FULL))
       for mode in ("textured", "clay", "wire") for tag, root in (("Before (Stage 5)", VB), ("After (Stage 6)", VA))],
      ["front", "side (his left)", "back", "three-quarter"], O / "compare_full.png", 360)

J = [("shoulder", ["shoulder_front", "shoulder_side", "shoulder_under"]),
     ("elbow", ["elbow_front", "elbow_back"]),
     ("hand", ["hand_front", "hand_out", "hand_in", "hand_back"]),
     ("hip", ["hip_front", "hip_side", "hip_low"]),
     ("knee", ["knee_front", "knee_side"])]
rows = []
for preset, names in J:
    pad = names + [None] * (4 - len(names))
    rows.append((f"{preset}: before, clay" + (" (longyi is part of the old body)" if preset in ("hip", "knee") else ""),
                 [VB / preset / f"clay_{n}.png" if n else None for n in pad]))
    rows.append((f"{preset}: after, clay" + (" (longyi hidden)" if preset in ("hip", "knee") else ""),
                 [VA / preset / f"clay_{n}.png" if n else None for n in pad]))
    rows.append((f"{preset}: after, wireframe (quads rejoined)",
                 [VA / preset / f"wire_{n}.png" if n else None for n in pad]))
sheet(rows, ["view 1", "view 2", "view 3", "view 4"], O / "joints_topology.png", 300)

LY = ["longyi_front", "longyi_threequarter", "longyi_side", "longyi_back", "longyi_under"]
sheet([(f"{tag} - {mode}", views(root, "longyi", mode, LY))
       for mode in ("textured", "clay", "wire") for tag, root in (("Before", VB), ("After", VA))],
      ["front", "three-quarter", "side", "back", "from below"], O / "longyi_topology.png", 300)

rows = []
for preset, names in (("neck", ["neck_front", "neck_threequarter", "neck_low"]), ("feet", ["feet_front", "feet_side"]),
                      ("ears", ["ear_side", "ear_back", "ear_front"])):
    pad = names + [None] * (3 - len(names))
    for mode in ("textured", "clay"):
        for tag, root in (("before", VB), ("after", VA)):
            rows.append((f"{preset}: {tag}, {mode}", [root / preset / f"{mode}_{n}.png" if n else None for n in pad]))
sheet(rows, ["view 1", "view 2", "view 3"], O / "neck_feet_ears.png", 300)

small = []
for d, label in ((B / "stage5" / "renders_textured", "Before"), (O / "renders_textured", "After")):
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
atlas = Image.open(O / "student_stage6_atlas_warm_a.png").convert("RGB")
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
