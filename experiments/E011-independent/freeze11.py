"""Rebuild reviewed crops, check identity against the bank and lock the panel."""

import json
import re
from collections import Counter

from PIL import Image, ImageDraw, ImageOps
from probe import LABELS, museum
from select11 import CACHE, HERE, OUT, source
from triage import leads

from skullbench import bank
from skullbench.common import digest, distances, lock, orientations, rows, write

MIN_SIDE = 200
# Locked with the panel, then dropped after scoring because the label is wrong. MNHN
# MO-1997-1828 is the holotype of Plecotus velatus, now Histiotus velatus, from Brazil.
WITHDRAWN = {"11-17"}
# Quarter turns that bring the snout to the left, the most common bank pose.
TURN = {"left": None, "up": Image.Transpose.ROTATE_90, "down": Image.Transpose.ROTATE_270}
TURN["right"] = Image.Transpose.ROTATE_180


def held(r):
    """Full photograph, or the 300 px GBIF copy when the museum host refused access."""
    full = source(r)
    return full if full.exists() else CACHE / "e011-thumbs" / digest(r["thumb"])


def conflicts(label, record):
    """Other scientific names in the museum's own image titles for this record."""
    media = [m for r in museum(label) if str(r["key"]) == record for m in r["media"]]
    names = set()
    for m in media:
        names.update(re.findall(r"USNM \d+ ([A-Z][a-z]+ [a-z]+)\b", m.get("title") or ""))
    return sorted(n for n in names if n != label)


def reviewed():
    panel = json.loads((OUT / "panel.json").read_text())
    if lock(panel) != (HERE / "selection.sha256").read_text().strip():
        raise ValueError("Selection drift")
    keep, images = [], {}
    for r, rv in zip(panel, rows(HERE / "review.csv"), strict=True):
        if r["key"] != rv["key"] or rv["status"] not in ("keep", "hold"):
            raise ValueError("Review mismatch")
        if rv["status"] == "hold":
            continue
        if r["source"] == "USNM" and conflicts(r["label"], r["record"]):
            raise ValueError("Media names another species")
        box = json.loads(rv["box"])
        with Image.open(held(r)) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            x, y, u, v = box
            if not (0 <= x < u <= im.width and 0 <= y < v <= im.height):
                raise ValueError("Invalid bounds")
            patch = im.crop(box)
        if max(patch.size) < MIN_SIDE:
            raise ValueError("Too few pixels")
        images[r["key"]] = patch
        keep.append(
            dict(
                r,
                quality=rv["quality"],
                snout=rv["snout"],
                box=box,
                file=digest(held(r).read_bytes()),
                pixels=digest(patch.tobytes()),
            )
        )
    return panel, keep, images


def scored(keep):
    """The locked panel without skulls whose label was later disproved."""
    return [r for r in keep if r["key"] not in WITHDRAWN]


def check_independent(keep, reference):
    """No shared identifier, file, crop or collection with the Naturalis bank."""
    seen = {v for r in reference for v in (r["file"], r["pixels"], r["url"], r["key"])}
    for r in keep:
        ids = {r["file"], r["pixels"], r["url"], r["key"], (r["source"], r["record"])}
        if seen & ids:
            raise ValueError("Duplicate " + r["key"])
        seen |= ids
    if {r["source"] for r in keep} & {r["collection"] for r in reference}:
        raise ValueError("Naturalis specimen")


def coverage(panel, keep, reserve):
    """Open-licence records seen, chosen, held or withdrawn, and scored for every label and source."""
    seen = {(r["label"], r["source"], r["record"]) for r in leads()}
    kept = {r["key"] for r in keep}
    table = []
    for label in LABELS:
        for src in sorted({s for k, s, _ in seen if k == label}) or ["none"]:
            chosen = [r for r in panel if (r["label"], r["source"]) == (label, src)]
            n = sum(r["key"] in kept for r in chosen)
            table.append(
                dict(
                    label=label,
                    source=src,
                    open_records=sum((k, s) == (label, src) for k, s, _ in seen),
                    selected=len(chosen),
                    held=len(chosen) - n,
                    scored=n,
                    reserve=sum((r["label"], r["source"]) == (label, src) for r in reserve),
                )
            )
    return table


def upright(im, snout):
    turn = TURN[snout]
    return im if turn is None else im.transpose(turn)


if __name__ == "__main__":
    panel, keep, images = reviewed()
    reference, _ = bank.load()
    check_independent(keep, reference)
    hashes = {k: orientations(im) for k, im in images.items()}
    hashes |= {r["key"]: [int(h, 16) for h in r["hashes"]] for r in reference}
    pairs = distances(hashes, set(images))
    write(OUT / "pairs.csv", [dict(distance=d, a=a, b=b) for d, a, b in pairs])
    print(len(pairs), "comparisons, closest", pairs[:8])
    print(
        "same observer",
        [
            k
            for k, n in Counter(
                r["catalog"] for r in keep if r["source"] == "iNaturalist"
            ).items()
            if n > 1
        ],
    )
    print(Counter((r["label"], r["kind"]) for r in keep))
    print(len(keep), lock(keep))
    reserve = json.loads((OUT / "reserve.json").read_text())
    print(
        "reserve conflicts",
        [r["catalog"] for r in reserve if conflicts(r["label"], r["record"])],
    )
    write(HERE.parents[1] / "results/E011/coverage.csv", coverage(panel, scored(keep), reserve))
    sheet = Image.new("RGB", (8 * 190, 206 * ((len(keep) + 7) // 8)), "#444")
    for i, r in enumerate(keep):
        small = upright(images[r["key"]], r["snout"]).copy()
        small.thumbnail((186, 186))
        x, y = i % 8 * 190, i // 8 * 206
        sheet.paste(small, (x, y))
        ImageDraw.Draw(sheet).text((x, y + 188), f"{r['key']} {r['label'][:14]} {r['quality']}")
    sheet.save(OUT / "kept.jpg", quality=93)
