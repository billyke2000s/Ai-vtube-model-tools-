"""Strict VRM avatar check. Python 3.10+, no packages needed.

A file that loads is not a finished avatar. This looks at what the model is made
of and what its face controls really move, then fails it for:

  * a body assembled from stretched balls
  * joints where nothing bends
  * blink or speech that is missing, or only squashes a loose ball

It cannot judge looks. The best result is "the file works, now look at it".

    python tools/strict_check.py avatar.vrm
    python tools/strict_check.py avatar.vrm --mask     (no moving face, on purpose)
"""

from __future__ import annotations

import argparse
import json
import math
import struct
import sys
from collections import defaultdict
from pathlib import Path

if __package__:
    from .vrm_tools import at, load, require
else:
    from vrm_tools import at, load, require

FORMATS = {5120: "b", 5121: "B", 5122: "h", 5123: "H", 5125: "I", 5126: "f"}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}
SCALE = {5120: 127, 5121: 255, 5122: 32767, 5123: 65535}
SHARE = 0.5  # most of the body
JOINTS = {
    "left elbow": ("leftUpperArm", "leftLowerArm"),
    "right elbow": ("rightUpperArm", "rightLowerArm"),
    "left knee": ("leftUpperLeg", "leftLowerLeg"),
    "right knee": ("rightUpperLeg", "rightLowerLeg"),
}
OLD_NAMES = {"a": "aa", "i": "ih", "u": "ou", "e": "ee", "o": "oh"}
OLD_NAMES |= {"blink_l": "blinkleft", "blink_r": "blinkright"}
VOWELS = ("aa", "ih", "ou", "ee", "oh")


def read(g, data, index):
    """Rows of an accessor, including sparse and normalised ones."""
    a = at(g["accessors"], index)
    kind, width = a["componentType"], WIDTH[a["type"]]

    def rows(view, skip, count, kind, width):
        v = at(g["bufferViews"], view)
        require(
            not {"EXT_meshopt_compression", "KHR_meshopt_compression"} & set(v.get("extensions", {})),
            "Export the model without mesh compression first",
        )
        unit = struct.Struct(f"<{width}{FORMATS[kind]}")
        step = v.get("byteStride", unit.size)
        start = v.get("byteOffset", 0) + skip
        return [unit.unpack_from(data, start + step * i) for i in range(count)]

    if "bufferView" in a:
        out = rows(a["bufferView"], a.get("byteOffset", 0), a["count"], kind, width)
    else:
        out = [(0,) * width] * a["count"]
    if sparse := a.get("sparse"):
        n, ix, val = sparse["count"], sparse["indices"], sparse["values"]
        where = rows(ix["bufferView"], ix.get("byteOffset", 0), n, ix["componentType"], 1)
        for (i,), row in zip(where, rows(val["bufferView"], val.get("byteOffset", 0), n, kind, width)):
            out[i] = row
    if a.get("normalized"):
        out = [tuple(max(x / SCALE[kind], -1) for x in row) for row in out]
    return out


def solve(m, b):
    """Gaussian elimination with pivoting. None if singular."""
    n = len(b)
    m = [[*row, x] for row, x in zip(m, b)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(m[r][i]))
        if abs(m[p][i]) < 1e-11:
            return None
        m[i], m[p] = m[p], m[i]
        for r in range(i + 1, n):
            f = m[r][i] / m[i][i]
            for c in range(i, n + 1):
                m[r][c] -= f * m[i][c]
    out = [0.0] * n
    for i in reversed(range(n)):
        out[i] = (m[i][n] - sum(m[i][c] * out[c] for c in range(i + 1, n))) / m[i][i]
    return out


