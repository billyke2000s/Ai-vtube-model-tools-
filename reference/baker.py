from atlas import *

bc = ct.CDLL("./bake.so")


def init():
    global attr, t0, diff, bump
    x, t, h = mesh(O, 0)
    attr = np.ascontiguousarray(np.c_[x * 1000, h["NORMAL"], h["TANGENT"], h["TEXCOORD_0"]], "f")
    t0 = t.astype("i")
    diff = texture(O, 1)
    bump = texture(O, 0)
    bc.init(P(attr), P(t0), len(t0), P(diff), P(bump))


def ao0(X, n):
    d, i = cKDTree(X).query(X, 70)
    ray = X[i] - X[:, None]
    occlusion = np.maximum(0, (unit(ray) * n[:, None]).sum(-1) - 0.08)
    return np.clip(1 - (occlusion * np.exp(-d / 33)).max(1) * 0.78, 0, 1)


def bakeall():
    init()
    mk = np.ascontiguousarray(Image.open("makeup.png"))
    bc.paint(P(mk), mk.shape[1], mk.shape[0])
    x, t, ha, W, B, X, nb, ts = surface()
    collar = (x[:, 1] > 1331) & (x[:, 1] < 1430) & (abs(x[:, 0]) < 149) & ~ha
    x[collar] = X[collar]
    n = normals(x, t)
    n[nb:] = normals(X, t)[nb:]
    ao = ao0(X, n)
    for k, r in enumerate([2048, 2048, 512]):
        I, T, uv = np.load("atlas%d.npz" % k).values()
        v = np.ascontiguousarray(np.c_[x[I], n[I], ha[I], ao[I]], "f")
        im = np.zeros((r, r, 3), np.uint8)
        bc.raster(r, r, len(T), P(T), P(uv), P(v), P(im), k)
        Image.fromarray(im).save("tex%d.png" % k, compress_level=3)
        print("ready", k, flush=True)


if __name__ == "__main__":
    bakeall()
