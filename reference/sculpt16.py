Oear = np.array([76.0, 1513.5, -29.6])
deg = np.deg2rad(48)
Tear = np.array([[cos(deg), 0, -sin(deg)], [0, 1, 0], [sin(deg), 0, cos(deg)]])


def drift(x):
    return (x - Oear) @ Tear.T


def world_ear(x):
    return np.asarray(x) @ Tear + Oear


def ear_base(self):
    m = self.model
    x, N, t, uv, texture, _, _, h = m.M[1]
    x = x * F * 1000
    N = N * F
    # All UV islands sharing the same geometric point move together.
    v, j, rev = np.unique(x, axis=0, return_index=True, return_inverse=True)
    rev = rev.ravel()
    q = rev[t]
    edge = np.sort(np.vstack([q[:, [0, 1]], q[:, [1, 2]], q[:, [0, 2]]]), axis=1)
    edge = np.unique(edge, axis=0)
    S = sp.csr_matrix((np.ones(len(edge)), edge.T), shape=(len(v), len(v)))
    S = S + S.T
    S = sp.diags(1 / np.maximum(np.asarray(S.sum(axis=1)).ravel(), 1)) @ S
    c = drift(v)
    s, y, d = c.T
    limit = (
        grad(-19, -4, y)
        * grad(68, 52, y)
        * grad(-28, -10, d)
        * grad(26, 13, d)
        * grad(43, 24, s)
        * grad(-12, -2, s)
    )
    upper = (
        grad(29, 49, y)
        * grad(65, 52, y)
        * grad(-23, -2, s)
        * grad(33, 14, s)
        * grad(25, 9, d)
        * grad(-14, 2, d)
    )
    cover = np.maximum(limit, upper)
    w = v.copy()
    # Recess the original back plate, smooth the protrusion under the lobe.
    for _ in range(4):
        w += cover[:, None] * (S @ w - w) * 0.43
    w -= cover[:, None] * Tear[2, :] * (5.7 + 1.8 * grad(-2, 21, s))[:, None]
    earback = np.exp(
        -(((s + 5.0) / 7.7) ** 2) - ((y + 5.7) / 6.4) ** 2 - ((d + 5.0) / 8.2) ** 2
    ) * grad(-16.0, -9.0, s)
    w += earback[:, None] * [-0.8, 3.5, -0.12]
    wn = faceN(w, q)
    wn = unit(wn + 0.7 * (S @ wn - wn))
    nn = unit(N + cover[rev, None] * (wn[rev] - N))
    a = self.p(1)["attributes"]
    self.set(a["POSITION"], w[rev] * F / 1000)
    self.set(a["NORMAL"], nn * F)
    # Remove the little skin-coloured ledges from the old hair texture in UV space.
    vs = np.ascontiguousarray(np.c_[c[rev], N, np.zeros((len(x), 2))], "f")
    tt = np.ascontiguousarray(t, "i")
    uu = np.ascontiguousarray(uv, "f")
    col = np.array(texture[:, :, :3], order="C", copy=True)
    L.background16(col.shape[1], col.shape[0], len(tt), P(tt), P(uu), P(vs), P(col))
    self.data[self.g["images"][1]["bufferView"]] = save_png(col)


def earpath(t):
    knots = np.array(
        [
            [3, -7.15],
            [8.5, -4.8],
            [13, 1.8],
            [17.8, 8.7],
            [22.6, 16.5],
            [27.9, 27.3],
            [30.1, 37.1],
            [29.15, 46.6],
            [25.3, 52.2],
            [18.4, 55.25],
            [10.2, 54.3],
            [2.6, 51.4],
            [-3.1, 47.3],
            [-7.1, 40.8],
            [-8.9, 33.6],
            [-10.2, 24.5],
            [-12.1, 16.2],
            [-11.4, 9.7],
            [-9.8, 1.5],
            [-4.4, -5.1],
            [3, -7.15],
        ]
    )
    d = np.r_[0, np.cumsum(norm(np.diff(knots, axis=0)))]
    d /= d[-1]
    return CubicSpline(d, knots, bc_type="periodic")(t)


def earfield(s, y, rim, back=False):
    def g(x, w):
        return np.exp(-((x / w) ** 2))

    def spot(u, v, a, b, slant=0):
        return g(s - u - slant * (y - v), a) * g(y - v, b)

    base = 0.202 * y - 0.135 * s - 1.16 + 1.55 * spot(0, 1, 9.6, 6.5) + 1.65 * spot(-8, 31, 8, 17)
    if back:
        return base - 8.55 - 2.2 * spot(4, 12, 11, 17), np.full(len(s), 0.36)
    # rounded helix, scapha groove, forked antihelix, concha, tragus
    hel = grad(-1.0, 18.0, y) * grad(-7.0, 5.0, s) + 0.48 * grad(20.0, 37.0, y) * grad(6, -5, s)
    helix = hel * g(rim - 2.95, 2.9)
    groove = hel * g(rim - 6.2, 2.3)
    arc = 12.1 + 0.5 * (y - 20) - 0.023 * (y - 24) ** 2
    ridge = g(s - arc, 3.3) * g(y - 23, 15)
    branch = spot(9, 35, 2.6, 9, -0.85)
    inside = spot(10.4, 40, 7.3, 6, 0.4)
    hollow = spot(4, 18, 7.8, 10.1, 0.18)
    canal = spot(1, 19, 3.7, 4.25, 0.26)
    hook = spot(2.7, 28.5, 7.5, 2.7, -0.8)
    trag = spot(-3.6, 16.3, 3.4, 5.4, 0.3)
    antitr = spot(5.2, 9.6, 4.9, 3.1, 0.55)
    lobe = spot(3, 1, 9, 7, 0.25)
    front = (
        base
        + 3.05 * helix
        - 0.75 * groove
        + 1.63 * ridge
        + 1.08 * branch
        - 1.35 * inside
        - 3.93 * hollow
        - 1.47 * canal
        + 1.53 * hook
        + 2.16 * trag
        + 0.98 * antitr
    )
    q = (
        0.536
        + 0.13 * helix
        - 0.103 * groove
        + 0.051 * ridge
        + 0.056 * branch
        - 0.09 * inside
        - 0.15 * hollow
        - 0.136 * canal
        + 0.055 * hook
        + 0.101 * trag
        + 0.066 * antitr
    )
    q -= 0.032 * g(rim, 1.7) + 0.05 * grad(5, -7, y) + 0.02 * lobe
    return front, q


