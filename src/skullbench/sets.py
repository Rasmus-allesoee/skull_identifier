"""Locked image sets: one reviewed crop per physical specimen, with a skull mask when needed.

A set lives in runs/bank/<name>/ and stays local. Its fingerprint in
datasets/<name>.sha256 covers every record and image, so an experiment can load it
without replaying the acquisition that produced it. Images open when they are asked for,
because thousands of crops do not fit in memory.
"""

import json
from collections.abc import Mapping
from pathlib import Path

from PIL import Image

from skullbench.common import digest, lock

ROOT = Path("runs/bank")
LOCKS = Path("datasets")
QUALITY = 92


class Images(Mapping):
    """Images by key, read from disk on demand."""

    def __init__(self, paths, mode="RGB"):
        self.paths, self.mode = paths, mode

    def __getitem__(self, key):
        with Image.open(self.paths[key]) as im:
            return im.convert(self.mode)

    def __iter__(self):
        return iter(self.paths)

    def __len__(self):
        return len(self.paths)


def fingerprint(records, crops, masks):
    keys = [r["key"] for r in records]
    if len(set(keys)) != len(keys) or not set(keys) == set(crops) == set(masks):
        raise ValueError("Records, crops and masks differ")
    pixels = {}
    for k in keys:
        crop, mask = crops[k], masks[k]
        if crop.size != mask.size:
            raise ValueError("Mask size differs from its crop")
        pixels[k] = [digest(crop.tobytes()), digest(mask.tobytes())]
    return lock([records, pixels])


def photo_fingerprint(records, paths):
    """For sets without masks. The files themselves are hashed, so nothing is decoded."""
    keys = [r["key"] for r in records]
    if len(set(keys)) != len(keys) or set(keys) != set(paths):
        raise ValueError("Records and crops differ")
    return lock([records, {k: digest(paths[k].read_bytes()) for k in keys}])


def seal(name, records, found, root, locks):
    (root / name / "records.json").write_text(json.dumps(records, indent=1))
    (locks / (name + ".sha256")).write_text(found + "\n")
    return found


def save(name, records, crops, masks, root=ROOT, locks=LOCKS):
    """Crops and masks as lossless files."""
    found = fingerprint(records, crops, masks)
    for folder, images in (("crops", crops), ("masks", masks)):
        (root / name / folder).mkdir(parents=True, exist_ok=True)
        for k, im in images.items():
            im.save(root / name / folder / (k + ".png"))
    return seal(name, records, found, root, locks)


def save_photos(name, records, crops, root=ROOT, locks=LOCKS):
    """Crops alone as JPEG, for large sets that never need a mask."""
    folder = root / name / "crops"
    folder.mkdir(parents=True, exist_ok=True)
    paths = {}
    for k in crops:
        paths[k] = folder / (k + ".jpg")
        crops[k].convert("RGB").save(paths[k], quality=QUALITY)
    return seal(name, records, photo_fingerprint(records, paths), root, locks)


def records_of(name, root=ROOT):
    """Records alone, unchecked. Use load, or features that carry the lock, before scoring."""
    return json.loads((root / name / "records.json").read_text())


def person(r):
    """The code of whoever took a photograph. Sets up to E016 name an observer by number, later ones hold the code already."""
    return r.get("finder") or digest(str(r.get("catalog", "")).removeprefix("observer "))[:12]


def codes(root=ROOT):
    """Tables since E017 hold a code of the whole text "observer 123" for the older sets. This gives the code that the same person has everywhere else."""
    found = [
        r["catalog"]
        for p in sorted(root.glob("*/records.json"))
        for r in json.loads(p.read_text())
        if str(r.get("catalog", "")).startswith("observer ")
    ]
    return {digest(c)[:12]: person(dict(catalog=c)) for c in found}


def apart(teachers, locked, same):
    """Fail if a locked record shares its person or its observation with a teacher. Teachers hold who and record, same comes from codes()."""
    people, records = {person(r) for r in locked}, {str(r["record"]) for r in locked}
    met = [
        r
        for r in teachers
        if same.get(r["who"], r["who"]) in people or r["record"] and str(r["record"]) in records
    ]
    if met:
        raise ValueError(
            f"{len(met)} teachers belong to a locked set, the first is {met[0]['name']}"
        )


def bytes_of(paths):
    """Fingerprint of the files as they lie on disk, without decoding them."""
    return lock({str(p): digest(p.read_bytes()) for p in paths})


def load(name, root=ROOT, locks=LOCKS):
    """Return records, crops and masks, or fail on any drift. Masks are empty for photo sets."""
    records, folder = records_of(name, root), root / name
    photos = {r["key"]: folder / "crops" / (r["key"] + ".jpg") for r in records}
    if photos and all(p.exists() for p in photos.values()):
        crops, masks, found = Images(photos), {}, photo_fingerprint(records, photos)
    else:
        paths = lambda kind: {r["key"]: folder / kind / (r["key"] + ".png") for r in records}  # noqa: E731
        crops, masks = Images(paths("crops")), Images(paths("masks"), "L")
        # Decoding hundreds of images is slow. A set that passed once is recognised by its bytes.
        stamp = folder / "passed.json"
        files = [folder / "records.json", *crops.paths.values(), *masks.paths.values()]
        now = bytes_of(files) if all(p.exists() for p in files) else ""
        past = json.loads(stamp.read_text()) if stamp.exists() else {}
        found = past.get(now) or fingerprint(records, crops, masks)
        if not past.get(now):
            stamp.write_text(json.dumps({now: found}))
    if found != (locks / (name + ".sha256")).read_text().strip():
        raise ValueError("Set drift: " + name)
    return records, crops, masks
