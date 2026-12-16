"""Writes the staging for "The Boogie Monster" (script.txt + plan.json) here and into bounce/clips/boogie_monster/.

    python examples/boogie_monster/make_plan.py

Everything happens in the new town_square set. The dances are three.js moves (bounce/threejs/moves.mjs) staged
with the "dance" verb; poof / unpoof turn people into disco balls and back. This script keeps track of who has
become a disco ball and where each ball rolled, so every later beat shows the balls lying where they stopped.
"""
import json
import math
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
CLIP = os.path.join(ROOT, "bounce", "clips", "boogie_monster")

CAST = {"leo": "leo", "nova": "nova", "blaze": "blaze", "dad": "leo_dad", "grandma": "leo_grandma",
        "mailman": "mailman", "plum": "mr_plum", "dj": "dj_ray", "monster": "monster",
        "rosie": "chef_rosie", "kim": "skater_kim", "ben": "ben", "mia": "mia", "kai": "kai", "ivy": "ivy",
        "milo": "milo", "dex": "dex", "rosa": "rosa", "tess": "tess", "mom": "mom", "lily": "lily", "theo": "theo",
        "zoe": "zoe"}
P = {   # marks on the plaza (x, y, yaw); the monster dances in front of his hole (0, -20), the DJ behind the booth
    "leo": (-2.5, 4.0, 0), "nova": (3.0, 4.5, 0), "monster": (0.0, -9.5, 0), "dj": (17.0, -12.5, 0),
    "blaze": (8.5, 2.0, -10), "dad": (-8.5, 2.5, 10), "grandma": (-8.0, 7.0, 10), "mailman": (9.0, 9.5, -10),
    "plum": (-13.5, 1.5, 15), "rosie": (-15.5, 5.5, 20), "kim": (13.5, 4.5, -20), "ben": (-10.5, -3.0, 10),
    "mia": (11.0, -2.5, -10), "kai": (-5.5, -2.5, 5), "ivy": (6.0, -3.0, -5), "milo": (-18.5, 12.5, 25),
    "dex": (16.0, 9.5, -25), "rosa": (-10.0, 11.0, 10), "tess": (13.0, 13.0, -10), "mom": (-13.5, 9.0, 10),
}
HOLE = (0.0, -20.0)
MOVES = ["bounce", "two_step", "sway", "raise_roof", "disco_point", "shimmy"]
TOWN = ["rosie", "kim", "mia", "ivy", "milo", "dex", "rosa", "tess", "mom"]           # townsfolk dancers

TEXTS = [
    ('k0', 'In this town, if you stop dancing, you turn into a disco ball.'),
    ('k1', "It's the Boogie Monster's rule."),
    ('big', "He's as big as a house, and he never misses a beat."),
    ('k2', 'He lives in a hole under the town square.'),
    ('k3', 'Every Friday at noon, he climbs out, the music starts, and everybody dances.'),
    ('k4', 'He only goes back down when he gets bored.'),
    ('k5', 'He never gets bored.'),
    ('k6', 'The mailman once danced so hard, his shoe flew off.'),
    ('k7', 'Grandma does the worm for three hours straight.'),
    ('djray', 'DJ Ray has played the same song for eleven years.'),
    ('k8', 'And when the principal stopped to answer his phone... Poof.'),
    ('k9', 'Now he hangs from a lamppost.'),
    ('k10', "I'm Leo, and I'm the worst dancer in town."),
    ('feet', "I have two left feet, and they don't get along."),
    ('k11', 'When I dance, little kids point and laugh.'),
    ('k12', 'Every Friday, I barely make it.'),
    ('k13', 'My best friend Nova is the best dancer in town.'),
    ('clapped', 'She once danced so well, the monster clapped.'),
    ('k14', "She told me the monster's secret."),
    ('k15', 'He copies every move he sees.'),
    ('k16', "He can't help it."),
    ('k17', 'Then, this Friday, the music got faster.'),
    ('k18', 'And faster.'),
    ('k19', 'Nova tripped. She stopped dancing for one second. Poof.'),
    ('k20', 'My best friend was a disco ball.'),
    ('k21', 'I begged the monster to stop the music.'),
    ('k22', 'He just danced harder.'),
    ('k23', 'Blaze tried to out-dance him.'),
    ('k24', 'He lasted nine seconds. Poof.'),
    ('k25', 'Dad tried a backflip. Poof.'),
    ('k26', 'Soon, disco balls were rolling all over the square.'),
    ('k27', 'I was the last one dancing.'),
    ('teeth', 'The monster leaned down and smiled with all three hundred teeth.'),
    ('k28', "That's when I remembered Nova's secret."),
    ('k29', 'He copies every move he sees.'),
    ('k30', 'So I did what I do best.'),
    ('k31', 'I danced terribly.'),
    ('k32', 'I did the robot. He did the robot.'),
    ('k33', 'I flapped like a chicken. He flapped like a chicken.'),
    ('k34', 'I spun until I was dizzy. He spun until he was dizzy.'),
    ('k35', 'Then I did my worst move ever.'),
    ('k36', 'The jellyfish.'),
    ('k37', 'He tried to copy it.'),
    ('k38', 'His legs tied in a knot.'),
    ('k39', 'And he fell right back into his hole.'),
    ('shook', 'The whole square shook.'),
    ('k40', 'The music stopped.'),
    ('k41', 'Every disco ball popped back into a person.'),
    ('k42', 'Even Nova.'),
    ('almost', 'Well, almost every disco ball.'),
    ('k43', 'Now every Friday, the whole town does my jellyfish.'),
    ('k44', 'Even the monster.'),
]
TEXT = dict(TEXTS)


def _n(w):
    return re.sub(r"[^a-z0-9']", "", w.lower())


def W(i, word, nth=0, off=0.0):
    """'wN' of the nth occurrence of `word` in beat i (+ offset seconds)."""
    ws = [_n(w) for w in TEXT[i].split()]
    hits = [k for k, w in enumerate(ws) if w == _n(word)]
    if len(hits) <= nth:
        raise ValueError("beat %s has no %r (#%d): %s" % (i, word, nth, TEXT[i]))
    k = hits[nth]
    return "w%d" % k if not off else "w%d%+.2f" % (k, off)


