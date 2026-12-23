"""Procedural demonstrations for the gym exercises, with simple equipment (stylised, not mocap).

Each pose function maps p in [0,1) to a Pose; each equipment function maps the solved joints to a
list of ("rod", a, b, radius, kind) / ("box", x0, x1, y0, y1, z0, z1) items in world space.
"""
import math

import numpy as np

from .rig import Pose, L, BODY_R, ik2, solve, spine_dir, ankle_flat, ankle_for_toe
from .animations import (Anim, ANIMS, hold_cyc, lerp, squat_pose_from_depth, tricep_dip, calf_raise)


def _v(x, y, z=0.0):
    return np.array([x, y, z], float)


def _reach(pose, target, prefer, arms="LR"):
    """Bend the arm(s) with IK so the wrist reaches target (x, y)."""
    J = solve(pose)
    for t in arms:
        _, (a1, a2) = ik2(J["shoulder" + t], np.asarray(target[:2], float), L["upper_arm"], L["forearm"], prefer)
        setattr(pose, "arm" + t, (a1, a2, 0))
    return pose


def _shoulder(pose):
    return solve(pose)["shoulderL"][:2]


def _legs(pel, ankle, prefer=(1.0, 0.3), foot=0.0, ab=4):
    _, (t1, t2) = ik2(pel, ankle, L["thigh"], L["shank"], prefer)
    return (t1, t2, foot, ab), (t1, t2, foot, -ab)


# ---------------------------------------------------------------- body set-ups
SEAT_TOP = 0.40
SEAT_PEL = SEAT_TOP + 0.11
BENCH_TOP = 0.42
LIE_PEL = BENCH_TOP + 0.115


def _standing(lean=0.0, effort=0.5):
    return Pose(p=(0.0, 0.955), sp1=lean, sp2=lean, neck=lean * 0.5, legL=(3, -2, 0, 5), legR=(3, -2, 0, -5),
                autoground=True, anchor=("ankleL", 0.0), effort=effort)


def _seated(lean=0.0, effort=0.5):
    return Pose(p=(0.0, SEAT_PEL), sp1=lean, sp2=lean, neck=lean * 0.5, legL=(90, 0, 0, 6), legR=(90, 0, 0, -6),
                effort=effort)


def _lying(back=-90.0, effort=0.5):
    pel = (0.0, LIE_PEL)
    lL, lR = _legs(pel, ankle_flat(0.52), (0.0, 1.0), ab=12)
    return Pose(p=pel, sp1=back, sp2=back, neck=back, legL=lL, legR=lR, effort=effort)


def _e(p):
    return hold_cyc(p, 0.1)


# ---------------------------------------------------------------- equipment
def _rod(a, b, r=0.014, kind="steel"):
    return ("rod", np.asarray(a, float), np.asarray(b, float), r, kind)


def _dumbbell(c, axis="z"):
    d = _v(0, 0, 1) if axis == "z" else _v(1, 0, 0)
    return [_rod(c - d * 0.09, c + d * 0.09)] + [_rod(c + d * s * 0.09, c + d * s * 0.13, 0.055, "plate") for s in (-1, 1)]


def _dumbbells(axis="z", hands="LR"):
    return lambda J: [it for t in hands for it in _dumbbell(J["hand" + t], axis)]


def _barbell(c):
    zs = np.linspace(-0.72, 0.72, 7)
    items = [_rod(_v(c[0], c[1], a), _v(c[0], c[1], b)) for a, b in zip(zs[:-1], zs[1:])]
    items += [_rod(_v(c[0], c[1], s * 0.62), _v(c[0], c[1], s * 0.66), 0.14, "plate") for s in (-1, 1)]
    return items


def _hand_bar(J):
    return _barbell((J["handL"] + J["handR"]) / 2)


def _short_bar(J):
    c = (J["handL"] + J["handR"]) / 2
    return [_rod(_v(c[0], c[1], -0.34), _v(c[0], c[1], 0.34), 0.018)]


