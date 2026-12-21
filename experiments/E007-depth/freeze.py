"""Reconstruct selected native crops and lock E007 across both collections."""

import json
import sys
from itertools import combinations
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "E006-baseline"))
from panel6 import background, dhash, read_crop
from PIL import Image, ImageDraw, ImageOps
from pilot import HERE, OUT, RESULTS, base, checked, digest, rows, source, write
from score6 import load_features


def reviewed():
    old = checked()
    load_features()
    records = json.loads((OUT / "audit.json").read_text())
    selected = [{k: v for k, v in r.items() if k not in ("sha", "box")} for r in records]
    if (
        digest(json.dumps(selected, sort_keys=True).encode())
        != (HERE / "selection.sha256").read_text().strip()
    ):
        raise ValueError("Unrecognized metadata")
    reviews = {r["key"]: r for r in rows(HERE / "review.csv")}
    if set(reviews) != {r["key"] for r in records}:
        raise ValueError("Incomplete review")
    for r in records:
        if digest(source(r).read_bytes()) != r["sha"]:
            raise ValueError("Source changed")
        rv = reviews[r["key"]]
        r["status"] = rv["status"]
        if rv["box"]:
            r["box"] = json.loads(rv["box"])
    keep = old + [r for r in records if r["status"] == "keep"]
    ids = set()
    images = {}
    for r in keep:
        if r["key"].startswith("7-"):
            with Image.open(source(r)) as im:
                x, y, u, v = r["box"]
                if not (0 <= x < u <= im.width and 0 <= y < v <= im.height):
                    raise ValueError("Invalid bounds")
                patch = im.crop(r["box"]).convert("RGB")
                r["pixels"] = digest(patch.tobytes())
        else:
            patch = read_crop(r)
        keys = {
            base(r["catalog"]),
            r["media"]["identifier"],
            r["sha"],
            r["record"]["occurrenceID"],
            digest(patch.tobytes()),
            r["key"],
        }
        if ids & keys:
            raise ValueError("Resolve duplicates")
        ids.update(keys)
        images[r["key"]] = patch
    return keep, images


def lock(records):
    return digest(json.dumps(records, sort_keys=True).encode())


def review(records, images):
    hashes = {}
    new = [r for r in records if r["key"].startswith("7-")]
    corners = Image.new("RGB", (960, 100 * ((len(new) + 5) // 6)), "#444")
    for i, r in enumerate(new):
        corners.paste(
            background(images[r["key"]]).resize((155, 96)), (160 * (i % 6), 100 * (i // 6))
        )
    corners.save(OUT / "corners.png")
    for i, r in enumerate(sorted(records, key=lambda r: r["label"])):
        key = r["key"]
        im = images[key]
        hashes[key] = [
            dhash(x) for x in (im, ImageOps.mirror(im), ImageOps.flip(im), im.rotate(180))
        ]
        if i % 24 == 0:
            sheet = Image.new("RGB", (1200, 6 * 195), "#333")
        x, y = i % 4 * 300, i % 24 // 4 * 195
        small = im.copy()
        small.thumbnail((297, 172))
        sheet.paste(small, (x, y))
        ImageDraw.Draw(sheet).text((x, y + 173), key + " " + r["label"])
        if i % 24 == 23 or i == len(records) - 1:
            sheet.save(OUT / f"kept{i // 24}.jpg", quality=95)
    pairs = sorted(
        (min((hashes[a][0] ^ v).bit_count() for v in hashes[b]), a, b)
        for a, b in combinations(hashes, 2)
    )
    print(len(pairs), pairs[:12])
    write(OUT / "pairs.csv", [dict(distance=d, a=a, b=b) for d, a, b in pairs])
    table = rows(RESULTS / "depth.csv")
    for cell in table:
        n = sum(
            r["label"] == cell["label"] and r["collection"] == cell["collection"] for r in new
        )
        cell.update(
            added=n,
            total=n + int(cell["e006"]),
            remaining=int(cell["unseen_groups"]) - int(cell["selected"]),
        )
    write(RESULTS / "availability.csv", table)
    print(lock(records))


if __name__ == "__main__":
    review(*reviewed())
