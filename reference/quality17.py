from viz import *
import os, zipfile, itertools


def check(f, mob=False):
    X = read(f)
    g, d, a = X
    m = Model(X)
    r = g["extensions"]["VRM"]
    groups = r["blendShapeMaster"]["blendShapeGroups"]
    gs = {b["name"]: b for b in groups}
    names = list(bones(X))
    print(
        f,
        "triangles",
        sum(len(k[2]) for k in m.M.values()),
        "textures",
        len(m.T),
        "expressions",
        len(groups),
        "joints",
        len(names),
    )
    for tex in m.T.values():
        assert tex.shape[-1] == 4 and tex.ndim == 3
    for idx, me in enumerate(g["meshes"]):
        x, n, t, uv, tex, _, _, h = m.M[idx]
        assert np.max(h["JOINTS_0"]) < len(names)
        assert np.min(h["WEIGHTS_0"]) >= 0
        assert abs(np.sum(h["WEIGHTS_0"], axis=1) - 1).max() < 2e-6
        assert t.min() >= 0 and t.max() < len(x)
        assert np.all(np.isfinite(x)) and np.all(np.isfinite(n))
    for e in groups:
        bs = e["binds"]
        for b in bs:
            mesh0 = g["meshes"][b["mesh"]]
            assert b["index"] < len(mesh0["weights"]) and 0 <= b["weight"] <= 100
        m.pose({e["name"]: 1})
        for k in [2, 4, 9, 10, 11, 12]:
            assert np.isfinite(m.D[k][0]).all()
        gap0 = np.abs(m.D[9][0][:76] - m.D[4][0][572:648]).max()
        if "17" in f:
            assert gap0 < 1e-6, (e["name"], gap0)
    x0 = m.pose(arms=65).D[0][0] * 1000
    for sign, s in [(1, "left"), (-1, "right")]:
        mask = (
            ((x0[:, 0] + 4) * sign > 100)
            & (x0[:, 1] > 1196)
            & (x0[:, 1] < 1307)
            & (x0[:, 2] > 85)
            & (abs(x0[:, 0] + 4) < 154)
        )
        same = (x0[:, 0] * sign > 203) & (x0[:, 1] < 1080) & (x0[:, 1] > 973)
        for ang in [-20, -39]:
            raised = (
                m.pose(
                    turn={
                        s + "Shoulder": [0, 0, -sign * 17],
                        s + "UpperArm": [0, 0, ang * sign],
                        s + "LowerArm": [0, 0, -64 * sign],
                    }
                ).D[0][0]
                * 1000
            )
            gap = np.linalg.norm((raised - x0)[mask], axis=1)
            print(
                s,
                ang,
                "outer cup displacement mm median/95%/peak",
                np.percentile(gap, [50, 95, 100]).round(2),
                "arm movement median mm",
                np.median(np.linalg.norm((raised - x0)[same], axis=1)).round(2),
            )
    if "17" in f:
        for key in [
            "Joy",
            "Fun",
            "Smile",
            "Grin",
            "Smirk",
            "Laugh",
            "Sad",
            "Pout",
            "A",
            "E",
            "O",
            "I",
            "U",
        ]:
            assert len(gs[key]["binds"]) >= 2
        for k in ["BustLeft", "BustRight"]:
            h = m.M[0][-1]
            mask = h["JOINTS_0"] == names.index(k)
            w = h["WEIGHTS_0"][mask]
            print(k, "influences", len(w), w.max().round(4))
            assert len(w) > 100
        print("motion weights and all expression checks passed")
    return m


for version in ["17", "17_Mobile"]:
    m = check("Midnight_Violet_v" + version + ".vrm")
    if version == "17_Mobile":

        def render(e, arm=False):
            t = {"leftUpperArm": [0, 0, -20], "leftShoulder": [0, 0, -14], "rightUpperArm": [0, 0, -66]}
            return m.pose(exp={e: 1}, turn=t if arm else {}, arms=0 if arm else 66).render(
                330, 450, span=0.51, center=(-0.008, 1.378, 0), ss=2
            )

        sheet("mobqa17.png", [[render("Smile"), render("Joy", True), render("Laugh")]])
from anatomy import bundle