def is_ball(points):
    """True when every point sits on one ellipsoid, however stretched or turned."""
    if len(points) < 24:
        return False
    points = points[:: max(1, len(points) // 400)]
    lo = [min(p[k] for p in points) for k in range(3)]
    size = [max(p[k] for p in points) - lo[k] for k in range(3)]
    if min(size) <= 1e-7:
        return False
    rows = []
    for p in points:
        x, y, z = (2 * (p[k] - lo[k]) / size[k] - 1 for k in range(3))
        rows.append((x * x, y * y, z * z, x * y, x * z, y * z, x, y, z))
    m = [[sum(r[i] * r[j] for r in rows) for j in range(9)] for i in range(9)]
    q = solve(m, [sum(r[i] for r in rows) for i in range(9)])
    if q is None:
        return False
    a, b, c, d, e, f = *q[:3], q[3] / 2, q[4] / 2, q[5] / 2
    minors = a, a * b - d * d, a * (b * c - f * f) - d * (d * c - f * e) + e * (d * f - b * e)
    if min(minors) <= 1e-6:
        return False
    return math.sqrt(sum((sum(u * v for u, v in zip(q, r)) - 1) ** 2 for r in rows) / len(rows)) < 0.01


class Model:
    def __init__(self, path):
        self.g, self.data = load(path)
        g = self.g
        require("KHR_draco_mesh_compression" not in g.get("extensionsUsed", []), "Export without Draco first")
        ext = g.get("extensions", {})
        self.v0, self.v1 = ext.get("VRM"), ext.get("VRMC_vrm")
        require(self.v0 or self.v1, "This is not a VRM. Build the avatar first, then check it")
        bones = (self.v0 or self.v1)["humanoid"]["humanBones"]
        if self.v0:
            self.bones = {b["bone"]: b["node"] for b in bones}
        else:
            self.bones = {name: b["node"] for name, b in bones.items()}
        self.parts, self.mesh_parts = [], defaultdict(list)
        for node in g["nodes"]:
            if "mesh" not in node:
                continue
            for prim in at(g["meshes"], node["mesh"])["primitives"]:
                if prim.get("mode", 4) != 4:
                    continue
                self.mesh_parts[node["mesh"]].append(len(self.parts))
                self.parts.append((node, prim))
        require(self.parts, "No triangle surfaces found")
        self.cache = {}
        self.pieces()

    def get(self, index):
        if index not in self.cache:
            self.cache[index] = read(self.g, self.data, index)
        return self.cache[index]

    def triangles(self, prim):
        if "indices" in prim:
            ix = [i for (i,) in self.get(prim["indices"])]
        else:
            ix = list(range(len(self.get(prim["attributes"]["POSITION"]))))
        return zip(ix[::3], ix[1::3], ix[2::3])

    def pieces(self):
        """Join touching triangles into separate pieces and measure each one."""
        root, ids, points = [], {}, []

        def find(i):
            while root[i] != i:
                root[i] = root[root[i]]
                i = root[i]
            return i

        welded, faces = [], []
        for node, prim in self.parts:
            pos, table = self.get(prim["attributes"]["POSITION"]), {}
            for tri in self.triangles(prim):
                k = []
                for i in tri:
                    if i not in table:
                        key = (node["mesh"], *(round(x, 5) for x in pos[i]))
                        if key not in ids:
                            ids[key] = len(root)
                            root.append(len(root))
                            points.append(pos[i])
                        table[i] = ids[key]
                    k.append(table[i])
                a = find(k[0])
                root[find(k[1])] = a
                root[find(k[2])] = a
                faces.append(k)
            welded.append(table)
        groups, area = defaultdict(list), defaultdict(float)
        for i in range(len(root)):
            groups[find(i)].append(points[i])
        for k in faces:
            (ax, ay, az), (bx, by, bz), (cx, cy, cz) = (points[i] for i in k)
            ux, uy, uz, vx, vy, vz = bx - ax, by - ay, bz - az, cx - ax, cy - ay, cz - az
            n = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
            area[find(k[0])] += math.hypot(*n) / 2
        self.balls = {r for r, pts in groups.items() if is_ball(pts)}
        self.count = len(groups)
        total = sum(area.values())
        self.ball_share = sum(area[r] for r in self.balls) / total if total else 0
        self.piece = [{i: find(w) for i, w in table.items()} for table in welded]
        ys = [p[1] for p in points]
        self.height = max(ys) - min(ys)

    def bends(self):
        """Count the points shared by both sides of each elbow and knee."""
        parent = {c: i for i, n in enumerate(self.g["nodes"]) for c in n.get("children", [])}
        human = {node: name for name, node in self.bones.items()}

        def owner(i):
            while i is not None and i not in human:
                i = parent.get(i)
            return human.get(i)

        shared = dict.fromkeys(JOINTS, 0)
        done = set()
        for node, prim in self.parts:
            attr = prim["attributes"]
            key = attr.get("JOINTS_0"), attr.get("WEIGHTS_0"), node.get("skin")
            if None in key or key in done:
                continue
            done.add(key)
            names = [owner(j) for j in at(self.g["skins"], key[2])["joints"]]
            sets = []
            for n in range(4):
                if f"JOINTS_{n}" in attr:
                    sets.append((self.get(attr[f"JOINTS_{n}"]), self.get(attr[f"WEIGHTS_{n}"])))
            for i in range(len(sets[0][0])):
                w = defaultdict(float)
                for joints, weights in sets:
                    for j, x in zip(joints[i], weights[i]):
                        if x:
                            w[names[j]] += x
                for label, (a, b) in JOINTS.items():
                    if w.get(a, 0) > 0.1 and w.get(b, 0) > 0.1:
                        shared[label] += 1
        return shared

    def expressions(self):
        """Expression name to a list of (part, morph index, weight)."""
        out = {}
        if self.v0:
            for group in self.v0.get("blendShapeMaster", {}).get("blendShapeGroups", []):
                name = (group.get("presetName") or "unknown").lower()
                if name == "unknown":
                    name = group.get("name", "").lower()
                binds = [
                    (part, b["index"], b.get("weight", 100) / 100)
                    for b in group.get("binds") or []
                    for part in self.mesh_parts.get(b["mesh"], [])
                ]
                out.setdefault(OLD_NAMES.get(name, name), []).extend(binds)
        else:
            exp = self.v1.get("expressions", {})
            for name, item in {**exp.get("custom", {}), **exp.get("preset", {})}.items():
                out[name.lower()] = [
                    (part, b["index"], b.get("weight", 1))
                    for b in item.get("morphTargetBinds", [])
                    for part, (node, _) in enumerate(self.parts)
                    if node is self.g["nodes"][b["node"]]
                ]
        return out

    def moved(self, binds):
        """What an expression really moves: how far, and how much of it is loose balls."""
        shift = defaultdict(lambda: [0.0, 0.0, 0.0])
        for part, morph, weight in binds:
            targets = self.parts[part][1].get("targets", [])
            if morph >= len(targets) or "POSITION" not in targets[morph]:
                continue
            for i, d in enumerate(self.get(targets[morph]["POSITION"])):
                if i in self.piece[part] and any(d):
                    for k in range(3):
                        shift[part, i][k] += d[k] * weight
        far = {key: math.hypot(*d) for key, d in shift.items()}
        peak = max(far.values(), default=0)
        used = [key for key, x in far.items() if x > peak * 0.1]
        balls = sum(self.piece[part][i] in self.balls for part, i in used)
        return peak, (balls / len(used) if used else 0)


def check(path, mask=False):
    m = Model(path)
    fails, checks, facts = [], [], []

    facts.append(f"{m.count} separate pieces, {len(m.balls)} of them balls ({m.ball_share:.0%} of the surface)")
    if m.ball_share >= SHARE:
        fails.append(f"Built from stretched balls. They make up {m.ball_share:.0%} of the surface.")

    shared = m.bends()
    stiff = [label for label, n in shared.items() if n < 4]
    facts.append("points that bend: " + ", ".join(f"{label} {n}" for label, n in shared.items()))
    if len(stiff) == len(JOINTS):
        fails.append("Stiff joints. No surface bends at any elbow or knee.")
    elif stiff:
        checks.append("Nothing bends at the " + " or ".join(stiff) + ".")

    if not m.g.get("textures"):
        checks.append("No textures. Every surface is a plain colour.")

    if mask:
        checks.append("Face checks skipped because --mask was used. Blink and speech were not tested.")
    else:
        face(m, fails, checks, facts)

    if not any("Index" in b or "index" in b for b in m.bones):
        checks.append("No finger bones, so the hands cannot pose.")
    return {"passed": not fails, "fails": fails, "checks": checks, "facts": facts}


def face(m, fails, checks, facts):
    exp = m.expressions()
    enough = m.height * 0.001  # under 2 mm on a person cannot be seen on camera
    state = {}
    for name in ("blink", "blinkleft", "blinkright", *VOWELS):
        peak, balls = m.moved(exp.get(name, []))
        state[name] = "missing" if peak < enough else "fake" if balls > 0.8 else "real"
        if peak:
            facts.append(f"{name}: moves up to {peak / m.height:.2%} of body height, {balls:.0%} on loose balls")
    sides = [state["blinkleft"], state["blinkright"]]
    if "fake" in (state["blink"], *sides):
        fails.append("Fake blink. It squashes a loose ball. There is no eyelid moving.")
    elif state["blink"] == "missing" and "missing" in sides:
        fails.append("No working blink.")
    elif "missing" in sides:
        checks.append("The eyes only blink together, so it cannot wink.")
    speech = [state[v] for v in VOWELS]
    lost = [v for v in VOWELS if state[v] == "missing"]
    if "fake" in speech:
        fails.append("Fake mouth. Speech stretches a loose ball. There are no lips opening.")
    elif state["aa"] == "missing":
        fails.append("No working mouth opening for speech.")
    elif lost:
        checks.append("These speech shapes do nothing: " + ", ".join(lost) + ".")


def main():
    cli = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    cli.add_argument("source", type=Path)
    cli.add_argument("--mask", action="store_true", help="the face is not meant to move")
    cli.add_argument("--json", action="store_true")
    args = cli.parse_args()
    r = check(args.source, args.mask)
    if args.json:
        print(json.dumps(r, indent=2))
    else:
        for x in r["facts"]:
            print("  measured  " + x)
        for x in r["fails"]:
            print("  FAIL      " + x)
        for x in r["checks"]:
            print("  CHECK     " + x)
        if r["passed"]:
            print("\nNO FAULTS FOUND IN THE FILE. This does not mean it looks good.")
            print("Do not call it finished until a person has looked at it from the front, side and back,")
            print("with the eyes shut, the mouth open and an arm raised.")
        else:
            print("\nFAILED. Do not present this as a finished avatar.")
    return 0 if r["passed"] else 1


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, KeyError, IndexError, TypeError, OSError, struct.error) as error:
        print(f"Could not check this file: {error}", file=sys.stderr)
        sys.exit(2)
