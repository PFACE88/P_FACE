"""Realistic human figure: skins the CC0 MakeHuman mesh onto the procedural rig and rasterises it with numpy.

The motion still comes from the hand-authored animations (not motion capture). The figure is always
drawn in athletic clothing.
"""
import math
from functools import lru_cache

import numpy as np

from core.paths import resource_dir

SKIN = (214, 164, 134)
TOP = (52, 66, 112)
SHORTS = (36, 42, 68)
SHOE = (222, 226, 238)
HAIR = (46, 33, 28)
EYE = (60, 48, 44)

# rig joints that bound each skinned segment
BOUNDS = {"pelvis": ("pelvis", "spine"), "low": ("pelvis", "spine"), "up": ("spine", "chest"), "neck": ("chest", "neck"),
          "head": ("neck", "head")}
for _s in "LR":
    BOUNDS.update({f"uarm{_s}": (f"shoulder{_s}", f"elbow{_s}"), f"farm{_s}": (f"elbow{_s}", f"wrist{_s}"),
                   f"hand{_s}": (f"wrist{_s}", f"hand{_s}"), f"thigh{_s}": (f"hip{_s}", f"knee{_s}"),
                   f"shank{_s}": (f"knee{_s}", f"ankle{_s}"), f"foot{_s}": (f"ankle{_s}", f"toe{_s}")})
TORSO = ("pelvis", "low", "up", "neck", "head")


def _rz(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def _rx(a):
    c, s = math.cos(a), math.sin(a)
    return np.array([[1.0, 0, 0], [0, c, -s], [0, s, c]])


def _between(a, b):
    """Smallest rotation taking direction a to direction b."""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b)
    v, c = np.cross(a, b), float(a @ b)
    if c < -0.9999:
        return np.diag([-1.0, -1.0, 1.0])
    k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])
    return np.eye(3) + k + k @ k / (1 + c)


def _hang(d, side):
    """Rotation that carries a hanging limb (pointing down) to direction d, matching rig.limb_dir."""
    ab = math.asin(max(-1.0, min(1.0, side * d[2])))
    a = math.atan2(d[0], -d[1]) if abs(math.cos(ab)) > 1e-3 else 0.0
    return _rz(a) @ _rx(-side * ab)


