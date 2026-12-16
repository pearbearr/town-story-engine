// Dance move library for the three.js choreographer (choreo.mjs).
//
// Every move is a loop measured in BEATS, so it speeds up and slows down with the music's tempo map. A move is a list
// of poses at beat positions. Pose values use the bounce engine's channels (degrees, studs; see bounce/core/anim.py
// and bounce/moves/act.py for the conventions):
//   arm  swing: 0 down, 90 straight forward, 180 straight up   raise: sideways out +   twist: + across the chest
//   leg  swing: forward +   raise: sideways out +
//   torso pitch: lean forward +   roll: lean to own right +   twist: turn left +
//   head nod: look down +   turn: look left +   tilt: to own right +
//   root offsets: dx (own right +), dy (forward +), dyaw (turn left +), z (bounce height; negative = knees "bend")
// Shorthand: "arms.swing": [left, right] (or one number for both), "legs.raise": [left, right].
// A pose is FULL: every channel it doesn't list is at rest (0).
//
// Move fields:
//   len      loop length in beats
//   interp   "smooth" (curves through the poses), "snap" (hold, then a fast travel that lands ON the beat; the
//            engine's springs add the overshoot), "linear"
//   travel   snap travel time in beats (default 0.14); a key may give its own as a third value
//   spring   engine spring class while the move plays: "std" | "pop" | "light" | "none" | [period_s, zeta]
//   face     face to wear (assets/generated/faces/<face>.png; the monster has his own set)
//   steps    [[beat, "l"|"r"], ...] foot contacts (footstep sounds)
//   stomps   [beat, ...] heavy landings (thud, dust, camera shake)
//   yawPerLoop  degrees added every loop (spins keep turning instead of snapping back)
//   once     play one time and hold the last pose (backflip)
//   legComp  false = don't counter-rotate the legs against torso pitch/roll (lying moves like the worm)

const hips = { swing: -5, raise: 26, twist: 23 };   // hand on the hip (act.py "hips")

