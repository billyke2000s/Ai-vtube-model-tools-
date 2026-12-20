from makeup import *
from rig import *
import xatlas, os


def surface():
    x, t, hair, W, B, X, nb = hands(*setup())
    t, _ = cut(x, t)
    # resurface under bob
    a, y, z = x.T
    m = (y > 1340) & (y < 1430) & (~hair) & (abs(a + 6) < 152)
    frac = smooth((y - 1340) / 25) * smooth((1430 - y) / 17) * smooth((150 - abs(a + 6)) / 38) * m
    X += (blur(X, t, X, 5) - X) * frac[:, None]
    sleeve = (abs(a) > 91) & (y > 1170) & (y < 1395) & (z < 38) & ~hair
    X += (blur(X, t, X, 4) - X) * (sleeve * smooth((42 - z) / 65) * smooth((abs(a) - 92) / 39) * 0.56)[
        :, None
    ]
    # restore undercut and forward sweep, taper the front locks to the original collarbone
    r = hair * smooth((1477 - y) / 84) * smooth((z + 60) / 59) * smooth((a - 20) / 30)
    X[:, 0] -= r * (18 - 6 * smooth((a - 69) / 20))
    X[:, 1] -= r * 30
    X[:, 2] += r * 42
    lf = hair * smooth((1444 - y) / 79) * smooth((z + 39) / 57) * smooth((-a - 34) / 30)
    X[:, 2] += lf * 13
    X[:, 1] -= lf * 5
    head = ((y[t].mean(1) > 1403) | (hair[t].sum(1) > 0)) & (abs(a[t].mean(1)) < 142)
    sub = t.max(1) >= nb
    return x, t, hair, W, B, X, nb, [t[~head & ~sub], t[head], t[sub]]


def atlas(X, t, file, res):
    x, tt, ids = compact(X, t)
    a = xatlas.Atlas()
    a.add_mesh(x.astype("f"), tt.astype("uint32"))
    c = xatlas.ChartOptions()
    c.max_iterations = 1
    p = xatlas.PackOptions()
    p.resolution = res
    p.padding = 5
    p.bilinear = True
    p.rotate_charts = True
    a.generate(c, p)
    v, idx, uv = a[0]
    print(file, a.chart_count, a.width, a.height, a.utilization, len(v), len(t), flush=True)
    np.savez(file, I=ids[v], t=idx.astype("i"), uv=uv)


if __name__ == "__main__":
    x, t, hair, W, B, X, nb, ts = surface()
    for i, tsub in enumerate(ts):
        atlas(X, tsub, "atlas%d" % i, [2048, 1536, 640][i])
