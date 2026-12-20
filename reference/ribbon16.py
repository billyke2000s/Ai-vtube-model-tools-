from fit16 import profile, samples
from scipy.ndimage import gaussian_filter1d, maximum_filter1d


def fitting(self):
    cache = "slices16" + self.post + ".npz"
    if not os.path.exists(cache):
        a, levels, r, w = samples(self.model, 120)
        assert r.min() > 10 and r.max() < 70
        np.savez(cache, a=a, levels=levels, r=r, w=w)
    else:
        a, levels, r, w = [np.load(cache)[k] for k in ["a", "levels", "r", "w"]]

    def filt(x, s):
        return gaussian_filter1d(x, s, axis=1, mode="wrap")

    rs = filt(r, 2.0)
    rs += np.maximum(0.0, filt(maximum_filter1d(r - rs, 3, axis=1, mode="wrap"), 0.95))
    rs = filt(rs, 1.65)
    rs += np.maximum(0, filt(maximum_filter1d(r - rs, 3, axis=1, mode="wrap"), 1.45))
    rs += 2.64
    rw = filt(w, 1.75)
    rw[:, :, 31] += 1 - rw[:, :, [11, 31, 32]].sum(2)
    rw = rw[:, :, [11, 31, 32]]

    def things(A, D):
        a0, d0 = np.broadcast_arrays(A, D)
        a1 = a0.ravel()
        d1 = d0.ravel()
        u = (a1 + pi) * len(a) / (2 * pi)
        s = np.floor(u).astype(int)
        p = u - s
        b = np.interp(d1, levels, np.arange(len(levels)))
        q = np.minimum(np.floor(b).astype(int), len(levels) - 2)
        v = b - q

        def lerp(x):
            h = x.ndim - 2
            f = p.reshape((-1,) + (1,) * h)
            g = v.reshape((-1,) + (1,) * h)
            return (1 - g) * ((1 - f) * x[q, s % len(a)] + f * x[q, (s + 1) % len(a)]) + g * (
                (1 - f) * x[q + 1, s % len(a)] + f * x[q + 1, (s + 1) % len(a)]
            )

        return lerp(rs).reshape(a0.shape), lerp(rw).reshape((*a0.shape, 3))

    def where(A, D, extra=0):
        R, W = things(A, D)
        return ft((-5 + (R + extra) * sin(A), profile(A, D), -44 + (R + extra) * cos(A)))

    return where, things


def collar(self):
    c = Piece(self.small)
    where, things = fitting(self)
    n = 64 if c.small else 100
    a = np.linspace(-pi, pi, n, endpoint=False)
    # Tubular rolled edges, satin weave, silver inlay and black velvet binding
    layers = [
        (-8.15, -1.55, 0.17),
        (-8.83, -0.46, 0.09),
        (-8.66, 0.27, 0.25),
        (-7.94, 0.48, 0.26),
        (-7.15, 0.48, 0.36),
        (-6.5, 0.38, 0.57),
        (-5.4, 0.38, 0.62),
        (-3.0, 0.5, 0.40),
        (0.8, 0.64, 0.49),
        (3.8, 0.52, 0.61),
        (5.6, 0.41, 0.72),
        (6.7, 0.41, 0.61),
        (7.45, 0.45, 0.38),
        (8.16, 0.60, 0.36),
        (8.8, 0.2, 0.15),
        (8.75, -0.65, 0.14),
        (8.1, -1.52, 0.11),
        (4, -1.56, 0.14),
        (-3, -1.56, 0.14),
    ]
    if c.small:
        layers = [layers[i] for i in (0, 1, 2, 4, 6, 7, 9, 10, 12, 14, 16, 18)]
    D, plus, tone = np.asarray(layers).T
    X = where(a[None, :], D[:, None], plus[:, None])
    T = grid(len(D) + 1, n, reverse=True) % (len(D) * n)
    N = faceN(X.reshape(-1, 3), T).reshape(len(D), n, 3)
    if N[4, n // 2, 2] < 0:
        T = T[:, ::-1]
        N = -N
    velv = 0.07 * cos(16 * a) + 0.021 * cos(25 * a + 0.5) + 0.039 * cos(5 * a) + 0.055 * cos(a)
    c.add(X, T, N, mat=5, v=(tone[:, None] + velv[None, :]).ravel())
    for level in [7.17, -7.17]:
        line = where(a, level, 0.785)
        c.tube(line, 0.58, up=ex[1], loop=True, m=5 if c.small else 7)
    # Crystal setting follows the neck, with a silver filigree frame.
    mid = where(0.0, 0.0, 1.42)
    b = axes(z=(0, 0.265, 1))

    def w(x, y, z):
        return path(mid, b, x, y, z)

    c.star(w(0, 0, 0.8), b, 16.4, 14.8, 3.15, 0.48)
    c.cabochon(w(0, 0, 3.05), b, 6.16, 9.33, 3.3, 10, 0.33, 4)
    for s in (-1, 1):
        c.bead(w(0, 12.35 * s, 1.68), 1.19, u=8, l=5)
        for sy in [-1, 1]:
            ctrl = np.array(
                [
                    [3.95, 7.9, 2.2],
                    [7.65, 5.9, 2.5],
                    [10.7, 2.8, 2.6],
                    [14.4, 1.25, 2.28],
                    [18.6, 2.45, 2.8],
                    [18.6, 5.48, 2.24],
                    [15.94, 5.14, 2.21],
                    [16, 3.57, 2.65],
                ]
            )
            # S-shaped silver scrolls taper around the gemstone
            curve = CubicSpline(np.arange(len(ctrl)), ctrl)(
                np.linspace(0, len(ctrl) - 1, 12 if c.small else 19)
            )
            x, y, z = curve.T
            pts = w(x * s, y * sy, z)
            c.tube(pts, np.linspace(0.82, 0.45, len(x)), up=b[2], m=5 if c.small else 7)
            c.bead(pts[-1], 0.78, u=6, l=4)
        c.bead(w(s * 9.11, 0, 3.08), 1.55, u=8, l=5)
        # Small diamond rivets, aligned with the ribbon as it runs behind the neck.
        for i2, az in enumerate([0.45, 0.723, 1.07, 1.52, 2.09, 2.52]):
            az *= s
            p = where(az, 0, 1.26)
            orient = axes(
                x=where(az + 0.034, 0) - where(az - 0.034, 0),
                z=np.cross(where(az + 0.034, 0) - where(az - 0.034, 0), where(az, 2) - where(az, -2)),
            )
            if i2 % 2 == 0:
                c.star(p, orient, 2.95, 4.63, 1.6, 0.44)
            else:
                c.bead(p, 1.46, u=8, l=5)
    x, t, u, N = c.get()
    az = np.arctan2(x[:, 0] + 5, x[:, 2] + 44)
    delta = x[:, 1] - profile(az)
    weight = things(az, delta / (profile(az, 1) - profile(az)))[1]
    # Keep the centre setting rigid, blending back into the ribbon over each side.
    fade = grad(21, 13, abs(x[:, 0] + 5)) * grad(-8, 7, x[:, 2])
    weight = weight + (things(0.0, 0.0)[1] - weight) * fade[:, None]
    joints = np.tile([11, 31, 32, 0], (len(x), 1))
    weights = np.c_[weight, np.zeros(len(x))]
    weights[weights < 1e-6] = 0
    weights /= weights.sum(1, keepdims=True)
    joints[weights == 0] = 0
    storepart(self, "Violet Velvet Choker", c, (joints, weights), False)
