from geo import *
from viz import *


def temp(x, t, n=None):
    m = Model.__new__(Model)
    m.M = {0: [x, n, t.astype("i"), np.zeros((len(x), 2)), np.full((1, 1, 4), 220, "B"), 0, True, {}]}
    m.D = {0: (x / 1000, normals(x, t) if n is None else n)}
    return m


if __name__ == "__main__":
    x, t = np.load("simple.npz").values()
    m = temp(x, t)
    sheet(
        "simple.png",
        [
            [
                m.render(
                    w=410, h=465, span=0.37, center=(0, 1.45, -0.04), angle=a, el=b, mode="clay", ss=2
                )
                for a, b in row
            ]
            for row in [[(0, 0), (90, 0), (-90, 0)], [(0, -45), (150, -15), (-30, 30)]]
        ],
    )
    print([(y, (x[t, 1].mean(1) > y).sum()) for y in [1400, 1450, 1500]])
