"""Procedural exercise animations built on engines.rig.

Each animation is a function p in [0,1) -> Pose describing one repetition (or one breathing
cycle for holds). They are hand-authored with planted-contact constraints (feet/hands stay put)
and are NOT motion capture and have NOT been biomechanically validated.
"""
import math
from dataclasses import dataclass, field

import numpy as np

from .rig import (Pose, L, BODY_R, ik2, limb_dir, spine_dir, toe_chain, ankle_for_toe, ankle_flat,
                  vec_to_limb_angle, vec_to_spine_angle)

TAU = math.tau


def cyc(p):
    """0 -> 1 -> 0 smooth cycle."""
    return 0.5 - 0.5 * math.cos(TAU * p)


def hold_cyc(p, hold=0.12):
    """Down-and-up with short pauses at both ends."""
    q = (p % 1.0)
    h = hold / 2
    if q < h or q > 1 - h:
        return 0.0
    if abs(q - 0.5) < h:
        return 1.0
    if q < 0.5:
        return smooth((q - h) / (0.5 - 2 * h))
    return smooth(1 - (q - 0.5 - h) / (0.5 - 2 * h))


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def breathe(p, amp=1.0):
    return amp * math.sin(TAU * p)


def _bisect(f, lo, hi, target, n=40):
    """Find x in [lo, hi] with f(x) ~= target for monotonic f."""
    flo = f(lo) - target
    fhi = f(hi) - target
    if flo * fhi > 0:                       # target not bracketed: return the closest end
        return lo if abs(flo) < abs(fhi) else hi
    for _ in range(n):
        mid = (lo + hi) / 2
        fm = f(mid) - target
        if (fm > 0) == (flo > 0):
            lo, flo = mid, fm
        else:
            hi = mid
    return (lo + hi) / 2


# ------------------------------------------------------------------ prone / plank family
def _line_pose(phi, pivot="toe", toe_x=0.0, foot=-65.0):
    """Straight body line rising at angle phi (deg) from a toe or knee pivot on the floor.
    Returns dict with pelvis, torso angle, leg angles and shoulder position."""
    a_leg = phi - 90.0
    a_torso = 90.0 - phi
    if pivot == "toe":
        pel = np.array([toe_x, BODY_R["foot"]]) - toe_chain(a_leg, a_leg, foot)
        legs = (a_leg, a_leg, foot)
    else:  # knee pivot: thigh on the body line, shank flat behind on the floor
        knee = np.array([toe_x, BODY_R["thigh"]])
        pel = knee - limb_dir(a_leg)[:2] * L["thigh"]
        legs = (a_leg, -96.0, -168.0)
    sh = pel + spine_dir(a_torso)[:2] * (L["spine_low"] + L["spine_up"] - 0.05)
    return dict(pel=pel, a_torso=a_torso, legs=legs, shoulder=sh)


def _phi_for_shoulder_y(y, **kw):
    return _bisect(lambda ph: _line_pose(ph, **kw)["shoulder"][1], 1.0, 80.0, y)


def _phi_for_reach(wrist, d, lo, hi, **kw):
    """phi such that |shoulder - wrist| == d (monotonic inside [lo, hi])."""
    return _bisect(lambda ph: float(np.hypot(*(_line_pose(ph, **kw)["shoulder"] - wrist))), lo, hi, d)


def _pushup_pose(sh_y, wrist, pivot, head=-8.0, prefer=(-1.0, 0.25), effort=0.5):
    phi = _phi_for_shoulder_y(sh_y, pivot=pivot)
    lp = _line_pose(phi, pivot=pivot)
    sh = lp["shoulder"]
    _, (a1, a2) = ik2(sh, wrist, L["upper_arm"], L["forearm"], prefer)
    arm = (a1, a2, 0)
    t = lp["a_torso"]
    return Pose(p=tuple(lp["pel"]), sp1=t, sp2=t, neck=t + head, armL=arm, armR=arm,
                legL=(*lp["legs"], 2), legR=(*lp["legs"], -2), effort=effort, hand_flat=True)


def _pushup_wrist(pivot):
    kw = dict(pivot=pivot)
    top_y = 0.035 + L["upper_arm"] + L["forearm"] - 0.004
    phi_top = _phi_for_shoulder_y(top_y, **kw)
    sh = _line_pose(phi_top, **kw)["shoulder"]
    return np.array([sh[0], 0.035]), phi_top, top_y


