"""Local GLB inventory, VRM 0.x switches, tuning and one-model ZIPs. Python 3.10+."""

from __future__ import annotations

import argparse
import json
import math
import re
import struct
import sys
import zipfile
from pathlib import Path

VEC = struct.Struct("<3f")
VRM_NAMES = {
    "unknown",
    "neutral",
    "a",
    "i",
    "u",
    "e",
    "o",
    "blink",
    "joy",
    "angry",
    "sorrow",
    "fun",
    "lookup",
    "lookdown",
    "lookleft",
    "lookright",
    "blink_l",
    "blink_r",
    "happy",
    "sad",
    "relaxed",
    "surprised",
    "aa",
    "ih",
    "ou",
    "ee",
    "oh",
    "blinkleft",
    "blinkright",
}


def require(test, reason):
    if not test:
        raise ValueError(reason)


def at(seq, index):
    require(type(index) is int and 0 <= index < len(seq), f"Invalid index {index}")
    return seq[index]


def load(path):
    raw = Path(path).read_bytes()
    magic, version, size = struct.unpack_from("<4sII", raw)
    require((magic, version, size) == (b"glTF", 2, len(raw)), "Expected an intact binary glTF 2 file")
    pos = 12
    chunks = []
    while pos < size:
        n, kind = struct.unpack_from("<I4s", raw, pos)
        pos += 8
        require(n % 4 == 0 and pos + n <= size, "Truncated or misaligned chunk")
        chunks.append((kind, raw[pos : pos + n]))
        pos += n
    require(
        [k for k, _ in chunks] in ([b"JSON"], [b"JSON", b"BIN\0"]),
        "Expected a JSON chunk and optionally a single BIN chunk",
    )
    doc = json.loads(chunks[0][1])
    require(doc["asset"]["version"] == "2.0", "Expected asset version 2.0")
    return doc, bytearray(chunks[1][1] if len(chunks) == 2 else b"")


def embedded(g, data):
    buffers = g.get("buffers", [])
    require(
        len(buffers) == 1
        and "uri" not in buffers[0]
        and all("bufferView" in im and "uri" not in im for im in g.get("images", [])),
        "Embed every buffer and image first",
    )
    length = buffers[0]["byteLength"]
    require(0 < length <= len(data) <= length + 3, "Unexpected BIN size")
    for view in g.get("bufferViews", []):
        offset, size = view.get("byteOffset", 0), view["byteLength"]
        require(
            view["buffer"] == 0 and offset >= 0 and size > 0 and offset + size <= length,
            "Buffer view outside the embedded buffer",
        )


