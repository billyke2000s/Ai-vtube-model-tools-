"""Split a switched VRM 0.x into a base and one static GLB per custom accessory."""

import argparse
import copy
import json
import math
import re
import struct
import zipfile
from pathlib import Path

if __package__:
    from .vrm_tools import at, embedded, encode, load, require
else:
    from vrm_tools import at, embedded, encode, load, require


def dense(g, data, index, kind):
    a = at(g["accessors"], index)
    codes = {5121: "B", 5123: "H", 5125: "I"} if kind == "SCALAR" else {5126: "f"}
    require(
        a["type"] == kind
        and a["componentType"] in codes
        and not a.get("normalized")
        and "sparse" not in a,
        f"Expected dense {kind} accessory data",
    )
    size = {"VEC3": 3, "VEC2": 2, "SCALAR": 1}[kind]
    fmt = struct.Struct("<" + str(size) + codes[a["componentType"]])
    v = at(g["bufferViews"], a["bufferView"])
    step = v.get("byteStride", fmt.size)
    count = a["count"]
    offset = a.get("byteOffset", 0)
    require(
        count > 0
        and step >= fmt.size
        and offset >= 0
        and offset + (count - 1) * step + fmt.size <= v["byteLength"],
        "Invalid accessory data layout",
    )
    offset += v.get("byteOffset", 0)
    rows = [fmt.unpack_from(data, offset + i * step) for i in range(count)]
    require(all(math.isfinite(x) for row in rows for x in row), "Non-finite accessory data")
    return rows


def chunk(g, data, i):
    v = at(g["bufferViews"], i)
    start = v.get("byteOffset", 0)
    return data[start : start + v["byteLength"]]


def item_glb(g, data, mesh):
    """Bake rest vertices in metres. A half turn about Y preserves winding."""
    name = mesh["name"]
    require(len(mesh["primitives"]) == 1, "Use one primitive per item")
    p = mesh["primitives"][0]
    require(p.get("mode", 4) == 4 and "indices" in p, "Expected indexed triangles")
    attr = p["attributes"]
    require(
        {"POSITION", "NORMAL", "TEXCOORD_0"}
        <= set(attr)
        <= {"POSITION", "NORMAL", "TEXCOORD_0", "WEIGHTS_0", "JOINTS_0"},
        "Use a single UV set, positions and normals, with optional skinning",
    )

    def rotate(key):
        return [(-x, y, -z) for x, y, z in dense(g, data, attr[key], "VEC3")]

    pts = rotate("POSITION")
    normals = rotate("NORMAL")
    uv = dense(g, data, attr["TEXCOORD_0"], "VEC2")
    idx = dense(g, data, p["indices"], "SCALAR")
    require(
        len(pts) == len(normals) == len(uv) and len(idx) % 3 == 0 and max(idx)[0] < len(pts),
        "Invalid triangle data",
    )
    require(all(abs(sum(a * a for a in row) - 1) < 0.002 for row in normals), "Check accessory normals")
    lo = list(map(min, zip(*pts)))
    hi = list(map(max, zip(*pts)))
    center = [(u + v) / 2 for u, v in zip(lo, hi)]
    size = [(v - u) * 1000 for u, v in zip(lo, hi)]
    local = [tuple(x - y for x, y in zip(pt, center)) for pt in pts]
    material = copy.deepcopy(at(g["materials"], p["material"]))
    require(
        not set(material).intersection(
            {"extensions", "normalTexture", "emissiveTexture", "occlusionTexture"}
        ),
        "Use a simple PBR colour material",
    )
    pbr = material.setdefault("pbrMetallicRoughness", {})
    require("metallicRoughnessTexture" not in pbr, "Use scalar metal and roughness")
    out = dict(
        asset=dict(version="2.0", generator="AI VTuber Model Tools / static accessory"),
        scene=0,
        scenes=[dict(nodes=[0])],
        nodes=[dict(mesh=0, name=name)],
        meshes=[],
        buffers=[{}],
        bufferViews=[],
        accessors=[],
        materials=[material],
    )
    buf = bytearray()

    def add(raw, target=None):
        buf.extend(bytes(-len(buf) % 4))
        rec = dict(buffer=0, byteOffset=len(buf), byteLength=len(raw))
        if target:
            rec["target"] = target
        out["bufferViews"].append(rec)
        buf.extend(raw)
        return len(out["bufferViews"]) - 1

    def put(rows, kind, component=5126):
        fmt = struct.Struct("<" + str(len(rows[0])) + {5123: "H", 5125: "I", 5126: "f"}[component])
        raw = b"".join(fmt.pack(*row) for row in rows)
        v = add(raw, 34963 if kind == "SCALAR" else 34962)
        acc = dict(bufferView=v, count=len(rows), type=kind, componentType=component)
        if kind == "VEC3":
            # Use the exact rounded float32 bounds.
            cols = list(zip(*fmt.iter_unpack(raw)))
            acc.update(min=list(map(min, cols)), max=list(map(max, cols)))
        out["accessors"].append(acc)
        return len(out["accessors"]) - 1

    values = dict(POSITION=put(local, "VEC3"), NORMAL=put(normals, "VEC3"), TEXCOORD_0=put(uv, "VEC2"))
    indices = put(idx, "SCALAR", 5123 if max(idx)[0] < 65535 else 5125)
    out["meshes"].append(
        dict(name=name, primitives=[dict(attributes=values, indices=indices, material=0, mode=4)])
    )
    if "baseColorTexture" in pbr:
        info = pbr["baseColorTexture"]
        require(info.get("texCoord", 0) == 0 and "extensions" not in info, "Use untransformed UV0")
        tex = at(g["textures"], info["index"])
        im = at(g["images"], tex["source"])
        require(im["mimeType"] in {"image/png", "image/jpeg"}, "Use embedded PNG or JPEG")
        out["images"] = [
            dict(mimeType=im["mimeType"], bufferView=add(chunk(g, data, im["bufferView"])))
        ]
        out["textures"] = [{"source": 0}]
        if "sampler" in tex:
            out["samplers"] = [at(g["samplers"], tex["sampler"])]
            out["textures"][0]["sampler"] = 0
        info["index"] = 0
    return encode(out, buf), size, center


