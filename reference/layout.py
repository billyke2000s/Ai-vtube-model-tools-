"""Fail early on a different rig. This is a case study with fixed landmark indices."""

from pathlib import Path


def check_files():
    names = [Path("upload/source.glb"), Path("upload/rig.vrm")]
    if not all(p.is_file() for p in names):
        raise SystemExit(
            "This reference needs two private inputs. For other avatars see docs/porting.md or tools/vrm_tools.py."
        )
    if not __debug__:
        raise SystemExit("Keep Python assertions enabled for the case study.")
    return names


def check_shape(source, rig, mesh, texture):
    import numpy as np

    for X, expected in [(source, (1, 28, 30, 558)), (rig, (19, 90, 110, 226))]:
        g = X[0]
        actual = (len(g["meshes"]), len(g["skins"][0]["joints"]), len(g["nodes"]), len(g["accessors"]))
        if actual != expected:
            raise SystemExit(
                f"Different case layout {actual}, expected {expected}. Re-map before running. See docs/porting.md."
            )
        assert all("byteStride" not in v for v in g["bufferViews"])
        for i in range(len(g["meshes"])):
            x, faces, h = mesh(X, i)
            assert faces.size and faces.min() >= 0 and faces.max() < len(x)
            assert h["NORMAL"].shape == x.shape and h["TEXCOORD_0"].shape == (len(x), 2)
            assert all(np.isfinite(arr).all() and len(x) == len(arr) for arr in h.values())
            assert h["JOINTS_0"].max() < expected[1]
    x, faces, h = mesh(source, 0)
    assert x.shape == (178738, 3) and faces.shape == (206210, 3)
    assert h["TANGENT"].shape == (len(x), 4)
    assert all(texture(source, i).shape == (2048, 2048, 4) for i in [0, 1])
    names = [rig[0]["nodes"][i]["name"] for i in rig[0]["skins"][0]["joints"]]
    assert [names[k] for k in (0, 11, 31, 32)] == ["hips", "upperChest", "neck", "head"]
    assert "VRM" in rig[0]["extensions"]
