from anatomy import bundle
from surveyfashion import slices
from violet16 import *


def cross(m):
    x, t, W, j, r, J, body, mid = bundle(m)
    hweight = W[:, [n.startswith("hair") for n in J]].sum(1)
    neck = (hweight < 0.12) & body
    return x, t[neck[t].all(1)], W


if __name__ == "__main__":
    m = Model(read("Midnight_Violet_v15.vrm"))
    x, t, W = cross(m)
    for y in (1369, 1377, 1385, 1394, 1403, 1410):
        pts = slices(x, t, y)
        pts = pts[(abs(pts[:, 0]) < 94) & (pts[:, 2] > -140)]
        a = np.arctan2(pts[:, 0] + 6, pts[:, 2] + 40)
        pts = pts[np.argsort(a)]
        print(y, len(pts), pts[:, [0, 2]].round().astype(int)[:: max(1, len(pts) // 25)].tolist())


def hit(m):
    x, t, W, j, r, J, body, mid = bundle(m)
    sel = (
        (x[t, 1].max(1) > 1348)
        & (x[t, 1].min(1) < 1453)
        & (abs(x[t, 0].mean(1)) < 123)
        & (W[:, [k.startswith("hair") for k in J]].sum(1)[t].max(1) < 0.40)
    )
    t = t[sel]
    X = x[t]
    E = X[:, 1] - X[:, 0]
    F = X[:, 2] - X[:, 0]
    slicedW = W[t]

    def fan(a, y):
        O = np.array([-5.0, y, -44.0])
        dir = np.array([np.sin(a), 0, np.cos(a)])
        H = np.cross(dir, F)
        D = (E * H).sum(1)
        f = 1 / np.where(abs(D) < 1e-12, 1e-12, D)
        S = O - X[:, 0]
        u = (S * H).sum(1) * f
        Q = np.cross(S, E)
        v = (dir * Q).sum(1) * f
        w = 1 - u - v
        distance = (F * Q).sum(1) * f
        mask = (w >= -1e-6) & (u >= -1e-6) & (v >= -1e-6) & (distance > 1)
        order = np.where(mask)[0]
        order = order[np.argsort(distance[order])]
        weights = (slicedW[order] * np.c_[w, u, v][order, :, None]).sum(1)
        return distance[order], weights

    return fan


if __name__ == "__main__":
    F1 = hit(m)
    for a in range(-180, 180, 15):
        o = []
        for yi in [1388, 1396, 1404, 1412, 1420, 1428]:
            ds, ww = F1(a * pi / 180, yi)
            if len(ds):
                o.append("%3d/%2d/%02d" % (round(ds[0]), ww[0].argmax(), int(ww[0, 31] * 100)))
            else:
                o.append("MISS")
        print(a, " ".join(o))
