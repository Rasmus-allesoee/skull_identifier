"""Reviewed native crops and predeclared groups, no network access."""

import csv
import hashlib
import json
from itertools import combinations
from pathlib import Path

from PIL import Image, ImageOps

HERE = Path(__file__).resolve().parent
OUT = Path("runs/E006")
RESULTS = Path("results/E006")
TRIM = {
    "3-11p": (0, 0, 30, 40),
    "3-14p": (38, 28, 0, 0),
    "3-17p": (0, 0, 38, 0),
    "5-02": (0, 0, 45, 0),
    "5-33": (0, 0, 0, 36),
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def write(path, items):
    with path.open("w") as f:
        writer = csv.DictWriter(f, fieldnames=items[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(items)


def background(im):
    w, h = im.size
    dx, dy = w // 12, h // 12
    mosaic = Image.new("RGB", (2 * dx, dy))
    mosaic.paste(im.crop((0, 0, dx, dy)), (0, 0))
    mosaic.paste(im.crop((w - dx, 0, w, dy)), (dx, 0))
    return mosaic


def read_crop(r):
    with Image.open(OUT / (r["key"] + ".png")) as im:
        if im.mode != "RGB" or digest(im.tobytes()) != r["pixels"]:
            raise ValueError("Unreviewed pixels")
        a, b, c, d = TRIM.get(r["key"], (0, 0, 0, 0))
        return im.crop((a, b, im.width - c, im.height - d))


def dhash(im):
    values = im.convert("L").resize((17, 16)).get_flattened_data()
    return int(
        "".join(str(int(v > values[i + 1])) for i, v in enumerate(values) if i % 17 != 16), 2
    )


def checked():
    records = json.loads((OUT / "audit.json").read_text())
    seen = set()
    for r in records:
        meta = r["record"]
        if not (
            meta["license"] == "CC0 1.0"
            and r["media"]["license"] == "https://creativecommons.org/publicdomain/zero/1.0/"
            and meta["individualCount"] == "1"
            and meta["scientificName"].split()[:2] == r["label"].split()
            and meta["basisOfRecord"] == "PreservedSpecimen"
            and r["media"]["description"].lower() == r["catalog"].lower() + "_pal"
        ):
            raise ValueError("Metadata conflict")
        ids = {
            r["catalog"].removesuffix(".a"),
            meta["occurrenceID"],
            r["sha"],
            r["pixels"],
            r["media"]["identifier"],
            r["key"],
            digest(read_crop(r).tobytes()),
        }
        if seen & ids:
            raise ValueError("Resolve duplicate before splitting")
        seen.update(ids)
    return records


def folds(records):
    ordered = sorted(
        records,
        key=lambda r: (r["label"], r["collection"], digest(("E006:" + r["catalog"]).encode())),
    )
    return [
        dict(group=r["key"], label=r["label"], collection=r["collection"], fold=i % 3 + 1)
        for i, r in enumerate(ordered)
    ]


def fingerprint(records):
    return digest(json.dumps([records, TRIM, folds(records)], sort_keys=True).encode())


if __name__ == "__main__":
    data = checked()
    print(fingerprint(data))
    sheet = Image.new("RGB", (6 * 180, 6 * 120), "#444")
    hashes = {}
    for i, r in enumerate(data):
        im = read_crop(r)
        sheet.paste(background(im).resize((174, 114)), (i % 6 * 180, i // 6 * 120))
        hashes[r["key"]] = [
            dhash(x) for x in (im, ImageOps.mirror(im), ImageOps.flip(im), im.rotate(180))
        ]
    sheet.save(OUT / "corners.png")
    pairs = sorted(
        (min((hashes[a][0] ^ v).bit_count() for v in hashes[b]), a, b)
        for a, b in combinations(hashes, 2)
    )
    print(pairs[:10])
    write(OUT / "distances.csv", [dict(distance=d, a=a, b=b) for d, a, b in pairs])
    write(OUT / "folds.csv", folds(data))
