"""Build assets/models/human.npz from the CC0 MakeHuman assets shipped with MPFB2.

    python tools/build_human.py <path to mpfb2/src/mpfb/data>

The mesh, rig and skin weights are CC0 1.0 (see assets/models/LICENSE.txt).
"""
import collections
import gzip
import json
import re
import sys
from pathlib import Path

import numpy as np

SEGMENTS = ["pelvis", "low", "up", "neck", "head", "uarmL", "uarmR", "farmL", "farmR", "handL", "handR",
            "thighL", "thighR", "shankL", "shankR", "footL", "footR"]


def segment_of(bone):
    side = "L" if bone.endswith(".R") else "R"      # the app's "L" is the +z side (mesh .R after rotation)
    b = bone.split(".")[0]
    if b == "root" or b == "pelvis":
        return "pelvis"
    if b in ("spine05", "spine04", "spine03"):
        return "low"
    if b in ("spine02", "spine01", "breast", "clavicle", "shoulder01"):
        return "up"
    if b.startswith("neck"):
        return "neck"
    for prefix, seg in (("upperarm", "uarm"), ("lowerarm", "farm"), ("upperleg", "thigh"), ("lowerleg", "shank")):
        if b.startswith(prefix):
            return seg + side
    if b.startswith(("wrist", "metacarpal", "finger")):
        return "hand" + side
    if b.startswith(("foot", "toe")):
        return "foot" + side
    return "head"


def load_obj(path):
    verts, faces, groups, cur = [], collections.defaultdict(list), collections.defaultdict(set), None
    for line in open(path):
        if line.startswith("v "):
            verts.append([float(x) for x in line.split()[1:4]])
        elif line.startswith("g "):
            cur = line[2:].strip()
        elif line.startswith("f "):
            idx = [int(t.split("/")[0]) - 1 for t in line.split()[1:]]
            faces[cur].append(idx)
            groups[cur].update(idx)
    return np.array(verts), faces, {k: sorted(v) for k, v in groups.items()}


def apply_target(v, path):
    for line in gzip.open(path, "rt"):
        p = line.split()
        if len(p) == 4 and not line.startswith("#"):
            v[int(p[0])] += [float(p[1]), float(p[2]), float(p[3])]


def main(data):
    data = Path(data)
    base, faces, groups = load_obj(data / "3dobjs/base.obj")
    rig = json.loads((data / "rigs/standard/rig.default.json").read_text())
    rig = rig.get("bones", rig)
    weights = json.loads((data / "rigs/standard/weights.default.json").read_text())["weights"]
    keep_faces = faces["body"] + faces["helper-l-eye"] + faces["helper-r-eye"]
    used = sorted({i for f in keep_faces for i in f})
    remap = -np.ones(len(base), int)
    remap[used] = np.arange(len(used))
    tris = []
    for f in keep_faces:
        tris += [[remap[f[0]], remap[f[k]], remap[f[k + 1]]] for k in range(1, len(f) - 1)]
    W = np.zeros((len(base), len(SEGMENTS)))
    for bone, pairs in weights.items():
        s = SEGMENTS.index(segment_of(bone))
        for i, w in pairs:
            W[i, s] += w
    eyes = groups["helper-l-eye"] + groups["helper-r-eye"]
    W[eyes] = 0
    W[eyes, SEGMENTS.index("head")] = 1
    W = W[used]
    W /= np.maximum(W.sum(1, keepdims=True), 1e-9)

    out = dict(tris=np.array(tris, np.int32), weights=W.astype(np.float32),
               eye=np.isin(used, eyes), segments=np.array(SEGMENTS))
    for sex in ("male", "female"):
        v = base.copy()
        for name in (f"universal-{sex}-young-averagemuscle-averageweight", f"caucasian-{sex}-young"):
            apply_target(v, data / f"targets/macrodetails/{name}.target.gz")

        def point(spec):
            if spec["strategy"] == "CUBE":
                return v[groups[spec["cube_name"]]].mean(0)
            if spec["strategy"] == "VERTEX":
                return v[spec["vertex_index"]]
            return v[spec["vertex_indices"]].mean(0)

        def to_rig(p):      # obj faces +z, y up, decimetres -> app faces +x, y up
            p = np.atleast_2d(p)
            return np.stack([p[:, 2], p[:, 1], -p[:, 0]], 1) * 0.1

        J = {}
        head, tail = (lambda b: point(rig[b]["head"])), (lambda b: point(rig[b]["tail"]))
        J["pelvis"] = (head("upperleg01.L") + head("upperleg01.R")) / 2
        J["spine"] = head("spine02")
        J["neck"] = head("neck01") * 0.5 + head("head") * 0.5
        J["chest"] = head("neck01")
        J["neck"] = head("head")
        J["head"] = (head("head") + tail("head")) / 2
        for side, mh in (("L", "R"), ("R", "L")):
            J["shoulder" + side] = head(f"upperarm01.{mh}")
            J["elbow" + side] = head(f"lowerarm01.{mh}")
            J["wrist" + side] = head(f"wrist.{mh}")
            J["hand" + side] = tail(f"metacarpal2.{mh}")
            J["hip" + side] = head(f"upperleg01.{mh}")
            J["knee" + side] = head(f"lowerleg01.{mh}")
            J["ankle" + side] = head(f"foot.{mh}")
            J["toe" + side] = tail(f"toe2-1.{mh}")
        rv = to_rig(v[used])
        floor = rv[:, 1].min()
        out[f"verts_{sex}"] = (rv - [0, floor, 0]).astype(np.float32)
        out["joint_names"] = np.array(list(J))
        out[f"joints_{sex}"] = (to_rig(np.array(list(J.values()))) - [0, floor, 0]).astype(np.float32)
    dest = Path(__file__).resolve().parent.parent / "assets/models"
    np.savez_compressed(dest / "human.npz", **out)
    (dest / "LICENSE.txt").write_text(
        "human.npz is derived from the MakeHuman base mesh, rig and weights distributed with MPFB2\n"
        "(https://github.com/makehumancommunity/mpfb2), released under CC0 1.0 Universal.\n")
    print("verts", len(used), "tris", len(tris))


if __name__ == "__main__":
    main(sys.argv[1])
