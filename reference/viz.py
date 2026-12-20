from base import *
from scipy.spatial.transform import Rotation as Rot
import ctypes as ct

lib = ct.CDLL("./draw.so")


def P(arr):
    return ct.c_void_p(arr.ctypes.data)


class Model:
    def __init__(self, X, orig=False):
        self.X = X
        self.M = {}
        g, d, a = X
        self.orig = orig
        self.T = {}
        self.names = {}
        for i, m in enumerate(g["meshes"]):
            p = m["primitives"][0]
            x, t, h = mesh(X, i)
            mat = g["materials"][p["material"]]
            tex = mat["pbrMetallicRoughness"]["baseColorTexture"]["index"]
            if tex not in self.T:
                self.T[tex] = np.ascontiguousarray(texture(X, tex))
            cut = mat.get("alphaCutoff", 0.5) * 255 if mat.get("alphaMode") == "MASK" else 0
            self.M[i] = [
                x,
                h["NORMAL"],
                t.astype("i"),
                h["TEXCOORD_0"],
                self.T[tex],
                cut,
                not mat.get("doubleSided", False),
                h,
            ]
            self.names[m["name"]] = i
        self.pose()

    def pose(self, exp={}, turn={}, arms=0):
        X = self.X
        g, d, a = X
        self.D = {}
        if self.orig:
            turn = {}
        if arms and not self.orig:
            turn = dict(turn, leftUpperArm=[0, 0, arms], rightUpperArm=[0, 0, -arms])
        if turn:
            worlds = {}

            def walk(i, M):
                n = g["nodes"][i]
                B = np.eye(4)
                B[:3, 3] = n.get("translation", [0] * 3)
                if n["name"] in turn:
                    B[:3, :3] = Rot.from_euler("xyz", turn[n["name"]], degrees=True).as_matrix()
                worlds[i] = M @ B
                for j in n.get("children", []):
                    walk(j, worlds[i])

            for i in g["scenes"][0]["nodes"]:
                walk(i, np.eye(4))
            s = g["skins"][0]
            T = np.array([worlds[j] for j in s["joints"]]) @ a(s["inverseBindMatrices"]).reshape(
                -1, 4, 4
            ).transpose(0, 2, 1)
        morph = {}
        if exp:
            for e in g["extensions"]["VRM"]["blendShapeMaster"]["blendShapeGroups"]:
                if e["name"] in exp:
                    for b in e["binds"]:
                        key = b["mesh"], b["index"]
                        morph[key] = morph.get(key, 0) + b["weight"] * exp[e["name"]] / 100
        flip = 1 if self.orig else np.array([-1, 1, -1])
        for i, (x, n, t, uv, tex, cut, cull, h) in self.M.items():
            for (j, k), w in morph.items():
                if j == i:
                    x = x + w * a(g["meshes"][j]["primitives"][0]["targets"][k]["POSITION"])
            if turn:
                M = (T[h["JOINTS_0"]] * h["WEIGHTS_0"][:, :, None, None]).sum(1)
                x = np.einsum("bij,bj->bi", M[:, :3, :3], x) + M[:, :3, 3]
                n = np.einsum("bij,bj->bi", M[:, :3, :3], n)
            self.D[i] = (x * flip, n * flip)
        return self

    def render(
        self,
        w=460,
        h=490,
        span=0.36,
        center=(0, 1.545, -0.035),
        angle=0,
        el=0,
        hide=[],
        ids=None,
        raw=False,
        mode="studio",
        bg=(47, 46, 55),
        ss=1,
        light=(0.32, 0.72, 0.61),
        cull=True,
    ):
        B = Rot.from_euler("yx", [-angle, el], degrees=True).as_matrix().T
        w *= ss
        h *= ss
        out = np.zeros((h, w, 10), "f")
        out[:, :, 0] = -10
        out[:, :, 7] = -1
        for i, (x, n) in self.D.items():
            if i in hide or (ids != None and i not in ids):
                continue
            _, _, t, uv, tex, cut, cu, _ = self.M[i]
            q = (x - center) @ B * [w / span, -w / span, 1] + [w * 0.5, h * 0.5, 0]
            v = np.ascontiguousarray(np.c_[q, n @ B, uv], "f")
            lib.draw(
                w,
                h,
                P(out),
                P(v),
                P(t),
                len(t),
                P(tex),
                tex.shape[1],
                tex.shape[0],
                ct.c_float(cut),
                int(cu and cull),
                i,
            )
        if raw:
            return out
        c = out[:, :, 1:4]
        n = out[:, :, 4:7]
        k = out[:, :, 7]
        l = n @ np.float32(light)
        if mode == "studio":
            c = c * (0.75 + 0.31 * np.maximum(l, 0) + 0.04 * n[:, :, 1])[..., None]
        if mode == "clay":
            c = np.ones_like(c) * (105 + 120 * np.maximum(l, 0) + 35 * n[:, :, 1])[..., None]
        if mode == "id":
            c = np.array(
                [
                    [238, 180, 50],
                    [255, 177, 145],
                    [255, 238, 174],
                    [89, 113, 225],
                    [55, 49, 91],
                    [58, 130, 159],
                ]
                + [[148, 209, 237]] * 8
                + [
                    [34, 175, 88],
                    [231, 122, 45],
                    [244, 244, 244],
                    [215, 75, 75],
                    [235, 49, 110],
                    [163, 63, 235],
                    [121, 29, 55],
                    [232, 132, 60],
                    [223, 132, 152],
                    [38, 210, 150],
                    [96, 156, 45],
                ]
            )[k.astype(int)] * (0.8 + 0.2 * l[..., None])
        c[k < 0] = bg
        if ss > 1:
            c = c.reshape(h // ss, ss, w // ss, ss, 3).mean((1, 3))
        return np.uint8(c.clip(0, 255))


def sheet(path, rows):
    Image.fromarray(np.vstack([np.hstack(row) for row in rows])).save(path)


if __name__ == "__main__":
    o = Model(O, True)
    v = Model(V)
    sheet(
        "start.png",
        [
            [
                m.render(w=405, h=450, angle=a, el=b, ss=2)
                for a, b in [(0, 0), (87, 0), (-81, 0), (35, -40)]
            ]
            for m in (o, v)
        ],
    )
    sheet(
        "body.png",
        [
            [
                m.render(w=630, h=960, span=1.2, center=(0, 0.85, 0), angle=a, ss=2)
                for m in (o, v.pose(arms=65))
            ]
            for a in [0, 180]
        ],
    )
    sheet(
        "head.png",
        [
            [
                v.render(w=350, h=380, angle=a, el=b, hide=hide, mode=mode, ss=2)
                for a, b in [(0, 0), (87, 0), (-81, 0), (35, -40)]
            ]
            for mode, hide in [("studio", [3, 4, 14]), ("id", []), ("clay", [3, 4, 14])]
        ],
    )
