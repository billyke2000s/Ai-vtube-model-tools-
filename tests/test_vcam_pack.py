"""Tiny asymmetric synthetic geometry for the VCam packaging path."""

import struct
import tempfile
import unittest
import zipfile
from pathlib import Path

from tools import vcam_pack as packer
from tools import vrm_tools as vrm


def switched():
    # Place items on either side of the retained mesh in index order.
    g = {
        "asset": {"version": "2.0"},
        "buffers": [{}],
        "bufferViews": [],
        "accessors": [],
        "scene": 0,
        "scenes": [{"nodes": [0, 1, 2, 3]}],
        "nodes": [{"mesh": i} for i in range(3)] + [{"name": "Head"}],
        "materials": [{"name": "mat"}],
        "meshes": [],
        "extensions": {
            "VRM": {
                "meta": {"title": "Fixture"},
                "materialProperties": [{"name": "mat"}],
                "firstPerson": {
                    "firstPersonBone": 3,
                    "meshAnnotations": [{"mesh": i} for i in range(3)],
                },
                "humanoid": {"humanBones": [{"bone": "head", "node": 3}]},
                "secondaryAnimation": {
                    "boneGroups": [{"bones": [3], "center": 3}],
                    "colliderGroups": [{"node": 3}],
                },
                "blendShapeMaster": {"blendShapeGroups": []},
            }
        },
    }
    buf = bytearray()

    def add(fmt, kind, rows):
        buf.extend(bytes(-len(buf) % 4))
        data = b"".join(struct.pack("<" + fmt, *row) for row in rows)
        view = {"buffer": 0, "byteOffset": len(buf), "byteLength": len(data)}
        if fmt == "4f":
            view["byteStride"] = 16
        g["bufferViews"].append(view)
        buf.extend(data)
        g["accessors"].append(
            {
                "bufferView": len(g["bufferViews"]) - 1,
                "count": len(rows),
                "type": kind,
                "componentType": 5123 if fmt == "H" else 5126,
            }
        )
        return len(g["accessors"]) - 1

    ix = add("H", "SCALAR", [(0,), (1,), (2,)])
    uv = add("2f", "VEC2", [(0, 0), (1, 0), (1, 1)])
    norm = add("3f", "VEC3", [(0, 0, 1)] * 3)
    for i, name in enumerate(["Hat", "Body", "Ear Cuff"]):
        pos = add("4f", "VEC3", [(i, 0, 0, 7), (i + 1, 0, 0, 7), (i, 2, 0, 7)])
        prim = {
            "attributes": {"POSITION": pos, "NORMAL": norm, "TEXCOORD_0": uv},
            "indices": ix,
            "material": 0,
        }
        g["meshes"].append({"name": name, "primitives": [prim]})
    cfg = [
        {"mesh": name, "expression": key, "anchor": [0, 0, 0]}
        for name, key in [("Hat", "HideHat"), ("Ear Cuff", "HideCuff")]
    ]
    g["buffers"][0]["byteLength"] = len(buf)
    vrm.switches(g, buf, cfg)
    return g, buf, cfg


