"""Fit the closed collar in the posed neck region. Coordinates in display mm."""

import numpy as np
from collar16 import hit
from jeweller import Piece, axes, ex, faceN, ft, grad, grid, path
from numpy import cos, pi, sin
from scipy.interpolate import CubicSpline
from scipy.ndimage import gaussian_filter1d, maximum_filter1d


def line(a):
    return 1424.1 + 5.95 * sin(a) ** 2 + 1.3 * (1 - cos(a))


def fit(model):
    f = hit(model)
    n = 160
    a = np.linspace(-pi, pi, n, endpoint=False)
    levels = np.linspace(-8, 8, 9)
    r = np.empty((len(levels), n))
    W = np.empty((*r.shape, 3))
    for j, h in enumerate(levels):
        for i, u in enumerate(a):
            ds, w = f(u, line(u) + h)
            assert len(ds) > 0 and 30 < ds[0] < 60, (u, h, ds)
            r[j, i] = ds[0]
            wei = w[0, [11, 31, 32]]
            W[j, i] = wei / wei.sum()

    def smooth(A, k):
        return gaussian_filter1d(A, k, axis=1, mode="wrap")

    fit0 = smooth(gaussian_filter1d(r, 0.67, axis=0, mode="nearest"), 3.0)
    # Keep the inner face close but outside the underlying neck. Round the steep
    # shoulder and add a little extra room around the rear lower edge.
    fit0 += smooth(maximum_filter1d(np.maximum(0.0, r - fit0), 5, axis=1, mode="wrap"), 1.5)
    fit0 += 2.15
    W = smooth(W, 1.45)

    def sample(U, H):
        U, H = np.broadcast_arrays(U, H)
        a = (U + pi) * n / (2 * pi)
        lo = np.floor(a).astype(int)
        b = np.clip((H + 8) * 0.5, 0, 8)
        l = np.minimum(b.astype(int), 7)

        def at(A):
            new = (...,) + (None,) * (A.ndim - 2)
            t = (a - lo)[new]
            v = (b - l)[new]

            def interp(q):
                return A[q, lo % n] * (1 - t) + A[q, (lo + 1) % n] * t

            return interp(l) * (1 - v) + interp(l + 1) * v

        return at(fit0), at(W)

    def where(U, H, dr=0):
        radius = sample(U, H)[0] + dr
        return ft((-5 + radius * sin(U), line(U) + H, -44 + radius * cos(U)))

    return where, sample


