from base import *
import scipy.sparse as sp
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation as Rot
import fast_simplification as fs
from collections import Counter

flip = np.array([-1, 1, -1])


def compact(x, t):
    sel, nt = np.unique(t, return_inverse=True)
    return x[sel], nt.reshape(-1, 3).astype("i"), sel


def smooth(a):
    a = np.clip(a, 0, 1)
    return a * a * (3 - 2 * a)


def norm(x):
    return np.linalg.norm(x, axis=-1)


def unit(x):
    return x / np.maximum(1.0e-10, norm(x)[..., None])


def edges(t):
    return np.vstack((t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]))


def adj(x, t):
    e = edges(t)
    m = sp.csr_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(x), len(x)))
    return m + m.T


def blur(x, t, sl, iter=1, rate=0.5):
    m = adj(x, t)
    m = sp.diags(1 / np.maximum(np.array(m.sum(axis=1)).ravel(), 1)) @ m
    for i in range(iter):
        sl = sl + rate * (m @ sl - sl)
    return sl


def normals(x, t, reps=1):
    tri = x[t]
    face = unit(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]))
    n = np.zeros(x.shape)
    for i in range(3):
        np.add.at(n, t[:, i], face)
    n = unit(n)
    return unit(blur(x, t, n, reps)) if reps else n


def loops(t):
    e = edges(t)
    _, i, c = np.unique(np.sort(e, axis=1), axis=0, return_index=True, return_counts=True)
    e = e[i[c == 1]]
    links = {}
    for a, b in e:
        links.setdefault(a, []).append(b)
    res = []
    while links:
        a = next(iter(links))
        p = [a]
        while a in links:
            n = links[a].pop()
            if not links[a]:
                del links[a]
            if n in p:
                j = p.index(n)
                res.append(np.array(p[j:]))
                p = p[:j]
                if not p:
                    break
            a = n
            p.append(a)
        else:
            print("open loop")
            break
    return sorted(res, key=len, reverse=True)


def parts(x, t):
    X, T, S = compact(x, t)
    cc, k = sp.csgraph.connected_components(adj(X, T), directed=False)
    m = np.full(len(x), -1)
    m[S] = k
    return [m == j for j in np.argsort(-np.bincount(k))]


def status(x, t):
    print(len(x), len(t))
    for b in loops(t)[:15]:
        print(len(b), x[b].min(0).round(1), x[b].max(0).round(1))


def welded(X, i=0):
    x, t, h = mesh(X, i)
    u, idx, iv = np.unique(
        (x.astype("d") * 1000).round(4), axis=0, return_index=True, return_inverse=True
    )
    return u, iv[t].astype("i"), h, idx, iv


if __name__ == "__main__":
    x, t, h, idx, iv = welded(O)
    for m in parts(x, t[(x[t, 1].mean(1) > 1403) & (x[t, 1].mean(1) < 1442)])[:10]:
        print(m.sum(), x[m].min(0), x[m].max(0))
    print("normals")
    print(np.mean((normals(x, t) * h["NORMAL"][idx]).sum(1)))
    print("whole")
    status(x, t)
