from anatomy import bundle, sp, cKDTree


def construct(mm):
    x, t, W, j, r, J, body, mid = bundle(mm)
    # Work on seam-welded model coordinates so the torso, neck and face retain common vertex trajectories
    a, y, z = x.T
    dx = a + 6
    rad = abs(dx)
    edge = np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [0, 2]]])
    i, jj = edge.T
    lens = np.linalg.norm(x[i] - x[jj], axis=1)
    M = sp.csr_matrix((np.clip(1 / np.maximum(lens, 3), 0.037, 0.27), (i, jj)), shape=(len(x), len(x)))
    M = M + M.T
    M = sp.diags(1 / np.maximum(np.array(M.sum(1)).ravel(), 0.01)) @ M

    def lap(A, count, amount):
        for i in range(count):
            A = A + amount[:, None] * (M @ A - A)
        return A

    active = body.astype(float) * grad(1342, 1373, y) * grad(1455, 1436, y) * grad(91, 52, rad)
    active *= grad(-128, -80, z) * (1 - grad(1403, 1431, y) * grad(-4, 42, z))
    active *= 1 - grad(0.001, 0.04, W[:, [name.startswith("hair") for name in J]].sum(1))
    # Sweep the throat into the under-jaw and soften the hard horizontal shoulder break.
    Y = x.copy()
    front = grad(-74, -13, z) * grad(77, 26, rad)
    hollow = np.exp(-(((y - 1381) / 20) ** 2)) * grad(-14, 26, z)
    rise = grad(1394, 1427, y) * grad(-78, -25, z) * grad(41, -20, z)
    change = -14.7 * hollow + 19.2 * rise
    Y[:, 2] += grad(93, 29, rad) * active * change
    Y[:, 0] += dx * 0.055 * active * grad(1407, 1425, y) * grad(31, 0, z)
    Y[:, 1] -= (
        4.5 * grad(1369, 1404, y) * grad(1448, 1426, y) * grad(83, 35, rad) * active * grad(20, -20, z)
    )
    Y = lap(Y, 3, 0.225 * active)
    # Smoothly distribute head rotation along the neck and isolate the throat from sleeve/shoulder motion
    mask = grad(1328, 1372, y) * grad(1455, 1436, y) * grad(99, 53, rad) * grad(-124, -99, z) * body
    mask *= 1 - grad(0.001, 0.03, W[:, [name.startswith("hair") for name in J]].sum(1))
    upper = grad(1345, 1415, y)
    skull = grad(1393, 1463, y)
    under = grad(-19, 15, z) * grad(1413, 1433, y)
    skull = 1 - (1 - skull) * (1 - under)
    weights = np.zeros_like(W)
    weights[:, J["upperChest"]] = (1 - upper) * (1 - skull)
    weights[:, J["neck"]] = upper * (1 - skull)
    weights[:, J["head"]] = skull
    weights = W + mask[:, None] * (weights - W)
    idx = np.where(mask > 0)[0]
    subset = [
        J[k]
        for k in (
            "upperChest",
            "neck",
            "head",
            "leftShoulder",
            "rightShoulder",
            "chest",
            "leftUpperArm",
            "rightUpperArm",
        )
    ]
    weights[:, subset] = lap(weights[:, subset], 3, 0.44 * mask)
    weights[weights < 0.00001] = 0
    idx4 = np.argsort(-weights, axis=1, kind="stable")[:, :4]
    wt = np.take_along_axis(weights, idx4, axis=1)
    wt /= wt.sum(1, keepdims=True)
    idx4[wt == 0] = 0
    tri = Y[t]
    fac = unit(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]))
    avg = np.zeros_like(Y)
    for k in range(3):
        np.add.at(avg, t[:, k], fac)
    avg = unit(lap(unit(avg), 2, 0.62 * np.ones(len(x))))
    return x, Y, avg, idx4, wt, active, mask, body


def throat(self):
    mm = self.model
    if not hasattr(throat, "master"):
        ref = mm if not self.small else Model(read("Midnight_Violet_v13.vrm"))
        throat.master = construct(ref)
        throat.tree = cKDTree(throat.master[0])
    s, Y, nn, idx4, wt, active, mask, body = throat.master
    params = {}
    for i in (0, 1, 2, 4):
        x, n, t, uv, tex, _, _, h = mm.M[i]
        coords = x * F * 1000
        dist, ix = throat.tree.query(coords)
        assert dist.max() < 0.001
        pos = Y[ix]
        normals = unit(n * F + (nn[ix] - n * F) * active[ix, None])
        jj = h["JOINTS_0"].copy()
        ww = h["WEIGHTS_0"].copy()
        ok = mask[ix] > 0
        jj[ok] = idx4[ix[ok]]
        ww[ok] = wt[ix[ok]]
        A = self.p(i)["attributes"]
        self.set(A["POSITION"], pos * F / 1000)
        self.set(A["NORMAL"], normals * F)
        self.set(A["JOINTS_0"], jj)
        self.set(A["WEIGHTS_0"], ww)
        params[i] = np.ascontiguousarray(np.c_[pos, normals, body[ix], active[ix]], "f")
    if "neck_skin" in globals():
        neck_skin(self, params)


Rev.throat = throat


def neck_skin(self, params):
    lib14 = ct.CDLL("./skin14.so")
    model = self.model
    for texid, ids in [(0, [0]), (1, [1, 2])]:
        src = model.T[texid]
        n = 0
        ts = []
        vs = []
        uv = []
        for i in ids:
            t = model.M[i][2]
            ts.append(t + n)
            vs.append(params[i])
            uv.append(model.M[i][3])
            n += len(params[i])
        ts = np.ascontiguousarray(np.vstack(ts), "i")
        uv = np.ascontiguousarray(np.vstack(uv), "f")
        vs = np.ascontiguousarray(np.vstack(vs), "f")
        col = np.array(src[:, :, :3], order="C", copy=True)
        lib14.neckshade(col.shape[1], col.shape[0], len(ts), P(ts), P(uv), P(vs), P(col))
        self.data[self.g["images"][texid]["bufferView"]] = save_png(col)