def _cable(anchor, hands="LR"):
    def fn(J):
        a = np.asarray(anchor, float)
        out = [_rod(_v(a[0], 0.0, a[2]), _v(a[0], max(a[1], 0.15), a[2]), 0.035, "frame")]
        for t in hands:
            out.append(_rod(a, J["hand" + t], 0.006, "cable"))
            out.append(_rod(J["hand" + t] - _v(0, 0, 0.05), J["hand" + t] + _v(0, 0, 0.05), 0.018))
        return out
    return fn


def _bench(x0, x1, top=BENCH_TOP, z=0.17):
    return [("box", x0, x1, top - 0.08, top, -z, z),
            ("box", x0 + 0.06, x0 + 0.12, 0.0, top - 0.08, -z, z),
            ("box", x1 - 0.12, x1 - 0.06, 0.0, top - 0.08, -z, z)]


def _seat(back=True):
    items = _bench(-0.20, 0.22, SEAT_TOP)
    if back:
        items.append(_rod(_v(-0.19, SEAT_TOP), _v(-0.19, 1.12), 0.045, "pad"))
    return items


def _both(*fns):
    def fn(J):
        out = []
        for f in fns:
            out += f(J) if callable(f) else f
        return out
    return fn


# ---------------------------------------------------------------- chest / shoulders press
def _lie_press(back, p):
    d = _e(p)
    pose = _lying(back, effort=1.0 - 0.6 * d)
    sx, sy = _shoulder(pose)
    # start at arms straight, lower to the chest, press back up
    return _reach(pose, (sx + lerp(0.02, 0.09, d), sy + lerp(0.54, 0.13, d)), (0.4, -1.0))


def bench_press(p):
    return _lie_press(-90.0, p)


def incline_db_press(p):
    return _lie_press(-60.0, p)


def machine_chest_press(p):
    e = _e(p)
    pose = _seated(effort=0.4 + 0.6 * e)
    sx, sy = _shoulder(pose)
    return _reach(pose, (sx + lerp(0.18, 0.545, e), sy - 0.10), (-1.0, -0.6))


def cable_fly(p):
    e = _e(p)
    pose = _standing(10, 0.4 + 0.6 * e)
    ab = lerp(72.0, 4.0, e)
    pose.armL = pose.armR = (82, 98, ab)
    return pose


def _overhead(pose, e):
    sx, sy = _shoulder(pose)
    return _reach(pose, (sx + lerp(0.12, 0.02, e), sy + lerp(0.08, 0.55, e)), (0.6, -1.0))


def ohp(p):
    e = _e(p)
    return _overhead(_standing(0, 0.4 + 0.6 * e), e)


def machine_shoulder_press(p):
    e = _e(p)
    return _overhead(_seated(0, 0.4 + 0.6 * e), e)


def lateral_raise(p):
    e = _e(p)
    pose = _standing(4, 0.3 + 0.7 * e)
    ab = lerp(9.0, 86.0, e)
    pose.armL = pose.armR = (6, 14, ab)
    return pose


def face_pull(p):
    e = _e(p)
    pose = _standing(-4, 0.3 + 0.7 * e)
    pose.armL = pose.armR = (lerp(95, 92, e), lerp(100, 125, e), lerp(3, 78, e), lerp(3, -28, e))
    return pose


# ---------------------------------------------------------------- back
def lat_pulldown(p):
    e = _e(p)
    pose = _seated(-8, 0.3 + 0.7 * e)
    sx, sy = _shoulder(pose)
    return _reach(pose, (sx + lerp(0.10, 0.20, e), sy + lerp(0.53, 0.06, e)), (-0.3, -1.0))


_PULL_BAR = np.array([0.12, 2.12])


def assisted_pullup(p):
    e = _e(p)
    pose = Pose(p=(0.0, lerp(1.07, 1.40, e)), sp1=0, sp2=-4, neck=0, legL=(12, -92, -30, 4),
                legR=(12, -92, -30, -4), effort=0.4 + 0.6 * e)
    return _reach(pose, _PULL_BAR, (0.3, -1.0))