def make(model, small):
    c = Piece(small)
    where, sample = fit(model)
    n = 80 if small else 128
    a = np.linspace(-pi, pi, n, endpoint=False)
    # One connected closed shell. Every ring, including the back, has the same
    # sample count. The last quad in each row wraps to vertex 0 of that row.
    layers = [
        (-7.15, -1.42, 0.10),
        (-7.92, -0.55, 0.16),
        (-7.68, 0.19, 0.23),
        (-7.25, 0.37, 0.22),
        (-6.6, 0.43, 0.28),
        (-5.9, 0.35, 0.60),
        (-4.8, 0.33, 0.59),
        (-2.5, 0.40, 0.39),
        (0, 0.51, 0.52),
        (3, 0.47, 0.65),
        (4.9, 0.4, 0.71),
        (5.87, 0.4, 0.55),
        (6.6, 0.41, 0.34),
        (7.22, 0.48, 0.27),
        (7.85, 0.11, 0.18),
        (7.8, -0.62, 0.12),
        (7.12, -1.38, 0.10),
        (3.5, -1.44, 0.12),
        (-2.6, -1.44, 0.12),
    ]
    if small:
        layers = [layers[j] for j in (0, 1, 2, 4, 5, 6, 8, 10, 12, 14, 15, 16, 18)]
    H, D, V = np.asarray(layers).T
    X = where(a[None, :], H[:, None], D[:, None])
    T = grid(len(H) + 1, n, reverse=True) % (len(H) * n)
    N = faceN(X.reshape(-1, 3), T).reshape(len(H), n, 3)
    if N[4, n // 2, 2] < 0:
        T = T[:, ::-1]
        N = -N
    velvet = 0.039 * cos(16 * a) + 0.019 * cos(25 * a + 0.5) + 0.043 * cos(5 * a) + 0.04 * cos(a)
    c.add(X, T, N, mat=5, v=(V[:, None] + velvet[None, :]).ravel())
    for level in [6.45, -6.45]:
        c.tube(where(a, level, 0.68), 0.56, up=ex[1], loop=True, m=5 if small else 7)
    # Keep the top of the crystal below the jaw. Scrolls turn with the neck.
    mid = where(0.0, -2.1, 1.6)
    b = axes(z=(0, 0.255, 1))

    def w(x, y, z):
        return path(mid, b, x, y, z)

    c.star(w(0, 0, 0.72), b, 14.9, 13.7, 3.12, 0.46)
    c.cabochon(w(0, 0, 3.0), b, 5.93, 9.20, 3.37, 12, 0.34, 4)
    for s in (-1, 1):
        c.bead(w(0, 11.70 * s, 1.73), 1.15, u=8, l=5)
        for sy in [-1, 1]:
            ctrl = np.array(
                [
                    [4.0, 7.7, 2.2],
                    [7.65, 5.9, 2.5],
                    [10.7, 2.8, 2.6],
                    [14.4, 1.25, 2.28],
                    [18.6, 2.45, 2.8],
                    [18.6, 5.48, 2.24],
                    [15.94, 5.14, 2.21],
                    [16, 3.57, 2.65],
                ]
            )
            curve = CubicSpline(np.arange(len(ctrl)), ctrl)(
                np.linspace(0, len(ctrl) - 1, 14 if small else 23)
            )
            x, y, z = curve.T
            p0 = w(x * s, y * sy, z)
            pts = p0 + (where(x * s / 48.0, y * sy * 0.82 - 0.51, z) - p0) * grad(6, 16, x)[:, None]
            c.tube(pts, np.linspace(0.79, 0.42, len(x)), up=b[2], m=5 if small else 7)
            c.bead(pts[-1], 0.74, u=6, l=4)
        c.bead(w(s * 9.11, 0, 3.08), 1.4, u=8, l=5)
        for i, az in enumerate([0.551, 0.785, 1.07, 1.42, 1.78, 2.13, 2.49, 2.81]):
            az *= s
            p = where(az, 0, 1.27)
            dx = where(az + 0.035, 0) - where(az - 0.035, 0)
            dy = where(az, 2) - where(az, -2)
            orient = axes(x=dx, z=np.cross(dx, dy))
            if i % 2 == 0:
                c.star(p, orient, 2.70, 4.15, 1.4, 0.44)
            else:
                c.bead(p, 1.27, u=8, l=5)
    # The clasp bridges the rear centre without creating an opening in the band.
    p = where(pi, 0, 1.4)
    B = axes(x=(-1, 0, 0), z=(0, 0.48, -1))
    c.star(p, B, 5.7, 6.15, 1.5, 0.61)
    c.cabochon(path(p, B, 0, 0, 1.57), B, 2.7, 3.18, 1.9, 8, 0.09)
    x, t, u, N = c.get()
    az = np.arctan2(x[:, 0] + 5, x[:, 2] + 44)
    d = x[:, 1] - line(az)
    wt = sample(az, d)[1]
    fade = grad(21, 11, abs(x[:, 0] + 5)) * grad(-7, 3, x[:, 2])
    # Jewellery should not distort under neck turns. Keep the underlying ribbon skin intact.
    fade[: n * len(H)] = 0
    wt = wt + (sample(0.0, -2.1)[1] - wt) * fade[:, None]
    joints = np.tile([11, 31, 32, 0], (len(x), 1))
    weights = np.c_[wt, np.zeros(len(x))]
    weights[weights < 1e-6] = 0
    weights /= weights.sum(1, keepdims=True)
    joints[weights == 0] = 0
    return x, t, u, N, joints, weights, n, len(H)