def select(g, config):
    require(isinstance(config, list) and config, "Expected a non-empty switch configuration")
    require(
        set(g.get("extensions", {})) == {"VRM"}
        and set(g.get("extensionsUsed", []) + g.get("extensionsRequired", [])) <= {"VRM"}
        and not g.get("animations"),
        "Use VRM 0.x with no glTF animations or extra extensions",
    )
    r = g["extensions"]["VRM"]
    groups = r["blendShapeMaster"]["blendShapeGroups"]
    items = {}
    for entry in config:
        name, key = entry["mesh"], entry["expression"]
        require(
            isinstance(name, str)
            and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _-]{0,90}", name)
            and name.strip() == name,
            "Use a short ASCII mesh name with letters, numbers, spaces, hyphens or underscores",
        )
        file = name.replace(" ", "_") + ".glb"
        require(
            not re.fullmatch(r"(CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9])\.glb", file, re.IGNORECASE)
            and file.casefold() not in {a[2].casefold() for a in items.values()},
            "Reserved or duplicate item filename",
        )
        hits = [i for i, m in enumerate(g["meshes"]) if m.get("name") == name]
        require(len(hits) == 1, "Expected one mesh for " + name)
        i = hits[0]
        m = g["meshes"][i]
        binds = [q for q in groups if q.get("name") == key]
        require(
            len(binds) == 1
            and binds[0].get("isBinary") is True
            and binds[0].get("presetName") == "unknown"
            and binds[0].get("binds") == [dict(mesh=i, index=0, weight=100)]
            and not binds[0].get("materialValues")
            and m.get("weights") == [0]
            and m.get("extras", {}).get("targetNames") == [key]
            and all(len(p.get("targets", [])) == 1 for p in m["primitives"]),
            "Missing or shared switch for " + name,
        )
        nodes = [j for j, n in enumerate(g["nodes"]) if n.get("mesh") == i]
        require(
            len(nodes) == 1
            and set(g["nodes"][nodes[0]]) <= {"mesh", "skin", "name", "extras"}
            and sum(s.get("nodes", []).count(nodes[0]) for s in g["scenes"]) == 1
            and nodes[0] in g["scenes"][g.get("scene", 0)]["nodes"],
            name + " must be a single identity leaf at scene root. Bake transforms first",
        )
        items[i] = (nodes[0], key, file)
    require(len(g["meshes"]) > len(items), "The base avatar would be empty")
    return items


