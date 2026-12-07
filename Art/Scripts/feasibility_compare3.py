"""Three-way sheet: reference vs Hunyuan3D-2mv vs TRELLIS.2, four views, equal figure height.

    uv run --no-project --python 3.12 --with pillow python Art/Scripts/feasibility_compare3.py
Rows: reference (sheet turnaround = Hunyuan input; front.png = TRELLIS input, front column only),
Hunyuan clay, TRELLIS clay, TRELLIS textured. Writes Art/Blockout/feasibility/compare_3way.png.
Every figure is scaled to the same height, so proportion differences inherited from the two
different inputs stay visible rather than hidden. Isolated from production.
"""
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / "Art" / "Reference" / "schoolboy_gen"
FEAS = ROOT / "Art" / "Blockout" / "feasibility"
BG = (150, 150, 156)
H = 560
PAD = 24
LABEL = 34
VIEWS = ("front", "left", "back", "threequarter")


def fit(path: Path, h: int = H) -> Image.Image:
    im = Image.open(path).convert("RGBA")
    a = im.split()[3].point(lambda v: 255 if v > 128 else 0)  # drop soft halos in the reference PNGs
    im.putalpha(a)
    im = im.crop(a.getbbox())
    return im.resize((max(1, round(im.width * h / im.height)), h), Image.LANCZOS)


rows: list[tuple[str, dict[str, list[Image.Image]]]] = [
    ("Reference  (front col: sheet front = Hunyuan input | front.png = TRELLIS input)",
     {"front": [fit(REF / "from_sheet" / "front.png"), fit(REF / "front.png")],
      "left": [fit(REF / "from_sheet" / "left.png")], "back": [fit(REF / "from_sheet" / "back.png")],
      "threequarter": []}),
    ("Hunyuan3D-2mv  (clay, shape only; 4 sheet views in)",
     {v: [fit(FEAS / "hunyuan2mv" / "renders" / f"{v}.png")] for v in VIEWS}),
    ("TRELLIS.2  (clay; front.png only in)",
     {v: [fit(FEAS / "trellis2" / "renders" / f"{v}.png")] for v in VIEWS}),
    ("TRELLIS.2  (textured, its own 2048 px texture)",
     {v: [fit(FEAS / "trellis2" / "renders_textured" / f"{v}.png")] for v in VIEWS}),
]

col_w = {v: max(sum(i.width for i in r[1][v]) + PAD * (len(r[1][v]) + 1) for r in rows) for v in VIEWS}
W = sum(col_w.values())
row_h = H + LABEL + PAD
sheet = Image.new("RGB", (W, LABEL + row_h * len(rows)), BG)
d = ImageDraw.Draw(sheet)
x = 0
for v in VIEWS:
    d.text((x + 10, 10), v.upper(), fill=(15, 15, 15))
    x += col_w[v]
for ri, (label, cells) in enumerate(rows):
    y0 = LABEL + ri * row_h
    d.line((0, y0, W, y0), fill=(110, 110, 116), width=2)
    d.text((10, y0 + 8), label, fill=(15, 15, 15))
    x = 0
    for v in VIEWS:
        ims = cells[v]
        total = sum(i.width for i in ims) + PAD * (len(ims) - 1)
        cx = x + (col_w[v] - total) // 2
        for im in ims:
            sheet.paste(im, (cx, y0 + LABEL), im)
            cx += im.width + PAD
        if not ims:
            d.text((x + 10, y0 + LABEL + H // 2), "(no reference view)", fill=(30, 30, 30))
        x += col_w[v]
out = FEAS / "compare_3way.png"
sheet.save(out)
print("wrote", out, sheet.size)
