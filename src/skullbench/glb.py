"""Make a 3D model in one GLB file lighter. Pictures inside are shrunk, and a bare shape with millions of triangles gets fewer."""

import io
import json
import struct

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None


def opened(data):
    """The description and the packed numbers of a GLB file."""
    magic, version, _ = struct.unpack("<4sII", data[:12])
    if magic != b"glTF" or version != 2:
        raise ValueError("Not a GLB file of version 2")
    at, parts = 12, {}
    while at + 8 <= len(data):
        size, kind = struct.unpack("<I4s", data[at : at + 8])
        parts.setdefault(kind, data[at + 8 : at + 8 + size])
        at += 8 + size
    return json.loads(parts[b"JSON"]), parts.get(b"BIN\0", b"")


def closed(about, packed):
    text = json.dumps(about, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)
    packed += b"\0" * (-len(packed) % 4)
    chunks = struct.pack("<I4s", len(text), b"JSON") + text
    chunks += struct.pack("<I4s", len(packed), b"BIN\0") + packed
    return struct.pack("<4sII", b"glTF", 2, 12 + len(chunks)) + chunks


def smaller(data, side, quality=90):
    """A picture no larger than side, as JPEG. None when that would not make it lighter or it cannot be read."""
    try:
        im = Image.open(io.BytesIO(data))
        im.load()
    except Exception:
        return None
    if im.mode in ("RGBA", "LA", "P") and im.convert("RGBA").getextrema()[3][0] < 250:
        return None  # holes in the skull are drawn with a clear part of the picture
    im = im.convert("RGB")
    im.thumbnail((side, side), Image.Resampling.LANCZOS)
    held = io.BytesIO()
    im.save(held, "JPEG", quality=quality)
    return held.getvalue() if held.tell() < len(data) else None


def lighter(data, side=2048):
    """The same model with smaller pictures."""
    about, packed = opened(data)
    views, new = about.get("bufferViews", []), {}
    for im in about.get("images", []):
        if "bufferView" not in im:
            continue
        v = views[im["bufferView"]]
        at = v.get("byteOffset", 0)
        if made := smaller(packed[at : at + v["byteLength"]], side):
            new[im["bufferView"]] = made
            im["mimeType"] = "image/jpeg"
    if not new or len(about.get("buffers", [])) != 1:
        return data
    out = bytearray()
    for i, v in enumerate(views):
        at = v.get("byteOffset", 0)
        piece = new.get(i, packed[at : at + v["byteLength"]])
        out += b"\0" * (-len(out) % 4)
        v["byteOffset"], v["byteLength"] = len(out), len(piece)
        out += piece
    about["buffers"][0]["byteLength"] = len(out)
    return closed(about, bytes(out))


KINDS = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}


def numbers(about, packed, n):
    """One list of numbers from a model, a row for each corner."""
    a = about["accessors"][n]
    v, kind = about["bufferViews"][a["bufferView"]], np.dtype(KINDS[a["componentType"]])
    wide = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4)[a["type"]]
    at = v.get("byteOffset", 0) + a.get("byteOffset", 0)
    step = v.get("byteStride") or kind.itemsize * wide
    return np.ndarray((a["count"], wide), kind, packed, at, (step, kind.itemsize))


def placed(node):
    """Where a node puts its shape, as a matrix for columns."""
    if "matrix" in node:
        return np.array(node["matrix"], float).reshape(4, 4).T
    x, y, z, w = node.get("rotation", (0, 0, 0, 1))
    turn = np.array([
        [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
        [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
        [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)],
    ])  # fmt: skip
    out = np.eye(4)
    out[:3, :3] = turn * np.array(node.get("scale", (1, 1, 1)))
    out[:3, 3] = node.get("translation", (0, 0, 0))
    return out


def shape(about, packed):
    """All corners and triangles of a model in one frame, with equal corners joined."""
    corners, sides, held = [], [], 0
    scene = about["scenes"][about.get("scene", 0)]
    waiting = [(n, np.eye(4)) for n in scene["nodes"]]
    while waiting:
        n, above = waiting.pop()
        node = about["nodes"][n]
        here = above @ placed(node)
        waiting += [(k, here) for k in node.get("children", [])]
        for part in about["meshes"][node["mesh"]]["primitives"] if "mesh" in node else []:
            if part.get("mode", 4) != 4 or part.get("extensions"):
                raise ValueError("Not plain triangles")
            p = numbers(about, packed, part["attributes"]["POSITION"]).astype(float)
            i = (
                numbers(about, packed, part["indices"])[:, 0]
                if "indices" in part
                else np.arange(len(p))
            )
            corners.append(p @ here[:3, :3].T + here[:3, 3])
            sides.append(i.astype(np.int64).reshape(-1, 3) + held)
            held += len(p)
    return joined(np.concatenate(corners), np.concatenate(sides))


def joined(corners, sides):
    """Triangles that share their corners, since many files write every corner once for each triangle."""
    fine = np.ptp(corners, 0).max() * 1e-6
    _, first, which = np.unique(
        np.round(corners / fine).astype(np.int64),
        axis=0,
        return_index=True,
        return_inverse=True,
    )
    sides = which.reshape(-1)[sides]
    whole = (
        (sides[:, 0] != sides[:, 1])
        & (sides[:, 1] != sides[:, 2])
        & (sides[:, 0] != sides[:, 2])
    )
    return corners[first].astype(np.float32), sides[whole].astype(np.int32)


def thinned(data, most=400_000):
    """The same bare shape with fewer triangles and smooth shading. A model that carries colours, or is light already, stays as it is."""
    about, packed = opened(data)
    parts = [p for m in about["meshes"] for p in m["primitives"]]
    coloured = about.get("images") or any("COLOR_0" in p["attributes"] for p in parts)
    if coloured or len(data) < most * 24:
        return data
    out = bare(*shape(about, packed), most)
    return out if len(out) < len(data) else data


def bare(corners, sides, most=400_000):
    """A model that is nothing but a shape, with smooth shading and no more triangles than most."""
    if len(sides) > most:
        import fast_simplification

        corners, sides = fast_simplification.simplify(corners, sides, target_count=most)
    a, b, c = (corners[sides[:, k]] for k in range(3))
    flat, normal = np.cross(b - a, c - a), np.zeros((len(corners), 3))
    for k in range(3):
        for d in range(3):
            normal[:, d] += np.bincount(sides[:, k], flat[:, d], len(corners))
    normal /= np.linalg.norm(normal, axis=1, keepdims=True).clip(1e-30)
    pieces = [
        np.asarray(corners, "<f4"),
        normal.astype("<f4"),
        np.asarray(sides, "<u4").reshape(-1),
    ]
    views, at = [], 0
    for x in pieces:
        views.append(dict(buffer=0, byteOffset=at, byteLength=x.nbytes))
        at += x.nbytes
    low, high = (x.tolist() for x in (pieces[0].min(0), pieces[0].max(0)))
    about = dict(
        asset=dict(version="2.0"), scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0)],
        meshes=[dict(primitives=[dict(attributes=dict(POSITION=0, NORMAL=1), indices=2)])],
        accessors=[
            dict(bufferView=0, componentType=5126, count=len(corners), type="VEC3", min=low, max=high),
            dict(bufferView=1, componentType=5126, count=len(corners), type="VEC3"),
            dict(bufferView=2, componentType=5125, count=len(pieces[2]), type="SCALAR"),
        ],
        bufferViews=views, buffers=[dict(byteLength=at)],
    )  # fmt: skip
    return closed(about, b"".join(x.tobytes() for x in pieces))