for tag in ["17", "17_Mobile"]:
    m = Model(read("Midnight_Violet_v" + tag + ".vrm"))
    x, t, W, j, r, J, body, mid = bundle(m)
    q = (x[:, 1] > 1348) & (x[:, 1] < 1455) & (abs(x[:, 0] + 6) < 83) & body
    e = np.sort(np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), axis=1)
    e, n = np.unique(e, return_counts=True, axis=0)
    print(
        tag, "edges open", np.sum((n == 1) & q[e].any(1)), "nonmanifold", np.sum((n > 2) & q[e].any(1))
    )
    assert not np.any((n != 2) & q[e].any(1))
    for rot in [[25, 31, 18], [-23, 35, -15], [0, 47, 0], [-26, -38, 13], [26, -18, -20], [0, -47, 0]]:
        m.pose(turn={"neck": np.multiply(rot, 0.3), "head": rot}, arms=68)
        allpos = np.vstack([m.D[k][0] for k in [0, 1, 2, 4]]) * 1000
        new = allpos[j]
        assert np.max(np.linalg.norm((new[r] - allpos)[q[r]], axis=1)) < 0.0001
    for side, ix, c in [("Blink_R", 6, -0.055), ("Blink_L", 5, 0.018)]:
        for ang, el in [(0, 0), (-16, -12), (15, 10), (0, -25), (0, 25), (33, -18), (-35, 14)]:
            p = m.pose({side: 1}).render(
                760, 398, span=0.060, center=(c, 1.533, 0.038), angle=ang, el=el, raw=True
            )
            white = (p[:, :, 1] > 120) & (p[:, :, 2] > 120) & (p[:, :, 3] > 120) & (p[:, :, 7] == ix)
            assert not white.any()
    # check the original texture artefact in its UV triangle
    print("eyeliner RGB maximum", m.T[3][288:304, 132:149, :3].max())
    assert m.T[3][288:304, 132:149, :3].max() < 55
    assert np.all(m.M[13][-1]["JOINTS_0"][:-173, 0] == J["head"])
    assert np.all(m.M[13][-1]["JOINTS_0"][-173:-113, 0] == J["CharmLink"])
    assert np.all(m.M[13][-1]["JOINTS_0"][-113:, 0] == J["CharmCross"])
    print(tag, "passed")
# Compare the fully activated morphs against removal of the corresponding
# meshes. The result must be identical from multiple oblique angles.
for tag in ["17", "17_Mobile"]:
    m = Model(read("Midnight_Violet_v" + tag + ".vrm"))
    ids = {"HideClip": 17, "HideCuff": 18, "HideChoker": 19}
    for combination in range(8):
        active = [n for b, n in enumerate(ids) if combination & (1 << b)]
        rot = [[-23, 36, 13], [22, -41, -11], [0, 0, 0], [25, 21, -17]][combination % 4]
        p = m.pose(
            exp={"A": 0.32, "Blink_L": 0.77, "Smile": 0.52, **dict.fromkeys(active, 1.0)},
            turn={"head": rot, "neck": np.multiply(rot, 0.25)},
            arms=64,
        )
        for az, el in [(0, 0), (38, 14), (-44, -18), (104, -12)]:
            cam = dict(
                w=400, h=474, span=0.35, center=(-0.006, 1.516, -0.035), angle=az, el=el, raw=True
            )
            q = p.render(**cam)
            if active:
                assert not np.isin(q[:, :, 7], [ids[k] for k in active]).any(), (tag, active, az)
                assert np.array_equal(
                    q[:, :, :4], p.render(**cam, hide=[ids[k] for k in active])[:, :, :4]
                )
    print(tag, "all 8 combinations matched mesh visibility at 4 angles each")
    # Project under the cheek. Look for isolated warm islands against the hair.
    for angle in [18, 32, 47]:
        o = m.pose().render(1180, 1368, span=0.109, center=(-0.041, 1.47, 0.048), angle=angle, raw=True)
        for y in range(590, 812):
            bright = (o[y, :, 1] > 115) & (o[y, :, 7] >= 0)
            runs = np.flatnonzero(bright)
            if len(runs):
                # Only the first transition matters. Other transitions can be lips or shadows.
                i = runs[0]
                if i + 36 < len(bright) and o[y, i, 7] in (1, 2) and i < 500:
                    assert not (o[y, i : i + 36, 1] < 50).any(), (tag, angle, i, y)
    print(tag, "inner lock regression passed")
