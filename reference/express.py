from face import *


def controls(X, R, hair):
    a, y, z = X.T
    A = a + 21
    side = np.where(a >= -20, 1, -1)
    D = {}

    def ctrl(nm, m, dx=0, dy=0, dz=0):
        D[nm] = np.stack(np.broadcast_arrays(dx * m, dy * m, dz * m), axis=1)

    front = smooth((z - 12) / 22) * (~hair) * smooth((y - 1399) / 32) * smooth((1613 - y) / 38)

    def spot(cx, cy, sx, sy):
        return gaussian((a - cx), sx) * gaussian((y - cy), sy) * front

    for i, sn, s in [(1, "Left", 1), (2, "Right", -1)]:
        u, d = R[i]
        u0 = X[u]
        d0 = X[d]
        t1 = np.clip(a / 39.3 if i == 1 else (-41 - a) / 29.6, 0, 1)
        rng = np.linspace(0, 1, len(u))
        up = np.interp(t1, rng, u0[:, 1])
        dn = np.interp(t1, rng, d0[:, 1])
        mid = (up + dn) / 2
        bm = y >= mid
        bm[u] = True
        bm[d] = False
        x0, y1, y2 = rim(i, t1)
        dx = a - x0
        fac = gaussian(dx, 5) * smooth((y - 1494) / 20) * front
        fac *= smooth((1570 - y) / 16)
        fac *= np.where(bm, gaussian(np.maximum(y - up, 0), 12), gaussian(np.maximum(dn - y, 0), 9))
        fac[u] = 1
        fac[d] = 1
        curve = dn + 0.12 * (up - dn) - 1.15 * np.sin(np.pi * t1)
        gap = up - dn
        for name, top, bot in [
            ("eyeBlink", curve - up, curve - dn),
            ("eyeSquint", -0.105 * gap, 0.33 * gap),
            ("eyeWide", 0.27 * gap, -0.085 * gap),
        ]:
            dy = fac * np.where(bm, top, bot)
            ty = y + dy
            dz = np.maximum(0, sphere(np.c_[a, ty], i) + 1.72 - z) * fac
            p = np.c_[a * 0, dy, dz]
            if name == "eyeBlink":
                p[d] = p[u] + X[u] - X[d]
                p[d[1:-1], 1] += 0.09
            D[name + sn] = p
        cx = 15 if i == 1 else -54
        ctrl("browDown" + sn, spot(cx, 1559, 27, 12), -s * 1.8, -5.6, 0.7)
        ctrl("browOuterUp" + sn, spot(cx + s * 12, 1560, 20, 13), s * 0.6, 6.8, 0.45)
        ctrl("noseSneer" + sn, spot(-21 + s * 13, 1496, 13, 19), s * 2.0, 4.3, 1.1)
        ctrl("cheekSquint" + sn, spot(cx, 1506, 23, 14), -0.6 * s, 3.1, 2.0)
    ctrl("browInnerUp", spot(-20, 1558, 34, 13), 0, 7.1, 0.15)
    ctrl("cheekPuff", spot(22, 1481, 24, 29) + spot(-59, 1481, 22, 29), side * 4, 0, 6)
    # lip loops and jaw
    u, d = R[0]
    f = np.clip(A / 20.6, -1, 1)
    ax = abs(f)
    rr = np.linspace(-1, 1, len(u))
    mid = np.interp(f, rr, (X[u, 1] + X[d, 1]) / 2)
    v = y - mid
    lower = (v < 0).astype(float)
    lower[u] = 0
    lower[d] = 1
    corner = (np.maximum(0, 1 - ax**2)) ** 0.65
    edge = np.maximum(0, abs(A) - 20.6)
    lip = front * gaussian(edge, 11) * gaussian(v, 12)
    bottom = smooth((1466 - y) / 24)
    jaw = smooth((z + 11) / 58) * smooth((1433 - y) / -12) * smooth((1485 - y) / 20) * (~hair)
    jaw = np.maximum(jaw, front * smooth((1474 - y) / 27))
    chin = (
        smooth((1463 - y) / 18)
        * smooth((y - 1411) / 25)
        * smooth((z + 18) / 59)
        * gaussian(A, 52)
        * (~hair)
    )
    gape = lower * corner * front * gaussian(edge, 11) * gaussian(v, 27)
    widecorner = gaussian(edge, 18) * front * gaussian(v, 19)
    lowpull = np.maximum(gape, chin * 0.9)
    # corners meet exactly
    lowpull[[u[0], u[-1]]] = 0
    ctrl(
        "jawOpen",
        np.ones(len(a)),
        -f * 1.4 * lip,
        -17.6 * lowpull - 2.3 * widecorner + 4.6 * (1 - lower) * corner * lip,
        -6.1 * lowpull - 0.4 * widecorner,
    )
    D["tongueOut"] = D["jawOpen"] * 0.44
    ctrl("jawForward", np.maximum(jaw, lip), 0, 0, 5.7)
    ctrl("jawLeft", np.maximum(chin, lip * lower * corner), 5.5, -0.1, 0.1)
    ctrl("jawRight", np.maximum(chin, lip * lower * corner), -5.5, -0.1, 0.1)
    ctrl("mouthClose", corner * lip, 0, np.clip(-v * 0.27, -1.0, 1.0), 0.75)
    ctrl("mouthRight", widecorner, -6, 0, -f * 1.1)
    ctrl("mouthLeft", widecorner, 6, 0, f * 1.1)
    ctrl("mouthPucker", lip, -f * 8.2, np.where(lower, -1.2, 1.5) * corner, 7.4)
    ctrl("mouthFunnel", lip, -f * 7.2, np.where(lower, -4.4, 4.1) * corner, 5.7)
    for s, sn in [(1, "Left"), (-1, "Right")]:
        k = spot(-21 + s * 21, 1463, 15, 18)
        ctrl("mouthSmile" + sn, k, 6.2 * s, 8.2, -2.8)
        ctrl("mouthFrown" + sn, k, 1.1 * s, -6.1, 0.6)
        ctrl("mouthDimple" + sn, k, 3.0 * s, 1.6, -4.2)
        ctrl("mouthStretch" + sn, k, 7.1 * s, 1.3, -2.4)
        ctrl(
            "mouthLowerDown" + sn,
            lip * corner * lower * gaussian(f - s * 0.46, 0.67),
            0.4 * s,
            -6,
            -1.4,
        )
        ctrl(
            "mouthUpperUp" + sn,
            lip * corner * (1 - lower) * gaussian(f - s * 0.46, 0.66),
            0.8 * s,
            4.2,
            0.96,
        )
        ctrl(
            "mouthPress" + sn,
            lip * corner * gaussian(f - s * 0.46, 0.73),
            0,
            np.clip(-v * 0.36, -2, 2),
            -1.2,
        )
    for s, nm in [(1, "Upper"), (-1, "Lower")]:
        mask = lip * corner * np.where(s > 0, 1 - lower, lower)
        ctrl("mouthRoll" + nm, mask, 0, -np.clip(v * 0.47, -2.3, 2.3), -2.1)
        ctrl("mouthShrug" + nm, mask, 0, s * 1.65, 2.2)
    # keep extremes local
    for k, b in D.items():
        b[norm(b) < 0.002] = 0
    return D


