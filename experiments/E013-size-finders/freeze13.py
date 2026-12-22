"""Crop, mask and lock the reviewed fresh skulls. No encoder runs here."""

import json
from collections import Counter
from pathlib import Path

from propose13 import full
from select13 import HERE, OUT, chosen, source

from skullbench import sets
from skullbench.common import digest, distances, lock, orientations, rows, write
from skullbench.masks import Masker, binary

NAME = "fresh-palatal-v1"
MIN_SIDE = 200
OLD = ("naturalis-palatal-images-v1", "independent-palatal-v1", "confirm-fox-squirrel-v1")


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
        box = json.loads(rv["box"])
        crop = full(r).crop(box)
        if max(crop.size) < MIN_SIDE:
            raise ValueError("Too few pixels")
        crops[r["key"]] = crop
        extra = dict(collection=r["source"], quality=rv["quality"], box=box)
        extra |= dict(file=digest(source(r).read_bytes()), pixels=digest(crop.tobytes()))
        keep.append(r | extra)
    return keep, crops


if __name__ == "__main__":
    keep, crops = reviewed()
    masker = Masker()
    masks = {k: binary(masker(im)) for k, im in crops.items()}
    old, old_crops = [], {}
    for name in OLD:
        records, images, _ = sets.load(name)
        old += records
        old_crops |= images
    for field in ("file", "pixels", "url", "record", "key"):
        fresh = [r[field] for r in keep]
        if len(set(fresh)) != len(fresh) or set(fresh) & {r.get(field) for r in old}:
            raise ValueError("Duplicate " + field)
    people = {r["catalog"] for r in keep if r["kind"] == "field"}
    if people & {r.get("catalog") for r in old}:
        raise ValueError("An observer was scored before")
    pairs = distances({k: orientations(im) for k, im in (old_crops | crops).items()}, set(crops))
    write(OUT / "pairs.csv", [dict(distance=d, a=a, b=b) for d, a, b in pairs])
    print(len(pairs), "comparisons, closest", pairs[:6])
    for k, n in sorted(Counter((r["label"], r["kind"], r["quality"]) for r in keep).items()):
        print(*k, n)
    print(len(people), "observers, after 1 May 2024", end=" ")
    print(sum(r["created"] >= "2024-05-01" for r in keep if r["kind"] == "field"))
    print(sets.save(NAME, keep, crops, masks), Path(sets.LOCKS / (NAME + ".sha256")))