def base(g, data, items):
    """Keep original joint order. Remap scene, rig, expression and buffer indices."""
    g = copy.deepcopy(g)
    r = g["extensions"]["VRM"]

    def keep(field, drop):
        seq = g[field]
        mapping = {i: j for j, i in enumerate(i for i in range(len(seq)) if i not in drop)}
        g[field] = [seq[i] for i in mapping]

        def ref(i):
            require(type(i) is int and i in mapping, f"Invalid or shared reference in {field} at {i}")
            return mapping[i]

        return ref

    nodes = {v[0] for v in items.values()}
    keys = {v[1] for v in items.values()}
    mesh = keep("meshes", items)
    node = keep("nodes", nodes)
    for s in g["scenes"]:
        if "nodes" in s:
            s["nodes"] = [node(i) for i in s["nodes"] if i not in nodes]
    for n in g["nodes"]:
        if "mesh" in n:
            n["mesh"] = mesh(n["mesh"])
        if "children" in n:
            n["children"] = list(map(node, n["children"]))
    for sk in g.get("skins", []):
        sk["joints"] = list(map(node, sk["joints"]))
        if "skeleton" in sk:
            sk["skeleton"] = node(sk["skeleton"])
    for b in r.get("humanoid", {}).get("humanBones", []):
        b["node"] = node(b["node"])
    first = r.get("firstPerson", {})
    if first.get("firstPersonBone", -1) != -1:
        first["firstPersonBone"] = node(first["firstPersonBone"])
    if "meshAnnotations" in first:
        first["meshAnnotations"] = [
            dict(q, mesh=mesh(q["mesh"])) for q in first["meshAnnotations"] if q["mesh"] not in items
        ]
    springs = r.get("secondaryAnimation", {})
    for b in springs.get("boneGroups", []):
        if b.get("center", -1) != -1:
            b["center"] = node(b["center"])
        if "bones" in b:
            b["bones"] = list(map(node, b["bones"]))
    for b in springs.get("colliderGroups", []):
        b["node"] = node(b["node"])
    groups = r["blendShapeMaster"]["blendShapeGroups"]
    groups[:] = [q for q in groups if q.get("name") not in keys]
    for group in groups:
        for b in group.get("binds", []):
            b["mesh"] = mesh(b["mesh"])
    # Repack reachable data. Retain images, samplers and texture indices for VRM-specific materials.
    links = []

    def link(obj, key):
        if key in obj:
            links.append((obj, key))

    materials = set()
    for m in g["meshes"]:
        for p in m["primitives"]:
            if "material" in p:
                materials.add(p["material"])
            link(p, "indices")
            for attr in [p["attributes"], *p.get("targets", [])]:
                for key in attr:
                    link(attr, key)
    for sk in g.get("skins", []):
        link(sk, "inverseBindMatrices")
    if (
        materials
        and len(g.get("materials", [])) == len(r.get("materialProperties", []))
        and not any(q.get("materialValues") for q in groups)
    ):
        del g["materials"][max(materials) + 1 :]
        del r["materialProperties"][max(materials) + 1 :]

    def compact(field):
        used = {o[k] for o, k in links}
        indices = keep(field, set(range(len(g[field]))) - used)
        for obj, key in links:
            obj[key] = indices(obj[key])
        links.clear()
        return sorted(used)

    compact("accessors")
    for a in g["accessors"]:
        link(a, "bufferView")
        if "sparse" in a:
            for part in ["values", "indices"]:
                link(a["sparse"][part], "bufferView")
    for im in g.get("images", []):
        link(im, "bufferView")
    views = g["bufferViews"]
    original = compact("bufferViews")
    buf = bytearray()
    for i, v in zip(original, g["bufferViews"], strict=True):
        buf.extend(bytes(-len(buf) % 4))
        raw = chunk({"bufferViews": views}, data, i)
        v["byteOffset"] = len(buf)
        buf.extend(raw)
    title = r["meta"]["title"]
    r["meta"]["title"] = (
        title.replace(" / Embedded", " / VCam Base")
        if " / Embedded" in title
        else title + " / VCam Base"
    )
    buf.extend(bytes(-len(buf) % 4))
    output = encode(g, buf)
    embedded(g, buf)
    return output