def mark(name, **over):
    x, y, yaw = P[name]
    x, y, yaw = over.get("x", x), over.get("y", y), over.get("yaw", yaw)
    out = [x, y, yaw]
    if "sunk" in over:
        out.append(over["sunk"])
    return out


def facing(src, dst):
    (x0, y0), (x1, y1) = src, dst
    return round(math.degrees(math.atan2(-(x1 - x0), (y1 - y0))), 1)


def dance(who, move, at=0, until=None, **kw):
    d = {"who": who, "do": "dance", "move": move, "at": at}
    if until is not None:
        d["until"] = until
    d.update(kw)
    return d


def copy(who, leader, at=0, until=None, delay=1, mirror=False, **kw):
    d = {"who": who, "do": "dance", "copy": leader, "delay": delay, "at": at}
    if mirror:
        d["mirror"] = True
    if until is not None:
        d["until"] = until
    d.update(kw)
    return d


def crowd(names, at=0, until=None, move=None, amp=None, seed=0):
    """Townsfolk each doing their own move (or all the same `move`), mirrored alternately."""
    out = []
    groups = {}
    for k, n in enumerate(names):
        m = move or MOVES[(sum(map(ord, n)) + seed) % len(MOVES)]
        groups.setdefault(m, []).append(n)
    for m, ns in groups.items():
        d = dance(ns, m, at, until, mirror=[k % 2 == 1 for k in range(len(ns))])
        if amp:
            d["amp"] = amp
        out.append(d)
    return out


# ------------------------------------------------------------------ disco-ball bookkeeping

BALLS = {}          # who -> (x, y) where their ball came to rest


