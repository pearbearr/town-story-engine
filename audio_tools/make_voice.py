"""Make the narration for a video: <clip>/audio/vo_raw.(mp3|wav), from the clip's script.txt.

    python audio_tools/make_voice.py <clip_dir>                 use the voice picked in settings.json
    python audio_tools/make_voice.py <clip_dir> --provider kokoro --voice am_puck
    python audio_tools/make_voice.py --list [provider]          show some voices you can pick

Three ways to make the voice (pick one in settings.json -> "voice" -> "provider"):

    edge        FREE. Microsoft's online voices (no account, no key). Needs internet.     (default)
    kokoro      FREE. Runs on your own computer, works offline. Downloads ~340 MB the first time.
    elevenlabs  The best voices. Needs an ElevenLabs key in keys.env (free plan: about 10 minutes a month).
    fish        Fish Audio voices (fish.audio, any voice from a fish.audio/m/<id> link). Needs FISH_API_KEY in
                keys.env. The story is sent in small pieces (settings "fish_chunk") and joined back together.

If the picked one fails, the free ones are tried next, so you always get a voice.
"""
import argparse
import asyncio
import glob
import json
import os
import re
import subprocess
import sys
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import settings  # noqa: E402

DEFAULT_VOICE = {"edge": "en-US-AndrewNeural", "kokoro": "am_puck", "elevenlabs": "TX3LPaxmHKxFdv7VOQHJ",
                 "fish": "5355e61fa47849b4bac5a3417837eb58"}
SOME_VOICES = {
    "edge": ["en-US-AndrewNeural (young man, default)", "en-US-BrianNeural (relaxed man)",
             "en-US-ChristopherNeural (deep man)", "en-US-EricNeural (bright man)", "en-US-AvaNeural (young woman)",
             "en-US-JennyNeural (friendly woman)", "en-US-AnaNeural (kid girl)", "en-GB-RyanNeural (British man)",
             "...all of them: python -m edge_tts --list-voices"],
    "kokoro": ["am_puck (young man, default)", "am_michael (man)", "am_adam (deep man)", "am_echo (man)",
               "af_heart (woman)", "af_bella (woman)", "af_nicole (soft woman)", "bm_george (British man)"],
    "elevenlabs": ["TX3LPaxmHKxFdv7VOQHJ (Liam, default)", "pNInz6obpgDQGcFmaJgB (Adam)",
                   "ErXwobaYiN019PkySvjV (Antoni)", "...or paste any voice id from elevenlabs.io/app/voice-library"],
    "fish": ["5355e61fa47849b4bac5a3417837eb58 (roblox rant: young, energetic guy, default)",
             "...or the id from any fish.audio/m/<id> link"],
}
KOKORO_DIR = os.path.join(os.path.expanduser("~"), ".cache", "kokoro")
KOKORO_FILES = {
    "kokoro-v1.0.onnx": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
    "voices-v1.0.bin": "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
}
MIN_BYTES = 2000  # a real voice file is bigger than this; a smaller vo_raw file is junk left by a voice that failed


def voice_file(clip):
    """The clip's voice (<clip>/audio/vo_raw.*), or None if there is no real one yet. An empty or tiny file, left
    behind by a voice that failed, doesn't count. Sorted, so the same file is picked every time."""
    for path in sorted(glob.glob(os.path.join(clip, "audio", "vo_raw.*"))):
        if os.path.getsize(path) >= MIN_BYTES:
            return path
    return None


def _remove_made(out_dir):
    """Delete the files the voices below make (vo_raw.mp3 / vo_raw.wav)."""
    for name in ("vo_raw.mp3", "vo_raw.wav"):
        path = os.path.join(out_dir, name)
        if os.path.exists(path):
            os.remove(path)


def edge(text, voice, speed, out_dir):
    import edge_tts
    rate = "%+d%%" % round((speed - 1.0) * 100)
    pitch = settings.load()["voice"].get("edge_pitch") or "+0Hz"     # e.g. "+20Hz" sounds younger
    path = os.path.join(out_dir, "vo_raw.mp3")
    asyncio.run(edge_tts.Communicate(text, voice, rate=rate, pitch=pitch).save(path))
    if os.path.getsize(path) < MIN_BYTES:
        raise RuntimeError("Microsoft sent back an empty voice file")
    return path


def kokoro_ready():
    return all(os.path.exists(os.path.join(KOKORO_DIR, f)) for f in KOKORO_FILES)


def kokoro_download():
    os.makedirs(KOKORO_DIR, exist_ok=True)
    for name, url in KOKORO_FILES.items():
        dst = os.path.join(KOKORO_DIR, name)
        if not os.path.exists(dst):
            print("downloading the free Kokoro voice model (%s, one time only)..." % name)
            urllib.request.urlretrieve(url, dst + ".part")
            os.replace(dst + ".part", dst)


def kokoro(text, voice, speed, out_dir):
    import numpy as np
    import soundfile as sf
    from kokoro_onnx import Kokoro
    kokoro_download()
    tts = Kokoro(os.path.join(KOKORO_DIR, "kokoro-v1.0.onnx"), os.path.join(KOKORO_DIR, "voices-v1.0.bin"))
    samples, sr = tts.create(text, voice=voice, speed=float(speed), lang="en-us")
    path = os.path.join(out_dir, "vo_raw.wav")
    sf.write(path, np.asarray(samples, dtype=np.float32), sr)
    return path


