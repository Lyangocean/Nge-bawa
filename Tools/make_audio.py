"""Synthesises every sound in the game from scratch (numpy only: free, no samples, no AI).

Run:  uv run --no-project --python 3.12 --with numpy python Tools/make_audio.py
Writes 16-bit mono WAVs into Game/assets/audio/. Deterministic (fixed seeds), so the files
only change when this script does.

Style kit audio brief (docs/03): marimba, acoustic guitar, mellow maj7/9 warmth, breeze,
grass rustle, wooden taps and bouncy UI pops. Set in a Myanmar schoolyard: the footsteps are
flip-flop slaps, the day has bulbuls and spotted doves, the dusk has crickets and a far-off
tokay gecko. Loops are rendered circularly (notes, reverb and filters wrap around the loop
point), so they repeat with no click or gap.
"""
from __future__ import annotations

import pathlib
import wave

import numpy as np

OUT = pathlib.Path(__file__).resolve().parent.parent / "Game" / "assets" / "audio"
SR_SFX = 44100
SR_LOOP = 32000  # music and ambience: plenty for soft, warm material, and half the size


# --- helpers ---------------------------------------------------------------------------

def write_wav(name: str, x: np.ndarray, sr: int, peak: float = 0.89) -> None:
    x = np.asarray(x, dtype=np.float64)
    m = np.max(np.abs(x))
    if m > 0:
        x = x * (peak / m)
    data = np.clip(np.round(x * 32767.0), -32768, 32767).astype("<i2")
    OUT.mkdir(parents=True, exist_ok=True)
    with wave.open(str(OUT / name), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(data.tobytes())
    print(f"{name:24s} {len(x) / sr:6.2f} s")


def tvec(dur: float, sr: int) -> np.ndarray:
    return np.arange(int(dur * sr)) / sr


def midi(n: float) -> float:
    return 440.0 * 2.0 ** ((n - 69) / 12.0)


def band(x: np.ndarray, sr: int, lo: float, hi: float, soft: float = 0.15) -> np.ndarray:
    """Circular FFT band-pass with soft (raised-cosine) edges. Circular = loop-safe."""
    spec = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1.0 / sr)
    g = np.ones_like(f)
    if lo > 0:
        w = lo * soft + 1.0
        g *= np.clip((f - (lo - w)) / (2 * w), 0, 1)
    if hi < sr / 2:
        w = hi * soft + 1.0
        g *= np.clip(((hi + w) - f) / (2 * w), 0, 1)
    g = 0.5 - 0.5 * np.cos(np.pi * g)
    return np.fft.irfft(spec * g, n=len(x))


def fade(x: np.ndarray, sr: int, fin: float = 0.002, fout: float = 0.01) -> np.ndarray:
    x = x.copy()
    a, b = int(fin * sr), int(fout * sr)
    if a > 0:
        x[:a] *= np.linspace(0, 1, a)
    if b > 0:
        x[-b:] *= np.linspace(1, 0, b)
    return x


def place(buf: np.ndarray, sig: np.ndarray, at: int, wrap: bool) -> None:
    """Mix `sig` into `buf` at sample `at`; wraps past the end for loops."""
    n = len(sig)
    if wrap:
        idx = (np.arange(n) + at) % len(buf)
        np.add.at(buf, idx, sig)
    else:
        end = min(len(buf), at + n)
        if end > at:
            buf[at:end] += sig[: end - at]


def reverb(x: np.ndarray, sr: int, seconds: float, wet: float, seed: int, circular: bool) -> np.ndarray:
    """Convolution with a soft exponentially-decaying noise tail (warm: high end rolled off)."""
    rng = np.random.default_rng(seed)
    n = int(seconds * sr)
    t = np.arange(n) / sr
    ir = rng.standard_normal(n) * np.exp(-t * 6.9 / seconds)
    ir = band(ir, sr, 120, 5200)
    ir[: int(0.012 * sr)] = 0.0  # small pre-delay
    ir /= np.sqrt(np.sum(ir ** 2))
    if circular:
        size = len(x)
        irp = np.zeros(size)
        irp[: min(n, size)] = ir[: min(n, size)]
        y = np.fft.irfft(np.fft.rfft(x) * np.fft.rfft(irp), n=size)
    else:
        size = len(x) + n
        y = np.fft.irfft(np.fft.rfft(x, size) * np.fft.rfft(ir, size), n=size)[: len(x)]
    return x + wet * y * (np.max(np.abs(x)) / max(1e-9, np.max(np.abs(y))))