_WRIST_TOE, _, _TOP_Y_TOE = _pushup_wrist("toe")
_WRIST_KNEE, _, _TOP_Y_KNEE = _pushup_wrist("knee")
def _min_reachable_y(pivot):
    return _line_pose(1.0, pivot=pivot)["shoulder"][1]


_BOTTOM_Y_TOE = _min_reachable_y("toe") + 0.012
_BOTTOM_Y_KNEE = _min_reachable_y("knee") + 0.012


def pushup(p):
    d = hold_cyc(p, 0.1)
    return _pushup_pose(lerp(_TOP_Y_TOE, _BOTTOM_Y_TOE, d), _WRIST_TOE, "toe", effort=0.4 + 0.6 * d)


def knee_pushup(p):
    d = hold_cyc(p, 0.1)
    return _pushup_pose(lerp(_TOP_Y_KNEE, _BOTTOM_Y_KNEE, d), _WRIST_KNEE, "knee", effort=0.4 + 0.6 * d)


_WALL_PHI_TOP, _WALL_PHI_BOT = 72.0, 58.0


def _wall_setup():
    sh = _line_pose(_WALL_PHI_TOP, foot=-5.0)["shoulder"]
    return np.array([sh[0] + L["upper_arm"] + L["forearm"] - 0.004, sh[1] - 0.02])


_WALL_WRIST = _wall_setup()
WALL_X = float(_WALL_WRIST[0] + L["hand"] + 0.03)


def wall_pushup(p):
    d = hold_cyc(p, 0.1)
    phi = lerp(_WALL_PHI_TOP, _WALL_PHI_BOT, d)
    lp = _line_pose(phi, foot=-5.0)
    sh = lp["shoulder"]
    _, (a1, a2) = ik2(sh, _WALL_WRIST, L["upper_arm"], L["forearm"], (-1.0, -0.2))
    t = lp["a_torso"]
    arm = (a1, a2, 0)
    return Pose(p=tuple(lp["pel"]), sp1=t, sp2=t, neck=t - 5, armL=arm, armR=arm,
                legL=(*lp["legs"][:2], -5, 2), legR=(*lp["legs"][:2], -5, -2),
                effort=0.4 + 0.6 * d, hand_flat=False)


def plank(p):
    elbow_y = 0.042
    phi = _bisect(lambda ph: _line_pose(ph)["shoulder"][1], 1.0, 40.0, elbow_y + L["upper_arm"])
    lp = _line_pose(phi)
    sh = lp["shoulder"]
    t = lp["a_torso"] + breathe(p, 0.8)
    arm = (0, 90, 0)
    pel = (lp["pel"][0], lp["pel"][1] + 0.004 * math.sin(TAU * p))
    return Pose(p=pel, sp1=lp["a_torso"], sp2=t, neck=lp["a_torso"] - 6, armL=arm, armR=arm,
                legL=(*lp["legs"], 2), legR=(*lp["legs"], -2), effort=0.75 + 0.25 * math.sin(TAU * p),
                hand_flat=True)


def side_plank(p):
    elbow_y = 0.042
    phi = 2.0
    lp = _line_pose(phi, foot=-5.0)
    t = lp["a_torso"]
    # left side down: upper arm points to the floor after the 90 degree roll, forearm flat on it
    armL = (0, 180, 90, 0)
    armR = (0, 0, 86 + 4 * math.sin(TAU * p))   # top arm up, gentle sway with breathing
    legs = (lp["legs"][0], lp["legs"][1], 0)
    lift = 12 * cyc(p) if False else 0
    return Pose(p=tuple(lp["pel"]), sp1=t, sp2=t, neck=t, armL=armL, armR=armR,
                legL=(*legs, 0), legR=(legs[0], legs[1], 0, 0), roll=90.0, autoground=True,
                anchor=("toeL", 0.0), effort=0.75 + 0.25 * math.sin(TAU * p), hand_flat=False)


def _circle_hit(c1, r1, c2, r2, upper=True):
    d = float(np.hypot(*(c2 - c1)))
    d = min(max(d, abs(r1 - r2) + 1e-6), r1 + r2 - 1e-6)
    a = (r1 * r1 - r2 * r2 + d * d) / (2 * d)
    h = math.sqrt(max(r1 * r1 - a * a, 0.0))
    u = (c2 - c1) / max(float(np.hypot(*(c2 - c1))), 1e-9)
    base = c1 + a * u
    perp = np.array([-u[1], u[0]])
    cands = [base + h * perp, base - h * perp]
    return max(cands, key=lambda q: q[1]) if upper else min(cands, key=lambda q: q[1])


