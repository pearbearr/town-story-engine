"""Pip check (weakest_monster, 2026-12-15): python bounce/run.py bounce/scenes/dragontest.py --fps 24 --sheet-only
-> one still each (sheet numbers), in maze_gate at dusk (LOOK=day|night to change):
  1 a kid with tiny Pip ("lizard", scale 0.45) at his feet      2 Pip close (the cute face)
  3 the sneeze spark ("fire" at scale 0.2 on Pip's nose)         4 "lizard:glow" at 0.45
  5 "lizard:glow" growing (scale 1.8) beside the kid
  6 the climax: "dragon:roar" at 5.5 vs "gatekeeper:red" at 3.5, "fire" (scale 11) from the dragon's mouth
  7 the same from the giant's side                              8 "dragon:roar" close on the head
  9 "dragon" (jaw shut, turned to face the town) front 3/4     10 the same from behind (wings, spikes, tail)
MODE=grow (use --fps 8): the transformation through plan_story.add_turkeys exactly as a plan beat stages it:
"lizard" -> "lizard:glow" growing (scale_keys) -> "dragon" growing to 5.5, wings beating.
MODE=fire (use --fps 12): "dragon:roar" at the gate; the "fire" grows out of its mouth with scale_keys and flickers.
PS=0.6 changes Pip's scale in the stills.
Mouth of the dragon (the fire's origin): forward 4.35, up 5.05 per unit of dragon scale.
Framing notes: a small creature is framed with a box that starts 1 stud under the floor (pip_box): the framer
adds 1.2 studs of "hair" above a box's aim point, which pushes a 0.9-tall box out of the bottom of the frame. A
36-stud dragon needs size medium or bigger (0.5-0.9): "wide" puts the camera 150+ studs away, deep in the haze.
"""
import math
import os
import sys
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(B, "core"), os.path.join(B, "moves"), os.path.join(B, "camera")]
import anim, shots as C  # noqa

N = 10
DS, GS, FS = float(os.environ.get("DS", 5.5)), float(os.environ.get("GS", 3.5)), float(os.environ.get("FS", 11.0))
DRAGON = (0.0, 34.0, 180.0)                      # x, y, yaw: faces the gate (-y)
GIANT = (0.0, -11.0, 0.0)                        # just through the gate, facing the town
KID = (-14.0, 4.0, 0.0)
PIP = (-12.6, 5.6, -15.0)                        # at the kid's right foot
PS = float(os.environ.get("PS", 0.45))


def _fwd(yaw):
    return -math.sin(math.radians(yaw)), math.cos(math.radians(yaw))


def _vis(frames):
    """vis keys: on for exactly these frame numbers (one still per frame at 24 fps)."""
    out, on = [[0.0, 0 in frames]], 0 in frames
    for k in range(1, N + 1):
        want = k in frames
        if want != on:
            out.append([k / 24 - 1e-4, want])
            on = want
    return out


def _creature(S, style, x, y, yaw, scale, frames, z=0.0):
    keys = [(0.0, x, y, yaw, z, 0.0), (S.duration + 0.1, x, y, yaw, z, 0.0)]
    S.props.append(dict(kind="turkey", pos=(x, y, 0.0), yaw=yaw, scale=scale, path=keys, style=style,
                        vis=_vis(set(frames))))


def build_grow():
    """The swap as a plan beat would stage it (times in seconds instead of words)."""
    sys.path.insert(0, os.path.join(B, "tools"))
    import plan_story as P
    S = anim.Scene("dragongrow", duration=3.2, set_name=os.environ.get("SET", "maze_gate"))
    S.look = os.environ.get("LOOK", "dusk")
    kids = {"theo": S.actor("theo", avatar="theo", x=-13.0, y=8.0, yaw=-110.0),
            "lily": S.actor("lily", avatar="lily", x=13.0, y=8.0, yaw=110.0)}
    beat = {"turkeys": [
        {"id": "pip", "style": "lizard", "at": [0, 0, 0], "scale": 0.45, "hide": 0.8},
        {"id": "pipglow", "style": "lizard:glow", "at": [0, 0, 0], "scale": 0.45, "show": 0.8, "hide": 1.8,
         "scale_keys": [[0.8, 1], [1.8, 8.9]]},
        {"id": "dragon", "style": "dragon", "at": [0, 0, 0], "scale": 5.5, "show": 1.8,
         "scale_keys": [[1.8, 0.36], [2.8, 1]]}]}
    P.add_turkeys(S, beat, lambda w: float(w), kids)
    C.shot(S, 0.0, dict(pos=(0.0, 2.0, 0.0), size=(40.0, 50.0, 42.0)), size=0.55, height="ground", az=0,
           move="hold", world_az=True)
    return S