# --- instruments ---------------------------------------------------------------------

def marimba(f: float, sr: int, dur: float = 1.4, rng: np.random.Generator | None = None) -> np.ndarray:
    t = tvec(dur, sr)
    s = np.sin(2 * np.pi * f * t) * np.exp(-t * (3.2 + f / 900.0))
    if 3.93 * f < sr * 0.45:
        s += 0.32 * np.sin(2 * np.pi * 3.93 * f * t) * np.exp(-t * 16.0)
    if 9.2 * f < sr * 0.45:
        s += 0.07 * np.sin(2 * np.pi * 9.2 * f * t) * np.exp(-t * 38.0)
    if rng is not None:  # soft yarn-mallet thump
        click = rng.standard_normal(len(t)) * np.exp(-t * 900.0) * 0.05
        s += band(click, sr, 200, 3000)
    return fade(s, sr, 0.003, 0.05)


def music_box(f: float, sr: int, dur: float = 2.2) -> np.ndarray:
    t = tvec(dur, sr)
    s = np.sin(2 * np.pi * f * t) * np.exp(-t * 1.8)
    s += 0.25 * np.sin(2 * np.pi * 2.0 * f * t) * np.exp(-t * 3.5)
    if 5.4 * f < sr * 0.45:
        s += 0.06 * np.sin(2 * np.pi * 5.4 * f * t) * np.exp(-t * 9.0)
    return fade(s, sr, 0.002, 0.08)


def pluck(f: float, sr: int, dur: float, rng: np.random.Generator, bright: float = 0.5) -> np.ndarray:
    """Karplus-Strong nylon-ish string, vectorised one period at a time."""
    n = int(dur * sr)
    p = max(2, int(round(sr / f)))
    y = np.zeros(n + p + 1)
    burst = rng.uniform(-1, 1, p)
    burst = band(np.tile(burst, 4), sr, 60, 900 + 4000 * bright)[:p]  # darker pick = nylon
    y[: p] = burst
    decay = 0.996
    i = p + 1
    while i < len(y):
        j = min(len(y), i + p)
        y[i:j] = decay * 0.5 * (y[i - p : j - p] + y[i - p - 1 : j - p - 1])
        i = j
    return fade(y[:n], sr, 0.001, 0.1)


def pad_tone(f: float, sr: int, dur: float, attack: float = 0.7, release: float = 0.9) -> np.ndarray:
    t = tvec(dur + release, sr)
    s = np.zeros_like(t)
    for cents, amp in ((-5, 0.5), (4, 0.5)):
        ff = f * 2 ** (cents / 1200)
        s += amp * (np.sin(2 * np.pi * ff * t) + 0.14 * np.sin(2 * np.pi * 2 * ff * t) + 0.04 * np.sin(2 * np.pi * 3 * ff * t))
    env = np.minimum(1.0, t / attack)
    rel = t > dur
    env[rel] *= np.exp(-(t[rel] - dur) * 4.5 / release)
    return s * env


def bass_tone(f: float, sr: int, dur: float) -> np.ndarray:
    t = tvec(dur, sr)
    s = np.sin(2 * np.pi * f * t) + 0.22 * np.sin(2 * np.pi * 2 * f * t)
    return fade(s * np.exp(-t * 1.6) * np.minimum(1, t / 0.01), sr, 0.005, 0.08)


# --- music -----------------------------------------------------------------------------