def pike_pushup(p):
    d = hold_cyc(p, 0.1)
    foot = -75.0
    ankle = ankle_for_toe(0.0, foot)
    wrist = np.array([1.02, 0.035])
    sh = np.array([lerp(0.86, 0.97, d), lerp(0.56, 0.27, d)])
    leg_len = L["thigh"] + L["shank"]
    torso = L["spine_low"] + L["spine_up"] - 0.05
    pel = _circle_hit(ankle, leg_len, sh, torso, upper=True)
    t = vec_to_spine_angle(*(sh - pel))
    th = vec_to_limb_angle(*(ankle - pel))
    _, (a1, a2) = ik2(sh, wrist, L["upper_arm"], L["forearm"], (-1.0, 0.2))
    arm = (a1, a2, 0)
    return Pose(p=tuple(pel), sp1=t, sp2=t, neck=t + 12, armL=arm, armR=arm,
                legL=(th, th, foot, 2), legR=(th, th, foot, -2), effort=0.4 + 0.6 * d, hand_flat=True)


def mountain_climber(p):
    wrist, phi, _ = _pushup_wrist("toe")
    lp = _line_pose(phi)
    sh = lp["shoulder"]
    _, (a1, a2) = ik2(sh, wrist, L["upper_arm"], L["forearm"], (-1.0, 0.2))
    t = lp["a_torso"]
    pel = lp["pel"]
    back_ankle = pel + limb_dir(lp["legs"][0])[:2] * (L["thigh"] + L["shank"])
    fwd_ankle = np.array([pel[0] + 0.26, pel[1] - 0.28])
    legs = []
    for ph in (p, p + 0.5):
        s = cyc(ph)
        tgt = back_ankle + (fwd_ankle - back_ankle) * s + np.array([0, 0.10 * math.sin(math.pi * s)])
        _, (b1, b2) = ik2(pel, tgt, L["thigh"], L["shank"], (0.2, 1.0))
        f = lerp(lp["legs"][2], -20.0, s)
        legs.append((b1, b2, f, 2))
    arm = (a1, a2, 0)
    return Pose(p=tuple(pel), sp1=t, sp2=t, neck=t - 6, armL=arm, armR=arm,
                legL=legs[0], legR=(*legs[1][:3], -2), effort=0.6 + 0.4 * math.sin(TAU * p * 2) ** 2,
                hand_flat=True)


# ------------------------------------------------------------------ standing / legs
def squat(p):
    d = hold_cyc(p, 0.1)
    a_th = lerp(4.0, 88.0, d)
    a_sh = -lerp(3.0, 36.0, d)
    ankle = ankle_flat(0.0)
    knee = ankle + np.array([-L["shank"] * math.sin(math.radians(a_sh)),
                             L["shank"] * math.cos(math.radians(a_sh))])
    pel = knee - np.array([L["thigh"] * math.sin(math.radians(a_th)), -L["thigh"] * math.cos(math.radians(a_th))])
    lean = lerp(2.0, 42.0, d)
    arm = (lerp(10.0, 88.0, d), lerp(10.0, 88.0, d), 6)
    return Pose(p=tuple(pel), sp1=lean * 0.9, sp2=lean, neck=lean * 0.5, armL=arm, armR=arm,
                legL=(a_th, a_sh, 0, 4), legR=(a_th, a_sh, 0, -4), effort=0.3 + 0.7 * d)



def squat_pose_from_depth(d):
    a_th = lerp(4.0, 88.0, d)
    a_sh = -lerp(3.0, 36.0, d)
    ankle = ankle_flat(0.0)
    knee = ankle + np.array([-L["shank"] * math.sin(math.radians(a_sh)),
                             L["shank"] * math.cos(math.radians(a_sh))])
    pel = knee - np.array([L["thigh"] * math.sin(math.radians(a_th)), -L["thigh"] * math.cos(math.radians(a_th))])
    lean = lerp(2.0, 42.0, d)
    arm = (lerp(10.0, 88.0, d), lerp(10.0, 88.0, d), 6)
    return Pose(p=tuple(pel), sp1=lean * 0.9, sp2=lean, neck=lean * 0.5, armL=arm, armR=arm,
                legL=(a_th, a_sh, 0, 4), legR=(a_th, a_sh, 0, -4))