class Body:
    def __init__(self, data, sex):
        self.segments = [str(s) for s in data["segments"]]
        self.tris = data["tris"].astype(np.int64)
        self.W = data["weights"].astype(np.float64)
        self.V = data[f"verts_{sex}"].astype(np.float64)
        self.J = {str(n): p.astype(np.float64) for n, p in zip(data["joint_names"], data[f"joints_{sex}"])}
        eye = data["eye"]
        self.female = sex == "female"
        self._dress(eye)
        self._muscle_masks()
        self.V_grip = self._fist()
        self.idx = [np.nonzero(self.W[:, i] > 1e-4)[0] for i in range(len(self.segments))]

    def _seg(self, *names):
        return sum(self.W[:, self.segments.index(n)] for n in names)

    def _along(self, a, b):
        d = self.J[b] - self.J[a]
        return (self.V - self.J[a]) @ d / (d @ d)

    def _dress(self, eye):
        V, J, female = self.V, self.J, self.female
        colors = np.tile(np.array(SKIN, float), (len(V), 1))
        torso = self._seg("pelvis", "low", "up")
        top = (torso > 0.5) & (V[:, 1] < J["chest"][1] - 0.01)
        shorts = (V[:, 1] < J["pelvis"][1] + 0.10) & ((self._seg("pelvis") > 0.4) | (torso > 0.5))
        for s in "LR":
            shorts |= (self._seg("thigh" + s) > 0.3) & (self._along("hip" + s, "knee" + s) < 0.55)
        shoes = (self._seg("footL", "footR") > 0.5)
        h = V - J["head"]
        hair = (self._seg("head") > 0.8) & ((h[:, 1] > 0.052 + 0.25 * np.maximum(h[:, 0], 0))
                                             | ((h[:, 0] < -0.005) & (h[:, 1] > -0.045)))
        colors[top] = TOP
        colors[shorts] = SHORTS
        colors[shoes] = SHOE
        colors[hair] = HAIR
        colors[eye] = EYE
        if female:
            long_hair = (self._seg("head", "neck") > 0.7) & (h[:, 0] < -0.015) & (h[:, 1] > -0.085)
            colors[long_hair] = HAIR
        self.colors = colors
        # fabric look: smooth the clothed torso so anatomical detail does not show through
        cloth = (top | shorts) & ~eye
        e = np.concatenate([self.tris[:, [0, 1]], self.tris[:, [1, 2]], self.tris[:, [2, 0]]])
        e = np.concatenate([e, e[:, ::-1]])
        count = np.bincount(e[:, 0], minlength=len(V))[:, None]
        for _ in range(12):
            avg = np.stack([np.bincount(e[:, 0], V[e[:, 1], k], len(V)) for k in range(3)], 1) / np.maximum(count, 1)
            V[cloth] += 0.6 * (avg[cloth] - V[cloth])
        V[cloth] += 0.006 * _normals(V, self.tris)[cloth]

    def _fist(self):
        """Rest mesh with the fingers curled, used while the figure holds a bar or handle."""
        V = self.V.copy()
        for s, side in (("L", 1.0), ("R", -1.0)):
            knuckle = self.J["hand" + s]
            d = knuckle - self.J["wrist" + s]
            d /= np.linalg.norm(d)
            palm = np.array([0.0, 0.0, -side])
            palm -= d * (palm @ d)
            palm /= np.linalg.norm(palm)
            ids = np.nonzero(self._seg("hand" + s) > 0.5)[0]
            rel = self.V[ids] - knuckle
            along = rel @ d
            ids, rel, along = ids[along > 0], rel[along > 0], along[along > 0]
            ang = np.clip(along / 0.055, 0, 1) * math.radians(150)
            off = rel - np.outer(along, d)
            V[ids] = knuckle + off + np.outer(np.cos(ang) * along * 0.75, d) + np.outer(np.sin(ang) * along * 0.75, palm)
        return V

    def _muscle_masks(self):
        V, J = self.V, self.J
        N = _normals(V, self.tris)
        front, back = np.clip(N[:, 0] * 1.6, 0, 1), np.clip(-N[:, 0] * 1.6, 0, 1)
        z = np.abs(V[:, 2])
        low, up, pelvis = self._seg("low"), self._seg("up"), self._seg("pelvis")
        torso = low + up + pelvis
        t_low, t_up = self._along("pelvis", "spine"), self._along("spine", "chest")
        ramp = lambda t, a, b: np.clip((t - a) / 0.08, 0, 1) * np.clip((b - t) / 0.08, 0, 1)
        m = {
            "chest": torso * front * ramp(t_up, 0.25, 0.92) * (z < 0.17),
            "abs": torso * front * ramp(V[:, 1], J["pelvis"][1] + 0.02, J["spine"][1] + 0.09) * (z < 0.085),
            "obliques": torso * ramp(t_low, 0.1, 1.2) * np.clip((z - 0.07) * 30, 0, 1) * (1 - back),
            "lower_back": torso * back * ramp(t_low, 0.1, 1.1) * (z < 0.11),
            "upper_back": torso * back * ramp(t_up, 0.1, 1.0) * (z < 0.19),
        }
        parts = {k: 0 for k in ("glutes", "shoulders", "triceps", "biceps", "quads", "hamstrings", "calves",
                                "hip_flexors")}
        for s in "LR":
            thigh, shank = self._seg("thigh" + s), self._seg("shank" + s)
            uarm = self._seg("uarm" + s)
            th, sh, ua = (self._along("hip" + s, "knee" + s), self._along("knee" + s, "ankle" + s),
                          self._along("shoulder" + s, "elbow" + s))
            parts["glutes"] += (thigh + pelvis / 2) * back * ramp(V[:, 1], J["pelvis"][1] - 0.13, J["pelvis"][1] + 0.08)
            parts["shoulders"] += (uarm + up) * ramp(np.linalg.norm(V - J["shoulder" + s], axis=1), -1, 0.11) * (
                self._seg("uarm" + s, "up") > 0.5)
            parts["triceps"] += uarm * back * ramp(ua, 0.25, 0.95)
            parts["biceps"] += uarm * front * ramp(ua, 0.25, 0.92)
            parts["quads"] += thigh * front * ramp(th, 0.15, 0.95)
            parts["hamstrings"] += thigh * back * ramp(th, 0.22, 0.95)
            parts["calves"] += shank * back * ramp(sh, 0.05, 0.65)
            parts["hip_flexors"] += (thigh + pelvis / 2) * front * ramp(th, -0.15, 0.3) * (z < 0.16)
        m.update(parts)
        self.masks = {k: np.clip(v, 0, 1) for k, v in m.items()}

    def pose(self, J, pose, grip=False):
        """Vertices for the rig joints J (as returned by rig.solve)."""
        roll = math.radians(pose.roll)
        R_roll, origin = _rx(roll), J["pelvis"]
        U = {k: origin + R_roll.T @ (v - origin) for k, v in J.items()}       # joints without body roll

        def spine_angle(a, b):
            d = U[b] - U[a]
            return math.atan2(d[0], d[1])

        rest_mesh = self.V_grip if grip else self.V
        out = np.zeros_like(self.V)
        for i, seg in enumerate(self.segments):
            ids = self.idx[i]
            a, b = BOUNDS[seg]
            rest = self.J[b] - self.J[a]
            v = rest_mesh[ids] - self.J[a]
            want = U[b] - U[a]
            side = 1 if seg.endswith("L") else -1
            if seg in TORSO:
                joint = {"pelvis": ("pelvis", "spine"), "low": ("pelvis", "spine"), "up": ("spine", "chest"),
                         "neck": ("chest", "neck"), "head": ("chest", "neck")}[seg]
                R = _rz(-spine_angle(*joint))
                stretch = np.ones(3)
                if seg in ("low", "up"):
                    stretch[1] = np.linalg.norm(want) / abs(rest[1])
                local = v * stretch
                if seg == "head":
                    local = self.V[ids] - self.J["neck"]
                    a = "neck"
                elif seg in ("low", "up", "neck"):
                    local[:, 0] -= rest[0] * np.clip(v[:, 1] / rest[1], 0, 1)      # straighten the rest curve
            elif seg.startswith("foot"):
                flat = math.atan2(want[1], want[0])
                R = _rz(flat)
                local = v.copy()
                local[:, 1] = v[:, 1] * (0.07 / max(self.J[a][1], 0.03))
                local[:, 0] *= 0.23 / max(rest[0] + 0.05, 0.1)
            else:
                d = want / np.linalg.norm(want)
                Rest = _between(rest, np.array([0, -1.0, 0]))
                R = _hang(d, side) @ Rest
                axis = rest / np.linalg.norm(rest)
                k = 1.0 if seg.startswith("hand") else np.linalg.norm(want) / np.linalg.norm(rest)
                local = v + np.outer(v @ axis, axis) * (k - 1)
                if seg.startswith("hand") and pose.hand_flat:
                    R = _rz(math.pi / 2) @ _rx(-side * math.pi / 2) @ Rest
            out[ids] += self.W[ids, i:i + 1] * (U[a] + local @ R.T)
        return origin + (out - origin) @ R_roll.T