# Warm F-major loop, two bars per chord; the last chord (Bbm6, borrowed from F minor) is the
# little nostalgic sigh before the loop comes home to Fmaj7.
CHORDS = [  # (bass midi, voicing)
    (41, [53, 57, 60, 64]),  # Fmaj7
    (45, [52, 55, 57, 60]),  # Am7
    (46, [53, 57, 58, 62]),  # Bbmaj7
    (36, [55, 60, 64, 69]),  # C6
    (38, [50, 53, 57, 60]),  # Dm7
    (45, [52, 55, 57, 60]),  # Am7
    (34, [53, 57, 58, 62]),  # Bbmaj7
    (34, [53, 55, 58, 61]),  # Bbm6
]
# Melody: (8th-note step within the 2-bar chord, midi). Pentatonic-leaning, call and answer.
MELODY = [
    [(0, 72), (2, 69), (3, 72), (4, 74), (6, 72), (8, 69), (11, 67), (12, 69)],
    [(0, 76), (2, 74), (3, 72), (4, 69), (6, 72), (8, 74), (10, 72), (12, 69), (14, 67)],
    [(0, 74), (2, 77), (4, 74), (6, 72), (8, 69), (10, 70), (12, 69), (14, 65)],
    [(0, 67), (2, 69), (4, 72), (8, 67), (10, 64), (12, 67)],
    [(0, 74), (2, 72), (3, 74), (4, 77), (6, 74), (8, 72), (11, 69), (12, 72)],
    [(0, 76), (2, 72), (4, 69), (6, 72), (8, 76), (10, 79), (12, 76), (14, 74)],
    [(0, 77), (4, 74), (6, 72), (8, 70), (10, 69), (12, 65), (14, 67)],
    [(0, 70), (2, 73), (4, 72), (8, 70), (10, 67), (12, 65)],
]


def music_day() -> None:
    sr, bpm = SR_LOOP, 84.0
    step = 60.0 / bpm / 2.0  # 8th note
    total = int(round(len(CHORDS) * 16 * step * sr))
    buf = np.zeros(total)
    rng = np.random.default_rng(7)
    for ci, (bass, voicing) in enumerate(CHORDS):
        base = ci * 16
        # pad: whole chord, two bars
        for m in voicing:
            place(buf, 0.075 * pad_tone(midi(m), sr, 16 * step), int(base * step * sr), True)
        # bass: root on 1, fifth on the "and" of 3, each bar
        for bar in range(2):
            b0 = base + bar * 8
            place(buf, 0.34 * bass_tone(midi(bass), sr, 1.6), int(b0 * step * sr), True)
            place(buf, 0.22 * bass_tone(midi(bass + 7), sr, 0.9), int((b0 + 5) * step * sr), True)
        # guitar strums: down on 1, light up-strums on the "and"s of 2 and 3
        for bar in range(2):
            for s, amp, down in ((0, 0.24, True), (3, 0.13, False), (5, 0.11, True)):
                notes = voicing if down else list(reversed(voicing))
                at = (base + bar * 8 + s) * step
                for k, m in enumerate(notes):
                    jitter = rng.uniform(-0.003, 0.003)
                    sig = pluck(midi(m), sr, 1.5, rng, bright=0.35)
                    place(buf, amp * sig, int((at + k * 0.014 + jitter) * sr), True)
        # marimba melody, with a soft echo an octave down a dotted-8th later
        for s, m in MELODY[ci]:
            at = (base + s) * step + rng.uniform(-0.004, 0.004)
            vel = 0.36 if s % 4 == 0 else 0.3
            place(buf, vel * marimba(midi(m), sr, rng=rng), int(at * sr), True)
            place(buf, 0.07 * marimba(midi(m - 12), sr), int((at + 3 * step) * sr), True)
    # brushed shaker on the 8ths, barely there
    n_steps = len(CHORDS) * 16
    for s in range(n_steps):
        amp = (0.05, 0.022, 0.035, 0.022)[s % 4]
        t = tvec(0.05, sr)
        sh = band(rng.standard_normal(len(t)), sr, 4000, 11000) * np.exp(-t * 70.0)
        place(buf, amp * sh, int(s * step * sr), True)
    buf = reverb(buf, sr, 1.6, 0.28, 11, circular=True)
    write_wav("music_day.wav", buf, sr, peak=0.7)


