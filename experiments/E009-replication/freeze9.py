"""Reconstruct local development queries and compare them to the frozen bank."""

import json
from itertools import combinations

from select9 import HERE, LABELS, OUT, lock

# isort: split
from panel6 import dhash
from PIL import Image, ImageOps
from pilot import base, digest, rows, source, write
from study import panel


def targets():
    records = json.loads((OUT / "audit.json").read_text())
    raw = [{k: v for k, v in r.items() if k not in ("sha", "box")} for r in records]
    if lock(raw) != (HERE / "selection.sha256").read_text().strip():
        raise ValueError("Selection drift")
    reviews = rows(HERE / "review.csv")
    if [r["key"] for r in reviews] != [r["key"] for r in records]:
        raise ValueError("Incomplete review")
    images = {}
    keep = []
    for r, decision in zip(records, reviews, strict=True):
        if digest(source(r).read_bytes()) != r["sha"]:
            raise ValueError("Source changed")
        if decision["status"] == "hold":
            continue
        if decision["status"] != "keep":
            raise ValueError("Missing decision")
        if decision["box"]:
            r["box"] = json.loads(decision["box"])
        with Image.open(source(r)) as im:
            x, y, u, v = r["box"]
            if not (0 <= x < u <= im.width and 0 <= y < v <= im.height):
                raise ValueError("Invalid crop")
            patch = im.crop(r["box"]).convert("RGB")
        images[r["key"]] = patch
        r["pixels"] = digest(patch.tobytes())
        keep.append(r)
    return keep, images


def check_groups(records, images):
    seen = set()
    for r in records:
        ids = {
            base(r["catalog"]),
            r["media"]["identifier"],
            r["sha"],
            r["record"]["occurrenceID"],
            digest(images[r["key"]].tobytes()),
            r["key"],
        }
        if seen & ids:
            raise ValueError("Duplicate group")
        seen.update(ids)


def prepare():
    train, bank, features = panel()
    queries, images = targets()
    check_groups(train + queries, bank | images)
    fingerprint = lock([LABELS, train, queries])
    return train, bank, features, queries, images, fingerprint


def distances(images, fresh):
    hashes = {
        k: [dhash(x) for x in (im, ImageOps.mirror(im), ImageOps.flip(im), im.rotate(180))]
        for k, im in images.items()
    }
    return sorted(
        (min((hashes[a][0] ^ h).bit_count() for h in hashes[b]), a, b)
        for a, b in combinations(hashes, 2)
        if a in fresh or b in fresh
    )


if __name__ == "__main__":
    train, bank, _, queries, images, fingerprint = prepare()
    pairs = distances(bank | images, images)
    write(OUT / "pairs.csv", [dict(distance=d, a=a, b=b) for d, a, b in pairs])
    print(len(queries), len(pairs), pairs[:15])
    print(fingerprint)
