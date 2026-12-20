def cloth(self):
    vid = self.g["images"][self.g["textures"][0]["source"]]["bufferView"]
    if self.small:
        self.data[vid] = subprocess.check_output(
            [
                "convert",
                "cloth_v13.png",
                "-filter",
                "Lanczos",
                "-resize",
                "1024x1024",
                "-strip",
                "PNG24:-",
            ]
        )
        return
    if (
        not Path("cloth_v13.png").exists()
        or os.stat("surface13.so").st_mtime > os.stat("cloth_v13.png").st_mtime
    ):
        stitcher = ct.CDLL("./surface13.so")
        m = self.model
        x, n, t, uv, tex, _, _, _ = m.M[0]
        x, n = m.pose(arms=65).D[0]
        pts = np.ascontiguousarray(np.c_[x * 1000, n, m.M[0][0][:, :2] * [-1000, 1000]], "f")
        col = np.array(tex[:, :, :3], order="C", copy=True)
        stitcher.tailor(col.shape[1], col.shape[0], len(t), P(t), P(uv), P(pts), P(col))
        open("cloth_v13.png", "wb").write(save_png(col))
    self.data[vid] = open("cloth_v13.png", "rb").read()


Rev.cloth = cloth
