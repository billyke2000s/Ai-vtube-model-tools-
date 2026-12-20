"""No model download. Fixtures exercise the file editor, not a full humanoid."""

import copy
import struct
import tempfile
import unittest
import zipfile
from pathlib import Path

from tools import vrm_tools as vrm


def fixture():
    pts = [(-0.3, 0.1, 0), (0.3, 0.1, 0), (0, 0.8, 0)]
    data = b"".join(struct.pack("<4f", *p, 99) for p in pts)
    g = {
        "asset": {"version": "2.0"},
        "buffers": [{"byteLength": len(data)}],
        "bufferViews": [{"buffer": 0, "byteLength": len(data), "byteStride": 16}],
        "accessors": [{"bufferView": 0, "type": "VEC3", "componentType": 5126, "count": 3}],
        "nodes": [{"mesh": 0}, {"mesh": 1}],
        "meshes": [
            {"name": n, "primitives": [{"attributes": {"POSITION": 0}}]} for n in ("Hat", "Pendant")
        ],
        "extensions": {
            "VRM": {
                "meta": {"title": "Demo"},
                "blendShapeMaster": {"blendShapeGroups": []},
                "secondaryAnimation": {"boneGroups": [{"comment": "Charm", "dragForce": 0.2}]},
            }
        },
    }
    return g, bytearray(data)


def switch(mesh="Hat", key="HideHat"):
    return {"mesh": mesh, "expression": key, "anchor": [0, 0.5, 0]}


class Tools(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / "demo.vrm"
        self.g, self.buf = fixture()
        self.path.write_bytes(vrm.encode(self.g, self.buf))

    def test_inventory_distinguishes_animations_morphs_and_skin(self):
        self.g["nodes"][0]["skin"] = 0
        self.g["skins"] = [{"joints": [1]}]
        self.g["animations"] = [{"name": "Walk"}, {}]
        self.g["images"] = [{"uri": "atlas.png"}]
        report = vrm.info(self.g)
        self.assertEqual(report["skinnedMeshNodes"], [0])
        self.assertEqual(report["animationClips"], ["Walk", None])
        self.assertEqual(report["externalOrDataUris"], 1)
        self.assertEqual(report["primitivesWithMorphs"], 0)
        self.g["meshes"][1]["primitives"][0]["targets"] = [{"POSITION": 0}, {"POSITION": 0}]
        self.assertEqual(vrm.info(self.g)["primitivesWithMorphs"], 1)

    def test_round_trip_and_pack(self):
        raw = vrm.switches(*vrm.load(self.path), [switch(), switch("Pendant", "HidePendant")])
        out = self.path.with_name("out.vrm")
        out.write_bytes(raw)
        g, buf = vrm.load(out)
        self.assertEqual(buf[: len(self.buf)], self.buf)
        self.assertEqual(g["extensions"]["VRM"]["meta"], {"title": "Demo"})
        self.assertEqual(vrm.info(g)["expressions"], ["HideHat", "HidePendant"])
        for mi, m in enumerate(g["meshes"]):
            self.assertEqual(m["weights"], [0])
            p = m["primitives"][0]
            delta = {"attributes": p["targets"][0]}
            for xyz, d in zip(vrm.positions(g, buf, p), vrm.positions(g, buf, delta), strict=True):
                for a, b, c in zip(xyz, d, switch()["anchor"]):
                    self.assertAlmostEqual(a + b, c, places=6)
            group = vrm.info(g)["bindings"][mi]
            self.assertTrue(group["isBinary"])
            self.assertEqual(group["binds"], [{"mesh": mi, "index": 0, "weight": 100}])
        dest = out.with_suffix(".zip")
        vrm.pack(out, dest)
        with zipfile.ZipFile(dest) as z:
            self.assertEqual(z.namelist(), ["out.vrm"])
            self.assertEqual(z.read("out.vrm"), raw)
        with self.assertRaises(FileExistsError):
            vrm.pack(out, dest)
        self.assertEqual(vrm.info(vrm.load(self.path)[0])["expressions"], [])

    def test_multiple_primitives(self):
        ps = self.g["meshes"][0]["primitives"]
        ps.append(copy.deepcopy(ps[0]))
        vrm.switches(self.g, self.buf, [switch()])
        self.assertEqual([len(p["targets"]) for p in ps], [1, 1])
        self.assertEqual(self.g["meshes"][1], fixture()[0]["meshes"][1])

    def test_names(self):
        for items in (
            [],
            [switch("Missing")],
            [switch(key="Blink")],
            [switch(), switch()],
            [switch(), switch("Pendant", "hidehat")],
            [switch(), switch("Hat", "Other")],
        ):
            with self.subTest(items=items), self.assertRaises(ValueError):
                vrm.switches(*fixture(), items)

    def test_refuse_unsupported(self):
        changes = [
            lambda g: g.update(extensions={"VRMC_vrm": {}}),
            lambda g: g["accessors"][0].update(sparse={}),
            lambda g: g["accessors"][0].update(count=4),
            lambda g: g["bufferViews"][0].update(byteStride=8),
            lambda g: g["meshes"][0].update(weights=[0.4]),
            lambda g: g["meshes"][1].update(name="Hat"),
            lambda g: g["nodes"].append({"mesh": 0}),
            lambda g: g.update(images=[{"uri": "external.png"}]),
            lambda g: g.update(extensionsUsed=["EXT_meshopt_compression"]),
            lambda g: g.update(animations=[{"channels": [{"target": {"node": 0, "path": "weights"}}]}]),
        ]
        for change in changes:
            g, buf = fixture()
            change(g)
            with self.subTest(change=change), self.assertRaises(ValueError):
                vrm.switches(g, buf, [switch()])

    def test_invalid_anchor(self):
        for v in ([1], [0, None, 0], [0, 0, float("nan")]):
            with self.assertRaises(ValueError):
                vrm.switches(*fixture(), [dict(switch(), anchor=v)])

    def test_corrupt_container(self):
        self.path.write_bytes(self.path.read_bytes()[:-1])
        with self.assertRaises(ValueError):
            vrm.load(self.path)

    def test_tuning(self):
        g, data = fixture()
        for m in g["meshes"]:
            m["extras"] = {"targetNames": ["jawOpen"]}
        v = g["extensions"]["VRM"]
        v["blendShapeMaster"]["blendShapeGroups"].append(
            {"name": "A", "binds": [{"mesh": i, "index": 0, "weight": 10} for i in range(2)]}
        )
        conf = {
            "bindings": [{"expression": "A", "target": "jawOpen", "weight": 70}],
            "springs": [{"comment": "Charm", "dragForce": 0.4}],
        }
        old = bytes(data)
        vrm.tune(g, data, conf)
        self.assertEqual(old, data)
        self.assertEqual(vrm.info(g)["springs"][0]["dragForce"], 0.4)
        self.assertEqual([b["weight"] for b in vrm.info(g)["bindings"][0]["binds"]], [70, 70])
        for bad in (
            {"springs": [{"comment": "Charm", "dragForce": 1.2}]},
            {"springs": [{"comment": "Charm", "stiffness": 1}]},
            {"bindings": [{"expression": "A", "target": "missing", "weight": 20}]},
            {"bindings": [{"expression": "A", "target": "jawOpen", "weight": 101}]},
        ):
            with self.assertRaises(ValueError):
                vrm.tune(g, data, bad)


if __name__ == "__main__":
    unittest.main()