def seated_row(p):
    e = _e(p)
    pose = _seated(lerp(8, -3, e), 0.3 + 0.7 * e)
    lL, lR = _legs(pose.p, np.array([0.66, 0.30]), (0.0, 1.0), foot=60)
    pose.legL, pose.legR = lL, lR
    sx, sy = _shoulder(pose)
    return _reach(pose, (lerp(sx + 0.52, 0.17, e), lerp(sy - 0.12, SEAT_PEL + 0.17, e)), (-1.0, -0.2))


def db_row(p):
    e = _e(p)
    pose = Pose(p=(0.0, 0.93), sp1=78, sp2=78, neck=70, legL=(14, -6, 0, 6), legR=(0, -90, 172, -6),
                effort=0.3 + 0.7 * e, hand_flat=False)
    sx, sy = _shoulder(pose)
    _reach(pose, (sx + 0.02, BENCH_TOP + 0.05), (-1.0, 0.1), arms="R")
    return _reach(pose, (lerp(sx + 0.04, 0.14, e), lerp(sy - 0.54, sy - 0.20, e)), (-1.0, 0.6), arms="L")


# ---------------------------------------------------------------- arms
def _curl(p):
    e = _e(p)
    pose = _standing(0, 0.3 + 0.7 * e)
    a1 = lerp(2, 14, e)
    pose.armL = pose.armR = (a1, lerp(8, 148, e), 7)
    return pose


def pushdown(p):
    e = _e(p)
    pose = _standing(8, 0.3 + 0.7 * e)
    pose.armL = pose.armR = (4, lerp(112, 4, e), 6)
    return pose


def overhead_ext(p):
    e = _e(p)
    pose = _standing(0, 0.3 + 0.7 * e)
    pose.armL = pose.armR = (172, lerp(312, 184, e), 12, -30)
    return pose


def bench_dip(p):
    return tricep_dip(p)


# ---------------------------------------------------------------- legs
def goblet_squat(p):
    e = _e(p)
    pose = squat_pose_from_depth(e)
    pose.effort = 0.3 + 0.7 * e
    J = solve(pose)
    cx, cy = J["chest"][:2]
    _reach(pose, (cx + 0.24, cy - 0.10), (-0.2, -1.0))
    pose.armL = (*pose.armL[:2], 10, -28)
    pose.armR = (*pose.armR[:2], 10, -28)
    return pose


def _upper_back_point(J):
    sp = J["chest"] - J["spine"]
    sp = sp / np.linalg.norm(sp)
    return J["chest"][:2] - sp[:2] * 0.03 + np.array([-sp[1], sp[0]]) * 0.14


def back_squat(p):
    e = _e(p)
    pose = squat_pose_from_depth(e)
    pose.effort = 0.3 + 0.7 * e
    pt = _upper_back_point(solve(pose))
    _reach(pose, pt, (0.0, -1.0))
    pose.armL = (*pose.armL[:2], 18)
    pose.armR = (*pose.armR[:2], 18)
    return pose


def _back_bar(J):
    return _barbell(_upper_back_point(J))


_PRESS_PEL = np.array([0.0, 0.50])
_PRESS_DIR = np.array([math.cos(math.radians(35)), math.sin(math.radians(35))])


def leg_press(p):
    e = _e(p)
    ank = _PRESS_PEL + _PRESS_DIR * lerp(0.86, 0.52, e)
    lL, lR = _legs(_PRESS_PEL, ank, (-0.5, 1.0), foot=118, ab=7)
    pose = Pose(p=tuple(_PRESS_PEL), sp1=-48, sp2=-48, neck=-30, legL=lL, legR=lR, effort=1.0 - 0.6 * e)
    return _reach(pose, (0.02, 0.40), (-1.0, 0.0))


def _press_rig(J):
    a = (J["ankleL"] + J["ankleR"]) / 2
    n = np.array([-_PRESS_DIR[1], _PRESS_DIR[0], 0])
    c = a + _v(_PRESS_DIR[0], _PRESS_DIR[1]) * 0.09
    return [_rod(c - n * 0.20, c + n * 0.26, 0.035, "frame"),
            _rod(_v(-0.45, 1.02), _v(-0.05, 0.38), 0.05, "pad"), _rod(_v(-0.08, 0.38), _v(0.16, 0.38), 0.05, "pad"),
            _rod(_v(0.0, 0.0), _v(0.0, 0.36), 0.035, "frame")]