def model_ear(self):
    ear_base(self)
    n = 44 if self.small else 76
    A = earpath(np.arange(n) / n)
    center = np.array([8.0, 24.5])
    dist = norm(A - center)
    direction = (A - center) / dist[:, None]
    verts = []
    colors = []

    def ring(r, off=0, extra=0, mix=0, shade=0):
        points = center + (A - center) * r - direction * off
        s, y = points.T
        rim = dist * (1 - r) + off
        d, q = earfield(s, y, rim)
        b, k = earfield(s, y, rim, True)
        v = d + (b - d) * mix + extra
        verts.extend(world_ear(np.c_[s, y, v]))
        colors.extend(q + (k - q) * mix + shade)

    for r in np.linspace(0.042, 0.89, 9 if self.small else 16):
        ring(r)
    ring(0.935)
    ring(0.978, extra=-0.36)
    ring(0.996, extra=-0.94)
    ring(1.0, mix=0.28)
    ring(0.988, mix=0.57)
    ring(0.94, mix=0.84)
    for r in [0.76, 0.42, 0.16]:
        ring(r, mix=1.0)
    count = len(verts) // n
    t = grid(count, n)
    for k, i in enumerate([0, count - 1]):
        cen = len(verts)
        verts.append(np.mean(verts[n * i : n * (i + 1)], axis=0))
        colors.append(np.mean(colors[n * i : n * (i + 1)]))
        ids = n * i + np.arange(n)
        cap = np.c_[ids, np.roll(ids, -1), np.full(n, cen)]
        t = np.vstack([t, cap if k == 0 else cap[:, ::-1]])
    x = np.array(verts)
    N = faceN(x, t)
    self.ear = (x, t, N)
    # Seat the second stud just above the new edge. Both pivots of the dangler stay fixed.
    self.add("Sculpted helix", x, t, swatch(0, colors), N)


def polished(self):
    # Closed, rounded stud meshes with the original pins and both spring sections kept in place.
    idx = self.p(13)["attributes"]
    oldX = self.get(idx["POSITION"]) * F * 1000
    oldN = self.get(idx["NORMAL"]) * F
    offset = np.array([-0.86, 1.86, 1.45]) @ Tear
    parts = []
    ts = []
    ns = []
    uv = []
    oldUV = self.get(idx["TEXCOORD_0"])
    t = self.model.M[13][2]
    n = 0
    for i, (P0, rad) in enumerate(
        [
            ([76, 1513.5, -29.6], 4.4),
            ([82, 1514.8, -36.7], 2.75),
            ([78.68, 1515.1, -26.65], 0.65),
            ([83.4, 1515.9, -34.85], 0.45),
        ]
    ):
        if i > 1:
            u, l = (10, 6)
        elif self.small:
            u, l = (14, 9)
        else:
            u, l = (24, 14)
        a, b = np.meshgrid(np.arange(u) / u * 2 * pi, np.linspace(-pi * 0.5, pi * 0.5, l + 2)[1:-1])
        N = np.c_[(cos(b) * cos(a)).ravel(), sin(b).ravel(), (cos(b) * sin(a)).ravel()]
        N = np.vstack([N, [0.0, -1.0, 0.0], [0.0, 1.0, 0.0]])
        x = N * rad + P0 + (offset if i % 2 else 0)
        r = np.arange(u)
        base = np.c_[r, np.roll(r, -1), np.full(u, l * u)]
        top = np.c_[np.roll(r, -1) + (l - 1) * u, r + (l - 1) * u, np.full(u, l * u + 1)]
        T = np.vstack([grid(l, u), base, top])
        parts.append(x)
        ts.append(T + n)
        n += len(x)
        ns.append(N)
        uv.append(np.tile(oldUV[77 * i], (len(x), 1)))
    self.stud_count = n
    tt = t[(t >= 308).all(1)]
    ts.append(tt - 308 + n)
    self.set(self.p(13)["indices"], np.vstack(ts))
    self.set(idx["POSITION"], np.vstack(parts + [oldX[308:]]) * F / 1000)
    self.set(idx["NORMAL"], np.vstack(ns + [oldN[308:]]) * F)
    self.set(idx["TEXCOORD_0"], np.vstack(uv + [oldUV[308:]]))
    for k in ("JOINTS_0", "WEIGHTS_0"):
        v = self.get(idx[k])
        self.set(idx[k], np.vstack([np.tile(v[0], (n, 1)), v[308:]]))
