from violet16 import *
from scipy.spatial import ConvexHull


def slices(x, t, y):
    ht = x[:, 1]
    tris = t[(ht[t].min(1) <= y) & (ht[t].max(1) > y)]
    v = x[np.vstack([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])]
    v = v[(v[:, :, 1].min(1) <= y) & (v[:, :, 1].max(1) > y)]
    r = (y - v[:, 0, 1]) / (v[:, 1, 1] - v[:, 0, 1])
    return np.unique(np.round(v[:, 0] + r[:, None] * (v[:, 1] - v[:, 0]), 4), axis=0)


if __name__ == "__main__":
    m = Model(read("Midnight_Violet_v16_Base.vrm"))
    sheet(
        "accesstage.png",
        [
            [
                m.render(378, 480, span=0.386, center=(-0.01, 1.5, -0.043), angle=a, el=e, ss=2)
                for a, e in [(0, 0), (-34, -2), (39, -3)]
            ],
            [
                m.render(378, 480, span=0.106, center=(0.073, 1.529, -0.035), angle=a, el=e, ss=2)
                for a, e in [(0, -10), (23, 12), (65, -18)]
            ],
        ],
    )
    for i in (0, 1, 2):
        h = m.M[i][-1]
        Y = m.D[i][0] * 1000
        mask = (
            (abs(Y[:, 0]) < 67) & (Y[:, 2] > -94) & (Y[:, 2] < 40) & (Y[:, 1] > 1350) & (Y[:, 1] < 1424)
        )
        print(i, mask.sum(), np.unique(h["JOINTS_0"][mask]))
        for y in range(1352, 1425, 8):
            x = slices(Y, m.M[i][2], y)
            D = (abs(x[:, 0] + 6) < 65) & (x[:, 2] > -102) & (x[:, 2] < 45)
            if D.sum():
                print(y, D.sum(), x[D].min(0).round(2), x[D].max(0).round(2))
    print("hair depth from front")
    rf = m.render(w=660, h=720, span=0.11, center=(-0.088, 1.593, 0), raw=True)
    for i in range(0, 720, 60):
        print(round(1593 + (360 - i) / 6), [round(d * 1000) for d in rf[i, 18::48, 0]])
    print("mm x", [round(-88 + (j - 330) / 6) for j in range(18, 660, 48)])
