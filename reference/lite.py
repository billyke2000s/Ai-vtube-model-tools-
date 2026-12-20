import ctypes as ct
from geo import *
import meshoptimizer as mo

P = ct.c_void_p
S = ct.c_size_t
mo.simplifier.lib.meshopt_simplifyWithAttributes.argtypes = [
    P,
    P,
    S,
    P,
    S,
    S,
    P,
    S,
    P,
    S,
    P,
    S,
    ct.c_float,
    ct.c_uint,
    P,
]
mo.simplifier.lib.meshopt_simplifyWithAttributes.restype = S


def shrink(x, t, N, uv, n):
    attr = np.ascontiguousarray(np.c_[N, uv], dtype="f")
    wt = np.array([0.025, 0.025, 0.025, 0.18, 0.18], "f")
    dest = np.empty(t.size, "I")
    e = [0.0]
    count = mo.simplify_with_attributes(
        dest,
        np.ascontiguousarray(t.ravel(), "I"),
        np.ascontiguousarray(x, "f"),
        attr,
        wt,
        target_index_count=n * 3,
        options=mo.SIMPLIFY_LOCK_BORDER,
        target_error=ct.c_float(0.10),
        result_error=e,
    )
    print(len(t), count // 3, e)
    return compact(x, dest[:count].reshape(-1, 3))


if __name__ == "__main__":
    A = read("test.vrm")
    for i, n in [(0, 15800), (1, 8700), (3, 2650)]:
        x, t, h = mesh(A, i)
        shrink(x, t, h["NORMAL"], h["TEXCOORD_0"], n)
