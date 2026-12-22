"""Crop, mask and lock the reviewed confirmation skulls. No encoder runs here."""

import json
import sys
from collections import Counter

import numpy as np
from PIL import Image, ImageDraw, ImageOps
from select12 import HERE, OUT, chosen, source

from skullbench import sets
from skullbench.common import digest, distances, lock, orientations, rows, write
from skullbench.masks import Masker, binary, on_black

sys.path.insert(0, str(HERE.parent / "E011-independent"))
from freeze11 import conflicts  # noqa: E402

NAME = "confirm-fox-squirrel-v1"
MIN_SIDE = 200


def brightest(im):
    """Bounds of the largest bright object below the scale bar on a black backdrop."""
    small = im.copy()
    small.thumbnail((400, 400))
    bright = np.asarray(small).max(2) > 60
    height, width = bright.shape
    seen, best = np.zeros_like(bright), (0, None)
    for i, j in zip(*np.nonzero(bright), strict=True):
        if seen[i, j]:
            continue
        seen[i, j], stack, points = True, [(i, j)], []
        while stack:
            y, x = stack.pop()
            points.append((x, y))
            for v, u in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                if 0 <= v < height and 0 <= u < width and bright[v, u] and not seen[v, u]:
                    seen[v, u] = True
                    stack.append((v, u))
        xs, ys = zip(*points, strict=True)
        if min(ys) > 2 and len(points) > best[0]:
            best = len(points), (min(xs), min(ys), max(xs) + 1, max(ys) + 1)
    scale = im.width / width, im.height / height
    return tuple(round(float(v) * scale[i % 2]) for i, v in enumerate(best[1]))


def reviewed():
    picks = chosen()
    if lock(picks) != (HERE / "selection.sha256").read_text().strip():
        raise ValueError("Selection drift")
    keep, crops = [], {}
    for r, rv in zip(picks, rows(HERE / "review.csv"), strict=True):
        if r["key"] != rv["key"] or rv["status"] not in ("keep", "hold"):
            raise ValueError("Review mismatch")
        if rv["status"] == "hold":
            continue
        if r["source"] == "USNM" and conflicts(r["label"], r["record"]):
            raise ValueError("Media names another species")
        box = json.loads(rv["box"])
        with Image.open(source(r)) as im:
            crop = ImageOps.exif_transpose(im).convert("RGB").crop(box)
        if max(crop.size) < MIN_SIDE:
            raise ValueError("Too few pixels")
        crops[r["key"]] = crop
        keep.append(
            dict(
                r,
                collection=r["source"],
                quality=rv["quality"],
                box=box,
                file=digest(source(r).read_bytes()),
                pixels=digest(crop.tobytes()),
            )
        )
    return keep, crops


if __name__ == "__main__":
    keep, crops = reviewed()
    masker = Masker()
    masks = {k: binary(masker(im)) for k, im in crops.items()}
    old, old_crops = [], {}
    for name in ("naturalis-palatal-images-v1", "independent-palatal-v1"):
        records, images, _ = sets.load(name)
        old += records
        old_crops |= images
    for field in ("file", "pixels", "url", "record", "key"):
        fresh = [r[field] for r in keep]
        if len(set(fresh)) != len(fresh) or set(fresh) & {r.get(field) for r in old}:
            raise ValueError("Duplicate " + field)
    observers = Counter(r["catalog"] for r in keep if r["kind"] == "field")
    print("observers with two skulls", [k for k, n in observers.items() if n > 1])
    pairs = distances({k: orientations(im) for k, im in (old_crops | crops).items()}, set(crops))
    write(OUT / "confirm-pairs.csv", [dict(distance=d, a=a, b=b) for d, a, b in pairs])
    print(len(pairs), "comparisons, closest", pairs[:6])
    print(Counter((r["label"], r["quality"]) for r in keep))
    print("foxes after 1 May 2024", sum(r.get("created", "") >= "2024-05-01" for r in keep))
    print(sets.save(NAME, keep, crops, masks))
    side = 200
    sheet = Image.new("RGB", (14 * side, 4 * 2 * side), "#444")
    for i, r in enumerate(keep):
        for j, im in enumerate((crops[r["key"]], on_black(crops[r["key"]], masks[r["key"]]))):
            small = im.copy()
            small.thumbnail((side - 4, side - 14))
            spot = i % 14 * side, (i // 14 * 2 + j) * side
            sheet.paste(small, spot)
            ImageDraw.Draw(sheet).text((spot[0], spot[1] + side - 12), r["key"])
    sheet.save(OUT / "confirm.jpg", quality=90)
