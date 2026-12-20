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
    Image.fromarray(raw).save(b, format="PNG", compress_level=8)
    return b.getvalue()


class Rev:
    def __init__(self, small=False):
        self.post = "_Mobile" if small else ""
        self.small = small
        self.model = Model(read("Midnight_Violet_v12" + self.post + ".vrm"))
        g, d, a = self.model.X
        self.g = g
        self.get = a
        self.v = g["extensions"]["VRM"]
        self.v["meta"]["version"] = "13.0" + (" Mobile" if small else "")
        g["asset"]["generator"] = "Midnight Violet • 13 / rig, expressions, tailoring and dental arches"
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
        f = "Midnight_Violet_v13" + self.post + ".vrm"
        with open(f, "wb") as fd:
            fd.write(
                struct.pack("<4sIII4s", b"glTF", 2, 28 + len(js) + len(b), len(js), b"JSON")
                + js
                + struct.pack("<I4s", len(b), b"BIN\0")
                + b
            )
        print(f, os.stat(f).st_size)

    def rig(self):
        g = self.g
        J = self.J
        skin = g["skins"][0]
        nodes = g["nodes"]
        parent = skin["joints"][J["upperChest"]]
        binds = list(self.get(skin["inverseBindMatrices"]))
        anim = self.v["secondaryAnimation"]["boneGroups"]
        for s, side in [(1, "Left"), (-1, "Right")]:
            base = np.array([s * 72 - 4, 1228, 17]) * F / 1000
            name = "Bust" + side
            i = len(nodes)
            nodes[parent]["children"].append(i)
            nodes.append(
                dict(name=name, translation=(base - self.bone["upperChest"]).tolist(), children=[i + 1])
            )
            nodes.append(dict(name=name + "End", translation=[0.0, 0.0, -0.119]))
            J[name] = len(skin["joints"])
            skin["joints"].append(i)
            ib = np.eye(4)
            ib[3, :3] = -base
            binds.append(ib.ravel())
            chain = copy.deepcopy(anim[0])
            chain.update(
                comment=name,
                stiffiness=1.17,
                dragForce=0.315,
                gravityPower=0.0,
                hitRadius=0.009,
                center=-1,
                bones=[i],
                colliderGroups=[],
            )
            anim.append(chain)
        self.set(skin["inverseBindMatrices"], binds)
        mo = self.model
        att = self.p(0)["attributes"]
        h = mo.M[0][-1]
        rest = mo.D[0][0] * 1000
        lowered = mo.pose(arms=65).D[0][0] * 1000
        W = np.zeros((len(rest), len(J)))
        np.add.at(W, (np.arange(len(rest))[:, None], h["JOINTS_0"]), h["WEIGHTS_0"])
        a, y, z = rest.T
        x = abs(a + 4)
        u, y0, z0 = lowered.T
        x0 = abs(u + 4)
        # Blend to a ribcage anchor on each side before the sleeve turns into the torso.
        torso = grad(1075, 1150, y0) * grad(1390, 1290, y0)
        hold = grad(-22, 47, z) * grad(185, 146, x0)
        hold = np.maximum(hold, grad(175, 115, x0) * grad(1310, 1210, y0))
        hold = np.maximum(hold, grad(25, 60, z) * grad(190, 149, x0) * grad(1360, 1310, y0))
        hold = np.maximum(
            hold, grad(20, 53, z) * grad(178, 150, x0) * grad(1360, 1315, y0) / np.maximum(torso, 0.01)
        )
        hold = np.clip(hold * torso, 0, 1)
        shoulder = np.clip(hold * 1.25, 0, 1)
        arm = grad(0.04, 0.96, hold) * grad(210, 158, x)
        slot = J["upperChest"]
        for side in ["left", "right"]:
            for name, alpha in [
                ("Shoulder", shoulder),
                ("UpperArm", arm),
                ("LowerArm", arm * grad(195, 148, x)),
            ]:
                c = J[side + name]
                v = W[:, c] * alpha
                W[:, slot] += v
                W[:, c] -= v
        # Transfer weight smoothly, matching on all duplicated UV seams.
        region = grad(1118, 1191, y0) * grad(1345, 1263, y0) * grad(20, 125, z) * grad(179, 125, x0)
        region *= 0.855 * (0.82 + 0.18 * grad(1, 51, x0))
        L = grad(-40, 40, u + 4)
        for name in ["upperChest", "chest", "spine"]:
            b = J[name]
            wt = region * W[:, b]
            W[:, b] -= wt
            W[:, J["BustLeft"]] += wt * L
            W[:, J["BustRight"]] += wt * (1 - L)
        edit = (hold > 0) | (region > 0)
        j = np.argsort(-W, axis=1, kind="stable")[:, :4]
        w = np.take_along_axis(W, j, 1)
        w[w < 0.00002] = 0
        w /= w.sum(1, keepdims=True)
        j[w == 0] = 0
        w[~edit] = h["WEIGHTS_0"][~edit]
        j[~edit] = h["JOINTS_0"][~edit]
        self.set(att["JOINTS_0"], j)
        self.set(att["WEIGHTS_0"], w)

    def run(self):
        self.rig()
        if hasattr(self, "mouth"):
            self.mouth()
        if hasattr(self, "cloth"):
            self.cloth()
        self.save()


exec(open("mouth13.py").read())
exec(open("cloth13.py").read())
if __name__ == "__main__":
    for small in [False] if "quick" in sys.argv else [False, True]:
        Rev(small).run()