def grid(n, m):
    a = np.arange(n * m).reshape(n, m)
    q = a[:-1, :-1].ravel()
    return np.vstack([np.c_[q, q + 1, q + m], np.c_[q + 1, q + m + 1, q + m]])


def boneW(name, x):
    W = np.zeros((len(x), len(J)))
    W[:, J[name]] = 1
    return W


def eyeballs(v):
    for key, sn in [(1, "left"), (2, "right")]:
        # capped spheres
        p, q = np.meshgrid(np.linspace(-1.25, 1.25, 26), np.linspace(-1.02, 1.02, 18))
        p = p.ravel()
        q = q.ravel()
        N = np.c_[np.sin(p) * np.cos(q), np.sin(q), np.cos(p) * np.cos(q)]
        x = N * 38 + (center(key) if key == 1 else [-51, 1534, 6.5])
        uv = N[:, :2] * [0.5, -0.5] + [0.5, 0.5]
        uv[:, 0] += 0.001 if key == 1 else 0.052
        v.add(
            sn.title() + " Eye",
            x,
            grid(18, 26),
            uv,
            boneW(sn + "Eye", x),
            v.mat("Violet", "eye.png"),
            N,
            face=True,
        )


def palette():
    return {
        "ink": (15, 14, 19),
        "bordeaux": (54, 10, 22),
        "deep": (27, 5, 14),
        "soft": (103, 32, 43),
        "pearl": (227, 207, 203),
        "tongue": (147, 52, 73),
        "metal": (65, 62, 71),
        "light": (178, 180, 190),
    }


