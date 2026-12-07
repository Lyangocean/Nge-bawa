"""Stage 7B-F1 attempt 1: before (Stage 7A weights) / after (candidate weights) sheets and the pass/fail matrix.

    uv run --no-project --python 3.12 --with numpy --with pillow python Art/Scripts/stage7b_f1_sheets.py \
        <stage7b_scratch> <f1_pre_scratch> <f1_cand_scratch> <wmaps_7a> <wmaps_cand>

Before images for L01-L11 come from the Stage 7B run (same renderer, same poses); before images for the sweeps were
rendered from the Stage 7B test file (Stage 7A weights). Writes Art/Blockout/stage7b_f1/*.png and matrix.json / matrix.md.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

S7B, PRE, CAND, WM0, WM1 = (Path(a) for a in sys.argv[1:6])
ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "Art" / "Blockout" / "stage7b_f1"
sys.path.insert(0, str(ROOT / "Art" / "Scripts"))
import stage7b_poses as PZ  # noqa: E402


def font(sz: int):
    for f in ("arial.ttf", "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(f, sz)
        except OSError:
            pass
    return ImageFont.load_default()


F, FB, FT = font(14), font(15), font(21)


def tile(path: Path, cell: int) -> Image.Image:
    base = Image.new("RGB", (cell, cell), (255, 255, 255))
    if path is None or not Path(path).exists():
        ImageDraw.Draw(base).text((8, cell // 2), "(missing)", fill=(200, 0, 0), font=F)
        return base
    im = Image.open(path).convert("RGBA")
    im.thumbnail((cell, cell))
    b = Image.new("RGBA", (cell, cell), (255, 255, 255, 255))
    b.alpha_composite(im, ((cell - im.width) // 2, (cell - im.height) // 2))
    return b.convert("RGB")


def sheet(rows: list, out: Path, title: str, cell: int = 220, note: str = "", lw: int = 230) -> None:
    cols = max(len(r[1]) for r in rows)
    notes = note.split("\n") if note else []
    W, H = lw + cols * cell, 44 + 20 * len(notes) + len(rows) * (cell + 20)
    S = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(S)
    d.text((10, 10), title, fill=(20, 20, 20), font=FT)
    y = 40
    for n in notes:
        d.text((10, y), n, fill=(70, 70, 70), font=F)
        y += 20
    for label, items in rows:
        for k, line in enumerate(label.split("\n")):
            d.text((10, y + cell // 2 - 18 + 18 * k), line, fill=(20, 20, 20), font=FB if k == 0 else F)
        for k, (cap, p) in enumerate(items):
            x = lw + k * cell
            d.text((x + 4, y + 2), cap, fill=(60, 60, 60), font=F)
            S.paste(tile(p, cell), (x, y + 18))
        y += cell + 20
    S.save(out)


def before(pid: str) -> Path:
    return (S7B if pid.startswith("L") else PRE) / "renders"


V3 = ("front", "side", "threequarter")
TESTS = ["L06", "L07", "L08", "L09"]
rows = []
for pid in TESTS:
    for h in (0, 1):
        rows.append((f"{pid} Hitched {h}\n7A weights (before)", [(v, before(pid) / f"{pid}_h{h}_full_textured_{v}.png") for v in V3]
                     + [("longyi back", before(pid) / f"{pid}_h{h}_longyi_textured_back.png"), ("longyi under", before(pid) / f"{pid}_h{h}_longyi_clay_under.png")]))
        rows.append((f"{pid} Hitched {h}\nattempt 1 (after)", [(v, CAND / "renders" / f"{pid}_h{h}_full_textured_{v}.png") for v in V3]
                     + [("longyi back", CAND / "renders" / f"{pid}_h{h}_longyi_textured_back.png"), ("longyi under", CAND / "renders" / f"{pid}_h{h}_longyi_clay_under.png")]))
sheet(rows, OUT / "before_after_tests.png", "Stage 7B-F1 attempt 1: L06-L09 before / after (front, side, three-quarter, longyi back and under)",
      cell=230, note="Skin patches from the HANDS (F2, not addressed) remain in the walk poses; F1 is the leg through the cloth.")
rows = []
for pid in TESTS:
    for h in (0, 1):
        rows.append((f"{pid} Hitched {h}", [(f"before {v}", before(pid) / f"{pid}_h{h}_longyi_{m}_{v}.png") for m, v in (("textured", "side"), ("clay", "threequarter"))]
                     + [(f"after {v}", CAND / "renders" / f"{pid}_h{h}_longyi_{m}_{v}.png") for m, v in (("textured", "side"), ("clay", "threequarter"))]
                     + [("after wire side", CAND / "renders" / f"{pid}_h{h}_longyi_wire_side.png")]))
sheet(rows, OUT / "longyi_before_after.png", "Stage 7B-F1: longyi close views, before / after (Hitched 0 and 1)", cell=230)

sweeps = [p["id"] for p in PZ.POSES if p["tier"] in ("sweep", "f1sweep") and p["legs"]]
for h in (0, 1):
    rows = [(f"{pid}\n{next(p['name'] for p in PZ.POSES if p['id'] == pid).replace('F1 sweep: ', '').replace('Sweep: ', '')[:30]}",
             [(f"before {v[:5]}", PRE / "renders" / f"{pid}_h{h}_full_textured_{v}.png") for v in V3]
             + [(f"after {v[:5]}", CAND / "renders" / f"{pid}_h{h}_full_textured_{v}.png") for v in V3]) for pid in sweeps]
    sheet(rows, OUT / f"sweeps_before_after_h{h}.png", f"Stage 7B-F1 intermediate sweeps, Hitched {h}: before / after (arms in the rest A-pose)",
          cell=170, lw=250)

# gameplay scale, native pixels
ids = TESTS + [f"W{k}" for k in range(8)]
cw = 200
Sg = Image.new("RGB", (len(ids) * cw, 40 + 8 * 272), (255, 255, 255))
d = ImageDraw.Draw(Sg)
d.text((8, 8), "Gameplay scale (native 256 px, character ~172 px): rows = before/after x front/three-quarter, Hitched 0 then Hitched 1",
       fill=(20, 20, 20), font=F)
row = 0
for h in (0, 1):
    for lab, base in (("before", None), ("after", CAND / "renders")):
        for v in ("front", "threequarter"):
            for i, pid in enumerate(ids):
                bdir = before(pid) if base is None else base
                p = bdir / f"{pid}_h{h}_game_{v}.png"
                if p.exists():
                    im = Image.open(p).convert("RGBA")
                    b = Image.new("RGBA", im.size, (236, 238, 240, 255))
                    b.alpha_composite(im)
                    Sg.paste(b.crop((28, 0, 228, 256)).convert("RGB"), (i * cw, 40 + row * 272 + 16))
                d.text((i * cw + 4, 40 + row * 272), f"{pid} h{h} {lab} {v[:5]}", fill=(40, 40, 40), font=F)
            row += 1
Sg.save(OUT / "gameplay_before_after.png")

# weights
rows = []
for tag in ("longyi_hips", "longyi_thigh_L", "longyi_shin_L", "longyi_cat"):
    for lab, wd in (("7A", WM0), ("attempt 1", WM1)):
        rows.append((f"{tag.replace('longyi_', '')}\n{lab}", [(v, wd / f"w_{tag}_{v}.png") for v in ("front", "left", "back")]))
sheet(rows, OUT / "weights_longyi_before_after.png", "Stage 7B-F1: longyi weights, Stage 7A against attempt 1 (heat: blue 0, green 0.5, red 1)",
      cell=230, note="shin.L is new on the longyi. Categorical row: each bone in its 7A weight-sheet colour. Waist and knot (rest height >= 0.50 m) are the 7A weights.")

# regression contact sheet (low-stress poses that passed in 7B)
rows = [(f"{pid}", [(f"before {v[:5]}", S7B / "renders" / f"{pid}_h0_full_textured_{v}.png") for v in ("front", "side")]
         + [(f"after {v[:5]}", CAND / "renders" / f"{pid}_h0_full_textured_{v}.png") for v in ("front", "side")])
        for pid in ("L01", "L02", "L03", "L04a", "L04b", "L04c", "L04d", "L05", "L10", "L11")]
sheet(rows, OUT / "regression_lowstress.png", "Stage 7B-F1: low-stress poses before / after (regression check)", cell=200)

# ---- pass/fail matrix -------------------------------------------------------------------------------------
def load(p: Path) -> dict:
    return json.loads(p.read_text()) if p.exists() else {}


m0 = {**load(PRE / "measure_low.json"), **load(PRE / "measure_sweep.json"), **load(PRE / "measure_f1sweep.json")}
m1 = {**load(CAND / "measure_low.json"), **load(CAND / "measure_sweep.json"), **load(CAND / "measure_f1sweep.json")}
order = [p["id"] for p in PZ.POSES if p["tier"] in ("low", "sweep", "f1sweep") and (p["legs"] or p["tier"] == "low")]
mat = {}
for pid in order:
    for h in (0, 1):
        k = f"{pid}_h{h}"
        if k not in m1:
            continue

        def row(m: dict) -> dict:
            lp, st, it = m["longyi_penetration"], m["stretch"], m["intersections"]
            return {"legs_through_mm": round(lp["legs_through_cloth_max_depth_mm"], 1), "legs_through_over2mm": lp["legs_through_cloth_over_2mm"],
                    "cloth_inside_mm": round(lp["cloth_inside_body_max_depth_mm"], 1), "cloth_inside_over2mm": lp["cloth_inside_body_over_2mm"],
                    "legs_through_cm2": round(lp["legs_through_area_cm2"], 1), "cloth_inside_cm2": round(lp["cloth_inside_area_cm2"], 1),
                    "over2mm_cm2": round(lp["legs_through_over_2mm_area_cm2"] + lp["cloth_inside_over_2mm_area_cm2"], 1),
                    "hem_stretch": round(st["longyi_hem_rows"]["max"], 2), "longyi_stretch": round(st["Student_Longyi"]["max"], 2),
                    "longyi_self_new": it["longyi_self"]["new"], "waist_knot_mm": round(m["waist_knot_rigid_offset_mm"], 4),
                    "body_longyi_new": it["body_longyi"]["new"] + it["longyi_body"]["new"]}
        mat[k] = {"before": row(m0[k]) if k in m0 else None, "after": row(m1[k])}
(OUT / "matrix.json").write_text(json.dumps(mat, indent=1))
print("STAGE7B_F1_SHEETS", len(mat))
