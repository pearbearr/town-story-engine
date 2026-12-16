"""Synthesize the clock-tower sounds for "never be late" into assets/sfx (48 kHz mono, peak 0.9, made from scratch,
so they are free to use like the CC0 packs):

    bell_0, bell_1       the big tower bell: DONG (inharmonic bell partials, slow beating, strike clank)
    ice_freeze_0..2      someone freezes solid: frost crackle, hiss and a crystal shimmer
    ice_shatter_0..2     the ice bursts off: crack, glassy tinkles, debris
    clock_tick_0, _1     tick / tock
    gear_grind_0         big gears grinding and screaming (about 2.6 s)
    clock_spin_0         clock hands spinning fast: a ratchet that speeds up, with a whir (about 2 s)

    python tools/make_clock_sfx.py
"""
import os
import wave

import numpy as np
from scipy.signal import butter, sosfilt

SR = 48000
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "sfx")


def t_(d):
    return np.arange(int(d * SR)) / SR


def bp(x, lo, hi, order=4):
    sos = butter(order, [lo / (SR / 2), min(hi / (SR / 2), 0.999)], btype="band", output="sos")
    return sosfilt(sos, x)


def hp(x, f, order=4):
    return sosfilt(butter(order, f / (SR / 2), btype="high", output="sos"), x)


def lp(x, f, order=4):
    return sosfilt(butter(order, f / (SR / 2), btype="low", output="sos"), x)


def save(name, x, peak=0.9):
    x = np.asarray(x, dtype=np.float64)
    fade = int(0.02 * SR)
    x[-fade:] *= np.linspace(1, 0, fade)
    x = x / (np.abs(x).max() + 1e-9) * peak
    w = wave.open(os.path.join(OUT, name + ".wav"), "w")
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((x * 32767).astype(np.int16).tobytes())
    w.close()
    print("  %-14s %.2f s" % (name, len(x) / SR))


def bell(prime, seed, d=5.5):
    rng = np.random.RandomState(seed)
    t = t_(d)
    # (ratio to the prime, amplitude, T60 seconds): hum, prime, tierce, quint, nominal and the upper partials
    parts = [(0.5, 0.55, 7.0), (1.0, 0.5, 5.0), (1.19, 0.42, 4.0), (1.5, 0.22, 3.0), (2.0, 0.85, 3.6),
             (2.5, 0.22, 2.2), (2.66, 0.2, 2.0), (3.0, 0.3, 1.8), (4.03, 0.16, 1.2), (5.4, 0.1, 0.8),
             (6.7, 0.07, 0.5), (8.2, 0.05, 0.35)]
    x = np.zeros_like(t)
    for r, a, t60 in parts:
        f = prime * r
        beat = rng.uniform(0.4, 1.4)                         # each partial is a slightly detuned pair: the warble
        ph = rng.uniform(0, 2 * np.pi, 2)
        decay = np.exp(-6.9 * t / t60)
        x += a * decay * (np.sin(2 * np.pi * f * t + ph[0]) + 0.6 * np.sin(2 * np.pi * (f + beat) * t + ph[1]))
    clank = bp(rng.randn(len(t)), 1500, 7000) * np.exp(-t / 0.018) * 1.6   # the clapper hit
    thump = np.sin(2 * np.pi * prime * 0.5 * t) * np.exp(-t / 0.05) * 0.8
    x = x + clank + thump
    x *= np.minimum(1, t / 0.002)
    return x


def ice_freeze(seed, d=0.75):
    rng = np.random.RandomState(seed)
    t = t_(d)
    n = len(t)
    clicks = np.zeros(n)
    env = np.exp(-((t - 0.12) / 0.16) ** 2)                 # crackle density: a quick swell
    k = rng.rand(n) < 0.012 * env
    clicks[k] = rng.uniform(-1, 1, k.sum())
    crackle = bp(clicks, 2500, 9000) * 3.0
    hiss = bp(rng.randn(n), 4000, 11000) * np.minimum(1, t / 0.03) * np.exp(-t / 0.22) * 0.35
    shimmer = np.zeros(n)
    for i in range(8):
        f = rng.uniform(2400, 6800)
        t0 = 0.04 + i * 0.035 + rng.uniform(0, 0.02)
        tt = np.clip(t - t0, 0, None)
        shimmer += (t >= t0) * np.sin(2 * np.pi * f * tt) * np.exp(-tt / rng.uniform(0.08, 0.2)) * 0.22
    lock = np.sin(2 * np.pi * (220 - 80 * t) * t) * np.exp(-t / 0.06) * 0.6      # the solid "lock" thunk
    return crackle + hiss + shimmer + lock


