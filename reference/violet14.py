from viz import *
from pathlib import Path
import copy, os, sys, subprocess

F = np.array([-1.0, 1.0, -1.0])


def smooth(k):
    k = np.clip(k, 0, 1)
    return k * k * (3 - 2 * k)


def grad(a, b, k):
    return smooth((k - a) / (b - a))


def unit(v):
    return v / np.maximum(1.0e-12, np.linalg.norm(v, axis=-1, keepdims=True))


def save_png(raw):
    b = io.BytesIO()
    Image.fromarray(raw).save(b, format="PNG", compress_level=4)
    return b.getvalue()


class Rev:
    def __init__(self, small=False):
        self.post = "_Mobile" if small else ""
        self.small = small
        self.model = Model(read("Midnight_Violet_v13" + self.post + ".vrm"))
        g, d, a = self.model.X
        self.g = g
        self.get = a
        self.v = g["extensions"]["VRM"]
        self.v["meta"]["version"] = "14.0" + (" Mobile" if small else "")
        g["asset"]["generator"] = (
            "Midnight Violet • 14 / eyelids, neck, spring dynamics and pendant rig"
        )
        self.bone = bones(self.model.X)
        self.J = {n: j for j, n in enumerate(self.bone)}
        self.data = [d[b["byteOffset"] : b["byteOffset"] + b["byteLength"]] for b in g["bufferViews"]]
        self.m = g["meshes"]

    def p(self, i):
        return self.m[i]["primitives"][0]

    def set(self, k, x):
        ac = self.g["accessors"][k]
        i = ac["bufferView"]
        assert not ac.get("byteOffset")
        x = np.array(x, dtype={5126: "f", 5123: "H", 5125: "I"}[ac["componentType"]]).reshape(
            -1, dict(SCALAR=1, VEC3=3, VEC2=2, MAT4=16, VEC4=4)[ac["type"]]
        )
        assert np.isfinite(x).all()
        self.data[i] = x.tobytes()
        ac["count"] = len(x)
        if "min" in ac:
            ac.update(min=x.min(0).tolist(), max=x.max(0).tolist())

    def addmat(self, name, raw, k):
        g = self.g
        i = len(g["textures"])
        j = len(g["images"])
        b = len(self.data)
        self.data.append(raw)
        g["bufferViews"].append(dict(buffer=0))
        g["images"].append(dict(name=name, mimeType="image/png", bufferView=b))
        g["textures"].append(dict(source=j, sampler=0))
        m = copy.deepcopy(g["materials"][k])
        m["name"] = name
        m["pbrMetallicRoughness"]["baseColorTexture"]["index"] = i
        r = copy.deepcopy(self.v["materialProperties"][k])
        r["name"] = name
        r["textureProperties"] = {"_MainTex": i, "_ShadeTexture": i}
        g["materials"].append(m)
        self.v["materialProperties"].append(r)
        return len(g["materials"]) - 1

    def save(self):
        g = self.g
        b = bytearray()
        for chunk, v in zip(self.data, g["bufferViews"], strict=True):
            v.update(byteOffset=len(b), byteLength=len(chunk))
            b.extend(chunk)
            b.extend(b"\0" * (-len(b) % 4))
        g["buffers"] = [dict(byteLength=len(b))]
        js = json.dumps(g, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
        js += b" " * (-len(js) % 4)
        f = "Midnight_Violet_v14" + self.post + ".vrm"
        with open(f, "wb") as fd:
            fd.write(
                struct.pack("<4sIII4s", b"glTF", 2, 28 + len(js) + len(b), len(js), b"JSON")
                + js
                + struct.pack("<I4s", len(b), b"BIN\0")
                + b
            )
        print(f, os.stat(f).st_size)

    def rig(self):
        # Keep all v13 bind transforms. Each new articulated piece pivots at a physical meeting point.
        g = self.g
        s = g["skins"][0]
        nodes = g["nodes"]
        J = self.J
        anim = self.v["secondaryAnimation"]
        groups = anim["boneGroups"]
        for group in groups:
            if group["comment"] in ("BustLeft", "BustRight"):
                group.update(stiffiness=0.59, dragForce=0.147)
        P0 = np.array([76.0, 1511.0, -29.6])
        P1 = np.array([76.5, 1492.0, -27.7])
        P2 = np.array([76.5, 1470.9, -27.7])
        headnod = s["joints"][J["head"]]
        parent = self.bone["head"]
        blocks = list(self.get(s["inverseBindMatrices"]))
        top = len(nodes)
        nodes[headnod]["children"].append(top)
        for i, (name, q) in enumerate([("CharmLink", P0), ("CharmCross", P1), ("CharmTip", P2)]):
            pos = q * F / 1000
            node = dict(name=name, translation=(pos - parent).tolist())
            if i < 2:
                node.update(children=[len(nodes) + 1])
                J[name] = len(s["joints"])
                s["joints"].append(len(nodes))
                ib = np.eye(4)
                ib[3, :3] = -pos
                blocks.append(ib.ravel())
            nodes.append(node)
            parent = pos
        self.set(s["inverseBindMatrices"], blocks)
        e = self.p(13)["attributes"]
        wj = self.get(e["JOINTS_0"]).copy()
        ww = self.get(e["WEIGHTS_0"]).copy()
        assert np.all(ww[:, 0] == 1) and len(wj) == 481
        wj[308:368, 0] = J["CharmLink"]
        wj[368:, 0] = J["CharmCross"]
        self.set(e["JOINTS_0"], wj)
        # A dedicated jaw collision surface for the dangling part, in VRM 0.x offsets.
        cid = len(anim["colliderGroups"])
        anim["colliderGroups"].append(
            dict(
                node=headnod,
                colliders=[
                    dict(offset=dict(x=-0.048, y=0.026, z=0.018), radius=0.0278),
                    dict(offset=dict(x=-0.046, y=0.012, z=0.020), radius=0.0260),
                    dict(offset=dict(x=-0.089, y=0.017, z=-0.012), radius=0.0330),
                ],
            )
        )
        spring = copy.deepcopy(groups[-1])
        spring.update(
            comment="Earring",
            bones=[top],
            gravityPower=0.205,
            stiffiness=0.14,
            dragForce=0.29,
            hitRadius=0.0032,
            center=-1,
            colliderGroups=[cid],
        )
        groups.append(spring)

    def paint(self):
        lib14 = ct.CDLL("./skin14.so")
        src = self.model.T[3]
        col = np.array(src[:, :, :3], order="C", copy=True)
        lib14.eyeliner(col.shape[1], col.shape[0], P(col))
        self.data[self.g["images"][3]["bufferView"]] = save_png(col)

    def run(self):
        self.rig()
        self.paint()
        if hasattr(self, "throat"):
            self.throat()
        self.save()


if os.path.exists("neck14.py"):
    exec(open("neck14.py").read())
if __name__ == "__main__":
    for small in [False] if "quick" in sys.argv else [False, True]:
        Rev(small).run()
