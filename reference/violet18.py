"""Replace only the existing choker and its hide target on the v17 avatar."""

from pathlib import Path

import numpy as np
from band18 import make
from violet16 import F, Model, Rev, pkg, read


class Collar(Rev):
    def __init__(self, small):
        self.post = "_Mobile" if small else ""
        self.model = Model(read("Midnight_Violet_v17" + self.post + ".vrm"))
        g, d, _ = self.model.X
        self.g = g
        self.data = [
            d[v.get("byteOffset", 0) : v.get("byteOffset", 0) + v["byteLength"]]
            for v in g["bufferViews"]
        ]
        assert [m["name"] for m in g["meshes"][17:]] == [
            "Crescent Star Clip",
            "Silver Helix Cuff",
            "Violet Velvet Choker",
        ]
        assert g["meshes"][19]["extras"]["targetNames"] == ["HideChoker"]
        p = g["meshes"][19]["primitives"][0]
        x, t, uv, N, j, w, n, rows = make(self.model, small)
        assert 0 <= t.min() and t.max() < len(x) < 65535
        pos = x * F * 0.001
        for key, val in dict(
            POSITION=pos, NORMAL=N * F, TEXCOORD_0=uv, JOINTS_0=j, WEIGHTS_0=w
        ).items():
            self.set(p["attributes"][key], val)
        self.set(p["indices"], t.ravel())
        self.set(p["targets"][0]["POSITION"], np.array([0.006, 1.410, 0.048]) - pos)
        g["extensions"]["VRM"]["meta"].update(
            title="Midnight Violet 18 / Embedded" + (" Mobile" if small else ""), version="18.0"
        )
        g["asset"]["generator"] = "Midnight Violet 18 / Silver crescent"
        name = "Midnight_Violet_v18" + self.post + ".vrm"
        Path(name).write_bytes(pkg(g, self.data))
        print(name, "choker", len(t), "triangles,", n, "sections,", rows, "rows")


if __name__ == "__main__":
    for small in [False, True]:
        Collar(small)
