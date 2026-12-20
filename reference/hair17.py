from violet16 import *


def study(m):
    def ren(a, el, **kw):
        return m.render(306, 368, span=0.185, center=(-0.036, 1.5, 0.025), angle=a, el=el, ss=2, **kw)

    return [[ren(a, e) for a in (0, 18, 32, 47, 64)] for e in (0, -16, 14)]


if __name__ == "__main__":
    v = sys.argv[1] if sys.argv[1:] else "16"
    m = Model(read("Midnight_Violet_v" + v + ".vrm"))
    sheet("hair" + v + "x.png", study(m))
