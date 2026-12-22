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
from skullbench.common import digest, write

BANK = "naturalis-palatal-images-v1"
OUT = Path("results/E013/naturalis-lengths.csv")
FOX = "Vulpes vulpes"
GRID = {"9-41", "3-03p"}  # the other skulls without a ruler, seen in review
THIN = 0.03


def period(line, low, high):
    """Dominant period of a brightness profile in pixels, and its peak over the mean."""
    line = np.asarray(line, dtype=float)
    smooth = np.convolve(np.pad(line, 40, "edge"), np.ones(81) / 81, "same")[40:-40]
    n = 1 << 16
    power = np.abs(np.fft.rfft((line - smooth) * np.hanning(len(line)), n)) ** 2
    f = np.fft.rfftfreq(n)
    band = (f > 1 / high) & (f < 1 / low)
    best = np.flatnonzero(band)[power[band].argmax()]
    return 1 / f[best], power[best] / power[band].mean()


def ruler(gray):
    """Millimetre in pixels from the ruler along the top edge."""
    found = []
    for y in range(2, int(gray.shape[0] * 0.12), 3):
        line = gray[y : y + 3].mean(0)
        if np.ptp(line) >= 60:
            found.append(period(line, 5, 45)[::-1])
    return max(found)[::-1] if found else (None, 0)


def grid(gray):
    """Centimetre in pixels from the lines of the grid paper."""
    return period(gray.mean(0), 45, 400)


def parts(mask, keep=0.1):
    """Drop connected pieces smaller than a tenth of the largest, such as jaw tips."""
    small = mask.copy()
    small.thumbnail((400, 400), Image.Resampling.NEAREST)
    on = np.asarray(small) > 127
    label, sizes = np.zeros(on.shape, dtype=int), [0]
    for start in zip(*np.nonzero(on), strict=True):
        if label[start]:
            continue
        label[start], stack, n = len(sizes), [start], 0
        while stack:
            y, x = stack.pop()
            n += 1
            for v, u in ((y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)):
                inside = 0 <= v < on.shape[0] and 0 <= u < on.shape[1]
                if inside and on[v, u] and not label[v, u]:
                    label[v, u] = len(sizes)
                    stack.append((v, u))
        sizes.append(n)
    good = np.array(sizes) >= keep * max(sizes)
    good[0] = False
    return good[label], mask.width / small.width


def extent(mask):
    """Length in mask pixels along the long axis, without slices thinner than THIN."""
    on, scale = parts(mask)
    ys, xs = np.nonzero(on)
    points = np.c_[xs, ys].astype(float)
    axis = np.linalg.eigh(np.cov((points - points.mean(0)).T))[1][:, 1]
    along = points @ axis
    slices = np.bincount(np.floor(along - along.min()).astype(int))
    thick = np.flatnonzero(slices >= THIN * slices.max())
    return float(thick[-1] - thick[0] + 1) * scale


def scale(record):
    """Pixels per millimetre, the kind of scale, and disagreement between both rulers."""
    with Image.open(Path("data/previews") / digest(record["url"])) as im:
        gray = np.asarray(im.convert("L")).astype(float)
    if record["label"] == FOX or record["key"] in GRID:
        x, y = grid(gray)[0], grid(gray.T)[0]
        return x / 10, "grid", abs(x / y - 1)
    top, left = ruler(gray), ruler(gray.T)
    return top[0], "ruler", abs(top[0] / left[0] - 1)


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
    print("gap over 1.5%", [(r["key"], round(r["ruler_gap"], 3)) for r in out if r["ruler_gap"] > 0.015])
    if "--write" in sys.argv:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        write(OUT, out)
