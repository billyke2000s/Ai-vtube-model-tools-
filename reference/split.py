from prep import *

data = np.load("clean.npz")
X, T = data["x"], data["t"]


def hairmask(v):
    x, y, z = v.T
    a = abs(x + 6)
    r = np.hypot((x + 6) / 68, (z + 56) / 58)
    # cut skirt of hair off collar
    ht = 1406 - np.maximum(np.clip((z + 21) * 0.92, 0, 53), np.clip((-z - 110) * 1.95, 0, 55))
    return (r > 1) & (y > ht) & (y < 1441) & (a < 133)


def separate(X, T):
    C = X[T].mean(axis=1)
    m = hairmask(C)
    B = parts(X, T[~m])
    for b in B[:6]:
        print(b.sum(), X[b].min(0), X[b].max(0))
    body = ~m & B[0][T[:, 0]]
    print("base")
    status(X, T[body])
    print("rest")
    status(X, T[~body])
    return body


if __name__ == "__main__":
    status(X, T)
    body = separate(X, T)
