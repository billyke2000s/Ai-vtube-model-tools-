from collar16 import *
from scipy.ndimage import gaussian_filter1d, maximum_filter1d


def profile(az, offset=0):
    return (
        1401.6
        + 30.6 * grad(0.04, 1.04, abs(az))
        - 5.7 * grad(1.91, 3.1, abs(az))
        + offset * (1 - 0.16 * grad(0.3, 1.1, abs(az)))
    )


def samples(m, n=96):
    a = np.linspace(-pi, pi, n, endpoint=False)
    levels = np.array([-10.0, -8, -4, 0, 4, 8.0, 10.0])
    f = hit(m)
    rings = []
    joints = []
    for level in levels:
        radius = []
        weight = []
        for az in a:
            y = profile(az, level)
            ds, W = f(az, y)
            if not len(ds):
                print("miss", az, y)
                ds = [0]
                W = [np.zeros(94)]
            radius.append(ds[0])
            weight.append(W[0])
        rings.append(radius)
        joints.append(weight)
    return a, levels, np.array(rings), np.array(joints)


if __name__ == "__main__":
    m = Model(read("Midnight_Violet_v15.vrm"))
    a, levels, r, w = samples(m, 72)
    print("max", r.max())
    print("influences", np.where(w.max((0, 1)) > 0.0001)[0])
    for i in range(72):
        if i % 2 == 0:
            print(round(a[i] * 180 / pi), round(profile(a[i])), r[:, i].round(1))
