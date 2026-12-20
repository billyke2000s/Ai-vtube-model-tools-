def oral(self):
    g = self.g
    mo = self.model
    v = self.v
    # Separate natural arches with wider central incisors, shorter laterals and cupped canines.
    zlib = ct.CDLL("./surface13.so")
    tex = np.empty((256, 1024, 3), dtype="B")
    zlib.enamel(1024, 256, P(tex))
    mi = self.addmat("Enamel", save_png(tex), 5)
    for base in [0, 1]:
        m = base + 10
        p = self.p(m)
        p["material"] = mi
        verts = []
        faces = []
        uv = []
        normal = []
        intervals = [[0, 6.35, 11.22, 15.63, 19.14], [0, 4.88, 9.93, 14.55, 18.1]][base]
        k = 1 if base == 0 else -1
        for j in range(8):
            r = 3 - j if j < 4 else j - 4
            s = -1 if j < 4 else 1
            l, h = intervals[r : r + 2]
            cen = (l + h) / 2 * s
            a, q = np.meshgrid([-1, -0.77, -0.31, 0.28, 0.77, 1], [0.0, 0.09, 0.28, 0.61, 1.0])
            a = a.ravel()
            q = q.ravel()
            tip = 1 - grad(0, 0.18, q)
            w = (h - l) * 0.5
            # contact shoulders touch at the widest part of each tooth
            x = cen + a * (w + 0.035 - 0.025 * tip - 0.04 * q**3)
            fall = 0.24 * a**4 + 0.11 * a * a + 0.085 * a * s
            if r == 2:
                fall += 0.66 * abs(a) ** 1.7 - 0.28
            if r == 0:
                fall *= 0.73
            h0 = (1460.27 if not base else 1457.69) + k * (
                [0, 0.42, 0.47, 1.03][r] + 0.12 * (x / 13) ** 2 + 0.085 * s
            )
            y = h0 + k * (0.065 * a * s + fall * tip + q * (8.9 if base == 0 else 7.5))
            z = (
                66.1
                - (x / 18) ** 2 * 11.1
                + 0.035 * x
                - 0.41 * a * a
                - 0.15 * a**6
                - 0.45 * (q - 0.32) ** 2
                - 0.19 * tip
                - (6.5 if base else 0)
            )
            verts.append(np.c_[x - 21, y, z])
            uv.append(np.c_[(j + 0.5 + 0.42 * a) / 8, (base + 0.08 + 0.84 * q) / 2])
            ix = np.arange(30).reshape(5, 6)[:-1, :-1].ravel() + 30 * j
            t = np.vstack([np.c_[ix, ix + 1, ix + 6], np.c_[ix + 1, ix + 7, ix + 6]])
            faces.append(t if not base else t[:, ::-1])
            normal.append(
                unit(np.c_[0.063 * x + 0.32 * a, -k * (0.18 * tip - 0.14 * q), np.ones_like(a)])
            )
        A = p["attributes"]
        pt = np.vstack(verts)
        self.set(A["POSITION"], pt * F / 1000)
        self.set(A["NORMAL"], np.vstack(normal) * F)
        self.set(A["TEXCOORD_0"], np.vstack(uv))
        self.set(p["indices"], np.vstack(faces))
        for tag in ["JOINTS_0", "WEIGHTS_0"]:
            self.set(A[tag], np.tile(self.get(A[tag])[0], (len(pt), 1)))
        for target in p.get("targets", []):
            a = target["POSITION"]
            assert np.ptp(self.get(a), axis=0).max() < 1e-5
            self.set(a, np.tile(self.get(a)[0], (len(pt), 1)))
    # Keep paired lip loops and their oral lining perfectly matched at their outer edge
    for m in [2, 4, 9]:
        p = self.p(m)
        x = self.get(p["attributes"]["POSITION"]) * F * 1000
        if m in (4, 9):
            A = x[:, 0] + 21
            y = x[:, 1]
            # taper the outer lip crease and inlet into the surrounding cheek
            rim = grad(12.8, 20.75, abs(A)) * grad(26.5, 21, abs(A)) * grad(6.0, 0.25, abs(y - 1462.57))
            x[:, 2] -= rim * np.where(A < 0, 2.6, 1.7)
            # Close subpixel gaps while keeping the independent opening loops.
            ring = self.get(self.p(9)["attributes"]["POSITION"])[:76] * F * 1000
            from_index = 0 if m == 9 else 572
            assert (
                np.max(
                    abs(
                        self.get(p["attributes"]["POSITION"])[from_index : from_index + 76] * F * 1000
                        - ring
                    )
                )
                < 0.00001
            )
            x[from_index + 39 : from_index + 76, 1] = (
                ring[37:0:-1, 1] + 0.285 * (1 - (ring[37:0:-1, 0] + 21) ** 2 / 20.6**2) ** 0.65
            )
            if m == 9:
                x[76:152, 0] = -21 + 0.966 * (x[:76, 0] + 21)
                x[76:152, 2] = x[:76, 2] - 4.12
                x[152:228, 0] = -21 + 1.06 * (x[:76, 0] + 21)
            self.set(p["attributes"]["POSITION"], x * F / 1000)
        for n, t in zip(self.m[m]["extras"]["targetNames"], p["targets"]):
            idx = t["POSITION"]
            D = self.get(idx) * F * 1000
            if n.startswith("mouthSmile"):
                sign = 1 if "Left" in n else -1
                dist = D[:, 1] / 8.2
                a = x[:, 0] + 21
                if m == 9:
                    a = np.resize(a[:76], len(a))
                    a[-1] = 0.0
                r = sign * a / 20.6
                # Sculpt a more deeply curved upper and lower lip with anchored centre
                lift = grad(-0.05, 1, r)
                D[:, 0] *= 0.76 + 0.24 * lift
                D[:, 1] *= 0.62 + 0.45 * lift
                D[:, 2] *= 0.78
            elif n.startswith("mouthFrown"):
                D[:, 1] *= 1.24
            elif n == "jawOpen":
                D[:, 1] = np.where(D[:, 1] > 0, D[:, 1] * 1.12, D[:, 1] * 0.91)
            elif n == "mouthPucker":
                D[:, 1] = np.where(D[:, 1] > 0, D[:, 1] * (-2.52), D[:, 1] * 2.9)
            elif n == "mouthFunnel":
                D[:, 1] = np.where(D[:, 1] > 0, D[:, 1] * (-1.04), D[:, 1] * 1.54)
            else:
                continue
            if n in ("mouthFunnel", "mouthPucker"):
                xa = abs(x[:, 0] + 21)
                if m == 9:
                    xa = np.r_[np.tile(xa[:76], 3), 0.0]
                dd = grad(6, 17, xa) * grad(27, 21, xa) * np.minimum(1, abs(D[:, 0]) / 4.4)
                D[:, 1] -= (2.25 if n == "mouthFunnel" else 1.59) * dd
            self.set(idx, D * F / 1000)
    groups = v["blendShapeMaster"]["blendShapeGroups"]

    def preset(name, **kw):
        grp = next((b for b in groups if b["name"] == name), None)
        if not grp:
            grp = {"name": name, "presetName": "unknown", "materialValues": [], "isBinary": False}
            groups.append(grp)
        grp["binds"] = []
        for i, me in enumerate(self.m):
            for ix, key in enumerate(me.get("extras", {}).get("targetNames", [])):
                fam = key.removesuffix("Left").removesuffix("Right")
                value = kw.get(key, kw.get(fam, 0))
                if value:
                    grp["binds"].append(dict(mesh=i, index=ix, weight=float(value)))

    preset(
        "Joy", mouthSmile=95, mouthUpperUp=27, eyeSquint=39, cheekSquint=67, jawOpen=17, browOuterUp=11
    )
    preset("Fun", mouthSmile=82, mouthDimple=10, eyeSquint=20, cheekSquint=43, browOuterUp=22)
    preset("Smile", mouthSmile=98, cheekSquint=56, eyeSquint=19)
    preset("Grin", mouthSmile=100, cheekSquint=68, eyeSquint=36, mouthUpperUp=48, jawOpen=26)
    preset(
        "Laugh",
        mouthSmile=99,
        jawOpen=66,
        mouthUpperUp=47,
        cheekSquint=85,
        eyeSquint=76,
        browOuterUp=42,
    )
    preset(
        "Smirk",
        mouthSmileLeft=88,
        mouthSmileRight=19,
        mouthDimpleLeft=27,
        browOuterUpLeft=65,
        cheekSquintLeft=50,
        eyeSquintLeft=25,
    )
    preset("Pout", mouthPucker=48, mouthFrown=74, browInnerUp=55, mouthShrugLower=5)
    preset("Sad", mouthFrown=90, browInnerUp=100, eyeSquint=20, jawOpen=8)
    preset("A", jawOpen=56, mouthStretch=10, mouthUpperUp=9)
    preset("E", mouthSmile=38, mouthStretch=55, jawOpen=22, mouthUpperUp=24)
    preset("I", mouthStretch=60, jawOpen=15, mouthSmile=20)
    preset("O", jawOpen=42, mouthFunnel=69)
    preset("U", jawOpen=13, mouthPucker=88)
    # Match the inner edge to face deformations that reach as far as the lips.
    face_keys = self.m[4]["extras"]["targetNames"]
    lining = self.m[9]
    lk = lining["extras"]["targetNames"]
    for n in ("cheekPuff", "noseSneerLeft", "noseSneerRight"):
        fi = face_keys.index(n)
        motion = self.get(self.p(4)["targets"][fi]["POSITION"])[572:648]
        delta = np.vstack([motion, motion, 0.6 * motion, [0, 0, 0]])
        row = copy.deepcopy(g["accessors"][self.p(9)["targets"][0]["POSITION"]])
        row["bufferView"] = len(self.data)
        self.data.append(b"")
        g["bufferViews"].append(dict(buffer=0, target=34962))
        code = len(g["accessors"])
        g["accessors"].append(row)
        self.set(code, delta)
        self.p(9)["targets"].append({"POSITION": code})
        lining["weights"].append(0.0)
        lk.append(n)
        for group in groups:
            fo = next((b for b in group["binds"] if b["mesh"] == 4 and b["index"] == fi), None)
            if fo:
                group["binds"].append(dict(mesh=9, index=len(lk) - 1, weight=fo["weight"]))


Rev.mouth = oral
