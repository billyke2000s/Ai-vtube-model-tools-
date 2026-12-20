from geo import *
from carve import join
from functools import lru_cache

names = list(bones(V))
J = {name: j for j, name in enumerate(names)}


def weights(X, h):
    w = np.zeros((len(h["JOINTS_0"]), len(X[0]["skins"][0]["joints"])), np.float32)
    np.add.at(w, (np.arange(len(w))[:, None], h["JOINTS_0"]), h["WEIGHTS_0"])
    return w


def bind(W):
    j = np.argpartition(-W, 3, axis=1)[:, :4]
    w = np.take_along_axis(W, j, 1)
    w = w / np.maximum(w.sum(1, keepdims=True), 1e-7)
    w[w < 1e-6] = 0
    w /= w.sum(1, keepdims=True)
    j[w == 0] = 0
    return j.astype("H"), w.astype("f")


def hairclass(x, t):
    p = parts(x, t[x[t, 1].max(1) < 1460])
    y = x[:, 1]
    hair = np.logical_or.reduce([q for q in p[1:] if q.sum() > 2])
    # mark lower and rear hair via connected components through the neck region
    body = p[0]
    hair |= ((y >= 1452) & ((x[:, 2] < -98) | (abs(x[:, 0] + 6) > 95))) & ~body
    hair |= (y >= 1460) & (x[:, 0] < -76) & (x[:, 2] > 25) & (y < 1520)
    return hair


def chain(U):
    return np.array([J["hair%02d_%d" % (i, U)] for i in range(12)])


def skin(x, t, hair):
    x0, t0, h = mesh(O, 0)
    A = weights(O, h)
    nb = cKDTree(x0 * 1000)
    dist, k = nb.query(x, 4)
    s = 1 / (dist + 0.1) ** 2
    s /= s.sum(1, keepdims=True)
    a = np.sum(A[k] * s[:, :, None], axis=1)
    w = np.zeros((len(x), len(J)), np.float32)

    def setbone(name, amount):
        w[:, J[name]] = amount

    for b, name in enumerate(["hips", "spine", "chest", "upperChest", "neck", "head"]):
        setbone(name, a[:, b])
    for off, fo, side in [(8, 18, "left"), (13, 23, "right")]:
        for i, part in enumerate(["Shoulder", "UpperArm", "LowerArm", "Hand"]):
            setbone(side + part, a[:, off + i])
        for i, part in enumerate(["UpperLeg", "LowerLeg", "Foot", "Toes"]):
            setbone(side + part, a[:, fo + i])
    # skull and neck
    u, y, z = x.T
    ab = abs(u + 6)
    m = (y > 1330) & (ab < 149)
    neckscore = smooth((y - 1366) / 58) * smooth((104 - ab) / 58)
    headscore = smooth((y - 1420) / 37)
    headscore = np.maximum(headscore, smooth((z + 26) / 34) * smooth((y - 1400) / 26))
    headscore = np.maximum(headscore, smooth((ab - 55) / 29) * smooth((y - 1408) / 30))
    ht = m & (y >= 1404)
    w[m, 4:6] = 0
    w[m, 3] += np.maximum(0, 1 - w[m].sum(1))
    w[m] *= ((1 - neckscore[m]) * (1 - headscore[m]))[:, None]
    w[m, J["neck"]] = neckscore[m] * (1 - headscore[m])
    w[m, J["head"]] = headscore[m]
    w[hair] = 0
    w[hair, J["head"]] = 1
    # avoid strand weights dragging skin; smooth rotator cuff weights
    sw = blur(x, t, w, 5, 0.67)
    use = (1 - smooth((y - 1388) / 37)) * (0.33 + 0.67 * smooth((y - 1240) / 90))
    w += use[:, None] * (sw - w)
    w[(y > 1459) | hair] = 0
    w[(y > 1459) | hair, J["head"]] = 1
    # soft radial blend of 12 secondary chains, low influence above the jaw
    ang = np.arctan2(-(u + 6), -(z + 56))
    angles = np.array([0.31, 0.76, 1.14, 1.55, 2.04, 2.58, 3.03, -2.56, -2.02, -1.49, -0.86, -0.23])
    arc = np.cos(ang[:, None] - angles)
    o = arc.argsort(1)[:, -2:]
    p = np.exp((np.take_along_axis(arc, o, axis=1) - 1) * 14)
    p /= p.sum(1, keepdims=True)
    hdist = smooth((1486 - y) / 108) * hair
    for layer in [1, 2]:
        rr = smooth((1437 - y) / 72)
        mass = (1 - rr if layer == 1 else rr) * hdist
        w[np.arange(len(x))[:, None], chain(layer)[o]] = mass[:, None] * p
    w[hair, J["head"]] = 1 - hdist[hair]
    w[hair] = blur(x, t, w, 2, 0.45)[hair]
    w[w < 0.0001] = 0
    w /= w.sum(1, keepdims=True)
    return w


