from express import *


def extras(v, X, W, B, nb):
    points = []
    faces = []
    uv = []
    bw = []

    def add(x, t, col, key="head"):
        f = np.array(t, dtype="i") + len(points)
        points.extend(x)
        faces.extend(f)
        bw.extend(boneW(key, x))
        for c in col:
            uv.append([(list(palette()).index(c) + 0.5) / len(palette()), 0.5])

    def orb(p, r, col):
        a, b = np.meshgrid(np.arange(11) * np.pi / 5, np.linspace(-1.52, 1.52, 7))
        a = a.ravel()
        b = b.ravel()
        x = np.c_[np.sin(a) * np.cos(b), np.sin(b), np.cos(a) * np.cos(b)] * r + p
        add(x, grid(7, 11), [col] * len(x))

    def rod(p, q, r, col):
        p, q = np.array(p), np.array(q)
        n = unit(q - p)
        u = unit(np.cross(n, [0.0, 0.0, 1.0]))
        g = np.cross(n, u)
        s = np.arange(6)[:, None] * np.pi * 0.4
        q0 = (u * np.cos(s) + g * np.sin(s)) * r
        add(np.vstack([p + q0, q + q0]), grid(2, 6), [col] * 12)

    orb([76, 1513.5, -29.6], 4.4, "ink")
    orb([82, 1514.8, -36.7], 2.75, "ink")
    orb([78.68, 1515.1, -26.65], 0.65, "light")
    orb([83.4, 1515.9, -34.85], 0.45, "light")
    rod([76, 1511, -29.6], [76.5, 1505, -27.7], 0.82, "metal")
    key = np.array([[76.5, 1506, -27.7], [80.2, 1499, -30.8], [76.5, 1492, -27.7], [72.8, 1499, -24.6]])
    for i in range(4):
        rod(key[i], key[(i + 1) % 4], 0.79, "light" if i % 2 else "metal")
    rod(key[2], [76.5, 1489, -27.7], 0.75, "metal")
    rod([76.5, 1489, -27.7], [76.5, 1471, -27.7], 1.28, "light")
    rod([70.5, 1483, -22.2], [82.5, 1483, -33.2], 1.39, "light")
    orb([76.5, 1483, -27.7], 2.45, "ink")
    v.add(
        "Obsidian studs and charm",
        np.array(points),
        np.array(faces),
        np.array(uv),
        np.array(bw),
        v.mat("Accents", "accents.png", True),
        face=True,
    )
    points.clear()
    faces.clear()
    uv.clear()
    bw.clear()
    for k in B:
        if not k.endswith("Distal"):
            continue
        d = B[k]
        cut = W[nb:, J[k]] > 0.52
        pts = X[nb:][cut] - d
        a = unit(pts[norm(pts).argmax()])
        up = unit(np.array([0.0, 0.5, 1.0]) if "Thumb" in k else np.array([0.0, 1.0, 0.0]))
        u = unit(np.cross(up, a))
        n = unit(np.cross(a, u))
        L = (pts @ a).max()
        # transverse cross section of distal phalanx
        w = np.percentile(abs(pts @ u), 97)
        ctr = np.median(pts @ u)
        h = np.percentile(pts @ n, 93)
        progress = np.array([0.35, 0.45, 0.65, 0.90, 1.0, 1.09])
        r, b = np.meshgrid(np.linspace(-1, 1, 7), progress)
        r = r.ravel()
        b = b.ravel()
        p = b * L
        width = np.interp(b, progress, [0.37, 0.65, 0.79, 0.76, 0.62, 0.27]) * w
        height = h + np.interp(b, progress, [-1.8, 0.4, 0.77, 0.64, 0.27, -0.5]) - r * r * 2.35
        q = d + p[:, None] * a + (r * width + ctr)[:, None] * u + height[:, None] * n
        add(q, grid(6, 7), ["ink"] * len(q), k)
    v.add(
        "Black manicure",
        np.array(points),
        np.array(faces),
        np.array(uv),
        np.array(bw),
        v.mat("Accents", "accents.png", True),
    )


def locks(v, X, W, hair):
    # fine locks around the collar, borrowing adjacent strand weights
    xx = []
    tt = []
    ww = []
    uv = []
    from scipy.interpolate import CubicSpline

    pts = X[hair]
    wg = W[hair]
    tree = cKDTree(pts)

    def curl(ctrl, width):
        c = np.array(ctrl)
        f = np.linspace(0, 1, 10)
        p = CubicSpline(np.linspace(0, 1, len(c)), c)(f)
        d = unit(np.gradient(p, axis=0))
        tangent = unit(np.cross(d, [0, 0, 1]))
        a = np.linspace(-1, 1, 4)
        sz = np.interp(f, [0, 0.32, 0.69, 1], [0.35, 1, 0.72, 0.02]) * width
        q = p[:, None] + sz[:, None, None] * (
            tangent[:, None] * a[None, :, None] + np.array([0, 0, 0.4]) * (1 - a**2)[None, :, None]
        )
        dist, k = tree.query(p, 15)
        s = 1 / (dist + 4) ** 2
        s /= s.sum(1, keepdims=True)
        weight = (wg[k] * s[..., None]).sum(1)
        j = np.arange(len(weight))
        weight = (
            0.5 * weight + 0.25 * weight[np.clip(j - 1, 0, 9)] + 0.25 * weight[np.clip(j + 1, 0, 9)]
        )
        tt.append(grid(len(f), len(a)) + len(xx) * len(a) * len(f))
        xx.append(q.reshape(-1, 3))
        ww.append(np.repeat(weight, len(a), axis=0))
        uv.append(np.tile([0.0625, 0.5], (len(f) * len(a), 1)))

    curl([[94, 1464, -28], [79, 1428, 2], [58, 1384, 45], [27, 1351, 58]], 3.6)
    curl([[83, 1454, -21], [66, 1414, 19], [52, 1374, 51], [37, 1356, 61]], 4.6)
    curl([[89, 1457, -27], [75, 1417, 15], [64, 1370, 51], [48, 1347, 63]], 6.3)
    curl([[104, 1442, -34], [90, 1415, -2], [78, 1369, 34], [59, 1353, 52]], 6.9)
    curl([[96, 1435, -24], [90, 1393, 18], [85, 1373, 25], [70, 1350, 54]], 2.4)
    curl([[-97, 1470, 34], [-88, 1417, 52], [-76, 1371, 56], [-55, 1348, 62]], 4.2)
    curl([[-101, 1446, 25], [-92, 1406, 43], [-84, 1373, 52], [-67, 1344, 63]], 5.4)
    curl([[-82, 1459, 41], [-73, 1401, 54], [-60, 1371, 57], [-37, 1346, 65]], 3.5)
    curl([[-85, 1516, 54], [-78, 1490, 53], [-72, 1466, 52], [-58, 1440, 54]], 1.85)
    curl([[-77, 1468, 45], [-69, 1421, 57], [-55, 1389, 58], [-32, 1368, 63]], 1.5)
    v.add(
        "Feathered ends",
        np.vstack(xx),
        np.vstack(tt),
        np.vstack(uv),
        np.vstack(ww),
        v.mat("Accents", "accents.png", True),
        face=True,
    )