def solid(v, nm, x, t, color, D={}, N=None):
    pat = palette()
    key = list(pat).index(color)
    uv = np.tile([(key + 0.5) / len(pat), 0.5], (len(x), 1))
    v.add(nm, x, t, uv, boneW("head", x), v.mat("Accents", "accents.png", True), N, D, True)


def eyeedge(v, X, R, D):
    for key in [1, 2]:
        up, lo = R[key]
        ids = np.r_[up, lo[-2:0:-1]]
        b = X[ids]
        L = len(b)
        n = np.arange(L)
        T = np.vstack([np.c_[n, (n + 1) % L, n + L], np.c_[(n + 1) % L, (n + 1) % L + L, n + L]])
        x = np.vstack([b, b - [0, 0, 9.5]])
        cmds = {
            nm: np.tile(d[ids], (2, 1))
            for nm, d in D.items()
            if nm.startswith(("eye", "cheek", "brow"))
        }
        solid(v, "Liner " + str(key), x, T, "ink", cmds)


def mouth(v, X, R, D):
    u, d = R[0]
    ids = np.r_[u, d[-2:0:-1]]
    b = X[ids]
    L = len(b)
    n = np.arange(L)
    sign = np.r_[np.ones(len(u)), -np.ones(len(u) - 2)]
    inner = b.copy()
    inner[:, 2] -= 3.7
    inner[:, 1] += sign * 0.7
    inner[:, 0] = -21 + (inner[:, 0] + 21) * 1.05
    back = inner.copy()
    back[:, 2] = 40
    back[:, 1] = 1460 + sign * 12
    back[:, 0] = -21 + (back[:, 0] + 21) * 1.10
    x = np.vstack([b, inner, back, [-21, 1460, 37]])
    T = np.vstack([np.c_[n, (n + 1) % L, n + L], np.c_[(n + 1) % L, (n + 1) % L + L, n + L]])
    T = np.vstack([T, T + L, np.c_[2 * L + n, 2 * L + (n + 1) % L, 3 * L + n * 0]])
    ds = {
        nm: np.vstack([p[ids], p[ids], p[ids] * 0.6, [0, -8 if nm == "jawOpen" else 0, 0]])
        for nm, p in D.items()
        if nm.startswith(("jaw", "mouth", "tongue"))
    }
    solid(v, "Oral lining", x, T, "deep", ds)
    # curved dental arches
    for upper in (True, False):
        points = []
        faces = []
        for i in range(-4, 4):
            dx = (i + 0.5) * 4.5
            a, beta = np.meshgrid(np.linspace(-1, 1, 5), np.linspace(-1, 1, 4))
            a = a.ravel()
            beta = beta.ravel()
            xa = dx + a * 2.25 * (1 - 0.08 * beta**4)
            z = 67 - 10.5 * (xa / 18) ** 2 - 0.3 * a * a - 0.4 * beta**4
            y = (
                (1464.7 if upper else 1453.8)
                + beta * 4.25
                + (0.72 if upper else -0.32) * (xa / 19) ** 2
            )
            points.append(np.c_[xa - 21, y, z - (0 if upper else 6.5)])
            faces.append(grid(4, 5) + 20 * (i + 4))
        X0 = np.vstack(points)
        T0 = np.vstack(faces)
        ds = (
            {}
            if upper
            else {
                k: np.tile(delta, (len(X0), 1))
                for k, delta in {
                    "tongueOut": [0, -7.4, -4.5],
                    "jawOpen": [0, -16.8, -10.3],
                    "jawLeft": [5.0, 0, 0],
                    "jawRight": [-5.0, 0, 0],
                    "jawForward": [0, 0, 3],
                }.items()
            }
        )
        solid(v, "Upper teeth" if upper else "Lower teeth", X0, T0, "pearl", ds)
    # rounded tongue
    a, beta = np.meshgrid(np.linspace(-np.pi, np.pi, 21), np.linspace(-1.55, 1.55, 10))
    a = a.ravel()
    beta = beta.ravel()
    x = np.c_[
        -21 + 11.7 * np.sin(a) * np.cos(beta),
        1452 + 4.25 * np.sin(beta),
        50 + 14 * np.cos(a) * np.cos(beta),
    ]
    c = np.maximum(0, (x[:, 2] - 44) / 20)
    ds = {"jawOpen": np.tile([0, -12, -1], (len(x), 1)), "tongueOut": np.c_[c * 0, 4.4 * c, c * 18]}
    solid(v, "Tongue", x, grid(10, 21), "tongue", ds)