def lunge(p):
    d = hold_cyc(p, 0.12)
    f_rear = -50.0
    front_ank = ankle_flat(0.0)
    rear_ank = ankle_for_toe(-0.78, f_rear)
    py = lerp(0.84, 0.54, d)
    pel = np.array([-0.40, py])
    _, (f1, f2) = ik2(pel, front_ank, L["thigh"], L["shank"], (1.0, 0.0))
    _, (r1, r2) = ik2(pel, rear_ank, L["thigh"], L["shank"], (1.0, -0.2))
    arm = (lerp(5, 20, d), lerp(15, 80, d), 8)
    return Pose(p=tuple(pel), sp1=3, sp2=3, neck=0, armL=arm, armR=arm,
                legL=(f1, f2, 0, 3), legR=(r1, r2, f_rear, -3), effort=0.3 + 0.7 * d)


def wall_sit(p):
    ankle = ankle_flat(0.0)
    knee = ankle + np.array([0.0, L["shank"]])
    pel = knee - np.array([L["thigh"], 0.0])
    arm = (0, 0, 10)
    return Pose(p=tuple(pel), sp1=0, sp2=1.2 * math.sin(TAU * p), neck=0, armL=arm, armR=arm,
                legL=(90, 0, 0, 4), legR=(90, 0, 0, -4), effort=0.7 + 0.3 * math.sin(TAU * p))


def wall_sit_wall_x():
    return -0.45 - 0.16


def calf_raise(p):
    d = hold_cyc(p, 0.14)
    f = -lerp(0.0, 55.0, d)
    arm = (0, 0, 10)
    return Pose(p=(0.0, 0.96), sp1=0, sp2=0, neck=0, armL=arm, armR=arm,
                legL=(0, 0, f, 4), legR=(0, 0, f, -4), autoground=True, anchor=("toeL", 0.12),
                effort=0.3 + 0.7 * d)


def jumping_jack(p):
    d = cyc(p * 1.0)
    apart = d
    arm_a = lerp(0, 170, apart)
    arm_ab = lerp(10, 80, apart)
    leg_ab = lerp(3, 22, apart)
    lift = 0.05 * math.sin(math.pi * min(1.0, apart * 1.0)) * 0
    arm = (arm_a, arm_a, arm_ab)
    return Pose(p=(0.0, 0.96 - 0.012 * apart), sp1=0, sp2=0, neck=0, armL=arm, armR=arm,
                legL=(0, 0, 0, leg_ab), legR=(0, 0, 0, leg_ab), lift=0.0, effort=0.3 + 0.7 * apart,
                autoground=True)


# ------------------------------------------------------------------ supine / floor
def _supine_feet(pel_x=0.0, foot_x=0.62):
    return ankle_flat(foot_x)


def situp(p):
    e = hold_cyc(p, 0.1)
    pel = np.array([0.0, 0.135])
    ank = ankle_flat(0.62)
    _, (t1, t2) = ik2(pel, ank, L["thigh"], L["shank"], (0.0, 1.0))
    lag = smooth(e * 1.15)
    sp2 = lerp(-90.0, 12.0, e)
    sp1 = lerp(-90.0, -10.0, smooth(e * 1.1 - 0.1))
    arm = (90, 90, 8)
    return Pose(p=tuple(pel), sp1=sp1, sp2=sp2, neck=sp2 + lerp(0, 6, e), armL=arm, armR=arm,
                legL=(t1, t2, 0, 6), legR=(t1, t2, 0, -6), effort=0.3 + 0.7 * e)


def crunch(p):
    e = hold_cyc(p, 0.14)
    pel = np.array([0.0, 0.135])
    ank = ankle_flat(0.60)
    _, (t1, t2) = ik2(pel, ank, L["thigh"], L["shank"], (0.0, 1.0))
    sp1 = lerp(-90.0, -78.0, e)
    sp2 = lerp(-90.0, -52.0, e)
    a1 = 180 - sp2
    arm = (a1 - 10, a1 - 150, 62, -40)
    return Pose(p=tuple(pel), sp1=sp1, sp2=sp2, neck=sp2 + lerp(0, 8, e), armL=arm, armR=arm,
                legL=(t1, t2, 0, 6), legR=(t1, t2, 0, -6), effort=0.3 + 0.7 * e)


