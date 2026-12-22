"""Locked image sets: one reviewed crop and one skull mask per physical specimen.

A set lives in runs/bank/<name>/ and stays local. Its fingerprint in
datasets/<name>.sha256 covers every record, crop pixel and mask pixel, so an
experiment can load it without replaying the acquisition that produced it.
"""

import json
from pathlib import Path

from PIL import Image

from skullbench.common import digest, lock

ROOT = Path("runs/bank")
LOCKS = Path("datasets")


def fingerprint(records, crops, masks):
    keys = [r["key"] for r in records]
    if len(set(keys)) != len(keys) or not set(keys) == set(crops) == set(masks):
        raise ValueError("Records, crops and masks differ")
    if any(crops[k].size != masks[k].size for k in keys):
        raise ValueError("Mask size differs from its crop")
    pixels = {k: [digest(x[k].tobytes()) for x in (crops, masks)] for k in keys}
    return lock([records, pixels])


def save(name, records, crops, masks, root=ROOT, locks=LOCKS):
    found = fingerprint(records, crops, masks)
    for folder, images in (("crops", crops), ("masks", masks)):
        (root / name / folder).mkdir(parents=True, exist_ok=True)
        for k, im in images.items():
            im.save(root / name / folder / (k + ".png"))
    (root / name / "records.json").write_text(json.dumps(records, indent=1))
    (locks / (name + ".sha256")).write_text(found + "\n")
    return found


def load(name, root=ROOT, locks=LOCKS):
    """Return records, crops and binary masks, or fail on any drift."""
    records = json.loads((root / name / "records.json").read_text())
    crops, masks = {}, {}
    for r in records:
        for folder, images, mode in (("crops", crops, "RGB"), ("masks", masks, "L")):
            with Image.open(root / name / folder / (r["key"] + ".png")) as im:
                images[r["key"]] = im.convert(mode)
    if fingerprint(records, crops, masks) != (locks / (name + ".sha256")).read_text().strip():
        raise ValueError("Set drift: " + name)
    return records, crops, masks
