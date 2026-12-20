def adjust(self, gain):
    def fetch(i, n):
        return self.p(i)["targets"][self.m[i]["extras"]["targetNames"].index(n)]["POSITION"]

    def change(i, n, r):
        k = fetch(i, n)
        was = self.get(k).astype(float) * F * 1000
        got = r.copy()
        if i == 9:
            got = was.copy()
            got[:76] = r[572:648]
            got[76:152] = got[:76]
            got[152:228] = got[:76] * 0.6
        self.set(k, got * F / 1000)

    section = self.get(self.p(4)["attributes"]["POSITION"]) * F * 1000
    topLine = section[572:611]
    for i in [2, 4]:
        x = self.get(self.p(i)["attributes"]["POSITION"]) * F * 1000
        xpos, y, z = x.T
        relative = xpos + 21
        u = np.clip(relative / 20.60, -1, 1)
        v = y - np.interp(xpos, topLine[:, 0], topLine[:, 1])
        low = v < 0
        if i == 4:
            v[572:648] = 0
            low[572:611] = False
            low[611:648] = True
        arc = np.maximum(0, 1 - u * u) ** 0.65
        # Live jawOpen and mouthClose are independent. Their sum lets lips meet while the chin remains down.
        jaw = self.get(fetch(i, "jawOpen")) * F * 1000 * gain
        jj = self.get(fetch(4, "jawOpen")) * F * 1000 * gain
        hi = jj[572:611]
        lo = jj[np.r_[572, 647:610:-1, 610]]

        def at(h):
            return np.stack([np.interp(xpos, topLine[:, 0], v) for v in h.T], axis=1)

        opening = at(hi - lo)
        factor = 0.42
        D = np.where(low[:, None], (1 - factor) * opening, -factor * opening)
        fall = np.exp(-((v / np.where(low, 12.8, 11.5)) ** 2)) * grad(26, 48, z)
        fall *= grad(1410, 1442, y)
        D *= fall[:, None]
        D[:, 2] += -4.32 * fall * arc
        soft = grad(4.6, 0.1, abs(v)) ** 2
        D *= (0.38 + 0.62 * soft)[:, None]
        D[:, 2] -= ((3.2 + 4.2 * grad(3, 13, abs(relative))) * soft + 1.06 * fall) * (arc**0.52)
        if i == 4:
            paired = np.arange(573, 610)
            bot = np.arange(647, 610, -1)
            D[bot] = D[paired] + (jj[paired] - jj[bot])
        change(i, "mouthClose", D)
        if i == 4:
            change(9, "mouthClose", D)
        for key in ["mouthRollUpper", "mouthRollLower"]:
            D = self.get(fetch(i, key)) * F * 1000
            # Roll the lip edge inward while keeping the top and bottom in contact.
            decay = grad(6.6, 0, abs(v)) * grad(29, 48, z)
            D[:, 2] = D[:, 2] * (1 - 0.40 * decay) - 0.42 * arc * decay
            if i == 4:
                D[paired, 2] = D[bot, 2] = 0.5 * (D[paired, 2] + D[bot, 2])
            change(i, key, D)
            if i == 4:
                change(9, key, D)


Rev.adjust = adjust
