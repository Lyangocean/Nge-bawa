"""Generates high-detail 1024px Style-4 tactile PBR texture sets (Albedo + Normal + Roughness)
plus crisp alpha-cutout tropical foliage sprigs and CoreText-shaped Burmese signage."""

import math
import os
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
TEX_DIR = os.path.join(ROOT, "Art", "Textures")
os.makedirs(TEX_DIR, exist_ok=True)


def save_rgb(name, arr):
    img = Image.fromarray(np.clip(arr * 255.0, 0, 255).astype(np.uint8), mode="RGB")
    path = os.path.join(TEX_DIR, name)
    img.save(path)
    print("Generated texture:", path)


def save_gray(name, arr):
    img = Image.fromarray(np.clip(arr * 255.0, 0, 255).astype(np.uint8), mode="L")
    path = os.path.join(TEX_DIR, name)
    img.save(path)
    print("Generated map:", path)


def height_to_normal(height, strength=3.2):
    """Computes strictly seamless OpenGL/glTF tangent-space normal map from a [0..1] heightfield."""
    h = np.asarray(height, dtype=np.float32)
    dx = (np.roll(h, -1, axis=1) - np.roll(h, 1, axis=1)) * 0.5 * strength
    # Image row 0 is UV v=1 (up), so +v derivative is upward (row-1 minus row+1)
    dy = (np.roll(h, 1, axis=0) - np.roll(h, -1, axis=0)) * 0.5 * strength
    nx = -dx
    ny = -dy
    nz = np.ones_like(h)
    inv_len = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz + 1e-8)
    rgb = np.stack([nx * inv_len * 0.5 + 0.5, ny * inv_len * 0.5 + 0.5, nz * inv_len * 0.5 + 0.5], axis=-1)
    return rgb


def save_pbr(stem, albedo, height=None, roughness=None, normal_strength=3.2):
    save_rgb(f"{stem}.png", albedo)
    if height is not None:
        save_rgb(f"{stem}_n.png", height_to_normal(height, strength=normal_strength))
    if roughness is not None:
        save_gray(f"{stem}_r.png", roughness)


def fbm_grid(h, w, seed=1, scales=(4, 10, 24), weights=(0.55, 0.30, 0.15)):
    """Generates strictly tileable/seamless periodic fbm noise (3x3 wrap-padded before bicubic resize)."""
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), dtype=np.float32)
    for sc, wt in zip(scales, weights):
        small = rng.random((sc, sc), dtype=np.float32)
        tiled = np.tile(small, (3, 3))
        pil_t = Image.fromarray((tiled * 255).astype(np.uint8), mode="L").resize(
            (w * 3, h * 3), Image.Resampling.BICUBIC
        )
        center = np.asarray(pil_t, dtype=np.float32)[h : 2 * h, w : 2 * w] / 255.0
        out += center * wt
    return np.clip(out, 0.0, 1.0)


