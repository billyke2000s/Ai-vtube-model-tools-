from violet16 import *


def mix(x, y, t):
    return x * (1 - t) + y * t


def axes(x=(1, 0, 0), z=(0, 0, 1), roll=0):
    n = unit(np.array(z, dtype=float))
    r = unit(np.cross(n, x))
    u = np.cross(r, n)
    return np.array([u * cos(roll) + r * sin(roll), r * cos(roll) - u * sin(roll), n])


def ft(a):
    return np.stack(np.broadcast_arrays(*a), axis=-1)


def circular(n):
    return np.arange(n) / n * 2 * pi


def path(ctr, frame, x=0, y=0, z=0):
    return np.array(ctr) + ft((x, y, z)) @ frame


ex = np.eye(3)


class Piece:
    def __init__(self, mobile=False):
        self.small = mobile
        self.n = 0
        self.parts = []

    def add(self, X, T, N=None, mat=1, v=None):
        x = X.reshape(-1, 3)
        if N is None:
            N = faceN(x, T)
        N = unit(N.reshape(-1, 3))
        if v is None:
            nx, ny, nz = N.T
            band = ny + 0.23 * nx + 0.10 * nz
            h1 = np.exp(-(((band - 0.58) / 0.225) ** 2))
            h2 = np.exp(-(((band + 0.67) / 0.145) ** 2))
            h3 = np.exp(-(((nx - 0.54 * ny + 0.65 * nz) / 0.26) ** 2))
            h4 = np.exp(-(((band + 0.19) / 0.12) ** 2))
            v = np.clip(
                0.49
                + 0.185 * ny
                + 0.116 * nz
                + 0.092 * nx
                + 0.38 * h1
                + 0.32 * h2
                + 0.195 * h3
                - 0.28 * h4,
                0.07,
                1,
            )
        uv = swatch(mat, np.broadcast_to(v, (len(x),)))
        self.parts.append((x, T + self.n, N, uv))
        self.n += len(x)

    def get(self):
        x, t, n, u = [np.vstack([b[i] for b in self.parts]) for i in range(4)]
        assert np.isfinite(x).all() and np.isfinite(n).all()
        return x, t, u, n

    def tube(self, p, r, mat=1, v=None, up=(0, 0, 1), m=None, loop=False, caps=True):
        if m is None:
            m = 6 if self.small else 9
        p = np.array(p)
        a = circular(m)
        tang = unit(np.roll(p, -1, 0) - np.roll(p, 1, 0) if loop else np.gradient(p, axis=0))
        dx = unit(np.cross(tang, up))
        dy = unit(np.cross(dx, tang))
        dn = dx[:, None, :] * cos(a)[None, :, None] + dy[:, None, :] * sin(a)[None, :, None]
        px = p[:, None, :] + np.asarray(r).reshape(-1, 1, 1) * dn
        if loop:
            ts = grid(len(p) + 1, m) % (m * len(p))
        else:
            ts = grid(len(p), m)
            if caps:
                ends = np.array([[0, j, j + 1] for j in range(1, m - 1)])
                ts = np.vstack([ts, ends, ends[:, ::-1] + (len(p) - 1) * m])
        self.add(px, ts, dn, mat, v)

    def bead(self, pos, r, mat=1, v=None, u=10, l=6):
        if self.small:
            u = max(5, u - 3)
            l = max(3, l - 2)
        a, b = np.meshgrid(circular(u), np.linspace(-pi / 2 + 0.05, pi / 2 - 0.05, l))
        N = ft((cos(b) * cos(a), sin(b), cos(b) * sin(a)))
        x = N * r + pos
        ts = grid(l, u)
        e = np.array([[0, j, j + 1] for j in range(1, u - 1)])
        ts = np.vstack([ts, e, e[:, ::-1] + (l - 1) * u])
        self.add(x, ts, N, mat, v)

    def cabochon(self, pos, frame, rx, ry, z0, n=10, tip=0.0, mat=4):
        # Multi-facet rose cut, silver bezel and a dark inset.
        s = frame[2]
        theta = circular(n) + pi / 2

        def ring(a, r, z):
            return path(pos, frame, rx * r * cos(a) * (1 - tip * abs(sin(a))), ry * r * sin(a), z)

        self.tube(
            ring(theta, 1.055, 0.1 * z0),
            max(0.355, 0.14 * rx),
            up=s,
            loop=True,
            m=6 if self.small else 8,
        )
        m = ring(theta, 1.0, 0)
        p = ring(theta + pi / n, 0.67, 0.74 * z0)
        k = ring(theta, 0.45, z0)
        base = ring(theta, 0.89, -0.46 * z0)

        def tri(points, values, mat):
            pt = np.stack(points, axis=1).reshape(-1, 3)
            idx = np.arange(len(pt)).reshape(-1, 3)
            self.add(pt, idx, mat=mat, v=np.array(values).reshape(-1))

        var = (np.arange(n) * 0.613) % 1
        ahead = lambda a: np.roll(a, -1, 0)

        def facets(a, b, c, col, material=mat):
            vs = np.clip(np.c_[col, col - 0.13, col + 0.12], 0, 1)
            tri((a, b, c), vs, material)

        facets(base, ahead(base), m, 0.1 + 0.21 * var, 2)
        facets(m, ahead(base), ahead(m), 0.15 + 0.12 * var, 2)
        facets(m, ahead(m), p, 0.18 + 0.31 * var + 0.30 * np.maximum(0, -sin(theta)))
        facets(p, ahead(m), ahead(p), 0.37 + 0.5 * var)
        facets(p, ahead(p), ahead(k), 0.19 + 0.49 * ((var + 0.15) % 1))
        facets(k, p, ahead(k), 0.39 + 0.36 * var + 0.28 * np.maximum(0, -sin(theta)))
        facets(
            k,
            ahead(k),
            np.tile(path(pos, frame, 0, 0, z0 * 1.01), (n, 1)),
            0.41 - 0.22 * sin(theta) + 0.09 * var,
        )
        facets(ahead(base), base, np.tile(path(pos, frame, 0, 0, -z0), (n, 1)), 0.14 + 0.1 * var, 2)
        if rx > 2.3:
            pts = path(
                pos,
                frame,
                np.array([-0.47, -0.14, -0.30]) * rx,
                np.array([0.32, 0.52, 0.18]) * ry,
                np.array([1.05, 1.05, 1.10]) * z0,
            )
            self.add(pts, np.array([[0, 2, 1]]), None, 7, [1, 0.93, 0.98])

    def star(self, pos, frame, rx, ry, z0, ratio=0.23, tips=4):
        a = circular(tips * 2)
        r = np.where(np.arange(2 * tips) % 2 == 0, 1.0, ratio)
        b = path(pos, frame, cos(a) * r * rx, sin(a) * r * ry, 0)
        a1 = path(pos, frame, 0, 0, z0)
        b1 = path(pos, frame, 0, 0, -z0 * 0.7)
        for side, center in zip([1, -1], [a1, b1]):
            p = np.stack([b, np.roll(b, -1, 0), np.tile(center, (len(b), 1))], 1).reshape(-1, 3)
            t = np.arange(len(p)).reshape(-1, 3)[:, ::side]
            base = np.where(np.arange(len(b)) % 2 == 0, 0.43, 0.94)
            self.add(p, t, mat=1, v=np.clip(np.c_[base + 0.07, base - 0.11, base + 0.04], 0, 1).ravel())


def storepart(self, title, model, rig="head", face=True):
    x, t, uv, N = model.get()
    self.add(title, x, t, uv, N, rig, self.silver, face)
    self.products[title] = x, t, uv, N
