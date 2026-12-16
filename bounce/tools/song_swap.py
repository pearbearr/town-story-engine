"""Use YOUR song for a dance video (for example your own copy of "Dead Fresh") instead of the stand-in beat.

    python bounce/tools/song_swap.py bounce/clips/<name> [--song path] [--start 42.5]
    python make_video.py post <name>                     (then: a few seconds, redoes only the sound)

The video's dances follow a beat grid (audio/beats.json, made by beat_music.py). This finds your song's tempo and
beats, then stretches it onto that grid, region by region (the speed-ups in the story speed the song up too, the
"stop" winds it down like a tape, the "drop" brings it back in on a downbeat), so every move still lands on the beat.
Nothing has to be rendered again.

--song   default: <clip>/audio/song.* (mp3, wav, m4a ...)
--start  where in the song the music should begin (seconds). Default: the start of its loudest stretch (the hook).
The stand-in is kept as audio/music_standin.wav; delete audio/music.wav and run beat_music.py to get it back.
"""
import argparse
import glob
import json
import os
import subprocess
import sys
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
SR = 48000
ASR = 22050
HOP = 256


def decode(path, sr):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0


def onset_envelope(x):
    n = 1024
    win = np.hanning(n)
    frames = np.lib.stride_tricks.sliding_window_view(x, n)[::HOP] * win
    mag = np.abs(np.fft.rfft(frames, axis=1))
    logm = np.log1p(10 * mag)
    flux = np.maximum(0, np.diff(logm, axis=0)).sum(axis=1)
    flux = np.concatenate([[0], flux])
    flux -= np.convolve(flux, np.ones(16) / 16, "same")          # local mean removed: onsets stand out
    return np.maximum(flux, 0)


def tempo_and_phase(env):
    """BPM (70-180, leaning to 85-150) and the first beat time from the onset envelope."""
    fps = ASR / HOP
    env = env - env.mean()
    ac = np.correlate(env, env, "full")[len(env) - 1:]
    best, best_s = None, -1e9
    for bpm in np.arange(70, 180, 0.25):
        lag = 60 * fps / bpm
        i = int(lag)
        v = ac[i] * (1 - (lag - i)) + ac[i + 1] * (lag - i)
        v *= np.exp(-0.5 * ((np.log2(bpm / 115.0)) / 0.6) ** 2)       # prefer common dance tempos
        if v > best_s:
            best, best_s = bpm, v
    period = 60 * fps / best
    scores = [env[np.round(np.arange(ph, len(env) - 1, period)).astype(int)].sum() for ph in np.arange(0, period, 0.5)]
    phase = np.arange(0, period, 0.5)[int(np.argmax(scores))]
    return float(best), float(phase / fps)


def track_beats(env, bpm, first, n_max):
    """Follow the real beats: each predicted beat snaps toward the strongest onset within +-70 ms, and the beat
    length adapts slowly, so a slightly wrong tempo or a drifting song never piles up into an offset."""
    fps = ASR / HOP
    period = 60.0 / bpm
    t, out = first, []
    w = int(0.07 * fps)
    while t < n_max and len(out) < 100000:
        i = int(round(t * fps))
        lo, hi = max(0, i - w), min(len(env), i + w + 1)
        if hi - lo > 2:
            j = lo + int(np.argmax(env[lo:hi]))
            if env[j] > 2.0 * (np.mean(env[lo:hi]) + 1e-9):
                t = 0.6 * (j / fps) + 0.4 * t
        if out:
            period = 0.92 * period + 0.08 * min(max(t - out[-1], 0.8 * period), 1.25 * period)
        out.append(t)
        t += period
    return out


def bar_phase(x, beats):
    """Which beat of 4 is the "1": the phase whose beats carry the most kick drum (energy under ~150 Hz)."""
    from scipy.signal import butter, sosfilt
    low = np.abs(sosfilt(butter(4, 150, "low", fs=ASR, output="sos"), x))
    e = [float(low[int(b * ASR):int(b * ASR) + int(0.08 * ASR)].mean()) for b in beats if b * ASR + 0.08 * ASR < len(x)]
    return int(np.argmax([np.mean(e[p::4]) for p in range(4)])) if len(e) >= 8 else 0


def loudest_start(x, beats, span=16):
    """The beat that starts the loudest `span`-beat stretch (the hook), on the "1" of a bar."""
    ph = bar_phase(x, beats)
    rms = []
    for k in range(ph, len(beats) - span, 4):
        a, b = int(beats[k] * ASR), int(beats[k + span] * ASR)
        rms.append((float(np.sqrt(np.mean(x[a:b] ** 2))), k))
    return max(rms)[1] if rms else ph