def bicycle_crunch(p):
    pel = np.array([0.0, 0.135])
    s = math.sin(TAU * p)           # -1: right elbow to left knee, +1: other way
    c = math.cos(TAU * p)
    sp2 = -52.0
    legs = []
    for ph in (p, p + 0.5):
        q = math.sin(TAU * ph)
        # extended leg (q=-1) vs knee pulled to chest (q=+1)
        t1 = lerp(100.0, 140.0, (q + 1) / 2)
        t2 = lerp(95.0, 20.0, (q + 1) / 2)
        legs.append((t1, t2, 10, 6))
    a1 = 180 - sp2
    armL = (a1 - 10, a1 - 150, 62, -40)
    return Pose(p=tuple(pel), sp1=-80 + 2 * s, sp2=sp2 + 4 * c, neck=sp2 + 6, armL=armL, armR=armL,
                legL=legs[0], legR=(*legs[1][:3], -6), effort=0.6 + 0.4 * abs(s))


def glute_bridge(p):
    e = hold_cyc(p, 0.2)
    chest = np.array([0.0, 0.135])
    h = lerp(0.135, 0.55, e)
    dx = math.sqrt(max(L["spine_low"] + L["spine_up"] - 0.0, 0.1) ** 2 - (h - chest[1]) ** 2)
    pel = np.array([chest[0] + dx, h])
    v = chest - pel
    t = vec_to_spine_angle(*(v / np.hypot(*v)))
    ank = ankle_flat(1.05)
    _, (t1, t2) = ik2(pel, ank, L["thigh"], L["shank"], (0.0, 1.0))
    arm = (84, 86, 14)
    return Pose(p=tuple(pel), sp1=t, sp2=t, neck=-90, armL=arm, armR=arm,
                legL=(t1, t2, 0, 6), legR=(t1, t2, 0, -6), effort=0.3 + 0.7 * e)


def leg_raise(p):
    e = hold_cyc(p, 0.12)
    a = lerp(94.0, 172.0, e)
    arm = (90, 90, 14)
    return Pose(p=(0.0, 0.135), sp1=-90, sp2=-90, neck=-90, armL=arm, armR=arm,
                legL=(a, a, a, 3), legR=(a, a, a, -3), effort=0.3 + 0.7 * e)


def hollow_hold(p):
    pel = np.array([0.0, 0.135])
    br = breathe(p, 1.0)
    arm = (-82, -82, 5)
    return Pose(p=tuple(pel), sp1=-90, sp2=-72 + br, neck=-70, armL=arm, armR=arm,
                legL=(102, 102, 102, 2), legR=(102, 102, 102, -2), effort=0.8 + 0.2 * math.sin(TAU * p))




def tricep_dip(p):
    d = hold_cyc(p, 0.1)
    bench_h = 0.42
    wrist = np.array([-0.34, bench_h + 0.035])
    top_y = wrist[1] + 0.52
    bot_y = wrist[1] + 0.26
    sh_y = lerp(top_y, bot_y, d)
    sh_x = wrist[0] + math.sqrt(max(0.0, 0.0)) + lerp(0.20, 0.27, d)
    sh = np.array([sh_x, sh_y])
    torso = spine_dir(-6.0)[:2] * (L["spine_low"] + L["spine_up"] - 0.05)
    pel = sh - torso
    ank = np.array([pel[0] + 0.66, L["ankle_h"]])
    _, (t1, t2) = ik2(pel, ank, L["thigh"], L["shank"], (0.2, 1.0))
    _, (a1, a2) = ik2(sh, wrist, L["upper_arm"], L["forearm"], (-1.0, -0.4))
    arm = (a1, a2, 0)
    return Pose(p=tuple(pel), sp1=-6, sp2=-6, neck=0, armL=arm, armR=arm,
                legL=(t1, t2, 5, 4), legR=(t1, t2, 5, -4), effort=0.4 + 0.6 * d, hand_flat=False)


def forward_fold(p):
    """Standing hamstring stretch: hinge at the hips with a long spine, slight knee softness."""
    d = smooth(math.sin(math.pi * p) ** 1.0)
    d = hold_cyc(p, 0.3)
    hinge = lerp(0.0, 88.0, d)
    ankle = ankle_flat(0.0)
    knee = ankle + np.array([0.0, L["shank"] * 0.995])
    pel = knee + np.array([0.0, L["thigh"] * 0.995]) + np.array([-0.06 * d, 0.0])
    a_arm = 180 - lerp(0.0, 0.0, d)
    arm_a = lerp(8.0, 14.0, d)
    return Pose(p=tuple(pel), sp1=hinge, sp2=hinge + lerp(0, 4, d), neck=hinge + lerp(0, 10, d),
                armL=(arm_a, arm_a, 4), armR=(arm_a, arm_a, 4),
                legL=(2, 0, 0, 3), legR=(2, 0, 0, -3), autoground=True, anchor=("ankleL", 0.0),
                effort=0.3 + 0.5 * d)



