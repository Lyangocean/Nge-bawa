"""Side-by-side sheet: reference view (top) over the candidate's render (bottom), per view, at equal height.

    uv run --no-project --python 3.12 --with pillow python Art/Scripts/feasibility_compare.py <candidate_dir>
Reads <candidate_dir>/renders/{front,left,back,threequarter}.png and the sheet views in
Art/Reference/schoolboy_gen/from_sheet/. Writes <candidate_dir>/compare.png. Isolated from production.
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
REF = ROOT / "Art" / "Reference" / "schoolboy_gen" / "from_sheet"
cand = Path(sys.argv[1]).resolve()
BG = (140, 140, 146)
H = 700


def fit(im: Image.Image, h: int) -> Image.Image:
    im = im.convert("RGBA")
    box = im.getbbox() if im.mode == "RGBA" else None
    a = im.split()[3]
    bbox = a.point(lambda v: 255 if v > 20 else 0).getbbox() or box
    im = im.crop(bbox)
    return im.resize((max(1, round(im.width * h / im.height)), h), Image.LANCZOS)


def render_fg(path: Path) -> Image.Image:
    return Image.open(path).convert("RGBA")  # renders use a transparent film


cols = []
for view, ref_name in (("front", "front"), ("left", "left"), ("back", "back"), ("threequarter", None)):
    rnd = fit(render_fg(cand / "renders" / f"{view}.png"), H)
    ref = fit(Image.open(REF / f"{ref_name}.png"), H) if ref_name else None
    w = max(rnd.width, ref.width if ref else 0) + 40
    col = Image.new("RGB", (w, 2 * H + 110), BG)
    d = ImageDraw.Draw(col)
    if ref:
        col.paste(ref, ((w - ref.width) // 2, 30), ref)
    else:
        d.text((10, H // 2), "(no reference view)", fill=(30, 30, 30))
    col.paste(rnd, ((w - rnd.width) // 2, H + 80), rnd)
    d.text((10, 8), f"reference: {ref_name or '-'}", fill=(20, 20, 20))
    d.text((10, H + 55), f"candidate: {view}", fill=(20, 20, 20))
    cols.append(col)
sheet = Image.new("RGB", (sum(c.width for c in cols), cols[0].height), BG)
x = 0
for c in cols:
    sheet.paste(c, (x, 0))
    x += c.width
sheet.save(cand / "compare.png")
print("wrote", cand / "compare.png", sheet.size)
