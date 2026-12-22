"""Skull length of the new museum skulls that lie beside a ruler.

length14.py [--write]. Older lengths come from E013. Finds have no scale. Badgers, otters and
seals lie on grid paper whose lines also fit at twice the spacing, so they stay unmeasured.
"""

import sys
from pathlib import Path

import numpy as np
from boxes14 import full

from skullbench import sets
from skullbench.common import rows, write
from skullbench.features import NORTH
from skullbench.rulers import extent, period, ruler

OUT = Path("results/E014/lengths.csv")
GRID = {"Meles meles", "Lutra lutra", "Phoca vitulina"}
TILES = {"14-n83"}  # a mole on a tiled background without a ruler


def scale(r):
    """Pixels per millimetre, the kind of scale, and the gap to the left ruler if readable."""
    gray = np.asarray(full(r).convert("L")).astype(float)
    if r["source"] == "BBM":
        strip = gray[int(len(gray) * 0.6) :, int(gray.shape[1] * 0.33) :]
        found = [period(strip[y : y + 3].mean(0), 8, 30) for y in range(0, len(strip) - 3, 5)]
        return max(found, key=lambda x: x[1])[0], "ruler", ""
    top, left = ruler(gray), ruler(gray.T)
    gap = abs(top[0] / left[0] - 1) if left[0] else 1
    return top[0], "ruler", gap if gap < 0.1 else ""


if __name__ == "__main__":
    records, _, masks = sets.load(NORTH)
    table = []
    for r in records:
        if r["kind"] == "field" or r["key"] in TILES or r["label"] in GRID:
            continue
        mm, kind, gap = scale(r)
        row = dict(key=r["key"], label=r["label"], collection=r["collection"], scale=kind)
        row |= dict(pixels_per_mm=mm, ruler_gap=gap, length_mm=extent(masks[r["key"]]) / mm)
        table.append(row)
    for label in sorted({r["label"] for r in table}):
        mine = [r for r in table if r["label"] == label]
        print(f"{label:22}", " ".join(f"{r['key'][3:]}:{r['length_mm']:.0f}@{r['pixels_per_mm']:.1f}" for r in mine))
    print("largest gap", max((r["ruler_gap"] for r in table if r["ruler_gap"] != ""), default=None))
    if "--write" in sys.argv:
        OUT.parent.mkdir(parents=True, exist_ok=True)
        write(OUT, table + [r for r in rows("results/E013/lengths.csv")])
