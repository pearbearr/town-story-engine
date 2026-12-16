"""The music for a dance video: a beat grid the three.js dances follow, and an original stand-in hip-hop track.

    python bounce/tools/beat_music.py <clip>

Reads plan.json "music" and timings.json (run it after the voice). Writes, in <clip>/audio/:
    beats.json        {"beats": [abs seconds...], "downbeat": 0, "bpm": [[t, bpm]...]}  (the dances' grid)
    music.wav         the stand-in track: 808 kick + bass, claps, rolling hats, a bell riff, chord pad (numpy)
    music_cues.json   level per stretch for audio_tools/mix.py: [[t0, t1, "bed" | "up" | "off"]]
plan.json:
    "music": {"bpm": 102,
              "cues": [[beat, at, what, value?], ...]}       beat = plan beat index, at = "w3" / "end" / seconds
        what: "up" (dance break: loud, no ducking), "bed" (under the narration), "bpm" (tempo change to value at the
              next beat), "stop" (tape stop: the music winds down and goes silent), "drop" (back in on a downbeat
              with a crash, loud)
To use YOUR song instead (e.g. your own copy of "Dead Fresh"): put it at <clip>/audio/song.mp3 and run
bounce/tools/song_swap.py <clip>: it stretches the song onto this same beat grid, so the dances stay on the beat.
"""
import json
import math
import os
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
SR = 48000
RS = np.random.RandomState(3)


# ------------------------------------------------------------------ timing: plan cues -> beat grid

def cue_times(clip):
    import plan_story as PS
    plan = PS.Plan(clip)
    beats = plan.p["beats"]
    cfg = plan.p.get("music", {})

    def at(bi, v):
        b = beats[bi]
        if v == "end":
            return b["_t1"]
        if isinstance(v, (int, float)):
            return b["_t0"] + v
        return PS._at(b, v, 0.0)
    cues = []
    for c in cfg.get("cues", []):
        cues.append((at(c[0], c[1]), c[2], c[3] if len(c) > 3 else None))
    cues.sort(key=lambda c: c[0])
    return cfg, cues, plan.duration


def beat_grid(bpm0, cues, duration):
    """Beats from 0 s at bpm0; tempo changes at the next beat after their cue; a "drop" re-phases the grid so the
    drop lands exactly on a downbeat (beat index divisible by 4)."""
    beats, bpms = [0.0], [[0.0, bpm0]]
    bpm = bpm0
    pend = [c for c in cues if c[1] in ("bpm", "drop")]
    t = 0.0
    while t < duration + 3.0:
        nxt = t + 60.0 / bpm
        for c in list(pend):
            if c[1] == "bpm" and c[0] <= nxt:
                bpm = float(c[2])
                bpms.append([round(nxt, 4), bpm])
                pend.remove(c)
            elif c[1] == "drop" and c[0] <= nxt + 1e-9:
                # silent stretch before the drop: fill with beats so the drop is beat 4k, exactly at its time
                n = len(beats)
                k = (4 - n % 4) % 4 or 4
                gap = c[0] - t
                if gap > 0:
                    for j in range(1, k):
                        beats.append(t + gap * j / k)
                    nxt = c[0]
                bpm = float(c[2]) if c[2] else bpm
                bpms.append([round(c[0], 4), bpm])
                pend.remove(c)
        beats.append(nxt)
        t = nxt
    return beats, bpms


# ------------------------------------------------------------------ instruments

def tt(d):
    return np.arange(int(d * SR)) / SR


def kick(gain=1.0):
    t = tt(0.42)
    f = 46 + 95 * np.exp(-t * 28)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) * np.exp(-t * 7.5) + 0.25 * np.sin(2 * ph) * np.exp(-t * 18)
    x[:int(0.004 * SR)] += RS.randn(int(0.004 * SR)) * 0.4                  # click
    return np.tanh(1.6 * x) * gain


