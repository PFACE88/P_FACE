"""Renderer-independent 3D scene: camera, projection and a depth-sorted draw list.

Both the Qt widget (ui/widgets/viewer_widget.py) and the PIL renderer (viewer3d/pil_render.py,
used by the tests and for GIF export) consume the primitives produced here, so what the tests
look at is the same geometry the app draws.
"""
import math
from dataclasses import dataclass

import numpy as np

from engines.rig import bones, solve, _roll, L, BODY_R
from engines.animations import ANIMS
from . import human

COL = dict(
    bg_top=(13, 17, 38), bg_bot=(22, 27, 52),
    floor=(70, 82, 140), floor_major=(110, 90, 210),
    body=(150, 165, 205), body_dark=(86, 98, 140), body_light=(205, 215, 240),
    primary=(168, 85, 247), secondary=(56, 189, 248),
    guide_ok=(52, 211, 153), prop=(120, 130, 175), joint=(238, 242, 255),
)

EQUIP = dict(steel=((205, 214, 236), 0.95), plate=((99, 102, 160), 0.62), frame=((92, 102, 150), 0.80),
             pad=((76, 84, 130), 0.90), cable=((160, 172, 210), 0.80))

# muscle -> list of (joint_a, joint_b, t0, t1, region, size) ; region: ant | post | latL | latR | all
_TORSO = ("pelvis", "spine", "chest")
MUSCLES = {
    "chest": [("spine", "chest", 0.30, 1.0, "ant", 0.95)],
    "abs": [("pelvis", "spine", 0.0, 1.0, "ant", 0.9), ("spine", "chest", 0.0, 0.35, "ant", 0.9)],
    "obliques": [("pelvis", "spine", 0.1, 1.0, "latL", 0.7), ("pelvis", "spine", 0.1, 1.0, "latR", 0.7)],
    "lower_back": [("pelvis", "spine", 0.0, 1.0, "post", 0.9)],
    "upper_back": [("spine", "chest", 0.15, 1.0, "post", 0.95)],
    "glutes": [("pelvis", "pelvis", 0.0, 1.0, "post", 1.15)],
    "shoulders": [("shoulderL", "shoulderL", 0, 1, "all", 1.5), ("shoulderR", "shoulderR", 0, 1, "all", 1.5)],
    "triceps": [("shoulderL", "elbowL", 0.15, 0.95, "post", 0.9), ("shoulderR", "elbowR", 0.15, 0.95, "post", 0.9)],
    "biceps": [("shoulderL", "elbowL", 0.15, 0.95, "ant", 0.9), ("shoulderR", "elbowR", 0.15, 0.95, "ant", 0.9)],
    "quads": [("hipL", "kneeL", 0.12, 0.98, "ant", 0.95), ("hipR", "kneeR", 0.12, 0.98, "ant", 0.95)],
    "hamstrings": [("hipL", "kneeL", 0.12, 0.98, "post", 0.95), ("hipR", "kneeR", 0.12, 0.98, "post", 0.95)],
    "calves": [("kneeL", "ankleL", 0.08, 0.85, "post", 1.0), ("kneeR", "ankleR", 0.08, 0.85, "post", 1.0)],
    "hip_flexors": [("hipL", "kneeL", 0.0, 0.40, "ant", 1.0), ("hipR", "kneeR", 0.0, 0.40, "ant", 1.0)],
}
_TORSO_BONES = {"pelvis", "spine"}


@dataclass
class Camera:
    az: float = 0.0
    el: float = 12.0
    dist: float = 4.2
    target: tuple = (0.0, 0.6, 0.0)
    fov_px: float = 1.0      # focal length as a fraction of the viewport height

    def basis(self):
        az, el = math.radians(self.az), math.radians(self.el)
        t = np.array(self.target, float)
        pos = t + self.dist * np.array([math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)])
        f = t - pos
        f /= np.linalg.norm(f)
        r = np.cross(f, np.array([0, 1.0, 0]))
        r /= np.linalg.norm(r)
        u = np.cross(r, f)
        return pos, f, r, u

    def project(self, P, w, h, basis=None):
        pos, f, r, u = basis or self.basis()
        v = np.asarray(P, float) - pos
        z = max(float(v @ f), 0.05)
        focal = self.fov_px * h
        return (w / 2 + focal * float(v @ r) / z, h / 2 - focal * float(v @ u) / z, z, focal / z)


