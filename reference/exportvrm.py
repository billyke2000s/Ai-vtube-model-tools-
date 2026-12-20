from rig import *
import copy


class VRM:
    def __init__(self, B):
        src = V[0]
        g = self.g = copy.deepcopy(
            {k: src[k] for k in ["asset", "extensions", "extensionsUsed", "skins", "nodes"]}
        )
        g["asset"]["generator"] = (
            "Midnight Violet • 12 / Meshy original + custom facial topology / v11 humanoid rig"
        )
        e = self.e = g["extensions"]["VRM"]
        e["meta"]["version"] = "12.0"
        g["nodes"] = g["nodes"][:90] + [g["nodes"][109]]
        g["scene"] = 0
        g["scenes"] = [{"nodes": [90]}]
        g["samplers"] = [{"minFilter": 9987, "magFilter": 9729, "wrapS": 33071, "wrapT": 33071}]
        for k in ["meshes", "accessors", "bufferViews", "materials", "textures", "images"]:
            g[k] = []
        self.data = bytearray()
        self.images = {}
        self.mats = {}
        self.bones = B
        e["materialProperties"] = []
        e["firstPerson"]["meshAnnotations"] = []
        e["firstPerson"]["firstPersonBoneOffset"] = {"x": 0.0, "y": 0.078, "z": 0.079}
        for k in [
            "lookAtHorizontalInner",
            "lookAtHorizontalOuter",
            "lookAtVerticalUp",
            "lookAtVerticalDown",
        ]:
            e["firstPerson"][k]["yRange"] = 11 if "Horiz" in k else 8
        self.exps = {}
        self.binds = {}
        for group in e["blendShapeMaster"]["blendShapeGroups"]:
            self.exps[group["name"]] = group
            self.binds[group["name"]] = {}
            for b in group["binds"]:
                mesh = src["meshes"][b["mesh"]]
                nm = mesh["extras"]["targetNames"][b["index"]]
                self.binds[group["name"]][nm] = b["weight"]
            group["binds"] = []
        for group in e["secondaryAnimation"]["boneGroups"]:
            group.update(stiffiness=1.32, gravityPower=0.045, dragForce=0.52, hitRadius=0.007)
        e["secondaryAnimation"]["colliderGroups"] = [
            {
                "node": j,
                "colliders": [
                    dict(offset=dict(x=x / 1000, y=y / 1000, z=z / 1000), radius=r / 1000)
                    for x, y, z, r in l
                ],
            }
            for j, l in [
                (65, [(0, 57, 3, 70), (0, 9, 2, 59)]),
                (66, [(0, 21, 0, 38)]),
                (86, [(0, 5, -24, 77)]),
                (26, [(-100, 0, -32, 55)]),
                (85, [(100, 0, -32, 55)]),
            ]
        ]
        M = np.repeat(np.eye(4)[None], 90, axis=0)
        for j, node in enumerate(g["nodes"][:90]):
            nm = node["name"]
            par = next(n for n in g["nodes"] if j in n.get("children", []))
            p = np.array(B[nm]) * flip / 1000
            node["translation"] = (p - np.array(B.get(par["name"], [0] * 3)) * flip / 1000).tolist()
            M[J[nm], 3, :3] = -p
        g["skins"][0]["inverseBindMatrices"] = self.acc(M.reshape(-1, 16).astype("f"))

    def buf(self, d, target=None):
        idx = len(self.g["bufferViews"])
        v = dict(buffer=0, byteOffset=len(self.data), byteLength=len(d))
        if target:
            v["target"] = target
        self.g["bufferViews"].append(v)
        self.data.extend(d)
        self.data.extend(b"\0" * (-len(self.data) % 4))
        return idx

    def acc(self, a, pos=False, target=None):
        if a.ndim == 1:
            a = a[:, None]
        t = {1: "SCALAR", 2: "VEC2", 3: "VEC3", 4: "VEC4", 16: "MAT4"}[a.shape[1]]
        if not np.isfinite(a).all():
            raise RuntimeError("invalid data")
        i = len(self.g["accessors"])
        q = dict(
            bufferView=self.buf(a.tobytes(), target),
            count=len(a),
            type=t,
            componentType={"f": 5126, "H": 5123, "I": 5125}[a.dtype.char],
        )
        if pos:
            q.update(min=a.min(0).tolist(), max=a.max(0).tolist())
        self.g["accessors"].append(q)
        return i

    def img(self, path):
        if path in self.images:
            return self.images[path]
        i = self.images[path] = len(self.images)
        d = open(path, "rb").read()
        self.g["images"].append(
            dict(
                name=path.split(".")[0],
                bufferView=self.buf(d),
                mimeType="image/png" if d[:4] == b"\x89PNG" else "image/jpeg",
            )
        )
        self.g["textures"].append(dict(sampler=0, source=i))
        return i

    def mat(self, name, path, double=False):
        if name in self.mats:
            return self.mats[name]
        i = self.mats[name] = len(self.mats)
        ti = self.img(path)
        self.g["materials"].append(
            dict(
                name=name,
                alphaMode="OPAQUE",
                doubleSided=double,
                pbrMetallicRoughness=dict(
                    baseColorTexture=dict(index=ti),
                    baseColorFactor=[1, 1, 1, 1],
                    metallicFactor=0.0,
                    roughnessFactor=0.83,
                ),
            )
        )
        m = copy.deepcopy(V[0]["extensions"]["VRM"]["materialProperties"][1])
        m["name"] = name
        m["textureProperties"] = {"_MainTex": ti, "_ShadeTexture": ti}
        m["floatProperties"].update(
            _CullMode=0 if double else 2,
            _ShadeShift=-0.15,
            _ShadeToony=0.27,
            _IndirectLightIntensity=0.23,
            _LightColorAttenuation=0.32,
            _OutlineWidth=0.0,
            _RimFresnelPower=4.5,
        )
        m["vectorProperties"]["_ShadeColor"] = (
            [0.65, 0.54, 0.54, 1.0] if name != "Violet" else [0.9, 0.87, 0.92, 1.0]
        )
        self.e["materialProperties"].append(m)
        return i

    def add(self, name, x, t, uv, W, mat, N=None, targets={}, face=False):
        if N is None:
            N = normals(x, t)
        if getattr(self, "light", False) and name in ["Midnight • Original", "Bob & portrait", "Hands"]:
            from lite import shrink

            target = {"Midnight • Original": 15600, "Bob & portrait": 8450, "Hands": 2580}[name]
            x, t, sel = shrink(x, t, N, uv, target)
            uv, W, N = uv[sel], W[sel], N[sel]
        j, w = bind(W)
        a = {
            k: self.acc(r, k == "POSITION", 34962)
            for k, r in zip(
                ["POSITION", "NORMAL", "TEXCOORD_0", "JOINTS_0", "WEIGHTS_0"],
                [(x * flip / 1000).astype("f"), (unit(N) * flip).astype("f"), uv.astype("f"), j, w],
            )
        }
        assert (
            len(x) < 65535
            and len(x) == len(uv) == len(j) == len(N)
            and t.min() >= 0
            and t.max() < len(x)
        )
        p = dict(
            attributes=a, indices=self.acc(t.astype("H").ravel(), False, 34963), material=mat, mode=4
        )
        m = dict(name=name, primitives=[p])
        i = len(self.g["meshes"])
        used = []
        for nm, delta in targets.items():
            if np.max(abs(delta)) < 0.0001:
                continue
            idx = len(used)
            used.append(nm)
            p.setdefault("targets", []).append(
                dict(POSITION=self.acc((delta * flip / 1000).astype("f"), True, 34962))
            )
            for group, b in self.binds.items():
                if nm in b:
                    self.exps[group]["binds"].append(dict(mesh=i, index=idx, weight=float(b[nm])))
        if used:
            m.update(weights=[0.0] * len(used), extras=dict(targetNames=used))
        self.g["meshes"].append(m)
        self.g["scenes"][0]["nodes"].append(len(self.g["nodes"]))
        self.g["nodes"].append(dict(name=name, mesh=i, skin=0))
        self.e["firstPerson"]["meshAnnotations"].append(
            dict(mesh=i, firstPersonFlag="ThirdPersonOnly" if face else "Auto")
        )

    def save(self, path="test.vrm"):
        g = self.g
        g["buffers"] = [dict(byteLength=len(self.data))]
        js = json.dumps(g, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
        js += b" " * (-len(js) % 4)
        with open(path, "wb") as f:
            f.write(
                struct.pack("<4sIII4s", b"glTF", 2, 28 + len(js) + len(self.data), len(js), b"JSON")
                + js
                + struct.pack("<I4s", len(self.data), b"BIN\0")
                + self.data
            )
