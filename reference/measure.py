"""Measure the case's paired centre lip vertices in rest space."""
import sys

from viz import Model, read

model = Model(read(sys.argv[1] if sys.argv[1:] else "Midnight_Violet_v17.vrm"))
assert model.names["Expressions"] == 4


def gap(values):
    loop = model.pose(exp=values).D[4][0][572:648] * 1000
    return float(loop[19, 1] - loop[57, 1])


for name in ("jawOpen", "A", "I", "U", "E", "O"):
    row = [gap({name: value}) for value in (0, 0.1, 0.25, 0.5, 0.75, 1)]
    print(name, " ".join(f"{v:.3f}" for v in row))
    assert all(x < y for x, y in zip(row, row[1:]))
closed = gap({"jawOpen": 1, "mouthClose": 1})
print("Open jaw with lips sealed", closed)
assert abs(closed - gap({})) < 0.001