def ice_shatter(seed, d=1.0):
    rng = np.random.RandomState(seed)
    t = t_(d)
    n = len(t)
    crack = hp(rng.randn(n), 900) * np.exp(-t / 0.012) * 1.4 + np.sin(2 * np.pi * 120 * t) * np.exp(-t / 0.04)
    tink = np.zeros(n)
    for i in range(34):
        t0 = 0.01 + (rng.rand() ** 1.8) * 0.85                 # dense at first, then the debris settles
        tt = np.clip(t - t0, 0, None)
        on = t >= t0
        f = rng.uniform(2000, 8500)
        dec = rng.uniform(0.03, 0.14)
        amp = rng.uniform(0.15, 0.5) * (1.2 - t0)
        for r, ra in ((1.0, 1.0), (2.37, 0.45), (3.9, 0.2)):
            tink += on * amp * ra * np.sin(2 * np.pi * f * r * tt) * np.exp(-tt / dec)
    debris = bp(rng.randn(n), 3000, 10000) * np.exp(-t / 0.25) * 0.25
    return crack + tink + debris


def tick(f_res, seed, d=0.08):
    rng = np.random.RandomState(seed)
    t = t_(d)
    click = hp(rng.randn(len(t)), 2500) * np.exp(-t / 0.003)
    body = np.sin(2 * np.pi * f_res * t) * np.exp(-t / 0.018) * 0.7
    return click + body


def gear_grind(seed, d=2.6):
    rng = np.random.RandomState(seed)
    t = t_(d)
    n = len(t)
    env = np.minimum(1, t / 0.08) * np.minimum(1, (d - t) / 0.4)
    teeth = 28 + 10 * t                                         # tooth rate rises as it strains
    phase = 2 * np.pi * np.cumsum(teeth) / SR
    rumble = bp(rng.randn(n), 60, 900) * (0.6 + 0.4 * np.sign(np.sin(phase))) * 1.2
    tone = np.sign(np.sin(2 * np.pi * 85 * t)) * 0.25 + 0.15 * np.sin(2 * np.pi * 170 * t)
    tone = lp(tone, 1200)
    scream_f = 1900 + 500 * np.clip((t - 0.3) / 1.4, 0, 1) + 60 * np.sin(2 * np.pi * 7 * t)
    scream = np.sin(2 * np.pi * np.cumsum(scream_f) / SR) * np.clip((t - 0.25) / 0.4, 0, 1) * 0.35
    scream += bp(rng.randn(n), 1800, 3200) * np.clip((t - 0.25) / 0.4, 0, 1) * 0.25
    clanks = np.zeros(n)
    for t0 in (0.0, 0.55, 1.2, 1.9):
        tt = np.clip(t - t0, 0, None)
        clanks += (t >= t0) * bp(rng.randn(n), 400, 5000) * np.exp(-tt / 0.04) * 1.2
    return (rumble + tone + scream + clanks) * env


def clock_spin(seed, d=2.0):
    rng = np.random.RandomState(seed)
    t = t_(d)
    n = len(t)
    rate = 9 + 38 * np.clip(t / 1.2, 0, 1) ** 1.5              # ratchet clicks per second: speeding up
    phase = np.cumsum(rate) / SR
    hit = np.diff(np.floor(phase), prepend=0) > 0
    clicks = np.zeros(n)
    clicks[hit] = 1.0
    rat = bp(np.convolve(clicks, np.exp(-np.arange(int(0.01 * SR)) / (0.0025 * SR)), "same")
             * rng.uniform(0.7, 1.0, n), 1200, 7000) * 2.0
    whir = bp(rng.randn(n), 300, 2500) * np.clip(t / 1.0, 0, 1) * 0.3
    whir *= 0.6 + 0.4 * np.sin(2 * np.pi * np.cumsum(rate / 2) / SR)
    env = np.minimum(1, t / 0.05) * np.minimum(1, (d - t) / 0.3)
    return (rat + whir) * env


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    print("writing to", OUT)
    save("bell_0", bell(165.0, 1))
    save("bell_1", bell(156.0, 2))
    for i in range(3):
        save("ice_freeze_%d" % i, ice_freeze(10 + i))
        save("ice_shatter_%d" % i, ice_shatter(20 + i))
    save("clock_tick_0", tick(1400, 3))
    save("clock_tick_1", tick(820, 4))
    save("gear_grind_0", gear_grind(5))
    save("clock_spin_0", clock_spin(6))