def elevenlabs(text, voice, speed, out_dir):
    key = settings.key("ELEVENLABS_API_KEY")
    if not key:
        raise RuntimeError("no ELEVENLABS_API_KEY in keys.env")
    req = urllib.request.Request(
        "https://api.elevenlabs.io/v1/text-to-speech/%s" % voice,
        data=json.dumps(dict(text=text, model_id="eleven_multilingual_v2",
                             voice_settings=dict(stability=0.45, similarity_boost=0.8,
                                                 speed=max(0.7, min(1.2, speed))))).encode(),
        headers={"xi-api-key": key, "Content-Type": "application/json", "Accept": "audio/mpeg"})
    path = os.path.join(out_dir, "vo_raw.mp3")
    try:
        data = urllib.request.urlopen(req, timeout=300).read()
    except urllib.error.HTTPError as e:
        raise RuntimeError("ElevenLabs said no (HTTP %d): %s" % (e.code, e.read()[:300].decode("utf8", "replace")))
    open(path, "wb").write(data)
    return path


def _chunks(text, limit):
    """Split the story at sentence ends into pieces of at most `limit` characters (a longer sentence stays whole)."""
    parts, cur = [], ""
    for s in re.split(r'(?<=[.!?])["\u201d]?\s+', text.strip()):
        if cur and len(cur) + 1 + len(s) > limit:
            parts.append(cur)
            cur = s
        else:
            cur = (cur + " " + s).strip()
    return parts + ([cur] if cur else [])


def fish(text, voice, speed, out_dir):
    """Fish Audio (fish.audio): any voice model by the id in its fish.audio/m/<id> link. Needs FISH_API_KEY."""
    key = settings.key("FISH_API_KEY")
    if not key:
        raise RuntimeError("no FISH_API_KEY in keys.env")
    cfg = settings.load()["voice"]
    model = cfg.get("fish_model") or "s3-pro"
    pieces = _chunks(text, int(cfg.get("fish_chunk") or 450))
    made = []
    for i, piece in enumerate(pieces):
        body = dict(text=piece, reference_id=voice, format="mp3")
        if abs(speed - 1.0) > 0.01:
            body["prosody"] = dict(speed=max(0.5, min(2.0, speed)))
        req = urllib.request.Request("https://api.fish.audio/v1/tts", data=json.dumps(body).encode(),
                                     headers={"Authorization": "Bearer " + key, "Content-Type": "application/json",
                                              "model": model})
        try:
            data = urllib.request.urlopen(req, timeout=300).read()
        except urllib.error.HTTPError as e:
            why = e.read()[:300].decode("utf8", "replace")
            if e.code in (401, 403):
                why = "the key in keys.env was not accepted. " + why
            elif e.code == 402:
                why = "the Fish Audio account needs API credit. " + why
            raise RuntimeError("Fish Audio said no (HTTP %d): %s" % (e.code, why))
        if len(data) < MIN_BYTES:
            raise RuntimeError("Fish Audio sent back an empty voice file")
        p = os.path.join(out_dir, "_fish_%02d.mp3" % i)
        open(p, "wb").write(data)
        made.append(p)
        print("  fish voice: piece %d of %d done" % (i + 1, len(pieces)), flush=True)
    path = os.path.join(out_dir, "vo_raw.mp3")
    if len(made) == 1:
        os.replace(made[0], path)
    else:                                            # join the pieces into one voice file
        lst = os.path.join(out_dir, "_fish_list.txt")
        open(lst, "w").write("".join("file '%s'\n" % os.path.basename(p) for p in made))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.basename(lst),
                        "-c:a", "libmp3lame", "-q:a", "2", os.path.basename(path)], check=True, cwd=out_dir)
        # (basenames: ffmpeg runs inside out_dir, and a relative clip path would point nowhere from there)
        for p in made + [lst]:
            os.remove(p)
    return path


PROVIDERS = dict(edge=edge, kokoro=kokoro, elevenlabs=elevenlabs, fish=fish)


def make(clip, provider=None, voice=None, speed=None):
    cfg = settings.load()["voice"]
    provider = provider or cfg.get("provider", "edge")
    speed = float(speed or cfg.get("speed", 1.1))
    text = open(os.path.join(clip, "script.txt"), encoding="utf8").read().strip()
    out_dir = os.path.join(clip, "audio")
    os.makedirs(out_dir, exist_ok=True)
    _remove_made(out_dir)
    order = [provider] + [p for p in ("edge", "kokoro") if p != provider]
    for i, p in enumerate(order):
        v = (voice or cfg.get(p + "_voice")) if i == 0 else cfg.get(p + "_voice")
        v = (v or DEFAULT_VOICE[p]).split(" ")[0]
        try:
            path = PROVIDERS[p](text, v, speed, out_dir)
            print("voice made with %s (%s) -> %s" % (p, v, path))
            return path
        except Exception as e:  # noqa: BLE001  (try the next free one)
            print("the %s voice did not work: %s" % (p, e))
            _remove_made(out_dir)  # it can leave an empty vo_raw file behind, which would break the next run
        except KeyboardInterrupt:
            _remove_made(out_dir)  # stopped half-way: don't keep a half-made voice for next time
            raise
    sys.exit("No voice could be made. Check your internet, or record yourself and save it as "
             + os.path.join(out_dir, "vo_raw.mp3"))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clip", nargs="?")
    ap.add_argument("--provider", choices=list(PROVIDERS))
    ap.add_argument("--voice")
    ap.add_argument("--speed", type=float)
    ap.add_argument("--list", nargs="?", const="all")
    a = ap.parse_args()
    if a.list:
        for p, vs in SOME_VOICES.items():
            if a.list in ("all", p):
                print(p + ":")
                for v in vs:
                    print("   " + v)
        return
    if not a.clip:
        ap.error("give the clip folder, e.g. bounce/clips/my_video")
    make(a.clip, a.provider, a.voice, a.speed)


if __name__ == "__main__":
    main()