def clap(gain=1.0):
    t = tt(0.32)
    n = RS.randn(len(t))
    env = np.zeros(len(t))
    for k, o in enumerate((0.0, 0.011, 0.022)):                              # three quick hands
        i = int(o * SR)
        env[i:] += np.exp(-(t[: len(t) - i]) * (90 if k < 2 else 16)) * (0.7 if k < 2 else 1.0)
    x = n * env
    x = _bandpass(x, 900, 3200)
    return x / (np.abs(x).max() + 1e-9) * 0.8 * gain


def hat(open_=False, gain=1.0):
    t = tt(0.22 if open_ else 0.05)
    x = RS.randn(len(t)) * np.exp(-t * (14 if open_ else 95))
    x = _highpass(x, 7000)
    return x / (np.abs(x).max() + 1e-9) * 0.35 * gain


def crash(gain=1.0):
    t = tt(1.6)
    x = _highpass(RS.randn(len(t)), 4000) * np.exp(-t * 2.4)
    return x / (np.abs(x).max() + 1e-9) * 0.5 * gain


def bell(freq, gain=1.0, dur=0.6):
    t = tt(dur)
    mod = np.sin(2 * np.pi * freq * 3.5 * t) * 1.2 * np.exp(-t * 9)
    x = np.sin(2 * np.pi * freq * t + mod) * np.exp(-t * 5.5)
    x += 0.3 * np.sin(2 * np.pi * freq * 2 * t) * np.exp(-t * 9)
    a = int(0.003 * SR)
    x[:a] *= np.linspace(0, 1, a)
    return x * 0.32 * gain


def riser(dur):
    t = tt(dur)
    x = RS.randn(len(t))
    x = _highpass(x, 1500) * (t / dur) ** 2.2
    return x * 0.25


def _onepole(x, fc, high=False):
    a = math.exp(-2 * math.pi * fc / SR)
    y = np.zeros_like(x)
    acc = 0.0
    # vectorised-enough: process in chunks with a python loop over samples would be slow; use lfilter if scipy
    try:
        from scipy.signal import lfilter
        y = lfilter([1 - a], [1, -a], x)
    except Exception:                                                        # pragma: no cover
        for i, v in enumerate(x):
            acc = (1 - a) * v + a * acc
            y[i] = acc
    return x - y if high else y


def _highpass(x, fc):
    return _onepole(_onepole(x, fc, True), fc, True)


def _bandpass(x, lo, hi):
    return _onepole(_highpass(x, lo), hi)


# F minor: i - VI - III - VII (Fm, Db, Ab, Eb), one chord per bar
ROOTS = [87.31, 69.30, 103.83, 77.78]                                        # F2 Db2 Ab2 Eb2
CHORDS = [[349.2, 415.3, 523.3], [277.2, 349.2, 415.3], [415.3, 523.3, 622.3], [311.1, 392.0, 466.2]]
RIFF = [(0, 698.5), (3, 830.6), (6, 1046.5), (8, 932.3), (11, 830.6), (14, 698.5),          # 2 bars, 16th steps
        (16, 622.3), (19, 698.5), (22, 830.6), (24, 1046.5), (26, 1244.5), (28, 1046.5), (30, 932.3)]
KICK = [0, 7, 10]
CLAP = [4, 12]


