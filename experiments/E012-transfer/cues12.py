"""Can cues without anatomy separate the squirrels inside each source? Exploratory.

Colour, brightness and sharpness of the skull pixels at a common size. Leave one out,
standardised class means. High recall means a collection's own photographs could give
species away without any shape.
"""

import sys
from statistics import mean

import numpy as np
from constant12 import PAIR
from PIL import Image

from skullbench import sets
from skullbench.common import write
from skullbench.features import BANK, PANEL


def cues(im, mask):
    size = (224, max(1, round(224 * im.height / im.width)))
    a = np.asarray(im.resize(size, Image.Resampling.BICUBIC), dtype=float)
    on = np.asarray(mask.resize(size)) >= 128
    grey = a.mean(2)
    edges = np.abs(np.diff(grey, axis=1))[:, :][on[:, 1:] & on[:, :-1]]
    red, green, blue = a[on].mean(0)
    return dict(
        colour=(red / (green + 1), blue / (green + 1)),
        brightness=(grey[on].mean(), grey[on].std()),
        sharpness=(edges.mean(), np.percentile(edges, 95)),
    )


def leave_one_out(x, y):
    hits = []
    for i in range(len(y)):
        rest = np.arange(len(y)) != i
        z = (x - x[rest].mean(0)) / (x[rest].std(0) + 1e-9)
        centres = {k: z[rest & (y == k)].mean(0) for k in PAIR}
        hits.append(min(PAIR, key=lambda k: np.linalg.norm(z[i] - centres[k])) == y[i])
    return mean(float(np.mean(np.array(hits)[y == k])) for k in PAIR)


if __name__ == "__main__":
    out = []
    for name, source in ((BANK, "Naturalis"), (PANEL, "USNM")):
        records, crops, masks = sets.load(name)
        chosen = [r for r in records if r["label"] in PAIR and r.get("source", source) == source]
        found = [cues(crops[r["key"]], masks[r["key"]]) for r in chosen]
        y = np.array([r["label"] for r in chosen])
        for cue in (*found[0], "all"):
            x = np.array([sum(f.values(), ()) if cue == "all" else f[cue] for f in found])
            out.append(dict(source=source, cue=cue, n=len(y), balanced=leave_one_out(x, y)))
            print(source, cue, len(y), round(out[-1]["balanced"], 2))
    if "--write" in sys.argv:
        write("results/E012/simple-cues.csv", out)
