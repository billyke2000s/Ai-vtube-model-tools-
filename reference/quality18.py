"""Tests for the two v18 editions. Run in the reference directory after packing."""

from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import numpy as np
from base import mesh, texture
from collar16 import Model, bundle, read


def check(m, small):
    n, rows = (80, 13) if small else (128, 19)
    x, t, W, j, _, J, _, _ = bundle(m)
    near = W[:, [k.startswith("hair") for k in J]].sum(1) < 0.4
    t = t[
        near[t].all(1)
        & (x[t, 1].max(1) > 1380)
        & (x[t, 1].min(1) < 1453)
        & (abs(x[t, 0].mean(1)) < 118)
    ]
    cut = (2, 6, 9) if small else (3, 8, 13)
    # Test the velvet shell separately from the ornamental metalwork.
    nv = n * rows
    Q = m.D[19][0][:nv].reshape(rows, n, 3) * 1000
    tri = m.M[19][2]
    shell = tri[(tri < nv).all(1)]
    assert len(shell) == 2 * nv and len(np.unique(shell)) == nv
    assert not np.any((tri.min(1) < nv) & (tri.max(1) >= nv))
    edges = np.concatenate([shell[:, [0, 1]], shell[:, [1, 2]], shell[:, [2, 0]]])
    unique, count = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
    assert np.all(count == 2) and len(np.unique(edges, axis=0)) == len(edges)
    # Every circumferential and vertical edge must join, including both wrap seams.
    ids = np.arange(nv).reshape(rows, n)
    links = {tuple(e) for e in unique}
    for direction in (0, 1):
        for u, v in zip(ids.ravel(), np.roll(ids, 1, axis=direction).ravel()):
            assert (min(u, v), max(u, v)) in links
    ring = Q[cut[1]]
    y = ring[:, 1]
    az = np.unwrap(np.arctan2(ring[:, 0] + 5, ring[:, 2] + 44))
    assert np.max(abs(np.diff(np.r_[az, az[0] + 2 * np.pi]) - 2 * np.pi / n)) < 0.0001
    assert np.ptp(y) < 8 and np.max(abs(y - np.roll(y, 1))) < 0.65
    assert np.max(abs(2 * y - np.roll(y, -1) - np.roll(y, 1))) < 0.10
    print("Closed ribbon with", len(shell), "triangles, centreline range mm", round(np.ptp(y), 3))

    def clearance(rot):
        m.pose(turn={"neck": np.multiply(rot, 0.25), "head": rot}, arms=66)
        Q = m.D[19][0][: n * rows].reshape(rows, n, 3) * 1000
        rings = Q[list(cut)]
        pts = np.concatenate([rings, (rings + np.roll(rings, -1, axis=1)) * 0.5], axis=1).reshape(-1, 3)
        X = np.vstack([m.D[k][0] for k in [0, 1, 2, 4]])[j][t] * 1000
        E = X[:, 1] - X[:, 0]
        F = X[:, 2] - X[:, 0]
        cen = Q[cut[1]].mean(0)
        gaps = []
        for p in pts:
            O = cen.copy()
            O[1] = p[1]
            R = np.linalg.norm(p - O)
            D = (p - O) / R
            H = np.cross(D, F)
            det = (E * H).sum(1)
            inv = 1 / np.where(abs(det) < 1e-12, 1e-12, det)
            S = O - X[:, 0]
            u = (S * H).sum(1) * inv
            Q0 = np.cross(S, E)
            v = (D * Q0).sum(1) * inv
            dist = (F * Q0).sum(1) * inv
            hits = dist[(u >= -1e-6) & (v >= -1e-6) & (u + v <= 1.000001) & (dist > 1)]
            assert len(hits), (rot, p)
            gaps.append(R - hits.min())
        return np.array(gaps).reshape(3, -1)

    for rot in [
        [0, 0, 0],
        [18, 27, 10],
        [-16, -34, -14],
        [0, 46, 0],
        [-23, 35, -15],
        [25, 31, 18],
        [-26, -38, 13],
    ]:
        g = clearance(rot)
        assert 0.25 < g.min() and g.max() < 5.5, (rot, g.min(), g.max())
        print(rot, g.size, "outer face samples, radial gap (mm)", g.min().round(2), g.max().round(2))