def poof(who, at, roll=(0.9, 0.6), pos=None):
    """Turn `who` into a disco ball that rolls `roll`; the roll turns until the ball rests 3.4+ studs from every
    other ball and from Leo (they pop back out of their balls at the end)."""
    x, y = pos or P[who][:2]
    L = math.hypot(*roll)
    a0 = math.atan2(roll[1], roll[0])
    for k in range(24):
        a = a0 + (k // 2 + 1) * 0.26 * (1 if k % 2 else -1) if k else a0
        r = (L * math.cos(a), L * math.sin(a))
        bx, by = x + r[0], y + r[1]
        if all(math.hypot(bx - ox, by - oy) >= 3.4 for ow, (ox, oy) in BALLS.items() if ow not in ("ben", "kai")) \
                and math.hypot(bx - P["leo"][0], by - P["leo"][1]) >= 3.4 and abs(bx) < 20 and -4 < by < 15:
            roll = r
            break
    BALLS[who] = (round(x + roll[0], 2), round(y + roll[1], 2))
    return {"who": who, "do": "poof", "at": at, "roll": [round(roll[0], 2), round(roll[1], 2)]}


def ball_props(exclude=(), near=None):
    out = []
    for who, (x, y) in BALLS.items():
        if who in exclude or who == "plum":
            continue
        out.append({"prop": "disco_ball", "name": "disco ball", "pos": [x, y, 0.0], "yaw": (sum(map(ord, who)) * 37) % 360,
                    "of": who})
    return out


def lamppost_ball():
    """The principal: a disco ball hanging from the first lamppost, slowly turning, on a chain."""
    x, y = -16.1, -8.0
    return [{"prop": "disco_ball", "name": "disco ball", "pos": [x, y, 6.3], "scale": 1.25,
             "path": [[0.0, x, y, 0.0, 6.3], [6.0, x, y, 240.0, 6.3]]},
            {"pos": [x, y, 7.85], "size": [0.1, 0.1, 1.25], "color": "#9ca3af"}]


CLOCK = [{"name": "clock", "pos": [0.0, -47.4, 29.0], "size": [8.0, 1.0, 8.0]}]
HOLEFRAME = [{"name": "hole", "pos": [0.0, -20.0, 0.0], "size": [15.0, 15.0, 2.0]}]


ORDER = []          # beat keys in the order they are added (-> plan beat index for the music cues)


def beat(i, **kw):
    ORDER.append(i)
    b = {"text": TEXT[i], "set": "town_square", "life": [0, 0]}
    b.update(kw)
    return b


def main():
    beats = []
    town_all = TOWN + ["blaze", "dad", "grandma", "mailman"]
    # 0 hook: Ben stops to tie his shoe -> poof, the ball drops and bounces; Kai poofs on "disco ball"
    beats.append(beat("k0",
        place={**{n: mark(n) for n in ["ben", "kai", "leo", "nova", "dad", "ivy", "mia", "rosie", "kim", "monster"]},
               "ben": mark("ben", yaw=30)},
        do=[{"who": "ben", "do": "pose", "pose": {"torso.pitch": 62, "head.nod": 30, "arms.swing": (52, 60), "lleg.swing": 62, "rleg.swing": 62}, "at": 0, "face": "neutral", "keep": True},
            poof("ben", 0.35, roll=(1.6, 1.1)),
            *crowd(["kai"], 0, W("k0", "turn")),
            poof("kai", W("k0", "disco", off=-0.1), roll=(-1.2, 1.5)),
            *crowd(["leo", "nova", "dad", "ivy", "mia", "rosie", "kim"]),
            dance("monster", "monster_groove", face="grin")],
        shots=[{"at": 0, "on": "ben", "size": "medium", "height": "chest", "az": 25, "amount": 0.45},
               {"at": W("k0", "if"), "on": ["kai", "nova"], "size": "wide", "height": "high", "az": 10},
               {"at": W("k0", "turn", off=-0.15), "on": "kai", "size": "medium", "height": "chest", "az": 0}],
        sfx=[["sparkle", W("k0", "disco"), 0.5]]))
    # 1 the monster
    beats.append(beat("k1", place={n: mark(n) for n in ["monster", "leo", "nova", "dad", "blaze", "kim", "rosie", "ivy", "mia"]},
        do=[dance("monster", "monster_groove", face="grin"), *crowd(["leo", "nova", "dad", "blaze", "kim", "rosie", "ivy", "mia"])],
        props=ball_props(),
        shots=[{"at": 0, "on": "monster", "size": "wide", "height": "ground", "az": 10, "amount": 0.3},
               {"at": W("k1", "monster's"), "on": "monster", "size": "medium", "height": "chest", "az": -20}]))
    # he's as big as a house
    beats.append(beat("big", not_shown={"house": "a comparison (he's as big as a house)"},
        place={"monster": mark("monster"), **{n: mark(n) for n in ["leo", "nova", "ivy", "mia"]}},
        do=[dance("monster", "stomp", face="grin"), *crowd(["leo", "nova", "ivy", "mia"], seed=12)],
        props=ball_props(),
        shots=[{"at": 0, "on": "monster", "size": "medium", "height": "ground", "az": -10, "amount": 0.25},
               {"at": W("big", "never"), "on": "monster", "size": "close", "height": "ground", "az": 25}]))
    # 2 his hole: up to his waist in it, dancing
    beats.append(beat("k2", place={"monster": [0.0, -20.0, 0, 9.0], **{n: mark(n) for n in ["leo", "nova", "ivy"]}},
        frames=HOLEFRAME,
        do=[dance("monster", "monster_groove", face="grin"), *crowd(["leo", "nova", "ivy"])],
        shots=[{"at": 0, "on": "prop:hole", "size": "wide", "height": "top", "az": 0},
               {"at": W("k2", "under"), "on": "monster", "size": "medium", "height": "chest", "az": 15}]))
    # 3 noon: the clock, the monster leaps out, the music starts, everybody dances (dance break)
    b3_people = ["leo", "nova", "dad", "blaze", "grandma", "mailman", "kim", "rosie", "mia", "ivy", "tess", "rosa"]
    beats.append(beat("k3", pause_after=8.0, frames=CLOCK,
        place={"monster": [0.0, -20.0, 0], **{n: mark(n) for n in b3_people}, "dj": mark("dj")},
        do=[{"who": "monster", "do": "leap_out", "at": W("k3", "climbs"), "to": [0.0, -9.5], "depth": 24},
            dance("monster", "monster_groove", W("k3", "music"), face="grin"),
            dance("dj", "dj_scratch", W("k3", "music")),
            *[{"who": n, "do": "look", "turn": 0, "nod": -8, "at": W("k3", "climbs")} for n in ["leo", "nova"]],
            *crowd(b3_people, W("k3", "everybody"))],
        shots=[{"at": 0, "on": "prop:clock", "size": "medium", "height": "chest", "az": 0},
               {"at": W("k3", "he"), "on": "monster", "size": "wide", "height": "chest", "az": 0, "amount": 0.15,
                "pose_at": W("k3", "climbs", off=0.68)},
               {"at": W("k3", "music", off=-0.05), "on": "dj", "size": "medium", "height": "high", "az": -20},
               {"at": W("k3", "everybody", off=-0.1), "on": ["leo", "nova", "grandma"], "size": "wide", "height": "high", "az": 10},
               {"beat": {"from": W("k3", "dances", off=0.6), "subjects": ["monster", "nova", "leo"], "every": 2, "seed": 1}}]))
    # 4-5 he never gets bored
    p45 = ["leo", "nova", "dad", "blaze", "mailman", "kim", "rosie", "mia", "ivy"]
    beats.append(beat("k4", place={"monster": mark("monster"), **{n: mark(n) for n in p45}},
        do=[dance("monster", "raise_roof", face="grin"), *crowd(p45, seed=1)],
        props=ball_props(),
        shots=[{"at": 0, "on": "monster", "size": "wide", "height": "high", "az": 0},
               {"at": W("k4", "when"), "on": ["leo", "nova"], "size": "medium", "height": "chest", "az": 15}]))
    beats.append(beat("k5", place={"monster": mark("monster"), **{n: mark(n) for n in ["leo", "nova"]}},
        do=[dance("monster", "stomp", face="joy"), *crowd(["leo", "nova"], seed=2)],
        shots=[{"at": 0, "on": "monster", "size": "wide", "height": "ground", "az": 20}]))
    # 6 the mailman's shoe
    mx, my = P["mailman"][:2]
    shoe_keys = []
    for k in range(13):
        u = k / 12
        shoe_keys.append([W("k6", "shoe", off=round(0.9 * u, 2)) if k else W("k6", "shoe"), round(mx + 0.5 + 4.0 * u, 2),
                          round(my + 0.2 + 5.0 * u, 2), 30 + 420 * u, round(max(0.0, 0.3 + 7.5 * u - 7.8 * u * u), 2),
                          380 * u])
    beats.append(beat("k6", place={n: mark(n) for n in ["mailman", "nova", "kim", "mom", "tess"]},
        do=[dance("mailman", "raise_roof", 0, W("k6", "his"), amp=1.25),
            dance("mailman", "stomp", W("k6", "his"), face="shock"),
            *crowd(["nova", "kim", "mom", "tess"], seed=3)],
        props=[{"prop": "shoe", "name": "shoe", "pos": [mx + 0.5, my + 0.2, 0.3], "show": W("k6", "shoe"), "path": shoe_keys}],
        shots=[{"at": 0, "on": "mailman", "size": "medium", "height": "chest", "az": 15, "amount": 0.35},
               {"at": W("k6", "shoe", off=-0.12), "on": "mailman", "size": "wide", "height": "ground", "az": -35}]))
    # 7 Grandma does the worm
    beats.append(beat("k7", place={n: mark(n) for n in ["grandma", "leo", "rosa", "dad"]},
        do=[dance("grandma", "worm"), *crowd(["leo", "rosa", "dad"], seed=4)],
        signs=[{"text": "3 HOURS", "over": "grandma", "show": W("k7", "hours"), "z": 4.2, "color": "#facc15"}],
        shots=[{"at": 0, "on": "grandma", "size": "medium", "height": "ground", "az": 20, "amount": 0.3},
               {"at": W("k7", "three"), "on": "grandma", "size": "wide", "height": "high", "az": -30}]))
    # DJ Ray's song
    beats.append(beat("djray", place={"dj": mark("dj"), **{n: mark(n) for n in ["mia", "ivy", "kim"]}},
        do=[dance("dj", "dj_scratch"), *crowd(["mia", "ivy", "kim"], seed=13)],
        signs=[{"text": "11 YEARS", "over": "dj", "show": W("djray", "eleven"), "z": 7.4, "color": "#facc15"}],
        shots=[{"at": 0, "on": "dj", "size": "medium", "height": "high", "az": -10, "amount": 0.3},
               {"at": W("djray", "eleven"), "on": "dj", "size": "wide", "height": "high", "az": 15}]))
    # 8 the principal answers his phone... poof
    beats.append(beat("k8", place={"plum": mark("plum", yaw=25), "dad": mark("dad")},
        do=[dance("plum", "two_step", 0, W("k8", "stopped")),
            {"who": "plum", "do": "hold", "item": "phone", "at": W("k8", "stopped"), "until": W("k8", "poof")},
            {"who": "plum", "do": "pose", "pose": {"rarm.swing": 150, "rarm.twist": 44, "head.tilt": -14, "head.turn": -8}, "at": W("k8", "stopped", off=0.05), "face": "talk", "keep": True},
            poof("plum", W("k8", "poof"), roll=(1.2, 1.4)),
            *crowd(["dad"], seed=5)],
        shots=[{"at": 0, "on": "plum", "size": "medium", "height": "chest", "az": 20},
               {"at": W("k8", "answer"), "on": "plum", "size": "close", "height": "chest", "az": -10},
               {"at": W("k8", "poof", off=-0.1), "on": "plum", "size": "medium", "height": "ground", "az": 0}]))
    # 9 he hangs from a lamppost now
    beats.append(beat("k9", place={n: mark(n) for n in ["dad", "rosie", "milo"]},
        do=crowd(["dad", "rosie", "milo"], seed=6),
        props=lamppost_ball(),
        sfx=[["sparkle", W("k9", "lamppost"), 0.4]],
        shots=[{"at": 0, "on": "prop:disco ball", "size": "medium", "height": "ground", "az": 25, "amount": 0.3}]))
    # 10-12 Leo, the worst dancer in town
    beats.append(beat("k10", place={n: mark(n) for n in ["leo", "nova", "dad", "grandma", "mom"]},
        do=[dance("leo", "flail"), *crowd(["nova", "dad", "grandma", "mom"], seed=7)],
        props=ball_props(),
        shots=[{"at": 0, "on": "leo", "size": "medium", "height": "chest", "az": 10, "amount": 0.35},
               {"at": W("k10", "worst"), "on": ["leo", "nova", "dad"], "size": "wide", "height": "high", "az": 0}]))
    # two left feet
    beats.append(beat("feet", place={n: mark(n) for n in ["leo", "nova"]},
        do=[dance("leo", "flail", face="grin"), dance("nova", "groove")],
        shots=[{"at": 0, "on": "leo", "size": "medium", "height": "ground", "az": -25},
               {"at": W("feet", "they"), "on": "leo", "size": "close", "height": "chest", "az": 15}]))
    lx, ly = P["leo"][:2]
    kids = {"lily": (-10.3, 5.4), "theo": (-7.1, 8.6), "zoe": (-3.9, 11.8)}    # side by side, facing Leo
    beats.append(beat("k11", place={"leo": mark("leo"), **{k: [x, y, -135.0] for k, (x, y) in kids.items()}},
        do=[dance("leo", "flail"), dance(list(kids), "point_laugh", W("k11", "point", off=-0.3))],
        shots=[{"at": 0, "on": "leo", "size": "medium", "height": "chest", "az": -15},
               {"at": W("k11", "little"), "on": list(kids), "size": "wide", "height": "chest", "az": -135, "world_az": True}]))
    beats.append(beat("k12", place={n: mark(n) for n in ["leo", "nova", "dad"]},
        do=[dance("leo", "tired", 0, W("k12", "barely")), dance("leo", "flail", W("k12", "barely"), face="pain"),
            *crowd(["nova", "dad"], seed=8)],
        shots=[{"at": 0, "on": "leo", "size": "close", "height": "chest", "az": 15},
               {"at": W("k12", "barely"), "on": "leo", "size": "medium", "height": "ground", "az": -20}]))
    # 13-16 Nova and the monster's secret
    p13 = ["nova", "leo", "rosie", "kim", "mom", "mailman"]
    beats.append(beat("k13", place={n: mark(n) for n in p13},
        do=[dance("nova", "groove", 0, W("k13", "dancer")), dance("nova", "freeze", W("k13", "dancer")),
            dance(["rosie", "kim", "mom", "mailman"], "clap", W("k13", "best")), dance("leo", "clap", W("k13", "best"))],
        shots=[{"at": 0, "on": "nova", "size": "medium", "height": "chest", "az": 20, "move": "orbit"},
               {"at": W("k13", "best", nth=0), "on": ["nova", "leo", "kim"], "size": "wide", "height": "high", "az": 0},
               {"at": W("k13", "dancer"), "on": "nova", "size": "close", "height": "chest", "az": 0}]))
    # the monster clapped (a short dance break for Nova)
    beats.append(beat("clapped", pause_after=2.0, place={"nova": mark("nova"), "leo": mark("leo"), "monster": mark("monster")},
        do=[dance("nova", "groove", 0, W("clapped", "monster")), dance("nova", "freeze", W("clapped", "monster")),
            dance("nova", "groove", W("clapped", "clapped", off=0.6)),
            dance("monster", "monster_groove", 0, W("clapped", "monster"), face="grin"),
            dance("monster", "clap", W("clapped", "monster"), face="joy"), dance("leo", "clap")],
        shots=[{"at": 0, "on": "nova", "size": "medium", "height": "chest", "az": -20},
               {"at": W("clapped", "monster", off=-0.1), "on": "monster", "size": "medium", "height": "ground", "az": 10},
               {"beat": {"from": W("clapped", "clapped", off=0.6), "subjects": ["nova", "monster", "nova", "leo"], "every": 2, "seed": 2}}]))
    beats.append(beat("k14", place={"nova": [0.6, 4.3, 70], "leo": [-2.6, 4.0, -40], "monster": mark("monster")},
        do=[dance("nova", "whisper"), dance("leo", "tiny_bounce", face="shock"), dance("monster", "monster_groove", face="grin")],
        shots=[{"at": 0, "on": ["leo", "nova"], "size": "medium", "height": "chest", "az": 0, "world_az": True},
               {"at": W("k14", "secret"), "on": "leo", "size": "close", "height": "chest", "az": 15, "world_az": True}]))
    beats.append(beat("k15", place={"nova": mark("nova"), "leo": mark("leo"), "monster": mark("monster")},
        do=[dance("nova", "disco_point"), copy("monster", "nova", 0, delay=1, face="smug"), dance("leo", "tiny_bounce")],
        shots=[{"at": 0, "on": ["nova", "monster"], "size": "medium", "height": "ground", "az": 15},
               {"at": W("k15", "move"), "on": "monster", "size": "medium", "height": "chest", "az": -10}]))
    beats.append(beat("k16", place={"nova": mark("nova"), "leo": mark("leo"), "monster": mark("monster")},
        do=[dance("nova", "shimmy"), copy("monster", "nova", 0, delay=1, face="worried"), dance("leo", "laugh")],
        shots=[{"at": 0, "on": "monster", "size": "medium", "height": "chest", "az": 20},
               {"at": W("k16", "help"), "on": ["leo", "nova"], "size": "medium", "height": "chest", "az": -10}]))
    # 17-18 the music gets faster (dance break)
    p17 = ["leo", "nova", "blaze", "dad", "grandma", "mailman", "kim", "rosie", "mia", "ivy", "tess", "rosa", "mom", "milo", "dex"]
    beats.append(beat("k17", place={"dj": mark("dj"), "monster": mark("monster"), **{n: mark(n) for n in p17}},
        do=[dance("dj", "dj_scratch"), dance("monster", "monster_groove", face="evil"),
            {"who": "monster", "do": "point", "at": W("k17", "music"), "xy": [17.0, -12.5], "face": "evil"},
            *crowd(p17, seed=9)],
        props=ball_props(),
        shots=[{"at": 0, "on": "dj", "size": "medium", "height": "high", "az": -15},
               {"at": W("k17", "faster", off=-0.1), "on": ["nova", "leo", "grandma"], "size": "wide", "height": "high", "az": 20}]))
    beats.append(beat("k18", pause_after=5.0, place={"dj": mark("dj"), "monster": mark("monster"), **{n: mark(n) for n in p17}},
        do=[dance("dj", "dj_scratch"), dance("monster", "stomp", face="evil"), *crowd(p17, seed=10, amp=1.15)],
        props=ball_props(),
        shots=[{"at": 0, "on": ["leo", "nova", "blaze"], "size": "wide", "height": "high", "az": 0},
               {"beat": {"from": W("k18", "faster", off=0.4), "subjects": ["nova", "monster", "leo", "dad"], "every": 2, "seed": 3}}]))
    # 19 Nova trips, stops for one second, poof
    beats.append(beat("k19", place={n: mark(n) for n in ["nova", "leo", "monster", "blaze"]},
        do=[dance("nova", "groove", 0, W("k19", "tripped", off=-0.4)),
            {"who": "nova", "do": "fall", "at": W("k19", "tripped", off=0.15), "face": "shock"},
            {"who": "nova", "do": "face", "face": "terror", "at": W("k19", "stopped")},
            poof("nova", W("k19", "poof"), roll=(-1.6, 0.4)),
            dance("leo", "tiny_bounce", face="shock"), dance("monster", "monster_groove", face="evil"),
            dance("blaze", "two_step")],
        shots=[{"at": 0, "on": "nova", "size": "medium", "height": "chest", "az": 20},
               {"at": W("k19", "stopped"), "on": "nova", "size": "medium", "height": "high", "az": 0, "world_az": True},
               {"at": W("k19", "one"), "on": "monster", "size": "medium", "height": "ground", "az": 10},
               {"at": W("k19", "poof", off=-0.1), "on": "nova", "size": "medium", "height": "chest", "az": 30}]))
    nova_ball = BALLS["nova"]
    # 20 Leo holds Nova (a disco ball)
    beats.append(beat("k20", place={"leo": mark("leo"), "monster": mark("monster")},
        do=[{"who": "leo", "do": "hold", "item": "disco_ball", "arm": "down"}, dance("leo", "hold_bounce"),
            dance("monster", "monster_groove", face="evil")],
        shots=[{"at": 0, "on": "leo", "size": "close", "height": "chest", "az": 15, "amount": 0.35},
               {"at": W("k20", "disco"), "on": "leo", "size": "medium", "height": "ground", "az": -20}]))
    # 21-22 begging, he dances harder (dance break)
    BALLS["nova"] = (P["leo"][0] + 3.6, P["leo"][1] + 1.0)        # Leo set her down next to him
    beats.append(beat("k21", place={"leo": mark("leo", yaw=facing(P["leo"][:2], P["monster"][:2]) + 140), "monster": mark("monster"), "blaze": mark("blaze")},
        do=[dance("leo", "beg_bounce"), dance("monster", "laugh"), dance("blaze", "two_step")],
        props=ball_props(),
        shots=[{"at": 0, "on": "leo", "size": "medium", "height": "high", "az": 20},
               {"at": W("k21", "stop"), "on": "monster", "size": "medium", "height": "ground", "az": -15}]))
    beats.append(beat("k22", pause_after=4.0, place={"leo": mark("leo"), "monster": mark("monster"), "blaze": mark("blaze"), "dad": mark("dad")},
        do=[dance("monster", "stomp", amp=1.3, face="evil"), dance("leo", "tiny_bounce", face="terror"),
            dance("blaze", "two_step"), dance("dad", "bounce")],
        props=ball_props(),
        shots=[{"at": 0, "on": "monster", "size": "wide", "height": "ground", "az": 0},
               {"beat": {"from": W("k22", "harder", off=0.4), "subjects": ["monster", "leo", "monster", "blaze"], "every": 2, "seed": 5}}]))
    # 23-24 Blaze tries, lasts nine seconds, poof
    beats.append(beat("k23", place={"blaze": mark("blaze", x=4.5, y=0.0, yaw=-25), "monster": mark("monster"), "leo": mark("leo"), "dad": mark("dad")},
        do=[dance("blaze", "disco_point", 0, W("k23", "out-dance")), dance("blaze", "raise_roof", W("k23", "out-dance")),
            dance("monster", "monster_groove", face="evil"), dance("leo", "tiny_bounce"), dance("dad", "bounce")],
        props=ball_props(),
        shots=[{"at": 0, "on": "blaze", "size": "medium", "height": "chest", "az": 15, "amount": 0.3},
               {"at": W("k23", "out-dance"), "on": ["blaze", "monster"], "size": "wide", "height": "ground", "az": -20}]))
    beats.append(beat("k24", place={"blaze": mark("blaze", x=4.5, y=0.0, yaw=-25), "monster": mark("monster"), "leo": mark("leo")},
        do=[dance("blaze", "tired", 0, W("k24", "poof")), poof("blaze", W("k24", "poof"), roll=(1.3, 1.0), pos=(4.5, 0.0)),
            dance("monster", "monster_groove", face="evil"), dance("leo", "tiny_bounce")],
        signs=[{"text": "9 SECONDS", "pos": [4.5, 0.0, 7.0], "show": W("k24", "nine"), "hide": W("k24", "poof"), "color": "#f472b6"}],
        props=ball_props(),
        shots=[{"at": 0, "on": "blaze", "size": "medium", "height": "chest", "az": 20},
               {"at": W("k24", "poof", off=-0.1), "on": "blaze", "size": "medium", "height": "ground", "az": -20}]))
    # 25 Dad's backflip, poof
    dx_, dy_ = P["dad"][:2]
    beats.append(beat("k25", place={"dad": mark("dad", yaw=20), "leo": mark("leo"), "monster": mark("monster")},
        do=[dance("dad", "bounce", 0, W("k25", "tried")), dance("dad", "backflip", W("k25", "tried"), face="joy"),
            {"who": "dad", "do": "face", "face": "dizzy", "at": W("k25", "poof", off=-0.25)},
            poof("dad", W("k25", "poof"), roll=(1.0, -1.2)),
            dance("leo", "tiny_bounce", face="shock"), dance("monster", "monster_groove", face="evil")],
        props=ball_props(),
        shots=[{"at": 0, "on": "dad", "size": "medium", "height": "ground", "az": 30, "amount": 0.2},
               {"at": W("k25", "poof", off=-0.1), "on": "dad", "size": "wide", "height": "chest", "az": -20}]))
    # 26 everybody else poofs: disco balls roll all over the square
    p26 = ["rosie", "kim", "mia", "ivy", "milo", "dex", "rosa", "tess", "mom", "mailman", "grandma", "dj"]
    rolls = [(1.8, 1.2), (-2.0, 1.6), (-1.5, 2.2), (1.4, 2.6), (2.6, -1.0), (-2.4, -1.4), (2.0, -2.0), (-1.2, -2.4),
             (1.6, 2.0), (-2.2, 1.0), (2.4, 1.6), (-1.8, 2.8)]
    poofs = []
    for k, (n, r) in enumerate(zip(p26, rolls)):
        poofs.append(poof(n, W("k26", "disco", off=round(-0.55 + 0.22 * k, 2)), roll=r))
    beats.append(beat("k26", place={"leo": mark("leo"), "monster": mark("monster"), **{n: mark(n) for n in p26}},
        do=[*crowd(p26[:-1], 0, None, seed=11), dance("dj", "dj_scratch"), *poofs,
            dance("leo", "tiny_bounce", face="terror"), dance("monster", "stomp", face="joy")],
        props=[p for p in ball_props() if p["of"] not in p26],
        shots=[{"at": 0, "on": ["leo", "rosie", "kim", "mom"], "size": "wide", "height": "top", "az": 0},
               {"at": W("k26", "rolling"), "on": ["leo", "prop:disco ball"], "size": "wide", "height": "high", "az": 20},
               {"at": W("k26", "square", off=-0.25), "on": "prop:disco ball", "size": "wide", "height": "high", "az": 0}]))
    # 27 the last one dancing
    beats.append(beat("k27", place={"leo": mark("leo"), "monster": mark("monster")},
        do=[dance("leo", "flail", face="worried"), dance("monster", "monster_groove", face="evil")],
        props=ball_props(),
        shots=[{"at": 0, "on": ["leo", "monster"], "size": "medium", "height": "high", "az": 10},
               {"at": W("k27", "last"), "on": "leo", "size": "medium", "height": "ground", "az": -15}]))
    # three hundred teeth
    beats.append(beat("teeth", place={"leo": mark("leo"), "monster": mark("monster", y=-8.5)},
        do=[{"who": "monster", "do": "pose", "pose": {"torso.pitch": 30, "head.nod": -14, "arms.swing": (55, 55), "arms.raise": (48, 48)}, "at": 0, "face": "evil", "keep": True},
            dance("leo", "tiny_bounce", face="terror")],
        props=ball_props(),
        sfx=[["sparkle", W("teeth", "teeth", off=-0.2), 0.3]],
        shots=[{"at": 0, "on": "monster", "size": "medium", "height": "ground", "az": 15, "amount": 0.4},
               {"at": W("teeth", "three"), "on": "monster", "size": "close", "height": "chest", "az": 0}]))
    # 28-30 Leo remembers the secret
    beats.append(beat("k28", place={"leo": mark("leo", yaw=-25), "monster": mark("monster")},
        do=[dance("leo", "tiny_bounce", face="sad"), {"who": "leo", "do": "look", "turn": -30, "nod": 25, "at": 0},
            {"who": "leo", "do": "face", "face": "happy", "at": W("k28", "secret")},
            {"who": "leo", "do": "look", "turn": 0, "nod": 0, "at": W("k28", "secret")},
            dance("monster", "monster_groove", face="evil")],
        props=ball_props(),
        sfx=[["ding", W("k28", "secret"), 0.6]],
        shots=[{"at": 0, "on": "leo", "size": "medium", "height": "high", "az": -20},
               {"at": W("k28", "remembered"), "on": "leo", "size": "close", "height": "chest", "az": 10}]))
    beats.append(beat("k29", place={"leo": mark("leo", yaw=-20), "monster": mark("monster", yaw=15)},
        do=[dance("leo", "disco_point", face="smug"), copy("monster", "leo", 0, delay=1, face="shock")],
        props=ball_props(),
        shots=[{"at": 0, "on": ["leo", "monster"], "size": "medium", "height": "ground", "az": 20},
               {"at": W("k29", "sees"), "on": "monster", "size": "medium", "height": "chest", "az": 0}]))
    beats.append(beat("k30", place={"leo": mark("leo"), "monster": mark("monster")},
        do=[dance("leo", "tiny_bounce", face="smug"), dance("monster", "monster_groove", face="sus")],
        props=ball_props(),
        shots=[{"at": 0, "on": "leo", "size": "medium", "height": "ground", "az": -10, "amount": 0.5}]))
    # 31-34 the copy battle (Leo and the monster side by side, both to camera)
    LP = {"leo": mark("leo", x=-4.5, y=2.5, yaw=-20), "monster": mark("monster", x=3.0, y=-9.0, yaw=15)}
    battle = [("k31", "flail", 1, None), ("k32", "robot", 2, None), ("k33", "chicken", 2, None), ("k34", "spin", 2, "dizzy")]
    for i, mv, delay, then in battle:
        do = [dance("leo", mv, 0, W(i, "until") if then else None), copy("monster", "leo", 0, delay=delay)]
        if then:
            do.insert(1, dance("leo", then, W(i, "until")))
        shots = [{"at": 0, "on": "leo", "size": "medium", "height": "chest", "az": -10, "world_az": True},
                 {"at": W(i, "he") if i != "k31" else W(i, "terribly"), "on": "monster", "size": "medium",
                  "height": "ground", "az": 10, "world_az": True}]
        if i == "k34":
            shots.append({"at": W(i, "dizzy", nth=1, off=-0.2), "on": ["leo", "monster"], "size": "medium", "height": "high", "az": 0, "world_az": True})
        beats.append(beat(i, place=dict(LP), do=do, props=ball_props(), shots=shots))
    beats.append(beat("k35", place=dict(LP), do=[dance("leo", "tiny_bounce", face="smug"), copy("monster", "leo", 0, delay=1, face="sus")],
        props=ball_props(),
        shots=[{"at": 0, "on": "leo", "size": "close", "height": "chest", "az": 10, "amount": 0.55, "world_az": True}]))
    beats.append(beat("k36", place=dict(LP), do=[dance("leo", "jellyfish"), copy("monster", "leo", 0, delay=2, face="sus")],
        props=ball_props(),
        shots=[{"at": 0, "on": "leo", "size": "medium", "height": "ground", "az": -20, "amount": 0.3, "world_az": True}]))
    beats.append(beat("k37", place=dict(LP), do=[dance("leo", "jellyfish"), copy("monster", "leo", 0, delay=1, amp=1.2, face="worried")],
        props=ball_props(),
        shots=[{"at": 0, "on": ["leo", "monster"], "size": "medium", "height": "ground", "az": 0, "world_az": True},
               {"at": W("k37", "copy"), "on": "monster", "size": "medium", "height": "chest", "az": 20, "world_az": True}]))
    beats.append(beat("k38", place=dict(LP), do=[dance("monster", "knot", face="shock"), dance("leo", "jellyfish")],
        props=ball_props(),
        shots=[{"at": 0, "on": "monster", "size": "medium", "height": "ground", "az": -15, "world_az": True},
               {"at": W("k38", "knot"), "on": "monster", "size": "close", "height": "chest", "az": 10, "world_az": True}]))
    beats.append(beat("k39", place=dict(LP),
        do=[dance("monster", "knot", 0, W("k39", "fell"), face="terror"),
            {"who": "monster", "do": "fall_into", "at": W("k39", "fell"), "to": list(HOLE), "depth": 26},
            dance("leo", "tiny_bounce", face="shock")],
        props=ball_props(),
        shots=[{"at": 0, "on": "monster", "size": "medium", "height": "ground", "az": 40, "world_az": True},
               {"at": W("k39", "back"), "on": ["leo", "monster"], "size": "wide", "height": "high", "az": -10, "world_az": True}]))
    # the whole square shook
    beats.append(beat("shook", place={"leo": mark("leo")}, frames=HOLEFRAME,
        do=[dance("leo", "tiny_bounce", face="shock")],
        props=ball_props(),
        shake=[0.0, 0.45],
        effects=[{"at": 0.0, "kind": "dust", "pos": [0.0, -20.0, 0.0], "n": 16, "spread": 8.0, "size": 1.2}],
        sfx=[["thud", 0.05, 0.9]],
        shots=[{"at": 0, "on": "prop:hole", "size": "wide", "height": "high", "az": 10},
               {"at": W("shook", "shook"), "on": "leo", "size": "medium", "height": "chest", "az": -10}]))
    # 40 the music stopped (tape stop): silence, dust over the hole
    beats.append(beat("k40", place={"leo": mark("leo")}, frames=HOLEFRAME,
        do=[{"who": "leo", "do": "face", "face": "shock", "at": 0}],
        props=ball_props(),
        shots=[{"at": 0, "on": "prop:hole", "size": "wide", "height": "chest", "az": 0},
               {"at": W("k40", "stopped"), "on": "leo", "size": "medium", "height": "chest", "az": 10}]))
    # 41-42 everyone pops back; Nova last, with a hug
    back = [n for n in BALLS if n not in ("nova", "plum", "ben", "kai")]
    unp = [{"who": n, "do": "unpoof", "at": W("k41", "popped", off=round(-0.5 + 0.13 * k, 2))} for k, n in enumerate(back)]
    beats.append(beat("k41", place={"leo": mark("leo"), **{n: [BALLS[n][0], BALLS[n][1], 0] for n in back}},
        do=[*unp, *[{"who": n, "do": "face", "face": "shock", "at": W("k41", "popped", off=0.6)} for n in back[:4]],
            {"who": "leo", "do": "face", "face": "joy", "at": W("k41", "popped")}],
        props=ball_props(),
        shots=[{"at": 0, "on": ["leo", "prop:disco ball"], "size": "wide", "height": "high", "az": 0},
               {"at": W("k41", "person"), "on": ["leo", "dad", "grandma"], "size": "wide", "height": "high", "az": 15}]))
    for n in back:
        BALLS.pop(n)
    nx, ny = BALLS["nova"]
    beats.append(beat("k42", place={"leo": mark("leo", yaw=-30), "nova": [nx, ny, 40]},
        do=[{"who": "nova", "do": "unpoof", "at": W("k42", "even")},
            {"who": "nova", "do": "hug", "to": "leo", "at": W("k42", "nova", off=0.25), "face": "joy"}],
        props=ball_props(),
        shots=[{"at": 0, "on": ["leo", "nova"], "size": "medium", "height": "chest", "az": 0}]))
    # well, almost every disco ball (the principal is still on his lamppost)
    beats.append(beat("almost", place={}, props=lamppost_ball(),
        sfx=[["ding", W("almost", "every"), 0.4]],
        shots=[{"at": 0, "on": "prop:disco ball", "size": "medium", "height": "ground", "az": 25, "amount": 0.25}]))
    BALLS.pop("nova")
    # 43-44 the whole town does the jellyfish (the drop), even the monster
    everyone = ["leo", "nova", "blaze", "dad", "grandma", "mailman", "kim", "rosie", "mia", "ivy", "tess", "rosa", "mom", "milo", "dex"]
    fin = {n: mark(n) for n in everyone}
    beats.append(beat("k43", pause_after=10.0, place={**fin, "dj": mark("dj"), "monster": [0.0, -20.0, 0, 8.0]},
        do=[dance(["leo", "nova", "grandma", "dad"], "tiny_bounce", 0, W("k43", "jellyfish"), face="happy"),
            *crowd([n for n in everyone if n not in ("leo", "nova", "grandma", "dad")], 0, W("k43", "jellyfish"), move="sway"),
            dance(everyone, "jellyfish", W("k43", "jellyfish"), face="joy"),
            dance("dj", "dj_scratch"),
            dance("monster", "jellyfish", W("k43", "jellyfish", off=1.5), face="joy")],
        shots=[{"at": 0, "on": ["leo", "nova", "grandma"], "size": "wide", "height": "high", "az": 0},
               {"at": W("k43", "jellyfish", off=-0.1), "on": ["leo", "nova"], "size": "medium", "height": "ground", "az": 10},
               {"beat": {"from": W("k43", "jellyfish", off=1.0), "subjects": ["leo", "nova", "dad", "mailman"], "every": 2, "seed": 7}}]))
    beats.append(beat("k44", place={"monster": [0.0, -20.0, 0, 8.0], "leo": mark("leo"), "nova": mark("nova")},
        frames=HOLEFRAME,
        do=[dance("monster", "jellyfish", face="joy"), dance(["leo", "nova"], "jellyfish", face="joy")],
        shots=[{"at": 0, "on": "monster", "size": "medium", "height": "ground", "az": 0, "amount": 0.3}]))

    plan = {"cast": CAST, "belly": False, "voice": {"speed": 1.0},
            "music": {"bpm": 102, "cues": [
                ["k3", W("k3", "music"), "up"], ["k4", 0, "bed"],
                ["k17", W("k17", "faster"), "bpm", 124],
                ["k18", W("k18", "faster"), "bpm", 146], ["k18", W("k18", "faster", off=0.3), "up"], ["k19", 0, "bed"],
                ["k22", W("k22", "harder", off=0.3), "up"], ["k23", 0, "bed"],
                ["k28", 0, "bpm", 112],
                ["k40", W("k40", "stopped", off=0.35), "stop"],
                ["k43", W("k43", "jellyfish"), "drop", 102]]},
            "beats": beats}
    for c in plan["music"]["cues"]:
        c[0] = ORDER.index(c[0])
    plan["beats"] = beats
    assert [b["text"] for b in beats] == [TEXT[k] for k in ORDER]
    missing = [k for k, _t in TEXTS if k not in ORDER]
    assert not missing, "beats not staged: %s" % missing
    assert ORDER == [k for k, _t in TEXTS], "beats out of script order"
    text = " ".join(b["text"] for b in beats)
    for d in (HERE, CLIP):
        os.makedirs(d, exist_ok=True)
        json.dump(plan, open(os.path.join(d, "plan.json"), "w", encoding="utf8"), indent=1)
        open(os.path.join(d, "script.txt"), "w", encoding="utf8").write(text)
    stub = os.path.join(CLIP, "story.py")
    if not os.path.exists(stub):
        import sys
        sys.path.insert(0, ROOT)
        import make_video
        open(stub, "w").write(make_video.STUB)
    print("%d beats, %d words -> %s" % (len(beats), len(text.split()), CLIP))


if __name__ == "__main__":
    main()
