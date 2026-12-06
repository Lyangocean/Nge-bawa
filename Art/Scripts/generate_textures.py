"""Generates crisp painterly 2D PNG textures for the Bully-scale Myanmar open world
plus authentic CoreText-shaped Burmese signage."""

import os
import subprocess
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TEX_DIR = os.path.join(ROOT, "Art", "Textures")
os.makedirs(TEX_DIR, exist_ok=True)


def save_np(name, arr):
    img = Image.fromarray(np.clip(arr * 255.0, 0, 255).astype(np.uint8), mode="RGB")
    path = os.path.join(TEX_DIR, name)
    img.save(path)
    print("Generated texture:", path)


def fbm_grid(h, w, seed=1, scales=(4, 10, 24), weights=(0.55, 0.30, 0.15)):
    """Generates strictly tileable/seamless periodic fbm noise (wrap-padded before bicubic resize)."""
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), dtype=np.float32)
    for sc, wt in zip(scales, weights):
        small = rng.random((sc, sc), dtype=np.float32)
        # Tile 3x3 and crop center so edge interpolation wraps seamlessly!
        tiled = np.tile(small, (3, 3))
        pil_t = Image.fromarray((tiled * 255).astype(np.uint8), mode="L").resize((w * 3, h * 3), Image.Resampling.BICUBIC)
        center = np.asarray(pil_t, dtype=np.float32)[h:2 * h, w:2 * w] / 255.0
        out += center * wt
    return out