def hip_flexor_stretch(p):
    """Half-kneeling lunge: rear knee on the floor, hips pushed forward."""
    d = hold_cyc(p, 0.3)
    front_ank = ankle_flat(0.0)
    rear_knee = np.array([-0.62, 0.055])
    pel_x = lerp(-0.34, -0.20, d)
    pel_y = lerp(0.88, 0.82, d)
    pel = np.array([pel_x, pel_y])
    _, (f1, f2) = ik2(pel, front_ank, L["thigh"], L["shank"], (1.0, 0.0))
    _, (r1, r2) = ik2(pel, rear_knee, L["thigh"] * 0.5, L["thigh"] * 0.5 + 0.001, (-0.3, -1.0))
    r_th = vec_to_limb_angle(*(rear_knee - pel))
    return Pose(p=tuple(pel), sp1=-4, sp2=-4, neck=0,
                armL=(170, 170, 5), armR=(170, 170, 5),
                legL=(f1, f2, 0, 3), legR=(r_th, -96, -30, -3), effort=0.3 + 0.3 * d)



def jump_squat(p):
    lift = 0.0
    if p < 0.35:
        d = smooth(p / 0.35)
    elif p < 0.45:
        d = 1 - smooth((p - 0.35) / 0.10)
    elif p < 0.75:
        d = 0.0
        q = (p - 0.45) / 0.30
        lift = 0.30 * 4 * q * (1 - q)
    elif p < 0.90:
        d = 0.6 * smooth((p - 0.75) / 0.15)
    else:
        d = 0.6 * (1 - smooth((p - 0.90) / 0.10))
    pose = squat_pose_from_depth(d)
    if lift > 0:
        f = -38.0 * smooth(lift / 0.12)
        pose.legL = (0, 0, f, 4)
        pose.legR = (0, 0, f, -4)
        a = 40.0 + 130.0 * (lift / 0.30)
        pose.armL = pose.armR = (a, a, 8)
        pose.lift = lift
    pose.effort = 0.35 + 0.65 * max(d, 1.0 if lift > 0 else 0.0)
    return pose


def superman(p):
    e = hold_cyc(p, 0.25)
    pel = np.array([0.0, 0.135])
    arm = (lerp(92.0, 114.0, e), lerp(92.0, 114.0, e), 6)
    leg = lerp(-92.0, -108.0, e)
    return Pose(p=tuple(pel), sp1=88, sp2=lerp(88.0, 70.0, e), neck=lerp(86.0, 72.0, e), armL=arm, armR=arm,
                legL=(leg, leg, 172, 3), legR=(leg, leg, 172, -3), effort=0.3 + 0.7 * e)


def _quad_base(sp_deg=80.0):
    """Hands-and-knees base: thighs vertical over the knees, hands on the floor under the shoulders."""
    knee = np.array([0.0, BODY_R["thigh"]])
    pel = knee + np.array([0.0, L["thigh"]])
    sh = pel + spine_dir(sp_deg)[:2] * (L["spine_low"] + L["spine_up"] - 0.05)
    return pel, sh


def _quad_pose(sp1, sp2, neck, wrist, legs, arms_free=None, effort=0.4, pel=None):
    pel0, _ = _quad_base()
    pel = pel0 if pel is None else pel
    sh = pel + spine_dir(sp1)[:2] * L["spine_low"] + spine_dir(sp2)[:2] * (L["spine_up"] - 0.05)
    arms = []
    for side in range(2):
        if arms_free and arms_free[side] is not None:
            arms.append(arms_free[side])
        else:
            _, (a1, a2) = ik2(sh, wrist, L["upper_arm"], L["forearm"], (-1.0, 0.1))
            arms.append((a1, a2, 0))
    return Pose(p=tuple(pel), sp1=sp1, sp2=sp2, neck=neck, armL=arms[0], armR=arms[1],
                legL=legs[0], legR=legs[1], effort=effort, hand_flat=True)


_QUAD_WRIST = np.array([_quad_base()[1][0], 0.035])
_SUPPORT_LEG = (0.0, -93.0, 172.0)