def stretch(song_path, t0, length, factor, out):
    """song[t0 : t0 + length * factor] played `factor` times faster (pitch kept) -> out (48 kHz mono wav)."""
    f, chain = factor, []
    while f > 2.0:
        chain.append("atempo=2.0")
        f /= 2.0
    while f < 0.5:
        chain.append("atempo=0.5")
        f /= 0.5
    chain.append("atempo=%.6f" % f)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "%.4f" % max(0.0, t0), "-t", "%.4f" % (length * factor + 0.2),
                    "-i", song_path, "-filter:a", ",".join(chain), "-ac", "1", "-ar", str(SR), out], check=True)
    w = wave.open(out)
    y = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768.0
    w.close()
    n = int(length * SR)
    return np.pad(y, (0, max(0, n - len(y))))[:n]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clip")
    ap.add_argument("--song")
    ap.add_argument("--start", type=float)
    a = ap.parse_args()
    clip = os.path.abspath(a.clip)
    A = os.path.join(clip, "audio")
    song = a.song or next(iter(sorted(glob.glob(os.path.join(A, "song.*")))), None)
    if not song:
        sys.exit("Put your song in %s as song.mp3 first (or give --song path/to/song.mp3)." % A)
    grid = json.load(open(os.path.join(A, "beats.json")))
    vbeats = grid["beats"]
    cues = json.load(open(os.path.join(A, "music_cues.json")))
    x = decode(song, ASR)
    env = onset_envelope(x)
    bpm, first = tempo_and_phase(env)
    sbeats = track_beats(env, bpm, first, len(x) / ASR)
    k0 = int(round(((a.start - first) * bpm / 60.0))) if a.start is not None else loudest_start(x, sbeats)
    k0 = max(0, min(k0, len(sbeats) - 8))
    print("your song: %.1f bpm, first beat %.2f s; the music starts at %.1f s of the song" % (bpm, first, sbeats[k0]))
    # regions of steady tempo in the video, cut at the stop / drop
    import beat_music as BM
    cfg, ctimes, duration = BM.cue_times(clip)
    stop = next((t for t, w, _v in ctimes if w == "stop"), None)
    drop = next((t for t, w, _v in ctimes if w == "drop"), None)
    total = int((vbeats[-1] + 1.0) * SR)
    out = np.zeros(total, np.float32)
    tmp = os.path.join(A, "_swap.wav")
    vb = np.asarray(vbeats)
    i, k = 0, k0
    while i < len(vb) - 1:
        t_a = vb[i]
        if stop is not None and stop - 1e-6 <= t_a and (drop is None or t_a < drop - 1e-3):
            i += 1
            continue
        if drop is not None and abs(t_a - drop) < 1e-3:
            k = k0                                                   # the drop starts the hook again
        Lv = vb[i + 1] - vb[i]
        j = i + 1                                                    # extend while the tempo stays the same
        while j < len(vb) - 1 and abs((vb[j + 1] - vb[j]) - Lv) < 1e-3 and not (drop is not None and abs(vb[j] - drop) < 1e-3) \
                and not (stop is not None and vb[j] >= stop - 1e-6 and (drop is None or vb[j] < drop)):
            j += 1
        n_beats = j - i
        Ls = 60.0 / bpm
        m = min((0.5, 1.0, 2.0), key=lambda mm: abs(np.log(Ls * mm / Lv)))   # half / double time if closer
        k_end = min(len(sbeats) - 1, k + int(round(n_beats * m)))
        span = sbeats[k_end] - sbeats[min(k, len(sbeats) - 1)]                 # the song's real length of it
        factor = span / (n_beats * Lv) if span > 0 else Ls * m / Lv
        seg = stretch(song, sbeats[min(k, len(sbeats) - 1)], n_beats * Lv, factor, tmp)
        s0 = int(t_a * SR)
        f = min(int(0.01 * SR), len(seg) // 4)
        seg[:f] *= np.linspace(0, 1, f)
        out[s0:s0 + len(seg)] += seg[: max(0, total - s0)]
        k += int(round(n_beats * m))
        i = j
    if stop is not None:                                             # tape stop, like the stand-in
        i0, L = int(max(0.0, stop - 0.7) * SR), int(0.7 * SR)
        segx = out[i0:i0 + L].copy()
        pos = np.cumsum(np.linspace(1.0, 0.05, L))
        pos = pos[pos < len(segx) - 1]
        out[i0:i0 + L] = 0
        out[i0:i0 + len(pos)] = np.interp(pos, np.arange(len(segx)), segx) * np.linspace(1, 0, len(pos))
        out[i0 + L:int(drop * SR) if drop else total] = 0
    os.remove(tmp)
    mp = os.path.join(A, "music.wav")
    if os.path.exists(mp) and not os.path.exists(os.path.join(A, "music_standin.wav")):
        os.replace(mp, os.path.join(A, "music_standin.wav"))
    peak = np.abs(out).max() + 1e-9
    w = wave.open(mp, "w")
    w.setnchannels(1)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes((np.clip(out / peak * 0.89, -1, 1) * 32767).astype(np.int16).tobytes())
    w.close()
    print("your song is on the beat grid -> %s\nnow run:  python make_video.py post %s" % (mp, os.path.basename(clip)))


if __name__ == "__main__":
    main()
