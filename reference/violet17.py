from violet16 import *


def repair(suffix):
    model = Model(read("Midnight_Violet_v16" + suffix + ".vrm"))
    g, d, a = model.X
    data = [d[b["byteOffset"] : b["byteOffset"] + b["byteLength"]] for b in g["bufferViews"]]
    uvs = []
    faces = []
    points = []
    offset = 0
    for k in [1, 2]:
        x, n, t, uv, tex, _, _, h = model.M[k]
        assert tex is model.T[1] and len(x) == len(n) == len(uv)
        assert t.min() >= 0 and t.max() < len(x)
        uvs.append(uv)
        faces.append(t + offset)
        offset += len(x)
        points.append(np.c_[x * F * 1000, n * F, np.zeros((len(x), 2))])
    vs = np.ascontiguousarray(np.vstack(points), "f")
    uv = np.ascontiguousarray(np.vstack(uvs), "f")
    t = np.ascontiguousarray(np.vstack(faces), "i")
    assert vs.shape == (offset, 8) and uv.shape == (offset, 2) and np.isfinite(uv).all()
    assert np.all(tex[:, :, 3] == 255)
    col = tex[:, :, :3].copy(order="C")
    H, W, _ = col.shape
    so = ct.CDLL("./repair17.so")
    so.repair17.argtypes = [ct.c_int] * 3 + [ct.c_void_p] * 4
    so.repair17.restype = None
    so.repair17(W, H, len(t), P(t), P(uv), P(vs), P(col))
    delta = (col != tex[:, :, :3]).any(2).sum()
    assert 100 < delta < 0.015 * W * H
    print(suffix, delta, "changed of", W * H, "texels")
    data[g["images"][g["textures"][1]["source"]]["bufferView"]] = save_png(col)
    g["extensions"]["VRM"]["meta"].update(
        version="17.0" + (" Mobile" if suffix else ""),
        title="Midnight Violet • Silver Crescent 17" + (" Mobile" if suffix else ""),
    )
    g["asset"]["generator"] = "Midnight Violet • 17 / independently switchable jewellery"
    Path("stage17" + suffix + ".vrm").write_bytes(pkg(g, data))


if __name__ == "__main__":
    for suffix in ("", "_Mobile"):
        repair(suffix)
