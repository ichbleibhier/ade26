"""Shared landmarks for Arthur's sculpt (H = 1.0 = boot sole to hair tips).

Imported by arthur_sculpt.py and the part modules (parts_hands.py, parts_boots.py), so
lanes can work on separate files. Axes: +Z up, Arthur faces -Y, his RIGHT side is -X.
"""
import numpy as np

from sdf import Noise3

NZ = Noise3(seed=26)
RNG_SEED = 2626

# ============================================================= landmarks (H = 1.0)
EYE_R = 0.033
# set 6 mm deeper in cycle 1: side close-ups showed the eyeballs bulging out of the face
EYE_C = {"R": (-0.05, -0.092, 0.897), "L": (0.051, -0.090, 0.9)}   # r2: 1/8 ED wider apart, 1/6 ED higher   # iter3: measured (docs/HEAD_LANDMARKS.md)
# the whole head (and hair) is pushed forward and down: hunched, head-forward posture
HEAD_OFFSET = np.array((0.0, -0.048, -0.012))   # iter2b: head further forward (hunch)
# review r5: the head was ~1/7 too big for the body. Head and hair are sculpted in head-local
# space (+HEAD_OFFSET), then scaled about a neck pivot. Everything that places things on the
# head in world space (eyes, landmarks, review tools) must go through head_to_world().
HEAD_SCALE = 0.87
HEAD_PIVOT = np.array((0.0, -0.06, 0.70))
HEAD_LIFT = np.array((0.0, 0.0, 0.045))   # review r6: the head sat ~1 eye low (chin sank into the collar)


def head_to_world(p):
    """Head-local point(s) -> world (offset, then scale about the neck pivot)."""
    return HEAD_PIVOT + HEAD_SCALE * (np.add(p, HEAD_OFFSET) - HEAD_PIVOT) + HEAD_LIFT


def world_to_offset(v):
    """World point(s) -> head-local + HEAD_OFFSET (undo the scale only)."""
    return HEAD_PIVOT + (np.asarray(v) - HEAD_LIFT - HEAD_PIVOT) / HEAD_SCALE
# iter2 (owner review): shoulders lower and narrower, sloping straight down from the collar;
# arms hang close to the body with the elbows slightly back and the forearms forward
SHOULDER = {"R": (-0.235, 0.01, 0.642), "L": (0.238, 0.008, 0.639)}   # r8: deltoid up 0.03 and out 0.02
ELBOW = {"R": (-0.263, -0.004, 0.50), "L": (0.267, 0.0, 0.497)}   # r8: elbow out 0.025, wrist unchanged
WRIST = {"R": (-0.226, -0.046, 0.401), "L": (0.230, -0.041, 0.398)}   # r8: +0.015 (wider r8 hands put the tips ~0.045 below the sock roll; reference ~0.02)
HIP_X = 0.092
FOOT_X = {"R": -0.104, "L": 0.107}
SWEATER_BOTTOM = 0.53
SHORTS_TOP = 0.57
SHORTS_HEM = 0.262
BOOT_TOP = 0.162

