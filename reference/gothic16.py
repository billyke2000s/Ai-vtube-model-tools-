from jeweller import *


def hairclip(self):
    a = Piece(self.small)
    center = np.array([-85.0, 1596.0, 68.4])
    B = axes(z=(-0.625, 0.205, 0.78), roll=0.39)

    def w(x, y, z):
        return path(center, B, x, y, z)

    # Sculpt the crescent in a continuous bevelled section from tip to tip.
    n = 29 if self.small else 49
    radius = 23.8
    span = 1.0472
    v = np.linspace(0.007, 0.993, n)
    angle = span + v * (2 * pi - 2 * span)
    X = radius * cos(angle)
    Y = radius * sin(angle)
    innerx = 12.6
    R2 = np.hypot(radius * cos(span) - innerx, radius * sin(span))
    ang0 = np.arccos((radius * cos(span) - innerx) / R2)
    ang = ang0 + v * (2 * pi - 2 * ang0)
    U = innerx + R2 * cos(ang)
    V = R2 * sin(ang)
    sections = [
        [0.0, -0.32],
        [0.019, 0.91],
        [0.071, 1.79],
        [0.19, 2.36],
        [0.385, 2.81],
        [0.65, 2.80],
        [0.88, 2.04],
        [0.98, 1.18],
        [1, -0.24],
        [0.91, -1.75],
        [0.53, -2.04],
        [0.12, -1.73],
    ]
    if self.small:
        sections = sections[::2] + [sections[-1]]
    u, z = np.array(sections).T
    x = mix(X[:, None], U[:, None], u)
    y = mix(Y[:, None], V[:, None], u)
    dz = z * np.minimum(1, (np.hypot(X - U, Y - V)[:, None] / 5.3) ** 0.70)
    pts = w(x, y, dz)
    t = grid(n, len(u), reverse=True)
    N = faceN(pts.reshape(-1, 3), t)
    if N.reshape(n, len(u), 3)[n // 2, round(0.38 * len(u))] @ B[2] < 0:
        t = t[:, ::-1]
        N = -N
    N = N.reshape(n, len(u), 3)
    highlight = 0.38 + 0.36 * np.sin(0.39 * y - 0.080 * x + 0.61) + 0.16 * np.cos(0.22 * x + 0.29 * y)
    val = np.clip(
        0.48 + 0.28 * (N @ B[1]) + 0.20 * (N @ B[2]) + 0.56 * (highlight - 0.41) - 0.21 * (N @ B[0]),
        0.1,
        1,
    )
    for k in range(1, len(u) - 2):
        val[:, k] = np.clip(val[:, k] + 0.127 * np.cos(k * 1.75), 0.08, 1)
    cap = np.array([[0, j, j + 1] for j in range(1, len(u) - 1)])
    t = np.vstack([t, cap, cap[:, ::-1] + (n - 1) * len(u)])
    a.add(pts, t, N, 1, val.ravel())
    # Moonstone in a four-pointed star. Polished retaining pin passes into the hair.
    a.star(w(7.5, 1.9, 2.5), B, 12.8, 14.0, 2.9, 0.235)
    a.cabochon(w(7.5, 1.9, 5.0), B, 3.6, 5.0, 2.2, 8, tip=0.26)
    a.star(w(16.0, -9.0, 1.35), B, 3.25, 5.0, 1.23, 0.27)
    a.star(w(-4, 19.0, 2.95), B, 2.8, 3.8, 1.15, 0.27)
    a.tube(
        w(np.array([-15, -5, 6, 16]), [1.0, 1.0, 1.0, 1.0], [-1.5, -2.0, -1.4, -1]),
        0.89,
        2,
        0.43,
        up=B[2],
    )
    a.tube(
        w(np.array([-16, -14, -12, -8]), [-10.0, -3.0, 4.0, 10], [-5.7, -4.5, -5.8, -6.5]),
        1.53,
        2,
        0.38,
        up=B[2],
    )
    a.tube(w(np.array([-15.0, -14.5]), [-0.2, -0.3], [-5.0, 0.1]), 1.7, 2, 0.46, up=B[1])
    a.tube(
        w([8.4, 12.2, 15.0, 16.0], [1.0, -2.0, -5.5, -9.0], [0.1, -0.4, -0.25, 0.45]),
        0.56,
        2,
        0.54,
        up=B[2],
        m=6,
    )
    a.tube(w([7.5, 7.5], [1.9, 1.9], [-1.3, 2.30]), 1.13, 1, 0.45, up=B[1], m=6)
    a.tube(w([14.0, 14.7, 15.0], [1.0, 1.0, 1.0], [-1.0, -2.0, -4.8]), 0.8, 2, 0.41, up=B[1], m=6)
    for j, y0 in enumerate([-7.7, 0, 7.7]):
        x0 = -15.8 + 0.028 * y0 * y0
        if j == 1:
            a.cabochon(w(x0, y0, 3.06), B, 2.26, 2.85, 1.21, 8)
        else:
            a.star(w(x0, y0, 3.02), B, 1.38, 2.41, 0.77)
    storepart(self, "Crescent Star Clip", a)


def cuff(self):
    a = Piece(self.small)
    at = world_ear([24.5, 26.2, -0.95])
    B = axes(z=(0.076, 0, 1), roll=-0.44) @ Tear

    def w(x, y, z):
        return path(at, B, x, y, z)

    phi = np.linspace(-1.92, 1.95, 14 if self.small else 24)

    def arc(off, rad=0):
        return w((6.72 + rad) * cos(phi), off, (7.18 + rad) * sin(phi))

    for sign in [-1, 1]:
        points = arc(sign * 2.94)
        a.tube(points, 1.05, up=B[1], m=7 if self.small else 10)
        a.bead(points[0], 1.21, u=7, l=4)
        a.bead(points[-1], 1.25, u=7, l=4)
    for d in (-1.19, 0, 1.19):
        a.tube(arc(d, -0.4), 1.09, 2, 0.44, up=B[1], m=5)
    for d in [-1, 1]:
        a.tube(arc(d * 1.50, 0.08), 0.57, up=B[1], m=5)
    mid = w(2.02, 0.0, 7.41)
    C = axes(z=(0.305, 0, 0.952), roll=0.44) @ B
    a.star(mid, C, 4.05, 5.0, 1.7, 0.5)
    a.cabochon(mid + C[2] * 1.01, C, 1.91, 2.61, 1.2, 8, 0.21)
    storepart(self, "Silver Helix Cuff", a)


def jewels(self):
    hairclip(self)
    cuff(self)
    if os.path.exists("ribbon16.py"):
        exec(open("ribbon16.py").read(), globals())
        collar(self)
