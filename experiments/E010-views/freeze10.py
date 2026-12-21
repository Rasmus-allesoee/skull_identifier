"""Audit linkage, source pixels and paired depth before any side-view inference."""

import json
from collections import Counter

from partners import HERE, OUT, RESULTS, cell, digest, lock, selected, source

# isort: split
from freeze9 import distances
from PIL import Image, ImageDraw
from pilot import rows, write


def reviewed():
    pool = json.loads((OUT / "pool.json").read_text())
    extra = selected(pool)
    if [lock(pool), lock(extra)] != (HERE / "selection.sha256").read_text().split():
        raise ValueError("Partner drift")
    cached = [r for r in pool if r["key"][0] in "235"]
    records = []
    images = {}
    hashes = {r["pal_sha"] for r in pool}
    for group, expected in [("cached", cached), ("add", extra)]:
        audit = json.loads((OUT / group / "audit.json").read_text())
        reviews = rows(HERE / (group + ".csv"))
        for r, rv, ref in zip(audit, reviews, expected, strict=True):
            if {k: v for k, v in r.items() if k not in ("sha", "box")} != ref or r["key"] != rv[
                "key"
            ]:
                raise ValueError("Review mismatch")
            if digest(source(r).read_bytes()) != r["sha"] or r["sha"] in hashes:
                raise ValueError("Source changed or duplicate")
            hashes.add(r["sha"])
            r.update(status=rv["status"], jaw=rv["jaw"], mark=rv["mark"], batch=group)
            records.append(r)
            if rv["status"] == "hold":
                continue
            if rv["status"] != "keep" or rv["mark"] != "none":
                raise ValueError("Uncleared image")
            if rv["box"]:
                r["box"] = json.loads(rv["box"])
            with Image.open(source(r)) as im:
                x, y, u, v = r["box"]
                if not (0 <= x < u <= im.width and 0 <= y < v <= im.height):
                    raise ValueError("Invalid bounds")
                patch = im.crop(r["box"]).convert("RGB")
            r["pixels"] = digest(patch.tobytes())
            if r["pixels"] in hashes:
                raise ValueError("Duplicate crop")
            hashes.add(r["pixels"])
            images[r["key"]] = patch
    kept = [r for r in records if r["key"] in images]
    if len(kept) != len(images):
        raise ValueError("Duplicate specimen")
    return pool, records, kept, images


def coverage(pool, records):
    table = []
    for label, src in sorted(set(map(cell, pool))):
        group = [r for r in records if cell(r) == (label, src)]
        counts = Counter(r["batch"] for r in group)
        paired = [r for r in group if r["status"] == "keep"]
        table.append(
            dict(
                label=label,
                collection=src,
                palatal=sum(cell(r) == (label, src) for r in pool),
                cached=counts["cached"],
                cached_pairs=sum(r["batch"] == "cached" for r in paired),
                fetched=counts["add"],
                marked=sum(r["mark"] != "none" for r in group),
                other_holds=sum(r["mark"] == "none" and r["status"] == "hold" for r in group),
                paired=len(paired),
                attached=sum(r["jaw"] == "attached" for r in paired),
            )
        )
    return table


if __name__ == "__main__":
    pool, records, kept, images = reviewed()
    RESULTS.mkdir(exist_ok=True, parents=True)
    write(RESULTS / "coverage.csv", coverage(pool, records))
    pairs = distances(images, images)
    print(len(pairs), pairs[:8])
    print(len(kept), lock(kept))
    sheet = Image.new("RGB", (1200, 160 * ((len(images) + 3) // 4)), "#444")
    for j, (k, im) in enumerate(images.items()):
        x, y = j % 4 * 300, j // 4 * 160
        im.thumbnail((296, 140))
        sheet.paste(im, (x, y))
        ImageDraw.Draw(sheet).text((x, y + 141), k)
    sheet.save(OUT / "pairs.jpg", quality=96)
