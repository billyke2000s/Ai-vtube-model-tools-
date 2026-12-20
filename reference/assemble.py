from exportvrm import *
from atlas import *
from express import *
from details import extras, locks


def create(light=False):
    x, t, ha, W, B, X, nb, ts = surface()
    v = VRM(B)
    v.light = light
    if light:
        v.e["meta"].update(title="Midnight Violet • Mobile", version="12.0 Mobile")
    nbx = len(X)
    X, t, R, patches = build(X, t)
    W = np.vstack([W, boneW("head", X[nbx:])])
    ha = np.r_[ha, np.zeros(len(X) - nbx, bool)]
    N = normals(X, t)
    D = controls(X, R, ha)

    def expr(I):
        return {nm: d[I] for nm, d in D.items()}

    for k, name in enumerate(["Midnight • Original", "Bob & portrait", "Hands"]):
        I, T, uv = np.load("atlas%d.npz" % k).values()
        mat = v.mat(name, ("mini" if light else "tex") + str(k) + ".png")
        if k == 1:
            dynamic = np.any([norm(d[I]) > 0 for d in D.values()], axis=0)[T].any(1)
            for move in (False, True):
                pt, fi, sel = compact(X[I], T[dynamic == move])
                v.add(
                    "Facial contours" if move else name,
                    pt,
                    fi,
                    uv[sel],
                    W[I[sel]],
                    mat,
                    N[I[sel]],
                    expr(I[sel]) if move else {},
                    face=True,
                )
        else:
            v.add(name, X[I], T, uv, W[I], mat, N[I])
    P, F, I = compact(X, patches)
    uv = (P[:, :2] - [-89, 1570]) / [160, -140]
    v.add("Expressions", P, F, uv, W[I], v.mat("Makeup", "faceUV.png"), N[I], expr(I), True)
    Image.fromarray(np.array([list(palette().values())], dtype="B")).resize(
        (256, 32), Image.Resampling.NEAREST
    ).save("accents.png")
    eyeballs(v)
    eyeedge(v, X, R, D)
    mouth(v, X, R, D)
    extras(v, X[:nbx], W[:nbx], B, nb)
    locks(v, X[:nbx], W[:nbx], ha[:nbx])
    v.save("mobile.vrm" if light else "test.vrm")


if __name__ == "__main__":
    create()
    create(True)
