from split import *

C = X[T].mean(axis=1)
x, y, z = C.T
r = np.hypot((x + 6) / 64, (z + 56) / 58)
a = abs(x + 6)
# hair
ht = 1408 - np.maximum(np.clip((z + 12) * 0.76, 0, 51), np.clip((-z - 118) * 1.7, 0, 54))
ht += np.clip((a - 116) * 0.85, 0, 40)
hi = (y > 1420) | ((r > 1.07) & (y > ht) & (a < 132))
hi = hi & parts(X, T[hi])[0][T[:, 0]]
lo = (y < 1341 + np.maximum(a - 110, 0) * 1.52) & (y < 1412)
lo = lo & parts(X, T[lo])[0][T[:, 0]]
if __name__ == "__main__":
    print((hi & lo).sum())
    status(X, T[hi])
    status(X, T[lo])


def resample(p, f):
    d = np.r_[0, np.cumsum(norm(np.roll(p, -1, axis=0) - p))]
    return np.stack([np.interp(f, d / d[-1], np.r_[r, r[0]]) for r in p.T], 1), d[:-1] / d[-1]


def connect(B, D, b, d):
    i = j = 0
    t = []
    while i < len(B) or j < len(D):
        a = B[i % len(B)]
        c = D[j % len(D)]
        if j == len(D) or (
            i < len(B) and (b[i + 1] if i + 1 < len(B) else 1) <= (d[j + 1] if j + 1 < len(D) else 1)
        ):
            t.append([a, c, B[(i + 1) % len(B)]])
            i += 1
        else:
            t.append([a, c, D[(j + 1) % len(D)]])
            j += 1
    return t


def join(x, t, A, B, n=64, steps=8, kind=0):
    B = B[::-1]
    f = np.arange(n) / n
    p, b = resample(x[A], f)
    costs = [np.mean(norm(p - resample(x[np.roll(B, i)], f)[0])) for i in range(len(B))]
    B = np.roll(B, np.argmin(costs))
    q, d = resample(x[B], f)
    for y in np.linspace(0, 1, steps + 1)[1:-1]:
        r = (1 - y) * p + y * q
        if kind == 0:
            r[:, 1] += np.sin(np.pi * y) * (11 + 12 * smooth((abs(p[:, 0]) - 55) / 70))
            r[:, 0] += (q[:, 0] - p[:, 0]) * np.sin(np.pi * y) * 0.055
        D = np.arange(n) + len(x)
        x = np.vstack([x, r])
        t = np.vstack([t, connect(A, D, b, f)])
        A, b = D, f
    return x, np.vstack([t, connect(A, B, b, d)]).astype("i")


def build_base():
    B = loops(T[lo])[0]
    A = loops(T[hi])[3]
    x, t = join(X, T[hi | lo], B, A, 88, 11)
    x, t, s = compact(x, t)
    print("to fill", len(x), len(t), flush=True)
    mesh = mf.PyTMesh()
    mesh.set_quiet(True)
    mesh.load_array(x, t)
    mesh.fill_small_boundaries(0, True)
    x, t = mesh.return_arrays()
    print("after", len(x), len(t))
    x, t = clean(x, t)
    status(x, t)
    np.savez("filled", x=x, t=t)
    # reduce
    x, t = fs.simplify(x, t, target_count=60600, agg=5)
    print("simp", len(x), len(t))
    status(x, t)
    np.savez("simple", x=x, t=t)


if __name__ == "__main__":
    build_base()
