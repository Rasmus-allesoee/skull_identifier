"""Would skull length separate the squirrels? Read it from Smithsonian 1 cm scale bars.

Exploratory. The bar is the longest thin white line below or
beside the skull. Length is the crop width, since every one of these skulls lies level.
"""

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "E011-independent"))
from select11 import source  # noqa: E402

from skullbench import sets  # noqa: E402
from skullbench.common import write  # noqa: E402


def bar(im):
    """Longest horizontal white run in the lower 40% that is only a few pixels thick."""
    a = np.asarray(im).astype(int)
    h, w, _ = a.shape
    white = (a.min(2) > 150) & (np.ptp(a, axis=2) < 25)
    best = 0
    for y in range(int(h * 0.6), h - 14):
        run = start = 0
        for x in np.flatnonzero(np.diff(np.r_[0, white[y], 0])).reshape(-1, 2):
            if x[1] - x[0] > run:
                start, run = x[0], x[1] - x[0]
        if run <= max(best, 0.05 * w) or run >= 0.5 * w:
            continue
        middle = start + run // 2
        thin = not white[y - 12, middle] and not white[y + 12, middle]
        beside = a[[y - 12, y + 12], start : start + run]
        if thin and beside.max() < 90:
            best = run
    return int(best)


if __name__ == "__main__":
    out = []
    panel = sets.load("independent-palatal-v1")[0]
    for r in panel + sets.load("confirm-fox-squirrel-v1")[0]:
        if r["source"] != "USNM" or "sciurus" not in r["label"].lower():
            continue
        with Image.open(source(r)) as im:
            centimetre = bar(ImageOps.exif_transpose(im).convert("RGB"))
        width = r["box"][2] - r["box"][0]
        length = 10 * width / centimetre if centimetre else None
        out.append(dict(key=r["key"], truth=r["label"], bar=centimetre, length_mm=length))
        print(*out[-1].values())
    if "--write" in sys.argv:
        write("results/E012/length.csv", out)
