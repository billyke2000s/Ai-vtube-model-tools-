from geo import *
from viz import *


def cut(x, t):
    C = x
    a, b, c = C.T
    m1 = ((a - 20) / 32) ** 2 + ((b - 1535 - 0.18 * (a - 20)) / 22) ** 2 < 1
    m2 = ((a + 55) / 21) ** 2 + ((b - 1535 + 0.18 * (a + 58)) / 20) ** 2 < 1
    m3 = ((a + 21) / 35) ** 2 + ((b - 1462) / 17) ** 2 < 1
    m = (
        (m1 & (c > 33))
        | (m2 & (c > 35) & (a > -71) & (c < 58) & (c < 53 + 0.65 * (a + 70)))
        | (m3 & (c > 40))
    )
    m = m[t].any(1)
    return t[~m], t[m]


if __name__ == "__main__":
    x, t = np.load("simple.npz").values()
    s, z = cut(x, t)
    status(x, s)
    for u in loops(s)[:3]:
        print(x[u].round().astype(int).tolist())
