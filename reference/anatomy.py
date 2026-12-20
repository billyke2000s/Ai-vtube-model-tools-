from viz import *
import scipy.sparse as sp
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree


def bundle(mm):
    mids = [0, 1, 2, 4]
    verts = np.vstack([mm.M[i][0] for i in mids]) * [-1000, 1000, -1000]
    mid = np.hstack([np.full(len(mm.M[i][0]), i) for i in mids])
    t = []
    n = 0
    for i in mids:
        t.extend(mm.M[i][2] + n)
        n += len(mm.M[i][0])
    t = np.array(t)
    pt, j, ri = np.unique(verts, axis=0, return_index=True, return_inverse=True)
    names = list(bones(mm.X))
    J = {name: i for i, name in enumerate(names)}
    I = np.vstack([mm.M[i][-1]["JOINTS_0"] for i in mids])
    W = np.vstack([mm.M[i][-1]["WEIGHTS_0"] for i in mids])
    wt = np.zeros((len(verts), len(names)))
    np.add.at(wt, (np.arange(len(verts))[:, None], I), W)
    ww = wt[j]
    rt = ri.flatten()[t]
    e = np.vstack([rt[:, [0, 1]], rt[:, [1, 2]], rt[:, [0, 2]]])
    a = pt[e, 1].max(axis=1) < 1455
    A = coo_matrix((np.ones(a.sum()), e[a].T), shape=(len(pt), len(pt))).tocsr()
    count, z = connected_components(A, directed=False)
    body = z == np.bincount(z).argmax()
    return pt, rt, ww, j, ri.flatten(), J, body, mid
