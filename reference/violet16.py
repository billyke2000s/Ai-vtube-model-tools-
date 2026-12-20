from violet15 import *
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree
import scipy.sparse as sp
from numpy import pi, sin, cos

L = ct.CDLL("./surface16.so")


def norm(v):
    return np.linalg.norm(v, axis=-1)


def faceN(x, t):
    q = x[t]
    cross = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0])
    nn = np.zeros_like(x, dtype=float)
    for i in range(3):
        np.add.at(nn, t[:, i], unit(cross))
    z = norm(nn) < 1e-8
    nn[z] = [0, 0, 1]
    return unit(nn)


def swatch(row, u):
    u = np.clip(u, 0.005, 0.995)
    u, v = np.broadcast_arrays(u, (np.asarray(row) + 0.5) / 8)
    return np.c_[u.ravel(), v.ravel()]


def tex():
    col = np.empty((256, 256, 3), "B")
    L.palette16(256, 256, 8, P(col))
    return save_png(col)


def grid(n, m, wrap=True, reverse=False):
    a = np.arange(n * m).reshape(n, m)
    if wrap:
        a = np.c_[a, a[:, 0]]
    aa = a[:-1, :-1].ravel()
    b = a[:-1, 1:].ravel()
    t = np.vstack([np.c_[aa, aa + m, b], np.c_[b, aa + m, b + m]])
    return t[:, ::-1] if reverse else t


def pkg(g, data):
    b = bytearray()
    for chunk, v in zip(data, g["bufferViews"], strict=True):
        v.update(byteOffset=len(b), byteLength=len(chunk))
        b.extend(chunk)
        b.extend(b"\0" * (-len(b) % 4))
    g["buffers"] = [dict(byteLength=len(b))]
    js = json.dumps(g, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
    js += b" " * (-len(js) % 4)
    return (
        struct.pack("<4sIII4s", b"glTF", 2, 28 + len(js) + len(b), len(js), b"JSON")
        + js
        + struct.pack("<I4s", len(b), b"BIN\0")
        + b
    )


class Designer(Rev):
    def __init__(self, small=False):
        self.small = small
        self.post = "_Mobile" if small else ""
        self.model = Model(read("Midnight_Violet_v15" + self.post + ".vrm"))
        g, d, a = self.model.X
        self.g = g
        self.get = a
        self.v = g["extensions"]["VRM"]
        self.v["meta"]["version"] = "16.0" + (" Mobile" if small else "")
        g["asset"]["generator"] = "Midnight Violet • 16 / Silver crescent"
        self.bone = bones(self.model.X)
        self.J = {n: j for j, n in enumerate(self.bone)}
        self.data = [d[b["byteOffset"] : b["byteOffset"] + b["byteLength"]] for b in g["bufferViews"]]
        self.m = g["meshes"]
        self.skin = self.addmat("Blush and velvet", tex(), 1)
        self.products = {}

    def acc(self, v, k="VEC3", bounds=False, dtype=5126):
        idx = len(self.g["accessors"])
        ac = dict(bufferView=len(self.data), type=k, componentType=dtype)
        if bounds:
            ac["min"] = []
        self.g["bufferViews"].append(dict(buffer=0, target=34963 if k == "SCALAR" else 34962))
        self.data.append(b"")
        self.g["accessors"].append(ac)
        self.set(idx, v)
        return idx

    def material(self, name, shade, shine=0):
        id = len(self.g["materials"])
        m = copy.deepcopy(self.g["materials"][self.skin])
        m["name"] = name
        m["pbrMetallicRoughness"].update(metallicFactor=0.19, roughnessFactor=0.29)
        r = copy.deepcopy(self.v["materialProperties"][self.skin])
        r["name"] = name
        r["vectorProperties"].update(
            _ShadeColor=[*shade, 1.0], _RimColor=[shine * 0.87, shine * 0.88, shine, 1.0]
        )
        r["floatProperties"].update(_RimFresnelPower=3.6, _ShadeToony=0.28)
        self.g["materials"].append(m)
        self.v["materialProperties"].append(r)
        return id

    def add(self, name, x, t, uv, N=None, rig="head", mat=None, face=True):
        ix = len(self.m)
        if N is None:
            N = faceN(x, t)
        if isinstance(rig, str):
            j = np.zeros((len(x), 4), np.uint16)
            w = np.zeros((len(x), 4))
            j[:, 0] = self.J[rig]
            w[:, 0] = 1
        else:
            j, w = rig
        assert np.isfinite(x).all() and norm(N).min() > 0.5 and t.max() < len(x) < 65535
        assert t.min() >= 0 and len(x) == len(N) == len(j) == len(w) == len(uv)
        att = dict(
            POSITION=self.acc(x * F / 1000, bounds=True),
            NORMAL=self.acc(unit(N) * F),
            TEXCOORD_0=self.acc(uv, "VEC2"),
            JOINTS_0=self.acc(j, "VEC4", dtype=5123),
            WEIGHTS_0=self.acc(w, "VEC4"),
        )
        p = dict(
            attributes=att,
            indices=self.acc(t.ravel(), "SCALAR", dtype=5123),
            material=(mat if mat is not None else self.skin),
            mode=4,
        )
        self.m.append(dict(name=name, primitives=[p]))
        self.g["scenes"][0]["nodes"].append(len(self.g["nodes"]))
        self.g["nodes"].append(dict(name=name, mesh=ix, skin=0))
        self.v["firstPerson"]["meshAnnotations"].append(
            dict(mesh=ix, firstPersonFlag=("ThirdPersonOnly" if face else "Both"))
        )
        print(name, len(t), "triangles")

    def export(self, plain=False):
        name = "Midnight_Violet_v16" + ("_Base" if plain else "") + self.post + ".vrm"
        self.v["meta"]["title"] = (
            "Midnight Violet • "
            + ("Base" if plain else "Silver Crescent")
            + (" Mobile" if self.small else "")
        )
        Path(name).write_bytes(pkg(self.g, self.data))
        print(name, os.stat(name).st_size)

    def run(self, quick=False):
        model_ear(self)
        polished(self)
        self.export(plain=True)
        if os.path.exists("gothic16.py"):
            self.silver = self.material("Moonlit silver", [0.63, 0.63, 0.71], 0.075)
            exec(open("gothic16.py").read(), globals())
            jewels(self)
            self.export()


exec(open("sculpt16.py").read())
if __name__ == "__main__":
    for small in [False, True]:
        if small and "quick" in sys.argv:
            break
        Designer(small).run()
