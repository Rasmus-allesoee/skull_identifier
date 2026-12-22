"""Hashes, locks and small tables shared by experiments."""

import csv
import hashlib
import json
from itertools import combinations
from pathlib import Path

from PIL import Image, ImageOps


def digest(data):
    return hashlib.sha256(data.encode() if isinstance(data, str) else data).hexdigest()


def lock(records):
    """Fingerprint of any JSON value, independent of key order."""
    return digest(json.dumps(records, sort_keys=True))


def rows(path):
    with Path(path).open() as f:
        return list(csv.DictReader(f))


def write(path, items):
    with Path(path).open("w") as f:
        writer = csv.DictWriter(f, fieldnames=items[0], lineterminator="\n")
        writer.writeheader()
        for row in items:
            writer.writerow(
                {k: round(v, 8) if isinstance(v, float) else v for k, v in row.items()}
            )


def dhash(im):
    """256-bit difference hash. Small distances only suggest pairs for visual review."""
    small = im.convert("L").resize((17, 16), Image.Resampling.BICUBIC)
    values = small.tobytes()
    bits = (values[i] > values[i + 1] for i in range(len(values)) if i % 17 != 16)
    return int("".join("01"[b] for b in bits), 2)


def orientations(im):
    return [dhash(x) for x in (im, ImageOps.mirror(im), ImageOps.flip(im), im.rotate(180))]


def distances(hashes, fresh):
    """Closest reflected distance for every pair touching a fresh key."""
    return sorted(
        (min((hashes[a][0] ^ h).bit_count() for h in hashes[b]), a, b)
        for a, b in combinations(hashes, 2)
        if a in fresh or b in fresh
    )
