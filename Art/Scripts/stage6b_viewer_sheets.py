"""Stage 6B: sheets of the GLB viewer screenshots (three.js r170 GLTFLoader, Neutral tone mapping, room
environment; the file's own samplers, mipmaps and alpha modes). Isolated.

    uv run --no-project --python 3.12 --with pillow python Art/Scripts/stage6b_viewer_sheets.py

Reads Art/Blockout/stage6b/viewer_shots/t6_*.png (Stage 6), t6b_*.png (6B), t6t_*.png (6B sideburn trim);
the page that took them is viewer_shots/three_viewer.html (served locally; views listed in report.md).
Writes viewer_closeups.png, viewer_face_distance.png and viewer_ears.png in Art/Blockout/stage6b.
"""
from pathlib import Path

from PIL import Image, ImageDraw

O = Path(__file__).resolve().parents[2] / "Art" / "Blockout" / "stage6b"
V = O / "viewer_shots"
BG = (154, 154, 160)


def im(name: str) -> Image.Image:
    a = Image.open(V / f"{name}.png").convert("RGBA")
    return Image.alpha_composite(Image.new("RGBA", a.size, BG + (255,)), a).convert("RGB")


def grid(rows: list, labels: list, cols: list, out: str, h: int) -> None:
    cells = [[c.resize((round(c.width * h / c.height), h), Image.LANCZOS) for c in r] for r in rows]
    w = max(c.width for r in cells for c in r)
    S = Image.new("RGB", (140 + len(cols) * (w + 6), 22 + len(rows) * (h + 6)), (120, 120, 126))
    d = ImageDraw.Draw(S)
    for i, c in enumerate(cols):
        d.text((140 + i * (w + 6) + 4, 5), c, fill=(10, 10, 10))
    for j, r in enumerate(cells):
        d.text((6, 22 + j * (h + 6) + h // 2), labels[j], fill=(10, 10, 10))
        for i, c in enumerate(r):
            S.paste(c, (140 + i * (w + 6), 22 + j * (h + 6)))
    S.save(O / out)
    print("wrote", O / out, S.size)


CL = ["collar_front", "collar_back", "shoulder", "waist_front", "waist_side", "waist_back", "knot_side", "hands", "feet"]
grid([[im(f"t6_{v}") for v in CL], [im(f"t6b_{v}") for v in CL]], ["Stage 6", "6B"], CL, "viewer_closeups.png", 300)

# smile at distance: the face region of the d5 / d8 / d12 shots, actual pixels then 4x nearest
rows, labels = [], []
for tag, pre in (("Stage 6", "t6_"), ("6B", "t6b_")):
    r = []
    for d in ("d5", "d8", "d12"):
        a = im(pre + d)
        # face box from the figure's silhouette: the face spans ~17-33% of the height from the top of the hair
        x0, y0, x1, y1 = Image.open(V / f"{pre}{d}.png").getchannel("A").getbbox()
        hgt = y1 - y0
        cx, cy, half = (x0 + x1) // 2, y0 + round(0.25 * hgt), max(4, round(0.09 * hgt))
        r.append(a.crop((cx - half, cy - half, cx + half, cy + half)).resize((360, 360), Image.NEAREST))
    rows.append(r)
    labels.append(tag)
grid(rows, labels, ["5 m: figure 417 px tall", "8 m: 259 px", "12 m: 172 px (gameplay scale)"],
     "viewer_face_distance.png", 300)

E = ["ear_L", "ear_R", "ears_front"]
grid([[im(f"t6_{v}") for v in E], [im(f"t6b_{v}") for v in E], [im(f"t6t_{v}") for v in E]],
     ["Stage 6", "6B", "6B sideburn trim"], E, "viewer_ears.png", 300)