def anim_bounds(anim_id, samples=24):
    """Centre and size of the figure over a whole cycle, for a steady camera."""
    a = ANIMS[anim_id]
    pts = []
    for i in range(samples):
        J = solve(a.fn(i / samples))
        pts.extend(J.values())
        for it in (a.equip(J) if a.equip else []):
            if it[0] == "rod" and it[4] != "cable":
                pts.extend([it[1], it[2]])
            elif it[0] == "box":
                pts.extend([np.array([it[1], it[3], 0.0]), np.array([it[2], it[4], 0.0])])
    pts = np.array(pts)
    lo, hi = pts.min(0), pts.max(0)
    return (lo + hi) / 2, float(np.linalg.norm(hi - lo)), (hi - lo)


def default_camera(anim_id, aspect=1.5):
    a = ANIMS[anim_id]
    c, size, ext = anim_bounds(anim_id)
    horiz = math.hypot(ext[0], ext[2] * 0.6)
    dist = max(1.9, 1.45 * ext[1] + 0.45, 1.1 * horiz / aspect + 0.35)
    return Camera(az=a.cam[0], el=a.cam[1], dist=dist, target=tuple(c))


def _normal(pose_roll, ja, jb, region, J, torso):
    d = (J[jb] - J[ja])[:2]
    n_len = np.hypot(*d)
    if n_len < 1e-6:
        # degenerate segment (e.g. pelvis point): use the spine direction instead
        d = (J["spine"] - J["pelvis"])[:2]
        torso = True
        n_len = np.hypot(*d) or 1.0
    d = d / n_len
    # un-roll so sagittal normal maths stays valid, then roll the result back
    n = np.array([d[1], -d[0], 0.0]) if torso else np.array([-d[1], d[0], 0.0])
    if pose_roll:
        n = _roll(n, pose_roll, np.zeros(3))
    lat = np.array([0, 0, 1.0])
    if pose_roll:
        lat = _roll(lat, pose_roll, np.zeros(3))
    if region == "ant":
        return n
    if region == "post":
        return -n
    if region == "latL":
        return lat
    if region == "latR":
        return -lat
    return np.zeros(3)