def leg_extension(p):
    e = _e(p)
    pose = _seated(-8, 0.3 + 0.7 * e)
    a = lerp(-5, 84, e)
    pose.legL, pose.legR = (90, a, a, 6), (90, a, a, -6)
    return _reach(pose, (0.05, SEAT_TOP), (-1.0, 0.0))


def leg_curl(p):
    e = _e(p)
    pose = _seated(-8, 0.3 + 0.7 * e)
    a = lerp(80, -38, e)
    pose.legL, pose.legR = (90, a, a, 6), (90, a, a, -6)
    return _reach(pose, (0.05, SEAT_TOP), (-1.0, 0.0))


def _ankle_pad(J):
    a = (J["ankleL"] + J["ankleR"]) / 2 + _v(0.0, 0.02)
    return [_rod(_v(a[0] + 0.06, a[1] + 0.06, -0.2), _v(a[0] + 0.06, a[1] + 0.06, 0.2), 0.05, "pad")]


def _hinge(p):
    e = _e(p)
    hinge = lerp(0.0, 80.0, e)
    ankle = ankle_flat(0.0)
    pel = np.array([lerp(0.0, -0.22, e), lerp(0.955, 0.885, e)])
    lL, lR = _legs(pel, ankle, (1.0, 0.0), ab=5)
    pose = Pose(p=tuple(pel), sp1=hinge, sp2=hinge, neck=hinge * 0.8, legL=lL, legR=lR, effort=0.3 + 0.7 * e)
    pose.armL = pose.armR = (lerp(10, 2, e), lerp(10, 2, e), 4)
    return pose


def hip_thrust(p):
    e = _e(p)
    chest = np.array([0.0, BENCH_TOP + 0.13])
    h = lerp(0.20, chest[1], e)
    torso = L["spine_low"] + L["spine_up"]
    pel = np.array([math.sqrt(torso * torso - (h - chest[1]) ** 2), h])
    v = chest - pel
    t = math.degrees(math.atan2(v[0], v[1]))
    lL, lR = _legs(pel, ankle_flat(0.98), (0.0, 1.0), ab=8)
    pose = Pose(p=tuple(pel), sp1=t, sp2=t, neck=-50, legL=lL, legR=lR, effort=0.3 + 0.7 * e)
    return _reach(pose, (pel[0] - 0.02, pel[1] + 0.16), (-0.3, -1.0))


def _hip_bar(J):
    return _barbell(J["pelvis"][:2] + np.array([0.0, 0.18]))


def cable_kickback(p):
    e = _e(p)
    pose = Pose(p=(0.0, 0.94), sp1=28, sp2=28, neck=15, legL=(8, -6, 0, 5),
                legR=(lerp(14, -46, e), lerp(-12, -58, e), lerp(0, -25, e), -5), effort=0.3 + 0.7 * e)
    sx, sy = _shoulder(pose)
    return _reach(pose, (0.66, 1.05), (-0.3, -1.0))


def _kick_cable(J):
    a = _v(0.72, 0.14, -0.2)
    return [_rod(_v(0.72, 0.0, -0.2), _v(0.72, 1.15, -0.2), 0.035, "frame"), _rod(a, J["ankleR"], 0.006, "cable")]


def standing_calf(p):
    return calf_raise(p)


def seated_calf(p):
    e = _e(p)
    f = -lerp(0.0, 40.0, e)
    ankle = ankle_for_toe(0.64, f)
    lL, lR = _legs((0.0, SEAT_PEL), ankle, (0.3, 1.0), foot=f, ab=5)
    pose = Pose(p=(0.0, SEAT_PEL), sp1=2, sp2=2, neck=0, legL=lL, legR=lR, effort=0.3 + 0.7 * e)
    k = solve(pose)["kneeL"]
    return _reach(pose, (k[0] - 0.06, k[1] + 0.10), (-0.3, -1.0))


def _knee_pad(J):
    k = J["kneeL"] + _v(-0.05, 0.11)
    return [_rod(_v(k[0], k[1], -0.2), _v(k[0], k[1], 0.2), 0.05, "pad")]