def make_brick_colonial(size=512):
    arr = np.zeros((size, size, 3), dtype=np.float32)
    mortar = np.array([0.80, 0.74, 0.63], dtype=np.float32)
    arr[:, :] = mortar
    rng = np.random.default_rng(11)
    rows = 12
    cols = 6
    rh = size // rows
    cw = size // cols
    gap = 4
    n_map = fbm_grid(size, size, seed=7, scales=(6, 16, 40))

    for r in range(rows):
        y0 = r * rh + gap // 2
        y1 = (r + 1) * rh - gap // 2
        offset = (cw // 2) if (r % 2 == 1) else 0
        for c in range(-1, cols + 1):
            x0 = c * cw + offset + gap // 2
            x1 = (c + 1) * cw + offset - gap // 2
            cx0, cx1 = max(0, x0), min(size, x1)
            if cx1 <= cx0:
                continue
            tone = rng.uniform(0.84, 1.12)
            hue_shift = rng.uniform(-0.04, 0.04)
            col = np.array([0.74 * tone + hue_shift, 0.30 * tone, 0.22 * tone - hue_shift * 0.5])
            arr[y0:y1, cx0:cx1] = col

    # Painterly weathering streaks
    for c in range(3):
        arr[:, :, c] *= (0.86 + 0.26 * n_map)
    save_np("brick_colonial.png", arr)


def make_plaster_cream(size=512):
    n = fbm_grid(size, size, seed=22, scales=(4, 12, 32))
    base = np.array([0.96, 0.90, 0.74], dtype=np.float32)
    warm = np.array([0.85, 0.76, 0.58], dtype=np.float32)
    arr = base[None, None, :] * n[:, :, None] + warm[None, None, :] * (1.0 - n[:, :, None])
    save_np("plaster_cream.png", arr)


def make_teak_planks(size=512):
    arr = np.zeros((size, size, 3), dtype=np.float32)
    rng = np.random.default_rng(33)
    planks = 8
    ph = size // planks
    # Horizontal grain streaks
    streak = fbm_grid(size, size, seed=34, scales=(24, 60, 120), weights=(0.4, 0.4, 0.2))
    # Stretch horizontally for woodgrain
    pil_st = Image.fromarray((streak * 255).astype(np.uint8)).resize((size * 2, size // 2), Image.Resampling.BICUBIC)
    grain = np.asarray(pil_st.resize((size, size), Image.Resampling.BILINEAR), dtype=np.float32) / 255.0

    for p in range(planks):
        y0 = p * ph
        y1 = (p + 1) * ph
        shade = rng.uniform(0.82, 1.12)
        col = np.array([0.46 * shade, 0.26 * shade, 0.13 * shade])
        arr[y0:y1, :] = col
        # Seam shadow & plank top highlight
        arr[y0:y0 + 3, :] *= 0.45
        arr[y1 - 2:y1, :] *= 1.15

    for c in range(3):
        arr[:, :, c] *= (0.82 + 0.34 * grain)
    save_np("teak_planks.png", arr)


def make_corrugated_zinc(size=512):
    x = np.linspace(0, 1, size, dtype=np.float32)[None, :]
    wave = np.repeat(0.5 + 0.5 * np.sin(2.0 * np.pi * x * 18.0), size, axis=0)
    n = fbm_grid(size, size, seed=44, scales=(6, 18, 48))
    base = np.array([0.74, 0.27, 0.20], dtype=np.float32)
    dark = np.array([0.44, 0.14, 0.10], dtype=np.float32)
    arr = dark[None, None, :] * (1.0 - wave[:, :, None]) + base[None, None, :] * wave[:, :, None]
    for c in range(3):
        arr[:, :, c] *= (0.86 + 0.25 * n)
    # Horizontal overlap seam
    arr[size // 2 - 2:size // 2 + 2, :] *= 0.65
    save_np("corrugated_zinc.png", arr)


def make_emerald_turf(size=512):
    n = fbm_grid(size, size, seed=55, scales=(6, 20, 64), weights=(0.45, 0.35, 0.20))
    # Subtle alternating mower band
    y = np.linspace(0, 1, size, dtype=np.float32)[:, None]
    band = 0.94 + 0.10 * (np.sin(2.0 * np.pi * y * 4.0) > 0).astype(np.float32)
    c_deep = np.array([0.14, 0.44, 0.16], dtype=np.float32)
    c_lit = np.array([0.32, 0.68, 0.21], dtype=np.float32)
    arr = c_deep[None, None, :] * (1.0 - n[:, :, None]) + c_lit[None, None, :] * n[:, :, None]
    arr *= band[:, :, None]
    save_np("emerald_turf.png", arr)


def make_laterite_track(size=512):
    n = fbm_grid(size, size, seed=66, scales=(8, 28, 72))
    c_dark = np.array([0.52, 0.18, 0.11], dtype=np.float32)
    c_lit = np.array([0.76, 0.32, 0.20], dtype=np.float32)
    arr = c_dark[None, None, :] * (1.0 - n[:, :, None]) + c_lit[None, None, :] * n[:, :, None]
    save_np("laterite_track.png", arr)


def make_courtyard_earth(size=512):
    n = fbm_grid(size, size, seed=77, scales=(6, 22, 64))
    c_dark = np.array([0.52, 0.37, 0.21], dtype=np.float32)
    c_lit = np.array([0.76, 0.58, 0.36], dtype=np.float32)
    arr = c_dark[None, None, :] * (1.0 - n[:, :, None]) + c_lit[None, None, :] * n[:, :, None]
    save_np("courtyard_earth.png", arr)


def make_road_asphalt(size=512):
    n = fbm_grid(size, size, seed=88, scales=(8, 26, 72))
    c_dark = np.array([0.24, 0.23, 0.24], dtype=np.float32)
    c_lit = np.array([0.36, 0.34, 0.34], dtype=np.float32)
    arr = c_dark[None, None, :] * (1.0 - n[:, :, None]) + c_lit[None, None, :] * n[:, :, None]
    save_np("road_asphalt.png", arr)


def make_cobble_walkway(size=512):
    img = Image.new("RGB", (size, size), (145, 134, 118))
    draw = ImageDraw.Draw(img)
    rng = np.random.default_rng(99)
    rows, cols = 8, 6
    rh, cw = size // rows, size // cols
    for r in range(rows):
        off = (cw // 2) if r % 2 else 0
        for c in range(-1, cols + 1):
            x0 = c * cw + off + 4
            y0 = r * rh + 4
            x1 = (c + 1) * cw + off - 4
            y1 = (r + 1) * rh - 4
            t = rng.uniform(0.85, 1.12)
            col = (int(196 * t), int(184 * t), int(162 * t))
            draw.rounded_rectangle([x0, y0, x1, y1], radius=8, fill=col)
    img.save(os.path.join(TEX_DIR, "cobble_walkway.png"))
    print("Generated texture:", os.path.join(TEX_DIR, "cobble_walkway.png"))


def make_pahso_plaid(size=512):
    # Rich Myanmar schoolboy green/emerald/gold/slate checkered weave!
    arr = np.zeros((size, size, 3), dtype=np.float32)
    x = np.arange(size)[None, :]
    y = np.arange(size)[:, None]
    bx = (x // 32) % 2
    by = (y // 32) % 2

    base = np.array([0.11, 0.38, 0.22], dtype=np.float32)
    mid = np.array([0.17, 0.52, 0.31], dtype=np.float32)
    dark = np.array([0.07, 0.24, 0.15], dtype=np.float32)
    gold = np.array([0.82, 0.64, 0.20], dtype=np.float32)

    arr[:, :] = base
    arr[(bx == 1) ^ (by == 1)] = mid
    arr[(bx == 1) & (by == 1)] = dark
    # Fine gold pinstripe border every 64 px
    arr[:, (x[0] % 64 < 3)] = gold
    arr[(y[:, 0] % 64 < 3), :] = gold
    save_np("pahso_plaid.png", arr)


def make_shan_weave(size=512):
    arr = np.zeros((size, size, 3), dtype=np.float32)
    x = np.arange(size)[None, :]
    y = np.arange(size)[:, None]
    bx = (x // 16) % 2
    by = (y // 16) % 2
    slate = np.array([0.28, 0.44, 0.60], dtype=np.float32)
    cream = np.array([0.84, 0.86, 0.88], dtype=np.float32)
    navy = np.array([0.15, 0.25, 0.38], dtype=np.float32)
    arr[:, :] = slate
    arr[(bx == 1) ^ (by == 1)] = cream
    arr[(bx == 1) & (by == 1)] = navy
    save_np("shan_weave.png", arr)


def make_comic_shelf(size=512):
    img = Image.new("RGB", (size, size), (78, 46, 26))
    draw = ImageDraw.Draw(img)
    rng = np.random.default_rng(123)
    palette = [
        (214, 72, 62), (242, 184, 52), (56, 134, 188), (64, 162, 108),
        (235, 118, 48), (192, 68, 136), (240, 232, 210),
    ]
    shelves = 4
    sh = size // shelves
    for s in range(shelves):
        y_bot = (s + 1) * sh - 10
        draw.rectangle([0, y_bot, size, y_bot + 10], fill=(116, 68, 34))
        x = 8
        while x < size - 14:
            bw = int(rng.integers(14, 28))
            bh = int(rng.integers(sh - 34, sh - 14))
            col = palette[int(rng.integers(0, len(palette)))]
            draw.rectangle([x, y_bot - bh, x + bw - 2, y_bot - 1], fill=col, outline=(40, 26, 18))
            draw.rectangle([x + 2, y_bot - bh + 8, x + bw - 4, y_bot - bh + 18], fill=(248, 244, 230))
            x += bw
    img.save(os.path.join(TEX_DIR, "comic_shelf.png"))
    print("Generated texture:", os.path.join(TEX_DIR, "comic_shelf.png"))


def run_all():
    make_brick_colonial()
    make_plaster_cream()
    make_teak_planks()
    make_corrugated_zinc()
    make_emerald_turf()
    make_laterite_track()
    make_courtyard_earth()
    make_road_asphalt()
    make_cobble_walkway()
    make_pahso_plaid()
    make_shan_weave()
    make_comic_shelf()

    swift_script = os.path.join(os.path.dirname(__file__), "render_burmese_signs.swift")
    subprocess.run(["swift", swift_script, TEX_DIR], check=True)
    print("All painted textures and CoreText Burmese signs ready!")


if __name__ == "__main__":
    run_all()
