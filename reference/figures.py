"""Render the public case-study figures from the real meshes. Run after replay.sh.

Only static WebP figures are written. Inspect the results before sharing them.
"""

from pathlib import Path
import subprocess
import numpy as np
from viz import Model, O, P, lib, read

out = Path("figures")
out.mkdir(exist_ok=True)
source = Model(O, True)
v16 = Model(read("Midnight_Violet_v16.vrm"))
v17 = Model(read("Midnight_Violet_v17.vrm"))
avatar = Model(read("Midnight_Violet_v18.vrm"))


def capture(
    m=avatar, angle=0, el=0, span=0.345, center=(-0.010, 1.522, -0.024), exp=None, ids=None, turn=None
):
    def draw(width, height):
        m.pose(arms=66, exp=exp or {}, turn=turn or {})
        ss = 3
        raw = m.render(
            w=width * ss, h=height * ss, span=span, center=center, angle=angle, el=el, ids=ids, raw=True
        )
        pix = np.empty((height, width, 3), "B")
        lib.studio(width, height, ss, P(raw), P(pix))
        return pix.tobytes()

    return draw


def views(name, width, height, *cameras):
    # One render pass per camera. FFmpeg packs the views in their listed order.
    path = out / (name + ".webp")
    args = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{width}x{height}",
        "-i",
        "pipe:0",
        "-vf",
        f"tile={len(cameras)}x1:nb_frames={len(cameras)}:padding=5:color=0x1b1723",
        "-frames:v",
        "1",
        "-c:v",
        "libwebp",
        "-quality",
        "94",
        "-compression_level",
        "6",
        str(path),
    ]
    subprocess.run(args, input=b"".join(c(width, height) for c in cameras), check=True)
    print(path, path.stat().st_size, flush=True)


views(
    "portrait",
    520,
    552,
    capture(angle=-14, el=1, span=0.374, center=(-0.011, 1.525, -0.023), exp={"Smile": 0.34}),
    capture(
        angle=3,
        el=2,
        span=0.372,
        center=(-0.011, 1.518, -0.023),
        exp={"Grin": 0.65, "Blink_R": 1},
        turn={"head": [1, 0, -5]},
    ),
    capture(angle=52, el=-3, span=0.376, center=(-0.011, 1.519, -0.023), exp={"Smile": 0.18}),
)
views(
    "source",
    630,
    542,
    *[capture(m, angle=36, el=1, span=0.408, center=(-0.01, 1.544, -0.023)) for m in [source, avatar]],
)
views(
    "jaw",
    364,
    270,
    *[
        capture(span=0.106, center=(-0.021, 1.452, 0.069), exp={"jawOpen": v})
        for v in (0, 0.10, 0.50, 1.0)
    ],
)
views(
    "hair",
    548,
    390,
    *[capture(m, angle=32, span=0.126, center=(-0.049, 1.470, 0.049)) for m in [v16, v17]],
)
views(
    "collar",
    480,
    310,
    *[capture(m, span=0.170, center=(-0.005, 1.413, -0.034), el=-6) for m in [v17, avatar]],
    capture(ids=[19], angle=155, el=39, span=0.148, center=(-0.005, 1.427, -0.044)),
)
views(
    "switches",
    442,
    470,
    *[
        capture(angle=10, span=0.365, center=(-0.010, 1.526, -0.018), exp=exp)
        for exp in ({"HideClip": 1, "HideCuff": 1, "HideChoker": 1}, {"HideChoker": 1}, {})
    ],
)