def _normals(V, tris):
    fn = np.cross(V[tris[:, 1]] - V[tris[:, 0]], V[tris[:, 2]] - V[tris[:, 0]])
    n = np.zeros_like(V)
    for k in range(3):
        for c in range(3):
            n[:, c] += np.bincount(tris[:, k], fn[:, c], len(V))
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


@lru_cache(maxsize=2)
def body(sex="male"):
    path = resource_dir() / "assets" / "models" / "human.npz"
    with np.load(path) as data:
        return Body(data, "female" if sex == "female" else "male")


def shade(V, tris, base, view_dir):
    """Per-vertex lit colours (smooth shading with key, fill and rim light)."""
    n = _normals(V, tris)
    key = np.array([0.35, 0.8, 0.5])
    key /= np.linalg.norm(key)
    toward = -view_dir
    lit = 0.38 + 0.52 * np.clip(n @ key, 0, 1) + 0.22 * np.clip(n @ toward, 0, 1)
    rim = np.clip(1 - np.abs(n @ toward), 0, 1) ** 3
    return np.clip(base * lit[:, None] + rim[:, None] * np.array([80, 70, 180.0]), 0, 255)


def rasterize(xy, z, colors, tris, alpha, w, h):
    """Z-buffered triangle fill. xy: screen points, z: view depth, colors: per vertex, alpha: per triangle."""
    img = np.zeros((h * w, 4), np.uint8)
    t = xy[tris]                                            # (n, 3, 2)
    area = ((t[:, 1, 0] - t[:, 0, 0]) * (t[:, 2, 1] - t[:, 0, 1])
            - (t[:, 2, 0] - t[:, 0, 0]) * (t[:, 1, 1] - t[:, 0, 1]))
    lo = np.clip(np.ceil(t.min(1) - 0.5), 0, [w, h]).astype(np.int64)
    hi = np.clip(np.floor(t.max(1) - 0.5) + 1, 0, [w, h]).astype(np.int64)
    size = np.maximum(hi - lo, 0)
    count = size[:, 0] * size[:, 1]
    keep = np.nonzero((count > 0) & (np.abs(area) > 1e-9))[0]
    if not len(keep):
        return img.reshape(h, w, 4)
    count = count[keep]
    tri = np.repeat(keep, count)
    k = np.arange(count.sum()) - np.repeat(np.cumsum(count) - count, count)
    wid = size[tri, 0]
    px, py = lo[tri, 0] + k % wid, lo[tri, 1] + k // wid
    a, b, c = t[tri, 0], t[tri, 1], t[tri, 2]
    x, y = px + 0.5, py + 0.5
    w1 = ((x - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (y - a[:, 1])) / area[tri]
    w2 = ((b[:, 0] - a[:, 0]) * (y - a[:, 1]) - (x - a[:, 0]) * (b[:, 1] - a[:, 1])) / area[tri]
    inside = (w1 >= -1e-6) & (w2 >= -1e-6) & (w1 + w2 <= 1 + 1e-6)
    tri, px, py, w1, w2 = tri[inside], px[inside], py[inside], w1[inside], w2[inside]
    w0 = 1 - w1 - w2
    ids = tris[tri]
    depth = w0 * z[ids[:, 0]] + w1 * z[ids[:, 1]] + w2 * z[ids[:, 2]]
    pix = py * w + px
    zbuf = np.full(h * w, np.inf)
    np.minimum.at(zbuf, pix, depth)
    front = depth <= zbuf[pix]
    pix, ids, tri = pix[front], ids[front], tri[front]
    w0, w1, w2 = w0[front], w1[front], w2[front]
    rgb = w0[:, None] * colors[ids[:, 0]] + w1[:, None] * colors[ids[:, 1]] + w2[:, None] * colors[ids[:, 2]]
    img[pix, :3] = rgb.astype(np.uint8)
    img[pix, 3] = alpha[tri]
    return img.reshape(h, w, 4)


def ponytail(J):
    """Two overlapping ellipsoids behind the head."""
    up = J["neck"] - J["chest"]
    up /= max(np.linalg.norm(up), 1e-9)
    back = np.array([-up[1], up[0], 0.0])
    out = []
    for centre, radii in ((J["head"] + back * 0.095 + up * 0.02, 0.05), (J["head"] + back * 0.12 - up * 0.055, 0.035)):
        out.append(sphere(centre, radii))
    return out


def sphere(c, r, n=12):
    th = np.linspace(0, math.pi, n)
    ph = np.linspace(0, math.tau, n, endpoint=False)
    v = np.array([[math.sin(t) * math.cos(p), math.cos(t), math.sin(t) * math.sin(p)] for t in th for p in ph]) * r + c
    tris = []
    for i in range(n - 1):
        for j in range(n):
            a, b, d, e = i * n + j, i * n + (j + 1) % n, (i + 1) * n + j, (i + 1) * n + (j + 1) % n
            tris += [(a, b, e), (a, e, d)]
    return v, np.array(tris)


# ------------------------------------------------------------------ equipment meshes
def tube(a, b, r, n=10):
    axis = b - a
    axis = axis / max(np.linalg.norm(axis), 1e-9)
    u = np.cross(axis, [0, 1.0, 0] if abs(axis[1]) < 0.9 else [1.0, 0, 0])
    u /= np.linalg.norm(u)
    v = np.cross(axis, u)
    ang = np.linspace(0, math.tau, n, endpoint=False)
    ring = r * (np.cos(ang)[:, None] * u + np.sin(ang)[:, None] * v)
    verts = np.concatenate([a + ring, b + ring, [a, b]])
    tris = []
    for i in range(n):
        j = (i + 1) % n
        tris += [(i, j, n + j), (i, n + j, n + i), (2 * n, j, i), (2 * n + 1, n + i, n + j)]
    return verts, np.array(tris)


def box(x0, x1, y0, y1, z0, z1):
    v = np.array([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], float)
    q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return v, np.array([t for a, b, c, d in q for t in ((a, b, c), (a, c, d))])
