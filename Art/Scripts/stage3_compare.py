"""Before/after sheets for the stage 3 cleanup pass. Isolated from production.

    uv run --no-project --python 3.12 --with pillow python Art/Scripts/stage3_compare.py
Reads the renders in Art/Blockout/stage3/renders_* (made by feasibility_render.py) and writes
compare_body.png, compare_head.png and labels.png next to them. Figures are scaled to equal
height, so the body sheet compares proportions, not absolute size.
"""
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / "Art" / "Reference" / "schoolboy_gen"
S = ROOT / "Art" / "Blockout" / "stage3"
BG = (150, 150, 156)
PAD, LABEL = 20, 30


def fit(path: Path, h: int, crop: bool = True) -> Image.Image:
    im = Image.open(path).convert("RGBA")
    a = im.split()[3].point(lambda v: 255 if v > 128 else 0)
    im.putalpha(a)
    if crop:
        im = im.crop(a.getbbox())
    return im.resize((max(1, round(im.width * h / im.height)), h), Image.LANCZOS)


def sheet(rows: list[tuple[str, list[list[Path]]]], cols: list[str], h: int, out: Path, crop: bool = True) -> None:
    cells = [[[fit(p, h, crop) for p in c] for c in r[1]] for r in rows]
    col_w = [max(sum(i.width for i in cells[ri][ci]) + PAD * (len(cells[ri][ci]) + 1) for ri in range(len(rows)))
             for ci in range(len(cols))]
    W, row_h = sum(col_w), h + LABEL + PAD
    img = Image.new("RGB", (W, LABEL + row_h * len(rows)), BG)
    d = ImageDraw.Draw(img)
    x = 0
    for ci, c in enumerate(cols):
        d.text((x + 10, 10), c.upper(), fill=(15, 15, 15))
        x += col_w[ci]
    for ri, (label, _) in enumerate(rows):
        y0 = LABEL + ri * row_h
        d.line((0, y0, W, y0), fill=(110, 110, 116), width=2)
        d.text((10, y0 + 8), label, fill=(15, 15, 15))
        x = 0
        for ci in range(len(cols)):
            ims = cells[ri][ci]
            total = sum(i.width for i in ims) + PAD * (len(ims) - 1)
            cx = x + (col_w[ci] - total) // 2
            for im in ims:
                img.paste(im, (cx, y0 + LABEL), im)
                cx += im.width + PAD
            x += col_w[ci]
    img.save(out)
    print("wrote", out, img.size)


views = ["front", "left", "back", "threequarter"]
r = lambda d: [[S / d / f"{v}.png"] for v in views]  # noqa: E731
sheet([("Reference (front: sheet turnaround | front.png, the TRELLIS input)",
        [[REF / "from_sheet" / "front.png", REF / "front.png"], [REF / "from_sheet" / "left.png"],
         [REF / "from_sheet" / "back.png"], []]),
       ("BEFORE  TRELLIS.2 original, clay", r("renders_before")),
       ("AFTER   stage 3 pass, clay", r("renders_after")),
       ("BEFORE  TRELLIS.2 original, its texture", r("renders_before_textured")),
       ("AFTER   stage 3 pass, recoloured texture copy (face painted out for the atlas overlay)", r("renders_after_textured"))],
      views, 470, S / "compare_body.png")
hv = ["head_front", "head_threequarter", "head_left"]
rh = lambda d: [[S / d / f"{v}.png"] for v in hv]  # noqa: E731
sheet([("BEFORE clay", rh("renders_before")), ("AFTER clay", rh("renders_after")),
       ("BEFORE textured", rh("renders_before_textured")), ("AFTER textured", rh("renders_after_textured"))],
      ["head front", "head three-quarter", "head left"], 380, S / "compare_head.png", crop=False)
sheet([("Part labels (study only; mesh not split): hair brown, skin peach, shirt off-white, longyi green, "
        "footwear navy, thanaka cream, eye white, facial paint magenta, unknown red", r("renders_labels"))],
      views, 470, S / "labels.png")