def make_brick_colonial(size=1024):
    arr = np.zeros((size, size, 3), dtype=np.float32)
    height = np.zeros((size, size), dtype=np.float32)
    rough = np.full((size, size), 0.94, dtype=np.float32)

    mortar = np.array([0.76, 0.69, 0.57], dtype=np.float32)
    arr[:, :] = mortar

    rng = np.random.default_rng(11)
    rows, cols = 16, 8
    rh, cw = size // rows, size // cols
    gap = 6

    grain = fbm_grid(size, size, seed=7, scales=(8, 24, 64, 128), weights=(0.35, 0.30, 0.20, 0.15))
    moss_mask = np.clip((fbm_grid(size, size, seed=19, scales=(4, 10, 24)) - 0.64) * 3.2, 0.0, 0.55)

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
            tone = rng.uniform(0.78, 1.14)
            warm = rng.uniform(-0.04, 0.05)
            col = np.array([0.68 * tone + warm, 0.27 * tone + warm * 0.3, 0.18 * tone])
            arr[y0:y1, cx0:cx1] = col
            height[y0:y1, cx0:cx1] = rng.uniform(0.74, 0.92)
            # Soft rounded brick edge bevel in height
            height[y0 : y0 + 4, cx0:cx1] *= 0.72
            height[y1 - 4 : y1, cx0:cx1] *= 0.72
            rough[y0:y1, cx0:cx1] = rng.uniform(0.74, 0.88)

    # Apply surface clay pitting & subtle mossy weathering
    for ch in range(3):
        arr[:, :, ch] *= 0.80 + 0.36 * grain
    moss_col = np.array([0.32, 0.42, 0.20], dtype=np.float32)
    arr = arr * (1.0 - moss_mask[:, :, None]) + moss_col[None, None, :] * moss_mask[:, :, None]
    height = np.clip(height * 0.78 + grain * 0.22, 0.0, 1.0)
    save_pbr("brick_colonial", arr, height=height, roughness=rough, normal_strength=4.5)


def make_plaster_cream(size=1024):
    """Sun-baked warm colonial plaster with organic trowel texture, subtle hairline weathering & damp patina."""
    n_broad = fbm_grid(size, size, seed=22, scales=(3, 8, 20), weights=(0.50, 0.32, 0.18))
    n_fine = fbm_grid(size, size, seed=23, scales=(24, 64, 140), weights=(0.45, 0.35, 0.20))

    cream_hi = np.array([0.96, 0.90, 0.75], dtype=np.float32)
    cream_lo = np.array([0.82, 0.73, 0.56], dtype=np.float32)
    damp_stain = np.array([0.69, 0.57, 0.40], dtype=np.float32)

    arr = cream_lo[None, None, :] * (1.0 - n_broad[:, :, None]) + cream_hi[None, None, :] * n_broad[:, :, None]
    arr *= (0.89 + 0.20 * n_fine[:, :, None])

    # Subtle weathered damp mineral mottling (no repeating red brick polka-dots!)
    mottle = np.clip((fbm_grid(size, size, seed=29, scales=(4, 12, 28), weights=(0.55, 0.30, 0.15)) - 0.62) * 3.0, 0.0, 0.42)
    arr = arr * (1.0 - mottle[:, :, None]) + damp_stain[None, None, :] * mottle[:, :, None]

    height = np.clip(0.75 + (n_broad - 0.5) * 0.20 + (n_fine - 0.5) * 0.26 - mottle * 0.14, 0.0, 1.0)
    rough = np.clip(0.76 + n_fine * 0.15 + mottle * 0.08, 0.52, 0.98)
    save_pbr("plaster_cream", arr, height=height, roughness=rough, normal_strength=2.8)