def music_dusk() -> None:
    sr, bpm = SR_LOOP, 68.0
    step = 60.0 / bpm / 2.0
    total = int(round(len(CHORDS) * 16 * step * sr))
    buf = np.zeros(total)
    rng = np.random.default_rng(21)
    for ci, (bass, voicing) in enumerate(CHORDS):
        base = ci * 16
        for m in voicing:
            place(buf, 0.06 * pad_tone(midi(m + 12), sr, 16 * step, attack=1.4, release=1.6), int(base * step * sr), True)
        place(buf, 0.26 * bass_tone(midi(bass), sr, 3.0), int(base * step * sr), True)
        place(buf, 0.18 * bass_tone(midi(bass), sr, 2.0), int((base + 8) * step * sr), True)
        # rolling guitar arpeggio, one note per 8th
        roll = voicing + [voicing[2] + 12, voicing[1] + 12]
        for s in range(16):
            m = roll[(s * 3) % len(roll)] if s % 2 else roll[(s // 2) % len(roll)]
            place(buf, 0.12 * pluck(midi(m), sr, 1.8, rng, bright=0.25), int((base + s) * step * sr), True)
        # music-box melody: only the notes on quarter beats, up an octave, very soft
        for s, m in MELODY[ci]:
            if s % 2 == 0:
                place(buf, 0.16 * music_box(midi(m + 12), sr), int((base + s) * step * sr), True)
    buf = reverb(buf, sr, 2.4, 0.4, 13, circular=True)
    write_wav("music_dusk.wav", buf, sr, peak=0.62)


# --- ambience --------------------------------------------------------------------------

def breeze(n: int, sr: int, rng: np.random.Generator, level: float, loop_s: float) -> np.ndarray:
    x = band(rng.standard_normal(n), sr, 60, 700, soft=0.6)
    t = np.arange(n) / sr
    swell = np.zeros(n)
    for k, ph in ((1, 0.3), (2, 1.7), (3, 4.0), (5, 2.2)):  # whole cycles per loop: seamless
        swell += np.sin(2 * np.pi * k / loop_s * t + ph) / k
    swell = 0.55 + 0.45 * (swell - swell.min()) / (swell.max() - swell.min())
    leaves = band(rng.standard_normal(n), sr, 2200, 7000) * np.clip(swell - 0.75, 0, 1) * 1.6
    return level * (x / np.max(np.abs(x)) * swell + 0.25 * leaves / max(1e-9, np.max(np.abs(leaves))))


def chirp(f0: float, f1: float, dur: float, sr: int, vib: float = 0.0) -> np.ndarray:
    t = tvec(dur, sr)
    f = np.linspace(f0, f1, len(t)) + vib * np.sin(2 * np.pi * 38 * t)
    ph = 2 * np.pi * np.cumsum(f) / sr
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.5
    return np.sin(ph) * env + 0.12 * np.sin(2 * ph) * env


def amb_day() -> None:
    sr, loop_s = SR_LOOP, 32.0
    n = int(loop_s * sr)
    rng = np.random.default_rng(3)
    buf = breeze(n, sr, rng, 0.32, loop_s)
    # red-whiskered bulbul: bright 3-5 note warbles
    for at in (1.2, 6.8, 11.5, 17.9, 23.4, 28.6):
        t0 = at + rng.uniform(-0.3, 0.3)
        notes = rng.integers(3, 6)
        for k in range(notes):
            f = rng.uniform(1700, 2900)
            sig = chirp(f, f * rng.uniform(1.05, 1.35), rng.uniform(0.07, 0.13), sr, vib=60)
            place(buf, 0.11 * sig, int((t0 + k * rng.uniform(0.1, 0.16)) * sr), True)
    # sparrows: quick high cheeps in little bursts
    for at in rng.uniform(0, loop_s, 9):
        for k in range(rng.integers(2, 5)):
            f = rng.uniform(4200, 5400)
            place(buf, 0.05 * chirp(f, f * 0.82, 0.045, sr), int((at + k * 0.09) * sr), True)
    # spotted dove far away: soft "coo-croo-coo"
    for at in (4.0, 20.5):
        for k, (f, d) in enumerate(((560, 0.32), (520, 0.5), (560, 0.3))):
            t = tvec(d, sr)
            sig = np.sin(2 * np.pi * f * t + 3 * np.sin(2 * np.pi * 7 * t)) * np.sin(np.pi * t / d) ** 2
            place(buf, 0.06 * sig, int((at + k * 0.55) * sr), True)
    write_wav("amb_day.wav", buf, sr, peak=0.6)


def amb_dusk() -> None:
    sr, loop_s = SR_LOOP, 32.0
    n = int(loop_s * sr)
    rng = np.random.default_rng(5)
    buf = breeze(n, sr, rng, 0.16, loop_s)
    # three crickets, each with its own pitch and rhythm (chirps of 3-4 pulses)
    for carrier, period, level in ((4600, 0.52, 0.06), (5150, 0.71, 0.045), (4100, 0.9, 0.035)):
        t_at = rng.uniform(0, period)
        while t_at < loop_s:
            for k in range(rng.integers(3, 5)):
                t = tvec(0.016, sr)
                pulse = np.sin(2 * np.pi * carrier * t) * np.sin(np.pi * t / 0.016)
                place(buf, level * pulse, int((t_at + k * 0.028) * sr), True)
            t_at += period * rng.uniform(0.92, 1.08)
    # a tokay gecko far off in the eaves: "to-kay, to-kay, to-kay" (nostalgic power-cut nights)
    at = 14.0
    for rep in range(3):
        for k, (f, d) in enumerate(((330, 0.13), (280, 0.24))):
            t = tvec(d, sr)
            buzz = np.sign(np.sin(2 * np.pi * f * t)) * 0.4 + np.sin(2 * np.pi * f * t)
            sig = band(buzz * np.sin(np.pi * t / d) ** 1.2 * (0.7 + 0.3 * np.sin(2 * np.pi * 55 * t)), sr, 150, 1400)
            place(buf, 0.05 * sig, int((at + rep * 0.85 + k * 0.2) * sr), True)
    write_wav("amb_dusk.wav", buf, sr, peak=0.5)


# --- sound effects ---------------------------------------------------------------------

def flipflop(seed: int) -> np.ndarray:
    """A rubber flip-flop step: sole slap, tiny body thud, then the heel flap catching up."""
    sr = SR_SFX
    rng = np.random.default_rng(seed)
    n = int(0.24 * sr)
    buf = np.zeros(n)
    t = tvec(0.05, sr)
    slap = band(rng.standard_normal(len(t)), sr, rng.uniform(900, 1300), rng.uniform(5200, 7000))
    slap *= np.exp(-t * rng.uniform(190, 260))
    thud = np.sin(2 * np.pi * rng.uniform(140, 190) * t) * np.exp(-t * 70.0) * 0.5
    place(buf, slap + thud, 0, False)
    flap_at = int(rng.uniform(0.065, 0.1) * sr)
    flap = band(rng.standard_normal(len(t)), sr, 700, 4200) * np.exp(-t * 300.0) * rng.uniform(0.35, 0.5)
    place(buf, flap, flap_at, False)
    grit = band(rng.standard_normal(n), sr, 2500, 9000) * np.exp(-np.arange(n) / sr * 40.0) * 0.05
    return fade(buf + grit, sr, 0.0005, 0.02)


def sfx_all() -> None:
    sr = SR_SFX
    for i in range(4):
        write_wav(f"step_{i + 1}.wav", flipflop(100 + i), sr, peak=0.8)

    rng = np.random.default_rng(42)
    # jump: a cloth whoosh with a small rising "bwip"
    t = tvec(0.22, sr)
    whoosh = band(rng.standard_normal(len(t)), sr, 500, 2600) * np.sin(np.pi * np.clip(t / 0.2, 0, 1)) ** 2
    f = np.linspace(330, 640, len(t))
    bwip = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t * 18.0) * np.minimum(1, t / 0.008)
    write_wav("jump.wav", fade(0.5 * whoosh / np.max(np.abs(whoosh)) + 0.35 * bwip, sr), sr, peak=0.7)

    # land: soft thump, a little grit, and the flip-flop slap
    t = tvec(0.3, sr)
    f = np.linspace(95, 52, len(t))
    thump = np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-t * 16.0)
    crunch = band(rng.standard_normal(len(t)), sr, 200, 1800) * np.exp(-t * 40.0) * 0.4
    land = thump + crunch
    place(land, 0.6 * flipflop(7)[: len(t)], 0, False)
    write_wav("land.wav", fade(land, sr), sr, peak=0.8)

    # parasol open: papery "fwump" with flutter, then a soft pop as it catches the air
    t = tvec(0.42, sr)
    env = np.clip(t / 0.12, 0, 1) ** 1.5 * np.exp(-np.clip(t - 0.12, 0, None) * 9.0)
    flutter = 0.6 + 0.4 * np.sin(2 * np.pi * 24 * t)
    paper = band(rng.standard_normal(len(t)), sr, 300, 3400) * env * flutter
    pop = np.sin(2 * np.pi * 185 * t) * np.exp(-np.clip(t - 0.13, 0, None) * 30.0) * (t > 0.13) * 0.6
    write_wav("parasol_open.wav", fade(paper / np.max(np.abs(paper)) + pop, sr), sr, peak=0.65)

    # parasol close: quick swish and a paper fold tick
    t = tvec(0.2, sr)
    swish = band(rng.standard_normal(len(t)), sr, 800, 4500) * np.sin(np.pi * t / 0.2) ** 2
    tick = band(rng.standard_normal(len(t)), sr, 2000, 8000) * np.exp(-np.clip(t - 0.15, 0, None) * 400) * (t > 0.15)
    write_wav("parasol_close.wav", fade(swish / np.max(np.abs(swish)) * 0.6 + tick * 0.5, sr), sr, peak=0.5)

    # bottle cap: tin clink, then a three-note marimba sparkle (C6 E6 G6)
    t = tvec(0.9, sr)
    clink = np.zeros(len(t))
    for f, a, d in ((2870, 1.0, 9), (2905, 0.6, 9), (4130, 0.7, 13), (5640, 0.45, 17), (7380, 0.3, 24), (9120, 0.18, 30)):
        clink += a * np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * np.exp(-t * d)
    clink *= np.minimum(1, t / 0.001)
    cap = 0.5 * clink / np.max(np.abs(clink))
    for k, m in enumerate((84, 88, 91)):
        place(cap, 0.32 * marimba(midi(m), sr, 0.7), int((0.06 + k * 0.065) * sr), False)
    write_wav("cap.wav", fade(cap, sr), sr, peak=0.8)

    # UI: wooden ticks and taps, paper rustle, a time-of-day chime, a bubbly "you're back" pop
    def wood(f1: float, f2: float, dur: float, decay: float) -> np.ndarray:
        tt = tvec(dur, sr)
        s = np.sin(2 * np.pi * f1 * tt) * np.exp(-tt * decay) + 0.45 * np.sin(2 * np.pi * f2 * tt) * np.exp(-tt * decay * 1.8)
        s += band(rng.standard_normal(len(tt)), sr, 1500, 6000) * np.exp(-tt * 900) * 0.3
        return fade(s, sr, 0.0005, 0.01)

    write_wav("ui_move.wav", wood(1750, 4100, 0.05, 110), sr, peak=0.35)
    write_wav("ui_press.wav", wood(920, 2480, 0.12, 48), sr, peak=0.6)
    write_wav("ui_back.wav", wood(610, 1690, 0.12, 46), sr, peak=0.55)
    t = tvec(0.32, sr)
    rustle = np.zeros(len(t))
    for at in np.sort(rng.uniform(0, 0.26, 14)):
        g = band(rng.standard_normal(int(0.02 * sr)), sr, 1800, 9000) * np.exp(-tvec(0.02, sr) * 220)
        place(rustle, g * rng.uniform(0.3, 1.0), int(at * sr), False)
    write_wav("ui_open.wav", fade(rustle, sr), sr, peak=0.45)
    chime = np.zeros(int(2.0 * sr))
    for k, m in enumerate((72, 79, 84)):
        place(chime, marimba(midi(m), sr, 1.8), int(k * 0.16 * sr), False)
    write_wav("phase_chime.wav", reverb(chime, sr, 1.2, 0.3, 9, circular=False), sr, peak=0.5)
    pop = np.zeros(int(0.5 * sr))
    for k, f0 in enumerate((420, 560, 760)):
        tt = tvec(0.09, sr)
        f = np.linspace(f0, f0 * 1.6, len(tt))
        place(pop, np.sin(2 * np.pi * np.cumsum(f) / sr) * np.sin(np.pi * tt / 0.09), int(k * 0.08 * sr), False)
    write_wav("return_pop.wav", fade(pop, sr), sr, peak=0.5)


if __name__ == "__main__":
    sfx_all()
    amb_day()
    amb_dusk()
    music_day()
    music_dusk()