def arm(x, t, w, bones0, inHair):
    X = x.copy()
    for s, side in [(1, "left"), (-1, "right")]:
        p, e, v = [bones0[side + k].copy() for k in ("UpperArm", "LowerArm", "Hand")]
        r = Rot.from_euler("z", s * np.arctan2(p[1] - e[1], abs(p[0] - e[0])))
        d = Rot.from_euler("z", s * np.arctan2(e[1] - v[1], abs(v[0] - e[0])))
        E = p + r.apply(e - p)
        V = E + d.apply(v - e)
        mass = w[:, J[side + "UpperArm"]]
        hand = w[:, J[side + "LowerArm"]] + w[:, J[side + "Hand"]]
        score = mass + hand
        off = w[:, J[side + "Shoulder"]]
        ab = x[:, 0] * s
        # shoulder transition, avoid pulling chest
        # graph interpolation across armpit
        low = parts(x, t[x[t, 1].max(1) < 1196])
        sleeve = (low[1] | low[2]) & (ab > 100)
        y = x[:, 1]
        z = x[:, 2]
        live = (y >= 1160) & (y < 1410) & (ab > 60) & ~inHair
        fixed = (~live) | sleeve | low[0] | (z > 40) | (ab < 90) | ((ab > 203) & (y < 1340))
        d0 = smooth((ab - 100) / 95) * smooth((42 - z) / 74)
        score2 = np.where(live, d0, 0.0)
        score2[sleeve] = 1
        score2[low[0]] = 0
        M = adj(x, t)
        M = sp.diags(1 / np.maximum(np.array(M.sum(1)).ravel(), 1)) @ M
        for _ in range(42):
            score2 = np.where(fixed, score2, 0.91 * (M @ score2) + 0.09 * score2)
        score2 = blur(x, t, score2, 9, 0.7)
        score2 *= 1 - smooth((y - 1309) / 66) * smooth((155 - ab) / 47)
        score2[sleeve & (y < 1150)] = 1
        # lower-arm weights
        hand = smooth((e[1] + 64 - y) / 114) * score2
        hand[w[:, J[side + "Hand"]] > 0.1] = 1
        sw = smooth((ab - 65) / 68) * (1 - score2)
        mm = live | sleeve
        w[mm] = 0
        w[mm, J[side + "UpperArm"]] = (score2 - hand)[mm]
        w[mm, J[side + "LowerArm"]] = hand[mm]
        w[mm, J[side + "Shoulder"]] = sw[mm]
        w[mm, J["upperChest"]] = (1 - sw - score2)[mm]
        w /= w.sum(1, keepdims=True)
        phi = r.as_rotvec()[2] * score2 + (d.as_rotvec()[2] - r.as_rotvec()[2]) * hand
        Y = Rot.from_euler("z", phi[:, None]).apply(x - p) + p
        shift = E - (p + d.apply(e - p))
        Y += hand[:, None] * shift
        X += Y - x
        bones0[side + "LowerArm"] = E
        bones0[side + "Hand"] = V
    # rigid garment styling over chest with continuous spine transition
    a, y, z = x.T
    core = (low[0] | ((np.abs(a) < 115) & (y >= 1160) & (y < 1375))) & (y > 942) & ~inHair
    strength = smooth((y - 942) / 90) * smooth((1375 - y) / 47)
    strength *= np.where(y < 1170, 1, np.maximum(smooth((125 - abs(a)) / 53), smooth((z - 5) / 44)))
    q = np.zeros_like(w)
    s1 = smooth((y - 985) / 110)
    s2 = smooth((y - 1095) / 99)
    s3 = smooth((y - 1175) / 74)
    for k, l in zip(
        ["hips", "spine", "chest", "upperChest"], [1 - s1, s1 * (1 - s2), s2 * (1 - s3), s3]
    ):
        q[:, J[k]] = l
    w += ((core * strength)[:, None]) * (q - w)
    return X