def make_teak_planks(size=1024):
    arr = np.zeros((size, size, 3), dtype=np.float32)
    height = np.ones((size, size), dtype=np.float32) * 0.85
    rough = np.full((size, size), 0.64, dtype=np.float32)

    rng = np.random.default_rng(33)
    planks = 10
    ph = size // planks

    streak = fbm_grid(size, size, seed=34, scales=(16, 48, 120), weights=(0.45, 0.35, 0.20))
    pil_st = Image.fromarray((streak * 255).astype(np.uint8)).resize((size * 2, size // 3), Image.Resampling.BICUBIC)
    grain = np.asarray(pil_st.resize((size, size), Image.Resampling.BILINEAR), dtype=np.float32) / 255.0

    for p in range(planks):
        y0 = p * ph
        y1 = (p + 1) * ph
        shade = rng.uniform(0.80, 1.14)
        col = np.array([0.44 * shade, 0.24 * shade, 0.11 * shade])
        arr[y0:y1, :] = col
        # Recessed bevel plank seam
        arr[y0 : y0 + 5, :] *= 0.38
        arr[y1 - 3 : y1, :] *= 1.12
        height[y0 : y0 + 5, :] = 0.25
        height[y0 + 5 : y0 + 9, :] = 0.65
        rough[y0:y1, :] = rng.uniform(0.50, 0.72)

    for ch in range(3):
        arr[:, :, ch] *= 0.76 + 0.44 * grain
    height = np.clip(height * 0.75 + grain * 0.25, 0.0, 1.0)
    rough = np.clip(rough + (0.5 - grain) * 0.16, 0.35, 0.90)
    save_pbr("teak_planks", arr, height=height, roughness=rough, normal_strength=3.8)


def make_corrugated_zinc(size=1024):
    x = np.linspace(0, 1, size, dtype=np.float32)[None, :]
    wave = np.repeat(0.5 + 0.5 * np.sin(2.0 * np.pi * x * 24.0), size, axis=0)
    n = fbm_grid(size, size, seed=44, scales=(6, 18, 48, 100), weights=(0.35, 0.30, 0.20, 0.15))
    moss = np.clip((fbm_grid(size, size, seed=47, scales=(5, 14, 30)) - 0.68) * 3.4, 0.0, 0.48)

    base = np.array([0.72, 0.28, 0.19], dtype=np.float32)
    rust = np.array([0.42, 0.16, 0.10], dtype=np.float32)
    moss_col = np.array([0.36, 0.44, 0.21], dtype=np.float32)

    arr = rust[None, None, :] * (1.0 - wave[:, :, None] * 0.65) + base[None, None, :] * (wave[:, :, None] * 0.65)
    for ch in range(3):
        arr[:, :, ch] *= 0.80 + 0.36 * n
    arr = arr * (1.0 - moss[:, :, None]) + moss_col[None, None, :] * moss[:, :, None]

    # Overlap seam mid-sheet
    arr[size // 2 - 4 : size // 2 + 4, :] *= 0.58
    height = np.clip(wave * 0.82 + n * 0.18, 0.0, 1.0)
    height[size // 2 - 4 : size // 2 + 4, :] *= 0.6
    rough = np.clip(0.46 + n * 0.34 + moss * 0.25, 0.32, 0.95)
    save_pbr("corrugated_zinc", arr, height=height, roughness=rough, normal_strength=5.2)


def make_emerald_turf(size=1024):
    n = fbm_grid(size, size, seed=55, scales=(6, 22, 72, 160), weights=(0.35, 0.30, 0.20, 0.15))
    y = np.linspace(0, 1, size, dtype=np.float32)[:, None]
    band = 0.93 + 0.11 * (np.sin(2.0 * np.pi * y * 4.0) > 0).astype(np.float32)
    c_deep = np.array([0.13, 0.42, 0.15], dtype=np.float32)
    c_lit = np.array([0.34, 0.66, 0.20], dtype=np.float32)
    arr = c_deep[None, None, :] * (1.0 - n[:, :, None]) + c_lit[None, None, :] * n[:, :, None]
    arr *= band[:, :, None]
    rough = np.clip(0.80 + n * 0.15, 0.65, 0.96)
    save_pbr("emerald_turf", arr, height=n, roughness=rough, normal_strength=2.2)


def make_laterite_track(size=1024):
    n = fbm_grid(size, size, seed=66, scales=(8, 28, 84, 180), weights=(0.35, 0.30, 0.20, 0.15))
    c_dark = np.array([0.50, 0.18, 0.10], dtype=np.float32)
    c_lit = np.array([0.74, 0.32, 0.19], dtype=np.float32)
    arr = c_dark[None, None, :] * (1.0 - n[:, :, None]) + c_lit[None, None, :] * n[:, :, None]
    rough = np.clip(0.84 + n * 0.12, 0.72, 0.98)
    save_pbr("laterite_track", arr, height=n, roughness=rough, normal_strength=2.6)


def make_courtyard_earth(size=1024):
    n = fbm_grid(size, size, seed=77, scales=(2, 7, 24, 72, 180), weights=(0.32, 0.25, 0.20, 0.13, 0.10))
    pebbles = np.clip((fbm_grid(size, size, seed=79, scales=(64, 140), weights=(0.5, 0.5)) - 0.65) * 4.2, 0.0, 1.0)
    c_dark = np.array([0.44, 0.27, 0.15], dtype=np.float32)
    c_lit = np.array([0.76, 0.54, 0.33], dtype=np.float32)
    arr = c_dark[None, None, :] * (1.0 - n[:, :, None]) + c_lit[None, None, :] * n[:, :, None]
    arr = arr * (1.0 - pebbles[:, :, None] * 0.26) + np.array([0.58, 0.48, 0.36]) * (pebbles[:, :, None] * 0.26)
    height = np.clip(n * 0.65 + pebbles * 0.35, 0.0, 1.0)
    rough = np.clip(0.84 + (0.5 - n) * 0.14, 0.68, 0.98)
    save_pbr("courtyard_earth", arr, height=height, roughness=rough, normal_strength=3.2)


def make_road_asphalt(size=1024):
    n = fbm_grid(size, size, seed=88, scales=(8, 28, 84, 180), weights=(0.32, 0.28, 0.22, 0.18))
    c_dark = np.array([0.22, 0.21, 0.21], dtype=np.float32)
    c_lit = np.array([0.36, 0.33, 0.31], dtype=np.float32)
    arr = c_dark[None, None, :] * (1.0 - n[:, :, None]) + c_lit[None, None, :] * n[:, :, None]
    rough = np.clip(0.84 + n * 0.12, 0.72, 0.96)
    save_pbr("road_asphalt", arr, height=n, roughness=rough, normal_strength=2.4)


def make_cobble_walkway(size=1024):
    """Tactile sun-baked rounded stone pavers with sandy recessed earth joints (Style 4 hero ground)."""
    img_col = Image.new("RGB", (size, size), (112, 86, 62))
    img_h = Image.new("L", (size, size), 32)
    img_r = Image.new("L", (size, size), 236)
    draw_c = ImageDraw.Draw(img_col)
    draw_h = ImageDraw.Draw(img_h)
    draw_r = ImageDraw.Draw(img_r)

    rng = np.random.default_rng(99)
    rows, cols = 8, 6
    rh, cw = size // rows, size // cols
    for r in range(rows):
        off = (cw // 2) if r % 2 else 0
        for c in range(-1, cols + 1):
            jitter_x = int(rng.integers(-5, 6))
            jitter_y = int(rng.integers(-4, 5))
            x0 = c * cw + off + 8 + jitter_x
            y0 = r * rh + 8 + jitter_y
            x1 = (c + 1) * cw + off - 8 + jitter_x
            y1 = (r + 1) * rh - 8 + jitter_y
            t = rng.uniform(0.84, 1.12)
            warm = rng.uniform(-8, 10)
            col = (int(min(255, 198 * t + warm)), int(min(255, 178 * t + warm * 0.4)), int(min(255, 148 * t)))
            for wrap_dx in (-size, 0, size):
                for wrap_dy in (-size, 0, size):
                    box = [x0 + wrap_dx, y0 + wrap_dy, x1 + wrap_dx, y1 + wrap_dy]
                    if box[2] < 0 or box[0] > size or box[3] < 0 or box[1] > size:
                        continue
                    draw_c.rounded_rectangle(box, radius=18, fill=col)
                    draw_h.rounded_rectangle(box, radius=18, fill=int(rng.integers(190, 232)))
                    draw_r.rounded_rectangle(box, radius=18, fill=int(rng.integers(178, 212)))

    img_h = img_h.filter(ImageFilter.GaussianBlur(radius=3.5))
    n_grain = fbm_grid(size, size, seed=103, scales=(14, 48, 110), weights=(0.45, 0.35, 0.20))
    arr = np.asarray(img_col, dtype=np.float32) / 255.0
    arr *= (0.86 + 0.26 * n_grain[:, :, None])
    height = np.clip((np.asarray(img_h, dtype=np.float32) / 255.0) * 0.80 + n_grain * 0.20, 0.0, 1.0)
    rough = np.clip((np.asarray(img_r, dtype=np.float32) / 255.0) + (0.5 - n_grain) * 0.14, 0.55, 0.98)
    save_pbr("cobble_walkway", arr, height=height, roughness=rough, normal_strength=5.0)


def make_bamboo_fence(size=1024):
    """Warm golden-tan vertical split-bamboo fence slats with natural nodes (Style 4 perimeter)."""
    arr = np.zeros((size, size, 3), dtype=np.float32)
    height = np.zeros((size, size), dtype=np.float32)
    rough = np.full((size, size), 0.72, dtype=np.float32)

    rng = np.random.default_rng(141)
    slats = 16
    sw = size // slats
    x = np.arange(size)[None, :]
    y = np.arange(size)[:, None]
    fiber = fbm_grid(size, size, seed=142, scales=(20, 60), weights=(0.6, 0.4))

    for s in range(slats):
        x0 = s * sw + 3
        x1 = (s + 1) * sw - 3
        u = np.linspace(-1.0, 1.0, x1 - x0, dtype=np.float32)[None, :]
        cyl_h = np.sqrt(np.clip(1.0 - 0.65 * u * u, 0.0, 1.0))
        tone = rng.uniform(0.84, 1.12)
        col = np.array([0.74 * tone, 0.56 * tone, 0.31 * tone], dtype=np.float32)
        arr[:, x0:x1] = col[None, None, :] * (0.76 + 0.28 * cyl_h[:, :, None])
        height[:, x0:x1] = 0.25 + 0.70 * cyl_h
        rough[:, x0:x1] = rng.uniform(0.55, 0.70)
        # Bamboo node rings
        for ny in (int(size * rng.uniform(0.18, 0.35)), int(size * rng.uniform(0.65, 0.85))):
            arr[ny - 4 : ny + 4, x0:x1] *= 0.68
            height[ny - 4 : ny + 4, x0:x1] += 0.08

    # Horizontal bamboo cross-ties
    for ty in (int(size * 0.22), int(size * 0.78)):
        arr[ty - 14 : ty + 14, :] *= 0.82
        height[ty - 14 : ty + 14, :] = np.maximum(height[ty - 14 : ty + 14, :], 0.88)

    for ch in range(3):
        arr[:, :, ch] *= 0.88 + 0.22 * fiber
    save_pbr("bamboo_fence", arr, height=np.clip(height, 0, 1), roughness=rough, normal_strength=4.2)


def make_bark_banyan(size=1024):
    """Deeply furrowed tropical banyan bark with warm gray-brown ridges & subtle moss."""
    streak = fbm_grid(size, size, seed=151, scales=(12, 32, 88), weights=(0.50, 0.32, 0.18))
    pil_st = Image.fromarray((streak * 255).astype(np.uint8)).resize((size // 3, size * 2), Image.Resampling.BICUBIC)
    furrow = np.asarray(pil_st.resize((size, size), Image.Resampling.BILINEAR), dtype=np.float32) / 255.0
    moss = np.clip((fbm_grid(size, size, seed=152, scales=(5, 14, 32)) - 0.62) * 2.8, 0.0, 0.55)

    dark_bark = np.array([0.23, 0.16, 0.11], dtype=np.float32)
    lit_bark = np.array([0.46, 0.34, 0.24], dtype=np.float32)
    moss_col = np.array([0.25, 0.38, 0.17], dtype=np.float32)

    arr = dark_bark[None, None, :] * (1.0 - furrow[:, :, None]) + lit_bark[None, None, :] * furrow[:, :, None]
    arr = arr * (1.0 - moss[:, :, None]) + moss_col[None, None, :] * moss[:, :, None]
    rough = np.clip(0.84 + (0.5 - furrow) * 0.14, 0.70, 0.98)
    save_pbr("bark_banyan", arr, height=furrow, roughness=rough, normal_strength=5.5)


def make_pahso_plaid(size=1024):
    """Woven cotton Myanmar schoolboy emerald/forest-green checkered pahso with crisp thread weave."""
    x = np.arange(size)[None, :]
    y = np.arange(size)[:, None]
    bx = (x // 64) % 2
    by = (y // 64) % 2

    base = np.array([0.08, 0.32, 0.19], dtype=np.float32)
    mid = np.array([0.13, 0.45, 0.27], dtype=np.float32)
    dark = np.array([0.04, 0.18, 0.11], dtype=np.float32)
    accent = np.array([0.24, 0.56, 0.36], dtype=np.float32)

    arr = np.zeros((size, size, 3), dtype=np.float32)
    arr[:, :] = base
    arr[(bx == 1) ^ (by == 1)] = mid
    arr[(bx == 1) & (by == 1)] = dark
    arr[:, (x[0] % 128 < 4)] = accent
    arr[(y[:, 0] % 128 < 4), :] = accent

    # Fine cotton warp/weft thread micro-weave
    wx = np.sin(2.0 * np.pi * x / 6.0)
    wy = np.sin(2.0 * np.pi * y / 6.0)
    weave = 0.5 + 0.25 * (wx + wy)
    arr *= (0.88 + 0.22 * weave[:, :, None])
    rough = np.clip(0.76 + (0.5 - weave) * 0.16, 0.60, 0.94)
    save_pbr("pahso_plaid", arr, height=weave, roughness=rough, normal_strength=1.8)


def make_shan_weave(size=1024):
    """Embroidered Shan cloth bag: hero-red body (style kit 10% pop), forest band, gold & cream diamonds."""
    arr = np.zeros((size, size, 3), dtype=np.float32)
    x = np.arange(size)[None, :]
    y = np.arange(size)[:, None]

    forest = np.array([0.12, 0.30, 0.19], dtype=np.float32)
    cream = np.array([0.92, 0.87, 0.72], dtype=np.float32)
    gold = np.array([0.85, 0.63, 0.20], dtype=np.float32)

    hero_red = np.array([0.91, 0.32, 0.29], dtype=np.float32)  # Palette.HERO_RED #E8524A
    arr[:, :] = hero_red
    band_y = y[:, 0] % 256
    arr[(band_y >= 48) & (band_y < 140)] = forest
    arr[(band_y >= 36) & (band_y < 48)] = cream
    arr[(band_y >= 140) & (band_y < 152)] = cream
    arr[(band_y >= 176) & (band_y < 188)] = gold

    # Traditional Shan geometric diamond motif inside crimson band
    dx = np.abs((x % 64) - 32)
    dy = np.abs(((y - 94) % 256))
    in_band = ((y % 256) >= 56) & ((y % 256) < 132)
    diamond = (dx + dy < 24) & in_band
    inner_diamond = (dx + dy < 12) & in_band
    arr[diamond] = cream
    arr[inner_diamond] = gold

    wx = np.sin(2.0 * np.pi * x / 5.0)
    wy = np.sin(2.0 * np.pi * y / 5.0)
    weave = 0.5 + 0.25 * (wx + wy)
    arr *= (0.88 + 0.22 * weave[:, :, None])
    rough = np.clip(0.80 + (0.5 - weave) * 0.14, 0.65, 0.96)
    save_pbr("shan_weave", arr, height=weave, roughness=rough, normal_strength=2.2)


def make_foliage_leaf_sprigs(size=512):
    """Generates lush RGBA alpha-cutout tropical leaf sprig clusters & bougainvillea sprigs."""
    rng = np.random.default_rng(202)
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Radial dark woody twigs so every leaf visibly grows from a branch
    twigs = [
        ((size // 2, size - 10), (size // 2, int(size * 0.28)), 10),
        ((size // 2, int(size * 0.72)), (int(size * 0.20), int(size * 0.36)), 7),
        ((size // 2, int(size * 0.68)), (int(size * 0.80), int(size * 0.34)), 7),
        ((size // 2, int(size * 0.46)), (int(size * 0.28), int(size * 0.22)), 6),
        ((size // 2, int(size * 0.44)), (int(size * 0.72), int(size * 0.20)), 6),
    ]
    for p0, p1, w in twigs:
        draw.line([p0, p1], fill=(74, 48, 28, 255), width=w)

    # Layer 64 overlapping tapered banyan leaves densely along twig anchors
    anchors = [(0.50, 0.50), (0.34, 0.48), (0.66, 0.46), (0.38, 0.30), (0.62, 0.28), (0.50, 0.24), (0.50, 0.68)]
    for i in range(64):
        depth_t = i / 63.0
        ax, ay = anchors[i % len(anchors)]
        cx = int((ax + rng.normal(0, 0.08)) * size)
        cy = int((ay + rng.normal(0, 0.08)) * size)
        cx = max(56, min(size - 56, cx))
        cy = max(56, min(size - 56, cy))
        ang = rng.uniform(0, 2 * math.pi)
        lw = rng.uniform(34, 54)
        lh = lw * rng.uniform(0.52, 0.66)

        g_col = (
            int(44 + depth_t * 68 + rng.integers(-8, 10)),
            int(98 + depth_t * 88 + rng.integers(-10, 12)),
            int(32 + depth_t * 26 + rng.integers(-6, 8)),
            255,
        )
        leaf = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        ld = ImageDraw.Draw(leaf)
        pts = []
        for k in range(18):
            th = 2.0 * math.pi * k / 18.0
            taper = (1.0 - 0.42 * max(0.0, math.cos(th))) * (1.0 + 0.14 * max(0.0, -math.cos(th)))
            px = math.cos(th) * lw
            py = math.sin(th) * lh * taper
            rx = cx + px * math.cos(ang) - py * math.sin(ang)
            ry = cy + px * math.sin(ang) + py * math.cos(ang)
            pts.append((rx, ry))
        ld.polygon(pts, fill=g_col)
        tip_x = cx + math.cos(ang) * lw * 0.88
        tip_y = cy + math.sin(ang) * lw * 0.88
        base_x = cx - math.cos(ang) * lw * 0.78
        base_y = cy - math.sin(ang) * lw * 0.78
        vein_col = (min(255, g_col[0] + 38), min(255, g_col[1] + 42), min(255, g_col[2] + 16), 255)
        ld.line([(base_x, base_y), (tip_x, tip_y)], fill=vein_col, width=2)
        img = Image.alpha_composite(img, leaf)

    out_path = os.path.join(TEX_DIR, "foliage_leaf_sprig.png")
    img.save(out_path)
    print("Generated RGBA foliage sprig:", out_path)

    b_img = img.copy()
    for i in range(34):
        ax, ay = anchors[i % len(anchors)]
        cx = int((ax + rng.normal(0, 0.08)) * size)
        cy = int((ay + rng.normal(0, 0.08)) * size)
        cx = max(48, min(size - 48, cx))
        cy = max(48, min(size - 48, cy))
        r = int(rng.uniform(16, 26))
        base_ang = rng.uniform(0, 2 * math.pi)
        pink = (int(rng.integers(205, 246)), int(rng.integers(32, 86)), int(rng.integers(108, 162)), 255)
        petal = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        pd = ImageDraw.Draw(petal)
        for bi in range(3):
            ba = base_ang + bi * (2 * math.pi / 3.0)
            bx = cx + math.cos(ba) * r * 0.55
            by = cy + math.sin(ba) * r * 0.55
            br = r * 0.65
            pd.ellipse([bx - br, by - br * 0.8, bx + br, by + br * 0.8], fill=pink)
        pd.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=(252, 244, 198, 255))
        b_img = Image.alpha_composite(b_img, petal)

    b_path = os.path.join(TEX_DIR, "bougainvillea_sprig.png")
    b_img.save(b_path)
    print("Generated RGBA bougainvillea sprig:", b_path)


def make_comic_shelf(size=1024):
    """Crisp brightly illustrated Burmese comic rental covers & display shelves."""
    img = Image.new("RGB", (size, size), (68, 40, 22))
    draw = ImageDraw.Draw(img)
    rng = np.random.default_rng(123)
    palette = [
        (220, 68, 54), (242, 186, 48), (48, 134, 198), (54, 166, 102),
        (235, 118, 44), (196, 62, 132), (244, 234, 206),
    ]
    shelves = 4
    sh = size // shelves
    for s in range(shelves):
        y_bot = (s + 1) * sh - 18
        draw.rectangle([0, y_bot, size, y_bot + 18], fill=(124, 72, 34))
        draw.rectangle([0, y_bot, size, y_bot + 4], fill=(156, 96, 48))
        x = 14
        while x < size - 48:
            bw = int(rng.integers(42, 64))
            bh = int(rng.integers(sh - 56, sh - 30))
            col = palette[int(rng.integers(0, len(palette)))]
            accent = palette[int(rng.integers(0, len(palette)))]
            # Front-facing miniature comic cover
            draw.rectangle([x, y_bot - bh, x + bw - 6, y_bot - 2], fill=col, outline=(36, 22, 14), width=2)
            draw.rectangle([x + 4, y_bot - bh + 6, x + bw - 10, y_bot - bh + 28], fill=(250, 245, 226))
            draw.ellipse([x + 8, y_bot - bh + 38, x + bw - 14, y_bot - 14], fill=accent)
            x += bw
    out_path = os.path.join(TEX_DIR, "comic_shelf.png")
    img.save(out_path)
    print("Generated texture:", out_path)


def make_snack_sachets(size=512):
    """Colorful hanging foil snack strips & candy jar labels for Mone Zay Tan stall."""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    colors = [(232, 66, 52, 255), (248, 194, 42, 255), (46, 156, 86, 255), (56, 144, 222, 255), (236, 118, 40, 255)]
    cols = 4
    rows = 4
    cw, rh = size // cols, size // rows
    for c in range(cols):
        # Hanging string
        draw.line([(c * cw + cw // 2, 0), (c * cw + cw // 2, size)], fill=(215, 200, 170, 255), width=4)
        for r in range(rows):
            col = colors[(c + r) % len(colors)]
            x0 = c * cw + 18
            y0 = r * rh + 14
            x1 = (c + 1) * cw - 18
            y1 = (r + 1) * rh - 14
            draw.rounded_rectangle([x0, y0, x1, y1], radius=8, fill=col, outline=(255, 248, 225, 255), width=3)
            draw.ellipse([x0 + 16, y0 + 22, x1 - 16, y1 - 22], fill=(255, 246, 200, 255))
    out_path = os.path.join(TEX_DIR, "snack_sachets.png")
    img.save(out_path)
    print("Generated RGBA snack sachets:", out_path)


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
    make_bamboo_fence()
    make_bark_banyan()
    make_pahso_plaid()
    make_shan_weave()
    make_foliage_leaf_sprigs()
    make_comic_shelf()
    make_snack_sachets()

    swift_script = os.path.join(os.path.dirname(__file__), "render_burmese_signs.swift")
    subprocess.run(["swift", swift_script, TEX_DIR], check=True)
    print("All Style-4 1024px PBR textures, foliage sprigs, and CoreText Burmese signs ready!")


if __name__ == "__main__":
    run_all()
