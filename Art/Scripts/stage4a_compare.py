"""Stage 4A sheets: reference vs original TRELLIS.2 vs stage 3 vs reconstructed head. Isolated.

    uv run --no-project --python 3.12 --with pillow python Art/Scripts/stage4a_compare.py
Reads Art/Blockout/stage4a/renders_{trellis,stage3,new}[_textured]/ (feasibility_render.py output)
and writes compare_head.png and gameplay_scale.png there.
"""
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / "Art" / "Reference" / "schoolboy_gen"
O = ROOT / "Art" / "Blockout" / "stage4a"
BG = (150, 150, 156)
H, PAD, LABEL = 330, 16, 28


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


hv = ["head_front", "head_left", "head_back", "head_threequarter"]
row = lambda d: [[load(O / d / f"{v}.png", H)] for v in hv]  # noqa: E731
back_ref = Image.open(REF / "from_sheet" / "back.png")
ref_row = [[load(REF / "from_sheet" / "head_front.png", H, alpha_crop=True), load(REF / "front.png", H, (180, 0, 850, 620))],
           [load(REF / "from_sheet" / "head_side.png", H, alpha_crop=True)],
           [load(REF / "from_sheet" / "back.png", H, (0, 0, back_ref.width, int(back_ref.height * 0.42)))],
           []]
sheet([("Reference (sheet heads | front.png)", ref_row),
       ("TRELLIS.2 original - clay", row("renders_trellis")),
       ("Stage 3 - clay (not approved)", row("renders_stage3")),
       ("Stage 4A reconstructed head - clay", row("renders_new")),
       ("TRELLIS.2 original - textured", row("renders_trellis_textured")),
       ("Stage 3 - textured (not approved)", row("renders_stage3_textured")),
       ("Stage 4A reconstructed head - textured (face = 4x4 atlas cell 0 overlay)", row("renders_new_textured"))],
      ["front", "side (his left)", "back", "three-quarter"], O / "compare_head.png")

# gameplay scale: native ~160 px renders, then the same pixels enlarged 3x (nearest) for reading
small = []
for d, label in (("renders_trellis_textured", "TRELLIS.2"), ("renders_stage3_textured", "Stage 3"),
                 ("renders_new_textured", "Stage 4A")):
    for v in ("small_front", "small_threequarter"):
        small.append((f"{label} {v[6:]}", Image.open(O / d / f"{v}.png").convert("RGBA")))
w0, h0 = small[0][1].size
img = Image.new("RGB", (len(small) * (w0 * 3 + 20) + 20, h0 * 4 + 90), BG)
d = ImageDraw.Draw(img)
for i, (label, im) in enumerate(small):
    x = 20 + i * (w0 * 3 + 20)
    d.text((x, 6), label, fill=(15, 15, 15))
    img.paste(im, (x + w0, 24), im)                                    # actual size
    big = im.resize((w0 * 3, h0 * 3), Image.NEAREST)
    img.paste(big, (x, h0 + 50), big)                                   # 3x for reading
d.text((20, h0 + 30), "top: actual pixels (character ~160 px tall); below: the same pixels at 3x", fill=(15, 15, 15))
img.save(O / "gameplay_scale.png")
print("wrote", O / "gameplay_scale.png", img.size)