def pack(source, dest, config):
    # The centre measurements below are editing notes, never GLB transforms.
    require(
        source.suffix.lower() == ".vrm" and dest.suffix.lower() == ".zip",
        "Expected input.vrm output.zip",
    )
    require(
        re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9 _-]{0,100}", source.stem),
        "Use a short, plain input filename",
    )
    g, data = load(source)
    embedded(g, data)
    items = select(g, config)
    avatar = source.stem + "_VCam_Base.vrm"
    files = {avatar: base(g, data, items)}
    lines = [
        "VCam Camera on Android | custom accessories require Pro",
        "",
        "1. Extract this ZIP. In Avatar > Add > Files, open " + avatar,
        "2. Select that avatar. At the end of Accessories, tap Add > Files.",
        "3. Choose one GLB below. Repeat once for each item. Tap each to wear or remove.",
        "4. Long-press an item > Adjust Position to change Type, position, size or rotation.",
        "5. Check front and side while turning. VCam saves placement per avatar.",
        "",
        "Use this base alone for these items. The embedded edition already wears them.",
        "Loose items are rigid. A fitted piece can move differently from a skinned one.",
        "If the available attachments cannot follow the neck, use the embedded edition.",
        "",
        "Reference dimensions in mm (width x height x depth). These are not app slider values.",
    ]
    for i, (_, _, filename) in items.items():
        files[filename], size, center = item_glb(g, data, g["meshes"][i])
        lines.append(filename + "   " + " x ".join(f"{v:.1f}" for v in size))
        lines.append(
            "    Rest centre in display mm (X, Y, Z)   " + ", ".join(f"{v * 1000:.1f}" for v in center)
        )
    if source.stem.startswith("Midnight_Violet_v18") and set(files) == {
        avatar,
        "Crescent_Star_Clip.glb",
        "Silver_Helix_Cuff.glb",
        "Violet_Velvet_Choker.glb",
    }:
        lines.extend(
            [
                "",
                "Midnight Violet placement, looking straight at her",
                "Clip   Above the eyebrow on the viewer's left, across the swept fringe.",
                "Cuff   Outer rim of the visible ear on the viewer's right, above the two studs.",
                "Choker   Big gem in front below the chin, small clasp at the nape.",
                "Check it from both sides and turn the head. Use the closest available Type.",
                "The dangling cross belongs to the base and stays visible with the cuff off.",
            ]
        )
    lines.extend(["", "https://docs.vcamapp.com/en/vcamcamera/avatar/"])
    files["START_HERE.txt"] = ("\r\n".join(lines) + "\r\n").encode()
    with zipfile.ZipFile(dest, "x", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, raw in files.items():
            z.writestr(name, raw)
    with zipfile.ZipFile(dest) as z:
        require(
            z.namelist() == list(files) and all(z.read(k) == b for k, b in files.items()),
            "ZIP verification failed",
        )
    return list(files)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for param in ("source", "dest", "config"):
        cli.add_argument(param, type=Path)
    args = cli.parse_args()
    try:
        print(
            *pack(args.source, args.dest, json.loads(args.config.read_text(encoding="utf-8-sig"))),
            sep="\n",
        )
    except (OSError, ValueError, KeyError, IndexError, TypeError, struct.error) as exc:
        cli.error(str(exc))