class TestVCam(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.src = Path(folder.name) / "Demo.vrm"
        self.dst = self.src.with_suffix(".zip")

    def run_pack(self, g, buf, cfg):
        self.src.write_bytes(vrm.encode(g, buf))
        return packer.pack(self.src, self.dst, cfg)

    def test_split_reindex_and_turn(self):
        args = switched()
        self.run_pack(*args)
        with zipfile.ZipFile(self.dst) as z:
            self.assertEqual(
                z.namelist(), ["Demo_VCam_Base.vrm", "Hat.glb", "Ear_Cuff.glb", "START_HERE.txt"]
            )
            self.assertIn(b"Accessories", z.read("START_HERE.txt"))
            g, data = vrm.load(z.extract("Demo_VCam_Base.vrm", self.dst.parent))
            vrm.embedded(g, data)
            self.assertEqual([m["name"] for m in g["meshes"]], ["Body"])
            self.assertEqual(g["nodes"], [{"mesh": 0}, {"name": "Head"}])
            self.assertEqual(g["scenes"], [{"nodes": [0, 1]}])
            self.assertEqual(vrm.info(g)["expressions"], [])
            r = g["extensions"]["VRM"]
            self.assertEqual(r["firstPerson"], {"firstPersonBone": 1, "meshAnnotations": [{"mesh": 0}]})
            self.assertEqual(r["humanoid"]["humanBones"][0]["node"], 1)
            self.assertEqual(r["secondaryAnimation"]["boneGroups"][0], {"bones": [1], "center": 1})
            self.assertEqual(r["secondaryAnimation"]["colliderGroups"][0]["node"], 1)
            self.assertEqual(
                list(vrm.positions(g, data, g["meshes"][0]["primitives"][0]))[0], (1, 0, 0)
            )
            for name in ["Hat.glb", "Ear_Cuff.glb"]:
                doc, b = vrm.load(z.extract(name, self.dst.parent))
                vrm.embedded(doc, b)
                p = doc["meshes"][0]["primitives"][0]
                self.assertNotIn("targets", p)
                self.assertEqual(
                    list(vrm.positions(doc, b, p)), [(0.5, -1, 0), (-0.5, -1, 0), (0.5, 1, 0)]
                )
                self.assertEqual(
                    packer.dense(doc, b, p["attributes"]["NORMAL"], "VEC3"), [(0, 0, -1)] * 3
                )
        with self.assertRaises(FileExistsError):
            self.run_pack(*args)

    def test_retain_unselected_switch(self):
        g, b, cfg = switched()
        pack = self.run_pack(g, b, cfg[:1])
        self.assertNotIn("Ear_Cuff.glb", pack)
        with zipfile.ZipFile(self.dst) as z:
            g, _ = vrm.load(z.extract(pack[0], self.dst.parent))
            self.assertEqual(vrm.info(g)["expressions"], ["HideCuff"])
            self.assertEqual(vrm.info(g)["bindings"][0]["binds"][0]["mesh"], 1)

    def test_reject_shared_or_unsupported(self):
        for change in (
            lambda g: g["nodes"][0].update(translation=[1, 0, 0]),
            lambda g: g["nodes"][3].update(children=[0]),
            lambda g: g["nodes"].append({"mesh": 0}),
            lambda g: g.update(skins=[{"joints": [0]}]),
            lambda g: g.update(extensions={"VRMC_vrm": {}}),
            lambda g: g.update(animations=[{}]),
            lambda g: g.update(extensionsUsed=["KHR_draco_mesh_compression"]),
            lambda g: g["extensions"]["VRM"]["blendShapeMaster"]["blendShapeGroups"][0].update(
                isBinary=False
            ),
            lambda g: g["extensions"]["VRM"]["blendShapeMaster"]["blendShapeGroups"].append(
                {"name": "Shared", "binds": [{"mesh": 0}]}
            ),
            lambda g: g["meshes"][0]["primitives"].append({}),
            lambda g: g["accessors"][0].update(count=99),
            lambda g: g.update(images=[{"uri": "file.jpg"}]),
            lambda g: g["materials"][0].update(normalTexture={"index": 0}),
        ):
            g, b, cfg = switched()
            change(g)
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.run_pack(g, b, cfg)
            self.assertFalse(self.dst.exists())

    def test_reject_bad_manifest(self):
        g, b, cfg = switched()
        for bad in (
            [],
            cfg * 2,
            [dict(cfg[0], expression="HideCuff")],
            [dict(cfg[0], mesh="../Hat")],
            [dict(cfg[0], mesh="Unknown")],
            [dict(cfg[0], mesh="CON")],
        ):
            with self.subTest(cfg=bad), self.assertRaises(ValueError):
                self.run_pack(g, b, bad)
            self.assertFalse(self.dst.exists())
