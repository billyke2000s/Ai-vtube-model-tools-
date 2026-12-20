from viz import *
from violet13 import smooth
import subprocess, sys, multiprocessing as mp

rev = "18" if "v18" in sys.argv else "17"
m = Model(read(f"Midnight_Violet_v{rev}.vrm"))
frames = json.load(open(f"anim{rev}.json"))
g, d, a = m.X
shape = {
    i: np.stack([a(b["POSITION"]) for b in mesh["primitives"][0]["targets"]])
    for i, mesh in enumerate(g["meshes"])
    if "targets" in mesh["primitives"][0]
}


def pose(j):
    f = frames[j]
    T = np.array(f["M"], dtype="f").reshape(-1, 4, 4).transpose(0, 2, 1)
    flip = np.array([-1, 1, -1], "f")
    for i, (x, n, t, uv, tex, cut, cu, h) in m.M.items():
        if i in shape:
            weights = f["shapes"][g["meshes"][i]["name"].replace(" ", "_")]
            x = x + np.tensordot(np.float32(weights), shape[i], axes=1)
        M = (T[h["JOINTS_0"]] * h["WEIGHTS_0"][:, :, None, None]).sum(1)
        x = np.einsum("bij,bj->bi", M[:, :3, :3], x) + M[:, :3, 3]
        n = np.einsum("bij,bj->bi", M[:, :3, :3], n)
        m.D[i] = (x * flip, n * flip)


def shot(j, w=1080, h=1350, ss=2):
    if rev == "18" and 267 <= j < 447:
        # A full turn with the hair and body hidden. Render the exported mesh itself.
        t = (j - 267) / 179
        m.pose()
        o = m.render(
            w=w * ss,
            h=h * ss,
            span=0.151,
            center=(-0.005, 1.427, -0.043),
            angle=360 * (t - np.sin(2 * np.pi * t) * 0.42 / (2 * np.pi)),
            el=10 + 26 * np.sin(np.pi * t) ** 2,
            raw=True,
            ids=[19],
        )
        p = np.empty((h, w, 3), "B")
        lib.studio(w, h, ss, P(o), P(p))
        return p
    if rev == "18" and j >= 447:
        j -= 180
    pose(j)
    t = j / 30
    r = lambda a, b: smooth((t - a) / (b - a))
    # Show the complete set until the first switch, track the repaired lock
    # as she turns, then show the jewellery coming back one piece at a time.
    close = r(3.23, 4.25) - r(4.36, 5.00)
    wide = r(9.7, 10.8) - r(12.15, 13.55)
    angle = 1.4 + 8.0 * close + 3.9 * np.sin(t * 0.91)
    el = 1.3 + 2.8 * close
    s = 0.358 - 0.132 * close + 0.351 * wide
    cc = (
        np.array([-0.011, 1.524, -0.016])
        + np.array([0.151, -0.089, -0.01]) * wide
        + np.array([-0.032, -0.027, 0.058]) * close
    )
    if rev == "18":
        collar = r(1.42, 2.63) - r(3.22, 4.24) + r(4.58, 5.4) - r(6.02, 6.95)
        s -= 0.129 * collar
        cc += np.array([0.006, -0.094, -0.01]) * collar
        el -= 6 * collar
        angle += 5 * collar
    o = m.render(w=w * ss, h=h * ss, span=s, center=cc, angle=angle, el=el, raw=True)
    p = np.empty((h, w, 3), "B")
    lib.studio(w, h, ss, P(o), P(p))
    return p


if __name__ == "__main__":
    if "final" not in sys.argv:
        sheet(
            f"poses{rev}.png",
            [
                [shot(i, 276, 345, 1) for i in r]
                for r in [
                    [0, 36, 67, 102],
                    [115, 127, 136, 148],
                    [164, 200, 226, 247],
                    [270, 318, 356, 406] if rev == "18" else [270, 330, 360, 410],
                ]
            ],
        )
    else:
        with mp.get_context("fork").Pool(4) as pool:
            p = subprocess.Popen(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-y",
                    "-f",
                    "rawvideo",
                    "-vcodec",
                    "rawvideo",
                    "-pix_fmt",
                    "rgb24",
                    "-s",
                    "1080x1350",
                    "-r",
                    "30",
                    "-i",
                    "pipe:0",
                    "-an",
                    "-vcodec",
                    "libx264",
                    "-crf",
                    "15",
                    "-preset",
                    "fast",
                    "-threads",
                    "4",
                    "-pix_fmt",
                    "yuv420p",
                    "-movflags",
                    "+faststart",
                    f"Midnight_Violet_v{rev}_Motion.mp4",
                ],
                stdin=subprocess.PIPE,
            )
            for j, im in enumerate(pool.imap(shot, range(600 if rev == "18" else 420))):
                p.stdin.write(im.tobytes())
                if j % 30 == 0:
                    print(j, flush=True)
            p.stdin.close()
            assert p.wait() == 0