def _guides(anim, J, proj, labels):
    prims = []
    for kind, ja, jb, key in anim.guides:
        if kind == "line":
            a, b = proj(J[ja]), proj(J[jb])
            prims.append(dict(t="line", pts=[a[:2], b[:2]], color=COL["guide_ok"], width=2.0, alpha=0.9,
                              dash=True, depth=0.0))
            prims.append(dict(t="text", pos=((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - 16), text=labels.get(key, key),
                              color=COL["guide_ok"], depth=0.0))
        elif kind == "vline":
            P = J[ja]
            top = np.array([P[0], P[1] + 0.9, P[2]])
            a, b = proj(P), proj(top)
            prims.append(dict(t="line", pts=[a[:2], b[:2]], color=COL["guide_ok"], width=2.0, alpha=0.9,
                              dash=True, depth=0.0))
            prims.append(dict(t="text", pos=(b[0] + 6, b[1]), text=labels.get(key, key),
                              color=COL["guide_ok"], depth=0.0))
    return prims


def _human_layer(anim, pose, J, cam, basis, w, h, sex, show_muscles, pulse):
    """One image primitive holding the skinned human plus equipment, depth tested against each other."""
    fig = human.body(sex)
    items = anim.equip(J) if anim.equip else []
    grip = any(it[0] == "rod" and np.linalg.norm((it[1] + it[2]) / 2 - J["handL"]) < 0.12 for it in items) or any(
        it[0] == "rod" and it[4] == "steel" and np.linalg.norm(np.cross(it[2] - it[1], J["handL"] - it[1]))
        / max(np.linalg.norm(it[2] - it[1]), 1e-9) < 0.1 and it[3] < 0.025 for it in items)
    V = fig.pose(J, pose, grip)
    base = fig.colors
    if show_muscles:
        base = base.copy()
        strength = (0.62 + 0.38 * max(0.0, min(1.0, pose.effort))) * (0.9 + 0.1 * math.sin(pulse * 6.0))
        for rank, m in enumerate(anim.muscles):
            if m in fig.masks:
                k = (fig.masks[m] * strength * (1.0 if rank < 2 else 0.75))[:, None]
                base = base * (1 - k) + np.array(COL["primary"] if rank < 2 else COL["secondary"], float) * k
    pos, fwd, right, up = basis
    verts, tris = [V], [fig.tris]
    colors = [human.shade(V, fig.tris, base, fwd)]
    alphas = [np.full(len(fig.tris), 255, np.uint8)]
    n = len(V)

    def add(v, t, color, alpha=255):
        nonlocal n
        flat = human.shade(v, t, np.tile(np.array(color, float), (len(v), 1)), fwd)
        verts.append(v)
        tris.append(t + n)
        colors.append(flat)
        alphas.append(np.full(len(t), alpha, np.uint8))
        n += len(v)

    if sex == "female" and not pose.roll:
        for v, t in human.ponytail(J):
            add(v, t, human.HAIR)
    for it in items:
        if it[0] == "rod":
            _, A, B, r, kind = it
            add(*human.tube(A, B, r, 6 if kind == "cable" else 14), EQUIP[kind][0])
        else:
            add(*human.box(*it[1:]), COL["prop"])
    for pr in anim.props:
        if pr[0] == "box":
            add(*human.box(pr[1], pr[2], pr[3], pr[4], -0.35, 0.35), COL["prop"])
    P = np.concatenate(verts) - pos
    z = np.maximum(P @ fwd, 0.05)
    focal = cam.fov_px * h
    xy = np.stack([w / 2 + focal * (P @ right) / z, h / 2 - focal * (P @ up) / z], 1)
    img = human.rasterize(xy, z, np.concatenate(colors), np.concatenate(tris), np.concatenate(alphas), int(w), int(h))
    return dict(t="image", rgba=img, depth=0.5)


def build_scene(anim_id, p, cam, w, h, labels=None, show_muscles=True, show_guides=True, show_floor=True,
                pulse=0.0, mistake=0.0, figure="male"):
    """Return a list of draw primitives sorted far-to-near."""
    labels = labels or {}
    anim = ANIMS[anim_id]
    pose = anim.fn(p % 1.0)
    J = solve(pose)
    basis = cam.basis()
    prims = []
    proj = lambda P: cam.project(P, w, h, basis)

    # --- floor grid
    if show_floor:
        for i in range(-6, 9):
            x = i * 0.5
            a, b = proj((x, 0, -1.8)), proj((x, 0, 1.8))
            prims.append(dict(t="line", pts=[a[:2], b[:2]], color=COL["floor_major"] if i % 2 == 0 else COL["floor"],
                              width=1.0, alpha=0.30 if i % 2 == 0 else 0.16, depth=1e6))
        for k in range(-4, 5):
            z = k * 0.45
            a, b = proj((-3.0, 0, z)), proj((4.0, 0, z))
            prims.append(dict(t="line", pts=[a[:2], b[:2]], color=COL["floor"], width=1.0, alpha=0.14, depth=1e6))
        # soft contact shadow
        c = J["pelvis"]
        pts = []
        for k in range(28):
            th = k / 28 * math.tau
            pts.append(proj((c[0] + 0.55 * math.cos(th) * 1.5, 0.0, 0.32 * math.sin(th)))[:2])
        prims.append(dict(t="poly", pts=pts, color=(0, 0, 0), alpha=0.28, depth=1e6 - 1))

    human_figure = figure in ("male", "female")

    # --- props
    for pr in ([p_ for p_ in anim.props if p_[0] == "wall"] if human_figure else anim.props):
        if pr[0] == "wall":
            x = pr[1]
            quad = [proj((x, 0, -1.0)), proj((x, 0, 1.0)), proj((x, 2.3, 1.0)), proj((x, 2.3, -1.0))]
            prims.append(dict(t="poly", pts=[q[:2] for q in quad], color=COL["prop"], alpha=0.16,
                              depth=1e5 + min(q[2] for q in quad), outline=COL["prop"]))
        elif pr[0] == "box":
            _, x0, x1, y0, y1 = pr
            zs = (-0.35, 0.35)
            faces = [
                [(x0, y1, zs[0]), (x1, y1, zs[0]), (x1, y1, zs[1]), (x0, y1, zs[1])],
                [(x0, y0, zs[1]), (x1, y0, zs[1]), (x1, y1, zs[1]), (x0, y1, zs[1])],
                [(x1, y0, zs[0]), (x1, y0, zs[1]), (x1, y1, zs[1]), (x1, y1, zs[0])],
            ]
            for fc in faces:
                q = [proj(v) for v in fc]
                prims.append(dict(t="poly", pts=[v[:2] for v in q], color=COL["prop"], alpha=0.35,
                                  depth=sum(v[2] for v in q) / 4 + 0.2, outline=COL["joint"]))

    if human_figure:
        prims.append(_human_layer(anim, pose, J, cam, basis, w, h, figure, show_muscles, pulse))
        anim_guides = _guides(anim, J, proj, labels) if show_guides else []
        prims.sort(key=lambda q: -q["depth"])
        return prims + anim_guides, J, pose

    # --- gym equipment
    for it in (anim.equip(J) if anim.equip else []):
        if it[0] == "rod":
            _, A, B, r, kind = it
            a, b = proj(A), proj(B)
            col, alpha = EQUIP[kind]
            prims.append(dict(t="capsule", a=a[:2], b=b[:2], ra=r * a[3], rb=r * b[3], color=col, alpha=alpha,
                              flat=True, depth=(a[2] + b[2]) / 2, equip=True))
        else:
            _, x0, x1, y0, y1, z0, z1 = it
            corners = lambda pts: [proj(v) for v in pts]
            for face in ([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)],
                         [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
                         [(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)]):
                q = corners(face)
                prims.append(dict(t="poly", pts=[v[:2] for v in q], color=COL["prop"], alpha=0.40, equip=True,
                                  depth=sum(v[2] for v in q) / 4 + 0.15, outline=COL["joint"]))

    # --- bones
    bone_list = bones()
    effort = max(0.0, min(1.0, pose.effort))
    glow = 0.45 + 0.55 * effort
    for name, ja, jb, r in bone_list:
        a, b = proj(J[ja]), proj(J[jb])
        prims.append(dict(t="capsule", a=a[:2], b=b[:2], ra=r * a[3], rb=r * b[3], color=COL["body"],
                          depth=(a[2] + b[2]) / 2, name=name))
    hd = proj(J["head"])
    prims.append(dict(t="sphere", c=hd[:2], r=L["head_r"] * hd[3], color=COL["body"], depth=hd[2] - 0.05, name="head"))
    # face direction marker so the viewer can tell front from back
    nk = J["neck"]
    face_dir = np.array([math.cos(math.radians(0)), 0, 0])
    fc = proj(J["head"] + np.array([0.075, 0.0, 0.0]) if pose.roll == 0 else J["head"])
    if pose.roll == 0:
        prims.append(dict(t="sphere", c=fc[:2], r=0.028 * fc[3], color=COL["joint"], depth=hd[2] - 0.2, name="nose",
                          alpha=0.55))
    for jn in ("shoulderL", "shoulderR", "elbowL", "elbowR", "kneeL", "kneeR", "ankleL", "ankleR", "hipL", "hipR"):
        q = proj(J[jn])
        rr = 0.05 if "elbow" in jn or "ankle" in jn else 0.062
        prims.append(dict(t="sphere", c=q[:2], r=rr * q[3], color=COL["body_dark"], depth=q[2] - 0.02, name=jn))

    # --- muscle highlights
    if show_muscles:
        for rank, m in enumerate(anim.muscles):
            col = COL["primary"] if rank < 2 else COL["secondary"]
            strength = glow * (1.0 if rank < 2 else 0.7) * (0.85 + 0.15 * math.sin(pulse * 6.0))
            for ja, jb, t0, t1, region, size in MUSCLES.get(m, []):
                torso = ja in _TORSO_BONES
                A, B = J[ja], J[jb]
                n = _normal(pose.roll, ja, jb, region, J, torso)
                base_r = {"pelvis": 0.115, "spine": 0.13, "shoulderL": 0.06, "shoulderR": 0.06}.get(ja, 0.062)
                off = n * base_r * 0.55
                if region == "all":
                    off = np.zeros(3)
                P0 = A + (B - A) * t0 + off
                P1 = A + (B - A) * t1 + off
                a, b = proj(P0), proj(P1)
                rr = base_r * 0.62 * size
                prims.append(dict(t="capsule", a=a[:2], b=b[:2], ra=rr * a[3], rb=rr * b[3], color=col,
                                  alpha=min(0.95, 0.35 + 0.6 * strength), depth=(a[2] + b[2]) / 2 - 0.12, glow=True,
                                  muscle=m))

    if show_guides:
        prims += _guides(anim, J, proj, labels)
    prims.sort(key=lambda q: -q["depth"])
    return prims, J, pose
