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
        self.model = Model(read("Midnight_Violet_v14" + self.post + ".vrm"))
        g, d, a = self.model.X
        self.g = g
        self.get = a
        self.v = g["extensions"]["VRM"]
        self.v["meta"]["version"] = "15.0" + (" Mobile" if small else "")
        g["asset"]["generator"] = "Midnight Violet • 15 / jaw and speech articulation"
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
        f = "Midnight_Violet_v15" + self.post + ".vrm"
        with open(f, "wb") as fd:
            fd.write(
                struct.pack("<4sIII4s", b"glTF", 2, 28 + len(js) + len(b), len(js), b"JSON")
                + js
                + struct.pack("<I4s", len(b), b"BIN\0")
                + b
            )
        print(f, os.stat(f).st_size)

    def rig(self):
        # Preserve the pose library while extending physical jaw range for live input.
        # Use one multiplier for the face, inner surface, mandible, lower teeth and tongue.
        gain = 1.30
        vowel = {"A": 82.0, "I": 16.5, "E": 24.0, "O": 49.0, "U": 15.5}
        active = {}
        for i, mesh in enumerate(self.m):
            n = mesh.get("extras", {}).get("targetNames", [])
            if "jawOpen" not in n:
                continue
            k = n.index("jawOpen")
            active[i] = k
            idx = self.p(i)["targets"][k]["POSITION"]
            D = self.get(idx).astype(float)
            if i == 12:
                D[:, 2] = 0.009
            self.set(idx, gain * D)
        assert set(active) == {2, 4, 9, 11, 12}
        for group in self.v["blendShapeMaster"]["blendShapeGroups"]:
            name = group["name"]
            for b in group["binds"]:
                if (
                    name == "O"
                    and self.m[b["mesh"]]["extras"]["targetNames"][b["index"]] == "mouthFunnel"
                ):
                    b["weight"] = 76.0
                if b["index"] != active.get(b["mesh"]):
                    continue
                if name in vowel:
                    b["weight"] = vowel[name]
                elif name != "jawOpen":
                    b["weight"] = round(b["weight"] / gain, 7)
        # Narrow the contact margin on the matched, lower lip and cavity rings.
        # Keep deliberate overlap for crisp closure at rest and when the face emotes.
        outer = self.p(4)["attributes"]["POSITION"]
        inner = self.p(9)["attributes"]["POSITION"]
        x = self.get(outer).copy()
        p = self.get(inner).copy()
        assert np.array_equal(x[572:648], p[:76])
        top = p[37:0:-1].astype(float)
        arc = (1 - np.clip((top[:, 0] - 0.021) / 0.0206, -1, 1) ** 2) ** 0.65
        p[39:76, 1] = top[:, 1] + 0.00011 * arc
        x[572:648] = p[:76]
        self.set(outer, x)
        self.set(inner, p)
        self.adjust(gain)


exec(open("close15.py").read())
if __name__ == "__main__":
    for small in [False, True]:
        r = Rev(small)
        r.rig()
        r.save()