def bird_dog(p):
    first = p < 0.5
    e = hold_cyc((p % 0.5) * 2, 0.22)
    ext_arm = (lerp(5.0, 92.0, e), lerp(5.0, 92.0, e), 0)
    ext_leg = (lerp(0.0, -90.0, e), lerp(-93.0, -90.0, e), 172.0)
    sup_leg = _SUPPORT_LEG
    # right arm + left leg first, then the other pair
    if first:
        arms_free = (None, ext_arm)
        legs = ((*ext_leg, 3), (*sup_leg, -3))
    else:
        arms_free = (ext_arm, None)
        legs = ((*sup_leg, 3), (*ext_leg, -3))
    return _quad_pose(80.0, 80.0, 74.0, _QUAD_WRIST, legs, arms_free, effort=0.4 + 0.6 * e)


def cat_cow(p):
    s = math.sin(TAU * p)           # +1 = cow (belly drops, head up), -1 = cat (back rounds, head down)
    sp1 = 80.0 + 24.0 * s
    sp2 = 80.0 - 34.0 * s
    neck = 78.0 + 40.0 * s
    legs = ((*_SUPPORT_LEG[:2], _SUPPORT_LEG[2], 3), (*_SUPPORT_LEG[:2], _SUPPORT_LEG[2], -3))
    return _quad_pose(sp1, sp2, neck, _QUAD_WRIST, legs, effort=0.3 + 0.2 * abs(s))


# ------------------------------------------------------------------ registry
@dataclass
class Anim:
    fn: callable
    duration: float                   # seconds per cycle at 1x speed
    muscles: list                     # muscle keys, primary first
    guides: list = field(default_factory=list)   # (kind, joint_a, joint_b, label_key)
    props: list = field(default_factory=list)
    cam: tuple = (0.0, 12.0)          # default (azimuth, elevation)
    center: str = "pelvis"
    hold: bool = False
    phases: list = field(default_factory=list)   # (start_fraction, label_key)
    equip: callable = None             # joints -> equipment items (gym demonstrations)


def _wall_prop():
    return [("wall", WALL_X)]


