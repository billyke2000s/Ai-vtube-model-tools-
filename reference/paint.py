from face import *


def cosmetics():
    bc = ct.CDLL("./bake.so")
    w = 512
    dest = np.empty((w, w, 3), "B")
    bc.eyes(w, P(dest))
    Image.fromarray(dest).save("eye.png")
    w = 1280
    h = 1120
    q = Model(O, True).render(w, h, center=(-0.0090625, 1.5000625, 0), span=0.160, raw=True)
    x = (np.arange(w) + 0.5) * 160 / w - 89
    r = np.where(x < -20, (-41 - x) / 29.6, x / 39.3)
    _, up, dn = rim(1, np.clip(r, 0, 1))
    c = np.ascontiguousarray(np.c_[up, dn], "f")
    dest = np.empty((h, w, 3), "B")
    bc.portrait(w, h, P(q), P(c), P(dest))
    Image.fromarray(dest).save("makeup.png")


if __name__ == "__main__":
    cosmetics()