def _shoulder_pads(J):
    out = []
    for t in "LR":
        s = J["shoulder" + t]
        out.append(_rod(s + _v(-0.08, 0.10), s + _v(0.08, 0.10), 0.045, "pad"))
    out.append(("box", -0.08, 0.32, 0.0, 0.03, -0.25, 0.25))
    return out


# ---------------------------------------------------------------- core
def cable_crunch(p):
    e = _e(p)
    knee = np.array([0.0, BODY_R["thigh"]])
    pel = knee + np.array([-0.05, L["thigh"] - 0.005])
    sp1, sp2 = lerp(10, 48, e), lerp(14, 108, e)
    pose = Pose(p=tuple(pel), sp1=sp1, sp2=sp2, neck=sp2 + 8, legL=(6, -92, 172, 6), legR=(6, -92, 172, -6),
                effort=0.3 + 0.7 * e)
    J = solve(pose)
    t = J["neck"][:2] + spine_dir(sp2)[:2] * 0.08 + np.array([0.12, 0.0])
    return _reach(pose, t, (0.4, -1.0))


def hanging_knee_raise(p):
    e = _e(p)
    pose = Pose(p=(lerp(0.0, -0.03, e), 1.10), sp1=lerp(0, -8, e), sp2=lerp(0, -4, e), neck=0,
                legL=(lerp(2, 112, e), lerp(-2, 5, e), lerp(-20, 0, e), 4),
                legR=(lerp(2, 112, e), lerp(-2, 5, e), lerp(-20, 0, e), -4), effort=0.3 + 0.7 * e)
    return _reach(pose, (0.02, 2.13), (0.3, -1.0))


def _high_bar(x, y):
    items = [_rod(_v(x, y, -0.6), _v(x, y, 0.6), 0.02)]
    items += [_rod(_v(x, 0, s * 0.6), _v(x, y, s * 0.6), 0.03, "frame") for s in (-1, 1)]
    return lambda J: items


def pallof_press(p):
    e = _e(p)
    pose = _standing(0, 0.5 + 0.5 * e)
    pose.legL, pose.legR = (6, -6, 0, 12), (6, -6, 0, -12)
    sx, sy = _shoulder(pose)
    _reach(pose, (lerp(sx + 0.20, sx + 0.545, e), sy - 0.14), (-1.0, -0.6))
    pose.armL = (*pose.armL[:2], -18)
    pose.armR = (*pose.armR[:2], -18)
    return pose


# ---------------------------------------------------------------- registry
PHASES = [(0.0, "ph_start"), (0.08, "ph_work"), (0.45, "ph_top"), (0.55, "ph_return")]
PHASES_LOWER = [(0.0, "ph_start"), (0.08, "ph_lower"), (0.45, "ph_bottom"), (0.55, "ph_rise")]

CHEST = ["chest", "triceps", "shoulders"]
SQUAT = ["quads", "glutes", "hamstrings", "lower_back"]
HINGE = ["hamstrings", "glutes", "lower_back"]
BICEPS = ["biceps"]
TRICEPS = ["triceps"]


def _add(id_, fn, muscles, equip, cam=(0.0, 10.0), duration=3.6, phases=PHASES):
    ANIMS[id_] = Anim(fn, duration, muscles, [], [], cam, "pelvis", phases=phases, equip=equip)


_add("bench_press", bench_press, CHEST, _both(_bench(-0.82, 0.14), _hand_bar), (28, 16), phases=PHASES_LOWER)
_add("db_bench", bench_press, CHEST, _both(_bench(-0.82, 0.14), _dumbbells("z")), (28, 16), phases=PHASES_LOWER)
_add("incline_db_press", incline_db_press, CHEST,
     _both([_rod(_v(-0.07, BENCH_TOP - 0.02), _v(-0.55, 0.72), 0.06, "pad")], _bench(-0.2, 0.18), _dumbbells("z")),
     (28, 14), phases=PHASES_LOWER)
_add("machine_chest_press", machine_chest_press, CHEST, _both(_seat(), _short_bar), (25, 12))
_add("cable_fly", cable_fly, ["chest", "shoulders"],
     _both(_cable(_v(-0.35, 1.5, 0.95), "L"), _cable(_v(-0.35, 1.5, -0.95), "R")), (62, 16))
