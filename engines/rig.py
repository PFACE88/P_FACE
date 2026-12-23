"""Procedural human rig: forward kinematics, 2-bone IK and posing helpers.

Coordinates (metres): +x = the way the figure faces, +y = up, +z = figure's left.
Angle conventions (degrees, absolute, measured in the sagittal x-y plane):
  limbs : 0 = hanging down, 90 = pointing forward, 180 = up, -90 = backward
  spine : 0 = upright,      90 = pointing forward (horizontal), -90 = pointing backward
  foot  : 0 = sole flat, ankle->toe pointing forward; negative = toes pointing down
These are stylised proportions, not anthropometrically validated measurements.
"""
import math
from dataclasses import dataclass

import numpy as np

# Segment lengths (m) and radii used by the renderer
L = dict(thigh=0.45, shank=0.44, foot=0.20, heel=0.06, ankle_h=0.07,
         upper_arm=0.30, forearm=0.26, hand=0.08,
         spine_low=0.24, spine_up=0.30, neck=0.10, head_r=0.11,
         shoulder_w=0.20, hip_w=0.10)
BODY_R = dict(thigh=0.075, shank=0.055, foot=0.04, upper_arm=0.048, forearm=0.042, hand=0.035,
              spine_low=0.115, spine_up=0.135, neck=0.05, shoulders=0.058, hips=0.075)


def rad(d):
    return math.radians(d)


def limb_dir(a, ab=0.0, side=1):
    """Unit vector for a limb at sagittal angle a with lateral abduction ab (degrees)."""
    a, ab = rad(a), rad(ab)
    return np.array([math.sin(a) * math.cos(ab), -math.cos(a) * math.cos(ab), side * math.sin(ab)])


def spine_dir(a):
    a = rad(a)
    return np.array([math.sin(a), math.cos(a), 0.0])


def vec_to_limb_angle(vx, vy):
    return math.degrees(math.atan2(vx, -vy))


def vec_to_spine_angle(vx, vy):
    return math.degrees(math.atan2(vx, vy))


def ik2(root, target, l1, l2, prefer=(0.0, -1.0)):
    """Planar two-bone IK in x-y. Returns (joint, (a1, a2) limb angles). `prefer` picks the bend side."""
    root = np.asarray(root[:2], float)
    target = np.asarray(target[:2], float)
    d = target - root
    dist = float(np.hypot(*d))
    dist = min(max(dist, abs(l1 - l2) + 1e-4), l1 + l2 - 1e-4)
    base = math.atan2(d[1], d[0])
    c = (l1 * l1 + dist * dist - l2 * l2) / (2 * l1 * dist)
    off = math.acos(max(-1.0, min(1.0, c)))
    best = None
    for s in (1, -1):
        ang = base + s * off
        j = root + l1 * np.array([math.cos(ang), math.sin(ang)])
        score = float(np.dot(j - root, prefer))
        if best is None or score > best[0]:
            best = (score, j)
    j = best[1]
    end = root + (target - root) * (dist / max(float(np.hypot(*(target - root))), 1e-9))
    a1 = vec_to_limb_angle(*(j - root))
    a2 = vec_to_limb_angle(*(end - j))
    return j, (a1, a2)


@dataclass
class Pose:
    p: tuple = (0.0, 0.96)          # pelvis x, y
    sp1: float = 0.0                # lower spine angle
    sp2: float = 0.0                # upper spine angle
    neck: float = 0.0
    armL: tuple = (0, 0, 8)         # (upper arm angle, forearm angle, abduction[, forearm abduction])
    armR: tuple = (0, 0, 8)
    legL: tuple = (0, 0, 0, 3)      # (thigh angle, shank angle, foot angle, abduction)
    legR: tuple = (0, 0, 0, 3)
    roll: float = 0.0               # roll of whole body about the x axis through the pelvis
    lift: float = 0.0               # extra height (jumps)
    effort: float = 0.5             # 0..1 muscle activation for highlight intensity
    autoground: bool = False        # shift so the lowest body point rests on the floor
    anchor: tuple = None            # (joint_name, x) keep that joint at this x after solving
    hand_flat: bool = False         # hands lie flat/forward (planted palms) instead of following the forearm


JOINTS = ["pelvis", "spine", "chest", "neck", "head", "hipL", "hipR", "kneeL", "kneeR",
          "ankleL", "ankleR", "heelL", "heelR", "toeL", "toeR", "shoulderL", "shoulderR",
          "elbowL", "elbowR", "wristL", "wristR", "handL", "handR"]


def _roll(v, ang, origin):
    if abs(ang) < 1e-9:
        return v
    c, s = math.cos(rad(ang)), math.sin(rad(ang))
    d = v - origin
    return origin + np.array([d[0], d[1] * c - d[2] * s, d[1] * s + d[2] * c])


def foot_vec(f):
    f = rad(f)
    return np.array([math.cos(f), math.sin(f), 0.0])


