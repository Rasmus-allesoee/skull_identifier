"""Greatest skull length of every Naturalis reference, from the ruler or grid in its photograph.

Scale is the period of the millimetre ticks on the top ruler, checked against the left
ruler where that one can be read. Foxes, one red squirrel and one pipistrelle lie on 1 cm
grid paper instead. Length is the extent of the reviewed skull mask along its long axis,
ignoring threads and loose fragments.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image

from skullbench import sets
from skullbench.common import digest, rows, write
from skullbench.rulers import extent, grid, period, ruler

BANK = "naturalis-palatal-images-v1"
OUT = Path("results/E013/lengths.csv")
FRESH = "fresh-palatal-v1"
SQUIRRELS = Path("results/E012/length.csv")
# Millimetre ticks to search in museum photographs, in pixels, and the rows holding the ruler.
TICKS = {"BBM": (14, 30), "TAM": (6, 20)}
WIDE = {"13-104", "13-105"}  # same ruler, photographed from further away
FOX = "Vulpes vulpes"
# Spacing to search, in pixels. Read off the photographs, since a multiple also fits.
GRID = {"9-41": (45, 90), "3-03p": (200, 300)}
FOXES = (45, 90)


def scale(record):
    """Pixels per millimetre, the kind of scale, and the gap to the left ruler if readable."""
    with Image.open(Path("data/previews") / digest(record["url"])) as im:
        gray = np.asarray(im.convert("L")).astype(float)
    if record["label"] == FOX or record["key"] in GRID:
        return grid(gray, *GRID.get(record["key"], FOXES)) / 10, "grid", ""
    top, left = ruler(gray), ruler(gray.T)
    # A few left rulers are cut by the edge of the scan and only show coarse marks.
    gap = abs(top[0] / left[0] - 1)
    return top[0], "ruler", gap if gap < 0.1 else ""


def bar(rgb):
    """Kansas prints a white 1 cm bar above the skull. Its length in pixels."""
    white = (rgb[: rgb.shape[0] // 14].min(2) > 200).astype(int)
    edges = np.diff(np.pad(white, ((0, 0), (1, 1))), axis=1)
    runs = [np.flatnonzero(row).reshape(-1, 2) for row in edges]
    return max((int((r[:, 1] - r[:, 0]).max()) for r in runs if len(r)), default=0)


def museum(record):
    """Pixels per millimetre from the ruler or bar in a fresh museum photograph."""
    from PIL import ImageOps

    with Image.open(Path("data/previews") / digest(record["url"])) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
    if record["source"] == "KU":
        return bar(np.asarray(im)) / 10
    gray = np.asarray(im.convert("L")).astype(float)
    low, high = (14, 20) if record["key"] in WIDE else TICKS[record["source"]]
    strip = gray[int(len(gray) * 0.6) :, int(im.width * 0.33) :]
    found = [period(strip[y : y + 3].mean(0), low, high) for y in range(0, len(strip) - 3, 5)]
    return max(found, key=lambda x: x[1])[0]


def outside():
    """Measured skulls that the Naturalis length model has never seen."""
    for r in rows(SQUIRRELS):
        yield dict(key=r["key"], label=r["truth"], collection="USNM", length_mm=r["length_mm"])
    records, _, masks = sets.load(FRESH)
    for r in records:
        if r["kind"] == "collection":
            mm = museum(r)
            row = dict(key=r["key"], label=r["label"], collection=r["source"], scale="ruler")
            yield row | dict(pixels_per_mm=mm, length_mm=extent(masks[r["key"]]) / mm)


if __name__ == "__main__":
    records, _, masks = sets.load(BANK)
    out = []
    for r in records:
        mm, kind, gap = scale(r)
        row = dict(key=r["key"], label=r["label"], collection=r["collection"], scale=kind)
        row |= dict(pixels_per_mm=mm, ruler_gap=gap, length_mm=extent(masks[r["key"]]) / mm)
        out.append(row)
    for label in sorted({r["label"] for r in out}):
        for c in ("RMNH", "ZMA"):
            mine = [r for r in out if (r["label"], r["collection"]) == (label, c)]
            print(f"{label:26}{c:5}", " ".join(f"{r['length_mm']:.1f}" for r in mine))
    gaps = [r["ruler_gap"] for r in out if r["ruler_gap"] != ""]
    print(f"{len(gaps)} skulls with both rulers, largest gap {max(gaps):.3f}")
    print("grids", [(r["key"], round(10 * r["pixels_per_mm"], 1)) for r in out if r["scale"] == "grid"])
    more = list(outside())
    for r in more:
        if r["collection"] != "USNM":
            print(r["key"], r["label"], r["collection"], f"{r['length_mm']:.1f}", end="; ")
    if "--write" in sys.argv:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        blank = dict.fromkeys(out[0], "")
        write(OUT, out + [blank | r | dict(length_mm=float(r["length_mm"])) for r in more])
