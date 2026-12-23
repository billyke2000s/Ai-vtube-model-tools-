"""Small shapes built in memory. No characters and no model files."""

import json
import math
import struct
import tempfile
import unittest
from pathlib import Path

from tools import strict_check as strict
from tools import vrm_tools as vrm

BONES = [b for pair in strict.JOINTS.values() for b in pair]


def ball(n=12, rows=8, size=(0.2, 0.5, 0.1), turn=0.4):
    pts, tris = [], []
    for r in range(rows + 1):
        for i in range(n + 1):
            a, b = math.pi * r / rows, 2 * math.pi * i / n
            x, y, z = (s * v for s, v in zip(size, (math.sin(a) * math.cos(b), math.cos(a), math.sin(a) * math.sin(b))))
            pts.append((x * math.cos(turn) - y * math.sin(turn), x * math.sin(turn) + y * math.cos(turn), z))
    for r in range(rows):
        for i in range(n):
            a = r * (n + 1) + i
            tris += [(a, a + 1, a + n + 1), (a + 1, a + n + 2, a + n + 1)]
    return pts, tris


def lumpy():
    pts, tris = ball()
    return [(x * (1 + 0.3 * math.sin(9 * y)), y, z + 0.05 * math.cos(7 * y)) for x, y, z in pts], tris


def avatar(shape, soft=True, controls=("blinkLeft", "blinkRight", *strict.VOWELS)):
    pts, tris = shape
    g = {"asset": {"version": "2.0"}, "buffers": [{}], "bufferViews": [], "accessors": []}
    data = bytearray()

    def put(rows, code, kind, typ):
        raw = b"".join(struct.pack(f"<{len(r)}{code}", *r) for r in rows)
        g["bufferViews"].append({"buffer": 0, "byteOffset": len(data), "byteLength": len(raw)})
        g["accessors"].append(
            {"bufferView": len(g["bufferViews"]) - 1, "componentType": kind, "type": typ, "count": len(rows)}
        )
        data.extend(raw + bytes(-len(raw) % 4))
        return len(g["accessors"]) - 1

    pair = [2 * (i % 4) for i in range(len(pts))]
    prim = {
        "attributes": {
            "POSITION": put(pts, "f", 5126, "VEC3"),
            "JOINTS_0": put([(j, j + 1, 0, 0) for j in pair], "H", 5123, "VEC4"),
            "WEIGHTS_0": put([(0.5, 0.5, 0, 0) if soft else (1, 0, 0, 0)] * len(pts), "f", 5126, "VEC4"),
        },
        "indices": put([(i,) for t in tris for i in t], "I", 5125, "SCALAR"),
        "targets": [{"POSITION": put([(0, -0.05 * y, 0) for _, y, _ in pts], "f", 5126, "VEC3")}],
    }
    g["meshes"] = [{"primitives": [prim]}]
    g["nodes"] = [{} for _ in BONES] + [{"mesh": 0, "skin": 0}]
    g["skins"] = [{"joints": list(range(len(BONES)))}]
    bind = {"morphTargetBinds": [{"node": len(BONES), "index": 0, "weight": 1}]}
    g["extensions"] = {
        "VRMC_vrm": {
            "humanoid": {"humanBones": {b: {"node": i} for i, b in enumerate(BONES)}},
            "expressions": {"preset": {c: bind for c in controls}},
        }
    }
    return vrm.encode(g, data)


class Strict(unittest.TestCase):
    def run_on(self, raw, **kw):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "a.vrm"
            path.write_bytes(raw)
            return strict.check(path, **kw)

    def fails(self, *args, mask=False, **kw):
        return " ".join(self.run_on(avatar(*args, **kw), mask=mask)["fails"])

    def test_stretched_turned_ball_is_found_and_other_shapes_are_not(self):
        self.assertTrue(strict.is_ball(ball()[0]))
        self.assertTrue(strict.is_ball(ball(size=(0.04, 0.008, 0.008))[0]))
        self.assertFalse(strict.is_ball(lumpy()[0]))
        flat = [(x, y, 0) for x, y, _ in ball()[0]]
        self.assertFalse(strict.is_ball(flat))
        cube = [(x, y, z) for x in (0, 1, 2) for y in (0, 1, 2) for z in (0, 1, 2)]
        self.assertFalse(strict.is_ball(cube))

    def test_ball_character_fails_on_every_count(self):
        out = self.fails(ball(), soft=False)
        for text in ("stretched balls", "Stiff joints", "Fake blink", "Fake mouth"):
            self.assertIn(text, out)

    def test_connected_surface_with_working_controls_has_no_fails(self):
        self.assertEqual(self.fails(lumpy()), "")

    def test_missing_face_fails_unless_it_is_a_mask(self):
        out = self.fails(lumpy(), controls=())
        self.assertIn("No working blink", out)
        self.assertIn("No working mouth", out)
        self.assertEqual(self.fails(lumpy(), controls=(), mask=True), "")
        self.assertIn("stretched balls", self.fails(ball(), controls=(), mask=True))

    def test_one_eye_is_not_a_blink(self):
        self.assertIn("No working blink", self.fails(lumpy(), controls=("blinkLeft", "aa")))

    def test_plain_glb_is_refused(self):
        raw = avatar(lumpy())
        n = struct.unpack_from("<I", raw, 12)[0]
        g = json.loads(raw[20 : 20 + n])
        del g["extensions"]
        with self.assertRaisesRegex(ValueError, "not a VRM"):
            self.run_on(vrm.encode(g, raw[28 + n :]))


if __name__ == "__main__":
    unittest.main()