def sole_offsets(f):
    """Vectors from the ankle to the heel-sole and toe-sole contact points."""
    along = foot_vec(f)
    down = np.array([math.sin(rad(f)), -math.cos(rad(f)), 0.0]) * (L["ankle_h"] - BODY_R["foot"])
    return -along * L["heel"] + down, along * L["foot"] + down


def solve(pose: Pose):
    """Forward kinematics -> dict of joint name -> np.array([x, y, z])."""
    J = {}
    pel = np.array([pose.p[0], pose.p[1], 0.0])
    J["pelvis"] = pel
    J["spine"] = pel + spine_dir(pose.sp1) * L["spine_low"]
    J["chest"] = J["spine"] + spine_dir(pose.sp2) * L["spine_up"]
    J["neck"] = J["chest"] + spine_dir(pose.neck) * L["neck"]
    J["head"] = J["neck"] + spine_dir(pose.neck) * L["head_r"]
    z = np.array([0, 0, 1.0])
    J["hipL"], J["hipR"] = pel + z * L["hip_w"], pel - z * L["hip_w"]
    sh_base = J["chest"] - spine_dir(pose.sp2) * 0.05
    J["shoulderL"], J["shoulderR"] = sh_base + z * L["shoulder_w"], sh_base - z * L["shoulder_w"]
    for side, tag in ((1, "L"), (-1, "R")):
        arm = pose.armL if side == 1 else pose.armR
        a1, a2, ab = arm[:3]
        ab2 = arm[3] if len(arm) > 3 else ab
        J["elbow" + tag] = J["shoulder" + tag] + limb_dir(a1, ab, side) * L["upper_arm"]
        J["wrist" + tag] = J["elbow" + tag] + limb_dir(a2, ab2, side) * L["forearm"]
        hdir = np.array([1.0, 0.0, 0.0]) if pose.hand_flat else limb_dir(a2, ab2, side)
        J["hand" + tag] = J["wrist" + tag] + hdir * L["hand"]
        t1, t2, f, lab = pose.legL if side == 1 else pose.legR
        J["knee" + tag] = J["hip" + tag] + limb_dir(t1, lab, side) * L["thigh"]
        J["ankle" + tag] = J["knee" + tag] + limb_dir(t2, lab, side) * L["shank"]
        heel, toe = sole_offsets(f)
        J["heel" + tag] = J["ankle" + tag] + heel
        J["toe" + tag] = J["ankle" + tag] + toe
    if pose.roll:
        J = {k: _roll(v, pose.roll, pel) for k, v in J.items()}
    if pose.autoground:
        low = min(bottom_y(J, pose.roll))
        for k in J:
            J[k] = J[k] + np.array([0, -low, 0])
    if pose.anchor:
        name, x = pose.anchor
        dx = x - J[name][0]
        for k in J:
            J[k] = J[k] + np.array([dx, 0, 0])
    if pose.lift:
        for k in J:
            J[k] = J[k] + np.array([0, pose.lift, 0])
    return J


def bones(J=None):
    """(name, joint_a, joint_b, radius) used for drawing and for ground checks."""
    R = BODY_R
    out = [("pelvis_low", "pelvis", "spine", R["spine_low"]),
           ("chest", "spine", "chest", R["spine_up"]),
           ("neck", "chest", "neck", R["neck"]),
           ("shoulders", "shoulderL", "shoulderR", R["shoulders"]),
           ("hips", "hipL", "hipR", R["hips"])]
    for t in ("L", "R"):
        out += [("thigh" + t, "hip" + t, "knee" + t, R["thigh"]),
                ("shank" + t, "knee" + t, "ankle" + t, R["shank"]),
                ("foot" + t, "heel" + t, "toe" + t, R["foot"]),
                ("uarm" + t, "shoulder" + t, "elbow" + t, R["upper_arm"]),
                ("farm" + t, "elbow" + t, "wrist" + t, R["forearm"]),
                ("hand" + t, "wrist" + t, "hand" + t, R["hand"])]
    return out


def bottom_y(J, roll=0.0):
    ys = []
    for _, a, b, r in bones():
        ys += [J[a][1] - r, J[b][1] - r]
    ys.append(J["head"][1] - L["head_r"])
    return ys


def ground_clearance(J):
    return min(bottom_y(J))


def toe_chain(a1, a2, f):
    """Vector pelvis-side hip -> toe-sole for planted-foot calculations."""
    _, toe = sole_offsets(f)
    return limb_dir(a1)[:2] * L["thigh"] + limb_dir(a2)[:2] * L["shank"] + toe[:2]


def ankle_for_toe(toe_x, f):
    """Ankle position (x, y) that puts the toe on the floor at toe_x for foot angle f."""
    fr = rad(f)
    down = L["ankle_h"] - BODY_R["foot"]
    x = toe_x - (L["foot"] * math.cos(fr) + down * math.sin(fr))
    y = BODY_R["foot"] - (L["foot"] * math.sin(fr) - down * math.cos(fr))
    return np.array([x, y])


def ankle_flat(x=0.0):
    return np.array([x, L["ankle_h"]])
