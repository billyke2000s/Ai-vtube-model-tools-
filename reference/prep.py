from geo import *
import pymeshfix as mf


def clean(x, t):
    v, f = mf.clean_from_arrays(np.ascontiguousarray(x, "d"), np.ascontiguousarray(t, "i"))
    print("clean", len(v), len(f), flush=True)
    return v, f


if __name__ == "__main__":
    x, t, *_ = welded(O)
    x, t = clean(x, t)
    np.savez("clean", x=x, t=t)