_add("lat_pulldown", lat_pulldown, ["upper_back", "biceps"],
     _both(_seat(False), _cable(_v(0.3, 2.25, 0.0), "LR"), _short_bar))
_add("assisted_pullup", assisted_pullup, ["upper_back", "biceps"],
     _both(_high_bar(0.12, 2.14), lambda J: [("box", -0.55, 0.05, J["ankleL"][1] - 0.14, J["ankleL"][1] - 0.07,
                                               -0.22, 0.22)]), (22, 8))
_add("seated_row", seated_row, ["upper_back", "biceps", "lower_back"],
     _both(_bench(-0.25, 0.3, SEAT_TOP), _cable(_v(1.05, 0.72, 0.0), "L")))
_add("db_row", db_row, ["upper_back", "biceps"], _both(_bench(-0.55, 0.75), _dumbbells("x", "L")), (14, 14))
_add("ohp", ohp, ["shoulders", "triceps"], _dumbbells("z"), (30, 10))
_add("machine_shoulder_press", machine_shoulder_press, ["shoulders", "triceps"], _both(_seat(), _short_bar), (30, 10))
_add("lateral_raise", lateral_raise, ["shoulders"], _dumbbells("x"), (90, 8))
_add("face_pull", face_pull, ["shoulders", "upper_back"], _cable(_v(0.95, 1.55, 0.0)), (38, 18))
_add("db_curl", _curl, BICEPS, _dumbbells("z"), (22, 8))
_add("barbell_curl", _curl, BICEPS, _hand_bar, (22, 8))
_add("hammer_curl", _curl, BICEPS, _dumbbells("x"), (22, 8))
_add("pushdown", pushdown, TRICEPS, _both(_cable(_v(0.45, 2.05, 0.0)), _short_bar))
_add("overhead_ext", overhead_ext, TRICEPS,
     lambda J: _dumbbell((J["handL"] + J["handR"]) / 2, "x"), (18, 10))
ANIMS["bench_dip"] = Anim(bench_dip, 4.0, ["triceps", "shoulders", "chest"], [], [("box", -0.78, -0.30, 0.0, 0.42)],
                          (0, 8), "pelvis", phases=PHASES_LOWER)
_add("goblet_squat", goblet_squat, SQUAT,
     lambda J: _dumbbell((J["handL"] + J["handR"]) / 2 + _v(0.02, -0.02), "x"), (20, 8), phases=PHASES_LOWER)
_add("back_squat", back_squat, SQUAT, _back_bar, (20, 8), phases=PHASES_LOWER)
_add("leg_press", leg_press, ["quads", "glutes", "hamstrings"], _press_rig, phases=PHASES_LOWER)
_add("leg_extension", leg_extension, ["quads"], _both(_seat(), _ankle_pad))
_add("rdl", _hinge, HINGE, _hand_bar, (12, 8), phases=PHASES_LOWER)
_add("db_rdl", _hinge, HINGE, _dumbbells("z"), (12, 8), phases=PHASES_LOWER)
_add("leg_curl", leg_curl, ["hamstrings", "calves"], _both(_seat(), _ankle_pad))
_add("hip_thrust", hip_thrust, ["glutes", "hamstrings"], _both(_bench(-0.42, -0.02), _hip_bar), (18, 14))
_add("cable_kickback", cable_kickback, ["glutes", "hamstrings"], _kick_cable)
_add("standing_calf", standing_calf, ["calves"], _shoulder_pads, (25, 6))
_add("seated_calf", seated_calf, ["calves"], _both(_seat(False), _knee_pad))
_add("cable_crunch", cable_crunch, ["abs", "obliques"], _cable(_v(0.6, 2.05, 0.0)))
_add("hanging_knee_raise", hanging_knee_raise, ["abs", "hip_flexors"], _high_bar(0.02, 2.15), (16, 8))
_add("pallof_press", pallof_press, ["obliques", "abs", "shoulders"], _cable(_v(0.1, 1.2, 1.15), "L"), (50, 24))