def setup():
    x, t = np.load("simple.npz").values()
    hair = hairclass(x, t)
    # round mesh to avoid faceting
    x = blur(x, t, x, 1, 0.12)
    W = skin(x, t, hair)
    orig = {k: z.astype("d") * 1000 for k, z in bones(O).items()}
    B = {k: z.astype("d") * flip * 1000 for k, z in bones(V).items()}
    B.update(
        {
            "hips": orig["Hips"],
            "spine": orig["Spine"],
            "chest": orig["Spine1"],
            "upperChest": orig["Spine2"],
            "neck": [-6, 1392, -54],
            "head": [-8, 1463, -44],
            "leftEye": [17, 1534, 20],
            "rightEye": [-51, 1534, 6.5],
        }
    )
    for side in ["Left", "Right"]:
        for part, src in zip(
            ["UpperLeg", "LowerLeg", "Foot", "Toes", "Shoulder", "UpperArm", "LowerArm", "Hand"],
            ["UpLeg", "Leg", "Foot", "ToeBase", "Shoulder", "Arm", "ForeArm", "Hand"],
        ):
            B[side.lower() + part] = orig[side + src]
    for i, aa in enumerate(
        [0.31, 0.76, 1.14, 1.55, 2.04, 2.58, 3.03, -2.56, -2.02, -1.49, -0.86, -0.23]
    ):
        for j, (y, k) in enumerate([(1550, 0.89), (1472, 1.0), (1395, 1.03)]):
            B["hair%02d_%d" % (i, j)] = np.array(
                [-6 - k * 104 * np.sin(aa), y, -54 - k * 98 * np.cos(aa)]
            )
    X = arm(x, t, W, B, hair)
    # recover position of wrist centre for T pose
    return x, t, hair, W, B, X


if __name__ == "__main__":
    x, t, hair, W, B, X = setup()
    print("hair", hair.sum())
    from inspect3 import *

    print(B["leftHand"], B["rightHand"])
    print("max moves", norm((X - x)[hair]).max())
    m = temp(X, t)
    sheet("rig.png", [[m.render(w=1230, h=530, center=(0, 1.31, -0.05), span=1.62, ss=2, mode="clay")]])
    for s, sn in [(1, "left"), (-1, "right")]:
        V = B[sn + "Hand"]
        status(X, t[X[t, 0].mean(1) * s > abs(V[0]) - 37])


def hands(x, t, hair, W, B, X):
    # use full articulated hands down to the wrist
    v, vt, h, idx, iv = welded(V, 1)
    v *= flip
    w = weights(V, h)[idx]
    SRC = {k: z.astype("d") * flip * 1000 for k, z in bones(V).items()}
    body0 = X.copy()
    bound = []
    for s, side in [(1, "left"), (-1, "right")]:
        joint = side + "Hand"
        z = B[joint]
        t = t[X[t, 0].mean(1) * s < abs(z[0]) - 41].copy()
        L = next(l for l in loops(t) if np.mean(X[l, 0]) * s > 400)
        # fit hand at distal end of arm
        w0 = SRC[joint].copy()
        newB = np.array([z[0], X[L, 1].mean(), X[L, 2].mean() + 5.0])
        scale = np.array([1.0, 1.1, 1.04])
        for k in names:
            if k.startswith(side) and any(
                a in k for a in ["Hand", "Index", "Thumb", "Little", "Middle", "Ring"]
            ):
                B[k] = (SRC[k] - w0) * scale + newB
        vx, tt, sids = compact((v - w0) * scale + newB, vt[(v[vt, 0].mean(1) - w0[0]) * s > -14])
        D = loops(tt)[0]
        F = len(X)
        start = len(X) + len(vx)
        X, t = join(np.vstack([X, vx]), np.vstack([t, tt + F]), L, D + F, 25, 4, 1)
        e0 = len(X)
        W = np.vstack([W, w[sids], np.zeros((len(X) - start, len(J)))])
        alpha = smooth(((X[:, 0] - newB[0]) * s + 29) / 54)
        ids = np.r_[L, np.arange(start, len(X)), D + F]
        W[ids] = 0
        W[ids, J[joint]] = alpha[ids]
        W[ids, J[side + "LowerArm"]] = 1 - alpha[ids]
        handmask = np.isin(np.arange(len(X)), ids)
        bound.append((F, start, e0, v[sids], h["TEXCOORD_0"][idx[sids]]))
        X[handmask] = blur(X, t, X, 3)[handmask]
        hair = np.r_[hair, np.zeros(len(X) - F, bool)]
        x = np.vstack([x, X[F:]])
    # original scan for texture, synthetic hands assigned below
    return x, t, hair, W, B, X, len(body0)