export const MOVES = {
  // ---------------------------------------------------------------- crowd basics
  bounce: {
    len: 2, interp: "snap", travel: 0.18, spring: "std", face: "happy",
    keys: [
      [0, { z: -0.2, "torso.pitch": 6, "head.nod": 10, "arms.swing": [20, -4], "arms.raise": [8, 8], "torso.roll": -3, "head.tilt": -4 }],
      [0.5, { z: 0.04, "head.nod": -3, "arms.swing": [6, 6], "arms.raise": [6, 6] }, 0.3],
      [1, { z: -0.2, "torso.pitch": 6, "head.nod": 10, "arms.swing": [-4, 20], "arms.raise": [8, 8], "torso.roll": 3, "head.tilt": 4 }],
      [1.5, { z: 0.04, "head.nod": -3, "arms.swing": [6, 6], "arms.raise": [6, 6] }, 0.3],
    ],
  },
  sway: {   // light dancing under the narration
    len: 4, interp: "smooth", spring: "std", face: "happy",
    keys: [
      [0, { z: -0.1, "torso.roll": -5, "head.tilt": -6, dx: 0.15, "arms.swing": [12, -2], "head.nod": 6 }],
      [1, { z: 0.02, "torso.roll": 0, "arms.swing": [4, 4], "head.nod": -2 }],
      [2, { z: -0.1, "torso.roll": 5, "head.tilt": 6, dx: -0.15, "arms.swing": [-2, 12], "head.nod": 6 }],
      [3, { z: 0.02, "torso.roll": 0, "arms.swing": [4, 4], "head.nod": -2 }],
    ],
    steps: [[0, "l"], [2, "r"]],
  },
  two_step: {
    len: 4, interp: "snap", travel: 0.2, spring: "std", face: "happy",
    keys: [
      [0, { dx: 0.5, z: -0.16, "rleg.raise": 10, "torso.roll": 6, "head.tilt": -6, "arms.swing": [26, -10], "arms.raise": [10, 6] }],
      [1, { dx: 0.5, z: 0.03, "head.nod": 8, "arms.swing": [6, 6], "arms.raise": [6, 6] }],
      [2, { dx: -0.5, z: -0.16, "lleg.raise": 10, "torso.roll": -6, "head.tilt": 6, "arms.swing": [-10, 26], "arms.raise": [6, 10] }],
      [3, { dx: -0.5, z: 0.03, "head.nod": 8, "arms.swing": [6, 6], "arms.raise": [6, 6] }],
    ],
    steps: [[0, "r"], [1, "l"], [2, "l"], [3, "r"]],
  },
  raise_roof: {
    len: 2, interp: "snap", travel: 0.15, spring: "std", face: "joy",
    keys: [
      [0, { "arms.swing": 170, "arms.raise": [-14, -14], z: -0.18, "head.nod": -12, "torso.pitch": -4 }],
      [0.5, { "arms.swing": 148, "arms.raise": [-26, -26], z: 0.04, "head.nod": -4 }, 0.25],
      [1, { "arms.swing": 170, "arms.raise": [-14, -14], z: -0.18, "head.nod": -12, "torso.pitch": -4 }],
      [1.5, { "arms.swing": 148, "arms.raise": [-26, -26], z: 0.04, "head.nod": -4 }, 0.25],
    ],
  },
  disco_point: {   // up to the top right, down across to the left hip
    len: 2, interp: "snap", travel: 0.13, spring: "std", face: "smug",
    keys: [
      [0, { "rarm.swing": 166, "rarm.raise": -42, "larm.swing": hips.swing, "larm.raise": hips.raise, "larm.twist": hips.twist,
            "torso.roll": -6, "head.turn": -16, "head.nod": -14, z: 0.03, dx: 0.15 }],
      [1, { "rarm.swing": 32, "rarm.twist": 38, "larm.swing": hips.swing, "larm.raise": hips.raise, "larm.twist": hips.twist,
            "torso.roll": 6, "head.turn": 10, "head.nod": 12, z: -0.2, dx: -0.1 }],
    ],
    steps: [[1, "r"]],
  },
  shimmy: {
    len: 1, interp: "smooth", spring: "light", face: "joy",
    keys: [
      [0, { "arms.raise": [74, 74], "arms.swing": [12, 12], "torso.twist": 14, "head.turn": -10, z: -0.08 }],
      [0.5, { "arms.raise": [74, 74], "arms.swing": [12, 12], "torso.twist": -14, "head.turn": 10, z: -0.02 }],
    ],
  },
  clap: {
    len: 1, interp: "snap", travel: 0.12, spring: "std", face: "joy",
    keys: [
      [0, { "arms.swing": [86, 86], "arms.twist": [42, 42], z: -0.12, "head.nod": 4 }],
      [0.5, { "arms.swing": [78, 78], "arms.twist": [14, 14], "arms.raise": [10, 10], z: 0.02, "head.nod": -4 }, 0.2],
    ],
  },
  point_laugh: {   // kids pointing and laughing at Leo
    len: 1, interp: "snap", travel: 0.12, spring: "std", face: "joy",
    keys: [
      [0, { "rarm.swing": 92, "rarm.twist": -6, "torso.pitch": 14, "head.nod": 8, z: -0.12, "larm.swing": hips.swing, "larm.raise": hips.raise, "larm.twist": hips.twist }],
      [0.5, { "rarm.swing": 96, "rarm.twist": -6, "torso.pitch": -2, "head.nod": -10, z: 0.03, "larm.swing": hips.swing, "larm.raise": hips.raise, "larm.twist": hips.twist }, 0.2],
    ],
  },
  // ---------------------------------------------------------------- Nora: the best dancer
  groove: {
    len: 4, interp: "smooth", spring: "std", face: "smug",
    keys: [
      [0, { "torso.pitch": 10, "head.nod": 12, z: -0.22, "arms.swing": [72, 20], "arms.twist": [30, 0], "torso.twist": 12, dx: 0.2 }],
      [1, { "torso.pitch": -6, "head.nod": -8, z: 0.05, "arms.swing": [122, 60], "arms.twist": [10, 26], "torso.roll": 4 }],
      [2, { "torso.pitch": 10, "head.nod": 12, z: -0.22, "arms.swing": [20, 72], "arms.twist": [0, 30], "torso.twist": -12, dx: -0.2 }],
      [3, { "torso.pitch": -6, "head.nod": -8, z: 0.05, "arms.swing": [60, 122], "arms.twist": [26, 10], "torso.roll": -4 }],
    ],
    steps: [[0, "l"], [2, "r"]],
  },
  freeze: {   // the big finish pose
    len: 1, interp: "snap", travel: 0.1, spring: "pop", face: "smug",
    keys: [[0, { "rarm.swing": 170, "rarm.raise": -30, "larm.swing": hips.swing, "larm.raise": hips.raise, "larm.twist": hips.twist,
                 "torso.roll": -8, "head.tilt": -10, "head.nod": -6, "rleg.raise": 12, z: 0.02 }]],
  },
  // ---------------------------------------------------------------- Leo: the worst dancer (3-beat loop against 4/4)
  flail: {
    len: 3, interp: "snap", travel: 0.16, spring: "pop", face: "worried",
    keys: [
      [0, { "larm.swing": 160, "rarm.swing": -28, "rarm.raise": 40, "lleg.swing": 34, "torso.pitch": -10, "head.turn": 25, z: 0.08, dx: 0.2 }],
      [0.6, { "larm.swing": -18, "larm.raise": 62, "rarm.swing": 132, "rleg.swing": -24, "torso.roll": 12, "head.tilt": -22, z: -0.26, dx: -0.1 }],
      [1.3, { "arms.swing": [92, 170], "arms.raise": [80, -20], "rleg.raise": 24, "torso.twist": 24, "head.nod": 20, z: 0.04 }],
      [2.2, { "larm.swing": 40, "larm.twist": -60, "rarm.swing": 18, "rarm.raise": 72, "lleg.raise": 20, "torso.roll": -14, "head.turn": -30, z: -0.16, dx: 0.15 }],
    ],
    steps: [[0, "l"], [0.6, "r"], [2.2, "l"]],
  },
  robot: {
    len: 4, interp: "snap", travel: 0.07, spring: "none", face: "blank",
    keys: [
      [0, { "rarm.swing": 90, "head.turn": -28, "torso.twist": -8 }],
      [1, { "rarm.raise": 90, "larm.swing": 90, "head.turn": 0 }],
      [2, { "arms.swing": [90, 90], "head.turn": 28, "torso.twist": 8, z: -0.12 }],
      [3, { "arms.raise": [90, 90], "head.turn": 0, "head.nod": -6 }],
    ],
    steps: [[0, "r"], [2, "l"]],
  },
  chicken: {
    len: 2, interp: "snap", travel: 0.12, spring: "std", face: "joy",
    keys: [
      [0, { "arms.raise": [66, 66], "arms.swing": [-6, -6], "torso.pitch": 16, "head.nod": 26, "lleg.swing": 26, "lleg.raise": 8, z: -0.16 }],
      [0.5, { "arms.raise": [14, 14], "arms.swing": [-6, -6], "torso.pitch": 6, "head.nod": -16, z: 0.03 }, 0.18],
      [1, { "arms.raise": [66, 66], "arms.swing": [-6, -6], "torso.pitch": 16, "head.nod": 26, "rleg.swing": 26, "rleg.raise": 8, z: -0.16 }],
      [1.5, { "arms.raise": [14, 14], "arms.swing": [-6, -6], "torso.pitch": 6, "head.nod": -16, z: 0.03 }, 0.18],
    ],
    steps: [[0, "l"], [1, "r"]],
  },
  spin: {
    len: 2, interp: "linear", spring: "light", face: "joy", yawPerLoop: 360, noWrap: true,
    keys: [
      [0, { dyaw: 0, "arms.raise": [82, 82], "arms.swing": [10, 10], "head.tilt": 10, z: -0.05 }],
      [1, { dyaw: 180, "arms.raise": [82, 82], "arms.swing": [10, 10], "head.tilt": 10, z: 0.05 }],
      [2, { dyaw: 360, "arms.raise": [82, 82], "arms.swing": [10, 10], "head.tilt": 10, z: -0.05 }],
    ],
    steps: [[0, "l"], [1, "r"]],
  },
  dizzy: {
    len: 2, interp: "smooth", spring: "light", face: "dizzy",
    keys: [
      [0, { "torso.roll": 9, "head.tilt": 18, "head.nod": 6, "arms.raise": [30, 18], "arms.swing": [10, -6], dx: 0.25, z: -0.06 }],
      [1, { "torso.roll": -9, "head.tilt": -18, "head.nod": 6, "arms.raise": [18, 30], "arms.swing": [-6, 10], dx: -0.25, z: -0.06 }],
    ],
    steps: [[0, "r"], [1, "l"]],
  },
  jellyfish: {   // Leo's worst move: arms up and floppy, everything wobbles
    len: 2, interp: "smooth", spring: [7 / 30, 0.22], face: "joy",
    keys: [
      [0, { "larm.swing": 166, "larm.raise": -36, "rarm.swing": 150, "rarm.raise": 6, "torso.roll": 11, "head.tilt": 16, "lleg.raise": 11, "rleg.raise": -3, z: -0.12 }],
      [0.5, { "larm.swing": 150, "larm.raise": 6, "rarm.swing": 166, "rarm.raise": -36, "torso.roll": -11, "head.tilt": -16, "lleg.raise": -3, "rleg.raise": 11, z: 0.04 }],
      [1, { "larm.swing": 166, "larm.raise": -36, "rarm.swing": 150, "rarm.raise": 6, "torso.roll": 11, "torso.pitch": 8, "head.tilt": 16, "head.nod": 8, "lleg.raise": 11, "rleg.raise": -3, z: -0.14 }],
      [1.5, { "larm.swing": 150, "larm.raise": 6, "rarm.swing": 166, "rarm.raise": -36, "torso.roll": -11, "head.tilt": -16, "lleg.raise": -3, "rleg.raise": 11, z: 0.04 }],
    ],
    steps: [[0, "l"], [1, "r"]],
  },
  // ---------------------------------------------------------------- Grandma
  worm: {   // lying face-down, a wave runs from chest to hips
    len: 2, interp: "smooth", spring: "std", face: "joy", legComp: false,
    keys: [
      [0, { "torso.pitch": 74, "head.nod": -34, "arms.swing": [62, 62], "arms.raise": [10, 10], "legs.swing": [0, 0], z: 0.25 }],
      [0.5, { "torso.pitch": 90, "head.nod": -20, "arms.swing": [20, 20], "arms.raise": [40, 40], "legs.swing": [-8, -8], z: 0.05 }],
      [1, { "torso.pitch": 104, "head.nod": -16, "arms.swing": [0, 0], "arms.raise": [64, 64], "legs.swing": [-34, -34], z: 0.3 }],
      [1.5, { "torso.pitch": 90, "head.nod": -24, "arms.swing": [30, 30], "arms.raise": [30, 30], "legs.swing": [-12, -12], z: 0.02 }],
    ],
  },
  // ---------------------------------------------------------------- the monster
  stomp: {
    len: 2, interp: "snap", travel: 0.16, spring: "std", face: "grin",
    keys: [
      [0, { "torso.pitch": 10, "head.nod": 14, "arms.swing": [52, 52], "arms.raise": [58, 58], z: -0.24 }],
      [0.5, { "rleg.swing": 44, "torso.roll": 7, "head.nod": -8, "arms.swing": [96, 70], "arms.raise": [40, 50], z: 0.5 }, 0.22],
      [1, { "torso.pitch": 10, "head.nod": 14, "arms.swing": [52, 52], "arms.raise": [58, 58], z: -0.24 }],
      [1.5, { "lleg.swing": 44, "torso.roll": -7, "head.nod": -8, "arms.swing": [70, 96], "arms.raise": [50, 40], z: 0.5 }, 0.22],
    ],
    stomps: [0, 1],
  },
  monster_groove: {   // big shoulders, head bob, claws out
    len: 4, interp: "snap", travel: 0.18, spring: "std", face: "grin",
    keys: [
      [0, { "arms.swing": [40, 40], "arms.raise": [44, 44], "torso.twist": 16, "head.nod": 12, z: -0.2, "torso.pitch": 6 }],
      [1, { "arms.swing": [70, 30], "arms.raise": [30, 50], "torso.twist": 0, "head.nod": -6, z: 0.04, "head.tilt": 8 }],
      [2, { "arms.swing": [40, 40], "arms.raise": [44, 44], "torso.twist": -16, "head.nod": 12, z: -0.2, "torso.pitch": 6 }],
      [3, { "arms.swing": [30, 70], "arms.raise": [50, 30], "torso.twist": 0, "head.nod": -6, z: 0.04, "head.tilt": -8 }],
    ],
    steps: [[0, "l"], [2, "r"]],
  },
  knot: {   // legs cross and tangle, arms windmill for balance
    len: 2, interp: "smooth", spring: "light", face: "shock",
    keys: [
      [0, { "lleg.raise": -30, "rleg.raise": -26, "lleg.twist": 18, "torso.roll": 15, "head.tilt": 20, "arms.raise": [96, 60], "arms.swing": [30, 120], z: -0.1, dx: 0.4 }],
      [1, { "lleg.raise": -34, "rleg.raise": -30, "rleg.twist": 18, "torso.roll": -15, "head.tilt": -20, "arms.raise": [60, 96], "arms.swing": [120, 30], z: -0.12, dx: -0.4 }],
    ],
  },
  // ---------------------------------------------------------------- acting while dancing (nobody may stop!)
  tiny_bounce: {   // keep the feet moving while talking or listening
    len: 2, interp: "snap", travel: 0.2, spring: "std", face: "worried",
    keys: [
      [0, { z: -0.12, "arms.swing": [10, 4], "arms.raise": [6, 6], "head.nod": 5 }],
      [0.5, { z: 0.02, "arms.swing": [4, 4], "arms.raise": [5, 5] }, 0.3],
      [1, { z: -0.12, "arms.swing": [4, 10], "arms.raise": [6, 6], "head.nod": 5 }],
      [1.5, { z: 0.02, "arms.swing": [4, 4], "arms.raise": [5, 5] }, 0.3],
    ],
  },
  beg_bounce: {   // hands together, looking up at the monster, still bouncing
    len: 2, interp: "snap", travel: 0.2, spring: "std", face: "teary",
    keys: [
      [0, { "arms.swing": [102, 102], "arms.twist": [42, 42], "head.nod": -24, "torso.pitch": 6, z: -0.14 }],
      [0.5, { "arms.swing": [112, 112], "arms.twist": [42, 42], "head.nod": -20, "torso.pitch": 2, z: 0.02 }, 0.3],
      [1, { "arms.swing": [102, 102], "arms.twist": [42, 42], "head.nod": -24, "torso.pitch": 6, z: -0.14 }],
      [1.5, { "arms.swing": [112, 112], "arms.twist": [42, 42], "head.nod": -20, "torso.pitch": 2, z: 0.02 }, 0.3],
    ],
  },
  whisper: {   // a hand at the mouth, leaning in, still bouncing
    len: 2, interp: "snap", travel: 0.2, spring: "std", face: "sus",
    keys: [
      [0, { "rarm.swing": 128, "rarm.twist": 50, "torso.roll": 8, "head.tilt": 10, "head.turn": 12, z: -0.12 }],
      [1, { "rarm.swing": 132, "rarm.twist": 50, "torso.roll": 6, "head.tilt": 10, "head.turn": 12, z: 0.0 }],
    ],
  },
  hold_bounce: {   // holding something out in the right hand (the classic Roblox tool hold), still bouncing
    len: 2, interp: "snap", travel: 0.2, spring: "std", face: "cry",
    keys: [
      [0, { "rarm.swing": 86, "rarm.raise": -4, "larm.swing": 8, z: -0.12, "head.nod": 12 }],
      [1, { "rarm.swing": 90, "rarm.raise": -4, "larm.swing": 2, z: 0.0, "head.nod": 8 }],
    ],
  },
  dj_scratch: {   // one hand on the headphones, one scratching the record, head nodding
    len: 1, interp: "snap", travel: 0.12, spring: "std", face: "smug",
    keys: [
      [0, { "larm.swing": 150, "larm.twist": 52, "rarm.swing": 70, "rarm.twist": 34, "head.nod": 16, z: -0.1 }],
      [0.5, { "larm.swing": 150, "larm.twist": 52, "rarm.swing": 70, "rarm.twist": 6, "head.nod": -4, z: 0.02 }, 0.15],
    ],
  },
  laugh: {   // the monster laughing at Leo: head back, belly shaking
    len: 1, interp: "snap", travel: 0.1, spring: "std", face: "joy",
    keys: [
      [0, { "torso.pitch": -10, "head.nod": -22, "arms.swing": [30, 30], "arms.raise": [40, 40], z: -0.12 }],
      [0.5, { "torso.pitch": -4, "head.nod": -14, "arms.swing": [36, 36], "arms.raise": [34, 34], z: 0.0 }, 0.15],
    ],
  },
  // ---------------------------------------------------------------- one-offs
  tired: {   // hands on knees, panting
    len: 1, interp: "smooth", spring: "std", face: "pain",
    keys: [
      [0, { "torso.pitch": 38, "arms.swing": [44, 44], "arms.raise": [12, 12], "head.nod": -14, z: -0.26 }],
      [0.5, { "torso.pitch": 30, "arms.swing": [42, 42], "arms.raise": [12, 12], "head.nod": -20, z: -0.2 }],
    ],
  },
  backflip: {   // Dad's backflip: crouch, launch, under-rotate, land on his back
    len: 2.5, interp: "linear", spring: "light", face: "joy", once: true, noWrap: true, legComp: false,
    keys: [
      [0, { z: -0.35, "torso.pitch": 22, "arms.swing": [-40, -40], "legs.swing": [22, 22] }],
      [0.4, { z: 1.2, "torso.pitch": -40, "arms.swing": [170, 170], "legs.swing": [10, 10] }],
      [1.0, { z: 3.6, "torso.pitch": -170, "arms.swing": [150, 150], "legs.swing": [60, 60] }],
      [1.6, { z: 2.4, "torso.pitch": -250, "arms.swing": [120, 120], "legs.swing": [40, 40] }],
      [2.1, { z: 0.0, "torso.pitch": -268, "arms.swing": [90, 90], "arms.raise": [40, 40], "legs.swing": [10, 10] }],
      [2.5, { z: 0.0, "torso.pitch": -270, "arms.swing": [100, 100], "arms.raise": [50, 50] }],
    ],
  },
};

// Moves whose name ends in "_m" are the same move mirrored left/right (choreo.mjs mirrors on request too).
export function moveNames() {
  return Object.keys(MOVES);
}
