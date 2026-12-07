"""Stage 4D sheets. Isolated.

    uv run --no-project --python 3.12 --with pillow python Art/Scripts/stage4d_compare.py <chosen tag, e.g. 10k>

Reads feasibility_render.py output: stage4a/renders_new[_textured], stage4c/renders[_textured] and
stage4d/renders_<tag>[_textured] for the displaced/culled full-res hair and the 6k/10k/15k candidates.
Writes in stage4d:
  candidates.png      4A vs the three candidates, clay and textured, four views
  compare_hair.png    reference, 4A, 4C and the chosen 4D candidate, clay and textured
  fringe_closeup.png  the fringe and temple at 2x, clay: 4A vs the candidates (lock crispness)
  gameplay_scale.png  ~160 px actual pixels and 3x: 4A, 4C and the three candidates
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / "Art" / "Reference" / "schoolboy_gen"
B = ROOT / "Art" / "Blockout"
O = B / "stage4d"
CHOSEN = sys.argv[1] if len(sys.argv) > 1 else "10k"
TAGS = ("6k", "10k", "15k")
BG = (150, 150, 156)
H, PAD, LABEL = 250, 14, 26
hv = ["head_front", "head_left", "head_back", "head_threequarter"]
COLS = ["front", "side (his left)", "back", "three-quarter"]


def load(p: Path, h: int, crop_box=None, alpha_crop=False) -> Image.Image:
    im = Image.open(p).convert("RGBA")
    if crop_box:
        im = im.crop(crop_box)
    if alpha_crop:
        a = im.split()[3].point(lambda v: 255 if v > 128 else 0)
        im.putalpha(a)
        im = im.crop(a.getbbox())
    return im.resize((max(1, round(im.width * h / im.height)), h), Image.LANCZOS)


def sheet(rows, cols, out: Path, h: int = H) -> None:
    widths = [max(sum(i.width for i in r[1][c]) + PAD * (len(r[1][c]) + 1) for r in rows) for c in range(len(cols))]
    W = sum(widths)
    rh = h + LABEL + PAD
    img = Image.new("RGB", (W, LABEL + rh * len(rows)), BG)
    d = ImageDraw.Draw(img)
    x = 0
    for c, name in enumerate(cols):
        d.text((x + 8, 8), name.upper(), fill=(15, 15, 15))
        x += widths[c]
    for ri, (label, cells) in enumerate(rows):
        y0 = LABEL + ri * rh
        d.line((0, y0, W, y0), fill=(110, 110, 116), width=2)
        d.text((8, y0 + 7), label, fill=(15, 15, 15))
        x = 0
        for c in range(len(cols)):
            ims = cells[c]
            tot = sum(i.width for i in ims) + PAD * (len(ims) - 1)
            cx = x + (widths[c] - tot) // 2
            for im in ims:
                img.paste(im, (cx, y0 + LABEL), im)
                cx += im.width + PAD
            x += widths[c]
    img.save(out)
    print("wrote", out, img.size)


def row(d: Path):
    return [[load(d / f"{v}.png", H)] for v in hv]


A, A_T = B / "stage4a" / "renders_new", B / "stage4a" / "renders_new_textured"
C4, C4_T = B / "stage4c" / "renders", B / "stage4c" / "renders_textured"
D = {t: (O / f"renders_{t}", O / f"renders_{t}_textured") for t in TAGS}
stats = __import__("json").loads((O / "stats_decimate.json").read_text(encoding="utf-8"))
tri = {t: stats[t]["hair_plus_cowlick_triangles"] for t in TAGS}

rows = [("Stage 4A (approved, TRELLIS hair 117,181 tris) - clay", row(A))]
rows += [(f"Stage 4D {t} ({tri[t]:,} tris incl. cowlick) - clay", row(D[t][0])) for t in TAGS]
rows += [("Stage 4A - textured", row(A_T))]
rows += [(f"Stage 4D {t} - textured (original 4A hair texture, UVs carried through)", row(D[t][1])) for t in TAGS]
sheet(rows, COLS, O / "candidates.png")

back_ref = Image.open(REF / "from_sheet" / "back.png")
ref_row = [[load(REF / "from_sheet" / "head_front.png", H, alpha_crop=True), load(REF / "front.png", H, (180, 0, 850, 620))],
           [load(REF / "from_sheet" / "head_side.png", H, alpha_crop=True)],
           [load(REF / "from_sheet" / "back.png", H, (0, 0, back_ref.width, int(back_ref.height * 0.42)))],
           []]
sheet([("Reference (sheet heads | front.png)", ref_row),
       ("Stage 4A (approved) - clay", row(A)),
       ("Stage 4C (fallback: simplified front + volume-first back, 5,506 tris) - clay", row(C4)),
       (f"Stage 4D {CHOSEN} (chosen, {tri[CHOSEN]:,} tris) - clay", row(D[CHOSEN][0])),
       ("Stage 4A - textured", row(A_T)),
       ("Stage 4C - textured", row(C4_T)),
       (f"Stage 4D {CHOSEN} - textured", row(D[CHOSEN][1]))],
      COLS, O / "compare_hair.png")

# fringe close-up: top 55% of the 800 px head renders, front and three-quarter, clay
crop = (120, 40, 680, 480)
fr = [("Stage 4A", A)] + [(f"4D {t}", D[t][0]) for t in TAGS]
cells = []
for v in ("head_front", "head_threequarter"):
    cells.append([load(d / f"{v}.png", 330, crop) for _, d in fr])
img = Image.new("RGB", (sum(i.width for i in cells[0]) + PAD * 5, 2 * (330 + LABEL) + 10), BG)
dr = ImageDraw.Draw(img)
for r, ims in enumerate(cells):
    x = PAD
    for (label, _), im in zip(fr, ims):
        dr.text((x, r * (330 + LABEL) + 6), label, fill=(15, 15, 15))
        img.paste(im, (x, r * (330 + LABEL) + LABEL), im)
        x += im.width + PAD
img.save(O / "fringe_closeup.png")
print("wrote", O / "fringe_closeup.png", img.size)

# gameplay scale
small = []
for d, label in ((A_T, "4A"), (C4_T, "4C"), *((D[t][1], f"4D {t}") for t in TAGS)):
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