def verify(small):
    tag = "_Mobile" if small else ""
    name = "Midnight_Violet_v18" + tag
    with ZipFile(name + "_Embedded.zip") as z:
        assert (
            z.namelist() == [name + ".vrm"]
            and z.read(name + ".vrm") == Path(name + ".vrm").read_bytes()
        )
    m = Model(read(name + ".vrm"))
    g, _, a = m.X
    prior = read("Midnight_Violet_v17" + tag + ".vrm")
    assert len(g["meshes"]) == 20 and g["meshes"][:19] == prior[0]["meshes"][:19]
    assert g["nodes"] == prior[0]["nodes"] and g["skins"] == prior[0]["skins"]
    for k in [
        "materialProperties",
        "secondaryAnimation",
        "humanoid",
        "blendShapeMaster",
        "firstPerson",
    ]:
        assert g["extensions"]["VRM"][k] == prior[0]["extensions"]["VRM"][k]
    # Ignore the choker's old morph and geometry. All earlier arrays stay bit identical.
    for k in [*range(257), 263, 264]:
        assert np.array_equal(a(k), prior[2](k))
    for i in range(8):
        assert np.array_equal(texture(m.X, i), texture(prior, i))
    check(m, small)
    items = {17: "Crescent_Star_Clip.glb", 18: "Silver_Helix_Cuff.glb", 19: "Violet_Velvet_Choker.glb"}
    base = name + "_VCam_Base.vrm"
    with TemporaryDirectory() as td, ZipFile(name + "_VCam.zip") as z:
        assert sorted(z.namelist()) == sorted([base, *items.values(), "START_HERE.txt"])
        assert z.testzip() is None

        def unpack(n):
            path = Path(td) / n
            path.write_bytes(z.read(n))
            return read(path)

        B = unpack(base)
        root, _, acc = B
        assert root["meshes"] == g["meshes"][:17] and root["nodes"] == g["nodes"][:115]
        assert root["scenes"][0]["nodes"] == g["scenes"][0]["nodes"][:-3]
        assert root["skins"] == g["skins"] and root["materials"] == g["materials"][:8]
        r0 = root["extensions"]["VRM"]
        r = g["extensions"]["VRM"]
        assert r0["materialProperties"] == r["materialProperties"][:8]
        assert r0["secondaryAnimation"] == r["secondaryAnimation"] and r0["humanoid"] == r["humanoid"]
        assert r0["firstPerson"]["meshAnnotations"] == r["firstPerson"]["meshAnnotations"][:-3]
        assert (
            r0["blendShapeMaster"]["blendShapeGroups"] == r["blendShapeMaster"]["blendShapeGroups"][:68]
        )
        assert len(root["accessors"]) == 245 and len(root["bufferViews"]) == 253
        for k in range(245):
            assert np.array_equal(acc(k), a(k))
        for k in range(8):
            assert np.array_equal(texture(B, k), texture(m.X, k))
        # In the same pose the base must be indistinguishable from hiding just the new set.
        b = Model(B)
        for az in [0, 38, -50, 145]:
            args = dict(turn={"head": [12, -18, 9], "neck": [2, -4, 1]}, exp={"Smile": 0.7}, arms=66)
            view = dict(w=400, h=480, span=0.368, center=(-0.005, 1.51, -0.014), angle=az, raw=True)
            assert np.array_equal(
                b.pose(**args).render(**view), m.pose(**args).render(**view, hide=list(items))
            )
        for i, filename in items.items():
            X = unpack(filename)
            doc = X[0]
            assert (
                len(doc["meshes"]) == 1
                and len(doc["nodes"]) == 1
                and not {"skins", "animations", "extensions"}.intersection(doc)
            )
            assert not any("uri" in k for k in doc["buffers"] + doc["images"])
            assert "targets" not in doc["meshes"][0]["primitives"][0]
            p0, t0, h0 = mesh(m.X, i)
            p1, t1, h1 = mesh(X, 0)
            flip = np.array([-1, 1, -1])
            ref = p0 * flip
            mid = (ref.min(0) + ref.max(0)) * 0.5
            assert np.max(abs(p1 + mid - ref)) < 1e-7 and np.array_equal(t0, t1)
            assert set(h1) == {"POSITION", "NORMAL", "TEXCOORD_0"} and np.array_equal(
                h0["NORMAL"] * flip, h1["NORMAL"]
            )
            assert np.array_equal(h1["TEXCOORD_0"], h0["TEXCOORD_0"])
            assert np.array_equal(texture(X, 0), texture(m.X, 7))
            print(filename, len(t1), "triangles, matches embedded rest surface")
        print(base, "passed", sum(len(p[2]) for p in b.M.values()), "triangles")


if __name__ == "__main__":
    for small in [False, True]:
        verify(small)