def render(beats, cues, duration):
    n = int((duration + 1.0) * SR)
    drums, bass, mel, pad, fx = (np.zeros(n) for _ in range(5))
    up_times = [c[0] for c in cues if c[1] in ("up", "drop")]
    stop = next((c[0] for c in cues if c[1] == "stop"), None)
    drop = next((c[0] for c in cues if c[1] == "drop"), None)

    def put(buf, x, t, g=1.0):
        i = int(t * SR)
        if 0 <= i < n:
            m = min(len(x), n - i)
            buf[i:i + m] += x[:m] * g

    silent = lambda t: stop is not None and stop - 1e-6 <= t and (drop is None or t < drop - 1e-3)  # noqa: E731
    for bi in range(len(beats) - 1):
        b0, b1 = beats[bi], beats[bi + 1]
        bl = b1 - b0
        bar, pos = bi // 4, bi % 4
        for s4 in range(4):                                                  # 16th steps inside this beat
            step = pos * 4 + s4
            t = b0 + s4 * bl / 4
            if silent(t) or t > duration + 0.5:
                continue
            step32 = (bar % 2) * 16 + step
            if step in KICK:
                put(drums, kick(), t, 0.9)
            if step in CLAP:
                put(drums, clap(), t, 0.55)
            roll = (bar % 2 == 1) and step >= 12
            if step % 2 == 0 or roll:
                put(drums, hat(gain=0.55 + 0.25 * (step % 4 == 0)), t, 0.5)
            if roll and s4 % 2 == 1:                                         # triplet-ish flutter on the roll
                put(drums, hat(gain=0.4), t + bl / 12, 0.4)
            if step == 14 and bar % 2 == 0:
                put(drums, hat(open_=True), t, 0.35)
            for st, f in RIFF:
                if st == step32:
                    put(mel, bell(f), t, 1.0)
        if pos == 0 and not silent(b0):                                      # bass + pad per bar
            ch = bar % 4
            blen = 4 * bl
            tb = tt(min(blen, duration + 0.5 - b0) if b0 < duration else 0.01)
            f = ROOTS[ch]
            x = np.sin(2 * np.pi * f * tb) + 0.35 * np.sin(4 * np.pi * f * tb)
            env = np.minimum(1, tb / 0.01) * np.exp(-tb * 0.9)
            for kk in KICK[1:]:                                              # re-trigger on the syncopated kicks
                ti = kk * bl / 4
                env += (tb >= ti) * np.exp(-np.clip(tb - ti, 0, None) * 2.2) * 0.6
            put(bass, np.tanh(1.8 * x * env) * 0.55, b0)
            for fc in CHORDS[ch]:
                y = np.sin(2 * np.pi * fc * tb) * 0.06 * np.minimum(1, tb / 0.25) * np.exp(-tb * 0.35)
                put(pad, y, b0)
    for t in up_times:                                                       # crash on every lift, riser into it
        put(fx, crash(), t, 0.8)
        if t > 1.2:
            put(fx, riser(1.0), t - 1.0, 0.8)
    mix = drums * 0.9 + bass * 0.8 + mel * 0.55 + pad + fx
    if stop is not None:                                                     # tape stop: wind down over 0.7 s
        i0, L = int(max(0.0, stop - 0.7) * SR), int(0.7 * SR)
        seg = mix[i0:i0 + L].copy()
        rate = np.linspace(1.0, 0.05, L)
        pos = np.cumsum(rate)
        pos = pos[pos < len(seg) - 1]
        wound = np.interp(pos, np.arange(len(seg)), seg) * np.linspace(1, 0, len(pos))
        mix[i0:i0 + L] = 0
        mix[i0:i0 + len(wound)] = wound
        j = i0 + L
        k = int(drop * SR) if drop else n
        mix[j:k] = 0
    peak = np.abs(mix).max() + 1e-9
    return np.tanh(mix / peak * 1.3) * 0.89


def cue_levels(cues, duration):
    out, cur, t0 = [], "bed", 0.0
    for t, what, _v in cues:
        mode = {"up": "up", "drop": "up", "bed": "bed", "stop": "off"}.get(what)
        if mode is None or mode == cur:
            continue
        if t > t0:
            out.append([round(t0, 3), round(t, 3), cur])
        cur, t0 = mode, t
    out.append([round(t0, 3), round(duration + 1.0, 3), cur])
    return out


def main(clip):
    cfg, cues, duration = cue_times(clip)
    bpm = float(cfg.get("bpm", 102))
    beats, bpms = beat_grid(bpm, cues, duration)
    A = os.path.join(clip, "audio")
    os.makedirs(A, exist_ok=True)
    json.dump(dict(beats=[round(b, 4) for b in beats], downbeat=0, bpm=bpms), open(os.path.join(A, "beats.json"), "w"))
    json.dump(cue_levels(cues, duration), open(os.path.join(A, "music_cues.json"), "w"))
    x = render(beats, cues, duration)
    w = wave.open(os.path.join(A, "music.wav"), "w")
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())
    w.close()
    print("music: %d beats, tempo %s, %.1f s, cues %s" % (len(beats), bpms, duration, cue_levels(cues, duration)))


if __name__ == "__main__":
    main(os.path.abspath(sys.argv[1]))