ANIMS = {
    "wall_pushup": Anim(wall_pushup, 4.0, ["chest", "triceps", "shoulders", "abs"],
                        [("line", "head", "ankleL", "g_straight_line")], _wall_prop(), (20, 8), "chest",
                        phases=[(0.0, "ph_start"), (0.15, "ph_lower"), (0.5, "ph_push"), (0.9, "ph_reset")]),
    "knee_pushup": Anim(knee_pushup, 4.0, ["chest", "triceps", "shoulders", "abs"],
                        [("line", "neck", "kneeL", "g_straight_line")], [], (0, 10), "chest",
                        phases=[(0.0, "ph_start"), (0.15, "ph_lower"), (0.5, "ph_push"), (0.9, "ph_reset")]),
    "pushup": Anim(pushup, 4.0, ["chest", "triceps", "shoulders", "abs"],
                   [("line", "head", "toeL", "g_straight_line")], [], (0, 10), "chest",
                   phases=[(0.0, "ph_start"), (0.15, "ph_lower"), (0.5, "ph_push"), (0.9, "ph_reset")]),
    "pike_pushup": Anim(pike_pushup, 4.5, ["shoulders", "triceps", "upper_back", "chest"],
                        [], [], (0, 10), "chest",
                        phases=[(0.0, "ph_start"), (0.15, "ph_lower"), (0.5, "ph_push"), (0.9, "ph_reset")]),
    "situp": Anim(situp, 4.5, ["abs", "hip_flexors", "obliques"],
                  [("line", "head", "chest", "g_neck_neutral")], [], (0, 14), "spine",
                  phases=[(0.0, "ph_start"), (0.1, "ph_curl_up"), (0.5, "ph_top"), (0.55, "ph_lower")]),
    "crunch": Anim(crunch, 3.5, ["abs", "obliques"], [], [], (0, 14), "spine",
                   phases=[(0.0, "ph_start"), (0.1, "ph_curl_up"), (0.5, "ph_top"), (0.55, "ph_lower")]),
    "bicycle_crunch": Anim(bicycle_crunch, 3.2, ["obliques", "abs", "hip_flexors"], [], [], (0, 14), "spine"),
    "plank": Anim(plank, 4.0, ["abs", "shoulders", "glutes", "lower_back"],
                  [("line", "head", "toeL", "g_straight_line")], [], (0, 10), "spine", hold=True,
                  phases=[(0.0, "ph_hold")]),
    "side_plank": Anim(side_plank, 4.0, ["obliques", "shoulders", "glutes", "abs"],
                       [("line", "head", "toeL", "g_straight_line")], [], (0, 14), "spine", hold=True,
                       phases=[(0.0, "ph_hold")]),
    "squat": Anim(squat, 4.0, ["quads", "glutes", "hamstrings", "lower_back"],
                  [("vline", "toeL", "kneeL", "g_knee_toe")], [], (0, 8), "pelvis",
                  phases=[(0.0, "ph_start"), (0.1, "ph_lower"), (0.45, "ph_bottom"), (0.55, "ph_rise")]),
    "jump_squat": Anim(jump_squat, 2.4, ["quads", "glutes", "calves", "hamstrings"], [], [], (0, 8), "pelvis"),
    "lunge": Anim(lunge, 4.2, ["quads", "glutes", "hamstrings", "calves"],
                  [("vline", "toeL", "kneeL", "g_knee_toe")], [], (0, 8), "pelvis",
                  phases=[(0.0, "ph_start"), (0.1, "ph_lower"), (0.45, "ph_bottom"), (0.55, "ph_rise")]),
    "glute_bridge": Anim(glute_bridge, 4.0, ["glutes", "hamstrings", "lower_back", "abs"],
                         [("line", "kneeL", "shoulderL", "g_straight_line")], [], (0, 10), "pelvis",
                         phases=[(0.0, "ph_start"), (0.1, "ph_lift"), (0.45, "ph_top"), (0.55, "ph_lower")]),
    "wall_sit": Anim(wall_sit, 4.0, ["quads", "glutes", "calves"], [("vline", "toeL", "kneeL", "g_knee_toe")],
                     [("wall", wall_sit_wall_x())], (25, 8), "pelvis", hold=True, phases=[(0.0, "ph_hold")]),
    "mountain_climber": Anim(mountain_climber, 1.6, ["abs", "hip_flexors", "shoulders", "quads"],
                             [("line", "head", "toeR", "g_straight_line")], [], (0, 10), "pelvis"),
    "calf_raise": Anim(calf_raise, 3.2, ["calves"], [], [], (30, 6), "pelvis",
                       phases=[(0.0, "ph_start"), (0.15, "ph_rise"), (0.45, "ph_top"), (0.6, "ph_lower")]),
    "leg_raise": Anim(leg_raise, 4.0, ["abs", "hip_flexors", "quads"], [], [], (0, 12), "pelvis",
                      phases=[(0.0, "ph_start"), (0.15, "ph_lift"), (0.5, "ph_top"), (0.6, "ph_lower")]),
    "hollow_hold": Anim(hollow_hold, 4.0, ["abs", "hip_flexors", "quads"], [], [], (0, 12), "spine", hold=True,
                        phases=[(0.0, "ph_hold")]),
    "superman": Anim(superman, 4.0, ["lower_back", "glutes", "upper_back", "hamstrings"], [], [], (0, 10),
                     "spine", phases=[(0.0, "ph_start"), (0.2, "ph_lift"), (0.5, "ph_top"), (0.7, "ph_lower")]),
    "bird_dog": Anim(bird_dog, 6.0, ["lower_back", "glutes", "abs", "shoulders"], [], [], (0, 10), "spine"),
    "jumping_jack": Anim(jumping_jack, 1.4, ["shoulders", "calves", "quads", "glutes"], [], [], (90, 6), "pelvis"),
    "tricep_dip": Anim(tricep_dip, 4.0, ["triceps", "shoulders", "chest"], [],
                       [("box", -0.78, -0.30, 0.0, 0.42)], (0, 8), "pelvis",
                       phases=[(0.0, "ph_start"), (0.15, "ph_lower"), (0.5, "ph_push"), (0.9, "ph_reset")]),
    "forward_fold": Anim(forward_fold, 8.0, ["hamstrings", "lower_back", "calves"], [], [], (0, 8), "pelvis",
                         hold=True, phases=[(0.0, "ph_start"), (0.25, "ph_hold")]),
    "cat_cow": Anim(cat_cow, 6.0, ["lower_back", "upper_back", "abs"], [], [], (0, 10), "spine"),
    "hip_flexor_stretch": Anim(hip_flexor_stretch, 8.0, ["hip_flexors", "quads", "glutes"], [], [], (0, 8),
                               "pelvis", hold=True, phases=[(0.0, "ph_start"), (0.25, "ph_hold")]),
}


def pose_at(anim_id, p):
    return ANIMS[anim_id].fn(p % 1.0)