def encode(g, data):
    data = bytes(data) + bytes(-len(data) % 4)
    g["buffers"][0]["byteLength"] = len(data)
    js = json.dumps(g, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
    js += b" " * (-len(js) % 4)
    return (
        struct.pack("<4sIII4s", b"glTF", 2, 28 + len(js) + len(data), len(js), b"JSON")
        + js
        + struct.pack("<I4s", len(data), b"BIN\0")
        + data
    )


def info(g):
    ext = g.get("extensions", {})
    v0, v1 = ext.get("VRM", {}), ext.get("VRMC_vrm", {})
    version = "VRM 0.x" if "VRM" in ext else ("VRM 1.x" if "VRMC_vrm" in ext else "GLB")
    meshes = []
    for i, m in enumerate(g.get("meshes", [])):
        entries = []
        for p in m["primitives"]:
            pos = at(g["accessors"], p["attributes"]["POSITION"])
            count = at(g["accessors"], p["indices"])["count"] if "indices" in p else pos["count"]
            entries.append(
                {
                    "vertices": pos["count"],
                    "triangles": count // 3 if p.get("mode", 4) == 4 else None,
                    "material": p.get("material"),
                    "minimum": pos.get("min"),
                    "maximum": pos.get("max"),
                    "attributes": sorted(p["attributes"]),
                    "morphs": len(p.get("targets", [])),
                }
            )
        nodes = [j for j, node in enumerate(g.get("nodes", [])) if node.get("mesh") == i]
        meshes.append(
            {
                "index": i,
                "name": m.get("name"),
                "nodes": nodes,
                "primitives": entries,
                "targets": m.get("extras", {}).get("targetNames", []),
            }
        )
    groups = v0.get("blendShapeMaster", {}).get("blendShapeGroups", [])
    exp = [q.get("name", q.get("presetName")) for q in groups]
    for key in ("preset", "custom"):
        exp.extend(v1.get("expressions", {}).get(key, {}).keys())
    springs = v0.get("secondaryAnimation", {}).get(
        "boneGroups", ext.get("VRMC_springBone", {}).get("springs", [])
    )
    return {
        "format": version,
        "animationClips": [clip.get("name") for clip in g.get("animations", [])],
        "skinnedMeshNodes": [
            j for j, node in enumerate(g.get("nodes", [])) if "skin" in node and "mesh" in node
        ],
        "primitivesWithMorphs": sum(p["morphs"] > 0 for m in meshes for p in m["primitives"]),
        "externalOrDataUris": sum("uri" in v for v in [*g.get("buffers", []), *g.get("images", [])]),
        "meshes": meshes,
        "images": len(g.get("images", [])),
        "materials": [m.get("name") for m in g.get("materials", [])],
        "skins": [[at(g["nodes"], j).get("name") for j in sk["joints"]] for sk in g.get("skins", [])],
        "humanoid": (v0 or v1).get("humanoid", {}).get("humanBones", []),
        "expressions": exp,
        "bindings": groups if v0 else v1.get("expressions", {}),
        "springs": springs,
        "extensions": g.get("extensionsUsed", []),
    }


def positions(g, data, prim):
    a = at(g["accessors"], prim["attributes"]["POSITION"])
    require(
        a["componentType"] == 5126
        and a["type"] == "VEC3"
        and not a.get("normalized")
        and "sparse" not in a,
        "Switches need dense float32 VEC3 positions",
    )
    v = at(g["bufferViews"], a["bufferView"])
    step, skip, count = v.get("byteStride", 12), a.get("byteOffset", 0), a["count"]
    start = v.get("byteOffset", 0) + skip
    require(
        count > 0
        and 12 <= step <= 252
        and step % 4 == start % 4 == 0
        and skip >= 0
        and skip + (count - 1) * step + 12 <= v["byteLength"],
        "Invalid position layout",
    )
    for i in range(count):
        yield VEC.unpack_from(data, start + step * i)


def add_delta(g, data, prim, anchor):
    # A fully activated binary expression brings all points to the same
    # mesh-local anchor, before linear blend skinning. Put it inside the body.
    start = len(data)
    require(start % 4 == 0, "Unaligned BIN")
    lo, hi = [math.inf] * 3, [-math.inf] * 3
    for pt in positions(g, data, prim):
        delta = [a - p for a, p in zip(anchor, pt)]
        require(all(math.isfinite(v) for v in delta), "Non-finite morph delta")
        data.extend(VEC.pack(*delta))
        for j, val in enumerate(VEC.unpack_from(data, len(data) - 12)):
            lo[j], hi[j] = min(lo[j], val), max(hi[j], val)
    size = len(data) - start
    view = len(g["bufferViews"])
    g["bufferViews"].append({"buffer": 0, "byteOffset": start, "byteLength": size, "target": 34962})
    prim["targets"] = [{"POSITION": len(g["accessors"])}]
    g["accessors"].append(
        {
            "bufferView": view,
            "componentType": 5126,
            "type": "VEC3",
            "count": size // 12,
            "min": lo,
            "max": hi,
        }
    )


def switches(g, data, config):
    ext = g.get("extensions", {})
    require("VRM" in ext and "VRMC_vrm" not in ext, "Switches require an existing VRM 0.x avatar")
    embedded(g, data)
    require(
        not any(
            "meshopt" in key.lower() or "draco" in key.lower() for key in g.get("extensionsUsed", [])
        ),
        "Decompress the model first",
    )
    require(isinstance(config, list) and config, "Expected a nonempty JSON array")
    groups = ext["VRM"].setdefault("blendShapeMaster", {}).setdefault("blendShapeGroups", [])
    used = {str(q.get("name", "")).casefold() for q in groups} | VRM_NAMES
    for item in config:
        require(
            isinstance(item, dict) and set(item) == {"mesh", "expression", "anchor"},
            "Specify mesh, expression and anchor for each switch",
        )
        name, key, anchor = item["mesh"], item["expression"], item["anchor"]
        require(
            isinstance(key, str)
            and re.fullmatch("[A-Za-z][A-Za-z0-9_]*", key)
            and key.casefold() not in used,
            f"Invalid or conflicting expression {key!r}",
        )
        require(
            isinstance(anchor, list)
            and len(anchor) == 3
            and all(type(c) in (int, float) and math.isfinite(c) for c in anchor),
            "Anchor must contain three finite mesh-local coordinates",
        )
        hits = [i for i, m in enumerate(g["meshes"]) if name and m.get("name") == name]
        require(len(hits) == 1, f"Expected one exact mesh name {name!r}, found {len(hits)}")
        i = hits[0]
        m = g["meshes"][i]
        nodes = [j for j, n in enumerate(g["nodes"]) if n.get("mesh") == i]
        require(
            len(nodes) == 1 and "weights" not in g["nodes"][nodes[0]],
            f"{name} must be attached once without node weights",
        )
        for anim in g.get("animations", []):
            for channel in anim["channels"]:
                target = channel["target"]
                require(
                    target.get("node") != nodes[0] or target.get("path") != "weights",
                    "Animated weights would override the switch",
                )
        require(
            m["primitives"]
            and "weights" not in m
            and not m.get("extras", {}).get("targetNames")
            and not any(b.get("mesh") == i for q in groups for b in q.get("binds", [])),
            f"{name} already has morphs or expression bindings",
        )
        for p in m["primitives"]:
            require(
                p.get("mode", 4) == 4
                and "targets" not in p
                and "KHR_draco_mesh_compression" not in p.get("extensions", {}),
                "Use a plain triangle accessory without pre-existing morph targets",
            )
            add_delta(g, data, p, anchor)
        m["weights"] = [0.0]
        m.setdefault("extras", {})["targetNames"] = [key]
        groups.append(
            {
                "name": key,
                "presetName": "unknown",
                "isBinary": True,
                "binds": [{"mesh": i, "index": 0, "weight": 100.0}],
                "materialValues": [],
            }
        )
        used.add(key.casefold())
    return encode(g, data)


def tune(g, data, config):
    """Edit existing bindings and spring parameters by name. Preserve the BIN."""
    ext = g.get("extensions", {})
    require("VRM" in ext and "VRMC_vrm" not in ext, "Tuning requires VRM 0.x")
    embedded(g, data)
    v = ext["VRM"]
    require(
        isinstance(config, dict) and set(config) <= {"bindings", "springs"} and any(config.values()),
        "Supply bindings or springs",
    )
    require(all(isinstance(rows, list) for rows in config.values()), "Expected arrays of settings")
    seen = set()

    def one(items, field, name):
        require(isinstance(name, str) and name.strip(), "Expected a non-empty exact name")
        matches = [x for x in items if x.get(field) == name]
        require(len(matches) == 1, f"Expected one {field} named {name!r}, found {len(matches)}")
        return matches[0]

    def number(x, maximum):
        require(
            type(x) in (float, int) and math.isfinite(x) and 0 <= x <= maximum,
            f"Expected a finite value from 0 to {maximum}",
        )
        return x

    for row in config.get("bindings", []):
        require(
            set(row) == {"expression", "target", "weight"}, "Expected expression, target and weight"
        )
        key = row["expression"], row["target"]
        require(key not in seen and isinstance(key[1], str) and key[1], "Duplicate or invalid binding")
        seen.add(key)
        group = one(v["blendShapeMaster"]["blendShapeGroups"], "name", key[0])
        require(not group.get("isBinary"), "Keep binary expression weights intact")
        matches = 0
        for b in group["binds"]:
            m = at(g["meshes"], b["mesh"])
            names = m.get("extras", {}).get("targetNames", [])
            require(
                names and names.count(key[1]) <= 1, "Missing or ambiguous target names in bound mesh"
            )
            if at(names, b["index"]) == key[1]:
                b["weight"] = number(row["weight"], 100)
                matches += 1
        require(matches > 0, f"No existing binding to {key[1]!r} in {key[0]!r}")
    ranges = {"stiffiness": math.inf, "gravityPower": math.inf, "dragForce": 1.0, "hitRadius": math.inf}
    for row in config.get("springs", []):
        require(
            "comment" in row and len(row) > 1 and set(row) - {"comment"} <= ranges.keys(),
            "Use a comment and VRM 0.x scalar spring settings",
        )
        name = row["comment"]
        require(name not in seen, "Duplicate spring")
        seen.add(name)
        group = one(v["secondaryAnimation"]["boneGroups"], "comment", name)
        for key in set(row) - {"comment"}:
            group[key] = number(row[key], ranges[key])
    return encode(g, data)


def pack(source, dest):
    g, data = load(source)
    embedded(g, data)
    require(
        source.suffix.lower() == ".vrm"
        and dest.suffix.lower() == ".zip"
        and {"VRM", "VRMC_vrm"}.intersection(g.get("extensions", {})),
        "Expected a VRM and a ZIP output",
    )
    with zipfile.ZipFile(dest, "x", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.write(source, arcname=source.name)
    with zipfile.ZipFile(dest) as z:
        require(
            z.namelist() == [source.name] and z.read(source.name) == source.read_bytes(),
            "ZIP verification failed",
        )


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="action", required=True)
    for action in ("inspect", "switches", "tune", "pack"):
        cmd = sub.add_parser(action)
        cmd.add_argument("source", type=Path)
        if action == "inspect":
            cmd.add_argument("--json", action="store_true")
        else:
            cmd.add_argument("dest", type=Path)
        if action in ("switches", "tune"):
            cmd.add_argument("config", type=Path)
    args = cli.parse_args()
    if args.action == "pack":
        pack(args.source, args.dest)
    elif args.action in ("switches", "tune"):
        require(args.dest.suffix.lower() == ".vrm", "Use a new .vrm output")
        config = json.loads(args.config.read_text(encoding="utf-8-sig"))
        edit = switches if args.action == "switches" else tune
        raw = edit(*load(args.source), config)
        with args.dest.open("xb") as out:
            out.write(raw)
    else:
        report = info(load(args.source)[0])
        if args.json:
            print(json.dumps(report, indent=2, allow_nan=False))
            return
        print(
            report["format"],
            "| joints per skin",
            list(map(len, report["skins"])),
            "| images",
            report["images"],
            "| spring groups",
            len(report["springs"]),
        )
        print(
            "Skinned mesh nodes",
            len(report["skinnedMeshNodes"]),
            "| animation clips",
            len(report["animationClips"]),
            "| primitives with morphs",
            report["primitivesWithMorphs"],
            "| buffer/image URIs",
            report["externalOrDataUris"],
        )
        for m in report["meshes"]:
            tri = sum(p["triangles"] or 0 for p in m["primitives"])
            print(
                m["index"],
                repr(m["name"]),
                "| triangle list faces",
                tri,
                "| morph counts",
                [p["morphs"] for p in m["primitives"]],
                "| nodes",
                m["nodes"],
            )
        print("Expressions", ascii(report["expressions"]))
        return
    print("Created", args.dest)


if __name__ == "__main__":
    try:
        main()
    except (
        ValueError,
        OSError,
        TypeError,
        KeyError,
        AttributeError,
        OverflowError,
        struct.error,
        IndexError,
    ) as exc:
        sys.exit(f"Cannot complete operation. {exc}")
