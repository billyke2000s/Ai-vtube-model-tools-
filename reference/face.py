from makeup import *
import triangle
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import map_coordinates
from functools import lru_cache
from rig import J


@lru_cache(None)
def depth():
    m = Model(O, True)
    return m.render(1000, 920, span=0.20, center=(-0.02, 1.503, 0), raw=True)[:, :, 0] * 1000


def refZ(p):
    a, b = p.T
    return map_coordinates(depth(), [460 - (b - 1503) * 5, 500 + (a + 20) * 5], order=1)


def rim(key, r):
    # r 0..1 inside -> outside; top first
    if key == 0:
        f = r * 2 - 1
        ax = abs(f)
        x = -21 + 20.6 * f
        top = 1461.55 + 1.06 * ax**2 + 0.19 * f + 0.42 * np.sin(6 * f) ** 2
        bot = top - 0.001 * (1 - ax**2)
    else:
        if key == 1:
            x = 0.0 + 39.3 * r
        else:
            x = -41 - 29.6 * r
        top = PchipInterpolator(
            [0, 0.12, 0.28, 0.50, 0.72, 0.9, 1], [1527, 1535.3, 1540.4, 1542.75, 1542.3, 1540.25, 1538]
        )(r)
        bot = PchipInterpolator(
            [0, 0.14, 0.46, 0.68, 0.81, 0.92, 1], [1527, 1527.6, 1527.45, 1528.1, 1529.8, 1533.4, 1538]
        )(r)
    return x, top, bot


def center(key):
    return [None, [17, 1534, 20], [-53, 1534, 10]][key]


def sphere(p, key):
    dx = p - np.array(center(key)[:2])
    return center(key)[2] + np.sqrt(np.maximum(1, 38**2 - (dx**2).sum(1)))


def patch(x, t, b, key):
    # Build structured edge loops, bridge into scanned surface via constrained Delaunay
    n = 32 if key else 38
    r = np.linspace(0, 1, n + 1)
    u, up, dn = rim(key, r)
    a = np.r_[u, u[-2:0:-1]]
    b0 = np.r_[up, dn[-2:0:-1]]
    pts = np.c_[a, b0]
    B = x[b, :2]
    if key == 2:
        # keep minimum clearance next to the fringe
        pass
    P = np.vstack([B, pts])

    def edges0(start, n):
        return np.c_[np.arange(n), np.roll(np.arange(n), -1)] + start

    seg = np.vstack([edges0(0, len(B)), edges0(len(B), len(pts))])
    ret = triangle.triangulate(
        dict(vertices=P, segments=seg, holes=[(pts[n // 2] + pts[-n // 2]) * 0.5]), "pYqa3.8Q"
    )
    assert np.max(abs(ret["vertices"][: len(P)] - P)) < 0.001
    q = ret["vertices"][len(B) :]
    L = len(x)
    ids = np.r_[b, L + np.arange(len(q))]
    D = ids[ret["triangles"]]
    z = refZ(q)
    qa, qb = q.T
    if key:
        z = np.where((qa < -68) & (z > 51), 44 + (qb - 1540) * 0.19, z)
        dist = cKDTree(pts).query(q)[0]
        z = np.maximum(z, sphere(q, key) + 1.28 - 2 * smooth((dist - 2) / 5))
        z += 0.71 * gaussian(dist - 1.6, 1.7)
    else:
        # soften the lip slit and give depth
        z[: len(pts)] = 75.3 - 9 * ((a + 21) / 20.6) ** 2 + 1.6 * ((a + 21) / 20.6)
    new = np.c_[q, z]
    x = np.vstack([x, new])
    t = np.vstack([t, D])
    ix = L + np.arange(len(new))
    # laplacian relaxation near edges
    for _ in range(2):
        k = ix[len(pts) :]
        x[k, 2] = 0.5 * x[k, 2] + 0.5 * blur(x, D, x[:, 2])[k]
    r = ix[: len(pts)]
    return x, t, (r[: n + 1], np.r_[r[0], r[: n - 1 : -1]]), D


def gaussian(q, f):
    return np.exp(-((q / f) ** 2))


def build(x, t):
    n = len(x)
    holes = loops(t)
    rims = {}
    faces = []
    for b in holes:
        mid = x[b].mean(0)
        key = 0 if mid[1] < 1490 else 1 if mid[0] > -15 else 2
        x, t, r, D = patch(x, t, b, key)
        rims[key] = r
        faces.append(D)
    return x, t, rims, np.vstack(faces)


if __name__ == "__main__":
    from atlas import surface

    x, t, ha, W, B, X, nb, ts = surface()
    a, b, rims, D = build(X, t)
    print(len(a), len(b))
    status(a, b)
    for k, (r, d) in rims.items():
        print(k, len(r), len(d), a[r].min(0), a[r].max(0))
    from inspect3 import temp

    m = temp(a, b)
    sheet(
        "cut.png",
        [
            [
                m.render(
                    w=565, h=510, span=0.18, center=(-0.02, 1.512, 0.05), angle=i, ss=2, mode="clay"
                )
                for i in [0, 39]
            ]
        ],
    )
