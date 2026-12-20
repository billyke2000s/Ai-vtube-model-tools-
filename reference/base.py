import json, struct, numpy as np


def read(f):
    b = open(f, "rb").read()
    end = 20 + struct.unpack_from("<I", b, 12)[0]
    g = json.loads(b[20:end])
    d = b[end + 8 :]

    def a(i):
        r = g["accessors"][i]
        if "sparse" in r:
            q = r["sparse"]
            w = q["indices"]
            ix = np.frombuffer(
                d,
                {5121: "B", 5123: "H", 5125: "I"}[w["componentType"]],
                count=q["count"],
                offset=g["bufferViews"][w["bufferView"]].get("byteOffset", 0) + w.get("byteOffset", 0),
            )
            w = q["values"]
            y = np.zeros((r["count"], 3), "f")
            y[ix] = np.frombuffer(
                d,
                "f",
                count=q["count"] * 3,
                offset=g["bufferViews"][w["bufferView"]].get("byteOffset", 0) + w.get("byteOffset", 0),
            ).reshape(-1, 3)
            return y
        v = g["bufferViews"][r["bufferView"]]
        return np.frombuffer(
            d,
            dtype={5126: "f", 5123: "H", 5121: "B", 5125: "I"}[r["componentType"]],
            offset=v.get("byteOffset", 0) + r.get("byteOffset", 0),
            count=r["count"] * dict(VEC3=3, VEC2=2, VEC4=4, SCALAR=1, MAT4=16)[r["type"]],
        ).reshape(r["count"], -1)

    return g, d, a


from layout import check_files, check_shape

O, V = map(read, check_files())


def mesh(X, i):
    g, d, a = X
    p = g["meshes"][i]["primitives"][0]
    return (
        a(p["attributes"]["POSITION"]),
        a(p["indices"]).reshape(-1, 3),
        {k: a(v) for k, v in p["attributes"].items()},
    )


if __name__ == "__main__":
    for X in O, V:
        g, d, a = X
        print(len(g["skins"][0]["joints"]), len(g.get("animations", [])), len(g["images"]))
        for i, m in enumerate(g["meshes"]):
            x, t, h = mesh(X, i)
            print(i, len(t), x.min(0).round(4), x.max(0).round(4))
        print(str(g["materials"][min(1, len(g["materials"]) - 1)])[:600])
    for m in V[0]["extensions"]["VRM"]["materialProperties"][:5]:
        print(
            m["name"],
            m["shader"],
            m["vectorProperties"].get("_ShadeColor"),
            m["floatProperties"].get("_ShadeToony"),
            m["textureProperties"],
        )
from PIL import Image
import io


def texture(X, i):
    g, d, a = X
    v = g["bufferViews"][g["images"][g["textures"][i]["source"]]["bufferView"]]
    o = v.get("byteOffset", 0)
    return np.asarray(Image.open(io.BytesIO(d[o : o + v["byteLength"]])).convert("RGBA"))


def bones(X):
    g, d, a = X
    s = g["skins"][0]
    return {
        g["nodes"][k]["name"].replace("mixamorig:", ""): np.linalg.inv(m.reshape(4, 4).T)[:3, 3]
        for k, m in zip(s["joints"], a(s["inverseBindMatrices"]))
    }


check_shape(O, V, mesh, texture)
