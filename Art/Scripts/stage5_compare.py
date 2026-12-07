"""Stage 5 sheets. Isolated.

    uv run --no-project --python 3.12 --with pillow python Art/Scripts/stage5_compare.py

Before = the approved 4A head with the approved 4D 15k hair (stage4d/student_hair_15k.glb);
after = stage5/student_stage5.glb. Writes in stage5:
  compare_head.png      reference, before and after; clay and textured; front, side, back, three-quarter
  closeups_compare.png  face/jaw/neck close-ups with the exported normals (textured, clay, wireframe)
  gameplay_scale.png    ~160 px actual pixels and 3x, before and after
"""
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
B = ROOT / "Art" / "Blockout"
O = B / "stage5"
REF = ROOT / "Art" / "Reference" / "schoolboy_gen"
BG = (150, 150, 156)
PAD, LABEL = 14, 26


def load(p: Path, h: int, crop_box=None, alpha_crop=False) -> Image.Image:
    im = Image.open(p).convert("RGBA")
    if crop_box:
        im = im.crop(crop_box)
    if alpha_crop:
        a = im.split()[3].point(lambda v: 255 if v > 128 else 0)
        im.putalpha(a)
        im = im.crop(a.getbbox())
    return im.resize((max(1, round(im.width * h / im.height)), h), Image.LANCZOS)


def sheet(rows, cols, out: Path, h: int) -> None:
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


H = 250
hv = ["head_front", "head_left", "head_back", "head_threequarter"]
row = lambda d: [[load(d / f"{v}.png", H)] for v in hv]  # noqa: E731
back_ref = Image.open(REF / "from_sheet" / "back.png")
ref_row = [[load(REF / "from_sheet" / "head_front.png", H, alpha_crop=True), load(REF / "front.png", H, (180, 0, 850, 620))],
           [load(REF / "from_sheet" / "head_side.png", H, alpha_crop=True)],
           [load(REF / "from_sheet" / "back.png", H, (0, 0, back_ref.width, int(back_ref.height * 0.42)))], []]
D4 = B / "stage4d"
sheet([("Reference (sheet heads | front.png)", ref_row),
       ("Before: approved 4A head + 4D 15k hair - clay", row(D4 / "renders_15k")),
       ("After: Stage 5 refined head + the same 4D 15k hair - clay", row(O / "renders")),
       ("Before - textured", row(D4 / "renders_15k_textured")),
       ("After - textured", row(O / "renders_textured"))],
      ["front", "side (his left)", "back", "three-quarter"], O / "compare_head.png", H)

H2 = 300
views = ["front", "threequarter", "left", "jaw_low"]
rows = []
for mode, what in (("textured", "textured"), ("clay", "clay, exported normals, overlay hidden"), ("wire", "wireframe")):
    for tag, d in (("Before", O / "closeups_before"), ("After", O / "closeups_after")):
        rows.append((f"{tag} - {what}", [[load(d / f"{mode}_{v}.png", H2)] for v in views]))
sheet(rows, ["front", "three-quarter", "side (his left)", "low three-quarter (jaw and neck)"], O / "closeups_compare.png", H2)

small = []
for d, label in ((D4 / "renders_15k_textured", "Before"), (O / "renders_textured", "After")):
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