def build_fire():
    """Fire breath as a plan beat stages it: shows at 0.3 s, grows to full in 0.5 s, holds."""
    sys.path.insert(0, os.path.join(B, "tools"))
    import plan_story as P
    S = anim.Scene("dragonfire", duration=1.5, set_name=os.environ.get("SET", "maze_gate"))
    S.look = os.environ.get("LOOK", "dusk")
    hero = S.actor("milo", avatar="milo", x=16.0, y=14.0, yaw=150.0)
    dx, dy = _fwd(DRAGON[2])
    mouth = [DRAGON[0] + dx * 4.35 * DS, DRAGON[1] + dy * 4.35 * DS, DRAGON[2]]
    beat = {"turkeys": [
        {"id": "gk", "style": "gatekeeper:red", "at": list(GIANT), "scale": GS},
        {"id": "pip", "style": "dragon:roar", "at": list(DRAGON), "scale": DS},
        {"id": "fire", "style": "fire", "at": mouth, "z": round(5.05 * DS, 2), "scale": FS, "show": 0.3,
         "scale_keys": [[0.3, 0.05], [0.8, 1]]}]}
    P.add_turkeys(S, beat, lambda w: float(w), {"milo": hero})
    C.shot(S, 0.0, dict(pos=(0.0, 11.5, 0.0), size=(14.0, 50.0, 40.0)), size=0.6, height="chest", az=-100,
           move="hold", world_az=True)
    return S


def build():
    if os.environ.get("MODE") == "grow":
        return build_grow()
    if os.environ.get("MODE") == "fire":
        return build_fire()
    S = anim.Scene("dragontest", duration=N / 24, set_name=os.environ.get("SET", "maze_gate"))
    S.look = os.environ.get("LOOK", "dusk")
    kid = S.actor("theo", avatar="theo", x=KID[0], y=KID[1], yaw=KID[2])
    kid.visible = [(0.0, True), (5 / 24 - 1e-4, False)]
    hero = S.actor("milo", avatar="milo", x=16.0, y=14.0, yaw=150.0)        # a kid for scale at the climax
    hero.visible = [(0.0, False), (5 / 24 - 1e-4, True)]
    # Pip, small: frames 0-2; the sneeze spark on his nose: frame 2; glowing: 3; glowing and growing: 4
    _creature(S, "lizard", *PIP, PS, [0, 1, 2])
    fx, fy = _fwd(PIP[2])
    _creature(S, "fire", PIP[0] + fx * 2.15 * PS, PIP[1] + fy * 2.15 * PS, PIP[2], 0.45 * PS, [2], z=0.85 * PS)
    _creature(S, "lizard:glow", *PIP, PS, [3])
    _creature(S, "lizard:glow", -7.0, 2.0, -35.0, 1.8, [4])
    # the climax
    _creature(S, "gatekeeper:red", *GIANT, GS, [5, 6, 7])
    _creature(S, "dragon:roar", *DRAGON, DS, [5, 6, 7])
    _creature(S, "dragon", DRAGON[0], DRAGON[1], 0.0, DS, [8, 9])
    dx, dy = _fwd(DRAGON[2])
    mouth = (DRAGON[0] + dx * 4.35 * DS, DRAGON[1] + dy * 4.35 * DS, 5.05 * DS)
    _creature(S, "fire", mouth[0], mouth[1], DRAGON[2], FS, [5, 6], z=mouth[2])
    pip_box = dict(pos=(PIP[0], PIP[1], -1.0), size=(2.9 * PS, 5.1 * PS, 1.0 + 2.6 * PS), yaw=PIP[2])
    grow_box = dict(pos=(-9.5, 3.0, 0.0), size=(10.0, 9.0, 6.0))
    duel = dict(pos=(0.0, 11.5, 0.0), size=(14.0, 50.0, 40.0))
    head = dict(pos=(mouth[0], mouth[1] - dy * 1.0 * DS, 4.4 * DS), size=(2.2 * DS, 3.2 * DS, 2.2 * DS),
                yaw=DRAGON[2])
    dbody = dict(pos=(DRAGON[0], DRAGON[1], 0.0), size=(8.0 * DS, 10.0 * DS, 7.0 * DS), yaw=0.0)
    C.shot(S, 0 / 24, kid, size="wide", height="chest", az=15, move="hold")
    C.shot(S, 1 / 24, pip_box, size="medium", height="chest", az=35, move="hold")
    C.shot(S, 2 / 24, pip_box, size="medium", height="chest", az=-70, move="hold")
    C.shot(S, 3 / 24, pip_box, size="medium", height="ground", az=35, move="hold")
    C.shot(S, 4 / 24, grow_box, size="wide", height="chest", az=0, move="hold", world_az=True)
    C.shot(S, 5 / 24, duel, size=0.5, height="chest", az=-70, move="hold", world_az=True)
    C.shot(S, 6 / 24, duel, size=0.6, height="chest", az=-100, move="hold", world_az=True)
    C.shot(S, 7 / 24, head, size="medium", height="chest", az=-35, move="hold")
    C.shot(S, 8 / 24, dbody, size=0.6, height="chest", az=-12, move="hold")
    C.shot(S, 9 / 24, dbody, size=0.6, height="chest", az=115, move="hold")
    return S
